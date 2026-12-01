#!/usr/bin/env python3
"""Chaque bibliotheque native livree a sa licence dans l'AAR.

MESURE DU 2026-12-01
--------------------
Les AAR payants 8.1 (Pro et Pro GPL, vendus sur Gumroad) embarquent
`jni/arm64-v8a/libwhisperkit.so` et **aucune licence whisper**. La licence MIT de
whisper.cpp exige que son avis de droit d'auteur accompagne toute copie
substantielle : un produit vendu partait sans.

La cause n'etait pas un oubli de redaction. Dans `android.sh`, la boucle qui copie les
licences vers `res/raw/` parcourait `{0..49}` -- une borne litterale -- alors que
`LIBRARY_WHISPER=92`. whisper etait la seule bibliotheque ajoutee apres le bloc Linux,
donc la seule a tomber hors de la boucle. Personne ne pouvait le voir dans le journal :
la boucle reussissait, elle ne visitait simplement pas cet indice.

La boucle parcourt desormais `"${!ENABLED_LIBRARIES[@]}"`, les indices qui existent.
Ceci est le filet : il lit l'AAR livre, pas la boucle censee l'avoir rempli.

CE QUE CECI REFUSE
------------------
  1. un AAR sans aucun fichier de licence -- la copie a echoue en silence
  2. un AAR qui porte une bibliotheque native tierce connue sans sa licence
     (`libwhisperkit.so` sans `license_whisper.txt`)
  3. un fichier de licence vide

Usage : check-licenses.py <aar>
"""

import os
import re
import sys
import zipfile

# bibliotheque native livree -> licence qu'elle rend obligatoire.
# Les bibliotheques FFmpeg (libav*, libsw*) sont couvertes par license.txt lui-meme ;
# ce qui compte ici, c'est ce que NOUS ajoutons par-dessus.
EXIGENCES = {
    "libwhisperkit.so": ("license_whisper.txt", "whisper.cpp / ggml (MIT)"),
}

# Ces bibliotheques viennent du NDK ou de notre propre code : rien a attribuer.
NOTRES = {"libffmpegkit.so", "libffmpegkit_abidetect.so", "libc++_shared.so"}


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    aar = sys.argv[1]
    if not os.path.exists(aar):
        print(f"::error::aucun AAR a {aar}")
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
    print(f"  bibliotheques natives : {len(natives)}")
    print(f"  fichiers de licence   : {len(licences)}")

    echecs = []

    if not licences:
        echecs.append(
            "aucun fichier res/raw/license*.txt : la copie des licences n'a rien produit"
        )

    for nom, taille in sorted(licences.items()):
        if taille == 0:
            echecs.append(f"{nom} est vide")

    for so in natives:
        if so in NOTRES:
            continue
        exige = EXIGENCES.get(so)
        if exige is None:
            continue
        fichier, quoi = exige
        if fichier not in licences:
            echecs.append(
                f"{so} est livre, mais res/raw/{fichier} manque -- {quoi} exige que son"
                " avis accompagne le binaire"
            )
        else:
            print(f"  {so} -> {fichier} ({licences[fichier]} octets)")

    if echecs:
        for e in echecs:
            print("::error::" + e)
        return 1
    print("OK : chaque bibliotheque tierce livree a sa licence dans l'AAR.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
