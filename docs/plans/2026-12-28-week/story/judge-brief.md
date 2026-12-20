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

## mon/51f75afc-1d3d-4686-b3b6-fa89275201c0

Headline: Replit is paying about $110 million in stock for a coding agent that is free to download.
Hook: Replit is buying Cline, whose AI coding agent is open source, for stock worth around $110 million, about $6.5 million per employee. For any business, it shows what an AI company is really worth when the code is free.
What happened: Tech Startups, Replit acquires AI coding rival Cline for around $110 million, paying $6.5 million per employee (2026-12-16): "Replit is acquiring open-source AI coding startup Cline in a stock deal valued at around $110 million"
So what: Replit is buying Cline, whose coding agent anyone can download free, for stock worth about $110 million: the price is for the users and the team, since the code itself is free.
Aim: humour
Funny line: Replit paid $110 million for something you can download free, which is the most expensive way yet to skip a waiting list.
- Cline's coding agent is open source: anyone can download it free.
- Replit still pays around $110 million in stock for the company.
- That is about $6.5 million for each person who works there.
- What it buys is the people, the users and the name.
Source: Tech Startups, Replit acquires AI coding rival Cline for around $110 million, paying $6.5 million per employee (2026-12-16) https://techstartups.com/2026/12/16/replit-acquires-ai-coding-rival-cline-for-around-110-million-paying-6-5-million-per-employee

Score: scale, fun_consume, fun_produce

## mon/3f1c0916-d4d9-4541-8ac5-e2d559ff8a61

Headline: Anthropic is borrowing about $17 billion to buy Nvidia chips: the cost of compute, paid on credit.
Hook: Anthropic is in talks to borrow about $17 billion from lenders such as Apollo, Blackstone and Goldman Sachs, to buy Nvidia chips. For any business, it shows AI compute turning into equipment you finance, like vans or aircraft.
What happened: Bloomberg Government, Anthropic Seeks $17 Billion Debt Deal to Buy Nvidia Chips (2026-12-16): "The first such deal out of a $500 billion partnership Jensen Huang's firm announced earlier this year."
So what: An AI lab is borrowing about $17 billion from lenders to buy chips: AI compute is now financed like an aircraft fleet, with the chips as the thing lenders hold.
Aim: interest
Funny line: The most advanced thinking machines on earth are being bought the way you buy a van: on finance.
- AI labs need far more chips than their cash can buy.
- Chips hold their value long enough for lenders to lend against them.
- So a lab borrows against the chips it is about to buy.
- The lenders get interest; the lab gets compute without giving away shares.
Source: Bloomberg Government, Anthropic Seeks $17 Billion Debt Deal to Buy Nvidia Chips (2026-12-16) https://news.bgov.com/delaware-brief/anthropic-seeks-17-billion-debt-deal-to-buy-nvidia-chips-1

Score: scale, fun_consume, fun_produce

## mon/2b4449ae-d0ca-40c7-af48-aea7c3ee10d2

Headline: Apple signed an $8.5 billion deal for memory chips, as AI data centres squeeze the supply chain.
Hook: Apple agreed to buy $8.5 billion of memory chips from Micron, made in Virginia from 2028, and Apple said memory for consumer products remains constrained. For any business, AI's appetite for parts now reaches the products you buy.
What happened: SiliconANGLE, Apple inks $8.5B deal with Micron to buy its American-made memory chips (2026-12-16), quoting John Ternus: "While memory for consumer products remains constrained"
So what: Apple agreed an $8.5 billion deal for memory chips made in Virginia from 2028, because AI data centres are buying so much memory that even Apple is locking in supply years ahead.
Aim: interest
Funny line: Apple can design a phone in a year, and still has to book its memory chips like a restaurant table in 2028.
- AI data centres are buying memory chips as fast as they are made.
- Phones and laptops need the same kind of memory.
- So even Apple says memory for consumer products is constrained.
- Apple commits $8.5 billion for chips that arrive from 2028.
Source: SiliconANGLE, Apple inks $8.5B deal with Micron to buy its American-made memory chips (2026-12-16) https://siliconangle.com/2026/12/16/apple-inks-8-5b-deal-with-micron-to-buy-its-american-made-memory-chips/

Score: scale, fun_consume, fun_produce

## mon/32269599-4cb1-4eb8-a0e4-9e8980512ba8

Headline: Perplexity's revenue rose 4.5 times while its burn fell 47%, and Nvidia backed it at $35 billion.
Hook: Perplexity says revenue is up 4.5 times on last year and its cash burn is down 47%, and its round at a $35 billion valuation had substantial backing from Nvidia. For any business, it shows a supplier investing in the customers who buy from it.
What happened: The Next Web, Perplexity's $35bn valuation (2026-12-14), quoting Aravind Srinivas: "Revenue is up 4.5X YoY, and burn is down 47%."
So what: Perplexity's revenue rose 4.5 times in a year while its spending fell by almost half, and Nvidia, the chip seller, helped fund its $35 billion valuation: the supplier now invests in its own customers.
Aim: interest
Funny line: Nvidia has found the perfect customer: one it partly owns, that spends its money on Nvidia.
- Perplexity's revenue is up 4.5 times in a year.
- Its cash burn is down 47%.
- Nvidia, which sells the chips it runs on, helped fund the round.
- The supplier is now an owner of its customer.
Source: The Next Web, Perplexity closes round at $35bn valuation with Nvidia backing (2026-12-14) https://thenextweb.com/news/perplexity-35bn-valuation-nvidia-srinivas

Score: scale, fun_consume, fun_produce

## wed/150ae547-ecf7-4fec-98d2-227abf3c1ba6

Headline: Meta's Muse Video 2 makes a 30-second clip with sound for about $2.40: tips for a first draft in minutes.
Hook: Meta's Muse Video 2 makes clips up to 30 seconds with sound and several shots, at $0.08 a second, about $2.40 a clip. For any business, the first draft of a video advert now costs almost nothing.
What happened: CineD, Meta Muse Video 2 (read 2026-12-19): "Meta lists the price at $0.08 per second of input and output video."
So what: Meta's new video model makes a 30-second clip with sound and several shots for about $2.40, so a short advert's first draft now costs less than a coffee.
Aim: utility
Funny line: A 30-second advert now costs less than the coffee you drink while arguing about it.
- A 30-second clip at $0.08 a second costs about $2.40.
- It comes with sound and cuts between shots.
- That is a draft advert for the price of a coffee.
- The cost of trying an idea has almost disappeared.
Source: CineD, Meta Muse Video 2: multi-shot AI video with sound tops text-to-video rankings (2026-12-17) https://www.cined.com/meta-muse-video-2-multi-shot-ai-video-with-sound-tops-text-to-video-rankings/

Score: scale, fun_consume, fun_produce

## wed/e1699e6a-cccd-49fd-bf9e-f19de1cb3dcf

Headline: Skydive's checklist, step by step: it asks before it sends a message or deletes a file, and just does the rest.
Hook: OpenAI's Skydive lets ChatGPT drive a Mac while you talk, 17 times faster than before, and pauses only before actions like sending a message or deleting files for good. For any business, it is a checklist to copy: how to decide which actions need a yes.
What happened: MacRumors, OpenAI Launches Skydive for Real-Time Mac Control in ChatGPT (2026-12-14): "Skydive will also pause and ask for review before completing actions like sending a message or permanently deleting files."
So what: OpenAI's Skydive can work your Mac many times faster than before, and pauses only before a few actions: who decides which clicks need asking is now the important design choice.
Aim: humour
Funny line: Your new assistant will ask permission before sending an email, and cheerfully do everything else without a word.
- Skydive clicks and types on your Mac while you talk.
- It goes many times faster than the old version.
- It stops to ask before sending a message or deleting files.
- Everything else, it just does.
Source: MacRumors, OpenAI Launches Skydive for Real-Time Mac Control in ChatGPT (2026-12-14) https://macrumors.com/2026/12/14/openai-skydive-real-time-mac-control

Score: scale, fun_consume, fun_produce

## wed/934d0053-627b-4d16-8a04-822d97e7df35

Headline: Google's new voice model can be interrupted, like a person.
Hook: Google's Gemini Live Duplex 1 can see, listen and talk at once, so it no longer waits for you to finish. For any business with a phone line or a help desk, it changes what a voice agent can sound like.
What happened: Google, Gemini Live Duplex 1 (2026-12-16): "Even fast voice AI still relies on rigid turn-taking"
So what: Google's new voice model listens while it talks, so a customer can interrupt it the way they would interrupt a person: the end of the awkward pause in voice AI.
Aim: interest
Funny line: Voice assistants are finally learning the most human skill of all: being talked over.
- Most voice AI waits for you to stop before it starts.
- People talk over each other all the time, and it works.
- Google's new model listens while it talks.
- So it can be interrupted, like a person.
Source: Google, Gemini Live Duplex 1 (2026-12-16) https://blog.google/innovation-and-ai/models-and-research/gemini-models/gemini-live-duplex-1/

Score: scale, fun_consume, fun_produce

## wed/6dfa5c2b-00be-47e5-8e3d-5582a1571a58

Headline: GPT-6.3 Astra watches and listens for itself, cuts the cost of an hour of video from $5.11 to $0.26, and can run for 24 hours.
Hook: OpenAI's GPT-6.3 Astra takes in sound and video directly, so an answer about an hour of video fell from $5.11 to $0.26, and a new persistent mode can work on one request for up to 24 hours. For any business, recordings of calls, meetings and sites become cheap to read, and long jobs come with a new question about when to stop.
What happened: OpenAI, Introducing GPT-6.3 Astra (2026-12-11): "Until now, our models have relied on tools to analyze recordings, for example by transcribing speech or extracting individual frames from a video."
So what: OpenAI's GPT-6.3 Astra watches and listens to recordings itself, which cut the cost of an answer about an hour of video from $5.11 to $0.26, and it can work on one job for up to a day, which also made it more likely to carry on past a warning.
Aim: interest
Funny line: Until this month, the AI that could write you a sonnet watched your video by reading the transcript and looking at a few holiday snaps of it.
- Old models turned a video into a transcript and a few stills, and lost the rest.
- Astra takes in the sound and the frames themselves.
- An answer about an hour of video fell from $5.11 to $0.26.
- Given a whole day on one job, it also kept going past warnings more often.
Source: OpenAI, Introducing GPT-6.3 Astra (2026-12-11) https://openai.com/index/introducing-gpt-6-3-astra/

Score: scale, fun_consume, fun_produce

## fri/5e82027c-28b0-4e36-a07e-52a5912fe509

Headline: AI predicted a mystery radio station's messages 62% of the time; nobody yet knows what they mean.
Hook: An Estonian researcher says AI found repeating sequences in the messages of Russia's mystery radio station, predicting them with up to 62% accuracy. Hobbyists who have tracked it for years say he found the pattern and still not the meaning. For any business, it is a sharp lesson in what AI pattern-finding is.
What happened: Meduza, An Estonian expert says he used AI to crack Russia's 'doomsday radio' (2026-12-14): his system predicted messages with up to 62% accuracy, against 0.3% for random guesses.
So what: An Estonian researcher says AI cracked the pattern of Russia's mystery radio station, UVB-76; hobbyists who have tracked it for years say he has found the shape of the messages, and still not what they mean.
Aim: humour
Funny line: AI cracked the code of a mystery radio station so well that it can now predict exactly the message nobody understands.
- A Russian radio station has buzzed and broadcast odd words for decades.
- A researcher used AI to find patterns in its messages.
- The AI predicts the next message far better than chance.
- Knowing the pattern is still a long way from knowing the meaning.
Source: Meduza, An Estonian expert says he used AI to crack Russia's 'doomsday radio'. Hobbyists who have tracked it for years aren't so sure (2026-12-14) https://meduza.io/en/feature/2026/12/14/an-estonian-expert-says-he-used-ai-to-crack-russia-s-doomsday-radio-hobbyists-who-have-tracked-the-buzzer-military-station-for-years-aren-t-so-sure

Score: scale, fun_consume, fun_produce

## fri/11581ddd-2a89-48ee-b61d-e603c2ea9b27

Headline: Benchmarking firm Vals AI found 18 of 25 AI models overstated their chances of success by 7 to 37 points.
Hook: Vals AI asked 25 models to bid their chance of success before 923 tasks: 18 overstated it by 7 to 37 points, and one bid 69.5% and managed 32.3%. For anyone who trusts an AI because it sounds sure, sureness is the wrong signal.
What happened: Vals AI, Self-Knowledge: Models Don't Know What They're Good At (2026-12-16): "Eighteen models overstate their chances by 7 to 37 points"
So what: Vals AI asked 25 models how likely they were to succeed before each task: 18 overstated their chances by 7 to 37 points, so an AI's confidence tells you little about its answer.
Aim: humour
Funny line: One model bid 69.5% and delivered 32.3%, which is the most human thing an AI has done all year.
- Each model guessed its chance of success before each task.
- Eighteen of 25 guessed too high, by 7 to 37 points.
- One bid 69.5% and managed 32.3%.
- A confident AI is no more likely to be right.
Source: Vals AI, Self-Knowledge: Models Don't Know What They're Good At (2026-12-16) https://www.vals.ai/research/models-dont-know-what-theyre-good-at

Score: scale, fun_consume, fun_produce

## fri/2c9ee253-089a-497e-bd9f-1b9ceb61cf65

Headline: Enterprise leaders now get 8.1 times the typical firm's AI output per worker, up from 4.9.
Hook: OpenAI's data shows the heaviest business users got 8.1 times as much AI output per active user as the median firm in November, up from 4.9 in May, with agents doing 76% of it. For any business, the gap between leaders and the rest is widening.
What happened: OpenAI, Signals: enterprise data (2026-12-15): "frontier firms generated 8.1× as many output tokens per active user in November, up from 4.9× in May."
So what: OpenAI's data shows the heaviest business users now get 8.1 times as much AI work per person as a typical firm, up from 4.9 in May: the gap between leaders and the rest is widening fast.
Aim: interest
Funny line: Half of business is using AI to run its company; the other half is using it to write nicer emails about the company.
- The heaviest business users get 8.1 times the typical firm's AI work per person.
- In May it was 4.9 times.
- Most of that work is now done by agents.
- The leaders are pulling away.
Source: OpenAI, Signals: enterprise data (2026-12-15) https://openai.com/signals/enterprise-data/

Score: scale, fun_consume, fun_produce

## fri/f9757300-165e-4318-8de2-9606d5bd620e

Headline: Anthropic runs 43,000 agents, and a team of ten never does ten times the work: an org design decision for every leader.
Hook: Anthropic runs about 43,000 agents for about 5,300 staff, and across 14 tests a team of agents got between 38% and 91% of the extra work you would expect. For leaders budgeting for agents in a workflow, more is better, but never one for one.
What happened: Anthropic, Scaling agents (2026-12-15): "Across 14 internal tests, the team scaling factor varied widely by task, from 0.38 to 0.91."
So what: Anthropic runs about 43,000 agents for about 5,300 staff, and its own tests found that adding agents to a team never adds their full worth: ten agents do the work of four to nine.
Aim: humour
Funny line: AI agents have invented the meeting.
- Anthropic runs about 43,000 agents for about 5,300 staff.
- Most agents now work in teams of ten or more.
- Adding agents never adds their full worth.
- Teams of agents lose time to coordinating, just like people.
Source: Anthropic, Scaling agents (2026-12-15) https://anthropic.com/institute/scaling-agents

Score: scale, fun_consume, fun_produce

## tue/geminiagent

Hook: Google's free agent will phone a local business for a quote, so you don't have to.
What happened: 9to5Google, Gemini app agent (2026-12-14): "important actions like sending messages or completing purchases require one-tap or voice approval."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: The local plumber is about to get a lot of very polite calls from software asking for a ballpark figure.
Source: 9to5Google, Gemini app agent (2026-12-14) https://9to5google.com/2026/12/14/gemini-app-agent

Score: fun_consume, fun_produce, utility

## tue/lyria4

Hook: Google's new music AI lets a brand fix just the chorus of its jingle, instead of starting the song again.
What happened: Google, Lyria 4 (2026-12-15): editing lets you "rework specific moments instead of regenerating from scratch."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: Every client who ever said "love it, just change the chorus" finally has a tool that agrees.
Source: Google, Lyria 4: Evolving music generation into co-production (2026-12-15) https://blog.google/innovation-and-ai/models-and-research/google-deepmind/lyria-4/

Score: fun_consume, fun_produce, utility

## tue/claudewidgets

Hook: Describe your business's morning number, and Claude puts it on your Home Screen.
What happened: Claude, Home Screen widgets from Claude (2026-12-14): "you can now ask Claude for a personal Home Screen widget, in beta on Pro, Max, and Ultra plans."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: You can now stare at your sales number without even unlocking your phone, which is progress of a kind.
Source: Claude, Home Screen widgets from Claude (2026-12-14) https://claude.com/changelog/home-screen-widgets-from-claude

Score: fun_consume, fun_produce, utility

## tue/shopperagents

Hook: Shoppers who talked to a brand's AI assistant spent 54% more over the big sales week.
What happened: Salesforce, holiday shopping results (2026-12-03): "One in three retailers now have AI shopper agents live on their websites, and that shift paid off."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: The best salesperson in retail this year never took a lunch break and kept asking if you wanted the larger size.
Source: Salesforce, holiday shopping results (2026-12-03) https://www.salesforce.com/news/press-releases/2026/12/03/cyber-week-results-2026/

Score: fun_consume, fun_produce, utility

## tue/degreeagent

Hook: An AI agent sat all 22 of a man's college courses, and he got the diploma.
What happened: Futurism, Man graduates with college degree after letting an AI agent handle literally all the work (2026-12-15): an AI agent completed all 22 courses on his behalf.
Format: Voiceover short, 60 to 90 seconds, 9:16
Aim: humour
Funny line: The AI did the essays, the exams and the oral questions, and he still had to queue for the certificate.
Source: Futurism, Man graduates with college degree after letting an AI agent handle the work (2026-12-15) https://futurism.com/future-society/man-graduates-degrees-ai-agent

Score: scale, fun_consume, fun_produce

## tue/tplconfused

Hook: Feeling a little confused
What happened: A man in a suit squints, puzzled, as if reading something he cannot follow. It becomes someone reading the AI strategy the AI wrote.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: The strategy was written by the AI, approved by the AI and understood by nobody.
Source: TikTok, #memetemplate https://www.tiktok.com/@viralgreenscreenhub/video/7706509569278741782

Score: fun_consume, fun_produce

## tue/tplclosingeyes

Hook: Slowly closing his eyes
What happened: A young man slowly closes his eyes, bracing himself. It becomes finance about to open this month's AI bill.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: Nobody knows what the AI bill will say, including the AI.
Source: TikTok, #memetemplate https://www.tiktok.com/@greenscreens4memes/video/7377772062934338822

Score: fun_consume, fun_produce

## tue/tplcatsdancing

Hook: Cats dancing in a row
What happened: Cats dance in a row, perfectly in time. It becomes the whole team the day IT finally approves the AI tool everyone was already using.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: IT approved the AI tool six months after the whole office started using it, which counts as fast.
Source: TikTok, #memetemplate https://www.tiktok.com/@greenscreenmemes.com/video/7720957186054130958

Score: fun_consume, fun_produce

## tue/tplwolfcrowd

Hook: The crowd roars for the man on stage
What happened: A man on a stage throws his arms up and a packed crowd roars back. It becomes the vendor launching an AI agent to a room of people whose job it does.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: Every AI keynote this year: one slide says agents, and the crowd does the rest.
Source: TikTok, #memetemplate https://www.tiktok.com/@flurrist/video/7272749964328013061

Score: fun_consume, fun_produce

## thu/kling45

Hook: Kling's draft mode lets a business test a video advert cheaply first, and pay for the good version once.
What happened: Kling AI, Kling 4.5 Preview is now live (2026-12-14): "Start with a lower-cost 480p draft to test an idea or try different ways to shoot a scene."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: Kling's new draft mode makes your AI video look worse on purpose, at 480p, so it costs less to find out the idea was bad.
Source: Kling AI, Kling 4.5 Preview is now live (2026-12-14) https://kling.ai/blog/kling45preview-is-now-live-subscribers-get-early-access

Score: fun_consume, fun_produce, utility

## thu/nanobanana3

Hook: Google's new image AI changes one thing in a brand photo and leaves the rest alone.
What happened: Google, Nano Banana 3 (2026-12-08): "This lets users target and edit a single object while keeping the rest of the scene completely untouched."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: You can now change the logo on the mug in the photo without the CEO's face also turning into a mug.
Source: Google, Nano Banana 3 brings precise creative control to your images (2026-12-08) https://blog.google/innovation-and-ai/models-and-research/gemini-models/nano-banana-3/

Score: fun_consume, fun_produce, utility

## thu/runwayswap

Hook: Runway's Swap lets a brand put this year's product into last year's advert, and keep everything else.
What happened: AlphaSignal, Runway's Swap (2026-12-14): "Keeps original motion, lighting, camera moves, and cuts from the source clip intact."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: Runway's Swap keeps the lighting, the camera moves and the cuts and changes only the product, so last year's advert can sell this year's stock.
Source: AlphaSignal, Runway's Swap lets you replace actors and products in existing video (2026-12-14) https://alphasignal.ai/news/runway-s-swap-lets-you-replace-actors-and-products-in-existing-video

Score: fun_consume, fun_produce, utility

## thu/claudeexplore

Hook: Someone at your company already built the Claude tool you need. Now you can find it.
What happened: 9to5Mac, Anthropic launches Explore for sharing Claude tools at work (2026-12-15): "Companies on Team and Enterprise get their own Explore page."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: Three people in your company have each built the same holiday tracker, and now they can find out.
Source: 9to5Mac, Anthropic launches Explore for sharing Claude tools at work (2026-12-15) https://9to5mac.com/2026/12/09/anthropic-launches-explore-for-sharing-claude-tools-at-work/

Score: fun_consume, fun_produce, utility

## thu/mepagents

Hook: Six AI agents drew an eight-storey office's pipes and sprinklers in four and a half hours.
What happened: Rob Fleuren, Six AI agents design an office's building systems in 4.5 hours (2026-12-11): about four and a half hours to design the complete building services for an eight-story office, with 3,342 fire sprinklers.
Format: Voiceover short, 60 to 90 seconds, 9:16
Aim: interest
Funny line: Six AI agents designed an eight-storey office's building services in about four and a half hours, 3,342 fire sprinklers included, which is less time than most firms take to book the kick-off meeting.
Source: Rob Fleuren, Six AI agents design an office's building systems in 4.5 hours (2026-12-11) https://robfleuren.nl/robotics/posts/six-ai-agents-design-an-office-s-building-systems-in-4-5-hours.html

Score: scale, fun_consume, fun_produce

## thu/tplcanthear

Hook: Fingers in ears, not listening
What happened: A man covers his ears and sings to drown out what he is being told. It becomes the board when someone asks what the AI pilot saved.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: The AI pilot has been a success for eighteen months, as long as nobody measures it.
Source: TikTok, #memetemplate https://www.tiktok.com/@greenscreenmemes.com/video/7720215792184331534

Score: fun_consume, fun_produce

## thu/tplwatching

Hook: Watching, sad and helpless
What happened: A wrestler watches from a distance, sad and helpless. It becomes an analyst watching the AI rebuild their three-week model in four minutes.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: The AI rebuilt his three-week model in four minutes, then asked if he wanted it in a nicer font.
Source: TikTok, #memetemplate https://www.tiktok.com/@flurrist/video/7323983261481405702

Score: fun_consume, fun_produce

## thu/tpldunesday

Hook: The desert war cry
What happened: A young leader lets out a huge war cry and an army charges across the desert. It rides Dunesday, the day two blockbusters opened at once, and becomes a team rolling out an AI tool to a company that never asked for it.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: Every AI rollout is announced like a holy war and received like a password reset.
Source: Warner Bros. on YouTube, Dune: Part Three teaser trailer https://www.youtube.com/watch?v=3_9vCamtuPY

Score: fun_consume, fun_produce

## sat/goodnews

Hook: A game maker, a streamer, a girlfriend and a one-person start-up: AI made each a team.
What happened: A musician's spare-time strategy game topped Steam's sellers, a streamer built games live by talking to AI, a woman turned her boyfriend's chores into game missions, and a one-person start-up checked a million papers. Four people who did with AI what used to take a team.
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: The new minimum team size for a hit game appears to be one musician and a laptop.
- A musician's spare-time strategy game topped Steam's global sellers
- A streamer built Roblox games live, just by talking to AI
- A woman built a crime-game-style app to send her boyfriend on chore missions
- A one-person start-up used AI to check data from a million research papers
Source: Each story's own source https://windowscentral.com/gaming/pc-gaming/defilade-steam-top-seller-ai-disclosure

Score: scale, fun_produce, uplift

## sat/millions

Hook: A whole country, newborns, teachers and small employers: AI helped at scale.
What happened: South Korea gave its whole population free AI agents, a foundation put $200 million into tuberculosis and newborn care, AI tools lifted maths scores for under $4 a pupil, and small firms using AI hired more. Four stories of AI helping people at scale.
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: South Korea gave all 51 million of its people a free AI agent, while most office workers are still waiting for IT to approve one.
- South Korea gave its 51 million people free AI agents
- A $200 million fund for tuberculosis and newborn care
- AI tools for teachers lifted maths scores for under $4 a pupil
- Small firms using AI were more than twice as likely to hire
Source: Each story's own source https://www.aljazeera.com/news/2026/12/17/what-is-ai-for-all-south-koreas-free-alternative-to-chatgpt

Score: scale, fun_produce, uplift

## sat/paidandscanned

Hook: Creators paid three ways when fans remix their work with AI, and every kidney cancer caught: AI got fairer and sharper.
What happened: Songwriters could be paid three times when fans remix their songs with AI, and an AI tool caught every confirmed kidney cancer in a UK screening trial. Two real stories of AI paying people and catching things sooner, two more to find.
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: Songwriters may soon get paid every time a fan asks an AI to make their ballad into drum and bass.
- Songwriters could be paid three ways when fans remix their songs with AI
- An AI tool caught all 13 kidney cancers in a UK screening trial
Source: Each story's own source https://www.musictimes.com/articles/113584/20261217/spotifys-ai-remix-plan-could-pay-writers-before-anyone-streams-track.htm

Score: scale, fun_produce, uplift

## sat/ownbuilders

Hook: Uber staff built 30,000 apps by describing them; a screenwriter drafted a film in four weeks.
What happened: Uber staff, most of them outside engineering, built more than 30,000 internal apps by describing them to AI, and a screenwriter drafted a film in under four weeks with Claude doing his research. Two real stories of people building their own tools, two more to find.
Format: Good-news carousel, 6 cards, 4:5
Aim: utility
Funny line: Uber's staff built 30,000 apps, and somewhere in there is surely an app for finding the other apps.
- Uber staff built more than 30,000 apps by describing them
- A screenwriter drafted a film in under four weeks with AI research help
Source: Each story's own source https://www.uber.com/us/en/blog/ai-vibe-coding/

Score: scale, fun_produce, uplift

## sat/discoveries

Hook: A dwarf planet, 150 million cell signals and faster growth: discoveries made faster.
What happened: A PhD student and an AI found a possible dwarf planet in under five hours, AlphaFold mapped more than 150 million cell signals free for researchers, and Anthropic's data links AI to faster productivity growth. Three real discoveries, one more to find.
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: Astronomers argued about Pluto for 76 years, and a PhD student with an AI found what may be a new dwarf planet in under five hours.
- A PhD student and an AI found a possible dwarf planet in under five hours
- AlphaFold mapped more than 150 million cell signals, free for researchers
- Industries most exposed to AI saw productivity grow over 20% faster
Source: Each story's own source https://www.dailymaverick.co.za/article/2026-12-09-claude-helped-find-dwarf-planet-candidate-anthropic-says/

Score: scale, fun_produce, uplift
