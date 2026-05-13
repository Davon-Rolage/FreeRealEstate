// Main JavaScript file for Real Estate Platform

document.addEventListener('DOMContentLoaded', function() {
    // Initialize all components
    initializeNavbar();
    initializeImageUpload();
    initializeSearchFilters();
    initializeForms();
    initializeTooltips();
    initializeModals();
    initializeCarousels();
    initializeDataBgColors();
});

// Apply dynamic background colors from data attributes (CSP-compliant)
function initializeDataBgColors() {
    document.querySelectorAll('[data-bg-color]').forEach(function(el) {
        el.classList.add('bg-dynamic');
        el.style.setProperty('--bg-color', el.dataset.bgColor);
    });
}

// Navbar functionality
function initializeNavbar() {
    // Auto-hide navbar on scroll
    let lastScrollTop = 0;
    const navbar = document.querySelector('.navbar');
    const navbarCollapse = document.querySelector('.navbar-collapse');
    
    if (navbar) {
        window.addEventListener('scroll', function() {
            let scrollTop = window.pageYOffset || document.documentElement.scrollTop;
            
            // Check if mobile menu is open
            const isMenuOpen = navbarCollapse && navbarCollapse.classList.contains('show');
            
            // Only hide if scrolling down AND menu is NOT open
            if (scrollTop > lastScrollTop && scrollTop > 100 && !isMenuOpen) {
                navbar.classList.add('navbar-hidden');
                navbar.classList.remove('navbar-visible');
            } else {
                navbar.classList.remove('navbar-hidden');
                navbar.classList.add('navbar-visible');
            }
            
            lastScrollTop = scrollTop;
        });
    }
    
    // Mobile menu toggle logic
    // Note: The toggle button itself is handled by Bootstrap's data-bs-toggle attribute.
    // We only need to handle closing when clicking outside.
    
    if (navbarCollapse) {
        // Close mobile menu when clicking outside
        document.addEventListener('click', function(event) {
            // Check if the click is outside the navbar and the menu is open
            if (!navbar.contains(event.target) && navbarCollapse.classList.contains('show')) {
                // Create a new Bootstrap instance to toggle it properly if needed,
                // or just remove the class if that's how it's being handled.
                // Since we rely on Bootstrap 5, typically we should use the API, 
                // but removing the class 'show' often works for simple cases.
                // However, to be cleaner with Bootstrap 5, let's try to get the instance.
                const bsCollapse = bootstrap.Collapse.getInstance(navbarCollapse);
                if (bsCollapse) {
                    bsCollapse.hide();
                } else {
                   navbarCollapse.classList.remove('show');
                }
            }
        });
    }
}

// Image upload functionality
function initializeImageUpload() {
    const fileInputs = document.querySelectorAll('input[type="file"][multiple]');
    
    fileInputs.forEach(input => {
        const uploadArea = input.closest('.file-upload-wrapper') || input.parentElement;
        const previewContainer = uploadArea.querySelector('.image-preview') || createImagePreviewContainer(uploadArea);
        
        // Drag and drop
        uploadArea.addEventListener('dragover', function(e) {
            e.preventDefault();
            uploadArea.classList.add('dragover');
        });
        
        uploadArea.addEventListener('dragleave', function(e) {
            e.preventDefault();
            uploadArea.classList.remove('dragover');
        });
        
        uploadArea.addEventListener('drop', function(e) {
            e.preventDefault();
            uploadArea.classList.remove('dragover');
            
            const files = Array.from(e.dataTransfer.files);
            handleImageFiles(files, previewContainer, input);
        });
        
        // File input change
        input.addEventListener('change', function(e) {
            const files = Array.from(e.target.files);
            handleImageFiles(files, previewContainer, input);
        });
    });
}

function createImagePreviewContainer(container) {
    const previewContainer = document.createElement('div');
    previewContainer.className = 'image-preview grid grid-cols-4 gap-4 mt-4';
    container.appendChild(previewContainer);
    return previewContainer;
}

function handleImageFiles(files, previewContainer, input) {
    files.forEach(file => {
        if (file.type.startsWith('image/')) {
            const reader = new FileReader();
            
            reader.onload = function(e) {
                const previewItem = createImagePreviewItem(e.target.result, file.name);
                previewContainer.appendChild(previewItem);
            };
            
            reader.readAsDataURL(file);
        }
    });
}

function createImagePreviewItem(src, filename) {
    const item = document.createElement('div');
    item.className = 'relative group';
    
    item.innerHTML = `
        <img src="${src}" alt="${filename}" class="w-full h-32 object-cover rounded-lg">
        <button type="button" class="absolute top-2 right-2 bg-red-500 text-white rounded-full w-8 h-8 flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity">
            <i class="bi bi-x"></i>
        </button>
    `;
    
    item.querySelector('button').addEventListener('click', function() {
        item.remove();
    });
    
    return item;
}

// Search filters functionality
function initializeSearchFilters() {
    const filterForm = document.querySelector('#search-filters-form');
    const clearFiltersBtn = document.querySelector('#clear-filters');
    
    if (filterForm) {
        // Auto-submit on filter change
        const filterInputs = filterForm.querySelectorAll('input, select');
        filterInputs.forEach(input => {
            if (input.type !== 'text') {
                input.addEventListener('change', function() {
                    filterForm.submit();
                });
            }
        });
        
        // Price range slider
        const priceRange = document.querySelector('#price-range');
        const minPrice = document.querySelector('#min-price');
        const maxPrice = document.querySelector('#max-price');
        
        if (priceRange && minPrice && maxPrice) {
            priceRange.addEventListener('input', function() {
                maxPrice.value = this.value;
            });
        }
    }
    
    if (clearFiltersBtn) {
        clearFiltersBtn.addEventListener('click', function() {
            const form = this.closest('form');
            form.reset();
            form.submit();
        });
    }
}

// Form enhancements
function initializeForms() {
    // Multi-step forms
    const multiStepForms = document.querySelectorAll('.multi-step-form');
    
    multiStepForms.forEach(form => {
        const steps = form.querySelectorAll('.form-step');
        const nextBtns = form.querySelectorAll('.btn-next');
        const prevBtns = form.querySelectorAll('.btn-prev');
        const stepIndicators = form.querySelectorAll('.step-indicator .step');
        
        let currentStep = 0;
        
        function showStep(stepIndex) {
            steps.forEach((step, index) => {
                step.classList.toggle('active', index === stepIndex);
            });
            
            stepIndicators.forEach((indicator, index) => {
                indicator.classList.toggle('active', index === stepIndex);
                indicator.classList.toggle('completed', index < stepIndex);
            });
        }
        
        nextBtns.forEach(btn => {
            btn.addEventListener('click', function() {
                if (validateCurrentStep()) {
                    currentStep++;
                    showStep(currentStep);
                }
            });
        });
        
        prevBtns.forEach(btn => {
            btn.addEventListener('click', function() {
                currentStep--;
                showStep(currentStep);
            });
        });
        
        function validateCurrentStep() {
            const currentStepElement = steps[currentStep];
            const requiredFields = currentStepElement.querySelectorAll('[required]');
            let isValid = true;
            
            requiredFields.forEach(field => {
                if (!field.value.trim()) {
                    field.classList.add('is-invalid');
                    isValid = false;
                } else {
                    field.classList.remove('is-invalid');
                }
            });
            
            return isValid;
        }
    });
    
    // Form validation
    const forms = document.querySelectorAll('form');
    forms.forEach(form => {
        form.addEventListener('submit', function(e) {
            const requiredFields = form.querySelectorAll('[required]');
            let isValid = true;
            
            requiredFields.forEach(field => {
                if (!field.value.trim()) {
                    field.classList.add('is-invalid');
                    isValid = false;
                } else {
                    field.classList.remove('is-invalid');
                }
            });
            
            if (!isValid) {
                e.preventDefault();
                showNotification('Please fill in all required fields', 'error');
            }
        });
    });
}

// Initialize carousels
function initializeCarousels() {
    const carousels = document.querySelectorAll('.carousel');
    carousels.forEach(function(carousel) {
        new bootstrap.Carousel(carousel, {
            interval: 5000,
            ride: 'carousel'
        });
    });
    
    if (carousels.length > 0) {
        console.log('Initialized ' + carousels.length + ' carousels');
    }
}

// Initialize tooltips
function initializeTooltips() {
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
}

// Initialize modals
function initializeModals() {
    // Auto-focus first input in modal
    const modals = document.querySelectorAll('.modal');
    modals.forEach(modal => {
        modal.addEventListener('shown.bs.modal', function() {
            const firstInput = modal.querySelector('input, textarea, select');
            if (firstInput) {
                firstInput.focus();
            }
        });
    });
}

// Notification system
function showNotification(message, type = 'info') {
    const notification = document.createElement('div');
    notification.className = `alert alert-${type} alert-dismissible fade show position-fixed top-0 end-0 m-3 z-index-9999`;
    notification.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    document.body.appendChild(notification);
    
    // Auto-remove after 5 seconds
    setTimeout(() => {
        notification.remove();
    }, 5000);
}

// Utility functions
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

function formatCurrency(amount) {
    return new Intl.NumberFormat('en-US', {
        style: 'currency',
        currency: 'USD'
    }).format(amount);
}

function formatDate(date) {
    return new Intl.DateTimeFormat('en-US', {
        year: 'numeric',
        month: 'long',
        day: 'numeric'
    }).format(new Date(date));
}

// AJAX helpers
function makeAjaxRequest(url, options = {}) {
    const defaultOptions = {
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCookie('csrftoken')
        }
    };
    
    const finalOptions = { ...defaultOptions, ...options };
    
    return fetch(url, finalOptions)
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        });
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

// Export functions for use in other files
window.RealEstate = {
    showNotification,
    makeAjaxRequest,
    formatCurrency,
    formatDate,
    debounce
};
