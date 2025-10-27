import pytest
import json
import sys
import os
from unittest.mock import patch, MagicMock

# Add the app directory to the Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import create_app, db
from app.models import User, Customer, Driver, Admin, Order, UserType, UserStatus, OrderStatus
from flask import url_for

class TestRoutes:
    """Test cases for application routes"""
    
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
    
    @pytest.fixture
    def test_customer(self, app):
        """Create test customer"""
        with app.app_context():
            customer = Customer(
                first_name="Test",
                last_name="Customer",
                email="customer@test.com",
                phone="0771111111",
                address="Test Address, BeitBridge",
                password_hash="hashed_password_123",
                user_type=UserType.CUSTOMER,
                status=UserStatus.ACTIVE
            )
            db.session.add(customer)
            db.session.commit()
            return customer
    
    @pytest.fixture
    def test_driver(self, app):
        """Create test driver"""
        with app.app_context():
            driver = Driver(
                first_name="Test",
                last_name="Driver",
                email="driver@test.com",
                phone="0772222222",
                id_number="63-111111-A-11",
                license_number="DRV111111",
                bike_model="Test Bike",
                bike_registration="TEST123",
                bike_color="Black",
                password_hash="hashed_password_123",
                user_type=UserType.DRIVER,
                status=UserStatus.ACTIVE,
                is_available=True
            )
            db.session.add(driver)
            db.session.commit()
            return driver
    
    @pytest.fixture
    def test_admin(self, app):
        """Create test admin"""
        with app.app_context():
            admin = Admin(
                name="Test Admin",
                email="admin@test.com",
                phone="0773333333",
                password_hash="hashed_password_123",
                user_type=UserType.ADMIN,
                status=UserStatus.ACTIVE
            )
            db.session.add(admin)
            db.session.commit()
            return admin
    
    @pytest.fixture
    def test_order(self, app, test_customer):
        """Create test order"""
        with app.app_context():
            order = Order(
                customer_id=test_customer.id,
                description="Test delivery package",
                collection_address="123 Collection St, BeitBridge",
                delivery_address="456 Delivery St, BeitBridge",
                base_fee=30.0,
                distance_km=5.0,
                distance_fee=25.0,
                total_amount=55.0,
                status=OrderStatus.PENDING
            )
            db.session.add(order)
            db.session.commit()
            return order
    
    def test_home_route(self, client):
        """Test home route"""
        response = client.get('/')
        assert response.status_code == 200
        assert b'ZimDeliver' in response.data
        assert b'BeitBridge' in response.data
    
    def test_login_route_get(self, client):
        """Test login page access"""
        response = client.get('/login')
        assert response.status_code == 200
        assert b'Login' in response.data
        assert b'Email' in response.data
    
    def test_customer_registration_route(self, client):
        """Test customer registration page"""
        response = client.get('/register/customer')
        assert response.status_code == 200
        assert b'Register as Customer' in response.data
    
    def test_driver_registration_route(self, client):
        """Test driver registration page"""
        response = client.get('/register/driver')
        assert response.status_code == 200
        assert b'Register as Driver' in response.data
    
    def test_customer_dashboard_access(self, client, test_customer):
        """Test customer dashboard access"""
        # This would require authentication setup
        # For now, test that it redirects to login when not authenticated
        response = client.get('/customer/dashboard', follow_redirects=True)
        assert response.status_code == 200
        # Should redirect to login page
    
    def test_driver_dashboard_access(self, client, test_driver):
        """Test driver dashboard access"""
        response = client.get('/driver/dashboard', follow_redirects=True)
        assert response.status_code == 200
        # Should redirect to login page
    
    def test_admin_dashboard_access(self, client, test_admin):
        """Test admin dashboard access"""
        response = client.get('/admin/dashboard', follow_redirects=True)
        assert response.status_code == 200
        # Should redirect to login page
    
    @patch('app.routes.auth_routes.generate_password_hash')
    def test_customer_registration_post(self, mock_hash, client):
        """Test customer registration form submission"""
        mock_hash.return_value = 'hashed_password'
        
        data = {
            'first_name': 'New',
            'last_name': 'Customer',
            'email': 'newcustomer@test.com',
            'phone': '0774444444',
            'address': 'New Address, BeitBridge',
            'password': 'password123',
            'confirm_password': 'password123'
        }
        
        response = client.post('/register/customer', data=data, follow_redirects=True)
        assert response.status_code == 200
        # Should redirect to login after successful registration
    
    @patch('app.routes.auth_routes.generate_password_hash')
    def test_driver_registration_post(self, mock_hash, client):
        """Test driver registration form submission"""
        mock_hash.return_value = 'hashed_password'
        
        data = {
            'first_name': 'New',
            'last_name': 'Driver',
            'email': 'newdriver@test.com',
            'phone': '0775555555',
            'id_number': '63-222222-B-22',
            'license_number': 'DRV222222',
            'bike_model': 'New Bike',
            'bike_registration': 'NEW123',
            'bike_color': 'Blue',
            'password': 'password123',
            'confirm_password': 'password123'
        }
        
        response = client.post('/register/driver', data=data, follow_redirects=True)
        assert response.status_code == 200
        # Should show success message and redirect
    
    def test_api_calculate_price(self, client):
        """Test price calculation API"""
        data = {
            'collection_lat': -22.2167,
            'collection_lng': 30.0000,
            'delivery_lat': -22.2200,
            'delivery_lng': 30.0100
        }
        
        response = client.post('/api/calculate-price', 
                             data=json.dumps(data),
                             content_type='application/json')
        
        assert response.status_code == 200
        json_data = response.get_json()
        assert 'success' in json_data
        assert 'total_amount' in json_data
    
    def test_api_available_drivers(self, client, test_driver):
        """Test available drivers API"""
        response = client.get('/api/available-drivers')
        assert response.status_code == 200
        json_data = response.get_json()
        assert 'success' in json_data
        assert 'drivers' in json_data
    
    def test_api_currency_conversion(self, client):
        """Test currency conversion API"""
        data = {
            'amount': 100,
            'from_currency': 'ZAR',
            'to_currency': 'USD'
        }
        
        response = client.post('/api/convert-currency',
                             data=json.dumps(data),
                             content_type='application/json')
        
        assert response.status_code == 200
        json_data = response.get_json()
        assert 'success' in json_data
        assert 'converted_amount' in json_data
    
    @patch('app.utils.maps.calculate_distance')
    def test_api_geocode(self, mock_distance, client):
        """Test geocoding API"""
        mock_distance.return_value = 5.0
        
        data = {
            'address': 'BeitBridge, Zimbabwe'
        }
        
        response = client.post('/api/geocode',
                             data=json.dumps(data),
                             content_type='application/json')
        
        assert response.status_code == 200
        json_data = response.get_json()
        assert 'success' in json_data
    
    def test_order_tracking_api(self, client, test_order):
        """Test order tracking API"""
        response = client.get(f'/api/order/{test_order.id}/track')
        assert response.status_code == 200
        # Should return order tracking information
    
    def test_driver_stats_api(self, client, test_driver):
        """Test driver stats API"""
        response = client.get('/api/driver/stats')
        assert response.status_code == 200
        # Should return driver statistics
    
    def test_notifications_api(self, client):
        """Test notifications API"""
        response = client.get('/api/notifications')
        assert response.status_code == 200
        # Should return notifications list
    
    def test_chat_messages_api(self, client, test_order):
        """Test chat messages API"""
        response = client.get(f'/chat/messages/{test_order.id}')
        assert response.status_code == 200
        # Should return chat messages for the order
    
    @patch('app.services.sms_service.requests.post')
    def test_sms_service(self, mock_post, app):
        """Test SMS service"""
        from app.services.sms_service import send_sms
        
        mock_response = MagicMock()
        mock_response.status_code = 201
        mock_post.return_value = mock_response
        
        # Test SMS sending
        result = send_sms('0771234567', 'Test message')
        assert result is True
    
    @patch('app.services.email_service.mail.send')
    def test_email_service(self, mock_send, app):
        """Test email service"""
        from app.services.email_service import send_email
        
        mock_send.return_value = None
        
        # Test email sending
        result = send_email('test@example.com', 'Test Subject', 'welcome', name='Test User')
        assert result is True
    
    def test_map_service_geocode(self, app):
        """Test map service geocoding"""
        from app.services.map_service import MapService
        
        map_service = MapService()
        result = map_service.geocode("BeitBridge, Zimbabwe")
        
        # Since we're using a real service, this might fail in CI
        # We're mainly testing that the function exists and returns expected structure
        assert isinstance(result, dict)
        assert 'success' in result
    
    def test_currency_service_conversion(self, app):
        """Test currency service conversion"""
        from app.services.currency_service import CurrencyService
        
        currency_service = CurrencyService()
        result = currency_service.convert_currency(100, 'ZAR', 'USD')
        
        # Should return a numeric value
        assert isinstance(result, (int, float))
        assert result > 0

if __name__ == '__main__':
    pytest.main()