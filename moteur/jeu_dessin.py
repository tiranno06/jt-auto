"""Expressions lues sur les DESSINS ANIMÉS d'origine (choix de l'auteur du 23 novembre 2026, idée 14). Le jeu copié sur l'original
(moteur/jeu_original.py, MediaPipe) ne lit que les vraies personnes : sur un dessin animé (la plupart de nos sons : vignianimation,
yan_animation0, kodanimation…) il ne recopiait rien. Ici, Gemini regarde une image de l'original au milieu de chaque réplique (14 au
plus, en UN seul appel) et dit, pour le personnage de gauche et celui de droite : qui parle, son émotion et sa force (1-3).
Le côté de chaque rôle se déduit de « qui parle » (le personnage qui dit la réplique). Résultat : sk["_jeu_dessin"] =
{rôle: [[début, fin, émotion, force]…]} ; `appliquer` (cartoon.pose) joue cette émotion sur nos personnages, celui qui parle ET celui
qui écoute, seulement si rien de fort n'est déjà joué (l'original nuance, il ne casse jamais le jeu choisi). JEU_DESSIN=0 pour couper."""
import os

EMOS = {"joie": "joie", "rire": "rire", "colere": "colere", "cri": "cri", "triste": "pleurs", "peur": "panique", "surprise": "choc",
        "choc": "choc", "gene": "gene", "sceptique": "sceptique", "degout": "sceptique", "ennui": "blase", "fier": "fier", "amour": "amour",
        "neutre": None}

QUESTION = """Voici {n} images tirées d'un dessin animé TikTok (un dialogue), numérotées de 0 à {m} dans l'ordre. Pour CHAQUE image, dis
qui parle (le personnage de gauche ou de droite : bouche ouverte, il s'adresse à l'autre) et l'expression du visage de chaque
personnage. Émotions possibles : joie, rire, colere, cri, triste, peur, surprise, gene, sceptique, degout, ennui, fier, amour, neutre.
Force : 1 (légère) à 3 (très forte). Réponds en JSON : {{"images": [{{"i": 0, "parle": "gauche|droite|?",
"gauche": {{"emotion": "...", "force": 1}}, "droite": {{"emotion": "...", "force": 1}}}}, ...]}}. S'il n'y a qu'un personnage, mets
"droite" à null."""


def actif(): return os.environ.get("JEU_DESSIN", "1") != "0"


def choisir_repliques(reps, n=14):
    ok = [(k, r) for k, r in enumerate(reps) if r.get("p") not in (None, "narrateur") and not r.get("_hors_champ")
          and r.get("_deb") is not None and float(r["_fin"]) - float(r["_deb"]) >= 0.8]
    if len(ok) <= n: return ok
    pas = len(ok) / n
    return [ok[int(j * pas)] for j in range(n)]


def interpreter(rep, choisies):
    """Réponse de l'IA -> {rôle: [[deb, fin, émotion, force]]}. Deux personnages à l'image : le côté de chaque rôle = vote « qui parle ». Un seul à
    l'image (26 décembre : l'original filmé en gros plans tour à tour ne donnait jamais rien) : c'est celui qui dit la réplique, si l'IA le voit parler."""
    images = (rep or {}).get("images") if isinstance(rep, dict) else None
    if not isinstance(images, list): return {}
    lues, seuls = [], []
    for x in images:
        try: i = int(x.get("i"))
        except (AttributeError, TypeError, ValueError): continue
        if not 0 <= i < len(choisies): continue
        deux = isinstance(x.get("gauche"), dict) and isinstance(x.get("droite"), dict)
        (lues if deux else seuls).append((i, x))
    vote = {}                                                              # (rôle, côté) -> voix
    for i, x in lues:
        cote = str(x.get("parle") or "").lower()
        if cote in ("gauche", "droite"):
            role = choisies[i][1]["p"]; vote[(role, cote)] = vote.get((role, cote), 0) + 1
    roles = sorted({r["p"] for _, r in choisies}); cote_de = {}
    if len(roles) == 2:
        a, b = roles
        direct = vote.get((a, "gauche"), 0) + vote.get((b, "droite"), 0)
        inverse = vote.get((a, "droite"), 0) + vote.get((b, "gauche"), 0)
        if max(direct, inverse) >= 3 and max(direct, inverse) >= 2 * min(direct, inverse):   # côtés pas nets : rien
            cote_de = {a: "gauche", b: "droite"} if direct >= inverse else {a: "droite", b: "gauche"}
    out = {}
    def noter(i, role, e):
        r = choisies[i][1]; emo = EMOS.get(str((e or {}).get("emotion") or "").lower().strip())
        if not emo: return
        try: force = max(1, min(3, int((e or {}).get("force") or 1)))
        except (TypeError, ValueError): force = 1
        out.setdefault(role, []).append([round(float(r["_deb"]), 2), round(float(r["_fin"]), 2), emo, force])
    for i, x in lues:
        for role, cote in cote_de.items(): noter(i, role, x.get(cote))
    for i, x in seuls:
        cote = "gauche" if isinstance(x.get("gauche"), dict) else "droite"
        if isinstance(x.get(cote), dict) and str(x.get("parle") or "").lower() == cote: noter(i, choisies[i][1]["p"], x[cote])
    return out


def _autre_ia(video, choisies, q):
    """Gemini muet (4 sons sur 6 de la réserve le 26 décembre) : une autre IA gratuite regarde les mêmes instants, en planches numérotées.
    JEU_AUTRE_IA=0 pour couper."""
    if os.environ.get("JEU_AUTRE_IA", "1") == "0": return None
    import base64, controle, ecrire, reseau
    if not reseau.ia_disponible(): return None
    T = [(float(r["_deb"]) + float(r["_fin"])) / 2 for _, r in choisies]
    cont = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": base64.b64encode(p).decode()}} for p in controle.planches(video, T)]
    cont.append({"type": "text", "text": q.replace(f"numérotées de 0 à {len(T) - 1}", f"numérotées de 1 à {len(T)} (pastille rouge)")})
    e = {"type": "object", "properties": {"emotion": {"type": "string", "enum": list(EMOS)}, "force": {"type": "integer"}}, "required": ["emotion", "force"]}
    r = ecrire._appel(reseau.claude(exclure=("gemini",)), None, [{"role": "user", "content": cont}], {
        "name": "expressions", "description": "Qui parle et l'expression de chaque visage, image par image.", "input_schema": {"type": "object", "properties": {
            "images": {"type": "array", "items": {"type": "object", "properties": {"i": {"type": "integer"}, "parle": {"type": "string"}, "gauche": e, "droite": e},
                                                  "required": ["i", "parle"]}}}, "required": ["images"]}}, max_tokens=2500)
    if not isinstance(r, dict) or not isinstance(r.get("images"), list): return None
    return {"images": [dict(x, i=int(x["i"]) - 1) for x in r["images"] if isinstance(x, dict) and str(x.get("i")).isdigit()]}


def extraire(video, reps, journal=print, regarder=None):
    if not actif() or not video or not os.path.exists(video): return {}
    choisies = choisir_repliques(reps)
    if len(choisies) < 4: return {}
    import cv2
    cap = cv2.VideoCapture(video); ims = []
    for _, r in choisies:
        cap.set(cv2.CAP_PROP_POS_MSEC, 1000 * (float(r["_deb"]) + float(r["_fin"])) / 2)
        ok, im = cap.read()
        if not ok: cap.release(); return {}
        ims.append(cv2.cvtColor(im, cv2.COLOR_BGR2RGB))
    cap.release()
    q = QUESTION.format(n=len(ims), m=len(ims) - 1); qui = "Gemini"
    rep = (regarder or (lambda ims_, q_: __import__("fiche_tournage")._gemini_images(ims_, q_, timeout=120)))(ims, q)
    if not isinstance(rep, dict) and not regarder:
        qui = "une autre IA (Gemini muet)"
        try: rep = _autre_ia(video, choisies, q)
        except Exception as e: __import__("pannes").avale(e)
    out = interpreter(rep, choisies)
    if out: journal(f"  jeu du dessin animé lu par {qui} : {', '.join(f'{r} {len(l)} expression(s)' for r, l in out.items())}")
    elif not isinstance(rep, dict): journal("  jeu du dessin animé : aucune IA n'a pu lire les expressions (rien de recopié)")
    else: journal("  jeu du dessin animé : expressions neutres ou côtés pas nets (rien de recopié)")
    return out


def appliquer(p, jeu, role, tm, parle):
    """Émotion vue dans le dessin animé d'origine, si rien de fort n'est déjà joué (modifie p)."""
    if not jeu or p.get("emo") not in (None, "neutre", "ecoute"): return
    for deb, fin, emo, force in jeu.get(role) or ():
        if deb - 0.2 <= tm <= fin + 0.2:
            if parle or force >= 2 or emo in ("joie", "rire", "sceptique", "gene", "choc"):   # celui qui écoute : réactions nettes seulement
                p["emo"] = emo
            return
