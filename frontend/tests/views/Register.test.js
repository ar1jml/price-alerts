import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'

const { mockRoute, mockRouterPush } = vi.hoisted(() => ({
  mockRoute: { query: {} },
  mockRouterPush: vi.fn(),
}))

vi.mock('vue-router', () => ({
  useRoute: () => mockRoute,
  useRouter: () => ({ push: mockRouterPush }),
}))

import Register from '../../src/views/Register.vue'

describe('Register.vue', () => {
  beforeEach(() => {
    mockRoute.query = {}
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: true,
        status: 201,
        json: async () => ({ id: 1, first_name: 'Arafat' }),
      }),
    )
  })

  afterEach(() => {
    vi.unstubAllGlobals()
    mockRouterPush.mockReset()
  })

  it('sends the entered first name when creating an account', async () => {
    const wrapper = mount(Register)

    await wrapper.find('#register-first-name').setValue('Arafat')
    await wrapper.find('#register-email').setValue('shopper@example.com')
    await wrapper.find('#register-password').setValue('a-local-test-password')
    await wrapper.find('form').trigger('submit')
    await flushPromises()

    const [, options] = fetch.mock.calls[0]
    expect(JSON.parse(options.body)).toEqual({
      first_name: 'Arafat',
      email: 'shopper@example.com',
      password: 'a-local-test-password',
    })
  })

  it('requests a password reset using the sign-in email', async () => {
    mockRoute.query = { mode: 'signin' }
    fetch.mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({
        message: 'If an account exists for that email, a password reset link has been sent.',
      }),
    })
    const wrapper = mount(Register)

    await wrapper.find('#signin-email').setValue('shopper@example.com')
    await wrapper.find('.forgot-password').trigger('click')
    await flushPromises()

    expect(fetch).toHaveBeenCalledWith(
      'http://127.0.0.1:8000/api/v1/auth/password-reset/request',
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify({ email: 'shopper@example.com' }),
      }),
    )
  })
})
