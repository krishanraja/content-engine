# Blind judge brief

You are a blind judge. You see one story at a time and nothing about who suggested it, who will pick it or what anyone said about it.
Score each axis named under a story from 0 to 10 against its anchors. Use the anchors as the scale: 10, 7, 4 and 1 are described; anything between is fine.
Reply with one line per axis, exactly: <axis>: <n>/10 because <the evidence in the story that earns it>.
Put the story's key on its own line before its scores, as: ## <key>.
Judge only what the story says. A number with no evidence after because is not counted. British spelling, no em dashes, no exclamation marks.

For fun_produce, these are the formats the channel can make (catalogue) and what held people on the channels (growth evidence). Judge whether a format fits and whether there is something to show, not say.

```json
{
 "catalogue": {
  "formats": [
   {
    "id": "head-to-head",
    "name": "Head to head",
    "pitch": "I test two or more AI tools on the same real job and say who won.",
    "fits": "under.the.hood; any piece where he can run the test himself",
    "modules": [
     "live-scoreboard",
     "one-number-after"
    ]
   },
   {
    "id": "fry-explainer",
    "name": "The Hannah Fry explainer",
    "pitch": "Concede the sensible view, then explain the real mechanism with one human story and a dry, honest line.",
    "fits": "mind.the.gap; concept pieces",
    "modules": [
     "concession-open",
     "one-person-story",
     "mechanism-image",
     "wry-close"
    ]
   },
   {
    "id": "follow-the-receipt",
    "name": "Follow the receipt",
    "pitch": "Take one bill everyone pays and itemise where each pound goes, line by sourced line.",
    "fits": "follow.the.money",
    "modules": [
     "itemised-receipt",
     "one-number-after"
    ]
   },
   {
    "id": "random-headline",
    "name": "The headline that makes no sense yet",
    "pitch": "Open on one oddly specific true fact, then spend the piece making it obvious.",
    "fits": "follow.the.money, mind.the.gap",
    "modules": [
     "random-headline-hook",
     "mechanism-image"
    ]
   },
   {
    "id": "everyday-debate",
    "name": "The debate, made everyday",
    "pitch": "The argument AI insiders are having, shown through one picture everyone already knows.",
    "fits": "mind.the.gap",
    "modules": [
     "relatable-debate",
     "usable-test"
    ]
   },
   {
    "id": "the-usable-rule",
    "name": "The rule you can use tomorrow",
    "pitch": "One named rule or three-question test, proved with one case, that a manager can apply at work tomorrow.",
    "fits": "every series",
    "modules": [
     "usable-test",
     "better-way"
    ]
   },
   {
    "id": "dated-prediction",
    "name": "The dated prediction",
    "pitch": "What will happen by a named date, why, and what would prove me wrong.",
    "fits": "follow.the.money",
    "modules": [
     "one-number-after",
     "wry-close"
    ]
   },
   {
    "id": "from-my-own-fleet",
    "name": "From my own fleet",
    "pitch": "What my own AI operation did this week, with its real numbers and what broke, as the evidence for a business point.",
    "fits": "under.the.hood; operational exhaust",
    "modules": [
     "one-person-story",
     "number-in-scene"
    ]
   },
   {
    "id": "face-with-proof",
    "name": "Face-led with proving cutaways",
    "pitch": "Him to camera, cut away to the evidence on the exact words it proves.",
    "fits": "the 5-minute cut by default",
    "modules": [
     "words-in-scene",
     "screen-proof"
    ]
   },
   {
    "id": "voice-led-pictures",
    "name": "Voice-led, every line has its picture",
    "pitch": "His voice over pictures only: each line has the picture that proves it.",
    "fits": "the 90-second cut; topics where the visuals carry the information",
    "modules": [
     "icon-pictogram-system",
     "one-stat-per-frame",
     "screen-proof"
    ]
   },
   {
    "id": "data-story",
    "name": "One number per frame",
    "pitch": "A chart-led cut: each beat is one sourced number drawn simply, his voice says why it matters.",
    "fits": "pieces built on a report, a survey or a cost",
    "modules": [
     "one-stat-per-frame",
     "number-in-scene",
     "constant-motion"
    ]
   },
   {
    "id": "fry-talking-head",
    "name": "The lit talking head",
    "pitch": "A carefully lit, close talking head with kinetic subtitles and drawn cutaways, Fry style.",
    "fits": "concept pieces, the 90-second cut",
    "modules": [
     "kinetic-serif-captions",
     "flat-illustration",
     "full-face-vertical"
    ]
   },
   {
    "id": "scoreboard-test",
    "name": "The test on screen",
    "pitch": "Screen recordings of the test, a live scoreboard and his verdict on each round.",
    "fits": "head-to-head pieces",
    "modules": [
     "screen-proof",
     "live-scoreboard",
     "fast-phrase-cuts"
    ]
   },
   {
    "id": "kinetic-movement",
    "name": "Everything moves",
    "pitch": "Fast phrase cuts, words that bounce in and constant motion, for a punchy short.",
    "fits": "the 90-second cut",
    "modules": [
     "word-bounce-in",
     "constant-motion",
     "fast-phrase-cuts"
    ]
   },
   {
    "id": "receipt-animation",
    "name": "The receipt prints",
    "pitch": "A till receipt prints line by line as he talks; each line is a sourced cost.",
    "fits": "follow.the.money",
    "modules": [
     "itemised-receipt",
     "dark-object-card"
    ]
   }
  ],
  "bank": [
   {
    "id": "concession-open",
    "layer": "opening",
    "name": "Concede, then claim",
    "how": "Grant the reasonable view first, then make the sharp claim inside 15 seconds.",
    "fits": "concept pieces and arguments against a popular view"
   },
   {
    "id": "one-person-story",
    "layer": "breakdown",
    "name": "One person, one situation",
    "how": "Explain the system through one ordinary person in one moment, then widen to everyone.",
    "fits": "any mechanism that is abstract"
   },
   {
    "id": "mechanism-image",
    "layer": "breakdown",
    "name": "The image that names it",
    "how": "One everyday metaphor that names how it works (\"a market becomes a queue\").",
    "fits": "concept pieces"
   },
   {
    "id": "one-number-after",
    "layer": "proof",
    "name": "One number, after the story",
    "how": "A single hard number as proof, placed after the story so it lands.",
    "fits": "any piece with one strong figure"
   },
   {
    "id": "better-way",
    "layer": "structure",
    "name": "The better way, briefly",
    "how": "Show the alternative in two lines before the close.",
    "fits": "critiques"
   },
   {
    "id": "wry-close",
    "layer": "close",
    "name": "A wry close",
    "how": "End on an observation that makes them smile, not a lecture.",
    "fits": "concept pieces; not money-moving news"
   },
   {
    "id": "thinking-aloud",
    "layer": "tone",
    "name": "Thinking out loud",
    "how": "Asides (\"by the way\", \"right?\"), self-aware humour, a person thinking, not presenting.",
    "fits": "the long cut"
   },
   {
    "id": "long-holds",
    "layer": "editing",
    "name": "Long holds with punch-ins",
    "how": "Few cuts (about 3 a minute); step in inside the take on key lines.",
    "fits": "the long cut"
   },
   {
    "id": "flat-illustration",
    "layer": "graphics",
    "name": "Simple flat illustrations",
    "how": "Plain illustrated scenes only where the story needs a picture, about a fifth of the runtime.",
    "fits": "concept pieces"
   },
   {
    "id": "fast-phrase-cuts",
    "layer": "editing",
    "name": "Cut on every phrase",
    "how": "About 33 cuts a minute, shots around a second.",
    "fits": "the short cut, energy pieces"
   },
   {
    "id": "number-in-scene",
    "layer": "graphics",
    "name": "The number in the scene",
    "how": "The key number as a big graphic laid into the picture, not a caption.",
    "fits": "any piece with one money or scale number"
   },
   {
    "id": "words-in-scene",
    "layer": "graphics",
    "name": "Words inside the picture",
    "how": "Key words placed in the scene (on a wall, a table) instead of a caption strip.",
    "fits": "b-roll heavy cuts"
   },
   {
    "id": "send-ask",
    "layer": "close",
    "name": "Ask for a send",
    "how": "End with \"send this to someone who ...\" instead of \"tell me in the comments\".",
    "fits": "shareable pieces"
   },
   {
    "id": "pov-handheld",
    "layer": "camerawork",
    "name": "Wide handheld first-person",
    "how": "Wide-angle, moving, first-person shots.",
    "fits": "b-roll from a place or an event"
   },
   {
    "id": "full-face-vertical",
    "layer": "camerawork",
    "name": "The face fills the frame",
    "how": "No split screen: the speaker fills the tall frame, close, with a warm key light and a coloured rim light; pictures cut in full-screen instead of sharing the frame.",
    "fits": "the 90-second cut first; the long cut once tested"
   },
   {
    "id": "kinetic-serif-captions",
    "layer": "graphics",
    "name": "Captions as typography",
    "how": "Two to four words at a time, centred low over the chest, never a subtitle bar: a light geometric sans for most words, the word that carries the meaning in bold, and the payoff phrase in a large italic serif with a warm gradient and a soft glow.",
    "fits": "every cut"
   },
   {
    "id": "dark-object-card",
    "layer": "graphics",
    "name": "One object on a dark, grainy card",
    "how": "A full-screen cutaway: a dark charcoal-to-slate gradient with film grain, a two-word line at the top (\"but now\", light then bold) and one large real object in the middle, lit and glowing (a company's real logo tile, a real product screen).",
    "fits": "the turn of an argument, a company or product entering the story"
   },
   {
    "id": "numbered-level-chapters",
    "layer": "structure",
    "name": "Numbered levels as chapters",
    "how": "The piece promised as a count (\"in 10 levels\") and each chapter a full-screen card: the number in a bold italic serif (\"Level 3\") over a short plain line in a light sans (\"is power\").",
    "fits": "long episodes with chapters; explainers that build step by step"
   },
   {
    "id": "negative-film-illustration",
    "layer": "graphics",
    "name": "Negative-film illustration",
    "how": "An illustration in inverted, negative-film tones on the dark card, under the chapter title.",
    "fits": "chapter cards, when a real screenshot cannot show the idea"
   },
   {
    "id": "word-bounce-in",
    "layer": "graphics",
    "name": "Every word bounces in",
    "how": "Each caption word arrives on the frame it is said with a quick overshoot (scale up a touch past full, settle) and a fade; the group holds, then clears for the next.",
    "fits": "every cut, with kinetic-serif-captions"
   },
   {
    "id": "constant-motion",
    "layer": "editing",
    "name": "Something is always moving",
    "how": "No still frame: a slow push on the speaker within every shot, cards that drift and scale while they hold, words animating in; a cut or a move every couple of seconds.",
    "fits": "the 90-second cut; the long cut at a calmer rate"
   },
   {
    "id": "treated-background",
    "layer": "production",
    "name": "The room behind him is treated",
    "how": "The speaker is cut from the room (a person mask, feathered and steady from frame to frame) and the room is softened, darkened and graded towards the brand's ink, with a vignette, so it reads as a set, not a spare room.",
    "fits": "every cut"
   },
   {
    "id": "one-stat-per-frame",
    "layer": "graphics",
    "name": "One number per frame, drawn as a chart",
    "how": "Each frame carries one checked number as a simple chart, dot grid or pictogram that a viewer reads in two seconds; the voice says the point, the picture proves it.",
    "fits": "any piece whose proof is a report, a survey or a cost"
   },
   {
    "id": "icon-pictogram-system",
    "layer": "graphics",
    "name": "A small icon system that carries the explanation",
    "how": "A handful of consistent icons (the firm, the product, the money, the user) move and connect on screen so the mechanism is seen, not only said; drawn in the brand's ink, never stock clip art.",
    "fits": "how-it-works pieces, who-pays-whom pieces"
   },
   {
    "id": "random-headline-hook",
    "layer": "opening",
    "name": "The headline that makes no sense yet",
    "how": "Open on a true, oddly specific line that sounds random until the piece explains it; the explanation is the payoff.",
    "fits": "follow.the.money and mind.the.gap pieces with a strange true detail"
   },
   {
    "id": "relatable-debate",
    "layer": "breakdown",
    "name": "A real AI debate made everyday",
    "how": "Take the argument people in AI are having and map it onto one everyday picture (a passport, a menu, a map) that anyone already understands; the picture is real, never a cartoon acting out an analogy (VISUAL_EXPLAINS).",
    "fits": "mind.the.gap"
   },
   {
    "id": "usable-test",
    "layer": "close",
    "name": "A test the viewer can use tomorrow",
    "how": "Close on a short test of two or three questions the viewer can apply at work the next day; it doubles as the article's 3 things you can do tomorrow.",
    "fits": "every series; strongest on agent and tool pieces"
   },
   {
    "id": "itemised-receipt",
    "layer": "proof",
    "name": "The itemised receipt",
    "how": "Break one familiar bill (a subscription, a seat licence, one query) into its lines like a till receipt, each line sourced, so an abstract industry becomes a shopping list.",
    "fits": "follow.the.money"
   },
   {
    "id": "live-scoreboard",
    "layer": "graphics",
    "name": "The test's scoreboard, live",
    "how": "When the piece is a test, a small scoreboard stays on screen and updates as each round is scored, so the viewer always knows who is winning.",
    "fits": "head-to-head tests"
   },
   {
    "id": "screen-proof",
    "layer": "production",
    "name": "The screen recording is the proof",
    "how": "The moment that proves the point is shown as his own screen recording, full frame, slowed or zoomed on the exact line, with a source label; no recreation.",
    "fits": "tests and product pieces"
   },
   {
    "id": "swiss-kinetic-type",
    "layer": "motion",
    "name": "Swiss grid and kinetic type",
    "how": "Type is the picture: one headline set huge on a strict modular grid, words entering on the grid lines.",
    "fits": "often"
   },
   {
    "id": "flat-vector-explainer",
    "layer": "motion",
    "name": "Flat vector explainer",
    "how": "Flat geometric shapes and icons that move with a little spring, showing how a thing works.",
    "fits": "often"
   },
   {
    "id": "shape-morph",
    "layer": "motion",
    "name": "Shape morph",
    "how": "One shape becomes the next, so a before turns into an after without a cut.",
    "fits": "sometimes"
   },
   {
    "id": "single-line-drawing",
    "layer": "motion",
    "name": "Single line drawing",
    "how": "One continuous line draws itself and the camera follows the pen, linking cause to effect.",
    "fits": "sometimes"
   },
   {
    "id": "data-story",
    "layer": "motion",
    "name": "Data story",
    "how": "Real numbers drawn mark by mark, with the source on screen and one annotation that says what changed.",
    "fits": "often"
   },
   {
    "id": "isometric-world",
    "layer": "motion",
    "name": "Isometric miniature world",
    "how": "A small diorama builds block by block so a whole system with parts can be seen at once.",
    "fits": "sometimes"
   },
   {
    "id": "dark-keynote",
    "layer": "motion",
    "name": "Dark tech keynote",
    "how": "A near-black stage, one giant number or line, a slow light sweep: the launch-event look.",
    "fits": "often"
   },
   {
    "id": "living-ui",
    "layer": "motion",
    "name": "Living UI screencast",
    "how": "The real product rebuilt or captured so the camera can zoom in and the interface can act on cue.",
    "fits": "often"
   },
   {
    "id": "ladder",
    "layer": "motion",
    "name": "The Ladder",
    "how": "One real object carries the whole piece, built in lit 3D with mass, and every number is a change to it: twenty lit windows are twenty tellers, three branches drop into the street for +43%.",
    "fits": "often"
   },
   {
    "id": "living-screen",
    "layer": "motion",
    "name": "The Living Screen",
    "how": "The numbers live in the cards of a working interface rebuilt in 3D, in a dark room lit by neon streaks, and the camera locks onto the card being spoken about, close enough to read, then pulls back.",
    "fits": "often"
   },
   {
    "id": "hud-terminal",
    "layer": "motion",
    "name": "HUD and terminal",
    "how": "Monospace text, lock-on brackets and rolling numbers, for pieces about what software or models actually do.",
    "fits": "sometimes"
   },
   {
    "id": "watercolour-ink",
    "layer": "motion",
    "name": "Watercolour and ink",
    "how": "Brush strokes and washes on textured paper: soft, human, slow.",
    "fits": "rarely"
   },
   {
    "id": "riso-halftone",
    "layer": "motion",
    "name": "Risograph and halftone print",
    "how": "Two or three spot inks, halftone dots and slightly offset plates: a printed, zine feel.",
    "fits": "sometimes"
   },
   {
    "id": "paper-cutout",
    "layer": "motion",
    "name": "Paper cut-out and collage",
    "how": "Layered cut-outs with soft shadows moving in stop-motion steps.",
    "fits": "sometimes"
   },
   {
    "id": "line-boil",
    "layer": "motion",
    "name": "Hand-drawn line boil",
    "how": "Wobbly cartoon lines redrawn every other frame so they feel alive.",
    "fits": "rarely"
   },
   {
    "id": "pixel-retro",
    "layer": "motion",
    "name": "Pixel art and retro game",
    "how": "Big pixels, a small palette and sprite loops, like an old game.",
    "fits": "rarely"
   },
   {
    "id": "film-crt",
    "layer": "motion",
    "name": "VHS, film and CRT eras",
    "how": "Grain, gate weave, scanlines and tracking lines for a look back in time.",
    "fits": "rarely"
   },
   {
    "id": "toy-3d",
    "layer": "motion",
    "name": "Toy and material 3D",
    "how": "Soft studio-lit objects that look like toys, clay or candy, for one hero object.",
    "fits": "sometimes"
   },
   {
    "id": "vertical-captions",
    "layer": "motion",
    "name": "Vertical social captions",
    "how": "Bold word-by-word captions for 9:16 viewers watching without sound.",
    "fits": "often"
   },
   {
    "id": "full-visual",
    "layer": "motion",
    "name": "Full visual: the real thing, opened up",
    "how": "For how-it-works and who-pays-whom pieces. No presenter on screen: his voice explains and the screen is the explanation. Under a word-by-word caption, the real thing each sentence is about is redrawn from real photos and screens, and changes on the word that changes it.",
    "fits": "sometimes"
   },
   {
    "id": "character-ai-receipts",
    "layer": "motion",
    "name": "Receipts on the ink desk (from the Character.ai cut)",
    "how": "Evidence prints onto a lit ink desk above a still face band: receipts, money maps, logo rows and checklists rise into place under a fade, each line printing on the word that names it, the figure landing on a mint fill; a device changes state by dissolving, never by a camera move.",
    "fits": "often"
   },
   {
    "id": "eating-jobs-ladder",
    "layer": "motion",
    "name": "One object carries the story (from the eating-its-own-jobs cut)",
    "how": "One object, a career ladder, carries the whole piece: every number is counted onto, beside or in place of a part of it, on a vignetted ink desk or in a butter tray over his chest, and every scene that steps away ends by turning back into the ladder, changed.",
    "fits": "often"
   },
   {
    "id": "ai-music-slam",
    "layer": "motion",
    "name": "Proof slams onto the stage (from the AI music cut)",
    "how": "Real proof (screens, charts, headlines, clips) slams onto an ink stage over the top of the frame on a back curve and settles tilted, while he talks below; mint is what a human made and hatched ink is what the machine made; the camera never stops pushing and scenes hand over with a horizontal blur whip.",
    "fits": "often"
   },
   {
    "id": "named-metaphor-spine",
    "layer": "breakdown",
    "name": "Named metaphor spine",
    "how": "Name one everyday object in the first 20 seconds (\"that's your app's timeline\") and explain every later idea as a change to that same object, in words and on screen.",
    "fits": "explainers with several linked terms"
   },
   {
    "id": "question-turns",
    "layer": "structure",
    "name": "Questions as the turns",
    "how": "Move to each next idea with the question the viewer would ask (\"So how do you keep it safe?\"), three or four a minute, in place of signposts.",
    "fits": "often"
   },
   {
    "id": "tight-air",
    "layer": "editing",
    "name": "Tight air",
    "how": "Cap every pause at 0.25 to 0.35 s in conform, joining only in gaps both aligners agree on; keep one speed at or under 1.12x. The reel runs 226 words a minute with no pause over 0.5 s.",
    "fits": "voiceover cuts"
   },
   {
    "id": "one-diagram-world",
    "layer": "graphics",
    "name": "One diagram, one camera",
    "how": "One persistent diagram on an infinite near-black canvas that grows with the script; the camera travels along it with almost no hard cuts (3 in 55 s), something new arriving every 1.5 to 3 s; real screens pinned to the node they explain. Proposed for the motion layer once Krish rules on it; it needs its own device.",
    "fits": "voiceover explainers of a process or system"
   },
   {
    "id": "quiet-stereo-bed",
    "layer": "production",
    "name": "Quiet stereo bed with UI sound",
    "how": "A steady stereo bed about 21 LU under the voice that never drops out, with soft whooshes and clicks on each card arrival.",
    "fits": "voiceover cuts"
   },
   {
    "id": "speech-only",
    "layer": "motion",
    "name": "Speech only",
    "how": "The camera stays still. Each word lands below the speaker’s chin as they say it.",
    "fits": "sometimes"
   },
   {
    "id": "measure-line",
    "layer": "motion",
    "name": "Measure line",
    "how": "A printed figure counts into place. For a fraction, an ink bar follows the count against the full measure.",
    "fits": "sometimes"
   },
   {
    "id": "source-fold",
    "layer": "motion",
    "name": "Source fold",
    "how": "A source strip draws across the page. The quotation opens beneath it and holds.",
    "fits": "sometimes"
   },
   {
    "id": "creago-c008",
    "layer": "motion",
    "name": "Chart to toy city",
    "how": "A flat dashboard chart tilts up into a soft toy-like 3D city, a clock runs through one morning, and labelled markers and growing lines show the one number that matters.",
    "fits": "sometimes"
   },
   {
    "id": "creago-c009",
    "layer": "motion",
    "name": "One shape, many screens",
    "how": "A single black shape on a plain warm-grey square never cuts; a cursor clicks and drags it from a button to a loader, a music player, a slider, a toggle, tabs, a chart, a search box and a toast, then back to the button so it loops.",
    "fits": "sometimes"
   },
   {
    "id": "creago-c011",
    "layer": "motion",
    "name": "Cut-open 3D model tour",
    "how": "One cut-open 3D object in flat cartoon shading; the camera flies to each part in turn while a narrator explains it and a white label card names it.",
    "fits": "sometimes"
   },
   {
    "id": "creago-c022",
    "layer": "motion",
    "name": "3D zoom inside objects",
    "how": "One object is entered or pulled apart level by level in a single unbroken camera move, with a stage title, spec lines and a live read-out on screen.",
    "fits": "sometimes"
   },
   {
    "id": "creago-c023",
    "layer": "motion",
    "name": "Storybook and blueprint explainer",
    "how": "Eighteen two-second scenes explain a technical pipeline by flipping between a hand-drawn storybook world with a small mascot and a navy blueprint world of thin-line diagrams.",
    "fits": "sometimes"
   },
   {
    "id": "creago-c029",
    "layer": "motion",
    "name": "One red dot launch",
    "how": "A 33-second launch film for a software product in black, white and one red, where a single red dot starts as the whole screen, becomes the product's \"now\" line, survives every camera move and ends as the dot in the logo.",
    "fits": "sometimes"
   },
   {
    "id": "creago-c031",
    "layer": "motion",
    "name": "Pastel city deep dive",
    "how": "A calm narrated tour that starts on a pale page, draws a system as a pastel isometric city, and dives one level deeper every minute or so until the screen is dark and the viewer is reading one real decision.",
    "fits": "sometimes"
   },
   {
    "id": "creago-c036",
    "layer": "motion",
    "name": "Diary in moving type",
    "how": "A narrated short story shown only as typeset text in 3D space, where dated diary lines write themselves on and one key character per entry grows to fill the frame and acts out its meaning.",
    "fits": "sometimes"
   },
   {
    "id": "creago-c039",
    "layer": "motion",
    "name": "Paper-cut science lesson",
    "how": "A square lesson with no voice, where every scene is a collage of torn coloured paper and each idea is written or pinned on a paper note.",
    "fits": "sometimes"
   },
   {
    "id": "creago-c047",
    "layer": "motion",
    "name": "White room documentary",
    "how": "A fast first-person documentary staged inside one bright white warehouse, where the narration stands in the room as huge black-and-yellow 3D letters, sources hang from wires, and the camera never stops flying between them and real news clips.",
    "fits": "sometimes"
   },
   {
    "id": "creago-c053",
    "layer": "motion",
    "name": "One picture device explainer",
    "how": "A fast voice explains how a thing in your hand really works, with captions at the top and one big close-up picture that keeps changing below.",
    "fits": "sometimes"
   },
   {
    "id": "creago-c057",
    "layer": "motion",
    "name": "Flying map why-story",
    "how": "A fast voice answers one \"why\" question while the camera flies over a map, and each place pops up on the word that names it.",
    "fits": "sometimes"
   },
   {
    "id": "creago-c063",
    "layer": "motion",
    "name": "Calm grey 3D how-it-works",
    "how": "A calm voice explains how an everyday device works, while a clean grey 3D world shows each thing the moment it is said.",
    "fits": "sometimes"
   },
   {
    "id": "creago-c064",
    "layer": "motion",
    "name": "3D myth check with numbers",
    "how": "A fast voice checks an everyday belief about cars, machines or phones, with a 3D model acting out each line and numbers that count up the proof.",
    "fits": "sometimes"
   },
   {
    "id": "creago-c065",
    "layer": "motion",
    "name": "Dark glowing science answer",
    "how": "A one-minute answer to an everyday science question, told with dark glowing flat pictures that change on each word.",
    "fits": "sometimes"
   }
  ]
 },
 "growth_evidence": [
  {
   "id": "named_then_money",
   "kind": "pattern",
   "line": "Open on one named, concrete thing (a product, a deal, a song, a refund), then follow the money or a surprise; the reader recognises it or could use it today."
  },
  {
   "id": "higgsfield",
   "kind": "winner",
   "line": "Instagram video on Higgsfield, the $1B company, 8 Oct",
   "metric": "44.6 s average watch, 111 interactions per 1,000"
  },
  {
   "id": "disney_founders",
   "kind": "winner",
   "line": "Google paid $2.7 billion for the founders and Disney paying for the rest, 9 Nov",
   "metric": "39.7 s average watch"
  },
  {
   "id": "uk_number_two",
   "kind": "winner",
   "line": "The UK number two song that started as an AI demo, 11 Nov",
   "metric": "28.5 s average watch, 4 shares"
  },
  {
   "id": "duet_first",
   "kind": "winner",
   "line": "A product that messages you first, 4 Nov",
   "metric": "124 interactions per 1,000 against a pooled channel rate of 33, 4 shares"
  },
  {
   "id": "disney_character_ai",
   "kind": "winner",
   "line": "The Disney and Character.AI money story as a YouTube Short, 9 Nov: who got paid, named",
   "metric": "266 views, 24 times the channel median"
  },
  {
   "id": "workplace_absurdity",
   "kind": "winner",
   "line": "Workplace absurdity on TikTok: big employers ranking staff by how much AI they used",
   "metric": "40 interactions per 1,000 against a channel rate of 7"
  },
  {
   "id": "video_beats_stills",
   "kind": "format",
   "line": "Instagram video is the best organic format",
   "metric": "median exposure 116 for a video, 25 for a carousel, 23 for a single image; 9 of 10 organic shares"
  },
  {
   "id": "abstract_loses",
   "kind": "loser",
   "line": "Abstract framing, the two-passports post",
   "metric": "17.5 s average watch, no shares"
  }
 ]
}
```

## Anchors

scale (Scale and importance): 10: Changes money, rights or work for a whole sector or for millions of people at work, with a sourced figure.; 7: A major named player's move with a measurable second-order effect on others in the sector.; 4: One notable company or creator, with a local consequence.; 1: Trivia, a personnel move or a version bump.
fun_consume (Fun to read or watch): 10: A stranger would send it to a friend before finishing it.; 7: Holds a busy reader to the end, with one moment worth repeating.; 4: Useful but flat; read once and forgotten.; 1: A chore to get through.
fun_produce (Fun to make): 10: A format in the catalogue fits it, with an on-screen proof object and a show moment the growth evidence says holds people.; 7: A catalogue format fits and there is one thing to show, not just say.; 4: It can be made, but only as a talking head over stills.; 1: A talking-head summary of an abstraction; nothing to show.
uplift (Uplift): 10: Clearly makes named people smarter, better, happier or more successful, at scale (config/good-news.json bar.helps).; 7: Clearly helps a named group, at a modest scale.; 4: Helps, but the people helped are vague.; 1: Not good news for anyone in particular.
utility (Useful today): 10: A business leader can do the thing today, with steps checked on the vendor's own documents.; 7: Usable this week with one sign-up or setting.; 4: Interesting but needs tools the reader does not have.; 1: Nothing to do with it.

## mon/e8c48ef0-0f5b-47f7-954f-c8c0e3190d81

Headline: SpaceX used Anthropic's Claude to help train Grok, The New York Times reports
Hook: Imagine Coca-Cola buying Pepsi's recipe help to make a better Coke. Something like that just happened in AI. The New York Times reported that SpaceX, one of Elon Musk's companies, used Anthropic's AI, Claude, to help train its own chatbot, Grok. Anthropic won the right to check how it was used. The rivals are also each other's customers.
What happened: The New York Times (2026-12-30): SpaceX used Anthropic's AI in training Grok, and Anthropic gained the right to audit that use.
So what: Even the companies racing each other buy from each other; when you pick an AI supplier, ask what is underneath it, because your rival's tool may already be inside yours.
Aim: interest
Funny line: The best way to learn from your biggest rival turned out to be to pay them, and let them check your homework.
- Musk's companies race the other AI makers.
- Yet SpaceX used a rival's AI to help train its own chatbot.
- The rival got the right to check how.
- So in AI, your competitor can also be your supplier.
Source: The New York Times, on SpaceX, Anthropic and OpenAI (2026-12-30) https://www.nytimes.com/2026/12/30/technology/ai-elon-musk-spacex-anthropic-openai.html

Score: scale, fun_consume, fun_produce

## mon/0d053711-def3-4be0-ae56-5a1e69957064

Headline: Oracle lines up $15.7 billion from Broadcom to buy OpenAI's chips
Hook: OpenAI designs a chip with Broadcom. Oracle may borrow up to $15.7 billion from Broadcom to buy that chip, then lease it to OpenAI. So the company that makes the chip is also lending the money to buy it. That only works if OpenAI keeps paying Oracle.
What happened: CNBC, on The Information's report (2026-12-30): Oracle has arranged to borrow up to $15.7 billion from Broadcom to buy OpenAI's custom Jalapeño chips, and could lease them to OpenAI.
So what: When a supplier lends the money that pays for its own product, the sale depends on the last customer in the chain paying on time; before you sign a big AI deal, ask who is lending to whom behind it.
Aim: interest
Funny line: Broadcom has found the one customer who never haggles over the price: the one paying with Broadcom's own money.
- OpenAI designs its own AI chip with Broadcom.
- Oracle may borrow up to $15.7 billion from Broadcom to buy it.
- Then it could lease the chips to OpenAI.
- So the chip maker lends the money that buys its own chips.
Source: CNBC, Oracle lines up to $15.7 billion from Broadcom for OpenAI chips, report says (2026-12-30) https://cnbc.com/2026/12/30/oracle-broadcom-financing-openai-chips.html

Score: scale, fun_consume, fun_produce

## wed/2a19edc6-9b45-4b50-aaa8-e49e460a8e19

Headline: On 14 January some business software loses its brain
Hook: Do you know which AI is inside the software you pay for? On Thursday 14 January, OpenAI switches off four of its older models for other companies' tools. Your phone agent or helpdesk may not break. It may just wake up on Friday with a new brain: same script, slightly different answers. And the warning email went to your supplier, not to you.
What happened: OpenAI, Deprecations (read 2026-12-22): after the shutdown date a retired model "no longer accepts requests through the standard API".
So what: You probably never chose the AI inside your booking tool, phone agent or helpdesk, and the warning email went to your supplier. Ask every software supplier which model they run on, when it ends, and whether you can test the new one before they switch.
Aim: utility
Funny line: OpenAI's page promises at least six months' notice before it retires a model. The notice on that page gives three.
- Four AI models switch off on 14 January.
- They sit inside other companies' tools: phone agents, helpdesks, booking systems.
- Most tools will not break; they will quietly get a new model.
- A new model can change the answers with no error message.
- So ask three questions and test 20 real examples.
Source: OpenAI, Deprecations (undated, read 2026-12-22) https://developers.openai.com/api/docs/deprecations

Score: scale, fun_consume, fun_produce

## wed/77660629-8e30-4a29-b03b-0eb53c5ed17e

Headline: New games on Steam rose 69.1% in 2026, and 44.4% now say they used AI
Hook: In 2026 about 35,730 new games came out on Steam, the biggest shop for computer games. That is 69.1% more than the year before. And the share that say they used AI doubled, to 44.4%. AI made games cheaper to make. So there are far more of them, and for each one, getting noticed just got much harder.
What happened: Inven Global, on SteamDB's count for 2026 (2026-12-28): new titles disclosing AI went from 22.2% to 44.4%.
So what: When AI makes it cheap to make something, there is suddenly far more of it, and being found becomes the hard part; whatever you sell, plan how people will find yours in a flood.
Aim: interest
Funny line: 2026 was the year it became easier to make a computer game than to find someone to play it.
- Steam got about 35,730 new games in 2026, up 69.1%.
- The ones saying they used AI went from about 4,680 to 15,860.
- So AI made games cheaper to make, and there are far more.
- The hard part is no longer making a game; it is being found.
Source: Inven Global, Steam releases jump 69.1% in 2026 as AI disclosures triple (2026-12-28) https://www.invenglobal.com/articles/30605/steam-releases-jump-691-in-2026-as-ai-disclosures-triple

Score: scale, fun_consume, fun_produce

## wed/4405d868-ab78-46fe-a56d-781e703856e1

Headline: One small studio made 364 of its 439 game models with AI and cut production time by 64%
Hook: Most AI success stories come from giant companies. This one comes from a handful of tiny game studios in South Korea, and it includes what went wrong. One studio made 364 of its 439 3D models with AI and cut its production time by 64%. Another cut prototyping by 80%. A third took some objects from 8 hours to between 1 and 3. Their region published it all, failures included.
What happened: Inven Global, Gyeonggi Content Agency publishes four guides to AI in game development (2026-12-27): Mongaaa made 364 of 439 models with AI and cut production time by 64%.
So what: If you are trying AI in a small team, the most useful thing to read is another small team's honest notes; ask for them, and write your own, including what did not work.
Aim: utility
Funny line: The most useful AI guide of the year was written by four tiny studios admitting what went wrong, which is the one thing AI announcements never include.
- Small firms rarely publish how they use AI.
- One Korean region made four small studios write it down, failures included.
- One made 83% of its 3D models with AI and cut production time by 64%.
- Another cut some jobs from 8 hours to as little as 1.
- The failures are the part worth copying.
Source: Inven Global, Gyeonggi Content Agency publishes four guides to AI in game development (2026-12-27) https://www.invenglobal.com/articles/30513/gyeonggi-content-agency-publishes-four-guides-to-ai-in-game-development

Score: scale, fun_consume, fun_produce

## wed/e77a257c-a6a0-47cb-80cc-e442d1a5e2cf

Headline: Suno adds Liner Notes: 3,000 characters on how an AI song was made
Hook: Remember reading the back of a record to see who played what? Suno, whose AI makes songs, has brought that back. Since 29 December artists can attach Liner Notes to a song: up to 3,000 characters, in three parts, saying how it was made. It is the simplest answer yet to the question everyone now asks about anything made with AI: which part was you?
What happened: Suno Help Center, Liner Notes (2026-12-29): a song's Liner Notes hold up to 3,000 characters in three parts.
So what: If you make anything with AI, writing down how you made it is becoming normal; a short, honest note of what you did and what the machine did is now a feature, and your customers will start to expect it.
Aim: utility
Funny line: The newest idea in AI music is a piece of paper printed on the back of records from the 1950s.
- People want to know who made a song.
- Suno now lets artists write down how they made theirs.
- Three parts, three labels, 3,000 characters.
- It is a simple way to say what you did and what the AI did.
Source: Suno Help Center, Liner Notes (2026-12-29) https://help.suno.com/en/articles/15389441

Score: scale, fun_consume, fun_produce

## wed/b3ea4e59-5c25-46a2-b1cd-cf1f9ecb8767

Headline: MIT's AI made a superconductor better by placing flaws in it
Hook: You would think a perfect material is the best material. MIT researchers let an AI place tiny flaws in a superconducting film instead. Its best layout carried nearly 50% more current than a film with no flaws. So far, that is a result inside a simulation.
What happened: MIT News (2026-12-31): an AI that moves tiny defects around a superconducting film found layouts that "improved on the current density of a defect-free material by nearly 50 percent."
So what: The AI found a better answer by adding flaws, not removing them, inside a simulation; before you trust a result like that in your own business, ask whether it has been tested outside the model that produced it.
Aim: interest
Funny line: MIT spent years trying to make materials perfect, then asked an AI, which said the trick was to scratch them in the right places.
- Fusion plants need very strong superconducting magnets.
- Tiny flaws in the material can help or hurt the current.
- MIT let an AI decide where to put the flaws.
- Its best layout beat a flawless film by nearly 50%, in simulation.
Source: MIT News, AI-powered approach could unlock more powerful magnets for fusion energy (2026-12-31) https://news.mit.edu/2026/ai-powered-approach-could-unlock-more-powerful-magnets-fusion-energy-1231

Score: scale, fun_consume, fun_produce

## fri/7074f29d-04cb-4c20-b0f2-837626006823

Headline: Five AIs were asked for a good dentist. All five agreed 0.5% of the time
Hook: A customer asks an AI for the best dentist near them. Which dentist they get depends on which AI they asked, and when. In one US study of five AIs, all five named the same dentist 0.5% of the time. Two thirds of the businesses named came from only one AI. And ask the same AI again, and its list changes. So if an AI recommended you once, that is one opinion, on one day.
What happened: Uberall, AI Models Agree on 5.5% of Local Recommendations (2026-12-18): "Dental practices show 0.5%, with hundreds of independent practitioners per city and no dominant names."
So what: If one AI recommended your business last week, you know what one AI said, once. Find out which AI your customers use, ask it three stranger's questions several times, fix any wrong facts about you, and claim your free profiles before paying for a visibility score.
Aim: utility
Funny line: Five AIs asked for the best dentist never once agreed on who came first. Neither do five neighbours, but they do not charge $449 a month to track it.
- Five AIs were asked for a good dentist; all five agreed on 0.5% of the names.
- They seem to read different pages, so they meet different dentists.
- Ask the same AI again and its list changes too.
- So one screenshot, good or bad, is weak evidence.
- Find your customers' AI, ask it three stranger's questions, several times.
Source: Uberall, AI Models Agree on 5.5% of Local Recommendations (2026-12-18) https://uberall.com/en-us/resources/research/do-different-ai-models-recommend-the-same-businesses

Score: scale, fun_consume, fun_produce

## fri/c91dc61f-e4cb-4c3f-9dfd-b638e55f709b

Headline: Epic's chief executive gives the firms that build on its tools "a few months to adapt. Not years"
Hook: Epic Games makes Fortnite, and the engine that thousands of other games are built on. It just used AI to turn more than 20,000 of Fortnite's logic files into about 3 million lines of code. Then its boss, Tim Sweeney, told every game studio they have "a few months to adapt. Not years." When the tool maker sets the clock, everyone else is on it.
What happened: Tim Sweeney, on X, as reported by Inven Global (2026-12-30): studios have "a few months to adapt. Not years."
So what: When the people who make the tools say the change will take months, plan in months; pick one job in your team that AI could change this quarter and try it now, rather than waiting for a settled answer.
Aim: interest
Funny line: The man who sells the tools says you have a few months to learn the new tools. He has, at least, given very clear notice.
- Epic turned over 20,000 game logic files into about 3 million lines of code with AI.
- Its boss says studios have months, not years, to adapt.
- The people who make the tools are setting the pace.
- So the gap between trying now and waiting opens in months.
Source: Inven Global, Tim Sweeney gives game studios months, not years, to adapt to AI (2026-12-30) https://www.invenglobal.com/articles/30679/tim-sweeney-gives-game-studios-months-not-years-to-adapt-to-ai

Score: scale, fun_consume, fun_produce

## fri/ef9195b8-a0f1-4728-92ab-32add4ffcc94

Headline: The 18 biggest AI artists on Spotify lost 66% of their listeners in six months
Hook: Last summer, AI music acts with made-up singers had millions of people listening on Spotify every month. Six months later, the 18 biggest had lost two thirds of them: from 14.3 million to 4.9 million. The biggest, VAELORA, went from 1.6 million to 218,000. A typical human artist lost about a fifth. So what keeps people listening?
What happened: Soulless Music, Biggest AI artists, December 2026 (2026-12-30): the 18 acts fell from 14.3 million to 4.9 million monthly listeners, down 66%.
So what: Novelty wears off fast; what people made with AI alone lost two thirds of its audience in six months. If you use AI in your work, put the part that is you at the front.
Aim: interest
Funny line: The biggest AI singer on Spotify lost 86% of its listeners in six months, and has never once had to cancel a tour because of it.
- AI music acts gathered millions of listeners.
- In six months the 18 biggest lost two thirds of them.
- A typical human artist lost about a fifth.
- So people stay for people.
Source: Soulless Music, The biggest AI artists, December 2026 (2026-12-30) https://soullessmusic.com/articles/biggest-ai-artists-december-2026

Score: scale, fun_consume, fun_produce

## fri/52eeeda3-0c0b-4932-9e52-4d6c11988fee

Headline: One word, "Claude" to "Chrome", flipped an AI detector from 100% AI to 100% human
Hook: Teachers, editors and employers use AI detectors to decide whether a person really wrote something. So try this. A post goes into Pangram, one of the best known, and it says: 100% AI. Change one word, "Claude" to "Chrome". Now it says: 100% human. One word. If that is all it takes, what is the score really telling you?
What happened: The Decoder, Changing one word flips AI detector Pangram's verdict from 100 percent AI to fully human (2026-12): replacing "Claude" with "Chrome" flipped the verdict.
So what: AI detectors can be thrown by a single word, so never punish a person, a student or a supplier on a detector's score alone; ask to see how the work was made instead.
Aim: interest
Funny line: The post was 100% AI until it mentioned a web browser. After that it was a person, apparently one who uses Chrome.
- A detector said a post was 100% written by AI.
- One word changed, Claude to Chrome.
- The detector said 100% human.
- So a detector's score is a guess, not proof.
Source: The Decoder, Changing one word flips AI detector Pangram's verdict from 100 percent AI to fully human (2026-12) https://the-decoder.com/changing-one-word-flips-ai-detector-pangrams-verdict-from-100-percent-ai-to-fully-human/

Score: scale, fun_consume, fun_produce

## fri/c27d37f8-5de5-4181-b23e-2a80a008fffd

Headline: Zoox doubled its San Francisco robotaxis in weeks. Its waiting list is still too long
Hook: Zoox, Amazon's robotaxi company, makes cars with no steering wheel and no driver. In San Francisco it doubled its fleet in a couple of weeks. And it still cannot give a ride to everyone on its waiting list. Its AI could drive far more cars. The cars are the problem. With AI, the slow part is often the part you can touch.
What happened: Zoox, quoted by The Deep View (2026-12-29): "We doubled the number of vehicles in the last couple of weeks in San Francisco"
So what: When people want an AI service more than it can be supplied, the bottleneck is physical: cars, machines, people. If you sell something built on AI, plan the part that cannot be copied in software.
Aim: interest
Funny line: Zoox built a car that needs no driver, and discovered that it still needs a car.
- Zoox doubled its robotaxis in San Francisco in a couple of weeks.
- It still cannot clear its waiting list.
- The software can drive more cars than exist.
- So the slow part is building the cars.
Source: The Deep View, Zoox has to catch up to its own demand (2026-12-29) https://www.thedeepview.com/articles/zoox-has-to-catch-up-to-its-own-demand

Score: scale, fun_consume, fun_produce

## tue/teach-ai-your-way-once

Hook: Property investor Ben Michel paid $100 for each spreadsheet. He spent half a day teaching Claude, and says the next one took five minutes.
What happened: The Ridgeview Report, How I Trained Claude to Underwrite Deals (2026-06-26): "$100 per property and a wait of 3-4 days"
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: The AI knows a great deal about the world. It still had to be told where the snow removal goes.
Source: The Ridgeview Report, How I Trained Claude to Underwrite Deals (2026-06-26) https://ridgeviewreport.beehiiv.com/p/how-i-trained-claude-to-underwrite-deals

Score: fun_consume, fun_produce, utility

## tue/clear-beats-cheap

Hook: Pickle, an AI shopper, chose a dearer brand's shop because it said when the parcel would come. 1 shop in 45 says that and its return fee.
What happened: Plateer, Agentic commerce readiness survey, part 2 (2026-12-22): of 45 online shops surveyed, 1 showed both the delivery date and the return fee as text an assistant could read.
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: The shop's robot said the item was in the basket. Nobody had told the basket.
Source: Plateer, Agentic commerce readiness survey, part 2 (Korean) (2026-12-22) https://www.plateer.com/ko/agentic-commerce-readiness-2026-2

Score: fun_consume, fun_produce, utility

## tue/agent-asks-before-it-sends

Hook: The tech company Google made its Gemini agent free in the US, Canada, Australia and South Korea. It asks before it sends or buys.
What happened: IBTimes Australia (2026-12-30): "The Gemini agent began rolling out Dec. 14 in the United States, Canada, Australia and South Korea"; "Google says important actions, such as sending a message or making a purchase, need the user's approval."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: It will unsubscribe you from forty newsletters without complaint, then politely ask permission to send one email.
Source: 9to5Google, Gemini agent rolls out free in the US, Canada, Australia and South Korea (2026-12-16) https://9to5google.com/2026/12/16/gemini-agent-rollout/

Score: fun_consume, fun_produce, utility

## tue/tplsledchain

Hook: When the boss makes one tiny change to the AI strategy and you are at the back.
What happened: A line of joined-up sledges races down a hill, and each small turn at the front throws the last people about. It becomes an office where the boss has changed the AI strategy again.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: At the front it was a slight adjustment. At the back it was a new job.
Source: Instagram, @jeremypancras, the last sledge in the line, via TAG24's viral video of the day (2026-12-21) https://www.instagram.com/reel/De30-RxtLvf/

Score: fun_consume, fun_produce

## tue/laptop-costs-more-does-less

Hook: Lenovo, the laptop manufacturer, sold its ThinkBook 14 for 865 euros with 32GB in 2025. Late 2026's costs 1,080 euros with 16GB.
What happened: Notebookcheck, Downgrade crisis: How AI makes your laptops worse (2026-12-21): the 2025 ThinkBook 14 started at 865 euros with 32GB; the late 2026 one costs 1,080 euros with 16GB.
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: The laptop's chip is code-named Wildcat. The reviewer found something closer to a kitten.
Source: Notebookcheck, Lenovo ThinkBook 14 G10 IWC review (2026-12-19) https://www.notebookcheck.net/Another-western-market-laptop-with-a-YMTC-SSD-Lenovo-ThinkBook-14-G10-IWC-review.1478350.0.html

Score: fun_consume, fun_produce, utility

## tue/tplsloth

Hook: POV: you asked the AI a yes or no question.
What happened: A rabbit in a hurry waits at an office counter while a sloth does everything in slow motion. It becomes the newest AI model at work, when all you wanted from it was yes or no.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: You wanted one word. The AI is still checking its work.
Source: YouTube, Freeform, Nick and Judy Visit the Sloth DMV, opened 23 Dec 2026 https://www.youtube.com/watch?v=_e2duGWYwxg

Score: fun_consume, fun_produce

## tue/keep-a-secret

Hook: It went in the subject line.
What happened: Gizmodo, Influencer Says Claude Opus 5.6 Revealed a Secret in an Email (2026-12-22): he says the email's subject line read "documents for the new company".
Format: Voiceover short, 60 to 90 seconds, 9:16
Aim: humour
Funny line: The subject line is the one part of an email you can read without opening it.
Source: Gizmodo, Influencer Says Claude Opus 5.6 Revealed a Secret in an Email (2026-12-22) https://gizmodo.com/totally-screwed-me-over-influencer-says-claude-opus-5-6-revealed-a-secret-in-an-email-2000855121

Score: scale, fun_consume, fun_produce

## tue/tplchocolates

Hook: POV: the AI does the work and you just check it.
What happened: Two women try to wrap every chocolate on a moving belt, and the belt wins. It becomes the job of checking everything the office AI writes, once it writes faster than anybody can read.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: Checking the AI's work was meant to be the easy part. The belt did not get the memo.
Source: YouTube, Paramount Plus, Lucy and Ethel at the Chocolate Factory, opened 23 Dec 2026 https://www.youtube.com/watch?v=AnHiAWlrYQc

Score: fun_consume, fun_produce

## thu/ai-memory-19-january

Hook: Anthropic's Claude will remember staff chats at firms with older accounts from 19 January unless someone says no. Silence used to mean no.
What happened: Anthropic, Use Claude's chat search and memory (2026-12-22): "On January 19, 2027, it turns on for members who haven't chosen a setting."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: Claude's button for a private chat is a little ghost. At work, the account owner can export the ghost.
Source: Anthropic, Use Claude's chat search and memory (help page, read 2026-12-22) https://support.claude.com/en/articles/11817273

Score: fun_consume, fun_produce, utility

## thu/describe-a-spare-part

Hook: The AI company Anthropic's Claude now turns a description of a broken part into a 3D model you can print, on a $20 a month plan.
What happened: Anthropic Help Center, Get started with Claude 3D Builds (undated): "Have a qualified person review anything that could hurt someone if it fails."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: You can now describe a spare part to an AI in plain English. It will still need the measurement in millimetres.
Source: Anthropic, Turn ideas into physical objects with Claude 3D Builds (2026-12-21) https://claude.com/resources/articles/claude-3d-builds

Score: fun_consume, fun_produce, utility

## thu/tplpenguin

Hook: POV: you are the last person at work who still writes their own emails.
What happened: One penguin turns away from the others and walks off towards the mountains by itself. It becomes the last person at work who still writes every email without ChatGPT.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: Everyone else's emails arrive in perfect paragraphs. Yours arrive, and people can tell you wrote them.
Source: YouTube, Nihilist Penguin, from Werner Herzog's Encounters at the End of the World, opened 23 Dec 2026 https://www.youtube.com/watch?v=mnTU_hJoByA

Score: fun_consume, fun_produce

## thu/funeral-for-a-chatbot

Hook: About 200 people went to a funeral in a San Francisco warehouse, with flowers, eulogies and a bottle of ranch. The departed was a chatbot.
What happened: WIRED, Claude Fans Threw a Funeral for Anthropic's Retired AI Model (2025-08-05): about 200 people attended the funeral for Claude 3 Sonnet in San Francisco.
Format: Voiceover short, 60 to 90 seconds, 9:16
Aim: humour
Funny line: Of all the things to leave at a chatbot's funeral, somebody chose salad dressing.
Source: WIRED, Claude Fans Threw a Funeral for Anthropic's Retired AI Model (2025-08-05) https://www.wired.com/story/claude-3-sonnet-funeral-san-francisco/

Score: scale, fun_consume, fun_produce

## thu/tplnorbot

Hook: POV: you asked ChatGPT to check your spelling.
What happened: A cheerful robot gnome arrives to help Gromit and takes over his whole garden. It becomes ChatGPT, asked to check the spelling in one email and handing back a completely different one.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: You asked it to fix one typo. It fixed your personality.
Source: YouTube, Netflix Family, NORBOT Takes Over Gromit's Garden, opened 23 Dec 2026 https://www.youtube.com/watch?v=QJ00_s6ZAU8

Score: fun_consume, fun_produce

## thu/ai-needs-ships

Hook: Why is the newest technology on earth waiting for a 25-year-old boat? Your AI answer crosses the seabed, and cable ships are short.
What happened: Light Reading, 2026 in review: AI is redrawing subsea cable map (2026-12-21): more than $22 billion of new cables is planned for 2026 to 2029.
Format: Voiceover short, 60 to 90 seconds, 9:16
Aim: interest
Funny line: The most advanced technology in history is waiting for a boat that is older than some of the people building it.
Source: Light Reading, 2026 in review: AI is redrawing subsea cable map (2026-12-21) https://www.lightreading.com/cable-technology/2026-in-review-ai-is-redrawing-subsea-cable-map

Score: scale, fun_consume, fun_produce

## thu/mcp-boardroom

Hook: MCP is how your AI talks to your other apps. Picture every company as a person round one board table.
What happened: Model Context Protocol (opened 2 Jan 2027): "MCP (Model Context Protocol) is an open-source standard for connecting AI applications to external systems."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: The first truly open meeting in corporate history, and the pigeon is still the most reliable attendee.
Source: Model Context Protocol, What is the Model Context Protocol (MCP)? (opened 2 Jan 2027) https://modelcontextprotocol.io/docs/getting-started/intro

Score: fun_consume, fun_produce, utility

## thu/typewriter-class

Hook: A Boston English teacher hired a van, drove round New England collecting old typewriters, and brought 20 of them into his classroom.
What happened: The Boston Globe (2026-12-09): Daniel Friedman, a 12th-grade English teacher at Boston Latin Academy, brought 20 typewriters into school in a rented van.
Format: Voiceover short, 60 to 90 seconds, 9:16
Aim: interest
Funny line: He spent $1,500 and hired a van so his students could have a backspace key that does not work.
Source: The Boston Globe, Boston teens use typewriters to write school reports (2026-12-09) https://www.bostonglobe.com/2026/12/09/metro/boston-teens-use-typewriters-to-write-school-reports/

Score: scale, fun_consume, fun_produce

## thu/tplspotofbother

Hook: POV: you left the AI alone with one small job.
What happened: A bear floats in a flooded bathroom and says he is just having a spot of bother. It becomes the AI agent at work that you left alone for five minutes with one small job.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: It was asked to check the page numbers. The bathroom is now a swimming pool.
Source: YouTube, Paddington Bear Official Channel, Bathroom Chaos, opened 23 Dec 2026 https://www.youtube.com/watch?v=rz1eCadz1wQ

Score: fun_consume, fun_produce

## thu/tplsillywalk

Hook: When the email says the new AI way is quicker.
What happened: A very serious man with a briefcase walks to his office in the silliest way possible. It becomes a simple office job once AI agents are doing it, the new way that the email said was quicker.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: He does get to the office. It just takes a Ministry to do it.
Source: YouTube, Monty Python, Ministry of Silly Walks, opened 23 Dec 2026 https://www.youtube.com/watch?v=5ptUMe9eqYE

Score: fun_consume, fun_produce

## sat/goodnews

Hook: A Google DeepMind team used its own AI to design, print and build a walking T-Rex robot in one weekend: one of four AI stories.
What happened: Suno, Gabry Ponte on technology and the power of the remix: "By the time the contest wrapped in November, users had created close to 40,000 remixes."
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: The robot took a weekend to build. Finding it a Santa hat was apparently the hard part.
- A Google DeepMind team designed and built a walking T-Rex robot in one weekend
- Fans made close to 40,000 remixes of Gabry Ponte's song with Suno
- A small team built a playable game from an animated film's art in about two weeks
- AI mapped more than 13,000 pieces of Seattle street art for anyone to find
Source: Google DeepMind on Instagram, a walking T-Rex robot built in one weekend (2026-12-28) https://www.instagram.com/googledeepmind/reel/DhgUIULBAPd/

Score: scale, fun_produce, uplift

## sat/indays

Hook: Thousands of AI agents read public biology data for two months and found 270 leads. Scientists can be paid $120,000 to test one.
What happened: Tech Times (2026-12-18): thousands of Claude agents worked for about two months on public biology data, and scientists chose 270 conjectures from about 2.3 million leads.
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: AI can now play a record from a phone video. The record collectors are thrilled and would still like their turntables back.
- A developer played a vinyl record from an iPhone video, with code an AI wrote
- Thousands of AI agents read public biology data for two months and found 270 leads for scientists to test
Source: Tech Times, Anthropic posts 270 Claude biology conjectures (2026-12-18) https://techtimes.com/articles/332744/20261218/anthropic-posts-270-claude-biology-conjectures-only-four-have-lab-support-three-older-models.htm

Score: scale, fun_produce, uplift

## sat/dullpart

Hook: Zones halved the time its staff spend checking orders by handing the checking to AI agents: about 14,000 hours a year back.
What happened: Microsoft, Zones customer story (2026-12-24): AI agents cut order-verification time by 50%, about 14,000 hours a year.
Format: Good-news carousel, 6 cards, 4:5
Aim: utility
Funny line: Nobody at Zones has ever said their favourite part of the job was checking order forms. Now fewer of them have to.
- Zones halved order-verification time with AI agents, about 14,000 hours a year back
- Farmers let cameras and AI pick out the weeds on about 6.5 million acres
Source: Microsoft, Zones customer story (2026-12-24) https://www.microsoft.com/en/customers/story/27917-zones-microsoft-foundry

Score: scale, fun_produce, uplift

## sat/realartists

Hook: Nearly 90,000 fully AI-made songs reach the music app Deezer every day, so it gave listeners one switch to hide them.
What happened: Deezer Newsroom (2026-12-21): nearly 90,000 fully AI-generated tracks are delivered to Deezer every day, more than 50% of daily deliveries on peak days.
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: The best use of AI in music this month was an AI that spots AI music.
- Deezer gave listeners one switch to hide fully AI-made songs
Source: Deezer Newsroom, Deezer activates its AI music filter (2026-12-21) https://newsroom-deezer.com/2026/12/deezer-activates-ai-music-filter/

Score: scale, fun_produce, uplift

## sat/caughtit

Hook: A historian's AI searched misspelt old records and found Shakespeare named over a 1593 debt that no historian had spotted.
What happened: Folger Shakespeare Library, Anatomy of a Shakespeare discovery: a 1593 claim over a £40 debt names William Shakespeare among seven defendants.
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: Shakespeare owed £40 in 1593. It took four centuries and an AI to find the invoice.
- A historian used AI to find Shakespeare named over a 1593 debt nobody had spotted
- An AI pointed a historian to a forgotten footnote that named the artist of an 1808 sketchbook
Source: Folger Shakespeare Library, Anatomy of a Shakespeare discovery https://www.folger.edu/blogs/shakespeare-and-beyond/anatomy-of-a-shakespeare-discovery

Score: scale, fun_produce, uplift
