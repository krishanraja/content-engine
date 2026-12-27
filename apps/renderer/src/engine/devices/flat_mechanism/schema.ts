import { z } from 'zod'
import { EngineImageSchema } from '../../props'
export const ParamsSchema = z.object({
  parts: z.array(z.object({ id: z.string().min(1), image: z.string().optional(), label: z.string().max(24).optional() }).strict()).min(1).max(8),
  links: z.array(z.object({ from: z.string(), to: z.string() }).strict()).default([]),
  flow: z.object({cells:z.record(z.string(),z.object({col:z.number().int().min(0).max(3),row:z.number().int().min(0).max(3)}).strict())}).strict().optional(),
  images: z.record(z.string(), EngineImageSchema).default({}),
}).strict().superRefine((p, ctx) => {
  if(p.flow){const occupied=new Set<string>();for(const part of p.parts){const cell=p.flow.cells[part.id];if(!cell){ctx.addIssue({code:'custom',message:'missing flow cell'});continue}const key=`${cell.col},${cell.row}`;if(occupied.has(key))ctx.addIssue({code:'custom',message:'two parts in one cell'});occupied.add(key)}for(const id of Object.keys(p.flow.cells))if(!p.parts.some(b=>b.id===id))ctx.addIssue({code:'custom',message:'unknown flow cell'})}
  const ids = new Set(p.parts.map(b => b.id))
  if (ids.size !== p.parts.length) ctx.addIssue({code:'custom',message:'duplicate part id'})
  for (const b of p.parts) if (b.image && !p.images[b.image]) ctx.addIssue({code:'custom',message:'missing evidence image'})
  for (const l of p.links) if (!ids.has(l.from) || !ids.has(l.to)) ctx.addIssue({code:'custom',message:'unknown link endpoint'})
})
export const FillSchema = z.object({id:z.string(), level:z.number().min(0).max(1)}).strict()
