document.addEventListener('DOMContentLoaded', function() {
    const stars = document.querySelectorAll('.star-rating');
    const ratingInput = document.querySelector('input[name="rating"]:checked');

    // Set initial rating if pre-selected
    if (ratingInput) {
        updateStars(ratingInput.value);
    }

    // Handle star clicks
    stars.forEach(star => {
        star.addEventListener('click', function() {
            const rating = this.id.replace('star', '');
            updateStars(rating);
        });

        star.addEventListener('mouseenter', function() {
            const rating = this.id.replace('star', '');
            highlightStars(rating);
        });
    });

    // Reset stars on mouse leave
    const ratingContainer = document.querySelector('.rating-input');
    if (ratingContainer) {
        ratingContainer.addEventListener('mouseleave', function() {
            const checkedRating = document.querySelector('input[name="rating"]:checked');
            if (checkedRating) {
                updateStars(checkedRating.value);
            } else {
                resetStars();
            }
        });
    }

    function updateStars(rating) {
        stars.forEach((star, index) => {
            const starValue = 5 - index;
            if (starValue <= rating) {
                star.classList.add('star-active');
                star.classList.remove('star-inactive');
            } else {
                star.classList.add('star-inactive');
                star.classList.remove('star-active');
            }
        });
    }

    function highlightStars(rating) {
        stars.forEach((star, index) => {
            const starValue = 5 - index;
            if (starValue <= rating) {
                star.classList.add('star-active');
                star.classList.remove('star-inactive');
            } else {
                star.classList.add('star-inactive');
                star.classList.remove('star-active');
            }
        });
    }

    function resetStars() {
        stars.forEach(star => {
            star.classList.add('star-inactive');
            star.classList.remove('star-active');
        });
    }
});
