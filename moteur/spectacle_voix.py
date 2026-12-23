"""Metteur en scène du style « spectacle » (22 décembre 2026) : tout se construit autour des VOIX.

Entrée : les répliques calées sur le son (mots à l'instant près, émotion, force de la voix). Sortie : une partition, c'est-à-dire ce
qui se passe à l'image et quand :
  tension   courbe 0..1 : le décor passe du calme à la tempête quand le ton monte
  final     courbe 0..1 et couleur (« or », « rose », « bleu », « rouge ») : l'image gardée pour la dernière phrase
  visions   le décor devient le lieu dont on parle (« une forêt », « la grotte »…)
  geants    une apparition se lève derrière eux (loups, mère en colère, juge…)
  objets    l'objet dont on parle surgit près de celui qui le dit, sur le mot exact
  faits     éclairs, pluie de billets, cœurs, neige, gyrophares… sur le mot exact ou sur un éclat de voix
Règles gratuites et sûres (dictionnaire de spectacle_catalogue.py) ; l'IA peut compléter (SPECTACLE_IA), jamais inventer un nom inconnu.
Une seule grande chose à la fois ; et jamais plus de RELANCE secondes sans que quelque chose change (pour garder le spectateur)."""
import json, math, os, re, zlib
import numpy as np
import spectacle_catalogue as C

RELANCE = 4.0
NEG = re.compile(r"\b(cri|colere)\b")
DOUX = {"amour": "coeurs", "pleurs": "pluie", "triste": "pluie", "rire": "confettis", "joie": "confettis", "fier": "etoiles", "idee": "electricite", "chante": "notes",
        "gene": "trou_noir", "panique": "tremblement", "choc": "eclair", "cri": "eclair", "colere": "flammes", "soupir": "poussiere", "chuchote": "fumee"}
_RX = {}


def _rx(m):
    if m not in _RX: _RX[m] = re.compile(m, re.I)
    return _RX[m]


def _mots(q):
    """[(mot, début, fin)] de la réplique ; à défaut des mots calés, on répartit le texte sur sa durée."""
    k = q.get("kara") or []
    out = []
    for m in k:
        try: out.append((str(m[0]), float(m[1]), float(m[2])))
        except Exception: continue
    if out and out[0][1] < q["deb"] - 0.6: out = [(a, b + q["deb"], c + q["deb"]) for a, b, c in out]   # instants relatifs à la réplique
    if out: return out
    l = str(q.get("texte") or "").split(); n = max(1, len(l)); d = (q["fin"] - q["deb"]) / n
    return [(w, q["deb"] + i * d, q["deb"] + (i + 1) * d) for i, w in enumerate(l)]


def instants(q, motif):
    """Instants exacts (début du mot) où la réplique dit quelque chose qui répond au motif."""
    ms = _mots(q); txt, pos = "", []
    for w, a, b in ms: pos.append((len(txt), a)); txt += w + " "
    txt = txt.replace("’", "'"); out = []
    txt = re.sub(r"\[[^\]]*\]", lambda m: "~" * len(m.group(0)), txt); txt = _rx(C.FAUX_AMIS).sub(lambda m: "~" * len(m.group(0)), txt)            # même longueur : les instants restent justes
    for m in _rx(motif).finditer(txt):
        if m.start() and txt[m.start() - 1].isalpha() and m.group(0)[:1].isalpha(): continue      # « confiance » n'est pas une fiancée
        out.append((next((a for p, a in reversed(pos) if p <= m.start()), q["deb"]), m.group(0)))
    return out


def _libre(liste, t0, t1, marge=0.0): return all(t1 + marge <= a or t0 >= b + marge for a, b, *_ in liste)


def _ia(ph, duree):
    """Une seule demande à l'IA : ce que les voix évoquent sans le nommer (thème, image de fin, apparitions). {} si rien."""
    if os.environ.get("SPECTACLE_IA", "1") == "0": return {}
    try:
        import ecrire, reseau
        if not reseau.ia_disponible(): return {}
        l = "\n".join(f"{q['deb']:.1f}s {q.get('p', '')} : {q['texte']}" for q in ph).replace("presentateur", "A").replace("invite", "B").replace("envoyee", "C").replace("eleve", "D")[:5000]
        def liste(noms): return {"type": "array", "items": ecrire._schema({"t": {"type": "number"}, "nom": {"type": "string", "enum": list(noms)}}, ["t", "nom"])}
        outil = {"name": "mise_en_scene", "description": "Ce que les voix évoquent, à montrer derrière les personnages.", "input_schema": ecrire._schema(
            {"geants": liste(C.APPARITIONS), "lieux": liste(C.LIEUX), "faits": liste(C.EVENEMENTS), "fin": {"type": "string", "enum": ["or", "rose", "bleu", "rouge"]}}, ["geants", "lieux", "faits", "fin"])}
        d = ecrire._appel(reseau.claude(), None, [{"role": "user", "content": "Tu mets en images un dialogue drôle doublé. Dialogue minuté :\n" + l +
            "\nChoisis ce que les phrases évoquent sans le nommer (image, sous-entendu, chute) : geants (apparition derrière eux), lieux (l'endroit dont ils parlent), faits (effet), chacun à la seconde "
            "exacte où c'est dit. 6 choix au plus en tout, seulement si le sens le demande vraiment. fin : couleur de la dernière image (or = victoire ou magie, rose = amour, bleu = tristesse, rouge = danger ou colère)."}], outil, max_tokens=900) or {}
        ok = lambda k, dic: [(float(x["t"]), str(x["nom"])) for x in d.get(k) or [] if isinstance(x, dict) and str(x.get("nom")) in dic and 0 <= float(x.get("t", -1)) < duree][:4]
        mots = os.environ.get("SPECTACLE_IDEES", "0") != "1"                # (23 décembre : un chien sur « qu'est-ce qu'il y a encore », un coffre sur
        return dict(geants=[] if mots else ok("geants", C.APPARITIONS), lieux=[] if mots else ok("lieux", C.LIEUX),   # « et bien ok » : apparitions et lieux = ce qui est DIT, rien d'autre
                    faits=ok("faits", C.EVENEMENTS), fin=d.get("fin") if d.get("fin") in ("or", "rose", "bleu", "rouge") else None)
    except Exception as e:
        __import__("pannes").avale(e); return {}


def lieu_peint(lieu):
    l = str(lieu or "").lower()
    return C.LIEU_PROCHE.get(l) or (l if l in C.LIEUX else "") or next((k for k, v in C.LIEUX.items() if _rx(v[1]).search(l.replace("_", " "))), "") or next((k for k in C.LIEUX if len(k) > 3 and k in l), "")          # "" : lieu inconnu de la panoplie, son décor habituel est gardé


def special(textes):
    """Personnage extraordinaire que la voix dit être (la Mort, le père Noël…) : (tête, corps) ou None."""
    t = " ".join(textes).replace("’", "'")
    for k, (m, a, b) in C.SPECIAUX.items():
        if _rx(m).search(t): return k
    return None


def metamorphoses(ph, duree):
    """[(instant, personnage, qui)] : la voix dit être quelqu'un d'extraordinaire (« je suis un loup »). Dit tôt : il l'est depuis le début ;
    dit plus tard : il se transforme sous nos yeux, au mot près."""
    out = []
    for p in dict.fromkeys(q["p"] for q in ph):
        l = sorted((t, k) for q in ph if q["p"] == p for k, (m, _a, _b) in C.SPECIAUX.items() for t, _w in instants(q, m)[:1])
        if l: t, k = l[0]; out.append((0.0 if t < 0.3 * duree else t, p, k))
    return out


def partition(ph, duree, lieu="salon", fps=30, ia=True, idees=None, journal=print, peint=lambda n: True):
    """ph : répliques dans l'ordre [{deb, fin, texte, p, emo, intensite, kara, lv, chute}]. Renvoie la partition (voir plus haut)."""
    ph = [q for q in ph if q["fin"] > q["deb"]]; n = int(duree * fps) + 2; T = np.arange(n) / fps
    if not ph: return dict(tension=np.zeros(n), final=np.zeros(n), couleur="or", visions=[], geants=[], objets=[], faits=[], coups=[], t_final=duree)
    base = lieu_peint(lieu); I = idees if idees is not None else _ia(ph, duree) if ia else {}
    dern = ph[-1]; t_final = max(dern["deb"], min(dern["fin"] - 1.2, dern["fin"] - 0.45 * (dern["fin"] - dern["deb"]))) if dern["fin"] - dern["deb"] > 4 else dern["deb"]
    # --- force de la voix, image par image, et ses éclats
    force = np.zeros(n)
    for q in ph:
        lv = np.asarray(q.get("lv") if q.get("lv") is not None else [], float)
        a = int(q["deb"] * fps); k = min(len(lv), n - a)
        if k > 0: force[a:a + k] = np.maximum(force[a:a + k], lv[:k])
    from scipy.ndimage import gaussian_filter1d as G
    dure = G(force, 1.2 * fps); coups = []
    # --- géants, visions, objets, faits : ce qui est DIT, au mot près
    cand_g, cand_v, objets, faits = [], [], [], []
    for q in ph:
        for k, (_, m) in C.APPARITIONS.items(): cand_g += [(t, q["fin"], k) for t, _w in instants(q, m)[:1]]
        for k, (_, m) in C.LIEUX.items():
            if k != base: cand_v += [(t, q["fin"], k) for t, _w in instants(q, m)[:1]]
    cand_g += [(t, t + 2.5, k) for t, k in I.get("geants") or []]; cand_v += [(t, t + 2.5, k) for t, k in I.get("lieux") or [] if k != base]
    ici = {k for k, m in C.PARLE_A.items() if any(_rx(m).search(str(q["texte"]).strip().replace("’", "'")) for q in ph)}      # il ou elle est déjà à l'écran
    cand_g = [x for x in cand_g if x[2] not in ici and peint("g_" + x[2])]; cand_v = [x for x in cand_v if peint(f"d_{x[2]}_1")]       # une image pas encore peinte ne prend jamais la place d'une image prête
    vus = {}; geants, visions = [], []
    rare = lambda k: 0 if k in ("tele", "point", "oeil", "horloge", "maman", "papa") else 1   # le plus parlant d'abord
    for t, f, k in sorted(cand_g, key=lambda x: (x[0] < t_final - 0.5, -rare(x[2]), x[0])):          # l'apparition de la chute est servie en premier
        f = min(max(f + 0.5, t + 2.4), t + 5.0, duree)
        if vus.get(k, 0) >= 2 or not _libre(geants, t, f, 1.2): continue
        geants.append((max(0, t - 0.12), f, k)); vus[k] = vus.get(k, 0) + 1
    geants.sort()
    if geants and max(g[1] for g in geants) > t_final - 1.5:                    # l'apparition de la chute reste jusqu'à la fin
        j = max(range(len(geants)), key=lambda x: geants[x][1]); geants[j] = (geants[j][0], duree + 9, geants[j][2])
    vus = {}
    for t, f, k in sorted(cand_v, key=lambda x: x[0]):
        f = min(max(f + 0.4, t + 2.8), t + 6.0, duree)
        if vus.get(k, 0) >= 2 or not _libre(visions, t, f, 1.5) or t > t_final: continue
        visions.append((max(0, t - 0.1), f, k)); vus[k] = vus.get(k, 0) + 1
    vus = {}
    for q in ph:
        dits = sorted((t, k) for k, (_, m) in C.OBJETS.items() if peint("o_" + k) for t, _w in instants(q, m)[:1])      # dans l'ordre des mots : l'un chasse l'autre
        for j, (t, k) in enumerate(dits):
            suite = next((x for x, _k in dits[j + 1:] if x - t >= 1.1), None); f = min(max(q["fin"], t + 1.6), t + 3.4, *([suite - 0.2] if suite else []))
            if vus.get(k, 0) < 3 and _libre([o for o in objets if o[3] == q["p"]], t, f, 0.15) and _libre([o for o in objets if o[2] == k], t, f, 3.0):
                objets.append((max(0, t - 0.08), f, k, q["p"])); vus[k] = vus.get(k, 0) + 1
        for k, m in C.EVENEMENTS.items():
            for t, _w in instants(q, m)[:1]:
                if _libre([x for x in faits if x[2] == k], t, t + 1, 4.0): faits.append((t, min(t + 3.6, duree), k, 1.0))
        e = str(q.get("emo") or "")
        if e in DOUX and (int(q.get("intensite") or 1) >= 2 or e in ("cri", "pleurs", "amour", "chante")) and _libre([x for x in faits if x[2] == DOUX[e]], q["deb"], q["fin"], 3.0):
            faits.append((q["deb"], min(q["fin"] + 0.4, q["deb"] + 4), DOUX[e], 0.8))
        if e in ("cri", "colere", "choc") or q.get("chute"): coups.append(q["deb"] + 0.05)
    faits += [(t, min(t + 3.2, duree), k, 1.0) for t, k in I.get("faits") or [] if _libre([x for x in faits if x[2] == k], t, t + 1, 3.0)]
    # --- éclats de voix : coups d'éclair et secousses sur les syllabes les plus fortes
    if force.max() > 0:
        s = max(0.72, float(np.quantile(force[force > 0.02], 0.93)) if (force > 0.02).any() else 1)
        for i in np.where((force[1:-1] >= s) & (force[1:-1] >= force[:-2]) & (force[1:-1] > force[2:]))[0]:
            t = (i + 1) / fps
            if all(abs(t - c) > 2.2 for c in coups): coups.append(t)
    # au plus un éclat toutes les 4,5 s, les plus forts d'abord : un accent, pas une boîte de nuit
    fort = lambda c: float(force[int(c * fps):int((c + 0.4) * fps) + 1].max()) if int(c * fps) < n else 0.0; garde = []
    for c in sorted((c for c in coups if c < duree), key=lambda c: (-round(fort(c), 3), c)):
        if all(abs(c - g) >= 4.5 for g in garde): garde.append(c)
    coups = sorted(garde[:max(3, int(duree / 8))])
    # --- tension : émotions + voix + avancée de l'histoire ; elle redescend un peu quand le ton se calme
    em = np.zeros(n); poids = {"cri": 1.0, "colere": 0.9, "panique": 0.85, "choc": 0.7, "pleurs": 0.6, "sceptique": 0.3, "gene": 0.35, "triste": 0.5, "rire": 0.1, "joie": 0.0, "amour": 0.0}
    for q in ph: em[int(q["deb"] * fps):int(q["fin"] * fps) + 1] = poids.get(str(q.get("emo")), 0.2) * (0.75 + 0.15 * int(q.get("intensite") or 1))
    ten = 0.75 * G(em, 0.9 * fps) + 0.25 * dure / max(1e-6, dure.max()) + 0.35 * np.clip(T / max(1, t_final), 0, 1) ** 1.3
    # chaque son va jusqu'à SA tempête : le moment le plus fort de ce dialogue atteint l'état tendu en entier, qu'on y crie ou non
    u = ten[:max(2, int(duree * fps))]; b_, h_ = np.percentile(u, 12), np.percentile(u, 90); ten = np.clip((ten - b_) / max(0.12, h_ - b_), 0, 1); ten = ten * ten * (3 - 2 * ten)
    av = np.clip(T / max(1, t_final), 0, 1); ten = G(np.clip(ten * (0.45 + 0.75 * av) + 0.45 * np.clip((av - 0.55) / 0.35, 0, 1), 0, 1), 0.35 * fps) * np.clip((T - 1.5) / 2.5, 0, 1)
    fin = np.clip((T - t_final) / max(0.8, min(2.4, dern["fin"] - t_final)), 0, 1); fin = fin * fin * (3 - 2 * fin)
    # --- couleur de la fin d'après le sens de l'histoire
    tout = " ".join(str(q["texte"]) for q in ph).lower(); fintxt = " ".join(str(q["texte"]) for q in ph[-3:]).lower()
    sc = {"rose": 2 * len(re.findall(r"je t'aime|amour|mari[ée]|embrass|tu me plais", tout)), "bleu": len(re.findall(r"\bmort|manque|triste|pleur|seul|adieu|d[ée]sol", tout)) + 2 * (str(dern.get("emo")) in ("pleurs", "triste")),
          "rouge": len(re.findall(r"tuer|sang|venge|enfer|d[ée]mon|\bloups?\b|d[ée]vor|monstre", tout)) + 2 * len(re.findall(r"tuer|venge|loup|d[ée]vor", fintxt)) + 2 * (str(dern.get("emo")) in ("cri", "colere", "panique"))}
    k = max(sc, key=sc.get); couleur = I.get("fin") or (k if sc[k] >= 2 else "or")
    # --- relance : jamais un long passage sans rien de neuf
    pris = sorted([(a, b) for a, b, *_ in geants + visions + objets] + [(a, a + 1.5) for a, *_ in faits] + [(c, c + 1.0) for c in coups]); trous, t = [], 0.6
    for a, b in pris + [(duree, duree)]:
        while a - t > RELANCE: t += RELANCE * 0.8; trous.append(t)
        t = max(t, b)
    lib = ("lucioles", "etoiles", "poussiere", "feuilles", "fumee")
    for j, t in enumerate(trous):
        q = next((x for x in ph if x["deb"] <= t <= x["fin"]), None) or min(ph, key=lambda x: abs(x["deb"] - t)); ms = _mots(q)
        t = min((m[1] for m in ms), key=lambda x: abs(x - t)) if ms else t                      # calé sur un mot, jamais dans le vide
        faits.append((t, min(t + 3.5, duree), DOUX.get(str(q.get("emo")), lib[(j + zlib.crc32(tout.encode())) % len(lib)]), 0.6))
    P = dict(tension=ten, final=fin, couleur=couleur, visions=sorted(visions), geants=sorted(geants), objets=sorted(objets), faits=sorted(faits), mues=metamorphoses(ph, duree), coups=coups, t_final=t_final, base=base, force=force)
    journal(f"spectacle : {len(visions)} vision(s), {len(geants)} apparition(s), {len(objets)} objet(s), {len(faits)} effet(s), {len(coups)} coup(s), fin « {couleur} »")
    return P


def resume(P):
    """Partition en clair, pour le journal et la page d'essai."""
    l = [(a, f"décor → {k}") for a, _, k in P["visions"]] + [(a, f"apparition : {k}") for a, _, k in P["geants"]] + [(a, f"objet : {k}") for a, _, k, _r in P["objets"]] + [(a, f"effet : {k}") for a, _, k, _f in P["faits"]] + [(a, f"{r} devient : {k}") for a, r, k in P.get("mues", [])] + [(P["t_final"], f"image finale ({P['couleur']})")]
    return [f"{a:5.1f} s  {x}" for a, x in sorted(l)]
