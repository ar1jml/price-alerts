import { afterEach, describe, expect, it } from 'vitest'
import router from '../src/router'

afterEach(async () => {
  localStorage.clear()
  await router.push('/login')
})

describe('dashboard route authentication', () => {
  it('redirects unauthenticated visitors from dashboard pages to login', async () => {
    await router.push('/dashboard/products')

    expect(router.currentRoute.value.name).toBe('Login')
  })

  it('allows visitors with an access token to open dashboard pages', async () => {
    localStorage.setItem('access_token', 'test-token')

    await router.push('/dashboard/products')

    expect(router.currentRoute.value.name).toBe('Products')
  })
})
