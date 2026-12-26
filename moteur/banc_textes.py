"""Banc d'essai des TEXTES (26 décembre 2026, point 5) : « qui parle » avait ses vraies vidéos de contrôle, pas les mots ; une amélioration pouvait abîmer
les sous-titres sans que personne ne le voie. tests/banc_textes.json : répliques telles que le robot les a écrites sur de vrais sons (« brut »), et ce qui
aurait dû être écrit (« juste » ; null = douteux même à la relecture, non compté). Mesures : mots justes, points d'interrogation trouvés / mis à tort,
phrases justes ABÎMÉES (doit rester à 0). `python moteur/banc_textes.py` : règles seules, 1 seconde ; `--ia` : avec la relecture par l'IA gratuite."""
import copy, difflib, json, os, re, sys
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ICI)
FICHIER = os.path.join(ICI, "..", "tests", "banc_textes.json")


def _mots(t): return re.sub(r"[^\w' -]", " ", str(t).lower().replace("’", "'")).split()


def note(lignes):
    """[(écrit, juste)] -> {mots, questions, a_tort}"""
    bons = total = vus = dus = tort = 0
    for e, j in lignes:
        a, b = _mots(e), _mots(j); total += max(len(a), len(b)); bons += sum(m.size for m in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks())
        q, d = str(e).count("?"), str(j).count("?"); vus += min(q, d); dus += d; tort += max(0, q - d)
    return {"mots": round(bons / max(1, total), 4), "questions": round(vus / max(1, dus), 3), "a_tort": tort}


def tout(ia=False, demander=None, journal=lambda m: None):
    import relecture as R
    if not (ia or demander): demander = lambda *a: {}                      # règles seules
    avant, apres, abimees = [], [], []
    for c in json.load(open(FICHIER, encoding="utf-8")):
        sk = {"repliques": [dict(p=p, t=t, _deb=a, _fin=b, _mots=m, _n=k) for k, (p, t, a, b, m, _j) in enumerate(c["repliques"])], "doublage": {}}
        juste = {k: x[5] for k, x in enumerate(c["repliques"])}; brut = {k: x[1] for k, x in enumerate(c["repliques"])}
        R.appliquer(sk, None, demander, journal); fin = {r["_n"]: r["t"] for r in sk["repliques"]}
        for k, j in juste.items():
            if j is None: continue
            avant.append((brut[k], j)); apres.append((fin.get(k, ""), j))
            if _mots(brut[k]) == _mots(j) and _mots(fin.get(k, "")) != _mots(j): abimees.append((brut[k], fin.get(k, "")))
    return {"avant": note(avant), "apres": note(apres), "abimees": abimees}


if __name__ == "__main__":
    r = tout("--ia" in sys.argv, journal=print)
    for k in ("avant", "apres"): print(f"{k:<6} mots justes {r[k]['mots']:.1%}, questions trouvées {r[k]['questions']:.0%}, mises à tort {r[k]['a_tort']}")
    print(f"phrases justes abîmées : {len(r['abimees'])}"); [print("   ", a, "->", b) for a, b in r["abimees"]]
