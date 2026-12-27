"""Relecture finale des textes, juste avant le dessin (26 décembre 2026, accord de l'auteur : points 2, 3, 4 et 12 de sa liste).

Constat sur les 6 sons de la réserve : « Êtes-vous prêt. » sans point d'interrogation (et donc sans la mine de question), « C'est qui luit »,
« évaluerais-vous », « fière de son » dit par le père et « corps » par la fille, répliques réduites à « J. » ou « ? ».
  1. coller : apostrophes et tirets décollés (« d 'abord », « allons -y »), « ? » tout seul, bout de mot isolé (« J. ») ;
  2. recoudre : la fin d'une phrase (1 ou 2 mots) passée chez l'autre personnage revient à celui qui l'a commencée ;
  3. questions : les tournures sûres (« est-ce que », « êtes-vous », « c'est qui ») prennent leur point d'interrogation, sans IA ;
  4. relire : une IA gratuite relit le dialogue ENTIER, qui parle compris. Un mot n'est changé que s'il sonne pareil, ou si le passage réécouté
     seul le dit ; « ce n'est pas lui qui dit ça » n'est jamais appliqué, seulement compté comme un doute (contrôle final).
Jamais une réplique corrigée par l'auteur ; un texte écrit à l'écran par le créateur ne reçoit que ses points d'interrogation.
RELECTURE=0 pour tout couper, RELECTURE_IA=0 pour l'IA seule."""
import os, re
from mots_justes import nu, poser, proche

FIN = re.compile(r"[.!?…]+[»\"]?$")
PETITS = {"a", "à", "y", "ô", "o", "oh", "ah", "eh", "hé", "ha", "on", "tu", "je", "il", "et", "ok", "ou", "où", "un", "le", "la", "de", "en", "ça", "si", "là", "va", "au", "du",
          "ce", "se", "ne", "me", "te", "ta", "ma", "sa", "es", "as", "ai", "or", "ni", "vu", "su", "pu", "eu", "bu", "lu", "tv", "pq", "qg", "mc", "dj"}
IMPERATIF = re.compile(r"^(tenez|taisez|calmez|asseyez|levez|poussez|cassez|barrez|dépêchez|arrêtez|regardez|écoutez|dites|donnez|laissez|excusez|servez|détendez|rendez|méfiez|"
                       r"occupez|imaginez|rappelez|tirez|débrouillez|allez|mettez|réveillez|préparez|amusez|reposez|installez|foutez|figurez|souvenez|inquiétez|retournez|habillez|lavez|"
                       r"sauvez|cachez|appelez|présentez|bougez|approchez|concentrez|dégagez|allons|souviens|rappelle|tais|casse|calme)-", re.I)
INVERSION = re.compile(r"^(?:(?:et|mais|alors|donc|du coup|bon|non|bah|ben|monsieur|madame|papa|maman|d'ailleurs|sinon|comment|où|quand|que|qu|combien|pourquoi)[ ,]+)*(?:[a-zàâéèêëîïôûùç']+[ '])?"
                       r"[a-zàâéèêëîïôûùç']*[a-zàâéèêëîïôûùç](?:-t)?-(?:vous|tu|ils?|elles?|on|nous)\b(?!-)", re.I)
DEBUT_Q = re.compile(r"^(?:(?:et|mais|alors|donc|du coup|bon|non|bah|ben|attends|ah|oh|papa|maman)[ ,]+)*(?:est-ce qu|qu'est-ce qu|qui est-ce|c'est qui\b|c'est quoi\b|c'est où\b|c'est quand\b|c'est combien\b|"
                     r"pourquoi (?!pas grand|faire)|comment (?:ça\b|tu\b|vous\b|il\b|elle\b|on\b|je\b)|où est\b|combien (?:de|ça|tu)\b|t'es qui\b|t'es où\b)", re.I)
FIN_Q = re.compile(r"(?:\b(?:tu|vous|il|elle|on|ils|elles|ça|t'\w+)\b.{0,30}\b(?:où|comment|combien|quand|pourquoi)|\bs'appelle comment|\bc'est qui(?: (?:ça|lui|elle|celui-là))?|\bc'est quoi(?: (?:ça|ce \w+))?|"
                   r"\b(?:tu|vous|il|elle|on|ils) (?:\w+ )?(?:fais|faites|fait|fous|foutez|veux|voulez|dis|dites|regardes|racontes|as fait|avez fait|as dit)(?: \w+)? quoi(?: .{1,18})?|\bou pas|"
                   r"\btu (?:veux|vois|fais) quoi|\bc'est ça hein|\bquel âge)$", re.I)
SURE_PAS = re.compile(r"\b(?:je (?:sais|vois|comprends|me demande)|tu sais|vous savez|il sait|elle sait|dis-moi|dites-moi|voilà|parce que|c'est là|quand)\b", re.I)


# mots qui ne finissent jamais une phrase : ce qui suit est la même phrase, donc la même personne (pas « mais » : souvent quelqu'un qu'on coupe)
SUITE = set("je tu j le la les un une des du de d ma ta sa mes tes ses mon ton son notre votre ce cet cette ces au aux à avec pour dans chez sans sur que qu".split())


def actif(): return os.environ.get("RELECTURE", "1") != "0"


def est_question(phrase):
    """Tournure qui ne peut être qu'une question (sans IA, prudente : dans le doute, non)."""
    t = re.sub(r"[.!?…,»\"]+$", "", re.sub(r"\s+", " ", str(phrase).replace("’", "'")).strip())
    if not t or len(t.split()) > 18: return False                          # (tirade sans aucun point : on ne sait pas où elle s'arrête)
    if t.lower() in ("pourquoi", "quoi", "pourquoi pas", "mais pourquoi pas", "mais pourquoi", "comment ça", "hein", "comment", "où ça", "qui ça", "et alors"): return t.lower() != "comment"
    if DEBUT_Q.match(t): return True
    if INVERSION.match(t):
        tete = re.search(r"([\wàâéèêëîïôûùç']+)-(?:t-)?(?:vous|tu|ils?|elles?|on|nous)\b", t, re.I)
        return bool(tete) and not IMPERATIF.match(tete.group(1) + "-") and not re.search(r"\b(?:peut-être|dit-(?:il|elle|on)|vas-y|semble-t-il)\b", tete.group(0), re.I)
    return bool(FIN_Q.search(t)) and not SURE_PAS.search(t)


# ------------------------------------------------------------------ 1. avant de couper en répliques
# accords que l'écoute rate toujours et qui ne laissent aucun doute (même son, aucune autre lecture possible)
FAUTES = ((r"rais-vous\b", "riez-vous"), (r"(?<=\w{2})ais-vous\b", "iez-vous"), (r"é-vous\b", "ez-vous"), (r"\bc'est (qui|quoi) luit\b", r"c'est \1 lui"), (r"\b(chez|avec|pour|contre|et) luit\b", r"\1 lui"),
          (r"\bj'est\b", "j'ai"), (r"\bsa (va|fait)\b", r"ça \1"), (r"\bcomment sa\b", "comment ça"))


def _fautes(L):
    t = " ".join(m["w"].replace("’", "'") for m in L); n = t
    for a, b in FAUTES: n = re.sub(a, lambda m, b=b: (lambda x: x[:1].upper() + x[1:] if m.group(0)[:1].isupper() else x)(m.expand(b)), n, flags=re.I)
    if n == t or len(n.split()) != len(L): return 0
    k = sum(a != b for a, b in zip(t.split(), n.split()))
    for m, a, b in zip(L, t.split(), n.split()):
        if a != b: m["w"] = b
    return k


def coller(mots):
    """Mots de l'écoute : [{w, s, e…}] -> les morceaux d'un même mot recollés, ponctuation seule rattachée, bout de mot isolé retiré."""
    if not actif(): return mots
    out = []
    for k, m in enumerate(mots):
        w = str(m["w"]).strip()
        if not w: continue
        if out and re.fullmatch(r"[dD]['’.,]?", out[-1]["w"]) and re.match(r"accord\b", w, re.I) and float(m["s"]) - float(out[-1]["e"]) < 0.6:
            out[-1] = dict(out[-1], w=out[-1]["w"][0] + "'" + w.lower(), e=float(m["e"])); continue   # « D. » / « Accord » (vu le 26 décembre)
        if out and (not re.search(r"\w", w) or re.match(r"['’]\w", w) or re.match(r"-[^\W\d]", w) or re.search(r"\w['’]$", out[-1]["w"]) and float(m["s"]) - float(out[-1]["e"]) < 0.3):
            if re.search(r"\w", w) or not FIN.search(out[-1]["w"]): out[-1] = dict(out[-1], w=out[-1]["w"] + w, e=max(float(out[-1]["e"]), float(m["e"])))
            continue
        if not re.search(r"\w", w): continue
        seul = nu(w); suite = nu(mots[k + 1]["w"]) if k + 1 < len(mots) else ""
        if (1 <= len(seul) <= 2 and seul.isalpha() and seul not in PETITS and float(m["e"]) - float(m["s"]) < 0.12 and (not suite or suite.startswith(seul[0]))
                and (not out or float(m["s"]) - float(out[-1]["e"]) > 0.3)): continue   # « J. » … « J'ai rien contre » : le mot commencé, déjà réécrit après
        out.append(dict(m, w=w))
    return out or mots


def questions(mots):
    """Les points d'interrogation sûrs, dès l'écoute : une réplique est coupée après une question (souvent, l'autre répond)."""
    if not actif() or not mots: return mots
    d = 0
    for i, m in enumerate(mots):
        fin = FIN.search(m["w"]); pause = i + 1 == len(mots) or float(mots[i + 1]["s"]) - float(m["e"]) > 0.5
        if not fin and not pause: continue
        if (not fin or fin.group(0) == ".") and est_question(" ".join(x["w"] for x in mots[d:i + 1])): m["w"] = re.sub(r"[.,;:]*$", "", m["w"]) + "?"
        d = i + 1
    return mots


# ------------------------------------------------------------------ outils sur les répliques
def _espace(reps): return any(re.search(r"\w [?!]", str(r.get("t") or "")) for r in reps)


def _lire(r):
    """Mots d'une réplique, un par mot affiché, avec leurs instants."""
    t = re.sub(r"\s+([?!:;»…]+)", r"\1", str(r.get("t") or "")).replace("« ", "«").strip()
    L = [{"w": str(w), "s": float(a), "e": float(b)} for w, a, b in r.get("_mots") or []]
    if not L: return None
    return L if [m["w"] for m in L] == t.split() else poser(L, range(len(L)), t)


def _ecrire(r, L, espace):
    if not L: return
    t = " ".join(m["w"] for m in L); av = str(r.get("t") or "")
    r["_mots"] = [[m["w"], round(m["s"], 3), round(m["e"], 3)] for m in L]
    r["t"] = re.sub(r"(?<=[\w)»])([?!]+)(?=\s|$)", r" \1", t) if espace else t
    if r.get("d"):
        ton = re.match(r"\s*(\[[^\]]*\])", str(r["d"])); r["d"] = (ton.group(1) + " " if ton else "") + r["t"]
    return r["t"] != av


def _phrases(L):
    out = [[]]
    for i, m in enumerate(L):
        out[-1].append(i)
        if FIN.search(m["w"]) and i + 1 < len(L): out.append([])
    return out


def _libre(r): return not r.get("_auteur") and bool(r.get("_mots")) and not r.get("_mots_estimes")


# ------------------------------------------------------------------ 2. phrases coupées entre deux personnages
def recoudre(sk, journal=print):
    """« Une femme libérée et fière de son » / « corps. Et pour la vidéo ? » : le mot « corps. » revient à celui qui a commencé la phrase."""
    reps = sk.get("repliques") or []; esp = _espace(reps); n = 0; vides = set()
    for k in range(len(reps) - 1):
        a, b = reps[k], reps[k + 1]
        if k in vides or not _libre(a) or not _libre(b) or a.get("p") == b.get("p"): continue
        A, B = _lire(a), _lire(b)
        if not A or not B or re.search(r"[.!?…,:;]$", A[-1]["w"]) or not B[0]["w"][:1].islower(): continue
        ecart = float(b["_deb"]) + B[0]["s"] - (float(a["_deb"]) + A[-1]["e"])
        p = _phrases(B)[0]; coupe = nu(A[-1]["w"]) in SUITE and os.environ.get("RECOUDRE_LONG", "1") != "0"
        if coupe and ecart <= 0.7 and len(p) > 2:                             # « Nan, je » / « parle avec ma copine Clara. »
            debut = _phrases(A)[-1]
            if len(debut) == 1 and len(A) > 1:                                 # un seul mot en fin de réplique (« … prévenu. Je » / « t'avais prévenu ») : il va avec la suite
                m = A.pop(); d = float(a["_deb"]) + m["s"] - float(b["_deb"]); B = [dict(m, s=0.0, e=m["e"] - m["s"])] + [dict(x, s=x["s"] - d, e=x["e"] - d) for x in B]
                b["_deb"] = round(float(b["_deb"]) + d, 3); a["_fin"] = round(float(a["_deb"]) + A[-1]["e"], 3); _ecrire(a, A, esp); _ecrire(b, B, esp); n += 1; continue
            for x in (a, b): x["_certitude"] = min(70, int(x.get("_certitude") or 70))   # une phrase à deux voix : on n'est plus sûr, le contrôle final le saura
            if len(debut) == 1 or len(p) > 6: continue
        elif ecart > 0.45 or len(p) > 2: continue
        if not FIN.search(B[p[-1]]["w"]): continue
        d = float(b["_deb"]) - float(a["_deb"]); A += [dict(B[i], s=B[i]["s"] + d, e=B[i]["e"] + d) for i in p]; B = B[len(p):]
        a["_fin"] = round(float(a["_deb"]) + A[-1]["e"], 3); _ecrire(a, A, esp); n += 1
        if not B: vides.add(k + 1); continue
        z = B[0]["s"]; b["_deb"] = round(float(b["_deb"]) + z, 3); _ecrire(b, [dict(m, s=m["s"] - z, e=m["e"] - z) for m in B], esp)
    if vides:
        carte, garde = {}, []
        for k, r in enumerate(reps):
            if k in vides: carte[k] = [len(garde) - 1]; garde[-1].update({"chute": True} if r.get("chute") else {}); continue
            carte[k] = [len(garde)]; garde.append(r)
        sk["repliques"] = garde; __import__("doublage").renumeroter(sk, carte)
    if n: journal(f"  relecture : {n} fin(s) de phrase rendue(s) à celui qui l'avait commencée")
    return n


# ------------------------------------------------------------------ 3. et 4. questions, sens
def _questionner(L, idx):
    m = L[idx[-1]]
    if "?" in m["w"] or re.search(r"(!|…|\.\.\.)[»\"]?$", m["w"]): return 0
    m["w"] = re.sub(r"[.,;:]*$", "", m["w"]) + "?"; return 1


CONSIGNE = ("Dialogue complet d'un sketch TikTok français, écrit par un logiciel qui entend parfois mal. Chaque ligne : numéro, personnage, phrase. Relis TOUT comme un correcteur "
            "et rends SEULEMENT les lignes qui ont un défaut :\n- « question » vrai si la phrase est une question dans cette conversation et n'a pas son point d'interrogation (pas les "
            "affirmations ni les ordres) ;\n- « texte » : la phrase réellement prononcée quand un mot est mal entendu ou mal écrit (« C'est qui luit » : « C'est qui lui » ; « Comment "
            "évaluerais-vous » : « Comment évalueriez-vous » ; « on y va peut-être fort » compris de travers…). Mot pour mot, ce qui SONNE pareil ; garde l'argot, les gros mots, les répétitions, "
            "le français parlé (« j'ai pas », « t'as »). N'embellis rien. Vide si la phrase est bonne ;\n- « autre » vrai si, d'après la conversation, c'est sûrement l'AUTRE personnage qui la "
            "dit (il se répondrait à lui-même). Dans le doute, faux.")


def relire(sk, ecouter=None, demander=None, journal=print):
    """L'IA relit tout ; chaque proposition est contrôlée ici. ecouter(début, fin) -> [ce que chaque logiciel entend sur ce seul passage]."""
    import mots_justes
    reps = sk.get("repliques") or []; ecrit = bool((sk.get("doublage") or {}).get("ecrit")); lu = {k: _lire(r) for k, r in enumerate(reps) if _libre(r)}
    U = [(k, p) for k, L in lu.items() if L for p in _phrases(L)]
    if len(U) < 3: return 0, 0, 0
    qui = {p: f"Personnage {i + 1}" for i, p in enumerate(dict.fromkeys(r.get("p") for r in reps if r.get("p") not in (None, "narrateur")))}
    dit = lambda k, p: " ".join(lu[k][i]["w"] for i in p)
    lignes = [f"{n}. {qui.get(reps[k].get('p'), 'Voix')} : {dit(k, p)}" for n, (k, p) in enumerate(U)]
    rep = (demander or mots_justes._demander)(lignes, CONSIGNE, {"question": {"type": "boolean"}, "texte": {"type": "string"}, "autre": {"type": "boolean"}}) or {}
    vrai = lambda x: x is True or str(x).lower() in ("true", "vrai", "oui"); nq = nt = nd = 0; esp = _espace(reps); change = {}
    if len(rep) > max(8, 0.6 * len(U)): rep = {n: x for n, x in rep.items() if vrai(x.get("question"))}   # une IA qui « corrige » presque tout ne relit pas
    for n, x in rep.items():
        if not 0 <= n < len(U): continue
        k, p = U[n]; L = lu[k]; avant = dit(k, p); t = re.sub(r"\s+([?!:;»…]+)", r"\1", str(x.get("texte") or "").strip(" «»\"")); t = re.sub(r"^Personnage \d+ ?: ?", "", t)
        if vrai(x.get("question")): nq += _questionner(L, p)
        if t and not ecrit and [nu(w) for w in t.split()] != [nu(w) for w in avant.split()] and bon(avant, t, (lambda: ecouter(float(reps[k]["_deb"]) + L[p[0]]["s"], float(reps[k]["_deb"]) + L[p[-1]]["e"])) if ecouter else None):
            fin = FIN.search(L[p[-1]]["w"]); t = FIN.sub("", t) + ("?" if "?" in L[p[-1]]["w"] else fin.group(0) if fin else ""); change.setdefault(k, []).append((p, t))
            journal(f"    « {avant[:60]} » → « {t[:60]} »"); nt += 1
        if vrai(x.get("autre")) and not reps[k].get("_hors_champ"): reps[k]["_sens_doute"] = True; reps[k]["_certitude"] = min(70, int(reps[k].get("_certitude") or 70)); nd += 1
    for k, ch in change.items():
        for p, t in sorted(ch, reverse=True): lu[k] = lu[k][:p[0]] + poser([dict(m) for m in lu[k][p[0]:p[-1] + 1]], range(len(p)), t) + lu[k][p[-1] + 1:]
    for k, L in lu.items():
        if L: _ecrire(reps[k], L, esp)
    return nq, nt, nd


def bon(avant, apres, ecouter=None):
    """Garder la correction de l'IA ? Chaque morceau changé sonne presque pareil (80 %), sinon le passage réécouté seul doit le dire."""
    import difflib
    a, b = [nu(w) for w in avant.split()], [nu(w) for w in apres.split()]
    if not b or abs(len(a) - len(b)) > 2 or difflib.SequenceMatcher(None, a, b, autojunk=False).ratio() < 0.4 and proche(a, b) < 0.8: return False
    pareil = True
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op != "equal" and (not a[i1:i2] or not b[j1:j2] or proche(a[i1:i2], b[j1:j2]) < 0.8): pareil = False
    if pareil: return True
    if not ecouter: return False
    try: vus = [v for v in ecouter() or [] if v]
    except Exception as e: __import__("pannes").avale(e); return False
    S = difflib.SequenceMatcher(None, a, b, autojunk=False)
    for op, i1, i2, j1, j2 in S.get_opcodes():
        neuf = " " + " ".join(b[max(0, j1 - 1):j2 + 1]) + " "                # le mot nouveau AVEC ses voisins
        if op != "equal" and not any(neuf in " " + " ".join(nu(w) for w in v.split()) + " " for v in vus): return False
    return bool(vus)


def appliquer(sk, ecouter=None, demander=None, journal=print):
    """Toute la relecture sur un sketch dont on sait qui parle. -> (questions, mots, doutes)."""
    if not actif() or not sk.get("repliques"): return 0, 0, 0
    recoudre(sk, journal); reps = sk["repliques"]; esp = _espace(reps); q0 = f0 = 0
    for k, r in enumerate(reps):
        L = _lire(r) if _libre(r) else None
        if not L: continue
        f0 += 0 if (sk.get("doublage") or {}).get("ecrit") else _fautes(L); P = _phrases(L); n = reps[k + 1] if k + 1 < len(reps) else None
        if n and not FIN.search(L[-1]["w"]) and float(n.get("_deb") or 0) - float(r["_fin"]) < 0.4: P = P[:-1]   # la phrase continue dans la réplique suivante
        q0 += sum(_questionner(L, p) for p in P if est_question(" ".join(L[i]["w"] for i in p))); _ecrire(r, L, esp)
    nq = nt = nd = 0
    if os.environ.get("RELECTURE_IA", "1") != "0":
        try: nq, nt, nd = relire(sk, ecouter, demander, journal)
        except Exception as e: __import__("pannes").avale(e)
    (sk.setdefault("doublage", {}))["relecture"] = {"questions": q0 + nq, "mots": f0 + nt, "doutes": nd}
    journal(f"  relecture finale : {q0 + nq} point(s) d'interrogation remis, {f0 + nt} mot(s) ou phrase(s) corrigée(s), {nd} réplique(s) dont le sens fait douter de qui parle")
    return q0 + nq, f0 + nt, nd
