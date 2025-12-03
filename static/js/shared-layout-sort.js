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
    // Hide all views
    document.querySelectorAll('.view-container').forEach(view => {
        view.style.display = 'none';
    });
    
    // Remove active class from all buttons
    const allButtons = ['#cardViewBtn', '#listViewBtn', '#gridViewBtn', '#tableViewBtn'];
    allButtons.forEach(btnId => {
        const btn = document.getElementById(btnId.replace('#', ''));
        if (btn) btn.classList.remove('active');
    });
    
    // Show selected view and activate button
    switch(layoutType) {
        case 'card':
            const cardView = document.getElementById('cardView');
            if (cardView) {
                cardView.style.display = 'block';
                const cardBtn = document.getElementById('cardViewBtn');
                if (cardBtn) cardBtn.classList.add('active');
            }
            break;
        case 'list':
            const listView = document.getElementById('listView');
            if (listView) {
                listView.style.display = 'block';
                const listBtn = document.getElementById('listViewBtn');
                if (listBtn) listBtn.classList.add('active');
            }
            break;
        case 'grid':
            const gridView = document.getElementById('gridView');
            if (gridView) {
                gridView.style.display = 'block';
                const gridBtn = document.getElementById('gridViewBtn');
                if (gridBtn) gridBtn.classList.add('active');
            }
            break;
        case 'table':
            const tableView = document.getElementById('tableView');
            if (tableView) {
                tableView.style.display = 'block';
                const tableBtn = document.getElementById('tableViewBtn');
                if (tableBtn) tableBtn.classList.add('active');
            }
            break;
    }
    
    // Save preference to localStorage
    localStorage.setItem('preferredLayout', layoutType);
}

// Load saved layout preference
function loadLayoutPreference() {
    // Hide all views first
    document.querySelectorAll('.view-container').forEach(view => {
        view.style.display = 'none';
    });
    
    // Remove active class from all buttons
    const allButtons = ['#cardViewBtn', '#listViewBtn', '#gridViewBtn', '#tableViewBtn'];
    allButtons.forEach(btnId => {
        const btn = document.getElementById(btnId.replace('#', ''));
        if (btn) btn.classList.remove('active');
    });
    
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
