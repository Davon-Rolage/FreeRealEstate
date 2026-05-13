(function() {
    let notificationSocket = null;
    let reconnectAttempts = 0;
    const maxReconnectAttempts = 5;

    function connectNotificationSocket() {
        const wsScheme = window.location.protocol === 'https:' ? 'wss' : 'ws';
        const wsUrl = `${wsScheme}://${window.location.host}/ws/notifications/`;

        notificationSocket = new WebSocket(wsUrl);

        notificationSocket.onopen = function(e) {
            console.log('Notification WebSocket connected');
            reconnectAttempts = 0;
        };

        notificationSocket.onmessage = function(e) {
            const data = JSON.parse(e.data);

            if (data.type === 'new_message') {
                // Check if user is currently viewing this thread
                const currentThreadId = window.currentThreadId || null;
                const isViewingThread = currentThreadId && currentThreadId == data.thread_id;

                // Only show toast if not viewing the thread
                if (!isViewingThread) {
                    showMessageToast(data);
                    updateNavbarBadge(1);
                }

                // Update conversation list if on inbox page
                if (typeof updateConversationFromNotification === 'function') {
                    updateConversationFromNotification(data);
                }
            }
        };

        notificationSocket.onclose = function(e) {
            console.log('Notification WebSocket closed');
            if (reconnectAttempts < maxReconnectAttempts) {
                reconnectAttempts++;
                setTimeout(connectNotificationSocket, 3000 * reconnectAttempts);
            }
        };

        notificationSocket.onerror = function(e) {
            console.error('Notification WebSocket error:', e);
        };
    }

    function showMessageToast(data) {
        const container = document.getElementById('messageToastContainer');
        if (!container) return;

        const notificationData = document.getElementById('notification-data');

        // Check if popup notifications are enabled
        const popupEnabled = notificationData ? notificationData.dataset.popupEnabled === 'true' : true;
        if (!popupEnabled) return;

        const newMessageText = notificationData ? notificationData.dataset.newMessageText : 'New Message Received';

        const toast = document.createElement('div');
        toast.className = 'message-toast';

        const avatarContent = data.sender.avatar
            ? `<img src="${data.sender.avatar}" alt="${data.sender.username}">`
            : data.sender.username.charAt(0).toUpperCase();

        const truncatedMessage = data.message.content.length > 50
            ? data.message.content.substring(0, 50) + '...'
            : data.message.content;

        toast.innerHTML = `
            <div class="message-toast-header">
                <div class="message-toast-header-title">
                    <i class="bi bi-envelope-fill"></i>
                    ${newMessageText}
                </div>
                <button class="message-toast-close" type="button">&times;</button>
            </div>
            <div class="message-toast-content">
                <div class="message-toast-avatar">${avatarContent}</div>
                <div class="message-toast-body">
                    <div class="message-toast-sender">${data.sender.username}</div>
                    <p class="message-toast-text">${truncatedMessage}</p>
                </div>
            </div>
        `;

        toast.onclick = function() {
            window.location.href = `/messages/?thread=${data.thread_id}`;
        };

        container.appendChild(toast);

        // Auto-remove after 5 seconds
        setTimeout(function() {
            if (toast.parentElement) {
                toast.style.animation = 'slideIn 0.3s ease reverse';
                setTimeout(() => toast.remove(), 300);
            }
        }, 5000);
    }

    function updateNavbarBadge(increment) {
        // Find the messages badge in navbar using the ID
        let badge = document.getElementById('navbarMessagesBadge');

        if (badge) {
            // Update existing badge
            const currentCount = parseInt(badge.textContent) || 0;
            const newCount = currentCount + increment;
            badge.textContent = newCount;
            badge.style.display = newCount > 0 ? 'inline-block' : 'none';
        } else {
            // Fallback: try to find the messages link
            const messagesLink = document.getElementById('navbarMessagesLink') ||
                                 document.querySelector('a[href*="/messages/"]');
            if (messagesLink) {
                badge = document.createElement('span');
                badge.className = 'badge bg-danger ms-2';
                badge.id = 'navbarMessagesBadge';
                badge.textContent = increment;
                messagesLink.appendChild(badge);
            }
        }
    }

    // Event delegation for close buttons
    document.addEventListener('click', function(e) {
        const closeBtn = e.target.closest('.message-toast-close');
        if (closeBtn) {
            e.stopPropagation();
            const toast = closeBtn.closest('.message-toast');
            if (toast) {
                toast.remove();
            }
        }
    });

    // Connect when page loads
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', connectNotificationSocket);
    } else {
        connectNotificationSocket();
    }

    // Expose functions globally for inbox page
    window.showMessageToast = showMessageToast;
    window.updateNavbarBadge = updateNavbarBadge;
})();
