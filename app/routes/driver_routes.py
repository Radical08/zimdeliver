from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from app import db, socketio
from app.models import Driver, Order, Delivery, Commission, OrderStatus, ChatRoom
from app.utils.notifications import send_notification
from datetime import datetime
import json

driver_bp = Blueprint('driver', __name__)

@driver_bp.before_request
@login_required
def require_driver():
    """Ensure only drivers can access driver routes"""
    if not current_user.is_authenticated or current_user.user_type != 'driver':
        flash('❌ Access denied. Driver account required.', 'danger')
        return redirect(url_for('auth.login'))

@driver_bp.route('/dashboard')
def dashboard():
    """Driver dashboard"""
    driver = Driver.query.get(current_user.id)
    
    # Current active delivery
    active_delivery = Delivery.query.filter_by(
        driver_id=current_user.id
    ).join(Order).filter(
        Order.status.in_([OrderStatus.ACCEPTED, OrderStatus.COLLECTED, OrderStatus.IN_TRANSIT])
    ).first()
    
    # Available orders
    available_orders = Order.query.filter_by(status=OrderStatus.PENDING).all()
    
    # Today's earnings
    today = datetime.now().date()
    today_commissions = Commission.query.filter(
        Commission.driver_id == current_user.id,
        db.func.date(Commission.created_at) == today
    ).all()
    
    today_earnings = sum(comm.driver_earnings for comm in today_commissions)
    
    # Weekly stats
    week_start = datetime.now().date() - datetime.now().weekday()
    weekly_commissions = Commission.query.filter(
        Commission.driver_id == current_user.id,
        Commission.week_start == week_start
    ).all()
    
    weekly_earnings = sum(comm.driver_earnings for comm in weekly_commissions)
    weekly_commission = sum(comm.commission_amount for comm in weekly_commissions)
    
    return render_template('driver/dashboard.html',
                         driver=driver,
                         active_delivery=active_delivery,
                         available_orders=available_orders,
                         today_earnings=today_earnings,
                         weekly_earnings=weekly_earnings,
                         weekly_commission=weekly_commission)

@driver_bp.route('/orders')
def orders():
    """Available orders for driver"""
    available_orders = Order.query.filter_by(status=OrderStatus.PENDING).all()
    my_orders = Order.query.join(Delivery).filter(
        Delivery.driver_id == current_user.id
    ).order_by(Order.created_at.desc()).all()
    
    return render_template('driver/orders.html',
                         available_orders=available_orders,
                         my_orders=my_orders)

@driver_bp.route('/order/<int:order_id>/accept', methods=['POST'])
def accept_order(order_id):
    """Accept an order"""
    order = Order.query.get_or_404(order_id)
    
    if order.status != OrderStatus.PENDING:
        flash('❌ This order is no longer available.', 'warning')
        return redirect(url_for('driver.orders'))
    
    # Create delivery record
    delivery = Delivery(
        order_id=order_id,
        driver_id=current_user.id,
        accepted_at=datetime.utcnow()
    )
    
    # Update order status
    order.status = OrderStatus.ACCEPTED
    
    # Update driver availability
    driver = Driver.query.get(current_user.id)
    driver.is_available = False
    
    # Create chat room
    chat_room = ChatRoom(
        order_id=order_id,
        customer_id=order.customer_id,
        driver_id=current_user.id
    )
    
    db.session.add(delivery)
    db.session.add(chat_room)
    db.session.commit()
    
    # Notify customer
    send_notification(
        order.customer_id,
        'order_accepted',
        '✅ Order Accepted!',
        f'Driver {driver.first_name} has accepted your order.'
    )
    
    flash('✅ Order accepted successfully!', 'success')
    return redirect(url_for('driver.active_delivery', order_id=order_id))

@driver_bp.route('/delivery/<int:order_id>')
def active_delivery(order_id):
    """Active delivery management"""
    order = Order.query.get_or_404(order_id)
    delivery = Delivery.query.filter_by(order_id=order_id, driver_id=current_user.id).first()
    
    if not delivery:
        flash('❌ Delivery not found.', 'danger')
        return redirect(url_for('driver.dashboard'))
    
    return render_template('driver/active_delivery.html', order=order, delivery=delivery)

@driver_bp.route('/delivery/<int:order_id>/update_status', methods=['POST'])
def update_delivery_status(order_id):
    """Update delivery status"""
    order = Order.query.get_or_404(order_id)
    status = request.form.get('status')
    
    if status == 'collected':
        order.status = OrderStatus.COLLECTED
        order.delivery.collected_at = datetime.utcnow()
        
        # Notify customer
        send_notification(
            order.customer_id,
            'order_collected',
            '📦 Order Collected!',
            'Your order has been collected by the driver.'
        )
        
    elif status == 'in_transit':
        order.status = OrderStatus.IN_TRANSIT
        
    elif status == 'delivered':
        order.status = OrderStatus.DELIVERED
        order.delivery.delivered_at = datetime.utcnow()
        
        # Create commission record
        commission = Commission(
            driver_id=current_user.id,
            order_id=order_id,
            delivery_amount=order.total_amount,
            commission_rate=0.15,  # 15%
            week_start=datetime.now().date() - datetime.now().weekday(),
            week_end=datetime.now().date() - datetime.now().weekday() + datetime.timedelta(days=6)
        )
        commission.calculate_earnings()
        
        # Update driver stats
        driver = Driver.query.get(current_user.id)
        driver.total_deliveries += 1
        driver.is_available = True
        
        db.session.add(commission)
        
        # Notify customer
        send_notification(
            order.customer_id,
            'order_delivered',
            '🎉 Order Delivered!',
            'Your order has been delivered. Please rate your experience.'
        )
    
    db.session.commit()
    
    flash(f'✅ Status updated to {status.replace("_", " ").title()}!', 'success')
    return redirect(url_for('driver.active_delivery', order_id=order_id))

@driver_bp.route('/earnings')
def earnings():
    """Driver earnings and commission"""
    driver = Driver.query.get(current_user.id)
    
    # Weekly commissions
    week_start = datetime.now().date() - datetime.now().weekday()
    weekly_commissions = Commission.query.filter_by(
        driver_id=current_user.id,
        week_start=week_start
    ).all()
    
    # All commissions
    all_commissions = Commission.query.filter_by(
        driver_id=current_user.id
    ).order_by(Commission.created_at.desc()).limit(20).all()
    
    # Calculate totals
    total_earnings = sum(comm.driver_earnings for comm in all_commissions)
    total_commission = sum(comm.commission_amount for comm in all_commissions)
    weekly_earnings = sum(comm.driver_earnings for comm in weekly_commissions)
    weekly_commission = sum(comm.commission_amount for comm in weekly_commissions)
    
    return render_template('driver/earnings.html',
                         driver=driver,
                         weekly_commissions=weekly_commissions,
                         all_commissions=all_commissions,
                         total_earnings=total_earnings,
                         total_commission=total_commission,
                         weekly_earnings=weekly_earnings,
                         weekly_commission=weekly_commission)

@driver_bp.route('/profile', methods=['GET', 'POST'])
def profile():
    """Driver profile management"""
    driver = Driver.query.get(current_user.id)
    
    if request.method == 'POST':
        driver.first_name = request.form.get('first_name')
        driver.last_name = request.form.get('last_name')
        driver.phone = request.form.get('phone')
        driver.bike_model = request.form.get('bike_model')
        driver.bike_registration = request.form.get('bike_registration')
        driver.bike_color = request.form.get('bike_color')
        
        db.session.commit()
        flash('✅ Profile updated successfully!', 'success')
        return redirect(url_for('driver.profile'))
    
    return render_template('driver/profile.html', driver=driver)

@driver_bp.route('/location/update', methods=['POST'])
def update_location():
    """Update driver's current location"""
    data = request.get_json()
    
    driver = Driver.query.get(current_user.id)
    driver.current_latitude = data.get('lat')
    driver.current_longitude = data.get('lng')
    
    # Update active delivery location if any
    active_delivery = Delivery.query.filter_by(
        driver_id=current_user.id
    ).join(Order).filter(
        Order.status.in_([OrderStatus.ACCEPTED, OrderStatus.COLLECTED, OrderStatus.IN_TRANSIT])
    ).first()
    
    if active_delivery:
        active_delivery.current_latitude = data.get('lat')
        active_delivery.current_longitude = data.get('lng')
    
    db.session.commit()
    
    # Emit location update to customer
    if active_delivery:
        socketio.emit('driver_location_update', {
            'order_id': active_delivery.order_id,
            'lat': data.get('lat'),
            'lng': data.get('lng')
        }, room=f'order_{active_delivery.order_id}')
    
    return jsonify({'status': 'success'})

@driver_bp.route('/availability/toggle', methods=['POST'])
def toggle_availability():
    """Toggle driver availability"""
    driver = Driver.query.get(current_user.id)
    driver.is_available = not driver.is_available
    
    db.session.commit()
    
    status = "available" if driver.is_available else "unavailable"
    flash(f'✅ You are now {status} for new orders.', 'success')
    return redirect(url_for('driver.dashboard'))