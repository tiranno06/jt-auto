"""Deux outils d'écoute gratuits et SANS CLÉ, choisis par l'auteur le 26 décembre 2026, qui tournent sur la machine du robot :
- Nemotron 3 Diarization (NVIDIA, licence OpenMDW 1.1) : quelle voix parle, tous les 100e de seconde -> témoin de moteur/fil_unique.py ;
- Cohere Transcribe 2 Nano (Apache 2.0) : une écoute de plus, d'une autre famille que Whisper -> témoin de moteur/mots_justes.py.

Ils demandent une version de « transformers » plus récente que celle du robot (figée dans contraintes.txt) : elle est posée dans son propre
dossier et utilisée dans un programme À PART, le reste du robot ne la voit jamais. Poids officiels .safetensors, version figée, aucun code
téléchargé. Le moindre souci = [] / None et le robot continue comme avant. NEMOTRON=0 et COHERE_NANO=0 pour les couper."""
import hashlib, json, os, subprocess, sys, tempfile, time

ICI = os.path.dirname(os.path.abspath(__file__))
DOSSIER = os.environ.get("ECOUTE_LIBRE_DOSSIER") or os.path.expanduser("~/.cache/jt-auto/ecoute_libre")   # gardé en cache d'une vidéo à l'autre
PAQUET = "transformers==5.27.1"
MODELES = {"voix": ("nvidia/Nemotron-3-Diarization", "52a432672732425e4c19765b9fec9b5810e6f4ba"),
           "mots": ("CohereLabs/cohere-transcribe-2.0-nano", "d99838e261282b5198596c33d7a106ca66230ff0")}
FICHIERS = ["config.json", "generation_config.json", "processor_config.json", "tokenizer*.json", "special_tokens_map.json", "chat_template.jinja",
            "alignment_tokenizer/*.json", "model.safetensors"]
DELAI = 420                                                                # secondes au plus (la 1re fois : téléchargement compris)
_FAIT, _PANNE = {}, set()                                                  # résultat par son ; outil en panne = plus essayé de la fabrication


def actif(quoi):
    if quoi == "voix" and os.environ.get("NEMOTRON", "1") == "0": return False
    if quoi == "mots" and os.environ.get("COHERE_NANO", "1") == "0": return False
    return quoi not in _PANNE


def installer(journal=print):
    """Pose la version de transformers demandée dans DOSSIER (une fois, ~70 Mo). Jamais dans les bibliothèques du robot."""
    cible = os.path.join(DOSSIER, PAQUET.replace("==", "-"))
    if os.path.exists(os.path.join(cible, "pret")): return cible
    os.makedirs(cible, exist_ok=True); t = time.time()
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-deps", "--upgrade", "--target", cible, PAQUET]
                   + ([] if __import__("importlib.util").util.find_spec("torchaudio") else ["torchaudio"]), check=True, capture_output=True, timeout=240)
    open(os.path.join(cible, "pret"), "w").close(); journal(f"  écoute libre : {PAQUET} posé à part ({time.time() - t:.0f} s)")
    return cible


def _lancer(quoi, s16, journal=print):
    """Le résultat du programme à part (moteur/ecoute_libre.py <voix|mots>), ou None."""
    import numpy as np
    if not actif(quoi) or s16 is None or len(s16) < 16000: return None
    s16 = np.asarray(s16, np.float32); cle = (quoi, hashlib.sha1(s16.tobytes()).hexdigest())
    if cle in _FAIT: return _FAIT[cle]
    try:
        cible = installer(journal); t = time.time()
        with tempfile.TemporaryDirectory() as tmp:
            np.save(f"{tmp}/son.npy", s16)
            env = dict(os.environ, PYTHONPATH=cible, USE_HUB_KERNELS="0", HF_HUB_DISABLE_TELEMETRY="1", TOKENIZERS_PARALLELISM="false")
            r = subprocess.run([sys.executable, "-W", "ignore", os.path.abspath(__file__), quoi, f"{tmp}/son.npy", f"{tmp}/out.npy"], env=env, capture_output=True,
                               text=True, timeout=DELAI)
            if r.returncode: raise RuntimeError((r.stderr or "").strip()[-300:] or f"code {r.returncode}")
            res = np.load(f"{tmp}/out.npy", allow_pickle=False)
        _FAIT[cle] = res if quoi == "voix" else json.loads(str(res))
        journal(f"  {MODELES[quoi][0].split('/')[1]} (gratuit, sans clé) : {time.time() - t:.0f} s")
        return _FAIT[cle]
    except Exception as e:
        _PANNE.add(quoi); __import__("pannes").avale(e); journal(f"  {MODELES[quoi][0].split('/')[1]} indisponible ({str(e)[-160:]}) : sans lui"); return None


def voix(s16, journal=print):
    """Présence de chaque voix (8 au plus) toutes les 10 ms : tableau (instants, 8), ou None."""
    return _lancer("voix", s16, journal)


def par_phrase(s16, bornes, journal=print):
    """Présence moyenne de chaque voix pendant chaque phrase [(début, fin)] : tableau (phrases, 8), ou None."""
    import numpy as np
    P = voix(s16, journal)
    if P is None or not len(P): return None
    pas = len(P) / (len(s16) / 16000.0); out = []
    for a, b in bornes:
        i = min(max(0, int(a * pas)), len(P) - 1); out.append(P[i:max(i + 1, int(b * pas))].mean(0))
    return np.array(out, np.float32)


def mots(sig, sr, journal=print):
    """Transcription [{"w", "s", "e", "voix"}] (même forme que Groq), ou []."""
    import numpy as np
    if not actif("mots") or sig is None: return []
    from math import gcd
    from scipy.signal import resample_poly
    g = gcd(16000, int(sr)); s = np.asarray(sig, np.float32)
    return [dict(m) for m in _lancer("mots", s if sr == 16000 else resample_poly(s, 16000 // g, int(sr) // g), journal) or []]


def fiable(lib, gardes, mini=0.7):
    """Cette écoute ressemble-t-elle à celle du robot ? (Essai du 26 décembre : un son sur seize presque entièrement raté : ne sert alors à rien.)"""
    import difflib
    from mots_justes import nu
    a, b = [nu(m["w"]) for m in gardes], [nu(m["w"]) for m in lib]
    if not a or not b: return False
    return sum(x.size for x in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks()) >= mini * len(a)


# ------------------------------------------------------------------ le programme à part
def _travail(quoi, entree, sortie):
    import numpy as np, torch, transformers as T
    from huggingface_hub import snapshot_download
    torch.set_num_threads(min(4, os.cpu_count() or 1))
    depot, version = MODELES[quoi]; kw = dict(revision=version, allow_patterns=FICHIERS)
    try: d = snapshot_download(depot, local_files_only=True, **kw)
    except Exception: d = snapshot_download(depot, **kw)
    if not os.path.exists(os.path.join(d, "model.safetensors")): d = snapshot_download(depot, **kw)
    s = np.load(entree, allow_pickle=False); proc = T.AutoProcessor.from_pretrained(d)
    classe = T.AutoModelForAudioFrameClassification if quoi == "voix" else T.AutoModelForSpeechSeq2Seq
    modele = classe.from_pretrained(d, dtype=torch.float32, use_safetensors=True, use_kernels=False).eval()
    with torch.inference_mode():
        if quoi == "voix":
            x = proc(s, sampling_rate=16000, return_tensors="pt")
            np.save(sortie, torch.sigmoid(modele(**x).logits)[0].numpy().astype(np.float32)); return
        x = proc.apply_transcription_request(s, language="fr"); o = modele.generate(**x, return_alignment_logits=True)
        tx = proc.decode(o.sequences, skip_special_tokens=True)
        c = proc.align_word_timestamps(tx, o.alignment_logits, x["attention_mask"], language="fr", audio_chunk_index=x["audio_chunk_index"])[0]["chunks"]
    np.save(sortie, np.array(json.dumps([{"w": str(m["text"]).strip(), "s": float(m["timestamp"][0]), "e": float(m["timestamp"][1]), "voix": "speaker_0"}
                                         for m in c if str(m["text"]).strip()])))


if __name__ == "__main__": _travail(*sys.argv[1:4])
