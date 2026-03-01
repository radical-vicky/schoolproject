// Main JavaScript file

$(document).ready(function() {
    // Auto-hide alerts after 5 seconds
    setTimeout(function() {
        $('.alert').fadeOut('slow');
    }, 5000);
    
    // Add active class to current nav item
    var currentUrl = window.location.pathname;
    $('.navbar-nav .nav-link').each(function() {
        var linkUrl = $(this).attr('href');
        if (currentUrl === linkUrl) {
            $(this).addClass('active');
        }
    });
});