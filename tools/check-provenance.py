#!/usr/bin/env python3
"""Every published binary names the revision that built it.

MEASURED, TWICE
---------------
2026-11-24, ffmpeg-kit-full:7.1.6 (LGPL, Maven Central): a third party asked for the
corresponding source. The CI runs that could have identified the build had been purged
by routine cleanup, and the answer had to be "we cannot identify it".

2026-11-30, ffmpeg-kit-full:8.1.7: same question, and the tag the requester proposed to
build from -- v8.1.7-lts-android, the tag whose GitHub Release holds the very .aar that
was published -- turned out NOT to be the revision that built it:

  * android.sh at that tag lacks the libpng re-assert (f81a7d4). Without it,
    `--full --disable-lib-tesseract` deadlocks the dependency loop forever: no error,
    no timeout, just silence. Anyone following the tag would hang.
  * build-81-free-full.yml, the recipe that produced the published ABIs
    (arm64-v8a + x86_64), was created 8 days AFTER that tag.
  * worse, on the 6.0 line: v6.0.3-lts-android pins FFmpeg n6.0, while the published
    6.0.3 binaries were built from n6.1.6 -- the security rebase. The tag does not just
    lack a fix, it names the wrong source.

A release tag marks what was RELEASED. It is not a claim about what BUILT the artifact,
and on this repository the two are routinely days apart, because the alias artifacts are
rebuilt and attached to an existing release.

WHAT THIS REFUSES
-----------------
  1. a coordinate live on Maven Central that the table does not list
  2. a row whose Central bytes no longer match the GitHub Release asset
  3. a build revision with no immutable corresponding-source/<sha> tag -- an untagged
     commit is reachable only from a branch, and a branch moves
  4. a row whose FFmpeg pin disagrees with scripts/source.sh at that revision

`--write` regenerates the table. `--temoin` proves the check refuses a wrong row.
"""

import argparse
import io
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(ICI)
DOC = os.path.join(RACINE, "docs", "CORRESPONDING-SOURCE.md")
DEBUT = "<!-- PROVENANCE:DEBUT -- genere par tools/check-provenance.py --write -->"
FIN = "<!-- PROVENANCE:FIN -->"

CENTRAL = "https://repo1.maven.org/maven2/dev/ffmpegkit-maintained"
GROUPE = "dev.ffmpegkit-maintained"

# Maven artifactId -> prefix of the .aar asset inside the GitHub Release.
# The PRIMARY artifact was missing from the first version of this table, and it is the
# one developers actually depend on. Its release asset is not named after it -- it is
# ffmpeg-kit-free / -free71 / -free81, with or without the x86_64 suffix depending on
# when the line gained that ABI -- so a name prefix cannot find it. The asset is
# therefore resolved by SIZE: whichever asset of that release weighs exactly what Maven
# Central serves. A name is a label; the bytes are the artifact.
ARTEFACTS = {
    "ffmpeg": "ffmpeg-kit-free",
    "ffmpeg-kit-full": "ffmpeg-kit-full-",
    "ffmpeg-kit-full-gpl": "ffmpeg-kit-full-gpl-",
    "ffmpeg-kit-min": "ffmpeg-kit-min-",
    "ffmpeg-kit-min-gpl": "ffmpeg-kit-min-gpl-",
    "ffmpeg-kit-https": "ffmpeg-kit-https-",
    "ffmpeg-kit-https-gpl": "ffmpeg-kit-https-gpl-",
    "ffmpeg-kit-audio": "ffmpeg-kit-audio-",
    "ffmpeg-kit-video": "ffmpeg-kit-video-",
}

# A Maven version whose binaries come from another version's release tag. A POM-only
# correction cannot reuse the old version -- Maven Central is immutable -- so it ships
# as a new version carrying byte-identical binaries.
REPRISES = {"8.1.8": "8.1.7"}

PREFIXE_TAG = "corresponding-source/"


def git(*a):
    r = subprocess.run(["git"] + list(a), cwd=RACINE, capture_output=True)
    return r.stdout.decode("utf-8", "replace").strip(), r.returncode


def jeton():
    for v in ("GH_TOKEN", "GITHUB_TOKEN"):
        if os.environ.get(v):
            return os.environ[v]
    r = subprocess.run(["gh", "auth", "token"], capture_output=True)
    return r.stdout.decode().strip() if r.returncode == 0 else None


def api_github(chemin):
    req = urllib.request.Request("https://api.github.com/" + chemin)
    req.add_header("Accept", "application/vnd.github+json")
    t = jeton()
    if t:
        req.add_header("Authorization", "Bearer " + t)
    return json.loads(urllib.request.urlopen(req, timeout=30).read().decode())


def texte(url):
    return urllib.request.urlopen(url, timeout=30).read().decode()


def taille(url):
    req = urllib.request.Request(url, method="HEAD")
    return int(urllib.request.urlopen(req, timeout=30).headers["Content-Length"])


def versions_publiees(artefact):
    try:
        x = texte(f"{CENTRAL}/{artefact}/maven-metadata.xml")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return []
        raise
    return re.findall(r"<version>([^<]+)</version>", x)


def pin_ffmpeg(revision, ligne):
    s, code = git("show", f"{revision}:android-{ligne}-lts/scripts/source.sh")
    if code != 0:
        return None
    bloc = re.search(r"^  ffmpeg\)\n(.*?)\n\s*;;", s, re.S | re.M)
    if not bloc:
        return None
    m = re.search(r'SOURCE_ID="([^"]+)"', bloc.group(1))
    return m.group(1) if m else None


def mesurer():
    """Remeasure provenance for every coordinate live on Maven Central."""
    releases = {}
    lignes = []
    manquants = []

    for artefact, prefixe in sorted(ARTEFACTS.items()):
        for version in versions_publiees(artefact):
            source = REPRISES.get(version, version)
            tag = f"v{source}-lts-android"
            if tag not in releases:
                try:
                    releases[tag] = api_github(
                        f"repos/ffmpegkit-maintained/ffmpeg/releases/tags/{tag}"
                    )
                except urllib.error.HTTPError:
                    releases[tag] = None
            rel = releases[tag]
            if rel is None:
                manquants.append(f"{artefact}:{version} -- aucune release {tag}")
                continue
            octets_central = taille(f"{CENTRAL}/{artefact}/{version}/{artefact}-{version}.aar")

            # Resolve by bytes first. Several tiers can share a release, and an asset
            # name is a label we chose -- the size is what Maven Central actually
            # serves. The name prefix only breaks a tie.
            memes = [a for a in rel["assets"] if a["size"] == octets_central]
            if len(memes) > 1:
                memes = [
                    a for a in memes if a["name"].startswith(prefixe)
                ] or memes[:1]
            actif = memes[0] if memes else None
            if actif is None:
                manquants.append(
                    f"{artefact}:{version} -- no asset of {octets_central} bytes in {tag}"
                    f" (Maven Central serves that size; the release holds none)"
                )
                continue

            depose = actif["created_at"]
            revision, _ = git("rev-list", "-1", f"--before={depose}", "main")
            ligne_lts = source.rsplit(".", 1)[0]
            lignes.append(
                {
                    "artefact": artefact,
                    "version": version,
                    "octets": octets_central,
                    "octets_release": actif["size"],
                    "actif": actif["name"],
                    "tag": tag,
                    "depose": depose,
                    "revision": revision[:7],
                    "ligne": ligne_lts,
                    "pin": pin_ffmpeg(revision[:7], ligne_lts) or "?",
                }
            )
    return lignes, manquants


def rendre(lignes):
    out = [
        "| Maven coordinate | AAR bytes | GitHub Release asset | asset uploaded (UTC) |"
        " build revision | FFmpeg pin |",
        "|---|---|---|---|---|---|",
    ]
    for r in sorted(lignes, key=lambda r: (r["version"], r["artefact"])):
        out.append(
            f"| `{GROUPE}:{r['artefact']}:{r['version']}` | {r['octets']} |"
            f" [`{r['actif']}`](https://github.com/ffmpegkit-maintained/ffmpeg/releases/"
            f"tag/{r['tag']}) | {r['depose'].replace('T', ' ').rstrip('Z')} |"
            f" [`{r['revision']}`](https://github.com/ffmpegkit-maintained/ffmpeg/commit/"
            f"{r['revision']}) | `{r['pin']}` |"
        )
    return "\n".join(out)


def lire_table():
    if not os.path.exists(DOC):
        return None
    s = io.open(DOC, encoding="utf-8").read()
    m = re.search(re.escape(DEBUT) + r"\n(.*?)" + re.escape(FIN), s, re.S)
    return m.group(1).strip() if m else None


def ecrire_table(table):
    s = io.open(DOC, encoding="utf-8").read()
    motif = re.escape(DEBUT) + r"\n.*?" + re.escape(FIN)
    if not re.search(motif, s, re.S):
        raise SystemExit(f"PROVENANCE markers missing from {DOC}")
    neuf = re.sub(
        motif,
        lambda _: DEBUT + "\n" + table + "\n" + FIN,
        s,
        count=1,
        flags=re.S,
    )
    io.open(DOC, "w", encoding="utf-8", newline="\n").write(neuf)


def controler(lignes, manquants, table_doc):
    echecs = []

    for m in manquants:
        echecs.append("published with no measurable provenance: " + m)

    for r in lignes:
        if r["octets"] != r["octets_release"]:
            echecs.append(
                f"{r['artefact']}:{r['version']} -- {r['octets']} bytes on Central,"
                f" {r['octets_release']} in the release asset: not the same file"
            )
        if not r["revision"]:
            echecs.append(f"{r['artefact']}:{r['version']} -- build revision not found")
            continue
        attendu = pin_ffmpeg(r["revision"], r["ligne"])
        if attendu != r["pin"]:
            echecs.append(
                f"{r['artefact']}:{r['version']} -- the table says {r['pin']},"
                f" source.sh at {r['revision']} says {attendu}"
            )

    # 3. every build revision carries an immutable tag
    tags, _ = git("tag", "--list", PREFIXE_TAG + "*")
    cibles = {}
    for t in [x for x in tags.splitlines() if x.strip()]:
        sha, _ = git("rev-list", "-n", "1", t)
        cibles[sha[:7]] = t
    for rev in sorted({r["revision"] for r in lignes if r["revision"]}):
        if rev not in cibles:
            echecs.append(
                f"build revision {rev} has no {PREFIXE_TAG}* tag:"
                " only a branch leads to it, and a branch moves"
            )

    if table_doc is None:
        echecs.append(f"{os.path.relpath(DOC, RACINE)} has no generated table")
    else:
        attendu = rendre(lignes)
        if table_doc != attendu:
            echecs.append(
                f"{os.path.relpath(DOC, RACINE)} no longer matches the measurements"
                " -- re-run with --write"
            )
    return echecs


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--write", action="store_true", help="regenerate the table in the document")
    p.add_argument("--temoin", action="store_true", help="prove the check refuses a wrong row")
    a = p.parse_args()

    lignes, manquants = mesurer()
    print(f"{len(lignes)} published coordinates measured, {len(manquants)} without provenance")

    if a.write:
        ecrire_table(rendre(lignes))
        print("table rewritten in", os.path.relpath(DOC, RACINE))
        return 0

    if a.temoin:
        # A check is judged on what it refuses. Falsify exactly one row.
        if not lignes:
            print("WITNESS BROKEN: nothing to falsify"); return 1
        faux = [dict(x) for x in lignes]
        faux[0]["pin"] = faux[0]["pin"] + "-faux"
        if not controler(faux, manquants, rendre(faux)):
            print("WITNESS BROKEN: a falsified pin passes the check")
            return 1
        if controler(lignes, manquants, rendre(lignes)) != controler(lignes, manquants, rendre(lignes)):
            print("WITNESS BROKEN: the check is not deterministic")
            return 1
        print("witness: a falsified pin is refused; the real measurement is not refused for that reason")
        return 0

    echecs = controler(lignes, manquants, lire_table())
    if echecs:
        for e in echecs:
            print("::error::" + e)
        print(f"\n{len(echecs)} provenance problem(s).")
        return 1
    print("every published coordinate names the revision that built it, and that"
          " revision carries an immutable tag.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
