import { beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'

vi.mock('../../src/services/api', () => ({
  listProductWatchPriceHistory: vi.fn(),
  listProductWatches: vi.fn(),
}))

vi.mock('vue-echarts', () => ({
  default: {
    name: 'VChart',
    props: ['option', 'initOptions', 'autoresize'],
    template: '<div class="echarts-stub"></div>',
  },
}))

import PriceHistory from '../../src/views/PriceHistory.vue'
import PriceLineChart from '../../src/components/PriceLineChart.vue'
import {
  listProductWatchPriceHistory,
  listProductWatches,
} from '../../src/services/api'

const firstWatch = {
  id: 1,
  name: 'Wireless Headphones',
  product_url: 'https://www.ebay.com/itm/headphones/123456789012',
  target_price: '79.99',
  currency: 'USD',
  is_active: true,
}

const secondWatch = {
  ...firstWatch,
  id: 2,
  name: 'Desk Lamp',
  product_url: 'https://www.ebay.com/itm/lamp/234567890123',
}

function observations(watch, prices) {
  return prices.map((price, index) => ({
    id: watch.id * 10 + index,
    watch_id: watch.id,
    product_url: watch.product_url,
    price: price.toFixed(2),
    currency: 'USD',
    source: 'ebay_us',
    observed_at: new Date(Date.now() - index * 86400000).toISOString(),
  }))
}

function mountPriceHistory() {
  return mount(PriceHistory)
}

describe('Price history', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    listProductWatches.mockResolvedValue([firstWatch, secondWatch])
    listProductWatchPriceHistory.mockImplementation(async watchId => (
      watchId === '2'
        ? observations(secondWatch, [25, 30])
        : observations(firstWatch, [65.5, 70])
    ))
  })

  it('loads real watches, history, stats, and chart points', async () => {
    const wrapper = mountPriceHistory()
    await flushPromises()

    expect(listProductWatches).toHaveBeenCalledOnce()
    expect(listProductWatchPriceHistory).toHaveBeenCalledWith('1')
    expect(wrapper.text()).toContain('Wireless Headphones')
    expect(wrapper.text()).toContain('USD 65.50')
    expect(wrapper.text()).toContain('USD 70.00')
    const chart = wrapper.findComponent(PriceLineChart)
    expect(chart.props('points').map(point => point.value)).toEqual([70, 65.5])
    expect(chart.props('currency')).toBe('USD')
    expect(wrapper.find('tbody').text()).toContain('ebay us')
    expect(wrapper.text()).not.toContain('iPhone 15')
  })

  it('does not link demo listings to the example.com placeholder', async () => {
    const demoWatch = {
      ...firstWatch,
      name: 'Demo Fitness Watch',
      product_url: 'https://example.com/demo/fitness-watch',
    }
    listProductWatches.mockResolvedValue([demoWatch])
    listProductWatchPriceHistory.mockResolvedValue(
      observations(demoWatch, [65.5, 70]).map(record => ({ ...record, source: 'demo' })),
    )

    const wrapper = mountPriceHistory()
    await flushPromises()

    expect(wrapper.text()).not.toContain('Open product listing')
    expect(wrapper.find('a[href^="https://example.com"]').exists()).toBe(false)
    expect(wrapper.find('tbody').text()).toContain('demo')
  })

  it('loads history for the selected watch and applies the period filter', async () => {
    const wrapper = mountPriceHistory()
    await flushPromises()

    await wrapper.find('#history-product').setValue('2')
    await wrapper.find('#history-product').trigger('change')
    await flushPromises()

    expect(listProductWatchPriceHistory).toHaveBeenLastCalledWith('2')
    expect(wrapper.text()).toContain('Desk Lamp')
    expect(wrapper.text()).toContain('USD 25.00')

    await wrapper.find('#history-period').setValue('7')
    await flushPromises()

    expect(wrapper.findAll('tbody tr')).toHaveLength(2)
  })

  it('shows loading errors and retries from the API', async () => {
    listProductWatchPriceHistory
      .mockRejectedValueOnce(new Error('Could not load history'))
      .mockResolvedValueOnce(observations(firstWatch, [65.5]))

    const wrapper = mountPriceHistory()
    await flushPromises()
    expect(wrapper.find('[role="alert"]').text()).toContain('Could not load history')

    await wrapper.find('[role="alert"] button').trigger('click')
    await flushPromises()

    expect(listProductWatchPriceHistory).toHaveBeenCalledTimes(2)
    expect(wrapper.find('[role="alert"]').exists()).toBe(false)
    expect(wrapper.find('tbody').text()).toContain('USD 65.50')
  })

  it('shows a useful empty state when the account has no watches', async () => {
    listProductWatches.mockResolvedValue([])
    const wrapper = mountPriceHistory()
    await flushPromises()

    expect(wrapper.text()).toContain('You have no product watches yet')
    expect(listProductWatchPriceHistory).not.toHaveBeenCalled()
  })

  it('refreshes the watch list from the empty state', async () => {
    listProductWatches
      .mockResolvedValueOnce([])
      .mockResolvedValueOnce([firstWatch])
    const wrapper = mountPriceHistory()
    await flushPromises()

    const refreshButton = wrapper.find('.refresh-btn')
    expect(refreshButton.element.disabled).toBe(false)

    await refreshButton.trigger('click')
    await flushPromises()

    expect(listProductWatches).toHaveBeenCalledTimes(2)
    expect(listProductWatchPriceHistory).toHaveBeenCalledWith('1')
    expect(wrapper.text()).toContain('Wireless Headphones')
  })
})
