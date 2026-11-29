import type { JSX } from 'react'
import { AbsoluteFill } from 'remotion'
import type { EngineRenderProps, EngineTokens } from '../props'

/** The classy finish (props.finish; 29 Nov 2026): three quiet touches, each on its own flag.
 *
 *  - `lift`: his take a touch brighter and less saturated, a CSS filter on his take only (on a cut-out staging the take
 *    is only him; elsewhere the matted subject carries it, so his wall is left as it is).
 *  - `vignette`: a soft radial darkening at the frame's edges, above the picture and below the devices and captions.
 *  - `glow`: a subtle cream glow on the depth captions' hero and behind type (captions/depth/draw.tsx reads the flag).
 *
 *  No blur and no rim light: the old subject lift (6 px blur and a mint rim, treatments/SubjectLift.tsx, unmounted) is
 *  the "green fire" look Krish rejected (config/rejection-floor.json). Grain is BrandFrame's own. */

export type Finish = NonNullable<EngineRenderProps['finish']>

export const LIFT_FILTER = 'brightness(1.06) saturate(0.92)'
/** The darkest the vignette gets, at the corners. */
export const VIGNETTE_MAX = 0.35

export function liftFilter(finish: Finish | undefined): string | undefined {
  return finish?.lift ? LIFT_FILTER : undefined
}

export function Vignette({ tokens }: { tokens: EngineTokens }): JSX.Element {
  return <AbsoluteFill data-finish-vignette style={{ pointerEvents: 'none',
    background: `radial-gradient(ellipse 75% 70% at 50% 46%, transparent 55%, color-mix(in srgb, ${tokens.inkDeep} ${Math.round(VIGNETTE_MAX * 100)}%, transparent) 100%)` }} />
}
