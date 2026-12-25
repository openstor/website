// Language switching for the documentation site.
//
// The page declares its current language and, only when a real translation
// exists, the alternate language and URL on the <html> element. On a reader's
// first visit (no saved choice) we follow the browser/OS language: Chinese
// systems go to the Chinese documentation, everything else stays on English.
// Clicking the header switch saves the explicit choice and stops automatic
// switching from overriding it later.
(function () {
    var STORAGE_KEY = 'openstor-language';
    var root = document.documentElement;
    var current = root.getAttribute('data-lang') || 'en';
    var alternate = root.getAttribute('data-alternate-lang') || '';
    var alternateUrl = root.getAttribute('data-alternate-url') || '';

    function readPreference() {
        try {
            return window.localStorage.getItem(STORAGE_KEY);
        } catch (error) {
            return null;
        }
    }

    function savePreference(value) {
        try {
            window.localStorage.setItem(STORAGE_KEY, value);
        } catch (error) {
            // Storage can be unavailable in private browsing; the switch still works.
        }
    }

    function detectLanguage() {
        var languages = navigator.languages && navigator.languages.length
            ? navigator.languages
            : [navigator.language || ''];
        for (var i = 0; i < languages.length; i++) {
            var language = String(languages[i] || '').toLowerCase();
            if (language.indexOf('zh') === 0) {
                return 'zh';
            }
            if (language.indexOf('en') === 0) {
                return 'en';
            }
        }
        return 'en';
    }

    if (!readPreference() && alternate && alternateUrl && detectLanguage() === alternate && alternate !== current) {
        window.location.replace(alternateUrl);
        return;
    }

    document.addEventListener('click', function (event) {
        var target = event.target;
        var link = target && target.closest ? target.closest('.lang-switch a[data-lang]') : null;
        if (link) {
            savePreference(link.getAttribute('data-lang'));
        }
    });
})();
