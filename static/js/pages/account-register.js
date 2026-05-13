(function() {
    'use strict';

    function togglePassword(fieldId) {
        const field = document.getElementById(fieldId);
        const icon = document.getElementById(fieldId + 'Icon');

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

        if (container) {
            if (strength > 0) {
                container.innerHTML = '<div class="form-text text-' + strengthColor[strength] + '">Password strength: ' + strengthText[strength] + '</div>';
            } else {
                container.innerHTML = '';
            }
        }
    }

    document.addEventListener('DOMContentLoaded', function() {
        // Toggle password visibility buttons
        document.querySelectorAll('[data-action="toggle-password"]').forEach(function(btn) {
            btn.addEventListener('click', function() {
                const fieldId = this.getAttribute('data-field');
                if (fieldId) {
                    togglePassword(fieldId);
                }
            });
        });

        // Password strength checker
        const password1 = document.getElementById('id_password1');
        if (password1) {
            password1.addEventListener('input', function() {
                const strength = checkPasswordStrength(this.value);
                updatePasswordStrength(strength);
            });
        }

        // Real-time password confirmation
        const password2 = document.getElementById('id_password2');
        if (password2) {
            password2.addEventListener('input', function() {
                const password = document.getElementById('id_password1').value;
                const confirmPassword = this.value;
                const container = document.getElementById('passwordMatchContainer');

                if (container) {
                    if (confirmPassword) {
                        if (password === confirmPassword) {
                            container.innerHTML = '<div class="form-text text-success"><i class="bi bi-check-circle"></i> Passwords match</div>';
                        } else {
                            container.innerHTML = '<div class="form-text text-danger"><i class="bi bi-x-circle"></i> Passwords do not match</div>';
                        }
                    } else {
                        container.innerHTML = '';
                    }
                }
            });
        }

        // Email validation
        const email = document.getElementById('id_email');
        if (email) {
            email.addEventListener('blur', function() {
                const emailVal = this.value;
                const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
                const container = document.getElementById('emailValidationContainer');

                if (container) {
                    if (emailVal && !emailRegex.test(emailVal)) {
                        container.innerHTML = '<div class="form-text text-danger"><i class="bi bi-x-circle"></i> Please enter a valid email address</div>';
                    } else {
                        container.innerHTML = '';
                    }
                }
            });
        }

        // Form validation
        const registrationForm = document.getElementById('registrationForm');
        if (registrationForm) {
            registrationForm.addEventListener('submit', function(e) {
                const password = document.getElementById('id_password1').value;
                const confirmPassword = document.getElementById('id_password2').value;
                const termsCheckbox = document.getElementById('terms_accepted');
                const termsAccepted = termsCheckbox ? termsCheckbox.checked : true;

                if (password !== confirmPassword) {
                    e.preventDefault();
                    alert('Passwords do not match. Please check and try again.');
                    return;
                }

                if (!termsAccepted) {
                    e.preventDefault();
                    alert('Please accept the terms and conditions to continue.');
                    return;
                }

                if (password.length < 8) {
                    e.preventDefault();
                    alert('Password must be at least 8 characters long.');
                    return;
                }

                // Show loading state
                const submitBtn = this.querySelector('button[type="submit"]');
                if (submitBtn) {
                    submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Creating Account...';
                    submitBtn.disabled = true;
                }
            });
        }

        // Account type selection
        document.querySelectorAll('input[name="account_type"]').forEach(function(radio) {
            radio.addEventListener('change', function() {
                const labels = document.querySelectorAll('.form-check-card label');
                labels.forEach(function(label) {
                    label.classList.remove('border-primary', 'bg-light');
                });

                this.nextElementSibling.classList.add('border-primary', 'bg-light');
            });
        });

        // Set initial selected state
        const checkedRadio = document.querySelector('input[name="account_type"]:checked');
        if (checkedRadio && checkedRadio.nextElementSibling) {
            checkedRadio.nextElementSibling.classList.add('border-primary', 'bg-light');
        }

        // Focus first name field
        const firstName = document.getElementById('first_name');
        if (firstName) {
            firstName.focus();
        }
    });
})();
