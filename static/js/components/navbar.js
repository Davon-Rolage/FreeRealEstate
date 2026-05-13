// Fix navbar closing issue on mobile
document.addEventListener('DOMContentLoaded', function() {
    const navbarToggler = document.querySelector('.navbar-toggler');
    const navbarCollapse = document.querySelector('.navbar-collapse');
    
    if (navbarToggler && navbarCollapse) {
        // Prevent navbar from reopening when clicking outside
        navbarCollapse.addEventListener('click', function(e) {
            // Don't prevent clicks on dropdown toggles and items
            if (!e.target.closest('.dropdown-toggle') && 
                !e.target.closest('.dropdown-menu') &&
                !e.target.closest('.nav-link')) {
                e.stopPropagation();
            }
        });
        
        // Ensure proper toggle behavior
        navbarToggler.addEventListener('click', function(e) {
            e.stopPropagation();
        });
    }
});
