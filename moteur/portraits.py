"""Portrait de chaque personnage (22 décembre 2026, idée 6 : personnages fidèles à l'original).

Avant : l'IA décrivait les personnages en regardant toute la vidéo, puis on accrochait ces descriptions aux rôles au petit bonheur
(femme blonde dessinée brune, casquette oubliée, père dessiné à 15 ans). Maintenant qu'on sait QUI est sur quel plan (moteur/fil_unique.py),
on prend UNE image nette de chaque personnage et une IA gratuite remplit une fiche à choix fermés. Un seul petit appel, fait à l'écoute ;
sans IA ou sans plan sûr : ancien fonctionnement. Ce que l'auteur choisit passe toujours avant. PORTRAITS=0 pour couper."""
import base64
import os

AGES = {"enfant": (4, 12, 9), "ado": (13, 17, 15), "adulte": (18, 59, 32), "senior": (60, 99, 68)}
COIFFURES = {"chauve": ("chauve", "chauve"), "rase": ("rase", "chauve"), "court": ("court", "carre"), "herisse": ("herisse", "carre"), "boucle": ("boucles", "boucles"),
             "afro": ("afro", "afro"), "afro_haute_dessus_plat": ("haute", "afro"), "tresses": ("tresses", "tresses"), "carre": ("court_texture", "carre"), "long": ("court_texture", "long"),
             "chignon": ("court_texture", "chignon"), "queue": ("court_texture", "queue")}
CHAPEAUX = {"casquette": "casquette", "bonnet": "bonnet", "chapeau": "chapeau", "bob": "bob", "aucun": None}
CHEVEUX = ("noir", "brun", "chatain", "blond", "roux", "gris", "blanc")


def actif(): return os.environ.get("PORTRAITS", "1") != "0"


def _outil(roles):
    import ecrire, marionnette as M, studio
    e = lambda l: {"type": "string", "enum": list(l)}
    fiche = ecrire._schema({"n": {"type": "integer"}, "net": {"type": "boolean"}, "genre": e(("homme", "femme")), "age": e(AGES), "coiffure": e(COIFFURES),
                            "couleur_cheveux": e(CHEVEUX), "barbe": {"type": "boolean"}, "lunettes": {"type": "boolean"}, "chapeau": e(CHAPEAUX),
                            "couleur_chapeau": e(studio.NOMS_COULEURS), "haut": e(M.HAUTS[:22]), "couleur_haut": e(studio.NOMS_COULEURS)}, ["n", "net", "genre", "age"])
    return {"name": "portraits", "description": "Une fiche par image.", "input_schema": ecrire._schema({"portraits": {"type": "array", "items": fiche}}, ["portraits"])}


def images(video, instants):
    import cv2
    c = cv2.VideoCapture(video); out = {}
    for r, t in instants.items():
        c.set(cv2.CAP_PROP_POS_MSEC, float(t) * 1000); ok, im = c.read()
        if not ok: continue
        h, w = im.shape[:2]; k = min(1.0, 640 / max(h, w)); im = cv2.resize(im, (int(w * k), int(h * k)), interpolation=cv2.INTER_AREA)
        ok, j = cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 82])
        if ok: out[r] = j.tobytes()
    c.release(); return out


def prendre(sk, video, journal=print):
    """sk["doublage"]["portraits"] = {rôle: fiche}. Renvoie le nombre de portraits."""
    D = sk.get("doublage") or {}; instants = (D.get("fil") or {}).get("portraits") or {}
    if not actif() or len(instants) < 2: return 0
    import ecrire, reseau
    if not reseau.ia_disponible(): return 0
    im = images(video, instants); roles = list(im)
    if not roles: return 0
    contenu = []
    for k, r in enumerate(roles):
        contenu += [{"type": "text", "text": f"Image {k} :"}, {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": base64.b64encode(im[r]).decode()}}]
    contenu.append({"type": "text", "text": "Chaque image montre UN personnage d'un sketch (dessin animé ou personne filmée). Décris la personne principale de chaque image, "
                    "seulement ce que tu VOIS, en choisissant dans les listes. « net » = false si l'image ne montre personne clairement. Ne remplis pas un champ caché ou incertain."})
    r_ = ecrire._appel(reseau.claude(), None, [{"role": "user", "content": contenu}], _outil(roles), max_tokens=1500)
    out = {}
    for x in ecrire._liste((r_ or {}).get("portraits")):
        if isinstance(x, dict) and str(x.get("n")).isdigit() and int(x["n"]) < len(roles) and x.get("net") is not False:
            out[roles[int(x["n"])]] = {k: v for k, v in x.items() if k not in ("n", "net")}
    if out:
        D["portraits"] = out
        journal("  portraits d'après l'original : " + " ; ".join(f"{r} = " + ", ".join(k if v is True else str(v) for k, v in f.items() if v not in (False, None, "aucun")) for r, f in out.items()))
    return len(out)


def genres_vus(sk):
    """{rôle: "h" / "f"} quand les portraits montrent À LA FOIS un homme et une femme (23 décembre 2026 : « les hommes souffrent », un seul
    doubleur, la femme aux tresses dessinée en homme à moustache). Un acteur qui joue tous les rôles a le même genre partout : {}."""
    P = (sk.get("doublage") or {}).get("portraits") if actif() and os.environ.get("PORTRAIT_GENRE", "1") != "0" and isinstance(sk.get("doublage"), dict) else None
    g = {r: {"homme": "h", "femme": "f"}.get(str((x or {}).get("genre") or "")) for r, x in (P or {}).items() if isinstance(x, dict)}
    g = {r: v for r, v in g.items() if v}
    return g if len(set(g.values())) == 2 else {}


def age_vu(sk, role, age):
    """Âge du casting ramené dans la tranche vue sur le portrait."""
    x = AGES.get(str((((sk.get("doublage") or {}).get("portraits") or {}).get(role) or {}).get("age") or "")) if actif() else None
    if not x or (age and x[0] <= age <= x[1]) or (not age and x is AGES["adulte"]): return age   # (rien de contraire : le dialogue décide)
    return x[2]


def appliquer(sk, fiches, costumes, roles):
    """Cheveux, barbe, lunettes, couvre-chef, haut et couleur d'après le portrait. Renvoie les rôles habillés."""
    import marionnette as M, studio
    P = (sk.get("doublage") or {}).get("portraits") if actif() else None
    fait = []
    for r in roles:
        x = (P or {}).get(r)
        if not isinstance(x, dict) or r not in fiches or fiches[r].get("espece"): continue
        F, c = dict(fiches[r]), dict(costumes.get(r) or {}); homme = F.get("genre") != "f"
        # le personnage a changé de sexe par rapport à l'image (un homme qui joue une fille) : l'allure de l'acteur ne compte pas
        meme = not x.get("genre") or (x["genre"] == "homme") == homme
        if meme and x.get("coiffure") in COIFFURES: F["cheveux"] = COIFFURES[x["coiffure"]][0 if homme else 1]; c.pop("cheveux", None)
        if meme and x.get("couleur_cheveux") in CHEVEUX:
            import fiche_tournage as FT
            F["c_cheveux"] = c["c_cheveux"] = tuple(FT.COULEURS_CHEVEUX[x["couleur_cheveux"]])
        det = [d for d in c.get("details") or ()]
        if meme and isinstance(x.get("barbe"), bool):
            F["barbe"] = "trois_jours" if x["barbe"] and homme and int(F.get("age") or 30) >= 16 else ""
            det = [d for d in det if d not in ("barbe", "barbe_courte", "barbe_pleine", "bouc", "favoris", "moustache")]
        if isinstance(x.get("lunettes"), bool):
            F["lunettes"] = (F.get("lunettes") or "rondes") if x["lunettes"] else ""
            if not x["lunettes"]: det = [d for d in det if d not in ("lunettes_vue", "lunettes_soleil")]
        c["details"] = tuple(det)
        libre = not c.get("metier") and (not c.get("tenue") or c.get("tenue") in studio.TENUES_DEVINEES)
        if libre and meme and x.get("haut") in M.HAUTS and not (homme and x["haut"] in ("robe", "blouse")):
            c["haut"] = x["haut"]; c.pop("tenue", None); c.pop("motif", None)
        if libre and x.get("couleur_haut") in studio.NOMS_COULEURS:
            c["c_haut"] = studio.NOMS_COULEURS[x["couleur_haut"]]; c["c_motif"] = M._fonce(c["c_haut"], 0.72)
        if libre and x.get("chapeau") in CHAPEAUX:
            if CHAPEAUX[x["chapeau"]]: c["chapeau"] = CHAPEAUX[x["chapeau"]]; c["c_chapeau"] = studio.NOMS_COULEURS.get(str(x.get("couleur_chapeau") or ""), (60, 60, 70))
            else: c.pop("chapeau", None)
        fiches[r], costumes[r] = F, c; fait.append(r)
    return fait
