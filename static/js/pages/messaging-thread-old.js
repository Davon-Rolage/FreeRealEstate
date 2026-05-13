(function() {
    'use strict';

    const pageData = document.getElementById('page-data');
    const dataset = pageData ? pageData.dataset : {};
    const threadId = dataset.threadId || '';
    const inboxUrl = dataset.inboxUrl || '/';
    const confirmDeleteText = dataset.confirmDelete || 'Are you sure you want to delete this conversation?';

    // Auto-resize textarea
    function autoResize(textarea) {
        textarea.style.height = 'auto';
        textarea.style.height = Math.min(textarea.scrollHeight, 120) + 'px';

        // Enable/disable send button
        const sendBtn = document.getElementById('sendBtn');
        if (sendBtn) {
            sendBtn.disabled = !textarea.value.trim();
        }
    }

    // Handle keyboard shortcuts
    function handleKeyDown(event) {
        if (event.key === 'Enter' && !event.shiftKey) {
            event.preventDefault();
            sendMessage(event);
        }
    }

    // Send message
    function sendMessage(event) {
        event.preventDefault();

        const messageInput = document.getElementById('messageInput');
        const content = messageInput.value.trim();
        if (!content) return;

        const sendBtn = document.getElementById('sendBtn');
        sendBtn.disabled = true;
        sendBtn.innerHTML = '<div class="loading-spinner"></div>';

        const formData = new FormData();
        formData.append('content', content);

        fetch(`/messages/send/${threadId}/`, {
            method: 'POST',
            headers: {
                'X-CSRFToken': getCookie('csrftoken'),
            },
            body: formData
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                addMessageToChat(data, true);

                // Clear input
                messageInput.value = '';
                autoResize(messageInput);

                // Scroll to bottom
                scrollToBottom();
            } else {
                alert('Error sending message: ' + data.message);
            }
        })
        .catch(error => {
            console.error('Error:', error);
            alert('Error sending message');
        })
        .finally(() => {
            // Re-enable send button
            sendBtn.disabled = false;
            sendBtn.innerHTML = '<i class="bi bi-send"></i>';
        });
    }

    // Add message to chat
    function addMessageToChat(messageData, isSent) {
        const chatMessages = document.getElementById('chatMessages');
        if (!chatMessages) return;

        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${isSent ? 'sent' : 'received'}`;
        messageDiv.dataset.messageId = messageData.message_id;

        messageDiv.innerHTML = `
            <div class="message-bubble">
                <p class="message-text">${messageData.content.replace(/\n/g, '<br>')}</p>
                <div class="message-time">${messageData.created_at}</div>
            </div>
        `;

        chatMessages.appendChild(messageDiv);

        // Scroll to bottom smoothly after adding message
        setTimeout(() => {
            scrollToBottom();
        }, 100);
    }

    // Scroll to bottom
    function scrollToBottom() {
        const chatMessages = document.getElementById('chatMessages');
        if (chatMessages) {
            chatMessages.scrollTop = chatMessages.scrollHeight;
        }
    }

    // Enhanced auto-resize with better height management
    function autoResizeEnhanced(textarea) {
        const originalHeight = textarea.style.height;
        textarea.style.height = 'auto';
        const newHeight = Math.min(textarea.scrollHeight, 120);
        textarea.style.height = newHeight + 'px';

        // Enable/disable send button
        const sendBtn = document.getElementById('sendBtn');
        if (sendBtn) {
            sendBtn.disabled = !textarea.value.trim();
        }

        // Ensure chat container maintains proper layout
        const chatContainer = document.querySelector('.chat-container');
        if (chatContainer) {
            chatContainer.style.height = '100%';
        }
    }

    // Delete thread
    function deleteThread() {
        if (confirm(confirmDeleteText)) {
            fetch(`/messages/delete/${threadId}/`, {
                method: 'POST',
                headers: {
                    'X-CSRFToken': getCookie('csrftoken'),
                }
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    window.location.href = inboxUrl;
                }
            })
            .catch(error => {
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

    // Initialize
    document.addEventListener('DOMContentLoaded', function() {
        scrollToBottom();

        // Focus input
        const messageInput = document.getElementById('messageInput');
        if (messageInput) {
            messageInput.focus();
        }
    });

    // Event delegation for data-action attributes
    document.addEventListener('click', function(e) {
        const actionEl = e.target.closest('[data-action]');
        if (!actionEl) return;

        const actions = (actionEl.dataset.action || '').split(/\s+/).filter(Boolean);
        if (actions.includes('delete-thread')) {
            deleteThread();
        }
    });

    document.addEventListener('submit', function(e) {
        const actionEl = e.target.closest('[data-action]');
        if (!actionEl) return;

        const actions = (actionEl.dataset.action || '').split(/\s+/).filter(Boolean);
        if (actions.includes('send-message')) {
            sendMessage(e);
        }
    });

    document.addEventListener('keydown', function(e) {
        const actionEl = e.target.closest('[data-action]');
        if (!actionEl) return;

        const actions = (actionEl.dataset.action || '').split(/\s+/).filter(Boolean);
        if (actions.includes('handle-keydown')) {
            handleKeyDown(e);
        }
    });

    document.addEventListener('input', function(e) {
        const actionEl = e.target.closest('[data-action]');
        if (!actionEl) return;

        const actions = (actionEl.dataset.action || '').split(/\s+/).filter(Boolean);
        if (actions.includes('auto-resize')) {
            autoResizeEnhanced(e.target);
        }
    });
})();
