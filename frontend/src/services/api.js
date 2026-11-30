import { ref } from 'vue'

const apiBaseUrl = (
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000'
).replace(/\/$/, '')

export const currentUser = ref(null)

async function readResponse(response) {
  const body = await response.text()
  let result = {}

  if (body) {
    try {
      result = JSON.parse(body)
    } catch (error) {
      if (error instanceof SyntaxError) {
        throw new Error('The server returned an invalid response.')
      }
      throw error
    }
  }

  if (!response.ok) {
    const detail = result.detail
    const message = typeof detail === 'string'
      ? detail
      : `Request failed (${response.status}). Please try again.`
    throw new Error(message)
  }

  return result
}

function getAccessToken() {
  const token = window.localStorage.getItem('access_token')
  if (!token) {
    throw new Error('Sign in to manage your profile.')
  }
  return token
}

export async function loadCurrentUser() {
  const response = await fetch(`${apiBaseUrl}/api/v1/auth/me`, {
    headers: {
      Authorization: `Bearer ${getAccessToken()}`,
    },
  })
  currentUser.value = await readResponse(response)
  return currentUser.value
}

export async function updateCurrentUserProfile(firstName) {
  const response = await fetch(`${apiBaseUrl}/api/v1/auth/me`, {
    method: 'PATCH',
    headers: {
      Authorization: `Bearer ${getAccessToken()}`,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ first_name: firstName }),
  })
  currentUser.value = await readResponse(response)
  return currentUser.value
}

export async function uploadAvatar(file) {
  const formData = new FormData()
  formData.append('file', file)

  const response = await fetch(`${apiBaseUrl}/api/v1/auth/me/avatar`, {
    method: 'PUT',
    headers: {
      Authorization: `Bearer ${getAccessToken()}`,
    },
    body: formData,
  })
  currentUser.value = await readResponse(response)
  return currentUser.value
}

export function getAvatarUrl(path) {
  return path ? new URL(path, apiBaseUrl).toString() : ''
}