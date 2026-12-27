import { z } from 'zod'
import { EngineImageSchema } from '../../props'
import { resolveLogo } from '../logo_card/schema'

const Item = z.object({ id: z.string().min(1), label: z.string().trim().min(1).max(24),
  logo: z.string().optional(), picture: EngineImageSchema.optional(), row: z.string().optional() }).strict()
export const ParamsSchema = z.object({ centre: Item, nodes: z.array(Item).min(2).max(8) }).strict().superRefine((p, ctx) => {
  const ids = new Set<string>()
  for (const item of [p.centre, ...p.nodes]) {
    if (ids.has(item.id)) ctx.addIssue({ code: 'custom', message: `Repeated id: ${item.id}` })
    ids.add(item.id)
    if (item.logo && item.picture) ctx.addIssue({ code: 'custom', message: 'Choose a logo or a picture' })
    if (item.logo) { try { resolveLogo(item.logo) } catch { ctx.addIssue({ code: 'custom', message: `Unknown logo: ${item.logo}` }) } }
  }
})
export type Item = z.infer<typeof Item>
