(function() {
    'use strict';

    const pageData = document.getElementById('page-data');
    const data = pageData ? pageData.dataset : {};

    const threadId = parseInt(data.threadId, 10);
    window.currentThreadId = threadId;

    const currentUserId = parseInt(data.currentUserId, 10);
    const currentUserAvatar = data.currentUserAvatar || '';
    const currentUserInitial = data.currentUserInitial || '';
    const otherUserId = parseInt(data.otherUserId, 10);
    const otherUserAvatar = data.otherUserAvatar || '';
    const otherUserInitial = data.otherUserInitial || '';

    const inboxUrl = data.inboxUrl || '/';
    const confirmDeleteThreadMsg = data.confirmDeleteThread || 'Are you sure you want to delete this conversation?';
    const blockedMessage = data.blockedMessage || 'You blocked this user and cannot send messages to them.';
    const blockedByMessage = data.blockedByMessage || 'Cannot send messages to this user.';
    const errorDeletingMessage = data.errorDeletingMessage || 'Error deleting message';

    const messageForm = document.getElementById('messageForm');
    const messageInput = document.getElementById('messageInput');
    const sendBtn = document.getElementById('sendBtn');
    const chatMessages = document.getElementById('chatMessages');
    let chatSocket = null;
    let typingTimeout = null;

    // WebSocket connection
    function connectWebSocket() {
        const wsScheme = window.location.protocol === 'https:' ? 'wss' : 'ws';
        const wsUrl = wsScheme + '://' + window.location.host + '/ws/chat/' + threadId + '/';

        chatSocket = new WebSocket(wsUrl);

        chatSocket.onopen = function() {
            console.log('WebSocket connected');
        };

        chatSocket.onmessage = function(e) {
            const msgData = JSON.parse(e.data);

            if (msgData.type === 'chat_message') {
                const message = msgData.message;
                const isSent = message.sender_id === currentUserId;

                addMessageToChat({
                    message_id: message.id,
                    content: message.content,
                    sender: message.sender_username,
                    created_at: message.created_at
                }, isSent);

                scrollToBottom();

                if (!isSent && chatSocket && chatSocket.readyState === WebSocket.OPEN) {
                    chatSocket.send(JSON.stringify({
                        'type': 'mark_read'
                    }));
                }
            } else if (msgData.type === 'typing') {
                showTypingIndicator(msgData.username, msgData.is_typing);
            } else if (msgData.type === 'message_deleted') {
                const messageEl = document.querySelector('.message[data-message-id="' + msgData.message_id + '"]');
                if (messageEl) {
                    messageEl.remove();
                    removeOrphanedDateDividers();
                }
            }
        };

        chatSocket.onclose = function() {
            console.log('WebSocket closed, reconnecting...');
            setTimeout(connectWebSocket, 3000);
        };

        chatSocket.onerror = function(e) {
            console.error('WebSocket error:', e);
        };
    }

    // Show typing indicator
    function showTypingIndicator(username, isTyping) {
        const typingIndicator = document.getElementById('typingIndicator');
        const typingUser = document.getElementById('typingUser');

        if (typingIndicator && typingUser) {
            if (isTyping) {
                typingUser.textContent = username;
                typingIndicator.classList.remove('d-none');
            } else {
                typingIndicator.classList.add('d-none');
            }
        }
    }

    // Send typing indicator
    function sendTypingIndicator(isTyping) {
        if (chatSocket && chatSocket.readyState === WebSocket.OPEN) {
            chatSocket.send(JSON.stringify({
                'type': 'typing',
                'is_typing': isTyping
            }));
        }
    }

    // Auto-resize textarea
    function autoResize(textarea) {
        textarea.style.height = 'auto';
        textarea.style.height = Math.min(textarea.scrollHeight, 120) + 'px';
        sendBtn.disabled = !textarea.value.trim();
    }

    // Handle keyboard shortcuts
    function handleKeyDown(event) {
        if (event.key === 'Enter' && !event.shiftKey) {
            event.preventDefault();
            sendMessage(event);
        }

        sendTypingIndicator(true);

        if (typingTimeout) {
            clearTimeout(typingTimeout);
        }

        typingTimeout = setTimeout(function() {
            sendTypingIndicator(false);
        }, 2000);
    }

    // Send message
    function sendMessage(event) {
        if (event) {
            event.preventDefault();
        }

        const content = messageInput.value.trim();
        if (!content) return;

        sendTypingIndicator(false);
        if (typingTimeout) {
            clearTimeout(typingTimeout);
        }

        sendBtn.disabled = true;
        sendBtn.innerHTML = '<div class="loading-spinner"></div>';

        if (chatSocket && chatSocket.readyState === WebSocket.OPEN) {
            chatSocket.send(JSON.stringify({
                'type': 'chat_message',
                'content': content
            }));

            messageInput.value = '';
            autoResize(messageInput);
            sendBtn.disabled = false;
            sendBtn.innerHTML = '<i class="bi bi-send"></i>';
        } else {
            const formData = new FormData();
            formData.append('content', content);

            fetch('/messages/send/' + threadId + '/', {
                method: 'POST',
                headers: {
                    'X-CSRFToken': getCookie('csrftoken'),
                },
                body: formData
            })
            .then(function(response) { return response.json(); })
            .then(function(data) {
                if (data.success) {
                    addMessageToChat(data, true);
                    messageInput.value = '';
                    autoResize(messageInput);
                    scrollToBottom();
                } else {
                    alert('Error sending message: ' + data.message);
                }
            })
            .catch(function(error) {
                console.error('Error:', error);
                alert('Error sending message');
            })
            .finally(function() {
                sendBtn.disabled = false;
                sendBtn.innerHTML = '<i class="bi bi-send"></i>';
            });
        }
    }

    // Escape HTML to prevent XSS
    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    // Check if we need to add a date divider
    function shouldAddDateDivider(messageDate) {
        const messages = chatMessages.querySelectorAll('.message');
        if (messages.length === 0) return true;

        const lastMessage = messages[messages.length - 1];
        const lastDateAttr = lastMessage.dataset.createdAt;
        if (!lastDateAttr) return true;

        const lastDate = new Date(lastDateAttr);
        const newDate = new Date(messageDate);

        return lastDate.toDateString() !== newDate.toDateString();
    }

    // Format date for divider
    function formatDateForDivider(dateStr) {
        const date = new Date(dateStr);
        const options = { month: 'short', day: 'numeric', year: 'numeric' };
        return date.toLocaleDateString('en-US', options);
    }

    // Add message to chat
    function addMessageToChat(messageData, isSent) {
        const messageCreatedAt = messageData.created_at_iso || messageData.created_at_full || new Date().toISOString();

        if (shouldAddDateDivider(messageCreatedAt)) {
            const dateDivider = document.createElement('div');
            dateDivider.className = 'date-divider';
            dateDivider.innerHTML = '<span>' + formatDateForDivider(messageCreatedAt) + '</span>';
            chatMessages.appendChild(dateDivider);
        }

        const messageDiv = document.createElement('div');
        messageDiv.className = 'message ' + (isSent ? 'sent' : 'received');
        messageDiv.dataset.messageId = messageData.id || messageData.message_id;
        messageDiv.dataset.createdAt = messageCreatedAt;
        if (messageData.can_delete_for_both !== undefined) {
            messageDiv.dataset.canDeleteForBoth = messageData.can_delete_for_both ? 'true' : 'false';
        }

        let avatarEl;
        if (isSent) {
            if (currentUserAvatar) {
                avatarEl = document.createElement('img');
                avatarEl.src = currentUserAvatar;
                avatarEl.alt = currentUserInitial;
                avatarEl.className = 'message-avatar';
            } else {
                avatarEl = document.createElement('div');
                avatarEl.className = 'message-avatar';
                avatarEl.textContent = currentUserInitial;
            }
        } else {
            if (otherUserAvatar) {
                avatarEl = document.createElement('img');
                avatarEl.src = otherUserAvatar;
                avatarEl.alt = otherUserInitial;
                avatarEl.className = 'message-avatar';
            } else {
                avatarEl = document.createElement('div');
                avatarEl.className = 'message-avatar avatar-gradient-pink';
                avatarEl.textContent = otherUserInitial;
            }
        }
        messageDiv.appendChild(avatarEl);

        const bubble = document.createElement('div');
        bubble.className = 'message-bubble';

        const textP = document.createElement('p');
        textP.className = 'message-text';
        textP.innerHTML = escapeHtml(messageData.content).replace(/\n/g, '<br>');

        const timeDiv = document.createElement('div');
        timeDiv.className = 'message-time';
        timeDiv.textContent = messageData.created_at;

        bubble.appendChild(textP);
        bubble.appendChild(timeDiv);
        messageDiv.appendChild(bubble);

        chatMessages.appendChild(messageDiv);
        scrollToBottom();
    }

    // Scroll to bottom
    function scrollToBottom() {
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    // Remove orphaned date dividers
    function removeOrphanedDateDividers() {
        const children = Array.from(chatMessages.children);

        for (let i = 0; i < children.length; i++) {
            const child = children[i];
            if (child.classList.contains('date-divider')) {
                let hasMessages = false;
                for (let j = i + 1; j < children.length; j++) {
                    const nextChild = children[j];
                    if (nextChild.classList.contains('date-divider')) {
                        break;
                    }
                    if (nextChild.classList.contains('message')) {
                        hasMessages = true;
                        break;
                    }
                }
                if (!hasMessages) {
                    child.remove();
                }
            }
        }
    }

    // Delete thread
    function deleteThread() {
        if (confirm(confirmDeleteThreadMsg)) {
            fetch('/messages/delete/' + threadId + '/', {
                method: 'POST',
                headers: {
                    'X-CSRFToken': getCookie('csrftoken'),
                }
            })
            .then(function(response) { return response.json(); })
            .then(function(data) {
                if (data.success) {
                    window.location.href = inboxUrl;
                }
            })
            .catch(function(error) {
                console.error('Error:', error);
                alert('Error deleting conversation');
            });
        }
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

    // Check block status periodically
    function checkBlockStatus() {
        fetch('/accounts/check-block-status/' + otherUserId + '/')
        .then(function(response) { return response.json(); })
        .then(function(data) {
            const messageFormEl = document.getElementById('messageForm');
            const chatInputContainer = document.querySelector('.chat-input-container');

            if (data.is_blocked || data.is_blocked_by) {
                if (messageFormEl) {
                    messageFormEl.classList.add('d-none');
                }

                let alertDiv = chatInputContainer.querySelector('.alert');
                if (!alertDiv) {
                    alertDiv = document.createElement('div');
                    alertDiv.className = 'alert';
                    chatInputContainer.insertBefore(alertDiv, chatInputContainer.firstChild);
                }

                if (data.is_blocked) {
                    alertDiv.className = 'alert alert-warning m-3';
                    alertDiv.innerHTML = '<i class="bi bi-info-circle"></i> ' + blockedMessage;
                } else if (data.is_blocked_by) {
                    alertDiv.className = 'alert alert-danger m-3';
                    alertDiv.innerHTML = '<i class="bi bi-exclamation-triangle"></i> ' + blockedByMessage;
                }
            } else {
                if (messageFormEl) {
                    messageFormEl.classList.remove('d-none');
                }

                const alertDiv = chatInputContainer.querySelector('.alert');
                if (alertDiv) {
                    alertDiv.remove();
                }
            }
        })
        .catch(function(error) {
            console.error('Error checking block status:', error);
        });
    }

    // Mobile toggle for chat list
    function toggleChatList() {
        window.history.back();
    }

    // Context Menu functionality
    const contextMenu = document.getElementById('contextMenu');
    const deleteMessageModalEl = document.getElementById('deleteMessageModal');
    let deleteMessageModal = null;
    if (deleteMessageModalEl && typeof bootstrap !== 'undefined') {
        deleteMessageModal = new bootstrap.Modal(deleteMessageModalEl);
    }
    let selectedMessageId = null;
    let selectedMessageIsSent = false;
    let selectedMessageCreatedAt = null;
    let selectedMessageCanDeleteForBoth = false;

    // Check if message is within 1 day for "delete for everyone"
    function canDeleteForEveryone(createdAt) {
        if (!createdAt) return false;
        const messageDate = new Date(createdAt);
        const now = new Date();
        const oneDayMs = 24 * 60 * 60 * 1000;
        return (now - messageDate) < oneDayMs;
    }

    // Show delete modal
    function showDeleteModal() {
        contextMenu.classList.remove('show');

        const deleteForBothOption = document.getElementById('deleteForBothOption');
        const deleteForMeOnly = document.getElementById('deleteForMeOnly');
        const deleteForBothCheckbox = document.getElementById('deleteForBoth');
        const expiredNotice = document.getElementById('deleteForBothExpired');

        // Prefer server-sent flag; fall back to local time computation
        const canDeleteBoth = selectedMessageCanDeleteForBoth !== undefined
            ? selectedMessageCanDeleteForBoth
            : canDeleteForEveryone(selectedMessageCreatedAt);

        if (selectedMessageIsSent && canDeleteBoth) {
            deleteForBothOption.classList.remove('d-none');
            deleteForMeOnly.classList.add('d-none');
            if (expiredNotice) expiredNotice.classList.add('d-none');
            deleteForBothCheckbox.checked = false;
        } else if (selectedMessageIsSent && !canDeleteBoth) {
            deleteForBothOption.classList.add('d-none');
            deleteForMeOnly.classList.remove('d-none');
            if (expiredNotice) expiredNotice.classList.remove('d-none');
        } else {
            deleteForBothOption.classList.add('d-none');
            deleteForMeOnly.classList.remove('d-none');
            if (expiredNotice) expiredNotice.classList.add('d-none');
        }

        if (deleteMessageModal) {
            deleteMessageModal.show();
        }
    }

    // Confirm and delete message
    function confirmDeleteMessage() {
        if (!selectedMessageId) return;

        const deleteForBothCheckbox = document.getElementById('deleteForBoth');
        const withinTimeLimit = canDeleteForEveryone(selectedMessageCreatedAt);
        const deleteForBoth = selectedMessageIsSent && withinTimeLimit && deleteForBothCheckbox && deleteForBothCheckbox.checked;

        fetch('/messages/delete-message/' + selectedMessageId + '/', {
            method: 'POST',
            headers: {
                'X-CSRFToken': getCookie('csrftoken'),
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                delete_for_both: deleteForBoth
            })
        })
        .then(function(response) { return response.json(); })
        .then(function(data) {
            if (data.success) {
                const messageEl = document.querySelector('.message[data-message-id="' + selectedMessageId + '"]');
                if (messageEl) {
                    messageEl.remove();
                }

                removeOrphanedDateDividers();

                if (data.deleted_for_both && chatSocket && chatSocket.readyState === WebSocket.OPEN) {
                    chatSocket.send(JSON.stringify({
                        'type': 'message_deleted',
                        'message_id': selectedMessageId
                    }));
                }

                if (deleteMessageModal) {
                    deleteMessageModal.hide();
                }
                selectedMessageId = null;
            } else {
                alert(errorDeletingMessage);
            }
        })
        .catch(function(error) {
            console.error('Error:', error);
            alert(errorDeletingMessage);
        });
    }

    // Initialize
    document.addEventListener('DOMContentLoaded', function() {
        scrollToBottom();

        if (messageInput) {
            messageInput.focus();
        }

        connectWebSocket();

        fetch('/messages/mark-read/' + threadId + '/', {
            method: 'POST',
            headers: {
                'X-CSRFToken': getCookie('csrftoken'),
            }
        });

        // Only check block status on page focus, not via polling
        document.addEventListener('visibilitychange', function() {
            if (!document.hidden) {
                checkBlockStatus();
            }
        });

        // Attach listeners for elements that previously had inline handlers
        if (messageForm) {
            messageForm.addEventListener('submit', sendMessage);
        }
        if (messageInput) {
            messageInput.addEventListener('keydown', handleKeyDown);
            messageInput.addEventListener('input', function() {
                autoResize(this);
            });
        }

        // Event delegation for data-action clicks
        document.addEventListener('click', function(e) {
            const actionEl = e.target.closest('[data-action]');
            if (!actionEl) return;
            const action = actionEl.dataset.action;
            if (action === 'delete-thread') {
                deleteThread();
            } else if (action === 'toggle-chat-list') {
                toggleChatList();
            } else if (action === 'show-delete-modal') {
                showDeleteModal();
            } else if (action === 'confirm-delete-message') {
                confirmDeleteMessage();
            }
        });
    });

    // Right-click handler for messages
    document.addEventListener('contextmenu', function(e) {
        const messageEl = e.target.closest('.message');
        if (messageEl) {
            e.preventDefault();

            selectedMessageId = messageEl.dataset.messageId;
            selectedMessageIsSent = messageEl.classList.contains('sent');
            selectedMessageCreatedAt = messageEl.dataset.createdAt || null;
            // Use server-sent flag if available, otherwise compute locally
            if (messageEl.dataset.canDeleteForBoth !== undefined) {
                selectedMessageCanDeleteForBoth = messageEl.dataset.canDeleteForBoth === 'true';
            } else {
                selectedMessageCanDeleteForBoth = canDeleteForEveryone(selectedMessageCreatedAt);
            }

            let posX = e.clientX;
            let posY = e.clientY;

            const bubble = messageEl.querySelector('.message-bubble');
            if (bubble) {
                const bubbleRect = bubble.getBoundingClientRect();
                if (selectedMessageIsSent) {
                    posX = bubbleRect.left - 10;
                } else {
                    posX = bubbleRect.right + 10;
                }
                posY = bubbleRect.top + (bubbleRect.height / 2);
            }

            contextMenu.style.left = posX + 'px';
            contextMenu.style.top = posY + 'px';
            contextMenu.classList.add('show');

            setTimeout(function() {
                const menuRect = contextMenu.getBoundingClientRect();
                if (menuRect.right > window.innerWidth) {
                    contextMenu.style.left = (posX - menuRect.width) + 'px';
                }
                if (menuRect.left < 0) {
                    contextMenu.style.left = '10px';
                }
                if (menuRect.bottom > window.innerHeight) {
                    contextMenu.style.top = (posY - menuRect.height) + 'px';
                }
                if (menuRect.top < 0) {
                    contextMenu.style.top = '10px';
                }
            }, 0);
        }
    });

    // Hide context menu on click elsewhere
    document.addEventListener('click', function(e) {
        if (!contextMenu.contains(e.target)) {
            contextMenu.classList.remove('show');
        }
    });

    // Hide context menu on scroll
    if (chatMessages) {
        chatMessages.addEventListener('scroll', function() {
            contextMenu.classList.remove('show');
        });
    }
})();
