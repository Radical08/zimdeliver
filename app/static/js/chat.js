// Chat Management System

class ChatManager {
    constructor() {
        this.socket = null;
        this.currentChatRoom = null;
        this.isConnected = false;
        this.unreadMessages = 0;
        this.typingTimeout = null;
        this.audioContext = null;
        this.init();
    }

    init() {
        this.initializeSocket();
        this.setupEventListeners();
        this.initializeAudio();
        this.loadChatList();
    }

    initializeSocket() {
        if (typeof io !== 'undefined') {
            this.socket = io();
            this.setupSocketListeners();
        }
    }

    setupSocketListeners() {
        this.socket.on('connect', () => {
            this.isConnected = true;
            this.updateConnectionStatus();
            console.log('Chat connected');
        });

        this.socket.on('disconnect', () => {
            this.isConnected = false;
            this.updateConnectionStatus();
            console.log('Chat disconnected');
        });

        this.socket.on('new_message', (data) => {
            this.handleNewMessage(data);
        });

        this.socket.on('user_typing', (data) => {
            this.showTypingIndicator(data);
        });

        this.socket.on('user_joined', (data) => {
            this.showSystemMessage(`${data.user_name} joined the chat`);
        });

        this.socket.on('user_left', (data) => {
            this.showSystemMessage(`${data.user_name} left the chat`);
        });

        this.socket.on('message_read_receipt', (data) => {
            this.handleMessageRead(data);
        });

        this.socket.on('message_deleted', (data) => {
            this.handleMessageDeleted(data);
        });

        this.socket.on('system_message', (data) => {
            this.showSystemMessage(data.content);
        });
    }

    setupEventListeners() {
        // Chat widget toggle
        const chatToggle = document.getElementById('chatToggle');
        const chatWidget = document.getElementById('chatWidget');
        const chatMinimize = document.getElementById('chatMinimize');
        const chatClose = document.getElementById('chatClose');

        if (chatToggle) {
            chatToggle.addEventListener('click', () => {
                chatWidget.style.display = chatWidget.style.display === 'none' ? 'block' : 'none';
                this.updateChatBadge();
            });
        }

        if (chatMinimize) {
            chatMinimize.addEventListener('click', () => {
                chatWidget.classList.toggle('minimized');
            });
        }

        if (chatClose) {
            chatClose.addEventListener('click', () => {
                chatWidget.style.display = 'none';
            });
        }

        // Message input
        const messageInput = document.getElementById('chatMessageInput');
        const sendButton = document.getElementById('chatSendBtn');

        if (messageInput && sendButton) {
            messageInput.addEventListener('input', () => {
                this.handleTyping();
                this.updateSendButton();
            });

            messageInput.addEventListener('keypress', (e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault();
                    this.sendMessage();
                }
            });

            sendButton.addEventListener('click', () => {
                this.sendMessage();
            });
        }

        // Attachment buttons
        const imageBtn = document.getElementById('chatImageBtn');
        const imageInput = document.getElementById('chatImageInput');
        const voiceBtn = document.getElementById('chatVoiceBtn');

        if (imageBtn && imageInput) {
            imageBtn.addEventListener('click', () => {
                imageInput.click();
            });

            imageInput.addEventListener('change', (e) => {
                this.handleImageUpload(e.target.files[0]);
            });
        }

        if (voiceBtn) {
            voiceBtn.addEventListener('click', () => {
                this.toggleVoiceRecording();
            });
        }
    }

    initializeAudio() {
        try {
            this.audioContext = new (window.AudioContext || window.webkitAudioContext)();
        } catch (error) {
            console.warn('Audio context not supported:', error);
        }
    }

    // Chat Room Management
    joinChatRoom(orderId) {
        if (!this.socket || !this.isConnected) return;

        if (this.currentChatRoom) {
            this.leaveChatRoom(this.currentChatRoom);
        }

        this.socket.emit('join_chat', { order_id: orderId });
        this.currentChatRoom = orderId;

        // Load chat history
        this.loadChatHistory(orderId);

        // Update UI
        this.updateChatTitle(`Order #${orderId}`);
        this.enableChatInput();
    }

    leaveChatRoom(orderId) {
        if (!this.socket || !this.isConnected) return;

        this.socket.emit('leave_chat', { order_id: orderId });
        this.currentChatRoom = null;
        this.disableChatInput();
        this.clearChatMessages();
    }

    // Message Handling
    async sendMessage() {
        const input = document.getElementById('chatMessageInput');
        const message = input.value.trim();

        if (!message || !this.currentChatRoom) return;

        try {
            this.socket.emit('send_message', {
                order_id: this.currentChatRoom,
                content: message,
                type: 'text'
            });

            input.value = '';
            this.updateSendButton();
            this.stopTyping();

            // Add message to UI immediately (optimistic update)
            this.addMessageToUI({
                id: 'temp-' + Date.now(),
                sender_id: window.currentUserId, // This should be set globally
                sender_name: 'You',
                sender_type: window.currentUserType,
                content: message,
                message_type: 'text',
                created_at: new Date().toISOString(),
                is_read: false,
                is_system: false
            }, true);

        } catch (error) {
            console.error('Error sending message:', error);
            window.ZimDeliver.showToast('Failed to send message', 'danger');
        }
    }

    handleNewMessage(message) {
        // Don't show if it's from current user (already shown optimistically)
        if (message.sender_id === window.currentUserId) {
            // Update temporary message with real ID if needed
            const tempMessage = document.querySelector(`[data-message-id="temp-"]`);
            if (tempMessage) {
                tempMessage.setAttribute('data-message-id', message.id);
            }
            return;
        }

        this.addMessageToUI(message, false);
        this.playMessageSound();
        this.incrementUnreadCount();

        // Mark as read if chat is active
        if (this.currentChatRoom === message.chat_room_id) {
            this.markMessageAsRead(message.id);
        }
    }

    addMessageToUI(message, isSent) {
        const messagesContainer = document.getElementById('chatMessages');
        if (!messagesContainer) return;

        const messageElement = this.createMessageElement(message, isSent);
        messagesContainer.appendChild(messageElement);
        messagesContainer.scrollTop = messagesContainer.scrollHeight;

        // Remove loading state if present
        const loadingElement = messagesContainer.querySelector('.chat-loading');
        if (loadingElement) {
            loadingElement.remove();
        }
    }

    createMessageElement(message, isSent) {
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${isSent ? 'sent' : 'received'} ${message.is_system ? 'system' : ''}`;
        messageDiv.setAttribute('data-message-id', message.id);

        if (message.is_system) {
            messageDiv.innerHTML = `
                <div class="message-content">
                    <em>${message.content}</em>
                </div>
                <div class="message-time">
                    ${window.ZimDeliver.formatRelativeTime(message.created_at)}
                </div>
            `;
        } else {
            messageDiv.innerHTML = `
                <div class="message-header">
                    <span class="message-sender">${message.sender_name}</span>
                    <span class="message-time">${window.ZimDeliver.formatRelativeTime(message.created_at)}</span>
                </div>
                <div class="message-content">
                    ${this.formatMessageContent(message)}
                </div>
                ${isSent ? `
                    <div class="message-status">
                        <i class="bi bi-${message.is_read ? 'check2-all text-success' : 'check2'}"></i>
                    </div>
                ` : ''}
            `;
        }

        return messageDiv;
    }

    formatMessageContent(message) {
        switch (message.message_type) {
            case 'image':
                return `<img src="${message.file_path}" alt="Shared image" class="message-image" onclick="window.ChatManager.openImageModal('${message.file_path}')">`;
            
            case 'voice':
                return `
                    <div class="message-voice">
                        <button class="voice-play-btn" onclick="window.ChatManager.playVoiceMessage('${message.file_path}')">
                            <i class="bi bi-play-fill"></i>
                        </button>
                        <div class="voice-progress">
                            <div class="voice-progress-fill" style="width: 0%"></div>
                        </div>
                        <span class="voice-duration">0:00</span>
                    </div>
                `;
            
            case 'text':
            default:
                // Convert URLs to links and basic formatting
                return this.formatText(message.content);
        }
    }

    formatText(text) {
        // Convert URLs to links
        text = text.replace(/(https?:\/\/[^\s]+)/g, '<a href="$1" target="_blank" rel="noopener">$1</a>');
        
        // Convert line breaks
        text = text.replace(/\n/g, '<br>');
        
        return text;
    }

    // Typing Indicators
    handleTyping() {
        if (!this.currentChatRoom) return;

        this.socket.emit('typing_start', { order_id: this.currentChatRoom });
        
        clearTimeout(this.typingTimeout);
        this.typingTimeout = setTimeout(() => {
            this.stopTyping();
        }, 1000);
    }

    stopTyping() {
        if (!this.currentChatRoom) return;

        this.socket.emit('typing_stop', { order_id: this.currentChatRoom });
        this.hideTypingIndicator();
    }

    showTypingIndicator(data) {
        const typingElement = document.getElementById('chatTyping');
        const typingUser = document.getElementById('typingUser');
        
        if (typingElement && typingUser) {
            typingUser.textContent = data.user_name;
            typingElement.style.display = 'block';
        }
    }

    hideTypingIndicator() {
        const typingElement = document.getElementById('chatTyping');
        if (typingElement) {
            typingElement.style.display = 'none';
        }
    }

    // File Uploads
    async handleImageUpload(file) {
        if (!file || !file.type.startsWith('image/')) {
            window.ZimDeliver.showToast('Please select a valid image file', 'warning');
            return;
        }

        if (file.size > 10 * 1024 * 1024) { // 10MB limit
            window.ZimDeliver.showToast('Image size must be less than 10MB', 'warning');
            return;
        }

        try {
            const formData = new FormData();
            formData.append('image', file);

            // Show uploading state
            this.showUploadingState();

            const response = await fetch('/api/upload/chat-image', {
                method: 'POST',
                body: formData
            });

            const data = await response.json();

            if (data.success) {
                this.socket.emit('send_message', {
                    order_id: this.currentChatRoom,
                    content: 'Image shared',
                    type: 'image',
                    file_data: data.file_path
                });
            } else {
                throw new Error(data.error);
            }

        } catch (error) {
            console.error('Error uploading image:', error);
            window.ZimDeliver.showToast('Failed to upload image', 'danger');
        } finally {
            this.hideUploadingState();
        }
    }

    // Voice Messages
    async toggleVoiceRecording() {
        if (!this.recorder) {
            await this.startRecording();
        } else {
            await this.stopRecording();
        }
    }

    async startRecording() {
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            this.recorder = new MediaRecorder(stream);
            this.audioChunks = [];

            this.recorder.ondataavailable = (event) => {
                this.audioChunks.push(event.data);
            };

            this.recorder.onstop = async () => {
                const audioBlob = new Blob(this.audioChunks, { type: 'audio/webm' });
                await this.sendVoiceMessage(audioBlob);
                
                stream.getTracks().forEach(track => track.stop());
            };

            this.recorder.start();
            this.updateRecordingUI(true);

        } catch (error) {
            console.error('Error starting recording:', error);
            window.ZimDeliver.showToast('Microphone access denied', 'warning');
        }
    }

    async stopRecording() {
        if (this.recorder && this.recorder.state === 'recording') {
            this.recorder.stop();
            this.updateRecordingUI(false);
        }
    }

    async sendVoiceMessage(audioBlob) {
        try {
            const formData = new FormData();
            formData.append('audio', audioBlob);

            const response = await fetch('/api/upload/chat-voice', {
                method: 'POST',
                body: formData
            });

            const data = await response.json();

            if (data.success) {
                this.socket.emit('send_message', {
                    order_id: this.currentChatRoom,
                    content: 'Voice message',
                    type: 'voice',
                    file_data: data.file_path
                });
            }

        } catch (error) {
            console.error('Error sending voice message:', error);
            window.ZimDeliver.showToast('Failed to send voice message', 'danger');
        }
    }

    // Utility Methods
    updateConnectionStatus() {
        const statusElement = document.getElementById('chatStatus');
        if (statusElement) {
            statusElement.textContent = this.isConnected ? 'Online' : 'Offline';
            statusElement.className = this.isConnected ? 'text-success' : 'text-danger';
        }
    }

    updateSendButton() {
        const input = document.getElementById('chatMessageInput');
        const button = document.getElementById('chatSendBtn');
        
        if (input && button) {
            const hasText = input.value.trim().length > 0;
            button.disabled = !hasText || !this.isConnected || !this.currentChatRoom;
        }
    }

    enableChatInput() {
        const input = document.getElementById('chatMessageInput');
        const button = document.getElementById('chatSendBtn');
        
        if (input) input.disabled = false;
        if (button) button.disabled = false;
    }

    disableChatInput() {
        const input = document.getElementById('chatMessageInput');
        const button = document.getElementById('chatSendBtn');
        
        if (input) input.disabled = true;
        if (button) button.disabled = true;
    }

    clearChatMessages() {
        const messagesContainer = document.getElementById('chatMessages');
        if (messagesContainer) {
            messagesContainer.innerHTML = `
                <div class="text-center text-muted">
                    <i class="bi bi-chat-quote display-6"></i>
                    <p class="mt-2">Select a chat to start messaging</p>
                </div>
            `;
        }
    }

    incrementUnreadCount() {
        this.unreadMessages++;
        this.updateChatBadge();
    }

    updateChatBadge() {
        const badge = document.getElementById('chatBadge');
        if (badge) {
            badge.textContent = this.unreadMessages;
            badge.style.display = this.unreadMessages > 0 ? 'flex' : 'none';
        }
    }

    playMessageSound() {
        if (this.audioContext) {
            const oscillator = this.audioContext.createOscillator();
            const gainNode = this.audioContext.createGain();

            oscillator.connect(gainNode);
            gainNode.connect(this.audioContext.destination);

            oscillator.frequency.setValueAtTime(523.25, this.audioContext.currentTime); // C5
            gainNode.gain.setValueAtTime(0.1, this.audioContext.currentTime);
            gainNode.gain.exponentialRampToValueAtTime(0.01, this.audioContext.currentTime + 0.3);

            oscillator.start(this.audioContext.currentTime);
            oscillator.stop(this.audioContext.currentTime + 0.3);
        }
    }

    // API Methods
    async loadChatHistory(orderId) {
        try {
            const response = await fetch(`/chat/messages/${orderId}`);
            const data = await response.json();

            if (data.success) {
                this.renderChatHistory(data.messages);
            }
        } catch (error) {
            console.error('Error loading chat history:', error);
        }
    }

    async loadChatList() {
        try {
            const response = await fetch('/api/chat/list');
            const data = await response.json();

            if (data.success) {
                this.renderChatList(data.chats);
            }
        } catch (error) {
            console.error('Error loading chat list:', error);
        }
    }

    renderChatHistory(messages) {
        const container = document.getElementById('chatMessages');
        if (!container) return;

        container.innerHTML = '';

        if (messages.length === 0) {
            container.innerHTML = `
                <div class="text-center text-muted">
                    <i class="bi bi-chat-quote display-6"></i>
                    <p class="mt-2">No messages yet. Start the conversation!</p>
                </div>
            `;
            return;
        }

        messages.forEach(message => {
            const isSent = message.sender_id === window.currentUserId;
            this.addMessageToUI(message, isSent);
        });
    }

    renderChatList(chats) {
        // Implementation for chat list sidebar
        // This would populate the chat widget with available chats
    }

    async markMessageAsRead(messageId) {
        try {
            this.socket.emit('message_read', { message_id: messageId });
        } catch (error) {
            console.error('Error marking message as read:', error);
        }
    }

    handleMessageRead(data) {
        const messageElement = document.querySelector(`[data-message-id="${data.message_id}"]`);
        if (messageElement) {
            const statusIcon = messageElement.querySelector('.message-status i');
            if (statusIcon) {
                statusIcon.className = 'bi bi-check2-all text-success';
            }
        }
    }

    handleMessageDeleted(data) {
        const messageElement = document.querySelector(`[data-message-id="${data.message_id}"]`);
        if (messageElement) {
            messageElement.remove();
        }
    }

    showSystemMessage(content) {
        this.addMessageToUI({
            id: 'system-' + Date.now(),
            content: content,
            is_system: true,
            created_at: new Date().toISOString()
        }, false);
    }

    showUploadingState() {
        const messagesContainer = document.getElementById('chatMessages');
        if (messagesContainer) {
            const loadingElement = document.createElement('div');
            loadingElement.className = 'chat-loading text-center text-muted';
            loadingElement.innerHTML = '<i class="bi bi-arrow-up-circle"></i> Uploading...';
            messagesContainer.appendChild(loadingElement);
        }
    }

    hideUploadingState() {
        const loadingElement = document.querySelector('.chat-loading');
        if (loadingElement) {
            loadingElement.remove();
        }
    }

    updateRecordingUI(isRecording) {
        const voiceBtn = document.getElementById('chatVoiceBtn');
        if (voiceBtn) {
            if (isRecording) {
                voiceBtn.innerHTML = '<i class="bi bi-stop-fill"></i>';
                voiceBtn.classList.add('recording');
            } else {
                voiceBtn.innerHTML = '<i class="bi bi-mic"></i>';
                voiceBtn.classList.remove('recording');
            }
        }
    }

    // Image modal
    openImageModal(imageUrl) {
        // Create and show image modal
        const modalHtml = `
            <div class="modal fade" id="imageModal" tabindex="-1">
                <div class="modal-dialog modal-dialog-centered modal-lg">
                    <div class="modal-content">
                        <div class="modal-header">
                            <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                        </div>
                        <div class="modal-body text-center">
                            <img src="${imageUrl}" alt="Chat image" class="img-fluid">
                        </div>
                    </div>
                </div>
            </div>
        `;

        document.body.insertAdjacentHTML('beforeend', modalHtml);
        const modal = new bootstrap.Modal(document.getElementById('imageModal'));
        modal.show();

        // Remove modal from DOM after hide
        document.getElementById('imageModal').addEventListener('hidden.bs.modal', function () {
            this.remove();
        });
    }

    // Voice message playback
    async playVoiceMessage(audioUrl) {
        try {
            const audio = new Audio(audioUrl);
            audio.play();
        } catch (error) {
            console.error('Error playing voice message:', error);
        }
    }
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    window.ChatManager = new ChatManager();
    
    // Global function to join chat from order pages
    window.joinOrderChat = function(orderId) {
        if (window.ChatManager) {
            window.ChatManager.joinChatRoom(orderId);
            
            // Show chat widget if hidden
            const chatWidget = document.getElementById('chatWidget');
            if (chatWidget) {
                chatWidget.style.display = 'block';
            }
        }
    };
});