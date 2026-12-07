import { ref } from 'vue'
import { API_BASE_URL } from '../config'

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
  const response = await fetch(`${API_BASE_URL}/api/v1/auth/me`, {
    headers: {
      Authorization: `Bearer ${getAccessToken()}`,
    },
  })
  currentUser.value = await readResponse(response)
  return currentUser.value
}

export async function updateCurrentUserProfile(firstName) {
  const response = await fetch(`${API_BASE_URL}/api/v1/auth/me`, {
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

  const response = await fetch(`${API_BASE_URL}/api/v1/auth/me/avatar`, {
    method: 'PUT',
    headers: {
      Authorization: `Bearer ${getAccessToken()}`,
    },
    body: formData,
  })
  currentUser.value = await readResponse(response)
  return currentUser.value
}

export async function listProductWatches() {
  const response = await fetch(`${API_BASE_URL}/api/v1/watches`, {
    headers: {
      Authorization: `Bearer ${getAccessToken()}`,
    },
  })
  return readResponse(response)
}

export async function loadNotificationPreferences() {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/auth/me/notification-preferences`,
    {
      headers: { Authorization: `Bearer ${getAccessToken()}` },
    },
  )
  return readResponse(response)
}

export async function updateNotificationPreferences(preferences) {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/auth/me/notification-preferences`,
    {
      method: 'PATCH',
      headers: {
        Authorization: `Bearer ${getAccessToken()}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(preferences),
    },
  )
  return readResponse(response)
}

export async function savePushSubscription(subscription) {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/auth/me/push-subscription`,
    {
      method: 'PUT',
      headers: {
        Authorization: `Bearer ${getAccessToken()}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(subscription),
    },
  )
  return readResponse(response)
}

export async function deletePushSubscription(endpoint) {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/auth/me/push-subscription?endpoint=${encodeURIComponent(endpoint)}`,
    {
      method: 'DELETE',
      headers: { Authorization: `Bearer ${getAccessToken()}` },
    },
  )
  return readResponse(response)
}

export async function createProductWatch(watch) {
  const response = await fetch(`${API_BASE_URL}/api/v1/watches`, {
    method: 'POST',
    headers: {
      Authorization: `Bearer ${getAccessToken()}`,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(watch),
  })
  return readResponse(response)
}

export async function updateProductWatch(watchId, changes) {
  const response = await fetch(`${API_BASE_URL}/api/v1/watches/${watchId}`, {
    method: 'PATCH',
    headers: {
      Authorization: `Bearer ${getAccessToken()}`,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(changes),
  })
  return readResponse(response)
}

export async function setProductWatchActive(watchId, isActive) {
  const response = await fetch(`${API_BASE_URL}/api/v1/watches/${watchId}/status`, {
    method: 'PATCH',
    headers: {
      Authorization: `Bearer ${getAccessToken()}`,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ is_active: isActive }),
  })
  return readResponse(response)
}

export async function deleteProductWatch(watchId) {
  const response = await fetch(`${API_BASE_URL}/api/v1/watches/${watchId}`, {
    method: 'DELETE',
    headers: {
      Authorization: `Bearer ${getAccessToken()}`,
    },
  })
  return readResponse(response)
}

export async function checkProductWatchPrice(watchId) {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/watches/${watchId}/price-check`,
    {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${getAccessToken()}`,
      },
    },
  )
  return readResponse(response)
}

export async function listProductWatchPriceHistory(watchId) {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/watches/${watchId}/price-history`,
    {
      headers: {
        Authorization: `Bearer ${getAccessToken()}`,
      },
    },
  )
  return readResponse(response)
}

export async function listPriceAlerts() {
  const response = await fetch(`${API_BASE_URL}/api/v1/alerts`, {
    headers: {
      Authorization: `Bearer ${getAccessToken()}`,
    },
  })
  return readResponse(response)
}

export async function loadDashboardSummary(periodDays = 7) {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/dashboard/summary?period_days=${periodDays}`,
    {
      headers: { Authorization: `Bearer ${getAccessToken()}` },
    },
  )
  return readResponse(response)
}

export async function listStores() {
  const response = await fetch(`${API_BASE_URL}/api/v1/stores`, {
    headers: { Authorization: `Bearer ${getAccessToken()}` },
  })
  return readResponse(response)
}

export async function listAdminUsers() {
  const response = await fetch(`${API_BASE_URL}/api/v1/admin/users`, {
    headers: { Authorization: `Bearer ${getAccessToken()}` },
  })
  return readResponse(response)
}

export async function createAdminUser(user) {
  const response = await fetch(`${API_BASE_URL}/api/v1/admin/users`, {
    method: 'POST',
    headers: {
      Authorization: `Bearer ${getAccessToken()}`,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(user),
  })
  return readResponse(response)
}

export async function updateAdminUser(userId, changes) {
  const response = await fetch(`${API_BASE_URL}/api/v1/admin/users/${userId}`, {
    method: 'PATCH',
    headers: {
      Authorization: `Bearer ${getAccessToken()}`,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(changes),
  })
  return readResponse(response)
}

export async function deleteAdminUser(userId) {
  const response = await fetch(`${API_BASE_URL}/api/v1/admin/users/${userId}`, {
    method: 'DELETE',
    headers: { Authorization: `Bearer ${getAccessToken()}` },
  })
  return readResponse(response)
}

export async function updatePriceAlertReadStatus(alertId, isRead) {
  const response = await fetch(`${API_BASE_URL}/api/v1/alerts/${alertId}`, {
    method: 'PATCH',
    headers: {
      Authorization: `Bearer ${getAccessToken()}`,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ is_read: isRead }),
  })
  return readResponse(response)
}

export async function markAllPriceAlertsRead() {
  const response = await fetch(`${API_BASE_URL}/api/v1/alerts/read-all`, {
    method: 'PATCH',
    headers: {
      Authorization: `Bearer ${getAccessToken()}`,
    },
  })
  return readResponse(response)
}

export async function deletePriceAlert(alertId) {
  const response = await fetch(`${API_BASE_URL}/api/v1/alerts/${alertId}`, {
    method: 'DELETE',
    headers: {
      Authorization: `Bearer ${getAccessToken()}`,
    },
  })
  return readResponse(response)
}

export function getAvatarUrl(path) {
  return path ? new URL(path, API_BASE_URL).toString() : ''
}