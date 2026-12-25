"""Noms lisibles des personnages (25 décembre 2026, point 6) : « presentateur », « invite », « envoyee », « eleve » sont des noms internes ;
sur le site, dans les points à vérifier et pour les IA, on dit « Personnage 1 / 2 / 3 / 4 » (les mêmes que « Corriger qui parle »)."""
import re

NOMS = {"presentateur": "Personnage 1", "invite": "Personnage 2", "envoyee": "Personnage 3", "eleve": "Personnage 4", "narrateur": "Voix off"}
# mot écrit avec son article (« l'invitée », « du présentateur ») ou nom interne tel quel ; « il invite sa sœur », « un élève » : pas touchés
_FORMES = [(r"pr[ée]sentat(?:eur|rice)", r"presentateur|présentateur", "Personnage 1"), (r"invit[ée]e?", r"invite", "Personnage 2"),
           (r"envoy[ée]e?", r"envoyee", "Personnage 3"), (r"eleve", r"eleve", "Personnage 4")]
_VERBE = r"(?<!\bil )(?<!\belle )(?<!\bon )(?<!\bqui )(?<!\bme )(?<!\bte )(?<!\bse )(?<!\bj['’])(?<!\bt['’])(?<!\bm['’])(?<!\bs['’])"
_MOTIFS = [(re.compile(r"(\b[Dd]e )?(?:\b(?:[Ll]e |[Ll]a )|\b[Ll]['’]|\b([Dd]u) )(?:personnage )?['\"]?(?:" + f + r")(?!\w)['\"]?"), n) for f, _i, n in _FORMES]
_MOTIFS += [(re.compile(r"(\b[Dd]e )?()" + _VERBE + r"['\"]?(?<!\w)(?:" + i + r")(?!\w)['\"]?"), n) for _f, i, n in _FORMES]


def nom(role): return NOMS.get(role, str(role))


def clair(texte):
    """Le même texte sans nom interne ; ce qui est entre « » (paroles de la vidéo) n'est jamais touché."""
    bouts = re.split(r"(«[^»]*(?:»|$))", str(texte or ""))
    for k in range(0, len(bouts), 2):
        for m, n in _MOTIFS: bouts[k] = m.sub(lambda x, n=n: ("de " if x.group(1) or x.group(2) else "") + n, bouts[k])
    return "".join(bouts)


MASQUES = {"presentateur": "perso1", "invite": "perso2", "envoyee": "perso3", "eleve": "perso4"}
_RETOUR = {v: k for k, v in MASQUES.items()}


def masque(role):
    """Étiquette neutre donnée aux IA (« envoyee » leur faisait deviner une femme, « presentateur » un homme de télé)."""
    return MASQUES.get(role, role)


def demasque(x):
    """Réponse d'une IA -> noms internes, partout (clés, valeurs, chemins « personnages.perso1.tenue »)."""
    if isinstance(x, dict): return {demasque(k): demasque(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)): return [demasque(v) for v in x]
    return re.sub(r"(?<!\w)perso([1-4])(?!\w)", lambda m: _RETOUR["perso" + m.group(1)], x) if isinstance(x, str) else x
