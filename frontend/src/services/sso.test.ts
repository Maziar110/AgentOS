import { beforeEach, describe, expect, it, vi } from 'vitest'
import api from './api'
import { fetchSsoConfig, ssoLoginUrl } from './sso'

// sso.ts was at 28% coverage. The api instance is the shared axios mock
// from src/test/setup.ts.
const mockApi = api as any

describe('sso service', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('fetches the public SSO config', async () => {
    mockApi.get.mockResolvedValue({
      data: { enabled: true, configured: true, display_name: 'Okta', issuer_url: 'https://idp.example' },
    })
    const result = await fetchSsoConfig()
    expect(mockApi.get).toHaveBeenCalledWith('/auth/sso/config')
    expect(result.display_name).toBe('Okta')
  })

  it('builds the login URL with the frontend origin', () => {
    const url = ssoLoginUrl()
    expect(url).toContain('/auth/sso/login?')
    expect(url).toContain(`frontend_origin=${encodeURIComponent(window.location.origin)}`)
    expect(url).not.toContain('next=')
  })

  it('carries the next path through the login URL', () => {
    const url = ssoLoginUrl('/dashboard')
    expect(url).toContain('next=%2Fdashboard')
  })
})
