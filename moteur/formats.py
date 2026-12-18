"""Le bon nombre de personnes et le bon type de scène (audit du 18 décembre 2026, P5).

Constats : « Repas piégé » (un homme seul joue la scène face caméra) dessiné à DEUX ; « Un élève trahit » : le prof, bien visible dans
l'original, mis en voix hors champ ; « Prénoms basques » : un MICRO-TROTTOIR (un intervieweur et une dizaine de passants) réduit à
3 personnages fixes, un seul « personnage » disant les phrases de plusieurs passants.
Gemini dit maintenant le FORMAT de la vidéo (video_ia.CONSIGNE : "format") ; ici :
  - « monologue » (une seule personne à l'image) : seul le personnage principal est dessiné, les autres voix restent entendues et
    sous-titrées, en voix hors champ ;
  - « dialogue » / « groupe » : une voix qui dit 3 répliques ou plus n'est jamais mise hors champ tant que l'original montre assez de
    monde (le prof revient à l'image) ;
  - « micro_trottoir » : l'intervieweur reste, les passants se succèdent sur UN personnage dont l'allure change à chaque nouveau passant
    (r["_passant"], sk["_micro_trottoir"] ; cartoon prend une variante de casting par passant : homme / femme d'après la voix).
FORMATS=0 pour couper."""
import os
from collections import Counter

FORMATS = ("dialogue", "monologue", "acteur_unique", "micro_trottoir", "appel", "groupe")


def journal(m): print(m, flush=True)


def lire(V):
    f = str((V or {}).get("format") or "").strip().lower().replace("-", "_").replace(" ", "_")
    return f if f in FORMATS else None


def appliquer(sk, V=None, journal=journal):
    """Range sk["doublage"]["format"] et adapte les personnages. Renvoie une courte description de ce qui a changé ("" sinon)."""
    if os.environ.get("FORMATS", "1") == "0": return ""
    if V is None:
        try: V = __import__("video_ia").DERNIER or {}
        except Exception: V = {}
    D = sk.get("doublage") if isinstance(sk.get("doublage"), dict) else None
    if D is None: return ""
    f = lire(V) or D.get("format")
    if not f: return ""
    D["format"] = f
    reps = sk.get("repliques") or []
    dessines = Counter(r.get("p") for r in reps if r.get("p") not in (None, "narrateur") and not r.get("_hors_champ"))
    nb_vus = D.get("nb_vus") or 0
    fait = ""
    if f == "monologue" and nb_vus <= 1 and len(dessines) >= 2:
        principal = dessines.most_common(1)[0][0]
        n = 0
        for r in reps:
            if r.get("p") not in (None, "narrateur", principal) and not r.get("_auteur"):
                r["_role_entendu"] = r["p"]; r["p"] = "narrateur"; r["_hors_champ"] = True; n += 1
        fait = f"monologue : un seul personnage dessiné, {n} réplique(s) d'une autre voix en voix hors champ"
    elif f in ("dialogue", "groupe", "acteur_unique"):
        caches = Counter(r.get("_role_entendu") for r in reps if r.get("_hors_champ") and r.get("_role_entendu"))
        rendus = []
        for ro, n in caches.items():
            if n >= 3 and (nb_vus > len(dessines) or f == "groupe"):
                for r in reps:
                    if r.get("_hors_champ") and r.get("_role_entendu") == ro:
                        r["p"] = ro; r.pop("_hors_champ", None)
                rendus.append(ro); dessines[ro] = n
        if rendus: fait = f"{f} : {', '.join(rendus)} remis à l'image (on le voit parler dans l'original)"
    elif f == "micro_trottoir":
        fait = micro_trottoir(sk, V)
    if fait: journal(f"  [équipe · scripte] ✔ format de la vidéo « {f} » : {fait}")
    return fait


def micro_trottoir(sk, V):
    """Un intervieweur (la lettre de Gemini qui parle le plus) et des passants : chaque autre lettre de Gemini = un passant. Toutes les
    répliques des passants vont sur un seul personnage ("invite"), numérotées par passant (r["_passant"])."""
    reps = sk.get("repliques") or []
    ph = V.get("_ph") or []
    lettres = []
    for x in V.get("phrases") or []:
        try:
            n = int(x.get("n")); L = str(x.get("qui") or "").strip().upper()[:1]
            if L and 0 <= n < len(ph): lettres.append((ph[n][0], ph[n][1], L))
        except (TypeError, ValueError, AttributeError): continue
    if not lettres: return ""
    inter = Counter(L for _, _, L in lettres).most_common(1)[0][0]
    ordre = []
    for _, _, L in sorted(lettres):
        if L != inter and L not in ordre: ordre.append(L)
    if len(ordre) < 2: return ""
    # rôle de l'intervieweur : celui qui recouvre le plus les phrases de sa lettre
    cpt = Counter()
    for a, b, L in lettres:
        if L != inter: continue
        for r in reps:
            if r.get("_deb") is None or r.get("p") in (None, "narrateur"): continue
            o = min(float(b), float(r["_fin"])) - max(float(a), float(r["_deb"]))
            if o > 0: cpt[r["p"]] += o
    if not cpt: return ""
    role_inter = cpt.most_common(1)[0][0]
    role_passant = next((x for x in ("invite", "envoyee", "presentateur") if x != role_inter), "invite")
    n = 0
    for r in reps:
        if r.get("p") in (None, "narrateur") or r.get("_auteur") or r.get("_deb") is None: continue
        best, Lb = 0.0, None
        for a, b, L in lettres:
            o = min(float(b), float(r["_fin"])) - max(float(a), float(r["_deb"]))
            if o > best: best, Lb = o, L
        if Lb is None or Lb == inter:
            if r["p"] != role_inter and Lb == inter: r["p"] = role_inter
            continue
        r["p"] = role_passant; r["_passant"] = ordre.index(Lb); n += 1
    sk["_micro_trottoir"] = {"role": role_passant, "intervieweur": role_inter, "passants": len(ordre)}
    return f"{role_inter} interroge {len(ordre)} passants qui se succèdent ({n} réplique(s))"


# ------------------------------------------------------------------ rendu : une allure par passant
COULEURS = [(200, 70, 60), (60, 120, 200), (230, 180, 60), (90, 160, 90), (150, 90, 170), (240, 140, 60), (70, 70, 80), (200, 200, 210)]
CHEVEUX = [(40, 30, 25), (120, 80, 40), (200, 170, 110), (90, 90, 95), (160, 60, 40), (30, 30, 35)]


def variantes(fiche, costume, sk, sig_hz=None):
    """[(fiche, costume)] pour chaque passant : genre d'après la hauteur de sa voix (≥ 175 Hz = femme), cheveux et haut différents."""
    import copy
    M = sk.get("_micro_trottoir") or {}
    out = []
    for k in range(int(M.get("passants") or 0)):
        f = copy.deepcopy(fiche or {}); c = copy.deepcopy(costume or {})
        hz = (sig_hz or {}).get(k)
        if hz:
            f["genre"] = "f" if hz >= 175 else "h"
            if f["genre"] == "f": f["barbe"] = "aucune"
        f["c_cheveux"] = list(CHEVEUX[k % len(CHEVEUX)]); c["c_cheveux"] = f["c_cheveux"]
        f["cheveux"] = ("long", "carre", "queue", "ondule", "chignon", "boucles")[k % 6] if f.get("genre") == "f" else ("court", "rase", "boucles", "raie", "herisse")[k % 5]
        c["cheveux"] = f["cheveux"]; c["c_haut"] = COULEURS[k % len(COULEURS)]
        f["lunettes"] = "rondes" if k % 3 == 1 else None
        out.append((f, c))
    return out


def hauteurs_passants(sk, sig, sr):
    """{passant: Hz médian} sur le son (pour homme / femme)."""
    import numpy as np, locuteurs
    if sig is None: return {}
    t, f0 = locuteurs.f0_trames(sig, sr)
    out = {}
    for r in sk.get("repliques") or []:
        if r.get("_passant") is None or r.get("_deb") is None: continue
        k = (t >= float(r["_deb"])) & (t <= float(r["_fin"])) & locuteurs.parle(f0)
        if k.sum() > 10: out.setdefault(r["_passant"], []).extend(f0[k].tolist())
    return {p: float(np.median(v)) for p, v in out.items()}
