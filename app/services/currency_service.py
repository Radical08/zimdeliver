import requests
from flask import current_app
from datetime import datetime, timedelta
import json

class CurrencyService:
    """Service for currency conversion and exchange rates"""
    
    def __init__(self):
        self.cache = {}
        self.cache_time = None
        self.cache_duration = 3600  # 1 hour
    
    def get_exchange_rates(self, base_currency='ZAR'):
        """Get current exchange rates"""
        # Check cache first
        if (self.cache_time and 
            (datetime.now() - self.cache_time).total_seconds() < self.cache_duration and
            base_currency in self.cache):
            return self.cache[base_currency]
        
        try:
            # Try Frankfurter API (free)
            url = f"https://api.frankfurter.app/latest?from={base_currency}"
            response = requests.get(url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                rates = data['rates']
                
                # Cache the result
                self.cache[base_currency] = rates
                self.cache_time = datetime.now()
                
                return rates
            
            # Fallback to hardcoded rates
            return self.get_fallback_rates(base_currency)
            
        except Exception as e:
            current_app.logger.error(f"Error fetching exchange rates: {str(e)}")
            return self.get_fallback_rates(base_currency)
    
    def get_fallback_rates(self, base_currency='ZAR'):
        """Get fallback exchange rates (updated periodically)"""
        fallback_rates = {
            'ZAR': {
                'USD': 0.054,
                'EUR': 0.049,
                'GBP': 0.042,
                'BWP': 0.72,  # Botswana Pula
                'ZMW': 1.45   # Zambian Kwacha
            },
            'USD': {
                'ZAR': 18.52,
                'EUR': 0.91,
                'GBP': 0.78
            },
            'EUR': {
                'ZAR': 20.41,
                'USD': 1.10,
                'GBP': 0.86
            }
        }
        
        return fallback_rates.get(base_currency, {})
    
    def convert_currency(self, amount, from_currency, to_currency):
        """Convert amount from one currency to another"""
        if from_currency == to_currency:
            return amount
        
        rates = self.get_exchange_rates(from_currency)
        rate = rates.get(to_currency)
        
        if rate:
            return round(amount * rate, 2)
        else:
            # Try reverse conversion
            reverse_rates = self.get_exchange_rates(to_currency)
            reverse_rate = reverse_rates.get(from_currency)
            
            if reverse_rate:
                return round(amount / reverse_rate, 2)
            else:
                return amount
    
    def format_currency(self, amount, currency='ZAR', include_symbol=True):
        """Format currency amount with proper formatting"""
        currency_config = {
            'ZAR': {'symbol': 'R', 'decimal_places': 2},
            'USD': {'symbol': '$', 'decimal_places': 2},
            'EUR': {'symbol': '€', 'decimal_places': 2},
            'GBP': {'symbol': '£', 'decimal_places': 2},
            'BWP': {'symbol': 'P', 'decimal_places': 2},
            'ZMW': {'symbol': 'ZK', 'decimal_places': 2}
        }
        
        config = currency_config.get(currency, {'symbol': currency, 'decimal_places': 2})
        
        if include_symbol:
            return f"{config['symbol']}{amount:,.{config['decimal_places']}f}"
        else:
            return f"{amount:,.{config['decimal_places']}f}"
    
    def calculate_delivery_cost(self, distance_km, base_fee=30, rate_per_km=5):
        """Calculate delivery cost based on distance"""
        distance_fee = distance_km * rate_per_km
        total = base_fee + distance_fee
        
        return {
            'base_fee': base_fee,
            'distance_fee': round(distance_fee, 2),
            'total': round(total, 2),
            'distance_km': round(distance_km, 2),
            'currency': 'ZAR'
        }
    
    def calculate_commission(self, amount, commission_rate=0.15):
        """Calculate commission breakdown"""
        commission_amount = amount * commission_rate
        driver_earnings = amount - commission_amount
        
        return {
            'total_amount': amount,
            'commission_rate': commission_rate * 100,  # Percentage
            'commission_amount': round(commission_amount, 2),
            'driver_earnings': round(driver_earnings, 2)
        }
    
    def get_currency_options(self):
        """Get supported currencies for the app"""
        return [
            {'code': 'ZAR', 'name': 'South African Rand', 'symbol': 'R', 'default': True},
            {'code': 'USD', 'name': 'US Dollar', 'symbol': '$', 'default': False},
            {'code': 'EUR', 'name': 'Euro', 'symbol': '€', 'default': False},
            {'code': 'GBP', 'name': 'British Pound', 'symbol': '£', 'default': False},
            {'code': 'BWP', 'name': 'Botswana Pula', 'symbol': 'P', 'default': False},
            {'code': 'ZMW', 'name': 'Zambian Kwacha', 'symbol': 'ZK', 'default': False}
        ]

# Global instance
currency_service = CurrencyService()