document.addEventListener('DOMContentLoaded', function() {
    const agencyInput = document.getElementById('id_agency_name');
    const confirmSection = document.getElementById('agency-confirm-section');
    const confirmCheckbox = document.getElementById('id_confirm_new_agency_checkbox');
    const confirmHidden = document.getElementById('id_confirm_new_agency');
    const confirmLabel = document.getElementById('agency-confirm-label');
    const datalist = document.getElementById('agency-list');

    if (!agencyInput) return;

    function getDatalistValues() {
        if (!datalist) return [];
        return Array.from(datalist.querySelectorAll('option')).map(function(opt) {
            return opt.value.trim().toLowerCase();
        });
    }

    function checkAgency() {
        var value = agencyInput.value.trim();
        var values = getDatalistValues();

        if (!value || values.indexOf(value.toLowerCase()) !== -1) {
            // Existing agency or empty — hide confirmation
            if (confirmSection) confirmSection.classList.add('d-none');
            if (confirmHidden) confirmHidden.value = '';
            if (confirmCheckbox) confirmCheckbox.checked = false;
        } else {
            // New agency — show confirmation
            if (confirmSection) confirmSection.classList.remove('d-none');
            if (confirmLabel) {
                confirmLabel.textContent = 'Create new agency: "' + value + '"';
            }
        }
    }

    agencyInput.addEventListener('input', checkAgency);
    agencyInput.addEventListener('change', checkAgency);

    if (confirmCheckbox && confirmHidden) {
        confirmCheckbox.addEventListener('change', function() {
            confirmHidden.value = confirmCheckbox.checked ? 'true' : '';
        });
    }

    // Run once on load in case of prefilled values or validation re-render
    checkAgency();
});
