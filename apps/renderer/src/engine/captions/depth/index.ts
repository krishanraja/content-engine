import type { DepthThemeName } from '../names'
import type { Draw } from '../draw'
import { split } from './split'
import { dek } from './dek'
import { chip } from './chip'

/** The depth caption styles by name: `behind` draws the role his head crosses (FormatMaster, between his take and his
 *  matted subject), `front` every other role (BrandFrame, through captions/themes.tsx). */
export const DEPTH_STYLES: Record<DepthThemeName, { behind: Draw; front: Draw }> = {
  'depth-split': split,
  'depth-dek': dek,
  'depth-chip': chip,
}
export { rolesOf, setRole, DEFAULT_BOXES, FRONT_ROLES, type Role, type RoleName, type Roles } from './draw'
