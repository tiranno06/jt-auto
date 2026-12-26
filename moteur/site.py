"""Site de pilotage (GitHub Pages, appli installable) en 4 onglets :
- Accueil : un seul bouton « Créer une vidéo » (lien TikTok, mon texte ou idée automatique ; court ou long),
  le suivi de la fabrication en cours et les 3 dernières vidéos ;
- Vidéos : une seule liste filtrable, avec publication (workflow publier.yml via Buffer), partage manuel, refaire, supprimer ;
- Statistiques : la chaîne, vidéos les plus vues, dépenses du mois, alertes ;
- Réglages : groupes repliables (crédits et outils, publication, style, écriture, avancé).
Les boutons du robot utilisent un jeton GitHub personnel, saisi une fois et gardé uniquement dans le navigateur.
Usage : python moteur/site.py  (dans le workflow, après la publication)"""
import html, json, os, shutil, subprocess

RACINE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SITE = os.path.join(RACINE, "site")
NB = int(os.environ.get("SITE_NB_VIDEOS", "15"))          # vidéos gardées par catégorie
PLEINES = int(os.environ.get("SITE_PLEINES", "6"))                                                # les plus récentes en pleine qualité (partage manuel), les autres allégées
PLAFOND_PLEINES = 650e6                                    # GitHub Pages refuse au-delà de 1 Go : on reste toujours bien en dessous
PLAFOND_SITE = 930e6
CACHE_WEB = os.path.join(RACINE, ".cache_site")            # versions allégées gardées d'une mise à jour à l'autre (cache du workflow)

def recuperer(e, dest):
    """Copie la vidéo depuis sortie/ ou la télécharge depuis la Release du mois."""
    local = os.path.join(RACINE, "sortie", e["fichier"])
    if os.path.exists(local): shutil.copy(local, dest); return True
    r = subprocess.run(["gh", "release", "download", e.get("tag") or f"emissions-{e['fichier'][:7]}", "-p", e["fichier"], "-D", os.path.dirname(dest), "--clobber"],
                       capture_output=True, text=True)
    if r.returncode: print(f"  vidéo introuvable {e['fichier']} : {r.stderr.strip()[:200]}")
    return os.path.exists(dest)

def allegee(e, dest):
    """Version légère pour regarder dans l'appli (720p, 30 images/s, ~5 Mo) : la vidéo pleine qualité reste dans les Releases
    (c'est elle qui est publiée). Gardée en cache d'une mise à jour du site à l'autre."""
    import tempfile
    os.makedirs(CACHE_WEB, exist_ok=True); c = os.path.join(CACHE_WEB, e["fichier"])
    if os.path.exists(c) and os.path.getsize(c) > 40e6: os.remove(c)        # un original rangé là par erreur : on refait la version légère
    if not os.path.exists(c):
        brut = os.path.join(tempfile.mkdtemp(), e["fichier"])               # téléchargé sous son vrai nom, hors du cache
        if not recuperer(e, brut): print(f"  {e['fichier']} : original introuvable"); return False
        r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", brut, "-vf", "scale=720:-2,fps=30", "-c:v", "libx264", "-preset", "veryfast",
                            "-crf", "27", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", c + ".tmp.mp4"], capture_output=True, text=True)
        if r.returncode == 0: os.replace(c + ".tmp.mp4", c)
        else: print(f"  version légère impossible pour {e['fichier']} : {r.stderr.strip()[:160]}")
        shutil.rmtree(os.path.dirname(brut), ignore_errors=True)
        if r.returncode: return False
    shutil.copy(c, dest); return True

def affiche(video, image, t=4.0):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", video, "-frames:v", "1",
                    "-vf", "scale=360:-2", "-q:v", "4", image])

def origine(e):
    """D'où vient la vidéo : « tiktok » (rejouée sur le son d'une vidéo TikTok), « texte » (idée ou script tapé) ou « auto »."""
    theme = str(e.get("theme") or "")
    if e.get("filiere") == "tiktok" or e.get("source_audio") or theme.startswith(("Bande son", "TIKTOK::")): return "tiktok"
    manuelle = e.get("manuel") or theme or str(e.get("decision") or "").startswith("vidéo manuelle")
    return "texte" if manuelle else "auto"

def repliques_de(e):
    """Répliques d'une vidéo TikTok (personnage, texte) pour « Corriger qui parle » : lues dans le sketch gardé de la vidéo."""
    if origine(e) != "tiktok": return []
    f = os.path.join(RACINE, "episodes", "sketchs", os.path.splitext(e["fichier"])[0] + ".json")
    try: sk = json.load(open(f, encoding="utf-8"))
    except (OSError, ValueError): return []
    return [[str(r.get("p", "")), str(r.get("t", ""))[:110]] for r in (sk.get("repliques") or [])][:60]


DEPOT = os.environ.get("GITHUB_REPOSITORY", "")


def fiche(e):
    """Ce que l'appli sait d'une vidéo."""
    return dict(titre=e.get("titre", ""), date=e.get("date", ""), fichier=e["fichier"], origine=origine(e), tag=e.get("tag"),
                essai=bool(e.get("essai")) or str(e.get("titre", "")).startswith("👀 Aperçu"),
                legende=e.get("legende", ""), publie=e.get("publie"), vues=e.get("vues"),
                format=e.get("format", ""), manuel=bool(e.get("manuel")), avis=e.get("avis", 0), note=e.get("note"), note_auteur=e.get("note_auteur"),
                programmee=e.get("programmee"), couts=e.get("couts") or {}, duree=e.get("duree"), a_verifier=e.get("a_verifier") or [],
                likes=e.get("likes"), commentaires=e.get("commentaires"), partages=e.get("partages"),
                voix_secours=("piper" in str(e.get("voix", "")).lower()),
                source=e.get("source_audio") or "", reps=repliques_de(e), confiance=e.get("confiance"), commentaire=e.get("commentaire") or "",
                remplace=e.get("remplace"), controles_sautes=e.get("controles_sautes") or [], publier_auto=bool(e.get("publier_auto")),
                rejoue_de=e.get("rejoue_de"), retiree_le=e.get("retiree_le"), envoi_rate=e.get("envoi_rate"), musique=e.get("musique"), incertaines=e.get("incertaines"), jury_axes=e.get("jury_axes"),
                buffer_post=e.get("buffer_post"), url_tiktok=e.get("url_tiktok"),   # publiée par le robot ou à la main (essai « son officiel »)
                lien_tiktok=e.get("lien_tiktok"))   # (vidéo refaite : place « À publier » reprise)


def construire():
    hist = json.load(open(os.path.join(RACINE, "episodes", "historique.json"), encoding="utf-8")) \
        if os.path.exists(os.path.join(RACINE, "episodes", "historique.json")) else []
    shutil.rmtree(SITE, ignore_errors=True); os.makedirs(os.path.join(SITE, "videos"))
    liste = []
    comptes = {}; total = 0; pleines = 0
    for e in reversed([h for h in hist if h.get("fichier")]):
        cat = "tiktok" if origine(e) == "tiktok" else "manuel" if e.get("manuel") else "court" if e.get("format") == "mini" else "long"
        if comptes.get(cat, 0) >= NB: continue                             # jusqu'à NB vidéos par onglet
        dest = os.path.join(SITE, "videos", e["fichier"])
        extra = {}
        if e.get("web") and DEPOT:                                         # lue depuis les archives (version légère + couverture faites par
            rel = f"https://github.com/{DEPOT}/releases/download/{e.get('tag') or 'emissions-' + e['fichier'][:7]}/"   # le robot) : rien à recalculer
            extra = dict(src=rel + e["fichier"].replace(".mp4", "_web.mp4"), poster_url=rel + e["fichier"].replace(".mp4", ".jpg"))
            if pleines < PLEINES and recuperer(e, dest) and total + os.path.getsize(dest) <= PLAFOND_PLEINES:   # copie pour le partage manuel
                total += os.path.getsize(dest); pleines += 1; extra["plein"] = "videos/" + e["fichier"]
            elif os.path.exists(dest): os.remove(dest)
            comptes[cat] = comptes.get(cat, 0) + 1
            liste.append(dict(fiche(e), poster="", **extra)); continue
        ok = False
        if pleines < PLEINES and recuperer(e, dest):                       # les plus récentes : pleine qualité (si le poids le permet)
            if total + os.path.getsize(dest) <= PLAFOND_PLEINES: ok = True; pleines += 1
            else: os.remove(dest)
        if not ok: ok = allegee(e, dest)
        if not ok: continue
        if total + os.path.getsize(dest) > PLAFOND_SITE:                   # jamais au-delà de la limite de GitHub Pages : la vidéo reste
            os.remove(dest); print(f"  {e['fichier']} : site plein, lue depuis les Releases"); continue   # visible (lue depuis les Releases)
        total += os.path.getsize(dest); comptes[cat] = comptes.get(cat, 0) + 1
        poster = e["fichier"].replace(".mp4", ".jpg"); affiche(dest, os.path.join(SITE, "videos", poster), (e.get("couverture_ms") or 4000) / 1000)
        liste.append(dict(fiche(e), poster=poster))
    faites = [h for h in hist if h.get("fichier")]
    vraies = [e for e in faites if not e.get("betisier")]                  # le bêtisier n'utilise aucun outil : il ne compte pas
    derniere = vraies[-1] if vraies else {}                                # voyants des outils payants : d'après la dernière vidéo
    outils = {"outils": derniere.get("outils") if isinstance(derniere.get("outils"), dict) else None,
              "date": derniere.get("date", ""), "titre": derniere.get("titre", "")}
    import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import marque
    nom = marque.NOM                                                       # nom de la chaîne
    conf = {"depot": os.environ.get("GITHUB_REPOSITORY", ""), "branche": os.environ.get("GITHUB_REF_NAME") or "main"}
    try:
        import profils_tiktok; conf["profils_connus"] = profils_tiktok.connus()   # liste de départ de l'onglet TikTok
        conf["heure_stats"] = __import__("stats").meilleure_heure_publication()   # heure de publication conseillée par les vues
        conf["heures_jours"] = __import__("stats").heures_par_jour(conf["heure_stats"])   # idée 17 : la meilleure heure de chaque jour
        conf["abos_morts"] = sorted(__import__("alerte").morts())         # appareils qui ne reçoivent plus les alertes (empreintes)
    except Exception: conf["profils_connus"] = []
    try: st = json.load(open(os.path.join(RACINE, "episodes", "stats.json"), encoding="utf-8"))
    except (OSError, ValueError): st = {}
    try: alertes = json.load(open(os.path.join(RACINE, "episodes", "alertes.json"), encoding="utf-8"))[-15:]
    except (OSError, ValueError): alertes = []
    resume = {"compte": st.get("compte", ""), "maj": st.get("maj", ""), "videos": len(st.get("videos", [])),
              "vues": sum(v.get("vues", 0) for v in st.get("videos", [])), "liees": sum(1 for v in st.get("videos", []) if v.get("fichier")),
              "abonnes": st.get("abonnes"), "abonnes_hist": (st.get("abonnes_hist") or [])[-24 * 8:], "vues_hist": (st.get("vues_hist") or [])[-24 * 8:]}
    import hashlib
    version = hashlib.sha1((PAGE + SW).encode()).hexdigest()[:12]          # change seulement quand le code de l'appli change
    open(os.path.join(SITE, "version.txt"), "w").write(version + "\n")
    page = (PAGE.replace("__VERSION__", version).replace("__NOM__", html.escape(nom)).replace("__CONF__", json.dumps(conf)).replace("__STATS__", json.dumps(resume, ensure_ascii=False))
            .replace("__OUTILS__", json.dumps(outils, ensure_ascii=False).replace("</", "<\\/"))
            .replace("__ALERTES__", json.dumps(alertes, ensure_ascii=False).replace("</", "<\\/"))
            .replace("__DATA__", json.dumps(liste, ensure_ascii=False).replace("</", "<\\/")))
    open(os.path.join(SITE, "index.html"), "w", encoding="utf-8").write(page)
    open(os.path.join(SITE, "derniere.txt"), "w").write((liste[0]["fichier"] if liste else "") + "\n")   # contrôle après mise en ligne
    print(f"Site : {total / 1e6:.0f} Mo de vidéos ({pleines} en pleine qualité)")
    open(os.path.join(SITE, ".nojekyll"), "w").close()
    application(nom)
    print(f"Site : {len(liste)} vidéos")

# ------------------------------------------------------------------ application installable (PWA)
def icone(taille, marge=0.0):
    """Icône de l'appli = logo de la chaîne (deux personnages croquis en plein petit drame, fond jaune à rayons)."""
    import marque
    return marque.logo(taille, marge=marge)

def application(nom):
    for g, f in (("500", "Poppins-Medium.ttf"), ("700", "Poppins-Bold.ttf")):          # police servie par le site lui-même (plus rapide)
        shutil.copy(os.path.join(RACINE, "polices", f), os.path.join(SITE, f"poppins-{g}.ttf"))
    for t in (192, 512):
        icone(t).save(os.path.join(SITE, f"logo-{t}.png"))
        icone(t, marge=0.1).save(os.path.join(SITE, f"logo-{t}-maskable.png"))
    icone(180).save(os.path.join(SITE, "logo-apple.png"))
    manifeste = {"name": f"{nom} — régie", "short_name": nom, "lang": "fr", "start_url": "./", "scope": "./", "id": "./?petits-dramas",
                 "display": "standalone", "orientation": "portrait", "background_color": "#0e0f17", "theme_color": "#ffd028",
                 "description": "Vérifier et publier les vidéos Petits.Dramas sur TikTok.",
                 # idée 1 : dans l'appli TikTok, « Partager » → Petits.Dramas : le lien arrive dans l'onglet TikTok, prêt à fabriquer
                 "share_target": {"action": "./?partage=1", "method": "GET", "params": {"title": "titre", "text": "texte", "url": "lien"}},
                 # raccourcis (appui long sur l'icône de l'appli, Android surtout) : lancer une vidéo, une chaîne, voir ses vidéos
                 "shortcuts": [{"name": "🎲 Son au hasard", "short_name": "Son au hasard", "url": "./?raccourci=hasard", "icons": [{"src": "logo-192.png", "sizes": "192x192"}]},
                               {"name": "🎲 Lancer 3 vidéos", "short_name": "3 vidéos", "url": "./?raccourci=chaine3", "icons": [{"src": "logo-192.png", "sizes": "192x192"}]},
                               {"name": "🎬 Mes vidéos TikTok", "short_name": "Mes vidéos", "url": "./?raccourci=mes", "icons": [{"src": "logo-192.png", "sizes": "192x192"}]}],
                 "icons": [{"src": f"logo-{t}.png", "sizes": f"{t}x{t}", "type": "image/png", "purpose": "any"} for t in (192, 512)] +
                          [{"src": f"logo-{t}-maskable.png", "sizes": f"{t}x{t}", "type": "image/png", "purpose": "maskable"} for t in (192, 512)]}
    json.dump(manifeste, open(os.path.join(SITE, "manifest.webmanifest"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(os.path.join(SITE, "sw.js"), "w").write(SW)

# Service worker : l'appli s'ouvre même hors connexion (dernière version de la page), sans jamais mettre en cache
# les vidéos (trop lourdes) ni les appels à GitHub.
SW = r"""const CACHE = "regie-v33";
const COQUILLE = ["./", "manifest.webmanifest", "logo-192.png", "logo-512.png", "poppins-500.ttf", "poppins-700.ttf"];
self.addEventListener("install", e => { e.waitUntil(caches.open(CACHE).then(c => c.addAll(COQUILLE))); self.skipWaiting(); });
self.addEventListener("activate", e => { e.waitUntil(caches.keys().then(k => Promise.all(k.filter(x => x !== CACHE).map(x => caches.delete(x))))); self.clients.claim(); });
const garder = (req, r) => { if (r && r.ok) { const c = r.clone(); caches.open(CACHE).then(x => x.put(req, c)); } return r; };
self.addEventListener("push", e => {
  let d = {}; try { d = e.data.json(); } catch (_) { d = { titre: "Petits.Dramas", texte: e.data ? e.data.text() : "" }; }
  e.waitUntil(self.registration.showNotification(d.titre || "Petits.Dramas", { body: d.texte || "", icon: "logo-192.png", badge: "logo-192.png", data: { lien: d.lien || "./" } }));
});
self.addEventListener("notificationclick", e => {
  e.notification.close();
  e.waitUntil(self.clients.matchAll({ type: "window" }).then(l => l.length ? l[0].focus() : self.clients.openWindow(e.notification.data.lien || "./")));
});
self.addEventListener("fetch", e => {
  const u = new URL(e.request.url);
  if (e.request.method !== "GET" || u.origin !== location.origin || /\.(mp4|json|txt)$/.test(u.pathname)) return;
  if (e.request.mode === "navigate" || u.pathname.endsWith("/") || u.pathname.endsWith(".html")) {
        // ouverture instantanée : la copie gardée tout de suite, la version en ligne rangée pour la fois suivante (l'appli signale une
    // nouvelle version et se recharge proprement) ; sans copie : le réseau
    const reseau = fetch(e.request, { cache: "no-store" }).then(r => garder(e.request, r));
    e.respondWith(caches.match(e.request).then(r => r || caches.match("./")).then(r => r || reseau).catch(() => reseau));
    e.waitUntil(reseau.catch(() => null));
    return;
  }
  // images, polices, icônes : copie gardée tout de suite, mise à jour en arrière-plan
  e.respondWith(caches.match(e.request).then(c => { const f = fetch(e.request).then(r => garder(e.request, r)).catch(() => c); return c || f; }));
});
"""

PAGE = r"""<!doctype html>
<html lang="fr"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="robots" content="noindex">
<meta name="theme-color" content="#0e0f17"><meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-capable" content="yes">
<link rel="manifest" href="manifest.webmanifest"><link rel="icon" href="logo-192.png"><link rel="apple-touch-icon" href="logo-apple.png">
<title>__NOM__ — régie</title><meta name="apple-mobile-web-app-title" content="__NOM__">
<link rel="preload" href="poppins-700.ttf" as="font" type="font/ttf" crossorigin>
<style>
@font-face{font-family:Poppins;font-weight:500;font-display:swap;src:url(poppins-500.ttf) format("truetype")}
@font-face{font-family:Poppins;font-weight:700;font-display:swap;src:url(poppins-700.ttf) format("truetype")}
:root{--bg:#0e0f17;--carte:#181a26;--ligne:#2a2d3d;--texte:#f2f2f6;--doux:#9a9db0;--jaune:#ffd628;--rouge:#e3203a;--vert:#2fbf71;--orange:#ff9f1a;--bleu:#5aa9ff}
*{box-sizing:border-box}html,body{margin:0;background:var(--bg);color:var(--texte);font-family:Poppins,system-ui,sans-serif;overflow-x:hidden}
header{padding:18px 16px 2px;text-align:center}
h1{margin:0;font-size:22px;color:var(--jaune);letter-spacing:.5px;text-shadow:0 2px 0 var(--rouge)}
.sous{color:var(--doux);font-size:13px;margin-top:4px}
main{max-width:560px;margin:0 auto;padding:8px 16px 80px}
.panneau{background:var(--carte);border:2px solid var(--ligne);border-radius:16px;padding:14px;margin:12px 0}
.auto{display:flex;align-items:center;gap:12px;margin:12px 0}
.auto .txt{flex:1;min-width:0}.auto b{display:block;font-size:15px}.auto small{color:var(--doux);font-size:12px;line-height:1.4;display:block}
.inter{position:relative;width:62px;height:34px;flex:none;border-radius:999px;background:#3a3d50;border:0;cursor:pointer;transition:background .2s}
.inter::after{content:"";position:absolute;top:4px;left:4px;width:26px;height:26px;border-radius:50%;background:#fff;transition:left .2s}
.inter.on{background:var(--vert)}.inter.on::after{left:32px}.inter:disabled{opacity:.45;cursor:wait}
details{margin-top:10px;font-size:13px;color:var(--doux)}summary{cursor:pointer;color:var(--bleu)}
.jeton{display:flex;gap:8px;margin-top:8px}
input,textarea{flex:1;min-width:0;font:inherit;font-size:15px;padding:11px;border-radius:10px;border:1px solid var(--ligne);background:#0e0f17;color:var(--texte)}
.carte{position:relative;display:flex;gap:12px;background:var(--carte);border:2px solid var(--ligne);border-radius:16px;padding:10px;margin:10px 0;cursor:pointer;transition:border-color .15s,transform .1s}
.carte:active{transform:scale(.99)}.carte.choisie{border-color:var(--jaune)}
.croix{position:absolute;top:8px;right:8px;width:34px;height:34px;border-radius:50%;border:none;background:rgba(0,0,0,.35);color:#fff;font-size:18px;line-height:34px;cursor:pointer;padding:0}
.croix:hover{background:#d33}.carte.supprimee{opacity:.35;pointer-events:none}
.apub{margin-top:8px;display:inline-flex;align-items:center;gap:6px;padding:7px 12px;border-radius:999px;border:2px solid var(--ligne);background:transparent;color:inherit;font-size:14px;font-weight:700;cursor:pointer;max-width:100%}
.apub.on{background:var(--jaune);border-color:var(--jaune);color:#111}
.filtresTk{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:10px}.filtresTk input,.filtresTk select{flex:1 1 140px;min-width:0;padding:8px;border-radius:10px;border:1px solid var(--ligne);background:transparent;color:inherit;font-size:14px}
.filtresTk select option{color:#111}.conf{display:inline-block;margin-top:6px;padding:2px 9px;border-radius:999px;font-size:13px;font-weight:700}
.conf.v{background:#d3f9d8;color:#2b8a3e}.conf.o{background:#fff3bf;color:#e67700}.conf.r{background:#ffe3e3;color:#c92a2a}
.cal{display:flex;align-items:center;gap:8px;padding:8px;border:1px solid var(--ligne);border-radius:12px;margin:6px 0;background:transparent}
.cal.glisse{opacity:.5}.cal .j{flex:none;width:92px;font-weight:700;font-size:13px}.cal .t{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:14px}
.cal button{flex:none;padding:4px 9px;border-radius:8px;border:1px solid var(--ligne);background:transparent;color:inherit;cursor:pointer}
.quotaIA{margin:10px 0;font-size:14px;line-height:1.5}.quotaIA:empty{display:none}.quotaIA .t{font-weight:700;margin-bottom:4px}
.quotaIA>div:not(.t){display:flex;gap:8px;align-items:center;flex-wrap:wrap;overflow-wrap:anywhere}.quotaIA .point{display:inline-block;width:10px;height:10px}
.quotaIA .avert{color:var(--rouge);font-weight:700;margin-top:4px}
.averif{margin-top:8px;font-size:13px;max-width:100%}.averif summary{cursor:pointer;font-weight:700;color:#e8590c}.averif ul{margin:6px 0 0;padding-left:18px}.averif li{margin:3px 0;overflow-wrap:anywhere}
.pulse{animation:pulse 1.2s ease-in-out 4}@keyframes pulse{50%{transform:scale(1.04);box-shadow:0 0 0 6px rgba(255,208,40,.35)}}
label.coche{display:flex;align-items:center;gap:10px;padding:8px 0;font-size:16px}label.coche input{width:22px;height:22px;flex:none;margin:0}
.carte img{width:84px;height:150px;object-fit:cover;border-radius:10px;flex:none;background:#000}
.carte.petite{padding:8px;margin:8px 0}.carte.petite img{width:54px;height:96px;border-radius:8px}
.infos{flex:1;min-width:0;display:flex;flex-direction:column;gap:6px;padding-right:30px}
.carte.petite .infos{padding-right:0}
.titre{font-weight:700;font-size:16px;line-height:1.25;overflow-wrap:anywhere}.date{color:var(--doux);font-size:13px}
.badge{align-self:flex-start;font-size:12px;font-weight:700;padding:3px 10px;border-radius:999px}
.ok{background:rgba(47,191,113,.15);color:var(--vert)}.ko{background:rgba(227,32,58,.15);color:#ff6b7d}.att{background:rgba(255,159,26,.15);color:var(--orange)}
.etat{font-size:12px;color:var(--doux)}
.vide{text-align:center;color:var(--doux);margin:40px 0}
#barre{position:fixed;left:0;right:0;bottom:0;z-index:10;max-height:88vh;overflow-y:auto;background:rgba(14,15,23,.97);border-top:1px solid var(--ligne);padding:12px 16px calc(12px + env(safe-area-inset-bottom));backdrop-filter:blur(8px)}
.int{max-width:560px;margin:0 auto}
#choix{font-size:13px;color:var(--doux);margin-bottom:8px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;padding-right:44px}
button{font:inherit;border:0;border-radius:14px;cursor:pointer}
#publier{width:100%;padding:15px;font-size:17px;font-weight:700;background:linear-gradient(90deg,#25f4ee,#fe2c55);color:#fff}
#publier:disabled{opacity:.4;cursor:not-allowed}
#publier.confirmer{background:var(--jaune);color:#111}
.ligne2{display:flex;gap:8px;margin-top:8px}
#plus{margin-top:8px;font-size:14px}#plus summary{cursor:pointer;color:var(--bleu);padding:6px 0}
#plus input{width:100%;margin-top:6px}
.alerte{background:#3a1d22;border:1px solid var(--rouge);border-radius:12px;padding:10px 12px;margin:0 0 12px;font-size:13px;overflow-wrap:anywhere;word-break:break-word}
.alerte.ok{background:#16301f;border-color:var(--vert)}
.barres{display:flex;flex-direction:column;gap:6px}.barres div{display:flex;align-items:center;gap:8px;font-size:12px}
.barres span.b{height:12px;background:var(--jaune);border-radius:6px;min-width:2px}
.chiffres{display:grid;grid-template-columns:repeat(2,1fr);gap:8px}.chiffres div{background:var(--carte);border:1px solid var(--ligne);border-radius:12px;padding:10px;min-width:0;overflow-wrap:anywhere}
.chiffres b{display:block;font-size:20px;color:var(--jaune)}
.second.actif{border-color:var(--jaune);color:var(--jaune)}
.second{flex:1;padding:11px 6px;font-size:13px;background:var(--carte);color:var(--texte);border:1px solid var(--ligne)}
.second:disabled{opacity:.4}
#suivi{font-size:13px;margin-top:8px;min-height:18px;color:var(--doux)}
#cote{position:fixed;inset:0;background:rgba(0,0,0,.88);z-index:30;overflow:auto}
.cote-int{display:flex;gap:10px;padding:46px 10px 16px;justify-content:center;flex-wrap:wrap}
.cote-col{flex:1 1 300px;max-width:420px;color:#fff;text-align:center}.cote-col iframe,.cote-col video{width:100%;aspect-ratio:9/16;border:0;border-radius:12px;background:#000;margin-top:6px}
#coteFermer{position:fixed;top:10px;right:12px;z-index:31;width:auto;padding:6px 12px}
.qui{display:flex;gap:8px;align-items:center;margin:5px 0;font-size:.92em}.qui select{flex:0 0 auto;width:auto;margin:0}.qui span{flex:1;min-width:0}
.qui.change span{font-weight:700}
#toast{position:fixed;top:16px;left:50%;transform:translateX(-50%);background:var(--jaune);color:#111;font-weight:700;padding:10px 16px;border-radius:12px;display:none;z-index:20;max-width:90vw;text-align:center}
.onglets{position:sticky;top:0;z-index:5;display:flex;gap:6px;max-width:560px;margin:0 auto;padding:8px 12px;background:var(--bg)}
.onglet{flex:1;min-width:0;padding:6px 2px;font-size:min(13px,3.3vw);line-height:1.15;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-weight:700;background:var(--carte);color:var(--doux);border:1px solid var(--ligne);display:flex;flex-direction:column;align-items:center;gap:2px}
.onglet .ic{font-size:18px;line-height:1}.onglet .nom{max-width:100%;overflow:hidden;text-overflow:ellipsis}   /* icône au-dessus du nom : jamais de texte qui dépasse */
.onglet.actif{background:var(--jaune);color:#111;border-color:var(--jaune)}
h2{margin:0 0 10px;font-size:17px}
h3{margin:18px 0 4px;font-size:15px;color:var(--jaune)}
label{display:block;font-size:13px;color:var(--doux);margin:12px 0}
label>input,label>select,label>textarea{display:block;width:100%;box-sizing:border-box;margin-top:6px}   /* la case reste dans son cadre */
select{display:block;width:100%;margin-top:6px;font:inherit;font-size:15px;padding:11px;border-radius:10px;border:1px solid var(--ligne);background:#0e0f17;color:var(--texte)}
label .jeton{margin-top:6px}
.note{font-size:12.5px;color:var(--doux);line-height:1.45}
.stockPubli{display:flex;align-items:center;gap:14px}.stockPubli .nb{font-size:40px;font-weight:800;line-height:1;min-width:56px;text-align:center}
.stockPubli .txt{font-size:14px;line-height:1.4}.stockPubli .txt b{font-size:15px}.stockPubli.vert .nb{color:#2e9e5b}.stockPubli.orange .nb{color:#e08a00}.stockPubli.rouge .nb{color:#d64545}
body.tiktok-seul .ancien{display:none!important}
.prog{margin:10px 0 4px}.prog .haut{display:flex;justify-content:space-between;gap:8px;font-size:13.5px;font-weight:600}
.prog .barre{height:14px;border-radius:8px;background:var(--ligne);overflow:hidden;margin:6px 0 4px}
.prog .plein{height:100%;border-radius:8px;background:linear-gradient(90deg,#25f4ee,#fe2c55);transition:width 1s linear}
.prog.ok .plein{background:#2ecc71}.prog.ko .plein{background:#e74c3c}
.prog .bas{display:flex;justify-content:space-between;gap:8px;font-size:12.5px;color:var(--doux)}
.action{display:block;width:100%;margin:8px 0;padding:14px;font-size:15px;font-weight:700;background:var(--carte);color:var(--texte);border:1px solid var(--ligne)}
.action:disabled{opacity:.45}
.lien{display:block;padding:11px 0;color:var(--bleu);text-decoration:none;border-bottom:1px solid var(--ligne);font-size:14px}.lien:last-child{border:0}
.gros{display:block;width:100%;padding:20px;font-size:20px;font-weight:700;background:var(--jaune);color:#111;border-radius:18px;box-shadow:0 4px 0 var(--rouge)}
.gros:active{transform:translateY(2px);box-shadow:0 2px 0 var(--rouge)}
.lancer{background:linear-gradient(90deg,#25f4ee,#fe2c55);color:#fff;box-shadow:none;font-size:18px;padding:16px;margin-top:14px}
.opts{display:grid;gap:8px;margin:6px 0}.opts.deux{grid-template-columns:1fr 1fr}
.opt{display:flex;align-items:center;gap:12px;width:100%;text-align:left;padding:13px;background:var(--bg);border:2px solid var(--ligne);color:var(--texte);font-size:15px;font-weight:700}
.opt small{display:block;font-weight:500;color:var(--doux);font-size:12px}.opt .ico{font-size:24px;flex:none}
.opt.on{border-color:var(--jaune);background:#22221a}
.etape{font-size:13px;color:var(--doux);margin:14px 0 2px;font-weight:700}
#bandeauCnx{display:flex;align-items:center;gap:10px}#bandeauCnx span{flex:1}
details.groupe{background:var(--carte);border:2px solid var(--ligne);border-radius:16px;padding:12px 14px;margin:12px 0;color:var(--texte);font-size:inherit}
details.groupe>summary{list-style:none;color:var(--texte);font-size:17px;font-weight:700;display:flex;align-items:center;gap:8px}
details.groupe>summary::-webkit-details-marker{display:none}
details.groupe>summary::after{content:"▾";margin-left:auto;color:var(--doux);transition:transform .2s}
details.groupe[open]>summary::after{transform:rotate(180deg)}
.voyant{display:flex;align-items:center;gap:10px;padding:10px 0;border-bottom:1px solid var(--ligne);font-size:14px}
.voyant span.t{flex:1;min-width:0}.voyant a{color:var(--bleu);font-size:13px;text-decoration:none;flex:none}
.point{width:14px;height:14px;border-radius:50%;flex:none;background:#5a5d70}.point.vert{background:var(--vert)}.point.rouge{background:var(--rouge)}.point.orange{background:var(--orange)}
.filtres{display:flex;flex-wrap:wrap;gap:6px;margin:4px 0 6px}
.filtres .chip.on{background:var(--jaune);color:#111;border-color:var(--jaune)}
textarea{resize:vertical}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin:4px 0 10px}
.chip{padding:8px 12px;border-radius:999px;font-size:13px;background:var(--carte);color:var(--texte);border:1px solid var(--ligne)}
#jours .chip{width:40px;padding:8px 0;color:var(--doux)} #jours .chip.on{background:var(--jaune);color:#111;border-color:var(--jaune)}
.creneau{display:flex;gap:6px;align-items:center;margin:6px 0}
.creneau .heure{display:flex;gap:4px;flex:0 0 130px} .creneau .heure select{flex:1;padding:10px 2px;margin:0} .creneau select{flex:1;min-width:0;margin:0} .creneau .second{flex:0 0 42px;padding:9px 0}
.auto-h{flex:0 0 130px;font-weight:700;color:var(--jaune);text-align:center}
label>textarea{display:block;width:100%;margin-top:6px;box-sizing:border-box}
video{width:100%;border-radius:12px;margin:0 0 8px;max-height:34vh;background:#000;display:none}
#cadreVideo{position:relative}
#fermer{position:absolute;top:-4px;right:0;width:40px;height:40px;padding:0;border-radius:50%;font-size:20px;font-weight:700;line-height:40px;background:rgba(0,0,0,.65);color:#fff;border:1px solid rgba(255,255,255,.35);z-index:2}
@media (max-width:899px){body:not(.lecture) #barre{display:none}}
@media (min-width:900px){
  body[data-onglet="videos"] header, body[data-onglet="videos"] main{margin-right:420px}
  .onglets{max-width:560px;margin-left:auto;margin-right:auto}
  body[data-onglet="videos"] .onglets{margin-left:24px;margin-right:444px;max-width:none}
  main{max-width:760px;padding:8px 24px 40px !important}
  body[data-onglet="videos"] main{max-width:none}
  #liste{display:grid;grid-template-columns:repeat(auto-fill,minmax(330px,1fr));gap:0 14px}
  #barre{left:auto;right:0;top:0;bottom:0;width:420px;max-height:none;border-top:0;border-left:1px solid var(--ligne);overflow:auto;padding:24px;display:flex;align-items:flex-start}
  #barre .int{width:100%}
  #barre video{max-height:62vh}
  body:not(.lecture) #fermer{display:none}
}
@media (max-width:380px){.opts.deux{grid-template-columns:1fr}}
</style></head><body data-onglet="tiktok" class="tiktok-seul">
<header><h1><img src="logo-192.png" alt="" style="width:44px;height:44px;border-radius:12px;vertical-align:-10px;margin-right:10px">__NOM__</h1><div class="sous">Régie de la chaîne · <span id="cnx">⚪ …</span> <button id="rafraichir" title="Rafraîchir" aria-label="Rafraîchir" style="padding:2px 9px;font-size:15px;background:transparent;border:1px solid var(--ligne);color:inherit;border-radius:999px;cursor:pointer">🔄</button></div><div id="tirer" style="display:none;text-align:center;font-size:14px;padding:6px">↓ Relâchez pour rafraîchir</div>
<button id="installer" style="display:none;margin-top:10px;padding:9px 16px;font-size:14px;font-weight:700;background:var(--jaune);color:#111">📲 Installer l'application</button></header>
<div id="panneGH" class="alerte" style="display:none;margin:8px 12px 0"></div>
<div id="cleRappel" class="alerte" style="display:none;margin:8px 12px 0"></div>
<nav class="onglets"><button class="onglet ancien" data-o="accueil"><span class="ic">🏠</span><span class="nom">Accueil</span></button><button class="onglet ancien" data-o="videos"><span class="ic">🎬</span><span class="nom">Vidéos</span></button><button class="onglet actif" data-o="tiktok"><span class="ic">🎵</span><span class="nom">TikTok</span></button><button class="onglet" data-o="stats"><span class="ic">📊</span><span class="nom">Stats</span></button><button class="onglet" data-o="config"><span class="ic">⚙️</span><span class="nom">Réglages</span></button></nav>
<main>
 <!-- ======================================================== ACCUEIL -->
 <div id="o-accueil" style="display:none">
  <section class="panneau" id="nouveauTk" style="display:none"></section>
  <button class="gros" id="creerBtn">➕ Créer une vidéo</button>
  <section class="panneau" id="creer" style="display:none">
    <div class="etape">1. À partir de quoi ?</div>
    <div class="opts">
      <button class="opt on" data-src="texte"><span class="ico">✍️</span><span>Mon texte<small>Une idée ou un script que je tape</small></span></button>
      <button class="opt" data-src="idee"><span class="ico">💡</span><span>Idée automatique<small>Le robot choisit le sujet</small></span></button>
    </div>
    <div id="mTexteBloc">
      <label>Ce que je tape<select id="mMode">
        <option value="idee">💡 Une idée : le robot écrit le sketch</option>
        <option value="script">📝 Mon script : joué mot pour mot</option></select></label>
      <label id="mTexteL"><span id="mAide">Idée / thème de la vidéo</span><textarea id="mTexte" rows="5" maxlength="1800" placeholder="Ex. : Jojo essaie de résilier son abonnement de salle de sport, mais le conseiller ne le laisse jamais partir."></textarea></label>
      <label id="mStyleL">Ton<select id="mStyle"><option value="">Comme d'habitude (humour noir)</option><option value="Ton encore plus absurde et délirant.">Plus absurde</option><option value="Ton plus méchant et plus cash.">Plus méchant</option><option value="Ton plus tendre, humour bienveillant.">Plus tendre</option></select></label>
    </div>
    <p class="note" id="mAutoNote" style="display:none">Le robot trouve un sujet tout seul et écrit le sketch.</p>
    <div class="etape">2. Quelle durée ?</div>
    <div class="opts deux">
      <button class="opt on" data-fmt="mini"><span class="ico">⚡</span><span>Court<small>Gag éclair, 15-25 s</small></span></button>
      <button class="opt" data-fmt="libre"><span class="ico">🎭</span><span>Long<small>Sketch, plus d'1 min</small></span></button>
    </div>
    <label class="ligne"><input type="checkbox" id="mApercu"> Aperçu rapide (10 secondes, environ 8 min) : pour juger le style avant la vraie vidéo</label>
    <button class="gros lancer" id="mCreer">🎬 Lancer la fabrication</button>
  </section>
  <section class="panneau stockPubli"></section>
  <section class="panneau"><h2>⏳ Fabrication en cours</h2><div class="progressions"></div><div id="mSuivi" class="note" data-libre="1">Aucune fabrication lancée depuis cet appareil.</div></section>
  <section class="panneau"><h2>🆕 Dernières vidéos</h2><div id="recents"></div>
    <button class="second" id="toutVoir" style="width:100%;margin-top:4px">Voir toutes les vidéos</button></section>
 </div>
 <!-- ======================================================== VIDÉOS -->
 <div id="o-videos" style="display:none">
  <div class="filtres ancien" id="filtres">
    <button class="chip on" data-f="tout">Toutes</button><button class="chip" data-f="court">⚡ Courtes</button><button class="chip" data-f="long">🎭 Longues</button>
    <button class="chip" data-f="texte">✍️ Depuis un texte</button><button class="chip" data-f="essais" title="Aperçus et essais : effacés tout seuls au bout de 3 jours">🧪 Essais</button></div>
  <div id="enteteTk" style="display:none" class="panneau"><b>🎵 Vidéos sur des sons TikTok</b> <button class="second" id="retourTk" style="flex:none;padding:8px 12px">← Onglet TikTok</button></div>
  <div id="liste"></div>
 </div>
 <!-- ======================================================== SONS TIKTOK (à part des sketchs) -->
 <div id="o-tiktok">
  <section class="panneau" id="bandeauCnx" style="display:none"><span class="note">🔑 Connectez la régie une fois pour lancer et publier des vidéos.</span><button class="second" id="allerCnx" style="flex:none;padding:10px 14px">Connecter</button></section>
  <div id="alerteCredit"></div>
  <section class="panneau" id="aujourdhui" style="display:none"></section>
  <section class="panneau stockPubli"></section>
  <section class="panneau"><h2>⏳ Fabrication en cours</h2><div class="progressions"><p class="note">Aucune fabrication en cours.</p></div></section>
  <details class="groupe repliTk" data-cle="videos" open><summary>🎬 Mes vidéos TikTok</summary>
    <details id="filtresRepli"><summary>🔎 Rechercher et filtrer</summary><div class="filtresTk"><input id="fTexte" type="search" placeholder="🔎 Rechercher (titre, légende)">
      <select id="fEtat"><option value="">Toutes</option><option value="verifier">⚠️ À vérifier</option><option value="cochees">✅ À publier</option><option value="publiees">📤 Publiées</option><option value="non">Non publiées</option></select>
      <select id="fProfil"><option value="">Tous les profils</option></select>
      <select id="fDate"><option value="">Toutes les dates</option><option value="1">Aujourd'hui</option><option value="7">7 derniers jours</option><option value="30">30 derniers jours</option></select>
      <select id="fTri"><option value="">Plus récentes d'abord</option><option value="sures">🛡️ Plus sûres d'abord</option></select></div></details>
    <div id="listeTk"></div></details>
  <details class="groupe repliTk" data-cle="profils"><summary>🎵 Mes profils TikTok</summary>
    <p class="note">Un profil par ligne (@pseudo ou lien du profil). Le robot y prend une vidéo au hasard, jamais déjà utilisée, et fabrique la vidéo sur son son.</p>
    <label>Profils<div class="jeton"><textarea data-var="PROFILS_TIKTOK" data-def="" data-texte="1" maxlength="3000" rows="5" placeholder="@profil1&#10;@profil2&#10;https://www.tiktok.com/@profil3"></textarea><button class="second" data-enr="PROFILS_TIKTOK" style="flex:none;padding:10px 14px">OK</button></div></label>
    <div id="profilsEtat"></div>
    <button class="second" id="tkConnus" style="width:100%;margin-bottom:6px">➕ Ajouter les profils déjà connus</button>
    <p class="note" id="tkConnusNote"></p>
    <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap"><b style="flex:1">🥊 Chaînes concurrentes</b><button class="second" id="chercherConcurrentes" style="flex:none;padding:8px 12px">🔍 Chercher</button></div>
    <p class="note" id="suiviConcurrentes"></p>
    <div id="concurrentes"><p class="note">Touchez « 🔍 Chercher » : le robot trouve des chaînes qui refont, comme vous, des sons TikTok en dessin animé (vérifiées 3 fois : texte, format, image) et les compare à la vôtre.</p></div>
    <label>Chaînes concurrentes suivies (qui doublent aussi des sons TikTok)<div class="jeton"><textarea data-var="CHAINES_CONCURRENTES" data-def="" data-texte="1" maxlength="1000" rows="2" placeholder="@une_chaine_qui_double&#10;@une_autre"></textarea><button class="second" data-enr="CHAINES_CONCURRENTES" style="flex:none;padding:10px 14px">OK</button></div></label>
    <p class="note">Le robot lit leurs vidéos récentes : un son qu'elles ont déjà repris (lien cité, ou créateur cité avec un titre qui ressemble) n'est pas choisi.</p>
    <label>🚫 Profils à ne jamais reprendre (liste noire)<div class="jeton"><textarea data-var="PROFILS_INTERDITS" data-def="" data-texte="1" maxlength="2000" rows="2" placeholder="@profil_qui_a_reclame"></textarea><button class="second" data-enr="PROFILS_INTERDITS" style="flex:none;padding:10px 14px">OK</button></div></label>
    <p class="note">Ces profils ne sont jamais tirés au hasard, même s'ils sont dans la liste ci-dessus. Les profils dont la bio interdit la reprise (« ne pas reprendre », « no repost »…) sont écartés tout seuls.</p>
    <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap"><b style="flex:1">🔍 Nouveaux créateurs proposés</b><button class="second" id="chercherCreateurs" style="flex:none;padding:8px 12px">🔄 Chercher maintenant</button></div>
    <p class="note" id="suiviCreateurs"></p>
    <p class="note">Chaque lundi (ou quand vous touchez « Chercher maintenant »), le robot cherche des comptes cités par vos créateurs et vérifie qu'ils publient des sketchs qui font des vues. « ➕ » l'ajoute à votre liste, « 🚫 » à la liste noire (puis touchez OK).</p>
    <div id="decouvertes"><p class="note">Pas encore de proposition (prochaine recherche lundi).</p></div></details>
  <details class="groupe repliTk ancien" data-cle="vitrine"><summary>🏪 Vitrine du profil</summary>
    <p class="note">À appliquer vous-même dans l'appli TikTok (Profil → Modifier le profil ; appui long sur une vidéo → Épingler). Mis à jour chaque lundi.</p>
    <div id="vitrine"><p class="note">Prête lundi prochain (ou lancez « Vitrine et nouveaux créateurs » dans GitHub).</p></div></details>
  <details class="groupe repliTk" data-cle="lien"><summary>🔗 Une vidéo sur un son TikTok</summary>
    <label>Lien de la vidéo TikTok<input id="tkLien" type="url" inputmode="url" placeholder="https://www.tiktok.com/@compte/video/…"></label>
    <p class="note">3 min au plus. Nos personnages rejouent le son ; le compte d'origine est crédité. ⚠️ Sans accord du créateur, TikTok peut couper le son : privilégiez vos vidéos ou des sons libres.</p>
    <button class="gros lancer" id="tkCreer">🎬 Fabriquer sur ce son</button>
    <div id="tkSuivi" class="note"></div></details>
  <details class="groupe repliTk" data-cle="lancer" open><summary>🎲 Lancer des vidéos (sons au hasard)</summary>
    <button class="action" id="tkHasard">🎲 Une vidéo maintenant (son au hasard des profils)</button>
    <div id="tkSuiviH" class="note"></div>
    <button class="second" id="tkCorrigerTout" style="width:100%;margin-bottom:6px">🛠️ Corriger les vidéos signalées (d'après leur compte rendu)</button>
    <div class="jeton" style="align-items:center"><button class="action" id="tkSerie" style="margin:0">🎲 Plusieurs vidéos à la chaîne</button>
      <input id="tkNb" type="number" min="1" max="10" value="3" inputmode="numeric" aria-label="Nombre de vidéos à la chaîne" style="flex:none;width:72px;text-align:center;font-size:17px;font-weight:700"></div>
    <p class="note">Choisissez le nombre (1 à 10) puis touchez le bouton : le robot fabrique ces vidéos (plusieurs à la fois, selon le réglage ci-dessous), chacune sur un son différent pris au hasard dans vos profils. Inutile d'attendre la fin : vous pouvez fermer l'appli.</p>
    <label>⚡ Vidéos fabriquées en même temps<select data-var="EN_MEME_TEMPS" data-def="2">
      <option value="1">1 (l'une après l'autre)</option><option value="2">2 (recommandé)</option><option value="3">3</option>
      <option value="4">4</option><option value="5">5</option><option value="6">6</option><option value="8">8</option></select></label>
    <p class="note">Plus il y en a en même temps, plus la salve finit vite. Mais les IA gratuites s'épuisent plus vite (le robot passe alors à une autre IA, parfois moins bonne), et chaque vidéo a moins de machines d'aide pour le dessin (au-delà de 4, chacune dessine seule).</p>
    <div id="tkIA" class="quotaIA"></div>
    <div id="tkSuiviS" class="note"></div></details>
  <details class="groupe repliTk" data-cle="auto"><summary>⏰ Vidéos TikTok automatiques</summary>
    <p class="note">Planning à part : il ne touche jamais au planning des sketchs.</p>
    <div class="auto"><div class="txt"><b>Activées</b><small>Une vidéo sur un son des profils à chaque heure ci-dessous.</small></div><button class="inter" data-var="FREQUENCE_TIKTOK" data-def="0" data-bascule="1"></button></div>
    <label>Heures (séparées par « ; »)<div class="jeton"><input data-var="HEURE_TIKTOK" data-def="14:00" data-texte="1" maxlength="60" placeholder="ex. 14:00 ; 21:30"><button class="second" data-enr="HEURE_TIKTOK" style="flex:none;padding:10px 14px">OK</button></div></label>
    <p class="note">Vidéo prête 20 à 40 min après l'heure. S'il n'y a aucun son utilisable, pas de vidéo cette fois (jamais de sketch à la place).</p>
    <div class="auto"><div class="txt"><b>📦 Robot « réserve de sons »</b><small>Toutes les 2 heures, un robot à part écoute des sons à l'avance (voix, qui parle, image de l'original) et en garde une réserve : chaque vidéo, salves à la main comprises, passe directement au dessin (~25 min gagnées).</small></div><button class="inter" data-var="PRE_ECOUTE" data-def="1" data-bascule="1"></button></div>
    <label>Sons gardés en réserve<select data-var="RESERVE_SONS" data-def="6">
      <option value="2">2</option><option value="4">4</option><option value="6">6 (recommandé)</option><option value="8">8</option><option value="10">10</option></select></label>
    <div class="auto"><div class="txt"><b>🔭 Robot « éclaireur »</b><small>Toutes les 3 heures, il passe en revue vos créateurs (sans rien écouter) et classe leurs nouveaux sons : potentiel, tendances, déjà repris par une chaîne concurrente. La réserve et les vidéos piochent dans ce classement.</small></div><button class="inter" data-var="ECLAIREUR" data-def="1" data-bascule="1"></button></div>
    <div class="auto"><div class="txt"><b>🌆 Robot « contrôleur du soir »</b><small>Vers 21 h, il réécoute les vidéos du jour pas encore publiées (bonne voix sur le bon personnage, homme / femme, bulles mélangées) et refait tout seul celles qui ont un problème (3 au plus). La version refaite remplace l'ancienne dans la liste.</small></div><button class="inter" data-var="CONTROLEUR_SOIR" data-def="1" data-bascule="1"></button></div></details>
  <details class="groupe repliTk" data-cle="publi" id="pubAuto"><summary>📤 Publication automatique</summary>
    <p class="note">Cochez « À publier » sur les vidéos que vous avez vérifiées : chaque jour à l'heure choisie, le robot publie sur TikTok la plus ancienne vidéo cochée pas encore publiée (dans l'ordre où vous les avez cochées).</p>
    <div class="auto"><div class="txt"><b>Activée</b><small>Une vidéo cochée publiée par jour (ou deux), même appli fermée.</small></div><button class="inter" data-var="PUBLI_AUTO" data-def="0" data-bascule="1"></button></div>
    <div class="auto"><div class="txt"><b>Heure choisie par les statistiques</b><small>L'heure où vos vidéos font le plus de vues (sinon l'heure fixe ci-dessous).</small></div><button class="inter" data-var="PUBLI_HEURE_AUTO" data-def="0" data-bascule="1"></button></div>
    <div id="heureStats" class="note" style="margin:-2px 0 8px"></div>
    <label>Heure de publication (heure de Paris)<div class="jeton"><input data-var="PUBLI_HEURE" data-def="18:00" data-texte="1" maxlength="5" type="time" placeholder="18:00"><button class="second" data-enr="PUBLI_HEURE" style="flex:none;padding:10px 14px">OK</button></div></label>
    <div class="auto"><div class="txt"><b>Deux vidéos par jour</b><small>Une 2e vidéo cochée publiée à la 2e heure ci-dessous (au moins une heure d'écart).</small></div><button class="inter" data-var="PUBLI_DEUX" data-def="0" data-bascule="1"></button></div>
    <div class="auto"><div class="txt"><b>🎬 Sons longs en 2 parties</b><small>Une vidéo de plus de 70 s est publiée en deux parties : la partie 1 à l'heure prévue, la partie 2 quatre heures après (elle ramène les gens sur le profil).</small></div><button class="inter" data-var="PARTIES" data-def="1" data-bascule="1"></button></div>
    <div class="auto"><div class="txt"><b>♻️ Rediffusion</b><small>Quand aucune vidéo cochée n'attend, la vidéo d'il y a plus de 3 mois qui a fait le plus de vues repart (jamais deux fois en 3 mois).</small></div><button class="inter" data-var="REDIFFUSION" data-def="1" data-bascule="1"></button></div>
    <label>2e heure de publication (heure de Paris)<div class="jeton"><input data-var="PUBLI_HEURE2" data-def="12:00" data-texte="1" maxlength="5" type="time" placeholder="12:00"><button class="second" data-enr="PUBLI_HEURE2" style="flex:none;padding:10px 14px">OK</button></div></label>
    <div class="auto"><div class="txt"><b>🌍 Créneau francophonie</b><small>Avec « Deux vidéos par jour » cochée : la 2e vidéo part TOUS les jours à cette heure (Québec en fin d'après-midi, Afrique francophone en soirée), la 1re garde l'heure choisie pour la France. Avec une seule vidéo par jour, elle part toujours à l'heure choisie. « 📈 Ce qui marche » compare les vues des deux créneaux.</small></div><button class="inter" data-var="PUBLI_FRANCO" data-def="1" data-bascule="1"></button></div>
    <label>Heure du créneau francophonie (heure de Paris)<div class="jeton"><input data-var="PUBLI_HEURE_FRANCO" data-def="22:30" data-texte="1" maxlength="5" type="time" placeholder="22:30"><button class="second" data-enr="PUBLI_HEURE_FRANCO" style="flex:none;padding:10px 14px">OK</button></div></label>
    <p class="note" id="pubResume"></p>
    <h3 style="margin:14px 0 6px">🗓️ Calendrier de publication</h3><div id="calendrier"></div>
    <p class="note">Jamais deux sons du même profil d'affilée : le robot alterne les comptes d'origine (l'ordre ci-dessus en tient compte).</p></details>
  <details class="groupe repliTk" data-cle="officiel"><summary>🧪 Essai : 5 vidéos avec le son officiel</summary>
    <p class="note">Le robot envoie la vidéo avec le son DEDANS : TikTok ne la relie pas à la page du son du créateur. Seule l'application TikTok permet ce lien. Essai : 5 vidéos publiées à la main avec le son officiel, comparées à celles du robot.</p>
    <ol class="note" style="padding-left:20px;margin:6px 0">
      <li>Retirez la vidéo choisie de « À publier » (sinon elle partirait deux fois), ouvrez-la, puis « Partage manuel » : elle est enregistrée et sa légende est copiée.</li>
      <li>Touchez « Vidéo d'origine » ci-dessous. Dans TikTok, touchez le disque qui tourne en bas à droite, puis « Utiliser ce son ».</li>
      <li>Choisissez votre vidéo dans la galerie (pas de nouvelle prise).</li>
      <li>Ouvrez « Volume » : « Son d'origine » (votre vidéo) à 100, « Son ajouté » à 0 ou 1. Les voix restent ainsi calées sur les personnages.</li>
      <li>Collez la légende SANS changer la ligne « Son original », activez « Contenu généré par l'IA », publiez.</li></ol>
    <div id="officiel"></div></details>
  <details class="groupe repliTk" data-cle="semaine"><summary>📅 Ma semaine (7 derniers jours)</summary>
    <div id="semaine"><p class="note">Chargement…</p></div></details>
  <details class="groupe repliTk" data-cle="recette"><summary>📈 Ce qui marche (recette du succès)</summary>
    <p class="note">Les vues de vos vidéos comparées selon ce qui les compose (profil du son, lieu, durée, animal, heure, couverture…). Mis à jour chaque jour avec les statistiques ; le robot s'en sert pour choisir ses sons.</p>
    <div id="recette"><p class="note">Pas encore assez de vidéos avec des vues (3 par critère au moins).</p></div></details>
 </div>
 <!-- ======================================================== STATISTIQUES -->
 <div id="o-stats" style="display:none"></div>
 <!-- ======================================================== RÉGLAGES -->
 <div id="o-config" style="display:none">
  <section class="panneau" id="cfgConnexion"><h2>🔑 Connecter la régie</h2>
    <p class="note">À faire une seule fois par appareil : collez votre clé GitHub de régie (elle reste dans ce navigateur).
    Pas de clé ? <a style="color:var(--bleu)" href="https://github.com/settings/personal-access-tokens/new" target="_blank" rel="noopener">Créer la clé</a> : dépôt <b>jt-auto</b>, droits <b>Actions</b> et <b>Variables</b> en « Read and write ».</p>
    <div class="jeton"><input id="jeton2" type="password" placeholder="github_pat_…" autocomplete="off"><button class="second" id="garder2" style="flex:none;padding:10px 14px">Connecter</button></div>
    <label class="note" style="display:block;margin-top:8px">📅 Date d'expiration de la clé (écrite par GitHub à sa création) : <input id="cleExpire" type="date" style="margin-left:6px"></label>
    <p class="note" id="cleExpireEtat"></p>
  </section>
  <p class="note" id="cfgEtat"></p>
  <details class="groupe"><summary>🩺 Essai de la nuit <span id="resumeSante"></span></summary>
    <p class="note">Chaque nuit, chaque outil du robot est essayé sans rien fabriquer ni publier : une panne se voit avant la prochaine vidéo.</p>
    <div id="sante"><p class="note">Pas encore d'essai.</p></div>
    <button class="second" id="essaiNuit">🩺 Essayer maintenant (2 à 5 min)</button><div id="suiviSante"></div></details>
  <details class="groupe"><summary>📊 Statistiques TikTok Studio <span id="resumeStudio"></span></summary>
    <p class="note">Sur ordinateur, dans TikTok Studio : <b>Statistiques → Exporter les données</b> (fichier .xlsx ou .csv). Déposez-le ici,
    une fois par semaine : le robot y lit ce que le profil public ne montre pas (durée moyenne regardée, part des gens qui regardent
    jusqu'au bout, pays, sources des vues) et le rattache à vos vidéos.</p>
    <input type="file" id="studioFichier" accept=".csv,.xlsx,.xls"><div id="studioEtat"></div>
    <div id="studioRes"><p class="note">Aucun fichier lu pour l'instant.</p></div></details>
  <details class="groupe"><summary>🧯 Registre des pannes <span id="resumePannes"></span></summary>
    <p class="note">Les erreurs et replis des fabrications, regroupés : celles qui reviennent le plus ces 30 derniers jours en premier.</p>
    <div id="pannes"><p class="note">Rien de noté pour l'instant.</p></div></details>
  <details class="groupe"><summary>⏱️ Temps de fabrication <span id="resumeTemps"></span></summary>
    <p class="note">Temps passé à chaque étape de la dernière vidéo (⚠️ = au moins deux fois plus lent que d'habitude).</p><div id="tempsFab" class="barres"><p class="note">Visible après la prochaine vidéo.</p></div></details>
  <details class="groupe" open><summary>🗂️ Onglets affichés</summary>
    <p class="note">Décochez les onglets que vous n'utilisez pas (sur tous vos appareils). 🎵 TikTok et ⚙️ Réglages restent toujours là.</p>
    <label class="coche ancien"><input type="checkbox" data-onglet-vu="accueil"> 🏠 Accueil</label>
    <label class="coche ancien"><input type="checkbox" data-onglet-vu="videos"> 🎬 Vidéos (sketchs)</label>
    <label class="coche"><input type="checkbox" data-onglet-vu="stats"> 📊 Stats</label>
  </details>

  <details class="groupe" open><summary>💳 Crédits et outils <span id="resumeOutils"></span></summary>
    <p class="note" id="outilsDate"></p>
    <div id="voyants"></div>
    <button class="action" id="verifCredits">🔍 Vérifier maintenant (Claude, Mistral, Gemini, Groq, GitHub Models, ElevenLabs, Modal)</button>
    <p class="note" id="suiviCredits"></p>
    <div class="auto ancien"><div class="txt"><b>💰 Mode économique</b><small>Garde Claude, ElevenLabs et les décors IA, mais dépense environ 3 à 5 fois moins de crédit Claude : Sonnet au lieu d'Opus, 1 premier jet, 2 réécritures au plus, sans public test ni tendances.</small></div><button class="inter" data-var="MODE_ECO" data-def="0" data-bascule="1"></button></div>
    <div class="auto"><div class="txt"><b>Voix ElevenLabs</b><small>Voix réalistes (rires, colère). Coupé : voix gratuites.</small></div><button class="inter" data-var="ELEVENLABS" data-def="1" data-bascule="1"></button></div>
    <div class="auto"><div class="txt"><b>Décors générés par IA</b><small>Un décor par scène (Modal). Coupé : décors dessinés.</small></div><button class="inter" data-var="DECORS" data-def="1" data-bascule="1"></button></div>
    <div class="auto"><div class="txt"><b>Contrôle de la vidéo finie</b><small>Claude regarde la vidéo avant publication ; défaut grave = pas de publication auto.</small></div><button class="inter" data-var="CONTROLE_VIDEO" data-def="1" data-bascule="1"></button></div>
    <p class="note">Sans crédit, le robot passe tout seul aux outils gratuits : la vidéo sort quand même.</p>
  </details>

  <details class="groupe"><summary>📤 Publication</summary>
    <div class="auto ancien">
      <div class="txt"><b id="autoTitre">Publication automatique</b><small id="autoAide">Connectez la régie pour utiliser ce réglage.</small></div>
      <button class="inter" id="inter" aria-label="Publication automatique" disabled></button>
    </div>
    <div class="ancien">
    <h3>Programme</h3>
    <label>Type des vidéos automatiques<select id="selFormat" class="perso">
      <option value="cycle">⭐ Cycle : 3 gags éclair puis 1 sketch long</option>
      <option value="seq">🧩 Ma séquence (je compose l'ordre)</option>
      <option value="mini">⚡ Gags éclair uniquement</option>
      <option value="libre">🎭 Sketchs longs uniquement</option></select></label>
    <div id="seqBloc" style="display:none">
      <p class="note">L'ordre se répète en boucle. Touchez une étiquette pour la retirer.</p>
      <div id="seqChips" class="chips"></div>
      <div class="ligne2"><button class="second perso" data-ajout="mini">+ ⚡ Gag</button><button class="second perso" data-ajout="libre">+ 🎭 Long</button></div>
      <button class="action perso" id="seqEnr">Enregistrer la séquence</button>
    </div>
    <h3>Planning</h3>
    <label>Rythme<select data-var="FREQUENCE" data-def="1"><option value="1">Tous les jours cochés</option><option value="2">Un jour sur deux</option><option value="3">Un jour sur trois</option><option value="0">⏸ Pause (le robot ne produit plus)</option><option value="2x" hidden>Deux par jour (ancien réglage)</option></select></label>
    <p class="note" style="margin-bottom:4px">Jours de fabrication</p>
    <div id="jours" class="chips"></div>
    <p class="note" style="margin-bottom:4px">Heures (Paris) et type de vidéo</p>
    <div id="creneaux"></div>
    <div class="ligne2"><button class="second perso" id="ajCreneau">+ Un créneau</button><button class="second perso" id="ajAuto">+ Créneau 📊 auto</button></div>
    <button class="action perso" id="planEnr">Enregistrer le planning</button>
    <p class="note">Vidéo prête 20 à 40 min après l'heure. « 📊 auto » : l'heure qui fait le plus de vues.</p>
    </div>
    <h3>Plateformes</h3>
    <p class="note">TikTok toujours. Les autres : connectez d'abord le compte dans Buffer.</p>
    <div class="auto"><div class="txt"><b>YouTube Shorts</b><small>Publie aussi sur YouTube.</small></div><button class="inter" data-var="PUBLIER_YOUTUBE" data-def="0" data-bascule="1"></button></div>
    <div class="auto"><div class="txt"><b>Instagram Reels</b><small>Compte Instagram professionnel requis.</small></div><button class="inter" data-var="PUBLIER_INSTAGRAM" data-def="0" data-bascule="1"></button></div>
    <label>Compte TikTok de la chaîne (pour les statistiques)<div class="jeton"><input data-var="TIKTOK_COMPTE" data-def="" data-texte="1" maxlength="40" placeholder="votre pseudo, sans @"><button class="second" data-enr="TIKTOK_COMPTE" style="flex:none;padding:10px 14px">OK</button></div></label>
    <p class="note" id="statsEtat"></p>
  </details>

  <details class="groupe"><summary>🎨 Style</summary>
    <label class="ancien">Personnages<select data-var="PERSONNAGES" data-def="humains"><option value="humains">Adultes style toons, différents à chaque vidéo (recommandé)</option><option value="marionnettes">Anciennes marionnettes de la chaîne</option></select></label>
    <div class="auto"><div class="txt"><b>🎆 Style spectacle : le décor réagit aux voix</b><small>Vos personnages habituels, décor qui passe du calme à la tempête puis à une image finale, apparitions, objets et effets au mot près. En cas de souci, la vidéo sort dans le style habituel.</small></div><button class="inter" data-var="SPECTACLE" data-def="1" data-bascule="1"></button></div>
    <label>Style des décors<select data-var="STYLE_DECOR" data-def="semi_realiste"><option value="semi_realiste">Semi-réaliste : peinture d'un vrai lieu, pieds posés au sol (recommandé)</option><option value="croquis">Croquis : décor dessiné à l'encre et à l'aquarelle</option></select></label>
    <label>Montage<select data-var="MONTAGE" data-def="large"><option value="large">Plan large : les personnages toujours à l'image, caméra fixe (recommandé)</option><option value="dynamique">Dynamique : beaucoup de plans, zooms et caméra vivante</option><option value="simple">Simple : un plan par réplique</option></select></label>
    <div class="auto"><div class="txt"><b>Sous-titres karaoké</b><small>Le mot dit passe en jaune, au moment exact où on l'entend (contrôlé mot par mot ; une réplique douteuse garde les sous-titres normaux).</small></div><button class="inter" data-var="KARAOKE" data-def="1" data-bascule="1"></button></div>
    <div class="auto"><div class="txt"><b>Gros mots masqués à l'écran</b><small>« P*TE » dans les sous-titres, le titre et la description. La voix, elle, ne change pas.</small></div><button class="inter" data-var="MASQUER_GROS_MOTS" data-def="1" data-bascule="1"></button></div>
    <div class="auto"><div class="txt"><b>Raccourcir les longs silences</b><small>Les blancs de plus d'1 s de l'original sont ramenés à ½ s (jamais un rire ni un souffle).</small></div><button class="inter" data-var="SILENCES_COURTS" data-def="1" data-bascule="1"></button></div>
    <label>🏁 Carton de fin « Abonne-toi »<select data-var="FIN_CARTE" data-def="essai"><option value="essai">Essai : une vidéo sur deux sans carton, puis on compare les vues (recommandé)</option><option value="1">Toujours</option><option value="0">Jamais (la vidéo repart directement au début)</option></select></label>
    <label>🌍 Sous-titres anglais (en plus du français)<select data-var="SOUS_TITRES_EN" data-def="essai"><option value="essai">Essai sur les 10 prochaines vidéos, puis on compare les vues (recommandé)</option><option value="1">Toujours</option><option value="0">Jamais</option></select></label>
    <div class="auto"><div class="txt"><b>Rendu détaillé</b><small>Tenues, visages, décors et plans soignés (gratuit).</small></div><button class="inter" data-var="RENDU_DETAILLE" data-def="1" data-bascule="1"></button></div>
    <div class="auto ancien"><div class="txt"><b>Accroche choc en ouverture</b><small>La réplique la plus intrigante dès la 1re seconde.</small></div><button class="inter" data-var="ACCROCHE" data-def="0" data-bascule="1"></button></div>
    <label class="ancien">Voix des personnages<select data-var="VOIX_PERSOS" data-def="bibliotheque"><option value="bibliotheque">Voix de la bibliothèque ElevenLabs</option><option value="sur_mesure">🎙️ Voix sur mesure de la chaîne</option></select></label>
    <label class="ancien">Prononciation (mots mal lus)<div class="jeton"><textarea data-var="PRONONCIATION" data-def="" data-texte="1" maxlength="1500" rows="2" placeholder="Ex. : Kévin=Kévinne ; Lidl=Lidle"></textarea><button class="second" data-enr="PRONONCIATION" style="flex:none;padding:10px 14px">OK</button></div></label>
    <p class="note ancien">Une règle « mot=comment il se dit », séparées par « ; ».</p>
  </details>

  <details class="groupe ancien"><summary>✍️ Écriture</summary>
    <label>Ton de l'humour<select data-var="TON" data-def="clash"><option value="clash">Clash, mauvaise foi assumée (recommandé)</option><option value="farfelu">Farfelu et ironique</option><option value="piquant">Satire piquante</option><option value="absurde">Absurde total</option></select></label>
    <label>Auteur (modèle Claude)<select data-var="MODELE_CLAUDE" data-def="claude-opus-5-5"><option value="claude-opus-5-5">Opus (le plus drôle, recommandé)</option><option value="claude-sonnet-5-5">Sonnet (économique)</option></select></label>
    <label>Note minimale pour fabriquer<select data-var="QUALITE_MIN" data-def="85"><option value="90">90/100</option><option value="85">85/100 (recommandé)</option><option value="80">80/100</option><option value="75">75/100</option><option value="70">70/100</option><option value="0">Toujours fabriquer</option></select></label>
    <label>Réécritures au plus<select data-var="MAX_REECRITURES" data-def="4"><option value="4">4 (recommandé)</option><option value="2">2 (économique)</option><option value="6">6 (le plus exigeant)</option></select></label>
    <div class="auto"><div class="txt"><b>Public test</b><small>3 spectateurs virtuels critiquent le sketch pour l'améliorer.</small></div><button class="inter" data-var="PUBLIC_TEST" data-def="1" data-bascule="1"></button></div>
    <div class="auto"><div class="txt"><b>S'inspirer des tendances</b><small>Regarde les sujets qui buzzent cette semaine.</small></div><button class="inter" data-var="TENDANCES" data-def="1" data-bascule="1"></button></div>
    <div class="auto"><div class="txt"><b>Petites étapes en économique</b><small>Idées, jury et relecture sur un modèle moins cher.</small></div><button class="inter" data-var="ETAPES_ECO" data-def="0" data-bascule="1"></button></div>
    <h3>Personnalités</h3>
    <label>Caractères<select data-var="PERSONNALITES" data-def="fixes">
      <option value="fixes">Fixes : chacun garde son caractère (recommandé)</option>
      <option value="libres">Libres : adaptés à chaque histoire</option></select></label>
    <p class="note">Jojo, Kévin et Lila sont les rôles d'écriture ; le dessin des personnages change à chaque vidéo.</p>
    <label>Jojo<div class="jeton"><textarea data-var="PERSO_JOJO" data-def="le pote radin et de mauvaise foi, qui ne lâche jamais rien et a toujours une excuse prête" data-texte="1" maxlength="300" rows="2"></textarea><button class="second" data-enr="PERSO_JOJO" style="flex:none;padding:10px 14px">OK</button></div></label>
    <label>Kévin<div class="jeton"><textarea data-var="PERSO_KEVIN" data-def="le naïf un peu mytho, roi des plans foireux, qui croit tout ce qu'on lui dit et s'enfonce à chaque réplique" data-texte="1" maxlength="300" rows="2"></textarea><button class="second" data-enr="PERSO_KEVIN" style="flex:none;padding:10px 14px">OK</button></div></label>
    <label>Lila<div class="jeton"><textarea data-var="PERSO_LILA" data-def="la lucide cash, qui s'énerve vite et balance tout haut les vérités que personne n'ose dire" data-texte="1" maxlength="300" rows="2"></textarea><button class="second" data-enr="PERSO_LILA" style="flex:none;padding:10px 14px">OK</button></div></label>
    <h3>Séries</h3>
    <label>Enchaînement des vidéos<select data-var="EPISODES" data-def="aleatoire">
      <option value="aleatoire">Une histoire différente à chaque fois</option>
      <option value="serie">En série : la suite d'une vidéo à l'autre</option></select></label>
    <label>Épisodes par série<select data-var="EPISODES_PAR_SERIE" data-def="5"><option value="3">3</option><option value="5">5 (recommandé)</option><option value="8">8</option><option value="10">10</option></select></label>
    <label>Format des épisodes<select id="serieFormat" class="perso"><option value="mini">⚡ Gags éclair</option><option value="libre">🎭 Sketchs longs</option></select></label>
    <button class="action perso" id="serieLot">🎬 Fabriquer toute la série d'un coup</button>
    <div id="suiviSerie" class="note"></div>
  </details>

  <details class="groupe"><summary>🛠️ Avancé</summary>
    <div class="ancien">
    <h3>Seuils de qualité</h3>
    <label>Note minimale pour publier tout seul<select data-var="SEUIL_PUBLICATION" data-def="80"><option value="90">90/100</option><option value="85">85/100</option><option value="80">80/100 (recommandé)</option><option value="75">75/100</option><option value="70">70/100</option></select></label>
    <label>Objectif d'écriture (réécrit jusqu'à cette note)<select data-var="SEUIL_QUALITE" data-def="90"><option value="95">95/100 (très rare)</option><option value="90">90/100 (recommandé)</option><option value="85">85/100</option><option value="80">80/100</option><option value="75">75/100</option></select></label>
    <label>Sujets essayés au plus<select data-var="SUJETS_MAX" data-def="3"><option value="2">2 (économique)</option><option value="3">3 (recommandé)</option><option value="4">4</option><option value="5">5 (le plus exigeant)</option></select></label>
    <label>Essais par créneau si la note manque<select data-var="ESSAIS_MAX" data-def="3"><option value="1">1 (pas de nouvel essai)</option><option value="2">2</option><option value="3">3 (recommandé)</option><option value="4">4</option></select></label>
    </div>
    <h3>Budget</h3>
    <label>Plafond Claude par mois, en $ (vide = aucun)<div class="jeton"><input data-var="BUDGET_MOIS" data-def="" data-texte="1" maxlength="8" inputmode="decimal" placeholder="ex. 30"><button class="second" data-enr="BUDGET_MOIS" style="flex:none;padding:10px 14px">OK</button></div></label>
    <p class="note">Plafond atteint : plus de vidéos automatiques jusqu'au mois suivant.</p>
    <div class="ancien">
    <h3>Mode réaliste (Veo, coûteux)</h3>
    <p class="note">Vidéo filmée par une IA (Veo 3.1 via ElevenLabs) au lieu du dessin animé. Consomme beaucoup de crédits ElevenLabs.</p>
    <div class="auto"><div class="txt"><b>Vidéos automatiques en réaliste</b><small>Coupé : dessin animé.</small></div><button class="inter" data-var="REALISTE_AUTO" data-def="0" data-bascule="1"></button></div>
    <label>Qualité<select data-var="REALISTE_MODELE" data-def="veo-3.1-fast-generate-001"><option value="veo-3.1-fast-generate-001">Rapide (moins cher)</option><option value="veo-3.1-generate-001">Maximale (plus cher)</option></select></label>
    <label>Définition<select data-var="REALISTE_RESOLUTION" data-def="720p"><option value="720p">720p (recommandé)</option><option value="1080p">1080p</option></select></label>
    <div class="ligne2"><select id="realFormat" class="perso" style="margin:0;flex:1"><option value="mini">⚡ Court</option><option value="libre">🎭 Long</option></select><button class="second perso" id="realLancer" style="flex:1.4">🎬 Essayer en réaliste</button></div>
    <div id="suiviReal" class="note"></div>
    <h3>🎙️ Ma voix pour un personnage</h3>
    <p class="note">Parlez 10 à 18 secondes, près du micro, comme si vous jouiez le personnage. Les voix gratuites imiteront votre timbre et votre ton (et passeront en priorité pour ce personnage).</p>
    <div class="ligne2"><select id="vxRole" style="margin:0;flex:1"><option value="presentateur">Personnage 1 (homme)</option><option value="invite">Personnage 2 (homme)</option><option value="envoyee">Personnage féminin</option></select>
      <select id="vxEmo" style="margin:0;flex:1"><option value="base">Toutes les émotions</option><option value="rire">Quand il rit</option><option value="colere">En colère</option><option value="triste">Triste</option><option value="vif">Excité</option><option value="calme">Chuchoté</option></select></div>
    <div class="ligne2"><button class="action" id="vxRec" style="flex:1">⏺️ Enregistrer</button><button class="action" id="vxEnv" style="flex:1" disabled>📤 Envoyer</button></div>
    <audio id="vxEcoute" controls style="width:100%;display:none;margin-top:6px"></audio>
    <div id="suiviVx" class="note"></div>
    <h3>😅 Bêtisier de la semaine</h3>
    <p class="note">Chaque dimanche, les ratés relevés par le jury sont montés en une vidéo d'environ 15 s (jamais publiée toute seule).</p>
    <button class="action" id="betLancer">🎬 Le fabriquer maintenant</button>
    <div id="suiviBet" class="note"></div>
    </div>
    <h3>Notifications</h3>
    <p class="note">Prévenu quand une vidéo est prête ou publiée. Sur iPhone : installez d'abord l'appli.</p>
    <button class="action" id="activerNotifs">🔔 Activer sur cet appareil</button>
    <button class="action" id="couperNotifs">🔕 Désactiver sur cet appareil</button>
    <button class="action" id="testNotif">Envoyer une notification de test</button>
    <div id="suiviNotif" class="note"></div>
    <section id="appairage" style="display:none"><h3>Connecter un autre appareil</h3>
      <p class="note">Scannez ce code avec l'autre appareil. <b>Ne le montrez à personne d'autre.</b></p>
      <button class="action" id="montrerQR">Afficher le code de connexion</button>
      <div id="qr" style="display:none;text-align:center"><div id="qrImg" style="background:#fff;display:inline-block;padding:12px;border-radius:12px;margin:8px 0"></div>
        <button class="action" id="copierLien">Copier le lien de connexion</button><button class="action" id="cacherQR">Masquer</button></div>
    </section>
    <h3>Application</h3>
    <button class="second" id="chargerVersion" style="width:100%;padding:12px;margin:6px 0">⚡ Charger la dernière version maintenant</button>
    <p class="note">Recharge tout de suite l'appli avec la dernière version en ligne (sans attendre le bouton « ✨ Nouvelle version »). Si le robot est encore en train de mettre le site à jour, l'appli attend et se recharge toute seule dès qu'il a fini.</p>
    <button class="action" id="majsite">🔄 Mettre à jour l'application</button>
    <div id="suiviCfg" class="note"></div>
    <button class="second" id="oublier" style="width:100%;padding:12px">Déconnecter ce navigateur</button>
    <h3>Raccourcis</h3>
    <a class="lien" id="lienActions" target="_blank" rel="noopener">Activité du robot (GitHub)</a>
    <a class="lien" href="https://publish.buffer.com" target="_blank" rel="noopener">Buffer (file de publication)</a>
    <a class="lien" href="https://www.tiktok.com/tiktokstudio" target="_blank" rel="noopener">TikTok Studio</a>
  </details>
 </div>
</main>
<div id="barre"><div class="int">
  <div id="choix">Sélectionnez une vidéo pour la vérifier</div>
  <div id="cadreVideo"><video id="apercu" controls playsinline preload="metadata"></video>
    <button id="fermer" aria-label="Fermer la vidéo" title="Fermer">✕</button></div>
  <div id="courbe" style="display:none;margin:0 0 8px"></div>
  <button id="aPublier" class="apub" style="display:none;width:100%;justify-content:center;margin:0 0 8px">☐ À publier</button>
  <button id="publier" disabled>Publier sur TikTok</button>
  <div class="ligne2"><button class="second" id="voir" disabled>Aperçu</button><button class="second" id="copier" disabled>Copier la légende</button><button class="second" id="manuel" disabled>Partage manuel</button></div>
  <div id="axesJury" class="note" style="display:none;margin:6px 0"></div>
  <div id="commentaireBox" style="display:none;margin:6px 0;padding:8px;border-radius:10px;background:rgba(255,255,255,.06)"><div style="font-size:.85em;opacity:.8">💬 Commentaire à épingler (postez-le sous la vidéo puis « Épingler ») :</div><div id="commentaireTxt" style="margin:4px 0;font-weight:600"></div><button class="second" id="copierCom" style="width:100%">📋 Copier le commentaire</button></div>
  <p class="note" id="coutFiche" style="display:none;margin:4px 0"></p>
  <details id="plus"><summary>⋯ Plus d'actions sur cette vidéo</summary>
    <div class="ligne2"><button class="second" id="pouce" disabled>👍 J'aime</button><button class="second" id="bof" disabled>👎 Bof</button></div>
    <label>Ma note pour le jury<select id="noteAuteur"><option value="">—</option><option value="10">10/10</option><option value="9">9/10</option><option value="8">8/10</option><option value="7">7/10</option><option value="6">6/10</option><option value="5">5/10</option><option value="4">4/10</option><option value="3">3/10</option><option value="2">2/10</option><option value="1">1/10</option></select></label>
    <label>Ma remarque (le jury la retient pour les prochaines vidéos)<textarea id="remAuteur" rows="3" maxlength="600" placeholder="Ex. : la dame doit être plus grande, le père en marcel sur le canapé…"></textarea></label>
    <button class="second" id="remOk" disabled style="width:100%;margin-top:6px">🎬 Envoyer au jury</button>
    <label>Légende<textarea id="legEdit" rows="4" maxlength="2200"></textarea></label>
    <button class="second" id="legOk" disabled style="width:100%;margin-top:6px">✏️ Enregistrer la légende</button>
    <label>Programmer la publication (heure de Paris)<input type="datetime-local" id="quand"></label>
    <button class="second" id="programmer" disabled style="width:100%;margin-top:6px">🗓️ Programmer sur TikTok</button>
    <label>Refaire cette vidéo<select id="refaireQuoi"><option value="texte">Nouvelle version du sketch (même sujet)</option><option value="voix">Mêmes répliques, nouvelles voix</option><option value="decors">Mêmes répliques, nouveaux décors</option></select></label>
    <button class="second" id="refaire" disabled style="width:100%;margin-top:6px">🔁 Refaire (15 à 40 min)</button>
    <div style="display:flex;gap:6px;margin-top:6px"><button class="second ancien" id="refaireVoix" disabled style="flex:1">🎙️ Juste la voix</button><button class="second" id="refaireDecor" disabled style="flex:1">🖼️ Juste le décor</button></div>
    <div id="quiBloc" style="display:none;margin-top:10px">
      <b>🗣️ Corriger qui parle</b>
      <p class="note">Chaque réplique avec son personnage : changez ceux qui sont faux, puis « Refaire ». Même son, mêmes décors : seul le personnage qui parle change.</p>
      <div id="quiListe"></div>
      <button class="second" id="quiOk" disabled style="width:100%;margin-top:6px">🔁 Refaire avec ces personnages</button>
      <button class="second" id="voixJustes" disabled style="width:100%;margin-top:6px">✅ Les voix sont justes (ajouter au banc d'essai)</button>
      <p class="note">« Refaire avec ces personnages » ou « Les voix sont justes » : la vidéo entre dans le banc d'essai des voix ; toute future modification du robot qui la rendrait fausse est refusée.</p>
    </div>
    <div id="castBloc" style="display:none;margin-top:10px">
      <b>🎭 Changer les personnages</b>
      <p class="note">Choisissez ce qui doit changer pour chaque personnage (le reste ne bouge pas), puis « Refaire ». Même son, mêmes répliques.</p>
      <div id="castListe"></div>
      <button class="second" id="castOk" disabled style="width:100%;margin-top:6px">🔁 Refaire avec ces personnages</button>
    </div>
    <div id="crBloc" style="display:none;margin-top:10px">
      <b>🛠️ Corriger d'après le compte rendu</b>
      <p class="note" id="crNote">Le robot reprend les problèmes signalés pour cette vidéo (points à vérifier, remarques du jury), les corrige et refait la vidéo sur le même son. La nouvelle version remplace l'ancienne dans la liste (elle garde sa place « À publier » ; une vidéo déjà publiée sur TikTok reste).</p>
      <button class="second" id="crOk" style="width:100%">🛠️ Corriger les problèmes signalés</button>
    </div>
    <div id="remBloc" style="display:none;margin-top:10px">
      <b>💬 Dis ce qui ne va pas, le robot corrige</b>
      <p class="note">Écris (ou dicte avec 🎤) ce qui ne va pas, comme à un monteur : « à 12 s c'est l'autre qui parle », « elle devrait être dans une cuisine », « le chat doit être noir ». Le robot comprend la remarque et refait la vidéo sur le même son.</p>
      <div style="display:flex;gap:6px;align-items:flex-start"><textarea id="remCorr" rows="3" maxlength="600" style="flex:1" placeholder="Ce qui ne va pas…"></textarea><button class="second" id="remMicro" title="Dicter" style="flex:none;width:52px">🎤</button></div>
      <button class="second" id="remCorrOk" disabled style="width:100%;margin-top:6px">🛠️ Corriger cette vidéo</button>
    </div>
  </details>
  <button class="second" id="comparer" style="display:none;width:100%;margin-top:6px">📺 Comparer avec l'original</button>
  <div id="suivi"></div>
</div></div>
<div id="toast"></div>
<div id="cote" style="display:none"><div class="cote-int">
  <button id="coteFermer" aria-label="Fermer" title="Fermer">✕</button>
  <div class="cote-col"><b>Original</b><div id="coteOrig"></div></div>
  <div class="cote-col"><b>Notre version</b><video id="coteNous" controls playsinline></video></div>
</div></div>
<script>
var VARS={};
const DATA = __DATA__, CONF = __CONF__;
{const s_=lireSuppr(); for(let i=DATA.length-1;i>=0;i--) if(s_[DATA[i].fichier]) DATA.splice(i,1)}   // supprimées sur cet appareil : jamais réaffichées
let OUTILS = __OUTILS__;
const API = "https://api.github.com/repos/" + CONF.depot;
const $ = s => document.querySelector(s);
let choisie = null, fichier = null, charge = null, armer = null;
function toast(t){const e=$("#toast");e.textContent=t;e.style.display="block";clearTimeout(e._t);e._t=setTimeout(()=>e.style.display="none",3200)}
function dateFr(d){try{return new Date(d+"T12:00:00").toLocaleDateString("fr-FR",{weekday:"long",day:"numeric",month:"long"})}catch(e){return d}}
function heureDe(v){const m=/_(\d{2})h(\d{2})_/.exec(v.fichier||"");return m?` à ${+m[1]} h ${m[2]}`:""}   // heure de fabrication (heure de Paris), lue dans le nom du fichier
function quand(v){const m=/(\d{4}-\d{2}-\d{2})_(\d{2})h(\d{2})/.exec(v.fichier||"");return m?m[1]+" "+m[2]+":"+m[3]:(v.date||"")}   // date + heure de fabrication
const recentsDabord=(a,b)=>quand(b[0]).localeCompare(quand(a[0]));    // du plus récent au plus ancien
function lireJeton(){try{return localStorage.getItem("jt_jeton")||""}catch(e){return window._jeton||""}}
function ecrireJeton(v){try{v?localStorage.setItem("jt_jeton",v):localStorage.removeItem("jt_jeton")}catch(e){window._jeton=v}}
// lectures « conditionnelles » : GitHub répond « rien de neuf » (304) sans compter dans le quota quand rien n'a changé
const ETAGS=new Map(); const CNX={etat:"",maj:0};
function marquerCnx(e){CNX.etat=e; if(e==="ok") CNX.maj=Date.now(); dessinerCnx()}
async function gh(chemin, opts={}){
  const j=lireJeton(); if(!j) throw new Error("régie non connectée");
  const lire=!opts.method||opts.method==="GET", cle=chemin.replace(/[?&]t=\d+/,"")+"|"+((opts.headers||{}).Accept||"");
  const memo=lire?ETAGS.get(cle):null;
  let r;
  try{r=await fetch(API+chemin,{cache:"no-store",...opts,headers:{"Authorization":"Bearer "+j,"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28",...(opts.body?{"Content-Type":"application/json"}:{}),...(memo?{"If-None-Match":memo.etag}:{}),...(opts.headers||{})}})}
  catch(e){marquerCnx("horsligne"); throw e}
  if(r.status===401){marquerCnx("cle"); throw new Error("jeton refusé (expiré ou incorrect)")}
  if(r.status===403) throw new Error("droits du jeton insuffisants");
  marquerCnx("ok");
  try{const x=r.headers.get("github-authentication-token-expiration"); if(x){const d=x.slice(0,10); if(/^\d{4}-\d{2}-\d{2}$/.test(d)&&d!==lireExpire()){ecrireExpire(d); rappelCle()}}}catch(e){}
  if(r.status===304&&memo) return new Response(memo.corps,{status:200,headers:{"Content-Type":memo.type}});
  if(lire&&r.ok&&r.headers.get("ETag")){try{const corps=await r.clone().text(); if(corps.length<4e6) ETAGS.set(cle,{etag:r.headers.get("ETag"),corps,type:r.headers.get("Content-Type")||""})}catch(e){}}
  return r;
}
// rappel avant l'expiration de la clé GitHub de l'appli (audit du 17 novembre, idée 16) : date lue dans la réponse de GitHub
// quand il la donne, sinon écrite par l'auteur dans Réglages ; bandeau 14 jours avant, rouge les 3 derniers jours
function lireExpire(){try{return localStorage.getItem("jt_cle_expire")||""}catch(e){return ""}}
function ecrireExpire(v){try{v?localStorage.setItem("jt_cle_expire",v):localStorage.removeItem("jt_cle_expire")}catch(e){}}
function joursAvantExpire(d,maintenant){if(!d) return null; const t=Date.parse(d+"T23:59:59"); if(isNaN(t)) return null; return Math.floor((t-(maintenant||Date.now()))/86400000)}
function rappelCle(){
  const d=lireExpire(), j=joursAvantExpire(d), z=document.getElementById("cleRappel"), e=document.getElementById("cleExpireEtat"), i=document.getElementById("cleExpire");
  if(i&&document.activeElement!==i) i.value=d;
  const date=d?new Date(d+"T12:00:00").toLocaleDateString("fr-FR",{day:"numeric",month:"long",year:"numeric"}):"";
  if(e) e.textContent=j==null?"Indiquez la date pour être prévenu 14 jours avant.":j<0?"🔴 Clé expirée le "+date+".":"Clé valable jusqu'au "+date+" ("+j+" jour"+(j>1?"s":"")+").";
  if(!z) return;
  if(j==null||j>14||!lireJeton()){z.style.display="none";return}
  z.style.display="block";
  z.innerHTML=(j<0?"🔴 Votre clé GitHub a expiré le "+date+" : ":(j<=3?"🔴":"🟠")+" Votre clé GitHub expire "+(j===0?"aujourd'hui":j===1?"demain":"dans "+j+" jours")+" ("+date+") : ")
    +'<a style="color:inherit;text-decoration:underline" href="https://github.com/settings/personal-access-tokens" target="_blank" rel="noopener">la prolonger ou en créer une</a>, puis la coller dans Réglages.';
}
function dessinerCnx(){                                                    // voyant : à jour / hors connexion / clé expirée
  const z=document.getElementById("cnx"); if(!z) return;
  const s=CNX.maj?Math.round((Date.now()-CNX.maj)/1000):null;
  const [c,t]=!navigator.onLine||CNX.etat==="horsligne"?["🟠","hors connexion"]:CNX.etat==="cle"?["🔴","clé GitHub expirée (Réglages)"]
    :!lireJeton()?["⚪","régie non connectée"]:s==null?["⚪","…"]:["🟢","à jour "+(s<60?"il y a "+s+" s":"il y a "+Math.round(s/60)+" min")];
  const h=`${c} ${t}`; if(z.textContent!==h) z.textContent=h;
}
// mode panne : GitHub (Actions, API, Pages) en panne -> bandeau clair au lieu d'une barre figée (githubstatus.com, toutes les 10 min)
async function verifierPanne(){
  try{
    const r=await fetch("https://www.githubstatus.com/api/v2/components.json",{cache:"no-store"}); if(!r.ok) return;
    const c=((await r.json()).components||[]).filter(x=>/^(Actions|API Requests|Pages)$/.test(x.name)&&x.status!=="operational");
    const nom={"Actions":"les fabrications (GitHub Actions)","API Requests":"les boutons du site (API GitHub)","Pages":"la mise en ligne du site (GitHub Pages)"};
    const z=$("#panneGH"); if(!z) return;
    z.style.display=c.length?"":"none";
    z.innerHTML=c.length?`🛠️ <b>Panne chez GitHub</b> en ce moment : ${c.map(x=>nom[x.name]||x.name).join(", ")} ${c.some(x=>x.status==="major_outage")?"ne marchent pas":"sont ralenti(e)s"}. Ce n'est pas le robot : les vidéos repartent toutes seules quand GitHub est réparé (aucune demande perdue). <a style="color:var(--bleu)" href="https://www.githubstatus.com" target="_blank" rel="noopener">Suivre la panne ↗</a>`:"";
  }catch(e){}
}
setTimeout(verifierPanne,2500); setInterval(verifierPanne,600000);
setInterval(dessinerCnx,5000); addEventListener("online",dessinerCnx); addEventListener("offline",()=>marquerCnx("horsligne"));
function majBandeau(){$("#bandeauCnx").style.display=lireJeton()?"none":""; $("#oublier").style.display=lireJeton()?"":"none"}
// ------------------------------------------------ interrupteur publication automatique (Réglages → Publication)
let auto = null;
function afficherAuto(){
  const b=$("#inter"); b.classList.toggle("on",auto===true); b.disabled=(auto===null);
  $("#autoTitre").textContent = auto===null ? "Publication automatique" : (auto ? "Publication automatique : ACTIVÉE" : "Publication automatique : COUPÉE");
  $("#autoAide").textContent = auto===null ? (lireJeton()?"Lecture du réglage…":"Connectez la régie pour utiliser ce réglage.")
    : (auto ? "Chaque vidéo part toute seule sur TikTok dès qu'elle est prête." : "Les vidéos attendent votre feu vert (onglet Vidéos).");
}
async function lireAuto(){
  if(!lireJeton()||!CONF.depot){auto=null;afficherAuto();return}
  try{const r=await gh("/actions/variables/PUBLICATION_AUTO");
    if(r.status===404){auto=false}else{const v=await r.json();auto=(String(v.value).trim()==="1")}
  }catch(e){auto=null;afficherAuto();$("#autoAide").textContent="Erreur : "+e.message;return}
  afficherAuto();
}
$("#inter").onclick=async()=>{
  const voulu=!auto; $("#inter").disabled=true;
  try{
    const corps=JSON.stringify({name:"PUBLICATION_AUTO",value:voulu?"1":"0"});
    let r=await gh("/actions/variables/PUBLICATION_AUTO",{method:"PATCH",body:corps});
    if(r.status===404) r=await gh("/actions/variables",{method:"POST",body:corps});
    if(!r.ok) throw new Error("GitHub a répondu "+r.status);
    auto=voulu; toast(voulu?"Publication automatique activée":"Publication automatique coupée : les vidéos attendront votre feu vert");
  }catch(e){toast("Impossible : "+e.message)}
  afficherAuto();
};
$("#oublier").onclick=()=>{ecrireJeton(""); auto=null; afficherAuto(); majBoutons(); majBandeau(); chargerReglages(); toast("Régie déconnectée")};
// ------------------------------------------------ voyants des outils payants (d'après la dernière vidéo de l'historique)
const RECHARGE={claude:"https://console.anthropic.com/settings/billing",mistral:"https://console.mistral.ai/usage",gemini:"https://aistudio.google.com/rate-limit",groq:"https://console.groq.com/settings/limits",github:"https://github.com/marketplace/models",
  voix:"https://elevenlabs.io/app/subscription",decors:"https://modal.com/settings/usage"};
let CRED=null;                                                             // contrôle en direct (episodes/credits.json : bouton « Vérifier maintenant » et chaque vidéo)
const ETATS={ok:["vert","OK"],epuise:["rouge","quota ou crédit épuisé"],cle:["rouge","clé refusée"],erreur:["rouge","ne répond pas"],limite:["orange","limite par minute atteinte (compte à vérifier)"],absent:["gris","pas de clé"],ferme:["gris","service pas ouvert par GitHub pour ce compte (sauté)"],secours:["rouge","crédit épuisé"]};
function voyantsDirect(){
  const c=CRED, e=(k,nom,quoi)=>{const x=ETATS[c[k]]||["gris","pas encore vérifié"]; return [k,x[0],`${nom} : ${x[1]}${quoi&&c[k]==="ok"?" — "+quoi:""}`]};
  const l=[e("claude","Claude","écriture et doublage"),e("mistral","Mistral (gratuit)","relais de Claude pour l'écriture"),e("gemini","Gemini (gratuit)","relais de Claude pour les images et le contrôle"),e("groq","Groq (gratuit)","écoute des voix et relecture du dialogue"),e("github","GitHub Models (gratuit, sans clé)","IA de secours")];
  const v=c.elevenlabs; l.push(["voix",(ETATS[v]||["gris"])[0],"ElevenLabs : "+((ETATS[v]||[0,"pas encore vérifié"])[1])+(v==="epuise"?", le robot utilise les voix gratuites":"")]);
  const m=c.modal, dep=typeof c.modal_depense==="number"?` — ${c.modal_depense.toFixed(2).replace(".",",")} $ dépensés ce mois sur ${Math.round(c.modal_plafond||30)} $`:"";
  l.push(m==="budget"?["decors","orange","Modal : budget du mois presque atteint, coupé jusqu'au mois prochain (décors dessinés)"+dep]
    :["decors",(ETATS[m]||["gris"])[0],"Modal : "+((ETATS[m]||[0,"pas encore vérifié"])[1])+(m==="ok"?" (décors IA)":"")+dep]);
  if(c.ia==="aucune") l.unshift(["claude","rouge","Aucune IA ne répond : le robot utilise les sketchs de secours"]);
  return l;
}
function voyants(){
  if(CRED&&CRED.date&&(!OUTILS||!OUTILS.date||new Date(CRED.date)>=new Date(OUTILS.date))) return voyantsDirect();
  const o=(OUTILS&&OUTILS.outils)||null, g=(t)=>["gris",t];
  const c=!o||!o.claude?g("Claude : pas encore d'information")
    :o.claude==="ok"?["vert","Claude : OK"]
    :o.claude==="secours"?["rouge","Claude : crédit épuisé, le robot utilise les sketchs de secours"]
    :o.claude==="absent"?["rouge","Claude : pas de clé, le robot utilise les sketchs de secours"]:g("Claude : pas encore d'information");
  const v=!o||!o.voix?g("ElevenLabs : pas encore d'information")
    :o.voix==="elevenlabs"?["vert","ElevenLabs : OK"]
    :(o.voix==="chatterbox"||o.voix==="piper")?["rouge","ElevenLabs : indisponible, le robot utilise les voix gratuites ("+(o.voix==="piper"?"Piper":"Chatterbox")+")"]
    :o.voix==="tiktok"?g("ElevenLabs : non utilisé (son de la vidéo TikTok)"):g("ElevenLabs : pas encore d'information");
  const d=!o||!o.decors?g("Modal : pas encore d'information")
    :o.decors==="ia"?["vert","Modal : OK (décors IA)"]
    :o.decors==="dessines"?["rouge","Modal : décors IA indisponibles ou coupés, le robot dessine les décors"]:g("Modal : pas encore d'information");
  if(o&&o.claude==="ok"&&o.eco) c[1]="Claude : OK (mode économique)";
  return [["claude",...c],["voix",...v],["decors",...d]];
}
const esc=t=>String(t??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
// 🔍 nouveaux créateurs proposés (episodes/decouvertes.json, moteur/decouverte.py)
function rendreDecouvertes(d){
  const z=$("#decouvertes"); if(!z) return;
  if(!d.profils.length){z.innerHTML=`<p class="note">Aucun nouveau créateur trouvé le ${esc(d.date)}.</p>`;return}
  z.innerHTML=d.profils.map(f=>`<div class="auto"><div class="txt"><b>@${esc(f.profil)}</b>${f.pays?` <span class="badge att">🌍 ${esc(f.pays)}</span>`:""}<small>${Number(f.vues_mediane).toLocaleString("fr-FR")} vues par vidéo (médiane) · ${f.recentes_30j} vidéo(s) ce mois-ci${f.exemple?` · <a style="color:var(--bleu)" href="${esc(f.exemple)}" target="_blank" rel="noopener">voir une vidéo ↗</a>`:""}</small></div>
    <button class="second" data-ajout="${esc(f.profil)}" style="flex:none;padding:8px 12px">➕</button><button class="second" data-jamais="${esc(f.profil)}" style="flex:none;padding:8px 12px">🚫</button></div>`).join("");
  const ajoute=(sel,p)=>{const t=document.querySelector(`[data-var="${sel}"]`); if(!t) return; if(!new RegExp("@?"+p.replace(/[.\-]/g,"\\$&")+"\\b","i").test(t.value)) t.value=(t.value.trim()?t.value.trim()+"\n":"")+"@"+p; t.scrollIntoView({behavior:"smooth",block:"center"}); toast("@"+p+" ajouté : touchez OK pour enregistrer")};
  z.querySelectorAll("[data-ajout]").forEach(b=>b.onclick=()=>ajoute("PROFILS_TIKTOK",b.dataset.ajout));
  z.querySelectorAll("[data-jamais]").forEach(b=>b.onclick=()=>ajoute("PROFILS_INTERDITS",b.dataset.jamais));
}
// 🏪 vitrine du profil (episodes/vitrine.json, moteur/vitrine.py)
function rendreVitrine(v){
  const z=$("#vitrine"); if(!z) return;
  z.innerHTML=`<p class="note"><b>Bio</b> (80 caractères au plus) :</p>`+v.bios.map((b,k)=>`<div class="auto"><div class="txt"><small>${esc(b)}</small></div><button class="second" data-bio="${k}" style="flex:none;padding:8px 12px">📋 Copier</button></div>`).join("")+
    (v.epingles&&v.epingles.length?`<p class="note"><b>Vidéos à épingler</b> (les plus vues, 3 histoires différentes) :</p>`+v.epingles.map(e=>`<div><small>📌 ${esc(e.titre)} · ${Number(e.vues).toLocaleString("fr-FR")} vues ${e.url?`<a style="color:var(--bleu)" href="${esc(e.url)}" target="_blank" rel="noopener">ouvrir ↗</a>`:""}</small></div>`).join(""):"")+
    `<p class="note"><b>Photo de profil</b> : <a style="color:var(--bleu)" href="${esc(v.photo||"logo-512.png")}" download>télécharger le logo ⬇</a></p><p class="note">Préparé le ${esc(v.date)}.</p>`;
  z.querySelectorAll("[data-bio]").forEach(b=>b.onclick=async()=>{try{await navigator.clipboard.writeText(v.bios[+b.dataset.bio]); toast("Bio copiée ✓ : collez-la dans TikTok")}catch(e){toast("Copie impossible : sélectionnez le texte")}});
}
// 🩺 essai de la nuit (episodes/sante.json, moteur/essai_nuit.py ; choix de l'auteur du 4 décembre)
function rendreSante(d){
  if(d&&Array.isArray(d.essais)){AUJ.sante=d; try{rendreAujourdhui()}catch(e){}}
  const z=$("#sante"); if(!z||!d||!Array.isArray(d.essais)) return;
  const ic={ok:"✅",attention:"🟠",panne:"❌"}, p=d.essais.filter(e=>e.etat==="panne").length;
  $("#resumeSante").textContent=p?`(❌ ${p})`:"✅";
  z.innerHTML=`<p class="note">Dernier essai : ${new Date(d.date).toLocaleString("fr-FR",{dateStyle:"full",timeStyle:"short"})}</p>`+d.essais.map(e=>`<div class="${e.etat==="panne"?"alerte":""}" style="margin:4px 0">${ic[e.etat]||"?"} <b>${esc(e.outil)}</b> : ${esc(e.detail)}</div>`).join("");
}
// 🧯 registre des pannes (episodes/pannes.json, moteur/pannes.py)
function rendrePannes(p){
  if(p&&typeof p==="object"){AUJ.pannes=p; try{rendreAujourdhui()}catch(e){}}
  const z=$("#pannes"); if(!z) return;
  const lim=new Date(Date.now()-30*864e5).toISOString().slice(0,10);
  const l=Object.entries(p).map(([f,e])=>[f,e,Object.entries(e.jours||{}).filter(([d])=>d>=lim).reduce((a,[,c])=>a+c,0)]).filter(x=>x[2]>0).sort((a,b)=>b[2]-a[2]).slice(0,12);
  $("#resumePannes").textContent=l.length?`(${l.length})`:"";
  z.innerHTML=l.length?l.map(([f,e,n])=>`<div class="alerte"><b>${n} fois</b> en 30 jours${e.etape?" · "+esc(e.etape):""} · dernière le ${esc(e.derniere)}<br><small>${esc(e.exemple).slice(0,200)}</small></div>`).join(""):`<p class="note">Aucune panne ces 30 derniers jours ✓</p>`;
}
// 🎵 profils en difficulté (episodes/profils_etat.json, profils_tiktok.surveiller ; idée 8 du 15 novembre)
function rendreProfilsEtat(E){
  const z=$("#profilsEtat"); if(!z) return;
  const mal=Object.entries((E&&E.profils)||{}).filter(([,a])=>a.etat&&a.etat!=="ok");
  if(!mal.length){z.innerHTML=E&&E.date?`<p class="note">✅ Tous vos profils publient encore (vérifié le ${dateFr(E.date)}).</p>`:"";return}
  z.innerHTML=mal.map(([p,a])=>`<div class="alerte" style="margin:4px 0;display:flex;gap:8px;align-items:center"><span style="flex:1">${a.etat==="introuvable"?"⚠️ <b>@"+esc(p)+"</b> introuvable (compte supprimé, privé ou bloqué)":"💤 <b>@"+esc(p)+"</b> : rien publié depuis "+(a.jours||"30+")+" jours"}</span><button class="second" data-retirer="${esc(p)}" style="flex:none;padding:6px 10px">Retirer</button></div>`).join("");
  z.querySelectorAll("[data-retirer]").forEach(b=>b.onclick=()=>{const t=document.querySelector('[data-var="PROFILS_TIKTOK"]'); if(!t) return;
    const p=b.dataset.retirer.toLowerCase(); t.value=t.value.split(/\n/).filter(l=>!new RegExp("@?"+p.replace(/[.*+?^${}()|[\]\\]/g,"\\$&")+"\\b","i").test(l.trim())).join("\n");
    const e_=document.querySelector('[data-enr="PROFILS_TIKTOK"]'); if(e_) e_.click(); b.closest(".alerte").remove()});
}
// 📈 courbe des vues des 48 premières heures (episodes/courbes.json, stats.noter_courbes ; idée 14 du 15 novembre)
let COURBES={};
function vuesA(p,h){                                                       // vues à l'heure h (interpolées), ou null si pas encore là
  if(!p||!p.length||p[p.length-1][0]<h) return null;
  if(h<=p[0][0]) return p[0][1]*h/Math.max(0.5,p[0][0]);
  for(let k=1;k<p.length;k++) if(p[k][0]>=h){const [a,va]=p[k-1],[b,vb]=p[k]; return va+(vb-va)*(h-a)/Math.max(0.01,b-a)}
  return null;
}
function afficherCommentaire(v){            // commentaire de relance préparé par le robot (audit du 17 novembre, idée 14)
  const b=$("#commentaireBox"); if(!b) return; const c=(v&&v.commentaire)||"";
  b.style.display=c?"block":"none"; $("#commentaireTxt").textContent=c;
  const ax=$("#axesJury"), A=(v&&v.jury_axes)||null;                         // 8 notes séparées du jury (18 décembre, P14)
  if(ax){const N={technique:"Technique",dessin:"Dessin",fidelite:"Fidélité à l'original",animation:"Animation",jeu:"Jeu d'acteur",comprehension:"Compréhension",humour:"Humour",retention:"Rétention"};
    ax.style.display=A?"block":"none";
    if(A) ax.innerHTML="🎬 Jury en détail : "+Object.keys(N).map(k=>`${N[k]} <b>${A[k]==null?"non évalué":A[k]+"/10"}</b>`).join(" · ");}
  const z=$("#coutFiche"), k=(v&&v.couts)||{};                              // coût de la vidéo (idée 32)
  if(z){const u=coutVideo(k); z.style.display=Object.keys(k).length?"block":"none";
    z.textContent="💶 Coût de cette vidéo : "+(u<0.005?"0 €":"≈ "+(u*0.93).toFixed(2).replace(".",",")+" €")+" — Claude "+(k.claude_usd||0).toFixed(2)+" $, ElevenLabs "+(k.eleven_caracteres||0)+" caractères, GPU Modal "+(k.gpu_s||0)+" s"
      +(k.modal_mesure_usd!=null?" (Modal mesuré : "+k.modal_mesure_usd.toFixed(2)+" $)":"")+" ; IA gratuites : 0 €"}
}
function coutVideo(k){k=k||{}; return k.total_usd!=null?+k.total_usd:(+(k.claude_usd||0)+(k.eleven_caracteres||0)*0.00022+(k.gpu_s||0)*0.00031)}
// tableau de bord de la semaine (audit du 17 novembre, idée 29) : fabriquées, publiées, vues et abonnés gagnés, dépenses
function rendreSemaine(st){
  const z=$("#semaine"); if(!z) return;
  const fr=n=>Number(n||0).toLocaleString("fr-FR"), il7=Date.now()-7*864e5, sem=new Date(il7);
  const jourDe=v=>{const m=/^(\d{4}-\d{2}-\d{2})_(\d{2})h(\d{2})/.exec(v.fichier||""); return m?new Date(m[1]+"T"+m[2]+":"+m[3]+":00"):(v.date?new Date(v.date):null)};
  const tk=DATA.filter(v=>v.origine==="tiktok"||v.filiere==="tiktok"||v.source), faites=tk.filter(v=>{const d=jourDe(v); return d&&d>=sem&&!v.essai});
  const vids=(st&&st.videos)||[], pub=vids.filter(x=>x.date&&x.date*1000>=il7);
  const S=STATS_LIVE||{}, gA=gainAbonnes(S.abonnes_hist,sem), gV=gainAbonnes(S.vues_hist,sem);
  const premier=(S.vues_hist&&S.vues_hist.length)?new Date(S.vues_hist[0].t):null, partiel=premier&&premier>sem;
  const dep=faites.reduce((a,v)=>a+coutVideo(v.couts),0), conf=faites.filter(v=>v.confiance!=null), mc=conf.length?Math.round(conf.reduce((a,v)=>a+v.confiance,0)/conf.length):null;
  const sg=g=>g==null?"–":(g>0?"+":"")+fr(g);
  z.innerHTML=`<div class="chiffres">
    <div><b>${faites.length}</b>vidéos fabriquées</div><div><b>${pub.length}</b>vidéos publiées</div>
    <div><b>${sg(gV)}</b>vues gagnées${partiel?" (depuis le "+premier.toLocaleDateString("fr-FR")+")":""}</div><div><b>${sg(gA)}</b>abonnés gagnés</div>
    <div><b>${dep<0.005?"0 €":"≈ "+(dep*0.93).toFixed(2).replace(".",",")+" €"}</b>dépenses (Claude, ElevenLabs, Modal)</div><div><b>${mc==null?"–":mc+"/100"}</b>confiance moyenne</div></div>
    <p class="note">${pub.length?"Meilleure vidéo publiée cette semaine : "+(()=>{const b=[...pub].sort((a,b)=>(b.vues||0)-(a.vues||0))[0]; return "« "+String(b.description||"").slice(0,50).replace(/</g,"&lt;")+" » ("+fr(b.vues)+" vues)"})():"Aucune vidéo publiée ces 7 derniers jours."} Les IA gratuites ne coûtent rien.</p>`;
}
function rendreCourbe(v){
  const z=$("#courbe"); if(!z) return; const e=COURBES[v.fichier];
  if(!e||!e.p||e.p.length<2){z.style.display="none";return}
  const H=[...Array(49).keys()], moi=H.map(h=>vuesA(e.p,h)), autres=Object.entries(COURBES).filter(([k])=>k!==v.fichier).map(([,x])=>x.p);
  const moy=H.map(h=>{const l=autres.map(p=>vuesA(p,h)).filter(x=>x!=null).sort((a,b)=>a-b); return l.length>=2?l[Math.floor(l.length/2)]:null});
  const max=Math.max(1,...moi.filter(x=>x!=null),...moy.filter(x=>x!=null)), W_=320, H_=110;
  const pts=l=>l.map((y,h)=>y==null?null:`${(h/48*W_).toFixed(1)},${(H_-y/max*H_).toFixed(1)}`).filter(Boolean).join(" ");
  const der=e.p[e.p.length-1], hd=Math.min(48,Math.floor(der[0])), m_=moy[hd];
  const fois=m_?der[1]/Math.max(1,m_):null;
  z.innerHTML=`<p class="note" style="margin:0 0 4px"><b>📈 Vues des 48 premières heures</b> · ${der[1].toLocaleString("fr-FR")} vues à ${String(der[0]).replace(".",",")} h`+
    (fois?` · <b>×${fois.toFixed(1).replace(".",",")}</b> la moyenne (${Math.round(m_).toLocaleString("fr-FR")})`:"")+`</p>`+
    `<svg viewBox="-2 -4 ${W_+4} ${H_+18}" style="width:100%;height:auto;background:var(--carte);border-radius:10px">`+
    `<polyline points="${pts(moy)}" fill="none" stroke="#888" stroke-width="2" stroke-dasharray="5 4"/>`+
    `<polyline points="${pts(moi)}" fill="none" stroke="var(--jaune)" stroke-width="3"/>`+
    [0,12,24,36,48].map(h=>`<text x="${h/48*W_}" y="${H_+14}" font-size="10" fill="#888" text-anchor="middle">${h} h</text>`).join("")+`</svg>`+
    `<p class="note" style="margin:2px 0 0">Jaune : cette vidéo · pointillés : vos vidéos en moyenne</p>`;
  z.style.display="";
}
// 📈 recette du succès (episodes/recette.json, moteur/recette.py)
function rendreRecette(r){
  if(r){AUJ.recette=r; try{rendreAujourdhui()}catch(e){}}
  const z=$("#recette"); if(!z) return;
  const ligne=(x,bon)=>`<div><span style="flex:0 0 62%">${bon?"✅":"⚠️"} ${String(x.critere).replace(/</g,"&lt;")} : <b>${String(x.valeur).replace(/</g,"&lt;")}</b></span><span class="b" style="width:${Math.min(30,Math.round(x.fois*12))}%;${bon?"":"background:var(--rouge)"}"></span><b>×${String(x.fois).replace(".",",")}</b></div>`;
  z.innerHTML=`<p class="note">${r.videos} vidéo(s) avec des vues, ${r.moyenne} vues en moyenne. « ×2 » = deux fois plus de vues que la moyenne.</p>`+
    (r.plus.length?`<p class="note"><b>Ce qui marche</b></p><div class="barres">${r.plus.map(x=>ligne(x,true)).join("")}</div>`:"")+
    (r.moins.length?`<p class="note"><b>Ce qui marche moins</b></p><div class="barres">${r.moins.map(x=>ligne(x,false)).join("")}</div>`:"")+
    (!r.plus.length&&!r.moins.length?`<p class="note">Rien de net pour l'instant : il faut plus de vidéos.</p>`:"")+
    rendreEssaisMonde(r);
}
function rendreEssaisMonde(r){                                             // essais du 21 novembre : vues hors de France + premier essai
  const e=r.essais||{}, S=r.sorties||{}, esc=x=>String(x).replace(/</g,"&lt;");
  let h=`<p class="note" style="margin-top:12px"><b>🌍 Essais en cours (vues dans le monde)</b></p>`;
  const ks=Object.keys(e);
  h+=ks.length?ks.map(k=>`<p class="note">${esc(k)} : `+e[k].map(x=>`<b>${esc(x[0])}</b> ${x[1]} vues en moyenne (${x[2]} vidéo${x[2]>1?"s":""})`).join(" · ")+`</p>`).join("")
    :`<p class="note">Pas encore de vidéo publiée depuis le début des essais (créneau francophonie, sous-titres anglais).</p>`;
  const EC=r.essais_controles||{};                                         // vrais essais comparatifs (18 décembre, P15)
  if(Object.keys(EC).length) h+=`<p class="note" style="margin-top:12px"><b>🧪 Essais comparatifs</b> (une seule chose testée à la fois, vues à 24 h)</p>`+
    Object.entries(EC).map(([k,x])=>`<p class="note">${esc(k)} : `+Object.entries(x.variantes||{}).map(([v,a])=>`<b>${esc(v)}</b> ${a[1]} vues (${a[0]} vidéo${a[0]>1?"s":""})`).join(" · ")+` — <i>${esc(x.verdict||"")}</i></p>`).join("");
  const HT=Object.entries(r.hashtags||{}).sort((a,b)=>b[1]-a[1]);              // idée 8 : hashtags qui font des vues
  if(HT.length>=4) h+=`<p class="note"><b>#️⃣ Hashtags</b> — qui marchent : `+HT.slice(0,5).map(x=>`#${esc(x[0])} ×${x[1]}`).join(" · ")+
    ` ; qui marchent moins : `+HT.slice(-3).reverse().map(x=>`#${esc(x[0])} ×${x[1]}`).join(" · ")+` (le robot met les premiers en tête, retire ceux sous ×0,6)</p>`;
  h+=`<p class="note">Les pays des spectateurs ne sont visibles que dans TikTok : Outils du créateur → Statistiques → Spectateurs → Lieux.</p>`;
  h+=`<p class="note" style="margin-top:12px"><b>🚀 Vidéos sorties du premier essai</b> (${S.seuil||1000} vues et plus : TikTok les a montrées au-delà du premier petit groupe)</p>`;
  h+=S.n?`<p class="note">${S.n} vidéo(s) : `+(S.videos||[]).map(v=>`« ${esc(v[0])} » <b>${v[1]}</b>`).join(" · ")+`</p>`+
     ((S.communs||[]).length?`<p class="note">Ce qu'elles ont en commun : `+S.communs.map(c=>`${esc(c[0])} <b>${esc(c[1])}</b> (${Math.round(c[2]*100)} %)`).join(" · ")+`</p>`:"")
    :`<p class="note">Aucune pour l'instant : le but est qu'une vidéo dépasse ce seuil, TikTok l'élargit alors tout seul (d'abord à toute la francophonie).</p>`;
  return h;
}
// ⏱️ temps par étape de la dernière vidéo (historique "temps", "temps_lents") et moyenne des 10 dernières
function rendreTemps(h){
  const avec=(h||[]).filter(e=>e.fichier&&e.temps&&typeof e.temps==="object"&&!e.essai); if(!avec.length||!$("#tempsFab")) return;
  const d=avec[avec.length-1], lents=new Set(d.temps_lents||[]), tot=o=>Object.values(o).reduce((a,x)=>a+(+x||0),0);
  const max=Math.max(...Object.values(d.temps).map(x=>+x||0),1), mn=x=>x>=60?Math.round(x/60)+" min":Math.round(x)+" s";
  const dix=avec.slice(-10), moy=dix.reduce((a,e)=>a+tot(e.temps),0)/dix.length;
  $("#tempsFab").innerHTML=`<p class="note">« ${String(d.titre||"").replace(/</g,"&lt;").slice(0,60)} » : <b>${mn(tot(d.temps))}</b> en tout (moyenne des ${dix.length} dernières : ${mn(moy)}).</p>`+
    Object.entries(d.temps).map(([k,x])=>`<div><span style="flex:0 0 46%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${lents.has(k)?"⚠️ ":""}${k.replace(/</g,"&lt;")}</span><span class="b" style="width:${Math.max(2,Math.round(x/max*40))}%;${lents.has(k)?"background:var(--rouge)":""}"></span><b>${mn(x)}</b></div>`).join("");
  $("#resumeTemps").textContent=lents.size?"⚠️":"";
}
function rendreOutils(){
  const l=voyants();
  $("#voyants").innerHTML=l.map(([k,coul,t])=>`<div class="voyant"><span class="point ${coul}"></span><span class="t">${t}</span><a href="${RECHARGE[k]}" target="_blank" rel="noopener">${k==="mistral"||k==="gemini"||k==="groq"||k==="github"?"Quotas ↗":"Recharger ↗"}</a></div>`).join("");
  $("#outilsDate").textContent=CRED&&CRED.date?"Vérifié le "+new Date(CRED.date).toLocaleString("fr-FR",{dateStyle:"short",timeStyle:"short"})+".":
    OUTILS&&OUTILS.outils&&OUTILS.date?"D'après la dernière vidéo ("+dateFr(OUTILS.date)+").":"Les voyants s'allument après la prochaine vidéo.";
  const rouges=l.filter(x=>x[1]==="rouge");
  $("#resumeOutils").textContent=rouges.length?"⚠️":"";
  $("#alerteCredit").innerHTML=rouges.length?`<div class="alerte">⚠️ ${rouges.map(x=>x[2].split(" :")[0]).join(", ")} : crédit à vérifier (⚙️ Réglages → Crédits et outils). Les vidéos sortent quand même avec les outils gratuits.</div>`:"";
}
// 🥊 chaînes concurrentes proposées (episodes/concurrentes_proposees.json, moteur/concurrence.py)
function rendreConcurrentes(d){
  const z=$("#concurrentes"); if(!z||!d||!Array.isArray(d.profils)) return;
  if(!d.profils.length){z.innerHTML=`<p class="note">Aucune chaîne du même genre trouvée le ${esc(d.date)}.</p>`;return}
  z.innerHTML=`<p class="note">Trouvées le ${esc(d.date)} (de la plus ressemblante à la moins) :</p>`+d.profils.map(f=>`<div class="auto"><div class="txt"><b>@${esc(f.profil)}</b> <span class="badge ${f.ressemblance>=50?"ok":"att"}">ressemblance ${f.ressemblance}/100</span>
    <small>✔ texte : ${esc(f.texte)}<br>✔ format : ${esc(f.format)}<br>${f.image_verifiee?"✔":"?"} image : ${esc(f.image||"non vérifiée")}${(f.createurs_communs||[]).length?`<br>Créateurs repris comme vous : ${f.createurs_communs.map(x=>"@"+esc(x)).join(", ")}`:""}${f.exemple?` · <a style="color:var(--bleu)" href="${esc(f.exemple)}" target="_blank" rel="noopener">voir ↗</a>`:""}</small></div>
    <button class="second" data-conc="${esc(f.profil)}" style="flex:none;padding:8px 12px">➕</button><button class="second" data-jamais="${esc(f.profil)}" style="flex:none;padding:8px 12px">🚫</button></div>`).join("");
  const ajoute=(sel,p)=>{const t=document.querySelector(`[data-var="${sel}"]`); if(!t) return; if(!new RegExp("@?"+p.replace(/[.\-]/g,"\\$&")+"\\b","i").test(t.value)) t.value=(t.value.trim()?t.value.trim()+"\n":"")+"@"+p; t.scrollIntoView({behavior:"smooth",block:"center"}); toast("@"+p+" ajouté : touchez OK pour enregistrer")};
  z.querySelectorAll("[data-conc]").forEach(b=>b.onclick=()=>ajoute("CHAINES_CONCURRENTES",b.dataset.conc));
  z.querySelectorAll("[data-jamais]").forEach(b=>b.onclick=()=>ajoute("PROFILS_INTERDITS",b.dataset.jamais));
}
$("#chercherConcurrentes").onclick=()=>{
  if(!lireJeton()){toast("Connectez d'abord la régie (une seule fois)");return}
  lancerFlux("concurrence.yml",$("#chercherConcurrentes"),"🔍 Recherche de chaînes concurrentes (10 à 30 min)…",null,$("#suiviConcurrentes"),
    async ok=>{ if(ok){ try{rendreConcurrentes(await lireEpisode("concurrentes_proposees.json"))}catch(e){} toast("Recherche terminée ✓")} });
};
function rendreStudio(d){                                                 // 📊 statistiques TikTok Studio (11 décembre, idée 6)
  const z=$("#studioRes"); if(!z||!d) return;
  const pc=x=>x==null?"—":Math.round(100*x)+" %", s_=x=>x==null?"—":Math.round(x)+" s";
  const ligne=v=>`<li>${esc(String(v.titre||v.fichier||"?").slice(0,60))} : ${pc(v.complet)} jusqu'au bout, ${s_(v.duree_moy)} en moyenne${v.vues?", "+Math.round(v.vues)+" vues":""}</li>`;
  const liste=(o,n)=>Object.entries(o||{}).slice(0,n).map(([k,x])=>`${esc(k)} ${x<=1?pc(x):Math.round(x)}`).join(" · ")||"—";
  $("#resumeStudio").textContent=d.videos?`(${d.videos} vidéos)`:"";
  z.innerHTML=`<p class="note">Lu le ${new Date(d.date).toLocaleDateString("fr-FR")} : ${d.videos} vidéo(s).</p>
   <p>Regardées jusqu'au bout (médiane) : <b>${pc(d.complet_median)}</b> · durée moyenne regardée : <b>${s_(d.duree_moy_mediane)}</b>${d.part_regardee_mediane!=null?" · part de la vidéo regardée : <b>"+pc(d.part_regardee_mediane)+"</b>":""}</p>
   ${(d.meilleures||[]).length?"<p>Celles qui retiennent le mieux :</p><ul>"+d.meilleures.map(ligne).join("")+"</ul>":""}
   ${(d.moins_bonnes||[]).length?"<p>Celles qu'on quitte le plus vite :</p><ul>"+d.moins_bonnes.map(ligne).join("")+"</ul>":""}
   ${Object.keys(d.par_lieu||{}).length?"<p>Jusqu'au bout selon le lieu : "+liste(d.par_lieu,8)+"</p>":""}
   <p>Pays : ${liste(d.pays,8)}</p><p>Sources des vues : ${liste(d.sources,6)}</p>`}
$("#studioFichier").onchange=async ev=>{
  const f=ev.target.files&&ev.target.files[0]; if(!f) return;
  if(!lireJeton()){toast("Connectez d'abord la régie (une seule fois)");return}
  if(f.size>8e6){toast("Fichier trop gros (8 Mo au plus)");return}
  const et=$("#studioEtat"); et.textContent="⏳ Envoi du fichier…";
  try{
    const b=new Uint8Array(await f.arrayBuffer()); let bin=""; for(let k=0;k<b.length;k+=0x8000) bin+=String.fromCharCode.apply(null,b.subarray(k,k+0x8000));
    const nom=new Date().toISOString().slice(0,10)+"_"+f.name.replace(/[^\w.\-]+/g,"_").slice(-60);
    const r=await gh(`/contents/episodes/tiktok_studio/${nom}`,{method:"PUT",body:JSON.stringify({message:"Statistiques TikTok Studio déposées",branch:CONF.branche,content:btoa(bin)})});
    if(!r.ok) throw new Error("GitHub "+r.status);
    et.textContent="✅ Fichier déposé : lecture par le robot (1 à 2 minutes)…";
    let n=0; const t=setInterval(async()=>{n++; try{const d=await lireEpisode("tiktok_studio.json"); if(d&&d.date&&Date.now()-new Date(d.date)<10*60e3){clearInterval(t); rendreStudio(d); et.textContent="✅ Statistiques lues"}}catch(e){} if(n>30){clearInterval(t); et.textContent="⏳ Lecture plus longue que prévu : revenez dans quelques minutes"}},10000);
  }catch(e){et.textContent="❌ Envoi impossible ("+e.message+")"}
};
$("#essaiNuit").onclick=()=>{                                            // essai de la nuit lancé tout de suite
  if(!lireJeton()){toast("Connectez d'abord la régie (une seule fois)");return}
  lancerFlux("essai_nuit.yml",$("#essaiNuit"),"🩺 Essai de chaque outil (2 à 5 min)…",null,$("#suiviSante"),
    async ok=>{ try{rendreSante(await lireEpisode("sante.json"))}catch(e){} if(ok) toast("Essai terminé ✓") });
};
$("#chercherCreateurs").onclick=()=>{                                    // recherche des nouveaux créateurs sans attendre le lundi
  if(!lireJeton()){toast("Connectez d'abord la régie (une seule fois)");return}
  lancerFlux("vitrine.yml",$("#chercherCreateurs"),"🔍 Recherche de nouveaux créateurs (5 à 20 min)…",null,$("#suiviCreateurs"),
    async ok=>{ if(ok){ try{const dc=await lireEpisode("decouvertes.json"); if(dc&&Array.isArray(dc.profils)) rendreDecouvertes(dc)}catch(e){}
      toast("Recherche terminée ✓")} });
};
$("#verifCredits").onclick=()=>{
  if(!lireJeton()){toast("Connectez d'abord la régie (une seule fois)");return}
  lancerFlux("credits.yml",$("#verifCredits"),"🔍 Test de chaque outil en direct (1 à 2 min)…",null,$("#suiviCredits"),
    async ok=>{ if(ok){await actualiserStats(); rendreOutils(); toast("Crédits vérifiés ✓")} });
};
// ------------------------------------------------ liste des vidéos
function badge(v){
  const deux=(v.parties&&v.parties.length===2)?' <span class="badge att">🎬 En 2 parties</span>':'';
  const mus=(v.musique!=null&&v.musique>=0.25)?' <span class="badge att" title="Musique de fond entendue dans le son d\'origine ('+Math.round(100*v.musique)+' % du temps) : TikTok peut couper le son si c\'est une musique protégée">🎵 Musique de fond</span>':'';
  const inc=(v.incertaines&&v.incertaines.length)?' <span class="badge att" title="Le robot doute de qui dit ces répliques : vérifiez-les avec « Corriger qui parle » (répliques '+v.incertaines.join(", ")+')">❓ '+v.incertaines.length+' réplique(s) incertaine(s)</span>':'';
  return badge1(v)+deux+mus+inc;
}
function badge1(v){
  if(v.retiree_le) return '<span class="badge ko">🚨 Retirée de TikTok le '+new Date(v.retiree_le).toLocaleDateString("fr-FR")+'</span>';
  if(v.publie==null&&v.envoi_rate) return '<span class="badge ko" title="'+String(v.envoi_rate.raison||"").replace(/"/g,"&quot;")+'">↩️ Envoi raté : elle repart</span>';
  if(v.publie===true&&v.programmee&&new Date(v.programmee)>new Date()) return '<span class="badge att">🗓️ Programmée le '+new Date(v.programmee).toLocaleString("fr-FR",{dateStyle:"short",timeStyle:"short"})+'</span>';
  if(v.publie===true) return '<span class="badge ok">✓ Publiée sur TikTok</span>'+(v.avis===1?' 👍':v.avis===-1?' 👎':'');
  if(v.publie===false) return '<span class="badge ko">⚠ Échec de publication</span>';
  return '<span class="badge att">⏸ En attente de validation</span>';
}
// ------------------------------------------------ onglet Statistiques (vues, dépenses, alertes)
const ALERTES = __ALERTES__;
let STATS_LIVE=__STATS__, DERNIERE_MAJ=0;
// actualisation automatique (statistiques et nouvelles vidéos) : au lancement, toutes les heures, et au retour sur l'appli après 5 min
// régie connectée : lecture directe par l'API GitHub (données fraîches) ; sinon fichiers publics (cache de quelques minutes)
async function lireEpisode(nom){
  if(lireJeton()){try{const r=await gh(`/contents/episodes/${nom}?ref=${CONF.branche}&t=${Date.now()}`,{headers:{"Accept":"application/vnd.github.raw+json"}});
    if(r.ok) return await r.json()}catch(e){}}
  const r=await fetch(`https://raw.githubusercontent.com/${CONF.depot}/${CONF.branche}/episodes/${nom}?t=${Date.now()}`,{cache:"no-store"});
  return r.ok?r.json():null;
}
async function actualiserStats(){
  if(!CONF.depot) return;
  try{
    const [h,st,cr,rc,dc,vt,pn]=await Promise.all([lireEpisode("historique.json").catch(()=>null),lireEpisode("stats.json").catch(()=>null),lireEpisode("credits.json").catch(()=>null),lireEpisode("recette.json").catch(()=>null),
      lireEpisode("decouvertes.json").catch(()=>null),lireEpisode("vitrine.json").catch(()=>null),lireEpisode("pannes.json").catch(()=>null)]);
    lireEpisode("profils_etat.json").then(rendreProfilsEtat).catch(()=>{});
    lireEpisode("sante.json").then(rendreSante).catch(()=>{});
    lireEpisode("tiktok_studio.json").then(rendreStudio).catch(()=>{});
    lireEpisode("concurrentes_proposees.json").then(rendreConcurrentes).catch(()=>{});
    lireEpisode("courbes.json").then(c=>{if(c&&typeof c==="object"){COURBES=c; if(choisie!==null&&DATA[choisie]) rendreCourbe(DATA[choisie])}}).catch(()=>{});
    if(rc&&rc.videos) rendreRecette(rc);
    if(dc&&Array.isArray(dc.profils)) rendreDecouvertes(dc);
    if(vt&&Array.isArray(vt.bios)) rendreVitrine(vt);
    if(pn&&typeof pn==="object") rendrePannes(pn);
    if(cr&&cr.date){CRED=cr; rendreOutils(); rendreQuotaIA()}
    if(Array.isArray(h)){const par={}; h.forEach(e=>{if(e.fichier)par[e.fichier]=e});
      try{const K=["buffer_post","url_tiktok","jury_axes","incertaines","musique","retiree_le","envoi_rate","lien_tiktok","remplace","controles_sautes","publier_auto","rejoue_de","fichier","titre","date","tag","web","filiere","source_audio","theme","manuel","legende","publie","vues","format","avis","note","note_auteur","programmee","duree","likes","commentaires","partages","a_verifier","confiance","recette","commentaire","couts"];
        localStorage.setItem("jt_historique",JSON.stringify(h.filter(e=>e.fichier).map(e=>Object.fromEntries(K.filter(k=>e[k]!==undefined).map(k=>[k,e[k]])))))}catch(e){}   // copie légère pour la prochaine ouverture
      DATA.forEach(v=>{const e=par[v.fichier]; if(!e)return; ["buffer_post","url_tiktok","vues","likes","commentaires","partages","publie","couts","programmee","a_verifier","confiance","jury","recette","commentaire","remplace","controles_sautes","publier_auto","rejoue_de","retiree_le","envoi_rate","lien_tiktok","musique","incertaines","jury_axes"].forEach(k=>{if(e[k]!==undefined)v[k]=e[k]})});
      ajouterNouvelles(h); rendreTemps(h);
      const faites=h.filter(e=>e.fichier), der=faites[faites.length-1];
      if(der){OUTILS={outils:(der.outils&&typeof der.outils==="object")?der.outils:null,date:der.date||"",titre:der.titre||""}; rendreOutils()}}
    if(st&&Array.isArray(st.videos)){const H_=heuresStats(st.videos); if(H_){HEURES_LIVE=H_; resumePubli()}}   // heure des stats à jour toute seule
    if(st&&st.compte){const vids=st.videos||[]; STATS_LIVE={compte:st.compte,maj:st.maj||"",videos:vids.length,
      vues:vids.reduce((a,x)=>a+(x.vues||0),0),liees:vids.filter(x=>x.fichier).length,abonnes:st.abonnes,abonnes_hist:st.abonnes_hist||[],vues_hist:st.vues_hist||[]}}
    try{rendreSemaine(st)}catch(e){}
    DERNIERE_MAJ=Date.now();
    const o=document.body.dataset.onglet;
    if(o==="stats") rendreStats();
    else if(o==="accueil") rendreRecents();
    else if(o==="tiktok") rendreTk();
    majPointTk();
    if(o==="videos"){rendre(); if(choisie!==null) document.querySelectorAll("#liste .carte").forEach(c=>c.classList.toggle("choisie",+c.dataset.i===choisie))}
  }catch(e){}
}
// vidéo fabriquée mais pas encore dans cette version du site (mise en ligne en cours ou ratée) : elle apparaît quand même,
// lue directement depuis les Releases GitHub où le robot l'archive toujours ; supprimée : elle disparaît de la liste
function ajouterNouvelles(h){
  const connus=new Set(DATA.map(v=>v.fichier)), vivants=new Set(h.filter(e=>e.fichier).map(e=>e.fichier));
  const avant=DATA.length; if(choisie===null) for(let i=DATA.length-1;i>=0;i--) if(!vivants.has(DATA[i].fichier)||lireSuppr()[DATA[i].fichier]) DATA.splice(i,1);
  const sup=lireSuppr(), rel=e=>`https://github.com/${CONF.depot}/releases/download/${e.tag||"emissions-"+e.fichier.slice(0,7)}/`;
  const neuves=h.filter(e=>e.fichier&&!connus.has(e.fichier)&&!sup[e.fichier]).slice(-15).map(e=>({titre:e.titre||"",date:e.date||"",fichier:e.fichier,poster:"",
    src:rel(e)+(e.web?e.fichier.replace(".mp4","_web.mp4"):e.fichier), src_plein:rel(e)+e.fichier, tag:e.tag, source:e.source_audio||"", confiance:e.confiance, poster_url:e.web?rel(e)+e.fichier.replace(".mp4",".jpg"):"",
    origine:(e.filiere==="tiktok"||e.source_audio||String(e.theme||"").startsWith("Bande son")||String(e.theme||"").startsWith("TIKTOK::"))?"tiktok":(e.manuel||e.theme)?"texte":"auto",
    legende:e.legende||"",publie:e.publie,vues:e.vues,format:e.format||"",manuel:!!e.manuel,avis:e.avis||0,note:e.note,note_auteur:e.note_auteur,programmee:e.programmee,
    couts:e.couts||{},duree:e.duree,likes:e.likes,commentaires:e.commentaires,partages:e.partages,a_verifier:e.a_verifier||[],
    remplace:e.remplace,controles_sautes:e.controles_sautes||[],recette:e.recette,commentaire:e.commentaire||"",publier_auto:!!e.publier_auto,rejoue_de:e.rejoue_de}));
  if(!neuves.length&&DATA.length===avant) return;
  DATA.unshift(...neuves.reverse());
  if(choisie!==null) choisie+=neuves.length;                              // la vidéo ouverte garde sa place
}
const srcDe=v=>v.src||"videos/"+v.fichier;                                 // lecture (version légère des archives si elle existe)
const pleinDe=v=>v.plein||v.src_plein||srcDe(v);                             // partage / téléchargement : la pleine qualité
const posterDe=v=>v.poster_url||(v.poster?"videos/"+v.poster:"logo-192.png");
async function toutRafraichir(){const b=document.getElementById("rafraichir"); if(b) b.textContent="⏳";
  try{await Promise.all([actualiserStats(),suiviLent().then(suiviRapide),verifierVersion()])}catch(e){} if(b) b.textContent="🔄"; toast("À jour ✓")}
document.getElementById("rafraichir").onclick=toutRafraichir;
(function(){let y0=null, pret=false; const z=document.getElementById("tirer");           // tirer vers le bas pour rafraîchir
  addEventListener("touchstart",e=>{y0=scrollY<=0?e.touches[0].clientY:null; pret=false},{passive:true});
  addEventListener("touchmove",e=>{if(y0==null) return; const d=e.touches[0].clientY-y0; pret=d>90&&scrollY<=0; z.style.display=d>30&&scrollY<=0?"":"none"; z.textContent=pret?"↻ Relâchez pour rafraîchir":"↓ Tirez pour rafraîchir"},{passive:true});
  addEventListener("touchend",()=>{z.style.display="none"; if(pret) toutRafraichir(); y0=null; pret=false},{passive:true});})();
// ouverture instantanée : le dernier historique connu s'affiche tout de suite (même hors connexion), le réseau met à jour ensuite
try{const h0=JSON.parse(localStorage.getItem("jt_historique")||"null"); if(Array.isArray(h0)) ajouterNouvelles(h0)}catch(e){}
// nouvelle version du site : l'appli le voit et se recharge proprement (copies gardées effacées)
const VERSION="__VERSION__";
async function verifierVersion(){try{const r=await fetch("version.txt?t="+Date.now(),{cache:"no-store"}); if(!r.ok) return; const v=(await r.text()).trim();
  if(v&&v!==VERSION&&!document.getElementById("majVersion")){const b=document.createElement("button"); b.id="majVersion"; b.textContent="✨ Nouvelle version de l'appli : toucher pour l'installer";
    b.style.cssText="position:fixed;left:12px;right:12px;bottom:84px;z-index:99;padding:12px;font-weight:700;background:var(--jaune);color:#111;border:0;border-radius:14px";
    b.onclick=async()=>{try{const k=await caches.keys(); await Promise.all(k.map(x=>caches.delete(x)))}catch(e){} location.reload()}; document.body.appendChild(b)}}catch(e){}}
setTimeout(verifierVersion,4000); setInterval(verifierVersion,300000);
async function versionEnLigne(){try{const r=await fetch("version.txt?t="+Date.now(),{cache:"no-store"}); return r.ok?(await r.text()).trim():""}catch(e){return ""}}
async function rechargerPropre(){                                          // copies gardées par l'appli effacées, puis page neuve
  try{const k=await caches.keys(); await Promise.all(k.map(x=>caches.delete(x)))}catch(e){}
  try{const regs=await navigator.serviceWorker.getRegistrations(); await Promise.all(regs.map(r=>r.update().catch(()=>{})))}catch(e){}
  location.replace(location.pathname+"?v="+Date.now());
}
async function siteEnMiseAJour(){                                          // le robot reconstruit-il le site en ce moment ?
  if(!lireJeton()) return false;
  try{const d=await (await gh("/actions/workflows/site.yml/runs?per_page=3")).json(); return (d.workflow_runs||[]).some(r=>r.status!=="completed")}catch(e){return false}
}
$("#chargerVersion").onclick=async()=>{
  const b=$("#chargerVersion"), z=$("#suiviCfg"); b.disabled=true;
  const v=await versionEnLigne();
  if(v&&v!==VERSION){z.textContent="⚡ Nouvelle version trouvée : rechargement…"; rechargerPropre(); return}
  if(await siteEnMiseAJour()){
    z.textContent="⏳ Le robot met le site à jour : l'appli se rechargera toute seule dès que c'est prêt (2 à 3 min).";
    for(let k=0;k<60;k++){await new Promise(r=>setTimeout(r,10000)); const w=await versionEnLigne();
      if(w&&w!==VERSION){z.textContent="⚡ Prête : rechargement…"; rechargerPropre(); return}
      if(k>6&&!(await siteEnMiseAJour())) break}
  }
  z.textContent="✅ Vous avez déjà la dernière version en ligne. (Pour forcer une reconstruction du site : « 🔄 Mettre à jour l'application ».)";
  b.disabled=false;
};
setTimeout(actualiserStats,800); setInterval(actualiserStats,3600*1000);
document.addEventListener("visibilitychange",()=>{if(!document.hidden){if(Date.now()-DERNIERE_MAJ>20*1000) actualiserStats(); verifierVersion()}});   // à chaque retour dans l'appli
// nouveaux abonnés depuis une date : total actuel moins le dernier relevé d'avant cette date (ou le plus ancien connu)
function gainAbonnes(hist,depuis){
  if(!hist||!hist.length) return null; const n=hist[hist.length-1].n;
  const avant=hist.filter(x=>new Date(x.t)<=depuis); const ref=avant.length?avant[avant.length-1]:hist[0];
  return n-ref.n;
}
function rendreStats(){
  const S=STATS_LIVE, Z=$("#o-stats"), fr=n=>Number(n||0).toLocaleString("fr-FR");
  const H=S.abonnes_hist||[], minuit=new Date(); minuit.setHours(0,0,0,0);
  const gJour=gainAbonnes(H,minuit), g7=gainAbonnes(H,new Date(Date.now()-7*864e5)), sg=g=>g==null?"–":(g>0?"+":"")+fr(g);
  const pub=DATA.filter(v=>v.publie===true), vues=pub.reduce((a,v)=>a+(v.vues||0),0);
  const mois=new Date().toISOString().slice(0,7), duMois=DATA.filter(v=>(v.date||"").startsWith(mois));
  const usd=duMois.reduce((a,v)=>a+((v.couts||{}).claude_usd||0),0), car=duMois.reduce((a,v)=>a+((v.couts||{}).eleven_caracteres||0),0), gpu=duMois.reduce((a,v)=>a+((v.couts||{}).gpu_s||0),0);
  const top=[...pub].filter(v=>v.vues!=null).sort((a,b)=>b.vues-a.vues).slice(0,10), max=Math.max(1,...top.map(v=>v.vues));
  Z.innerHTML=`<section class="panneau"><h2>📊 La chaîne</h2><div class="chiffres">
    <div><b>${fr(vues)}</b>vues au total</div><div><b>${pub.length}</b>vidéos publiées</div>
    <div><b>${fr(pub.reduce((a,v)=>a+(v.likes||0),0))}</b>j'aime</div><div><b>${fr(pub.reduce((a,v)=>a+(v.commentaires||0),0))}</b>commentaires</div>
    <div><b>${S.abonnes!=null?fr(S.abonnes):"–"}</b>abonnés</div><div><b>${sg(gJour)}</b>nouveaux abonnés aujourd'hui</div>
    <div><b>${sg(g7)}</b>nouveaux abonnés sur 7 jours</div><div><b>${S.compte?"@"+S.compte:"–"}</b>compte suivi</div></div>
    <button class="action" id="majStats" style="margin-top:10px">🔄 Actualiser maintenant</button><p class="note" id="suiviMajStats"></p>
    <p class="note">${S.compte?"Compte @"+S.compte+(S.maj?", lu le "+new Date(S.maj).toLocaleString("fr-FR",{dateStyle:"short",timeStyle:"short"}):""):"Compte TikTok pas encore réglé (⚙️ Réglages → Publication)."}</p></section>
    <section class="panneau"><h2>🏆 Vidéos les plus vues</h2><div class="barres">${top.length?top.map(v=>`<div><span style="flex:0 0 42%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${v.titre.replace(/</g,"&lt;")}</span><span class="b" style="width:${Math.round(50*v.vues/max)}%"></span>${fr(v.vues)}</div>`).join(""):'<p class="note">Les vues arrivent dans l’heure qui suit les premières publications.</p>'}</div></section>
    <section class="panneau"><h2>💶 Dépenses du mois</h2><div class="chiffres">
    <div><b>${usd.toFixed(2)} $</b>Claude (écriture)</div><div><b>${fr(car)}</b>crédits ElevenLabs (voix)</div>
    <div><b>${Math.round(gpu/60)} min</b>GPU Modal (décors)</div><div><b>${duMois.length?(usd/duMois.length).toFixed(2):"0.00"} $</b>Claude par vidéo</div></div>
    <p class="note">Compté par le robot, vidéo par vidéo.</p></section>
    <section class="panneau"><h2>🔔 Dernières alertes</h2>${ALERTES.length?[...ALERTES].reverse().slice(0,8).map(a=>`<div class="alerte ${/✅|🎬/.test(a.titre)?"ok":""}"><b>${a.titre.replace(/</g,"&lt;")}</b><br>${(a.texte||"").replace(/</g,"&lt;")}<br><small>${new Date(a.quand).toLocaleString("fr-FR",{dateStyle:"short",timeStyle:"short"})}</small></div>`).join(""):'<p class="note">Aucune alerte.</p>'}</section>`;
  $("#majStats").onclick=()=>{
    if(!lireJeton()){$("#majStats").disabled=true; $("#suiviMajStats").textContent="Relecture des données publiées…"; actualiserStats().then(()=>toast("Données rechargées ✓ (connectez la régie pour relire TikTok tout de suite)")); return}
    lancerFlux("stats.yml",$("#majStats"),"📊 Lecture des vues et abonnés sur TikTok (1 à 3 min)…",null,$("#suiviMajStats"),
      async ok=>{ if(ok){await actualiserStats(); toast("Statistiques à jour ✓")} });
  };
}
// filtre de l'onglet Vidéos : toutes, courtes, longues, depuis un TikTok, depuis un texte
let FILTRE="tout";
const passe=(v,f)=>f==="essais"?!!v.essai:v.essai?false:f==="tiktok"?v.origine==="tiktok":(v.origine!=="tiktok"&&(f==="tout"||(f==="court"?v.format==="mini":f==="long"?v.format!=="mini":v.origine===f)));   // sons TikTok et essais : à part
const VIDE={essais:"Aucun essai en ce moment (les aperçus et essais s'effacent seuls au bout de 3 jours).",tiktok:"Aucune vidéo sur un son TikTok pour l'instant.",tout:"Aucune vidéo pour l'instant : touchez « Créer une vidéo » dans l'Accueil.",court:"Aucune vidéo courte pour l'instant.",long:"Aucune vidéo longue pour l'instant.",
  texte:"Aucune vidéo faite depuis votre texte pour l'instant."};
function carte(v,i,petite){
  const c=document.createElement("div");c.className="carte"+(petite?" petite":"");c.dataset.i=i;
  c.innerHTML=`<img loading="lazy" decoding="async" src="${posterDe(v)}" alt=""><div class="infos"><div class="titre"></div><div class="date">${dateFr(v.date)}${heureDe(v)}${v.vues!=null?` · 👁 ${Number(v.vues).toLocaleString("fr-FR")} vues`:""}</div>${badge(v)}${v.voix_secours?'<div class="date" style="color:#c0392b">⚠ voix de secours (robotique)</div>':""}<div class="etat"></div></div>`+(petite?"":`<button class="croix" title="Supprimer cette vidéo" aria-label="Supprimer">✕</button>`);
  c.querySelector(".titre").textContent=v.titre; return c;
}
function rendre(){
  const L=$("#liste"); L.innerHTML="";
  const vis=DATA.map((v,i)=>[v,i]).filter(([v])=>passe(v,FILTRE)).sort(recentsDabord);
  if(!vis.length){L.innerHTML='<p class="vide">'+VIDE[FILTRE]+'</p>';return}
  vis.forEach(([v,i])=>{
    const c=carte(v,i,false); c.onclick=()=>choisir(i);
    if(v.origine==="tiktok"&&v.publie!==true) c.querySelector(".infos").appendChild(boutonPubli(v));   // cochée ou non, et le bouton
    c.querySelector(".croix").onclick=(ev)=>{ev.stopPropagation(); supprimer(i,c)}; L.appendChild(c);
  });
}
function rendreRecents(){
  const R=$("#recents"); R.innerHTML="";
  if(!DATA.length){R.innerHTML='<p class="note">Pas encore de vidéo.</p>';$("#toutVoir").style.display="none";return}
  DATA.map((v,i)=>[v,i]).filter(([v])=>v.origine!=="tiktok"&&!v.essai).sort(recentsDabord).slice(0,3).forEach(([v,i])=>{const c=carte(v,i,true); c.onclick=()=>{allerOnglet("videos","tout"); choisir(i);
    const x=document.querySelector(`#liste .carte[data-i="${i}"]`); if(x) x.scrollIntoView({block:"center"})}; R.appendChild(c)});
}
$("#toutVoir").onclick=()=>allerOnglet("videos","tout");
function lireVus(){try{return new Set(JSON.parse(localStorage.getItem("tk_vus")||"[]"))}catch(e){return new Set()}}
function majPointTk(){                                                     // nouvelle vidéo TikTok pas encore vue : point sur l'onglet + mot dans l'accueil
  const vus=lireVus(), neuves=DATA.filter(v=>v.origine==="tiktok"&&!v.essai&&!vus.has(v.fichier)&&(Date.now()-new Date(v.date).getTime())<4*86400000);
  const b=document.querySelector('.onglet[data-o="tiktok"]'); if(b) b.querySelector(".ic").textContent="🎵"+(neuves.length?"🔴":"");   // point rouge à côté de l'icône (le nom tient dans sa case)
  const z=$("#nouveauTk"); if(z){z.style.display=neuves.length?"":"none"; z.innerHTML=neuves.length?`🎵 <b>${neuves.length} nouvelle${neuves.length>1?"s":""} vidéo${neuves.length>1?"s":""} TikTok</b> prête${neuves.length>1?"s":""} : « ${neuves[0].titre.replace(/[<>&]/g,"")} » <button class="second" style="flex:none;padding:8px 12px" onclick="allerOnglet('tiktok')">Voir</button>`:""}
}
function marquerVusTk(){try{const vus=lireVus(); DATA.filter(v=>v.origine==="tiktok").forEach(v=>vus.add(v.fichier)); localStorage.setItem("tk_vus",JSON.stringify([...vus].slice(-300)))}catch(e){} majPointTk()}
// note de confiance (choix de l'auteur) : calculée par le robot (bulletin de l'équipe, contrôles de la vidéo finie, jury) ;
// anciennes vidéos : d'après les points à vérifier
const autoOk=v=>!!v.publier_auto&&!(v.a_verifier||[]).some(p=>p.grave)&&!(typeof v.confiance==="number"&&v.confiance<75);   // même règle que publication_auto.auto_ok
const clair=t=>String(t||"").split(/(«[^»]*(?:»|$))/).map((b,i)=>{if(i%2)return b;                       // noms internes -> Personnage 1, 2, 3 (jamais dans les paroles)
  for(const [f,n] of [["pr[ée]sentat(?:eur|rice)",1],["invit[ée]e?",2],["envoy[ée]e?",3]])
    b=b.replace(new RegExp("(\\b[Dd]e )?(?:\\b(?:[Ll]e |[Ll]a )|\\b[Ll]['’]|\\b([Dd]u) )(?:personnage )?['\"]?(?:"+f+")(?![\\wÀ-ÿ])['\"]?","g"),(_,d,u)=>(d||u?"de ":"")+"Personnage "+n);
  for(const [f,n] of [["pr[ée]sentateur",1],["invite",2],["envoyee",3]])
    b=b.replace(new RegExp("(^|[^\\wÀ-ÿ])(?<!(?:^|[^\\wÀ-ÿ])(?:il|elle|on|qui|me|te|se)[ ]|[jtms]['’])['\"]?"+f+"(?![\\wÀ-ÿ])['\"]?","g"),(_,d)=>d+"Personnage "+n);
  return b}).join("");
function confiance(v){if(typeof v.confiance==="number") return v.confiance; const a=v.a_verifier||[];
  return Math.max(0,Math.min(100,100-12*a.filter(p=>p.grave).length-4*a.filter(p=>!p.grave).length))}
const badgeConf=v=>{const c=confiance(v), sa=(v.controles_sautes||[]); return `<span class="conf ${c>=75?"v":c>=50?"o":"r"}" title="Note de confiance : contrôles de l'équipe et de la vidéo finie${sa.length?" — contrôles qui n'ont pas pu se faire : "+sa.join(", ").replace(/"/g,""):""}">🛡️ ${c}${sa.length?" ⚠":""}</span>`};
// recherche et filtres (choix de l'auteur) : gardés sur l'appareil
const FTK=(()=>{try{return JSON.parse(localStorage.getItem("jt_filtres")||"{}")}catch(e){return {}}})();
const profilDe=v=>{const m=/tiktok\.com\/@([\w.\-]+)/.exec(v.source||""); return m?"@"+m[1]:""};
function garderFiltres(){try{localStorage.setItem("jt_filtres",JSON.stringify(FTK))}catch(e){}}
function filtrerTk(vis){
  const file=filePubli(), t=(FTK.texte||"").toLowerCase(), j=+FTK.date||0, lim=j?Date.now()-j*86400000:0;
  let l=vis.filter(([v])=>(!t||(String(v.titre)+" "+String(v.legende||"")).toLowerCase().includes(t))
    &&(!FTK.profil||profilDe(v)===FTK.profil)&&(!j||(j===1?quand(v).slice(0,10)===new Date().toLocaleDateString("sv-SE"):new Date(quand(v).replace(" ","T")).getTime()>=lim))
    &&(FTK.etat!=="verifier"||(v.publie!==true&&(v.a_verifier||[]).length))&&(FTK.etat!=="cochees"||file.includes(v.fichier))
    &&(FTK.etat!=="publiees"||v.publie===true)&&(FTK.etat!=="non"||v.publie!==true));
  if(FTK.tri==="sures") l.sort((a,b)=>confiance(b[0])-confiance(a[0])||recentsDabord(a,b));
  return l;
}
function initFiltres(){
  if(Object.values(FTK).some(v=>v)) {const d_=$("#filtresRepli"); if(d_&&!d_.dataset.vu){d_.open=true; d_.dataset.vu=1}}   // filtres actifs : on les montre
  const prof=[...new Set(DATA.filter(v=>v.origine==="tiktok").map(profilDe).filter(Boolean))].sort(), sel=$("#fProfil");
  const h='<option value="">Tous les profils</option>'+prof.map(p=>`<option>${p.replace(/[<>&]/g,"")}</option>`).join(""); if(sel.innerHTML!==h) sel.innerHTML=h;
  [["#fTexte","texte"],["#fEtat","etat"],["#fProfil","profil"],["#fDate","date"],["#fTri","tri"]].forEach(([s_,k])=>{const e=$(s_); if(e.value!==(FTK[k]||"")) e.value=FTK[k]||"";
    e.oninput=e.onchange=()=>{FTK[k]=e.value; garderFiltres(); rendreTk()}});
}
// IA gratuites aujourd'hui (choix de l'auteur) : appels des vidéos du jour, IA épuisées, ce qu'il reste quand l'IA le dit (Groq, Mistral)
function rendreQuotaIA(){
  const z=$("#tkIA"); if(!z) return;
  const auj=new Date().toLocaleDateString("sv-SE",{timeZone:"Europe/Paris"}), du=DATA.filter(v=>quand(v).slice(0,10)===auj&&v.outils);
  const appels={}, ep=new Set(); let q={};
  du.forEach(v=>{const o=v.outils; Object.entries(o.appels||{}).forEach(([k,n])=>appels[k]=(appels[k]||0)+(+n||0)); (o.epuisees||[]).forEach(k=>ep.add(k))});
  const der=du.slice().sort((a,b)=>quand(b).localeCompare(quand(a)))[0];
  if(der&&der.outils.quota) q=der.outils.quota;
  if(CRED&&CRED.quota&&CRED.date&&(!der||new Date(CRED.date)>=new Date(quand(der).replace(" ","T")))) q=CRED.quota;
  const credAuj=k=>CRED&&CRED.date&&new Date(CRED.date).toLocaleDateString("sv-SE",{timeZone:"Europe/Paris"})===auj&&(CRED[k]==="epuise"||CRED[k]==="cle");
  const nb=Math.max(1,du.length), lig=[["gemini","Gemini","regarde les images","repart vers 9 h"],["mistral","Mistral","écrit et relit","repart chaque minute"],["groq","Groq","relit le dialogue","repart dans la journée"],["github","GitHub Models","secours, sans clé","repart dans la journée"],["ovh","DeepSeek chez OVH","dernier secours, gratuit et sans clé","repart dans quelques minutes"]].map(([k,nom,role,rep])=>{
    if(CRED&&CRED[k]==="absent") return `<div><span class="point gris"></span><b>${nom}</b> : pas de clé</div>`;
    if(CRED&&CRED[k]==="ferme") return `<div><span class="point gris"></span><b>${nom}</b> : pas ouvert pour ce compte (sauté)</div>`;
    const vide=ep.has(k)||credAuj(k), Q=q[k]||{}, n=appels[k]||0;
    let reste=""; if(Q.reste_jour!=null){const parVid=n/nb; reste=` · reste ${Q.reste_jour}${Q.limite_jour?"/"+Q.limite_jour:""} demandes aujourd'hui`+(parVid>0?` (≈ ${Math.floor(Q.reste_jour/parVid)} vidéo(s))`:"")}
    else if(Q.jetons_mois!=null) reste=` · reste ${Math.round(Q.jetons_mois/1000)} k jetons ce mois`;
    const coul=vide?"rouge":(Q.reste_jour!=null&&Q.limite_jour&&Q.reste_jour<Q.limite_jour*0.15)?"orange":"vert";
    return `<div><span class="point ${coul}"></span><b>${nom}</b> (${role}) : ${vide?"épuisé aujourd'hui, "+rep:n+" appel(s) aujourd'hui"}${reste}</div>`});
  const tous=["gemini","mistral","groq","github"].every(k=>ep.has(k)||credAuj(k)||(CRED&&(CRED[k]==="absent"||CRED[k]==="ferme")));
  z.innerHTML=`<div class="t">🤖 IA gratuites aujourd'hui${du.length?" ("+du.length+" vidéo"+(du.length>1?"s":"")+")":""}</div>`+lig.join("")
    +(tous?'<div class="avert">Toutes les IA gratuites sont à court : les prochaines vidéos partiront en mode simple (sans mise en scène).</div>':"");
}
const ESSAI_SON="2026-12-25";                                              // point 8 (25 décembre 2026) : essai « son officiel », suivi tout seul
const misEnLigne=v=>{const m=String(v.url_tiktok||"").match(/video\/(\d+)/); return m?new Date(Number(BigInt(m[1])>>32n)*1000):null};   // l'identifiant TikTok contient la date
function rendreOfficiel(){
  const z=$("#officiel"); if(!z) return; const tk=DATA.filter(v=>v.origine==="tiktok"&&!v.essai);
  const depuis=tk.filter(v=>v.publie===true&&(misEnLigne(v)||0)>=new Date(ESSAI_SON)), main_=depuis.filter(v=>!v.buffer_post), robot=depuis.filter(v=>v.buffer_post);
  const med=L=>{const a=L.map(v=>v.vues).filter(x=>typeof x==="number").sort((x,y)=>x-y); return a.length?a[Math.floor(a.length/2)]:null};
  const e_=t=>String(t||"").replace(/[<>&"]/g,""), lien=v=>/^https:\/\/(www|vm)\.tiktok\.com\//.test(v.source||"")?`<a style="color:var(--bleu)" href="${e_(v.source)}" target="_blank" rel="noopener">Vidéo d'origine ↗</a>`:"";
  let h=`<p class="note"><b>${Math.min(5,main_.length)} / 5 publiées à la main</b>`+(main_.length?` · milieu : ${med(main_)??"—"} vues`:"")+(robot.length?` ; par le robot depuis le même jour : ${med(robot)??"—"} vues (${robot.length})`:"")+`</p>`;
  if(main_.length>=5&&robot.length>=3){const a=med(main_),b=med(robot); h+=`<p class="note">${a>b*1.5?"✅ Le son officiel fait nettement plus de vues : à garder.":a<b*0.7?"❌ Le son officiel fait moins bien : inutile de continuer.":"➖ Pas de vraie différence : le plafond ne vient pas de là."}</p>`}
  main_.slice(0,5).forEach(v=>{h+=`<div class="auto"><div class="txt"><b>${e_(v.titre)}</b><small>${v.vues??"—"} vues</small></div></div>`});
  if(main_.length<5){const L=tk.filter(v=>v.publie==null&&!(v.a_verifier||[]).some(p=>p.grave)&&v.source&&!v.rejoue_de).sort((a,b)=>(b.confiance||0)-(a.confiance||0)).slice(0,5-main_.length);
    h+=L.length?`<p class="note">Les plus sûres à prendre :</p>`+L.map(v=>`<div class="auto"><div class="txt"><b>${e_(v.titre)}</b><small>${typeof v.confiance==="number"?"confiance "+v.confiance+" · ":""}${lien(v)}</small></div><button class="second" data-voir="${DATA.indexOf(v)}">Ouvrir</button></div>`).join(""):`<p class="note">Aucune vidéo prête pour l'instant.</p>`}
  z.innerHTML=h; z.querySelectorAll("[data-voir]").forEach(b=>b.onclick=()=>choisir(+b.dataset.voir));
}
function rendreTk(){                                                       // onglet TikTok : ses vidéos à lui
  const L=$("#listeTk"); L.innerHTML="";
  initFiltres(); rendreQuotaIA(); try{rendreOfficiel()}catch(e){}
  const tout=DATA.map((v,i)=>[v,i]).filter(([v])=>v.origine==="tiktok"&&!v.essai).sort(recentsDabord), vis=filtrerTk(tout);
  if(!tout.length){L.innerHTML='<p class="vide">Aucune vidéo sur un son TikTok pour l\'instant.</p>';resumePubli();return}
  if(!vis.length){L.innerHTML='<p class="vide">Aucune vidéo ne correspond à la recherche.</p>';resumePubli();return}
  const file=filePubli();
  vis.forEach(([v,i])=>{const c=carte(v,i,false); c.onclick=()=>{allerOnglet("videos","tiktok"); choisir(i)};
    c.querySelector(".croix").onclick=(ev)=>{ev.stopPropagation(); supprimer(i,c)};   // ✕ : supprimer aussi depuis cet onglet
    if(v.publie!==true) c.querySelector(".infos").appendChild(boutonPubli(v));
    c.querySelector(".infos").insertAdjacentHTML("beforeend",badgeConf(v));
    if(v.publie!==true&&(v.a_verifier||[]).length){                        // feu rouge : les points que le robot n'a pas pu corriger seul
      const d=document.createElement("details"); d.className="averif"; d.onclick=ev=>ev.stopPropagation();
      d.innerHTML=`<summary>⚠️ À vérifier (${v.a_verifier.length})</summary><ul>`+v.a_verifier.map(p=>`<li>${p.t!=null?"<b>"+p.t+" s</b> · ":""}${clair(p.quoi).replace(/[<>&]/g,"")}</li>`).join("")+"</ul>";
      c.querySelector(".infos").appendChild(d)}
    L.appendChild(c)});
  resumePubli();
}
// ------------------------------------------------ publication automatique : une vidéo cochée par jour (moteur/publication_auto.py)
function textePubli(v){const f=filePubli(), k=f.indexOf(v.fichier);       // ☐ / ✅ n° / échec : même bouton partout (listes et vidéo ouverte)
  return k<0?"☐ À publier":v.publie===false?"⚠ Échec : sautée (republiez depuis la fiche)":`✅ À publier (n° ${attentePubli(f).indexOf(v.fichier)+1})`}
function boutonPubli(v){const b=document.createElement("button"); b.className="apub"+(filePubli().includes(v.fichier)?" on":"");
  b.textContent=textePubli(v); b.onclick=ev=>{ev.stopPropagation(); basculerPubli(v.fichier,b)}; return b}
function majPubliPartout(){                                                // listes et vidéo ouverte à jour d'un coup
  const o=document.body.dataset.onglet; if(o==="tiktok") rendreTk(); else if(o==="videos"){rendre(); if(choisie!==null) document.querySelectorAll("#liste .carte").forEach(c=>c.classList.toggle("choisie",+c.dataset.i===choisie))}
  resumePubli(); majBoutonPubliFiche()}
function majBoutonPubliFiche(){const b=$("#aPublier"); if(!b) return; const v=choisie!==null?DATA[choisie]:null;
  if(!v||v.origine!=="tiktok"||v.publie===true){b.style.display="none";return}
  b.style.display=""; b.disabled=!lireJeton(); b.textContent=textePubli(v); b.classList.toggle("on",filePubli().includes(v.fichier))}
const remplacant=n=>{const vus=new Set(); let r; while(!vus.has(n)&&(r=(DATA||[]).find(x=>x.remplace===n&&x.fichier))){vus.add(n); n=r.fichier} return n};   // vidéo refaite : la nouvelle reprend la place « À publier » (publication_auto.remplacant)
const filePubli=()=>[...new Set([...String((VARS&&VARS.PUBLI_FILE)||"").split(/\n+/).map(x=>remplacant(x.trim())),
  ...(DATA||[]).filter(v=>autoOk(v)&&v.fichier&&!String((VARS&&VARS.PUBLI_NON)||"").split(/\n+/).includes(v.fichier)).map(v=>v.fichier)].filter(Boolean))];   // + vidéos rejouées, mises en file par le robot (sauf retirées : PUBLI_NON)
const attentePubli=f=>alternerPubli(f.filter(n=>{const v=DATA.find(x=>x.fichier===n); return v&&v.publie==null}));   // cochées, pas encore publiées (échec : sautée)
function alternerPubli(f){                                                 // jamais deux sons du même profil d'affilée (moteur/publication_auto.py)
  const pr=n=>{const v=DATA.find(x=>x.fichier===n); return v?profilDe(v):""};
  const pub=DATA.filter(v=>v.publie===true).sort((a,b)=>String(a.programmee||a.fichier||"").localeCompare(String(b.programmee||b.fichier||"")));
  const li=n=>{const v=DATA.find(x=>x.fichier===n); return (v&&v.recette&&v.recette.lieu)||""};   // variété du fil : jamais 2 fois le même lieu de suite
  let prec=pub.length?profilDe(pub[pub.length-1]):"", precL=pub.length?((pub[pub.length-1].recette||{}).lieu||""):""; const reste=[...f], out=[];
  while(reste.length){let k=reste.findIndex(n=>(!prec||pr(n)!==prec)&&(!precL||li(n)!==precL)); if(k<0) k=reste.findIndex(n=>!prec||pr(n)!==prec); if(k<0) k=0;
    const [n]=reste.splice(k,1); out.push(n); prec=pr(n); precL=li(n)}
  return out}
async function basculerPubli(nom,b){
  if(!lireJeton()){toast("Connectez d'abord la régie (onglet Réglages)");allerOnglet("config");return}
  let f=filePubli(); const on=f.includes(nom), v_=DATA.find(x=>x.fichier===nom), avant=VARS.PUBLI_FILE;
  if(!on&&v_&&(v_.a_verifier||[]).length&&!confirm(`Cette vidéo a ${v_.a_verifier.length} point(s) à vérifier :\n`+v_.a_verifier.slice(0,8).map(p=>"• "+(p.t!=null?p.t+" s : ":"")+clair(p.quoi)).join("\n")+"\n\nVous l'avez regardée et elle vous convient : la mettre en publication ?")) return;
  b.disabled=true;
  f=on?f.filter(x=>x!==nom):[...f,nom];
  f=f.filter(n=>DATA.some(x=>x.fichier===n&&x.publie!==true));                // la liste ne garde que les vidéos à venir
  VARS.PUBLI_FILE=f.join("\n"); majPubliPartout();                        // l'écran change tout de suite
  if(v_&&v_.publier_auto){const non=String(VARS.PUBLI_NON||"").split(/\n+/).filter(Boolean).filter(x=>x!==nom); if(on) non.push(nom);   // vidéo mise en file par le robot :
    VARS.PUBLI_NON=non.join("\n"); try{await ecrireVar("PUBLI_NON",VARS.PUBLI_NON||"-")}catch(e){}}                                     // retirée = jamais remise
  try{await ecrireVar("PUBLI_FILE",f.join("\n")||"-"); toast(on?"Retirée de la publication automatique":"Ajoutée à la publication automatique ✓"); majBoutonPubliFiche()}
  catch(e){VARS.PUBLI_FILE=avant; majPubliPartout(); toast("❌ Pas enregistré ("+e.message+") : retour en arrière")}
}
// 📊 heure choisie par les statistiques, recalculée dans l'appli à chaque relevé des vues (même calcul que stats.meilleure_heure_publication)
let HEURES_LIVE=null;
function heuresStats(vids){                                                // {global, jours:[0..6]} ou null (moins de 8 vidéos publiées)
  const v=(vids||[]).filter(x=>x.date); if(v.length<8) return null;
  const FMT=new Intl.DateTimeFormat("en-GB",{timeZone:"Europe/Paris",weekday:"short",hour:"2-digit",hourCycle:"h23"});
  const hp=x=>{const p=Object.fromEntries(FMT.formatToParts(new Date(x.date*1000)).map(o=>[o.type,o.value])); return {h:+p.hour%24, j:["Mon","Tue","Wed","Thu","Fri","Sat","Sun"].indexOf(p.weekday)}};
  const meilleure=l=>{const p={}; l.forEach(x=>{const h=hp(x).h; (p[h]=p[h]||[]).push(x.vues||0)});
    const b=Object.entries(p).filter(([,a])=>a.length>=2).map(([h,a])=>[+h,a.reduce((s,y)=>s+y,0)/a.length]); return b.length?b.sort((a,c)=>c[1]-a[1])[0][0]:null};
  const g=meilleure(v); if(g==null) return null;
  const jours=[...Array(7).keys()].map(j=>{const l=v.filter(x=>hp(x).j===j); return l.length>=6?(meilleure(l)??g):g});
  return {global:g,jours};
}
function rendreHeureStats(){
  const z=$("#heureStats"); if(!z) return;
  const on=String((VARS&&VARS.PUBLI_HEURE_AUTO)||"0")==="1", H=HEURES_LIVE||(CONF.heures_jours?{global:CONF.heure_stats??18,jours:[...Array(7).keys()].map(j=>CONF.heures_jours[j]??CONF.heure_stats??18)}:null);
  if(!H){z.textContent="📊 Pas encore assez de vidéos publiées (8 au moins) : l'heure fixe ci-dessous est utilisée.";return}
  const auj=(new Date().getDay()+6)%7, dem=(auj+1)%7, nom=["lundi","mardi","mercredi","jeudi","vendredi","samedi","dimanche"], f=h=>String(h).padStart(2,"0")+" h";
  const varie=new Set(H.jours).size>1;
  z.innerHTML=(on?"✅ <b>Heure utilisée</b>":"📊 <b>Heure conseillée</b>")+` : aujourd'hui (${nom[auj]}) <b>${f(H.jours[auj])}</b>, demain (${nom[dem]}) <b>${f(H.jours[dem])}</b>`+
    (varie?`<br><span style="font-size:12px">${H.jours.map((h,j)=>nom[j].slice(0,3)+" "+f(h)).join(" · ")}</span>`:"")+
    `<br><span style="font-size:12px">Recalculée toute seule à chaque relevé de vos vues (toutes les heures)${on?"":" ; cochez la case pour l'utiliser"}.</span>`;
}
function jourFranco(d){return Math.round(Date.UTC(d.getFullYear(),d.getMonth(),d.getDate())/864e5)%2===1}   // même calcul que publication_auto.jour_franco
function creneauxPubli(d){                                                // heures de publication du jour d (1 ou 2), triées
  const H_=HEURES_LIVE||(CONF.heures_jours?{global:CONF.heure_stats??18,jours:[...Array(7).keys()].map(j=>CONF.heures_jours[j]??CONF.heure_stats??18)}:null);
  const jj=d?((d.getDay()+6)%7):null, hj=H_?(jj!=null?H_.jours[jj]:H_.global):(CONF.heure_stats??18);   // idée 17 : selon le jour
  const auto=String((VARS&&VARS.PUBLI_HEURE_AUTO)||"0")==="1", h=auto?(String(hj).padStart(2,"0")+":00"):((VARS&&VARS.PUBLI_HEURE)||"18:00");
  const l=[h], h2=String((VARS&&VARS.PUBLI_HEURE2)||"12:00").trim(), mn=x=>{const [a,b]=x.split(":").map(Number); return a*60+(b||0)};
  if(String((VARS&&VARS.PUBLI_DEUX)||"0")==="1"&&/^\d{1,2}:\d{2}$/.test(h2)&&Math.abs(mn(h2)-mn(h))>=60) l.push(h2);
  l.sort((a,b)=>mn(a)-mn(b));
  const hf=String((VARS&&VARS.PUBLI_HEURE_FRANCO)||"22:30").trim();   // créneau francophonie : un jour sur deux,
  if(l.length>=2&&String((VARS&&VARS.PUBLI_FRANCO)||"1")!=="0"&&/^\d{1,2}:\d{2}$/.test(hf)){   // la 2e vidéo part le soir, TOUS les jours (24 nov.)
    const autres=l.slice(0,-1); if(autres.every(x=>Math.abs(mn(x)-mn(hf))>=60)){autres.push(hf.padStart(5,"0")); return autres.sort((a,b)=>mn(a)-mn(b))}
  }
  return l;
}
function prochainsCreneaux(n){                                             // [Date] des n prochaines publications
  const hs=creneauxPubli(), out=[], d=new Date(); d.setSeconds(0,0);
  for(let j=0;out.length<n&&j<400;j++){const jour_=new Date(d); jour_.setDate(d.getDate()+j); for(const h of creneauxPubli(jour_)){const [a,b]=h.split(":").map(Number), x=new Date(d); x.setDate(d.getDate()+j); x.setHours(a,b,0,0);
    if(x>new Date()&&out.length<n) out.push(x)}}
  return out;
}
function rendreCalendrier(){                                               // les prochains jours de publication, dans l'ordre de la file
  const z=$("#calendrier"); if(!z) return; z.innerHTML="";
  const a=attentePubli(filePubli()), dates=prochainsCreneaux(a.length);
  const prog=DATA.filter(v=>v.programmee&&new Date(v.programmee)>new Date()).map(v=>[new Date(v.programmee),v]);
  if(!a.length&&!prog.length){z.innerHTML='<p class="note">Rien de prévu : cochez « À publier » sur des vidéos.</p>';return}
  const jour=d=>d.toLocaleDateString("fr-FR",{weekday:"short",day:"numeric",month:"short"});
  prog.sort((x,y)=>x[0]-y[0]).forEach(([d,v])=>z.insertAdjacentHTML("beforeend",`<div class="cal"><span class="j">${jour(d)} ${d.toLocaleTimeString("fr-FR",{hour:"2-digit",minute:"2-digit"})}</span><span class="t">🗓️ ${String(v.titre).replace(/[<>&]/g,"")} (programmée)</span></div>`));
  a.forEach((nom,k)=>{const v=DATA.find(x=>x.fichier===nom); const d=dates[k]||new Date();
    const el=document.createElement("div"); el.className="cal"; el.draggable=true; el.dataset.k=k;
    el.innerHTML=`<span class="j">${jour(d)} ${d.toLocaleTimeString("fr-FR",{hour:"2-digit",minute:"2-digit"})}</span><span class="t">${String(v?v.titre:nom).replace(/[<>&]/g,"")}</span><button title="Plus tôt">▲</button><button title="Plus tard">▼</button>`;
    const [hautB,basB]=el.querySelectorAll("button"); hautB.disabled=k===0; basB.disabled=k===a.length-1;
    hautB.onclick=()=>deplacerPubli(k,k-1); basB.onclick=()=>deplacerPubli(k,k+1);
    el.ondragstart=e=>{e.dataTransfer.setData("text/plain",String(k)); el.classList.add("glisse")}; el.ondragend=()=>el.classList.remove("glisse");
    el.ondragover=e=>e.preventDefault(); el.ondrop=e=>{e.preventDefault(); deplacerPubli(+e.dataTransfer.getData("text/plain"),k)};
    z.appendChild(el)});
}
async function deplacerPubli(de,vers){                                     // glisser / ▲▼ : change le jour de publication (ordre de la file)
  if(!lireJeton()){toast("Connectez d'abord la régie (onglet Réglages)");return}
  const a=attentePubli(filePubli()); if(vers<0||vers>=a.length||de===vers) return;
  const avant=VARS.PUBLI_FILE, [x]=a.splice(de,1); a.splice(vers,0,x);
  const f=[...a,...filePubli().filter(n=>!a.includes(n))]; VARS.PUBLI_FILE=f.join("\n"); rendreCalendrier(); resumePubli();
  try{await ecrireVar("PUBLI_FILE",f.join("\n")||"-"); toast("🗓️ Calendrier mis à jour")}
  catch(e){VARS.PUBLI_FILE=avant; rendreCalendrier(); resumePubli(); toast("❌ Pas enregistré ("+e.message+") : retour en arrière")}
}
// 📌 Ce qu'il faut savoir aujourd'hui (P18, audit du 18 décembre 2026) : prêtes, à vérifier et pourquoi, stock, pannes du jour, appris
let AUJ={sante:null,pannes:null,recette:null};
function rendreAujourdhui(){
  const z=$("#aujourdhui"); if(!z) return;
  const esc=x=>String(x==null?"":x).replace(/[<>&]/g,c=>({"<":"&lt;",">":"&gt;","&":"&amp;"})[c]);
  const tk=DATA.filter(v=>v.origine==="tiktok"&&!v.essai&&v.publie!==true&&!v.retiree_le);
  const file=filePubli(), lignes=[];
  const pretes=tk.filter(v=>!(v.a_verifier||[]).length&&(confiance(v)==null||confiance(v)>=70)&&!file.includes(v.fichier));
  if(pretes.length) lignes.push(`✅ <b>${pretes.length}</b> vidéo${pretes.length>1?"s":""} prête${pretes.length>1?"s":""} à cocher « À publier »`);
  const av=tk.filter(v=>(v.a_verifier||[]).length);
  if(av.length){
    const pq=[...new Set(av.flatMap(v=>(v.a_verifier||[]).map(p=>clair(p.quoi).split(/[:(]/)[0].trim())).filter(Boolean))].slice(0,3);
    lignes.push(`⚠️ <b>${av.length}</b> à vérifier`+(pq.length?` : ${pq.map(esc).join(" · ")}`:""));
  }
  if(lireJeton()){
    const a=attentePubli(file), maint=new Date(), prog=DATA.filter(v=>v.programmee&&new Date(v.programmee)>maint).length, n=a.length+prog;
    const j=Math.floor(n/Math.max(1,creneauxPubli().length));
    lignes.push(`📦 <b>${n}</b> vidéo${n>1?"s":""} en attente de publication (≈ ${j} jour${j>1?"s":""})`+(j<=2?" : 🔴 lancez une salve":""));
  }
  const auj=new Date().toISOString().slice(0,10);
  if(AUJ.pannes){
    const pn=Object.values(AUJ.pannes).map(e=>[e,(e.jours||{})[auj]||0]).filter(x=>x[1]>0).sort((a,b)=>b[1]-a[1]);
    lignes.push(pn.length?`🧯 <b>${pn.length}</b> panne${pn.length>1?"s":""} aujourd'hui : ${esc(String(pn[0][0].exemple||"").slice(0,90))}`:"🧯 Aucune panne aujourd'hui");
  }
  if(AUJ.sante&&Array.isArray(AUJ.sante.essais)){
    const p=AUJ.sante.essais.filter(e=>e.etat==="panne");
    if(p.length) lignes.push(`🩺 Essai de la nuit : ❌ ${p.map(e=>esc(e.outil)).join(", ")}`);
  }
  if(AUJ.recette&&AUJ.recette.essais_controles){
    const ap=Object.entries(AUJ.recette.essais_controles).filter(([,x])=>/démontré/.test(x.verdict||""));
    if(ap.length) lignes.push("📈 Appris : "+ap.map(([k,x])=>`${esc(k)} → ${esc(x.verdict)}`).join(" · "));
  }
  if(!lignes.length){z.style.display="none";return}
  const html=`<h2>📌 Ce qu'il faut savoir aujourd'hui</h2>`+lignes.map(l=>`<div style="margin:4px 0">${l}</div>`).join("");
  z.style.display=""; if(z.innerHTML!==html) z.innerHTML=html;
}
function rendreStock(){                                                   // compteur des vidéos qui restent à publier (au-dessus de la fabrication)
  try{rendreAujourdhui()}catch(e){}
  const zs=document.querySelectorAll(".stockPubli"); if(!zs.length) return;
  let html, cls="";
  if(!lireJeton()) html='<div class="txt">📅 Connectez la régie (⚙️ Réglages) pour voir combien de vidéos restent à publier sur TikTok.</div>';
  else{
    const a=attentePubli(filePubli()), maint=new Date();
    const prog=DATA.filter(v=>v.programmee&&new Date(v.programmee)>maint).map(v=>new Date(v.programmee));
    const n=a.length+prog.length, on=String((VARS&&VARS.PUBLI_AUTO)||"0")==="1";
    const fins=[...prog, ...(on?prochainsCreneaux(a.length):[])];
    const fin=fins.length?new Date(Math.max(...fins.map(d=>+d))):null;
    const jours=fin?Math.max(0,Math.ceil((fin-maint)/86400000)):0, parJour=creneauxPubli().length;
    cls=!n||jours<=2?"rouge":jours<=5?"orange":"vert";
    const jour=d=>d.toLocaleDateString("fr-FR",{weekday:"long",day:"numeric",month:"long"});
    const conseil=!n?"🔴 Plus rien à publier : lancez une nouvelle salve de vidéos."
      :cls==="rouge"?"🔴 Bientôt plus rien : c'est le moment de lancer une nouvelle salve."
      :cls==="orange"?"🟠 Encore quelques jours : pensez à préparer la prochaine salve."
      :"🟢 Assez de vidéos pour le moment.";
    html=`<div class="nb">${n}</div><div class="txt"><b>vidéo${n>1?"s":""} à publier sur TikTok</b>`
      +(prog.length?` (dont ${prog.length} déjà programmée${prog.length>1?"s":""})`:"")
      +(on&&fin?`<br>Jusqu'au ${jour(fin)} (${parJour>1?"2 par jour":"1 par jour"})`:"")
      +(!on&&a.length?"<br>⚠️ Publication automatique désactivée (onglet TikTok)":"")
      +`<br>${conseil}</div>`;
  }
  zs.forEach(z=>{z.classList.remove("vert","orange","rouge"); if(cls) z.classList.add(cls); if(z.innerHTML!==html) z.innerHTML=html});
}
function resumePubli(){
  rendreStock(); rendreHeureStats();
  rendreCalendrier();
  const z=$("#pubResume"); if(!z) return;
  if(!lireJeton()){z.textContent="Connectez la régie pour choisir les vidéos à publier.";return}
  const a=attentePubli(filePubli()), on=String((VARS&&VARS.PUBLI_AUTO)||"0")==="1", hs=creneauxPubli();
  if(!a.length){z.textContent=on?"Aucune vidéo cochée en attente : rien ne sera publié tant que vous n'en cochez pas.":"Aucune vidéo cochée.";return}
  const v=DATA.find(x=>x.fichier===a[0]), p=prochainsCreneaux(1)[0]||new Date(), auj=p.toDateString()===new Date().toDateString();
  z.textContent=on?`${a.length} vidéo${a.length>1?"s":""} en attente. Prochaine : « ${v?v.titre:a[0]} », ${auj?"aujourd'hui":"demain"} à ${p.toLocaleTimeString("fr-FR",{hour:"2-digit",minute:"2-digit"})} (${hs.length>1?"deux par jour : "+hs.join(" et "):"une par jour"}).`
                  :`${a.length} vidéo${a.length>1?"s":""} cochée${a.length>1?"s":""}. Activez la publication automatique pour lancer l'envoi quotidien.`;
}
$("#retourTk").onclick=()=>allerOnglet("tiktok");
const CONNUS=(CONF.profils_connus||[]).map(p=>"@"+p);
function majConnus(){                                                      // profils déjà connus : liste de départ, ou ajout à la liste de l'auteur
  const z=document.querySelector('[data-var="PROFILS_TIKTOK"]'); if(!z) return;
  if(!z.value.trim()&&CONNUS.length&&!(VARS&&VARS.PROFILS_TIKTOK)) z.value=CONNUS.join("\n");
  const deja=new Set(z.value.toLowerCase().split(/[\n,;]+/).map(x=>x.trim().replace(/^https?:\/\/(www\.)?tiktok\.com\//,"").replace(/[/?].*$/,"").replace(/^@?/,"@")));
  const manque=CONNUS.filter(p=>!deja.has(p.toLowerCase()));
  $("#tkConnus").style.display=manque.length?"":"none";
  $("#tkConnusNote").textContent=!(VARS&&VARS.PROFILS_TIKTOK)&&CONNUS.length?`${CONNUS.length} profils déjà connus du robot (ceux des sons déjà repris), utilisés tant que vous n'enregistrez pas votre liste. Modifiez si besoin puis touchez OK.`:"";
  return manque;
}
$("#tkConnus").onclick=()=>{const z=document.querySelector('[data-var="PROFILS_TIKTOK"]'), m=majConnus()||[]; if(!m.length) return;
  z.value=(z.value.trim()?z.value.trim()+"\n":"")+m.join("\n"); majConnus(); toast(m.length+" profil(s) ajouté(s) : touchez OK pour enregistrer")};
$("#tkCreer").onclick=()=>{
  if(!lireJeton()){toast("Connectez d'abord la régie (onglet Réglages)");allerOnglet("config");return}
  const u=$("#tkLien").value.trim();
  if(!/^https?:\/\/([a-z0-9-]+\.)*tiktok\.com\/\S+$/i.test(u)){toast("Collez un lien de vidéo TikTok (https://www.tiktok.com/… ou https://vm.tiktok.com/…)");return}
  lancerFlux("emission.yml",$("#tkCreer"),"🔗 Vidéo sur le son TikTok en fabrication (15 à 40 min). Elle apparaîtra dans cet onglet.",{theme:"TIKTOK::"+u,format:"mini"},$("#tkSuivi"));
};
$("#tkHasard").onclick=()=>{
  if(!lireJeton()){toast("Connectez d'abord la régie (onglet Réglages)");allerOnglet("config");return}
  lancerFlux("emission.yml",$("#tkHasard"),"🎲 Le robot choisit un son au hasard dans vos profils et fabrique la vidéo (20 à 45 min). Elle apparaîtra dans cet onglet.",{filiere:"tiktok"},$("#tkSuiviH"));
  setTimeout(()=>{$("#tkHasard").disabled=false},8000);                     // file d'attente : on peut en relancer une autre sans attendre
};
try{const n=+localStorage.getItem("tk_nb"); if(n>=1&&n<=10) $("#tkNb").value=n}catch(e){}
$("#tkNb").onchange=()=>{try{localStorage.setItem("tk_nb",$("#tkNb").value)}catch(e){}};
$("#tkSerie").onclick=()=>{                                                // plusieurs vidéos TikTok à la chaîne : chaque vidéo finie lance la suivante
  if(!lireJeton()){toast("Connectez d'abord la régie (onglet Réglages)");allerOnglet("config");return}
  const n=Math.max(1,Math.min(10,Math.round(+$("#tkNb").value||0))); $("#tkNb").value=n;
  if(!confirm(`Lancer ${n} vidéo${n>1?"s":""} TikTok à la chaîne ?\n\nElles seront fabriquées l'une après l'autre (environ 20 à 45 min chacune), chacune sur un son au hasard de vos profils.`)) return;
  lancerFlux("emission.yml",$("#tkSerie"),`🎲 ${n} vidéo${n>1?"s":""} à la chaîne : la 1re est en fabrication, chaque vidéo finie lance la suivante (barre « vidéo 1/${n} », « 2/${n} »…). Elles apparaîtront dans cet onglet.`,{filiere:"tiktok",chaine:"1/"+n},$("#tkSuiviS"));
  setTimeout(()=>{$("#tkSerie").disabled=false},8000);
};
// suppression : directement par GitHub depuis l'appli (2-3 s, sans machine), mémorisée sur l'appareil (la vidéo ne revient jamais),
// vérifiée, avec nouvel essai ; le site n'a pas besoin d'être reconstruit. Sans les droits : l'ancienne méthode (workflow).
function lireSuppr(){try{return JSON.parse(localStorage.getItem("jt_supprimees")||"{}")}catch(e){return {}}}
function noterSuppr(f,on){try{const s=lireSuppr(); if(on) s[f]=Date.now(); else delete s[f];
  for(const k in s) if(Date.now()-s[k]>7*86400000) delete s[k]; localStorage.setItem("jt_supprimees",JSON.stringify(s))}catch(e){}}
const b64Texte=b=>new TextDecoder().decode(Uint8Array.from(atob(String(b).replace(/\s/g,"")),c=>c.charCodeAt(0)));
function texteB64(t){const o=new TextEncoder().encode(t); let s=""; for(let k=0;k<o.length;k+=0x8000) s+=String.fromCharCode.apply(null,o.subarray(k,k+0x8000)); return btoa(s)}
async function lireHistorique(){                                           // (contenu, sha) de episodes/historique.json
  const d=await (await gh(`/contents/episodes/historique.json?ref=${CONF.branche}&t=${Date.now()}`)).json();
  if(!d.sha) throw new Error("historique illisible");
  let txt=d.content?b64Texte(d.content):"";
  if(!txt){const r=await gh(`/contents/episodes/historique.json?ref=${CONF.branche}&t=${Date.now()}`,{headers:{"Accept":"application/vnd.github.raw+json"}}); txt=await r.text()}
  return [JSON.parse(txt),d.sha];
}
async function retirerHistorique(nom){                                     // 3 essais : le robot peut écrire l'historique au même moment
  for(let k=0;k<3;k++){
    const [h,sha]=await lireHistorique(); if(!h.some(e=>e.fichier===nom)) return true;
    const reste=h.filter(e=>e.fichier!==nom);
    const r=await gh(`/contents/episodes/historique.json`,{method:"PUT",body:JSON.stringify({message:"Suppression : "+nom,branch:CONF.branche,sha,content:texteB64(JSON.stringify(reste,null,1)+"\n")})});
    if(r.ok) return true;
    if(r.status!==409&&r.status!==422) throw new Error("GitHub a répondu "+r.status);
    await new Promise(z=>setTimeout(z,1500));
  }
  throw new Error("historique occupé, réessayez");
}
async function effacerArchives(v){                                         // la vidéo, sa légende, sa version légère et sa couverture
  const tag=v.tag||"emissions-"+v.fichier.slice(0,7), b=v.fichier.replace(".mp4","");
  const noms=new Set([v.fichier,b+".txt",b+"_web.mp4",b+".jpg"]);
  const rel=await (await gh(`/releases/tags/${tag}`)).json(); if(!rel.id) return 0; let n=0;
  for(let p=1;p<=10;p++){
    const l=await (await gh(`/releases/${rel.id}/assets?per_page=100&page=${p}`)).json(); if(!Array.isArray(l)||!l.length) break;
    for(const a of l) if(noms.has(a.name)){await gh(`/releases/assets/${a.id}`,{method:"DELETE"}); n++}
    if(l.length<100) break;
  }
  return n;
}
async function supprimer(i,c){
  const v=DATA[i];
  if(!lireJeton()){toast("Connectez la régie (onglet Réglages) pour supprimer");return}
  if(!confirm(`Supprimer définitivement « ${v.titre} » (${dateFr(v.date)}${heureDe(v)}) ?\n\nLa vidéo sera effacée de l'application et des archives. Cette action est irréversible.`)) return;
  c.classList.add("supprimee"); const etat=c.querySelector(".etat"); etat.textContent="Suppression en cours…";
  noterSuppr(v.fichier,true); if(choisie===i) fermerVideo();               // ne revient plus jamais à l'écran, même si on recharge
  try{
    await retirerHistorique(v.fichier);
    try{await effacerArchives(v)}catch(e){}                                // fichiers des archives : jamais bloquant (ménage possible plus tard)
    const [h]=await lireHistorique();                                      // vérification : elle n'est plus dans l'historique
    if(h.some(e=>e.fichier===v.fichier)) throw new Error("pas encore enregistrée");
    etat.textContent="✅ Supprimée pour de bon"; toast("✅ Vidéo supprimée pour de bon");
    const k=DATA.indexOf(v); if(k>=0){DATA.splice(k,1); if(choisie!==null&&choisie>k) choisie--}
    setTimeout(()=>{c.remove(); const o=document.body.dataset.onglet; if(o==="tiktok") rendreTk(); else if(o==="videos") rendre(); else if(o==="accueil") rendreRecents()},900);
  }catch(e){
    if(/droits|403/.test(e.message)){                                      // jeton sans droit d'écriture : l'ancienne méthode
      try{const r=await gh("/actions/workflows/supprimer.yml/dispatches",{method:"POST",body:JSON.stringify({ref:CONF.branche,inputs:{fichier:v.fichier}})});
        if(r.status===204){etat.textContent="Suppression lancée (1 à 2 min)"; return}}catch(e2){}}
    noterSuppr(v.fichier,false); c.classList.remove("supprimee");
    etat.innerHTML=`❌ Échec (${String(e.message).replace(/[<>&]/g,"")}) <button class="second" style="padding:4px 10px">Réessayer</button>`;
    etat.querySelector("button").onclick=ev=>{ev.stopPropagation(); supprimerSansQuestion(v,c)};
  }
}
async function supprimerSansQuestion(v,c){const i=DATA.indexOf(v); if(i<0) return; const ok=window.confirm; window.confirm=()=>true; try{await supprimer(i,c)}finally{window.confirm=ok}}
$("#aPublier").onclick=()=>{if(choisie!==null) basculerPubli(DATA[choisie].fichier,$("#aPublier"))};
function majBoutons(){
  const p=$("#publier"); armer=null; p.classList.remove("confirmer");
  if(choisie===null){p.disabled=true;p.textContent="Publier sur TikTok";return}
  if(!lireJeton()){p.disabled=true;p.textContent="Connectez la régie pour publier";return}
  p.disabled=false; p.textContent = DATA[choisie].publie===true ? "Republier sur TikTok" : "Publier sur TikTok";
}
function ajusterBas(){setTimeout(()=>{document.querySelector("main").style.paddingBottom=($("#barre").offsetHeight+24)+"px"},50)}
function choisir(i){
  choisie=i; fichier=null; const v=DATA[i]; document.body.classList.add("lecture");
  ["#pouce","#bof","#legOk","#remOk","#programmer","#refaire","#refaireVoix","#refaireDecor","#voixJustes"].forEach(s=>$(s).disabled=!lireJeton()); $("#legEdit").value=v.legende||""; $("#noteAuteur").value=v.note_auteur?String(v.note_auteur):"";
  $("#pouce").classList.toggle("actif",v.avis===1); $("#bof").classList.toggle("actif",v.avis===-1);
  document.querySelectorAll("#liste .carte").forEach(c=>c.classList.toggle("choisie",+c.dataset.i===i));
  $("#choix").textContent="Sélection : "+v.titre; ["#copier","#voir","#manuel"].forEach(s=>$(s).disabled=false);
  const a=$("#apercu"); a.src=srcDe(v); a.style.display="block"; $("#suivi").textContent=""; majBoutons(); ajusterBas(); rendreCourbe(v); afficherCommentaire(v);
  $("#comparer").style.display=v.source?"block":"none"; afficherQui(v); afficherRemarque(v); majBoutonPubliFiche();
  if(v.origine==="tiktok"&&!(v.reps&&v.reps.length)) chargerRepliques(v,i);  // vidéo plus récente que le site : répliques lues en direct
}
// vidéo ajoutée depuis l'historique (plus récente que la dernière version du site) : ses répliques sont lues dans son sketch gardé,
// pour que « Dis ce qui ne va pas » et « Corriger qui parle » soient là aussi
async function chargerRepliques(v,i){
  try{const sk=await lireEpisode("sketchs/"+v.fichier.replace(/\.mp4$/,"")+".json");
    if(!sk||!Array.isArray(sk.repliques)) return;
    v.reps=sk.repliques.slice(0,60).map(r=>[String(r.p||""),String(r.t||"").slice(0,110)]);
    if(choisie===i){afficherQui(v); afficherRemarque(v)}}catch(e){}
}
// ------------------------------------------------ idée 5 : l'original et notre version côte à côte
$("#comparer").onclick=()=>{
  const v=DATA[choisie]; if(!v||!v.source)return;
  const id=(v.source.match(/\/video\/(\d+)/)||[])[1];
  if(!id){window.open(v.source,"_blank","noopener");return}            // lien court (vm.tiktok.com) : ouvert dans TikTok
  $("#coteOrig").innerHTML=`<iframe src="https://www.tiktok.com/embed/v2/${id}" allow="encrypted-media; fullscreen" allowfullscreen></iframe>`;
  $("#coteNous").src=srcDe(v); $("#cote").style.display="block"; $("#apercu").pause();
};
$("#coteFermer").onclick=()=>{$("#cote").style.display="none"; $("#coteOrig").innerHTML=""; $("#coteNous").pause()};
// ------------------------------------------------ idée 6 : corriger qui parle (réplique par réplique)
const PERSOS={presentateur:"Personnage 1",invite:"Personnage 2",envoyee:"Personnage 3",narrateur:"Voix off"};
// ------------------------------------------------ idée 11 : menus « 🎭 Changer les personnages » (sans IA : refaire « casting|{json} »)
const CAST_MENUS=[["genre","Homme / femme",[["h","Homme"],["f","Femme"]]],["age","Âge",[["enfant","Enfant"],["ado","Ado"],["adulte","Adulte"],["senior","Senior"]]],
  ["silhouette","Silhouette",[["petit","Le petit (grosse tête)"],["grand","Le grand (bâton)"]]],
  ["espece","Humain, animal ou objet",[["humain","Humain"],["chat","Chat"],["chien","Chien"],["lapin","Lapin"],["souris","Souris"],["oiseau","Oiseau"],["poisson","Poisson"],["steak","Steak"],["pizza","Pizza"],["oeuf","Œuf"],["banane","Banane"],["croissant","Croissant"],["voiture","Voiture"],["frigo","Frigo"],["telephone","Téléphone"]]],
  ["cheveux","Coiffure",[["court","Courts"],["raie","Raie"],["rase","Rasés"],["boucles","Bouclés"],["herisse","Hérissés"],["afro","Afro"],["haute","Afro haute, dessus plat"],["chauve","Chauve"],["long","Longs"],["carre","Carré"],["queue","Queue de cheval"],["chignon","Chignon"],["tresses","Tresses"],["frange","Frange"]]],
  ["haut","Haut",[["tshirt","T-shirt"],["capuche","Sweat à capuche"],["chemise","Chemise"],["pull","Pull"],["costume","Costume"],["survetement","Survêtement"],["debardeur","Débardeur"],["polo","Polo"],["gilet","Gilet"],["robe","Robe"],["pyjama","Pyjama"]]],
  ["c_haut","Couleur du haut",[["rouge","Rouge"],["bleu","Bleu"],["bleu marine","Bleu marine"],["vert","Vert"],["jaune","Jaune"],["noir","Noir"],["blanc","Blanc"],["gris","Gris"],["rose","Rose"],["violet","Violet"],["orange","Orange"],["marron","Marron"]]],
  ["chapeau","Chapeau",[["aucun","Aucun"],["casquette","Casquette"],["bonnet","Bonnet"],["chapeau","Chapeau"],["beret","Béret"],["bob","Bob"],["couronne","Couronne"],["bandana","Bandana"]]],
  ["lunettes","Lunettes",[["oui","Oui"],["non","Non"]]]];
function afficherCasting(v){
  const b=$("#castBloc"), l=$("#castListe"); l.innerHTML="";
  if(!v.reps||!v.reps.length||!lireJeton()){b.style.display="none";return}
  b.style.display="block"; $("#castOk").disabled=true;
  const presents=[...new Set(v.reps.map(r=>r[0]).filter(p=>PERSOS[p]&&p!=="narrateur"))];
  presents.forEach(p=>{
    const g=document.createElement("details"); g.className="groupe"; g.innerHTML=`<summary>${PERSOS[p]} <small>« ${(v.reps.find(r=>r[0]===p)||["",""])[1].slice(0,40).replace(/</g,"&lt;")}… »</small></summary>`;
    CAST_MENUS.forEach(([cle,nom,opts])=>{
      const lab=document.createElement("label"); lab.textContent=nom; const s=document.createElement("select"); s.dataset.p=p; s.dataset.cle=cle;
      s.innerHTML=`<option value="">— inchangé —</option>`+opts.map(([val,t])=>`<option value="${val}">${t}</option>`).join("");
      s.onchange=()=>{$("#castOk").disabled=!lireJeton()||![...l.querySelectorAll("select")].some(x=>x.value)}; lab.appendChild(s); g.appendChild(lab)});
    l.appendChild(g)});
}
$("#castOk").onclick=()=>{
  const v=DATA[choisie], c={};
  [...$("#castListe").querySelectorAll("select")].filter(s=>s.value).forEach(s=>{(c[s.dataset.p]=c[s.dataset.p]||{})[s.dataset.cle]=s.value});
  if(!Object.keys(c).length) return;
  lancerFlux("emission.yml",$("#castOk"),"🎭 Personnages changés : la nouvelle version remplacera l'ancienne dans la liste (15 à 40 min).",{refaire:v.fichier+"|casting|"+JSON.stringify(c)},$("#suivi"));
};
function afficherQui(v){
  afficherCasting(v);
  const b=$("#quiBloc"), l=$("#quiListe"); l.innerHTML="";
  if(!v.reps||!v.reps.length){b.style.display="none";return}
  b.style.display="block"; $("#quiOk").disabled=true;
  const presents=[...new Set(v.reps.map(r=>r[0]).filter(p=>PERSOS[p]))]; if(presents.length<2) presents.push(["presentateur","invite"].find(p=>!presents.includes(p)));
  v.reps.forEach(([p,t],k)=>{
    const d=document.createElement("div"); d.className="qui";
    const sel=document.createElement("select"); sel.dataset.k=k; sel.dataset.p=p;
    presents.forEach(x=>{const o=document.createElement("option"); o.value=x; o.textContent=PERSOS[x]; if(x===p)o.selected=true; sel.appendChild(o)});
    sel.onchange=()=>{d.classList.toggle("change",sel.value!==sel.dataset.p); $("#quiOk").disabled=!lireJeton()||!l.querySelector(".change")};
    const sp=document.createElement("span"); sp.textContent=t; d.append(sel,sp); l.appendChild(d);
  });
}
$("#voixJustes").onclick=()=>{const v=DATA[choisie]; if(!v) return;
  lancerFlux("banc.yml",$("#voixJustes"),"✅ Merci : cette vidéo entre dans le banc d'essai des voix (2 à 5 min). Le robot ne pourra plus jamais la rendre fausse.",{fichier:v.fichier},$("#suivi"))};
$("#quiOk").onclick=()=>{
  const v=DATA[choisie]; const ch=[...$("#quiListe").querySelectorAll("select")].filter(s=>s.value!==s.dataset.p).map(s=>s.dataset.k+"="+s.value);
  if(!ch.length)return;
  lancerFlux("emission.yml",$("#quiOk"),`🗣️ ${ch.length} réplique(s) rendue(s) au bon personnage : la nouvelle version remplacera l'ancienne dans la liste.`,{refaire:v.fichier+"|qui|"+ch.join(";")},$("#suivi"));
};
// ------------------------------------------------ onglet TikTok : chaque bloc dans un menu déroulant, ouvert / fermé gardé sur l'appareil
(()=>{let m={}; try{m=JSON.parse(localStorage.getItem("jt_replis")||"{}")}catch(e){}
  document.querySelectorAll("details.repliTk").forEach(d=>{const k=d.dataset.cle; if(k in m) d.open=!!m[k];
    d.addEventListener("toggle",()=>{m[k]=d.open; try{localStorage.setItem("jt_replis",JSON.stringify(m))}catch(e){}})})})();
// ------------------------------------------------ « Dis ce qui ne va pas, le robot corrige » (moteur/remarque.py)
const nbSignales=v=>(v.a_verifier||[]).length+((v.jury&&v.jury.remarques)||[]).length;
function afficherRemarque(v){
  const c=$("#crBloc"); if(c){const n=v?nbSignales(v):0; c.style.display=(v&&v.origine==="tiktok"&&n&&lireJeton())?"block":"none";
    if(n) $("#crOk").textContent=`🛠️ Corriger les ${n} problème${n>1?"s":""} signalé${n>1?"s":""}`}
  const b=$("#remBloc"); if(!b) return;
  b.style.display=(v&&v.origine==="tiktok"&&v.reps&&v.reps.length)?"block":"none"; $("#remCorr").value=""; $("#remCorrOk").disabled=true;
}
$("#remCorr").oninput=()=>{$("#remCorrOk").disabled=!lireJeton()||$("#remCorr").value.trim().length<4};
$("#remMicro").onclick=()=>{                                               // dictée : reconnaissance vocale du téléphone / du navigateur
  const R=window.SpeechRecognition||window.webkitSpeechRecognition;
  if(!R){toast("La dictée n'est pas disponible sur cet appareil : écrivez la remarque");return}
  const r=new R(); r.lang="fr-FR"; r.interimResults=false; r.maxAlternatives=1; $("#remMicro").textContent="⏺️";
  r.onresult=e=>{const t=e.results[0][0].transcript; const z=$("#remCorr"); z.value=(z.value?z.value+" ":"")+t; z.oninput()};
  r.onend=()=>{$("#remMicro").textContent="🎤"}; r.onerror=()=>{$("#remMicro").textContent="🎤"; toast("Dictée interrompue")};
  try{r.start()}catch(e){$("#remMicro").textContent="🎤"}
};
$("#crOk").onclick=()=>{
  const v=DATA[choisie]; if(!v) return;
  lancerFlux("emission.yml",$("#crOk"),"🛠️ Le robot corrige les problèmes signalés et refait la vidéo sur le même son (15 à 40 min) ; la nouvelle version remplace l'ancienne dans la liste.",{refaire:v.fichier+"|compte_rendu"},$("#suivi"));
};
$("#tkCorrigerTout").onclick=async()=>{                                    // toutes les vidéos signalées (non publiées), 10 au plus
  if(!lireJeton()){toast("Connectez d'abord la régie (onglet Réglages)");allerOnglet("config");return}
  const l=DATA.filter(v=>v.origine==="tiktok"&&!v.essai&&v.publie!==true&&((v.a_verifier||[]).length||(typeof v.confiance==="number"&&v.confiance<70))).sort((a,b)=>(confiance(a)||0)-(confiance(b)||0)).slice(0,10);
  if(!l.length){toast("Aucune vidéo non publiée avec des problèmes signalés ✓");return}
  if(!confirm(`Corriger ${l.length} vidéo(s) d'après leur compte rendu ?\n\nElles seront refaites l'une après l'autre sur le même son (20 à 40 min chacune) ; chaque nouvelle version remplace l'ancienne (pas de doublon).`)) return;
  const b=$("#tkCorrigerTout"); b.disabled=true; let ok=0;
  for(const v of l){try{const r=await gh(`/actions/workflows/emission.yml/dispatches`,{method:"POST",body:JSON.stringify({ref:CONF.branche,inputs:{refaire:v.fichier+"|compte_rendu"}})}); if(r.ok) ok++}catch(e){}}
  b.disabled=false; toast(ok?`🛠️ ${ok} vidéo(s) en correction (file d'attente)`:"❌ GitHub a refusé : réessayez");
};
$("#remCorrOk").onclick=()=>{
  const v=DATA[choisie], t=$("#remCorr").value.replace(/[\r\n|]+/g," ").trim().slice(0,600); if(!v||t.length<4) return;
  lancerFlux("emission.yml",$("#remCorrOk"),"🛠️ Remarque envoyée : le robot la comprend et refait la vidéo sur le même son (la nouvelle version remplacera l'ancienne dans la liste).",{refaire:v.fichier+"|remarque|"+t},$("#suivi"));
};
// ------------------------------------------------ publication en un bouton (workflow publier.yml)
$("#publier").onclick=async()=>{
  if(choisie===null)return; const v=DATA[choisie], p=$("#publier");
  if(armer!==choisie){armer=choisie;p.classList.add("confirmer");p.textContent="Touchez encore pour confirmer";setTimeout(()=>{if(armer===choisie)majBoutons()},5000);return}
  armer=null;p.classList.remove("confirmer");p.disabled=true;p.textContent="Envoi de l'ordre…";
  const depart=new Date(Date.now()-5000);
  try{
    const r=await gh("/actions/workflows/publier.yml/dispatches",{method:"POST",body:JSON.stringify({ref:CONF.branche,inputs:{fichier:v.fichier,forcer:v.publie===true?"oui":"non"}})});
    if(r.status!==204) throw new Error("GitHub a répondu "+r.status);
    p.textContent="Publication en cours…"; suivre(depart, v);
  }catch(e){toast("Impossible : "+e.message); majBoutons()}
};
async function suivre(depart, v){
  const s=$("#suivi"); s.textContent="Le robot envoie la vidéo à TikTok (1 à 3 minutes)…";
  for(let k=0;k<60;k++){
    await new Promise(r=>setTimeout(r,6000));
    try{
      const r=await gh("/actions/workflows/publier.yml/runs?event=workflow_dispatch&per_page=5"); const d=await r.json();
      const run=(d.workflow_runs||[]).find(x=>new Date(x.created_at)>=depart); if(!run) continue;
      if(run.status!=="completed"){s.textContent="Le robot travaille… ("+(run.status==="queued"?"en file d'attente":"en cours")+")";continue}
      if(run.conclusion==="success"){s.innerHTML="✅ Vidéo envoyée à TikTok. Le site se met à jour dans une minute.";v.publie=true}
      else{s.innerHTML=`❌ Échec. <a style="color:var(--bleu)" href="${run.html_url}" target="_blank" rel="noopener">Voir le détail</a> — vous pouvez utiliser « Partage manuel ».`;v.publie=false}
      const b=document.querySelector(`#liste .carte[data-i="${DATA.indexOf(v)}"] .badge`); if(b) b.outerHTML=badge(v); majBoutons(); return;
    }catch(e){ if(k>50){s.textContent="Suivi interrompu (connexion) : l'état apparaîtra dans l'appli."; majBoutons(); return} }
  }
  s.textContent="Toujours en cours : regardez l'onglet Actions du dépôt."; majBoutons();
}
// ------------------------------------------------ secours : partage manuel
const peutPartager = !!(navigator.canShare && navigator.canShare({files:[new File([""],"t.mp4",{type:"video/mp4"})]}));
function fermerVideo(){
  const a=$("#apercu"); a.pause(); a.removeAttribute("src"); a.load(); a.style.display="none";
  choisie=null; fichier=null; document.querySelectorAll(".carte").forEach(c=>c.classList.remove("choisie")); document.body.classList.remove("lecture"); majBoutonPubliFiche();
  $("#choix").textContent="Sélectionnez une vidéo pour la vérifier"; ["#copier","#voir","#manuel"].forEach(s=>$(s).disabled=true);
  $("#suivi").textContent=""; majBoutons(); ajusterBas();
}
$("#fermer").onclick=fermerVideo;
// ------------------------------------------------ actions sur la vidéo choisie
function action(a,valeur,msg,annuler){                                     // l'écran change tout de suite ; si GitHub refuse : retour en arrière
  if(choisie===null)return; const v=DATA[choisie];
  lancerFlux("regie.yml",$("#legOk"),msg,{action:a,fichier:v.fichier,valeur:String(valeur)},$("#suivi"),null,()=>{if(annuler) annuler(); toast("❌ Pas enregistré : retour en arrière")});
}
function avis(val,msg){const v=DATA[choisie], avant=v.avis; v.avis=v.avis===val?0:val; const maj=()=>{if(DATA[choisie]===v){$("#pouce").classList.toggle("actif",v.avis===1);$("#bof").classList.toggle("actif",v.avis===-1)}};
  maj(); action("avis",v.avis,msg,()=>{v.avis=avant; maj()})}
$("#pouce").onclick=()=>avis(1,"👍 Noté : le robot s'en servira comme exemple.");
$("#bof").onclick=()=>avis(-1,"👎 Noté : le robot évitera ce genre de sketch.");
$("#remOk").onclick=()=>{const n=$("#noteAuteur").value, t=$("#remAuteur").value.trim(); if(!n&&!t){toast("Mettez une note ou une remarque");return}
  action("remarque",(n||"")+"|"+t,"🎬 Merci ! Le jury s'en servira pour les prochaines vidéos."); $("#remAuteur").value=""};
$("#legOk").onclick=()=>{const t=$("#legEdit").value.trim(); if(!t){toast("Légende vide");return} const v=DATA[choisie], avant=v.legende; v.legende=t;
  action("legende",t,"✏️ Légende enregistrée.",()=>{v.legende=avant; if(DATA[choisie]===v) $("#legEdit").value=avant||""})};
$("#programmer").onclick=()=>{
  const q=$("#quand").value; if(!q){toast("Choisissez la date et l'heure");return}
  if(new Date(q)<new Date(Date.now()+10*60000)){toast("Choisissez une heure dans au moins 10 minutes");return}
  const v=DATA[choisie];
  lancerFlux("publier.yml",$("#programmer"),"🗓️ Publication programmée le "+new Date(q).toLocaleString("fr-FR",{dateStyle:"short",timeStyle:"short"})+" : Buffer s'en charge, même appli fermée.",{fichier:v.fichier,forcer:v.publie===true?"oui":"non",quand:q},$("#suivi"));
};
$("#refaire").onclick=()=>{const v=DATA[choisie], q=$("#refaireQuoi").value;
  lancerFlux("emission.yml",$("#refaire"),"🔁 Nouvelle version en fabrication. Elle remplacera l'ancienne dans la liste (sauf si l'ancienne est déjà publiée).",{refaire:v.fichier+"|"+q},$("#suivi"))};
[["#refaireVoix","voix","🎙️ Mêmes répliques et même image, nouvelles voix : la nouvelle version remplacera l'ancienne dans la liste."],
 ["#refaireDecor","decors","🖼️ Mêmes répliques et mêmes voix, nouveaux décors : la nouvelle version remplacera l'ancienne dans la liste."]].forEach(([s,q,m])=>{
  $(s).onclick=()=>{const v=DATA[choisie]; lancerFlux("emission.yml",$(s),m,{refaire:v.fichier+"|"+q},$("#suivi"))}});
document.addEventListener("keydown",e=>{if(e.key==="Escape"&&choisie!==null)fermerVideo()});
$("#voir").onclick=()=>{const a=$("#apercu");a.style.display="block";const p_=a.play(); if(p_&&p_.catch) p_.catch(()=>toast("Aperçu indisponible pour l'instant (vidéo pas encore en ligne ?)"))};
$("#copierCom").onclick=async()=>{const t=(DATA[choisie]||{}).commentaire||"";try{await navigator.clipboard.writeText(t);toast("Commentaire copié ✓ : collez-le sous la vidéo puis épinglez-le")}catch(e){prompt("Copiez le commentaire :",t)}};
$("#copier").onclick=async()=>{const t=DATA[choisie].legende||"";try{await navigator.clipboard.writeText(t);toast("Légende copiée")}catch(e){prompt("Copiez la légende :",t)}};
$("#manuel").onclick=async()=>{
  const v=DATA[choisie]; navigator.clipboard && navigator.clipboard.writeText(v.legende||"").catch(()=>{});
  if(!peutPartager){
    const a=document.createElement("a");a.href=pleinDe(v);a.download=v.fichier;a.target="_blank";a.rel="noopener";document.body.appendChild(a);a.click();a.remove();
    window.open("https://www.tiktok.com/tiktokstudio/upload","_blank");toast("Légende copiée · vidéo téléchargée");return;
  }
  const b=$("#manuel");
  if(!fichier){b.textContent="Préparation…";const jeton=charge={};
    try{const r=await fetch(pleinDe(v));if(!r.ok)throw new Error(r.status);const blob=await r.blob();if(charge!==jeton)return;fichier=new File([blob],v.fichier,{type:"video/mp4"});
      b.textContent="Touchez pour partager";}catch(e){b.textContent="Partage manuel";if(v.src){window.open(pleinDe(v),"_blank");toast("Vidéo toute neuve : téléchargée depuis GitHub, partagez-la depuis vos fichiers")}else toast("Chargement impossible")}
    return;}
  try{await navigator.share({files:[fichier],title:v.titre});toast("Choisissez TikTok, collez la légende, activez « Contenu IA »")}
  catch(e){if(e.name!=="AbortError")toast("Partage impossible : "+e.message)}
  b.textContent="Partage manuel";
};
// ------------------------------------------------ connexion d'un autre appareil par QR code (la clé voyage dans le « # » du lien, jamais envoyé au serveur)
(function(){const m=location.hash.match(/^#cle=(.+)$/); if(!m) return;
  try{ecrireJeton(decodeURIComponent(m[1]));}catch(e){}
  history.replaceState(null,"",location.pathname+location.search); setTimeout(()=>toast("Régie connectée sur cet appareil ✓"),300);})();
function lienConnexion(){return location.origin+location.pathname+"#cle="+encodeURIComponent(lireJeton())}
$("#montrerQR").onclick=async()=>{
  if(typeof qrcode==="undefined") await new Promise(ok=>{const sc=document.createElement("script");
    sc.src="https://cdnjs.cloudflare.com/ajax/libs/qrcode-generator/1.4.4/qrcode.min.js";sc.onload=sc.onerror=ok;document.head.appendChild(sc)});
  if(typeof qrcode==="undefined"){toast("Générateur de code indisponible : utilisez « Copier le lien »");$("#qr").style.display="block";return}
  const q=qrcode(0,"M"); q.addData(lienConnexion()); q.make(); $("#qrImg").innerHTML=q.createSvgTag({cellSize:6,margin:2,scalable:true});
  $("#qrImg").querySelector("svg").style.width="240px"; $("#qr").style.display="block"; $("#montrerQR").style.display="none";
  clearTimeout(window._qrT); window._qrT=setTimeout(()=>$("#cacherQR").click(),120000);
};
$("#cacherQR").onclick=()=>{$("#qr").style.display="none";$("#qrImg").innerHTML="";$("#montrerQR").style.display=""};
$("#copierLien").onclick=async()=>{try{await navigator.clipboard.writeText(lienConnexion());toast("Lien copié : ouvrez-le sur l'autre appareil")}catch(e){prompt("Lien de connexion :",lienConnexion())}};
// ------------------------------------------------ onglets (Accueil, Vidéos, Statistiques, Réglages) et filtre des vidéos
// ------------------------------------------------ onglets affichés (Réglages) : variable ONGLETS_MASQUES, gardée aussi sur l'appareil
const MASQUABLES=["accueil","videos","stats"];
// ------------------------------------------------ site « sons TikTok seulement » (décision de l'auteur du 15 novembre 2026)
// Les sketchs, Jojo / Kévin / Lila et leurs réglages sont MASQUÉS (classe « ancien »), pas effacés. SITE_COMPLET=1 les réaffiche.
function tiktokSeul(){return document.body.classList.contains("tiktok-seul")}
function modeSite(){
  let complet=false; try{complet=String((VARS&&VARS.SITE_COMPLET)||localStorage.getItem("jt_site_complet")||"0")==="1"}catch(e){}
  document.body.classList.toggle("tiktok-seul",!complet);
  const q=$("#refaireQuoi");                                               // refaire une vidéo TikTok : ni « nouveau sketch » ni « nouvelles voix »
  if(q){[...q.options].forEach(o=>{o.hidden=!complet&&o.value!=="decors"; o.disabled=!complet&&o.value!=="decors"}); if(!complet) q.value="decors"}
}
function appliquerOnglets(brut,local){
  try{if(!local&&Date.now()-(+localStorage.getItem("onglets_masques_t")||0)<5*60000) brut=localStorage.getItem("onglets_masques")}catch(e){}   // choix tout juste fait ici : prioritaire
  const m=new Set(String(brut||"").split(",").map(x=>x.trim()).filter(x=>MASQUABLES.includes(x)));
  try{localStorage.setItem("onglets_masques",[...m].join(",")); if(local) localStorage.setItem("onglets_masques_t",String(Date.now()))}catch(e){}
  document.querySelectorAll(".onglet").forEach(b=>b.style.display=m.has(b.dataset.o)?"none":"");
  document.querySelectorAll("[data-onglet-vu]").forEach(c=>c.checked=!m.has(c.dataset.ongletVu));
  const act=document.querySelector(".onglet.actif"); if(act&&m.has(act.dataset.o)) allerOnglet("tiktok");   // onglet caché : TikTok à la place
}
document.querySelectorAll("[data-onglet-vu]").forEach(c=>c.onchange=async()=>{
  const m=[...document.querySelectorAll("[data-onglet-vu]")].filter(x=>!x.checked).map(x=>x.dataset.ongletVu).join(",");
  appliquerOnglets(m,true);
  if(!lireJeton()){toast("Enregistré sur cet appareil (connectez la régie pour tous vos appareils)");return}
  try{await ecrireVar("ONGLETS_MASQUES",m||"-"); VARS.ONGLETS_MASQUES=m; toast("Onglets enregistrés ✓")}catch(e){toast("Impossible : "+e.message)}
});
function allerOnglet(o,f){
  if(f) choisirFiltre(f);
  if(tiktokSeul()&&(o==="accueil"||(o==="videos"&&FILTRE!=="tiktok"))){o="tiktok"; f=null}   // sketchs mis de côté : tout passe par l'onglet TikTok
  document.querySelectorAll(".onglet").forEach(x=>x.classList.toggle("actif",x.dataset.o===o));
  ["accueil","videos","tiktok","stats","config"].forEach(k=>$("#o-"+k).style.display=k===o?"":"none");
  document.querySelectorAll(".onglet").forEach(x=>x.classList.toggle("actif",x.dataset.o===(o==="videos"&&FILTRE==="tiktok"?"tiktok":o)));
  $("#filtres").style.display=(o==="videos"&&FILTRE==="tiktok")?"none":""; $("#enteteTk").style.display=(o==="videos"&&FILTRE==="tiktok")?"":"none";
  document.body.dataset.onglet=o; $("#barre").style.display=o==="videos"?"":"none";
  if(o==="videos"){rendre(); if(choisie!==null) document.querySelectorAll("#liste .carte").forEach(c=>c.classList.toggle("choisie",+c.dataset.i===choisie))}
  if(o==="accueil") rendreRecents();
  if(o==="stats") rendreStats();
  if(o==="config"||o==="tiktok") chargerReglages();
  if(o==="tiktok"){rendreTk(); majConnus(); marquerVusTk()}
  window.scrollTo(0,0);
}
function choisirFiltre(f){
  FILTRE=f; document.querySelectorAll("#filtres .chip").forEach(x=>x.classList.toggle("on",x.dataset.f===f));
  if(choisie!==null&&!passe(DATA[choisie],FILTRE)) fermerVideo(); rendre();
}
document.querySelectorAll(".onglet").forEach(b=>b.onclick=()=>allerOnglet(b.dataset.o,b.dataset.o==="videos"?"tout":null));
document.querySelectorAll("#filtres .chip").forEach(b=>b.onclick=()=>choisirFiltre(b.dataset.f));
$("#allerCnx").onclick=()=>{allerOnglet("config"); setTimeout(()=>$("#jeton2").focus(),100)};
// ------------------------------------------------ réglages (variables du dépôt GitHub)
// ------------------------------------------------ série d'un seul jet
function lancerSerie(){
  const n=document.querySelector('[data-var="EPISODES_PAR_SERIE"]').value||"5", f=$("#serieFormat").value;
  lancerFlux("emission.yml",$("#serieLot"),`🎬 Série de ${n} ${f==="mini"?"gags éclair":"sketchs longs"} en fabrication : plan de la saison, puis les épisodes à la suite (environ ${f==="mini"?20*n:35*n} min au total).`,{format:f,serie:"1"},$("#suiviSerie"))}
$("#serieLot").onclick=()=>{if(!lireJeton()){toast("Connectez la régie pour lancer la série");return} lancerSerie()};
document.querySelector('[data-var="EPISODES"]').addEventListener("change",e=>{
  if(e.target.value==="serie"&&lireJeton()&&confirm("Fabriquer maintenant tous les épisodes de la série, d'un seul jet ?")) setTimeout(lancerSerie,600)});
// ------------------------------------------------ programme et planning personnalisés
const NOMS_F={mini:"⚡ Gag",libre:"🎭 Long"}; let SEQ=["mini","mini","mini","libre"], CREN=[], JOURS=new Set([1,2,3,4,5,6,7]);
function dessinerSeq(){const z=$("#seqChips"); z.innerHTML="";
  SEQ.forEach((f,i)=>{const b=document.createElement("button");b.className="chip perso";b.textContent=(i+1)+". "+NOMS_F[f]+" ✕";b.onclick=()=>{SEQ.splice(i,1);dessinerSeq()};z.appendChild(b)});
  if(!SEQ.length) z.innerHTML='<span class="note">Séquence vide : ajoutez au moins une vidéo.</span>'}
document.querySelectorAll("[data-ajout]").forEach(b=>b.onclick=()=>{if(SEQ.length<30){SEQ.push(b.dataset.ajout);dessinerSeq()}});
$("#selFormat").onchange=async()=>{const v=$("#selFormat").value; $("#seqBloc").style.display=v==="seq"?"":"none"; if(v==="seq"){dessinerSeq();return}
  try{await ecrireVar("FORMAT",v);toast("Réglage enregistré ✓")}catch(e){toast("Impossible : "+e.message)}};
$("#seqEnr").onclick=async()=>{if(!SEQ.length){toast("Ajoutez au moins une vidéo");return}
  try{await ecrireVar("FORMAT","seq:"+SEQ.join(","));toast("Séquence enregistrée ✓")}catch(e){toast("Impossible : "+e.message)}};
const TYPES_CRENEAU=["programme","mini","libre"];
function lireHoraires(brut){CREN=[];JOURS=new Set([1,2,3,4,5,6,7]); brut=String(brut||"17").toLowerCase();
  if(brut.includes("|jours=")){const [a,j]=brut.split("|jours=");brut=a;const s=new Set([...j].filter(c=>"1234567".includes(c)).map(Number));if(s.size)JOURS=s}
  brut.split(";").map(x=>x.trim()).filter(Boolean).forEach(m=>{let [h,f]=m.split("=");h=h.trim();f=(f||"programme").trim(); if(!TYPES_CRENEAU.includes(f)) f="programme";
    if(h==="auto"){CREN.push({h:"auto",f});return} let [hh,mm]=h.replace("h",":").split(":");hh=+hh;mm=+(mm||0);
    if(!isNaN(hh)&&hh>=0&&hh<24) CREN.push({h:String(hh).padStart(2,"0")+":"+String(mm).padStart(2,"0"),f})});
  if(!CREN.length) CREN=[{h:"17:00",f:"programme"}]}
function dessinerPlanning(){const z=$("#creneaux"); z.innerHTML="";
  CREN.forEach((c,i)=>{const l=document.createElement("div");l.className="creneau";
    const [hh,mm]=(c.h==="auto"?"17:00":c.h).split(":");
    const optH=[...Array(24).keys()].map(x=>`<option value="${String(x).padStart(2,"0")}">${x} h</option>`).join("");
    const optM=[...Array(12).keys()].map(x=>`<option value="${String(x*5).padStart(2,"0")}">${String(x*5).padStart(2,"0")}</option>`).join("");
    l.innerHTML=(c.h==="auto"?'<span class="auto-h">📊 Auto</span>':`<span class="heure"><select class="perso hh">${optH}</select><select class="perso mm">${optM}</select></span>`)+
      `<select class="perso"><option value="programme">Selon le programme</option><option value="mini">⚡ Gag éclair</option><option value="libre">🎭 Sketch long</option></select><button class="second perso" title="Retirer">✕</button>`;
    const sh=l.querySelector(".hh"), sm=l.querySelector(".mm");             // listes heure / minutes : faciles au doigt sur téléphone
    if(sh){sh.value=hh; sm.value=String(Math.round((+mm||0)/5)*5%60).padStart(2,"0"); const maj=()=>{c.h=sh.value+":"+sm.value}; sh.onchange=maj; sm.onchange=maj; maj()}
    const s=l.querySelector("select:not(.hh):not(.mm)"); s.value=c.f; s.onchange=()=>{c.f=s.value};
    l.querySelector("button").onclick=()=>{CREN.splice(i,1);dessinerPlanning()}; z.appendChild(l)});
  const j=$("#jours"); j.innerHTML="";
  ["L","M","M","J","V","S","D"].forEach((n,k)=>{const b=document.createElement("button");b.className="chip perso"+(JOURS.has(k+1)?" on":"");b.textContent=n;
    b.title=["lundi","mardi","mercredi","jeudi","vendredi","samedi","dimanche"][k];
    b.onclick=()=>{JOURS.has(k+1)?JOURS.delete(k+1):JOURS.add(k+1);b.classList.toggle("on")};j.appendChild(b)})}
$("#ajCreneau").onclick=()=>{if(CREN.length<12){CREN.push({h:"18:00",f:"programme"});dessinerPlanning()}};
$("#ajAuto").onclick=()=>{if(!CREN.some(c=>c.h==="auto")){CREN.push({h:"auto",f:"programme"});dessinerPlanning()}};
$("#planEnr").onclick=async()=>{
  if(!CREN.length){toast("Ajoutez au moins un créneau");return} if(!JOURS.size){toast("Cochez au moins un jour");return}
  const tri=[...CREN].sort((a,b)=>a.h==="auto"?1:b.h==="auto"?-1:a.h.localeCompare(b.h));
  let v=tri.map(c=>c.h+(c.f&&c.f!=="programme"?"="+c.f:"")).join(";"); if(JOURS.size<7) v+="|jours="+[...JOURS].sort().join("");
  try{await ecrireVar("HEURE",v);toast("Planning enregistré ✓ ("+tri.length+" créneau"+(tri.length>1?"x":"")+")")}catch(e){toast("Impossible : "+e.message)}};
function chargerPerso(v){const f=String(v.FORMAT||"cycle");
  if(f.startsWith("seq:")){SEQ=f.slice(4).split(",").filter(x=>NOMS_F[x]);$("#selFormat").value="seq";$("#seqBloc").style.display=""}
  else{$("#selFormat").value=["cycle","mini","libre"].includes(f)?f:"cycle";$("#seqBloc").style.display="none"}
  dessinerSeq(); lireHoraires(v.HEURE); dessinerPlanning()}
lireHoraires("17"); dessinerPlanning(); dessinerSeq();
$("#lienActions").href="https://github.com/"+CONF.depot+"/actions";
async function ecrireVar(nom,valeur){
  const corps=JSON.stringify({name:nom,value:String(valeur)});
  let r=await gh("/actions/variables/"+nom,{method:"PATCH",body:corps});
  if(r.status===404) r=await gh("/actions/variables",{method:"POST",body:corps});
  if(!r.ok) throw new Error("GitHub a répondu "+r.status);
}
const champs=()=>document.querySelectorAll("#o-config [data-var], #o-tiktok [data-var]");
function activer(on){champs().forEach(c=>c.disabled=!on);document.querySelectorAll("#o-config .action,[data-enr],#o-config .perso").forEach(b=>b.disabled=!on)}
$("#cleExpire").onchange=()=>{ecrireExpire($("#cleExpire").value); rappelCle()};
rappelCle(); setInterval(rappelCle,3600e3);
$("#garder2").onclick=()=>{const v=$("#jeton2").value.trim(); if(!v)return; ecrireJeton(v); ecrireExpire(""); rappelCle(); $("#jeton2").value=""; lireAuto(); majBoutons(); majBandeau(); chargerReglages(); verifierEnCours()};
async function chargerReglages(){
  $("#cfgConnexion").style.display=lireJeton()?"none":""; $("#appairage").style.display=lireJeton()?"":"none"; $("#oublier").style.display=lireJeton()?"":"none";
  if(!lireJeton()){activer(false);$("#cfgEtat").textContent="";return}
  $("#cfgEtat").textContent="Lecture des réglages…";
  try{
    const r=await gh("/actions/variables?per_page=100"); const d=await r.json(); const v={}; VARS=v;
    (d.variables||[]).forEach(x=>v[x.name]=x.value);
    champs().forEach(c=>{const val=(c.dataset.var in v)?v[c.dataset.var]:c.dataset.def;
      if(c.dataset.bascule) c.classList.toggle("on",String(val)!=="0"); else c.value=val;});
    chargerPerso(v); activer(true); majConnus(); $("#cfgEtat").textContent="Régie connectée ✓ — chaque changement est enregistré tout de suite.";
    try{localStorage.setItem("jt_site_complet",v.SITE_COMPLET==="1"?"1":"0")}catch(e){} modeSite();
    appliquerOnglets(v.ONGLETS_MASQUES||""); if($("#o-tiktok").style.display!=="none") rendreTk(); rendreStock();
    nettoyerAbos(v); ajouterOrigines(v);
  }catch(e){$("#cfgEtat").textContent="Erreur : "+e.message+" — vérifiez la clé (droits Actions et Variables).";activer(false);
    if(/jeton refusé/.test(e.message)) $("#cfgConnexion").style.display=""}
}
champs().forEach(c=>{
  if(c.dataset.texte) return;
  const ev=c.dataset.bascule?"click":"change";
  c.addEventListener(ev,async()=>{
    const val=c.dataset.bascule?(c.classList.contains("on")?"0":"1"):c.value; c.disabled=true;
    try{await ecrireVar(c.dataset.var,val); VARS[c.dataset.var]=val; if(c.dataset.bascule) c.classList.toggle("on",val==="1"); toast("Réglage enregistré ✓"); resumePubli()}
    catch(e){toast("Impossible : "+e.message); chargerReglages()}
    c.disabled=false;
  });
});
document.querySelectorAll("[data-enr]").forEach(b=>b.onclick=async()=>{
  const c=document.querySelector(`[data-var="${b.dataset.enr}"]`); const val=c.value.trim(); if(!val)return;
  try{await ecrireVar(b.dataset.enr,val); VARS[b.dataset.enr]=val; toast("Enregistré ✓ (visible dès la prochaine vidéo)"); resumePubli()}catch(e){toast("Impossible : "+e.message)}
});
async function lancerFlux(fichier,bouton,texte,inputs,zone,fini,annuler){
  bouton.disabled=true; const s=zone||$("#suiviCfg"); const depart=new Date(Date.now()-5000);
  try{
    const r=await gh(`/actions/workflows/${fichier}/dispatches`,{method:"POST",body:JSON.stringify(inputs?{ref:CONF.branche,inputs}:{ref:CONF.branche})});
    if(r.status!==204) throw new Error("GitHub a répondu "+r.status);
    s.textContent="✓ Lancé. "+texte; let echecs=0;
    for(let k=0;k<200;k++){
      await new Promise(r=>setTimeout(r,15000));
      let d;                                                     // suivi : une coupure réseau passagère (appli en arrière-plan…) n'est pas une erreur
      try{d=await (await gh(`/actions/workflows/${fichier}/runs?event=workflow_dispatch&per_page=3`)).json(); echecs=0}
      catch(e){ if(++echecs>=4){s.textContent="✓ Lancé. Suivi interrompu (connexion) : le résultat apparaîtra dans l'appli quand ce sera fini.";break} continue }
      const run=(d.workflow_runs||[]).find(x=>new Date(x.created_at)>=depart); if(!run) continue;
      if(run.status!=="completed"){s.textContent=texte+" ("+(run.status==="queued"?"en file d'attente":"en cours")+")";continue}
      s.innerHTML=run.conclusion==="success"?(fini?"✅ Terminé.":"✅ Terminé. Rouvrez l'application dans une minute pour voir le résultat."):`❌ Échec. <a style="color:var(--bleu)" href="${run.html_url}" target="_blank" rel="noopener">Voir le détail</a>`;
      if(run.conclusion!=="success"&&annuler){try{annuler()}catch(e){}}
      if(fini){try{await fini(run.conclusion==="success")}catch(e){}}
      break;
    }
  }catch(e){s.textContent="Impossible : "+(/failed to fetch|load failed|network/i.test(e.message)?"pas de connexion internet (réessayez)":e.message); if(annuler){try{annuler()}catch(e2){}}}
  bouton.disabled=false;
}
// ------------------------------------------------ Accueil : « Créer une vidéo » (lien TikTok, mon texte ou idée automatique ; court ou long)
let SRC="texte", FMT="mini";
function majCreer(){
  document.querySelectorAll("[data-src]").forEach(b=>b.classList.toggle("on",b.dataset.src===SRC));
  document.querySelectorAll("[data-fmt]").forEach(b=>b.classList.toggle("on",b.dataset.fmt===FMT));
  $("#mTexteBloc").style.display=SRC==="texte"?"":"none"; $("#mAutoNote").style.display=SRC==="idee"?"":"none";
}
$("#creerBtn").onclick=()=>{const p=$("#creer"), ouvrir=p.style.display==="none"; p.style.display=ouvrir?"":"none";
  $("#creerBtn").textContent=ouvrir?"✕ Fermer":"➕ Créer une vidéo"; if(ouvrir) majCreer()};
document.querySelectorAll("[data-src]").forEach(b=>b.onclick=()=>{SRC=b.dataset.src; majCreer()});
document.querySelectorAll("[data-fmt]").forEach(b=>b.onclick=()=>{FMT=b.dataset.fmt; majCreer()});
$("#mMode").onchange=()=>{const s=$("#mMode").value==="script";
  $("#mAide").textContent=s?"Mon script (une réplique par ligne : « Jojo : … », « Kévin : … », « Lila : … »)":"Idée / thème de la vidéo";
  $("#mTexte").placeholder=s?"Jojo : Je vais résilier ma salle de sport.\nKévin : T'y es allé combien de fois ?\nJojo : Une. Pour m'inscrire.\nLila : Donc tu payes 30 € par mois pour un souvenir.":"Ex. : Jojo essaie de résilier son abonnement de salle de sport, mais le conseiller ne le laisse jamais partir.";
  $("#mStyleL").style.display=s?"none":""};
function lancerCreation(texte,inputs){
  $("#mSuivi").dataset.libre="0";
  if($("#mApercu")&&$("#mApercu").checked){inputs=Object.assign({},inputs,{apercu:"1"}); texte="👀 Aperçu rapide (10 s) en fabrication (environ 8 min). Il apparaîtra dans l'onglet Vidéos."}
  lancerFlux("emission.yml",$("#mCreer"),texte,inputs,$("#mSuivi"));
  $("#creer").style.display="none"; $("#creerBtn").textContent="➕ Créer une vidéo";
  $("#mSuivi").scrollIntoView({behavior:"smooth",block:"center"});
}
$("#mCreer").onclick=()=>{
  if(!lireJeton()){toast("Connectez d'abord la régie (onglet Réglages)");allerOnglet("config");return}
  const nomF=FMT==="mini"?"⚡ Gag éclair":"🎭 Sketch long";
  if(SRC==="idee"){
    lancerCreation(FMT==="mini"?"⚡ Le robot fabrique un gag éclair (15 à 30 min)…":"🎭 Le robot fabrique un sketch long (20 à 40 min)…",{format:FMT});
    return;
  }
  const t=$("#mTexte").value.trim(); if(t.length<8){toast("Tapez d'abord votre idée ou votre script");return}
  const script=$("#mMode").value==="script";
  if(script&&!/^\s*[^:\n]{1,25}:/m.test(t)){toast("Format du script : une réplique par ligne, « Jojo : … »");return}
  const theme=script?"SCRIPT::"+t:(t+($("#mStyle").value?"\n"+$("#mStyle").value:""));
  lancerCreation(nomF+" (votre texte) en fabrication (15 à 40 min). Il apparaîtra dans l'onglet Vidéos.",{format:FMT,theme});
};
// fabrication déjà en cours (lancée par le planning ou un autre appareil) : affichée dans l'Accueil
// ------------------------------------------------ barre de progression en temps réel (accueil et onglet TikTok)
// le robot publie son avancement toutes les 5 s (statut « progression-<run> » du commit) ; entre deux points, la barre et le
// compte à rebours avancent seuls, seconde par seconde
const SUIVI={runs:{},site:null,durees:{emission:25*60,site:5*60},maj:0,anonyme:0};
// sans la clé de la régie (autre appareil, PC) : lecture publique du dépôt, plus espacée (GitHub : 60 lectures/heure)
async function ghLire(chemin){
  if(lireJeton()) return gh(chemin);
  const r=await fetch(API+chemin,{cache:"no-store",headers:{"Accept":"application/vnd.github+json"}});
  if(r.status===403||r.status===429){const z=+r.headers.get("x-ratelimit-reset")||0; SUIVI.bloque=z?z*1000:Date.now()+15*60000; dessinerSuivi()}   // limite de GitHub sans clé
  if(!r.ok) throw new Error("lecture "+r.status); return r}
const sansCleBloque=()=>!lireJeton()&&(SUIVI.bloque||0)>Date.now();
const fmtReste=s=>s<=20?"quelques secondes":s<90?"≈ "+Math.round(s)+" s":"≈ "+Math.floor(s/60)+" min"+(s<600&&s%60>=10?" "+String(Math.round(s%60)).padStart(2,"0")+" s":"");
async function suiviLent(){                                                // toutes les 20 s : fabrications en cours, étape, durées habituelles
  if(!CONF.depot||document.hidden||sansCleBloque()) return;
  if(!lireJeton()){if(Date.now()-SUIVI.anonyme<110000) return; SUIVI.anonyme=Date.now()}   // sans clé : toutes les 2 min
  try{
    if(Date.now()-SUIVI.maj>600000){SUIVI.maj=Date.now();
      for(const [w,k] of [["emission.yml","emission"],["site.yml","site"]]){
        if(!lireJeton()) break;
        const d=await (await gh(`/actions/workflows/${w}/runs?status=success&per_page=15`)).json();
        const ds=(d.workflow_runs||[]).map(r=>(new Date(r.updated_at)-new Date(r.run_started_at||r.created_at))/1000).filter(x=>x>(k==="site"?60:300)).sort((a,b)=>a-b);
        if(ds.length) SUIVI.durees[k]=ds[Math.floor(ds.length/2)]}}
    const d=await (await ghLire("/actions/workflows/emission.yml/runs?per_page=15")).json(); const vus=new Set();
    for(const r of (d.workflow_runs||[])){
      const recent=r.status!=="completed"||(Date.now()-new Date(r.updated_at))<10*60000; if(!recent) continue;
      const s=SUIVI.runs[r.id]||(SUIVI.runs[r.id]={id:r.id,sha:r.head_sha,url:r.html_url,debut:new Date(r.run_started_at||r.created_at).getTime()});
      s.statut=r.status; s.conclusion=r.conclusion;
      if(!lireJeton()&&r.status==="completed"&&!s.vu) continue;           // sans clé : seulement les fabrications en cours
      try{const j=await (await ghLire(`/actions/runs/${r.id}/jobs`)).json(); const job=(j.jobs||[]).find(x=>x.name==="emission"), fj=(j.jobs||[]).find(x=>x.name==="file");
        s.attente=!job&&!!fj&&fj.status!=="completed";                     // file d'attente : attend que la vidéo d'avant soit finie
        s.fabrique=(!!job&&job.conclusion!=="skipped")||s.attente; if(job){s.etapeGh=((job.steps||[]).find(x=>x.status==="in_progress")||{}).name||""; s.jobStatut=job.status; s.debut=new Date(job.started_at||s.debut).getTime()}}catch(e){}
      if(s.fabrique) vus.add(String(r.id));
    }
    Object.keys(SUIVI.runs).forEach(k=>{if(!vus.has(k)) delete SUIVI.runs[k]});
    const enCours=new Set((d.workflow_runs||[]).filter(r=>r.status!=="completed").map(r=>String(r.id)));   // une fabrication vient de finir :
    if([...(SUIVI.enCours||[])].some(k=>!enCours.has(k))){actualiserStats(); setTimeout(actualiserStats,25000)}   // la nouvelle vidéo tout de suite
    SUIVI.enCours=enCours;
    const sd=await (await ghLire("/actions/workflows/site.yml/runs?per_page=1")).json(); const r=(sd.workflow_runs||[])[0];
    SUIVI.site=r&&r.status!=="completed"?{debut:new Date(r.run_started_at||r.created_at).getTime(),url:r.html_url}:null;
  }catch(e){}
  dessinerSuivi();
}
async function suiviRapide(){                                              // toutes les 5 s : l'avancement publié par le robot
  if(document.hidden||sansCleBloque()||(!lireJeton()&&Date.now()-(SUIVI.anoRapide||0)<110000)) return;
  if(!lireJeton()) SUIVI.anoRapide=Date.now();
  for(const s of Object.values(SUIVI.runs)){
    if(s.statut==="completed"&&s.lu) continue;
    try{const d=await (await ghLire(`/commits/${s.sha}/status?per_page=100`)).json(); s.vu=true;
      let st=(d.statuses||[]).find(x=>x.context==="progression-"+s.id);
      if(!st){try{const c=await (await ghLire(`/commits/${s.sha}/check-runs?check_name=progression-${s.id}`)).json(); const cr=(c.check_runs||[])[0];   // voie de secours
        if(cr&&cr.output&&cr.output.title) st={description:cr.output.title,state:cr.status!=="completed"?"pending":(cr.conclusion==="success"?"success":"failure")}}catch(e){}}
      if(st){const [p,ty,txt,fin]=String(st.description||"").split("|"); const pct=+p||0;
        if(pct!==s.pct||txt!==s.texte){s.pct=pct; s.t_pct=Date.now()} s.type=ty==="tiktok"?"🎵 Son TikTok":ty==="sketch"?"🎭 Sketch":ty; s.texte=txt; s.fin=fin?(+fin)*1000:null; s.etat=st.state; if(s.statut==="completed") s.lu=true}
    }catch(e){}
  }
  dessinerSuivi();
}
function dessinerSuivi(){                                                  // chaque seconde : barre et compte à rebours qui avancent
  const zones=document.querySelectorAll(".progressions"); if(!zones.length) return;
  const now=Date.now(), lignes=[];
  for(const s of Object.values(SUIVI.runs).sort((a,b)=>a.debut-b.debut)){
    let pct, txt, reste, cls="";
    const finEst=s.fin||(s.debut+SUIVI.durees.emission*1000);
    if(s.statut==="completed"&&s.pct==null&&s.conclusion==="success") continue;   // rien fabriqué (planning : rien à faire)
    if(s.statut==="completed"){
      const ok=s.conclusion==="success"&&s.etat!=="failure"; cls=ok?"ok":"ko"; pct=ok?100:(s.pct||0);
      txt=ok?(s.texte||"Vidéo prête"):(s.etat==="failure"?(s.texte||"Pas de vidéo cette fois"):"Échec de la fabrication"); reste=null;
    }else if(s.attente||s.jobStatut==="queued"||s.statut==="queued"){pct=0; txt=s.texte&&/En file/.test(s.texte)?s.texte:"En file d'attente (une autre vidéo passe avant)"; reste=null}
    else if(s.pct!=null&&!/En file/.test(s.texte||"")){
      reste=Math.max(0,(finEst-now)/1000);
      const plafond=Math.min(99,s.pct+(s.texte&&s.texte.includes("Dessin")?6:4));   // avance doucement jusqu'au prochain point du robot
      const u=s.fin?Math.min(1,(now-s.t_pct)/Math.max(1000,(s.fin-s.t_pct))):Math.min(1,(now-s.t_pct)/60000);
      pct=s.pct+(plafond-s.pct)*u*(s.fin?(100-s.pct)/100:0.5); txt=s.texte;
    }else{const u=Math.min(1,(now-s.debut)/120000); pct=1+2*u; txt=s.etapeGh&&!/Fabriquer/.test(s.etapeGh)?"Préparation de la machine ("+s.etapeGh+")":"Préparation de la machine"; reste=Math.max(0,(finEst-now)/1000)}
    const debut=new Date(s.debut).toLocaleTimeString("fr-FR",{hour:"2-digit",minute:"2-digit"});
    lignes.push(`<div class="prog ${cls}"><div class="haut"><span>${(s.type||"🎬 Vidéo")} · lancée à ${debut}</span><span>${Math.floor(pct)} %</span></div>
      <div class="barre"><div class="plein" style="width:${pct.toFixed(1)}%"></div></div>
      <div class="bas"><span>${String(txt||"").replace(/[<>&]/g,"")}</span><span>${reste!=null?fmtReste(reste)+" restantes":(cls==="ko"?`<a style="color:var(--bleu)" href="${s.url}" target="_blank" rel="noopener">Détail</a>`:"")}</span></div></div>`);
  }
  if(SUIVI.site){const u=Math.min(0.97,(now-SUIVI.site.debut)/(SUIVI.durees.site*1000)), r=Math.max(0,SUIVI.durees.site-(now-SUIVI.site.debut)/1000);
    lignes.push(`<div class="prog"><div class="haut"><span>🌐 Mise en ligne sur le site</span><span>${Math.floor(u*100)} %</span></div><div class="barre"><div class="plein" style="width:${(u*100).toFixed(1)}%"></div></div><div class="bas"><span>La vidéo apparaîtra dans l'appli à la fin</span><span>${fmtReste(r)} restantes</span></div></div>`)}
  if(sansCleBloque()) lignes.unshift(`<p class="note">⏸️ Suivi en direct en pause : sans connexion, GitHub limite les lectures (reprise vers ${new Date(SUIVI.bloque).toLocaleTimeString("fr-FR",{hour:"2-digit",minute:"2-digit"})}). Connectez la régie (⚙️ Réglages) pour un suivi sans limite.</p>`);
  const html=lignes.length?lignes.join(""):'<p class="note">Aucune fabrication en cours.</p>';
  zones.forEach(z=>{if(z.innerHTML!==html) z.innerHTML=html});
  const m=$("#mSuivi"); if(m&&m.dataset.libre==="1") m.style.display=lignes.length?"none":"";
}
setInterval(suiviLent,20000); setInterval(suiviRapide,5000); setInterval(dessinerSuivi,1000); setInterval(rendreStock,30000); setTimeout(rendreStock,800);
document.addEventListener("visibilitychange",()=>{if(!document.hidden){suiviLent().then(suiviRapide)}});
async function verifierEnCours(){
  suiviLent().then(suiviRapide);
  if(!lireJeton()||!CONF.depot) return;
  try{const d=await (await gh("/actions/workflows/emission.yml/runs?per_page=5")).json();
    const run=(d.workflow_runs||[]).find(x=>x.status!=="completed"); const z=$("#mSuivi");
    if(run&&z.dataset.libre==="1") z.innerHTML=`🎬 Une vidéo est en fabrication (lancée à ${new Date(run.created_at).toLocaleTimeString("fr-FR",{hour:"2-digit",minute:"2-digit"})}, ${run.status==="queued"?"en file d'attente":"en cours"}). <a style="color:var(--bleu)" href="${run.html_url}" target="_blank" rel="noopener">Détail</a>`;
  }catch(e){}
}
const b64u=b=>btoa(String.fromCharCode(...new Uint8Array(b))).replace(/\+/g,"-").replace(/\//g,"_").replace(/=+$/,"");
const deB64u=s=>Uint8Array.from(atob(s.replace(/-/g,"+").replace(/_/g,"/")+"===".slice((s.length+3)%4)),c=>c.charCodeAt(0));
async function ajouterOrigines(v){                                         // 🎙️ créateurs d'origine trouvés par le robot (idée 5 du 23 novembre) :
  try{                                                                     // inscrits une seule fois dans « Mes profils » (retirés ensuite = jamais remis)
    const d=await lireEpisode("createurs_origine.json"); if(!d||!Array.isArray(d.profils)) return;
    const net=x=>String(x||"").trim().replace(/^https?:\/\/(www\.)?tiktok\.com\//,"").replace(/[/?].*$/,"").replace(/^@/,"").toLowerCase();
    const faits=new Set(String(v.PROFILS_ORIGINE_AJOUTES||"").split(/[\n,;]+/).map(net).filter(Boolean));
    const noirs=new Set(String(v.PROFILS_INTERDITS||"").split(/[\n,;]+/).map(net).filter(Boolean));
    const neufs=d.profils.map(f=>net(f.profil)).filter(p=>p&&!faits.has(p)&&!noirs.has(p)); if(!neufs.length) return;
    let liste=String(v.PROFILS_TIKTOK||"").trim(); if(!liste&&CONNUS.length) liste=CONNUS.join("\n");   // (liste vide = profils déjà connus)
    const deja=new Set(liste.split(/[\n,;]+/).map(net)), a=neufs.filter(p=>!deja.has(p));
    if(a.length){liste=(liste?liste+"\n":"")+a.map(p=>"@"+p).join("\n"); await ecrireVar("PROFILS_TIKTOK",liste); v.PROFILS_TIKTOK=liste;
      const t=document.querySelector('[data-var="PROFILS_TIKTOK"]'); if(t) t.value=liste}
    const f2=[...faits,...neufs].join("\n"); await ecrireVar("PROFILS_ORIGINE_AJOUTES",f2); v.PROFILS_ORIGINE_AJOUTES=f2;
    if(a.length) toast(`🎙️ ${a.length} créateur(s) d'origine ajouté(s) à vos profils : `+a.map(p=>"@"+p).join(", "));
  }catch(e){}
}
async function nettoyerAbos(v){                                            // appareils disparus (signalés par le robot) : retirés de la liste
  try{
    const morts=new Set(CONF.abos_morts||[]); if(!morts.size) return; let l=[]; try{l=JSON.parse(v.PUSH_ABONNEMENTS||"[]")}catch(_){return}
    const emp=async e=>Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",new TextEncoder().encode(String(e))))).map(b=>b.toString(16).padStart(2,"0")).join("").slice(0,20);
    let moi="";                                                            // jamais l'appareil où l'appli est ouverte (réabonné : même adresse)
    try{const reg=await Promise.race([navigator.serviceWorker.ready,new Promise(r=>setTimeout(()=>r(null),3000))]); const sub=reg&&reg.pushManager?await reg.pushManager.getSubscription():null; moi=sub?sub.endpoint:""}catch(_){}
    const garde=[]; for(const a of l){if(a.endpoint===moi||!morts.has(await emp(a.endpoint))) garde.push(a)}
    if(garde.length===l.length) return;
    await ecrireVar("PUSH_ABONNEMENTS",JSON.stringify(garde)); v.PUSH_ABONNEMENTS=JSON.stringify(garde);
    toast(garde.length?`🔔 ${l.length-garde.length} appareil(s) qui ne recevaient plus les alertes retiré(s)`:"🔔 Plus aucun appareil ne reçoit les alertes : réactivez les notifications (Réglages)");
  }catch(e){}
}
$("#activerNotifs").onclick=async()=>{
  const z=$("#suiviNotif");
  try{
    if(!lireJeton()) throw new Error("connectez d'abord la régie");
    if(!("serviceWorker" in navigator)||!("PushManager" in window)) throw new Error("cet appareil ne gère pas les notifications (sur iPhone : installez d'abord l'appli sur l'écran d'accueil)");
    if(await Notification.requestPermission()!=="granted") throw new Error("autorisation refusée : réactivez-la dans les réglages du navigateur");
    z.textContent="Activation…";
    if(!Object.keys(VARS).length){const r=await gh("/actions/variables?per_page=100"); (await r.json()).variables.forEach(x=>VARS[x.name]=x.value)}
    let pub=VARS.VAPID_PUBLIQUE;
    if(!pub||!VARS.VAPID_PRIVEE){                                   // clés du robot, créées une seule fois
      const k=await crypto.subtle.generateKey({name:"ECDSA",namedCurve:"P-256"},true,["sign","verify"]);
      pub=b64u(await crypto.subtle.exportKey("raw",k.publicKey)); const pr=b64u(await crypto.subtle.exportKey("pkcs8",k.privateKey));
      await ecrireVar("VAPID_PRIVEE",pr); await ecrireVar("VAPID_PUBLIQUE",pub); VARS.VAPID_PRIVEE=pr; VARS.VAPID_PUBLIQUE=pub;
    }
    const reg=await navigator.serviceWorker.ready; let ab=await reg.pushManager.getSubscription();
    if(ab&&b64u(ab.options.applicationServerKey)!==pub){await ab.unsubscribe(); ab=null}
    if(!ab) ab=await reg.pushManager.subscribe({userVisibleOnly:true,applicationServerKey:deB64u(pub)});
    let l=[]; try{l=JSON.parse(VARS.PUSH_ABONNEMENTS||"[]")}catch(_){}
    l=l.filter(x=>x.endpoint!==ab.endpoint); l.push(ab.toJSON()); l=l.slice(-6);
    await ecrireVar("PUSH_ABONNEMENTS",JSON.stringify(l)); VARS.PUSH_ABONNEMENTS=JSON.stringify(l);
    z.textContent="✅ Notifications activées sur cet appareil ("+l.length+" appareil(s) au total). Touchez « Envoyer une notification de test »."
  }catch(e){z.textContent="Impossible : "+e.message}
};
$("#betLancer").onclick=()=>lancerFlux("betisier.yml",$("#betLancer"),"😅 Bêtisier en montage (2 à 5 min). Il apparaîtra dans la liste des vidéos.",{jours:"7"},$("#suiviBet"));
let VX={rec:null,morceaux:[],b64:"",fin:null};
$("#vxRec").onclick=async()=>{
  if(VX.rec&&VX.rec.state==="recording"){VX.rec.stop();return}
  try{
    const flux=await navigator.mediaDevices.getUserMedia({audio:{echoCancellation:true,noiseSuppression:true}});
    const type=["audio/webm;codecs=opus","audio/ogg;codecs=opus","audio/mp4"].find(x=>window.MediaRecorder&&MediaRecorder.isTypeSupported(x))||"";
    VX.rec=new MediaRecorder(flux,type?{mimeType:type,audioBitsPerSecond:16000}:{audioBitsPerSecond:16000}); VX.morceaux=[];
    VX.rec.ondataavailable=e=>VX.morceaux.push(e.data);
    VX.rec.onstop=()=>{flux.getTracks().forEach(x=>x.stop()); clearTimeout(VX.fin); $("#vxRec").textContent="⏺️ Recommencer";
      const b=new Blob(VX.morceaux,{type:VX.rec.mimeType}); $("#vxEcoute").src=URL.createObjectURL(b); $("#vxEcoute").style.display="block";
      const r=new FileReader(); r.onload=()=>{VX.b64=String(r.result).split(",")[1]||"";
        const ok=VX.b64.length>3000&&VX.b64.length<60000; $("#vxEnv").disabled=!ok||!lireJeton();
        $("#suiviVx").textContent=ok?"Réécoutez, puis envoyez.":(VX.b64.length>=60000?"Trop long : recommencez en 15 secondes environ.":"Trop court : parlez au moins 8 secondes.")};
      r.readAsDataURL(b)};
    VX.rec.start(); $("#vxRec").textContent="⏹️ Arrêter"; $("#suiviVx").textContent="🔴 Enregistrement… (arrêt automatique à 18 s)";
    VX.fin=setTimeout(()=>{if(VX.rec.state==="recording")VX.rec.stop()},18000);
  }catch(e){$("#suiviVx").textContent="Micro indisponible : autorisez le micro pour ce site ("+e.message+")."}
};
$("#vxEnv").onclick=()=>{if(!VX.b64)return;
  lancerFlux("voix_auteur.yml",$("#vxEnv"),"🎙️ Votre voix est en cours d'installation (1 à 2 min). Elle servira dès la prochaine vidéo.",{role:$("#vxRole").value,emotion:$("#vxEmo").value,audio:VX.b64},$("#suiviVx"))};
$("#couperNotifs").onclick=async()=>{                                     // plus aucune notification sur CET appareil
  const z=$("#suiviNotif");
  try{
    if(!lireJeton()) throw new Error("connectez d'abord la régie");
    z.textContent="Désactivation…"; let fin="";
    if("serviceWorker" in navigator){const reg=await Promise.race([navigator.serviceWorker.ready,new Promise(r=>setTimeout(()=>r(null),4000))]); const ab=reg&&reg.pushManager&&await reg.pushManager.getSubscription();
      if(ab){fin=ab.endpoint; await ab.unsubscribe()}}
    if(!Object.keys(VARS).length){const r=await gh("/actions/variables?per_page=100"); (await r.json()).variables.forEach(x=>VARS[x.name]=x.value)}
    let l=[]; try{l=JSON.parse(VARS.PUSH_ABONNEMENTS||"[]")}catch(_){}
    const reste=fin?l.filter(x=>x.endpoint!==fin):l;
    if(reste.length!==l.length){await ecrireVar("PUSH_ABONNEMENTS",JSON.stringify(reste)); VARS.PUSH_ABONNEMENTS=JSON.stringify(reste)}
    z.textContent=fin?`🔕 Notifications désactivées sur cet appareil (${reste.length} autre(s) appareil(s) les reçoivent encore). Touchez « Activer » pour les remettre.`
                     :"🔕 Cet appareil ne recevait pas de notifications.";
  }catch(e){z.textContent="Impossible : "+e.message}
};
$("#testNotif").onclick=()=>lancerFlux("notifier.yml",$("#testNotif"),"🔔 Envoi d'une notification de test (environ 30 s)…",{titre:"Petits.Dramas",texte:"Les notifications marchent 🎉"},$("#suiviNotif"));
$("#realLancer").onclick=()=>{if(!lireJeton()){toast("Connectez la régie");return} const f=$("#realFormat").value;
  if(confirm(f==="mini"?"Fabriquer un gag éclair réaliste ? Il consomme des crédits ElevenLabs (vidéo IA).":"Fabriquer un sketch long réaliste ? Une dizaine de plans de vidéo IA : c'est nettement plus de crédits ElevenLabs."))
  lancerFlux("emission.yml",$("#realLancer"),f==="mini"?"🎬 Gag réaliste en fabrication (20 à 40 min).":"🎬 Sketch long réaliste en fabrication (30 à 60 min).",{format:f,rendu:"realiste"},$("#suiviReal"))};
{const S=__STATS__, e=$("#statsEtat");
 e.textContent=!S.compte?"Enregistrez le compte (OK) : le robot lira les vues chaque matin."
  :"Dernière lecture de @"+S.compte+(S.maj?" le "+new Date(S.maj).toLocaleString("fr-FR",{dateStyle:"short",timeStyle:"short"}):"")+" : "
   +(S.videos?S.videos+" vidéo(s), "+S.vues.toLocaleString("fr-FR")+" vues au total.":"aucune vidéo publiée pour l'instant.")}
$("#majsite").onclick=()=>lancerFlux("site.yml",$("#majsite"),"🔄 Mise à jour de l'application (2 à 3 min)…");
activer(false);
// ------------------------------------------------ application installable
if("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(()=>{});
let invite=null;
window.addEventListener("beforeinstallprompt",e=>{e.preventDefault();invite=e;$("#installer").style.display="inline-block"});
$("#installer").onclick=async()=>{if(!invite)return;invite.prompt();await invite.userChoice.catch(()=>{});invite=null;$("#installer").style.display="none"};
window.addEventListener("appinstalled",()=>{$("#installer").style.display="none";toast("Application installée ✓")});
rendre(); rendreRecents(); rendreOutils(); afficherAuto(); lireAuto(); majBoutons(); majBandeau(); verifierEnCours(); majPointTk(); $("#barre").style.display="none";
try{appliquerOnglets(localStorage.getItem("onglets_masques")||"")}catch(e){}
modeSite(); allerOnglet(tiktokSeul()?"tiktok":"accueil");
(function partageRecu(){                                                   // lien partagé depuis l'appli TikTok (Web Share Target)
  const q=new URLSearchParams(location.search); if(!q.get("partage")) return;
  const m=((q.get("lien")||"")+" "+(q.get("texte")||"")+" "+(q.get("titre")||"")).match(/https?:\/\/([a-z0-9-]+\.)*tiktok\.com\/\S+/i);
  history.replaceState(null,"",location.pathname);
  allerOnglet("tiktok");
  if(!m){toast("Le partage ne contenait pas de lien TikTok");return}
  const d_=$("#tkLien").closest("details"); if(d_) d_.open=true;
  $("#tkLien").value=m[0].replace(/[).,;]+$/,""); $("#tkLien").scrollIntoView({behavior:"smooth",block:"center"});
  $("#tkCreer").classList.add("pulse"); toast("Lien TikTok reçu ✓ Touchez « Fabriquer sur ce son »");
})();
(function raccourciRecu(){                                                 // raccourcis de l'icône (manifeste « shortcuts »)
  const r=new URLSearchParams(location.search).get("raccourci"); if(!r) return;
  history.replaceState(null,"",location.pathname); allerOnglet("tiktok");
  const ouvrir=cle=>{const d=document.querySelector(`details.repliTk[data-cle="${cle}"]`); if(d){d.open=true; d.scrollIntoView({behavior:"smooth",block:"start"})}};
  if(r==="mes"){ouvrir("videos");return}
  ouvrir("lancer");
  setTimeout(()=>{ if(r==="hasard"){ if(confirm("Lancer une vidéo sur un son au hasard de vos profils ?")) $("#tkHasard").click() } else if(r==="chaine3"){$("#tkNb").value=3; $("#tkSerie").click()} },400);   // (confirmation demandée par le bouton)
})();
if(lireJeton()) chargerReglages();                                        // onglets cachés et vidéos cochées : réglages de tous les appareils
if(!CONF.depot) $("#autoAide").textContent="Site de test : boutons du robot inactifs.";
</script></body></html>
"""

if __name__ == "__main__":
    construire()
