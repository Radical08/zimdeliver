from app import db, socketio, mail  # Added mail import
from app.models import Notification, NotificationType, Order  # Added Order import
from flask import current_app
from flask_mail import Message
from threading import Thread
from datetime import datetime  # Added datetime import
import json

def send_notification(user_id, notification_type, title, message, related_id=None):
    """Send a notification to a user"""
    try:
        notification = Notification(
            user_id=user_id,
            notification_type=NotificationType(notification_type),
            title=title,
            message=message,
            related_id=related_id
        )
        
        db.session.add(notification)
        db.session.commit()
        
        # Emit real-time notification via SocketIO
        socketio.emit('new_notification', {
            'id': notification.id,
            'title': title,
            'message': message,
            'type': notification_type,
            'timestamp': notification.created_at.isoformat()
        }, room=f'user_{user_id}')
        
        return True
        
    except Exception as e:
        current_app.logger.error(f"Error sending notification: {str(e)}")
        return False

def send_email_notification(recipient, subject, body):
    """Send email notification (async)"""
    def send_async_email(app, recipient, subject, body):
        with app.app_context():
            try:
                msg = Message(
                    subject=subject,
                    recipients=[recipient],
                    body=body
                )
                mail.send(msg)  # Now mail is imported
            except Exception as e:
                current_app.logger.error(f"Error sending email: {str(e)}")
    
    if current_app.config.get('MAIL_USERNAME'):
        Thread(target=send_async_email, args=(
            current_app._get_current_object(), 
            recipient, 
            subject, 
            body
        )).start()

def send_push_notification(user_id, title, body, data=None):
    """Send push notification (PWA)"""
    # This would integrate with a push notification service
    # For now, we'll just create a regular notification
    send_notification(user_id, 'push', title, body)
    
    # In a real implementation, you would:
    # 1. Get user's push subscription
    # 2. Send to push service (Web Push API)
    # 3. Handle delivery receipts

def broadcast_order_update(order_id, message):
    """Broadcast order update to all interested parties"""
    order = Order.query.get(order_id)  # Now Order is imported
    if not order:
        return
    
    # Notify customer
    send_notification(
        order.customer_id,
        'order_update',
        '📦 Order Update',
        message,
        order_id
    )
    
    # Notify driver if assigned
    if order.delivery:
        send_notification(
            order.delivery.driver_id,
            'order_update',
            '📦 Order Update',
            message,
            order_id
        )
    
    # Emit real-time update
    socketio.emit('order_updated', {
        'order_id': order_id,
        'message': message,
        'timestamp': datetime.utcnow().isoformat()  # Now datetime is imported
    }, room=f'order_{order_id}')

def notify_new_order(order):
    """Notify all available drivers about a new order"""
    from app.models import Driver, UserStatus  # Import here to avoid circular imports
    
    available_drivers = Driver.query.filter_by(
        is_available=True,
        status=UserStatus.ACTIVE
    ).all()
    
    for driver in available_drivers:
        send_notification(
            driver.id,
            'new_order',
            '📦 New Delivery Available!',
            f'New order from {order.customer.first_name}. Total: R{order.total_amount:.2f}',
            order.id
        )