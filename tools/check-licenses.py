#!/usr/bin/env python3
"""Every third-party library shipped carries its licence inside the AAR.

MEASURED, 2026-12-01
--------------------
The paid 8.1 AARs (Pro and Pro GPL, sold on Gumroad) ship
`jni/arm64-v8a/libwhisperkit.so` and **no whisper licence at all**. whisper.cpp is MIT,
and MIT requires its copyright notice to accompany any substantial copy: a product being
sold was going out without it.

The cause was not a drafting oversight. In `android.sh`, the loop that copies licences
into `res/raw/` walked `{0..49}` -- a literal bound -- while `LIBRARY_WHISPER=92`.
whisper was the only library added after the Linux block, and so the only one to fall
outside the loop. Nothing showed in the log: the loop succeeded, it simply never visited
that index.

The loop now walks `"${!ENABLED_LIBRARIES[@]}"`, the indices that exist. This is the net:
it reads the delivered AAR, not the loop that was supposed to fill it.

WHAT THIS REFUSES
-----------------
  1. an AAR with no licence file at all -- the copy failed silently
  2. an AAR shipping a known third-party native library without its licence
     (`libwhisperkit.so` without `license_whisper.txt`)
  3. an empty licence file

Usage: check-licenses.py <aar>
"""

import os
import re
import sys
import zipfile

# native library shipped -> the licence it makes mandatory.
# The FFmpeg libraries (libav*, libsw*) are covered by license.txt itself; what
# matters here is what WE add on top.
EXIGENCES = {
    "libwhisperkit.so": ("license_whisper.txt", "whisper.cpp / ggml (MIT)"),
}

# These come from the NDK or from our own code: nothing to attribute.
NOTRES = {"libffmpegkit.so", "libffmpegkit_abidetect.so", "libc++_shared.so"}


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    aar = sys.argv[1]
    if not os.path.exists(aar):
        print(f"::error::no AAR at {aar}")
        return 1

    with zipfile.ZipFile(aar) as z:
        noms = z.namelist()
        licences = {
            os.path.basename(n): z.getinfo(n).file_size
            for n in noms
            if re.match(r"res/raw/license.*\.txt$", n)
        }
        natives = sorted({os.path.basename(n) for n in noms if n.endswith(".so")})

    print(f"{os.path.basename(aar)}")
    print(f"  native libraries : {len(natives)}")
    print(f"  licence files    : {len(licences)}")

    failures = []

    if not licences:
        failures.append(
            "no res/raw/license*.txt at all: the licence copy produced nothing"
        )

    for nom, taille in sorted(licences.items()):
        if taille == 0:
            failures.append(f"{nom} is empty")

    for so in natives:
        if so in NOTRES:
            continue
        exige = EXIGENCES.get(so)
        if exige is None:
            continue
        fichier, quoi = exige
        if fichier not in licences:
            failures.append(
                f"{so} is shipped, but res/raw/{fichier} is missing -- {quoi} requires its"
                " notice to accompany the binary"
            )
        else:
            print(f"  {so} -> {fichier} ({licences[fichier]} octets)")

    if failures:
        for e in failures:
            print("::error::" + e)
        return 1
    print("OK: every third-party library shipped carries its licence in the AAR.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
