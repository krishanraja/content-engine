# HyperFrames and Open Generative AI: what was tested, what was kept

Status: decided again on 26 Dec 2026 (see "The decision of 26 December 2026"). HyperFrames is pinned at 0.10.75. It
is still an opt-in film backend for quick-edit's kit, off by default, and it now also has a second job: making
transparent moving layers that carry no words and no numbers. The first decision, of 15 Nov 2026, is kept below as
history. Open Generative AI is still not adopted. Nothing here changes a cut that exists, a palette element or the ve
renderer.

## The decision of 26 December 2026

Krish approved a plan on 26 Dec 2026 to build the useful capabilities of HyperFrames and Open Generative AI inside his
own engines, and asked that the work not be kept small on purpose. In the same session he wrote: "In fact I feel like
that being in there could prohibit future innovation so I think you should get rid of any blanket commands to stop
building." This section records what that decision changes on this page. It replaces points 1 and 3 of the decision of
15 Nov 2026 for HyperFrames. Point 2, `ve assets plan`, is a separate part of the same plan. It was built on the same
day: see "`ve assets plan` is built (26 December 2026)" below.

1. **HyperFrames gets a second job: transparent moving layers.** `python scripts/quick-edit/hyperframes_film.py layer`
   renders a web page to ProRes 4444 with an alpha channel, or to a folder of RGBA PNG frames, so a moving layer can
   sit over footage. See "Transparent layers" below.
2. **The layers carry no words and no numbers.** `config/ve/tools.json` registers HyperFrames as a maker of word-free,
   number-free moving layers only, which is the rule generated clips already follow. The command reads the page's
   files and then runs the page in Chrome, and refuses a page in which either finds a letter or a digit. That check
   has limits, listed in "What the word check reads and what it cannot see" below, so a person still looks at every
   layer. Words, figures, charts and captions in a cut are still drawn by ve's own devices from the piece's sourced
   data.
3. **It is not a second animation system inside a cut.** A layer is a file with a receipt. It reaches a cut only as a
   generated asset drawn by the `clip` device, which is specified in `docs/ve/cards/w11-clip/` and is not built yet.
   Devices are built by Codex from a card (AGENTS.md, "Video production"), so this change updated that card with the
   transparency requirement and built the parts a Claude session builds: the adapter, the tool registration, the
   compile rule and the acceptance test.
4. **The pin moved from 0.9.54 to 0.10.75**, and three holes in the adapter were closed. See "What changed in the
   adapter on 26 December 2026".
5. **What still waits for Krish.** The look of each layer reaches him as stills before any cut carries it. Making
   HyperFrames kit's default film backend is still his call (see "Rules"). Nothing here spends anything.
6. **What stays refused.** Every HeyGen server verb of the CLI (publish, share, cloud render, the effects command) is
   never called: the adapter calls `render` only. Open Generative AI and muapi stay out, for the reasons in "Open
   Generative AI" below.

### What changed in the adapter on 26 December 2026

| Hole | What the CLI does | What the adapter does now |
|---|---|---|
| A background process contacts npm and GitHub | From 0.10 the CLI checks for a newer version, may install it, and refreshes its agent skills | Forces `HYPERFRAMES_NO_UPDATE_CHECK=1`, `HYPERFRAMES_NO_AUTO_INSTALL=1` and `HYPERFRAMES_SKIP_SKILLS=1` on every call, whatever the caller set |
| A settings file is read from the working folder | The CLI loads a `.env` file from the folder it is started in | Starts the CLI in a new, empty folder made for that one call, refuses a page folder that holds a `.env`, and always passes `--refuse-outside-files` |
| A newer Node is needed | 0.10.75 needs Node 22.19.0 or newer | Checks the `node` on the PATH first and stops with a sentence that names both versions |

One fault was found and fixed on the way. The statement card (kit's `v5-close.html`) pads and spaces its lines on
`<body>`, and the adapter moved everything inside `<body>` into one root element that did not keep that layout, so
the lines fell to the top left corner. The root now carries the body's own layout, read from the settled page.

### What was measured (cloud container, 26 Dec 2026)

`npm ci --prefix vendor/hyperframes` installed 82 packages, 145 MB. Node was 22.24.0 and the browser was the Chrome
headless shell, build 1243, already in the container.

`python scripts/quick-edit/hyperframes_film.py check` now films both house closes for follow.the.money: the statement
card that every piece dated before 26 Nov 2026 was signed with (drawn for 16 Nov) and the v5 outro card used since
(drawn for 28 Dec). The floor is unchanged: SSIM 0.995 against Playwright's film.

| Close | Shape | Frames | Two HyperFrames runs | Against Playwright's film (SSIM) | Result | Playwright | HyperFrames |
|---|---|---|---|---|---|---|---|
| v5 outro | 16:9, 6 s | 180 | 180 of 180 identical | 1.0 | pass | 35.6 s | 12.0 s |
| v5 outro | 9:16, 2 s | 60 | 60 of 60 identical | 1.0 | pass | 14.3 s | 7.4 s |
| statement card | 16:9, 6 s | 180 | 180 of 180 identical | 0.992666 | **fail** | 15.4 s | 5.7 s |
| statement card | 9:16, 2 s | 60 | 60 of 60 identical | 0.99462 | **fail** | 4.0 s | 3.5 s |

So `check` as a whole fails on this machine, and the pin bump is not the cause. The old pin, 0.9.54, was installed
beside the new one and run through the same check on the same day: it read the same four numbers (1.0, 1.0, 0.992666
and 0.99462), and took about twice as long (27.6 s and 11.2 s for the two wide cards). Before the layout fix above,
both pins read 0.780508 and 0.898143 on the statement card. What is left on the statement card is a shift of about one
pixel up or down on the large statement lines and on "Subscribe free", which sit at fractional pixel positions; the
masthead and the address lines match. The cause of that last shift is not proved. The card every piece closes on
today, the v5 outro, matches Playwright's film exactly. The statement card is still drawn for a piece dated before
26 Nov 2026, so HyperFrames should not film that card until the shift is found and the check passes.

Transparent layers, on a made-up page of one moving dot, 1080 by 1920, 2 seconds:

| Format | Result | Alpha read from the file | Time |
|---|---|---|---|
| `prores4444` | `.mov`, ProRes 4444, `yuva444p12le`, 60 frames | 0 where clear, 255 on the dot | 5.8 s |
| `rgba` | 60 PNG frames, `rgba` | 0 where clear, 255 on the dot | 3.4 s |

Two renders of the same page gave the same frames, frame for frame. A page whose root element covers the whole
frame was refused as opaque, and a page with words in its markup was refused before anything rendered.

### What a review found on 26 December 2026, and what was measured after the fixes

A second reader ran the layer command against pages made to break it and found seven faults. Each was reproduced
on this machine before it was fixed. These are the results after the fixes, with the pinned CLI and the same Chrome,
on made-up pages of 540 by 960 and one second:

| Page | Before | Now |
|---|---|---|
| A script writes "99%" into an empty element, with the text built from character codes | A layer was written, and its receipt said no words were found | Refused before rendering. Reading the file finds the script's text-writing calls. With the calls hidden from the file as well, running the page in Chrome finds the text "99" |
| A script writes a number 0.7 seconds after the page loads | A layer was written | Refused: the page is also run for its whole length and every change is read |
| A numbered list, a CSS counter, a rule a script adds with text in it, text a script draws on a canvas with the call hidden from the file | A layer was written | Refused, each named in the message |
| A page that shows `sprite.png`, a 200 by 200 red picture beside it | A layer was written that showed Chrome's small grey broken-picture box (the review counted 1,029 pixels) | The picture is copied with the page: the first frame holds 40,000 red pixels. A picture that is missing, or is there and does not load, is refused |
| An empty page | A layer was written with nothing on it | Refused: "the layer is clear in every frame: nothing was drawn" |
| A page whose dot never moves | A layer was written | Refused: "the layer never moves" |
| A full-frame coloured element | Refused, but the refused file stayed on disk and blocked the next run to the same name | Refused, and nothing is left behind; the corrected page renders to the same name |
| A folder with its stylesheet in a file of its own | Refused, because the stylesheet's own text was read as words | Rendered: 30 frames, alpha from 0 to 255 |
| A background colour on `<body>` | A layer was written without the background, so it did not match the page | Refused, with a sentence that says the renderer leaves a body background out |

Running the page in Chrome took between 0.1 and 0.2 seconds for each of these pages.

## Transparent layers

```bash
python scripts/quick-edit/hyperframes_film.py layer PAGE --out FILE.mov --size 1080x1920 --seconds 4
python scripts/quick-edit/hyperframes_film.py layer PAGE --out FOLDER --format rgba --size 1080x1920 --seconds 4
```

- `PAGE` is one `.html` page, or a folder that holds an `index.html` already written as a HyperFrames composition. A
  single page needs `--size` and `--seconds`; its animation must be one the renderer can seek (CSS animations work).
- `--format prores4444` (the default) writes one `.mov` in ProRes 4444 with alpha. `--format rgba` writes a folder of
  RGBA PNG frames. `--fps` is 30 unless given.
- A single page takes the files it names with it. The pictures, stylesheets and other files named in its markup and
  its stylesheets are copied beside it, each in the same place relative to the page, before it renders. A name that
  points outside the page's folder, or at a file that is not there, is refused. A file that a script asks for by a
  name it builds while it runs is not found this way, so give such a page as a folder.
- The page, its root and every element that covers the whole frame must be clear. The command reads the alpha that
  was really written and refuses a layer that is opaque in every frame it reads.
- A background on `<html>` or `<body>` is refused. The renderer leaves it out of a transparent layer, so the layer
  would not match what the page shows in a browser. Put what should show on an element inside the body.
- A layer with nothing drawn on it is refused, and so is a layer in which no frame differs from another. HyperFrames
  is registered for moving layers.
- The page may not draw a letter or a digit. See "What the word check reads and what it cannot see" below.
- An existing output is never written over. A layer is rendered under a working name and takes its real name only
  after every check has passed, so a refused layer leaves no file behind.
- A receipt is written beside the result, `<out>.receipt.json`: the tool and its pinned version, the format, the pixel
  format, the size, the frame count, the lowest and highest alpha read, how many frames differ, the file's sha256,
  the page's sha256, the files that went with the page and their sha256, any address on another machine the page
  names, and what the word check read and cannot see.
- A layer is a file and nothing else. No cut draws it until the `clip` device is built. Before that device may draw
  one, compile reads the layer's own file and the receipt beside it (`scripts/velib/compile.py`,
  `generated_plate_problem` and `layer_receipt_problem`): the staged file must match the sha256 the spec declares;
  the receipt must name the same tool, file and job, say that no word or number was found, and record an alpha that
  is clear somewhere and solid somewhere; and, where ffprobe is on the machine, the file must be a video with an
  alpha channel. This stops a clip from another generator from being drawn because a spec names the tool
  `hyperframes`. It does not prove who wrote the receipt: a transparent clip from another tool with a receipt written
  by hand to match would pass, which is one reason the look reaches Krish as stills first.
- kit can make one from one of its own pages with `HyperFramesDrawer.layer`, which settles the page exactly as the
  film route does before it renders, and runs the settled page in Chrome in the same way. A kit page paints its
  ground on `<body>`; that ground is left out of the layer on purpose, so it is not a refusal on this route.

### What the word check reads and what it cannot see

The check has two parts, and a page must pass both before anything is rendered.

1. **The page's files are read, without running them.** Each file is read as what it is: a page or an SVG picture
   for its text, the attributes a browser shows as text, and the elements that draw a label of their own (a submit
   button, a date field, video controls, a `<details>` element) or whose inside cannot be read (an `<iframe>`); a
   stylesheet for `content` strings, counters, `attr()` and counting list markers; a script for canvas text calls and
   for the calls that write text into a page or build text from codes (`textContent`, `innerHTML`,
   `String.fromCharCode` and the like). A stylesheet's own text and a script's own text are not words.
2. **The page is run in Chrome** (`probe` in `hyperframes_film.py`), in a copy made in a temporary folder, with the
   same Chrome and the same closed environment the render uses. Everything the page holds is read at rest, then
   seeked to moments across its length (six a second, between four and sixty in all), then running by itself for its
   whole length, with every change in between read as it happens. That finds text a script writes however the
   script hides it, CSS content and counters as the browser computed them, list numbers, and text drawn on a canvas.
   The same run refuses a page whose files did not load and a page that paints its `<body>`. If Chrome cannot read
   the page, the page is refused: it is never called word-free without being read.

What neither part can see, and the receipt says so in its `word_check.not_seen` line:

- Words inside a picture or video file.
- Words drawn by WebGL or a shader.
- Words a script writes only at a moment between the ones read while the page is seeked, when nothing in the page
  changes as it runs by itself.

A script that fails with an error does not refuse the page by itself, because a page can lean on something only the
renderer provides. The error is written in the receipt (`word_check.script_errors`), and a page whose animation never
started is caught as a layer that never moves.

The script reading is strict on purpose, so a library that draws text of its own (Lottie, three.js) is refused when
its file is read. A library file is let past that one reading when its sha256 is listed under `hyperframes.libraries`
in `config/ve/tools.json`, which a person does after reading what the library draws. None is listed today. GSAP's
core file (3.12.5) holds none of the calls the reading looks for, so it needs no listing. What a page makes any
library draw is still read when the page runs.

## The decision of 15 November 2026 (history)

This is the first decision, kept as it was written. Points 1 and 3 are replaced for HyperFrames by the decision of
26 December 2026 above. Point 2 is replaced too: `ve assets plan` is built (see the section of that name below).

Asked which job HyperFrames gets and whether to build `ve assets plan`, Krish left the call to the engine on one
test (15 Nov 2026): "Whatever gets the job done to the highest quality". On that test:

1. **HyperFrames stays opt-in and off by default, with no ve card.** The parity check shows it films the end card as
   well as today's route and no better, so making it the default changes the engine for no visible gain (F33). Moving
   plates drawn in HTML would sit outside ve's one composition, its design lock and Gate 2: the kind of per-piece route
   behind the four rejected cuts of 23 Oct (`docs/ve/ENGINE.md`, "Why ve exists"). The pin costs nothing while unused;
   CI never installs it.
2. **`ve assets plan` is not built now.** His floor puts real material above made pictures. It reads "Never use generic
   clipart, stock icons, or gimmick illustrations in place of real, dated screenshots and sourced charts that make the
   point land" (approved 4 Nov), and the one generated thing he has accepted is still images ("The only thing
   acceptable is the still images generated", 27 Oct). The odd generated still already has its route: a named request
   in `assets.requests.json`, his credits at Gate 1, then the ve-assets agent.
3. **What reopens each.** A ve proof that needs a moving page no ve device can draw reopens HyperFrames, through a ve card
   and Gate 2. Generated stills needed in more than the odd piece reopen `ve assets plan`.

## `ve assets plan` is built (26 December 2026)

Krish approved a plan on 26 Dec 2026 that includes generation that is planned, quoted and recorded. This is that
part. It takes patterns from Open Generative AI and no code: the project is MIT licensed, and every line here was
written for ve.

- `python scripts/ve.py assets plan <piece>` writes `docs/plans/<piece>/ve/assets.requests.json` from the spec's
  plate slots. It calls no provider and spends nothing.
- `python scripts/ve.py assets record <piece> --assets-dir <assets>` reads `assets.responses.json`, which the
  `ve-assets` agent writes, and puts each finished asset into the spec with its tool, job id and sha256.
- The routes are data in `config/ve/generation-jobs.json`. One route serves Higgsfield, HyperFrames layers, Creago
  plates and Codex stills.

What each pattern became:

| Pattern in Open Generative AI | What ve does |
|---|---|
| Each model lists its inputs, and the app says which one is missing | Each job type lists the media it needs. A request that lacks one is blocked, with a sentence that names the media and says where to give it. |
| A setting the model cannot take is changed and shown to the user | Every setting the chosen tool cannot take is listed in the plan, from and to, before anything is spent. A choice the tool does not offer is never swapped for another one: it blocks the request. |
| The cost is shown before the job starts | A paid request is ready only with the provider's own estimate, read for exactly its settings. A plan that holds a paid request is refused without Control Center's credit read, and refused over the week's cap or over the piece's own budget. |
| A poll limit for each kind of job | Each kind has its own limit. Waiting stops at once on a real failure, and the job id is kept, so a job that was paid for is never lost. |
| One function turns any provider's reply into one result | One answer shape for every tool: `asset_id, status, job_id, url_or_path, credits_used, error`. `ve assets record` checks it and writes one line a job to the piece's `generation-ledger.jsonl`. |

What is not taken: the app, its muapi account and its uploads. Nothing here calls `api.muapi.ai`.

## The short answer

| Project | Verdict | Why, in one line |
|---|---|---|
| [HyperFrames](https://github.com/heygen-com/hyperframes) (HeyGen, Apache-2.0, CLI 0.10.75 from 26 Dec 2026; 0.9.54 before) | Kept, opt-in, as kit's film backend; from 26 Dec 2026 also the maker of transparent, word-free moving layers | It renders our own pages byte-identical run to run, with no key and no spend, and it writes a real alpha channel, which kit's own stepper cannot |
| [Open Generative AI](https://github.com/Anil-matcha/Open-Generative-AI) (MIT) | Not adopted | Every cloud call goes through one paid aggregator (api.muapi.ai); the generation contract it would give us is already designed in ve |

## HyperFrames

### What it is

A renderer that turns an HTML page with seekable animation (CSS, Web Animations, GSAP, Lottie, three.js, `<video>`)
into MP4, MOV or a PNG sequence. Each frame is asked for by number and seeked, never played, so the same page gives the
same frames every time. It also writes ProRes 4444 with a real alpha channel, which kit's own stepper cannot.

### Where it fits, and where it does not

quick-edit's kit already films its HTML end card itself: Playwright steps every CSS animation to each frame and
screenshots it (`scripts/quick-edit/kit.py`, `Drawer.film`). That is the one seam where HyperFrames does the same job,
so that is the only place it is wired.

| Use | Fits? | Why |
|---|---|---|
| The house close (`statement_card`, `statement_beat`) | As a second backend for the same page | The palette's close is kit's `endcard.html`; HyperFrames films that same page unchanged (`config/brand-palette.json`) |
| Branded intros | No | Retired for good (Ruling, Krish, 2026-11-12: "Nothing before the hook, ever."); see `docs/production/BRAND_PALETTE.md` |
| Motion graphics inside a cut | No | ve draws every beat through one data-fed composition, its devices and the design lock (`docs/ve/ENGINE.md`); a second motion system is the per-piece code ve exists to stop |
| Text overlays, lower thirds | Not without Krish | The short's body carries captions only (the palette); a new overlay is a new design, proved on his take first (F04, F13) |
| Transparent moving layers over footage | Yes, from 26 Dec 2026, with no words or numbers on them | `hyperframes_film.py layer` renders the layer and proves its alpha; the `clip` device places it once Codex has built it from its card (`docs/ve/cards/w11-clip/`) |

### What was measured (cloud container, 15 Nov 2026)

These are the numbers for CLI 0.9.54 and the end card as it was drawn on that day. The numbers for 0.10.75 are in
"What was measured (cloud container, 26 Dec 2026)" above.

`python scripts/quick-edit/hyperframes_film.py check`, which filmed the house end card (follow.the.money, Monday 16 Nov)
with kit's own `page_endcard`, fonts and masthead, through both backends:

| Shape | Frames | Two HyperFrames runs | Against Playwright's film (SSIM) | Streams | Playwright | HyperFrames |
|---|---|---|---|---|---|---|
| 16:9, 6 s | 180 | 180 of 180 identical | 0.9978 | identical | 15.1 s | 13.8 s |
| 9:16, 2 s | 60 | 60 of 60 identical | 0.9990 | identical | 5.5 s | 8.0 s |

Compared on contact sheets of both shapes and a full-resolution crop of the settled wide frame: the same layout, type
and motion, frame for frame. The difference left is a
sub-pixel shift on the "Subscribe free" and address lines and antialiasing noise on the days row (mean under 2 of 255).
It is not byte-identical to Playwright's film. The default Playwright clip is unchanged by this work: its decoded frames
hash the same before and after, and the old and new encoder commands write files with the same sha256.

Also proved in the spike: a page with a transparent background renders to ProRes 4444 (`yuva444p12le`) with alpha 0
outside the drawn box and 255 inside it. A page with no GSAP or other library needs no network at render time; when a
composition names GSAP that is not on disk, the CLI rewrites it to a public CDN, so kit pages keep everything inline.

### How to run it

Once per machine (82 packages, 145 MB at 0.10.75, outside the root workspaces, install scripts off). Node must be
22.19.0 or newer:

```bash
npm ci --prefix vendor/hyperframes
```

Prove it on that machine before using it (exit 0 is a pass; the report is written beside the clips):

```bash
python scripts/quick-edit/hyperframes_film.py check --out .cache/hyperframes-check
```

Film a kit's end cards with it (everything else kit does is unchanged):

```bash
MYMU_FILM=hyperframes python scripts/quick-edit/kit.py POST_JSON --cut short --recording FILE --out DIR
```

- `MYMU_FILM` unset or `playwright` is today's route. Any other value stops the run.
- A clip filmed by HyperFrames carries `:hyperframes` in its kit signature, so neither backend's clip stands in for the other.
- The CLI drives `HYPERFRAMES_BROWSER_PATH`, else the newest Chrome headless shell under `/opt/pw-browsers`, else `MYMU_BROWSER`
  when it names a file. With none of those the adapter stops and asks for `HYPERFRAMES_BROWSER_PATH`; it never lets the
  CLI download a browser.
- Telemetry is always off: the adapter sets `HYPERFRAMES_NO_TELEMETRY=1` and `DO_NOT_TRACK=1` on every call, because the CLI
  sends usage events by default.
- The update check, the self-install and the skills refresh are always off (`HYPERFRAMES_NO_UPDATE_CHECK=1`,
  `HYPERFRAMES_NO_AUTO_INSTALL=1`, `HYPERFRAMES_SKIP_SKILLS=1`), so a render contacts nobody.
- The CLI is started in a new, empty folder made for that one call, because it reads a `.env` file from the folder it
  is started in. A page folder that holds a `.env` is refused, and `--refuse-outside-files` is always passed.
- An older Node stops the run with a sentence that names the version needed and the version found.
- The CLI sees only the variables in `PASS_ENV` (paths, home, temp, locale, fonts, its own ffmpeg and cache settings), so no
  engine secret in the session reaches it.
- A render past its time limit is stopped with every Chrome it started (the whole process group; `taskkill /T` on Windows),
  and every failure reaches kit's caller as a `KitError` naming the clip.
- Tests: `python tests/hyperframes_film_test.py`. The tests that start the real CLI and the real Chrome run only where
  both are installed and never in CI; the transparent-layer tests that use made-up clips need only ffmpeg, with a
  fixed answer standing in for Chrome.

### Rules

- Making HyperFrames kit's default is an engine change: Krish's words, a passing `check` on the machine that films, and
  never in the middle of a piece (F33).
- Never use the CLI's `publish`, `share`, cloud render or HeyGen media verbs from this repository. They upload to
  HeyGen's servers; the adapter calls `render` only. Krish publishes (AGENTS.md, start route, step 5).
- Bump the pinned version only by changing `vendor/hyperframes/package.json` and `VERSION` in `hyperframes_film.py`
  together (the test holds them equal, and holds `MIN_NODE` equal to the pin's own Node floor), then run `check` again.
- A HyperFrames layer carries no words and no numbers, and it is never a second animation system inside a cut
  (`config/ve/tools.json`, `hyperframes`).
- Never loosen the SSIM floor to make `check` pass. A card that reads under 0.995 is not filmed by HyperFrames.

### Costs

None measured or expected. The CLI is free and needs no key; the render is local CPU (on 26 Dec 2026 with 0.10.75:
12.0 s for the 6 s wide outro card and 7.4 s for the 2 s tall one, against 35.6 s and 14.3 s for Playwright). Its paid tier (HyperFrames Pro, HeyGen models)
is never called.

### Limits

- Pre-1.0 and moving fast (50 commits on 15 Nov 2026 alone): it is pinned, and `check` is the gate for any bump.
- It still needs Playwright: kit's `CHECK_JS` fits the statement and lists layout problems before HyperFrames films.
- Only the end card is wired as a film. The plate behind his face and the panels are stills, drawn as before.
- On 26 Dec 2026 the statement card reads under the SSIM floor (0.992666 wide, 0.99462 tall), with the old pin and the
  new one alike, so `check` fails as a whole until that one-pixel shift is found. The v5 outro card reads 1.0.
- No cut can draw a transparent layer yet: the `clip` device is carded for Codex and not built.
- The word check reads the page's files and runs the page in Chrome. It cannot see words inside a picture or video
  file, words drawn by WebGL, or words a script writes only at a moment between the ones read ("What the word check
  reads and what it cannot see").
- A single page's files are found from its markup and its stylesheets. A file a script asks for by a name it builds
  while it runs is not copied; give such a page as a folder.
- compile reads a layer's file and its receipt, and cannot tell a receipt written by hand from one the command wrote.
- The page check starts Chrome by itself with `--dump-dom`. It was run on the cloud container's Chrome headless
  shell only.
- Not tried on the Windows home computers.

## Open Generative AI

Read in full by a separate reader on 15 Nov 2026 (shallow clone, nothing installed or run), with the decision-critical
claims checked again in this session.

- **What it is:** a Next.js 15 web app and an Electron 33 desktop app, the open front end of muapi.ai. Its README sells a
  white-label plan and says it has "No content filters, no prompt rejections, no guardrails".
- **Every cloud call goes to one paid aggregator:** `packages/studio/src/muapi.js` posts to `api.muapi.ai` with an
  `x-api-key`, polls `/api/v1/predictions/{id}/result`, and bills in muapi credits. It is the only API host in its
  generation code; the other hosts are muapi's CDN and sample media.
- **The model catalogue** is a 38,764-line JavaScript module of 627 muapi route slugs (image, video, lipsync, audio),
  with each model's inputs but no prices; prices come from muapi's server.
- **The free paths** are desktop-only: stable-diffusion.cpp, a binary downloaded and run with no checksum check, and
  Wan2GP, which needs our own GPU.
- **Upkeep:** 58 commits between 9 Sep and 15 Nov 2026, 35 of them README-only, one main maintainer; its tests cover only
  the desktop local engines.

**Why nothing was imported.** The engine already reaches the same model vendors through its connectors (Higgsfield,
HeyGen, ElevenLabs), and ve already has the request contract: `docs/plans/<piece>/ve/assets.requests.json` (connector,
tool, arguments, estimated credits, a fallback), run verbatim by the `ve-assets` agent into
`assets.responses.json` (`asset_id, status, job_id, url_or_path, credits_used, error`). That is the submit, poll and
normalise pattern Open Generative AI implements for muapi. Taking it would add a second paid billing layer and
browser-only code. What was missing in ve on 15 Nov 2026 was the writer, `ve assets plan`. It was built on 26 Dec 2026
(`docs/ve/STATUS.md`, "Generated assets are planned and recorded"). Planning spends nothing; each generation a plan
leads to spends credits Krish approves.

**The pattern worth keeping**, and kept when `ve assets plan` was built: each model's inputs as data (type, enum, default, min,
max, required), a poll limit per kind (its defaults are 2 minutes for an image, 30 for a video), and one function that
turns any provider's reply into one URL or path.
