// NutriMate — shared front-end behaviour (theme, toasts, mobile sidebar)

const NUTRIMATE_THEME_KEY = 'nutrimate-theme';
const MOON_ICON = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"></path></svg>';
const SUN_ICON = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4"></circle><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41"></path></svg>';

function applyTheme(theme) {
    document.documentElement.setAttribute('data-theme', theme);
    document.querySelectorAll('[data-theme-label]').forEach(function (el) {
        el.textContent = theme === 'dark' ? 'Light' : 'Dark';
    });
    document.querySelectorAll('[data-theme-icon]').forEach(function (el) {
        el.innerHTML = theme === 'dark' ? SUN_ICON : MOON_ICON;
    });
}

(function initTheme() {
    const saved = localStorage.getItem(NUTRIMATE_THEME_KEY);
    document.documentElement.setAttribute('data-theme', saved || 'light');
})();

document.addEventListener('DOMContentLoaded', function () {
    applyTheme(document.documentElement.getAttribute('data-theme') || 'light');
    initPasswordToggles();
    initFlashToasts();
});

function initPasswordToggles() {
    document.querySelectorAll('[data-password-toggle]').forEach(function (btn) {
        if (btn.dataset.passwordToggleBound === 'true') return;
        btn.dataset.passwordToggleBound = 'true';
        btn.addEventListener('click', function () {
            const wrap = btn.closest('.password-field-wrap');
            if (!wrap) return;
            const input = wrap.querySelector('input');
            if (!input) return;
            const show = input.type === 'password';
            input.type = show ? 'text' : 'password';
            btn.innerHTML = show
                ? '<i class="bi bi-eye-slash"></i>'
                : '<i class="bi bi-eye"></i>';
            btn.setAttribute('aria-label', show ? 'Hide password' : 'Show password');
        });
    });
}

function initFlashToasts() {
    document.querySelectorAll('.alert[role="alert"]').forEach(function (el) {
        const text = el.textContent.trim();
        if (!text) return;
        let type = 'info';
        if (el.classList.contains('alert-danger')) type = 'error';
        else if (el.classList.contains('alert-success')) type = 'success';
        else if (el.classList.contains('alert-warning')) type = 'warning';
        showToast(text, type);
    });
}

function toggleDarkMode() {
    const current = document.documentElement.getAttribute('data-theme') || 'light';
    const next = current === 'dark' ? 'light' : 'dark';
    localStorage.setItem(NUTRIMATE_THEME_KEY, next);
    applyTheme(next);
}

function toggleSidebar() {
    const sidebar = document.getElementById('appSidebar');
    const backdrop = document.getElementById('sidebarBackdrop');
    if (!sidebar) return;
    sidebar.classList.toggle('open');
    if (backdrop) backdrop.classList.toggle('open');
}

function closeSidebar() {
    const sidebar = document.getElementById('appSidebar');
    const backdrop = document.getElementById('sidebarBackdrop');
    if (sidebar) sidebar.classList.remove('open');
    if (backdrop) backdrop.classList.remove('open');
}

function showToast(message, type) {
    type = type || 'info';
    let stack = document.querySelector('.toast-stack');
    if (!stack) {
        stack = document.createElement('div');
        stack.className = 'toast-stack';
        document.body.appendChild(stack);
    }
    const item = document.createElement('div');
    const extra = (type === 'error' || type === 'danger' || type === 'warning' || type === 'success') ? ' ' + type : '';
    item.className = 'toast-item' + extra;
    item.textContent = message;
    stack.appendChild(item);
    setTimeout(function () {
        item.style.transition = 'opacity .3s ease';
        item.style.opacity = '0';
        setTimeout(function () { item.remove(); }, 300);
    }, 3800);
}
