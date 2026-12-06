const apiBaseUrl = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/$/, '')

if (!apiBaseUrl) {
  throw new Error(
    'VITE_API_BASE_URL is required. Copy frontend/.env.example to frontend/.env.',
  )
}

export const API_BASE_URL = apiBaseUrl
