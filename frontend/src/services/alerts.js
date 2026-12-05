import { ref } from 'vue'
import {
  deletePriceAlert,
  listPriceAlerts,
  markAllPriceAlertsRead,
  updatePriceAlertReadStatus,
} from './api'

export const alerts = ref([])

export async function loadPriceAlerts() {
  const result = await listPriceAlerts()
  if (!Array.isArray(result)) {
    throw new Error('The server returned invalid price alerts.')
  }
  alerts.value = result
  return alerts.value
}

export async function setPriceAlertRead(alert, isRead) {
  const updatedAlert = await updatePriceAlertReadStatus(alert.id, isRead)
  replaceAlert(updatedAlert)
  return updatedAlert
}

export async function setAllPriceAlertsRead() {
  const updatedAlerts = await markAllPriceAlertsRead()
  if (!Array.isArray(updatedAlerts)) {
    throw new Error('The server returned invalid price alerts.')
  }
  alerts.value = updatedAlerts
  return alerts.value
}

export async function dismissPriceAlert(alert) {
  await deletePriceAlert(alert.id)
  alerts.value = alerts.value.filter(item => item.id !== alert.id)
}

export function clearPriceAlerts() {
  alerts.value = []
}

function replaceAlert(updatedAlert) {
  const index = alerts.value.findIndex(alert => alert.id === updatedAlert.id)
  if (index !== -1) {
    alerts.value.splice(index, 1, updatedAlert)
  }
}
