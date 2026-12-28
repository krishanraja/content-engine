# Image-led covers and thumbnails

Krish approved these systems on 26 November 2026. “I approve the new cover thumbnail systems, go”

Run the renderer with the piece folder or the exact facts filename. Passing neither shape flag builds the complete pack.

```sh
python scripts/covers/make_covers.py docs/plans/2026-11-13-friday --out .cache/meta-covers
```

Use `--wide` for YouTube and Substack, or `--vertical` for Shorts, Reels, TikTok and slide one of a carousel. Add `--review-dir DIR` to retain candidate HTML and images when a gate holds a set.

## Art and family selection

| System | Order | Words and placement |
|---|---|---|
| Wide | Portrait, evidence, number, object | Fraunces headline, DM Mono series and date, one wordmark (none on the Substack cover: the publication header above the grid is the one mark, Krish, 3 Dec 2026). On cream use the `mint-on-cream` token. YouTube takes `thumbs.headline` and Substack takes `cover.headline`. Substack also shows the cover cropped to 3:2, which keeps only x 127.5 to 1072.5 of the 1200 px: `make_covers.py` records words outside it as `crop_3x2` on the Substack row, and holds the set on it once `SUBSTACK_3X2_HOLDS` is on in `cover_outputs.py` (off until a 3:2 Substack template is in the locked Library). |
| Vertical | Portrait window, receipt, figure | One Anton kicker. Keep words and marks within y 330 to 1180 on the 9:16 canvas, the subject within the y 240 to 1680 grid crop, and the receipt clear of the Reels action column. The 4:5 slide has its own composition. |

Read the immediately preceding **published** piece's `families` from its packed `covers.json`. Record it as `image_led.previous_published` in the facts (a path or an object with `families` and `source`), or as `previous_published` in the piece's `post.json`. A catalogue path in `image_led.catalogue` takes an array of dated records with `status`, `date` and `families`. Without an explicit record, the renderer checks neighbouring piece folders for a published post manifest and its cover receipt. A draft render supplies no publishing history. Each system takes the first supported family that differs from its predecessor. When no predecessor is recorded, the receipt identifies that gap. When no eligible different family exists, hold the piece.

**Portrait.** In `image_led.person`, give the Commons file page, local image, artist, licence, name and role. Confirm `own_story: true` and `company_accusation: false`. Only public domain, CC0, CC BY and CC BY-SA qualify. Display the credit beside the portrait in both formats. The Disney facts show the full record.

**Evidence and receipt.** Bind `cover.proof` to a source and a crop. A live page uses Playwright. The capture hides consent UI and publisher imagery, then caches the text crop. A local HTML figure or PDF can also supply the proof. Inspect any supplied proof image and set `image_led.proof_photo_free` only after confirming it contains no publisher photograph. `image_led.proof_capture` names that existing crop relative to the facts. The source caption comes from `proof_caption` or the proof's tag. Wide logos come from the channel's rows, with an optional `logo_names` selection.

**Number and figure.** Record the sourced figure as `image_led.figure` with `value`, `caption` and `source`. A list of value lines controls line breaks. Keep the units and attribution visible.

**Stills.** Supply `image_led.stills.wide` and `vertical`, or `existing` for an already approved scene. The optional `still_position` and `figure_position` give the focal point as two percentages. If a selected family needs a missing still, the receipt holds a Codex brief based on `still_subject` or the piece headline. Generate editorial photojournalism of the specific thing, with natural light, no people and no readable logos or text. Compose each new still natively at 16:9 or 9:16. The default `generate_still(brief, aspect)` stops for that input.

## The News Bill look (the default for new pieces)

`python scripts/covers/make_covers.py <piece> --out <folder>` draws a new piece's set, under the same names, in the
News Bill (Ruling, Krish, 2026-12-28: "put everything live"). A piece made or signed before 28 December 2026 stays v5.
A cover with his face is not drawn in this look: name his cutout in `image_led.his_face` and the same run draws it in v5, from 4A below, in
`<folder>/his-face/`, and the piece stays in the News Bill. A person of the story stands on the Substack cover alone; on every channel needs v5 for the whole piece
(`python3 scripts/look.py --piece <piece> --look v5`). `--legacy` is `--look v5`. The look, its layouts and what waits on Krish: [NEWS-BILL.md](NEWS-BILL.md).

## Delivery and checks

| Surface | File |
|---|---|
| Substack and the website | `cover-1800x1200.png` in the News Bill, `cover-1200x630.png` in v5 |
| Long-form YouTube | `thumb-wide-1280x720.jpg` |
| Shorts, Reels and TikTok | `cover-1080x1920.png` and `thumb-tall-1080x1920.jpg` |
| Carousel | `carousel/slide-01.png` at 1080 by 1350 |

The renderer writes `covers.json` with the families, facts, sources, credits, hashes and gate results.
Partial runs produce individual exports. Only a complete passing set can enter the pack. Inspect both wides
at 160 px and the verticals at phone size. Check the rendered credit and source crop.

### Hand off five files

From the repository root, use the piece folder or its facts file for `piece` and the same piece ID in
the facts, post and repeat check. Use separate fresh directories for the covers, private review and
carousel. The carousel has its own `repeat-gate.json` and its own slide one.

```sh
covers=$(mktemp -d)
review=$(mktemp -d)
python3 scripts/covers/make_covers.py "$piece" --out "$covers" --review-dir "$review"
```

Stop on a hold. Read `issues` and inspect the private candidates. After a pass, run the following
during authorised production. This check can read the live list of corrections and log its results.
`--no-log` suppresses logging only. Use `python3 scripts/repeat_gate.py --self-test` for an offline exercise.

For a v5 set the Substack file is `cover-1200x630.png`.

```sh
python3 scripts/repeat_gate.py --format cover --venture publication --piece "$piece_id" \
  --files "$covers/thumb-wide-1280x720.jpg" "$covers/cover-1800x1200.png" \
  "$covers/cover-1080x1920.png" "$covers/thumb-tall-1080x1920.jpg" "$covers/carousel/slide-01.png" \
  --receipt "$covers/repeat-gate.json"
```

| Exit | Action |
| --- | --- |
| 0 | Check any flags and give the critic `repeat-judge.md` if produced. |
| 1 | A repeated correction blocks handoff. Correct the source and repeat the run. |
| 2 | Fix the arguments or missing inputs. |
| 3 | The correction list was unreadable. Keep the flag visible and retry when available. This result gives no evidence that the corrections passed. |

Set `cover_set` in the post to the path to the original `covers.json` relative to the post file.
Keep both receipts with the five files. From 8 December 2026 the repeat receipt must identify this
venture, piece, format and all five file hashes. A blocked receipt always stops the pack. The build
checks for changed inputs again before installation. Use the [private review](../../../CHECKED_PACKS.md#inspect-the-artwork)
to see the centred Substack crop and channel guides. The 3:2 crop warning and tall-image scans are advisory.

The `vertical` row records `regions` in the 1,080 × 1,920 source. Its JPEG uses the same layout.
Check the wordmark, each text box, the evidence panel and the picture. For a cropped picture
the measurement covers the selected focal point. A warning can mean just the paper edge touches
a control. Conversely, a chart at the bottom can be hidden even with a clean text scan. Put key
figures and their source in the main evidence panel. Keep the story legible without the lower image.

**After an interrupted run.** A writer holds `.covers-running` and marks the set as rendering.
It saves the last passing record as `covers-previous.json` and installs a fresh passing receipt last.
An installation error attempts to restore the old files. A second error can leave a
`.cover-backup-*` directory for recovery. Wait for the writer to stop. Preserve the whole directory,
including any backup, and render again into an empty directory. Never rename the previous receipt or
mix files across attempts to obtain a pass. Recheck the repeat receipt against the new bytes.

### The 160 px gate

On 26 November 2026 Krish approved the artwork with “I approve the new cover thumbnail systems, go”. His ruling keeps the editorial wide designs exact. The 10% colour minimum applies to the 9:16 and 4:5 covers. Across both systems the luminance spread must reach 0.55, the light area must reach 2.5%, and the 40 px edge density must stay below 0.42.

For YouTube and Substack, the fitted headline must have a cap height of at least 7 px at 160 px wide and at least 4.5:1 contrast against its local background. The number-led family uses the lead figure. After saving the final artwork, Playwright renders an H in each fitted face and a copy of the scene with the hook ink hidden. The gate measures the smallest cap height and the lowest local contrast. It samples the interior of every letter, digit and symbol against the underlying pixels, using the strongest pixel where a thin glyph has no solid interior. That includes the marked clause and any photograph beneath the hook.

Read `gate_160` on each of the five file entries in `covers.json`. Wide entries include `cap_height_px` and `local_contrast`. To recheck an exported wide with `python docs/ve/cards/library/thumb_gate.py PATH`, keep its matching receipt beside it. A wide without render evidence holds for a fresh render.

The renderer enforces the two type thresholds for the YouTube sidebar and records them for Substack
with `sidebar=False`. Check both values on Substack even when the receipt passes. For the vertical
`receipt` and `portrait` families, the ink background exempts colour and light in `thumb_gate.py`.
The luminance spread and edge density checks still apply.

<details>
<summary>Archived v5 research and earlier cover proposals</summary>

# Covers and thumbnails playbook (makeyourmindup, v5)

Written 26 Nov 2026 for the v5 Library. Scope: every cover and thumbnail for makeyourmindup ("Creativity, AI and money, simplified."): YouTube long-form and Shorts, Instagram Reels and carousels, TikTok, Facebook, Substack, LinkedIn and X.

**Precedence.** Krish writes his own cover titles, so his title shapes (`TITLES.md`) and the approved cover standard (content-engine `docs/production/COVER-STANDARD.md`, approved 9 Nov 2026, rulings of 15 and 17 Nov) win wherever outside research disagrees. Section 3 lists every place they conflict. The v5 lock (`BRIEF.md`) and the floor (`FLOOR.md`) bind the look. This playbook adds evidence and geometry; it never overrides them.

**Evidence labels.**

| Label | Meaning |
|---|---|
| [OWNER] | Krish's own approved rule, title verdict or floor standard |
| [OFFICIAL] | The platform's own documentation or its head's own words |
| [RESEARCH] | Peer-reviewed study |
| [SECONDARY] | Practitioner, vendor or news source |
| [REVEALED] | Our own data pull on 26 Nov 2026 (method in section 2) |
| [HOUSE RULE] | A production choice, from the corpus or from this playbook; never a platform limit |
| [VARIABLE] | Depends on app version, account or device |
| (inference) | My reading of the evidence, not a measured fact |

Labels copied from the platform corpus (`social_media_visual_video_best_practices_2026.md`, checked 12 Nov 2026) keep their original OFFICIAL or HOUSE RULE status.

---

## 1. The principles that move click-through most

Ranked by the weight of evidence, strongest first.

### 1.1 A recognisable thing with stakes beats design polish

- [REVEALED] In heavily templated channels the top outliers and the bottom videos use the same template. What changes is a named, famous entity plus a stake (scandal, decline, cheating, money). Half as Interesting: "Why Almost Every Airline Has Sued This One Website" 6.48x its median, "Why Rolex Won't Sell You Their Most Expensive Watches" 4.59x, against "Why This NYC Skyscraper Has Been Half-Finished Since 2018" at 0.45x, all with identical yellow-on-black type and the H mark [S1, S2]. Athletic Interest: "Why EA Killed FIFA" 7.68x and "Why The Olympics Banned Nike" 3.17x, against "How Sports Betting Took Over Football" at 0.17x, same orange template [S3]. Modern MBA: "Why Crumbl Cookies Can't Survive" 5.32x against an Insta360 shelf at 0.28x [S4].
- [REVEALED] On Instagram the same: within each account the first-slide template barely changes between top and median posts; Jensen Huang alone fronted three top posts across The Rundown and Morning Brew in one week.
- [SECONDARY] 1of10's 300,000-video outlier study (Dec 2025) concluded faces and no faces "perform similarly", which points the same way: no single design device carries the lift on its own, so the subject must [S20].
- [OWNER] This is Krish's rule 1 already: "Name the real thing exactly as people search it" (`TITLES.md`), and floor 108/235: show the real logo of the company named.
- **Rule:** every cover shows the named thing itself: its real logo, its real document or its real product. A generic "AI" image never does this job (IMAGERY rule 1).

### 1.2 One dominant subject, large enough to read at 130 px

- [REVEALED] The weakest thumbnails in the set are wide shots of several small people: Bloomberg's "The Deal" panel thumbnail sat at 0.04x of the channel median [S5]. Marques Brownlee's top five each show one phone filling the frame [S6].
- [OWNER] Cover standard point 1: the headline is the largest thing and readable "in under a second at grid size (about 130 px wide on a phone)".
- [OFFICIAL, corpus] YouTube long-form thumbnail: "one unmistakable subject, high contrast, minimal text".
- **Rule:** one subject (a face, a logo pair, a document or one scene object) plus the headline. Test every cover at 130 px and 168 px wide before Krish sees it.

### 1.3 Few words, and they add something the title does not say

- [REVEALED] Top outliers carry 0 to 4 words that give a verdict or ask a question: "NOT BURNING" (Cleo Abram, 3.73x), "FRAUD?" (Half as Interesting, 6.48x), "HOW?" (Rick Beato, 3.54x), "It's getting worse." (ColdFusion, 3.04x), "THIS GUY?!" (Athletic Interest, 6.28x). Median and bottom thumbnails more often carry a label or a name ("HOW D.C. WORKS", 0.40x) [S1, S3, S7, S8, S9, S10].
- [SECONDARY] vidIQ's July 2026 study of 500 breakout thumbnails: 28% had no text; among those with text the median was 5 words; text appeared on 72% [S19].
- [OWNER] `TITLES.md` rule 7: "Thumbnail words are not the title"; often under 4 words ("Another Claude?", "AI now acts first").
- **Rule:** beside a visible title (YouTube), at most 4 words. Where no title shows (Reel grid, TikTok grid, Substack cover, share card), at most 7 words (cover standard point 1).

### 1.4 Open a question the piece truly answers

- [RESEARCH] Loewenstein's information-gap theory: curiosity rises when people notice a specific gap in what they know [S22]. A cover that names the gap ("Who gets paid?") and shows the evidence pulls harder than one that states the answer.
- [OFFICIAL] YouTube's December 2024 "egregious clickbait" enforcement removes videos whose title or thumbnail promises something the video does not deliver, starting in India [S16]. And YouTube's own title and thumbnail test picks the winner on watch time, so a cover that over-promises loses its own test [S14].
- [OWNER] Floors 19, 38 and 78 and `TITLES.md` rule 2: the most dramatic **true** claim; if it is not literally true as written, it does not run; an unverified superlative becomes a question.
- **Rule:** the cover opens the gap; the first 10 seconds of the video (or the first slide after the cover) start closing it.

### 1.5 Faces help when large, natural and on the right account

- [SECONDARY] vidIQ: a human face on 69% of all 500 breakouts, 75% of the top 100 and 80% of the top 50, and the top 50 often showed a face filling "roughly a third of the frame"; exaggerated expressions on only 5 to 6% [S19].
- [SECONDARY] 1of10: faces gave a "modest" lift only above a channel-size threshold, multiple faces did best, and business was a niche where faces did worse [S20].
- [REVEALED] The host's own face is constant within a channel, so it never explains lift. Host-only selfies sit at the bottom (Rick Beato livestream 0.47x; Adam Neely vlog 0.33x). Famous third-party faces under stress lead several tops (ColdFusion, Athletic Interest, Bloomberg) [S7, S3, S5].
- [OWNER] Ruling 17 Nov: face-led covers with Krish's cutout over about a third of the frame, never a small circle, on his own accounts; the Receipt (face-free) on the brand accounts; a Receipt vs face-led test on every long YouTube video.
- **Rule:** the face is a test variable on YouTube and the default on Krish's own accounts. When used, it is big (about a third of the frame), natural and plain (floor 101: no props), and the photo rotates (floor 126).

### 1.6 Gaze steers the eye

- [RESEARCH] In an eye-tracking study of web banners, a face looking towards the product and text raised attention to the text and product and improved memory for the brand and message; a face looking straight at the viewer held attention on the face itself [S23].
- **Rule (inference from banner research, test on YouTube):** on a cover whose job is the logo, document or headline, Krish looks at it. On a cover that asks the reader a direct question ("What will AI cost next?"), he looks at the camera.

### 1.7 Built-in contrast: two numbers, two years, two sides

- [REVEALED] Contrast devices recur in number-one outliers: "1970 / 2025" (Wendover, 3.15x), the 2006 vs 2026 rankings table (Tifo, 3.90x), "$2,500 vs $2,500,000" (Athletic Interest, 4.79x), "$324 vs $116" seat prices (Half as Interesting, 6.48x) [S11, S12, S3, S1]. Not sufficient alone: Colin and Samir's split thumbnail sat at the bottom.
- [OWNER] Krish already uses this: VS face-offs, verdict chips ("BLOCKED IT" vs "WELCOMED IT"), and the shape "the order of events, with the real number" ("Google paid $2.7B first.").

### 1.8 Bright headline, clean ground

- [OWNER] Cover standard point 6, from his own grid on 7 Nov: bright tiles with one big headline and one real thing beat the dark photo covers; no dark stock photo behind the headline.
- [SECONDARY] vidIQ found global "high contrast" styling slightly less common among the biggest breakouts (56% of all, 46% of the top 50) [S19]. (inference) The contrast that matters is the headline against its ground and the subject against its background; a saturated look across the whole frame adds little.
- **Rule:** headline in cream or ink at full contrast on ink or a flat v5 accent; the subject lit brightly enough to read at 130 px.

### 1.9 A fixed frame, a changing subject

- [REVEALED] The channels with the most stable results keep one frame and change only the subject: Cleo Abram (face left, 1 to 3 lime words), Wendover (mark top-left, block text bottom-left), Half as Interesting, Athletic Interest. On Instagram, Cleo Abram and Colin and Samir have the most consistent series look and the strongest long-run Reels [S13].
- [OWNER] Floor 46: instantly recognisable as makeyourmindup; floor 283: everything on a measured grid.
- **Rule:** three families, one grid, one wordmark position, one type system. Vary the subject, the family and the photo; never the frame.

### 1.10 Each surface gets its own drawing

- [OWNER] Floor 137: a separate cover for each real crop; floor 143: a wide and a vertical thumbnail with every pack.
- [HOUSE RULE, corpus] The Reel grid crop and the full-screen viewer are different deliverables; never force one design to do both.
- [OFFICIAL] YouTube replaces a 16:9 custom thumbnail on a vertical video with an auto-generated 4:5 one on home, explore and subscriptions [S15]. So a Short needs its own 9:16 cover.

---

## 2. The channels studied

**Method [REVEALED].** YouTube Data API through the Control Center gateway, 26 Nov 2026: each channel's latest 50 uploads; long-form means over 180 seconds; uploads from 19 Nov onwards excluded as too young; outlier score = views divided by the median views of the channel's ranked long-form videos. Thumbnails were pulled from YouTube's image CDN and read on contact sheets, including a phone-size (168 px) sheet. Instagram: two Apify runs of `apify/instagram-post-scraper` (USD 0.5083 in total), about 24 recent posts per account, likes plus comments as the public proxy. No logins, no contact.

**Caveats.** Cleo Abram and Business Insider had only 4 ranked videos, Colin and Samir 8 and Vox 9 (a 10-day window), so their rankings are weak. Long windows (Modern MBA, Athletic Interest, Adam Neely, about 3 years) favour older videos. Format confounds some scores (podcasts vs explainers at Tifo, Vox and Colin and Samir; launch weeks at MKBHD; news at Bloomberg). Thumbnails seen today may have been swapped after publication.

| Channel | Subs | Long-form median | Median as % of subs | Top outlier (score) | What the top thumbnail does |
|---|---|---|---|---|---|
| Colin and Samir (creators) | 1.64M | 168K | 10% | The New King of Podcasts (4.28) | Guest's face large, a 6-word pull-quote that does not repeat the title |
| Cleo Abram (tech, science) | 9.07M | 2.75M | 30% | The Sun Is Weirder Than You Think (3.73) | Her face left, wide-eyed to camera, "NOT BURNING" in lime against a red sun |
| Johnny Harris (explainers) | 8.03M | 3.82M | 48% | The Modern Middle East, Explained (2.13) | Face right, unsmiling, to camera; red palette, map |
| Vox (explainers) | 12.7M | 96K | 1% | Creatine, debunked (13.73) | Greyscale anatomical arm, "MUSCLE & MIND", no face |
| Wendover (business of logistics) | 4.92M | 1.26M | 26% | How the Trucking Industry Got So Terrible (3.15) | Same truck 1970 vs 2025, two numbers, no face |
| Half as Interesting | 2.95M | 401K | 14% | Why Almost Every Airline Has Sued This One Website (6.48) | Seat map, "$324" vs "$116", one word: "FRAUD?" |
| Bloomberg Originals (business) | 5.24M | 653K | 12% | The Rise and Reckoning of Jensen Huang (10.02) | Wide two-shot, small figures, serif "The Huang Affair" (news-driven; weak at phone size) |
| Rick Beato (music) | 5.93M | 631K | 11% | Steel Beans: How The F*ck Does He Do This? (3.54) | Two faces, one word "HOW?", a drums/guitar/vocals checklist |
| ColdFusion (tech, AI) | 5.27M | 954K | 18% | The NVIDIA Scandal Goes Deeper than You Think (3.04) | A famous executive's face close-up, worried; 3-word verdict |
| Marques Brownlee (tech) | 21.5M | 6.26M | 29% | iPhone 18 Pro/Duo Impressions: Mogged (4.53) | One phone fills the frame, no text |
| Business Insider (business) | 10.6M | 642K | 6% | Inside Sysco (2.66) | Food trays, series tag, no face (4 videos only) |
| Modern MBA (business) | 853K | 433K | 51% | Why Crumbl Cookies Can't Survive (5.32) | The branded product in hand, "the economics of" label |
| Tifo Football (sport) | 1.83M | 137K | 7% | How football finally fixed its ranking problem (3.90) | Illustrated table, 2006 vs 2026 |
| Athletic Interest (sport business) | 789K | 342K | 43% | Why EA Killed FIFA (7.68) | Two famous faces, one distressed, FIFA mark, orange ground |
| Adam Neely (music) | 1.83M | 399K | 22% | Is Laufey jazz? (5.11) | A famous musician between jazz legends, no text, no host |

**Instagram accounts studied [REVEALED, Apify]:** @morningbrew, @businessinsider, @cnbcmakeit (in place of the dormant @thehustle, last post 1 Apr 2025), @therundownai, @theneurondaily, @colinandsamir, @cleoabram, @tunecore (music business; the requested @musicbusinessworldwide and @hypebot returned "Profile does not exist"), @frontofficesports. Carousels beat Reels on likes plus comments at only 2 of 6 comparable accounts (Business Insider, CNBC Make It). The Rundown's best carousel ("Google just filed a patent for a 24/7 AI-generated TV channel") ran 20x its carousel median on an unchanged template. About a third of top posts led with a number ($1T, $150K, $43.9B).

**Lessons closest to our beat (music, AI, money):**
- ColdFusion's "AI Band Gets Caught Then Hires Real Humans" sat at 0.24x: an unknown face and a 3-line label. Its Nvidia, Microsoft and OpenAI covers, with famous faces, led [S7]. (inference) An AI-music story needs a named, known party on the cover.
- Adam Neely's "Suno, AI Music, and the Bad Future" ran 2.96x with a symbolic image (a red treble clef forming "AI"), no text and no host [S9]. (inference) A witty symbolic scene can carry an AI-music story, which supports the image family.
- Tifo's "How much does it cost to sack a manager?" ran 2.83x: money plus a known ritual [S12].

---

## 3. Where Krish's rules and outside research disagree (his rules win)

| Topic | Outside evidence | Krish's rule (wins) | How this playbook applies it |
|---|---|---|---|
| Logo count | Our data: Wendover's hotel-brand collage sat at the median (1.00x) while single-subject covers led; fewer things read faster | Floor 7/108 said "every related company's logo"; the cover standard narrows it to at most three, only for companies the headline or picture names | At most 3 logos, named ones only. The rest live on carousel slide 2 and inside the piece |
| Verdict chips vs "no badges" | Contrast devices help (1.7) | `TITLES.md` rule 8: each named company gets one verdict chip; cover standard point 4: no badges or proof tags | Chips are allowed as part of the logo row because they carry the claim words. Proof tags ("THE COURT FILING", "SOURCE") never. **Krish to confirm** |
| Faces on the brand Instagram | vidIQ: faces on 80% of top-50 breakouts | Ruling 17 Nov: Receipt (face-free) on @makeyourmind.up, the Facebook Page, the Substack cover and share card; face-led on his own accounts; YouTube tested | The face family never appears on brand accounts until the 4-week test reports |
| Dark cinematic scenes | Our IMAGERY draft (25 Nov) asks for low-key, dark photoreal scenes falling to ink | Cover standard point 6: bright and high-contrast over dark and muddy | Scenes keep the house grade but the subject must be brightly keyed and the headline sits on flat ink or an accent at full contrast. **IMAGERY.md should be updated to say so** |
| Small circular headshot | (no outside support either way) | Ruling 17 Nov: never a small circle | The live site covers (headshot in a coloured ring) are superseded for new work |
| Famous third-party faces | Strong outlier driver (ColdFusion, Athletic Interest, Bloomberg) | Floors 207/245: only public domain, CC0 or stock with source recorded; no press-site photos; IMAGERY rule 3: generated people never resemble a real person | Use the named product's real logo or real document as the recognisable thing. A real person appears only in a properly licensed, credited photo |
| Word count | vidIQ median 5 words where text exists | Headline at most 7 words; thumbnail words often under 4 | Beside a title: at most 4. Alone: at most 7 |
| Parent vs product marks | (none) | Floors 10/88/96: the product's own mark, never the parent's | Claude gets the Claude mark, not Anthropic's "A\"; Siri gets the Siri mark, not the Apple logo. The live covers that use "A\" for Claude and the Apple logo for Siri break this |
| Wordmark on carousels | Corpus: brand subtle, never a watermark | v5: covers and thumbnails carry the V4 wordmark under the headline; floors 59/60/218: on carousels, subtly in a bottom corner | V4 under the headline on covers and thumbnails; carousel slides use the bottom corner. **Krish to confirm slide 1** |
| Series colour | (none) | v5 lock retired day colours and series badges; the cover standard keeps a quiet series label and a "series colour" ground | Series label in DM Mono, at most 4% of cover height. Face-led ground uses one v5 accent (coral, butter, lilac or mint). **Krish to confirm which accent means which series** |

---

## 4. The three families

### Shared rules (all families)

- **Parts.** The headline plus at most three parts: one picture, up to three logos (one logo row), the series label. The wordmark is mandatory (floor 65) and sits outside this count, except on the Substack post cover, which carries none. [OWNER]
- **No mark on Substack post covers.** Ruling (Krish, 2026-12-03): Substack post covers carry no wordmark; the publication header above the grid is the one mark. Every Substack post image sits in a grid under the publication's own header, so a mark on each tile repeats it. YouTube, the tall covers and the carousel keep theirs.
- **Type.** Anton capitals for the headline, one word may take an accent colour; DM Mono for chips, the series label and credits; Fraunces never on a cover headline. [OWNER, v5]
- **Wordmark.** V4 (one line) directly under the headline, sharing its left edge, on ink only. The D icon never sits beside a headline. [OWNER, v5]
- **Logos.** Real, unaltered, cropped from a real document, equal visible size (floors 287/288), below the headline and smaller than it. Never inside tacky boxes (floor 160).
- **No overlaps.** Nothing crosses the headline, the face or the wordmark (floors 69, 247, 254).
- **Words.** Krish's shapes only (`TITLES.md`); the live words are always his pick from two or three options (cover standard point 8).

### 4A. Headshot (face-led)

**When.** Default on Krish's own accounts (TikTok @therealkrisho, X @TheRealKrisho, LinkedIn, Threads, Substack Notes). On YouTube, one arm of the Receipt vs face-led test on every long video. Best for pieces where his take is the product: the 5 Whys explainers, opinion, how-tos he demonstrates. Never on @makeyourmind.up, the Facebook Page, the Substack cover or the share card. [OWNER]

**Composition, 16:9 (1280 x 720 design units; export 3840 x 2160).**

| Zone | Box (x, y in px at 1280 x 720) | Content |
|---|---|---|
| Ink panel | x 0 to 700, full height | Headline and wordmark (the wordmark lives on ink only) |
| Accent block | x 700 to 1280, full height | One flat v5 accent with grain |
| Headline | x 56 to 660, y 64 to 470 | Anton, 1 to 2 lines, cap height at least 150 px for up to 4 words |
| Wordmark V4 | under the headline, left edge x 56 | About 28 px tall (about 4% of height) |
| Face | crown at about y 40, chin at about y 430, centred near x 990 | Cutout, head and shoulders; covers about a third of the frame |
| Logo row (optional) | x 56 to 660, y 540 to 640 | 1 or 2 logos with chips |
| Duration badge keep-out | x 1080 to 1280, y 630 to 720 | Shoulders only; no text, logo or face feature |

**What the face does.**
- A plain, approved headshot cutout, rotated across pieces (floors 101, 126); never a small circle; never covered (floor 254).
- One natural emotion that matches the claim: sceptical for a doubtful claim, amused for a dry-wit story, concerned for a money risk. No gurning (vidIQ: exaggerated faces on about 5% of breakouts [S19]).
- Gaze: towards the headline or logo when the cover's job is the named thing; to camera when the headline is a direct question to the reader (1.6).

**Words.** Up to 4 on YouTube beside the title; up to 7 on TikTok, X, LinkedIn and Threads covers where no title shows.

### 4B. Logo covers (the Receipt, verdict rows and VS face-offs)

**When.** Default on the brand accounts and the Substack cover and share card; one arm of every YouTube test. Best for stories about what named companies did: deals, lawsuits, launches, payouts, comparisons, and how-tos with named tools. [OWNER]

**Variants.**
1. **Receipt:** headline, one real document or screenshot with a thin glowing edge in a v5 accent, up to 3 logos. The document is the picture.
2. **Verdict rows:** headline, then up to 3 rows of [real logo] + [one chip of 1 to 2 words saying what it did]: PAYS, PAID, SUING; BLOCKED IT, WELCOMED IT. Chips are DM Mono, ink on an accent block, equal width. [OWNER, `TITLES.md` rule 8]
3. **VS face-off:** two product marks at identical visible size and identical badge treatment (floors 80, 282, 287), a small "VS" between, headline above. The marks are the products' own (floor 10).

**Composition, 16:9 (1280 x 720).**

| Zone | Box | Content |
|---|---|---|
| Headline | x 56 to 700, y 56 to 400 | Anton, up to 4 words beside a YouTube title, 2 lines max |
| Wordmark V4 | under the headline, left edge x 56 | About 28 px |
| Logo or verdict rows | x 56 to 700, y 450 to 640 | Up to 3 rows, logos 48 to 56 px tall, equal visible size |
| Picture (document or screenshot) | x 720 to 1224, y 56 to 600 | Real, cropped, glowing edge, may tilt up to 3 degrees |
| Duration badge keep-out | x 1080 to 1280, y 630 to 720 | Empty ground |

**How many logos.** Only companies the headline or picture names, at most 3 (cover standard point 3). A VS face-off has exactly 2. A one-company story has 1, and the document carries the rest.

### 4C. Image covers (story scene or credited photo)

**When.** Hero 5 Whys pieces where the idea is abstract ("Why did pop songs get shorter?"), every carousel's first card (floors 163 and 179: a real-world image on the cover), and Reels covers on the brand account when no document tells the story. Reported events use a credited real photograph; generated scenes illustrate ideas only (IMAGERY rule 8). [OWNER]

**The scene.** One photoreal moment that acts out the headline with dry wit: a cat leaning into a radio mic, a session singer holding a crocodile puppet up to the microphone. One subject, large (at least 40% of the frame), brightly keyed even inside the house grade, one v5 accent in the scene. No text, logos or readable screens inside the generated image; real logos and screenshots are layered on top, unaltered (IMAGERY rules 2, 5). Fictional adults only; Krish appears only through his approved headshots (IMAGERY rule 3).

**Composition, 9:16 cover (1080 x 1920; export 2160 x 3840 for Shorts).**

| Zone | Box (px at 1080 x 1920) | Content |
|---|---|---|
| Scene subject | x 90 to 990, y 300 to 1000 | The one moment, in the upper part |
| Headline | x 90 to 960, y 960 to 1300, on the ink burn | Anton, 2 to 3 lines, up to 7 words, cap height at least 110 px |
| Wordmark V4 | under the headline, same left edge | About 60 px tall |
| Logo row (optional) | x 90 to 960, y 1300 to 1380 | Up to 3 logos, only if named |
| Outside the cover box | y 0 to 300 and y 1380 to 1920 | Ground and scene only |

**Credits.** A real photo carries its credit in DM Mono at 18 to 22 px on 1080 width, inside the box, and its source is recorded (floors 207, 245). Each generated image's prompt, model, date, style and cost go on the piece's record (IMAGERY rule 9).

---

## 5. Per-surface specs

| Surface | Canvas and export | Crop and keep-out | Words | Family default | Evidence |
|---|---|---|---|---|---|
| YouTube long-form thumbnail | 16:9; design 1280 x 720, export 3840 x 2160; JPG or PNG; up to 50 MB; minimum width 640 | Keep the bottom-right corner (about x 1080 to 1280, y 630 to 720 at 1280 width) clear: the duration badge sits there. Test at 168 px and full mobile width | Up to 4, not the title | Receipt vs face-led test | [OFFICIAL] specs [S15]; corner [HOUSE RULE, corpus] |
| YouTube Shorts cover | 9:16; design 1080 x 1920, export 2160 x 3840; minimum height 640; uploaded in desktop Studio | Home, explore and subscriptions may show a 4:5 crop; keep everything important inside y 300 to 1380 (inference: assumes a centred crop) | Up to 7 | Receipt or image; face-led on the test arm | [OFFICIAL] [S15]; corpus says confirm Shorts thumbnail upload per account |
| Instagram Reel cover | 1080 x 1920 | Profile grid shows a centred 3:4 crop (about y 240 to 1680) [SECONDARY]; the cover box y 300 to 1380 also keeps the logo row out of the caption zone [OWNER]. Set the grid crop separately when uploading | Up to 7 | Receipt or image (brand account) | Corpus [HOUSE RULE]; grid change [S26]; cover standard point 7 |
| Instagram and Facebook carousel slide 1 | 4:5, 1080 x 1350; every slide the same ratio | The 3:4 grid crop trims about 34 px from each side; keep text at least 80 px from the sides; wordmark subtle in a bottom corner | Up to 7 on slide 1 | Image (a real-world picture) | Corpus [HOUSE RULE]; floors 59, 163; [S26] |
| Carousel slide 2 | 1080 x 1350 | Must make sense alone: Instagram often re-shows an unswiped carousel from its second piece | One idea | Evidence slide: the logo row and document | [OFFICIAL, Mosseri via S25] |
| TikTok cover | 1080 x 1920; chosen before posting (most guides say it cannot be changed after) | Grid crops to about 3:4 [SECONDARY]; same box as the Reel cover | Up to 7 | Face-led on @therealkrisho | [OFFICIAL] cover is the preview "in places like your profile or search results" [S27]; crop [S28] |
| Facebook Reel / Page | 1080 x 1920 (Reel) or 1080 x 1350 (feed) | Cross-posts do not keep Instagram's cover crop; set the cover natively | Up to 7 | Receipt | Corpus 9.3 |
| Substack post cover | 1456 x 1048 (14:10) | Homepage auto-crops; keep the headline and logos inside the central 80% | Up to 7 | Receipt | [SECONDARY, Substack FAQ] [S29] |
| Share card (LinkedIn, Facebook, X, Substack link) | 1200 x 630 PNG | Facebook: 1.91:1, at least 1200 x 630, under 8 MB [OFFICIAL S30]. LinkedIn: at least 1200 x 627, 1.91:1, under 5 MB [OFFICIAL S31]. X large card is about 2:1, so 15 px may go top and bottom. Keep the headline inside x 160 to 1040, y 48 to 582 | Up to 7 | Receipt (brand) or face-led (his LinkedIn, X) | X has shown link cards without the article headline since Oct 2023, so the words must be in the image [SECONDARY S32] |

**Every posted video carries its designed cover** on every post and repost, never an auto-picked frame (ruling 15 Nov). A route that can only take a frame time must have the cover built into the cut's final frames with `cover_offset_ms` set. [OWNER]

---

## 6. The title plus thumbnail pairing rule

1. **The title names; the thumbnail judges.** The title carries the searchable name and the full claim; the thumbnail carries the shortest version of the claim, the verdict or the question (`TITLES.md` rule 7; corpus 7).
2. **At most one shared word,** and only the name. "Why did pop songs get shorter?" with "30 SECONDS." shares none.
3. **The picture proves the title's noun.** If the title names Spotify, the thumbnail shows the Spotify mark or Spotify's own document.
4. **No pronoun stands in for a name** on either line ("They Faked AI Use" was rejected; `title_check.py` refuses it). [OWNER]
5. **The promise is paid in the first 10 seconds.** YouTube's test picks the winner on watch time [S14], and its clickbait enforcement removes videos that do not deliver [S16].
6. **Pairs from his shapes:**

| Title (full, named) | Thumbnail words | Shape |
|---|---|---|
| Why did pop songs get shorter? | 30 SECONDS. | Thumbnail words |
| New Claude. New ChatGPT. Does it even matter? | ANOTHER CLAUDE? | Repetition, then the question |
| Warner sued Suno. Now it takes a cut. | WHO GETS PAID? | Statement, then the twist |
| Meta's Muse AI, reviewed. | MUSE'S REAL RIVAL: SIRI. | A reveal that flips the fight |

---

## 7. A/B testing routine (YouTube "Test and compare")

**What the tool does [OFFICIAL, S14].** Up to three titles, thumbnails or both; desktop YouTube Studio with advanced features; not Shorts, scheduled lives or Premieres before they end; the winner is chosen on **watch time, not click-through rate**; tests should finish within two weeks; outcomes are Winner, Performed same or Inconclusive (the first upload then stays). Changing a variant mid-test stops it. If any thumbnail is below 720p, all are downscaled to 480p.

**Our routine.**
1. **Every long video, at upload:** arm A = Receipt, arm B = face-led (ruling 17 Nov). Optional arm C = image family on the hero 5 Whys pieces. All three ship at full 3840 x 2160. [OWNER]
2. **One variable per test.** Same title for all arms during the four-week thumbnail test; title tests come afterwards (YouTube also tests titles; mixing both blurs the read). [HOUSE RULE]
3. **Make arms clearly different.** YouTube's own tip: similar variants prolong tests [S14].
4. **Never touch a running test.** Wait for its verdict or 14 days.
5. **Growth logs** per video: arms, outcome, watch-time share per arm, the video's overall impressions click-through rate from YouTube Analytics, topic, family, and whether a famous named entity was on the cover. Click-through rate is reported alongside because the tool decides on watch time. [OWNER: Growth reports click rate]
6. **After four weeks** Krish decides the YouTube default from the log. YouTube suggests testing older videos first to limit risk [S14]; his ruling to test every long video wins.
7. **Instagram and TikTok** have no native cover A/B, so their read is the grid mock (cover standard point 8) plus sends per reach and likes per reach, which Instagram names among its top ranking signals [S24].

---

## 8. Pre-publish checklist

Run on every cover before Krish sees it; failures go back to the designer.

**Words**
- [ ] Headline in one of his shapes, at most 7 words (at most 4 on a YouTube thumbnail).
- [ ] Literally true as written; any superlative verified or turned into a question.
- [ ] Names the real thing as people search it; no "they", "it" or "this" in place of a name; no insider shorthand; nothing that singles out a country.
- [ ] Thumbnail words differ from the title (at most one shared word, the name).
- [ ] Two or three options, each in a mock of his grid beside the last five posts.

**Parts**
- [ ] The headline is the largest thing; at most three parts beside it.
- [ ] Logos only for companies the headline or picture names; at most 3; the product's own mark; equal visible size; unaltered.
- [ ] No proof tags or badges; chips only in a verdict row.
- [ ] V4 wordmark present, under the headline, on ink; never the D beside a headline. The Substack post cover has none.
- [ ] Series label at most 4% of height, DM Mono.

**Picture**
- [ ] One dominant subject; scene acts out this headline; no generic AI imagery.
- [ ] Generated image: no text, logos or readable screens inside it; prompt and model recorded.
- [ ] Real photo: licence and credit recorded (public domain, CC0, Pexels or Unsplash).
- [ ] Face-led: approved cutout, about a third of the frame, never a small circle, not reused from the last cover, unobstructed; gaze matches the job.
- [ ] Bright subject, headline at full contrast; no dark stock photo behind the words.

**Geometry**
- [ ] Legible at 130 px and 168 px wide.
- [ ] YouTube: bottom-right badge corner empty.
- [ ] 9:16 covers: everything important inside x 90 to 990, y 300 to 1380; checked against the 3:4 grid crop and the account row with `channel_safe.py --shape cover_tall`.
- [ ] Carousel slide 1 at 1080 x 1350, text 80 px from the sides; slide 2 makes sense alone.
- [ ] Share card inside x 160 to 1040, y 48 to 582; words in the image.
- [ ] Nothing overlaps the headline, face or wordmark; all elements on the measured grid (alignment check passes).

**Publishing**
- [ ] Every channel's manifest entry carries `cover: {asset, sha256, cover_offset_ms}`.
- [ ] YouTube long video: test arms uploaded at 3840 x 2160; test started.
- [ ] Native preview checked in the app before approval (corpus 11).

---

## 9. Worked examples

All headlines are review samples in his shapes. The live words are his pick. Facts in brackets are slots the producer fills from the piece and verifies.

### 1. Monday 5 Whys: "Why did pop songs get shorter?"
**Facts.** Spotify counts a stream once a track plays for at least 30 seconds [S17]. A study of top-10 hits from 1986 to 2015 found intros fell from over 20 seconds to about 5, but the same author's test on Spotify data found no evidence for the attention-economy explanation [S18]. So causal lines such as "So intros shrank" fail his rule 2 unless the piece proves the cause; the question and binary shapes are safe.
- **YouTube arm A (Receipt):** title "Why did pop songs get shorter?". Left: "30 SECONDS." in cream Anton, "30" in mint, cap height 170 px; V4 under it. Right: the real Spotify for Artists "How your streams are counted" page, cropped to the 30-second line, mint glowing edge, tilted 2 degrees. One logo row: Spotify mark + chip "COUNTS AT 0:30". Badge corner empty.
- **YouTube arm B (face-led):** same words on the ink panel; Krish's cutout on butter at right, sceptical half-smile, eyes towards "30 SECONDS.".
- **Arm C (image):** a photoreal cat leaning into a vintage radio mic in a dim studio, its paw on the fader, a wall clock behind at the half-minute; mint on-air lamp as the one accent. Words "30 SECONDS.".
- **Instagram Reel cover (brand):** the cat scene in the upper box, "SKIP THE INTRO OR LOSE THE STREAM?" (7 words, big binary) on the burn, Spotify mark below, V4 under the headline.
- **Carousel slide 1:** the same scene at 4:5; slide 2 is the Spotify document alone with its line circled.

### 2. Saturday good-news roundup
- **Shape:** the order of events, with the real number: "[Company] paid [artists] [real figure] first."
- **Instagram (Receipt, verdict rows):** headline in cream; three rows, each [real logo] + chip "PAID", "WON" or "BACKED" in mint (the good-news accent). No document; the rows are the picture. Series label "the good news" at 4% height.
- **His LinkedIn share card (face-led):** cutout on mint, smiling, eyes towards the words; the week's strongest item in the same shape, "[COMPANY] PAID ARTISTS FIRST." (5 words), with that one company's logo; 1200 x 630.

### 3. How-to with ChatGPT and Claude
- **Shape:** the big binary: "ChatGPT or Claude for your press release?" (7 words).
- **YouTube (VS face-off):** ChatGPT's mark and Claude's own mark (never Anthropic's "A\"), equal visible size, identical badges, a small "VS"; headline above in two lines; below each badge a chip from the piece's own test: "[FASTER]", "[WARMER]".
- **Face-led arm:** Krish looking at the Claude badge, eyebrows slightly raised; "WHICH WRITES IT?" (3 words).
- **Carousel slide 1:** a real-world scene (a musician's desk at night, laptop closed, a gig poster pinned above); the two logos layered on top. Slide 2: the two real screenshots side by side with the prompt quoted in mint.

### 4. 5 Whys on AI music
- **Shape:** the big binary, his own line: "AI music or human music?"
- **Image family:** a session singer in a booth holding a crocodile puppet up to the microphone while the puppet "sings"; a coral studio lamp as the accent. No logos: the headline names no company (cover standard point 3).
- **YouTube arm:** words "WHO'S SINGING?" (2 words; the title carries the binary).

### 5. "A fan's AI song. Who gets paid?" (his line)
- **Brand Instagram and YouTube arm A (verdict rows):** headline cream, "WHO GETS PAID?" in butter; rows: Suno "PAYS", Warner "PAID", Universal "SUING", taken from his live cover and the piece's facts. Three logos, equal size.
- **TikTok @therealkrisho (face-led):** cutout over a third of the frame on coral, eyes towards the rows; rows cut to two if they will not fit inside y 300 to 1380.

### 6. Sport business: sacking managers
- **Shape:** the order of events, with the real number: "[Club] paid £[X]m to sack [manager]." Tifo's "How much does it cost to sack a manager?" ran 2.83x its median [S12].
- **Image family (credited photo):** an empty dugout seat with a club coat on it, from a CC0 or Unsplash photo with credit recorded; the club's real crest only because the headline names the club.
- **YouTube words:** "£[X]M TO LEAVE." with the crest.

### 7. Off-day Short: a new Claude model
- **Shape:** repetition, then the question: "Another Claude?" (2 words).
- **Shorts cover (Receipt):** "ANOTHER CLAUDE?" huge in cream, Claude's own mark below with chip "[MODEL NAME]", V4 under the headline; 2160 x 3840.
- **TikTok (face-led):** the same words; Krish to camera, mild disbelief; lilac ground.

### 8. Saturday weekly edition (Substack)
- **Shape:** what happens next, for you: "What will AI cost next?" (his line).
- **Substack cover 1456 x 1048 (Receipt):** headline; three verdict rows (Gemini, ChatGPT, Claude marks, each the product's own) with the week's real price chips; V4 under the headline.
- **X share card 1200 x 630:** the same words inside x 160 to 1040, because X shows no headline under the card.

### 9. Carousel: "Spotify's royalty statement, taken apart."
- **Shape:** taken apart (says the format, names the thing).
- **Slide 1:** operating-table style: a real printed Spotify for Artists document laid on teal cloth under a surgical lamp (the document is a real file layered on top of the generated table, never generated). Headline in the lower 40%; Spotify mark under it; wordmark subtle in the bottom corner.
- **Slide 2:** the one line that matters, enlarged and circled, readable alone.

### 10. VS face-off: "Muse's real rival: Siri." (his line)
- **Receipt VS:** Meta's Muse mark and the Siri mark (never the Apple logo), equal size, identical badges; chips "DOES MOST" and "MOST PRIVATE" from his live cover, if the piece still supports them.
- **YouTube words:** "REAL RIVAL: SIRI."

### 11. Fixing an old cover to the standard: "Disney is eating the scraps of bankrupt Character.AI." (his line)
- **Before (live):** a "THE COURT FILING, 13 OCT" proof tag, four marks in a strip, series pill at the top.
- **After (Receipt):** headline leads; the real court filing on the right with a coral glowing edge; logos only for Disney and Character.AI (named) plus Google if the picture names it; no proof tag; series label in DM Mono at 4% height; V4 under the headline.

---

## 10. Decisions for Krish

1. Verdict chips inside a logo row: allowed under "no badges"? (This playbook says yes.)
2. Which v5 accent is each series' ground on face-led covers?
3. Carousel slide 1: V4 under the headline (cover rule) or the bottom-corner mark (carousel floors)?
4. Update `IMAGERY.md` so scenes are brightly keyed under the cover standard's "bright over dark and muddy"?
5. Retire the "A\" mark for Claude and the Apple logo for Siri on covers in favour of the products' own marks (floors 10, 88, 96)?

---

## 11. Sources

**Revealed data (26 Nov 2026, YouTube Data API; views as of that date)**
- S1 Half as Interesting, "Why Almost Every Airline Has Sued This One Website", https://www.youtube.com/watch?v=7Tu8ZIbfLis ; "Why Rolex Won't Sell You...", https://www.youtube.com/watch?v=ENkbkzeCYYM ; bottom: https://www.youtube.com/watch?v=OGjBA4kv89U
- S2 Half as Interesting channel, https://www.youtube.com/@halfasinteresting
- S3 Athletic Interest, "Why EA Killed FIFA", https://www.youtube.com/watch?v=JxLFlEzVYjo ; "Why Harvard Studied This Footballer", https://www.youtube.com/watch?v=GsX9vhJLA-M ; bottom: https://www.youtube.com/watch?v=nHng0p5L5cs
- S4 Modern MBA, "Why Crumbl Cookies Can't Survive", https://www.youtube.com/watch?v=Ha2oNXDZuSg ; bottom: https://www.youtube.com/watch?v=vJi0SzEws9s
- S5 Bloomberg Originals, "The Rise and Reckoning of Jensen Huang", https://www.youtube.com/watch?v=JW5s9Md4U2U ; bottom: https://www.youtube.com/watch?v=GoO3yVhSbNA
- S6 Marques Brownlee, "iPhone 18 Pro/Duo Impressions: Mogged", https://www.youtube.com/watch?v=Od6M0AXpcxQ
- S7 ColdFusion, "The NVIDIA Scandal Goes Deeper than You Think", https://www.youtube.com/watch?v=PptRrzYY61w ; "AI Band Gets Caught Then Hires Real Humans", https://www.youtube.com/watch?v=g4Gb6viwsnQ
- S8 Cleo Abram, "The Sun Is Weirder Than You Think", https://www.youtube.com/watch?v=eNkxTjirY-Q
- S9 Adam Neely, "Is Laufey jazz?", https://www.youtube.com/watch?v=68zOvCLwcL8 ; channel https://www.youtube.com/@adamneely
- S10 Rick Beato, "Steel Beans: How The F*ck Does He Do This?", https://www.youtube.com/watch?v=8fdDHfk-DfE
- S11 Wendover Productions, "How the Trucking Industry Got So Terrible", https://www.youtube.com/watch?v=yIZRffLA294 ; bottom: https://www.youtube.com/watch?v=8JqxcibEnjg
- S12 Tifo Football, "How football finally fixed its ranking problem", https://www.youtube.com/watch?v=1qNn8gHJ0Yg ; "How much does it cost to sack a manager?", https://www.youtube.com/watch?v=DQyJUP_BDJo
- S13 Other channels: Colin and Samir https://www.youtube.com/watch?v=seWlwD8-5hg ; Johnny Harris https://www.youtube.com/watch?v=bLOEhycMG78 ; Vox https://www.youtube.com/watch?v=uK_1UiwTANw ; Business Insider https://www.youtube.com/watch?v=gYREryQlCJA . Instagram: Apify `apify/instagram-post-scraper` runs 3tUSg3Gjh9PlzJVoA and VuFx5NvlbAjpCC89m.

**Platforms**
- S14 YouTube Help, "A/B test titles & thumbnails" (Test and compare), https://support.google.com/youtube/answer/13861714 (read 26 Nov 2026)
- S15 YouTube Help, "Add video thumbnails", https://support.google.com/youtube/answer/72431 (read 26 Nov 2026)
- S16 YouTube India blog, "Strengthening enforcement against egregious clickbait on YouTube", 18 Dec 2024, https://blog.google/intl/en-in/products/platforms/strengthening-enforcement-against-egregious-clickbait-on-youtube/
- S17 Spotify for Artists, "How your streams are counted", https://support.spotify.com/artists/article/how-we-count-streams/
- S24 Social Media Today, "Instagram shares algorithm insights" (Mosseri: watch time, likes and sends), 22 Jan 2025, https://www.socialmediatoday.com/news/instagram-shares-algorithm-2025/738034/ ; Instagram, "Instagram Ranking Explained", 31 May 2023, https://about.instagram.com/blog/announcements/instagram-ranking-explained
- S25 Social Media Today, "IG chief recommends posting carousels" (second chance from the next piece of media), 17 Oct 2024, https://www.socialmediatoday.com/news/ig-chief-recommends-posting-carousels-to-improve-reach/730232/
- S26 PetaPixel, "Instagram swaps square profile grids for rectangles", 23 Jan 2025, https://petapixel.com/2025/01/23/instagram-swaps-square-profile-grids-for-rectangles/ ; Kapwing (3:4), https://www.kapwing.com/resources/instagrams-new-grid-layout-size-and-dimensions-2025/
- S27 TikTok Support, "Editing, posting and deleting", https://support.tiktok.com/en/using-tiktok/creating-videos/editing-posting-and-deleting
- S28 Kapwing, "How to change TikTok thumbnail", https://www.kapwing.com/resources/how-to-change-tiktok-thumbnail/
- S29 Substack Image Size FAQ, https://frequentlyaskedquestions.substack.com/p/substack-image-size-faq-the-definitive
- S30 Meta for Developers, "Images in link shares", https://developers.facebook.com/docs/sharing/webmasters/images/
- S31 LinkedIn Help, "Make your website shareable on LinkedIn", https://www.linkedin.com/help/linkedin/answer/46687
- S32 TechCrunch, "X cuts headlines from link previews", 5 Oct 2023, https://techcrunch.com/2023/10/05/x-cuts-headlines-from-link-previews-as-musk-wants-users-posting-directly-on-the-platform ; brief return and removal, 3 Jan 2024, https://techcrunch.com/2024/01/03/x-briefly-brought-back-headlines-to-link-previews-but-theyre-gone-again/

**Research and practitioner studies**
- S18 Léveillé Gauvin, "Drawing listener attention in popular music", Musicae Scientiae (2017), summarised by Ohio State University, https://news.osu.edu/has-music-streaming-killed-the-instrumental-intro/
- S19 vidIQ, "YouTube thumbnail study" (500 breakouts, June 2026), https://vidiq.com/research/youtube-thumbnail-study/
- S20 Search Engine Journal on 1of10's 300,000-video study, 22 Dec 2025, https://www.searchenginejournal.com/do-faces-help-youtube-thumbnails-heres-what-the-data-says/563944/
- S21 Buffer, Instagram reach and engagement analysis (Reels 1.36x carousel reach; carousels 1.12x Reel engagement), 23 Oct 2024, https://buffer.com/resources/instagram-reach-engagement-analysis/ ; Socialinsider engagement report (updated 3 Nov 2026), https://www.socialinsider.io/social-media-benchmarks/instagram-engagement-report
- S22 Loewenstein, "The psychology of curiosity: a review and reinterpretation", Psychological Bulletin 116(1), 1994, https://doi.org/10.1037/0033-2909.116.1.75
- S23 Sajjacholapunt and Ball, "The influence of banner advertisements on attention and memory: human faces with averted gaze can enhance advertising effectiveness", Frontiers in Psychology 5:166, 2014, https://doi.org/10.3389/fpsyg.2014.00166

**Internal**
- `TITLES.md` (his title shapes, 26 Nov 2026); content-engine `docs/production/COVER-STANDARD.md` (approved 9 Nov 2026; rulings 15 and 17 Nov); `FLOOR.md`; `BRIEF.md`; `BRIEF-2.md`; `IMAGERY.md`; `C:\Users\krish\Downloads\social_media_visual_video_best_practices_2026.md` (platform corpus, checked 12 Nov 2026); live covers at home.makeyourmindup.ai (20 posts read 26 Nov 2026).

</details>
