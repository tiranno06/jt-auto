"""P9 (audit du 18 décembre 2026) : celui qui écoute réagit même quand la fiche de tournage n'a rien prévu.

Règles simples, sans IA, au mot exact quand on le retrouve :
- insulte / mot vexant -> « choque » ;
- question posée à l'autre -> « sceptique » (il réfléchit) ;
- chute (dernière réplique, réplique marquée chute) -> « rire » ou « yeux_au_ciel » ;
- cri (« ! » répétés, majuscules, « arrête », « tais-toi ») -> « choque » (sursaut) ;
- aveu gênant (« j'avoue », « en vrai », « désolé ») -> « gene ».
Jamais par-dessus une réaction déjà prévue par la fiche pour cette réplique. REACTIONS_AUTO=0 pour couper.
"""
import os
import re
import unicodedata

INSULTES = ("idiot", "debile", "con", "conne", "nul", "nulle", "bouffon", "boloss", "moche", "gros", "grosse", "abruti", "cretin",
            "imbecile", "naze", "ringard", "menteur", "menteuse", "pathetique", "mytho", "clochard", "batard", "tocard")
CRIS = ("arrete", "tais-toi", "taistoi", "degage", "sors", "stop", "quoi")
GENE = ("j'avoue", "javoue", "desole", "desolee", "pardon", "oups", "enfaite", "bon bah")


# (point 13, 25 décembre 2026) mots qui font réagir n'importe qui ; seulement ce qui est DIT
FORTS = [("mains_bouche", ("mort", "morte", "decede", "enceinte", "trompe", "trompee", "cancer", "hopital", "accident", "police", "divorce", "largue", "larguee", "quitte", "vire", "viree")),
         ("choque", ("euros", "balles", "mille", "million", "millions", "milliard")),
         ("sourire_coin", ("aime", "adore", "mignon", "mignonne", "magnifique", "genial", "bravo", "merci")),
         ("rire", ("haha", "mdr", "ahah", "hihi")),
         ("poings_serres", ("ta faute", "a cause de toi", "tu mens", "t'es serieux", "t'es serieuse", "ferme-la", "ta gueule")),
         ("hoche", ("d'accord", "voila", "tu vois", "t'inquiete", "promis", "exactement", "bien sur", "ok"))]
SUITES = ("hoche", "sceptique", "sourire_coin", "bras_croises", "hoche", "soupir")   # longue réplique sans mot fort : il écoute vraiment


def vivante(): return os.environ.get("ECOUTE_VIVANTE", "1") != "0"


def _nu(t):
    t = unicodedata.normalize("NFD", str(t or "").lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def _mots(t):
    return re.findall(r"[a-z'\-]+", _nu(t))


def regle(texte, chute=False):
    """(réaction, mot déclencheur ou None) pour une réplique, ou (None, None)."""
    brut = str(texte or "")
    mots = _mots(brut)
    if not mots: return None, None
    for m in mots:
        if m.strip("'-") in INSULTES: return "choque", m
    if brut.count("!") >= 2 or (sum(c.isupper() for c in brut) >= 6 and sum(c.isupper() for c in brut) > 0.6 * sum(c.isalpha() for c in brut)):
        return "choque", None
    if mots[0] in CRIS and "!" in brut: return "choque", mots[0]
    nu = " ".join(mots)
    for g in GENE:
        if g in nu: return "gene", g.split()[0]
    if chute: return ("rire" if "?" not in brut else "yeux_au_ciel"), None
    if brut.rstrip().endswith("?"): return "sceptique", None
    if vivante():
        t = " " + nu + " "
        for reac, cles in FORTS:
            m = next((c for c in cles if " " + c + " " in t), None)
            if m: return reac, m.split()[-1]
    return None, None


def plan(reps, deja=(), roles_scene=None):
    """Liste de réactions {n, qui, reaction, mot} pour les répliques sans réaction prévue.
    reps : répliques (p, texte, chute, scene) ; deja : numéros de répliques qui ont déjà une réaction (fiche) ;
    roles_scene : {scene: [rôles présents]}."""
    if os.environ.get("REACTIONS_AUTO", "1") == "0": return []
    out, deja, avant = [], set(deja or ()), {}
    for i, r in enumerate(reps or []):
        if i in deja or r.get("p") in (None, "narrateur") or r.get("_prudent"): continue
        reac, mot = regle(r.get("texte"), chute=bool(r.get("chute")) or i == len(reps) - 1)
        if not reac and vivante() and len(_mots(r.get("texte"))) >= 6:     # jamais immobile pendant une longue réplique
            reac, mot = SUITES[i % len(SUITES)], None
        if not reac: continue
        presents = (roles_scene or {}).get(r.get("scene", 0)) or []
        autres = [x for x in presents if x != r.get("p")]
        if not autres: continue
        for qui in autres[:2]:
            if vivante() and avant.get(qui) == reac: reac_ = {"sceptique": "hoche", "choque": "gene", "rire": "sourire_coin"}.get(reac, "sceptique")   # pas deux fois de suite
            else: reac_ = reac
            avant[qui] = reac_; out.append({"n": i, "qui": qui, "reaction": reac_, "mot": mot})
    return out
