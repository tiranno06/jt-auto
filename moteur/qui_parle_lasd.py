"""Qui parle à l'image : Light-ASD (choix de l'auteur du 5 décembre 2026, idée 7).

Pour les vidéos avec de VRAIES personnes (@jawedyoussef en classe, à 3 ou 4) : le modèle regarde les lèvres de chaque visage ET écoute
le son en même temps, image par image (25 images/s), et dit quel visage est en train de parler. C'est un témoin de plus pour
`equipe.casting_voix` (poids 1,0, comme Gemini), à côté des bouches qui bougent (visages), des silhouettes et des mouvements.

Modèle : « A Light Weight Model for Active Speaker Detection » (Liao et al., CVPR 2023), code et poids sous licence MIT
(github.com/Junhua-Liao/Light-ASD, Copyright (c) 2023 Liao Junhua). Le réseau est recopié ci-dessous (permis par la licence MIT, avec
cette mention) ; les poids (4 Mo, entraînés sur AVA puis TalkSet) sont téléchargés une fois depuis le dépôt officiel, à une version
FIGÉE, contrôlés par leur empreinte SHA-256, et chargés en mode sûr (torch.load(weights_only=True) : des nombres seulement, jamais de
code). Les MFCC sont recalculés ici à l'identique de python_speech_features (pas de bibliothèque en plus).
Dessins animés : MediaPipe ne trouve pas de visages humains -> il se tait. LIGHT_ASD=0 pour couper."""
import hashlib, os, subprocess, tempfile, urllib.request
import numpy as np

COMMIT = "main"                                                            # (le dépôt n'a qu'une version des poids : l'empreinte les fige)
URL = "https://raw.githubusercontent.com/Junhua-Liao/Light-ASD/{c}/weight/finetuning_TalkSet.model"
SHA256 = "efc375833887eefa9d209dc92810e18519b04c3c73ea35a549f2a7f40b7d94d5"
CACHE = os.path.join(os.path.expanduser("~"), ".cache", "jt-auto", "light_asd_talkset.model")
_MODELE = []


# ------------------------------------------------------------------ le réseau (recopié de Light-ASD, licence MIT)
def _reseau():
    import torch
    import torch.nn as nn

    class AudioBlock(nn.Module):
        def __init__(self, i, o):
            super().__init__(); self.relu = nn.ReLU()
            self.m_3 = nn.Conv2d(i, o, (3, 1), padding=(1, 0), bias=False); self.bn_m_3 = nn.BatchNorm2d(o, momentum=0.01, eps=0.001)
            self.t_3 = nn.Conv2d(o, o, (1, 3), padding=(0, 1), bias=False); self.bn_t_3 = nn.BatchNorm2d(o, momentum=0.01, eps=0.001)
            self.m_5 = nn.Conv2d(i, o, (5, 1), padding=(2, 0), bias=False); self.bn_m_5 = nn.BatchNorm2d(o, momentum=0.01, eps=0.001)
            self.t_5 = nn.Conv2d(o, o, (1, 5), padding=(0, 2), bias=False); self.bn_t_5 = nn.BatchNorm2d(o, momentum=0.01, eps=0.001)
            self.last = nn.Conv2d(o, o, (1, 1), bias=False); self.bn_last = nn.BatchNorm2d(o, momentum=0.01, eps=0.001)

        def forward(self, x):
            a = self.relu(self.bn_t_3(self.t_3(self.relu(self.bn_m_3(self.m_3(x))))))
            b = self.relu(self.bn_t_5(self.t_5(self.relu(self.bn_m_5(self.m_5(x))))))
            return self.relu(self.bn_last(self.last(a + b)))

    class VisualBlock(nn.Module):
        def __init__(self, i, o, bas=False):
            super().__init__(); self.relu = nn.ReLU(); st = (1, 2, 2) if bas else (1, 1, 1)
            self.s_3 = nn.Conv3d(i, o, (1, 3, 3), stride=st, padding=(0, 1, 1), bias=False); self.bn_s_3 = nn.BatchNorm3d(o, momentum=0.01, eps=0.001)
            self.t_3 = nn.Conv3d(o, o, (3, 1, 1), padding=(1, 0, 0), bias=False); self.bn_t_3 = nn.BatchNorm3d(o, momentum=0.01, eps=0.001)
            self.s_5 = nn.Conv3d(i, o, (1, 5, 5), stride=st, padding=(0, 2, 2), bias=False); self.bn_s_5 = nn.BatchNorm3d(o, momentum=0.01, eps=0.001)
            self.t_5 = nn.Conv3d(o, o, (5, 1, 1), padding=(2, 0, 0), bias=False); self.bn_t_5 = nn.BatchNorm3d(o, momentum=0.01, eps=0.001)
            self.last = nn.Conv3d(o, o, (1, 1, 1), bias=False); self.bn_last = nn.BatchNorm3d(o, momentum=0.01, eps=0.001)

        def forward(self, x):
            a = self.relu(self.bn_t_3(self.t_3(self.relu(self.bn_s_3(self.s_3(x))))))
            b = self.relu(self.bn_t_5(self.t_5(self.relu(self.bn_s_5(self.s_5(x))))))
            return self.relu(self.bn_last(self.last(a + b)))

    class VisualEncoder(nn.Module):
        def __init__(self):
            super().__init__()
            self.block1 = VisualBlock(1, 32, True); self.pool1 = nn.MaxPool3d((1, 3, 3), (1, 2, 2), (0, 1, 1))
            self.block2 = VisualBlock(32, 64); self.pool2 = nn.MaxPool3d((1, 3, 3), (1, 2, 2), (0, 1, 1))
            self.block3 = VisualBlock(64, 128); self.maxpool = nn.AdaptiveMaxPool2d((1, 1))

        def forward(self, x):
            x = self.block3(self.pool2(self.block2(self.pool1(self.block1(x))))).transpose(1, 2)
            B, T, C, W, H = x.shape
            return self.maxpool(x.reshape(B * T, C, W, H)).view(B, T, C)

    class AudioEncoder(nn.Module):
        def __init__(self):
            super().__init__()
            self.block1 = AudioBlock(1, 32); self.pool1 = nn.MaxPool3d((1, 1, 3), (1, 1, 2), (0, 0, 1))
            self.block2 = AudioBlock(32, 64); self.pool2 = nn.MaxPool3d((1, 1, 3), (1, 1, 2), (0, 0, 1))
            self.block3 = AudioBlock(64, 128)

        def forward(self, x):
            x = self.block3(self.pool2(self.block2(self.pool1(self.block1(x)))))
            return torch.mean(x, dim=2, keepdim=True).squeeze(2).transpose(1, 2)

    class BGRU(nn.Module):
        def __init__(self, c):
            super().__init__()
            self.gru_forward = nn.GRU(c, c, 1, batch_first=True); self.gru_backward = nn.GRU(c, c, 1, batch_first=True); self.gelu = nn.GELU()

        def forward(self, x):
            x = self.gelu(self.gru_forward(x)[0])
            x = torch.flip(self.gru_backward(torch.flip(x, dims=[1]))[0], dims=[1])
            return self.gelu(x)

    class ASD(nn.Module):
        def __init__(self):
            super().__init__()
            self.visualEncoder = VisualEncoder(); self.audioEncoder = AudioEncoder(); self.GRU = BGRU(128)

        def score(self, a, v):
            B, T, W, H = v.shape
            v = self.visualEncoder(((v / 255 - 0.4161) / 0.1688).view(B, 1, T, W, H))
            a = self.audioEncoder(a.unsqueeze(1).transpose(2, 3))
            return torch.reshape(self.GRU(a + v), (-1, 128))

    class Tout(nn.Module):
        def __init__(self):
            super().__init__(); self.model = ASD(); self.FC = nn.Linear(128, 2)

    return Tout()


def modele():
    """Le réseau avec ses poids (téléchargés une fois, empreinte vérifiée, chargement sûr) ; None si impossible."""
    if _MODELE: return _MODELE[0]
    try:
        import torch
        if not os.path.exists(CACHE) or hashlib.sha256(open(CACHE, "rb").read()).hexdigest() != SHA256:
            os.makedirs(os.path.dirname(CACHE), exist_ok=True)
            data = urllib.request.urlopen(urllib.request.Request(URL.format(c=COMMIT), headers={"User-Agent": "petitsdramas-robot/1.0"}), timeout=60).read()
            if hashlib.sha256(data).hexdigest() != SHA256: raise RuntimeError("empreinte des poids différente : refusés")
            with open(CACHE + ".part", "wb") as f: f.write(data)
            os.replace(CACHE + ".part", CACHE)
        etat = torch.load(CACHE, map_location="cpu", weights_only=True)    # (des nombres seulement : jamais de code)
        m = _reseau(); propre = {}
        for k, v in etat.items():
            k = k.replace("module.", "")
            if k.startswith("lossAV.FC."): propre["FC." + k[len("lossAV.FC."):]] = v
            elif k.startswith("model."): propre[k] = v
        manque = m.load_state_dict(propre, strict=False)
        if [k for k in manque.missing_keys]: raise RuntimeError(f"poids incomplets ({manque.missing_keys[:3]})")
        m.eval(); _MODELE.append(m); return m
    except Exception as e:
        print(f"  Light-ASD indisponible ({str(e)[:120]})", flush=True); _MODELE.append(None); return None


# ------------------------------------------------------------------ MFCC (comme python_speech_features.mfcc, réglages de Light-ASD)
def mfcc(sig, sr=16000, winlen=0.025, winstep=0.010, numcep=13, nfilt=26, nfft=512, preemph=0.97, ceplifter=22):
    from scipy.fftpack import dct
    x = np.asarray(sig, np.float64)
    x = np.append(x[0], x[1:] - preemph * x[:-1])
    fl, fs = int(round(winlen * sr)), int(round(winstep * sr))
    n = 1 if len(x) <= fl else 1 + int(np.ceil((len(x) - fl) / fs))
    x = np.concatenate([x, np.zeros(max(0, (n - 1) * fs + fl - len(x)))])
    idx = np.arange(fl)[None, :] + fs * np.arange(n)[:, None]
    trames = x[idx]
    p = 1.0 / nfft * np.square(np.abs(np.fft.rfft(trames, nfft)))
    energie = np.sum(p, 1); energie = np.where(energie == 0, np.finfo(float).eps, energie)
    mel = lambda hz: 2595 * np.log10(1 + hz / 700.0)
    imel = lambda m: 700 * (10 ** (m / 2595.0) - 1)
    pts = imel(np.linspace(mel(0), mel(sr / 2), nfilt + 2))
    b = np.floor((nfft + 1) * pts / sr)
    fb = np.zeros((nfilt, nfft // 2 + 1))
    for j in range(nfilt):
        for i in range(int(b[j]), int(b[j + 1])): fb[j, i] = (i - b[j]) / (b[j + 1] - b[j])
        for i in range(int(b[j + 1]), int(b[j + 2])): fb[j, i] = (b[j + 2] - i) / (b[j + 2] - b[j + 1])
    f = p @ fb.T; f = np.where(f == 0, np.finfo(float).eps, f)
    c = dct(np.log(f), type=2, axis=1, norm="ortho")[:, :numcep]
    c = c * (1 + (ceplifter / 2.0) * np.sin(np.pi * np.arange(numcep) / ceplifter))
    c[:, 0] = np.log(energie)
    return c


# ------------------------------------------------------------------ témoin
def _son16(chemin):
    d = tempfile.mkdtemp(); w = os.path.join(d, "s.raw")
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", chemin, "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-t", "200", w], capture_output=True)
    if r.returncode or not os.path.exists(w): return None
    return np.fromfile(w, np.int16).astype(np.float64)


def scores_pistes(chemin, P):
    """Pour chaque piste de visage (visages.pistes) : [(instant, score)] à 25 images/s (score > 0 = ce visage parle)."""
    import cv2, torch
    m = modele()
    if m is None or not P: return None
    son = _son16(chemin)
    if son is None: return None
    A = mfcc(son)                                                          # 100 trames / s
    cap = cv2.VideoCapture(chemin); fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    t0s = [p["ech"][0][0] for p in P]; t1s = [p["ech"][-1][0] for p in P]
    crops = {i: [] for i in range(len(P))}
    k, fin = 0, max(t1s)
    pas = 1.0 / 25
    prochain = 0.0
    while True:
        ok, f = cap.read()
        if not ok: break
        t = k / fps; k += 1
        if t > fin + 0.1: break
        if t + 1e-6 < prochain: continue
        prochain += pas
        g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY); H, W = g.shape
        for i, p in enumerate(P):
            if not (t0s[i] - 0.06 <= t <= t1s[i] + 0.06): continue
            ts = np.array([e[0] for e in p["ech"]])
            j = int(np.clip(np.searchsorted(ts, t), 1, len(ts) - 1)); a_, b_ = p["ech"][j - 1], p["ech"][j]
            u = 0.0 if b_[0] == a_[0] else float(np.clip((t - a_[0]) / (b_[0] - a_[0]), 0, 1))
            cx = ((1 - u) * a_[1]["x"] + u * b_[1]["x"]) * W; cy = ((1 - u) * a_[1]["y"] + u * b_[1]["y"]) * H
            cote = 1.8 * ((1 - u) * a_[1]["taille"] + u * b_[1]["taille"]) * H / 2
            x0, y0 = int(cx - cote), int(cy - cote); x1, y1 = int(cx + cote), int(cy + cote)
            pad = cv2.copyMakeBorder(g, max(0, -y0), max(0, y1 - H), max(0, -x0), max(0, x1 - W), cv2.BORDER_CONSTANT, value=110)
            c = pad[y0 + max(0, -y0):y1 + max(0, -y0), x0 + max(0, -x0):x1 + max(0, -x0)]
            if c.size == 0: continue
            c = cv2.resize(c, (224, 224))[56:168, 56:168]
            crops[i].append((t, c))
    cap.release()
    out = []
    with torch.no_grad():
        for i in range(len(P)):
            l = crops[i]
            if len(l) < 13: out.append([]); continue
            v = np.stack([c for _, c in l]).astype(np.float32)
            a0 = int(round(l[0][0] * 100)); n_v = len(l)
            a = A[a0:a0 + 4 * n_v]
            n_v = min(n_v, len(a) // 4)
            if n_v < 13: out.append([]); continue
            sc = []
            for d in range(0, n_v, 25 * 6):                                # morceaux de 6 s (comme l'évaluation de Light-ASD)
                vv = torch.tensor(v[d:min(n_v, d + 150)])[None]; aa = torch.tensor(a[4 * d:4 * min(n_v, d + 150)], dtype=torch.float32)[None]
                if vv.shape[1] < 2: continue
                s = m.FC(m.model.score(aa, vv))[:, 1].numpy()
                sc.extend(float(x) for x in s)
            out.append([(l[j][0], sc[j]) for j in range(min(len(sc), len(l)))])
    return out


def temoin(chemin, mots, ph, k=None):
    """(vue, nombre de personnages) comme visages.temoin : pour chaque phrase, le personnage dont un visage parle (Light-ASD), avec une
    certitude 0-1 ; None si moins de 3 phrases lisibles."""
    if os.environ.get("LIGHT_ASD", "1") == "0" or not chemin or not os.path.exists(chemin): return None, 0
    import visages
    try:
        images = visages.lire(chemin)
        P = visages.pistes(images)
        if not P: return None, 0
        lab, n = visages.personnages(P, k)
        S = scores_pistes(chemin, P)
    except Exception as e:
        print(f"  Light-ASD impossible ({str(e)[:120]})", flush=True); return None, 0
    if not S: return None, 0
    out = []
    for p in ph:
        deb, fin = mots[p[0]]["s"], mots[p[-1]]["e"]
        act = {}
        for sc, c in zip(S, lab):
            z = [s for t, s in sc if deb <= t <= fin]
            if len(z) >= 3: act[c] = max(act.get(c, -9.0), float(np.mean(z)))
        if not act: out.append((None, 0.0)); continue
        tri = sorted(act.items(), key=lambda kv: -kv[1])
        b = tri[0][1]; s = tri[1][1] if len(tri) > 1 else -9.0
        if b <= 0: out.append((None, 0.0)); continue                       # aucun visage ne parle (voix hors champ)
        conf = 0.6 if len(tri) == 1 else float(np.clip((b - s) / 4.0, 0.0, 1.0))
        out.append((int(tri[0][0]), conf) if conf >= 0.15 else (None, 0.0))
    lisibles = sum(1 for c, _ in out if c is not None)
    print(f"  Light-ASD (qui parle à l'image) : {len(P)} visage(s) suivi(s), {lisibles}/{len(ph)} phrases lisibles", flush=True)
    return (out if lisibles >= 3 else None), n
