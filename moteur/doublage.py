"""Vidéo construite sur la bande son d'une vidéo TikTok (onglet Manuel → « Depuis une vidéo TikTok »).

1. yt-dlp récupère le son de la vidéo (et le nom du compte d'origine, pour le crédit dans la description) ;
2. ElevenLabs isole les voix (pour le mouvement des bouches) et transcrit avec qui parle et quand (Scribe, séparation des voix) ;
   repli : Whisper, une seule voix ;
3. Claude reconstitue la scène : quel personnage joue quelle voix, la situation, les décors, les émotions, le titre ;
4. le moteur cartoon anime Jojo, Kévin et Lila en play-back exact sur la bande son d'origine, gardée telle quelle (voix + musique).

preparer(url) -> (sk, audios, mots) prêts pour cartoon.rendre."""
import math, base64, json, os, re, subprocess, tempfile, wave
import reseau
import numpy as np

SR, SRM = 22050, 44100
DUREE_MAX = 180                                                            # au-delà de 3 min : refusé (coût des décors et du rendu)
ROLES = ("presentateur", "invite", "envoyee", "narrateur")
NOMS = {"presentateur": "Jojo", "invite": "Kévin", "envoyee": "Lila", "narrateur": "voix off"}

def journal(m): print(m, flush=True)

def _lire_wav(chemin):
    with wave.open(chemin) as w: return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768

def _vers_mono(src, dst):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-ac", "1", "-ar", str(SR), dst], check=True)
    return _lire_wav(dst)

def lien_valide(url):
    return bool(re.match(r"^https?://([a-z0-9-]+\.)*tiktok\.com/\S+$", (url or "").strip(), re.I))

VARIANTES = (["--impersonate", "chrome"], ["--extractor-args", "tiktok:api_hostname=api16-normal-c-useast1a.tiktokv.com"], [])

def _ytdlp(url, tmp):
    """yt-dlp, en imitant un vrai navigateur puis par l'API de l'appli TikTok (la page web bloque souvent les serveurs) -> (infos, fichier)."""
    import sys
    err = ""
    for v in VARIANTES:
        for f in os.listdir(tmp):
            if f.startswith("src."): os.remove(f"{tmp}/{f}")
        r = subprocess.run([sys.executable, "-m", "yt_dlp", "--no-playlist", "--no-warnings", "--socket-timeout", "30", *v, "-f", "best[acodec!=none][height<=1080]/best[acodec!=none]/bestaudio/best",
                            "-o", f"{tmp}/src.%(ext)s", "-j", "--no-simulate", url], capture_output=True, text=True, timeout=600)
        src = next((f"{tmp}/{f}" for f in os.listdir(tmp) if f.startswith("src.") and not f.endswith(".part")), None)
        if r.returncode == 0 and src:
            journal(f"  son téléchargé (yt-dlp {' '.join(v) or 'standard'})")
            return json.loads(r.stdout.strip().splitlines()[-1]), src
        err = (r.stderr or "").strip()[-200:]; journal(f"  yt-dlp {' '.join(v) or 'standard'} : échec ({err[:120]})")
    return None, err

def _tikwm(url, tmp):
    """Dernier recours : service public tikwm.com (lien direct du fichier de la vidéo)."""
    import urllib.parse, urllib.request
    ua = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"}
    req = urllib.request.Request("https://www.tikwm.com/api/?" + urllib.parse.urlencode({"url": url, "hd": "0"}), headers=ua)
    d = (json.loads(reseau.ouvrir(req, timeout=60)) or {}).get("data") or {}
    lien = d.get("play") or d.get("wmplay")
    if not lien: raise RuntimeError("tikwm : vidéo introuvable")
    if lien.startswith("/"): lien = "https://www.tikwm.com" + lien
    open(f"{tmp}/src.mp4", "wb").write(reseau.ouvrir(urllib.request.Request(lien, headers=ua), timeout=300))
    a = d.get("author") or {}
    journal("  son téléchargé (tikwm)")
    return {"uploader": a.get("unique_id"), "channel": a.get("nickname"), "duration": d.get("duration"), "webpage_url": url}, f"{tmp}/src.mp4"

def debut_parole(sig, seuil=0.8):
    """Instant (s) où la voix commence vraiment. Silero VAD d'abord (idée 3 : une vraie voix, pas un souffle ni la musique), sinon
    l'énergie de la voix isolée par tranches de 20 ms (0,2 s de suite au-dessus du seuil)."""
    try:
        z_ = __import__("ecoute").parole(sig, SR)
        if z_: return float(next((a for a, b in z_ if b - a >= 0.25), z_[0][0]))
    except Exception as _e: __import__("pannes").avale(_e)
    x = np.asarray(sig, np.float32); n = int(0.02 * SR)
    if len(x) < n * 20: return 0.0
    rms = np.sqrt(np.mean(x[:len(x) // n * n].reshape(-1, n) ** 2, axis=1))
    thr = max(0.01, 0.12 * float(np.percentile(rms, 95)))
    haut = (rms > thr).astype(int); fen = np.convolve(haut, np.ones(10, int), "valid")
    k = int(np.argmax(fen >= 6)) if (fen >= 6).any() else 0
    return k * 0.02


DEBUT_MAX = 0.5                                                            # s : la 1re parole arrive au plus tard ici (rétention)


def attente_premier_mot(mots, limite=0.6, marge=0.2):
    """Secondes à couper encore au début quand le premier mot transcrit arrive après `limite` (le spectateur scrolle avant)."""
    if not mots: return 0.0
    s0 = float(mots[0].get("s") or 0)
    return round(s0 - marge, 3) if s0 > limite else 0.0


def couper_debut(tmp, info, t0, chemin_voix=None):
    """Silence du début retiré (vidéo d'origine, piste, son mono et voix isolée coupés au MÊME instant : rien ne se décale).
    Renvoie (piste, mono, voix_sig ou None)."""
    src = info.get("_fichier") or ""
    if src and os.path.exists(src):
        dst = f"{tmp}/src_coupe.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t0:.3f}", "-i", src, "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                        "-c:a", "aac", dst], check=True)
        info["_fichier"] = dst
    piste = f"{tmp}/piste.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t0:.3f}", "-i", piste,
                    "-ac", "2", "-ar", str(SRM), f"{tmp}/piste_c.wav"], check=True)
    os.replace(f"{tmp}/piste_c.wav", piste)
    mono = _vers_mono(piste, f"{tmp}/mono.wav"); voix = None
    if chemin_voix and os.path.exists(chemin_voix):
        c2 = chemin_voix.rsplit(".", 1)[0] + "_c.wav"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t0:.3f}", "-i", chemin_voix, "-ac", "1", "-ar", str(SR), c2], check=True)
        os.replace(c2, chemin_voix); voix = _lire_wav(chemin_voix)
    return piste, mono, voix


def silences_a_couper(mots, zones=None, voix=None, seuil=1.0, garde=0.45):
    """Longs silences de l'original à raccourcir (choix de l'auteur du 15 novembre 2026, idée 4) : un blanc de plus de `seuil` s
    entre deux mots, où personne ne parle (Silero) et où la voix isolée reste calme (un rire ou un souffle compte : on ne coupe
    pas), est ramené à `garde` s. Renvoie [(début, fin)] des morceaux à retirer (jamais avant le 1er mot ni après le dernier)."""
    out = []
    for m0, m1 in zip(mots, mots[1:]):
        a, b = float(m0["e"]), float(m1["s"])
        if b - a <= seuil: continue
        if zones and any(za < b - 0.05 and zb > a + 0.05 for za, zb in zones): continue   # Silero entend de la voix dans le blanc
        if voix is not None:
            x = np.asarray(voix[int(a * SR):int(b * SR)], np.float32); ref = np.asarray(voix, np.float32)
            if len(x) and np.sqrt(np.mean(x ** 2)) > 0.25 * np.sqrt(np.mean(ref ** 2) + 1e-12): continue   # rire, souffle : gardé
        out.append((round(a + garde / 2, 3), round(b - garde / 2, 3)))
    return out


def decaler(t, coupes):
    """Instant t après le retrait des morceaux `coupes` (un instant DANS un morceau retiré va à son début)."""
    d = 0.0
    for a, b in coupes:
        if t >= b: d += b - a
        elif t > a: return a - d
    return t - d


def couper_silences(tmp, info, coupes, chemin_voix=None):
    """Retire les mêmes morceaux de la vidéo d'origine, de la piste, du son mono et de la voix isolée. Renvoie (piste, mono, voix).
    asetnsamples : coupe au millième (sinon par paquets, dont la taille change avec la version de ffmpeg : 65 ms d'écart le 23 décembre)."""
    garde = "+".join(f"between(t,{a:.3f},{b:.3f})" for a, b in coupes)
    src = info.get("_fichier") or ""
    if src and os.path.exists(src):
        dst = f"{tmp}/src_silences.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-vf", f"select='not({garde})',setpts=N/FRAME_RATE/TB",
                        "-af", f"asetnsamples=n=64:p=0,aselect='not({garde})',asetpts=N/SR/TB", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-c:a", "aac", dst], check=True)
        info["_fichier"] = dst
    piste = f"{tmp}/piste.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", piste, "-af", f"asetnsamples=n=64:p=0,aselect='not({garde})',asetpts=N/SR/TB",
                    "-ac", "2", "-ar", str(SRM), f"{tmp}/piste_s.wav"], check=True)
    os.replace(f"{tmp}/piste_s.wav", piste)
    mono = _vers_mono(piste, f"{tmp}/mono.wav"); voix = None
    if chemin_voix and os.path.exists(chemin_voix) and chemin_voix != f"{tmp}/mono.wav":
        c2 = chemin_voix.rsplit(".", 1)[0] + "_s.wav"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", chemin_voix, "-af", f"asetnsamples=n=64:p=0,aselect='not({garde})',asetpts=N/SR/TB",
                        "-ac", "1", "-ar", str(SR), c2], check=True)
        os.replace(c2, chemin_voix); voix = _lire_wav(chemin_voix)
    return piste, mono, voix


def piste_calee(d, journal=print):
    """Chemin de la bande son à monter, VÉRIFIÉE (22 décembre : une vidéo montée sur le son entier alors que les répliques sont calées
    sur le son aux silences raccourcis : 9,6 s de retard à la fin, donc chaque voix sur le mauvais personnage). Durée attendue = celle
    de l'écoute. Trop longue parce que les silences n'ont pas été retirés : ils le sont ici. Sinon ValueError : jamais de vidéo décalée."""
    f = d["piste"]
    if os.environ.get("PISTE_CALEE", "1") == "0" or not d.get("duree"): return f
    def dur(x):
        with wave.open(x) as w: return w.getnframes() / w.getframerate()
    a = dur(f); voulu = float(d["duree"])
    if abs(a - voulu) <= PISTE_ECART: return f
    coupes = [tuple(x) for x in d.get("silences") or []]; debut = float(d.get("debut") or 0)
    if abs(a - debut - sum(y - x for x, y in coupes) - voulu) <= PISTE_ECART:
        tmp = tempfile.mkdtemp(); g = f"{tmp}/piste.wav"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{debut:.3f}", "-i", f, "-ac", "2", "-ar", str(SRM), g], check=True)
        if coupes: couper_silences(tmp, {}, coupes)
        if abs(dur(g) - voulu) <= PISTE_ECART:
            journal(f"  bande son recalée : {a - voulu:.1f} s de silences n'avaient pas été raccourcis"); d["piste"] = g; return g
    raise ValueError(f"bande son de {a:.1f} s au lieu de {voulu:.1f} s : les voix seraient décalées, vidéo non montée")


PISTE_ECART = 0.3                                                         # s (écart mesuré sur 10 vraies vidéos : 0,03 s au plus)


def image_lisible(src):
    """L'image de la vidéo s'ouvre-t-elle vraiment (début et milieu) ?"""
    import cv2
    c = cv2.VideoCapture(src); n = int(c.get(cv2.CAP_PROP_FRAME_COUNT) or 0); ok = c.read()[0]
    if ok and n > 20: c.set(cv2.CAP_PROP_POS_FRAMES, n // 2); ok = c.read()[0]
    c.release(); return bool(ok)


def secourir_image(src, url, tmp):
    """Vidéo téléchargée dont l'image ne s'ouvre pas (22 décembre : un son sans aucun témoin image, donc écarté à tort) : conversion,
    puis nouveau téléchargement en H.264. Renvoie le fichier à utiliser pour l'IMAGE (le son, lui, est déjà bon)."""
    import sys
    try:
        if image_lisible(src): return src
    except Exception as e: __import__("pannes").avale(e); return src
    journal("  image de la vidéo illisible : conversion puis nouveau téléchargement")
    dst = f"{tmp}/image_h264.mp4"
    essais = [["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-map", "0:v:0", "-map", "0:a:0?", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", dst]]
    essais += [[sys.executable, "-m", "yt_dlp", "--no-playlist", "--no-warnings", "--force-overwrites", "--socket-timeout", "30", *v,
                "-f", "best[vcodec^=h264][acodec!=none]", "-o", dst, url] for v in VARIANTES[::2]]
    for c in essais:
        try:
            subprocess.run(c, capture_output=True, timeout=300)
            if os.path.exists(dst) and image_lisible(dst): journal("  image récupérée"); return dst
        except Exception as e: __import__("pannes").avale(e)
    journal("  image toujours illisible : le son seul est écouté"); return src


def telecharger(url, tmp):
    """Son de la vidéo -> (infos, piste stéréo 44,1 kHz pour le montage, piste mono 22 kHz pour l'analyse)."""
    url = (url or "").strip()
    if not lien_valide(url): raise RuntimeError("il faut un lien de vidéo TikTok (https://www.tiktok.com/@compte/video/… ou https://vm.tiktok.com/…)")
    info, src = _ytdlp(url, tmp)
    if info is None:
        err = src
        try: info, src = _tikwm(url, tmp)
        except Exception as e:
            raise RuntimeError(f"téléchargement impossible (vidéo privée, supprimée, lien incorrect ou TikTok bloque le serveur) : {err[:200]} / {str(e)[:150]}")
    info["_fichier"] = src                                                 # la vidéo elle-même (image analysée par analyse_video)
    if float(info.get("duration") or 0) > DUREE_MAX: raise RuntimeError(f"vidéo trop longue ({info.get('duration')} s, {DUREE_MAX} s au plus)")
    piste = f"{tmp}/piste.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-vn", "-ac", "2", "-ar", str(SRM), piste], check=True)
    mono = _vers_mono(piste, f"{tmp}/mono.wav")
    if len(mono) / SR > DUREE_MAX + 5: raise RuntimeError(f"vidéo trop longue ({len(mono) / SR:.0f} s, {DUREE_MAX} s au plus)")
    if np.abs(mono).max() < 0.01: raise RuntimeError("la vidéo n'a pas de son")
    info["_fichier"] = secourir_image(src, url, tmp)
    return info, piste, mono

class _Rep:
    def __init__(self, contenu): self.content = contenu
    def json(self): return json.loads(self.content or b"{}")

def _multipart(chemin, fichiers, champs, timeout=600):
    """Envoi de fichier à ElevenLabs (multipart/form-data, bibliothèque standard uniquement)."""
    import urllib.error, urllib.request, uuid
    bord = uuid.uuid4().hex; corps = b""
    for k, v in champs.items():
        corps += f'--{bord}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    for k, (nom, f, typ) in fichiers.items():
        corps += f'--{bord}\r\nContent-Disposition: form-data; name="{k}"; filename="{nom}"\r\nContent-Type: {typ}\r\n\r\n'.encode() + f.read() + b"\r\n"
    corps += f"--{bord}--\r\n".encode()
    req = urllib.request.Request("https://api.elevenlabs.io" + chemin, data=corps, method="POST",
                                 headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"], "Content-Type": f"multipart/form-data; boundary={bord}"})
    try: return _Rep(reseau.ouvrir(req, timeout=timeout))
    except urllib.error.HTTPError as e: raise RuntimeError(f"ElevenLabs {e.code} : {e.read()[:300]!r}")

def eleven_ok():
    """ElevenLabs utilisable ? Clé présente et crédit pas épuisé (registre des pannes du 19 novembre : le robot savait au départ que
    le crédit était épuisé mais l'appelait quand même 2 à 4 fois par vidéo, ~40 s perdues et une « panne » notée à chaque fois)."""
    return bool(os.environ.get("ELEVENLABS_API_KEY")) and os.environ.get("ELEVENLABS", "1") != "0"


def _eleven_echec(e):
    """Crédit épuisé ou clé refusée : ElevenLabs n'est plus appelé jusqu'à la fin de la fabrication."""
    t = str(e)
    if "quota_exceeded" in t or "ElevenLabs 401" in t:
        os.environ["ELEVENLABS"] = "0"; return True
    return False


MUSIQUE = [None]                                                           # part du temps avec de la musique de fond (dernier son écouté,
MUSIQUE_MAX = 0.5                                                          # CLAP : ecoute.MUSIQUE_PART ; 11 décembre, idée 5 : TikTok coupe
                                                                           # le son ou retire les vidéos avec de la musique commerciale)


def trop_de_musique(m=None):
    """Son à éviter au tirage (musique de fond presque tout le temps) ; MUSIQUE_MAX réglable, MUSIQUE_EVITEE=0 pour couper."""
    m = MUSIQUE[0] if m is None else m
    if m is None or (os.environ.get("MUSIQUE_EVITEE") or "1") == "0": return False
    try: seuil = float(os.environ.get("MUSIQUE_MAX") or MUSIQUE_MAX)
    except ValueError: seuil = MUSIQUE_MAX
    return m >= seuil


def mal_compris(sk, ressemblance=None, seuil=0.6):
    """Son à écarter au tirage : le robot n'est pas sûr de qui parle. Renvoie la raison, ou "" (22 décembre, idée 8).
    Plans de caméra + voix d'accord (moteur/fil_unique.py) : bon son, MÊME si un seul acteur fait toutes les voix (avant : écarté, et
    une écoute entière perdue). Méthode muette (un seul plan) : il faut des voix bien différentes."""
    f = ((sk or {}).get("doublage") or {}).get("fil") or {}
    if seuil < 1 and os.environ.get("SON_INEXPLOITABLE", "1") != "0":      # (26 décembre 2026 : « chal chal chal… », sept personnes filmées dans la rue)
        l = re.findall(r"[^\W\d_]{3,}", " ".join(str(r.get("t") or "") for r in (sk or {}).get("repliques") or []).lower())
        w = max(set(l), key=l.count) if l else ""
        if l.count(w) >= 10 and l.count(w) > 0.2 * len(l): return f"écoute ratée : « {w} » répété {l.count(w)} fois"
        nb = re.match(r"(\d+) personnes à l'image", str(f.get("muet") or ""))
        if nb and int(nb.group(1)) >= 6: return f"{nb.group(1)} personnes à l'image : impossible de savoir qui parle"
    if f.get("personnes"):
        d = float(f.get("doute") or 0)
        return f"qui parle incertain pendant {d:.0%} de la parole" if d > 0.15 and seuil < 1 else ""
    return f"voix trop proches, ressemblance {ressemblance:.2f}" if ressemblance is not None and ressemblance > seuil and seuil < 1 else ""


def isoler(tmp):
    """Voix seules (sans musique ni bruits) : sert au mouvement des bouches et à la transcription. Repli : le son complet."""
    if not eleven_ok():
        journal("  voix isolées : crédit ElevenLabs épuisé, outil gratuit (Demucs)"); return None, f"{tmp}/mono.wav"
    try:
        r = _multipart("/v1/audio-isolation", {"audio": ("son.wav", open(f"{tmp}/mono.wav", "rb"), "audio/wav")}, {})
        open(f"{tmp}/voix.mp3", "wb").write(r.content)
        v = _vers_mono(f"{tmp}/voix.mp3", f"{tmp}/voix.wav"); journal("  voix isolées (ElevenLabs)"); return v, f"{tmp}/voix.wav"
    except Exception as e:
        if _eleven_echec(e): journal("  voix isolées : crédit ElevenLabs épuisé, outil gratuit (Demucs)")
        else: journal(f"  isolation des voix impossible ({str(e)[:150]}) : son complet utilisé")
        return None, f"{tmp}/mono.wav"

def transcrire(chemin, mono):
    """Mots avec instants et voix : [{"w", "s", "e", "voix"}]. ElevenLabs Scribe (plusieurs voix), sinon Whisper (une voix)."""
    EVENEMENTS.clear()
    try:
        if not eleven_ok(): raise RuntimeError("crédit ElevenLabs épuisé")
        champs = {"model_id": "scribe_v1", "diarize": "true", "timestamps_granularity": "word", "tag_audio_events": "true"}
        r = _multipart("/v1/speech-to-text", {"file": ("son.wav", open(chemin, "rb"), "audio/wav")}, champs).json()
        mots = [{"w": x["text"].strip(), "s": float(x["start"]), "e": float(x["end"]), "voix": x.get("speaker_id") or "speaker_0"}
                for x in r.get("words", []) if x.get("type", "word") == "word" and str(x.get("text", "")).strip()]
        import locuteurs
        if mots and len({m["voix"] for m in mots}) == 1 and locuteurs._echange(locuteurs.morceaux(mots)) >= 3:
            try:                                                           # une seule voix mais un vrai dialogue : on redemande pour 2 voix
                r2 = _multipart("/v1/speech-to-text", {"file": ("son.wav", open(chemin, "rb"), "audio/wav")}, dict(champs, num_speakers="2")).json()
                m2 = [{"w": x["text"].strip(), "s": float(x["start"]), "e": float(x["end"]), "voix": x.get("speaker_id") or "speaker_0"}
                      for x in r2.get("words", []) if x.get("type", "word") == "word" and str(x.get("text", "")).strip()]
                if len({m["voix"] for m in m2}) >= 2: journal("  2e écoute ElevenLabs (2 voix annoncées) : voix proches séparées"); mots, r = m2, r2
            except Exception as e: journal(f"  2e écoute ElevenLabs impossible ({str(e)[:100]})")
        EVENEMENTS[:] = [(float(x["start"]), float(x["end"]), str(x.get("text", "")).strip("() ").lower())       # rires, applaudissements…
                         for x in r.get("words", []) if x.get("type") == "audio_event" and x.get("start") is not None]
        if mots:
            journal(f"  transcription ElevenLabs : {len(mots)} mots, {len({m['voix'] for m in mots})} voix, langue {r.get('language_code')}")
            SOURCE_MOTS[0] = "elevenlabs"; return mots
    except Exception as e:
        if _eleven_echec(e) or not eleven_ok(): journal("  transcription : crédit ElevenLabs épuisé, Whisper gratuit")
        else: journal(f"  transcription ElevenLabs impossible ({str(e)[:150]}) : Whisper")
    SOURCE_MOTS[0] = "whisper"
    import ecoute
    mots = ecoute.groq(chemin)                                             # Groq : Whisper gratuit en quelques secondes (clé GROQ_API_KEY)
    if mots: SOURCE_MOTS[0] = "groq"; return mots
    import voix_banque
    e_ = (voix_banque.ecouter([mono]) or [None])[0] or {}
    mots = [{"w": w, "s": float(s), "e": float(f), "voix": "speaker_0"} for w, s, f in (e_.get("mots") or [])]
    if not mots: mots = whisper_local(mono)                               # ni ElevenLabs ni Modal : Whisper gratuit sur la machine
    if not mots: raise RuntimeError("aucune parole reconnue dans la vidéo")
    return mots

def isolee(chemin, a, b, modele="whisper-large-v3"):
    """Un seul passage du son, transcrit à part par le grand Whisper de Groq (gratuit) ; "" si impossible."""
    import ecoute
    p = os.path.join(tempfile.mkdtemp(), "passage.wav")
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{a:.2f}", "-t", f"{b - a:.2f}", "-i", chemin, "-af", "apad=pad_dur=0.5", "-ac", "1", "-ar", "16000", p], capture_output=True)
    return "" if r.returncode or not os.path.exists(p) else " ".join(m["w"] for m in ecoute.groq(p, modele=modele))

def whisper_local(mono):
    """Repli 100 % gratuit : Whisper (faster-whisper, modèle « large-v3-turbo » : bien moins de fautes que « small », ponctuation
    juste) tourne directement sur la machine GitHub, sans crédit (modèle gardé en cache par le workflow)."""
    try:
        from faster_whisper import WhisperModel
        from scipy.signal import resample_poly
        a = resample_poly(np.asarray(mono, np.float32), 320, 441).astype(np.float32)   # 22 050 Hz -> 16 000 Hz
        seg, _ = WhisperModel(os.environ.get("WHISPER_LOCAL", "large-v3-turbo"), device="cpu", compute_type="int8").transcribe(
            a, language="fr", word_timestamps=True, vad_filter=True)
        mots = [{"w": w.word.strip(), "s": float(w.start), "e": float(w.end), "voix": "speaker_0"} for x in seg for w in (x.words or []) if w.word.strip()]
        journal(f"  transcription gratuite (Whisper sur la machine) : {len(mots)} mots"); return mots
    except Exception as e:
        journal(f"  Whisper gratuit indisponible ({str(e)[:150]})"); return []

def separer_voix(mots, sig):
    """Sans ElevenLabs (une seule voix reconnue) : on sépare les personnes d'après la hauteur de la voix, phrase par phrase
    (voix grave / voix aiguë), pour que chaque personnage ne dise que ses propres répliques. Gratuit."""
    if len({m["voix"] for m in mots}) > 1: return mots
    segs = []                                                              # morceaux fins : coupés à chaque petite pause ou fin de phrase
    for m in mots:
        if not segs or m["s"] - segs[-1]["mots"][-1]["e"] > 0.3 or re.search(r"[.!?…]$", segs[-1]["mots"][-1]["w"]): segs.append({"mots": [m]})
        else: segs[-1]["mots"].append(m)
    for s in segs: s["deb"], s["fin"] = s["mots"][0]["s"], s["mots"][-1]["e"]
    hz = []
    for s in segs:
        h = hauteurs(sig, [dict(s, voix="x")]).get("x"); hz.append(math.log(h) if h else None)
    v = [x for x in hz if x is not None]
    if len(v) < 2 or max(v) - min(v) < math.log(1.3): return mots         # une seule personne (ou voix trop proches)
    c = [min(v), max(v)]
    for _ in range(12):                                                    # deux groupes : voix grave, voix aiguë
        g = [[x for x in v if abs(x - c[0]) <= abs(x - c[1])], [x for x in v if abs(x - c[0]) > abs(x - c[1])]]
        c = [sum(g[k]) / len(g[k]) if g[k] else c[k] for k in (0, 1)]
    if c[1] - c[0] < math.log(1.25): return mots
    for s, x in zip(segs, hz):
        voix = "speaker_0" if x is None or abs(x - c[0]) <= abs(x - c[1]) else "speaker_1"
        for m in s["mots"]: m["voix"] = voix
    journal(f"  voix séparées par la hauteur (gratuit) : {round(math.exp(c[0]))} Hz et {round(math.exp(c[1]))} Hz")
    return mots

EVENEMENTS = []                                                            # événements sonores repérés par Scribe : (début, fin, nom)
SOURCE_MOTS = [""]                                                         # qui a transcrit : elevenlabs (mots déjà précis) ou whisper

def segments(mots):
    """Répliques : mots consécutifs d'une même voix, coupés aux longs silences et aux fins de phrase quand la réplique s'allonge."""
    out = []
    for m in mots:
        c = out[-1] if out else None
        nouvelle = (c is None or m["voix"] != c["voix"] or m["s"] - c["mots"][-1]["e"] > 0.9
                    or (len(c["mots"]) >= 10 and re.search(r"[.!?…]$", c["mots"][-1]["w"])) or len(c["mots"]) >= 28
                    or c["mots"][-1]["w"].endswith("?"))                   # après une question : nouvelle réplique (souvent l'autre répond)
        if nouvelle: out.append({"voix": m["voix"], "mots": [m]})
        else: c["mots"].append(m)
    for s in out:
        s["t"] = re.sub(r"\s+([,.!?…])", r"\1", " ".join(m["w"] for m in s["mots"])).strip()
        s["deb"], s["fin"] = min(m["s"] for m in s["mots"]), max(m["e"] for m in s["mots"])   # un mot recalé peut déborder de son voisin
    return out

def voix_sure(seg, seuil=0.5):
    """La voix de cette réplique est-elle reconnue avec certitude (empreinte vocale mot par mot, locuteurs.affiner) ?"""
    v = [x["sure"] for x in seg.get("mots", []) if x.get("sure") is not None]
    return bool(v) and sum(v) / len(v) >= seuil

RELIRE = """Voici la transcription d'un dialogue entre DEUX personnes (sketch TikTok), découpée en phrases numérotées. Les deux voix se
ressemblent trop : le son ne dit pas qui parle. Pour CHAQUE phrase, dis qui la prononce : "A" ou "B" (A = la personne qui dit la
phrase 0). Raisonne sur le fil du dialogue, comme un scénariste :
- une question appelle presque toujours la réponse de l'AUTRE ; « oui », « non », « bah », « mais », « voilà », « ok » en début de
  phrase répondent souvent à l'autre ;
- une phrase qui reprend les mots de l'autre (« Comme un homme ? ») est la réaction de l'autre ;
- qui s'adresse à qui : « papa », « maman » sont dits par l'enfant, « fiston », « ma fille » par le parent ; « vous » / « nous » ;
- chacun garde son point de vue du début à la fin (celui qui défend une idée continue de la défendre, celui qui ne comprend pas
  continue de poser des questions) ;
- une même personne peut dire plusieurs phrases de suite (phrase coupée, « et… », « donc… », tirade) ; une phrase qui commence
  par une minuscule est la suite de la phrase d'avant (même personne).
Dis aussi en quelques mots qui est A et qui est B (ex. « A : le père, B : le fils »), et combien de personnes parlent vraiment
("nombre" : 1 si c'est un monologue, une seule personne du début à la fin ; sinon 2).

{lignes}
"""

def relire_dialogue(mots, une_voix=False):
    """Contrôle « questions-réponses » par l'IA (Gemini d'abord, gratuit) quand les voix se ressemblent trop : elle lit le dialogue
    PHRASE PAR PHRASE (phrases de locuteurs.phrases) et dit qui dit chaque phrase. Renvoie une liste 0/1 (0 = A), ou None."""
    import ecrire, locuteurs, reseau
    if os.environ.get("RELIRE_DIALOGUE", "1") == "0" or not reseau.ia_disponible(): return None
    if __import__("fil_unique").ETAT["suffit"]: return None                # (22 décembre : plans + voix suffisent, quota des IA gardé)
    ph = locuteurs.phrases(mots)
    if len(ph) < 3: return None
    txt = [re.sub(r"\s+([,.!?…'’-])", r"\1", " ".join(mots[i]["w"] for i in p)) for p in ph]   # « j 'ai » -> « j'ai »
    lignes = "\n".join(f"{k}. {t}" for k, t in enumerate(txt))
    outil = {"name": "dialogue", "description": "Qui dit chaque phrase du dialogue.",
             "input_schema": ecrire._schema({"personnes": {"type": "string"}, "nombre": {"type": "integer"},
                                             "phrases": {"type": "array", "items": ecrire._schema({"n": {"type": "integer"}, "qui": {"type": "string", "enum": ["A", "B"]}}, ["n", "qui"])}},
                                            ["phrases"])}
    def lecture(client):
        """Une IA lit le dialogue : (liste 0/1/None par phrase, monologue ?, qui est qui) ou None."""
        try: r = ecrire._appel(client, None, [{"role": "user", "content": RELIRE.format(lignes=lignes)}], outil, max_tokens=4000)
        except Exception as e:
            journal(f"  relecture du dialogue par l'IA impossible ({str(e)[:120]})"); return None
        ia = [None] * len(ph)
        for x in ecrire._liste(r.get("phrases")):
            try:
                n = int(x.get("n"))
                if 0 <= n < len(ph) and x.get("qui") in ("A", "B"): ia[n] = 0 if x["qui"] == "A" else 1
            except (AttributeError, TypeError, ValueError): pass
        if sum(x is not None for x in ia) < len(ph) / 2: return None
        try: seul = int(r.get("nombre") or 2) == 1
        except (TypeError, ValueError): seul = False
        return ia, seul, str(r.get("personnes") or "")[:80]
    c1 = reseau.claude(raisonner=True); l1 = lecture(c1)
    if not l1: return None
    ia, seul, qui = l1
    if une_voix and (seul or len({x for x in ia if x is not None}) < 2):   # une seule voix ET l'IA lit un monologue : on n'invente personne
        journal("  relecture du dialogue par l'IA : une seule personne parle"); return None
    l2 = None                                                              # 2e avis : une AUTRE IA, sans voir la 1re réponse
    if os.environ.get("DEUX_AVIS", "1") != "0" and getattr(c1.messages, "dernier", None):
        try:
            c2 = reseau.claude(raisonner=True, exclure={c1.messages.dernier})
            if reseau.ordre_ia(False, True) and [f for f in reseau.ordre_ia(False, True) if f != c1.messages.dernier]: l2 = lecture(c2)
        except Exception as e: journal(f"  2e avis impossible ({str(e)[:100]})")
    if l2:
        ia2 = locuteurs._aligner(ia, l2[0])                                # mêmes lettres A / B pour les deux IA
        accord = [a for a, b in zip(ia, ia2) if a is not None and b is not None]
        d_ = sum(1 for a, b in zip(ia, ia2) if a is not None and b is not None and a != b)
        ia = [a if (b is None or a == b) else None for a, b in zip(ia, ia2)]   # désaccord : ni l'une ni l'autre, le son et l'image tranchent
        journal(f"  deux IA ont relu le dialogue ({c1.messages.dernier} et {c2.messages.dernier}) : d'accord sur {len(accord) - d_}/{len(accord)} phrases")
    journal(f"  relecture du dialogue par l'IA : {sum(x is not None for x in ia)}/{len(ph)} phrases ({qui})")
    return ia

def hauteurs(voix_sig, segs):
    """Hauteur moyenne (Hz) de chaque voix : aide Claude à choisir qui joue qui (voix grave / aiguë)."""
    res = {}
    for v in {s["voix"] for s in segs}:
        f0, n = [], 1024
        for s in segs:
            if s["voix"] != v: continue
            a = voix_sig[int(s["deb"] * SR):int(s["fin"] * SR)]
            for i in range(0, len(a) - n, n):
                x = a[i:i + n] - a[i:i + n].mean()
                if np.abs(x).max() < 0.05: continue
                c = np.correlate(x, x, "full")[n - 1:]; lo, hi = SR // 400, SR // 70; k = lo + int(np.argmax(c[lo:hi]))
                if c[k] > 0.4 * c[0]: f0.append(SR / k)
        res[v] = round(float(np.median(f0))) if len(f0) >= 5 else None
    return res

CONSIGNE = """Voici la transcription de la bande son d'une vidéo TikTok (qui parle, quand, quoi). Nos personnages vont la « jouer » en play-back dans
un dessin animé : on ne change AUCUN mot ni AUCUN minutage, tu reconstitues seulement la scène autour du son.
Nos personnages (rôles) : presentateur, invite et envoyee, joués à chaque vidéo par des adultes différents (casting libre) dessinés
dans le style « toons » ; tout l'univers (lieu, tenues, plans, émotions, rythme) se construit autour de ce son : paroles, intonations,
émotions et ambiance.
Une voix qui commente sans être dans la scène peut être la voix off (narrateur : non dessinée).
Voix repérées (hauteur moyenne : moins de 165 Hz ≈ voix d'homme, plus de 165 Hz ≈ voix de femme ou d'enfant) :
{voix}
Transcription (n° de réplique, voix, début–fin en secondes, texte) :
{lignes}
Avec l'outil doublage :
- "casting" : pour CHAQUE voix ci-dessus, le personnage qui la joue : presentateur (= Jojo), invite (= Kévin), envoyee (= Lila) ou narrateur.
- "roles" (IMPORTANT quand deux voix se ressemblent ou qu'une même personne fait plusieurs voix) : la reconnaissance a pu donner la
  MÊME voix à deux personnages. Relis le dialogue (qui pose la question, qui répond, qui dit « papa », qui dit « fiston »…) et donne pour
  chaque réplique le rôle qui la dit vraiment : [{{"replique": n, "role": …}}] — seulement pour les répliques à corriger.
  Les répliques marquées « voix sûre » ont été reconnues à l'empreinte vocale : ne les change jamais.
  Voix de femme → Lila ; deux voix différentes → deux personnages différents ; au plus 3 personnages dessinés.
- "contexte" : en 1 ou 2 phrases, la situation que tu reconstitues (qui, où, ce qui se passe), d'après ce qui est dit et le ton ;
- "texte" : pour chaque réplique (même ordre, même nombre), le texte avec SEULEMENT les mots mal entendus par la reconnaissance
  vocale corrigés (mots inventés, argot, noms, liaisons : « mille ballons rien » → « mille balles ou rien »), sans reformuler ni
  résumer, ponctuation juste ; recopie la réplique telle quelle si elle est correcte ;
- "d" : pour chaque réplique (même ordre, même nombre), l'émotion juste en indication anglaise entre crochets suivie du texte (« [annoyed] … ») ;
- "decoupage" : 1 à 4 scènes (indices des répliques, toutes couvertes, dans l'ordre ; "decor" EN ANGLAIS sans personnage : lieu précis + 2 ou 3 objets,
  cohérent avec ce qui est dit ; "titre" = carton court seulement si la scène change de moment ou de lieu) ;
- "sujet" (30 caractères max), "titre_accroche" (« POV : … » ou « Quand … », 30 caractères et 6 mots au plus : l'enjeu de la scène,
  lu en une seconde), "legende" (1 phrase en français, comprise dans TOUS les pays francophones : Belgique, Suisse, Québec, Afrique ;
  pas de référence seulement française : émission, marque, administration, ville),
  "question" (pour les commentaires, sur un détail précis de l'histoire), "commentaire" (une AUTRE question courte, à épingler en 1er commentaire : un choix à faire
  propre à CETTE histoire, qui en cite un détail, jamais « Vous auriez fait quoi ? » ; avec un emoji), "hashtags" (4 à 6, sans #, ceux que tapent les francophones
  du monde entier : jamais #france, #paris, #tiktokfrance ni #fyp / #pourtoi) ;
{studio}"""

IMAGES = """

IMAGES CI-DESSUS : des images clés de la vidéo TikTok d'origine (dans l'ordre). Reconstruis notre scène À SON IMAGE, en la traduisant
dans notre dessin animé et dans nos listes : le lieu exact, le décor du premier plan à l'arrière-plan ("decor" en anglais, avec les objets
qu'on y voit), les objets tenus ("studio" → "objets" = [{{"replique", "objet"}}] pris dans la liste des objets ci-dessous), la tenue de
chaque personne (forme, couleur, motif, accessoires) et sa coiffure ("cheveux" parmi {coiffures} ; "c_cheveux" = couleur), son couvre-chef ("chapeau"), sa barbe, leurs mimiques et gestes (visage, bouche, yeux, bras, mains, jambes, pieds) pour le "jeu" de CHAQUE réplique (émotion, geste, intensité : exagère-les un peu, style toons) et les "plans" (geste, réaction),
la lumière et l'heure, et le rythme du montage d'origine ("cadence"). OBLIGATOIRE : "studio" → "decors_vus" = {{rôle: décor EN ANGLAIS tel qu'on
le voit DERRIÈRE cette personne dans la vidéo d'origine (lieu précis + 5 à 8 objets précis avec leur couleur + lumière, 40 mots au plus)}}. La personne la plus présente à l'image joue la voix la plus présente.
Recrée TOUT ce que montre la vidéo, à notre sauce : chaque personne avec son âge, son genre, sa taille et son allure ("personnages"),
les lieux (si les personnes ne sont pas au même endroit, "lieux_separes" : un décor pour chacune), les personnes muettes qu'on voit ou
dont on parle ("figurants"), et la suite des plans de la vidéo d'origine (serré / large, sur qui, avec quel geste) dans "decoupe"
et "plans", aux mêmes moments que ses coupes ({coupes}).
Objets possibles : telephone, billet, portefeuille, micro, verre, cafe, livre, cles, carte, facture, bouteille, haltere, seringue, parapluie,
telecommande, fleur, cadeau, pizza, croissant, tablette, lettre, journal, stylo, valise.
Mesures faites par le robot sur la vidéo : {mesures}
{banque}"""

def consigne(voix, lignes):
    import studio, decor_dessin as DD, marionnette as M, humain as H
    L = lambda xs: ", ".join(xs)
    return CONSIGNE.format(voix=voix, lignes=lignes, studio=studio.consigne_studio())

def _outil():
    import ecrire
    return {"name": "doublage", "description": "Mise en scène d'une bande son imposée.",
            "input_schema": ecrire._schema({
                "casting": {"type": "array", "items": ecrire._schema({"voix": {"type": "string"}, "role": {"type": "string", "enum": list(ROLES)}}, ["voix", "role"])},
                "roles": {"type": "array", "items": ecrire._schema({"replique": {"type": "integer"}, "role": {"type": "string", "enum": list(ROLES)}}, ["replique", "role"])},
                "contexte": {"type": "string"}, "d": {"type": "array", "items": {"type": "string"}},
                "texte": {"type": "array", "items": {"type": "string"}},
                "decoupage": {"type": "array", "items": ecrire._schema({"repliques": {"type": "array", "items": {"type": "integer"}},
                                                                       "decor": {"type": "string"}, "titre": {"type": "string"}}, ["repliques"])},
                "sujet": {"type": "string"}, "titre_accroche": {"type": "string"}, "legende": {"type": "string"}, "question": {"type": "string"},
                "commentaire": {"type": "string"}, "hashtags": {"type": "array", "items": {"type": "string"}},
                "studio": {"type": "object", "properties": {
                    "moment": {"type": "string"}, "lieux": {"type": "array", "items": {"type": "string"}},
                    "costumes": {"type": "object"}, "metiers": {"type": "object"}, "personnages": {"type": "object"}, "gags": {"type": "array", "items": {"type": "string"}},
                    "cadence": {"type": "string", "enum": ["rapide", "normal", "pose"]},
                    "ambiances": {"type": "array", "items": {"type": "string"}},
                    "plans": {"type": "array", "items": ecrire._schema({"replique": {"type": "integer"}, "plan": {"type": "string"}, "mouvement": {"type": "string"},
                                                                         "geste": {"type": "string"}, "reaction": {"type": "string"}}, ["replique"])},
                    "objets": {"type": "array", "items": ecrire._schema({"replique": {"type": "integer"}, "objet": {"type": "string"}}, ["replique", "objet"])}}}},
                ["casting", "d", "decoupage"])}

HOMME_DIT = r"\b(fiston|mon fils|mon gar[çc]on|fr[ée]rot|mon fr[èe]re|mec|mon pote|monsieur|papa|mon ch[ée]ri|mon grand)\b"
FEMME_DIT = r"\b(ma fille|ma puce|madame|maman|ma ch[ée]rie|ma belle|ma s[œo]eur|ma grande|ma copine)\b"
HOMME_SOI = r"\bje suis (s[ûu]r|content|pr[êe]t|d[ée]sol[ée]|fatigu[ée]|perdu|mort|grand|petit)\b(?!e)"
FEMME_SOI = r"\bje suis (s[ûu]re|contente|pr[êe]te|d[ée]sol[ée]e|fatigu[ée]e|perdue|morte|grande|petite)\b"

def genre_des_voix(segs, hz):
    """Homme ou femme pour chaque voix, sans Claude : d'abord les MOTS (comment les autres l'appellent : « fiston », « papa, »,
    « ma puce »… ; comment elle parle d'elle : « je suis sûre ») puis la hauteur (voix nettement aiguë = femme)."""
    voix = list(dict.fromkeys(s["voix"] for s in segs)); out = {}
    for v in voix:
        a_lui = " ".join(s["t"] for s in segs if s["voix"] != v).lower() if len(voix) == 2 else ""   # à deux : on s'adresse à l'autre
        lui = " ".join(s["t"] for s in segs if s["voix"] == v).lower()
        h_ = len(re.findall(HOMME_DIT, a_lui)) + len(re.findall(HOMME_SOI, lui)); f_ = len(re.findall(FEMME_DIT, a_lui)) + len(re.findall(FEMME_SOI, lui))
        if h_ != f_: out[v] = "h" if h_ > f_ else "f"
        else: out[v] = "f" if (hz.get(v) or 0) > 190 else "h"                 # 165-190 Hz : souvent un homme (ado, voix qui monte)
    return out

def _casting_defaut(segs, hz):
    """Sans Claude : la voix de femme -> Lila, les autres -> Jojo puis Kévin (par ordre d'apparition)."""
    ordre = list(dict.fromkeys(s["voix"] for s in segs)); res, hommes = {}, ["presentateur", "invite"]; g = genre_des_voix(segs, hz)
    for v in ordre:
        if g.get(v) == "f" and "envoyee" not in res.values(): res[v] = "envoyee"
        else: res[v] = next((r for r in hommes if r not in res.values()), "presentateur")
    return res

def texte_ia(x):
    """Une ligne de texte rendue par l'IA : l'IA gratuite renvoie parfois {"texte": "…"} au lieu du texte (vidéo du 11 novembre :
    sous-titres « {'texte': 'Avec toi.'} »)."""
    if isinstance(x, dict): x = next((x[k] for k in ("texte", "t", "text", "phrase", "replique") if isinstance(x.get(k), str)), "")
    elif isinstance(x, list): x = " ".join(map(str, x))
    x = str(x)
    m = re.fullmatch(r"\s*\{\s*['\"](?:texte|t|text)['\"]\s*:\s*['\"](.*)['\"]\s*\}\s*", x, re.S)
    return m.group(1) if m else x


def corriger_textes(segs, textes):
    """Texte de chaque réplique corrigé par l'IA (mots mal entendus par la reconnaissance vocale), accepté seulement s'il reste très
    proche de ce qui a été entendu (pas de réécriture) ; quand le nombre de mots est le même, les mots minutés (bouches) suivent."""
    import difflib, ecrire
    out = []; ecrit = __import__("ocr").ETAT["accord"] > 0
    for k, s in enumerate(segs):
        t = textes[k].strip() if k < len(textes) and isinstance(textes[k], str) else ""
        a, b = " ".join(ecrire._mots_bruts(s["t"])), " ".join(ecrire._mots_bruts(t))
        proche = 0.9 if ecrit else 0.6                                     # (texte écrit par le créateur : l'IA n'y corrige que l'orthographe)
        if not t or not b or abs(len(a.split()) - len(b.split())) > (1 if ecrit else 3) or difflib.SequenceMatcher(None, a, b).ratio() < proche: out.append(s["t"]); continue
        if t != s["t"]:
            mots_t = t.split()
            if len(mots_t) == len(s["mots"]):
                for m_, w in zip(s["mots"], mots_t): m_["w"] = w
        out.append(t)
    n = sum(1 for o, s in zip(out, segs) if o != s["t"])
    if n: journal(f"  sous-titres : {n} réplique(s) corrigée(s) (mots mal entendus par la reconnaissance vocale)")
    return out

def casting_unique(casting, segs, hz):
    """Deux voix différentes = deux personnages différents : si l'IA donne la même personne à deux voix, la voix qui parle le moins
    reçoit un personnage libre (du bon genre si possible). Sinon un personnage parlerait tantôt avec une voix d'homme, tantôt de femme."""
    g = genre_des_voix(segs, hz); res = dict(casting)
    poids = {v: sum(len(s["mots"]) for s in segs if s["voix"] == v) for v in res}
    rang = lambda v: ((g.get(v) == "f") == (res[v] == "envoyee"), poids[v])   # garde le rôle : la voix du bon genre, puis la plus bavarde
    for v in sorted(res, key=rang, reverse=True):
        autres = [w for w in res if w != v and res[w] == res[v] and rang(w) >= rang(v)]
        if res[v] == "narrateur" or not autres: continue
        pris = set(res.values())
        libres = [r for r in (("envoyee", "presentateur", "invite") if g.get(v) == "f" else ("presentateur", "invite", "envoyee")) if r not in pris]
        if libres:
            journal(f"  {v} et {autres[0]} jouaient tous deux {NOMS[res[v]]} : {v} → {NOMS[libres[0]]} (deux voix = deux personnages)")
            res[v] = libres[0]
    return res

def scinder_voix_dominante(mots, part=0.7):
    """Deux voix trouvées, mais l'une dit plus de 70 % du texte : souvent DEUX personnes jouées par la même voix (« Fierté familiale » :
    les deux copains ont la même voix, seuls les vieux qu'on montre ont une voix aiguë). L'IA relit les phrases de la voix dominante ;
    si c'est un vrai dialogue (pas un monologue), elles sont réparties entre deux personnes, la petite voix devient une 3e personne."""
    import locuteurs
    from collections import Counter
    n = Counter(m["voix"] for m in mots)
    if len(n) != 2 or len(mots) < 30: return mots
    dom, nb = n.most_common(1)[0]
    if nb < part * len(mots): return mots
    sous = [m for m in mots if m["voix"] == dom]
    ia = relire_dialogue(sous, une_voix=True)
    if not ia: return mots
    petite = next(v for v in n if v != dom)
    for m in mots:
        if m["voix"] == petite: m["voix"] = "speaker_x"
    for m in sous: m["voix"] = "speaker_0"
    locuteurs.fil_dialogue(sous, ia)                                       # (modifie les mots de la voix dominante sur place)
    if len({m["voix"] for m in sous}) < 2:                                 # finalement une seule personne : on remet comme avant
        for m in mots: m["voix"] = dom if m["voix"] != "speaker_x" else petite
        return mots
    for m in mots:
        if m["voix"] == "speaker_x": m["voix"] = "speaker_2"
    journal("  voix dominante partagée entre deux personnes (même voix, dialogue) ; l'autre voix devient une 3e personne")
    return mots

def lieu_vu(cles, texte):
    """Lieu de la scène quand la mise en scène de l'IA a échoué : une petite question à l'IA (2 images de l'original + le début du
    texte, réponse = un lieu du catalogue), sinon les mots du dialogue (au moins 2 indices), sinon None (le studio garde son choix)."""
    import decor_dessin as DD
    try:                                                                   # Gemini a déjà regardé la vidéo entière
        l_ = str(__import__("video_ia").DERNIER.get("lieu") or "").strip().lower()
        if l_ in DD.LIEUX: journal(f"  lieu vu par Gemini dans la vidéo entière : {l_}"); return l_
    except Exception as _e: __import__("pannes").avale(_e)
    if cles and os.environ.get("LIEU_VU", "1") != "0":
        try:
            if not __import__("reseau").ia_disponible(): raise RuntimeError("aucune IA")
            q = ("Ces images viennent d'une vidéo TikTok animée. Dans quel lieu se passe la scène ? Réponds UNIQUEMENT en JSON "
                 '{"lieu": "..."} avec un seul mot de cette liste : ' + ", ".join(DD.LIEUX) + ". Début du dialogue : " + texte[:400])
            contenu = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": base64.b64encode(j).decode()}}
                       for j in cles[:2]] + [{"type": "text", "text": q}]
            r = __import__("reseau").claude().messages.create(model=os.environ.get("MODELE_CLAUDE") or "claude-opus-5-5", max_tokens=200,
                                                               messages=[{"role": "user", "content": contenu}])
            brut = "".join(getattr(b, "text", "") or "" for b in r.content if getattr(b, "type", "") == "text").lower()
            l_ = next((l for l in sorted(DD.LIEUX, key=len, reverse=True) if re.search(r"\b" + l + r"\b", brut)), None)
            if l_:
                journal(f"  lieu regardé sur l'image de l'original : {l_}"); return l_
        except Exception as e: journal(f"  lieu sur l'image impossible ({str(e)[:100]})")
    l_ = DD.lieu_de(texte, "")
    if l_ and DD.scores_lieux(texte)[0][l_] >= 2:                         # un seul mot (« boulot ») ne suffit pas à poser le lieu
        journal(f"  lieu deviné d'après les mots : {l_}"); return l_
    return None


TIRAGE = [False]         # tirage au hasard (réserve, série) : un son à musique de fond est écarté AVANT la longue écoute


class SonEcarte(ValueError):
    """Son écarté au tirage avant l'écoute complète (raison : « musique »)."""


def preparer(url):
    import ecrire
    __import__("video_ia").DERNIER.clear()                                 # (aucune analyse d'une autre vidéo ne doit rester)
    tmp = tempfile.mkdtemp()
    journal(f"Vidéo depuis TikTok : {url}")
    info, piste, mono = telecharger(url, tmp)
    auteur = info.get("uploader") or info.get("uploader_id") or info.get("channel") or ""
    lien = info.get("webpage_url") or url.strip()
    duree = len(mono) / SR
    journal(f"  son récupéré : {duree:.1f} s, compte d'origine @{auteur}")
    if TIRAGE[0]:                                                          # (22 décembre : 21 écoutes sur 29 jetées à la fin, 8 min chacune)
        ec_ = __import__("ecoute"); ec_.MUSIQUE_PART[0] = None; ec_.bruits(mono)
        if ec_.MUSIQUE_PART[0] is not None and trop_de_musique(ec_.MUSIQUE_PART[0]):
            raise SonEcarte(f"musique de fond {ec_.MUSIQUE_PART[0]:.0%} du temps (risque de son coupé par TikTok)")
    voix_sig, chemin_voix = isoler(tmp)
    import ecoute
    if voix_sig is None:                                                   # plus de crédit ElevenLabs : Demucs, gratuit sur la machine
        v_, c_ = ecoute.demucs(tmp)
        if v_ is not None: voix_sig, chemin_voix = v_, c_
    MUSIQUE[0] = None
    debut = 0.0
    if voix_sig is not None and os.environ.get("DEBUT_COURT", "1") != "0":  # silence du début : on scrolle avant la 1re parole
        t_ = debut_parole(voix_sig)
        if t_ > DEBUT_MAX:                                                 # (rétention, 21 novembre : 1re parole dans la 1re demi-seconde)
            try:
                debut = round(t_ - 0.2, 3)
                piste, mono, v2 = couper_debut(tmp, info, debut, chemin_voix if chemin_voix != f"{tmp}/mono.wav" else None)
                voix_sig = v2 if v2 is not None else mono; duree = len(mono) / SR
                journal(f"  silence du début retiré : {debut:.2f} s (la 1re parole arrivait à {t_:.1f} s)")
            except Exception as e: journal(f"  silence du début gardé ({str(e)[:100]})"); debut = 0.0
    import equipe
    B = equipe.Bulletin()                                                  # l'équipe : chaque poste contrôlé avant le suivant
    mots = equipe.inge_son(transcrire(chemin_voix, mono), B)
    try:                                                                   # mots écrits là où personne ne parle (Silero VAD, idée 3)
        z_ = ecoute.parole(voix_sig if voix_sig is not None else mono, SR)
        if z_:
            mots, n_ = ecoute.mots_sans_voix(mots, z_)
            B.note("ingé son", "pas de mots là où personne ne parle (Silero)", True, f"{n_} mot(s) inventé(s) retiré(s) (corrigé)" if n_ else "")
    except Exception as e: journal(f"  contrôle Silero impossible ({str(e)[:100]})")
    extra = attente_premier_mot(mots) if os.environ.get("DEBUT_COURT", "1") != "0" else 0.0
    if extra > 0:                                                          # 2e coupe : un bruit (souffle, musique) avait été pris pour
        try:                                                               # de la voix, la 1re parole arrivait encore à 5 s (notes du jury)
            piste, mono, v2 = couper_debut(tmp, info, extra, chemin_voix if chemin_voix != f"{tmp}/mono.wav" else None)
            if v2 is not None: voix_sig = v2
            elif chemin_voix == f"{tmp}/mono.wav": voix_sig = None
            duree = len(mono) / SR; debut = round(debut + extra, 3)
            mots = [dict(m, s=round(float(m["s"]) - extra, 3), e=round(float(m["e"]) - extra, 3)) for m in mots]
            journal(f"  début coupé au premier mot : {extra:.2f} s de plus (1re parole à {float(mots[0]['s']):.2f} s)")
        except Exception as e: journal(f"  début gardé ({str(e)[:100]})")
    coupes = []
    if os.environ.get("SILENCES_COURTS", "1") != "0" and mots:              # longs blancs de l'original raccourcis (idée 4)
        try:
            z_ = ecoute.parole(voix_sig if voix_sig is not None else mono, SR)
            coupes = silences_a_couper(mots, z_, voix_sig)
            if coupes:
                piste, mono, v2 = couper_silences(tmp, info, coupes, chemin_voix if chemin_voix != f"{tmp}/mono.wav" else None)
                voix_sig = v2 if v2 is not None else (mono if chemin_voix == f"{tmp}/mono.wav" else voix_sig)
                duree = len(mono) / SR
                mots = [dict(m, s=round(decaler(float(m["s"]), coupes), 3), e=round(decaler(float(m["e"]), coupes), 3)) for m in mots]
                journal(f"  {len(coupes)} long(s) silence(s) raccourci(s) : {sum(b - a for a, b in coupes):.1f} s de moins")
        except Exception as e: journal(f"  silences gardés ({str(e)[:120]})"); coupes = []
    visuel, cles = {}, []
    try:                                                                   # l'image de la vidéo : cadrages, personnes, habits, couleurs, lumière
        import analyse_video
        __import__("ocr").d_avance(info.get("_fichier") or "")             # textes à l'écran lus en parallèle du reste (25 décembre, point 24)
        visuel, cles = analyse_video.analyser(info.get("_fichier") or "")
        journal("  image de la vidéo : " + analyse_video.texte(visuel))
    except Exception as e: journal(f"  analyse de l'image impossible ({str(e)[:150]}) : mise en scène d'après le son seul")
    sig = voix_sig if voix_sig is not None and len(voix_sig) >= len(mono) * 0.9 else mono
    if SOURCE_MOTS[0] != "elevenlabs":                                    # 2e transcription par un autre outil, comparée mot à mot
        try:
            libre = __import__("ecoute_libre").mots(sig, SR, journal)      # une écoute d'une autre famille, gratuite et sans clé (26 décembre)
            if libre and not __import__("ecoute_libre").fiable(libre, mots): journal("  écoute Cohere trop différente : pas utilisée"); libre = []
            autre = whisper_local(mono) if SOURCE_MOTS[0] == "groq" else (ecoute.groq(chemin_voix) or libre)
            tierce = []
            def troisieme():
                if not tierce: tierce.append(ecoute.groq(chemin_voix, modele="whisper-large-v3") or (libre if autre is not libre else []))
                return tierce[0]
            entendre = lambda ps: __import__("video_ia").ecouter(chemin_voix, ps)
            if autre:
                brut = [dict(m) for m in mots]
                mots = equipe.deux_transcriptions(mots, autre, B, troisieme=troisieme, ecouter=entendre)
                mots = __import__("mots_justes").corriger(mots, [brut, autre, troisieme()], B, entendre, journal, isoler=lambda a, b: isolee(chemin_voix, a, b),
                                                                dico=__import__("orthographe").mots_inconnus, temoins=[libre])   # même faute dans deux écoutes (23 décembre)
        except Exception as e: journal(f"  2e transcription impossible ({str(e)[:120]})")
        mots = ecoute.aligner(mots, sig)                                   # chaque mot recalé sur la voix (lèvres, sous-titres)
        __import__("locuteurs").fins_de_phrase(mots)                       # points oubliés par Whisper (« …rouge Mais pourquoi… »)
    lignes_ocr = []                                                        # sous-titres écrits par le créateur (idée 21) : mots relus
    try:
        import ocr
        lignes_ocr = ocr.recuperer(info.get("_fichier") or "")
        ocr.ETAT["accord"] = 0.0
        if lignes_ocr: mots = ocr.questions_ecrites(ocr.corriger_mots(ocr.ecrit_fait_foi(mots, lignes_ocr, B, journal), lignes_ocr, B), lignes_ocr, journal)   # le texte écrit fait foi (22 déc.)
    except Exception as e: journal(f"  sous-titres de l'original illisibles ({str(e)[:120]})")
    try: mots = __import__("relecture").questions(__import__("relecture").coller(mots))   # mots recollés, « Êtes-vous prêt ? » (26 décembre)
    except Exception as _e: __import__("pannes").avale(_e)
    ecoute.MUSIQUE_PART[0] = None
    b_ = ecoute.bruits(mono)                                               # rires, cris, sirène, aboiement… entendus dans l'original
    if not EVENEMENTS: EVENEMENTS[:] = b_                                  # (+ musique de fond mesurée à chaque fois : 11 décembre)
    MUSIQUE[0] = ecoute.MUSIQUE_PART[0]
    try:                                                                   # pyannote (si la clé Hugging Face gratuite est réglée) :
        import locuteurs                                                   # meilleure séparation des voix que la transcription gratuite
        __import__("fil_unique").ETAT["suffit"] = False
        if len({m["voix"] for m in mots}) == 1:                            # NeMo (Modal) d'abord, puis pyannote
            seul_ = __import__("fil_unique").regarder(info.get("_fichier") or "")
            if seul_: journal("  assez de plans de caméra : témoins lents et payants pas consultés (FIL_SEUL=0 pour les remettre)")
            p_ = locuteurs.pyannote(mots, sig) if seul_ else (ecoute.nemo(mots, sig) or locuteurs.pyannote(mots, sig))   # (Modal économisé)
            if p_: mots = p_
    except Exception as e: journal(f"  pyannote impossible ({str(e)[:120]})")
    try:                                                                   # voix proches confondues : on les re-sépare par leur empreinte
        import locuteurs; mots = locuteurs.rediariser(mots, sig)
    except Exception as e: journal(f"  re-séparation des voix impossible ({str(e)[:120]})")
    mots = separer_voix(mots, sig)                                         # dernier recours : la hauteur (voix grave / aiguë)
    try:                                                                   # qui parle, mot par mot (la voix ne saute plus d'un perso à l'autre)
        import locuteurs; mots = locuteurs.affiner(mots, sig)
    except Exception as e: journal(f"  vérification mot par mot impossible ({str(e)[:120]})")
    try:                                                                   # casting voix : le son, le texte et l'image votent
        mots = equipe.casting_voix(mots, info.get("_fichier") or "", B, relire_dialogue, scinder_voix_dominante,
                                   nb_ecran=(visuel or {}).get("nb_personnes"))
    except Exception as e: journal(f"  contrôle du casting des voix impossible ({str(e)[:120]})")
    try:                                                                   # une couleur de sous-titre par personnage (idée 21)
        if lignes_ocr: mots = __import__("ocr").couleurs_voix(mots, lignes_ocr, B)
    except Exception as e: journal(f"  couleurs des sous-titres non lues ({str(e)[:120]})")
    try:                                                                   # témoin « hauteur de la voix », phrase par phrase (21 novembre :
        import locuteurs                                                   # un homme et une femme confondus par l'empreinte vocale)
        n_h = locuteurs.temoin_hauteur(mots, sig, SR, journal, genres_vus=__import__("video_ia").genres_vus())
        if locuteurs.ETAT.get("hauteurs"):
            B.note("casting voix", "témoin hauteur de la voix (phrase par phrase)", True,
                   f"voix à {list(locuteurs.ETAT['hauteurs'].values())} Hz : " + (f"{n_h} phrase(s) remise(s) sur la bonne voix (corrigé)" if n_h else "rien à changer"))
    except Exception as e: journal(f"  témoin hauteur impossible ({str(e)[:120]})")
    segs = segments(mots)
    hz = hauteurs(sig, segs)
    emo_voix = ecoute.emotions(sig, segs)                                  # colère, joie, tristesse entendues dans la voix
    journal(f"  {len(segs)} répliques, voix : {hz}")
    audio = {}
    try:                                                                   # le son de la vidéo : voix, débit, musique, bruitages… (banque)
        import analyse_audio
        audio = analyse_audio.analyser(mono, voix_sig, segs, hz, EVENEMENTS)
        journal("  son de la vidéo : " + analyse_audio.texte(audio))
    except Exception as e: journal(f"  analyse du son impossible ({str(e)[:150]})")
    casting, m = _casting_defaut(segs, hz), {}
    try:
        if not __import__("reseau").ia_disponible(): raise RuntimeError("aucune IA disponible (crédits vérifiés au départ)")
        import anthropic
        lignes = "\n".join(f"{k}. {s['voix']}{' (voix sûre)' if voix_sure(s) else ''} ({s['deb']:.1f}–{s['fin']:.1f}) : {s['t']}" for k, s in enumerate(segs))
        vx = "\n".join(f"- {v} : {h or '?'} Hz, {sum(len(s['mots']) for s in segs if s['voix'] == v)} mots" for v, h in hz.items())
        contenu = consigne(vx, lignes)
        if audio: contenu += "\nMesures du son de la vidéo (gratuites) : " + __import__("analyse_audio").texte(audio) + "\n"
        contenu += __import__("video_ia").texte()                          # ce que Gemini a vu dans la vidéo entière
        if visuel or cles:                                                 # Claude voit aussi la vidéo d'origine (images clés) et ses mesures
            import analyse_video, banque_visuelle
            import marionnette as M_
            contenu += IMAGES.format(mesures=analyse_video.texte(visuel), banque=banque_visuelle.consigne(), coiffures=", ".join(M_.COIFFURES),
                                     coupes=", ".join(f"{c:.1f} s" for c in (visuel.get("coupes") or [])[:40]) or "aucune coupe repérée")
            o_ = __import__("reseau").ordre_ia(True)
            if cles and "claude" not in o_ and "gemini" not in o_:         # personne pour bien regarder les images : Florence-2 les décrit
                desc = ecoute.decrire(cles[:6])
                if desc: contenu += "\nCe que montrent les images clés (description automatique, en anglais) :\n" + "\n".join(f"- image {k + 1} : {t}" for k, t in enumerate(desc)) + "\n"
            contenu = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": base64.b64encode(j).decode()}} for j in cles[:6]] \
                      + [{"type": "text", "text": contenu}]
        try: m = ecrire._appel(__import__('reseau').claude(), None, [{"role": "user", "content": contenu}], _outil(), max_tokens=8000)
        except Exception as e1:                                            # réponse inexploitable (IA gratuite) : 2e essai sans les images
            if not isinstance(contenu, list): raise
            journal(f"  mise en scène : 1er essai raté ({str(e1)[:120]}), nouvel essai sans les images")
            m = ecrire._appel(__import__('reseau').claude(), None, [{"role": "user", "content": contenu[-1]["text"]}], _outil(), max_tokens=8000)
        for c in ecrire._liste(m.get("casting")):
            if isinstance(c, dict) and c.get("voix") in hz and c.get("role") in ROLES: casting[c["voix"]] = c["role"]
        if m.get("contexte"): journal(f"  scène reconstituée : {m['contexte']}")
        casting = casting_unique(casting, segs, hz)
    except Exception as e:
        journal(f"  mise en scène automatique impossible ({str(e)[:150]}) : une seule scène, casting par la hauteur des voix")
    journal("  casting : " + ", ".join(f"{v} → {NOMS[r]}" for v, r in casting.items()))
    d = [" ".join(map(str, x)) if isinstance(x, list) else str(x) for x in ecrire._liste(m.get("d"))]   # l'IA gratuite met parfois [["…"]]
    corrige = corriger_textes(segs, [texte_ia(x) for x in ecrire._liste(m.get("texte"))])   # sous-titres sans fautes de reconnaissance
    try: corrige, _n_o = __import__("orthographe").corriger_lignes(corrige)   # LanguageTool (idée 15) : accents, accords muets
    except Exception as e: journal(f"  orthographe non vérifiée ({str(e)[:100]})")
    reps = []
    for k, s in enumerate(segs):
        r = {"p": casting.get(s["voix"], "presentateur"), "t": corrige[k], "_deb": round(float(s["deb"]), 3), "_fin": round(float(s["fin"]), 3)}
        if k < len(d) and ecrire._mots_bruts(re.sub(r"\[[^\]]*\]", " ", d[k])) in (ecrire._mots_bruts(s["t"]), ecrire._mots_bruts(corrige[k])): r["d"] = d[k]
        reps.append(r)
    for o in ecrire._liste((m.get("studio") or {}).get("objets") if isinstance(m.get("studio"), dict) else []):   # objets vus dans la vidéo
        try:
            k_o = int(o.get("replique")); nom_o = str(o.get("objet", "")).lower()
            if 0 <= k_o < len(reps) and nom_o in ecrire.OBJETS: reps[k_o]["objet"] = nom_o
        except (AttributeError, TypeError, ValueError): pass
    corr, refus = 0, 0
    for x in ecrire._liste(m.get("roles")):                                # Claude : la bonne personne réplique par réplique (voix proches)
        try:
            k_r = int(x.get("replique"))
            if 0 <= k_r < len(reps) and x.get("role") in ROLES and reps[k_r]["p"] != x["role"]:
                if voix_sure(segs[k_r]): refus += 1; continue              # la voix est reconnue : l'IA (qui lit le texte) ne la déplace pas
                reps[k_r]["p"] = x["role"]; corr += 1
        except (AttributeError, TypeError, ValueError): pass
    hc = {v for v in equipe.HORS_CHAMP if v in {s_["voix"] for s_ in segs}}  # voix d'un message vocal / d'un appel : entendue, pas dessinée
    for k, s_ in enumerate(segs):
        if s_["voix"] in hc: reps[k]["p"] = "narrateur"; reps[k]["_hors_champ"] = True
    if hc: journal(f"  {sum(1 for r in reps if r.get('_hors_champ'))} réplique(s) entendue(s) hors champ (message vocal / appel) : personne en plus à l'image")
    if corr: journal(f"  Claude a réattribué {corr} réplique(s) à la bonne personne (voix proches)")
    if refus: journal(f"  {refus} réattribution(s) de l'IA refusée(s) : la voix de ces répliques est reconnue avec certitude")
    ecoute.jeu_entendu(reps, segs, emo_voix, EVENEMENTS)                   # sans indication de l'IA : le jeu entendu dans le son
    if all(r["p"] == "narrateur" for r in reps): reps[0]["p"] = "presentateur"   # au moins un personnage à l'image
    reps[-1]["chute"] = True
    brut = {"sujet": m.get("sujet") or segs[0]["t"], "repliques": [dict(r) for r in reps[:16]], "legende": m.get("legende") or segs[0]["t"][:120],
            "hashtags": ecrire._liste(m.get("hashtags")) or ["humour", "doublage", "pov"], "titre_accroche": ecrire.titre_entier(m.get("titre_accroche") or "", 32),
            "question": m.get("question") or "", "sources": [lien], "decoupage": []}
    sk = ecrire.valider(brut, {lien}, libre=True, minimum=1)
    if isinstance(m.get("commentaire"), str): sk["commentaire"] = m["commentaire"].strip()[:150]
    sk["repliques"] = reps                                                 # toutes les répliques, texte complet (pas de limite de longueur)
    dec = [x for x in ecrire._liste(m.get("decoupage")) if isinstance(x, dict)]
    sk["decoupage"] = [dict(sc, scene=str(k + 1)) for k, sc in enumerate(ecrire._decoupage(dec, len(reps)))] or \
                      [{"scene": "1", "repliques": list(range(len(reps))), "lieu": "", "son": "", "duree": 0,
                        "decor": "" if os.environ.get("RENDU_DETAILLE", "1") != "0" else "cozy living room, sofa, coffee table, lamp"}]   # sans Claude : le studio devine le lieu
    if isinstance(m.get("studio"), dict):
        P_ = m["studio"].get("personnages")
        if isinstance(P_, list):                                           # l'IA gratuite donne parfois une liste sans les rôles :
            C_ = m["studio"].get("costumes")                               # même ordre que ses costumes (sinon ordre d'apparition)
            ordre = [r for r in (C_ if isinstance(C_, dict) else {}) if r in ROLES] or list(dict.fromkeys(r["p"] for r in reps if r["p"] != "narrateur"))
            m["studio"]["personnages"] = {r: f for r, f in zip(ordre, P_) if isinstance(f, dict)}
        sk["studio"] = m["studio"]                                         # direction artistique de Claude (vérifiée par studio.bible)
        try:
            import studio as _st
            g_v = genre_des_voix(segs, hz); g_r = {}
            for v, r in casting.items(): g_r.setdefault(r, g_v.get(v))
            if _st.accorder_roles(sk, g_r): journal("  descriptions des personnages remises sur les bons rôles (âge, genre de la voix)")
            vus = sk["studio"].get("decors_vus") if isinstance(sk["studio"].get("decors_vus"), dict) else {}
            for sc in sk.get("decoupage") or []:                           # décor trop vague : celui vu dans la vidéo d'origine
                qui = [reps[i]["p"] for i in sc.get("repliques", []) if i < len(reps)]
                v_ = next((vus[r] for r in sorted(set(qui), key=qui.count, reverse=True) if vus.get(r)), None)
                if v_ and len(str(sc.get("decor") or "").split()) < 8: sc["decor"] = re.sub(r"[^\w\s,.'-]", "", str(v_))[:240]
        except Exception as e: journal(f"  accord des rôles impossible ({str(e)[:100]})")
    try:                                                                   # animal ou objet vu par Gemini dans la vidéo entière
        import video_ia
        for v_, e_ in video_ia.especes_par_voix([m_ for s_ in segs for m_ in s_["mots"]]).items():
            r_ = casting.get(v_)
            if not r_: continue
            S_ = sk["studio"] if isinstance(sk.get("studio"), dict) else {}
            P_ = S_.setdefault("personnages", {}) if isinstance(S_.get("personnages", {}), dict) else {}
            import animaux as _AN
            if e_ in _AN.OBJETS and not re.search(_AN.MOTS.get(e_, r"(?!x)x"), " ".join(str(r.get("t") or "") for r in reps).lower()):
                journal(f"  {NOMS.get(r_, r_)} : « {e_} » vu par Gemini mais jamais dit dans le dialogue : reste humain"); continue
            if not (P_.get(r_) or {}).get("espece"):
                P_.setdefault(r_, {})["espece"] = e_; sk["studio"] = S_; journal(f"  {NOMS.get(r_, r_)} est un(e) {e_} (vu dans la vidéo d'origine)")
    except Exception as e: journal(f"  espèces vues impossibles ({str(e)[:100]})")
    try:                                                                   # homme / femme vu par Gemini, rangé à part (« genre_vu ») :
        import video_ia                                                    # le casting le croise avec le timbre et la hauteur de la voix
        for v_, g_ in video_ia.genres_par_voix([m_ for s_ in segs for m_ in s_["mots"]]).items():
            r_ = casting.get(v_)
            if not r_: continue
            S_ = sk["studio"] if isinstance(sk.get("studio"), dict) else {}
            P_ = S_.setdefault("personnages", {}) if isinstance(S_.get("personnages", {}), dict) else {}
            P_.setdefault(r_, {})["genre_vu"] = g_; sk["studio"] = S_
    except Exception as e: journal(f"  genres vus impossibles ({str(e)[:100]})")
    if not dec and not (isinstance(sk.get("studio"), dict) and sk["studio"].get("lieux")):   # l'IA n'a pas dit le lieu : on le regarde
        l_ = lieu_vu(cles, " ".join(r["t"] for r in reps))
        if l_:
            S_ = sk["studio"] if isinstance(sk.get("studio"), dict) else {}
            S_["lieux"] = [l_]; sk["studio"] = S_
    sk["sources"] = [lien]
    sk["doublage"] = {"piste": piste, "duree": round(duree, 2), "source": lien, "auteur": auteur, "contexte": m.get("contexte", ""),
                      "evenements": [list(e) for e in EVENEMENTS][:60], "visuel": visuel, "audio": audio, "silences": coupes,
                      "video_origine": info.get("_fichier") or "", "debut": debut,    # (contrôle qualité : comparaison avec l'original)
                      "titre": str(info.get("title") or info.get("description") or "")[:300],   # titre de l'original (parties 1, 2… : suites.py)
                      "lieu_ia": str((__import__("video_ia").DERNIER or {}).get("lieu") or ""),   # lieu vu par Gemini dans CET original
                      "meme_interprete": (bool(__import__("video_ia").DERNIER.get("meme_interprete")) if __import__("video_ia").DERNIER
                                          else None)}                      # un acteur, plusieurs rôles (None : Gemini n'a pas regardé)
    try:                                                                   # texte posé sur la vidéo (« Pov: t'es au bureau… », audit du 23 nov.)
        import ocr as _ocr
        _leg = _ocr.legende(lignes_ocr, duree)
        if _leg:
            sk["doublage"]["legende_ecran"] = _leg; journal(f"  texte posé sur l'original : « {_leg[:120]} »")
            try:                                                           # accroche de l'original, remise en forme (18 déc., P1)
                _ac = __import__("accroche").nettoyer(_leg)
                if _ac: sk["doublage"]["accroche_originale"] = _ac; journal(f"  accroche de l'original : « {_ac} »")
            except Exception as _e: __import__("pannes").avale(_e)
        _et = _ocr.etiquettes(lignes_ocr, _ocr.lignes_legende(lignes_ocr, duree))                            # noms des personnages écrits à l'écran (24 novembre)
        if _et:
            sk["doublage"]["etiquettes"] = _et
            journal(f"  noms des personnages écrits sur l'original : {', '.join(sorted({e[2] for e in _et}))}")
    except Exception as _e: __import__("pannes").avale(_e)
    if MUSIQUE[0] is not None: sk["doublage"]["musique"] = MUSIQUE[0]
    if info.get("upload_date"): sk["doublage"]["date_source"] = str(info["upload_date"])[:8]   # (AAAAMMJJ, idée 8)
    if info.get("view_count") is not None: sk["doublage"]["vues_source"] = int(info["view_count"])
    try:
        _r = __import__("locuteurs").ETAT.get("ressemblance")
        if _r is not None: sk["doublage"]["ressemblance"] = float(_r)
    except Exception as _e: __import__("pannes").avale(_e)
    try:                                                                   # personnes VUES à l'image par Gemini (une voix au téléphone exclue)
        n_v = __import__("video_ia").visibles() or __import__("personnes_vues").nombre(info.get("_fichier") or "")
        if n_v: sk["doublage"]["nb_vus"] = int(n_v)
    except Exception as _e: __import__("pannes").avale(_e)
    import locuteurs as _L
    if _L.ETAT.get("vue_phrases"): sk["doublage"]["vue"] = _L.ETAT["vue_phrases"]; sk["doublage"]["vue_sources"] = _L.ETAT.get("vue_sources")   # qui parle d'après l'image (contrôle « attribution »)
    if audio:                                                              # émotions de jeu données par Claude
        from collections import Counter
        audio["emotions"] = dict(Counter(m.lower() for x in d for m in re.findall(r"\[([^\]]{2,25})\]", x)).most_common(8))
    if EVENEMENTS: journal(f"  événements sonores : {', '.join(sorted({e[2] for e in EVENEMENTS}))[:200]}")
    sk["fiche"] = {"note": 0, "decision": "vidéo manuelle (bande son d'une vidéo TikTok)", "decoupage": sk["decoupage"]}
    sk["_monte"] = True                                                    # pas de voix off de titre ni d'accroche rejouée : la bande son est imposée
    try:                                                                   # scripte (cohérence) et monteur (synchronisation, corrigée)
        equipe.scripte(sk, segs, hz, B); equipe.monteur(sk, duree, B, segs)
    except Exception as e: journal(f"  contrôles de l'équipe impossibles ({str(e)[:120]})")
    try: equipe.voix_finales(sk, sig, SR, B)                              # dernier contrôle des voix, réplique par réplique (20 novembre)
    except Exception as e: journal(f"  dernier contrôle des voix impossible ({str(e)[:120]})")
    try: __import__("verif_finale").attribuer_par_image(sk, journal=journal)   # un acteur pour tous les rôles : l'image décide (23 nov.)
    except Exception as e: journal(f"  attribution par l'image impossible ({str(e)[:120]})")
    try: __import__("verif_finale").attribuer_par_etiquettes(sk, journal=journal)   # nom écrit à l'écran : il décide (24 nov.)
    except Exception as e: journal(f"  attribution par les noms écrits impossible ({str(e)[:120]})")
    try: fantomes(sk, journal)                                             # personnage d'une seule réplique écho (24 nov.)
    except Exception as e: journal(f"  personnages fantômes non vérifiés ({str(e)[:120]})")
    try: __import__("formats").appliquer(sk, journal=journal)              # type de scène : monologue, micro-trottoir… (18 déc., P5)
    except Exception as e: journal(f"  format de la vidéo non appliqué ({str(e)[:120]})")
    # voix de chaque réplique (pour les bouches) et instants des mots, relatifs au début de la réplique
    audios, mots = [], []
    for s in segs:
        a0, a1 = int(s["deb"] * SR), max(int(s["fin"] * SR) + int(0.05 * SR), int(s["deb"] * SR) + int(0.2 * SR))
        audios.append(np.asarray(sig[a0:a1], np.float32))
        mots.append([(x["w"], float(x["s"] - s["deb"]), float(x["e"] - s["deb"])) for x in s["mots"]])
    for r, m_ in zip(sk["repliques"], mots): r["_mots"] = [[w, round(a, 3), round(b, 3)] for w, a, b in m_]   # gardés : « Corriger qui parle »
    try:                                                                   # bulles de deux personnes coupées DÈS la 1re fabrication (choix de
        n_c = scinder_melangees(sk, sig, SR, couper_seulement=True) if os.environ.get("BULLES_COUPEES", "1") != "0" else 0   # l'auteur, 5 déc.)
        if n_c:
            journal(f"  [équipe · casting voix] ✔ {n_c} bulle(s) qui mélangeaient deux personnes coupée(s) en deux répliques (hauteur de la voix)")
            audios, mots = [], []
            for r in sk["repliques"]:
                a0 = int(float(r["_deb"]) * SR); a1 = max(int(float(r["_fin"]) * SR) + int(0.05 * SR), a0 + int(0.2 * SR))
                audios.append(np.asarray(sig[a0:a1], np.float32))
                mots.append([(str(w), float(a), float(b)) for w, a, b in r.get("_mots") or []])
    except Exception as e: journal(f"  bulles mélangées non vérifiées ({str(e)[:120]})")
    try:                                                                   # 19 décembre : champ / contrechamp de l'original (en dernier :
        __import__("plans_parole").appliquer(sk, info.get("_fichier") or "", journal=journal)   # il corrige aussi la hauteur et les bulles)
    except Exception as e: journal(f"  plans de l'original non lus ({str(e)[:120]})")
    try: __import__("attribution").recoudre(sk, journal=journal)          # phrase partagée entre deux personnages (19 décembre)
    except Exception as e: journal(f"  phrases coupées non vérifiées ({str(e)[:120]})")
    ec_ = __import__("ocr").ETAT["accord"]
    if ec_: sk["doublage"]["ecrit"] = round(ec_, 2)                        # sous-titres du créateur suivis (contrôle final)
    try: __import__("fil_unique").appliquer(sk, info.get("_fichier") or "", sig, SR, journal=journal)   # tous les indices ensemble (22 déc.)
    except Exception as e: journal(f"  qui parle (plans + voix) impossible ({str(e)[:120]})")
    def passage(a, b): return [isolee(chemin_voix, max(0.0, a - 0.2), b + 0.2), isolee(chemin_voix, max(0.0, a - 0.2), b + 0.2, "whisper-large-v3-turbo")]
    try: __import__("relecture").appliquer(sk, passage, journal=journal)   # relecture finale des textes, juste avant le dessin (26 décembre)
    except Exception as e: journal(f"  relecture finale impossible ({str(e)[:120]})")
    try: __import__("portraits").prendre(sk, info.get("_fichier") or "", journal)   # à quoi ressemble chacun (22 décembre, idée 6)
    except Exception as e: journal(f"  portraits impossibles ({str(e)[:120]})")
    audios, mots = [], []                                                  # (22 décembre : refaits APRÈS la dernière coupe ; une réplique coupée
    for r in sk["repliques"]:                                              # par les plans décalait le son, donc les bouches, de toutes les suivantes)
        a0 = int(float(r["_deb"]) * SR); a1 = max(int(float(r["_fin"]) * SR) + int(0.05 * SR), a0 + int(0.2 * SR))
        audios.append(np.asarray(sig[a0:a1], np.float32)); mots.append([(str(w), float(a), float(b)) for w, a, b in r.get("_mots") or []])
    try:                                                                   # jeu copié sur l'original : expressions, tête, doigts (idées 1, 3)
        j_ = __import__("jeu_original").extraire(info.get("_fichier") or "", sk["repliques"])
        if j_: sk["_jeu_original"] = j_
    except Exception as e: journal(f"  jeu de l'original illisible ({str(e)[:120]})")
    try:                                                                   # bouches de dessin animé d'après la voix (Rhubarb, idée 8)
        rh_ = __import__("rhubarb").analyser(sig, SR)
        if rh_: sk["_rhubarb"] = rh_; journal(f"  Rhubarb : {len(rh_)} formes de bouche lues dans la voix")
    except Exception as e: journal(f"  Rhubarb impossible ({str(e)[:100]})")
    try:                                                                   # personnes VUES dans l'original qui ne parlent jamais (5 décembre,
        V_ = __import__("video_ia").DERNIER or {}                          # idée 16 : l'homme musclé qui surgit, les élèves au fond)
        parlent = {str(x.get("qui") or "").strip().upper()[:1] for x in V_.get("phrases") or [] if isinstance(x, dict)}
        muets = [{"description": str(p_.get("description") or "")[:160], "cote": p_.get("cote")} for p_ in V_.get("personnages") or []
                 if isinstance(p_, dict) and p_.get("visible") is not False and str(p_.get("id") or "").strip().upper()[:1] not in parlent
                 and str(p_.get("espece") or "humain").lower() in ("humain", "")]
        if muets:
            sk["doublage"]["muets_vus"] = muets[:3]
            journal(f"  personnes vues sans parler dans l'original : {len(muets)} (" + " ; ".join(m["description"][:50] for m in muets[:3]) + ")")
    except Exception as _e: __import__("pannes").avale(_e)
    try: __import__("gag_visuel").preparer(sk, journal=journal)            # objets et tenues du gag au bon moment (5 décembre, idée 14)
    except Exception as e: journal(f"  gag visuel non lu ({str(e)[:120]})")
    try: __import__("objets_vus").appliquer(info.get("_fichier") or "", sk["repliques"])   # objets vus dans l'original (idée 4)
    except Exception as e: journal(f"  objets de l'original non cherchés ({str(e)[:120]})")
    sk["equipe"] = B.lignes
    journal(f"  bulletin de l'équipe : {B.resume()}")
    __import__("fil_unique").ETAT["suffit"] = False                        # (le dessin garde ses propres outils)
    return sk, audios, mots


def renumeroter(sk, carte):
    """Après le découpage de répliques : carte = {ancien n°: [nouveaux n°]} ; tout ce qui désigne une réplique par son numéro
    (découpage en scènes, jeu, objets, plans, fiche de tournage…) suit. Une liste de n° reçoit tous les nouveaux n°, un n° seul le 1er."""
    def un(v):
        try: return carte.get(int(v), [int(v)])[0]
        except (TypeError, ValueError): return v
    def tous(l): return sorted({n for v in l for n in (carte.get(int(v), [int(v)]) if str(v).lstrip("-").isdigit() else [v])})
    def marche(o):
        if isinstance(o, dict):
            for k in list(o):
                v = o[k]
                if k == "replique": o[k] = un(v)
                elif k == "repliques" and isinstance(v, list) and all(isinstance(x, (int, str)) for x in v): o[k] = tous(v)
                elif k == "repliques" and isinstance(v, dict) and all(str(x).isdigit() for x in v):
                    o[k] = {str(un(x)): y for x, y in v.items()}
                else: marche(v)
        elif isinstance(o, list):
            for x in o: marche(x)
    for k, v in sk.items():
        if k != "repliques": marche(v)


def scinder_melangees(sk, sig, sr=SR, couper_seulement=False):
    """Vidéo refaite (idée 14 du 21 novembre) : les mots gardés dans chaque réplique (r["_mots"]) repassent par le témoin « hauteur de la
    voix » ; une réplique dont les phrases sont de deux voix (« C'est vrai ? / Pas du tout… ») est coupée en deux répliques, chacune au
    bon personnage (texte coupé au même mot, numéros renumérotés partout). Jamais une réplique choisie par l'auteur. Renvoie le nombre
    de répliques coupées."""
    import locuteurs
    reps = sk.get("repliques") or []
    from collections import Counter
    tous_ = [r for r, _ in Counter(r.get("p") for r in reps if r.get("p") not in (None, "narrateur") and not r.get("_hors_champ")).most_common()]
    roles = tous_[:2]
    if len(roles) != 2 or len(tous_) > 2: return 0                         # (3 personnages : deux groupes de hauteur ne suffisent pas, 5 déc.)
    mots = []
    for k, r in enumerate(reps):
        if r.get("p") not in roles or r.get("_auteur") or r.get("_image_ok") or r.get("_plan_ok") or not r.get("_mots"): continue
        for j, (w, a, b) in enumerate(r["_mots"]):
            mots.append({"w": str(w), "s": float(r["_deb"]) + float(a), "e": float(r["_deb"]) + float(b), "voix": r["p"], "_k": k, "_j": j})
    if len(mots) < 12: return 0
    P_ = ((sk.get("studio") or {}).get("personnages") or {}) if isinstance(sk.get("studio"), dict) else {}
    vus = [{"homme": "h", "h": "h", "femme": "f", "f": "f"}.get(str((P_.get(r_) or {}).get("genre_vu") or "").lower()) for r_ in roles]
    if locuteurs.temoin_hauteur(mots, sig, sr, journal, genres_vus=[v for v in vus if v], malgre_empreintes=couper_seulement) == 0: return 0
    par_rep = {}
    for m in mots: par_rep.setdefault(m["_k"], []).append(m)
    nouv, carte, n = [], {}, 0
    for k, r in enumerate(reps):
        ms = par_rep.get(k)
        if not ms or len({m["voix"] for m in ms}) == 1:
            if ms and ms[0]["voix"] != r["p"] and not r.get("_auteur") and not couper_seulement: r = dict(r, p=ms[0]["voix"], _voix_corrigee=True)
            carte[k] = [len(nouv)]; nouv.append(r); continue
        morceaux = []                                                      # suites de mots d'une même voix
        for m in ms:
            if morceaux and morceaux[-1][0] == m["voix"]: morceaux[-1][1].append(m)
            else: morceaux.append((m["voix"], [m]))
        jet = str(r.get("t") or "").split(); nm = len(ms); fait = 0; carte[k] = []
        for i_, (v, l) in enumerate(morceaux):
            fin = nm if i_ == len(morceaux) - 1 else fait + len(l)
            a_t = round(len(jet) * fait / nm) if len(jet) != nm else fait
            b_t = round(len(jet) * fin / nm) if len(jet) != nm else fin
            t_ = " ".join(jet[a_t:b_t]).strip() or " ".join(m["w"] for m in l)
            deb = l[0]["s"]; nr = {x: y for x, y in r.items() if x not in ("d", "_mots", "chute")}
            nr.update(p=v, t=t_, _deb=round(deb, 3), _fin=round(max(l[-1]["e"], deb + 0.2), 3), _voix_corrigee=True,
                      _mots=[[m["w"], round(m["s"] - deb, 3), round(m["e"] - deb, 3)] for m in l])
            if r.get("chute") and i_ == len(morceaux) - 1: nr["chute"] = True
            carte[k].append(len(nouv)); nouv.append(nr); fait = fin
        n += 1
    if n:
        sk["repliques"] = nouv; renumeroter(sk, carte)
    return n


def _nu_txt(t): return re.sub(r"[^\w]", "", str(t or "").lower())


def fantomes(sk, journal=print):
    """Personnage « fantôme » (audit du 24 novembre 2026, « Le cadeau d'anniversaire » : un monologue, et la transcription avait
    entendu « C'est incroyable » deux fois ; le 2e passage était devenu un 2e personnage, dessiné en voiture dans la moitié d'un
    écran partagé pendant toute la vidéo). Un rôle qui ne dit qu'UNE réplique : si elle répète mot pour mot la réplique d'à côté,
    c'est un écho ; ou si elle dure moins de 1,5 s et que ce rôle fait moins de 5 % de la parole : elle reste entendue et
    sous-titrée mais le personnage n'est pas dessiné (hors champ, pas d'écran partagé pour lui). Jamais contre l'auteur. FANTOMES=0 pour couper."""
    import os
    if os.environ.get("FANTOMES", "1") == "0": return 0
    reps = sk.get("repliques") or []
    roles = {}
    for i, r in enumerate(reps):
        if r.get("p") not in (None, "narrateur") and not r.get("_hors_champ"): roles.setdefault(r["p"], []).append(i)
    if len(roles) < 2: return 0
    total = sum(max(0.0, float(r.get("_fin") or 0) - float(r.get("_deb") or 0)) for r in reps) or 1.0
    n = 0
    for role, idx in roles.items():
        if len(idx) != 1: continue
        i = idx[0]; r = reps[i]
        if r.get("_auteur"): continue
        voisins = [reps[j] for j in (i - 1, i + 1) if 0 <= j < len(reps)]
        echo = any(_nu_txt(v.get("t")) == _nu_txt(r.get("t")) and _nu_txt(r.get("t")) for v in voisins)
        d = float(r.get("_fin") or 0) - float(r.get("_deb") or 0)
        if echo or (d < 1.5 and d / total < 0.05):
            r["_hors_champ"] = True; r["_role_entendu"] = r.get("p"); r["p"] = "narrateur"; n += 1   # (comme equipe.presents)
            journal(f"  personnage fantôme : « {str(r.get('t'))[:40]} » ({d:.1f} s, seule réplique de {role}"
                    + (", écho de la réplique d'à côté" if echo else "") + ") : entendue et sous-titrée, pas dessinée")
    return n


def depuis_sketch(sk, controle=False):
    """« Corriger qui parle » (idée 6) : refait le son d'une vidéo TikTok déjà fabriquée, avec les MÊMES répliques (instants gardés
    dans le sketch) : le son d'origine est re-téléchargé et recoupé réplique par réplique. Renvoie (audios, mots) comme preparer."""
    d = sk.get("doublage") or {}
    tmp = tempfile.mkdtemp(); info, piste, mono = telecharger(d.get("source") or (sk.get("sources") or [""])[0], tmp)
    if float(d.get("debut") or 0) > 0: piste, mono, _v = couper_debut(tmp, info, float(d["debut"]))   # même silence retiré qu'à la 1re fois
    if d.get("silences"): piste, mono, _v = couper_silences(tmp, info, [tuple(x) for x in d["silences"]])   # mêmes blancs raccourcis
    d["piste"] = piste; sk["doublage"] = d
    if controle:                                                           # vidéo refaite : les contrôles des voix d'AUJOURD'HUI repassent
        try:                                                               # (21 novembre : « Pire date amoureux » refaite deux fois avec les
            import equipe                                                  # répliques de la 1re fabrication, faite avant ces contrôles)
            B_ = equipe.Bulletin(); B_.lignes = sk.setdefault("equipe", [])
            n_s = scinder_melangees(sk, mono, SR)                          # bulles qui mélangeaient deux personnes : coupées (idée 14)
            if n_s: journal(f"  vidéo refaite : {n_s} réplique(s) qui mélangeaient deux voix coupée(s) en deux")
            n_ = equipe.voix_finales(sk, mono, SR, B_)
            if n_: journal(f"  vidéo refaite : {n_} réplique(s) remise(s) sur la bonne voix (hauteur et empreinte vocale)")
            __import__("verif_finale").attribuer_par_image(sk, journal=journal)
            __import__("verif_finale").attribuer_par_etiquettes(sk, journal=journal)
            __import__("plans_parole").appliquer(sk, info.get("_fichier") or "", journal=journal)   # champ / contrechamp (19 décembre)
            __import__("attribution").recoudre(sk, journal=journal)
            __import__("fil_unique").appliquer(sk, info.get("_fichier") or "", mono, SR, journal=journal)   # tous les indices ensemble (22 déc.)
            __import__("portraits").prendre(sk, info.get("_fichier") or "", journal)
        except Exception as e: journal(f"  contrôle des voix de la vidéo refaite impossible ({str(e)[:120]})")
    elif os.environ.get("FIL_REJOUER", "1") != "0" and not (d.get("fil") or {}).get("personnes") and not any(r.get("_auteur") for r in sk.get("repliques") or []):
        try:                                                               # « juste le décor », vidéo rejouée : elle gardait l'ancienne répartition des
            if __import__("fil_unique").appliquer(sk, info.get("_fichier") or "", mono, SR, journal=journal):   # voix, faite avant la méthode unique
                __import__("portraits").prendre(sk, info.get("_fichier") or "", journal)   # (25 décembre : 3 phrases du frère données à sa sœur)
        except Exception as e: journal(f"  contrôle des voix de la vidéo rejouée impossible ({str(e)[:120]})")
    audios, mots = recouper(sk, mono)
    journal(f"  son d'origine repris pour {len(audios)} répliques (mêmes instants)")
    return audios, mots


def recouper(sk, mono):
    """(sons, mots) de chaque réplique, coupés dans le son d'origine aux instants gardés dans le sketch."""
    audios, mots = [], []
    for r in sk["repliques"]:
        deb, fin = float(r.get("_deb", 0)), float(r.get("_fin", 0))
        a0, a1 = int(deb * SR), max(int(fin * SR) + int(0.05 * SR), int(deb * SR) + int(0.2 * SR))
        audios.append(np.asarray(mono[a0:a1], np.float32))
        mots.append([(str(w), float(a), float(b)) for w, a, b in r["_mots"]] if r.get("_mots") and not r.get("_mots_estimes") else None)
    return audios, mots

def credit(sk):
    d = sk.get("doublage") or {}
    return f"🎧 Son original : @{d['auteur']}" if d.get("auteur") else "🎧 Son original : TikTok"   # jamais de lien (choix de l'auteur)
