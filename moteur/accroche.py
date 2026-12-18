"""Accroche d'ouverture des sons TikTok (audit du 18 décembre 2026, P1).

Constats : le titre affiché pendant les premières secondes était le NOM DE LA SCÈNE (« La salle de classe », « Le repas surprise »),
ou rien ; et le texte d'accroche posé sur l'original (« POV : tu apprends que le repas a été préparé par ta sœur »), lu par l'OCR,
n'était jamais repris alors que c'est lui qui a fait marcher la vidéo d'origine. Ici :
  - `nettoyer` remet en forme le texte lu par l'OCR (mots collés « repasa etepreparepar », accents perdus) : l'IA gratuite le
    réécrit À L'IDENTIQUE en français correct (rien d'ajouté), sinon une règle simple (« Pov: » -> « POV : ») ;
  - `choisir` donne l'accroche à afficher : celle de l'original si elle existe (en essai A/B, `essais.tirer("accroche")`), sinon
    celle de l'IA ; jamais coupée au point de ne plus rien dire (60 caractères, 3 lignes au plus dans le cadre blanc).
ACCROCHE_ORIGINALE=0 pour couper."""
import os, re

MAX = 60


def regle(t):
    """Remise en forme sans IA : « Pov:tu » -> « POV : tu », espaces doublés retirés."""
    t = re.sub(r"\s+", " ", str(t or "")).strip()
    t = re.sub(r"(?i)^\s*pov\s*:?\s*", "POV : ", t)
    return t


def nettoyer(texte):
    """Texte de l'original, propre (ou None)."""
    t = regle(texte)
    if len(re.sub(r"[^\w]", "", t)) < 6: return None
    try:
        import ecrire, reseau
        if reseau.ia_disponible():
            outil = {"name": "accroche", "description": "Le même texte, remis en français correct.",
                     "input_schema": ecrire._schema({"texte": {"type": "string"}}, ["texte"])}
            r = ecrire._appel(reseau.claude(), None, [{"role": "user", "content":
                "Ce texte a été lu sur une image (OCR) : des mots sont collés, des accents manquent. Réécris-le EXACTEMENT avec les mêmes "
                "mots, en français correct (espaces, accents, apostrophes), sans rien ajouter ni enlever, en gardant « POV : » au début "
                f"s'il y est :\n{t}"}], outil, max_tokens=300)
            n = regle((r or {}).get("texte") or "")
            # garde-fou : l'IA n'a rien inventé (presque les mêmes lettres)
            a, b = re.sub(r"[^a-z]", "", _sans_accent(t.lower())), re.sub(r"[^a-z]", "", _sans_accent(n.lower()))
            if n and abs(len(a) - len(b)) <= max(3, len(a) // 8): return n
    except Exception as e: __import__("pannes").avale(e)
    return t


def _sans_accent(t):
    import unicodedata
    return unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()


def court(t, n=MAX):
    import ecrire
    return ecrire.titre_net(t, n)


def choisir(sk):
    """Accroche à afficher (texte) et sa source (« original » / « ia »)."""
    ia = str(sk.get("titre_accroche") or "").strip()
    orig = (sk.get("doublage") or {}).get("accroche_originale") if isinstance(sk.get("doublage"), dict) else None
    if orig and os.environ.get("ACCROCHE_ORIGINALE", "1") != "0":
        try:
            import essais
            v = essais.tirer("accroche", sk, None)
            if v in (None, "original"): return court(orig), "original"
        except Exception: return court(orig), "original"
    return court(ia) if ia else "", "ia"
