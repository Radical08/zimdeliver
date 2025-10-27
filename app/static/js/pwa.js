// Main JavaScript for ZimDeliver
class ZimDeliverApp {
    constructor() {
        this.socket = null;
        this.currentUser = null;
        this.init();
    }

    init() {
        this.setupEventListeners();
        this.setupThemeToggle();
        this.setupAutoRefresh();
        this.setupNotifications();
        this.initializeSocket();
    }

    // Setup Event Listeners
    setupEventListeners() {
        // Form submissions
        document.addEventListener('submit', (e) => {
            this.handleFormSubmission(e);
        });

        // Navigation active state
        this.setupNavigation();

        // Loading states for buttons
        this.setupLoadingStates();

        // Auto-save forms
        this.setupAutoSave();

        // Print functionality
        this.setupPrintButtons();
    }

    // Theme Toggle
    setupThemeToggle() {
        const themeToggle = document.getElementById('themeToggle');
        if (themeToggle) {
            themeToggle.addEventListener('click', () => {
                this.toggleTheme();
            });
        }

        // Load saved theme
        const savedTheme = localStorage.getItem('theme') || 'dark';
        this.setTheme(savedTheme);
    }

    toggleTheme() {
        const currentTheme = document.documentElement.getAttribute('data-bs-theme');
        const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
        this.setTheme(newTheme);
    }

    setTheme(theme) {
        document.documentElement.setAttribute('data-bs-theme', theme);
        localStorage.setItem('theme', theme);
        
        const themeToggle = document.getElementById('themeToggle');
        if (themeToggle) {
            const icon = themeToggle.querySelector('i');
            if (icon) {
                icon.className = theme === 'dark' ? 'bi bi-sun-fill' : 'bi bi-moon-stars';
            }
            themeToggle.title = `Switch to ${theme === 'dark' ? 'light' : 'dark'} theme`;
        }
    }

    // Auto Refresh
    setupAutoRefresh() {
        // Auto-refresh for dashboard pages
        if (window.location.pathname.includes('/dashboard')) {
            setInterval(() => {
                this.refreshDashboard();
            }, 30000); // 30 seconds
        }

        // Auto-refresh for order tracking
        if (window.location.pathname.includes('/tracking') || window.location.pathname.includes('/active_delivery')) {
            setInterval(() => {
                this.refreshTracking();
            }, 15000); // 15 seconds
        }
    }

    refreshDashboard() {
        const refreshBtn = document.querySelector('[id$="refreshStats"], [id$="refreshDashboard"]');
        if (refreshBtn && !refreshBtn.disabled) {
            // Simulate refresh or make API call
            console.log('Auto-refreshing dashboard...');
        }
    }

    refreshTracking() {
        const refreshBtn = document.getElementById('refreshTracking') || document.getElementById('refreshDelivery');
        if (refreshBtn && !refreshBtn.disabled) {
            // Simulate refresh or make API call
            console.log('Auto-refreshing tracking...');
        }
    }

    // Notifications
    setupNotifications() {
        // Check for new notifications periodically
        setInterval(() => {
            this.checkNewNotifications();
        }, 60000); // 1 minute

        // Setup notification permissions
        this.setupNotificationPermissions();
    }

    setupNotificationPermissions() {
        if ('Notification' in window && Notification.permission === 'default') {
            // You might want to ask for permission on user interaction
            console.log('Notifications available but permission not granted');
        }
    }

    async checkNewNotifications() {
        try {
            const response = await fetch('/api/notifications');
            if (response.ok) {
                const data = await response.json();
                if (data.success && data.notifications.length > 0) {
                    this.updateNotificationBadge(data.notifications.length);
                }
            }
        } catch (error) {
            console.log('Error checking notifications:', error);
        }
    }

    updateNotificationBadge(count) {
        const badge = document.getElementById('notificationCount');
        if (badge) {
            badge.textContent = count;
            badge.style.display = count > 0 ? 'inline' : 'none';
        }
    }

    // Socket.IO
    initializeSocket() {
        if (typeof io !== 'undefined') {
            this.socket = io();
            
            this.socket.on('connect', () => {
                console.log('Connected to server');
                this.updateConnectionStatus(true);
            });

            this.socket.on('disconnect', () => {
                console.log('Disconnected from server');
                this.updateConnectionStatus(false);
            });

            this.socket.on('new_notification', (data) => {
                this.showPushNotification(data);
            });

            this.socket.on('order_updated', (data) => {
                this.handleOrderUpdate(data);
            });
        }
    }

    updateConnectionStatus(connected) {
        const statusElement = document.getElementById('connectionStatus');
        if (statusElement) {
            if (connected) {
                statusElement.className = 'badge bg-success';
                statusElement.innerHTML = '<i class="bi bi-circle-fill"></i> Connected';
            } else {
                statusElement.className = 'badge bg-danger';
                statusElement.innerHTML = '<i class="bi bi-circle-fill"></i> Disconnected';
            }
        }
    }

    // Navigation
    setupNavigation() {
        const currentPath = window.location.pathname;
        const navLinks = document.querySelectorAll('.navbar-nav .nav-link');
        
        navLinks.forEach(link => {
            const href = link.getAttribute('href');
            if (href && currentPath.startsWith(href)) {
                link.classList.add('active');
            } else {
                link.classList.remove('active');
            }
        });
    }

    // Form Handling
    handleFormSubmission(e) {
        const form = e.target;
        const submitBtn = form.querySelector('button[type="submit"]');
        
        if (submitBtn) {
            // Add loading state
            this.setButtonLoading(submitBtn, true);
            
            // Remove loading state after form submission completes
            setTimeout(() => {
                this.setButtonLoading(submitBtn, false);
            }, 2000);
        }
    }

    setButtonLoading(button, loading) {
        if (loading) {
            button.disabled = true;
            const originalText = button.innerHTML;
            button.setAttribute('data-original-text', originalText);
            button.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Loading...';
        } else {
            button.disabled = false;
            const originalText = button.getAttribute('data-original-text');
            if (originalText) {
                button.innerHTML = originalText;
            }
        }
    }

    setupLoadingStates() {
        document.addEventListener('click', (e) => {
            if (e.target.matches('.btn[data-loading]')) {
                this.setButtonLoading(e.target, true);
            }
        });
    }

    // Auto Save
    setupAutoSave() {
        const autoSaveForms = document.querySelectorAll('form[data-autosave]');
        
        autoSaveForms.forEach(form => {
            const inputs = form.querySelectorAll('input, textarea, select');
            let saveTimeout;
            
            inputs.forEach(input => {
                input.addEventListener('input', () => {
                    clearTimeout(saveTimeout);
                    saveTimeout = setTimeout(() => {
                        this.autoSaveForm(form);
                    }, 1000);
                });
            });
        });
    }

    autoSaveForm(form) {
        console.log('Auto-saving form...');
        // Implement auto-save logic here
    }

    // Print Buttons
    setupPrintButtons() {
        document.addEventListener('click', (e) => {
            if (e.target.matches('.btn-print')) {
                this.printElement(e.target.getAttribute('data-print-target'));
            }
        });
    }

    printElement(selector) {
        const element = document.querySelector(selector);
        if (element) {
            const printWindow = window.open('', '_blank');
            printWindow.document.write(`
                <html>
                    <head>
                        <title>Print</title>
                        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
                        <style>
                            @media print {
                                .no-print { display: none !important; }
                                body { background: white !important; }
                            }
                        </style>
                    </head>
                    <body>
                        ${element.innerHTML}
                        <script>
                            window.onload = function() {
                                window.print();
                                setTimeout(() => window.close(), 500);
                            }
                        <\/script>
                    </body>
                </html>
            `);
            printWindow.document.close();
        }
    }

    // Utility Methods
    showToast(message, type = 'info') {
        // Create toast container if it doesn't exist
        let toastContainer = document.getElementById('toastContainer');
        if (!toastContainer) {
            toastContainer = document.createElement('div');
            toastContainer.id = 'toastContainer';
            toastContainer.className = 'toast-container position-fixed top-0 end-0 p-3';
            toastContainer.style.zIndex = '1055';
            document.body.appendChild(toastContainer);
        }

        // Create toast
        const toastId = 'toast-' + Date.now();
        const toast = document.createElement('div');
        toast.id = toastId;
        toast.className = `toast align-items-center text-white bg-${type} border-0`;
        toast.innerHTML = `
            <div class="d-flex">
                <div class="toast-body">
                    ${message}
                </div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
            </div>
        `;

        toastContainer.appendChild(toast);

        // Show toast
        const bsToast = new bootstrap.Toast(toast);
        bsToast.show();

        // Remove toast after hide
        toast.addEventListener('hidden.bs.toast', () => {
            toast.remove();
        });
    }

    formatCurrency(amount, currency = 'ZAR') {
        return new Intl.NumberFormat('en-ZA', {
            style: 'currency',
            currency: currency
        }).format(amount);
    }

    formatDate(dateString) {
        return new Date(dateString).toLocaleDateString('en-ZA');
    }

    formatDateTime(dateString) {
        return new Date(dateString).toLocaleString('en-ZA');
    }

    // API Helper
    async apiCall(endpoint, options = {}) {
        try {
            const response = await fetch(endpoint, {
                headers: {
                    'Content-Type': 'application/json',
                    ...options.headers
                },
                ...options
            });

            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            return await response.json();
        } catch (error) {
            console.error('API call failed:', error);
            this.showToast('Network error occurred', 'danger');
            throw error;
        }
    }
}

// Initialize app when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.zimDeliverApp = new ZimDeliverApp();
});

// Global helper functions
function debounce(func, wait) {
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

function throttle(func, limit) {
    let inThrottle;
    return function(...args) {
        if (!inThrottle) {
            func.apply(this, args);
            inThrottle = true;
            setTimeout(() => inThrottle = false, limit);
        }
    };
}

// Export for modules
if (typeof module !== 'undefined' && module.exports) {
    module.exports = ZimDeliverApp;
}