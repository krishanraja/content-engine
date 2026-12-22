import { readFileSync } from 'node:fs'
import { describe, expect, it, vi } from 'vitest'

vi.mock('../../apps/control-plane/api/_supabase.js', () => ({ supabase: {} }))
const { WATCH_BACKUP_EVENT, WATCH_BACKUP_MACHINE, dispatchWatchBackup } = await import('../../apps/control-plane/api/watch/_cloudBackup.js')
const { CLOUD_GRACE_MS } = await import('../../apps/control-plane/api/watch/_watch.js')

// The cloud backup for pasted links is started by the engine, not only by GitHub's schedule, which ran it about three
// times a day against 96 asked for.

const NOW = new Date('2026-12-22T12:00:00Z')
const link = (waitedMs: number, over: Record<string, unknown> = {}) => ({
  id: 'r1', url: 'https://example.com/post', url_key: 'k', platform: 'instagram', lane: null, note: null, status: 'queued', attempts: 0,
  claimed_by: null, claimed_at: null, requested_at: new Date(NOW.getTime() - waitedMs).toISOString(), ...over,
})
const store = (rows: unknown[]) => ({ claimable: async () => rows }) as never
const env = { OFFDAY_REVISE_DISPATCH_TOKEN: 'not-a-token' }

function github(status = 204) {
  const calls: Array<{ url: string; body: any }> = []
  const fetcher = async (url: string, init: { body: string }) => { calls.push({ url, body: JSON.parse(init.body) }); return { status, text: async () => 'no' } }
  return { calls, fetcher }
}

describe('the cloud backup starts when a link needs it', () => {
  it('sends one dispatch with a count and no link once a link has waited past the grace', async () => {
    const { calls, fetcher } = github()
    expect(await dispatchWatchBackup(store([link(CLOUD_GRACE_MS + 1000)]), NOW, env, fetcher)).toEqual({ sent: true, waiting: 1 })
    expect(calls).toEqual([{ url: 'https://api.github.com/repos/krishanraja/content-engine/dispatches', body: { event_type: WATCH_BACKUP_EVENT, client_payload: { waiting: 1 } } }])
  })

  it('leaves a fresh link to the worker and the home computers, and a failed try to its wait', async () => {
    const { calls, fetcher } = github()
    const rows = [link(60_000), link(CLOUD_GRACE_MS * 2, { attempts: 1, updated_at: new Date(NOW.getTime() - 60_000).toISOString() })]
    expect(await dispatchWatchBackup(store(rows), NOW, env, fetcher)).toEqual({ sent: false, waiting: 0, reason: 'nothing_waiting' })
    expect(calls).toEqual([])
  })

  it('never throws: no token, a refusal and an unreadable queue are answers', async () => {
    const waiting = store([link(CLOUD_GRACE_MS + 1000)])
    expect(await dispatchWatchBackup(waiting, NOW, {}, github().fetcher)).toEqual({ sent: false, waiting: 1, reason: 'not_configured' })
    expect(await dispatchWatchBackup(waiting, NOW, env, github(401).fetcher)).toMatchObject({ sent: false, reason: 'failed', error: 'github 401: no' })
    expect(await dispatchWatchBackup({ claimable: async () => { throw new Error('down') } } as never, NOW, env, github().fetcher)).toEqual({ sent: false, waiting: null, reason: 'store_unavailable' })
  })

  it('names the event and the machine the workflow has', () => {
    const workflow = readFileSync('.github/workflows/watch-cloud.yml', 'utf8')
    expect(workflow).toContain(`types: [${WATCH_BACKUP_EVENT}]`)
    expect(workflow).toContain(`MACHINE: ${WATCH_BACKUP_MACHINE}\n`)
  })
})
