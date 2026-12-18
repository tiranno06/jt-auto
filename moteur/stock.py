"""Alerte « bientôt plus rien à publier » (choix de l'auteur du 21 novembre 2026, idée 10) : le compteur « vidéos à publier » ne se
voyait que sur le site. Après chaque relevé des statistiques (stats.yml), si la publication automatique est activée et qu'il reste
2 jours de vidéos ou moins (cochées « À publier » pas encore publiées + déjà programmées, divisées par le nombre de vidéos par jour),
une notification part sur le téléphone, une fois par jour au plus (episodes/stock_alerte.json). STOCK_ALERTE=0 pour couper."""
import datetime, json, os, sys
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ICI)
ETAT = os.path.join(ICI, "..", "episodes", "stock_alerte.json")


def jours_restants(reglages, historique, maintenant):
    """(nombre de vidéos qui attendent, jours qu'elles couvrent)."""
    import publication_auto as P
    attente = P.file_attente(reglages.get("PUBLI_FILE"), historique)
    prog = [h for h in historique if h.get("publie") is True and h.get("programmee") and str(h["programmee"])[:16] > maintenant.strftime("%Y-%m-%dT%H:%M")]
    par_jour = max(1, len(P.creneaux(reglages, maintenant.weekday(), maintenant.date())))
    n = len(attente) + len(prog)
    return n, n / par_jour


def verifier(maintenant=None, reglages=None, historique=None, envoyer=None):
    """Renvoie le message envoyé (ou None)."""
    if os.environ.get("STOCK_ALERTE", "1") == "0": return None
    from zoneinfo import ZoneInfo
    maintenant = maintenant or datetime.datetime.now(ZoneInfo("Europe/Paris"))
    reglages = reglages if reglages is not None else {k: os.environ.get(k, "") for k in ("PUBLI_AUTO", "PUBLI_HEURE", "PUBLI_FILE", "PUBLI_HEURE_AUTO", "PUBLI_DEUX", "PUBLI_HEURE2", "PUBLI_FRANCO", "PUBLI_HEURE_FRANCO")}
    if str(reglages.get("PUBLI_AUTO") or "0").strip() != "1": return None
    if historique is None:
        try: historique = json.load(open(os.path.join(ICI, "..", "episodes", "historique.json"), encoding="utf-8"))
        except (OSError, ValueError): return None
    n, jours = jours_restants(reglages, historique, maintenant)
    if jours > 2: return None
    try: E = json.load(open(ETAT, encoding="utf-8"))
    except (OSError, ValueError): E = {}
    if E.get("date") == maintenant.date().isoformat(): return None         # une fois par jour au plus
    msg = (f"Plus aucune vidéo cochée « À publier » : la publication automatique s'arrête." if n == 0 else
           f"Il reste {n} vidéo(s) à publier, soit {jours:.1f} jour(s) : lancez une nouvelle salve et cochez-en d'autres.")
    (envoyer or (lambda t, m: __import__("alerte").alerter(t, m)))("📦 Bientôt plus rien à publier", msg)
    os.makedirs(os.path.dirname(ETAT), exist_ok=True)
    json.dump({"date": maintenant.date().isoformat(), "videos": n}, open(ETAT, "w", encoding="utf-8"))
    print(f"Stock : {msg}")
    return msg


# ------------------------------------------------------------------ fabrication réglée sur le stock (11 décembre, idée 7)
BAS, CIBLE, HAUT = 3, 6, 7                                                 # jours de vidéos : lancer sous 3, viser 6, ne plus fabriquer au-delà
                                                                           # de 7 (18 décembre, P16 : 27 jours d'avance = sons publiés un mois
                                                                           # plus tard, quand ils ne sont plus dans l'air)
LANCE = os.path.join(ICI, "..", "episodes", "stock_lance.json")


def pretes(historique, file_, maintenant):
    """Vidéos TikTok faites, pas encore cochées ni publiées, assez sûres pour être cochées (confiance ≥ 70, pas d'essai, 20 jours
    au plus) : elles comptent dans le stock (l'auteur les coche au fil de l'eau)."""
    lim = (maintenant - datetime.timedelta(days=20)).strftime("%Y-%m-%d")
    return [h for h in historique if h.get("filiere") == "tiktok" and h.get("fichier") and h["fichier"] not in file_
            and not h.get("essai") and not h.get("recalee") and h.get("publie") is None and (h.get("confiance") or 0) >= 70
            and str(h.get("fichier"))[:10] >= lim]


def jours_stock(reglages, historique, maintenant):
    """(vidéos, jours) en comptant les cochées, les programmées ET les prêtes à cocher."""
    import publication_auto as P
    file_ = P.file_attente(reglages.get("PUBLI_FILE"), historique)
    n, _ = jours_restants(reglages, historique, maintenant)
    par_jour = max(1, len(P.creneaux(reglages, maintenant.weekday(), maintenant.date())))
    n += len(pretes(historique, file_, maintenant))
    return n, n / par_jour, par_jour


def actif_pilote(reglages):
    return (os.environ.get("AUTO_STOCK") or "1").strip() != "0" and str(reglages.get("PUBLI_AUTO") or "0").strip() == "1"


def plein(maintenant=None, reglages=None, historique=None):
    """Stock de plus de HAUT jours : le créneau TikTok automatique du garde ne fabrique pas (crédits et quota de Gemini gardés)."""
    from zoneinfo import ZoneInfo
    maintenant = maintenant or datetime.datetime.now(ZoneInfo("Europe/Paris"))
    reglages = reglages if reglages is not None else _reglages()
    if not actif_pilote(reglages): return False
    if historique is None:
        try: historique = json.load(open(os.path.join(ICI, "..", "episodes", "historique.json"), encoding="utf-8"))
        except (OSError, ValueError): return False
    n, j, _ = jours_stock(reglages, historique, maintenant)
    return j > HAUT


def _reglages():
    return {k: os.environ.get(k, "") for k in ("PUBLI_AUTO", "PUBLI_HEURE", "PUBLI_FILE", "PUBLI_NON", "PUBLI_HEURE_AUTO", "PUBLI_DEUX",
                                               "PUBLI_HEURE2", "PUBLI_FRANCO", "PUBLI_HEURE_FRANCO")}


def piloter(maintenant=None, reglages=None, historique=None, lancer=None, en_cours=None):
    """Moins de BAS jours de vidéos (cochées + programmées + prêtes) : une série est lancée pour revenir à CIBLE jours (1 à 5 vidéos),
    une fois par jour au plus, jamais si une fabrication tourne déjà. AUTO_STOCK=0 pour couper. Renvoie le nombre de vidéos lancées."""
    from zoneinfo import ZoneInfo
    maintenant = maintenant or datetime.datetime.now(ZoneInfo("Europe/Paris"))
    reglages = reglages if reglages is not None else _reglages()
    if not actif_pilote(reglages): return 0
    if historique is None:
        try: historique = json.load(open(os.path.join(ICI, "..", "episodes", "historique.json"), encoding="utf-8"))
        except (OSError, ValueError): return 0
    n, j, par_jour = jours_stock(reglages, historique, maintenant)
    if j >= BAS: print(f"Stock : {n} vidéo(s), {j:.1f} jour(s) : pas de fabrication à lancer"); return 0
    try: E = json.load(open(LANCE, encoding="utf-8"))
    except (OSError, ValueError): E = {}
    if E.get("date") == maintenant.date().isoformat(): return 0
    occupe = en_cours() if en_cours else _fabrication_en_cours()
    if occupe: print("Stock bas mais une fabrication tourne déjà : rien de plus"); return 0
    k = max(1, min(5, int(-(-(CIBLE - j) * par_jour // 1))))
    ok = (lancer or _lancer)(k)
    if ok:
        os.makedirs(os.path.dirname(LANCE), exist_ok=True)
        json.dump({"date": maintenant.date().isoformat(), "videos": k, "stock_jours": round(j, 1)}, open(LANCE, "w", encoding="utf-8"))
        print(f"Stock bas ({n} vidéo(s), {j:.1f} jour(s)) : {k} vidéo(s) lancée(s) à la chaîne")
    return k if ok else 0


def _fabrication_en_cours():
    import subprocess
    r = subprocess.run(["gh", "api", f"repos/{os.environ.get('GITHUB_REPOSITORY', 'tiranno06/jt-auto')}/actions/workflows/emission.yml/runs?per_page=10",
                        "-q", '[.workflow_runs[]|select(.status!="completed")]|length'], capture_output=True, text=True)
    try: return int(r.stdout.strip() or 0) > 0
    except ValueError: return True                                         # (doute : on ne lance rien)


def _lancer(k):
    import subprocess
    r = subprocess.run(["gh", "workflow", "run", "emission.yml", "-f", "filiere=tiktok", "-f", f"chaine=1/{k}"], capture_output=True, text=True)
    if r.returncode: print(f"lancement impossible ({r.stderr[:150]})")
    return r.returncode == 0


if __name__ == "__main__":
    if "--plein" in sys.argv:                                              # garde : code 0 = stock plein, ne pas fabriquer
        try: sys.exit(0 if plein() else 1)
        except Exception as e: print(f"stock illisible ({str(e)[:120]})"); sys.exit(1)
    try: verifier()
    except Exception as e: print(f"alerte du stock impossible ({str(e)[:150]})")
    if "--piloter" in sys.argv:
        try: piloter()
        except Exception as e: print(f"pilotage du stock impossible ({str(e)[:150]})")
