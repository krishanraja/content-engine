# Template matching, and what every cut now carries (1 Dec 2026)

- **The template.** His board pick ("Pick the template", `meta.style.recipe`, read through the making route) always wins.
  Else `ve match <piece> --write` writes `style.recipe`: the best rated recipe whose `fits` match the video type
  (`ve classify`) and the take (`ve takeprobe`: wide, close or walk; pale or dark ground), ranked by his rating then least
  recently used. With none it picks the fallback `just-him-clean`. A video without his face (voiceover or no face) is
  refused by name until a template that draws it (why-ladder-v5) is rated: `ve recipe rate <id> --approved --words "..."`.
  `ve styles <spec> --cut <cut>` checks the template on his take. `ve edgecases --out <file>` reports every video type against every take (`config/ve/edge-cases.json`).
- **Profanity.** Every word in `config/ve/profanity.json` is bleeped by `ve premix` (a 1 kHz tone) and shown on screen as
  its first letter and asterisks by `ve compile` (Ruling, Krish, 2026-12-01).
- **Cutaway.** `shot: cutaway` holds 2 to 3.5 s on a phrase, dipping through dark in and out, over the ink ground or a
  full scene_plate (docs/ve/INGREDIENTS.md, "The cutaway").
- **Harmony.** `ve lint` refuses a loud caption style over heavy pictures and more than one heavy device in a beat
  (`config/ve/harmony.json`).
- **Captions.** Outfit, one family a frame, emphasis by weight and slant, colour from the ground behind.
