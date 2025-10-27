from app import db
from datetime import datetime, timezone
import enum

class OrderStatus(enum.Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    COLLECTED = "collected"
    IN_TRANSIT = "in_transit"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"
    COMPLETED = "completed"

class PaymentStatus(enum.Enum):
    PENDING = "pending"
    PAID = "paid"
    FAILED = "failed"

class Order(db.Model):
    __tablename__ = 'orders'
    
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id'), nullable=False)
    description = db.Column(db.Text, nullable=False)
    collection_address = db.Column(db.Text, nullable=False)
    collection_latitude = db.Column(db.Float)
    collection_longitude = db.Column(db.Float)
    delivery_address = db.Column(db.Text, nullable=False)
    delivery_latitude = db.Column(db.Float)
    delivery_longitude = db.Column(db.Float)
    base_fee = db.Column(db.Float, default=30.0)  # R30 base fee
    distance_km = db.Column(db.Float)
    distance_fee = db.Column(db.Float, default=0.0)
    total_amount = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), default=OrderStatus.PENDING.value)  # Changed to String
    payment_status = db.Column(db.String(20), default=PaymentStatus.PENDING.value)  # Changed to String
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    
    # Relationships
    items = db.relationship('OrderItem', backref='order', lazy=True, cascade='all, delete-orphan')
    delivery = db.relationship('Delivery', backref='order', uselist=False, lazy=True)
    
    def calculate_total(self, rate_per_km):
        """Calculate total amount based on distance"""
        self.distance_fee = self.distance_km * rate_per_km if self.distance_km else 0
        self.total_amount = self.base_fee + self.distance_fee
        return self.total_amount

class OrderItem(db.Model):
    __tablename__ = 'order_items'
    
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=False)
    description = db.Column(db.Text, nullable=False)
    quantity = db.Column(db.Integer, default=1)
    special_instructions = db.Column(db.Text)

class Delivery(db.Model):
    __tablename__ = 'deliveries'
    
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=False)
    driver_id = db.Column(db.Integer, db.ForeignKey('drivers.id'), nullable=False)
    accepted_at = db.Column(db.DateTime)
    collected_at = db.Column(db.DateTime)
    delivered_at = db.Column(db.DateTime)
    driver_rating = db.Column(db.Float)
    driver_comment = db.Column(db.Text)
    
    # Real-time tracking
    current_latitude = db.Column(db.Float)
    current_longitude = db.Column(db.Float)
    route_polyline = db.Column(db.Text)  # Store encoded route
    
    def __repr__(self):
        return f'<Delivery Order {self.order_id} - Driver {self.driver_id}>'