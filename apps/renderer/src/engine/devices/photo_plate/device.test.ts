import { createElement, isValidElement, type ComponentProps, type ReactElement, type ReactNode } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { Img, OffthreadVideo, Sequence } from 'remotion'
import { describe, expect, it, vi } from 'vitest'
import { EngineEventSchema, EngineObjectSchema } from '../../props'
import type { DeviceProps } from '../types'
import fixture from './fixture.json'
import { Device } from './index'
import { ParamsSchema } from './schema'
import { coverCrop, photoPlateCrop, photoPlateState } from './state'

// Static markup tests device geometry without Remotion's composition runtime.
vi.mock(import('remotion'), async importOriginal => ({
  ...await importOriginal(),
  Img: ({ src, alt, style }: ComponentProps<typeof Img>) => createElement('img', { src, alt, style }),
}))

const object = EngineObjectSchema.parse(fixture.objects[0])
const events = fixture.events.map(event => EngineEventSchema.parse(event))
const image = fixture.objects[0]!.params.image
const video = { src: 'test-clip.mp4', pixelWidth: 1920, pixelHeight: 1080 }
const boxes = {
  '9:16': { left: 0, top: 0, width: 1080, height: 1920 },
  '16:9': { left: 0, top: 0, width: 1920, height: 1080 },
}
const tokens = { ink: 'black', inkDeep: 'navy', inkSoft: 'gray', cream: 'ivory', mint: 'green', channel: 'coral' }
const at = (frame: number) => photoPlateState(object, events, frame)
const props = (frame: number, aspect: DeviceProps['aspect'] = '9:16'): DeviceProps =>
  ({ object, events, tokens, frame, aspect, box: boxes[aspect] })
const still = (frame: number, aspect: DeviceProps['aspect']) => renderToStaticMarkup(createElement(Device, props(frame, aspect)))

function elements(node: ReactNode): ReactElement<Record<string, unknown>>[] {
  if (Array.isArray(node)) return node.flatMap(elements)
  return isValidElement<Record<string, unknown>>(node)
    ? [node, ...elements(node.props.children as ReactNode)] : []
}

describe('photo_plate', () => {
  it('accepts exactly one medium and enforces the picture bounds and provenance', () => {
    expect(ParamsSchema.parse({ image })).toMatchObject({ focus: { x: 0.5, y: 0.5 }, push: 0.05, scrim: 0 })
    expect(ParamsSchema.parse({ video })).toMatchObject({ video: { trimBeforeFrames: 0 } })
    expect(ParamsSchema.parse({ image, generated: true }).source).toBeUndefined()
    for (const invalid of [
      {}, { image, video }, { image: { ...image, pixelWidth: 0 } },
      { video: { ...video, trimBeforeFrames: -1 } }, { image, generated: true, source: 'IIHS' },
      { image, push: 0.13 }, { image, scrim: 0.61 }, { image, focus: { x: -0.1, y: 0.5 } },
      { image, regions: { bad: { x: 0.8, y: 0, w: 0.3, h: 1 } } },
    ]) expect(ParamsSchema.safeParse(invalid).success).toBe(false)
  })

  it.each([image, video])('covers both boxes at the original aspect for $src', media => {
    for (const box of Object.values(boxes)) {
      for (const focus of [{ x: 0.5, y: 0.5 }, { x: 0, y: 1 }, { x: 0.8, y: 0.2 }]) {
        const base = coverCrop(media, box, focus)
        for (const push of [0, 0.05, 0.12]) {
          const crop = coverCrop(media, box, focus, push)
          expect(Math.abs(crop.width / crop.height - media.pixelWidth / media.pixelHeight)).toBeLessThan(1e-6)
          expect(crop.left).toBeLessThanOrEqual(0)
          expect(crop.top).toBeLessThanOrEqual(0)
          expect(crop.left + crop.width).toBeGreaterThanOrEqual(box.width - 1e-6)
          expect(crop.top + crop.height).toBeGreaterThanOrEqual(box.height - 1e-6)
          expect(crop.left + focus.x * crop.width).toBeCloseTo(base.left + focus.x * base.width, 6)
          expect(crop.top + focus.y * crop.height).toBeCloseTo(base.top + focus.y * base.height, 6)
        }
      }
    }
    const centred = coverCrop(media, boxes['9:16'])
    expect(centred.left + centred.width / 2).toBeCloseTo(540, 6)
    expect(centred.top + centred.height / 2).toBeCloseTo(960, 6)
  })

  it('wipes on cue, pushes linearly from enter to exit, and holds the crop on exit', () => {
    expect(at(9).visible).toBe(false)
    expect(at(10)).toMatchObject({ visible: true, reveal: 0, push: 0 })
    expect(at(17).reveal).toBeGreaterThan(0)
    expect(at(23).reveal).toBeLessThan(1)
    expect(at(24).reveal).toBe(1)
    expect(at(50).push).toBeCloseTo(0.025)
    expect(at(90)).toMatchObject({ reveal: 1, push: 0.05 })
    expect(at(100).reveal).toBeGreaterThan(0)
    expect(at(100).reveal).toBeLessThan(1)
    expect(at(100).push).toBe(at(90).push)
    expect(at(101).visible).toBe(false)
    expect(photoPlateState(object, [...events].reverse(), 50)).toEqual(at(50))
  })

  it('cuts in and out at the event frames and starts a frame-zero hook at its base crop', () => {
    const cuts = events.map(event => event.verb === 'enter' ? { ...event, toState: 'visible' }
      : event.verb === 'exit' ? { ...event, toState: 'gone' } : event)
    expect(photoPlateState(object, cuts, 10)).toMatchObject({ visible: true, reveal: 1, push: 0 })
    expect(photoPlateState(object, cuts, 89).visible).toBe(true)
    expect(photoPlateState(object, cuts, 90).visible).toBe(false)
    const opening = { ...events[0]!, atFrame: 0 }
    expect(photoPlateState(object, [opening], 0)).toMatchObject({ visible: true, reveal: 1, push: 0, playbackFrom: 0 })
    expect(photoPlateState(object, [opening], 60).push).toBeCloseTo(0.025)
    expect(photoPlateState(object, [opening], 120).visible).toBe(false)
  })

  it('starts the ring only on mark, clears it on none, and refuses unknown regions', () => {
    expect(at(29).region).toBeUndefined()
    expect(at(30)).toMatchObject({ drawn: 0, region: fixture.objects[0]!.params.regions.contact })
    expect(at(35).drawn).toBeGreaterThan(0)
    expect(at(40).drawn).toBeLessThan(1)
    expect(at(41).drawn).toBe(1)
    expect(at(75)).toMatchObject({ region: undefined, drawn: 0 })
    const invalid = { ...events[1]!, toState: 'constructor', atFrame: 50 }
    expect(() => photoPlateState(object, [...events, invalid], 50)).toThrow('needs a named region')
    expect(() => photoPlateState(object, [...events, { ...invalid, verb: 'move', toState: 'none' }], 50))
      .toThrow('move needs a named region')
  })

  it('keeps the crop inside the still at its original aspect and below the zoom cap on every frame', () => {
    const box = boxes['9:16']
    const cover = coverCrop(image, box)
    const enter = events[0]!
    for (const target of [
      { x: 0, y: 0, w: 0.12, h: 0.15 },
      { x: 0.88, y: 0, w: 0.12, h: 0.15 },
      { x: 0, y: 0.85, w: 0.12, h: 0.15 },
      { x: 0.88, y: 0.85, w: 0.12, h: 0.15 },
      { x: 0.16, y: 0.2, w: 0.36, h: 0.55 },
      { x: 0.62, y: 0.5, w: 0.001, h: 0.001 },
      { x: 0, y: 0, w: 1, h: 1 },
    ]) {
      const plate = { ...object, params: { image, focus: { x: 1, y: 1 }, push: 0.12, regions: { target } } }
      const cues = [enter, { ...enter, id: 'move', verb: 'move' as const, toState: 'target', atFrame: 45 }]
      for (let frame = enter.atFrame; frame < plate.toFrame; frame++) {
        const crop = photoPlateCrop(box, photoPlateState(plate, cues, frame))
        expect(crop.left).toBeLessThanOrEqual(0)
        expect(crop.top).toBeLessThanOrEqual(0)
        expect(crop.left + crop.width).toBeGreaterThanOrEqual(box.width - 1e-6)
        expect(crop.top + crop.height).toBeGreaterThanOrEqual(box.height - 1e-6)
        expect(crop.width / crop.height).toBeCloseTo(image.pixelWidth / image.pixelHeight, 6)
        expect(crop.width / cover.width).toBeLessThanOrEqual(1.6 + 1e-6)
      }
    }
  })

  it('lands on the region in 12 frames, keeps pushing, and clamps a corner aim at the edge', () => {
    const box = boxes['9:16']
    const crop = (frame: number) => photoPlateCrop(box, at(frame))
    const target = fixture.objects[0]!.params.regions.contact
    const settled = crop(58)
    expect(settled.left + (target.x + target.w / 2) * settled.width).toBeCloseTo(box.width / 2, 6)
    expect(settled.top + (target.y + target.h / 2) * settled.height).toBeCloseTo(box.height / 2, 6)
    expect(settled.width * target.w).toBeGreaterThanOrEqual(box.width * 0.55)
    expect(crop(57).width).toBeLessThan(settled.width)
    expect(crop(60).width).toBeGreaterThan(settled.width)
    expect(crop(75)).toMatchObject({ left: 0, top: 0, width: 1.6 * coverCrop(image, box).width })
  })

  it('begins each move at the current crop, including a move that interrupts the prior one', () => {
    const box = boxes['9:16']
    const crop = (frame: number, timeline = events, plate = object) =>
      photoPlateCrop(box, photoPlateState(plate, timeline, frame))
    const firstOnly = events.filter(event => event.id !== 'aim-corner')
    const second = events.find(event => event.id === 'aim-corner')!
    const interrupted = { ...second, atFrame: 51 }
    expect(crop(46)).toEqual(crop(46, firstOnly.filter(event => event.verb !== 'move')))
    expect(crop(63)).toEqual(crop(63, firstOnly))
    expect(crop(51, [...firstOnly, interrupted])).toEqual(crop(51, firstOnly))
    expect(crop(52, [...firstOnly, interrupted])).not.toEqual(crop(52, firstOnly))
    const fixed = { ...object, params: { ...object.params, push: 0 } }
    expect(crop(63, events, fixed)).toEqual(crop(58, firstOnly, fixed))
  })

  it.each(['9:16', '16:9'] as const)('draws deterministic %s stills with a fixed chip and a ring locked to the crop', aspect => {
    const shot = still(41, aspect)
    expect(shot).toBe(still(41, aspect))
    expect(shot).toContain('test-photo.jpg')
    expect(shot).toContain('IIHS · small overlap test')
    expect(shot).toContain('font-size:28px')
    expect(shot).toContain('data-scrim="" style="position:absolute;inset:0;background-color:black;opacity:0.25"')
    expect(shot).toContain('stroke="green"')
    expect(still(17, aspect)).toMatch(/clip-path:inset\([\d.]+% 0 0 0\)/)
    expect(still(75, aspect)).not.toContain('data-mark')
    expect(still(101, aspect)).toBe('')
    const { x, y, w, h } = fixture.objects[0]!.params.regions.contact
    for (const frame of [41, 51, 63, 69, 74]) {
      const nodes = elements(Device(props(frame, aspect)))
      const crop = nodes.find(node => node.type === Img)!.props.style as ReturnType<typeof coverCrop>
      const ring = nodes.find(node => node.type === 'rect')!.props
      expect(ring).toMatchObject({ x: crop.left + x * crop.width, y: crop.top + y * crop.height,
        width: w * crop.width, height: h * crop.height })
    }
    const chip = /data-provenance="" style="([^"]+)"/
    expect(shot.match(chip)?.[1]).toBe(still(74, aspect).match(chip)?.[1])
  })

  it('plays muted video from the entrance with the authored source trim', () => {
    const moving = { ...object, params: { video: { ...video, trimBeforeFrames: 14 }, source: 'Test footage · 2026' } }
    const nodes = elements(Device({ ...props(24), object: moving }))
    expect(nodes.find(node => node.type === Sequence)?.props.from).toBe(10)
    expect(nodes.find(node => node.type === OffthreadVideo)?.props).toMatchObject({
      muted: true, src: video.src, trimBefore: 14,
    })
    expect(nodes.find(node => node.props['data-provenance'] === '')?.props.children).toBe('Test footage · 2026')
    const generated = { ...object, params: { image, generated: true } }
    expect(renderToStaticMarkup(createElement(Device, { ...props(24), object: generated }))).not.toContain('data-provenance')
  })
})

// TEST DATA: frozen legacy markup, every frame in both aspects, with a motion style.
it('preserves the styled legacy fixture on every frame', async () => {
  const { createHash } = await import('node:crypto')
  const { setMotionProfile } = await import('../../clock')
  const { MOTION_PROFILES } = await import('../../kit/motionProfiles')
  setMotionProfile(MOTION_PROFILES['data-story'])
  try {
    const hashes = Object.fromEntries((['9:16', '16:9'] as const).map(aspect => [aspect,
      Array.from({ length: object.toFrame + 1 }, (_, frame) => createHash('sha256').update(still(frame, aspect)).digest('hex'))]))
    expect(hashes).toEqual({"9:16":["e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e054ef59ec9899c98cbf96df5165bc34ae8b7321da73d98dfc7343763781235d","59663c0ba8fb6d89d7c6093e109dcd58c4b61c162a6694d894f38384294175d2","ef40d3c3eeb50862ee75305cbbf5bd7a9fa540f2dc5b20957a1004ebffff62ef","408a0b8ad720354f12f21de1e4556c7852b9cd5228c54dac425e64f1c4b47482","d9ce6af991b644b6fc05a4a7f6fffa3d19bfba667169a26103b2bcdc4706d5e8","aebd35710f6ea987d888608b70555bc205f2ff37ffd0199340d58970ba451011","0761d4a5023e0350ecccbe73ac5ea22692f6581b5e77f33f05b31bdb4d733e1a","97e08685ff76b3692ee888de6f9759f8008301ebbe638d67c2b6106e6e9a006e","956cb5b9069c209bd677caa1255f7ea1a5719c6273f776a0f1ede5a6848303f6","d92eec2d223cef34dd1901c6a7c758d169a71d6237ffc07750bbae6a630f871d","52dae9fd8fe95a631ada0f08f8cf451026994d99c7651ea9e87763e6437cf81d","920b5e283d92f9c3e7113469fa7ca0f08009a9fe957b7611b97af6649d44f0d3","5b7f2097ebc4c0ba796d7a1b07040e68440115f3dfa884a8e2d3dca554df6735","4df71e1f17c9cebea8948442de1ec485614d8244462edbcf6f5ef423cbeb7435","80a317c1bc4d2925712bb80c782e358a410e3decdbbe961a5cb6c86ed925c915","5b55ae0f185aeedaeaf68feeab320bd363a992122331f1852f7bc636fdb3bdb2","3353dbcdfe1d3cbdbbce502386420652a11663242a9c5fc76c1ed4a1371e33c0","61dea513ef4312cd51e934a32cd6397b43a48e3d5c5e5f94aa5a5eafa70ccb37","d686a100eb276ff0fcac64b7d7e6aa6be679a5b5874f1e0276daa94693e82722","1d05744719b6f0a27b47c5d7381b75f35c26cfeea8ede59d79873ce915ccca5d","e8eaf03d6f849d60b96905c97a853b01abbfdaba1e16faeda686c4c9b29c93c5","f33d28df3dae4e1b1bbf787a2393dffb32ca38b130d0206621d650a6d7a7c547","f724215b11ae23859a1bc971a8bbef4cfbbe9fc13035b09bc3e115b04129d84e","b521572362175f505f8e98331ebacc43796be63983ce06b042eccca5a884635e","a74747e5d50172aa73ec801dca8555072e71a1a3625f96f3e188ea56775daf3c","0c6aac0890b1053eda2dc2b87d8041232468fc260409a918f03ccca5ca1ede85","0b389082b4ba726ab491dd3755340fab071d25bf4fe5988b74a7b88f39779d85","16d0821f25407af26ca81ff2b5374bec06fcc2cac6ced21dbee0e014bc2e2ec5","7fa8bcf6c6d721bff6424aef9f74dbb92e9850ec621a4874447af24899552469","bfe06a1c0f0aacab28a9049abeb37956654659cf2979097c8fbb9deb8bcfa87d","0846b4352b74e76ead38b9eaa5a44ab1cd9caea530719d434e837a8eb2ee74cf","733a564a05717592a91f3e035654710b277ceac592c46bf4c7eacb0eafe16456","5bde4865717851749a15049e48d65cacb750803fd28c3ed1417d8cca799c4001","fb17a7b6ec81a1473197fd09335919a402f3752d809070125c2339b0279b8732","140ee2170f682567b7c8f07ad1b4fd05f11dc01d7355975b0c9c089485851349","766963c0e09572556b506d749b703dd7a71ae0cab6055e1c26486eea2525e984","566834de9abc03ec4af5db95be5faef0b4bfda99966b1f4aceb77d70b1188b10","7476d22310c0ae1acf155bd96cc50a57f93bc227570061690ee82f9ffedec403","5bb36d7a90c78fee9edc661d1c46865bcb93de34b557fa3089976c5044c28be2","7ae5b3fb5450b5e6c78f8ca4f52a676c64e0c8890911274b3be3ec9c8a0ac7fd","0fb3106566b52ef19583b6203ec01c3e5da2123311d80a0cdf995011cad71c4c","ef703c7e9d9820fc27284921cfe25bc9f5e5a3fe4da767517d7479d3df78876e","b2ec495550fbd6e974c8f189b419ef8d6750012a10add21d379a5477c9f216c4","a061e2423f1e6ade0be786991b3ec43f117baa19e2010865b8661514df7a70d0","288ca5ffaa46bed13ca33aafab117c45c1df14e13535147558dad75121a4bfe5","c263462ff1cf03c87f6758dc688d3217fb8e000d21d575f8d5fb1eb039d905bf","a69d5e31b87c9facb180972e4a2519c3baa08069d0b51678b869a1141a90f7f6","6575da92be48be7c50ecb2e3116715d540a6ecd14e21ac8565cd89020b72bece","b78836e39c33d09ef82dd497e91fee341fa4955f0651999635a3d7fd8eeb4cce","56a8fb6b9740976769825a6625a4901228da7be8bbabf0cff4094e49afd02439","0d0a5fe670e117e6c62293f412fb8241fe39df74434c53a3102eb6d2489c3323","b5b1603126bc22fa95e4bdaee93aa2d9cb38c928a501d0f35dc82ba3db4ef433","1dd1b705838867c0231214e26e0292b6a716eb6f2fdcbf2bbc534312b9457ae0","3dc9c67e1ada5ef8cbdc8a79e91a22f0c1942d5f5d027f9b66e03a70b0f4343f","624603a6fb7b3e415276eafb834428a00eb2d0247d8153a205d9e5570f94ceaf","9e5fdd2aa40841d8472b2e2c6b04f9d254db7ac5e211de59f838a933a54d1779","9e5fdd2aa40841d8472b2e2c6b04f9d254db7ac5e211de59f838a933a54d1779","9e5fdd2aa40841d8472b2e2c6b04f9d254db7ac5e211de59f838a933a54d1779","9e5fdd2aa40841d8472b2e2c6b04f9d254db7ac5e211de59f838a933a54d1779","9e5fdd2aa40841d8472b2e2c6b04f9d254db7ac5e211de59f838a933a54d1779","9e5fdd2aa40841d8472b2e2c6b04f9d254db7ac5e211de59f838a933a54d1779","9e5fdd2aa40841d8472b2e2c6b04f9d254db7ac5e211de59f838a933a54d1779","9e5fdd2aa40841d8472b2e2c6b04f9d254db7ac5e211de59f838a933a54d1779","9e5fdd2aa40841d8472b2e2c6b04f9d254db7ac5e211de59f838a933a54d1779","9e5fdd2aa40841d8472b2e2c6b04f9d254db7ac5e211de59f838a933a54d1779","e8916bbd22d18f943e71772e9db5484b583fd7dcc919b32f36555b95ce3f6b28","e8916bbd22d18f943e71772e9db5484b583fd7dcc919b32f36555b95ce3f6b28","e8916bbd22d18f943e71772e9db5484b583fd7dcc919b32f36555b95ce3f6b28","e8916bbd22d18f943e71772e9db5484b583fd7dcc919b32f36555b95ce3f6b28","e8916bbd22d18f943e71772e9db5484b583fd7dcc919b32f36555b95ce3f6b28","e8916bbd22d18f943e71772e9db5484b583fd7dcc919b32f36555b95ce3f6b28","e8916bbd22d18f943e71772e9db5484b583fd7dcc919b32f36555b95ce3f6b28","e8916bbd22d18f943e71772e9db5484b583fd7dcc919b32f36555b95ce3f6b28","e8916bbd22d18f943e71772e9db5484b583fd7dcc919b32f36555b95ce3f6b28","e8916bbd22d18f943e71772e9db5484b583fd7dcc919b32f36555b95ce3f6b28","e8916bbd22d18f943e71772e9db5484b583fd7dcc919b32f36555b95ce3f6b28","e8916bbd22d18f943e71772e9db5484b583fd7dcc919b32f36555b95ce3f6b28","e8916bbd22d18f943e71772e9db5484b583fd7dcc919b32f36555b95ce3f6b28","e8916bbd22d18f943e71772e9db5484b583fd7dcc919b32f36555b95ce3f6b28","e8916bbd22d18f943e71772e9db5484b583fd7dcc919b32f36555b95ce3f6b28","e8916bbd22d18f943e71772e9db5484b583fd7dcc919b32f36555b95ce3f6b28","113843b3c1099d1285c0c729869916e1c0349ac16e0a362c148d81547a0061af","ad01cea329af9a7689f9a8329966a472d9d77b017a63cd10894d9b7749382eea","e2ac16719783571ee7b682c975face1ea1707192cb2b41d5102cbbe6ded6e2f4","cdb0911540374f61492c5550a2fa8bdebbfc10a208c98cd60b575b65620968f4","152f6d5aa1672a823e274a6f9519fb1583471eb1d2d58813f960c454dc197922","fbdef31230f9e1b3daa4401813a00e91c158b421a4e2b7ba0d38ee5aeb00889a","d894c7f2cb3efd1b8e2ad6cdfc239535331f8956769223d64982f5fa7c46fd02","c09522476b3c7eb0a27ec7eb2bd79183e086682ab02c26a2038fcd1123049c4b","8853bbc040e7897d1e8cd735a1a40bc7df66d0c1a6ef78278e16a303384eb39b","242028e9a7b17b1df39b39ec500587209f13e90fce84c544e92896b888ff9938","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"],"16:9":["e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","5f7dba2c2279ce0a1389a2ef59736432fc0c70d04d04b1d7a3c09256bb469660","6726e4be5ef00f2ca0ca12668bdff25c3ce819cdbb0cdfb64f2fecaf2017ea7b","fc86a286666d15f3acbe9de0d1d29e117d3e880a253c2ba01949e8a30e7e5d43","519151a5eb6118d4cbc584fa876de295c9e48e2c233189781e70ced3125a4431","82bc7fac3e65abe25f6cf0e68cc6931105dea196acda131ca7e95bdcf0e5d4ed","aa6b05d41405627be268f10cae7d83baba24e2e096b85e984b6e2578547bd97b","9f0d5635c21cd1ab2b36a98e3ea090d20df2231bf7aed98a97a00471b5e06954","5fcb2f712fe2f4ba05c7881a29a4593c0fea43204d65dd8a042d8eaa1f363d69","caae349577765fe3e28ff00e0a1c8fb105946b95d98da7b855d877b6fc297af4","abbbbe7fda24d666bc112742f576b3f04b76cdd04cbe67bac2507f2e3c91a242","79baf9cbf3304d19a0adb4bcafec8ec921aa1e335a0031c7be3e7f1999c5add7","d5f36aa117128cd69699d29f002ce6b21411bd9374b2650a9a1f919e8e5bd546","7606e16b9ee234aec93740d2175ee1fd0eda247bcbbfd9438037ffff1c47367b","5d2e869c068aea0a72c8479fcfbbd6378ef774507234a0ec81ea2e2b96351d6f","ae6fccedfb77ed3cda94d821e83a32f2f87b630880fb558c1c490abb97ae25d4","3a59b0e7f9ca032f62ef2cb2d9b76153d8baa2c757a3b8f9d53baa80182e07cd","ed7e9497ef4dcf4a2a833fb09a3a89f8e86e3e739691dc14f8a7fa6f29d56a5b","daeb636bdf66b23056338e8e1ff2748f5441d0eddba97c47eddbe6a05565ca9d","77aaa6487cdca4ea61a3a65111e0789959a552951c68f0ace063b7021ab6c20b","c4ff3582316cb8e076a1f4d4bc15acaf96ae59361a8d4010c739aa6f069af376","82ed71a0462b77f74896486798519d1b2130fc43d338092bf00f2c119d0e4d2c","69458701767b3e3146e0245dd2ed114202599f4b5f1d2b1c93e3342c6b6b39ff","469bc2383c210ca65688de4836b51532eced0d2aadb2709f3a62e55d68116a28","0fbdcad0754bad8fad622243a9a9fb0e5858729667a3a2076dd6be8caddb2213","8e6748b2b4c3368b9c459e391c237ec5b5da75154ed79aa1306b2e83550282f9","2e43eeb872492793e36708566ef1e40f7d78460ff128f5a5e2eab85352ac79f5","9515c135b7f8dbebcbce2fe2d7d40fa68a3d685d9f3b50ae305eab6728568e3f","135da653f104f4eaba400d0671e3dd9d81fecd971f20d35292ac293fb45a9d92","c16fb8f8460561383e497926e9567839960e8f93589b798ae7bb9a449f1c8af1","72f41f9e45e24bc2be99a07951044668722550526c60d4c018443e4039f07821","e64b004901d3675b3ef0d06793a2ca33fe45e505cbd32fc48ade29e379384ca6","22d21d2da53bda7fa145af39fceef78780128781ffb6529edf6397b682928ccf","852a224b9241e849fb940e5daed3cb172746947bf9963c0ac311e863d03d9ddb","9fc3dc69e0b68230cba93c24dfcbb89f90aa4cd0d9de9e0f90b494528ef34100","d30a4e305966e59084401e26ebe3b3c93f2ff50211eea2f3918193c3e3364f7c","5735edc54e3e96338e2b6905e9bf33214f825bca55e155bf6e9589d21b3e9151","ddeda4c23fe1146e401e96a8ce8b4727185f4780f0a3c56bfd5734768ef6217c","206964bf0d79d59da47ad68bac335ac6cc1acaeba26211c1e635f67dda0f691d","cddaa33ae6909971aaf7c2e88db135458c2378b10b4248254d4163cb975a75ab","1e513ec81eb8c3b835db7629eac46b87b6a192ef073d27fc352548268a46339d","b6101472cf4378455d148231f84de445bd1e0e392bcd2bd92a71b62594cd4593","e4a8281c2ec95eddc2d4ba03ad9182744038659f0ceb252418763d6825ce79b8","38bb207fe6adf58fc9d001caec2f0203b9ad9bfe86a93aeab470b69281c08502","bc13801f90e738b6e7531fb10e1c8c55f67364078b4789e0fb907de73c2ba02b","c831ecf71c0f162c88a986c8d80d9eddd30b683cea8096bd5c28cdec8ad80880","967ea25de300c9ebb2e52345e6ad9ae7a0ea87eac74cd04ecba590ef5e660eca","84dde0e817e7110acd239370cbe74fee09ce26f27a42ff90cf7fb9419ccac796","2ffdf11e19236c5c76b85ed26533e07f362f7444c613c30c47ef31fe6f280ab6","f94a34d94a686f3c3c31155bbc929f165fefc8f69b9926f36e0a80eebd152448","5e6a61681dc0bf8d0405e95a4bd0ceb509bf62a445a78185bb295adb680e9913","091423517091238f724944c97057b8b023e8d5964aeb354675363b115d9511b7","cfb7139bfa534177d0ecea2546ca0dfb119fa6a85b204a712c0ddf212bf95c17","fff5eb0d9edbd6b5d5de492f295c312d0a0cfb882f604034635eae17992fa3d4","2e77c3a2adbaf09085457d76c210ebeba77b5513caa1442b2edc1d85e2a5bf9c","b40076d8a9dcd7806f4a6a86e6b1158ee8ad1aec72e18b317ac79e6b65b01b62","5747024c80e597406ded6ad8f3a5f50d24c12bd3f326d27e15e39ec024391b88","10b2831bb744665f2920ce6058b9683ac463f40542e8a1f35ca7eb87be518a78","a73e47a3be1ff6e7ccb3192e70446b98e41569e1ca64e5c91df769a12bd1a11d","da1dc70db907e8facbe42c30b61440397c78b81d329e4f7ca38fbb556e7b9f38","9820a6c1b3c516a2fb0d6eb719b6e56880c54105d6024191001a0b5c99cebe09","69c5bdebcf6eea8e0248a2e1fc809dbcae80a95e66b81acc0b3d45e251b4df3b","d116c047036dc9c082af8a126fc5b81a93680fa52820427eab73b9d3147414d8","b8694b464b4e34602bf8536ac34318ce3fddd2dae77a9698014c559877409437","247d309bd561132d152f999974036ff884b7eea88684a1120a9c8a74b70bb958","1cd8808745ed66001f7fa3c640145a3b1c532bdaef54ca9380d77e5af5ea178b","6693a56a54bd918e3e7924a41a3232af8f605d8ffc3c97b8b3bb7ce65e4a7716","78780ea4d814805863da167e9f2265899dd09903c07ac6a4f4b69db1d86f0514","b98ea7642113846d16893c6a2a4c37c71286ad4c994e01ec340754198ed064f2","44b85925da81327b52faadb966894191952cbb77b0eabed506e378d9da88183d","33eeb8aa9b856d062e49b62703a16fc2df949d1e94b43fce0e15162468ad7d7c","b0d1c2ad8f6b427dd02a9550de8f64e3e000f19702436b3ada0a7b2976166602","92d771dc3005046aa64d8c7cb802573fcd2f1556cd6970f22aab7e95e05da924","e16eebd470e0adf9cf8cf2379939cefd379cd45adeddce5ed6e87bbe536d498b","df82c8ee28f7bc1b3af9703e72d42445dff0f449925aa305a8a5ad2271cc851e","ab9e9d14c951acb91370db5a3ceec6ba35924bf8f290af9134c6146c896938fb","8015e9b44b6034894584b4cd48cbbeea9c4b38e48f108761737ff1d9d290040d","7afc8a6e6549886ea1dc0303870bb3e827c764ac5e192f7c1e0cbcedfcf2ae3b","b3cd2704948fc275079d4098d1f33ec94a76e87a0033f0fb78644b54abb86427","dcb6971e5fc7c38f1b13bff3b590c1d2da902023eb268518d51f044e5dc6fe2e","1ac73d6ee2868960376820e05ad67a5684745c075e954029d4d47f335744405f","16a9ddda21b19aeb48255cf0bd88f28ff47ec46b8783e65cf3741ea94615d1f0","91c85cc16c4f3b736cc814e97c43cd9c1497a2b9f77ad2b4c68c961778808a48","b2c2835773ace58eb755d1c31dcf4d774a625ffb1bfeb32ef1b7681be0a4f0d8","6f4bec9160fa02b0118561d82935ddb661a8567e3cf08c18aeeb79f7e65c24ab","d6a271da5d4d3d4e739acd640995bb49c7a7b439956cec9921fcd25a92861db7","b2b1e88cc7d846a1c3f8c4447f866b9475fc84330fdcec01c7d9b89e80bf409c","7de11fe43b873b042b86edb5d6574364b6e8f1ee6faee7f1e856d6cd76c0f471","9adef321ca7272597c261b9a66e751dfb61b11db3f687696a8d2142e048a852e","14f254d5dcf98c66d6218133c5e08158bbe8194459f6f9caef3467ce1ff67d18","05256542b16db7e885680b4bfdc284a181e7c7cb66c62a6c719c5e340117eef6","0fec257b1966b8a15c800431e0ac13b56fa66e75e0334f3a61af393e9066100b","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"]})
  } finally { setMotionProfile(undefined) }
})

// TEST DATA: round corner regions and cue frames, never used by a piece.
describe('spotlight', () => {
  const regions = { a: { x: 0, y: 0, w: 0.2, h: 0.2 }, b: { x: 0.8, y: 0, w: 0.2, h: 0.2 },
    c: { x: 0, y: 0.8, w: 0.2, h: 0.2 }, d: { x: 0.8, y: 0.8, w: 0.2, h: 0.2 } }
  const plate = { ...object, params: { image, regions, spotlight: { dim: 0.5, feather: 60 }, source: 'TEST DATA source' } }
  const cue = (verb: 'enter' | 'move' | 'mark', atFrame: number, toState: string) =>
    ({ ...events[0]!, id: `${verb}-${atFrame}`, verb, atFrame, toState })
  const cues = [cue('enter', 0, 'visible'), cue('move', 20, 'a'), cue('mark', 32, 'a'),
    cue('move', 40, 'd'), cue('move', 46, 'b'), cue('move', 70, 'wide')]

  it('validates bounds and reserves wide only in spotlight mode', () => {
    for (const spotlight of [{ dim: 0.1, feather: 60 }, { dim: 0.8, feather: 60 }, { dim: 0.5, feather: 10 }, { dim: 0.5, feather: 130 }])
      expect(ParamsSchema.safeParse({ image, spotlight }).success).toBe(false)
    expect(ParamsSchema.safeParse({ ...plate.params, regions: { wide: regions.a } }).success).toBe(false)
    expect(() => photoPlateState(object, [cue('enter', 0, 'visible'), cue('move', 20, 'wide')], 20)).toThrow('named region')
    expect(() => photoPlateState(plate, [cue('enter', 0, 'visible'), cue('move', 20, 'missing')], 20)).toThrow('named region')
  })

  it.each(['9:16', '16:9'] as const)('shares progress, holds corners, restores wide, and seeks in %s', async aspect => {
    const { photoPlateSpotlight } = await import('./state')
    const box = boxes[aspect]
    const pose = (frame: number, timeline = cues) => photoPlateSpotlight(box, photoPlateState(plate, timeline, frame))
    const base = pose(0)
    expect(base.strength).toBe(0)
    for (let frame = 20; frame <= 32; frame++) {
      const t = (frame - 20) / 12
      const eased = t * t * (3 - 2 * t)
      const now = pose(frame), end = pose(32)
      expect(now.strength).toBeCloseTo(eased)
      expect(now.crop.width).toBeCloseTo(base.crop.width + (end.crop.width - base.crop.width) * eased)
      expect(now.light.w).toBeCloseTo(1 + (regions.a.w - 1) * eased)
    }
    expect(pose(46)).toEqual(pose(46, cues.filter(event => event.atFrame !== 46)))
    expect(pose(58).light).toEqual(regions.b)
    expect(pose(82).crop).toEqual(base.crop)
    expect(pose(82).strength).toBe(0)
    for (const name of Object.keys(regions)) {
      const timeline = [cue('enter', 0, 'visible'), cue('move', 20, name)]
      for (let frame = 0; frame < 90; frame++) {
        const { crop } = pose(frame, timeline)
        expect(crop.left).toBeLessThanOrEqual(0)
        expect(crop.top).toBeLessThanOrEqual(0)
        expect(crop.left + crop.width).toBeGreaterThanOrEqual(box.width - 1e-6)
        expect(crop.top + crop.height).toBeGreaterThanOrEqual(box.height - 1e-6)
        expect(crop.width / base.crop.width).toBeLessThanOrEqual(1.6)
        expect(crop.width / crop.height).toBeCloseTo(image.pixelWidth / image.pixelHeight)
      }
    }
    const forward = Array.from({ length: 90 }, (_, frame) => pose(frame))
    for (let frame = 89; frame >= 0; frame--) expect(pose(frame)).toEqual(forward[frame])
    for (const frame of [35, 45, 50, 75]) {
      const nodes = elements(Device({ ...props(frame, aspect), object: plate, events: cues }))
      const crop = pose(frame).crop
      expect(nodes.find(node => node.props['data-mark'] === '')?.props).toMatchObject({
        x: crop.left, y: crop.top, width: regions.a.w * crop.width, height: regions.a.h * crop.height,
      })
    }
    const markup = (frame: number) => renderToStaticMarkup(createElement(Device, { ...props(frame, aspect), object: plate, events: cues }))
    expect(markup(0)).not.toContain('data-spotlight')
    expect(markup(82)).not.toContain('data-spotlight')
    expect(markup(35)).toContain('fill="black" opacity="0.5"')
    const chip = /data-provenance="" style="([^"]+)"/
    expect(markup(35).match(chip)?.[1]).toBe(markup(75).match(chip)?.[1])
  })
})

it('keeps spotlight moves at 12 frames under a motion style', async () => {
  const { setMotionProfile } = await import('../../clock')
  const { MOTION_PROFILES } = await import('../../kit/motionProfiles')
  const { photoPlateSpotlight } = await import('./state')
  const plate = { ...object, params: { image, spotlight: { dim: 0.7, feather: 120 }, regions: { target: { x: 0.4, y: 0.4, w: 0.2, h: 0.2 } } } }
  const cues = [{ ...events[0]!, atFrame: 0 }, { ...events[0]!, id: 'TEST DATA move', verb: 'move' as const, atFrame: 20, toState: 'target' }]
  setMotionProfile(MOTION_PROFILES['data-story'])
  try {
    const pose = (frame: number) => photoPlateSpotlight(boxes['16:9'], photoPlateState(plate, cues, frame))
    expect(pose(31).strength).toBeLessThan(1)
    expect(pose(32).strength).toBe(1)
    expect(pose(32)).toEqual(pose(40))
  } finally { setMotionProfile(undefined) }
})

it('fills all four picture boxes without distorting type or media', () => {
  // TEST DATA: this screenshot is the ground (Picture rule 1 exemption). No title, figures or joining lines.
  for (const [width, height] of [[1080, 1920], [1920, 1080], [800, 552], [768, 432]] as const) {
    for (const source of ['TEST', 'TEST DATA source thirty letters']) {
      for (const regions of [{}, { one: { x: 0, y: 0, w: 1, h: 1 }, two: { x: 0.2, y: 0.2, w: 0.2, h: 0.2 } }]) {
        const plate = { ...object, params: { image, spotlight: { dim: 0.2, feather: 20 }, source, regions } }
        const box = { left: 0, top: 0, width, height }
        const state = photoPlateState(plate, events.filter(event => event.verb === 'enter'), 24)
        const crop = photoPlateCrop(box, state)
        expect(crop.height).toBeGreaterThanOrEqual(height)
        expect(crop.width).toBeGreaterThanOrEqual(width)
        expect(crop.width / crop.height).toBeCloseTo(image.pixelWidth / image.pixelHeight)
        const shot = renderToStaticMarkup(createElement(Device, { ...props(24, width < height ? '9:16' : '16:9'), box, object: plate,
          events: events.filter(event => event.verb === 'enter') }))
        expect(shot).not.toMatch(/textLength|lengthAdjust|scale\(/)
        expect(shot).toContain(source)
        expect(shot).toContain('font-size:28px')
        expect(shot).toContain('white-space:nowrap')
      }
    }
  }
})
