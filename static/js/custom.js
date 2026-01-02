// Custom JavaScript for Course Manager

document.addEventListener('DOMContentLoaded', function() {
    // Auto-dismiss alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert-dismissible');
    alerts.forEach(function(alert) {
        setTimeout(function() {
            const closeBtn = alert.querySelector('.btn-close');
            if (closeBtn) {
                closeBtn.click();
            }
        }, 5000);
    });

    // Confirm delete actions
    const deleteButtons = document.querySelectorAll('[data-confirm]');
    deleteButtons.forEach(function(button) {
        button.addEventListener('click', function(e) {
            const message = this.getAttribute('data-confirm') || 'Are you sure you want to delete this?';
            if (!confirm(message)) {
                e.preventDefault();
            }
        });
    });

    // Hotel nights toggle
    const hotelNeededInputs = document.querySelectorAll('input[name$="-hotel_needed"]');
    const hotelNightsSection = document.getElementById('hotel-nights-section');

    if (hotelNeededInputs.length && hotelNightsSection) {
        function toggleHotelNights() {
            const selected = document.querySelector('input[name$="-hotel_needed"]:checked');
            if (selected && selected.value === 'yes') {
                hotelNightsSection.style.display = 'block';
            } else {
                hotelNightsSection.style.display = 'none';
            }
        }

        hotelNeededInputs.forEach(function(input) {
            input.addEventListener('change', toggleHotelNights);
        });

        toggleHotelNights();
    }
});
