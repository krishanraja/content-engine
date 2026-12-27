import { z } from 'zod'
const View = z.object({ west: z.number().min(-180).max(180), east: z.number().min(-180).max(180), south: z.number().min(-90).max(90), north: z.number().min(-90).max(90) }).strict().refine(v => v.west < v.east && v.south < v.north, 'invalid view box')
export const ParamsSchema = z.object({
  title: z.string().min(1), start: z.string().min(1), views: z.record(z.string(), View),
  places: z.array(z.object({ id: z.string().min(1), label: z.string().min(1), lon: z.number().min(-180).max(180), lat: z.number().min(-90).max(90), row: z.string().optional() }).strict()).min(1).max(12),
}).strict()
export type View = z.infer<typeof View>
