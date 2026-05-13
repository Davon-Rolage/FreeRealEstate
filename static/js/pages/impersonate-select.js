document.addEventListener('DOMContentLoaded', function() {
    const confirmModal = document.getElementById('confirmImpersonateModal');
    if (confirmModal) {
        confirmModal.addEventListener('show.bs.modal', function(event) {
            const button = event.relatedTarget;
            const username = button.getAttribute('data-username');
            const userPk = button.getAttribute('data-user-pk');

            document.getElementById('impersonateUsername').textContent = username;
            document.getElementById('userPkInput').value = userPk;
        });
    }
});
