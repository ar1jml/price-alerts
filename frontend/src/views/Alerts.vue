<template>
  <div class="alerts-page">

    <!-- Page Header -->
    <div class="page-header">
      <div>
        <h1>Alerts</h1>
        <p>Stay updated when product prices change.</p>
      </div>

      <button
        class="mark-all-btn"
        :disabled="!hasUnreadAlerts || isUpdating"
        @click="markAllAsRead"
      >
        Mark all as read
      </button>
    </div>

    <p v-if="error" class="error-message" role="alert">{{ error }}</p>

    <!-- Alert Summary -->
    <div class="stats-grid">
      <div class="stat-card">
        <div class="stat-icon warning"><font-awesome-icon icon="triangle-exclamation" aria-hidden="true" /></div>
        <div>
          <span>Unread Alerts</span>
          <strong>{{ activeAlerts }}</strong>
        </div>
      </div>

      <div class="stat-card">
        <div class="stat-icon drop"><font-awesome-icon icon="arrow-down" aria-hidden="true" /></div>
        <div>
          <span>Target Reached</span>
          <strong>{{ alerts.length }}</strong>
        </div>
      </div>

      <div class="stat-card">
        <div class="stat-icon read"><font-awesome-icon icon="circle-check" aria-hidden="true" /></div>
        <div>
          <span>Read Alerts</span>
          <strong>{{ readAlerts }}</strong>
        </div>
      </div>
    </div>

    <!-- Filters -->
    <div class="filters-card">
      <div class="filter-group">
        <label>Filter</label>

        <select v-model="selectedFilter">
          <option value="all">All Alerts</option>
          <option value="unread">Unread</option>
          <option value="read">Read</option>
        </select>
      </div>
    </div>

    <!-- Alerts List -->
    <div class="alerts-card">

      <div class="alerts-header">
        <h2>Recent Alerts</h2>
        <span>{{ filteredAlerts.length }} alerts</span>
      </div>

      <div
        v-for="alert in filteredAlerts"
        :key="alert.id"
        :class="[
          'alert-item',
          { unread: !alert.is_read }
        ]"
      >

        <!-- Alert Icon -->
        <div
          :class="[
            'alert-icon',
            'drop'
          ]"
        >
          <font-awesome-icon icon="arrow-down" aria-hidden="true" />
        </div>

        <!-- Alert Content -->
        <div class="alert-content">

          <div class="alert-title-row">
            <h3>{{ alert.product_name }}</h3>

            <span
              v-if="!alert.is_read"
              class="unread-badge"
            >
              New
            </span>
          </div>

          <p>
            Price reached {{ formatPrice(alert.price, alert.currency) }},
            at or below your target of
            {{ formatPrice(alert.target_price, alert.currency) }}.
          </p>

          <div class="alert-meta">
            <a :href="alert.product_url" target="_blank" rel="noopener noreferrer">
              View listing
            </a>
            <span>•</span>
            <span>{{ formatAlertTime(alert.created_at) }}</span>
          </div>

        </div>

        <!-- Price -->
        <div class="alert-price">
          <strong>{{ formatPrice(alert.price, alert.currency) }}</strong>
          <span class="target-price">
            Target {{ formatPrice(alert.target_price, alert.currency) }}
          </span>
        </div>

        <!-- Action -->
        <button
          class="read-btn"
          :disabled="updatingAlertIds.includes(alert.id)"
          @click="toggleRead(alert)"
        >
          {{ alert.is_read ? 'Mark unread' : 'Mark read' }}
        </button>

      </div>

      <!-- Empty State -->
      <p v-if="loading" class="empty-state" role="status">
        Loading alerts...
      </p>
      <div
        v-else-if="filteredAlerts.length === 0"
        class="empty-state"
      >
        <div class="empty-icon"><font-awesome-icon icon="bell" aria-hidden="true" /></div>
        <h3>No alerts found</h3>
        <p>There are no alerts matching your current filter.</p>
      </div>

    </div>

  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import {
  alerts,
  loadPriceAlerts,
  setAllPriceAlertsRead,
  setPriceAlertRead,
} from '../services/alerts'

const selectedFilter = ref('all')
const loading = ref(true)
const isUpdating = ref(false)
const updatingAlertIds = ref([])
const error = ref('')
const hasUnreadAlerts = computed(() => alerts.value.some(alert => !alert.is_read))

onMounted(async () => {
  try {
    await loadPriceAlerts()
  } catch (requestError) {
    error.value = errorMessage(requestError, 'Unable to load alerts.')
  } finally {
    loading.value = false
  }
})

const filteredAlerts = computed(() => {
  if (selectedFilter.value === 'unread') {
    return alerts.value.filter(alert => !alert.is_read)
  }

  if (selectedFilter.value === 'read') {
    return alerts.value.filter(alert => alert.is_read)
  }

  return alerts.value
})

const activeAlerts = computed(() => {
  return alerts.value.filter(alert => !alert.is_read).length
})

const readAlerts = computed(() => {
  return alerts.value.filter(alert => alert.is_read).length
})

async function toggleRead(alert) {
  updatingAlertIds.value = [...updatingAlertIds.value, alert.id]
  error.value = ''
  try {
    await setPriceAlertRead(alert, !alert.is_read)
  } catch (requestError) {
    error.value = errorMessage(requestError, 'Unable to update this alert.')
  } finally {
    updatingAlertIds.value = updatingAlertIds.value.filter(id => id !== alert.id)
  }
}

async function markAllAsRead() {
  if (!hasUnreadAlerts.value) return
  isUpdating.value = true
  error.value = ''
  try {
    await setAllPriceAlertsRead()
  } catch (requestError) {
    error.value = errorMessage(requestError, 'Unable to mark alerts as read.')
  } finally {
    isUpdating.value = false
  }
}

function formatPrice(price, currency) {
  return `${currency} ${Number(price).toFixed(2)}`
}

function formatAlertTime(value) {
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(new Date(value))
}

function errorMessage(requestError, fallback) {
  return requestError instanceof Error ? requestError.message : fallback
}
</script>

<style scoped>
.alerts-page {
  min-height: 100vh;
  padding: 32px;
  background: #f8fafc;
}

/* Header */

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 28px;
}

.page-header h1 {
  margin: 0 0 6px;
  font-size: 30px;
  color: #111827;
}

.page-header p {
  margin: 0;
  color: #6b7280;
}

.mark-all-btn {
  border: 1px solid #d1d5db;
  background: white;
  color: #374151;
  padding: 11px 16px;
  border-radius: 8px;
  cursor: pointer;
  font-weight: 600;
}

.mark-all-btn:hover {
  background: #f9fafb;
}

.mark-all-btn:disabled,
.read-btn:disabled {
  cursor: default;
  opacity: 0.6;
}

.error-message {
  margin: 0 0 20px;
  color: #b91c1c;
}

/* Stats */

.stats-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 18px;
  margin-bottom: 24px;
}

.stat-card {
  background: white;
  border: 1px solid #e5e7eb;
  border-radius: 12px;
  padding: 20px;
  display: flex;
  align-items: center;
  gap: 14px;
}

.stat-icon {
  width: 44px;
  height: 44px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 20px;
  font-weight: bold;
}

.stat-icon.warning {
  background: #fef3c7;
  color: #d97706;
}

.stat-icon.drop {
  background: #dcfce7;
  color: #16a34a;
}

.stat-icon.increase {
  background: #fee2e2;
  color: #dc2626;
}

.stat-icon.read {
  background: #eff6ff;
  color: #2563eb;
}

.stat-card span {
  display: block;
  color: #6b7280;
  font-size: 13px;
  margin-bottom: 5px;
}

.stat-card strong {
  font-size: 22px;
  color: #111827;
}

/* Filters */

.filters-card {
  background: white;
  border: 1px solid #e5e7eb;
  border-radius: 12px;
  padding: 18px;
  margin-bottom: 20px;
}

.filter-group {
  display: flex;
  align-items: center;
  gap: 12px;
}

.filter-group label {
  font-size: 14px;
  font-weight: 600;
  color: #374151;
}

.filter-group select {
  padding: 9px 12px;
  border: 1px solid #d1d5db;
  border-radius: 7px;
  background: white;
}

/* Alerts */

.alerts-card {
  background: white;
  border: 1px solid #e5e7eb;
  border-radius: 12px;
  overflow: hidden;
}

.alerts-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 20px;
  border-bottom: 1px solid #e5e7eb;
}

.alerts-header h2 {
  margin: 0;
  font-size: 18px;
  color: #111827;
}

.alerts-header span {
  color: #6b7280;
  font-size: 14px;
}

/* Alert Item */

.alert-item {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 20px;
  border-bottom: 1px solid #f1f5f9;
}

.alert-item:last-child {
  border-bottom: none;
}

.alert-item.unread {
  background: #f8fbff;
}

.alert-icon {
  width: 44px;
  height: 44px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 22px;
  font-weight: bold;
  flex-shrink: 0;
}

.alert-icon.drop {
  background: #dcfce7;
  color: #16a34a;
}

.alert-icon.increase {
  background: #fee2e2;
  color: #dc2626;
}

/* Content */

.alert-content {
  flex: 1;
  min-width: 0;
}

.alert-title-row {
  display: flex;
  align-items: center;
  gap: 10px;
}

.alert-title-row h3 {
  margin: 0;
  font-size: 15px;
  color: #111827;
}

.unread-badge {
  background: #dbeafe;
  color: #2563eb;
  padding: 3px 7px;
  border-radius: 10px;
  font-size: 10px;
  font-weight: 700;
}

.alert-content p {
  margin: 5px 0;
  color: #6b7280;
  font-size: 13px;
}

.alert-meta {
  display: flex;
  gap: 7px;
  color: #9ca3af;
  font-size: 12px;
}

/* Price */

.alert-price {
  min-width: 110px;
  text-align: right;
}

.alert-price strong {
  display: block;
  color: #111827;
  font-size: 15px;
}

.target-price {
  display: block;
  margin-top: 4px;
  color: #6b7280;
  font-size: 12px;
}

/* Button */

.read-btn {
  border: 1px solid #d1d5db;
  background: white;
  padding: 8px 12px;
  border-radius: 6px;
  cursor: pointer;
  font-size: 12px;
  color: #374151;
}

.read-btn:hover {
  background: #f8fafc;
}

/* Empty */

.empty-state {
  text-align: center;
  padding: 60px 20px;
}

.empty-icon {
  font-size: 40px;
  margin-bottom: 10px;
}

.empty-state h3 {
  margin: 0 0 6px;
  color: #111827;
}

.empty-state p {
  margin: 0;
  color: #9ca3af;
}

/* Responsive */

@media (max-width: 1000px) {
  .stats-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 700px) {
  .alerts-page {
    padding: 20px;
  }

  .page-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 15px;
  }

  .stats-grid {
    grid-template-columns: 1fr;
  }

  .alert-item {
    flex-wrap: wrap;
  }

  .alert-price {
    text-align: left;
    margin-left: 60px;
  }

  .read-btn {
    margin-left: 60px;
  }
}
</style>