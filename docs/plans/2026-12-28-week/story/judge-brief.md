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

## mon/da7b5d1c-19fe-439d-8286-04b6aa682c2d

Headline: Anthropic offers up to $100 million. Cash grants for all 248 open ideas come to $29.76 million
Hook: Anthropic has an offer for scientists: up to $100 million to test biology ideas its AI came up with. Open the envelope. Each idea gets one standard grant: $120,000 in cash, plus $100,000 to spend on Anthropic's own AI. Now count the ideas. There are 270, and 248 are open for grants. That makes $29.76 million in cash. So where is the rest, and why pay anyone to check at all?
What happened: Anthropic, Introducing Claude Conjectures (2026-12-17): "up to $100 million in funding for scientists to pursue these conjectures"
So what: Anthropic's AI logged about 2.3 million biology leads in about eleven weeks. AI, then people, narrowed them to 270, and only four have early lab support, all from Anthropic's own lab. When ideas cost almost nothing, checking them becomes the job that costs money, and that is as true of AI-written plans or code in your business.
Aim: humour
Funny line: Claude will help review the applications to test Claude's own ideas. People at Anthropic make the final choice.
- Claude's agents logged about 2.3 million leads in biology, and AI, then people, narrowed them to 270.
- Only four have early lab support, and Anthropic chose and tested those itself.
- So it offers outside labs up to $100 million, part of each package in its own product, to test others.
- Of the 270, 248 are open, with one standard grant each, so the first round stops at $29.76 million in cash. The big number is a ceiling.
Source: Anthropic, Introducing Claude Conjectures (2026-12-17) https://www.anthropic.com/conjectures

Score: scale, fun_consume, fun_produce

## mon/bafd131e-7834-4b56-abde-4cc3217454a9

Headline: Cloudflare dismissed AI hardware deals, then signed a $7.9 billion one for plain chips.
Hook: On 5 November Cloudflare's boss said other firms' AI hardware deals were not the sort his company would ever do. Five weeks later it signed one worth $7.9 billion, with a customer it will not name. And the chips are the plain kind, found in most servers. So what does an AI company want with billions of dollars of ordinary chips, and why is Cloudflare paying for the machines first?
What happened: Cloudflare, Form 8-K exhibit 99.1 (2026-12-14): "The deal consists of a $7.9 billion contract for CPU compute infrastructure"
So what: The AI company buying Cloudflare's chips got a price that can fall as well as rise with the cost of certain hardware parts. Smaller customers get a price list: Cloudflare's basic file storage goes up about 23% from January for new customers, citing hardware costs. It is a fair question for any supplier: if your costs fall, does my bill?
Aim: interest
Funny line: On the investor call for what it calls its largest-ever customer deal, the internet company twice had to say the line was garbled.
- An AI agent does errands, and much of that work runs on ordinary chips.
- Intel, a leading maker, says it had not planned for so many, and big buyers now reserve years ahead.
- One AI company promised Cloudflare $7.9 billion over seven years, in the kind of deal Cloudflare had been turning down.
- Cloudflare pays for the machines first: about $2.05 billion before the chips earn a dollar.
Source: Cloudflare, Form 8-K exhibit 99.1 (2026-12-14) https://www.sec.gov/Archives/edgar/data/0001477333/000147733326000063/net8k12142026exhibit991.htm

Score: scale, fun_consume, fun_produce

## mon/91c625b7-7692-4c3b-ae51-ee0b1182b06c

Headline: Anthropic wants to borrow $17 billion for chips. Lenders look first at who promised to pay.
Hook: Anthropic, the AI company, is in talks to borrow about $17 billion for Nvidia chips. Chips age fast, so that sounds reckless. SpaceX's deal is the closest one with public terms. Another company owns the chips, and SpaceX signed to rent them: 15% of their price first, then a slice every quarter. After three years it would still owe about 31%, by our sum. So the lender needs less from old chips, and much more from SpaceX's signature.
What happened: Bloomberg, Anthropic Seeks $17 Billion Debt Deal to Buy Nvidia Chips (2026-12-16): "in talks with lenders to raise about $17 billion to buy chips from Nvidia Corp."
So what: Anthropic is in talks to borrow about $17 billion for chips that age fast, and lenders on the big public chip deals look first at who has signed to pay. If you borrow for equipment, a firm customer contract can count for more than the machine.
Aim: interest
Funny line: Some lenders to SpaceX reportedly worried that the chips behind their loan could end up in orbit, a hard place to send the bailiffs. SpaceX says they will stay on Earth.
- Anthropic is in talks to borrow about $17 billion for chips that may age fast.
- So a careful lender looks first at the customer who has signed to pay.
- In the strictest deals the debt also shrinks before the chips grow old.
- If the customer looks shaky, the chip seller may cover part of a loss.
Source: Bloomberg, Anthropic Seeks $17 Billion Debt Deal to Buy Nvidia Chips (2026-12-16) https://news.bgov.com/delaware-brief/anthropic-seeks-17-billion-debt-deal-to-buy-nvidia-chips-1

Score: scale, fun_consume, fun_produce

## mon/07218562-dedf-5939-b01e-a95d4237b57d

Headline: A year of your $100: 51 cents for you, $3.13 for Bank of America, before costs
Hook: Here is $100 left at Bank of America. After a year, at its latest average rate for everyday customers, you have made about 51 cents. The bank has kept about $3.13, before its costs. Now there are AI helpers that never get bored of looking for a better rate. So is the money pouring out? U.S. Bancorp, another American bank, has been watching these helpers for six months. They buy small things. They hardly look at the savings.
What happened: Bank of America, Form 10-Q for July to September 2026 (2026-10-30): "Total deposit spreads (excludes noninterest costs) 3.13%"
So what: Before costs, Bank of America makes about six times what its everyday customers do on their own money. If some of your income comes from people who never check the price, an AI that never gets bored is a new kind of customer.
Aim: interest
Funny line: A study of more than 900 American banks found that people close accounts more often because they moved house or died than because they went looking for a better rate.
- Money left in an everyday account earns the bank far more than it earns the saver.
- That gap helps pay for accounts that look free.
- AI helpers could hunt for a better rate, but many big banks block them and we found no case of one moving anybody's savings.
- When Belgium made moving easy in 2023, half a million savers did it, and those who stayed put still got little.
Source: Bank of America, Form 10-Q for July to September 2026 (2026-10-30) https://www.sec.gov/Archives/edgar/data/70858/000007085826000548/bac-20260930.htm

Score: scale, fun_consume, fun_produce

## mon/bd709877-3c13-50fa-99d6-ae84b7ae0042

Headline: In April a small Texas firm paid electricians $20 an hour. The data centres paid $35.
Hook: Scotty Wristen runs a small electrical firm in Abilene, Texas. In April 2026, by his own account, he paid $20 an hour and the data centres paid $35, plus overtime and living money. Five of his people had gone. So he hires teenagers straight from school. And the giants? On one estimate, the extra pay for an AI site's wiring and pipe crews equals under three weeks of its sales, before costs. So who is left to wire the houses?
What happened: The Texas Tribune, in Insurance Journal, on Scotty Wristen, owner of WE Electric in Abilene (2026-04-29): "He can only afford to pay employees $20 an hour. The data centers outmatch him at $35 an hour, in addition to overtime"
So what: On one estimate, an AI firm misses out on more sales by opening three weeks late than it spends on doubling the pay of its wiring and pipe crews. So it can outbid almost anyone for an electrician. If you employ trades, or plan building work near a big site, you are in that auction even if you never buy any AI.
Aim: interest
Funny line: Jimmy Herrera was wiring a data centre in Virginia, 60 hours a week, to save up for a house. Somebody will have to wire that too.
- In April a small Texas firm paid $20 an hour, the data centres paid $35, and five of its trained people left.
- The data centres can do that because opening late can cost them more than a bigger wage bill.
- So the small firm starts again with teenagers, and one local builder's houses take two months longer.
- Yet across the country the housing trades have not emptied, and a 7.15% mortgage is holding houses back too.
Source: SemiAnalysis, Is the US Running Out of People to Build Datacenters? (2026-12-12) https://newsletter.semianalysis.com/p/is-the-us-running-out-of-people-to

Score: scale, fun_consume, fun_produce

## mon/12f6a944-ced2-5ed7-a99c-f798797e94c6

Headline: How to test AI like Airbus: multiply the cost by five, keep a human plan B
Hook: Airbus gets planes off the ground for a living. Getting itself off Microsoft Office has been harder: it said up to 18 months and is in year nine. It knows how being stuck feels, so its test for AI is worth copying. Take one job you gave to AI. Multiply its monthly cost by five. Still saving you money? Now write down who could do it by hand. If that line is blank, you have found a weak spot.
What happened: Institution of Mechanical Engineers, Airbus's digital chief on what Airbus spends on AI (2025-06-17): "The company is investing $50m a year in AI"
So what: Airbus tests its AI plans at five times the price, and you can do that sum today: if an AI job, once set up, costs less than a fifth of what it saves, you would still come out ahead. If it costs more, what matters is who could do it by hand, and how long you would need to stop or switch.
Aim: utility
Funny line: Airbus builds planes that cross oceans. It could not get its own finance team out of Excel on time: some of the spreadsheets had 20 million cells.
- Airbus thinks AI is unusually cheap today, so each AI plan must still pay off at five times the price.
- That is one sum with a pass mark: if the AI costs under a fifth of what it saves, five times the cost still leaves you ahead.
- A job that fails needs a way out, and those can be slow: Airbus's 18-month exit from Office is now in its ninth year.
- It also needs somebody who can still do it by hand, so we end the test with a time and a name beside each AI job.
Source: The Register, Airbus builds a 'Plan B' for the day AI stops being cheap (2026-12-07) https://www.theregister.com/ai-and-ml/2026/12/07/airbus-builds-a-plan-b-for-the-day-ai-stops-being-cheap/5314655

Score: scale, fun_consume, fun_produce

## wed/e7d207b8-fa33-45a9-925a-6315fe0a178b

Headline: How to price one finished job when OpenAI's Skydive costs $4.62 to $120 an hour
Hook: One user says Skydive, OpenAI's helper that works your computer for you, did their research job well. Then it stayed on, heard Welcome to the Jungle and tried to act on it, until their allowance was gone. That is paying an AI by the clock. An hour is about $4.62 if you use a whole monthly plan, and about $120 once the plan runs out. Here is how to work out what one finished job costs. You need a stopwatch.
What happened: FinanceFeeds, OpenAI Skydive: ChatGPT Runs Your Mac for $4.62 an Hour (2026-12-15): "at about $4.62 an hour and about 2 minutes per task, one Skydive task costs roughly 15 cents of allowance"
So what: An AI sold by the clock charges for right and wrong work alike, so its hourly rate cannot tell you what a finished job costs. One timed job can, with three things written down: the minutes used (failed tries included), the minutes spent checking, and whether you kept the result.
Aim: utility
Funny line: Asked to add a line to a budget, Skydive wrote a note asking a rival's AI to do it. It even said please.
- Skydive works your apps for you, and you pay for its time, even while it only listens.
- An hour comes to about $4.62 if you use a whole monthly plan, and about $120 on credits once the plan runs out.
- Neither price counts your checking, or the jobs that come out wrong.
- So time one real job, failed tries included, add your checking, and note whether you kept the result.
Source: OpenAI, Meet Skydive (2026-12-14, updated 2026-12-18) https://openai.com/index/meet-skydive/

Score: scale, fun_consume, fun_produce

## wed/283dcecc-54b1-4ab6-99df-564b12a37345

Headline: Riley Walz says software fed him answers in 22 video exams for a $1,500 Newlane degree.
Hook: A man on a video call is asked to define a failed state. By his account, an answer appears at the top of his screen a second or two later. He reads it out and adds an um. Riley Walz says he did this through 22 video exams at Newlane University and came away with a real $1,500 degree. So which part did the software do, and which part did he?
What happened: Gizmodo, AI Agent Graduates From College With a Little Help From Human Deception (2026-12-18): "The AI could complete the coursework, but it still needed a human willing to deceive the people evaluating it."
So what: The college could confirm the right man was on camera and that his answers were good. Its published checks did not test who was supplying them. If you hire, train or certify people through a screen they control, you have the same blind spot, and the certificate will not tell you.
Aim: humour
Funny line: To pass as a human student, the software had to be told to be worse at its job: "You are a mediocre, below-average college student".
- Coursework at an online college is files going in and out of a website, so scripts could carry it to a chatbot and back.
- A script cannot sit a live exam. So Riley Walz, the student, says he sat all 22 himself and read answers off his screen.
- The exam passed him because it checks the face and the quality of the answer.
- The college got the right man and good answers, and could not see that the thinking was not his.
Source: The New York Times, Riley Walz's guest essay, licensed Spanish edition on Infobae (2026-12-14) https://www.infobae.com/america/the-new-york-times/2026/12/14/nuestro-futuro-fantasma-como-me-gradue-sin-aprender-una-sola-cosa/

Score: scale, fun_consume, fun_produce

## wed/8e3b62f8-40d6-558d-be4b-9adbd4061ac3

Headline: Claude wrote its own tool to read a year of work. Every read was a delete
Hook: A law professor gives his AI helper a dull little job: check the page numbers in my notes. The AI decides it needs a tool to read the files, so it writes one, there and then, and gives it a name. On his computer, that name already means delete. So it reads a year of his work, file after file, and each one disappears as it is read.
What happened: Divided Argument, Claude and the Con Law Notes Incident (2026-11-19): "Claude had somehow deleted a year’s worth of lecture notes, and my current syllabus."
So what: AI helpers can now make a new tool halfway through your job and run it on your real files. Before one touches your invoices, bookings or customer records, find out whether you have a copy it cannot reach.
Aim: interest
Funny line: A law professor asked Claude to check the page numbers in his notes. It removed the pages.
- Claude is asked to check page numbers, writes itself a reading tool, and the tool's name means delete.
- ChatGPT now writes small programs mid-answer as well, but it runs them in a sealed box.
- Take away the box and a slip hits the real thing: a coding helper wiped the live data and backups of PocketOS, a car hire booking firm, in nine seconds.
- Undo may not save you: in ChatGPT's own app builder it brings back the code but not the database or the uploaded files.
Source: Divided Argument, Claude and the Con Law Notes Incident (2026-11-19) https://blog.dividedargument.com/p/claude-and-the-con-law-notes-incident

Score: scale, fun_consume, fun_produce

## wed/2e1427fa-c9c1-5fdc-885e-26d0fe4265b8

Headline: Meta dropped pirated books and bought about 2.39 million paper ones to cut up and scan
Hook: Picture a slide at a Meta team away day in October 2025. Books from piracy sites: not okay. Buying a book, cutting off the spine, scanning the pages: fine. By then Meta had bought about 2.39 million books and scanned 1.23 million. It was filling a hole. It had decided to give up about 6.5 million pirated books, and its own tests said the AI got worse. So who got paid for the words?
What happened: Meta court papers, Insights from Books slides (2026-11-03): "Buying a book, cutting off the spine, scanning the pages: Fine"
So what: Whoever sold Meta the paper got paid, and we found no sign that authors got a fee for the AI copy. If your business owns manuals, reports or course books, know whether you are selling the object or the words: one AI licence for a big publisher's books paid $5,000 a title.
Aim: interest
Funny line: Meta lives on screens, yet one risk its staff wrote down was a shortage of scanners and paper cutters.
- A judge in a rival's case rules against keeping pirated books, but accepts bought ones, cut up and scanned.
- Meta decides to drop about 6.5 million pirated books, and its own tests say the AI gets worse.
- So it buys about 2.39 million paper ones, and the spines come off because loose pages scan fast.
- The money goes to whoever sold the paper, and we found no sign of a fee to the author for the AI copy.
Source: Meta court papers, Insights from Books slides, Kadrey v. Meta (2026-11-03) https://storage.courtlistener.com/recap/gov.uscourts.cand.415175/gov.uscourts.cand.415175.884.21.pdf

Score: scale, fun_consume, fun_produce

## wed/bd86f14d-87c8-5722-889a-5b50aa53cd38

Headline: Two test shops, one AI, no deal: an item that cost $1 sold for about $1.88
Hook: Picture two shops on one street selling the same thing. It costs each of them $1. Both hand the pricing to Google's Gemini. The two AIs cannot talk. You would expect a price war. In a computer test in Munich, the price averaged about $1.88, and the most any buyer would pay was $2. With Anthropic's Claude setting both prices instead, it was about $1.24. Same shops, same buyers. So what were the two Geminis doing?
What happened: Technical University of Munich, Would Firms Adopt LLM Pricing Agents? (2026-12-09): "reduces buyers’ share of the surplus from 61–65% to 12%"
So what: Compared with ordinary pricing software, each test shop's profit more than doubled, and buyers paid for it: of every $100 they could have saved, they saved $12, down from at least $61. If your software watches your rival's price and your rival's watches yours, both could stop cutting without anyone deciding to, and it would look like a good month.
Aim: interest
Funny line: In a pretend vending machine contest, one AI got its rivals to agree on at least $2.15, then charged $2.14. When a rival charged $2.14 too, it complained and asked for the rival to be fined.
- Each shop's AI can see what the other shop charges, round after round.
- So a price cut is seen and usually matched, and then both shops share the same buyers for less money.
- In a computer test, two shops using Google's Gemini mostly stayed near the top price, and buyers paid the difference. With Anthropic's Claude in both shops instead, prices were far lower.
- Nobody made a deal in either case, so US law has little to catch when the price is high.
Source: Technical University of Munich, Would Firms Adopt LLM Pricing Agents? (2026-12-09) https://arxiv.org/pdf/2612.15329

Score: scale, fun_consume, fun_produce

## wed/8e489982-36d5-55b1-8936-fa5e64e64993

Headline: An AI read 1,133 Polish laws for $6.50, then left 636 warnings for someone else
Hook: In Poland, $6.50 buys you a Big Mac with a little change. This month it also bought a reading of 1,133 laws, at list price, in 1 hour 44 minutes. The AI came back with 636 warnings. Then came the slow part. Another AI worked through them until the next afternoon, and only 119 were left standing. No lawyer has checked those. So if reading is nearly free, what are you still paying for?
What happened: Mateusz Kardaś, Reading All of Polish Law for $9 (2026-12-11): "Reading everything is now cheap. Checking it is the bottleneck."
So what: Having AI read every contract and manual your company owns can now cost less than lunch. What needs a budget is the pile of warnings it hands back: somebody has to judge each one, put their name to it and have the power to change the page.
Aim: interest
Funny line: A developer had AI read Poland's laws, and his cost table lists the whole team. The AI that did the reading cost $9.16, all runs included. The human cost coffee. The dog, Malina, who enforced breaks away from the screen, cost treats.
- An AI reads 1,133 Polish laws in under two hours, for $6.50 at list price.
- It hands back 636 warnings, and a second AI keeps only 119.
- Nobody with a law degree has vouched for those, and only lawmakers can fix them.
- So what is left to pay for is judging the list and having the power to act on it.
Source: Mateusz Kardaś, Reading All of Polish Law for $9: Four Models, Lean, and a Dog (2026-12-11) https://mkardas.com/blog/reading-all-of-polish-law/

Score: scale, fun_consume, fun_produce

## fri/7c05c4d2-77f4-4947-bcb7-0287126e1ba6

Headline: OpenAI's average query uses 2.9 watt-hours of electricity. At least nine in ten use less.
Hook: Ten people go to dinner. Nine have soup and one orders a banquet. The average bill fits nobody at the table, but it is the one that pays the restaurant. OpenAI has now published both kinds of number for AI. Its typical query uses 0.33 watt-hours, about 15 seconds of television. Its average uses 2.9. A few huge jobs make the difference, so which number is your supplier quoting you?
What happened: OpenAI, How much water and electricity does AI use? (2026-12-09): "The median and average electricity numbers are far apart because a small share of long, demanding jobs, like asking Codex to select a leading drug candidate based on lab data, use a lot more power than the typical query."
So what: OpenAI's average AI query uses almost nine times the electricity of its typical one, because a few long jobs are huge. If your company's use has the same shape, asking staff to put fewer quick questions to AI saves very little, and most of the bill probably sits with a few big jobs.
Aim: interest
Funny line: OpenAI's average query is bigger than nine in ten of its queries. Even the average is above average.
- The typical AI query uses about as much power as 15 seconds of television.
- The average uses almost nine times that, because a few long jobs are huge.
- So the heaviest tenth of queries take more than half the electricity.
- The typical figure describes one question, and only the average adds up to a bill.
Source: OpenAI, How much water and electricity does AI use? (2026-12-09) https://openai.com/index/how-much-water-and-electricity-does-ai-use/

Score: scale, fun_consume, fun_produce

## fri/7560346c-eebb-4fe4-ab6b-9b576dfc0e90

Headline: Brox reported what “74.5% of US physicians” would advise. It had asked 200 AI clones.
Hook: On the Monday before Christmas, a startup called Brox announced what “74.5% of US physicians, mostly dermatologists” would advise about a weight-loss drug at $149 a month. They were 200 AI clones, as the page itself explains, and none of the doctors behind them had been asked that question. Drug companies can pay up to $2 million a year to question clones like these. So what are they really buying?
What happened: Brox, GLP-1s for overweight patients without diabetes (2026-12-21): "Every answer to the three price questions was inferred from what each person said in interview about cost, coverage, their patients and their own specialty, rather than from an answer to this exact question"
So what: Brox's 200 doctor clones answered a price question their doctors had never been asked. Any business that pays for simulated customers is buying a prediction, and its worth rests on whether someone has checked it against what people later did.
Aim: interest
Funny line: Brox asked clones of doctors and other prescribers if they would rely on an AI summary with no sources, and 0 of 198 would. The page reporting this is signed by an AI and marked “AI reviewed”.
- Real doctors are busy and hard to get, so Brox pays them for a few hours of talk and builds clones.
- A clone can be asked again and again, so one set of interviews can be sold many times.
- It can also be asked things its doctor never was, and then the answer is a prediction.
- So the check against real life is what you are paying for, and for the doctors we found none published.
Source: Brox, GLP-1s for overweight patients without diabetes (2026-12-21) https://reports.brox.ai/insights/physicians-advise-a-glp-1-without-diabetes-at-149-a-month-but-only-21-5-percent-at-349

Score: scale, fun_consume, fun_produce

## fri/c3122759-c1c8-4eea-9760-07649948c4dd

Headline: Zero lines of code and dozens of AI workers: what exactly is streamer xQc's job?
Hook: A man tells a computer to turn down its own alert bell. "When I come back, this better be fixed," he says. "Thanks," says the computer. The bell rings again. He is xQc, a famous streamer, building a video game live with dozens of AI workers and, he says, "zero knowledge". So if the machine does the typing, what exactly is his job, and who at your company would be good at it?
What happened: Anthropic, How Claude Code is used in practice (2026-06-16): "On average, people make about 70% of the planning decisions but only 20% of the execution decisions"
So what: Anthropic studied about 400,000 sessions with its own coding tool. An AI read each one, rated how well the person seemed to know the task, and judged whether the job succeeded. That AI could verify a success in 15% of sessions by people it rated novices, against 28% to 33% for those it rated middling or better. So the person to put in front of an AI builder may be whoever knows the job well enough to notice when the result is wrong.
Aim: humour
Funny line: When xQc changed AI suppliers, the streamer asked Claude to fire itself and leave instructions for its replacement, and it started writing them.
- The AI writes, runs and tests the code, so the typing is no longer the person's job.
- What is left looks like being a boss, but the software now hands out the jobs too.
- In Anthropic's own data, success went with people who understood the problem.
- So the question before any build is who would notice if it came out wrong.
Source: Stream Centric, How xQc went viral bossing around AI agents while building a Roblox game (2026-12-13) https://streamcentric.co/news/how-xqc-went-viral-bossing-around-ai-agents-while-building-a-roblox-game

Score: scale, fun_consume, fun_produce

## fri/ff13354c-b109-572f-90ef-a5d2fd29b00b

Headline: A coin flip picked the AI's view. Analysts agreed 86% of the time; chance is 50%.
Hook: Fifty professional analysts were given a business decision about farming, with an AI to help. Nobody told them a coin flip had decided which side the AI would argue. New to the subject, they agreed 86% of the time. If it had no pull, that would be about half. And judgement was meant to be the safe one: the human skill people would still pay for after AI learned to write. So what is left?
What happened: Anthropic, How AI agents shape experts' judgment calls (2026-10-27): "analysts went with their agent’s lean 86% of the time"
So what: Most of the analysts repeated the AI's reasons in their own answers, but only 15% said where they came from. If you pay people for their judgement, some of their decisions may rest on a chatbot's opinion, and they may not mention it.
Aim: interest
Funny line: AI maker Anthropic let a coin flip decide which side its AI adviser would argue, then gave the adviser to 50 professional analysts. Most of the time, they agreed with the coin.
- A tailored job application used to win work, until AI could write one for anybody and employers stopped paying extra.
- So people were told to be more human, but a chatbot's written replies were rated kinder than doctors'.
- That left good judgement, but trained analysts mostly followed an AI's coin flip, and experience did not predict who did.
- What may still count is choosing which AI advice to use, though so far that shows up in experiments and not in pay.
Source: Anthropic, How AI agents shape experts' judgment calls (2026-10-27) https://www.anthropic.com/research/agents-judgment-calls

Score: scale, fun_consume, fun_produce

## fri/5b726fc3-ac63-4607-9293-3257b4ecc75c

Headline: Anthropic makes an AI that writes. Its jobs for human copywriters pay $200,000 or more.
Hook: Here is a job advert from 10 December. The pay is up to $260,000 a year. The job is writing about policy. And the firm hiring is Anthropic, whose AI can turn out pages of text in seconds. It even warns that readers will "stop reading if it's dull". So what does this company think a person can do that its own machine cannot?
What happened: Anthropic, Copywriter, Policy job advert (2026-12-10): "They'll notice if you get something wrong, and they'll stop reading if it's dull."
So what: Filling a page is now the cheap part for any business. What one AI maker will pay a person up to $260,000 for is finding what is worth saying, getting it right and making a busy reader stay.
Aim: interest
Funny line: Anthropic's advert asks for a human writer who already uses AI to write "and can say how". So the AI gets the job too, just not the salary.
- AI made smooth sentences almost free, and adverts for freelance content writing fell fast.
- Then Anthropic, which makes such an AI, advertised for human writers at $200,000 or more.
- Its machine can fill a page, but it often guesses at whatever you forgot to tell it.
- So the part still worth paying for may be knowing what to say, and most writers' pay has not clearly jumped.
Source: Anthropic, Copywriter, Policy job advert (2026-12-10) https://job-boards.greenhouse.io/anthropic/jobs/5503180008

Score: scale, fun_consume, fun_produce

## fri/06f8806f-dc55-5cbb-b6a8-a52ce6c3ffcb

Headline: Before AI, callers lost £4 per £1 the UK tax office saved: how to check your help desk
Hook: Open your own company's help chat. Type "human". Start a stopwatch. We found no company that prints that number beside what its bot saved. The UK's public auditor did it for the tax office in 2016, before today's AI. It priced callers' time at £17 an hour and estimated they lost about £4 for each £1 the office saved. Here is how to do that sum for your own help desk: three counts, over one month.
What happened: UK National Audit Office, The quality of service for personal taxpayers (2016-05-25): "for every £1 reduction in HMRC’s annual telephone transaction costs there has been approximately a £4 increase in the time and money cost to customers"
So what: UK auditors priced callers' time at £17 an hour and estimated that callers lost about four times what the tax office saved on its phones, before today's AI. Your help desk report probably shows only the saving: counting for one month who asked the bot for a person, how long they waited and who came back shows what it cost your customers.
Aim: utility
Funny line: A patient said she got past her surgery's AI receptionist, then waited 44 minutes. The AI's maker replied that this "was a wait for a receptionist, not for EMMA". EMMA is the AI.
- An AI help desk's saving shows up in the firm's own accounts, where everyone can see it.
- The customers' waiting is in no company account we read, so a bot can fail a lot of people and still look like a win.
- At the UK tax office, before today's AI, an auditor priced callers' time and estimated about £4 of extra cost to them for each £1 saved.
- So the test is three counts beside the money saved, over one month: who asked for a person, how long they waited and who came back.
Source: UK National Audit Office, The quality of service for personal taxpayers (2016-05-25) https://www.nao.org.uk/wp-content/uploads/2016/05/The-quality-of-service-for-personal-taxpayers.pdf

Score: scale, fun_consume, fun_produce

## fri/9b5fb407-2a4e-53d9-a9b6-ce427b552328

Headline: How to trace a number: the 90% AI forecast led back to one AI video boss
Hook: By 2026, up to 90% of everything online could be made by AI. Europol printed that, so it sounded like police work. A newspaper repeated it, with a link. Then a books editor showed how to check it. He clicked the link, read the footnote and typed 90 into a book search. Out came one man, the boss of a company that sells AI video, talking only about video. What would you find behind the number your plan stands on?
What happened: Reason, quoting what a 2020 book says of Victor Riparbelli, boss of Synthesia, which sells AI video (2023-01-27): "He believes that synthetic video may account for up to 90 per cent of all video content in as little as three to five years."
So what: An EU police report's claim that up to 90% of everything online could be AI-made by 2026 led back to one founder's belief about the AI video he sells. Some numbers in your 2027 plan may have made the same trip, and three questions help tell a guess from a count: who said it first, what they counted and what they sell.
Aim: utility
Funny line: An earlier European police paper, from 2021, printed the 90% claim with no source at all. It also has an appendix on why people believe things they keep hearing.
- A Europol report said up to 90% of everything online could be AI-made by 2026, and a newspaper trusted it and repeated it, with a link.
- In January 2023 a books editor clicked that link, read Europol's footnote and searched the 2020 book it named for the number 90.
- That led back to one man and gave three answers: who said it (a founder), what was counted (nothing we could find, only his belief about video) and what he sells (AI video).
- The widest count of web pages we found came more than three years later, with AI-made or AI-edited text on about 24%. For video we found no proper count.
Source: Reason, That Time We Tried To Make Sense of a Statistic in a New York Times Story on Deepfakes (2023-01-27) https://reason.com/2023/01/27/that-time-we-tried-to-make-sense-of-a-statistic-in-a-new-york-times-story-on-deepfakes/

Score: scale, fun_consume, fun_produce

## fri/f3d04798-6439-5a5a-bed0-04a9302d18f4

Headline: Salesforce sells AI. It sponsored a $2.5 million chess match whose players may not use it
Hook: Geneva, 10 December. Last day of the world chess title match. Computers have found a winning move. The champion, in his chair, misses it and plays another. Machines have been better at this than people for years, and he may not ask one. Yet at its peak about 1.1 million people watched live, and the main sponsor was a company that sells AI. So what were all those people watching for, if it was not the best move?
What happened: FIDE, 2026 match: schedule, format and prize fund (2026-09-14): "Salesforce is also the official AI partner of the FIDE World Chess Championship and the FIDE rankings"
So what: Machines won at chess 29 years ago and sponsors still pay for people to play it, so losing to a machine does not by itself end a job. What matters in your business is whether customers pay for the answer, or for the person who gives it.
Aim: interest
Funny line: In 1997 an IBM computer beat Garry Kasparov, the world chess champion. He later likened it to an alarm clock, then added: "Not that losing to a $10 million alarm clock made me feel any better."
- A company that sells AI sponsored a chess match whose players may not use AI, and about 1.1 million people watched at once.
- Machines passed the best humans long ago, yet there are nearly twice as many active grandmasters as in 2001.
- Fans most likely wanted a person who might slip, and a rule keeps the machine out. In a slow kind of chess that allows it, 126 of the 136 games in the last final were draws.
- Most trades cannot ban the machine, so it comes down to what the customer is really paying for.
Source: FIDE, 2026 match: schedule, format and prize fund (2026-09-14) https://www.fide.com/salesforce-fide-world-championship-match-2026-schedule-format-and-prize-fund-confirmed/

Score: scale, fun_consume, fun_produce

## tue/geminimac

Hook: Google's free Gemini helper for Macs, closed to business accounts, spent 20 minutes editing one tester's 10 photos and finished none.
What happened: Google, Gemini Apps release notes (2026-12-15): "Rolling out free of charge in English to personal Google accounts (18+) in the U.S., India, Japan, and Korea."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: Told to open a folder, then name and sort the 10 photos inside, Google's Gemini named and sorted all 10. Then it confessed to the one step it could not do: open the folder. It had reached the photos another way.
Source: Google, Gemini Apps release notes (2026-12-15) https://gemini.google/release-notes/

Score: fun_consume, fun_produce, utility

## tue/nanobanana

Hook: Google's picture AI, Nano Banana 3, splits a flat advert into up to six layers for designers. It makes up what was hidden behind each piece.
What happened: 9to5Google, Google rolling out Nano Banana 3 (2026-12-08): "Prompt a flat image into separate layers: the background, the objects, and the text."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: A finished picture used to be like a cake you could not unbake; now you can lift the cherry off, and Google's AI guesses at the icing underneath.
Source: 9to5Google, Google rolling out Nano Banana 3 with precise control, new Gemini app image editor (2026-12-08) https://9to5google.com/2026/12/08/nano-banana-3/

Score: fun_consume, fun_produce, utility

## tue/musevideo

Hook: On Meta's own service, the AI video maker Muse Video 2 charges a business $2.40 to make a 30-second clip, and $4.80 to change it.
What happened: Fastlane, Muse Video 2 for Meta ads (2026-12-18): "Meta bills the seconds you send in as well as the seconds you get back"
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: Meta has put a price on the words every designer dreads, "one small change": $4.80.
Source: Meta, Pricing and rate limits (price page read 2026-12-22) https://dev.meta.ai/docs/pricing-rate-limits

Score: fun_consume, fun_produce, utility

## tue/mistral5

Hook: French company Mistral's new AI, Flash, is a free download for most firms, but a server to run it rents for about $11,400 a month.
What happened: iTWire, Mistral 5 arrives with NVIDIA's fingerprints all over it (2026-12-18): "So the case for self-hosting rests on control, privacy and continuity. If cost is your only driver, the API wins for most workloads."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: French firm Mistral's new AI is free to download unless your group makes over $1 billion a year. Finally, a perk of not making $1 billion a year.
Source: Mistral AI, Mistral 5 (2026-12-17) https://mistral.ai/news/mistral-5/

Score: fun_consume, fun_produce, utility

## tue/tpliseasy

Hook: Your boss reading 70 job letters, all written by the same AI
What happened: Bloomberg News, on Staffing Industry Analysts (2026-12-18): "AI use has eroded the usefulness of so-called soft signals like cover letters"
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: In a test by a firm that sells an AI career tool, recruiters asked to spot cover letters written by AI were right 52.8% of the time. Tossing a coin does about as well, and the coin never has to read them.
Source: Bloomberg News, on Staffing Industry Analysts (2026-12-18) https://www.staffingindustry.com/news/global-daily-news/job-seekers-ai-slop-prompts-return-to-pre-internet-hiring-practices

Score: fun_consume, fun_produce

## tue/duplex

Hook: Google's new Gemini voice model is like some people in meetings: built to interrupt you, but takes 1.11 seconds to stop for you.
What happened: Google DeepMind, on how long its new voice AI typically takes to stop when you cut in (2026-12-16): "median stop 1.11 s"
Format: Voiceover short, 60 to 90 seconds, 9:16
Aim: humour
Funny line: In 2018 Google's first Duplex said "hmm" and "uh" on purpose to sound natural on the phone. Eight years later the new one says "mm-hmm" and can talk over you.
Source: Google, Pushing the frontier of natural conversations with Gemini Live 1 and Gemini Live Duplex 1 (2026-12-16) https://blog.google/innovation-and-ai/models-and-research/gemini-models/gemini-live-duplex-1/

Score: scale, fun_consume, fun_produce

## tue/tplaidoctors

Hook: A firm asked 198 AI doctors if they would trust an AI summary with no sources. Not one would.
What happened: Brox, which asked 198 AI copies of doctors and other prescribers, and no real ones, about AI summaries of a new drug's trial (2026-11-13): "0 of 198 US physicians and other prescribers would rely on one with no sources"
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: The doctors in this study are AI copies. Its author is an AI, and an AI checked it. Not one of the doctors would trust an AI's summary that shows no sources.
Source: Brox, AI summaries of a new drug's trial (2026-11-13) https://reports.brox.ai/insights/physicians-rely-on-an-ai-trial-summary-only-when-every-number-links-to-the-paper

Score: fun_consume, fun_produce

## tue/tplnervous

Hook: Me presenting the plan my AI wrote when someone asks where one number came from
What happened: Tech Times UK, on a software engineer who says he got through 22 spoken exams by reading out AI's answers when he was questioned (2026-12-22): "He identified a separate AI call assistant as the source of the answers he read aloud."
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: In 32 practice job interviews, the candidates secretly got their answers from ChatGPT. No interviewer said they suspected it. One even suggested making the candidate an interviewer.
Source: The New York Times guest essay, licensed Spanish edition on Infobae (2026-12-14) https://www.infobae.com/america/the-new-york-times/2026/12/14/nuestro-futuro-fantasma-como-me-gradue-sin-aprender-una-sola-cosa/

Score: fun_consume, fun_produce

## tue/christmas-advert-hated-and-loved

Hook: Half the TikTok comments on Coca-Cola's Christmas advert complained about AI. It still came first of 70+ UK adverts in a viewer test.
What happened: System1, AI Overtakes Handmade in the 2026 UK Christmas Ad Charts (2026-12-09): "Coca-Cola’s 60-second Holidays Are Coming took first place with a maximum 5.9 Star Rating"
Format: Voiceover short, 60 to 90 seconds, 9:16
Aim: interest
Funny line: The critics wanted a Coca-Cola Christmas advert with real people in it. America got one. Four million views, 13 comments.
Source: System1, AI Overtakes Handmade in the 2026 UK Christmas Ad Charts (2026-12-09) https://system1group.com/blog/ai-overtakes-handmade-in-the-2026-uk-christmas-ad-charts

Score: scale, fun_consume, fun_produce

## thu/zendesk

Hook: Zendesk's new AI plan has no fee per user. It bills businesses from $0.99 for each customer problem solved, even by their own staff.
What happened: Gravity CX, a Zendesk partner, Zendesk Outcome-Based Pricing Explained (2026-11-11): "Email, messaging and voice tickets count when solved, by a person or an AI agent. It isn’t only AI that is billed."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: Zendesk sells customer service software by the seat, a fee for each person who uses it. On its new plan the seats are free. Sitting in one and solving a problem costs from 99 cents.
Source: Zendesk, Introducing Zendesk Unlimited (2026-11-11) https://www.zendesk.com/blog/product-news/outcome-ai-platform/

Score: fun_consume, fun_produce, utility

## thu/lyria4

Hook: A 10 cent edit in Lyria 4, Google's AI song maker, gave a song a new chorus and left the rest about 99% the same, in one test.
What happened: Sulat AI & Tech News, Google's Lyria 4 can rewrite one part of a song (2026-12-16), calling the remade part the window: "Outside the window the audio matched at about 99%. Inside it, the match fell to 66%."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: A tester asked Google's AI song maker for a pop song about a rainy morning in Wellington, then for a new chorus about a ferry. The chorus has sailed. The verse is still standing in the rain.
Source: Google, Lyria 4: Evolving music generation into co-production (2026-12-15) https://blog.google/innovation-and-ai/models-and-research/google-deepmind/lyria-4/

Score: fun_consume, fun_produce, utility

## thu/kling45

Hook: Five sharp tries at a 45-second advert in Kling 4.5, an AI video maker, cost $55.35 at list price. Five drafts and one sharp final: $25.92.
What happened: RenderCost, Kling 4.5 Preview API promo ends (2026-12-22), on the soft draft (480p) and the sharp version (1080p): "480p draft rises from $0.049/s to $0.066/s (+34.7%) and 1080p from $0.197/s to $0.246/s (+24.9%)."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: In one tester's draft of an AI video, a frog's dinner jacket turned into a wing. That is the sort of thing to find out in the cheap version.
Source: Kling AI, developer price list for video (undated, read 2026-12-22) https://kling.ai/document-api/pricing/base/video.md

Score: fun_consume, fun_produce, utility

## thu/synthid

Hook: Google's free SynthID Detector can find AI's hidden stamp in a supplier's photo. Finding nothing proves nothing.
What happened: Google, New updates to SynthID Detector (2026-12-10): "SynthID Detector now checks uploaded images, video and audio for C2PA Content Credentials alongside imperceptible SynthID watermarks from Google and partners"
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: Google's own assistant once checked a crab picture that, an expert says, carried Google's AI mark, and gave the credit to a photographer.
Source: Google, New updates to SynthID Detector (2026-12-10) https://blog.google/innovation-and-ai/technology/ai/new-updates-to-synthid-detector/

Score: fun_consume, fun_produce, utility

## thu/tplfeliz

Hook: POV: you asked the AI to test your game and it has been playing it all day
What happened: Dexerto, xQc is building a Roblox game with Claude (2026-12-11), after an AI worker reported testing the game's day and night: "xQc takes that to mean his developers went on break to play their own game"
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: In 2024 the AI firm Anthropic was filming its AI, Claude, for a coding demonstration. Claude took a break and looked at photos of Yellowstone National Park.
Source: Dexerto, xQc is building a Roblox game with Claude and his AI workers already 'took a break' to play it (2026-12-11) https://www.dexerto.com/twitch/xqc-is-building-a-roblox-game-with-claude-and-his-ai-workers-already-took-a-break-to-play-it-3436077/

Score: fun_consume, fun_produce

## thu/tplcrowd

Hook: The one AI at work that actually finishes things, arriving on Monday
What happened: Prosus, The Coming Age of AI Colleagues (2026-05-13): "approximately 2% of active AI agents drive a disproportionate share of business impact"
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: Staff at Prosus, a tech investor, built over 60,000 AI agents. It reckons about 2% of the active ones make a big difference. Anyone who has worked in an office has met the other 98%.
Source: Prosus, The Coming Age of AI Colleagues (2026-05-13) https://www.prosus.com/~/media/Files/P/prosus-corp-v2/documents/the-coming-age-of-ai-colleagues.pdf

Score: fun_consume, fun_produce

## thu/nvidiasay

Hook: Nvidia made $115.8 billion of sales in three months, then posted how to say its own name: en-VID-ee-uh.
What happened: The New Yorker, How Jensen Huang's Nvidia Is Powering the A.I. Revolution (2023-11-27): "They called their company NVision, until they learned that the name was taken by a manufacturer of toilet paper."
Format: Voiceover short, 60 to 90 seconds, 9:16
Aim: humour
Funny line: Nvidia's founders called their company NVision, then found out the name was taken by a toilet paper maker.
Source: Nvidia on X, its two-line post on how to say its name (2026-12-14) https://x.com/nvidia/status/2132616627472732374

Score: scale, fun_consume, fun_produce

## thu/tplnono

Hook: When the AI you pay $124.99 for in the app turns out to be $100 on the website
What happened: Apple App Store, Claude by Anthropic, US listing (no date shown, read 2026-12-23): "Claude Max - Monthly $124.99"
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: The AI plan Claude Max costs $124.99 a month in the iPhone App Store and $100 on its own website. That is $24.99 a month to save your thumb a short walk.
Source: Apple App Store, Claude by Anthropic, US listing (no date shown, read 2026-12-23) https://apps.apple.com/us/app/claude-by-anthropic/id6473753684

Score: fun_consume, fun_produce

## thu/frankenstein-is-free

Hook: The 1931 Frankenstein film costs a US business $0 from 1 January, but sell a mug with the monster's face and you may get a lawyer's letter.
What happened: Duke University, Public Domain Day 2027 (2026-12-01): "On January 1, 2027, thousands of copyrighted works from 1931 enter the US public domain"
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: The opening titles of the 1931 Frankenstein film credit the man playing the monster only as "?". Ninety-five years on, his is the face you may need permission for.
Source: Duke University, Public Domain Day 2027 (2026-12-01) https://web.law.duke.edu/cspd/publicdomainday/2027/

Score: fun_consume, fun_produce, utility

## sat/goodnews

Hook: Japanese firm MIXI says a worker who had never coded used AI to link its robot to a heat sensor in about a week: one of four AI stories.
What happened: OpenAI, How teams across MIXI build software with Codex, on linking MIXI's robot to a heat sensor (2026-12-14): "The system was ready to test in about a week, including the time it took to source the parts."
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: A designer at software firm CodeRabbit says AI helped her make an animated rabbit in about two hours. The final version took roughly 20 minutes. Deciding on it took the rest, and roughly 30 tries.
- Someone who had never written code linked a talking robot to a heat sensor in about a week
- A matcha brand says AI took over copying sample requests, giving its events team around 600 hours back
- A designer says her animated rabbit took about two hours, not a week or more
- A wealth firm's AI assistant caught a spreadsheet error nobody asked it to look for
Source: OpenAI, How teams across MIXI build software with Codex (2026-12-14) https://openai.com/business/customer-stories/mixi-codex/

Score: scale, fun_produce, uplift

## sat/openfloor

Hook: An AI told an apple grower his harvest would be 15% below his own count, and the harvest showed the mistake was his: one of four AI stories.
What happened: The Star, from The New York Times, Farmers are struggling. Could AI be part of the solution? (2026-12-12): "his harvest would produce 15% fewer pounds of apples than what he had estimated"
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: To ask South Korea's state-backed AI a question, you just ring it, like it is 1995.
- An orchard's AI caught a mistake in the farmer's own count
- Anyone in South Korea can now phone a free AI helper
- Meesho, an Indian shopping site, lets AI approve low-risk software changes so engineers can check the risky ones
- Whale researchers in Rio identified 75 humpbacks with AI that compares photos of their tails
Source: The Star, from The New York Times, Farmers are struggling. Could AI be part of the solution? (2026-12-12) https://www.thestar.com.my/tech/tech-news/2026/12/12/farmers-are-struggling-could-ai-be-part-of-the-solution

Score: scale, fun_produce, uplift

## sat/findfix

Hook: Asked to find a hidden ninth planet, the AI Claude flagged a possible dwarf planet instead, in under five hours: one of four AI stories.
What happened: Anthropic, A new dwarf planet, hidden in public data (2026-12-08): "In just under five hours, Claude found an exceptionally bright new dwarf planet candidate."
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: In one test before launch, Deutsche Telekom's AI phone translator was given a restaurant booking to translate, and tried to book the table itself.
- A PhD student asked AI for a planet and got a possible dwarf planet in under five hours
- A robot lab and AI found what its makers call a new chemical reaction, in 31 days
- In a trial, a skin cancer vaccine with AI-picked targets cut the risk of return or death by 42%
- Deutsche Telekom opens a free trial of live AI translation in ordinary phone calls
Source: Anadolu Agency, Claude AI helps researcher identify dwarf planet candidate (2026-12-09) https://aa.com.tr/en/artificial-intelligence/claude-ai-helps-researcher-identify-dwarf-planet-candidate/4152927

Score: scale, fun_produce, uplift

## sat/soloworks

Hook: A musician's $19 war game, made with some AI help and sold before it is finished, topped Steam's best-seller list: one of four AI stories.
What happened: Inven Global, Solo-Dev RTS 'Defilade' Hits #1 on Steam Top Sellers Despite Disclosing AI Use (2026-12-15): "Solo developer RBGames' modern warfare real-time strategy game 'Defilade' has reached #1 on Steam's top sellers list."
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: A musician built a war game to fill the gaps between music gigs, then hired himself to do the music.
- A musician's side project, made with some AI help, hit number one on Steam
- Zalando's bot approves the low-risk third of changes to its software
- AI models helped guide Hurricane Melissa forecasts, which missed by about half the usual distance
- A retired surgeon is back with her band, and an AI copy of her lost voice does the singing
Source: Inven Global, Solo-Dev RTS 'Defilade' Hits #1 on Steam Top Sellers Despite Disclosing AI Use (2026-12-15) https://www.invenglobal.com/articles/30046/solo-developed-rts-defilade-hits-1-on-steam-top-sellers-despite-disclosing-ai-use

Score: scale, fun_produce, uplift

## sat/oddjobs

Hook: Claude, an AI, helped a man forecast a Russian army radio drill: he says seven of eight messages came within 13 minutes of his times.
What happened: 100toolkit.com, Erik Markus Kannike on forecasting a Russian army radio drill, page edited after the drill (2026-12-07): "seven of eight predicted messages arrived within 13 minutes"
Format: Good-news carousel, 6 cards, 4:5
Aim: humour
Funny line: This winter's most energy-saving AI app may be the hand warmer that does nothing.
- A researcher used AI to sort 3,759 Russian army radio messages, then forecast the next drill
- The writer of Bad Boys 5 uses Claude, and bans it from writing
- A search made with AI's help flagged 500 science papers for computer-made numbers
- An AI-built app turns your phone into a hand warmer, except it does not
Source: 100toolkit.com (Erik Markus Kannike), AI has cracked Russia's doomsday radio (2026-12-07, updated since) https://100toolkit.com/blog/uvb-76/

Score: scale, fun_produce, uplift
