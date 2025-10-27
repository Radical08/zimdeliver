from flask import current_app, render_template
from flask_mail import Message
from threading import Thread
from app import mail

def send_async_email(app, msg):
    """Send email asynchronously"""
    with app.app_context():
        try:
            mail.send(msg)
            current_app.logger.info("Email sent successfully")
        except Exception as e:
            current_app.logger.error(f"Error sending email: {str(e)}")

def send_email(to, subject, template, **kwargs):
    """
    Send email using template
    """
    try:
        # Check if email is configured
        if not current_app.config.get('MAIL_USERNAME'):
            current_app.logger.warning("Email not configured - skipping send")
            return False
        
        msg = Message(
            subject=subject,
            recipients=[to],
            html=render_template(f'emails/{template}.html', **kwargs),
            sender=current_app.config.get('MAIL_DEFAULT_SENDER')
        )
        
        # Send email asynchronously
        Thread(target=send_async_email, args=(current_app._get_current_object(), msg)).start()
        return True
        
    except Exception as e:
        current_app.logger.error(f"Error preparing email: {str(e)}")
        return False

def send_welcome_email(user):
    """Send welcome email to new user"""
    subject = "🎉 Welcome to ZimDeliver!"
    template = "welcome"
    
    return send_email(user.email, subject, template, user=user)

def send_order_confirmation(order):
    """Send order confirmation email"""
    subject = f"📦 Order Confirmation - #{order.id}"
    template = "order_confirmation"
    
    return send_email(order.customer.email, subject, template, order=order)

def send_driver_assignment_email(order, driver):
    """Send driver assignment email to customer"""
    subject = f"🏍️ Driver Assigned to Your Order - #{order.id}"
    template = "driver_assignment"
    
    return send_email(order.customer.email, subject, template, order=order, driver=driver)

def send_delivery_update_email(order, status):
    """Send delivery status update email"""
    subject = f"📦 Delivery Update - Order #{order.id}"
    template = "delivery_update"
    
    return send_email(order.customer.email, subject, template, order=order, status=status)

def send_commission_payment_email(driver, amount, week_start):
    """Send commission payment confirmation email"""
    subject = f"💰 Commission Payment Received - R{amount:.2f}"
    template = "commission_payment"
    
    return send_email(driver.email, subject, template, 
                     driver=driver, amount=amount, week_start=week_start)

def send_password_reset_email(user, reset_token):
    """Send password reset email"""
    subject = "🔒 Reset Your ZimDeliver Password"
    template = "password_reset"
    
    return send_email(user.email, subject, template, user=user, reset_token=reset_token)