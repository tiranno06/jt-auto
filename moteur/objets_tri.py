"""Objets en main : moins, mais les bons (audit du 18 décembre 2026, P6).

Constat : téléphone, verre, bouteille ou stylo sur presque toutes les répliques (22 sur 24 dans « Prénoms basques », un stylo sur les
9 premières répliques de « Un élève trahit »), alors que l'objet qui fait le gag (le plateau de Scrabble, l'assiette) manquait. Trois
sources s'additionnaient : objets vus par la détection, objets de la fiche de tournage, continuité des objets.
Règle appliquée juste avant le dessin (`cartoon.rendre`, son TikTok seulement) :
  - un objet reste s'il est DIT dans la réplique ou dans celle d'avant / d'après, ou s'il vient du gag visuel (r["_objet_gag"]) ;
  - parmi les autres (vus dans l'original, sans être dits), seul l'objet le plus fréquent reste, sur 2 répliques au plus ;
  - un choix de l'auteur (r["_auteur"]) n'est jamais touché.
OBJETS_TRI=0 pour couper."""
import os, re

MOTS = {"telephone": r"t[ée]l[ée]phone|portable|tel\b|t[ée]l\b|appel|appelle|message|insta|snap|photo|filme",
        "verre": r"verre|boire|bois|trinque|eau\b|jus", "cafe": r"caf[ée]|tasse|th[ée]\b", "bouteille": r"bouteille|bi[èe]re|vin\b|canette|alcool",
        "stylo": r"stylo|[ée]cri[st]|note|feuille|copie|cahier", "livre": r"livre|lire|lis\b|bouquin", "cles": r"cl[ée]s?\b",
        "billet": r"billet|argent|thune|euros?|paye|sous\b", "portefeuille": r"portefeuille|carte bleue|cb\b", "micro": r"micro",
        "parapluie": r"parapluie|pluie", "telecommande": r"t[ée]l[ée]commande|t[ée]l[ée]\b|cha[iî]ne", "fleur": r"fleurs?|bouquet|rose",
        "cadeau": r"cadeau|paquet|surprise", "pizza": r"pizza", "croissant": r"croissant", "tablette": r"tablette|ipad",
        "lettre": r"lettre|courrier|enveloppe", "journal": r"journal|article", "valise": r"valise|bagage", "plateau": r"plateau|service",
        "assiette": r"assiette|plat\b|mang|bouffe|repas", "poele": r"po[êe]le|cuisine|cuisin", "ordinateur": r"ordi|ordinateur|pc\b",
        "colis": r"colis|carton|livr", "sac_main": r"sac", "porte_bloc": r"dossier|classeur|fiche",
        "jeu_societe": r"scrabble|jeu|lettre|mot compte|plateau|partie|joue"}


def _dit(objet, *textes):
    rx = MOTS.get(objet) or re.escape(str(objet).replace("_", " "))
    return any(re.search(rx, str(t or "").lower()) for t in textes)


def trier(sk, journal=print):
    """Retire les objets ni dits ni du gag ; garde l'objet vu le plus fréquent sur 2 répliques au plus. Renvoie le nombre retiré."""
    if os.environ.get("OBJETS_TRI", "1") == "0": return 0
    reps = sk.get("repliques") or []
    garde, vus = set(), {}
    for i, r in enumerate(reps):
        o = r.get("objet")
        if not o: continue
        voisins = [reps[j].get("t") for j in (i - 1, i, i + 1) if 0 <= j < len(reps)]
        if r.get("_auteur") or r.get("_objet_gag") or _dit(o, *voisins): garde.add(i)
        else: vus.setdefault(o, []).append(i)
    if vus:                                                                # l'objet vu le plus souvent : 2 répliques au plus
        o_, idx = max(vus.items(), key=lambda kv: len(kv[1]))
        if len(idx) >= 2: garde.update(idx[:2])
    retires = 0
    for i, r in enumerate(reps):
        if r.get("objet") and i not in garde:
            r.pop("objet", None); r.pop("action", None) if r.get("action") in ("tenir", "montrer", "boire", "manger", "pianoter") else None
            retires += 1
    if retires: journal(f"  objets : {retires} objet(s) retiré(s) (ni dits ni du gag), {len([i for i in garde if reps[i].get('objet')])} gardé(s)")
    return retires
