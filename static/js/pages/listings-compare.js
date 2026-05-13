function toggleFavorite(listingId, button) {
    const icon = button.querySelector('i');
    const originalText = button.innerHTML.trim();
    const isAdding = !icon.classList.contains('bi-heart-fill');

    // Show loading state
    button.disabled = true;
    button.innerHTML = '<i class="bi bi-hourglass-split"></i> Processing...';

    fetch('/favorites/toggle/' + listingId + '/', {
        method: 'POST',
        headers: {
            'X-CSRFToken': getCookie('csrftoken'),
            'Content-Type': 'application/json'
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.is_favorited) {
            button.innerHTML = '<i class="bi bi-heart-fill text-danger"></i> Remove';
        } else {
            button.innerHTML = '<i class="bi bi-heart"></i> Favorite';
        }
    })
    .catch(error => {
        console.error('Error:', error);
        button.innerHTML = originalText;
    })
    .finally(() => {
        button.disabled = false;
    });
}

document.addEventListener('click', function(e) {
    const goBack = e.target.closest('[data-action="go-back"]');
    if (goBack) {
        e.preventDefault();
        history.back();
    }

    const toggleFavoriteBtn = e.target.closest('[data-action="toggle-favorite"]');
    if (toggleFavoriteBtn) {
        e.preventDefault();
        const listingId = toggleFavoriteBtn.dataset.listingId;
        if (listingId) {
            toggleFavorite(listingId, toggleFavoriteBtn);
        }
    }
});

// Apply dynamic background colors to availability badges
document.addEventListener('DOMContentLoaded', function() {
    document.querySelectorAll('.availability-badge[data-bg-color]').forEach(function(badge) {
        badge.style.backgroundColor = badge.dataset.bgColor;
    });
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
