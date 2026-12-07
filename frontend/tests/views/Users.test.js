import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'

import Users from '../../src/views/Users.vue'
import { currentUser } from '../../src/services/api'

const initialUsers = [
  {
    id: 1,
    first_name: 'Admin Account',
    email: 'admin@example.com',
    role: 'admin',
    is_active: true,
    created_at: '2026-01-01T00:00:00Z',
  },
  {
    id: 2,
    first_name: 'Shopper',
    email: 'shopper@example.com',
    role: 'user',
    is_active: true,
    created_at: '2026-01-02T00:00:00Z',
  },
]

function jsonResponse(body, status = 200) {
  return {
    ok: status >= 200 && status < 300,
    status,
    text: async () => JSON.stringify(body),
  }
}

describe('Users view', () => {
  let users

  beforeEach(() => {
    users = structuredClone(initialUsers)
    currentUser.value = { ...initialUsers[0] }
    localStorage.setItem('access_token', 'test-token')
    vi.stubGlobal('fetch', vi.fn(async (url, options = {}) => {
      if (url.endsWith('/api/v1/admin/users') && !options.method) {
        return jsonResponse(users)
      }
      if (url.endsWith('/api/v1/admin/users') && options.method === 'POST') {
        const created = {
          ...JSON.parse(options.body),
          id: 3,
          created_at: '2026-01-03T00:00:00Z',
        }
        users.push(created)
        return jsonResponse(created, 201)
      }
      const userMatch = url.match(/\/api\/v1\/admin\/users\/(\d+)$/)
      if (userMatch && options.method === 'PATCH') {
        const user = users.find(item => item.id === Number(userMatch[1]))
        Object.assign(user, JSON.parse(options.body))
        return jsonResponse(user)
      }
      if (userMatch && options.method === 'DELETE') {
        users = users.filter(item => item.id !== Number(userMatch[1]))
        return { ok: true, status: 204, text: async () => '' }
      }
      throw new Error(`Unexpected request: ${options.method ?? 'GET'} ${url}`)
    }))
  })

  afterEach(() => {
    currentUser.value = null
    localStorage.clear()
    vi.unstubAllGlobals()
  })

  it('loads real user records and creates accounts through the admin API', async () => {
    const wrapper = mount(Users)
    await flushPromises()

    expect(wrapper.text()).toContain('Admin Account')
    expect(wrapper.text()).toContain('shopper@example.com')
    expect(wrapper.findAll('.stat-card strong').map(item => item.text())).toEqual([
      '2',
      '2',
      '1',
      '0',
    ])
    expect(wrapper.findAll('.delete-btn')[0].element.disabled).toBe(true)

    await wrapper.find('.add-user-btn').trigger('click')
    await wrapper.find('#user-name').setValue('New Shopper')
    await wrapper.find('#user-email').setValue('new@example.com')
    await wrapper.find('#user-password').setValue('initial-password')
    await wrapper.find('form').trigger('submit')
    await flushPromises()

    const createCall = fetch.mock.calls.find(([, options]) => options.method === 'POST')
    expect(JSON.parse(createCall[1].body)).toMatchObject({
      first_name: 'New Shopper',
      email: 'new@example.com',
      password: 'initial-password',
      role: 'user',
      is_active: true,
    })
    expect(wrapper.text()).toContain('new@example.com')
  })

  it('updates and deletes users through the API and shows authorization failures', async () => {
    const wrapper = mount(Users)
    await flushPromises()
    await wrapper.findAll('.action-btn')[0].trigger('click')
    await wrapper.find('#user-name').setValue('Updated Shopper')
    await wrapper.find('form').trigger('submit')
    await flushPromises()

    expect(fetch).toHaveBeenCalledWith(
      expect.stringContaining('/api/v1/admin/users/1'),
      expect.objectContaining({
        method: 'PATCH',
        headers: expect.objectContaining({ Authorization: 'Bearer test-token' }),
      }),
    )

    vi.stubGlobal(
      'fetch',
      vi.fn(async () => jsonResponse({ detail: 'Administrator access required.' }, 403)),
    )
    const deniedWrapper = mount(Users)
    await flushPromises()
    expect(deniedWrapper.find('[role="alert"]').text()).toContain(
      'Administrator access required.',
    )
  })
})
