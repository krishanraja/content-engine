# Why the two signed endings differ on Linux, and a pinned render environment (proposed)

Written on 26 December 2026 from tests run on one cloud Linux machine, and revised the same day after a review: every
result below was run again with one command, two results changed when they were, and one cause the first version
called settled is open again (Finding 1). It follows [Compare two machines](LOCKING.md#compare-two-machines). Nothing
here changes a signed hash, a template or an approval. The second half is a proposal for Krish and the Library
maintainer. None of it is applied.

## What was asked

`python3 docs/ve/cards/library/render.py --check-locks` fails on Linux for both approved endings,
`video-vertical-outro` and `video-wide-outro`. Its report gives the stage `before-encoding` for both: the frames differ
before FFmpeg touches them. `LOCKING.md` says to compare the browser build, the operating system, Playwright, the fonts
and the Library inputs in that case. This page records each comparison and what it showed.

The hold matters more than the two endings. `render.py --carousel-pack` checks the locks before it draws anything, so
on a machine where they fail no carousel and no card can be made at all.

## What was tested, and what each test showed

The machine: Linux 6.18 on x86-64, Python 3.13.18, Playwright 1.63.0, Pillow 13.0.0, FFmpeg 6.1.1, and the browser the
cloud container already holds, Chrome for Testing 159.0.8154.112. Revision `cd38627f`, whose Library page, registry,
scripts and fonts draw the two endings as `411851c6` did.

The five other browser builds are not Chrome for Testing. They are the Linux Chromium builds that the npm package
`@sparticuz/chromium` ships for serverless machines, versions 143.0.4, 149.0.0, 152.0.0, 153.0.0 and 158.0.1, which
report themselves as Chromium 143.0.7499.0, 149.0.7827.0, 152.0.7977.0, 153.0.8010.0 and 158.0.8127.0. Each was
installed with `npm install @sparticuz/chromium@<version>` and the compressed files in its `bin` folder
(`chromium.br`, `al2023.tar.br`, `swiftshader.tar.br`) were unpacked into one folder, which gives the executable
`chromium` with its `lib` folder beside it. So "another build" here always means two things at once: another version
and another builder.

Every row of the table comes from one command, and running it again on any machine repeats every test:

```
python3 scripts/library/lock_probe.py --report <a new .json file outside the checkout> \
    --launch-settings \
    --revision 2bb5e5fb --revision a9461b31 --revision ae2eda9d --revision 2811f9e6 \
    --browser <folder>/v143.0.4/bin/chromium --browser <folder>/v149.0.0/bin/chromium \
    --browser <folder>/v152.0.0/bin/chromium --browser <folder>/v153.0.0/bin/chromium \
    --browser <folder>/v158.0.1/bin/chromium
```

`--launch-settings` starts the renderer's browser in the fifteen ways listed in `LAUNCH_SETTINGS` in that script.
`--revision` draws the Library and its fonts as a commit held them. `--browser` draws with another build and counts the
pixels that differ from this machine's own. The probe captures frames with the Library's own capture code and only
reads. It took 52 seconds here. The first version of this page said every test could be run again with the probe; that
was not true then, because the launch settings, the colour profiles and the pixel count had been measured with
throwaway scripts. They are in the probe now, and the figures below are the ones the probe printed.

| Test | Result | What it rules in or out |
|---|---|---|
| The lock check itself, with `--report` | `mismatch`, stage `before-encoding`, all four hashes differ on both endings. | The difference is in the browser's frames, so FFmpeg cannot be its cause. |
| The same capture twice | The same pixels both times. | This machine repeats itself. The mismatch is not noise. |
| Fifteen other ways to start the same browser (`--launch-settings`): the headless shell, the graphics card off, the graphics card imitated in software three ways, no accelerated canvas, a software compositor, one large raster tile, font hinting off and full, LCD text off, subpixel positioning off, and forced sRGB, linear scRGB and Display P3 colour profiles | Thirteen gave the same pixels as the renderer's own start. Two did not: Display P3 changed both frames, and one large raster tile left the opening frame alone and changed the settled frame. None gave the signed frames. | Colour management changes every frame, so the signing machine's colour profile stays a candidate. How the browser cuts the page into tiles changes the frames that set type, so the pinned environment must start the browser exactly as the renderer does. The first version of this page said all fifteen gave the same pixels; for the six settings it had compared on the opening frame only, that was not measured. |
| The Library and its fonts as three commits held them (`--revision`): the signing commit `2bb5e5fb` (26 November 2026, 20:46 UTC), its parent `a9461b31` (19:49) and the last commit before it that changed the Library page, `ae2eda9d` (19:43) | All three draw the same pixels as today's Library on this machine. Three commits after the signing, `8bca65ef`, `b4cf3d16` and `d1b3fd69` (27 November), do too. | Every committed state of the Library on either side of the signing draws one set of pixels here, and they are not the signed ones. What this cannot show is in Finding 1: the signing was done from a working tree, not from a commit. |
| The Library at an older commit, `2811f9e6` (26 November, 07:29) | It could not be drawn: the page of that day does not load from an unpacked copy, which `ae2eda9d` later fixed. | Nothing. It is listed so nobody reads its absence as a result. |
| Five other Chromium builds on this machine (`--browser`), with the same page, fonts and inputs | Opening frame: all six builds give the same pixels. Settled frame: the five builds agree with each other and differ from Chrome 159 in 7,447 of 2,073,600 pixels on the wide ending and 5,852 on the vertical one. | See the next two sections. |
| Whether the opening frame draws any type | It draws none: four colour fields and the grain. | The fonts cannot be the whole cause, because a frame with no letters in it already differs. |

The hashes, shortened to twelve characters:

| Frame | Signed | This machine, Chrome 159 | This machine, Chromium 143 to 158 |
|---|---|---|---|
| `video-vertical-outro` opening | `b76872e75a07` | `2ea3fce539d3` | `2ea3fce539d3` |
| `video-vertical-outro` settled | `7ed822087cb5` | `415199a74c7e` | `78f00168d4a0` |
| `video-wide-outro` opening | `325680bba7e0` | `0d250fb71298` | `0d250fb71298` |
| `video-wide-outro` settled | `fbc217d5b7a5` | `4ea45afbc16f` | `72606f92ab37` |

## Finding 1: the opening frame differs, a browser pin alone cannot fix it, and two causes are still open

Proven on this machine:

- The opening frame of each ending is four flat colour fields under the grain. It holds no type.
- Six browser builds, sixteen major versions apart and from two different builders, draw that frame to the same
  pixels here. So does every committed state of the Library from 19:43 UTC on the day of signing to the day after.
- Those pixels are not the signed ones.

So the browser version, the fonts and every committed Library do not explain the opening frame. Two causes are left,
and nothing in the repository tells them apart.

**The machine the endings were signed on.** Its operating system, how its browser paints, or its colour profile. The
only thing in that frame that a platform can paint differently is the grain: a 64 pixel picture stretched to a 96 pixel
tile and laid over each field at 7 percent strength (`library.html`, the `grain` pattern). Stretching a picture and
blending it that faintly is where a graphics card, another operating system's paint path or another colour profile
gives slightly different numbers. A forced Display P3 profile does move this frame here, though not to the signed
pixels.

**A working tree that no commit holds.** `lock.json` dates the two signatures 20:17 and 20:18 UTC on 26 November. The
commit that carries them, `2bb5e5fb`, was made at 20:46, and the commit before it at 19:49. The endings were therefore
signed from files on a disk, 28 minutes before those files were committed. In the Library folder that commit changed
`lock.json` and nothing else. If the page, the registry, a script or a font on that disk differed from the commit at
20:17, in a change that was later undone or never committed, the signed pixels belong to a Library that no longer
exists anywhere. The probe cannot see that: it can only draw what was committed. There is no evidence that this
happened. There is also none that it did not.

What is not known about the signing: `lock.json` names the signer as "Rebrand session, on Krish's delegation" and
records `"renderer": "browser"`. It does not record the machine, its operating system, the browser build or Playwright,
and that session left no report. The first version of this page suggested a Windows home computer; nothing supports
that guess, and a Linux session is as likely. No continuous integration job has ever run the lock check, because the
quick job installs no browser.

What follows from that: pinning the browser version on Linux would not make this machine, or any Linux machine like it,
draw the signed opening frames. And if the second cause is the true one, no machine will draw them.

### Added on 27 December 2026: a search for the signed opening frames

A second session tried to draw the signed pixels on Linux by changing the page in memory, one thing at a time, and
hashing what came out with the renderer's own browser and capture code. Nothing was saved and no file was changed.

- **The opening frame holds one thing more than the page above says.** Over the four fields and their grain,
  `motion.js` (`outroSweep`) lays a thin band of ink at 20 percent, 0.8 percent of the frame high: on the vertical ending
  from y 672 to 687.36. Its foot falls inside a row of pixels, so that row is blended too. It is still no type.
- **Tried on both endings:** the grain at nine other strengths from none to 12 percent and removed; the band at four other
  strengths and removed; both removed; four ways of stretching the grain picture; three other tile sizes; and every one of
  the 90 and 150 frames, in case the signature was taken at another moment. That is 288 drawings, 129 of them different.
  **None gave any of the four signed frames.**
- **The grain is painted here** as a plain linear stretch of the 64 pixel picture, blended at 7 percent and rounded to the
  nearest whole value. A calculation of that rule outside the browser agrees with this machine on 98.4 percent of pixels
  and is never more than one step away on the rest, the band aside. So the smallest difference in how a machine rounds
  moves thousands of pixels by one step and changes the hash, without anyone being able to see it.

What this adds: a simple change to the grain, the band or the moment of signing is not the cause. A different paint path
on the signing machine stays the likelier of the two open causes, and it is still suspected, not proven. The two ways
forward below are unchanged, and the second one is the only one that works whichever cause is true.

## Finding 2: the settled frame also depends on the browser build

The settled frame adds two lines set from font files: "Follow for more" and "makeyourmindup.ai". On this machine Chrome
159 and Chromium 143 to 158 draw those two lines differently. On the wide ending 7,447 of 2,073,600 pixels differ, all
inside the box from (271, 611) to (808, 785). On the vertical ending 5,852 differ, all inside the box from (145, 1048)
to (809, 1226). Each box is the one that holds those two lines. The wordmark, the bars and the grain are the same to
the pixel, because the wordmark is drawn from outlines stored in the page and uses no font file. One launch setting,
one large raster tile, also changes this frame and leaves the opening frame alone, which is one more sign that the
settled frame depends on how the type is painted.

The test cannot say whether the cause is the version, 159 against 158, or the builder, Chrome for Testing against a
plain Chromium build. Either way, two Linux machines agree on any frame that sets type only when they run the same
browser build. A pinned browser is therefore necessary, though Finding 1 shows it is not enough for the two existing
signatures.

## Not tested, and why

- **The signing machine.** Which machine it was is not recorded, so it is not known whether a cloud session could ever
  reach it. A lock check that passes on some machine would settle Finding 1 in favour of the machine.
- **The working tree at the moment of signing.** It was never committed as it stood, so it cannot be drawn again.
- **Windows and macOS.** Only Linux was available.
- **FFmpeg.** The frames already differ before encoding, so the encoder was not examined. `LOCKING.md` already records
  that one FFmpeg build gave three different decoded results under different processor limits. That is a second,
  separate reason to pin the encoder.
- **The exact Chromium build Playwright 1.62.0 installs** (151.0.7922.34, the build the repository's browser job pins).
  The session could not download it. Builds 149 and 152 on either side of it were tested.

## The proposal: one pinned render environment (not applied)

The aim is one environment in which the same Library revision always draws the same pixels, that any session and the
continuous integration can use, and whose settings are written down beside every signature.

### 1. Record the runtime in every signature

When `render.py --lock` signs a template, also store what `--check-locks --report` already measures: the browser
build, Playwright, the operating system and machine, Pillow and FFmpeg. The gate would keep comparing pixels exactly as
it does today. The record only tells the next person which environment to rebuild. This is a small change to
`render_lock.py` and `lock_report.py`. It adds a field and changes no existing hash.

### 2. Define the environment as a container image

A proposed `docs/ve/cards/library/render-environment/Dockerfile`, built once and referred to by its digest:

```dockerfile
# The base image is named by digest when the image is first built, so a later rebuild starts from the same bytes.
FROM ubuntu:24.04
ENV DEBIAN_FRONTEND=noninteractive PYTHONUTF8=1 LANG=C.UTF-8 TZ=UTC
RUN apt-get update && apt-get install -y --no-install-recommends python3.12 python3-pip ca-certificates xz-utils \
    && rm -rf /var/lib/apt/lists/*
# The same Playwright the repository's browser job pins (full-verify.yml). It installs Chromium 151.0.7922.34.
RUN python3 -m pip install --break-system-packages playwright==1.62.0 pillow==12.3.0 fonttools \
    && python3 -m playwright install --with-deps chromium
# The FFmpeg build the repository already pins and keeps as a release file (full-verify.yml), checked by its SHA-256.
COPY ffmpeg-n8.1.2-53-g1005b294ff-linux64-gpl-8.1.tar.xz ffmpeg.sha256 /tmp/
RUN cd /tmp && sha256sum -c ffmpeg.sha256 && tar -xf ffmpeg-*.tar.xz --strip-components=2 -C /usr/local/bin --wildcards '*/bin/ffmpeg' '*/bin/ffprobe'
# No graphics card is used: the browser paints in software, which is the path that repeated itself in every test here.
WORKDIR /work
ENTRYPOINT ["python3", "-B", "docs/ve/cards/library/render.py"]
```

What it pins and why:

| Pinned | To | Because |
|---|---|---|
| The operating system and its libraries | One base image, by digest | Finding 1: the machine changes the pixels. |
| The browser | The build Playwright 1.62.0 installs | Finding 2: the build changes every frame that sets type. |
| How the browser paints | Software, no graphics card, started exactly as `render.py` starts it and with no other setting | It is the only path tested. Thirteen other ways of starting it gave the same pixels, and two (a forced Display P3 profile, one large raster tile) did not, so a start that adds settings is not the same environment. |
| The fonts | The files in `assets/fonts/makeyourmindup`, which the page loads by path and the report already hashes | The page uses no system font, so the image needs none. |
| FFmpeg, and the number of processors it may use | The repository's pinned build, run with one fixed processor limit | `LOCKING.md` records different decoded frames under different limits. |
| Pillow and Python | The versions in `requirements-ci.txt` | They decode the frames that are hashed. |

The fonts and the Library come from the checkout, mounted into the container, so the image never needs rebuilding for
a Library change.

### 3. Use it in three places

- **Sessions:** a production session draws through the image, for example
  `docker run --rm -v "$PWD":/work <image>@<digest> --carousel-pack <pack> --items <templates>`.
- **Continuous integration:** one job runs `--check-locks --report` in the image on every change under
  `docs/ve/cards/library`, so a lock that stops matching is seen on the pull request that caused it. No job runs the
  lock check today.
- **Signing:** `render.py --lock` is run only inside the image, so every future signature is one any session can check.

A cloud session cannot download a browser today, because its network does not allow the host Playwright downloads
from. The image therefore has to be built where that host is reachable and then pulled, or Krish allows that host for
the environment.

### 4. The two existing signatures need one decision from Krish

The pinned environment draws the endings the same way every time, and the two existing signatures were made somewhere
else. There are two honest ways to bring them together, and both are his to choose:

1. **Look for the signing machine first, for a fixed time.** Run
   `python3 docs/ve/cards/library/render.py --check-locks --report <file>` on each machine a rebrand session could
   have used on 26 November. If the locks pass on one, its report names the environment, and
   `python3 scripts/library/lock_probe.py --report <file>` on it records the rest. If that environment is Linux, pin
   exactly that and nothing is signed again. This search can fail for a reason no machine can fix: if the endings
   were signed from a working tree that was never committed (Finding 1), no machine draws the signed pixels. So it
   needs an end he sets beforehand, such as one check on each of his machines. If none passes, the answer is the
   second way.
2. **Sign the two endings again inside the pinned environment.** This is the process `LOCKING.md` already gives: a
   brief that names both templates, `--unlock` with that brief, then `--lock` with his new words after he has looked at
   the two films drawn in the image. To the eye the endings are the same cards. Only the recorded pixels change, and
   they change by his approval, never to make a machine pass. This way works whichever cause is the true one, and it
   is the only one that does.

Until he chooses, the hold stays and no hash moves.

### What the proposal does not do

- It does not loosen the gate to "close enough". The lock stays an exact pixel match.
- It does not make a Windows or macOS machine match the image. A session on such a machine would draw through the
  image, or would draw previews only and leave production renders to it.
- It has not been built or run. The Dockerfile above is a proposal and the base image digest is not yet chosen.
