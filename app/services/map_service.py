import requests
from flask import current_app
import json

class MapService:
    """Service for handling map-related operations"""
    
    def __init__(self):
        self.provider = current_app.config.get('MAP_PROVIDER', 'openstreetmap')
    
    def geocode(self, address):
        """Geocode address to coordinates"""
        if self.provider == 'openstreetmap':
            return self._geocode_osm(address)
        else:
            return self._geocode_osm(address)  # Fallback to OSM
    
    def _geocode_osm(self, address):
        """Geocode using OpenStreetMap Nominatim"""
        try:
            base_url = "https://nominatim.openstreetmap.org/search"
            params = {
                'q': address + ", Beitbridge, Zimbabwe",
                'format': 'json',
                'limit': 1,
                'countrycodes': 'zw'
            }
            
            response = requests.get(base_url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data:
                    location = data[0]
                    return {
                        'success': True,
                        'lat': float(location['lat']),
                        'lng': float(location['lon']),
                        'address': location['display_name'],
                        'provider': 'openstreetmap'
                    }
            
            return {
                'success': False,
                'error': 'Address not found'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def reverse_geocode(self, lat, lng):
        """Reverse geocode coordinates to address"""
        try:
            base_url = "https://nominatim.openstreetmap.org/reverse"
            params = {
                'lat': lat,
                'lon': lng,
                'format': 'json'
            }
            
            response = requests.get(base_url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                return {
                    'success': True,
                    'address': data.get('display_name', 'Address not found'),
                    'provider': 'openstreetmap'
                }
            
            return {
                'success': False,
                'error': 'Reverse geocoding failed'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_route(self, start_lat, start_lng, end_lat, end_lng, profile='driving'):
        """Get route between two points"""
        try:
            # Using OpenRouteService for better routing
            api_key = current_app.config.get('OPENROUTE_API_KEY')
            
            if api_key:
                url = f"https://api.openrouteservice.org/v2/directions/{profile}"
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
                
                response = requests.post(url, json=body, headers=headers, timeout=10)
                
                if response.status_code == 200:
                    data = response.json()
                    route = data['features'][0]
                    
                    return {
                        'success': True,
                        'distance': route['properties']['segments'][0]['distance'] / 1000,  # km
                        'duration': route['properties']['segments'][0]['duration'] / 60,   # minutes
                        'geometry': route['geometry'],
                        'provider': 'openrouteservice'
                    }
            
            # Fallback: Use OSRM (Open Source Routing Machine)
            return self._get_route_osrm(start_lat, start_lng, end_lat, end_lng)
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def _get_route_osrm(self, start_lat, start_lng, end_lat, end_lng):
        """Get route using OSRM"""
        try:
            url = f"http://router.project-osrm.org/route/v1/driving/{start_lng},{start_lat};{end_lng},{end_lat}"
            params = {
                'overview': 'full',
                'geometries': 'geojson'
            }
            
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data['code'] == 'Ok':
                    route = data['routes'][0]
                    
                    return {
                        'success': True,
                        'distance': route['distance'] / 1000,  # km
                        'duration': route['duration'] / 60,    # minutes
                        'geometry': route['geometry'],
                        'provider': 'osrm'
                    }
            
            return {
                'success': False,
                'error': 'Routing failed'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_drivers_near_location(self, lat, lng, radius_km=5, limit=10):
        """Get drivers near a location"""
        from app.models import Driver, UserStatus
        from app.utils.maps import calculate_distance
        
        try:
            drivers = Driver.query.filter_by(
                status=UserStatus.ACTIVE,
                is_available=True
            ).all()
            
            nearby_drivers = []
            for driver in drivers:
                if driver.current_latitude and driver.current_longitude:
                    distance = calculate_distance(lat, lng, driver.current_latitude, driver.current_longitude)
                    if distance <= radius_km:
                        nearby_drivers.append({
                            'driver': driver,
                            'distance_km': round(distance, 2),
                            'eta_minutes': self.estimate_eta(distance)
                        })
            
            # Sort by distance and limit
            nearby_drivers.sort(key=lambda x: x['distance_km'])
            return nearby_drivers[:limit]
            
        except Exception as e:
            current_app.logger.error(f"Error finding nearby drivers: {str(e)}")
            return []
    
    def estimate_eta(self, distance_km, traffic_condition='normal'):
        """Estimate time of arrival in minutes"""
        # Base speeds for different traffic conditions (km/h)
        speeds = {
            'light': 40,
            'normal': 30,
            'heavy': 20,
            'very_heavy': 15
        }
        
        speed = speeds.get(traffic_condition, 30)
        base_time = (distance_km / speed) * 60  # Convert to minutes
        
        # Add buffer for pickup/dropoff
        total_time = base_time + 10
        
        return round(total_time)
    
    def is_within_service_area(self, lat, lng):
        """Check if location is within Beitbridge service area"""
        # Beitbridge approximate bounds
        beitbridge_bounds = {
            'north': -22.0,
            'south': -22.5,
            'east': 30.5,
            'west': 29.5
        }
        
        return (beitbridge_bounds['south'] <= lat <= beitbridge_bounds['north'] and 
                beitbridge_bounds['west'] <= lng <= beitbridge_bounds['east'])

# Global instance
map_service = MapService()