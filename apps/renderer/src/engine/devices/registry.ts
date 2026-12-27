import { Device as CompareWipe } from './compare_wipe'
import { Device as HubSpokes } from './hub_spokes'
import { Device as DataChart } from './data_chart'
import { Device as BarRace } from './bar_race'
import { Device as PlaceMap } from './place_map'
import { Device as ScenePlate } from './scene_plate'
import { Device as FacilityBlock } from './facility_block'
import { Device as CreditMeter } from './credit_meter'
import { Device as ToyObject } from './toy_object'
import { Device as FlatMechanism } from './flat_mechanism'
import { Device as MorphStage } from './morph_stage'
import { Device as PixelStage } from './pixel_stage'
import { Device as IsoWorld } from './iso_world'
import { Device as InkWash } from './ink_wash'
import { Device as FilmFrame } from './film_frame'
import { Device as PhotoPlate } from './photo_plate'
import { Device as CursorPath } from './cursor_path'
import { Device as CharacterLayer } from '../character'
import { Device as AnswerStream } from './answer_stream'
import { Device as CodeCard } from './code_card'
import { Device as Checklist } from './checklist'
import { Device as LivingScreen } from './living_screen'
import { Device as Takeover } from './takeover'
import { Device as LadderStage } from './ladder_stage'
import { Device as QuotaChart } from './quota_chart'
import { Device as AgentSwarm } from './agent_swarm'
import { Device as WallScreen } from './wall_screen'
import { Device as Arrangement } from './arrangement'
import { Device as SlotMachine } from './slot_machine'
import { Device as UploadFlood } from './upload_flood'
import { Device as Leaderboard } from './leaderboard'
import { Device as OfficeFloor } from './office_floor'
import { Device as LogoOrbit } from './logo_orbit'
import { Device as TypingBubble } from './typing_bubble'
import { Device as CursorBuddy } from './cursor_buddy'
import { Device as LogoCard } from './logo_card'
import { Device as HandPhoneStage } from './hand_phone_stage'
import { Device as SlamWord } from './slam_word'
import { Device as UnitField } from './unit_field'
import { Device as VideoWall } from './video_wall'
import { Device as ThroughLine } from './through_line'
import {cardDevice} from '../v5/Cards'
import type { DeviceRegistry } from './types'
import { TestGrid } from './test_grid'
import { Device as RecordCard } from './record_card'
import { Device as QueryChip } from './query_chip'
import { Device as EvidenceCard } from './evidence_card'
import { Device as KineticStat } from './kinetic_stat'
import { Device as ThreadCard } from './thread_card'
import { Device as PassportPage } from './passport_page'
import { Device as Scribble } from './scribble'
import { Device as MintRing } from './mint_ring'
import { Device as Headline } from './headline'
import { Device as Sticker } from './sticker'
import { Device as Stamp } from './stamp'
import { Device as StatStrip } from './stat_strip'
import { Device as Marquee } from './marquee'
import { Device as QuoteCard } from './quote_card'
import { Device as PullQuote } from './pull_quote'
import { Device as ReceiptPrint } from './receipt_print'

/** Device id (the spec's object.device, config/techniques.json render_adapter) -> component.
 *  Each device card adds exactly one line here. FormatMaster refuses an object whose device is missing. */
export const DEVICES: DeviceRegistry = {
  v5_title: cardDevice,
  v5_why: cardDevice,
  v5_evidence: cardDevice,
  v5_callout: cardDevice,
  v5_challenger: cardDevice,
  v5_recap: cardDevice,
  v5_landing: cardDevice,
  v5_close: cardDevice,
  v5_rail: cardDevice,
  v5_source: cardDevice,
  place_map: PlaceMap,
  scene_plate: ScenePlate,
  facility_block: FacilityBlock,
  credit_meter: CreditMeter,
  toy_object: ToyObject,
  flat_mechanism: FlatMechanism,
  morph_stage: MorphStage,
  pixel_stage: PixelStage,
  iso_world: IsoWorld,
  ink_wash: InkWash,
  film_frame: FilmFrame,
  photo_plate: PhotoPlate,
  cursor_path: CursorPath,
  character_layer: CharacterLayer,
  answer_stream: AnswerStream,
  code_card: CodeCard,
  checklist: Checklist,
  receipt_print: ReceiptPrint,
  slam_word: SlamWord,
  takeover: Takeover,
  video_wall: VideoWall,
  through_line: ThroughLine,
  living_screen: LivingScreen,
  ladder_stage: LadderStage,
  quota_chart: QuotaChart,
  agent_swarm: AgentSwarm,
  wall_screen: WallScreen,
  arrangement: Arrangement,
  slot_machine: SlotMachine,
  upload_flood: UploadFlood,
  leaderboard: Leaderboard,
  bar_race: BarRace,
  office_floor: OfficeFloor,
  typing_bubble: TypingBubble,
  cursor_buddy: CursorBuddy,
  logo_card: LogoCard,
  logo_orbit: LogoOrbit,
  headline: Headline,
  sticker: Sticker,
  stamp: Stamp,
  stat_strip: StatStrip,
  marquee: Marquee,
  quote_card: QuoteCard,
  pull_quote: PullQuote,
  hand_phone_stage: HandPhoneStage,
  data_chart: DataChart,
  compare_wipe: CompareWipe,
  test_grid: TestGrid,
  unit_field: UnitField,
  record_card: RecordCard,
  query_chip: QueryChip,
  evidence_card: EvidenceCard,
  kinetic_stat: KineticStat,
  thread_card: ThreadCard,
  passport_page: PassportPage,
  scribble: Scribble,
  mint_ring: MintRing,
  hub_spokes: HubSpokes,
}
