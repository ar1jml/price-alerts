import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'

import Settings from '../../src/views/Settings.vue'
import { currentUser } from '../../src/services/api'

function jsonResponse(data) {
  return {
    ok: true,
    status: 200,
    text: async () => JSON.stringify(data),
  }
}

describe('Settings avatar upload', () => {
  beforeEach(() => {
    localStorage.setItem('access_token', 'test-token')
    currentUser.value = null
    vi.stubGlobal('fetch', vi.fn())
  })

  afterEach(() => {
    localStorage.clear()
    currentUser.value = null
    document.documentElement.removeAttribute('data-theme')
    document.documentElement.style.removeProperty('color-scheme')
    vi.unstubAllGlobals()
  })

  it('uploads the selected image and displays the saved avatar', async () => {
    const profile = {
      id: 1,
      first_name: 'Arafat',
      email: 'shopper@example.com',
      avatar_url: null,
    }
    const updatedProfile = {
      ...profile,
      avatar_url: '/uploads/avatars/abc123.png',
    }
    fetch
      .mockResolvedValueOnce(jsonResponse(profile))
      .mockResolvedValueOnce(jsonResponse({
        email_notifications_enabled: true,
        browser_notifications_enabled: true,
        browser_push_supported: false,
        vapid_public_key: null,
      }))
      .mockResolvedValueOnce(jsonResponse(updatedProfile))

    const wrapper = mount(Settings)
    await flushPromises()

    const file = new File(['image'], 'profile.png', { type: 'image/png' })
    const input = wrapper.find('#avatar-file')
    Object.defineProperty(input.element, 'files', {
      configurable: true,
      value: [file],
    })
    await input.trigger('change')
    await wrapper.find('.card-footer .primary-btn').trigger('click')
    await flushPromises()

    expect(fetch).toHaveBeenCalledTimes(3)
    const [url, options] = fetch.mock.calls.find(
      ([requestUrl]) => requestUrl.endsWith('/auth/me/avatar'),
    )
    expect(url).toBe('http://127.0.0.1:8000/api/v1/auth/me/avatar')
    expect(options.method).toBe('PUT')
    expect(options.headers.Authorization).toBe('Bearer test-token')
    expect(options.body).toBeInstanceOf(FormData)
    expect(wrapper.find('.profile-preview img').attributes('src')).toBe(
      'http://127.0.0.1:8000/uploads/avatars/abc123.png',
    )
    expect(wrapper.text()).toContain('Profile photo updated.')
  })

  it('saves the first name to the authenticated profile', async () => {
    const profile = {
      id: 1,
      first_name: null,
      email: 'shopper@example.com',
      avatar_url: null,
    }
    const updatedProfile = { ...profile, first_name: 'Arafat' }
    fetch
      .mockResolvedValueOnce(jsonResponse(profile))
      .mockResolvedValueOnce(jsonResponse({
        email_notifications_enabled: true,
        browser_notifications_enabled: true,
        browser_push_supported: false,
        vapid_public_key: null,
      }))
      .mockResolvedValueOnce(jsonResponse(updatedProfile))

    const wrapper = mount(Settings)
    await flushPromises()
    await wrapper.find('#profile-first-name').setValue('Arafat')
    await wrapper.find('.card-footer .secondary-btn').trigger('click')
    await flushPromises()

    const [url, options] = fetch.mock.calls.find(
      ([requestUrl, requestOptions]) =>
        requestUrl.endsWith('/auth/me') && requestOptions?.method === 'PATCH',
    )
    expect(url).toBe('http://127.0.0.1:8000/api/v1/auth/me')
    expect(options.method).toBe('PATCH')
    expect(JSON.parse(options.body)).toEqual({ first_name: 'Arafat' })
    expect(wrapper.find('.profile-preview strong').text()).toBe('Arafat')
    expect(wrapper.text()).toContain('First name saved.')
  })

  it('applies and persists the selected theme in this browser', async () => {
    fetch
      .mockResolvedValueOnce(jsonResponse({
        id: 1,
        first_name: 'Arafat',
        email: 'shopper@example.com',
        avatar_url: null,
      }))
      .mockResolvedValueOnce(jsonResponse({
        email_notifications_enabled: true,
        browser_notifications_enabled: true,
        browser_push_supported: false,
        vapid_public_key: null,
      }))

    const wrapper = mount(Settings)
    await flushPromises()
    await wrapper.find('#theme-choice').setValue('dark')

    expect(localStorage.getItem('price-alerts-theme')).toBe('dark')
    expect(document.documentElement.dataset.theme).toBe('dark')
    expect(wrapper.find('[role="status"]').text()).toBe('Theme saved.')
  })

  it('loads the saved browser theme preference', async () => {
    localStorage.setItem('price-alerts-theme', 'dark')
    fetch
      .mockResolvedValueOnce(jsonResponse({
        id: 1,
        first_name: 'Arafat',
        email: 'shopper@example.com',
        avatar_url: null,
      }))
      .mockResolvedValueOnce(jsonResponse({
        email_notifications_enabled: true,
        browser_notifications_enabled: true,
        browser_push_supported: false,
        vapid_public_key: null,
      }))

    const wrapper = mount(Settings)
    await flushPromises()

    expect(wrapper.find('#theme-choice').element.value).toBe('dark')
  })
})
