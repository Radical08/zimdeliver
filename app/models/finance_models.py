from app import db
from datetime import datetime, timezone, timedelta
import enum

class CommissionStatus(enum.Enum):
    PENDING = "pending"
    PAID = "paid"
    OVERDUE = "overdue"

class TransactionType(enum.Enum):
    COMMISSION = "commission"
    PAYMENT = "payment"
    FEE = "fee"

class Commission(db.Model):
    __tablename__ = 'commissions'
    
    id = db.Column(db.Integer, primary_key=True)
    driver_id = db.Column(db.Integer, db.ForeignKey('drivers.id'), nullable=False)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=False)
    delivery_amount = db.Column(db.Float, nullable=False)
    commission_rate = db.Column(db.Float, nullable=False)  # 0.15 for 15%
    commission_amount = db.Column(db.Float, nullable=False)
    driver_earnings = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), default=CommissionStatus.PENDING.value)  # Changed to String
    week_start = db.Column(db.Date, nullable=False)
    week_end = db.Column(db.Date, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    paid_at = db.Column(db.DateTime)
    
    def calculate_earnings(self):
        """Calculate commission and driver earnings"""
        self.commission_amount = self.delivery_amount * self.commission_rate
        self.driver_earnings = self.delivery_amount - self.commission_amount
        return self.commission_amount, self.driver_earnings

class Transaction(db.Model):
    __tablename__ = 'transactions'
    
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=False)
    transaction_type = db.Column(db.String(20), nullable=False)  # Changed to String
    amount = db.Column(db.Float, nullable=False)
    currency = db.Column(db.String(3), default='ZAR')
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    
    # Relationships
    order = db.relationship('Order', backref='transactions', lazy=True)

class WeeklySettlement(db.Model):
    __tablename__ = 'weekly_settlements'
    
    id = db.Column(db.Integer, primary_key=True)
    driver_id = db.Column(db.Integer, db.ForeignKey('drivers.id'), nullable=False)
    week_start = db.Column(db.Date, nullable=False)
    week_end = db.Column(db.Date, nullable=False)
    total_earnings = db.Column(db.Float, default=0.0)
    total_commission = db.Column(db.Float, default=0.0)
    amount_paid = db.Column(db.Float, default=0.0)
    balance = db.Column(db.Float, default=0.0)
    status = db.Column(db.String(20), default=CommissionStatus.PENDING.value)  # Changed to String
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    
    def calculate_totals(self):
        """Calculate weekly totals from commissions"""
        commissions = Commission.query.filter_by(
            driver_id=self.driver_id,
            week_start=self.week_start,
            week_end=self.week_end
        ).all()
        
        self.total_earnings = sum(comm.delivery_amount for comm in commissions)
        self.total_commission = sum(comm.commission_amount for comm in commissions)
        self.balance = self.total_commission - self.amount_paid
        
        return self.total_earnings, self.total_commission