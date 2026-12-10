const THEME_STORAGE_KEY = 'price-alerts-theme'
const THEME_PREFERENCES = new Set(['light', 'dark', 'system'])
const DARK_MODE_QUERY = '(prefers-color-scheme: dark)'

export function getThemePreference() {
  const savedTheme = window.localStorage.getItem(THEME_STORAGE_KEY)
  return THEME_PREFERENCES.has(savedTheme) ? savedTheme : 'system'
}

function getSystemTheme() {
  const mediaQuery = window.matchMedia?.(DARK_MODE_QUERY)
  return mediaQuery?.matches ? 'dark' : 'light'
}

export function applyThemePreference(theme = getThemePreference()) {
  const resolvedTheme = theme === 'system' ? getSystemTheme() : theme
  const root = document.documentElement
  root.dataset.theme = resolvedTheme
  root.style.colorScheme = resolvedTheme
}

export function saveThemePreference(theme) {
  if (!THEME_PREFERENCES.has(theme)) {
    throw new TypeError('Choose a supported theme.')
  }

  window.localStorage.setItem(THEME_STORAGE_KEY, theme)
  applyThemePreference(theme)
}

export function initializeTheme() {
  applyThemePreference()

  const mediaQuery = window.matchMedia?.(DARK_MODE_QUERY)
  mediaQuery?.addEventListener?.('change', () => {
    if (getThemePreference() === 'system') {
      applyThemePreference('system')
    }
  })
}
