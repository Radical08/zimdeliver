from flask import current_app
from flask_socketio import emit
from app import db
from app.models import ChatRoom, Message, MessageType
from datetime import datetime
import json

class ChatService:
    """Service for handling chat operations"""
    
    def __init__(self):
        pass
    
    def create_chat_room(self, order_id, customer_id, driver_id):
        """Create a new chat room for an order"""
        try:
            # Check if chat room already exists
            existing_room = ChatRoom.query.filter_by(order_id=order_id).first()
            if existing_room:
                return existing_room
            
            chat_room = ChatRoom(
                order_id=order_id,
                customer_id=customer_id,
                driver_id=driver_id
            )
            
            db.session.add(chat_room)
            db.session.commit()
            
            # Send welcome message
            self.send_system_message(
                chat_room.id,
                "Chat started. You can now communicate about this delivery."
            )
            
            return chat_room
            
        except Exception as e:
            current_app.logger.error(f"Error creating chat room: {str(e)}")
            db.session.rollback()
            return None
    
    def send_message(self, chat_room_id, sender_id, content, message_type='text', file_data=None):
        """Send a message in chat room"""
        try:
            # Handle file upload if needed
            file_path = None
            if message_type in ['voice', 'image'] and file_data:
                from app.utils.file_handlers import save_chat_file
                file_path = save_chat_file(file_data, message_type, sender_id)
            
            # Create message
            message = Message(
                chat_room_id=chat_room_id,
                sender_id=sender_id,
                message_type=MessageType(message_type),
                content=content if message_type == 'text' else None,
                file_path=file_path
            )
            
            db.session.add(message)
            db.session.commit()
            
            # Prepare message data for real-time delivery
            message_data = self.prepare_message_data(message)
            
            # Emit to chat room
            room = f"order_{message.chat_room.order_id}"
            emit('new_message', message_data, room=room)
            
            # Update chat room last activity
            self.update_chat_activity(chat_room_id)
            
            return message
            
        except Exception as e:
            current_app.logger.error(f"Error sending message: {str(e)}")
            db.session.rollback()
            return None
    
    def send_system_message(self, chat_room_id, content):
        """Send a system message to chat room"""
        try:
            message = Message(
                chat_room_id=chat_room_id,
                sender_id=None,  # System message
                message_type=MessageType.SYSTEM,
                content=content
            )
            
            db.session.add(message)
            db.session.commit()
            
            # Emit system message
            room = f"order_{message.chat_room.order_id}"
            emit('system_message', {
                'content': content,
                'timestamp': message.created_at.isoformat()
            }, room=room)
            
            return message
            
        except Exception as e:
            current_app.logger.error(f"Error sending system message: {str(e)}")
            return None
    
    def get_chat_messages(self, chat_room_id, limit=100, offset=0):
        """Get messages from chat room"""
        try:
            messages = Message.query.filter_by(chat_room_id=chat_room_id)\
                .order_by(Message.created_at.asc())\
                .offset(offset)\
                .limit(limit)\
                .all()
            
            return [self.prepare_message_data(msg) for msg in messages]
            
        except Exception as e:
            current_app.logger.error(f"Error getting chat messages: {str(e)}")
            return []
    
    def mark_messages_as_read(self, chat_room_id, user_id):
        """Mark messages as read for a user"""
        try:
            messages = Message.query.filter_by(
                chat_room_id=chat_room_id,
                is_read=False
            ).filter(Message.sender_id != user_id).all()
            
            for message in messages:
                message.is_read = True
            
            db.session.commit()
            
            # Notify other user about read receipts
            room = f"order_{messages[0].chat_room.order_id}" if messages else None
            if room:
                emit('messages_read', {
                    'reader_id': user_id,
                    'timestamp': datetime.utcnow().isoformat()
                }, room=room)
            
            return len(messages)
            
        except Exception as e:
            current_app.logger.error(f"Error marking messages as read: {str(e)}")
            return 0
    
    def prepare_message_data(self, message):
        """Prepare message data for JSON serialization"""
        from app.utils.helpers import get_user_avatar_url, get_user_initials
        
        sender_data = None
        if message.sender:
            sender_data = {
                'id': message.sender.id,
                'name': self.get_user_display_name(message.sender),
                'type': message.sender.user_type.value,
                'avatar': get_user_avatar_url(message.sender),
                'initials': get_user_initials(message.sender)
            }
        
        return {
            'id': message.id,
            'chat_room_id': message.chat_room_id,
            'sender': sender_data,
            'content': message.content,
            'file_path': message.file_path,
            'message_type': message.message_type.value,
            'is_read': message.is_read,
            'created_at': message.created_at.isoformat(),
            'is_system': message.sender_id is None
        }
    
    def get_user_display_name(self, user):
        """Get user display name for chat"""
        if user.user_type.value == 'customer':
            return f"{user.first_name} {user.last_name}"
        elif user.user_type.value == 'driver':
            return f"Driver {user.first_name}"
        elif user.user_type.value == 'admin':
            return "Admin"
        else:
            return "User"
    
    def update_chat_activity(self, chat_room_id):
        """Update chat room last activity timestamp"""
        try:
            chat_room = ChatRoom.query.get(chat_room_id)
            if chat_room:
                chat_room.last_activity = datetime.utcnow()
                db.session.commit()
                
        except Exception as e:
            current_app.logger.error(f"Error updating chat activity: {str(e)}")
    
    def get_active_chats(self, user_id, user_type):
        """Get active chat rooms for a user"""
        try:
            if user_type == 'customer':
                chats = ChatRoom.query.filter_by(customer_id=user_id, is_active=True)\
                    .order_by(ChatRoom.last_activity.desc())\
                    .all()
            elif user_type == 'driver':
                chats = ChatRoom.query.filter_by(driver_id=user_id, is_active=True)\
                    .order_by(ChatRoom.last_activity.desc())\
                    .all()
            else:
                chats = []
            
            chat_data = []
            for chat in chats:
                # Get last message
                last_message = Message.query.filter_by(chat_room_id=chat.id)\
                    .order_by(Message.created_at.desc())\
                    .first()
                
                # Get unread count
                unread_count = Message.query.filter_by(
                    chat_room_id=chat.id,
                    is_read=False
                ).filter(Message.sender_id != user_id).count()
                
                chat_data.append({
                    'chat_room_id': chat.id,
                    'order_id': chat.order_id,
                    'order_status': chat.order.status.value,
                    'last_message': self.prepare_message_data(last_message) if last_message else None,
                    'unread_count': unread_count,
                    'last_activity': chat.last_activity.isoformat() if chat.last_activity else None
                })
            
            return chat_data
            
        except Exception as e:
            current_app.logger.error(f"Error getting active chats: {str(e)}")
            return []

# Global instance
chat_service = ChatService()