import { z } from 'zod'
import { EngineImageSchema } from '../../props'
import { resolveLogo } from '../logo_card/schema'
const Item = z.object({ id: z.string().min(1), label: z.string().trim().min(1).max(24), logo: z.string().optional(), image: EngineImageSchema.optional(), row: z.string().optional() }).strict().superRefine((v, ctx) => {
  if (v.logo && v.image) ctx.addIssue({ code: 'custom', message: 'Choose a logo or picture' })
  if (v.logo) { try { resolveLogo(v.logo) } catch { ctx.addIssue({ code: 'custom', message: `Unknown logo: ${v.logo}` }) } }
})
export const ParamsSchema = z.object({ centre: Item, nodes: z.array(Item).min(2).max(8) }).strict().superRefine((v, ctx) => {
  const ids = [v.centre.id, ...v.nodes.map(n => n.id)]
  if (new Set(ids).size !== ids.length) ctx.addIssue({ code: 'custom', message: 'Repeated id in hub_spokes' })
})
export type Params = z.infer<typeof ParamsSchema>
