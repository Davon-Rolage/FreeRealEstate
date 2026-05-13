document.addEventListener('DOMContentLoaded', function() {
    document.querySelectorAll('.hijack-submit-btn').forEach(function(btn) {
        btn.addEventListener('click', function(e) {
            const line1 = btn.dataset.confirmLine1 || '';
            const line2 = btn.dataset.confirmLine2 || '';
            const message = line1 + (line2 ? '\n' + line2 : '');
            if (!confirm(message)) {
                e.preventDefault();
            }
        });
    });
});
