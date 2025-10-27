from flask import Blueprint, request, jsonify, current_app
from flask_login import current_user, login_required
from app import db
from app.models import Order, Driver, Customer, Commission, UserType, Notification
from app.utils.currency import convert_currency
from app.utils.maps import calculate_distance, get_route, geocode_address
import json
from datetime import datetime

api_bp = Blueprint('api', __name__)

@api_bp.route('/calculate-price', methods=['POST'])
@login_required
def calculate_price():
    """Calculate delivery price based on distance"""
    try:
        data = request.get_json()
        
        collection_lat = data.get('collection_lat')
        collection_lng = data.get('collection_lng')
        delivery_lat = data.get('delivery_lat')
        delivery_lng = data.get('delivery_lng')
        
        if not all([collection_lat, collection_lng, delivery_lat, delivery_lng]):
            return jsonify({'error': 'Missing coordinates'}), 400
        
        # Calculate distance
        distance_km = calculate_distance(collection_lat, collection_lng, delivery_lat, delivery_lng)
        
        # Calculate price
        base_fee = current_app.config.get('BASE_FEE', 30)
        rate_per_km = 5  # Should come from settings
        distance_fee = distance_km * rate_per_km
        total_amount = base_fee + distance_fee
        
        return jsonify({
            'success': True,
            'distance_km': round(distance_km, 2),
            'base_fee': base_fee,
            'distance_fee': round(distance_fee, 2),
            'total_amount': round(total_amount, 2),
            'currency': 'ZAR'
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/convert-currency', methods=['POST'])
def convert_currency_api():
    """Convert currency using external API"""
    try:
        data = request.get_json()
        amount = data.get('amount', 0)
        from_currency = data.get('from_currency', 'ZAR')
        to_currency = data.get('to_currency', 'USD')
        
        if amount <= 0:
            return jsonify({'error': 'Invalid amount'}), 400
        
        converted_amount = convert_currency(amount, from_currency, to_currency)
        
        return jsonify({
            'success': True,
            'original_amount': amount,
            'original_currency': from_currency,
            'converted_amount': converted_amount,
            'converted_currency': to_currency,
            'exchange_rate': converted_amount / amount if amount > 0 else 0
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/geocode', methods=['POST'])
@login_required
def geocode_address_api():
    """Geocode an address to coordinates"""
    try:
        data = request.get_json()
        address = data.get('address')
        
        if not address:
            return jsonify({'error': 'Address is required'}), 400
        
        coordinates = geocode_address(address)
        
        if coordinates:
            return jsonify({
                'success': True,
                'address': address,
                'latitude': coordinates['lat'],
                'longitude': coordinates['lng']
            })
        else:
            return jsonify({'error': 'Could not geocode address'}), 404
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/available-drivers')
@login_required
def available_drivers():
    """Get list of available drivers"""
    try:
        drivers = Driver.query.filter_by(
            is_available=True, 
            status='active'
        ).all()
        
        drivers_data = []
        for driver in drivers:
            drivers_data.append({
                'id': driver.id,
                'name': f"{driver.first_name} {driver.last_name}",
                'phone': driver.phone,
                'bike_model': driver.bike_model,
                'rating': driver.rating,
                'total_deliveries': driver.total_deliveries,
                'latitude': driver.current_latitude,
                'longitude': driver.current_longitude,
                'profile_picture': driver.profile_picture
            })
        
        return jsonify({
            'success': True,
            'drivers': drivers_data,
            'count': len(drivers_data)
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/order/<int:order_id>/track')
@login_required
def track_order(order_id):
    """Track order delivery in real-time"""
    try:
        order = Order.query.get_or_404(order_id)
        
        # Check if user has permission to view this order
        if (current_user.user_type == UserType.CUSTOMER and order.customer_id != current_user.id) or \
           (current_user.user_type == UserType.DRIVER and order.delivery.driver_id != current_user.id):
            return jsonify({'error': 'Access denied'}), 403
        
        order_data = {
            'id': order.id,
            'status': order.status.value,
            'customer_name': f"{order.customer.first_name} {order.customer.last_name}",
            'driver_name': f"{order.delivery.driver.first_name} {order.delivery.driver.last_name}" if order.delivery else None,
            'collection_address': order.collection_address,
            'delivery_address': order.delivery_address,
            'total_amount': order.total_amount,
            'created_at': order.created_at.isoformat()
        }
        
        # Add driver location if available
        if order.delivery and order.delivery.current_latitude:
            order_data['driver_location'] = {
                'lat': order.delivery.current_latitude,
                'lng': order.delivery.current_longitude
            }
        
        # Add route information
        if order.collection_latitude and order.delivery_latitude:
            try:
                route = get_route(
                    order.collection_latitude, order.collection_longitude,
                    order.delivery_latitude, order.delivery_longitude
                )
                order_data['route'] = route
            except:
                order_data['route'] = None
        
        return jsonify({
            'success': True,
            'order': order_data
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/driver/stats')
@login_required
def driver_stats():
    """Get driver statistics"""
    if current_user.user_type != UserType.DRIVER:
        return jsonify({'error': 'Access denied'}), 403
    
    try:
        driver = Driver.query.get(current_user.id)
        
        # Today's stats
        today = datetime.now().date()
        today_commissions = Commission.query.filter(
            Commission.driver_id == current_user.id,
            db.func.date(Commission.created_at) == today
        ).all()
        
        today_earnings = sum(comm.driver_earnings for comm in today_commissions)
        today_deliveries = len(today_commissions)
        
        # Weekly stats
        week_start = datetime.now().date() - datetime.now().weekday()
        weekly_commissions = Commission.query.filter(
            Commission.driver_id == current_user.id,
            Commission.week_start == week_start
        ).all()
        
        weekly_earnings = sum(comm.driver_earnings for comm in weekly_commissions)
        weekly_commission = sum(comm.commission_amount for comm in weekly_commissions)
        
        return jsonify({
            'success': True,
            'stats': {
                'today_earnings': today_earnings,
                'today_deliveries': today_deliveries,
                'weekly_earnings': weekly_earnings,
                'weekly_commission': weekly_commission,
                'total_deliveries': driver.total_deliveries,
                'current_rating': driver.rating,
                'is_available': driver.is_available
            }
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/notifications')
@login_required
def get_notifications():
    """Get user notifications"""
    try:
        notifications = Notification.query.filter_by(
            user_id=current_user.id, 
            is_read=False
        ).order_by(Notification.created_at.desc()).limit(20).all()
        
        notifications_data = []
        for notification in notifications:
            notifications_data.append({
                'id': notification.id,
                'title': notification.title,
                'message': notification.message,
                'type': notification.notification_type.value,
                'created_at': notification.created_at.isoformat(),
                'is_read': notification.is_read
            })
        
        return jsonify({
            'success': True,
            'notifications': notifications_data
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/notifications/<int:notification_id>/read', methods=['POST'])
@login_required
def mark_notification_read(notification_id):
    """Mark notification as read"""
    try:
        notification = Notification.query.filter_by(
            id=notification_id, 
            user_id=current_user.id
        ).first()
        
        if notification:
            notification.is_read = True
            db.session.commit()
            
            return jsonify({'success': True})
        else:
            return jsonify({'error': 'Notification not found'}), 404
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/commission-stats')
@login_required
def api_commission_stats():
    """API endpoint for commission statistics"""
    if current_user.user_type != UserType.ADMIN:
        return jsonify({'error': 'Access denied'}), 403
    
    try:
        # Weekly stats
        week_start = datetime.now().date() - datetime.now().weekday()
        
        total_commission = db.session.query(
            db.func.sum(Commission.commission_amount)
        ).filter(Commission.week_start == week_start).scalar() or 0
        
        paid_commission = db.session.query(
            db.func.sum(Commission.commission_amount)
        ).filter(
            Commission.week_start == week_start,
            Commission.status == 'paid'
        ).scalar() or 0
        
        pending_commission = total_commission - paid_commission
        
        # Monthly stats
        month_start = datetime.now().date().replace(day=1)
        monthly_commission = db.session.query(
            db.func.sum(Commission.commission_amount)
        ).filter(Commission.created_at >= month_start).scalar() or 0
        
        return jsonify({
            'success': True,
            'stats': {
                'weekly_total': total_commission,
                'weekly_paid': paid_commission,
                'weekly_pending': pending_commission,
                'monthly_total': monthly_commission,
                'currency': 'ZAR'
            }
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500