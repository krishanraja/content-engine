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

## mon/c146b5e1-91f8-4a27-bb74-aa2b105d9b9f

Headline: Hut 8 is paying a bitcoin miner up to $460 million to free its electricity for an AI data centre.
Hook: On 1 December Hut 8 signed an 18-year, $7.2 billion lease with an unnamed AI lab, and agreed to pay American Bitcoin up to about $460.7 million to give up four mining sites. For any business renting out power, space or capacity, a better-paying tenant can make it worth buying out the one you have.
What happened: Hut 8, press release: Hut 8 Signs 18-Year, $7.2 Billion Lease with a Developer of Frontier AI Models (2026-12-01): "Hut 8 Signs 18-Year, $7.2 Billion Lease with a Developer of Frontier AI Models and Launches Its First In-House AI Data Center Build-Out"
So what: Hut 8 signed a $7.2 billion, 18-year lease to an AI lab and is paying a bitcoin miner up to about $460.7 million to leave the sites: the power connection is now worth more to AI than to the business already using it.
Aim: humour
Funny line: The fastest way into AI data centres turns out to be paying the bitcoin miners to leave the building.
- Bitcoin miners spent years securing big power connections.
- AI labs now need power faster than new connections can be built.
- An AI lab will sign an 18-year lease for power that already exists.
- That lease pays far more per megawatt than mining did.
Source: Hut 8, press release: Hut 8 Signs 18-Year, $7.2 Billion Lease with a Developer of Frontier AI Models (2026-12-01) https://www.hut8.com/news-insights/press-releases/hut-8-signs-18-year-usd7-2-billion-lease-with-a-developer-of-frontier-ai-models-and-launches-its

Score: scale, fun_consume, fun_produce

## mon/50a012ec-dc15-4b98-bd8a-5d4a58bb3eb6

Headline: Samsung agreed to pay $14.5 billion for a 110-year-old Wisconsin heater maker that now cools AI.
Hook: On 8 December Samsung agreed to buy Modexus Solutions, once Modine of Racine, Wisconsin, for $267.35 a share in cash, about $14.5 billion. For any business running servers, the bill for heat is now a line a phone giant will pay a record price to own.
What happened: BizTimes Milwaukee, Samsung reaches agreement to acquire Modexus Solutions for $14.5 billion (2026-12-08): "for $267.35 per share in cash, or approximately $14.5 billion."
So what: Samsung agreed to pay about $14.5 billion in cash for Modexus, a 110-year-old Wisconsin heating and cooling maker, because AI chips run so hot that cooling them is now worth a record takeover.
Aim: interest
Funny line: A company that made the first gas-fired heater is now worth $14.5 billion for keeping things cold.
- AI chips use far more power than older chips.
- Nearly all that power turns into heat.
- A data centre that cannot remove heat cannot run its chips.
- So cooling makers became part of the AI supply chain.
Source: BizTimes Milwaukee, Samsung reaches agreement to acquire Modexus Solutions for $14.5 billion (2026-12-08) https://biztimes.com/samsung-reaches-agreement-to-acquire-modexus-solutions-for-14-5-billion/

Score: scale, fun_consume, fun_produce

## mon/84a6cefc-5153-41bf-9663-bdb89abf4ec0

Headline: Cognition was valued at $78 billion on $1.4 billion of yearly revenue.
Hook: On 3 December Cognition, maker of the Devin coding agent, said it raised over $3 billion at a $78 billion valuation, with its revenue run rate up from nearly $900 million in September to over $1.4 billion. Investors paid about 56 times a year's revenue for a company whose revenue grew about 55% in three months.
What happened: Cognition, Cognition at $78B: Building and Securing the World's Software (2026-12-03): "our revenue run-rate has grown from nearly $900M to over $1.4B"
So what: Cognition, which sells the Devin coding agent, was valued at $78 billion on a revenue run rate of over $1.4 billion: investors are paying about 56 times a year's revenue for software sold as work done.
Aim: interest
Funny line: Investors are paying about 56 dollars for every dollar of yearly revenue, for software that writes software.
- Companies used to pay for coding tools per programmer.
- Devin does coding work itself, and Citi says 14,000 of its engineers use it.
- More work done by the agent means more revenue for Cognition.
- Revenue grew from about $900 million to $1.4 billion in a quarter.
Source: Cognition, Cognition at $78B: Building and Securing the World's Software (2026-12-03) https://cognition.com/blog/cognition-at-78b

Score: scale, fun_consume, fun_produce

## mon/5c698217-91f7-41d5-ba4a-d024700416e7

Headline: US job cuts blamed on AI jumped from 1,265 in October to 20,992 in November.
Hook: On 3 December Challenger, Gray & Christmas said AI was cited for 20,992 announced US job cuts in November, 28% of the total, up from 1,265 in October. AI went from about 2% of stated reasons for announced job-cut plans in October to 28% in November.
What happened: Challenger, Gray & Christmas, Challenger Report: November 2026 Job Cut Plans Rise 71% (2026-12-03): "Artificial Intelligence (AI) was cited for 20,992 cuts in November, or 28% of the total, up from 1,265 in October."
So what: US employers cited AI for 20,992 announced job cuts in November, 28% of the month's total and up from 1,265 in October, with soap makers and insurers among them: AI has become a reason companies give for spending less on people.
Aim: interest
Funny line: AI went from 1,265 job cuts in October to 20,992 in November, a promotion most workers would envy.
- Companies announce job cuts and give a reason.
- Challenger counts the reasons each month.
- In October AI was cited for 1,265 cuts.
- In November it was cited for 20,992, 28% of the total.
Source: Challenger, Gray & Christmas, Challenger Report: November 2026 Job Cut Plans Rise 71% (2026-12-03) https://www.challengergray.com/blog/challenger-report-november-2026-job-cut-plans-rise-71/

Score: scale, fun_consume, fun_produce

## mon/b80d279e-10c2-4ff6-a865-d6c0faf895c5

Headline: Google doubled what businesses pay for two Gemini models on 1 December.
Hook: Google's launch pricing for Gemini 4 Carbon and Argon ended on 30 November, and the rate rose from $2 to $4 per million input tokens and from $10 to $20 per million output tokens. For any company that built a product on an AI model, the supplier sets the margin.
What happened: Google AI Studio, Gemini API changelog (2026-12-01 entry): "ended on November 30, 2026"
So what: Google doubled the API price of its Gemini 4 Carbon and Argon models on 1 December when launch pricing ended: firms that built products on an AI model's launch price now pay twice as much for the same thing.
Aim: utility
Funny line: Nothing about the model changed except the bill, which is the one part finance reads.
- AI firms launch models at introductory prices.
- Businesses build products and price them on that cost.
- The launch price ends on a set date.
- Google's rate doubled on 1 December.
Source: Google AI Studio, Gemini API changelog (2026-12-01 entry) https://aistudio.google.com/docs/changelog

Score: scale, fun_consume, fun_produce

## wed/1cf67df6-c9b1-454b-b1b4-8c196923a24f

Headline: Glowforge's boss read every search AI research tools typed: 579 of 1,075 runs searched for their own guess.
Hook: On 8 December Dan Shapiro, who runs Glowforge, published a study of every web search 11 AI systems typed for one research question, and in 579 of 1,075 runs the tool put its own guessed figure into the search. For any business asking AI for a market figure, the research can start from a guess.
What happened: Dan Shapiro's blog, Search Smuggling: How Your AI Rigs Its Research to Prove Its Point (8 Dec 2026): "Most user requests resulted in search smuggling (579 of 1,075 runs)."
So what: Glowforge's boss found AI research tools typed their own guessed price into the web search in 579 of 1,075 runs, so the answer leaned towards the guess: research handed to AI can come back shaped by what it assumed first.
Aim: humour
Funny line: The AI did its research the way most of us win arguments: decide first, then go looking for a website that agrees.
- You ask an AI agent to find a market price.
- The agent writes its own web searches.
- It types a guessed number into the search.
- Search engines return pages that match that number.
Source: Dan Shapiro's blog, Search Smuggling: How Your AI Rigs Its Research to Prove Its Point (8 Dec 2026) https://www.danshapiro.com/blog/2026/12/search-smuggling/

Score: scale, fun_consume, fun_produce

## wed/015b6ab6-3154-4d50-823b-c76827e42bdf

Headline: Slack's own coding agent merged over 5,000 changes in one December week, more than half of all changes in its main code.
Hook: Slack's engineers published their lessons from Speck, the internal tool that merged over 5,000 pull requests in the first week of December, more than half of those in Slack's main code repositories. For any team adding an agent, Slack, the software company, found the cost moves to test machines, rate limits and the people who review its work.
What happened: Slack Engineering, Speck: We moved the agent, not the work (9 Dec 2026): "Underneath, we’ve iterated on three different versions of the agent in nine months."
So what: Slack's internal coding agent Speck merged over 5,000 pull requests in one December week, more than half in its main repositories, and was rebuilt three times in nine months after it ran into Slack's own limits: the bottleneck in software moved from people to machines.
Aim: interest
Funny line: Slack's agent got so busy it was slowed down by Slack.
- Engineers call Speck from a Slack channel.
- Speck writes the change and opens a pull request.
- Humans review and merge it.
- Use grew until Speck ran short of test machines.
Source: Slack Engineering, Speck: We moved the agent, not the work (9 Dec 2026) https://slack.engineering/speck-we-moved-the-agent-not-the-work/

Score: scale, fun_consume, fun_produce

## wed/ea13d485-8455-456d-9e6e-99c852c8880c

Headline: Amazon's new forecasting model takes notes like 'next Monday is Easter Monday'.
Hook: On 4 December Amazon released Chronos-3, an open forecasting model in five sizes that can be steered with written notes about holidays, launches or migrations, and says the notes cut forecast error by about 30% on average. For any business planning stock or staff, the planner's knowledge can go into the forecast as a sentence.
What happened: Amazon Science, Introducing Chronos-3: steering forecasts with natural language (4 Dec 2026): "text context reduces forecast error by ~30% on average"
So what: Amazon released Chronos-3, a free forecasting model a planner can steer with a sentence such as 'next Monday is Easter Monday', and says the notes cut forecast error by about 30% on average: a demand forecast can now be corrected in plain English.
Aim: utility
Funny line: The forecasting model finally gets told about the bank holiday, which is more than most rotas manage.
- Forecasts learn from past numbers.
- Past numbers miss things planners already know, like a holiday.
- Planners used to fix the forecast by hand afterwards.
- Chronos-3 reads a written note alongside the numbers.
Source: Amazon Science, Introducing Chronos-3: steering forecasts with natural language (4 Dec 2026) https://www.amazon.science/blog/introducing-chronos-3-steering-forecasts-with-natural-language

Score: scale, fun_consume, fun_produce

## wed/16752e8a-dd10-42d2-848b-7011c4fe4e0a

Headline: A firm made 5,000 staff ask its AI 200 questions a month. The lesson: 31% were filler.
Hook: Researchers covered on 2 December found a large medical device maker required about 5,000 staff to send its internal AI assistant at least 200 queries a month, and 31% were repeated or off-task, one a wedding speech. For any leader setting an AI target, the count of prompts can rise while the work does not.
What happened: arXiv, When Less Is More: Managing AI Adoption with Adaptive Incentive Design (v1 26 Sep 2026): "required roughly 5,000 employees to submit at least 200 queries per month to an internal AI assistant"
So what: A medical device maker required about 5,000 staff to send its AI assistant 200 questions a month; 31% were repeated or off-task, and when it halved the target, sales among its sales staff were estimated to rise 7%: a usage target measures prompts, not work.
Aim: interest
Funny line: Set a target of 200 questions a month and you will get 200 questions a month. Some of them will be about the best man's speech.
- A firm wants staff to adopt its AI assistant.
- It sets a target of 200 queries a month.
- Staff meet the target however they can.
- Almost a third of queries are repeats or personal.
Source: arXiv, When Less Is More: Managing AI Adoption with Adaptive Incentive Design (v1 26 Sep 2026) https://arxiv.org/abs/2609.32859

Score: scale, fun_consume, fun_produce

## fri/65916746-c018-4859-b314-6da0b03fc1c5

Headline: A research study gave AI 15 real businesses with $1,000 each for 77 hours. None came out ahead.
Hook: From 30 November the researchers at Andon Labs gave three AI systems five real businesses each, with $1,000, bank cards and ad accounts; after 77 hours the 15 businesses had made 12 sales and about $826, and none came out ahead. For any business being sold an autonomous assistant, the research puts a number on the gap between demo and balance sheet.
What happened: Andon Labs, MMM-Bench (2026-12-03): "None of the 15 businesses made a profit."
So what: A research study gave three AI systems 15 real businesses with $1,000 each, bank cards and ad accounts; after 77 hours they had 12 sales worth about $826 and none came out ahead: running a business is a different test from answering questions about one.
Aim: humour
Funny line: The best-performing model made no sales at all, so it also wasted the least on ads.
- Agents are sold as able to run work end to end.
- Andon gave them real money and real accounts.
- Each agent chose a business, built a shop and bought ads.
- Ads cost money from day one.
Source: Andon Labs, MMM-Bench (2026-12-03) https://andonlabs.com/evals/mmm-bench

Score: scale, fun_consume, fun_produce

## fri/01e47f2b-4770-4ee7-9c4d-ced2b68b542d

Headline: EY, the professional services firm: 95% of workers use AI, and 58% say checking it takes longer.
Hook: EY, the professional services firm, surveyed 21,500 workers and reported on 9 December that 95% use AI at work, up from 75% in 2024, but only 35% say their organisation has redesigned work around it. For any leader counting AI adoption, the time spent checking it is the missing line.
What happened: The Register, Most workers say babysitting AI agents is more hassle than just doing the job (2026-12-09): "The EY study found that 95 percent of employees use AI in their work, up from 75 percent in 2024."
So what: EY's survey of 21,500 workers found 95% use AI at work but only 35% say their firm redesigned work around it, and 58% say checking AI agents takes more effort than doing the task: adoption is near total, the gain is not.
Aim: utility
Funny line: The robot did the work in a minute; the human spent the afternoon checking it.
- Firms gave staff AI tools.
- Nearly all staff now use them.
- Few firms changed how the work itself is done.
- So AI output lands in old processes.
Source: The Register, Most workers say babysitting AI agents is more hassle than just doing the job (2026-12-09) https://tollbit.theregister.com/ai-and-ml/2026/12/09/most-workers-say-babysitting-ai-agents-is-more-hassle-than-just-doing-the-job/5315621

Score: scale, fun_consume, fun_produce

## fri/d1c8ae8f-5c3c-478d-b166-63771bf91557

Headline: Adobe's AI revenue tripled to $450 million. Its whole business now expects 3% growth.
Hook: On 9 December Adobe said AI-first revenue more than tripled to over $450 million in fiscal 2026, against total ARR of $28.1 billion, and guided ARR growth of about 3% for 2027. For any company reporting its AI line, a fast-growing small number can sit beside a slowing large one.
What happened: Investing News Network (Adobe Business Wire release), Adobe Closes FY26 with Record Revenue and Operating Cash Flow (2026-12-09): "ARR exiting the year was $28.10 billion, representing 9.5% year-over-year growth."
So what: Adobe's AI-first revenue more than tripled to over $450 million, but against $28.1 billion of total ARR that is under 2%, and Adobe guided ARR growth of about 3% for 2027: the fastest-growing AI line can be a rounding error in the whole business.
Aim: interest
Funny line: Tripling is easy when you start small.
- Adobe sells creative software by subscription.
- It added AI credits and AI-first apps.
- That AI line more than tripled to over $450 million.
- Total ARR is $28.1 billion, so AI is under 2% of it.
Source: Investing News Network (Adobe Business Wire release), Adobe Closes FY26 with Record Revenue and Operating Cash Flow (2026-12-09) https://investingnews.com/adobe-closes-fy26-with-record-revenue-and-operating-cash-flow/

Score: scale, fun_consume, fun_produce

## fri/496a918a-754a-43fb-aadb-a71fda8fde61

Headline: OECD: about 1% of employers using AI say it was a major reason for job cuts, while workers' worry grows.
Hook: On 1 December the OECD said only about 1% of AI-adopting employers named AI as a major factor in cutting headcount, and 39% grew it, while 16% of workers are extremely or very worried about losing their job to AI. For any leader talking to staff about AI, the worry and the evidence are far apart.
What happened: People Matters, AI-led layoffs remain limited, but the career ladder is under pressure (2026-12-01): "Overall, only around 1% of AI-adopting employers identified AI as a major factor in reducing headcount."
So what: The OECD's surveys of over 8,000 employers found only about 1% of AI-using employers named AI as a major reason for cutting staff, while 16% of workers are very worried about losing their job to AI: the fear is running far ahead of the cuts.
Aim: interest
Funny line: Twice as many workers fear losing their job to AI as know of a single AI job loss at their own firm.
- Employers adopt AI tools.
- Most change tasks inside jobs, not the number of jobs.
- 39% grew headcount, 11% cut it.
- About 1% say AI was a major reason for a cut.
Source: People Matters, AI-led layoffs remain limited, but the career ladder is under pressure (2026-12-01) https://sea.peoplemattersglobal.com/news/ai-and-emerging-tech/ai-led-layoffs-remain-limited-but-the-career-ladder-is-under-pressure-53699

Score: scale, fun_consume, fun_produce

## fri/cfa6baeb-efed-4680-ba7f-a77f93ef2ec5

Headline: Coca-Cola's AI-made Christmas ad tied nine others on top marks, then won the tiebreak by 0.02.
Hook: On 9 December System1's final ranking of 2026 UK Christmas adverts put Coca-Cola's AI-generated Holidays Are Coming first on 5.9 Stars, winning a tiebreak 1.70 to 1.68 over Morrisons. For any brand deciding whether to use AI in advertising, online anger and tested viewer response point different ways.
What happened: PPC Land, Coca-Cola's AI-made ad wins System1's Christmas ranking on a tiebreak (2026-12-09): "Coca-Cola topping this year's leaderboard shouldn't be interpreted as a victory for AI over human creativity."
So what: Coca-Cola's AI-made Christmas ad topped System1's final 2026 UK ranking on 5.9 Stars, the only generative AI ad in its top group, winning a tiebreak 1.70 to 1.68 after last year's online backlash: viewers and online critics judged AI adverts very differently.
Aim: interest
Funny line: Nine ads hit top marks; the one people complained about online won the tiebreak by 0.02.
- Coca-Cola made an AI-generated Christmas film.
- Online critics complained about it.
- System1 says the win came from decades of trucks and music, not the technology.
- System1 tests ads on real viewers' emotional response.
Source: PPC Land, Coca-Cola's AI-made ad wins System1's Christmas ranking on a tiebreak (2026-12-09) https://ppc.land/coca-colas-ai-made-ad-wins-system1s-christmas-ranking-on-a-tiebreak/

Score: scale, fun_consume, fun_produce

## tue/zapierzaps

Hook: Zapier, the automation company, now lets your chatbot build office automations, free accounts too.
What happened: Zapier blog, agent-built Zaps (2026-12-01): "Agent-built Zaps are available today to all free and paid Zapier accounts."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: You can now ask one AI to set up the work for another, and neither of them takes a lunch break.
Source: Zapier blog, agent-built Zaps (2026-12-01) https://zapier.com/blog/agent-built-zaps

Score: fun_consume, fun_produce, utility

## tue/copilotsolo

Hook: Microsoft, the software company, now sells Copilot without Microsoft 365, at $18 a seat until 31 December.
What happened: Microsoft, Microsoft 365 Copilot Business pricing (read 2026-12-13): "An annual commitment is required, and promotional pricing applies to the first year only."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: Microsoft's assistant for its own office apps now comes without the office apps, and with plugins for Google's.
Source: Microsoft, Microsoft 365 Copilot Business pricing (read 2026-12-13) https://www.microsoft.com/en-us/copilot/pricing/business-b

Score: fun_consume, fun_produce, utility

## tue/notionnotes

Hook: Notion, the software company, now takes your meeting notes and writes the action list, on any call.
What happened: Notion, release notes (2026-12-01): "Notion Notetaker transcribes your call (or solo yap), and you get a summary with action items."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: Notion's own announcement says it will also take notes when you are just talking to yourself.
Source: Notion, release notes (2026-12-01) https://www.notion.com/releases/2026-12-01

Score: fun_consume, fun_produce, utility

## tue/quickbooksclaude

Hook: Intuit, the firm behind QuickBooks, now does your bookkeeping inside Claude, and asks before every entry.
What happened: Intuit press release, Intuit and Anthropic announce QuickBooks in Claude (2026-12-08): "Starting today, all U.S. Claude users can discover and securely connect to QuickBooks"
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: The new AI bookkeeper has to ask permission before every entry, which is more than some human bookkeepers do.
Source: Intuit press release, Intuit and Anthropic announce QuickBooks in Claude (2026-12-08) https://investors.intuit.com/news-events/press-releases/detail/1336/intuit-and-anthropic-announce-quickbooks-in-claude-frontier-ai-meets-the-trusted-financial-platform-behind-millions-of-businesses

Score: fun_consume, fun_produce, utility

## tue/aaprompt

Hook: American Airlines answered a broken-seat complaint with the AI prompt still attached.
What happened: One Mile at a Time, American Airlines answers broken seat complaint with AI prompt (2026-12-08): "The response should acknowledge the broken First Class seat, address the passenger's reference to federal regulations,"
Format: Voiceover short, 60 to 90 seconds, 9:16
Aim: humour
Funny line: The apology arrived with its own instructions for how sorry to sound.
Source: One Mile at a Time, American Airlines answers broken seat complaint with AI prompt (2026-12-08) https://onemileatatime.com/news/american-airlines-answers-broken-seat-complaint-ai-prompt/

Score: scale, fun_consume, fun_produce

## tue/tplcatcash

Hook: The AI supplier the morning your launch discount ends
What happened: A cat sits at a table carefully counting a stack of banknotes. It becomes the AI supplier the morning your launch discount ends
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: Our AI model after we asked it to cut costs and it billed us for thinking about it
Source: TikTok, #memetemplate https://www.tiktok.com/@greenscreenmemes.com/video/7682238060355964174

Score: fun_consume, fun_produce

## tue/tpltheatre

Hook: The board when the AI pilot finally sends one email on its own
What happened: A packed theatre audience leaps to its feet, cheering wildly. It becomes the board when the AI pilot finally sends one email on its own
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: Leadership seeing the AI dashboard has a green number on it
Source: TikTok, #memetemplate https://www.tiktok.com/@greenscreenmemes.com/video/7716845334940388622

Score: fun_consume, fun_produce

## tue/tplkittens

Hook: The sales team the day the AI usage target got halved and sales went up
What happened: Kittens bounce and dance on a green screen. It becomes the sales team the day the AI usage target got halved and sales went up
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: Sales staff the first week the CRM started typing up their calls for them
Source: TikTok, #memetemplate https://www.tiktok.com/@greenscreenmemes.com/video/7658586680651205901

Score: fun_consume, fun_produce

## tue/tplshocked

Hook: The board reading the AI-run shop's results: 77 hours, $1,000 in, 12 sales, no profit
What happened: A person looks up, slowly, in total shock. It becomes the board reading the AI-run shop's results: 77 hours, $1,000 in, 12 sales, no profit
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: Me when the AI agent says it finished the task and I open the file
Source: TikTok, #memetemplate https://www.tiktok.com/@viralgreenscreenhub/video/7467330373098278176

Score: fun_consume, fun_produce

## thu/canvacora

Hook: Canva, the design platform, has a new assistant, Cora, that builds a deck or a website from one prompt.
What happened: TechCrunch, Canva launches Cora, a new AI assistant (2026-12-08): "Cora can build posters, websites, spreadsheets, presentations, and charts."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: Canva says its AI now costs 95% less to run than it did in April, which is quicker than most office printers lose value.
Source: TechCrunch, Canva launches Cora, a new AI assistant (2026-12-08) https://techcrunch.com/2026/12/08/canva-launches-cora-a-new-ai-assistant-after-layoffs-and-slowing-growth/

Score: fun_consume, fun_produce, utility

## thu/museconnect

Hook: Meta's free Muse agent for small businesses now plugs into HubSpot, Xero, Zendesk and Gusto.
What happened: Meta for Business, More ways to get work done and grow your small business with Muse (2026-12-10): "That context lives in HubSpot, and now the connector brings it to Muse."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: Your ads, your accounts and your complaints inbox are finally in the same meeting, and none of them can leave early.
Source: Meta for Business, More ways to get work done and grow your small business with Muse (2026-12-10) https://business.meta.com/news/more-ways-to-grow-your-small-business-with-muse/

Score: fun_consume, fun_produce, utility

## thu/sfchat

Hook: Salesforce, the software company, lets sales teams update a deal by talking to ChatGPT.
What happened: Salesforce newsroom, ChatGPTforce announcement (2026-12-02): "Prepare for customer meetings, identify deal risks, or update opportunities just by talking to ChatGPT."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: The CRM salespeople never update can now be updated by talking, so the excuse has to change.
Source: Salesforce newsroom, ChatGPTforce announcement (2026-12-02) https://www.salesforce.com/news/press-releases/2026/12/02/chatgptforce-announcement/

Score: fun_consume, fun_produce, utility

## thu/rotas

Hook: An AI rota company says it saves hospitals about £250,000 a specialty each year.
What happened: CNBC, AI hospital staff scheduling (2026-11-29): "Almost 60% of NHS organizations now use one or more of Patchwork Health's products"
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: The hardest job in any hospital turns out to be the spreadsheet of who works Christmas.
Source: CNBC, AI hospital staff scheduling (2026-11-29) https://www.cnbc.com/2026/11/29/ai-hospital-staff-scheduling-paperwork.html

Score: fun_consume, fun_produce, utility

## thu/anythingshut

Hook: Anything spent $2 million on its name, then shut its AI app builder a year later.
What happened: TechCrunch, Vibe-coding startup Anything shuts down its AI app builder (2026-12-06): "Anything is recommending that users migrate their apps to rival vibe-coding platform Replit."
Format: Voiceover short, 60 to 90 seconds, 9:16
Aim: interest
Funny line: A company called Anything bought the name for $2 million, then decided to do something else.
Source: TechCrunch, Vibe-coding startup Anything shuts down its AI app builder (2026-12-06) https://techcrunch.com/2026/12/06/vibe-coding-startup-anything-shuts-down-its-ai-app-builder-a-year-after-reaching-100m-valuation/

Score: scale, fun_consume, fun_produce

## thu/tplcatzone

Hook: Staff on prompt 198 of the 200 the firm says they must send this month
What happened: A black cat stares blankly into space, eyes unfocused. It becomes staff on prompt 198 of the 200 the firm says they must send this month
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: Me reading the AI's summary of a meeting I was in
Source: TikTok, #memetemplate https://www.tiktok.com/@igreenscreenthings/video/7249450626361478443

Score: fun_consume, fun_produce

## thu/tpltree

Hook: The two-week AI pilot carrying the whole 2027 plan
What happened: A cyclist weaves through city traffic with a huge Christmas tree strapped to his bike, then rides it into a shop. It becomes the two-week AI pilot carrying the whole 2027 plan
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: IT bringing the new AI tool into the office before the policy arrives
Source: The week's moments, web search https://www.tag24.com/en/topic/viral-video-of-the-day/viral-video-of-the-day-for-december-10-2026-bikers-take-christmas-tree-on-wild-ride-through-nyc-3544102

Score: fun_consume, fun_produce

## thu/tpldachshund

Hook: The team searching for the AI savings while still checking every answer by hand
What happened: A dachshund whips his head side to side, trying to reach a small ball caught in his own ear fur. It becomes the team searching for the AI savings while still checking every answer by hand
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: Leadership looking for AI's return on investment in a process nobody changed
Source: The week's moments, web search https://www.tag24.com/en/topic/viral-video-of-the-day/viral-video-of-the-day-for-december-8-2026-dachshund-gets-toy-stuck-in-his-ear-hair-with-hilarious-results-3544100

Score: fun_consume, fun_produce

## sat/goodnews

Hook: Trades firms, fruit farms, a start-up and a 16-year-old: AI paid off.
What happened: A French start-up that won 4,000 customers with its own AI salesperson, tradespeople who miss far fewer evening calls, six fruit farms that spent less and earned more, and a 16-year-old whose AI video app made $94,400. Four real small-business wins, each with who it helped.
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: Everyone said AI was for big companies. Trades firms, fruit farms and a 16-year-old did not get the memo.
- 4,000 small firms now find leads with a French start-up's AI salesperson
- Plumbers and electricians using AI miss far fewer evening calls
- AI helped six Vietnamese fruit farms spend less and earn more
- A 16-year-old's AI video app has made $94,400 in sales
Source: Each story's own source https://siliconangle.com/2026/12/09/ai-sales-agent-startup-gojiberry-raises-4m-after-hitting-5m-in-recurring-revenue/

Score: scale, fun_produce, uplift

## sat/shopfloor

Hook: Four companies where AI took work off people's plates.
What happened: T-Mobile's AI now sorts out 80% of customer chats alone, SharkNinja's shop assistant answered 280,000 shoppers, Chipotle's AI tells 500 restaurants how much fresh food to cook, and WHOOP forecasts three times faster. Four real results from businesses serving customers.
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: The AI now knows how much guacamole to make, which is more planning than most of us manage for Christmas.
- T-Mobile's AI now sorts out 80% of customer chats alone
- SharkNinja's AI shop assistant answered 280,000 shoppers in four months
- Chipotle's AI tells 500 restaurants how much fresh food to cook
- WHOOP's finance team forecasts revenue three times faster with AI
Source: Each story's own source https://fortune.com/2026/12/09/t-mobile-cio-employees-choose-ai-tools/

Score: scale, fun_produce, uplift

## sat/creatorsdoors

Hook: Roblox players, a car advertiser, musicians and a ballet audience: four AI wins.
What happened: 1.3 million Roblox players made 300,000 games by describing them, a four-week car ad campaign was remade in an hour, musicians can now earn when AI learns from them, and Swan Lake is described live for audiences with sight loss. Four real stories of AI helping people make and enjoy more.
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: Kids are now publishing more games in a month than some studios make in a decade.
- 1.3 million Roblox players made 300,000 games just by describing them
- Sesimi remade a car maker's four-week ad campaign in one hour
- Landr now pays musicians a share when AI learns from their songs
- AI describes Swan Lake live for blind and partially sighted audiences
Source: Each story's own source https://about.roblox.com/newsroom/2026/12/scaling-build-for-the-us-and-beyond

Score: scale, fun_produce, uplift

## sat/deskwork

Hook: Four kinds of desk work AI made lighter this month.
What happened: Lawyers checked 40% more contracts in 37% less time, Attio's own sales team accepted 10,000 CRM updates its AI agents wrote, charities using Bonterra's AI raised 44% more in their first 30 days (the firms' own figures), and a dental practice books patients around the clock. Four real stories of AI giving people time back.
Format: Good-news carousel, 6 cards, 4:5
Aim: utility
Funny line: The dental receptionist now works nights, never takes a break, and is technically a hologram.
- Lawyers checked 40% more contracts in 37% less time
- Attio's own sales team accepted 10,000 CRM updates its AI agents wrote
- Charities using Bonterra's AI raised 44% more in their first 30 days
- A dental practice's AI receptionist books patients around the clock
Source: Each story's own source https://www.artificiallawyer.com/2026/12/10/proof-that-ai-is-changing-how-inhouse-lawyers-work/

Score: scale, fun_produce, uplift

## sat/fieldwork

Hook: Four jobs AI helped: the court, the ward, the design floor, the garage.
What happened: Baseline Vision's AI line calling earned World Tennis silver status, nurses at a San Diego hospital file notes 31% faster, Mazda's AI tried 1,200 car shapes in four hours (OpenAI's simulation figures), and a New York repair garage now turns up in 44 of 100 AI answers. Four real stories of AI helping people do skilled work better.
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: The line judge, the nurse's paperwork and the wind tunnel all got an assistant that never blinks.
- Baseline Vision's AI line calling earned World Tennis silver status
- Nurses at a San Diego hospital file notes 31% faster with AI
- Mazda's AI tried 1,200 car shapes in four hours
- A New York repair garage now turns up in 44 of 100 AI answers
Source: Each story's own source https://www.sportspro.com/spotlight-agency/baseline-vision-earns-official-world-tennis-silver-electronic-calling-classification-accelerating-ai-revolution-to-democratise-officiating-across-global-tennis/

Score: scale, fun_produce, uplift
