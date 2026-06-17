document.addEventListener('DOMContentLoaded', () => {
    // 1. Navigation Active Class Routing
    const currentPath = window.location.pathname;
    
    // Clear active classes
    document.querySelectorAll('.nav-item').forEach(item => item.classList.remove('active'));
    
    if (currentPath === '/' || currentPath === '') {
        document.getElementById('nav-home').classList.add('active');
    } else if (currentPath.includes('/dashboard')) {
        document.getElementById('nav-dashboard').classList.add('active');
    } else if (currentPath.includes('/components')) {
        document.getElementById('nav-components').classList.add('active');
    } else if (currentPath.includes('/process')) {
        document.getElementById('nav-process').classList.add('active');
    } else if (currentPath.includes('/about')) {
        document.getElementById('nav-about').classList.add('active');
    }

    // 2. Dark/Light Theme Switching
    const themeToggleBtn = document.getElementById('theme-toggle');
    if (themeToggleBtn) {
        const storedTheme = localStorage.getItem('theme') || 'light';
        document.body.setAttribute('data-theme', storedTheme);
        updateThemeIcon(storedTheme);
        
        themeToggleBtn.addEventListener('click', () => {
            const currentTheme = document.body.getAttribute('data-theme') || 'light';
            const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
            document.body.setAttribute('data-theme', newTheme);
            localStorage.setItem('theme', newTheme);
            updateThemeIcon(newTheme);
        });
    }
    
    function updateThemeIcon(theme) {
        if (!themeToggleBtn) return;
        const icon = themeToggleBtn.querySelector('i');
        if (theme === 'dark') {
            icon.className = 'fa-solid fa-sun';
        } else {
            icon.className = 'fa-solid fa-moon';
        }
    }
});
