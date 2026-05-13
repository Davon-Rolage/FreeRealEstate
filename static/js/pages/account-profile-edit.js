document.addEventListener('DOMContentLoaded', function() {
    // Preview avatar via event delegation
    document.addEventListener('change', function(e) {
        const actionEl = e.target.closest('[data-action]');
        if (!actionEl) return;
        const action = actionEl.dataset.action;
        if (action === 'preview-avatar') {
            const file = actionEl.files[0];
            if (file) {
                const reader = new FileReader();
                reader.onload = function(e) {
                    const avatarPreview = document.getElementById('avatarPreview');
                    if (avatarPreview.tagName === 'IMG') {
                        avatarPreview.src = e.target.result;
                    } else {
                        // Replace the placeholder div with an img
                        const img = document.createElement('img');
                        img.id = 'avatarPreview';
                        img.className = 'profile-avatar';
                        img.src = e.target.result;
                        const altText = document.getElementById('page-data')?.dataset.username || 'User';
                        img.alt = altText;
                        avatarPreview.parentNode.replaceChild(img, avatarPreview);
                    }
                }
                reader.readAsDataURL(file);
            }
        }
    });
});
