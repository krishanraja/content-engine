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

## mon/ef40b9c6-da95-4b0f-987c-194ab139b799

Headline: HPE spent three months of AI budget in one.
Hook: HPE, which sells the computers AI runs on, told a conference in Barcelona that one of its own divisions burned through its quarterly AI budget in the first month. For any business, that turns the AI line in the budget from a fixed licence into a meter that runs while staff work.
What happened: The Register, 4 Dec 2026: HPE's Hybrid Cloud division used up its Q1 AI token budget within the first month; Cheri Williams: "We are so far out of scope of that budget right now" and "There's no silver bullet... unless we cut people off, which is not the intent of what we want to do".
So what: HPE's own cloud team spent a whole quarter's AI budget in one month, so any business paying for AI by use needs to know who is running up the bill and what each answer costs.
Aim: interest
Funny line: The company that sells the AI computers could not afford to keep its own staff talking to them past week four.
- A company that sells AI infrastructure ran out of AI budget in four weeks.
- Why: AI is billed by the token, like a meter, not like a licence.
- Who else hit the wall: Uber, Walmart, Booking.com, Accenture.
- What each one did: caps, allowances, project budgets.
- What this shows about how a business should price an answer.
Source: The Register, HPE Hybrid Cloud burns through quarterly AI budget in a month (4 Dec 2026) https://www.theregister.com/ai-and-ml/2026/12/04/hpe-hybrid-cloud-biz-burns-through-quarterly-ai-budget-in-a-month/5314206

Score: scale, fun_consume, fun_produce

## mon/3d6edc33-8605-41a2-b7c5-01db205a846f

Headline: F5's $700 million acquisition buys a babysitter for AI.
Hook: F5, the company that guards the front door of thousands of business websites, agreed to pay about $700 million for Zenity, a startup that watches what AI agents do once they are inside. For a business letting agents send emails, move files or change records, that is the going price of a supervisor.
What happened: F5, 3 Dec 2026: F5 plans to acquire Zenity for approximately $700 million in purchase consideration, funded with cash on hand and a new senior unsecured term loan of up to $500 million.
So what: F5 is paying about $700 million for Zenity, a company whose whole job is watching what AI agents do inside a business, which puts a price on the risk of letting software act on its own.
Aim: interest
Funny line: We built software that does the work by itself, and the first thing it needed was a $700 million babysitter.
- A company paid $700 million for a babysitter for AI agents.
- What an agent does that a chatbot does not: it acts.
- Why acting software needs a watcher that knows what it meant to do.
- F5's three purchases in two years: $180 million, undisclosed, $700 million.
- What this shows about the price of trusting software to act.
Source: F5, F5 to acquire AI agent security leader Zenity (3 Dec 2026) https://www.f5.com/company/news/press-releases/f5-to-acquire-ai-agent-security-leader-zenity

Score: scale, fun_consume, fun_produce

## mon/ee30a1dd-8774-428d-aa7a-dc2cad7400f7

Headline: One OpenAI miss shook the AI boom's chips and data centres.
Hook: OpenAI ended November earning at a rate of about $50 billion a year, nearly 20% below its own target, the Wall Street Journal reported, and by the close CoreWeave, which rents it data centres full of chips, was down 12%. For a business buying AI, the whole boom behind your tools is leaning on one company's sales.
What happened: CNBC, 4 Dec 2026: "The total is almost 20% lower than OpenAI's internal target, the WSJ said." "The report hit stocks hard, with neocloud and chip stocks declining sharply." CoreWeave -12.23%, Nebius -11.49%.
So what: One report that OpenAI's sales came in almost a fifth below its own target knocked up to 12% off the companies that rent it computers, which shows how much of the AI market rests on one firm's revenue.
Aim: interest
Funny line: OpenAI made $50 billion a year and the market treated it like a missed rent payment.
- One company's sales missed its own target, and other companies' shares fell 12%.
- Who rents OpenAI its computers, and who sells them the chips.
- Why their price rests on OpenAI's revenue.
- The numbers: $50 billion a year, 20% under target, flat since September.
- What this shows about how concentrated the AI money is.
Source: CNBC, Neocloud stocks plunge as WSJ reports OpenAI fourth-quarter revenue weakness (4 Dec 2026) https://www.cnbc.com/2026/12/04/openai-revenue-target-wsj.html

Score: scale, fun_consume, fun_produce

## mon/56f2be2b-1baa-46af-a4e7-3808c2bf110e

Headline: China's AI cartoon soap boom crashed its own economy.
Hook: In the economic boom of AI-made comic dramas, Chinese video platforms now pay creators of AI-made comic dramas between CNY5 and CNY10 per 10,000 views, almost 90% less than last year, Yicai reported, after hundreds of thousands of them flooded the apps. For any business whose product AI can now make cheaply, this is what the price curve looked like first.
What happened: Yicai Global, 16 Nov 2026: "Revenue per 10,000 views has plunged almost 90 percent to between CNY5 (USD0.75) and CNY10"; "The hit rate for AI comic dramas was below 0.1 percent."
So what: In China, cheap AI-made comic dramas flooded video apps so fast that the pay per 10,000 views fell almost 90%, a live test of what happens to a market's prices when making the product costs nearly nothing.
Aim: humour
Funny line: China automated the soap opera and the soap opera's pay cheque fell to 75 cents per 10,000 views.
- Cartoon soap operas made by AI flooded China's video apps.
- 221,900 of them in six months.
- Pay per 10,000 views fell almost 90%.
- Fewer than one in a thousand became a hit.
- What this shows about what anything is worth once it costs nothing to make.
Source: Yicai Global, Making money from AI comic dramas gets harder as platform payouts shrink (16 Nov 2026) https://www.yicaiglobal.com/news/making-money-from-ai-comic-dramas-gets-harder-as-platform-payouts-shrink

Score: scale, fun_consume, fun_produce

## wed/5872237d-c32c-47e1-a692-d2b7bdaab3b2

Headline: Claude rewrote Anthropic's API in a week. Checking it took five months.
Hook: Anthropic let its own AI, Claude, rewrite the core of the software every Claude customer talks to, and the first version took about a week. For any business planning to let AI rebuild its systems, the bill moves from writing code to proving it works.
What happened: Anthropic, 25 Nov 2026: "Claude wrote a first version of the API's core request path in about a week." "Verification, not generation, had become the bottleneck."
So what: Anthropic's AI rewrote Anthropic's own core software in about a week, then the company spent months proving the new version behaved exactly like the old one, so the slow, expensive part of AI building is now the checking, not the writing.
Aim: interest
Funny line: The AI did the homework in a week and then the whole company spent five months marking it.
- An AI rewrote its own company's software in a week.
- Then it took months to prove nothing broke.
- How they checked: the live system itself as the answer key.
- Rust passed 98% of tests but matched only a quarter of real requests.
- What this shows about where the work moves when AI writes the code.
Source: Anthropic, Migrating our API to Rust (25 Nov 2026) https://www.anthropic.com/research/migrating-api-to-rust

Score: scale, fun_consume, fun_produce

## wed/17b98360-fe3f-40b7-9b6e-2f9800f67fb8

Headline: Amazon's new AI does a coding job for $1.41.
Hook: Amazon released Ergo, an AI model built for software work that anyone can download, and on Amazon's own tests it beat Opus 5.5 and GPT-6 Astra on one coding benchmark at about $1.41 a task. For a business, the model becomes the cheap part and the computer you run it on becomes the bill.
What happened: Amazon, 1 Dec 2026: "Today we are introducing Amazon Ergo, an agentic reasoning model built for real-world work." "We're also excited to be releasing Ergo as a fully open-weights model." "Ergo is also faster and cheaper per task."
So what: Amazon released Ergo, an AI model any business can download and run itself, that does a software task for about $1.41 and scores just behind the best paid models, so the price of the work drops while the work stays.
Aim: utility
Funny line: Amazon gave away the recipe and kept the only oven big enough to cook it.
- Amazon gave away the model and kept the price of running it.
- What open weights means: you can run it on your own machines.
- How it scores against the paid models on Amazon's tests.
- What a task costs: about $1.41 and 14 minutes.
- What this shows about where the money is when the model is free.
Source: Amazon, Introducing Amazon Ergo (1 Dec 2026) https://www.aboutamazon.com/amazon-ergo

Score: scale, fun_consume, fun_produce

## wed/914f6956-bd1b-49e9-bb81-8f3d7f0fbae2

Headline: Alibaba's small AI runs on one GPU using a tenth of its brain.
Hook: Alibaba's on-device-sized Qwen4 has about 35 billion parameters but wakes only about 3.8 billion for each word, which is how it runs on a single graphics card and still matches a bigger Qwen model on some tests. For a business, that is capable AI that can sit on its own machine instead of on a rented one.
What happened: Hugging Face, 4 Dec 2026: "Qwen4-35B-A3B is a multimodal mixture-of-experts model with 1M-token context window." "Qwen4-35B-A3B punches way above its size and class across various benchmarks."
So what: Alibaba's new Qwen4 model fits a strong AI on one graphics card by waking only a tenth of itself for each word, so a business can run capable AI on its own hardware instead of renting it.
Aim: interest
Funny line: Alibaba built a 35-billion-part brain and taught 31 billion of them to sit quietly.
- A model with 35 billion parts uses under 4 billion at a time.
- How a mixture of experts works: a team where only the right specialists speak.
- Why that lets it run on one graphics card.
- What it matches: a bigger model from the same lab.
- What this shows about owning AI instead of renting it.
Source: Hugging Face, Welcome Qwen 4: Cutting-edge intelligence on-device (4 Dec 2026) https://huggingface.co/blog/qwen4

Score: scale, fun_consume, fun_produce

## wed/40887cc4-81cf-4b6e-b01d-d39208413b42

Headline: A speed limit sat hidden in an Nvidia GPU for three years.
Hook: The overclocker SkatterBencher spent three years unable to push his RTX 3050 graphics card past a limit he could not find, then used Claude Code to read the card's firmware and found a hidden 37.5-watt cap. For a business, it is a small example of AI reading the code inside equipment that no manual explains.
What happened: Wccftech, 3 Dec 2026: raising the hidden limit "yielded a 17.9% performance uplift in FurMark 2's 1080p benchmark."
So what: An overclocker used Claude Code to find a power limit hidden in a graphics card's firmware that had beaten him for three years, which shows AI digging through machine code no manual explains.
Aim: interest
Funny line: His graphics card had been quietly holding back for three years, and it took an AI to read its diary.
- A graphics card had a secret speed limit nobody documented.
- One overclocker failed to find it for three years.
- Claude Code built him a tool to read the card's firmware.
- The limit: 37.5 watts, raised to 50, and 17.9% more speed.
- What this shows about AI reading the code inside the machines we buy.
Source: SkatterBencher, Claude fixed my RTX 3050 (3 Dec 2026) https://skatterbencher.com/2026/12/03/claude-fixed-my-rtx-3050/

Score: scale, fun_consume, fun_produce

## fri/71ed580c-afb5-46db-aca1-4ac83dad6f37

Headline: Forrester: most CIOs will miss their AI return targets.
Hook: Forrester, the research firm many technology chiefs buy their forecasts from, says more than half of CIOs will miss their AI return targets in 2027 even as AI takes about a fifth of tech spending. For a leader, the question at the next budget meeting changes from how many staff use AI to what it paid back.
What happened: Forrester analyst Ashutosh Sharma: "In 2027, the AI conversation will shift from experimentation and adoption to control, accountability, and measurable value."
So what: Forrester expects more than half of chief information officers to miss their AI return targets in 2027, so the question bosses ask about AI is moving from how many people use it to what it pays back.
Aim: interest
Funny line: Everyone bought the gym membership; the research firm is now checking who actually lost weight.
- Everyone bought AI. Most will not hit the return they promised.
- What a return target is, and who set it.
- Why usage counts are easy and returns are hard.
- What bosses will ask for instead: outcomes, redeployed people, proof.
- What this shows about the gap between using AI and earning from it.
Source: CXOToday, Forrester 2027 predictions: more than half of CIOs will miss AI ROI targets (Nov 2026) https://cxotoday.com/ai/forrester-2027-predictions-more-than-half-of-cios-will-miss-ai-roi-targets-as-adoption-scales/

Score: scale, fun_consume, fun_produce

## fri/55089fbd-c330-4771-8cea-959d15bd79b1

Headline: A lesson from Salesforce: how to read an AI sales number, a checklist.
Hook: Here is a tip for any buyer: Salesforce reported 7.2 billion units of AI agent work in its December results and left out the Agentforce revenue figure it gave in August. For a business buying agent software, the number a vendor chooses to show is the first clue to what it would rather not.
What happened: Salesforce Q3 FY27 results, 2 Dec 2026: 7.2 billion Agentic Work Units reported; no Agentforce ARR figure, which the August release had given as exceeding $1.5 billion.
So what: Salesforce stopped reporting how much money its AI agent product brings in and reported 7.2 billion units of agent work instead, so a buyer reading AI sales numbers needs to check which number a company chose to show.
Aim: interest
Funny line: Salesforce stopped counting the money and started counting how busy the robots look.
- Salesforce used to tell you what its AI agents earn. This quarter it did not.
- What it reported instead: 7.2 billion units of agent work.
- What a work unit is, and why it is easier to grow than revenue.
- The last revenue figure: over $1.5 billion in August.
- What this shows about reading AI numbers in a results release.
Source: Salesforce newsroom, Q3 fiscal 2027 results (2 Dec 2026) https://www.salesforce.com/news/?p=97278

Score: scale, fun_consume, fun_produce

## fri/73de974b-305f-46df-bc4d-815493173529

Headline: AI named a 200-year-old sketchbook's artist in 22 minutes.
Hook: Historian Mark Humphries gave GPT-6.2 Astra an anonymous 1808 sketchbook from Yale, and in 22 minutes it named a French aristocrat as the likely artist by matching his travels to a fur trader's diary. For any business that pays experts to dig through records, the digging just got very fast and the checking still needs a person.
What happened: The Decoder, 29 Nov 2026: "The model connected scattered clues from publicly available historical sources in just 22 minutes." "Humphries then confirmed the hypothesis using a travel diary."
So what: An AI named the likely artist of an anonymous 1808 sketchbook in 22 minutes, a question that had sat unsolved in a Yale archive, so experts in any field can see what changes when a machine can join clues across scattered records.
Aim: interest
Funny line: A French aristocrat hid his hobby for 218 years and an AI found him before lunch.
- Nobody knew who drew a sketchbook from 1808.
- An AI read the pages and named a French aristocrat in 22 minutes.
- How: it matched where he was to a fur trader's diary and a letter.
- A historian checked it against a travel diary, and it held.
- What this shows about what experts do when the clue-joining is fast.
Source: The Decoder, AI's 22-minute archive find has historians wondering (29 Nov 2026) https://the-decoder.com/ais-22-minute-archive-find-has-historians-wondering-whether-their-math-moment-has-arrived/

Score: scale, fun_consume, fun_produce

## fri/6714c7ee-915b-42e3-82cb-5cf72519f7ec

Headline: Neon paid a human to paint AI's mistakes by hand.
Hook: The studio Neon released a poster for its OpenAI film Artificial that people took for sloppy AI art, then showed illustrator Mike Thompson painting every glitch by hand. For any brand, it shows that looking AI-made is now a style the public reads at a glance.
What happened: Creative Bloq, 21 Nov 2026, on the Artificial poster: "But it has a surprising secret." The poster carries a small tag reading "Artwork made by Humans"; Neon credited illustrator Mike Thompson and Gravillis.
So what: The film studio Neon paid a human illustrator to paint a poster that looks like bad AI on purpose, so any brand can see that looking AI-made is now a style the public recognises, for better and worse.
Aim: humour
Funny line: The most expensive AI slop of the year was painted by a human with a brush.
- A film poster looked like AI slop. A human painted every mistake.
- Who: illustrator Mike Thompson and the studio Gravillis, for Neon.
- Why fake AI on purpose: the film is about OpenAI.
- The reveal: a video of the painting, and a tag, made by humans.
- What this shows about what AI-made now signals to an audience.
Source: Creative Bloq, This movie poster is one big AI slop Easter egg hunt (21 Nov 2026) https://www.creativebloq.com/news/this-movie-poster-is-one-big-ai-slop-easter-egg-hunt

Score: scale, fun_consume, fun_produce

## tue/pangram

Hook: A startup just raised $50 million to spot AI writing.
What happened: Pangram, 3 Dec 2026: "We intend to use this funding to push the frontier of AI detection for text, images, and now video."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: AI wrote the report, AI checked the report, and the only human in the loop signed the cheque.
Source: Pangram, Series A announcement (3 Dec 2026) https://www.pangram.com/blog/series-a

Score: fun_consume, fun_produce, utility

## tue/aiclicks

Hook: Google now shows publishers how many clicks its AI sends.
What happened: Search Engine Journal, 1 Dec 2026: "Sites worldwide can now see their clicks and click-through rate from AI Overviews and AI Mode in Search Console".
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: Google's AI read your website, answered the question, and now sends you a polite report on how few people it sent along.
Source: Search Engine Journal, Google Search Console adds AI Overviews and AI Mode clicks (1 Dec 2026) https://searchenginejournal.com/google-search-console-ai-overviews-ai-mode-clicks/599547/

Score: fun_consume, fun_produce, utility

## tue/tokencaps

Hook: Four big companies, four ways to ration their staff's AI.
What happened: 404 Media: Accenture tells employees they can now spend only $29 on Claude per month.
Format: Voiceover short, 9:16, about 60 seconds, motion graphics over the source pictures
Aim: humour
Funny line: The future of work arrived, and it came with a pocket-money allowance of $29 a month.
Source: 404 Media, Accenture tells employees they can now spend only $29 on Claude per month https://www.404media.co/accenture-tells-employees-they-can-now-spend-only-29-on-claude-per-month/

Score: scale, fun_consume, fun_produce

## tue/superstars

Hook: Harvard found AI helped the biggest companies most.
What happened: HBS Working Knowledge, 18 Nov 2026: "A large superstar firm is, among other things, an expensive machine for moving information."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: Everyone said AI would help the little guy, and then it went and sat next to Visa.
Source: Harvard Business School Working Knowledge, Why gen AI gives superstar companies an even bigger edge (18 Nov 2026) https://www.library.hbs.edu/working-knowledge/why-gen-ai-gives-superstar-companies-an-even-bigger-edge

Score: fun_consume, fun_produce, utility

## tue/agentdebate

Hook: Companies asking 25 AI agents for opinions get one opinion.
What happened: arXiv 2611.37216, 27 Nov 2026: groups lost more stance variance than solo agents in "98 of 108 runs, although solo agents already lost 44% of their variance on average."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: Companies built a panel of 25 AI experts and invented groupthink with extra steps.
Source: arXiv 2611.37216, Redundancy Is Not Independence: Measuring and Delaying Opinion Homogenization in Multi-Agent LLM Systems (27 Nov 2026) https://arxiv.org/abs/2611.37216

Score: fun_consume, fun_produce, utility

## tue/tplmichael

Hook: Michael Scott celebrates the outage as paper's comeback
What happened: An AI-made scene from The Office has Michael Scott celebrating a Microsoft outage as paper's big comeback. It becomes the office the day the AI tools go down, in the reader's world.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: The only person at the firm happy when the AI tools went down.
Source: Your Instagram inspo sheet: evolving.ai, Michael Scott on the Microsoft outage https://www.instagram.com/evolving.ai/reel/DfsD6JLg_g4/

Score: fun_consume, fun_produce

## tue/tplhuang

Hook: Jensen Huang dropped into an Austin Powers scene
What happened: An AI-made parody drops Nvidia's chief executive into an Austin Powers scene, with jokes about GPU prices and the stock market. It becomes the week an OpenAI miss knocked the chip stocks.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: Nvidia's boss reading the OpenAI revenue headline on 4 December.
Source: Your Instagram inspo sheet: evolving.ai, Jensen Huang meets Austin Powers https://www.instagram.com/evolving.ai/reel/Dfp0O3GghPP/

Score: fun_consume, fun_produce

## tue/tplrobot

Hook: A store robot lunges at the man who pushed it
What happened: A humanoid store robot called Syoma lunges at a customer who pushed it, until staff pull it away. It becomes an AI agent the moment someone cuts its budget.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: The AI agent when finance tells it about the $29 monthly cap.
Source: Your Instagram inspo sheet: evolving.ai, the Syoma robot in a Russian store https://www.instagram.com/evolving.ai/reel/DcyKz5MT3RF/

Score: fun_consume, fun_produce

## tue/tplmoney

Hook: Vince McMahon struts in to Here Comes the Money
What happened: Wrestling boss Vince McMahon struts to the ring to his Here Comes the Money theme. It becomes the security firm walking in to sell a babysitter for AI agents.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: Security vendors arriving the week after companies let AI agents run on their own.
Source: TikTok, #memetemplate: Here comes the money https://www.tiktok.com/@flurrist/video/7253512441957502213

Score: fun_consume, fun_produce

## thu/trustcalibrate

Hook: MIT: an AI that agrees with you can hurt companies.
What happened: MIT News, 30 Nov 2026: "Where you deploy matters and with AI, one size does not fit all." Calibrating trust boosted team performance by 2.6 percentage points.
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: You asked for a second opinion and got your own, read back in a nicer font.
Source: MIT News, A new model helps AI and humans team up effectively (30 Nov 2026) https://news.mit.edu/2026/new-model-helps-ai-and-humans-team-up-effectively-1130

Score: fun_consume, fun_produce, utility

## thu/modelrouting

Hook: Companies are paying top prices for easy AI questions.
What happened: The Register, 1 Dec 2026: HPE's routing "selects models according to customer policies on quality, performance, and cost".
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: Companies are paying top-model prices to ask AI to fix a typo.
Source: The Register, HPE gives private AI agents tighter reins and a spending limit (1 Dec 2026) https://www.theregister.com/on-prem/2026/12/01/hpe-gives-private-ai-agents-tighter-reins-and-a-spending-limit/5313652

Score: fun_consume, fun_produce, utility

## thu/openmodels

Hook: When is a free AI model enough for your business?
What happened: TechBytes, Dec 2026, summarising Hugging Face's Fall 2026 report: 3M+ public models, 1M+ datasets, 1.5M+ Spaces.
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: Three million free AI models, and most companies still pay for the one their cousin recommended.
Source: TechBytes, State of Open Source on Hugging Face: Fall 2026 (Dec 2026) https://techbytes.app/posts/state-of-open-source-on-hugging-face-fall-2026/

Score: fun_consume, fun_produce, utility

## thu/borrowedskill

Hook: A consulting firm's staff aced data science until ChatGPT left.
What happened: Nature Human Behaviour, 26 Oct 2026 (Wiles et al.): consultants using ChatGPT scored higher on unfamiliar data-science tasks; without the tool they showed little evidence of outperforming the control group.
Format: Voiceover short, 9:16, about 60 seconds, motion graphics over the source pictures
Aim: interest
Funny line: BCG's consultants became data scientists for exactly one afternoon.
Source: Towards Data Science, ChatGPT boosted consultants' scores, not their knowledge (on Wiles et al., Nature Human Behaviour, 26 Oct 2026) https://towardsdatascience.com/chatgpt-boosted-consultants-scores-not-their-knowledge/

Score: scale, fun_consume, fun_produce

## thu/kreamotion

Hook: This free tool animates designers' charts with code, not frames.
What happened: Alpha Signal, 26 Nov 2026: "Krea launched Krea Motion, a free browser-based AI motion graphics editor."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: The AI finally learned to animate a chart without making the numbers melt.
Source: Alpha Signal, Krea Motion lets AI agents build browser animations from code (26 Nov 2026) https://alphasignal.ai/news/krea-motion-lets-ai-agents-build-browser-animations-from-code

Score: fun_consume, fun_produce, utility

## thu/tplkurt

Hook: Kurt Angle stares in silence to sad piano
What happened: Wrestler Kurt Angle stands still and stares, saying nothing, while sad piano plays. It becomes the quiet face of a finance team reading this month's AI bill.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: The finance team opening the AI usage invoice in week four of the quarter.
Source: TikTok, #memetemplate: Kurt Angle watching https://www.tiktok.com/@flurrist/video/7323983261481405702

Score: fun_consume, fun_produce

## thu/tpldicaprio

Hook: DiCaprio whips a cheering office into a frenzy
What happened: Leonardo DiCaprio, as the stockbroker in The Wolf of Wall Street, works a cheering crowd of staff into a frenzy. It becomes the vendor's keynote about AI agents, in the reader's world.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: The AI vendor's keynote, right before the slide about pricing per agent.
Source: TikTok, #memetemplate: Leonardo DiCaprio and the crowd https://www.tiktok.com/@flurrist/video/7272749964328013061

Score: fun_consume, fun_produce

## thu/tplklopp

Hook: Klopp sprints the touchline in pure joy
What happened: Football manager Jurgen Klopp sprints down the touchline in wild joy after a goal. It becomes a team lead the moment the AI finally passes the test it failed all week.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: When the AI finally matches the old system on one request out of four.
Source: TikTok, #memetemplate: Jurgen Klopp running celebration https://www.tiktok.com/@restarsiv/video/7580395011477474568

Score: fun_consume, fun_produce

## thu/tplmourinho

Hook: Mourinho's smug told-you-so on the touchline
What happened: Football manager Jose Mourinho reacts on the touchline with a smug, knowing look. It becomes the one colleague who said the AI budget would run out.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: The one person in the budget meeting who asked how AI was billed.
Source: TikTok, #memetemplate: Jose Mourinho https://www.tiktok.com/@grzealy.doksli/video/7567212444611874066

Score: fun_consume, fun_produce

## sat/goodnews

Hook: Four teams got weeks of work done in days.
What happened: AI turned weeks of work into days for four teams this week: HR staff, a stock exchange, drug scientists and colleagues who share no language. Each story names who it helped and how.
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: The office calendar finally got the week off.
- LTM's HR agent answers 80,000 staff a month.
- 93% of SIX's 4,500 staff used AI within a month.
- Gilead's scientists get AI help on five drug targets.
- Google Meet now translates speech live in 70 languages.
Source: Each story's own source https://www.microsoft.com/en/customers/story/27781-ltm-microsoft-copilot-studio

Score: scale, fun_produce, uplift

## sat/makers

Hook: Four small businesses got a hand from AI.
What happened: AI gave four small businesses a hand this week: an indie film label, a voice actor, 25,500 first-time founders and a Washington vegetable farm. Each story names who it helped and how.
Format: Good-news carousel, 6 cards, 4:5
Aim: humour
Funny line: A voice actor now earns money while she sleeps, which is technically talking in her sleep.
- A film-maker premiered his debut on a new AI-assisted film label.
- A voice actor earns $4,500 a month renting her AI voice.
- 25,500 new founders made their first sale over Black Friday.
- Washington farmers plan irrigation and paperwork with AI.
Source: Each story's own source https://www.prnewswire.com/news-releases/planet-classroom-launches-dreammade-a-new-ai-assisted-film-label-with-premiere-of-the-creator-302953475.html

Score: scale, fun_produce, uplift

## sat/services

Hook: AI made four public services a little lighter.
What happened: AI made four public services a little lighter this week: social workers in Nottingham, state translators in Minnesota, the people who draw blood and 150 people with sight loss in Hyderabad.
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: A robot learned to take blood, so at last something in healthcare is happy to see a needle.
- Nottingham care staff cut write-ups from 6.9 hours to 2.3.
- 150 people with sight loss got AI glasses that read aloud.
- One phlebotomist can now supervise three blood-draw robots.
- Minnesota translators finish weeks of work in two days.
Source: Each story's own source https://westbridgfordwire.com/nottingham-city-council-approves-275000-ai-deal-for-care-and-housing-teams

Score: scale, fun_produce, uplift

## sat/money

Hook: Charities and newsrooms got paid by AI this week.
What happened: Charities, newsrooms and shoppers came out ahead this week: Apple now pays 20 newsrooms when Siri quotes them, the OpenAI Foundation is paying engineers to work inside charities, AWS backed 28 nonprofits, and agent shoppers found a bargain.
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: For once the money in AI went somewhere other than a data centre.
- AI agents shopped for a third of first-time buyers on Black Friday.
- Apple will pay over 20 newsrooms when Siri uses their work.
- OpenAI's foundation will pay AI engineers to work inside charities.
- 28 nonprofits won AWS grants to build AI for their causes.
Source: Each story's own source https://theaiinsider.tech/2026/12/03/openai-foundation-commits-100-million-to-help-social-sector-groups-build-ai-tools/

Score: scale, fun_produce, uplift

## sat/science

Hook: A quantum proof and a robot chemist made it count.
What happened: An 18-year-old quantum puzzle closed, a robot chemist ran 384 experiments in a month, car engineers got crash results in seconds, and a study found purposeful AI users feel better. Each was checked by people.
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: An 18-year-old maths problem met an AI and lasted three days.
- A young lab's AI settled an 18-year-old quantum question.
- An AI and a robot lab found new chemistry in a month.
- Stellantis engineers test a crash model that answers in seconds.
- People who use AI on purpose report better wellbeing.
Source: Each story's own source https://techcrunch.com/2026/11/30/ai-is-close-to-making-real-world-scientific-discoveries-on-its-own/

Score: scale, fun_produce, uplift
