import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'

import Stores from '../../src/views/Stores.vue'

function jsonResponse(body, status = 200) {
  return {
    ok: status >= 200 && status < 300,
    status,
    text: async () => JSON.stringify(body),
  }
}

describe('Stores view', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    vi.setSystemTime(new Date('2026-12-07T12:00:00Z'))
    localStorage.setItem('access_token', 'test-token')
    vi.stubGlobal('fetch', vi.fn(async () => jsonResponse([
      {
        domain: 'ebay.com',
        product_count: 2,
        active_product_count: 1,
        last_checked_at: '2026-12-07T01:00:00Z',
        automatic_checks_supported: true,
      },
      {
        domain: 'shop.example',
        product_count: 1,
        active_product_count: 0,
        last_checked_at: null,
        automatic_checks_supported: false,
      },
    ])))
  })

  afterEach(() => {
    vi.useRealTimers()
    localStorage.clear()
    vi.unstubAllGlobals()
  })

  it('renders stores and counts from the authenticated API response', async () => {
    const wrapper = mount(Stores)
    await flushPromises()

    expect(fetch).toHaveBeenCalledWith(
      expect.stringContaining('/api/v1/stores'),
      expect.objectContaining({
        headers: { Authorization: 'Bearer test-token' },
      }),
    )
    expect(wrapper.findAll('.stat-card strong').map(item => item.text())).toEqual([
      '2',
      '1',
      '3',
      '1',
    ])
    expect(wrapper.find('.table-wrapper').text()).toContain('ebay.com')
    expect(wrapper.find('.table-wrapper').text()).toContain('Supported')
    expect(wrapper.find('.table-wrapper').text()).toContain('Manual only')
  })

  it('filters derived stores and reports API failures', async () => {
    const wrapper = mount(Stores)
    await flushPromises()
    await wrapper.find('input[placeholder="Search stores..."]').setValue('ebay')
    expect(wrapper.findAll('tbody tr')).toHaveLength(1)

    await wrapper.find('input[placeholder="Search stores..."]').setValue('')
    await wrapper.find('select').setValue('Inactive')
    expect(wrapper.findAll('tbody tr')).toHaveLength(1)
    expect(wrapper.find('tbody').text()).toContain('shop.example')

    vi.stubGlobal(
      'fetch',
      vi.fn(async () => jsonResponse({ detail: 'Store service unavailable.' }, 503)),
    )
    const failedWrapper = mount(Stores)
    await flushPromises()
    expect(failedWrapper.find('[role="alert"]').text()).toContain('Store service unavailable.')
  })
})
