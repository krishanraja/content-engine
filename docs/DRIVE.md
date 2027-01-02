# Google Drive: what lives where

Read this before you create, move, rename or tidy anything in Krish's Google
Drive.

**Folders are found by ID, never by path, wherever the API allows it.** Krish,
2026-10-24, after renaming and moving most of his folders left both home
computers looking for the Inbox at its old path for two days: "Isn't there a
better way of doing this than the path name? Folders get renamed all the time
and moved all the time. Surely, the whole point of having a Google Drive is
that there's a specific ID for a specific folder." Offered A (the engine reads
the Inbox from Google by its ID) or B (the machines find it by a marker file),
he answered "A.", then: "can we do a check of anywhere the control-center or
content-engine interacts with Google Drive and ensure it is bulletproof and
correct everywhere?"

So the engine reads the Video Engine Inbox from Google by its folder ID every
ten minutes (`api/library/recordings/drive-inbox.ts`, the `recordings_drive_inbox`
job), whatever the folder is called and wherever it sits. What still reads a
path does so only because it must: ffmpeg reading takes, the library sync
writing, archive filing and the runner's KeePass file all work through the
local `H:` mount, which has no IDs. Each of those paths has its folder's ID
beside it (`config/studio.json` `drive_ids`, and the table below), so a moved
folder is found again by its ID in one lookup. Drive for desktop does not show
a folder's ID on `H:`, so a home computer cannot check a path against its ID;
instead each pass checks every path it uses is there and reports a missing
folder, a stale setting or an unreachable Inbox to the engine, where the `runner_watch` job fails with the machine named
until it is fixed, so Control Center shows it. A clean-up session moved the
Studio's Inbox and the runner's KeePass file on 2026-10-04 and broke both
(walk log F63); that now fails loudly instead of quietly.

## The top of his Drive (Krish, 2026-10-24)

"Ventures is where everything now lives", in four parts: `Active Ventures`
(`1tu33N-waOHuxk_FK1sry0MHlw-iHf8NB`, every venture being worked on, one
folder each, kept up to date by the OS, Control Center and the AI harness
alongside krishanraja/filearchives), `Inspiration`
(`1AH8h5pBhkOhTzA4xA_5k0_1X8XDo9oLf`: `Content Inspo` and `Production Inspo`),
`Bugs & Issues` (`1i39_1K0KvJwNQt7AEfTI0pSwmdda6Iws`, what he notices on his
phone) and `_Archive`. Beside it at the top: `--ARCHIVE`, `Family Admin`,
`FamilyContentLibrary` and `KeePass` ("KeePass and FamilyContentLibrary are
immovable"), and `Inbox from My AI` (`1rQ7IXSFPYmYAmiv8FvMQzmPAnyytAx5S`),
where any AI session files something it cannot place ("just reinstate that in
the root folder then"); he files it from there. The record of this layout is
filearchives D-033; the Drive map other systems read is rebuilt from it by
krishanraja/hunter `drive-map --apply`, and Claude sessions' Drive guard
(control-center and hunter `.claude/hooks/drive_guard.py`) points at the
inbox. CURRENT and its 00_INBOX are gone.

Content ideas go in `Content Inspo` (`1FNztJOU82M8zb6IIbUAbvuI6Kr0pF5Hu`,
Ventures > Inspiration; Krish, 2026-10-24: "content ideas is" that folder).
The engine's inspiration scan reads every Google Doc there as inspiration.

## Where the publication's folders are

Two parents, both in the `krish@mindmake.co` Drive under `My Drive > Ventures
> Active Ventures` (folder `1tu33N-waOHuxk_FK1sry0MHlw-iHf8NB`, verified 2026-10-23):

- `makeyourmindup` (`1HHI0u24N3o3-yeprQzHdXVZtA7cNcKxh`), the publication as a
  venture of its own: the asset library and the Studio's `Video Engine`.
- `mind/make > 04_Content` (`1ELCdOmMGXWmLpuheEoAKA-_4jvYbmbn3`): sales
  material, one-off scripts, films.

Krish moved `makeyourmindup` up from `04_Content` to the ventures parent, with
`Video Engine` inside it, on 2026-10-07 ("the moves were made on purpose ...
update everything now"). Earlier notes called the parent `Active`; the current
Drive name and the mounted H: path are `Active Ventures`. The old path made the
library sync fail until the 2026-10-23 correction.
The map is also kept in Drive as `READ ME FIRST - what goes where.txt` at the
top of `04_Content`; change both together.

Set out on 2026-10-06 (Krish: "All sales materials will go in the sales
materials folder", "I want you to create individual video scripts in this
folder", and the film folders "could be better organized... make sure the whole
system knows about the folder structure and where stuff's supposed to go").

## Read by the engine and the home computers

The engine reads the Inbox by its ID, so renaming or moving it, or anything
above it, no longer stops recordings reaching the engine. The home computers
still reach these folders through `H:` paths; renaming or moving one (or
`Ventures`, `Active Ventures`, `makeyourmindup`, `1 Brand kit (permanent)` above them)
makes their pass fail loudly in Control Center until `runtime` in
`config/studio.json` is updated to the new path. The IDs do not change on a
move or a rename. Never set `MINDMAKE_*_ROOT` or `MINDMAKE_MEDIA_INBOX` on a
home computer: `config/studio.json` rules, and a stale setting is reported.

| Folder (Drive ID) | Who reads it | What goes in it |
|---|---|---|
| `makeyourmindup > Video Engine` (`1pr9C_HYefYy2YTudoD8jHsPz7wftVFMW`; `H:\My Drive\Ventures\Active Ventures\makeyourmindup\Video Engine`). Inside it: `Inbox` `1H-PWmcwLkKCPHShBL6SYzsLzEbpa6795` (read by ID by the engine), `Archive` `1h8Ia7iUCEXK8u2iqep4YhLPWC0-WNnjJ` | the engine (the Inbox, by ID), the Studio runner on both home computers (`MINDMAKE_DRIVE_ROOT`, `config/studio.json`, `packages/core/src/paths.ts`, `docs/OPERATIONS.md`) | `Inbox`: new recordings, and only there: one file per cut, at the top (the upload lane never reads a subfolder), never music (the lane would send audio as a recording). `Archive`: finished videos and their thumbnails, one folder per piece named by date, subject and where to post it (the Studio and `scripts/quick-edit` file them). It must exist: `archive.py` and `make.py --archive` stop without it. Its ID was verified in live Drive on 24 October (`config/studio.json` `drive_ids.archive_root`). If it is missing, Krish creates it; an agent never does. Never add anything else to the root. (Its old `Inspiration` folder is gone: Krish moved the reference clips to `Ventures > Inspiration > Production Inspo` on 2026-10-24.) |
| `Ventures > Inspiration` (`1AH8h5pBhkOhTzA4xA_5k0_1X8XDo9oLf`). Inside it: `Production Inspo` `1QxrzxISYFXq0er0DG0XSapm7qhvuRmh-` (`H:\My Drive\Ventures\Inspiration\Production Inspo`) and `Content Inspo` `1FNztJOU82M8zb6IIbUAbvuI6Kr0pF5Hu` (was `Cold Ideas & Inspo`; holds the `What I like` sheet) | the style references (`scripts/quick-edit/references.py`, `config/style-references.json`), the Drive inspiration scan (`cleo_inspiration_folder_id`, Content Inspo by ID), the taste ledger (krishanraja/taste-engine), content-watcher on the home computers, and its cloud backup through `POST /api/watch/upload` (`.github/workflows/watch-cloud.yml`) | Krish, 2026-10-24: "one for the content I like ... and one for production quality I like". `Production Inspo`: videos he likes the production of (style references; studied, never published). `Content Inspo`: posts, screenshots and research he likes the content of. content-watcher adds pasted links' media to one or the other and never deletes or overwrites. |
| `makeyourmindup > 1 Brand kit (permanent) > Music` (`H:\My Drive\Ventures\Active Ventures\makeyourmindup\1 Brand kit (permanent)\Music`, Drive folder `1oHyJ9A5et5_uKW7QTq1VHX0NuGwwQVri`; `00_Brand-Assets > 07_Music` until 11 November 2026, when Krish asked for one brand folder) | `scripts/quick-edit` on both home computers (`MINDMAKE_MUSIC_ROOT`, `runtime.music_root` in `config/studio.json`, `root_default_windows` in `config/music-library.json`). Krish, 2026-10-12: "thats where it will live and the video runners need to know this" | Licensed music tracks, each with its licence certificate beside it. A track is used only once it is in the ledger `config/music-library.json` and approved by Krish; nothing browses the folder for audio. Its one subfolder, `sfx`, holds the sound effects Krish approved, one file each (`sfx/<id>.<ext>`, named in `config/sfx-approved.json` with its sha256): the sign-off apply job files each through the library on his Approve, and the library sync writes it here. Audio is never committed. |
| `Heartside > 03b_Social-Schedule`, named `05_Social-Library` until Krish renamed it on 2026-11-09 (`1AHZLgwj1nHemNJeP56fQU6iTpgIEALzZ`, found by that ID; fallback path `H:\My Drive\Ventures\Active Ventures\Heartside\03b_Social-Schedule`, in `config/heartside-library.json`, not `studio.json`) | the library sync on the home computer (`MINDMAKE_HEARTSIDE_LIBRARY_ROOT` overrides it on one machine); Codex, which posts from it | Heartside's social library (Krish, 2026-11-03: "Why don't you duplicate that Python script for Heartside then? We're going to need to do a lot more of this type of stuff moving forward"). The sync writes only under `Posts`, one folder per post id (`Posts/F01`). Beside it, the growth engine's Codex README, posting strategy and schedule Sheets, which the sync never touches. Found by ID (Krish, 2026-11-09: "ideally ID so if folders move it doesnt matter"): the engine reads the folder by its ID as its owner (`GOOGLE_DRIVE_OWNER`, read only), walks its parents up to My Drive, and returns the path on the Heartside `GET /api/library/pending` answer (`folder`, `api/library/_heartsideFolder.ts`); the sync maps `My Drive/...` onto the drive that holds My Drive (`Resolve-HeartsideRoot`). A rename or a move needs no change here. A folder deleted or in the bin stops the Heartside pass with `heartside_library_gone` or `heartside_library_trashed`; a found folder not yet on the H: drive stops it with `heartside_library_root_missing`. No folder is ever made. When Google cannot be asked, the configured path is used. If the folder is replaced by a new one, its ID goes in `drive_id` and `HEARTSIDE_LIBRARY_FOLDER_ID` (a test keeps them equal). |
| `makeyourmindup` (`1HHI0u24N3o3-yeprQzHdXVZtA7cNcKxh`; `H:\My Drive\Ventures\Active Ventures\makeyourmindup`). Inside it: `3 Posts` `17KdbFrZXKmGXkCaMpmntRD9rrAhnWkcT`, `1 Brand kit (permanent) > Music` `1oHyJ9A5et5_uKW7QTq1VHX0NuGwwQVri`, `6 Research library` `12FKoQhLlUkzwJDKYao95YIY_H_HQupS6` (the engine's mirror, below) | the library sync on the home computer that files each post's assets (`MINDMAKE_LIBRARY_ROOT`, `runtime.library_root`), and the recordings upload on both, which reads `Video Engine > Inbox` | `1 Brand kit (permanent)` (its `Channel art` inside it) and `3 Posts` with one folder per post; the sync writes only under these two. Also `Video Engine` and `Video Engine brief and architecture (reference only)`. `00_Brand-Assets` is gone (archived 11 November 2026, below). Its own `READ ME FIRST.txt` describes the inside. |

### Every runtime folder by its ID, on the home computers (14 Nov)

On 11 Nov a rename above the library and music roots broke both home computers, which found them by the paths in
`config/studio.json` `runtime.*`. Since 14 Nov the library sync asks the engine once a pass where every folder in
`drive_ids` is now (`GET /api/library/pending?folders=1`, `api/library/_runtimeFolders.ts`, the same walk as
Heartside's, `_driveFolder.ts`), uses the found `library_root` ahead of the configured path (`Resolve-LibraryRoot`;
`library_root_gone` or `library_root_trashed` stops the pass with no fallback), and writes them all to
`%LOCALAPPDATA%\makeyourmindup\drive-paths.json` (`Write-DrivePaths`). Music reads it before its configured path
(`scripts/drive_paths.py`, `music.py`, `velib/sfx.py`); krish-clone, content-watcher and filearchives read the same
file. Shape: `{"schema_version": 1, "written_at", "written_by": "library-sync", "folders": [{"name", "id", "state",
"path", "drive_path", "reason"}]}`; a reader takes only `state: "found"`, whose `path` is a folder that is there on
that computer (`not_on_this_machine`, `gone` and `unknown` are reported, never used). The file is written only from an
engine answer, so a pass that could not ask keeps the last good one. `runtime.*` stays the fallback.

## The brand kit (Krish, 2026-11-11)

Krish: "We need a canonical Brand Kit for maximum consistency. Then ... the engine needs to know where to go to get whatever it needs at any time."

There is one brand kit: `makeyourmindup > 1 Brand kit (permanent)` (`1kOCNq1F-MD3u2SGvF8hoqUKo4DPnyuNi`). The brand kit is the News Bill kit since 28 December 2026, built by makeyourmindup `scripts/brand-kit-v5/build.py`. Every logo, colour, font, profile image, photo, sting and character pose comes from there, music included, never from `_Archive`. Krish, 2026-11-26: "collapse those two folders in to one new one and start afresh - you just need to make triple sure that everywhere that references anything in those folders are relinked". So `2 Channel art (permanent)` is retired: channel art is `1 Brand kit (permanent) > Channel art`, and the engine, the post pack and the library sync refuse the old top folder (`config/library-paths.cases.json`). Its index is `00 START HERE.md` at the top of the kit. The kit is built in krishanraja/makeyourmindup (`scripts/brand-kit-v5/build.py`, `brand-kit/makeyourmindup-brand-kit.zip`) from this repository's v5 marks and fonts, and `scripts/library-sync.ps1` unpacks it into Drive; where the kit and that repository disagree, the repository wins.

| Inside the kit | ID | Read by |
|---|---|---|
| `00 START HERE.md` (the index), `README.md`, `brand-book.pdf`, `logos`, `icons`, `fonts`, `colours`, `web`, `Substack`, `Email signature`, `Channel art` (older look) | see the index | unpacked from the makeyourmindup kit zip by `scripts/library-sync.ps1`; `config/ve/fonts.json` reads `fonts` by path (DM Mono since v5) |
| `Channel art` | see the index | every profile image and the exact profile copy; uploaded to the profiles by hand or a browser session, never by code |
| `Intro sting` | `1qnaJkMPLKYoXVqVHEeRMfqn3kGQMWpH6` | `config/intro-sting.json` (by path): retired as an opening (12 Nov) and as the series close (Ruling, Krish, 2026-11-26: "1 agreed"); every video now ends on the plain v5 outro card. The folder is now unused by any new cut and may move to `_Archive > 2026-11-26 v4 brand (retired, do not use)` (`17UTQnHNyaKzuhN-Mc8aEgOljiHsa9VtM`); only a re-render of a series cut dated 23 to 25 Nov still fetches its clip by this path, so move it after those cuts are final, and update `config/intro-sting.json` `clips` if it moves. |
| `character/krish` | `1D2MfX8-dAftGxILc_uzssCI6-sjElsJa` | `config/ve/character.json` (by path) |
| `Music` | `1oHyJ9A5et5_uKW7QTq1VHX0NuGwwQVri` | The one home for licensed music and sound (`runtime.music_root`, `config/music-library.json`; approved sound effects in `sfx`, `config/sfx-approved.json`). Four on the Funky Flour and NO CURVES alternate week by week under every series video; the rest go behind carousels (Krish, 2026-11-26). |
| `Photos` | `1L3tRgeGr4KgmqG2gHF5uQTzOartQpY7V` | headshots and likeness references (`scripts/post-pack/photos.py`); private, never posted as files |
| `Style references` | `1J4cWCWaAtdUMEEsUs27pdWm3H50jGSPC` | A mirror of `Production Inspo` (`references.py`). Never file a clip here by hand, never publish one. |

Archived on 26 November 2026, into `makeyourmindup > _Archive > 2026-11-26 v4 brand (retired, do not use)`, and never to be read for current brand: the v1.5 `guidelines`, `logos`, `colours`, `tokens`, `fonts` (with IBM Plex Mono), `photography` (the felt robot), `artwork`, `templates`, `06_Claude-Design-System`, the old index files, and all of `2 Channel art (permanent)` (the October profile set, splashes avatar, day highlights and watermark). Moving kept every file's Drive ID.

Moved out on 11 November 2026, and never to be read for current brand: `00_Brand-Assets` itself (its `07_Music` held the same six tracks as `Music`, byte for byte), the old copy of kit v1.5, the old channel art and launch exports, `CANVA-SOURCES.md`, `START-HERE.txt` and `Video formats (frozen 28 Oct 2026)`. They went into `_Archive > PREVIOUS VERSIONS - archive, not current, do not use > 2026-11-11 brand kit cleanup` (`1rBsiOrLfT_VZBy8oVb8uuwI9603TUcAO`), and that folder is now in Drive's trash (seen trashed 26 Nov 2026), so none of it is in `_Archive` any more. The current brand kit is `1 Brand kit (permanent)` (`1kOCNq1F-MD3u2SGvF8hoqUKo4DPnyuNi`). The Canva kit is `kAHZOJ-K6I8` (growth's `social/brand/kit.json`).

The runner's KeePass file, elsewhere on the H: drive (likely `My Drive > KeePass`, folder `1CaLXl0TuFtZElxnAjItEw9pzRm1Si05X`, not confirmed on a machine), is bound by path too: KeePass opens a file, not a Drive ID.

## The research library (Ruling, Krish, 2026-11-11)

Krish, 2026-11-11: "I also want to have a specific folder in Drive where all of the research from every post goes.
Sometimes it's done invisibly by a session and held in scratch ... or I send it through in a Markdown file. Either way
the underlying research that we do for each piece is quite deep and should be kept in a library because one of the most
important prospects that we have over time is connecting the dots on historical data."

`makeyourmindup > 6 Research library` (`12FKoQhLlUkzwJDKYao95YIY_H_HQupS6`) holds a readable copy of every piece's
research. It is a mirror, never a second record: the record is the engine's piece materials store
(`docs/PUBLISH_BOARDS.md`, "Sessions and materials"), which keeps every research document by its sha256, every version,
and never deletes one. Research is not brand, so it never goes in `1 Brand kit (permanent)`; it is not ready to post,
so it never goes in `3 Posts`.

**Who may read what (Ruling, Krish, 2027-01-02).** CTRL, mind/make and Make Your Mind Up "are all part of one venture and
knowledge should be treated as such. What each one does with it is very different though." So the store keeps one pool for
the three, and each keeps its own engine, voice and use of it. Every document carries one label, `sharing`:

| Label | Who finds and reads it |
|---|---|
| `shared` | every venture |
| `group` | the knowledge group it lives in, and nobody else. A document filed with no label gets this one. |
| `private` | Krish, on his own sign-in. No search, no read by another project, no count, no Drive copy, no vector, no working set, no prompt and no idea sheet holds it, wherever else the same words are filed. Only a named person's relabelling lifts it (`research_relabel`). |

CTRL, mind/make and Make Your Mind Up are one group, `mindmake_group`. Every other venture is a group of its own, and so is
the book. Which venture or shelf is in which group is kept in the database alone: the table `knowledge_group_members` names
a venture's group, and a venture it does not name is a group of its own. A shelf is in its venture's group unless its row
names another (`research_shelves.knowledge_group`, as the book's does; migration
`20270104090000_research_knowledge_groups.sql`, applied only by Krish's say-so). A shelf or a venture that is switched off
asks for nothing, and its documents stay with the same readers, in a search and in a read by id alike.

A reader says who it is with `asker=<venture>` or `asker_shelf=<slug>`, on `find` and on a read by id, and the answer repeats
it. `asker=none` is a reader that speaks for no venture, and it gets what is shared and nothing else. A caller that asks as
another venture adds its own, `asked_from=<venture>`: when the two are in different groups the answer is 403 `other_group`,
so CTRL, mind/make and Make Your Mind Up may speak for each other and nobody else may. What a reader may not have answers
404, as if it were not there, and a search that could not run answers 503, never an empty list. The name is the caller's own
word, so this keeps Krish's own sessions to the right material; it is not a lock against someone who holds the engine key.

Private is decided by the words, not by the copy. A text, a link or a file marked private in one place is private in every
place it is filed, so it joins no piece's working set, and an entry already on one is left out of whatever reads it: the
piece's materials, the board, the fact gate and every writer (`apps/control-plane/api/_workingSet.ts`, the one reader). On
the engine key no answer carries its title or note, not even the answer to a write that files it again, and it cannot be
archived. The words read from a Drive link take the label the link has in the store. A cut copy is other words, so a text
over the 400,000 characters a working set takes is refused there (413 `material_too_large`) and never cut. When the labels
cannot be read, a writer stops before it calls a model, and the piece stays as it was.

Labels narrow by themselves and never widen by themselves. A newer version filed as `group` or `private` puts that label on
the older versions too, and only a named person's relabelling widens a document. The same words filed again are one document:
the second filing fills the Drive file, the author's date and the address where the first left them out, never takes a wider
label, always takes `private`, and its answer names in `not_taken` what it sent and the document did not take. This
repository is public: another project's `group` document, such as one of CTRL's or mind/make's, may inform work here and is
never copied into a file, a commit, a log or a test. The weekly deposit in the vault, which is private, keeps every text, the private ones
too, each with its label, its shelf and its venture (`api/research-library/export.ts`).

**Ventures' own shelves (I-30; Ruling, Krish, 2026-11-14).** Research another venture paid for (mind/make, Heartside,
Legibility, Full Time and the rest of `venture_registry`'s active slugs) goes in the same store on that venture's own
shelf, scope `venture:<slug>` (`add_piece_material` or `POST /api/content-ideas/store?op=text` with `venture`), or on one of
the registered shelves below. The shelf says where a document lives; its label says who may read it. It is
never copied into this library: the mirror keeps to Make Your Mind Up and skips every `venture:` scope. The door refuses
`publication` (its research sits on its pieces and days), an unknown or inactive slug, and a text holding a key, an email
address or a phone number. `scripts/recover_research.py` files a recovered document naming exactly one other venture on
its shelf.

**The book's shelf (Rulings, Krish, 2026-12-03).** The book krishanraja/ghostwriter writes is Make Your Mind Up's, the
one ruled exception to its no-name rule, in its own section, and a knowledge group of its own; its research has no
piece, so it goes on a registered research shelf apart from any venture: scope `shelf:book` (`POST /api/content-ideas/store?op=text` with `shelf: 'book'`,
searched with `GET /api/research-library/find?asker_shelf=book`, which adds what is shared, or `shelf=book` for the shelf
alone). The registry is the `research_shelves` table, one row per shelf with the repository that owns it: `book`, `ctrl`, `mindmake`, and, with the migration above, `pitch_decks` (pitch decks
and org charts) and `general` (research that belongs to no one project). Same door and refusals as a venture shelf, never
copied into this library.

| Inside the library | Found by | What it holds |
|---|---|---|
| `00 Index`, a Google Sheet | its ID, `1UejePwOc_6abqX1A3TrKXDZxej4C1OOvwVM3K3C29lo` | One row per document copied in: week, day, piece, series, kind, title, date added, Drive link, sha256, version, who added it, piece id and material id. One row per material: the sweep adds a row for each new copy and removes any later row for a material already listed. |
| One folder per week, named by its Monday (`2026-11-16`) | its `ce_week` property | The week's pieces and days. |
| Inside a week: one folder per piece (`Mon 16 Nov follow.the.money - Oracle files to sell $20B ... (8287846b)`), one per day with no piece yet (`Tue 17 Nov (no piece yet)`), and `Whole week` for the week's own research (the Sunday ideas sources) | its `ce_slot` property | Each research document as `<date added> <title>` (just `<title>` when the title already starts with a date, such as a recovered file's day; until 12 Nov 2026 those copies got the date added in front as well, and copies already made keep their names), the exact bytes the store holds, and `Sources` (its `ce_sources` property), the verbatim source excerpts the fact gate reads. |

**What is copied.** Every material on a piece, a day or a week whose kind is `research`, `corpus`, `note` or `paste` (a
paste is a verbatim source excerpt, filed in `Sources`), or whose role is `research`, `sources`, `corpus` or `notes`:
texts and files alike, never a link (a link's page is its own source) and never an archived material. A piece with no
date sits in the week its first research was filed. Each copy is the store's own bytes, so the file's sha256 in Drive
equals the store's, and its Drive description names the piece, the material, its version and sha256 and links the live
Publish Board at that week and day. A piece with no date links the board itself and says it has no day on it yet: its
folder's week is only the week its research was filed. Until 12 Nov 2026 such a copy linked that week (the week of 9
Nov for most of the 11 Nov backfill), where the piece is not; descriptions already in Drive are never rewritten.

**When.** The write that files it copies it at once and says so in its answer (`library`): `POST
/api/content-ideas/store` from the board, Control Centre's connector, `board_session.py` or a backfill. Everything else
(the working set's trigger, an import, a copy that failed) is copied by the sweep, `research_library_mirror`
(`/api/research-library/sweep`, hourly, in the run ledger), which leaves a material younger than ten minutes to the
write that filed it. Neither copies a private document. Both are idempotent by the material: a copy already in Drive,
binned ones too, is never made again,
and a row already in the index is never added again. A copy that fails loses nothing: the store still holds it and the
next sweep copies it.

**One writer at a time.** Five sweeps run by hand on 11 Nov overlapped, each read Drive and the index before the others
wrote, and together they made 118 extra copies and 250 extra index rows. Krish, 2026-11-11: "Yes bin": the 118 extra
copies are in the bin, and the sweep removes the extra rows (below). Every writer now holds the one lease, `research_library_mirror` in `engine_leases`
(migration `20261127100000_engine_leases.sql`), while it reads and writes: a second sweep, by hand or on the hour,
answers `skipped: already_running` with when the lease runs out and writes nothing (the run ledger records it as
skipped), and the write that filed a material waits up to ten seconds for it, then leaves the copy to the next sweep.
Inside the lease, each copy is looked for once more by its `ce_material` property right before it is made, and the
index's Material id column is read once more right before rows are added. Without the lease (the migration not
applied, the database down) a run writes nothing and fails.

**One row per material (Ruling, Krish, 2026-11-11).** The sweep keeps the index tidy by itself. Inside the lease, after
reading the index, it reads the whole sheet and removes every row whose Material id an earlier row already holds, in one
Sheets batchUpdate, bottom row first, so the first row of each material stays where it was. When that first row links a
copy that is in the bin or gone and a later row links the material's live copy, the same batchUpdate first puts the live
link on the first row. It never touches the header, a row whose Material id appears once, or a row with no material id.
It removes nothing, and fails the run so Control Center shows it, when the read looks short or malformed: a read that
does not start at the header, a header that is not the columns above, fewer rows than the materials the Material id
column listed a moment before, or a different set of materials. The run ledger counts what it removed as
`index_deduped` and the links it put right as `index_repaired`. The write that files one material never tidies; the
sweep does, within the hour.

**Found before it is paid for (I-16, 14 Nov).** Before a session pays for a web search, an Apify run or a research call,
it asks what the store already holds: `GET /api/research-library/find?q=<words>[&limit=1..50]` on the engine key, read
only. The database function `research_find` (migration `20261202090000_research_find.sql`) searches the same materials
this library mirrors (the newest version of each research, corpus, note or paste text, never an archived one) by English
full text over the title and the first 200,000 characters, and answers each hit's piece, week, day, kind, version,
sha256, rank and a short snippet; the full text is read by its material id. A file kept in the bucket (a PDF, a
screenshot) is not searched. Filters (OPEN-ITEMS D3, 14 Nov): `since=<YYYY-MM-DD>`, `kinds=research,corpus,note,paste`,
`fresh=1` (added in the last 90 days) or `fresh=0`, and `venture=<slug>` for one venture's own shelf (I-30; absent
or `publication` is Make Your Mind Up's). Each hit says `fresh`; the answer says what it searched and `shelf_size`, so an
empty shelf reads differently from no match (migration `20261203100000_research_find_filters.sql`).

Those search one shelf. `asker=<venture>` or `asker_shelf=<slug>` in their place searches, in one call, everything that asker
may read: its own, its group's and what is shared anywhere. The answer repeats the asker with its group and counts what was
searched (`searched.own`, `.group`, `.shared`). Each hit says whose it is to the asker (`relation`: `own`, `group` or
`shared`), its label, where it lives (`home_label`), its source (`url`, `source_ref`, `drive_file_id`) and the date its
author gave it (`original_date`). An asker nobody knows answers 404. `only_shelf=<slug>` beside an asker keeps the answer to
that shelf, cut before the limit is counted. It opens nothing the asker may not read, `searched` still counts everything the
asker may be given, the answer repeats `only_shelf`, and a shelf nobody knows is 404 `unknown_shelf`. `asker=none` and
`asked_from` work here as they do on a read ("Who may read what", above).

**Whole documents, in chunks (3 Dec).** Full text reaches only a document's first 200,000 characters, so the hourly sweep
also cuts every research text, first character to last, into overlapping chunks of about 6,000 characters and embeds
each with Titan V2 on Control Center's fleet model route (`api/_researchChunks.ts`, `api/_fleet.ts`; at most 64 chunks a
run, newest research first, stopped by the engine's daily cap there). The vectors go to `material_text_chunks`, keyed by
the text's sha256, with where each chunk starts and ends and never a copy of its words (migration
`20261231090000_material_text_chunks.sql`, applied 3 December). Each run reads only the newest twelve texts, so on 31
December 1,052 of the 1,218 research documents had no vector. With `RESEARCH_CHUNKS_BACKFILL=on` (off until Krish turns
it on, and it needs the migration below) a run asks the database what is still to embed and moves on to the older ones.
A run also stops at twelve texts, so what is waiting takes about 120 runs, or five days.

**One question over every document (31 Dec).** `GET /api/research-library/ask?q=<question>` on the engine key answers the
passages that best match, from every research text on one shelf, each with its document, its place and its words. It
searches by words, first character to last (`find` stops at 200,000), so it is free and reaches a document with no vector.
What it can reach: on 31 December the library held 1,331 research records, of which 1,218 (92%) are text and are searched
by words, and 113 (8%) are files or links and are not. The search by meaning reaches only the 166 (12%) that have a
vector. `limit` is 1 to 20; `venture=<slug>` or `shelf=<slug>` searches that shelf alone, as `find` does; any field a
method does not act on is refused with a 400. `POST` the same address with `{ "question": "...", "shelf": "book" }` for one
answer. It is made only of whole sentences from those passages, at most eight, each exactly as its document has it, with the sentence before
and the one after, the document's title, the day it was filed here, a link to the stored document and, when one is on file,
the page it was copied from. A model chooses the sentences by id and writes no word of the answer: an id that was not sent
to it is dropped, and anything else in its reply is not read (`api/_researchAnswer.ts`). With none chosen it says `answered: false` and why.
The search looks at up to 20 matches and passes over those with nothing to quote, such as a stored JSON record, until it has
the number asked for; `passed_over` counts them. On 239 documents drawn from the live library on 31 December, 83% of the
characters were in pieces too long to read before this. Of the text that is not stored data, 16% still is.
Each passage in that reply has `not_read`: `too_long` when the model could not be sent it, `part_too_long` when a part of it
was left out, `no_room` when the read was full (it takes about 40,000 characters), and null when all of it fits
in a read. The marks are worked out before anything is sent, so null does not say that a model read the passage: with
`why: answers_switched_off` nothing was sent, and when the model call was refused or failed `why` holds that error. `why`
also keeps three cases apart: `nothing_found` (no passage at all), `passages_too_long_to_read` (passages were found and none could
be read) and `not_in_the_part_read` (the model says no sentence it was sent answers it, and some of what was found was not read).
Every answer carries a note that these are the sources' words, that a model chose them, and that a source can be wrong. Nothing
checks that a sentence answers the question, so read it with its neighbours. A document that is itself a research note
gives the note's words, not those of the pages behind it.
Sentences are cut by `api/_sentences.ts`, which keeps the larger piece in any doubt (abbreviations, figures, quotations,
brackets, short lists, the number in "Item 1." or "Note 3."), so a piece can hold several sentences. A list or table past 600 characters is cut between its items, and each item
comes with `under`, the line it stands under (for a table, the header row too): read them together, because an item under
"These are false:" says the opposite of its own words. A fenced block of code or data stays whole.
It knows an abbreviation from a list, or by its form (no vowel, a stop inside it, or at most three letters with a capital), so
it can still cut after another one. It can also cut after the number when the word for a part is shortened
or not on its list, as in "Fig. 2.", "Sec. 3." or "Clause 4.", so the number and its title become two pieces. A piece over
6,000 characters is left out whole: on the 424 public pages of the check below that is 87 of 36,489 pieces, with 25% of the characters, most of them in one data file.
The answer's two model calls (one embedding, one read) and `meaning=1` on the search wait on `RESEARCH_ASK=on`,
which Krish turned on, with `RESEARCH_CHUNKS_BACKFILL`, on 31 December 2026. The search is in migration
`20270103090000_research_passages.sql`, applied the same day. To question a new document, file its text first with `add_piece_material`; it
is searched by words at once. A PDF or Word file kept in the bucket is not searched, because nothing takes its text out.

**A record for the Observatory (Ruling, Krish, 2027-01-02: "Yes to all the models.").** The AI Observatory counts a research
document into its evidence only when the document ends in a `research-record/1` block: its question and answer, and its
sources, claims, figures, names and dates, each with a quote. Most of the library has none. `research_records`
(`/api/research-library/records`, hourly, in the run ledger) has the cheapest model on Control Center's fleet route read one
document at a time and keeps what survives the checks in the `research_records` table. No filed document is changed.

- **Which documents.** The newest version of a text filed as research, corpus or a paste, on a piece, a day or a week, or
  labelled `shared` wherever it is. Never a `private` text. Never Krish's own writing (his notes, scripts, plans and
  talks), which is known by the kind and role it is filed under: a document is left out when its words are filed that way
  anywhere, or when any version of it ever was. Never the pitch decks that plain code describes (`bi-deck:`). Not a text
  under 1,500 characters, one with no web address or one that has a block already. The database chooses, one document at a
  time (`research_records_next`), so a label changed a moment ago holds.
- **What is kept.** Only what the document says in its own words. Plain code checks it (`api/_researchRecord.ts`, with
  `api/_researchWords.ts` for the words and `api/_researchRelations.ts` for who stands in what relationship to whom).
  - *Quotes.* A quote is in the document word for word, three to 40 words, in one sentence or two. What is stored is the
    whole sentence that it stands in, because half a sentence can say what the whole does not.
  - *Sentences.* A claim, an event, the answer to a cause and a piece of counter-evidence is a sentence of its own quote, or
    a whole clause of one, word for word. The answer, a counter and a thing to watch is held to the document the same way.
    Brackets and an aside between commas may be left out. Words that deny, doubt, plan or end a thing, or say whose word it
    is, may not. A sentence that opens with "it" or "the company" does not say whom it is about and is left out.
  - *Figures.* A figure has the value, sign, scale, currency and percent sign of its quote. It belongs to the name that
    stands nearest before it and to the measure that stands beside it, and every word beside it is in its metric or its
    unit. A level that was reached is never told as a change, nor a change as a level. A limit ("less than $5 billion") is
    no figure, and one that is only expected is never `observed`.
  - *Dates.* A claim or a figure is of the date that its own quote gives for it. The document is asked only when the quote
    names no date.
  - *Relationships and roles.* They are kept in the forms whose direction is known, such as "A, a subsidiary of B" or "A was
    bought by B", and never when the quote says that it is over, blocked, wanted or doubted.
  - *Labels.* A web address is one the document gives, whole. A theme is on the Observatory's list, and a sector is on the
    short list in `api/_researchRecord.ts`.

  What fails, or can be read two ways, is left out and counted in `dropped`, by reason and never by its words. The
  document's title stands in for a question that is left out, and the first claim for an answer. With no source or no claim
  left the document is `refused` and not read again.
- **What the checks cannot prove.** A document can be wrong, and a sentence can lean on the one before it. So the quote of
  each kept claim (`c1`), figure (`n1`), event (`e1`) and relationship (`r1`) stands in the `quotes` column, for the person
  who reads the trial. That column is never served.
- **Long documents** are read in parts of at most 60,000 characters, eight at most; `chars_read` says how much was read. A
  document of which a part got no answer stays `failed` and is read again on a later day. Only its third try settles for the
  parts that came.
- **What holds the spending.** The switch is the one row of `research_record_settings`: `off` as shipped, `trial` for ten
  reads in all, or `on`. It is read again before each document, so turning it off holds from the next one. Then at most 15 new and 25 older documents a day, $1.50 a month for new ones and $7 in all for the
  older ones. The older ones also wait whenever every project together has reached an even pace to the shared $18 a month.
  A full share is left for today and for each day after it, and one more in hand for a heavy day. The trial does not wait
  for that pace. A refusal by this engine's daily allowance or by the shared limit
  ends the run. A document is tried at most three times, each on its own day, and three bad answers running end a run.
- **Trying again.** A change to the prompt gets a new `PROMPT_VERSION`. Until `serve` has been true once, what another
  version wrote counts as unread and a trial counts ten reads of the version in use, so a poor trial can be put right and
  run again. The amounts count everything ever paid, whatever its version. The record already paid for stays on its row
  until the new reading has an outcome, and a reading that a limit refuses puts the row back as it was. `first_served_at` is set by itself the first time
  `serve` is true, and from then on every row stays as it is.
- **Dates.** `researched_at` is the document's own date, or the day it was filed. A later version never says an earlier
  moment than is already recorded for the document, or the Observatory would leave it unread.
- **Who serves it.** Control Center's evidence reader appends the record to the document it sends. It reads
  `research_records_for(hashes)`, which answers the block ready to append, and nothing until `serve` is true. The document's
  id, version and dates stay as they are, and the hash and length it sends are those of the text with its block. So the
  Observatory sees a document it has already counted with new words: its daily read takes a document filed since the last
  one, and its Monday read of everything takes the rest.

The tables and functions are in migration `20270104100000_research_records.sql`, which needs
`20270104090000_research_knowledge_groups.sql` first and is applied only by Krish's say-so. Until then the hourly run fails
and says that the table is not there. `tests/control-plane/research-records.test.ts` and `tests/research-records-db.mjs` hold
all of this.

How often the right passage comes back is measured by `npx tsx scripts/eval/retrieval.ts` in `apps/control-plane`: 32
questions about public pages in this repository, no network and no model call. For the real library give it a file of
your own questions with `--live --set <file>`, and `--meaning` to measure the stored vectors too.

**How.** The engine writes as the owner of his Drive (`GOOGLE_DRIVE_OWNER`, the delegated `drive` scope, as the feedback
lane does). In Drive it adds week, piece, day and `Sources` folders inside the library and files inside them, and makes
one rename: the hourly sweep renames a piece's folder, by its ID, when the piece's title, date or series changed since
the folder was named, so the folder always reads as the piece does now (Ruling, Krish, 2026-11-17: "rename research
folders when titles change"; `renameFolder`, `pieceSlotName`). It renames only a folder still holding the name the
engine gave it (its `ce_named` property; a folder made before 17 Nov, a name of the engine's shape ending in the piece's
short id), so a name Krish gave a folder stays his. The folder stays in the week it was made in, and nothing else is
renamed, moved, overwritten or deleted there. In the index it adds rows, and its one other write is the tidy above.
Folders are found by their properties, never by name, so Krish may rename or move any folder inside the library. The library and its index are found by the IDs above
(`RESEARCH_LIBRARY_FOLDER_ID` and `RESEARCH_LIBRARY_INDEX_ID` in `apps/control-plane/api/_researchLibrary.ts`, and
`folder_id` and `index_id` in `config/research-library.json`, which a test holds equal; not in `config/studio.json`,
whose contents are bound into the media standard's hash).
If the library is gone or in the bin, the sweep fails loudly and makes nothing; Krish makes the folder, never an agent.

**The rule for every session (Ruling, Krish, 2026-11-11).** Research is never left in scratch or a chat. A session files
every research document on its piece as it writes it (`add_piece_material`, or `python3 scripts/post-pack/board_session.py
PIECE add FILE --kind research`), and when Krish sends a Markdown file, it files it on the piece first. The write-back
block every copied board prompt carries says so (`apps/control-plane/api/board/_writeBack.ts`), and so do the plan-week,
make-piece and produce-video skills; `tests/control-plane/research-library.test.ts` holds all four to it.

**Research from before the rule, left on a computer.** `python scripts/recover_research.py all`, run once on each home
computer from the content-engine checkout (outside Codex's sandbox), looks through that computer's scratch folders,
the files git does not hold yet in its checkouts, and its Claude Code and Codex transcripts, lists every document that
looks like Make Your Mind Up research in `.scratch/research-recovery/found.tsv` (yes or no, with why), and files each
yes through the store's own route, so the library copies it. It reads and adds only; a transcript is never filed whole,
anything holding a key is never filed, and the same bytes filed twice add nothing (`tests/recover_research_test.py`).

**Research from before the store.** What sessions wrote before 11 November lives in git history and in the database
(the fact ledgers, deep dives and Teardown investigations on `content_ideas`). It reaches the library the same way as
anything new: filed into the store through the store's own route (source `backfill` or `repo`), never copied into
Drive by hand.

## Safe to tidy

| Folder | Drive id | What goes in it |
|---|---|---|
| `Sales Materials` | `1ylvMi9fn6hB5TNPDISGxXS7oQ-zHR61R` | Anything used to sell: decks, one-pagers, proposals, case studies, outreach templates. Krish drops things here. Never delete or overwrite; a new version sits beside the old with the date first in its name. `Email signature` (`1EQKpvfv1Z8mSZjzJ8o3mw2BkH8PCW7eU`) holds Krish's signature HTML and how to install it; its banner is served from makeyourmindup.ai (makeyourmindup `apps/cover/substack-kit/email-signature/`). |
| `One Off Content Ideas` | `1BWvWnv7hoE7Mv4IGt0m4EFo2wBf1MkbY`: gone (not found 2026-10-24). Content ideas now go in `Content Inspo` (above) | Ready-to-record video scripts for the main channel, outside the three subchannels: durable, practical AI tips (building your AI brain, levelling yourself up, ways of thinking about AI). One Google Doc per script, numbered, plus `00 Index`. Their Markdown source and the research behind them are in `docs/one-offs/`. |
| `Films` | `1ytn_PH3wpnENsRiZTzyjoSj5uQpXJM5t` | Finished brand films, not channel posts: `1 Mindmake website films (delivered 2026-08-28)`, `2 Division films`, `3 Agent films`, `4 AI-enabled business films (2026-08-29)`. A new film set is the next number. |
| `makeyourmindup > Video Engine brief and architecture (reference only)` | `1zjVcPcXWLevgdWJcyWU3TNDTbIebV-OV`: in Drive's trash (seen trashed 26 Nov 2026) | Was the Studio's original brief and architecture, logos and voice briefs. Reading material only; nothing reads it automatically, and nothing new goes in it. |

The first three are in `04_Content` (`1ELCdOmMGXWmLpuheEoAKA-_4jvYbmbn3`).

## Where a new thing goes

- A raw recording: the top of `makeyourmindup > Video Engine > Inbox`, one file per cut, any name. This is the one way a take comes back: Krish reads his scripts in teleprompter.com, which holds scripts only (Descript, set up for takes on 12 October, was retired the same day: "Descript is permanently gone"). It reaches the engine within about ten minutes, from whichever home computer is on, and that machine then places it on its piece and cut by itself (`scripts/post-pack/recording_match.py`, run by the recordings upload), asking Krish on the board only when it is unsure. `python scripts/post-pack/recording.py get NAME` fetches it, or `get "recordings/<sha256>.<ext>"` once it is on a piece. Nothing in the Inbox is moved or renamed by any of it.
- A licensed music track: `makeyourmindup > 1 Brand kit (permanent) > Music` (no subfolder). Then a session on a home computer adds it to the ledger with `scripts/quick-edit/music.py add`. Never the Inbox. Ruling (Krish, 2026-11-04): a track Krish puts in the music folder (then `07_Music`) is licensed and approved; never ask him about its licence or approval ("They all have licensing. Never ask these questions ever again."). Series pieces: Four on the Funky Flour and NO CURVES alternate week by week. Every other approved track goes behind carousels (Krish, 2026-11-26). The ledger is `config/music-library.json`.
- A sound effect Krish approved on his board's Sound effects card: `makeyourmindup > 1 Brand kit (permanent) > Music > sfx`,
  as `<id>.<ext>`, filed by `signoff-apply.yml` through the library (the home computers' sync writes it here) and named
  with its sha256 in `config/sfx-approved.json`. Never by hand, and never a sound he has not approved.
- A finished Make Your Mind Up post and its pieces: `makeyourmindup > 3 Posts`, in the post's own folder, the one
  home for everything ready to post (see below).
- A content idea, or a one-off main-channel script: `Ventures > Inspiration > Content Inspo` (Krish, 2026-10-24), where the inspiration scan reads it.
- A piece's research (a corpus, sources, notes, a deep-research result, a Markdown file Krish sends): on the piece in the
  engine's store (`add_piece_material` or `board_session.py PIECE add`); its copy in `6 Research library` follows by
  itself. Never filed in the library by hand, never left in scratch.
- Anything an AI session cannot place: `Inbox from My AI` at the top of his Drive, never loose at the top.
- Samples for a sign-off card on his Publish Board (`config/ve/sign-offs.json`): `Inbox from My AI`, each file named
  `Video sign-off - ...`, filed by id and never moved by the engine; the card links each one.
- Review copies of a piece's thumbnail options and their grid mock, so his board can show them with Pick and Not this
  (`thumb_options.py drive`; `docs/PUBLISH_BOARDS.md`, "Thumbnail options and his pick"): `Inbox from My AI`, each named
  `Thumbnail option - <piece date> - <A, B or C> <wide or tall>` or `Thumbnail options grid - <piece date>`. They are for
  his pick only: the thumbnail itself reaches the post's `3 Posts` folder through `send.py` after his pick.
- A style sample for Pick a style (`config/ve/style-samples.json`, recorded with `ve lab sample`): `Inbox from My AI`,
  named `Style sample - motion - <id>.mp4` or `Style sample - captions - <id>.mp4`.
- A style still for the board's hover (`config/ve/style-samples.json` `stills`, recorded with `ve lab still`): `Inbox from
  My AI`, named `Style still - <layer> - <id>.jpg`. A Creago style's still is filed from its home computer through the
  `H:` mount and read back by name and byte size with the Drive connector (`docs/STYLE_REFERENCES.md`, "Creago styles").
- Sales material: `Sales Materials`.
- A brand film: `Films`, next number.
- Nothing loose at the top of `04_Content` except the READ ME.

## One filing home for finished assets: 3 Posts (Ruling, Krish, 2026-11-03)

Krish, 2026-11-03: "everything ready for post goes in the posts folder, not the growth folder". Everything ready to
post, off-day posts included, goes in its post's own folder under `makeyourmindup > 3 Posts`; nothing is filed into
`4 Growth` (Growth's own delivery folders) by this engine. A cut is called filed only when `ve status` reads its
`3 Posts` copy back with the approved hash (`delivered: DONE <path>`), and a finished off-day card on the publish board
says "Not in its 3 Posts folder yet" until it links that folder. Asked to put something in Drive, the session puts it
there, reads it back and replies "Done" with the link (`config/failures.json` F27, F29).

## Rules for agents

- Never move, rename or delete a folder in the first table yourself. If one
  looks wrong, tell Krish; do not fix it. When he moves one, update its path
  in `config/studio.json` `runtime` and here; its ID stays.
- Name a folder by its ID in code and config wherever the API allows it, with
  the path beside it only for what must go through `H:`.
- A cloud session reaches Drive through the Google Drive connector, which can
  create files and folders, rename and move them. It cannot see the H: mount;
  only the home computers can.
- The connector downloads nothing over 10 MB. To watch a bigger video Krish points at (a long cut, a take), run
  `python3 scripts/post-pack/drive_review.py <Drive link>`: the engine copies it read only into a private review area
  (`POST /api/library/drive-review`), and the script downloads it and writes a contact sheet and `ve pace` beside it.
  Nothing is filed or placed (Krish, 2026-11-19: "you need to figure out how to watch the long video").
- The connector takes a file's bytes only inline, so it cannot file a picture or
  a video. For those, a cloud session uses the n8n workflow "Drive file uploader
  (cloud sessions)" (Krish, 2026-11-09: "make sure this N8N uploader is the
  backup for whenever this problem occurs again in the future"): POST the raw
  bytes to its webhook with `?parent=<folder id>&name=<file name>` and the
  file's content type; the reply is Drive's own record of the file, so compare
  its `sha256Checksum` with the local file before calling it filed, then read it
  back with the connector. The webhook's address is its only lock, so it is never
  written in this repository: read it from the workflow through the n8n
  connector (`search_workflows`, then `get_workflow_details`). It uploads with
  the n8n "Google Drive account" login and only adds files; it never deletes or
  overwrites.
- Public copy never carries a Drive path (`NOW.md`, `never_publish`).
- Five automatic writers are allowed, each by Krish's word (the fifth, 18 Nov: a moved piece's post folder is renamed to
  its new date and day, by its ID, under "Post folders are bound to their pieces" below). The research library's mirror (above; Ruling, Krish,
  2026-11-11), which adds folders, files and index rows inside `6 Research library` only, and removes a later index row
  for a material already listed. The library sync
  (AGENTS.md), which writes the makeyourmindup library and, since
  2026-11-03, Heartside's `03b_Social-Schedule` (then `05_Social-Library`) under `Posts` only. And content-watcher (Krish, 2026-10-24: "Yes to
  Drive filing"): on his home computers, through the synced folders, it adds
  the media of links he pasted to `Ventures > Inspiration > Production Inspo`
  or `Content Inspo`. Add only: it never deletes,
  overwrites or renames, and it writes nowhere else. And the Publish Board's Move to… (Ruling, Krish, 2026-11-12: any
  off-day post or idea moves to any day at his press, and the move updates every place that names its day;
  `docs/PUBLISH_BOARDS.md`, "Moving an off-day item to any day"): when he moves an off-day post, its folder in
  `3 Posts` is renamed, by its ID, to its new date and day ("2026-11-12 Thu off.day - AI agent not set up" moved to
  the 19th is "2026-11-19 Thu off.day - AI agent not set up"), so the board files it under its new week and every
  reader that holds its ID keeps it. It renames only a post folder whose parent is `3 Posts` and whose name starts with a
  date, and only that date and day; it never moves, copies, deletes or renames anything else, and a post sent back to
  his Ideas for Later keeps its name.

## Post folders are bound to their pieces (W3.5)

A post's folder in `3 Posts` is bound to its piece: the piece's making record holds it (`post_folder`, and `pack.folder`
on a record from before 18 Nov). Krish, 2026-11-18: "every resource along the way for a single piece needs to be bound
to the piece in a bullet proof way". Every writer into the post folder reads the binding first (`GET
/api/content-ideas/<piece>/making` answers `post_folder`; `making.py post_folder_of`) and files there: `build.py`, ve
file, `produce_day.py`, `send.py` (`post_binding.frozen_problem`) and a file he drops on the production plan. A piece
nothing bound yet is bound by the first writer, and only once its own filing succeeded: the pack's report, ve file and
`produce_day.py` after they filed (`post_folder: {folder}` on the making route; `making.py bind_post_folder`), a drop
after its bytes were read back (`_postFolder.ts bindPostFolder`, naming it as `library.py post_folder` does, from the
piece's date, day, series and the subject his approved scripts' Teleprompter folder took, else its idea). A writer that
cannot read the binding stops and files nothing, never a guessed folder. The making route refuses a pack under any other
folder (`post_folder_bound`), a binding the library would refuse (a test or canary title, a day that is not the date's,
a series that is not live), and a patch naming two folders. The name is now fixed from the first binding, not the first
send: a corrected headline is packed under the bound name.

When a piece moves to another day after its folder is bound, the folder follows it (`_postFolder.ts followBinding`;
Krish, 2026-11-18: "close the gap"), for a series piece as for an off-day post: the folder directly in 3 Posts with the
bound name is renamed, by its ID, to the new date and day (the rename Move to…'s `followDrive` gives an off-day post's
folder), every file still waiting for the library sync moves to the new path (a file already written stays as history),
and then the binding takes the new name. It runs before anything is filed: the making route runs it on every read and
write of a moved piece (`GET /api/content-ideas/<piece>/making`), so `build.py`, ve file, `produce_day.py`, `send.py` and
a drop all get the followed folder; and the research library's hourly sweep runs it for a move nothing files after
(`followMovedPieces`, the answer's `post_folders`). It renames only that one folder; it never deletes, moves or merges
anything. When it cannot see Drive, or both names are already in 3 Posts, it holds: the making route answers
`post_folder_held` with why, every writer stops and files nothing, a drop stays on the piece, and the next run tries
again.

His own files for a piece (the production plan's "What you get yourself": photos, screenshots, short videos, PDFs,
text) go in its `3 Video/Your materials`, named with the beats they are for first (`S8 L9 - IMG_0412.jpg`), through the
asset library like every file in `3 Posts`; the same bytes are a material on the piece (role `krish_got`), so the
production session reads them by id and finds them in Drive. A canary, test,
smoke-test, dry-run or fixture post is refused by the library's path rule (`path_test_folder`), and a rendered video
inside a post goes only in `3 Video` (`path_render_outside_video`), in `scripts/post-pack/library.py` and the engine's
routes alike. `python3 scripts/post-pack/post_binding.py report --records R --files F` flags any piece spread across
folders and any folder no piece holds; Krish consolidates by hand (Monday 26 is his), and the report confirms it.
