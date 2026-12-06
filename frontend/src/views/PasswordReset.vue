<template>
  <main class="reset-page">
    <section class="reset-card" aria-labelledby="reset-title">
      <router-link to="/login" class="reset-brand">
        <strong>PriceTrack</strong>
      </router-link>
      <h1 id="reset-title">Reset your password</h1>
      <p>Choose a new password for your account.</p>

      <form @submit.prevent="submitReset">
        <label for="new-password">New password</label>
        <input
          id="new-password"
          v-model="newPassword"
          type="password"
          minlength="8"
          maxlength="128"
          autocomplete="new-password"
          required
        />

        <label for="confirm-password">Confirm new password</label>
        <input
          id="confirm-password"
          v-model="confirmPassword"
          type="password"
          minlength="8"
          maxlength="128"
          autocomplete="new-password"
          required
        />

        <p v-if="errorMessage" class="reset-message is-error" role="alert">
          {{ errorMessage }}
        </p>
        <p v-else-if="successMessage" class="reset-message is-success" role="status">
          {{ successMessage }}
        </p>

        <button type="submit" :disabled="isSubmitting || !token">
          {{ isSubmitting ? 'Resetting...' : 'Reset password' }}
        </button>
      </form>

      <router-link class="back-link" to="/register?mode=signin">
        Back to sign in
      </router-link>
    </section>
  </main>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()
const token = computed(() => {
  const value = route.query.token
  return typeof value === 'string' ? value : ''
})
const newPassword = ref('')
const confirmPassword = ref('')
const isSubmitting = ref(false)
const errorMessage = ref('')
const successMessage = ref('')
const apiBaseUrl = (
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000'
).replace(/\/$/, '')

async function submitReset() {
  errorMessage.value = ''
  successMessage.value = ''
  if (newPassword.value !== confirmPassword.value) {
    errorMessage.value = 'Passwords do not match.'
    return
  }
  if (!token.value) {
    errorMessage.value = 'This password reset link is missing its token.'
    return
  }

  isSubmitting.value = true
  try {
    const response = await fetch(
      `${apiBaseUrl}/api/v1/auth/password-reset/confirm`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          token: token.value,
          new_password: newPassword.value,
        }),
      },
    )
    const result = await response.json()
    if (!response.ok) {
      throw new Error(
        typeof result.detail === 'string'
          ? result.detail
          : 'Unable to reset your password.',
      )
    }
    successMessage.value = result.message
    newPassword.value = ''
    confirmPassword.value = ''
  } catch (error) {
    errorMessage.value = error instanceof Error
      ? error.message
      : 'Unable to reset your password.'
  } finally {
    isSubmitting.value = false
  }
}
</script>

<style scoped>
.reset-page {
  min-height: 100vh;
  display: grid;
  place-items: center;
  padding: 24px;
  background: #071a3d;
  font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
}

.reset-card {
  width: min(440px, 100%);
  padding: 32px;
  border: 1px solid #1d3966;
  border-radius: 14px;
  background: #0b2148;
  color: #edf4ff;
}

.reset-brand {
  color: #edf4ff;
  text-decoration: none;
}

.reset-card h1 {
  margin: 24px 0 8px;
}

.reset-card > p {
  margin: 0 0 24px;
  color: #a9b8d1;
}

.reset-card form {
  display: grid;
  gap: 10px;
}

.reset-card label {
  margin-top: 6px;
  font-size: 14px;
  font-weight: 600;
}

.reset-card input {
  height: 46px;
  border: 1px solid #315486;
  border-radius: 8px;
  padding: 0 12px;
  background: #102a52;
  color: #edf4ff;
}

.reset-card button {
  height: 46px;
  margin-top: 10px;
  border: 0;
  border-radius: 8px;
  background: #2777ff;
  color: white;
  cursor: pointer;
  font-weight: 700;
}

.reset-card button:disabled {
  opacity: 0.6;
  cursor: default;
}

.reset-message {
  margin: 8px 0 0;
  font-size: 14px;
}

.is-error {
  color: #fda4af;
}

.is-success {
  color: #86efac;
}

.back-link {
  display: inline-block;
  margin-top: 20px;
  color: #73aaff;
}
</style>
