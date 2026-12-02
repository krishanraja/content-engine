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

scale (Scale and importance): 10: Changes money, rights or work for a whole sector or for millions of fans and creators, with a sourced figure.; 7: A major named player's move with a measurable second-order effect on others in the sector.; 4: One notable company or creator, with a local consequence.; 1: Trivia, a personnel move or a version bump.
fun_consume (Fun to read or watch): 10: A stranger would send it to a friend before finishing it.; 7: Holds a busy reader to the end, with one moment worth repeating.; 4: Useful but flat; read once and forgotten.; 1: A chore to get through.
fun_produce (Fun to make): 10: A format in the catalogue fits it, with an on-screen proof object and a show moment the growth evidence says holds people.; 7: A catalogue format fits and there is one thing to show, not just say.; 4: It can be made, but only as a talking head over stills.; 1: A talking-head summary of an abstraction; nothing to show.
uplift (Uplift): 10: Clearly makes named people smarter, better, happier or more successful, at scale (config/good-news.json bar.helps).; 7: Clearly helps a named group, at a modest scale.; 4: Helps, but the people helped are vague.; 1: Not good news for anyone in particular.
utility (Useful today): 10: A reader in the sectors can do the thing today, with steps checked on the vendor's own documents.; 7: Usable this week with one sign-up or setting.; 4: Interesting but needs tools the reader does not have.; 1: Nothing to do with it.

## mon/8c612e68-001a-43c0-9a16-59ef038a1aac

Headline: Keep 100% of your game's money. Until 31 December.
Hook: The Sandbox's new Studio lets creators publish multiplayer games made with AI coding tools and keep all the revenue in December; from January the platform keeps 30% of in-game purchases and half of cosmetic sales.
What happened: The Sandbox, 1 Dec 2026: "After that, creators keep 70% of in-game purchases and 50% of cosmetic item sales on the sandbox.game player marketplace, with no hosting or distribution fees." PocketGamer.biz: "Until December 31st, 2026, creators will keep 100% of game revenue minus payment processing fees."
So what: Game makers who build with AI coding tools can publish a multiplayer game behind one link and keep every penny it earns in December, and then they know exactly what the platform takes from 1 January.
Aim: interest
Funny line: The platform's launch offer is free money for exactly as long as everyone is on holiday.
- AI made a game prototype quick to build, and most of them never ship.
- A games platform runs the hard part: servers, players, payments.
- Keep 100% of the money in December.
- From 1 January: 70% of in-game purchases, 50% of cosmetic sales.
- What this shows about where the money in AI-made games is taken.
Source: The Sandbox, The Sandbox Studio launches (PR Newswire, 1 Dec 2026) https://www.prnewswire.com/news-releases/the-sandbox-studio-launches-enabling-creators-to-turn-concept-prototypes-into-published-monetizable-multiplayer-games-302953674.html

Score: scale, fun_consume, fun_produce

## mon/66ccefa3-6734-4930-8918-397820ff5c53

Headline: Siri now pays newsrooms. Nobody will say how much.
Hook: Apple signed paid deals with more than 20 news publishers so Siri AI can answer with their reporting, and the only report on the money says they share one revenue pool.
What happened: Apple, 30 Nov 2026: "Apple today announced commercial partnerships with a broad range of news publishers to help deliver news content within Siri AI responses." TechCrunch: "publishers are paid from a revenue pool, its sources said."
So what: Journalists and news publishers can now be paid when an AI assistant answers with their reporting, but nobody outside the deals knows how the money is split, so every newsroom can ask what one answer is worth.
Aim: interest
Funny line: The assistant that answers every question will not answer the one about how much it pays.
- An AI assistant now pays newsrooms for its answers.
- More than 20 publishers, from the BBC to CNN.
- Paid from one pool, by a report nobody can read in full.
- Who gets the bigger share when the assistant quotes you.
- What this shows about the price of a news story to an AI.
Source: Apple Newsroom, partnerships expand access to news content in Siri AI responses (30 Nov 2026) https://www.apple.com/newsroom/2026/11/apple-partnerships-expand-access-to-news-content-in-siri-ai-responses/

Score: scale, fun_consume, fun_produce

## mon/56f2be2b-1baa-46af-a4e7-3808c2bf110e

Headline: 10,000 views of an AI cartoon now pays about 75 cents.
Hook: Payouts for Chinese AI-made comic dramas fell almost 90% to CNY5 to CNY10 per 10,000 views, because the apps pay for minutes watched and the cheap series flooded in.
What happened: Yicai Global, 16 Nov 2026: "Revenue per 10,000 views has plunged almost 90 percent to between CNY5 (USD0.75) and CNY10 from between CNY30 (USD4.50) and CNY100 in the second half of 2025, industry insiders told Yicai."
So what: Anyone making cheap AI series for phone apps can see the pay fall almost 90% once the platforms flooded, because the apps were paying for watch time all along, not for views.
Aim: humour
Funny line: AI made the cartoon cost less than a phone, and the cartoon now earns about what the phone case does.
- AI made a whole cartoon series cost less than a phone.
- So the apps flooded with them.
- Pay per 10,000 views fell almost 90%.
- Because the apps never paid for views: they pay for watch time.
- What this shows about what a cheap AI show is worth to the person who made it.
Source: Yicai Global, making money from AI comic dramas gets harder (16 Nov 2026) https://www.yicaiglobal.com/news/making-money-from-ai-comic-dramas-gets-harder-as-platform-payouts-shrink

Score: scale, fun_consume, fun_produce

## wed/637a942d-9f44-47f9-8c77-89a42fcf760e

Headline: This AI film was remade three times. By itself.
Hook: The makers of Maharaja in Denims, an Indian feature made with generative AI, rebuilt the whole film's stills three times as the models improved, and the budget passed $500,000.
What happened: Variety, 25 Nov 2026: "The team rebuilt the stills for the entire film three times before locking a look." and "He puts the cost at more than $500,000, excluding marketing, which has yet to begin."
So what: Film makers choosing AI to save money can see where an AI feature's budget actually went: not on making shots, but on remaking them every time a better model came out.
Aim: interest
Funny line: The cheapest way to make a film turned out to be making it three times.
- An AI film was meant to cost a tenth of a normal one.
- It passed $500,000.
- How: every better model made the old shots look worse.
- So close to an hour was remade three times.
- What this shows about when an AI film is ever finished.
Source: Variety, generative AI feature Maharaja in Denims sets April 2027 release (25 Nov 2026) https://variety.com/2026/film/news/generative-ai-feature-maharaja-in-denims-april-2027-release-1236957865/

Score: scale, fun_consume, fun_produce

## wed/e0728d88-d0a3-411d-a5af-f8ee13de7e45

Headline: This AI animates by writing code, so the words stop wobbling.
Hook: Krea Motion, launched on 26 November, has a language model write each animation as code instead of generating frames, so logos, text and numbers do not drift, and coding agents can request one directly.
What happened: AlphaSignal, 26 Nov 2026: "Code-driven scenes define text, shapes, values, transitions, and timing as explicit objects." and video models' "probabilistic rendering can distort logos, letterforms, interface elements, and numeric labels over time."
So what: Motion designers and video editors can see why an AI tool that writes each scene as code keeps titles, logos and numbers steady, where AI video bends them.
Aim: utility
Funny line: AI finally learned to spell in a video, by giving up on drawing it.
- AI video bends letters and numbers as a clip plays.
- A new design tool writes each scene as code instead.
- So a title or a chart stays exactly where it is.
- And a coding agent can order an animation without a brief.
- What this shows about which motion design work is left for people.
Source: AlphaSignal, Krea Motion lets AI agents build browser animations from code (26 Nov 2026) https://alphasignal.ai/news/krea-motion-lets-ai-agents-build-browser-animations-from-code

Score: scale, fun_consume, fun_produce

## wed/6714c7ee-915b-42e3-82cb-5cf72519f7ec

Headline: A human painted this poster to look like AI slop.
Hook: Neon's poster for Artificial, the OpenAI film, was attacked online as AI slop on release day; it was hand-painted by Mike Thompson, AI mistakes and all, with a tag saying "Artwork made by Humans".
What happened: World of Reel, 19 Nov 2026: "Of course, when the poster dropped earlier today, a lot of people online went right after it for being AI slop. I mean, that's the whole point." Dark Horizons: "very much made by a human, specifically artist Mike Thompson along with marketing agency Gravillis Inc."
So what: Designers and film marketers can see a studio earn attention by being wrongly accused of using AI: a hand-painted poster made to look like AI slop got everyone talking about the film.
Aim: humour
Funny line: It took a skilled painter to make something bad enough to pass for AI.
- A film poster everyone called AI slop.
- It was painted by hand.
- The mistakes were painted in on purpose.
- The backlash was the marketing.
- What this shows about what a 'made by humans' label proves.
Source: World of Reel, Artificial gets a fake AI poster made by humans (19 Nov 2026) https://www.worldofreel.com/blog/2026/11/19/luca-guadagninos-artificial-gets-a-fake-ai-poster-made-by-humans

Score: scale, fun_consume, fun_produce

## wed/b6260355-e345-4b5c-901f-d4db53ad2b1b

Headline: This town's daily paper is written by software. The editor is 'the team'.
Hook: Daily News's AI drafts a daily paper for Champaign-Urbana from council agendas, minutes and budgets, signed off by the Daily News team, not a local editor; any editor can take over a town from $299 a month.
What happened: Daily News, read 2 Dec 2026: "Your AI newsroom reads what your town posted — agendas, minutes, budgets, reports — and drafts the day's stories, each one linked to its source." Its Champaign-Urbana page: "Edited by Daily News Team."
So what: Journalists and local publishers can see how a daily paper is now produced from council papers by software, sold to editors as a franchise from $299 a month, with nobody in town signing it off.
Aim: interest
Funny line: The town finally got its paper back, and the editor is called 'the team'.
- A town has a daily paper nobody in town edits.
- Software reads the council's papers and writes the stories.
- Editors rent a town from $299 a month.
- Readers pay $5 a month.
- What this shows about who answers for what a local paper prints.
Source: Daily News, the AI newsroom for your town (read 2 Dec 2026) https://daily-news.ai/

Score: scale, fun_consume, fun_produce

## fri/3e7709a3-5a88-4419-93de-27c2d5861bee

Headline: 300 sports podcasts a day. Running cost: 5 cents.
Hook: Beatline Sports runs AI-hosted podcasts for every team in eight leagues, more than 300 episodes a day, with no ads; its founder says the whole thing costs about 5 cents a day.
What happened: Defector, 18 Nov 2026, quoting its founder: "The whole thing costs me like 5 cents daily though, altogether." Awful Announcing: "Episode descriptions are jammed with keywords, and each feed publishes a new episode almost daily."
So what: Sports fans and the podcasters who cover their teams can see how an AI network fills podcast search with a show for every team, for about 5 cents a day, without ads or many listeners.
Aim: humour
Funny line: Every team finally has its own podcast, and none of the hosts has seen a game.
- A podcast for every team in eight leagues, every day.
- No ads, few listeners, 5 cents a day.
- No host that pays for ads would take it.
- It is built to come up first when you search your team.
- What this shows about who, or what, is talking about your team.
Source: Awful Announcing, Beatline Sports' AI-generated podcast network (17 Nov 2026) https://awfulannouncing.com/podcasts/beatline-sports-podcast-network-ai-generated.html

Score: scale, fun_consume, fun_produce

## fri/9df89d58-facc-4a0c-b22e-ea92131144fd

Headline: 66,231 screenings. 49,551 tickets.
Hook: China's first fully AI-generated feature, Sanxingdui: Future Past, sold fewer than one ticket per screening in its first week and had taken RMB1.88m after five weeks; nearly 100 people spent two years on it.
What happened: Filmbunch, 28 Nov 2026: "In the first seven days the film was given 66,231 screenings and sold 49,551 tickets, fewer than one ticket per screening." and "AI cut some shooting and rendering costs but not labour and time."
So what: Film makers and cinemas betting on AI features can see the gap between the promise and the result: China's first fully AI-generated feature took RMB1.88m in five weeks after costing more than RMB10m.
Aim: interest
Funny line: The film needed no actors, and the cinemas found it needed no audience either.
- The claim: AI makes a cinema film without actors or a shoot.
- The film got more than 66,000 screenings in its first week.
- It sold fewer than one ticket per screening.
- AI took out the cameras, not the 100 people or the two years.
- What this shows about what AI made cheaper, and what it did not.
Source: Filmbunch, Sanxingdui: Future Past at RMB1.88m (28 Nov 2026) https://www.filmbunch.com/2026/11/sanxingdui-future-past-ai-film-china-box-office-rmb-1-88m/

Score: scale, fun_consume, fun_produce

## fri/4f5bead2-0776-4012-9599-987d1ac2669b

Headline: AI makes 75% of new phone dramas. People watch the other 25%.
Hook: AI-made titles went from 15% to 75% of new microdrama listings outside China, at a tenth of the cost of a live shoot, and live action still holds the top titles on most platforms.
What happened: Vertical Charts, 27 Nov 2026: "An AI-made title costs about a tenth of a series filmed in Los Angeles." and "Viewing has moved far less: live action still dominates the leading titles on most of the platforms we track."
So what: Anyone making short phone dramas can see the gap: AI now makes three in four new titles outside China at a tenth of the cost, but viewers still watch the ones with real actors.
Aim: interest
Funny line: The apps found a way to make shows ten times cheaper, and an audience that still wants the expensive ones.
- The claim: AI is the future of phone dramas.
- Three in four new titles outside China are now AI-made.
- At a tenth of the cost of a Los Angeles shoot.
- But live action still leads what people watch.
- What this shows about what a cheap show buys.
Source: Vertical Charts, the MPA micro-drama economy report (27 Nov 2026) https://verticalcharts.com/mpa-micro-drama-economy-report-20-billion-profits-reelshort-dramabox-vertical-52/

Score: scale, fun_consume, fun_produce

## fri/bf3f60f0-dd37-4558-8352-ead945899989

Headline: Half of new games use AI. The biggest one says it doesn't.
Hook: Grand Theft Auto VI took $3.79 billion in day-one retail sales and is sold as handcrafted with no generative AI, in the same month over half of more than 5,000 new Steam games disclosed using it.
What happened: Take-Two, 20 Nov 2026: "Grand Theft Auto VI day one retail sales* reached $3.79 billion, setting a new record for entertainment across any medium". Strauss Zelnick (GamesIndustry.biz, 3 Feb 2026): "Generative AI has zero part in what Rockstar Games is building. Their worlds are handcrafted."
So what: Game makers deciding how much AI to use can see the gap: more than half of November's new Steam games disclosed generative AI, while the biggest launch in entertainment history was sold as handcrafted.
Aim: interest
Funny line: Half the new games were made with AI, and the one that made $3.79 billion in a day is bragging about doing it the slow way.
- The claim: AI makes games cheaper and faster.
- Over half of November's new Steam games used it.
- The year's record launch, $3.79 billion in a day, says it did not.
- Its maker sells 'handcrafted' as the difference.
- What this shows about what a player pays for.
Source: Take-Two Interactive, Grand Theft Auto VI shatters entertainment box office records (20 Nov 2026) https://www.take2games.com/ir/news/grand-theft-auto-vi-shatters-entertainment-box-office-records

Score: scale, fun_consume, fun_produce

## tue/loudlymcp

Hook: Your chatbot can now mix and master a song.
What happened: Loudly: "You can generate music, analyze songs, split stems, mix with FX and master audio by asking in plain language."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: The chatbot that has never heard a song can now master one.
Source: Loudly, Music MCP for ChatGPT and Claude (Nov 2026) https://www.loudly.com/mcp

Score: fun_consume, fun_produce, utility

## tue/audiotoolplugins

Hook: Describe an instrument in a sentence and play it today.
What happened: Audiotool, 23 Nov 2026: "With Spaces in Google Flow Music, you can describe an instrument or effect in plain language and let AI help you build it."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: The new plugin brief is one sentence. The knobs come later.
Source: Audiotool blog, plugins anyone can make, everyone can play (23 Nov 2026) https://www.audiotool.com/blog/nxs-plugins

Score: fun_consume, fun_produce, utility

## tue/stringmirror

Hook: A free air guitar you play through your webcam.
What happened: String Mirror: "Sweep a fingertip across a string. Where you cross it decides the note."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: Decades of air guitar, and it finally makes a sound.
Source: String Mirror, by Hashem Al-Ghaili https://hashem-al-ghaili.github.io/music-maker/

Score: fun_consume, fun_produce, utility

## tue/paperbags

Hook: An Irish shop played AI pop songs about its own paper bags.
What happened: The AI Musicpreneur, 30 Nov 2026: "In a r/CasualIreland post on November 29, one shopper described a loud pop song about paper bags".
Format: Voiceover short, 9:16, about 60 seconds, motion graphics over the source pictures
Aim: humour
Funny line: AI can write a song about anything, and the shop chose paper bags. Then it made the tote bag sequel.
Source: The AI Musicpreneur, AI-generated in-store music at Mr Price Ireland (30 Nov 2026) https://www.aimusicpreneur.com/ai-music-news/mr-price-ireland-ai-generated-in-store-music-reddit-november-2026/

Score: scale, fun_consume, fun_produce

## tue/romeuber

Hook: A Rome Uber driver had a theme song ready for his passenger.
What happened: The AI Musicpreneur: "Tobin Stone got into an Uber in Rome, and the driver “immediately started playing an AI song” about the ride to the hotel".
Format: Voiceover short, 9:16, about 60 seconds, motion graphics over the source pictures
Aim: humour
Funny line: Five stars for the ride, and the driver had the theme song ready before you'd buckled up.
Source: The AI Musicpreneur, Rome Uber driver's AI song goes viral (29 Nov 2026) https://www.aimusicpreneur.com/ai-music-news/rome-uber-driver-ai-song-passenger-name-hotel-viral-2026/

Score: scale, fun_consume, fun_produce

## tue/tpljensen

Hook: The chip boss sprint
What happened: A tech chief executive sprints flat out across a stage on a green screen. It becomes the AI moment the caption names, in the reader's world.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: Running full pelt to beat a credit reset.
Source: TikTok, #memetemplate https://www.tiktok.com/@viralgreenscreenhub/video/7711419023128317206

Score: fun_consume, fun_produce

## tue/tpldruski

Hook: He want to pay full price
What happened: A comedian repeats, in total disbelief, that someone wants to pay full price. It becomes the AI moment the caption names, in the reader's world.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: The start-up is outraged that the songwriter wants the full price.
Source: TikTok, #memetemplate https://www.tiktok.com/@greenscreenmemes.com/video/7709066555581058317

Score: fun_consume, fun_produce

## tue/tplsyoma

Hook: The shop robot that pushed back
What happened: A shop robot lunges at a customer who pushed it near the counter until staff pull it away. It becomes the AI moment the caption names, in the reader's world.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: The mastering tool does not take notes well.
Source: Your Instagram inspo sheet https://www.instagram.com/evolving.ai/reel/DcyKz5MT3RF/

Score: fun_consume, fun_produce

## thu/seedaudio

Hook: AI sound for your film now comes on separate tracks.
What happened: ByteDance Seed, 30 Nov 2026: "Seed Audio 1.5 can output voices, sound effects, and ambience as separate tracks".
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: The AI does dialogue, footsteps and rain on separate tracks, and admits they may still leak into each other.
Source: ByteDance Seed, Introducing Seed Audio 1.5 (30 Nov 2026) https://seed.bytedance.com/en/blog/introducing-seed-audio-1-5-audio-creation-for-professional-production

Score: fun_consume, fun_produce, utility

## thu/elevenlong

Hook: One request, about 100 minutes of narration.
What happened: ElevenLabs changelog, 23 Nov 2026: "accept up to 100,000 characters, up from 10,000, so about 100 minutes of audio can come from one request."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: An hour and forty minutes of narration in one go. The free plan covers the first ten.
Source: ElevenLabs changelog, 23 November 2026 https://elevenlabs.io/docs/changelog/2026/11/23

Score: fun_consume, fun_produce, utility

## thu/mozarttreblo

Hook: Your music app's model menu decides who carries the risk.
What happened: Mozart AI's terms, section 10.3: users must defend and indemnify the Company Entities, which now include Treblo for Treblo output (The AI Musicpreneur, 26 Nov 2026).
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: Asked what Treblo learned from, its co-founder said: probably the same songs everyone else is.
Source: Mozart AI, models page https://mozartai.com/models

Score: fun_consume, fun_produce, utility

## thu/claudiaopen

Hook: An AI pop singer anyone is allowed to use.
What happened: claudia.gallery: "An open character: use her."
Format: Explainer carousel, 5 cards, 4:5
Aim: utility
Funny line: Top prize for the best fan video of her is $420.69.
Source: claudia.gallery https://claudia.gallery/

Score: fun_consume, fun_produce, utility

## thu/offputting

Hook: 4.3 million streams. YouTube called it 'off-putting'.
What happened: The AI Musicpreneur: "YouTube's reason was \"off-putting content\", the creator wrote on r/SunoAI on November 25, 2026."
Format: Voiceover short, 9:16, about 60 seconds, motion graphics over the source pictures
Aim: humour
Funny line: 4.3 million streams, and the official review was one word: off-putting.
Source: The AI Musicpreneur, YouTube demonetises AI music channel for 'off-putting content' (28 Nov 2026) https://www.aimusicpreneur.com/ai-music-news/youtube-off-putting-content-policy-ai-music-channel-demonetized-2026/

Score: scale, fun_consume, fun_produce

## thu/tplcatcash

Hook: The cat counting cash
What happened: A cat sits at a table counting a stack of banknotes with its paw. It becomes the AI moment the caption names, in the reader's world.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: Counting the pay for 10,000 views takes one paw.
Source: TikTok, #memetemplate https://www.tiktok.com/@greenscreenmemes.com/video/7682238060355964174

Score: fun_consume, fun_produce

## thu/tplbaki

Hook: The prisoners' lineup
What happened: Five fearsome anime prisoners walk towards the camera in a slow line, each one more menacing than the last. It becomes the AI moment the caption names, in the reader's world.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: Five menacing models, one shared answer about where they learned.
Source: TikTok, #memetemplate https://www.tiktok.com/@charil158/video/7714073082356354335

Score: fun_consume, fun_produce

## thu/tplshocked

Hook: Shocked, looking up
What happened: A man slowly looks up at something above him, his face frozen in shock. It becomes the AI moment the caption names, in the reader's world.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: The poster was so bad it had to be done by a professional.
Source: TikTok, #memetemplate https://www.tiktok.com/@viralgreenscreenhub/video/7467330373098278176

Score: fun_consume, fun_produce

## sat/goodnews

Hook: Four people AI paid, credited or put on show.
What happened: A singer who won the AI Song Contest with a model of her own voice, 43 Korean film makers premiering AI films, four artists' free show in Los Angeles, and a voice actor paid every month for her voice. Four real stories, each with who it helped.
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: The AI voice that won the contest needed its human to sing the same aria 42 times first.
- A music teacher's own AI voice won the AI Song Contest.
- 43 film makers premiere films they made with AI.
- Four artists open a free AI art show in LA.
- A voice actor earns $4,500 a month licensing her voice.
Source: Each story's own source https://zinstrel.com/signals/raina-wins-2026-ai-song-contest-with-a-model-built-to-fall-apart

Score: scale, fun_produce, uplift

## sat/makers

Hook: A Hawaiian AI short, Shaggy's demos, a basketball advert.
What happened: Planet Classroom launched DREAM//MADE with a Hawaiian short made in Google Flow, Ludo.ai drew 2D game maps from a sentence, Shaggy demos songs over an AI copy of his collaborator's voice, and TV Asahi's own AI studio made a basketball advert for HIS.
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: Shaggy says AI is just a help, like Auto-Tune, which is exactly what everyone said about Auto-Tune.
- A new label puts out a solo maker's AI short film.
- Solo game makers can draw a whole map in minutes.
- Shaggy demos songs with AI and keeps his own voice.
- A TV channel's own AI studio made a basketball advert.
Source: Each story's own source https://www.prnewswire.com/news-releases/planet-classroom-launches-dreammade-a-new-ai-assisted-film-label-with-premiere-of-the-creator-302953475.html

Score: scale, fun_produce, uplift

## sat/finds

Hook: AI found answers, and gave a forgotten name back.
What happened: Sky News and Brasil 247 let readers ask questions answered from their own reporting, AI named the artist of a 218-year-old sketchbook, and creators on Melon Sandbox were paid twice as much as last year.
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: The model took 20 minutes to solve what a historian had chased for years, then kept doubting itself like a historian.
- Sky News readers can ask questions of its reporting.
- A Brazilian news site sums up each story in three points.
- AI found the artist behind a 218-year-old sketchbook.
- Game creators on Melon Sandbox were paid twice as much.
Source: Each story's own source https://skygroup.sky/en-gb/article/sky-news-launches-ask-sky-news-a-new-way-to-search-and-explore-the-news

Score: scale, fun_produce, uplift

## sat/paid

Hook: Meta licensed Vogue's publisher. Songwriters got a lyric wallet.
What happened: Condé Nast licensed its magazines to Meta for years, Musixmatch gave 1.5 million artists a wallet for lyric earnings, Google says half the sites in its AI answers get more clicks, and Ja Rule had an app remake his 2001 single as a 1970s record.
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: Ja Rule's AI turned a 2001 hit into a 1970s record, so the song is now older than he is.
- Condé Nast signed a multi-year AI licence with Meta.
- 1.5 million songwriters get a wallet for lyric earnings.
- Half of sites in Google's AI answers get more clicks.
- Ja Rule turned his 2001 hit into a '70s record.
Source: Each story's own source https://digiday.com/media/conde-nast-strikes-ai-licensing-deal-with-meta/

Score: scale, fun_produce, uplift

## sat/helpers

Hook: LaLiga got 9,000 hours back. Denzel Curry demos with AI.
What happened: LaLiga's staff built 2,111 AI helpers and saved 9,000 hours, 94% of Australian design leaders say teams ship faster, Meta's Muse plans artists' posts in the UK, and Denzel Curry told Anthony Fantano how he uses AI for song demos.
Format: Good-news carousel, 6 cards, 4:5
Aim: utility
Funny line: A football league built 2,111 AI helpers in six months, which is more signings than any transfer window.
- LaLiga's staff got 9,000 hours back with AI helpers.
- Australian design teams say AI gets work out faster.
- Artists' social teams can plan posts with Meta's Muse.
- Denzel Curry makes the case for AI song demos.
Source: Each story's own source https://www.laliga.com/en-GB/news/laliga-accelerates-its-transformation-with-copilot-cowork-becoming-one-of-spains-leading-adopters

Score: scale, fun_produce, uplift
