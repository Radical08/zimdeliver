import requests
from flask import current_app
from datetime import datetime, timedelta
import json

# Cache for exchange rates
_exchange_rates_cache = {}
_cache_timestamp = None
CACHE_DURATION = 3600  # 1 hour in seconds

def convert_currency(amount, from_currency='ZAR', to_currency='USD'):
    """
    Convert currency using free exchange rate API
    """
    try:
        # Check cache first
        cache_key = f"{from_currency}_{to_currency}"
        current_time = datetime.now()
        
        if (_cache_timestamp and 
            (current_time - _cache_timestamp).total_seconds() < CACHE_DURATION and
            cache_key in _exchange_rates_cache):
            rate = _exchange_rates_cache[cache_key]
            return round(amount * rate, 2)
        
        # Use free currency API (Example: Frankfurter API)
        url = f"https://api.frankfurter.app/latest?from={from_currency}&to={to_currency}"
        
        response = requests.get(url, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            rate = data['rates'].get(to_currency)
            
            if rate:
                # Update cache
                _exchange_rates_cache[cache_key] = rate
                _cache_timestamp = current_time
                
                return round(amount * rate, 2)
        
        # Fallback: Use hardcoded rates (update periodically)
        fallback_rates = {
            'ZAR_USD': 0.054,
            'ZAR_EUR': 0.049,
            'ZAR_GBP': 0.042,
            'USD_ZAR': 18.52,
            'EUR_ZAR': 20.41,
            'GBP_ZAR': 23.81
        }
        
        fallback_key = f"{from_currency}_{to_currency}"
        if fallback_key in fallback_rates:
            return round(amount * fallback_rates[fallback_key], 2)
        
        # If no rate found, return original amount
        return amount
        
    except Exception as e:
        current_app.logger.error(f"Error converting currency: {str(e)}")
        return amount

def format_currency(amount, currency='ZAR'):
    """
    Format currency amount with proper symbol
    """
    currency_symbols = {
        'ZAR': 'R',
        'USD': '$',
        'EUR': '€',
        'GBP': '£'
    }
    
    symbol = currency_symbols.get(currency, currency)
    return f"{symbol}{amount:,.2f}"

def get_supported_currencies():
    """
    Get list of supported currencies
    """
    return [
        {'code': 'ZAR', 'name': 'South African Rand', 'symbol': 'R'},
        {'code': 'USD', 'name': 'US Dollar', 'symbol': '$'},
        {'code': 'EUR', 'name': 'Euro', 'symbol': '€'},
        {'code': 'GBP', 'name': 'British Pound', 'symbol': '£'}
    ]

def calculate_commission_amount(amount, commission_rate=0.15):
    """
    Calculate commission amount
    """
    commission = amount * commission_rate
    driver_earnings = amount - commission
    return {
        'total_amount': amount,
        'commission_rate': commission_rate * 100,  # Percentage
        'commission_amount': round(commission, 2),
        'driver_earnings': round(driver_earnings, 2)
    }

def get_exchange_rates(base_currency='ZAR'):
    """
    Get current exchange rates for multiple currencies
    """
    try:
        url = f"https://api.frankfurter.app/latest?from={base_currency}"
        
        response = requests.get(url, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            return data['rates']
        
        # Fallback rates
        return {
            'USD': 0.054,
            'EUR': 0.049,
            'GBP': 0.042
        }
        
    except Exception as e:
        current_app.logger.error(f"Error getting exchange rates: {str(e)}")
        return {
            'USD': 0.054,
            'EUR': 0.049,
            'GBP': 0.042
        }