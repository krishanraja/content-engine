import { z } from 'zod'
export const ParamsSchema = z.object({
  kind: z.enum(['columns', 'bars', 'line']),
  title: z.string().trim().min(1).max(70),
  order: z.array(z.string().min(1).max(30)).min(2).max(8).refine(a => new Set(a).size === a.length, 'Duplicate row'),
  callout: z.object({ row: z.string().min(1), text: z.string().trim().min(1).max(100)
    .refine(s => s.split(/\s+/).length <= 6, 'Callout exceeds 6 words') }).strict(),
}).strict()
