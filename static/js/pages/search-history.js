// Event delegation for data-action buttons
document.addEventListener('click', function(e) {
    const el = e.target.closest('[data-action]');
    if (!el) return;

    const action = el.dataset.action;
    if (action === 'clear-history') {
        e.preventDefault();
        clearHistory();
    } else if (action === 'save-as-search') {
        e.preventDefault();
        const historyId = el.dataset.historyId;
        if (historyId) {
            saveAsSearch(historyId);
        }
    } else if (action === 'delete-history-item') {
        e.preventDefault();
        const historyId = el.dataset.historyId;
        if (historyId) {
            deleteHistoryItem(historyId);
        }
    }
});

// Clear all history
function clearHistory() {
    const confirmMessage = document.getElementById('page-data')?.dataset.confirmClear || 'Are you sure you want to clear all search history?';
    if (confirm(confirmMessage)) {
        fetch('/search/clear-history/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCookie('csrftoken')
            }
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                location.reload();
            } else {
                alert(data.message || 'Error clearing history');
            }
        })
        .catch(error => {
            console.error('Error:', error);
            alert('Error clearing history');
        });
    }
}

// Delete single history item
function deleteHistoryItem(historyId) {
    const confirmMessage = document.getElementById('page-data')?.dataset.confirmDelete || 'Are you sure you want to delete this search from history?';
    if (confirm(confirmMessage)) {
        fetch('/search/delete-history/' + historyId + '/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCookie('csrftoken')
            }
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                location.reload();
            } else {
                alert(data.message || 'Error deleting item');
            }
        })
        .catch(error => {
            console.error('Error:', error);
            alert('Error deleting item');
        });
    }
}

// Save search from history
let currentSearchParams = {};
function saveAsSearch(historyId) {
    // Get search parameters from the row
    const row = document.querySelector('tr[data-history-id="' + historyId + '"]');
    if (row) {
        const searchParamsElement = row.querySelector('.search-summary');
    }

    currentSearchParams = {};

    document.getElementById('searchId').value = historyId;
    document.getElementById('searchParams').value = JSON.stringify(currentSearchParams);

    const modal = new bootstrap.Modal(document.getElementById('saveSearchModal'));
    modal.show();
}

// Save search form submission
document.addEventListener('DOMContentLoaded', function() {
    const saveSearchForm = document.getElementById('saveSearchForm');
    if (saveSearchForm) {
        saveSearchForm.addEventListener('submit', function(e) {
            e.preventDefault();

            const formData = new FormData(this);
            const data = {
                name: formData.get('name'),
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

                    const container = document.querySelector('.container');
                    if (container) {
                        const alertDiv = document.createElement('div');
                        alertDiv.className = 'alert alert-success alert-dismissible fade show';
                        alertDiv.setAttribute('role', 'alert');
                        alertDiv.innerHTML = '<i class="bi bi-check-circle"></i> ' + data.message +
                            '<button type="button" class="btn-close" data-bs-dismiss="alert"></button>';
                        container.insertBefore(alertDiv, container.firstChild);
                    }
                } else {
                    alert(data.message || 'Error saving search');
                }
            })
            .catch(error => {
                console.error('Error:', error);
                alert('Error saving search');
            });
        });
    }
});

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
