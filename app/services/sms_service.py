import requests
from flask import current_app
from threading import Thread
import json

def send_sms_async(phone, message, app):
    """Send SMS asynchronously"""
    with app.app_context():
        try:
            # Using Africa's Talking SMS API (popular in Africa)
            # You can get free credits for testing
            api_key = current_app.config.get('SMS_API_KEY')
            username = current_app.config.get('SMS_USERNAME')
            
            if not api_key or not username:
                current_app.logger.warning("SMS service not configured")
                return False
            
            headers = {
                'ApiKey': api_key,
                'Content-Type': 'application/x-www-form-urlencoded',
                'Accept': 'application/json'
            }
            
            data = {
                'username': username,
                'to': phone,
                'message': message,
                'from': 'ZimDeliver'
            }
            
            response = requests.post(
                'https://api.africastalking.com/version1/messaging',
                headers=headers,
                data=data
            )
            
            if response.status_code == 201:
                current_app.logger.info(f"SMS sent to {phone}")
                return True
            else:
                current_app.logger.error(f"SMS failed: {response.text}")
                return False
                
        except Exception as e:
            current_app.logger.error(f"Error sending SMS: {str(e)}")
            return False

def send_sms(phone, message):
    """Send SMS to phone number"""
    try:
        # Format phone number for Zimbabwe
        if phone.startswith('0'):
            phone = '+263' + phone[1:]
        elif not phone.startswith('+'):
            phone = '+263' + phone
        
        # Send SMS asynchronously
        Thread(target=send_sms_async, args=(
            phone, 
            message, 
            current_app._get_current_object()
        )).start()
        
        return True
        
    except Exception as e:
        current_app.logger.error(f"Error preparing SMS: {str(e)}")
        return False

def send_order_sms(order, message_type):
    """Send order-related SMS notifications"""
    customer_phone = order.customer.phone
    
    messages = {
        'confirmed': f"📦 Order #{order.id} confirmed! Total: R{order.total_amount:.2f}. We're finding you a driver.",
        'accepted': f"🏍️ Driver assigned! {order.delivery.driver.first_name} is on the way. Track your order in the app.",
        'collected': f"📦 Your order has been collected by the driver. Estimated delivery: 30-45 mins.",
        'delivered': f"🎉 Order delivered! Please rate your experience in the app. Thank you for using ZimDeliver!",
        'cancelled': f"❌ Order #{order.id} has been cancelled. Contact support if this is a mistake."
    }
    
    message = messages.get(message_type)
    if message:
        return send_sms(customer_phone, message)
    
    return False

def send_driver_sms(driver, order, message_type):
    """Send driver-related SMS notifications"""
    driver_phone = driver.phone
    
    messages = {
        'new_order': f"📦 New delivery available! Order #{order.id}. Amount: R{order.total_amount:.2f}. Open app to accept.",
        'assignment': f"✅ You've been assigned Order #{order.id}. Please proceed to collection point.",
        'reminder': f"⏰ Reminder: Order #{order.id} is waiting for collection. Please proceed ASAP."
    }
    
    message = messages.get(message_type)
    if message:
        return send_sms(driver_phone, message)
    
    return False

def send_verification_sms(phone, code):
    """Send verification code via SMS"""
    message = f"🔐 Your ZimDeliver verification code is: {code}. Valid for 10 minutes."
    return send_sms(phone, message)

def send_commission_sms(driver, amount, week_start):
    """Send commission payment notification"""
    message = f"💰 Commission alert! R{amount:.2f} has been paid for week {week_start}. Thank you!"
    return send_sms(driver.phone, message)