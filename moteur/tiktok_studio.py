"""Vos vraies statistiques TikTok Studio (choix de l'auteur du 11 décembre 2026, idée 6).

Le robot ne voit sur le profil public que le nombre de vues. TikTok Studio (ordinateur : Statistiques -> Exporter les données) donne bien
plus : durée moyenne regardée, part des gens qui regardent jusqu'au bout, pays, sources des vues (« Pour toi », profil, recherche…).
L'auteur dépose le fichier (.xlsx ou .csv) sur le site (Réglages -> « 📊 Statistiques TikTok Studio ») ; il est rangé dans
episodes/tiktok_studio/, puis ce programme (workflow studio.yml, lancé tout seul au dépôt) le lit et écrit episodes/tiktok_studio.json :
moyennes, vidéos qui retiennent le mieux / le moins, rattachées à nos vidéos (début de la description), pays et sources des vues.
Les colonnes sont reconnues par leur nom (français ou anglais) : l'export de TikTok change de forme de temps en temps."""
import csv, datetime, glob, io, json, os, re, sys, unicodedata
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ICI)
DOSSIER = os.path.join(ICI, "..", "episodes", "tiktok_studio")
SORTIE = os.path.join(ICI, "..", "episodes", "tiktok_studio.json")

COLONNES = {                                                               # nom reconnu -> mots possibles dans l'en-tête
    "duree_moy": ("average watch time", "temps de visionnage moyen", "duree moyenne", "average time watched", "temps moyen"),
    "complet": ("watched full video", "regarde la video en entier", "vue en entier", "completion", "full video", "en entier"),
    "titre": ("video title", "titre", "description", "legende", "caption", "contenu", "content"),
    "date": ("post time", "date de publication", "publie le", "publication", "date", "posted"),
    "vues": ("video views", "vues de la video", "vues", "views", "lectures", "plays"),
    "likes": ("likes", "j'aime", "jaime"),
    "commentaires": ("comments", "commentaires"),
    "partages": ("shares", "partages"),
    "pays": ("territor", "pays", "country", "region"),
    "source": ("traffic source", "source du trafic", "source"),
    "part": ("percentage", "pourcentage", "part", "%"),
}


def _nu(t):
    t = unicodedata.normalize("NFKD", str(t or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9%' ]", " ", t)).strip()


def _nombre(v):
    if v is None: return None
    if isinstance(v, (int, float)): return float(v)
    t = str(v).strip().replace(" ", "").replace("\xa0", "").replace(" ", "")
    m = re.match(r"^(\d+):(\d{2})(?::(\d{2}))?$", t)                       # 0:12 ou 1:02:03 (durée)
    if m: return float(m.group(1)) * (3600 if m.group(3) else 60) + float(m.group(2)) * (60 if m.group(3) else 1) + float(m.group(3) or 0)
    pc = t.endswith("%"); t = t.rstrip("%s").replace(",", ".")
    mult = 1000 if t[-1:].lower() == "k" else 1e6 if t[-1:].lower() == "m" else 1
    t = t.rstrip("kKmM")
    try: x = float(t) * mult
    except ValueError: return None
    return x / 100 if pc else x


def lignes(chemin):
    """Toutes les feuilles du fichier : [(nom de feuille, [lignes])]."""
    if chemin.lower().endswith((".xlsx", ".xlsm")):
        import openpyxl
        wb = openpyxl.load_workbook(chemin, read_only=True, data_only=True)
        return [(ws.title, [list(r) for r in ws.iter_rows(values_only=True)]) for ws in wb.worksheets]
    brut = open(chemin, "rb").read()
    for enc in ("utf-8-sig", "utf-16", "latin-1"):
        try: txt = brut.decode(enc); break
        except UnicodeDecodeError: continue
    sep = max((",", ";", "\t"), key=lambda s_: txt[:2000].count(s_))
    return [("csv", list(csv.reader(io.StringIO(txt), delimiter=sep)))]


def tableau(rows):
    """(colonnes reconnues {nom: index}, lignes de données) : la 1re ligne qui contient au moins 2 en-têtes reconnus."""
    for k, r in enumerate(rows[:15]):
        cols = {}
        for j, c in enumerate(r or []):
            n = _nu(c)
            if not n: continue
            for nom, mots in COLONNES.items():
                if nom not in cols and any(m in n for m in mots): cols[nom] = j; break
        if len(cols) >= 2: return cols, [x for x in rows[k + 1:] if x and any(v not in (None, "") for v in x)]
    return {}, []


def _med(l):
    l = sorted(x for x in l if x is not None)
    return round(l[len(l) // 2], 3) if l else None


def analyser(fichiers=None, historique=None):
    fichiers = fichiers if fichiers is not None else sorted(glob.glob(os.path.join(DOSSIER, "*")), key=os.path.getmtime)
    if historique is None:
        try: historique = json.load(open(os.path.join(ICI, "..", "episodes", "historique.json"), encoding="utf-8"))
        except (OSError, ValueError): historique = []
    videos, pays, sources, vus = {}, {}, {}, []
    for f in fichiers[-6:]:                                                # les 6 derniers dépôts
        try: feuilles = lignes(f)
        except Exception as e: print(f"  {os.path.basename(f)} illisible ({str(e)[:100]})"); continue
        for nom_f, rows in feuilles:
            cols, data = tableau(rows)
            if not cols: continue
            vus.append(f"{os.path.basename(f)} / {nom_f} : " + ", ".join(sorted(cols)))
            val = lambda r, c: r[cols[c]] if c in cols and cols[c] < len(r) else None
            if "pays" in cols or "source" in cols:                         # feuille « pays » ou « sources des vues »
                cible = pays if "pays" in cols else sources
                for r in data:
                    k = str(val(r, "pays" if "pays" in cols else "source") or "").strip()
                    p = _nombre(val(r, "part")) if "part" in cols else _nombre(val(r, "vues"))
                    if k and p is not None: cible[k] = p
                continue
            for r in data:                                                 # une ligne par vidéo
                t = str(val(r, "titre") or "").strip()
                if not t and "date" not in cols: continue
                cle = (t[:60] or str(val(r, "date")))
                d = videos.setdefault(cle, {"titre": t[:120], "date": str(val(r, "date") or "")[:19]})
                for c in ("vues", "duree_moy", "complet", "likes", "commentaires", "partages"):
                    x = _nombre(val(r, c))
                    if x is not None and c == "complet" and x > 1: x = x / 100     # (« 18 » dans une colonne en %)
                    if x is not None: d[c] = x
    if not videos and not pays and not sources: return None
    # rattachées à nos vidéos : le début de la description (sans emoji ni hashtags)
    nos = [(re.sub(r"[^a-z0-9 ]", "", _nu(h.get("legende") or ""))[:40], h) for h in historique if h.get("publie") is True and h.get("legende")]
    for d in videos.values():
        cle = re.sub(r"[^a-z0-9 ]", "", _nu(d["titre"]))[:40]
        h = next((h for n, h in nos if cle and n and (n.startswith(cle[:25]) or cle.startswith(n[:25]))), None)
        if h:
            d["fichier"] = h.get("fichier"); d["lieu"] = (h.get("recette") or {}).get("lieu"); d["duree"] = h.get("duree")
            if d.get("duree_moy") and h.get("duree"): d["part_regardee"] = round(min(1.0, d["duree_moy"] / max(1.0, float(h["duree"]))), 3)
    V = list(videos.values())
    classe = sorted([v for v in V if v.get("complet") is not None], key=lambda v: -v["complet"])
    par_lieu = {}
    for v in V:
        if v.get("lieu") and v.get("complet") is not None: par_lieu.setdefault(v["lieu"], []).append(v["complet"])
    out = {"date": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), "fichiers": vus[-10:],
           "videos": len(V), "vues_mediane": _med([v.get("vues") for v in V]), "duree_moy_mediane": _med([v.get("duree_moy") for v in V]),
           "complet_median": _med([v.get("complet") for v in V]), "part_regardee_mediane": _med([v.get("part_regardee") for v in V]),
           "meilleures": classe[:5], "moins_bonnes": classe[-5:][::-1] if len(classe) > 5 else [],
           "par_lieu": {k: _med(l) for k, l in par_lieu.items() if len(l) >= 2},
           "pays": dict(sorted(pays.items(), key=lambda kv: -kv[1])[:10]), "sources": dict(sorted(sources.items(), key=lambda kv: -kv[1])[:8])}
    return out


def main():
    res = analyser()
    if not res: print("Statistiques TikTok Studio : aucun fichier lisible"); return 0
    json.dump(res, open(SORTIE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"Statistiques TikTok Studio : {res['videos']} vidéo(s), regardées en entier (médiane) : {res['complet_median']}, "
          f"pays : {', '.join(list(res['pays'])[:4]) or '—'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
