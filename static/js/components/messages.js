document.addEventListener('DOMContentLoaded', function() {
    // Trigger fade-in animation for all alerts
    setTimeout(function() {
        const alerts = document.querySelectorAll('.messages-overlay .alert');
        alerts.forEach(function(alert) {
            alert.classList.add('show');
        });
    }, 100);

    // Auto-dismiss success alerts after 3 seconds
    const successAlerts = document.querySelectorAll('.alert-success');
    successAlerts.forEach(function(alert) {
        setTimeout(function() {
            alert.classList.add('message-fade-out');
            setTimeout(function() {
                if (alert.parentNode) {
                    alert.parentNode.removeChild(alert);
                }
            }, 500);
        }, 3000);
    });
});
