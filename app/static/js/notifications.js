// Notifications Management

class NotificationManager {
    constructor() {
        this.notificationCount = 0;
        this.soundEnabled = true;
        this.init();
    }

    init() {
        this.loadNotifications();
        this.setupEventListeners();
        this.setupAutoRefresh();
        this.requestNotificationPermission();
    }

    setupEventListeners() {
        // Notification dropdown
        const dropdown = document.getElementById('notificationsDropdown');
        if (dropdown) {
            dropdown.addEventListener('show.bs.dropdown', () => {
                this.loadNotifications();
            });
        }

        // Mark all as read
        document.addEventListener('click', (e) => {
            if (e.target.classList.contains('mark-all-read')) {
                e.preventDefault();
                this.markAllAsRead();
            }
        });
    }

    setupAutoRefresh() {
        // Refresh notifications every 30 seconds
        setInterval(() => {
            this.loadNotifications();
        }, 30000);
    }

    async loadNotifications() {
        try {
            const response = await fetch('/api/notifications');
            const data = await response.json();

            if (data.success) {
                this.updateNotificationCount(data.notifications.length);
                this.renderNotifications(data.notifications);
            }
        } catch (error) {
            console.error('Error loading notifications:', error);
        }
    }

    updateNotificationCount(count) {
        this.notificationCount = count;
        
        // Update badge
        const badge = document.getElementById('notificationCount');
        if (badge) {
            badge.textContent = count;
            badge.style.display = count > 0 ? 'flex' : 'none';
        }

        // Update page title
        this.updatePageTitle();
    }

    updatePageTitle() {
        const baseTitle = document.title.replace(/^\(\d+\)\s*/, '');
        if (this.notificationCount > 0) {
            document.title = `(${this.notificationCount}) ${baseTitle}`;
        } else {
            document.title = baseTitle;
        }
    }

    renderNotifications(notifications) {
        const container = document.getElementById('notificationsList');
        if (!container) return;

        if (notifications.length === 0) {
            container.innerHTML = `
                <div class="text-center text-muted py-3">
                    <i class="bi bi-bell-slash display-6"></i>
                    <p class="mt-2 mb-0">No notifications</p>
                </div>
            `;
            return;
        }

        const notificationsHtml = notifications.map(notification => `
            <div class="notification-item ${notification.is_read ? '' : 'unread'}" 
                 data-notification-id="${notification.id}">
                <div class="d-flex align-items-start">
                    <div class="flex-grow-1">
                        <h6 class="mb-1">${this.getNotificationIcon(notification.type)} ${notification.title}</h6>
                        <p class="mb-1 small">${notification.message}</p>
                        <small class="text-muted">${window.ZimDeliver.formatRelativeTime(notification.created_at)}</small>
                    </div>
                    ${!notification.is_read ? `
                        <button class="btn btn-sm btn-outline-primary mark-as-read" 
                                data-notification-id="${notification.id}">
                            <i class="bi bi-check"></i>
                        </button>
                    ` : ''}
                </div>
            </div>
        `).join('');

        container.innerHTML = notificationsHtml;

        // Add event listeners for mark as read buttons
        container.querySelectorAll('.mark-as-read').forEach(button => {
            button.addEventListener('click', (e) => {
                e.preventDefault();
                const notificationId = button.getAttribute('data-notification-id');
                this.markAsRead(notificationId);
            });
        });

        // Add click events to notifications
        container.querySelectorAll('.notification-item').forEach(item => {
            item.addEventListener('click', (e) => {
                if (!e.target.classList.contains('mark-as-read')) {
                    const notificationId = item.getAttribute('data-notification-id');
                    this.handleNotificationClick(notificationId);
                }
            });
        });
    }

    getNotificationIcon(type) {
        const icons = {
            'order_update': '📦',
            'new_order': '🆕',
            'payment': '💰',
            'system': '🔔',
            'account_approved': '✅',
            'account_rejected': '❌',
            'order_accepted': '👍',
            'order_collected': '📥',
            'order_delivered': '🎉',
            'commission_paid': '💳',
            'push': '📱'
        };
        return icons[type] || '🔔';
    }

    async markAsRead(notificationId) {
        try {
            const response = await fetch(`/api/notifications/${notificationId}/read`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                }
            });

            if (response.ok) {
                // Update UI
                const notificationItem = document.querySelector(`[data-notification-id="${notificationId}"]`);
                if (notificationItem) {
                    notificationItem.classList.remove('unread');
                    const button = notificationItem.querySelector('.mark-as-read');
                    if (button) button.remove();
                }

                // Update count
                this.notificationCount = Math.max(0, this.notificationCount - 1);
                this.updateNotificationCount(this.notificationCount);
            }
        } catch (error) {
            console.error('Error marking notification as read:', error);
        }
    }

    async markAllAsRead() {
        try {
            const unreadNotifications = document.querySelectorAll('.notification-item.unread');
            const promises = Array.from(unreadNotifications).map(item => {
                const notificationId = item.getAttribute('data-notification-id');
                return this.markAsRead(notificationId);
            });

            await Promise.all(promises);
            this.showToast('All notifications marked as read', 'success');
        } catch (error) {
            console.error('Error marking all notifications as read:', error);
        }
    }

    handleNotificationClick(notificationId) {
        // Mark as read when clicked
        this.markAsRead(notificationId);

        // TODO: Navigate to relevant page based on notification type
        // This would require additional notification data
    }

    // Push Notifications
    async requestNotificationPermission() {
        if ('Notification' in window && Notification.permission === 'default') {
            try {
                await Notification.requestPermission();
            } catch (error) {
                console.error('Error requesting notification permission:', error);
            }
        }
    }

    showPushNotification(title, message, data = null) {
        if ('Notification' in window && Notification.permission === 'granted') {
            const notification = new Notification(title, {
                body: message,
                icon: '/static/images/logo.png',
                badge: '/static/images/logo.png',
                data: data,
                tag: 'zimdeliver'
            });

            notification.onclick = () => {
                window.focus();
                notification.close();
                
                if (data && data.url) {
                    window.location.href = data.url;
                }
            };

            // Auto-close after 5 seconds
            setTimeout(() => {
                notification.close();
            }, 5000);
        }
    }

    // Sound notifications
    playNotificationSound() {
        if (this.soundEnabled) {
            // Create a simple notification sound
            const audioContext = new (window.AudioContext || window.webkitAudioContext)();
            const oscillator = audioContext.createOscillator();
            const gainNode = audioContext.createGain();

            oscillator.connect(gainNode);
            gainNode.connect(audioContext.destination);

            oscillator.frequency.setValueAtTime(800, audioContext.currentTime);
            oscillator.frequency.setValueAtTime(600, audioContext.currentTime + 0.1);

            gainNode.gain.setValueAtTime(0.1, audioContext.currentTime);
            gainNode.gain.exponentialRampToValueAtTime(0.01, audioContext.currentTime + 0.2);

            oscillator.start(audioContext.currentTime);
            oscillator.stop(audioContext.currentTime + 0.2);
        }
    }

    // Socket.IO notification events
    setupSocketListeners(socket) {
        if (!socket) return;

        socket.on('new_notification', (data) => {
            this.handleNewNotification(data);
        });

        socket.on('order_updated', (data) => {
            this.showToast(`Order #${data.order_id} updated: ${data.message}`, 'info');
        });
    }

    handleNewNotification(notification) {
        // Update count
        this.notificationCount++;
        this.updateNotificationCount(this.notificationCount);

        // Show push notification
        this.showPushNotification(notification.title, notification.message, {
            url: this.getNotificationUrl(notification)
        });

        // Play sound
        this.playNotificationSound();

        // Show toast
        window.ZimDeliver.showToast(notification.message, 'info');

        // Refresh notifications list if dropdown is open
        const dropdown = document.getElementById('notificationsDropdown');
        if (dropdown && dropdown.classList.contains('show')) {
            this.loadNotifications();
        }
    }

    getNotificationUrl(notification) {
        // Determine URL based on notification type and related_id
        // This is a simplified version - you'd expand this based on your app structure
        switch (notification.type) {
            case 'order_update':
            case 'new_order':
            case 'order_accepted':
            case 'order_collected':
            case 'order_delivered':
                return `/customer/tracking/${notification.related_id}`;
            case 'commission_paid':
                return '/driver/earnings';
            default:
                return '/';
        }
    }

    // Utility method to show toast (delegates to main app)
    showToast(message, type = 'info') {
        if (window.ZimDeliver && window.ZimDeliver.showToast) {
            window.ZimDeliver.showToast(message, type);
        } else {
            // Fallback simple toast
            console.log(`[${type.toUpperCase()}] ${message}`);
        }
    }
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    window.NotificationManager = new NotificationManager();
    
    // Setup socket listeners if socket exists
    if (window.ZimDeliver && window.ZimDeliver.socket) {
        window.NotificationManager.setupSocketListeners(window.ZimDeliver.socket);
    }
});