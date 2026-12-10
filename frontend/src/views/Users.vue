<template>
  <div class="users-page">

    <!-- Page Header -->
    <div class="page-header">
      <div>
        <h1>Users</h1>
        <p>Manage registered accounts and their access to PriceTrack.</p>
      </div>

      <button class="add-user-btn" :disabled="loading" @click="openAddUser">
        + Add User
      </button>
    </div>

    <!-- Stats -->
    <div class="stats-grid">
      <div class="stat-card">
        <span>Total Users</span>
        <strong>{{ loading || error ? '—' : users.length }}</strong>
      </div>

      <div class="stat-card">
        <span>Active Users</span>
        <strong>{{ loading || error ? '—' : activeUsers }}</strong>
      </div>

      <div class="stat-card">
        <span>Administrators</span>
        <strong>{{ loading || error ? '—' : adminUsers }}</strong>
      </div>

      <div class="stat-card">
        <span>Inactive Users</span>
        <strong>{{ loading || error ? '—' : inactiveUsers }}</strong>
      </div>
    </div>

    <!-- Users Card -->
    <div class="users-card">

      <!-- Toolbar -->
      <div class="users-toolbar">

        <div class="search-box">
          <span><font-awesome-icon icon="magnifying-glass" aria-hidden="true" /></span>

          <input
            v-model="searchQuery"
            type="text"
            placeholder="Search users..."
          />
        </div>

        <select v-model="roleFilter">
          <option value="all">All Roles</option>
          <option value="admin">Admin</option>
          <option value="user">User</option>
        </select>

        <select v-model="statusFilter">
          <option value="all">All Status</option>
          <option value="Active">Active</option>
          <option value="Inactive">Inactive</option>
        </select>

      </div>

      <!-- Table -->
      <div class="table-wrapper">

        <table>

          <thead>
            <tr>
              <th>User</th>
              <th>Email</th>
              <th>Role</th>
              <th>Status</th>
              <th>Joined</th>
              <th>Actions</th>
            </tr>
          </thead>

          <tbody>

            <tr
              v-for="user in filteredUsers"
              :key="user.id"
            >

              <td>
                <div class="user-info">

                  <div class="avatar">
                    {{ getInitials(user.first_name) }}
                  </div>

                  <div>
                    <strong>{{ user.first_name || 'Unnamed user' }}</strong>
                  </div>

                </div>
              </td>

              <td class="email">
                {{ user.email }}
              </td>

              <td>
                <span
                  :class="[
                    'role-badge',
                    user.role
                  ]"
                >
                  {{ roleLabel(user.role) }}
                </span>
              </td>

              <td>
                <span
                  :class="[
                    'status-badge',
                    user.is_active ? 'active' : 'inactive'
                  ]"
                >
                  <span class="status-dot"></span>
                  {{ user.is_active ? 'Active' : 'Inactive' }}
                </span>
              </td>

              <td>
                {{ formatDate(user.created_at) }}
              </td>

              <td>
                <div class="actions">

                  <button
                    class="action-btn"
                    @click="editUser(user)"
                    :disabled="saving"
                  >
                    Edit
                  </button>

                  <button
                    class="delete-btn"
                    @click="deleteUser(user.id)"
                    :disabled="saving || user.id === currentUser?.id"
                    :title="user.id === currentUser?.id ? 'You cannot delete your own account here.' : ''"
                  >
                    {{ user.id === currentUser?.id ? 'You' : 'Delete' }}
                  </button>

                </div>
              </td>

            </tr>

            <tr v-if="!loading && !error && filteredUsers.length === 0">
              <td colspan="6" class="empty-state">
                No users found.
              </td>
            </tr>

          </tbody>

        </table>

      </div>

      <p v-if="loading" class="page-state" role="status">Loading users...</p>
      <p v-if="error" class="page-error" role="alert">{{ error }}</p>
      <p v-if="successMessage" class="page-success" role="status">{{ successMessage }}</p>

    </div>

    <!-- Add / Edit Modal -->
    <div
      v-if="showModal"
      class="modal-overlay"
      @click.self="closeModal"
    >

      <div class="modal" role="dialog" aria-modal="true" aria-labelledby="user-form-title">

        <div class="modal-header">
          <div>
            <h2 id="user-form-title">
              {{ editingUser ? 'Edit User' : 'Add User' }}
            </h2>

            <p>
              {{
                editingUser
                  ? 'Update user information.'
                  : 'Create a new PriceTrack user.'
              }}
            </p>
          </div>

          <button
            type="button"
            class="close-btn"
            @click="closeModal"
          >
            ×
          </button>
        </div>

        <form @submit.prevent="saveUser">

          <p v-if="formError" class="page-error" role="alert">{{ formError }}</p>

          <div class="form-group">
            <label for="user-name">Name</label>

            <input
              id="user-name"
              v-model="form.first_name"
              type="text"
              placeholder="Enter full name"
              required
            />
          </div>

          <div class="form-group">
            <label for="user-email">Email</label>

            <input
              id="user-email"
              v-model="form.email"
              type="email"
              placeholder="Enter email address"
              required
            />
          </div>

          <div v-if="!editingUser" class="form-group">
            <label for="user-password">Initial Password</label>
            <input
              id="user-password"
              v-model="form.password"
              type="password"
              minlength="8"
              maxlength="128"
              autocomplete="new-password"
              required
            />
          </div>

          <div class="form-row">

            <div class="form-group">
              <label>Role</label>

              <select v-model="form.role">
                <option value="user">User</option>
                <option value="admin">Admin</option>
              </select>
            </div>

            <div class="form-group">
              <label>Status</label>

              <select v-model="form.is_active">
                <option :value="true">Active</option>
                <option :value="false">Inactive</option>
              </select>
            </div>

          </div>

          <div class="modal-actions">

            <button
              type="button"
              class="cancel-btn"
              @click="closeModal"
              :disabled="saving"
            >
              Cancel
            </button>

            <button
              type="submit"
              class="save-btn"
              :disabled="saving"
            >
              {{ saving ? 'Saving...' : editingUser ? 'Save Changes' : 'Add User' }}
            </button>

          </div>

        </form>

      </div>

    </div>

  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import {
  createAdminUser,
  currentUser,
  deleteAdminUser,
  listAdminUsers,
  updateAdminUser,
} from '../services/api'

const users = ref([])
const loading = ref(true)
const saving = ref(false)
const error = ref('')
const formError = ref('')
const successMessage = ref('')
const searchQuery = ref('')
const roleFilter = ref('all')
const statusFilter = ref('all')
const showModal = ref(false)
const editingUser = ref(null)

const form = reactive({
  first_name: '',
  email: '',
  password: '',
  role: 'user',
  is_active: true,
})

onMounted(loadUsers)

const filteredUsers = computed(() => {
  return users.value.filter(user => {

    const matchesSearch =
      (user.first_name ?? '').toLowerCase().includes(
        searchQuery.value.toLowerCase()
      ) ||
      user.email.toLowerCase().includes(
        searchQuery.value.toLowerCase()
      )

    const matchesRole =
      roleFilter.value === 'all' ||
      user.role === roleFilter.value

    const matchesStatus =
      statusFilter.value === 'all' ||
      (statusFilter.value === 'Active' ? user.is_active : !user.is_active)

    return (
      matchesSearch &&
      matchesRole &&
      matchesStatus
    )
  })
})

const activeUsers = computed(() =>
  users.value.filter(
    user => user.is_active
  ).length
)

const inactiveUsers = computed(() =>
  users.value.filter(
    user => !user.is_active
  ).length
)

const adminUsers = computed(() =>
  users.value.filter(
    user => user.role === 'admin'
  ).length
)

function getInitials(name) {
  return (name ?? '')
    .split(' ')
    .map(word => word[0])
    .join('')
    .substring(0, 2)
    .toUpperCase()
}

function openAddUser() {
  editingUser.value = null
  form.first_name = ''
  form.email = ''
  form.password = ''
  form.role = 'user'
  form.is_active = true
  formError.value = ''
  showModal.value = true
}

function editUser(user) {
  editingUser.value = user
  form.first_name = user.first_name ?? ''
  form.email = user.email
  form.password = ''
  form.role = user.role
  form.is_active = user.is_active
  formError.value = ''
  showModal.value = true
}

async function loadUsers() {
  loading.value = true
  error.value = ''
  try {
    const result = await listAdminUsers()
    if (!Array.isArray(result)) {
      throw new Error('The server returned an invalid user list.')
    }
    users.value = result
    return true
  } catch (requestError) {
    error.value = requestError instanceof Error
      ? requestError.message
      : 'Could not load users.'
    return false
  } finally {
    loading.value = false
  }
}

async function saveUser() {
  formError.value = ''
  successMessage.value = ''
  saving.value = true
  try {
    const changes = {
      first_name: form.first_name.trim(),
      email: form.email.trim(),
      role: form.role,
      is_active: form.is_active,
    }
    const savedUser = editingUser.value
      ? await updateAdminUser(editingUser.value.id, changes)
      : await createAdminUser({ ...changes, password: form.password })
    if (savedUser.id === currentUser.value?.id) {
      currentUser.value = savedUser
    }
    showModal.value = false
    editingUser.value = null
    if (await loadUsers()) successMessage.value = 'User saved.'
  } catch (requestError) {
    formError.value = requestError instanceof Error
      ? requestError.message
      : 'Could not save this user.'
  } finally {
    saving.value = false
  }
}

async function deleteUser(userId) {
  if (!window.confirm('Are you sure you want to delete this user?')) return

  error.value = ''
  successMessage.value = ''
  saving.value = true
  try {
    await deleteAdminUser(userId)
    if (await loadUsers()) successMessage.value = 'User deleted.'
  } catch (requestError) {
    error.value = requestError instanceof Error
      ? requestError.message
      : 'Could not delete this user.'
  } finally {
    saving.value = false
  }
}

function closeModal() {
  if (saving.value) return
  showModal.value = false
  editingUser.value = null
  formError.value = ''
}

function roleLabel(role) {
  return role === 'admin' ? 'Admin' : 'User'
}

function formatDate(value) {
  const date = new Date(value)
  return Number.isNaN(date.getTime())
    ? 'Unknown'
    : new Intl.DateTimeFormat(undefined, { dateStyle: 'medium' }).format(date)
}
</script>

<style scoped>

.users-page {
  min-height: 100vh;
  padding: 48px;
  background: #f8fafc;
  color: #111827;
}

/* Header */

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 32px;
}

.page-header h1 {
  margin: 0;
  font-size: 42px;
  font-weight: 700;
}

.page-header p {
  margin: 8px 0 0;
  color: #64748b;
  font-size: 18px;
}

.add-user-btn {
  border: none;
  background: #2563eb;
  color: white;
  padding: 13px 20px;
  border-radius: 8px;
  font-family: inherit;
  font-size: 15px;
  font-weight: 600;
  cursor: pointer;
}

.add-user-btn:hover {
  background: #1d4ed8;
}

.add-user-btn:disabled,
.action-btn:disabled,
.delete-btn:disabled,
.save-btn:disabled,
.cancel-btn:disabled {
  cursor: not-allowed;
  opacity: 0.55;
}

.page-state,
.page-error,
.page-success {
  padding: 16px 20px;
  font-size: 14px;
}

.page-state {
  color: #64748b;
}

.page-error {
  color: #b91c1c;
}

.page-success {
  color: #047857;
}

/* Stats */

.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 18px;
  margin-bottom: 24px;
}

.stat-card {
  background: white;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  padding: 24px;
}

.stat-card span {
  color: #64748b;
  font-size: 14px;
}

.stat-card strong {
  display: block;
  margin-top: 8px;
  font-size: 30px;
}

/* Main card */

.users-card {
  background: white;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  overflow: hidden;
}

/* Toolbar */

.users-toolbar {
  display: flex;
  gap: 14px;
  padding: 20px;
  border-bottom: 1px solid #e5e7eb;
}

.search-box {
  flex: 1;
  max-width: 420px;
  display: flex;
  align-items: center;
  gap: 10px;
  border: 1px solid #d1d5db;
  border-radius: 8px;
  padding: 0 14px;
}

.search-box span {
  color: #64748b;
  font-size: 22px;
}

.search-box input {
  width: 100%;
  border: none;
  outline: none;
  padding: 12px 0;
  font-family: inherit;
  font-size: 15px;
}

.users-toolbar select {
  border: 1px solid #d1d5db;
  border-radius: 8px;
  padding: 0 14px;
  background: white;
  font-family: inherit;
  font-size: 14px;
}

/* Table */

.table-wrapper {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
}

th {
  padding: 16px 20px;
  text-align: left;
  background: #f8fafc;
  color: #64748b;
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 0.04em;
}

td {
  padding: 18px 20px;
  border-top: 1px solid #f1f5f9;
  font-size: 14px;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 12px;
}

.avatar {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  background: #dbeafe;
  color: #2563eb;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  font-size: 13px;
}

.email {
  color: #64748b;
}

/* Badges */

.role-badge,
.status-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 5px 10px;
  border-radius: 20px;
  font-size: 12px;
  font-weight: 600;
}

.role-badge.admin {
  background: #ede9fe;
  color: #6d28d9;
}

.role-badge.user {
  background: #eff6ff;
  color: #2563eb;
}

.status-badge.active {
  background: #f0fdf4;
  color: #15803d;
}

.status-badge.inactive {
  background: #fef2f2;
  color: #dc2626;
}

.status-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: currentColor;
}

/* Actions */

.actions {
  display: flex;
  gap: 8px;
}

.action-btn,
.delete-btn {
  border: none;
  background: none;
  cursor: pointer;
  font-family: inherit;
  font-weight: 600;
  font-size: 13px;
}

.action-btn {
  color: #2563eb;
}

.delete-btn {
  color: #dc2626;
}

/* Empty */

.empty-state {
  text-align: center;
  padding: 50px;
  color: #64748b;
}

/* Modal */

.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(15, 23, 42, 0.45);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.modal {
  width: 500px;
  max-width: calc(100% - 30px);
  background: white;
  border-radius: 14px;
  padding: 28px;
  box-shadow: 0 20px 50px rgba(0, 0, 0, 0.15);
}

.modal-header {
  display: flex;
  justify-content: space-between;
  margin-bottom: 25px;
}

.modal-header h2 {
  margin: 0;
  font-size: 26px;
}

.modal-header p {
  margin: 5px 0 0;
  color: #64748b;
}

.close-btn {
  border: none;
  background: none;
  font-size: 28px;
  cursor: pointer;
  color: #64748b;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 7px;
  margin-bottom: 18px;
}

.form-group label {
  font-size: 13px;
  font-weight: 600;
}

.form-group input,
.form-group select {
  padding: 12px;
  border: 1px solid #d1d5db;
  border-radius: 7px;
  outline: none;
  font-family: inherit;
}

.form-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 15px;
}

.modal-actions {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  margin-top: 25px;
}

.cancel-btn,
.save-btn {
  padding: 11px 18px;
  border-radius: 7px;
  font-family: inherit;
  font-weight: 600;
  cursor: pointer;
}

.cancel-btn {
  background: white;
  border: 1px solid #d1d5db;
}

.save-btn {
  border: none;
  background: #2563eb;
  color: white;
}

/* Responsive */

@media (max-width: 900px) {

  .users-page {
    padding: 25px;
  }

  .stats-grid {
    grid-template-columns: repeat(2, 1fr);
  }

}

@media (max-width: 600px) {

  .page-header {
    flex-direction: column;
    gap: 15px;
  }

  .stats-grid {
    grid-template-columns: 1fr;
  }

  .users-toolbar {
    flex-direction: column;
  }

  .search-box {
    max-width: none;
  }

  .users-toolbar select {
    min-height: 42px;
  }

  .form-row {
    grid-template-columns: 1fr;
  }

}

</style>