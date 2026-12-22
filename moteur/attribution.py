"""Bonne voix sur le bon personnage, suite (choix de l'auteur du 5 décembre 2026, idées 1, 2, 4 et 8).

Analyse des 12 vidéos du 5 décembre : « parfois l'attribution des voix démarre bien, puis les voix sont mélangées avec les personnages
pour finir par revenir au bon personnage ». Causes trouvées et réglées ici :
  1. un PASSAGE entier inversé (4 à 6 répliques d'affilée données à l'autre) : chaque réplique paraît « à peu près » juste toute seule,
     mais une fois comparées à la voix moyenne de chaque personnage calculée HORS du passage, à la hauteur de la voix et à l'image de
     l'original, le passage colle mieux échangé -> `passages_inverses` l'échange d'un bloc ;
  2. 3 personnages ou plus (classe, bande d'amis) : le contrôle par la hauteur ne savait départager que 2 voix -> `hauteur_groupes`
     (voix graves d'un côté, aiguës de l'autre : un homme au milieu de filles ne reçoit plus une phrase de fille, et inversement) ;
  4. un personnage qui en cache deux (« Élection des délégués » : Alice et Jawad sur le même personnage) -> `scinder_role` : un
     personnage dont les répliques forment deux voix nettement différentes, chacune d'un seul tenant, devient deux personnages
     (seulement si l'original montre assez de monde, si la nouvelle voix dit 3 répliques d'affilée au moins, et jamais au-delà de
     MAX_PERSONNAGES) ;
  8. dessins animés à un seul doubleur (« Conseil de père » : « Donc j'y vais », « Je sais pas si… » mis dans la bouche du père) ->
     `reponses_doubleur` : une réponse courte juste après un ordre ou une question est dite par l'AUTRE.
Tout est appelé par `equipe.voix_finales` (fin de l'écoute, vidéo refaite, contrôleur du soir). Jamais contre l'auteur. Interrupteurs :
PASSAGES=0, HAUTEUR_GROUPES=0, SCINDER_ROLE=0, REPONSES_DOUBLEUR=0."""
import os, re
from collections import Counter
import numpy as np

MAX_PERSONNAGES = 4                                                        # personnages qui parlent, dessinés (cartoon.position : 4 places)
NOMS_EN_PLUS = ("invite", "envoyee", "presentateur", "eleve")             # nom interne du personnage créé (le 1er libre)


def journal(m): print(m, flush=True)


def _actif(nom): return (os.environ.get(nom) or "1").strip() != "0"


def _dessines(reps):
    return [r for r, _ in Counter(r.get("p") for r in reps if r.get("p") not in (None, "narrateur") and not r.get("_hors_champ")).most_common()]


def _intouchable(r): return bool(r.get("_auteur") or r.get("_plan_ok") or r.get("_image_ok"))   # (21 déc. : l'image des visages a décidé)   # (19 décembre : l'image du plan a décidé)


def _hauteurs(reps, sig, sr):
    """{n° de réplique: (log de la hauteur médiane, nb de trames)} pour les répliques assez voisées."""
    import locuteurs
    if sig is None: return {}
    t, f0 = locuteurs.f0_trames(sig, sr)
    if not len(t): return {}
    out = {}
    for i, r in enumerate(reps):
        if r.get("_deb") is None: continue
        a, b = float(r.get("_deb") or 0), float(r.get("_fin") or 0)
        k = (t >= a) & (t <= b) & locuteurs.parle(f0)
        if k.sum() >= max(15, 0.3 * (b - a) / 0.01): out[i] = (float(np.median(np.log(f0[k]))), int(k.sum()))
    return out


def _deux_groupes(z, w):
    """k-moyennes à 2 groupes (log Hz) -> (centres bas/haut, groupe haut (bool), écart-type cumulé) ou None."""
    z, w = np.asarray(z, float), np.asarray(w, float)
    if len(z) < 4: return None
    c = np.array([z.min(), z.max()])
    for _ in range(25):
        g = np.abs(z - c[0]) > np.abs(z - c[1])
        if g.all() or (~g).all(): return None
        c = np.array([np.average(z[~g], weights=w[~g]), np.average(z[g], weights=w[g])])
    sd = np.sqrt(np.average((z[~g] - c[0]) ** 2, weights=w[~g])) + np.sqrt(np.average((z[g] - c[1]) ** 2, weights=w[g]))
    return c, g, float(sd)


def _genres_vus(sk, roles):
    try: vus = __import__("video_ia").genres_vus()
    except Exception: vus = []
    if not vus:
        P_ = ((sk.get("studio") or {}).get("personnages") or {}) if isinstance(sk.get("studio"), dict) else {}
        vus = [g for g in ({"homme": "h", "h": "h", "femme": "f", "f": "f"}.get(str((P_.get(r_) or {}).get("genre_vu") or "").lower())
                           for r_ in roles) if g]
    return vus


# ------------------------------------------------------------------ image de l'original
def carte_image(reps, vue, roles):
    """Personne n° c de l'image de l'original -> rôle (la correspondance qui donne le plus d'accord, une personne par rôle)."""
    M = {}
    for a, b, c, w in vue or []:
        if c is None: continue
        for r in reps:
            if r.get("p") not in roles or r.get("_deb") is None: continue
            o = min(float(b), float(r["_fin"])) - max(float(a), float(r["_deb"]))
            if o > 0.5 * (float(b) - float(a)): M[(int(c), r["p"])] = M.get((int(c), r["p"]), 0.0) + float(w) * o
    out, pris = {}, set()
    for (c, ro), v in sorted(M.items(), key=lambda kv: -kv[1]):
        if c in out or ro in pris: continue
        out[c] = ro; pris.add(ro)
    return out


def votes_image(reps, vue, carte):
    """{n° de réplique: {rôle: poids}} d'après l'image (phrases de l'original qui tombent dans la réplique)."""
    out = {}
    for a, b, c, w in vue or []:
        if c is None or int(c) not in carte: continue
        for i, r in enumerate(reps):
            if r.get("_deb") is None: continue
            o = min(float(b), float(r["_fin"])) - max(float(a), float(r["_deb"]))
            if o > 0.5 * (float(b) - float(a)):
                d = out.setdefault(i, {}); d[carte[int(c)]] = d.get(carte[int(c)], 0.0) + float(w) * o
    return out


# ------------------------------------------------------------------ 4. un personnage qui en cache deux
def scinder_role(sk, sig, sr, B=None, embed=None):
    """Un personnage dont les répliques forment deux voix nettement différentes (hauteur : `locuteurs.hauteurs_separees`, écart ≥ 1,5
    fois la dispersion), deux répliques et 1,5 s de voix au moins de chaque côté, et chacune d'un seul tenant (Alice parle, puis
    Jawad : 2 changements au plus dans l'ordre de ses répliques) devient deux personnages. Le 2e morceau rejoint un personnage existant
    de la même hauteur si sa voix lui ressemble (empreinte ≥ 0,6), sinon c'est un nouveau personnage — seulement si l'original montre
    plus de personnes qu'on n'en a (sk["doublage"]["nb_vus"]) et jamais au-delà de MAX_PERSONNAGES. Renvoie le nombre de répliques déplacées."""
    if not _actif("SCINDER_ROLE") or sig is None: return 0
    import locuteurs
    reps = sk.get("repliques") or []
    roles = _dessines(reps)
    if not roles: return 0
    D = sk.get("doublage") if isinstance(sk.get("doublage"), dict) else {}
    ress = D.get("ressemblance")
    nb_vus = D.get("nb_vus")
    Z = _hauteurs(reps, sig, sr)
    for ro in roles:
        idx = [i for i, r in enumerate(reps) if r.get("p") == ro and i in Z and not _intouchable(r) and not r.get("_hauteur_ok")]
        if len(idx) < 4: continue
        gr = _deux_groupes([Z[i][0] for i in idx], [Z[i][1] for i in idx])
        if not gr: continue
        c, g, sd = gr
        lo, hi = float(np.exp(c[0])), float(np.exp(c[1]))
        if not locuteurs.hauteurs_separees(lo, hi, ress if ress is not None else 0.3) or (c[1] - c[0]) < 1.5 * sd: continue
        haut = [i for i, gg in zip(idx, g) if gg]; bas = [i for i, gg in zip(idx, g) if not gg]
        dur = lambda l: sum(float(reps[i]["_fin"]) - float(reps[i]["_deb"]) for i in l)
        if min(len(haut), len(bas)) < 2 or min(dur(haut), dur(bas)) < 1.5: continue
        changements = sum(1 for a, b in zip(g, g[1:]) if a != b)
        if changements > 2: continue                                      # mélangé partout : c'est hauteur_groupes qui s'en charge
        # le morceau le plus court part (l'autre garde le personnage et son allure)
        part = haut if dur(haut) < dur(bas) else bas
        cote_haut = part is haut
        z_part = float(np.median([Z[i][0] for i in part]))
        cible = None
        if embed is not None:                                             # rejoint un personnage existant dont la voix lui ressemble
            e_p = _centre([embed_rep(reps[i], sig, sr, embed) for i in part])
            for ro2 in roles:
                if ro2 == ro: continue
                l2 = [i for i, r in enumerate(reps) if r.get("p") == ro2 and i in Z]
                if not l2: continue
                z2 = float(np.median([Z[i][0] for i in l2]))
                if (z2 > (c[0] + c[1]) / 2) != cote_haut: continue
                e2 = _centre([embed_rep(reps[i], sig, sr, embed) for i in l2])
                if e_p is not None and e2 is not None and float(np.dot(e_p, e2)) >= 0.6: cible = ro2; break
        if cible is None:
            if len(roles) >= MAX_PERSONNAGES or not isinstance(nb_vus, (int, float)) or nb_vus <= len(roles): continue
            run, best = 1, 1                                               # une NOUVELLE personne prend la parole d'un seul tenant : 3 répliques
            for a_, b_ in zip(part, part[1:]):                             # d'affilée au moins (sinon ce sont des phrases d'un personnage
                run = run + 1 if b_ == a_ + 1 else 1; best = max(best, run) # existant, rendues par hauteur_groupes)
            if best < 3: continue
            libres = [n for n in NOMS_EN_PLUS if n not in roles and n not in {r.get("p") for r in reps}]
            if not libres: continue
            cible = libres[0]
        for i in part: reps[i]["p"] = cible; reps[i]["_voix_corrigee"] = True; reps[i]["_role_scinde"] = ro
        msg = (f"{len(part)} réplique(s) de {ro} ({round(float(np.exp(z_part)))} Hz, l'autre voix à "
               f"{round(hi if not cote_haut else lo)} Hz) rendue(s) à {cible}"
               + (" (nouveau personnage : l'original montre " + str(int(nb_vus)) + " personnes)" if cible not in roles else ""))
        journal(f"  [équipe · casting voix] ✔ un personnage en cachait deux : {msg}")
        if B is not None: B.note("casting voix", "un personnage qui en cache deux", True, msg[:190] + " (corrigé)")
        return len(part)                                                  # une séparation par passage (les autres contrôles suivent)
    return 0


def embed_rep(r, sig, sr, embed):
    try:
        a, b = int(float(r["_deb"]) * sr), int(float(r["_fin"]) * sr)
        if b - a < int(0.6 * sr): return None
        x = np.asarray(sig[a:b], np.float64)
        if sr != 16000:
            from scipy.signal import resample_poly
            x = resample_poly(x, 16000, sr)
        e = np.asarray(embed(x.astype(np.float32)), np.float64); n = np.linalg.norm(e)
        return e / n if n > 0 else None
    except Exception: return None


def _centre(l):
    l = [e for e in l if e is not None]
    if not l: return None
    c = np.mean(l, 0); return c / (np.linalg.norm(c) + 1e-9)


# ------------------------------------------------------------------ 2. 3 personnages ou plus : voix graves / voix aiguës
def hauteur_groupes(sk, sig, sr, B=None):
    """3 personnages ou plus (la classe, les potes…) : les répliques forment deux groupes de hauteur bien séparés (`hauteurs_nettes`,
    un homme et des filles par exemple) ; chaque personnage dont les répliques nettes sont à 60 % au moins d'un côté est « grave » ou
    « aigu ». Une réplique NETTEMENT de l'autre côté va au personnage de ce côté (le plus proche en hauteur s'ils sont plusieurs).
    Jamais si l'original montre des personnes toutes du même genre (l'écart = des cris), jamais contre l'auteur, un tiers des
    répliques au plus (sauf homme ET femme vus). Renvoie le nombre de répliques déplacées."""
    if not _actif("HAUTEUR_GROUPES") or not _actif("HAUTEUR") or sig is None: return 0
    import locuteurs
    reps = sk.get("repliques") or []
    roles = _dessines(reps)
    if len(roles) < 3: return 0
    vus = _genres_vus(sk, roles)
    if len(vus) >= 2 and len(set(vus)) == 1: return 0
    Z = {i: v for i, v in _hauteurs(reps, sig, sr).items() if reps[i].get("p") in roles}
    if len(Z) < 6: return 0
    ii = list(Z); gr = _deux_groupes([Z[i][0] for i in ii], [Z[i][1] for i in ii])
    if not gr: return 0
    c, g, sd = gr
    if not locuteurs.hauteurs_nettes(float(np.exp(c[0])), float(np.exp(c[1]))) or (c[1] - c[0]) < 1.2 * sd: return 0
    milieu, marge = (c[0] + c[1]) / 2, locuteurs.MARGE_HAUTEUR * (c[1] - c[0])
    cote = {i: ("a" if Z[i][0] > milieu else "g") for i in ii if abs(Z[i][0] - milieu) >= marge}
    cote_role, med = {}, {}
    for ro in roles:
        l = [cote[i] for i in cote if reps[i]["p"] == ro]
        if len(l) >= 3:
            m_, n_ = Counter(l).most_common(1)[0]
            if n_ >= 0.6 * len(l): cote_role[ro] = m_
        zz = [Z[i][0] for i in Z if reps[i]["p"] == ro and cote.get(i) == cote_role.get(ro)]
        if zz: med[ro] = float(np.median(zz))
    if set(cote_role.values()) != {"a", "g"}: return 0
    chang = []
    for i, s in cote.items():
        r = reps[i]; ro = r["p"]
        if ro not in cote_role or cote_role[ro] == s or _intouchable(r): continue
        cand = [x for x in cote_role if cote_role[x] == s]
        if not cand: continue
        cible = min(cand, key=lambda x: abs(med.get(x, Z[i][0]) - Z[i][0]))
        chang.append((i, cible))
    if not chang: return 0
    if set(vus) != {"h", "f"} and len(chang) > max(2, len(Z) // 3):
        journal(f"  hauteur à {len(roles)} personnages : {len(chang)} répliques contesteraient la répartition : laissé de côté (trop pour être sûr)")
        return 0
    for i, cible in chang:
        journal(f"    voix corrigée par la hauteur (groupes) : réplique {i} ({str(reps[i].get('t') or '')[:40]}) {reps[i]['p']} -> {cible}")
        reps[i]["p"] = cible; reps[i]["_voix_corrigee"] = True; reps[i]["_hauteur_ok"] = True
    if B is not None:
        B.note("casting voix", f"contrôle par la hauteur à {len(roles)} personnages (voix graves / aiguës)", True,
               f"{round(float(np.exp(c[0])))} / {round(float(np.exp(c[1])))} Hz : {len(chang)} réplique(s) remise(s) sur la bonne voix (corrigé)")
    return len(chang)


# ------------------------------------------------------------------ 1. passages inversés
def _questions_sans_reponse(reps, idx):
    import verif_finale as VF
    n = 0
    for a, b in zip(idx, idx[1:]):
        if VF.est_question(reps[a].get("t")) and reps[a]["p"] == reps[b]["p"] and VF.REPONSE_DEBUT.match(str(reps[b].get("t") or "").strip()): n += 1
    return n


def passages_inverses(sk, sig, sr, B=None, empreintes=None):
    """Passage entier donné à l'autre personnage (le symptôme : « ça démarre bien, se mélange, puis revient »). Pour chaque tranche de
    4 à 6 répliques consécutives des deux personnages principaux, trois témoins comparent « tel quel » et « échangé » :
      - la voix : chaque réplique comparée à la voix moyenne de chaque personnage calculée HORS de la tranche (une tranche inversée
        faussait la moyenne, d'où les corrections une par une qui ne voyaient rien) ;
      - la hauteur de la voix, quand les deux personnages sont nettement séparés (sk["_hauteurs_roles"]) ;
      - l'image de l'original (sk["doublage"]["vue"], témoins Gemini / visages / mouvements).
    La tranche est échangée d'un bloc quand 75 % de ses répliques penchent pour l'échange, que deux témoins au moins sont pour (ou
    l'image seule, nette et fiable, quand un même doubleur fait toutes les voix) et aucun contre, et que le dialogue n'y perd pas
    (pas plus de « question / réponse » dites par la même personne). Jamais une tranche qui touche une réplique de l'auteur ou confirmée
    par la hauteur ; 2 tranches au plus. Renvoie le nombre de répliques échangées."""
    if not _actif("PASSAGES"): return 0
    reps = sk.get("repliques") or []
    roles = _dessines(reps)[:2]
    if len(roles) != 2: return 0
    idx = [i for i, r in enumerate(reps) if r.get("p") in roles]
    if len(idx) < 8: return 0
    D = sk.get("doublage") if isinstance(sk.get("doublage"), dict) else {}
    ress = D.get("ressemblance")
    E = {i: e for i, e in (empreintes or {}).items() if e is not None} if (ress is None or ress <= 0.8) else {}
    HR = sk.get("_hauteurs_roles") if isinstance(sk.get("_hauteurs_roles"), dict) else {}
    Z = _hauteurs(reps, sig, sr) if (sig is not None and all(ro in HR for ro in roles)) else {}
    vue = D.get("vue") or []
    VI = {}
    try:
        import verif_finale as VF
        if vue and VF.vue_fiable(sk): VI = votes_image(reps, vue, carte_image(reps, vue, roles))
    except Exception as e: __import__("pannes").avale(e)
    seul_image = bool(VI) and not E and not Z
    autre = lambda ro: roles[1] if ro == roles[0] else roles[0]
    def temoins(fen):
        """{témoin: {n° de réplique: valeur}} ; valeur > 0 = la réplique colle mieux à l'autre personnage."""
        dans = set(fen); res = {}
        if E:
            cen = {ro: _centre([E[j] for j in E if j not in dans and reps[j]["p"] == ro]) for ro in roles}
            if all(v is not None for v in cen.values()):
                s = {i: float(np.dot(E[i], cen[autre(reps[i]["p"])]) - np.dot(E[i], cen[reps[i]["p"]])) for i in fen if i in E}
                if s: res["voix"] = s
        if Z:
            lz = {ro: np.log(HR[ro]) for ro in roles}; mil = (lz[roles[0]] + lz[roles[1]]) / 2; m_ = 0.15 * abs(lz[roles[0]] - lz[roles[1]])
            s = {}
            for i in fen:
                if i not in Z or abs(Z[i][0] - mil) < m_: continue
                bon = roles[0] if abs(Z[i][0] - lz[roles[0]]) < abs(Z[i][0] - lz[roles[1]]) else roles[1]
                s[i] = 1.0 if bon != reps[i]["p"] else -1.0
            if s: res["hauteur"] = s
        if VI:
            s = {}
            for i in fen:
                v = VI.get(i)
                if not v: continue
                a_, b_ = v.get(autre(reps[i]["p"]), 0.0), v.get(reps[i]["p"], 0.0)
                if a_ + b_ > 0: s[i] = (a_ - b_) / (a_ + b_)
            if s: res["image"] = s
        return res
    SEUIL = {"voix": 0.04, "hauteur": 0.2, "image": 0.2}
    faits = []
    for _tour in range(2):
        meilleure = None
        for L in (6, 5, 4):
            for k in range(0, len(idx) - L + 1):
                fen = idx[k:k + L]
                if any(_intouchable(reps[i]) or reps[i].get("_hauteur_ok") or reps[i].get("_image_ok") for i in fen): continue
                if any(i in f_ for f_ in faits for i in fen): continue
                T = temoins(fen)
                if not T: continue
                moy = {n: float(np.mean(list(s.values()))) for n, s in T.items()}
                pour = [n for n in T if moy[n] > SEUIL[n]]
                if any(moy[n] < 0 for n in T): continue                   # un témoin contre : on ne touche pas
                if not (len(pour) >= 2 or (seul_image and pour == ["image"] and moy["image"] >= 0.5 and len(T["image"]) >= 0.75 * L)): continue
                n_pour = 0
                for i in fen:                                              # chaque réplique : la moyenne de ses témoins (normalisés)
                    v = [T[n][i] / SEUIL[n] for n in T if i in T[n]]
                    if v and float(np.mean(v)) > 0: n_pour += 1
                if n_pour < 0.75 * L: continue
                avant = _questions_sans_reponse(reps, idx)
                for i in fen: reps[i]["p"] = autre(reps[i]["p"])
                apres = _questions_sans_reponse(reps, idx)
                for i in fen: reps[i]["p"] = autre(reps[i]["p"])
                if apres > avant: continue                                 # le dialogue y perdrait
                score = sum(moy[n] / SEUIL[n] for n in T) * L
                if meilleure is None or score > meilleure[0]: meilleure = (score, fen, sorted(T))
        if meilleure is None: break
        _, fen, noms = meilleure
        for i in fen: reps[i]["p"] = autre(reps[i]["p"]); reps[i]["_voix_corrigee"] = True; reps[i]["_passage"] = True
        faits.append(fen)
        journal(f"  [équipe · casting voix] ✔ passage inversé échangé (témoins : {', '.join(noms)}) : répliques "
                + ", ".join(str(i + 1) for i in fen) + f" ({str(reps[fen[0]].get('t') or '')[:30]}…)")
    if faits and B is not None:
        B.note("casting voix", "passages entiers donnés à l'autre personnage", True,
               f"{len(faits)} passage(s), {sum(len(f) for f in faits)} réplique(s) échangée(s) (corrigé)")
    return sum(len(f) for f in faits)


# ------------------------------------------------------------------ 8. un seul doubleur : les réponses courtes
REPONSE_COURTE = re.compile(r"^(oui|ouais|non|nan|ok|okay|d'accord|bon,? d'accord|bon,? ok|donc j'y vais|j'y vais|je sais pas|j'sais pas|"
                            r"si|merci|vas-y|c'est bon|pourquoi|quoi|hein|ah bon|vraiment|s[ée]rieux|oui,? dis-moi|dis-moi|"
                            r"je comprends pas|j'ai peur|mais si|mais non|bah oui|bah non)\b", re.I)
ORDRE = re.compile(r"\b(monte|va|vas-y|viens|arr[êe]te|écoute|regarde|fonce|saisis|attends|dis-moi|réponds|prends|fais)\b", re.I)


def reponses_doubleur(sk, B=None):
    """Un même doubleur fait les deux voix (ressemblance > 0,6 : ni l'empreinte ni la hauteur ne tranchent). Une réponse courte
    (« Oui », « Ok », « Donc j'y vais », « Je sais pas si… », « Oui, dis-moi ») qui suit une question ou un ordre du MÊME personnage,
    alors que l'autre personnage existe, est rendue à l'autre — sauf si l'image de l'original (fiable) dit le contraire. Jamais contre
    l'auteur ni une réplique confirmée par l'image ou la hauteur ; une réplique sur 5 au plus. Renvoie le nombre de répliques rendues."""
    if not _actif("REPONSES_DOUBLEUR"): return 0                         # (+ deux avis de Gemini à l'écoute : video_ia.qui_dit)
    import verif_finale as VF
    D = sk.get("doublage") if isinstance(sk.get("doublage"), dict) else {}
    ress = D.get("ressemblance")
    if ress is None or ress <= 0.6: return 0
    reps = sk.get("repliques") or []
    roles = _dessines(reps)[:2]
    if len(roles) != 2: return 0
    idx = [i for i, r in enumerate(reps) if r.get("p") in roles]
    VI = {}
    try:
        if D.get("vue") and VF.vue_fiable(sk): VI = votes_image(reps, D["vue"], carte_image(reps, D["vue"], roles))
    except Exception as e: __import__("pannes").avale(e)
    chang = []
    for a, b in zip(idx, idx[1:]):
        ra, rb = reps[a], reps[b]
        if ra["p"] != rb["p"] or _intouchable(rb) or rb.get("_hauteur_ok") or rb.get("_image_ok"): continue
        tb = str(rb.get("t") or "").strip(); ta = str(ra.get("t") or "").strip()
        if len(tb.split()) > 6 or not REPONSE_COURTE.match(tb): continue
        derniere = re.split(r"[.!?…]+\s*", ta.strip(" .!?…"))[-1]          # (la dernière phrase de la réplique d'avant)
        if not (VF.est_question(ta) or ORDRE.search(derniere)): continue
        v = VI.get(b) or {}
        autre = roles[1] if rb["p"] == roles[0] else roles[0]
        if v and v.get(rb["p"], 0) > 2 * v.get(autre, 0): continue       # l'image dit que c'est bien lui
        chang.append((b, autre))
    deja = {b for b, _ in chang}
    try:                                                                   # deux modèles Gemini ÉCOUTENT et disent qui dit quoi : quand
        import video_ia                                                    # ils sont d'accord entre eux, contre le personnage actuel,
        q = {} if __import__("fil_unique").ETAT["suffit"] else video_ia.qui_dit(D.get("piste"), reps, roles)   # (quota de Gemini gardé)
                                                                           # et que l'image ne dit pas le contraire, la réplique change
        for k, ro in sorted(q.items()):
            r = reps[k]
            if k in deja or r["p"] == ro or _intouchable(r) or r.get("_hauteur_ok") or r.get("_image_ok"): continue
            v = VI.get(k) or {}
            if v and v.get(r["p"], 0) > 2 * v.get(ro, 0): continue
            chang.append((k, ro))
    except Exception as e: __import__("pannes").avale(e)
    if not chang or len(chang) > max(1, len(idx) // 5): return 0
    for b, autre in chang:
        journal(f"    réponse rendue à l'autre (même doubleur) : réplique {b + 1} « {str(reps[b].get('t'))[:40]} » -> {autre}")
        reps[b]["p"] = autre; reps[b]["_voix_corrigee"] = True
    if B is not None:
        B.note("casting voix", "réponses courtes du dialogue (même doubleur pour tous)", True,
               f"{len(chang)} réponse(s) rendue(s) à l'autre personnage (corrigé)")
    return len(chang)


# ------------------------------------------------------------------ P8 (audit du 18 décembre) : certitude de chaque réplique
SEUIL_DOUTE = 50


def certitudes(sk, empreintes=None):
    """Certitude (0-100) que chaque réplique est dite par le bon personnage, d'après les témoins déjà calculés : choix de l'auteur 100 ;
    hauteur de la voix confirmée +35 ; image de l'original d'accord +25 / contre −30 (vue fiable seulement) ; empreinte vocale nettement
    plus proche de son personnage +20 / de l'autre −25 ; voix trop proches (même comédien) : départ à 40 au lieu de 55.
    Rangée dans r["_certitude"]. Renvoie la liste des n° de répliques sous SEUIL_DOUTE. CERTITUDE=0 pour couper."""
    if not _actif("CERTITUDE"): return []
    reps = sk.get("repliques") or []
    roles = _dessines(reps)
    if len(roles) < 2: return []
    D = sk.get("doublage") if isinstance(sk.get("doublage"), dict) else {}
    ress = D.get("ressemblance")
    VI = {}
    try:
        import verif_finale as VF
        if D.get("vue") and VF.vue_fiable(sk): VI = votes_image(reps, D["vue"], carte_image(reps, D["vue"], roles))
    except Exception as e: __import__("pannes").avale(e)
    E = {i: e for i, e in (empreintes or {}).items() if e is not None}
    cen = {ro: _centre([E[j] for j in E if reps[j].get("p") == ro]) for ro in roles[:2]} if E else {}
    doutes = []
    for i, r in enumerate(reps):
        if r.get("p") in (None, "narrateur") or r.get("_hors_champ"): continue
        if r.get("_auteur"): r["_certitude"] = 100; continue
        c = 40 if (ress is not None and ress > 0.7) else 55
        if r.get("_hauteur_ok"): c += 35
        v = VI.get(i) or {}
        if v:
            a_, b_ = v.get(r["p"], 0.0), sum(x for k, x in v.items() if k != r["p"])
            if a_ > 1.5 * b_: c += 25
            elif b_ > 1.5 * a_: c -= 30
        if i in E and len(cen) == 2 and all(x is not None for x in cen.values()) and r["p"] in cen:
            autre = next(ro for ro in cen if ro != r["p"])
            d = float(np.dot(E[i], cen[r["p"]]) - np.dot(E[i], cen[autre]))
            if d > 0.08: c += 20
            elif d < -0.05: c -= 25
        r["_certitude"] = int(max(0, min(100, c)))
        if r["_certitude"] < SEUIL_DOUTE: doutes.append(i)
    if doutes: journal(f"  [équipe · casting voix] certitude basse (< {SEUIL_DOUTE}) sur {len(doutes)} réplique(s) : " + ", ".join(str(i + 1) for i in doutes[:12]))
    return doutes


def prudence(sk):
    """Réplique douteuse : le personnage le plus probable parle, mais sans geste fort, sans viser l'autre, sans signe d'émotion
    (pas de mise en scène trompeuse). Renvoie le nombre de répliques adoucies."""
    if not _actif("CERTITUDE"): return 0
    n = 0
    for r in sk.get("repliques") or []:
        if r.get("_certitude") is not None and r["_certitude"] < SEUIL_DOUTE and not r.get("_auteur"):
            for k in ("_geste", "_cible", "signe", "_signe", "geste_duo"): r.pop(k, None)
            r["_prudent"] = True; n += 1
    return n


def recoudre(sk, journal=journal):
    """Phrase partagée entre deux personnages (audit du 19 décembre 2026) : « …tu veux » / « quelque chose ? », « Pourquoi tu veux » /
    « t'habiller, tu vas où ? », « Bah, essaye de » / « réfléchir un peu », « Oui, je suis ta » / « mère ». Quand une réplique ne finit
    pas sa phrase (aucune ponctuation), que la suivante repart en minuscule sans vraie pause (< 0,3 s) et qu'elles sont données à deux
    personnages, c'est celui qui COMMENCE la phrase qui la dit (sur les vidéos vérifiées : sa voix est calme au début et monte
    ensuite, c'est la montée qui avait trompé la hauteur). Exception : l'image du plan a confirmé la 2e moitié et pas la 1re.
    Jamais un choix de l'auteur ; « … qu'on va au » / « Béluga » (majuscule : l'autre finit la phrase) n'est pas touché.
    RECOUDRE=0 pour couper. Renvoie le nombre de répliques changées."""
    if not _actif("RECOUDRE"): return 0
    reps = sk.get("repliques") or []
    n = 0
    for a, b in zip(reps, reps[1:]):
        if a.get("p") == b.get("p") or "narrateur" in (a.get("p"), b.get("p")) or a.get("_hors_champ") or b.get("_hors_champ"): continue
        if a.get("_auteur") or b.get("_auteur") or (a.get("_plan_ok") and b.get("_plan_ok")): continue   # (l'image a vu les deux)
        ta, tb = str(a.get("t") or "").strip(), str(b.get("t") or "").strip().lstrip("«\"'-— ")
        if not ta or not tb or re.search(r"[.!?…:;]$", ta) or not tb[:1].isalpha() or not tb[:1].islower(): continue
        try: pause = float(b["_deb"]) - float(a["_fin"])
        except (KeyError, TypeError, ValueError): continue
        if pause >= 0.3: continue
        if b.get("_plan_ok") and not a.get("_plan_ok"):
            src, dst = b, a
        else:
            src, dst = a, b
        journal(f"    phrase recousue : « {ta[-30:]} » / « {tb[:30]} » -> {src['p']} (celui qui commence la phrase)")
        dst["p"] = src["p"]; dst["_recousue"] = True; src["_recousue"] = True; n += 1   # (les deux moitiés : le contrôle final ne les sépare plus)
    if n: journal(f"  [équipe · casting voix] ✔ {n} phrase(s) coupée(s) entre deux personnages recousue(s) sur un seul")
    return n
