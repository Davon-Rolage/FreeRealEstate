(function() {
    'use strict';

    const pageData = document.getElementById('page-data');
    const dataset = pageData ? pageData.dataset : {};
    const profileUrl = dataset.profileUrl || '/';
    const inboxUrl = dataset.inboxUrl || '/';
    const i18nEl = document.getElementById('page-i18n');
    const i18n = i18nEl ? JSON.parse(i18nEl.textContent) : {};

    let selectedUserId = null;
    let searchTimeout = null;

    // DOM Content Loaded initialization
    document.addEventListener('DOMContentLoaded', function() {
        const contentEl = document.getElementById('content');
        const recipientSearchEl = document.getElementById('recipientSearch');
        const searchBtnEl = document.getElementById('searchBtn');
        const composeFormEl = document.getElementById('composeForm');

        if (contentEl) {
            contentEl.addEventListener('input', function() {
                document.getElementById('contentCount').textContent = this.value.length;
                validateForm();
            });
        }

        if (recipientSearchEl) {
            recipientSearchEl.addEventListener('keydown', function(event) {
                if (event.key === 'Enter') {
                    event.preventDefault();
                    performSearch();
                }
            });
        }

        if (searchBtnEl) {
            searchBtnEl.addEventListener('click', function() {
                performSearch();
            });
        }

        if (composeFormEl) {
            composeFormEl.addEventListener('submit', function(e) {
                if (!selectedUserId) {
                    e.preventDefault();
                    alert(i18n.selectRecipient || 'Please select a recipient');
                    return;
                }
            });
        }

        // Pre-fill recipient if provided in URL or from template context
        const urlParams = new URLSearchParams(window.location.search);
        const recipientId = urlParams.get('recipient');

        if (recipientId) {
            const recipientIdField = document.getElementById('recipientId');
            if (recipientIdField) {
                recipientIdField.value = recipientId;
            }
            selectedUserId = recipientId;
            validateForm();

            const recipientSearch = document.getElementById('recipientSearch');
            if (recipientSearch && !recipientSearch.value) {
                recipientSearch.readOnly = true;
            }
        }

        // Pre-fill message content if coming from property page
        const propertyMessage = sessionStorage.getItem('propertyMessage');
        if (propertyMessage) {
            const messageField = document.getElementById('content');
            if (messageField) {
                messageField.value = propertyMessage;
                messageField.focus();
                messageField.setSelectionRange(messageField.value.length, messageField.value.length);
            }
            sessionStorage.removeItem('propertyMessage');
            sessionStorage.removeItem('propertyTitle');
        }

        // Hide suggestions when clicking outside
        document.addEventListener('click', function(event) {
            const searchContainer = document.querySelector('.user-search');
            if (searchContainer && !searchContainer.contains(event.target)) {
                hideSuggestions();
            }
        });
    });

    // Perform search function
    function performSearch() {
        const query = document.getElementById('recipientSearch').value.trim();

        if (query.length < 2) {
            hideSuggestions();
            return;
        }

        searchUsers(query);
    }

    // Search users via AJAX
    function searchUsers(query) {
        fetch(`/messages/search-users/?q=${encodeURIComponent(query)}`, {
            headers: {
                'X-Requested-With': 'XMLHttpRequest'
            }
        })
        .then(response => response.json())
        .then(data => {
            showSuggestions(data.users);
        })
        .catch(error => {
            console.error('Error searching users:', error);
        });
    }

    // Show user suggestions
    function showSuggestions(users) {
        const suggestionsDiv = document.getElementById('userSuggestions');

        if (users.length === 0) {
            suggestionsDiv.innerHTML = `
                <div class="user-suggestion">
                    <div class="user-info">
                        <p class="user-name text-muted">${i18n.noUsersFound || 'No users found'}</p>
                    </div>
                </div>
            `;
        } else {
            suggestionsDiv.innerHTML = users.map(user => `
                <div class="user-suggestion" data-action="select-user" data-user-id="${user.id}" data-username="${user.username}" data-email="${user.email || ''}" data-full-name="${user.full_name}" data-is-self="${user.is_self || false}">
                    ${user.is_self ?
                        `<div class="user-avatar saved-messages-avatar" style="background: linear-gradient(135deg, #10b981 0%, #059669 100%);">
                            <i class="fas fa-bookmark"></i>
                        </div>` :
                        (user.avatar_url ?
                            `<img src="${user.avatar_url}" alt="${user.username}" class="user-avatar">` :
                            `<div class="user-avatar" style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);">
                                ${user.username[0].toUpperCase()}
                            </div>`
                        )
                    }
                    <div class="user-info">
                        <p class="user-name">${user.full_name}</p>
                        <p class="user-email">${user.is_self ? (i18n.saveMessages || 'Save messages to yourself') : '@' + user.username + (user.is_agent ? '' : ' \u2022 ' + (user.email || ''))}</p>
                    </div>
                </div>
            `).join('');
        }

        suggestionsDiv.style.display = 'block';
    }

    // Hide suggestions
    function hideSuggestions() {
        const suggestionsDiv = document.getElementById('userSuggestions');
        if (suggestionsDiv) {
            suggestionsDiv.style.display = 'none';
        }
    }

    // Select a user
    function selectUser(userId, username, email, fullName, isSelf) {
        selectedUserId = userId;

        // Update hidden field
        document.getElementById('recipientId').value = userId;

        // Update search input
        document.getElementById('recipientSearch').value = fullName;

        // Show selected user display
        const selectedDiv = document.getElementById('selectedUser');
        const avatarDiv = document.getElementById('selectedAvatar');
        const userLink = document.getElementById('selectedUserLink');

        if (isSelf) {
            // Saved Messages style
            avatarDiv.innerHTML = '<i class="fas fa-bookmark"></i>';
            avatarDiv.style.background = 'linear-gradient(135deg, #10b981 0%, #059669 100%)';
            document.getElementById('selectedName').textContent = i18n.savedMessages || 'Saved Messages';
            document.getElementById('selectedEmail').textContent = i18n.saveMessages || 'Save messages to yourself';

            // Set link to own profile
            userLink.href = profileUrl;

            // Enable form for Saved Messages
            enableComposeForm();
        } else {
            avatarDiv.innerHTML = '';
            avatarDiv.textContent = username[0].toUpperCase();
            avatarDiv.style.background = 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)';
            document.getElementById('selectedName').textContent = fullName;
            document.getElementById('selectedEmail').textContent = email ? `@${username}` : username;

            // Set link to user profile
            userLink.href = `/accounts/profile/${username}/`;

            // Check block status for other users
            checkBlockStatus(userId);
        }

        selectedDiv.classList.remove('d-none');
        hideSuggestions();

        validateForm();
    }

    // Check block status for selected user
    function checkBlockStatus(userId) {
        fetch(`/accounts/check-block-status/${userId}/`)
        .then(response => response.json())
        .then(data => {
            if (data.is_blocked || data.is_blocked_by) {
                disableComposeForm(data.is_blocked, data.is_blocked_by);
            } else {
                enableComposeForm();
            }
        })
        .catch(error => {
            console.error('Error checking block status:', error);
            enableComposeForm();
        });
    }

    // Disable compose form when blocked
    function disableComposeForm(isBlocked, isBlockedBy) {
        const textarea = document.getElementById('content');
        const sendBtn = document.getElementById('sendBtn');
        const selectedUser = document.getElementById('selectedUser');

        // Disable inputs
        textarea.disabled = true;
        sendBtn.disabled = true;

        // Only disable the selected user box if this user is blocked by someone else
        if (isBlockedBy) {
            selectedUser.style.opacity = '0.6';
            selectedUser.style.pointerEvents = 'none';
        } else {
            selectedUser.style.opacity = '1';
            selectedUser.style.pointerEvents = 'auto';
        }

        // Show alert message if not already shown
        let alertDiv = selectedUser.querySelector('.alert');
        if (!alertDiv) {
            alertDiv = document.createElement('div');
            alertDiv.className = 'alert mt-2';
            selectedUser.appendChild(alertDiv);
        }

        if (isBlocked) {
            alertDiv.className = 'alert alert-warning mt-2';
            alertDiv.innerHTML = `<i class="bi bi-info-circle"></i> ${i18n.blockedUser || 'You blocked this user and cannot send messages to them.'}`;
        } else if (isBlockedBy) {
            alertDiv.className = 'alert alert-danger mt-2';
            alertDiv.innerHTML = `<i class="bi bi-exclamation-triangle"></i> ${i18n.blockedBy || 'Cannot send messages to this user.'}`;
        }
    }

    // Enable compose form
    function enableComposeForm() {
        const textarea = document.getElementById('content');
        const sendBtn = document.getElementById('sendBtn');
        const selectedUser = document.getElementById('selectedUser');

        // Enable inputs
        textarea.disabled = false;

        // Remove muted styling
        selectedUser.style.opacity = '1';
        selectedUser.style.pointerEvents = 'auto';

        // Remove alert message
        const alertDiv = selectedUser.querySelector('.alert');
        if (alertDiv) {
            alertDiv.remove();
        }
    }

    // Clear recipient
    function clearRecipient() {
        selectedUserId = null;
        document.getElementById('recipientId').value = '';
        document.getElementById('recipientSearch').value = '';
        document.getElementById('selectedUser').classList.add('d-none');
        hideSuggestions();
        validateForm();
    }

    // Validate form
    function validateForm() {
        const hasRecipient = selectedUserId !== null;
        const hasContent = document.getElementById('content').value.trim().length > 0;

        document.getElementById('sendBtn').disabled = !(hasRecipient && hasContent);
    }

    // Handle cancel
    function handleCancel(event) {
        event.preventDefault();
        if (document.referrer) {
            window.location = document.referrer;
        } else {
            window.location = inboxUrl;
        }
    }

    // Event delegation for data-action attributes
    document.addEventListener('click', function(e) {
        const actionEl = e.target.closest('[data-action]');
        if (!actionEl) return;

        const action = actionEl.dataset.action;
        switch (action) {
            case 'clear-recipient':
                clearRecipient();
                break;
            case 'cancel':
                handleCancel(e);
                break;
            case 'select-user':
                selectUser(
                    actionEl.dataset.userId,
                    actionEl.dataset.username,
                    actionEl.dataset.email,
                    actionEl.dataset.fullName,
                    actionEl.dataset.isSelf === 'true'
                );
                break;
        }
    });
})();
