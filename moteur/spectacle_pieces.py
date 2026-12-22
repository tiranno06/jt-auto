"""Découpe les peintures du style « spectacle » en pièces animables (22 décembre 2026) : fond vert effacé, bras séparés du buste, manche
mise à plat (elle sera recourbée le long du vrai geste), visage lissé, repères mesurés. Sert à remplir le dossier panoplie/.
    python moteur/spectacle_pieces.py dossier_des_peintures"""
import json, os, sys
import cv2, numpy as np
import spectacle_catalogue as C
A = np.float32
DOSSIER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "panoplie")


def detoure(img):
    """BGR uint8 sur fond vert -> RGBA float (couleurs simples, reflets verts neutralisés)."""
    a = img.astype(A) / 255; b, g, r = a[..., 0], a[..., 1], a[..., 2]; v = g - np.maximum(r, b)
    ref = np.median(v[:12].ravel()); ref = max(0.35, float(ref))
    m = 1 - np.clip((v - 0.12 * ref) / (0.62 * ref), 0, 1); g2 = np.where(v > 0.0, np.maximum(r, b) + np.minimum(v, 0.0), g)
    fort = (v > 0.02) & (cv2.erode((m > 0.97).astype(np.uint8), np.ones((9, 9))) > 0)                # vert voulu à l'intérieur (peau de zombie…) : gardé
    g2 = np.where(fort, g, g2); o = np.dstack([r, g2, b])
    nb, l, s, _ = cv2.connectedComponentsWithStats((m > 0.5).astype(np.uint8))
    if nb > 1:
        gros = s[1:, 4].max(); ok = np.isin(l, [i for i in range(1, nb) if s[i, 4] > 0.004 * gros]); m = m * (cv2.dilate(ok.astype(np.uint8), np.ones((3, 3))) > 0)
    return np.dstack([o, m]).astype(A)


def cadre(a, marge=2):
    y, x = np.where(a[..., 3] > 0.5); h, w = a.shape[:2]
    if not len(y): return a, 0, 0
    y0, y1, x0, x1 = max(0, y.min() - marge), min(h, y.max() + 1 + marge), max(0, x.min() - marge), min(w, x.max() + 1 + marge); return a[y0:y1, x0:x1], x0, y0


def _ombre_au_sol(a):
    """L'ombre grise peinte sous les chaussures (le robot dessine la sienne)."""
    h = a.shape[0]; m = a[..., 3]; bas = m[int(0.9 * h):]; return a


def corps(a):
    """(buste + jambes, manche à plat 64 x 256, repères). Lève une erreur si les bras ne se trouvent pas."""
    m = a[..., 3] > 0.5; h, w = m.shape; larg = m.sum(1); ys = np.where(larg > 0)[0]; y0, y1 = ys[0], ys[-1]; H = y1 - y0
    xs = np.where(m[y0 + int(0.55 * H):y1].any(0))[0]
    haut = larg[y0:y0 + int(0.55 * H)]; bras = np.where(haut > 0.62 * haut.max())[0]                       # lignes traversées par les deux bras
    if haut.max() < 0.55 * w or not len(bras): raise ValueError("bras introuvables")
    ya, yb = y0 + bras[0], y0 + bras[-1]; yt = min(y1, yb + int(0.05 * H))
    ligne = np.where(m[yt])[0]; cx = (np.where(m[ya:yb].any(0))[0][[0, -1]].mean() + ligne.mean()) / 2
    def bords(y):
        x = int(cx); l = x
        while l > 0 and m[y, l - 1]: l -= 1
        r = x
        while r < w - 1 and m[y, r + 1]: r += 1
        return l, r
    L = [bords(y) for y in range(yt, min(y1, yt + int(0.10 * H)))]; xl, xr = np.median([p[0] for p in L]), np.median([p[1] for p in L]); lt = xr - xl
    if not 0.10 * H < lt < 0.75 * H: raise ValueError(f"buste mal mesuré ({lt / H:.2f})")
    out = a.copy(); Y, X = np.mgrid[0:h, 0:w].astype(A); retrait = 0.04 * lt
    k = np.clip((Y - y0) / max(1, yt - y0), 0, 1); lim = 0.06 * lt * (1 - k)                                  # épaule un peu rentrée en haut, arrondie
    dg, dd = X - (xl + retrait * 0 + lim), (xr - lim) - X; dedans = np.minimum(dg, dd); zone = (Y < yt)
    ink = np.clip(1 - np.abs(dedans - 1.5) / 2.2, 0, 1) * zone; out[..., :3] *= (1 - 0.85 * ink)[..., None]
    out[..., 3] *= np.where(zone, np.clip(dedans + 0.5, 0, 1), 1)
    def manche(sens):
        xe = int(xl - 1) if sens < 0 else int(xr + 1); col = range(xe, -1, -1) if sens < 0 else range(xe, w); P = []
        for x in col:
            y = np.where(m[ya - 4 if ya > 4 else 0:yb + 4, x])[0]
            if len(y) < 4:
                if len(P) > 20: break
                continue
            y = y + max(0, ya - 4); P.append((x, y[0], y[-1]))
        if len(P) < 30: raise ValueError("manche trop courte")
        P = np.array(P, float); n = len(P)
        from scipy.ndimage import gaussian_filter1d as G
        ha, ba = G(P[:, 1], 3), G(P[:, 2], 3); ep = ba - ha
        # la main : au bout, on coupe au poignet (endroit le plus mince des 35 derniers %)
        d = int(0.62 * n); fin = d + int(np.argmin(ep[d:int(0.9 * n)])) if int(0.9 * n) > d + 3 else n; fin = max(int(0.55 * n), fin)
        u = np.linspace(int(0.06 * n), fin - 1, 256); v = np.linspace(-1.06, 1.06, 64)[:, None]
        hx = np.interp(u, np.arange(n), P[:, 0])[None]; hm = np.interp(u, np.arange(n), (ha + ba) / 2)[None]; he = np.interp(u, np.arange(n), ep / 2)[None]
        s = cv2.remap(np.dstack([a[..., :3] * a[..., 3:], a[..., 3]]), np.repeat(hx, 64, 0).astype(A), (hm + v * he).astype(A), cv2.INTER_LINEAR); s[..., :3] /= np.maximum(s[..., 3:], 0.02)
        return s, he[0] / he[0].max(), n
    s, prof, n = manche(-1)
    cou = max(0, int(ya - 0.05 * H)); out[:cou, :, 3] = 0                                                  # tête vide parfois peinte au-dessus du col : enlevée
    c, x0, y0_ = cadre(out); return c, s, dict(cx=float((xl + xr) / 2 - x0), lt=float(lt), ep=float(yb - ya), profil=[round(float(z), 3) for z in prof[::16]], col=float(ya - y0_))


def _peau(a):
    """Pixels de peau d'un visage : la grande plage claire au milieu."""
    h, w = a.shape[:2]; r, g, b = a[..., 0], a[..., 1], a[..., 2]; l = a[..., :3].mean(2)
    c = a[int(0.55 * h):int(0.75 * h), int(0.42 * w):int(0.58 * w)]; ref = np.median(c[c[..., 3] > 0.9][:, :3], axis=0) if (c[..., 3] > 0.9).any() else np.array([.95, .75, .6])
    d = np.abs(a[..., :3] / np.maximum(l, 0.05)[..., None] - ref / max(0.05, ref.mean())).sum(2)
    m = ((d < 0.42) & (l > 0.45 * ref.mean()) & (a[..., 3] > 0.9)).astype(np.uint8); m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((9, 9)))
    nb, lab, st, _ = cv2.connectedComponentsWithStats(m); j = lab[int(0.62 * h), w // 2]
    if not j and nb > 1: j = 1 + int(np.argmax(st[1:, 4]))
    return (lab == j) & (j > 0), ref


def tete(a, humain=True):
    c, _, _ = cadre(a); h, w = c.shape[:2]; m, ref = _peau(c)
    if m.sum() < 0.08 * h * w: raise ValueError("visage introuvable")
    y, x = np.where(m); bas = np.percentile(y, 99.5); hl = [np.ptp(np.where(m[k])[0]) + 1 for k in range(int(np.percentile(y, 45)), int(np.percentile(y, 80))) if m[k].sum() > 5]
    lv = float(np.median(hl)); lv = 0.72 * w if lv > 0.77 * w else lv; cx = float(np.median([np.where(m[k])[0][[0, -1]].mean() for k in range(int(np.percentile(y, 45)), int(np.percentile(y, 80))) if m[k].sum() > 5]))
    # visage bien lisse : un nez ou une bouche peints par erreur disparaissent (le robot dessine les siens)
    g = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25))); nb, lab, st, _ = cv2.connectedComponentsWithStats(1 - g)
    for j in range(1, nb):                                                   # trou au milieu de la peau : un nez, une bouche
        if st[j, 4] < 0.06 * m.sum() and st[j, 0] > 0 and st[j, 1] > 0 and st[j, 0] + st[j, 2] < w and st[j, 1] + st[j, 3] < h: g[lab == j] = 1
    Y, X = np.mgrid[0:h, 0:w].astype(A); cy = bas - 0.42 * lv; e = np.sqrt(((X - cx) / (0.40 * lv)) ** 2 + ((Y - cy) / (0.40 * lv)) ** 2); k = np.clip((1.12 - e) / 0.22, 0, 1) * cv2.GaussianBlur(cv2.erode(g, np.ones((5, 5))).astype(A), (0, 0), 2) if m.any() else 0
    # surface lisse du 2e degré ajustée sur la peau (hors traits)
    ok = m & (np.abs(c[..., :3].mean(2) - cv2.GaussianBlur(c[..., :3].mean(2), (0, 0), 0.06 * lv)) < 0.03); u, v = (X - cx) / lv, (Y - cy) / lv; B = np.stack([np.ones_like(u), u, v, u * u, v * v, u * v], -1)
    sol = np.linalg.lstsq(B[ok][::7], c[ok][::7, :3], rcond=None)[0]; lisse = np.clip(B @ sol, 0, 1).astype(A); grain = c[..., :3] - cv2.GaussianBlur(c[..., :3], (0, 0), 2)
    c = c.copy(); c[..., :3] = c[..., :3] * (1 - k[..., None]) + (lisse + 0.5 * np.clip(grain, -.03, .03)) * k[..., None]
    return c, dict(cx=cx, cy=float(cy), lv=lv, bas=float(bas), peau=[round(float(z), 3) for z in ref])


def ecrire(nom, a, taille=None, q=88):
    from PIL import Image
    os.makedirs(DOSSIER, exist_ok=True); im = Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8) if a.dtype != np.uint8 else a)
    if taille and max(im.size) > taille: k = taille / max(im.size); im = im.resize((round(im.size[0] * k), round(im.size[1] * k)), 3)
    im.save(f"{DOSSIER}/{nom}.webp", quality=q, method=6); return im.size


def tout(src, noms=None):
    fr = f"{DOSSIER}/reperes.json"; R = json.load(open(fr)) if os.path.exists(fr) else {}; rates = []
    for f in sorted(os.listdir(src)):
        n = f[:-4]
        if not f.endswith(".png") or (noms and n not in noms) or (not noms and os.path.exists(f"{DOSSIER}/{n}.webp") and os.path.getmtime(f"{DOSSIER}/{n}.webp") > os.path.getmtime(f"{src}/{f}")): continue
        im = cv2.imread(f"{src}/{f}")
        try:
            if n.startswith("d_"): ecrire(n, cv2.cvtColor(im, cv2.COLOR_BGR2RGB), q=80); R[n] = {}
            elif n.startswith("v_"): c, s, r = corps(detoure(im)); ecrire(n, c); ecrire(n + "_manche", s, q=90); R[n] = r
            elif n in C.TETES: c, r = tete(detoure(im)); ecrire(n, c, q=90); R[n] = r
            else: c, _x, _y = cadre(detoure(im)); ecrire(n, c); R[n] = {}
        except Exception as e: rates.append(f"{n} : {e}")
    R = {k: v for k, v in R.items() if os.path.exists(f"{DOSSIER}/{k}.webp")}
    json.dump(R, open(fr, "w"), separators=(",", ":")); print(len(R), "pièces ;", "ratées :", rates); return rates


if __name__ == "__main__": tout(sys.argv[1], sys.argv[2:])
