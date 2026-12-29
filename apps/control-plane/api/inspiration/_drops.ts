import { driveDownloadFile } from '../_google.js'
import { supabase } from '../_supabase.js'
import { dropKind, identity, key, parseDrop, seedInput, type Item } from './_markdown.js'
import { fileHash, type DriveFile } from './_scan.js'

// Separate ledger version: one recovery of files the generic extractor already settled.
// The existing unique live-URL index is still the final arbiter on concurrent scans.
const MODEL = 'mymu-markdown-v1'
const ledgerKey = (f: DriveFile) => MODEL + ':' + f.id + ':' + (f.modifiedTime || '')
type History = Map<string, { id: string }>
type Receipt = { kind: string; day: string; status: string; items?: number; inserted?: number; existing?: number; pointers?: number; error?: string }

async function history(now: Date): Promise<History> {
  const recent: History = new Map()
  const since = new Date(now.getTime() - 60 * 86400000).toISOString()
  for (let start = 0; start < 30000; start += 500) {
    const { data, error } = await supabase.from('content_ideas').select('id,source_url')
      .gte('created_at', since).not('source_url', 'is', null).order('id').range(start, start + 499)
    if (error || !data) throw new Error('history_read_failed')
    for (const r of data) recent.set(key(r.source_url), { id: r.id })
    if (data.length < 500) return recent
  }
  throw new Error('history_over_limit')
}

async function save(f: DriveFile, items: Item[], hash: string, now: Date, recent: History, receipt: Receipt) {
  const run = 'drive-scan-mymu-' + now.toISOString().slice(0, 16)
  const ids = new Set<string>()
  const observatory = []
  const day = receipt.day
  receipt.inserted = 0
  receipt.existing = 0
  for (const item of items) {
    const keys = [identity(item), ...item.links].map(key)
    let found = keys.map(k => recent.get(k)).find(Boolean)
    if (!found) {
      const { data, error } = await supabase.rpc('upsert_inspiration_seed', { p: seedInput(item, f.id, run) })
      if (error || !data?.id || !['inserted', 'recurrence'].includes(data.action)) {
        throw new Error('idea_write_failed' + (error?.code && /^[A-Z0-9]+$/.test(error.code) ? '_' + error.code : ''))
      }
      found = { id: data.id }
      if (data.action === 'inserted') receipt.inserted++
      else receipt.existing++
    } else receipt.existing++
    for (const k of keys) recent.set(k, found)
    if (ids.has(found.id)) continue
    ids.add(found.id)
    if (item.kind === 'seed') observatory.push({ kind: 'seed', observed_on: day })
    else if (item.links[0].startsWith('https://')) observatory.push({
      kind: 'weekly', observed_on: day, published_at: item.published, title: item.title, url: item.links[0],
    })
  }
  receipt.pointers = observatory.length
  const stamp = now.toISOString()
  const { error } = await supabase.from('content_inspiration_artifacts').upsert({
    canonical_key: 'drive:' + hash, input_kind: 'text', status: 'complete', scope: 'everything',
    source_url: 'https://drive.google.com/file/d/' + f.id + '/view', source_label: f.name, content_hash: hash,
    source_meta: { drive_file_id: f.id, file_key: ledgerKey(f), modified_at: f.modifiedTime },
    analysis: { model: MODEL, outcome: 'seed', idea_ids: [...ids], observatory },
    analyzed_at: stamp, content_idea_id: ids.size === 1 ? [...ids][0] : null,
  }, { onConflict: 'canonical_key' })
  if (error) throw new Error('receipt_write_failed')
  const ledger = await supabase.from('inspiration_drive_files').upsert({
    file_key: ledgerKey(f), file_id: f.id, name: f.name, mime_type: f.mimeType, size_bytes: Number(f.size || 0),
    modified_at: f.modifiedTime || null, run_ref: run, processed_at: stamp, skip_reason: null, attempts: 0, retry_after: null,
  }, { onConflict: 'file_key' })
  if (ledger.error) throw new Error('ledger_write_failed')
}

// The dashboard and cron use the same path. The diagnostic read never runs a model or writes.
export async function processDrops(files: DriveFile[], now: Date, write: boolean) {
  const results: Receipt[] = []
  const named = files.filter(f => f.id && dropKind(f))
  if (!named.length) return results
  if (named.length > 50) throw new Error('too_many_mymu_files')
  const ledger = await supabase.from('inspiration_drive_files').select('file_key').in('file_key', named.map(ledgerKey))
  if (ledger.error || !ledger.data) throw new Error('ledger_read_failed')
  const settled = new Set(ledger.data.map(r => r.file_key))
  let recent: History | undefined
  for (const f of named) {
    const day = (f.modifiedTime || now.toISOString()).slice(0, 10)
    const receipt: Receipt = { kind: dropKind(f)!, day, status: 'pending' }
    results.push(receipt)
    try {
      if (settled.has(ledgerKey(f))) {
        receipt.status = 'settled'
        if (write) continue
      }
      if (Number(f.size) > 512000) throw new Error('document_too_large')
      const bytes = await driveDownloadFile(f.id, f.mimeType || 'text/markdown')
      if (!bytes) throw new Error('download_failed')
      const items = parseDrop(f.name!, new TextDecoder('utf-8', { fatal: true }).decode(bytes))
      receipt.items = items.length
      recent ??= await history(now)
      if (write) {
        await save(f, items, fileHash(bytes), now, recent, receipt)
        receipt.status = 'settled'
      } else {
        receipt.existing = items.filter(item => [identity(item), ...item.links].some(url => recent!.has(key(url)))).length
        const artifact = await supabase.from('content_inspiration_artifacts').select('analysis')
          .eq('canonical_key', 'drive:' + fileHash(bytes)).maybeSingle()
        if (artifact.error) throw new Error('receipt_read_failed')
        const analysis = artifact.data?.analysis
        receipt.pointers = analysis?.model === MODEL ? analysis.observatory?.length || 0 : 0
        if (receipt.status === 'settled' && analysis?.model !== MODEL) throw new Error('receipt_missing')
      }
    } catch (e) {
      const code = e instanceof Error ? e.message : ''
      receipt.status = 'failed'
      receipt.error = /^[a-z][a-z_0-9]{2,50}(_[A-Z0-9]+)?$/.test(code) ? code : 'drop_read_failed'
    }
  }
  return results
}
