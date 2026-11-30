import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'

vi.mock('vue-router', () => ({
  useRouter: () => ({ push: vi.fn() }),
}))

import Dashboard from '../../src/views/Dashboard.vue'
import DashboardHome from '../../src/views/DashboardHome.vue'
import { currentUser } from '../../src/services/api'
import { createMockAlerts, mockAlerts } from '../../src/services/mockAlerts'

describe('Dashboard profile display', () => {
  beforeEach(() => {
    currentUser.value = null
    mockAlerts.value = createMockAlerts()
    localStorage.setItem('access_token', 'test-token')
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: true,
        status: 200,
        text: async () => JSON.stringify({
          id: 1,
          first_name: 'Arafat',
          email: 'shopper@example.com',
          avatar_url: null,
        }),
      }),
    )
  })

  afterEach(() => {
    currentUser.value = null
    localStorage.clear()
    vi.unstubAllGlobals()
  })

  it('shows the first name and a dot while mock alerts are unread', async () => {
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

  it('hides the dot after all mock alerts are marked read', async () => {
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

    expect(button.attributes('aria-expanded')).toBe('true')
    expect(wrapper.find('.notification-panel').exists()).toBe(true)
    expect(wrapper.find('.notification-item').text()).toContain('Apple AirPods Pro')

    await wrapper.find('.notification-item').trigger('click')

    expect(mockAlerts.value[0].read).toBe(true)
  })

  it('dismisses an individual notification', async () => {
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

    await wrapper.find('.notification-dismiss').trigger('click')

    expect(mockAlerts.value).toHaveLength(4)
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
