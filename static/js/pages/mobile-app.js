document.addEventListener('DOMContentLoaded', function() {
    const downloadBtn = document.querySelector('.download-btn-android');
    if (downloadBtn) {
        downloadBtn.addEventListener('click', function() {
            console.log('Mobile app download initiated');

            const message = downloadBtn.dataset.downloadMessage || 'Download started! Check your downloads folder.';

            setTimeout(() => {
                const alert = document.createElement('div');
                alert.className = 'alert alert-success alert-dismissible fade show position-fixed top-0 start-50 translate-middle-x mt-3 mobile-app-download-alert';
                alert.innerHTML =
                    '<i class="bi bi-check-circle me-2"></i>' +
                    message +
                    '<button type="button" class="btn-close" data-bs-dismiss="alert"></button>';
                document.body.appendChild(alert);

                setTimeout(() => {
                    alert.remove();
                }, 5000);
            }, 1000);
        });
    }
});
