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
    const container = document.getElementById('passwordStrengthContainer');

    if (strength > 0) {
        container.innerHTML = '<div class="form-text text-' + strengthColor[strength] + '">Password strength: ' + strengthText[strength] + '</div>';
    } else {
        container.innerHTML = '';
    }
}

document.addEventListener('DOMContentLoaded', function() {
    const password1 = document.getElementById('id_new_password1');
    const password2 = document.getElementById('id_new_password2');

    if (password1) {
        password1.addEventListener('input', function() {
            const strength = checkPasswordStrength(this.value);
            updatePasswordStrength(strength);
        });
    }

    if (password2) {
        password2.addEventListener('input', function() {
            const password = password1 ? password1.value : '';
            const confirmPassword = this.value;
            const container = document.getElementById('passwordMatchContainer');

            if (confirmPassword) {
                if (password === confirmPassword) {
                    container.innerHTML = '<div class="form-text text-success"><i class="bi bi-check-circle"></i> Passwords match</div>';
                } else {
                    container.innerHTML = '<div class="form-text text-danger"><i class="bi bi-x-circle"></i> Passwords do not match</div>';
                }
            } else {
                container.innerHTML = '';
            }
        });
    }

    // Toggle password visibility via event delegation
    document.addEventListener('click', function(e) {
        const actionEl = e.target.closest('[data-action]');
        if (!actionEl) return;
        const action = actionEl.dataset.action;
        if (action === 'toggle-password') {
            const fieldId = actionEl.dataset.field;
            const field = document.getElementById(fieldId);
            const icon = document.getElementById(fieldId + '_icon');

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
    });
});
