"""Objets et tenues du gag, au bon moment (choix de l'auteur du 5 décembre 2026, idée 14).

« Contrôle de police et foot » : la conductrice enfile un maillot de foot après l'autre (Argentine, Espagne, Sénégal…) pour amadouer
le policier — c'était tout le gag, et notre vidéo la montrait en t-shirt bleu du début à la fin. Gemini, qui regarde l'original en
entier (video_ia.analyser), dit maintenant ce qu'on VOIT changer : « gag_visuel » = [{t, qui, objet, tenue}]. Ici :
  - la lettre du personnage (A, B…) est rattachée au rôle qui dit ses phrases ;
  - un objet reconnu (catalogue de marionnette.OBJETS) est donné à la réplique de ce rôle à cet instant (s'il n'a rien en main) ;
  - une tenue devient un changement de costume à partir de cet instant (haut + couleur) : `costume_au` est appelé à chaque image par
    cartoon.pose ; jamais sur un costume de métier ni sur un choix de l'auteur.
sk["_gag_visuel"] = [{"t", "role", "objet", "haut", "c_haut", "texte"}] (gardé dans le sketch : une vidéo refaite le garde).
GAG_VISUEL=0 pour couper."""
import os, re

HAUTS_MOTS = [(r"maillot", "maillot"), (r"d[ée]bardeur", "debardeur"), (r"t-?shirt|tee-?shirt", "tshirt"), (r"chemise", "chemise"),
              (r"sweat|capuche|hoodie", "capuche"), (r"pull", "pull"), (r"doudoune", "doudoune"), (r"blouson|veste en cuir", "blouson"),
              (r"veste en jean", "veste_jean"), (r"costume|veste de costume", "costume"), (r"tablier", "tablier"), (r"robe", "robe"),
              (r"pyjama", "pyjama"), (r"survêtement|survetement", "survetement"), (r"polo", "polo"), (r"gilet", "gilet"), (r"uniforme", "uniforme")]
OBJETS_MOTS = [(r"scrabble|jeu de soci[ée]t[ée]|plateau de jeu|monopoly|[ée]checs", "jeu_societe"), (r"assiette", "assiette"),
               (r"t[ée]l[ée]phone|portable|smartphone", "telephone"), (r"\bverre\b", "verre"), (r"tasse|caf[ée]", "cafe"), (r"livre", "livre"),
               (r"cl[ée]s?\b", "cles"), (r"bouteille|canette|bi[èe]re", "bouteille"), (r"billet|argent|liasse", "billet"),
               (r"portefeuille", "portefeuille"), (r"\bmicro\b", "micro"), (r"parapluie", "parapluie"), (r"t[ée]l[ée]commande", "telecommande"),
               (r"fleur|bouquet|rose", "fleur"), (r"cadeau|paquet", "cadeau"), (r"pizza", "pizza"), (r"croissant", "croissant"),
               (r"tablette|ipad", "tablette"), (r"lettre|enveloppe", "lettre"), (r"journal", "journal"), (r"stylo", "stylo"),
               (r"valise", "valise"), (r"porte-?bloc|classeur|dossier", "porte_bloc"), (r"po[êe]le", "poele"), (r"plateau", "plateau"),
               (r"ordinateur|laptop", "ordinateur"), (r"colis|carton", "colis"), (r"ciseaux", "ciseaux"), (r"sac à main", "sac_main"),
               (r"carte", "carte"), (r"facture|ticket", "facture"), (r"guitare", "guitare"),
               (r"assiette|plat\b", "assiette"), (r"scrabble|jeu de soci[ée]t[ée]|plateau de jeu|monopoly|[ée]checs|cartes? à jouer", "jeu_societe")]


def _roles_des_lettres(V, reps):
    """Lettre de Gemini -> rôle : celui dont les répliques recouvrent le plus les phrases que Gemini donne à cette lettre."""
    ph = V.get("_ph") or []; M = {}
    for x in V.get("phrases") or []:
        try: n = int(x.get("n")); L = str(x.get("qui") or "").strip().upper()[:1]
        except (TypeError, ValueError, AttributeError): continue
        if not L or not (0 <= n < len(ph)): continue
        a, b = ph[n]
        for r in reps:
            if r.get("p") in (None, "narrateur") or r.get("_deb") is None: continue
            o = min(float(b), float(r["_fin"])) - max(float(a), float(r["_deb"]))
            if o > 0: M[(L, r["p"])] = M.get((L, r["p"]), 0.0) + o
    out, pris = {}, set()
    for (L, ro), v in sorted(M.items(), key=lambda kv: -kv[1]):
        if L in out or ro in pris: continue
        out[L] = ro; pris.add(ro)
    return out


def preparer(sk, V=None, journal=print):
    """Lit le « gag_visuel » de Gemini (V = video_ia.DERNIER) et le range dans sk["_gag_visuel"] ; donne les objets aux répliques.
    Renvoie le nombre d'éléments gardés."""
    if os.environ.get("GAG_VISUEL", "1") == "0": return 0
    if V is None:
        try: V = __import__("video_ia").DERNIER or {}
        except Exception: V = {}
    G = [g for g in (V.get("gag_visuel") or []) if isinstance(g, dict)]
    if not G: return 0
    import studio as ST
    reps = sk.get("repliques") or []
    lettres = _roles_des_lettres(V, reps)
    out = []
    for g in G[:12]:
        try: t = float(g.get("t"))
        except (TypeError, ValueError): continue
        role = lettres.get(str(g.get("qui") or "").strip().upper()[:1])
        if not role: continue
        e = {"t": round(t, 2), "role": role, "texte": f"{g.get('objet') or ''} {g.get('tenue') or ''}".strip()[:120]}
        o_txt = str(g.get("objet") or "").lower()
        for rx, nom in OBJETS_MOTS:
            if o_txt and re.search(rx, o_txt): e["objet"] = nom; break
        t_txt = str(g.get("tenue") or "").lower()
        for rx, haut in HAUTS_MOTS:
            if t_txt and re.search(rx, t_txt): e["haut"] = haut; break
        if e.get("haut"):
            for nom_c, coul in sorted(ST.NOMS_COULEURS.items(), key=lambda kv: -len(kv[0])):
                if re.search(r"\b" + re.escape(nom_c) + r"\b", t_txt): e["c_haut"] = list(coul); break
        if e.get("objet") or e.get("haut"): out.append(e)
    if not out: return 0
    sk["_gag_visuel"] = sorted(out, key=lambda e: e["t"])
    n_obj = 0
    for e in out:                                                          # l'objet du gag : à la réplique de ce rôle à cet instant
        if not e.get("objet"): continue
        cand = [i for i, r in enumerate(reps) if r.get("p") == e["role"] and r.get("_deb") is not None
                and float(r["_deb"]) - 0.5 <= e["t"] <= float(r["_fin"]) + 3.0]
        if not cand:
            cand = [i for i, r in enumerate(reps) if r.get("p") == e["role"] and r.get("_deb") is not None and float(r["_deb"]) >= e["t"]][:1]
        for i in cand[:1]:
            if not reps[i].get("objet") or not reps[i].get("_objet_gag"):
                reps[i]["objet"] = e["objet"]; reps[i]["_objet_gag"] = True; reps[i].setdefault("action", "montrer"); n_obj += 1
    journal("  gag visuel (vu par Gemini) : " + " ; ".join(f"{e['t']:.0f} s {e['role']} : {e['texte']}" for e in out[:6])
            + (f" ({n_obj} objet(s) donné(s) aux répliques)" if n_obj else ""))
    return len(out)


_MEMO = {}


def costume_au(costume, gag, role, t):
    """Costume du rôle à l'instant t : le dernier changement de tenue du gag passé (haut + couleur), jamais sur un costume de métier,
    une tenue imposée ou un costume choisi par l'auteur."""
    if not gag or not costume or costume.get("metier") or costume.get("_auteur"): return costume
    der = None
    for k, e in enumerate(gag):
        if e.get("role") == role and e.get("haut") and float(e["t"]) <= t: der = k
    if der is None: return costume
    cle = (id(costume), der)
    if cle not in _MEMO:
        e = gag[der]; c = dict(costume); c["haut"] = e["haut"]
        if e.get("c_haut"): c["c_haut"] = tuple(int(x) for x in e["c_haut"])
        c["motif"] = "uni"; _MEMO[cle] = c
    return _MEMO[cle]
