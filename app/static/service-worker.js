// Service Worker for ZimDeliver PWA

const CACHE_NAME = 'zimdeliver-v1.2.0';
const API_CACHE_NAME = 'zimdeliver-api-v1';

// Assets to cache immediately on install
const STATIC_ASSETS = [
    '/',
    '/static/css/main.css',
    '/static/css/dark-theme.css',
    '/static/css/admin.css',
    '/static/css/customer.css',
    '/static/css/driver.css',
    '/static/css/chat.css',
    '/static/css/map.css',
    '/static/js/main.js',
    '/static/js/notifications.js',
    '/static/js/chat.js',
    '/static/js/pwa.js',
    '/static/js/map.js',
    '/static/images/logo.png',
    '/static/images/icons/icon-192.png',
    '/static/images/icons/icon-512.png',
    '/static/manifest.json'
];

// API endpoints to cache
const API_ENDPOINTS = [
    '/api/notifications',
    '/api/stats',
    '/api/available-drivers'
];

// Install event - cache static assets
self.addEventListener('install', (event) => {
    console.log('Service Worker installing...');
    
    event.waitUntil(
        caches.open(CACHE_NAME)
            .then((cache) => {
                console.log('Caching static assets');
                return cache.addAll(STATIC_ASSETS);
            })
            .then(() => {
                console.log('Service Worker installed');
                return self.skipWaiting();
            })
            .catch((error) => {
                console.error('Service Worker installation failed:', error);
            })
    );
});

// Activate event - clean up old caches
self.addEventListener('activate', (event) => {
    console.log('Service Worker activating...');
    
    event.waitUntil(
        caches.keys().then((cacheNames) => {
            return Promise.all(
                cacheNames.map((cacheName) => {
                    if (cacheName !== CACHE_NAME && cacheName !== API_CACHE_NAME) {
                        console.log('Deleting old cache:', cacheName);
                        return caches.delete(cacheName);
                    }
                })
            );
        }).then(() => {
            console.log('Service Worker activated');
            return self.clients.claim();
        })
    );
});

// Fetch event - serve from cache or network
self.addEventListener('fetch', (event) => {
    const { request } = event;
    const url = new URL(request.url);

    // Handle API requests
    if (url.pathname.startsWith('/api/')) {
        event.respondWith(handleApiRequest(request));
        return;
    }

    // Handle navigation requests (HTML pages)
    if (request.mode === 'navigate') {
        event.respondWith(handleNavigationRequest(request));
        return;
    }

    // Handle static assets
    if (request.destination === 'style' || 
        request.destination === 'script' || 
        request.destination === 'image' ||
        request.destination === 'font') {
        event.respondWith(handleStaticAssetRequest(request));
        return;
    }

    // Default behavior for all other requests
    event.respondWith(fetch(request));
});

// Handle API requests with cache-first strategy
async function handleApiRequest(request) {
    const cache = await caches.open(API_CACHE_NAME);
    
    try {
        // Try network first
        const networkResponse = await fetch(request);
        
        if (networkResponse.ok) {
            // Cache the successful response
            cache.put(request, networkResponse.clone());
            return networkResponse;
        }
        
        throw new Error('Network response not ok');
        
    } catch (error) {
        // Network failed, try cache
        const cachedResponse = await cache.match(request);
        
        if (cachedResponse) {
            return cachedResponse;
        }
        
        // Return offline page or error for API requests
        return new Response(
            JSON.stringify({ 
                error: 'You are offline and no cached data is available',
                offline: true 
            }),
            {
                status: 503,
                headers: { 'Content-Type': 'application/json' }
            }
        );
    }
}

// Handle navigation requests with network-first strategy
async function handleNavigationRequest(request) {
    try {
        // Try network first
        const networkResponse = await fetch(request);
        
        if (networkResponse.ok) {
            // Cache the page
            const cache = await caches.open(CACHE_NAME);
            cache.put(request, networkResponse.clone());
            return networkResponse;
        }
        
        throw new Error('Network response not ok');
        
    } catch (error) {
        // Network failed, try cache
        const cache = await caches.open(CACHE_NAME);
        const cachedResponse = await cache.match(request);
        
        if (cachedResponse) {
            return cachedResponse;
        }
        
        // Return offline page
        return caches.match('/offline.html');
    }
}

// Handle static asset requests with cache-first strategy
async function handleStaticAssetRequest(request) {
    const cache = await caches.open(CACHE_NAME);
    const cachedResponse = await cache.match(request);
    
    if (cachedResponse) {
        // Return cached version but update cache in background
        event.waitUntil(
            fetch(request).then((networkResponse) => {
                if (networkResponse.ok) {
                    cache.put(request, networkResponse);
                }
            })
        );
        return cachedResponse;
    }
    
    // Not in cache, fetch from network
    return fetch(request);
}

// Background sync for offline actions
self.addEventListener('sync', (event) => {
    console.log('Background sync triggered:', event.tag);
    
    if (event.tag === 'pending-requests') {
        event.waitUntil(syncPendingRequests());
    } else if (event.tag === 'background-sync') {
        event.waitUntil(performBackgroundSync());
    }
});

// Sync pending requests that were made while offline
async function syncPendingRequests() {
    try {
        const db = await getDatabase();
        const pendingRequests = await getAllPendingRequests(db);
        
        for (const request of pendingRequests) {
            try {
                const response = await fetch(request.url, {
                    method: request.method,
                    headers: request.headers,
                    body: request.body
                });
                
                if (response.ok) {
                    // Remove from pending requests
                    await deletePendingRequest(db, request.id);
                    console.log('Synced pending request:', request.url);
                }
            } catch (error) {
                console.error('Failed to sync request:', request.url, error);
            }
        }
    } catch (error) {
        console.error('Error syncing pending requests:', error);
    }
}

// Perform background data synchronization
async function performBackgroundSync() {
    console.log('Performing background sync...');
    
    // Sync notifications
    await syncNotifications();
    
    // Sync user data
    await syncUserData();
    
    // Update cache for critical data
    await updateCriticalCaches();
}

async function syncNotifications() {
    try {
        const response = await fetch('/api/notifications');
        if (response.ok) {
            const cache = await caches.open(API_CACHE_NAME);
            cache.put('/api/notifications', response);
        }
    } catch (error) {
        console.error('Error syncing notifications:', error);
    }
}

async function syncUserData() {
    // Sync user-specific data that might have changed
    // This would depend on your specific application needs
}

async function updateCriticalCaches() {
    // Update cache for critical static assets
    const cache = await caches.open(CACHE_NAME);
    const criticalAssets = [
        '/',
        '/static/css/main.css',
        '/static/js/main.js'
    ];
    
    for (const asset of criticalAssets) {
        try {
            const response = await fetch(asset);
            if (response.ok) {
                cache.put(asset, response);
            }
        } catch (error) {
            console.error('Error updating cache for:', asset, error);
        }
    }
}

// Push notifications
self.addEventListener('push', (event) => {
    console.log('Push notification received');
    
    if (!event.data) return;
    
    const data = event.data.json();
    const options = {
        body: data.body,
        icon: '/static/images/icons/icon-192.png',
        badge: '/static/images/icons/icon-192.png',
        image: data.image,
        data: data.data,
        actions: data.actions || [],
        tag: data.tag || 'zimdeliver-notification',
        requireInteraction: data.requireInteraction || false,
        silent: data.silent || false
    };
    
    event.waitUntil(
        self.registration.showNotification(data.title, options)
    );
});

self.addEventListener('notificationclick', (event) => {
    console.log('Notification clicked');
    
    event.notification.close();
    
    const notificationData = event.notification.data;
    
    if (notificationData && notificationData.url) {
        event.waitUntil(
            clients.matchAll({ type: 'window' }).then((windowClients) => {
                // Check if there's already a window open with the target URL
                for (const client of windowClients) {
                    if (client.url === notificationData.url && 'focus' in client) {
                        return client.focus();
                    }
                }
                
                // If no window is open, open a new one
                if (clients.openWindow) {
                    return clients.openWindow(notificationData.url);
                }
            })
        );
    }
});

self.addEventListener('notificationclose', (event) => {
    console.log('Notification closed');
    // You can log analytics here
});

// Database helper functions for offline storage
function getDatabase() {
    return new Promise((resolve, reject) => {
        const request = indexedDB.open('ZimDeliverOffline', 1);
        
        request.onerror = () => reject(request.error);
        request.onsuccess = () => resolve(request.result);
        
        request.onupgradeneeded = (event) => {
            const db = event.target.result;
            
            // Create object store for pending requests
            if (!db.objectStoreNames.contains('pendingRequests')) {
                const store = db.createObjectStore('pendingRequests', { 
                    keyPath: 'id',
                    autoIncrement: true 
                });
                store.createIndex('timestamp', 'timestamp', { unique: false });
            }
            
            // Create object store for offline data
            if (!db.objectStoreNames.contains('offlineData')) {
                const store = db.createObjectStore('offlineData', { 
                    keyPath: 'key' 
                });
            }
        };
    });
}

function getAllPendingRequests(db) {
    return new Promise((resolve, reject) => {
        const transaction = db.transaction(['pendingRequests'], 'readonly');
        const store = transaction.objectStore('pendingRequests');
        const request = store.getAll();
        
        request.onerror = () => reject(request.error);
        request.onsuccess = () => resolve(request.result);
    });
}

function deletePendingRequest(db, id) {
    return new Promise((resolve, reject) => {
        const transaction = db.transaction(['pendingRequests'], 'readwrite');
        const store = transaction.objectStore('pendingRequests');
        const request = store.delete(id);
        
        request.onerror = () => reject(request.error);
        request.onsuccess = () => resolve();
    });
}

// Health check and maintenance
async function performHealthCheck() {
    try {
        // Check cache health
        const cache = await caches.open(CACHE_NAME);
        const keys = await cache.keys();
        console.log(`Cache health: ${keys.length} items cached`);
        
        // Check database health
        const db = await getDatabase();
        console.log('Database connection healthy');
        
        // Send health report (if online)
        if (navigator.onLine) {
            await fetch('/api/health', {
                method: 'POST',
                body: JSON.stringify({
                    cacheSize: keys.length,
                    timestamp: new Date().toISOString()
                })
            });
        }
    } catch (error) {
        console.error('Health check failed:', error);
    }
}

// Periodic health checks (every 6 hours)
setInterval(performHealthCheck, 6 * 60 * 60 * 1000);

// Message handling from main thread
self.addEventListener('message', (event) => {
    console.log('Service Worker received message:', event.data);
    
    const { type, payload } = event.data;
    
    switch (type) {
        case 'SKIP_WAITING':
            self.skipWaiting();
            break;
            
        case 'CACHE_CLEAR':
            clearSpecificCache(payload);
            break;
            
        case 'HEALTH_CHECK':
            performHealthCheck();
            break;
            
        default:
            console.log('Unknown message type:', type);
    }
});

async function clearSpecificCache(cacheName) {
    try {
        await caches.delete(cacheName);
        console.log('Cache cleared:', cacheName);
        
        // Notify clients
        const clients = await self.clients.matchAll();
        clients.forEach(client => {
            client.postMessage({
                type: 'CACHE_CLEARED',
                cacheName: cacheName
            });
        });
    } catch (error) {
        console.error('Error clearing cache:', error);
    }
}

// Export for testing
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        handleApiRequest,
        handleNavigationRequest,
        handleStaticAssetRequest
    };
}