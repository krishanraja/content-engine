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

## wed/5872237d-c32c-47e1-a692-d2b7bdaab3b2

Headline: Anthropic's AI rebuilt the firm's own front door in about a week.
Hook: Anthropic says its own AI wrote the first version of the service every customer request passes through in about a week, and the new code uses about 70% less CPU per request.
What happened: Anthropic, 25 Nov 2026: "Verification, not generation, had become the bottleneck."; InfoWorld, 25 Nov 2026: "When Anthropic decided to port its Messages API from Python to Rust, Claude wrote the code in about a week."
So what: Anthropic's AI wrote a new version of the service every Claude customer calls in about a week, and the hard part was proving it worked: for any leader budgeting an AI build, checking is now the slow and costly step.
Aim: interest
Funny line: The AI wrote it in a week. Everyone else spent the following months marking its homework.
- Claude rewrote the service Anthropic's customers call, in about a week.
- The new version uses far less computing power.
- How they proved it: old and new code answering the same request side by side.
- Why checking took longer than writing.
- What this shows about where the time goes when AI writes the code.
Source: Anthropic, migrating our API to Rust (25 Nov 2026) https://www.anthropic.com/research/migrating-api-to-rust

Score: scale, fun_consume, fun_produce

## fri/087ad04d-aad1-4560-b51f-c1f21ccfedf1

Headline: A study by the AI company Anthropic found how much people use its AI has no link with how they feel.
Hook: New research, a study of about 2,000 people published on 2 December, found the amount they used Anthropic's AI had no discernible link with their wellbeing, and deliberate use did.
What happened: Anthropic, 2 Dec 2026: "How much people used Claude.ai had no discernible link with their wellbeing"; Al Jazeera, 3 Dec 2026: "users who turned to AI for specific tasks, rather than out of habit, reported greater wellbeing".
So what: Anthropic found that how much people used Claude had no link with how they felt, while using it on purpose did: a business dashboard that counts hours of AI use is measuring the wrong thing.
Aim: interest
Funny line: Using it more turned out not to be the same as it doing you good, which is also true of meetings.
- More AI use had no link with how people felt.
- Using it on purpose did.
- Why hours of use is the number companies count.
- Where the claim behind those dashboards and the reality part.
Source: Anthropic, wellbeing and AI use (2 Dec 2026) https://www.anthropic.com/research/wellbeing-ai-use

Score: scale, fun_consume, fun_produce

## fri/fc5a8826-c8b3-4b72-bd9a-3b168e17b6a7

Headline: MIT: an AI that agrees with you can make your decision worse.
Hook: MIT researchers found on 30 November that when people miss how much an AI already knows what they know, a business's human and AI team can do worse than either would alone.
What happened: MIT News, 30 Nov 2026: "the team will perform worse than either would on their own."; Pulse 2.0, 3 Dec 2026: "Calibrating trust improved team performance by 2.6 percentage points, with larger gains for more capable models."
So what: MIT found that when people miss how much an AI already knows what they know, they count its agreement as proof and the pair can do worse than either alone: in a business, an AI's second opinion is often your own opinion back.
Aim: interest
Funny line: Asking an AI to check your thinking can be like asking your reflection whether you look good.
- Asking an AI to check your thinking can make the answer worse.
- Why: it often knows what you know, so its agreement is an echo.
- People count that echo as a second opinion.
- Calibrating trust added 2.6 points in MIT's quiz test.
- Where the claim that people plus AI beat either and the reality part.
Source: MIT News, a new model helps AI and humans team up effectively (30 Nov 2026) https://news.mit.edu/2026/new-model-helps-ai-and-humans-team-up-effectively-1130

Score: scale, fun_consume, fun_produce

## tue/aishoppers

Hook: Adobe: shoppers sent by AI chatbots bought from retailers 72% more often on Cyber Monday.
What happened: Adobe, 1 Dec 2026: "On Cyber Monday, AI traffic converted 72% better (visits that result in purchases) than non-AI traffic."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: The chatbot does the browsing, and you get the customer who has already made up their mind.
Source: Adobe, US Cyber Monday hits record (1 Dec 2026) https://news.adobe.com/news/2026/12/us-cyber-monday-hits-record

Score: fun_consume, fun_produce, utility

## tue/dotsplus

Hook: OpenAI's ChatGPT Dots now keep working between your chats, for $20 a month, on business plans too.
What happened: OpenAI, 2 Dec 2026: "Dots are now available globally on Plus, Pro, Business Standard, and Business Premium plans".
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: It is the first colleague who keeps working after you close the laptop, and you can see exactly what it is up to.
Source: OpenAI, bringing Dots to more people in ChatGPT (2 Dec 2026) https://openai.com/index/bringing-dots-to-more-people-in-chatgpt/

Score: fun_consume, fun_produce, utility

## tue/cioroi

Hook: Forrester, the research firm: more than half of CIOs will miss their AI return targets in 2027.
What happened: Forrester: "More than half of CIOs will miss their AI-related ROI targets in 2027."; Lapaas Voice, 30 Nov 2026: "This means CIOs will need to demonstrate more than the number of employees using AI tools or the number of projects launched."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: The AI budget was a great success: everyone logged in.
Source: Forrester, Predictions 2027: the seat at the table (27 Oct 2026) https://www.forrester.com/blogs/predictions-2027-the-seat-at-the-table-comes-with-a-few-surprises/

Score: fun_consume, fun_produce, utility

## tue/awsquick

Hook: Amazon is building office documents for a firm's staff and AI agents to share.
What happened: About Amazon, 30 Nov 2026: "Quick Docs will be available in preview for customers starting in December."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: Your next co-author on the quarterly report may not need a desk.
Source: About Amazon, AWS Quick's new AI-native productivity tools (30 Nov 2026) https://www.aboutamazon.com/news/aws/aws-quick-ai-for-work

Score: fun_consume, fun_produce, utility

## tue/c3code

Hook: C3.ai, the software company, dropped its yearly forecast as it switched to pay-per-use.
What happened: C3.ai 8-K, 2 Dec 2026: "withdrawing its previously-issued guidance for full-year fiscal 2027."; The Motley Fool, 3 Dec 2026: "stock is sinking, down 29.5% as of 12:26 p.m. ET on Thursday, Dec. 3".
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: The company that sells forecasting software has stopped forecasting itself.
Source: C3.ai 8-K, Exhibit 99.1, second-quarter fiscal 2027 results (2 Dec 2026) https://www.sec.gov/Archives/edgar/data/1577526/000157752626000186/ex991-fy27xq2earnings.htm

Score: fun_consume, fun_produce, utility

## tue/fiftybillion

Hook: OpenAI earns $50 billion a year. The market: disappointing.
What happened: Crypto Briefing, 4 Dec 2026: "OpenAI finished November with an annualized revenue run rate of approximately $50 billion."; CNBC, 4 Dec 2026: "Among neoclouds, CoreWeave declined 12.23%, Nebius fell 11.49% and Iren dopped 11.17% Friday."; CNBC, 4 Dec 2026, headline: "OpenAI trails Q4 revenue target, WSJ reports"
Format: Static meme, 2 panels, 4:5, held to the card standard
Aim: humour
Funny line: Fifty billion dollars a year, delivered with the energy of a school report that says 'could try harder'.
Source: CNBC, OpenAI trails Q4 revenue target, WSJ reports (4 Dec 2026) https://www.cnbc.com/2026/12/04/openai-revenue-target-wsj.html

Score: scale, fun_consume, fun_produce

## tue/tplexpecting

Hook: Finance opening the AI bill after switching to the cheaper model
What happened: A man stares at a screen and says he was not expecting it to be that good. It becomes the moment a cheaper AI bill or a pilot's results land better than anyone budgeted for.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: Finance opens the AI bill after switching to the cheaper model and is quietly moved.
Source: TikTok, #memetemplate https://www.tiktok.com/@viralgreenscreenhub/video/7646831272802782486

Score: fun_consume, fun_produce

## tue/tpllaugh

Hook: The sales team when the AI agent says the deal is basically closed
What happened: A man laughs so hard he can barely breathe. It becomes the sales team hearing the AI agent say the deal is basically closed.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: The AI was certain the deal was closed. The customer had not replied since March.
Source: TikTok, #memetemplate https://www.tiktok.com/@viralgreenscreenhub/video/7711722831771487510

Score: fun_consume, fun_produce

## tue/tpltverror

Hook: The customer service chatbot when a customer asks for a refund instead of a recommendation
What happened: A television glitches and freezes on an error screen. It becomes the customer service chatbot meeting a customer who wants a refund instead of a recommendation.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: The chatbot can recommend 400 products and cannot process one refund.
Source: TikTok, #memetemplate https://www.tiktok.com/@funnyvide.o/video/7691987750219681045

Score: fun_consume, fun_produce

## thu/aiinbox

Hook: Gmail's AI Inbox has reached Google Workspace's small-business plans.
What happened: Google Workspace, 2 Dec 2026: "AI Inbox in Gmail is now available to Google Workspace Plus, Standard, and Starter business plans"; "Vids now generates AI video clips up to 15 seconds with greater speaking realism and improved image reference quality."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: Your inbox has started writing your to-do list, which is only fair, since it caused most of it.
Source: Google Workspace blog, December drops: AI Inbox in Gmail and more (2 Dec 2026) https://workspace.google.com/blog/product-announcements/december-workspace-drops-ai-inbox-in-gmail-longer-sharper-videos-in-vids-one-prompt-deck-editing-in-slides-and-more

Score: fun_consume, fun_produce, utility

## thu/claudethreads

Hook: Anthropic's Claude now splits one request into threads at once, on its business plans.
What happened: Claude Help Center, 30 Nov 2026: "users say what needs to be done in one conversation, and Claude starts a thread for each piece."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: You ask once, and four of it get to work, which is more than most project kick-off meetings achieve.
Source: Claude Help Center, projects for Team and Enterprise (30 Nov 2026) https://support.claude.com/en/articles/18672918

Score: fun_consume, fun_produce, utility

## thu/gemlive

Hook: Google's voice AI now answers in 0.39 seconds on its Gemini platform.
What happened: Google, 2 Dec 2026: "Cuts time to first audio by over 3x compared to Gemini 3.8 Live."; Let's Data Science, 2 Dec 2026: "Initial latency falls to 0.39 seconds, from over a second in the previous generation."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: The AI now replies faster than most of us find the unmute button.
Source: Google, Gemini 4 Live and Gemini 4 Live Translate (2 Dec 2026) https://blog.google/innovation-and-ai/models-and-research/gemini-models/gemini-4-live-gemini-4-live-translate/

Score: fun_consume, fun_produce, utility

## thu/qwenfree

Hook: Alibaba gave away an AI a business can run on its own servers.
What happened: Qwen model card: "Number of Parameters: 35B with 3B activated, plus 20B n-gram embedding and 2B MTP"; The Standard, 4 Dec 2026: "matching the hundred-billion-parameter Qwen3.8-Flash in certain capabilities."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: 35 billion parts, 3 billion at work at any moment: a staffing ratio some offices will recognise.
Source: Qwen, Qwen4-35B-A3B model card on Hugging Face (Dec 2026) https://huggingface.co/Qwen/Qwen4-35B-A3B

Score: fun_consume, fun_produce, utility

## thu/workunits

Hook: Salesforce, the software company, gave no revenue figure for its AI agents this quarter.
What happened: Salesforce, 2 Dec 2026: "15.2 billion Agentic Work Units (\"AWUs\") delivered to date across the Salesforce Platform, with 7.2 billion in Q3"; Let's Data Science, 3 Dec 2026: "The release text contains no Agentforce annual recurring revenue figure."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: Billions of units of work, and the one number missing is the one with a dollar sign.
Source: Salesforce, record third quarter fiscal 2027 results (2 Dec 2026) https://investor.salesforce.com/news/news-details/2026/Salesforce-Delivers-Record-Third-Quarter-Fiscal-2027-Results/default.aspx

Score: fun_consume, fun_produce, utility

## thu/talkcosts

Hook: Amazon's AI charges $1 to listen and $3 to talk.
What happened: CNBC, 1 Dec 2026: "On Bedrock, Ergo costs $1 per million input tokens and $3 per million output tokens"; Amazon, 1 Dec 2026: "Trainium3 handles prefill, and the new chip takes over the decode step, speeding up token generation significantly."
Format: Static meme, 2 panels, 4:5, held to the card standard
Aim: humour
Funny line: Amazon's AI has the same pricing model as every consultant: listening is cheap, opinions cost extra.
Source: CNBC, AWS Ergo open-weight AI model (1 Dec 2026) https://www.cnbc.com/2026/12/01/aws-ergo-open-weight-ai-model.html

Score: scale, fun_consume, fun_produce

## thu/tpldogzen

Hook: The one colleague who never opened the AI training deck and is somehow fine
What happened: A dog sits cross-legged with its eyes closed, perfectly calm. It becomes the colleague who never opened the AI training deck and is somehow fine.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: The firm spent a quarter on AI training, and the calmest person in the office skipped it.
Source: TikTok, #memetemplate https://www.tiktok.com/@viralgreenscreenhub/video/7709237585528229142

Score: fun_consume, fun_produce

## thu/tplwaiting

Hook: Every manager when the AI tool adds a button to switch it off
What happened: A man leaps up shouting that he has been waiting for this. It becomes the finance director when the AI supplier finally shows a revenue number.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: Seven billion work units later, the finance director just wanted to know what they cost.
Source: TikTok, #memetemplate https://www.tiktok.com/@viralgreenscreenhub/video/7650275114960948502

Score: fun_consume, fun_produce

## sat/goodnews

Hook: Four businesses AI paid off for in the busiest shopping week of the year.
What happened: A shop assistant that turned chats into sales, a two-person marketing team running like a big one, an online store whose AI answered half its customers, and a magazine publisher with £11 million of new income. Four real business wins from the busiest shopping week of the year, each with who it helped.
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: Everyone said AI would ruin Black Friday. These four used it to have a very good one.
- THG's AI shop assistant turned chats into sales.
- Klaviyo's AI earned brands $50 million in a week.
- Kogan's AI answered half its customers' questions.
- A magazine publisher's new AI ad product earned £11 million.
Source: Each story's own source https://retailtimes.co.uk/?p=192190

Score: scale, fun_produce, uplift

## sat/timeback

Hook: Four teams AI gave hours back to this week.
What happened: A small bank that gave its teams 87,000 hours back, a cancer centre's phone line that frees nurses for patients, a law firm that pays its lawyers to build AI tools, and self-driving lorries hauling cement across Texas. Four real stories of AI giving people time for the work only they can do.
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: The AI did the paperwork, and the humans went back to the jobs they were hired for.
- A small bank gave its teams 87,000 hours back.
- A cancer centre's AI phone line frees nurses for patients.
- A Wall Street law firm pays its lawyers to build AI tools.
- Self-driving lorries now haul cement across Texas.
Source: Each story's own source https://claude.com/customers/mvb-bank

Score: scale, fun_produce, uplift

## sat/smallteams

Hook: AI took the paperwork off NHS clinicians and answered Ghana's farmers this week.
What happened: NHS clinicians finishing assessments 55% faster with AI notes, a development bank answering farmers' questions with an AI adviser, and a games platform where 230 titles shipped before launch day. Three real stories of AI taking the waiting out of a service, with a fourth to find.
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: The paperwork took 112 minutes less, which is roughly one NHS car park queue.
- NHS clinicians finish assessments 55% faster with AI notes.
- Ghana's development bank brings an AI adviser to farmers.
- A hundred game makers shipped 230 games with AI.
Source: Each story's own source https://decrypt.co/384352/the-sandbox-studio-launches-enabling-creators-to-turn-prototypes-into-published-monetizable-multiplayer-games

Score: scale, fun_produce, uplift

## sat/measured

Hook: NEC, Zendesk and Outset measured what AI took off their hands.
What happened: NEC gave its finance work to AI agents and the workload fell to a seventh, Zendesk's best customers let AI resolve up to 90% of support, and Outset's AI interviewers have talked with customers for 10 million minutes. Three real results, and the one thing each measured first.
Format: Good-news carousel, 6 cards, 4:5
Aim: utility
Funny line: The finance team is now mostly agents, and the agents' expenses are suspiciously tidy.
- NEC handed its finance work to AI agents, and the workload shrank.
- At Zendesk's top customers, AI agents resolve up to 90% of support.
- AI interviewers have talked with customers for 10 million minutes.
Source: Each story's own source https://fortune.com/2026/12/03/nec-div-run-by-ai-agents/

Score: scale, fun_produce, uplift

## sat/unlikely

Hook: AI helped a schoolboy, a village, a dance team and four artists make something real.
What happened: A 14-year-old hired by GitHub's former boss, a Cretan mountain village teaching voice AI its dialect, a Tokyo dance team writing its own stage music and four artists opening a free show in Los Angeles. Four real, unlikely wins from this week.
Format: Good-news carousel, 6 cards, 4:5
Aim: humour
Funny line: The village butcher writes song lyrics on his meat paper, and now the AI speaks his dialect too.
- GitHub's former boss hired a 14-year-old who builds with AI.
- A Cretan village taught voice AI its dialect in 100 hours.
- A Tokyo dance team made its own stage music with AI.
- Four artists from an AI residency opened a free LA show.
Source: Each story's own source https://www.businessinsider.com/thomas-dohmke-entire-14-year-old-ai-intern-github-coding-2026-12

Score: scale, fun_produce, uplift
