"""Nom unique de chaque vidéo (bug trouvé le 19 décembre 2026).

Le nom d'une vidéo est « AAAA-MM-JJ_HHhMM_emission » (heure de Paris, à la minute) ; le robot évitait les noms déjà dans
l'historique, mais deux fabrications EN PARALLÈLE (réglage « vidéos fabriquées en même temps », 2 par défaut) ne se voient pas :
« Oubli anniversaire » et « Généalogie absurde », refaites ensemble, ont toutes deux pris « 2026-12-19_14h18_emission » ; l'une a
écrasé l'autre (une seule ligne d'historique, le titre de l'une et la vidéo de l'autre).

Le nom est maintenant RÉSERVÉ auprès de GitHub avant d'être pris : une étiquette « nom-video/<nom> » est créée, ce qui est atomique
(la 2e fabrication qui tente le même nom reçoit « existe déjà » et prend « emission2 », « emission3 »…). Si GitHub ne répond pas
autrement (pas de jeton, essai sur la machine), le nom reçoit un numéro tiré du numéro de la fabrication (« emission37 ») : deux
fabrications en parallèle n'ont presque jamais le même. Les réservations de plus de 2 jours sont effacées au passage.
NOM_RESERVE=0 pour l'ancien fonctionnement."""
import datetime, json, os, subprocess


def _gh(*args):
    return subprocess.run(["gh", "api", *args], capture_output=True, text=True, timeout=30)


def _depot():
    return os.environ.get("GITHUB_REPOSITORY", "")


def reserver(nom):
    """True = nom réservé pour cette fabrication ; False = déjà pris ; None = réservation impossible."""
    depot, sha = _depot(), os.environ.get("GITHUB_SHA", "")
    if not depot or not sha or not os.environ.get("GH_TOKEN"): return None
    try:
        r = _gh("-X", "POST", f"repos/{depot}/git/refs", "-f", f"ref=refs/tags/nom-video/{nom}", "-f", f"sha={sha}")
    except Exception as e:
        __import__("pannes").avale(e); return None
    if r.returncode == 0: return True
    if "already exists" in (r.stdout + r.stderr) or "422" in r.stderr: return False
    return None


def nettoyer(jours=2):
    """Efface les réservations de plus de `jours` jours (leur nom commence par la date)."""
    depot = _depot()
    if not depot or not os.environ.get("GH_TOKEN"): return 0
    try:
        r = _gh(f"repos/{depot}/git/matching-refs/tags/nom-video/")
        refs = [x.get("ref", "") for x in json.loads(r.stdout or "[]")] if r.returncode == 0 else []
    except Exception as e:
        __import__("pannes").avale(e); return 0
    limite = (datetime.date.today() - datetime.timedelta(days=jours)).isoformat()
    n = 0
    for ref in refs:
        nom = ref.rsplit("/", 1)[-1]
        if nom[:10] < limite:
            try:
                if _gh("-X", "DELETE", f"repos/{depot}/git/{ref.replace('refs/', 'refs/', 1)}").returncode == 0: n += 1
            except Exception as e: __import__("pannes").avale(e)
    return n


def choisir(jour, heure, pris, reserver_=reserver):
    """Nom libre pour la vidéo (sans « sortie/ » ni « .mp4 »)."""
    def nom(n): return f"{jour}_{heure}_emission" + (str(n) if n > 1 else "")
    n = 1
    while nom(n) + ".mp4" in pris: n += 1
    if os.environ.get("NOM_RESERVE", "1") == "0": return nom(n)
    for _ in range(12):
        ok = reserver_(nom(n))
        if ok is True: return nom(n)
        if ok is None:                                                     # réservation impossible : numéro de la fabrication
            try: k = int(os.environ.get("GITHUB_RUN_ID") or 0) % 89 + 2
            except ValueError: k = 2
            while nom(max(n, k)) + ".mp4" in pris: k += 1
            return nom(max(n, k)) if os.environ.get("GITHUB_RUN_ID") else nom(n)
        n += 1                                                             # déjà réservé par une autre fabrication
        while nom(n) + ".mp4" in pris: n += 1
    return nom(n)
