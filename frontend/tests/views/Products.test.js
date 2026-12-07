import { beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'

vi.mock('../../src/services/api', () => ({
  checkProductWatchPrice: vi.fn(),
  createProductWatch: vi.fn(),
  deleteProductWatch: vi.fn(),
  listProductWatchPriceHistory: vi.fn(),
  listProductWatches: vi.fn(),
  setProductWatchActive: vi.fn(),
  updateProductWatch: vi.fn(),
}))

import Products from '../../src/views/Products.vue'
import {
  checkProductWatchPrice,
  createProductWatch,
  deleteProductWatch,
  listProductWatchPriceHistory,
  listProductWatches,
  setProductWatchActive,
  updateProductWatch,
} from '../../src/services/api'

const existingWatch = {
  id: 1,
  name: 'Wireless Headphones',
  product_url: 'https://www.ebay.com/itm/headphones/123456789012',
  target_price: '79.99',
  currency: 'USD',
  is_active: true,
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
}

describe('Product watches', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    listProductWatches.mockResolvedValue([existingWatch])
    checkProductWatchPrice.mockResolvedValue({
      id: 4,
      watch_id: 1,
      product_url: existingWatch.product_url,
      price: '65.50',
      currency: 'USD',
      source: 'ebay_us',
      observed_at: '2026-01-02T03:04:00Z',
    })
    listProductWatchPriceHistory.mockResolvedValue([{
      id: 4,
      watch_id: 1,
      product_url: existingWatch.product_url,
      price: '65.50',
      currency: 'USD',
      source: 'ebay_us',
      observed_at: '2026-01-02T03:04:00Z',
    }])
    createProductWatch.mockImplementation(async watch => ({
      ...existingWatch,
      ...watch,
      id: 2,
    }))
    updateProductWatch.mockImplementation(async (id, changes) => ({
      ...existingWatch,
      ...changes,
      id,
    }))
    setProductWatchActive.mockImplementation(async (id, is_active) => ({
      ...existingWatch,
      id,
      is_active,
    }))
    deleteProductWatch.mockResolvedValue({})
  })

  it('loads watches and persists creation and edits', async () => {
    const wrapper = mount(Products)
    await flushPromises()

    expect(wrapper.find('.table-wrapper').text()).toContain('Wireless Headphones')
    expect(wrapper.find('.table-wrapper').text()).toContain('—')

    await wrapper.find('.add-btn').trigger('click')
    await wrapper.find('#watch-name').setValue('Desk Lamp')
    await wrapper.find('#watch-url').setValue('https://shop.example/products/lamp')
    await wrapper.find('#watch-target-price').setValue('25.50')
    await wrapper.find('#watch-currency').setValue('usd')
    await wrapper.find('form').trigger('submit')
    await flushPromises()

    expect(createProductWatch).toHaveBeenCalledWith({
      name: 'Desk Lamp',
      product_url: 'https://shop.example/products/lamp',
      target_price: 25.5,
      currency: 'USD',
    })
    expect(wrapper.find('.table-wrapper').text()).toContain('Desk Lamp')

    const headphonesRow = wrapper.findAll('tbody tr')
      .find(row => row.text().includes('Wireless Headphones'))
    const editButton = headphonesRow.find('.edit-btn')
    await editButton.trigger('click')
    await wrapper.find('#watch-name').setValue('Updated Headphones')
    await wrapper.find('form').trigger('submit')
    await flushPromises()

    expect(updateProductWatch).toHaveBeenCalledWith(1, expect.objectContaining({
      name: 'Updated Headphones',
    }))
    expect(wrapper.find('.table-wrapper').text()).toContain('Updated Headphones')
  })

  it('persists pause and delete actions', async () => {
    const wrapper = mount(Products)
    await flushPromises()

    const pauseButton = wrapper.findAll('.action-btn').find(button => button.text() === 'Pause')
    await pauseButton.trigger('click')
    await flushPromises()

    expect(setProductWatchActive).toHaveBeenCalledWith(1, false)
    expect(wrapper.find('.status').text()).toBe('Paused')

    const deleteButton = wrapper.find('.delete-btn')
    await deleteButton.trigger('click')
    await flushPromises()

    expect(deleteProductWatch).toHaveBeenCalledWith(1)
    expect(wrapper.find('.table-wrapper').text()).toContain('No product watches yet')
  })

  it('checks a price and displays saved history', async () => {
    const wrapper = mount(Products)
    await flushPromises()
    const row = wrapper.find('tbody tr')

    await row.find('.check-price-btn').trigger('click')
    await flushPromises()

    expect(checkProductWatchPrice).toHaveBeenCalledWith(1)
    expect(row.text()).toContain('USD 65.50')

    await row.find('.history-btn').trigger('click')
    await flushPromises()

    expect(listProductWatchPriceHistory).toHaveBeenCalledWith(1)
    const dialog = wrapper.find('[role="dialog"]')
    expect(dialog.text()).toContain('USD 65.50')
    expect(dialog.text()).toContain(existingWatch.product_url)
    expect(dialog.text()).toContain('ebay_us')
  })

  it('lets users save other stores but disables automated price checks', async () => {
    listProductWatches.mockResolvedValue([{
      ...existingWatch,
      product_url: 'https://shop.example/products/headphones',
    }])

    const wrapper = mount(Products)
    await flushPromises()

    expect(wrapper.find('.check-price-btn').element.disabled).toBe(true)
    expect(wrapper.find('.table-wrapper').text()).toContain(
      'Automatic checks are not available for this store yet.',
    )
  })

  it('shows loading errors and a retry action', async () => {
    listProductWatches
      .mockRejectedValueOnce(new Error('Could not load watches'))
      .mockResolvedValueOnce([])

    const wrapper = mount(Products)
    await flushPromises()

    expect(wrapper.find('[role="alert"]').text()).toContain('Could not load watches')
    await wrapper.find('[role="alert"] button').trigger('click')
    await flushPromises()

    expect(listProductWatches).toHaveBeenCalledTimes(2)
    expect(wrapper.find('.table-wrapper').text()).toContain('No product watches yet')
  })
})
