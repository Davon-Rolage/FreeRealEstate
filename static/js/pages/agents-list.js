document.addEventListener('DOMContentLoaded', function() {
    // Sort functionality
    const sortSelect = document.getElementById('sortSelect');
    if (sortSelect) {
        sortSelect.addEventListener('change', function() {
            const url = new URL(window.location);
            url.searchParams.set('sort', this.value);
            window.location = url.toString();
        });
    }

    // Filter form enhancements
    const filterSelects = document.querySelectorAll('form select');
    filterSelects.forEach(select => {
        if (select.name !== 'sort') {
            select.addEventListener('change', function() {
                // Uncomment to auto-submit on change
                // this.form.submit();
            });
        }
    });

    // Contact agent via event delegation
    document.addEventListener('click', function(e) {
        const actionEl = e.target.closest('[data-action]');
        if (!actionEl) return;
        const action = actionEl.dataset.action;
        if (action === 'contact-agent') {
            const agentId = actionEl.dataset.agentId;
            const composeUrl = document.getElementById('page-data')?.dataset.composeUrl || '/messages/compose/';
            window.location.href = composeUrl + '?recipient=' + agentId;
        }
    });
});
