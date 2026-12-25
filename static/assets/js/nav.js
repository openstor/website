// Global function for toggling header menu
window.toggleHeaderMenu = function() {
    const nav = document.querySelector('.header nav');
    if (nav) {
        nav.classList.toggle('active');
    }
};

// Fetch and display GitHub stars count
async function fetchGitHubStars() {
    try {
        const response = await fetch('https://api.github.com/repos/openstor/openstor');
        if (response.ok) {
            const data = await response.json();
            const starCount = data.stargazers_count;

            const githubButton = document.querySelector('.github-button');
            if (githubButton) {
                let starCountElement = githubButton.querySelector('.star-count');
                if (!starCountElement) {
                    starCountElement = document.createElement('span');
                    starCountElement.className = 'star-count';
                    starCountElement.style.cssText = `
                        background: #f1f5f9;
                        color: #64748b;
                        font-size: 12px;
                        padding: 2px 6px;
                        border-radius: 10px;
                        margin-left: 6px;
                        font-weight: 500;
                        white-space: nowrap;
                    `;
                    githubButton.appendChild(starCountElement);
                }

                const formattedCount = starCount >=100? (starCount / 1000).toFixed(1) + 'k' : starCount.toString();
                starCountElement.textContent = `${formattedCount} ★`;
            }
        }
    } catch (error) {
        console.log('Could not fetch GitHub stars:', error);
    }
}

// Set active menu item based on current URL
function setActiveMenuItem() {
    const nav = document.querySelector('.header nav');
    if (!nav) return;

    const currentPath = window.location.pathname;
    const menuItems = nav.querySelectorAll('a[role="menuitem"]');

    menuItems.forEach(item => {
        const itemPath = item.getAttribute('href');
        if (!itemPath || !itemPath.startsWith('/')) return;
        const normalizedItemPath = itemPath.replace(/\/$/, '');
        const normalizedCurrentPath = currentPath.replace(/\/$/, '');

        if (normalizedCurrentPath.startsWith(normalizedItemPath) && normalizedItemPath !== '') {
            item.classList.add('active');
        } else {
            item.classList.remove('active');
        }
    });
}

document.addEventListener('DOMContentLoaded', function() {
    setActiveMenuItem();
    fetchGitHubStars();
});
