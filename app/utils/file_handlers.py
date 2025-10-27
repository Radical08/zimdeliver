import os
import uuid
from werkzeug.utils import secure_filename
from flask import current_app
from PIL import Image
import io

def allowed_file(filename, allowed_extensions=None):
    """
    Check if file extension is allowed
    """
    if allowed_extensions is None:
        allowed_extensions = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
    
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in allowed_extensions

def save_profile_picture(file, user_type):
    """
    Save profile picture with resizing
    """
    try:
        if file and allowed_file(file.filename):
            # Generate unique filename
            filename = secure_filename(file.filename)
            ext = filename.rsplit('.', 1)[1].lower()
            unique_filename = f"{user_type}_{uuid.uuid4()}.{ext}"
            
            # Create directory if not exists
            upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], user_type + 's')
            os.makedirs(upload_dir, exist_ok=True)
            
            filepath = os.path.join(upload_dir, unique_filename)
            
            # Resize and save image
            image = Image.open(file.stream)
            
            # Convert to RGB if necessary
            if image.mode in ('RGBA', 'P'):
                image = image.convert('RGB')
            
            # Resize image (max 500x500)
            image.thumbnail((500, 500))
            
            # Save optimized image
            image.save(filepath, 'JPEG', quality=85, optimize=True)
            
            return unique_filename
            
    except Exception as e:
        current_app.logger.error(f"Error saving profile picture: {str(e)}")
        return None

def save_vehicle_picture(file):
    """
    Save vehicle picture with resizing
    """
    try:
        if file and allowed_file(file.filename):
            # Generate unique filename
            filename = secure_filename(file.filename)
            ext = filename.rsplit('.', 1)[1].lower()
            unique_filename = f"vehicle_{uuid.uuid4()}.{ext}"
            
            # Create directory if not exists
            upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'vehicles')
            os.makedirs(upload_dir, exist_ok=True)
            
            filepath = os.path.join(upload_dir, unique_filename)
            
            # Resize and save image
            image = Image.open(file.stream)
            
            # Convert to RGB if necessary
            if image.mode in ('RGBA', 'P'):
                image = image.convert('RGB')
            
            # Resize image (max 800x600)
            image.thumbnail((800, 600))
            
            # Save optimized image
            image.save(filepath, 'JPEG', quality=85, optimize=True)
            
            return unique_filename
            
    except Exception as e:
        current_app.logger.error(f"Error saving vehicle picture: {str(e)}")
        return None

def save_chat_file(file_data, file_type, user_id):
    """
    Save chat files (images, voice messages)
    """
    try:
        # Generate unique filename
        ext = 'jpg' if file_type == 'image' else 'mp3'
        unique_filename = f"chat_{user_id}_{uuid.uuid4()}.{ext}"
        
        # Create directory if not exists
        upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'chat')
        os.makedirs(upload_dir, exist_ok=True)
        
        filepath = os.path.join(upload_dir, unique_filename)
        
        if file_type == 'image':
            # Handle image file
            image = Image.open(io.BytesIO(file_data))
            
            # Convert to RGB if necessary
            if image.mode in ('RGBA', 'P'):
                image = image.convert('RGB')
            
            # Resize image (max 800x600)
            image.thumbnail((800, 600))
            
            # Save optimized image
            image.save(filepath, 'JPEG', quality=85, optimize=True)
        else:
            # Handle voice file (save as is)
            with open(filepath, 'wb') as f:
                f.write(file_data)
        
        return unique_filename
        
    except Exception as e:
        current_app.logger.error(f"Error saving chat file: {str(e)}")
        return None

def delete_file(filename, file_type):
    """
    Delete uploaded file
    """
    try:
        if filename:
            if file_type == 'profile':
                filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], 'profiles', filename)
            elif file_type == 'vehicle':
                filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], 'vehicles', filename)
            elif file_type == 'chat':
                filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], 'chat', filename)
            else:
                return False
            
            if os.path.exists(filepath):
                os.remove(filepath)
                return True
        
        return False
        
    except Exception as e:
        current_app.logger.error(f"Error deleting file: {str(e)}")
        return False

def get_file_url(filename, file_type):
    """
    Get URL for uploaded file
    """
    if not filename:
        return None
    
    if file_type == 'profile':
        return f"/static/uploads/profiles/{filename}"
    elif file_type == 'vehicle':
        return f"/static/uploads/vehicles/{filename}"
    elif file_type == 'chat':
        return f"/static/uploads/chat/{filename}"
    else:
        return None

def optimize_image(image_path, max_size=(800, 600), quality=85):
    """
    Optimize image file size
    """
    try:
        with Image.open(image_path) as img:
            # Convert to RGB if necessary
            if img.mode in ('RGBA', 'P'):
                img = img.convert('RGB')
            
            # Resize image
            img.thumbnail(max_size)
            
            # Save optimized image
            img.save(image_path, 'JPEG', quality=quality, optimize=True)
            
        return True
        
    except Exception as e:
        current_app.logger.error(f"Error optimizing image: {str(e)}")
        return False