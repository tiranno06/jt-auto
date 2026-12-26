"""Les bons mots dans les sous-titres (23 décembre 2026, demande de l'auteur : « règle le souci à la source »).

« Producteur de films de bouleurs », « t'es laitise », « beau pape » : deux logiciels d'écoute avaient fait la MÊME faute, donc personne ne la
relevait (seuls leurs désaccords, et seulement mot pour mot, étaient vérifiés). Ici chaque phrase est relue avec TOUTES les écoutes :
  1. les versions différentes de chaque écoute (même quand le nombre de mots change) ;
  2. l'IA (gratuite) signale les phrases qui ne veulent rien dire, et le dictionnaire (gratuit) les mots qui n'existent pas ;
  3. Gemini réécoute le son de ces seules phrases, et le grand Whisper (gratuit) chaque phrase bizarre toute seule ;
  4. l'IA rend la bonne phrase, contrôlée : un mot nouveau doit avoir été entendu par une des écoutes, ou sonner presque pareil.
Les instants ne bougent pas. Sans IA ou en cas de souci : texte d'avant. MOTS_JUSTES=0 pour couper."""
import difflib, os, re, unicodedata

PHRASES_MAX, ISOLEES = 60, 10
MARQUES = ("OnlyFans", "Snapchat", "Instagram", "WhatsApp", "TikTok", "YouTube", "Netflix", "Vinted", "Leboncoin", "Blablacar", "Deliveroo",
           "Doctolib", "Spider-Man", "PlayStation", "Decathlon", "Carrefour", "Leclerc", "Tinder", "Facebook", "Pôle emploi")


def nu(w): return re.sub(r"[^\w'-]", "", str(w).lower().replace("’", "'"))


def son(w):
    """Orthographe -> à peu près ce qu'on entend (pour comparer « bouleurs » et « boules », « t'est » et « t'es »)."""
    w = unicodedata.normalize("NFD", str(w).lower().replace("ç", "s")); w = "".join(c for c in w if c.isalpha())
    for a, b in (("eaux", "o"), ("eau", "o"), ("aux", "o"), ("au", "o"), ("ph", "f"), ("qu", "k"), ("ai", "e"), ("ei", "e"), ("est", "e"), ("c", "k"), ("y", "i"), ("h", "")):
        w = w.replace(a, b)
    return re.sub(r"(.)\1+", r"\1", re.sub(r"(ent|es|[estxzd])$", "", w) or w)


def proche(a, b): return difflib.SequenceMatcher(None, "".join(map(son, a)), "".join(map(son, b)), autojunk=False).ratio()


def phrases(mots):
    out = []
    for i, m in enumerate(mots):
        if not out or float(m["s"]) - float(mots[i - 1]["e"]) > 0.6 or re.search(r"[.!?…]$", mots[i - 1]["w"]): out.append([])
        out[-1].append(i)
    return out


def pendant(autre, a, b): return " ".join(m["w"] for m in autre if a - 0.15 <= (float(m["s"]) + float(m["e"])) / 2 <= b + 0.15)


def accepte(avant, apres, entendus):
    """La correction est-elle sûre ? Chaque morceau changé a été entendu tel quel par une des écoutes, ou sonne presque pareil. Un morceau entendu
    qui ne sonne pas comme le texte gardé doit l'avoir été par DEUX écoutes (« revenir » -> « remis » : une seule), et le reste de la phrase être le
    même (« Non. » -> « Voulez-vous. » = la phrase d'à côté)."""
    a, b = [nu(w) for w in avant], [nu(w) for w in apres]
    if not b or not any(b) or len(b) > len(a) * 1.6 + 2 or len(b) < len(a) * 0.5: return False
    vus = [" " + " ".join(nu(w) for w in str(e).split()) + " " for e in entendus if e]
    S = difflib.SequenceMatcher(None, a, b, autojunk=False); meme = sum(m.size for m in S.get_matching_blocks()) >= len(a) / 2
    for op, i1, i2, j1, j2 in S.get_opcodes():
        if op == "equal": continue
        neuf = " ".join(b[j1:j2])
        n = sum(" " + neuf + " " in v for v in vus) if neuf else 0
        if n and (not a[i1:i2] or n >= 2 and (meme or proche(a[i1:i2], b[j1:j2]) >= 0.35)): continue
        if not neuf and any(" " + " ".join(a[max(0, i1 - 1):i1] + a[i2:i2 + 1]) + " " in v for v in vus): continue   # mot de trop : une écoute ne l'a pas
        if a[i1:i2] and neuf and proche(a[i1:i2], b[j1:j2]) >= 0.6: continue
        return False
    return True


def marque(texte, inconnus):
    """« sur un nifan » -> « sur OnlyFans » : un mot absent du dictionnaire qui sonne comme une marque connue."""
    w = texte.split()
    for i, x in enumerate(w):
        if len(nu(x)) < 5 or nu(x) not in {nu(m) for m in inconnus}: continue
        s, m = max((proche([nu(x)], [m.replace(" ", "")]), m) for m in MARQUES); d = i
        if i and m[0] in "OI" and nu(w[i - 1]) in ("un", "on", "en", "in"): d = i - 1   # « un nifan » : le « On » d'OnlyFans pris pour un mot
        if s >= 0.75: return " ".join(w[:d] + [m + (re.search(r"[.,!?…]*$", x).group())] + w[i + 1:])
    return texte


def poser(mots, idx, texte):
    """Le nouveau texte sur les instants des anciens mots : un mot gardé garde son instant, les autres se partagent la place laissée."""
    neufs = str(texte).split(); vieux = [mots[i] for i in idx]; out = []
    a, b = [nu(m["w"]) for m in vieux], [nu(w) for w in neufs]
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal" or (op == "replace" and i2 - i1 == j2 - j1):
            out += [dict(vieux[i], w=neufs[j]) for i, j in zip(range(i1, i2), range(j1, j2))]
        elif op == "delete":
            if out: out[-1]["e"] = vieux[i2 - 1]["e"]
        else:
            if i2 > i1: mod, d, f = vieux[i1], float(vieux[i1]["s"]), float(vieux[i2 - 1]["e"])
            elif out:                                                      # mot ajouté : il prend la fin du mot d'avant
                mod = out[-1]; f = float(mod["e"]); d = (float(mod["s"]) + f) / 2; mod["e"] = round(d, 3)
            else: mod = vieux[0]; d = float(mod["s"]); f = (d + float(mod["e"])) / 2; vieux[0] = dict(mod, s=round(f, 3))
            poids = [len(w) + 1 for w in neufs[j1:j2]]; t = d
            for w, p in zip(neufs[j1:j2], poids):
                e = t + (f - d) * p / sum(poids); out.append(dict(mod, w=w, s=round(t, 3), e=round(e, 3))); t = e
    return out


def _demander(lignes, consigne, champ):
    import ecrire, reseau
    if not reseau.ia_disponible(): return {}
    outil = {"name": "phrases", "description": "Le résultat, phrase par phrase.", "input_schema": ecrire._schema({"phrases": {"type": "array",
             "items": ecrire._schema({"n": {"type": "integer"}, **champ}, ["n"] + list(champ))}}, ["phrases"])}
    r = ecrire._appel(reseau.claude(raisonner=True), None, [{"role": "user", "content": consigne + "\n\n" + "\n".join(lignes)}], outil, max_tokens=3000)
    out = {}
    for x in ecrire._liste(r.get("phrases")):
        try: out[int(x["n"])] = x
        except (KeyError, TypeError, ValueError): pass
    return out


SENS = ("Voici un dialogue de sketch TikTok français (langage parlé, argot, blagues crues possibles), écrit par un logiciel qui entend parfois mal. "
        "Donne les phrases où un mot n'existe pas, ou qui ne veulent rien dire dans la conversation (ex. « films de bouleurs », « t'es laitise », "
        "un mot qui manque). L'argot, les gros mots, les prénoms, les marques et les phrases drôles sont normaux : ne les signale pas.")
JUSTE = ("Dialogue de sketch TikTok français. Pour chaque phrase, plusieurs logiciels ont écrit ce qu'ils ont entendu. Écris la phrase réellement "
         "PRONONCÉE, mot pour mot, bien orthographiée (« t'es » et non « t'est », accords justes). Choisis parmi ce qui a été entendu ; n'invente "
         "rien, n'embellis pas, garde l'argot, les gros mots, les répétitions et les fautes de français parlé. Une marque ou un nom connu écrit "
         "comme il s'entend s'écrit juste (« sur un nifan » : « sur OnlyFans » ; « chez Def » : « chez EDF »). Phrase [bizarre] où aucune version n'a de "
         "sens : écris celle qui SONNE presque pareil (un mot absent du dictionnaire est de l'argot, un prénom, ou un mot mal entendu) et répond à la phrase d'avant. En cas de doute, garde la version A.")


def corriger(mots, autres, B=None, ecouter=None, journal=print, demander=None, isoler=None, dico=None, temoins=()):
    """mots : l'écoute gardée ; autres : les autres écoutes (listes de mots avec leurs instants). -> mots corrigés (mêmes instants).
    temoins : écoutes de plus, qui comptent pour corriger une phrase en doute mais ne la mettent pas en doute toutes seules (Cohere)."""
    if os.environ.get("MOTS_JUSTES", "1") == "0" or not mots: return mots
    demander = demander or _demander; P = phrases(mots); T = [" ".join(mots[i]["w"] for i in p) for p in P]
    bornes = [(float(mots[p[0]]["s"]), float(mots[p[-1]]["e"])) for p in P]
    var = [[v for v in (pendant(a, *b) for a in autres if a) if v] for b in bornes]      # doublons gardés : deux écoutes d'accord comptent double
    plat = lambda t: " ".join(nu(w) for w in t.split() if nu(w))
    voir = {k for k in range(len(P)) if any(plat(v) != plat(T[k]) for v in var[k])}
    for k, b in enumerate(bornes): var[k] += [v for v in (pendant(a, *b) for a in temoins if a and not any(a is x for x in autres)) if v]
    try: louches = set(demander([f"{k}. {t}" for k, t in enumerate(T)], SENS, {"probleme": {"type": "string"}})) & set(range(len(P)))
    except Exception as e: __import__("pannes").avale(e); louches = set()
    try: inconnus = {k: v for k, v in (dico(T) if dico else {}).items() if 0 <= k < len(P)}
    except Exception as e: __import__("pannes").avale(e); inconnus = {}
    louches |= set(inconnus)
    voir = sorted(voir | louches, key=lambda k: (k not in louches, k))[:PHRASES_MAX]
    if not voir: return mots
    if ecouter:
        try:
            for n, t in (ecouter([bornes[k] for k in voir]) or {}).items():
                if t and 0 <= n < len(voir): var[voir[n]].append(t)
        except Exception as e: __import__("pannes").avale(e)
    for k in sorted(louches)[:ISOLEES] if isoler else []:                  # le passage seul, sans le reste du son : souvent mieux entendu
        try: t = isoler(max(0.0, bornes[k][0] - 0.25), bornes[k][1] + 0.25)   # (« chez Def » dans le son entier, « chez EDF » tout seul)
        except Exception as e: __import__("pannes").avale(e); break
        if t: var[k].append(t)
    lignes = []
    for k in sorted(voir):
        lignes.append(f"{k}. (avant : « {T[k - 1] if k else ''} » ; après : « {T[k + 1] if k + 1 < len(T) else ''} »)" + (" [bizarre]" if k in louches else "")
                      + (f" [absent du dictionnaire : {', '.join(inconnus[k])}]" if k in inconnus else "")
                      + f" A : « {T[k]} »" + "".join(f" | {chr(66 + j)} : « {v} »" for j, v in enumerate(dict.fromkeys(var[k]))))
    try: rep = demander(lignes, JUSTE, {"texte": {"type": "string"}})
    except Exception as e: __import__("pannes").avale(e); rep = {}
    fait, out = [], []
    for k, p in enumerate(P):
        t = str((rep.get(k) or {}).get("texte") or "").strip(" «»\"") if k in voir else ""
        sur = bool(t) and accepte(T[k].split(), t.split(), var[k]); base = t if sur else T[k]
        nom = marque(base, inconnus.get(k, [])); sur = sur or nom != base; t = nom
        if sur and t != T[k]:
            if not re.search(r"[.!?…]$", t) and re.search(r"[.!?…]$", T[k]): t += T[k][-1]
            out += poser(mots, p, t); fait.append(f"« {T[k][:45]} » → « {t[:45]} »")
        else: out += [mots[i] for i in p]
    reste = len(louches - {k for k in voir if str((rep.get(k) or {}).get("texte") or "")})
    journal(f"  mots justes : {len(voir)} phrase(s) relue(s) avec toutes les écoutes, {len(louches)} bizarre(s), {len(fait)} corrigée(s)")
    for f in fait: journal("    " + f)
    if B is not None: B.note("ingé son", "chaque phrase a un sens", reste == 0, f"{len(fait)} phrase(s) corrigée(s)" + (f", {reste} sans réponse" if reste else ""))
    return out
