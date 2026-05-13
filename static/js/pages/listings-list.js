/**
 * Listings List Page JavaScript
 * Extracted from templates/apps/listings/list.html for CSP compliance
 */

(function() {
    'use strict';

    // Read translated strings from page-data element
    const pageData = document.getElementById('page-data');
    const addedText = pageData ? pageData.dataset.addedText : 'Added to favorites';
    const removedText = pageData ? pageData.dataset.removedText : 'Removed from favorites';
    const errorText = pageData ? pageData.dataset.errorText : 'Error updating favorites';

    // Compare functionality
    let compareList = [];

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

    // Show toast notification
    function showToast(message, type) {
        const existingToasts = document.querySelectorAll('.custom-toast');
        existingToasts.forEach(function(toast) { toast.remove(); });

        const toast = document.createElement('div');
        toast.className = 'custom-toast toast align-items-center text-white bg-' + (type === 'success' ? 'success' : type === 'error' ? 'danger' : 'primary') + ' border-0';
        toast.setAttribute('role', 'alert');
        toast.setAttribute('aria-live', 'assertive');

        toast.innerHTML = `
            <div class="d-flex">
                <div class="toast-body">
                    ${message}
                </div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Close"></button>
            </div>
        `;

        toast.classList.add('toast-fixed');

        document.body.appendChild(toast);

        setTimeout(function() {
            toast.classList.add('toast-visible');
        }, 100);

        const bsToast = new bootstrap.Toast(toast, {
            autohide: true,
            delay: 3000
        });

        bsToast.show();

        toast.addEventListener('hidden.bs.toast', function () {
            toast.remove();
        });
    }

    // Sort functionality
    const sortSelect = document.getElementById('sortSelect');
    if (sortSelect) {
        sortSelect.addEventListener('change', function() {
            const url = new URL(window.location);
            url.searchParams.set('sort', this.value);
            window.location = url.toString();
        });
    }

    // Toggle favorite
    function toggleFavorite(listingId, button) {
        const icon = button.querySelector('i');
        const isAdding = !icon.classList.contains('bi-heart-fill');

        button.disabled = true;
        button.innerHTML = '<i class="bi bi-hourglass-split"></i>';

        fetch('/favorites/toggle/' + listingId + '/', {
            method: 'POST',
            headers: {
                'X-CSRFToken': getCookie('csrftoken'),
                'Content-Type': 'application/json'
            }
        })
        .then(function(response) { return response.json(); })
        .then(function(data) {
            if (data.success) {
                if (isAdding) {
                    button.innerHTML = '<i class="bi bi-heart-fill text-danger"></i>';
                    showToast(addedText, 'success');
                } else {
                    button.innerHTML = '<i class="bi bi-heart"></i>';
                    showToast(removedText, 'info');
                }
            } else {
                button.innerHTML = isAdding ? '<i class="bi bi-heart"></i>' : '<i class="bi bi-heart-fill text-danger"></i>';
            }
        })
        .catch(function(error) {
            console.error('Error:', error);
            button.innerHTML = isAdding ? '<i class="bi bi-heart"></i>' : '<i class="bi bi-heart-fill text-danger"></i>';
            showToast(errorText, 'error');
        })
        .finally(function() {
            button.disabled = false;
        });
    }

    // Share listing
    function shareListing(listingId) {
        const url = window.location.origin + '/listings/' + listingId + '/';
        if (navigator.share) {
            navigator.share({
                title: 'Check out this property',
                url: url
            });
        } else {
            navigator.clipboard.writeText(url);
            showToast('Property link copied to clipboard!', 'success');
        }
    }

    // Compare functionality
    function compareListing(listingSlug) {
        const index = compareList.indexOf(listingSlug);
        if (index > -1) {
            compareList.splice(index, 1);
            showToast('Removed from comparison', 'info');
        } else {
            if (compareList.length >= 3) {
                showToast('You can compare up to 3 properties at a time', 'warning');
                return;
            }
            compareList.push(listingSlug);
            showToast('Added to comparison', 'success');
        }
        updateComparePanel();
    }

    function updateComparePanel() {
        const panel = document.getElementById('comparePanel');
        const count = document.getElementById('compareCount');
        const compareBtn = document.querySelector('button[data-action="compare-selected"]');

        if (compareList.length > 0) {
            panel.classList.remove('d-none');
            count.textContent = compareList.length + ' properties selected';
            if (compareBtn) {
                compareBtn.disabled = compareList.length < 2;
            }
        } else {
            panel.classList.add('d-none');
        }
    }

    function clearCompare() {
        compareList = [];
        showToast('Comparison cleared', 'info');
        updateComparePanel();
    }

    function compareSelected() {
        if (compareList.length >= 2) {
            window.location = '/properties/compare/?slugs=' + compareList.join(',');
        }
    }

    // Load saved layout preference on page load
    function loadSavedLayout() {
        const savedLayout = localStorage.getItem('preferredLayout');
        if (savedLayout && ['card', 'list', 'grid', 'table'].includes(savedLayout)) {
            if (typeof setLayout === 'function') {
                setLayout(savedLayout);
            }
        }
    }

    // Event delegation for data-action buttons
    document.addEventListener('click', function(e) {
        const button = e.target.closest('[data-action]');
        if (!button) return;

        const action = button.getAttribute('data-action');

        if (button.getAttribute('data-stop-propagation') === 'true') {
            e.stopPropagation();
        }

        switch (action) {
            case 'toggle-favorite': {
                const listingId = button.getAttribute('data-listing-id');
                if (listingId) {
                    toggleFavorite(listingId, button);
                }
                break;
            }
            case 'compare-listing': {
                const slug = button.getAttribute('data-slug');
                if (slug) {
                    compareListing(slug);
                }
                break;
            }
            case 'share-listing': {
                const listingId = button.getAttribute('data-listing-id');
                if (listingId) {
                    shareListing(listingId);
                }
                break;
            }
            case 'compare-selected':
                compareSelected();
                break;
            case 'clear-compare':
                clearCompare();
                break;
        }
    });

    // Load saved layout when page loads
    document.addEventListener('DOMContentLoaded', function() {
        loadSavedLayout();
    });
})();
