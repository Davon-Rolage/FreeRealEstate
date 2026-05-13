(function() {
    'use strict';

    let isEditMode = false;
    let originalValues = {};

    const transEl = document.getElementById('profile-trans');
    const dataEl = document.getElementById('profile-data');

    function t(key) {
        return transEl ? (transEl.dataset[key] || '') : '';
    }

    function getCsrfToken() {
        if (dataEl && dataEl.dataset.csrfToken) {
            return dataEl.dataset.csrfToken;
        }
        const input = document.querySelector('[name=csrfmiddlewaretoken]');
        return input ? input.value : getCookie('csrftoken');
    }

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

    function showErrorModal(message) {
        const errorMessage = document.getElementById('errorMessage');
        if (errorMessage) {
            errorMessage.textContent = message;
        }
        const errorModal = document.getElementById('errorModal');
        if (errorModal) {
            const bsModal = new bootstrap.Modal(errorModal);
            bsModal.show();
        }
    }

    function checkPasswordStrength(password) {
        let strength = 0;
        if (password.length >= 8) strength++;
        if (password.match(/[a-z]/)) strength++;
        if (password.match(/[A-Z]/)) strength++;
        if (password.match(/[0-9]/)) strength++;
        if (password.match(/[^a-zA-Z0-9]/)) strength++;
        return strength;
    }

    function updatePasswordStrength(strength) {
        const strengthText = ['', 'Weak', 'Fair', 'Good', 'Strong', 'Very Strong'];
        const strengthColor = ['', 'danger', 'warning', 'info', 'success', 'success'];
        const container = document.getElementById('changePasswordStrengthContainer');

        if (container) {
            if (strength > 0) {
                container.innerHTML = '<div class="form-text text-' + strengthColor[strength] + '">' + t('passwordStrength') + ': ' + strengthText[strength] + '</div>';
            } else {
                container.innerHTML = '';
            }
        }
    }

    function toggleEditMode() {
        isEditMode = !isEditMode;
        const form = document.getElementById('profileForm');
        const fields = document.querySelectorAll('.profile-field');
        const editBtn = document.getElementById('editProfileBtn');
        const saveBtn = document.getElementById('saveProfileBtn');
        const cancelBtn = document.getElementById('cancelEditBtn');
        const avatarEditBtn = document.getElementById('avatarEditBtn');

        if (isEditMode) {
            // Enter edit mode
            if (form) form.classList.add('edit-mode');
            fields.forEach(function(field) {
                field.classList.remove('read-only');
                if (field.id !== 'email') {
                    field.removeAttribute('readonly');
                    field.removeAttribute('disabled');
                }
            });

            if (editBtn) editBtn.classList.add('d-none');
            if (saveBtn) saveBtn.classList.remove('d-none');
            if (cancelBtn) cancelBtn.classList.remove('d-none');

            // Show avatar edit button and remove button
            if (avatarEditBtn) {
                avatarEditBtn.classList.remove('d-none');
            }
            const avatarRemoveBtn = document.getElementById('avatarRemoveBtn');
            if (avatarRemoveBtn) {
                avatarRemoveBtn.classList.remove('d-none');
            }

            // Enable notification toggles
            const notificationToggles = document.querySelectorAll('.notification-toggle, #propertyInquiryEmails');
            notificationToggles.forEach(function(toggle) { toggle.disabled = false; });

            // Enable security and account action buttons
            const securityActionBtns = document.querySelectorAll('.security-action-btn');
            securityActionBtns.forEach(function(btn) { btn.disabled = false; });

            const accountActionBtns = document.querySelectorAll('.account-action-btn');
            accountActionBtns.forEach(function(btn) { btn.disabled = false; });
        } else {
            // Exit edit mode without saving
            if (form) form.classList.remove('edit-mode');
            fields.forEach(function(field) {
                field.classList.add('read-only');
                field.setAttribute('readonly', true);
                if (field.tagName === 'SELECT') {
                    field.setAttribute('disabled', true);
                }
            });

            // Restore original values
            fields.forEach(function(field) {
                if (field.name in originalValues) {
                    field.value = originalValues[field.name];
                }
            });

            if (editBtn) editBtn.classList.remove('d-none');
            if (saveBtn) saveBtn.classList.add('d-none');
            if (cancelBtn) cancelBtn.classList.add('d-none');
            if (avatarEditBtn) {
                avatarEditBtn.classList.add('d-none');
            }
            const avatarRemoveBtn = document.getElementById('avatarRemoveBtn');
            if (avatarRemoveBtn) {
                avatarRemoveBtn.classList.add('d-none');
            }

            // Disable notification toggles
            const notificationToggles = document.querySelectorAll('.notification-toggle, #propertyInquiryEmails');
            notificationToggles.forEach(function(toggle) { toggle.disabled = true; });

            // Disable security and account action buttons
            const securityActionBtns = document.querySelectorAll('.security-action-btn');
            securityActionBtns.forEach(function(btn) { btn.disabled = true; });

            const accountActionBtns = document.querySelectorAll('.account-action-btn');
            accountActionBtns.forEach(function(btn) { btn.disabled = true; });
        }
    }

    function saveProfile() {
        const form = document.getElementById('profileForm');
        if (!form) return;
        const formData = new FormData(form);

        // Add profile picture if changed
        const avatarInput = document.getElementById('avatarInput');
        if (avatarInput && avatarInput.files.length > 0) {
            formData.append('profile_picture', avatarInput.files[0]);
        }

        const profileEditUrl = dataEl ? dataEl.dataset.profileEditUrl : '';
        fetch(profileEditUrl, {
            method: 'POST',
            body: formData,
            headers: {
                'X-Requested-With': 'XMLHttpRequest',
                'X-CSRFToken': getCsrfToken()
            }
        })
        .then(function(response) {
            console.log('Response status:', response.status);
            console.log('Response headers:', response.headers);
            return response.text().then(function(text) {
                console.log('Raw response:', text);
                try {
                    return JSON.parse(text);
                } catch (e) {
                    console.error('JSON parse error:', e);
                    throw new Error('Invalid JSON response');
                }
            });
        })
        .then(function(data) {
            if (data.success) {
                // Update original values
                const fields = document.querySelectorAll('.profile-field');
                fields.forEach(function(field) {
                    originalValues[field.name] = field.value;
                });

                // Show success toast
                const successToastEl = document.getElementById('successToast');
                if (successToastEl) {
                    const successToast = new bootstrap.Toast(successToastEl);
                    successToast.show();
                }

                // Exit edit mode
                toggleEditMode();
            } else {
                showErrorModal(data.message || t('errorUpdatingProfile'));
            }
        })
        .catch(function(error) {
            console.error('Error:', error);
            showErrorModal(t('errorUpdatingProfile'));
        });
    }

    function cancelEdit() {
        toggleEditMode();
    }

    // Avatar Upload Function
    function uploadAvatar(file) {
        // Validate file size (6MB max)
        if (file.size > 6 * 1024 * 1024) {
            showErrorModal(t('photoSizeError'));
            return;
        }

        // Validate file type
        const allowedTypes = ['image/jpeg', 'image/png', 'image/gif'];
        if (!allowedTypes.includes(file.type)) {
            showErrorModal(t('photoTypeError'));
            return;
        }

        const formData = new FormData();
        formData.append('profile_picture', file);
        formData.append('csrfmiddlewaretoken', getCsrfToken());

        // Show loading state
        const avatarContainer = document.querySelector('.avatar-container');
        if (!avatarContainer) return;
        const originalContent = avatarContainer.innerHTML;
        avatarContainer.innerHTML = '<div class="avatar-placeholder"><i class="bi bi-hourglass-split"></i></div>';

        const changePhotoUrl = dataEl ? dataEl.dataset.changePhotoUrl : '';
        fetch(changePhotoUrl, {
            method: 'POST',
            body: formData,
            headers: {
                'X-Requested-With': 'XMLHttpRequest'
            }
        })
        .then(function(response) {
            return response.json().then(function(data) {
                return {ok: response.ok, data: data};
            });
        })
        .then(function(result) {
            if (result.ok && result.data.success) {
                window.location.reload();
            } else {
                avatarContainer.innerHTML = originalContent;
                showErrorModal(result.data.error || t('uploadError'));
            }
        })
        .catch(function(error) {
            console.error('Error:', error);
            avatarContainer.innerHTML = originalContent;
            showErrorModal(t('uploadError'));
        });
    }

    // Avatar Remove Function
    function removeAvatar() {
        // Show the confirmation modal instead of browser confirm
        const modalEl = document.getElementById('confirmRemoveAvatarModal');
        if (!modalEl) return;
        const modal = new bootstrap.Modal(modalEl);
        modal.show();

        // Handle the confirm button click
        const confirmBtn = document.getElementById('confirmRemoveAvatarBtn');
        if (confirmBtn) {
            confirmBtn.onclick = function() {
                modal.hide();

                const formData = new FormData();
                formData.append('csrfmiddlewaretoken', getCsrfToken());

                // Show loading state
                const avatarContainer = document.querySelector('.avatar-container');
                if (!avatarContainer) return;
                const originalContent = avatarContainer.innerHTML;
                avatarContainer.innerHTML = '<div class="avatar-placeholder"><i class="bi bi-hourglass-split"></i></div>';

                const removePhotoUrl = dataEl ? dataEl.dataset.removePhotoUrl : '';
                fetch(removePhotoUrl, {
                    method: 'POST',
                    body: formData,
                    headers: {
                        'X-Requested-With': 'XMLHttpRequest'
                    }
                })
                .then(function(response) {
                    return response.json().then(function(data) {
                        return {ok: response.ok, data: data};
                    });
                })
                .then(function(result) {
                    if (result.ok && result.data.success) {
                        window.location.reload();
                    } else {
                        avatarContainer.innerHTML = originalContent;
                        showErrorModal(result.data.error || t('removeError'));
                    }
                })
                .catch(function(error) {
                    console.error('Error:', error);
                    avatarContainer.innerHTML = originalContent;
                    showErrorModal(t('removeError'));
                });
            };
        }
    }

    function togglePasswordVisibility(fieldId) {
        const field = document.getElementById(fieldId);
        const icon = document.getElementById(fieldId + '_icon');

        if (field && icon) {
            if (field.type === 'password') {
                field.type = 'text';
                icon.classList.remove('bi-eye');
                icon.classList.add('bi-eye-slash');
            } else {
                field.type = 'password';
                icon.classList.remove('bi-eye-slash');
                icon.classList.add('bi-eye');
            }
        }
    }

    function toggleBlockUser(shouldBlock) {
        const modal = document.getElementById('blockUserModal');
        const modalLabel = document.getElementById('blockUserModalLabel');
        const modalMessage = document.getElementById('blockUserMessage');
        const confirmBtn = document.getElementById('confirmBlockUserBtn');

        if (shouldBlock) {
            if (modalLabel) modalLabel.textContent = t('blockUserTitle');
            if (modalMessage) modalMessage.textContent = t('blockUserMessage');
            if (confirmBtn) {
                confirmBtn.textContent = t('blockBtn');
                confirmBtn.className = 'btn btn-danger';
            }
        } else {
            if (modalLabel) modalLabel.textContent = t('unblockUserTitle');
            if (modalMessage) modalMessage.textContent = t('unblockUserMessage');
            if (confirmBtn) {
                confirmBtn.textContent = t('unblockBtn');
                confirmBtn.className = 'btn btn-warning';
            }
        }

        // Set up confirm button click handler
        if (confirmBtn) {
            confirmBtn.onclick = function() {
                const url = shouldBlock
                    ? (dataEl ? dataEl.dataset.blockUrl : '')
                    : (dataEl ? dataEl.dataset.unblockUrl : '');
                fetch(url, {
                    method: 'POST',
                    headers: {
                        'X-CSRFToken': getCsrfToken(),
                        'Content-Type': 'application/json'
                    }
                })
                .then(function(response) { return response.json(); })
                .then(function(data) {
                    if (data.success) {
                        location.reload();
                    } else {
                        alert(data.message || t('blockStatusError'));
                    }
                })
                .catch(function(error) {
                    console.error('Error:', error);
                    alert(t('blockStatusError'));
                });
            };
        }

        // Show modal
        if (modal) {
            const bsModal = new bootstrap.Modal(modal);
            bsModal.show();
        }
    }

    document.addEventListener('DOMContentLoaded', function() {
        // Store original values when page loads
        const fields = document.querySelectorAll('.profile-field');
        fields.forEach(function(field) {
            originalValues[field.name] = field.value;
        });

        // Data-action button handlers
        document.querySelectorAll('[data-action]').forEach(function(el) {
            el.addEventListener('click', function(e) {
                const action = this.dataset.action;
                if (action === 'toggle-edit-mode') {
                    toggleEditMode();
                } else if (action === 'save-profile') {
                    saveProfile();
                } else if (action === 'cancel-edit') {
                    cancelEdit();
                } else if (action === 'toggle-password-visibility') {
                    const fieldId = this.dataset.field;
                    if (fieldId) togglePasswordVisibility(fieldId);
                } else if (action === 'toggle-block-user') {
                    const shouldBlock = this.dataset.block === 'true';
                    toggleBlockUser(shouldBlock);
                }
            });
        });

        // Avatar input handler
        const avatarInput = document.getElementById('avatarInput');
        if (avatarInput) {
            avatarInput.addEventListener('change', function(e) {
                const file = e.target.files[0];
                if (file) {
                    uploadAvatar(file);
                }
                // Reset input so same file can be selected again
                e.target.value = '';
            });
        }

        // Avatar remove handler
        const avatarRemoveBtn = document.getElementById('avatarRemoveBtn');
        if (avatarRemoveBtn) {
            avatarRemoveBtn.addEventListener('click', removeAvatar);
        }

        // Password change form — submit via AJAX to avoid page redirect
        const changePasswordForm = document.getElementById('changePasswordForm');
        if (changePasswordForm) {
            changePasswordForm.addEventListener('submit', function(e) {
                e.preventDefault();

                const newPassword = document.getElementById('id_password1').value;
                const confirmPassword = document.getElementById('id_password2').value;
                const errorContainer = document.getElementById('changePasswordErrors');

                if (newPassword !== confirmPassword) {
                    if (errorContainer) {
                        errorContainer.textContent = t('passwordsNoMatch');
                        errorContainer.classList.remove('d-none');
                    }
                    return false;
                }

                if (newPassword.length < 8) {
                    if (errorContainer) {
                        errorContainer.textContent = t('passwordMinLength');
                        errorContainer.classList.remove('d-none');
                    }
                    return false;
                }

                if (errorContainer) {
                    errorContainer.classList.add('d-none');
                }

                const formData = new FormData(changePasswordForm);
                const submitBtn = changePasswordForm.querySelector('button[type="submit"]');
                if (submitBtn) {
                    submitBtn.disabled = true;
                    submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>' + submitBtn.dataset.loadingText || 'Changing...';
                }

                fetch(changePasswordForm.action, {
                    method: 'POST',
                    headers: {
                        'X-Requested-With': 'XMLHttpRequest',
                        'X-CSRFToken': getCsrfToken()
                    },
                    body: formData
                })
                .then(function(response) {
                    if (response.status === 200) {
                        // Success — close modal and reload page
                        const modalEl = document.getElementById('changePasswordModal');
                        if (modalEl) {
                            const modal = bootstrap.Modal.getInstance(modalEl);
                            if (modal) modal.hide();
                        }
                        changePasswordForm.reset();
                        window.location.reload();
                        return null;
                    }
                    return response.json();
                })
                .then(function(data) {
                    if (!data) return;

                    // Handle errors
                    let messages = [];
                    if (data.form && data.form.errors) {
                        data.form.errors.forEach(function(err) {
                            messages.push(err);
                        });
                    }
                    if (data.form && data.form.fields) {
                        Object.keys(data.form.fields).forEach(function(fieldName) {
                            const field = data.form.fields[fieldName];
                            if (field.errors && field.errors.length) {
                                field.errors.forEach(function(err) {
                                    messages.push(err);
                                });
                            }
                        });
                    }

                    if (errorContainer) {
                        errorContainer.innerHTML = messages.length
                            ? messages.map(function(m) { return '<div>' + m + '</div>'; }).join('')
                            : '<div>An error occurred. Please try again.</div>';
                        errorContainer.classList.remove('d-none');
                    }
                })
                .catch(function() {
                    if (errorContainer) {
                        errorContainer.textContent = 'An error occurred. Please try again.';
                        errorContainer.classList.remove('d-none');
                    }
                })
                .finally(function() {
                    if (submitBtn) {
                        submitBtn.disabled = false;
                        submitBtn.textContent = 'Change Password';
                    }
                });
            });
        }

        // Password strength checker
        const newPasswordInput = document.getElementById('id_password1');
        if (newPasswordInput) {
            newPasswordInput.addEventListener('input', function() {
                const password = this.value;
                const strength = checkPasswordStrength(password);
                updatePasswordStrength(strength);
            });
        }

        // Password match checker
        const confirmPasswordInput = document.getElementById('id_password2');
        if (confirmPasswordInput) {
            confirmPasswordInput.addEventListener('input', function() {
                const password = document.getElementById('id_password1').value;
                const confirmPassword = this.value;
                const container = document.getElementById('changePasswordMatchContainer');

                if (container && confirmPassword) {
                    if (password === confirmPassword) {
                        container.innerHTML = '<div class="form-text text-success"><i class="bi bi-check-circle"></i> ' + t('passwordsMatch') + '</div>';
                    } else {
                        container.innerHTML = '<div class="form-text text-danger"><i class="bi bi-x-circle"></i> ' + t('passwordsMismatch') + '</div>';
                    }
                } else if (container) {
                    container.innerHTML = '';
                }
            });
        }

        // Sync notification toggles with hidden form fields
        const messagePopupToggle = document.getElementById('messagePopupNotifications');
        const messagePopupHidden = document.getElementById('messagePopupNotificationsHidden');

        if (messagePopupToggle && messagePopupHidden) {
            messagePopupToggle.addEventListener('change', function() {
                messagePopupHidden.value = this.checked ? 'true' : 'false';
            });
        }

        const propertyInquiryToggle = document.getElementById('propertyInquiryEmails');
        const emailNotificationsHidden = document.getElementById('emailNotificationsHidden');

        if (propertyInquiryToggle && emailNotificationsHidden) {
            propertyInquiryToggle.addEventListener('change', function() {
                emailNotificationsHidden.value = this.checked ? 'true' : 'false';
            });
        }
    });
})();
