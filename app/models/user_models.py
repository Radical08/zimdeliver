from app import db, login_manager
from flask_login import UserMixin
from datetime import datetime, timezone
import enum

class UserType(enum.Enum):
    ADMIN = "admin"
    CUSTOMER = "customer" 
    DRIVER = "driver"

class UserStatus(enum.Enum):
    PENDING = "pending"
    ACTIVE = "active"
    SUSPENDED = "suspended"
    REJECTED = "rejected"

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    password_hash = db.Column(db.String(128))
    user_type = db.Column(db.String(20), nullable=False)  # Changed to String
    status = db.Column(db.String(20), default=UserStatus.PENDING.value)  # Changed to String
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    last_login = db.Column(db.DateTime)
    
    # Polymorphic relationship
    __mapper_args__ = {
        'polymorphic_identity': 'user',
        'polymorphic_on': user_type
    }
    
    def get_id(self):
        return str(self.id)

class Customer(User):
    __tablename__ = 'customers'
    
    id = db.Column(db.Integer, db.ForeignKey('users.id'), primary_key=True)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    address = db.Column(db.Text, nullable=False)
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    profile_picture = db.Column(db.String(255))
    
    # Relationships
    orders = db.relationship('Order', backref='customer', lazy=True)
    
    __mapper_args__ = {
        'polymorphic_identity': UserType.CUSTOMER.value  # Use .value
    }
    
    def __repr__(self):
        return f'<Customer {self.first_name} {self.last_name}>'

class Driver(User):
    __tablename__ = 'drivers'
    
    id = db.Column(db.Integer, db.ForeignKey('users.id'), primary_key=True)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    id_number = db.Column(db.String(20), unique=True, nullable=False)
    license_number = db.Column(db.String(50), nullable=False)
    bike_model = db.Column(db.String(100), nullable=False)
    bike_registration = db.Column(db.String(20), nullable=False)
    bike_color = db.Column(db.String(30))
    bike_picture = db.Column(db.String(255))
    profile_picture = db.Column(db.String(255))
    current_latitude = db.Column(db.Float)
    current_longitude = db.Column(db.Float)
    is_available = db.Column(db.Boolean, default=True)
    rating = db.Column(db.Float, default=5.0)
    total_deliveries = db.Column(db.Integer, default=0)
    
    # Relationships
    deliveries = db.relationship('Delivery', backref='driver', lazy=True)
    commissions = db.relationship('Commission', backref='driver', lazy=True)
    
    __mapper_args__ = {
        'polymorphic_identity': UserType.DRIVER.value  # Use .value
    }
    
    def __repr__(self):
        return f'<Driver {self.first_name} {self.last_name}>'

class Admin(User):
    __tablename__ = 'admins'
    
    id = db.Column(db.Integer, db.ForeignKey('users.id'), primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    
    __mapper_args__ = {
        'polymorphic_identity': UserType.ADMIN.value  # Use .value
    }
    
    def __repr__(self):
        return f'<Admin {self.name}>'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))