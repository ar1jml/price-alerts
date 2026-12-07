<template>
  <div class="dashboard-home">

    <!-- Page Header -->
    <div class="page-header">
      <div>
        <h1>Good morning, {{ firstName }}!</h1>
        <p>Here's what's happening with your price monitoring.</p>
      </div>

      <div class="date">
        {{ currentDate }}
      </div>
    </div>

    <!-- Stats -->
    <div class="stats-grid">

      <div class="stat-card">
        <div class="stat-icon">
          📦
        </div>

        <div>
          <span>Total Products</span>
          <strong>{{ summary?.total_products ?? '—' }}</strong>
        </div>
      </div>

      <div class="stat-card">
        <div class="stat-icon">
          🏪
        </div>

        <div>
          <span>Monitored Stores</span>
          <strong>{{ summary?.monitored_stores ?? '—' }}</strong>
        </div>
      </div>

      <div class="stat-card">
        <div class="stat-icon">
          🔔
        </div>

        <div>
          <span>Active Alerts</span>
          <strong>{{ summary?.active_alerts ?? '—' }}</strong>
        </div>
      </div>

      <div class="stat-card">
        <div class="stat-icon">
          📈
        </div>

        <div>
          <span>Price Changes (24h)</span>
          <strong>{{ summary?.price_changes_24h ?? '—' }}</strong>
        </div>
      </div>

    </div>

    <!-- Main Dashboard Grid -->
    <div class="dashboard-grid">

      <!-- Price Trends -->
      <div class="card chart-card">

        <div class="card-header">
          <div>
            <h2>Price Trends</h2>
            <p>
              Daily average price
              <span v-if="selectedTrendCurrency">({{ selectedTrendCurrency }})</span>
            </p>
          </div>

          <div class="chart-filters">
            <select
              v-model="periodDays"
              aria-label="Price trend period"
              @change="loadSummary"
            >
              <option :value="7">Last 7 days</option>
              <option :value="30">Last 30 days</option>
              <option :value="90">Last 3 months</option>
            </select>
            <select
              v-if="trendCurrencies.length > 1"
              v-model="selectedTrendCurrency"
              aria-label="Price trend currency"
            >
              <option v-for="currency in trendCurrencies" :key="currency" :value="currency">
                {{ currency }}
              </option>
            </select>
          </div>
        </div>

        <p v-if="loading" class="dashboard-state" role="status">Loading dashboard data...</p>
        <p v-else-if="error" class="dashboard-state is-error" role="alert">
          {{ error }}
          <button type="button" @click="loadSummary">Retry</button>
        </p>
        <div v-else-if="chartPoints" class="chart">
          <svg
            viewBox="0 0 700 260"
            preserveAspectRatio="none"
            role="img"
            :aria-label="`${selectedTrendCurrency} average product prices over time`"
          >
            <line x1="0" y1="40" x2="700" y2="40" />
            <line x1="0" y1="90" x2="700" y2="90" />
            <line x1="0" y1="140" x2="700" y2="140" />
            <line x1="0" y1="190" x2="700" y2="190" />
            <line x1="0" y1="240" x2="700" y2="240" />
            <polyline
              :points="chartPoints"
              fill="none"
              stroke="currentColor"
              stroke-width="4"
              stroke-linecap="round"
              stroke-linejoin="round"
            />
            <circle
              v-for="(point, index) in chartCoordinates"
              :key="index"
              :cx="point.x"
              :cy="point.y"
              r="4"
            />
          </svg>
          <div class="chart-labels">
            <span>{{ trendPoints[0] ? formatShortDate(trendPoints[0].day) : '' }}</span>
            <span v-if="trendPoints.length > 1">
              {{ formatShortDate(trendPoints[trendPoints.length - 1].day) }}
            </span>
          </div>
        </div>
        <p v-else class="dashboard-state">No saved price checks for this period yet.</p>
      </div>

      <!-- Popular Products -->
      <div class="card products-card">

        <div class="card-header">
          <div>
            <h2>Most Checked Products</h2>
            <p>Your products with the most saved price checks</p>
          </div>

          <router-link to="/dashboard/products">
            View all
          </router-link>
        </div>

        <p v-if="loading" class="dashboard-state" role="status">Loading products...</p>
        <p v-else-if="!summary?.popular_products.length" class="dashboard-state">
          No product watches yet.
        </p>
        <div v-else class="product-list">
          <div
            v-for="product in summary.popular_products"
            :key="product.id"
            class="product-row"
          >
            <div class="product-info">
              <div class="product-image">
                {{ product.name.charAt(0) }}
              </div>
              <div>
                <a :href="product.product_url" target="_blank" rel="noopener noreferrer">
                  {{ product.name }}
                </a>
                <span>{{ product.store_domain }} · {{ product.observation_count }} checks</span>
              </div>
            </div>
            <strong class="product-price">
              {{ product.latest_price === null
                ? 'No price yet'
                : formatPrice(product.latest_price, product.currency) }}
            </strong>
          </div>
        </div>
      </div>

    </div>

    <!-- Recent Alerts -->
    <div class="card alerts-card">

      <div class="card-header">
        <div>
          <h2>Recent Alerts</h2>
          <p>Your latest price monitoring alerts</p>
        </div>

        <router-link to="/dashboard/alerts">
          View all
        </router-link>
      </div>

      <div class="alerts-list">

        <p v-if="loading" class="dashboard-state" role="status">Loading alerts...</p>
        <p v-else-if="!summary?.recent_alerts.length" class="dashboard-state">
          No alerts yet.
        </p>
        <div
          v-else
          v-for="alert in summary.recent_alerts"
          :key="alert.id"
          class="alert-row"
        >
          <div class="alert-icon">
            🔔
          </div>
          <div class="alert-content">
            <strong>{{ alert.product_name }} reached its target price</strong>
            <span>{{ formatDate(alert.created_at) }}</span>
          </div>
          <strong class="alert-price">
            {{ formatPrice(alert.price, alert.currency) }}
          </strong>
        </div>

      </div>

    </div>

  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { currentUser, loadDashboardSummary } from '../services/api'

const periodDays = ref(7)
const summary = ref(null)
const loading = ref(true)
const error = ref('')
const selectedTrendCurrency = ref('')
const firstName = computed(() => currentUser.value?.first_name || 'there')
let requestId = 0
const trendCurrencies = computed(() =>
  [...new Set((summary.value?.trend ?? []).map(point => point.currency))].sort(),
)
const trendPoints = computed(() =>
  (summary.value?.trend ?? [])
    .filter(point => point.currency === selectedTrendCurrency.value)
    .sort((left, right) => left.day.localeCompare(right.day)),
)
const chartCoordinates = computed(() => {
  const prices = trendPoints.value.map(point => Number(point.average_price))
  if (!prices.length) return []

  const minimum = Math.min(...prices)
  const maximum = Math.max(...prices)
  const range = maximum - minimum || Math.max(maximum * 0.02, 1)
  return prices
    .map((price, index) => ({
      x: prices.length === 1 ? 350 : (index / (prices.length - 1)) * 700,
      y: 230 - ((price - minimum) / range) * 200,
    }))
})
const chartPoints = computed(() =>
  chartCoordinates.value
    .map(point => `${point.x},${point.y}`)
    .join(' '),
)

const currentDate = computed(() => {
  return new Date().toLocaleDateString('en-US', {
    weekday: 'long',
    year: 'numeric',
    month: 'long',
    day: 'numeric'
  })
})

onMounted(loadSummary)

async function loadSummary() {
  const currentRequestId = ++requestId
  loading.value = true
  error.value = ''
  try {
    const result = await loadDashboardSummary(periodDays.value)
    if (currentRequestId !== requestId) return
    summary.value = result
    if (!trendCurrencies.value.includes(selectedTrendCurrency.value)) {
      selectedTrendCurrency.value = trendCurrencies.value[0] ?? ''
    }
  } catch (requestError) {
    if (currentRequestId !== requestId) return
    error.value = requestError instanceof Error
      ? requestError.message
      : 'Could not load dashboard data.'
    summary.value = null
  } finally {
    if (currentRequestId === requestId) loading.value = false
  }
}

function formatPrice(price, currency) {
  return `${currency} ${Number(price).toFixed(2)}`
}

function formatShortDate(value) {
  const date = new Date(`${value}T00:00:00`)
  return Number.isNaN(date.getTime())
    ? ''
    : new Intl.DateTimeFormat(undefined, { month: 'short', day: 'numeric' }).format(date)
}

function formatDate(value) {
  const date = new Date(value)
  return Number.isNaN(date.getTime())
    ? 'Unknown date'
    : new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeStyle: 'short' }).format(date)
}
</script>

<style scoped>
.dashboard-home {
  width: 100%;
}

/* HEADER */

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;

  margin-bottom: 28px;
}

.page-header h1 {
  margin: 0 0 6px;

  font-size: 28px;
  font-weight: 700;

  color: #111827;
}

.page-header p {
  margin: 0;

  color: #6b7280;
  font-size: 14px;
}

.date {
  color: #6b7280;
  font-size: 14px;
}

/* STATS */

.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);

  gap: 20px;

  margin-bottom: 24px;
}

.stat-card {
  background: white;

  border: 1px solid #e5e7eb;
  border-radius: 12px;

  padding: 20px;

  display: flex;
  align-items: center;

  gap: 15px;
}

.stat-icon {
  width: 48px;
  height: 48px;

  border-radius: 10px;

  background: #eff6ff;

  display: flex;
  align-items: center;
  justify-content: center;

  font-size: 21px;
}

.stat-card span {
  display: block;

  color: #6b7280;

  font-size: 13px;

  margin-bottom: 5px;
}

.stat-card strong {
  display: block;

  color: #111827;

  font-size: 24px;
}

/* GRID */

.dashboard-grid {
  display: grid;

  grid-template-columns: 2fr 1fr;

  gap: 20px;

  margin-bottom: 24px;
}

.card {
  background: white;

  border: 1px solid #e5e7eb;

  border-radius: 12px;

  padding: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;

  margin-bottom: 20px;
}

.card-header h2 {
  margin: 0 0 5px;

  font-size: 17px;

  color: #111827;
}

.card-header p {
  margin: 0;

  color: #6b7280;

  font-size: 13px;
}

.card-header a {
  color: #2563eb;

  text-decoration: none;

  font-size: 14px;

  font-weight: 500;
}

.card-header select {
  padding: 8px 10px;

  border: 1px solid #d1d5db;

  border-radius: 7px;

  background: white;

  font-size: 13px;

  outline: none;
}

/* CHART */

.chart {
  height: 270px;

  position: relative;
}

.chart svg {
  width: 100%;
  height: 240px;
}

.chart line {
  stroke: #e5e7eb;
  stroke-width: 1;
}

.chart polyline {
  color: #2563eb;
}

.chart circle {
  fill: #2563eb;
}

.chart-filters {
  display: flex;
  gap: 8px;
}

.dashboard-state {
  padding: 18px 0;
  color: #6b7280;
  font-size: 14px;
}

.dashboard-state.is-error {
  color: #b91c1c;
}

.dashboard-state button {
  margin-left: 8px;
  border: 0;
  background: transparent;
  color: #1d4ed8;
  cursor: pointer;
  font: inherit;
  text-decoration: underline;
}

.product-info a {
  display: block;
  color: #111827;
  font-size: 14px;
  font-weight: 600;
  text-decoration: none;
}

.product-info a:hover {
  color: #2563eb;
}

.chart-labels {
  display: flex;

  justify-content: space-between;

  padding: 0 5px;

  color: #9ca3af;

  font-size: 12px;
}

/* PRODUCTS */

.product-list {
  display: flex;

  flex-direction: column;
}

.product-row {
  display: flex;

  align-items: center;
  justify-content: space-between;

  padding: 13px 0;

  border-bottom: 1px solid #f3f4f6;
}

.product-row:last-child {
  border-bottom: none;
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

  background: #f3f4f6;

  display: flex;
  align-items: center;
  justify-content: center;

  font-weight: 600;

  color: #374151;
}

.product-info strong {
  display: block;

  color: #111827;

  font-size: 14px;
}

.product-info span {
  display: block;

  color: #6b7280;

  font-size: 12px;

  margin-top: 3px;
}

.product-price {
  color: #111827;

  font-size: 14px;
}

/* ALERTS */

.alerts-card {
  margin-bottom: 20px;
}

.alerts-list {
  display: flex;

  flex-direction: column;
}

.alert-row {
  display: flex;

  align-items: center;

  gap: 14px;

  padding: 14px 0;

  border-bottom: 1px solid #f3f4f6;
}

.alert-row:last-child {
  border-bottom: none;
}

.alert-icon {
  width: 40px;
  height: 40px;

  flex-shrink: 0;

  border-radius: 8px;

  background: #fff7ed;

  display: flex;
  align-items: center;
  justify-content: center;
}

.alert-content {
  flex: 1;
}

.alert-content strong {
  display: block;

  color: #111827;

  font-size: 14px;
}

.alert-content span {
  display: block;

  color: #6b7280;

  font-size: 12px;

  margin-top: 3px;
}

.alert-price {
  font-size: 14px;

  color: #111827;
}

/* RESPONSIVE */

@media (max-width: 1100px) {

  .stats-grid {
    grid-template-columns: repeat(2, 1fr);
  }

  .dashboard-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 600px) {

  .page-header {
    flex-direction: column;

    gap: 10px;
  }

  .page-header h1 {
    font-size: 23px;
  }

  .stats-grid {
    grid-template-columns: 1fr;
  }

  .card {
    padding: 16px;
  }

  .card-header {
    gap: 10px;
  }

  .card-header select {
    max-width: 120px;
  }
}
</style>