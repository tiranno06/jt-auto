"""Qui parle : UNE seule méthode, passée en dernier (22 décembre 2026, demande de l'auteur : « l'attribution des voix n'est quasiment
jamais sur le bon personnage »).

Pourquoi : depuis octobre, une quinzaine de contrôles se corrigeaient les uns les autres (hauteur de la voix, empreinte, bulles, plans…),
chacun décidant seul, réplique par réplique. Ici, tous les indices sont pesés ENSEMBLE, phrase par phrase :
  1. le PLAN montré : l'original est coupé en plans de caméra, les plans qui se ressemblent sont le même « cadre » (seuls les endroits de
     l'image qui changent comptent : fond blanc uni ; seuil tiré du tremblement propre à la vidéo : caméra à la main) ;
  2. la VOIX : empreinte WeSpeaker de chaque phrase comparée à la voix moyenne de chaque personnage ; son poids est MESURÉ sur la vidéo
     (elle pèse peu quand un même doubleur fait toutes les voix, beaucoup quand les voix sont vraiment différentes) ;
  3. l'avis des contrôles précédents (le rôle déjà donné), simple indice parmi les autres.
Le nombre de personnages sort de là : deux cadres à la même voix = la même personne filmée autrement ; un cadre où l'on ne parle
presque pas n'est pas un personnage.
Mesuré sur 15 vidéos à la vérité connue (moteur/banc_fil.py) : 84 % -> 95 % du temps de parole au bon personnage.
Un seul plan de caméra (deux personnes toujours à l'image ensemble) : la méthode se tait, les contrôles précédents gardent la main.
Jamais contre l'auteur (« Corriger qui parle »). FIL_UNIQUE=0 pour couper.
"""
import os
import re
from collections import Counter, defaultdict

import numpy as np

PAS = 0.1            # une image toutes les 0,1 s
POIDS_ROBOT, POIDS_VOIX, PLAN_SUR = 1.0, 0.8, 0.84   # (81 combinaisons essayées : 93,7 à 95,1 %, réglage sans importance)
PENTES = (0, 1, 2, 4, 6, 8, 11, 14)
MAX_PERSONNES = 4
FIXE_NET, FIXE_LOIN, FIXE_PART, FIXE_PENTE = 0.41, 0.3, 0.06, 10   # plan fixe : deux voix nettement séparées, sinon muette
FIXE_TROIS = 0.28, 0.12                                                # écart et part de parole d'une 3e voix (un cri isolé ne compte pas)
ECHANGES = 4         # deux cadres qui se répondent au moins 4 fois (champ / contrechamp) = deux personnes, jamais mêlées (FIL_ECHANGES=0 pour couper)
DUO_MEME, DUO_AUTRE = 0.5, 0.3   # plan à deux : ressemblance avec la voix connue (au moins), avec l'autre paquet (au plus) (FIL_DUO=0 pour couper)
COTES_LOIN, COTES_CROISE, COTES_HAUT, COTES_PART = 0.15, 0.4, 0.12, 0.15   # deux bouches dans le même plan : écart sur le côté, ce qui bouge chez
                     # l'autre en même temps (au plus), écart de hauteur (au plus), part de parole de chacun (FIL_COTES=0 pour couper)
GESTES_SUR, POIDS_GESTES = 0.85, 8.0   # témoin « où ça bouge » : accord demandé avec les phrases sûres, force
VOIX_SURE = 0.85                                                           # Nemotron écouté seulement s'il retrouve 85 % des phrases sûres
FLOU = 75   # certitude (%) sous laquelle une réplique est citée dans le contrôle final
DOUTE = 0.75         # certitude sous laquelle une phrase est « incertaine »


def actif(): return os.environ.get("FIL_UNIQUE", "1") != "0"


ETAT = {"suffit": False}   # la vidéo en cours a assez de plans : les témoins lents (Grounding DINO + SAM 2 : 4 à 9 min, NeMo payant sur
                           # Modal, deux écoutes de Gemini) ne sont plus consultés (banc : 93 % sans AUCUN autre avis, 95 % avec)
_VU = {}


def regarder(video):
    """Au début de l'écoute : cette vidéo a-t-elle assez de plans de caméra pour que la méthode décide seule ? FIL_SEUL=0 pour tout consulter."""
    ETAT["suffit"] = False
    if not actif() or os.environ.get("FIL_SEUL", "1") == "0" or not video or not os.path.exists(video): return False
    _VU.clear(); T, X = lire(video)
    if len(X) < 10: return False
    lab, nb = cadres(X); _VU[video] = (T, lab, nb)
    temps = np.bincount(lab) / len(lab)
    ETAT["suffit"] = nb >= 6 and int((temps >= 0.1).sum()) >= 2            # au moins deux cadres qui reviennent vraiment
    return ETAT["suffit"]


def _nrm(x): return x / (np.linalg.norm(x, axis=-1, keepdims=True) + 1e-9)


# ------------------------------------------------------------------ 1. plans de caméra
def lire(video, pas=PAS):
    """(instants, images 36x64 en Lab)"""
    import cv2
    c = cv2.VideoCapture(video); fps = c.get(cv2.CAP_PROP_FPS) or 25.0; n = 0; T, X = [], []; s = max(1, round(fps * pas))
    while c.grab():
        if n % s == 0:
            ok, im = c.retrieve()
            if ok: X.append(cv2.cvtColor(cv2.resize(im, (36, 64), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2LAB)); T.append(n / fps)
        n += 1
    c.release()
    return np.array(T), np.array(X, np.uint8)


def plans(X):
    """(pixels qui changent au cours de la vidéo, [(début, fin)] de chaque plan en numéros d'image)"""
    F = X.astype(np.float32) / 255; vif = F.std(0).max(-1) > 0.03
    if len(X) < 3 or vif.sum() < 8: return vif, [(0, len(X))]
    A = F[:, vif]; d = np.abs(A[1:] - A[:-1]).mean((1, 2))
    loc = np.array([np.median(d[max(0, i - 8):i + 9]) for i in range(len(d))])
    b = [0] + [i + 1 for i in range(len(d)) if d[i] > 0.03 and d[i] > 4 * loc[i]] + [len(X)]
    b = [b[0]] + [y for x, y in zip(b, b[1:]) if y - x >= 2 or y == len(X)]
    return vif, list(zip(b, b[1:]))


def _hist(px):
    import cv2
    h = cv2.calcHist([px.reshape(-1, 1, 3)], [0, 1, 2], None, [8, 12, 12], [0, 256, 64, 192, 64, 192]).ravel()
    return np.sqrt(h / max(1.0, h.sum()))


def _ecarts(X, P, vif):
    import cv2
    H = _nrm(np.stack([np.mean([_hist(X[i][vif]) for i in range(a, b, max(1, (b - a) // 6))], 0) for a, b in P]))
    G = np.stack([cv2.GaussianBlur(np.median(X[a:b], 0).astype(np.float32), (0, 0), 3)[vif].ravel() / 255 for a, b in P])
    n = len(P); D = np.zeros((n, n))
    for i in range(n):
        for j in range(i):
            D[i, j] = D[j, i] = np.sqrt(max(0.0, 1 - float(H[i] @ H[j]))) + float(np.abs(G[i] - G[j]).mean()) / 0.3
    return D


def cadres(X):
    """(numéro de cadre de chaque image, nombre de plans)"""
    vif, P = plans(X); lab = np.zeros(len(X), int)
    if len(P) < 2: return lab, len(P)
    from scipy.cluster.hierarchy import fcluster, linkage
    from scipy.spatial.distance import squareform
    moities = [m for a, b in P if b - a >= 8 for m in ((a, (a + b) // 2), ((a + b) // 2, b))]
    seuil = 0.4
    if moities:                                                            # ce qui bouge DANS un plan : caméra fixe ou à la main
        D2 = _ecarts(X, moities, vif); seuil = float(np.clip(0.2 + 1.5 * np.median([D2[i, i + 1] for i in range(0, len(moities), 2)]), 0.24, 0.55))
    g = fcluster(linkage(squareform(_ecarts(X, P, vif), checks=False), "average"), seuil, "distance") - 1
    for (a, b), k in zip(P, g): lab[a:b] = k
    return lab, len(P)


# ------------------------------------------------------------------ 2. phrases et voix
def phrases(M):
    """Mots [(début, fin, mot, rôle)] regroupés : ponctuation, blanc de 0,35 s, majuscule après un petit blanc, ou endroit où
    les contrôles précédents changeaient de personnage (coupure POSSIBLE : les deux morceaux peuvent rester à la même personne)."""
    U = []
    for i, m in enumerate(M):
        neuf = i == 0 or re.search(r"[.!?…]$", M[i - 1][2]) or m[0] - M[i - 1][1] > 0.35 or (m[2][:1].isupper() and m[0] - M[i - 1][1] > 0.08) or m[3] != M[i - 1][3]
        U.append([i]) if neuf else U[-1].append(i)
    return U


def _voix(s16, a, b):
    import wespeaker
    a = max(0.0, a - 0.05); b += 0.05
    if b - a < 0.8: m = (a + b) / 2; a, b = max(0.0, m - 0.4), m + 0.4
    x = s16[int(a * 16000):int(b * 16000)]
    return wespeaker.empreinte(x) if len(x) > 8000 else None


def gestes(video,spans,large=480,cartes=None):
    """Témoin « où ça bouge » (23 décembre 2026) : pendant une phrase, ce qui bouge à l'image est surtout la bouche de celui qui parle.
    A[i, j] = ressemblance entre l'endroit qui bouge pendant la phrase i et pendant la phrase j, recalée sur le cadrage de i (plan zoomé ou
    décalé) ; nan si ce n'est pas le même décor. cartes : liste remplie avec l'endroit qui bouge pendant chaque phrase (petite image), pour cotes(). Aucune reconnaissance de visage : marche sur les dessins animés. FIL_GESTES=0 pour couper."""
    import cv2
    v = cv2.VideoCapture(video); fps = v.get(cv2.CAP_PROP_FPS) or 25; pas=max(1,round(fps/25)); n=len(spans); I=[[] for _ in spans]; k=0
    fin=max(b for a,b in spans)+.3
    while v.grab():
        t=k/fps; k+=1
        if t>fin:break
        if (k-1)%pas:continue
        w=[i for i,(a,b) in enumerate(spans) if a-.02<=t<=max(b,a+.2)]
        if not w:continue
        ok,x=v.retrieve()
        if not ok:continue
        h_,w_=x.shape[:2]; e=large/max(h_,w_); g=cv2.cvtColor(cv2.resize(x,(round(w_*e),round(h_*e)),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY)
        for i in w:I[i].append(g)
    if cartes is not None: cartes[:] = [None] * n
    orb=cv2.ORB_create(600,fastThreshold=8); bf=cv2.BFMatcher(cv2.NORM_HAMMING,crossCheck=True); P=[]
    for g in I:
        if len(g)<4:P.append(None); continue
        X=np.stack(g).astype(np.float32); d=np.abs(X[1:]-X[:-1]); c=[0]+[i+1 for i in np.where(d.mean((1,2))>8)[0]]+[len(X)]
        a,b=max(zip(c,c[1:]),key=lambda z:z[1]-z[0]); X=X[a:b]
        if len(X)<3:P.append(None); continue
        d=np.abs(X[1:]-X[:-1]); m=cv2.GaussianBlur(np.clip(d-6,0,40).mean(0),(0,0),4); im=np.median(X[::max(1,len(X)//9)],0).astype(np.uint8); kp,de=orb.detectAndCompute(im,None)
        if cartes is not None: cartes[len(P)] = cv2.resize(m, (m.shape[1] // 12, m.shape[0] // 12), interpolation=cv2.INTER_AREA)
        P.append(None if de is None or len(kp)<20 or m.max()<.02 else (m,kp,de))
    A=np.full((n,n),np.nan,np.float32)
    for i in range(n):
        if P[i] is None:continue
        mi,ki,di=P[i]; ni=np.linalg.norm(mi)+1e-6
        for j in range(n):
            if j==i or P[j] is None:continue
            mj,kj,dj=P[j]; mt=bf.match(dj,di)
            if len(mt)<20:continue
            H,inl=cv2.estimateAffinePartial2D(np.float32([kj[z.queryIdx].pt for z in mt]),np.float32([ki[z.trainIdx].pt for z in mt]),ransacReprojThreshold=3)
            if H is None or inl.sum()<30 or inl.mean()<.3 or not .4<np.hypot(H[0,0],H[0,1])<2.5:continue
            w=cv2.warpAffine(mj,H,(mi.shape[1],mi.shape[0])); A[i,j]=float((mi*w).sum()/(ni*(np.linalg.norm(w)+1e-6)))
    return A
def _bouge(A, Q, du):
    """Ce que le mouvement ajoute à chaque phrase (n x personnes, 0 = rien à dire). Il n'est écouté que s'il est d'accord avec les phrases
    déjà sûres de CETTE vidéo (banc : une vidéo sur seize bouge partout à la fois, il se trompait une fois sur quatre)."""
    n, K = Q.shape; q = Q.argmax(1); s = Q.max(1); R = np.full((n, K), np.nan); autre = ~np.eye(n, dtype=bool)
    for p in range(K):
        for i in range(n):
            j = np.where((q == p) & (s > 0.9) & (du > 0.5) & autre[i] & ~np.isnan(A[i]))[0]
            if len(j) >= 2: w = np.minimum(2, du[j]); R[i, p] = float((A[i, j] * w).sum() / w.sum())
    vu = (~np.isnan(R)).sum(1) >= 2; Z = np.zeros((n, K))
    if not vu.any(): return Z, 0.0
    best = np.where(np.isnan(R), -9, R).argmax(1); tri = np.sort(np.where(np.isnan(R), -9, R), 1); net = vu & (tri[:, -1] - tri[:, -2] > 0.1)
    juge = net & (s > 0.9) & (du > 0.5); accord = float((best[juge] == q[juge]).mean()) if juge.sum() >= 6 else 0.0
    if accord < GESTES_SUR: return Z, accord
    for i in np.where(vu)[0]:
        k = ~np.isnan(R[i]); Z[i, k] = np.clip(POIDS_GESTES * (R[i, k] - R[i, k].mean()), -2, 2)
    for p in range(K):                                                     # une seule personne connue dans ce plan, et ce n'est pas elle qui bouge
        sien = R[(q == p) & (s > 0.9) & ~np.isnan(R[:, p]), p]
        if len(sien) < 3 or np.median(sien) < 0.7: continue
        for i in np.where(~vu & (R[:, p] < 0.5 * np.median(sien)))[0]: Z[i, p] = -2.0
    return Z, accord


def _entendu(V, Q, du):
    """Témoin « Nemotron » (26 décembre 2026, moteur/ecoute_libre.py) : ce que cet outil dit de chaque phrase (n x personnes, 0 = rien à dire).
    V = présence de ses 8 voix pendant chaque phrase. Comme « où ça bouge », il n'est écouté que s'il retrouve les phrases déjà sûres de CETTE
    vidéo (banc, 15 vidéos : 89 à 100 % d'accord quand il a raison, 60 % au plus quand il se trompe). NEMOTRON=0 pour couper."""
    n, K = Q.shape; V = np.asarray(V, float) + 0.02; V = V / V.sum(1, keepdims=True); W = Q ** 2 * np.minimum(3, du)[:, None]; R = np.zeros((n, K))
    for p in range(K):                                                     # ses voix quand cette personne parle, SANS la phrase jugée
        c = ((W[:, p] @ V) - W[:, p, None] * V + 0.3 / V.shape[1]) / (W[:, p].sum() - W[:, p, None] + 0.3)
        R[:, p] = (V * np.log(c + 0.02)).sum(1)
    j = (Q.max(1) > 0.9) & (du > 0.5); w = np.minimum(2, du[j])
    accord = float((w * (R[j].argmax(1) == Q[j].argmax(1))).sum() / w.sum()) if j.sum() >= 6 else 0.0
    return (np.clip(R - R.mean(1, keepdims=True), -2, 2) if accord >= VOIX_SURE else np.zeros((n, K))), accord


def cotes(B, Q, par, du):
    """Deux personnes cachées dans le MÊME plan (26 décembre 2026, « Arbre généalogique » : 25 répliques sur 26 au même, 2 % de doute annoncé ;
    « Le voisin du dessus » : le couple fondu en une personne). B = l'endroit qui bouge pendant chaque phrase, par = son cadre (-1 : plusieurs).
    Preuve demandée : dans un cadre tout entier donné à une personne, ça bouge tantôt à gauche, tantôt à droite, à la même hauteur, et jamais
    des deux côtés à la fois (quelqu'un seul qui remue les mains bouge AUSSI la bouche). -> [(personne, cadre, {phrase: côté 0 / 1})]."""
    from scipy.cluster.hierarchy import fcluster, linkage
    q = Q.argmax(1); res = []
    for k in sorted(set(par.tolist()) - {-1}):
        ii = np.array([i for i in np.where(par == k)[0] if B[i] is not None and np.max(B[i]) > 0 and du[i] >= 0.3])
        if len(ii) < 6: continue
        p = Counter(q[ii].tolist()).most_common(1)[0][0]; ii = ii[q[ii] == p]
        if len(ii) < 6: continue
        h, l = B[ii[0]].shape; X = _nrm(np.stack([np.asarray(B[i], np.float32).ravel() for i in ii])); w = np.minimum(2, du[ii]); mieux = None
        for m in ("average", "ward"):
            g = fcluster(linkage(X, m), 2, "maxclust") - 1
            for _ in range(15):
                if len(set(g.tolist())) < 2: break
                C = _nrm(np.stack([(X * (w * (g == z))[:, None]).sum(0) for z in (0, 1)])); g2 = (X @ C.T).argmax(1)
                if (g2 == g).all(): break
                g = g2
            if len(set(g.tolist())) < 2: continue
            s = float((w * (X * C[g]).sum(1)).sum())
            if mieux is None or s > mieux[0]: mieux = (s, g, C)
        if mieux is None: continue
        _, g, C = mieux; ou = [np.unravel_index(int(c.argmax()), (h, l)) for c in C]
        if any(not 0.08 <= x / l <= 0.92 for _, x in ou): continue            # au bord de l'image : un reflet, une vague dessinée, pas une bouche
        croise = max(float(C[z].reshape(h, l)[ou[1 - z]] / C[z].max()) for z in (0, 1)); part = [float(w[g == z].sum()) for z in (0, 1)]
        if (abs(ou[0][1] - ou[1][1]) / l < COTES_LOIN or abs(ou[0][0] - ou[1][0]) / h > COTES_HAUT or croise > COTES_CROISE
                or min(part) < max(1.5, COTES_PART * sum(part)) or min((g == 0).sum(), (g == 1).sum()) < 3): continue
        s = X @ C.T; res.append((int(p), int(k), {int(i): int(x) for i, x, e in zip(ii, g, np.abs(s[:, 0] - s[:, 1])) if e > 0.1}))
    return res


def _dedoubler(Q, par, trouve, EE, ok, du):
    """Une personne de plus par plan à deux : chaque phrase nette va de son côté ; les autres phrases de cette personne sont partagées selon la
    voix si les deux voix sont différentes, sinon laissées DOUTEUSES (les témoins suivants, dont « où ça bouge » d'un plan zoomé, tranchent)."""
    for p, k, cote in trouve:
        t = [sum(du[i] for i, c in cote.items() if c == z) for z in (0, 1)]; neuf = int(t[1] <= t[0]); q = Q.argmax(1)   # le moins bavard : la nouvelle personne
        voix = [_nrm(sum((EE[i] * min(3, du[i]) * ok[i] for i, c in cote.items() if c == z), np.zeros(EE.shape[1]))) for z in (0, 1)]
        nettes = float(voix[0] @ voix[1]) < 0.5; Q = np.concatenate([Q, np.zeros((len(Q), 1))], 1)
        for i in np.where(q == p)[0]:
            if i in cote: part = 0.95 if cote[i] == neuf else 0.05
            elif nettes and ok[i] and du[i] >= 0.35: part = 1 / (1 + np.exp(-8 * float(EE[i] @ voix[neuf] - EE[i] @ voix[1 - neuf])))
            else: part = 0.4
            Q[i, -1] = Q[i, p] * part; Q[i, p] *= 1 - part
    return Q


# ------------------------------------------------------------------ 3. le fil : tout ensemble
def fil(M, T, lab, U, E, nb_plans, A=None, V=None, B=None):
    """(personne de chaque mot, infos) ou (None, raison). M : [(début, fin, mot, rôle donné)], E : empreinte de chaque phrase."""
    if nb_plans < 4: return _seul_cadre(M, U, E, "un seul plan de caméra", V, B, A)
    n = len(U)
    if n < 4: return None, "trop peu de phrases"
    du = np.array([max(0.05, M[u[-1]][1] - M[u[0]][0]) for u in U]); ok = np.array([e is not None for e in E], float)
    dim = next((len(e) for e in E if e is not None), 1); EE = np.stack([e if e is not None else np.zeros(dim) for e in E])
    R = [Counter(M[i][3] for i in u).most_common(1)[0][0] for u in U]
    S = np.zeros((n, lab.max() + 1))                                       # part de chaque phrase dans chaque cadre
    for i, u in enumerate(U):
        for j in u:
            k = lab[(T >= M[j][0] - 0.05) & (T <= min(M[j][1], M[j][0] + 0.4) + 0.05)]
            for x in k: S[i, x] += min(0.6, max(0.05, M[j][1] - M[j][0])) / len(k)
        S[i] /= S[i].sum() + 1e-9
    poids = np.minimum(3, du) * ok; part = (S * du[:, None]).sum(0)
    G = [[int(k)] for k in np.argsort(-part) if part[k] >= max(0.8, 0.02 * du.sum())]
    if len(G) < 2: return _seul_cadre(M, U, E, "un seul cadre où l'on parle", V, B, A, np.where(S.max(1) > 0.8, S.argmax(1), -1))

    def peser(G, a_deux=None):
        K = len(G); Pl = np.stack([S[:, q].sum(1) for q in G], 1)
        for k, (p, q) in (a_deux or {}).items(): Pl[:, p] -= S[:, k] / 2; Pl[:, q] += S[:, k] / 2   # plan à deux : l'image ne choisit pas entre eux
        Lp = np.log((Pl + (1 - Pl.sum(1))[:, None] / K).clip(0) * PLAN_SUR + (1 - PLAN_SUR) / K)
        Q = (Pl + 1e-3) / (Pl + 1e-3).sum(1, keepdims=True)
        for k, (p, q) in (a_deux or {}).items():                           # au départ, la voix déjà reconnue sur son propre plan
            for i in np.where(S[:, k] > 0.5)[0]:
                if ok[i]: Q[i] = 0.02; Q[i, q if EE[i] @ seul[k][1] > EE[i] @ seul[k][0] else p] = 1; Q[i] /= Q[i].sum()
        ii = np.where((ok > 0) & (Pl.max(1) > 0.8) & (du > 0.35))[0]
        for _ in range(4):
            A = Q ** 2 * poids[:, None]; tot = A.T @ EE; C = np.zeros((n, K))
            for p in range(K): C[:, p] = (EE * _nrm(tot[p] - A[:, p, None] * EE)).sum(1)   # (voix moyenne sans la phrase elle-même)
            def vrais(b):                                                  # la voix confirme-t-elle ce que montrent les plans ?
                z = b * C[ii]; pr = np.exp(z - z.max(1, keepdims=True)); pr = pr / pr.sum(1, keepdims=True) * 0.86 + 0.14 / K
                return float((np.minimum(2, du[ii]) * np.log(pr[np.arange(len(ii)), Pl[ii].argmax(1)])).sum())
            pente = max(PENTES, key=vrais) if len(ii) else 0
            N = defaultdict(lambda: np.full(K, 0.5))
            for i in range(n): N[R[i]] = N[R[i]] + Q[i] * du[i]
            Lr = np.array([np.log(N[r] / N[r].sum() * 0.8 + 0.2 / K) for r in R])
            L = Lp + POIDS_VOIX * pente * C * np.minimum(1, du / 0.6)[:, None] * ok[:, None] + POIDS_ROBOT * Lr
            Q = np.exp(L - L.max(1, keepdims=True)); Q /= Q.sum(1, keepdims=True)
        return Q, C, pente
    Q, C, pente = peser(G)
    while len(G) > 2:                                                      # même personne sous un autre angle, ou cadre sans personnage
        K = len(G); dp = (Q * du[:, None]).sum(0); nb = (Q > 0.5).sum(0); cen = _nrm((Q ** 2 * poids[:, None]).T @ EE)
        gros = [p for p in range(K) if dp[p] >= 0.1 * du.sum()]; sims = [float(cen[p] @ cen[q]) for p in gros for q in gros if q < p]
        qui = [max(set(R), key=lambda r: sum(Q[i, x] * du[i] for i in range(n) if R[i] == r)) for x in range(K)]
        suite = Q.argmax(1); cand = []                                     # (23 décembre : un doubleur pour le couple, voix à 0,86 : homme et femme
        repond = Counter(frozenset(x) for x in zip(suite.tolist(), suite[1:].tolist()))   # fondus en un seul alors qu'ils se répondaient 11 fois ;
        mini = ECHANGES if os.environ.get("FIL_ECHANGES", "1") != "0" else 10 ** 9        # sur le banc, les bonnes fusions : 0 à 2 fois)
        for p in range(K):
            for q in range(p):
                a, z = (p, q) if dp[p] <= dp[q] else (q, p); sim = float(cen[a] @ cen[z]); wa = Q[:, a] * du * ok
                propre = float((wa * (C[:, a] - C[:, z])).sum() / (wa.sum() + 1e-9)); petit = dp[a] < 0.05 * du.sum() or nb[a] < 2
                rien = dp[a] < 0.035 * du.sum() or nb[a] < 2               # trop peu de parole pour être un personnage
                meme = qui[a] == qui[z]
                if repond[frozenset((p, q))] >= mini and dp[a] >= 0.1 * du.sum(): continue
                if not (petit or meme or (sims and min(sims) <= sim - 0.3)): continue   # deux grands rôles au même doubleur : jamais mêlés
                cand.append((sim + (0.12 if meme else -0.12) + (0.3 if petit else 0) + (1 if rien else 0) - max(0.0, propre), a, z, petit and sim < 0.35))
        if not cand or max(cand)[0] < 0.45: break
        _, a, z, vide = max(cand)
        if not vide: G[z] = G[z] + G[a]
        del G[a]; Q, C, pente = peser(G)
    while len(G) > 2 and os.environ.get("FIL_FANTOME", "1") != "0":        # personnage fantôme (25 décembre) : le frère, seul dans un autre plan à
        dp = (Q * du[:, None]).sum(0); cen = _nrm((Q ** 2 * poids[:, None]).T @ EE); sim = cen @ cen.T; np.fill_diagonal(sim, -1); f = None   # la fin,
        for p in np.argsort(dp):                                           # devenait une 3e personne. Preuve : jamais une phrase sûre, ou presque
            z = int(sim[p].argmax()); autres = np.delete(sim[p], [p, z]).max()   # rien à dire et la voix nette d'UN autre personnage
            jamais = Q[Q.argmax(1) == p, p].max(initial=0) < 0.85
            if (jamais and dp[p] < 0.2 * du.sum()) or (dp[p] < 0.15 * du.sum() and sim[p, z] >= 0.5 and autres <= sim[p, z] - 0.35): f = (int(p), z); break
        if f is None: break
        G[f[1]] = G[f[1]] + G[f[0]]; del G[f[0]]; Q, C, pente = peser(G)
    seul = {}; duo = plans_a_deux(G, S, du * ok, EE, seul) if os.environ.get("FIL_DUO", "1") != "0" else {}
    if duo: Q, C, pente = peser(G, duo)
    cote = []
    if B is not None and len(B) == n and os.environ.get("FIL_COTES", "1") != "0":   # deux personnes dans le même plan
        cote = cotes(B, Q, np.where(S.max(1) > 0.8, S.argmax(1), -1), du)
        if cote and len(G) + len(cote) <= MAX_PERSONNES: Q = _dedoubler(Q, S.argmax(1), cote, EE, ok, du); G = G + [[k] for _, k, _ in cote]
        else: cote = []
    accord = 0.0
    if A is not None and len(A) == n and os.environ.get("FIL_GESTES", "1") != "0":   # 4e témoin : où ça bouge pendant la phrase
        Z, accord = _bouge(np.asarray(A, float), Q, du)
        Q = Q ** 0.9 * np.exp(Z); Q /= Q.sum(1, keepdims=True)
    entendu = 0.0
    if V is not None and len(V) == n:                                      # 5e témoin : la voix entendue par Nemotron
        Z, entendu = _entendu(V, Q, du)
        if Z.any(): Q = Q ** 0.9 * np.exp(Z); Q /= Q.sum(1, keepdims=True)
    for i in range(1, n):                                                  # suite d'une phrase commencée (« un virement de / 6000 euros ») :
        a, b = M[U[i - 1][-1]][2], M[U[i][0]][2]                           # sans indice net, elle reste à celui qui l'a commencée
        if Q[i].max() < 0.8 and not re.search(r"[.!?…]$", a) and not b[:1].isupper(): Q[i] = np.maximum(Q[i], 0) * 0.2 + Q[i - 1] * 0.8
    out, sur = [None] * len(M), [0.0] * len(M)
    for u, q in zip(U, Q):
        for i in u: out[i] = int(q.argmax()); sur[i] = float(q.max())
    doute = float(du[Q.max(1) < DOUTE].sum() / du.sum())
    return out, {"personnes": len(G), "voix": int(pente), "doute": round(doute, 3), "sur": sur, "cadres": G, "cotes": len(cote), "gestes": round(accord, 2), "entendu": round(entendu, 2)}


def _deux_paquets(X, w, du):
    """Les phrases en deux voix : (paquet de chaque phrase, écart à chaque voix, sûreté) ou None. Voix moyenne calculée SANS la phrase jugée."""
    from scipy.cluster.hierarchy import fcluster, linkage
    n = len(X); L = np.where((w > 0) & (du >= 0.5))[0]; best = None
    if len(L) < 4: return None
    for m in ("average", "complete", "ward"):
        q = np.full(n, -1); q[L] = fcluster(linkage(X[L], m), 2, "maxclust") - 1
        for _ in range(12):
            s = X @ np.stack([_nrm((X * (w * (q == k))[:, None]).sum(0)) for k in (0, 1)]).T; q2 = np.where(w > 0, s.argmax(1), -1)
            if (q2 == q).all(): break
            q = q2
        parts = [(w * (q == k)).sum() for k in (0, 1)]
        if min(parts) < FIXE_PART * w.sum(): continue
        c = float((w * np.where(q == 1, s[:, 1], s[:, 0])).sum())
        if best is None or c > best[0]: best = (c, q)
    if best is None: return None
    q = best[1]; C = [_nrm((X * (w * (q == k))[:, None]).sum(0)) for k in (0, 1)]; S = np.zeros((n, 2))
    for k in (0, 1):
        m = w * (q == k); tot = (X * m[:, None]).sum(0); S[:, k] = (X * _nrm(tot - X * m[:, None])).sum(1)
    d = S[:, 1] - S[:, 0]
    return q, d, float((np.abs(d) * w).sum() / w.sum()) if float(C[0] @ C[1]) <= FIXE_LOIN else 0.0


def fixe(M, U, E, raison, V=None):
    """Plan FIXE (25 décembre 2026) : l'image ne change jamais, la méthode restait muette sur un son sur trois et l'ancienne répartition gardait
    ses fautes (« Oubli d'anniversaire » : 65 % au bon personnage). Deux voix nettement différentes = la voix décide (banc : 85 -> 99 % sur 8
    vidéos). Muette comme avant si les voix se ressemblent (un seul doubleur) ou si l'on entend plus de deux voix. FIL_FIXE=0 pour couper."""
    n = len(U)
    if os.environ.get("FIL_FIXE", "1") == "0" or n < 6: return None, raison
    du = np.array([max(0.05, M[u[-1]][1] - M[u[0]][0]) for u in U]); ok = np.array([e is not None for e in E], float)
    dim = next((len(e) for e in E if e is not None), 1); X = np.stack([_nrm(np.asarray(e, float)) if e is not None else np.zeros(dim) for e in E])
    w = np.minimum(2, du) * ok; r = _deux_paquets(X, w, du)
    if r is None or r[2] < FIXE_NET: return None, raison
    q, d, net = r
    for k in (0, 1):                                                       # une 3e voix cachée dans un des deux paquets ?
        r3 = _deux_paquets(X[q == k], w[q == k], du[q == k])
        if r3 is not None and r3[2] >= FIXE_TROIS[0] and min((w[q == k] * (r3[0] == z)).sum() for z in (0, 1)) >= FIXE_TROIS[1] * w.sum():
            return None, raison + ", plus de deux voix"
    R = [Counter(M[i][3] for i in u).most_common(1)[0][0] for u in U]; N = [Counter(), Counter()]
    for i in range(n):
        if q[i] >= 0: N[q[i]][R[i]] += du[i]
    L = d * FIXE_PENTE * np.minimum(1, du / 0.5) * ok                      # l'avis d'avant ne compte que pour les phrases très courtes ou floues
    L += np.array([np.log((N[1][x] / (sum(N[1].values()) + 1e-9) + 0.2) / (N[0][x] / (sum(N[0].values()) + 1e-9) + 0.2)) for x in R])
    P = 1 / (1 + np.exp(-L)); entendu = 0.0
    if V is not None and len(V) == n:
        Z, entendu = _entendu(V, np.stack([1 - P, P], 1), du)
        if Z.any(): P = 1 / (1 + np.exp(-(0.9 * L + Z[:, 1] - Z[:, 0])))
    out, sur = [None] * len(M), [0.0] * len(M)
    for u, p in zip(U, P):
        for i in u: out[i] = int(p > 0.5); sur[i] = float(max(p, 1 - p))
    if len(set(out)) < 2: return None, raison
    return out, {"personnes": 2, "voix": FIXE_PENTE, "doute": round(float(du[np.maximum(P, 1 - P) < DOUTE].sum() / du.sum()), 3), "sur": sur,
                 "cadres": [[], []], "gestes": 0.0, "fixe": round(net, 2), "entendu": round(entendu, 2)}


def _seul_cadre(M, U, E, raison, V=None, B=None, A=None, par=None):
    """Un seul cadre : les voix d'abord (fixe) ; si elles se ressemblent trop (un seul doubleur), l'endroit qui bouge (cotes)."""
    out, info = fixe(M, U, E, raison, V); n = len(U)
    if out is not None or B is None or len(B) != n or os.environ.get("FIL_COTES", "1") == "0": return out, info
    du = np.array([max(0.05, M[u[-1]][1] - M[u[0]][0]) for u in U]); ok = np.array([e is not None for e in E], float)
    dim = next((len(e) for e in E if e is not None), 1); EE = np.stack([_nrm(np.asarray(e, float)) if e is not None else np.zeros(dim) for e in E])
    par = np.zeros(n, int) if par is None else par; c = cotes(B, np.ones((n, 1)), par, du)
    if len(c) != 1: return None, info
    Q = _dedoubler(np.ones((n, 1)), par, c, EE, ok, du); accord = entendu = 0.0
    if A is not None and len(A) == n: Z, accord = _bouge(np.asarray(A, float), Q, du); Q = Q ** 0.9 * np.exp(Z); Q /= Q.sum(1, keepdims=True)
    if V is not None and len(V) == n: Z, entendu = _entendu(V, Q, du); Q = Q ** 0.9 * np.exp(Z); Q /= Q.sum(1, keepdims=True)
    out, sur = [None] * len(M), [0.0] * len(M)
    for u, q in zip(U, Q):
        for i in u: out[i] = int(q.argmax()); sur[i] = float(q.max())
    return out, {"personnes": 2, "voix": 0, "doute": max(0.2, round(float(du[Q.max(1) < DOUTE].sum() / du.sum()), 3)), "sur": sur,   # (un seul témoin : 81 % juste)
                 "cadres": [[], []], "cotes": 1,
                 "gestes": round(accord, 2), "entendu": round(entendu, 2)}


def plans_a_deux(G, S, du, EE, seul):
    """{cadre: (personne, autre)} : plans où l'on entend DEUX personnes (23 décembre 2026, « Rencontre avec ton beau-père » : la fille et le
    copain assis côte à côte, tout donné à la fille). Preuve demandée : les voix entendues sur ce cadre font deux paquets nets, et l'un d'eux
    est la voix d'un personnage déjà connu sur SON propre plan. Un seul doubleur pour tous : les paquets se ressemblent, rien ne change.
    seul[cadre] = (voix de la personne, voix de l'autre)."""
    n, K = len(EE), len(G); par = S.argmax(1); sur = (S.max(1) > 0.8) & (du >= 0.35); w = np.minimum(3, du); res = {}
    for p in range(K):
        for k in G[p]:
            ii = np.where(sur & (par == k))[0]
            if len(ii) < 4: continue
            for q in range(K):
                jj = np.where(sur & np.isin(par, G[q]))[0]
                if q == p or w[jj].sum() < 1.5: continue
                vq = _nrm((EE[jj] * w[jj, None]).sum(0)); s = EE[ii] @ vq; x = s >= s.mean()
                for _ in range(6):                                         # deux paquets : proche de q / le reste
                    if x.all() or not x.any(): break
                    A, B = (_nrm((EE[ii[y]] * w[ii[y], None]).sum(0)) for y in (x, ~x)); y = EE[ii] @ A > EE[ii] @ B
                    if (y == x).all(): break
                    x = y
                if x.sum() < 2 or (~x).sum() < 2 or min(w[ii[x]].sum(), w[ii[~x]].sum()) < 1.5: continue
                A, B = (_nrm((EE[ii[y]] * w[ii[y], None]).sum(0)) for y in (x, ~x)); autre = max(float(B @ vq), float(A @ B)); force = float(A @ vq) - autre
                if float(A @ vq) >= DUO_MEME and autre <= DUO_AUTRE and force > res.get(k, (0, 0, 0))[2]: res[k] = (p, q, force); seul[k] = (B, vq)
    return {k: v[:2] for k, v in res.items()}


def _instants(M, T, lab, out, sur, G):
    """Un bel instant pour le portrait de chaque personne : au milieu du plus long passage où elle parle sur SON cadre."""
    res = {}
    for p in sorted(set(out)):
        bon = np.zeros(len(T), bool)
        for m, o, c in zip(M, out, sur):
            if o == p and c > 0.85: bon |= (T >= m[0]) & (T <= m[1] + 0.15)
        bon &= np.isin(lab, G[p]); best, i = (0, 0), 0
        while i < len(T):
            j = i
            while j < len(T) and bon[j] and lab[j] == lab[i]: j += 1
            if j - i > best[0]: best = (j - i, i)
            i = max(j, i + 1)
        if best[0] >= 4: res[p] = round(float(T[best[1] + best[0] // 2]), 2)
    return res


# ------------------------------------------------------------------ 4. application aux répliques
def _jetons(t):
    """Mots du sous-titre, la ponctuation isolée (« pourquoi ? ») collée au mot d'avant."""
    out = []
    for w in str(t or "").split():
        if out and not re.search(r"\w", w): out[-1] += " " + w
        else: out.append(w)
    return out


def mots_estimes(sk):
    """Sketchs d'avant novembre : pas d'instants par mot (« _mots »), la méthode restait muette (25 décembre 2026, « Historique compromettant »
    rejouée : trois phrases du frère données à la sœur). Mots placés dans la réplique d'après leur longueur : assez juste pour savoir quel plan
    et quelle voix vont avec chaque phrase. Renvoie le nombre de répliques complétées."""
    n = 0
    for r in sk.get("repliques") or []:
        if r.get("_mots") or r.get("_deb") is None or r.get("_fin") is None: continue
        js = _jetons(r.get("t")); du = float(r["_fin"]) - float(r["_deb"])
        if not js or du <= 0: continue
        po = np.array([len(re.sub(r"\W", "", j)) + 1.5 for j in js]); b = np.concatenate([[0], np.cumsum(po) / po.sum()]) * du
        r["_mots"] = [[j, round(float(x), 3), round(float(y), 3)] for j, x, y in zip(js, b, b[1:])]; r["_mots_estimes"] = True; n += 1
    return n


def _compte(r): return bool(r.get("_mots")) and r.get("_deb") is not None and (r.get("p") not in (None, "narrateur") or bool(r.get("_hors_champ")))


def appliquer(sk, video, sig, sr, journal=print):
    """Remet chaque phrase sur son personnage. Renvoie le nombre de répliques changées ou coupées ; sk["doublage"]["fil"] = compte rendu."""
    reps = sk.get("repliques") or []; D = sk.setdefault("doublage", {})
    if not actif() or not reps: return 0
    if any(r.get("_auteur") for r in reps): return 0                       # l'auteur a corrigé lui-même : on n'y touche plus
    def rien(raison):
        D["fil"] = {"muet": raison}; journal(f"  qui parle (plans + voix ensemble) : {raison}, les autres contrôles gardent la main"); return 0
    if not video or not os.path.exists(video): return rien("vidéo d'origine absente")
    mots_estimes(sk)
    M, ou = [], []
    for k, r in enumerate(reps):
        if not _compte(r): continue
        for j, (w, a, b) in enumerate(r["_mots"]): M.append((float(r["_deb"]) + float(a), float(r["_deb"]) + float(b), str(w), r["p"])); ou.append((k, j))
    if len(M) < 8: return rien("trop peu de mots")
    if video in _VU: T, lab, nb = _VU[video]
    else:
        T, X = lire(video)
        if len(X) < 10: return rien("vidéo d'origine illisible")
        lab, nb = cadres(X)
    from math import gcd
    from scipy.signal import resample_poly
    g = gcd(16000, int(sr)); s16 = np.asarray(resample_poly(np.asarray(sig, np.float32), 16000 // g, int(sr) // g), np.float32) if sr != 16000 else np.asarray(sig, np.float32)
    U = phrases(M); E = [_voix(s16, M[u[0]][0], M[u[-1]][1]) for u in U]
    A, B = None, []
    if os.environ.get("FIL_GESTES", "1") != "0":
        try: A = gestes(video, [(M[u[0]][0], M[u[-1]][1]) for u in U], cartes=B)
        except Exception as e: __import__("pannes").avale(e)
    V = None
    try: V = __import__("ecoute_libre").par_phrase(s16, [(M[u[0]][0], M[u[-1]][1]) for u in U], journal)   # témoin gratuit, sans clé (26 décembre)
    except Exception as e: __import__("pannes").avale(e)
    out, info = fil(M, T, lab, U, E, nb, A, V, B)
    if out is None: return rien(info)
    if info["personnes"] > MAX_PERSONNES: return rien(f"{info['personnes']} personnes à l'image")
    # personnes -> rôles déjà connus (le plus de parole en commun), sinon un nouveau rôle
    import attribution
    com = Counter()
    for m, p in zip(M, out): com[p, m[3]] += m[1] - m[0]
    nom = {}
    for (p, r), _ in com.most_common():
        if p not in nom and r not in nom.values() and r != "narrateur": nom[p] = r
    for p in sorted(set(out)):
        if p not in nom: nom[p] = next(r for r in attribution.NOMS_EN_PLUS if r not in nom.values())
    avant = {r: sum(m[1] - m[0] for m in M if m[3] == r) for r in set(nom.values())}; garde = Counter()
    qui = {}
    for m, p, c, x in zip(M, out, info["sur"], ou):
        qui[x] = (nom[p], c)
        if nom[p] == m[3]: garde[m[3]] += m[1] - m[0]
    nouv, carte, n = [], {}, 0
    for k, r in enumerate(reps):
        if not _compte(r): carte[k] = [len(nouv)]; nouv.append(r); continue
        mots = r["_mots"]; mor = []
        for j in range(len(mots)):
            p, c = qui[k, j]
            if mor and mor[-1][0] == p: mor[-1][1].append(j); mor[-1][2].append(c)
            else: mor.append([p, [j], [c]])
        base = {x: y for x, y in r.items() if x not in ("_hors_champ", "_role_entendu", "_image_ok", "_hauteur_ok")}
        if len(mor) == 1:
            n += mor[0][0] != r["p"]; carte[k] = [len(nouv)]
            nouv.append(dict(base, p=mor[0][0], _plan_ok=True, _certitude=round(100 * min(mor[0][2])))); continue
        n += 1; jet = _jetons(r.get("t")); a0 = float(r["_deb"]); carte[k] = []
        for h, (p, js, cs) in enumerate(mor):
            i0, i1 = (js[0], js[-1] + 1) if len(jet) == len(mots) else (round(len(jet) * js[0] / len(mots)), round(len(jet) * (js[-1] + 1) / len(mots)))
            deb = a0 + float(mots[js[0]][1])
            nr = {x: y for x, y in base.items() if x not in ("d", "chute")}
            nr.update(p=p, t=" ".join(jet[i0:i1]).strip() or " ".join(str(mots[j][0]) for j in js), _deb=round(deb, 3),
                      _fin=round(max(a0 + float(mots[js[-1]][2]), deb + 0.2), 3), _plan_ok=True, _certitude=round(100 * min(cs)),
                      _mots=[[mots[j][0], round(a0 + float(mots[j][1]) - deb, 3), round(a0 + float(mots[j][2]) - deb, 3)] for j in js])
            if r.get("chute") and h == len(mor) - 1: nr["chute"] = True
            carte[k].append(len(nouv)); nouv.append(nr)
    if len(nouv) != len(reps):
        sk["repliques"] = nouv; __import__("doublage").renumeroter(sk, carte)
    else: sk["repliques"] = nouv
    P_ = (sk.get("studio") or {}).get("personnages") if isinstance(sk.get("studio"), dict) else None
    for r in list(P_ or {}):                                               # description d'un rôle qui a beaucoup changé : plus valable
        if isinstance(P_[r], dict) and r in avant and garde[r] < 0.6 * avant[r]: P_[r].pop("genre_vu", None)
    sk.pop("_hauteurs_roles", None)
    D["fil"] = {k_: v for k_, v in info.items() if k_ not in ("sur", "cadres")}; D["fil"]["changees"] = n
    trop = seul_a_parler(nouv, D)                                         # presque tout à une seule personne alors qu'ils sont deux : ne plus se dire sûr
    if trop: D["fil"]["doute"] = max(0.3, D["fil"]["doute"]); D["fil"]["seul"] = round(trop, 2); info["doute"] = D["fil"]["doute"]; journal(f"  ⚠️ {trop:.0%} de la parole à un seul personnage alors que l'on en voit plusieurs et qu'ils se répondent : qui parle n'est pas sûr")
    D["fil"]["portraits"] = {nom[p]: t for p, t in _instants(M, T, lab, out, info["sur"], info["cadres"]).items()}
    journal(f"  [équipe · casting voix] ✔ qui parle (plans de caméra + voix, ensemble) : {info['personnes']} personnages, {n} réplique(s) "
            f"corrigée(s) ou coupée(s), {info['doute']:.0%} de la parole incertaine")
    return n


def seul_a_parler(reps, D):
    """Fausse certitude (26 décembre 2026) : part de parole du plus bavard si elle est invraisemblable (90 % ou plus alors que l'original montre au
    moins deux personnes et que le dialogue est fait de questions et de réponses), sinon 0. SEUL_A_PARLER=0 pour couper."""
    if os.environ.get("SEUL_A_PARLER", "1") == "0" or int(D.get("nb_vus") or 0) < 2 or len(reps) < 8: return 0.0
    t = Counter()
    for r in reps:
        if _compte(r): t[r["p"]] += max(0.05, float(r["_fin"]) - float(r["_deb"]))
    q = sum("?" in str(r.get("t") or "") or bool(re.match(r"(attends|quoi|comment ça|pourquoi|ah ouais|c'est qui)\b", str(r.get("t") or "").lower())) for r in reps)
    part = max(t.values()) / sum(t.values()) if t else 0.0
    return part if part >= 0.9 and q >= 2 else 0.0


def points(sk):
    """Contrôle final : (points à vérifier [(texte, grave)], contrôle fait ?) d'après le compte rendu du fil."""
    f = ((sk or {}).get("doublage") or {}).get("fil")
    if not isinstance(f, dict): return [], None
    if "muet" in f: return [], False
    d = float(f.get("doute") or 0)
    flous = [str(r.get("t") or "")[:24] for r in (sk or {}).get("repliques") or [] if r.get("_certitude") is not None and r["_certitude"] < FLOU
             and not r.get("_auteur") and not r.get("_hors_champ")]            # répliques très courtes : à écouter en premier (23 décembre)
    court = [(f"répliques à vérifier (qui parle) : {', '.join('« ' + x + ' »' for x in flous[:4])}", False)] if flous else []
    return court + ([(f"qui parle reste incertain pendant {d:.0%} de la parole", d >= 0.3)] if d >= 0.12 else []), True
