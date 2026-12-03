// The fleet model route: Control Center's cheap models, for a read or an embedding this engine would otherwise pay for
// at Opus prices (Ruling, Krish, 2026-12-03: fleet callers may call the cheap models without asking each time, within
// their daily cap and the $18 monthly ceiling; nothing they produce sends, posts or spends anything else).
//
//   POST <CONTROL_CENTER_URL>/api/models/content-engine, Authorization: Bearer ENGINE_OPERATOR_TOKEN
//   chat:  { kind: 'chat', job: 'read' | 'draft', label, system, user, max_tokens, json } -> { ok, model, text, usage, cost_usd }
//   embed: { kind: 'embed', label, input: string[] (1 to 32, each at most 30,000 characters), dimensions }
//          -> { ok, model, vectors, usage, cost_usd }
//
// Control Center keeps the caller's daily cap ($0.30 for this engine) and the fleet's monthly ceiling, refuses past them
// (daily_cap_reached, monthly_ceiling_reached), and keeps tokens and dollars, never a prompt or an answer (its
// api/_fleetModels.ts). This side bounds every loop that calls it as well, and never throws: every caller falls back to
// what it did before when the route is down, refused or unconfigured. Pure apart from the one fetch: no database client,
// so a unit test runs it on a fake fetch.

export const FLEET_CALLER = 'content-engine'
export const DEFAULT_CONTROL_CENTER_URL = 'https://controlcenter.krishraja.com'
/** The answers Control Center gives a refused call, as it words them. */
export const FLEET_ERRORS = ['daily_cap_reached', 'monthly_ceiling_reached', 'unknown_caller', 'unauthorized', 'registry_unreadable', 'not_configured'] as const
/** Control Center's own limits on an embed call (its FLEET_MAX_EMBED_INPUTS and FLEET_MAX_EMBED_CHARS). */
export const FLEET_MAX_EMBED_INPUTS = 32
export const FLEET_MAX_EMBED_CHARS = 30_000
/** A long read on Bedrock can take minutes; Control Center stops each provider call at 240 seconds. */
export const FLEET_TIMEOUT_MS = 120_000
const LABEL = /^[a-z0-9][a-z0-9._:-]{0,63}$/

export type FleetFetch = (url: string, init: { method: string; headers: Record<string, string>; body: string; signal: AbortSignal }) =>
  Promise<{ status: number; json(): Promise<unknown> }>

export interface FleetDeps {
  env?: Record<string, string | undefined>
  fetchImpl?: FleetFetch
  timeoutMs?: number
}

export interface FleetChatRequest {
  job?: 'read' | 'draft'
  model?: string
  label?: string
  system?: string
  user: string
  max_tokens: number
  json?: boolean
}

export type FleetChatResult =
  | { ok: true; model: string; text: string; costUsd: number; inputTokens: number; outputTokens: number }
  | { ok: false; error: string; status: number | null }

export type FleetEmbedResult =
  | { ok: true; model: string; vectors: number[][]; costUsd: number; inputTokens: number }
  | { ok: false; error: string; status: number | null }

/** Control Center's origin: CONTROL_CENTER_URL, else its public address. Kept here, in a module with no database
 *  client, so a pure caller can reach it; _controlCenter.ts re-exports it. */
export function controlCenterUrl(env: Record<string, string | undefined> = process.env): string {
  return (env.CONTROL_CENTER_URL || DEFAULT_CONTROL_CENTER_URL).replace(/\/+$/, '')
}

export function fleetUrl(env: Record<string, string | undefined> = process.env): string {
  return `${controlCenterUrl(env)}/api/models/${FLEET_CALLER}`
}

async function post(body: Record<string, unknown>, deps: FleetDeps): Promise<{ status: number | null; json: Record<string, unknown> | null; error?: string }> {
  const env = deps.env ?? process.env
  const token = (env.ENGINE_OPERATOR_TOKEN || '').trim()
  if (!token) return { status: null, json: null, error: 'no_token' }
  try {
    const r = await (deps.fetchImpl ?? (fetch as unknown as FleetFetch))(fleetUrl(env), {
      method: 'POST',
      headers: { 'content-type': 'application/json', authorization: `Bearer ${token}` },
      body: JSON.stringify(body),
      signal: AbortSignal.timeout(deps.timeoutMs ?? FLEET_TIMEOUT_MS),
    })
    const j = await r.json().catch(() => null)
    return { status: r.status, json: j && typeof j === 'object' && !Array.isArray(j) ? j as Record<string, unknown> : null }
  } catch (e) {
    const name = (e as Error)?.name
    return { status: null, json: null, error: name === 'TimeoutError' || name === 'AbortError' ? 'timeout' : 'unreachable' }
  }
}

function refusal(r: { status: number | null; json: Record<string, unknown> | null; error?: string }): { ok: false; error: string; status: number | null } {
  const said = typeof r.json?.error === 'string' ? r.json.error : null
  return { ok: false, error: said || r.error || `http_${r.status ?? 'none'}`, status: r.status }
}

const num = (v: unknown) => (typeof v === 'number' && Number.isFinite(v) ? v : 0)
const usageOf = (j: Record<string, unknown>) => (j.usage && typeof j.usage === 'object' ? j.usage as Record<string, unknown> : {})

/** One chat call on the fleet route. Never throws. */
export async function fleetChat(req: FleetChatRequest, deps: FleetDeps = {}): Promise<FleetChatResult> {
  if (!req.user.trim()) return { ok: false, error: 'empty_input', status: null }
  const body: Record<string, unknown> = { kind: 'chat', user: req.user, max_tokens: req.max_tokens }
  if (req.job) body.job = req.job
  if (req.model) body.model = req.model
  if (req.label && LABEL.test(req.label)) body.label = req.label
  if (req.system) body.system = req.system
  if (req.json) body.json = true
  const r = await post(body, deps)
  if (r.status !== 200 || r.json?.ok !== true || typeof r.json.text !== 'string') return refusal(r)
  const u = usageOf(r.json)
  return { ok: true, model: String(r.json.model ?? ''), text: r.json.text, costUsd: num(r.json.cost_usd), inputTokens: num(u.input_tokens), outputTokens: num(u.output_tokens) }
}

/** One embed call (Titan V2 by default) on the fleet route: at most FLEET_MAX_EMBED_INPUTS texts, each cut to
 *  FLEET_MAX_EMBED_CHARS. Answers one vector per input, in order, or a refusal. Never throws. */
export async function fleetEmbed(input: string[], opts: { label?: string; dimensions?: 256 | 512 | 1024; model?: string } = {}, deps: FleetDeps = {}): Promise<FleetEmbedResult> {
  const texts = input.map(t => t.slice(0, FLEET_MAX_EMBED_CHARS)).filter(t => t.trim())
  if (!texts.length || texts.length !== input.length) return { ok: false, error: 'empty_input', status: null }
  if (texts.length > FLEET_MAX_EMBED_INPUTS) return { ok: false, error: 'too_many_inputs', status: null }
  const body: Record<string, unknown> = { kind: 'embed', input: texts, dimensions: opts.dimensions ?? 1024 }
  if (opts.model) body.model = opts.model
  if (opts.label && LABEL.test(opts.label)) body.label = opts.label
  const r = await post(body, deps)
  const vectors = r.json?.vectors
  if (r.status !== 200 || r.json?.ok !== true || !Array.isArray(vectors) || vectors.length !== texts.length
    || !vectors.every(v => Array.isArray(v) && v.length > 0 && v.every(x => typeof x === 'number'))) return refusal(r)
  return { ok: true, model: String(r.json.model ?? ''), vectors: vectors as number[][], costUsd: num(r.json.cost_usd), inputTokens: num(usageOf(r.json).input_tokens) }
}
