import { beforeEach, describe, expect, it, vi } from 'vitest'
import api from './api'
import {
  downloadStoredArtifact,
  fetchStorageSettings,
  saveStorageSettings,
  testStorageConnection,
} from './storage'

// storage.ts had 0% coverage. The api instance is the shared axios mock
// from src/test/setup.ts.
const mockApi = api as any

describe('storage service', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('fetches storage settings', async () => {
    mockApi.get.mockResolvedValue({ data: { provider: 's3', bucket: 'b' } })
    const result = await fetchStorageSettings()
    expect(mockApi.get).toHaveBeenCalledWith('/admin/settings/storage')
    expect(result.provider).toBe('s3')
  })

  it('saves settings and unwraps the settings object', async () => {
    mockApi.patch.mockResolvedValue({
      data: { settings: { provider: 'local' }, restarted: false },
    })
    const result = await saveStorageSettings({ provider: 'local' })
    expect(mockApi.patch).toHaveBeenCalledWith('/admin/settings/storage', {
      provider: 'local',
    })
    expect(result.provider).toBe('local')
  })

  it('tests the storage connection', async () => {
    mockApi.post.mockResolvedValue({
      data: { ok: true, backend: 's3', detail: 'reachable' },
    })
    const result = await testStorageConnection()
    expect(mockApi.post).toHaveBeenCalledWith('/admin/settings/storage/test')
    expect(result.ok).toBe(true)
  })

  it('opens the presigned URL on a 302 download', async () => {
    mockApi.get.mockResolvedValue({
      status: 302,
      headers: { location: 'https://bucket.example/file?sig=1' },
      data: null,
    })
    const open = vi.spyOn(window, 'open').mockImplementation(() => null)
    await downloadStoredArtifact('ws1', 'art1', 'report.pdf')
    expect(open).toHaveBeenCalledWith(
      'https://bucket.example/file?sig=1',
      '_blank',
      'noopener',
    )
    open.mockRestore()
  })

  it('downloads streamed bytes as a file', async () => {
    mockApi.get.mockResolvedValue({ status: 200, headers: {}, data: new Blob(['x']) })
    const createObjectURL = vi.fn(() => 'blob:fake')
    const revokeObjectURL = vi.fn()
    ;(URL as any).createObjectURL = createObjectURL
    ;(URL as any).revokeObjectURL = revokeObjectURL
    const click = vi
      .spyOn(HTMLAnchorElement.prototype, 'click')
      .mockImplementation(() => {})
    await downloadStoredArtifact('ws1', 'art1', 'report.pdf')
    expect(createObjectURL).toHaveBeenCalled()
    expect(click).toHaveBeenCalled()
    expect(revokeObjectURL).toHaveBeenCalledWith('blob:fake')
    click.mockRestore()
  })
})
