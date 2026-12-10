import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'

vi.mock('vue-router', () => ({
  useRouter: () => ({ push: vi.fn() }),
}))

vi.mock('vue-echarts', () => ({
  default: {
    name: 'VChart',
    props: ['option', 'initOptions', 'autoresize'],
    template: '<div class="echarts-stub"></div>',
  },
}))

import Dashboard from '../../src/views/Dashboard.vue'
import DashboardHome from '../../src/views/DashboardHome.vue'
import PriceLineChart from '../../src/components/PriceLineChart.vue'
import { currentUser } from '../../src/services/api'
import { alerts } from '../../src/services/alerts'

function createPriceAlerts() {
  return [
    {
      id: 1,
      watch_id: 1,
      product_name: 'Apple AirPods Pro',
      product_url: 'https://www.ebay.com/itm/headphones/123456789012',
      price: '199.99',
      target_price: '210.00',
      currency: 'USD',
      created_at: '2026-01-02T03:04:00Z',
      read_at: null,
      is_read: false,
    },
    ...Array.from({ length: 4 }, (_, index) => ({
      id: index + 2,
      watch_id: index + 2,
      product_name: `Product ${index + 2}`,
      product_url: 'https://www.ebay.com/itm/product/123456789012',
      price: '50.00',
      target_price: '60.00',
      currency: 'USD',
      created_at: '2026-01-02T03:04:00Z',
      read_at: index === 1 ? '2026-01-02T04:04:00Z' : null,
      is_read: index === 1,
    })),
  ]
}

function createDashboardSummary() {
  return {
    total_products: 2,
    monitored_stores: 2,
    active_alerts: 1,
    price_changes_24h: 2,
    trend: [
      { day: '2026-01-01', currency: 'USD', average_price: '80.00' },
      { day: '2026-01-02', currency: 'USD', average_price: '65.00' },
    ],
    popular_products: [
      {
        id: 1,
        name: 'Wireless Headphones',
        product_url: 'https://www.ebay.com/itm/headphones/123456789012',
        store_domain: 'ebay.com',
        observation_count: 2,
        latest_price: '65.00',
        currency: 'USD',
      },
    ],
    recent_alerts: [
      {
        id: 1,
        product_name: 'Wireless Headphones',
        price: '65.00',
        target_price: '70.00',
        currency: 'USD',
        created_at: '2026-01-02T03:04:00Z',
      },
    ],
  }
}

function jsonResponse(body, status = 200) {
  return {
    ok: status >= 200 && status < 300,
    status,
    text: async () => JSON.stringify(body),
  }
}

describe('Dashboard profile display', () => {
  beforeEach(() => {
    currentUser.value = null
    alerts.value = createPriceAlerts()
    localStorage.setItem('access_token', 'test-token')
    vi.stubGlobal('fetch', vi.fn(async (url, options = {}) => {
      if (url.endsWith('/api/v1/auth/me')) {
        return jsonResponse({
          id: 1,
          first_name: 'Arafat',
          email: 'shopper@example.com',
          avatar_url: null,
          role: 'user',
          is_active: true,
        })
      }
      if (url.includes('/api/v1/dashboard/summary')) {
        return jsonResponse(createDashboardSummary())
      }
      if (url.endsWith('/api/v1/alerts') && !options.method) {
        return jsonResponse(alerts.value)
      }
      if (url.endsWith('/api/v1/alerts/read-all')) {
        return jsonResponse(alerts.value.map(alert => ({
          ...alert,
          is_read: true,
          read_at: '2026-01-02T04:04:00Z',
        })))
      }
      const alertMatch = url.match(/\/api\/v1\/alerts\/(\d+)$/)
      if (alertMatch && options.method === 'PATCH') {
        const alert = alerts.value.find(item => item.id === Number(alertMatch[1]))
        const isRead = JSON.parse(options.body).is_read
        return jsonResponse({
          ...alert,
          is_read: isRead,
          read_at: isRead ? '2026-01-02T04:04:00Z' : null,
        })
      }
      if (alertMatch && options.method === 'DELETE') {
        return { ok: true, status: 204, text: async () => '' }
      }
      throw new Error(`Unexpected request: ${options.method ?? 'GET'} ${url}`)
    }))
  })

  afterEach(() => {
    currentUser.value = null
    alerts.value = []
    localStorage.clear()
    vi.unstubAllGlobals()
  })

  it('shows the first name and a dot while price alerts are unread', async () => {
    const wrapper = mount(Dashboard, {
      global: {
        stubs: {
          RouterLink: true,
          RouterView: true,
        },
      },
    })
    await flushPromises()

    expect(wrapper.find('.user-info strong').text()).toBe('Arafat')
    expect(wrapper.find('.notification-dot').exists()).toBe(true)
    expect(wrapper.find('.notification-button').attributes('aria-label')).toBe(
      'Notifications with unread alerts',
    )
  })

  it('hides the dot after all price alerts are marked read', async () => {
    const dashboard = mount(Dashboard, {
      global: {
        stubs: {
          RouterLink: true,
          RouterView: true,
        },
      },
    })
    const alerts = mount((await import('../../src/views/Alerts.vue')).default)
    await flushPromises()

    await alerts.find('.mark-all-btn').trigger('click')
    await flushPromises()

    expect(dashboard.find('.notification-dot').exists()).toBe(false)
    expect(dashboard.find('.notification-button').attributes('aria-label')).toBe(
      'Notifications',
    )
  })

  it('opens the notification list and marks an alert as read when selected', async () => {
    const wrapper = mount(Dashboard, {
      global: {
        stubs: {
          RouterLink: true,
          RouterView: true,
        },
      },
    })
    await flushPromises()

    const button = wrapper.find('.notification-button')
    await button.trigger('click')
    await flushPromises()

    expect(button.attributes('aria-expanded')).toBe('true')
    expect(wrapper.find('.notification-panel').exists()).toBe(true)
    expect(wrapper.find('.notification-item').text()).toContain('Apple AirPods Pro')

    await wrapper.find('.notification-item-main').trigger('click')
    await flushPromises()

    expect(alerts.value[0].is_read).toBe(true)
  })

  it('dismisses an individual price alert', async () => {
    const wrapper = mount(Dashboard, {
      global: {
        stubs: {
          RouterLink: true,
          RouterView: true,
        },
      },
    })
    await flushPromises()
    await wrapper.find('.notification-button').trigger('click')
    await flushPromises()

    await wrapper.find('.notification-dismiss').trigger('click')
    await flushPromises()

    expect(alerts.value).toHaveLength(4)
    expect(wrapper.find('.notification-panel').text()).not.toContain('Apple AirPods Pro')
  })

  it('uses the account first name in the dashboard greeting', () => {
    currentUser.value = {
      id: 1,
      first_name: 'Arafat',
      email: 'shopper@example.com',
      avatar_url: null,
    }

    const wrapper = mount(DashboardHome)

    expect(wrapper.find('.page-header h1').text()).toBe('Good morning, Arafat!')
  })

  it('renders dashboard statistics, trend, products, and alerts from the API', async () => {
    const wrapper = mount(DashboardHome)
    await flushPromises()

    expect(wrapper.findAll('.stat-card strong').map(item => item.text())).toEqual([
      '2',
      '2',
      '1',
      '2',
    ])
    const chart = wrapper.findComponent(PriceLineChart)
    expect(chart.props('points').map(point => point.value)).toEqual([80, 65])
    expect(chart.props('currency')).toBe('USD')
    expect(wrapper.find('.product-row').text()).toContain('Wireless Headphones')
    expect(wrapper.find('.product-price').text()).toBe('USD 65.00')
    expect(wrapper.find('.alert-row').text()).toContain('reached its target price')
  })

  it('reloads dashboard aggregates when the selected period changes', async () => {
    const wrapper = mount(DashboardHome)
    await flushPromises()

    await wrapper.find('.chart-filters select').setValue('30')
    await flushPromises()

    expect(fetch).toHaveBeenCalledWith(
      expect.stringContaining('/api/v1/dashboard/summary?period_days=30'),
      expect.objectContaining({
        headers: { Authorization: 'Bearer test-token' },
      }),
    )
  })
})
