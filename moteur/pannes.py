"""Registre des pannes (choix de l'auteur du 11 novembre 2026, idée 20).

À la fin de chaque fabrication (emission.yml), le journal est relu : chaque erreur ou repli (« … impossible », « … indisponible »,
« … en échec », Traceback, « Erreur ») est ramené à sa FORME (chiffres, liens, chemins et textes entre guillemets retirés) pour que la
même panne soit comptée une seule fois, quelle que soit la vidéo. episodes/pannes.json garde, pour chaque forme : le nombre de
fabrications touchées, la première et la dernière date, un exemple et l'étape. Le site (Réglages → « 🧯 Registre des pannes ») montre
celles qui reviennent le plus sur les 30 derniers jours : on corrige d'abord celles-là.
Deux fabrications qui finissent en même temps ne s'écrasent pas (fusion.FUSIONNES : nombres additionnés)."""
import datetime, json, os, re, sys

FICHIER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "episodes", "pannes.json")
SIGNES = re.compile(r"(impossible|indisponible|en échec|échoué|echec|traceback|erreur|error|exception|refus[ée]|introuvable|plante|"
                    r"illisible|n'a pas pu|pas pu |timed? ?out|délai dépassé)", re.I)
BANAL = re.compile(r"(\b0 erreur|aucune erreur|sans erreur|✔|rien à enregistrer|"
                   r"nouvel essai dans|erreur \d+ passagère|refusée score|nouvel essai avec l'IA suivante|"   # nouvel essai automatique : pas une panne
                   r"IA gemini indisponible \(gemini( : aucun modèle disponible \()? ?(429|503)|"   # (24 novembre) Gemini limité à la minute : relais
                   r": gemini[\w.\-]* n'a pas répondu \(|"                    # un modèle essayé parmi d'autres (l'échec final a sa ligne)
                   r"par l'IA refusés?|de l'IA refusées?|crédit ElevenLabs épuisé|quota_exceeded|"   # garde-fous qui ont joué, repli prévu
                   r"refusé \(ne colle pas|HTTP Error 503|Service Unavailable|n'existe plus \(404\)|"   # (21 novembre) décor de la banque écarté
                   r"garder le quota|free-models-per-day|Rate limit reached for model|Request too large for model|"   # (19 déc.) quota gratuit
                   r"Error 429: Too Many Requests|gemini[\w.\-]* : HTTP Error 404|Gemini gemini[\w.\-]* n'a pas répondu \(HTTP Error 404)", re.I)                  # exprès ; Google saturé ou limite à la minute : relais vers le suivant
# Pas des pannes (registre du 19 novembre 2026) : messages techniques des bibliothèques (TensorFlow, MediaPipe, transformers,
# onnxruntime, avertissements Python) et TEXTES DE L'IA recopiés au journal (avis du jury, scène reconstituée, manques par rapport à
# l'original) : ils contiennent « erreur », « refuse », « illisible »… sans que rien n'ait planté.
BRUIT = re.compile(r"^([IWE]\d{4} |\[transformers\]|\[ ?WARN|WARNING:|INFO:|To enable the following|.*warnings\.warn|.*\w+Warning:|"
                   r"\* fix torchcodec|\* use audio preloaded|Could not load this library|torchcodec is not|.*onnxruntime|.*absl::|.*InitGoogle|"
                   r"Loading weights|scène reconstituée|Jury qualité|- à \d|Manque par rapport|Points? forts?|Humoriste|Réalisateur|"
                   r"Directeur artistique|Spectateur|Ingé son :|\d{4}-\d\d-\d\d \d\d:\d\d:\d\d,\d+ \[WARNING\]|"
                   r"Tendances :|Idée \d+ :|Remarque comprise|Sujet :|Traceback \(most recent call last\)|"
                   r"During handling of the above exception)", re.I)   # (23 novembre) en-têtes d'erreur : la vraie erreur a sa ligne    # (21 novembre) recopies de textes : « cargo échoué »…


def forme(ligne):
    """La même panne, quelle que soit la vidéo : sans chiffres, liens, chemins ni textes cités."""
    t = re.sub(r"https?://\S+", "<lien>", ligne)
    t = re.sub(r"(/[\w.\-]+){2,}", "<chemin>", t)
    t = re.sub(r"«[^»]*»|\"[^\"]*\"|'[^']{6,}'", "«…»", t)
    t = re.sub(r"\d+([.,]\d+)?", "N", t)
    t = re.sub(r"\s+", " ", t).strip(" -:·")
    return t[:140]


def lire_journal(texte):
    """[(forme, exemple, étape)] des pannes d'un journal de fabrication (une fois chacune)."""
    out, etape, vues = [], "", set()
    for l in str(texte or "").splitlines():
        l = l.strip()
        m = re.match(r"^\[équipe · ([^\]]+)\]", l)
        if m: etape = m.group(1)
        if not l or BANAL.search(l) or BRUIT.match(l) or not SIGNES.search(l): continue
        if re.match(r'^(File ")|^\s*\^', l): continue                      # lignes de pile d'un Traceback : seul le message compte
        f = forme(l)
        if len(f) < 12 or f in vues: continue
        vues.add(f); out.append((f, l[:240], etape))
    return out


def ajouter(texte, quand=None, fichier=FICHIER):
    quand = quand or datetime.date.today().isoformat()
    try: R = json.load(open(fichier, encoding="utf-8"))
    except (OSError, ValueError): R = {}
    R = {f: e for f, e in R.items() if lire_journal(e.get("exemple") or f)}   # anciennes lignes qui ne sont pas des pannes : retirées
    for f, ex, et in lire_journal(texte):
        e = R.setdefault(f, {"n": 0, "premiere": quand, "derniere": quand, "exemple": ex, "etape": et, "jours": {}})
        e["n"] += 1; e["derniere"] = quand; e["exemple"] = ex; e["etape"] = et or e.get("etape", "")
        e["jours"][quand] = e["jours"].get(quand, 0) + 1
        e["jours"] = dict(sorted(e["jours"].items())[-60:])
    limite = (datetime.date.fromisoformat(quand) - datetime.timedelta(days=90)).isoformat()
    R = {f: e for f, e in R.items() if e.get("derniere", "") >= limite}  # pannes disparues depuis 3 mois : oubliées
    os.makedirs(os.path.dirname(fichier), exist_ok=True)
    json.dump(R, open(fichier, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return R


def fusionner(eux, nous, base):
    """fusion.FUSIONNES : comptes des deux fabrications additionnés (distant + nous - départ commun)."""
    def lire(b):
        try: d = json.loads(b or b"{}"); return d if isinstance(d, dict) else {}
        except ValueError: return {}
    e, n, b = lire(eux), lire(nous), lire(base)
    out = dict(e)
    for f, v in n.items():
        if f not in out:
            if f in b:                                                     # retirée de l'autre côté (panne réglée) : seuls les cas
                dn = int(v.get("n", 0)) - int(b[f].get("n", 0))            # NOUVEAUX de notre fabrication la font revenir
                if dn <= 0: continue
                v = dict(v, n=dn, jours={d: c - (b[f].get("jours") or {}).get(d, 0) for d, c in (v.get("jours") or {}).items()
                                         if c - (b[f].get("jours") or {}).get(d, 0) > 0})
            out[f] = v; continue
        v0 = b.get(f, {}); o = dict(out[f])
        o["n"] = int(o.get("n", 0)) + int(v.get("n", 0)) - int(v0.get("n", 0))
        o["derniere"] = max(o.get("derniere", ""), v.get("derniere", ""))
        j = dict(o.get("jours") or {})
        for d, c in (v.get("jours") or {}).items(): j[d] = j.get(d, 0) + c - (v0.get("jours") or {}).get(d, 0)
        o["jours"] = j; out[f] = o
    return json.dumps(out, ensure_ascii=False, indent=1).encode()


if __name__ == "__main__":
    j = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(FICHIER), "journal.txt")
    try: R = ajouter(open(j, encoding="utf-8", errors="replace").read())
    except OSError: R = {}
    print(f"Registre des pannes : {len(R)} forme(s) de panne suivie(s)")


_AVALEES = set()


def avale(e):
    """Erreur sans gravité rattrapée (audit du 17 novembre 2026, idée 21 : 51 « except Exception: pass » ne laissaient aucune trace).
    Le robot continue comme avant, mais une ligne « erreur avalée dans fichier.fonction » est écrite au journal (une seule fois par
    endroit et par type d'erreur, même dans une boucle) : le registre des pannes la compte et le site la montre si elle revient."""
    try:
        f = sys._getframe(1)
        ou = f"{os.path.basename(f.f_code.co_filename)[:-3]}.{f.f_code.co_name}"
        cle = (ou, type(e).__name__)
        if cle in _AVALEES: return
        _AVALEES.add(cle)
        print(f"  erreur avalée dans {ou} : {type(e).__name__} « {str(e)[:100]} »", flush=True)
    except Exception: return
