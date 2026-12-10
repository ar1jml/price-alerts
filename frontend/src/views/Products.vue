<template>
  <div class="products-page">
    <div class="page-header">
      <div>
        <h1>Products</h1>
        <p>Track product links and the prices you want to pay.</p>
      </div>

      <button class="add-btn" type="button" @click="openCreateDialog">
        + Add Product Watch
      </button>
    </div>

    <div class="stats-grid">
      <div class="stat-card">
        <div class="stat-icon"><font-awesome-icon icon="box" aria-hidden="true" /></div>
        <div>
          <span>Total Watches</span>
          <strong>{{ watches.length }}</strong>
        </div>
      </div>

      <div class="stat-card">
        <div class="stat-icon"><font-awesome-icon icon="eye" aria-hidden="true" /></div>
        <div>
          <span>Active</span>
          <strong>{{ activeWatches }}</strong>
        </div>
      </div>

      <div class="stat-card">
        <div class="stat-icon"><font-awesome-icon icon="pause" aria-hidden="true" /></div>
        <div>
          <span>Paused</span>
          <strong>{{ pausedWatches }}</strong>
        </div>
      </div>
    </div>

    <div class="filters">
      <input
        v-model="searchQuery"
        type="text"
        aria-label="Search product watches"
        placeholder="Search watches..."
      />

      <select v-model="selectedStatus" aria-label="Filter by status">
        <option value="all">All statuses</option>
        <option value="active">Active</option>
        <option value="paused">Paused</option>
      </select>
    </div>

    <p v-if="error" class="error-message" role="alert">
      {{ error }}
      <button v-if="!loading && watches.length === 0" type="button" @click="loadWatches">
        Retry
      </button>
    </p>

    <div v-if="loading" class="loading-state" role="status">
      Loading product watches...
    </div>

    <div class="table-card">
      <div class="table-header">
        <h2>Product Watches</h2>
        <span>{{ filteredWatches.length }} watches</span>
      </div>

      <div v-if="!loading" class="table-wrapper">
        <table>
          <thead>
            <tr>
              <th>Product</th>
              <th>Product Link</th>
              <th>Current Price</th>
              <th>Target Price</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>

          <tbody>
            <tr
              v-for="watch in filteredWatches"
              :key="watch.id"
            >
              <td>
                <div class="product-info">
                  <div class="product-image">
                    {{ watch.name.charAt(0).toUpperCase() }}
                  </div>
                  <strong>{{ watch.name }}</strong>
                </div>
              </td>

              <td>
                <a
                  class="product-link"
                  :href="watch.product_url"
                  target="_blank"
                  rel="noopener noreferrer"
                  :title="watch.product_url"
                >
                  {{ watch.product_url }}
                </a>
              </td>

              <td>
                <strong v-if="latestPrices[watch.id]">
                  {{ formatObservedPrice(latestPrices[watch.id]) }}
                </strong>
                <span v-else aria-label="No price loaded">—</span>
                <small v-if="!supportsPriceChecks(watch)" class="last-checked">
                  Automatic checks are not available for this store yet.
                </small>
                <small v-if="latestPrices[watch.id]" class="last-checked">
                  Checked {{ formatObservedAt(latestPrices[watch.id].observed_at) }}
                </small>
              </td>

              <td><strong>{{ formatTargetPrice(watch) }}</strong></td>

              <td>
                <span
                  :class="[
                    'status',
                    watch.is_active ? 'active' : 'paused'
                  ]"
                >
                  {{ watch.is_active ? 'Active' : 'Paused' }}
                </span>
              </td>

              <td>
                <div class="actions">
                  <button
                    type="button"
                    class="action-btn check-price-btn"
                    :disabled="checkingWatchId === watch.id || !supportsPriceChecks(watch)"
                    :title="supportsPriceChecks(watch) ? '' : 'Automatic price checks are only available for eBay US listings.'"
                    @click="checkPrice(watch)"
                  >
                    {{ checkingWatchId === watch.id ? 'Checking...' : 'Check Price' }}
                  </button>
                  <button
                    type="button"
                    class="action-btn history-btn"
                    @click="openPriceHistory(watch)"
                  >
                    History
                  </button>
                  <button
                    type="button"
                    class="action-btn edit-btn"
                    @click="openEditDialog(watch)"
                  >
                    Edit
                  </button>
                  <button
                    type="button"
                    class="action-btn"
                    @click="toggleWatch(watch)"
                  >
                    {{ watch.is_active ? 'Pause' : 'Resume' }}
                  </button>
                  <button
                    type="button"
                    class="action-btn delete-btn"
                    @click="removeWatch(watch)"
                  >
                    Delete
                  </button>
                </div>
              </td>
            </tr>

            <tr v-if="!loading && !error && filteredWatches.length === 0">
              <td colspan="6" class="empty">
                {{ watches.length ? 'No watches match your filters.' : 'No product watches yet. Add one to get started.' }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <div
      v-if="showModal"
      class="modal-overlay"
      @click.self="closeDialog"
    >
      <div class="modal" role="dialog" aria-modal="true" aria-labelledby="watch-form-title">
        <div class="modal-header">
          <h2 id="watch-form-title">
            {{ editingWatch ? 'Edit Product Watch' : 'Add Product Watch' }}
          </h2>

          <button
            type="button"
            class="close-btn"
            aria-label="Close dialog"
            @click="closeDialog"
          >
            ×
          </button>
        </div>

        <form @submit.prevent="saveWatch">
          <p v-if="formError" class="error-message" role="alert">{{ formError }}</p>

          <div class="form-group">
            <label for="watch-name">Product Name</label>
            <input
              id="watch-name"
              v-model="watchForm.name"
              type="text"
              placeholder="Enter product name"
              maxlength="200"
              required
            />
          </div>

          <div class="form-group">
            <label for="watch-url">Product URL</label>
            <input
              id="watch-url"
              v-model="watchForm.product_url"
              type="url"
              placeholder="https://example.com/product"
              maxlength="2048"
              required
            />
            <small class="form-help">
              You can save a URL from any store. Automatic price checks currently support eBay US only.
            </small>
          </div>

          <div class="form-group">
            <label for="watch-target-price">Target Price</label>
            <input
              id="watch-target-price"
              v-model="watchForm.target_price"
              type="number"
              step="0.01"
              min="0.01"
              placeholder="Enter your target price"
              required
            />
          </div>

          <div class="form-group">
            <label for="watch-currency">Currency Code</label>
            <input
              id="watch-currency"
              v-model="watchForm.currency"
              type="text"
              placeholder="USD"
              minlength="3"
              maxlength="3"
              pattern="[A-Za-z]{3}"
              title="Enter a 3-letter currency code, such as USD."
              required
            />
          </div>

          <button type="submit" class="submit-btn" :disabled="saving">
            {{ saving ? 'Saving...' : editingWatch ? 'Save Changes' : 'Add Watch' }}
          </button>
        </form>
      </div>
    </div>

    <div
      v-if="showHistoryModal"
      class="modal-overlay"
      @click.self="closePriceHistory"
    >
      <div
        class="modal history-modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="price-history-title"
      >
        <div class="modal-header">
          <div>
            <h2 id="price-history-title">Price History</h2>
            <p v-if="historyWatch">{{ historyWatch.name }}</p>
          </div>
          <button
            type="button"
            class="close-btn"
            aria-label="Close price history"
            @click="closePriceHistory"
          >
            ×
          </button>
        </div>

        <p v-if="historyLoading" class="loading-state" role="status">
          Loading price history...
        </p>
        <p v-if="historyError" class="error-message" role="alert">
          {{ historyError }}
        </p>
        <div v-if="!historyLoading && !historyError" class="history-table-wrapper">
          <table v-if="priceHistory.length">
            <thead>
              <tr>
                <th>Observed</th>
                <th>Listing</th>
                <th>Price</th>
                <th>Source</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="observation in priceHistory" :key="observation.id">
                <td>{{ formatObservedAt(observation.observed_at) }}</td>
                <td>
                  <a
                    class="product-link"
                    :href="observation.product_url"
                    target="_blank"
                    rel="noopener noreferrer"
                  >
                    {{ observation.product_url }}
                  </a>
                </td>
                <td>{{ formatObservedPrice(observation) }}</td>
                <td>{{ observation.source }}</td>
              </tr>
            </tbody>
          </table>
          <p v-else class="empty">No price checks recorded yet.</p>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import {
  checkProductWatchPrice,
  createProductWatch,
  deleteProductWatch,
  listProductWatchPriceHistory,
  listProductWatches,
  setProductWatchActive,
  updateProductWatch,
} from '../services/api'

const watches = ref([])
const loading = ref(true)
const saving = ref(false)
const error = ref('')
const formError = ref('')
const searchQuery = ref('')
const selectedStatus = ref('all')
const showModal = ref(false)
const editingWatch = ref(null)
const watchForm = ref(emptyWatchForm())
const checkingWatchId = ref(null)
const latestPrices = ref({})
const showHistoryModal = ref(false)
const historyWatch = ref(null)
const historyLoading = ref(false)
const historyError = ref('')
const priceHistory = ref([])

const filteredWatches = computed(() => {
  const query = searchQuery.value.trim().toLowerCase()
  return watches.value.filter(watch => {
    const matchesQuery =
      !query ||
      watch.name.toLowerCase().includes(query) ||
      watch.product_url.toLowerCase().includes(query)
    const matchesStatus =
      selectedStatus.value === 'all' ||
      (selectedStatus.value === 'active' && watch.is_active) ||
      (selectedStatus.value === 'paused' && !watch.is_active)
    return matchesQuery && matchesStatus
  })
})

const activeWatches = computed(() =>
  watches.value.filter(watch => watch.is_active).length,
)
const pausedWatches = computed(() => watches.value.length - activeWatches.value)

onMounted(loadWatches)

function emptyWatchForm() {
  return {
    name: '',
    product_url: '',
    target_price: '',
    currency: 'USD',
  }
}

function errorMessage(error) {
  return error instanceof Error ? error.message : 'Something went wrong. Please try again.'
}

async function loadWatches() {
  loading.value = true
  error.value = ''
  try {
    const result = await listProductWatches()
    if (!Array.isArray(result)) {
      throw new Error('The server returned an invalid product watch list.')
    }
    watches.value = result
  } catch (requestError) {
    error.value = errorMessage(requestError)
  } finally {
    loading.value = false
  }
}

function formatTargetPrice(watch) {
  return `${watch.currency} ${Number(watch.target_price).toFixed(2)}`
}

function formatObservedPrice(observation) {
  return `${observation.currency} ${Number(observation.price).toFixed(2)}`
}

function formatObservedAt(value) {
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(new Date(value))
}

function supportsPriceChecks(watch) {
  try {
    const hostname = new URL(watch.product_url).hostname.toLowerCase()
    return hostname === 'ebay.com' || hostname === 'www.ebay.com'
  } catch {
    return false
  }
}

async function checkPrice(watch) {
  checkingWatchId.value = watch.id
  error.value = ''
  try {
    const observation = await checkProductWatchPrice(watch.id)
    latestPrices.value = {
      ...latestPrices.value,
      [watch.id]: observation,
    }
  } catch (requestError) {
    error.value = errorMessage(requestError)
  } finally {
    checkingWatchId.value = null
  }
}

async function openPriceHistory(watch) {
  historyWatch.value = watch
  priceHistory.value = []
  historyError.value = ''
  historyLoading.value = true
  showHistoryModal.value = true
  try {
    priceHistory.value = await listProductWatchPriceHistory(watch.id)
    if (!Array.isArray(priceHistory.value)) {
      throw new Error('The server returned invalid price history.')
    }
    if (priceHistory.value.length) {
      latestPrices.value = {
        ...latestPrices.value,
        [watch.id]: priceHistory.value[0],
      }
    }
  } catch (requestError) {
    historyError.value = errorMessage(requestError)
  } finally {
    historyLoading.value = false
  }
}

function closePriceHistory() {
  showHistoryModal.value = false
  historyWatch.value = null
  priceHistory.value = []
  historyError.value = ''
}

function openCreateDialog() {
  editingWatch.value = null
  watchForm.value = emptyWatchForm()
  formError.value = ''
  showModal.value = true
}

function openEditDialog(watch) {
  editingWatch.value = watch
  watchForm.value = {
    name: watch.name,
    product_url: watch.product_url,
    target_price: String(watch.target_price),
    currency: watch.currency,
  }
  formError.value = ''
  showModal.value = true
}

function closeDialog() {
  showModal.value = false
  formError.value = ''
}

function replaceWatch(updatedWatch) {
  watches.value = watches.value.map(watch =>
    watch.id === updatedWatch.id ? updatedWatch : watch,
  )
}

async function saveWatch() {
  saving.value = true
  formError.value = ''
  const payload = {
    name: watchForm.value.name.trim(),
    product_url: watchForm.value.product_url.trim(),
    target_price: Number(watchForm.value.target_price),
    currency: watchForm.value.currency.trim().toUpperCase(),
  }

  try {
    if (editingWatch.value) {
      const previousProductUrl = editingWatch.value.product_url
      const updatedWatch = await updateProductWatch(editingWatch.value.id, payload)
      replaceWatch(updatedWatch)
      if (updatedWatch.product_url !== previousProductUrl) {
        const remainingPrices = { ...latestPrices.value }
        delete remainingPrices[updatedWatch.id]
        latestPrices.value = remainingPrices
      }
    } else {
      watches.value.unshift(await createProductWatch(payload))
    }
    closeDialog()
  } catch (requestError) {
    formError.value = errorMessage(requestError)
  } finally {
    saving.value = false
  }
}

async function toggleWatch(watch) {
  error.value = ''
  try {
    replaceWatch(await setProductWatchActive(watch.id, !watch.is_active))
  } catch (requestError) {
    error.value = errorMessage(requestError)
  }
}

async function removeWatch(watch) {
  error.value = ''
  try {
    await deleteProductWatch(watch.id)
    watches.value = watches.value.filter(item => item.id !== watch.id)
  } catch (requestError) {
    error.value = errorMessage(requestError)
  }
}
</script>

<style scoped>
.products-page {
  min-height: 100vh;
  padding: 32px;
  background: #f8fafc;
}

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

.add-btn {
  border: none;
  background: #2563eb;
  color: white;
  padding: 12px 20px;
  border-radius: 8px;
  cursor: pointer;
  font-weight: 600;
}

.add-btn:hover {
  background: #1d4ed8;
}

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
  background: #eff6ff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 20px;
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

.filters {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
}

.filters input,
.filters select {
  border: 1px solid #d1d5db;
  background: white;
  padding: 11px 14px;
  border-radius: 8px;
  font-size: 14px;
}

.filters input {
  width: 300px;
}

.filters select {
  min-width: 160px;
}

.table-card {
  background: white;
  border: 1px solid #e5e7eb;
  border-radius: 12px;
  overflow: hidden;
}

.table-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 20px;
  border-bottom: 1px solid #e5e7eb;
}

.table-header h2 {
  margin: 0;
  font-size: 18px;
  color: #111827;
}

.table-header span {
  color: #6b7280;
  font-size: 14px;
}

.table-wrapper {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
}

th,
td {
  padding: 16px 20px;
  text-align: left;
  border-bottom: 1px solid #f1f5f9;
  white-space: nowrap;
}

th {
  background: #f8fafc;
  color: #6b7280;
  font-size: 12px;
  text-transform: uppercase;
}

td {
  color: #374151;
  font-size: 14px;
}

.product-info {
  display: flex;
  align-items: center;
  gap: 12px;
}

.product-image {
  width: 40px;
  height: 40px;
  border-radius: 8px;
  background: #eff6ff;
  color: #2563eb;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
}

.product-info strong {
  display: block;
  color: #111827;
}

.product-link {
  display: block;
  max-width: 320px;
  overflow: hidden;
  color: #2563eb;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.last-checked {
  display: block;
  margin-top: 4px;
  color: #6b7280;
  font-size: 11px;
}

.change {
  font-weight: 600;
}

.change.down {
  color: #16a34a;
}

.change.up {
  color: #dc2626;
}

.status {
  display: inline-block;
  padding: 5px 10px;
  border-radius: 20px;
  font-size: 12px;
  font-weight: 600;
}

.status.active {
  background: #dcfce7;
  color: #15803d;
}

.status.paused {
  background: #f3f4f6;
  color: #6b7280;
}

.actions {
  display: flex;
  gap: 8px;
}

.action-btn {
  border: 1px solid #d1d5db;
  background: white;
  padding: 7px 10px;
  border-radius: 6px;
  cursor: pointer;
  font-size: 12px;
}

.action-btn:hover {
  background: #f8fafc;
}

.delete-btn {
  color: #b91c1c;
}

.delete-btn:hover {
  background: #fef2f2;
}

.empty {
  text-align: center;
  padding: 40px;
  color: #9ca3af;
}

.loading-state {
  padding: 32px;
  border: 1px solid #e5e7eb;
  border-radius: 12px;
  background: #ffffff;
  color: #6b7280;
  text-align: center;
}

.error-message {
  margin: 0 0 16px;
  color: #b91c1c;
}

.error-message button {
  margin-left: 8px;
  border: 0;
  background: transparent;
  color: #1d4ed8;
  cursor: pointer;
  text-decoration: underline;
}

.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.45);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.modal {
  width: 420px;
  max-width: calc(100% - 30px);
  background: white;
  border-radius: 12px;
  padding: 24px;
}

.history-modal {
  width: 720px;
}

.history-modal .modal-header {
  align-items: flex-start;
}

.history-modal .modal-header h2 {
  margin-bottom: 5px;
}

.history-modal .modal-header p {
  margin: 0;
  color: #6b7280;
}

.history-table-wrapper {
  max-height: 55vh;
  overflow: auto;
}

.history-table-wrapper .empty {
  margin: 0;
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 22px;
}

.modal-header h2 {
  margin: 0;
}

.close-btn {
  border: none;
  background: none;
  font-size: 26px;
  cursor: pointer;
  color: #6b7280;
}

.form-group {
  margin-bottom: 16px;
}

.form-group label {
  display: block;
  margin-bottom: 7px;
  font-size: 14px;
  font-weight: 600;
  color: #374151;
}

.form-group input,
.form-group select {
  width: 100%;
  box-sizing: border-box;
  padding: 11px 12px;
  border: 1px solid #d1d5db;
  border-radius: 7px;
  font-size: 14px;
}

.form-help {
  display: block;
  margin-top: 6px;
  color: #6b7280;
  font-size: 12px;
}

.submit-btn {
  width: 100%;
  border: none;
  background: #2563eb;
  color: white;
  padding: 12px;
  border-radius: 8px;
  cursor: pointer;
  font-weight: 600;
  margin-top: 5px;
}

.submit-btn:hover {
  background: #1d4ed8;
}

@media (max-width: 900px) {
  .stats-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 600px) {
  .products-page {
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

  .filters {
    flex-direction: column;
  }

  .filters input {
    width: auto;
  }
}
</style>