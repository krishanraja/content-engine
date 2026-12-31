import { recordObservations, type ObservationInput, type DropReason } from '../../api/_observations.js'
import type { Candidate } from './feeds.js'
import type { FactRefusal } from './factRefusal.js'

// The edition's permanent record (AI observatory plan, 2026-12-03). The edition prints a dozen stories a day and,
// until now, the hundred or so ranked candidates it turned down existed only in a log line. Every candidate the hub
// ranked is written to trend_observations once the edition is saved (pipeline.ts): the ones it printed as surfaced,
// every other one with the stage that turned it down and why. A day too thin to print is recorded with every
// candidate withdrawn (`edition_thin`), because nobody saw any of it. Nothing here calls a model: it records what the
// stages already decided. A failure to record never fails the edition; it is counted in the run ledger
// (observations_failed).

/** The stage a candidate last reached, which names the collector (hub/<stage>). */
export type HubStage = 'shortlist' | 'relevance' | 'write' | 'fact' | 'curation' | 'trend' | 'edition'

export type HubOutcome = {
  stage: HubStage
  surfaced: boolean
  reason: DropReason | null
  /** The candidate whose article was read, when one was. Only it is the surfaced row of a printed story. */
  read?: Candidate
  score?: number | null
  meta?: Record<string, unknown>
  /** Why the fact gate refused a written story, kept on the row of the page it was written from and no other, so one
   *  refused story counts once (factRefusal.ts). */
  refusal?: FactRefusal
}

type Entry = { group: Candidate[]; lane: string; outcome: HubOutcome }

/** One ledger an edition: every ranked group, each with its outcome. A group's members are the very candidate objects
 *  the stages pass around, so a group the relevance call regrouped is still found by any of its members. */
export class HubLedger {
  private entries: Entry[] = []
  private byMember = new Map<Candidate, Entry>()

  /** Add the ranked groups of one lane, each starting with the outcome it has if nothing later reaches it. */
  rank(groups: Candidate[][], lane: string, initial: (index: number) => HubOutcome) {
    groups.forEach((group, i) => {
      const entry: Entry = { group, lane, outcome: initial(i) }
      this.entries.push(entry)
      for (const m of group) if (!this.byMember.has(m)) this.byMember.set(m, entry)
    })
  }

  /** Set the outcome for every ranked group any of these candidates belongs to. */
  note(members: Candidate[], outcome: HubOutcome) {
    const touched = new Set<Entry>()
    for (const m of members) { const e = this.byMember.get(m); if (e) touched.add(e) }
    for (const e of touched) e.outcome = outcome
  }

  get size() { return this.entries.length }

  /** One observation per ranked candidate. A printed story's read candidate is surfaced; the rest of its coverage
   *  says it was a duplicate of it, so no row ever claims a human saw a page they did not. The relevance call can
   *  merge several ranked groups into one story, so only the group holding the read candidate has a surfaced row;
   *  every other group of that story is a duplicate. `withdraw` turns every would-be surfaced outcome into that drop
   *  reason, for an edition that was never printed. */
  observations(day: string, withdraw?: DropReason): ObservationInput[] {
    const out: ObservationInput[] = []
    for (const { group, lane, outcome: decided } of this.entries) {
      const outcome: HubOutcome = withdraw && decided.surfaced ? { ...decided, stage: 'edition', surfaced: false, reason: withdraw } : decided
      const shown = outcome.surfaced && outcome.read && group.includes(outcome.read) ? outcome.read : null
      for (const c of group) {
        const surfaced = c === shown
        out.push({
          observedOn: day,
          origin: 'hub',
          collector: 'hub/' + outcome.stage,
          title: c.title,
          snippet: c.summary || null,
          url: c.url,
          sourceHost: c.domain,
          publishedAt: c.date || null,
          category: lane,
          score: outcome.score ?? null,
          sourceCount: group.length,
          surfaced,
          dropReason: surfaced ? null : (outcome.surfaced ? 'duplicate' : outcome.reason ?? 'gathered_not_selected'),
          raw: { outlet: c.outlet, group_lead: group[0].url, ...(outcome.meta || {}),
            ...(outcome.refusal && c === outcome.read ? { fact_refusal: outcome.refusal } : {}) },
        })
      }
    }
    return out
  }
}

export type HubRecord = { observations_written: number; observations_failed: number }

/** Write the ledger. Never throws: a failure is a count, never a failed edition. Called once the edition is saved, or
 *  with `withdraw` when it will not be printed, so no row says a human saw a story that never went out. */
export async function recordHub(ledger: HubLedger, day: string, opts: { withdraw?: DropReason; write?: typeof recordObservations } = {}): Promise<HubRecord> {
  const write = opts.write ?? recordObservations
  let rows: ObservationInput[] = []
  try {
    rows = ledger.observations(day, opts.withdraw)
    if (!rows.length) return { observations_written: 0, observations_failed: 0 }
    const result = await write(rows)
    if (!result.ok) console.warn('hub observations not recorded:', result.reason)
    return { observations_written: result.written, observations_failed: result.ok ? 0 : Math.max(1, result.attempted - result.written) }
  } catch {
    console.warn('hub observations not recorded: writer threw')
    return { observations_written: 0, observations_failed: Math.max(1, rows.length) }
  }
}
