import os, json, urllib.request, urllib.error
t = os.environ.get("GITHUB_MODELS_TOKEN", "")
corps = json.dumps({"model": "openai/gpt-4.1-mini", "messages": [{"role": "user", "content": "Réponds juste : ok"}], "max_tokens": 5}).encode()
essais = [
 ("base", "https://models.github.ai/inference/chat/completions", {}),
 ("accept", "https://models.github.ai/inference/chat/completions", {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}),
 ("ua+title", "https://models.github.ai/inference/chat/completions", {"User-Agent": "petitsdramas-robot/1.0", "X-Title": "petitsdramas-robot"}),
 ("ua", "https://models.github.ai/inference/chat/completions", {"User-Agent": "petitsdramas-robot/1.0"}),
 ("azure", "https://models.inference.ai.azure.com/chat/completions", {}),
]
for nom, url, h in essais:
    hh = {"Authorization": f"Bearer {t}", "Content-Type": "application/json", **h}
    if nom == "azure": corps2 = corps.replace(b"openai/gpt-4.1-mini", b"gpt-4o-mini")
    else: corps2 = corps
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, data=corps2, headers=hh, method="POST"), timeout=60)
        print(nom, r.status, r.read()[:300])
    except urllib.error.HTTPError as e: print(nom, "HTTP", e.code, e.read()[:300])
    except Exception as e: print(nom, "ERR", e)
try:
    r = urllib.request.urlopen(urllib.request.Request("https://models.github.ai/catalog/models", headers={"Authorization": f"Bearer {t}"}), timeout=60)
    print("catalog", r.status, r.read()[:200])
except Exception as e: print("catalog ERR", e)
