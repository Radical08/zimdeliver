import requests
import math
from flask import current_app
import json

def calculate_distance(lat1, lon1, lat2, lon2):
    """
    Calculate distance between two coordinates using Haversine formula
    Returns distance in kilometers
    """
    try:
        # Convert coordinates to floats
        lat1, lon1, lat2, lon2 = float(lat1), float(lon1), float(lat2), float(lon2)
        
        # Haversine formula
        R = 6371  # Earth's radius in kilometers
        
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)
        
        a = (math.sin(dlat/2) * math.sin(dlat/2) +
             math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
             math.sin(dlon/2) * math.sin(dlon/2))
        
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
        distance = R * c
        
        return round(distance, 2)
        
    except Exception as e:
        current_app.logger.error(f"Error calculating distance: {str(e)}")
        return 0

def get_route(start_lat, start_lng, end_lat, end_lng):
    """
    Get route between two points using OpenStreetMap Nominatim
    Returns route polyline and distance
    """
    try:
        # Using OpenRouteService (free tier) for routing
        # You can get a free API key from https://openrouteservice.org/
        api_key = current_app.config.get('OPENROUTE_API_KEY')
        
        if api_key:
            url = "https://api.openrouteservice.org/v2/directions/driving-car"
            headers = {
                'Authorization': api_key,
                'Content-Type': 'application/json'
            }
            body = {
                "coordinates": [
                    [start_lng, start_lat],
                    [end_lng, end_lat]
                ]
            }
            
            response = requests.post(url, json=body, headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                route = data['features'][0]
                distance = route['properties']['segments'][0]['distance'] / 1000  # Convert to km
                duration = route['properties']['segments'][0]['duration'] / 60  # Convert to minutes
                
                return {
                    'distance_km': round(distance, 2),
                    'duration_min': round(duration, 2),
                    'polyline': route['geometry']
                }
        
        # Fallback: Use simple distance calculation
        distance = calculate_distance(start_lat, start_lng, end_lat, end_lng)
        return {
            'distance_km': distance,
            'duration_min': round(distance * 2, 2),  # Rough estimate: 2 min per km
            'polyline': None
        }
        
    except Exception as e:
        current_app.logger.error(f"Error getting route: {str(e)}")
        distance = calculate_distance(start_lat, start_lng, end_lat, end_lng)
        return {
            'distance_km': distance,
            'duration_min': round(distance * 2, 2),
            'polyline': None
        }

def geocode_address(address):
    """
    Geocode an address to coordinates using OpenStreetMap Nominatim
    """
    try:
        base_url = "https://nominatim.openstreetmap.org/search"
        params = {
            'q': address,
            'format': 'json',
            'limit': 1,
            'countrycodes': 'zw'  # Limit to Zimbabwe
        }
        
        response = requests.get(base_url, params=params)
        
        if response.status_code == 200:
            data = response.json()
            if data:
                location = data[0]
                return {
                    'lat': float(location['lat']),
                    'lng': float(location['lon']),
                    'address': location['display_name']
                }
        
        return None
        
    except Exception as e:
        current_app.logger.error(f"Error geocoding address: {str(e)}")
        return None

def reverse_geocode(lat, lng):
    """
    Reverse geocode coordinates to address
    """
    try:
        base_url = "https://nominatim.openstreetmap.org/reverse"
        params = {
            'lat': lat,
            'lon': lng,
            'format': 'json'
        }
        
        response = requests.get(base_url, params=params)
        
        if response.status_code == 200:
            data = response.json()
            return data.get('display_name', 'Address not found')
        
        return 'Address not found'
        
    except Exception as e:
        current_app.logger.error(f"Error reverse geocoding: {str(e)}")
        return 'Address not found'

def get_drivers_near_location(lat, lng, radius_km=10, limit=10):
    """
    Get drivers near a specific location
    """
    from app.models import Driver, UserStatus
    import math
    
    try:
        all_drivers = Driver.query.filter_by(
            status=UserStatus.ACTIVE,
            is_available=True
        ).all()
        
        nearby_drivers = []
        for driver in all_drivers:
            if driver.current_latitude and driver.current_longitude:
                distance = calculate_distance(lat, lng, driver.current_latitude, driver.current_longitude)
                if distance <= radius_km:
                    nearby_drivers.append({
                        'driver': driver,
                        'distance_km': distance
                    })
        
        # Sort by distance and limit results
        nearby_drivers.sort(key=lambda x: x['distance_km'])
        return nearby_drivers[:limit]
        
    except Exception as e:
        current_app.logger.error(f"Error finding nearby drivers: {str(e)}")
        return []

def estimate_delivery_time(distance_km, traffic_factor=1.2):
    """
    Estimate delivery time based on distance
    """
    # Base speed: 30 km/h in urban areas
    base_speed = 30
    base_time = (distance_km / base_speed) * 60  # Convert to minutes
    
    # Add traffic factor and fixed pickup/dropoff time
    estimated_time = (base_time * traffic_factor) + 10  # +10 minutes for pickup/dropoff
    
    return round(estimated_time)

def get_beitbridge_bounds():
    """
    Get bounding box for Beitbridge area
    """
    return {
        'north': -22.0,
        'south': -22.5,
        'east': 30.5,
        'west': 29.5
    }

def is_within_beitbridge(lat, lng):
    """
    Check if coordinates are within Beitbridge area
    """
    bounds = get_beitbridge_bounds()
    return (bounds['south'] <= lat <= bounds['north'] and 
            bounds['west'] <= lng <= bounds['east'])