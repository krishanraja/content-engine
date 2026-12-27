import type { Box } from '../types'

/** Where a map's labels stand. All of them are placed together, once for each resting view. */
export type Dot = { id: string; x: number; y: number; radius: number }
export type Words = { name: string; figure: string }
export type Style = { nameSize: number; figureSize: number; inline: boolean }
export type Spot = Box & { angle: number; far: boolean; from: Point; to: Point }
type Point = { x: number; y: number }
export type Measure = (words: Words, style: Style) => { width: number; height: number }

export const GAP = 8
const STEP = 12, REACH = 160, TRIES = 6000
const ANGLES = [0, 180, 90, 270, 45, 135, 315, 225, 22.5, 157.5, 337.5, 202.5, 67.5, 112.5, 292.5, 247.5]

export const apart = (a: Box, b: Box, gap = GAP) => a.left >= b.left + b.width + gap || b.left >= a.left + a.width + gap || a.top >= b.top + b.height + gap || b.top >= a.top + a.height + gap
const inside = (p: Point, b: Box, gap: number) => p.x > b.left - gap && p.x < b.left + b.width + gap && p.y > b.top - gap && p.y < b.top + b.height + gap
const along = (a: Point, b: Point) => Array.from({ length: 13 }, (_, i) => ({ x: a.x + (b.x - a.x) * i / 12, y: a.y + (b.y - a.y) * i / 12 }))
const crosses = (a: Point, b: Point, c: Point, d: Point) => {
  const side = (p: Point, q: Point, r: Point) => Math.sign((q.x - p.x) * (r.y - p.y) - (q.y - p.y) * (r.x - p.x))
  return side(a, b, c) !== side(a, b, d) && side(c, d, a) !== side(c, d, b)
}

/** The thin line from a dot's edge to the nearest point of its label. */
export function leader(dot: Dot, box: Box) {
  const x = Math.max(box.left, Math.min(box.left + box.width, dot.x)), y = Math.max(box.top, Math.min(box.top + box.height, dot.y))
  const d = Math.max(1, Math.hypot(x - dot.x, y - dot.y)), end = Math.max(dot.radius, d - 6)
  return { from: { x: dot.x + (x - dot.x) * dot.radius / d, y: dot.y + (y - dot.y) * dot.radius / d }, to: { x: dot.x + (x - dot.x) * end / d, y: dot.y + (y - dot.y) * end / d } }
}

/** Labels for these dots in this area, or null when they do not fit. `sides` is the angle each stood at in the view
 *  before: it is tried first, so a label keeps to its side of its dot when the camera moves. */
export function placeLabels(dots: Dot[], words: Map<string, Words>, area: Box, lines: Point[][], style: Style, measure: Measure, sides = new Map<string, number>()) {
  const spots = (dot: Dot, clear: boolean): (Spot & { extra: number })[] => {
    const side = sides.get(dot.id), angles = side === undefined ? ANGLES : [side, ...ANGLES.filter(a => a !== side)]
    const { width, height } = measure(words.get(dot.id)!, style), found: (Spot & { extra: number })[] = []
    for (let extra = 0; extra <= REACH; extra += STEP) for (const angle of angles) {
      const ux = Math.cos(angle * Math.PI / 180), uy = Math.sin(angle * Math.PI / 180), k = Math.max(Math.abs(ux), Math.abs(uy))
      const gap = dot.radius + STEP + extra
      const box = { left: dot.x + ux * gap + ux / k * width / 2 - width / 2, top: dot.y + uy * gap + uy / k * height / 2 - height / 2, width, height }
      if (box.left < area.left || box.top < area.top || box.left + width > area.left + area.width || box.top + height > area.top + area.height) continue
      if (!dots.every(q => apart(box, { left: q.x - q.radius, top: q.y - q.radius, width: q.radius * 2, height: q.radius * 2 }))) continue
      if (clear && lines.some(line => line.some(p => inside(p, box, GAP)))) continue
      const line = leader(dot, box)
      if (extra && dots.some(q => q.id !== dot.id && along(line.from, line.to).some(p => Math.hypot(p.x - q.x, p.y - q.y) < q.radius + 4))) continue
      found.push({ ...box, ...line, angle, far: extra > 0, extra })
    }
    return found
  }
  const agree = (a: Spot, b: Spot) => apart(a, b) &&
    !(a.far && along(a.from, a.to).some(p => inside(p, b, 2))) && !(b.far && along(b.from, b.to).some(p => inside(p, a, 2))) &&
    !(a.far && b.far && crosses(a.from, a.to, b.from, b.to))
  for (const clear of lines.length ? [true, false] : [true]) for (const [near, far] of [[0, 48], [60, REACH]] as const) {
    const all = dots.map(dot => ({ dot, spots: spots(dot, clear) }))
    // The reach grows a step at a time, so the drawing found is the one whose furthest label is nearest its dot.
    for (let reach = near; reach <= far; reach += STEP) {
      const order = all.map(a => ({ id: a.dot.id, spots: a.spots.filter(s => s.extra <= reach) })).sort((a, b) => a.spots.length - b.spots.length)
      if (order.some(o => !o.spots.length)) continue
      let tries = 0
      const chosen: Spot[] = []
      const search = (i: number): boolean => {
        if (i === order.length) return true
        for (const spot of order[i]!.spots) {
          if (++tries > TRIES) return false
          if (!chosen.every(other => agree(spot, other))) continue
          chosen.push(spot)
          if (search(i + 1)) return true
          chosen.pop()
        }
        return false
      }
      if (search(0)) return new Map(order.map((o, i) => [o.id, chosen[i]!]))
    }
  }
  return null
}
