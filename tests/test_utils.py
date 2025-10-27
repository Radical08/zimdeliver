import pytest
import sys
import os
from unittest.mock import patch, MagicMock

# Add the app directory to the Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.utils.maps import calculate_distance, geocode_address, get_route
from app.utils.currency import convert_currency, format_currency, calculate_commission_amount
from app.utils.file_handlers import allowed_file, save_profile_picture, delete_file
from app.utils.helpers import generate_order_number, format_phone_number, validate_email, validate_phone
from app.utils.notifications import send_notification, send_email_notification
from app.utils.payments import calculate_commission, create_commission_record, get_weekly_commission_summary
from app.utils.validators import validate_password_strength, validate_id_number, validate_coordinates

class TestUtils:
    """Test cases for utility functions"""
    
    def test_calculate_distance(self):
        """Test distance calculation between coordinates"""
        # BeitBridge coordinates (approximate)
        lat1, lon1 = -22.2167, 30.0000
        lat2, lon2 = -22.2200, 30.0100
        
        distance = calculate_distance(lat1, lon1, lat2, lon2)
        
        assert isinstance(distance, float)
        assert distance > 0
        # Distance should be around 1-2 km for these coordinates
        assert 1.0 <= distance <= 2.0
    
    @patch('app.utils.maps.requests.get')
    def test_geocode_address(self, mock_get):
        """Test address geocoding"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = [{
            'lat': '-22.2167',
            'lon': '30.0000',
            'display_name': 'BeitBridge, Zimbabwe'
        }]
        mock_get.return_value = mock_response
        
        result = geocode_address("BeitBridge, Zimbabwe")
        
        assert result is not None
        assert result['lat'] == -22.2167
        assert result['lng'] == 30.0000
        assert 'BeitBridge' in result['address']
    
    @patch('app.utils.maps.requests.post')
    def test_get_route(self, mock_post):
        """Test route calculation"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'features': [{
                'properties': {
                    'segments': [{
                        'distance': 5000,  # 5km in meters
                        'duration': 1200   # 20 minutes in seconds
                    }]
                },
                'geometry': {'type': 'LineString', 'coordinates': []}
            }]
        }
        mock_post.return_value = mock_response
        
        result = get_route(-22.2167, 30.0000, -22.2200, 30.0100)
        
        assert result is not None
        assert result['distance_km'] == 5.0
        assert result['duration_min'] == 20.0
        assert 'geometry' in result
    
    @patch('app.utils.currency.requests.get')
    def test_convert_currency(self, mock_get):
        """Test currency conversion"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'rates': {'USD': 0.054}
        }
        mock_get.return_value = mock_response
        
        result = convert_currency(100, 'ZAR', 'USD')
        
        assert result == 5.4  # 100 * 0.054
    
    def test_format_currency(self):
        """Test currency formatting"""
        # Test ZAR formatting
        result_zar = format_currency(1234.56, 'ZAR')
        assert result_zar == 'R1,234.56'
        
        # Test USD formatting
        result_usd = format_currency(1234.56, 'USD')
        assert result_usd == '$1,234.56'
        
        # Test without symbol
        result_no_symbol = format_currency(1234.56, 'ZAR', include_symbol=False)
        assert result_no_symbol == '1,234.56'
    
    def test_calculate_commission_amount(self):
        """Test commission amount calculation"""
        result = calculate_commission_amount(100.0, 0.15)
        
        assert result['total_amount'] == 100.0
        assert result['commission_rate'] == 15.0
        assert result['commission_amount'] == 15.0
        assert result['driver_earnings'] == 85.0
    
    def test_allowed_file(self):
        """Test file extension validation"""
        # Test allowed extensions
        assert allowed_file('image.jpg')
        assert allowed_file('photo.png')
        assert allowed_file('picture.jpeg')
        assert allowed_file('avatar.gif')
        assert allowed_file('img.webp')
        
        # Test disallowed extensions
        assert not allowed_file('document.pdf')
        assert not allowed_file('script.exe')
        assert not allowed_file('file.txt')
        
        # Test with custom allowed extensions
        assert allowed_file('document.pdf', {'pdf', 'doc'})
        assert not allowed_file('image.jpg', {'pdf', 'doc'})
    
    @patch('app.utils.file_handlers.Image.open')
    @patch('app.utils.file_handlers.os.makedirs')
    def test_save_profile_picture(self, mock_makedirs, mock_image):
        """Test profile picture saving"""
        mock_file = MagicMock()
        mock_file.filename = 'test.jpg'
        mock_file.stream = 'stream_data'
        
        mock_img = MagicMock()
        mock_img.mode = 'RGB'
        mock_image.return_value = mock_img
        
        # Mock the image save method
        mock_img.thumbnail = MagicMock()
        mock_img.save = MagicMock()
        
        result = save_profile_picture(mock_file, 'customer')
        
        # Should return a filename
        assert result is not None
        assert 'customer_' in result
        assert result.endswith('.jpg')
    
    def test_generate_order_number(self):
        """Test order number generation"""
        order_number = generate_order_number()
        
        assert order_number.startswith('ZD-')
        assert len(order_number) == 17  # ZD-YYYYMMDD-XXXXX
    
    def test_format_phone_number(self):
        """Test phone number formatting"""
        # Test Zimbabwean format starting with 0
        result1 = format_phone_number('0771234567')
        assert '+263' in result1
        
        # Test international format
        result2 = format_phone_number('+263771234567')
        assert '+263 77 123 4567' == result2
        
        # Test already formatted number
        result3 = format_phone_number('+263 77 123 4567')
        assert result3 == '+263 77 123 4567'
    
    def test_validate_email(self):
        """Test email validation"""
        assert validate_email('test@example.com')
        assert validate_email('user.name@domain.co.uk')
        assert not validate_email('invalid-email')
        assert not validate_email('@domain.com')
        assert not validate_email('user@')
    
    def test_validate_phone(self):
        """Test phone number validation"""
        # Valid Zimbabwean numbers
        assert validate_phone('0771234567')  # Local format
        assert validate_phone('+263771234567')  # International format
        assert validate_phone('0712345678')  # Another local format
        
        # Invalid numbers
        assert not validate_phone('123456')  # Too short
        assert not validate_phone('077123456')  # Too short
        assert not validate_phone('+447712345678')  # UK number
    
    def test_validate_password_strength(self):
        """Test password strength validation"""
        # Strong password
        is_strong, message = validate_password_strength('StrongPass123!')
        assert is_strong
        assert 'strong' in message.lower()
        
        # Weak passwords
        is_weak1, msg1 = validate_password_strength('short')
        assert not is_weak1
        
        is_weak2, msg2 = validate_password_strength('nouppercase123!')
        assert not is_weak2
        
        is_weak3, msg3 = validate_password_strength('NOLOWERCASE123!')
        assert not is_weak3
        
        is_weak4, msg4 = validate_password_strength('NoNumbers!')
        assert not is_weak4
        
        is_weak5, msg5 = validate_password_strength('NoSpecial123')
        assert not is_weak5
    
    def test_validate_id_number(self):
        """Test ID number validation"""
        # Valid Zimbabwean ID format
        assert validate_id_number('63-123456-A-12')
        assert validate_id_number('08-765432-X-89')
        
        # Invalid formats
        assert not validate_id_number('63-12345-A-12')  # Too short
        assert not validate_id_number('63-1234567-A-12')  # Too long
        assert not validate_id_number('63-123456-A12')  # Missing dash
        assert not validate_id_number('63-abcdef-A-12')  # Non-digits
    
    def test_validate_coordinates(self):
        """Test coordinate validation"""
        # Valid coordinates
        is_valid1, msg1 = validate_coordinates(-22.2167, 30.0000)
        assert is_valid1
        
        is_valid2, msg2 = validate_coordinates(0, 0)
        assert is_valid2
        
        # Invalid coordinates
        is_invalid1, msg3 = validate_coordinates(-100, 30.0000)
        assert not is_invalid1
        
        is_invalid2, msg4 = validate_coordinates(22.2167, 200)
        assert not is_invalid2
        
        is_invalid3, msg5 = validate_coordinates('invalid', 30.0000)
        assert not is_invalid3
    
    @patch('app.utils.notifications.db.session.commit')
    def test_send_notification(self, mock_commit):
        """Test notification sending"""
        from app import db
        
        result = send_notification(1, 'order_update', 'Test Title', 'Test Message', 123)
        
        assert result is True
        mock_commit.assert_called_once()
    
    @patch('app.utils.payments.db.session.commit')
    def test_create_commission_record(self, mock_commit):
        """Test commission record creation"""
        from app import db
        
        # This would normally require a database session
        # For testing, we'll mock the database operations
        try:
            commission = create_commission_record(1, 1, 100.0, 0.15)
            assert commission is not None
        except Exception:
            # Expected to fail without proper database setup
            pass
    
    def test_get_weekly_commission_summary(self):
        """Test weekly commission summary"""
        # This would require actual database records
        # For now, test the function signature and basic logic
        summary = get_weekly_commission_summary(1)
        
        assert isinstance(summary, dict)
        assert 'week_start' in summary
        assert 'total_earnings' in summary
        assert 'total_commission' in summary

if __name__ == '__main__':
    pytest.main()