import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'

vi.mock('vue-router', () => ({
  useRouter: () => ({ push: vi.fn() }),
}))

import Dashboard from '../../src/views/Dashboard.vue'
import DashboardHome from '../../src/views/DashboardHome.vue'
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
        })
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
})
