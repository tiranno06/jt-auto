"""P19 (audit du 18 décembre 2026) : la liste de TOUS les interrupteurs du robot (réglages « NOM=0 pour couper »), lue dans le code,
regroupée par fichier dans docs/interrupteurs.md. Un seul endroit pour savoir ce qui existe et où.

    python moteur/interrupteurs.py          # réécrit docs/interrupteurs.md
"""
import glob
import os
import re

ICI = os.path.dirname(os.path.abspath(__file__))
MOTIFS = (re.compile(r'os\.environ\.get\(\s*"([A-Z0-9_]+)"\s*,\s*"1"\s*\)\s*!=\s*"0"'),
          re.compile(r'\(\s*os\.environ\.get\(\s*"([A-Z0-9_]+)"\s*\)\s*or\s*"1"\s*\)\s*!=\s*"0"'),
          re.compile(r'os\.environ\.get\(\s*"([A-Z0-9_]+)"\s*,\s*"1"\s*\)\s*==\s*"0"'))


def lister(dossier=ICI):
    """{interrupteur: [fichiers]} (activés par défaut, coupés par « =0 »)."""
    out = {}
    for f in sorted(glob.glob(os.path.join(dossier, "**", "*.py"), recursive=True)):
        try:
            with open(f, encoding="utf-8") as fh: s = fh.read()
        except OSError: continue
        nom = os.path.relpath(f, dossier)
        for m in MOTIFS:
            for k in m.findall(s): out.setdefault(k, set()).add(nom)
    return {k: sorted(v) for k, v in sorted(out.items())}


def ecrire(chemin=os.path.join(ICI, "..", "docs", "interrupteurs.md")):
    L = lister()
    lignes = ["# Interrupteurs du robot", "",
              "Liste écrite par `python moteur/interrupteurs.py` (lue dans le code). Chaque réglage est **activé par défaut** ;",
              "le mettre à `0` (variable GitHub du même nom) coupe la fonction et le robot reprend l'ancien fonctionnement.", "",
              f"{len(L)} interrupteurs.", "", "| Réglage | Fichier(s) |", "|---|---|"]
    lignes += [f"| `{k}` | {', '.join(v)} |" for k, v in L.items()]
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    with open(chemin, "w", encoding="utf-8") as fh: fh.write("\n".join(lignes) + "\n")
    return len(L)


if __name__ == "__main__":
    print(f"{ecrire()} interrupteurs écrits dans docs/interrupteurs.md")
