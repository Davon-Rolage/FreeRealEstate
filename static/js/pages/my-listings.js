document.addEventListener('DOMContentLoaded', function() {
    // Find success messages and fade them out after 3 seconds
    const successAlerts = document.querySelectorAll('.alert-success');
    successAlerts.forEach(function(alert) {
        if (alert.textContent.includes('deleted successfully')) {
            setTimeout(function() {
                alert.classList.add('message-fade-out');
                setTimeout(function() {
                    alert.remove();
                }, 500);
            }, 3000);
        }
    });
});
