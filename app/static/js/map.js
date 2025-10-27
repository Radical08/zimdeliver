// Map Management System

class MapManager {
    constructor() {
        this.map = null;
        this.markers = {};
        this.routes = {};
        this.currentLocation = null;
        this.watchId = null;
        this.init();
    }

    init() {
        this.initializeMap();
        this.setupEventListeners();
        this.setupGeolocation();
    }

    initializeMap(containerId = 'map') {
        const container = document.getElementById(containerId);
        if (!container) {
            console.warn('Map container not found:', containerId);
            return;
        }

        try {
            // Initialize map with OpenStreetMap
            this.map = L.map(containerId).setView([-22.2167, 30.0], 13); // BeitBridge coordinates

            // Add OpenStreetMap tiles
            L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
                attribution: '© OpenStreetMap contributors',
                maxZoom: 18
            }).addTo(this.map);

            // Add scale control
            L.control.scale().addTo(this.map);

            // Add custom controls
            this.addCustomControls();

            console.log('Map initialized successfully');

        } catch (error) {
            console.error('Error initializing map:', error);
            this.showMapError(container);
        }
    }

    showMapError(container) {
        container.innerHTML = `
            <div class="map-error text-center p-4">
                <i class="bi bi-map display-1 text-muted"></i>
                <h5 class="mt-3">Map Unavailable</h5>
                <p class="text-muted">Unable to load map. Please check your connection.</p>
                <button class="btn btn-primary btn-sm" onclick="window.MapManager.retryInitialize()">
                    Retry
                </button>
            </div>
        `;
    }

    retryInitialize() {
        const errorElement = document.querySelector('.map-error');
        if (errorElement) {
            errorElement.remove();
        }
        this.initializeMap();
    }

    addCustomControls() {
        // Geolocation control
        const geolocationControl = L.control({ position: 'topleft' });
        geolocationControl.onAdd = () => {
            const div = L.DomUtil.create('div', 'leaflet-bar leaflet-control');
            div.innerHTML = `
                <a href="#" title="My Location" class="leaflet-control-locate">
                    <i class="bi bi-geo-alt"></i>
                </a>
            `;
            return div;
        };
        geolocationControl.addTo(this.map);

        // Add event listener for geolocation
        this.map.getContainer().querySelector('.leaflet-control-locate').addEventListener('click', (e) => {
            e.preventDefault();
            this.locateUser();
        });
    }

    setupEventListeners() {
        // Map click event for location selection
        this.map.on('click', (e) => {
            this.handleMapClick(e);
        });

        // Map move end event for bounds-based filtering
        this.map.on('moveend', () => {
            this.handleMapMove();
        });
    }

    setupGeolocation() {
        if ('geolocation' in navigator) {
            // Get initial position
            this.locateUser();
            
            // Watch position for real-time updates
            this.watchId = navigator.geolocation.watchPosition(
                (position) => {
                    this.handlePositionUpdate(position);
                },
                (error) => {
                    this.handleGeolocationError(error);
                },
                {
                    enableHighAccuracy: true,
                    timeout: 10000,
                    maximumAge: 60000
                }
            );
        }
    }

    // Marker Management
    addMarker(id, latlng, options = {}) {
        const defaultOptions = {
            title: 'Location',
            draggable: false,
            ...options
        };

        const marker = L.marker(latlng, defaultOptions).addTo(this.map);

        if (defaultOptions.popup) {
            marker.bindPopup(defaultOptions.popup);
        }

        if (defaultOptions.draggable) {
            marker.on('dragend', (e) => {
                this.handleMarkerDrag(id, e.target.getLatLng());
            });
        }

        marker.on('click', () => {
            this.handleMarkerClick(id, marker);
        });

        this.markers[id] = marker;
        return marker;
    }

    updateMarker(id, latlng) {
        if (this.markers[id]) {
            this.markers[id].setLatLng(latlng);
        }
    }

    removeMarker(id) {
        if (this.markers[id]) {
            this.map.removeLayer(this.markers[id]);
            delete this.markers[id];
        }
    }

    clearMarkers() {
        Object.values(this.markers).forEach(marker => {
            this.map.removeLayer(marker);
        });
        this.markers = {};
    }

    // Custom Marker Icons
    createCustomIcon(type, options = {}) {
        const baseOptions = {
            iconSize: [30, 30],
            iconAnchor: [15, 30],
            popupAnchor: [0, -30],
            className: `custom-marker marker-${type}`
        };

        const colors = {
            driver: '#10b981',
            customer: '#f59e0b',
            pickup: '#3b82f6',
            delivery: '#ef4444',
            default: '#4f46e5'
        };

        const color = colors[type] || colors.default;

        return L.divIcon({
            ...baseOptions,
            ...options,
            html: this.createMarkerSVG(color, type)
        });
    }

    createMarkerSVG(color, type) {
        const icons = {
            driver: '🏍️',
            customer: '👤',
            pickup: '📦',
            delivery: '🏠',
            default: '📍'
        };

        return `
            <div class="custom-marker-inner" style="background-color: ${color};">
                <span class="marker-icon">${icons[type] || icons.default}</span>
            </div>
        `;
    }

    // Routing
    async calculateRoute(start, end, options = {}) {
        const routeId = `route_${Date.now()}`;
        
        try {
            const response = await fetch('/api/calculate-route', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    start_lat: start.lat,
                    start_lng: start.lng,
                    end_lat: end.lat,
                    end_lng: end.lng,
                    ...options
                })
            });

            const data = await response.json();

            if (data.success) {
                this.drawRoute(routeId, data.route);
                return data.route;
            } else {
                throw new Error(data.error);
            }

        } catch (error) {
            console.error('Error calculating route:', error);
            this.showRouteError(error);
            return null;
        }
    }

    drawRoute(routeId, routeData) {
        if (this.routes[routeId]) {
            this.map.removeLayer(this.routes[routeId]);
        }

        if (routeData.geometry) {
            const route = L.geoJSON(routeData.geometry, {
                style: {
                    color: '#4f46e5',
                    weight: 4,
                    opacity: 0.7,
                    dashArray: '10, 10'
                }
            }).addTo(this.map);

            this.routes[routeId] = route;

            // Fit map to show the entire route
            this.map.fitBounds(route.getBounds(), { padding: [20, 20] });
        }
    }

    removeRoute(routeId) {
        if (this.routes[routeId]) {
            this.map.removeLayer(this.routes[routeId]);
            delete this.routes[routeId];
        }
    }

    clearRoutes() {
        Object.values(this.routes).forEach(route => {
            this.map.removeLayer(route);
        });
        this.routes = {};
    }

    // Geolocation
    locateUser() {
        if (!('geolocation' in navigator)) {
            window.ZimDeliver.showToast('Geolocation is not supported', 'warning');
            return;
        }

        navigator.geolocation.getCurrentPosition(
            (position) => {
                this.handlePositionUpdate(position, true);
            },
            (error) => {
                this.handleGeolocationError(error);
            },
            {
                enableHighAccuracy: true,
                timeout: 10000,
                maximumAge: 0
            }
        );
    }

    handlePositionUpdate(position, centerMap = false) {
        const latlng = {
            lat: position.coords.latitude,
            lng: position.coords.longitude
        };

        this.currentLocation = latlng;

        // Update or create current location marker
        if (this.markers['current_location']) {
            this.updateMarker('current_location', latlng);
        } else {
            this.addMarker('current_location', latlng, {
                title: 'My Location',
                icon: this.createCustomIcon('default'),
                zIndexOffset: 1000
            });
        }

        // Center map on user location if requested
        if (centerMap) {
            this.map.setView(latlng, 15);
        }

        // Emit location update event
        this.emitLocationUpdate(latlng);
    }

    handleGeolocationError(error) {
        let message = 'Unable to get your location';
        
        switch (error.code) {
            case error.PERMISSION_DENIED:
                message = 'Location access denied. Please enable location permissions.';
                break;
            case error.POSITION_UNAVAILABLE:
                message = 'Location information unavailable.';
                break;
            case error.TIMEOUT:
                message = 'Location request timed out.';
                break;
        }

        window.ZimDeliver.showToast(message, 'warning');
    }

    // Event Handlers
    handleMapClick(e) {
        const event = new CustomEvent('map:click', {
            detail: {
                latlng: e.latlng,
                lat: e.latlng.lat,
                lng: e.latlng.lng
            }
        });
        document.dispatchEvent(event);
    }

    handleMapMove() {
        const bounds = this.map.getBounds();
        const event = new CustomEvent('map:move', {
            detail: { bounds }
        });
        document.dispatchEvent(event);
    }

    handleMarkerDrag(id, latlng) {
        const event = new CustomEvent('marker:drag', {
            detail: { id, latlng }
        });
        document.dispatchEvent(event);
    }

    handleMarkerClick(id, marker) {
        const event = new CustomEvent('marker:click', {
            detail: { id, marker, latlng: marker.getLatLng() }
        });
        document.dispatchEvent(event);
    }

    // Location Search
    async searchLocation(query) {
        try {
            const response = await fetch('/api/geocode', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ address: query })
            });

            const data = await response.json();

            if (data.success) {
                return data;
            } else {
                throw new Error(data.error);
            }

        } catch (error) {
            console.error('Error searching location:', error);
            window.ZimDeliver.showToast('Location search failed', 'danger');
            return null;
        }
    }

    async reverseGeocode(latlng) {
        try {
            const response = await fetch(`/api/reverse-geocode?lat=${latlng.lat}&lng=${latlng.lng}`);
            const data = await response.json();

            if (data.success) {
                return data.address;
            } else {
                throw new Error(data.error);
            }

        } catch (error) {
            console.error('Error reverse geocoding:', error);
            return 'Address not found';
        }
    }

    // Utility Methods
    fitToMarkers(padding = [20, 20]) {
        const markers = Object.values(this.markers);
        if (markers.length === 0) return;

        const group = new L.featureGroup(markers);
        this.map.fitBounds(group.getBounds(), { padding });
    }

    setView(latlng, zoom = 13) {
        this.map.setView(latlng, zoom);
    }

    getCenter() {
        return this.map.getCenter();
    }

    getBounds() {
        return this.map.getBounds();
    }

    calculateDistance(start, end) {
        return this.map.distance(start, end) / 1000; // Convert to kilometers
    }

    // Event Emitters
    emitLocationUpdate(latlng) {
        if (window.ZimDeliver && window.ZimDeliver.socket) {
            window.ZimDeliver.socket.emit('location_update', {
                lat: latlng.lat,
                lng: latlng.lng
            });
        }
    }

    // Error Handling
    showRouteError(error) {
        window.ZimDeliver.showToast('Unable to calculate route', 'warning');
    }

    // Cleanup
    destroy() {
        if (this.watchId !== null) {
            navigator.geolocation.clearWatch(this.watchId);
        }

        this.clearMarkers();
        this.clearRoutes();

        if (this.map) {
            this.map.remove();
            this.map = null;
        }
    }
}

// Initialize map manager
document.addEventListener('DOMContentLoaded', function() {
    window.MapManager = new MapManager();
});

// Global map utility functions
window.mapUtils = {
    // Calculate delivery distance and estimate
    calculateDeliveryEstimate: async function(pickupLatLng, deliveryLatLng) {
        try {
            const response = await window.MapManager.calculateRoute(pickupLatLng, deliveryLatLng);
            if (response) {
                return {
                    distance: response.distance_km,
                    duration: response.duration_min,
                    cost: window.MapManager.calculateDeliveryCost(response.distance_km)
                };
            }
        } catch (error) {
            console.error('Error calculating delivery estimate:', error);
        }
        return null;
    },

    // Calculate delivery cost based on distance
    calculateDeliveryCost: function(distanceKm, baseFee = 30, ratePerKm = 5) {
        const distanceFee = distanceKm * ratePerKm;
        const total = baseFee + distanceFee;
        
        return {
            base_fee: baseFee,
            distance_fee: Math.round(distanceFee * 100) / 100,
            total: Math.round(total * 100) / 100,
            currency: 'ZAR'
        };
    },

    // Format distance for display
    formatDistance: function(km) {
        if (km < 1) {
            return `${Math.round(km * 1000)}m`;
        }
        return `${km.toFixed(1)}km`;
    },

    // Format duration for display
    formatDuration: function(minutes) {
        if (minutes < 60) {
            return `${Math.round(minutes)}min`;
        }
        const hours = Math.floor(minutes / 60);
        const mins = Math.round(minutes % 60);
        return `${hours}h ${mins}m`;
    }
};