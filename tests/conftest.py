import pytest
import os
import sys
from datetime import datetime

# Add the app directory to the Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import create_app, db
from app.models import User, Customer, Driver, Admin, Order, UserType, UserStatus

@pytest.fixture(scope='session')
def app():
    """Create and configure a testing app"""
    app = create_app('testing')
    
    # Set test configuration
    app.config.update({
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
        'WTF_CSRF_ENABLED': False,
        'SECRET_KEY': 'test-secret-key'
    })
    
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()

@pytest.fixture(scope='session')
def client(app):
    """Create test client"""
    return app.test_client()

@pytest.fixture(scope='session')
def runner(app):
    """Create test CLI runner"""
    return app.test_cli_runner()

@pytest.fixture
def init_database(app):
    """Initialize database with test data"""
    with app.app_context():
        # Create test customer
        customer = Customer(
            first_name="Test",
            last_name="Customer",
            email="test.customer@example.com",
            phone="0771111111",
            address="123 Test Street, BeitBridge",
            password_hash="hashed_password",
            user_type=UserType.CUSTOMER,
            status=UserStatus.ACTIVE,
            created_at=datetime.utcnow()
        )
        db.session.add(customer)
        
        # Create test driver
        driver = Driver(
            first_name="Test",
            last_name="Driver",
            email="test.driver@example.com",
            phone="0772222222",
            id_number="63-111111-A-11",
            license_number="DRV111111",
            bike_model="Honda CG125",
            bike_registration="TEST123",
            bike_color="Red",
            password_hash="hashed_password",
            user_type=UserType.DRIVER,
            status=UserStatus.ACTIVE,
            is_available=True,
            created_at=datetime.utcnow()
        )
        db.session.add(driver)
        
        # Create test admin
        admin = Admin(
            name="Test Admin",
            email="admin@example.com",
            phone="0773333333",
            password_hash="hashed_password",
            user_type=UserType.ADMIN,
            status=UserStatus.ACTIVE,
            created_at=datetime.utcnow()
        )
        db.session.add(admin)
        
        # Create test order
        order = Order(
            customer_id=1,
            description="Test delivery package",
            collection_address="123 Collection Street, BeitBridge",
            delivery_address="456 Delivery Street, BeitBridge",
            base_fee=30.0,
            distance_km=5.0,
            distance_fee=25.0,
            total_amount=55.0,
            status=UserStatus.PENDING,
            created_at=datetime.utcnow()
        )
        db.session.add(order)
        
        db.session.commit()
        
        yield db
        
        db.session.remove()

@pytest.fixture
def auth_client(client, init_database):
    """Create authenticated test client"""
    # This would need to be implemented based on your auth system
    # For now, return the regular client
    return client

@pytest.fixture
def sample_order_data():
    """Sample order data for testing"""
    return {
        'description': 'Test delivery package',
        'collection_address': '123 Collection St, BeitBridge',
        'delivery_address': '456 Delivery St, BeitBridge',
        'collection_latitude': -22.2167,
        'collection_longitude': 30.0000,
        'delivery_latitude': -22.2200,
        'delivery_longitude': 30.0100
    }

@pytest.fixture
def sample_customer_data():
    """Sample customer registration data"""
    return {
        'first_name': 'John',
        'last_name': 'Doe',
        'email': 'john.doe@example.com',
        'phone': '0774444444',
        'address': '789 Customer St, BeitBridge',
        'password': 'TestPass123!',
        'confirm_password': 'TestPass123!'
    }

@pytest.fixture
def sample_driver_data():
    """Sample driver registration data"""
    return {
        'first_name': 'Mike',
        'last_name': 'Driver',
        'email': 'mike.driver@example.com',
        'phone': '0775555555',
        'id_number': '63-333333-C-33',
        'license_number': 'DRV333333',
        'bike_model': 'Yamaha Crypton',
        'bike_registration': 'DRV555',
        'bike_color': 'Blue',
        'password': 'TestPass123!',
        'confirm_password': 'TestPass123!'
    }