document.addEventListener('DOMContentLoaded', function() {
    // Get current search parameters from URL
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

    // Set search parameters in the form
    const searchParamsInput = document.getElementById('searchParams');
    if (searchParamsInput) {
        searchParamsInput.value = JSON.stringify(searchParamsObj);
    }

    // Clear error when user starts typing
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

    // Save search form submission
    const saveSearchForm = document.getElementById('saveSearchForm');
    if (saveSearchForm) {
        saveSearchForm.addEventListener('submit', function(e) {
            e.preventDefault();

            const formData = new FormData(this);
            const searchName = formData.get('name');
            const errorDiv = document.getElementById('searchNameError');

            // Validate search name is not empty or whitespace only
            if (!searchName || !searchName.trim()) {
                const searchNameInput = document.getElementById('searchName');
                const validationMessage = document.getElementById('page-data')?.dataset.validationMessage || 'Please enter a valid search name.';
                if (errorDiv) errorDiv.textContent = validationMessage;
                searchNameInput.classList.add('is-invalid');
                searchNameInput.focus();
                return;
            }

            // Clear any previous error
            if (errorDiv) errorDiv.textContent = '';
            document.getElementById('searchName').classList.remove('is-invalid');

            const data = {
                name: searchName.trim(),
                email_alerts: formData.get('email_alerts') === 'on',
                search_params: JSON.parse(formData.get('search_params'))
            };

            const saveUrl = document.getElementById('page-data')?.dataset.saveSearchUrl || '/search/ajax/save/';

            fetch(saveUrl, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': formData.get('csrfmiddlewaretoken')
                },
                body: JSON.stringify(data)
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    const modal = bootstrap.Modal.getInstance(document.getElementById('saveSearchModal'));
                    modal.hide();
                    location.reload();
                } else {
                    let errorMessage = 'Error saving search';
                    if (data.message) {
                        if (typeof data.message === 'string') {
                            errorMessage = data.message;
                        } else if (data.message.name && data.message.name[0]) {
                            errorMessage = data.message.name[0];
                        }
                    }
                    if (errorDiv) errorDiv.textContent = errorMessage;
                    document.getElementById('searchName').classList.add('is-invalid');
                    document.getElementById('searchName').focus();
                }
            })
            .catch(error => {
                console.error('Error:', error);
                if (errorDiv) errorDiv.textContent = 'Error saving search';
                document.getElementById('searchName').classList.add('is-invalid');
                document.getElementById('searchName').focus();
            });
        });
    }

    // Confirm delete button
    const confirmDeleteBtn = document.getElementById('confirmDelete');
    if (confirmDeleteBtn) {
        confirmDeleteBtn.addEventListener('click', function() {
            if (deleteSearchId) {
                fetch('/search/saved/' + deleteSearchId + '/delete/', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': getCookie('csrftoken')
                    }
                })
                .then(response => {
                    if (response.ok) {
                        const modal = bootstrap.Modal.getInstance(document.getElementById('deleteModal'));
                        modal.hide();
                        location.reload();
                    } else {
                        alert('Error deleting search');
                    }
                })
                .catch(error => {
                    console.error('Error:', error);
                    alert('Error deleting search');
                });
            }
        });
    }
});

// Event delegation for data-action elements
document.addEventListener('change', function(e) {
    const el = e.target.closest('[data-action="toggle-alerts"]');
    if (el) {
        const searchId = el.dataset.searchId;
        if (searchId) {
            toggleAlerts(searchId);
        }
    }
});

document.addEventListener('click', function(e) {
    const el = e.target.closest('[data-action="delete-search"]');
    if (el) {
        const searchId = el.dataset.searchId;
        if (searchId) {
            deleteSearch(searchId);
        }
    }
});

// Toggle email alerts
function toggleAlerts(searchId) {
    fetch('/search/ajax/alerts/' + searchId + '/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCookie('csrftoken')
        }
    })
    .then(response => response.json())
    .then(data => {
        if (!data.success) {
            alert(data.message || 'Error updating alerts');
            const checkbox = document.getElementById('alerts_' + searchId);
            if (checkbox) checkbox.checked = !checkbox.checked;
        }
    })
    .catch(error => {
        console.error('Error:', error);
        alert('Error updating alerts');
        const checkbox = document.getElementById('alerts_' + searchId);
        if (checkbox) checkbox.checked = !checkbox.checked;
    });
}

// Delete search
let deleteSearchId = null;
function deleteSearch(searchId) {
    deleteSearchId = searchId;
    const modal = new bootstrap.Modal(document.getElementById('deleteModal'));
    modal.show();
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
