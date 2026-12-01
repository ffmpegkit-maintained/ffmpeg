#!/usr/bin/env python3
"""What we pin, against the mirror we fetch from, against upstream FFmpeg.

MEASURED, 2026-12-01
--------------------
Nothing watched these pins. Not a stale watcher -- no watcher at all. On that day:

    6.0 -> n6.1.6   mirror n6.1.6   upstream n6.1.6     current
    7.1 -> n7.1.5   mirror n7.1.5   upstream n7.1.5     current
    8.1 -> n8.1.3   mirror n8.1.3   upstream n8.1.4     the MIRROR is behind

TWO DIFFERENT DELAYS, AND CONFLATING THEM WOULD BE WORSE THAN NOT LOOKING
-------------------------------------------------------------------------
  * we are behind the mirror -> we bump a pin, it is our move
  * the mirror is behind upstream -> no pin we can write fixes it. The sources come
    from arthenica/FFmpeg; when it lags, an upstream security release is simply out of
    reach until it syncs, or until someone decides to fetch upstream directly.

Reporting only the first would read as "all current" on the exact day a security release
exists and we cannot take it. So both are reported, and named differently.

⚠️ WHAT THIS DOES NOT DO: it compares version NUMBERS. A tag that exists is not a tag
that carries a fix, and a pin that matches is not a binary that was rebuilt from it --
`docs/CORRESPONDING-SOURCE.md` is what ties a published artifact to a revision.
"""

import io
import json
import os
import re
import sys
import urllib.request

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(ICI)
LIGNES = ("6.0", "7.1", "8.1")
MIROIR = "arthenica/FFmpeg"
AMONT = "FFmpeg/FFmpeg"


def tags(depot):
    out, page = [], 1
    while page <= 3:
        req = urllib.request.Request(
            f"https://api.github.com/repos/{depot}/tags?per_page=100&page={page}"
        )
        req.add_header("Accept", "application/vnd.github+json")
        for v in ("GH_TOKEN", "GITHUB_TOKEN"):
            if os.environ.get(v):
                req.add_header("Authorization", "Bearer " + os.environ[v])
                break
        with urllib.request.urlopen(req, timeout=30) as r:
            lot = json.load(r)
        if not lot:
            break
        out += [t["name"] for t in lot]
        page += 1
    return out


def cle(t):
    return [int(x) for x in re.findall(r"\d+", t)]


def dernier(liste, prefixe):
    """Latest tag of the n<major>.<minor>.x family the pin belongs to."""
    fam = [t for t in liste if re.fullmatch(re.escape(prefixe) + r"\.\d+", t)]
    return max(fam, key=cle) if fam else None


def pin(ligne):
    p = os.path.join(RACINE, f"android-{ligne}-lts", "scripts", "source.sh")
    s = io.open(p, encoding="utf-8", errors="replace").read()
    bloc = re.search(r"^  ffmpeg\)\n(.*?)\n\s*;;", s, re.S | re.M)
    if not bloc:
        return None
    m = re.search(r'SOURCE_ID="([^"]+)"', bloc.group(1))
    return m.group(1) if m else None


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        tm, ta = tags(MIROIR), tags(AMONT)
    except Exception as e:
        print(f"::error::cannot read the tag lists: {e}")
        return 1

    notres, miroirs = [], []
    print(f"{'line':<6}{'pinned':<12}{'mirror':<12}{'upstream':<12}")
    for l in LIGNES:
        p = pin(l)
        if not p:
            print(f"{l:<6}{'unreadable':<12}")
            notres.append(f"`{l}`: no SOURCE_ID could be read from scripts/source.sh")
            continue
        base = ".".join(p.split(".")[:2])  # n8.1.3 -> n8.1
        dm, da = dernier(tm, base), dernier(ta, base)
        print(f"{l:<6}{p:<12}{dm or '-':<12}{da or '-':<12}")

        if dm and cle(dm) > cle(p):
            notres.append(
                f"`{l}` pins {p}; the mirror ({MIROIR}) already publishes **{dm}**. "
                f"This one is ours to bump."
            )
        if da and dm and cle(da) > cle(dm):
            miroirs.append(
                f"`{l}`: upstream publishes **{da}**, the mirror stops at {dm}. "
                f"No pin fixes this -- the sources come from the mirror. Either it "
                f"syncs, or taking {da} means fetching upstream directly, which is a "
                f"decision about where a published LGPL artifact's sources come from."
            )

    print()
    lignes = []
    if notres:
        lignes.append("**Behind the mirror — ours to act on**")
        lignes += ["- " + x for x in notres]
    if miroirs:
        if lignes:
            lignes.append("")
        lignes.append("**The mirror is behind upstream — not fixable by a pin**")
        lignes += ["- " + x for x in miroirs]

    if lignes:
        texte = "\n".join(lignes)
        print(re.sub(r"[`*]", "", texte))
        chemin = os.environ.get("GITHUB_OUTPUT")
        if chemin:
            with io.open(chemin, "a", encoding="utf-8") as f:
                f.write("retard=true\n")
                f.write("rapport<<FIN\n" + texte + "\nFIN\n")
        return 1

    print("OK: every line pins the latest tag its mirror and upstream publish.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
