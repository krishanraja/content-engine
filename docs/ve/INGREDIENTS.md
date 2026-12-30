# ve's ingredients: captions, motion, transitions, camera and energy, each chosen on its own

## In short

- **Effects are not an ingredient anyone picks.** Treatments (grain, glow, a hit on the hook word, Krish's background
  treated behind him) are applied by rule from each beat's role, face and devices, at a strength `style.energy` sets:
  [TREATMENTS.md](TREATMENTS.md). The only switch is `style.treatments: "off"`.
- **A ve cut is built from separate ingredients.** Each is chosen in the spec on its own, with its own reason:
  - the caption style and where it sits;
  - the motion style;
  - the transitions between beats;
  - the camera;
  - the energy.
- **A motion style never picks the captions, the transitions or the camera** (Krish, 13 Nov 2026: "the captions
  should be decoupled from the animation styles").
- **36 caption styles in the renderer.** The board filters out retired options and respects the look of the piece.
  Captions are set in Outfit from 1 Dec 2026 (Ruling, Krish, 2026-12-01: captions in Outfit): `outfit-quiet` and
  `depth-split`, one family a frame, colour by the ground ("Outfit captions" below). That is a v5 cut: a cut in the News Bill, which every new
  piece takes from 28 Dec 2026, offers four captions in Epunda Slab (see “The News Bill look in a cut” below).
  The three depth styles (29 Nov 2026) set type behind his head, on anchor or canvas only.
- **Captions keep clear of the mark, on every layout** (Ruling, Krish, 2026-11-15: "keep captions clear of the mark").
  Wherever the cut draws the brand mark, full-screen STAGE included, the mark stays where it is, at its size, and
  every caption, held title and on-screen word sits outside its clear zone (the mark's box plus its shadow and 24 px).
  The words move or reflow, never the mark: it is never shrunk, moved or hidden to make room. Which formats carry a
  mark comes from `config/brand-palette.json` (`formats.<format>.<series|off>.body.icon`): today the 16:9 long cut's
  tile, and none in the 9:16 short's animated content (MOTION_STANDARD.md rule 3). Every placement here (lower,
  centre, upper) obeys it; the 16:9 `upper` strip and the 16:9 held title start below the zone. `ve qc` is to prove it
  per beat (`mark_clearance`) once Codex card `docs/ve/cards/motion-standard/ve-motion-2-mark-clearance.fields.json`
  (card id `ve-motion-2b-mark-clear-every-layout`) builds it. It is not built yet (16 Nov 2026): no `mark_clearance`
  row exists in `ve qc`, so nothing checks this today.
- **17 drawable motion styles, plus the Creago styles** (a second renderer: below the table). Three of them are taken from Krish's own cuts:

| Motion style | Taken from |
|---|---|
| `character-ai-receipts` | Character.ai, 26 Oct |
| `eating-jobs-ladder` | Eating its own jobs, 2 Nov |
| `ai-music-slam` | AI music, 11 Nov |

- **`python scripts/ve.py pace CUT.mp4`** measures how fast a cut moves and how much of the frame it uses. It does
  this beside his style references and his three cuts, so pace is measured, not judged from stills.
- **A layout ingredient** (`style.layout`, 13 Nov): graphics-only beats can fill the frame the captions leave instead of
  drawing small at the top.
- **Three stagings from his own cuts** (`style.layout.mode` `band`, `stage` or `tray`, 13 Nov): his take and a graphics
  panel share the frame the way they do in his Character.ai, AI music and eating-its-own-jobs cuts. Measured on his
  take, they lift a cut from 26% of the frame to 45 to 82%, and from 2.58 to as much as 3.88 events a second.
- **Nothing chosen means nothing changes.** A spec that sets none of the new fields renders exactly as before
  (`houseGolden.test.ts`).

## How a session uses it, step by step

1. **Pick the motion style** as before: `style.motion` (`ve styles`, his Pick a style press).
2. **Pick the caption style on its own:** `style.captions.theme`, from the table below, and `style.captions.placement`
   (`lower`, the default; `centre`; or `upper`). Choose for the piece, not for the motion style.
   - Over a full-bleed picture, `centre` puts the words in the middle of it.
   - Over graphics that fill the middle, keep `lower`.
3. **Pick the layout:** `style.layout.mode` is `fill` or `stack` on a graphics-only piece (see "The layout"), or a
   staging, `band`, `stage` or `tray`, on a piece that shows his take (see "The stagings"). `tray` needs
   `style.captions.placement: upper`, because it keeps his face clear; compile refuses anything else.
4. **Pick the handover and camera:**
   - `style.transitions.kind` is one of `cut`, `whip`, `push`, `zoom-through`, `flash`, `punch` or `crossfade`
     (a dissolve of 6 to 10 frames, set by the energy; it needs a motion style). On `whip`, `push`, `zoom-through`
     or `punch`, `lead: true` makes the exit lead the entrance (below).
   - `style.camera.move` is one of `none`, `drift`, `phased` or `punch`, and `hits: true` lets device events kick it.
     `focus: true` pushes the graphics onto the line a device reports (below).
   - `style.energy` is `calm`, `medium` or `high`.
   - Each motion style's bank entry names the ingredients it was measured with. For example, `ai-music-slam` was
     measured with `whip`, `phased` and `high`.
5. **`ve lint` and `ve compile`, as before.** Compile turns these choices into props:
   - `captionTheme`
   - `captionPlacement`
   - `ingredients`
   - `layout`
6. **Measure before anyone sees it.** Run `ve pace CUT.mp4`; a row that reads BELOW EVERY REFERENCE is a cut to fix.
   Then watch it at speed beside a reference before it goes to Krish.

```json
"style": {
  "motion": { "module": "ai-music-slam", "reason": "real proof slams onto the stage" },
  "captions": { "theme": "mint-word", "placement": "lower", "reason": "one word at a time, the hero in mint" },
  "transitions": { "kind": "whip", "reason": "scenes hand over on a blur whip, as in the cut" },
  "camera": { "move": "phased", "hits": true, "reason": "the camera never stops pushing" },
  "energy": "high",
  "layout": { "mode": "fill", "reason": "every device fills the frame the captions leave" }
}
```

## The ingredients

| Ingredient | Spec | Props | Drawn by | What it offers |
|---|---|---|---|---|
| Motion style | `style.motion.module` | `motion` | `kit/motionProfiles.ts`, `kit/motion-profiles.json`, devices | 17 drawable: `speech-only`, `measure-line`, `source-fold`, `swiss-kinetic-type`, `data-story`, `dark-keynote`, `living-ui`, `hud-terminal`, `riso-halftone`, `paper-cutout`, `vertical-captions`, `single-line-drawing`, `line-boil`, `full-visual`, `character-ai-receipts`, `eating-jobs-ladder`, `ai-music-slam`. 9 more need a device of their own: `flat-vector-explainer`, `isometric-world`, `toy-3d`, `shape-morph`, `watercolour-ink`, `pixel-retro`, `film-crt`, `ladder`, `living-screen`. The 15 Creago styles (`renderer: "creago"`, ids `creago-c0NN`, `scripts/ve/creago_bank.py`; Krish, 2026-12-03) carry no profile: compile writes `{style, renderer, creago_id}` and their pictures arrive as plates drawn on the Creago home computer, composed with the house frame. They are drawable since 3 Dec 2026, when that computer was registered (`config/ve/tools.json` `creago.host`); with no host there, lint refuses them. |
| Captions | `style.captions.theme`, `.placement` | `captionTheme`, `captionPlacement` | `captions/themes.tsx` and one file each in `captions/styles/`, on `captions/kit.ts` and `captions/draw.tsx` | the 36 styles below |
| Transitions | `style.transitions.kind`, `.lead` | `ingredients.transition`, `.lead` | `kit/ingredients.ts`, `FormatMaster.tsx` | `cut`, `whip`, `push`, `zoom-through`, `flash`, `punch`, `crossfade`. `lead` on the four that travel: the exit leads the entrance |
| Camera | `style.camera.move`, `.hits`, `.focus` | `ingredients.camera`, `.hits`, `.focus` | `kit/ingredients.ts`, `kit/beatMotion.ts` | `none`, `drift` (the living drift), `phased`, `punch`. Device events kick it: a punch-in, a shake above calm, a cream flash at high. `focus` pushes the graphics layer onto the line a device reports. Every move blurs by its speed, at most 18 px |
| Energy | `style.energy` | `ingredients.energy` | `kit/ingredients.ts` | `calm`, `medium`, `high`: the handover lasts 16, 10 or 6 frames, and blur, punch, shake and flash scale with it |
| Sound | `audio`, `ve sfx` | `audio` | `audio.tsx` | unchanged. The bed is one shape (F40), and effects come only from the brand kit |
| Layout | `style.layout.mode` | `layout` | `kit/layout.ts`, `kit/staging.ts`, `fit.ts`, devices | `house` (as before), `fill` (each device on a graphics-only beat gets the safe region the captions leave, and grows up to 3x, centred), `stack` (the beat's devices share that region top to bottom), and the stagings `band`, `stage`, `tray` (below) |
| Palette | `style.palette` | `tokens` (and `brandTokens`) | `scripts/velib/palettes.py`, `config/ve/style-palettes.json`, every device through its tokens | A style may bring its own colours (Ruling, Krish, 2026-11-16: "A style may bring in its own colours and theming as long as it doesn't end up looking like a clown's apron"). Six to start: `riso-pop`, `arcade`, `kraft-paper`, `phosphor`, `keynote-gold`, `blueprint`. Each fills the five colour roles the devices read, so a style's rules (two inks, mint for the answer) read in its colours; his brand marks (mark tile, series pill, landing card, ending) keep the house colours. `ve lint` refuses an unknown palette or one that breaks contrast. None named: the house colours |
| Ground and entrance details | in the motion style (`kit/motion-profiles.json`) | `motion` | `kit/beatMotion.ts`, `kit/reveal.ts` | grounds `lit`, `vignette`, `hatched` beside `none`, `halftone`, `paper`; entrances may add `blurPx` (blur-in), `spinDeg` (a turn while entering) and `tiltDeg` (a resting tilt) |

## The caption rules (Krish, 2026-11-18)

Krish, 18 Nov 2026, of the Tue 17 data-centres short, whose pages are one word each (face-with-proof, `brand.captions: "word"`)
and whose style was art-directed: "I have some issues with the subtitles. They are really jolty, and each word moving from
left to right is really hard to look at and stressful. We can't have each new word appear somewhere else on the screen,
and we need the previous word to stick around for a tiny bit longer. I think you're going to need to get creative here or
use a different caption set because this one feels really stressful." Shown the same 8 seconds in `podcast` and `karaoke`:
"the first one is better" (`podcast`: each word lands in one fixed place and the previous word stays above it, smaller).
They hold for every caption style (`config/failures.json`, F57):

1. **A new word never appears somewhere else.** A page's words keep one anchor: no side-to-side alternation between pages,
   no word landing at a different place from the one before it.
2. **The previous word or phrase stays a little longer**: an overlap or a dimmed hold of a few hundred ms, never a cut the
   moment the next word starts.
3. **Nothing jolts**: no hard position jump, no scale pop or overshoot, no flash or blank between words.

`art-directed` was rebuilt to them (`chrome/ArtDirectedCaption.tsx`; its tests are in `captions.test.ts`): every page is laid out
whole and hangs left aligned from one fixed point, the previous page sits above it dimmed for 0.6 s, words fade up 10 px over
0.1 s, and the echo is for an emphasised word or a phrase and only fades. On his take (`ve proof`, the sack window, 8 s), the old
build moved the word's left edge 23 times by 60 px or more and drew a blank frame at 27 page starts; the new one moves it 0 times
and has none.

**Measured on one-word pages, every style** (`npx tsx scripts/audit-caption-steady.ts`, real Chromium, written to
`config/ve/caption-steady.json`): rule 1 fails for `cinematic` (its layout state rotates every page), `stair-flash` (it swaps sides)
and `anchor-quote` (its hero lands 125 px lower than its running caption), so `ve lint` refuses them as `captions.steady` on a
word-mode cut from 18 Nov. Rule 2 is kept only by `podcast` and `art-directed`; every other style cuts the word before the instant
the next lands. That is a known gap, listed in the same file as `previous_word_kept: false`, not yet a refusal: a new style, or a
change to one, is measured again before it is offered.

## All 36 caption styles

Choose one with `style.captions.theme`. The words below are what the publish board shows (`config/caption-themes.json`).

Faces named in these rows are each style's own design. A v5 cut with `style.layout.one_typeface` sets every caption in Outfit, one family a frame, with emphasis by weight and slant ("Caption face", below).

| Name | On the board | What the viewer sees |
|---|---|---|
| `pop` | Pop | Bold capitals land word by word, and the word being said wears the series colour. |
| `karaoke` | Karaoke | The whole line is set at once, and each word fills to full cream as he says it. |
| `kinetic-01` | Justified stack | One word per row in Anton capitals, every row the same width, so the phrase becomes a block of type. |
| `kinetic-02` | Edge snap | Condensed capitals snap in from alternating sides of the frame into one left-aligned lockup. |
| `hustle` | Marker | Anton capitals, with a series-colour bar drawn under the key word just after he says it. |
| `grape` | Ink card | The line sits on a deep-ink card that opens as the phrase starts, and the word being said is mint. |
| `beast` | Punch | Huge outlined Anton capitals punch in, one or two words on screen at a time. |
| `poppin` | Spring | Mixed-case words spring up from their baseline with one small overshoot. |
| `aarit` | Editorial | The setup in a quiet Fraunces italic, then the hero word alone in Anton capitals at three times the size. |
| `soft-ai` | Bloom | Each word comes into focus from a soft blur, and the key word blooms with a brief mint glow. |
| `gaming-stream` | Terminal | Plex Mono on a deep-ink tag, each word typing itself out as he says it. |
| `simple-one-word` | One word | Only the word being said, in Archivo Black capitals fitted to the width of the caption band. |
| `podcast` | Two-line scroll | The line being said brightens word by word, and the line before it slides up and away. |
| `art-directed` | Art-directed phrases | Each caption is one phrase in Anton capitals, its key word alone on its own row, always in the same corner, with the last phrase staying above it, dimmed, and a faint echo of an emphasised word behind. |
| `cinematic` | Cinematic | Captions as designed editorial moments: support words rise in a cascade and the hero word lands on its own line in tinted glass. |
| `slam` | Slam | Every word slams in as it is said, and the words already said stack above it, smaller. |
| `georgia-build` | Georgia build | Small mixed-case words at chest height, one to three at a time, where the typeface shows the stress: Fraunces for small words, Archivo ExtraBold for content, a size up for numbers and names, and Fraunces italic for the key word. Each chunk builds and then cuts hard to the next. |
| `stair-flash` | Staircase flash | Anton capitals build a stepped lockup word by word on hard cuts, with small connector words at about half size on the same baseline. The key word lands with a short series-colour streak and then cools to cream under a left-to-right wipe. |
| `tuck-stack` | Tuck stack | Tiny lead words tuck tight above big lowercase-as-said Archivo words, so each phrase sets as a mixed-scale lockup. The key word is a size up in the series colour, and the stack lifts away as the page ends. |
| `anchor-quote` | Quote anchor | A small running caption of up to three words changes every few words, while the page's hero holds beneath it in big Fraunces capitals between mint curly quotes, staying still across the next pages until a new anchor lands or 3 s pass. |
| `rack-focus` | Rack focus | Focus travels along the line: the word being said is sharp, the words already said slip out of focus, and the hero arrives on its own row in big Anton capitals from a deep blur. |
| `flip-hinge` | Hinge | Each word swings up into place on a hinge at its baseline, like a card flipped upright, lighting as it faces the camera, and the phrase falls away backward word after word as the page ends. |
| `slice` | Slice | Each Anton capital word arrives cut in two: the top half slides in from the left and the bottom half from the right, and they close on a mint hairline that flashes and fades. |
| `slot-roll` | Slot Roll | Letters roll up one after another into their own little windows like a slot reel, and every digit spins through four other digits before it lands on the true one. |
| `receipt-chip` | Receipt chip | Words type onto a till receipt as he says them, in lower-case mono on deep ink, the paper jolting down on every word and the figure printed on a mint fill. |
| `ink-block` | Ink block | The phrase builds word by word on stepped full-width ink slabs, each slab wiping in from the left with a thick series-colour bar drawing under the newest word. |
| `mint-word` | Mint word | One big word at a time slams into its own box, which wipes open just ahead of it; small words sit small, and the key word lands in a mint box. |
| `house-v5` | House v5 | Fraunces phrases over an ink burn, with the spoken word in mint. |
| `depth-split` | Depth: split line | The first half of the line stands big behind his head, or in the clear space above it, in Outfit Black, and the rest lands in front of him, lower down, over his chest, in Outfit Regular with the key word Black and slanted; the key word and any number never go behind him. Anchor or canvas only, with the matte. |
| `depth-dek` | Depth: word and dek | Big Anton words stand behind his head, and the last word lands in front of him in Fraunces italic. Anchor or canvas only, with the matte. |
| `depth-chip` | Depth: kicker, hero and chip | A small capital kicker, one huge Fraunces italic word his head can pass in front of, and the last word on a chip in the channel colour or mint. Anchor or canvas only, with the matte. |
| `outfit-quiet` | Quiet, in Outfit | Two or three words at a time, lower case and small, under his chin in Outfit; the key word is Black and slanted, and the colour follows the wall behind it (ink on pale, cream on dark or busy), with a soft glow and no box. |
| `news-bill-underline` | The underline | Ink on cream. A short rule in the series colour draws under the one stressed word without moving the type. |
| `news-bill-column` | The column | The words appear in cream on ink at a steady left margin. A thin rule in the series colour advances underneath as each word arrives. |
| `news-bill-turn` | The turn | A phrase breaks across two lines. The first and second lines enter from opposite sides and settle on the same centre. |
| `news-bill-quiet` | Quiet, on a block | Two or three words at a time, lower case, in ink Epunda Slab on one flat block of the series colour; the block reaches out to each word as he says it, and the key word is set heavier. For a cut in the News Bill look only (`style.look`, below). |

**How the 12 builds from 13 November were made.**
- `slam` was built first, on 13 Nov.
- Eight were designed from his style references, studied at speed: `georgia-build`, `stair-flash`, `tuck-stack`,
  `anchor-quote`, `rack-focus`, `flip-hinge`, `slice` and `slot-roll`.
- Three come from his own cuts: `receipt-chip`, `ink-block` and `mint-word`.
- Each of the eleven was built, reviewed by a separate reader from rendered stills, fixed against that review and
  reviewed again. All are now judged active (every word lands as a visible event), distinct from each other, inside
  every channel's safe area, and in the house faces and colours only. Scores were 6.5 to 7.5 out of 10.
- **None has been watched moving on one of his takes yet.** Prove a style on his take before a cut ships with it.

**How many words a page.** Every style draws the pages `compile.py` builds (`_caption_groups`): 2 to 5 words a page, at
most two lines, never a one-word orphan. No style caps a page at three words, and no ruling of his does: `anchor-quote`
and `georgia-build` show their own running chunk of at most three inside a longer page, and `slam` shows the newest word
with the two before it. Ruling (Krish, 2026-11-14): caption pages are 2 to 5 words (his words: "I agree with everything
else until Batch 6"); the rejection floor's entry, endorsed on 8 Sep as "two to four words per caption", now says two to
five.

## The News Bill look in a cut (25 Dec 2026; the default for new pieces from 28 Dec 2026)

Ruling (Krish, 2026-12-25): "The rest you can upgrade", approved from the pictures caption-quiet-dark, caption-quiet-pale
and caption-card-landing; the default since Ruling (Krish, 2026-12-28): "put everything live". A new spec names its look
(`style.look: "news-bill"`, or `"v5"` by name) and `ve lint` asks for it; a signed spec that names none is v5. With it on:

- **Type.** Headlines stay Anton and every other house role is Epunda Slab (`house/geometry.ts setHouseLook`). With it
  off every role is what it was, which `houseGolden.test.ts` proves without a new digest. compile refuses
  `style.layout.one_typeface` with it: that one is Outfit on every role.
- **Caption.** The default for phrase captions is `news-bill-quiet`: Epunda Slab 560, the one key word 850, ink on a
  flat block of the series colour (6.5:1 or better on all four), so it needs no halo and no reading of the wall.
- **Where it sits.** The pictures put the block at y 1250, under the platforms' bottom band. It keeps to the locked
  caption zone instead: y 1090 to 1320, x 220 to 860, one line at 92 px or two.
- **Landing.** `chrome/LandingCard.tsx BillLanding`: a flat band of the series colour across the frame, the open
  question as an Anton bill, what the piece shows under it. Same words, no kicker. The words keep to x 100 to 860, y 272 to 1320,
  clear of every zone in `config/channel-safe-zones.json`, and the band stands clear of his hair or his chin; lines are balanced, so none ends on one stray word. Where
  his head leaves no room for both at full size, the question takes the band over his head and what the piece shows takes a band of its own
  under his chin, each larger than they would be together. Words too long to stay readable are refused.
- **Not changed.** The two locked endings, and every other device beyond its typeface.

The original quiet caption was tested on the 29 Nov take with `ve lab looks --only just-him-news-bill`.

### Choosing a caption and a motion style

Plan in **Control Centre → Content → Video styles** (Styles on a phone). From a video, open **Look → Video styles**.
Play a pairing, then open **Camera guide** and try five seconds of your own take. Check the crop and eye line.
For a regular series video, check both cuts. The other three pairings need a self-recorded short.
**Save pairing** sets the motion and captions together for the selected piece. Each layer still has its own
control. Quiet stays the default. Mute the opening and check what the evidence proves.

The [offline style lab](../../lab/styles/picker/README.md) can also print the recording guide. Changes in that
copy stay local. The board reads its choices from the piece.

| What needs to land | Choice | How to use it |
|---|---|---|
| One consequential word | The underline | Stress the word once. Give it a beat before the next phrase. |
| A direct address | Speech only | Use a steady vertical anchor shot, the take’s audio and a timed News Bill caption at the chin. Keep other graphics and camera moves out. |
| An explanation over busy footage | The column | Give the viewer a steady place to read. The rule moves and the type stays still. |
| A reversal on a simple shot | The turn | Mark the first or last word for a line of its own. A middle emphasis keeps its neighbours. Long phrases wrap to fit. A heavy picture needs a quieter caption. |
| A number with a source | Measure line | Cue `enter` and `count_to` on the same visible `kinetic_stat`. A bar shows the fraction only when the dataset supplies a valid whole. |
| The wording of a document | Source fold | Cue `enter` on a `quote_card`. Keep its required `params.at` coordinates. The fold fits the layout slot. Put the source in `label` and the exact passage in `quote`. Let the narration explain what it changes. |

For example, a spec showing a licence clause can use these fields inside `style`.

```json
{
  "look": "news-bill",
  "captions": {"theme": "news-bill-column", "placement": "lower", "reason": "Keep the spoken explanation still while the clause opens."},
  "motion": {"module": "source-fold", "reason": "Show who issued the licence before the clause appears."}
}
```

Use `just-him-news-bill-column`, `just-him-news-bill-turn` or `just-him-news-bill-underline` in `ve lab looks --only` for a private take comparison.
For motion, use `ve styles` on a window with the matching device. A motion style needs its cues in each full cut.
Check the opening, the change and the hold at phone size. Use `ve lab covers` for schematic previews of the four
captions and three motions. These studies await review. Their board sample links stay empty until the files are approved and filed.

## Outfit captions, one family a frame, colour by the ground (1 Dec 2026)

This is the rule of a v5 cut. A News Bill cut takes Epunda Slab (above; Ruling, Krish, 2026-12-28: "put everything live").

Ruling (Krish, 2026-12-01): captions in Outfit ("Yes ... continue with your work", in answer to "Shall I build that test
clip in Outfit"), from the Skool x Jack Roberts reference he liked on 1 Dec ("I quite like them for a lot of reasons").
Outfit (OFL, `assets/fonts/makeyourmindup/Outfit-Variable.ttf`, weights 100 to 900) is the caption face in the brand
tokens (`config/ve/brand-tokens.json` type_roles.caption), registered as `MYMU Outfit` (`apps/renderer/src/house/fonts.css`,
`config/ve/fonts.json`).

- **One family a frame.** `style.layout.one_typeface: true` sets every house role, devices and grounds included, in Outfit
  for the cut (`props.oneFace`, `house/geometry.ts setHouseOneFace`), and compile refuses a caption theme designed on more
  than one family (`config/caption-themes.json _families`: depth-dek and depth-chip are refused, so they are off the lab's
  slate). Never a second face in the same frame, never Instrument Serif or a script face.
- **Emphasis is weight and slant.** The line is Outfit Regular (Light on a cutaway lock-up); the key word is Outfit Black
  slanted 10 degrees (Outfit has no italic). Never a colour change: mint is an accent only, never the colour a word is
  read in.
- **Colour by the ground.** Compile measures his take's own pixels behind each page's box (`scripts/velib/caption_tone.py`,
  `config/ve/caption-tone.json`) and writes `tone`: ink `#0C1512` where ink beats cream against the ground's median
  luminance, cream `#F4EFE4` otherwise. A soft glow round the letters (cream round ink, ink round cream) carries the pixels
  either side; no box, no bar, no smudge. The dark halo every other style wears over his take is never laid over it.
- **`outfit-quiet`**, the talking-head caption: two or three words a page, a fourth only where the page then ends on its
  emphasis (`compile.CAPTION_MAX_WORDS`, `CAPTION_LONG_PAGE`), lower case as said (an acronym and "I" keep their capitals),
  centred in the caption band under his chin, each word on the frame it is said, pages hard-cutting to the next.

## The cutaway (1 Dec 2026)

Krish, 1 Dec 2026, of the Skool x Jack Roberts reference: graphics never share the frame with his face; the face shot
cuts away to a full frame for one phrase and back. A beat with `shot: cutaway` (`kit/cutaway.tsx`, contracts `VE_SHOTS`,
`config/ve/shot-grammar.json` `cutaway`):

- holds 2 to 3.5 s on its whole phrase, starting and ending on the phrase's own word timings (compile refuses anything
  else, and a cutaway that opens the cut); it eases in over 8 frames and out over 10, dipping through dark (Krish, 1 Dec
  2026: "envelope, dip through dark"), never a dissolve;
- draws a dark, grainy, warm-vignette ink ground (cream light at the middle, ink-deep at the edges, moving grain);
- sets its span's own words as a lock-up in the top third: the plain words Outfit Light, the key words (`cutaway.key_w`)
  Outfit Black slanted and larger, all cream, each on the frame it is said; the captions leave these words to it, and no
  caption page runs across the cutaway;
- shows ONE device in the middle acting the words out, its state changing on the word that names it (its entrance on the
  cut in is already landed, so the plate never opens empty).

The shot grammar lets a staging hand to a cutaway and back (`transitions`); a cutaway is left out of the face runs and
switches (it is the reference's rhythm, face then cutaway then face) and still counts against his face share. The lab's
test clip is `cutaway-forwarding` on the wide take: "number two," on his face, the cutaway on "forwarding AI work" (an
email card, `Fwd: AI work`, typing his own words and sent as "forwarded"), back to his face for "that you haven't read".
A lab look's `cutaway` and `motion` blocks (`scripts/velib/lab.py`) put back exactly one device, on verbs its device draws.

## Class, minimalism and visual impact (1 Dec 2026)

Krish, 1 Dec 2026: "make sure that caption, animation and motion treatments are all liquid, inline with the script,
agreed style template and how the video is shot. I want everything to look good together and not a sheperds pie of
crap (huge caption animations with 3D visuals on top etc)". `ve lint` checks every cut against
`config/ve/harmony.json` (`scripts/velib/harmony.py`), for pieces published from 2 Dec 2026 and every lab piece:

| Rule | What it refuses |
|---|---|
| `harmony.one_loud_thing` | a loud caption style (big type that slams, punches, snaps, flips or rolls) on a cut with heavy pictures: a 3D, photoreal or full-frame device, a heavy motion style, or a plate look of its own. Big type is the picture on a flat cut (his AI music cut), never on a 3D one |
| `harmony.one_heavy_a_beat` | two heavy pictures on one beat: one hero picture at a time |

Every caption style is weighed quiet or loud, and every heavy device and motion style is listed, in that file; a new
caption style is refused until it is weighed (the test checks the list against the contract). The weights are a first
reading of each style's description and are his to change. A walk-and-talk take is matched only to the fallback,
`just-him-clean`, whose caption style is the quiet `outfit-quiet` (edge case `take.walk_match`, `config/ve/edge-cases.json`).

## Plate looks: how a generated picture is made (1 Dec 2026)

A generated plate (a cutaway's hero object, a metaphor scene) takes one look from `config/ve/plate-looks.json`, named
with `style.plates.look`; `ve brief` stamps the look's rules and prompt into every plate brief and card, so no maker is
briefed by hand. A look is a style, never a subject: each beat's picture is made fresh from its own point.

| Look | When | From |
|---|---|---|
| `hand-and-phone` (default) | a phrase about using a phone or an app | the signed design lock, read from `config/ve/design-lock.json` |
| `tactile-metaphor` | a behaviour, feeling or consequence with nothing real to show, acted out by ceramic, paper, glass, jade or marble objects on ink | Krish, 1 Dec 2026: "I like the ones i have screen shotted"; never a mock-up of an email, app, checklist or table |

The same file holds the order a beat's tool is tried in (Krish, 1 Dec 2026: "Not all animations have to be 3D, we
should think about the best way to bring the story to life at all times"): just him, real evidence, his proven 2D
motion styles, then a metaphor plate.

## One sentence, one lock-up; the cutaway on a metaphor plate (1 Dec 2026)

- **depth-split keeps a sentence together** (Krish, 1 Dec 2026: "I dont like it when different parts of a sentence are
  physically so far apart from one another"): its two halves stack `max_line_gap_px` apart (`config/ve/depth-captions.json`),
  both in the clear space above his hair; where they do not both fit there, the whole page goes in front under his chin.
  His head never sits between the halves of one line. Learning `sentence-stays-together`.
- **A cutaway may stand on a generated scene** (`kit/cutaway.tsx`): a full `scene_plate` in the piece's plate look is the
  cutaway's ground, its lock-up on the plate's own dark top third, in place of the ink ground. The lab's two looks
  `cutaway-notmyjob-pass` and `cutaway-notmyjob-whistle` (wide take, "forwarding AI work") are the first, animated from a
  `tactile-metaphor` still by Higgsfield image to video, 4 s, from the chosen still only.
- **A cutaway holds and eases** (Krish, 1 Dec 2026: "only issue is these frames not lasting long enough, and not
  transitioning nicely at all"): 2 to 3.5 s on its whole phrase, its lock-up up to 8 words in three lines (the lead light,
  the key words heavy, the words after them light and smaller), easing in over 8 frames and back to his face over 10, a
  dissolve with a slight push (`config/ve/shot-grammar.json` cutaway). Learning `cutaway-holds-and-eases`.
- **It dips through dark, and a close anchor has no band** (Ruling, Krish, 2026-12-01: "envelope, dip through dark,
  remove the band"): the ease takes his face down to ink and raises the plate out of it, and back the same way, never a
  double exposure. A close anchor draws his take from the top of the frame (it was lowered 430 px, leaving an ink band),
  its captions under his chin. Learning `dip-through-dark-and-no-band`.

## The three styles from his own cuts

Krish, 2026-11-13: "I want an array of animated motion caption styles available in the engine, decoupled from the
visual treatment. Ensure the Character.ai video, the Anthropic eating its own jobs video, the AI music video are used as
the basis for their own artistic styles too."

Each cut was studied at speed and measured by a separate reader. The full study of each, with its motion grammar,
layout, never-list and what the renderer still cannot draw, is in `docs/ve/styles/<style>.card.json`.

| His cut | Motion style | Caption style | Measured on the cut | What it looks like |
|---|---|---|---|---|
| Character.ai, Mon 26 Oct (sha256 39f1039c) | `character-ai-receipts` | `receipt-chip` | 3.85 events a second, 81% of the frame used | Evidence prints onto a lit ink desk above a still face band. Receipts, money maps and logo rows land on the word that names them, with no camera move and an 8-frame dissolve between states |
| Eating its own jobs, Mon 2 Nov (sha256 2cdff09a) | `eating-jobs-ladder` | `ink-block` | 3.91 events a second, 20 cuts a minute | One object, a career ladder, carries the whole piece. Numbers roll onto it, a slow push holds every panel, and every change is a 10-frame crossfade |
| AI music, Wed 11 Nov (sha256 3c360c73) | `ai-music-slam` | `mint-word` | 4.12 events a second, longest gap 0.93 s, 81% of the frame used | Real proof slams 500 px onto an ink stage with 12% overshoot. Mint is what a human made and hatched ink is what the machine made. The camera always pushes, and scenes hand over on a blur whip |

## The layout (13 Nov 2026)

Krish, 2026-11-13: "build the layout ingredient next"; of the 3D test cuts, "the use of the screen space is terrible".

**Why.** A STAGE beat hands every device the whole frame. The devices that fit themselves (`fit.ts`) only ever shrank to
fit and pinned themselves to the top, so a count drew 120 px tall at the top of a 1920 px frame.

**What `fill` does.**
- Each device on a graphics-only beat (STAGE with no plate) gets the free region: the channel-safe column (x 60 to 860,
  y 280 to 1320) minus the band the captions sit in. The free region for each caption placement:

| Captions | Free region |
|---|---|
| `lower` | y 280 to 966 |
| `upper` | y 544 to 1320 |
| house caption | y 280 to 1060 |

- A device that fits itself grows up to 3x and centres in it. These are `headline`, `kinetic_stat`, `evidence_card`,
  `query_chip` and `test_grid`.
- A headline too long for the 800 px safe width at its 150 px minimum keeps its old stage placement instead of failing.

**What `stack` does.** The beat's devices share the free region top to bottom, each filling its share.

**How it stays safe.** Only boxes the layout hands out may grow (`isRegion`), so chrome and every other user of
`fit.ts` draw exactly as before.

**Measured on the house test take** (`fill`, with `slam` captions, a `phased` camera and `zoom-through`):

| Cut | Events a second | Frame used |
|---|---|---|
| Before the layout | 2.56 | 0.28 |
| With `fill` | 2.58 | 0.26 |

Watched at speed beside the AI music cut, the count now sits big and centred, but the frame is still mostly dark
ground.

**The finding.** The layout gives the graphics the space. What fills the frame in his cuts is real pictures: clips,
screens, his take in the band below. Nothing but pictures may sit below y 1320, and this test is text on an empty ground
with no picture at all. The next lever is the picture layer: every beat carries a real picture that fills the frame (his
take, a screen recording, the real artifact, footage), with the graphics laid over it.

## The stagings (13 Nov 2026)

**Why.** The layout gave graphics the space, but the frame stayed mostly empty ground (26% used). In each of his three
style cuts his take and the graphics share the frame in a staging ve could not draw (each study card's `gaps`). Now it
can, on every beat that shows his take (`kit/staging.ts`). SPLIT and WINDOW beats keep their own locks. A graphics-only
beat in a staged piece became a full-frame takeover that fills as under `fill`; under the shot grammar (below, 20 Nov
2026) that default is retired for band and stage cuts: their graphics-only beats stay in the panel with his face on
screen, and only an anchor cut's plate takes the whole frame.

| Staging | From | 9:16 geometry | The graphics region |
|---|---|---|---|
| `band` | Character.ai | ink panel y 0 to 1000 with a 10 px series-colour hairline; his take as a band y 1000 to 1920 | x 60 to 860, y 280 to 960, clear of the captions |
| `stage` | AI music | ink stage y 0 to 1236 with rounded bottom corners on a cream band; his take large and unframed bottom right (x 430, y 765, 650 by 1155, to the frame's right edge and bottom: on his Friday 20 Nov take his face centre lands near x 0.72, about 0.2 of the frame wide, his head on the stage edge), his head crossing the stage edge (20 Nov 2026; it was a small cream-edged window above an empty cream band) | x 60 to 860, y 280 to 741, above his take |
| `anchor` | The Athletic, eating its own jobs' face beats (20 Nov 2026) | his take is the frame; graphics only in the chest band (y 1240 to 1620, 0.65 to 0.84, cut clear of the captions: The Athletic measured 0.60 to 0.80, and his own takes sit his face lower, so the band starts under it; compile still refuses it wherever it meets his face); a graphics-only beat is a full-frame plate | the chest band; 9:16 only |
| `tray` | eating its own jobs | his take full frame; a cream tray with a hard ink drop rises from bottom left (9 frames, a slight overshoot) | the tray, x 60 to 660, y 900 to 1500, over his chest; captions go upper |
| `pillar` | a vertical take on a 16:9 cut (Krish, 19 Nov 2026: "Pillar: whole take on the right") | not staged: a pillar piece's tall cut draws exactly as `fill` | as `fill` |
| `canvas` | Krish's reference, 29 Nov 2026 ("cuts out my background and puts me over a full-screen canvas") | his wall cut away by the matte, his take x 76, y 269, 929 by 1651, anchored bottom centre, over a designed ground (`style.layout.ground`: a type wall or an echo grid); on a close-up take, framed close: x 230, y 818, 620 by 1102, his sides feathered; see "Canvas and depth captions" below | x 60 to 1020, y 290 to 550, above his head (close: y 290 to 770) |

16:9 has its own geometry: band is a side panel with his take as the 608 px face column on the right (0.32 of the
frame, as the good wide Character.ai cut measured; it was 768 px before 20 Nov), stage a wide stage to y 875 (0.81)
with him large bottom right (x 1360, y 380, 560 by 700), anchor is refused, tray a lower-left tray, and pillar draws a vertical take whole as a 608 px full-height panel on the right with
a series-colour hairline and the ink graphics panel on the left (x 96 to 1256). A vertical take on a 16:9 cut must use it
(`config/ve/piece-guards.json` take_orientation); a WINDOW or SPLIT beat keeps its own lock and is still refused there.
The take's frame is never typed: `ve ingest` measures its size and rotation with ffprobe and writes it on the take record
(`media.frame`), and with no `style.layout.mode` named, compile stages a 16:9 cut over a vertical take as `pillar` by
itself. Lint refuses a 16:9 cut only once ingest has run and found no frame; an older spec's typed asset frame still works.

- Each staged beat's devices get the staging's region and may grow into it (`isRegion`); several devices share it top
  to bottom.
- A style's own push zooms on the region's centre and never so far that the region leaves the frame.
- The panel takes the style's ground texture (`lit`, `vignette` or `hatched`).
- The held title (`captionStyle: word`) is not drawn under a staging, because it would sit on the graphics.

**Measured** on the lab's pinned take (the 5 Nov window, re-staged with its beats as P1 so his take shows; never the
rejected face-with-proof frames), each with its own style, caption style and ingredients:

| Staging | Style and captions | Events a second | Frame used |
|---|---|---|---|
| Before stagings (`fill`, 13 Nov) | | 2.58 | 0.26 |
| `band` | `character-ai-receipts`, `receipt-chip` lower, `whip`, `phased`, high | 3.75 | 0.69 |
| `stage` | `ai-music-slam`, `slam` lower, `whip`, `phased`, high | 2.88 | 0.45 |
| `tray` | `eating-jobs-ladder`, `georgia-build` upper, `crossfade`, `phased`, high | 3.88 | 0.82 |
| His references | | 2.9 to 4.6 | median 0.81 |

Watched at speed. What the frames showed was fixed before these numbers:
- the held title collided with the graphics, so it is now off under a staging;
- the tray covered his face, so it was moved to his chest and narrowed;
- `typing_bubble` overhung the region, so it now scales into it;
- `logo_card` drew a small row, so it now tiles to fill a region;
- the AI music push cropped a card, so it is now bounded to the region.

These checks used stand-in brand marks because the brand kit's marks are not reachable from a cloud session; the
stagings were judged on geometry and pace, not on the brand chrome. `stage` sits at the bottom of his range because
these beats carry one device each; its cut leans on real clips (`video_wall`, below).

## Shot grammar (20 Nov 2026)

Krish, 2026-11-20, of the week's rejected cuts: "how we integrate title cards and real-world images and motion
animation is the issue". The study measured his good cuts (Character.ai tall and wide, eating its own jobs tall, AI music
tall) and The Athletic's "8 facts about Man United's finances" against the rejected Tue 17 short, Wed 18 long and the
9 s long, every 0.5 s with a face detector and a hand shot log. His rulings that day: **one staging per cut**, picked at
the lock with the recipe; **the shot grammar is approved**; and, correcting that morning's "generated imagery never"
the same day, **generated imagery, photoreal included, is allowed when art-directed and clearly a metaphor; generated
stand-ins for real documents, signs, places or people are refused** (his words: "we actually do use AI to generate a lot of
striking imagery that comes in and out of our pieces ... The AI music video is a really good example"). Every number below
lives once, in `config/ve/shot-grammar.json`; `ve lint` checks them as `grammar.*` (`scripts/velib/grammar.py`) for a
piece frozen at `ve expect` from 23 Nov 2026, and `ve shots` (`scripts/velib/shots.py`) writes the plan.

**What the good cuts share, and the rejected ones broke.**

| Measure | Good cuts | Rejected |
|---|---|---|
| Body layouts | 1 (Jobs: 2, face and full graphic) | Tue 17 four or more, Wed 18 three |
| His face on screen | 91% to 97.5% (Jobs 48%) | Tue 17 56%, Wed 18 63% |
| Face switches | 0 to 1 (Jobs 4, 3.5 a minute) | Tue 17 14 (9.9 a minute), Wed 18 18 |
| Shortest run without his face | 4 s (Jobs) | Tue 17 1 s, four times |
| Real image size | fills its panel; about 0.55 of the wide frame | Wed 18 0.13 to 0.27 on blur |
| Generated imagery | metaphor only, inside the staging (AI music: generated animations beside real footage) | Wed 18 11 full-frame stills in his place, 100 s (33%); Tue 17 a generated plaque and town sign |
| Empty panel | none | Wed 18 60 s or more of blur; 9 s cut 4.5 of 9 s |
| Full-frame title | AI music 2 s, in the panel first | Wed 18 6 s, detached from his line |

**The four stagings and the canvas** (one for a cut's whole body; `style.layout.mode`, or `style.layout.cuts.<cut>` for a cut of its own):

| Staging | 9:16 | 16:9 |
|---|---|---|
| Band (Character.ai) | panel y 0 to 0.52; face band 0.52 to 1.0, face 0.45 to 0.55 of the width, centred | the 608 px face column on the right (0.32), panel the rest; `pillar` is the same for a vertical take |
| Stage (AI music) | the ink panel is the whole frame but his corner (no cream band); him large bottom right, face centre x 0.78, about 0.21 wide, cut out of his wall by the matte (else a rounded window); the region above and beside him | the panel fills the frame but his corner, him bottom right |
| Anchor (The Athletic) | his face is the frame; graphics only above his head (y 280 to 500, on an ink scrim), a number, chapter mark or the title behind him through the matte, a real image or document a prop beside him at his scale; captions under his chin (`chin`, y 1150 to 1320) | refused until a good wide face-as-frame cut is measured |
| Canvas (Krish's reference, 29 Nov 2026) | his wall cut away by the matte; him at x 76, y 269, 929 by 1651, bottom centre, over a type wall or an echo grid; the region above his head (x 60 to 1020, y 290 to 550); no props box | a vertical take: him in the centre column (x 656, 608 by 1080), the region on the left flank and a props box on the right (each 520 by 800); a wide take: the whole frame cut out, the region top left (x 96, y 120, 760 by 300) |

**The shot types** (`beat.shot`):

1. `band`, `stage`, `anchor`, `canvas`: the cut's body, in its one staging. Real images and motion live only in the staging's
   region, enter and leave there, and fill it.
2. `plate`: a full-frame graphic with no face, anchor cuts only (Jobs' blocks): a data device, a quote or a real
   document; at least 4 s; a crossfade to and from his face.
3. `number`: a hero number or word at head height (The Athletic's giant 8), 1 to 6 s. In the panel on band and stage;
   on anchor the in-world number behind him through the matte (`world: {text, at_w}`; below, "Depth").
4. `chapter`: a numeral or label beside or behind him, at most 1.5 s, him on screen (`chapter: {mark, arrangement}`).
5. `title`: the beat that carries the title line. The lockup builds in the panel as he says the line, then holds full
   frame at most 2 s from his last title word, then the cut is back on its staging (compile caps it on every staged cut,
   `compile.grammar_title`; the renderer's `TitleMoment` `panel` and `fullFrom`). No captions while it holds. On an anchor
   cut it builds instead on his wall above and behind his head while he talks, at most 6 s, never a box on his chest
   (`titleMoment.behind`). It starts on his spoken title words within the opening 30 s (`grammar.title_timing`).
6. `end`: the end card, full frame, 3.5 to 5 s, the last beat.

**The transition matrix** (from, then what it may hand to):

| From | To |
|---|---|
| the staging | the staging (a dissolve or whip inside the panel; the face never cuts), number, chapter, title, end; plate only on anchor (crossfade) |
| plate | anchor, plate (crossfade), end; never number, chapter or title |
| title | back to the same staging only |
| number, chapter | the staging, end |

**The sequencing rules**, each a check:

| Check | Rule | Measured from |
|---|---|---|
| `grammar.staging` | one staging for the body; every beat has its shot type; no SPLIT or WINDOW; the matrix above; a title shot only on the line he says | Tue 17's 14 switches; Wed 18's detached 6 s title |
| `grammar.face_runs` | his face on 90% of the body on band and stage, 90% of an anchor cut's anchor beats and 45% overall with plates; every run with or without his face at least 4 s; at most 4 switches a minute; chapter at most 1.5 s; end card 3.5 to 5 s | the good cuts 91% to 97.5%, Jobs 48% and 3.5 a minute |
| `grammar.region` | every device in the staging's region, a device that grows to fill it (`fills_region`; a grammar panel lets it grow 6 times, `GRAMMAR_GROW`), never a full-frame picture in his place, the panel never empty past 0.5 s | Wed 18's blur; the 20 Nov recipe samples' small number in a large dark field |
| `grammar.evidence_size` | a real image at least 0.55 of the frame wide or filling its region, alone in it but for a stamp or a mark; words 40 px or more | the good wide cut 0.55; Wed 18 0.13 to 0.27 |
| `grammar.generated` | every generated picture declares `depicts`: `metaphor` (art-directed, allowed, inside the staging) or `real` (a stand-in for a real document, sign, place or person, refused); undeclared is refused until declared; `ve brief` writes a plate brief only for metaphors; voice and sound are not pictures | Wed 18's 11 stills in his place; Tue 17's plaque and sign |
| `grammar.repeat` | a device at most 3 times a cut, never twice running without a new state | Tue 17's box, five times |
| `grammar.caption_zone` | one caption zone a cut, the same y on every beat within 0.02 | Character.ai's pill at y 0.50 to 0.53; Tue 17's captions moved |
| `grammar.depth` | an in-world number on anchor has its word (`world.text`) standing 0.4 to 0.6 of the frame tall, 1 to 6 s, slamming in on a word of its beat, and a subject matte; a world word only on anchor; each chapter mark in a different arrangement; a mark behind him and an anchor title need the matte | The Athletic's 8 and Fact N; the #950 anchor's cards on his chest |
| `grammar.title_timing` | a whole cut of a titled piece names its spoken title span, starting on the first word of his title line, within the opening 30 s | Krish, 2026-11-20: "The title slide comes in as I say the words of the title within the opening 30 seconds" |

**Retired by it:** `motion.layout_variety` and `layout_types_per_min_tall` (3 layout types a minute forced the
switching), the dead `face_share_max: 0.6` (below every good cut; nothing read it), the full-frame takeover for a
graphics-only beat on a band or stage cut, the P and F slots over a full-frame take on a staged cut (a grammar cut puts
every device in the staging's region), and the `pivot-split` treatment.

**The never-list.** Never a second staging in a cut's body; never a card or device over his face; never his face cut
away for under 4 s; never real evidence shrunk onto blur; never an empty or
blur-only panel past 0.5 s; never a title card detached from his line or held full frame past 2 s; never captions that
move from beat to beat; never one device back again with nothing new; never a generated stand-in for a real document,
sign, place or person, and never a generated picture in his place on band or stage; never a card on his torso, arms or
hands; never an empty cream block beside him.

**How a session uses it.** At the lock pick the staging with the recipe (`style.layout`); the motion-designer skill
plans each beat; `python scripts/ve.py shots <spec>` writes every beat's shot type and the shot table into
`storyboard.md` (between its markers, the rest of the document kept), so Krish signs the shots with the storyboard;
`ve lint` holds the grammar.

**Engine fixes the 20 Nov recipe samples found, built with it** (each in `config/failures.json`
`recipe-samples-staged-faults`):
- the stage staging draws him large and unframed bottom right with his head on the stage edge (it was a small framed
  window above an empty cream band);
- every staged cut's title builds in the panel, laid out at the panel's own size, and holds full frame at most 2 s
  (it held 4 to 8 s and tripped the plain-dark-band guard);
- a device in a staged panel may grow 6 times (`GRAMMAR_GROW`, was 3), so a number or a checklist fills its region;
- `kinetic_stat` writes money and thousands as a viewer reads them: 195 "THOUSAND DOLLARS" is "$195,000"
  (`devices/kinetic_stat/money.ts`);
- a `seam` caption placement puts band's caption pill on the seam (9:16 y 900 to 1050; 16:9 in the panel's foot), so
  the panel keeps its height and nothing sits on the face band;
- the pace floor measures the body only: the end card and the full-frame title are left out (`floor.fixed_moments`,
  `pace.measure(exclude=...)`), since the 6 s 16:9 close alone held every wide cut;
- `captions.off_face` reads where a caption style really draws (its band at its placement), not the house band;
- a vertical take may stage as band or stage on 16:9 as well as pillar (`config/ve/piece-guards.json`), and the
  take-orientation guard reads the cut's own staging.

**Reference renders (20 Nov 2026)**, one per staging, on his Friday 20 Nov take (the recipe-sample specs: the bill
story, its sourced figures), each planned by `ve shots`, clean of every `grammar.*` lint, compiled with his face track
(compile's keep-out refused nothing) and rendered whole; the render frame guard (`plainframes.check_frames`: no plain dark band, no caption over bright content) passes on all five. Pace is the body only (`floor.fixed_moments`); "held" means a
body measure is below every reference he keeps (`config/ve/pace-references.json`, events from 2.87 a second).

| Staging | Cut | Recipe | sha256 (first 16) | Events a second | Longest gap | Frame used | Floor |
|---|---|---|---|---|---|---|---|
| band | 9:16 | character-ai-receipts, receipt-chip on the seam | 6b34bd73de5c9adb | 3.57 | 0.93 s | 0.62 | passes |
| stage | 9:16 | ai-music-slam, mint-word on the seam | c907e5668f316b44 | 3.91 | 1.20 s | 0.56 | passes |
| anchor | 9:16 | ai-music-slam, mint-word upper | 9f29c491b92b228c | 4.39 | 0.53 s | 0.58 | passes |
| band (pillar) | 16:9 | ai-music-slam motion, receipt-chip on the seam | ece89d1ffb6916c1 | 2.89 | 1.07 s | 0.32 | passes |
| stage | 16:9 | ai-music-slam, mint-word upper | fb2b790c7f553610 | 2.81 | 1.33 s | 0.32 | held: events a second |

What the frames showed at full size, and was fixed before these numbers: stage's devices ran under the corner of his
take (its region now ends above it); the wide seam band sat on stage's cream band with no scrim (stage at 16:9 takes the
upper band); the band 16:9 receipts plan measured 2.67 events a second, under the floor, so the wide band reference uses
the slam recipe. Still open: stage at 16:9 is held at 2.81 events a second on this take; the anchor staging's title builds
in the small chest band; `evidence.readable` and `figures.shown` flag record_card labels at 26 px and a ghosted figure,
which are the devices' own type, not the grammar's. The renders are not committed (media never is); a golden test of them
does not fit `houseGolden` (it reads props from `docs/plans`, and these props point at a scratch take).

**Inferred, not measured.** The 16:9 rules rest on one good wide cut; anchor at 16:9 is unmeasured. (Step 5, below,
built the matte, the in-world number, the chapter marks, the cut-out stage and the after-render fill check.)

### Depth and the staging fixes (step 5, 20 Nov 2026)

Krish's verdict on the #950 references: band clearly better (kept); stage left an empty cream block beside him (9:16) and
a cream band (16:9, held by the pace floor at 2.81 events a second); anchor not ready, its cards on his chest and arms and
its title a small box over his torso. What changed:

- **The matte** (`ve matte`, `scripts/velib/matte.py`): MediaPipe's bundled selfie model on every frame of the picture
  the cut plays, offline, cached by its sha256. The subject is his take with the matte as alpha, clipped by confidence
  (a probability under 0.45 is not him, over 0.80 is, eroded one pixel), so a fast hand's soft halo never carries the
  wall over the type; the type sits at head and torso height where the matte is surest. Edge quality on hair and hands
  stays an operator gate (`status: unverified`).
- **Depth in the renderer**: his take, then the type behind him (`depth/DepthLayer.tsx`, `kit/depth.ts`), then the
  subject over it, frame for frame (the same box, crop and face lift), mounted only while such type is on screen.
- **The in-world number** (study shot 5): ink type with a mint drop, its glyphs 0.4 to 0.6 of the frame tall (one or two
  characters: `NO`, `AI`, `8`), centred at his eyes on the side of his head with more wall, slamming in on its word.
- **The chapter mark** (study shot 6): a numeral at most 1.5 s, beside him left or right at the frame's edge, rotated a
  quarter turn, or huge behind him; with a matte every mark stands behind him, so his head crosses it and it never crosses
  his face; the arrangement changes each time.
- **Anchor rebuilt**: graphics only above his head on an ink scrim; a real image or document a prop beside him; the
  number, chapter and title behind him; captions under his chin; compile refuses any box his silhouette fills more than
  2% of (`body.keep_out`, from the matte). The face keep-out now reads the face lift the render applies (it sat 80 px low).
- **Stage fixed**: the panel is the whole frame but his corner; cut out by the matte he stands on the panel and the
  devices' region reaches down to his head; `kinetic_stat` in a region sets its figure to the region's width (its source
  line had held it to half the panel).
- **`panel.fill`** (ve qc, `scripts/velib/qc_fill.py`): on a band or stage cut the drawn extent of the region, sampled
  10 times a second past each beat's entrance and outside the title, end card and chapter marks, fails under 0.85 of the
  region's width for more than 0.5 s.

**Reference renders after the fixes (20 Nov 2026)**, on the same Friday 20 Nov take and recipe-sample specs as #950, each
planned by `ve shots` with zero `grammar.*` findings (`grammar.depth` and `grammar.title_timing` included, on the aligned
words), compiled with his face track and the matte (the face and body keep-outs refused nothing), rendered whole and passed
by the render frame guard. Pace is the body only.

| Staging | Cut | sha256 (first 16) | Events a second | Longest gap | Frame used | Floor | panel.fill |
|---|---|---|---|---|---|---|---|
| anchor (number NO, chapters 1 and 2, the title behind him) | 9:16 | 31846f8468b1fb36 | 4.42 | 0.53 s | 0.57 | passes | not a panel staging |
| stage (cut out, larger, his corner) | 9:16 | 1ab0d67811a7e989 | 3.76 | 0.93 s | 0.51 | passes | passes (median 1.0) |
| stage (cut out, his corner) | 16:9 | 8c2494d3b8d086ec | 2.81 | 1.07 s | 0.28 | held: events a second | passes (median 1.0) |

What still falls short, seen at full size: the anchor's space above his head holds small devices on a dark scrim that
reads as a band at the top of the frame, and the title's second band runs behind his head, so "skeletons" is hidden on
some frames; stage 16:9 is still held at 2.81 events a second (device events on his words merge with the one-word
captions' changes, so more of them did not move the measure; an in-panel move off the word grid is the next lever); on
stage 9:16 one caption page (31.2 s) meets his face box's 10% margin after render though compile's face-track keep-out
passed it, and the mint-word captions measure under Instagram's action rail on the seam band (as on #950's stage).

## Canvas and depth captions (29 Nov 2026)

Krish, 29 Nov 2026: "I want one that cuts out my background and puts me over a full-screen canvas, and then I want a few
where the captions intersect with my real-world head and background". Both are new looks in the bank, unrated until he
rates them: each is tried on his own newest take with `ve lab looks` (RUNBOOK) before any piece uses it, and a piece
uses one only through a recipe he rated (`canvas-type-wall`, `canvas-echo`, `depth-captions-v2` in `config/ve/recipes/`)
or as its one named experiment. Brand kit only: the depth chip is the channel colour on a series day (cream in v5, whose day
colours are retired) and mint on an off day (the ember and plum accent kit is retired), the serif is Fraunces italic, there is no script face, and the
finish has no blur and no mint rim.

**The matte.** Canvas and the depth captions need his subject matte. `ve matte --engine rvm` runs RobustVideoMatting
(MobileNetV3, ONNX, sha256-pinned in `config/ve/matte.json`) as a separate tool through onnxruntime, none of its code
copied in; MediaPipe stays the default until he says yes on the mocks. RVM's alpha passes through unclipped and its
foreground colour is used, so his wall never fringes his hair on a new ground. Each frame records `head_solid`, the share
of his head rows that is filled.

**Canvas** (`style.layout.mode: canvas`, `style.layout.ground`):

- `type-wall`: ink with a fine cream halftone and one giant Anton word behind him (`word`, at most 12 characters, from
  his own line).
- `echo-grid`: halftone tiles of his own frames, ink dots on cream (`ve matte --echo`), in drifting columns under an ink
  wash.
- Compile refuses canvas without the matte or the face track. Impact zoom is off on canvas for now
  (`config/ve/impact-zoom.json`).
- On a close-up take the canvas is framed close (below).

**Close-up takes (framing, 29 Nov 2026).** On his 28 Nov take, a tight close-up (his face about y 400 to 1080 of 1920
drawn full frame), every 9:16 staging put its devices or its captions on his face and the keep-out refused 11 of 15 looks.
So a 9:16 `canvas`, `stage` or `anchor` cut is framed `close` or `wide` (`props.layout.framing`), measured by compile
from his face track: `close` when the median height of his face box is more than `framing.close_face_share` (0.2) of
the take's height in `config/ve/depth-captions.json` (that take measured 0.279). `style.layout.framing` forces either.
Band, tray and pillar have no close framing, so on a close-up the keep-out still refuses them where they meet his face.

| Staging | Close framing on 9:16 (`kit/staging.ts` closeGeometry, `velib/keepout.py` CLOSE) |
|---|---|
| Canvas | his cut-out at x 230, y 818, 620 by 1102 (about 0.57 of the width), bottom centre; the region above his head, y 290 to 770; his sides fade out over 12% of the box each |
| Stage | his corner cut-out at x 480, y 853, 600 by 1067, bottom right, its left edge fading over 14%; the corner from y 1290; the region y 280 to 900 cut out (to 829 as a window) |
| Anchor | his take lowered 430 px, so his chin clears the platforms' bottom band (y 1320, `config/channel-safe-zones.json`; it was 500 px, and 760 px under the upper band, which put his mouth and chin at y 1450 to 1600, under Instagram's caption); the devices in the ink above his hair (y 280 to 430); under the upper caption band there is no room left for devices, so compile refuses a beat that puts any there; no prop box; his wall fades into the ink over the top 14% of his box and his matted subject is drawn whole over it, so his hair never fades (needs the matte) |

The feathered edge is a CSS mask gradient on his take's box, never a blur of him, and there is no rim. On a close cut a
band caption goes to the upper band (compile moves it and says so in its report), since every lower band crosses his face
there; a depth caption sets its own lines round his head. Retune the share once a wider take is measured.

**Depth captions** (`style.captions.theme`): anchor and canvas only, and only with the matte.

| Style | Behind his head | In front of him |
|---|---|---|
| `depth-split` | the first half of the page, Outfit Black lower case, in the clear space above his head first (1 Dec 2026) | the rest, Outfit Regular, lower, over his chest, the key word Black and slanted |
| `depth-dek` | every word but the last, Anton | the last word, Fraunces italic, below his chin |
| `depth-chip` | the hero word, huge Fraunces italic, when it crosses his head | a small Archivo kicker above it, and the last word on a chip |

The type behind him follows what sits behind it (29 Nov 2026 fix: on a close anchor, depth-split drew ink letters on the
ink band above his head): over his own pale wall it is ink with a hard mint offset; over the ink a close anchor fades his
wall into, or a canvas ground, it is cream. Compile measures the ground under each behind line (`ground_tone`, written as
`depth.behind.ground`, `pale` or `dark`). depth-chip's chip is `tokens.channel`: the series' channel colour on a series
day and mint on an off day. In the v5 theme every series' channel colour is cream (v5 retired the day colours,
docs/production/BRAND_PALETTE.md), so a v5 series-day chip is cream; a coloured series-day chip would need Krish to bring a
series colour back. Compile writes each page's roles and boxes (`scripts/velib/depth_captions.py`,
`config/ve/depth-captions.json`).

A depth caption's lines are a second keep-out for the devices (29 Nov 2026 fix: on depth-split the hazard tape sat over
the behind line "SO IT'S", and on depth-chip over the hero word). Where any line on a page under a beat meets the staging's
region, compile moves that beat's devices to the tallest band of the region clear of every line by 24 px
(`props.beats[].deviceRegion`, `keepout.device_band`), when it gives each device at least 110 px of height
(`config/ve/depth-captions.json` `devices`); otherwise it refuses the beat and names the line. A device is never drawn over
a depth line. The face rule holds for everything in front: no front word ever overlaps his face box
grown by 10%. Only the line behind him may cross his head, and only when all of these hold (`keepout.behind_refusal`):
the cut has the matte; the line's bottom is above his eye line (face top plus 0.40 of its height); his head hides at most
45% of its width; and `head_solid` is at least 0.97 on every frame of the page, so no type shows through a hole in him.
`ve qc` checks the same after render (`qc_faces.off_face`).

**Readable words (1 Dec 2026; Krish, 30 Nov: "Important words should not go behind my head to the point where you cannot
read them", and of FORWARDING behind his head under an empty wall, "considering how much space there is to work with").**
On top of the line rule, `config/ve/depth-captions.json` holds four rows, each enforced by compile:
- `key_never_behind`: the page's key word (its emphasis, else its hero) and any word with a digit are never set behind
  him; depth-split's split moves left of the first of them, and with nothing left to go behind the whole page is in front.
- `clear_gap_px`: the line behind him goes first in the clear space above his hair (its bottom 16 px above the top of his
  hair), when it fits there at its role's `min_size`.
- `max_edge_overlap`: else its bottom may come down onto his hair by 15% of its own height;
- `max_word_occluded`: and only then down to his eye line, and in both cases no one word may be hidden past 20% of its
  own width on any frame (`keepout.behind_refusal` names the word: his head hides 46% of "YOUR"). With no place that
  reads, the page goes in front, never drawn hidden.

**The classy finish** (`style.finish: {lift, vignette, glow}`; `finish-classy` in `config/ve/treatments.json`;
docs/ve/TREATMENTS.md): his take a touch brighter and less saturated, a soft vignette, and a cream glow on the depth
captions' hero and behind type. No blur and no rim light.

## Sound on handovers and hits (14 Nov 2026)

Krish, 14 Nov 2026: "dispatch the cards, including the sound effects".

- **`style.sound`** (`{handover, hit, gainDb, reason}`) places one sound on every beat handover and one on every device hit,
  one frame before the picture changes. That is the nearest a 30 fps frame gets to the rule that a whoosh starts 10 to
  20 ms early and peaks on the change. Two sounds are never closer than 6 frames, and a hit never lands on a handover.
  Handovers sit at -14 dB and hits at -12 dB, under his voice. The Codex card is `ve-gap-handover-sfx-1`.
- **Only approved sounds play.** Every id must be an approved row in `config/sfx-approved.json`, written only from his
  press on the Sound effects card or his own words. Until then `style.sound` is refused by name.
- **It still counts under the one big moment.** THE_BAR ruling 11 ("Only the big moment") binds pieces from 9 Nov, and
  `ve lint` counts every sound `style.sound` places under `sound.one_moment`, so a cut with handover or hit sounds is
  refused until Krish says in his own words that ruling 11 changed (audit ve-4, 14 Nov 2026).
- **The shortlist for his ear** is the one shortlist, `config/sfx-candidates.json` (the file `ve sfx` reads), each
  row with its `role`: `big_moment` (the one sound on the big moment), `handover` (four whooshes) or `hit` (three),
  from his Epidemic Sound plan, short and dry, each with Epidemic's preview link.

## Pace is measured, not judged from stills

`python scripts/ve.py pace CUT.mp4 [--out pace.json]` measures four things:
- **Visual events a second:** onsets of picture change over the frame and in each tile, merged within 0.15 s.
- **The longest gap with no event.**
- **Motion energy.**
- **The share of the frame in use:** `used` is the share that holds anything; `active` is the share that changes each
  second.

It places each number among two sets in `config/ve/pace-references.json`:
- his eight style references (re-measure them with `ve pace --refs` after
  `python3 scripts/quick-edit/references.py fetch`);
- his three cuts above (`house`).

A number below every one of them prints BELOW EVERY REFERENCE. `ve pace` itself only describes, because THE_BAR says
rates are not the bar. **The bottom of his own references is a floor, and rates above it are never a target** (Krish,
2026-11-19: "make sure that this can never happen again", of a long that measured 2.21 events a second and 5% of the
frame active, below every reference on both). The floor lives in readiness, not in `ve pace`: a cut with any measure
below every reference is held, so `ve status` never says READY for it and prints one line ("held: below the floor
..."), and `ve file` refuses it (`scripts/velib/floor.py`). A held cut is re-rendered once on a proven recipe, never
patched beat by beat; if it is still held, Krish gets one line and nothing is filed.

| Measured on 13 Nov 2026 | Events a second | Longest gap | Frame used |
|---|---|---|---|
| His 8 style references | 2.9 to 4.6 | 0.5 to 3 s | median 0.84 |
| His 3 cuts | 3.85 to 4.12 | 0.9 to 3.5 s | 0.51 to 0.81 |
| The rejected 3D style cuts (12 Nov) | about one device event every 5 s | | |
| Test cut on the house test take, house caption, no camera | 2.27 | 1.4 s | 0.30 |
| The same, with `slam` captions, `phased` camera, `zoom-through`, high energy | 2.56 | 1.4 s | 0.28 |

The last two rows are the honest finding of this work. Active captions and a moving camera help, but a cut whose
graphics sit in the top half of the frame still runs slower than all of his. **The graphics layer is now the gap, not
the captions.**

## The episode title moment (15 Nov 2026)

Krish, 2026-11-15: the episode title should be "integrated into a sentence seamlessly near the start of the video and
the production suite knows that this is the moment to make it feel like the title, instead of regular captions."

- The script says the episode title inside a natural sentence near the start, marked as the title line (make-piece,
  the Scripts step).
- The spec carries it: `title_moment: {title, line, spans?}`, `spans` naming that sentence's words in each cut once it
  is recorded (`packages/contracts/src/production-spec.ts`). `ve lint` (`title.moment`) refuses a series piece
  publishing from 16 Nov 2026 without it, a line that does not carry the title, and a span past the first three beats.
- The renderer shows the title as its own animated title over that span and the captions step aside for those words,
  so the words appear once (the words_add amendment, 15 Nov). Built 18 Nov 2026 (Krish, Tue 17: "should be seamlessly
  made the title with epic hero title treatment as I am saying that line"): compile turns `spans.<cut>` into
  `props.titleMoment` (each word on its spoken frame) and leaves those words out of the caption pages; the renderer
  draws `apps/renderer/src/engine/title/TitleMoment.tsx` (Codex card `ve-tue17-title-moment`): each word lifts out of
  the caption line into a hero lockup in the panel above his face (the whole frame on a full-screen beat), lands with a
  settle, a light sweep and a brief glow, and holds until the beat that carries it ends. It flows back into the caption
  line when it hands straight to them; where the captions already took his next words while it held, it fades where it
  stands (`release: fade`).
- Rebuilt 19 Nov 2026 as one full-frame lockup (Ruling, Krish, 2026-11-19: "I expect the title card to enter as I am
  talking, and the title of the piece is woven in to my script at the start. This is a good example of what actually
  was a good build for the title card", of Wed 11's "AI MUSIC or HUMAN MUSIC?"; `config/failures.json`
  `title-card-split-logo-and-squeezed`). Wed 18's title sat in his 608 px panel or an 800 x 420 box (about 70 px type)
  with the wordmark a separate layer that came and went on its own. Now the title takes the whole frame, over his face
  panel on a wide cut and over the band on a short: an ink ground with bars moving behind, two angled bands that slam in
  from opposite sides as he says each part (a hatched ink band in cream, then a mint band in ink), the connector word
  ("or", "vs", "and") in mint between them, a light sweep once the last word lands, and the stacked wordmark
  (`props.brand.stacked`, from `config/brand-palette.json`) centred underneath as part of the same picture, on the
  lockup's own opacity. A title with no connector splits into two bands of equal width; one word is one band; a long
  band takes a second line before its type shrinks. Each word still lands on the frame he says it, and the captions stay
  away while it holds. ve qc measures it on the settled title frame (`title.lockup`, `title.lockup_frame`: type size,
  centring, full width, the wordmark inside and only while the title holds; numbers in `config/ve/frame-checks.json`
  `title_lockup`), and every proof renders the title frame and is not sendable until someone has looked at it at full
  size (`ve proof --title-looked`).
- The title question itself is the spec's `title_line` (one string, the question his intro speaks; `making.py scripts`
  records the same line as `script_check.title_line`, and `ve lint` `title.line` refuses a `title_line` the script never
  says). The title animation is keyed to `title_line`: it flows out of the captions as he says it and back into them
  (Krish, 2026-11-17: "treated visually as such, seamlessly flowing out of the captions and back in to them again").

- Tightened 20 Nov 2026 by the shot grammar: on every staged cut the lockup builds inside the staging's panel as he says
  the line, laid out at the panel's size, then cuts to the full frame on his last title word and holds there at most 2 s
  (`compile.grammar_title`, `TITLE_FULL_MAX_FRAMES`; `TitleMoment` `panel` and `fullFrom`), then the cut is back on its
  staging. One title code, tightened; nothing duplicated.

## The exit leads the entrance, the living drift, focus and blur from speed (15 Nov 2026)

Four changes to the handover and the camera, built and tested on 15 Nov 2026 and held for an engine window, because
they change the engine a piece in production is frozen to (`config/failures.json` F33; `scripts/velib/guards.py`).

**The exit leads the entrance (`style.transitions.lead: true`).** Only on `whip`, `push`, `zoom-through` and `punch`;
the spec schema and compile refuse it on any other.
- The outgoing beat starts leaving 6 frames before the handover and keeps leaving until 2 frames after it, speeding
  up as it goes: a whip leaves to the left, a push leaves upward, a zoom-through or a punch pushes in through it.
- The incoming beat is mounted from the handover and arrives over it on the same move as before, energy-timed.
- The outgoing beat stays mounted for those 2 frames, its clock still running, so its exit never freezes. Its objects
  hold their last frame (one that lives on into the next beat keeps running), so nothing on it blinks out while it
  is still on screen.
- It dims to dark as it leaves (its brightness falls to 0.15), never a fade, so a blurred beat never reads as a flat
  mid-grey frame.
- Both moves are on the beats' own layers, so the camera makes no handover move of its own, and there is never a frame
  with neither beat on screen (`kit/ingredients.test.ts`, every handover of a recorded cut at every energy).
- Under a lead the motion style's own crossfade or curve entrance is off: the lead is the handover.
- A `carry` hands its objects on, so it never leads; it fades as it always did.

**The living drift (`style.camera.move: drift`).** The drift was 4 px across and 2 px down. It is now about 8 px
across, 4 px down, a 0.1 degree roll and a slow breath that pushes in to 1.02 and back. The headroom (1.02) covers the
drift and the roll at either aspect, and headroom times push stays at or under 1.05 (asserted in
`kit/ingredients.test.ts`). The `phased` and `punch` cameras keep the gentle drift they had.

**Focus on the event (`style.camera.focus: true`).** On a beat with a device that reports the line that proves the
words (the typed line of `typing_bubble`, the chip of `query_chip`), the beat's graphics layer pushes onto that line, up
to 1.3x, with the same zoom living-ui uses: the line stays inside the channel safe area and off his face, and the
camera travels from line to line. It stands in for the motion style's own camera on that beat. It is never a zoom of
the camera, so his take is never cropped by it, and a style that already zooms to the line (living-ui) gets no second
zoom. No other device dims.

**Blur from speed.** The camera and every handover blur by how far the picture travels in a frame, as a half-frame
shutter would, never more than 18 px. A move slower than about 10 px a frame stays sharp, so the drift and the phased
steps never soften his face, and a cut stays sharp. This replaces the fixed blur the whip and the zoom-through had.
No iris, pan or rise.

**Nothing chosen means nothing changes.** A spec that sets none of these draws exactly as before
(`houseGolden.test.ts`, byte-identical).

**Not watched yet.** No lab render of these was watched at speed: this session had no take and no brand kit to render
with. Before a cut ships with any of them, render it on his take on a home computer, watch it at speed beside a
reference, and measure it with `ve pace`.

```json
"style": {
  "transitions": { "kind": "whip", "lead": true, "reason": "the old scene is already leaving as the new one lands" },
  "camera": { "move": "drift", "focus": true, "hits": true, "reason": "a living frame that leans into the typed line" },
  "energy": "high"
}
```

## Rules the renderer keeps

- **Captions win over a motion style's own captions.**
  - `style.captions` wins over `brand.caption_theme`.
  - A chosen theme also wins over a style's lead captions (`vertical-captions`).
  - Every placement sits inside every channel's safe area (`captions/kit.ts` `REGIONS`).
- **The camera moves the picture, never the words.** It moves his take and the graphics together; the captions and
  the frame stay still over them. A leading handover and focus on the event move a beat's graphics only, never the
  captions (`kit/ingredients.test.ts`, "captions never move").
- **Steady zoom stays at about 1.05 or below**, because graphics run to the safe edges. The hits carry the energy,
  briefly. The handover flash is short and low, because a strong one read as a flat grey frame at speed.
- **Every ingredient and caption style is a pure function of (props, frame)**, so a still and a render agree.
- **Names are kept in step in three places**, held by `kit/ingredients.test.ts`:
  - the renderer;
  - the contract (`packages/contracts/src/production-spec.ts`);
  - compile (`scripts/velib/compile.py`).
- **The motion floor widened on 13 Nov 2026** (Ruling, Krish: "yes it should"). An entrance settles in 4 to 10
  frames, travels 0 to 500 px and overshoots at most 12% (`docs/ve/MOTION_STANDARD.md`). That admits his AI music
  slams and Character.ai's fade-only type. The house look keeps its measured 4 to 7 frames and 40 to 60 px.

## What was done on 13 Nov 2026 (this session)

1. **Why:** Krish rejected both 3D style test cuts (`docs/ve/FAILURE_2026-11-13_3d-styles.md`).
2. **OpenMontage** (github.com/OpenMontageInc/OpenMontage) was read in full by separate readers
   (`docs/ve/sources/openmontage.md`).
   - Its captions are weaker than ve's.
   - Its best motion craft is in the energy-tiered transitions, CollageBurst's landing flash and shake, and the
     phased camera. These are now in `kit/ingredients.ts`.
   - It measures no pace on pixels, so ve built `ve pace`.
   - It is AGPL-3.0, and Krish allows its code (Ruling, 13 Nov 2026: "you are allowed the code, no issues at all").
     A copied file keeps `source: "openmontage@fecb9a1"` in its header.
3. **The ingredients:** the spec fields, compile, props and the renderer camera layer. A cut with none of them is
   unchanged (`houseGolden.test.ts`).
4. **`ve pace`** (`scripts/velib/pace.py`), with his references and his own cuts as the comparison.
5. **Twelve caption styles**, each in its own file, built and reviewed as above. The shared helpers
   (`captions/draw.tsx`) hold the page-exit and marked-word rules that every reviewer asked for.
6. **Three motion styles from his cuts**, each with a bank entry in `config/style-references.json`, a profile and a
   study card.
7. **The motion floor widened** to admit those cuts, by his ruling.
8. **A test cut** on the house test take was rendered, measured and watched at speed beside a reference (the pace
   table above).

## What was done later on 13 Nov 2026 ("do all the things not done to make this 11/10")

1. **The three stagings**, built, rendered on his take, watched, fixed and measured (above).
2. **Grounds and entrance details** from the study cards' gaps: `lit` (Character.ai), `vignette` (eating its own
   jobs) and `hatched` (the AI material); blur-in, a turn while entering and a resting tilt. The three style profiles
   now use them: Character.ai blurs its type in over 8 px on a lit ground, eating its own jobs drops cards in turning
   8 degrees to a 1.5 degree tilt on a vignette, and AI music settles on a 3 degree tilt.
3. **`crossfade` as a handover**, so the eating-its-own-jobs dissolve no longer has to come from the motion style.
4. **Fixed-zone devices grow in a region:** `quote_card`, `stat_strip`, `record_card` (`kit/regionFit.tsx`), and now
   `typing_bubble` and `logo_card`.
5. **The caption details the reviewers left open:** a cream rim on ink boxes over dark footage, whole-pixel `slot-roll`
   windows, and no old page on the frame a new page lands.
6. **`ve study` no longer crashes** on an older PyAV: it decodes the audio with ffmpeg first, and still writes
   `grammar.json` without words when no transcriber is installed.
7. **Nine Codex device cards** for the parts of his styles that need a device of their own
   (`docs/ve/cards/style-gaps/`).

## What is still open

- **The devices his styles needed are built** (14 Nov 2026, by Codex from `docs/ve/cards/style-gaps/` and
  `docs/ve/cards/through-line/`, each checked with `ve verify-card` and rendered and looked at before merging):
  `receipt_print`, `slam_word`, `checklist` (Character.ai); `pull_quote`, `unit_field`, the `kinetic_stat` count-down
  ghost and the ladder `through_line` (eating its own jobs); `video_wall`, `mint_ring`, `takeover` (AI music). Each fills
  a layout region and draws as its fixture everywhere else. None is proved on a piece or seen by Krish yet.
- **No staging or new style is proved on his take with the real brand chrome.** Each needs `ve proof` on a home computer
  (where the brand marks are) and his press before a cut ships with it.
- **Sound effects on handovers and hits.** The timing rule is noted: start 10 to 20 ms before the visual change and
  peak on it. No handover sound is filed in the brand kit yet; that is Krish's to approve (`config/sfx-approved.json`).
- **A re-layout dissolve inside one device** (Character.ai: the map gains a headline, the chip lifts and moves along an
  arrow) needs a device that crossfades between its own states.
- **The 3D devices** (`ladder_stage`, `living_screen`) keep `needs_device`: Krish rejected both 3D cuts on 13 Nov, and
  they come back only through a new card he asks for.
