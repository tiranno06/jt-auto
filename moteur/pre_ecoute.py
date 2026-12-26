"""Pré-écoute la nuit (choix de l'auteur du 6 novembre 2026, option PRE_ECOUTE : 1 = activée, par défaut ; 0 = coupée).

Vers 2 h du matin (heure de Paris), le garde lance le workflow « Pré-écoute des sons TikTok » (pre_ecoute.yml). Il tire au hasard
quelques sons des profils (comme une vraie fabrication : jamais déjà utilisés, voix bien différentes d'abord) et fait TOUTE l'écoute
à l'avance : téléchargement, voix isolée, transcriptions, qui parle, image de l'original, mise en scène par l'IA. Le résultat est
rangé dans la release « sons-prets » (7 jours au plus). À l'heure du créneau, la fabrication prend le plus ancien son prêt et passe
tout de suite au dessin. Les sons ratés (aucune parole, trop longs, refusés) sont écartés la nuit, sans faire attendre personne.
Rien de prêt (option coupée, stock vide, son repris entre-temps) : la fabrication écoute elle-même un son, comme avant.
Nombre de sons préparés : STOCK_SONS (par défaut, autant que de créneaux TikTok dans la journée, 1 à 4).

Robot « réserve de sons » (choix de l'auteur du 22 novembre 2026) : le garde lance ce travail toutes les 2 heures (et plus seulement
la nuit, même sans vidéos automatiques) dès que la réserve n'est plus pleine : RESERVE_SONS sons prêts (6 par défaut, 1 à 10). Toutes
les fabrications, salves lancées à la main comprises, prennent dans la réserve et passent directement au dessin (~25 min gagnées).
Les sons à écouter sont pris dans le classement de l'éclaireur (profils_tiktok.eclairer) quand il est récent."""
import calendar, gzip, json, os, pickle, re, sys, tempfile, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dessin_partage as DP

TAG = "sons-prets"
AGE_MAX = 7 * 86400                                                        # (3 jours avant le 25 décembre 2026 : six sons réécoutés pour rien)


def actif():
    return (os.environ.get("PRE_ECOUTE") or "1").strip() != "0"


RESERVE = 6


def stock_voulu():
    """Taille de la réserve : RESERVE_SONS (1 à 10, 6 par défaut) ; l'ancien réglage STOCK_SONS compte encore s'il est plus grand."""
    n = RESERVE
    for k in ("RESERVE_SONS", "STOCK_SONS"):
        try:
            v = int(os.environ.get(k) or 0)
            if v > 0: n = v if k == "RESERVE_SONS" else max(n, v)
        except ValueError: pass
    return max(1, min(10, n))


def manque():
    """Nombre de sons à préparer pour remplir la réserve (vérification rapide, sans rien installer)."""
    if not actif(): return 0
    return max(0, stock_voulu() - len(stock()))


def _release():
    if DP.LOCAL: os.makedirs(DP.LOCAL, exist_ok=True); return {"id": 0}
    import urllib.error
    try: return DP._req("GET", f"{DP.API}/repos/{DP._depot()}/releases/tags/{TAG}")
    except urllib.error.HTTPError as e:
        if e.code != 404: raise
    return DP._req("POST", f"{DP.API}/repos/{DP._depot()}/releases", {"tag_name": TAG, "name": "Sons TikTok déjà écoutés (temporaire)", "prerelease": True,
                                                                   "body": "Sons écoutés la nuit (pré-écoute), pris par les fabrications de la journée. Vidé automatiquement."})


def _age(a):
    try: return time.time() - calendar.timegm(time.strptime(a["created_at"], "%Y-%m-%dT%H:%M:%SZ"))
    except (KeyError, ValueError): return 0


def _id(url):
    m = re.search(r"/video/(\d+)", str(url)); return m.group(1) if m else ""


# Version de l'écoute (casting des voix, hauteur, image…) : à augmenter à CHAQUE amélioration de l'écoute. Un son de la réserve écouté
# par une version plus ancienne est jeté et réécouté (audit du 24 novembre 2026 : la série du soir avait pris 8 sons écoutés AVANT les
# corrections de la veille, qui n'avaient donc presque servi à rien).
# (18 décembre, P4 : le 11 décembre la version n'avait pas été augmentée et la réserve a servi des écoutes d'avant la correction)
# -> la version est maintenant l'EMPREINTE des fichiers qui font l'écoute : tout changement de l'un d'eux jette les vieilles écoutes.
FICHIERS_ECOUTE = ("doublage.py", "equipe.py", "locuteurs.py", "attribution.py", "video_ia.py", "ecoute.py", "fiche_tournage.py",
                   "qui_parle_lasd.py", "visages.py", "regard.py", "personnes_vues.py", "ocr.py", "objets_vus.py", "gag_visuel.py",
                   "studio.py", "plans_parole.py", "verif_finale.py", "fil_unique.py", "portraits.py", "mots_justes.py", "ecoute_libre.py", "relecture.py")
# (25 décembre 2026, point 24) ceux qui passent EN DERNIER, sur une écoute déjà faite : quand eux seuls changent, le son n'est plus réécouté
# (~9 min chacun), il est remis à jour en quelques secondes au moment d'être pris (rafraichir). ECOUTE_LEGERE=0 : tout est réécouté, comme avant.
LEGERS = ("relecture.py", "fil_unique.py", "portraits.py", "verif_finale.py", "fiche_tournage.py", "gag_visuel.py", "studio.py")
SANS_ECOUTE = {"doublage.py": ("depuis_sketch", "piste_calee", "recouper")}  # fonctions qui ne servent pas à l'écoute


def _code(n):
    """Le code d'un fichier sans ses commentaires (en changer un ne jette plus la réserve), identique d'une version de Python à l'autre."""
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), n), encoding="utf-8") as f_: s = f_.read()
    except OSError: return n
    for nom in SANS_ECOUTE.get(n, ()): s = re.sub(rf"(?ms)^def {nom}\(.*?(?=^\S)", "", s)
    return "\n".join(l for l in (re.sub(r"(^|\s\s)\s*#.*$", "", l).rstrip() for l in s.split("\n")) if l)


def leger(): return os.environ.get("ECOUTE_LEGERE", "1") != "0"


def versions_legeres():
    import hashlib
    return {n: hashlib.sha1(_code(n).encode()).hexdigest()[:8] for n in LEGERS} if leger() else {}


def version_ecoute():
    import hashlib
    h = hashlib.sha1()
    for n in FICHIERS_ECOUTE:
        if not (leger() and n in LEGERS): h.update(_code(n).encode())
    return int(h.hexdigest()[:7], 16)


VERSION_ECOUTE = version_ecoute()


def version_ecart():
    """Un son écarté parce qu'on ne savait pas qui parle retente sa chance dès que N'IMPORTE quel fichier de l'écoute change."""
    import zlib
    return VERSION_ECOUTE ^ zlib.crc32(json.dumps(versions_legeres(), sort_keys=True).encode()) if leger() else VERSION_ECOUTE


def rafraichir(prep, avant, journal=print):
    """Son écouté avant un changement de LEGERS : qui parle (et portraits) repassent sur l'écoute déjà faite, la fiche de tournage est redemandée
    si elle a changé. Renvoie l'écoute à jour."""
    apres = versions_legeres(); change = {n for n in apres if (avant or {}).get(n) != apres[n]}
    if not change: return prep
    sk, audios, mots = prep; d = sk.get("doublage") or {}
    if change & {"fil_unique.py", "portraits.py", "verif_finale.py"} and os.path.exists(d.get("piste") or ""):
        import doublage, fil_unique, portraits
        mono = doublage._vers_mono(d["piste"], os.path.join(tempfile.mkdtemp(), "mono.wav"))
        roles = [(r.get("p"), r.get("t")) for r in sk.get("repliques") or []]
        fil_unique.appliquer(sk, d.get("video_origine") or "", mono, doublage.SR, journal=journal)
        if [(r.get("p"), r.get("t")) for r in sk["repliques"]] != roles:
            portraits.prendre(sk, d.get("video_origine") or "", journal); audios, mots = doublage.recouper(sk, mono); change.add("fiche_tournage.py")
    if change & {"relecture.py", "fil_unique.py"}:                         # textes relus sans réécouter (le passage seul est réécouté au besoin)
        import doublage
        son = os.path.join(tempfile.mkdtemp(), "mono.wav"); mono = doublage._vers_mono(d["piste"], son) if os.path.exists(d.get("piste") or "") else None
        n = __import__("relecture").appliquer(sk, (lambda a, b: [doublage.isolee(son, max(0.0, a - 0.2), b + 0.2)]) if mono is not None else None, journal=journal)
        if mono is not None: audios, mots = doublage.recouper(sk, mono)
        if n[1]: change.add("fiche_tournage.py")
    if change & {"fiche_tournage.py", "gag_visuel.py"}: sk.pop("_fiche", None)   # (refaite par la fabrication)
    journal(f"  son de la réserve remis à jour sans tout réécouter ({', '.join(sorted(change))})")
    return sk, audios, mots


def stock(rel=None):
    """Sons prêts : [{nom, id, asset, age}] (les plus anciens d'abord). Les trop vieux, et ceux d'une ancienne écoute, sont effacés."""
    rel = rel or _release(); out = []; fich = DP.fichiers(rel)
    for a in fich:
        m = re.match(r"^(p\d+_(\d+)(?:_v(\d+))?)_etat\.pkl\.gz$", a["name"])
        if not m: continue
        if _age(a) > AGE_MAX or int(m.group(3) or 0) != VERSION_ECOUTE:
            for b in fich:
                if b["name"].startswith(m.group(1) + "_"): DP.effacer(b)
            continue
        out.append(dict(nom=m.group(1), id=m.group(2), asset=a, age=_age(a)))
    return sorted(out, key=lambda x: -x["age"])


def _fichiers_de(x, racine):
    """Fichiers temporaires (son, vidéo d'origine…) cités dans l'écoute : à déposer avec elle."""
    out = set()
    if isinstance(x, str):
        if x.startswith(racine) and os.path.isfile(x): out.add(x)
    elif isinstance(x, dict):
        for v in x.values(): out |= _fichiers_de(v, racine)
    elif isinstance(x, (list, tuple)):
        for v in x: out |= _fichiers_de(v, racine)
    return out


def _etats():
    import doublage, video_ia, locuteurs
    return {"EVENEMENTS": list(doublage.EVENEMENTS), "SOURCE_MOTS": list(doublage.SOURCE_MOTS), "DERNIER": dict(video_ia.DERNIER),
            "ETAT": dict(locuteurs.ETAT)}


def _remettre(e):
    import doublage, video_ia, locuteurs
    doublage.EVENEMENTS[:] = e.get("EVENEMENTS") or []; doublage.SOURCE_MOTS[:] = e.get("SOURCE_MOTS") or [""]
    video_ia.DERNIER.clear(); video_ia.DERNIER.update(e.get("DERNIER") or {})
    locuteurs.ETAT.clear(); locuteurs.ETAT.update(e.get("ETAT") or {"ressemblance": None})


def deposer(url, prep, rel=None):
    """Range l'écoute d'un son (url, résultat de doublage.preparer) dans la release « sons-prets »."""
    rel = rel or _release(); nom = f"p{int(time.time())}_{_id(url) or '0'}_v{VERSION_ECOUTE}"; tmp = tempfile.mkdtemp()
    noms = {}
    for k, chemin in enumerate(sorted(_fichiers_de(prep, tempfile.gettempdir()))):
        n = f"{nom}_f{k}{os.path.splitext(chemin)[1]}"; DP.envoyer(rel, chemin, n); noms[chemin] = n
    with gzip.open(f"{tmp}/etat.pkl.gz", "wb") as f:
        pickle.dump({"url": url, "prep": prep, "etats": _etats(), "fichiers": noms, "date": time.time(), "legers": versions_legeres()}, f)
    DP.envoyer(rel, f"{tmp}/etat.pkl.gz", f"{nom}_etat.pkl.gz")
    return nom


def _remplacer(x, local):
    if isinstance(x, str) and x in local: return local[x]
    if isinstance(x, dict): return {k: _remplacer(v, local) for k, v in x.items()}
    if isinstance(x, list): return [_remplacer(v, local) for v in x]
    if isinstance(x, tuple): return tuple(_remplacer(v, local) for v in x)
    return x


def reserver(asset):
    """Retire l'asset du stock ; False s'il n'y était déjà plus (plusieurs vidéos fabriquées en même temps : un son pour une seule)."""
    if DP.LOCAL: DP.effacer(asset); return True
    try: DP._req("DELETE", asset["url"]); return True
    except Exception: return False


def prendre(historique, journal=print):
    """Le plus ancien son prêt jamais utilisé : (url, prep) avec ses fichiers téléchargés, ou None. Il est retiré du stock."""
    if not actif(): return None
    try:
        import profils_tiktok
        rel = _release(); deja = profils_tiktok.deja_utilisees(historique); fich = DP.fichiers(rel)
        for s in stock(rel):
            parts = [b for b in fich if b["name"].startswith(s["nom"] + "_")]
            if s["id"] in deja:                                            # repris entre-temps (lien collé à la main…) : écarté
                for b in parts: DP.effacer(b)
                continue
            tmp = tempfile.mkdtemp(); DP.telecharger(s["asset"], f"{tmp}/etat.pkl.gz")
            if not reserver(s["asset"]): continue                          # une autre fabrication (en même temps) l'a pris juste avant
            with gzip.open(f"{tmp}/etat.pkl.gz", "rb") as f: d = pickle.load(f)
            dispo = {b["name"]: b for b in parts}; local = {}
            for chemin, n in d["fichiers"].items():
                local[chemin] = os.path.join(tmp, n); DP.telecharger(dispo[n], local[chemin])
            for b in parts:
                if b["name"] != s["asset"]["name"]: DP.effacer(b)          # pris : fichiers retirés du stock
            _remettre(d.get("etats") or {})
            journal(f"Réserve de sons : son déjà écouté pris dans la réserve ({d['url']}) : on passe directement à la suite")
            prep = _remplacer(d["prep"], local)
            if leger():
                try: prep = rafraichir(prep, d.get("legers"), journal)
                except Exception as e: journal(f"  remise à jour impossible ({str(e)[:120]}) : écoute gardée telle quelle")
            return d["url"], prep
    except Exception as e: journal(f"Pré-écoute : stock illisible ({str(e)[:150]}) : écoute normale")
    return None


def preparer_mise_en_scene(sk, journal=print):
    """Audit du 18 décembre (P3) : la fiche de tournage (et les expressions des dessins animés) étaient demandées à Gemini au moment de
    fabriquer, quand 2 vidéos et la réserve tournent en même temps : « 429 trop de demandes » partout, fiche faite sans image (lieu
    faux, gag oublié). Elles sont maintenant faites ICI, dans la réserve, la nuit, un son à la fois ; la fabrication les reprend telles
    quelles (et ne les redemande que si Gemini n'avait pas pu regarder l'original). FICHE_RESERVE=0 pour couper."""
    if os.environ.get("FICHE_RESERVE", "1") == "0" or not isinstance(sk, dict): return
    D = sk.get("doublage") or {}
    try:
        import fiche_tournage, equipe as EQ
        if not sk.get("_fiche"):
            B_f = EQ.Bulletin(); B_f.lignes = sk.setdefault("equipe", [])
            if fiche_tournage.faire(sk, D.get("video_origine") or "", None, 22050, None, B_f): fiche_tournage.appliquer(sk)
            journal(f"  fiche de tournage préparée dans la réserve ({(sk.get('_fiche') or {}).get('source') or 'aucune'})")
    except Exception as e: journal(f"  fiche de tournage non préparée ({str(e)[:120]})")
    try:
        if not sk.get("_jeu_original") and not sk.get("_jeu_dessin"):
            j_ = __import__("jeu_dessin").extraire(D.get("video_origine") or "", sk.get("repliques") or [], journal=journal)
            if j_: sk["_jeu_dessin"] = j_
    except Exception as e: journal(f"  expressions du dessin animé non lues ({str(e)[:120]})")


def remplir(journal=print):
    """Travail de la nuit : complète le stock jusqu'à stock_voulu() sons prêts. Renvoie le nombre de sons ajoutés."""
    if not actif(): journal("Pré-écoute coupée (réglage PRE_ECOUTE=0)"); return 0
    import profils_tiktok, doublage, locuteurs
    try:                                                                   # crédits déjà connus (episodes/credits.json, dernière fabrication) :
        cr = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "episodes", "credits.json"), encoding="utf-8"))
        if cr.get("claude") in ("secours", "absent"): os.environ["CLAUDE_INDISPONIBLE"] = "1"   # plus d'essai Claude « crédit trop bas »
        if cr.get("elevenlabs") in ("epuise", "absent"): os.environ["ELEVENLABS"] = "0"         # à chaque son (registre du 23 novembre)
    except (OSError, ValueError, AttributeError): pass
    try: __import__("budget_modal").verifier(journal)                      # (22 décembre : la réserve dépensait sans regarder le plafond)
    except Exception as _e: __import__("pannes").avale(_e)
    hist = []
    try: hist = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "episodes", "historique.json"), encoding="utf-8"))
    except (OSError, ValueError): pass
    rel = _release(); deja = stock(rel); manque = stock_voulu() - len(deja)
    journal(f"Pré-écoute : {len(deja)} son(s) déjà prêt(s), {max(0, manque)} à préparer")
    if manque <= 0: return 0
    eviter = " ".join(filter(None, [os.environ.get("EVITER") or ""] + [s["id"] for s in deja]))
    os.environ["EVITER"] = eviter                                          # jamais deux fois le même son dans le stock
    seuil = float(os.environ.get("VOIX_DIFFERENTES") or 0.6); ajoutes, t0 = 0, time.time()
    for url in profils_tiktok.choisir(hist, journal=journal, essais=6 * manque):
        if ajoutes >= manque or time.time() - t0 > 100 * 60: break
        if _id(url) in os.environ["EVITER"].split(): continue
        locuteurs.ETAT["ressemblance"] = None
        doublage.TIRAGE[0] = True
        try: prep = doublage.preparer(url)
        except doublage.SonEcarte as e: journal(f"  {url} écarté : {e}"); profils_tiktok.marquer_ecarte(url, musique=True); continue
        except Exception as e: journal(f"  son de {url} écarté ({str(e)[:160]})"); continue
        r_ = locuteurs.ETAT.get("ressemblance")
        if doublage.trop_de_musique():
            profils_tiktok.marquer_ecarte(url, musique=True); journal(f"  musique de fond dans {url} : écarté (risque de son coupé par TikTok)"); continue
        flou = doublage.mal_compris(prep[0], r_, seuil)                    # (22 décembre, idée 8)
        if flou: journal(f"  {url} écarté : {flou}"); profils_tiktok.marquer_ecarte(url); continue
        preparer_mise_en_scene(prep[0], journal)                           # fiche de tournage écrite la nuit (18 décembre, P3)
        nom = deposer(url, prep, rel); ajoutes += 1
        os.environ["EVITER"] += " " + _id(url)
        journal(f"  ✅ son prêt : {url} ({nom})")
    return ajoutes


if __name__ == "__main__":
    if "--manque" in sys.argv:
        try: m = manque()
        except Exception as e: print(f"réserve illisible ({str(e)[:120]}) : on la remplit", file=sys.stderr); m = 1
        print(m); sys.exit(0)
    n = remplir()
    print(f"Pré-écoute finie : {n} son(s) ajouté(s) au stock", flush=True)
