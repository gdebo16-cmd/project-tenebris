import { useEffect } from 'react';
import { useLocation } from 'react-router';

// Safari colors the status bar with the theme-color tag. It's the theme's --bg: the colour the top bar is on phones
// and tablets (solid there: AppBar.module.css), so the two meet without a seam.
function syncStatusBarColor() {
    const css = getComputedStyle(document.documentElement);
    const raw = css.getPropertyValue('--bg').trim();
    // let the browser turn any color (#240303, color-mix(...)) into rgb(...)
    const probe = document.createElement('i');
    probe.style.color = raw;
    document.body.appendChild(probe);
    const computed = getComputedStyle(probe).color;
    probe.remove();
    const nums = computed.match(/[\d.]+/g);
    if (!nums || nums.length < 3) return;
    // rgb(18, 16, 20) is 0–255; a color-mix comes back as color(srgb 0.07 0.06 0.08 / 0.82), which is 0–1
    const scale = computed.startsWith('color(') ? 255 : 1;
    const [r, g, b] = nums.slice(0, 3).map((n) => Math.round(Number(n) * scale));
    const solid = `rgb(${r}, ${g}, ${b})`;
    let tag = document.querySelector('meta[name="theme-color"]');
    if (!tag) {
        tag = document.createElement('meta');
        tag.name = 'theme-color';
        document.head.appendChild(tag);
    }
    tag.content = solid;
    document.documentElement.style.setProperty('--status-solid', solid); // used by the edge fade in CSS
}

function usePageTheme() {
    const { pathname} = useLocation();
    useEffect(() => {
        // every page, character sheet included, uses the theme picked on the profile page
        const theme = localStorage.getItem('siteTheme') || 'default';
        document.documentElement.setAttribute('data-theme', theme);
        syncStatusBarColor();
    }, [pathname]);

    useEffect(() => {
        // also follow live theme changes from the theme picker
        const watcher = new MutationObserver(syncStatusBarColor);
        watcher.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
        return () => watcher.disconnect();
    }, []);
}

export default usePageTheme;