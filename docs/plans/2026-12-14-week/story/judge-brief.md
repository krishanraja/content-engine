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

## mon/66ccefa3-6734-4930-8918-397820ff5c53

Headline: Siri will read the news. 25 publishers share one pot.
Hook: Apple has signed about 25 publishers, from the BBC to Sports Illustrated, so Siri can answer news questions with their reporting, and reports say they are paid from one shared revenue pool.
What happened: TechCrunch, 30 Nov 2026: Apple struck deals with about 25 news publishers for Siri, and The Information reported they are paid from a shared revenue pool.
So what: Apple will pay news publishers from one shared pot when Siri reads their stories, so any newsroom, magazine or sports title can see how AI assistants plan to pay for journalism and ask where its own share comes from.
Aim: interest
Funny line: Twenty-five newsrooms, one pot, and a voice assistant holding the ladle.
- Siri will read you the news, and 25 publishers signed up.
- The money goes into one shared pot.
- How a shared pot gets split: by reads, by size or by deal.
- Who is in the pot and who is not.
- What this shows about how an assistant pays for the stories it reads out.
Source: TechCrunch, Apple strikes deals with news publishers to make Siri AI more useful (30 Nov 2026) https://techcrunch.com/2026/11/30/apple-strikes-deals-with-news-publishers-to-make-siri-ai-more-useful/

Score: scale, fun_consume, fun_produce

## mon/33973411-6c8f-4d2f-b2e6-e03f4b567501

Headline: A Suno song won Inkigayo. Its writers' royalties stop at zero.
Hook: A song made with Suno won SBS Inkigayo on 29 November, and because Korea's royalty society will not register AI work, no songwriting royalties flow through it while the label is still paid.
What happened: AFP, 1 Dec 2026, quoting singer Kim Jaejoong after the win: "The real number one today was the singers on stage"; TopStarNews, 27 Nov 2026: the song is not registered with KOMCA, so no songwriting royalties are paid through it.
So what: A song made with Suno won a Korean TV music show, yet its writers collect no songwriting royalties through Korea's royalty society because it will not register AI work, so any songwriter using AI can see where their money stops.
Aim: interest
Funny line: The song won the trophy, and the songwriters won the right to watch it on TV.
- An AI-made song wins a Korean TV music show.
- Its writers collect no songwriting royalties through the society.
- Why: the society will not register AI work, after 22 days of trying.
- Who still gets paid: the label, through distribution.
- What this shows about where the money stops when a hit is made with AI.
Source: TopStarNews, MEOMURU and KOMCA royalties (27 Nov 2026) https://global.topstarnews.net/en/articleView.html?idxno=16287778

Score: scale, fun_consume, fun_produce

## wed/0f05173b-0c08-437a-8290-3ab7c8b07a12

Headline: Google now shows what its AI answers send you. Check yours.
Hook: Google's Search Console now reports clicks from AI search, plus channel reports for YouTube, Instagram, TikTok and X, as publishers' Google traffic keeps falling.
What happened: TechCrunch, 1 Dec 2026: Google expanded its tools for publishers "as search traffic dries up"; The Decoder, 1 Dec 2026: Google is "finally showing website owners how much traffic AI-powered search actually sends them".
So what: Google now shows publishers and creators how many clicks its AI search actually sends them, so anyone whose work lives on search traffic can check this week whether AI answers are feeding them or eating them.
Aim: utility
Funny line: After two years of falling traffic, publishers finally get a chart that shows exactly how far they fell.
- Google finally shows how many clicks its AI answers send you.
- What the new report counts, and what it leaves out.
- Why the number arrived now: traffic falling for two years.
- What it shows for creators on YouTube, Instagram and TikTok.
- What this shows about what an AI answer is worth to the people it quotes.
Source: TechCrunch, Google expands its tools for publishers as search traffic dries up (1 Dec 2026) https://techcrunch.com/2026/12/01/google-expands-its-tools-for-publishers-as-search-traffic-dries-up/

Score: scale, fun_consume, fun_produce

## wed/5ac3a857-22e5-40d3-8337-c76dd22c7aa0

Headline: A magazine now scans every article to prove a human wrote it.
Hook: Press Gazette, a trade publisher for journalists, now runs its articles and photos through a check before publishing and shows a verified human-made badge, through Made By Humans, a venture it half owns.
What happened: Press Gazette, 24 Nov 2026: Press Gazette is the world's first verified human-made news outlet, through Made By Humans, a 50/50 joint venture with Flip-Pay that checks articles and photos before publication.
So what: A trade magazine for journalists now runs every article and photo through a check before publishing so it can stamp them human-made, which tells any publisher or creator how proof of human work is being built and sold.
Aim: interest
Funny line: To prove no software touched the article, it is first sent through some software.
- A magazine now stamps its articles human-made.
- How the check works: every article and photo scanned before it goes out.
- What a scan can and cannot prove.
- Who owns the stamp: a 50/50 venture that sells it.
- What this shows about proof of human work becoming a product.
Source: Press Gazette, Press Gazette is world's first verified human-made news outlet (24 Nov 2026) https://pressgazette.co.uk/news/press-gazette-is-worlds-first-verified-human-made-news-outlet/

Score: scale, fun_consume, fun_produce

## fri/bf3f60f0-dd37-4558-8352-ead945899989

Headline: GTA VI made $3.79 billion and bragged it used no AI.
Hook: GTA VI made an estimated $3.79 billion on day one, and its maker's chief executive says generative AI had zero part in it, while almost half of new Steam games disclose using AI.
What happened: PocketGamer.biz, 23 Nov 2026: GTA VI generated $3.79 billion in day-one sales; RNZ, 27 Nov 2026: Take-Two's Strauss Zelnick said generative AI had "zero part" in it and its worlds are "handcrafted".
So what: The biggest entertainment launch ever was sold as made by hand with no generative AI, while half of new games on Steam say they used it, so any game designer, artist or studio can see that "no AI" has become a selling point at the very top.
Aim: interest
Funny line: The most expensive game ever made is now marketed on what it did not cost.
- The biggest launch ever, sold as made by hand.
- $3.79 billion on day one, and generative AI had zero part, its maker says.
- Meanwhile almost half of new Steam games say they used AI.
- Why the top of the market sells the absence of AI.
- What this shows about where handmade becomes the premium.
Source: PocketGamer.biz, GTA 6 generates $3.79bn in day-one sales (23 Nov 2026) https://www.pocketgamer.biz/gta-6-generates-379bn-in-day-one-sales-to-become-the-biggest-entertainment-launch-in-history/

Score: scale, fun_consume, fun_produce

## fri/73de974b-305f-46df-bc4d-815493173529

Headline: An AI solved a 200-year-old art mystery in 20 minutes.
Hook: The AI company OpenAI's GPT-6.2 Astra named the artist of an anonymous 1808 sketchbook in about 20 minutes by finding a footnote in a 2014 thesis, and the historian who had searched for years confirmed it.
What happened: TechCrunch, 30 Nov 2026: the model named the Vicomte de Chabot as the artist; Mark Humphries: "What AI was able to do is triangulate".
So what: An AI model named the artist of an anonymous 1808 sketchbook in about 20 minutes by finding a footnote in a 2014 thesis, so any archivist, curator, author or researcher can see that the hard part of their job is shifting from finding to checking.
Aim: interest
Funny line: Years of archive trips, solved by a footnote nobody had read, including possibly the person who wrote it.
- A historian looked for years. An AI took about 20 minutes.
- How: a footnote in a 2014 thesis nobody read.
- Why the historian still had to check it.
- What changes for anyone who works in archives.
- What this shows about the gap between finding and knowing.
Source: TechCrunch, OpenAI's latest model cracked a historical mystery (30 Nov 2026) https://techcrunch.com/2026/11/30/openais-latest-model-cracked-a-historical-mystery-thats-a-warning-for-the-future/

Score: scale, fun_consume, fun_produce

## tue/royaltymap

Hook: Check whether your royalty society registers AI songs.
What happened: TopStarNews, 27 Nov 2026: the song is not registered with KOMCA, so no lyricist, composer or arranger royalties are paid through the society; KOMCA's AI registration rules lasted 22 days.
Format: Carousel, 5 cards, 4:5
Aim: utility
Funny line: The trophy is real; the royalty statement is a very short read.
Source: TopStarNews, MEOMURU and KOMCA royalties (27 Nov 2026) https://global.topstarnews.net/en/articleView.html?idxno=16287778

Score: fun_consume, fun_produce, utility

## tue/siripay

Hook: Siri reads you the news. Here is who gets paid.
What happened: TechCrunch, 30 Nov 2026: about 25 publishers including AP, the BBC, CNN, The Guardian and Sports Illustrated; publishers are paid from a shared revenue pool, The Information reported.
Format: Carousel, 5 cards, 4:5
Aim: utility
Funny line: Twenty-five newsrooms, one jar, and nobody has seen the ladle.
Source: TechCrunch, Apple strikes deals with news publishers to make Siri AI more useful (30 Nov 2026) https://techcrunch.com/2026/11/30/apple-strikes-deals-with-news-publishers-to-make-siri-ai-more-useful/

Score: fun_consume, fun_produce, utility

## tue/sandboxsplit

Hook: Build a game with AI. Keep every penny till January.
What happened: PocketGamer.biz, 1 Dec 2026: all revenue minus processing until 31 December 2026, then 70% of in-game purchases and 50% of cosmetic sales; a $20,000 game jam at launch.
Format: Carousel, 5 cards, 4:5
Aim: utility
Funny line: The AI builds the game, and the platform builds the countdown to January.
Source: PocketGamer.biz, The Sandbox Studio launches as AI-native multiplayer game creation platform (1 Dec 2026) https://www.pocketgamer.biz/the-sandbox-studio-launches-as-ai-native-multiplayer-game-creation-platform/

Score: fun_consume, fun_produce, utility

## tue/aiclicks

Hook: See how many clicks Google's AI sends you.
What happened: The Decoder, 1 Dec 2026: Google is "finally showing website owners how much traffic AI-powered search actually sends them".
Format: Carousel, 5 cards, 4:5
Aim: utility
Funny line: The chart you have been dreading now comes with its own colour.
Source: The Decoder, Google shows website owners how much traffic AI search sends them (1 Dec 2026) https://the-decoder.com/google-is-finally-showing-website-owners-how-much-traffic-ai-powered-search-actually-sends-them/

Score: fun_consume, fun_produce, utility

## tue/handmadememe

Hook: GTA VI: handcrafted. My indie game: handcrafted (the menu font).
What happened: RNZ, 27 Nov 2026: Zelnick said generative AI had "zero part" in GTA VI and its worlds are "handcrafted".
Format: Static meme, one card, 4:5
Aim: humour
Funny line: Handcrafted, by a studio of thousands, versus handcrafted, by one person and a font.
Source: RNZ, GTA VI is proudly handcrafted: is that what gamers want? (27 Nov 2026) https://www.rnz.co.nz/life/screens/games/gta-vi-is-proudly-handcrafted-is-that-what-gamers-want

Score: scale, fun_consume, fun_produce

## tue/tplisiteasy

Hook: Michael Scott: Is it easy? No. Do I like it? No.
What happened: Michael Scott answers his own questions with a flat no, one after another, at his desk. It becomes the AI moment the caption names, in the reader's world.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: A songwriter reading the royalty rules for an AI hit, one flat no at a time.
Source: TikTok, #memetemplate https://www.tiktok.com/@clipcache1/video/7699943511474408726

Score: fun_consume, fun_produce

## tue/tplhailmary

Hook: Project Hail Mary: I didn't mean any of that.
What happened: In Project Hail Mary, Ryan Gosling's character takes back something he has just said: it was only something you say. It becomes the AI moment the caption names, in the reader's world.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: A studio's AI announcement meeting its own players.
Source: TikTok, #memetemplate https://www.tiktok.com/@chiefgreenscreens/video/7671745278101179679

Score: fun_consume, fun_produce

## tue/tplspeedupset

Hook: IShowSpeed upset
What happened: IShowSpeed, on a stream, goes from fine to furious in a second. It becomes the AI moment the caption names, in the reader's world.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: A publisher opening the new AI clicks report.
Source: TikTok, #memetemplate https://www.tiktok.com/@greenscreenmemes.com/video/7705152514815003918

Score: fun_consume, fun_produce

## thu/fourworlds

Hook: One filmmaker. Four worlds. Two AI tools. Here is how.
What happened: PR Newswire, 1 Dec 2026: THE CREATOR by Kekoa Keliiaukai premiered on DREAM//MADE, made with Google Veo and Flow.
Format: Carousel, 5 cards, 4:5
Aim: utility
Funny line: Four worlds built, and the hardest part was still the hands.
Source: PR Newswire, Planet Classroom launches DREAM//MADE with the premiere of THE CREATOR (1 Dec 2026) https://www.prnewswire.com/news-releases/planet-classroom-launches-dreammade-a-new-ai-assisted-film-label-with-premiere-of-the-creator-302953475.html

Score: fun_consume, fun_produce, utility

## thu/humanstamp

Hook: This magazine now proves a human wrote every article.
What happened: Press Gazette, 24 Nov 2026: the world's first verified human-made news outlet, through Made By Humans, a 50/50 joint venture with Flip-Pay.
Format: Carousel, 5 cards, 4:5
Aim: utility
Funny line: To prove no software touched it, the article goes through some software first.
Source: Press Gazette, Press Gazette is world's first verified human-made news outlet (24 Nov 2026) https://pressgazette.co.uk/news/press-gazette-is-worlds-first-verified-human-made-news-outlet/

Score: fun_consume, fun_produce, utility

## thu/handcrafted

Hook: The biggest game ever bragged it used no AI.
What happened: PocketGamer.biz, 23 Nov 2026: $3.79 billion in day-one sales, the biggest entertainment launch in history.
Format: Carousel, 5 cards, 4:5
Aim: utility
Funny line: The most expensive game ever is marketed on what it did not cost.
Source: PocketGamer.biz, GTA 6 generates $3.79bn in day-one sales (23 Nov 2026) https://www.pocketgamer.biz/gta-6-generates-379bn-in-day-one-sales-to-become-the-biggest-entertainment-launch-in-history/

Score: fun_consume, fun_produce, utility

## thu/archivefind

Hook: An AI solved a 200-year-old art mystery in 20 minutes.
What happened: TechCrunch, 30 Nov 2026: Mark Humphries said "What AI was able to do is triangulate".
Format: Carousel, 5 cards, 4:5
Aim: utility
Funny line: Solved by a footnote that possibly nobody, including its author, had reread.
Source: The Decoder, AI's 22-minute archive find (Dec 2026) https://the-decoder.com/ais-22-minute-archive-find-has-historians-wondering-whether-their-math-moment-has-arrived/

Score: fun_consume, fun_produce, utility

## thu/realnumberone

Hook: The winner of tonight's live music show is a file.
What happened: AFP, 1 Dec 2026: Kim Jaejoong posted "The real number one today was the singers on stage"
Format: Static meme, one card, 4:5
Aim: humour
Funny line: Tonight's live music show was won by something that has never been live.
Source: AFP via The Philippine Star, AI K-pop song's TV chart show success sparks anger (1 Dec 2026) https://www.philstar.com/music/2026/12/01/2573869/ai-k-pop-songs-tv-chart-show-success-sparks-anger

Score: scale, fun_consume, fun_produce

## thu/tplhamster

Hook: Hamster eating, without looking up
What happened: A hamster eats steadily, cheeks filling, without looking up. It becomes the AI moment the caption names, for the writers, musicians and artists whose work it eats.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: An AI model reading every author's thesis and every songwriter's lyrics, one footnote at a time.
Source: TikTok, #memetemplate https://www.tiktok.com/@greenscreenmemes.com/video/7714264113681141005

Score: fun_consume, fun_produce

## thu/tplthisgood

Hook: I wasn't expecting it to be this good
What happened: Someone tries something, stops, and says they were not expecting it to be this good. It becomes the AI moment the caption names, for the filmmakers, artists and musicians trying the tools.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: A filmmaker watching a four-world film one person made, and finding it good.
Source: TikTok, #memetemplate https://www.tiktok.com/@viralgreenscreenhub/video/7646831272802782486

Score: fun_consume, fun_produce

## thu/tplpowers

Hook: Jensen Huang meets Austin Powers
What happened: An AI-made reel drops a tech chief executive into an Austin Powers scene, grinning through a sixties set. It becomes the AI moment the caption names, in the reader's world.
Format: Meme template, your caption on the clip, 9:16 and 4:5
Aim: humour
Funny line: Every AI launch event, as seen by a working songwriter.
Source: Your Instagram inspo sheet: evolving.ai reel, Jensen Huang meets Austin Powers https://www.instagram.com/evolving.ai/reel/Dfp0O3GghPP/

Score: fun_consume, fun_produce

## sat/goodnews

Hook: Map tiles, a self-duet, Platform 37 and Imagineering's pencils.
What happened: Ludo.ai's half-credit map tiles for solo developers, Raina Murnak singing a Monteverdi aria against an AI built from her own voice in Bangkok, a free DeepMind-funded show at Platform 37 in King's Cross, and Imagineering turning pencil sketches into concept art with Firefly Foundry.
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: A singer finally found a duet partner who never asks for a bigger dressing room: herself.
- A new AI tool draws a solo game developer's map tiles.
- A singer's own voice became her AI duet partner in Bangkok.
- A free gallery of AI art opens in King's Cross, artists paid.
- Disney's park designers now turn hand sketches into concept art.
Source: Each story's own source https://www.pocketgamer.biz/ludoai-launches-ai-powered-tileset-generator-for-2d-game-development/

Score: scale, fun_produce, uplift

## sat/smallteams

Hook: Five people, unlimited AI agents, four days, one playable build.
What happened: Epic's AI MegaJam gave teams of up to five, plus as many AI agents as they liked, four days in Unreal to make something playable, with $50,000 continuation grants on offer. Four of those four-day builds and the people behind them, to find as Epic shows the entries.
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: The AI made the tiles; the developer still argued with it about the colour of grass.
Source: To find this week: four small teams AI helped ship https://www.unrealengine.com/news/2026-epic-ai-megajam

Score: scale, fun_produce, uplift

## sat/stagework

Hook: Fourteen finalists, one Bangkok stage, and a dying chicken.
What happened: The 2026 AI Song Contest put 14 finalists on one Bangkok stage on 29 November, from DADABOTS and Hiroyuki Nakamura's Maai to Jordi Pons's A Chicken Dies, with half the result decided by the public. Four of those acts and what AI let them make, to find from each team's own page.
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: The AI learned the choreography in a second and still cannot take a bow.
Source: To find this week: four performers AI helped https://www.aisongcontest.com/join

Score: scale, fun_produce, uplift

## sat/toolmakers

Hook: Free motion and VFX tools that replace a subscription.
What happened: Free motion and VFX tools that replace a subscription.
Format: Good-news carousel, 6 cards, 4:5
Aim: utility
Funny line: The tool saved her six hours, and she spent four of them choosing a font.
Source: To find this week: four creative tools that gave makers time back https://www.instagram.com/syntaix.ai/p/DfUpCCLiSfS/

Score: scale, fun_produce, uplift

## sat/hyperbaroque

Hook: Hyperbaroque: the look people mocked is becoming a movement.
What happened: Creative Bloq asked on 30 November whether Hyperbaroque, the gilded, overloaded look people mock as AI slop, is a real movement, leading on a Backrooms poster by the artist sute_aca. Four illustrators and designers who have turned that look into commissions, prints or a show, to find from their own pages.
Format: Good-news carousel, 6 cards, 4:5
Aim: interest
Funny line: The internet called it slop; the illustrators called it a price list.
Source: Creative Bloq, What is Hyperbaroque, the 'AI slop' trend that might actually be art? (30 Nov 2026) https://www.creativebloq.com/news/what-is-hyperbaroque-the-ai-slop-trend-that-might-actually-be-art

Score: scale, fun_produce, uplift
