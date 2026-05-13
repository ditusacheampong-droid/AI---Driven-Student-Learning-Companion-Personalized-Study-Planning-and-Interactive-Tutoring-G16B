/**
 * Theme Manager - Dark/Light Mode System
 * Handles theme switching, persistence, and system preference detection
 */

class ThemeManager {
  constructor() {
    this.storageKey = 'ai-studying-theme';
    this.darkClass = 'dark-theme';
    this.init();
  }

  init() {
    // Apply saved theme or system preference on page load
    this.applyInitialTheme();
    
    // Setup event listeners for theme toggles
    this.setupThemeToggles();
    
    // Listen for system theme changes
    this.watchSystemTheme();
    
    // Add keyboard shortcut (Ctrl/Cmd + Shift + D)
    this.setupKeyboardShortcut();
  }

  /**
   * Apply initial theme based on saved preference or system default
   */
  applyInitialTheme() {
    const savedTheme = this.getSavedTheme();
    const systemTheme = this.getSystemTheme();
    const theme = savedTheme || systemTheme;
    
    this.setTheme(theme);
    this.updateThemeToggles();
  }

  /**
   * Get saved theme from localStorage
   */
  getSavedTheme() {
    try {
      return localStorage.getItem(this.storageKey);
    } catch (e) {
      return null;
    }
  }

  /**
   * Save theme preference to localStorage
   */
  saveTheme(theme) {
    try {
      localStorage.setItem(this.storageKey, theme);
    } catch (e) {
      console.warn('Could not save theme preference:', e);
    }
  }

  /**
   * Get system theme preference
   */
  getSystemTheme() {
    if (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches) {
      return 'dark';
    }
    return 'light';
  }

  /**
   * Watch for system theme changes
   */
  watchSystemTheme() {
    if (window.matchMedia) {
      const mediaQuery = window.matchMedia('(prefers-color-scheme: dark)');
      
      // Modern browsers support addEventListener
      if (mediaQuery.addEventListener) {
        mediaQuery.addEventListener('change', (e) => {
          // Only auto-switch if user hasn't manually set a preference
          if (!this.getSavedTheme()) {
            this.setTheme(e.matches ? 'dark' : 'light');
            this.updateThemeToggles();
          }
        });
      }
      // Fallback for older browsers
      else if (mediaQuery.addListener) {
        mediaQuery.addListener((e) => {
          if (!this.getSavedTheme()) {
            this.setTheme(e.matches ? 'dark' : 'light');
            this.updateThemeToggles();
          }
        });
      }
    }
  }

  /**
   * Set theme and update DOM
   */
  setTheme(theme) {
    const html = document.documentElement;
    const body = document.body;
    
    if (theme === 'dark') {
      html.classList.add(this.darkClass);
      body.classList.add(this.darkClass);
    } else {
      html.classList.remove(this.darkClass);
      body.classList.remove(this.darkClass);
    }
    
    // Update meta theme-color for mobile browsers
    this.updateMetaThemeColor(theme);
    
    // Dispatch custom event for other components
    window.dispatchEvent(new CustomEvent('themeChanged', { detail: { theme } }));
  }

  /**
   * Update meta theme-color for mobile browsers
   */
  updateMetaThemeColor(theme) {
    let metaThemeColor = document.querySelector('meta[name="theme-color"]');
    if (!metaThemeColor) {
      metaThemeColor = document.createElement('meta');
      metaThemeColor.name = 'theme-color';
      document.head.appendChild(metaThemeColor);
    }
    
    const colors = {
      light: '#fafafa',
      dark: '#1a1a1a'
    };
    
    metaThemeColor.content = colors[theme] || colors.light;
  }

  /**
   * Toggle between light and dark themes
   */
  toggleTheme() {
    const currentTheme = this.getCurrentTheme();
    const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
    const systemTheme = this.getSystemTheme();
    
    this.setTheme(newTheme);
    
    if (newTheme === systemTheme) {
      // Remove saved preference to let system theme take over automatically
      localStorage.removeItem(this.storageKey);
    } else {
      this.saveTheme(newTheme);
    }
    
    this.updateThemeToggles();
  }

  /**
   * Get current theme
   */
  getCurrentTheme() {
    return document.documentElement.classList.contains(this.darkClass) ? 'dark' : 'light';
  }

  /**
   * Setup event listeners for theme toggle buttons
   */
  setupThemeToggles() {
    const toggles = document.querySelectorAll('[data-theme-toggle]');
    
    toggles.forEach(toggle => {
      // Remove existing listeners to prevent duplicates
      toggle.removeEventListener('click', this.handleToggleClick);
      
      // Add click listener
      toggle.addEventListener('click', (e) => {
        e.preventDefault();
        this.toggleTheme();
      });
    });
    
    // Initial update of toggle states
    this.updateThemeToggles();
  }

  /**
   * Handle toggle button click
   */
  handleToggleClick(e) {
    e.preventDefault();
    this.toggleTheme();
  }

  /**
   * Update all theme toggle buttons/switches
   */
  updateThemeToggles() {
    const currentTheme = this.getCurrentTheme();
    const toggles = document.querySelectorAll('[data-theme-toggle]');
    
    toggles.forEach(toggle => {
      // Update checkbox state
      if (toggle.type === 'checkbox') {
        toggle.checked = currentTheme === 'dark';
      }
      
      // Update button state and icon
      if (toggle.tagName === 'BUTTON') {
        // Update aria-pressed
        toggle.setAttribute('aria-pressed', currentTheme === 'dark');
        
        // Update icon inside slider
        const slider = toggle.querySelector('.theme-toggle-slider');
        if (slider) {
          slider.textContent = currentTheme === 'dark' ? '☀️' : '🌙';
        }
        
        // Update button text if no slider (for text-based toggles)
        if (!slider) {
          const lightText = toggle.getAttribute('data-light-text') || '🌙 Dark';
          const darkText = toggle.getAttribute('data-dark-text') || '☀️ Light';
          toggle.textContent = currentTheme === 'dark' ? darkText : lightText;
        }
      }
      
      // Update aria-label
      toggle.setAttribute('aria-label', currentTheme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode');
    });
  }

  /**
   * Setup keyboard shortcut for theme switching
   */
  setupKeyboardShortcut() {
    document.addEventListener('keydown', (e) => {
      // Ctrl/Cmd + Shift + D
      if ((e.ctrlKey || e.metaKey) && e.shiftKey && e.key === 'D') {
        e.preventDefault();
        this.toggleTheme();
      }
    });
  }

  /**
   * Reset to system theme
   */
  resetToSystemTheme() {
    localStorage.removeItem(this.storageKey);
    const systemTheme = this.getSystemTheme();
    this.setTheme(systemTheme);
    this.updateThemeToggles();
  }

  /**
   * Get theme info for debugging
   */
  getThemeInfo() {
    return {
      current: this.getCurrentTheme(),
      saved: this.getSavedTheme(),
      system: this.getSystemTheme(),
      supportsSystem: window.matchMedia('(prefers-color-scheme: dark)').media !== 'not all'
    };
  }
}

// Initialize theme manager
window.themeManager = new ThemeManager();

// Export for module systems
if (typeof module !== 'undefined' && module.exports) {
  module.exports = ThemeManager;
}
