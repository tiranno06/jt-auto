"""Vrais essais comparatifs (audit du 18 décembre 2026, P15).

Avant : « Ce qui marche » comparait des moyennes de vues sur 4 à 11 vidéos, mélangeant heure, créateur, durée… impossible de conclure
(carton de fin 248 vues sur 11 vidéos contre 323 sur 10 ; anglais 644 sur 4 contre 308). Maintenant :
  - UNE chose testée à la fois par essai, tirée en ALTERNANCE (la variante la moins utilisée jusqu'ici), notée dans la fiche
    (sk["_essais"]) puis dans l'historique ("essais") ;
  - comparaison des vues au MÊME âge (courbes des 48 premières heures, episodes/courbes.json : 24 h, sinon les vues finales) ;
  - verdict seulement à partir de MINI vidéos de chaque côté ; « effet démontré » seulement si le test de Mann-Whitney (sans hypothèse
    sur la forme des vues) donne p < 0,05 ; sinon « pas de différence prouvée ».
Essais en cours (ESSAIS) : accroche de l'original / de l'IA, question finale à l'écran ou non. Le carton de fin garde son essai
(principal.fin_carte_essai) mais il est lu ici de la même façon. ESSAIS=0 pour couper (tout reste comme par défaut)."""
import json, math, os

ESSAIS = {"accroche": ("original", "ia"), "question": ("oui", "non")}
MINI = 15
NOMS = {"accroche": "Accroche : texte de l'original ou de l'IA", "question": "Question à l'écran à la fin", "fin_carte": "Carton « Abonne-toi » à la fin"}
ICI = os.path.dirname(os.path.abspath(__file__))


def _hist():
    try: return json.load(open(os.path.join(ICI, "..", "episodes", "historique.json"), encoding="utf-8"))
    except (OSError, ValueError): return []


def tirer(nom, sk, historique=None):
    """Variante à utiliser pour cet essai (la moins utilisée jusqu'ici), notée dans sk["_essais"]. None si les essais sont coupés."""
    if os.environ.get("ESSAIS", "1") == "0" or nom not in ESSAIS: return None
    if isinstance(sk.get("_essais"), dict) and nom in sk["_essais"]: return sk["_essais"][nom]
    h = historique if historique is not None else _hist()
    n = {v: 0 for v in ESSAIS[nom]}
    for e in h:
        v = (e.get("essais") or {}).get(nom) if isinstance(e.get("essais"), dict) else None
        if v in n: n[v] += 1
    v = min(ESSAIS[nom], key=lambda x: (n[x], ESSAIS[nom].index(x)))
    sk.setdefault("_essais", {})[nom] = v
    return v


def _vues_a(h, courbes, heures=24):
    c = (courbes or {}).get(h.get("fichier")) if isinstance(courbes, dict) else None
    pts = c.get("p") if isinstance(c, dict) else c                         # episodes/courbes.json : {fichier: {"p": [[heures, vues]…]}}
    if isinstance(pts, list) and pts:
        try:
            ok = [p for p in pts if float(p[0]) <= heures]
            if ok: return float(ok[-1][1])
        except (TypeError, ValueError, IndexError): pass
    return float(h["vues"]) if h.get("vues") is not None else None


def mann_whitney(a, b):
    """p (bilatéral, approximation normale avec correction des ex aequo)."""
    n1, n2 = len(a), len(b)
    if n1 < 2 or n2 < 2: return 1.0
    tout = sorted([(x, 0) for x in a] + [(x, 1) for x in b])
    rangs, i = {}, 0
    rg = [0.0] * len(tout); ties = 0.0
    while i < len(tout):
        j = i
        while j + 1 < len(tout) and tout[j + 1][0] == tout[i][0]: j += 1
        m = (i + j) / 2 + 1
        for k in range(i, j + 1): rg[k] = m
        t = j - i + 1; ties += t ** 3 - t; i = j + 1
    r1 = sum(r for r, (_, g) in zip(rg, tout) if g == 0)
    u = r1 - n1 * (n1 + 1) / 2
    mu = n1 * n2 / 2; N = n1 + n2
    sd = math.sqrt(n1 * n2 / 12 * ((N + 1) - ties / (N * (N - 1))))
    if sd == 0: return 1.0
    z = (abs(u - mu) - 0.5) / sd
    return min(1.0, math.erfc(max(0.0, z) / math.sqrt(2)))


def bilan(historique=None, courbes=None):
    """{essai: {"variantes": {v: [n, médiane]}, "verdict": texte}} pour le bloc « 📈 Ce qui marche »."""
    h = historique if historique is not None else _hist()
    if courbes is None:
        try: courbes = json.load(open(os.path.join(ICI, "..", "episodes", "courbes.json"), encoding="utf-8"))
        except (OSError, ValueError): courbes = {}
    out = {}
    for nom in list(ESSAIS) + ["fin_carte"]:
        g = {}
        for e in h:
            if e.get("publie") is not True or e.get("vues") is None: continue
            v = e.get("fin_carte") if nom == "fin_carte" else ((e.get("essais") or {}).get(nom) if isinstance(e.get("essais"), dict) else None)
            if v is None: continue
            x = _vues_a(e, courbes)
            if x is not None: g.setdefault(str(v), []).append(x)
        if not g: continue
        med = {v: sorted(l)[len(l) // 2] for v, l in g.items()}
        var = {v: [len(l), round(med[v])] for v, l in g.items()}
        if len(g) < 2 or min(len(l) for l in g.values()) < MINI:
            verdict = f"pas encore assez de vidéos (il en faut {MINI} de chaque côté)"
        else:
            (va, la), (vb, lb) = sorted(g.items(), key=lambda kv: -med[kv[0]])[:2]
            p = mann_whitney(la, lb)
            verdict = (f"effet démontré : « {va} » fait mieux (+{round(100 * (med[va] / max(1, med[vb]) - 1))} % de vues à 24 h)" if p < 0.05
                       else "pas de différence prouvée pour l'instant")
        out[NOMS.get(nom, nom)] = {"variantes": var, "verdict": verdict}
    return out
