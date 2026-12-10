<template>
  <div class="settings-page">
    <!-- Page Header -->
    <div class="page-header">
      <div>
        <h1>Settings</h1>
        <p>Manage your account and application preferences.</p>
      </div>
    </div>

    <!-- Profile Settings -->
    <section class="settings-card">
      <div class="section-header">
        <div>
          <h2>Profile Information</h2>
          <p>Manage your first name, account photo, and email address.</p>
        </div>
      </div>

      <div class="form-grid">
        <div class="form-group">
          <label for="profile-first-name">First Name</label>
          <input
            id="profile-first-name"
            v-model.trim="firstName"
            type="text"
            maxlength="80"
            autocomplete="given-name"
            required
          />
        </div>

        <div class="form-group">
          <label>Email Address</label>
          <input :value="currentUser?.email ?? ''" type="email" readonly />
        </div>

        <div class="form-group">
          <label for="avatar-file">Profile Photo</label>
          <input
            id="avatar-file"
            type="file"
            accept="image/jpeg,image/png,image/webp"
            :disabled="isUploading"
            @change="selectAvatar"
          />
          <small>JPEG, PNG, or WebP. Maximum file size: 5 MB.</small>
        </div>
      </div>

      <div class="profile-preview">
        <div class="avatar">
          <img
            v-if="avatarUrl"
            :src="avatarUrl"
            alt="Your profile photo"
          />
          <span v-else>{{ initials }}</span>
        </div>

        <div>
          <strong>{{ firstName || 'Your account' }}</strong>
          <span>{{ currentUser?.email ?? '' }}</span>
          <span v-if="selectedFileName">{{ selectedFileName }}</span>
        </div>
      </div>

      <p v-if="isLoadingProfile" class="profile-message" role="status">
        Loading your profile…
      </p>
      <p v-if="profileError" class="profile-message is-error" role="alert">
        {{ profileError }}
      </p>
      <p v-else-if="profileMessage" class="profile-message is-success" role="status">
        {{ profileMessage }}
      </p>

      <div class="card-footer">
        <button
          class="secondary-btn"
          :disabled="isSavingProfile || isLoadingProfile || !firstName.trim()"
          @click="saveFirstName"
        >
          {{ isSavingProfile ? 'Saving…' : 'Save Name' }}
        </button>
        <button
          class="primary-btn"
          :disabled="!selectedAvatar || isUploading"
          @click="uploadSelectedAvatar"
        >
          {{ isUploading ? 'Uploading…' : 'Upload Photo' }}
        </button>
      </div>
    </section>

    <!-- Password -->
    <section class="settings-card">
      <div class="section-header">
        <div>
          <h2>Password</h2>
          <p>Change your password to keep your account secure.</p>
        </div>
      </div>

      <div class="form-grid">
        <div class="form-group">
          <label>Current Password</label>
          <input
            v-model="password.current"
            type="password"
            placeholder="Enter current password"
          />
        </div>

        <div class="form-group">
          <label>New Password</label>
          <input
            v-model="password.newPassword"
            type="password"
            placeholder="Enter new password"
          />
        </div>

        <div class="form-group">
          <label>Confirm New Password</label>
          <input
            v-model="password.confirmPassword"
            type="password"
            placeholder="Confirm new password"
          />
        </div>
      </div>

      <div class="card-footer">
        <button class="secondary-btn" @click="changePassword">
          Change Password
        </button>
      </div>
    </section>

    <!-- Notifications -->
    <section class="settings-card">
      <div class="section-header">
        <div>
          <h2>Notifications</h2>
          <p>Choose which notifications you want to receive.</p>
        </div>
      </div>

      <div class="settings-list">

        <div class="setting-row">
          <div>
            <strong>Email Notifications</strong>
            <span>Receive target-price alerts by email.</span>
          </div>

          <label class="switch">
            <input v-model="notifications.email" type="checkbox" />
            <span class="slider"></span>
          </label>
        </div>

        <div class="setting-row">
          <div>
            <strong>Browser Notifications</strong>
            <span>Receive target-price alerts on this browser.</span>
          </div>

          <label class="switch">
            <input
              v-model="notifications.browser"
              type="checkbox"
              @change="updateBrowserNotifications"
            />
            <span class="slider"></span>
          </label>
        </div>
      </div>

      <p v-if="notificationMessage" class="profile-message is-success">
        {{ notificationMessage }}
      </p>
      <p v-if="notificationError" class="profile-message is-error" role="alert">
        {{ notificationError }}
      </p>
      <div class="card-footer">
        <button class="primary-btn" :disabled="isSavingNotifications" @click="saveNotifications">
          {{ isSavingNotifications ? 'Saving...' : 'Save Notifications' }}
        </button>
      </div>
    </section>

    <!-- Appearance -->
    <section class="settings-card">
      <div class="section-header">
        <div>
          <h2>Appearance</h2>
          <p>Choose how PriceTrack looks on this browser.</p>
        </div>
      </div>

      <div class="form-grid appearance-grid">
        <div class="form-group">
          <label for="theme-choice">Theme</label>
          <select id="theme-choice" v-model="preferences.theme" @change="savePreferences">
            <option value="light">Light</option>
            <option value="dark">Dark</option>
            <option value="system">System Default</option>
          </select>
          <small>Changes apply immediately and are saved on this browser.</small>
        </div>
      </div>

      <p v-if="appearanceError" class="profile-message is-error" role="alert">
        {{ appearanceError }}
      </p>
      <p v-else-if="appearanceMessage" class="profile-message is-success" role="status">
        {{ appearanceMessage }}
      </p>
    </section>

    <!-- Danger Zone -->
    <section class="settings-card danger-card">
      <div class="section-header">
        <div>
          <h2>Danger Zone</h2>
          <p>Actions in this section can affect your account.</p>
        </div>
      </div>

      <div class="danger-row">
        <div>
          <strong>Deactivate Account</strong>
          <span>
            Temporarily disable your PriceTrack account.
          </span>
        </div>

        <button class="danger-btn" @click="deactivateAccount">
          Deactivate
        </button>
      </div>
    </section>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import {
  currentUser,
  getAvatarUrl,
  loadNotificationPreferences,
  loadCurrentUser,
  savePushSubscription,
  deletePushSubscription,
  updateCurrentUserProfile,
  updateNotificationPreferences,
  uploadAvatar,
} from '../services/api'
import { getThemePreference, saveThemePreference } from '../services/theme'

const firstName = ref('')
const selectedAvatar = ref(null)
const isUploading = ref(false)
const isSavingProfile = ref(false)
const profileError = ref('')
const profileMessage = ref('')
const isLoadingProfile = ref(true)

const selectedFileName = computed(() => selectedAvatar.value?.name ?? '')
const avatarUrl = computed(() => getAvatarUrl(currentUser.value?.avatar_url))

const password = reactive({
  current: '',
  newPassword: '',
  confirmPassword: ''
})

const notifications = reactive({
  email: true,
  browser: true,
})
const notificationMessage = ref('')
const notificationError = ref('')
const isSavingNotifications = ref(false)
let vapidPublicKey = ''
const appearanceMessage = ref('')
const appearanceError = ref('')

const preferences = reactive({
  theme: getThemePreference(),
})

const initials = computed(() => {
  const name = firstName.value.trim()
  return name.charAt(0).toUpperCase() || '?'
})

onMounted(async () => {
  try {
    const user = await loadCurrentUser()
    firstName.value = user.first_name ?? ''
    const notificationPreferences = await loadNotificationPreferences()
    notifications.email = notificationPreferences.email_notifications_enabled
    notifications.browser = notificationPreferences.browser_notifications_enabled
    vapidPublicKey = notificationPreferences.vapid_public_key ?? ''
  } catch (error) {
    profileError.value = error instanceof Error
      ? error.message
      : 'Unable to load your profile.'
  } finally {
    isLoadingProfile.value = false
  }
})

async function saveFirstName() {
  if (!firstName.value.trim() || isSavingProfile.value) return

  isSavingProfile.value = true
  profileError.value = ''
  profileMessage.value = ''
  try {
    const user = await updateCurrentUserProfile(firstName.value.trim())
    firstName.value = user.first_name ?? ''
    profileMessage.value = 'First name saved.'
  } catch (error) {
    profileError.value = error instanceof Error
      ? error.message
      : 'Unable to save your first name.'
  } finally {
    isSavingProfile.value = false
  }
}

function selectAvatar(event) {
  const file = event.target.files?.[0] ?? null
  selectedAvatar.value = null
  profileError.value = ''
  profileMessage.value = ''

  if (!file) return
  if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
    profileError.value = 'Choose a JPEG, PNG, or WebP image.'
    event.target.value = ''
    return
  }
  if (file.size > 5 * 1024 * 1024) {
    profileError.value = 'Avatar image must be 5 MB or smaller.'
    event.target.value = ''
    return
  }

  selectedAvatar.value = file
}

async function uploadSelectedAvatar() {
  if (!selectedAvatar.value || isUploading.value) return

  isUploading.value = true
  profileError.value = ''
  profileMessage.value = ''
  try {
    await uploadAvatar(selectedAvatar.value)
    selectedAvatar.value = null
    profileMessage.value = 'Profile photo updated.'
  } catch (error) {
    profileError.value = error instanceof Error
      ? error.message
      : 'Unable to upload your profile photo.'
  } finally {
    isUploading.value = false
  }
}

function changePassword() {
  if (!password.current || !password.newPassword) {
    alert('Please fill in all password fields.')
    return
  }

  if (password.newPassword !== password.confirmPassword) {
    alert('New passwords do not match.')
    return
  }

  console.log('Password changed')
  alert('Password changed successfully.')

  password.current = ''
  password.newPassword = ''
  password.confirmPassword = ''
}

function savePreferences() {
  appearanceMessage.value = ''
  appearanceError.value = ''
  try {
    saveThemePreference(preferences.theme)
    appearanceMessage.value = 'Theme saved.'
  } catch (error) {
    appearanceError.value = error instanceof Error
      ? error.message
      : 'Unable to save the theme.'
  }
}

async function saveNotifications() {
  if (isSavingNotifications.value) return
  isSavingNotifications.value = true
  notificationError.value = ''
  notificationMessage.value = ''
  try {
    await updateNotificationPreferences({
      email_notifications_enabled: notifications.email,
      browser_notifications_enabled: notifications.browser,
    })
    notificationMessage.value = 'Notification preferences saved.'
  } catch (error) {
    notificationError.value = error instanceof Error
      ? error.message
      : 'Unable to save notification preferences.'
  } finally {
    isSavingNotifications.value = false
  }
}

async function updateBrowserNotifications() {
  notificationError.value = ''
  notificationMessage.value = ''
  if (!notifications.browser) {
    try {
      const registration = await navigator.serviceWorker.ready
      const subscription = await registration.pushManager.getSubscription()
      if (subscription) {
        await deletePushSubscription(subscription.endpoint)
        await subscription.unsubscribe()
      }
    } catch (error) {
      notificationError.value = 'Unable to disable browser notifications.'
    }
    return
  }

  if (!('serviceWorker' in navigator) || !('PushManager' in window)) {
    notifications.browser = false
    notificationError.value = 'Browser push notifications are not supported here.'
    return
  }
  if (!vapidPublicKey) {
    notifications.browser = false
    notificationError.value = 'Browser push is not configured on the server.'
    return
  }

  try {
    const permission = await Notification.requestPermission()
    if (permission !== 'granted') {
      notifications.browser = false
      notificationError.value = 'Notification permission was not granted.'
      return
    }
    const registration = await navigator.serviceWorker.ready
    let subscription = await registration.pushManager.getSubscription()
    if (!subscription) {
      subscription = await registration.pushManager.subscribe({
        userVisibleOnly: true,
        applicationServerKey: urlBase64ToUint8Array(vapidPublicKey),
      })
    }
    await savePushSubscription(subscription.toJSON())
    notificationMessage.value = 'Browser notifications enabled.'
  } catch (error) {
    notifications.browser = false
    notificationError.value = error instanceof Error
      ? error.message
      : 'Unable to enable browser notifications.'
  }
}

function urlBase64ToUint8Array(base64String) {
  const padding = '='.repeat((4 - (base64String.length % 4)) % 4)
  const base64 = (base64String + padding).replace(/-/g, '+').replace(/_/g, '/')
  const raw = atob(base64)
  return Uint8Array.from([...raw].map(character => character.charCodeAt(0)))
}

function deactivateAccount() {
  const confirmed = confirm(
    'Are you sure you want to deactivate your account?'
  )

  if (confirmed) {
    console.log('Account deactivation requested')
  }
}
</script>

<style scoped>
.settings-page {
  padding: 24px 28px 48px;
  max-width: 960px;
  margin: 0 auto;
  font-family: system-ui, 'Segoe UI', sans-serif;
}

/* Header */

.page-header {
  margin-bottom: 20px;
}

.page-header h1 {
  margin: 0 0 8px;
  font-size: 28px;
  font-weight: 700;
  color: var(--app-text);
}

.page-header p {
  margin: 0;
  color: var(--app-muted);
  font-size: 16px;
}

/* Cards */

.settings-card {
  background: var(--app-surface);
  border: 1px solid var(--app-border);
  border-radius: 12px;
  margin-bottom: 16px;
  overflow: hidden;
}

.section-header {
  padding: 18px 22px;
  border-bottom: 1px solid var(--app-border);
}

.section-header h2 {
  margin: 0 0 6px;
  font-size: 20px;
  color: var(--app-text);
}

.section-header p {
  margin: 0;
  color: var(--app-muted);
  font-size: 14px;
}

/* Forms */

.form-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
  padding: 18px 22px;
}

.appearance-grid {
  grid-template-columns: minmax(0, 360px);
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.form-group label {
  font-size: 14px;
  font-weight: 600;
  color: var(--app-text);
}

.form-group input,
.form-group select {
  height: 42px;
  border: 1px solid var(--app-border);
  border-radius: 8px;
  padding: 0 12px;
  font-family: inherit;
  font-size: 15px;
  color: var(--app-text);
  background: var(--app-input);
  outline: none;
}

.form-group input[type='file'] {
  height: auto;
  min-height: 46px;
  padding: 10px 12px;
}

.form-group input[readonly] {
  background: var(--app-surface-muted);
}

.form-group small {
  color: var(--app-muted);
  font-size: 12px;
}

.form-group input:focus,
.form-group select:focus {
  border-color: #2864dc;
  box-shadow: 0 0 0 3px rgba(40, 100, 220, 0.08);
}

/* Profile */

.profile-preview {
  margin: 0 22px 18px;
  padding: 14px;
  background: var(--app-surface-muted);
  border-radius: 10px;
  display: flex;
  align-items: center;
  gap: 14px;
}

.avatar {
  width: 52px;
  height: 52px;
  border-radius: 50%;
  background: #2864dc;
  color: white;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  font-size: 18px;
  overflow: hidden;
  flex-shrink: 0;
}

.avatar img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.profile-message {
  margin: 0 22px 16px;
  font-size: 14px;
}

.profile-message.is-error {
  color: #b42318;
}

.profile-message.is-success {
  color: #067647;
}

.primary-btn:disabled {
  cursor: not-allowed;
  opacity: 0.6;
}

.profile-preview div:last-child {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.profile-preview strong {
  color: var(--app-text);
  font-size: 16px;
}

.profile-preview span {
  color: var(--app-muted);
  font-size: 14px;
}

/* Footer */

.card-footer {
  padding: 14px 22px;
  border-top: 1px solid var(--app-border);
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}

/* Buttons */

.primary-btn,
.secondary-btn,
.danger-btn {
  border: none;
  border-radius: 8px;
  padding: 11px 20px;
  font-family: inherit;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
}

.primary-btn {
  background: #2864dc;
  color: white;
}

.primary-btn:hover {
  background: #1f56c2;
}

.secondary-btn {
  background: #eef4ff;
  color: #2864dc;
}

.secondary-btn:hover {
  background: #e1ebff;
}

/* Notification settings */

.settings-list {
  padding: 6px 22px;
}

.setting-row {
  min-height: 64px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  border-bottom: 1px solid #edf1f5;
}

.setting-row:last-child {
  border-bottom: none;
}

.setting-row div {
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.setting-row strong {
  font-size: 15px;
  color: var(--app-text);
}

.setting-row span {
  font-size: 13px;
  color: var(--app-muted);
}

/* Switch */

.switch {
  position: relative;
  width: 48px;
  height: 26px;
  flex-shrink: 0;
}

.switch input {
  opacity: 0;
  width: 0;
  height: 0;
}

.slider {
  position: absolute;
  inset: 0;
  background: #cbd5e1;
  border-radius: 30px;
  cursor: pointer;
  transition: 0.2s;
}

.slider::before {
  content: '';
  position: absolute;
  width: 20px;
  height: 20px;
  left: 3px;
  top: 3px;
  background: white;
  border-radius: 50%;
  transition: 0.2s;
}

.switch input:checked + .slider {
  background: #2864dc;
}

.switch input:checked + .slider::before {
  transform: translateX(22px);
}

/* Danger */

.danger-card {
  border-color: #fecaca;
}

.danger-card .section-header {
  background: #fffafa;
}

.danger-card h2 {
  color: #b91c1c;
}

.danger-row {
  padding: 18px 22px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
}

.danger-row div {
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.danger-row strong {
  color: #374151;
  font-size: 15px;
}

.danger-row span {
  color: #7a8494;
  font-size: 13px;
}

.danger-btn {
  color: #dc2626;
  background: #fff1f2;
  border: 1px solid #fecaca;
}

.danger-btn:hover {
  background: #fee2e2;
}

/* Responsive */

@media (max-width: 800px) {
  .settings-page {
    padding: 20px 16px 36px;
  }

  .form-grid {
    grid-template-columns: 1fr;
  }

  .danger-row {
    align-items: flex-start;
    flex-direction: column;
  }

  .card-footer {
    justify-content: flex-start;
  }
}
</style>