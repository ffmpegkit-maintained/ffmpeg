#!/usr/bin/env python3
"""The AAR we are about to ship names the revision that built it.

MEASURED, 2026-12-01
--------------------
A third party asked for the corresponding source of ffmpeg-kit-full:8.1.7 (LGPL) and
proposed to build from the release tag whose GitHub Release holds that very .aar. The tag
does not build it: its android.sh lacks the libpng re-assert, without which
`--full --disable-lib-tesseract` deadlocks with no error and no timeout. A release tag
says what was RELEASED, not what BUILT the artifact.

The POM now carries <scm><tag>, and docs/CORRESPONDING-SOURCE.md maps every published
Maven coordinate to its build revision. Neither reaches the PAID tiers: those are sold as
.aar FILES through Gumroad, with no POM and no Maven coordinate -- and the `-gpl`
variants carry a corresponding-source obligation toward EVERY buyer. For them, nothing
named the revision: not the release notes, not the POM, not the binary.

So the revision is written into the artifact, and this reads it back OUT OF THE AAR --
not out of the build tree, not out of the gradle file that was supposed to produce it.

WHAT THIS REFUSES
-----------------
  1. an AAR with no assets/ffmpeg-kit-build.properties
  2. a revision that is not a full 40-hex commit id (a build with no git metadata says
     "unavailable", and that must not ship)
  3. a ffmpeg.pin that disagrees with scripts/source.sh in the tree being built
  4. an lts.line that is not the line being built
  5. with --require-clean: a revision built from a dirty working tree, which is not a
     revision anyone else can check out

Usage: check-build-info.py <aar> [--line 8.1] [--require-clean]
"""

import argparse
import os
import re
import sys
import zipfile

ICI = os.path.dirname(os.path.abspath(__file__))
ACTIF = "assets/ffmpeg-kit-build.properties"


def pin_du_source(ligne):
    """Reads the FFmpeg pin from the tree being built -- never from a constant."""
    for base in (os.getcwd(), os.path.join(os.path.dirname(ICI), f"android-{ligne}-lts")):
        p = os.path.join(base, "scripts", "source.sh")
        if os.path.exists(p):
            s = open(p, encoding="utf-8", errors="replace").read()
            bloc = re.search(r"^  ffmpeg\)\n(.*?)\n\s*;;", s, re.S | re.M)
            if bloc:
                m = re.search(r'SOURCE_ID="([^"]+)"', bloc.group(1))
                if m:
                    return m.group(1), p
    return None, None


def main():
    p = argparse.ArgumentParser()
    p.add_argument("aar")
    p.add_argument("--line", help="LTS line expected in the stamp, e.g. 8.1")
    p.add_argument("--require-clean", action="store_true")
    a = p.parse_args()

    if not os.path.exists(a.aar):
        print(f"::error::no AAR at {a.aar}")
        return 1

    with zipfile.ZipFile(a.aar) as z:
        if ACTIF not in z.namelist():
            print(f"::error::{os.path.basename(a.aar)} carries no {ACTIF}")
            print("The build did not stamp its revision into the artifact. A buyer of a")
            print("GPL tier cannot be told which revision to build from.")
            return 1
        texte = z.read(ACTIF).decode("utf-8", "replace")

    champs = {}
    for l in texte.splitlines():
        if l.startswith("#") or "=" not in l:
            continue
        k, v = l.split("=", 1)
        champs[k.strip()] = v.strip()

    print(f"{os.path.basename(a.aar)} -> {ACTIF}")
    for k in ("revision", "revision.date", "revision.clean", "lts.line", "version",
              "ffmpeg.pin", "ndk.version"):
        print(f"  {k:<15}{champs.get(k, '(absent)')}")

    echecs = []
    rev = champs.get("revision", "")
    if not re.fullmatch(r"[0-9a-f]{40}", rev):
        echecs.append(f"revision is not a commit id: {rev!r}")

    ligne = a.line or champs.get("lts.line", "")
    if a.line and champs.get("lts.line") != a.line:
        echecs.append(f"lts.line says {champs.get('lts.line')!r}, this is the {a.line} line")

    attendu, ou = pin_du_source(ligne)
    if attendu is None:
        echecs.append("could not read the ffmpeg pin from scripts/source.sh")
    elif champs.get("ffmpeg.pin") != attendu:
        echecs.append(
            f"ffmpeg.pin says {champs.get('ffmpeg.pin')!r}, {ou} says {attendu!r}"
        )

    if a.require_clean and champs.get("revision.clean") != "true":
        echecs.append("built from a dirty working tree: that revision is not checkoutable")

    if echecs:
        for e in echecs:
            print("::error::" + e)
        return 1
    print("OK: the artifact names a checkoutable revision, and its pin matches the tree.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
