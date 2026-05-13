document.addEventListener('DOMContentLoaded', function() {
    document.addEventListener('click', function(e) {
        const actionEl = e.target.closest('[data-action]');
        if (!actionEl) return;
        const action = actionEl.dataset.action;
        if (action === 'open-window') {
            const url = actionEl.dataset.url;
            window.open(url, '_blank');
        }
    });
});
