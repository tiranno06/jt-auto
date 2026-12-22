"""Style « spectacle » : « Le décor réagit » (22 décembre 2026, choix de l'auteur sur maquette). Interrupteur SPECTACLE (0 par défaut).

Mêmes voix, mêmes gestes, mêmes bouches, mêmes places et mêmes textes que le style actuel : le dessinateur habituel (cartoon.py) calcule
toujours les poses, ce module les lisse puis les habille de pièces PEINTES (panoplie/), éclairées par le décor. Le décor suit la partition
de spectacle_voix.py. Au moindre souci (pièce absente, animal qui parle…) `preparer` renvoie None et la vidéo sort dans le style actuel."""
import json, math, os, zlib
import cv2, numpy as np
from scipy.ndimage import gaussian_filter1d as G1
import spectacle_catalogue as C, spectacle_voix as V
A = np.float32
DOSSIER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "panoplie")
ENCRE = np.array((.05, .035, .055), A)
_IM, _REP = {}, {}


def actif(): return (os.environ.get("SPECTACLE") or "0") == "1"
def variante(lieu, graine):
    """« salon » -> « salon », « salon_v2 »… selon la vidéo : les lieux fréquents ont plusieurs peintures."""
    n = V.lieu_peint(lieu); l = [x for x in [n] + [f"{n}_v{j}" for j in range(2, 9)] if n and existe(f"d_{x}_1")]
    return l[zlib.crc32(f"{graine}|{lieu}".encode()) % len(l)] if l else None


def a_ce_lieu(lieu): return actif() and existe(f"d_{V.lieu_peint(lieu)}_1")
def consigne():
    """Pour le jury et le contrôle final : ce qui est voulu dans ce style (rien si la vidéo est en style habituel)."""
    return ("\nSTYLE VOULU PAR L'AUTEUR, à ne jamais reprocher : personnages croquis de la chaîne à grosse tête, décor qui réagit aux voix (il passe du calme à la tempête, devient le lieu "
            "dont on parle, puis une image finale), apparitions géantes derrière eux, objets et particules au moment où on en parle.\n") if __import__("cartoon").RENDU_SPECT[0] else ""
def existe(n): return bool(n) and os.path.exists(f"{DOSSIER}/{n}.webp")
def borne(x, a=0., b=1.): return min(b, max(a, x))
def doux(a, b, t): u = borne((t - a) / max(1e-6, b - a)); return u * u * (3 - 2 * u)


def reperes(n):
    if not _REP: _REP.update(json.load(open(f"{DOSSIER}/reperes.json")))
    return _REP[n]


def charge(n):
    """Pièce de la panoplie : RVB (0..1) + transparence, couleurs NON multipliées."""
    if n not in _IM:
        from PIL import Image
        im = Image.open(f"{DOSSIER}/{n}.webp"); _IM[n] = np.asarray(im.convert("RGB" if n.startswith("d_") else "RGBA")).astype(A) / 255
    return _IM[n]


def echelle(F, R, xs, z=1.0):
    """Taille à l'écran : visages aussi grands que la place le permet, enfants plus petits, jamais deux têtes qui se touchent."""
    xs = sorted(x * z for x in xs); ecart = min([b - a for a, b in zip(xs, xs[1:])] or [900.]); a = _age(F); cible = min(192., .335 * ecart) * (.62 if a <= 2 else .74 if a <= 7 else .84 if a <= 12 else .97 if F.get("genre") == "f" else 1.0)
    return cible / max(1., R)


def premul(a): b = a.copy(); b[..., :3] *= b[..., 3:]; return b


def pose_calque(f, s, M, alpha=1.0, f_a=False):
    """Pose un calque (couleurs déjà multipliées) sur f (RVB, ou RVB+A si f_a), par sa seule zone utile."""
    h, w = s.shape[:2]; M = np.array(M, float); co = M[:, :2] @ np.array([[0, w, w, 0], [0, 0, h, h]], float) + M[:, 2:]
    x0, y0 = max(0, int(co[0].min()) - 1), max(0, int(co[1].min()) - 1); x1, y1 = min(f.shape[1], int(co[0].max()) + 2), min(f.shape[0], int(co[1].max()) + 2)
    if x1 <= x0 or y1 <= y0 or alpha <= 0.003: return
    M[:, 2] -= (x0, y0); k = math.sqrt(abs(np.linalg.det(M[:, :2])))
    q = cv2.warpAffine(s, M.astype(A), (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR)
    if alpha < 1: q *= alpha
    z = f[y0:y1, x0:x1]; z *= 1 - q[..., 3:]; z += q if f_a else q[..., :3]


def reduit(s, k):
    """Pièce ramenée d'avance à sa taille à l'écran (réduction propre, sans fourmillement)."""
    return cv2.resize(s, (max(2, round(s.shape[1] * k)), max(2, round(s.shape[0] * k))), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC).clip(0, 1)


def mat(cx, cy, px, py, ang=0., ex=1., ey=1.):
    c, s = math.cos(ang), math.sin(ang); return [[c * ex, -s * ey, cx - c * ex * px + s * ey * py], [s * ex, c * ey, cy - s * ex * px - c * ey * py]]


# ================================================================ les personnages
REF_PEAU = np.array((1., .757, .565), A)
def teinte_peau(rgb, cible, mesure=False, tete=False):
    """Peau peinte (pêche) amenée au teint du personnage. mesure : la peau de cette pièce est d'abord mesurée (bras, jambes)."""
    if mesure:
        l = rgb.mean(-1); d = np.abs(rgb / np.maximum(l, .04)[..., None] - REF_PEAU / REF_PEAU.mean()).sum(-1); k = (d < .55) & (l > .42)
        if k.sum() < 60: return rgb
        m = np.median(rgb[k], axis=0); cible = cible * .96 / np.maximum(m, .1) * REF_PEAU
    l = rgb.mean(-1, keepdims=True); d = np.abs(rgb / np.maximum(l, .04) - REF_PEAU / REF_PEAU.mean()).sum(-1, keepdims=True); k = np.clip((.62 - d) / .25, 0, 1) * np.clip((l - .12) / .15, 0, 1)
    if tete:                                                                   # une tête : cheveux gris, encre et peau seulement ; toute la peau change, même l'ombre orangée du bord
        mx = rgb.max(-1, keepdims=True); sat = (mx - rgb.min(-1, keepdims=True)) / np.maximum(mx, .05); k = np.clip((sat - .16) / .12, 0, 1); rgb = np.where(k > 0, rgb * (1 - .6 * k) + .6 * k * REF_PEAU * (l / REF_PEAU.mean()), rgb)
    return rgb * (1 - k) + np.clip(rgb * (cible / REF_PEAU), 0, 1) * k


def teinte_gris(rgb, cible, ref=.66, seuil=.16):
    """Colore ce qui est peint en gris (cheveux, hauts) ; encre, peau et couleurs vives restent."""
    mx, mn = rgb.max(-1, keepdims=True), rgb.min(-1, keepdims=True); sat = (mx - mn) / np.maximum(mx, .08); k = np.clip((seuil + .08 - sat) / .08, 0, 1) * np.clip((mx - .1) / .12, 0, 1)
    l = rgb.mean(-1, keepdims=True) / ref; c = np.maximum(np.array(cible, A), .07); n = c * np.clip(l, 0, 1.25) + .5 * np.clip(l - 1.12, 0, 1) + .03 * np.clip(l - .5, 0, 1)
    return rgb * (1 - k) + np.clip(n, 0, 1) * k


def _age(F):
    try: return int(__import__("studio").age_num(F.get("age")))
    except Exception: return 30


def tete_de(F):
    g, a, c = F.get("genre"), _age(F), str(F.get("cheveux") or "")
    if a <= 2: L = ["bebe", "chauve"]
    elif a <= 12: L = {"f": ["couettes", "tresses", "frange"], "h": ["enfant", "court_texture"]}[("h", "f")[g == "f"]] if c not in ("boucles", "afro", "long", "tresses", "queue", "rase", "dreads") else [c, "enfant"]
    elif g == "f": L = [{"court": "carre", "raie": "carre", "anglaises": "ondule", "court_texture": "carre"}.get(c, c), "mamie" if a >= 68 else "mi_long", "long"]; L = (["mamie"] + L) if a >= 68 and c in ("", "court", "boucles", "chignon") else L
    else: L = [{"long": "mi_long", "queue": "dreads", "carre": "mi_long", "couettes": "court"}.get(c, c), "degarni" if a >= 62 else "court", "court_texture"]
    return next((f"t_{x}" for x in L if existe(f"t_{x}")), "t_court")


def corps_de(F, cost, metier="", tenue="", pris=()):
    """Costume peint : tenue vue par la fiche, puis métier, puis vêtement choisi par le robot ; jamais deux fois le même pour deux personnages."""
    g, a = F.get("genre"), _age(F); haut = str((cost or {}).get("haut") or "tshirt"); bas = str((cost or {}).get("bas") or ""); L = []
    if tenue in C.TENUE_DE: L.append(C.TENUE_DE[tenue])
    m = next((v for k, v in C.METIER_DE.items() if k in str(metier).lower()), None)
    if m: L.append(m)
    if a <= 2: L = ["bebe"]
    elif a <= 12 and not L: L = ["robe_enfant", "enfant", "ecolier"] if g == "f" else ["enfant", "ecolier"]
    b = C.COSTUME_DE.get(haut, "tshirt")
    if g == "f" and a > 12:
        if a >= 68 and b in ("tshirt", "chemise", "pull", "robe", "gilet", "tablier"): L.append("mamie")
        L += {"tshirt": ["jupe", "top_jean"] if bas == "jupe" else ["top_jean", "jupe"], "debardeur": ["sport_f", "top_jean"], "chemise": ["tailleur", "jupe"], "costume": ["tailleur"], "polo": ["top_jean"], "survetement": ["sport_f"], "gilet": ["tailleur"], "pull": ["col_roule", "jupe"], "smoking": ["robe_soiree"], "foot": ["sport_f"]}.get(b, [b])
        L += ["top_jean", "jupe", "robe", "col_roule", "tailleur", b, "chemise", "pull"]
    else: L += [b, "chemise", "pull", "capuche", "tshirt", "polo"]
    L = [f"v_{x}" for x in L if existe(f"v_{x}") and existe(f"v_{x}_manche")]
    return next((x for x in L if x not in pris), L[0] if L else None)


LARG = dict(M=(.62, 0), O=(.52, .35), U=(.42, .2), I=(1.18, -.15), E=(1.1, -.05), S=(1.05, -.35), T=(.95, -.12), F=(.85, -.4), A=(1., .25))
GESTE_MAIN = {"poing": "poing", "index": "pointe", "pointe": "pointe", "pouce": "pouce", "tient": "tient", "stop": "stop", "paume": "stop", "ouverte": "ouverte"}


class Perso:
    """Un personnage peint : pièces préparées une fois, mouvements lus sur le vrai moteur et lissés."""
    def __init__(s, role, F, cost, pistes, special=None, metier="", tenue="", pris=()):
        s.role, s.F = role, F; s.a = _age(F); s.f = F.get("genre") == "f"; s.special = special; s.enfant = s.a <= 12
        s._suivre(pistes); R = s.R
        if special: _, t, b = C.SPECIAUX[special]; t = t if existe(t) else None; b = f"v_{b}" if existe(f"v_{b}") and existe(f"v_{b}_manche") else None
        else: t = b = None
        s.n_tete = t or tete_de(F); s.n_corps = b or corps_de(F, cost, metier, tenue, pris)
        if not (existe(s.n_tete) and s.n_corps): raise FileNotFoundError(f"pièces de {role}")
        det = " ".join(map(str, (cost or {}).get("details") or ())); s.lunettes = not t and (bool(F.get("lunettes")) or "lunettes" in det); s.noires = "lunettes_soleil" in det or "lunettes_noires" in det
        s.barbe = None if (t or s.f or s.a < 16) else F.get("barbe") if F.get("barbe") not in (None, "", "rien", "aucune") else None
        peau = np.array(F.get("peau") or (234, 186, 146), A) / 255; s.chev = np.array(F.get("c_cheveux") or (62, 42, 30), A) / 255
        if s.a >= 62 and not t: s.chev = .35 * s.chev + .65 * np.array((.78, .78, .8), A)
        # --- tête
        rt = reperes(s.n_tete); h = charge(s.n_tete).copy()
        if t: s.peau = np.array(rt["peau"], A)
        else: h[..., :3] = teinte_gris(teinte_peau(h[..., :3], peau, tete=True), s.chev, seuil=.10); s.peau = np.array(rt["peau"], A) * peau / REF_PEAU
        s.peau = s.peau.clip(.04, 1)
        if s.barbe: s._barbe(h, rt)
        s.demi = R * (.71 if not s.enfant else .78); k = 2 * s.demi / rt["lv"]; s.tete = premul(reduit(h, k)); s.tx, s.ty, s.tbas = rt["cx"] * k, (rt["bas"] - .5 * rt["lv"]) * k, rt["bas"] * k
        ch = None if t else str((cost or {}).get("chapeau") or ""); s.chapeau = None
        if ch and existe(f"c_{ch}"):
            q = charge(f"c_{ch}").copy(); q[..., :3] = teinte_gris(q[..., :3], np.array((cost or {}).get("c_chapeau") or (90, 90, 100), A) / 255); s.chapeau = premul(reduit(q, 2.35 * s.demi / q.shape[1]))
        # --- corps et manche
        rb = reperes(s.n_corps); q = charge(s.n_corps).copy(); m = charge(s.n_corps + "_manche").copy(); s.teintable = bool(C.CORPS.get(s.n_corps[2:], ("", 0))[1]); s.c_haut = np.array((cost or {}).get("c_haut") or (120, 130, 150), A) / 255
        if s.teintable:
            c = s.c_haut * .92 + .02; hh = int(.60 * q.shape[0]); j = np.ones((q.shape[0], 1, 1), A); j[:, 0, 0] = np.clip((.62 * q.shape[0] - np.arange(q.shape[0])) / 12, 0, 1)
            q[..., :3] = q[..., :3] * (1 - j) + teinte_gris(q[..., :3], c, .72) * j; m[..., :3] = teinte_gris(m[..., :3], c, .72)
        if not special: q[..., :3], m[..., :3] = teinte_peau(q[..., :3], peau, True), teinte_peau(m[..., :3], peau, True)
        s.corps, s.manche, s.rb = q, premul(m), rb
        os_ = special == "mort"; s.mains = {}
        for g in ("ouverte", "poing", "pointe", "pouce", "tient", "stop"):
            n = "m_os" if os_ else f"m_{g}"
            if not existe(n): n = "m_ouverte"
            q = charge(n).copy(); q[..., :3] = np.clip(q[..., :3] * (np.ones(3, A) if os_ else s.peau / REF_PEAU), 0, 1); s.mains[g] = premul(reduit(q, .60 * R * (1.0 if g != "ouverte" else 1.08) / max(q.shape[:2])))
        s.iris = _iris(np.array(F.get("iris") or (110, 75, 45), A) / 255 * 1.5, zlib.crc32(role.encode()) % 97)
        if t: s.iris = _iris(np.array({"mort": (.3, .8, 1.3), "diable": (1.5, .5, .1), "vampire": (1.3, .1, .1), "robot": (.2, .9, 1.4), "alien": (.4, 1.3, .3), "zombie": (1.1, 1., .4), "fantome": (.6, .9, 1.3)}.get(special, (.5, .35, .2)), A), 5)
        s.tr = F.get("traits") if isinstance(F.get("traits"), dict) else {}
        if not s.tr:
            try: s.tr = __import__("perso_croquis").traits(F)
            except Exception: s.tr = {}

    nom = property(lambda s: f"{s.n_tete[2:]} + {s.n_corps[2:]}")

    def _suivre(s, P):
        lis = lambda v, q: G1(np.array(v, float), q, axis=0, mode="nearest"); s.n = len(P); s.vu = np.array([x["vu"] for x in P])
        s.tc = lis([x["tc"] for x in P], 1.1); s.R = float(np.median([x["R"] for x in P])); s.cou = lis([(x["x"], x["cou"]) for x in P], 1.1); s.y = lis([x["y"] for x in P], 1.1)
        s.bras = lis([[[*e, *c, *m] for e, c, m in x["bras"]] for x in P], 1.5); s.tilt = lis([x["tilt"] for x in P], 1.5); s.ouv = lis([x["bouche"] for x in P], .8).clip(0, 1)
        v = [LARG.get(str(x["viseme"] or "").upper(), (1., 0)) for x in P]; s.larg = lis([a for a, _ in v], 1.2); s.plus = lis([b for _, b in v], 1.2)
        s.reg = lis([x["regard"] for x in P], 1.); s.cl = lis([x["cl"] for x in P], .8); s.src = lis([x["src"] for x in P], 2); s.rg = lis([x["rg"] for x in P], 3); s.tq = lis([x["tq"] for x in P], 3)
        e = [x["e"] for x in P]; s.col = lis([1. if q == "colere" else .7 if q == "fache" else 0 for q in e], 3); s.tri = lis([1. if q in ("triste", "peur", "surpris", "soucieux", "pleurs") or x["sueur"] else 0 for q, x in zip(e, P)], 3); s.joie = lis([1. if q in ("joie", "heureux", "rire", "amour") else 0 for q in e], 3)
        s.larme = lis([1. if x["larme"] else 0 for x in P], 4); s.reb = lis(s.ouv, 2.5); s.main = [x["mains"] for x in P]

    def _barbe(s, h, rt):
        H, W = h.shape[:2]; Y, X = np.mgrid[0:H, 0:W].astype(A); lv = rt["lv"]; u, v = (X - rt["cx"]) / lv, (Y - (rt["bas"] - .5 * lv)) / lv   # même repère que le visage : bouche à v = 0,28
        if s.barbe == "moustache": k = np.clip(1 - np.sqrt((u / .15) ** 2 + ((v - .205 - .25 * abs(u)) / .035) ** 2), 0, .35) / .35
        else:
            bas = {"bouc": np.clip((.17 - np.abs(u)) / .03, 0, 1)}.get(s.barbe, 1.); ligne = .10 + .16 * np.clip(1 - np.abs(u) / .44, 0, 1) ** .7
            k = np.clip((v - ligne) / .05, 0, 1) * np.clip(np.sqrt((u / .135) ** 2 + ((v - .285) / .06) ** 2) * 4 - 4, 0, 1) * bas
        force = {"trois_jours": .40, "bouc": .50, "moustache": .9}.get(s.barbe, .5); r = np.random.default_rng(7); gr = cv2.GaussianBlur(r.random((H, W)).astype(A), (0, 0), .7); gr = .75 + .25 * np.clip((gr - .5) * 5 + .5, 0, 1); k = cv2.GaussianBlur(k.astype(A), (0, 0), .012 * lv)
        l = h[..., :3].mean(-1); d = np.abs(h[..., :3] / np.maximum(l, .04)[..., None] - s.peau / s.peau.mean()).sum(-1); pe = np.clip((.7 - d) / .3, 0, 1) * (l > .2); a = (k * force * gr * pe).clip(0, 1)[..., None]
        h[..., :3] = h[..., :3] * (1 - a) + a * (s.chev * .8 + .02)

    # ------------------------------------------------------------ visage : regard, paupières, sourcils, nez, bouche (repère 640 x 640 ramené à 448)
    def visage(s, i, t):
        D = 448; K = .7; f = np.zeros((D, D, 4), A); C0 = D / 2; col, tri, joie = s.col[i], s.tri[i], s.joie[i]; dx = s.tq[i] * 36 * K; ouv = s.ouv[i]; rx, ry = s.reg[i]; ink = ENCRE; pe = s.peau; cl = pe.max()
        def zone(x0, y0, x1, y1):
            x0, y0, x1, y1 = max(0, int(x0)), max(0, int(y0)), min(D, int(x1) + 1), min(D, int(y1) + 1); return (slice(y0, y1), slice(x0, x1)), _XX[y0:y1, x0:x1], _YY[y0:y1, x0:x1]
        def pose(sl, m, c):
            m = m[..., None]; z = f[sl]; z[..., :3] = z[..., :3] * (1 - m) + np.asarray(c, A) * m; z[..., 3:] = z[..., 3:] * (1 - m) + m
        def forme(pts, ep=0, ferme=True):
            p = np.asarray(pts, float); x0, y0 = np.maximum((p.min(0) - ep - 3).astype(int), 0); x1, y1 = np.minimum((p.max(0) + ep + 4).astype(int), D)
            if x1 <= x0 or y1 <= y0: return (slice(0, 1), slice(0, 1)), np.zeros((1, 1), A)
            z = np.zeros((y1 - y0, x1 - x0), np.uint8); q = [np.round((p - (x0, y0)) * 16).astype(np.int32)]
            if ep: cv2.polylines(z, q, ferme, 255, max(1, round(ep)), cv2.LINE_AA, 4)
            else: cv2.fillPoly(z, q, 255, cv2.LINE_AA, 4)
            return (slice(y0, y1), slice(x0, x1)), z.astype(A) / 255
        rouge = np.array((.95, .42, .38), A) * cl; toute = (slice(0, D), slice(0, D))
        for g in (-1, 1): sl, X, Y = zone(C0 + dx * .8 + (g * 128 - 110) * K, C0 - 10 * K, C0 + dx * .8 + (g * 128 + 110) * K, C0 + 130 * K); pose(sl, np.exp(-(((X - C0 - dx * .8 - g * 128 * K) / (44 * K)) ** 2 + ((Y - C0 - 62 * K) / (27 * K)) ** 2)) * ((.34 if s.f or s.enfant else .22) + .3 * col + .25 * joie), rouge)
        k = .5 * max(col, .75 * borne(s.rg[i]))
        if k > .02: pose(toute, np.exp(-(((_XX - C0) / (215 * K)) ** 2 + ((_YY - C0 - 10 * K) / (200 * K)) ** 2) ** 2) * k, np.array((.86, .2, .17), A) * cl)
        ty = float(s.tr.get("yeux") or 1.) * (1.12 if s.enfant else 1.05 if s.f else 1.); ec = 82 * K * (.97 if s.enfant else 1); cils = s.f
        for g in (-1, 1):
            ex, ey = C0 + dx + g * ec, C0 - 18 * K; a, b = 58 * K * ty * (1 - .05 * g * s.tq[i]), 64 * K * ty * (1 + .10 * tri); sl, X, Y = zone(ex - a * 1.7, ey - b * 1.7, ex + a * 1.7, ey + b * 1.7)
            d = np.sqrt(((X - ex) / a) ** 2 + ((Y - ey) / b) ** 2); oe = np.clip((1 - d) * a / 1.2 + .5, 0, 1)
            pose(sl, np.clip((1.45 - d) / .45, 0, 1) * (1 - oe) * .3, pe * (.62, .5, .5)); pose(sl, np.clip((1.075 - d) * a / 1.2 + .5, 0, 1), ink)
            bl = np.clip(1.02 - .42 * np.clip((ey - Y) / b + .15, 0, 1)[..., None] - .32 * np.clip(d - .6, 0, 1)[..., None], 0, 1) * np.array((1., .975, .96), A); pose(sl, oe, bl)
            px, py = ex + rx * 22 * K, ey + ry * 22 * K + 3 * K; ri = 33 * K * ty * (1 - .06 * tri); r = np.hypot(X - px, Y - py); n = s.iris.shape[0]; q = cv2.warpAffine(s.iris, A([[2 * ri / n, 0, px - ri - sl[1].start], [0, 2 * ri / n, py - ri - sl[0].start]]), (X.shape[1], X.shape[0])); pose(sl, np.clip(ri - r + .5, 0, 1) * oe, q)
            pose(sl, np.clip((15 + 2 * tri) * K * ty - r + .5, 0, 1) * oe, (.02, .012, .02))
            base = -.62 + .34 * col + 1.62 * s.cl[i] - .2 * tri + .1 * joie; yp = ey + b * (base + (-g) * (X - ex) / a * (.42 * col - .16 * tri) + .16 * ((X - ex) / a) ** 2); bord = np.clip((1.06 - d) * a / 1.2 + .5, 0, 1); pa = np.clip(yp - Y + .5, 0, 1) * bord
            pose(sl, pa, pe * np.clip(.74 + .3 * (Y - ey + b) / b, .6, 1.02)[..., None] * (1 - .3 * col * np.array((0, 1., 1.), A)) * ((1., .86, .86) if s.f else (1., 1., 1.))); pose(sl, np.clip((6.4 if cils else 4.8) * K - np.abs(yp - Y), 0, 1) * np.clip((1.08 - d) * a / 1.2 + .5, 0, 1), ink)
            pb = ey + b * (.86 - .55 * joie * (.4 + .6 * ouv)) + b * .10 * ((X - ex) / a) ** 2; pa2 = np.clip(Y - pb + .5, 0, 1) * bord                    # le bas remonte quand on sourit
            pose(sl, pa2, pe * .93); pose(sl, np.clip(2.4 * K - np.abs(pb - Y), 0, 1) * bord * .8, ink)
            if cils:
                for j in range(3):
                    u = .55 + .2 * j; x_ = ex + g * a * u; y_ = ey + b * (base + .16 * u * u) - 2; w_, m_ = forme([(x_ - 2.2, y_ + 2), (x_ + g * (9 + 3 * j) * K, y_ - (15 - 2 * j) * K), (x_ + 2.2, y_ + 2)]); pose(w_, m_, ink)
            if s.cl[i] < .75:
                for hx, hy, hr, ha in ((-11, -13, 9.5, 1), (10, 12, 4.5, .8)): pose(sl, np.clip(hr * K - np.hypot(X - px - hx * K, Y - py - hy * K) + .5, 0, 1) * oe * ha * (1 - pa), (1, 1, 1))
            by = ey - b - (24 + 10 * s.src[i] + 16 * tri + 5 * joie) * K + (18 * col + 6 * s.cl[i]) * K; T = np.linspace(-1, 1, 26); inn = -g * T; e_ = 16 * K * float(s.tr.get("sourcils") or 1.) * (.62 if s.f else .7 if s.enfant else 1.)
            xs = ex + T * 60 * K; ys = by + (-10 * K * (1 - T * T)) * (1 - .7 * col) + inn * (25 * col - 20 * tri) * K; ep = 1 - np.abs(T) ** 2.2; ha = np.c_[xs, ys - e_ * (.3 + .7 * ep) * (1 + .25 * inn) / 1.6]; ba = np.c_[xs, ys + e_ * (.2 + .8 * ep) * (1 + .25 * inn) / 1.9]
            w_, m_ = forme(np.r_[ha, ba[::-1]]); sc = s.chev * min(.62, .47 / max(.05, float(s.chev.max()))); sc = sc * np.array((1.04, .84, .72), A) if s.chev.max() > .55 else sc; pose(w_, m_, sc)
            for j in range(0, 25): w_, m_ = forme([ba[j], ha[min(25, j + 2)] + (g * 2, -1)], 1, False); pose(w_, m_ * .22, sc * (1.25 if j % 3 == 0 else .7))
        if s.lunettes:
            for g in (-1, 1):
                ex, ey = C0 + dx + g * 83 * K, C0 - 14 * K; sl, X, Y = zone(ex - 92 * K, ey - 92 * K, ex + 92 * K, ey + 92 * K); r = np.hypot(X - ex, Y - ey)
                if s.noires: pose(sl, np.clip(76 * K - r, 0, 1) * .93, (.05, .05, .07))
                pose(sl, np.clip(7 * K - np.abs(r - 78 * K) + .3, 0, 1), ink); l = .55 + .45 * np.sin(np.arctan2(Y - ey, X - ex) * 2 + 1.1 + s.tilt[i] * .05); pose(sl, np.clip(4.6 * K - np.abs(r - 78 * K), 0, 1), np.array((.62, .5, .36), A) * (.5 + .8 * l[..., None]))
                u = (X - ex) * .8 + (Y - ey) * .6; pose(sl, np.clip(76 * K - r, 0, 1) * (.15 * np.exp(-((u + (26 - s.tilt[i]) * K) / (13 * K)) ** 2) + .1 * np.exp(-((u + (52 - s.tilt[i]) * K) / (5 * K)) ** 2)), (1, 1, 1))
            T = np.linspace(math.pi, 2 * math.pi, 12); w_, m_ = forme(np.c_[C0 + dx + 9 * K * np.cos(T), C0 - 14 * K + 7 * K * np.sin(T)], 5, False); pose(w_, m_, ink)
        nx, ny = C0 + dx * 1.35, C0 + 46 * K; tn = {"long": 1.15, "retrousse": .9, "rond": 1.2}.get(s.tr.get("nez"), 1.) * (.72 if s.enfant else .82 if s.f else 1.)
        if s.special == "mort":
            for g in (-1, 1): w_, m_ = forme([(nx + g * 3 * K, ny - 16 * K), (nx + g * 13 * K, ny + 8 * K), (nx + g * 4 * K, ny + 12 * K)]); pose(w_, m_, ink)
        else:
            sl, X, Y = zone(nx - 60 * K, ny - 50 * K, nx + 60 * K, ny + 50 * K); pose(sl, np.exp(-(((X - nx - 4 * K) / (20 * K * tn)) ** 2 + ((Y - ny - 7 * K) / (13 * K * tn)) ** 2)) * .4, pe * (.66, .5, .46)); pose(sl, np.exp(-(((X - nx + 5 * K) / (9 * K)) ** 2 + ((Y - ny + 5 * K) / (8 * K)) ** 2)) * .5, np.minimum(pe * 1.25 + .06, 1))
            T = np.linspace(.17, 2.6, 14); w_, m_ = forme(np.c_[nx + 17 * K * tn * np.cos(T), ny + 13 * K * tn * np.sin(T)], 3, False); pose(w_, m_, pe * (.36, .22, .22))
        if s.a >= 58 and not s.special:                                       # rides douces
            for g in (-1, 1):
                T = np.linspace(0, 1, 10); w_, m_ = forme(np.c_[C0 + dx + g * (52 + 34 * T) * K, C0 + (52 + 60 * T) * K], 2, False); pose(w_, cv2.GaussianBlur(m_, (0, 0), 1) * .5, pe * (.55, .42, .4))
        # bouche : une seule forme continue, de fermée à grande ouverte
        mx, my = C0 + dx * 1.15, C0 + 116 * K; w = 64 * K * float(s.tr.get("bouche") or 1.) * s.larg[i] * (1 + .12 * joie + .14 * col) * (.86 if s.f or s.enfant else 1.); h = ouv * (56 + 26 * s.plus[i]) * (1 + .2 * col) * K; sou = ((13 * (1 - col) * (1 - tri) + 9 * joie) * (1 - .35 * ouv) - 12 * col - 9 * tri) * K
        T = np.linspace(-1, 1, 33); hau = np.c_[mx + T * w, my + sou * (1 - T * T) - sou * .55 - h * .32 * (1 - np.abs(T) ** 2.6) ** .8]; bas = np.c_[mx + T * w, my + sou * (1 - T * T) - sou * .55 + h * .68 * (1 - np.abs(T) ** 2.3) ** .62]
        lev = pe * (.8, .5, .5) if not s.f else np.array((.80, .22, .27), A) * (.5 + .5 * cl)
        if h > 1.2:
            q = np.r_[hau, bas[::-1]]; w_, m_ = forme(q, (15 if s.f else 10) * K); pose(w_, m_ * (1. if s.f else .55), lev); w_, m_ = forme(q, 6 * K); pose(w_, m_, ink); (sl, z) = forme(q); X, Y = _XX[sl], _YY[sl]; v = np.clip((Y - my + h * .3) / max(h, 1), 0, 1)[..., None]
            pose(sl, z, np.array((.18, .03, .05), A) * (1 - v) + np.array((.42, .09, .10), A) * v); la = z * np.clip(1 - np.sqrt(((X - mx) / (w * .62)) ** 2 + ((Y - my - h * .72) / (max(h, 1) * .42)) ** 2), 0, .12) / .12; pose(sl, la, np.array((.92, .42, .44), A) * (1.1 - .35 * np.clip((Y - my) / max(h, 1), 0, 1))[..., None])
            hy = np.interp(X, hau[:, 0], hau[:, 1]); dt = min(13 * K, h * .42); pose(sl, z * np.clip(hy + dt - Y + .5, 0, 1), np.array((1., .97, .93), A) * (1 - .16 * np.exp(-(np.minimum((X - mx) % (17 * K), 17 * K - (X - mx) % (17 * K)) / (1.3 * K)) ** 2))[..., None])
            if col > .5: b2 = np.interp(X, bas[:, 0], bas[:, 1]); pose(sl, z * np.clip(Y - b2 + min(10 * K, h * .2), 0, 1), (.97, .93, .88))
        else:
            if s.f: w_, m_ = forme(hau, 12 * K, False); pose(w_, cv2.GaussianBlur(m_, (0, 0), .8), lev)
            w_, m_ = forme(hau, 6 * K, False); pose(w_, m_, ink)
        T = np.linspace(.4, 2.74, 10); w_, m_ = forme(np.c_[mx + w * .32 * np.cos(T), my + h * .68 + 17 * K + 6 * K * np.sin(T)], 3, False); pose(w_, cv2.GaussianBlur(m_, (0, 0), 1.2) * .45, pe * (.6, .42, .4))
        if tri > .05 and s.larme[i] < .3:                                      # goutte de sueur
            gy = C0 + (-70 + 18 * ((t) % 1.)) * K; gx = C0 + 178 * K; sl, X, Y = zone(gx - 20, gy - 28, gx + 20, gy + 28); d = np.sqrt(((X - gx) / np.clip((8 + 7 * np.clip((Y - gy) / (20 * K), -1, 1)) * K, 1, 15)) ** 2 + ((Y - gy) / (22 * K)) ** 2); pose(sl, np.clip((1.2 - d) * 7, 0, 1) * tri, ink); pose(sl, np.clip((1 - d) * 7, 0, 1) * tri, (.55, .85, 1.))
        if s.larme[i] > .05:                                                   # larmes qui coulent, l'une après l'autre
            for g in (-1, 1):
                for j in range(2):
                    v = (t * .8 + j * .5 + (g > 0) * .25) % 1.; gx, gy = C0 + dx + g * (88 + 14 * v) * K, C0 + (40 + 120 * v) * K; sl, X, Y = zone(gx - 16, gy - 22, gx + 16, gy + 22); d = np.sqrt(((X - gx) / np.clip((7 + 6 * np.clip((Y - gy) / (16 * K), -1, 1)) * K, 1, 12)) ** 2 + ((Y - gy) / (17 * K)) ** 2); pose(sl, np.clip((1 - d) * 6, 0, 1) * s.larme[i] * math.sin(math.pi * v) ** .4, (.6, .87, 1.))
        return f

    def _bras(s, o, p, sens, ep):
        """La manche peinte, recourbée le long du vrai geste ; renvoie (bout, angle)."""
        a, b, c = [np.array(q, float) for q in p]; b[1] = max(b[1], a[1] + .30 * (c[1] - a[1])) if c[1] > a[1] else b[1]; t = np.linspace(0, 1, 40)[:, None]; q = (1 - t) ** 2 * a + 2 * t * (1 - t) * (b * 1.35 - (a + c) * .175) + t * t * c; x0, y0 = np.floor(q.min(0) - ep - 6).astype(int); x1, y1 = np.ceil(q.max(0) + ep + 6).astype(int); H, W = o.shape[:2]
        X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1); d = q[-1] - q[-6]; an = math.atan2(d[1], d[0]) + math.pi / 2
        if X1 - X0 < 4 or Y1 - Y0 < 4: return q[-1], an
        L = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; pas = 3; gx, gy = np.meshgrid(np.arange(X0, X1 + pas, pas), np.arange(Y0, Y1 + pas, pas)); P = np.c_[gx.ravel(), gy.ravel()].astype(A); D = ((P[:, None] - q[None].astype(A)) ** 2).sum(2); j = D.argmin(1).clip(1, 38)
        tg = q[j + 1] - q[j - 1]; tg /= np.maximum(np.hypot(*tg.T), 1e-6)[:, None]; r = P - q[j]; al = (r * tg).sum(1); u = (L[j] + al) / L[-1]; v = sens * (tg[:, 0] * r[:, 1] - tg[:, 1] * r[:, 0]) / ep; di = np.hypot(r[:, 0], r[:, 1]) / ep; lu = np.clip(u / .16, 0, 1); lim = .45 + .75 * lu; v = np.clip(np.where(u < 0, 0, v), -lim, lim)          # épaule arrondie
        pr = np.interp(np.clip(u, 0, 1), np.linspace(0, 1, len(s.rb["profil"])), s.rb["profil"]); v = v / np.maximum(.55 + .45 * pr, .3); hh, ww = s.manche.shape[:2]
        u0 = u; u = np.sign(u) * np.abs(u) ** 1.5 * s.rb.get("poignet", .77)                  # s'arrête au poignet (la main est une pièce à part) ; le tissu couvre bien l'épaule
        fo = np.where(u0 < 0, np.clip((.85 - di) * 1.8, 0, 1), np.clip((.85 + .3 * lu - di) * (1.8 + 6 * lu), 0, 1)).reshape(gx.shape).astype(A); mu, mv = (np.maximum(u, 0) * (ww - 1)).reshape(gx.shape).astype(A), ((v / 1.06 + 1) / 2 * (hh - 1)).reshape(gx.shape).astype(A); g = lambda m: cv2.resize(m, (gx.shape[1] * pas, gx.shape[0] * pas), interpolation=cv2.INTER_LINEAR)
        dec = pas // 2; mu, mv, fo = [g(m)[dec:dec + Y1 - Y0, dec:dec + X1 - X0] for m in (mu, mv, fo)]; hc, wc = mu.shape
        k = cv2.remap(s.manche, np.clip(mu, 0, ww - 1), mv, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT); bout = np.clip((ww * s.rb.get("poignet", .77) - mu) / 3 + .5, 0, 1) * fo; k *= bout[..., None]
        z = o[Y0:Y0 + hc, X0:X0 + wc]; z *= 1 - k[..., 3:]; z += k; return q[-1], an

    def dessine(s, o, i, t, dx=0, leve=None):
        """Dessine le personnage sur le calque o (couleurs multipliées). leve : (côté, force) quand il montre un objet. Renvoie la main levée."""
        if not s.vu[i]: return None
        R, reb = s.R, s.reb[i]; tx, ty = s.tc[i]; nx, ny = s.cou[i]; pied = s.y[i]; q, rb = s.corps, s.rb; bh, bw = q.shape[:2]; men = ty + s.demi * .98; hh = max(.62 * (pied - ny), pied - men + R * .17);                  # le col arrive sous le menton : le buste se voit en entier
        e = hh / bh; lt = rb["lt"] * e; ax = 2 * R * (.56 if not s.enfant else .52) / lt; ax = borne(ax, .85, 1.75) * (1 + .012 * math.sin(t * 2.1 + nx))
        y0, y1 = int(max(0, pied - hh - 6)), int(min(o.shape[0], pied + 8)); lar = bw * e * ax; x0, x1 = int(max(0, nx - rb["cx"] * e * ax - R)), int(min(o.shape[1], nx + (bw - rb["cx"]) * e * ax + R)); main = None
        if y1 > y0 and x1 > x0:
            Y, X = np.mgrid[y0:y1, x0:x1].astype(A); v = (Y - (pied + 4 - hh)) / hh; cx = nx + (tx - nx) * .45 * (1 - np.clip(v, 0, 1)) ** 2; k = cv2.remap(premul(q) if not hasattr(s, "_c") else s._c, ((X - cx) / (e * ax) + rb["cx"]).astype(A), ((np.where(v < .35, v * .71, .2485 + (v - .35) * 1.1562) if s.f else v) * bh).astype(A), cv2.INTER_AREA if False else cv2.INTER_LINEAR); z = o[y0:y1, x0:x1]; z *= 1 - k[..., 3:]; z += k
        ep = R * (.185 if not s.enfant else .16) * (.9 if s.f else 1.)
        for j in (0, 1):
            a = s.bras[i][j].reshape(3, 2).copy(); sg = -1 if j == 0 else 1; a[0] = (nx + (tx - nx) * .4 + sg * (lt * ax * .5 - ep * .5), pied + 4 - hh + rb.get('col', 0) * e + ep * .95); al = reb * R * .10; a[2] += (sg * al * .5, -al); a[1] += (sg * al * .3, -al * .3); m = str((s.main[i] or ("ouverte", "ouverte"))[j]); m = GESTE_MAIN.get(m, "ouverte"); m = "tient" if m == "ouverte" and a[2][1] > ny + R * 1.0 else m     # bras le long du corps : main au repos
            if leve and leve[0] == sg:                                        # il tend l'objet dont il parle
                u = leve[1]; vise = np.array((nx + sg * R * 1.22, ny + R * .30)); cd = np.array((nx + sg * R * .95, ny + R * .95)); a[2] = a[2] * (1 - u) + vise * u; a[1] = a[1] * (1 - u) + cd * u; m = "ouverte" if u > .5 else m
            (mx, my), an = s._bras(o, a, sg, ep); h = s.mains[m]
            if leve and leve[0] == sg: an = an * (1 - leve[1]) + sg * .18 * leve[1] if abs(an) < math.pi else sg * .18; main = (mx, my)
            pose_calque(o, h, mat(mx, my, h.shape[1] / 2, h.shape[0] * .90, an, sg if m != "pointe" else 1), f_a=True)
        an = math.radians(s.tilt[i] * .75) + .012 * math.sin(t * 1.9 + nx); sx, sy = 1 - .03 * reb, 1 + .045 * reb; cy = ty + R * .06 - reb * R * .05; h = s.tete
        pose_calque(o, h, mat(tx, cy, s.tx, s.ty, an, sx, sy), f_a=True); f = s.visage(i, t); k = s.demi / (205 * .7); pose_calque(o, f, mat(tx, cy, 224, 224, an, k * sx, k * sy), f_a=True)
        if s.chapeau is not None: h = s.chapeau; pose_calque(o, h, mat(tx + math.sin(an) * s.demi * .5, cy - s.demi * .62 * math.cos(an), h.shape[1] / 2, h.shape[0] * .86, an, sx, sy), f_a=True)
        return main


_YY, _XX = np.mgrid[0:448, 0:448].astype(A)
def _iris(c, seed, n=96):
    y, x = np.mgrid[0:n, 0:n].astype(A); r = np.hypot(x - n / 2, y - n / 2) / (n / 2); t = np.arctan2(y - n / 2, x - n / 2); g = np.random.default_rng(seed); f = sum(g.random() * np.sin(t * k + g.random() * 6 + r * 3) for k in (9, 17, 23, 31, 41)) / 2.2
    c = np.array(c, A); u = np.clip((r - .3) / .6, 0, 1)[..., None]; q = (c * 1.15 * (1 - u) + c * .5 * u) * (1 + .3 * f[..., None]) * (1 - .75 * np.clip((r - .8) / .2, 0, 1))[..., None] + .22 * np.clip((y / n - .5) * 2, 0, 1)[..., None] * c; return np.clip(q, 0, 1.3).astype(A)


# ================================================================ particules et effets
def _dessin(n):
    """Petites images des effets, dessinées une fois (128 x 128, contour d'encre)."""
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    import glob
    S = 4; im = Image.new("RGBA", (128 * S, 128 * S)); d = ImageDraw.Draw(im); N = (16, 12, 18, 255); X = lambda *p: [v * S for v in p]
    pol = lambda k: ImageFont.truetype(next(iter(sorted(glob.glob(os.path.join(DOSSIER, "..", "polices", "*old*.ttf"))) or glob.glob(os.path.join(DOSSIER, "..", "polices", "*.ttf")))), k * S)
    if n == "billet": d.rounded_rectangle(X(6, 36, 122, 92), 4 * S, fill=(150, 205, 140, 255), outline=N, width=4 * S); d.rectangle(X(14, 44, 114, 84), outline=(80, 140, 84, 255), width=2 * S); d.ellipse(X(47, 47, 81, 81), fill=(92, 156, 98, 255), outline=(50, 100, 60, 255), width=2 * S); d.text(X(64, 64), "€", font=pol(26), fill=(230, 250, 220, 255), anchor="mm")
    elif n == "coeur":
        T = np.linspace(0, 2 * math.pi, 80); p = [(64 + 3.1 * 16 * math.sin(a) ** 3, 60 - 3.1 * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a))) for a in T]; d.polygon([(x * S, y * S) for x, y in p], fill=(235, 40, 70, 255)); d.line([(x * S, y * S) for x, y in p + p[:2]], fill=N, width=5 * S, joint="curve"); d.ellipse(X(32, 30, 52, 46), fill=(255, 190, 200, 230))
    elif n == "confetti": d.rounded_rectangle(X(44, 30, 84, 98), 6 * S, fill=(255, 255, 255, 255))
    elif n == "flocon":
        for k in range(6):
            a = k * math.pi / 3; c, s = math.cos(a), math.sin(a); d.line(X(64, 64, 64 + 50 * c, 64 + 50 * s), fill=(245, 250, 255, 255), width=6 * S)
            for r in (24, 38):
                for g in (-1, 1): b = a + g * .8; d.line(X(64 + r * c, 64 + r * s, 64 + r * c + 13 * math.cos(b), 64 + r * s + 13 * math.sin(b)), fill=(230, 242, 255, 255), width=5 * S)
    elif n == "bulle": d.ellipse(X(14, 14, 114, 114), fill=(190, 230, 255, 60), outline=(235, 248, 255, 235), width=4 * S); d.arc(X(26, 26, 102, 102), 190, 250, fill=(255, 255, 255, 240), width=8 * S)
    elif n == "note": d.ellipse(X(20, 78, 56, 106), fill=(255, 210, 90, 255), outline=N, width=4 * S); d.ellipse(X(74, 66, 110, 94), fill=(255, 210, 90, 255), outline=N, width=4 * S); d.line(X(53, 92, 53, 28), fill=N, width=6 * S); d.line(X(107, 80, 107, 16), fill=N, width=6 * S); d.line(X(52, 28, 108, 16), fill=N, width=13 * S)
    elif n == "etoile":
        p = [(64 + (56 if k % 2 == 0 else 15) * math.cos(-math.pi / 2 + k * math.pi / 4), 64 + (56 if k % 2 == 0 else 15) * math.sin(-math.pi / 2 + k * math.pi / 4)) for k in range(8)]; d.polygon([(x * S, y * S) for x, y in p], fill=(255, 236, 150, 255))
    elif n == "feuille": d.polygon([(x * S, y * S) for x, y in [(64, 8), (92, 40), (88, 84), (64, 118), (40, 84), (36, 40)]], fill=(214, 120, 40, 255), outline=N, width=4 * S); d.line(X(64, 16, 64, 122), fill=(120, 60, 20, 255), width=3 * S)
    elif n == "plume": d.ellipse(X(46, 6, 82, 110), fill=(250, 250, 252, 255), outline=(120, 120, 140, 255), width=3 * S); d.line(X(64, 14, 64, 124), fill=(150, 150, 165, 255), width=3 * S)
    elif n == "petale": d.ellipse(X(38, 18, 90, 110), fill=(240, 110, 140, 255), outline=(150, 40, 70, 255), width=3 * S); d.ellipse(X(48, 30, 66, 70), fill=(255, 190, 205, 200))
    elif n == "goutte": d.polygon([(x * S, y * S) for x, y in [(64, 8), (92, 70), (64, 118), (36, 70)]], fill=(130, 205, 255, 255)); d.ellipse(X(34, 48, 94, 116), fill=(130, 205, 255, 255)); d.ellipse(X(46, 66, 60, 90), fill=(255, 255, 255, 230))
    elif n == "message": d.rounded_rectangle(X(8, 22, 120, 88), 22 * S, fill=(60, 140, 250, 255), outline=N, width=4 * S); d.polygon([(x * S, y * S) for x, y in [(30, 84), (24, 114), (58, 86)]], fill=(60, 140, 250, 255)); [d.ellipse(X(x, 48, x + 14, 62), fill=(255, 255, 255, 255)) for x in (32, 57, 82)]
    elif n == "bougie": d.rounded_rectangle(X(46, 52, 82, 122), 5 * S, fill=(245, 238, 215, 255), outline=N, width=4 * S); d.line(X(64, 52, 64, 40), fill=N, width=3 * S); d.polygon([(x * S, y * S) for x, y in [(64, 4), (77, 30), (64, 44), (51, 30)]], fill=(255, 190, 60, 255)); d.ellipse(X(58, 24, 70, 42), fill=(255, 250, 200, 255))
    elif n[:7] == "chiffre": d.text(X(64, 64), n[7:], font=pol(96), fill=(120, 255, 170, 255), anchor="mm", stroke_width=4 * S, stroke_fill=N)
    q = np.asarray(im.resize((128, 128), 1)).astype(A) / 255; return premul(q)


_SP = {}
def dessin(n):
    if n not in _SP: _SP[n] = _dessin(n)
    return _SP[n]


ARC = [(240, 60, 70), (255, 200, 40), (60, 190, 110), (60, 140, 250), (190, 90, 230), (255, 130, 40)]
def semis(f, noms, t, n, seed, mode="tombe", taille=60, vit=420, alpha=1., bords=False, ech=1., tours=1.):
    """Pluie, envol ou jaillissement de petites images. ech : 0,5 quand f est le décor à mi-taille. bords : jamais devant les visages."""
    if alpha <= .01: return
    r = np.random.default_rng(seed); H, W = f.shape[0] / ech, f.shape[1] / ech
    for k in range(int(n)):
        x0, y0, a, b, c, s = r.random(6); q = dessin(noms[k % len(noms)]); e = taille * (.55 + .9 * s) / 128 * ech; ang = tours * (t * (.6 + 2 * a) + c * 6.28); fx = math.cos(t * (1.5 + 2.5 * b) + c * 9) if tours else 1.; fx = fx if abs(fx) > .2 else .2
        if mode == "tombe": y = (y0 * (H + 260) + t * vit * (.6 + .8 * a)) % (H + 260) - 130; x = x0 * W + 60 * math.sin(t * (.8 + a) + b * 9)
        elif mode == "monte": y = H + 130 - (y0 * (H + 260) + t * vit * (.6 + .8 * a)) % (H + 260); x = x0 * W + 45 * math.sin(t * (1 + a) + b * 9)
        elif mode == "jaillit": u = t; an = -math.pi / 2 + (x0 - .5) * 2.2; v0 = 900 + 900 * a; x = W / 2 + (x0 - .5) * 500 + math.cos(an) * v0 * u; y = H * .72 + math.sin(an) * v0 * u + 900 * u * u
        else: x, y = x0 * W, 120 + y0 * 900; e *= .6 + .4 * math.sin(t * 5 + c * 9)
        if bords: x = (x % 190) - 30 if k % 2 else W - (x % 190) + 30
        if mode in ("tombe", "monte", "place"): al = alpha * borne((y + 90) / 160) if mode != "monte" else alpha * borne((y - 40) / 260)
        else: al = alpha
        pose_calque(f, q if noms[0] != "confetti" else _confetti(k), mat(x * ech, y * ech, 64, 64, ang, e * fx, e), al)


def _confetti(k):
    n = f"_conf{k % 6}"
    if n not in _SP: q = dessin("confetti").copy(); q[..., :3] *= np.array(ARC[k % 6], A) / 255; _SP[n] = q
    return _SP[n]


def points(f, t, n, seed, v, coul, r0, r1, flou=0., force=1.):
    """Poussières, braises, lucioles : petits points de lumière ajoutés (f : décor à mi-taille)."""
    if force <= .01 or n < 1: return
    H, W = f.shape[:2]; r = np.random.default_rng(seed); c = np.zeros((H, W), A)
    for k in range(int(n)):
        x0, y0, a, b, p = r.random(5); y = (y0 * (H + 90) + t * v[1] * (.5 + a)) % (H + 90) - 45; x = (x0 * (W + 80) + t * v[0] * (.5 + a) + 16 * math.sin(t * 1.7 + p * 9)) % (W + 80) - 40; cv2.circle(c, (int(x * 8), int(y * 8)), max(4, int((r0 + (r1 - r0) * b) * 8)), float(.4 + .6 * math.sin(t * 3 + p * 20) ** 2), -1, cv2.LINE_AA, 3)
    if flou: c = cv2.GaussianBlur(c, (0, 0), flou)
    f += (c * force)[..., None] * np.array(coul, A)


def bruit(w, h, s0, o, seed):
    r = np.random.default_rng(seed); x = np.zeros((h, w), A); a = 1
    for k in range(o): n = max(2, int(s0 * 2 ** k)); g = r.random((max(2, n * h // w), n)).astype(A); g = np.hstack([g, g[:, :1]]); x += a * cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC); a *= .5
    return (x - x.min()) / (x.max() - x.min())


# ================================================================ la scène
FINS = {"or": ((1.12, 1.02, .86), (1.5, 1.05, .5)), "rose": ((1.14, .94, 1.05), (1.4, .7, 1.)), "bleu": ((.74, .92, 1.22), (.6, .95, 1.5)), "rouge": ((1.18, .62, .52), (1.6, .45, .2))}


class Decor:
    """Un lieu en trois états (calme, tension, final), à mi-taille ; états 2 et 3 fabriqués par la lumière s'ils ne sont pas peints."""
    def __init__(s, nom, W, H, secours=None, moment="jour"):
        f = lambda n: cv2.resize(charge(n), (W, H), interpolation=cv2.INTER_AREA); s.avant = None
        if nom in C.AVANT: m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.round(np.array(C.AVANT[nom]) * (W, H) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); s.avant = cv2.GaussianBlur(m, (0, 0), .8).astype(A)[..., None] / 255
        if nom and existe(f"d_{nom}_1"): s.a = f(f"d_{nom}_1")
        elif secours is not None: s.a = cv2.resize(secours, (W, H), interpolation=cv2.INTER_AREA).astype(A) / 255
        else: raise FileNotFoundError(f"décor {nom}")
        l = s.a.mean(-1, keepdims=True)
        if moment in ("nuit", "soir") and secours is None or moment == "nuit":
            k = (.84, .92, 1.14) if moment == "nuit" else (1.06, .90, .82); ch = np.clip((s.a[..., :1] - s.a[..., 2:]) * 2.2, 0, 1) * np.clip((l - .55) * 3, 0, 1); s.a = s.a * (1 - ch) * np.array(k, A) + s.a * ch * 1.18; s.a = np.clip(s.a, 0, 1.3)
        s.a = s.a * borne(.40 / max(.05, float(s.a.mean())), .9, 1.75) ** .8              # décor peint trop sombre : remonté à une clarté lisible sur téléphone
        l = s.a.mean(-1, keepdims=True); v = np.linspace(0, 1, H, dtype=A)[:, None, None]
        s.b = f(f"d_{nom}_2") if nom and existe(f"d_{nom}_2") and existe(f"d_{nom}_1") else np.clip((.55 * s.a + .45 * l) * np.array((.52, .60, .98), A) * (.75 + .5 * l), 0, 1.2)
        if nom and existe(f"d_{nom}_2"): s.b = np.clip(s.b * borne(.27 / max(.05, float(s.b.mean())), 1, 1.8), 0, 1.3)          # sombre, mais lisible sur un téléphone
        s.c = f(f"d_{nom}_3") if nom and existe(f"d_{nom}_3") and existe(f"d_{nom}_1") else np.clip(s.a * np.array((1.12, .95, .7), A) + .35 * np.clip(1 - np.abs(v - .38) * 2.4, 0, 1) * np.array((1., .75, .4), A), 0, 1.4)


class Film:
    def __init__(s, W, H, FPS, persos, decors, P, visions, places, journal=print):
        s.W, s.H, s.FPS, s.persos, s.decors, s.P, s.visions, s.places = W, H, FPS, persos, decors, P, visions, places; s.mues = []; s.rates = 0; s.w, s.h = W // 2, H // 2; w, h = s.w, s.h; s.Y, s.X = np.mgrid[0:h, 0:w].astype(A)
        s.b1, s.b2 = bruit(960, h, 3, 6, 2), bruit(960, h, 5, 6, 8); r = np.hypot((s.X - w / 2) / w, (s.Y - h * .47) / h); s.rad = .75 * r / r.max() + .25 * s.b1[:, :w]; s.rad = (s.rad - s.rad.min()) / np.ptp(s.rad); s.fondu = .6 * s.b2[:, :w] + .4 * s.Y / h; s.fondu = (s.fondu - s.fondu.min()) / np.ptp(s.fondu)
        s.vig = (1 - .17 * (((s.X - w / 2) / w) ** 2 + ((s.Y - h / 2) / h) ** 2) * 2.2)[..., None]; s.lum = {}
        for x in ("billet", "coeur", "confetti", "flocon", "bulle", "note", "etoile", "feuille", "plume", "petale", "goutte", "message", "bougie", *[f"chiffre{c}" for c in "0123456789%€"]): dessin(x)
        for k in range(6): _confetti(k)
        s.geants = {k: premul(charge(f"g_{k}")) for _a, _b, k in P["geants"] if existe(f"g_{k}")}; s.objets = {}
        for _a, _b, k, r_ in P["objets"]:
            if existe(f"o_{k}") and k not in s.objets: q = charge(f"o_{k}"); R = max(p.R for p in persos.values()); s.objets[k] = premul(reduit(q, 1.12 * R / max(q.shape[:2])))
        s.cote = {}                                                           # où montrer un objet : dans le plus grand espace libre à côté de lui, jamais sur un visage
        for sc, rs in places.items():
            xs = sorted((persos[r_].cou[0][0], r_) for r_ in rs if r_ in persos)
            for k, (x, r_) in enumerate(xs):
                g = (x - xs[k - 1][0]) / 2 if k else x - 20; d = (xs[k + 1][0] - x) / 2 if k + 1 < len(xs) else W - 20 - x; g, d = g * (1.9 if k else 1), d * (1.9 if k + 1 < len(xs) else 1); sg = 1 if d >= g else -1
                vois = xs[k + sg][0] if 0 <= k + sg < len(xs) else (W if sg > 0 else 0); s.cote[r_] = (sg, (x + vois) / 2 if 0 <= k + sg < len(xs) else x + sg * min(1.55 * persos[r_].R, (abs(vois - x) + persos[r_].R * .8) / 2))

    def _langue(s, t):
        """Hauteur des flammes, colonne par colonne : des pointes qui dansent."""
        x = np.arange(s.w); a = sum(np.abs(np.sin(x * k + t * v + p)) ** 3 * g for k, v, p, g in ((.045, 2.1, 0, .5), (.083, -3.2, 1.7, .35), (.151, 5.3, .6, .25))); return a.astype(A)

    def _fait(s, k, t):
        """(force 0..1, temps écoulé) de l'effet k à l'instant t."""
        m, e = 0., 0.
        for a, b, n, fo in s.P["faits"]:
            if n == k and a <= t < b + .6: u = fo * doux(a - .02, a + .22, t) * (1 - doux(b - .2, b + .6, t)); m, e = (u, t - a) if u > m else (m, e)
        return m, e

    def decor(s, sc, t, i):
        D = s.decors[sc]; P = s.P; ten = float(P["tension"][min(i, len(P["tension"]) - 1)]); fin = float(P["final"][min(i, len(P["final"]) - 1)]); f = cv2.addWeighted(D.a, 1 - ten, D.b, ten, 0) if ten > .004 else D.a.copy(); vis = 0.; voile = np.ones((s.h, s.w), A)
        for a, b, k in P["visions"]:                                          # le décor devient ce que la voix raconte
            if k in s.visions and a <= t < b + .7:
                u = doux(a, a + .55, t) * (1 - doux(b, b + .7, t)); m = np.clip((u * 1.25 - s.fondu) / .25, 0, 1); voile = voile * (1 - m); V_ = s.visions[k]; g = cv2.addWeighted(V_.a, 1 - .6 * ten, V_.b, .6 * ten, 0); bord = np.exp(-((s.fondu - u * 1.25 + .1) / .05) ** 2) * (0 < u < .999); f = f * (1 - m[..., None]) + g * m[..., None] + bord[..., None] * np.array((1.1, .8, .45), A) * .7; vis = max(vis, u)
        if fin > .003:
            t1, _ = FINS[P["couleur"]]; m = np.clip((fin * 1.45 - s.rad) / .35, 0, 1)[..., None]; f = f * (1 - m) + D.c * np.array(t1, A) * m
        s._av = D.avant * voile[..., None] if D.avant is not None and voile.max() > .01 else None      # tableau de bord… : il s'efface quand le décor devient un autre lieu
        return f, ten * (1 - fin), fin, vis

    def sure(s, t, sc):
        """L'image, quoi qu'il arrive : au pire sans apparitions ni effets ; None = image du style actuel."""
        for sobre in (False, True):
            try: return s.image(t, sc, sobre)
            except Exception as e:
                if not s.rates: print(f"spectacle : image {t:.2f} s ({type(e).__name__} {str(e)[:100]})", flush=True)
                s.rates += 1
        return None

    def image(s, t, sc, sobre=False):
        W, H, w, h, P = s.W, s.H, s.w, s.h, s.P; i = int(round(t * s.FPS)); f, ten, fin, vis = s.decor(sc, t, i); force = float(P["force"][min(i, len(P["force"]) - 1)]) if "force" in P else 0.
        F = (lambda k: (0., 0.)) if sobre else (lambda k: s._fait(k, t)); X, Y = s.X, s.Y; coups = [c for c in P["coups"] if 0 <= t - c < 1.2]; ec, te = F("eclair"); lueur = lambda d: min(1., (d + .034) / .17) * math.exp(-max(0., d - .13) * 3.2) * .5 if d >= 0 else 0.                    # une lueur qui monte et retombe : JAMAIS de clignotement (personnes sensibles aux flashs)
        fl = max([0.] + [lueur(t - c) for c in coups]) * (.25 + .75 * ten); fl = borne(max(fl, ec * lueur(te)))
        gy, tg = F("gyrophare"); fl = max([fl] + [1.3 * lueur(t - a) for a, _r, _x in s.mues if a > 0 and 0 <= t - a < 1.5]); coups = coups + [a for a, _r, _x in s.mues if a > 0 and 0 <= t - a < 1.2]
        # --- lumière du décor -> lumière des personnages
        pt = cv2.resize(f, (27, 48), interpolation=cv2.INTER_AREA); l = pt[:34].mean(-1); amb = pt[8:40].reshape(-1, 3).mean(0); vif = np.unravel_index(int(cv2.GaussianBlur(l, (0, 0), 3).argmax()), l.shape); cou = pt[max(0, vif[0] - 2):vif[0] + 3, max(0, vif[1] - 2):vif[1] + 3].reshape(-1, 3).mean(0); lx = (vif[1] - 13) / 13
        f = f * (1 + 1.1 * fl) + fl * np.array((.13, .15, .24), A)
        if ten > .15: n = np.roll(s.b1, -int(t * (30 + 90 * ten)), 1)[:, :w] * np.clip((Y - h * .42) / (h * .25), 0, 1) * ten; f = f * (1 - .35 * n[..., None]) + n[..., None] * (amb * .6 + .16) * .5
        # --- géant derrière eux
        for a, b, k in ([] if sobre else P["geants"]):
            if k in s.geants and a <= t < b + .8:
                u = doux(a, a + .75, t) * (1 - doux(b, b + .8, t)); q = s.geants[k]; e = min(w * 1.02 / q.shape[1], h * .60 / q.shape[0]) * (.86 + .14 * u + .012 * (t - a)) * (1 + .018 * force); bas = h * .70 + (1 - u) * h * .16; M = A([[e, 0, w / 2 - e * q.shape[1] / 2 + 3 * math.sin(t * 1.3)], [0, e, bas - e * q.shape[0]]]); g = cv2.warpAffine(q, M, (w, h), flags=cv2.INTER_AREA if e < 1 else cv2.INTER_LINEAR)
                br = np.roll(s.b2, int(t * 40), 1)[:, :w]; m = u * np.clip((bas - Y) / (h * .16) + .25 * br, 0, 1) * np.clip((u * 1.6 - (1 - br) * .6) / .3, 0, 1); al = g[..., 3] * m; au = cv2.GaussianBlur(cv2.resize(g[..., 3], (w // 4, h // 4), interpolation=cv2.INTER_AREA), (0, 0), 7); au = cv2.resize(au, (w, h)); au = cv2.GaussianBlur(au, (0, 0), 3)
                f = f * (1 - .26 * u) + (au * u * (.38 + .3 * force))[..., None] * (cou * .7 + np.array((.18, .15, .2), A)); c = g[..., :3] * (.62 + .5 * amb / max(.12, amb.mean()) * .6) * (1 + .5 * fl + .15 * force); f = f * (1 - al[..., None]) + c * m[..., None]; n = br * np.clip(1 - np.abs(Y - bas) / (h * .13), 0, 1) * u; f = f * (1 - .6 * n[..., None]) + n[..., None] * (amb * .8 + .12) * .6
        # --- effets derrière les personnages (à mi-taille)
        E = dict(ech=.5); z = lambda k, *a_, **o_: semis(f, *a_, alpha=F(k)[0], **E, **o_) if F(k)[0] > .01 else None
        z("pluie_billets", ["billet"], t, 34, 3, taille=120, vit=430); z("coeurs", ["coeur"], t, 30, 5, "monte", 115, 230, tours=.12); z("confettis", ["confetti"], t, 130, 6, taille=62, vit=380); z("neige", ["flocon"], t, 110, 7, taille=52, vit=130, tours=.4); z("bulles", ["bulle"], t, 34, 8, "monte", 80, 170, tours=0)
        z("notes", ["note"], t, 26, 9, "monte", 135, 230, tours=.1); z("etoiles", ["etoile"], t, 46, 10, "place", 120, tours=.15); z("feuilles", ["feuille"], t, 46, 11, taille=92, vit=300); z("plumes", ["plume"], t, 34, 12, taille=120, vit=170, tours=.5); z("petales", ["petale"], t, 70, 13, taille=66, vit=200); z("messages", ["message"], t, 16, 14, "monte", 105, 260, tours=0); z("bougies", ["bougie"], t, 18, 15, "place", 170, tours=0); z("chiffres", [f"chiffre{c}" for c in "3€7%1902€5846"], t, 36, 16, taille=74, vit=330, tours=0)
        k, tk = F("eclaboussure")
        if k > .01: semis(f, ["goutte"], tk, 70, 17, "jaillit", 95, alpha=k * borne(1.6 - tk), ech=.5, tours=.2)
        k = F("pluie")[0]
        if k > .01:
            r = np.random.default_rng(i); g = np.zeros((h, w), A); [cv2.line(g, (int(x), int(y)), (int(x - 8), int(y + 38)), .5, 1, cv2.LINE_AA) for x, y in r.random((90, 2)) * (w + 40, h)]; f = f * (1 - .2 * k) + (g * k)[..., None] * np.array((.55, .65, .8), A)
        k = F("flammes")[0]
        if k > .01:
            y0 = h * .755; ha = h * (.10 + .10 * k + .05 * force) * (.45 + 1.1 * s._langue(t)); v = np.clip((y0 - Y) / ha[None], -.3, 1.3); nh = len(s.b2); iy = (np.arange(nh) + int(t * 330)) % (2 * nh - 2); n = s.b2[np.where(iy < nh, iy, 2 * nh - 2 - iy)][:, 200:200 + w]     # langues de feu qui montent
            m = np.clip((1.02 - v - .75 * n) * 3.2, 0, 1) * np.clip((y0 + 7 - Y) / 14, 0, 1) * k; c = np.clip((.62 - v - .55 * n) * 2.6, 0, 1); f = f * (1 - .55 * m[..., None]) + m[..., None] * (np.array((.95, .20, .03), A) + c[..., None] * np.array((.45, .52, .10), A)); lu = np.exp(-((Y - y0) / (h * .10)) ** 2) * k; f += lu[..., None] * np.array((.24, .08, .01), A); points(f, t, 60 * k, 21, (12, -150), (1.5, .6, .15), .7, 2.)
        k = F("fumee")[0]
        if k > .01: n = np.roll(s.b1, int(t * 34), 1)[:, :w] * np.clip((Y - h * .3) / (h * .4), 0, 1); n = np.clip(n * 1.5 - .15, 0, 1); f = f * (1 - .75 * k * n[..., None]) + (k * n)[..., None] * (amb * .7 + .32) * .75
        k = F("lucioles")[0]; points(f, t, 60, 22, (8, -12), (1., 1.15, .35), 2.2, 4.6, 2.2, 2.6 * k); k = F("poussiere")[0]; points(f, t, 110, 23, (7, -8), (1., .82, .5), 1., 3., .8, 1.5 * k)
        k, tk = F("electricite")
        if k > .01:
            r = np.random.default_rng(int(t * 12)); g = np.zeros((h, w), np.uint8)
            for j in range(3):
                x, y = r.random() * w, 0; p = [(int(x), 0)]
                while y < h * .62: y += 14 + 26 * r.random(); x += (r.random() - .5) * 60; p.append((int(x), int(y)))
                cv2.polylines(g, [np.array(p)], False, 255, 2, cv2.LINE_AA)
            g = g.astype(A) / 255; f += ((g + 1.4 * cv2.GaussianBlur(g, (0, 0), 6)) * k)[..., None] * np.array((.7, .95, 1.6), A)
        k = F("trou_noir")[0]
        if k > .01: d = np.hypot((X - w / 2) / w, (Y - h * .55) / h); f *= (1 - .72 * k * np.clip((d - .16) / .30, 0, 1))[..., None]
        if gy > .01: a = tg * 7.; f += (gy * np.clip(np.cos(a), 0, 1) ** 2 * np.clip(1 - X / (w * .75), 0, 1))[..., None] * np.array((.05, .16, .95), A) * .75 + (gy * np.clip(-np.cos(a), 0, 1) ** 2 * np.clip(X / (w * .75) - .33, 0, 1))[..., None] * np.array((1., .08, .08), A) * .75
        points(f, t, 16 + 40 * ten, 3, (-150 * ten - 8, 20 * ten - 8), cou * .8 + .15, .5, 1.3, 0, .55 + .3 * ten)
        if fin > .05 or fl > .1:                                             # rayons de lumière
            g = np.clip(cv2.resize(f, (w // 4, h // 4), interpolation=cv2.INTER_AREA) - .62, 0, 1.4); cx, cy = w / 8, h * .30 / 4
            for j in range(5): zz = 1 + .0275 * 2 ** j; g = .55 * g + .45 * cv2.warpAffine(g, A([[zz, 0, cx - zz * cx], [0, zz, cy - zz * cy]]), (w // 4, h // 4))
            f += (.5 * fin) * cv2.resize(g, (w, h)); points(f, t, 60 * fin, 31, (5, -26), FINS[P["couleur"]][1], .7, 2.1, .4, fin)
        # --- personnages
        o = s._calque = getattr(s, "_calque", None) if getattr(s, "_calque", None) is not None else np.zeros((H, W, 4), A); o[:] = 0; obj = []; roles = [r for r in s.places.get(sc, []) if r in s.persos]
        for r in roles:
            p = s.persos[r]; j = min(i, p.n - 1); mo = next(((a, b, k) for a, b, k, q in ([] if sobre else P["objets"]) if q == r and k in s.objets and a - .15 <= t < b + .35), None); lv = None
            if mo: u = doux(mo[0] - .15, mo[0] + .22, t) * (1 - doux(mo[1], mo[1] + .35, t)); lv = (s.cote[r][0], u)
            mu = next(((a, x) for a, q, x in s.mues if q == r and t >= a), None)      # « je suis un loup » : il se transforme sur le mot
            if mu and (mu[0] <= 0 or t - mu[0] > .13): p = mu[1]                      # au sommet de la lueur
            m = p.dessine(o, j, t, leve=lv)
            if mo and m: obj.append((mo, (s.cote[r][1], m[1]), lv[1], p.R))
        a = o[..., 3]; ys = np.where(a[::8].max(1) > .02)[0]
        if len(ys):
            y0, y1 = int(ys[0] * 8 // 2 * 2 - 8), int(ys[-1] * 8 + 16); y0, y1 = max(0, y0), min(H, y1) // 2 * 2; c = o[y0:y1]; pb = cv2.resize(c, (w, (y1 - y0) // 2), interpolation=cv2.INTER_AREA); m = np.clip(pb[..., 3], 0, 1); ya = y0 // 2; yb = ya + pb.shape[0]
            sol = [s.persos[r].y[min(i, s.persos[r].n - 1)] / 2 for r in roles if s.persos[r].vu[min(i, s.persos[r].n - 1)]]; ys_ = float(np.median(sol)) if sol else h * .75
            # ombre portée, contact, reflet léger
            M = np.zeros((h, w), A); M[ya:yb] = m; sx = -.42 * lx if abs(lx) > .15 else .3; q = cv2.warpAffine(M, A([[1, sx, -sx * ys_], [0, -.24, ys_ * 1.24]]), (w, h)); q = cv2.GaussianBlur(q, (0, 0), 5); q[:max(0, int(ys_) - 4)] = 0; f *= (1 - (.45 if s._av is None else 0) * q)[..., None]; k0 = np.zeros((h, w), A)
            for r in roles:
                p = s.persos[r]; j = min(i, p.n - 1); cv2.ellipse(k0, (int(p.cou[j][0] / 2), int(p.y[j] / 2) + 2), (int(p.R * .36), int(p.R * .07) + 2), 0, 0, 360, float(p.vu[j]), -1)
            f *= (1 - (.6 if s._av is None else 0) * cv2.GaussianBlur(k0, (0, 0), 5))[..., None]
            # volume et lumière : ambiance du décor, lumière douce devant, liseré coloré venu de la source la plus vive
            d = cv2.distanceTransform((m > .5).astype(np.uint8), cv2.DIST_L2, 3); u = np.clip(d / 20, 0, 1); zz = cv2.GaussianBlur(20 * np.sqrt(1 - (1 - u) ** 2), (0, 0), 3); nx, ny = -cv2.Sobel(zz, cv2.CV_32F, 1, 0, ksize=3) / 8, -cv2.Sobel(zz, cv2.CV_32F, 0, 1, ksize=3) / 8; ln = 1 / np.sqrt(nx * nx + ny * ny + 1); nx *= ln; ny *= ln
            cl = amb / max(.05, amb.mean()); cl = .45 * cl + .55; niv = borne((.86 if CROQUIS else .62) + .75 * float(amb.mean()), .9 if CROQUIS else .66, 1.16); T = (cl * niv * (.80 + .35 * np.clip(-.35 * nx - .5 * ny + .75 * ln, 0, 1.2))[..., None]).astype(A)
            bx = borne(lx * 1.2, -1, 1); bo = np.clip(nx * bx * .75 - ny * .62 - .1, 0, 1) ** 1.25 * np.clip(1.2 - ln, 0, 1) ** 1.1; cb = cou / max(.15, cou.max()); cb = cb * (1.0 + .6 * fin + .4 * ten) + fl * np.array((.8, .9, 1.4), A)
            if gy > .01: T += gy * .35 * np.array((.1, .2, 1.) if math.cos(tg * 7) > 0 else (1., .1, .1), A)
            L = T * (1 + .55 * fl); L2 = cv2.resize(L, (W, y1 - y0), interpolation=cv2.INTER_LINEAR); B2 = cv2.resize((bo[..., None] * cb).astype(A), (W, y1 - y0), interpolation=cv2.INTER_LINEAR); c3 = c[..., :3]; c3c = c3 * L2 + B2 * (.32 * c[..., 3:] + .6 * c3)
            if s._av is None: rf = cv2.warpAffine(np.dstack([pb[..., :3] * .8, m]), A([[1, 0, 0], [0, -1, 2 * ys_ - ya * 1.0 + 2]]), (w, h)); rf = cv2.GaussianBlur(rf, (7, 23), 0); fd = (np.clip(1 - (Y - ys_) / (h * .2), 0, 1) * (Y > ys_) * .13)[..., None]; f = f * (1 - rf[..., 3:] * fd) + rf[..., :3] * fd
        f *= s.vig; ton = lambda v: np.clip((1 - np.exp(-v * 1.02 * (1 + .42 * v)) - .5) * 1.1 + .53, 0, 1)
        g = cv2.resize(ton(np.clip(f, 0, 1.8)), (W, H), interpolation=cv2.INTER_CUBIC); g = cv2.addWeighted(g, 1.45, cv2.GaussianBlur(g, (0, 0), 1.6), -.45, 0)   # décor bien net
        if len(ys):
            al = c[..., 3:]; av = s._av
            if av is not None: al = al * (1 - cv2.resize(av, (W, H), interpolation=cv2.INTER_LINEAR)[y0:y1, :, None])       # assis derrière le tableau de bord
            g[y0:y1] = g[y0:y1] * (1 - al) + ton(c3c / np.maximum(al, .02)) * al
        # --- objets dont on parle, au-dessus de la main
        for (a, b, k), (mx, my), u, R in obj:
            q = s.objets[k]; v = t - a; e = u * (1 + .22 * math.exp(-max(0, v) * 5) * math.sin(max(0, v) * 16)); cy = my - R * .52 - q.shape[0] * .5 + 7 * math.sin(t * 3.1); cx = borne(mx, q.shape[1] * .5 + 14, W - q.shape[1] * .5 - 14); x0, y0_, x1, y1_ = [int(v_) for v_ in (max(0, cx - R * 1.3), max(0, cy - R * 1.3), min(W, cx + R * 1.3), min(H, cy + R * 1.3))]
            if x1 > x0 and y1_ > y0_: yy, xx = np.mgrid[y0_:y1_, x0:x1].astype(A); d2 = ((xx - cx) ** 2 + (yy - cy) ** 2) / (R * .62) ** 2; an_ = np.arctan2(yy - cy, xx - cx); g[y0_:y1_, x0:x1] += (np.exp(-d2) * (.34 + .16 * np.sin(an_ * 8 + t * 1.6) ** 2) * u)[..., None] * np.array((1., .82, .45), A)
            pose_calque(g, q, mat(cx, cy, q.shape[1] / 2, q.shape[0] / 2, .07 * math.sin(t * 2.3), max(.02, e), max(.02, e)))
        # --- quelques particules devant, sur les bords seulement (jamais sur un visage)
        z2 = lambda k, n_, nb, sd, mode="tombe", ta=120, vi=520, to=1.: semis(g, n_, t, nb, sd, mode, ta, vi, .95 * F(k)[0], True, 1., to) if F(k)[0] > .01 else None
        z2("pluie_billets", ["billet"], 6, 43, ta=210, vi=620); z2("coeurs", ["coeur"], 5, 45, "monte", 130, 300, .12); z2("confettis", ["confetti"], 14, 46, ta=60, vi=560); z2("neige", ["flocon"], 12, 47, ta=58, vi=210, to=.4); z2("bulles", ["bulle"], 6, 48, "monte", 150, 240, 0); z2("feuilles", ["feuille"], 6, 49, ta=92, vi=430); z2("petales", ["petale"], 8, 50, ta=64, vi=310); z2("plumes", ["plume"], 5, 51, ta=110, vi=240, to=.5); z2("messages", ["message"], 4, 52, "monte", 170, 330, 0)
        # --- halo des parties vives, puis petite secousse sur les éclats
        q = np.clip(cv2.resize(g, (w // 2, h // 2), interpolation=cv2.INTER_AREA) - .70, 0, 1); q = cv2.GaussianBlur(q, (0, 0), 5) + cv2.GaussianBlur(q, (0, 0), 16); g = cv2.scaleAdd(cv2.resize(q, (W, H)), .30 + .22 * fin, g)
        k, tk = F("tremblement"); am = 9 * max([0.] + [math.exp(-(t - x) * 6) for x in coups]) * (.35 + .65 * ten) + 8 * k * math.exp(-tk * 2.2); img = (np.clip(g, 0, 1) * 255 + .5).astype(np.uint8)
        if am > .6: img = cv2.warpAffine(img, A([[1.018, 0, -.009 * W + am * math.sin(t * 37)], [0, 1.018, -.009 * H + am * .7 * math.cos(t * 31)]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        return img


CROQUIS = (os.environ.get("SPECTACLE_PERSOS") or "croquis") != "peints"         # choix de l'auteur (22 décembre 2026) : SES personnages, pas les peints


class PersoCroquis:
    """Le personnage habituel de la chaîne (perso_croquis.dessiner, même dessin exactement), posé dans la scène qui réagit et plus vivant :
    gestes lissés, corps qui rebondit sur la voix, élan avant chaque changement d'émotion (clignement + petit ressort : plus de saut
    d'une expression à l'autre), sursaut et recul quand le décor gronde, tête qui se penche vers celui qui parle."""
    MUES = {"loup": "loup", "chien": "chien", "chat": "chat"}

    def __init__(s, role, F, pistes, P, FPS, mue=None):
        import perso_croquis as PC
        s.role, s.mue, s.n = role, mue, len(pistes); s.nom = f"croquis {PC.silhouette(F)}" + (f" -> {mue}" if mue else ""); lis = lambda v, q: G1(np.array(v, float), q, axis=0, mode="nearest")
        s.F = dict(F, silhouette="petit", traits=PC.traits(F)) if PC.silhouette(F) == "petit" else dict(F, traits=PC.traits(F)); q = s.poses = [dict(x["pose"]) for x in pistes]; s.vu = np.array([x["vu"] for x in pistes])
        s.R = float(np.median([x["R"] for x in pistes])); ech = float(np.median([p["_ech"] for p in q])); ouv = lis([float(p.get("bouche") or 0) for p in q], .7); parle = lis(ouv, 5); t = np.arange(s.n) / FPS
        reb = lis(ouv, 2.2) - lis(ouv, 9); s.y = lis([p["y"] for p in q], 1.2); xx = lis([p["x"] for p in q], 1.2); s.ss = lis([p["s"] * ech for p in q], 1.2)
        bg, bd = lis([p["bras_g"] for p in q], 1.8), lis([p["bras_d"] for p in q], 1.8); til, pen, tq, src, pau, rou = [lis([float(p.get(k) or 0) for p in q], w) for k, w in (("tilt", 1.8), ("penche", 2), ("tq", 2.5), ("sourcils_h", 2), ("paupiere", .8), ("rougeur", 3))]
        reg = lis([tuple(p.get("regard") or (0, 0)) for p in q], .9)
        # élan au changement d'émotion : on s'écrase un peu, on cligne, puis on se détend dans la nouvelle expression
        cle = [(p.get("emo"), p.get("yeux") == "fermes", p.get("forme")) for p in q]; res = np.zeros(s.n); cli = np.zeros(s.n); der = -99
        for i in range(1, s.n):
            if cle[i][0] != cle[i - 1][0] and i - der > .7 * FPS:
                der = i; u = (np.arange(s.n) - i) / FPS; res += np.where(u < 0, -.10 * np.clip(1 + u / .14, 0, 1) ** 2, .13 * np.exp(-np.maximum(u, 0) * 7) * np.cos(np.maximum(u, 0) * 19) - .23 * np.exp(-np.maximum(u, 0) * 45)); cli = np.maximum(cli, np.exp(-(u / .055) ** 2))
        # le décor gronde : sursaut (vers le haut), puis retour en ressort ; celui qui écoute recule davantage
        for c in P.get("coups") or ():
            u = t - c; f = .5 + .5 * (1 - np.clip(parle * 4, 0, 1)); k = np.where(u >= 0, np.exp(-np.maximum(u, 0) * 4.2) * np.sin(np.minimum(np.maximum(u, 0) * 15, 40)), 0) * f; res += .16 * k; src = src + 1.3 * np.where((u > 0) & (u < 1.), np.sin(np.clip(u, 0, 1) * math.pi), 0) * f; s_ = np.sign(xx - 540 + .01); xx = xx + s_ * 16 * np.where(u > 0, np.exp(-np.maximum(u, 0) * 3), 0) * np.clip(np.maximum(u, 0) * 12, 0, 1) * f
        ten = np.asarray(P["tension"], float)[:s.n] if "tension" in P and len(P["tension"]) >= s.n else np.zeros(s.n); vers = -np.sign(xx - 540 + .01); ac = np.clip(parle * 3, 0, 1); s.xx = xx + vers * 10 * ac * (.4 + ten); til = til + vers * 3.2 * ac * (.5 + ten) + 1.1 * np.sin(t * 1.7 + len(role)); sq = np.clip(G1(res, 1.5, mode="nearest") + .16 * reb + .012 * np.sin(t * 2.3 + len(role)), -.20, .24)
        cache = np.zeros((s.n, 2))                                                # une main devant la bouche pendant qu'il parle : elle s'écarte (on doit VOIR qui parle)
        for i, p in enumerate(q):
            if p.get("emo") == "chuchote": continue
            g_ = PC._geom(s.F, dict(p, bras_g=tuple(bg[i]), bras_d=tuple(bd[i]))); b_ = np.array((g_["tc"][0], g_["tc"][1] + .45 * g_["R"]))
            for j in (0, 1):
                a_, m_ = np.array(g_["bras"][j][1]), np.array(g_["bras"][j][2]); k = np.clip(((b_ - a_) @ (m_ - a_)) / max(1., (m_ - a_) @ (m_ - a_)), 0, 1); cache[i, j] = float(np.hypot(*(a_ + k * (m_ - a_) - b_)) < .55 * g_["R"]) * float(ouv[max(0, i - 6):i + 7].max() > .08)
        cache = np.clip(lis(cache, 4.) * 1.7, 0, 1); bg = bg * (1 - cache[:, :1]) + np.array((-52., -62.)) * cache[:, :1]; bd = bd * (1 - cache[:, 1:]) + np.array((52., 62.)) * cache[:, 1:]
        ge = 1 + .22 * ac                                                         # gestes plus larges quand il parle
        for i, p in enumerate(q):
            p.update(x=float(s.xx[i]), y=float(s.y[i]), s=float(s.ss[i]), bras_g=(float(bg[i][0] * ge[i]), float(bg[i][1])), bras_d=(float(bd[i][0] * ge[i]), float(bd[i][1])), tilt=float(til[i]), penche=float(pen[i] + vers[i] * .5 * ac[i] * ten[i]), tq=float(tq[i]), bouche=float(ouv[i]), regard=(float(reg[i][0]), float(reg[i][1])),
                     sourcils_h=float(src[i]), paupiere=float(max(pau[i], cli[i] * 1.6)), rougeur=float(rou[i]), sq=float(sq[i]), assis=False, meuble=None)
        g = [PC._geom(s.F, p) for p in q]; s.tc = np.array([a["tc"] for a in g]); s.cou = np.array([(a["x"], a["cou"]) for a in g]); s.PC = PC

    def dessine(s, o, i, t, dx=0, leve=None):
        if not s.vu[i]: return None
        p, main, PC = s.poses[i], None, s.PC
        if leve and leve[1] > .01:                                               # il tend l'objet dont il parle
            sg, u = leve; k = "bras_g" if sg < 0 else "bras_d"; a = p[k]; p = dict(p, **{k: (a[0] * (1 - u) + sg * 62 * u, a[1] * (1 - u) + sg * 88 * u)})
        g = PC._geom(s.F, p); R = g["R"]
        if leve: main = g["bras"][0 if leve[0] < 0 else 1][2]
        F = s.F
        if s.mue: p = dict(p, costume=dict(p.get("costume") or {}, teint=s.POIL[s.mue]), peau=s.POIL[s.mue]); s._bete(o, g, t, i, False)
        x0, x1 = int(max(0, g["x"] - 5 * R)), int(min(o.shape[1], g["x"] + 5 * R)); y0, y1 = int(max(0, g["tc"][1] - 2.7 * R)), int(min(o.shape[0], p["y"] + .7 * R)); z = []
        for fond in (255, 0):                                                    # même dessin sur blanc et sur noir : on en tire la transparence exacte
            im = np.full((o.shape[0], o.shape[1], 3), fond, np.uint8) if False else np.full((y1, o.shape[1], 3), fond, np.uint8); PC.dessiner(im, F, dict(p)); z.append(im[y0:y1, x0:x1].astype(A) / 255)
        al = np.clip(1 - (z[0] - z[1]).mean(-1), 0, 1); al = np.where(al < .012, 0, al); c = np.minimum(z[1], al[..., None]); sl = o[y0:y1, x0:x1]; sl[..., :3] = sl[..., :3] * (1 - al[..., None]) + c; sl[..., 3] = sl[..., 3] * (1 - al) + al
        if s.mue: s._bete(o, g, t, i, True)
        return main

    POIL = {"loup": (150, 156, 172), "chien": (196, 152, 104), "chat": (226, 160, 92)}
    def _bete(s, o, g, t, i, devant):
        """« Je suis un loup » : c'est LUI qui se transforme (même tête, mêmes habits) : oreilles, joues de fourrure, truffe, crocs, queue, au trait de la chaîne."""
        R = g["R"]; tx, ty = g["tc"]; c = np.array(s.POIL[s.mue], A) / 255; e = max(2., R * .045); x0, y0 = max(0, int(tx - 3.2 * R)), max(0, int(ty - 2.6 * R)); sl = o[y0:int(g["hanche"] + 2.2 * R), x0:int(tx + 3.2 * R)]
        def f(pts, col, trait=1.):
            q = np.round((np.array(pts, float) - (x0, y0)) * 16).astype(np.int32); m = np.zeros(sl.shape[:2], np.uint8); cv2.fillPoly(m, [q], 255, cv2.LINE_AA, 4); m = m.astype(A)[..., None] / 255; sl[:] = sl * (1 - m) + np.dstack([np.broadcast_to(np.array(col, A), sl.shape[:2] + (3,)) * m, m])
            if trait: m = np.zeros(sl.shape[:2], np.uint8); cv2.polylines(m, [q], True, 255, max(1, int(round(e * trait))), cv2.LINE_AA, 4); m = m.astype(A)[..., None] / 255; sl[:] = sl * (1 - m) + np.dstack([np.broadcast_to(ENCRE, sl.shape[:2] + (3,)) * m, m])
        if not devant:                                                          # queue touffue qui remue, joues de fourrure
            b = math.sin(t * 5.5) * .22; h = np.array((g["x"], g["hanche"])); u = np.linspace(0, 1, 16); ax = np.c_[h[0] + R * (.2 + 1.25 * u), h[1] - R * (.1 + 1.15 * u ** 1.6) + R * b * u]; w = R * (.10 + .30 * np.sin(np.pi * np.clip(u * .92 + .04, 0, 1)) ** .8); f(np.r_[ax + np.c_[w * .5, w], (ax - np.c_[w * .5, w])[::-1]], c * .86)
            for k in (-1, 1):
                p = []
                for j, a in enumerate(np.linspace(-.35, 1.05, 6)): l = 1.17 + .11 * (j % 2) + .06 * (j == 3); p += [(tx + k * R * .97 * math.cos(a), ty + R * .97 * math.sin(a)), (tx + k * R * (l * .5 + .54) * math.cos(a + .10), ty + R * (l * .5 + .54) * math.sin(a + .10)), (tx + k * R * l * math.cos(a + .24), ty + R * l * math.sin(a + .24))]
                f(p + [(tx + k * R * .5, ty + R * .5)], c * .92, .8)
            return
        fr = .06 * math.sin(t * 9) * (math.sin(t * 1.3) > .6)
        for k in (-1, 1):                                                       # oreilles dressées, devant les cheveux
            q = lambda a, d: (tx + k * R * d * math.sin(a), ty - R * d * math.cos(a)); f([q(.26, .93), q(.36 + fr * .5, 1.24), q(.56 + fr, 1.62), q(.86 + fr * .5, 1.26), q(1.04, .95), q(.65, .84)], c * .92, .8); f([q(.45, 1.0), q(.48 + fr * .5, 1.20), q(.57 + fr, 1.44), q(.76 + fr * .5, 1.20), q(.84, 1.0)], (.33, .29, .36), 0)
        nx, ny = tx + s.poses[i]["tq"] * R * .25, ty + R * .17; T = np.linspace(0, 2 * math.pi, 20, endpoint=False); f(np.c_[nx + R * .15 * np.cos(T), ny + R * .10 * np.sin(T) - R * .02 * np.cos(2 * T)], (.09, .08, .10)); f(np.c_[nx - R * .05 + R * .04 * np.cos(T), ny - R * .04 + R * .022 * np.sin(T)], (.85, .87, .95), 0)
        if s.mue == "loup":
            by = ty + R * .47
            for k in (-1, 1): f([(nx + k * R * .22 - R * .065, by), (nx + k * R * .22 + R * .065, by), (nx + k * R * .22, by + R * .23)], (1., .99, .95), .45)
        else:
            for k in (-1, 1):
                for d in (-.06, .05): f([(nx + k * R * .28, ny + R * (.14 + d * .6)), (nx + k * R * .72, ny + R * (.12 + d * 2)), (nx + k * R * .28, ny + R * (.155 + d * .6))], ENCRE, 0)


def preparer(sk, W, H, FPS, nf, ph, roles, places, fiches, B, decors, piste, journal=print):
    """Tout ce qu'il faut avant le dessin : partition, personnages, décors. None si ce son ne s'y prête pas (style actuel gardé).
    piste(role, i) : ce que le moteur a prévu pour ce personnage à l'image i (position, gestes, regard, bouche)."""
    if not fiches or not os.path.exists(f"{DOSSIER}/reperes.json"): return None
    if any((fiches.get(r) or {}).get("espece") for r in roles): journal("spectacle : animal ou objet qui parle, style actuel"); return None
    duree = nf / FPS; lieux = list((B or {}).get("lieux") or []); premier = min(places) if places else 0; lieu = lieux[premier] if premier < len(lieux) else (lieux[0] if lieux else "salon"); q_ = [dict(q, texte=q.get("texte") or "") for q in ph]
    if "_spectacle_ia" not in sk: sk["_spectacle_ia"] = V._ia([dict(q, texte=q["texte"]) for q in q_], duree)     # une seule demande, partagée avec les machines d'aide
    P = V.partition(q_, duree, lieu, FPS, ia=False, idees=sk["_spectacle_ia"], journal=journal, peint=lambda n: existe(n) and not (CROQUIS and n[:2] == "g_" and n[2:] in C.HUMAINS)); moment = str((B or {}).get("moment") or "jour"); persos, pris = {}, []
    if CROQUIS: P["geants"] = [g for g in P["geants"] if g[2] not in C.HUMAINS]     # pas de personnage peint à côté des personnages de la chaîne
    fi = (sk.get("fiche") or {}) if isinstance(sk.get("fiche"), dict) else {}
    for r in roles:
        sc = next((k for k, v in places.items() if r in v), None)
        if sc is None: continue
        cost = ((B or {}).get("costumes") or {}).get(r) or {}; met = " ".join(str(x) for x in (sk.get("invite_role") if r == "invite" else "", cost.get("metier") or ""))
        if CROQUIS: persos[r] = PersoCroquis(r, dict(fiches[r]), [piste(r, sc, i) for i in range(nf)], P, FPS); continue
        p = Perso(r, dict(fiches[r]), cost, [piste(r, sc, i) for i in range(nf)], next((k for a, q, k in P["mues"] if q == r and a <= 0), None), met, str(cost.get("tenue") or ""), pris); pris.append(p.n_corps); persos[r] = p; p._c = premul(p.corps)
    if not persos: return None
    mues = []
    for a, r, k in P["mues"]:                                                  # deuxième apparence, prête d'avance
        sc = next((x for x, v in places.items() if r in v), None)
        if a > 0 and r in persos and CROQUIS:
            if k in PersoCroquis.MUES: mues.append((a, r, PersoCroquis(r, dict(fiches[r]), [piste(r, sc, i) for i in range(nf)], P, FPS, mue=k)))
            continue
        if a > 0 and r in persos and existe(C.SPECIAUX[k][1]):
            p = Perso(r, dict(fiches[r]), ((B or {}).get("costumes") or {}).get(r) or {}, [piste(r, sc, i) for i in range(nf)], k); p._c = premul(p.corps); mues.append((a, r, p))
    D = {}; gr = " ".join(q["texte"] for q in q_)[:300]; choisis = sk.setdefault("_spectacle_lieux", {})                 # partie 2 : le même lieu que la partie 1 (suites.py)
    for sc in places:
        l = lieux[sc] if sc < len(lieux) else lieu; im = decors.get(sc); n = choisis.get(str(sc)) or variante(l, gr) or (None if im is not None else "salon"); choisis[str(sc)] = n if n and existe(f"d_{n}_1") else None; D[sc] = Decor(choisis[str(sc)], W // 2, H // 2, im, moment)
    vis = {k: Decor(k, W // 2, H // 2, None, moment if moment == "nuit" else "jour") for _a, _b, k in P["visions"] if existe(f"d_{k}_1")}; F = Film(W, H, FPS, persos, D, P, vis, places); F.mues = mues
    for t in np.linspace(.2, max(.3, duree - .3), 5): F.image(float(t), next(iter(places)))                         # répétition générale : un défaut se voit ICI, pas au milieu de la vidéo
    F._calque = None; journal("spectacle : " + ", ".join(f"{r} = {p.nom}" for r, p in persos.items())); return F
