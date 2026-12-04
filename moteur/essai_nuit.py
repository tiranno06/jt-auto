"""Essai de la nuit (idée reprise de buzz-insolite, choix de l'auteur du 4 décembre 2026).

Chaque nuit (essai_nuit.yml, vers 2 h 47 à Paris), le robot essaie chacun de ses outils SANS rien fabriquer ni publier, pour qu'une
panne se voie le soir même et pas au moment de fabriquer ou de publier une vidéo :
  - IA et crédits (Claude, Mistral, Gemini, Groq, GitHub Models, OpenRouter, ElevenLabs, Modal) : même contrôle que le bouton
    « Vérifier maintenant » (episodes/credits.json, les voyants du site sont donc à jour chaque matin) ;
  - TikTok : la liste des vidéos d'un créateur suivi, puis le téléchargement d'une de ses vidéos ;
  - écoute : cette vidéo transcrite par Whisper chez Groq ;
  - Buffer : le compte @petitsdramas est bien connecté, sa file n'est pas en pause ;
  - réserve de sons : nombre de sons prêts ;
  - site : la page en ligne répond.
Résultat dans episodes/sante.json (carte « 🩺 Essai de la nuit » des Réglages du site) ; un outil en panne = notification (une fois
par nuit). ESSAI_NUIT=0 pour couper."""
import datetime, json, os, subprocess, sys, tempfile, time, urllib.request

ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ICI)
FICHIER = os.path.join(ICI, "..", "episodes", "sante.json")
SITE = "https://tiranno06.github.io/jt-auto/version.txt"


def _essai(nom, fonction, resultats):
    """Lance un essai ; (etat, detail) : etat « ok », « attention » (orange) ou « panne » (rouge)."""
    t = time.time()
    try: etat, detail = fonction()
    except Exception as e: etat, detail = "panne", f"erreur : {str(e)[:200]}"
    resultats.append({"outil": nom, "etat": etat, "detail": detail, "secondes": round(time.time() - t, 1)})
    print(f"{ {'ok': '✅', 'attention': '🟠', 'panne': '❌'}.get(etat, '?') } {nom} : {detail}", flush=True)


def ia():
    import credits
    credits.main()
    c = json.load(open(credits.FICHIER, encoding="utf-8"))
    if c.get("ia") == "aucune": return "panne", "aucune IA ne répond"
    gratuites = ["mistral", "gemini", "groq", "github", "openrouter"]
    refus = [k for k in gratuites if c.get(k) == "cle"]
    vides = [k for k in gratuites if c.get(k) in ("epuise", "erreur")]
    ok = [k for k in gratuites if c.get(k) in ("ok", "limite")]
    detail = f"IA qui répondent : {', '.join(ok) or 'aucune gratuite'}" + (f" ; clé refusée : {', '.join(refus)}" if refus else "") \
             + (f" ; à court ou muettes : {', '.join(vides)}" if vides else "") + f" ; ElevenLabs {c.get('elevenlabs')}, Modal {c.get('modal')}"
    if refus or c.get("modal") == "cle": return "panne", detail
    return ("attention" if len(ok) < 2 or c.get("modal") == "budget" else "ok"), detail


def tiktok(etat):
    import profils_tiktok as P
    for pseudo in P.liste()[:4]:
        v = [x for x in P.videos(pseudo) if (x.get("duree") or 30) <= 60]
        if not v: continue
        dossier = tempfile.mkdtemp(); sortie = os.path.join(dossier, "essai.%(ext)s")
        for var in P.VARIANTES:
            r = subprocess.run([sys.executable, "-m", "yt_dlp", "--no-warnings", "--socket-timeout", "30", *var, "-f", "worst[ext=mp4]/worst",
                                "--max-filesize", "40M", "-o", sortie, v[0]["url"]], capture_output=True, text=True, timeout=300)
            f = [os.path.join(dossier, x) for x in os.listdir(dossier) if not x.endswith(".part")]
            if r.returncode == 0 and f:
                etat["fichier"] = f[0]
                return "ok", f"@{pseudo} lu ({len(v)} vidéos courtes), une vidéo téléchargée ({os.path.getsize(f[0]) // 1024} Ko)"
        return "panne", f"@{pseudo} lu mais téléchargement impossible ({(r.stderr or '').strip()[-150:]})"
    return "panne", "aucun créateur suivi ne répond (TikTok bloque peut-être la lecture)"


def ecoute(etat):
    if not etat.get("fichier"): return "attention", "pas de vidéo téléchargée à écouter"
    if not os.environ.get("GROQ_API_KEY"): return "attention", "pas de clé Groq (Whisper de la machine utilisé)"
    import ecoute as E
    mots = E.groq(etat["fichier"])
    return ("ok", f"Whisper (Groq) : {len(mots)} mots entendus") if mots else ("panne", "Whisper (Groq) n'a rien rendu")


def buffer():
    cle = os.environ.get("BUFFER_API_KEY")
    if not cle: return "panne", "clé Buffer absente : aucune publication possible"
    import publier
    chaines = publier.etat_canaux(cle)
    try: i = publier.choisir_canal(chaines, "tiktok")
    except RuntimeError as e: return "panne", str(e)                       # @petitsdramas absent : rien ne partirait
    if not i: return "panne", "aucun compte TikTok connecté à Buffer"
    c = next(x for x in chaines if x.get("id") == i)
    if c.get("isDisconnected"): return "panne", f"@{c.get('name')} déconnecté de Buffer : à reconnecter sur publish.buffer.com"
    if c.get("isLocked"): return "panne", f"@{c.get('name')} verrouillé chez Buffer"
    if c.get("isQueuePaused"): return "panne", f"file de publication de @{c.get('name')} en pause chez Buffer"
    autres = [x.get("name") for x in chaines if str(x.get("service", "")).lower() == "tiktok" and x.get("id") != i]
    return "ok", f"@{c.get('name')} connecté" + (f" (autres comptes TikTok, jamais utilisés : {', '.join(autres)})" if autres else "")


def reserve():
    import pre_ecoute
    if not pre_ecoute.actif(): return "ok", "réserve de sons coupée dans les réglages"
    n, voulu = len(pre_ecoute.stock()), pre_ecoute.stock_voulu()
    return ("ok" if n else "attention"), f"{n} son(s) prêt(s) sur {voulu}"


def site():
    r = urllib.request.urlopen(urllib.request.Request(SITE + f"?t={int(time.time())}", headers={"User-Agent": "petitsdramas-robot/1.0"}), timeout=30)
    return ("ok", "le site répond") if r.status == 200 else ("panne", f"le site répond {r.status}")


def main():
    if str(os.environ.get("ESSAI_NUIT") or "1").strip() == "0": print("Essai de la nuit coupé (ESSAI_NUIT=0)"); return 0
    res, etat = [], {}
    _essai("IA et crédits", ia, res)
    _essai("TikTok (lecture et téléchargement)", lambda: tiktok(etat), res)
    _essai("Écoute (Whisper)", lambda: ecoute(etat), res)
    _essai("Buffer (publication)", buffer, res)
    _essai("Réserve de sons", reserve, res)
    _essai("Site en ligne", site, res)
    d = {"date": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), "essais": res,
         "pannes": sum(r["etat"] == "panne" for r in res)}
    os.makedirs(os.path.dirname(FICHIER), exist_ok=True)
    with open(FICHIER, "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False, indent=1)
    pannes = [r for r in res if r["etat"] == "panne"]
    if pannes:
        try:
            __import__("alerte").alerter("🩺 Essai de la nuit : " + ("1 outil en panne" if len(pannes) == 1 else f"{len(pannes)} outils en panne"),
                                         " ; ".join(f"{r['outil']} : {r['detail']}" for r in pannes)[:400])
        except Exception as e: print(f"alerte impossible ({str(e)[:150]})")
    print(f"Essai de la nuit : {len(res) - len(pannes)}/{len(res)} outils en état de marche", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
