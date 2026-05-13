(function() {
    'use strict';

    const pageData = document.getElementById('page-data');
    const data = pageData ? pageData.dataset : {};

    // Translation helper
    function trans(key, fallback) {
        return data[key] || fallback;
    }

    // Toggle filter sections
    function toggleSection(header) {
        const content = header.nextElementSibling;
        const arrow = header.querySelector('.arrow');

        if (content.classList.contains('collapsed')) {
            content.classList.remove('collapsed');
            arrow.classList.remove('collapsed');
            saveSectionState(header.querySelector('span').textContent.trim(), true);
        } else {
            content.classList.add('collapsed');
            arrow.classList.add('collapsed');
            saveSectionState(header.querySelector('span').textContent.trim(), false);
        }
    }

    // Save section state to localStorage
    function saveSectionState(sectionName, isOpen) {
        let openSections = JSON.parse(localStorage.getItem('openFilterSections') || '{}');
        if (isOpen) {
            openSections[sectionName] = true;
        } else {
            delete openSections[sectionName];
        }
        localStorage.setItem('openFilterSections', JSON.stringify(openSections));
    }

    // Load section state from localStorage
    function loadSectionState(sectionName) {
        let openSections = JSON.parse(localStorage.getItem('openFilterSections') || '{}');
        return openSections[sectionName] || false;
    }

    // Check if section has active filters
    function sectionHasActiveFilters(section) {
        const checkedCheckboxes = section.querySelectorAll('input[type="checkbox"]:checked');
        if (checkedCheckboxes.length > 0) return true;

        const selectElements = section.querySelectorAll('select');
        for (let select of selectElements) {
            if (select.value !== '') return true;
        }

        const inputElements = section.querySelectorAll('input[type="number"], input[type="text"]');
        for (let input of inputElements) {
            if (input.value !== '') return true;
        }

        return false;
    }

    // Initialize section states
    function initializeSections() {
        document.querySelectorAll('.filter-section').forEach(section => {
            const header = section.querySelector('h6');
            const content = section.querySelector('.filter-content');
            const arrow = section.querySelector('.arrow');
            const sectionName = header.querySelector('span').textContent.trim();

            const hasActiveFilters = sectionHasActiveFilters(section);
            const shouldBeOpen = loadSectionState(sectionName) || hasActiveFilters;

            if (shouldBeOpen) {
                content.classList.remove('collapsed');
                arrow.classList.remove('collapsed');
            } else {
                content.classList.add('collapsed');
                arrow.classList.add('collapsed');
            }
        });
    }

    // Toggle filters sidebar
    function toggleFilters() {
        const filterSidebar = document.getElementById('filterSidebar');
        const toggleIcon = document.getElementById('toggleIcon');
        const floatingToggleBtn = document.getElementById('floatingToggleBtn');

        if (filterSidebar.style.left === '-450px' || filterSidebar.style.left === '') {
            filterSidebar.style.left = '15px';
            toggleIcon.className = 'bi bi-chevron-left';
            floatingToggleBtn.style.display = 'none';
            localStorage.setItem('filtersHidden', 'false');
        } else {
            filterSidebar.style.left = '-450px';
            toggleIcon.className = 'bi bi-chevron-right';
            floatingToggleBtn.style.display = 'block';
            localStorage.setItem('filtersHidden', 'true');
        }
    }

    // Load filter visibility preference
    function initializeFilters() {
        const filtersHidden = localStorage.getItem('filtersHidden');
        const floatingToggleBtn = document.getElementById('floatingToggleBtn');
        const filterSidebar = document.getElementById('filterSidebar');

        if (filtersHidden === 'true') {
            filterSidebar.style.left = '-450px';
            document.getElementById('toggleIcon').className = 'bi bi-chevron-right';
            floatingToggleBtn.style.display = 'block';
        } else {
            filterSidebar.style.left = '15px';
            document.getElementById('toggleIcon').className = 'bi bi-chevron-left';
            floatingToggleBtn.style.display = 'none';
        }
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
        .then(response => response.json())
        .then(responseData => {
            if (responseData.success) {
                if (isAdding) {
                    button.innerHTML = '<i class="bi bi-heart-fill text-danger"></i>';
                    showToast(trans('transAddedToFavorites', 'Added to favorites'), 'success');
                } else {
                    button.innerHTML = '<i class="bi bi-heart"></i>';
                    showToast(trans('transRemovedFromFavorites', 'Removed from favorites'), 'info');
                }
            } else {
                button.innerHTML = isAdding ? '<i class="bi bi-heart"></i>' : '<i class="bi bi-heart-fill text-danger"></i>';
            }
        })
        .catch(error => {
            console.error('Error:', error);
            button.innerHTML = isAdding ? '<i class="bi bi-heart"></i>' : '<i class="bi bi-heart-fill text-danger"></i>';
            showToast(trans('transErrorUpdatingFavorites', 'Error updating favorites'), 'error');
        })
        .finally(() => {
            button.disabled = false;
        });
    }

    // Share listing
    function shareListing(listingId) {
        const url = window.location.origin + '/listings/' + listingId + '/';
        if (navigator.share) {
            navigator.share({
                title: trans('transCheckOutProperty', 'Check out this property'),
                url: url
            });
        } else {
            navigator.clipboard.writeText(url);
            showToast(trans('transLinkCopied', 'Property link copied to clipboard!'), 'success');
        }
    }

    // Compare functionality
    let compareList = [];

    function compareListing(listingId) {
        const index = compareList.indexOf(listingId);
        if (index > -1) {
            compareList.splice(index, 1);
            showToast(trans('transRemovedFromComparison', 'Removed from comparison'), 'info');
        } else {
            if (compareList.length >= 3) {
                showToast(trans('transMaxCompare', 'You can compare up to 3 properties at a time'), 'warning');
                return;
            }
            compareList.push(listingId);
            showToast(trans('transAddedToComparison', 'Added to comparison'), 'success');
        }
        updateComparePanel();
    }

    function updateComparePanel() {
        const panel = document.getElementById('comparePanel');
        const count = document.getElementById('compareCount');
        const compareBtn = document.querySelector('button[data-action="compare-selected"]');

        if (compareList.length > 0) {
            panel.style.display = 'block';
            count.textContent = compareList.length + ' ' + trans('transPropertiesSelected', 'properties selected');
            if (compareBtn) {
                compareBtn.disabled = compareList.length < 2;
            }
        } else {
            panel.style.display = 'none';
        }
    }

    function clearCompare() {
        compareList = [];
        showToast(trans('transComparisonCleared', 'Comparison cleared'), 'info');
        updateComparePanel();
    }

    function compareSelected() {
        if (compareList.length >= 2) {
            window.location = '/properties/compare/?ids=' + compareList.join(',');
        }
    }

    // Show toast notification
    function showToast(message, type) {
        const existingToasts = document.querySelectorAll('.custom-toast');
        existingToasts.forEach(toast => toast.remove());

        const toast = document.createElement('div');
        toast.className = 'custom-toast toast align-items-center text-white bg-' + (type === 'success' ? 'success' : type === 'error' ? 'danger' : 'primary') + ' border-0';
        toast.setAttribute('role', 'alert');
        toast.setAttribute('aria-live', 'assertive');

        toast.innerHTML = '<div class="d-flex"><div class="toast-body">' + message + '</div><button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Close"></button></div>';

        document.body.appendChild(toast);

        setTimeout(() => {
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

    // Helper function to go to specific slide
    function goToSlide(carouselId, slideIndex) {
        const carousel = document.getElementById(carouselId);
        if (carousel) {
            const bsCarousel = bootstrap.Carousel.getInstance(carousel);
            if (bsCarousel) {
                bsCarousel.to(slideIndex);
            }

            const previews = carousel.parentElement.querySelectorAll('.carousel-preview');
            previews.forEach((preview, index) => {
                preview.classList.toggle('active', index === slideIndex);
            });
        }
    }

    // Initialize carousels and handle slide changes
    function initializeCarousels() {
        const carousels = document.querySelectorAll('.carousel');
        carousels.forEach(carousel => {
            const bsCarousel = new bootstrap.Carousel(carousel, {
                interval: 3000,
                wrap: true
            });

            carousel.addEventListener('slide.bs.carousel', function (e) {
                const previews = carousel.parentElement.querySelectorAll('.carousel-preview');
                previews.forEach((preview, index) => {
                    preview.classList.toggle('active', index === e.to);
                });
            });
        });
    }

    // Initialize availability badge colors
    function initializeAvailabilityColors() {
        document.querySelectorAll('[data-availability-color]').forEach(el => {
            el.style.setProperty('--availability-color', el.dataset.availabilityColor);
        });
    }

    // Save search functionality
    function initializeSaveSearch() {
        const currentSearchParams = new URLSearchParams(window.location.search);
        const searchParamsObj = {};
        for (const [key, value] of currentSearchParams) {
            if (searchParamsObj[key]) {
                if (!Array.isArray(searchParamsObj[key])) {
                    searchParamsObj[key] = [searchParamsObj[key]];
                }
                searchParamsObj[key].push(value);
            } else {
                searchParamsObj[key] = value;
            }
        }

        const searchParamsInput = document.getElementById('searchParams');
        if (searchParamsInput) {
            searchParamsInput.value = JSON.stringify(searchParamsObj);
        }

        const searchNameInput = document.getElementById('searchName');
        if (searchNameInput) {
            searchNameInput.addEventListener('input', function() {
                const errorDiv = document.getElementById('searchNameError');
                if (errorDiv && errorDiv.textContent) {
                    errorDiv.textContent = '';
                    this.classList.remove('is-invalid');
                }
            });
        }

        const saveSearchForm = document.getElementById('saveSearchForm');
        if (saveSearchForm) {
            saveSearchForm.addEventListener('submit', function(e) {
                e.preventDefault();

                const formData = new FormData(this);
                const searchName = formData.get('name');

                if (!searchName || !searchName.trim()) {
                    const errorDiv = document.getElementById('searchNameError');
                    const searchNameInputEl = document.getElementById('searchName');
                    errorDiv.textContent = trans('transValidSearchName', 'Please enter a valid search name.');
                    searchNameInputEl.classList.add('is-invalid');
                    searchNameInputEl.focus();
                    return;
                }

                document.getElementById('searchNameError').textContent = '';
                document.getElementById('searchName').classList.remove('is-invalid');

                const payload = {
                    name: searchName.trim(),
                    email_alerts: formData.get('email_alerts') === 'on',
                    search_params: JSON.parse(formData.get('search_params'))
                };

                const saveSearchUrl = data.ajaxSaveSearchUrl || '/search/ajax/save/';

                fetch(saveSearchUrl, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': formData.get('csrfmiddlewaretoken')
                    },
                    body: JSON.stringify(payload)
                })
                .then(response => response.json())
                .then(responseData => {
                    if (responseData.success) {
                        const alertHtml = '<div class="alert alert-success alert-dismissible fade show" role="alert"><i class="bi bi-check-circle"></i> ' + responseData.message + '<button type="button" class="btn-close" data-bs-dismiss="alert"></button></div>';
                        const searchSummary = document.querySelector('.search-summary');
                        if (searchSummary) {
                            searchSummary.insertAdjacentHTML('afterbegin', alertHtml);
                        }

                        const modal = bootstrap.Modal.getInstance(document.getElementById('saveSearchModal'));
                        if (modal) {
                            modal.hide();
                        }

                        this.reset();
                        if (searchParamsInput) {
                            searchParamsInput.value = JSON.stringify(searchParamsObj);
                        }
                    } else {
                        const errorDiv = document.getElementById('searchNameError');
                        const searchNameInputEl = document.getElementById('searchName');

                        let errorMessage = trans('transErrorSavingSearch', 'Error saving search');
                        if (responseData.message) {
                            if (typeof responseData.message === 'string') {
                                errorMessage = responseData.message;
                            } else if (responseData.message.name && responseData.message.name[0]) {
                                errorMessage = responseData.message.name[0];
                            }
                        }

                        errorDiv.textContent = errorMessage;
                        searchNameInputEl.classList.add('is-invalid');
                        searchNameInputEl.focus();
                    }
                })
                .catch(error => {
                    console.error('Error:', error);
                    const errorDiv = document.getElementById('searchNameError');
                    const searchNameInputEl = document.getElementById('searchName');
                    errorDiv.textContent = trans('transErrorSavingSearch', 'Error saving search');
                    searchNameInputEl.classList.add('is-invalid');
                    searchNameInputEl.focus();
                });
            });
        }
    }

    // Event delegation for data-action attributes
    document.addEventListener('click', function(e) {
        const actionEl = e.target.closest('[data-action]');
        if (!actionEl) return;

        const action = actionEl.dataset.action;

        if (action === 'toggle-section') {
            toggleSection(actionEl);
        } else if (action === 'toggle-filters') {
            toggleFilters();
        } else if (action === 'go-to-slide') {
            const carouselId = actionEl.dataset.carouselId;
            const slideIndex = parseInt(actionEl.dataset.slideIndex, 10);
            if (carouselId && !isNaN(slideIndex)) {
                goToSlide(carouselId, slideIndex);
            }
        } else if (action === 'toggle-favorite') {
            const listingId = parseInt(actionEl.dataset.listingId, 10);
            if (!isNaN(listingId)) {
                toggleFavorite(listingId, actionEl);
            }
        } else if (action === 'compare-listing') {
            const listingId = parseInt(actionEl.dataset.listingId, 10);
            if (!isNaN(listingId)) {
                compareListing(listingId);
            }
        } else if (action === 'share-listing') {
            const listingId = parseInt(actionEl.dataset.listingId, 10);
            if (!isNaN(listingId)) {
                shareListing(listingId);
            }
        } else if (action === 'compare-selected') {
            compareSelected();
        } else if (action === 'clear-compare') {
            clearCompare();
        }
    });

    // Form submission handler
    const searchForm = document.getElementById('searchForm');
    if (searchForm) {
        searchForm.addEventListener('submit', function() {
            document.querySelectorAll('.filter-section').forEach(section => {
                const header = section.querySelector('h6');
                const content = section.querySelector('.filter-content');
                const sectionName = header.querySelector('span').textContent.trim();
                const isOpen = !content.classList.contains('collapsed');
                saveSectionState(sectionName, isOpen);
            });
        });
    }

    // Initialize everything on DOM ready
    document.addEventListener('DOMContentLoaded', function() {
        initializeSections();
        initializeFilters();
        initializeCarousels();
        initializeAvailabilityColors();
        updateComparePanel();
        initializeSaveSearch();
    });
})();
