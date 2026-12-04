"""Vidéos retirées de TikTok (idée reprise de buzz-insolite, choix de l'auteur du 4 décembre 2026).

À chaque relevé des statistiques (stats.yml, toutes les heures), la liste des vidéos du profil @petitsdramas est comparée à la
précédente : une vidéo vue en ligne puis DISPARUE alors que des vidéos plus anciennes sont toujours là (ce n'est donc pas une
lecture coupée) = retirée (par TikTok ou à la main). Elle est notée (episodes/stats.json "retirees", historique "retiree_le"),
le site affiche « 🚨 Retirée de TikTok » et le téléphone est prévenu une fois. RETIREES=0 pour couper."""
import os, sys, json, datetime

ICI = os.path.dirname(os.path.abspath(__file__))
NOUVELLES = os.path.join(ICI, "..", "sortie", "retirees_nouvelles.json")

def comparer(anciennes, nouvelles):
    """Vidéos d'avant absentes de la nouvelle liste ALORS QUE la nouvelle liste va plus loin dans le passé qu'elles.
    Lecture vide, ou bien plus courte qu'avant (moins de 80 %), = lecture ratée : rien n'est déclaré retiré."""
    if not nouvelles or not anciennes or len(nouvelles) < 0.8 * len(anciennes): return []
    ids = {str(v.get("id")) for v in nouvelles}
    plus_vieille = min((v.get("date") or 0) for v in nouvelles)
    return [v for v in anciennes if str(v.get("id")) not in ids and (v.get("date") or 0) > plus_vieille]

def noter(stats_avant, videos, hist, maintenant=None):
    """Renvoie (liste des retirées à garder dans stats.json, nouvelles retirées). Marque l'historique ("retiree_le")."""
    if str(os.environ.get("RETIREES") or "1").strip() == "0": return stats_avant.get("retirees") or [], []
    maintenant = maintenant or datetime.datetime.now(datetime.timezone.utc)
    deja = list(stats_avant.get("retirees") or []); connues = {str(r.get("id")) for r in deja}
    nouvelles = []
    for v in comparer(stats_avant.get("videos") or [], videos):
        if str(v.get("id")) in connues: continue
        r = {"id": str(v.get("id")), "url": v.get("url"), "description": (v.get("description") or "")[:200], "date": v.get("date"),
             "vues": v.get("vues"), "fichier": v.get("fichier"), "vue_le": maintenant.isoformat(timespec="minutes")}
        nouvelles.append(r); deja.append(r)
        for h in hist:
            if (r["fichier"] and h.get("fichier") == r["fichier"]) or (r["url"] and h.get("url_tiktok") == r["url"]):
                h["retiree_le"] = r["vue_le"][:10]
    if nouvelles:
        os.makedirs(os.path.dirname(NOUVELLES), exist_ok=True)
        json.dump(nouvelles, open(NOUVELLES, "w", encoding="utf-8"), ensure_ascii=False)
        for r in nouvelles: print(f"🚨 Vidéo retirée de TikTok : « {r['description'][:70]} » ({r['vues']} vues, {r['url']})", flush=True)
    return deja[-50:], nouvelles

def alerter():
    if not os.path.exists(NOUVELLES): print("Aucune vidéo retirée."); return
    sys.path.insert(0, ICI)
    import alerte
    for r in json.load(open(NOUVELLES, encoding="utf-8")):
        alerte.alerter("🚨 Vidéo retirée de TikTok", f"« {r['description'][:80]} » n'est plus sur @petitsdramas ({r.get('vues') or 0} vues). "
                       "Regarde dans l'appli TikTok (Boîte de réception → Notifications du système) si TikTok l'a supprimée.")

if __name__ == "__main__":
    alerter()
