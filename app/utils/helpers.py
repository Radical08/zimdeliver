from flask import request, url_for
from datetime import datetime, timedelta
import random
import string
import secrets

def generate_order_number():
    """
    Generate unique order number
    Format: ZD-YYYYMMDD-XXXXX
    """
    date_part = datetime.now().strftime('%Y%m%d')
    random_part = ''.join(random.choices(string.digits, k=5))
    return f"ZD-{date_part}-{random_part}"

def generate_random_password(length=8):
    """
    Generate random password
    """
    characters = string.ascii_letters + string.digits
    return ''.join(secrets.choice(characters) for _ in range(length))

def format_phone_number(phone):
    """
    Format phone number to standard format
    """
    # Remove all non-digit characters
    digits = ''.join(filter(str.isdigit, phone))
    
    # Format for Zimbabwe: +263 XXX XXX XXX
    if digits.startswith('263') and len(digits) == 12:
        return f"+{digits[:3]} {digits[3:6]} {digits[6:9]} {digits[9:]}"
    elif digits.startswith('0') and len(digits) == 10:
        return f"+263 {digits[1:4]} {digits[4:7]} {digits[7:]}"
    else:
        return phone

def calculate_estimated_delivery_time(distance_km, order_time=None):
    """
    Calculate estimated delivery time
    """
    if order_time is None:
        order_time = datetime.now()
    
    # Base delivery time: 15 minutes + 2 minutes per km
    base_time_minutes = 15 + (distance_km * 2)
    
    # Add traffic buffer (20%)
    total_minutes = base_time_minutes * 1.2
    
    estimated_delivery = order_time + timedelta(minutes=total_minutes)
    
    return {
        'estimated_minutes': round(total_minutes),
        'delivery_time': estimated_delivery,
        'delivery_time_display': estimated_delivery.strftime('%I:%M %p')
    }

def get_user_avatar_url(user, size=50):
    """
    Get user avatar URL (fallback to initials if no profile picture)
    """
    if hasattr(user, 'profile_picture') and user.profile_picture:
        return url_for('static', filename=f'uploads/profiles/{user.profile_picture}')
    else:
        # Generate initials avatar
        initials = get_user_initials(user)
        return f"https://ui-avatars.com/api/?name={initials}&background=4f46e5&color=fff&size={size}"

def get_user_initials(user):
    """
    Get user initials for avatar
    """
    if hasattr(user, 'first_name') and hasattr(user, 'last_name'):
        return f"{user.first_name[0]}{user.last_name[0]}".upper()
    elif hasattr(user, 'name'):
        parts = user.name.split()
        if len(parts) >= 2:
            return f"{parts[0][0]}{parts[1][0]}".upper()
        else:
            return user.name[:2].upper()
    else:
        return "US"

def format_timestamp(timestamp, format_type='relative'):
    """
    Format timestamp for display
    """
    if not timestamp:
        return "Never"
    
    now = datetime.utcnow()
    diff = now - timestamp
    
    if format_type == 'relative':
        if diff.days > 365:
            return f"{diff.days // 365} year(s) ago"
        elif diff.days > 30:
            return f"{diff.days // 30} month(s) ago"
        elif diff.days > 0:
            return f"{diff.days} day(s) ago"
        elif diff.seconds > 3600:
            return f"{diff.seconds // 3600} hour(s) ago"
        elif diff.seconds > 60:
            return f"{diff.seconds // 60} minute(s) ago"
        else:
            return "Just now"
    else:
        return timestamp.strftime('%Y-%m-%d %H:%M:%S')

def validate_email(email):
    """
    Basic email validation
    """
    import re
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def validate_phone(phone):
    """
    Basic phone number validation for Zimbabwe
    """
    # Remove all non-digit characters
    digits = ''.join(filter(str.isdigit, phone))
    
    # Zimbabwe phone numbers: +263 XXX XXX XXX or 0XXX XXX XXX
    if digits.startswith('263') and len(digits) == 12:
        return True
    elif digits.startswith('0') and len(digits) == 10:
        return True
    else:
        return False

def paginate_query(query, page, per_page=20):
    """
    Paginate SQLAlchemy query
    """
    return query.paginate(page=page, per_page=per_page, error_out=False)

def get_client_ip():
    """
    Get client IP address
    """
    if request.headers.get('X-Forwarded-For'):
        return request.headers.get('X-Forwarded-For').split(',')[0]
    else:
        return request.remote_addr

def generate_verification_code(length=6):
    """
    Generate numeric verification code
    """
    return ''.join(random.choices(string.digits, k=length))

def sanitize_input(text):
    """
    Basic input sanitization
    """
    if not text:
        return ""
    
    # Remove potentially dangerous characters
    import html
    text = html.escape(text)
    
    # Remove extra whitespace
    text = ' '.join(text.split())
    
    return text.strip()