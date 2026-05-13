(function() {
    'use strict';

    // Data elements injected by Django template
    const dataEl = document.getElementById('listing-detail-data');
    const galleryDataEl = document.getElementById('gallery-data');

    const listingId = dataEl?.dataset.listingId;
    const listingTitle = dataEl?.dataset.listingTitle || '';
    const isAuthenticated = dataEl?.dataset.isAuthenticated === 'true';
    const isFavorite = dataEl?.dataset.isFavorite === 'true';
    const favoriteUrl = dataEl?.dataset.favoriteUrl || '';
    const notesUrl = dataEl?.dataset.notesUrl || '/favorites/notes/update/';
    const agentName = dataEl?.dataset.agentName || '';
    const subjectPrefix = dataEl?.dataset.subjectPrefix || 'Question about:';
    const csrfToken = dataEl?.dataset.csrfToken || getCookie('csrftoken');

    const trans = {
        processing: dataEl?.dataset.transProcessing || 'Processing...',
        removeFavorite: dataEl?.dataset.transRemoveFavorite || 'Remove from Favorites',
        addFavorite: dataEl?.dataset.transAddFavorite || 'Add to Favorites',
        checkOut: dataEl?.dataset.transCheckOut || 'Check out this property',
        linkCopied: dataEl?.dataset.transLinkCopied || 'Property link copied to clipboard!',
        editNotes: dataEl?.dataset.transEditNotes || 'Edit Notes',
        updateNotes: dataEl?.dataset.transUpdateNotes || 'Update Notes',
        addNotes: dataEl?.dataset.transAddNotes || 'Add Notes',
        saveNotes: dataEl?.dataset.transSaveNotes || 'Save Notes',
        saving: dataEl?.dataset.transSaving || 'Saving...'
    };

    let galleryImages = [];
    if (galleryDataEl) {
        try {
            galleryImages = JSON.parse(galleryDataEl.textContent);
        } catch (e) {
            console.error('Failed to parse gallery data:', e);
            galleryImages = [];
        }
    }

    let currentImageIndex = 0;
    let touchStartX = 0;
    let touchEndX = 0;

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

    function changeMainImage(imageSrc, thumbnail) {
        const mainImage = document.getElementById('mainImage');
        if (mainImage) {
            mainImage.src = imageSrc;
            document.querySelectorAll('.thumbnail').forEach(function(thumb) {
                thumb.classList.remove('active');
            });
            thumbnail.classList.add('active');
        }
    }

    function openFullscreen(index) {
        if (galleryImages.length === 0) return;
        currentImageIndex = (index >= 0) ? index : 0;

        const gallery = document.getElementById('fullscreenGallery');
        const fullscreenImage = document.getElementById('fullscreenImage');

        if (gallery && fullscreenImage) {
            gallery.style.display = 'flex';
            setTimeout(function() { gallery.classList.add('active'); }, 10);
            updateFullscreenImage();
            document.body.style.overflow = 'hidden';
        }
    }

    function closeFullscreen() {
        const gallery = document.getElementById('fullscreenGallery');
        if (gallery) {
            gallery.classList.remove('active');
            setTimeout(function() {
                gallery.style.display = 'none';
                document.body.style.overflow = '';
            }, 300);
        }
    }

    function nextFullscreenImage() {
        if (galleryImages.length === 0) return;
        currentImageIndex = (currentImageIndex + 1) % galleryImages.length;
        updateFullscreenImage();
    }

    function prevFullscreenImage() {
        if (galleryImages.length === 0) return;
        currentImageIndex = (currentImageIndex - 1 + galleryImages.length) % galleryImages.length;
        updateFullscreenImage();
    }

    function updateFullscreenImage() {
        const fullscreenImage = document.getElementById('fullscreenImage');
        const previews = document.querySelectorAll('.fullscreen-preview');

        if (fullscreenImage && galleryImages[currentImageIndex]) {
            fullscreenImage.src = galleryImages[currentImageIndex].url;
            fullscreenImage.alt = galleryImages[currentImageIndex].caption;

            previews.forEach(function(preview, index) {
                preview.classList.toggle('active', index === currentImageIndex);
            });
        }
    }

    function goToFullscreenImage(index) {
        currentImageIndex = index;
        updateFullscreenImage();
    }

    function handleSwipe() {
        const swipeThreshold = 50;
        const diff = touchStartX - touchEndX;

        if (Math.abs(diff) > swipeThreshold) {
            if (diff > 0) {
                nextFullscreenImage();
            } else {
                prevFullscreenImage();
            }
        }
    }

    function goToSlide(carouselId, slideIndex) {
        const carousel = document.getElementById(carouselId);
        if (carousel) {
            const bsCarousel = bootstrap.Carousel.getInstance(carousel);
            if (bsCarousel) {
                bsCarousel.to(slideIndex);
            }

            const previews = carousel.parentElement.querySelectorAll('.carousel-preview');
            previews.forEach(function(preview, index) {
                preview.classList.toggle('active', index === slideIndex);
            });
        }
    }

    function toggleFavorite(listingId, button) {
        const icon = button.querySelector('i');
        const originalText = button.innerHTML.trim();

        button.disabled = true;
        button.innerHTML = '<i class="bi bi-hourglass-split"></i> ' + trans.processing;

        fetch(favoriteUrl, {
            method: 'POST',
            headers: {
                'X-CSRFToken': csrfToken,
                'Content-Type': 'application/json'
            }
        })
        .then(function(response) { return response.json(); })
        .then(function(data) {
            if (data.success) {
                if (data.is_favorited) {
                    button.innerHTML = '<i class="bi bi-heart-fill text-danger"></i> ' + trans.removeFavorite;
                } else {
                    button.innerHTML = '<i class="bi bi-heart"></i> ' + trans.addFavorite;
                }
                showToast(data.message, 'success');
            } else {
                button.innerHTML = originalText;
                showToast(data.message || 'Error updating favorites', 'error');
            }
        })
        .catch(function(error) {
            console.error('Error:', error);
            button.innerHTML = originalText;
            showToast('Error updating favorites. Please try again.', 'error');
        })
        .finally(function() {
            button.disabled = false;
        });
    }

    function showToast(message, type) {
        const existingToasts = document.querySelectorAll('.custom-toast');
        existingToasts.forEach(function(toast) { toast.remove(); });

        const toast = document.createElement('div');
        toast.className = 'custom-toast toast align-items-center text-white bg-' + (type === 'success' ? 'success' : type === 'error' ? 'danger' : 'primary') + ' border-0';
        toast.setAttribute('role', 'alert');
        toast.setAttribute('aria-live', 'assertive');
        toast.setAttribute('aria-atomic', 'true');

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
            transition: opacity 0.3s ease-in-out;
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

        toast.addEventListener('hidden.bs.toast', function() {
            toast.remove();
        });
    }

    function shareListing() {
        const url = window.location.href;
        if (navigator.share) {
            navigator.share({
                title: listingTitle,
                text: trans.checkOut,
                url: url
            });
        } else {
            navigator.clipboard.writeText(url);
            alert(trans.linkCopied);
        }
    }

    function printListing() {
        window.print();
    }

    function editNotes() {
        const modal = new bootstrap.Modal(document.getElementById('notesModal'));
        const modalTitle = document.getElementById('notesModalTitle');
        const saveBtn = document.getElementById('saveNotesBtn');
        const textarea = document.querySelector('#notesModal textarea[name="notes"]');

        const hasNotes = textarea && textarea.value.trim().length > 0;

        if (hasNotes) {
            modalTitle.innerHTML = '<i class="bi bi-pencil"></i> ' + trans.editNotes;
            saveBtn.innerHTML = '<i class="bi bi-save"></i> ' + trans.updateNotes;
        } else {
            modalTitle.innerHTML = '<i class="bi bi-plus-lg"></i> ' + trans.addNotes;
            saveBtn.innerHTML = '<i class="bi bi-save"></i> ' + trans.saveNotes;
        }

        modal.show();
    }

    function prefillPropertyMessage(propertyTitle, agentNameParam) {
        sessionStorage.setItem('propertyMessage', 'Hi ' + agentNameParam + ',\n\nI\'m interested in your property: ' + propertyTitle + '\n\n');
        sessionStorage.setItem('propertyTitle', propertyTitle);
    }

    // Event delegation for data-action elements
    document.addEventListener('click', function(e) {
        const actionEl = e.target.closest('[data-action]');
        if (!actionEl) return;

        const action = actionEl.dataset.action;

        switch (action) {
            case 'open-fullscreen':
                e.preventDefault();
                openFullscreen(parseInt(actionEl.dataset.index, 10));
                break;
            case 'go-to-slide':
                e.preventDefault();
                goToSlide(actionEl.dataset.carouselId, parseInt(actionEl.dataset.slideIndex, 10));
                break;
            case 'toggle-favorite':
                e.preventDefault();
                toggleFavorite(listingId, actionEl);
                break;
            case 'share-listing':
                e.preventDefault();
                shareListing();
                break;
            case 'print-listing':
                e.preventDefault();
                printListing();
                break;
            case 'edit-notes':
                e.preventDefault();
                editNotes();
                break;
            case 'prefill-property-message':
                prefillPropertyMessage(actionEl.dataset.propertyTitle, actionEl.dataset.agentName);
                break;
            case 'prev-fullscreen-image':
                e.preventDefault();
                prevFullscreenImage();
                break;
            case 'next-fullscreen-image':
                e.preventDefault();
                nextFullscreenImage();
                break;
            case 'close-fullscreen':
                e.preventDefault();
                closeFullscreen();
                break;
            case 'go-to-fullscreen-image':
                e.preventDefault();
                goToFullscreenImage(parseInt(actionEl.dataset.index, 10));
                break;
        }
    });

    // DOMContentLoaded setup
    document.addEventListener('DOMContentLoaded', function() {
        const carousel = document.getElementById('detailCarousel');
        if (carousel) {
            console.log('Carousel initialized');
        }

        // Set dynamic availability badge background colors
        document.querySelectorAll('[data-availability-color]').forEach(function(badge) {
            badge.style.backgroundColor = badge.dataset.availabilityColor;
        });

        const fullscreenImage = document.getElementById('fullscreenImage');
        if (fullscreenImage) {
            fullscreenImage.addEventListener('touchstart', function(e) {
                touchStartX = e.changedTouches[0].screenX;
            });

            fullscreenImage.addEventListener('touchend', function(e) {
                touchEndX = e.changedTouches[0].screenX;
                handleSwipe();
            });
        }

        const contactModal = document.getElementById('contactModal');
        if (contactModal) {
            contactModal.addEventListener('show.bs.modal', function() {
                const subjectField = document.getElementById('id_subject');
                const messageField = document.getElementById('id_message');

                if (subjectField && !subjectField.value) {
                    subjectField.value = (subjectPrefix + ' ' + listingTitle).substring(0, 50);
                }

                if (messageField && !messageField.value) {
                    messageField.value = 'Hi ' + agentName + ',\n\nI\'m interested in your property: ' + listingTitle + '\n\n';
                    messageField.focus();
                    messageField.setSelectionRange(messageField.value.length, messageField.value.length);
                }
            });

            contactModal.addEventListener('hidden.bs.modal', function() {
                const form = document.getElementById('contactForm');
                if (form) {
                    form.reset();
                }
            });
        }
    });

    // Keyboard navigation
    document.addEventListener('keydown', function(e) {
        const gallery = document.getElementById('fullscreenGallery');
        if (gallery && gallery.classList.contains('active')) {
            switch(e.key) {
                case 'Escape':
                    closeFullscreen();
                    break;
                case 'ArrowLeft':
                    prevFullscreenImage();
                    break;
                case 'ArrowRight':
                    nextFullscreenImage();
                    break;
            }
        }
    });

    // Notes form submission
    const notesForm = document.getElementById('notesForm');
    if (notesForm) {
        notesForm.addEventListener('submit', function(e) {
            e.preventDefault();

            const formData = new FormData(notesForm);
            const saveBtn = document.getElementById('saveNotesBtn');
            const originalBtnText = saveBtn ? saveBtn.innerHTML : '';

            if (saveBtn) {
                saveBtn.disabled = true;
                saveBtn.innerHTML = '<i class="bi bi-hourglass-split"></i> ' + trans.saving;
            }

            fetch(notesUrl, {
                method: 'POST',
                headers: {
                    'X-CSRFToken': csrfToken
                },
                body: formData
            })
            .then(function(response) { return response.json(); })
            .then(function(data) {
                if (data.success) {
                    const modal = bootstrap.Modal.getInstance(document.getElementById('notesModal'));
                    if (modal) modal.hide();

                    showToast(data.message || 'Notes saved successfully', 'success');

                    setTimeout(function() {
                        location.reload();
                    }, 1000);
                } else {
                    showToast(data.message || 'Failed to save notes', 'error');
                }
            })
            .catch(function(error) {
                console.error('Error:', error);
                showToast('An error occurred while saving notes', 'error');
            })
            .finally(function() {
                if (saveBtn) {
                    saveBtn.disabled = false;
                    saveBtn.innerHTML = originalBtnText;
                }
            });
        });
    }
})();
