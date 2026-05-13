(function() {
    'use strict';

let currentThreadId = null;
let messagesEnd = null;
let chatSocket = null;
let typingTimeout = null;

// Page data
const pageData = document.getElementById('page-data');
const currentUserId = parseInt(pageData.dataset.userId, 10);

// Translations
const t = {
    you: pageData.dataset.transYou || 'You:',
    loadingConversation: pageData.dataset.transLoadingConversation || 'Loading conversation...',
    selectConversation: pageData.dataset.transSelectConversation || 'Select a conversation',
    chooseConversation: pageData.dataset.transChooseConversation || 'Choose a conversation from the list to start messaging',
    errorLoadingConversation: pageData.dataset.transErrorLoadingConversation || 'Error loading conversation',
    pleaseTryAgainLater: pageData.dataset.transPleaseTryAgainLater || 'Please try again later',
    blockedUserMessage: pageData.dataset.transBlockedUserMessage || 'You blocked this user and cannot send messages to them.',
    failedSendMessage: pageData.dataset.transFailedSendMessage || 'Failed to send message. Please try again.',
    justNow: pageData.dataset.transJustNow || 'Just now',
    noMessages: pageData.dataset.transNoMessages || 'No messages',
    unpinConversation: pageData.dataset.transUnpinConversation || 'Unpin conversation',
    pinConversation: pageData.dataset.transPinConversation || 'Pin conversation',
    unblockUser: pageData.dataset.transUnblockUser || 'Unblock user',
    blockUser: pageData.dataset.transBlockUser || 'Block user',
    pinned: pageData.dataset.transPinned || 'Pinned',
    back: pageData.dataset.transBack || 'Back',
    errorBlockStatus: pageData.dataset.transErrorBlockStatus || 'Error updating block status',
    errorDeleteMessage: pageData.dataset.transErrorDeleteMessage || 'Error deleting message',
};

// Current user avatar info
const currentUserAvatar = pageData.dataset.userAvatar || '';
const currentUserInitial = pageData.dataset.userInitial || '';

// Initialize
document.addEventListener('DOMContentLoaded', function() {
    // On mobile, show conversation list by default
    if (window.innerWidth <= 768) {
        const sidebar = document.querySelector('.conversations-sidebar');
        if (sidebar) {
            sidebar.classList.add('show');
        }
    }

    // Check if thread parameter is in URL
    const urlParams = new URLSearchParams(window.location.search);
    const threadId = urlParams.get('thread');
    if (threadId) {
        loadConversation(threadId);
    }

    // Setup search functionality
    setupSearch();

    // Setup event delegation for data-action clicks
    setupActionDelegation();

    // Initialize modals
    deleteConversationModal = new bootstrap.Modal(document.getElementById('deleteConversationModal'));
    blockUserModal = new bootstrap.Modal(document.getElementById('blockUserModal'));
    deleteMessageModal = new bootstrap.Modal(document.getElementById('deleteMessageModal'));
});

// WebSocket connection management
function connectWebSocket(threadId) {
    // Close existing connection if any
    if (chatSocket) {
        chatSocket.close();
    }
    
    const wsScheme = window.location.protocol === 'https:' ? 'wss' : 'ws';
    const wsUrl = `${wsScheme}://${window.location.host}/ws/chat/${threadId}/`;
    
    chatSocket = new WebSocket(wsUrl);
    
    chatSocket.onopen = function(e) {
        console.log('WebSocket connected');
    };
    
    chatSocket.onmessage = function(e) {
        const data = JSON.parse(e.data);
        
        if (data.type === 'chat_message') {
            const message = data.message;
            const isSent = message.sender_id === currentUserId;
            
            // Add message to chat
            addMessageToChat({
                id: message.id,
                content: message.content,
                sender: message.sender_username,
                sender_avatar: message.sender_avatar,
                created_at: message.created_at,
                created_at_iso: message.created_at_full || new Date().toISOString()
            }, isSent);
            
            // Scroll to bottom
            scrollToBottom();
            
            // If message is from someone else, mark as read
            if (!isSent) {
                // Update conversation list
                updateConversationInList(currentThreadId, message.content, message.sender_username + ': ' + message.content);
                
                // Mark as read since we're viewing the conversation
                if (chatSocket && chatSocket.readyState === WebSocket.OPEN) {
                    chatSocket.send(JSON.stringify({
                        'type': 'mark_read'
                    }));
                }
            }
        } else if (data.type === 'typing') {
            showTypingIndicator(data.username, data.is_typing);
        } else if (data.type === 'message_deleted') {
            // Remove message from DOM when deleted by other user
            const messageEl = document.querySelector(`.message[data-message-id="${data.message_id}"]`);
            if (messageEl) {
                messageEl.remove();
                // Remove orphaned date dividers
                removeOrphanedDateDividers();
                // Update sidebar
                updateSidebarAfterDelete();
            }
        }
    };
    
    chatSocket.onclose = function(e) {
        console.log('WebSocket closed');
        // Attempt to reconnect after 3 seconds if we still have the same thread open
        setTimeout(function() {
            if (currentThreadId === threadId) {
                console.log('Attempting to reconnect...');
                connectWebSocket(threadId);
            }
        }, 3000);
    };
    
    chatSocket.onerror = function(e) {
        console.error('WebSocket error:', e);
    };
}

// Show typing indicator
function showTypingIndicator(username, isTyping) {
    const typingIndicator = document.getElementById('typingIndicator');
    const typingUser = document.getElementById('typingUser');
    
    if (typingIndicator) {
        if (isTyping) {
            if (typingUser) {
                typingUser.textContent = username;
            }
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

// Setup event delegation for data-action clicks
function setupActionDelegation() {
    document.addEventListener('click', function(e) {
        const actionEl = e.target.closest('[data-action]');
        if (!actionEl) return;
        const action = actionEl.dataset.action;

        switch (action) {
            case 'load-conversation': {
                const item = actionEl.closest('.conversation-item');
                if (item) {
                    loadConversation(item.dataset.threadId);
                }
                break;
            }
            case 'show-conversation-list':
                showConversationList();
                break;
            case 'show-delete-modal':
                showDeleteModal();
                break;
            case 'pin-selected-conversation':
                pinSelectedConversation();
                break;
            case 'delete-selected-conversation':
                deleteSelectedConversation();
                break;
            case 'block-selected-user':
                blockSelectedUser();
                break;
            case 'confirm-delete-message':
                confirmDeleteMessage();
                break;
            case 'confirm-delete-conversation':
                confirmDeleteConversation();
                break;
            case 'confirm-block-user':
                confirmBlockUser();
                break;
        }
    });

    // Context menu for conversation items
    const conversationsList = document.getElementById('conversationsList');
    if (conversationsList) {
        conversationsList.addEventListener('contextmenu', function(e) {
            const item = e.target.closest('.conversation-item');
            if (!item) return;
            e.preventDefault();
            e.stopPropagation();
            showConversationContextMenu(e, item);
        });
    }
}

// Setup search functionality
function setupSearch() {
    const searchInput = document.getElementById('searchInput');
    const conversationItems = document.querySelectorAll('.conversation-item');
    
    searchInput.addEventListener('input', function() {
        const query = this.value.toLowerCase();
        
        conversationItems.forEach(item => {
            const name = item.querySelector('.conversation-name').textContent.toLowerCase();
            const message = item.querySelector('.conversation-message').textContent.toLowerCase();
            
            if (name.includes(query) || message.includes(query)) {
                item.classList.remove('search-hidden');
                item.classList.add('search-visible');
            } else {
                item.classList.remove('search-visible');
                item.classList.add('search-hidden');
            }
        });
    });
}

// Conversation context menu variables
const conversationContextMenu = document.getElementById('conversationContextMenu');
let selectedConversationId = null;
let selectedConversationIsPinned = false;
let selectedOtherUserId = null;
let selectedIsBlocked = false;

// Show conversation context menu on right-click
function showConversationContextMenu(e, item) {
    const threadId = item.dataset.threadId;
    const isPinned = item.dataset.isPinned === 'true';
    const otherUserId = item.dataset.otherUserId;
    const isBlocked = item.dataset.isBlocked === 'true';
    e.preventDefault();
    e.stopPropagation();
    
    selectedConversationId = threadId;
    selectedConversationIsPinned = isPinned;
    selectedOtherUserId = otherUserId;
    selectedIsBlocked = isBlocked;
    
    // Update menu text based on pin status
    const pinMenuText = document.getElementById('pinMenuText');
    const pinMenuItem = document.getElementById('pinMenuItem');
    const pinIcon = pinMenuItem.querySelector('i');
    if (isPinned) {
        pinMenuText.textContent = t.unpinConversation;
        pinIcon.classList.add('pin-active');
    } else {
        pinMenuText.textContent = t.pinConversation;
        pinIcon.classList.remove('pin-active');
    }
    
    // Update block/unblock menu item
    const blockMenuText = document.getElementById('blockMenuText');
    const blockMenuItem = document.getElementById('blockUserMenuItem');
    if (isBlocked) {
        blockMenuText.textContent = t.unblockUser;
        blockMenuItem.querySelector('i').className = 'fas fa-user-check';
    } else {
        blockMenuText.textContent = t.blockUser;
        blockMenuItem.querySelector('i').className = 'fas fa-user-slash';
    }
    
    // Hide block option for Saved Messages (when otherUserId is null)
    if (otherUserId === null || otherUserId === 'null') {
        blockMenuItem.classList.add('d-none');
    } else {
        blockMenuItem.classList.remove('d-none');
    }
    
    // Position context menu closer to cursor
    conversationContextMenu.style.left = (e.pageX + 5) + 'px';
    conversationContextMenu.style.top = (e.pageY + 5) + 'px';
    conversationContextMenu.classList.add('show');
    
    // Adjust position if menu goes off screen
    setTimeout(() => {
        const menuRect = conversationContextMenu.getBoundingClientRect();
        if (menuRect.right > window.innerWidth) {
            conversationContextMenu.style.left = (e.pageX - menuRect.width + 5) + 'px';
        }
        if (menuRect.bottom > window.innerHeight) {
            conversationContextMenu.style.top = (e.pageY - menuRect.height + 5) + 'px';
        }
    }, 0);
}

// Pin selected conversation from context menu
function pinSelectedConversation() {
    conversationContextMenu.classList.remove('show');
    if (selectedConversationId) {
        togglePin(selectedConversationId);
    }
}

// Delete conversation modal
let deleteConversationModal = null;
// Block user modal
let blockUserModal = null;

// Delete selected conversation from context menu - show modal
function deleteSelectedConversation() {
    conversationContextMenu.classList.remove('show');
    if (selectedConversationId) {
        deleteConversationModal.show();
    }
}

// Confirm and delete conversation
function confirmDeleteConversation() {
    if (!selectedConversationId) return;
    
    fetch(`/messages/delete/${selectedConversationId}/`, {
        method: 'POST',
        headers: {
            'X-CSRFToken': getCookie('csrftoken'),
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            // Remove conversation from list
            const conversationItem = document.querySelector(`[data-thread-id="${selectedConversationId}"]`);
            if (conversationItem) {
                conversationItem.remove();
            }
            // Clear chat area if this was the active conversation
            if (currentThreadId == selectedConversationId) {
                const chatArea = document.getElementById('chatArea');
                chatArea.innerHTML = `
                    <div class="empty-state">
                        <i class="fas fa-comments empty-icon"></i>
                        <h3 class="empty-title">${t.selectConversation}</h3>
                        <p class="empty-text">${t.chooseConversation}</p>
                    </div>
                `;
                currentThreadId = null;
            }
            
            deleteConversationModal.hide();
            selectedConversationId = null;
        }
    })
    .catch(error => {
        console.error('Error deleting conversation:', error);
    });
}

// Block selected user from context menu - show modal
function blockSelectedUser() {
    conversationContextMenu.classList.remove('show');
    if (selectedConversationId) {
        // Hide block option for Saved Messages
        const conversationItem = document.querySelector(`[data-thread-id="${selectedConversationId}"]`);
        if (conversationItem && conversationItem.querySelector('.saved-messages-avatar')) {
            // This is Saved Messages, don't show block modal
            return;
        }
        blockUserModal.show();
    }
}

// Confirm and block/unblock user
function confirmBlockUser() {
    if (!selectedConversationId || !selectedOtherUserId) return;
    
    // Make the block/unblock request
    fetch(`/accounts/block-user/${selectedOtherUserId}/`, {
        method: 'POST',
        headers: {
            'X-CSRFToken': getCookie('csrftoken'),
            'Content-Type': 'application/json'
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            // Update the conversation item's block status
            const conversationItem = document.querySelector(`[data-thread-id="${selectedConversationId}"]`);
            if (conversationItem) {
                conversationItem.dataset.isBlocked = data.is_blocked ? 'true' : 'false';

            }
            
            // Clear chat area if this was the active conversation
            if (currentThreadId == selectedConversationId) {
                const chatArea = document.getElementById('chatArea');
                chatArea.innerHTML = `
                    <div class="empty-state">
                        <i class="fas fa-comments empty-icon"></i>
                        <h3 class="empty-title">${t.selectConversation}</h3>
                        <p class="empty-text">${t.chooseConversation}</p>
                    </div>
                `;
                currentThreadId = null;
            }
            
            blockUserModal.hide();
            selectedConversationId = null;
            selectedOtherUserId = null;
            selectedIsBlocked = false;
        } else {
            alert(data.message || t.errorBlockStatus);
        }
    })
    .catch(error => {
        console.error('Error updating block status:', error);
        alert(t.errorBlockStatus);
    });
}

// Toggle pin status for a conversation
function togglePin(threadId) {
    fetch(`/messages/toggle-pin/${threadId}/`, {
        method: 'POST',
        headers: {
            'X-CSRFToken': getCookie('csrftoken'),
            'Content-Type': 'application/json'
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            const conversationItem = document.querySelector(`[data-thread-id="${threadId}"]`);
            if (conversationItem) {
                const isPinned = data.is_pinned;
                conversationItem.dataset.isPinned = isPinned ? 'true' : 'false';
                
                if (isPinned) {
                    conversationItem.classList.add('pinned');
                    // Add pin indicator if not exists
                    if (!conversationItem.querySelector('.pin-indicator')) {
                        const pinIndicator = document.createElement('div');
                        pinIndicator.className = 'pin-indicator';
                        pinIndicator.title = t.pinned;
                        pinIndicator.textContent = '📌';
                        conversationItem.insertBefore(pinIndicator, conversationItem.firstChild);
                    }
                    // Move to very top of list
                    const conversationsList = document.getElementById('conversationsList');
                    conversationsList.insertBefore(conversationItem, conversationsList.firstChild);
                } else {
                    conversationItem.classList.remove('pinned');
                    // Remove pin indicator
                    const pinIndicator = conversationItem.querySelector('.pin-indicator');
                    if (pinIndicator) {
                        pinIndicator.remove();
                    }
                    // Move after pinned items (will be sorted by date on next reload)
                    const conversationsList = document.getElementById('conversationsList');
                    const lastPinned = conversationsList.querySelector('.conversation-item.pinned:last-of-type');
                    if (lastPinned && lastPinned.nextSibling) {
                        conversationsList.insertBefore(conversationItem, lastPinned.nextSibling);
                    }
                }
                

            }
        }
    })
    .catch(error => {
        console.error('Error toggling pin:', error);
    });
}

// Load conversation
function loadConversation(threadId) {
    // Update active state
    document.querySelectorAll('.conversation-item').forEach(item => {
        item.classList.remove('active');
    });
    
    const activeItem = document.querySelector(`[data-thread-id="${threadId}"]`);
    if (activeItem) {
        activeItem.classList.add('active');
    }
    
    // On mobile, hide conversation list and show chat
    if (window.innerWidth <= 768) {
        const sidebar = document.querySelector('.conversations-sidebar');
        if (sidebar) {
            sidebar.classList.remove('show');
        }
    }
    
    // Show loading state
    const chatArea = document.getElementById('chatArea');
    const backBtn = document.createElement('button');
    backBtn.type = 'button';
    backBtn.className = 'btn btn-outline-secondary mobile-back-btn';
    backBtn.id = 'mobileBackBtn';
    backBtn.dataset.action = 'show-conversation-list';
    if (window.innerWidth > 768) {
        backBtn.classList.add('d-none');
    }
    backBtn.innerHTML = '<i class="bi bi-arrow-left"></i> ' + t.back;

    const loadingContainer = document.createElement('div');
    loadingContainer.className = 'chat-loading-container';

    const loadingInner = document.createElement('div');
    loadingInner.className = 'chat-loading-inner';

    const spinner = document.createElement('i');
    spinner.className = 'fas fa-spinner fa-spin chat-loading-spinner';

    const loadingText = document.createElement('p');
    loadingText.className = 'chat-loading-text';
    loadingText.textContent = t.loadingConversation;

    loadingInner.appendChild(spinner);
    loadingInner.appendChild(loadingText);
    loadingContainer.appendChild(loadingInner);

    chatArea.innerHTML = '';
    chatArea.appendChild(backBtn);
    chatArea.appendChild(loadingContainer);
    
    // Fetch conversation content
    fetch(`/messages/thread/${threadId}/`, {
        headers: {
            'X-Requested-With': 'XMLHttpRequest'
        }
    })
    .then(response => response.text())
    .then(html => {
        chatArea.innerHTML = html;
        currentThreadId = threadId;
        window.currentThreadId = threadId;  // Expose globally for notification system
        
        // Initialize chat functionality
        initializeChat();
        
        // Mark as read
        markAsRead(threadId);
        
        // Remove unread badge
        const unreadBadge = activeItem.querySelector('.unread-badge');
        if (unreadBadge) {
            unreadBadge.remove();
        }
        
        // Only scroll to bottom if there are messages
        const messagesArea = document.querySelector('.messages-area');
        if (messagesArea && messagesArea.children.length > 0) {
            scrollToBottom();
        }
        
        // Connect WebSocket for real-time updates
        connectWebSocket(threadId);
    })
    .catch(error => {
        console.error('Error loading conversation:', error);
        chatArea.innerHTML = `
            <div class="empty-state">
                <i class="fas fa-exclamation-triangle empty-icon"></i>
                <h3 class="empty-title">${t.errorLoadingConversation}</h3>
                <p class="empty-text">${t.pleaseTryAgainLater}</p>
            </div>
        `;
    });
}

// Initialize chat functionality
function initializeChat() {
    const messageForm = document.getElementById('messageForm');
    const messageInput = document.getElementById('messageInput');
    const sendButton = document.getElementById('sendButton');
    
    // Show/hide mobile back button based on screen size
    const mobileBackBtn = document.getElementById('mobileBackBtn');
    if (mobileBackBtn) {
        if (window.innerWidth <= 768) {
            mobileBackBtn.classList.remove('d-none');
        } else {
            mobileBackBtn.classList.add('d-none');
        }
    }
    
    // Hide typing indicator when loading new conversation
    const typingIndicator = document.getElementById('typingIndicator');
    if (typingIndicator) {
        typingIndicator.classList.add('d-none');
    }
    
    if (messageForm) {
        messageForm.addEventListener('submit', sendMessage);
        
        if (messageInput) {
            messageInput.addEventListener('input', function() {
                sendButton.disabled = !this.value.trim();
                autoResize(this);
                
                // Send typing indicator
                sendTypingIndicator(true);
                
                // Clear previous timeout
                if (typingTimeout) {
                    clearTimeout(typingTimeout);
                }
                
                // Stop typing indicator after 2 seconds of no input
                typingTimeout = setTimeout(function() {
                    sendTypingIndicator(false);
                }, 2000);
            });
            
            messageInput.addEventListener('keydown', function(e) {
                if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault();
                    sendMessage(e);
                }
            });
        }
    }
    
    messagesEnd = document.getElementById('messagesEnd');
}

// Escape HTML to prevent XSS
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Send message
function sendMessage(e) {
    e.preventDefault();
    
    const form = e.target;
    const messageInput = document.getElementById('messageInput');
    const sendButton = document.getElementById('sendButton');
    const content = messageInput.value.trim();
    
    if (!content || !currentThreadId) return;
    
    // Check block status before sending
    const activeConversation = document.querySelector(`[data-thread-id="${currentThreadId}"]`);
    if (activeConversation && activeConversation.dataset.isBlocked === 'true') {
        alert(t.blockedUserMessage);
        return;
    }
    
    // Stop typing indicator
    sendTypingIndicator(false);
    if (typingTimeout) {
        clearTimeout(typingTimeout);
    }
    
    // Disable send button
    sendButton.disabled = true;
    sendButton.innerHTML = '<i class="fas fa-spinner fa-spin"></i>';
    
    // Try WebSocket first, fallback to HTTP
    if (chatSocket && chatSocket.readyState === WebSocket.OPEN) {
        // Send via WebSocket
        chatSocket.send(JSON.stringify({
            'type': 'chat_message',
            'content': content
        }));
        
        // Clear input immediately (message will appear via WebSocket callback)
        messageInput.value = '';
        messageInput.style.height = 'auto';
        sendButton.disabled = true;
        sendButton.innerHTML = '<i class="fas fa-paper-plane"></i>';
        
        // Update conversation list
        updateConversationInList(currentThreadId, content, t.you + ' ' + content);
    } else {
        // Fallback to HTTP POST
        const formData = new FormData();
        formData.append('content', content);
        formData.append('csrfmiddlewaretoken', getCookie('csrftoken'));
        
        fetch(`/messages/send/${currentThreadId}/`, {
            method: 'POST',
            body: formData,
            headers: {
                'X-Requested-With': 'XMLHttpRequest'
            }
        })
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        })
        .then(data => {
            if (data.success) {
                // Add message to chat
                addMessageToChat(data, true);
                
                // Update conversation list with new message
                updateConversationInList(currentThreadId, data.content, t.you + ' ' + data.content);
                
                // Clear input
                messageInput.value = '';
                messageInput.style.height = 'auto';
                sendButton.disabled = true;
                
                // Scroll to bottom
                scrollToBottom();
            } else {
                throw new Error(data.error || 'Failed to send message');
            }
        })
        .catch(error => {
            console.error('Error sending message:', error);
            alert(t.failedSendMessage);
        })
        .finally(() => {
            sendButton.innerHTML = '<i class="fas fa-paper-plane"></i>';
        });
    }
}

// Check if we need to add a date divider
function shouldAddDateDivider(messagesArea, messageDate) {
    const messages = messagesArea.querySelectorAll('.message');
    if (messages.length === 0) return true;
    
    // Get the last message's date
    const lastMessage = messages[messages.length - 1];
    const lastDateAttr = lastMessage.dataset.createdAt;
    if (!lastDateAttr) return true;
    
    const lastDate = new Date(lastDateAttr);
    const newDate = new Date(messageDate);
    
    // Compare dates (ignoring time)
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
    const messagesArea = document.querySelector('.messages-area');
    if (!messagesArea) return;
    
    // Validate messageData
    if (!messageData || !messageData.content) {
        console.error('Invalid message data:', messageData);
        return;
    }
    
    const messageCreatedAt = messageData.created_at_iso || new Date().toISOString();
    
    // Check if we need to add a date divider
    if (shouldAddDateDivider(messagesArea, messageCreatedAt)) {
        const dateDivider = document.createElement('div');
        dateDivider.className = 'date-divider';
        dateDivider.innerHTML = `<span>${formatDateForDivider(messageCreatedAt)}</span>`;
        messagesArea.appendChild(dateDivider);
    }
    
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${isSent ? 'sent' : 'received'}`;
    
    // Add message ID and context menu handler for deletion
    if (messageData.id) {
        messageDiv.dataset.messageId = messageData.id;
        messageDiv.dataset.createdAt = messageCreatedAt;
        if (messageData.can_delete_for_both !== undefined) {
            messageDiv.dataset.canDeleteForBoth = messageData.can_delete_for_both ? 'true' : 'false';
        }
        messageDiv.addEventListener('contextmenu', function(e) {
            showContextMenu(e, messageData.id, isSent, messageCreatedAt, messageData.can_delete_for_both);
        });
    }
    
    // Build avatar HTML based on whether user has a profile picture
    let avatar;
    if (isSent) {
        if (currentUserAvatar) {
            avatar = `<img src="${currentUserAvatar}" alt="${currentUserInitial}" class="message-avatar">`;
        } else {
            avatar = `<div class="message-avatar">${currentUserInitial}</div>`;
        }
    } else {
        // Use sender_avatar from WebSocket message, or fall back to window.otherUserAvatar set by thread_content.html
        const senderAvatar = messageData.sender_avatar || window.otherUserAvatar;
        const senderInitial = messageData.sender ? messageData.sender.charAt(0).toUpperCase() : (window.otherUserInitial || '?');
        if (senderAvatar) {
            avatar = `<img src="${senderAvatar}" alt="${messageData.sender || ''}" class="message-avatar">`;
        } else {
            avatar = `<div class="message-avatar">${senderInitial}</div>`;
        }
    }
    
    // Get current time for sent messages
    const currentTime = new Date().toLocaleTimeString('en-US', { 
        hour: 'numeric', 
        minute: '2-digit',
        hour12: false 
    });
    
    const safeContent = escapeHtml(messageData.content).replace(/\n/g, '<br>');
    messageDiv.innerHTML = `
        ${avatar}
        <div class="message-content">
            <div class="message-bubble">
                <p class="message-text">${safeContent}</p>
            </div>
            <p class="message-time">${isSent ? currentTime : (messageData.created_at || 'Just now')}</p>
        </div>
    `;
    
    // Always append to the end of messages area
    messagesArea.appendChild(messageDiv);
    
    // Scroll to bottom immediately
    scrollToBottom();
}

// Update conversation in list
function updateConversationInList(threadId, content, preview) {
    const conversationItem = document.querySelector(`[data-thread-id="${threadId}"]`);
    if (conversationItem) {
        const messageElement = conversationItem.querySelector('.conversation-message');
        const timeElement = conversationItem.querySelector('.conversation-time');
        
        if (messageElement) {
            messageElement.textContent = preview.substring(0, 50) + (preview.length > 50 ? '...' : '');
        }
        
        if (timeElement) {
            timeElement.textContent = 'Just now';
        }
        
        // Move this conversation to the appropriate position
        const conversationsList = document.getElementById('conversationsList');
        if (conversationsList && conversationItem.parentNode === conversationsList) {
            const isPinned = conversationItem.classList.contains('pinned');
            
            if (isPinned) {
                // If pinned, move to top of pinned items
                const firstPinned = conversationsList.querySelector('.conversation-item.pinned');
                if (firstPinned && firstPinned !== conversationItem) {
                    conversationsList.insertBefore(conversationItem, firstPinned);
                }
            } else {
                // If not pinned, move to top of unpinned items (after all pinned)
                const firstUnpinned = conversationsList.querySelector('.conversation-item:not(.pinned)');
                if (firstUnpinned && firstUnpinned !== conversationItem) {
                    conversationsList.insertBefore(conversationItem, firstUnpinned);
                } else if (!firstUnpinned) {
                    // All items are pinned, append at end
                    conversationsList.appendChild(conversationItem);
                }
            }
        }
    }
}

// Auto-resize textarea
function autoResize(textarea) {
    // Store current scroll position
    const scrollPosition = window.pageYOffset || document.documentElement.scrollTop;
    
    textarea.style.height = 'auto';
    textarea.style.height = Math.min(textarea.scrollHeight, 120) + 'px';
    
    // Restore scroll position to prevent jumping
    window.scrollTo(0, scrollPosition);
    
    // Enable/disable send button
    const sendBtn = document.getElementById('sendButton');
    if (sendBtn) {
        sendBtn.disabled = !textarea.value.trim();
    }
}

// Scroll to bottom of messages area only
function scrollToBottom() {
    const messagesArea = document.querySelector('.messages-area');
    if (messagesArea) {
        messagesArea.scrollTop = messagesArea.scrollHeight;
    }
}

// Mark conversation as read
function markAsRead(threadId) {
    fetch(`/messages/mark-read/${threadId}/`, {
        method: 'POST',
        headers: {
            'X-Requested-With': 'XMLHttpRequest',
            'X-CSRFToken': getCookie('csrftoken')
        }
    })
    .catch(error => console.error('Error marking as read:', error));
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

// Update conversation from notification (called from base.html notification system)
function updateConversationFromNotification(data) {
    const threadId = data.thread_id;
    const conversationItem = document.querySelector(`[data-thread-id="${threadId}"]`);
    const isViewingThisThread = currentThreadId && currentThreadId == threadId;
    
    if (conversationItem) {
        // Update the message preview
        const messageElement = conversationItem.querySelector('.conversation-message');
        const timeElement = conversationItem.querySelector('.conversation-time');
        
        if (messageElement) {
            const preview = data.message.content.substring(0, 50) + (data.message.content.length > 50 ? '...' : '');
            messageElement.textContent = preview;
        }
        
        if (timeElement) {
            timeElement.textContent = t.justNow;
        }
        
        // Only update unread badge if not currently viewing this thread
        if (!isViewingThisThread) {
            let badge = conversationItem.querySelector('.unread-badge');
            if (badge) {
                const currentCount = parseInt(badge.textContent) || 0;
                badge.textContent = currentCount + 1;
            } else {
                badge = document.createElement('div');
                badge.className = 'unread-badge';
                badge.textContent = '1';
                conversationItem.appendChild(badge);
            }
        }
        
        // Move conversation to appropriate position (respecting pinned)
        const conversationsList = document.getElementById('conversationsList');
        if (conversationsList && conversationItem.parentNode === conversationsList) {
            const isPinned = conversationItem.classList.contains('pinned');
            
            if (isPinned) {
                // If pinned, move to top of pinned items
                const firstPinned = conversationsList.querySelector('.conversation-item.pinned');
                if (firstPinned && firstPinned !== conversationItem) {
                    conversationsList.insertBefore(conversationItem, firstPinned);
                }
            } else {
                // If not pinned, move to top of unpinned items (after all pinned)
                const firstUnpinned = conversationsList.querySelector('.conversation-item:not(.pinned)');
                if (firstUnpinned && firstUnpinned !== conversationItem) {
                    conversationsList.insertBefore(conversationItem, firstUnpinned);
                } else if (!firstUnpinned) {
                    // All items are pinned, append at end
                    conversationsList.appendChild(conversationItem);
                }
            }
        }
        
        // Add highlight effect if not viewing this thread
        if (!isViewingThisThread) {
            conversationItem.classList.add('conversation-highlight');
            setTimeout(() => {
                conversationItem.classList.remove('conversation-highlight');
            }, 2000);
        }
    } else {
        // Conversation not in list, reload the page to get new conversation
        // Or we could dynamically create the conversation item
        location.reload();
    }
}

// Show conversation list (mobile)
function showConversationList() {
    const sidebar = document.querySelector('.conversations-sidebar');
    const chatArea = document.getElementById('chatArea');
    
    if (window.innerWidth <= 768) {
        // Show sidebar
        if (sidebar) {
            sidebar.classList.add('show');
        }
        
        // Reset chat area to empty state
        chatArea.innerHTML = `
            <div class="empty-state" id="emptyState">
                <i class="fas fa-comments empty-icon"></i>
                <h3 class="empty-title">${t.selectConversation}</h3>
                <p class="empty-text">${t.chooseConversation}</p>
            </div>
        `;
        
        // Clear current thread
        currentThreadId = null;
        window.currentThreadId = null;
        
        // Close WebSocket connection
        if (chatSocket) {
            chatSocket.close();
            chatSocket = null;
        }
    }
}

// Expose the function globally
window.updateConversationFromNotification = updateConversationFromNotification;
window.showConversationList = showConversationList;

// Remove orphaned date dividers (dividers with no messages after them)
function removeOrphanedDateDividers() {
    const messagesArea = document.querySelector('.messages-area');
    if (!messagesArea) return;
    
    const children = Array.from(messagesArea.children);
    
    for (let i = 0; i < children.length; i++) {
        const child = children[i];
        if (child.classList.contains('date-divider')) {
            // Check if there are any messages after this divider before the next divider
            let hasMessages = false;
            for (let j = i + 1; j < children.length; j++) {
                const nextChild = children[j];
                if (nextChild.classList.contains('date-divider')) {
                    break; // Found next divider, stop checking
                }
                if (nextChild.classList.contains('message')) {
                    hasMessages = true;
                    break;
                }
            }
            
            // If no messages found after this divider, remove it
            if (!hasMessages) {
                child.remove();
            }
        }
    }
}

// Update sidebar after deleting a message
function updateSidebarAfterDelete() {
    if (!currentThreadId) return;
    
    const conversationItem = document.querySelector(`[data-thread-id="${currentThreadId}"]`);
    if (!conversationItem) return;
    
    const messageElement = conversationItem.querySelector('.conversation-message');
    if (!messageElement) return;
    
    // Get the last visible message in the chat
    const messagesArea = document.querySelector('.messages-area');
    if (!messagesArea) return;
    
    const messages = messagesArea.querySelectorAll('.message');
    if (messages.length === 0) {
        messageElement.textContent = t.noMessages;
        return;
    }
    
    // Get the last message
    const lastMessage = messages[messages.length - 1];
    const lastMessageText = lastMessage.querySelector('.message-text');
    if (lastMessageText) {
        const isSent = lastMessage.classList.contains('sent');
        const prefix = isSent ? t.you + ' ' : '';
        const content = lastMessageText.textContent.trim();
        const preview = prefix + content;
        messageElement.textContent = preview.substring(0, 50) + (preview.length > 50 ? '...' : '');
    }
}

// Context Menu functionality
const contextMenu = document.getElementById('contextMenu');
let deleteMessageModal = null;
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

// Show context menu on right-click
function showContextMenu(e, messageId, isSent, createdAt, canDeleteForBoth) {
    e.preventDefault();
    e.stopPropagation();
    
    selectedMessageId = messageId;
    selectedMessageIsSent = isSent;
    selectedMessageCreatedAt = createdAt || null;
    if (canDeleteForBoth !== undefined) {
        selectedMessageCanDeleteForBoth = canDeleteForBoth;
    } else {
        selectedMessageCanDeleteForBoth = canDeleteForEveryone(selectedMessageCreatedAt);
    }
    
    // Get the message element for better positioning
    const messageEl = e.target.closest('.message');
    let posX = e.clientX;
    let posY = e.clientY;
    
    // If we found the message element, position near the message bubble
    if (messageEl) {
        const bubble = messageEl.querySelector('.message-bubble');
        if (bubble) {
            const bubbleRect = bubble.getBoundingClientRect();
            // Position to the left of sent messages, right of received messages
            if (isSent) {
                posX = bubbleRect.left - 10;
            } else {
                posX = bubbleRect.right + 10;
            }
            posY = bubbleRect.top + (bubbleRect.height / 2);
        }
    }
    
    // Position context menu
    contextMenu.style.left = posX + 'px';
    contextMenu.style.top = posY + 'px';
    contextMenu.classList.add('show');
    
    // Adjust position if menu goes off screen
    setTimeout(() => {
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

// Hide context menus on click elsewhere
document.addEventListener('click', function(e) {
    if (contextMenu && !contextMenu.contains(e.target)) {
        contextMenu.classList.remove('show');
    }
    if (conversationContextMenu && !conversationContextMenu.contains(e.target)) {
        conversationContextMenu.classList.remove('show');
    }
});

// Hide context menus on scroll
document.addEventListener('scroll', function() {
    if (contextMenu) {
        contextMenu.classList.remove('show');
    }
    if (conversationContextMenu) {
        conversationContextMenu.classList.remove('show');
    }
}, true);

// Show delete modal
function showDeleteModal() {
    contextMenu.classList.remove('show');
    
    // Show appropriate option based on whether user sent the message and time limit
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
    
    deleteMessageModal.show();
}

// Confirm and delete message
function confirmDeleteMessage() {
    if (!selectedMessageId) return;
    
    const deleteForBothCheckbox = document.getElementById('deleteForBoth');
    const withinTimeLimit = canDeleteForEveryone(selectedMessageCreatedAt);
    const deleteForBoth = selectedMessageIsSent && withinTimeLimit && deleteForBothCheckbox && deleteForBothCheckbox.checked;
    
    fetch(`/messages/delete-message/${selectedMessageId}/`, {
        method: 'POST',
        headers: {
            'X-CSRFToken': getCookie('csrftoken'),
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            delete_for_both: deleteForBoth
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            // Remove message from DOM
            const messageEl = document.querySelector(`.message[data-message-id="${selectedMessageId}"]`);
            if (messageEl) {
                messageEl.remove();
            }
            
            // Remove orphaned date dividers
            removeOrphanedDateDividers();
            
            // Update sidebar with the last visible message
            updateSidebarAfterDelete();
            
            // If deleted for both, broadcast via WebSocket
            if (data.deleted_for_both && chatSocket && chatSocket.readyState === WebSocket.OPEN) {
                chatSocket.send(JSON.stringify({
                    'type': 'message_deleted',
                    'message_id': selectedMessageId
                }));
            }
            
            deleteMessageModal.hide();
            selectedMessageId = null;
        } else {
            alert(t.errorDeleteMessage);
        }
    })
    .catch(error => {
        console.error('Error:', error);
        alert(t.errorDeleteMessage);
    });
}
})();