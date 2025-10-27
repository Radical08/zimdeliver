from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from app import db, socketio
from app.forms.order_forms import OrderForm
from app.models import Customer, Order, OrderItem, Delivery, Driver, OrderStatus, ChatRoom
from app.utils.maps import calculate_distance, get_route
from app.utils.notifications import send_notification
import json
from datetime import datetime

customer_bp = Blueprint('customer', __name__)

@customer_bp.before_request
@login_required
def require_customer():
    """Ensure only customers can access customer routes"""
    if not current_user.is_authenticated or current_user.user_type != 'customer':
        flash('❌ Access denied. Customer account required.', 'danger')
        return redirect(url_for('auth.login'))

@customer_bp.route('/dashboard')
def dashboard():
    """Customer dashboard"""
    # Get customer's recent orders
    orders = Order.query.filter_by(customer_id=current_user.id).order_by(
        Order.created_at.desc()
    ).limit(5).all()
    
    # Available drivers
    available_drivers = Driver.query.filter_by(
        status='active', 
        is_available=True
    ).limit(10).all()
    
    return render_template('customer/dashboard.html', 
                         orders=orders, 
                         available_drivers=available_drivers)

@customer_bp.route('/order/new', methods=['GET', 'POST'])
def new_order():
    """Create a new order"""
    form = OrderForm()
    
    if form.validate_on_submit():
        # Calculate distance and cost
        rate_per_km = 5  # Default rate, should come from settings
        
        try:
            distance = calculate_distance(
                form.collection_latitude.data, form.collection_longitude.data,
                form.delivery_latitude.data, form.delivery_longitude.data
            )
        except:
            distance = 0  # Fallback
        
        # Create order
        order = Order(
            customer_id=current_user.id,
            description=form.description.data,
            collection_address=form.collection_address.data,
            collection_latitude=form.collection_latitude.data,
            collection_longitude=form.collection_longitude.data,
            delivery_address=form.delivery_address.data,
            delivery_latitude=form.delivery_latitude.data,
            delivery_longitude=form.delivery_longitude.data,
            distance_km=distance
        )
        
        # Calculate total
        order.calculate_total(rate_per_km)
        
        db.session.add(order)
        db.session.commit()
        
        # Create order item
        order_item = OrderItem(
            order_id=order.id,
            description=form.description.data
        )
        db.session.add(order_item)
        db.session.commit()
        
        # Notify available drivers
        available_drivers = Driver.query.filter_by(is_available=True, status='active').all()
        for driver in available_drivers:
            send_notification(
                driver.id,
                'new_order',
                '📦 New Delivery Available!',
                f'New order from {current_user.first_name}. Click to view details.'
            )
        
        flash('✅ Order created successfully! Drivers have been notified.', 'success')
        return redirect(url_for('customer.tracking', order_id=order.id))
    
    return render_template('customer/order.html', form=form)

@customer_bp.route('/orders')
def orders():
    """View order history"""
    orders = Order.query.filter_by(customer_id=current_user.id).order_by(
        Order.created_at.desc()
    ).all()
    return render_template('customer/orders.html', orders=orders)

@customer_bp.route('/tracking/<int:order_id>')
def tracking(order_id):
    """Track order delivery"""
    order = Order.query.get_or_404(order_id)
    
    # Ensure the order belongs to the current customer
    if order.customer_id != current_user.id:
        flash('❌ Access denied.', 'danger')
        return redirect(url_for('customer.dashboard'))
    
    # Get driver location if order is accepted
    driver_location = None
    if order.delivery and order.delivery.driver:
        driver_location = {
            'lat': order.delivery.current_latitude,
            'lng': order.delivery.current_longitude,
            'name': f"{order.delivery.driver.first_name} {order.delivery.driver.last_name}"
        }
    
    return render_template('customer/tracking.html', 
                         order=order, 
                         driver_location=driver_location)

@customer_bp.route('/profile', methods=['GET', 'POST'])
def profile():
    """Customer profile management"""
    customer = Customer.query.get(current_user.id)
    
    if request.method == 'POST':
        customer.first_name = request.form.get('first_name')
        customer.last_name = request.form.get('last_name')
        customer.phone = request.form.get('phone')
        customer.address = request.form.get('address')
        
        db.session.commit()
        flash('✅ Profile updated successfully!', 'success')
        return redirect(url_for('customer.profile'))
    
    return render_template('customer/profile.html', customer=customer)

@customer_bp.route('/chat/<int:order_id>')
def chat(order_id):
    """Chat with driver for specific order"""
    order = Order.query.get_or_404(order_id)
    
    # Ensure the order belongs to the current customer
    if order.customer_id != current_user.id:
        flash('❌ Access denied.', 'danger')
        return redirect(url_for('customer.dashboard'))
    
    # Get or create chat room
    chat_room = ChatRoom.query.filter_by(order_id=order_id).first()
    if not chat_room and order.delivery:
        chat_room = ChatRoom(
            order_id=order_id,
            customer_id=current_user.id,
            driver_id=order.delivery.driver_id
        )
        db.session.add(chat_room)
        db.session.commit()
    
    return render_template('customer/chat.html', order=order, chat_room=chat_room)

@customer_bp.route('/api/order/<int:order_id>/status')
def api_order_status(order_id):
    """API endpoint for order status updates"""
    order = Order.query.get_or_404(order_id)
    
    if order.customer_id != current_user.id:
        return jsonify({'error': 'Access denied'}), 403
    
    driver_location = None
    if order.delivery and order.delivery.current_latitude:
        driver_location = {
            'lat': order.delivery.current_latitude,
            'lng': order.delivery.current_longitude
        }
    
    return jsonify({
        'status': order.status.value,
        'driver_location': driver_location,
        'updated_at': order.updated_at.isoformat()
    })

@customer_bp.route('/rate_delivery/<int:order_id>', methods=['POST'])
def rate_delivery(order_id):
    """Rate a completed delivery"""
    order = Order.query.get_or_404(order_id)
    
    if order.customer_id != current_user.id or order.status != OrderStatus.DELIVERED:
        flash('❌ Cannot rate this order.', 'danger')
        return redirect(url_for('customer.orders'))
    
    rating = int(request.form.get('rating', 5))
    comment = request.form.get('comment', '')
    
    if order.delivery:
        order.delivery.driver_rating = rating
        order.delivery.driver_comment = comment
        
        # Update driver's overall rating
        driver = order.delivery.driver
        driver_orders = Delivery.query.filter_by(driver_id=driver.id).all()
        total_ratings = sum(d.driver_rating or 0 for d in driver_orders if d.driver_rating)
        rating_count = sum(1 for d in driver_orders if d.driver_rating)
        
        if rating_count > 0:
            driver.rating = total_ratings / rating_count
        
        db.session.commit()
        flash('⭐ Thank you for your rating!', 'success')
    
    return redirect(url_for('customer.orders'))