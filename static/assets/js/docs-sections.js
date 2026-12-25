// Group each H2 section of a documentation article into a card, matching the
// layout of the reference documentation site. Content stays in the DOM and
// heading ids are untouched, so anchors keep working.
document.addEventListener('DOMContentLoaded', function() {
    var prose = document.querySelector('.docs-prose');
    if (!prose) return;

    var nodes = Array.prototype.slice.call(prose.childNodes);
    var fragment = document.createDocumentFragment();
    var intro = document.createElement('div');
    intro.className = 'docs-intro';
    var currentCard = null;

    nodes.forEach(function(node) {
        if (node.nodeType === 1 && node.tagName === 'H2') {
            currentCard = document.createElement('section');
            currentCard.className = 'docs-section-card';
            currentCard.appendChild(node);
            fragment.appendChild(currentCard);
        } else if (currentCard) {
            currentCard.appendChild(node);
        } else {
            intro.appendChild(node);
        }
    });

    if (intro.children.length || intro.textContent.trim()) {
        fragment.insertBefore(intro, fragment.firstChild);
    }

    prose.innerHTML = '';
    prose.appendChild(fragment);

    prose.querySelectorAll('table').forEach(function(table) {
        if (table.parentElement && table.parentElement.classList.contains('docs-table-wrap')) return;
        var wrapper = document.createElement('div');
        wrapper.className = 'docs-table-wrap';
        table.parentNode.insertBefore(wrapper, table);
        wrapper.appendChild(table);
    });
});
