document.addEventListener('DOMContentLoaded', function() {
    // Add form classes to all form elements
    const formElements = document.querySelectorAll('input, select, textarea');
    formElements.forEach(element => {
        if (!element.classList.contains('form-control')) {
            element.classList.add('form-control');
        }
    });
});
