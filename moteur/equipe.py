"""L'équipe de fabrication des sons TikTok (demande de l'auteur, 31 octobre 2026) : chaque poste a son contrôleur, qui vérifie le
travail AVANT de le passer au poste suivant, corrige ce qu'il peut tout seul et note le reste dans le bulletin de la vidéo
(sk["equipe"], journal de fabrication). Puis viennent le pré-jury, le contrôle image par image et le jury (qualite.py).

  1. Ingé son       : transcription complète (pas de boucle de Whisper, pas de mots impossibles, pas de voix sans texte).
  2. Casting voix   : qui dit chaque phrase. Trois témoins votent : le SON (empreinte vocale), le TEXTE (questions / réponses,
                      relu par l'IA) et l'IMAGE de la vidéo d'origine (qui bouge quand la phrase est dite, regard.py). Quand ils ne
                      sont pas d'accord, le fil du dialogue est repris phrase par phrase avec les trois.
  3. Scripte        : cohérence (une réplique = une seule personne, un appel seulement si le son en parle, téléphone en main
                      seulement s'il en est question, voix de femme = personnage féminin, autant de personnages que de voix).
  4. Monteur        : synchronisation (répliques dans l'ordre, sans chevauchement d'un même personnage, mots dans leur réplique,
                      rien au-delà de la fin du son)."""
import os, re
import numpy as np
from collections import Counter

VOIX_SEULE_MAX = 0.85        # dans un dialogue, une voix qui dit plus de 85 % du texte : à revérifier
DESACCORD_MAX = 0.3          # plus de 30 % des phrases où l'image contredit le son : on reprend le fil


def journal(m): print(m, flush=True)


HORS_CHAMP = set()           # voix qu'on ENTEND sans voir la personne (message vocal, téléphone) : rôle non dessiné
MESSAGE = re.compile(r"\b(vocal|vocaux|message|r[ée]pondeur|t[ée]l[ée]phone|portable|il m'appelle|elle m'appelle|haut[- ]parleur|"
                     r"[ée]coute[sz]? (ça|ca|bien)|la t[ée]l[ée]|radio|en visio|facetime)\b", re.I)


class Bulletin:
    def __init__(self): self.lignes = []
    def note(self, poste, controle, ok, detail="", revoir=False):
        """revoir=True : un défaut que le contrôleur n'a pas pu corriger seul -> « ⚠️ à vérifier » sur le site."""
        self.lignes.append({"poste": poste, "controle": controle, "ok": bool(ok), "detail": str(detail)[:200], "revoir": bool(revoir and not ok)})
        journal(f"  [équipe · {poste}] {'✔' if ok else '✘'} {controle}{' : ' + str(detail) if detail else ''}")
    def resume(self):
        ko = [l for l in self.lignes if not l["ok"]]
        return f"{len(self.lignes) - len(ko)}/{len(self.lignes)} contrôles bons" + (f" ; à revoir : {', '.join(l['controle'] for l in ko)}" if ko else "")


# ------------------------------------------------------------------ 1. ingé son
def inge_son(mots, B):
    if not mots: B.note("ingé son", "transcription", False, "aucun mot"); return mots
    import locuteurs
    seuls = 0                                                              # « ? » ou « ... » isolés : collés au mot d'avant
    for i in range(len(mots) - 1, 0, -1):
        if not re.search(r"\w", mots[i]["w"]):
            mots[i - 1] = dict(mots[i - 1], w=mots[i - 1]["w"] + mots[i]["w"].strip(), e=max(mots[i - 1]["e"], mots[i]["e"])); del mots[i]; seuls += 1
    if seuls: journal(f"  [équipe · ingé son] {seuls} signe(s) de ponctuation isolé(s) recollé(s)")
    n_h = len(mots); mots = locuteurs.sans_hallucinations(mots)
    B.note("ingé son", "aucune phrase inventée (« Sous-titrage Radio-Canada »…)", True, f"{n_h - len(mots)} mot(s) retiré(s)" if n_h != len(mots) else "")
    n0 = len(mots); mots = locuteurs.sans_boucles(mots)
    B.note("ingé son", "pas de phrase répétée en boucle", True, f"{n0 - len(mots)} mot(s) retiré(s) (corrigé)" if n0 != len(mots) else "")   # corrigé = bon
    rapides = [m for m in mots if m["e"] - m["s"] < 0.03 and len(re.sub(r"\W", "", m["w"])) > 3]
    B.note("ingé son", "mots à une vitesse possible", len(rapides) <= 0.05 * len(mots), f"{len(rapides)} mot(s) trop courts" if rapides else "")
    trous = [(round(a["e"], 1), round(b["s"], 1)) for a, b in zip(mots, mots[1:]) if b["s"] - a["e"] > 6]
    B.note("ingé son", "pas de long passage sans texte", not trous, f"blancs {trous[:3]}" if trous else "")
    return mots


# ------------------------------------------------------------------ 2. casting voix
def casting_voix(mots, video, B, relire, scinder, nb_ecran=None):
    """Qui dit chaque phrase : le son a déjà parlé (pyannote, ECAPA, vérification mot par mot) ; le contrôleur fait voter le texte
    et l'image et reprend le fil du dialogue quand ils contredisent le son. relire / scinder : fonctions de doublage.py."""
    import locuteurs, regard
    ph = locuteurs.phrases(mots)
    voix = Counter(m["voix"] for m in mots); r_ = locuteurs.ETAT.get("ressemblance")
    vue = None; sources = []; n_vus = 0; locuteurs.ETAT["vue_phrases"] = None; locuteurs.ETAT["vue_sources"] = None
    if len(ph) >= 3:
        try:                                                               # 1) Gemini regarde la vidéo entière (image + son)
            import video_ia
            g_, n_g = video_ia.vue(video_ia.analyser(video, mots, ph), len(ph))
            if g_: sources.append(("Gemini (vidéo entière)", g_, 1.0)); n_vus = max(n_vus, n_g)
        except Exception as e: journal(f"  Gemini sur la vidéo impossible ({str(e)[:100]})")
        try:                                                               # 2) les bouches des visages (vraies personnes)
            import visages
            v_, n_v = visages.temoin(video, mots, ph, k=n_vus if n_vus >= 2 else None)
            if v_: sources.append(("visages", v_, 0.9)); n_vus = max(n_vus, n_v)
        except Exception as e: journal(f"  témoin visages impossible ({str(e)[:100]})")
        try:                                                               # 2 ter) lèvres ET son ensemble (Light-ASD, 5 décembre, idée 7)
            import qui_parle_lasd
            a_, n_a = qui_parle_lasd.temoin(video, mots, ph, k=n_vus if n_vus >= 2 else None)
            if a_: sources.append(("qui parle à l'image (Light-ASD)", a_, 1.0)); n_vus = max(n_vus, n_a)
        except Exception as e: journal(f"  témoin Light-ASD impossible ({str(e)[:100]})")
        legers = temoins_legers(sources)                                   # P19 : vraies personnes déjà lues -> pas de témoins approximatifs
        if legers: journal("  vraies personnes lues par les visages et Light-ASD : silhouettes et mouvements pas consultés (plus rapide, moins de bruit)")
        try:                                                               # 2 bis) ce qui bouge DANS chaque silhouette (Grounding DINO + SAM 2)
            if legers: raise StopIteration
            import personnes_vues
            s_ = personnes_vues.temoin(video, mots, ph)
            if s_: sources.append(("silhouettes (SAM 2)", s_, 0.8))
        except StopIteration: pass
        except Exception as e: journal(f"  témoin SAM 2 impossible ({str(e)[:100]})")
        try:                                                               # 3) ce qui bouge (dessins animés, plans larges)
            if legers: raise StopIteration
            r_v = regard.temoin(video, mots, ph)
            if r_v: sources.append(("mouvements", r_v, 0.6))
        except StopIteration: pass
        except Exception as e: journal(f"  témoin image impossible ({str(e)[:100]})")
    if sources:
        locuteurs.ETAT["vue_sources"] = [n for n, _, _ in sources]          # (21 décembre : l'image lit-elle de VRAIS visages ?)
        vue = combiner(sources, len(ph))
        B.note("casting voix", "témoin image (qui parle dans l'original)", True,
               f"{sum(1 for c, _ in vue if c is not None)}/{len(ph)} phrases lisibles ({', '.join(n for n, _, _ in sources)})")
    seule = len(voix) == 1
    if vue and n_vus >= 3 and len({c for c, w in vue if c is not None and w >= 0.3}) >= 3:   # une personne qui joue 3 personnages (ou plus)
        mots = trois_personnages(mots, ph, vue)
        B.note("casting voix", "plusieurs personnages joués par la même voix", True, f"{n_vus} personnages vus dans l'original")
        return mots
    # qui parle d'après l'IMAGE de l'original, phrase par phrase : gardé pour le contrôle final « attribution »
    # (verif_finale.attribution_image, audit du 22 novembre : « Pire date » notée 22/22 avec 43 % de la parole au mauvais personnage).
    # Toutes les personnes vues, pas seulement deux (choix de l'auteur du 5 décembre, idée 6 : dans les 4 vidéos en classe de
    # @jawedyoussef, 3 personnes ou plus à l'image, rien n'était gardé : « image illisible », contrôle sauté).
    # (11 décembre : avec 5 témoins, quand ils ne sont pas tous d'accord, aucune phrase n'atteignait 0,3 de certitude : « 70/70 phrases
    # lisibles » mais rien de gardé, contrôle « attribution » sauté et confiance plafonnée -> seuil abaissé à 0,15 dans ce cas)
    def _vp(seuil): return [[round(float(mots[p[0]]["s"]), 2), round(float(mots[p[-1]]["e"]), 2), int(c), round(float(w), 2)]
                            for p, (c, w) in zip(ph, vue or []) if c is not None and w >= seuil]
    vp_ = _vp(0.3)
    if len(vp_) < 4: vp_ = _vp(0.15)
    locuteurs.ETAT["vue_phrases"] = vp_ or None
    if vue and len({c for c, _ in vue if c is not None}) > 2:              # (le reste du contrôle compare deux personnes)
        vue = [(c, w) if c in (0, 1) else (None, 0.0) for c, w in vue]
    if r_ is not None: journal(f"  ressemblance des deux voix : {r_:.2f} (au-delà de {locuteurs.DOUTE} : le dialogue décide avec le son)")
    raison = None
    if seule: raison = "une seule voix entendue"
    elif r_ is not None and r_ > locuteurs.DOUTE: raison = f"voix proches ({r_:.2f})"
    elif len(voix) == 2:
        d = locuteurs.desaccord_image(mots, vue, ph)
        if d > DESACCORD_MAX: raison = f"l'image contredit le son sur {round(100 * d)} % des phrases"
        else: B.note("casting voix", "le son et l'image sont d'accord", True, f"{round(100 * d)} % de désaccord" if vue else "pas d'image lisible")
    if raison:
        ia = relire(mots, une_voix=seule)
        cotes = Counter(c for c, w in (vue or []) if c is not None and w >= 0.15)
        deux_a_l_image = len(cotes) == 2 and min(cotes.values()) >= 2      # sans IA : l'image montre deux personnes qui parlent tour à tour
        if ia or (vue and (not seule or deux_a_l_image)):
            avis = None if seule or (r_ is not None and r_ > locuteurs.PROCHES) else 1.2
            mots = locuteurs.fil_dialogue(mots, ia, avis=avis, vue=vue)
            B.note("casting voix", "fil du dialogue repris (son + texte + image)", True, raison)   # désaccord son / image corrigé ici
        elif raison.startswith("l'image contredit"):
            B.note("casting voix", "le son et l'image sont d'accord", False, raison + " (fil du dialogue non repris : pas d'IA ni d'image nette)")
        elif seule: B.note("casting voix", "deux personnes trouvées", False, "une seule voix et pas de relecture possible : un seul personnage parle", revoir=True)
    elif len(voix) == 2:
        n0 = Counter(m["voix"] for m in mots)
        mots = scinder(mots)
        if Counter(m["voix"] for m in mots) != n0: B.note("casting voix", "voix dominante partagée (même voix pour deux personnes)", True)
    mots = presents(mots, nb_ecran, B, video)                             # pas de personnage en trop (tiers dont on parle, vocal)
    n = Counter(m["voix"] for m in mots)
    part = max(n.values()) / max(1, sum(n.values()))
    questions = sum(1 for p in ph if mots[p[-1]]["w"].endswith("?"))
    B.note("casting voix", "parole répartie entre les personnages", len(n) > 1 or questions < 2,
           f"{len(n)} voix, la plus bavarde dit {round(100 * part)} %")
    if len(n) > 1 and part > VOIX_SEULE_MAX and questions >= 3:
        B.note("casting voix", "dialogue équilibré", False, f"une voix dit {round(100 * part)} % d'un dialogue à {questions} questions", revoir=True)
    return mots


def presents(mots, nb_ecran, B, video=None):
    """Remarque de l'auteur (11 novembre) : 3 personnages dessinés alors que l'original n'en montre que 2, parce que les deux parlent
    d'une 3e personne absente (le grand frère…). Plus de voix trouvées que de personnes à l'image (Gemini, sinon Grounding DINO,
    sinon les mouvements) :
    - la voix d'un MESSAGE VOCAL / d'un appel (Gemini la dit « invisible », ou elle ne parle qu'après « il m'a envoyé un vocal »,
      « écoute ça »…) reste, mais hors champ : entendue avec ses sous-titres, jamais dessinée (HORS_CHAMP) ;
    - sinon c'est la même personne coupée en deux par la séparation des voix (doubleur qui change sa voix) : ses phrases
      retournent aux personnes à l'image, tour à tour (après une phrase de l'un, c'est l'autre qui parle ; une phrase qui repart en
      minuscule reste à la même personne). PRESENTS=0 pour couper."""
    import locuteurs
    HORS_CHAMP.clear()
    voix = Counter(m["voix"] for m in mots)
    if os.environ.get("PRESENTS", "1") == "0" or len(voix) < 3: return mots
    try:
        import video_ia; g_ = video_ia.visibles(); caches = video_ia.voix_hors_champ(mots)
    except Exception: g_, caches = None, set()
    if not g_ and video:                                                   # Grounding DINO : personnes vues ensemble (idée 12)
        try: g_ = __import__("personnes_vues").nombre(video)
        except Exception: g_ = None
    limite = g_ or (int(nb_ecran) if isinstance(nb_ecran, (int, float)) and nb_ecran >= 1 else None)
    if not limite or limite < 2 or len(voix) <= limite:                    # (une seule personne vue : souvent un acteur qui joue tout)
        if limite and limite >= 2: B.note("casting voix", "autant de personnages que de personnes à l'image", True, f"{len(voix)} voix, {limite} à l'image")
        return mots
    ph = locuteurs.phrases(mots)
    qui = [Counter(mots[i]["voix"] for i in p).most_common(1)[0][0] for p in ph]
    texte = [" ".join(mots[i]["w"] for i in p) for p in ph]
    debut = {v: min(j for j, q in enumerate(qui) if q == v) for v in set(qui)}
    hors = [v for v in caches if v in voix]
    m0 = next((j for j, t in enumerate(texte) if MESSAGE.search(t)), None)
    if not hors and m0 is not None:                                        # elle n'arrive qu'après « il m'a envoyé un vocal »
        tard = [v for v in voix if debut.get(v, 0) > m0 and v != qui[m0]]
        if tard: hors = [min(tard, key=lambda v: voix[v])]
    hors = sorted(hors, key=lambda v: voix[v])[:len(voix) - limite]
    gardes = [v for v, _ in voix.most_common() if v not in hors]
    fusion = gardes[limite:] if limite >= 2 else []
    gardes = gardes[:limite]
    if not hors and not fusion: return mots
    prec = None
    for j, p in enumerate(ph):
        if qui[j] in fusion:
            suite = mots[p[0]]["w"][:1].islower() and prec is not None
            autre = [v for v in gardes if v != prec]
            q = prec if suite or not autre else autre[0]
            for i in p: mots[i]["voix"] = q; mots[i]["sure"] = 0.0
            qui[j] = q
        prec = qui[j] if qui[j] in gardes else prec
    HORS_CHAMP.update(hors)
    d_ = ([f"{len(hors)} voix entendue(s) seulement (message vocal / appel) : non dessinée(s)"] if hors else []) \
         + ([f"{len(fusion)} voix en trop rendue(s) aux personnes à l'image"] if fusion else [])
    journal(f"  personnages à l'image : {limite} pour {len(voix)} voix ; " + " ; ".join(d_ or ["rien à changer"]))
    B.note("casting voix", "autant de personnages que de personnes à l'image", True, " ; ".join(d_) + " (corrigé)")
    return mots


def _aligner_n(ref, lab):
    """Numéros d'un témoin remis sur ceux de la référence (meilleur appariement des personnages, plus de deux possibles)."""
    import numpy as np
    from scipy.optimize import linear_sum_assignment
    a_ = sorted({x for x in ref if x is not None}); b_ = sorted({x for x in lab if x is not None})
    if not a_ or not b_: return lab
    M = np.zeros((len(b_), max(len(a_), len(b_))))
    for x, y in zip(ref, lab):
        if x is not None and y is not None: M[b_.index(y), a_.index(x)] += 1
    ri, ci = linear_sum_assignment(-M)
    libres = iter(range(max(a_) + 1, max(a_) + 1 + len(b_)))
    nom = {b_[i]: (a_[j] if j < len(a_) else next(libres)) for i, j in zip(ri, ci)}
    return [None if y is None else nom.get(y, y) for y in lab]


def temoins_legers(sources):
    """P19 (audit du 18 décembre 2026) : les témoins « silhouettes » (SAM 2) et « mouvements » servent aux dessins animés et aux
    plans larges. Quand les visages ET Light-ASD (lèvres + son) ont lu assez de phrases, ce sont de vraies personnes bien vues :
    les deux témoins approximatifs n'ajoutent que du bruit (11 décembre : 5 témoins pas d'accord = plus aucune phrase sûre) et du
    temps. TEMOINS_LEGERS=0 pour toujours tous les consulter."""
    if os.environ.get("TEMOINS_LEGERS", "1") == "0": return False
    lus = {nom: sum(1 for c, _ in v if c is not None) for nom, v, _ in sources}
    n = max([len(v) for _, v, _ in sources] or [0])
    if n < 3: return False
    vis = lus.get("visages", 0); asd = next((k for nom, k in lus.items() if "Light-ASD" in nom), 0)
    return vis >= 0.6 * n and asd >= 0.6 * n


def combiner(sources, n):
    """Vote des témoins de l'image (Gemini, visages, mouvements), chacun avec son poids et sa certitude ; les numéros de chacun sont
    d'abord remis sur ceux du témoin qui lit le plus de phrases. -> [(personnage ou None, certitude 0-1)]."""
    sources = sorted(sources, key=lambda s: -sum(1 for c, _ in s[1] if c is not None) * s[2])
    ref = [c for c, _ in sources[0][1]]
    out = []
    alig = [(_aligner_n(ref, [c for c, _ in v]), [w for _, w in v], p) for _, v, p in sources]
    for j in range(n):
        score = {}
        for lab, ws, p in alig:
            if j < len(lab) and lab[j] is not None: score[lab[j]] = score.get(lab[j], 0.0) + p * (0.3 + ws[j])
        if not score: out.append((None, 0.0)); continue
        tri = sorted(score.items(), key=lambda kv: -kv[1]); b = tri[0][1]; s_ = tri[1][1] if len(tri) > 1 else 0.0
        out.append((tri[0][0], float(min(1.0, (b - s_) / (b + 1e-6) * min(1.0, b)))))
    return out


def trois_personnages(mots, ph, vue):
    """Une même personne (ou un même doubleur) joue 3 personnages ou plus : chaque phrase va au personnage vu en train de la dire ;
    une phrase illisible garde le personnage de la phrase d'avant (une réplique continue)."""
    prec = None
    for j, p in enumerate(ph):
        c, w = vue[j] if j < len(vue) else (None, 0.0)
        q = c if c is not None and w >= 0.15 else prec
        if q is None: continue
        for i in p: mots[i]["voix"] = f"speaker_{q}"; mots[i]["sure"] = 0.0
        prec = q
    journal(f"  {len({m['voix'] for m in mots})} personnages joués par la même voix : chaque phrase au personnage vu dans l'original")
    return mots


# ------------------------------------------------------------------ 3. scripte
def scripte(sk, segs, hz, B):
    import studio
    reps = sk.get("repliques") or []
    dbl = [k for k, s in enumerate(segs) if re.search(r"\?\s+\S", s.get("t", "")) and not (s.get("mots") and all(m.get("sure", 0) >= 0.5 for m in s["mots"]))]
    B.note("scripte", "une réplique = une seule personne", not dbl, f"répliques {dbl[:6]} : question et réponse ensemble" if dbl else "", revoir=True)
    S = sk.get("studio") if isinstance(sk.get("studio"), dict) else {}
    if S.get("lieux_separes") and not studio.appel_devine(sk):
        B.note("scripte", "appel seulement si le son en parle", True, "lieux séparés de l'IA refusés (corrigé)"); S.pop("lieux_separes", None)
    tel = [k for k, r in enumerate(reps) if r.get("objet") == "telephone" and not re.search(r"t[ée]l[ée]phone|portable|appel|allô|allo|message|photo|insta|snap", r.get("t", "").lower())]
    if studio.appel_devine(sk): tel = []                                   # un appel : le téléphone a toute sa place
    for k in tel: reps[k].pop("objet", None)
    B.note("scripte", "téléphone en main seulement s'il en est question", True, f"retiré sur {len(tel)} réplique(s) (corrigé)" if tel else "")
    nb_voix = len({s["voix"] for s in segs}); nb_roles = len({r["p"] for r in reps if r["p"] != "narrateur" or r.get("_hors_champ")})
    B.note("scripte", "autant de personnages que de voix", nb_roles >= min(nb_voix, 3), f"{nb_voix} voix, {nb_roles} personnage(s)")
    return sk


# ------------------------------------------------------------------ 4. monteur
def monteur(sk, duree, B, segs=None):
    """Monteur : vérifie ET corrige la synchronisation avant le dessin (segs = segments du son, même ordre que les répliques) :
    mots hors de leur réplique (la réplique s'élargit), rien après la fin du son, répliques remises dans l'ordre du son (découpage
    renuméroté), un personnage qui se chevauche lui-même (la 1re réplique s'arrête où commence la suivante)."""
    reps = sk.get("repliques") or []
    S_ = segs if segs is not None and len(segs) == len(reps) else None
    def caler(k, deb=None, fin=None):
        if deb is not None:
            reps[k]["_deb"] = round(float(deb), 3)
            if S_: S_[k]["deb"] = float(deb)
        if fin is not None:
            reps[k]["_fin"] = round(float(fin), 3)
            if S_: S_[k]["fin"] = float(fin)
    # 1) chaque mot dans sa réplique
    mal = []
    for k, r in enumerate(reps):
        if S_ and S_[k].get("mots"):
            a, b = min(float(m["s"]) for m in S_[k]["mots"]), max(float(m["e"]) for m in S_[k]["mots"])
        elif r.get("_mots"):
            a, b = float(r["_deb"]) + min(w[1] for w in r["_mots"]), float(r["_deb"]) + max(w[2] for w in r["_mots"])
        else: continue
        if a < float(r["_deb"]) - 0.05 or b > float(r["_fin"]) + 0.3:
            mal.append(k); caler(k, deb=min(a, float(r["_deb"])), fin=max(b, float(r["_fin"])))
    B.note("monteur", "chaque mot dans sa réplique (lèvres et sous-titres calés)", True, f"{len(mal)} réplique(s) élargie(s) autour de leurs mots" if mal else "")
    # 2) durée et fin du son
    vides = [k for k, r in enumerate(reps) if float(r["_fin"]) <= float(r["_deb"])]
    for k in vides: caler(k, fin=float(reps[k]["_deb"]) + 0.25)
    B.note("monteur", "chaque réplique a une durée", True, f"{len(vides)} corrigée(s)" if vides else "")
    hors = [k for k, r in enumerate(reps) if duree and float(r["_fin"]) > duree + 0.5]
    for k in hors: caler(k, fin=max(float(reps[k]["_deb"]) + 0.2, float(duree)))
    B.note("monteur", "rien après la fin du son", True, f"{len(hors)} réplique(s) raccourcie(s)" if hors else "")
    # 3) ordre du son
    ordre = sorted(range(len(reps)), key=lambda k: (float(reps[k]["_deb"]), k))
    if ordre != list(range(len(reps))):
        chute = any(r.get("chute") for r in reps)
        nouveau = {old: new for new, old in enumerate(ordre)}
        reps[:] = [reps[k] for k in ordre]
        if S_: S_[:] = [S_[k] for k in ordre]
        for r in reps: r.pop("chute", None)
        if chute and reps: reps[-1]["chute"] = True
        for sc in sk.get("decoupage") or []:
            sc["repliques"] = sorted(nouveau[i] for i in sc.get("repliques") or [] if i in nouveau)
        n_dep = sum(1 for k, o in enumerate(ordre) if k != o)
        B.note("monteur", "répliques dans l'ordre du son", True, f"{n_dep} réplique(s) remise(s) à leur place")
    else: B.note("monteur", "répliques dans l'ordre du son", True)
    # 4) un personnage ne parle jamais deux fois en même temps
    chev, reste = [], []
    for k in range(1, len(reps)):
        p_ = next((j for j in range(k - 1, -1, -1) if reps[j]["p"] == reps[k]["p"]), None)
        if p_ is None or float(reps[k]["_deb"]) >= float(reps[p_]["_fin"]) - 0.05: continue
        if float(reps[k]["_deb"]) - 0.02 - float(reps[p_]["_deb"]) >= 0.15: chev.append(k); caler(p_, fin=float(reps[k]["_deb"]) - 0.02)
        else: reste.append(k)
    B.note("monteur", "un personnage ne parle jamais deux fois en même temps", not reste,
           (f"{len(chev)} corrigé(s)" if chev else "") + (f" ; répliques {reste[:6]} à revoir" if reste else ""), revoir=True)
    return sk


def deux_transcriptions(mots, autre, B, troisieme=None, ecouter=None):
    """Ingé son : le même son transcrit par deux outils (Groq et le Whisper de la machine). Là où ils entendent un mot différent, l'IA
    choisit d'après le sens de la phrase (sinon on garde le premier) ; les instants des mots ne changent pas. Taux d'accord noté."""
    import difflib
    nu = lambda w: re.sub(r"[^\w'’-]", "", str(w).lower())
    a, b = [nu(m["w"]) for m in mots], [nu(m["w"]) for m in autre]
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    egaux = sum(bl.size for bl in sm.get_matching_blocks()); accord = egaux / max(1, len(a))
    doutes = []                                                            # (indices dans mots, mots de l'autre transcription)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "replace" and i2 - i1 == j2 - j1 and i2 - i1 <= 4: doutes.append((list(range(i1, i2)), [autre[j]["w"] for j in range(j1, j2)]))
    choix, votes = {}, 0
    if doutes and troisieme:                                               # 3e écoute : la majorité tranche, l'IA seulement pour le reste
        try: c = troisieme() or []
        except Exception: c = []
        if c:
            cw = [nu(m["w"]) for m in c]; vu = {}
            for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, cw, autojunk=False).get_opcodes():
                if op == "equal" or (op == "replace" and i2 - i1 == j2 - j1):
                    for i, j in zip(range(i1, i2), range(j1, j2)): vu[i] = cw[j]
            for k, (idx, alt) in enumerate(doutes):
                if not all(i in vu for i in idx): continue
                trois = [vu[i] for i in idx]
                if trois == [nu(w) for w in alt]: choix[k] = "B"; votes += 1
                elif trois == [a[i] for i in idx]: choix[k] = "A"; votes += 1
    reste = [k for k in range(len(doutes)) if k not in choix]
    if reste and ecouter:                                                  # Gemini ÉCOUTE les passages encore en doute (audit, idée 2)
        try:
            ent = ecouter([(max(0.0, float(mots[doutes[k][0][0]]["s"]) - 0.6), float(mots[doutes[k][0][-1]]["e"]) + 0.6) for k in reste]) or {}
        except Exception: ent = {}
        for n_, k in enumerate(reste):
            v = departager(ent.get(n_), [mots[i]["w"] for i in doutes[k][0]], doutes[k][1])
            if v: choix[k] = v; votes += 1
        reste = [k for k in range(len(doutes)) if k not in choix]
    if reste:
        ia = _arbitrer(mots, [doutes[k] for k in reste])
        for n_, k in enumerate(reste):
            if n_ in ia: choix[k] = ia[n_]
    for k, (idx, alt) in enumerate(doutes):
        if choix.get(k) == "B":
            for i, w in zip(idx, alt):                                     # le mot de B, avec la ponctuation de A
                fin = re.search(r"[.,!?…;:]*$", mots[i]["w"]).group()
                mots[i] = dict(mots[i], w=re.sub(r"[.,!?…;:]+$", "", w.strip()) + fin)
    tranches = all(k in choix for k in range(len(doutes)))                 # chaque désaccord a été tranché (3e écoute ou IA) : corrigé
    B.note("ingé son", "deux transcriptions d'accord", accord >= 0.85 or (accord >= 0.6 and tranches),
           f"{round(100 * accord)} % de mots identiques, {len(doutes)} doute(s)" + (f", {votes} tranché(s) par une 3e écoute" if votes else "")
           + f", {sum(1 for v in choix.values() if v == 'B')} corrigé(s)")
    return mots


def departager(entendu, a, b):
    """Texte entendu par Gemini autour d'un doute -> "A" ou "B" (la version dont les mots s'y retrouvent nettement mieux), ou None."""
    if not entendu: return None
    import difflib
    nu = lambda w: re.sub(r"[^\w'’-]", "", str(w).lower())
    e = [nu(w) for w in str(entendu).split()]
    def score(v):
        v = [nu(w) for w in v]
        return sum(1.0 if w in e else 0.8 * max((difflib.SequenceMatcher(None, w, x).ratio() for x in e), default=0) for w in v) / max(1, len(v))
    sa, sb = score(a), score(b)
    if sb >= 0.8 and sb > sa + 0.15: return "B"
    if sa >= 0.8 and sa > sb + 0.15: return "A"
    return None


def _arbitrer(mots, doutes):
    """L'IA choisit, pour chaque doute, la version qui a du sens dans la phrase : {n° du doute: "A" | "B"}."""
    import ecrire, reseau
    if not reseau.ia_disponible(): return {}
    lignes = []
    for k, (idx, alt) in enumerate(doutes[:40]):
        g, d = max(0, idx[0] - 8), min(len(mots), idx[-1] + 9)
        avant = " ".join(m["w"] for m in mots[g:idx[0]]); apres = " ".join(m["w"] for m in mots[idx[-1] + 1:d])
        lignes.append(f"{k}. …{avant} [A : {' '.join(mots[i]['w'] for i in idx)} | B : {' '.join(alt)}] {apres}…")
    outil = {"name": "choix", "description": "La bonne version de chaque passage.",
             "input_schema": ecrire._schema({"choix": {"type": "array", "items": ecrire._schema({"n": {"type": "integer"}, "version": {"type": "string", "enum": ["A", "B"]}}, ["n", "version"])}}, ["choix"])}
    txt = ("Deux logiciels ont transcrit le même dialogue en français (sketch TikTok, langage parlé, argot). Pour chaque passage, "
           "dis quelle version (A ou B) est la bonne, d'après le sens de la phrase :\n\n" + "\n".join(lignes))
    try: r = ecrire._appel(reseau.claude(raisonner=True), None, [{"role": "user", "content": txt}], outil, max_tokens=2000)
    except Exception as e: journal(f"  arbitrage des deux transcriptions impossible ({str(e)[:100]})"); return {}
    out = {}
    for x in ecrire._liste(r.get("choix")):
        try:
            if x.get("version") in ("A", "B"): out[int(x.get("n"))] = x["version"]
        except (AttributeError, TypeError, ValueError): pass
    return out


# ------------------------------------------------------------------ dernier contrôle des voix (audit du 20 novembre 2026)
VOIX_FIN_MARGE = 0.12                                                     # écart d'empreinte pour changer de personnage (voix distinctes)


EMPREINTES = {}                                                            # empreintes vocales du dernier contrôle (n° de réplique -> vecteur)


def voix_finales(sk, sig, sr, B=None, embed=None):
    """Dernier contrôle des voix (voir `_voix_finales_base`) puis, choix de l'auteur du 5 décembre 2026 (moteur/attribution.py) :
    un personnage qui en cache deux, 3 personnages ou plus départagés par la hauteur, passages entiers inversés, réponses courtes
    d'un même doubleur. Renvoie le nombre de répliques changées."""
    import attribution as AT
    n = 0
    EMPREINTES.clear()
    emb = embed
    if emb is None and sig is not None and os.environ.get("VOIX_FINALES", "1") != "0":
        try:
            import locuteurs, torch
            enc = locuteurs._ecapa()
            if enc is not None:
                def emb(x):
                    with torch.no_grad(): return enc.encode_batch(torch.tensor(x, dtype=torch.float32)[None]).squeeze().numpy()
        except Exception as e: __import__("pannes").avale(e); emb = None
    for nom, f in (("personnage qui en cache deux", lambda: AT.scinder_role(sk, sig, sr, B, emb)),
                   ("dernier contrôle des voix", lambda: _voix_finales_base(sk, sig, sr, B, emb)),
                   ("hauteur à plusieurs personnages", lambda: AT.hauteur_groupes(sk, sig, sr, B)),
                   ("passages inversés", lambda: AT.passages_inverses(sk, sig, sr, B, dict(EMPREINTES))),
                   ("réponses d'un même doubleur", lambda: AT.reponses_doubleur(sk, B))):
        try: n += int(f() or 0)
        except Exception as e: journal(f"  {nom} impossible ({str(e)[:120]})")
    try:                                                                   # certitude de chaque réplique (18 décembre, P8)
        dt_ = AT.certitudes(sk, dict(EMPREINTES))
        if B is not None: B.note("casting voix", "certitude de chaque réplique", True,
                                 f"{len(dt_)} réplique(s) incertaine(s) (à vérifier avec « Corriger qui parle »)" if dt_ else "toutes sûres")
    except Exception as e: journal(f"  certitude des répliques impossible ({str(e)[:120]})")
    return n


def _voix_finales_base(sk, sig, sr, B=None, embed=None):
    """Dernier contrôle des voix, une fois toutes les répliques rangées (remarque de l'auteur du 20 novembre : « une ou deux répliques
    passent sur le même personnage au lieu d'alterner »). Chaque réplique de 0,6 s ou plus est comparée à la voix MOYENNE de chaque
    personnage (calculée sur ses autres répliques : la grande majorité est juste, la moyenne est donc fiable) ; une réplique
    nettement plus proche de l'autre voix change de personnage. Prudence : rien quand les deux voix moyennes se ressemblent
    trop (> 0,85 : même voix, le son ne peut pas trancher), jamais plus d'une réplique sur 5, deux passes au plus.
    Banc d'essai (vidéos du 20 novembre, erreurs vérifiées à la main) : « Ce n'est pas toi qui poses les questions, c'est moi »,
    « Et toi tu deviens quoi ? », « Forcément, ça me fait des frais » remis sur la bonne voix. VOIX_FINALES=0 pour couper.
    embed : fonction (signal 16 kHz) -> empreinte (essais) ; par défaut ECAPA (locuteurs._ecapa). Renvoie le nombre de changements."""
    import os
    if os.environ.get("VOIX_FINALES", "1") == "0" or sig is None: return 0
    reps = sk.get("repliques") or []
    roles = sorted({r.get("p") for r in reps if r.get("p") and r.get("p") != "narrateur" and not r.get("_hors_champ")})
    if len(roles) > 2:                                                     # 3 personnages (le serveur qui dit 2 mots) : on contrôle les deux
        n_ = {ro: sum(1 for r in reps if r.get("p") == ro and float(r.get("_fin") or 0) - float(r.get("_deb") or 0) >= 0.6) for ro in roles}
        roles = sorted(sorted(roles, key=lambda ro: -n_[ro])[:2]) if sorted(n_.values())[-3] < 3 else roles   # principaux (les autres restent)
    if len(roles) != 2 or len(reps) < 6: return 0
    from scipy.signal import resample_poly
    s16 = resample_poly(np.asarray(sig, np.float64), 16000, sr).astype(np.float32) if sr != 16000 else np.asarray(sig, np.float32)
    if embed is None:
        import locuteurs, torch
        enc = locuteurs._ecapa()
        if enc is None: return 0
        def embed(x):
            with torch.no_grad(): return enc.encode_batch(torch.tensor(x, dtype=torch.float32)[None]).squeeze().numpy()
    E = {}
    for i, r in enumerate(reps):
        if r.get("p") not in roles: continue
        a, b = int(float(r.get("_deb") or 0) * 16000), int(float(r.get("_fin") or 0) * 16000)
        if b - a < int(0.6 * 16000): continue
        e = np.asarray(embed(s16[a:b]), np.float64); n = np.linalg.norm(e)
        if n > 0: E[i] = e / n
    EMPREINTES.update(E)
    def centre(ro, sauf=None):
        m = [E[j] for j in E if reps[j]["p"] == ro and j != sauf]
        if len(m) < 2: return None
        c = np.mean(m, 0); return c / (np.linalg.norm(c) + 1e-9)
    confirmees, n_h = hauteur_finale(sk, reps, roles, sig, sr, B, empreintes=E)   # la hauteur d'abord (21 novembre) : elle sépare un homme
    c0, c1 = centre(roles[0]), centre(roles[1])                            # et une femme quand les empreintes se ressemblent
    if c0 is None or c1 is None: return n_h
    ress = float(np.dot(c0, c1))
    if ress > 0.85:
        if B is not None: B.note("casting voix", "dernier contrôle des voix", True, f"voix moyennes trop proches ({ress:.2f}) : le son ne tranche pas, le dialogue décide")
        return n_h
    marge = VOIX_FIN_MARGE if ress > 0.55 else VOIX_FIN_MARGE * 0.75     # voix bien distinctes : un écart plus petit suffit
    limite = max(1, len(reps) // 5); faits = []
    for _passe in range(2):
        cand = []
        for i in E:
            moi = reps[i]["p"]; autre = roles[1] if moi == roles[0] else roles[0]
            cm, ca = centre(moi, i), centre(autre, i)
            if cm is None or ca is None: continue
            d = float(np.dot(E[i], ca) - np.dot(E[i], cm))
            if d >= marge and i not in confirmees and not (reps[i].get("_auteur") or reps[i].get("_image_ok") or reps[i].get("_plan_ok")): cand.append((d, i, autre))   # (jamais contre la hauteur ni l'auteur)
        if not cand: break
        for d, i, autre in sorted(cand, reverse=True)[:max(0, limite - len(faits))]:
            faits.append(f"réplique {i} ({str(reps[i].get('t') or '')[:40]}) -> {autre} (écart {d:.2f})")
            reps[i]["p"] = autre; reps[i]["_voix_corrigee"] = True
        if len(faits) >= limite: break
    if B is not None:
        B.note("casting voix", "dernier contrôle des voix (chaque réplique comparée à la voix moyenne de chaque personnage)", True,
               (f"{len(faits)} réplique(s) remise(s) sur la bonne voix (corrigé) : " + " ; ".join(faits))[:190] if faits else f"toutes à leur place (voix {ress:.2f})")
    for f in faits: journal(f"    voix corrigée : {f}")
    return len(faits) + n_h


VETO_EMPREINTE = 0.05   # écart d'empreinte (vers son personnage actuel) qui interdit à la hauteur de déplacer une réplique


GRAVE_HZ, GRAVE_PART = 150.0, 0.65                                       # voix nettement grave : ≤ 150 Hz et ≤ 65 % de la voix aiguë


def hauteur_finale(sk, reps, roles, sig, sr, B=None, bavard=True, empreintes=None):
    """Contrôle par la HAUTEUR, réplique par réplique (audit du 21 novembre 2026, « Pire date amoureux ») : quand les deux personnages
    ont des hauteurs de voix bien séparées (`locuteurs.hauteurs_nettes` : une voix ≤ 175 Hz, l'autre ≥ 200 Hz, rapport ≥ 1,4),
    une réplique NETTEMENT du côté de l'autre personnage passe chez lui, et une réplique nettement du bon côté est « confirmée »
    (l'empreinte vocale ne peut plus la déplacer). Jamais si Gemini a vu deux personnes du même genre (l'écart = des cris), ni 3
    personnes ou plus à l'image.
    sk["_hauteurs_roles"] = {rôle: Hz} (vote homme / femme de studio.genre_voix). Renvoie (répliques confirmées, nb changées)."""
    import os, locuteurs
    if os.environ.get("HAUTEUR", "1") == "0": return set(), 0
    try: vus = __import__("video_ia").genres_vus()
    except Exception: vus = []
    if not vus:                                                            # vidéo refaite / contrôleur du soir : Gemini ne regarde pas
        P_ = ((sk.get("studio") or {}).get("personnages") or {}) if isinstance(sk.get("studio"), dict) else {}   # l'original une 2e fois :
        vus = [g for g in ({"homme": "h", "h": "h", "m": "h", "femme": "f", "f": "f", "w": "f"}.get(str((P_.get(r_) or {}).get("genre_vu") or "").lower())
                           for r_ in roles) if g]                          # ce qu'il avait vu est gardé dans le sketch (22 novembre)
    if len(vus) >= 2 and len(set(vus)) == 1: return set(), 0
    try: n_vus = __import__("video_ia").visibles()
    except Exception: n_vus = None
    if (n_vus or 0) >= 3 or len(vus) >= 3: return set(), 0                # 3 personnes ou plus à l'image (la classe, les potes…)
    t, f0 = locuteurs.f0_trames(sig, sr)
    if not len(t): return set(), 0
    Z = {}
    for i, r in enumerate(reps):
        if r.get("p") not in roles or r.get("_hors_champ") or r.get("_auteur") or r.get("_image_ok") or r.get("_plan_ok"): continue   # (jamais contre l'auteur ni l'image)
        a, b = float(r.get("_deb") or 0), float(r.get("_fin") or 0)
        k = (t >= a) & (t <= b) & locuteurs.parle(f0)
        if k.sum() >= max(15, 0.3 * (b - a) / 0.01): Z[i] = (float(np.median(np.log(f0[k]))), int(k.sum()))
    if len(Z) < 6: return set(), 0
    z = np.array([v[0] for v in Z.values()]); w = np.array([v[1] for v in Z.values()], float)
    c = np.array([z.min(), z.max()])
    for _ in range(25):                                                    # deux groupes de hauteur, sans regarder les étiquettes
        g = np.abs(z - c[0]) > np.abs(z - c[1])                            # (elles peuvent être fausses : c'est ce qu'on contrôle)
        if g.all() or (~g).all(): return set(), 0
        c = np.array([np.average(z[~g], weights=w[~g]), np.average(z[g], weights=w[g])])
    ecart = c[1] - c[0]; part = w[g].sum() / w.sum()
    sd = np.sqrt(np.average((z[~g] - c[0]) ** 2, weights=w[~g])) + np.sqrt(np.average((z[g] - c[1]) ** 2, weights=w[g]))
    tres_nette = np.exp(c[0]) <= 175 and max(230, 1.55 * np.exp(c[0])) <= np.exp(c[1]) <= locuteurs.CRIS_HZ   # un homme et une femme (24 novembre)
    peu = min(int(g.sum()), int((~g).sum()))                               # répliques de la voix qui parle le moins
    ress_ = ((sk.get("doublage") or {}).get("ressemblance") if isinstance(sk.get("doublage"), dict) else None)
    if ress_ is None: ress_ = locuteurs.ETAT.get("ressemblance")
    if not locuteurs.hauteurs_separees(np.exp(c[0]), np.exp(c[1]), ress_) or ecart < 1.2 * sd \
            or not (0.15 <= part <= 0.85 or (tres_nette and peu >= 2 and 0.04 <= part <= 0.96)): return set(), 0
    milieu, marge = (c[0] + c[1]) / 2, __import__("locuteurs").MARGE_HAUTEUR * ecart
    nets = {i: (zi > milieu) for i, (zi, _) in Z.items() if abs(zi - milieu) >= marge}   # True = côté aigu
    for r in reps: r.pop("_grave", None)
    if os.environ.get("VOIX_GRAVE", "1") != "0":                           # 22 décembre (« C'est du passé », 124 Hz, donné à la femme de
        for i, aigu in nets.items():                                       # 230 Hz par le témoin image) : un homme peut crier dans les
            if not aigu and Z[i][0] <= np.log(GRAVE_HZ) and Z[i][0] <= c[1] + np.log(GRAVE_PART): reps[i]["_grave"] = True   # aigus, l'inverse non
    def cout(bas_, haut_): return sum(1 for i, aigu in nets.items() if reps[i]["p"] != (haut_ if aigu else bas_))
    bas, haut = (roles[0], roles[1]) if cout(roles[0], roles[1]) <= cout(roles[1], roles[0]) else (roles[1], roles[0])
    sk["_hauteurs_roles"] = {bas: round(float(np.exp(c[0]))), haut: round(float(np.exp(c[1])))}
    confirmees, chang = set(), []
    for i, aigu in nets.items():
        bon = haut if aigu else bas
        if reps[i]["p"] == bon: confirmees.add(i); reps[i]["_hauteur_ok"] = True   # (le contrôle « attribution » ne la conteste plus)
        else: chang.append(i)
    if set(vus) != {"h", "f"} and not tres_nette and len(chang) > max(2, len(Z) // 3): chang = []   # sans homme ET femme vus : prudence
    if empreintes and chang and os.environ.get("HAUTEUR_VETO", "1") != "0":   # 19 décembre (« Oubli anniversaire ») : l'homme qui monte
        E_ = {i: e for i, e in empreintes.items() if e is not None}         # dans les aigus en s'énervant passait chez la femme alors que
        def _ctr(ro, sauf):                                                # son empreinte vocale disait clairement « lui » : quand les
            m_ = [E_[j] for j in E_ if reps[j].get("p") == ro and j != sauf]   # deux voix sont distinctes à l'empreinte, la hauteur ne
            if len(m_) < 2: return None                                    # déplace plus une réplique nettement plus proche de la voix
            c_ = np.mean(m_, 0); return c_ / (np.linalg.norm(c_) + 1e-9)   # de son personnage actuel
        c_b, c_h = _ctr(bas, None), _ctr(haut, None)
        if c_b is not None and c_h is not None and float(np.dot(c_b, c_h)) < 0.7:
            gardees = []
            for i in chang:
                if i not in E_: continue
                moi = reps[i]["p"]; autre = haut if moi == bas else bas
                cm, ca = _ctr(moi, i), _ctr(autre, i)
                if cm is not None and ca is not None and float(np.dot(E_[i], cm) - np.dot(E_[i], ca)) >= VETO_EMPREINTE:
                    gardees.append(i)
            if gardees:
                chang = [i for i in chang if i not in gardees]
                if bavard: journal(f"    hauteur : {len(gardees)} réplique(s) laissée(s) à leur personnage (l'empreinte vocale dit nettement le contraire)")
    for i in chang:
        reps[i]["p"] = haut if reps[i]["p"] == bas else bas; reps[i]["_voix_corrigee"] = True; reps[i]["_hauteur_ok"] = True; confirmees.add(i)
        if bavard: journal(f"    voix corrigée par la hauteur : réplique {i} ({str(reps[i].get('t') or '')[:40]}) -> {reps[i]['p']}")
    if B is not None:
        B.note("casting voix", "contrôle par la hauteur de la voix (réplique par réplique)", True,
               f"{sk['_hauteurs_roles']} Hz : " + (f"{len(chang)} réplique(s) remise(s) sur la bonne voix (corrigé)" if chang else "toutes du bon côté"))
    return confirmees, len(chang)
