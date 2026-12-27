import { z } from 'zod'
import { EngineImageSchema } from '../../props'

const DateSchema = z.string().regex(/^\d{4}-\d{2}-\d{2}$/, 'date must be YYYY-MM-DD')
  .refine(s => { const d = new Date(`${s}T00:00:00Z`); return Number.isFinite(d.getTime()) && d.toISOString().slice(0, 10) === s }, 'date must be a real calendar date')
const Side = z.object({ image: EngineImageSchema, label: z.string().trim().min(1), source: z.string().trim().min(1, 'source is required'), date: DateSchema }).strict()
export const ParamsSchema = z.object({ before: Side, after: Side, direction: z.enum(['x', 'y']) }).strict()
  .refine(p => Math.abs((p.after.image.pixelWidth / p.after.image.pixelHeight) / (p.before.image.pixelWidth / p.before.image.pixelHeight) - 1) <= 0.01 + 1e-10, 'picture aspect ratios must differ by no more than 1 per cent')
  .refine(p => p.after.date >= p.before.date, 'after date cannot be earlier than before date')
export type Params = z.infer<typeof ParamsSchema>
