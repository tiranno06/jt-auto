"""Le « studio » du moteur cartoon : direction artistique et réalisation, sans IA (gratuit) — Claude peut les enrichir s'il est disponible.

1. bible(sk, roles) : la bible de l'épisode, propre à cette vidéo.
   Lieu de chaque scène (catalogue de decor_dessin), heure (matin, jour, soir, nuit), lumière (côté, teinte, étalonnage),
   style de décor IA, garde-robe de chaque personnage selon le lieu et son rôle dans la scène (médecin, serveur, prof…),
   figurants à l'arrière-plan, gags écrits dans le décor, ambiances (vapeur, poussière dans la lumière, pluie, neige).
   Si l'auteur (Claude) a rempli sk["studio"], ses choix sont repris après vérification (catalogues fermés) ; sinon tout est
   déduit du texte (mots-clés, ponctuation) avec une graine propre à l'épisode : deux vidéos ne se ressemblent pas.
2. realiser(ph, places, B) : le storyboard, réplique par réplique, calé sur le minutage réel du son.
   Valeur de plan (large, moyen, serré, très serré, plongée, contre-plongée, par-dessus l'épaule), mouvement de caméra
   (fixe, avancée lente, recul, travelling, caméra à l'épaule, zoom choc), geste, réaction de celui qui écoute,
   regard caméra (façon « The Office ») sur les silences gênants.
3. moments(ph) : ce que dit le son (silences, cris, rires) pour caler les réactions et la caméra.
4. emotion_texte(texte, niveau) : émotion devinée sans indication de jeu (doublage sans Claude).
5. memoire : ce qui a été tourné (lieu, heure, plans) dans episodes/studio_memoire.json, pour varier d'une vidéo à l'autre."""
import hashlib, json, os, re
import numpy as np

import decor_dessin as DD
import marionnette as M

MOMENTS = ("matin", "jour", "soir", "nuit")
PLANS = ("large", "moyen", "serre", "tres_serre", "plongee", "contre_plongee", "epaule")
MOUVEMENTS = ("fixe", "avance", "recul", "travelling", "epaule", "zoom_choc", "vertige")
REACTIONS = ("aucune", "regard_camera", "yeux_au_ciel", "sceptique", "choc", "rire", "gene", "soupir", "facepalm", "bras_croises")
STYLES_IA = {                                                              # ajouté à la description du décor envoyée à SDXL
    "matin": "soft pink morning light", "jour": "bright daylight", "soir": "warm golden evening light, lamps on",
    "nuit": "night, dark blue ambience, warm lamp light"}
ETALONNAGE = {"matin": (1.02, 0.99, 0.97), "jour": (1.0, 1.0, 1.0), "soir": (1.03, 0.99, 0.94), "nuit": (0.9, 0.93, 1.04)}
LUMIERE_LIEU = {"salon": -1, "cuisine": -1, "bureau": -1, "cabinet_medical": 1, "bar": 1, "chambre": 1, "salle_sport": -1,
                "magasin": -1, "classe": 1, "rue": -1, "restaurant": 1}

# gestes : (bras gauche, bras droit) en angles épaule / coude (0 = vers le bas, positif = vers l'extérieur droit), formes des mains
GESTES = {
    "croises":       (((22, 72), (-22, -72)), ("poing", "poing")),            # bras croisés : blasé, fier, « j'attends »
    "haussement":    (((-45, -85), (45, 85)), ("paume", "paume")),            # « bah quoi ? »
    "desespoir":     (((-165, -45), (165, 45)), ("ouverte", "ouverte")),      # bras levés vers la tête
    "pointe_d":      (((-18, 8), (98, -6)), ("ouverte", "index")),            # accusation vers la droite
    "pointe_g":      (((-98, 6), (18, -8)), ("index", "ouverte")),
    "poing":         (((-18, 8), (150, -130)), ("ouverte", "poing")),         # victoire, colère
    "mains_hanches": (((-40, 95), (40, -95)), ("poing", "poing")),
    "facepalm":      (((-18, 8), (160, 52)), ("ouverte", "paume")),           # main sur le visage
    "gratte_tete":   (((-18, 8), (165, 35)), ("ouverte", "ouverte")),         # perplexe
    "menton":        (((22, 72), (150, 70)), ("poing", "poing")),             # il réfléchit, main au menton
    "stop":          (((-18, 8), (100, -40)), ("ouverte", "paume")),          # « stop ! », « attends »
    "pouce":         (((-18, 8), (120, -95)), ("ouverte", "pouce")),          # « nickel »
    "compte":        (((-60, -50), (60, 70)), ("index", "paume")),            # il compte sur ses doigts
    "bras_ouverts":  (((-110, -20), (110, 20)), ("paume", "paume")),          # accueil, évidence
    "telephone":     (((-18, 8), (140, 95)), ("ouverte", "poing")),           # main à l'oreille
    "supplie":       (((-60, 75), (60, -75)), ("ouverte", "ouverte")),        # mains jointes
    "explique":      (((-60, -40), (70, -50)), ("paume", "index")),
    "poches":        (((-22, 40), (22, -40)), ("poche", "poche")),            # mains dans les poches : tranquille, gêné, blasé (P2)
    "appuye":        (((-18, 8), (22, -40)), ("ouverte", "poche")),           # déhanché, une main dans la poche
    "pianote":       (((-8, 100), (8, -100)), ("ouverte", "ouverte")),        # il pianote sur son téléphone, tête baissée
    "volant":        (((-32, 80), (32, -80)), ("ouverte", "ouverte")),        # assis au volant (voiture)
    # P9 (audit du 18 décembre 2026) : actions du gag tirées des mots (ACTIONS=0 pour couper)
    "ventre":        (((-35, 110), (35, -110)), ("ouverte", "ouverte")),      # il se tient le ventre (trop mangé, mal au ventre, fou rire)
    "cache_yeux":    (((-160, -40), (160, 40)), ("paume", "paume")),          # mains sur les yeux : « je regarde pas »
    "retient":       (((-18, 8), (85, -25)), ("ouverte", "ouverte")),         # bras tendu vers l'autre : « attends, reste là »
}
POSES = {k: v[0] for k, v in GESTES.items()}


AGES_MOTS = {"bebe": 1, "bébé": 1, "enfant": 8, "petit": 8, "gamin": 9, "ado": 15, "adolescent": 15, "jeune": 22, "adulte": 35,
             "senior": 70, "vieux": 75, "vieille": 75, "age": 70, "âgé": 70, "âgée": 70, "grand-pere": 75, "grand-mere": 75}


def age_num(v, defaut=30):
    """Âge en nombre (audit du 19 décembre 2026 : une IA écrivait « enfant » au lieu d'un âge et le compte rendu plantait :
    « could not convert string to float: 'enfant' »)."""
    if v in (None, ""): return defaut
    try: return float(v)
    except (TypeError, ValueError): pass
    t = str(v).lower().strip()
    m = re.search(r"\d+", t)
    if m: return float(m.group(0))
    return float(next((a for k, a in AGES_MOTS.items() if k in t), defaut))

def _h(*xs):
    return int(hashlib.md5("|".join(map(str, xs)).encode()).hexdigest()[:8], 16)

# ------------------------------------------------------------------ intonation (hauteur et énergie de la voix)
def espacement_formants(a, sr=22050):
    """Timbre de la voix : espacement moyen des formants (Hz), lié à la longueur du conduit vocal ; ~930-1020 voix d'homme,
    ~1130-1180 voix de femme, que la voix soit grave, aiguë ou criée (la HAUTEUR, elle, monte quand un homme crie ou quand la voix
    d'un dessin animé est accélérée : c'est ce qui donnait un corps de femme à une voix d'homme). None si pas assez de voix."""
    from scipy.linalg import solve_toeplitz
    from scipy.signal import resample_poly, lfilter
    a = np.asarray(a, np.float64)
    if len(a) < sr * 0.8: return None
    x = resample_poly(a, 10000, sr) if sr != 10000 else a; sr2 = 10000
    x = lfilter([1, -0.63], [1], x)                                         # pré-accentuation
    N, hop, p = 250, 100, 12
    seuil = np.percentile(np.abs(x), 90) * 0.15
    vals = []
    for i in range(0, len(x) - N, hop):
        f = x[i:i + N] * np.hamming(N)
        if np.sqrt(np.mean(f ** 2)) < seuil: continue
        r = np.correlate(f, f, "full")[N - 1:N + p]
        if r[0] <= 0: continue
        try: A = solve_toeplitz(r[:p], -r[1:p + 1])
        except Exception: continue
        rac = np.roots(np.concatenate([[1], A])); rac = rac[np.imag(rac) > 0]
        fr = np.angle(rac) * sr2 / (2 * np.pi); bw = -sr2 / np.pi * np.log(np.abs(rac) + 1e-12)
        F = np.sort(fr[(fr > 200) & (fr < 4500) & (bw < 500)])
        if len(F) < 4: continue
        d = float(np.median([F[k] / (k + 0.5) for k in range(4)]))
        if 700 < d < 1600: vals.append(d)
    return float(np.median(vals)) if len(vals) > 20 else None


def genre_timbre(esp):
    """Espacement des formants -> « h », « f » ou None (zone de doute 1060-1100 Hz). Réglé sur les voix des vidéos de la chaîne."""
    if not esp: return None
    return "h" if esp < 1060 else "f" if esp > 1100 else None


GENRES_TXT = {"h": "h", "f": "f", "homme": "h", "m": "h", "male": "h", "man": "h", "garcon": "h", "garçon": "h",
              "femme": "f", "female": "f", "woman": "f", "fille": "f", "w": "f"}


def prosodie(a, sr=22050, fps=30):
    """Hauteur de la voix (Hz, 0 quand elle ne chante pas : consonnes, silences) et énergie, image par image (1/30 s)."""
    a = np.asarray(a, np.float32); hop = sr // fps; n = max(1, len(a) // hop); N = 1024
    f0 = np.zeros(n, np.float32); en = np.zeros(n, np.float32)
    lo, hi = sr // 420, sr // 65
    seuil = 0.08 * (np.percentile(np.abs(a), 99) + 1e-6) if len(a) else 1
    for i in range(n):
        seg = a[i * hop:i * hop + N]
        if len(seg) < N // 2: break
        seg = seg - seg.mean(); en[i] = float(np.sqrt(np.mean(seg ** 2)))
        if en[i] < seuil: continue
        X = np.fft.rfft(seg * np.hanning(len(seg)), 2 * N); ac = np.fft.irfft(np.abs(X) ** 2)[:N]
        if ac[0] <= 0: continue
        k = lo + int(np.argmax(ac[lo:hi]))
        if ac[k] > 0.35 * ac[0]: f0[i] = sr / k
    return f0, en

def intonation(f0, ref):
    """Hauteur relative à la voix habituelle du personnage (en « quarts d'octave » : +1 ≈ 3 demi-tons plus aigu), lissée et
    maintenue sur les consonnes. Renvoie (courbe par image, résumé : moyenne, étendue, montée finale)."""
    z = np.zeros(len(f0), np.float32); v = f0 > 0
    if not v.any() or not ref: return z, dict(moy=0.0, etendue=0.0, fin=0.0)
    z[v] = 12 * np.log2(f0[v] / ref) / 3
    der = 0.0
    for i in range(len(z)):                                                # on garde la dernière valeur chantée
        if v[i]: der = z[i]
        else: z[i] = der * 0.9; der = z[i]
    z = np.convolve(z, np.ones(5) / 5, "same").astype(np.float32)
    zv = z[v]; fin = float(np.mean(zv[-6:]) - np.mean(zv[max(0, len(zv) - 18):max(1, len(zv) - 6)])) if len(zv) >= 12 else 0.0
    return z, dict(moy=float(np.mean(zv)), etendue=float(np.percentile(zv, 90) - np.percentile(zv, 10)), fin=fin)

# ------------------------------------------------------------------ émotion sans indication de jeu
def emotion_texte(texte, niveau=0.5, ton=None):
    """Émotion devinée d'après la réplique (mots, ponctuation), le volume et l'intonation de la voix (ton = résumé d'intonation) :
    sert quand aucune indication [..] n'est donnée."""
    e = _emotion_mots(texte, niveau)
    if e != "neutre" or not ton: return e
    t = (texte or "").strip()
    if ton["moy"] > 1.0 and niveau > 0.6: return "cri" if "!" in t else ("choc" if ton["fin"] > 0.5 else "joie")   # voix haute et forte
    if ton["fin"] > 0.9 and not t.endswith("?"): return "sceptique"         # ça monte à la fin sans être une question : « ah bon… »
    if ton["etendue"] > 2.4 and niveau > 0.5: return "joie"                 # voix très mélodieuse, animée
    if ton["moy"] < -0.7 and niveau < 0.45: return "blase"                  # voix basse et molle
    return "neutre"

def _emotion_mots(texte, niveau=0.5):
    t = (texte or "").lower(); fort = niveau > 0.75
    if re.search(r"\b((ha|hi|hé)( ?(ha|hi|hé))+|mdr|ptdr|lol|je rigole)\b", t): return "rire"
    if re.search(r"\b(d[ée]sol[ée]|pardon|oups|euh+|bah? euh|enfin\b.*\benfin)", t): return "gene"
    if re.search(r"(non mais|t'es s[ée]rieux|c'est pas possible|j'en ai marre|ras le bol|n'importe quoi|tais[- ]toi|d[ée]gage)", t): return "colere" if not fort else "cri"
    if re.search(r"\b(quoi ?\?!|hein ?\?!|comment ?\?!|oh l[àa]|mon dieu|c'est pas vrai|s[ée]rieux ?\?)", t) or re.search(r"\?!|!\?", t): return "choc"
    if re.search(r"\b(g[ée]nial|trop bien|incroyable|youpi|enfin|g[ae]gn[ée]|yes|trop fort|j'adore)\b", t) and "!" in t: return "joie"
    if re.search(r"\b(j'te jure|tu crois|vraiment \?|ah bon|mouais|c'est [çc]a)\b", t): return "sceptique"
    if re.search(r"\b(je t'aime|mon c(oe|œ)ur|mon amour|je suis amoureu)", t): return "amour"
    if re.search(r"\b(pff+|bof|bon\.|super\.|tant pis|laisse tomber)\b", t) or t.rstrip().endswith("..."): return "blase"
    if re.search(r"\b(j'ai peur|au secours|vite|on va mourir|panique)\b", t): return "panique"
    if re.search(r"\b(snif|ouin|je pleure|c'est triste)\b", t): return "pleurs"
    if "!" in t and fort: return "cri"
    return "neutre"

def geste(texte, emo, k=0):
    """Geste choisi d'après la réplique (ponctuation, mots) quand l'émotion n'impose rien."""
    t = (texte or "").lower()
    if os.environ.get("ACTIONS", "1") != "0":                             # P9 : actions du gag
        if re.search(r"(mal au ventre|trop mang|j'ai faim|ventre|j'ai trop bouff|indigestion)", t): return "ventre"
        if re.search(r"(je (ne )?(veux|peux) pas (voir|regarder)|je regarde pas|cache[- ]toi les yeux|ferme les yeux|j'ose pas regarder)", t): return "cache_yeux"
        if re.search(r"\b(reste l[àa]|pars pas|ne pars pas|reviens|me laisse pas|attends[- ]moi)\b", t): return "retient"
    if re.search(r"\b(message|texto|sms|insta|snap|whatsapp|story|tiktok|j'[ée]cris|je poste|notif)", t): return "pianote"
    if emo in ("blase", "fier"): return ("croises", "mains_hanches", "poches")[k % 3]
    if emo in ("pleurs", "panique"): return "desespoir"
    if emo == "gene": return "gratte_tete"
    if emo == "sceptique": return ("menton", "croises", "appuye")[k % 3]
    if re.search(r"\b(tranquille|t'inqui[èe]te|bof|osef|cool|pas grave|relax)\b", t): return "poches" if k % 2 else "appuye"
    if emo in ("colere", "cri") and "!" in t: return "pointe"
    if re.search(r"\b(stop|attends|arr[êe]te|calme[- ]toi|doucement)\b", t): return "stop"
    if re.search(r"\b(t[ée]l[ée]phone|allo|all[ôo]|appelle)\b", t): return "telephone"
    if re.search(r"\b(un|deux|trois|premi[èe]rement|d'abord|ensuite)\b.*\b(deux|trois|quatre|ensuite|puis)\b", t): return "compte"
    if re.search(r"\b(s'il te pla[îi]t|s'il vous pla[îi]t|pitié|je t'en supplie)\b", t): return "supplie"
    if re.search(r"\b(nickel|parfait|ok|d'accord|top|carr[ée])\b", t) and not t.rstrip().endswith("?"): return "pouce"
    if re.search(r"\b(toi|tu|t'|vous)\b", t) and "!" in t: return "pointe"
    if t.rstrip().endswith("?") and re.search(r"\b(quoi|pourquoi|comment|hein)\b", t): return "haussement"
    if re.search(r"\b(bienvenue|voil[àa]|regarde|tadam)\b", t): return "bras_ouverts"
    if re.search(r"\b(gagn[ée]|yes|enfin|trop fort)\b", t): return "poing"
    if re.search(r"\b(c'est (simple|facile)|en fait|parce que|tu vois)\b", t) and len(t) > 30: return "explique"
    if re.search(r"\b(oh non|la honte|pas possible)\b", t): return "facepalm"
    return None

# ------------------------------------------------------------------ garde-robe
PALETTE = [(220, 80, 70), (70, 120, 190), (90, 160, 110), (240, 180, 60), (150, 90, 170), (240, 130, 70), (60, 70, 100),
           (200, 200, 205), (120, 90, 60), (230, 140, 170), (60, 150, 160), (170, 50, 70)]
BAS_PALETTE = [(70, 100, 150), (50, 55, 70), (120, 100, 80), (90, 90, 100), (150, 130, 100), (40, 40, 48)]

# tenue « métier » du personnage qui mène la scène dans un lieu donné (les autres sont en tenue de ville)
METIERS = {
    "cabinet_medical": dict(haut="blouse", bas="pantalon", c_bas=(90, 100, 120), chaussures="ville", c_chaussures=(240, 240, 240), details=("stethoscope", "badge", "stylos")),
    "bureau": dict(haut="costume", c_haut=(60, 65, 90), bas="pantalon", c_bas=(60, 65, 90), chaussures="ville", c_chaussures=(40, 30, 25), details=("cravate", "badge", "montre")),
    "bar": dict(haut="chemise", c_haut=(30, 30, 36), bas="pantalon", c_bas=(30, 30, 36), chaussures="ville", c_chaussures=(30, 30, 30), details=("noeud_pap",)),
    "restaurant": dict(haut="tablier", c_haut=(250, 250, 250), c_tablier=(40, 40, 48), bas="pantalon", c_bas=(40, 40, 48), chaussures="ville", c_chaussures=(30, 30, 30), details=("noeud_pap",)),
    "salle_sport": dict(haut="debardeur", c_haut=(230, 60, 60), bas="short", c_bas=(40, 40, 48), chaussures="baskets", c_chaussures=(250, 250, 250), details=("montre",)),
    "magasin": dict(haut="polo", c_haut=(230, 60, 60), bas="pantalon", c_bas=(50, 55, 70), chaussures="baskets", c_chaussures=(40, 40, 48), details=("badge",)),
    "classe": dict(haut="gilet", c_haut=(150, 110, 80), c_dessous=(240, 240, 235), bas="pantalon", c_bas=(110, 100, 90), chaussures="ville", c_chaussures=(80, 50, 30), details=("lunettes_vue", "echarpe")),
    "administration": dict(haut="chemise", c_haut=(248, 248, 246), bas="pantalon", c_bas=(45, 45, 50), chaussures="ville", c_chaussures=(30, 30, 30), details=("badge", "ceinture", "lunettes_vue")),
    "cuisine": dict(haut="tablier", c_haut=(120, 160, 210), c_tablier=(250, 250, 245), bas="jean", c_bas=(70, 100, 150), chaussures="chaussons", c_chaussures=(220, 120, 140), details=()),
}
VILLE = {                                                                   # tenues de ville selon le lieu (et l'heure)
    "salle_sport": ("survetement", "debardeur"), "chambre": ("pyjama",), "bureau": ("chemise", "pull", "polo", "col_roule"),
    "bar": ("chemise", "tshirt", "pull", "blouson", "hawai", "col_roule", "veste_jean"), "restaurant": ("chemise", "pull", "robe", "col_roule"),
    "rue": ("capuche", "pull", "tshirt", "chemise", "doudoune", "blouson", "veste_jean", "maillot"),
}
CHAPEAUX_RUE = ("bonnet", "casquette", "beret", "bob", "chapeau")          # couvre-chefs de ville (dehors surtout)

# thèmes d'époque ou de métier reconnus dans le texte : la tenue de TOUS les personnages suit (comme les chaînes « toons »)
THEMES = [
    (r"pr[ée]histo|cro-?magnon|caverne|homme des cavernes|mammouth|n[ée]andert", dict(haut="tunique", c_haut=(160, 110, 60), motif="taches", c_motif=(100, 65, 35),
        bas="", chaussures="", cheveux={"h": "herisse", "f": "ondule"}, barbe="barbe")),
    (r"\b(roi|reine|versailles|marquis|marquise|comtesse|louis xi|xviii|18e si[èe]cle|r[ée]volution fran|napol[ée]on|aristo)", dict(haut="redingote", c_haut=(40, 80, 160),
        c_dessous=(235, 185, 80), bas="pantalon", c_bas=(40, 80, 160), chaussures="ville", c_chaussures=(30, 30, 30), cheveux={"h": "anglaises", "f": "anglaises"},
        robe_f=dict(haut="robe", c_haut=(240, 180, 200), motif="uni"), chapeau_h="tricorne", c_chapeau=(35, 35, 45))),
    (r"\b(police|policier|flic|gendarme|commissariat|garde à vue|contr[ôo]le d'identit)", dict(haut="uniforme", c_haut=(40, 55, 100), bas="pantalon", c_bas=(40, 55, 100),
        chaussures="ville", c_chaussures=(20, 20, 20), chapeau="casquette", c_chapeau=(40, 55, 100), un_seul=True)),
    (r"\b(chantier|ma[çc]on|btp|ouvrier)", dict(haut="tshirt", c_haut=(240, 140, 40), bas="jean", c_bas=(70, 90, 120), chaussures="bottes", c_chaussures=(90, 60, 40),
        chapeau="casque_chantier", un_seul=True)),
    (r"\b(chef cuisinier|cuisinier|top chef|p[âa]tissier|boulanger)", dict(haut="tablier", c_haut=(250, 250, 250), c_tablier=(250, 250, 250), bas="pantalon", c_bas=(50, 50, 55),
        chaussures="ville", chapeau="toque", un_seul=True)),
    (r"\b(plage|vacances|camping|tropiques|hawa[iï]|bronzer)", dict(haut="hawai", c_haut=(60, 170, 200), motif="fleurs", c_motif=(250, 120, 140), bas="short",
        c_bas=(230, 220, 190), chaussures="chaussons", chapeau="bob", c_chapeau=(240, 230, 200))),
    (r"\b(prince|princesse|ch[âa]teau|couronn)", dict(chapeau="couronne", un_seul=True)),
]

def theme(t_low):
    for motif, c in THEMES:
        if re.search(motif, t_low): return c
    return None

def appliquer_theme(c, T, genre, premier):
    """Tenue d'un personnage d'après le thème T (le premier rôle seulement pour les thèmes « un_seul » : le policier, le chef…)."""
    if not T or (T.get("un_seul") and not premier): return c
    c = dict(c)
    for k, v in T.items():
        if k in ("cheveux", "barbe", "robe_f", "chapeau_h", "un_seul"): continue
        if v == "": c.pop(k, None)
        else: c[k] = v
    if genre == "f" and T.get("robe_f"): c.update(T["robe_f"]); c.pop("chapeau", None); c["bas"] = "jupe"
    if genre == "h" and T.get("chapeau_h"): c["chapeau"] = T["chapeau_h"]
    if T.get("cheveux"): c["cheveux"] = T["cheveux"].get(genre or "h")
    if T.get("barbe") and genre == "h": c["details"] = tuple(c.get("details") or ()) + (T["barbe"],)
    return c

def tenue(perso, role_scene, lieu, moment, graine):
    """Garde-robe d'un personnage pour l'épisode : métier s'il mène la scène dans un lieu « professionnel », sinon tenue de ville."""
    rng = np.random.default_rng(graine)
    if role_scene == "metier" and lieu in METIERS:
        c = dict(METIERS[lieu]); c.setdefault("c_haut", (246, 248, 252)); c.setdefault("motif", "uni")
        if perso == "noeud" and c["bas"] == "pantalon" and rng.random() < 0.5: c["bas"] = "jupe"
        return c
    if lieu == "chambre" or (moment == "nuit" and lieu == "salon" and rng.random() < 0.6): choix = ("pyjama",)
    else: choix = VILLE.get(lieu) or ("tshirt", "pull", "chemise", "capuche", "polo", "veste_jean")
    haut = choix[int(rng.integers(len(choix)))]
    if haut == "robe" and perso != "noeud": haut = "chemise"
    c_haut = PALETTE[int(rng.integers(len(PALETTE)))]
    if haut == "veste_jean": c_haut = ((90, 130, 180), (60, 90, 140), (150, 175, 205))[int(rng.integers(3))]   # denim
    motif = "uni" if rng.random() < 0.6 else ("rayures", "carreaux", "pois")[int(rng.integers(3))]
    if haut == "pyjama": motif = ("rayures", "pois", "carreaux")[int(rng.integers(3))]
    if haut in ("capuche", "survetement", "debardeur", "veste_jean", "maillot"): motif = "uni"
    bas = "jogging" if haut in ("survetement", "capuche") and rng.random() < 0.6 else ("short" if haut == "debardeur" else
          ("jupe" if perso == "noeud" and rng.random() < 0.5 else ("jean" if rng.random() < 0.55 else "pantalon")))
    if haut == "pyjama": bas = "pantalon"
    c_bas = c_haut if haut in ("pyjama", "survetement") else BAS_PALETTE[int(rng.integers(len(BAS_PALETTE)))]
    chaus = "chaussons" if haut == "pyjama" else ("ballerines" if bas == "jupe" else ("baskets" if rng.random() < 0.6 else ("ville" if rng.random() < 0.7 else "bottes")))
    if rng.random() < 0.3 and haut in ("tshirt", "pull", "chemise", "hawai", "col_roule") and motif == "uni":     # imprimés dessinés
        motif = ("fleurs", "losanges", "chevrons", "etoiles", "palmiers")[int(rng.integers(5))] if haut != "hawai" else "fleurs"
    if haut == "hawai": motif = ("fleurs", "palmiers")[int(rng.integers(2))]
    details = []
    if rng.random() < 0.25: details.append(("sac_bandouliere", "casque_audio", "bretelles")[int(rng.integers(3))] if lieu in ("rue", "bar", "magasin") else "montre")
    if perso == "noeud" and rng.random() < 0.5: details.append("boucles_oreilles")
    if rng.random() < 0.15: details.append("bracelet")
    if haut in ("tshirt", "debardeur", "maillot", "hawai", "polo") and rng.random() < 0.25: details.append("tatouage")   # bras nus (idée 11)
    if haut in ("tshirt", "debardeur", "hawai") and rng.random() < (0.35 if perso == "noeud" else 0.12): details.append("bracelets")
    if lieu in ("rue", "bar", "magasin", "voiture") and rng.random() < 0.35:   # accessoires de la rue (P3)
        details.append(("chaine", "banane", "sac_a_dos", "ecouteurs")[int(rng.integers(4))])
    chapeau = None
    if lieu == "rue" and rng.random() < (0.6 if moment in ("matin", "soir", "nuit") else 0.35): chapeau = CHAPEAUX_RUE[int(rng.integers(len(CHAPEAUX_RUE)))]
    elif haut in ("capuche", "survetement", "doudoune") and rng.random() < 0.25: chapeau = ("bonnet", "casquette")[int(rng.integers(2))]
    if haut in ("tshirt", "capuche") and rng.random() < 0.5: details.append("logo")
    if rng.random() < 0.25: details.append("montre")
    if perso == "noeud" and rng.random() < 0.4: details.append("collier")
    if moment in ("matin", "soir") and lieu == "rue" and rng.random() < 0.5: details.append("echarpe")
    if haut == "chemise" and lieu == "bureau": details.append("cravate")
    return dict(haut=haut, c_haut=c_haut, motif=motif, c_motif=M._fonce(c_haut, 0.72) if motif != "pois" else (250, 250, 248),
                bas=bas, c_bas=c_bas, chaussures=chaus, c_chaussures=PALETTE[int(rng.integers(len(PALETTE)))] if chaus != "ville" else (50, 35, 25),
                details=tuple(details), **({"chapeau": chapeau, "c_chapeau": PALETTE[int(rng.integers(len(PALETTE)))]} if chapeau else {}),
                **({"c_dessous": (245, 245, 245)} if haut in ("blouson", "veste_jean") else {}))

def _costume_valide(c):
    """Costume proposé par Claude, ramené aux catalogues de marionnette.py (sinon None)."""
    if not isinstance(c, dict) or c.get("haut") not in M.HAUTS: return None
    def col(v, d):
        try:
            v = [int(x) for x in v][:3]; return tuple(max(0, min(255, x)) for x in v) if len(v) == 3 else d
        except (TypeError, ValueError):
            return NOMS_COULEURS.get(str(v).lower(), d)
    out = dict(haut=c["haut"], c_haut=col(c.get("c_haut"), (120, 150, 200)), motif=c.get("motif") if c.get("motif") in M.MOTIFS else "uni",
               bas=c.get("bas") if c.get("bas") in M.BAS else "jean", c_bas=col(c.get("c_bas"), (70, 100, 150)),
               chaussures=c.get("chaussures") if c.get("chaussures") in M.CHAUSSURES else "baskets", c_chaussures=col(c.get("c_chaussures"), (240, 240, 240)),
               details=tuple(d for d in (c.get("details") or []) if d in M.DETAILS)[:6])
    if c.get("chapeau") in M.CHAPEAUX: out["chapeau"] = c["chapeau"]; out["c_chapeau"] = col(c.get("c_chapeau"), (60, 60, 70))
    out["c_motif"] = col(c.get("c_motif"), M._fonce(out["c_haut"], 0.72))
    if c.get("cheveux") in M.COIFFURES: out["cheveux"] = c["cheveux"]
    if c.get("c_cheveux"): out["c_cheveux"] = col(c.get("c_cheveux"), (110, 75, 45))
    return out

NOMS_COULEURS = {"rouge": (220, 60, 60), "bleu": (60, 110, 200), "bleu marine": (40, 50, 90), "vert": (80, 160, 100), "jaune": (245, 200, 60),
                 "blond": (232, 196, 120), "chatain": (130, 85, 50), "châtain": (130, 85, 50), "brun": (70, 45, 32), "roux": (200, 100, 50),
                 "orange": (240, 130, 60), "violet": (140, 80, 170), "rose": (240, 150, 180), "noir": (40, 40, 46), "blanc": (246, 246, 246),
                 "gris": (150, 150, 158), "marron": (130, 90, 60), "beige": (220, 200, 170), "kaki": (120, 130, 80), "bordeaux": (130, 40, 60)}

# ------------------------------------------------------------------ bible de l'épisode
def bible(sk, roles):
    """Direction artistique de l'épisode (voir le docstring du module). roles : rôles dessinés (presentateur, invite, envoyee)."""
    txt_global = " ".join([str(sk.get(k) or "") for k in ("sujet", "titre_accroche", "legende")] + [str((sk.get("doublage") or {}).get("contexte") or "")]
                          + [r.get("t", "") for r in sk.get("repliques", [])])
    graine = _h(txt_global, sk.get("sujet"))
    rng = np.random.default_rng(graine)
    S = sk.get("studio") if isinstance(sk.get("studio"), dict) else {}
    V = (sk.get("doublage") or {}).get("visuel") or {}                    # ce que montre l'image de la vidéo d'origine (analyse_video)
    dec = [sc for sc in (sk.get("decoupage") or []) if sc.get("repliques")] or [{"repliques": list(range(len(sk.get("repliques", []))))}]
    t_low = txt_global.lower()
    # heure : imposée par Claude, sinon d'après le texte, sinon variée (en évitant de refaire la même que la dernière vidéo)
    moment = S.get("moment") if S.get("moment") in MOMENTS else None
    if not moment:
        if re.search(r"\b(nuit|minuit|dormir|insomnie|3 ?h du mat|cauchemar)\b", t_low): moment = "nuit"
        elif re.search(r"\b(soir|soirée|apéro|dîner|ce soir)\b", t_low): moment = "soir"
        elif re.search(r"\b(matin|réveil|petit[- ]déj|café du matin|lundi matin)\b", t_low): moment = "matin"
        elif V.get("moment") in MOMENTS: moment = V["moment"]                 # la lumière de la vidéo d'origine
        else:
            deja = memoire_recente("moment")
            choix = [m for m in ("jour", "jour", "soir", "matin") if m != deja] or ["jour"]; moment = choix[int(rng.integers(len(choix)))]
    lieux, devines = [], []                                                # devines : lieu pris faute d'indice (le métier peut le choisir)
    for k, sc in enumerate(dec):
        l = None
        if isinstance(S.get("lieux"), list) and k < len(S["lieux"]) and S["lieux"][k] in DD.LIEUX: l = S["lieux"][k]
        elif isinstance(S.get("lieux"), list) and k < len(S["lieux"]) and S["lieux"][k]:   # nom anglais ou inconnu (« hallway ») :
            l = DD.lieu_de(str(S["lieux"][k]).replace("_", " "), None)    # traduit, jamais un lieu deviné ailleurs (24 novembre)
        decor_sc = " ".join(str(sc.get(c) or "") for c in ("decor", "scene", "titre"))      # la description du décor passe avant les répliques
        lignes_sc = [sk["repliques"][i]["t"] for i in sc.get("repliques", []) if i < len(sk.get("repliques", []))]
        texte_sc = " ".join(lignes_sc[:max(1, len(lignes_sc) // 2)] * 2 + lignes_sc[max(1, len(lignes_sc) // 2):])   # le début de la scène pose le lieu
        lieux.append(l or DD.lieu_de(decor_sc, "") or DD.lieu_de(texte_sc, "") or DD.lieu_de(t_low, "salon"))
        devines.append(not l and not DD.lieu_de(decor_sc, "") and not DD.lieu_de(texte_sc, ""))
    gags = [str(g)[:80] for g in (S.get("gags") or []) if str(g).strip() and gag_dans_le_sujet(sk, str(g))][:4]
    # effets « cinéma » de l'épisode : tirés au hasard (graine de l'épisode) pour varier d'une vidéo à l'autre, mêlés au style d'avant
    cine = {k: bool(rng.random() < p_) for k, p_ in proba_cine().items()}  # les effets des vidéos qui marchent reviennent plus souvent
    if isinstance(S.get("cine"), dict): cine.update({k: bool(v) for k, v in S["cine"].items() if k in CINE_PROBA})   # choix de Claude (mode payant)
    assis = {}                                                             # qui est assis (bureau, salon, guichet…) : une chaise est dessinée avec lui
    for k_, l_ in enumerate(lieux):
        presents = [r for r in roles if any(i < len(sk.get("repliques", [])) and sk["repliques"][i]["p"] == r for i in (dec[k_].get("repliques", []) if k_ < len(dec) else []))] or roles
        if l_ in LIEUX_ASSIS and (len(roles) >= 2 or sk.get("_separes")) and rng.random() < 0.55: assis[k_] = presents[int(rng.integers(len(presents)))]
        malade = [r for r in presents if re.search(MALADE, " ".join(x.get("t", "") for x in sk.get("repliques", []) if x.get("p") == r).lower())]
        if l_ == "chambre" and malade: assis[k_] = malade[0]               # le malade est dans son lit
    meubles = {}                                                           # nouvelles poses (choix de l'auteur) : lit, canapé, volant, comptoir
    tout_txt = " ".join(str(x.get("t") or "") for x in sk.get("repliques") or []).lower() + " " + t_low
    for k_, l_ in enumerate(lieux):                                        # assis à TABLE (idée 11 du 21 novembre) : rendez-vous, resto, repas
        pres_ = [r for r in roles if any(i < len(sk.get("repliques", [])) and sk["repliques"][i]["p"] == r for i in (dec[k_].get("repliques", []) if k_ < len(dec) else []))]
        if os.environ.get("TABLE", "1") != "0" and len(pres_) >= 2 and not sk.get("_separes") and (
                l_ in ("restaurant", "salle_a_manger", "cantine", "fast_food", "kebab")
                or (l_ in ("cuisine", "bar") and re.search(TABLE_MOTS, tout_txt))):
            meubles[k_] = {r: "table" for r in pres_}; assis.pop(k_, None)
    l_vu_ = ((sk.get("doublage") or {}).get("lieu_ia") or "") if isinstance(sk.get("doublage"), dict) else ""
    for k_, l_ in enumerate(lieux):                                        # le lieu vu par Gemini (choix de l'auteur du 5 décembre, idée 13) :
        if k_ in meubles or l_ not in ("rue", "parking") or l_vu_ != "voiture" or sk.get("_separes"): continue   # contrôle routier,
        pres_ = [r for r in roles if any(i < len(sk.get("repliques", [])) and sk["repliques"][i]["p"] == r   # drive : celui qui
                                         for i in (dec[k_].get("repliques", []) if k_ < len(dec) else []))]  # conduit est AU VOLANT,
        if len(pres_) < 2: continue                                        # l'autre debout à la portière
        dehors = {r: len(re.findall(r"\b(permis|papiers|carte grise|km/?h|v[ée]hicule|sortez|circulez|contr[ôo]le|amende|points?|vitesse|monsieur l'agent)\b",
                                    " ".join(str(x.get("t") or "") for x in sk.get("repliques") or [] if x.get("p") == r).lower())) for r in pres_}
        agent = max(pres_, key=lambda r: dehors[r])
        conducteur = [r for r in pres_ if r != agent]
        if dehors[agent] >= 2 and conducteur: meubles[k_] = {conducteur[0]: "volant"}; assis.pop(k_, None)
    for k_, l_ in enumerate(lieux):
        if k_ in meubles: continue
        r_ = assis.get(k_)
        if r_: meubles[k_] = {r_: {"chambre": "lit", "salon": "canape", "voiture": "volant"}.get(l_, "chaise")}
        elif l_ in ("bar", "restaurant", "magasin", "boulangerie", "pharmacie", "banque", "poste", "fast_food", "kebab") and rng.random() < 0.6:
            pres = [r for r in roles if any(i < len(sk.get("repliques", [])) and sk["repliques"][i]["p"] == r for i in (dec[k_].get("repliques", []) if k_ < len(dec) else []))] or roles
            meubles[k_] = {pres[-1]: "comptoir"}                            # accoudé au comptoir
    # qui mène chaque scène (le « métier » du lieu) : celui qui parle le plus de questions / le premier à parler
    costumes = {}
    for k, role in enumerate(roles):
        perso = M.ROLES.get(role, "bonnet")
        c = _costume_valide((S.get("costumes") or {}).get(role)) if isinstance(S.get("costumes"), dict) else None
        if c is None:
            lieu0 = lieux[0]; meneur = _meneur(sk, dec[0], roles)
            c = tenue(perso, "metier" if role == meneur else "client", lieu0, moment, graine + 17 * k)
        costumes[role] = c
    T = theme(t_low)                                                      # thème d'époque / de métier : la tenue suit (sauf costume imposé par Claude)
    if T:
        for k, role in enumerate(roles):
            if isinstance(S.get("costumes"), dict) and (S.get("costumes") or {}).get(role): continue
            P0 = S.get("personnages") if isinstance(S.get("personnages"), dict) else {}
            costumes[role] = appliquer_theme(costumes[role], T, genre_voix(sk, role, P0.get(role) if isinstance(P0.get(role), dict) else {}), k == 0)
    # métiers entendus (« je suis pompier », « docteur, … ») ou choisis par l'IA : costume et outil du métier (moteur/metiers.py)
    import metiers as MT_
    m_ia = {r: str(m_).lower() for r, m_ in (S.get("metiers") or {}).items() if str(m_).lower() in MT_.CATALOGUE} if isinstance(S.get("metiers"), dict) else {}
    for role, met in {**MT_.qui_fait(sk), **m_ia}.items():
        if role in costumes and not (isinstance(S.get("costumes"), dict) and (S.get("costumes") or {}).get(role)):
            P0 = S.get("personnages") if isinstance(S.get("personnages"), dict) else {}
            costumes[role] = MT_.costume(met, costumes[role], genre_voix(sk, role, P0.get(role) if isinstance(P0.get(role), dict) else {}))
    for k_, m_ in list(meubles.items()):                                   # accoudé au comptoir : seulement celui qui y TRAVAILLE (audit du
        for r_, mb_ in list(m_.items()):                                   # 20 novembre : la fille d'un rendez-vous au resto se retrouvait
            if mb_ == "comptoir" and not (costumes.get(r_) or {}).get("metier"): m_.pop(r_)   # derrière une « poubelle » bleue)
        if not m_: meubles.pop(k_)
    import decor_metiers as DMT                                            # idée 17 : le métier entendu choisit le lieu (caserne, garage…)
    for k_, l_ in enumerate(lieux):                                         # quand rien d'autre ne dit où l'on est
        if not devines[k_] or os.environ.get("LIEU_METIER", "1") == "0": continue
        reps_k = dec[k_].get("repliques", []) if k_ < len(dec) else []
        ici = [sk["repliques"][i]["p"] for i in reps_k if i < len(sk.get("repliques", []))] or roles
        met_ = next((costumes[r].get("metier") for r in sorted(set(ici), key=ici.count, reverse=True) if r in costumes and costumes[r].get("metier") in DMT.METIER_LIEU), None)
        if met_: lieux[k_] = DMT.METIER_LIEU[met_]
    try: habiller_contexte(sk, roles, costumes, lieux, moment, t_low, S)   # tenues et accessoires selon le lieu et les paroles
    except Exception as e: print(f"  tenues du contexte impossibles ({str(e)[:100]})", flush=True)
    try: habiller_fiche(sk, roles, costumes, S)                            # fiche de tournage (20 novembre) : tenue, couleurs, état
    except Exception as e: print(f"  tenues de la fiche de tournage impossibles ({str(e)[:100]})", flush=True)
    # les personnes de la vidéo d'origine habillent nos personnages : la plus présente à l'image joue la voix la plus présente
    if V.get("personnes"):
        mots = {r: sum(len(x.get("t", "").split()) for x in sk.get("repliques", []) if x.get("p") == r) for r in roles}
        demande = (S.get("costumes") or {}) if isinstance(S.get("costumes"), dict) else {}
        for role, pers in zip(sorted(roles, key=lambda r: -mots.get(r, 0)), V["personnes"]):
            c = costumes[role] = dict(costumes[role])
            if pers.get("habit") and "c_haut" not in (demande.get(role) or {}) and not c.get("metier") and not c.get("tenue"):   # un costume de métier garde ses couleurs
                c["c_haut"] = tuple(int(v) for v in pers["habit"]); c["c_motif"] = M._fonce(c["c_haut"], 0.72)
            if pers.get("cheveux") and "c_cheveux" not in (demande.get(role) or {}): c["c_cheveux"] = tuple(int(v) for v in pers["cheveux"])
    figurants = []
    if os.environ.get("FIGURANTS", "0") == "1":                            # choix de l'auteur : plus de figurants inutiles au fond (FIGURANTS=1 pour revenir)
        for k, l in enumerate(lieux):
            n = {"bar": 2, "restaurant": 2, "bureau": 1, "magasin": 1, "rue": 2, "salle_sport": 1, "classe": 0, "administration": 2, "palais": 1}.get(l, 0)
            for j in range(n):
                perso = ("lunettes", "meche")[j % 2]; act = {"bar": ("boit", "telephone"), "restaurant": ("mange", "boit"), "bureau": ("tape", "telephone"),
                                                            "magasin": ("cherche", "telephone"), "rue": ("marche", "telephone"), "salle_sport": ("souleve", "boit"),
                                                            "administration": ("telephone", "cherche"), "palais": ("boit", "boit")}[l][j % 2]
                figurants.append(dict(scene=k, perso=perso, activite=act, x=(150, 930)[(j + graine) % 2] if n == 1 else (150, 930)[j],
                                      costume=tenue(perso, "client", l, moment, graine + 101 + j + 7 * k)))
    fiches = casting(sk, roles, costumes, S, graine)
    try:                                                                   # portrait de chacun pris dans l'original (22 décembre, idée 6)
        vus_ = __import__("portraits").appliquer(sk, fiches, costumes, roles)
        if vus_: print(f"Personnages d'après leur portrait dans l'original : {', '.join(vus_)}", flush=True)
    except Exception as e: vus_ = []; print(f"Portraits non appliqués ({str(e)[:100]})", flush=True)
    try:                                                                   # menus « 🎭 Changer les personnages » du site (idée 11)
        if casting_auteur(sk, fiches, costumes, roles, graine): print("Personnages choisis par l'auteur appliqués", flush=True)
    except Exception as e: print(f"Choix des personnages de l'auteur non appliqués ({str(e)[:100]})", flush=True)
    try:                                                                   # partie 2, 3… : les personnages de notre partie précédente
        import suites
        if suites.appliquer(sk, fiches, costumes, roles): print("Partie suivante : mêmes personnages que la partie précédente", flush=True)
    except Exception as e: print(f"Personnages de la partie précédente non repris ({str(e)[:100]})", flush=True)
    try:                                                                   # jamais deux personnages qui se ressemblent trop (24 novembre)
        garde_ = set((sk.get("_casting_auteur") or {}).keys()) | (set(roles) if sk.get("_suite") else set())
        imp_ = {r for r, c in ((S.get("costumes") or {}) if isinstance(S.get("costumes"), dict) else {}).items() if isinstance(c, dict) and c.get("c_haut")}
        for d_ in distinguer(fiches, costumes, roles, garde_, imp_): print(f"Personnages distingués : {d_}", flush=True)
    except Exception as e: print(f"Personnages non distingués ({str(e)[:100]})", flush=True)
    for k, f_ in enumerate(figurants): f_["fiche"] = _humain().creer(graine + 500 + 7 * k)
    figurants += compagnons(sk, dec, lieux, moment, graine)                # personnages muets voulus par l'histoire (Claude)
    ambiances = set(a for a in (S.get("ambiances") or []) if a in ("vapeur", "poussiere", "pluie", "neige", "neon", "orage"))
    if re.search(r"\borage|tonnerre|[ée]clairs?\b|storm|thunder", t_low): ambiances.update(("orage", "pluie"))
    if re.search(r"\bpluie|pleu[tv]|rain|parapluie", t_low): ambiances.add("pluie")
    if re.search(r"\bneige|no[ëe]l|snow|hiver", t_low): ambiances.add("neige")
    if "cuisine" in lieux or "restaurant" in lieux: ambiances.add("vapeur")
    if moment in ("matin", "soir") and any(l not in ("rue",) for l in lieux): ambiances.add("poussiere")
    if "bar" in lieux: ambiances.add("neon")
    lum = LUMIERE_LIEU.get(lieux[0], -1)
    c_mur = None
    if V.get("mur"):                                                       # la couleur dominante du décor de la vidéo, éclaircie pour nos murs
        c_mur = tuple(int(0.7 * (v + (255 - v) * 0.3) + 0.3 * d) for v, d in zip(V["mur"], DD.COULEURS_MUR.get(lieux[0], (230, 220, 210))))
    rythme = None                                                          # montage et cadrages : ceux de la vidéo, sinon ceux de la banque
    try:
        import banque_visuelle
        rythme = banque_visuelle.rythme(V) if V.get("plans") else banque_visuelle.tendances().get("rythme")
    except Exception as _e: __import__("pannes").avale(_e)
    heure = {"matin": (8, 5), "jour": (14, 20), "soir": (19, 40), "nuit": (2, 15)}[moment]
    return dict(graine=graine, moment=moment, lieux=lieux, gags=gags, costumes=costumes, figurants=figurants, ambiances=sorted(ambiances),
                lumiere=lum, ombre=0.24 if moment != "nuit" else 0.32, etalonnage=ETALONNAGE[moment], heure=heure,
                style_ia=STYLES_IA[moment], plans=S.get("plans") if isinstance(S.get("plans"), list) else [],
                jeu=[x for x in (S.get("jeu") or []) if isinstance(x, dict)] if isinstance(S.get("jeu"), list) else [],
                source=("auteur" if S else "robot") + ("+image" if V else ""), c_mur=c_mur, rythme=rythme, fiches=fiches,
                cadence=S.get("cadence") if S.get("cadence") in CADENCES else None, assis=assis, meubles=meubles, cine=cine, decoupe=_decoupe_claude(S, roles),
                coupes_origine=[float(c) for c in (V.get("coupes") or []) if isinstance(c, (int, float))] if sk.get("doublage") else [],
                gestes_origine=[float(g[0]) for g in (V.get("gestes") or []) if isinstance(g, (list, tuple)) and g] if sk.get("doublage") else [],
                postures_origine=[g for g in (V.get("postures") or []) if isinstance(g, (list, tuple)) and len(g) == 4] if sk.get("doublage") else [],
                reactions=[x for x in (S.get("reactions") or []) if isinstance(x, dict)], animations=list(S.get("animations") or []),
                panneaux=[str(x) for x in (S.get("panneaux") or [])][:2], ecran_tel=str(S.get("ecran_tel") or ""),
                lumiere_ambiance=str(S.get("lumiere_ambiance") or ""), interieur=S.get("interieur", True))

# ------------------------------------------------------------------ tenues et accessoires du contexte (liste de l'auteur, 30/10/2026)
TENUES = [  # (motif dans les paroles, lieux, tenue) — tenue : (haut, couleur, bas, couleur bas, tenue croquis, détails)
    (r"pyjama|en train de dormir|je dors|au lit|réveill[ée]", ("chambre",), ("pyjama", (150, 180, 230), "pantalon", (150, 180, 230), "pyjama", ())),
    (r"peignoir|sortir de la douche|sous la douche", ("salle_de_bain",), ("robe", (250, 250, 250), "pantalon", (250, 250, 250), "peignoir", ("ceinture",))),
    (r"maillot de bain|bronzer|nager|baignade", ("plage", "piscine"), ("debardeur", (240, 90, 120), "short", (60, 140, 220), "maillot_bain", ())),
    (r"\bski\b|skier|il fait froid|neige|hiver|gel[ée]", ("montagne",), ("doudoune", (220, 60, 60), "pantalon", (40, 50, 70), "doudoune", ("echarpe", "gants"))),
    (r"imperméable|il pleut|sous la pluie|averse", (), ("blouson", (250, 210, 50), "pantalon", (60, 70, 90), "impermeable", ())),
    (r"jogging|footing|survêt|course à pied|entraînement", ("salle_sport", "stade"), ("survetement", (60, 80, 160), "pantalon", (60, 80, 160), "survetement", ("bandes",))),
    (r"gilet jaune", (), ("tshirt", (250, 220, 40), "jean", (60, 70, 90), "gilet_jaune", ("bandes",))),
    (r"uniforme scolaire|uniforme de l'école", (), ("polo", (250, 250, 250), "pantalon", (40, 50, 90), "uniforme", ("cravate",))),
]
SOIREE = r"soirée chic|gala|tenue de soirée|smoking|robe de soirée|dîner chic|cérémonie"
DEGUISEMENTS = [("sorciere", ("robe", (40, 30, 50)), "chapeau_sorcier"), ("citrouille", ("tshirt", (240, 130, 30)), None), ("lapin", ("pull", (240, 240, 240)), "oreilles_lapin")]
OBJETS_MOTS = [(r"\bvalises?\b|bagages?", "valise"), (r"parapluie", "parapluie"), (r"sac à main|mon sac\b|ton sac\b", "sac_main"),
               (r"casque de moto|ma moto|en moto|mon scooter|en scooter", "casque_moto"), (r"bouquet|des fleurs|une fleur|une rose", "fleur"),
               (r"un cadeau|ton cadeau|mon cadeau", "cadeau"), (r"\bpizzas?\b", "pizza"), (r"un café|mon café|ton café", "cafe"), (r"mes clés|les clés|tes clés", "cles"),
               (r"\bbillets?\b|\bthunes?\b|de l'argent", "billet"), (r"une lettre|cette lettre|courrier", "lettre"), (r"bouteille", "bouteille")]


TENUES_DEVINEES = ("survetement", "pyjama", "doudoune", "impermeable", "maillot_bain", "peignoir", "costume", "gilet_jaune", "uniforme")


def habiller_fiche(sk, roles, costumes, S):
    """Tenue décidée par la fiche de tournage (Gemini a vu et entendu l'original, puis triple contrôle) : type de tenue, haut et sa
    couleur, couleur des cheveux, lunettes, et l'ÉTAT de la tenue (mouillée, sueur, tache, déchirée, maquillage qui coule : idée 14).
    Jamais par-dessus un costume imposé par l'auteur ou un costume de métier (sauf l'état, qui s'ajoute toujours)."""
    T_ = S.get("tenues_fiche") if isinstance(S.get("tenues_fiche"), dict) else {}
    if not T_: return
    import fiche_tournage as FT
    impose = (S.get("costumes") or {}) if isinstance(S.get("costumes"), dict) else {}
    P0 = S.get("personnages") if isinstance(S.get("personnages"), dict) else {}
    for r in roles:
        x = T_.get(r)
        if not isinstance(x, dict) or r not in costumes: continue
        c = dict(costumes[r])
        libre = not impose.get(r) and not c.get("metier")
        if libre and x.get("tenue") in FT.TENUE_STUDIO and x["tenue"] != "normale":
            haut, ch, bas, cb, tc, det = FT.TENUE_STUDIO[x["tenue"]]
            g = genre_voix(sk, r, P0.get(r) if isinstance(P0.get(r), dict) else {})
            if not (g == "h" and x["tenue"] in ("robe_soiree", "robe_mariee", "peignoir")):
                c.update(haut=haut, c_haut=tuple(ch), bas=bas, c_bas=tuple(cb))
                if tc: c["tenue"] = tc
                c["details"] = tuple(dict.fromkeys(tuple(c.get("details") or ()) + tuple(det))); c.pop("motif", None)
        elif libre and x.get("haut") in M.HAUTS:
            # Ce que Gemini a VU passe avant une tenue devinée aux mots (audit du 24 novembre : dans la classe, blouson, veste en jean et
            # col roulé vus, mais « entraînement » dans le dialogue avait mis les trois en survêtement bleu identique).
            if c.get("tenue") and c.get("tenue") in TENUES_DEVINEES and x.get("tenue") in (None, "", "normale"):
                c.pop("tenue", None); c["details"] = tuple(d for d in (c.get("details") or ()) if d != "bandes")
                c["bas"] = "pantalon"
            if not c.get("tenue"): c["haut"] = x["haut"]
        if libre and str(x.get("c_haut") or "") in NOMS_COULEURS and not c.get("tenue"):
            c["c_haut"] = NOMS_COULEURS[x["c_haut"]]; c["c_motif"] = M._fonce(c["c_haut"], 0.72)
        if x.get("c_cheveux") in FT.COULEURS_CHEVEUX and "c_cheveux" not in (impose.get(r) or {}): c["c_cheveux"] = FT.COULEURS_CHEVEUX[x["c_cheveux"]]
        if x.get("lunettes") is True: c["details"] = tuple(dict.fromkeys(tuple(c.get("details") or ()) + ("lunettes_vue",)))
        if x.get("etats"): c["etats"] = tuple(e for e in x["etats"] if e in FT.ETATS)
        costumes[r] = c


def habiller_contexte(sk, roles, costumes, lieux, moment, t_low, S):
    """Tenues selon le lieu et les paroles (pyjama la nuit, maillot à la plage, doudoune et écharpe à la montagne, costume et robe au
    mariage, robe de soirée, déguisements d'Halloween…), accessoires (montre, écharpe, gants, lunettes de ski), objets tenus d'après les
    mots (valise, parapluie, sac à main, casque de moto…). Jamais par-dessus un costume imposé ou un costume de métier."""
    impose = (S.get("costumes") or {}) if isinstance(S.get("costumes"), dict) else {}
    P0 = S.get("personnages") if isinstance(S.get("personnages"), dict) else {}
    libres = [r for r in roles if r in costumes and not impose.get(r) and not costumes[r].get("metier")]
    def habille(r, haut, ch, bas, cb, tenue_c, det=()):
        c = dict(costumes[r]); c.update(haut=haut, c_haut=tuple(ch), bas=bas, c_bas=tuple(cb), tenue=tenue_c)
        c["details"] = tuple(dict.fromkeys(tuple(c.get("details") or ()) + tuple(det))); c.pop("motif", None); costumes[r] = c
    for motif, lieux_t, (haut, ch, bas, cb, tc, det) in TENUES:
        if re.search(motif, t_low) or any(l in lieux_t for l in lieux):
            if tc == "pyjama" and not (re.search(motif, t_low) or moment == "nuit"): continue   # chambre en plein jour : pas forcément en pyjama
            for r in libres: habille(r, haut, ch, bas, cb, tc, det)
            break
    else:
        if "mariage" in lieux or re.search(r"\bmariage\b|marié", t_low):          # mariage : robe blanche pour une femme, costume pour un homme
            for k, r in enumerate(libres):
                g = genre_voix(sk, r, P0.get(r) if isinstance(P0.get(r), dict) else {})
                if g == "f": habille(r, "robe", (252, 252, 250), "pantalon", (252, 252, 250), "robe_mariee" if k == 0 else "robe_soiree")
                else: habille(r, "costume", (30, 30, 36), "pantalon", (30, 30, 36), "costume", ("cravate",))
        elif "boite_nuit" in lieux or re.search(SOIREE, t_low):
            for r in libres:
                g = genre_voix(sk, r, P0.get(r) if isinstance(P0.get(r), dict) else {})
                if g == "f": habille(r, "robe", (170, 30, 70), "pantalon", (170, 30, 70), "robe_soiree")
                else: habille(r, "costume", (30, 30, 36), "pantalon", (30, 30, 36), "costume", ("cravate",))
        elif re.search(r"halloween|déguis", t_low):
            for k, r in enumerate(libres):
                nom, (haut, ch), chap = DEGUISEMENTS[k % len(DEGUISEMENTS)]
                habille(r, haut, ch, "pantalon", (40, 30, 50), "deguisement_" + nom)
                if chap: costumes[r]["chapeau"] = chap
    if re.search(r"l'heure|en retard|ta montre|ma montre|quelle heure", t_low):    # il regarde sa montre
        for r in roles[:1]:
            if r in costumes: costumes[r] = dict(costumes[r], details=tuple(costumes[r].get("details") or ()) + ("montre",))
    if "montagne" in lieux:
        for r in libres: costumes[r] = dict(costumes[r], details=tuple(dict.fromkeys(tuple(costumes[r].get("details") or ()) + ("lunettes_ski",))))
    for rep_ in sk.get("repliques") or []:                                  # objets tenus d'après les mots (sans IA)
        if rep_.get("objet") or rep_.get("p") == "narrateur": continue
        t_ = str(rep_.get("t") or "").lower()
        for motif, obj in OBJETS_MOTS:
            if re.search(motif, t_): rep_["objet"] = obj; break


def _humain():
    import humain
    return humain

GENRE_ROLE = {"presentateur": "h", "invite": "h", "envoyee": "f"}           # sketchs écrits : Jojo, Kévin, Lila (accords du texte)
COIFFURES_HUMAINS = {"carre": "carre", "long": "long", "queue": "queue", "chignon": "chignon", "boucles": "boucles", "court": "court",
                     "meches": "court", "nuque": "court", "couronne": "chauve", "aucune": "chauve", "raie": "raie", "rase": "rase", "mi_long": "mi_long", "chauve": "chauve"}
COIFFURES_HUMAINS.update({c: c for c in M.GR.COIFFURES})

ACCORD_F = r"\bje suis (vraiment |trop |tellement |pas )?(choquée|désolée|sûre|prête|contente|fatiguée|enceinte|certaine|heureuse|amoureuse|" \
           r"perdue|venue|allée|partie|tombée|énervée|vexée|jalouse|blessée|surprise|déçue|enrhumée|malade et seule)\b"
ACCORD_H = r"\bje suis (vraiment |trop |tellement |pas )?(choqué|content|prêt|sûr|fatigué|certain|heureux|amoureux|venu|allé|parti|tombé|" \
           r"énervé|vexé|jaloux|blessé|déçu)\b"


TABLE_MOTS = (r"\b(rendez-vous|rencard|date|d[îi]ner|d[ée]jeuner|manger|mange|resto|restaurant|addition|serveur|serveuse|menu|"
              r"plat|repas|table|commander|commande|assiette|dessert|entr[ée]e)\b")


# Rôles joués (audit du 23 novembre 2026) : sur les sketchs filmés (aguerin30, zequoiza…) UN homme joue souvent des FILLES
# (« comment les meufs organisent leurs plans » : robe, talons, épilation, cils) ; la voix, le timbre et ce que Gemini voit disent
# « homme » (c'est l'acteur), seuls les MOTS disent le personnage.
ROLE_F = r"\b(ma robe|ma jupe|mes talons|les talons|m'?[ée]piler|[ée]pilation|mes cils|faire mes ongles|mes ongles|mon vernis|" \
         r"me maquiller|mon maquillage|mon mascara|mon rouge à lèvres|mon soutif|mon soutien-gorge|je suis enceinte|mon mari|ma grossesse|" \
         r"bisous à toutes|mes copines|entre filles|mon brushing|mes extensions)\b"
ROLE_H = r"\b(ma barbe|me raser|ma femme|ma meuf|ma copine|mon rasoir|entre mecs|entre potes|mes couilles)\b"
# Comment l'autre l'APPELLE : seulement en apostrophe, en début ou en fin de phrase (« Madame, excusez-moi », « ça va, frérot ? ») ;
# « tu m'as pris pour ta meuf » ou « tu vas me tromper avec ma sœur » parlent d'une AUTRE personne (audit du 24 novembre).
_AP = r"(?:^|[,.!?…]\s*)(?:eh |oh |allez |bah |mais )?({})(?=\s*(?:[,.!?…]|$))"
APPEL_F = _AP.format(r"ma ch[ée]rie|ma belle|ma reine|madame|ma fille|ma puce|la miss|frangine|ma bichette|mademoiselle")
APPEL_H = _AP.format(r"fr[ée]rot|mon fr[èe]re|mon gars|mon pote|monsieur|mon fils|fiston|bro|mon reuf|mon poto|mon grand|boloss|mec|gros")
# Ce que le personnage dit qu'IL EST (19 décembre 2026, « Généalogie » : « Oui je suis ta mère » dessinée en homme, parce que le bébé
# répondait « Mon fils. » et que cette réponse comptait comme « on l'appelle mon fils »).
IDENT_F = r"\bje suis (ta|votre) (m[èe]re|maman|s(?:œ|oe)ur|femme|copine|grand-m[èe]re|mamie|tante|fille|cousine)\b"
IDENT_H = r"\bje suis (ton|votre) (p[èe]re|papa|fr[èe]re|mari|copain|grand-p[èe]re|papy|oncle|fils|cousin)\b"
IDENT_PARENT = r"\bje suis (ta|ton|votre) (m[èe]re|maman|p[èe]re|papa|grand-m[èe]re|grand-p[èe]re|mamie|papy)\b"
TITRE_F = r"\b(les meufs|les filles|les femmes|les copines|les nanas|les daronnes|ma m[èe]re et moi)\b"
TITRE_H = r"\b(les mecs|les gars|les hommes|les potes|les darons|les keumés)\b"


def un_acteur(sk):
    """Une même personne (ou un même doubleur) joue tous les rôles : Gemini l'a dit, les voix se ressemblent trop (> 0,7), ou une
    seule personne est vue à l'image pour plusieurs rôles qui parlent."""
    d = sk.get("doublage") if isinstance(sk.get("doublage"), dict) else {}
    if d.get("meme_interprete"): return True
    try:
        if float(d.get("ressemblance") or 0) > 0.7: return True
    except (TypeError, ValueError): pass
    if d.get("meme_interprete") is False: return False                    # Gemini a regardé : deux acteurs différents
    # (24 novembre : plus de « voix proches » au bulletin, qui venait souvent de répliques MÉLANGÉES entre un homme et une femme, ni
    # « une seule personne vue » seul : deux acteurs filmés chacun à leur tour ne sont jamais vus ensemble)
    roles = {r.get("p") for r in sk.get("repliques") or [] if r.get("p") not in (None, "narrateur")}
    return d.get("nb_vus") == 1 and len(roles) >= 2 and d.get("meme_interprete") is None and d.get("ressemblance") is None


def genre_texte(sk, role):
    """Homme / femme d'après les MOTS : ce que dit le personnage (« ma robe », « mes cils »), comment l'autre l'appelle (« ma
    chérie », « frérot ») et le texte posé sur la vidéo ou son titre au pluriel (« les meufs… », « les mecs… » : tous les rôles).
    Renvoie (genre ou None, force)."""
    reps = sk.get("repliques") or []
    siennes = " ".join(str(r.get("t") or "") for r in reps if r.get("p") == role).lower()
    autres = " ".join(str(r.get("t") or "") for r in reps if r.get("p") not in (role, None, "narrateur")).lower()
    appels = [str(r.get("t") or "").lower().strip() for r in reps if r.get("p") not in (role, None, "narrateur")]
    d = sk.get("doublage") if isinstance(sk.get("doublage"), dict) else {}
    titre = (str(d.get("legende_ecran") or "") + " " + str(d.get("titre") or "")).lower()
    if __import__("portraits").genres_vus(sk): titre = ""                   # un homme ET une femme à l'image : « les hommes souffrent » ne vaut pas pour tous
    f = 2 * len(re.findall(ROLE_F, siennes)) + sum(len(re.findall(APPEL_F, a)) for a in appels) + len(re.findall(ACCORD_F, siennes))
    h = 2 * len(re.findall(ROLE_H, siennes)) + sum(len(re.findall(APPEL_H, a)) for a in appels) + len(re.findall(ACCORD_H, siennes))
    f += 3 * len(re.findall(IDENT_F, siennes)); h += 3 * len(re.findall(IDENT_H, siennes))
    if re.search(TITRE_F, titre): f += 2
    if re.search(TITRE_H, titre): h += 2
    if f == h: return None, 0
    return ("f" if f > h else "h"), abs(f - h)


def genre_voix(sk, role, d=None, detail=False):
    """Homme ou femme. Sketch écrit : voix fixes des rôles (Jojo, Kévin : homme ; Lila : femme). Son TikTok : les témoins VOTENT
    (analyse des vidéos du 11 novembre : le timbre seul, décisif depuis le 6 novembre, a dessiné en homme 6 femmes sur 11 vidéos ;
    sur les dessins animés un seul doubleur fait souvent toutes les voix et le timbre ne les sépare plus) :
    - ce que Gemini a VU dire ces phrases dans l'original : 2 voix ;
    - le timbre (formants) : 1,5 s'il est net (< 980 Hz homme, > 1110 Hz femme), sinon 0,5 ;
    - la hauteur nette (réplique par réplique) : 1 ; l'IA de mise en scène (images + histoire) : 1 ;
    - les accords du texte (« je suis choquée » / « je suis content ») : 1 ;
    - inaSpeechSegmenter (voix d'homme / de femme, entraîné sur la télé française) : 1,5 ; Praat (conduit vocal) : 1 ;
    - les deux hauteurs bien séparées (une grave ≤ 175 Hz, une aiguë ≥ 200 Hz, rapport ≥ 1,4 ; 21 novembre) : 2,5 (sauf enfant, et
      jamais contre ce que Gemini a vu : ce personnage d'un autre genre, ou deux personnes du même genre).
    À égalité : Gemini, puis le timbre, la hauteur nette, l'IA, la hauteur moyenne."""
    d = d or {}
    g_ia = GENRES_TXT.get(str(d.get("genre") or "").strip().lower())
    if sk.get("doublage") is None: return GENRE_ROLE.get(role) or g_ia
    votes = {"h": 0.0, "f": 0.0}
    g_vu = GENRES_TXT.get(str(d.get("genre_vu") or "").strip().lower())
    if g_vu: votes[g_vu] += 2
    tb = (sk.get("_voix_timbre") or {}).get(role)
    g_t = (sk.get("_voix_timbre_genre") or {}).get(role)
    if g_t in votes:
        net = isinstance(tb, (int, float)) and (tb < 980 or tb > 1110)
        votes[g_t] += 1.5 if net or not isinstance(tb, (int, float)) else 0.5
    g_v = (sk.get("_voix_genre") or {}).get(role)
    if g_v in votes and float((sk.get("_voix_hz") or {}).get(role) or 0) <= __import__("locuteurs").CRIS_HZ: votes[g_v] += 1   # (cris : rien)
    if g_ia in votes: votes[g_ia] += 1
    g_ina = (sk.get("_voix_ina") or {}).get(role)                           # inaSpeechSegmenter (entraîné sur la télé française)
    if g_ina in votes: votes[g_ina] += 1.5
    g_pr = (sk.get("_voix_vtl_genre") or {}).get(role)                      # Praat : longueur du conduit vocal
    if g_pr in votes: votes[g_pr] += 1
    H_ = sk.get("_hauteurs_roles") or {}                                   # hauteurs bien séparées (équipe.hauteur_finale, 21 novembre) :
    if role in H_ and len(H_) == 2 and age_num(d.get("age")) >= 13:   # la voix grave = l'homme, l'aiguë = la femme
        r_autre = next(r_ for r_ in H_ if r_ != role); autre = H_[r_autre]; moi = H_[role]
        P_ = ((sk.get("studio") or {}).get("personnages") or {}) if isinstance(sk.get("studio"), dict) else {}
        vu_autre = GENRES_TXT.get(str((P_.get(r_autre) or {}).get("genre_vu") or "").strip().lower())
        L_ = __import__("locuteurs")                                       # (au-delà de 340 Hz : des cris, rien sur le sexe)
        g_h = "f" if L_.hauteurs_nettes(autre, moi) else "h" if L_.hauteurs_nettes(moi, autre) else None
        if g_h and not (g_vu and g_vu != g_h) and not (g_vu and vu_autre and g_vu == vu_autre):   # jamais contre ce que Gemini a VU
            votes[g_h] += 2.5                                              # (ni deux hommes / deux femmes vus : écart = cris)
    g_txt, force = genre_texte(sk, role)
    vus = __import__("portraits").genres_vus(sk)                            # portraits pris sur l'original : un homme ET une femme (23 décembre)
    if vus.get(role): votes[vus[role]] += 3
    if (un_acteur(sk) and not vus) or force >= 4:                                        # un acteur joue tous les rôles (audit du 23 novembre), ou
                                                                           # les mots ne laissent aucun doute (« ma robe », « m'épiler ») :
        votes = {k: v * 0.35 for k, v in votes.items()}                    # la voix et l'allure sont les siennes, pas celles du rôle
        if g_txt and force >= 2: votes[g_txt] += min(6.0, 2.0 + 1.5 * force)   # les mots décident (un indice isolé ne suffit pas :
        elif g_txt: votes[g_txt] += 0.5                                     # 19 décembre, « Mon fils. » répondu par le bébé)
    elif g_txt: votes[g_txt] += min(2.0, 0.5 + 0.5 * force)
    try:                                                                   # ce que le DIALOGUE dit de lui (« je suis ta mère », « t'es mon
        g_c = (__import__("coherence").faits(sk).get(role) or {}).get("genre")   # fils » : règle du 19 décembre, moteur/coherence.py)
        if g_c: votes[g_c] += 6.0                                          # passe avant la voix et l'image (seul l'auteur peut le changer)
    except Exception as _e: __import__("pannes").avale(_e)
    if votes["h"] != votes["f"]: g = "f" if votes["f"] > votes["h"] else "h"
    else:
        vh = (sk.get("_voix_hz") or {}).get(role) or 0
        g = g_vu or g_t or g_v or g_ia or (("f" if vh > 210 else "h" if vh < 150 else None) if vh else None) or GENRE_ROLE.get(role)
    return (g, votes) if detail else g

COULEURS_DISTINCTES = [(200, 60, 60), (60, 120, 200), (70, 160, 90), (230, 170, 50), (140, 80, 170), (240, 140, 170), (60, 60, 70),
                       (240, 240, 235), (180, 110, 60), (40, 160, 170)]


def _proches(c1, c2, seuil=80):
    try: return c1 is not None and c2 is not None and sum((float(a) - float(b)) ** 2 for a, b in zip(c1, c2)) ** 0.5 < seuil
    except (TypeError, ValueError): return False


def distinguer(fiches, costumes, roles, garder=(), couleur_imposee=()):
    """Deux personnages ne se ressemblent JAMAIS au point qu'on ne sache plus qui parle (audit du 24 novembre 2026 : dans la classe,
    les trois en survêtement bleu identique ; « au chômage », deux garçons même coupe, mêmes lunettes rondes, pulls bleus ; « Tes
    lacets », deux filles même carré, mêmes lunettes de soleil). Pour chaque paire : même haut de couleur proche -> le 2e change de
    couleur ; même coupe ET mêmes lunettes -> le 2e enlève ses lunettes, ou change de coiffure (dans les coupes de son genre) et de
    couleur de cheveux. Jamais sur un rôle choisi par l'auteur ou repris d'une partie précédente (garder), ni sur un costume de
    métier ou une tenue imposée. DISTINGUER=0 pour couper. Renvoie la liste lisible des changements."""
    if os.environ.get("DISTINGUER", "1") == "0": return []
    H_ = _humain(); faits = []
    roles = [r for r in roles if r in fiches]
    for i, a in enumerate(roles):
        for b in roles[i + 1:]:
            cible = b if b not in garder else (a if a not in garder else None)
            if cible is None: continue
            autre = a if cible == b else b
            fa, fb = fiches.get(autre) or {}, fiches.get(cible) or {}
            ca, cb = costumes.get(autre) or {}, costumes.get(cible) or {}
            if fb.get("espece") or fa.get("espece"): continue              # animal / objet : déjà bien différent
            if ca.get("haut") == cb.get("haut") or _proches(ca.get("c_haut"), cb.get("c_haut")):
                if cible in couleur_imposee and autre not in couleur_imposee and autre not in garder:   # couleur demandée par la
                    cible, autre = autre, cible; ca, cb = cb, ca                   # mise en scène : c'est l'autre qui change
                    fa, fb = fiches.get(autre) or {}, fiches.get(cible) or {}
                if _proches(ca.get("c_haut"), cb.get("c_haut")) and not cb.get("metier") and not cb.get("tenue") and cible not in couleur_imposee:
                    prises = [costumes[r].get("c_haut") for r in roles if r != cible and costumes.get(r)]
                    nouv = next((c for c in COULEURS_DISTINCTES if not any(_proches(c, p, 110) for p in prises)), None)
                    if nouv:
                        cb = costumes[cible] = dict(cb, c_haut=nouv, c_motif=M._fonce(nouv, 0.72)); faits.append(f"{cible} : haut d'une autre couleur")
            if fa.get("cheveux") == fb.get("cheveux") and fa.get("genre") == fb.get("genre"):
                if fa.get("lunettes") and fb.get("lunettes"):
                    fiches[cible] = fb = dict(fb, lunettes=None); faits.append(f"{cible} : sans lunettes")
                else:
                    choix = [c for c in (H_.COIFFURES_F if fb.get("genre") == "f" else H_.COIFFURES_H)
                             if c not in (fa.get("cheveux"), "chauve", "degarni") or (c == "degarni" and age_num(fb.get("age")) >= 50)]
                    if choix:
                        k = sum(ord(ch) for ch in str(cible)) % len(choix)
                        fiches[cible] = fb = dict(fb, cheveux=choix[k]); faits.append(f"{cible} : coiffure {choix[k]}")
                if _proches(fa.get("c_cheveux"), fb.get("c_cheveux"), 40):
                    teintes = [(35, 30, 30), (90, 60, 40), (150, 110, 60), (200, 170, 110), (120, 50, 35)]
                    nouv = next((t for t in teintes if not _proches(t, fa.get("c_cheveux"), 60)), None)
                    if nouv: fiches[cible] = dict(fb, c_cheveux=nouv); faits.append(f"{cible} : cheveux d'une autre couleur")
    return faits


AGES_AUTEUR = {"enfant": 8, "ado": 15, "adulte": 30, "senior": 70}


def casting_auteur(sk, fiches, costumes, roles, graine):
    """Menus « 🎭 Changer les personnages » du site (choix de l'auteur du 6 novembre, idée 11), sans IA :
    sk["_casting_auteur"] = {rôle: {genre h/f, age enfant/ado/adulte/senior, silhouette petit/grand, espece (chat, chien… ou humain),
    cheveux, haut, c_haut (nom de couleur), chapeau (ou aucun), lunettes oui/non}}. Ce que l'auteur choisit passe avant tout le reste."""
    C_ = sk.get("_casting_auteur")
    if not isinstance(C_, dict): return 0
    import animaux as AN_
    H_ = _humain(); n = 0
    for k, role in enumerate(roles):
        c = C_.get(role)
        if not isinstance(c, dict) or role not in fiches: continue
        F = dict(fiches[role]); n += 1
        g = c.get("genre") if c.get("genre") in ("h", "f") else None
        age = AGES_AUTEUR.get(str(c.get("age") or ""))
        coiff = c.get("cheveux") if c.get("cheveux") in tuple(H_.COIFFURES_H) + tuple(H_.COIFFURES_F) + ("haute",) else None
        if g or age or coiff:                                              # nouveau personnage (même graine : il reste reconnaissable)
            garde = {x: F[x] for x in (("espece", "c_poil", "silhouette") if age else ("taille", "espece", "c_poil", "silhouette")) if x in F}   # (nouvel âge : sa taille)
            F = H_.creer(graine + 31 * k, genre=g or F.get("genre"), age=age or F.get("age"), cheveux=coiff or (F.get("cheveux") if not g else None),
                         c_cheveux=F.get("c_cheveux"), corpulence=F.get("corpulence"))
            F.update(garde)
            if (age or 30) < 16: F["barbe"] = None                         # jamais d'enfant barbu
        if c.get("silhouette") in ("petit", "grand"): F["silhouette"] = c["silhouette"]
        if c.get("lunettes") in ("oui", "non"): F["lunettes"] = "rondes" if c["lunettes"] == "oui" else None
        e = str(c.get("espece") or "")
        if e == "humain": F.pop("espece", None); F.pop("c_poil", None)
        elif AN_.espece_valide(e):
            F["espece"] = AN_.espece_valide(e); F["c_poil"] = AN_.couleur(F["espece"], ""); F["barbe"] = None; F["lunettes"] = None
        fiches[role] = F
        co = dict(costumes.get(role) or {})
        if c.get("haut") in M.HAUTS: co["haut"] = c["haut"]; co.pop("tenue", None)
        if str(c.get("c_haut") or "").lower() in NOMS_COULEURS:
            co["c_haut"] = NOMS_COULEURS[str(c["c_haut"]).lower()]; co["c_motif"] = M._fonce(co["c_haut"], 0.72)
        if c.get("chapeau") == "aucun": co.pop("chapeau", None)
        elif c.get("chapeau") in M.CHAPEAUX: co["chapeau"] = c["chapeau"]; co.setdefault("c_chapeau", (60, 60, 70))
        if g == "h" and co.get("bas") in ("robe", "jupe"): co["bas"] = "pantalon"
        costumes[role] = co
    return n


def casting(sk, roles, costumes, S, graine):
    """Casting libre : une fiche de personnage adulte par rôle, différente à chaque vidéo.
    Genre : la voix (doublage : moins de 165 Hz ≈ homme), sinon le prénom du sketch écrit ; âge, corpulence… : ce que Claude a vu
    ou décidé (« personnages »), sinon le texte (mamie, papa, étudiant…), sinon le hasard de la graine de l'épisode.
    Coiffure et couleur des cheveux, lunettes, barbe : la tenue de l'épisode (vidéo d'origine, Claude)."""
    H_ = _humain(); voix = sk.get("_voix_hz") or {}; doub = bool(sk.get("doublage"))
    P_ = S.get("personnages") if isinstance(S.get("personnages"), dict) else {}
    lignes = {r: " ".join(x.get("t", "") for x in sk.get("repliques", []) if x.get("p") == r).lower() for r in roles}
    tout = " ".join(lignes.values())
    import animaux as AN_
    especes = AN_.qui_est(sk)
    out = {}
    for k, role in enumerate(roles):
        d = P_.get(role) if isinstance(P_.get(role), dict) else {}
        genre = genre_voix(sk, role, d)
        age = None
        try: age = int(age_num(d["age"])) if d.get("age") else None
        except (TypeError, ValueError): age = None
        age = __import__("portraits").age_vu(sk, role, age)                # vu sur le portrait de l'original (22 décembre)
        autres = " ".join(v for r, v in lignes.items() if r != role)          # comment les autres l'appellent
        # enfant / ado d'après le dialogue : on l'appelle « fiston », « mon fils »… ou il appelle l'autre « papa », « maman »
        voc = r"(^|[.!?…]\s+)(papa|maman)\s*,|,\s*(papa|maman)\s*([.!?…]|$)"   # « Papa, … » ou « …, papa. » : on parle À son parent
        parent = bool(re.search(voc, autres)) or bool(re.search(IDENT_PARENT, lignes[role]))   # (« je suis ta mère » : 19 décembre)
        petit = not parent and (bool(re.search(r"\b(fiston|mon fils|ma fille|mon gar[çc]on|ma puce|mon grand|ma grande|mon bébé)\b", autres))
                                or bool(re.search(voc, lignes[role])))
        if parent and (not age or age < 25): age = 46
        if petit and not (age and age < 18): age = 15 if not re.search(r"\b(doudou|tétine|maternelle|CP|CE1|dessin animé)\b", tout) else 8
        if not age:
            if re.search(r"\b(mamie|papy|grand-m[èe]re|grand-p[èe]re)\b", autres): age = 70
            elif re.search(r"\b(maman|papa|m[èe]re|p[èe]re)\b", autres): age = 46
            elif re.search(r"\b(mon fils|ma fille|mon ch[ée]ri|ma ch[ée]rie|mes enfants)\b", lignes[role]) and "maman" not in tout: age = 44
            elif re.search(r"\b(prof|monsieur|madame|docteur|docteure)\b", autres): age = 45
            elif re.search(r"\b(mec|frérot|wesh|grave|trop styl[ée])\b", lignes[role]): age = 24
        try:                                                               # âge permis par le dialogue (parent ≥ 30, enfant 18 ans
            CO_ = __import__("coherence"); F_co = CO_.faits(sk)              # plus jeune que son parent : règle du 19 décembre)
            if F_co:
                ages_ = {r_: (int(age_num((P_.get(r_) or {}).get("age"))) if (P_.get(r_) or {}).get("age") else None) for r_ in roles}
                nv_ = CO_.age_corrige(age if age is not None else 30, CO_.bornes_age(F_co, ages_).get(role))
                if nv_ is not None: print(f"  cohérence des personnages : {role} {age} -> {nv_} ans (d'après le dialogue)", flush=True); age = nv_
        except Exception as _e: __import__("pannes").avale(_e)
        c = costumes.get(role) or {}
        style = COIFFURES_HUMAINS.get(c.get("cheveux") or "") or (d.get("cheveux") if d.get("cheveux") in tuple(H_.COIFF_M) + ("chauve",) else None)
        det = c.get("details") or ()
        if age and age < 18 and genre != "f": style = style if style in H_.COURTS_JEUNE_H else None   # ado : coiffure de son âge
        fiche = H_.creer(graine + 31 * k, genre=genre, age=age, cheveux=style, c_cheveux=c.get("c_cheveux"),
                         corpulence=d.get("corpulence") if isinstance(d.get("corpulence"), (int, float)) else None,
                         lunettes="rondes" if "lunettes_vue" in det else None,
                         barbe=next((b for b in M.GR.BARBES if b in det), None) or ("moustache" if "moustache" in det else ("trois_jours" if "barbe" in det else
                               (d.get("barbe") if d.get("barbe") in M.GR.BARBES + ("moustache", "trois_jours") else None))))
        try:                                                               # taille vue dans la vidéo ou décidée par Claude (1 = adulte moyen)
            if d.get("taille"): fiche["taille"] = float(np.clip(float(d["taille"]), 0.55, 1.25)) * (1.04 if fiche["genre"] == "h" else 0.97)
        except (TypeError, ValueError): pass
        esp = AN_.espece_valide(d.get("espece")) or especes.get(role)       # animal ou objet qui parle (chat, chien, steak…)
        if esp and esp in AN_.OBJETS and esp not in (especes.get(role),) and not (sk.get("_casting_auteur") or {}).get(role, {}).get("espece") \
                and not re.search(AN_.MOTS.get(esp, r"(?!x)x"), tout):
            # Un OBJET qui parle (voiture, frigo, téléphone…) seulement si les MOTS en parlent (audit du 24 novembre : Gemini avait vu
            # une voiture dans « Le cadeau d'anniversaire », l'homme qui parle au volant est devenu une voiture bleue géante)
            print(f"  {role} : « {esp} » vu dans l'original mais jamais dit : reste humain", flush=True); esp = None
        if esp:
            fiche["espece"] = esp; fiche["c_poil"] = AN_.couleur(esp, lignes[role] + " " + autres)
            fiche["barbe"] = None; fiche["lunettes"] = None
            if not d.get("taille"): fiche["taille"] = 0.72 if esp in AN_.ANIMAUX else 0.85   # un chat est plus petit qu'un humain
            if d.get("dans") in AN_.CONTENANTS: fiche["dans"] = d["dans"]   # dans un micro-ondes, une poêle… (remarque de l'auteur)
        elif d.get("dans") in AN_.POUR_HUMAINS: fiche["dans"] = d["dans"]   # un humain dans une poubelle, un carton (21 novembre)
        if fiche.get("dans") and d.get("dans_coul"): fiche["dans_coul"] = tuple(d["dans_coul"])
        out[role] = fiche
    return out

def _meneur(sk, sc, roles):
    """Rôle qui « tient la boutique » dans la scène : celui qui pose le plus de questions (médecin, prof, serveur…)."""
    score = {r: 0 for r in roles}
    for i in sc.get("repliques", []):
        if i >= len(sk.get("repliques", [])): continue
        r = sk["repliques"][i]
        if r.get("p") in score: score[r["p"]] += 2 * r.get("t", "").count("?") + 1
    return max(roles, key=lambda r: (score.get(r, 0), -roles.index(r))) if roles else None

# ------------------------------------------------------------------ ce que dit le son
def moments(ph):
    """Instants clés du son : silences (avant une réplique, ≥ 0,7 s), pics de voix (cris), rires. [(t, type, indice de réplique)]."""
    out = []
    for j, q in enumerate(ph):
        if j and q["deb"] - ph[j - 1]["fin"] >= 0.7: out.append((ph[j - 1]["fin"] + 0.15, "silence", j))
        lv = np.asarray(q.get("lv", []), float)
        if len(lv) and lv.max() > 0.92:
            k = int(np.argmax(lv)); out.append((q["deb"] + k / 30.0, "pic", j))
        if q.get("emo") == "rire" or q.get("rires"): out.append((q["deb"], "rire", j))
    return out

# ------------------------------------------------------------------ storyboard
EMOTIONS_JEU = ("neutre", "rire", "cri", "colere", "pleurs", "soupir", "panique", "choc", "blase", "joie", "fier", "chuchote", "gene",
                "sceptique", "amour", "fatigue", "reflechit", "idee", "chante")
VIVES = ("cri", "colere", "choc", "panique", "joie", "rire")               # émotions jouées plus fort (style toons : on exagère)
def realiser(ph, places, B):
    """Ajoute à chaque réplique q : plan, mouvement, reaction, regard_camera (et respecte les choix de l'auteur s'il y en a)."""
    plans_auteur, jeux = {}, {}
    for x in B.get("plans") or []:
        if isinstance(x, dict) and isinstance(x.get("replique"), int): plans_auteur[x["replique"]] = x
    for x in B.get("jeu") or []:
        try: jeux[int(x.get("replique"))] = x
        except (TypeError, ValueError): pass
    silences = {j for t, ty, j in moments(ph) if ty == "silence"}
    vues = set()
    for j, q in enumerate(ph):
        n = len(places.get(q["scene"], [])); dur = q["fin"] - q["deb"]; h = _h(B["graine"], j)
        nouvelle = q["scene"] not in vues; vues.add(q["scene"])           # lieux séparés : on revient dans un décor déjà présenté
        plan, mouv = q.get("cam") or "large", "fixe"
        if q["p"] == "narrateur": plan = "large"
        elif nouvelle: plan, mouv = "large", ("recul" if j else "avance")
        elif q["emo"] in ("cri", "colere"): plan, mouv = "contre_plongee", "epaule"
        elif q["emo"] in ("pleurs", "soupir", "gene"): plan, mouv = ("plongee" if h % 2 else "serre"), "avance"
        elif q["emo"] in ("choc", "panique"): plan, mouv = "tres_serre", "zoom_choc"
        elif n >= 2:                                                       # dialogue : on varie les valeurs de plan d'une réplique à l'autre
            choix = ("serre", "epaule", "moyen", "serre", "epaule" if dur > 1.5 else "serre")
            ry_ = B.get("rythme") or {}
            if ry_.get("serre", 0) > 0.6: choix = ("serre", "tres_serre", "epaule", "serre", "tres_serre")    # la vidéo d'origine filme de près
            elif ry_.get("large", 0) > 0.6: choix = ("moyen", "large", "epaule", "moyen", "large")             # … ou de loin
            plan = choix[(j + h) % 5]
            mouvs = ("fixe", "avance", "travelling")
            cam_ = ry_.get("camera") or {}
            if cam_: mouvs = tuple(m_ for m_, v_ in sorted(cam_.items(), key=lambda x: -x[1]) if v_ > 0.12 and m_ in MOUVEMENTS) or mouvs
            if set(mouvs) <= {"fixe"}: mouvs = ("fixe", "avance", "travelling", "recul")   # vidéo d'origine en plan fixe : notre caméra reste vivante
            mouv = mouvs[h % len(mouvs)] if plan != "epaule" else "fixe"
        elif n <= 1:                                                       # seul dans son décor (appel) : serré / moyen / large en alternance
            plan = ("serre", "moyen", "tres_serre", "serre", "large")[(j + h) % 5]
            mouv = ("avance", "travelling", "recul", "avance", "fixe")[h % 5]
        elif plan == "serre" and dur > 3.0: mouv = "avance"
        if q.get("chute") and j == len(ph) - 1: plan, mouv = "serre", "avance"
        elif q.get("chute"): plan = "tres_serre" if h % 2 else "serre"
        if n <= 1 and plan in ("epaule",): plan = "serre"
        reaction = "aucune"
        if q["emo"] in ("cri", "colere"): reaction = ("choc", "bras_croises", "yeux_au_ciel")[h % 3]
        elif q["emo"] in ("blase", "sceptique"): reaction = ("sceptique", "yeux_au_ciel")[h % 2]
        elif q["emo"] == "gene" or q["texte"].rstrip().endswith("..."): reaction = "gene"
        elif q.get("chute"): reaction = ("regard_camera", "facepalm", "choc", "rire", "yeux_au_ciel")[h % 5]
        elif (B.get("rythme") or {}).get("sourires", 0) > 0.35 and h % 3 == 0: reaction = "rire"         # ça sourit beaucoup dans la vidéo
        elif q["texte"].rstrip().endswith("?"): reaction = ("sceptique", "aucune", "aucune")[h % 3]
        if q.get("rires"): reaction = "rire"                               # des rires dans la bande son : celui qui écoute rit
        a = plans_auteur.get(q["i"]) or {}
        if a.get("plan") in PLANS: plan = a["plan"]
        if a.get("mouvement") in MOUVEMENTS: mouv = a["mouvement"]
        if a.get("reaction") in REACTIONS: reaction = a["reaction"]
        if a.get("geste") in GESTES: q["geste"] = a["geste"]
        jq = jeux.get(q["i"]) or {}                                         # jeu d'acteur copié sur la vidéo d'origine (IA)
        if jq.get("emotion") in EMOTIONS_JEU: q["emo"] = jq["emotion"]
        if jq.get("geste") in GESTES: q["geste"] = jq["geste"]
        elif not a.get("geste") and B.get("postures_origine"):            # idée 29 : la posture tenue dans l'original (MediaPipe)
            import postures
            g_o = postures.geste_pendant(B["postures_origine"], q["deb"], q["fin"])
            if g_o in GESTES: q["geste"] = g_o
        try: q["intensite"] = max(1, min(3, int(jq.get("intensite") or 0))) if jq.get("intensite") else (2 if q["emo"] in VIVES else 1)
        except (TypeError, ValueError): q["intensite"] = 2 if q["emo"] in VIVES else 1
        q["plan"], q["mouvement"], q["reaction"] = plan, mouv, reaction
        q["regard_camera"] = bool(j in silences or (a.get("regard_camera") is True))
    return ph

CINE_PROBA = {"focus": 0.0, "vertige": 0.7, "tiers": 0.65, "etalonnage": 0.9, "profondeur": 0.0, "grain": 0.7, "reflets": 0.5, "son": 1.0}   # flous retirés (auteur)
def proba_cine():
    """Probabilités des effets cinéma, ajustées par les vues TikTok : un effet présent dans les vidéos les plus vues revient plus souvent."""
    p = dict(CINE_PROBA)
    try:
        import banque_visuelle; vues = banque_visuelle._vues()
        m = [(e.get("cine") or {}, vues[e["fichier"]]) for e in _memoire() if e.get("fichier") in vues and e.get("cine")]
        for k in p:
            avec = [v for c, v in m if c.get(k)]; sans = [v for c, v in m if not c.get(k)]
            if len(avec) >= 3 and len(sans) >= 3:
                r = (sum(avec) / len(avec) + 1) / (sum(sans) / len(sans) + 1)
                p[k] = float(np.clip(p[k] * r ** 0.5, 0.15, 0.95))
    except Exception as _e: __import__("pannes").avale(_e)
    return p

# ------------------------------------------------------------------ personnages dans des lieux différents (appel, visio, message…)
APPEL = r"\b(all[ôo]|je t'appelle|tu m'appelles|au t[ée]l[ée]phone|tu m'entends|je t'entends( pas| mal)?|je raccroche|raccroche|t'es o[ùu]|tu es o[ùu]|" \
        r"je suis (au|à la|à l'|devant|sur le|chez)|je te rappelle|en visio|ça capte|r[ée]seau|ma batterie)\b"

CONTEXTE_APPEL = r"\b(appel\w*|t[ée]l[ée]phon\w*|visio\w*|au bout du fil|par message|[àa] distance|facetime)\b"
MALADE = r"\b(je suis malade|j'?ai (de )?la (fi[èe]vre|grippe|gastro|crève)|clou[ée] au lit|dans mon lit|au lit|sous la couette|arr[êe]t maladie|je tousse|j'?suis malade)\b"
DEHORS = r"\b(voiture|parking|rue|dehors|trottoir|arr[êe]t de bus|en ville|devant chez)\b"

def appel_devine(sk):
    """Sans Claude (ou quand il ne l'a pas dit) : les personnages se parlent-ils à distance ? Les mots de l'appel (allô, t'es où…),
    la situation résumée par l'IA (« il appelle son père »), et la vidéo d'origine qui ne montre qu'une personne à la fois."""
    reps = sk.get("repliques") or []
    texte = " ".join(x.get("t", "") for x in reps).lower()
    D = sk.get("doublage") or {}
    formes = {re.sub(r"\s+", " ", m.group(0)) for m in re.finditer(APPEL, texte)}   # formes différentes (« t'es où ? » répété 4 fois
    n = len(formes)                                                        # dans une dispute = « tu dis n'importe quoi », pas un appel)
    fortes = {f for f in formes if not re.fullmatch(r"(t'es|tu es) o[ùu]|je suis (au|à la|à l'|devant|sur le|chez)", f)}
    nb = (D.get("visuel") or {}).get("nb_personnes") or 0; seul = nb == 1
    ensemble = nb >= 2                                                     # deux personnes à l'image en même temps : pas un appel
    try:                                                                   # Gemini a regardé toute la vidéo : ils sont au même endroit ?
        import video_ia
        V = video_ia.DERNIER or {}
        if len([p for p in V.get("personnages") or [] if isinstance(p, dict)]) >= 2 and not V.get("meme_interprete") \
                and not re.search(CONTEXTE_APPEL, str(V.get("resume") or "").lower()): ensemble = True
    except Exception as _e: __import__("pannes").avale(_e)
    try:                                                                   # Gemini a VU les personnages chacun dans un lieu différent
        V_ = __import__("video_ia").DERNIER or {}                          # (choix de l'auteur du 5 décembre, idée 12 : « Conseil de
        if V_.get("appel") is True and not V_.get("meme_interprete") and nb != 1: return True   # père », le père chez lui au téléphone)
        if V_.get("appel") is False and ensemble: return False
    except Exception as _e: __import__("pannes").avale(_e)
    if ensemble: return n >= 2                                             # (« conversation téléphonique » dans le résumé ne suffit plus)
    return n >= 2 or bool(re.search(CONTEXTE_APPEL, str(D.get("contexte") or "").lower())) or (bool(fortes) and seul)

def lieux_devines(sk, roles):
    """Où est chacun pendant l'appel : celui qui parle de la voiture, de la rue… est dehors ; le parent appelé est chez lui."""
    import decor_dessin as DD
    reps = sk.get("repliques") or []
    lignes = {r: " ".join(x.get("t", "") for x in reps if x.get("p") == r).lower() for r in roles}
    out = {}
    for r in roles:
        autres = " ".join(v for k, v in lignes.items() if k != r)
        if re.search(MALADE, lignes[r]): out[r] = "chambre"; continue          # « je suis malade, cloué au lit » : au lit, dans sa chambre
        if re.search(r"\bje suis (couch[ée]|au lit|dans mon lit|en train de dormir)|\bje (me couche|dors)\b|\bje vais me coucher\b", lignes[r]):
            out[r] = "chambre"; continue                                   # « je suis couché » : dans sa chambre (audit du 20 novembre : dessiné dans la rue)
        if re.search(r"\bje suis (au (boulot|bureau|taf|travail))\b", lignes[r]): out[r] = "bureau"; continue
        if re.search(r"\bje suis (chez moi|à la maison|à la maison)\b", lignes[r]): out[r] = "salon"; continue
        if re.search(r"\bje suis (dans la rue|dehors|en ville|au parking|sur le parking|devant)", lignes[r]): out[r] = "rue"
        elif re.search(r"\b(fiston|mon fils|ma fille|ma puce)\b", autres): out[r] = "rue"          # l'enfant qui appelle : dehors
        elif re.search(r"\b(fiston|mon fils|ma fille|ma puce)\b", lignes[r]) or re.search(r"(papa|maman)\s*[,!?]", autres): out[r] = "salon"
        elif re.search(DEHORS, lignes[r]): out[r] = "rue"                      # le parent appelé reste chez lui, même s'il parle de la voiture
    libres = [r for r in roles if r not in out]
    for r in libres: out[r] = "salon" if "rue" in out.values() else "rue"
    return {r: l for r, l in out.items() if l in DD.LIEUX}

DECOR_EN = {"rue": "quiet city street at dusk, parked car at the curb, sidewalk, street lamps, shop fronts",
            "salon": "cozy living room, sofa, posters on the wall, coffee table, lamp, television",
            "bureau": "open space office, desks, computer screens, plants", "bar": "cosy bar, counter, bottles on shelves, stools",
            "restaurant": "small restaurant, tables with checkered cloths, menu board", "magasin": "shop interior, shelves full of products, counter",
            "chambre": "messy bedroom, unmade bed with duvet and pillows, bedside table with tissues and medicine, curtains drawn"}
DECOR_EN.update(__import__("decor_metiers").DECOR_EN)                   # décors des métiers (caserne, garage, ferme…)
DECOR_EN.update(__import__("decor_lieux").DECOR_EN)                     # 39 lieux de plus (plage, gare, hôpital…)

TIERS = r"\b(la dame|cette dame|une dame|l'inconnue|une inconnue|cette (femme|fille|meuf|nana)|une (femme|fille|meuf|nana)|la (meuf|nana|fille))\b"

FAMILLE = [  # (mot, genre, âge) : un proche présenté ou montré (« je te présente mon père », « mon grand-père qui est là-bas »)
    (r"arri[eè]re[- ](?:arri[eè]re[- ])*grand[- ]p[eè]re", "h", 99), (r"arri[eè]re[- ](?:arri[eè]re[- ])*grand[- ]m[eè]re", "f", 97),
    (r"grand[- ]p[eè]re|papi|papy", "h", 80), (r"grand[- ]m[eè]re|mamie|mamy", "f", 78), (r"p[eè]re|daron|papa", "h", 55),
    (r"m[eè]re|daronne|maman", "f", 52), (r"fr[eè]re|frangin", "h", 20), (r"s[oœ]eur|frangine", "f", 19),
    (r"fils", "h", 10), (r"fille", "f", 10), (r"copine|femme", "f", 30), (r"copain|mari", "h", 32)]
_PROCHE = r"(?:mon|ma|son|sa|ton|ta|notre|votre)\s+((?:arri[eè]re[- ])*(?:grand[- ])?[\w-]+)"


def famille_presentee(sk):
    """Les proches qu'un personnage présente ou montre (« je te présente mon père et mon grand-père », « mon arrière-grand-père qui
    est là-bas », « son père qui est là ») : ils sont dans la pièce mais ne parlent pas -> compagnons dessinés à côté de lui."""
    vus, out = [], []
    for x in [x for x in sk.get("repliques") or [] if x.get("p") != "narrateur"]:
        t = x.get("t", "").lower()
        for ph in re.split(r"[.!?…]", t):
            if not re.search(r"\b(pr[ée]sente|qui est l[àa]|qui sont l[àa]|qui est ici|est l[àa][- ]bas|voici)\b", ph): continue
            if re.search(r"\b(vocal|message|appel|t[ée]l[ée]phone|portable|pas l[àa]|absent|chez lui|chez elle)\b", ph): continue   # il n'est pas là
            for nom in re.findall(_PROCHE, ph):
                for motif, genre, age in FAMILLE:
                    if re.fullmatch(motif, nom):
                        cle = re.sub(r"[- ]", "", nom)
                        if cle not in vus:
                            vus.append(cle); out.append({"avec": x["p"], "genre": genre, "age": age, "geste": "attend",
                                                         "description": f"{nom} (présenté, muet, à côté)"})
                        break
    return out[:3]


def figurants_devines(sk):
    """Sans Claude : une personne muette dont un personnage parle (« la dame », « une inconnue », « cette fille »…) est dessinée
    à côté de celui qui la voit, et lui fait signe."""
    reps = [x for x in sk.get("repliques") or [] if x.get("p") != "narrateur"]
    compte = {}
    for x in reps:
        n = len(re.findall(TIERS, x.get("t", "").lower()))
        if n and not re.search(r"\b(je|j')\b.{0,12}\b(suis|m'appelle)\b", x.get("t", "").lower()[:20]): compte[x["p"]] = compte.get(x["p"], 0) + n
    if not compte: return []
    tout = " ".join(x.get("t", "") for x in reps).lower()
    lieux = (sk.get("studio") or {}).get("lieux_de") if isinstance(sk.get("studio"), dict) else None
    avec = max(compte, key=lambda r: (lieux or {}).get(r) == "rue" if lieux else compte[r])
    if lieux and lieux.get(avec) != "rue": avec = max(compte, key=compte.get)
    f = {"avec": avec, "genre": "f", "age": 28, "geste": "signe", "description": "la personne dont on parle, à côté de lui"}
    if re.search(r"m[èe]re no[ëe]l", tout): f.update(haut="robe", c_haut="rouge", chapeau="bonnet", description="une femme apprêtée en mère Noël")
    return [f]

def gag_dans_le_sujet(sk, gag):
    """Un gag écrit dans le décor doit parler de l'histoire (un mot commun avec le dialogue ou la situation), pas de l'actualité."""
    racines = lambda t: {w[:5] for w in re.findall(r"[a-zàâçéèêëîïôûùüÿœ]{5,}", t.lower())}
    histoire = " ".join(x.get("t", "") for x in sk.get("repliques") or []) + " " + str((sk.get("doublage") or {}).get("contexte") or "") + " " + str(sk.get("sujet") or "")
    r = racines(gag)
    if ((sk.get("doublage") or {}).get("visuel") or {}).get("nb_plans"): return True   # l'IA a vu la vidéo d'origine : affiche recopiée
    return len(r) < 3 or bool(r & racines(histoire))                         # gag très court (« Eau : 12 € ») : toujours accepté

def accorder_roles(sk, genres=None):
    """L'IA décrit parfois les personnes (« personnages », « costumes ») sous d'autres rôles que ceux qui parlent : le fils de 15 ans
    rangé sous « presentateur » alors que sa voix est jouée par « envoyee ». On remet chaque description sur le bon rôle (genre de la
    voix, ado d'après le dialogue) ; une description restée sans voix devient une personne muette à côté (figurant)."""
    S = sk.get("studio") if isinstance(sk.get("studio"), dict) else None
    if not S or not isinstance(S.get("personnages"), dict): return 0
    P, C = S["personnages"], S.get("costumes") if isinstance(S.get("costumes"), dict) else {}
    reps = sk.get("repliques") or []
    parlants = [r for r in dict.fromkeys(x["p"] for x in reps) if r != "narrateur"]
    lignes = {r: " ".join(x.get("t", "") for x in reps if x.get("p") == r).lower() for r in parlants}
    genres = genres or {}
    def jeune(r):
        autres = " ".join(v for k, v in lignes.items() if k != r)
        return bool(re.search(r"(^|[.!?…]\s+)(papa|maman)\s*,|,\s*(papa|maman)\s*([.!?…]|$)", lignes.get(r, "")) or
                    re.search(r"\b(fiston|mon fils|ma fille|ma puce)\b", autres))
    def colle(r, d):
        if not isinstance(d, dict): return False
        g = genres.get(r)
        if g in ("h", "f") and d.get("genre") in ("h", "f") and d["genre"] != g: return False
        try: age = age_num(d.get("age"))
        except (TypeError, ValueError): age = 30
        return not (jeune(r) and age >= 18)
    faits = 0
    for r in parlants:
        if colle(r, P.get(r)): continue
        cand = [k for k in P if k not in parlants and colle(r, P.get(k))] or [k for k in parlants if k != r and colle(r, P.get(k)) and not colle(k, P.get(k))]
        if not cand: continue
        k = cand[0]
        P[r], P[k] = P[k], P.get(r)
        if C: C[r], C[k] = C.get(k), C.get(r)
        faits += 1
    for k in [k for k in list(P) if k not in parlants and k != "narrateur"]:      # décrit mais muet : une personne à côté
        d = P.pop(k) or {}; c = C.pop(k, None) or {} if C else {}
        if not isinstance(d, dict) or not re.search(TIERS, " ".join(lignes.values())): continue
        if any(isinstance(f, dict) for f in S.get("figurants") or []): continue
        avec = max(parlants, key=lambda r: len(re.findall(TIERS, lignes[r]))) if parlants else None
        if avec: S["figurants"] = [dict({x: c[x] for x in ("haut", "c_haut", "bas", "chapeau", "details") if isinstance(c, dict) and x in c},
                                        avec=avec, genre=d.get("genre"), age=d.get("age"), geste="signe", description="personne vue dans la vidéo")]
    for r in parlants:
        if C.get(r) is None: C.pop(r, None)
        if P.get(r) is None: P.pop(r, None)
    return faits

def separer_lieux(sk):
    """Quand les personnages ne sont PAS au même endroit (au téléphone, en visio, l'un chez lui et l'autre en ville), chacun a
    son propre décor : une scène par personnage, et le montage passe de l'un à l'autre au rythme des répliques (coupe franche).
    Claude le dit (studio → "lieux_separes" : {rôle: décor en anglais}, "moyen" : telephone / visio / message) ; sans Claude,
    le robot le devine aux mots de l'appel (allô, t'es où, je suis au…). Modifie sk (découpage, objets) ; renvoie True si séparés."""
    if sk.get("_separes"): return True
    reps = sk.get("repliques") or []
    S = sk.get("studio") if isinstance(sk.get("studio"), dict) else {}
    parlants = [r for r in dict.fromkeys(x["p"] for x in reps) if r != "narrateur"]
    sep = S.get("lieux_separes") if isinstance(S.get("lieux_separes"), dict) else {}
    sep = {r: (v.get("decor") if isinstance(v, dict) else str(v or "")) for r, v in sep.items() if r in parlants}
    moyen = str(S.get("moyen") or "").lower()
    texte = " ".join(x.get("t", "") for x in reps).lower()
    if sep and sk.get("doublage") and not appel_devine(sk):               # son TikTok : l'IA gratuite voyait un appel partout (« Est-ce
        print("  lieux séparés proposés par l'IA refusés : rien dans le son ne dit qu'ils se parlent à distance", flush=True)
        sep = {}; S.pop("lieux_separes", None); S.pop("moyen", None); S.pop("lieux_de", None)   # que tu veux m'épouser ? » au téléphone)
        if isinstance(S.get("lieux"), list): S["lieux"] = S["lieux"][:1]
        for x in reps:
            if x.get("objet") == "telephone" and not re.search(r"t[ée]l[ée]phone|portable|appel|message|photo", x.get("t", "").lower()): x.pop("objet")
    if len(sep) < 2 and not S.get("lieux_separes") and len(parlants) >= 2 and appel_devine(sk):
        sep = {r: "" for r in parlants[:2]}; moyen = moyen or "telephone"            # repli gratuit : un appel deviné aux mots
        S["lieux_de"] = {**lieux_devines(sk, parlants[:2]), **(S.get("lieux_de") if isinstance(S.get("lieux_de"), dict) else {})}
    if len(sep) < 2: return False
    if not moyen and re.search(r"t[ée]l[ée]phon|appel|all[ôo]\b|au bout du fil", texte + " " + str((sk.get("doublage") or {}).get("contexte") or "").lower()):
        moyen = "telephone"                                                # un appel : chacun son téléphone en main (même si l'IA ne l'a pas dit)
    ordre = list(sep); scene_de = {r: k for k, r in enumerate(ordre)}
    lieux_role0 = S.get("lieux_de") if isinstance(S.get("lieux_de"), dict) else {}
    vus = S.get("decors_vus") if isinstance(S.get("decors_vus"), dict) else {}  # décor vu derrière chacun dans la vidéo d'origine (IA)
    sep = {r: (sep[r] or str(vus.get(r) or "")) for r in sep}
    for r in sep:                                                          # le malade au téléphone est au lit, dans sa chambre
        if re.search(MALADE, " ".join(x.get("t", "") for x in reps if x.get("p") == r).lower() + " " + str(sep[r]).lower()):
            lieux_role0 = dict(lieux_role0, **{r: "chambre"}); S["lieux_de"] = lieux_role0; sep[r] = DECOR_EN["chambre"]
    dec = [{"scene": str(k + 1), "repliques": [], "lieu": "", "son": "", "duree": 0,
            "decor": re.sub(r"[^\w\s,.'-]", "", sep[r] or DECOR_EN.get(lieux_role0.get(r), ""))[:160]} for k, r in enumerate(ordre)]
    k_prec = 0
    for i, x in enumerate(reps):
        k_prec = scene_de.get(x["p"], k_prec); dec[k_prec]["repliques"].append(i)     # voix off et 3e personnage : là où l'on est
    dec = [d for d in dec if d["repliques"]]
    if len(dec) < 2: return False
    lieux_role = S.get("lieux_de") if isinstance(S.get("lieux_de"), dict) else {}
    if lieux_role: S["lieux"] = [lieux_role.get(r) for r in ordre if any(reps[i]["p"] == r for i in range(len(reps)))]
    else: S.pop("lieux", None)                                                     # les anciens lieux ne correspondent plus aux scènes
    sk["decoupage"] = [dict(d, scene=str(k + 1)) for k, d in enumerate(dec)]
    if moyen in ("telephone", "visio", "tel", "téléphone", "appel"):              # chacun son téléphone en main
        for x in reps:
            if x["p"] != "narrateur" and not x.get("objet"): x["objet"] = "telephone"
    sk["_separes"] = True
    if S: sk["studio"] = S
    return True

def resynchroniser_lieux(sk):
    """Lieux séparés (appel, écran coupé en deux) : chaque personnage reste dans SON décor. Audit du 23 novembre 2026 (« Ouais,
    qu'est-ce que tu veux ») : des répliques changées de personnage APRÈS le découpage (dernier contrôle des voix, compte rendu,
    « Corriger qui parle ») restaient dans la scène de l'ancien personnage, et les deux personnages apparaissaient dans chaque moitié
    de l'écran. Ici chaque réplique repart dans la scène de son personnage (celle où il a le plus de répliques ; deux personnages
    jamais dans la même). Renvoie le nombre de répliques déplacées."""
    if not sk.get("_separes"): return 0
    dec = sk.get("decoupage") or []
    reps = sk.get("repliques") or []
    if len(dec) < 2: return 0
    from collections import Counter
    compte = {}
    for k, sc in enumerate(dec):
        for i in sc.get("repliques") or []:
            if i < len(reps) and reps[i].get("p") not in (None, "narrateur"): compte.setdefault(reps[i]["p"], Counter())[k] += 1
    scene_de, prises = {}, set()
    for role, c in sorted(compte.items(), key=lambda x: -sum(x[1].values())):   # le plus bavard choisit d'abord
        libres = [k for k, _ in c.most_common() if k not in prises] or [k for k in range(len(dec)) if k not in prises]
        if not libres: continue
        scene_de[role] = libres[0]; prises.add(libres[0])
    if len(scene_de) < 2: return 0
    avant = {i: k for k, sc in enumerate(dec) for i in sc.get("repliques") or []}
    nouv = [[] for _ in dec]; k_prec, n = 0, 0
    for i, r in enumerate(reps):
        k = scene_de.get(r.get("p"), avant.get(i, k_prec))
        if avant.get(i) is not None and avant[i] != k: n += 1
        nouv[k].append(i); k_prec = k
    for sc, l in zip(dec, nouv): sc["repliques"] = l
    sk["decoupage"] = [sc for sc in dec if sc["repliques"]]
    if n: print(f"  lieux séparés : {n} réplique(s) remise(s) dans le décor de leur personnage", flush=True)
    return n


def une_scene(sk):
    """Son TikTok (demande de l'auteur, 31 octobre 2026) : la vidéo d'origine se passe dans UN seul lieu. L'IA découpait parfois le son
    en plusieurs scènes : changement de décor inutile, personnages qui ressortaient et rentraient en marchant (bruits de pas « toc toc
    toc »). Toutes les répliques restent dans la scène la plus longue (son décor) ; seuls les lieux séparés (appel, visio) gardent
    un décor par personnage. UNE_SCENE=0 pour garder le découpage de l'IA. Renvoie True si le découpage a changé."""
    dec = [d for d in (sk.get("decoupage") or []) if isinstance(d, dict) and d.get("repliques")]
    if len(dec) < 2 or sk.get("_separes") or os.environ.get("UNE_SCENE", "1") == "0": return False
    k = max(range(len(dec)), key=lambda j: len(dec[j]["repliques"]))
    sk["decoupage"] = [dict(dec[k], scene="1", repliques=list(range(len(sk.get("repliques") or []))))]
    S = sk.get("studio") if isinstance(sk.get("studio"), dict) else {}
    if isinstance(S.get("lieux"), list) and len(S["lieux"]) > k: S["lieux"] = [S["lieux"][k]]
    if isinstance(sk.get("fiche"), dict) and "decoupage" in sk["fiche"]: sk["fiche"]["decoupage"] = sk["decoupage"]
    return True

def muets_vus(sk):
    """Personnes que Gemini a VUES dans l'original sans qu'elles parlent (sk["doublage"]["muets_vus"], 5 décembre, idée 16) : dessinées
    à côté du personnage principal, en attente ; homme / femme d'après la description. MUETS_VUS=0 pour couper."""
    if os.environ.get("MUETS_VUS", "1") == "0" or not isinstance(sk.get("doublage"), dict): return []
    reps = sk.get("repliques") or []
    principal = next((r for r, _ in __import__("collections").Counter(x.get("p") for x in reps if x.get("p") not in (None, "narrateur")
                                                                        and not x.get("_hors_champ")).most_common(1)), None)
    if not principal: return []
    out = []
    for m in sk["doublage"].get("muets_vus") or []:
        d = str(m.get("description") or "").lower()
        genre = "f" if re.search(r"\b(femme|fille|dame|jeune femme|adolescente|élève fille|elle)\b", d) else \
            "h" if re.search(r"\b(homme|garçon|gar[cç]on|monsieur|mec|adolescent|il)\b", d) else None
        out.append({"avec": principal, "genre": genre, "geste": "attend", "description": m.get("description") or ""})
    return out


def compagnons(sk, dec, lieux, moment, graine):
    """Personnages muets qui jouent dans la scène (vus dans la vidéo ou suggérés par l'histoire) : « une femme très apprêtée lui
    fait signe à côté de sa voiture »… Claude : studio → "figurants" : [{"avec": rôle, "genre", "age", "geste": coucou / signe /
    danse / attend / telephone / rit / boit, "haut", "c_haut", "description"}]. Dessinés près du personnage, à sa taille."""
    S = sk.get("studio") if isinstance(sk.get("studio"), dict) else {}
    out = []
    liste = [f for f in (S.get("figurants") or []) if isinstance(f, dict)] or famille_presentee(sk) or figurants_devines(sk) or muets_vus(sk)
    if liste and sk.get("doublage"):                                       # son TikTok : jamais plus de monde que dans l'original
        D = sk["doublage"]; V = D.get("visuel") if isinstance(D.get("visuel"), dict) else {}
        n_max = D.get("nb_vus") or V.get("nb_personnes")
        f_ = D.get("fil") if isinstance(D.get("fil"), dict) else {}
        if f_.get("personnes"):                                            # (22 décembre : on sait qui est à l'image, plan par plan ; « Bonjour
            n_max = max(int(n_max or 0), len({x["p"] for x in sk.get("repliques") or [] if x.get("p") != "narrateur"}) + len(D.get("muets_vus") or []))   # Madame » ajoutait une 3e personne)
        parl = {x["p"] for x in sk.get("repliques") or [] if x.get("p") != "narrateur"}
        if isinstance(n_max, (int, float)) and n_max >= len(parl) and len(parl) + len(liste) > n_max and not sk.get("_separes"):   # (appel :
                                                                           # une personne par image ; moins de monde vu que de voix : compte peu sûr)
            print(f"  personne muette en plus non dessinée : {int(n_max)} personne(s) à l'image dans l'original, {len(parl)} qui parlent", flush=True)
            liste = liste[:max(0, int(n_max) - len(parl))]
    for k, f in enumerate(liste[:3]):
        avec = f.get("avec"); reps = sk.get("repliques") or []
        sc = next((j for j, d in enumerate(dec) if any(i < len(reps) and reps[i]["p"] == avec for i in d.get("repliques", []))), None)
        if sc is None: continue
        geste = str(f.get("geste") or "attend").lower()
        geste = geste if geste in ("coucou", "signe", "danse", "attend", "telephone", "rit", "boit") else "attend"
        genre = f.get("genre") if f.get("genre") in ("h", "f") else None
        tout = " ".join(x.get("t", "") for x in reps).lower() + " " + str(f.get("description") or "").lower()
        if genre is None and re.search(r"\b(dame|femme|fille|inconnue|meuf|nana|elle)\b", str(f.get("description") or "").lower()): genre = "f"
        c = tenue("noeud" if genre == "f" else "meche", "client", lieux[min(sc, len(lieux) - 1)], moment, graine + 301 + k)
        cv = _costume_valide({x: f[x] for x in ("haut", "c_haut", "bas", "c_bas", "chaussures", "chapeau", "c_chapeau", "details") if x in f})
        if cv: c.update(cv)
        if genre == "f":                                                   # une femme : jamais de barbe, bijoux et maquillage
            det = [d for d in c.get("details") or () if d not in ("moustache", "barbe", "barbe_courte", "barbe_pleine", "bouc", "favoris", "cravate", "noeud_pap")]
            for d in ("boucles_oreilles", "rouge_levres", "collier"):
                if d not in det: det.append(d)
            c["details"] = tuple(det[:6])
            if c.get("haut") not in ("robe", "blouse", "debardeur", "tshirt", "gilet", "col_roule", "pull"): c["haut"] = "robe"
        if re.search(r"m[èe]re no[ëe]l", tout):                            # tenue de mère Noël : rouge, bonnet rouge
            c.update(haut="robe", c_haut=NOMS_COULEURS["rouge"], c_motif=M._fonce(NOMS_COULEURS["rouge"], 0.72), motif="uni",
                     chapeau="bonnet", c_chapeau=NOMS_COULEURS["rouge"], bas="jupe", c_bas=NOMS_COULEURS["rouge"])
        try: age = int(age_num(f.get("age"), 0)) or None
        except (TypeError, ValueError): age = None
        cheveux = None
        if genre == "f" and (c.get("chapeau") or re.search(r"\b(apprêt|bien foutue|belle|sexy|canon)", tout)):
            cheveux = ("long", "ondule", "mi_long")[k % 3]                     # longs cheveux qui dépassent du bonnet : on la reconnaît
        fiche = _humain().creer(graine + 700 + 13 * k, genre=genre, age=age, barbe="" if genre == "f" else None,
                                lunettes="" if genre == "f" else None, cheveux=cheveux)
        if genre == "f": fiche.update(maquillage=True, sourcils=min(fiche.get("sourcils", 1.0), 0.85), levres=max(fiche.get("levres", 1.0), 1.2))
        out.append(dict(scene=sc, avec=avec, activite=geste, compagnon=True, costume=c, perso="noeud" if genre == "f" else "meche", x=0,
                        fiche=fiche, description=str(f.get("description") or "")[:120]))
    return out

LIEUX_ASSIS = ("bureau", "salon", "restaurant", "administration", "classe", "bar", "cabinet_medical", "palais", "voiture", "cockpit", "coiffeur")
# gestes à deux, déclenchés par les mots de la réplique (le personnage s'approche, sa main atteint vraiment l'autre)
GESTES_DUO = [("gifle", r"\b(gifle|claque|baffe|giffle|je vais te (mettre|coller|en mettre) une|paf)\b"),   # (21 novembre, idée 13)
              ("calin", r"\b(c[âa]lin|viens dans mes bras|dans tes bras|serre-moi|fais-moi un bisou)\b"),
              ("main", r"\b(enchant[ée]e?|serre la main|serrer la main|marché conclu|c'est un deal|on fait affaire|ravi de te rencontrer)\b"),
              ("recule", r"\b(recule|l[âa]che-moi|laisse-moi tranquille|ne me touche pas|touche-moi pas|bas les pattes)\b"),
              ("tope", r"\b(tope|bravo|yes|trop bien|on l'a fait|g[ée]nial|check|bien jou[ée])\b"),
              ("epaule", r"\b(calme-toi|t'inqui[eè]te|courage|d[ée]sol[ée]e?|mon pote|ma belle|mon grand|ça va aller|pas grave)\b"),
              ("donne", r"\b(tiens|prends[- ]le|prends[- ]la|voil[àa] (ton|ta|tes|le|la)|cadeau pour toi)\b"),
              ("pousse", r"\b(d[ée]gage|pousse-toi|va-t'en|sors d'ici|laisse-moi passer)\b")]

def geste_duo(texte):
    t = (texte or "").lower()
    for nom, motif in GESTES_DUO:
        if re.search(motif, t): return nom
    return None

# ------------------------------------------------------------------ consigne de direction artistique pour Claude (mode payant)
CADENCES = {"rapide": 0.72, "normal": 1.0, "pose": 1.35}

def _regles():
    try:
        import qualite; return qualite.regles_apprises()                   # erreurs relevées par le jury qualité qui reviennent souvent
    except Exception: return ""

def consigne_studio():
    """Bloc « studio » des consignes de Claude (doublage TikTok et sketchs écrits) : tout ce que le moteur sait dessiner et monter.
    Les listes viennent du code : chaque nouveauté (tenue, coiffure, lieu, plan…) y apparaît d'elle-même."""
    import decor_dessin as DD, humain as H_, bruitages as BR_
    BRUITAGES_TENDANCE = list(BR_.CATALOGUE)
    L = ", ".join
    return f"""- "studio" : la direction artistique de la vidéo. Le moteur dessine tout lui-même dans le style « toons » des chaînes TikTok :
  personnages ADULTES à grosse tête ronde blanche posée sur le col, yeux en ovales noirs, épaules carrées, trait noir épais, avec le
  MAXIMUM DE DÉTAILS (tenues, coiffures, barbes, chapeaux, accessoires, rides, maquillage, décors remplis d'objets). Choisis UNIQUEMENT
  dans les listes :
  "moment" = matin, jour, soir ou nuit ; "lieux" = un lieu par scène parmi {L(DD.LIEUX)} ;
  "costumes" = pour chaque rôle dessiné (presentateur, invite, envoyee) la tenue qui raconte qui il est dans la scène :
  "haut" parmi {L(M.HAUTS)}, "c_haut" = une couleur parmi {L(NOMS_COULEURS)}, "motif" parmi {L(M.MOTIFS)}, "bas" parmi {L(M.BAS)},
  "chaussures" parmi {L(M.CHAUSSURES)}, "details" (0 à 5) parmi {L(M.DETAILS)},
  "chapeau" (facultatif) parmi {L(M.CHAPEAUX)} avec "c_chapeau" (couleur), "cheveux" parmi {L(M.COIFFURES)} et "c_cheveux" (couleur) ;
  époque ou métier évident : habille-les en conséquence (préhistoire : tunique motif taches + barbe + cheveux herisse ; roi, reine,
  Versailles : redingote ou robe + anglaises + tricorne ou couronne ; police : uniforme + casquette ; chantier : casque_chantier ;
  cuisinier : tablier + toque ; plage : hawai motif fleurs + bob…) ;
  "metiers" = (facultatif) pour un rôle dont on ENTEND le métier (il le dit, on l'appelle « docteur », on lui demande « t'es
  plombier ? »), son métier parmi {L(__import__("metiers").CATALOGUE)} : le moteur l'habille du costume complet et lui met son outil
  en main (pompier : veste à bandes + casque rouge + lance ; médecin : blouse + stéthoscope…) ; jamais pour un métier juste cité ;
  "personnages" = pour chaque rôle dessiné, la personne qui le joue (casting libre, différent à chaque vidéo) : "genre" (h ou f),
  "age" (nombre), "taille" (1 = adulte moyen ; ado ≈ 0.8 ; enfant ≈ 0.65), "corpulence" (0 = mince à 1 = fort),
  "cheveux" parmi {L(sorted(set(H_.COIFFURES_H + H_.COIFFURES_F + M.GR.COIFFURES)))}, "barbe" parmi trois_jours, moustache, bouc ou rien (JAMAIS de grosse barbe : une barbe mal rasée au plus),
  "espece" SEULEMENT si ce personnage n'est PAS un humain dans la vidéo d'origine (un animal ou un objet qui parle) : chat, chien,
  lapin, souris, oiseau, poisson, steak, pizza, oeuf, banane, voiture, frigo, telephone, verre, croissant, ou "objet:<nom>" pour un
  autre objet (le moteur le dessine avec un visage, des pattes ou de petits bras).
  L'ÂGE, le genre et la taille doivent coller au DIALOGUE, à la voix et à la vidéo : celui qu'on appelle « fiston », « mon fils »,
  « ma puce », ou qui dit « papa, … », « maman, … » est un ADO (13-16 ans : plus petit, cheveux courts de son âge, JAMAIS de barbe)
  ou un enfant si le contexte le dit ; ses parents sont plus âgés ; un patron, un client, un prof… ont l'âge du rôle ;
  "lieux_separes" (seulement si les personnages ne sont PAS au même endroit : au téléphone, en visio, par message, l'un chez lui et
  l'autre en ville) = {{rôle: décor EN ANGLAIS de l'endroit où IL se trouve, précis et détaillé}} ; "lieux_de" = {{rôle: lieu parmi
  {L(DD.LIEUX)}}} ; "moyen" = telephone, visio ou message. Le moteur donne alors un décor à chacun et passe de l'un à l'autre à
  chaque réplique (coupe franche), sans jamais les mettre ensemble ;
  "figurants" (facultatif, au plus 3) = les personnes MUETTES dont l'histoire parle ou qu'on voit dans la vidéo, qui jouent dans la
  scène à côté d'un personnage : [{{"avec": rôle, "description", "genre", "age", "geste": coucou, signe (« viens »), danse, attend,
  telephone, rit ou boit, "haut", "c_haut", "bas", "chapeau", "details"}}] (ex. : une femme très apprêtée en tenue de mère Noël qui
  fait signe au fils à côté de sa voiture). Imagine tous ces détails de l'histoire SANS qu'on te les demande ;
  "gags" = 1 à 3 textes très courts et drôles écrits dans le décor (affiche, tableau, enseigne, post-it), liés à la situation ;
  "ambiances" parmi vapeur, poussiere, pluie, neige, neon, orage ;
  "cadence" = rapide, normal ou pose : le rythme du montage (rapide pour les disputes et les échanges vifs, pose pour l'émotion) ;
  "jeu" = le JEU D'ACTEUR de chaque réplique (copié sur la vidéo d'origine quand tu la vois, en le poussant un peu plus loin pour
  l'humour : grimaces et gestes EXAGÉRÉS façon toons) : [{{"replique": n, "emotion" parmi {L(EMOTIONS_JEU)}, "geste" parmi {L(GESTES)},
  "intensite": 1 (calme), 2 (marqué) ou 3 (très exagéré)}}] — mains sur le visage = facepalm, doigt pointé = pointe, bras levés = desespoir… ;
  "plans" = pour les répliques importantes (n° de réplique) : "plan" parmi {L(PLANS)}, "mouvement" parmi {L(MOUVEMENTS)},
  "geste" parmi {L(GESTES)}, "reaction" de celui qui écoute parmi {L(REACTIONS)}. Le moteur découpe déjà chaque réplique en plusieurs
  plans (serrés, larges, réactions de celui qui écoute), calés sur la voix, avec des mouvements de caméra et des passages fluides
  (coupe, glissé, filé, zoom) : ton choix fixe le premier plan de la réplique et les moments forts (serré ou très serré pour les
  chutes, contre-plongée pour celui qui s'énerve, plongée pour celui qui se fait écraser, regard caméra pour les silences gênants) ;
  "decoupe" (facultatif, comme un vrai storyboard) = pour les répliques que tu veux monter toi-même : {{"replique": n, "plans": [
  {{"debut": fraction de la réplique entre 0 et 1, "plan": …, "cible": rôle filmé (celui qui parle ou celui qui écoute),
  "mouvement": … ou vertige, "passage": coupe, glisse, file ou zoom}}, …]}} — alterne serré / large, montre les réactions ;
  "cine" (facultatif) = effets de l'épisode, vrai ou faux : vertige, tiers (règle des tiers), etalonnage (couleur selon
  l'émotion), grain, reflets, son (ambiance, musique) — l'image reste toujours NETTE (aucun flou sur les personnages ni le décor) ;
  "bruitages" (facultatif) = bruitages « tendance » des vidéos d'humour TikTok, au plus un par réplique et pas plus d'un toutes les
  3 secondes : [{{"replique": n, "son": …}}] avec son parmi {L(BRUITAGES_TENDANCE)} (vine_boom/dun_dun : vanne ou révélation,
  klaxon_clown : quelqu'un se ridiculise, sifflet_chute : échec, criquets/os_craque : blanc gênant, violon_triste : fausse tristesse,
  caisse : argent, clavier/glitch : ordinateur ou bug…) ; JAMAIS de rires enregistrés.""" + _regles()

# ------------------------------------------------------------------ découpage : plusieurs plans par réplique, calés sur le son
SERRES = ("serre", "tres_serre", "epaule", "plongee", "contre_plongee")
LARGES = ("large", "moyen")
DUREE_PLAN = {"cri": 0.8, "colere": 0.9, "panique": 0.8, "choc": 0.95, "rire": 1.1, "joie": 1.2, "sceptique": 1.4,
              "pleurs": 2.4, "soupir": 2.2, "triste": 2.4, "fatigue": 2.4, "gene": 1.7}

def _coupe_sur_le_son(lv, fps, t_deb, t_ideal, marge=0.28):
    """Instant de coupe proche de t_ideal : de préférence dans un creux de la voix (entre deux mots), sinon sur une attaque (un mot appuyé)."""
    k0 = int((t_ideal - marge - t_deb) * fps); k1 = int((t_ideal + marge - t_deb) * fps)
    k0, k1 = max(1, k0), min(len(lv) - 2, k1)
    if k1 <= k0: return t_ideal
    seg = np.asarray(lv[k0:k1], np.float32); i = int(np.argmin(seg))
    if seg[i] < 0.25: return t_deb + (k0 + i) / fps                       # une respiration, un blanc entre deux mots
    d = np.diff(np.asarray(lv[k0 - 1:k1], np.float32)); i = int(np.argmax(d))
    return t_deb + (k0 + i) / fps                                          # sinon : on coupe sur l'attaque d'un mot

PASSAGES = ("coupe", "glisse", "file", "zoom")

def _decoupe_claude(S, roles):
    """Découpage plan par plan proposé par Claude (mode payant), vérifié : {n° de réplique: [plans]}."""
    out = {}
    for d in (S.get("decoupe") or []) if isinstance(S.get("decoupe"), list) else []:
        try:
            n = int(d.get("replique")); pl = []
            for x in d.get("plans") or []:
                deb = float(x.get("debut", 0)); plan = x.get("plan") if x.get("plan") in PLANS else None
                if not plan or not 0 <= deb < 1: continue
                pl.append(dict(debut=deb, plan=plan, cible=x.get("cible") if x.get("cible") in roles else None,
                               mouvement=x.get("mouvement") if x.get("mouvement") in MOUVEMENTS else None,
                               passage=x.get("passage") if x.get("passage") in PASSAGES else None))
            if pl: out[n] = sorted(pl, key=lambda x: x["debut"])[:6]
        except (AttributeError, TypeError, ValueError): continue
    return out

REACTION_MAX = 1.0                                                         # plan de réaction : 1 s au plus pendant que l'autre parle

def plans_larges(plans):
    """Montage « plan large » (choix de l'auteur, octobre 2026) : un seul plan large et FIXE par scène, où l'on voit tout le monde
    (les deux personnages qui se parlent), sans zoom ni mouvement de caméra ; on ne coupe qu'au changement de scène."""
    out = []
    for p in plans:
        if out and out[-1]["scene"] == p["scene"]: out[-1]["t1"] = max(out[-1]["t1"], p["t1"]); continue
        out.append(dict(p, plan="large", mouvement="fixe", passage="coupe", force=0.0))
    return out


def decouper(ph, places, B, fps=30):
    """Montage dynamique : chaque réplique est découpée en plusieurs plans selon son énergie et son émotion (dispute : coupes rapides,
    émotion : plans longs), en alternant plans serrés et plans larges, celui qui parle et celui qui écoute, avec un mouvement de
    caméra par plan et un « passage » d'un plan à l'autre (coupe franche, glissé, filé, zoom). Les coupes tombent entre deux mots
    ou sur un mot appuyé. Renvoie la liste des plans : dict(t0, t1, scene, cible, plan, mouvement, force, passage, i)."""
    ry_ = B.get("rythme") or {}
    ref = float(ry_.get("duree_plan") or 2.0)                              # durée moyenne des plans de la vidéo d'origine
    k_ref = float(np.clip(ref / 2.0, 0.6, 1.4))
    k_ref *= CADENCES.get(B.get("cadence"), 1.0)                          # rythme voulu par Claude (mode payant)
    plans, prec = [], None
    for j, q in enumerate(ph):
        sc = q["scene"]; roles = places.get(sc, []); autres = [r for r in roles if r != q["p"]]
        t0 = q["deb"] - (0.08 if j and ph[j - 1]["scene"] == sc else 0.0)     # on coupe un poil AVANT que la voix démarre : plus fluide
        t1 = ph[j + 1]["deb"] - 0.08 if j + 1 < len(ph) and ph[j + 1]["scene"] == sc else max(q["fin"], t0 + 0.3)
        if j + 1 < len(ph) and ph[j + 1]["scene"] != sc: t1 = q["fin"] + 0.05
        lv = np.asarray(q.get("lv") if q.get("lv") is not None else [0.5], np.float32)
        energie = float(np.mean(lv)) if len(lv) else 0.4
        d_cible = DUREE_PLAN.get(q["emo"], 1.35) * (1.2 - 0.45 * min(1.0, energie)) * k_ref
        if q.get("chute") or q["p"] == "narrateur" or j == len(ph) - 1: d_cible = 99   # la chute se joue en un seul plan
        n = max(1 if (t1 - t0) < 1.6 or d_cible > 50 else 2, int(round((t1 - t0) / max(0.7, d_cible))))
        dc = (B.get("decoupe") or {}).get(q["i"])                          # storyboard de Claude pour cette réplique
        if dc:
            dc = [x for x in dc if x["debut"] < 0.95] or dc[:1]; dc[0] = dict(dc[0], debut=0.0)
            coupes = [t0] + [_coupe_sur_le_son(lv, fps, q["deb"], t0 + (t1 - t0) * x["debut"], 0.2) for x in dc[1:]] + [t1]
        else:
            coupes = [t0] + [_coupe_sur_le_son(lv, fps, q["deb"], t0 + (t1 - t0) * k / n) for k in range(1, n)] + [t1]
            orig = [c for c in B.get("coupes_origine") or [] if t0 + 0.5 < c < t1 - 0.5]   # doublage : les coupes de la vidéo d'origine
            if orig: coupes = [t0] + orig + [t1]
        coupes = sorted(set(round(c, 3) for c in coupes))
        for k in range(len(coupes) - 1):
            a_, b_ = coupes[k], coupes[k + 1]
            if b_ - a_ < 0.45 and plans and k: plans[-1]["t1"] = b_; continue   # jamais de plan trop court
            h = _h(B.get("graine", 0), j, k)
            if k == 0: cible, plan = q["p"], q.get("plan") or "serre"       # 1er plan de la réplique : celui du storyboard
            else:
                options = []
                if autres and q["p"] != "narrateur": options += [("ecoute", "serre"), ("ecoute", "tres_serre")]   # la réaction de celui qui écoute
                if len(roles) >= 2: options += [("parle", "moyen"), ("parle", "large"), ("parle", "epaule")]
                options += [("parle", "tres_serre"), ("parle", "serre")]
                if q["emo"] in ("cri", "colere"): options += [("parle", "contre_plongee")] * 2
                if q["emo"] in ("pleurs", "triste", "gene", "soupir"): options += [("parle", "plongee")]
                serre_avant = prec and prec["plan"] in SERRES
                bons = [o for o in options if (o[1] in LARGES) == bool(serre_avant) or o[0] == "ecoute"] or options   # on alterne serré / large
                bons = [o for o in bons if not prec or (o[1], (q["p"] if o[0] == "parle" else autres[0] if autres else q["p"])) != (prec["plan"], prec["cible"])] or bons
                o = bons[h % len(bons)]
                cible, plan = (q["p"] if o[0] == "parle" or not autres else autres[h % len(autres)]), o[1]
            if dc and k < len(dc):                                          # le plan choisi par Claude l'emporte
                plan = dc[k]["plan"]; cible = dc[k]["cible"] if dc[k]["cible"] in roles else cible
            if plan == "epaule" and len(roles) < 2: plan = "serre"
            if prec and prec["scene"] == sc and prec["cible"] == cible and prec["plan"] == plan:   # pas deux fois le même cadre
                plan = "moyen" if plan in SERRES and len(roles) >= 2 else ("tres_serre" if plan != "tres_serre" else "serre")
            # mouvement du plan, selon l'énergie de la voix et l'émotion
            cine = B.get("cine") or {}
            if q["emo"] in ("choc", "panique") and k == 0 and cine.get("vertige"): mouv = "vertige"      # effet vertige (travelling compensé)
            elif q["emo"] in ("cri", "colere", "panique"): mouv = ("zoom_choc" if k == 0 else "epaule")
            elif q["emo"] in ("pleurs", "triste", "soupir", "gene"): mouv = "avance"
            elif plan in LARGES: mouv = ("travelling", "avance", "recul")[h % 3]
            else: mouv = ("avance", "travelling", "fixe", "avance", "recul")[h % 5]
            if k == 0 and q.get("mouvement") in MOUVEMENTS and q.get("mouvement") != "fixe" and mouv != "vertige": mouv = q["mouvement"]
            if dc and k < len(dc) and dc[k]["mouvement"]: mouv = dc[k]["mouvement"]
            force = float(np.clip(0.6 + 0.8 * energie, 0.5, 1.4))
            # passage depuis le plan précédent
            if not prec or prec["scene"] != sc: passage = "coupe"
            elif prec["cible"] == cible and (prec["plan"] in LARGES) != (plan in LARGES): passage = "zoom" if energie > 0.55 else "glisse"
            elif prec["cible"] != cible and q["emo"] in ("cri", "colere", "panique", "choc") and h % 2: passage = "file"
            elif prec["cible"] != cible: passage = ("coupe", "coupe", "file", "glisse")[h % 4] if energie > 0.4 else ("coupe", "glisse")[h % 2]
            else: passage = "glisse"
            if dc and k < len(dc) and dc[k]["passage"] and prec and prec["scene"] == sc: passage = dc[k]["passage"]
            tiers = bool((B.get("cine") or {}).get("tiers") and plan in ("serre", "tres_serre", "contre_plongee") and h % 2)   # sujet au tiers de l'image
            prec = dict(t0=a_, t1=b_, scene=sc, cible=cible, plan=plan, mouvement=mouv, force=force, passage=passage, i=q["i"], j=j, tiers=tiers)
            plans.append(prec)
            if cible != q["p"] and q["p"] in roles and b_ - a_ > REACTION_MAX + 0.45:   # réaction courte, puis retour sur celui qui parle
                m_ = _coupe_sur_le_son(lv, fps, q["deb"], a_ + REACTION_MAX, 0.15)
                if a_ + 0.6 <= m_ <= b_ - 0.45:
                    prec["t1"] = m_
                    prec = dict(prec, t0=m_, t1=b_, cible=q["p"], plan="moyen" if plan in SERRES and len(roles) >= 2 else "serre",
                                mouvement="avance", passage="coupe", tiers=False)
                    plans.append(prec)
        if q.get("chute") and autres and q["p"] != "narrateur" and plans and plans[-1]["i"] == q["i"]:   # S3 : sur la chute, on coupe
            p_ = plans[-1]; m_ = _coupe_sur_le_son(lv, fps, q["deb"], p_["t0"] + (p_["t1"] - p_["t0"]) * 0.68, 0.2)   # sur la tête de celui qui encaisse
            if p_["t0"] + 0.9 <= m_ <= p_["t1"] - 0.6:
                fin_ = p_["t1"]; p_["t1"] = m_
                h = _h(B.get("graine", 0), j, 77)
                prec = dict(p_, t0=m_, t1=fin_, cible=autres[h % len(autres)], plan="tres_serre",
                            mouvement="zoom_choc" if h % 2 else "avance", passage="coupe", tiers=False, reaction=True)
                plans.append(prec)
    for k in range(1, len(plans)):                                         # pas de trou entre deux plans d'une même scène
        if plans[k]["scene"] == plans[k - 1]["scene"]: plans[k - 1]["t1"] = plans[k]["t0"]
    return plans

# ------------------------------------------------------------------ mémoire du studio
MEMOIRE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "episodes", "studio_memoire.json")

def _memoire():
    try:
        with open(MEMOIRE, encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return []

def memoire_recente(cle):
    m = _memoire(); return (m[-1].get(cle) if m else None)

def memoriser(B, ph, duree, controle="", fichier=None):
    """Ce qui a été tourné (pour varier les prochaines vidéos et comparer avec les vues) : 200 dernières vidéos."""
    m = _memoire()
    from collections import Counter
    m.append(dict(moment=B.get("moment"), lieux=B.get("lieux"), source=B.get("source"), duree=round(float(duree or 0), 1),
                  plans=dict(Counter(q.get("plan") for q in ph)), mouvements=dict(Counter(q.get("mouvement") for q in ph)),
                  costumes={r: c.get("haut") for r, c in (B.get("costumes") or {}).items()}, figurants=len(B.get("figurants") or []),
                  ambiances=B.get("ambiances"), controle=str(controle)[:200], fichier=fichier, cine=B.get("cine"), cadence=B.get("cadence")))
    try:
        os.makedirs(os.path.dirname(MEMOIRE), exist_ok=True)
        with open(MEMOIRE, "w", encoding="utf-8") as f: json.dump(m[-200:], f, ensure_ascii=False, indent=1)
    except OSError: pass
