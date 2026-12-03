# Who writes the scripts: content-engine, or ghostwriter behind a switch

Read this at the start of the Scripts step (make-piece). Ruling (Krish, 2026-12-03): krishanraja/ghostwriter becomes
the writer and this step calls it; the switch-over happens only after one ghostwriter script passes every content-engine
gate and Krish approves it. Kept here, out of the core, because `.agents/skills/make-piece/SKILL.md` is at its byte cap.

## Read the switch first

`python3 -c "import json; print(json.load(open('config/ghostwriter.json'))['scripts_writer'])"`

- **`content-engine`** (the default, the switch off): this session writes the scripts, exactly as the Scripts step says.
  Nothing below applies, except the trial.
- **`ghostwriter`**: ghostwriter writes the words and this session runs everything after the writing, unchanged.

Only a pull request that quotes Krish's approval of the first ghostwriter script turns the switch to `ghostwriter`
(`switched_over` then records his words, the piece and the script's sha256). A session never turns it on to try it.

## When it is on: hand over, take back, gate as before

1. **Hand over three things per cut, nothing more**: the piece id, its signed narrative lock (the lock file whose
   signature is his, unchanged since he signed it) and the format, from `config/ghostwriter.json` `ghostwriter.formats`:
   the long cut is `mym_long_script`, the short cut `mym_short_script`, a feature `mym_feature`. With no signed lock,
   stop: ghostwriter refuses an unsigned lock and so does this step.
2. **ghostwriter writes** through its `mym-script` skill (in krishanraja/ghostwriter: attach the repository, then
   `npx tsx src/cli.ts resolve --format <format> --unit <piece id> --write`, the draft, then
   `npx tsx src/cli.ts gate <file> --format <format>`). Its gates are its own and never stand in for ours.
3. **Take the words back** into the dated drafts this step always uses (`docs/plans/<date>-draft-script.md`, the
   `-90s.md` beside it, and the feature file when there is one). From here the step is the one in SKILL.md, from 1b on,
   word for word: the spoken rules, the story check, the humour read, the teaching check (hannah-fry), the kill list and
   the copy lint, the three fresh readers, the tone floor, the voice score, `making.py scripts`, both read-backs, then
   his Approve scripts press and the Teleprompter send. A failed gate goes back to ghostwriter with the gate's own
   words; this session never quietly rewrites ghostwriter's lines and records them as ghostwriter's.
4. **Say who wrote it.** File each script with `source_ref` naming ghostwriter and its run, so the board and the script
   audit can tell a ghostwriter script from one this session wrote.

## What ghostwriter never does

It never writes to Teleprompter, the board, the piece's record or the making record, never presses Approve scripts, and
never sends anything. Those stay this step's and Krish's.

## The trial, while the switch is off

Only when Krish asks for the switch-over trial: one piece's script is asked of ghostwriter as above and run through every
gate here, filed beside this session's own as a candidate. If it passes every gate and Krish approves it in his own
typed words, the pull request that turns the switch on carries those words.
