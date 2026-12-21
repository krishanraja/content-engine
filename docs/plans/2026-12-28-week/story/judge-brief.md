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

## mon/bafd131e-7834-4b56-abde-4cc3217454a9

Headline: Cloudflare will sell one AI company $7.9 billion of plain CPUs to run its agents.
Hook: On 14 December Cloudflare filed a seven-year agreement in which one unnamed US AI company pays $7.9 billion for ordinary CPUs, not graphics chips. For any business paying for AI, it means the price of agents now rides on the cheapest-sounding chip in the building.
What happened: Cloudflare, Form 8-K exhibit 99.1 (2026-12-14): "a $7.9 billion contract for CPU compute infrastructure"
So what: One unnamed US AI company agreed to pay Cloudflare $7.9 billion over seven years for ordinary CPU chips, and Cloudflare will spend about $2.3 billion of capex to build them: the next AI bill your suppliers pass on may be for plain servers, not the famous graphics chips.
Aim: interest
Funny line: The most expensive part of the AI future is turning out to be the chip that mostly sits and waits.
- Training an AI model needs graphics chips.
- Running an agent that clicks, waits and checks needs ordinary processors, for hours.
- So one AI company has booked seven years of ordinary processors from Cloudflare.
- Cloudflare will spend about $2.3 billion building it, and bills $7.9 billion.
Source: Cloudflare, Form 8-K exhibit 99.1 (2026-12-14) https://www.sec.gov/Archives/edgar/data/0001477333/000147733326000063/net8k12142026exhibit991.htm

Score: scale, fun_consume, fun_produce

## mon/91c625b7-7692-4c3b-ae51-ee0b1182b06c

Headline: Anthropic is in talks to borrow about $17 billion, secured on the Nvidia chips it buys.
Hook: Bloomberg reported on 16 December that Anthropic is in early talks with lenders including Goldman Sachs and Apollo to borrow about $17 billion to buy Nvidia chips, with the chips as the security. For any business, it means AI capacity is now financed like vans or aircraft, and its price will follow what lenders charge.
What happened: Bloomberg Government, Anthropic Seeks $17 Billion Debt Deal to Buy Nvidia Chips (2026-12-16): Anthropic is in talks with lenders to raise about $17 billion to buy Nvidia chips.
So what: Anthropic is reported to be in early talks to borrow about $17 billion from lenders including Goldman Sachs and Apollo to buy Nvidia chips, with the chips themselves as the security: AI chips are now treated like lorries or aircraft, kit a lender can take back.
Aim: interest
Funny line: AI chips are now financed like a used van: if the payments stop, someone comes round to collect the hardware.
- AI labs used to pay for chips with investors' money.
- Now they borrow, like an airline buying planes.
- The lender's safety net is the chips themselves.
- So a chip's resale value now matters to a bank.
Source: Bloomberg (via Bloomberg Government), Anthropic Seeks $17 Billion Debt Deal to Buy Nvidia Chips (2026-12-16) https://news.bgov.com/delaware-brief/anthropic-seeks-17-billion-debt-deal-to-buy-nvidia-chips-1

Score: scale, fun_consume, fun_produce

## mon/da7b5d1c-19fe-439d-8286-04b6aa682c2d

Headline: Anthropic will pay labs up to $220,000 each to test a guess its AI made.
Hook: On 17 December Anthropic published several hundred biology guesses made by thousands of Claude agents and offered up to $100 million in grants to the labs that test them: $120,000 in cash and $100,000 in Claude credits a project. For any business buying AI, it shows where the money goes when a lab needs outsiders to prove its product is right.
What happened: Anthropic, Introducing Claude Conjectures (2026-12-17, updated 2026-12-18): up to $100 million in grants; each accepted project gets an initial award of $120,000 in cash and an additional $100,000 in Claude credits; "all results belong to them".
So what: Anthropic published several hundred biology guesses made by thousands of Claude agents on 17 December and is offering up to $100 million in grants, $120,000 in cash plus $100,000 of Claude credits for each one a lab tests: an AI company is now paying outsiders to check its product's work, and part of the payment is more of the product.
Aim: humour
Funny line: The AI did the homework in an afternoon; marking it costs $100 million and takes a lab bench each.
- Thousands of Claude agents read public genome data and made tens of thousands of guesses.
- Anthropic kept several hundred and published them.
- It will pay a lab $120,000 in cash and $100,000 in Claude credits to test one.
- The lab keeps the result, even a null one.
- So the money buys proof that the product's guesses are worth something.
Source: Anthropic, Introducing Claude Conjectures (2026-12-17) https://www.anthropic.com/conjectures

Score: scale, fun_consume, fun_produce

## wed/e7d207b8-fa33-45a9-925a-6315fe0a178b

Headline: How to budget Skydive: a $200 plan buys about 10 hours a week of an AI using your computer.
Hook: OpenAI's Skydive, out since 14 December, sees your screen and clicks through your apps, and OpenAI prices it in hours a week: about 5 on Pro 100, 10 on Pro 200 and 25 on Pro 500. For any business thinking of it for admin, the tip is to budget it like a temp's hours, and the mistake to avoid is the fast setting, which uses them up first.
What happened: OpenAI, Meet Skydive (2026-12-14): "Skydive will pull from your existing ChatGPT and Codex usage limits"
So what: OpenAI's Skydive, launched 14 December, lets ChatGPT see your screen and click, type and move between apps, and OpenAI prices it in hours a week (5 on Pro 100, 10 on Pro 200, 25 on Pro 500): before you budget for a computer-use agent, count the hours of work, not the tasks.
Aim: utility
Funny line: The newest AI comes with a timesheet: ten hours a week, and the fast setting means it clocks off by Tuesday.
- A computer-use agent works your screen like a person.
- It looks, clicks, waits and looks again.
- So OpenAI prices it in hours a week, not tasks.
- The fastest setting burns the hours nine times faster.
Source: OpenAI, Meet Skydive (2026-12-14, updated 2026-12-18) https://openai.com/index/meet-skydive/

Score: scale, fun_consume, fun_produce

## wed/283dcecc-54b1-4ab6-99df-564b12a37345

Headline: An engineer says his AI agent did every course of a $1,500 accredited degree for him.
Hook: Riley Walz wrote in The New York Times on 14 December that an AI agent he built completed all 22 courses of a $1,500 accredited associate degree at Newlane University, and that he read its answers aloud in the oral exams. For any business that hires on qualifications, it shows how much of a certificate can now be done by software.
What happened: The New York Times, Riley Walz's guest essay (2026-12-14), as reported by Afrotech: a software engineer says an AI agent completed his associate degree.
So what: Software engineer Riley Walz wrote in The New York Times on 14 December that an agent he built completed all 22 courses of a $1,500 accredited associate degree at Newlane University, oral exams included: if a qualification can be earned by an agent, the hiring checks that lean on it need another look.
Aim: humour
Funny line: Somewhere in Utah there is a diploma for a student who mostly attended as a browser tab.
- An online degree is a series of web pages, essays and calls.
- An agent can read pages and write essays.
- For the calls, the student read its answers aloud.
- So the degree was earned, by his account, by software.
Source: The New York Times, Riley Walz, guest essay (2026-12-14) https://www.nytimes.com/interactive/2026/12/14/opinion/ai-college-education.html

Score: scale, fun_consume, fun_produce

## fri/7c05c4d2-77f4-4947-bcb7-0287126e1ba6

Headline: OpenAI's typical query uses 0.33 watt-hours; its average uses 2.9.
Hook: OpenAI's study of 9 December says the median ChatGPT query uses 0.33 watt-hours of electricity, about 15 seconds of TV, but the average uses 2.9, because a few long, demanding jobs pull it up. For any business budgeting for AI, the cost sits in the heavy jobs your teams run, not the quick questions.
What happened: OpenAI, How much water and electricity does AI use (2026-12-09): "0.33 watt-hours, about as much as a TV uses in 15 seconds"
So what: OpenAI's study of 9 December says the median ChatGPT query uses 0.33 watt-hours of electricity but the average uses 2.9, because a small share of long, demanding jobs pull the average up: the AI bill, and the AI footprint, sit in the heavy jobs, not the everyday questions.
Aim: interest
Funny line: A ChatGPT question uses about as much power as 15 seconds of TV, unless it is one of the ones that uses the whole box set.
- The typical question uses a tiny amount of power.
- The average uses nearly nine times more.
- A few huge jobs drag the average up.
- So the headline number depends on which one you quote.
Source: OpenAI, How much water and electricity does AI use (2026-12-09) https://openai.com/index/how-much-water-and-electricity-does-ai-use/

Score: scale, fun_consume, fun_produce

## fri/c3122759-c1c8-4eea-9760-07649948c4dd

Headline: xQc is building a Roblox game live with swarms of Claude agents, and one said it had been playing it.
Hook: Since 8 December the streamer xQc has been building a Roblox game live by running separate Claude Code sessions for cars, islands, graphics and gameplay, and his first video on it passed half a million views. For any business, it shows that 'no-code' building now means directing a team of agents, which is a management skill.
What happened: Dexerto (2026-12-11): xQc is building a Roblox game with Claude, and his AI workers already took a break to play it.
So what: Since 8 December the streamer xQc has been building a Roblox game live by running separate Claude Code sessions for cars, islands, graphics and gameplay, and his first video on it passed half a million views: 'no coding' now means directing agents, and the skill being shown off is management.
Aim: humour
Funny line: The first sign the AI developers were truly human-like: they downed tools to play the game they were meant to be finishing.
- 'No coding' sounds like nobody writes code.
- In fact several agents write it at once.
- The streamer's job is to split the work and judge the result.
- That is a manager's job, done live.
Source: Dexerto, xQc is building a Roblox game with Claude and his AI workers already took a break to play it (2026-12-11) https://www.dexerto.com/twitch/xqc-is-building-a-roblox-game-with-claude-and-his-ai-workers-already-took-a-break-to-play-it-3436077/

Score: scale, fun_consume, fun_produce

## fri/7560346c-eebb-4fe4-ab6b-9b576dfc0e90

Headline: Brox pays oncologists about $3,000 each for an AI clone, then sells access for up to $2 million a year.
Hook: MIT Technology Review reported on 14 December that Brox pays oncologists around $3,000 each to train AI clones of themselves and charges drug companies, Pfizer among them, up to $2 million a year to question them. For any business that buys market research, the panel may now be a simulation, and the question is how close it is to the people.
What happened: MIT Technology Review (2026-12-14): Brox "charges companies $2 million a year for its highest tier of access to the clones".
So what: Startups like Brox pay doctors to be interviewed so they can build AI clones that answer as those doctors would, and sell access to drug companies such as Pfizer for up to $2 million a year: market research is quietly swapping real panels for simulated ones, and the gap between the clone and the doctor is the product's risk.
Aim: interest
Funny line: The doctor is paid once, the clone works every weekend, and neither has ever met the patient.
- Drug companies pay to ask doctors what they think.
- Real doctors are busy and expensive to ask.
- So a startup pays them once to build a clone.
- Then it sells the clone's answers again and again.
Source: MIT Technology Review, Doctors are getting paid to create AI clones of themselves (2026-12-14) https://www.technologyreview.com/2026/12/14/1152751/doctors-are-getting-paid-500-an-hour-to-create-ai-clones-of-themselves/

Score: scale, fun_consume, fun_produce

## tue/geminimac

Hook: Google made Gemini's Mac computer use free on 15 December: a desk helper any business can try.
What happened: Mac Observer (2026-12-15): Google Gemini can now control your Mac without a paid subscription.
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: The free trial of having an assistant is now an AI moving your mouse while you watch it hesitate over the same button you do.
Source: Google, Gemini computer use on Mac (2026-12-15) https://blog.google/innovation-and-ai/products/gemini-app/computer-use-mac/

Score: fun_consume, fun_produce, utility

## tue/nanobanana

Hook: Designers can now split a Nano Banana 3 image into layers and upscale it to 8K.
What happened: 9to5Google (2026-12-08): "Prompt a flat image into separate layers: the background, the objects, and the text."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: AI images used to be like a cake you could not unbake; now you can take the cherry off without baking another one.
Source: 9to5Google, Google rolling out Nano Banana 3, new Gemini app image editor (2026-12-08) https://9to5google.com/2026/12/08/nano-banana-3/

Score: fun_consume, fun_produce, utility

## tue/musevideo

Hook: Meta's Muse Video 2 makes a 30-second AI video clip for $2.40, and advertisers can use it inside Ads Manager.
What happened: Digital Trends (2026-12-17): "Muse Video 2 can make single clips of up to 30 seconds long with sounds that line up with the action."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: The 30-second ad now costs less than the coffee for the meeting about the 30-second ad.
Source: VentureBeat, Meta's Muse Video 2 offering 30-second clips for $2.40 (2026-12-16) https://venturebeat.com/technology/metas-muse-video-2-overtakes-google-as-the-highest-scoring-ai-video-model-globally-offering-30-second-clips-for-2-40

Score: fun_consume, fun_produce, utility

## tue/mistral5

Hook: Mistral, the French AI company, released Mistral 5 Flash at $0.21 per million tokens in, and you can download it.
What happened: Mistral AI, Mistral 5 (2026-12-17): Mistral 5 Flash at $0.21 per million input tokens and $0.60 per million output tokens.
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: Most AI is rented by the word; Mistral will also let you take the whole thing home and keep it in the server cupboard.
Source: Mistral AI, Mistral 5 (2026-12-17) https://mistral.ai/news/mistral-5/

Score: fun_consume, fun_produce, utility

## tue/tpliseasy

Hook: Small business owners reading 70 cover letters written by the same chatbot
What happened: Michael Scott asks himself "Is it easy? No. Do I like it? No." It becomes a small employer reading 70 cover letters that were all written by ChatGPT.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: Small business owners reading 70 cover letters written by the same chatbot
Source: TikTok, #memetemplate https://www.tiktok.com/@clipcache1/video/7699943511474408726

Score: fun_consume, fun_produce

## tue/duplex

Hook: Google's new Gemini voice model can interrupt you mid-sentence to catch a mistake.
What happened: Google, Gemini Live Duplex 1 (2026-12-16): it can "interject mid-thought to catch a mistake".
Format: Voiceover short, 60 to 90 seconds, 9:16
Aim: humour
Funny line: After years of making AI polite, Google has proudly built one that interrupts.
Source: Google, Gemini Live Duplex 1 (2026-12-16) https://blog.google/innovation-and-ai/models-and-research/gemini-models/gemini-live-duplex-1/

Score: scale, fun_consume, fun_produce

## tue/tplconfused

Hook: Me reading that the AI boom now needs $7.9 billion of the boring chips
What happened: Will Ferrell says, slowly, that he is feeling a little confused. It becomes a leader reading that Cloudflare will sell one AI company $7.9 billion of the ordinary chips.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: Me reading that the AI boom now needs $7.9 billion of the boring chips
Source: TikTok, #memetemplate https://www.tiktok.com/@viralgreenscreenhub/video/7706509569278741782

Score: fun_consume, fun_produce

## tue/tplnervous

Hook: Me in the oral exam reading out the answers my AI agent wrote
What happened: A man sits sweating, glancing around nervously. It becomes the person whose AI agent earned their degree, in the oral exam.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: Me in the oral exam reading out the answers my AI agent wrote
Source: TikTok, #memetemplate https://www.tiktok.com/@greenscreenmemes.com/video/7720214797672779021

Score: fun_consume, fun_produce

## thu/zendesk

Hook: Zendesk charges businesses for its AI agents by the problem solved, from $0.99, with no charge per seat.
What happened: Zendesk, The outcome AI platform (2026-11-12): AI agents priced per outcome, from $0.99.
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: The AI support agent is paid on commission now, and it also marks its own homework.
Source: Zendesk, The outcome AI platform (2026-11-12) https://www.zendesk.com/blog/product-news/outcome-ai-platform/

Score: fun_consume, fun_produce, utility

## thu/lyria4

Hook: Musicians can now edit one section of a Lyria 4 song without remaking the whole track.
What happened: Google, Lyria 4 (2026-12-15): Lyria 4 plans a song before generating audio and lets creators edit a single section.
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: AI music finally got the feature every band has wanted: redo the bridge without the drummer noticing.
Source: Google, Lyria 4 (2026-12-15) https://blog.google/innovation-and-ai/models-and-research/google-deepmind/lyria-4/

Score: fun_consume, fun_produce, utility

## thu/kling45

Hook: Video makers can now draft a 45-second Kling 4.5 clip at 480p for about 63 cents.
What happened: TechNode (2026-12-15): Draft Mode "lets creators test ideas using lower-cost 480p previews before producing selected shots in 1080p".
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: AI video now has the same rule as house painting: do the cheap coat first and see if you still like the colour.
Source: Kling AI, Kling 4.5 (2026-12-14) https://kling.ai/blog/kling-4-5

Score: fun_consume, fun_produce, utility

## thu/synthid

Hook: Brands can now check a picture's AI origin with Google's SynthID Detector before they post it.
What happened: Google, New updates to SynthID Detector (2026-12-10): the Verify AI API is generally available for images.
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: Every picture now comes with a label you cannot see, and a tool to read the label you cannot see.
Source: Google, New updates to SynthID Detector (2026-12-10) https://blog.google/innovation-and-ai/technology/ai/new-updates-to-synthid-detector/

Score: fun_consume, fun_produce, utility

## thu/tplfeliz

Hook: xQc's AI developers after testing the day-night cycle for the 40th time
What happened: A man dances with total commitment to Feliz Navidad. It becomes the AI developers who stopped building the game to play it.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: xQc's AI developers after testing the day-night cycle for the 40th time
Source: TikTok, #memetemplate https://www.tiktok.com/@viralgreenscreenhub/video/7714055149739707650

Score: fun_consume, fun_produce

## thu/tplcrowd

Hook: The one AI agent that finished its task, walking past the other 42,999
What happened: Leonardo DiCaprio walks out to a roaring crowd. It becomes the one AI agent that actually finished its task, greeted by the other 42,999.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: The one AI agent that finished its task, walking past the other 42,999
Source: TikTok, #memetemplate https://www.tiktok.com/@flurrist/video/7272749964328013061

Score: fun_consume, fun_produce

## thu/nvidiasay

Hook: Nvidia, the AI chip giant, posted how to say its own name: en-VID-ee-uh.
What happened: PC Gamer (2026-12-15): Nvidia confirms how to pronounce 'en-vid-ee-uh' after politicians kept getting it wrong.
Format: Voiceover short, 60 to 90 seconds, 9:16
Aim: humour
Funny line: Nvidia, which sells the chips behind nearly every AI tool, had to post a phonetic guide to its own name, like a new kid on the first day.
Source: PC Gamer, Nvidia confirms how to pronounce 'en-vid-ee-uh' after politicians kept getting it wrong (2026-12-15) https://www.pcgamer.com/hardware/graphics-cards/nvidia-confirms-how-to-pronounce-en-vid-ee-uh-after-politicians-kept-getting-it-wrong-at-jensen-huangs-congress-hearing/

Score: scale, fun_consume, fun_produce

## thu/tplnono

Hook: Finance seeing the AI subscription was bought through the App Store
What happened: The Punisher shakes his head: "No no no no." It becomes the finance team reading that the AI app is 50% dearer in the App Store.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: Finance seeing the AI subscription was bought through the App Store
Source: TikTok, #memetemplate https://www.tiktok.com/@flurrist/video/7276797232144305414

Score: fun_consume, fun_produce

## sat/goodnews

Hook: A matcha brand, a designer, a games company and a wealth firm: small teams, big-company output.
What happened: A matcha brand of about 90 people that got 600 hours back, a designer who shipped an animation in 20 minutes, a games company whose small pods test a new service in months, and a wealth firm that prepares for interviews in minutes. Four real small-team wins, each with who it helped.
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: Ninety people selling matcha now run campaigns at the speed of a company ten times their size, and they still have time to drink it.
- A 90-person matcha brand got about 600 hours back for its events team
- A designer shipped an animation in 20 minutes that would have taken a week
- Pods of four to six at MIXI now test a new service in months, not 18
- A wealth firm cut its interview prep from hours to minutes
Source: Each story's own source https://openai.com/business/customer-stories/perfectted/

Score: scale, fun_produce, uplift

## sat/soloworks

Hook: A solo game maker, a retailer's coders, forecasters and songwriters: four AI wins.
What happened: A musician who made a game alone that went to #1 on Steam, a code-review tool one retailer says saves 450,000 hours a year, weather forecasts tens of thousands of times faster, and songwriters paid when AI remixes their songs. Four real wins, each with who it helped.
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: A full-time musician made a strategy game on the side, and it beat every studio on Steam that week.
- A solo developer's strategy game went to #1 on Steam
- One retailer's coders save 450,000 hours a year on code review, says Qodo
- The Met Office's AI weather models run tens of thousands of times faster
- Songwriters will be paid when Spotify's AI remixes use their songs
Source: Each story's own source https://www.invenglobal.com/articles/30046/solo-developed-rts-defilade-hits-1-on-steam-top-sellers-despite-disclosing-ai-use

Score: scale, fun_produce, uplift

## sat/openfloor

Hook: A country, an orchard, an online marketplace and one photo you can step inside.
What happened: Free AI helpers for everyone in South Korea, an orchard whose AI forecast beat the farmer's own count, an online marketplace whose AI clears the safe code changes, and an artist who gave away an app for stepping inside a photo. Four real wins, each with who it helped.
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: South Korea's new AI helper does not need an app: you just phone it, like it is 1995.
- Everyone in South Korea can now phone a free AI helper
- An orchard's AI forecast beat the farmer's own count
- Meesho's AI clears the safe code changes so engineers check the risky ones
- An artist built an app for stepping inside a photo, then gave it away
Source: Each story's own source https://www.koreaherald.com/article/10968849

Score: scale, fun_produce, uplift

## sat/findfix

Hook: A planet, a reaction, a vaccine hunt and a phone call: four things AI helped people find or fix.
What happened: A researcher who found a dwarf planet candidate in under five hours, a lab that found a new chemical reaction in about a month, $200 million for tuberculosis vaccines and newborn care, and phone calls translated live with no app. Four real discoveries and fixes, each with who it helped.
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: In one fortnight AI helped find a planet, a chemical reaction and a vaccine lead, and also translated someone's call about a parcel.
- A researcher found a dwarf planet candidate with Claude in under five hours
- A robot lab and AI found a new chemical reaction in about a month
- $200 million for AI-led work on TB vaccines and newborn care
- Deutsche Telekom translates ordinary phone calls live, no app needed
Source: Each story's own source https://aa.com.tr/en/artificial-intelligence/claude-ai-helps-researcher-identify-dwarf-planet-candidate/4152927

Score: scale, fun_produce, uplift

## sat/oddjobs

Hook: A hand warmer, a spy radio, a writer's one rule and some very suspicious numbers.
What happened: A phone turned into a hand warmer, a 40-year-old spy radio puzzle, a screenwriter who banned AI from writing a word, and 500 papers caught using random numbers as data. Four odd but real jobs people gave AI, each with who it helped.
Format: Good-news carousel, 6 cards, 4:5
Aim: humour
Funny line: AI's most useful jobs this fortnight included keeping someone's hands warm and catching scientists who typed in random numbers.
- Someone used AI to turn a phone into a hand warmer
- An Estonian researcher used AI to map a 40-year-old Russian radio puzzle
- A Bad Boys writer uses Claude, with one rule: it writes nothing
- An AI scan of a million papers flagged 500 with random numbers as data
Source: Each story's own source https://gizmodo.com/behold-warmly-an-app-that-turns-your-phone-into-a-hand-warmer-is-this-peak-innovation-2000853493

Score: scale, fun_produce, uplift
