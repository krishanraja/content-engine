import { beforeEach, describe, expect, it, vi } from 'vitest'

// GET /api/inspiration/drive-scan with Drive and the ledger stubbed: what a run says about files it cannot read.

vi.hoisted(() => { process.env.CRON_SECRET = 'c'.repeat(40) })
const drive = vi.hoisted(() => ({ files: [] as unknown[] }))
vi.mock('../../apps/control-plane/api/_supabase.js', () => ({ supabase: {} }))
vi.mock('../../apps/control-plane/api/_runs.js', () => ({ withContentRun: (_job: string, handler: unknown) => handler }))
vi.mock('../../apps/control-plane/api/_content.js', () => ({ loadConfig: async () => ({ cleo_inspiration_folder_id: 'folder' }), callClaudeBlocks: async () => { throw new Error('no model call here') } }))
vi.mock('../../apps/control-plane/api/_google.js', () => ({
  googleConfigured: () => true,
  driveListFolder: async () => ({ ok: true, files: drive.files }),
  driveProbeFolder: async () => ({ reachable: true, total: 88, newestModified: '2026-11-18T00:00:00Z' }),
  driveDownloadFile: async () => null,
}))
const { default: handler } = await import('../../apps/control-plane/api/inspiration/drive-scan.js')

async function scan() {
  let body: any
  const res = { statusCode: 200, setHeader() { return res }, status(c: number) { res.statusCode = c; return res }, json(b: unknown) { body = b; return res }, end() { return res } }
  await (handler as any)({ method: 'GET', headers: { authorization: `Bearer ${'c'.repeat(40)}` }, query: {} }, res)
  return body
}
const file = (mimeType: string, hoursAgo = 1) => ({ id: mimeType, name: 'a private name', mimeType, modifiedTime: new Date(Date.now() - hoursAgo * 3_600_000).toISOString() })

beforeEach(() => { drive.files = [] })

describe('the inspiration scan says what it could not read', () => {
  it('leaves a video to content-watcher and names its type', async () => {
    drive.files = [{ ...file('video/mp4'), name: 'a clip.mp4' }]
    const body = await scan()
    expect(body).toMatchObject({ ok: true, for_content_watcher: 1, unhandled: 0, unreadable_types: '1 video/mp4' })
    expect(body.skipped).toContain('(1 video/mp4). 1 of them content-watcher reads')
  })

  it('fails for a new file nothing reads, by type and never by name, and goes quiet after two days', async () => {
    drive.files = [file('application/zip')]
    const body = await scan()
    expect(body.ok).toBe(false)
    expect(body.error).toMatch(/^1 new file\(s\) .*1 application\/zip/)
    expect(JSON.stringify(body)).not.toContain('a private name')
    drive.files = [file('application/zip', 49)]
    expect(await scan()).toMatchObject({ ok: true, unhandled: 1 })
  })

  it('never fails for his Instagram inspo sheet, which another route reads by id', async () => {
    // The first run on the 22 Dec rule failed for this file: it is refreshed every few days and is not a drop.
    const xlsx = file('application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    drive.files = [{ ...xlsx, id: '1N3qftTy5aHiFjMkK_2c_O4rOvTAirw3N' }]
    expect(await scan()).toMatchObject({ ok: true, listed: 0, folder_reachable: true })
    drive.files = [xlsx]
    expect(await scan()).toMatchObject({ ok: false, unhandled: 1 })
  })

  it('reads a new sub-folder as a quiet folder', async () => {
    drive.files = [file('application/vnd.google-apps.folder')]
    expect(await scan()).toMatchObject({ ok: true, listed: 0, files_in_folder: 88 })
  })
})
