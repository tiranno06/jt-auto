"""Banc d'essai de « qui parle » (22 décembre 2026) : 29 vraies vidéos dont on sait QUI dit chaque mot (vérifié à l'image et au texte :
dessins animés, vraies personnes, 2 à 4 personnages, un seul doubleur ou voix différentes). tests/banc_fil/*.npz garde ce que la méthode
lit (instants des mots, plans de caméra, empreintes de voix), pas la vidéo : le banc tourne en 2 secondes. `python moteur/banc_fil.py`."""
import glob, itertools, json, os, sys
import numpy as np
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ICI)
DOSSIER = os.path.join(ICI, "..", "tests", "banc_fil")


def score(M, vrai, lab, plusieurs=False):
    """Part du temps de parole au bon personnage (meilleure correspondance une à une ; plusieurs : vérité par groupe homme / femme)."""
    vr = sorted({v for v in vrai if v}); ls = sorted({str(x) for x in lab}); C = {}; tot = 0.0
    for m, v, x in zip(M, vrai, lab):
        if v: p = max(0.05, min(0.6, m[1] - m[0])); tot += p; C[str(x), v] = C.get((str(x), v), 0) + p
    if plusieurs: return sum(max(C.get((x, v), 0) for v in vr) for x in ls) / tot
    n = max(len(ls), len(vr)); ls = ls + [None] * (n - len(ls))
    return max(sum(C.get((x, v), 0) for x, v in zip(pl, vr)) for pl in itertools.permutations(ls, len(vr))) / tot


def charger(f):
    z = np.load(f, allow_pickle=False); d = json.loads(str(z["mots"]))
    E = [e if np.abs(e).sum() else None for e in z["E"].astype(np.float32)]
    return dict(M=[tuple(m[:4]) for m in d["M"]], vrai=[m[4] for m in d["M"]], groupes=d["groupes"], T=z["T"].astype(float), lab=z["lab"].astype(int), E=E, nb=int(z["nb"]), A=z["A"].astype(np.float32) if "A" in z.files else None,
                V=z["V"].astype(np.float32) if "V" in z.files else None, B=[x if x.max() else None for x in z["B"].astype(np.float32)] if "B" in z.files else None)


def tout(journal=lambda m: None):
    import fil_unique as F
    R = {}
    for f in sorted(glob.glob(os.path.join(DOSSIER, "*.npz"))):
        c = charger(f); av = score(c["M"], c["vrai"], [m[3] for m in c["M"]], c["groupes"])
        out, i = F.fil(c["M"], c["T"], c["lab"], F.phrases(c["M"]), c["E"], c["nb"], c["A"], c["V"], c["B"])
        if out is not None and i["personnes"] > F.MAX_PERSONNES: out = None
        ap = score(c["M"], c["vrai"], out, c["groupes"]) if out else av
        R[os.path.basename(f)[:-4]] = (av, ap); journal(f"{os.path.basename(f)[:-4]:<24} {av:4.0%} -> {ap:4.0%}   {({k: v for k, v in i.items() if k != 'sur'}) if out else 'muette'}")
    journal(f"moyenne {np.mean([a for a, _ in R.values()]):.1%} -> {np.mean([b for _, b in R.values()]):.1%}")
    return R


if __name__ == "__main__": tout(print)
