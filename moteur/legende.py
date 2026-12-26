"""Description TikTok (demande de l'auteur, 30 octobre 2026) : la description de la vidéo, la question pour les commentaires, la
source du son (« 🎧 Son original : @compte ») SANS aucun lien, puis beaucoup de hashtags liés à la vidéo (sujet, univers, métiers,
émotions) + ceux de la chaîne et de la niche (animation, humour, doublage). Utilisé à la fabrication (principal.py) et juste avant
l'envoi (publier.py) : une ancienne vidéo sans hashtags ou avec un lien est corrigée au moment de la publication."""
import json, os, re, unicodedata

RACINE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
NB_HASHTAGS = int(os.environ.get("NB_HASHTAGS") or 15)
CHAINE = ["petitsdramas"]
NICHE = ["humour", "drole", "animation", "dessinanime", "cartoon", "sketch", "doublage", "humourfrancais", "francophone", "humourfrancophone"]
# Francophonie (choix de l'auteur du 21 novembre 2026, idée 2) : nos vidéos parlent à tous les francophones (Belgique, Suisse,
# Québec, Afrique, Maghreb) : jamais un hashtag qui enferme la vidéo en France, ni les hashtags inutiles (#fyp / #pourtoi : TikTok
# dit qu'ils ne servent à rien). Aussi retirés des anciennes descriptions à l'envoi. FRANCOPHONIE=0 pour couper.
FRANCE_SEULE = {"france", "tiktokfrance", "francetiktok", "paris", "marseille", "lyon", "toulouse", "lille", "bordeaux", "nantes", "nice",
                "pourtoi", "fyp", "foryou", "foryoupage", "fy", "fypage", "pourtoii", "viral", "fypシ"}


def francophone(h):
    return os.environ.get("FRANCOPHONIE", "1") == "0" or _propre(h) not in FRANCE_SEULE
# (mots sûrs, mots ambigus, hashtags). 26 décembre 2026 : #prof / #ecole / #eleves partaient sur une boulangerie ou un rendez-vous amoureux (14 des 60
# dernières vidéos) parce que « note », « cours » ou « classe » suffisait. Un thème demande maintenant 2 points : 1 par mot sûr, 0,5 par mot ambigu,
# 2 d'un coup si le mot sûr est dans la description ou le sujet (THEMES_STRICTS=0 : un seul mot suffit, comme avant).
THEMES = [
    (r"papa|maman|père|mère|fiston|ma fille|mon fils|parents?|daron|daronne|famille|mamie|papi|grand-?m[eè]re|grand-?p[eè]re|belle-m[eè]re|beau-p[eè]re", "", ["famille", "parents", "parentsvsenfants"]),
    (r"fr[eè]re et s[oœ]e?ur|petite? fr[eè]re|grand fr[eè]re|(?:petite|grande|ma|ta|sa) s(?:oe|œ)ur|mon fr[eè]re|ton fr[eè]re|frangin|frangine", "", ["freresoeur", "famille"]),
    (r"profs?|professeur|ma[iî]tresse|lyc[ée]e|coll[eè]ge|[ée]cole|[ée]l[eè]ves?|interro|brevet|bulletin|r[ée]cr[ée]", r"notes?|cours|classe|bac|devoirs?|dict[ée]e", ["ecole", "lycee", "eleves", "prof"]),
    (r"ch[ée]rie?|mon amour|ma copine|ta copine|mon mec|mon copain|mon mari|ton mari|ma femme|ta femme|couple|rendez-vous amoureux|date|mon ex|ton ex", r"b[ée]b[ée]|copine|copain|mari|femme|rendez-vous|amoureux|amoureuse", ["couple", "amour", "relation"]),
    (r"patronn?e?|boss|coll[eè]gues?|salaire|stagiaire|entretien d'embauche|ch[oô]mage|embauch\w+|licenci\w+|conseiller", r"bureau|travail|boulot|r[ée]union|stage|entretien|cv", ["travail", "bureau", "viedebureau"]),
    (r"potes?|poto|meilleure? amie?|bff|amis|amiti[ée]", r"fr[ée]ro|amie?|bande", ["amitie", "potes", "bff"]),
    (r"voisine?s?|palier", r"immeuble", ["voisins"]),
    (r"t[ée]l[ée]phone|insta|snap|tiktok|r[ée]seaux sociaux|textos?", r"portable|appel|messages?", ["telephone", "reseauxsociaux"]),
    (r"bouffe|resto|restaurant|pizza|kebab|burger|frigo|boulangerie|boulang[eè]re?|steak|baguette", r"manger|repas|cuisine", ["nourriture", "food"]),
    (r"voiture|permis|bagnole|volant", r"conduire|caisse", ["voiture", "permis"]),
    (r"foot|muscu|gym|salle de sport", r"match|sport|salle", ["sport", "foot"]),
    (r"argent|thunes?|banque|virement", r"sous|payer|cher|euros?", ["argent"]),
    (r"no[eë]l|cadeaux?|anniversaire|halloween", r"f[eê]te|vacances", ["fete"]),
    (r"m[ée]decin|docteur|h[ôo]pital|pharmacie|ordonnance", r"malade", ["medecin", "sante"]),
    (r"aura|battle|clash|roast", r"vannes?", ["clash", "aura"]),
]


def points(mots, t):
    return len(re.findall(r"(?<![\w-])(?:" + mots + r")(?![\w-])", t)) if mots else 0


def dans_le_theme(sur, ambigu, dialogue, resume):
    """Cette vidéo parle-t-elle VRAIMENT de ce thème ?"""
    s, a = points(sur, dialogue), points(ambigu, dialogue); rs, ra = points(sur, resume), points(ambigu, resume)
    if os.environ.get("THEMES_STRICTS", "1") == "0": return bool(s + a + rs + ra)
    return 2 * rs + s + 0.5 * (a + ra) >= 2


EMOTIONS = [(r"\b(col[eè]re|énerv|enerv|furieu|cri)\w*", ["colere"]), (r"\b(g[eê]n|malaise|awkward)\w*", ["malaise", "gene"]),
            (r"\b(mdr|ptdr|lol|rire|rigol)\w*", ["mdr", "fourire"]), (r"\b(triste|pleur)\w*", ["emotion"])]


def _propre(h):
    h = unicodedata.normalize("NFKD", str(h).lower().lstrip("#").replace("œ", "oe").replace("æ", "ae"))
    return re.sub(r"[^a-z0-9_]", "", "".join(c for c in h if not unicodedata.combining(c)))[:30]


def sans_lien(t):
    """Retire tout lien (la source du son reste nommée : « 🎧 Son original : @compte »)."""
    t = re.sub(r"\s*[—–-]\s*https?://\S+", "", t or "")
    t = re.sub(r"https?://\S+|www\.\S+|\b(vm|vt)\.tiktok\.com/\S+", "", t)
    return re.sub(r"[ \t]+\n", "\n", re.sub(r"\n{3,}", "\n\n", t)).strip()


# Hashtags à risque (choix de l'auteur du 11 novembre, idée 7) : ceux que TikTok bloque ou qui font baisser la diffusion (contenu
# adulte, drogue, violence, automutilation, tendances « spam »). Jamais dans nos descriptions ; réglage HASHTAGS_INTERDITS pour en ajouter.
RISQUES = re.compile(r"porn|nsfw|onlyfans|cannabis|cocaine|suicide|selfharm|automutil|terroris|followforfollow|follow4follow|like4like|"
                     r"likeforlike|gainfollowers|freefollowers|^(sex|sexe|sexy|nude|nudes|xxx|boobs|hotgirl|hotboy|drogue|drogues|drug|drugs|"
                     r"weed|coke|beuh|shit|kill|tuer|arme|armes|gun|guns|nazi|hitler|gore|blood|sang|f4f|l4l|suivezmoi|abonnetoi)$")


def interdits():
    return {_propre(h) for h in re.split(r"[\s,;#]+", os.environ.get("HASHTAGS_INTERDITS") or "") if h.strip()}


def hashtag_sur(h):
    """Ce hashtag peut-il être publié sans risque pour la diffusion du compte ?"""
    h = _propre(h)
    return bool(h) and not RISQUES.search(h) and h not in interdits()


def sans_risque(texte):
    """Retire d'un texte les hashtags à risque (descriptions déjà écrites, envoyées à TikTok)."""
    t = re.sub(r"(?<!\w)#([\wÀ-ÿ]+)", lambda m: m.group(0) if hashtag_sur(m.group(1)) and francophone(m.group(1)) else "", str(texte or ""))
    return re.sub(r"[ \t]{2,}", " ", t).strip()


def hashtags(sk=None, texte="", n=None):
    """Hashtags de la vidéo : ceux de l'IA, puis ceux du sujet (famille, école, couple, travail…), des métiers reconnus, des
    émotions, puis la chaîne et la niche ; sans doublon, sans accent, NB_HASHTAGS au plus (15 par défaut)."""
    sk = sk or {}; n = n or NB_HASHTAGS
    resume = " ".join([texte or "", str(sk.get("legende") or ""), str(sk.get("sujet") or ""), str(sk.get("titre_accroche") or "")]).lower()
    dit = " ".join(str(r.get("t", "")) for r in sk.get("repliques") or []).lower(); t = resume + " " + dit
    out = list(CHAINE)
    out += [_propre(h) for h in (sk.get("hashtags") or [])]
    for sur, ambigu, hs in THEMES:
        if dans_le_theme(sur, ambigu, dit, resume): out += hs
    for motif, hs in EMOTIONS:
        if re.search(motif, t): out += hs
    try:
        import metiers
        out += [_propre(m) for m in set(metiers.qui_fait(sk).values())] if sk.get("repliques") else []
    except Exception as _e: __import__("pannes").avale(_e)
    out += NICHE
    vus = []
    for h in out:
        h = _propre(h)
        if h and h not in vus and len(h) > 1 and hashtag_sur(h) and francophone(h): vus.append(h)   # (jamais un hashtag à risque)
    return selon_vues(vus)[:n]


def selon_vues(tags, recette=None):
    """Hashtags qui marchent (choix de l'auteur du 21 novembre, idée 8 ; recette.json « hashtags » = ×vues) : ceux qui font plus de vues
    passent devant (TikTok lit surtout les premiers), ceux qui en font nettement moins (≤ ×0,6) sont retirés ; la chaîne reste en tête.
    Jamais un hashtag ajouté s'il ne parle pas de la vidéo. HASHTAGS_VUES=0 pour couper."""
    if os.environ.get("HASHTAGS_VUES", "1") == "0" or not tags: return tags
    if recette is None:
        try: recette = json.load(open(os.path.join(RACINE, "episodes", "recette.json"), encoding="utf-8"))
        except (OSError, ValueError): return tags
    G = recette.get("hashtags") or {}
    if not G: return tags
    tete = [t for t in tags if t in CHAINE]
    reste = [t for t in tags if t not in CHAINE and G.get(t, 1.0) > 0.6]
    reste.sort(key=lambda t: -G.get(t, 1.0))                               # (tri stable : à égalité, l'ordre d'avant)
    return tete + reste


ABONNE = "🔔 Abonne-toi : une nouvelle histoire chaque jour !"           # choix de l'auteur (6 novembre, proposition 5 : peu d'abonnés)


def phrase_abonne():
    """Phrase d'abonnement de la description (réglage PHRASE_ABONNE : texte à la place, « 0 » pour l'enlever)."""
    p = (os.environ.get("PHRASE_ABONNE") or "").strip()
    return "" if p == "0" else (p or ABONNE)


def composer(sk, credit=""):
    """Description complète : texte, question, appel à s'abonner, source du son (sans lien), hashtags."""
    corps = str(sk.get("legende") or "").strip()
    if sk.get("question"): corps += "\n\n" + str(sk["question"]).strip()
    try: corps = __import__("orthographe").corriger_texte(corps)          # LanguageTool (idée 15) : accents et accords muets
    except Exception as _e: __import__("pannes").avale(_e)
    try:
        l_ = __import__("suites").ligne_legende(sk)                        # vidéo en plusieurs parties : la suite est annoncée
        if l_: corps += "\n\n" + l_
    except Exception as _e: __import__("pannes").avale(_e)
    if phrase_abonne(): corps += "\n\n" + phrase_abonne()
    corps = masquer(corps)                                                 # (avant la ligne du crédit, qui n'est jamais touchée)
    if credit: corps += "\n\n" + credit
    return sans_lien(corps) + "\n\n" + " ".join("#" + h for h in hashtags(sk))


# Gros mots écrits (point 9, 26 décembre 2026) : à l'écran et dans la description seulement ; la voix, le dialogue gardé et les contrôles ne changent pas.
# MASQUER_GROS_MOTS=0 (ou le bouton du site) pour tout afficher en toutes lettres.
_GROS = re.compile(r"(?<![\w])(put(?:es?|ains?)|encul\w*|salopes?|conn(?:ard|asse)s?|niqu\w*|bites?|couilles?|branl\w*|pd|p[ée]dés?|anus|sodom\w*|partouz\w*|ta mère la pute)(?!\w)", re.I)


def masquer(t):
    if os.environ.get("MASQUER_GROS_MOTS", "1") == "0" or not t: return t
    def un(m):
        w = m.group(0); k = next((i for i, c in enumerate(w) if i and c.lower() in "aeiouyéèê"), len(w) - 1); return w[:k] + "*" + w[k + 1:]
    return _GROS.sub(un, str(t))


CHOIX = ("Team {a} ou team {b} ? 👇", "Vous êtes plutôt {a} ou {b} ? 👇")
GENERAL = ("Ça vous est déjà arrivé ? Racontez 👇", "Qui a raison selon vous ? 👇", "Identifie quelqu'un qui ferait exactement ça 😂👇",
           "Lequel des deux vous fait le plus rire ? 👇", "La meilleure réplique, c'est laquelle ? 👇", "Vous connaissez quelqu'un comme ça ? 😂👇",
           "Vous réagissez comment, vous ? 👇", "Sur 10, vous mettez combien à cette réponse ? 👇")
# prénoms entendus dans nos dialogues ou courants : un mot à majuscule en DÉBUT de phrase n'est un prénom que s'il est ici (« Donc, » ne l'est pas)
PRENOMS = set("""adam adrien agathe ahmed alain alex alexandre alexis alice alicia amandine ambre amel amelie amin amine amir anais andre anna anne anthony antoine arnaud arthur assia
aurelie axel aya baptiste benjamin benoit bernard brigitte bruno camille carla caroline catherine cedric celia celine chantal charles charlotte chloe christian christine christophe claire
clara claude clement corinne cyril damien daniel david deborah denis diane didier dominique dylan eddy elise elodie emilie emma enzo eric erwan esteban ethan etienne eva fabien fabrice
fanny fatima fatou florence florent florian francis franck francois frederic gabin gabriel gael gaetan gary gaspard georges gerard gilles gregory guillaume gustave hamza hatim helene henri
hugo ibrahim ilyes imane ines isabelle jacques jade jamel jean jennifer jeremy jerome jessica joel jonathan jordan jose joseph josette josiane jules julia julie julien juliette justine
kader karim karine kenza kevin kylian laetitia laura laure laurent lea leo leon leila lena lina lisa logan lola lou louane louis louise luc lucas lucie lucien ludovic lydia maeva manon marc
marcel margaux margot marie marine marion marius martin martine mateo mathieu mathilde matteo matthieu maurice maxence maxime mehdi melanie melissa michel mickael mohamed mohammed momo monique
morgane moussa mamadou nabil nadia nathalie nathan nicolas nina noah noe noemie nora olivier oceane pascal patrice patrick paul pauline philippe pierre quentin rachid raphael raymond remi
rene robert robin roger romain romane rose ryan sabrina said salome samir samuel samy sandra sandrine sarah sebastien serge simon sofia sofiane sophie stephane stephanie steven sylvain sylvie
tatiana theo theodore thibault thierry thomas tiffany timeo tom tristan valentin valentine valerie vanessa veronique victor victoire vincent virginie william xavier yacine yanis yann yasmine
yassine yohan youssef yves yvette zoe""".split())
_PAS_PRENOM = set("""mais non oui bah ben allez alors attends quoi tu je moi toi bon ouais voila hein eh oh ah elle il on nous vous et ca pourquoi comment regarde ecoute arrete putain merde wesh frere
maman papa madame monsieur viens attendez tiens salut merci pardon serieux grave vas laisse dis franchement excuse desole cherie cheri bebe mec gars frerot donc paris france noel dieu""".split())


def prenoms(repliques):
    """Prénoms vraiment APPELÉS dans le dialogue (« Non Kenza ! », « Maurice, tu payes ») ; jamais « Donc, » ni « Emily in Paris »."""
    noms = []
    for r in repliques or []:
        t = str(r.get("t") or r.get("texte") or "")
        for m in re.finditer(r"(?:^|(?<=\s))([A-ZÉÈ][a-zéèëïîôûç]{2,12})(?=\s?[,!?])", t):
            n, avant = m.group(1), t[:m.start()].rstrip(); cle = _propre(n); mot = (re.findall(r"[\w'’]+", avant) or [""])[-1]
            if cle in _PAS_PRENOM or n in noms: continue
            if cle in PRENOMS or (avant and avant[-1] not in ".!?…»" and mot.lower() in ("non", "oui", "mais", "allez", "eh", "hé", "oh", "attends", "écoute", "arrête", "bonjour", "salut", "merci")):
                if mot.lower() not in ("à", "in", "de", "en", "au", "du", "des", "la", "le", "les"): noms.append(n)
    return noms


def commentaire(sk):
    """Commentaire de relance à épingler à la main sous la vidéo (audit du 17 novembre 2026, idée 14 : TikTok ne permet pas de le
    poster par un robot). Celui de l'IA s'il existe et diffère de la question de la description ; sinon un choix entre deux prénoms
    appelés dans le dialogue, sinon une question générale."""
    import hashlib
    c = str(sk.get("commentaire") or "").strip()
    q = str(sk.get("question") or "").strip()
    if c and c.lower() != q.lower(): return c
    graine = int(hashlib.sha1(str(sk.get("sujet") or q).encode()).hexdigest()[:6], 16)
    noms = prenoms(sk.get("repliques"))
    if len(noms) >= 2: return CHOIX[graine % len(CHOIX)].format(a=noms[0], b=noms[1])
    return GENERAL[graine % len(GENERAL)]


def _formule(q):
    """Les 4 premiers mots d'une question, sans accents : « Vous auriez fait quoi à sa place ? » = « Vous auriez fait quoi, vous ? »."""
    return " ".join(_propre(w) for w in re.findall(r"[\w'’]+", str(q))[:4])


def varier(sk, historique, n=12):
    """Point 8 (26 décembre) : « Vous auriez fait quoi… » était sur 12 des 60 dernières vidéos. Une formule déjà vue dans les n dernières vidéos (description
    ou commentaire) laisse la place à une autre, la moins récente de la liste. VARIER_QUESTION=0 pour couper."""
    if os.environ.get("VARIER_QUESTION", "1") == "0": return 0
    vus = []
    for h in list(historique or [])[-n:]:
        for l in str(h.get("legende") or "").split("\n") + [str(h.get("commentaire") or "")]:
            if "?" in l and "🎧" not in l: vus.append(_formule(re.split(r"(?<=[.!])\s+", l.strip())[-1])); vus.append(_formule(l))
    faits = 0
    for cle in ("question", "commentaire"):
        q = str(sk.get(cle) or "").strip()
        if not q or _formule(q) not in vus: vus.append(_formule(q)); continue
        libres = [g for g in GENERAL if _formule(g) not in vus] or sorted(GENERAL, key=lambda g: max(i for i, v in enumerate(vus) if v == _formule(g)))
        import hashlib
        sk[cle] = libres[int(hashlib.sha1(str(sk.get("sujet") or q).encode()).hexdigest()[:6], 16) % len(libres)] if _formule(libres[0]) not in vus else libres[0]
        vus.append(_formule(sk[cle])); faits += 1
    return faits


def completer(legende, fichier=None):
    """Juste avant l'envoi : enlève les liens ; ajoute les hashtags s'il n'y en a pas (anciennes vidéos), d'après le sketch gardé."""
    t = sans_lien(legende)
    if phrase_abonne() and "abonne" not in t.lower():                    # vidéos faites avant le 6 novembre : la phrase est ajoutée à l'envoi
        i = t.find("#"); i = t.find("🎧") if "🎧" in t else i
        t = (t[:i].rstrip() + "\n\n" + phrase_abonne() + "\n\n" + t[i:]) if i > 0 else (t + "\n\n" + phrase_abonne())
    if "#" in t: return sans_risque(t)                                    # (hashtags à risque retirés, même des anciennes descriptions)
    sk = {}
    if fichier:
        try: sk = json.load(open(os.path.join(RACINE, "episodes", "sketchs", os.path.splitext(os.path.basename(fichier))[0] + ".json"), encoding="utf-8"))
        except (OSError, ValueError): sk = {}
    return t + "\n\n" + " ".join("#" + h for h in hashtags(sk, texte=t))
