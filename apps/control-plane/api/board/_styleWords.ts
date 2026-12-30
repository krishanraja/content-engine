// What each style, caption, look and template looks like, in words anyone can follow (Ruling, Krish, 2026-12-25:
// "Everything needs to be able to be understood easily by anyone with no context").
//
// The line beside an option on the Content page is read from here. The settings files (config/style-references.json,
// config/caption-themes.json, config/ve/recipe-bank.json) keep their own exact words, because the programs that draw
// the styles, and the AI sessions that use them, work from those. An id with no line here shows the settings file's
// words, and tests/control-plane/board-plain-words.test.ts fails until it has one. Under 240 characters each: the page
// cuts a longer one.

type Lines = Readonly<Record<string, string>>

/** How the video moves. */
export const MOTION_LINES: Lines = Object.freeze({
  'swiss-kinetic-type': 'The words are the picture. One huge headline on a neat grid, with words sliding in along the lines.',
  'flat-vector-explainer': 'Simple flat shapes and icons that move with a little bounce, to show how something works.',
  'shape-morph': 'One shape slowly turns into the next, so you see "before" become "after" without a break.',
  'data-story': 'Real numbers drawn on screen bit by bit, with their source and one note that says what changed.',
  'isometric-world': 'A small model world builds itself block by block, so you can see a whole system at once.',
  'dark-keynote': 'A nearly black screen with one giant number or sentence at a time. Like a big product launch on stage.',
  'living-ui': 'The real app or website on screen. The picture zooms in, and the app moves as you talk about it.',
  ladder: 'One real object in 3D carries the whole story. Every number changes the object. For example, twenty lit windows stand for twenty bank staff.',
  'living-screen': 'The numbers sit on cards inside a 3D app screen in a dark room. The camera moves close to the card you are talking about, then pulls back.',
  'watercolour-ink': 'Looks like watercolour paint and ink on paper. Soft, human and slow.',
  'vertical-captions': 'Bold captions appear word by word, for people watching on a phone with the sound off.',
  'full-visual': 'You are heard but not seen. The real thing you are talking about fills the screen, and it changes on the exact word that changes it.',
  'character-ai-receipts': 'Proof appears on a dark desk above your face: receipts, money maps, logos and checklists. Each line prints as you say it.',
  'eating-jobs-ladder': 'One object, a career ladder, carries the whole story. Every number changes a part of the ladder.',
  'speech-only': 'You stay in the same place in the frame. The words appear under your chin as you say them.',
  'measure-line': 'The number counts up above its source. For a share, a line fills to show how much of the whole it represents.',
  'source-fold': 'The name of the source runs across the top. The words you are quoting open out underneath it.',
  'creago-c008': 'A flat chart tilts up and becomes a soft, toy-like 3D city. Labels and growing lines point out the one number that matters.',
  'creago-c009': 'One black shape keeps changing without a break: a button, then a music player, a slider, a chart, and back to a button.',
  'creago-c011': 'A 3D object is cut open. The camera flies to each part, and a voice and a label explain it.',
  'creago-c022': 'One object opens up, layer by layer, in a single camera move. Words on screen name each layer.',
  'creago-c023': 'Short scenes explain a technical process. They switch between a hand-drawn storybook and a blue technical drawing.',
  'creago-c029': 'A short launch film in black, white and red. One red dot starts as the whole screen and ends as the dot in the logo.',
  'creago-c031': 'A calm tour of a system drawn as a pastel city. It goes one level deeper each minute, until you see one real decision up close.',
  'creago-c036': 'A short story told only in moving words. Diary lines write themselves, and one letter in each grows and acts out its meaning.',
  'creago-c039': 'A lesson with no voice. Every scene is made of torn coloured paper, with each idea written on a paper note.',
  'creago-c047': 'A fast documentary inside a bright white room. The words stand in the room as huge 3D letters, and the camera flies between them and real news clips.',
  'creago-c053': 'A fast voice explains how something in your hand works. Captions at the top, and one big close-up picture that keeps changing.',
  'creago-c057': 'A fast voice answers one "why" question while the camera flies over a map. Each place pops up as it is named.',
  'creago-c063': 'A calm voice explains how an everyday device works. A clean grey 3D world shows each part as it is named.',
  'creago-c064': 'A fast voice checks whether something people believe about cars, machines or phones is true. A 3D model acts it out, and the numbers count up.',
  'creago-c065': 'A one-minute answer to an everyday science question, told with glowing pictures on a dark background.',
})

/** How the words he says appear on screen. */
export const CAPTION_LINES: Lines = Object.freeze({
  karaoke: 'The whole line is on screen, and each word lights up as you say it.',
  'kinetic-01': 'One word on each row in big capitals. Every row is the same width, so the words make a solid block.',
  'kinetic-02': 'Big capitals snap in from the left and the right, then line up.',
  grape: 'The line sits on a dark card, and the word you are saying is mint green.',
  aarit: 'The start of the line is small and quiet. Then the most important word stands alone, three times bigger.',
  'soft-ai': 'Each word starts blurry and becomes sharp. The most important word glows mint green for a moment.',
  'simple-one-word': 'Only the word you are saying is on screen, in big capitals.',
  podcast: 'The line you are saying lights up word by word, and the line before it slides away.',
  'art-directed': 'One phrase at a time in big capitals, always in the same corner. The important word gets its own row, and the last phrase stays faintly above.',
  cinematic: 'Looks like film titles. Small words rise in one after another, and the important word gets its own line in tinted glass.',
  slam: 'Each word hits the screen as you say it. The words you have said stack up above it, smaller.',
  'georgia-build': 'One to three small words at a time, at chest height. The lettering changes to show which words matter most.',
  'tuck-stack': 'Tiny words sit close above big ones. The most important word is the biggest and in colour, and the stack lifts away at the end.',
  'anchor-quote': 'One big quote stays still on screen, and small captions of up to three words change above it.',
  'rack-focus': 'The word you are saying is sharp and the words before it go blurry. The important word appears big on its own row.',
  slice: 'Each word arrives split in half. The two halves slide together, with a thin mint green line where they meet.',
  'slot-roll': 'Letters roll into place like a slot machine. Every number spins before it lands on the right one.',
  'mint-word': 'One big word at a time lands in its own box. The most important word gets a mint green box.',
  'house-v5': 'Your usual style: elegant lettering on a dark fade, with the word you are saying in mint green.',
  'depth-split': 'The first half of the line stands big behind your head. The rest appears in front of you, lower down.',
  'depth-dek': 'Big words stand behind your head, and the last word lands in front of you in slanted letters.',
  'depth-chip': 'A small line in capitals, then one huge word that your head can pass in front of, then the last word on a rounded label.',
  'news-bill-column': 'Words build from the same left edge in cream on ink. A fine line in the series colour follows your voice.',
  'news-bill-underline': 'The words sit on a cream block. A thin line draws under the key word as you say it.',
  'news-bill-turn': 'A short phrase lands in two lines. The word that changes the meaning gets a line of its own.',
  'news-bill-quiet': 'Two or three small words at a time, under your chin, in black on one flat block of colour. The most important word is bolder.',
  'outfit-quiet': 'Two or three small words at a time, under your chin. The most important word is bolder and slanted.',
})

/** The looks: how the whole video is made. */
export const LOOK_LINES: Lines = Object.freeze({
  'face-with-proof': 'You talk to the camera. The picture cuts to the evidence on the exact words it proves.',
  'voice-led-pictures': 'We hear your voice but do not see you. Every sentence has a picture that shows it is true.',
  'data-story': 'Each scene shows one number, drawn simply, with its source. Your voice says why it matters.',
  'fry-talking-head': 'You talk to the camera, close up and carefully lit, with moving captions and simple drawings. Like a Hannah Fry video.',
  'scoreboard-test': 'We watch the test on screen, with a live scoreboard and your verdict on each round.',
  'kinetic-movement': 'Fast cuts, words that bounce in, and pictures that never stop moving. Good for a punchy short video.',
  'receipt-animation': 'A till receipt prints line by line as you talk. Each line is a cost, with its source.',
})

/** The ready-made video templates he rated or approved. */
export const TEMPLATE_LINES: Lines = Object.freeze({
  'dark-keynote': 'A nearly black screen with one giant number or sentence at a time. Like a big product launch on stage.',
  'data-story': 'Real numbers drawn on one object, bit by bit. Each has its source at the bottom, and one note says what changed.',
  depth: 'Giant words and numbers stand behind you, with small captions in front at chest height. The picture cuts between wide and closer shots.',
  'just-him-clean': 'Just you, as you filmed it, with small quiet captions. No graphics and no other pictures. It works with any recording.',
  ladder: 'One real object in 3D carries the whole story. Every number changes the object, and the camera never stops moving.',
  'living-screen': 'The numbers sit on cards inside a 3D app screen. The camera moves close to the card you are talking about, then pulls back.',
  'living-ui': 'A copy of the real app on screen. The picture zooms in and the app responds as you talk: typing, clicking, a reply appearing.',
  'why-ladder-v5': 'Three "why" questions, each with its source. Then another possible explanation, a short summary and a clear ending.',
})
