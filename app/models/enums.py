from enum import Enum

class UserType(Enum):
    ADMIN = "admin"
    CUSTOMER = "customer"
    DRIVER = "driver"

class UserStatus(Enum):
    PENDING = "pending"
    ACTIVE = "active"
    SUSPENDED = "suspended"
    REJECTED = "rejected"

class OrderStatus(Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    COLLECTED = "collected"
    IN_TRANSIT = "in_transit"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"
    COMPLETED = "completed"

class PaymentStatus(Enum):
    PENDING = "pending"
    PAID = "paid"
    FAILED = "failed"

class CommissionStatus(Enum):
    PENDING = "pending"
    PAID = "paid"
    OVERDUE = "overdue"

class TransactionType(Enum):
    COMMISSION = "commission"
    PAYMENT = "payment"
    FEE = "fee"

class MessageType(Enum):
    TEXT = "text"
    VOICE = "voice"
    IMAGE = "image"
    SYSTEM = "system"

class NotificationType(Enum):
    ORDER_UPDATE = "order_update"
    NEW_ORDER = "new_order"
    PAYMENT = "payment"
    SYSTEM = "system"