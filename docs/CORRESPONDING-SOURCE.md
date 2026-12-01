# Corresponding source for the published binaries

Every AAR we publish to Maven Central under `dev.ffmpegkit-maintained` is built from this
repository. This page says, for each published coordinate, **which revision built it** —
and how to rebuild it.

If you only need one sentence: build from the **build revision** listed in the table
below, not from the release tag. On this repository those are routinely days apart, and
the difference is not cosmetic. See [Why not the release tag?](#why-not-the-release-tag)

## Read it off the binary

From the builds made after 2026-12-01, every AAR carries its own answer, so you do not
have to trust a table at all:

```
unzip -p ffmpeg-kit.aar assets/ffmpeg-kit-build.properties
```

```
repository=https://github.com/ffmpegkit-maintained/ffmpeg
revision=<the commit that built this file>
revision.date=...
revision.clean=true
lts.line=8.1
ffmpeg.pin=n8.1.3
ndk.version=27.2.12479018
```

It is readable at runtime too, via `context.assets.open("ffmpeg-kit-build.properties")`.
A CI guard (`tools/check-build-info.py`) reads that file **out of the finished AAR** and
refuses to ship one whose revision is missing, is not a real commit id, was built from a
dirty tree, or whose pin disagrees with `scripts/source.sh` in the tree being built.

This matters most for the paid tiers: they are sold as `.aar` files, with no POM and no
Maven coordinate, and the `-gpl` variants carry a corresponding-source obligation toward
every buyer. A file that names its own revision answers that on its own. Binaries
published before that date do not carry the stamp — for those, the table below is the
answer.

## How to rebuild

```bash
git clone https://github.com/ffmpegkit-maintained/ffmpeg.git
cd ffmpeg
git checkout <build revision from the table>     # e.g. f81a7d4
cd android-8.1-lts                               # or android-7.1-lts / android-6.0-lts
```

Requirements: Linux x86_64, Android NDK **r27c** (`27.2.12479018`, exported as
`ANDROID_NDK_ROOT`), Android platform 35, JDK 17, and the build prerequisites listed in
the workflow for your line under `.github/workflows/`.

The build command is the one in that revision's workflow. For the `ffmpeg-kit-full`
coordinate on the 8.1 line (`build-81-free-full.yml`):

```bash
./android.sh --full --enable-android-media-codec --enable-android-zlib \
  --disable-lib-gnutls \
  --disable-lib-tesseract --disable-lib-leptonica \
  --disable-lib-srt --disable-lib-chromaprint \
  --disable-arm-v7a --disable-arm-v7a-neon --disable-x86
```

`--disable-x86` disables 32-bit x86 only; the published ABIs are **arm64-v8a and
x86_64**. The result is `prebuilt/bundle-android-aar/ffmpeg-kit/ffmpeg-kit.aar`.

`scripts/source.sh` pins every component by immutable tag or commit — 53 on the 8.1 line,
52 on 7.1 and 6.0 —
FFmpeg included — and `android.sh` fetches them. Nothing in the build resolves a moving
branch.

**Not byte-reproducible.** Rebuilding gives you an AAR of the same shape, not the same
bytes: the toolchain embeds paths and timestamps. The LGPL obligation is that you can
rebuild and relink, and that is what these revisions give you.

## Why not the release tag?

A `v*-lts-android` tag marks what was **released**. It is not a claim about what **built**
the artifact — the alias AARs are built later and attached to an existing release. Three
measured consequences:

- **`v8.1.7-lts-android`** carries the exact `ffmpeg-kit-full-8.1.7` AAR that went to
  Maven Central, yet its `android.sh` predates [`f81a7d4`][f81a7d4]. Without that commit,
  `--full --disable-lib-tesseract` deadlocks: disabling Tesseract also disables libpng,
  freetype can then never satisfy its dependency, and the outer build loop spins forever
  with no error and no timeout. Building from the tag hangs.
- **`build-81-free-full.yml`**, the recipe that produced the published ABIs, was created
  eight days after that tag. At the tag, the only `full` workflow is the paid Pro build —
  arm64-v8a only, and with WhisperKit, which the free artifact does not contain.
- **`v6.0.3-lts-android`** pins FFmpeg `n6.0`, while the published `6.0.3` binaries were
  built from `n6.1.6` — the security rebase. There the tag names the wrong source.

So the table is the answer, and `tools/check-provenance.py` keeps it honest.

## Build checkpoints

The free build workflows restore `prebuilt/` and `src/` from a checkpoint branch of this
public repository, to stay inside the CI time limit. Any object in a checkpoint was built
from the same pinned sources — there is no third-party or unpublished code path into a
free artifact. Two guards run on every build and read the artifact rather than the
recipe: `tools/check-security-patches.py` refuses a build whose patch manifest is missing
any patch in the tree, and `tools/check-filters.py` reads the version string out of
`libavutil.so` inside the finished AAR and refuses it if it differs from the pin.

The private cache repository (`ffmpeg-cache-Private`) serves only the paid Pro tiers.
Those are distributed through Gumroad and are **never** published to Maven Central, so no
published artifact depends on it.

## The table

It covers every coordinate that carries a real AAR: the primary `ffmpeg` and the eight
tier names. The six `packaging: pom` aliases (`ffmpeg-kit`, `ffmpegkit`, `ffmpeg-kit-free`
and their `-71`/`-81` spellings) hold no binary — they only depend on `ffmpeg`, so the
`ffmpeg` row is their corresponding source too.

Each row's release asset is identified by its **size**, not by its name: the primary's
asset is called `ffmpeg-kit-free*`, and whether it carries an `x86_64` suffix depends on
when that line gained the ABI. A name is a label we chose; the bytes are what Maven
Central serves.

Measured, not transcribed. Regenerate with `python3 tools/check-provenance.py --write`;
CI runs `python3 tools/check-provenance.py`, which refuses a published coordinate absent
from this table, a row whose Maven Central bytes no longer match the GitHub Release asset,
a row whose pin disagrees with `scripts/source.sh` at that revision, and a build revision
with no immutable `corresponding-source/*` tag.

Each build revision also carries a `corresponding-source/<short-sha>` tag, so the commit
stays reachable no matter what happens to branches.

**One caveat, stated plainly.** The build revision is the repository head at the moment
the AAR was attached to the release. A build takes 20 minutes to 3 hours, so for a few
rows the build may have started one or two commits earlier. Where it matters it is
pinned harder: the `full` and `full-gpl` AARs of 2026-07-12 cannot predate
[`f81a7d4`][f81a7d4] — without it they could not have been built at all — and the next
commit landed one minute after they were uploaded. If an exact revision matters to you for
a row where that window is wider, ask and we will narrow it with you.

<!-- PROVENANCE:DEBUT -- genere par tools/check-provenance.py --write -->
| Maven coordinate | AAR bytes | GitHub Release asset | asset uploaded (UTC) | build revision | FFmpeg pin |
|---|---|---|---|---|---|
| `dev.ffmpegkit-maintained:ffmpeg:6.0.1` | 10335999 | [`ffmpeg-kit-free-6.0.1-arm64-v8a.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v6.0.1-lts-android) | 2026-06-23 15:56:48 | [`d63c65d`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/d63c65d) | `n6.0` |
| `dev.ffmpegkit-maintained:ffmpeg:6.0.3` | 10510752 | [`ffmpeg-kit-free-6.0.3-arm64-v8a.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v6.0.3-lts-android) | 2026-07-11 23:42:34 | [`ffa16c4`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/ffa16c4) | `n6.1.6` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-audio:6.0.3` | 20670945 | [`ffmpeg-kit-audio-6.0.3-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v6.0.3-lts-android) | 2026-07-12 07:42:56 | [`cd450d3`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/cd450d3) | `n6.1.6` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-full:6.0.3` | 30639110 | [`ffmpeg-kit-full-6.0.3-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v6.0.3-lts-android) | 2026-07-12 18:05:26 | [`f81a7d4`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/f81a7d4) | `n6.1.6` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-full-gpl:6.0.3` | 36651842 | [`ffmpeg-kit-full-gpl-6.0.3-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v6.0.3-lts-android) | 2026-07-12 18:05:26 | [`f81a7d4`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/f81a7d4) | `n6.1.6` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-https:6.0.3` | 19952767 | [`ffmpeg-kit-https-6.0.3-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v6.0.3-lts-android) | 2026-07-12 06:12:46 | [`e37d07c`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/e37d07c) | `n6.1.6` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-https-gpl:6.0.3` | 24171656 | [`ffmpeg-kit-https-gpl-6.0.3-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v6.0.3-lts-android) | 2026-07-12 06:12:46 | [`e37d07c`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/e37d07c) | `n6.1.6` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-min:6.0.3` | 15272374 | [`ffmpeg-kit-min-6.0.3-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v6.0.3-lts-android) | 2026-07-12 07:31:06 | [`ef697aa`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/ef697aa) | `n6.1.6` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-min-gpl:6.0.3` | 19498270 | [`ffmpeg-kit-min-gpl-6.0.3-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v6.0.3-lts-android) | 2026-07-12 13:21:19 | [`8ab5e4e`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/8ab5e4e) | `n6.1.6` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-video:6.0.3` | 24248063 | [`ffmpeg-kit-video-6.0.3-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v6.0.3-lts-android) | 2026-07-12 07:31:06 | [`ef697aa`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/ef697aa) | `n6.1.6` |
| `dev.ffmpegkit-maintained:ffmpeg:6.0.4` | 22383665 | [`ffmpeg-kit-free-6.0.4-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v6.0.4-lts-android) | 2026-09-26 18:22:54 | [`0936368`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/0936368) | `n6.1.6` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-audio:6.0.4` | 20394018 | [`ffmpeg-kit-audio-6.0.4-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v6.0.4-lts-android) | 2026-09-26 18:22:53 | [`0936368`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/0936368) | `n6.1.6` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-full:6.0.4` | 30435871 | [`ffmpeg-kit-full-6.0.4-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v6.0.4-lts-android) | 2026-09-26 18:22:53 | [`0936368`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/0936368) | `n6.1.6` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-full-gpl:6.0.4` | 36458093 | [`ffmpeg-kit-full-gpl-6.0.4-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v6.0.4-lts-android) | 2026-09-26 18:22:53 | [`0936368`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/0936368) | `n6.1.6` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-https:6.0.4` | 20678244 | [`ffmpeg-kit-https-6.0.4-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v6.0.4-lts-android) | 2026-09-26 18:22:53 | [`0936368`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/0936368) | `n6.1.6` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-https-gpl:6.0.4` | 23906685 | [`ffmpeg-kit-https-gpl-6.0.4-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v6.0.4-lts-android) | 2026-09-26 18:23:13 | [`0936368`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/0936368) | `n6.1.6` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-min:6.0.4` | 15998641 | [`ffmpeg-kit-min-6.0.4-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v6.0.4-lts-android) | 2026-09-26 18:23:13 | [`0936368`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/0936368) | `n6.1.6` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-min-gpl:6.0.4` | 19232363 | [`ffmpeg-kit-min-gpl-6.0.4-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v6.0.4-lts-android) | 2026-09-26 18:23:19 | [`0936368`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/0936368) | `n6.1.6` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-video:6.0.4` | 24062056 | [`ffmpeg-kit-video-6.0.4-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v6.0.4-lts-android) | 2026-09-26 18:23:21 | [`0936368`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/0936368) | `n6.1.6` |
| `dev.ffmpegkit-maintained:ffmpeg:7.1.5` | 10849436 | [`ffmpeg-kit-free71-7.1.5-arm64-v8a.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v7.1.5-lts-android) | 2026-07-12 00:03:27 | [`4e14f26`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/4e14f26) | `n7.1.5` |
| `dev.ffmpegkit-maintained:ffmpeg:7.1.6` | 10840216 | [`ffmpeg-kit-free71-7.1.6-arm64-v8a.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v7.1.6-lts-android) | 2026-07-11 23:42:48 | [`ffa16c4`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/ffa16c4) | `n7.1.5` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-audio:7.1.6` | 21314955 | [`ffmpeg-kit-audio-7.1.6-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v7.1.6-lts-android) | 2026-07-12 07:43:01 | [`cd450d3`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/cd450d3) | `n7.1.5` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-full:7.1.6` | 31284170 | [`ffmpeg-kit-full-7.1.6-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v7.1.6-lts-android) | 2026-07-12 18:05:39 | [`f81a7d4`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/f81a7d4) | `n7.1.5` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-full-gpl:7.1.6` | 37307908 | [`ffmpeg-kit-full-gpl-7.1.6-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v7.1.6-lts-android) | 2026-07-12 18:05:39 | [`f81a7d4`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/f81a7d4) | `n7.1.5` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-https:7.1.6` | 20599254 | [`ffmpeg-kit-https-7.1.6-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v7.1.6-lts-android) | 2026-07-12 06:32:10 | [`36e915b`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/36e915b) | `n7.1.5` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-https-gpl:7.1.6` | 24826142 | [`ffmpeg-kit-https-gpl-7.1.6-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v7.1.6-lts-android) | 2026-07-12 06:32:10 | [`36e915b`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/36e915b) | `n7.1.5` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-min:7.1.6` | 15917031 | [`ffmpeg-kit-min-7.1.6-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v7.1.6-lts-android) | 2026-07-12 07:31:14 | [`ef697aa`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/ef697aa) | `n7.1.5` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-min-gpl:7.1.6` | 20144219 | [`ffmpeg-kit-min-gpl-7.1.6-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v7.1.6-lts-android) | 2026-07-12 13:21:24 | [`8ab5e4e`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/8ab5e4e) | `n7.1.5` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-video:7.1.6` | 24896848 | [`ffmpeg-kit-video-7.1.6-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v7.1.6-lts-android) | 2026-07-12 07:31:14 | [`ef697aa`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/ef697aa) | `n7.1.5` |
| `dev.ffmpegkit-maintained:ffmpeg:7.1.7` | 23011015 | [`ffmpeg-kit-free71-7.1.7-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v7.1.7-lts-android) | 2026-09-26 16:41:34 | [`0936368`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/0936368) | `n7.1.5` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-audio:7.1.7` | 21026110 | [`ffmpeg-kit-audio-7.1.7-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v7.1.7-lts-android) | 2026-09-26 16:41:34 | [`0936368`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/0936368) | `n7.1.5` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-full:7.1.7` | 31067666 | [`ffmpeg-kit-full-7.1.7-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v7.1.7-lts-android) | 2026-09-26 16:41:34 | [`0936368`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/0936368) | `n7.1.5` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-full-gpl:7.1.7` | 37088117 | [`ffmpeg-kit-full-gpl-7.1.7-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v7.1.7-lts-android) | 2026-09-26 16:41:34 | [`0936368`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/0936368) | `n7.1.5` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-https:7.1.7` | 21308086 | [`ffmpeg-kit-https-7.1.7-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v7.1.7-lts-android) | 2026-09-26 16:41:34 | [`0936368`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/0936368) | `n7.1.5` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-https-gpl:7.1.7` | 24548324 | [`ffmpeg-kit-https-gpl-7.1.7-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v7.1.7-lts-android) | 2026-09-26 16:41:54 | [`0936368`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/0936368) | `n7.1.5` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-min:7.1.7` | 16627161 | [`ffmpeg-kit-min-7.1.7-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v7.1.7-lts-android) | 2026-09-26 16:41:55 | [`0936368`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/0936368) | `n7.1.5` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-min-gpl:7.1.7` | 19864693 | [`ffmpeg-kit-min-gpl-7.1.7-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v7.1.7-lts-android) | 2026-09-26 16:41:55 | [`0936368`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/0936368) | `n7.1.5` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-video:7.1.7` | 24698356 | [`ffmpeg-kit-video-7.1.7-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v7.1.7-lts-android) | 2026-09-26 16:42:08 | [`0936368`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/0936368) | `n7.1.5` |
| `dev.ffmpegkit-maintained:ffmpeg:8.1.7` | 10943115 | [`ffmpeg-kit-free81-8.1.7-arm64-v8a.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v8.1.7-lts-android) | 2026-06-24 05:55:27 | [`70300ed`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/70300ed) | `n8.1.2` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-audio:8.1.7` | 21526137 | [`ffmpeg-kit-audio-8.1.7-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v8.1.7-lts-android) | 2026-07-12 07:43:07 | [`cd450d3`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/cd450d3) | `n8.1.2` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-full:8.1.7` | 30962496 | [`ffmpeg-kit-full-8.1.7-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v8.1.7-lts-android) | 2026-07-12 18:05:52 | [`f81a7d4`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/f81a7d4) | `n8.1.2` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-full-gpl:8.1.7` | 36988198 | [`ffmpeg-kit-full-gpl-8.1.7-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v8.1.7-lts-android) | 2026-07-12 18:05:52 | [`f81a7d4`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/f81a7d4) | `n8.1.2` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-https:8.1.7` | 20892752 | [`ffmpeg-kit-https-8.1.7-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v8.1.7-lts-android) | 2026-07-12 06:32:19 | [`36e915b`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/36e915b) | `n8.1.2` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-https-gpl:8.1.7` | 25115870 | [`ffmpeg-kit-https-gpl-8.1.7-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v8.1.7-lts-android) | 2026-07-12 06:32:19 | [`36e915b`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/36e915b) | `n8.1.2` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-min:8.1.7` | 16151151 | [`ffmpeg-kit-min-8.1.7-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v8.1.7-lts-android) | 2026-07-12 07:31:23 | [`ef697aa`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/ef697aa) | `n8.1.2` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-min-gpl:8.1.7` | 20371578 | [`ffmpeg-kit-min-gpl-8.1.7-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v8.1.7-lts-android) | 2026-07-12 13:21:30 | [`8ab5e4e`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/8ab5e4e) | `n8.1.2` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-video:8.1.7` | 25113733 | [`ffmpeg-kit-video-8.1.7-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v8.1.7-lts-android) | 2026-07-12 07:31:23 | [`ef697aa`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/ef697aa) | `n8.1.2` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-audio:8.1.8` | 21526137 | [`ffmpeg-kit-audio-8.1.7-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v8.1.7-lts-android) | 2026-07-12 07:43:07 | [`cd450d3`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/cd450d3) | `n8.1.2` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-full:8.1.8` | 30962496 | [`ffmpeg-kit-full-8.1.7-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v8.1.7-lts-android) | 2026-07-12 18:05:52 | [`f81a7d4`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/f81a7d4) | `n8.1.2` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-full-gpl:8.1.8` | 36988198 | [`ffmpeg-kit-full-gpl-8.1.7-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v8.1.7-lts-android) | 2026-07-12 18:05:52 | [`f81a7d4`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/f81a7d4) | `n8.1.2` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-https:8.1.8` | 20892752 | [`ffmpeg-kit-https-8.1.7-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v8.1.7-lts-android) | 2026-07-12 06:32:19 | [`36e915b`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/36e915b) | `n8.1.2` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-https-gpl:8.1.8` | 25115870 | [`ffmpeg-kit-https-gpl-8.1.7-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v8.1.7-lts-android) | 2026-07-12 06:32:19 | [`36e915b`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/36e915b) | `n8.1.2` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-min:8.1.8` | 16151151 | [`ffmpeg-kit-min-8.1.7-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v8.1.7-lts-android) | 2026-07-12 07:31:23 | [`ef697aa`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/ef697aa) | `n8.1.2` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-min-gpl:8.1.8` | 20371578 | [`ffmpeg-kit-min-gpl-8.1.7-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v8.1.7-lts-android) | 2026-07-12 13:21:30 | [`8ab5e4e`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/8ab5e4e) | `n8.1.2` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-video:8.1.8` | 25113733 | [`ffmpeg-kit-video-8.1.7-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v8.1.7-lts-android) | 2026-07-12 07:31:23 | [`ef697aa`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/ef697aa) | `n8.1.2` |
| `dev.ffmpegkit-maintained:ffmpeg:8.1.9` | 23514397 | [`ffmpeg-kit-free81-8.1.9-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v8.1.9-lts-android) | 2026-09-25 15:01:55 | [`469e560`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/469e560) | `n8.1.3` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-audio:8.1.9` | 21537944 | [`ffmpeg-kit-audio-8.1.9-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v8.1.9-lts-android) | 2026-09-25 15:01:55 | [`469e560`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/469e560) | `n8.1.3` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-full:8.1.9` | 31057330 | [`ffmpeg-kit-full-8.1.9-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v8.1.9-lts-android) | 2026-09-25 15:01:55 | [`469e560`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/469e560) | `n8.1.3` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-full-gpl:8.1.9` | 37085788 | [`ffmpeg-kit-full-gpl-8.1.9-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v8.1.9-lts-android) | 2026-09-25 15:01:54 | [`469e560`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/469e560) | `n8.1.3` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-https:8.1.9` | 21880804 | [`ffmpeg-kit-https-8.1.9-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v8.1.9-lts-android) | 2026-09-25 15:01:55 | [`469e560`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/469e560) | `n8.1.3` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-https-gpl:8.1.9` | 25127470 | [`ffmpeg-kit-https-gpl-8.1.9-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v8.1.9-lts-android) | 2026-09-25 15:02:27 | [`469e560`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/469e560) | `n8.1.3` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-min:8.1.9` | 17140030 | [`ffmpeg-kit-min-8.1.9-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v8.1.9-lts-android) | 2026-09-25 15:02:27 | [`469e560`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/469e560) | `n8.1.3` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-min-gpl:8.1.9` | 20383630 | [`ffmpeg-kit-min-gpl-8.1.9-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v8.1.9-lts-android) | 2026-09-25 15:02:27 | [`469e560`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/469e560) | `n8.1.3` |
| `dev.ffmpegkit-maintained:ffmpeg-kit-video:8.1.9` | 25207612 | [`ffmpeg-kit-video-8.1.9-arm64-v8a-x86_64.aar`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/tag/v8.1.9-lts-android) | 2026-09-25 15:02:29 | [`469e560`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/469e560) | `n8.1.3` |
<!-- PROVENANCE:FIN -->

## Questions

Open an issue at
[ffmpegkit-maintained/ffmpeg/issues](https://github.com/ffmpegkit-maintained/ffmpeg/issues)
or write to contact@jokobee.com. If a step fails for you, tell us which one — that is the
most useful thing you can send.

[f81a7d4]: https://github.com/ffmpegkit-maintained/ffmpeg/commit/f81a7d4
