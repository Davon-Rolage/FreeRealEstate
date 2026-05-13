// Initialize Sortable for image and feature reordering
document.addEventListener('DOMContentLoaded', function() {
    // Read page data from template
    const pageData = document.getElementById('page-data');
    const data = pageData ? pageData.dataset : {};

    // Initialize image sorting
    var imageEl = document.getElementById('imagePreview');
    if (imageEl) {
        new Sortable(imageEl, {
            animation: 150,
            handle: '.drag-handle',
            ghostClass: 'sortable-ghost',
            dragClass: 'sortable-drag',
            onEnd: function(evt) {
                updateImageOrder();
            }
        });
    }

    // Initialize feature sorting
    var featureEl = document.getElementById('featuresList');
    if (featureEl) {
        new Sortable(featureEl, {
            animation: 150,
            ghostClass: 'sortable-ghost',
            dragClass: 'sortable-drag',
            onStart: function(evt) {
                evt.item.classList.add('dragging');
            },
            onEnd: function(evt) {
                evt.item.classList.remove('dragging');
                updateFeatureOrder();
            }
        });
    }

    // Auto-generate slug from title
    var titleInput = document.getElementById(data.titleInputId);
    var slugInput = document.getElementById(data.slugInputId);
    if (titleInput && slugInput) {
        titleInput.addEventListener('input', function() {
            var title = this.value;
            var slug = title.toLowerCase()
                .replace(/[^\w\s-]/g, '')  // Remove special characters
                .replace(/\s+/g, '-')      // Replace spaces with hyphens
                .replace(/-+/g, '-');      // Replace multiple hyphens with single
            slugInput.value = slug;
        });
    }
});

// Event delegation for data-action handlers
document.addEventListener('click', function(e) {
    const actionEl = e.target.closest('[data-action]');
    if (!actionEl) return;
    const action = actionEl.dataset.action;

    if (action === 'toggle-checkbox') {
        const checkboxId = actionEl.dataset.checkbox;
        const checkbox = document.getElementById('id_' + checkboxId);
        if (checkbox && e.target.type !== 'checkbox') {
            checkbox.checked = !checkbox.checked;
        }
    } else if (action === 'prevent-default') {
        e.preventDefault();
    } else if (action === 'add-feature') {
        e.preventDefault();
        addFeature();
    } else if (action === 'remove-feature') {
        e.preventDefault();
        removeFeature(actionEl);
    } else if (action === 'toggle-image-deletion') {
        e.preventDefault();
        const imageId = actionEl.dataset.imageId;
        toggleImageDeletion(imageId, actionEl);
    } else if (action === 'remove-new-image') {
        e.preventDefault();
        const imageId = actionEl.dataset.imageId;
        removeNewImage(imageId, actionEl);
    }
});

// Property Features Management
function addFeature() {
    const pageData = document.getElementById('page-data');
    const data = pageData ? pageData.dataset : {};

    var input = document.getElementById('featureInput');
    var feature = input.value.trim();

    if (feature) {
        var featuresList = document.getElementById('featuresList');
        var badge = document.createElement('span');
        badge.className = 'feature-badge';
        badge.innerHTML = `
            ${feature}
            <span class="remove-feature" data-action="remove-feature">×</span>
            <input type="hidden" name="features" value="${feature}">
        `;
        featuresList.appendChild(badge);
        input.value = '';

        // Update order after adding
        updateFeatureOrder();
    }
}

function removeFeature(element) {
    element.parentElement.remove();
    // Update order after removing
    updateFeatureOrder();
}

// Function to update feature order
function updateFeatureOrder() {
    const featureItems = document.querySelectorAll('#featuresList .feature-badge');
    const features = [];
    const icons = [];

    featureItems.forEach(item => {
        const featureInput = item.querySelector('input[name="features"]');
        const iconInput = item.querySelector('input[name="feature_icons"]');
        if (featureInput) {
            features.push(featureInput.value);
        }
        if (iconInput) {
            icons.push(iconInput.value);
        }
    });

    // Create or update hidden inputs for feature order
    let featuresOrderInput = document.querySelector('input[name="features_order"]');
    if (!featuresOrderInput) {
        featuresOrderInput = document.createElement('input');
        featuresOrderInput.type = 'hidden';
        featuresOrderInput.name = 'features_order';
        document.getElementById('editForm').appendChild(featuresOrderInput);
    }
    featuresOrderInput.value = features.join(',');

    let iconsOrderInput = document.querySelector('input[name="feature_icons_order"]');
    if (!iconsOrderInput) {
        iconsOrderInput = document.createElement('input');
        iconsOrderInput.type = 'hidden';
        iconsOrderInput.name = 'feature_icons_order';
        document.getElementById('editForm').appendChild(iconsOrderInput);
    }
    iconsOrderInput.value = icons.join(',');
}

// Allow Enter key to add feature
document.getElementById('featureInput').addEventListener('keypress', function(e) {
    if (e.key === 'Enter') {
        e.preventDefault();
        addFeature();
    }
});

// Function to update image order
function updateImageOrder() {
    const imageItems = document.querySelectorAll('#imagePreview > div[data-image-id]');
    const order = [];
    imageItems.forEach((item, index) => {
        order.push(item.dataset.imageId);
    });

    // Create or update hidden input for image order
    let orderInput = document.querySelector('input[name="image_order"]');
    if (!orderInput) {
        orderInput = document.createElement('input');
        orderInput.type = 'hidden';
        orderInput.name = 'image_order';
        document.getElementById('editForm').appendChild(orderInput);
    }
    orderInput.value = order.join(',');
}

// Store new images client-side
let newImages = [];
let newImageCounter = 0;

// Image upload and client-side preview
document.getElementById('imageUpload').addEventListener('change', function(e) {
    const files = e.target.files;
    if (files.length === 0) return;

    // Check current image count (existing + new)
    const currentImageCount = document.querySelectorAll('#imagePreview > div[data-image-id]').length;
    const maxImages = 10;
    const warningDiv = document.getElementById('imageLimitWarning');

    if (currentImageCount + newImages.length + files.length > maxImages) {
        warningDiv.classList.remove('d-none');
        e.target.value = '';
        return;
    }

    // Hide warning if under the limit
    warningDiv.classList.add('d-none');

    // Process each file
    Array.from(files).forEach(file => {
        // Validate file type
        if (!file.type.startsWith('image/')) {
            showModal('Error', 'Only image files are allowed');
            return;
        }

        // Validate file size (6MB)
        if (file.size > 6 * 1024 * 1024) {
            showModal('Error', 'Image size must be less than 6MB');
            return;
        }

        // Create FileReader to preview
        const reader = new FileReader();
        reader.onload = function(event) {
            const imageId = 'new-' + (++newImageCounter);
            newImages.push({
                id: imageId,
                file: file,
                url: event.target.result,
                name: file.name
            });

            // Add to preview
            addNewImagePreview(imageId, event.target.result, file.name);
        };
        reader.readAsDataURL(file);
    });

    // Clear the file input
    e.target.value = '';
});

function addNewImagePreview(imageId, url, fileName) {
    const pageData = document.getElementById('page-data');
    const data = pageData ? pageData.dataset : {};

    const newImagesSection = document.getElementById('newImagesSection');
    const newImagesPreview = document.getElementById('newImagesPreview');

    // Show the new images section if hidden
    if (newImagesSection.classList.contains('d-none')) {
        newImagesSection.classList.remove('d-none');
    }

    // Create image element
    const imageCol = document.createElement('div');
    imageCol.className = 'col-12';
    imageCol.setAttribute('data-new-image-id', imageId);
    imageCol.innerHTML = `
        <div class="image-item new-image-item">
            <div class="d-flex align-items-start">
                <img src="${url}" class="image-preview me-3" alt="New image preview">
                <div class="flex-grow-1">
                    <h6 class="mb-1">${fileName}</h6>
                    <small class="text-muted d-block mb-2">${data.transNewImage || 'New image'}</small>
                    <button type="button" class="btn btn-sm btn-outline-danger" data-action="remove-new-image" data-image-id="${imageId}">
                        <i class="bi bi-trash"></i> ${data.transRemove || 'Remove'}
                    </button>
                </div>
            </div>
        </div>
    `;

    // Add to preview
    newImagesPreview.appendChild(imageCol);

    // Update count
    updateNewImagesCount();
}

function removeNewImage(imageId, button) {
    // Remove from array
    newImages = newImages.filter(img => img.id !== imageId);

    // Remove from DOM
    button.closest('.col-12').remove();

    // Update count
    updateNewImagesCount();

    // Hide section if no new images
    if (newImages.length === 0) {
        document.getElementById('newImagesSection').classList.add('d-none');
    }
}

function updateNewImagesCount() {
    const countBadge = document.getElementById('newImagesCount');
    if (countBadge) {
        countBadge.textContent = newImages.length;
    }
}

// Modify form submission to include new images
document.getElementById('editForm').addEventListener('submit', function(e) {
    // Get all submit buttons
    const submitButtons = document.querySelectorAll('button[form="editForm"]');

    // Add spinner and disable buttons
    submitButtons.forEach(button => {
        if (button.type === 'submit') {
            const originalContent = button.innerHTML;
            button.innerHTML = '<span class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>Updating...';
            button.disabled = true;
            // Store original content to restore if needed
            button.dataset.originalContent = originalContent;
        }
    });

    if (newImages.length > 0) {
        e.preventDefault(); // Prevent normal form submission

        // Create FormData from the form
        const formData = new FormData(this);

        // Append each new image file to FormData
        newImages.forEach(img => {
            formData.append('images', img.file);
        });

        // Submit via fetch to maintain multipart/form-data
        fetch(this.action, {
            method: 'POST',
            body: formData,
            headers: {
                'X-Requested-With': 'XMLHttpRequest'
            }
        })
        .then(response => {
            // Check if response is a redirect or has content
            if (response.redirected) {
                // Follow the redirect
                window.location.href = response.url;
                return;
            }

            // Try to get response as text first
            return response.text().then(text => {
                if (text) {
                    // If there's content, it might be HTML
                    // Check if it's a full HTML page (indicating success)
                    if (text.includes('<!DOCTYPE html>') || text.includes('<html')) {
                        // Extract any redirect URL from meta tags or handle as needed
                        const parser = new DOMParser();
                        const doc = parser.parseFromString(text, 'text/html');

                        // Look for a redirect meta tag
                        const redirectMeta = doc.querySelector('meta[http-equiv="refresh"]');
                        if (redirectMeta) {
                            const content = redirectMeta.getAttribute('content');
                            const url = content.split('url=')[1];
                            if (url) {
                                window.location.href = url;
                                return;
                            }
                        }

                        // If no redirect, just reload the page
                        window.location.reload();
                    } else {
                        // Try to parse as JSON
                        try {
                            const data = JSON.parse(text);
                            if (data.redirect) {
                                window.location.href = data.redirect;
                            } else {
                                window.location.reload();
                            }
                        } catch (e) {
                            // Not JSON, just reload
                            window.location.reload();
                        }
                    }
                } else {
                    // Empty response, reload the page
                    window.location.reload();
                }
            });
        })
        .catch(error => {
            console.error('Error:', error);
            showModal('Error', 'Error saving listing. Please try again.');

            // Restore button state on error
            const submitButtons = document.querySelectorAll('button[form="editForm"]');
            submitButtons.forEach(button => {
                if (button.type === 'submit' && button.dataset.originalContent) {
                    button.innerHTML = button.dataset.originalContent;
                    button.disabled = false;
                    delete button.dataset.originalContent;
                }
            });
        });

        return false; // Prevent default form submission
    }
});

// Function to show modal instead of alert
function showModal(title, message) {
    document.getElementById('modalTitle').textContent = title;
    document.getElementById('modalMessage').textContent = message;
    const modal = new bootstrap.Modal(document.getElementById('alertModal'));
    modal.show();
}

// Function to toggle image deletion mark
function toggleImageDeletion(imageId, button) {
    const pageData = document.getElementById('page-data');
    const data = pageData ? pageData.dataset : {};

    const imageItem = button.closest('.image-item');
    const isMarked = button.dataset.marked === 'true';

    if (isMarked) {
        // Unmark the image
        imageItem.style.opacity = '1';
        imageItem.style.textDecoration = 'none';
        button.disabled = false;
        button.innerHTML = '<i class="bi bi-trash"></i> ' + (data.transDelete || 'Delete');
        button.classList.remove('btn-secondary');
        button.classList.add('btn-outline-danger');
        button.dataset.marked = 'false';

        // Remove hidden input
        const hiddenInput = document.querySelector(`input[name="images_to_delete"][value="${imageId}"]`);
        if (hiddenInput) {
            hiddenInput.remove();
        }
    } else {
        // Mark the image for deletion
        imageItem.style.opacity = '0.5';
        imageItem.style.textDecoration = 'line-through';
        // Don't disable the button to allow unmarking
        button.innerHTML = '<i class="bi bi-clock"></i> ' + (data.transMarkedForDeletion || 'Marked for deletion');
        button.classList.remove('btn-outline-danger');
        button.classList.add('btn-secondary');
        button.dataset.marked = 'true';

        // Add hidden input to track images to delete
        const form = document.getElementById('editForm');
        const hiddenInput = document.createElement('input');
        hiddenInput.type = 'hidden';
        hiddenInput.name = 'images_to_delete';
        hiddenInput.value = imageId;
        form.appendChild(hiddenInput);
    }
}
