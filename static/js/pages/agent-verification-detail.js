document.addEventListener('DOMContentLoaded', function() {
    const rejectRadio = document.getElementById('reject');
    const rejectionReasonGroup = document.getElementById('rejectionReasonGroup');

    if (rejectRadio) {
        rejectRadio.addEventListener('change', function() {
            if (this.checked) {
                rejectionReasonGroup.classList.remove('d-none');
                document.getElementById('rejection_reason').required = true;
                updateCardSelection('reject');
            }
        });
    }

    const approveRadio = document.getElementById('approve');
    if (approveRadio) {
        approveRadio.addEventListener('change', function() {
            if (this.checked) {
                rejectionReasonGroup.classList.add('d-none');
                document.getElementById('rejection_reason').required = false;
                updateCardSelection('approve');
            }
        });
    }

    // Select action via event delegation
    document.addEventListener('click', function(e) {
        const actionEl = e.target.closest('[data-action]');
        if (!actionEl) return;
        const action = actionEl.dataset.action;
        if (action === 'select-action') {
            const actionValue = actionEl.dataset.actionValue;
            document.getElementById(actionValue).checked = true;
            document.getElementById(actionValue).dispatchEvent(new Event('change'));
        }
        if (action === 'open-window') {
            const url = actionEl.dataset.url;
            window.open(url, '_blank');
        }
    });
});

function updateCardSelection(action) {
    const approveCard = document.querySelector('.action-card[data-action="approve"]');
    const rejectCard = document.querySelector('.action-card[data-action="reject"]');
    const approveIcon = approveCard ? approveCard.querySelector('.bi-check-circle, .bi-check-circle-fill') : null;
    const rejectIcon = rejectCard ? rejectCard.querySelector('.bi-x-circle, .bi-x-circle-fill') : null;
    const approveText = approveCard ? approveCard.querySelector('strong') : null;
    const rejectText = rejectCard ? rejectCard.querySelector('strong') : null;

    if (action === 'approve') {
        // Approve: green highlight
        if (approveCard) {
            approveCard.classList.remove('border-secondary');
            approveCard.classList.add('border-success');
        }
        if (approveIcon) {
            approveIcon.classList.remove('bi-check-circle', 'text-secondary');
            approveIcon.classList.add('bi-check-circle-fill', 'text-success');
        }
        if (approveText) {
            approveText.classList.remove('text-secondary');
            approveText.classList.add('text-success');
        }
        // Reject: neutral
        if (rejectCard) {
            rejectCard.classList.remove('border-danger');
            rejectCard.classList.add('border-secondary');
        }
        if (rejectIcon) {
            rejectIcon.classList.remove('bi-x-circle-fill', 'text-danger');
            rejectIcon.classList.add('bi-x-circle', 'text-secondary');
        }
        if (rejectText) {
            rejectText.classList.remove('text-danger');
            rejectText.classList.add('text-secondary');
        }
    } else {
        // Reject: red highlight
        if (rejectCard) {
            rejectCard.classList.remove('border-secondary');
            rejectCard.classList.add('border-danger');
        }
        if (rejectIcon) {
            rejectIcon.classList.remove('bi-x-circle', 'text-secondary');
            rejectIcon.classList.add('bi-x-circle-fill', 'text-danger');
        }
        if (rejectText) {
            rejectText.classList.remove('text-secondary');
            rejectText.classList.add('text-danger');
        }
        // Approve: neutral
        if (approveCard) {
            approveCard.classList.remove('border-success');
            approveCard.classList.add('border-secondary');
        }
        if (approveIcon) {
            approveIcon.classList.remove('bi-check-circle-fill', 'text-success');
            approveIcon.classList.add('bi-check-circle', 'text-secondary');
        }
        if (approveText) {
            approveText.classList.remove('text-success');
            approveText.classList.add('text-secondary');
        }
    }
}
