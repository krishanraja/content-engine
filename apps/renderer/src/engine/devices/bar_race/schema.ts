import { z } from 'zod'
const labels = (min: number, max: number) => z.array(z.string().min(1).refine(s => !s.includes('|'), 'Labels cannot contain |')).min(min).max(max).refine(a => new Set(a).size === a.length, 'Labels must be unique')
export const ParamsSchema = z.object({
  periods: labels(2, 12), names: labels(2, 10), show: z.number().int().min(1).max(7), title: z.string().min(1),
}).strict().refine(p => p.show <= p.names.length, 'show exceeds names')
