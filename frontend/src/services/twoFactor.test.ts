import { beforeEach, describe, expect, it, vi } from 'vitest'
import api from './api'
import {
  disableTwoFactor,
  fetchTwoFactorStatus,
  regenerateBackupCodes,
  startTwoFactorSetup,
  submitTwoFactorChallenge,
  verifyTwoFactorSetup,
} from './twoFactor'

// twoFactor.ts was at 18% coverage. The api instance is the shared axios
// mock from src/test/setup.ts.
const mockApi = api as any

describe('twoFactor service', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('fetches status', async () => {
    mockApi.get.mockResolvedValue({
      data: { enabled: true, enrolled: true, backup_codes_remaining: 5, required_by_policy: false },
    })
    const result = await fetchTwoFactorStatus()
    expect(mockApi.get).toHaveBeenCalledWith('/auth/2fa/status')
    expect(result.enabled).toBe(true)
  })

  it('starts setup with and without a challenge token', async () => {
    mockApi.post.mockResolvedValue({
      data: { secret: 's', otpauth_url: 'otpauth://x', qr_svg_data_uri: 'data:image/svg+xml,x' },
    })
    await startTwoFactorSetup()
    expect(mockApi.post).toHaveBeenCalledWith('/auth/2fa/setup', {
      challenge_token: null,
    })
    await startTwoFactorSetup('tok')
    expect(mockApi.post).toHaveBeenLastCalledWith('/auth/2fa/setup', {
      challenge_token: 'tok',
    })
  })

  it('verifies setup and returns backup codes', async () => {
    mockApi.post.mockResolvedValue({ data: { backup_codes: ['a', 'b'] } })
    const result = await verifyTwoFactorSetup('123456', 'tok')
    expect(mockApi.post).toHaveBeenCalledWith('/auth/2fa/verify-setup', {
      code: '123456',
      challenge_token: 'tok',
    })
    expect(result.backup_codes).toEqual(['a', 'b'])
  })

  it('disables with a code', async () => {
    mockApi.post.mockResolvedValue({ data: {} })
    await disableTwoFactor('123456')
    expect(mockApi.post).toHaveBeenCalledWith('/auth/2fa/disable', { code: '123456' })
  })

  it('regenerates backup codes and unwraps them', async () => {
    mockApi.post.mockResolvedValue({ data: { backup_codes: ['x'] } })
    const result = await regenerateBackupCodes()
    expect(mockApi.post).toHaveBeenCalledWith('/auth/2fa/backup-codes/regenerate', {})
    expect(result).toEqual(['x'])
  })

  it('submits the login challenge', async () => {
    mockApi.post.mockResolvedValue({
      data: { access_token: 'a', refresh_token: 'r', user: { id: 'u1' } },
    })
    const result = await submitTwoFactorChallenge('tok', '123456')
    expect(mockApi.post).toHaveBeenCalledWith('/auth/2fa/challenge', {
      challenge_token: 'tok',
      code: '123456',
    })
    expect(result.access_token).toBe('a')
  })
})
