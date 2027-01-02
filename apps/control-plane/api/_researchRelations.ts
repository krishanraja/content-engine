// Whether a quote says that one company owns, supplies, sues or pays another, and which of the two does it. Pure.
// api/_researchRecord.ts asks it of every relationship a model gives.
//
// Only the forms below count, because in each of them it is known which side is which: "A owns B", "B was bought by A",
// "B, a subsidiary of A", "B's owner, A", "B faces a lawsuit from A". Any other wording is left out, and so is a quote
// that denies, doubts or plans it, or says that it is over. A relationship the wrong way round stays in the evidence for
// good, and one that is missing costs little.

import type { RELATION_KINDS } from './_researchRecord.js'
import { isDoubted, isPlain, namesIn, small, type Ground } from './_researchWords.js'

type Kind = typeof RELATION_KINDS[number]

const A = '\u2460', B = '\u2461'
/** Where a clause begins: a side named after "of" or "and" is not what the sentence is about. */
const START = '(?:^|[.;:,(] |\\b(?:that|but|while|because|said|says|, and) |^(?:In|On|By|During) )'
const ASIDE = '(?:, [^,]{1,160},)?'
const ALSO = '(?:(?:has|have|had|now|also|since|already|then|later|currently|still|directly|recently|fully|wholly|jointly) )*'
const IS = '(?:is|are|became|remains)'
const WAS = '(?:is|are|was|were|has been|have been|had been)'
const TO = '(?:of|to|in|for)'
/** After a name, what shows that the name is whole: "bought Copperfield shares" is not "bought Copperfield". */
const END = "(?=$|[.,;:!?)]| - | (?:and|but|while|because|which|who|where|as|after|before|when|since|in|on|at|for|with|by|from|to|over|last|this|during|under)\\b)"
/** Up to eight words that hold no name and begin no clause. */
const THINGS = '(?:(?!(?:and|or|but|while|that|which|who|where|as|by|from|to|than|with)\\b)(?:[\\p{Ll}-]+|\\p{Sc}?\\d[\\d.,]*%?\\p{Ll}*) ){0,8}'
/** Words before a noun such as "owner", but none that makes it a past, a coming or a shared one. */
const KIND = '(?:(?!(?:and|or|of|to|in|for|by|the|previous|prior|past|old|earlier|original|future|next|minority|joint|part|would-be|potential|possible|prospective|one-?time|(?:ex|co|part|non)-[\\p{Ll}-]+)\\b)[\\p{Ll}-]+ ){0,3}'

const does = (verbs: string, x = A, y = B) => `${START}${x}${ASIDE} ${ALSO}(?:${verbs}) ${y}${END}`
const doneBy = (verbs: string, x = A, y = B, is = WAS) => `${START}${y}${ASIDE},? (?:${is} )?${ALSO}(?:${verbs}) by ${x}${END}`
/** x is a (noun) of y. */
const isA = (nouns: string, x = A, y = B) => [
  `${START}${x}(?:,| ${IS}) (?:(?:an?|the|its) )?${KIND}(?:${nouns}) ${TO} ${y}${END}`,
  `${START}${x}(?:,| ${IS}) ${y}'s? ${KIND}(?:${nouns})${END}`,
  `(?<!\\b(?:of|to|with|from|by) )${y}'s? ${KIND}(?:${nouns})(?:,| ${IS})? ${x}(?!')`,
]
const either = (of: (x: string, y: string) => string[]) => [...of(A, B), ...of(B, A)]

/** For each kind, the ways of saying that the first side stands in it to the second. */
const SAYS: Record<Kind, string[]> = {
  owns: [
    does('owns|own|acquired|acquires|bought|buys|purchased|took over|(?:owns|holds) (?:about )?(?:5[1-9]|[6-9]\\d|100)(?:\\.\\d+)?% of'), doneBy('acquired|bought|purchased|taken over'), doneBy('owned', A, B, IS),
    `${START}${A}${ASIDE} ${THINGS}by (?:acquiring|buying|purchasing|taking over) ${B}${END}`, ...isA('owners?|parent|parent company|holding company'), ...isA('subsidiary|unit|division|arm', B, A),
    `${START}${B}(?:,| ${IS}) (?:an?|the) ${KIND}(?:subsidiary|unit|division|arm) of ${A}${END}`,
  ],
  invests_in: [does(`(?:invested|invests) ${THINGS}in|backs|backed|(?:took|bought|has|holds|owns) ${THINGS}(?:stake|shares) in`), doneBy('backed'), `${START}${B}${ASIDE} ${ALSO}raised ${THINGS}from ${A}${END}`, ...isA('investors?|shareholders?|backer')],
  supplies: [does(`supplies|supplied|supply|(?:sells|sold|sell|provides|provided|delivers|delivered|supplies|supplied|ships|shipped) ${THINGS}to`), doneBy('supplied'), `${START}${B}${ASIDE} ${ALSO}(?:buys|bought|orders|ordered|gets) ${THINGS}from ${A}${END}`, ...isA('suppliers?|provider|vendor')],
  buys_from: [
    does(`(?:buys|bought|buy|purchases|purchased|orders|ordered|gets|rents|rented|leases|leased) ${THINGS}from`), `${START}${A}${ASIDE} ${ALSO}(?:paid|pays) ${B} (?=(?:about )?\\p{Sc}?\\d)(?!.*\\b(?:fines?|damages|penalt\\w+|settle\\w*|dividends?)\\b)`,
    `${START}${B}${ASIDE} ${ALSO}(?:won|received|got|landed) ${THINGS}(?:orders?|contracts?) from ${A}${END}`, ...isA('customers?|clients?|buyer|tenant'),
  ],
  competes_with: either((x, y) => [does('competes with|compete with|competes against|competed with', x, y), `${START}${x} and ${y} (?:compete|are (?:rivals|competitors))${END}`, ...isA('rival|competitor', x, y)]),
  regulates: [does('regulates|regulated|supervises|oversees|fined|has fined'), doneBy('regulated|supervised|overseen|fined'), ...isA('regulator|supervisor')],
  sues: [does(`sued|sues|is suing|filed ${THINGS}(?:lawsuit|suit|complaint) against`), doneBy('sued'), `${START}${B}${ASIDE} ${ALSO}(?:faces|faced|is facing) ${THINGS}(?:lawsuit|suit|complaint) (?:from|by|brought by|filed by) ${A}${END}`],
  partners_with: either((x, y) => [does(`(?:partners|partnered|works|worked|teamed up|joined forces|signed ${THINGS}(?:partnership|agreement|deal)|formed ${THINGS}(?:alliance|joint venture)) with`, x, y), `${START}${x} and ${y} ${ALSO}(?:work together|partnered|teamed up|joined forces|are partners|signed ${THINGS}(?:partnership|agreement|deal)|formed ${THINGS}(?:alliance|joint venture))${END}`, ...isA('partner', x, y)]),
  finances: [does(`finances|financed|funds|funded|lent ${THINGS}to`), `${START}${A}${ASIDE} ${ALSO}(?:lent|lends) ${B} (?=(?:about )?\\p{Sc}?\\d)`, doneBy('financed|funded'), `${START}${B}${ASIDE} ${ALSO}(?:borrowed|borrows|raised) ${THINGS}from ${A}${END}`, ...isA('lenders?|creditors?|backer')],
  hires_from: [`${START}${A}${ASIDE} ${ALSO}(?:hired|poached|recruited) [^.;${A}${B}]{1,80} from ${B}${END}`, `^[^.,;${A}${B}]{1,80} left ${B} to join ${A}${END}`, `^[^.,;${A}${B}]{1,80} joined ${A} from ${B}${END}`],
  licenses_to: [does(`(?:licen[sc]es|licen[sc]ed) ${THINGS}to`), `${START}${B}${ASIDE} ${ALSO}(?:licen[sc]es|licen[sc]ed) ${THINGS}from ${A}${END}`],
}
const FORMS = new Map(Object.entries(SAYS).map(([kind, forms]) => [kind, forms.map(f => new RegExp(f, 'u'))]))

/** A sentence without its dates, each of these names replaced by its sign wherever it stands whole. */
const marked = (on: Ground, names: [string, string][]): string =>
  namesIn(on, names.map(n => n[0])).filter(n => n.is).reduceRight((t, n) => t.slice(0, n.from) + names.find(([name]) => name === n.is)![1] + t.slice(n.to), on.undated()).replace(/\s+/g, ' ').replace(/(\d),(?=\d)/g, '$1')

/** Whether a quote says that `from` stands in this relationship to `to`, and not the other way round. */
export function relates(on: Ground, from: string, to: string, kind: Kind): boolean {
  if (from.toLowerCase() === to.toLowerCase() || !isPlain(on.seen)) return false
  const text = marked(on, [[from, A], [to, B]])
  return FORMS.get(kind)!.some(f => f.test(text))
}

/** Whether a sentence gives a name this part: "Jane Doe, the chief executive, said", "chief executive Jane Doe", "Lampworks,
 *  which rents its machines", "Lampworks rents its machines". */
export function hasRole(on: Ground, name: string, role: string): boolean {
  const said = role.replace(/^(?:an?|the) /i, '').replace(/[.]$/, '')
  if (!small(on.seen).includes(small(said)) || isDoubted(on.seen)) return false
  const part = said.replace(/[\\^$.*+?()[\]{}|]/g, '\\$&'), article = '(?:(?:an?|the|its) )?', whole = '(?=$|[.,;)]| (?:and|but|while|because|which|who|where)\\b)'
  const text = marked(on, [[name, A]]), says = (form: string) => new RegExp(form, 'iu').test(text)
  return says(`(?<!\\b(?:of|at|for|by|with|and|or) )${A}, (?:(?:which|who) |${article})${part}${whole}`) || says(`(?:^|[.;,("] |\\b(?:an?|the|its|their|said|says) |'s? )${part}(?:,| is)? ${A}(?!')`)
    || (isPlain(on.seen) && !/\b(?:says?|said|according to|call(?:s|ed))\b/i.test(on.seen) && says(`${START}${A} (?:(?:is|are|remains) ${article})?${part}${whole}`))
}
