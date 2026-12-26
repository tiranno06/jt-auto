"""Outils repris de buzz-insolite (choix de l'auteur du 4 décembre 2026) : GitHub Models, vidéos retirées, essai de la nuit."""
from commun import *  # noqa: F401,F403
import os, json, datetime, unittest
from unittest import mock
import reseau, retirees, essai_nuit


class TestGitHubModels(unittest.TestCase):
    def test_dans_les_ia_de_secours(self):
        with mock.patch.dict(os.environ, {"GITHUB_MODELS_TOKEN": "x", "CLAUDE_INDISPONIBLE": "1"}):
            self.assertIn("github", reseau.ordre_ia())
            self.assertIn("github", reseau.ordre_ia(images=True))
            self.assertLess(reseau.ordre_ia().index("github"), reseau.ordre_ia().index("openrouter") if "openrouter" in reseau.ordre_ia() else 99)
        with mock.patch.dict(os.environ, {"GITHUB_MODELS_TOKEN": ""}):
            self.assertNotIn("github", reseau.ordre_ia())
        self.assertTrue(reseau.FOURNISSEURS["github"]["images"])

    def test_service_ferme_saute(self):
        class R:
            status = 200; headers = {}
            def read(self): return b"OK\r\n"
        reseau.HORS_SERVICE.discard("github")
        with mock.patch.dict(os.environ, {"GITHUB_MODELS_TOKEN": "x"}), mock.patch.object(reseau.urllib.request, "urlopen", return_value=R()), \
             mock.patch.object(reseau, "_attendre", lambda f: None):
            with self.assertRaises(RuntimeError) as c: reseau._appel_openai("github", {"messages": [{"role": "user", "content": "ok"}], "max_tokens": 5})
        self.assertIn("service fermé", str(c.exception)); self.assertIn("github", reseau.HORS_SERVICE)
        reseau.HORS_SERVICE.discard("github")

    def test_quota_du_jour_reconnu(self):
        self.assertIn("byday", reseau.EPUISE)


class TestDeepSeekOVH(unittest.TestCase):
    """DeepSeek chez OVH (22 décembre 2026) : secours gratuit, donc jamais de clé, après les autres IA gratuites et avant Modal."""
    ENV = {"OVH_IA": "", "CLAUDE_INDISPONIBLE": "1", "MISTRAL_API_KEY": "x", "GROQ_API_KEY": "", "GEMINI_API_KEY": "", "GITHUB_MODELS_TOKEN": "",
           "OPENROUTER_API_KEY": "x", "IA_MODAL_PRETE": "1", "IA_MODAL": "1", "OVH_API_KEY": "secret", "DEEPSEEK_API_KEY": "secret"}

    def setUp(self):
        for d in (reseau.HORS_SERVICE, reseau.EN_PAUSE, reseau._DERNIER): d.clear(); self.addCleanup(d.clear)
        for p in (mock.patch.dict(os.environ, self.ENV), mock.patch.object(reseau, "_attendre", lambda f: None)): p.start(); self.addCleanup(p.stop)

    def _rep(self, message):
        class R:
            status = 200; headers = {}
            def read(self): return json.dumps({"choices": [{"message": message}]}).encode()
        return R()

    def _demander(self, exclure=("mistral", "openrouter")):
        return reseau.claude(exclure=exclure).messages.create(max_tokens=50, messages=[{"role": "user", "content": "ok"}])

    def test_ordre_et_interrupteur(self):
        self.assertEqual(reseau.ordre_ia(), ["mistral", "openrouter", "ovh", "modal"])
        self.assertIn("ovh", reseau.ordre_ia(images=True))                 # 26 décembre : Qwen3.8 y voit les images, sans clé
        with mock.patch.dict(os.environ, {"OVH_IMAGES": "0"}): self.assertNotIn("ovh", reseau.ordre_ia(images=True))
        os.environ["OVH_IA"] = "0"; self.assertNotIn("ovh", reseau.ordre_ia())

    def test_jamais_de_cle(self):
        with mock.patch.object(reseau.urllib.request, "urlopen", return_value=self._rep({"content": "bonjour"})) as u: r = self._demander()
        req = u.call_args[0][0]
        self.assertNotIn("authorization", [k.lower() for k in req.headers]); self.assertNotIn("secret", str(req.headers) + req.data.decode())
        self.assertEqual((r.content[0].text, r.model), ("bonjour", "ovh:DeepSeek-V4.1-Flash-1017"))
        self.assertEqual(reseau._entetes("mistral")["Authorization"], "Bearer x")     # les autres gardent leur clé

    def test_sature_ou_vide_passe_a_modal(self):
        import io, urllib.error, ia_modal
        plein = urllib.error.HTTPError("u", 429, "x", {}, io.BytesIO(b'{"message":"API rate limit exceeded"}'))
        for rep in ({"side_effect": plein}, {"return_value": self._rep({"content": ""})}):
            with mock.patch.object(reseau.urllib.request, "urlopen", **rep) as u, mock.patch.object(ia_modal, "appeler", return_value="modal"):
                self.assertEqual(self._demander(), "modal")
            self.assertEqual(u.call_count, 1); self.assertNotIn("ovh", reseau.HORS_SERVICE)
            if "side_effect" in rep: self.assertNotIn("ovh", reseau.ordre_ia()); reseau.EN_PAUSE.clear()


class TestVideosRetirees(unittest.TestCase):
    V = [{"id": str(i), "date": 1000 + i, "url": f"u{i}", "description": f"v{i}", "vues": i} for i in range(10)]

    def test_comparer(self):
        apres = [v for v in self.V if v["id"] != "5"]
        self.assertEqual([v["id"] for v in retirees.comparer(self.V, apres)], ["5"])
        self.assertEqual(retirees.comparer(self.V, self.V[1:] + [{"id": "n", "date": 2000}]), [])   # la plus vieille sort de la liste : normal
        self.assertEqual(retirees.comparer(self.V, self.V[5:]), [])          # lecture coupée : rien de déclaré
        self.assertEqual(retirees.comparer(self.V, []), [])

    def test_noter_une_seule_fois(self):
        hist = [{"fichier": "a.mp4", "url_tiktok": "u7"}]
        apres = [v for v in self.V if v["id"] != "7"]
        import tempfile
        with mock.patch.object(retirees, "NOUVELLES", os.path.join(tempfile.mkdtemp(), "retirees.json")):
            liste, nouv = retirees.noter({"videos": self.V}, apres, hist)
            self.assertEqual(len(nouv), 1); self.assertTrue(hist[0]["retiree_le"])
            liste2, nouv2 = retirees.noter({"videos": apres + [self.V[7]], "retirees": liste}, apres, hist)
            self.assertEqual(nouv2, []); self.assertEqual(len(liste2), 1)


class TestEssaiNuit(unittest.TestCase):
    def test_buffer(self):
        import publier
        pd = {"id": "pd", "name": "petitsdramas", "service": "tiktok", "isDisconnected": False, "isQueuePaused": False}
        bz = {"id": "bz", "name": "buzz.insolite", "service": "tiktok"}
        with mock.patch.dict(os.environ, {"BUFFER_API_KEY": "k"}):
            with mock.patch.object(publier, "etat_canaux", return_value=[bz, pd]):
                e, d = essai_nuit.buffer(); self.assertEqual(e, "ok"); self.assertIn("buzz.insolite", d)
            with mock.patch.object(publier, "etat_canaux", return_value=[bz, dict(pd, isDisconnected=True)]):
                self.assertEqual(essai_nuit.buffer()[0], "panne")
            with mock.patch.object(publier, "etat_canaux", return_value=[bz]):
                self.assertEqual(essai_nuit.buffer()[0], "panne")             # seul un autre compte : jamais « ok »

    def test_une_panne_ne_bloque_pas_les_autres(self):
        r = []
        essai_nuit._essai("a", lambda: 1 / 0, r); essai_nuit._essai("b", lambda: ("ok", "bien"), r)
        self.assertEqual([x["etat"] for x in r], ["panne", "ok"])

    def test_site_carte(self):
        src = open(os.path.join(os.path.dirname(__file__), "..", "moteur", "site.py"), encoding="utf-8").read()
        for k in ("rendreSante", "essai_nuit.yml", "retiree_le", "\"github\""): self.assertIn(k, src)


if __name__ == "__main__":
    unittest.main()
