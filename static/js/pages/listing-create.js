(function() {
    'use strict';

    const pageData = document.getElementById('page-data');
    const trans = pageData ? pageData.dataset : {};

    const i18n = {
        notProvided: trans.transNotProvided || 'Not provided',
        notSelected: trans.transNotSelected || 'Not selected',
        beds: trans.transBeds || 'beds',
        baths: trans.transBaths || 'baths',
        price: trans.transPrice || 'Price',
        propertyDetails: trans.transPropertyDetails || 'Property Details',
        address: trans.transAddress || 'Address',
        features: trans.transFeatures || 'Features',
        propertyTitle: trans.transPropertyTitle || 'Property Title',
        propertyType: trans.transPropertyType || 'Property Type',
        salePriceError: trans.transSalePriceError || 'Please enter a sale price or rental price',
        rentPriceError: trans.transRentPriceError || 'Please enter a rental price or sale price',
        termsError: trans.transTermsError || 'Please accept the Terms and Conditions to submit your listing.',
        submitting: trans.transSubmitting || 'Submitting...',
        submitListing: trans.transSubmitListing || 'Submit Listing',
        submitError: trans.transSubmitError || 'An error occurred while submitting your listing. Please try again.',
    };

    let currentStep = 1;
    const totalSteps = 5;

    function changeStep(direction) {
        if (direction === 1 && !validateCurrentStep()) {
            return;
        }

        document.getElementById('section' + currentStep).classList.remove('active');
        document.getElementById('step' + currentStep).classList.remove('active');
        document.getElementById('step' + currentStep).classList.add('completed');

        currentStep += direction;
        document.getElementById('section' + currentStep).classList.add('active');
        document.getElementById('step' + currentStep).classList.add('active');

        updateButtons();

        if (currentStep === 5) {
            generateReview();
        }
    }

    function updateButtons() {
        const prevBtn = document.getElementById('prevBtn');
        const nextBtn = document.getElementById('nextBtn');
        const submitBtn = document.getElementById('submitBtn');

        prevBtn.classList.toggle('d-none', currentStep === 1);

        if (currentStep === totalSteps) {
            nextBtn.classList.add('d-none');
            submitBtn.classList.remove('d-none');
        } else {
            nextBtn.classList.remove('d-none');
            submitBtn.classList.add('d-none');
        }
    }

    function validateCurrentStep() {
        const currentSection = document.getElementById('section' + currentStep);
        const requiredFields = currentSection.querySelectorAll('[required]');
        let isValid = true;

        requiredFields.forEach(field => {
            if (!field.value.trim()) {
                field.classList.add('is-invalid');
                isValid = false;
            } else {
                field.classList.remove('is-invalid');
            }
        });

        if (currentStep === 1) {
            const description = document.querySelector('textarea[name="description"]');
            // Original script had no validation logic here
        }

        if (currentStep === 2) {
            const salePriceEl = document.getElementById('sale_price');
            const rentPriceEl = document.getElementById('rent_price');
            const salePrice = salePriceEl.value;
            const rentalPrice = rentPriceEl.value;

            salePriceEl.classList.remove('is-invalid');
            rentPriceEl.classList.remove('is-invalid');
            document.getElementById('sale_price_error').textContent = '';
            document.getElementById('rent_price_error').textContent = '';

            if (!salePrice && !rentalPrice) {
                isValid = false;
                salePriceEl.classList.add('is-invalid');
                rentPriceEl.classList.add('is-invalid');
                document.getElementById('sale_price_error').textContent = i18n.salePriceError;
                document.getElementById('rent_price_error').textContent = i18n.rentPriceError;
            }
        }

        return isValid;
    }

    function generateReview() {
        const formData = new FormData(document.getElementById('listingForm'));
        let reviewHTML = '<div class="row">';

        reviewHTML += '<div class="col-md-6 mb-3"><h6>' + i18n.propertyTitle + '</h6><p>' + (formData.get('title') || i18n.notProvided) + '</p></div>';

        const propertyTypeSelect = document.querySelector('select[name="property_type"]');
        const selectedPropertyType = formData.get('property_type');
        let propertyTypeText = i18n.notSelected;
        if (selectedPropertyType && propertyTypeSelect) {
            const option = propertyTypeSelect.querySelector('option[value="' + selectedPropertyType + '"]');
            if (option) {
                propertyTypeText = option.text;
            }
        }
        reviewHTML += '<div class="col-md-6 mb-3"><h6>' + i18n.propertyType + '</h6><p>' + propertyTypeText + '</p></div>';

        const salePrice = formData.get('sale_price');
        const rentalPrice = formData.get('rent_price');
        let priceInfo = '';
        if (salePrice) priceInfo += '$' + parseFloat(salePrice).toLocaleString();
        if (rentalPrice) priceInfo += (priceInfo ? ' / ' : '') + '$' + parseFloat(rentalPrice).toLocaleString() + '/mo';
        reviewHTML += '<div class="col-md-6 mb-3"><h6>' + i18n.price + '</h6><p>' + (priceInfo || i18n.notProvided) + '</p></div>';

        const bedrooms = formData.get('bedrooms');
        const bathrooms = formData.get('bathrooms');
        const squareMeters = formData.get('square_meters');
        let detailsInfo = [];
        if (bedrooms) detailsInfo.push(bedrooms + ' ' + i18n.beds);
        if (bathrooms) detailsInfo.push(bathrooms + ' ' + i18n.baths);
        if (squareMeters) detailsInfo.push(squareMeters + ' m²');
        reviewHTML += '<div class="col-md-6 mb-3"><h6>' + i18n.propertyDetails + '</h6><p>' + (detailsInfo.length > 0 ? detailsInfo.join(', ') : i18n.notProvided) + '</p></div>';

        const address = formData.get('address');
        const city = formData.get('city');
        const state = formData.get('state');
        const postalCode = formData.get('postal_code');
        let addressParts = [];
        if (address) addressParts.push(address);
        if (city) addressParts.push(city);
        if (state) addressParts.push(state);
        if (postalCode) addressParts.push(postalCode);
        reviewHTML += '<div class="col-12 mb-3"><h6>' + i18n.address + '</h6><p>' + (addressParts.length > 0 ? addressParts.join(', ') : i18n.notProvided) + '</p></div>';

        let features = [];
        if (formData.get('furnished')) features.push('Furnished');
        if (formData.get('pet_friendly')) features.push('Pet Friendly');
        if (formData.get('is_featured')) features.push('Featured');

        const customFeatures = formData.getAll('features');
        if (customFeatures && customFeatures.length > 0) {
            features = features.concat(customFeatures.filter(f => f.trim() !== ''));
        }

        if (features.length > 0) {
            reviewHTML += '<div class="col-12 mb-3"><h6>' + i18n.features + '</h6><p>' + features.join(', ') + '</p></div>';
        }

        reviewHTML += '</div>';

        document.getElementById('reviewContent').innerHTML = reviewHTML;
    }

    // Image upload handling
    const imageUploadArea = document.getElementById('imageUploadArea');
    const imageInput = document.getElementById('imageInput');
    const uploadedImages = document.getElementById('uploadedImages');
    let uploadedFiles = [];
    let removedFiles = new Set();

    if (imageUploadArea && imageInput) {
        imageUploadArea.addEventListener('click', () => imageInput.click());

        imageUploadArea.addEventListener('dragover', (e) => {
            e.preventDefault();
            imageUploadArea.classList.add('dragover');
        });

        imageUploadArea.addEventListener('dragleave', () => {
            imageUploadArea.classList.remove('dragover');
        });

        imageUploadArea.addEventListener('drop', (e) => {
            e.preventDefault();
            imageUploadArea.classList.remove('dragover');
            handleFiles(e.dataTransfer.files);
        });

        imageInput.addEventListener('change', (e) => {
            handleFiles(e.target.files);
        });
    }

    function handleFiles(files) {
        const maxImages = 10;
        const currentImages = uploadedFiles.length;
        const totalImages = currentImages + files.length;
        const warningDiv = document.getElementById('imageLimitWarning');

        if (totalImages > maxImages) {
            warningDiv.classList.remove('d-none');
            return;
        }

        warningDiv.classList.add('d-none');

        Array.from(files).forEach(file => {
            if (file.type.startsWith('image/')) {
                const reader = new FileReader();
                reader.onload = (e) => {
                    uploadedFiles.push(file);
                    addImagePreview(e.target.result, file.name, uploadedFiles.length - 1);
                };
                reader.readAsDataURL(file);
            }
        });
    }

    function addImagePreview(src, filename, fileIndex) {
        const imageDiv = document.createElement('div');
        imageDiv.className = 'uploaded-image';
        imageDiv.setAttribute('data-file-index', fileIndex);
        imageDiv.style.cssText = 'position: relative !important; width: 100px !important; height: 100px !important; border: 1px solid #ddd !important; border-radius: 8px !important; overflow: hidden !important; display: inline-block !important; flex-shrink: 0 !important;';

        const img = document.createElement('img');
        img.src = src;
        img.alt = filename;
        img.style.cssText = 'width: 100px !important; height: 100px !important; object-fit: cover !important; display: block !important; max-width: 100px !important; max-height: 100px !important; min-width: 100px !important; min-height: 100px !important;';

        const imageActions = document.createElement('div');
        imageActions.className = 'image-actions';
        imageActions.style.cssText = 'position: absolute !important; top: 5px !important; right: 5px !important; display: flex !important; gap: 0.25rem !important;';

        const removeBtn = document.createElement('button');
        removeBtn.type = 'button';
        removeBtn.title = 'Remove';
        removeBtn.className = 'btn-remove-image';
        removeBtn.setAttribute('data-action', 'remove-image');
        removeBtn.setAttribute('data-file-index', fileIndex);
        removeBtn.style.cssText = 'background: rgba(220, 53, 69, 0.9) !important; color: white !important; border: none !important; border-radius: 50% !important; width: 24px !important; height: 24px !important; display: flex !important; align-items: center !important; justify-content: center !important; cursor: pointer !important; font-size: 12px !important;';
        removeBtn.innerHTML = '<i class="bi bi-x"></i>';

        imageActions.appendChild(removeBtn);
        imageDiv.appendChild(img);
        imageDiv.appendChild(imageActions);
        uploadedImages.appendChild(imageDiv);

        setTimeout(() => {
            img.style.setProperty('width', '100px', 'important');
            img.style.setProperty('height', '100px', 'important');
            img.style.setProperty('max-width', '100px', 'important');
            img.style.setProperty('max-height', '100px', 'important');
            img.style.setProperty('object-fit', 'cover', 'important');
            imageDiv.style.setProperty('width', '100px', 'important');
            imageDiv.style.setProperty('height', '100px', 'important');
        }, 10);
    }

    // Feature management
    function addFeature() {
        const input = document.getElementById('featureInput');
        const feature = input.value.trim();

        if (feature) {
            const featuresList = document.getElementById('featuresList');
            const badge = document.createElement('span');
            badge.className = 'feature-badge';
            badge.innerHTML = feature + ' <span class="remove-feature" data-action="remove-feature">×</span><input type="hidden" name="features" value="' + feature + '"><input type="hidden" name="feature_icons" value="">';
            featuresList.appendChild(badge);
            input.value = '';
        }
    }

    function removeFeature(element) {
        element.parentElement.remove();
    }

    const featureInput = document.getElementById('featureInput');
    if (featureInput) {
        featureInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                e.preventDefault();
                addFeature();
            }
        });
    }

    // Make checkbox cards fully clickable
    document.querySelectorAll('.checkbox-card').forEach(function(card) {
        card.addEventListener('click', function(e) {
            // Don't toggle if disabled or clicking a link
            if (card.classList.contains('disabled-card')) return;
            if (e.target.closest('a')) return;

            const checkbox = card.querySelector('input[type="checkbox"]');
            if (checkbox && !checkbox.disabled) {
                checkbox.checked = !checkbox.checked;
                checkbox.dispatchEvent(new Event('change', { bubbles: true }));
            }
        });
    });

    // Update checkbox card visual state on change
    document.querySelectorAll('.checkbox-card input[type="checkbox"]').forEach(function(checkbox) {
        function updateCard() {
            const card = checkbox.closest('.checkbox-card');
            if (card) {
                card.classList.toggle('checked', checkbox.checked);
            }
        }
        checkbox.addEventListener('change', updateCard);
        updateCard();
    });

    // Event delegation for data-action buttons
    document.addEventListener('click', function(e) {
        const actionEl = e.target.closest('[data-action]');
        if (!actionEl) return;

        const action = actionEl.dataset.action;

        if (action === 'prev-step') {
            e.preventDefault();
            changeStep(-1);
        } else if (action === 'next-step') {
            e.preventDefault();
            changeStep(1);
        } else if (action === 'add-feature') {
            e.preventDefault();
            addFeature();
        } else if (action === 'remove-feature') {
            e.preventDefault();
            removeFeature(actionEl);
        } else if (action === 'remove-image') {
            e.preventDefault();
            const fileIndex = parseInt(actionEl.dataset.fileIndex, 10);
            const imageDiv = actionEl.closest('.uploaded-image');
            if (fileIndex !== undefined && uploadedFiles[fileIndex]) {
                removedFiles.add(fileIndex);
            }
            if (imageDiv) {
                imageDiv.remove();
            }
            const warningDiv = document.getElementById('imageLimitWarning');
            const currentImageCount = document.querySelectorAll('.uploaded-image').length;
            if (currentImageCount < 10) {
                warningDiv.classList.add('d-none');
            }
        }
    });

    // Form submission
    const listingForm = document.getElementById('listingForm');
    if (listingForm) {
        listingForm.addEventListener('submit', function(e) {
            if (currentStep !== 5) {
                e.preventDefault();
                return;
            }

            const termsAccepted = document.getElementById('termsAccepted');
            if (!termsAccepted.checked) {
                e.preventDefault();
                alert(i18n.termsError);
                return;
            }

            const submitBtn = document.getElementById('submitBtn');
            submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>' + i18n.submitting;
            submitBtn.disabled = true;

            const formData = new FormData();

            const formElements = this.elements;
            for (let element of formElements) {
                if (element.name && element.name !== 'images' && element.type !== 'file') {
                    if (element.type === 'checkbox') {
                        if (element.checked) {
                            formData.append(element.name, 'on');
                        }
                    } else {
                        formData.append(element.name, element.value);
                    }
                }
            }

            const validFiles = uploadedFiles.filter((file, index) => !removedFiles.has(index));
            validFiles.forEach(file => {
                formData.append('images', file);
            });

            e.preventDefault();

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

            fetch(this.action, {
                method: 'POST',
                body: formData,
                headers: {
                    'X-Requested-With': 'XMLHttpRequest',
                    'X-CSRFToken': getCookie('csrftoken'),
                },
            })
            .then(response => {
                if (response.ok) {
                    const contentType = response.headers.get('content-type');
                    if (contentType && contentType.includes('application/json')) {
                        return response.json();
                    } else {
                        window.location.href = response.url || window.location.href;
                    }
                } else {
                    throw new Error('Network response was not ok');
                }
            })
            .then(data => {
                if (!data) return;
                if (data.success && data.redirect) {
                    window.location.href = data.redirect;
                } else if (data.success === false && data.errors) {
                    // Form validation errors - build error message
                    let errorMsg = i18n.submitError + '\n\n';
                    for (let field in data.errors) {
                        if (Array.isArray(data.errors[field])) {
                            errorMsg += field + ': ' + data.errors[field].join(', ') + '\n';
                        } else {
                            errorMsg += field + ': ' + data.errors[field] + '\n';
                        }
                    }
                    submitBtn.innerHTML = '<i class="bi bi-check-circle"></i> ' + i18n.submitListing;
                    submitBtn.disabled = false;
                    alert(errorMsg);
                }
            })
            .catch(error => {
                console.error('Error:', error);
                submitBtn.innerHTML = '<i class="bi bi-check-circle"></i> ' + i18n.submitListing;
                submitBtn.disabled = false;
                alert(i18n.submitError);
            });
        });
    }
})();
