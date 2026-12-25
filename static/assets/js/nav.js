// Mobile navigation toggle for the sticky header.
window.toggleHeaderMenu = function() {
    var nav = document.getElementById('site-nav');
    if (!nav) return;
    var open = nav.classList.toggle('is-open');
    var button = document.querySelector('.site-nav-toggle');
    if (button) {
        button.setAttribute('aria-expanded', open ? 'true' : 'false');
        button.classList.toggle('is-open', open);
    }
};

document.addEventListener('DOMContentLoaded', function() {
    document.addEventListener('click', function(event) {
        var openDetails = document.querySelectorAll('.site-header details[open]');
        openDetails.forEach(function(details) {
            if (!details.contains(event.target)) {
                details.removeAttribute('open');
            }
        });
    });

    document.addEventListener('keydown', function(event) {
        if (event.key !== 'Escape') return;
        var openDetails = document.querySelectorAll('.site-header details[open]');
        if (openDetails.length) {
            openDetails.forEach(function(details) {
                details.removeAttribute('open');
                var summary = details.querySelector('summary');
                if (summary) summary.focus();
            });
            return;
        }
        var nav = document.getElementById('site-nav');
        var toggle = document.querySelector('.site-nav-toggle');
        if (nav && nav.classList.contains('is-open')) {
            nav.classList.remove('is-open');
            if (toggle) {
                toggle.setAttribute('aria-expanded', 'false');
                toggle.classList.remove('is-open');
                toggle.focus();
            }
        }
    });

    var nav = document.getElementById('site-nav');
    var button = document.querySelector('.site-nav-toggle');
    if (button && nav) {
        button.setAttribute('aria-controls', 'site-nav');
        button.setAttribute('aria-expanded', 'false');
    }
});
