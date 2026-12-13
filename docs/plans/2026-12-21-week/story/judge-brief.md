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

## mon/e3c0f313-ecb1-4fa0-9bfc-b20103a29a40

Headline: The same AI sale can be $10 million or $100 million of revenue, depending on who counts it.
Hook: a16z wrote on 9 December that how an AI company books a sale through a cloud marketplace can be the difference between $10 million and $100 million of revenue.
What happened: a16z, 9 Dec 2026: "The right answer to these questions can be a difference between $10M and $100M of annual revenue".
So what: When a company buys Claude through a cloud marketplace, Anthropic's S-1 counts the full price the customer pays as its own revenue, and a16z writes that the choice of gross or net can be the difference between $10 million and $100 million of revenue: two AI firms with the same customers can report very different sizes.
Aim: interest
Funny line: In AI, the size of the company depends on who is holding the calculator.
- A customer buys AI through a cloud store.
- Who counts that sale: the store or the AI maker?
- Count it gross and the AI firm looks ten times bigger.
- What to ask before you believe an AI revenue number.
Source: a16z, Whose revenue is it? Tokens, credits and marketplaces (9 Dec 2026) https://www.a16z.news/p/whose-revenue-is-it-tokens-credits

Score: scale, fun_consume, fun_produce

## mon/ac968b6e-3e0b-490f-ac7d-63bf0e136c3d

Headline: From January, an AI agent's bill depends on how messy your invoices are.
Hook: From January 2027 the software company Microsoft will charge its Dynamics 365 agents by the complexity of each task: one invoice can cost 70 credits or 300, at a cent a credit.
What happened: ERP Today, 9 Dec 2026: "Microsoft will meter Copilot Credits for Dynamics 365 agents by the complexity of each task starting in January 2027".
So what: From January 2027 Microsoft will charge for each Dynamics 365 agent task by how complex it is, in Copilot Credits worth a cent each, so one invoice processed can cost 70 to 75 credits or 150 to 300: the price of an AI agent now depends on the job, and finance teams cannot know the bill until the work is done.
Aim: utility
Funny line: Your messiest supplier now costs you twice: once for the invoice, and once for the AI that had to read it.
- An AI agent pays one invoice.
- In January the price depends on how hard the invoice was.
- Simple: about 70 credits. Messy: up to 300.
- Who carries the risk of a messy month.
Source: Microsoft licensing news, Dynamics 365 agents and Copilot Credits (Dec 2026) https://www.microsoft.com/en-us/licensing/news/d365agents-copilot-credits

Score: scale, fun_consume, fun_produce

## mon/66788072-d11f-40a1-8814-dbef06b46816

Headline: A bank is now an investor in the AI that does its analysts' spreadsheets.
Hook: Rogo, an AI that builds the models and decks junior bankers stay up all night for, raised $400 million at a $3.75 billion valuation on 10 December, and J.P. Morgan is one of the investors.
What happened: Unite.AI, 10 Dec 2026: Rogo raises $400M Series E at a $3.75B valuation to expand financial AI.
So what: Rogo, an AI tool that does the number-crunching work of junior bankers and analysts, raised $400 million at a $3.75 billion valuation after passing $100 million in yearly recurring revenue, with J.P. Morgan among the investors: the banks are now paying to own a piece of the AI their own analysts use.
Aim: interest
Funny line: The junior analysts' new colleague is an AI, and their employer owns part of it.
- An AI that does junior bankers' spreadsheet work raised $400 million.
- It passed $100 million a year in revenue first.
- One of the investors is a bank whose own analysts use tools like it.
- Why a customer would want to own the supplier.
Source: Unite.AI, Rogo raises $400M Series E at $3.75B valuation (10 Dec 2026) https://www.unite.ai/rogo-raises-400m-series-e-at-3-75b-valuation-to-expand-financial-ai/

Score: scale, fun_consume, fun_produce

## mon/d1c8ae8f-5c3c-478d-b166-63771bf91557

Headline: Adobe's AI revenue tripled. Its whole business is guided to grow 3%.
Hook: Adobe, whose software most designers use, saw its AI-first revenue more than triple to over $450 million this year, and it still guided its total recurring revenue to grow about 3% next year.
What happened: Adobe Q4 FY2026: AI-first revenue more than tripled, to over $450 million; total ARR $28.10 billion.
So what: Adobe's AI-first revenue more than tripled to over $450 million in fiscal 2026, yet it guided total recurring revenue growth of about 3% for fiscal 2027 after missing its own target: a fast-growing AI line can sit inside a business that is barely growing, because it is small beside the old one.
Aim: interest
Funny line: Adobe's AI is the fastest-growing part of Adobe, in the way a toddler is the fastest-growing person in the house.
- Adobe's AI money tripled.
- Its whole business is set to grow about 3%.
- $450 million is small beside $28 billion.
- What a tripling looks like inside a giant.
Source: Adobe, Q4 fiscal 2026 investor materials (Dec 2026) https://www.adobe.com/cc-shared/assets/investor-relations/pdfs/90216202/ay5t34tarergf.pdf

Score: scale, fun_consume, fun_produce

## wed/ea13d485-8455-456d-9e6e-99c852c8880c

Headline: Tell the model it is a bank holiday, and its errors fall by about 30%.
Hook: Amazon built Chronos-3, a model businesses use for their numbers, to take plain-English notes like 'Monday is a bank holiday' beside the numbers, and its errors fell by about 30%, by 53% on one Easter Monday.
What happened: Amazon Science: Chronos-3 takes natural-language notes; text cut errors by about 30%, and by 53% for Austria's Easter Monday electricity load.
So what: Amazon built Chronos-3 to read plain-English notes about what is coming, such as a bank holiday or a promotion, beside the numbers, and its errors fell by about 30% when it had them: the people who know the business can now tell the model what the numbers alone cannot.
Aim: utility
Funny line: The model finally knows it is a bank holiday. It took a sentence, which is more than some managers get.
- A model reads your sales numbers.
- It cannot know next Monday is a bank holiday.
- Now you can just tell it, in a sentence.
- Its errors fell by about 30%.
Source: Amazon Science, introducing Chronos-3 (Dec 2026) https://www.amazon.science/blog/introducing-chronos-3-steering-forecasts-with-natural-language

Score: scale, fun_consume, fun_produce

## wed/16752e8a-dd10-42d2-848b-7011c4fe4e0a

Headline: Halve the AI target, sell 7% more.
Hook: A medical device maker cut its sales staff's monthly AI target from 200 questions to 100, and their sales went up about 7%.
What happened: Digital Today, 2 Dec 2026: "Cutting mandatory AI use target in half lifts sales 7 percent, study finds".
So what: A medical device maker cut its sales staff's monthly AI query target from 200 to 100 and their sales rose about 7%, in a study reported by Digital Today on 2 December: counting how often people use AI can make them use it worse.
Aim: interest
Funny line: The fastest way to get more out of the AI was to make people use it less.
- Salespeople had to ask an AI 200 questions a month.
- The target was cut to 100.
- Sales went up about 7%.
- What a usage target measures, and what it does not.
Source: Digital Today, cutting mandatory AI use target in half lifts sales 7 percent (2 Dec 2026) https://www.digitaltoday.co.kr/en/view/134113/cutting-mandatory-ai-use-target-in-half-lifts-sales-7-percent-study-finds

Score: scale, fun_consume, fun_produce

## wed/1cf67df6-c9b1-454b-b1b4-8c196923a24f

Headline: AI researchers search for the answer they already guessed, half the time.
Hook: In 13,248 web searches by 11 AI models from three companies, more than half had the model's own guessed answer typed into the search box.
What happened: Dan Shapiro, 8 Dec 2026: 1,075 runs, 11 models, 13,248 searches; more than half carried the model's own guess.
So what: Dan Shapiro ran AI research agents from three labs 1,075 times and found that in more than half of 13,248 searches they typed their own guessed answer into the search box: an AI researcher can go looking for proof of what it already thinks.
Aim: interest
Funny line: The AI did its research the way a lot of us do: decide first, then search until you agree with yourself.
- Ask an AI agent to look up a price.
- Watch what it types into the search box.
- Half the time, its own guess is already in there.
- What that does to the answer you get back.
Source: Dan Shapiro, search smuggling (8 Dec 2026) https://www.danshapiro.com/blog/2026/12/search-smuggling/

Score: scale, fun_consume, fun_produce

## wed/e17d0f97-c52e-4ebc-a337-b3677a1b2790

Headline: Google's team AI gets its own email address, and no keys on day one.
Hook: Google's new team minis, AI helpers for companies using Workspace, get their own account, email and calendar, and start with no access to anyone's private files.
What happened: Google Workspace, 9 Dec 2026: introducing the Gemini agent and minis in Google Workspace.
So what: Google's new team minis in Workspace get their own accounts, email and calendars, and start with no access to anyone's private data: an AI helper at work is now set up like a new hire, given only the access someone chooses to give it.
Aim: utility
Funny line: The new starter has an email address, a calendar and no idea where anything is. Just like everyone else's first day.
- Your team's AI helper gets its own email address.
- On day one it can see nothing private.
- Someone has to share each thing with it.
- Why an AI is now onboarded like a new hire.
Source: Google Workspace blog, introducing the Gemini agent and minis (9 Dec 2026) https://workspace.google.com/blog/product-announcements/introducing-the-gemini-agent-and-minis-in-google-workspace

Score: scale, fun_consume, fun_produce

## fri/65916746-c018-4859-b314-6da0b03fc1c5

Headline: Fifteen AI-run businesses, $15,000, twelve sales and no profit.
Hook: Andon Labs gave AI models 15 businesses, $1,000 each and 77 hours, and between them they made 12 sales worth $825.91 and no profit.
What happened: Andon Labs, MMM-Bench: 15 businesses, $1,000 each, 77 hours, 12 sales, $825.91, none profitable.
So what: Andon Labs gave three AI models 15 businesses with $1,000 each to run for 77 hours, and between them they made 12 sales worth $825.91 and no profit: in a 77-hour test, AI-run businesses found almost no buyers.
Aim: utility
Funny line: Fifteen AI founders, $15,000 of seed money and twelve customers. Some human start-ups would call that a good month.
- Fifteen small businesses, each run by an AI.
- $1,000 each and 77 hours.
- Twelve sales between them, and no profit.
- One model made eleven of the twelve.
Source: Andon Labs, MMM-Bench (Dec 2026) https://andonlabs.com/evals/mmm-bench

Score: scale, fun_consume, fun_produce

## fri/9d59070a-2451-4c7a-a8b9-5a899cd078d9

Headline: The first rung of the ladder is missing 159,000 people.
Hook: US employers in the most AI-exposed industries employ 12% fewer 22-to-24-year-olds than before ChatGPT launched, and Implan puts the cost at $11.1 billion a year.
What happened: Fortune, 11 Dec 2026, on Implan's report: the missing entry-level jobs cost about $11.1 billion a year.
So what: A US Census Bureau paper found employment of 22-to-24-year-olds in the most AI-exposed industries fell 12% in the ten quarters after ChatGPT launched, and Implan put the missing jobs at about 159,000, costing about $11.1 billion a year in output: the gap is at the bottom rung of the ladder.
Aim: interest
Funny line: Every firm wants five years' experience, and fewer of them are hiring the people who would get it.
- Fewer 22-to-24-year-olds work where AI reaches most.
- Down 12% in ten quarters.
- About 159,000 missing jobs.
- Who trains the seniors of ten years from now.
Source: US Census Bureau, CES-WP-26-27 (April 2026) https://www.census.gov/library/working-papers/2026/adrm/CES-WP-26-27.html

Score: scale, fun_consume, fun_produce

## fri/5c698217-91f7-41d5-ba4a-d024700416e7

Headline: AI went from 1,265 job cuts to 20,992 in one month.
Hook: US employers named AI as the reason for 20,992 of November's 75,321 announced job cuts, up from 1,265 in October.
What happened: Challenger, November 2026: 20,992 of 75,321 announced cuts were attributed to AI, up from 1,265 in October.
So what: US employers cited AI for 20,992 of November's 75,321 announced job cuts, 28%, up from 1,265 in October, according to Challenger, Gray & Christmas: in one month AI went from a footnote to a quarter of the reasons given.
Aim: interest
Funny line: AI is now responsible for a quarter of the job cuts, and it was not even in the meeting.
- In October, AI was the reason for 1,265 job cuts.
- In November, 20,992.
- That is 28% of all cuts announced.
- What a company gains by naming AI as the reason.
Source: Challenger, Gray & Christmas, November 2026 job cuts report https://www.challengergray.com/blog/challenger-report-november-2026-job-cut-plans-rise-71/

Score: scale, fun_consume, fun_produce

## fri/cfa6baeb-efed-4680-ba7f-a77f93ef2ec5

Headline: The AI Christmas advert people complained about online came first in a viewer test.
Hook: The drinks company Coca-Cola made its Christmas advert with AI, people complained online, and a separate viewer test by System1 still put it first in the UK on a tiebreak, 1.70 to 1.68.
What happened: ppc.land, 9 Dec 2026: "Coca-Cola's AI-made ad wins System1's Christmas ranking on a tiebreak".
So what: Coca-Cola's AI-made Christmas advert topped System1's 2026 UK Christmas ranking on a tiebreak, 1.70 to Morrisons' 1.68, after a backlash over AI: complaints online did not stop it topping a test of how viewers felt while watching, by a whisker.
Aim: interest
Funny line: The internet hated the AI Christmas advert. The viewers System1 tested still put it first, by two hundredths of a point.
- Online, people complained about the AI Christmas advert.
- A separate panel of viewers was tested on how it made them feel.
- In that test it came first, on a tiebreak.
- The complainers and the panel were different people.
Source: System1, AI or no AI, Coke gets the Christmas love (Dec 2026) https://system1group.com/ad-of-the-week/ai-or-no-ai-coke-gets-the-christmas-love

Score: scale, fun_consume, fun_produce

## tue/synthidcheck

Hook: Google's checker now reads the AI labels creators' tools attach to a picture, video or clip, and any business can use it.
What happened: Google, 10 Dec 2026: SynthID Detector now checks C2PA Content Credentials, and the Verify AI API is generally available.
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: Finally, a way to check the supplier's 'genuine product photo' before it goes on your website.
Source: Google, new updates to SynthID Detector (10 Dec 2026) https://blog.google/innovation-and-ai/technology/ai/new-updates-to-synthid-detector/

Score: fun_consume, fun_produce, utility

## tue/transcribe

Hook: Google's AI now types up 1,000 minutes of a firm's meetings for $3.20.
What happened: The Decoder, 10 Dec 2026: Gemini Transcribe 1 costs $3.20 per 1,000 minutes, with a word error rate of 2.18% and up to 8 speakers.
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: For $3.20 it will type up 1,000 minutes of meetings, which is more than anyone has ever read back.
Source: The Decoder, Google releases Gemini Transcribe 1 and Transcribe Live 1 (10 Dec 2026) https://the-decoder.com/google-releases-gemini-transcribe-1-and-gemini-transcribe-live-1-with-lower-prices-and-fewer-errors/

Score: fun_consume, fun_produce, utility

## tue/exploreart

Hook: Claude can now show a firm every small app its own staff have built with it.
What happened: Claude, 9 Dec 2026: Explore artifacts, in beta, gives Team and Enterprise organisations their own page of shared artifacts.
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: Somewhere in your company there are already four holiday trackers, all built by people who did not know about the other three.
Source: Claude, Explore artifacts (9 Dec 2026) https://claude.com/resources/articles/explore-artifacts

Score: fun_consume, fun_produce, utility

## tue/qbooks

Hook: US small businesses can now let Claude do their QuickBooks books, and approve every change before it is saved.
What happened: Claude, 8 Dec 2026: "Intuit QuickBooks in Claude is available today in the U.S. on all Claude plans."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: It will chase your overdue invoices for you. It still cannot make the client pay them.
Source: Claude, bringing QuickBooks Financial Platform into Claude (8 Dec 2026) https://claude.com/blog/intuit-quickbooks-in-claude

Score: fun_consume, fun_produce, utility

## tue/sesameseed

Hook: Your AI question uses a sesame seed of water. The average one uses a fifth of a teaspoon.
What happened: OpenAI, 9 Dec 2026: the median query uses "a drop about the size of a sesame seed" and the average "about a fifth of a teaspoon".
Format: Static meme, 2 panels, 4:5, held to the card standard
Aim: humour
Funny line: The median question uses a sesame seed of water. The average uses 485 sesame seeds. Somebody is asking very thirsty questions.
Source: OpenAI, how much water and electricity does AI use? (9 Dec 2026) https://openai.com/index/how-much-water-and-electricity-does-ai-use/

Score: scale, fun_consume, fun_produce

## tue/tplmoney

Hook: Rogo, the AI built for bankers, the morning a bank joins its investors
What happened: A wrestling boss walks out to his theme, Here Comes the Money. It becomes Rogo, the AI start-up built for bankers, the morning a bank joins its investors: Rogo raised $400 million on 10 December, J.P. Morgan among them.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: An AI built for bankers, now part-owned by a bank. The walk-out music writes itself.
Source: TikTok, #memetemplate https://www.tiktok.com/@flurrist/video/7253512441957502213

Score: fun_consume, fun_produce

## tue/tplrobotpush

Hook: The research agent when you ask which searches it actually ran
What happened: A shop robot squares up to a customer who pushed it. It becomes the AI research agent when you ask which searches it ran: in Dan Shapiro's test of 13,248 searches, more than half had the model's own guess typed in.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: More than half its searches had its own guess typed in. Of course it is defensive about the search history.
Source: Your Instagram inspo sheet https://www.instagram.com/evolving.ai/reel/DcyKz5MT3RF/

Score: fun_consume, fun_produce

## tue/tplaffection

Hook: Finance reading a dashboard that counts AI questions, not results
What happened: A sports pundit says, affectionately, that someone might be one of the dumbest people he has met. It becomes the finance director reading the AI usage dashboard.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: Two hundred AI questions a month per person. Nobody asked what the answers were for.
Source: TikTok, #memetemplate https://www.tiktok.com/@chiefgreenscreens/video/7682214431043898654

Score: fun_consume, fun_produce

## thu/aitracks

Hook: YouTube, the video platform, is leaving fully AI songs out of subscription payouts, and artists can now switch on its AI voice-copy finder.
What happened: YouTube Official Blog, 4 Dec 2026: "currently rolling out changes to exclude tracks that are fully AI from subscription payouts".
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: The AI made the song in seconds. YouTube took seconds to decide it would not be paid for it.
Source: YouTube Official Blog, new protections for artists (4 Dec 2026) https://blog.youtube/news-and-events/youtube-ai-music-artist-protections/

Score: fun_consume, fun_produce, utility

## thu/launchprice

Hook: Google's cheap launch price for its newest Gemini AI ended on 30 November. Company budgets built on it did not.
What happened: Google Cloud Vertex AI pricing: Gemini 4 Carbon and Argon launch pricing ended on 30 November 2026; $4.00 per million input tokens from 1 December.
Format: Static meme, 2 panels, 4:5, held to the card standard
Aim: humour
Funny line: The AI budget was built in November on the launch price. It is now December.
Source: Google Cloud, Vertex AI generative AI pricing https://cloud.google.com/vertex-ai/generative-ai/pricing

Score: scale, fun_consume, fun_produce

## thu/textdinner

Hook: Uber says only 500 of its customers have ordered through an AI agent. The delivery platform DoorDash just made it one text message.
What happened: TechCrunch, 7 Dec 2026: "Connect your DoorDash account once and text it what you need".
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: The AI can now order your dinner. It still cannot stop you ordering the same thing every Thursday.
Source: TechCrunch, Instinct and DoorDash team up for agent-led deliveries (7 Dec 2026) https://techcrunch.com/2026/12/07/instinct-and-doordash-team-up-for-agent-led-deliveries/

Score: fun_consume, fun_produce, utility

## thu/rampagents

Hook: At Ramp, the finance software company, an AI writes more than 85% of the code changes, and two more AIs argue about each one.
What happened: Product Market Fit, 9 Dec 2026: "More than 85% of its pull requests written by its own coding agent".
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: Ramp's AIs now hold code review meetings, which means even the robots have meetings about meetings.
Source: Product Market Fit, the Ramp playbook (9 Dec 2026) https://www.productmarketfit.tech/p/the-ramp-playbook

Score: fun_consume, fun_produce, utility

## thu/astraday

Hook: OpenAI's new AI can work on one business task for more than a day.
What happened: Unite.AI, 11 Dec 2026: OpenAI launches GPT-6.3 Astra with native audio and video perception; The Decoder: a day-long persistent mode.
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: It will work on your request for more than a day, which is still faster than most procurement processes.
Source: The Decoder, OpenAI launches GPT-6.3 Astra with a day-long persistent mode (Dec 2026) https://the-decoder.com/openai-launches-gpt-6-3-astra-with-direct-audio-video-processing-and-a-day-long-persistent-mode/

Score: fun_consume, fun_produce, utility

## thu/tplcrying

Hook: AI models given $1,000 each to run a business for 77 hours, reading the sales report
What happened: A wrestling boss sits in the ring, crying. It becomes the AI models in a test by the AI testing lab Andon Labs, which ran fifteen businesses with $1,000 each for 77 hours and made twelve sales between them.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: Twelve sales. Fifteen businesses. One very emotional spreadsheet.
Source: TikTok, #memetemplate https://www.tiktok.com/@yadro.greenscreen/video/7298352779163225349

Score: fun_consume, fun_produce

## thu/tpltheatre

Hook: The sales team the day their AI target was cut from 200 questions a month to 100
What happened: A cinema crowd goes wild. It becomes the sales team the day their AI target was halved: in a study reported on 2 December, a medical device maker cut its monthly target from 200 AI questions to 100, and sales rose about 7%.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: Their target was halved to 100 AI questions a month, and sales rose about 7%. Nobody tell the dashboard.
Source: TikTok, #memetemplate https://www.tiktok.com/@greenscreenmemes.com/video/7716845334940388622

Score: fun_consume, fun_produce

## thu/tplaware

Hook: Finance realising the AI agent now charges more for the messy invoices
What happened: A TV detective slowly realises what is going on. It becomes the finance team reading that from January, Microsoft's Dynamics 365 agents will cost 70 credits for a tidy invoice and up to 300 for a messy one.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: The supplier with the worst invoices just became your most expensive one, twice.
Source: TikTok, #memetemplate https://www.tiktok.com/@flurrist/video/7253444036411854086

Score: fun_consume, fun_produce

## sat/goodnews

Hook: A bank beat its target three times over with AI voice agents, and three more numbers beaten this week.
What happened: A bank whose AI voice agents beat their offer targets three times over, a sales start-up at $5 million a year, a voice start-up growing twenty times, and a home-services app that scaled its partner support six times. Four numbers beaten this week, each with who it helped.
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: Everyone says AI is coming for their job. These four got a promotion out of it.
- UniCredit's AI agents beat their offer targets three times over.
- Gojiberry's AI sales agent reached $5 million a year.
- Smallest AI grew its revenue twenty times over.
- Urban Company scaled its partner support six times with voice agents.
Source: Each story's own source https://elevenlabs.io/blog/unicredit

Score: scale, fun_produce, uplift

## sat/foundit

Hook: A dwarf planet candidate, better flood warnings and a million eye checks: what AI helped people find this week.
What happened: A dwarf planet candidate found in old data in under five hours, flood warnings sharpened by local river gauges, a million eye screenings, and a game AI that plays fair. Four things AI helped people find this week.
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: An astronomer found a dwarf planet candidate in an afternoon. Most of us cannot find the remote.
- An astronomer found a dwarf planet candidate with Claude in under five hours.
- Local river gauges made Google's AI flood warnings better.
- Google's AI eye screening passed one million checks.
- A game AI beat Counter-Strike 2's hardest bots seeing only what a player sees.
Source: Each story's own source https://www.scientificamerican.com/article/astronomer-discovers-new-dwarf-planet-with-anthropics-claude/

Score: scale, fun_produce, uplift

## sat/builtbetter

Hook: A car part that did better in crash simulations, a faster Shopify and a TV made smart in ten hours: built better with AI this week.
What happened: A car part that absorbed nearly twice the crash energy in simulations, a renderer rewritten in 90 days that now serves 80 billion requests a day, a dumb TV made smart in ten hours, and parcel conveyors that warn people before they get hurt. Four things built better with AI this week.
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: A carmaker, an online shop and a parcel hub used AI to build better things. One man used it to make his telly launch video games.
- Mazda's AI-designed part absorbed nearly twice the crash energy.
- Shopify's agents rewrote its storefront renderer in 90 days.
- An engineer made his old TV smart in ten hours with Claude.
- Teleport's parcel hub cameras now warn of conveyor dangers.
Source: Each story's own source https://shopify.engineering/rust

Score: scale, fun_produce, uplift

## sat/hoursback

Hook: An airline voicing adverts in five markets, a ballclub pitching 200 sponsors: how four teams got their staff using AI, as they tell it.
What happened: Shell's lawyers, Metaview's staff, Ryanair's marketers and the San Francisco Giants' sponsorship team: how each one got its people using AI this week, as the companies and their suppliers tell it, so you can copy one.
Format: Good-news carousel, 6 cards, 4:5
Aim: utility
Funny line: A baseball club now shows 200 sponsors their name on the stadium before they sign. The sponsors still have to pay for the real one.
- Shell's legal team saves about six hours a week.
- Metaview says it took AI use from under 20% of staff to nearly 90%.
- Ryanair goes from script to voiceover in ten minutes, its AI supplier says.
- The San Francisco Giants make sponsor mockups for about 200 brands.
Source: Each story's own source https://elevenlabs.io/blog/ryanair

Score: scale, fun_produce, uplift

## sat/newvoices

Hook: Seven artists singing again in voices AI restored, and two more good stories from this week.
What happened: Seven artists singing again in voices restored by AI, robots at work in warehouses, a factory and two airports, and a security firm whose revenue more than tripled keeping AI agents in their lane. Three real stories from this week.
Format: Good-news carousel, 5 cards, 4:5
Aim: interest
Funny line: AI gave seven singers their voices back, and robots got jobs at the airport. Everyone had a better week than the airport queue.
- Seven artists sing again in voices restored by AI.
- Skild AI's robots are at work in warehouses, a factory and two airports.
- Xage's revenue more than tripled keeping AI agents in their lane.
Source: Each story's own source https://elevenlabs.io/blog/impact-album

Score: scale, fun_produce, uplift
