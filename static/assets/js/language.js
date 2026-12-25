// Data-driven browser language detection and top suggestion banner.
//
// Supported languages, BCP-47 match patterns, target URLs, and localized prompt
// copy are injected by the template from _data/nav.yml inside the
// #openstor-i18n JSON script. No language codes or strings are hardcoded here.
(function () {
    var PREFERENCE_KEY = 'openstor-language';
    var DISMISSED_KEY = 'openstor-language-banner-dismissed';
    var SVG_NS = 'http://www.w3.org/2000/svg';

    function readStorage(key) {
        try {
            return window.localStorage.getItem(key);
        } catch (error) {
            return null;
        }
    }

    function writeStorage(key, value) {
        try {
            window.localStorage.setItem(key, value);
        } catch (error) {
            // Storage can be unavailable in private browsing; controls still work.
        }
    }

    function readDismissed() {
        var raw = readStorage(DISMISSED_KEY);
        if (!raw) return [];
        try {
            var parsed = JSON.parse(raw);
            return Array.isArray(parsed) ? parsed : [];
        } catch (error) {
            return [raw];
        }
    }

    function isDismissed(code) {
        return readDismissed().indexOf(code) !== -1;
    }

    function addDismissed(code) {
        var list = readDismissed();
        if (list.indexOf(code) === -1) {
            list.push(code);
            writeStorage(DISMISSED_KEY, JSON.stringify(list));
        }
    }

    function removeDismissed(code) {
        var list = readDismissed().filter(function (item) {
            return item !== code;
        });
        writeStorage(DISMISSED_KEY, JSON.stringify(list));
    }

    function normalizeTag(tag) {
        return String(tag || '').trim().toLowerCase().replace(/_/g, '-');
    }

    function getBrowserLanguages() {
        if (navigator.languages && navigator.languages.length) {
            return Array.prototype.slice.call(navigator.languages);
        }
        return navigator.language ? [navigator.language] : [];
    }

    function getLanguagePatterns(lang) {
        if (Array.isArray(lang.matches) && lang.matches.length) {
            return lang.matches;
        }
        var fallback = [];
        if (lang.html_lang) fallback.push(lang.html_lang);
        if (lang.code) fallback.push(lang.code);
        return fallback;
    }

    // Match browser languages in user-preference order against supported
    // languages using BCP-47 prefix-segment matching. Among multiple matches
    // for the same browser tag, the most specific pattern wins.
    function matchSupportedLanguage(supportedLanguages, browserLanguages) {
        for (var i = 0; i < browserLanguages.length; i++) {
            var tag = normalizeTag(browserLanguages[i]);
            if (!tag) continue;

            var bestMatch = null;
            var bestScore = -1;

            for (var j = 0; j < supportedLanguages.length; j++) {
                var lang = supportedLanguages[j];
                var patterns = getLanguagePatterns(lang);
                for (var k = 0; k < patterns.length; k++) {
                    var pattern = normalizeTag(patterns[k]);
                    if (!pattern) continue;
                    if (tag === pattern || tag.indexOf(pattern + '-') === 0) {
                        if (pattern.length > bestScore) {
                            bestScore = pattern.length;
                            bestMatch = lang;
                        }
                    }
                }
            }

            if (bestMatch) {
                return bestMatch;
            }
        }
        return null;
    }

    function readConfig() {
        var el = document.getElementById('openstor-i18n');
        if (!el || !el.textContent) return null;
        try {
            return JSON.parse(el.textContent);
        } catch (error) {
            return null;
        }
    }

    function createSvgIcon(viewBox, paths, className) {
        var svg = document.createElementNS(SVG_NS, 'svg');
        svg.setAttribute('viewBox', viewBox);
        svg.setAttribute('fill', 'none');
        svg.setAttribute('stroke', 'currentColor');
        svg.setAttribute('stroke-width', '1.8');
        svg.setAttribute('aria-hidden', 'true');
        if (className) svg.setAttribute('class', className);
        for (var i = 0; i < paths.length; i++) {
            var path = document.createElementNS(SVG_NS, 'path');
            path.setAttribute('stroke-linecap', 'round');
            path.setAttribute('stroke-linejoin', 'round');
            path.setAttribute('d', paths[i]);
            svg.appendChild(path);
        }
        return svg;
    }

    function renderBanner(container, target) {
        var prompt = target.prompt;
        if (!prompt || !prompt.message || !prompt.action || !target.url) return;

        container.setAttribute('role', 'region');
        container.setAttribute('lang', target.html_lang || target.code);
        container.setAttribute('aria-label', target.label || target.code);
        container.textContent = '';

        var inner = document.createElement('div');
        inner.className = 'site-container lang-banner-inner';

        var content = document.createElement('div');
        content.className = 'lang-banner-content';

        var globe = createSvgIcon(
            '0 0 24 24',
            [
                'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18Z',
                'M3.6 9h16.8M3.6 15h16.8',
                'M12 3a14.5 14.5 0 0 1 0 18M12 3a14.5 14.5 0 0 0 0 18'
            ],
            'lang-banner-icon'
        );

        var message = document.createElement('span');
        message.className = 'lang-banner-message';
        message.textContent = prompt.message;

        var action = document.createElement('a');
        action.className = 'lang-banner-action';
        action.href = target.url;
        action.setAttribute('hreflang', target.html_lang || target.code);
        action.setAttribute('data-lang', target.code);
        action.textContent = prompt.action;

        var arrow = document.createElement('span');
        arrow.className = 'lang-banner-arrow';
        arrow.setAttribute('aria-hidden', 'true');
        arrow.textContent = '\u2192';
        action.appendChild(arrow);

        content.appendChild(globe);
        content.appendChild(message);
        content.appendChild(action);

        var closeBtn = document.createElement('button');
        closeBtn.type = 'button';
        closeBtn.className = 'lang-banner-close';
        if (prompt.dismiss) {
            closeBtn.setAttribute('aria-label', prompt.dismiss);
            closeBtn.title = prompt.dismiss;
        }
        closeBtn.appendChild(
            createSvgIcon(
                '0 0 20 20',
                ['M5 5l10 10M15 5L5 15'],
                'lang-banner-close-icon'
            )
        );
        closeBtn.addEventListener('click', function () {
            addDismissed(target.code);
            container.hidden = true;
            container.textContent = '';
        });

        inner.appendChild(content);
        inner.appendChild(closeBtn);
        container.appendChild(inner);
        container.hidden = false;
    }

    function init() {
        document.addEventListener('click', function (event) {
            var target = event.target;
            var link = target && target.closest
                ? target.closest('.lang-switch a[data-lang], .lang-banner a[data-lang]')
                : null;
            if (link) {
                var chosen = link.getAttribute('data-lang');
                if (chosen) {
                    writeStorage(PREFERENCE_KEY, chosen);
                    removeDismissed(chosen);
                }
            }
        });

        var config = readConfig();
        if (!config || !Array.isArray(config.languages) || !config.languages.length) {
            return;
        }

        var container = document.getElementById('lang-banner');
        if (!container) return;

        var matched = matchSupportedLanguage(config.languages, getBrowserLanguages());
        if (!matched || matched.code === config.current || !matched.url) {
            return;
        }

        var savedPreference = readStorage(PREFERENCE_KEY);
        if (savedPreference === config.current) {
            return;
        }
        if (isDismissed(matched.code)) {
            return;
        }
        if (savedPreference === matched.code && config.in_docs && !matched.exact) {
            return;
        }

        renderBanner(container, matched);
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
