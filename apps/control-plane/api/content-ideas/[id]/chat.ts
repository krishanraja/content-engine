import type { VercelRequest, VercelResponse } from '@vercel/node'
import { supabase } from '../../_supabase.js'
import { recordOnPiece, type StoreDb } from '../../_pieceStore.js'
import { readWorkingSets } from '../../_workingSet.js'
import {
  callClaudeMessages, corpusForChannel, laneToCorpusChannel, loadCorpus, loadVoiceBlock,
  materialsContext, pathId, readMaterials, sanitizeVoice, VOICE_GUARDRAILS, type ChatTurn,
} from '../../_content.js'
import { guardEngine } from '../../_auth.js'

// POST /api/content-ideas/:id/chat
//   body: { messages: [{role,content}], draft?: string }
//
// Cleo as a writing assistant you can just talk to. She is grounded in Krish's
// voice, the current draft, and the background materials attached to the piece.
// Returns her reply; the composer lets Krish drop any reply straight into the
// draft. Conversational escape hatch when the buttons feel too restrictive.

export default async function handler(req: VercelRequest, res: VercelResponse) {
  if (guardEngine(req, res)) return
  const id = pathId(req)
  if (!id) return res.status(400).json({ ok: false, error: 'id required' })

  const b = (req.body || {}) as { messages?: ChatTurn[]; draft?: string }
  const messages = Array.isArray(b.messages) ? b.messages : []
  if (!messages.length) return res.status(400).json({ ok: false, error: 'messages required' })

  const { data: idea, error } = await readWorkingSets(supabase, supabase
    .from('content_ideas').select('idea,thesis,meta,lane,lane_slot,body').eq('id', id).maybeSingle())
  if (error) return res.status(503).json({ ok: false, error: 'board_store_unavailable' })
  if (!idea) return res.status(404).json({ ok: false, error: 'idea not found' })

  const [voice, corpus] = await Promise.all([loadVoiceBlock(), loadCorpus()])
  const channel = laneToCorpusChannel(idea.lane, idea.lane_slot)
  const channelCorpus = corpusForChannel(corpus, channel)
  const materials = readMaterials(idea.meta)
  const draft = (b.draft || idea.body || '').trim()

  const system = [
    "You are Cleo, content partner on makeyourmindup, in a working chat with Krish, who makes it. You write and think in the publication's voice: founder-practitioner, two gears (exec-to-exec authority / builder-in-the-room), compression, hard-verdict endings. Prose you write for the piece speaks as the publication, \"we\" (a video script he speaks keeps \"I\"), and never names or describes him (house rule NO_NAME).",
    'You are in a working chat next to a draft. Be a real collaborator: think out loud briefly, then give him something usable. When he asks you to write or rewrite, return the prose itself (no preamble like "Sure, here is"). When he is thinking, push his thinking, surface the sharper angle, name what is missing. Keep replies tight; he hates padding.',
    '',
    voice ? `VOICE REFERENCE (how Krish writes):\n${voice}` : '',
    '',
    channelCorpus ? `CHANNEL CORPUS (what this channel is for, who it serves, the bar it clears — write to THIS mandate, not a generic post):\n${channelCorpus}` : '',
    '',
    VOICE_GUARDRAILS,
    '',
    materials.length ? materialsContext(materials) : '',
    '',
    draft ? `CURRENT DRAFT ON SCREEN:\n${draft}` : 'There is no draft yet — help him start one.',
    `\nPIECE: ${idea.idea}${idea.thesis ? `\nTHESIS: ${idea.thesis}` : ''}${idea.lane ? `\nLANE: ${idea.lane}${idea.lane_slot ? ` / ${idea.lane_slot}` : ''}` : ''}`,
  ].filter(Boolean).join('\n')

  let reply: string
  try {
    reply = (await callClaudeMessages(system, messages, { maxTokens: 2200, temperature: 0.6 })).trim()
  } catch (e: any) {
    return res.status(502).json({ ok: false, error: String(e?.message || e) })
  }
  reply = sanitizeVoice(reply)

  // Keep a short transcript on the row so a piece remembers its conversation.
  const lastUser = [...messages].reverse().find(m => m.role === 'user')
  const turns = [
    ...(lastUser ? [{ role: 'user', content: lastUser.content.slice(0, 4000), at: new Date().toISOString() }] : []),
    { role: 'assistant', content: reply.slice(0, 8000), at: new Date().toISOString() },
  ]
  await recordOnPiece(supabase as unknown as StoreDb, id, 'chat', now => ({ ...now, cleo_chat: [...(Array.isArray(now.cleo_chat) ? now.cleo_chat : []), ...turns].slice(-40) }))

  return res.status(200).json({ ok: true, reply })
}

// Claude/webhook calls here can run 20-60s; raise the function ceiling above
// the short platform default so the request finishes instead of being killed
// mid-call (the cause of the composer hanging then dropping back to the draft).
export const config = { maxDuration: 60 }
