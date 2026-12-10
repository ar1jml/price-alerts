<template>
  <div class="price-history-page">
    <div class="page-header">
      <div>
        <h1>Price History</h1>
        <p>Review saved price checks for your tracked products.</p>
      </div>

      <button
        class="refresh-btn"
        type="button"
        :disabled="loadingWatches || loadingHistory || !watches.length"
        @click="refreshData"
      >
        {{ loadingWatches || loadingHistory ? 'Refreshing...' : '↻ Refresh' }}
      </button>
    </div>

    <div class="filter-card">
      <div class="filter-group">
        <label for="history-product">Product</label>
        <select
          id="history-product"
          v-model="selectedWatchId"
          :disabled="loadingWatches || !watches.length"
          @change="loadPriceHistory"
        >
          <option value="" disabled>Select a product</option>
          <option v-for="watch in watches" :key="watch.id" :value="String(watch.id)">
            {{ watch.name }}
          </option>
        </select>
      </div>

      <div class="filter-group">
        <label for="history-store">Store</label>
        <select id="history-store" v-model="selectedStore">
          <option value="all">All stores</option>
          <option value="ebay_us">eBay US</option>
        </select>
      </div>

      <div class="filter-group">
        <label for="history-period">Period</label>
        <select id="history-period" v-model="selectedPeriod">
          <option value="7">Last 7 days</option>
          <option value="30">Last 30 days</option>
          <option value="90">Last 3 months</option>
          <option value="365">Last year</option>
          <option value="all">All time</option>
        </select>
      </div>
    </div>

    <p v-if="error" class="page-error" role="alert">
      {{ error }}
      <button type="button" @click="refreshData">Retry</button>
    </p>

    <div v-if="loadingWatches" class="page-state" role="status">
      Loading product watches...
    </div>
    <div v-else-if="!watches.length && !error" class="page-state">
      You have no product watches yet. Add a watch before checking its price history.
    </div>
    <div v-else-if="loadingHistory" class="page-state" role="status">
      Loading price history...
    </div>
    <template v-else-if="selectedWatch">
    <div class="product-card">
      <div class="product-info">
        <div class="product-image">
          <font-awesome-icon icon="box" aria-hidden="true" />
        </div>

        <div>
          <h2>{{ selectedWatch.name }}</h2>
          <a
            v-if="!isPlaceholderListing(selectedWatch.product_url)"
            :href="selectedWatch.product_url"
            target="_blank"
            rel="noopener noreferrer"
          >
            Open product listing
          </a>
        </div>
      </div>

      <div class="current-price">
        <span>Current Price</span>
        <strong>{{ currentPrice ? formatPrice(currentPrice.price, currentPrice.currency) : '—' }}</strong>
        <small v-if="currentPrice">Checked {{ formatDate(currentPrice.observed_at) }}</small>
      </div>
    </div>

    <div class="stats-grid">
      <div class="stat-card">
        <span>Lowest Price</span>
        <strong>{{ formatStat(lowestPrice) }}</strong>
        <small>Best price recorded</small>
      </div>

      <div class="stat-card">
        <span>Highest Price</span>
        <strong>{{ formatStat(highestPrice) }}</strong>
        <small>Highest price recorded</small>
      </div>

      <div class="stat-card">
        <span>Average Price</span>
        <strong>{{ formatStat(averagePrice) }}</strong>
        <small>Average historical price</small>
      </div>

      <div class="stat-card">
        <span>Price Change</span>
        <strong v-if="priceChange !== null" :class="priceChange >= 0 ? 'increase' : 'decrease'">
          {{ priceChange >= 0 ? '+' : '' }}{{ priceChange.toFixed(1) }}%
        </strong>
        <strong v-else>—</strong>
        <small>Compared with previous price</small>
      </div>
    </div>

    <div class="chart-card">
      <div class="chart-header">
        <div>
          <h2>Price Trend</h2>
          <p>Based on {{ filteredHistory.length }} saved price checks</p>
        </div>

        <div class="chart-legend">
          <span class="legend-line"></span>
          Price
        </div>
      </div>

      <div v-if="chartPoints.length" class="chart">
        <PriceLineChart
          :points="chartPoints"
          :currency="currentPrice?.currency ?? selectedWatch.currency"
          :aria-label="`${selectedWatch.name} price history chart`"
        />
      </div>
      <p v-else class="empty-state">No price checks in this period yet.</p>
    </div>

    <div class="history-card">
      <div class="history-header">
        <div>
          <h2>Price Records</h2>
          <p>Most recent observations are shown first.</p>
        </div>
      </div>

      <div class="table-wrapper">
        <table v-if="filteredHistory.length">
          <thead>
            <tr>
              <th>Observed</th>
              <th>Listing</th>
              <th>Price</th>
              <th>Change</th>
            </tr>
          </thead>

          <tbody>
            <tr
              v-for="(record, index) in filteredHistory"
              :key="record.id"
            >
              <td>{{ formatDate(record.observed_at) }}</td>
              <td>
                <a
                  v-if="!isPlaceholderListing(record.product_url)"
                  :href="record.product_url"
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  {{ record.source.replaceAll('_', ' ') }}
                </a>
                <span v-else>{{ record.source.replaceAll('_', ' ') }}</span>
              </td>

              <td class="price">
                {{ formatPrice(record.price, record.currency) }}
              </td>

              <td>
                <span :class="changeClass(index)">
                  {{ changeLabel(index) }}
                </span>
              </td>
            </tr>
          </tbody>
        </table>
        <p v-else class="empty-state">No price checks in this period yet.</p>
      </div>
    </div>
    </template>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import PriceLineChart from '../components/PriceLineChart.vue'
import { listProductWatchPriceHistory, listProductWatches } from '../services/api'

const watches = ref([])
const selectedWatchId = ref('')
const selectedStore = ref('all')
const selectedPeriod = ref('30')
const priceHistory = ref([])
const loadingWatches = ref(true)
const loadingHistory = ref(false)
const error = ref('')
let historyRequestId = 0

const selectedWatch = computed(() =>
  watches.value.find(watch => String(watch.id) === selectedWatchId.value) ?? null,
)

const filteredHistory = computed(() => {
  const now = Date.now()
  const periodDays = selectedPeriod.value === 'all' ? null : Number(selectedPeriod.value)
  return priceHistory.value.filter(record => {
    if (selectedStore.value !== 'all' && record.source !== selectedStore.value) {
      return false
    }
    if (periodDays === null) return true
    const observedAt = new Date(record.observed_at).getTime()
    return Number.isFinite(observedAt) && observedAt >= now - periodDays * 86400000
  })
})

const chartHistory = computed(() => [...filteredHistory.value].reverse())
const prices = computed(() => filteredHistory.value.map(record => Number(record.price)))
const currentPrice = computed(() => filteredHistory.value[0] ?? null)
const lowestPrice = computed(() => prices.value.length ? Math.min(...prices.value) : null)
const highestPrice = computed(() => prices.value.length ? Math.max(...prices.value) : null)
const averagePrice = computed(() => prices.value.length
  ? prices.value.reduce((sum, price) => sum + price, 0) / prices.value.length
  : null)
const priceChange = computed(() => {
  if (prices.value.length < 2) return null
  const oldest = prices.value[prices.value.length - 1]
  if (oldest === 0) return null
  return ((prices.value[0] - oldest) / oldest) * 100
})

const chartPoints = computed(() =>
  chartHistory.value
    .map(record => ({
      label: formatShortDate(record.observed_at),
      value: Number(record.price),
    }))
    .filter(point => point.label && Number.isFinite(point.value)),
)

function isPlaceholderListing(productUrl) {
  return productUrl.startsWith('https://example.com/demo/')
}

onMounted(loadWatches)

async function loadWatches() {
  loadingWatches.value = true
  error.value = ''
  try {
    const result = await listProductWatches()
    if (!Array.isArray(result)) {
      throw new Error('The server returned an invalid product watch list.')
    }
    watches.value = result
    if (!result.some(watch => String(watch.id) === selectedWatchId.value)) {
      selectedWatchId.value = result.length ? String(result[0].id) : ''
    }
    await loadPriceHistory()
  } catch (requestError) {
    error.value = errorMessage(requestError)
  } finally {
    loadingWatches.value = false
  }
}

async function loadPriceHistory() {
  const requestId = ++historyRequestId
  const watchId = selectedWatchId.value
  if (!watchId) {
    priceHistory.value = []
    return
  }

  loadingHistory.value = true
  error.value = ''
  try {
    const result = await listProductWatchPriceHistory(watchId)
    if (!Array.isArray(result)) {
      throw new Error('The server returned invalid price history.')
    }
    if (requestId === historyRequestId) {
      priceHistory.value = result
    }
  } catch (requestError) {
    if (requestId === historyRequestId) {
      error.value = errorMessage(requestError)
      priceHistory.value = []
    }
  } finally {
    if (requestId === historyRequestId) {
      loadingHistory.value = false
    }
  }
}

async function refreshData() {
  await loadWatches()
}

function errorMessage(requestError) {
  return requestError instanceof Error
    ? requestError.message
    : 'Could not load price history. Please try again.'
}

function formatPrice(value, currency) {
  return `${currency} ${Number(value).toFixed(2)}`
}

function formatStat(value) {
  if (value === null) return '—'
  return formatPrice(value, currentPrice.value?.currency ?? selectedWatch.value?.currency ?? '')
}

function formatDate(value) {
  const date = new Date(value)
  return Number.isNaN(date.getTime())
    ? 'Unknown date'
    : new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeStyle: 'short' }).format(date)
}

function formatShortDate(value) {
  const date = new Date(value)
  return Number.isNaN(date.getTime())
    ? ''
    : new Intl.DateTimeFormat(undefined, { month: 'short', day: 'numeric' }).format(date)
}

function changeClass(index) {
  const current = Number(filteredHistory.value[index]?.price)
  const previous = Number(filteredHistory.value[index + 1]?.price)
  if (index === filteredHistory.value.length - 1 || !Number.isFinite(previous)) {
    return 'change neutral'
  }
  return current < previous ? 'change down' : current > previous ? 'change up' : 'change neutral'
}

function changeLabel(index) {
  const current = Number(filteredHistory.value[index]?.price)
  const previous = Number(filteredHistory.value[index + 1]?.price)
  if (index === filteredHistory.value.length - 1 || !Number.isFinite(previous)) return '—'
  return current < previous ? '↓ Lower' : current > previous ? '↑ Higher' : '—'
}
</script>

<style scoped>
.price-history-page {
  padding: 32px;
  max-width: 1400px;
  margin: 0 auto;
  background: #f8fafc;
  min-height: 100vh;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 28px;
}

.page-header h1 {
  margin: 0;
  font-size: 30px;
  color: #111827;
}

.page-header p {
  margin-top: 6px;
  color: #6b7280;
}

.refresh-btn {
  border: none;
  padding: 11px 18px;
  border-radius: 8px;
  background: #111827;
  color: white;
  cursor: pointer;
  font-weight: 600;
}

.filter-card,
.product-card,
.chart-card,
.history-card,
.stat-card {
  background: white;
  border: 1px solid #e5e7eb;
  border-radius: 12px;
}

.filter-card {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 20px;
  padding: 22px;
  margin-bottom: 20px;
}

.filter-group {
  display: flex;
  flex-direction: column;
  gap: 7px;
}

.filter-group label {
  font-size: 13px;
  font-weight: 600;
  color: #374151;
}

.filter-group select {
  padding: 11px;
  border: 1px solid #d1d5db;
  border-radius: 7px;
  background: white;
}

.product-card {
  padding: 24px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.product-info {
  display: flex;
  align-items: center;
  gap: 16px;
}

.product-image {
  width: 55px;
  height: 55px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f3f4f6;
  border-radius: 10px;
  font-size: 25px;
}

.product-info h2 {
  margin: 0;
  font-size: 20px;
}

.product-info p {
  margin: 5px 0 0;
  color: #6b7280;
}

.current-price {
  text-align: right;
}

.current-price span,
.stat-card span {
  display: block;
  color: #6b7280;
  font-size: 13px;
}

.current-price strong {
  display: block;
  margin-top: 5px;
  font-size: 28px;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 18px;
  margin-bottom: 20px;
}

.stat-card {
  padding: 22px;
}

.stat-card strong {
  display: block;
  margin: 8px 0;
  font-size: 24px;
}

.stat-card small {
  color: #9ca3af;
}

.increase {
  color: #dc2626;
}

.decrease {
  color: #16a34a;
}

.chart-card {
  padding: 24px;
  margin-bottom: 20px;
}

.chart-header {
  display: flex;
  justify-content: space-between;
  margin-bottom: 25px;
}

.chart-header h2,
.history-header h2 {
  margin: 0;
}

.chart-header p,
.history-header p {
  margin: 5px 0 0;
  color: #6b7280;
}

.chart-legend {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  color: #34c38f;
}

.legend-line {
  width: 25px;
  height: 3px;
  background: currentColor;
}

.chart {
  height: 330px;
}

.history-card {
  padding: 24px;
}

.history-header {
  margin-bottom: 20px;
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
  padding: 15px;
  text-align: left;
  border-bottom: 1px solid #f0f0f0;
}

th {
  font-size: 12px;
  color: #6b7280;
  text-transform: uppercase;
}

.price {
  font-weight: 600;
}

.change {
  font-size: 13px;
  font-weight: 600;
}

.down {
  color: #16a34a;
}

.up {
  color: #dc2626;
}

.neutral {
  color: #6b7280;
}

@media (max-width: 900px) {
  .stats-grid {
    grid-template-columns: repeat(2, 1fr);
  }

  .filter-card {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 600px) {
  .price-history-page {
    padding: 18px;
  }

  .page-header,
  .product-card {
    align-items: flex-start;
    flex-direction: column;
    gap: 18px;
  }

  .current-price {
    text-align: left;
  }

  .stats-grid {
    grid-template-columns: 1fr;
  }
}
</style>