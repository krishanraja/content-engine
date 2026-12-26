# Why the two signed endings differ on Linux, and a pinned render environment (proposed)

Written on 26 December 2026 from tests run on one cloud Linux machine. It follows
[Compare two machines](LOCKING.md#compare-two-machines). Nothing here changes a signed hash, a template or an
approval. The second half is a proposal for Krish and the Library maintainer. None of it is applied.

## What was asked

`python3 docs/ve/cards/library/render.py --check-locks` fails on Linux for both approved endings,
`video-vertical-outro` and `video-wide-outro`. Its report gives the stage `before-encoding` for both: the frames differ
before FFmpeg touches them. `LOCKING.md` says to compare the browser build, the operating system, Playwright, the fonts
and the Library inputs in that case. This page records each comparison and what it showed.

The hold matters more than the two endings. `render.py --carousel-pack` checks the locks before it draws anything, so
on a machine where they fail no carousel and no card can be made at all.

## What was tested, and what each test showed

The machine: Linux 6.18 on x86-64, Python 3.13.18, Playwright 1.63.0, Pillow 13.0.0, Chrome for Testing
159.0.8154.112 (the only browser the session could install), FFmpeg 6.1.1. Revision `411851c6`.

Every test can be run again with `python3 scripts/library/lock_probe.py --report <new file outside the checkout>`,
adding `--revision 2bb5e5fb` and one `--browser <path>` for each other Chromium build. The probe captures frames with
the Library's own capture code and only reads.

| Test | Result | What it rules in or out |
|---|---|---|
| The lock check itself, with `--report` | `mismatch`, stage `before-encoding`, all four hashes differ on both endings. | The difference is in the browser's frames, so FFmpeg cannot be its cause. |
| The same capture twice | The same pixels both times. | This machine repeats itself. The mismatch is not noise. |
| Fifteen launch settings of the same browser, among them the renderer's own, the headless shell, GPU off, GPU raster asked for through SwiftShader, font hinting off and full, LCD text off, forced sRGB, a software compositor and one large raster tile | All fifteen gave the same pixels. | No launch setting tried on this machine moves the frames, and none gives the signed ones. |
| A forced Display P3 colour profile | Different pixels, and still not the signed ones. | Colour management does change the frames, so the signing machine's colour profile stays a candidate. |
| The Library and its fonts as they stood at the signing commit, `2bb5e5fb` (26 November 2026) | The same pixels as today's Library on this machine. | The Library inputs are ruled out: the page, the registry, the scripts and the fonts. `lock.json` itself has not changed since that commit, and the capture code has not either. |
| Five other Chromium builds on this machine, 143, 149, 152, 153 and 158, with the same page, fonts and inputs | Opening frame: all six builds, 143 to 159, give the same pixels. Settled frame: the five builds agree with each other and differ from 159. | See the next two sections. |
| Whether the opening frame draws any type | It draws none: four colour fields and the grain. | The fonts cannot be the whole cause, because a frame with no letters in it already differs. |

The hashes, shortened to twelve characters:

| Frame | Signed | This machine, Chrome 159 | This machine, Chromium 143 to 158 |
|---|---|---|---|
| `video-vertical-outro` opening | `b76872e75a07` | `2ea3fce539d3` | `2ea3fce539d3` |
| `video-vertical-outro` settled | `7ed822087cb5` | `415199a74c7e` | `78f00168d4a0` |
| `video-wide-outro` opening | `325680bba7e0` | `0d250fb71298` | `0d250fb71298` |
| `video-wide-outro` settled | `fbc217d5b7a5` | `4ea45afbc16f` | `72606f92ab37` |

## Finding 1: the opening frame differs because of the machine, and a browser pin alone cannot fix it

Proven on this machine:

- The opening frame of each ending is four flat colour fields under the grain. It holds no type.
- Six Chromium builds, sixteen major versions apart and from two different builders, draw that frame to the same
  pixels here. So does the Library as it stood on the day of signing.
- Those pixels are not the signed ones.

So the browser version, the fonts and the Library inputs do not explain the opening frame. What is left is the machine
the endings were signed on: its operating system and how its browser paints. The only thing in that frame that a
platform can paint differently is the grain. The grain is a 64 pixel picture stretched to a 96 pixel tile and laid over
each field at 7 percent strength (`library.html`, the `grain` pattern). Stretching a picture and blending it that
faintly is where a graphics card, a different operating system's paint path or a different colour profile gives
slightly different numbers.

Suspected, not proven: the endings were signed on a machine that paints with its graphics card or under a different
colour profile, such as a Windows home computer. This cannot be proven here, because `lock.json` records only
`"renderer": "browser"`. It does not record the browser build, the operating system or Playwright at signing, and the
session that signed them left no report. No continuous integration job has ever run the lock check, because the quick
job installs no browser.

What follows from that: pinning the browser version on Linux would not make this machine, or any Linux machine like it,
draw the signed opening frames.

## Finding 2: the settled frame also depends on the browser build

The settled frame adds two lines set from font files: "Follow for more" and "makeyourmindup.ai". On this machine Chrome
159 and Chromium 143 to 158 draw those two lines differently. About 7,400 of 2,073,600 pixels differ on the wide
ending, all inside the box that holds those two lines. The wordmark, the bars and the grain are the same to the pixel,
because the wordmark is drawn from outlines stored in the page and uses no font file.

The test cannot say whether the cause is the version, 159 against 158, or the builder, Chrome for Testing against a
plain Chromium build. Either way, two Linux machines agree on any frame that sets type only when they run the same
browser build. A pinned browser is therefore necessary, though Finding 1 shows it is not enough for the two existing
signatures.

## Not tested, and why

- **The signing machine.** It is not reachable from a cloud session and its settings are not recorded. This is the one
  test that would turn "suspected" into "proven".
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
| How the browser paints | Software, no graphics card | It is the only path tested, and it repeated itself across fifteen settings and six builds. |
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

1. **Find the signing machine first.** Run `python3 docs/ve/cards/library/render.py --check-locks --report <file>` and
   `python3 scripts/library/lock_probe.py --report <file>` on the machine that signed on 26 November. If the locks pass
   there, its report names the environment. If that environment is Linux, pin exactly that and nothing is signed again.
2. **Sign the two endings again inside the pinned environment.** This is the process `LOCKING.md` already gives: a
   brief that names both templates, `--unlock` with that brief, then `--lock` with his new words after he has looked at
   the two films drawn in the image. To the eye the endings are the same cards. Only the recorded pixels change, and
   they change by his approval, never to make a machine pass.

Until he chooses, the hold stays and no hash moves.

### What the proposal does not do

- It does not loosen the gate to "close enough". The lock stays an exact pixel match.
- It does not make a Windows or macOS machine match the image. A session on such a machine would draw through the
  image, or would draw previews only and leave production renders to it.
- It has not been built or run. The Dockerfile above is a proposal and the base image digest is not yet chosen.
