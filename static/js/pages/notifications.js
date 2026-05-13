(function() {
    'use strict';

    let currentFilter = 'all';
    let page = 1;

    // Event delegation for click actions
    document.addEventListener('click', function(e) {
        const actionEl = e.target.closest('[data-action]');
        if (!actionEl) return;
        const action = actionEl.dataset.action;

        if (action === 'filter') {
            filterNotifications(actionEl.dataset.filter);
        } else if (action === 'notification-click') {
            const item = actionEl.closest('.notification-item');
            if (!item) return;
            handleNotificationClick(item.dataset.notificationId, item.dataset.actionUrl || '#');
        } else if (action === 'mark-as-read') {
            e.stopPropagation();
            const item = actionEl.closest('.notification-item');
            if (!item) return;
            markAsRead(item.dataset.notificationId);
        } else if (action === 'delete-notification') {
            e.stopPropagation();
            const item = actionEl.closest('.notification-item');
            if (!item) return;
            deleteNotification(item.dataset.notificationId);
        } else if (action === 'load-more') {
            loadMoreNotifications();
        } else if (action === 'mark-all-read') {
            markAllAsRead();
        } else if (action === 'refresh') {
            refreshNotifications();
        }
    });

    // Event delegation for change actions
    document.addEventListener('change', function(e) {
        const actionEl = e.target.closest('[data-action]');
        if (!actionEl) return;
        if (actionEl.dataset.action === 'update-setting') {
            updateNotificationSetting(actionEl.dataset.setting, actionEl.checked, actionEl);
        }
    });

    // Filter notifications
    function filterNotifications(filter) {
        currentFilter = filter;
        page = 1;

        fetch(`/notifications/filter/?type=${filter}&page=${page}`, {
            headers: {
                'X-Requested-With': 'XMLHttpRequest'
            }
        })
        .then(response => response.json())
        .then(data => {
            updateNotificationsList(data.notifications);
            updatePagination(data.has_next);
        })
        .catch(error => {
            console.error('Error filtering notifications:', error);
        });
    }

    // Handle notification click
    function handleNotificationClick(notificationId, actionUrl) {
        markAsRead(notificationId);

        if (actionUrl && actionUrl !== '#') {
            window.location.href = actionUrl;
        }
    }

    // Mark as read
    function markAsRead(notificationId) {
        fetch(`/notifications/mark-read/${notificationId}/`, {
            method: 'POST',
            headers: {
                'X-CSRFToken': getCookie('csrftoken'),
                'Content-Type': 'application/json'
            }
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                const notificationItem = document.querySelector(`[data-notification-id="${notificationId}"]`);
                if (notificationItem) {
                    notificationItem.classList.remove('unread');
                    const markReadBtn = notificationItem.querySelector('.btn-outline-secondary');
                    if (markReadBtn) {
                        markReadBtn.remove();
                    }
                }
                updateUnreadCount(data.unread_count);
            }
        })
        .catch(error => {
            console.error('Error marking notification as read:', error);
        });
    }

    // Mark all as read
    function markAllAsRead() {
        fetch('/notifications/mark-all-read/', {
            method: 'POST',
            headers: {
                'X-CSRFToken': getCookie('csrftoken'),
                'Content-Type': 'application/json'
            }
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                document.querySelectorAll('.notification-item.unread').forEach(item => {
                    item.classList.remove('unread');
                    const markReadBtn = item.querySelector('.btn-outline-secondary');
                    if (markReadBtn) {
                        markReadBtn.remove();
                    }
                });
                updateUnreadCount(0);
            }
        })
        .catch(error => {
            console.error('Error marking all notifications as read:', error);
        });
    }

    // Delete notification
    function deleteNotification(notificationId) {
        if (confirm('Are you sure you want to delete this notification?')) {
            fetch(`/notifications/delete/${notificationId}/`, {
                method: 'POST',
                headers: {
                    'X-CSRFToken': getCookie('csrftoken'),
                    'Content-Type': 'application/json'
                }
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    const notificationItem = document.querySelector(`[data-notification-id="${notificationId}"]`);
                    if (notificationItem) {
                        notificationItem.style.transition = 'opacity 0.3s ease';
                        notificationItem.style.opacity = '0';
                        setTimeout(() => {
                            notificationItem.remove();
                            updateUnreadCount(data.unread_count);

                            if (document.querySelectorAll('.notification-item').length === 0) {
                                location.reload();
                            }
                        }, 300);
                    }
                }
            })
            .catch(error => {
                console.error('Error deleting notification:', error);
            });
        }
    }

    // Load more notifications
    function loadMoreNotifications() {
        page++;

        fetch(`/notifications/filter/?type=${currentFilter}&page=${page}`, {
            headers: {
                'X-Requested-With': 'XMLHttpRequest'
            }
        })
        .then(response => response.json())
        .then(data => {
            appendNotifications(data.notifications);
            updatePagination(data.has_next);
        })
        .catch(error => {
            console.error('Error loading more notifications:', error);
        });
    }

    // Update notifications list
    function updateNotificationsList(notifications) {
        const listContainer = document.getElementById('notificationsList');

        if (notifications.length === 0) {
            listContainer.innerHTML = `
                <div class="empty-state">
                    <i class="bi bi-bell"></i>
                    <h4>No Notifications</h4>
                    <p>No notifications found for this filter.</p>
                </div>
            `;
            return;
        }

        listContainer.innerHTML = notifications.map(notification => `
            <div class="notification-item ${notification.is_read ? '' : 'unread'}"
                 data-notification-id="${notification.id}"
                 data-action-url="${notification.action_url || '#'}"
                 data-action="notification-click">
                <div class="d-flex align-items-start gap-3">
                    <div class="notification-icon ${notification.type}">
                        ${getNotificationIcon(notification.type)}
                    </div>
                    <div class="notification-content">
                        <div class="d-flex justify-content-between align-items-start">
                            <div class="notification-title">${notification.title}</div>
                            <div class="notification-actions">
                                ${!notification.is_read ? `
                                    <button type="button" class="btn btn-sm btn-outline-secondary"
                                            data-action="mark-as-read">
                                        <i class="bi bi-check"></i>
                                    </button>
                                ` : ''}
                                <button type="button" class="btn btn-sm btn-outline-danger"
                                        data-action="delete-notification">
                                    <i class="bi bi-trash"></i>
                                </button>
                            </div>
                        </div>
                        <div class="notification-message">${notification.message}</div>
                        <div class="notification-time">
                            <i class="bi bi-clock"></i> ${notification.time_ago}
                        </div>
                    </div>
                </div>
            </div>
        `).join('');
    }

    // Append notifications
    function appendNotifications(notifications) {
        const listContainer = document.getElementById('notificationsList');

        notifications.forEach(notification => {
            const notificationDiv = document.createElement('div');
            notificationDiv.className = `notification-item ${notification.is_read ? '' : 'unread'}`;
            notificationDiv.setAttribute('data-notification-id', notification.id);
            notificationDiv.setAttribute('data-action-url', notification.action_url || '#');
            notificationDiv.setAttribute('data-action', 'notification-click');

            notificationDiv.innerHTML = `
                <div class="d-flex align-items-start gap-3">
                    <div class="notification-icon ${notification.type}">
                        ${getNotificationIcon(notification.type)}
                    </div>
                    <div class="notification-content">
                        <div class="d-flex justify-content-between align-items-start">
                            <div class="notification-title">${notification.title}</div>
                            <div class="notification-actions">
                                ${!notification.is_read ? `
                                    <button type="button" class="btn btn-sm btn-outline-secondary"
                                            data-action="mark-as-read">
                                        <i class="bi bi-check"></i>
                                    </button>
                                ` : ''}
                                <button type="button" class="btn btn-sm btn-outline-danger"
                                        data-action="delete-notification">
                                    <i class="bi bi-trash"></i>
                                </button>
                            </div>
                        </div>
                        <div class="notification-message">${notification.message}</div>
                        <div class="notification-time">
                            <i class="bi bi-clock"></i> ${notification.time_ago}
                        </div>
                    </div>
                </div>
            `;

            listContainer.appendChild(notificationDiv);
        });
    }

    // Get notification icon
    function getNotificationIcon(type) {
        const icons = {
            'property': '<i class="bi bi-house"></i>',
            'message': '<i class="bi bi-envelope"></i>',
            'review': '<i class="bi bi-star"></i>',
            'favorite': '<i class="bi bi-heart"></i>',
            'system': '<i class="bi bi-gear"></i>'
        };
        return icons[type] || '<i class="bi bi-bell"></i>';
    }

    // Update pagination
    function updatePagination(hasNext) {
        const loadMoreBtn = document.querySelector('.text-center.mt-4 button');
        if (loadMoreBtn) {
            loadMoreBtn.style.display = hasNext ? 'block' : 'none';
        }
    }

    // Update unread count
    function updateUnreadCount(count) {
        const navbarBadge = document.querySelector('.notification-badge');
        if (navbarBadge) {
            if (count > 0) {
                navbarBadge.textContent = count;
                navbarBadge.style.display = 'inline-block';
            } else {
                navbarBadge.style.display = 'none';
            }
        }

        const titleElement = document.querySelector('h2');
        if (titleElement) {
            const subtitle = titleElement.nextElementSibling;
            if (count > 0) {
                subtitle.textContent = `${count} unread notification${count !== 1 ? 's' : ''}`;
            } else {
                subtitle.textContent = 'All caught up!';
            }
        }
    }

    // Update notification setting
    function updateNotificationSetting(setting, value, checkboxEl) {
        fetch('/notifications/settings/', {
            method: 'POST',
            headers: {
                'X-CSRFToken': getCookie('csrftoken'),
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                setting: setting,
                value: value
            })
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                showToast('Notification settings updated successfully.');
            } else {
                if (checkboxEl) checkboxEl.checked = !checkboxEl.checked;
                showToast('Failed to update settings. Please try again.', 'error');
            }
        })
        .catch(error => {
            console.error('Error updating notification setting:', error);
            if (checkboxEl) checkboxEl.checked = !checkboxEl.checked;
            showToast('Failed to update settings. Please try again.', 'error');
        });
    }

    // Refresh notifications
    function refreshNotifications() {
        location.reload();
    }

    // Show toast message
    function showToast(message, type) {
        type = type || 'success';
        const toast = document.createElement('div');
        toast.className = `toast align-items-center text-white bg-${type === 'success' ? 'success' : 'danger'} border-0`;
        toast.setAttribute('role', 'alert');
        toast.innerHTML = `
            <div class="d-flex">
                <div class="toast-body">
                    ${message}
                </div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
            </div>
        `;

        document.body.appendChild(toast);

        const bsToast = new bootstrap.Toast(toast);
        bsToast.show();

        toast.addEventListener('hidden.bs.toast', () => {
            toast.remove();
        });
    }

    // Get CSRF token
    function getCookie(name) {
        let cookieValue = null;
        if (document.cookie && document.cookie !== '') {
            const cookies = document.cookie.split(';');
            for (let i = 0; i < cookies.length; i++) {
                const cookie = cookies[i].trim();
                if (cookie.substring(0, name.length + 1) === (name + '=')) {
                    cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                    break;
                }
            }
        }
        return cookieValue;
    }

    // Initialize
    document.addEventListener('DOMContentLoaded', function() {
        setInterval(() => {
            if (document.visibilityState === 'visible') {
                refreshNotifications();
            }
        }, 30000);
    });
})();
