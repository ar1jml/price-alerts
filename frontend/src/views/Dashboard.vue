<template>
  <div class="dashboard" @click="closeNotificationPanel">

    <!-- Mobile Overlay -->
    <div
      v-if="mobileMenuOpen"
      class="mobile-overlay"
      @click="mobileMenuOpen = false"
    ></div>

    <!-- Sidebar -->
    <aside
      class="sidebar"
      :class="{ 'sidebar-open': mobileMenuOpen }"
    >
      <!-- Sidebar Header -->
      <div class="sidebar-header">
        <div class="logo">
          <div class="logo-icon">P</div>
          <span>PriceTrack</span>
        </div>
      </div>

      <!-- Navigation -->
      <nav class="sidebar-nav">

        <!-- Dashboard -->
        <router-link
          to="/dashboard"
          class="nav-item"
          active-class="nav-item-active"
          exact-active-class="nav-item-active"
          @click="mobileMenuOpen = false"
        >
          <span class="nav-icon"><font-awesome-icon icon="chart-column" aria-hidden="true" /></span>
          <span>Dashboard</span>
        </router-link>

        <!-- Products -->
        <router-link
          to="/dashboard/products"
          class="nav-item"
          active-class="nav-item-active"
          @click="mobileMenuOpen = false"
        >
          <span class="nav-icon"><font-awesome-icon icon="box" aria-hidden="true" /></span>
          <span>Products</span>
        </router-link>

        <!-- Stores -->
        <router-link
          to="/dashboard/stores"
          class="nav-item"
          active-class="nav-item-active"
          @click="mobileMenuOpen = false"
        >
          <span class="nav-icon"><font-awesome-icon icon="store" aria-hidden="true" /></span>
          <span>Stores</span>
        </router-link>

        <!-- Alerts -->
        <router-link
          to="/dashboard/alerts"
          class="nav-item"
          active-class="nav-item-active"
          @click="mobileMenuOpen = false"
        >
          <span class="nav-icon"><font-awesome-icon icon="bell" aria-hidden="true" /></span>
          <span>Alerts</span>
        </router-link>

        <!-- Price History -->
        <router-link
          to="/price-history"
          class="nav-item"
          active-class="nav-item-active"
          @click="mobileMenuOpen = false"
        >
          <span class="nav-icon"><font-awesome-icon icon="chart-line" aria-hidden="true" /></span>
          <span>Price History</span>
        </router-link>

        <!-- Users -->
        <router-link
          v-if="currentUser?.role === 'admin'"
          to="/dashboard/users"
          class="nav-item"
          active-class="nav-item-active"
          @click="mobileMenuOpen = false"
        >
          <span class="nav-icon"><font-awesome-icon icon="users" aria-hidden="true" /></span>
          <span>Users</span>
        </router-link>

      </nav>

      <!-- Bottom Navigation -->
      <div class="sidebar-bottom">

        <!-- Settings -->
        <router-link
          to="/dashboard/settings"
          class="nav-item"
          active-class="nav-item-active"
          exact-active-class="nav-item-active"
          @click="mobileMenuOpen = false"
        >
          <span class="nav-icon"><font-awesome-icon icon="gear" aria-hidden="true" /></span>
          <span>Settings</span>
        </router-link>

        <!-- Logout -->
        <button
          type="button"
          class="nav-item logout-button"
          @click="logout"
        >
          <span class="nav-icon"><font-awesome-icon icon="right-from-bracket" aria-hidden="true" /></span>
          <span>Logout</span>
        </button>

      </div>
    </aside>

    <!-- Main Area -->
    <div class="main-area">

      <!-- Topbar -->
      <header class="topbar">

        <!-- Mobile Menu -->
        <button
          type="button"
          class="mobile-menu-button"
          aria-label="Open menu"
          @click="mobileMenuOpen = !mobileMenuOpen"
        >
          <font-awesome-icon icon="bars" aria-hidden="true" />
        </button>

        <!-- Search -->
        <div class="search-wrapper">
          <span class="search-icon"><font-awesome-icon icon="magnifying-glass" aria-hidden="true" /></span>

          <input
            v-model="searchQuery"
            type="text"
            placeholder="Search products..."
            aria-label="Search products"
          />
        </div>

        <!-- Right Side -->
        <div class="topbar-right">

          <!-- Notifications -->
          <div class="notification-menu" @click.stop>
            <button
              type="button"
              class="notification-button"
              :aria-label="hasUnreadAlerts ? 'Notifications with unread alerts' : 'Notifications'"
              aria-controls="notification-panel"
              :aria-expanded="notificationPanelOpen"
              @click="toggleNotificationPanel"
            >
              <font-awesome-icon class="notification-icon" icon="bell" aria-hidden="true" />
              <span v-if="hasUnreadAlerts" class="notification-dot" aria-hidden="true"></span>
            </button>

            <section
              v-if="notificationPanelOpen"
              id="notification-panel"
              class="notification-panel"
              aria-label="Recent notifications"
            >
              <header class="notification-panel-header">
                <h2>Notifications</h2>
                <button
                  type="button"
                  class="mark-notifications-read"
                  :disabled="!hasUnreadAlerts"
                  @click="markAllNotificationsRead"
                >
                  Mark all as read
                </button>
              </header>

              <p v-if="notificationError" class="notification-error" role="alert">
                {{ notificationError }}
              </p>
              <p v-else-if="notificationsLoading" class="notification-empty" role="status">
                Loading notifications...
              </p>
              <div v-else-if="priceAlerts.length" class="notification-list">
                <div
                  v-for="alert in priceAlerts"
                  :key="alert.id"
                  class="notification-item"
                  :class="{ 'notification-item-unread': !alert.is_read }"
                >
                  <button
                    type="button"
                    class="notification-item-main"
                    @click="markNotificationRead(alert)"
                  >
                    <span
                      class="notification-item-icon drop"
                      aria-hidden="true"
                    >
                      <font-awesome-icon icon="arrow-down" aria-hidden="true" />
                    </span>
                    <span class="notification-item-content">
                      <span class="notification-message">
                        <strong>{{ alert.product_name }}</strong> reached
                        {{ formatPrice(alert.price, alert.currency) }}
                        (target {{ formatPrice(alert.target_price, alert.currency) }})
                      </span>
                      <span class="notification-time">
                        {{ formatAlertTime(alert.created_at) }}
                      </span>
                    </span>
                    <span
                      v-if="!alert.is_read"
                      class="notification-item-unread-dot"
                      aria-label="Unread"
                    ></span>
                  </button>
                  <button
                    type="button"
                    class="notification-dismiss"
                    :aria-label="`Dismiss ${alert.product_name} notification`"
                    title="Dismiss notification"
                    @click="dismissNotification(alert)"
                  >
                    <font-awesome-icon icon="xmark" aria-hidden="true" />
                  </button>
                </div>
              </div>
              <p v-else class="notification-empty">You have no notifications.</p>

              <router-link
                to="/dashboard/alerts"
                class="notification-view-all"
                @click="notificationPanelOpen = false"
              >
                View all alerts
              </router-link>
            </section>
          </div>

          <!-- User -->
          <div class="user-menu">
            <div class="user-avatar">
              <img
                v-if="avatarUrl"
                :src="avatarUrl"
                alt=""
              />
              <span v-else>{{ userInitials }}</span>
            </div>

            <div class="user-info">
              <strong :title="userLabel">{{ userLabel }}</strong>
            </div>
          </div>

        </div>
      </header>

      <!-- Page Content -->
      <main class="content">
        <router-view />
      </main>

    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { currentUser, getAvatarUrl, loadCurrentUser } from '../services/api'
import {
  alerts as priceAlerts,
  clearPriceAlerts,
  dismissPriceAlert,
  loadPriceAlerts,
  setAllPriceAlertsRead,
  setPriceAlertRead,
} from '../services/alerts'

const router = useRouter()

const searchQuery = ref('')
const mobileMenuOpen = ref(false)
const notificationPanelOpen = ref(false)
const profileError = ref('')
const notificationError = ref('')
const notificationsLoading = ref(true)
const userLabel = computed(() => {
  return currentUser.value?.first_name ?? profileError.value ?? 'Your profile'
})
const hasUnreadAlerts = computed(() => priceAlerts.value.some(alert => !alert.is_read))
const avatarUrl = computed(() => getAvatarUrl(currentUser.value?.avatar_url))
const userInitials = computed(() => {
  const firstName = currentUser.value?.first_name?.trim() ?? ''
  return firstName.charAt(0).toUpperCase() || '?'
})

onMounted(async () => {
  const results = await Promise.allSettled([
    loadCurrentUser(),
    loadPriceAlerts(),
  ])
  if (results[0].status === 'rejected') {
    profileError.value = errorMessage(results[0].reason, 'Unable to load your account.')
  }
  if (results[1].status === 'rejected') {
    notificationError.value = errorMessage(
      results[1].reason,
      'Unable to load notifications.',
    )
  }
  notificationsLoading.value = false
})

function logout() {
  mobileMenuOpen.value = false
  notificationPanelOpen.value = false
  window.localStorage.removeItem('access_token')
  currentUser.value = null
  clearPriceAlerts()
  router.push('/login')
}

function closeNotificationPanel() {
  notificationPanelOpen.value = false
}

async function toggleNotificationPanel() {
  notificationPanelOpen.value = !notificationPanelOpen.value
  if (!notificationPanelOpen.value) return

  notificationsLoading.value = true
  notificationError.value = ''
  try {
    await loadPriceAlerts()
  } catch (error) {
    notificationError.value = errorMessage(error, 'Unable to load notifications.')
  } finally {
    notificationsLoading.value = false
  }
}

async function markNotificationRead(alert) {
  if (alert.is_read) return
  await runNotificationAction(() => setPriceAlertRead(alert, true))
}

async function dismissNotification(alert) {
  await runNotificationAction(() => dismissPriceAlert(alert))
}

async function markAllNotificationsRead() {
  if (!hasUnreadAlerts.value) return
  await runNotificationAction(setAllPriceAlertsRead)
}

async function runNotificationAction(action) {
  notificationError.value = ''
  try {
    await action()
  } catch (error) {
    notificationError.value = errorMessage(error, 'Unable to update notifications.')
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

function errorMessage(error, fallback) {
  return error instanceof Error ? error.message : fallback
}
</script>

<style scoped>
.dashboard {
  min-height: 100vh;
  background: #f8fafc;
}

/* =========================
   SIDEBAR
========================= */

.sidebar {
  position: fixed;
  top: 0;
  left: 0;
  bottom: 0;

  width: 250px;

  background: #ffffff;
  border-right: 1px solid #e5e7eb;

  display: flex;
  flex-direction: column;

  z-index: 1000;
}

.sidebar-header {
  height: 72px;

  display: flex;
  align-items: center;

  padding: 0 24px;

  border-bottom: 1px solid #e5e7eb;

  flex-shrink: 0;
}

.logo {
  display: flex;
  align-items: center;
  gap: 11px;

  font-size: 20px;
  font-weight: 700;

  color: #111827;
}

.logo-icon {
  width: 36px;
  height: 36px;

  border-radius: 9px;

  display: flex;
  align-items: center;
  justify-content: center;

  background: #2563eb;
  color: white;

  font-weight: 700;
}

.sidebar-nav {
  flex: 1;

  padding: 22px 14px;

  overflow-y: auto;
}

/* Navigation Item */

.nav-item {
  width: 100%;

  display: flex;
  align-items: center;

  gap: 12px;

  padding: 12px 14px;
  margin-bottom: 5px;

  border-radius: 8px;

  border: none;
  background: transparent;

  color: #4b5563;

  text-decoration: none;

  font-size: 14px;
  font-family: inherit;

  cursor: pointer;

  box-sizing: border-box;

  text-align: left;

  transition:
    background 0.2s ease,
    color 0.2s ease;
}

.nav-item:hover {
  background: #f3f4f6;
}

/* Active Navigation Item */

.nav-item-active {
  background: #eff6ff;
  color: #2563eb;
  font-weight: 600;
}

.nav-icon {
  width: 20px;

  display: flex;
  align-items: center;
  justify-content: center;

  text-align: center;

  font-size: 17px;

  flex-shrink: 0;
}

/* Bottom */

.sidebar-bottom {
  padding: 14px;

  border-top: 1px solid #e5e7eb;

  flex-shrink: 0;
}

.logout-button {
  appearance: none;
}

/* =========================
   MAIN AREA
========================= */

.main-area {
  margin-left: 250px;

  min-height: 100vh;
}

/* =========================
   TOPBAR
========================= */

.topbar {
  height: 72px;

  background: #ffffff;
  border-bottom: 1px solid #e5e7eb;

  display: flex;
  align-items: center;

  padding: 0 28px;

  gap: 20px;

  position: relative;
  z-index: 100;
}

/* Search */

.search-wrapper {
  position: relative;

  width: 360px;
}

.search-wrapper input {
  width: 100%;
  height: 40px;

  box-sizing: border-box;

  padding: 0 15px 0 38px;

  border: 1px solid #e5e7eb;
  border-radius: 8px;

  outline: none;

  font-size: 14px;

  background: #f9fafb;

  color: #111827;
}

.search-wrapper input::placeholder {
  color: #9ca3af;
}

.search-wrapper input:focus {
  border-color: #2563eb;

  background: #ffffff;
}

.search-icon {
  position: absolute;

  left: 13px;
  top: 50%;

  transform: translateY(-50%);

  color: #9ca3af;

  font-size: 18px;

  z-index: 1;

  pointer-events: none;
}

/* Topbar Right */

.topbar-right {
  margin-left: auto;

  display: flex;
  align-items: center;

  gap: 24px;
}

/* Notifications */

.notification-menu {
  position: relative;
}

.notification-button {
  position: relative;

  width: 32px;
  height: 32px;

  display: flex;
  align-items: center;
  justify-content: center;

  border: none;
  background: transparent;

  cursor: pointer;

  font-size: 20px;

  color: #4b5563;
}

.notification-button:hover {
  color: #2563eb;
}

.notification-icon {
  width: 21px;
  height: 21px;
}

.notification-dot {
  position: absolute;
  top: 2px;
  right: 2px;
  width: 8px;
  height: 8px;
  border: 2px solid #ffffff;
  border-radius: 50%;
  background: #ef4444;
}

.notification-panel {
  position: absolute;
  top: calc(100% + 12px);
  right: -16px;
  z-index: 20;
  width: 340px;
  max-width: calc(100vw - 32px);
  max-height: none;
  display: flex;
  flex-direction: column;
  overflow: visible;
  border: 1px solid #d1d5db;
  border-radius: 10px;
  background: #ffffff;
  box-shadow: 0 12px 30px rgba(15, 23, 42, 0.16);
  color: #1f2937;
}

.notification-panel-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 12px 16px;
  border-bottom: 1px solid #d1d5db;
}

.notification-panel-header h2 {
  margin: 0;
  font-size: 15px;
}

.mark-notifications-read {
  padding: 4px 0;
  border: 0;
  background: transparent;
  color: #2563eb;
  cursor: pointer;
  font-size: 12px;
  white-space: nowrap;
}

.mark-notifications-read:disabled {
  color: #9ca3af;
  cursor: default;
}

.notification-list {
  max-height: min(320px, calc(100vh - 220px));
  overflow-y: auto;
}

.notification-item {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 10px 12px;
  border-bottom: 1px solid #d1d5db;
  background: #ffffff;
  color: inherit;
}

.notification-item-main {
  min-width: 0;
  flex: 1;
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 2px 0;
  border: 0;
  background: transparent;
  color: inherit;
  cursor: pointer;
  text-align: left;
}

.notification-item:hover {
  background: #f9fafb;
}

.notification-item-unread {
  background: #f8fbff;
}

.notification-item-icon {
  flex: 0 0 26px;
  width: 26px;
  height: 26px;
  display: grid;
  place-items: center;
  border: 1px solid currentColor;
  border-radius: 50%;
  font-size: 16px;
  font-weight: 600;
}

.notification-item-icon.drop {
  color: #16a34a;
}

.notification-item-icon.increase {
  color: #dc2626;
}

.notification-item-content {
  min-width: 0;
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 7px;
}

.notification-message {
  font-size: 13px;
  line-height: 1.4;
}

.notification-time {
  color: #6b7280;
  font-size: 11px;
}

.notification-item-unread-dot {
  flex: 0 0 8px;
  width: 8px;
  height: 8px;
  margin-top: 6px;
  border-radius: 50%;
  background: #2563eb;
}

.notification-dismiss {
  flex: 0 0 24px;
  width: 24px;
  height: 24px;
  display: grid;
  place-items: center;
  padding: 0;
  border: 0;
  border-radius: 4px;
  background: transparent;
  color: #6b7280;
  cursor: pointer;
  font-size: 20px;
  line-height: 1;
}

.notification-dismiss:hover {
  background: #fee2e2;
  color: #dc2626;
}

.notification-empty {
  margin: 0;
  padding: 24px 20px;
  color: #6b7280;
  font-size: 14px;
}

.notification-error {
  margin: 0;
  padding: 16px;
  color: #b91c1c;
  font-size: 13px;
}

.notification-view-all {
  padding: 10px 16px;
  color: #2563eb;
  font-size: 14px;
  font-weight: 600;
  text-align: center;
  text-decoration: none;
}

.notification-view-all:hover {
  background: #f9fafb;
}

/* User */

.user-menu {
  display: flex;
  align-items: center;

  gap: 10px;
}

.user-avatar {
  width: 38px;
  height: 38px;

  border-radius: 50%;

  background: #2563eb;
  color: white;

  display: flex;
  align-items: center;
  justify-content: center;

  font-weight: 600;
  overflow: hidden;
  flex-shrink: 0;
}

.user-avatar img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.user-info strong {
  display: block;

  font-size: 14px;

  color: #111827;
  max-width: 180px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.user-info span {
  display: block;

  margin-top: 2px;

  color: #6b7280;

  font-size: 12px;
}

/* =========================
   CONTENT
========================= */

.content {
  padding: 26px 28px 40px;
}

/* =========================
   MOBILE
========================= */

.mobile-menu-button {
  display: none;

  width: 38px;
  height: 38px;

  border: none;
  border-radius: 8px;

  background: transparent;

  font-size: 24px;

  cursor: pointer;

  color: #374151;
}

.mobile-menu-button:hover {
  background: #f3f4f6;
}

.mobile-overlay {
  display: none;
}

/* =========================
   TABLET
========================= */

@media (max-width: 900px) {

  .sidebar {
    transform: translateX(-100%);

    transition: transform 0.25s ease;

    box-shadow: 4px 0 20px rgba(0, 0, 0, 0.08);
  }

  .sidebar.sidebar-open {
    transform: translateX(0);
  }

  .main-area {
    margin-left: 0;
  }

  .mobile-menu-button {
    display: flex;
    align-items: center;
    justify-content: center;
  }

  .mobile-overlay {
    display: block;

    position: fixed;

    inset: 0;

    background: rgba(0, 0, 0, 0.35);

    z-index: 999;
  }

  .search-wrapper {
    width: 260px;
  }
}

/* =========================
   MOBILE
========================= */

@media (max-width: 600px) {

  .topbar {
    padding: 0 16px;

    gap: 12px;
  }

  .search-wrapper {
    flex: 1;

    width: auto;
  }

  .user-info {
    display: none;
  }

  .content {
    padding: 20px 16px 30px;
  }

  .topbar-right {
    gap: 10px;
  }

  .notification-panel {
    right: -48px;
  }
}
</style>