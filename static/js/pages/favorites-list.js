/**
 * Favorites List Page JavaScript
 * Extracted from templates/apps/favorites/list.html for CSP compliance
 */

(function() {
    'use strict';

    const pageData = document.getElementById('page-data');
    const i18n = pageData ? pageData.dataset : {};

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

    // Sort favorites
    function sortFavorites(sortBy) {
        const url = new URL(window.location);
        url.searchParams.set('sort', sortBy);
        window.location = url.toString();
    }

    // Show toast notification
    function showToast(message, type) {
        const existingToasts = document.querySelectorAll('.custom-toast');
        existingToasts.forEach(toast => toast.remove());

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

        toast.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            z-index: 9999;
            min-width: 250px;
            opacity: 0;
            transition: opacity 0.3s ease;
        `;

        document.body.appendChild(toast);

        setTimeout(function() {
            toast.style.opacity = '1';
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

    // Show remove favorite confirmation modal
    function toggleFavorite(listingId, buttonElement) {
        document.getElementById('removeFavoriteListingId').value = listingId;
        window.removeFavoriteButtonElement = buttonElement;

        const modal = new bootstrap.Modal(document.getElementById('removeFavoriteModal'));
        modal.show();
    }

    // Confirm and execute favorite removal
    function confirmRemoveFavorite() {
        const listingId = document.getElementById('removeFavoriteListingId').value;
        const buttonElement = window.removeFavoriteButtonElement;

        bootstrap.Modal.getInstance(document.getElementById('removeFavoriteModal')).hide();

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
                showToast(i18n.toastRemoved || 'Property removed from favorites', 'success');

                let favoriteCard = buttonElement ? buttonElement.closest('.favorite-card, .result-item, tr, .property-card-container, .col-lg-4') : null;

                if (!favoriteCard) {
                    const allCards = document.querySelectorAll('.favorite-card, .result-item, tr');
                    for (let card of allCards) {
                        if (card.innerHTML.includes('data-action="toggle-favorite"') &&
                            card.innerHTML.includes('data-listing-id="' + listingId + '"')) {
                            favoriteCard = card;
                            break;
                        }
                    }
                }

                if (favoriteCard) {
                    favoriteCard.remove();

                    const remainingCards = document.querySelectorAll('.favorite-card, .result-item');
                    if (remainingCards.length === 0) {
                        setTimeout(function() {
                            location.reload();
                        }, 1500);
                    }
                } else {
                    setTimeout(function() {
                        location.reload();
                    }, 1500);
                }
            } else {
                showToast(i18n.toastRemoveFailed || 'Failed to remove from favorites', 'error');
            }
        })
        .catch(function(error) {
            console.error('Error toggling favorite:', error);
            showToast(i18n.toastError || 'An error occurred', 'error');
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

    // Add/Edit notes
    function editNotes(favoriteId, existingNotes) {
        document.getElementById('favoriteId').value = favoriteId;
        const textarea = document.querySelector('#notesModal textarea[name="notes"]');

        if (textarea) {
            textarea.value = existingNotes || '';
        }

        const modal = new bootstrap.Modal(document.getElementById('notesModal'));
        modal.show();
    }

    // Legacy function - redirect to editNotes
    function addToNotes(favoriteId) {
        const notesElement = document.querySelector('[data-favorite-id="' + favoriteId + '"] [data-notes]');
        const existingNotes = notesElement ? notesElement.getAttribute('data-notes') || '' : '';
        editNotes(favoriteId, existingNotes);
    }

    // Set price alert
    function setAlert(listingId) {
        document.getElementById('alertListingId').value = listingId;
        const modal = new bootstrap.Modal(document.getElementById('alertModal'));
        modal.show();
    }

    // Share individual property
    function shareProperty(listingId) {
        const url = window.location.origin + '/listings/' + listingId + '/';
        if (navigator.share) {
            navigator.share({
                title: 'Check out this property',
                url: url
            });
        } else {
            navigator.clipboard.writeText(url);
            alert('Property link copied to clipboard!');
        }
    }

    // Export favorites
    function exportFavorites() {
        fetch('/favorites/export/', {
            method: 'GET',
            headers: {
                'X-CSRFToken': getCookie('csrftoken')
            }
        })
        .then(function(response) {
            if (response.ok) {
                return response.blob();
            }
            throw new Error('Export failed');
        })
        .then(function(blob) {
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = 'favorites_export.csv';
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
            document.body.removeChild(a);
        })
        .catch(function(error) {
            alert('Failed to export favorites. Please try again.');
        });
    }

    // Compare property
    function compareProperty(listingId) {
        window.location.href = '/listings/compare/?add=' + listingId;
    }

    // Event delegation for data-action buttons (click)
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
            case 'share-listing': {
                const listingId = button.getAttribute('data-listing-id');
                if (listingId) {
                    shareListing(listingId);
                }
                break;
            }
            case 'share-property': {
                const listingId = button.getAttribute('data-listing-id');
                if (listingId) {
                    shareProperty(listingId);
                }
                break;
            }
            case 'edit-notes': {
                const favoriteId = button.getAttribute('data-favorite-id');
                const notes = button.getAttribute('data-notes') || '';
                if (favoriteId) {
                    editNotes(favoriteId, notes);
                }
                break;
            }
            case 'confirm-remove-favorite':
                confirmRemoveFavorite();
                break;
            case 'export-favorites':
                exportFavorites();
                e.preventDefault();
                break;
        }
    });

    // Event delegation for data-action elements (change)
    document.addEventListener('change', function(e) {
        const element = e.target.closest('[data-action]');
        if (!element) return;

        const action = element.getAttribute('data-action');

        switch (action) {
            case 'sort-results':
            case 'sort-favorites': {
                const value = element.value;
                if (value) {
                    sortFavorites(value);
                }
                break;
            }
        }
    });

    // Notes form submission
    const notesForm = document.getElementById('notesForm');
    if (notesForm) {
        notesForm.addEventListener('submit', function(e) {
            e.preventDefault();

            const formData = new FormData(this);
            const favoriteId = document.getElementById('favoriteId').value;

            fetch('/favorites/notes/' + favoriteId + '/', {
                method: 'POST',
                headers: {
                    'X-CSRFToken': getCookie('csrftoken'),
                    'X-Requested-With': 'XMLHttpRequest'
                },
                body: formData
            })
            .then(function(response) { return response.json(); })
            .then(function(data) {
                if (data.success) {
                    bootstrap.Modal.getInstance(document.getElementById('notesModal')).hide();
                    showToast(i18n.toastNotesSaved || 'Notes saved successfully', 'success');

                    setTimeout(function() {
                        location.reload();
                    }, 500);
                }
            });
        });
    }

    // Alert form submission
    const alertForm = document.getElementById('alertForm');
    if (alertForm) {
        alertForm.addEventListener('submit', function(e) {
            e.preventDefault();

            const formData = new FormData(this);

            fetch('/favorites/alert/', {
                method: 'POST',
                headers: {
                    'X-CSRFToken': getCookie('csrftoken'),
                    'X-Requested-With': 'XMLHttpRequest'
                },
                body: formData
            })
            .then(function(response) { return response.json(); })
            .then(function(data) {
                if (data.success) {
                    bootstrap.Modal.getInstance(document.getElementById('alertModal')).hide();
                    alert('Price alert set successfully!');
                }
            });
        });
    }

    // Alert type change
    const alertTypeSelect = document.querySelector('select[name="alert_type"]');
    if (alertTypeSelect) {
        alertTypeSelect.addEventListener('change', function() {
            const priceThreshold = document.getElementById('priceThreshold');
            if (priceThreshold) {
                priceThreshold.classList.toggle('d-none', this.value !== 'price_below');
            }
        });
    }

    // Set dynamic availability badge background colors
    document.querySelectorAll('[data-availability-color]').forEach(function(badge) {
        badge.style.backgroundColor = badge.dataset.availabilityColor;
    });
})();
