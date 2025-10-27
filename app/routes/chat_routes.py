from flask import Blueprint, request, jsonify, current_app
from flask_login import login_required, current_user
from flask_socketio import emit, join_room, leave_room
from app import db, socketio
from app.models import ChatRoom, Message, MessageType, Order, UserType
from app.utils.file_handlers import save_chat_file
import os
from datetime import datetime

chat_bp = Blueprint('chat', __name__)

# SocketIO event handlers
@socketio.on('connect')
def handle_connect():
    """Handle client connection"""
    if current_user.is_authenticated:
        emit('connected', {'user_id': current_user.id, 'status': 'connected'})
        print(f"User {current_user.id} connected")

@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection"""
    if current_user.is_authenticated:
        print(f"User {current_user.id} disconnected")

@socketio.on('join_chat')
def handle_join_chat(data):
    """Join a chat room"""
    if not current_user.is_authenticated:
        return
    
    order_id = data.get('order_id')
    room = f'order_{order_id}'
    
    join_room(room)
    emit('user_joined', {
        'user_id': current_user.id,
        'room': room,
        'timestamp': datetime.utcnow().isoformat()
    }, room=room)

@socketio.on('leave_chat')
def handle_leave_chat(data):
    """Leave a chat room"""
    if not current_user.is_authenticated:
        return
    
    order_id = data.get('order_id')
    room = f'order_{order_id}'
    
    leave_room(room)
    emit('user_left', {
        'user_id': current_user.id,
        'room': room,
        'timestamp': datetime.utcnow().isoformat()
    }, room=room)

@socketio.on('send_message')
def handle_send_message(data):
    """Handle sending a message"""
    if not current_user.is_authenticated:
        emit('error', {'message': 'Authentication required'})
        return
    
    order_id = data.get('order_id')
    content = data.get('content')
    message_type = data.get('type', 'text')
    file_data = data.get('file_data')
    
    # Verify user has access to this order's chat
    order = Order.query.get(order_id)
    if not order or (current_user.user_type == UserType.CUSTOMER and order.customer_id != current_user.id) or \
       (current_user.user_type == UserType.DRIVER and order.delivery.driver_id != current_user.id):
        emit('error', {'message': 'Access denied'})
        return
    
    # Get or create chat room
    chat_room = ChatRoom.query.filter_by(order_id=order_id).first()
    if not chat_room:
        chat_room = ChatRoom(
            order_id=order_id,
            customer_id=order.customer_id,
            driver_id=order.delivery.driver_id if order.delivery else None
        )
        db.session.add(chat_room)
        db.session.commit()
    
    # Handle file upload if message type is voice or image
    file_path = None
    if message_type in ['voice', 'image'] and file_data:
        try:
            file_path = save_chat_file(file_data, message_type, current_user.id)
        except Exception as e:
            emit('error', {'message': f'File upload failed: {str(e)}'})
            return
    
    # Create message
    message = Message(
        chat_room_id=chat_room.id,
        sender_id=current_user.id,
        message_type=MessageType(message_type),
        content=content if message_type == 'text' else None,
        file_path=file_path
    )
    
    db.session.add(message)
    db.session.commit()
    
    # Prepare message data for broadcasting
    message_data = {
        'id': message.id,
        'sender_id': message.sender_id,
        'sender_name': get_sender_name(message.sender),
        'sender_type': message.sender.user_type.value,
        'content': message.content,
        'file_path': message.file_path,
        'message_type': message.message_type.value,
        'timestamp': message.created_at.isoformat(),
        'is_read': message.is_read
    }
    
    # Broadcast message to room
    room = f'order_{order_id}'
    emit('new_message', message_data, room=room)
    
    # Update last activity timestamp
    chat_room.last_activity = datetime.utcnow()
    db.session.commit()

@socketio.on('typing_start')
def handle_typing_start(data):
    """Handle typing indicator start"""
    if not current_user.is_authenticated:
        return
    
    order_id = data.get('order_id')
    room = f'order_{order_id}'
    
    emit('user_typing', {
        'user_id': current_user.id,
        'user_name': get_sender_name(current_user),
        'typing': True
    }, room=room, include_self=False)

@socketio.on('typing_stop')
def handle_typing_stop(data):
    """Handle typing indicator stop"""
    if not current_user.is_authenticated:
        return
    
    order_id = data.get('order_id')
    room = f'order_{order_id}'
    
    emit('user_typing', {
        'user_id': current_user.id,
        'user_name': get_sender_name(current_user),
        'typing': False
    }, room=room, include_self=False)

@socketio.on('message_read')
def handle_message_read(data):
    """Mark messages as read"""
    if not current_user.is_authenticated:
        return
    
    message_id = data.get('message_id')
    message = Message.query.get(message_id)
    
    if message and message.chat_room_id:
        # Mark message as read if the current user is not the sender
        if message.sender_id != current_user.id:
            message.is_read = True
            db.session.commit()
            
            # Notify sender that message was read
            emit('message_read_receipt', {
                'message_id': message_id,
                'read_by': current_user.id,
                'timestamp': datetime.utcnow().isoformat()
            }, room=f'user_{message.sender_id}')

@chat_bp.route('/messages/<int:order_id>')
@login_required
def get_messages(order_id):
    """Get chat messages for an order"""
    try:
        # Verify user has access to this order's chat
        order = Order.query.get(order_id)
        if not order or (current_user.user_type == UserType.CUSTOMER and order.customer_id != current_user.id) or \
           (current_user.user_type == UserType.DRIVER and order.delivery.driver_id != current_user.id):
            return jsonify({'error': 'Access denied'}), 403
        
        chat_room = ChatRoom.query.filter_by(order_id=order_id).first()
        if not chat_room:
            return jsonify({'messages': []})
        
        messages = Message.query.filter_by(chat_room_id=chat_room.id).order_by(
            Message.created_at.asc()
        ).all()
        
        messages_data = []
        for message in messages:
            messages_data.append({
                'id': message.id,
                'sender_id': message.sender_id,
                'sender_name': get_sender_name(message.sender),
                'sender_type': message.sender.user_type.value,
                'content': message.content,
                'file_path': message.file_path,
                'message_type': message.message_type.value,
                'timestamp': message.created_at.isoformat(),
                'is_read': message.is_read
            })
        
        return jsonify({
            'success': True,
            'messages': messages_data,
            'chat_room_id': chat_room.id
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@chat_bp.route('/message/<int:message_id>', methods=['DELETE'])
@login_required
def delete_message(message_id):
    """Delete a message (only for the sender)"""
    try:
        message = Message.query.get(message_id)
        
        if not message:
            return jsonify({'error': 'Message not found'}), 404
        
        if message.sender_id != current_user.id:
            return jsonify({'error': 'Cannot delete other users messages'}), 403
        
        # Delete associated file if exists
        if message.file_path and os.path.exists(message.file_path):
            os.remove(message.file_path)
        
        db.session.delete(message)
        db.session.commit()
        
        # Notify room about message deletion
        room = f'order_{message.chat_room.order_id}'
        emit('message_deleted', {
            'message_id': message_id,
            'deleted_by': current_user.id
        }, room=room)
        
        return jsonify({'success': True})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def get_sender_name(user):
    """Get display name for message sender"""
    if user.user_type == UserType.CUSTOMER:
        return f"{user.first_name} {user.last_name}"
    elif user.user_type == UserType.DRIVER:
        return f"{user.first_name} {user.last_name}"
    elif user.user_type == UserType.ADMIN:
        return user.name
    return "Unknown User"



@chat_bp.route('/list')
@login_required
def get_chat_list():
    """Get list of active chats for user"""
    try:
        from app.services.chat_service import chat_service
        active_chats = chat_service.get_active_chats(current_user.id, current_user.user_type.value)
        
        return jsonify({
            'success': True,
            'chats': active_chats
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500