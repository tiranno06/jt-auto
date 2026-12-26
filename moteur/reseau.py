"""Appels réseau robustes : réessai automatique des coupures passagères (réseau, serveur saturé, erreur 5xx, 429)."""
import socket, time, urllib.error, urllib.request

PASSAGERES = (429, 500, 502, 503, 504, 520, 522, 524, 529)

def ouvrir(req, timeout=60, essais=4, pause=2.0):
    """urllib.request.urlopen(req).read() avec réessais (pauses 2, 4, 8 s). Les autres erreurs (crédit, clé…) remontent tout de suite."""
    for k in range(essais):
        try:
            return urllib.request.urlopen(req, timeout=timeout).read()
        except urllib.error.HTTPError as e:
            if e.code not in PASSAGERES or k == essais - 1: raise
            print(f"  réseau : erreur {e.code} passagère, nouvel essai dans {pause * 2 ** k:.0f} s", flush=True)
        except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError) as e:
            if k == essais - 1: raise
            print(f"  réseau : coupure ({str(e)[:80]}), nouvel essai dans {pause * 2 ** k:.0f} s", flush=True)
        time.sleep(pause * 2 ** k)

def _anthropic():
    import anthropic
    try: return anthropic.Anthropic(max_retries=5)
    except TypeError: return anthropic.Anthropic()                         # (client simulé des tests)


# ------------------------------------------------------------------ plusieurs IA, une seule porte d'entrée
# Claude d'abord (s'il a du crédit), sinon Mistral (humour en français) et Gemini (images), clés gratuites MISTRAL_API_KEY et
# GEMINI_API_KEY (secrets GitHub). Le reste du robot ne voit qu'un client « façon Claude » : reseau.claude().messages.create(...).
import json, os, re
from types import SimpleNamespace as _NS

FOURNISSEURS = {
    "mistral": dict(cle="MISTRAL_API_KEY", url="https://api.mistral.ai/v1/chat/completions",
                    texte=("ministral-14b-2512", "ministral-8b-latest"), images=("ministral-14b-2512", "ministral-8b-latest")),
    "gemini": dict(cle="GEMINI_API_KEY", url="https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
                   texte=("gemini-flash-lite-latest", "gemini-2.5-flash-lite", "gemini-flash-latest"),
                   images=("gemini-flash-latest", "gemini-2.5-flash", "gemini-flash-lite-latest")),
    # Groq (clé gratuite GROQ_API_KEY, déjà utilisée pour Whisper) : 3e IA pour le texte, pour garder le quota de Gemini aux images
    "groq": dict(cle="GROQ_API_KEY", url="https://api.groq.com/openai/v1/chat/completions",
                 texte=("llama-3.3-70b-versatile", "openai/gpt-oss-120b", "llama-3.1-8b-instant"),
                 images=("meta-llama/llama-4-scout-17b-16e-instruct", "meta-llama/llama-4-maverick-17b-128e-instruct")),
}
# GitHub Models (idée reprise de buzz-insolite, choix de l'auteur du 4 décembre 2026) : AUCUNE clé à créer, le jeton de la tâche
# GitHub suffit (GITHUB_MODELS_TOKEN = github.token, permission « models: read ») ; voit les images ; limites par modèle et par jour.
FOURNISSEURS["github"] = dict(
    cle="GITHUB_MODELS_TOKEN", url="https://models.github.ai/inference/chat/completions",
    texte=("openai/gpt-4.1-mini", "meta/llama-3.3-70b-instruct", "openai/gpt-4o-mini", "openai/gpt-4.1-nano"),
    images=("openai/gpt-4.1-mini", "openai/gpt-4o-mini", "openai/gpt-4.1-nano"))
FOURNISSEURS["openrouter"] = dict(                                         # 4e IA gratuite (clé gratuite OPENROUTER_API_KEY) : modèles « :free »
    cle="OPENROUTER_API_KEY", url="https://openrouter.ai/api/v1/chat/completions",
    texte=(), images=())                                                    # liste lue en direct (les modèles gratuits changent souvent)
# DeepSeek hébergé par OVHcloud (demande de l'auteur du 22 décembre 2026 : « secours gratuit », ne rien payer) : appelé SANS CLÉ, c'est
# gratuit (2 demandes par minute et par modèle). AVEC une clé OVH, chaque mot est FACTURÉ : le robot n'en envoie donc JAMAIS.
# (26 décembre, accord de l'auteur : Qwen3.8 y voit les IMAGES, dernier secours des contrôles à l'image ; OVH_IMAGES=0 pour couper)
FOURNISSEURS["ovh"] = dict(
    cle=None, url="https://oai.endpoints.kepler.ai.cloud.ovh.net/v1/chat/completions",
    texte=("DeepSeek-V4.1-Flash-1017",), images=("Qwen3.8-27B",))
PREF_OPENROUTER = ("gemma-4-31b", "nemotron-3-ultra", "nemotron-3.5-super", "inkling:free", "gemma-4-26b", "inkling-small",
                   "dots-3", "xing", "flint", "nemotron-3.5-lightning", "omni")
_OR = {}


def _openrouter_libres(images=False, outils=False):
    """Modèles gratuits (« :free ») d'OpenRouter, lus une fois sur openrouter.ai/api/v1/models : les plus grands d'abord, ceux qui
    voient les images si besoin, ceux qui savent remplir un outil si on en donne un. Jamais Cohere (usage commercial interdit) ni
    les modèles de modération."""
    if "liste" not in _OR:
        try:
            d = json.loads(ouvrir(urllib.request.Request("https://openrouter.ai/api/v1/models", headers={"User-Agent": "petitsdramas-robot/1.0"}), timeout=20, essais=2))
            _OR["liste"] = [m for m in d.get("data") or [] if str(m.get("id", "")).endswith(":free")
                            and not any(x in m["id"] for x in ("cohere", "content-safety", "guard"))]
        except Exception: _OR["liste"] = []
    def rang(m):
        i = m["id"]; k = next((n for n, p in enumerate(PREF_OPENROUTER) if p in i), len(PREF_OPENROUTER))
        return (k, -int(m.get("context_length") or 0))
    L = [m for m in _OR["liste"] if (not images or "image" in ((m.get("architecture") or {}).get("input_modalities") or []))
         and (not outils or "tools" in (m.get("supported_parameters") or []))]
    return tuple(m["id"] for m in sorted(L, key=rang)[:4])
_GQ = {}


def _groq_modeles(images=False):
    """Modèles Groq disponibles aujourd'hui (lus une fois sur api.groq.com/openai/v1/models) : les modèles « vision » changent souvent
    (404 « aucun modèle disponible » le 1er novembre). Images : Llama 4 / vision ; texte : les plus gros d'abord."""
    if "liste" not in _GQ:
        try:
            cle = os.environ.get("GROQ_API_KEY", "")
            req = urllib.request.Request("https://api.groq.com/openai/v1/models", headers={"Authorization": f"Bearer {cle}", "User-Agent": "petitsdramas-robot/1.0"})
            _GQ["liste"] = [m.get("id", "") for m in json.loads(ouvrir(req, timeout=20, essais=2)).get("data") or [] if m.get("active", True)] if cle else []
        except Exception: _GQ["liste"] = []
    ids = [i for i in _GQ["liste"] if not re.search(r"whisper|guard|tts|orpheus|playai|distil", i)]
    if images: return tuple(i for i in ids if re.search(r"llama-4|vision|scout|maverick", i))[:3]
    return tuple(sorted(ids, key=lambda i: -int((re.search(r"(\d+)b", i) or [0, 0])[1] if re.search(r"(\d+)b", i) else 0)))[:3]


_GM = {}


def gemini_disponibles(voulus):
    """Garde, dans l'ordre voulu, les modèles Gemini qui existent encore (liste lue une fois sur l'API de Google) : le 20 novembre,
    « gemini-2.5-flash » répondait 404 à chaque appel (retiré) et faisait perdre un essai à chaque demande. Si la liste ne se lit
    pas, on garde tout ; si aucun voulu n'existe, les « flash » du moment (les plus récents d'abord)."""
    if "liste" not in _GM:
        try:
            cle = os.environ.get("GEMINI_API_KEY", "")
            req = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models?pageSize=200", headers={"x-goog-api-key": cle})
            _GM["liste"] = [str(m.get("name", "")).replace("models/", "") for m in json.loads(ouvrir(req, timeout=20, essais=2)).get("models") or []
                            if "generateContent" in (m.get("supportedGenerationMethods") or [])] if cle else []
        except Exception: _GM["liste"] = []
    L = [m for m in _GM["liste"] if m not in GEMINI_MORTS]
    if not _GM["liste"]: return tuple(m for m in voulus if m not in GEMINI_MORTS) or tuple(voulus)
    ok = tuple(m for m in voulus if m in L)
    flash = sorted((m for m in L if re.fullmatch(r"gemini-[\d.]+-flash(-lite)?|gemini-flash(-lite)?-latest", m)), reverse=True)
    # (audit du 23 novembre : avec 2 modèles morts, il n'en restait que 2, tous deux « surchargés » (503) : d'autres « flash » encore
    # en service chez Google passent après les voulus, chacun a son propre quota et sa propre charge)
    autres = tuple(m for m in flash if m not in ok)[:3]
    return (ok + autres) if ok else (autres or tuple(voulus))


GEMINI_MORTS = set()                                                       # modèles qui répondent 404
MORTS_FICHIER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "episodes", "gemini_morts.json")
MORTS_JOURS = 7


def _morts_lus():
    """Modèles morts notés ces 7 derniers jours (registre des pannes du 23 novembre : la mémoire ne durait qu'une fabrication, chaque
    machine — réserve de sons, fabrication, contrôle — rappelait « gemini-2.5-flash » et « -lite » et perdait un essai)."""
    import datetime
    try: d = json.load(open(MORTS_FICHIER, encoding="utf-8"))
    except (OSError, ValueError): return {}
    if not isinstance(d, dict): return {}
    lim = (datetime.date.today() - datetime.timedelta(days=MORTS_JOURS)).isoformat()
    return {m: j for m, j in d.items() if str(j) >= lim}


GEMINI_MORTS.update(_morts_lus())


def gemini_mort(modele, err):
    """Registre des pannes du 21 novembre : « gemini-2.5-flash » est encore dans la liste de Google mais répond 404 à chaque appel
    (9 fois en 2 jours, une écoute ratée à chaque fois). Un modèle qui répond 404 n'est plus appelé pendant 7 jours
    (episodes/gemini_morts.json, gardé avec l'historique ; un modèle revenu est réessayé ensuite)."""
    if "404" in str(err or "") and modele not in GEMINI_MORTS:
        GEMINI_MORTS.add(modele); print(f"  Gemini : {modele} n'existe plus (404), plus appelé pendant {MORTS_JOURS} jours", flush=True)
        try:
            import datetime
            d = _morts_lus(); d[modele] = datetime.date.today().isoformat()
            json.dump(d, open(MORTS_FICHIER, "w", encoding="utf-8"), indent=1, sort_keys=True)
        except OSError: pass


EPUISE = (" 401", " 403", "quota", "exhausted", "billing", "per day", "(tpd)", "(rpd)", "byday")   # fournisseur à court pour la journée


def gemini_jour_epuise(txt):
    """Le message d'erreur de Gemini dit-il que le quota DU JOUR est épuisé (pas seulement la limite à la minute) ? Google écrit
    « You exceeded your current quota » dans les deux cas ; seul l'identifiant du quota (…PerDay…) ou une clé refusée tranche."""
    t = str(txt or "").lower().replace(" ", "")
    if "perminute" in t and "perday" not in t: return False
    return "perday" in t or "billing" in t or " 401" in str(txt) or " 403" in str(txt) or "api_key_invalid" in t
HORS_SERVICE = set()                                                       # fournisseurs épuisés pendant cette fabrication
QUOTA = {}                                                                 # ce qu'il reste chez chaque IA gratuite (en-têtes des réponses)


def _noter_quota(fourn, h):
    """Groq donne les demandes restantes du jour, Mistral les jetons restants du mois (en-têtes x-ratelimit-*) ; Gemini ne dit rien."""
    try:
        q = {}
        for cle, nom in (("x-ratelimit-remaining-requests", "reste_jour"), ("x-ratelimit-limit-requests", "limite_jour"),
                         ("x-ratelimit-remaining-tokens-month", "jetons_mois"), ("x-ratelimit-limit-tokens-month", "limite_jetons_mois")):
            v = h.get(cle) if h is not None else None
            if v not in (None, ""): q[nom] = int(float(v))
        if q: QUOTA[fourn] = dict(QUOTA.get(fourn, {}), **q)
    except Exception as _e: __import__("pannes").avale(_e)
UTILISES = {}                                                              # nombre d'appels réussis par fournisseur (fiche de la vidéo)


def _libre(sch):
    """Gemini refuse les objets sans propriétés : on les demande en texte JSON (relu ensuite)."""
    if not isinstance(sch, dict): return sch
    if sch.get("type") == "object" and not sch.get("properties"): return {"type": "string", "description": "objet JSON écrit en texte"}
    out = {k: v for k, v in sch.items() if k not in ("additionalProperties",)}
    if "properties" in out: out["properties"] = {k: _libre(v) for k, v in out["properties"].items()}
    if "items" in out: out["items"] = _libre(out["items"])
    return out


def _relire(v, sch):
    """Remet en objets les champs « objet libre » renvoyés en texte JSON."""
    if not isinstance(sch, dict): return v
    if sch.get("type") == "object" and not sch.get("properties") and isinstance(v, str):
        try: return json.loads(v)
        except ValueError: return {}
    if isinstance(v, dict) and sch.get("properties"): return {k: _relire(x, sch["properties"].get(k, {})) for k, x in v.items()}
    if isinstance(v, list) and sch.get("items"): return [_relire(x, sch["items"]) for x in v]
    return v


def _messages_openai(kw, fourn):
    out = []
    sysm = kw.get("system")
    if sysm: out.append({"role": "system", "content": sysm if isinstance(sysm, str) else "\n".join(b.get("text", "") for b in sysm if isinstance(b, dict))})
    images = False
    for m in kw.get("messages") or []:
        c = m.get("content")
        if isinstance(c, str): out.append({"role": m["role"], "content": c}); continue
        parts = []
        for b in c or []:
            t = b.get("type") if isinstance(b, dict) else None
            if t == "text": parts.append({"type": "text", "text": b.get("text", "")})
            elif t == "image":
                src = b.get("source") or {}; url = f"data:{src.get('media_type', 'image/jpeg')};base64,{src.get('data', '')}"; images = True
                parts.append({"type": "image_url", "image_url": url if fourn == "mistral" else {"url": url}})
            elif t == "tool_result": parts.append({"type": "text", "text": str(b.get("content", ""))})
        if m["role"] == "assistant": out.append({"role": "assistant", "content": " ".join(p.get("text", "") for p in parts if p["type"] == "text") or "…"})
        else: out.append({"role": m["role"], "content": parts or "…"})
    return out, images


def utilisable(fourn):
    """Clé présente ; OVH (DeepSeek) n'en a pas besoin : toujours prêt, OVH_IA=0 le coupe."""
    if fourn == "ovh": return os.environ.get("OVH_IA", "1") != "0"
    return bool(os.environ.get(FOURNISSEURS[fourn]["cle"]))


def _entetes(fourn):
    """En-têtes d'un appel. JAMAIS de clé pour OVH (gratuit sans clé, facturé avec)."""
    h = {"Content-Type": "application/json", "User-Agent": "petitsdramas-robot/1.0", "X-Title": "petitsdramas-robot"}   # Groq refuse les appels sans nom (403)
    if FOURNISSEURS[fourn]["cle"]: h["Authorization"] = f"Bearer {os.environ.get(FOURNISSEURS[fourn]['cle'], '')}"
    return h


def _appel_openai(fourn, kw):
    F = FOURNISSEURS[fourn]
    msgs, images = _messages_openai(kw, fourn)
    outils = [t for t in (kw.get("tools") or []) if isinstance(t, dict) and "input_schema" in t]   # la recherche web côté serveur est propre à Claude
    corps = {"messages": msgs, "max_tokens": min(int(kw.get("max_tokens") or 4000), 8000), "temperature": 0.8}
    if fourn == "ovh": corps["max_tokens"] = 8000                          # DeepSeek réfléchit avant d'écrire : il lui faut de la place
    if fourn == "ovh" and images: corps["reasoning_effort"] = "none"        # sans clé, OVH coupe à 500 jetons : la réflexion les mangeait tous
    if outils:
        corps["tools"] = [{"type": "function", "function": {"name": t["name"], "description": t.get("description", "")[:1000],
                                                           "parameters": _libre(t["input_schema"]) if fourn == "gemini" else t["input_schema"]}} for t in outils]
        tc = kw.get("tool_choice") or {}
        corps["tool_choice"] = ("any" if fourn == "mistral" else "required") if (tc.get("type") in ("tool", "any") or len(outils) == 1) else "auto"
    derniere = None
    modeles = _openrouter_libres(images, bool(outils)) if fourn == "openrouter" else F["images" if images else "texte"]
    if fourn == "groq": modeles = tuple(dict.fromkeys(tuple(modeles) + _groq_modeles(images)))   # + les modèles du moment (ils changent)
    if fourn == "gemini": modeles = gemini_disponibles(modeles)              # modèles retirés par Google sautés (audit du 20 novembre)
    for modele in modeles:
        corps["model"] = modele; d = None
        for essai in range(4):
            _attendre(fourn)
            req = urllib.request.Request(F["url"], data=json.dumps(corps).encode(), method="POST", headers=_entetes(fourn))
            try:
                rep_ = urllib.request.urlopen(req, timeout=240); brut_ = rep_.read()
                try: d = json.loads(brut_)
                except ValueError:                                          # réponse vide ou pas en JSON
                    if brut_.strip() in (b"OK", b""):                       # GitHub Models fermé pour ce compte (4 décembre 2026 : toutes ses
                        HORS_SERVICE.add(fourn)                             # adresses répondent juste « OK ») : sauté pour la fabrication,
                        raise RuntimeError(f"{fourn} : service fermé pour ce compte (réponse « {brut_.strip().decode(errors='ignore')} »)")   # retenté à la suivante
                    derniere = f"réponse illisible ({getattr(rep_, 'status', '?')}, {brut_[:200]!r})"
                    d = "suivant"; break                                    # on passe au modèle suivant
                _noter_quota(fourn, getattr(rep_, "headers", None)); break
            except urllib.error.HTTPError as e:
                corps_err = e.read()[:3000].decode("utf-8", "ignore"); bas = corps_err.lower()
                derniere = f"{e.code} : {corps_err[:300]}"                 # (le texte dit si c'est un quota épuisé : fournisseur sauté ensuite)
                q_ids = sorted(set(re.findall(r'quotaid"\s*:\s*"([^"]+)', bas)))
                if q_ids: derniere += " [" + ", ".join(q_ids)[:200] + "]"  # (…PerDay… ou …PerMinute… : gemini_jour_epuise tranche)
                if e.code == 400 and corps.get("tools") and ("tool_use_failed" in bas or "failed to parse tool" in bas):
                    corps.pop("tools", None); corps.pop("tool_choice", None)    # Groq : JSON de l'outil mal formé -> réponse en texte
                    corps["messages"] = corps["messages"] + [{"role": "user", "content": "Réponds UNIQUEMENT par un objet JSON valide qui respecte ce schéma : "
                                                              + json.dumps(outils[0]["input_schema"], ensure_ascii=False)[:5000]}]
                    continue                                                    # (ecrire._appel lit le JSON dans le texte)
                if e.code in (404, 400) and "model" in bas:                 # modèle inconnu : le suivant
                    if fourn == "gemini" and e.code == 404: gemini_mort(modele, "404")
                    d = "suivant"; break
                if e.code == 400 and outils and "tool" in bas and "tool_choice" in corps: corps.pop("tool_choice", None); continue
                if e.code == 429 and fourn == "ovh":                        # OVH gratuit saturé : on n'attend pas, l'IA suivante prend le relais
                    EN_PAUSE[fourn] = time.time() + 300
                    raise RuntimeError(f"{fourn} limite 429 : {corps_err}")
                if e.code == 429 and str(getattr(e, "headers", None) and e.headers.get("x-ratelimit-limit-req-minute")) == "0":
                    d = "suivant"; break                                                # modèle fermé à l'offre gratuite (0 / minute) : le suivant
                if e.code == 403 and "tier" in bas: d = "suivant"; break                  # modèle réservé aux offres payantes : le suivant
                if e.code == 429 and fourn == "gemini":                    # Gemini gratuit : chaque modèle a SON quota (registre des pannes,
                    if "perminute" in bas.replace(" ", "") and essai < 2:  # 11 novembre : « quota dépassé » sur le 1er modèle = Gemini coupé)
                        m_ = re.search(r'retrydelay"\s*:\s*"(\d+)', bas)    # limite à la minute : on attend ce qu'il demande (60 s au plus)
                        time.sleep(min(60.0, float(m_.group(1)) + 1 if m_ else 20.0)); continue
                    if modele != modeles[-1]: d = "suivant"; break          # quota du jour de CE modèle : le modèle suivant a le sien
                if e.code == 429 and any(m in bas for m in ("per day", "(tpd)", "(rpd)", "byday")) and modele != modeles[-1]:
                    d = "suivant"; break                                    # quota du jour de CE modèle (Groq, GitHub) : le suivant a le sien
                if e.code == 429 and not any(m in bas for m in ("quota", "exhausted", "billing", "per day", "(tpd)", "(rpd)", "byday")):
                    if modele != modeles[-1]: d = "suivant"; break                     # limite à la minute : d'abord le modèle suivant
                    if essai < 2:                                                       # trop de demandes à la minute : on patiente
                        try: att = float(e.headers.get("Retry-After") or 0)
                        except (TypeError, ValueError, AttributeError): att = 0
                        time.sleep(min(30.0, att or 8.0 * (essai + 1))); continue
                    EN_PAUSE[fourn] = time.time() + 60                                  # limite du compte : une minute sans lui
                    raise RuntimeError(f"{fourn} limite 429 : {corps_err}")
                if e.code in (500, 502, 503, 504) and essai < 2: time.sleep(3.0 * (essai + 1)); continue   # serveur saturé un instant
                if e.code in (500, 502, 503, 504): d = "suivant"; break                  # toujours saturé : modèle suivant
                raise RuntimeError(f"{fourn} {e.code} : {corps_err}")
            except (TimeoutError, OSError) as e:                       # réponse trop lente (« The read operation timed out », gros envoi
                derniere = e                                            # d'images) : un 2e essai, puis le modèle suivant (plus léger)
                if essai < 1 and fourn != "ovh": continue
                d = "suivant"; break
        if d == "suivant" or d is None: continue
        msg = (d.get("choices") or [{}])[0].get("message") or {}
        if fourn == "ovh" and images and (d.get("choices") or [{}])[0].get("finish_reason") == "length": derniere = "réponse coupée"; continue   # jamais une moitié de réponse
        blocs = []
        if msg.get("content"):
            txt = msg["content"] if isinstance(msg["content"], str) else " ".join(x.get("text", "") for x in msg["content"] if isinstance(x, dict))
            if txt.strip(): blocs.append(_NS(type="text", text=txt))
        for tc_ in msg.get("tool_calls") or []:
            f = tc_.get("function") or {}; nom = f.get("name", "")
            try: args = json.loads(f.get("arguments") or "{}") if isinstance(f.get("arguments"), str) else (f.get("arguments") or {})
            except ValueError: args = {}
            sch = next((t["input_schema"] for t in outils if t["name"] == nom), {})
            blocs.append(_NS(type="tool_use", name=nom, input=_relire(args, sch), id=tc_.get("id", "")))
        if fourn == "ovh" and not blocs: derniere = "réponse vide"; continue   # tout le texte est parti dans la réflexion : IA suivante
        u = d.get("usage") or {}
        UTILISES[fourn] = UTILISES.get(fourn, 0) + 1
        return _NS(content=blocs, stop_reason="max_tokens" if (d.get("choices") or [{}])[0].get("finish_reason") == "length" else "end_turn",
                   usage=_NS(input_tokens=u.get("prompt_tokens", 0), output_tokens=u.get("completion_tokens", 0), cache_read_input_tokens=0,
                             cache_creation_input_tokens=0, server_tool_use=None), model=f"{fourn}:{modele}", gratuit=True)
    raise RuntimeError(f"{fourn} : aucun modèle disponible ({derniere})")


_DERNIER = {}
EN_PAUSE = {}                                                               # fournisseur limité à la minute : sauté jusqu'à cette heure
PAUSE_MIN = {"mistral": 2.1, "gemini": 0.5, "groq": 2.1, "openrouter": 3.1, "github": 4.1, "ovh": 31.0}   # GitHub Models gratuit : 10-15 / min   # OpenRouter gratuit : 20 / min                   # Mistral gratuit : ministral-14b = 30 demandes / minute ; Groq 30 / min


def _attendre(fourn):
    t = time.time() - _DERNIER.get(fourn, 0)
    if t < PAUSE_MIN.get(fourn, 0): time.sleep(PAUSE_MIN[fourn] - t)
    _DERNIER[fourn] = time.time()


def ordre_ia(images=False, raisonner=False):
    """Ordre de passage : Claude (s'il a du crédit), puis les IA gratuites. Images : Gemini d'abord (il voit le mieux), puis Mistral et
    Groq. Texte : Mistral, Groq, et Gemini en dernier (son quota du jour est gardé pour les images). Logique d'un dialogue
    (raisonner) : Groq (gros modèle), Gemini, Mistral."""
    o = [] if os.environ.get("CLAUDE_INDISPONIBLE") == "1" else ["claude"]
    autres = ["gemini", "mistral", "groq"] if images else (["groq", "gemini", "mistral"] if raisonner else ["mistral", "groq", "gemini"])
    autres += ["github", "openrouter"]                                     # GitHub Models (sans clé) puis OpenRouter, quand les trois autres sont à court
    if not images or os.environ.get("OVH_IMAGES", "1") != "0": autres.append("ovh")                                    # DeepSeek chez OVH (gratuit, sans clé) : dernier avant Modal (payant)
    o += [f for f in autres if utilisable(f) and f not in HORS_SERVICE]
    if os.environ.get("IA_MODAL_PRETE") == "1" and os.environ.get("IA_MODAL", "1") != "0": o.append("modal")   # notre IA sur Modal : tout dernier recours
    return [f for f in o if f not in HORS_SERVICE and EN_PAUSE.get(f, 0) <= time.time()] or [f for f in o if f not in HORS_SERVICE]


def ia_disponible():
    return bool(ordre_ia())


class _Messages:
    def __init__(self, raisonner=False, exclure=()):
        self._client = None; self.raisonner = raisonner; self.exclure = set(exclure or ()); self.dernier = None   # une seule connexion Claude par client

    def create(self, **kw):
        images = any(isinstance(b, dict) and b.get("type") == "image" for m in kw.get("messages") or [] if isinstance(m.get("content"), list) for b in m["content"])
        erreurs = []
        for f in [f for f in ordre_ia(images, self.raisonner) if f not in self.exclure]:
            try:
                if f == "claude":
                    if self._client is None: self._client = _anthropic()
                    r = self._client.messages.create(**kw); UTILISES["claude"] = UTILISES.get("claude", 0) + 1; self.dernier = f; return r
                kw2 = {k: v for k, v in kw.items() if k != "tools"}; kw2["tools"] = [t for t in (kw.get("tools") or []) if "input_schema" in t]
                if kw.get("tools") and not kw2["tools"]: raise RuntimeError("seulement un outil web (propre à Claude)")
                r = (__import__("ia_modal").appeler(kw2) if f == "modal" else _appel_openai(f, kw2)); self.dernier = f; return r
            except Exception as e:
                import secours
                txt = str(e).lower()
                if f == "claude" and not secours.claude_indisponible(e): raise         # erreur de Claude qui n'est pas un manque de crédit
                if f == "gemini" and not gemini_jour_epuise(txt):           # Gemini : « You exceeded your current quota » est AUSSI le texte de
                    EN_PAUSE[f] = time.time() + 60                          # la limite À LA MINUTE (audit du 24 novembre : Gemini coupé pour toute
                elif any(m in txt for m in EPUISE) or f == "modal": HORS_SERVICE.add(f)   # la fabrication -> fidélité, expressions… sautées)
                erreurs.append(f"{f} : {str(e)[:120]}")
                print(f"  IA {f} indisponible ({str(e)[:120]}) : on passe à la suivante", flush=True)
        raise RuntimeError("credit balance : aucune IA disponible (" + " | ".join(erreurs) + ")")


class _IA:
    def __init__(self, raisonner=False, exclure=()): self.messages = _Messages(raisonner, exclure)


def claude(raisonner=False, exclure=()):
    """Client « façon Claude » : Claude si possible, sinon Mistral puis Gemini (bascule automatique, quotas épuisés évités).
    raisonner=True : Groq puis Gemini avant Mistral, pour les tâches de logique (qui dit quoi dans un dialogue)."""
    return _IA(raisonner, exclure)   # exclure : fournisseurs à ne pas utiliser (2e avis indépendant d'une autre IA)


# ------------------------------------------------------------------ mode économique (réglage du site)
def mode_eco():
    """Réglage « Mode économique » : on garde les outils payants (Claude, ElevenLabs, décors IA) mais on dépense moins.
    Claude Sonnet au lieu d'Opus, petites étapes sur le modèle économique, 1 premier jet au lieu de 3, 2 réécritures et 2 sujets
    au plus, pas de public test ni de recherche des tendances, pas de nouvelles ambiances sonores ElevenLabs (celles déjà faites
    restent utilisées). À appeler avant d'importer ecrire. Renvoie True si le mode est actif."""
    import os
    if (os.environ.get("MODE_ECO") or "0") != "1": return False
    os.environ.update(MODELE_CLAUDE="claude-sonnet-5-5", ETAPES_ECO="1", VERSIONS="1", PUBLIC_TEST="0", TENDANCES="0", AMBIANCES_ELEVEN="0")
    for cle, plafond in (("MAX_REECRITURES", 2), ("SUJETS_MAX", 2)):
        try: v = int(os.environ.get(cle) or plafond)
        except ValueError: v = plafond
        os.environ[cle] = str(min(v, plafond))
    print("Mode économique : Claude Sonnet, 1 premier jet, 2 réécritures au plus, sans public test ni tendances.", flush=True)
    return True


# ------------------------------------------------------------------ crédits vérifiés au départ
def verifier_credits():
    """Vérifie au lancement si Claude et ElevenLabs répondent et ont du crédit (appel minuscule, coût négligeable).
    Pose CLAUDE_INDISPONIBLE=1 et/ou ELEVENLABS=0 dans l'environnement : le robot part directement sur les outils gratuits.
    Vérifie aussi Mistral et Gemini (remplaçants gratuits). Renvoie {"claude": "ok"|"secours"|"absent", "mistral"/"gemini":
    "ok"|"epuise"|"cle"|"limite"|"erreur"|"absent", "ia": "ok"|"aucune", "elevenlabs": "ok"|"epuise"|"absent"}."""
    import json, os
    etat = {}
    if not os.environ.get("ANTHROPIC_API_KEY"): etat["claude"] = "absent"
    else:
        try:
            _anthropic().messages.create(model="claude-haiku-5-5", max_tokens=1, messages=[{"role": "user", "content": "ok"}]); etat["claude"] = "ok"
        except Exception as e:
            import secours
            etat["claude"] = "secours" if secours.claude_indisponible(e) else "ok"   # erreur passagère : on tentera quand même
    if etat["claude"] != "ok": os.environ["CLAUDE_INDISPONIBLE"] = "1"
    for f, F in FOURNISSEURS.items():                                      # remplaçants gratuits : un appel minuscule chacun
        if f == "ovh": continue                                            # DeepSeek chez OVH : 2 demandes par minute, gardées pour la fabrication
        if not utilisable(f): etat[f] = "absent"; continue
        try:
            _appel_openai(f, {"messages": [{"role": "user", "content": "Réponds juste : ok"}], "max_tokens": 5}); etat[f] = "ok"
        except Exception as e:
            t = str(e).lower(); etat[f] = ("ferme" if "service fermé" in t else "epuise" if any(m in t for m in ("quota", "exhausted", "billing", "per day", "(tpd)", "(rpd)")) else "cle" if (" 401" in t or " 403" in t)
                                         else "limite" if "limite 429" in t else "erreur")
            if f == "gemini" and etat[f] == "epuise" and not gemini_jour_epuise(t): etat[f] = "limite"   # limite à la minute : pas épuisé
            if etat[f] in ("epuise", "cle"): HORS_SERVICE.add(f)                    # erreur passagère : on retentera pendant la fabrication
            print(f"  {f} : {str(e)[:160]}", flush=True)
    if os.environ.get("MODAL_TOKEN_ID") and os.environ.get("IA_MODAL", "1") != "0":   # notre IA de secours est-elle déployée sur Modal ?
        try:
            import modal
            modal.Cls.from_name("jt-ia", "IA").hydrate(); os.environ["IA_MODAL_PRETE"] = "1"; etat["modal_ia"] = "ok"
        except Exception as e: etat["modal_ia"] = "absent"; print(f"  IA de secours sur Modal non déployée ({str(e)[:100]})", flush=True)
    UTILISES.clear()
    etat["ia"] = "ok" if [f for f in ordre_ia() if f != "ovh"] else "aucune"   # (petit secours : ne cache pas une panne de toutes les autres)
    if QUOTA: etat["quota"] = {k: dict(v) for k, v in QUOTA.items()}
    cle = os.environ.get("ELEVENLABS_API_KEY")
    if not cle: etat["elevenlabs"] = "absent"
    else:
        try:
            d = json.loads(ouvrir(urllib.request.Request("https://api.elevenlabs.io/v1/user/subscription", headers={"xi-api-key": cle}), timeout=30))
            reste = int(d.get("character_limit", 0)) - int(d.get("character_count", 0))
            etat["elevenlabs"] = "ok" if reste > 300 else "epuise"
            if etat["elevenlabs"] == "epuise": os.environ["ELEVENLABS"] = "0"
        except Exception as e:
            etat["elevenlabs"] = "ok"                                      # lecture du solde impossible : on tentera quand même
    print(f"Crédits au départ : Claude {etat['claude']}, Mistral {etat['mistral']}, Gemini {etat['gemini']}, Groq {etat.get('groq')}, GitHub Models {etat.get('github')}, OpenRouter {etat.get('openrouter')}, IA Modal {etat.get('modal_ia', 'absent')}, ElevenLabs {etat['elevenlabs']}"
          f" — IA utilisée : {(ordre_ia() or ['aucune (sketchs de secours)'])[0]}", flush=True)
    return etat
