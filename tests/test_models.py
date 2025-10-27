import pytest
import sys
import os
from datetime import datetime, timedelta

# Add the app directory to the Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import create_app, db
from app.models import User, Customer, Driver, Admin, Order, OrderItem, Delivery, Commission, ChatRoom, Message, Notification, WeeklySettlement  # Added WeeklySettlement
from app.models import UserType, UserStatus, OrderStatus, PaymentStatus, MessageType, NotificationType, CommissionStatus

class TestModels:
    """Test cases for database models"""
    
    @pytest.fixture
    def app(self):
        """Create test app"""
        app = create_app('testing')
        with app.app_context():
            db.create_all()
            yield app
            db.session.remove()
            db.drop_all()
    
    @pytest.fixture
    def client(self, app):
        """Create test client"""
        return app.test_client()
    
    def test_user_creation(self, app):
        """Test user creation"""
        with app.app_context():
            # Create a customer user
            customer = Customer(
                first_name="John",
                last_name="Doe",
                email="john@example.com",
                phone="0771234567",
                address="123 Main St, BeitBridge",
                password_hash="hashed_password",
                user_type=UserType.CUSTOMER,
                status=UserStatus.ACTIVE
            )
            db.session.add(customer)
            db.session.commit()
            
            assert customer.id is not None
            assert customer.email == "john@example.com"
            assert customer.user_type == UserType.CUSTOMER
            assert customer.status == UserStatus.ACTIVE
    
    def test_driver_creation(self, app):
        """Test driver creation"""
        with app.app_context():
            driver = Driver(
                first_name="Mike",
                last_name="Driver",
                email="mike@example.com",
                phone="0777654321",
                id_number="63-123456-A-12",
                license_number="DRV123456",
                bike_model="Honda CG125",
                bike_registration="ABC1234",
                bike_color="Red",
                password_hash="hashed_password",
                user_type=UserType.DRIVER,
                status=UserStatus.PENDING
            )
            db.session.add(driver)
            db.session.commit()
            
            assert driver.id is not None
            assert driver.bike_model == "Honda CG125"
            assert driver.user_type == UserType.DRIVER
            assert driver.status == UserStatus.PENDING
    
    def test_order_creation(self, app):
        """Test order creation"""
        with app.app_context():
            # Create customer first
            customer = Customer(
                first_name="John",
                last_name="Doe",
                email="john@example.com",
                phone="0771234567",
                address="123 Main St, BeitBridge",
                password_hash="hashed_password",
                user_type=UserType.CUSTOMER,
                status=UserStatus.ACTIVE
            )
            db.session.add(customer)
            db.session.commit()
            
            # Create order
            order = Order(
                customer_id=customer.id,
                description="Test delivery package",
                collection_address="Collection Point, BeitBridge",
                delivery_address="Delivery Point, BeitBridge",
                base_fee=30.0,
                distance_km=5.0,
                distance_fee=25.0,
                total_amount=55.0,
                status=OrderStatus.PENDING
            )
            db.session.add(order)
            db.session.commit()
            
            assert order.id is not None
            assert order.customer_id == customer.id
            assert order.total_amount == 55.0
            assert order.status == OrderStatus.PENDING
    
    def test_order_total_calculation(self, app):
        """Test order total calculation"""
        with app.app_context():
            order = Order(
                base_fee=30.0,
                distance_km=10.0
            )
            
            # Test calculation with rate of R5 per km
            total = order.calculate_total(rate_per_km=5.0)
            
            assert total == 80.0  # 30 + (10 * 5)
            assert order.distance_fee == 50.0
            assert order.total_amount == 80.0
    
    def test_commission_calculation(self, app):
        """Test commission calculation"""
        with app.app_context():
            commission = Commission(
                delivery_amount=100.0,
                commission_rate=0.15
            )
            
            commission_amount, driver_earnings = commission.calculate_earnings()
            
            assert commission_amount == 15.0
            assert driver_earnings == 85.0
            assert commission.commission_amount == 15.0
            assert commission.driver_earnings == 85.0
    
    def test_delivery_relationship(self, app):
        """Test delivery relationships"""
        with app.app_context():
            # Create customer
            customer = Customer(
                first_name="John",
                last_name="Doe",
                email="john@example.com",
                phone="0771234567",
                address="123 Main St, BeitBridge",
                password_hash="hashed_password",
                user_type=UserType.CUSTOMER
            )
            
            # Create driver
            driver = Driver(
                first_name="Mike",
                last_name="Driver",
                email="mike@example.com",
                phone="0777654321",
                id_number="63-123456-A-12",
                license_number="DRV123456",
                bike_model="Honda CG125",
                bike_registration="ABC1234",
                password_hash="hashed_password",
                user_type=UserType.DRIVER
            )
            
            db.session.add_all([customer, driver])
            db.session.commit()
            
            # Create order
            order = Order(
                customer_id=customer.id,
                description="Test delivery",
                collection_address="Collection Point",
                delivery_address="Delivery Point",
                total_amount=55.0
            )
            db.session.add(order)
            db.session.commit()
            
            # Create delivery
            delivery = Delivery(
                order_id=order.id,
                driver_id=driver.id,
                accepted_at=datetime.utcnow()
            )
            db.session.add(delivery)
            db.session.commit()
            
            # Test relationships
            assert delivery.order.customer_id == customer.id
            assert delivery.driver.id == driver.id
            assert order.delivery.driver_id == driver.id
    
    def test_chat_room_creation(self, app):
        """Test chat room creation"""
        with app.app_context():
            # Create customer and driver
            customer = Customer(
                first_name="John", last_name="Doe", email="john@example.com",
                phone="0771234567", address="123 Main St", password_hash="hash",
                user_type=UserType.CUSTOMER
            )
            driver = Driver(
                first_name="Mike", last_name="Driver", email="mike@example.com",
                phone="0777654321", id_number="63-123456-A-12", license_number="DRV123456",
                bike_model="Honda CG125", bike_registration="ABC1234", password_hash="hash",
                user_type=UserType.DRIVER
            )
            db.session.add_all([customer, driver])
            db.session.commit()
            
            # Create order
            order = Order(
                customer_id=customer.id,
                description="Test order",
                collection_address="Collection",
                delivery_address="Delivery",
                total_amount=50.0
            )
            db.session.add(order)
            db.session.commit()
            
            # Create chat room
            chat_room = ChatRoom(
                order_id=order.id,
                customer_id=customer.id,
                driver_id=driver.id
            )
            db.session.add(chat_room)
            db.session.commit()
            
            # Test message creation
            message = Message(
                chat_room_id=chat_room.id,
                sender_id=customer.id,
                message_type=MessageType.TEXT,
                content="Hello, driver!"
            )
            db.session.add(message)
            db.session.commit()
            
            assert chat_room.id is not None
            assert message.chat_room_id == chat_room.id
            assert message.sender_id == customer.id
            assert message.content == "Hello, driver!"
    
    def test_notification_creation(self, app):
        """Test notification creation"""
        with app.app_context():
            customer = Customer(
                first_name="John", last_name="Doe", email="john@example.com",
                phone="0771234567", address="123 Main St", password_hash="hash",
                user_type=UserType.CUSTOMER
            )
            db.session.add(customer)
            db.session.commit()
            
            notification = Notification(
                user_id=customer.id,
                notification_type=NotificationType.ORDER_UPDATE,
                title="Order Update",
                message="Your order has been accepted by a driver",
                related_id=1
            )
            db.session.add(notification)
            db.session.commit()
            
            assert notification.id is not None
            assert notification.user_id == customer.id
            assert notification.notification_type == NotificationType.ORDER_UPDATE
            assert not notification.is_read
    
    def test_weekly_settlement_calculation(self, app):
        """Test weekly settlement calculation"""
        with app.app_context():
            driver = Driver(
                first_name="Mike", last_name="Driver", email="mike@example.com",
                phone="0777654321", id_number="63-123456-A-12", license_number="DRV123456",
                bike_model="Honda CG125", bike_registration="ABC1234", password_hash="hash",
                user_type=UserType.DRIVER
            )
            db.session.add(driver)
            db.session.commit()
            
            # Create commissions for the driver
            week_start = datetime.now().date() - timedelta(days=datetime.now().weekday())
            week_end = week_start + timedelta(days=6)
            
            commissions = [
                Commission(
                    driver_id=driver.id,
                    order_id=1,
                    delivery_amount=100.0,
                    commission_rate=0.15,
                    week_start=week_start,
                    week_end=week_end
                ),
                Commission(
                    driver_id=driver.id,
                    order_id=2,
                    delivery_amount=150.0,
                    commission_rate=0.15,
                    week_start=week_start,
                    week_end=week_end
                )
            ]
            
            for commission in commissions:
                commission.calculate_earnings()
                db.session.add(commission)
            
            db.session.commit()
            
            # Create weekly settlement
            settlement = WeeklySettlement(  # Now WeeklySettlement is imported
                driver_id=driver.id,
                week_start=week_start,
                week_end=week_end
            )
            db.session.add(settlement)
            db.session.commit()
            
            # Calculate totals
            total_earnings, total_commission = settlement.calculate_totals()
            
            assert total_earnings == 250.0  # 100 + 150
            assert total_commission == 37.5  # (100 * 0.15) + (150 * 0.15)
            assert settlement.balance == 37.5  # No payments made yet

if __name__ == '__main__':
    pytest.main()