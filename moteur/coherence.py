"""Cohérence des personnages avec le dialogue (règle du 19 décembre 2026, demande de l'auteur : « crée une règle pour que ce genre de
problème n'arrive plus »).

Cas d'origine, « Généalogie » : la mère dit deux fois « Oui je suis ta mère » et elle était dessinée en grand homme chauve de
15 ans, le bébé en fille de 35 ans dans la fiche de tournage. La voix (un seul doubleur pour les deux rôles), l'image (dessin animé)
et l'IA s'étaient trompées, alors que le DIALOGUE disait tout.

Règle : ce que le dialogue dit de chaque personnage est un FAIT qui passe avant les témoins de la voix et de l'image, sauf choix de
l'auteur :
  - ce qu'il dit être : « je suis ta mère / ton père / ta sœur / ton fils… » (force 3) ;
  - ce que l'autre lui dit qu'il est : « t'es mon fils », « tu es ma fille », « c'est toi ma mère » (force 3) ;
  - comment l'autre l'appelle, seulement en vrai appel : en fin de phrase (« merci maman »), ou en début de phrase suivi de
    « tu / vous / ton… » (« Papa, tu viens ? ») ; « Papa, c'est mon fils » parle de papa, pas à lui (force 1).
On en tire : homme / femme (décidé seulement avec 3 points d'avance), et l'âge : parent ≥ 30 ans, grand-parent ≥ 60, enfant d'un
parent présent au moins 18 ans plus jeune que lui.
Servi à trois endroits : le casting avant le dessin (`studio.genre_voix`, âge du casting), la fiche de tournage
(`fiche_tournage.controle_regles`) et le contrôle de la vidéo finie (`verif_finale` : point grave « cohérence des personnages »,
corrigé sans IA ni décor neuf par le compte rendu, comme « voix et dessin »). COHERENCE=0 pour couper.
"""
import os
import re

# lien -> (genre, rôle familial)
LIENS = {"mere": ("f", "parent"), "maman": ("f", "parent"), "pere": ("h", "parent"), "papa": ("h", "parent"),
         "grand-mere": ("f", "grand"), "mamie": ("f", "grand"), "grand-pere": ("h", "grand"), "papy": ("h", "grand"),
         "fils": ("h", "enfant"), "fille": ("f", "enfant"), "fiston": ("h", "enfant"),
         "soeur": ("f", "fratrie"), "frere": ("h", "fratrie"), "femme": ("f", "couple"), "mari": ("h", "couple"),
         "copine": ("f", "couple"), "copain": ("h", "couple"), "tante": ("f", "oncle"), "oncle": ("h", "oncle"),
         "madame": ("f", None), "monsieur": ("h", None)}
_MOTS = r"(m[èe]re|maman|p[èe]re|papa|grand-m[èe]re|mamie|grand-p[èe]re|papy|fils|fille|s(?:œ|oe)ur|fr[èe]re|femme|mari|copine|copain|tante|oncle)"
SOI = re.compile(r"\bje suis (?:ta|ton|votre) " + _MOTS + r"\b")                       # ce qu'il dit être
TOI = re.compile(r"\b(?:t'es|tu es|vous [êe]tes|c'est toi) (?:ma|mon|notre) " + _MOTS + r"\b")   # ce que l'autre lui dit qu'il est
_DEUX = r"\b(tu|t'|te|toi|vous|ton|ta|tes|votre|vos)\b"
APPEL_FIN = re.compile(r"[,\s](maman|papa|mamie|papy|fiston|madame|monsieur|mon fils|ma fille)\s*[.!?…]*\s*$")
AVANT_ATTRIBUT = {"c'est", "est", "es", "suis", "mon", "ma", "ton", "ta", "son", "sa", "le", "la", "du", "de", "des", "au", "à", "a",
                  "notre", "votre", "leur", "un", "une", "ce", "cette", "était", "sera"}
APPEL_DEBUT = re.compile(r"^(?:eh |oh |mais |bah )?(maman|papa|mamie|papy|fiston|madame|monsieur|mon fils|ma fille)\s*,\s*(.*)$")


def actif():
    return os.environ.get("COHERENCE", "1") != "0"


def _nu(m):
    m = m.lower().replace("è", "e").replace("œ", "oe").replace("ma fille", "fille").replace("mon fils", "fils")
    return {"soeur": "soeur"}.get(m, m)


def _phrases(t):
    return [p.strip() for p in re.split(r"(?<=[.!?…])\s+", str(t or "").lower()) if p.strip()]


def faits(sk):
    """{rôle: {"genre": "h"/"f"/None, "force": écart de points, "liens": [rôles familiaux], "votes": {"h": n, "f": n}}}."""
    reps = [r for r in sk.get("repliques") or [] if r.get("p") not in (None, "narrateur") and not r.get("_hors_champ")]
    roles = list(dict.fromkeys(r["p"] for r in reps))
    out = {r: {"votes": {"h": 0, "f": 0}, "liens": []} for r in roles}
    if not actif() or len(roles) < 1: return {}

    def note(role, mot, force):
        g, lien = LIENS.get(_nu(mot), (None, None))
        if role not in out: return
        if g: out[role]["votes"][g] += force
        if lien and force >= 3: out[role]["liens"].append(lien)

    for r in reps:
        autres = [x for x in roles if x != r["p"]]
        for ph in _phrases(r.get("t")):
            for m in SOI.findall(ph): note(r["p"], m, 3)
            if len(autres) == 1:                                           # (à 3 personnages et plus, on ne sait pas à qui il parle)
                for m in TOI.findall(ph): note(autres[0], m, 3)
                mf = APPEL_FIN.search(ph)
                if mf:
                    avant = ph[:mf.start() + 1].rstrip().split()
                    virgule = ph[mf.start()] == ","
                    attribut = bool(avant) and avant[-1].strip(",") in AVANT_ATTRIBUT   # « c'est mon fils », « le papa » : pas un appel
                    if (virgule or " " not in mf.group(1)) and not (attribut and not virgule): note(autres[0], mf.group(1), 1)
                md = APPEL_DEBUT.match(ph)
                if md and re.search(_DEUX, md.group(2)): note(autres[0], md.group(1), 1)
    for r, d in out.items():
        h, f = d["votes"]["h"], d["votes"]["f"]
        d["genre"] = ("h" if h > f else "f") if abs(h - f) >= 3 else None
        d["force"] = abs(h - f)
    return out


def bornes_age(F, ages):
    """Âge permis de chaque rôle d'après les liens : {rôle: (min, max)}. ages = âges actuels (pour l'enfant d'un parent présent)."""
    b = {}
    for r, d in (F or {}).items():
        lo, hi = 0, 120
        if "parent" in d.get("liens", []): lo = max(lo, 30)
        if "grand" in d.get("liens", []): lo = max(lo, 60)
        if "couple" in d.get("liens", []): lo = max(lo, 18)
        b[r] = [lo, hi]
    for r, d in (F or {}).items():                                         # enfant d'un parent présent : 18 ans de moins au moins
        if "enfant" in d.get("liens", []):
            for r2, d2 in F.items():
                if r2 != r and ("parent" in d2.get("liens", []) or "grand" in d2.get("liens", [])):
                    a2 = max(float(ages.get(r2) or 40), b[r2][0])
                    b[r][1] = min(b[r][1], max(3, a2 - 18))
    return {r: tuple(v) for r, v in b.items()}


def age_corrige(age, borne):
    """Âge ramené dans sa borne (None si rien à changer)."""
    if not borne or age is None: return None
    lo, hi = borne
    if age < lo: return lo + 10 if lo >= 30 else lo
    if age > hi: return max(3, hi - 2) if hi < 18 else hi
    return None


def ecarts(sk, fiches):
    """Contrôle de la vidéo finie : [(rôle, champ, valeur dessinée, valeur voulue)] entre les personnages DESSINÉS (fiches : genre,
    age) et ce que dit le dialogue. Jamais contre un choix de l'auteur."""
    F = faits(sk)
    if not F: return []
    auteur = sk.get("_casting_auteur") or {}
    ages = {r: (fiches.get(r) or {}).get("age") for r in F}
    B = bornes_age(F, ages); out = []
    for r, d in F.items():
        f_ = fiches.get(r) or {}
        if f_.get("espece"): continue                                      # animal / objet qui parle : pas de genre ni d'âge humain
        if d.get("genre") and f_.get("genre") in ("h", "f") and f_["genre"] != d["genre"] and not (auteur.get(r) or {}).get("genre"):
            out.append((r, "genre", f_["genre"], d["genre"]))
        try: a = float(f_.get("age"))
        except (TypeError, ValueError): a = None
        nv = age_corrige(a, B.get(r))
        if nv is not None and not (auteur.get(r) or {}).get("age"): out.append((r, "age", a, nv))
    return out


def age_auteur(a):
    """Âge en nombre -> case du menu « Changer les personnages » (enfant, ado, adulte, senior)."""
    return "enfant" if a < 13 else "ado" if a < 18 else "adulte" if a < 60 else "senior"
