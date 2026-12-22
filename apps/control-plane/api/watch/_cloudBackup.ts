import { waiting, type WatchStore } from './_watch.js'
import { watchStore } from './_watchStore.js'

// The cloud backup for pasted links, started when a link needs it. .github/workflows/watch-cloud.yml looks every 15
// minutes by its own schedule, but GitHub drops most of a busy schedule: in the 14 days to 21 December 2026 it ran 42
// times, with gaps of 3 to 27 hours, so a link nobody else took could wait a day. The engine's ten-minute job
// (api/library/recordings/drive-inbox.ts) now asks here on every run: when a link has waited past the backup's own
// grace (_watch.ts, CLOUD_GRACE_MS) with nobody on it, it starts the workflow with a repository_dispatch of type
// `watch-waiting`. The schedule stays as the last resort.
//
// The token is the one the board already starts its jobs with (api/board/_offdayRevise.ts, docs/INTEGRATIONS.md).
// Without it nothing is sent and the answer says so. A dispatch that fails never fails the job that asked: the next
// run asks again while the link still waits. The payload carries a count, never a link.

export const WATCH_BACKUP_EVENT = 'watch-waiting'
export const WATCH_BACKUP_REPO = 'krishanraja/content-engine'
/** The machine name watch-cloud.yml claims with (its MACHINE). */
export const WATCH_BACKUP_MACHINE = 'cloud-gh'

export type WatchBackupDispatch =
  | { sent: true; waiting: number }
  | { sent: false; waiting: number | null; reason: 'nothing_waiting' | 'store_unavailable' | 'not_configured' | 'failed'; error?: string }

type Fetcher = (url: string, init: { method: string; headers: Record<string, string>; body: string }) => Promise<{ status: number; text(): Promise<string> }>

export async function dispatchWatchBackup(
  store: WatchStore = watchStore,
  now: Date = new Date(),
  env: Record<string, string | undefined> = process.env,
  fetcher: Fetcher = fetch as unknown as Fetcher,
): Promise<WatchBackupDispatch> {
  let count: number
  try { count = await waiting(store, WATCH_BACKUP_MACHINE, now) } catch { return { sent: false, waiting: null, reason: 'store_unavailable' } }
  if (count < 1) return { sent: false, waiting: 0, reason: 'nothing_waiting' }
  const token = String(env.OFFDAY_REVISE_DISPATCH_TOKEN || env.PLACE_TAKES_DISPATCH_TOKEN || '').trim()
  if (!token) return { sent: false, waiting: count, reason: 'not_configured' }
  const repo = String(env.CONTENT_ENGINE_REPO || '').trim() || WATCH_BACKUP_REPO
  try {
    const r = await fetcher(`https://api.github.com/repos/${repo}/dispatches`, {
      method: 'POST',
      headers: { Authorization: `Bearer ${token}`, Accept: 'application/vnd.github+json', 'Content-Type': 'application/json', 'X-GitHub-Api-Version': '2022-11-28' },
      body: JSON.stringify({ event_type: WATCH_BACKUP_EVENT, client_payload: { waiting: count } }),
    })
    if (r.status === 204) return { sent: true, waiting: count }
    const text = await r.text().catch(() => '')
    return { sent: false, waiting: count, reason: 'failed', error: `github ${r.status}: ${text.slice(0, 120)}` }
  } catch (e: unknown) {
    return { sent: false, waiting: count, reason: 'failed', error: (e as Error)?.message?.slice(0, 120) || 'dispatch failed' }
  }
}
