// Shared functionality for sort and layout across the platform

// Sort functionality - works with both onchange handlers
function sortResults(sortValue) {
    const url = new URL(window.location);
    url.searchParams.set('sort', sortValue);
    window.location = url.toString();
}

// Alternative sort handler for direct event listeners
function handleSortChange(event) {
    const url = new URL(window.location);
    url.searchParams.set('sort', event.target.value);
    window.location = url.toString();
}

// Layout switching functionality
function setLayout(layoutType) {
    // Hide all views - remove display-none class and set style
    document.querySelectorAll('.view-container').forEach(view => {
        view.classList.add('display-none');
        view.style.display = 'none';
    });
    
    // Remove active class from all buttons
    const allButtons = ['cardViewBtn', 'listViewBtn', 'gridViewBtn', 'tableViewBtn'];
    allButtons.forEach(btnId => {
        const btn = document.getElementById(btnId);
        if (btn) btn.classList.remove('active');
    });
    
    // Show selected view and activate button
    const viewMap = {
        'card': { viewId: 'cardView', btnId: 'cardViewBtn' },
        'list': { viewId: 'listView', btnId: 'listViewBtn' },
        'grid': { viewId: 'gridView', btnId: 'gridViewBtn' },
        'table': { viewId: 'tableView', btnId: 'tableViewBtn' }
    };
    
    const config = viewMap[layoutType];
    if (config) {
        const view = document.getElementById(config.viewId);
        const btn = document.getElementById(config.btnId);
        if (view) {
            view.classList.remove('display-none');
            view.style.display = 'block';
        }
        if (btn) {
            btn.classList.add('active');
        }
    }
    
    // Save preference to localStorage
    localStorage.setItem('preferredLayout', layoutType);
}

// Load saved layout preference
function loadLayoutPreference() {
    const savedLayout = localStorage.getItem('preferredLayout');
    // Default to card view if no preference saved
    const layoutToLoad = savedLayout || 'card';
    setLayout(layoutToLoad);
}

// Initialize sort select with event listener
function initializeSortSelect() {
    const sortSelect = document.getElementById('sortSelect');
    if (sortSelect && !sortSelect.hasAttribute('onchange')) {
        sortSelect.addEventListener('change', handleSortChange);
    }
}

// Initialize on DOM ready
document.addEventListener('DOMContentLoaded', function() {
    initializeSortSelect();
    loadLayoutPreference();
});
