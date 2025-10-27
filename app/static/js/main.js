// ZimDeliver Main JavaScript

class ZimDeliverApp {
    constructor() {
        this.socket = null;
        this.currentTheme = 'dark';
        this.notificationCount = 0;
        this.init();
    }

    init() {
        this.initializeTheme();
        this.initializeSocket();
        this.initializeServiceWorker();
        this.initializeEventListeners();
        this.initializeAutoRefresh();
    }

    // Theme Management
    initializeTheme() {
        const savedTheme = localStorage.getItem('theme') || 'dark';
        this.setTheme(savedTheme);
        
        // Theme toggle
        const themeToggle = document.getElementById('themeToggle');
        if (themeToggle) {
            themeToggle.addEventListener('click', () => {
                this.toggleTheme();
            });
        }
    }

    setTheme(theme) {
        this.currentTheme = theme;
        document.documentElement.setAttribute('data-bs-theme', theme);
        localStorage.setItem('theme', theme);
        
        const themeIcon = document.querySelector('#themeToggle i');
        if (themeIcon) {
            themeIcon.className = theme === 'dark' ? 'bi bi-sun-fill' : 'bi bi-moon-fill';
        }
    }

    toggleTheme() {
        const newTheme = this.currentTheme === 'dark' ? 'light' : 'dark';
        this.setTheme(newTheme);
    }

    // Socket.IO Management
    initializeSocket() {
        if (typeof io !== 'undefined') {
            this.socket = io();
            
            this.socket.on('connect', () => {
                console.log('Connected to server');
                this.updateConnectionStatus('connected');
            });

            this.socket.on('disconnect', () => {
                console.log('Disconnected from server');
                this.updateConnectionStatus('disconnected');
            });

            this.socket.on('reconnect', () => {
                console.log('Reconnected to server');
                this.updateConnectionStatus('connected');
            });

            // Global error handling
            this.socket.on('error', (error) => {
                console.error('Socket error:', error);
                this.showToast('Connection error', 'danger');
            });
        }
    }

    updateConnectionStatus(status) {
        const indicators = document.querySelectorAll('.connection-status');
        indicators.forEach(indicator => {
            indicator.className = `connection-status status-${status}`;
            indicator.textContent = status === 'connected' ? '🟢 Online' : '🔴 Offline';
        });
    }

    // Service Worker
    initializeServiceWorker() {
        if ('serviceWorker' in navigator) {
            navigator.serviceWorker.ready.then(registration => {
                console.log('Service Worker is ready:', registration);
            }).catch(error => {
                console.log('Service Worker registration failed:', error);
            });
        }
    }

    // Event Listeners
    initializeEventListeners() {
        // Auto-dismiss alerts
        this.initializeAutoDismissAlerts();
        
        // Form validation enhancements
        this.enhanceFormValidation();
        
        // Loading states for buttons
        this.initializeButtonLoaders();
        
        // Print functionality
        this.initializePrintButtons();
    }

    initializeAutoDismissAlerts() {
        const alerts = document.querySelectorAll('.alert-dismissible');
        alerts.forEach(alert => {
            setTimeout(() => {
                if (alert.parentNode) {
                    const bsAlert = new bootstrap.Alert(alert);
                    bsAlert.close();
                }
            }, 5000);
        });
    }

    enhanceFormValidation() {
        const forms = document.querySelectorAll('form');
        forms.forEach(form => {
            form.addEventListener('submit', (e) => {
                if (!form.checkValidity()) {
                    e.preventDefault();
                    e.stopPropagation();
                }
                form.classList.add('was-validated');
            });
        });
    }

    initializeButtonLoaders() {
        document.addEventListener('submit', (e) => {
            const form = e.target;
            const submitBtn = form.querySelector('button[type="submit"], input[type="submit"]');
            
            if (submitBtn && !submitBtn.disabled) {
                this.showButtonLoader(submitBtn);
            }
        });
    }

    showButtonLoader(button) {
        const originalText = button.innerHTML;
        button.disabled = true;
        button.innerHTML = `
            <span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span>
            Loading...
        `;
        
        // Store original content for restoration
        button.setAttribute('data-original-content', originalText);
        
        // Auto-restore after 30 seconds (safety net)
        setTimeout(() => {
            this.hideButtonLoader(button);
        }, 30000);
    }

    hideButtonLoader(button) {
        const originalContent = button.getAttribute('data-original-content');
        if (originalContent) {
            button.innerHTML = originalContent;
            button.removeAttribute('data-original-content');
        }
        button.disabled = false;
    }

    initializePrintButtons() {
        document.addEventListener('click', (e) => {
            if (e.target.classList.contains('btn-print')) {
                e.preventDefault();
                window.print();
            }
        });
    }

    // Auto-refresh functionality
    initializeAutoRefresh() {
        // Refresh every 30 seconds for dynamic content
        setInterval(() => {
            this.refreshDynamicContent();
        }, 30000);
    }

    refreshDynamicContent() {
        // Refresh notifications
        this.refreshNotifications();
        
        // Refresh any elements with data-refresh attribute
        document.querySelectorAll('[data-refresh]').forEach(element => {
            const url = element.getAttribute('data-refresh');
            this.refreshElement(element, url);
        });
    }

    refreshNotifications() {
        // This would be implemented in notifications.js
        if (window.NotificationManager) {
            window.NotificationManager.loadNotifications();
        }
    }

    refreshElement(element, url) {
        fetch(url)
            .then(response => response.text())
            .then(html => {
                element.innerHTML = html;
            })
            .catch(error => {
                console.error('Error refreshing element:', error);
            });
    }

    // Utility Methods
    showToast(message, type = 'info', duration = 5000) {
        // Create toast container if it doesn't exist
        let toastContainer = document.getElementById('toastContainer');
        if (!toastContainer) {
            toastContainer = document.createElement('div');
            toastContainer.id = 'toastContainer';
            toastContainer.className = 'toast-container position-fixed top-0 end-0 p-3';
            document.body.appendChild(toastContainer);
        }

        // Create toast
        const toastId = 'toast-' + Date.now();
        const toastHtml = `
            <div id="${toastId}" class="toast align-items-center text-bg-${type} border-0" role="alert">
                <div class="d-flex">
                    <div class="toast-body">
                        ${message}
                    </div>
                    <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
                </div>
            </div>
        `;

        toastContainer.insertAdjacentHTML('beforeend', toastHtml);
        
        const toastElement = document.getElementById(toastId);
        const toast = new bootstrap.Toast(toastElement, { delay: duration });
        toast.show();

        // Remove toast from DOM after it's hidden
        toastElement.addEventListener('hidden.bs.toast', () => {
            toastElement.remove();
        });
    }

    formatCurrency(amount, currency = 'ZAR') {
        return new Intl.NumberFormat('en-ZA', {
            style: 'currency',
            currency: currency
        }).format(amount);
    }

    formatDate(dateString) {
        const date = new Date(dateString);
        return new Intl.DateTimeFormat('en-ZA', {
            year: 'numeric',
            month: 'short',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        }).format(date);
    }

    formatRelativeTime(dateString) {
        const date = new Date(dateString);
        const now = new Date();
        const diffInSeconds = Math.floor((now - date) / 1000);

        if (diffInSeconds < 60) return 'Just now';
        if (diffInSeconds < 3600) return `${Math.floor(diffInSeconds / 60)}m ago`;
        if (diffInSeconds < 86400) return `${Math.floor(diffInSeconds / 3600)}h ago`;
        if (diffInSeconds < 2592000) return `${Math.floor(diffInSeconds / 86400)}d ago`;
        
        return this.formatDate(dateString);
    }

    debounce(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    }

    // API Helper Methods
    async apiCall(url, options = {}) {
        const defaultOptions = {
            headers: {
                'Content-Type': 'application/json',
                'X-Requested-With': 'XMLHttpRequest'
            }
        };

        const mergedOptions = { ...defaultOptions, ...options };

        try {
            const response = await fetch(url, mergedOptions);
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const data = await response.json();
            return data;
        } catch (error) {
            console.error('API call failed:', error);
            this.showToast('Network error occurred', 'danger');
            throw error;
        }
    }

    // Geolocation Helper
    getCurrentPosition() {
        return new Promise((resolve, reject) => {
            if (!navigator.geolocation) {
                reject(new Error('Geolocation is not supported'));
                return;
            }

            navigator.geolocation.getCurrentPosition(resolve, reject, {
                enableHighAccuracy: true,
                timeout: 10000,
                maximumAge: 60000
            });
        });
    }
}

// Initialize the app when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    window.ZimDeliver = new ZimDeliverApp();
    
    // Initialize Bootstrap components
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    const tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    const popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    const popoverList = popoverTriggerList.map(function (popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl);
    });
});

// Global error handler
window.addEventListener('error', function(e) {
    console.error('Global error:', e.error);
});

// Online/Offline detection
window.addEventListener('online', function() {
    if (window.ZimDeliver) {
        window.ZimDeliver.showToast('Connection restored', 'success');
        window.ZimDeliver.updateConnectionStatus('connected');
    }
});

window.addEventListener('offline', function() {
    if (window.ZimDeliver) {
        window.ZimDeliver.showToast('You are offline', 'warning');
        window.ZimDeliver.updateConnectionStatus('disconnected');
    }
});