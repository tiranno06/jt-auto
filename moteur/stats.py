"""Statistiques TikTok récupérées par le robot lui-même (pistes 4 et 15).

collecter() : lit la page publique de la chaîne (compte réglé dans la régie, variable TIKTOK_COMPTE, « petits.dramas » par
défaut) avec yt-dlp — vues, j'aime, commentaires, partages et date de chaque vidéo — sans clé ni connexion, puis rattache
chaque vidéo TikTok à la vidéo fabriquée correspondante (même début de légende) et enregistre episodes/stats.json.
Ensuite :
- pour_auteur() / pour_idees() : ce qui marche et ce qui ne marche pas sur la chaîne, donné à l'auteur (banque de chutes
  qui ont fait des vues, mécaniques à refaire, sujets à éviter) ;
- hashtags_gagnants() : hashtags des vidéos qui font le plus de vues ;
- meilleure_heure() : l'heure de publication qui fait le plus de vues (réglage « Heure : automatique »).
Usage : python moteur/stats.py   (workflow stats.yml, chaque jour)"""
import datetime, json, os, re, subprocess, sys, unicodedata

RACINE = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
FICHIER = os.path.join(RACINE, "episodes", "stats.json")
HIST = os.path.join(RACINE, "episodes", "historique.json")

def compte():
    return (os.environ.get("TIKTOK_COMPTE") or "").strip().lstrip("@")     # vide tant que le compte n'est pas réglé dans la régie

def _cle(t):
    t = unicodedata.normalize("NFKD", str(t or "").lower()).encode("ascii", "ignore").decode()
    return " ".join(re.findall(r"[a-z0-9]+", re.sub(r"#\w+", " ", t)))[:60]

def lire():
    try: return json.load(open(FICHIER, encoding="utf-8"))
    except (OSError, ValueError): return {}

def _info(v):
    return {"id": str(v.get("id", "")), "url": v.get("webpage_url") or v.get("url") or "", "description": v.get("description") or v.get("title") or "",
            "date": v.get("timestamp"), "vues": v.get("view_count") or 0, "likes": v.get("like_count") or 0,
            "commentaires": v.get("comment_count") or 0, "partages": v.get("repost_count") or 0, "duree": v.get("duration")}

def _videos_ytdlp(nom, limite=60):
    """Liste des vidéos de la chaîne (la page du profil donne souvent déjà les compteurs) ; sinon, vidéo par vidéo."""
    base = [sys.executable, "-m", "yt_dlp", "--ignore-errors", "--no-warnings", "--playlist-end", str(limite)]
    r = subprocess.run(base + ["--flat-playlist", "-J", f"https://www.tiktok.com/@{nom}"], capture_output=True, text=True, timeout=600)
    try: entrees = (json.loads(r.stdout or "{}") or {}).get("entries") or []
    except ValueError: entrees = []
    if entrees: print(f"Stats : {len(entrees)} vidéos listées ; champs : {sorted(entrees[0])[:25]}", flush=True)
    out = [_info(e) for e in entrees]
    manque = [v for v in out if not v["vues"] and v["url"]]
    for v in manque[:limite]:                                              # compteurs absents de la liste : page de la vidéo
        r2 = subprocess.run(base + ["--dump-json", "--skip-download", v["url"]], capture_output=True, text=True, timeout=120)
        try: v.update({k: x for k, x in _info(json.loads(r2.stdout.splitlines()[0])).items() if x})
        except (ValueError, IndexError): pass
    if not out:
        vide = "any videos" in (r.stderr or "") or not (r.stderr or "").strip() or r.stdout.strip() == "null"
        print(f"Stats @{nom} : " + ("aucune vidéo publiée pour l'instant (normal pour un compte neuf)." if vide
                                    else f"lecture impossible ({(r.stderr or '').strip()[-300:]})"), flush=True)
    return out

def abonnes(nom):
    """Nombre d'abonnés lu sur la page publique du compte (données intégrées à la page), ou None."""
    import urllib.request
    try:
        req = urllib.request.Request(f"https://www.tiktok.com/@{nom}", headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36",
            "Accept-Language": "fr-FR,fr;q=0.9"})
        page = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
        m = re.search(r'"followerCount"\s*:\s*(\d+)', page)
        return int(m.group(1)) if m else None
    except Exception as e:
        print(f"Stats : abonnés illisibles ({str(e)[:120]})", flush=True); return None

def _suivi_abonnes(nom, ancien):
    """Historique des abonnés (un relevé par lecture) : sert au compteur de nouveaux abonnés de l'appli."""
    serie_ = [x for x in (ancien.get("abonnes_hist") or []) if isinstance(x, dict)]
    n = abonnes(nom)
    if n is not None:
        serie_.append({"t": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="minutes"), "n": n})
        print(f"Stats @{nom} : {n} abonnés", flush=True)
    return {"abonnes": n if n is not None else ancien.get("abonnes"), "abonnes_hist": serie_[-24 * 45:]}   # ~45 jours de relevés horaires

def _suivi_vues(videos, ancien):
    """Total des vues à chaque relevé (audit du 17 novembre 2026, idée 29) : sert aux « vues gagnées cette semaine » du tableau
    de bord du site. ~45 jours de relevés horaires."""
    serie_ = [x for x in (ancien.get("vues_hist") or []) if isinstance(x, dict)]
    if videos: serie_.append({"t": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="minutes"), "n": int(sum(v.get("vues") or 0 for v in videos))})
    return {"vues_hist": serie_[-24 * 45:]}

def collecter():
    nom = compte()
    if not nom: print("Stats : compte TikTok non réglé (régie > Réglages > Statistiques TikTok).", flush=True); return False
    videos = _videos_ytdlp(nom)
    if not videos:
        os.makedirs(os.path.dirname(FICHIER), exist_ok=True)
        json.dump({"maj": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="minutes"), "compte": nom, "videos": [], **_suivi_abonnes(nom, lire())},
                  open(FICHIER, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        return False
    hist = json.load(open(HIST, encoding="utf-8")) if os.path.exists(HIST) else []
    par_cle = {}
    for h in hist:
        for src in (h.get("legende_publiee"), h.get("legende")):              # texte réellement publié d'abord
            k = _cle((src or "").split("\n")[0])
            if k: par_cle.setdefault(k[:40], h)
    lies = 0
    for v in videos:
        h = par_cle.get(_cle(v["description"])[:40])
        if h is None:                                                      # légende retouchée à la main : on tente le début
            k = _cle(v["description"])[:20]
            h = next((x for c, x in par_cle.items() if k and c.startswith(k)), None)
        if h is not None:
            v["fichier"] = h.get("fichier"); lies += 1
            h["vues"], h["likes"], h["commentaires"], h["partages"] = v["vues"], v["likes"], v["commentaires"], v["partages"]
            h["url_tiktok"] = v["url"]; h["publie"] = True
    retirees = []
    try: retirees, _ = __import__("retirees").noter(lire(), videos, hist)  # vidéo vue en ligne puis disparue (4 décembre)
    except Exception as e: print(f"Vidéos retirées : contrôle impossible ({e})", flush=True)
    os.makedirs(os.path.dirname(FICHIER), exist_ok=True)
    json.dump({"maj": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="minutes"), "compte": nom, "videos": videos, **_suivi_abonnes(nom, lire()), **_suivi_vues(videos, lire()),
               **({"retirees": retirees} if retirees else {})},
              open(FICHIER, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if hist: json.dump(hist, open(HIST, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    try: noter_courbes(videos)                                             # courbe des vues des 48 premières heures (idée 14)
    except Exception as e: print(f"Courbes des vues impossibles ({e})", flush=True)
    try:                                                                   # la recette du succès (idée 41) : episodes/recette.json
        r_ = __import__("recette").enregistrer(hist)
        print("Recette du succès : " + (", ".join(f"{x['critere']} {x['valeur']} ×{x['fois']}" for x in r_["plus"]) or "pas encore assez de vidéos"), flush=True)
    except Exception as e: print(f"Recette du succès impossible ({e})", flush=True)
    total = sum(v["vues"] for v in videos)
    print(f"Stats @{nom} : {len(videos)} vidéos, {total} vues au total, {lies} reliées aux vidéos du robot", flush=True)
    for v in sorted(videos, key=lambda x: -x["vues"])[:5]: print(f"  {v['vues']:>8} vues  {v['description'][:70]}", flush=True)
    return True

def _historique_note():
    hist = json.load(open(HIST, encoding="utf-8")) if os.path.exists(HIST) else []
    return [h for h in hist if isinstance(h.get("vues"), int)]

def _bilan(n_top=5, n_flop=3):
    h = _historique_note()
    if len(h) < 3: return [], []
    h = sorted(h, key=lambda x: -x["vues"]); return h[:n_top], h[-n_flop:] if len(h) > n_top else []

def pour_auteur():
    """Banque de ce qui marche : donnée à l'auteur à chaque sketch (vide tant qu'il n'y a pas assez de vidéos publiées)."""
    top, flop = _bilan()
    if not top: return ""
    def ligne(x): return f"  · {x['vues']} vues — « {x.get('titre', '')} » : {(x.get('accroche') or '')[:120]}"
    txt = ("CE QUI MARCHE SUR LA CHAÎNE (vues TikTok réelles, mises à jour chaque jour) :\n" + "\n".join(ligne(x) for x in top) +
           ("\nCE QUI NE MARCHE PAS :\n" + "\n".join(ligne(x) for x in flop) if flop else "") +
           "\nRefais les MÉCANIQUES, les thèmes et le type de chute des vidéos qui marchent (jamais les mêmes blagues) ; évite ce qui fait des flops.")
    tags = hashtags_gagnants()
    if tags: txt += "\nHashtags des vidéos qui marchent (à privilégier s'ils collent au sujet) : " + " ".join("#" + t for t in tags)
    return txt

def pour_idees():
    top, flop = _bilan(4, 2)
    if not top: return ""
    return ("Thèmes qui font des vues sur la chaîne : " + " ; ".join(x.get("titre", "") for x in top) +
            (". Thèmes qui ne marchent pas : " + " ; ".join(x.get("titre", "") for x in flop) if flop else "") + ". Inspire-toi des premiers.")

def hashtags_gagnants(n=6):
    poids = {}
    for v in lire().get("videos", []):
        if not v.get("fichier"): continue                                  # seulement NOS vidéos (reliées à l'historique)
        for t in re.findall(r"#(\w+)", v.get("description", "")): poids[t.lower()] = poids.get(t.lower(), 0) + v.get("vues", 0)
    return [t for t, p in sorted(poids.items(), key=lambda x: -x[1]) if p > 0][:n]

def meilleure_heure(defaut=17):
    """Heure de fabrication (Paris) qui fait sortir la vidéo à l'heure la plus regardée ; défaut tant qu'il y a moins de 8 vidéos."""
    from zoneinfo import ZoneInfo
    vids = [v for v in lire().get("videos", []) if v.get("date") and v.get("fichier")]
    if len(vids) < 8: return defaut
    par_h = {}
    for v in vids:
        h = datetime.datetime.fromtimestamp(v["date"], ZoneInfo("Europe/Paris")).hour; par_h.setdefault(h, []).append(v.get("vues", 0))
    bonnes = {h: sum(x) / len(x) for h, x in par_h.items() if len(x) >= 2}
    if not bonnes: return defaut
    return (max(bonnes, key=bonnes.get) - 1) % 24                         # la fabrication prend environ 30 min

def meilleure_heure_publication(defaut=18, jour=None, videos=None):
    """Heure de publication (Paris) où nos vidéos TikTok font le plus de vues en moyenne (au moins 2 vidéos à cette heure) ;
    défaut tant qu'il y a moins de 8 vidéos publiées. jour (0 = lundi … 6 = dimanche, idée 17 du 15 novembre) : l'heure qui marche
    CE jour-là quand on a assez de vidéos publiées ce jour (6 au moins, 2 par heure), sinon l'heure de toute la semaine."""
    from zoneinfo import ZoneInfo
    vids = [v for v in (videos if videos is not None else lire().get("videos", [])) if v.get("date")]
    if len(vids) < 8: return defaut
    def meilleure(liste):
        par_h = {}
        for v in liste:
            h = datetime.datetime.fromtimestamp(v["date"], ZoneInfo("Europe/Paris")).hour; par_h.setdefault(h, []).append(v.get("vues", 0))
        bonnes = {h: sum(x) / len(x) for h, x in par_h.items() if len(x) >= 2}
        return max(bonnes, key=bonnes.get) if bonnes else None
    g = meilleure(vids)
    if jour is not None:
        du_jour = [v for v in vids if datetime.datetime.fromtimestamp(v["date"], ZoneInfo("Europe/Paris")).weekday() == int(jour)]
        if len(du_jour) >= 6:
            j = meilleure(du_jour)
            if j is not None: return j
    return g if g is not None else defaut


def heures_par_jour(defaut=18):
    """{0..6: heure} pour le site (calendrier) : la meilleure heure de chaque jour de la semaine."""
    v = lire().get("videos", [])
    return {j: meilleure_heure_publication(defaut, j, v) for j in range(7)}


COURBES = os.path.join(os.path.dirname(FICHIER), "courbes.json")


def noter_courbes(videos, maintenant=None, fichier=None):
    """Courbe des vues des premières heures (idée 14 du 15 novembre) : à chaque relevé (toutes les heures), un point
    [heures depuis la publication, vues] pour chaque vidéo publiée il y a moins de 72 h ; gardé 45 jours (episodes/courbes.json)."""
    fichier = fichier or COURBES
    maintenant = maintenant or datetime.datetime.now(datetime.timezone.utc).timestamp()
    try: C = json.load(open(fichier, encoding="utf-8"))
    except (OSError, ValueError): C = {}
    for v in videos:
        if not v.get("date") or v.get("vues") is None: continue
        age = (maintenant - float(v["date"])) / 3600
        if not 0 <= age <= 72: continue
        k = v.get("fichier") or str(v.get("id"))
        e = C.setdefault(k, {"date": v["date"], "id": v.get("id"), "p": []})
        if not e["p"] or age - e["p"][-1][0] >= 0.5: e["p"].append([round(age, 1), int(v["vues"])])
    C = {k: e for k, e in C.items() if maintenant - float(e.get("date") or 0) < 45 * 86400}
    json.dump(C, open(fichier, "w", encoding="utf-8"), ensure_ascii=False)
    return C

def pseudos_libres(noms):
    """Vérifie si des pseudos TikTok sont déjà pris (une chaîne publique existe à cette adresse)."""
    for n in noms:
        n = n.strip().lstrip("@")
        if not n: continue
        try:
            r = subprocess.run([sys.executable, "-m", "yt_dlp", "--flat-playlist", "-J", "--playlist-end", "3", "--no-warnings", "--socket-timeout", "20",
                                f"https://www.tiktok.com/@{n}"], capture_output=True, text=True, timeout=120)
        except subprocess.TimeoutExpired:
            print(f"Pseudo @{n} : pas de réponse de TikTok (à vérifier à la main)", flush=True); continue
        try: d = json.loads(r.stdout or "{}") or {}
        except ValueError: d = {}
        if d.get("entries"): print(f"Pseudo @{n} : PRIS ({len(d['entries'])}+ vidéos publiques, ex. « {(d['entries'][0].get('description') or '')[:60]} »)")
        elif "doesn't exist" in (r.stderr or "").lower() or "not exist" in (r.stderr or "").lower() or "404" in (r.stderr or ""):
            print(f"Pseudo @{n} : probablement LIBRE (aucune chaîne à cette adresse)")
        else: print(f"Pseudo @{n} : aucune vidéo publique (libre, ou compte sans vidéo) — {(r.stderr or '').strip()[-120:]}")

if __name__ == "__main__":
    if os.environ.get("PSEUDOS"): pseudos_libres(os.environ["PSEUDOS"].split(",")); sys.exit(0)
    ok = collecter()
    print(pour_auteur() or "Pas encore assez de vidéos reliées pour en tirer des leçons.")
    print(f"Meilleure heure de fabrication : {meilleure_heure()} h")
    sys.exit(0)
