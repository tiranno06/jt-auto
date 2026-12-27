"""Sous-titres incrustés de la vidéo d'origine (choix de l'auteur du 6 novembre 2026, idée 21). Réglage OCR=0 pour couper.

Beaucoup de créateurs écrivent leurs répliques à l'écran, souvent d'une couleur par personnage. Le robot les lit (RapidOCR, gratuit,
sur la machine : une image toutes les 0,6 s) et s'en sert de deux façons, seulement si ces textes sont bien les sous-titres du
dialogue (assez de mots en commun avec ce qu'on entend) :
1. les MOTS : là où Whisper et le texte écrit ne disent pas la même chose, l'IA choisit d'après le sens (le texte du créateur
   est souvent le bon : prénoms, argot), les instants ne changent pas (`corriger_mots`) ;
2. QUI PARLE : si chaque couleur de sous-titre correspond nettement à une voix, une phrase écrite de la couleur de A mais rangée
   sur la voix de B revient à A (jamais une voix « sûre », reconnue mot par mot : `couleurs_voix`).
La lecture de texte perd parfois les accents (« telephone ») : on compare les mots sans accents."""
import difflib, os, re, unicodedata

PAS = 0.6
_OCR = {}


def actif(): return os.environ.get("OCR", "1") != "0"


def _sans_accents(w):
    return "".join(c for c in unicodedata.normalize("NFD", str(w).lower()) if unicodedata.category(c) != "Mn")


def _nu(w): return re.sub(r"[^\w']", "", _sans_accents(w).replace("’", "'"))


def _moteur():
    if "m" not in _OCR:
        try:
            from rapidocr_onnxruntime import RapidOCR
            _OCR["m"] = RapidOCR()
        except Exception: _OCR["m"] = None
    return _OCR["m"]


COULEURS = (("blanc", None), ("jaune", 30), ("orange", 18), ("rouge", 0), ("rose", 165), ("violet", 140), ("bleu", 110), ("cyan", 90), ("vert", 60))


def couleur(zone_bgr):
    """Couleur du texte d'une zone (le remplissage des lettres : la couleur claire la plus présente, pas le contour noir)."""
    import cv2, numpy as np
    if zone_bgr.size == 0: return None
    hsv = cv2.cvtColor(zone_bgr, cv2.COLOR_BGR2HSV).reshape(-1, 3).astype(np.int32)
    vif = hsv[hsv[:, 2] > 150]                                             # lettres claires (le contour et le fond foncé sont écartés)
    if len(vif) < 20: return None
    sat = vif[vif[:, 1] > 90]
    if len(sat) < 0.35 * len(vif): return "blanc"
    h = int(np.median(sat[:, 0]))                                          # teinte OpenCV : 0-180
    best = min((c for c in COULEURS if c[1] is not None), key=lambda c: min(abs(h - c[1]), 180 - abs(h - c[1])))
    return best[0]


def _immobile(vus, n):
    """Premier passage (n images étalées sur toute la vidéo) : aucun texte, ou seulement un texte posé du début à la fin. Un seul texte qui va et vient
    (sous-titre, nom de personnage) et tout est relu, image par image, comme avant."""
    if n < 6: return False
    groupes = []
    for v in vus:
        g = next((g for g in groupes if difflib.SequenceMatcher(None, _nu(g[0]["txt"]), _nu(v["txt"])).ratio() > 0.85), None)
        if g: g.append(v)
        else: groupes.append([v])
    return all(len({v["t"] for v in g}) >= 0.8 * n for g in groupes)


_AVANCE = {}


def d_avance(video):
    """Lance la lecture dans un fil à part, pendant que les transcriptions attendent leurs réponses. OCR_AVANCE=0 pour couper."""
    if os.environ.get("OCR_AVANCE", "1") == "0" or not actif() or not video or not os.path.exists(video): return
    from concurrent.futures import ThreadPoolExecutor
    ex = ThreadPoolExecutor(1); _AVANCE.clear(); _AVANCE[video] = ex.submit(lire, video); ex.shutdown(wait=False)


def recuperer(video):
    """Les lignes lues d'avance, ou lues maintenant."""
    f = _AVANCE.pop(video, None)
    try: return f.result(timeout=400) if f else lire(video)
    except Exception as e: __import__("pannes").avale(e); return lire(video)


def lire(video, journal=print, pas=PAS):
    """Lignes de texte vues à l'écran : [{deb, fin, t, couleur, n}] (n = nombre d'images où la ligne est vue)."""
    if not actif() or not video or not os.path.exists(video): return []
    m = _moteur()
    if m is None: journal("  sous-titres de l'original : lecture de texte indisponible (RapidOCR absent)"); return []
    import cv2
    cap = cv2.VideoCapture(video); fps = cap.get(cv2.CAP_PROP_FPS) or 30; n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    vus, k = [], 0; saut = max(1, int(round(pas * fps))); images = list(range(0, n, saut)); rapide = os.environ.get("OCR_RAPIDE", "1") != "0" and len(images) >= 24
    if rapide: images = images[::4] + [x for q, x in enumerate(images) if q % 4]   # une image sur 4 d'abord ; rien d'écrit qui change = le reste est inutile
    for q, k in enumerate(images):
        if rapide and q == -(-len(range(0, n, saut)) // 4) and _immobile(vus, q):
            journal(f"  textes à l'écran : rien qui change sur {q} images, lecture arrêtée là"); pas *= 4; break
        cap.set(cv2.CAP_PROP_POS_FRAMES, k); ok, im = cap.read()
        if not ok: continue
        t = k / fps; h, w = im.shape[:2]
        if w > 720: im = cv2.resize(im, (720, int(h * 720 / w)), interpolation=cv2.INTER_AREA); h, w = im.shape[:2]
        try: res, _ = m(im)
        except Exception: res = None
        for b, txt, sc in res or []:
            txt = str(txt).strip(); xs = [p[0] for p in b]; ys = [p[1] for p in b]
            if float(sc) < 0.8 or len(re.findall(r"[^\W\d_]", txt)) < 3 or re.search(r"tiktok|@\w", txt, re.I): continue
            if min(ys) < 0.06 * h: continue                                # haut de l'image : pseudo, filigrane
            z = im[int(max(0, min(ys))):int(max(ys)), int(max(0, min(xs))):int(max(xs))]
            vus.append(dict(t=round(t, 2), txt=txt, y=(min(ys) + max(ys)) / 2 / h, couleur=couleur(z)))
    cap.release()
    lignes = []                                                            # même texte sur des images qui se suivent = une ligne
    for v in sorted(vus, key=lambda v: (v["t"], v["y"])):
        prec = next((l for l in reversed(lignes) if v["t"] - l["fin"] <= pas * 1.6 and difflib.SequenceMatcher(None, _nu(l["t"]), _nu(v["txt"])).ratio() > 0.85), None)
        if prec: prec["fin"] = v["t"]; prec["n"] += 1; prec["couleurs"].append(v["couleur"])
        else: lignes.append(dict(deb=v["t"], fin=v["t"], t=v["txt"], n=1, couleurs=[v["couleur"]]))
    for l in lignes:
        c = [x for x in l.pop("couleurs") if x]; l["couleur"] = max(set(c), key=c.count) if c else None
        l["deb"] = round(max(0.0, l["deb"] - pas / 2), 2); l["fin"] = round(l["fin"] + pas / 2, 2)
    return lignes


def legende(lignes, duree):
    """Texte posé par le créateur sur toute la vidéo (« Pov: t'es au bureau et GTA 6 sort demain », « comment les meufs organisent
    leurs plans ») : lignes vues pendant au moins 40 % de la durée. Audit du 23 novembre 2026 : ce texte disait le lieu et qui sont
    les personnages, et le robot ne le lisait pas (chambre au lieu du bureau, filles dessinées en garçons)."""
    if not lignes or not duree: return ""
    vues = [l for l in lignes if float(l.get("fin", 0)) - float(l.get("deb", 0)) >= 0.4 * float(duree)]
    return " ".join(str(l.get("t") or "") for l in sorted(vues, key=lambda l: l.get("deb", 0)))[:300]


def lignes_legende(lignes, duree):
    """Les lignes du texte posé sur toute la vidéo (vues pendant au moins 40 % de la durée)."""
    if not lignes or not duree: return []
    return [str(l.get("t") or "") for l in lignes if float(l.get("fin", 0)) - float(l.get("deb", 0)) >= 0.4 * float(duree)]


def etiquettes(lignes, legende=()):
    """Noms de personnages ÉCRITS à l'écran par le créateur (audit du 24 novembre 2026 : zequoiza joue « Lamine Yamal », « Pedri »,
    « Hansi Flick », « Été 2026 »… et écrit le nom de celui qu'il joue à chaque plan ; le robot lisait ce texte sans s'en servir).
    Une étiquette = un texte court (1 à 4 mots, 25 caractères au plus), vu sur 2 images au moins, qui ne fait pas partie du texte
    posé sur toute la vidéo ni des sous-titres (lignes de plus de 4 mots). Il en faut 2 différentes au moins, ou 1 seule qui va et
    vient (le personnage non étiqueté est alors l'autre). Renvoie [[début, fin, nom]] triés, ou []."""
    leg = {_nu(x) for x in ([legende] if isinstance(legende, str) else (legende or ())) if x}
    cand = []
    for l in lignes or []:
        t = str(l.get("t") or "").strip(); mots_ = t.split()
        if not 1 <= len(mots_) <= 4 or len(t) > 25 or not re.search(r"[^\W\d_]{3}", t): continue
        if not (t[0].isupper() or t[0].isdigit()): continue                # un nom commence par une majuscule (« est passé » : non)
        if _nu(t) in leg: continue                                         # une ligne du texte posé sur la vidéo (« est passé ») ;
                                                                           # (« Lamine Yamal » est AUSSI dans le titre : gardé)
        cand.append([float(l.get("deb", 0)), float(l.get("fin", 0)), t, int(l.get("n") or 1)])
    vus = {}
    for a, b, t, n in cand: vus[_nu(t)] = vus.get(_nu(t), 0) + n
    noms = {k for k, v in vus.items() if v >= 2}
    cand = [c for c in cand if _nu(c[2]) in noms]
    if not cand: return []
    if len(noms) == 1 and len(cand) < 2: return []                         # une seule étiquette, posée une fois : un titre, pas un nom
    propre = {}
    for a, b, t, n in cand: propre.setdefault(_nu(t), t)                  # même orthographe pour toutes les apparitions
    return [[round(a, 2), round(b, 2), propre[_nu(t)]] for a, b, t, n in sorted(cand)]


def _lettres(w): return re.sub(r"[^a-z0-9]", "", _sans_accents(w))


def aligner(mots, lignes):
    """Chaque mot entendu face au texte écrit à l'écran, LETTRE PAR LETTRE (la lecture de texte colle souvent les mots :
    « SalutMauricetuvas… »). Renvoie (accord, [(i, morceau écrit ou None, ligne)]) : accord = part des lettres retrouvées."""
    lw = [_lettres(m["w"]) for m in mots]; A = "".join(lw)
    O, src, lig = "", [], []                                               # texte écrit (sans espaces), lettre d'origine, n° de ligne
    for k, l in enumerate(sorted(lignes, key=lambda l: l["deb"])):
        for c in str(l["t"]):
            x = _lettres(c)
            if x: O += x; src.append(c); lig.append(k)
    if not A or not O: return 0.0, []
    ls = sorted(lignes, key=lambda l: l["deb"])
    sm = difflib.SequenceMatcher(None, A, O, autojunk=False)
    vers = [None] * (len(A) + 1)                                           # position de chaque lettre entendue dans le texte écrit
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        for i in range(i1, i2 + 1):
            if op == "delete": vers[i] = j1
            else: vers[i] = j1 + round((i - i1) * (j2 - j1) / max(1, i2 - i1))
    egal = sum(b.size for b in sm.get_matching_blocks())
    out, pos = [], 0
    for i, w in enumerate(lw):
        a0, a1 = pos, pos + len(w); pos = a1
        if not w or vers[a0] is None or vers[a1] is None or vers[a1] <= vers[a0]: out.append((i, None, None)); continue
        j0, j1 = vers[a0], vers[a1]
        out.append((i, "".join(src[j0:j1]), ls[lig[min(j0, len(lig) - 1)]]))
    return egal / max(1, len(A)), out


def sous_titres(mots, lignes):
    """Ces textes sont-ils les sous-titres du dialogue ? (part des lettres entendues qu'on retrouve écrites, dans l'ordre)."""
    if not mots or not lignes: return 0.0
    return aligner(mots, lignes)[0]


def corriger_mots(mots, lignes, B=None, journal=print):
    """Mots entendus différemment de ce qui est écrit à l'écran : l'IA choisit d'après le sens (instants inchangés)."""
    if not mots or not lignes: return mots
    accord, paires = aligner(mots, lignes)
    if accord < 0.6:
        journal(f"  textes à l'écran de l'original : pas des sous-titres du dialogue ({round(100 * accord)} % de lettres en commun)"); return mots
    doutes = []
    for i, ecrit, l in paires:
        if not ecrit or l is None or l["n"] < 2: continue                  # vu sur au moins 2 images (lecture fiable)
        if _lettres(ecrit) == _lettres(mots[i]["w"]): continue
        if abs(float(mots[i]["s"]) - (l["deb"] + l["fin"]) / 2) > 6: continue   # trop loin dans le temps : mauvais alignement
        r = difflib.SequenceMatcher(None, _lettres(ecrit), _lettres(mots[i]["w"])).ratio()
        if r >= 0.4 and 2 <= len(_lettres(ecrit)) <= 20: doutes.append(([i], [ecrit]))
    corr = 0
    if doutes:
        import equipe
        choix = equipe._arbitrer(mots, doutes)
        for k, (idx, alt) in enumerate(doutes):
            if choix.get(k) != "B": continue
            for i, w in zip(idx, alt):
                fin = re.search(r"[.,!?…;:]*$", mots[i]["w"]).group()
                mots[i] = dict(mots[i], w=re.sub(r"[.,!?…;:]+$", "", w.strip()) + fin); corr += 1
    if B is not None:
        B.note("ingé son", "sous-titres écrits par le créateur relus", True,
               f"{round(100 * accord)} % des lettres entendues écrites à l'écran, {len(doutes)} doute(s), {corr} mot(s) corrigé(s)")
    return mots


# ------------------------------------------------------------------ le texte ÉCRIT fait foi (22 décembre 2026)
ECRIT_FAIT_FOI = 0.75        # part des lettres entendues retrouvées à l'écran : ce sont bien les sous-titres du créateur
ETAT = {"accord": 0.0}


def _lu(w):
    """Lettres comparables : la lecture confond l, I, 1 et i, 0 et o."""
    return _lettres(w).translate(str.maketrans("i10", "llo"))


def _utiles(mots, lignes):
    """Sans les textes posés sur l'image (logo « BANQUE », titre, enseigne, étiquette) : une ligne doit ressembler à ce qui se dit au même
    moment, ou être une vraie phrase vue une seule fois."""
    par = {}
    for l in lignes: par.setdefault(_lu(l["t"]), []).append(l)
    def la(l):                                                             # part de la ligne entendue autour de cet instant
        x = _lu(l["t"]); autour = "".join(_lu(m["w"]) for m in mots if l["deb"] - 2 <= float(m["s"]) <= l["fin"] + 1.5)
        return sum(b.size for b in difflib.SequenceMatcher(None, x, autour, autojunk=False).get_matching_blocks() if b.size >= min(3, len(x))) / max(1, len(x))
    out = []
    for x, ls in par.items():
        if not x: continue
        n = sum(l["n"] for l in ls); r = [la(l) for l in ls]
        if len(ls) >= 3 or n >= 8:                                         # souvent là : seulement si on le dit à chaque fois
            if min(r) >= 0.6: out += ls
        else: out += [l for l, y in zip(ls, r) if y >= 0.5 or (len(ls) == 1 and len(x) >= 8 and " " in l["t"].strip())]
    return out


def passages(mots, lignes):
    """(accord, [(1er mot, dernier mot, texte écrit)]) : passages entendus autrement que ce que le créateur a écrit."""
    lw = [_lu(m["w"]) for m in mots]; A = "".join(lw); qui = [i for i, w in enumerate(lw) for _ in w]
    ls = sorted(_utiles(mots, lignes), key=lambda l: l["deb"]); brut, B, pos, lig = "", "", [], []
    for k, l in enumerate(ls):
        for c in l["t"]:
            for x in _lu(c): B += x; pos.append(len(brut)); lig.append(k)
            brut += c
        brut += " "
    if not A or not B: return 0.0, []
    sm = difflib.SequenceMatcher(None, A, B, autojunk=False); accord = sum(b.size for b in sm.get_matching_blocks()) / len(A)
    vers = [0] * (len(A) + 1); faux = set()
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        for i in range(i1, i2): vers[i] = j1 + round((i - i1) * (j2 - j1) / (i2 - i1))
        if op != "equal":
            if i2 > i1: faux |= {qui[i] for i in range(i1, i2)}
            elif 0 < i1 < len(A): faux |= {qui[i1 - 1], qui[i1]} if qui[i1 - 1] == qui[i1] or j2 - j1 > 2 else set()
    vers[len(A)] = len(B); debut, n = [], 0
    for w in lw: debut.append(n); n += len(w)
    out, idx = [], sorted(faux)
    while idx:
        a = z = idx.pop(0)
        while idx and idx[0] - z <= 2: z = idx.pop(0)
        j0, j1 = vers[debut[a]], vers[debut[z] + len(lw[z])] if debut[z] + len(lw[z]) < len(A) else len(B)
        if j1 <= j0: continue
        while j0 > 0 and brut[pos[j0] - 1] not in " '’-": j0 -= 1          # mots écrits entiers
        x1 = pos[j1 - 1] + 1
        while x1 < len(brut) and brut[x1] != " ": x1 += 1
        while j1 < len(B) and pos[j1] < x1: j1 += 1
        while a > 0 and vers[debut[a - 1]] >= j0 and vers[debut[a]] > j0: a -= 1   # mots collés à l'écran : les mots entendus correspondants aussi
        while z + 1 < len(lw) and vers[debut[z + 1]] < j1: z += 1
        while idx and idx[0] <= z: idx.pop(0)
        if out and a <= out[-1][1]: continue
        txt = brut[pos[j0]:x1].strip(); l0, l1 = ls[lig[j0]], ls[lig[j1 - 1]]
        entendu = "".join(lw[a:z + 1])
        if l0["deb"] - 1.2 > float(mots[a]["e"]) + 0.6 or l1["fin"] + 1.2 < float(mots[z]["s"]): continue   # pas au même moment
        if not 0.35 <= (len(_lu(txt)) + 1) / (len(entendu) + 1) <= 2.8 or len(_lu(txt)) > 90 or _lu(txt) == entendu: continue
        if re.search(r"\d", txt) or re.search(r"\d", " ".join(m["w"] for m in mots[a:z + 1])): continue   # nombres : « 6.000€ », « 2 fois »
        out.append((a, z, txt))
    return accord, out


def _remettre(passes, mots):
    """Accents et espaces du texte lu (« bonfaiteslevirement » -> « bon faites le virement ») par l'IA gratuite, acceptés SEULEMENT si les
    lettres sont exactement les mêmes : elle ne peut rien inventer. Renvoie {n°: texte}."""
    import ecrire, reseau
    if not passes or not reseau.ia_disponible(): return {}
    lignes = [f"{k}. …{' '.join(m['w'] for m in mots[max(0, a - 6):a])} [{t}] {' '.join(m['w'] for m in mots[z + 1:z + 6])}…" for k, (a, z, t) in enumerate(passes[:60])]
    outil = {"name": "textes", "description": "Chaque passage entre crochets, bien écrit.",
             "input_schema": ecrire._schema({"textes": {"type": "array", "items": ecrire._schema({"n": {"type": "integer"}, "texte": {"type": "string"}}, ["n", "texte"])}}, ["textes"])}
    txt = ("Sous-titres français lus par un logiciel sur une vidéo : il a perdu des accents et collé des mots. Pour chaque passage entre "
           "[crochets], rends UNIQUEMENT ce passage avec les espaces, accents, apostrophes et ponctuation corrects. Ne change, n'ajoute et "
           "n'enlève AUCUNE lettre (un I peut être un l) :\n\n" + "\n".join(lignes))
    try: r = ecrire._appel(reseau.claude(), None, [{"role": "user", "content": txt}], outil, max_tokens=4000)
    except Exception as e: print(f"  sous-titres écrits : mise au propre impossible ({str(e)[:100]})", flush=True); return {}
    out = {}
    for x in ecrire._liste((r or {}).get("textes")):
        try: k, t = int(x.get("n")), str(x.get("texte") or "").strip(" []…")
        except (AttributeError, TypeError, ValueError): continue
        if 0 <= k < len(passes) and t and _lu(t) == _lu(passes[k][2]): out[k] = t
    return out


def _sans_ia(t, mots):
    """Sans IA : accents repris des mots déjà entendus ; un passage aux mots collés est refusé."""
    voc = {_lu(m["w"]): re.sub(r"^\W+|\W+$", "", m["w"]).lower() for m in mots}; bon = []
    for w in re.sub(r"\bI(?=['’])", "l", t).split():
        nu = re.sub(r"^\W+|\W+$", "", w); v = voc.get(_lu(nu), nu) if nu else ""
        if len(_lettres(nu)) > 13: return None
        if nu[:1].isupper(): v = v[:1].upper() + v[1:]
        bon.append(w.replace(nu, v, 1) if nu else w)
    return re.sub(r"\s+([.,])", r"\1", " ".join(bon))


def _mal_lus(P, propre, mots, dico=None):
    """Passages écrits que l'image a mal rendus (26 décembre 2026 : « troplalloco », « cceur », « pasjejoueIa » remplaçaient des mots bien entendus) :
    plus de mots absents du dictionnaire dans le texte lu que dans ce qu'on entend, ou un mot censuré (« enc*ler »). -> {n°}. ECRIT_CONTROLE=0."""
    if os.environ.get("ECRIT_CONTROLE", "1") == "0" or not P: return set()
    lus = [propre.get(k) or _sans_ia(t, mots) or "" for k, (a, z, t) in enumerate(P)]; dits = [" ".join(m["w"] for m in mots[a:z + 1]) for a, z, _ in P]
    faux = {k for k, t in enumerate(lus) if "*" in t}
    try: I = (dico or __import__("orthographe").mots_inconnus)(lus + dits)
    except Exception as e: __import__("pannes").avale(e); I = {}
    n = len(P); return faux | {k for k in range(n) if len(I.get(k) or []) > len(I.get(n + k) or [])}


def ecrit_fait_foi(mots, lignes, B=None, journal=print):
    """Le créateur a écrit ses sous-titres : son texte remplace ce qui a été mal entendu (« Fais-le changer tous les deux » -> « On va se
    venger tous les deux »). Instants gardés, répartis sur les nouveaux mots. ECRIT=0 pour couper."""
    ETAT["accord"] = 0.0
    if os.environ.get("ECRIT", "1") == "0" or not mots or not lignes: return mots
    accord, P = passages(mots, lignes)
    if accord < ECRIT_FAIT_FOI: return mots
    ETAT["accord"] = accord; propre = _remettre(P, mots); out, fin, n = [], 0, 0; faux = _mal_lus(P, propre, mots)
    if faux: journal(f"  sous-titres écrits : {len(faux)} passage(s) mal lu(s) à l'image, les mots entendus sont gardés")
    for k, (a, z, t) in enumerate(P):
        if k in faux: continue
        t = propre.get(k) or _sans_ia(t, mots)
        if not t: continue
        out += mots[fin:a]; fin = z + 1; n += 1
        nv = t.split(); s0, e1 = float(mots[a]["s"]), float(mots[z]["e"]); L = [len(_lu(w)) + 1 for w in nv]; c = 0
        p = re.search(r"[.!?…]+$", mots[z]["w"])
        if p and not re.search(r"[.!?…]$", nv[-1]): nv[-1] += p.group()
        if mots[a]["w"][:1].isupper(): nv[0] = nv[0][:1].upper() + nv[0][1:]
        for w, x in zip(nv, L):
            d, f = s0 + (e1 - s0) * c / sum(L), s0 + (e1 - s0) * (c + x) / sum(L); c += x
            ref = min(mots[a:z + 1], key=lambda m: abs((float(m["s"]) + float(m["e"])) / 2 - (d + f) / 2))   # voix du mot d'origine à cet instant
            out.append(dict(ref, w=w, s=round(d, 3), e=round(f, 3)))
    out += mots[fin:]
    journal(f"  sous-titres écrits par le créateur : {accord:.0%} des lettres entendues, {n} passage(s) mal entendu(s) remplacé(s) par le texte écrit")
    if B is not None: B.note("ingé son", "texte écrit par le créateur", True, f"{accord:.0%} des lettres retrouvées à l'écran, {n} passage(s) mal entendu(s) corrigé(s)")
    return out


def questions_ecrites(mots, lignes, journal=print):
    """Points d'interrogation ÉCRITS par le créateur (« Pierre ? », « Donc tu prends son parti ? ») posés sur le mot entendu : le texte remplacé ne
    l'était que s'il différait, la ponctuation était perdue (27 décembre 2026). Rien d'autre n'est touché. ECRIT_QUESTIONS=0 pour couper."""
    if os.environ.get("ECRIT_QUESTIONS", "1") == "0" or not mots or not lignes: return mots
    lw = [_lu(m["w"]) for m in mots]; A = "".join(lw); qui = [i for i, w in enumerate(lw) for _ in w]; B, marques = "", []
    for l in sorted(lignes, key=lambda l: l["deb"]):
        t = str(l["t"])
        for k, c in enumerate(t):
            if c == "?" and B and re.search(r"\w", t[:k]): marques.append((len(B) - 1, l))
            B += _lu(c)
    if not A or not marques: return mots
    blocs = difflib.SequenceMatcher(None, A, B, autojunk=False).get_matching_blocks()
    if sum(b.size for b in blocs) < 0.6 * len(A): return mots              # ce ne sont pas les sous-titres du dialogue
    n = 0; out = list(mots)
    for j, l in marques:
        b = next((b for b in blocs if b.b <= j < b.b + b.size), None)
        if b is None: continue
        i = b.a + j - b.b; k = qui[i]; m = out[k]
        if j - b.b + 1 < min(3, len(lw[k])) or i + 1 < len(A) and qui[i + 1] == k: continue   # la dernière lettre du mot, et le mot vraiment reconnu
        if not l["deb"] - 1.5 <= float(m["e"]) <= l["fin"] + 1.5 or "?" in m["w"]: continue
        out[k] = dict(m, w=re.sub(r"[.,;:!…]+$", "", m["w"]) + "?"); n += 1
    if n: journal(f"  sous-titres écrits : {n} point(s) d'interrogation du créateur repris")
    return out


def couleurs_voix(mots, lignes, B=None, journal=print):
    """Une couleur de sous-titre par personnage : les phrases écrites de la couleur de A mais rangées sur la voix de B reviennent à A."""
    if not mots or not lignes: return mots
    accord, paires = aligner(mots, lignes)
    if accord < 0.6: return mots
    coul = {i: l.get("couleur") for i, _, l in paires if l is not None and l.get("couleur")}
    compte = {}
    for i, c in coul.items(): compte.setdefault(c, {}).setdefault(mots[i]["voix"], 0); compte[c][mots[i]["voix"]] += 1
    lien = {}
    for c, vs in compte.items():                                           # couleur -> voix, seulement si c'est net (75 %)
        v, n = max(vs.items(), key=lambda x: x[1])
        if n >= 0.75 * sum(vs.values()) and sum(vs.values()) >= 6: lien[c] = v
    if len(lien) < 2 or len(set(lien.values())) < len(lien): return mots    # une seule couleur, ou deux couleurs pour la même voix
    chg = 0
    for i, c in coul.items():
        if c in lien and mots[i]["voix"] != lien[c] and float(mots[i].get("sure") or 0) < 0.5:
            mots[i] = dict(mots[i], voix=lien[c]); chg += 1
    if B is not None:
        B.note("casting voix", "couleurs des sous-titres de l'original", True,
               ", ".join(f"{c} = {v}" for c, v in lien.items()) + f" ; {chg} mot(s) remis sur la voix de leur couleur")
    return mots
