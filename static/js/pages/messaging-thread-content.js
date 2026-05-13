document.addEventListener('DOMContentLoaded', function() {
    const pageData = document.getElementById('page-data');
    if (pageData) {
        window.otherUserAvatar = pageData.dataset.otherUserAvatar || null;
        window.otherUserInitial = pageData.dataset.otherUserInitial || '';
    }
});

// Event delegation for data-action elements
document.addEventListener('click', function(e) {
    const el = e.target.closest('[data-action="show-conversation-list"]');
    if (el) {
        e.preventDefault();
        if (typeof showConversationList === 'function') {
            showConversationList();
        }
    }
});

document.addEventListener('contextmenu', function(e) {
    const el = e.target.closest('[data-action="show-context-menu"]');
    if (el) {
        e.preventDefault();
        e.stopPropagation();
        const messageId = el.dataset.messageId;
        const isSender = el.dataset.isSender === 'true';
        const createdAt = el.dataset.createdAt;
        if (typeof showContextMenu === 'function' && messageId) {
            showContextMenu(e, parseInt(messageId, 10), isSender, createdAt);
        }
    }
});
