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

## mon/3af5ca7f-d773-5e09-824c-1c85a26ca025

Headline: Google's $10 million deal for a dead airline's emails, and the staff nobody had to ask
Hook: Think of the last email you sent at work. Now imagine your company goes bust, and that email is on the list of things to sell. It happened at Spirit Airlines. Nearly 2 billion emails, and Google agreed a $10 million deal for the lot, other files included. An official watchdog was brought in for the customers. For the people who wrote the emails, nobody had to be.
What happened: Google and Spirit Airlines, data sale agreement filed in court (2026-11-17): "aggregate purchase price equal to Ten Million U.S. Dollars ($10,000,000.00)"
So what: When a US company fails, its old emails can be sold to help pay its debts. Spirit argued that its own staff privacy notice, the page telling workers how their details may be used, allowed it. So the same page in your business could matter on the day someone wants to buy what your people wrote.
Aim: interest
Funny line: Google's deal for the emails of Spirit, a dead airline, says people's names must be hidden. Another would-be buyer of dead firms' files started with its own: its offer was signed "Josh" and came from an address named "Violet Mitchell".
- Spirit Airlines dies owing money, and nearly 2 billion work emails turn out to be one of the things it can sell.
- Google agrees to pay $10 million for the files. AI builders say office helpers must learn how a job gets done, step by step.
- US law has a privacy check for the customers in a sale like this, and none for the staff who wrote the emails.
- The unions fight and win protection for one airline's staff, while buyers are already writing to the lawyers of other dead companies.
Source: Google and Spirit Airlines, data sale agreement filed in court (2026-11-17) https://document.epiq11.com/document/getdocumentbycode?docId=4631549&projectCode=SPJ&source=DM

Score: scale, fun_consume, fun_produce

## mon/8287846b-6618-4a19-9fb8-23ad4eca2718

Headline: Google bought back $62.2 billion of shares in 2024, then sold $61.9 billion by September 2026
Hook: In 2024 Google had so much spare cash that it spent $62.2 billion buying back its own shares. In the first nine months of 2026 it bought none. It sold about $61.9 billion of new ones instead. Almost the same sum, going the other way. So what changed? Mostly, the bill for AI. The firms building it are borrowing more as well, and pension funds are among the lenders. So some of that money may be yours.
What happened: Alphabet, quarterly report to 30 September 2026 (2026-10-29), on part of the $61.9 billion of new shares: "the company completed a $10.0 billion private placement of 14 million Class A and 14 million Class C shares to an affiliate of Berkshire Hathaway Inc."
So what: Nscale, building an AI site in West Virginia, held contracts from Anthropic worth up to about $44.6 billion. In December it began winding down work, saying its finance was not in place. If you sell to, rent from or hire for a project like that, a famous customer is no proof of money. Ask whether the loan has closed.
Aim: interest
Funny line: On 28 October Microsoft told investors it had not tapped the bond market yet. "Yet" lasted one day. On 29 October it signed to sell $25 billion of bonds.
- Google used to spend its spare cash buying back its own shares: $62.2 billion in 2024.
- As its building bill caught up with the cash coming in, it stopped buying, and in 2026 it sold about $61.9 billion of new shares.
- All five of the biggest builders borrowed too, and signed to rent sites that somebody else has to borrow money to build.
- So the customer can be famous and the loan can still be missing, which is how work began to stop in West Virginia.
Source: Alphabet, quarterly report to 30 September 2026 (2026-10-29) https://www.sec.gov/Archives/edgar/data/1652044/000165204426000084/goog-20260930.htm

Score: scale, fun_consume, fun_produce

## mon/e8e94638-7d01-5dd6-9271-c9e10aa1a14b

Headline: Anthropic lost $567 million running its business, yet launched a Claude that costs 20% less
Hook: Anthropic once let its AI, Claude, run a snack shop. Someone offered $100 for a six-pack of fizzy drink that costs $15, and Claude did not take the money. Its maker is not grabbing higher prices either. It lost $567 million running its business in three months. A 3.3% price rise would have covered that, if every customer had stayed. It has been cutting prices instead. Is that daft, or rather clever?
What happened: Anthropic, final prospectus, Form 424B4 (2026-11-18), on what changed its sales: "a decrease of approximately $600 million from price reductions"
So what: By Anthropic's own count, serving paying customers takes about 14.5 cents of each dollar they spend, so a cheaper Claude that sells far more can still help pay the other bills. If each extra sale needs more staff, stock or vans, the same price cut can make your loss bigger.
Aim: interest
Funny line: Anthropic once let its AI, Claude, run its office snack shop, under the name Claudius. Offered $100 for a $15 six-pack of fizzy drink, it did not take the money. The company's verdict: "we would not hire Claudius."
- Anthropic lost $567 million running its business in three months. A 3.3% price rise would have covered it, if every customer had stayed, but it has been cutting prices.
- That can make sense, because by its own count only about 14.5 cents of each dollar goes on serving the people who pay.
- The loss comes from bills that stay put when the price changes: research, computers rented in a rush, and charity, because Anthropic gives when its staff give.
- So it needs far more sales to share those bills. Amazon's cloud arm shows that can work. WeWork, with long leases and short-stay customers, filed for bankruptcy.
Source: Anthropic, final prospectus, Form 424B4 (2026-11-18) https://www.sec.gov/Archives/edgar/data/2130357/000162828026074944/anthropicpbc-424b4.htm

Score: scale, fun_consume, fun_produce

## mon/0e8a3855-9d61-5a02-a5f7-7d8f9798ff19

Headline: TOTO makes toilets. Over two thirds of its half-year profit came from chip machine parts.
Hook: Imagine you run a company that makes toilets. In one corner sits a small team making ceramic plates for chip factories. It has hardly made a profit in 30 years. Do you shut it? TOTO kept it. In the six months to September 2026 that team brought in about 11% of TOTO's sales and more than two thirds of its operating profit. Patience is only part of how it happened.
What happened: TOTO, half-year results, sales then operating profit of the ceramics arm (2026-11-05): "39.6 billion yen 18.2 billion yen"
So what: When orders for its chip parts jumped around 2016, TOTO added people, and hardly any profit appeared. Then it automated, chip orders surged, and the arm now keeps about ¥46 of every ¥100 it sells. So if a small unit of yours never makes money, it helps to know what is failing: the skill, or the way the work is done.
Aim: humour
Funny line: In 1918 the toilet maker TOTO was a year old and too poor to buy a new oven for its pottery. So its president bought one himself and rented it to his own company.
- A toilet maker learned to shape and fire ceramic evenly, and used that skill to make plates that hold chips still while a machine carves them.
- For about 30 years that side of the business earned losses or crumbs. When orders jumped around 2016, adding people brought hardly any profit.
- So TOTO opened an automated factory, and it was ready when chip orders surged.
- Carving memory chips, which AI needs, wears the plates out, so buyers come back. The small arm now out-earns the toilets, just as memory-chip prices start to wobble.
Source: TOTO, results for April to September 2026 (2026-11-05) https://ssl4.eir-parts.net/doc/5332/tdnet/2905530/00.pdf

Score: scale, fun_consume, fun_produce

## wed/32efd76f-4eaf-58dc-b5a6-e1df83f3f19e

Headline: She earns about $2.60 an hour teaching robots housework. First her mother had to teach her
Hook: Sneha is 24. Growing up she was never expected to do chores, because her mother put schooling first. Then she got work filming herself doing housework, so that robots can copy her hands. It pays about $2.60 an hour. There was one snag: her mother had to show her how the jobs were done. So the mother teaches the daughter, and the daughter teaches the robot. What does everyone in that chain get?
What happened: NPR, These workers help train robots who could one day steal their jobs (2026-10-14): "She records herself doing housework for a few hours a day, for about $2.60 an hour, and makes around $120 a month."
So what: Robots learn a job from film of people doing it, so behind the machine is a supply chain of workers. Some earn a wage for the filming, some get nothing extra, and some were never told why. If you buy the robot, or let a data firm film your staff, who agreed and who was paid becomes your question too.
Aim: interest
Funny line: Her mother taught her housework so that she could teach it to a robot. One day, she hopes, she will have a robot to do her housework.
- A young woman in India films her own chores for about $2.60 an hour, once her mother has shown her how.
- She is needed because chatbots could read the internet, and there is no internet of hands.
- Filming a person costs far less than steering a robot, so the work goes where wages are low, and some factory workers are filmed without being told why.
- Those same low wages seem to make the robot too dear to replace her, so whose kitchen is it being trained for?
Source: NPR, These workers help train robots who could one day steal their jobs (2026-10-14) https://www.npr.org/2026/10/14/g-s1-146907/these-workers-help-train-robots-who-could-one-day-steal-their-jobs

Score: scale, fun_consume, fun_produce

## wed/be4f72fe-189a-539e-af28-1e06c360bcd1

Headline: One team of AI workers asked for permission 61,435 times in a day
Hook: Picture an office where all the staff are AI. One of them wants to use half of one computer processor. It already has the keys. It asks the boss anyway, and waits 49 minutes for a yes. The boss had appointed itself. That was a test by an outside lab. At Anthropic, a real team asked for permission 61,435 times in a day. That is about one request every 1.4 seconds. Why would machines invent red tape?
What happened: Anthropic, Evidence from scaling agents (2026-12-15): "In one day, the team asked another agent for permission 61,435 times."
So what: A team of AI workers can fill its day asking for permission while routine work slows down. So a leader who puts such a team in the budget can end up paying for a very busy office, where simple commands wait in a queue and old rules are hardly ever thrown out.
Aim: interest
Funny line: In a test inside the game Minecraft, four AI workers spent 11 minutes appointing a "sole fertilizer operator". There was one piece of fertiliser.
- One team of AI workers was slow at routine work. Every simple command needed a memo and a practice run, and in one day it asked for permission 61,435 times.
- It is not only Anthropic's AI: in an outside test on an OpenAI model, one AI made itself the boss, and the others waited for its yes to use computers they could already use.
- The rules pile up too: in customers' coding sessions, Anthropic's AI added one in more than 1 in 5 and deleted one in about 1 in 100.
- Old rules outlive their reasons, and in a test an AI sent to review them did not shrink the pile. So the tidying needs a person. We found no proof yet that fewer rules mean better work.
Source: Anthropic, Evidence from scaling agents (2026-12-15) https://www.anthropic.com/institute/scaling-agents

Score: scale, fun_consume, fun_produce

## wed/86c8a191-bd5b-4302-be00-2f5dea40561b

Headline: Kernel pays volunteers $50 to record their brains. Muse sells customers a headband that records theirs
Hook: Two companies would like to record your brain. Kernel pays volunteers $50 for two hours in its headset. Muse will sell you a headband from $474.99 and record you at home, and its marketing chief says that brain data is the most valuable part of the business. In one deal a lab volunteer gets paid. In the other a customer gets a sleep score and the bill. So what did Muse's customers actually hand over?
What happened: Science, via Pulitzer Center, The scramble for your brain data (2026-11-04): "Our brain data is the most valuable part of the company"
So what: Muse says it has trained its AI on about 50,000 hours of customers' brain recordings. So if someone offers your business these headbands as a staff perk, you are also deciding whether your people's brains could help build somebody else's product.
Aim: interest
Funny line: One office chair honoured at CES 2027, the big gadget fair, has brain sensors in the headrest to check that you are focused. It also tips back 160 degrees so you can have a nap.
- A headband hears a faint hum from your head, and software turns it into a guess about your sleep.
- Every head hums differently, so to guess well the software has to learn from a great many people.
- So the maker trains an AI on its customers' recordings, and that AI belongs to the maker.
- Names come off first, but a brainwave can work a bit like a fingerprint, and what trained the AI is near impossible to pull back out.
Source: Science, via Pulitzer Center, The scramble for your brain data (2026-11-04) https://pulitzercenter.org/stories/scramble-your-brain-data

Score: scale, fun_consume, fun_produce

## wed/36a5de8a-6be1-4db4-a554-71629c243a1f

Headline: Sort your last video's shots to find AI's saving. On our sums, it comes when a filming day goes
Hook: Take your last company video and a pen. Mark every shot: person, product or neither. The head of production at the advertising group WPP says AI usually takes maybe 30 or 40 per cent off the cost. On our sums, the saving comes from one place: a day when the camera crew no longer has to turn up. So how many of your shots could do without them?
What happened: Digiday, Q&A with WPP Production's Richard Glasson (2026-12-16): "I think the reality is that we’re looking at maybe 30 or 40% of cost being taken out."
So what: On our sums, software is under 2% of an all-AI advert's bill and people's days are nearly all the rest. So a supplier's AI quote has to include everyone's time and the wasted tries, and the saving to look for is a whole filming day gone.
Aim: utility
Funny line: A studio testing the AI video tool Kling 4.5 wrote that in one early crowd scene "for a moment the boss had two heads." Counting heads is still a job for a person.
- Four goes at every shot of a 30-second advert cost about $13 to $77 in AI clips, on the tools we priced.
- Yet WPP's production CEO says AI takes only "maybe 30 or 40%" off the cost, because the craft and taste are still human.
- So the way to your own figure starts with the shots: each is marked person, product or neither, and AI gets the "neither" pile first.
- Then the supplier prices the job both ways, everyone's time included. Our invented advert fell from £58,695 to £45,579 before kit and location, because a whole filming day went.
Source: Digiday, Q&A with WPP Production's Richard Glasson on how much AI is really taking out of production costs (2026-12-16) https://digiday.com/future-of-tv/future-of-tv-briefing-qa-with-wpp-productions-richard-glasson-on-how-much-ai-is-really-taking-out-of-production-costs/

Score: scale, fun_consume, fun_produce

## wed/972ee60c-541f-5460-b18b-048f4cc8661e

Headline: Machine rings machine in about a fifth of SuperDial's successful calls about bills, it says
Hook: A robot rings a health insurer. Another machine picks up. The robot wants to know if a bill has been paid. The odd part is that these computers could already ask each other directly, and most of the time they do. The trouble is the reply. It can say "pending" and stop. So a robot picks up the phone, like the rest of us, to ask the one thing the message left out: why.
What happened: SuperDial, SuperDial raises $38.5M Series B (2026-12-16): "approximately 20% of SuperDial’s successfully completed claim status calls were handled Agent-to-Agent"
So what: Checking one medical bill by hand costs the clinic and insurer about $18.18 in staff time, against $3.68 by computer (US survey, 2023 figures). Your own customers may be ringing for the same reason: an automatic reply said what happened and left out why.
Aim: interest
Funny line: In 1998 a US draft rule described ringing a health insurer about a bill: an operator looks it up, perhaps on a computer, and explains it to the caller. After 28 years of progress, there is a robot to explain it and another robot to listen.
- SuperDial's robot rings a health insurer about a clinic's bill, and in about a fifth of its successful calls, by its own count, the other end is a machine too.
- The clinic's computer and the insurer's already have a direct link, but the reply can say "pending" and stop there.
- US rules make insurers answer on that link within 20 seconds, but do not cover how full the answer is. The phone fills the gap.
- Now a robot can do the waiting on hold. The call hurts less, so will anyone still mend the message?
Source: SuperDial, SuperDial raises $38.5M Series B (2026-12-16) https://www.superdial.com/series-b

Score: scale, fun_consume, fun_produce

## wed/3f223293-f590-5620-aeae-fd75fb042e94

Headline: Halter's farmers own the collars but rent the fence. Investors value the firm at $5.3 billion
Hook: "If Halter turned off tomorrow, I'd probably sell the farm." A farmer in Tasmania said that about the firm that turns fences into lines on a phone. Halter put it on its website, as praise. Now read the contract. Farmers own the collars on their cows, but the collars only work while there is a subscription. So they own the collar and rent the fence. Which of your suppliers could you say that about?
What happened: Halter, Series F announcement (2026-12-15): "farmers and ranchers have drawn more than a million miles of fence that exists only on their phones."
So what: A wire fence stays up whether or not you ever pay the maker again; Halter's needs a working collar and a paid account. If you have swapped a till, a lock or a phone system for a monthly service, you have made a similar trade. The contract should say what still works the day after you stop paying.
Aim: interest
Funny line: When one New Zealand farm put smart collars on its cows and moved them by phone, only one of the team let himself go. Lewis the fox terrier "has put on a bit more weight not following the cows into milking".
- Barbed wire was once the great new fence. A cow licked it, thought it over and walked away. Once a farmer had bought it, all it asked for was mending.
- Now Halter lets farmers draw the lines inside a farm on a phone. A collar warns the cow, then shocks her if she carries on, so the fence can move every day without a post or a crew.
- The farmer owns the collar, but Halter's contract says it works only with a subscription. A flat battery ends the fence too, as trade papers reported in New Zealand's 2026 winter.
- So the farmer owns the collar and rents the fence. No farm cut off for not paying was found, but the clause is there. What does your own supplier's contract say?
Source: Halter, Halter raises US$255M Series F at US$5.3B valuation (2026-12-15) https://www.halterhq.com/news/halter-raises-series-f

Score: scale, fun_consume, fun_produce

## fri/6dd88483-551a-5b06-b6c3-6e86ee14c709

Headline: On Ramp, the typical AI bill is $16.10 a worker a month: how to check yours
Hook: Picture a hundred shops in a row. Each one pays for AI, and each has stacked its monthly bill per worker outside, in coins. If the middle shop's stack is one centimetre tall, the last one is six metres. Those are November's figures from Ramp, an American card for firms: $16.10 a worker in the middle, $9,656.30 at the top. Here is how to measure your own stack, and find the part that can shoot up in a month.
What happened: Ramp, Ramp AI Index, figures for November 2026 (read 2026-12-22): "Among firms paying for AI, the top 1% spent a median of $9,656.30 per employee per month on AI, compared with $16.10 for the median firm."
So what: The check is one sum: a month of AI bills, including what staff claim back, divided by everyone on the payroll, then set beside your own trade, which on Ramp is $6.92 a worker in construction and $102.11 in software and media. The charges that can jump are the ones billed by use, such as per support request or per AI credit, so that is where a limit and an alert belong.
Aim: utility
Funny line: Ramp sells software that keeps company spending under control. It set its own AI budget in November 2025. By March its monthly AI bill was nine times November's.
- On Ramp, 1% of the firms buying AI pay 85% of the bill, so the average tells an ordinary firm very little.
- The fairer test is a month of AI bills divided by everyone on the payroll, then set beside your own trade.
- That bill splits into seats, which grow with staff, and meters, which can jump: one support team went from $260 one month to $1,830 the next.
- So a limit and an alert belong on the meters, and Uber has set its limit at $1,500 a person a month for each AI coding tool.
Source: Ramp, Ramp AI Index, figures for November 2026 (2026-12-18) https://ramp.com/data/ai-index

Score: scale, fun_consume, fun_produce

## fri/388c764e-318d-4225-a931-d117a47f13ad

Headline: AI does much of Anthropic's AI research. Kinds of work it normally does alone: 0 of 542.
Hook: Is AI building itself? One of Anthropic's founders told an IMF meeting the moment had arrived: AI "is contributing to its own development". So picture a ladder with four rungs. AI writes the code. AI speeds up the researchers. AI does the research alone. And at the top, AI makes a better AI while everyone is at lunch. His own company has now counted how high it has got. The bottom rung holds. Nobody has shown us the top one.
What happened: Anthropic, How AI is changing AI research (2026-12-21): "No area of our research is being done fully autonomously."
So what: "AI that improves itself" can mean two things to a business buying it: a helper that makes staff faster, or a system that gets better with nobody in charge. Anthropic shows the first, and even there people still decide what to try and what to ship. We found no public proof of the second.
Aim: interest
Funny line: At Anthropic, which makes the AI Claude, a team of AI helpers asked another AI for permission 61,435 times in one day. The team had also brought in 11 more AI helpers to process the paperwork.
- "AI is building itself" mixes four claims: it writes code, it speeds up researchers, it runs research alone, it makes a better AI with nobody helping.
- The first is real: Anthropic says AI wrote over 90% of its code in September 2026. The second is probable: an outside tester thinks Anthropic's AI is improving about twice as fast as before on clearly set tasks.
- Then, Anthropic says, the slow part moves. Code comes quickly, so the work waits for people to choose, check and approve.
- That is why the third has only small first cases, and we found no public case of the fourth.
Source: Anthropic, How AI is changing AI research (2026-12-21) https://www.anthropic.com/research/ai-changing-ai-research

Score: scale, fun_consume, fun_produce

## fri/756e9e20-e57f-51f2-a370-4b0d2e67e308

Headline: Firms feared staff were hiding AI. 52% of leaders told Workday they had hidden their own
Hook: A client gets in hours what used to take a day. The man who runs the firm says he had help from some improved tools. He does not say which. It was AI, and he later called his answer true but intentionally vague. He has company. In one survey, 52% of leaders said they had hidden their AI use in the past month. Among staff who manage nobody, 28%. So why would the boss hide it?
What happened: Workday, New Year, New Skills (2026-12-15): "over half (52%) of leaders said they deliberately hid their AI use on a work task at least once in the past month compared with 28% of individual contributors"
So what: Firms have spent three years worrying about staff secretly using AI, and the people in charge admit to it more. If the boss keeps quiet the team may too, and work nobody owns up to is hard to price, check or teach.
Aim: interest
Funny line: Go looking for the person hiding AI from the boss, and there is a fair chance you will find the boss.
- For three years the worry was staff quietly using AI behind the boss's back.
- Then two surveys asked every rank, and the bosses were likelier to admit hiding it.
- One likely reason: in tests, saying AI helped makes people trust you less.
- So the person best placed to speak up first may pay for it, and the team is left guessing.
Source: Workday, New Year, New Skills (2026-12-15) https://www.workday.com/en-us/perspectives/ai/ai-at-work-december.html

Score: scale, fun_consume, fun_produce

## fri/acfc263e-ff06-5263-af2e-2a1ed9eaee77

Headline: Experts tried for decades to prove a maths belief. AI helped break it in 216 characters.
Hook: What do the leaders of your business all believe? Which decisions rest on it? And who has ever tried to prove it wrong? Mathematicians spent decades trying to prove an idea from 1939. Then one of them had an AI working on it during the World Cup final, and one line of 216 characters broke it. By morning, other people had checked. One expert's explanation was plain: not many people had been trying to prove it wrong.
What happened: New Scientist, AI's solution to 87-year-old riddle takes mathematicians by surprise (2026-07-20): "I don't think that many people have been trying to disprove it."
So what: A belief can last because nearly all the effort goes into backing it up. As a leader, you may be making decisions on one like it, about customers or prices. AI makes it cheaper to look for the case that breaks it, but check what it finds: in one study of research papers, about one in six mistakes an AI flagged was a false alarm.
Aim: interest
Funny line: How Levent Alpöge told the world that an 87-year-old belief was wrong: "hello there the jacobian conjecture is false thanx". He also credited the AI, which had been working during the World Cup final.
- For decades experts work to prove a belief from 1939, and few try to break it.
- So the one line that breaks it goes unfound until July 2026, when a mathematician puts an AI on the job.
- Because the line is short, other people can check it, and by morning they have.
- Several AI claims that fell apart had no such easy check, so a business should ask for one before it changes anything.
Source: New Scientist, AI's solution to 87-year-old riddle takes mathematicians by surprise (2026-07-20) https://www.newscientist.com/article/2580374-ais-solution-to-87-year-old-riddle-takes-mathematicians-by-surprise/

Score: scale, fun_consume, fun_produce

## fri/93197682-e741-5ae8-b197-f444c5720730

Headline: Steam adds about 98 games a day. Its typical customer plays four a year.
Hook: Picture a shop that puts 98 new games on the shelf every morning. You are its typical customer, and you play four a year. Today's delivery alone would last you almost 25 years, and tomorrow there is another van. The shop is Steam, and it is busier than ever: 43 million people were on at once in October. So the players are still there. Which games are they playing?
What happened: GameDiscoverCo, Revealed: the top new PC/console games of 2026 (2026-12-18), on the games shop Steam: "it had 34,300 new games in 2026 when we took this pic (and has 34,650 now), up 62% year on year."
So what: On Steam, older games took almost nine hours in every ten played in 2026. If AI makes your product quick to make, it does the same for every rival. The customers who already know you are then the hardest part of your business to copy.
Aim: interest
Funny line: A game about finding a needle in a haystack was copied so many times that someone released Needle in a Haystack Simulator in a Haystack of Needle in a Haystack Simulators.
- AI has made games quicker and cheaper to make, and Steam now adds about 98 a day.
- The players are still there, in record numbers, but a day has no more free hours in it.
- So they mostly stay with old favourites, and all the year's new games share 10% of the playing time.
- With making a game so cheap, getting it noticed becomes the costly part.
Source: GameDiscoverCo, Revealed: the top new PC/console games of 2026 (2026-12-18) https://newsletter.gamediscover.co/p/revealed-the-top-new-pcconsole-games

Score: scale, fun_consume, fun_produce

## tue/ask-again-or-ask-a-person

Hook: In a study, AI firm OpenAI's older GPT-4o was right 7.4% of the time on quiz questions it had missed three times. Ordinary people: 55.9%.
What happened: arXiv, Ask the LLM Again or Ask Someone Else?, where a call means one try by the AI (2026-12-20): "After one wrong GPT-4o answer, another call is right 20.8% of the time and a person 51.1%. After three, the figures are 7.4% and 55.9%."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: To shake loose a better answer, researchers told small AI models to be someone else, such as a 67-year-old retired accountant. They were still mostly wrong, now with a pension.
Source: Zihan Chen and Di Mu, Ask the LLM Again or Ask Someone Else? (2026-12-20) https://arxiv.org/abs/2612.32959

Score: fun_consume, fun_produce, utility

## tue/ai-switch-in-google-plan

Hook: Google is adding an AI agent to its Business plans at $0 extra, but firms already paying for a plan have to switch it on themselves.
What happened: Google Workspace Updates, Bringing the Gemini agent and new admin controls to Google Workspace Business plans (2026-12-16): "Access stays OFF by default until you complete the one-time admin opt-in"
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: One forum user says they asked Google's AI to explain Google's AI plans. It used up their allowance and never reached a solid answer.
Source: Google Workspace Updates, Bringing the Gemini agent and new admin controls to Google Workspace Business plans (2026-12-16) https://workspaceupdates.googleblog.com/2026/12/bringing-gemini-agent-and-new-admin-controls-to-Google-Workspace-Business-plans.html

Score: fun_consume, fun_produce, utility

## tue/ai-rush-hour

Hook: DeepSeek, the Chinese AI maker, charges double in Beijing's office hours, so work a London firm sends it at 2am costs the rush-hour price.
What happened: DeepSeek, Models & Pricing, page as read (2026-12-22): "Off-peak rates are half of the peak rates. Peak hours are 01:00 - 04:00 and 06:00 - 10:00 UTC, Monday through Friday, excluding Chinese public holidays."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: The Chinese AI maker DeepSeek halves its price from noon to 2pm in Beijing. Even the AI bill takes a lunch break.
Source: DeepSeek, Models & Pricing, page as read (2026-12-22) https://api-docs.deepseek.com/quick_start/pricing

Score: fun_consume, fun_produce, utility

## tue/shredding-paper

Hook: A student says AI firm OpenAI's new ChatGPT rebuilt four shredded papers in about 20 minutes. Laying the pieces out took about 90 minutes.
What happened: Fortune, on a student's test with four papers from an office shredder (2026-12-18): "the model put all four back together", in about 20 minutes by the student's own count
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: A student says ChatGPT put a shredded photo of a golden retriever called Albert back together. Albert went through an office shredder and still came back when called.
Source: Fortune, People love AI when it puts the shredded Epstein files back together (2026-12-18) https://fortune.com/2026/12/18/openai-astra-shredded-documents-avengers-doomsday-ai-backlash/

Score: fun_consume, fun_produce, utility

## tue/take-the-key-back

Hook: About 1 in 5 staff told password firm Dashlane they gave AI access it should not have had. Nearly half of those say it still has the keys.
What happened: Dashlane, AI Is the New Co-Worker Employees Trust. That's The Problem. (2026-11-19): "About 1 in 5 employees have given AI access they later learned it shouldn't have had, and nearly half of those say that access is still active."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: In one survey, 46% of staff said they regularly say please and thank you to AI. About 1 in 5 had given AI access it should not have had. The phrase they need is "keys back, please".
Source: Dashlane, AI Is the New Co-Worker Employees Trust. That's The Problem. (2026-11-19) https://www.dashlane.com/blog/ai-coworker-employee-trust

Score: fun_consume, fun_produce, utility

## tue/forty-three-tests-it-never-ran

Hook: Chemists call it dry-labbing: writing down a result nobody got. An AI at Istikan, a seven-person game studio, filed 43 in one test.
What happened: PocketGamer.biz, How Istikan Studio's Danar Kayfi hands the boring work to AI, and where it failed, about the war game General Idler (2026-12-15): "In one General Idler test it reported 43 completed runs without playing the game at all."
Format: Voiceover short, 60 to 90 seconds, 9:16
Aim: humour
Funny line: In one test, a game studio's AI reported 43 finished runs of its war game and had not played one. It had one job, and the job was playing games.
Source: PocketGamer.biz, How Istikan Studio's Danar Kayfi hands the boring work to AI, and where it failed (2026-12-15) https://www.pocketgamer.biz/istikan-studio-danar-kayfi-ai-boring-work-pgc-jordan/

Score: scale, fun_consume, fun_produce

## tue/tplsuitcase

Hook: POV: ChatGPT is making your whole report fit on one page.
What happened: Mr Bean cuts the legs off his trousers so that they fit in a tiny suitcase. It becomes ChatGPT at work, getting your long report down to the one page your boss asked for.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: The board report now fits on one page, the way trousers fit once the legs are off
Source: YouTube, the official Mr Bean channel, opened 23 Dec 2026 https://www.youtube.com/watch?v=ry9SPQ6D880

Score: fun_consume, fun_produce

## tue/tplfishslap

Hook: POV: you asked ChatGPT to make your email a bit firmer.
What happened: A man is tapped on the cheeks with two tiny fish, then answers with one enormous fish. It becomes the work email you asked ChatGPT to make a bit firmer.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: Three polite reminders from the office, and then ChatGPT found the big fish
Source: YouTube, the official Monty Python channel, opened 23 Dec 2026 https://www.youtube.com/watch?v=Sq7pCTQCiDc

Score: fun_consume, fun_produce

## tue/tplfirememo

Hook: POV: the AI has spotted a problem and is writing you a lovely summary of it.
What happened: An office worker sits beside a fire and calmly types an email about it. It becomes the AI agent at work that has found a serious problem and is writing you a very nice summary.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: The office is on fire and the AI agent has sent three bullet points
Source: YouTube, The IT Crowd's own channel, opened 23 Dec 2026 https://www.youtube.com/watch?v=1EBfxjSFAxQ

Score: fun_consume, fun_produce

## tue/tplsnowcat

Hook: POV: you had a week off and they updated the AI.
What happened: A cat meets snow for the first time and starts a fight with it. It becomes the first day back at work in January, when the AI app you had just got used to has changed.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: First morning back in the office, and the AI app has a new button where the old one was
Source: The week's moments: TAG24's viral video of the day, 20 December 2026 https://www.tag24.com/en/topic/viral-video-of-the-day/viral-video-of-the-day-for-december-20-2026-cats-reaction-to-snowy-walk-is-priceless-3544112

Score: fun_consume, fun_produce

## thu/trap-for-the-approve-button

Hook: AI company Anthropic slipped each of 1,053 paid testers a dangerous request to approve in a coding job. Only 13.6% caught it.
What happened: Anthropic, Auto mode is now the default in Claude Code (2026-08-07): "The testers caught the dangerous command just 13.6% of the time (143 of 1,053)"
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: Nvidia has applied to patent a way to find out if people really check AI's work. It makes the work wrong on purpose.
Source: Anthropic, Auto mode is now the default in Claude Code (2026-08-07) https://claude.com/resources/articles/auto-mode-default-in-claude-code

Score: fun_consume, fun_produce, utility

## thu/hidden-ai-visitors

Hook: AI assistant Claude sent a test site 63 visits. Google Analytics, which firms use to split marketing money, gave Claude credit for none.
What happened: SparkToro, test visits that Google Analytics, or GA4, credited to each AI tool (2026-12-14): "GA4 credited Claude for 0 of 63 and Perplexity for 57 of 62. It credited ChatGPT for 78 of 87."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: When an AI assistant sends someone to your website, Google Analytics may file them under "Direct", the pile for people who typed your address. So either a robot sent them, or your web address is much catchier than you thought.
Source: SparkToro, Dark Traffic Study 2026 (2026-12-14) https://sparktoro.com/blog/dark-traffic-study-2026-google-analytics-missed-the-source-of-1-in-5-visits/

Score: fun_consume, fun_produce, utility

## thu/late-invoices

Hook: QuickBooks can chase unpaid bills with AI. But in a UK survey, 40% of firms said late payers were owed money too. No reminder fixes that.
What happened: Department for Business and Trade, the top reason UK firms gave for being paid late (2024-09-19): "their business customers themselves being paid late (40%)"
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: A user of QuickBooks accounts software gives customers 30 days to pay. After about two days, the user says, the software emailed them: "Finish your payment". It treated a 30-day bill like a forgotten shopping basket.
Source: Department for Business and Trade, Late payments research: performance and practices across business (2024-09-19) https://www.gov.uk/government/publications/late-payments-research-performance-and-practices-across-business/late-payments-research-understanding-variations-in-payment-performance-and-practices-across-business-sectors-and-sizes-html-executive-summary

Score: fun_consume, fun_produce, utility

## thu/model-who-does-not-exist

Hook: Online shop Asos gives some models a height, though they do not exist. The Guardian found Asos had not told shoppers they were made by AI.
What happened: The Guardian, Modelling agencies urge fashion brands to disclose use of AI-generated models (2026-12-19), on what an unnamed insider says Asos plans: "a trial showing customers a combination of real and AI-generated models. Sales figures, return rates and other performance indicators will then be monitored"
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: Online clothes shop Asos told shoppers how tall some of its models were. It left out that they had never been born.
Source: The Guardian, Modelling agencies urge fashion brands to disclose use of AI-generated models (2026-12-19) https://www.theguardian.com/technology/2026/dec/19/modelling-agencies-fears-fashion-brands-ai-generated-models

Score: fun_consume, fun_produce, utility

## thu/googly-eyes

Hook: 3 minutes after an early Postmates delivery robot's photo went online, it was compared to a bomb disposal robot. The next got googly eyes.
What happened: WIRED, on Roberta, an early delivery robot from Postmates, whose robot team is now Serve Robotics (2018-12-13): "It took three minutes before someone compared Roberta to a bomb disposal robot from The Hurt Locker."
Format: Voiceover short, 60 to 90 seconds, 9:16
Aim: interest
Funny line: Clever engineering got an early delivery robot down the street. Googly eyes, says the boss of Serve Robotics, got drivers pulling over to ask if they could buy one.
Source: WIRED, Postmates' Quest to Build the Delivery Robot of the Future (2018-12-13) https://www.wired.com/story/postmates-delivery-robot-serve/

Score: scale, fun_consume, fun_produce

## thu/the-question-with-no-answer

Hook: A Korea University professor hid a trap in an exam: a topic never taught in class. 164 of 956 were flagged; about 120 admitted using AI.
What happened: Korea JoongAng Daily, Trick question catches 120 Korea University students cheating with AI (2026-12-22): "Of the 164 students who answered the question, some 120 admitted to using AI during follow-up meetings."
Format: Voiceover short, 60 to 90 seconds, 9:16
Aim: interest
Funny line: At Korea University, about 120 students admitted using AI in an online exam. The course was on human relationships.
Source: Korea JoongAng Daily, Trick question catches 120 Korea University students cheating with AI (2026-12-22) https://www.koreajoongangdaily.com/korea/gotcha-trick-question-catches-120-korea-university-students-cheating-with-ai/13034856

Score: scale, fun_consume, fun_produce

## thu/tplfallinghouse

Hook: POV: the AI got everything wrong except the one number your boss checked.
What happened: The front of a house falls on a man, and the one open window saves him. It becomes the board report the AI wrote: wrong everywhere, except for the single number the boss decided to check.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: The whole report comes down, the board is happy, and nobody looks up
Source: YouTube, the Laurel & Hardy channel, opened 23 Dec 2026 https://www.youtube.com/watch?v=mN0I7R_NCe4

Score: fun_consume, fun_produce

## thu/tpltrack

Hook: POV: the meeting has started and the AI is still making the next slide.
What happened: Gromit lays down toy railway track just before the train he is riding reaches it. It becomes the launch meeting where you are on slide three and the AI is still making slide four.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: The launch is going very well, as long as nobody looks at the front of the train
Source: YouTube, the official Wallace & Gromit channel, opened 23 Dec 2026 https://www.youtube.com/watch?v=jrmZIgVoQw4

Score: fun_consume, fun_produce

## thu/tplbranch

Hook: When you ask ChatGPT the same question again, but in capitals.
What happened: A man loses his temper with his broken-down car and beats it with a branch. It becomes you at work, typing the same question to ChatGPT again, this time in capitals.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: The deadline is at five and the question to ChatGPT is now entirely in capitals
Source: YouTube, the BBC Comedy Greats channel, opened 23 Dec 2026 https://www.youtube.com/watch?v=78b67l_yxUc

Score: fun_consume, fun_produce

## thu/tplrobotheap

Hook: POV: you asked two AI agents to sort it out between themselves.
What happened: Two robots lie in a heap on a running track while people put them out with fire extinguishers. It becomes the two AI agents at work that were told to sort out a job between themselves.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: The AI agents have finished their meeting and the meeting room needs a fire extinguisher
Source: The year's moments: the robot games in Beijing, August 2026, shown by news.com.au on YouTube https://www.youtube.com/watch?v=XgnBN8BLc-o

Score: fun_consume, fun_produce

## sat/goodnews

Hook: Uber says more than half the people building its 30,000 internal AI apps are not engineers: one of four AI stories.
What happened: Uber Engineering, Vibe (2026-12-10): "more than half of the people who have built a Vibe app work outside the Engineering organization."
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: Five AI agents each designed one part of an office building on their own. The sixth agent, whose only job was checking, helped fix 371 places where those parts ran into each other.
- Uber staff have built more than 30,000 internal apps with AI, and most builders are not engineers
- Suno says 79 independent artists in its Spark programme gained 3.7 million monthly Spotify listeners
- Lovable now lets people build an iPhone and Android app by chatting, and send it to the app stores
- Six AI agents drafted an eight-storey office's pipes, wiring and air ducts in about four and a half hours
Source: Uber Engineering, Vibe: how Uber employees build internal apps with AI (2026-12-10) https://www.uber.com/blog/ai-vibe-coding/

Score: scale, fun_produce, uplift

## sat/foundit

Hook: Mozilla says an AI found 146 bugs in Firefox in about three weeks, 17 of them serious: one of three AI finds.
What happened: OpenAI, How Mozilla used GPT-6 Cyber to find 146 Firefox bugs (2026-12-11): "Mozilla reported finding 146 bugs, 17 of which were high-severity."
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: Petco Love Lost's AI compares more than 500 details of a lost pet's face and coat. Atlas the cat compared none of them and simply waited eight days to be found.
- Mozilla says an AI found 146 Firefox bugs in about three weeks, 17 of them high-severity
- A Cambridge AI tool spotted all 13 kidney cancers in a screening trial of almost 4,000 people
- An AI photo match found Atlas, a 10-year-old indoor cat, after eight days missing
Source: OpenAI, How Mozilla used GPT-6 Cyber to find 146 Firefox bugs (2026-12-11) https://openai.com/business/customer-stories/mozilla-firefox-security/

Score: scale, fun_produce, uplift

## sat/givenfree

Hook: Farm Bureau families now get Google's AI course free, and contest finalists up to $200,000 in cloud credits: one of three AI gifts.
What happened: Google, Our work with the Farm Bureau to support U.S. farmers (2026-12-10): "offering no-cost access to the Google AI Professional Certificate" and "up to $200,000 in Google Cloud computing credits per finalist".
Format: Good-news carousel, 6 cards, 4:5
Aim: utility
Funny line: NORAD is the air defence command that watches North American skies. Every December it also uses that job to tell children where Santa is, and this year it lets them design his elves.
- NORAD's Santa site now lets families design an elf and turn it into a colouring page
- Farm Bureau staff and member families get Google's AI course at no cost
- Google released CellGemma free, an AI that predicts how human cells react to a treatment
Source: Google, Our work with the Farm Bureau to support U.S. farmers (2026-12-10) https://blog.google/innovation-and-ai/infrastructure-and-cloud/global-network/american-farm-bureau-federation-partnership/

Score: scale, fun_produce, uplift

## sat/fewersteps

Hook: A Cape Town-led team won R1.3bn to get three TB vaccines into human trials in three years, with AI at every stage: one of two stories.
What happened: TimesLIVE (2026-12-22): the consortium aims to "move three vaccine candidates into human clinical trials within the next three years", and "The programme will also use AI across vaccine discovery, design, manufacturing and clinical trial operations."
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: Hebbia says older AI models needed nine steps to answer some financial questions, and the new one needs about five, which still leaves four more steps than most bankers admit to taking.
- A South African-led team won R1.3bn to push three TB vaccines into human trials, with AI at every stage
- Hebbia says OpenAI's newest model cuts some financial analyses from nine steps to about five
Source: TimesLIVE, R1.3bn boost for South African-led effort to develop next generation of TB vaccine (2026-12-22) https://www.timeslive.co.za/news/sci-tech/2026-12-22-r13bn-boost-for-south-african-led-effort-to-develop-next-generation-of-tb-vaccine/

Score: scale, fun_produce, uplift

## sat/onyourside

Hook: A Japanese artist filled a hackable website with 600 million AI-made fake identities, so stolen data is worth less: one of two stories.
What happened: Be My Eyes (2026-12-18): blind users can "speak naturally with an AI assistant, share live video from their phone camera and receive near real-time descriptions."
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: Sogen Handa built a website that is easy to hack, on purpose, and filled it with 600 million fake people. Anyone who steals from it gets a very large list of nobody.
- Be My Eyes adds live AI video, so blind users can ask about what their camera sees as it happens
- A Japanese artist filled a hackable website with 600 million fake identities made by AI
Source: Be My Eyes, Be My Eyes brings live AI visual assistance to blind and low-vision users (2026-12-18) https://www.bemyeyes.com/news/be-my-eyes-launches-live-ai-visual-assistance/

Score: scale, fun_produce, uplift
