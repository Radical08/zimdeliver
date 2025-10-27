import re
from flask import current_app

def validate_password_strength(password):
    """
    Validate password strength
    """
    if len(password) < 8:
        return False, "Password must be at least 8 characters long"
    
    if not re.search(r"[A-Z]", password):
        return False, "Password must contain at least one uppercase letter"
    
    if not re.search(r"[a-z]", password):
        return False, "Password must contain at least one lowercase letter"
    
    if not re.search(r"\d", password):
        return False, "Password must contain at least one digit"
    
    if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
        return False, "Password must contain at least one special character"
    
    return True, "Password is strong"

def validate_id_number(id_number, country='ZW'):
    """
    Validate ID number format
    """
    if country == 'ZW':
        # Zimbabwe ID format: XX-XXXXXX-X-XX
        pattern = r'^\d{2}-\d{6}-[A-Z]-\d{2}$'
        return re.match(pattern, id_number) is not None
    else:
        # Basic validation for other countries
        return len(id_number) >= 6

def validate_license_number(license_number):
    """
    Validate driver's license number
    """
    # Basic validation - adjust based on your country's format
    if len(license_number) < 5:
        return False
    
    # Should contain both letters and numbers
    has_letters = bool(re.search(r'[A-Za-z]', license_number))
    has_numbers = bool(re.search(r'\d', license_number))
    
    return has_letters and has_numbers

def validate_coordinates(latitude, longitude):
    """
    Validate geographic coordinates
    """
    try:
        lat = float(latitude)
        lng = float(longitude)
        
        # Check if coordinates are within valid ranges
        if not (-90 <= lat <= 90):
            return False, "Latitude must be between -90 and 90"
        
        if not (-180 <= lng <= 180):
            return False, "Longitude must be between -180 and 180"
        
        return True, "Valid coordinates"
        
    except (ValueError, TypeError):
        return False, "Invalid coordinate format"

def validate_order_description(description):
    """
    Validate order description
    """
    if not description or len(description.strip()) == 0:
        return False, "Description cannot be empty"
    
    if len(description) > 1000:
        return False, "Description is too long (max 1000 characters)"
    
    # Check for suspicious content
    suspicious_patterns = [
        r'\b(?:http|https)://',
        r'\b(?:script|javascript|onload)\b',
        r'<.*?>'
    ]
    
    for pattern in suspicious_patterns:
        if re.search(pattern, description, re.IGNORECASE):
            return False, "Description contains invalid content"
    
    return True, "Valid description"

def validate_address(address):
    """
    Validate address format
    """
    if not address or len(address.strip()) == 0:
        return False, "Address cannot be empty"
    
    if len(address) > 500:
        return False, "Address is too long (max 500 characters)"
    
    # Basic address validation
    words = address.split()
    if len(words) < 3:
        return False, "Please provide a more detailed address"
    
    return True, "Valid address"

def validate_file_upload(file, max_size_mb=10, allowed_types=None):
    """
    Validate file upload
    """
    if allowed_types is None:
        allowed_types = {'image/jpeg', 'image/png', 'image/gif', 'image/webp'}
    
    # Check if file exists
    if not file:
        return False, "No file provided"
    
    # Check file size
    file.seek(0, 2)  # Seek to end
    file_size = file.tell()
    file.seek(0)  # Reset position
    
    max_size_bytes = max_size_mb * 1024 * 1024
    if file_size > max_size_bytes:
        return False, f"File size exceeds {max_size_mb}MB limit"
    
    # Check file type
    if hasattr(file, 'content_type'):
        file_type = file.content_type
    else:
        # Fallback: check file extension
        filename = getattr(file, 'filename', '')
        if '.' in filename:
            ext = filename.rsplit('.', 1)[1].lower()
            file_type = f"image/{ext}" if ext in ['jpg', 'jpeg', 'png', 'gif', 'webp'] else 'unknown'
        else:
            file_type = 'unknown'
    
    if file_type not in allowed_types:
        return False, "File type not allowed"
    
    return True, "Valid file"