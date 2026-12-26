"""26 décembre 2026 : trois outils gratuits sans clé (Nemotron, Cohere Transcribe Nano, Qwen3.8 chez OVH)."""
import commun  # noqa: F401
import io, json, os, subprocess, unittest
from unittest import mock
import numpy as np
import banc_fil as B, ecoute_libre as L, fil_unique as F, mots_justes as MJ, reseau


class TestNemotron(unittest.TestCase):
    def test_jamais_moins_bien_avec_lui(self):
        gagne = 0
        for f in sorted(os.listdir(B.DOSSIER)):
            c = B.charger(os.path.join(B.DOSSIER, f))
            if c["V"] is None: continue
            U = F.phrases(c["M"]); r = []
            for V in (None, c["V"]):
                out, _i = F.fil(c["M"], c["T"], c["lab"], U, c["E"], c["nb"], c["A"], V)
                r.append(B.score(c["M"], c["vrai"], out or [m[3] for m in c["M"]], c["groupes"]))
            self.assertGreaterEqual(r[1], r[0] - 0.005, f); gagne += r[1] - r[0]
        self.assertGreater(gagne, 0.05)

    def test_ecarte_quand_il_se_trompe(self):
        Q = np.tile([[0.98, 0.02], [0.02, 0.98]], (6, 1)); du = np.ones(12); V = np.zeros((12, 8))
        V[::2, 0] = 1; V[1::2, 1] = 1
        Z, a = F._entendu(V, Q, du); self.assertGreater(a, 0.95); self.assertGreater(Z[0, 0], Z[0, 1])
        V[:] = 0; V[:, 0] = 1                                              # une seule voix entendue partout : rien à en tirer
        Z, a = F._entendu(V, Q, du); self.assertFalse(Z.any()); self.assertLess(a, F.VOIX_SURE)


class TestProgrammeAPart(unittest.TestCase):
    def setUp(self): L._PANNE.clear(); L._FAIT.clear()
    tearDown = setUp

    def test_interrupteur_et_panne(self):
        s = np.ones(32000, np.float32)
        with mock.patch.object(L.subprocess, "run") as run:
            self.assertIsNone(L.voix(s)); self.assertEqual(L.mots(s, 16000), []); run.assert_not_called()   # coupés par tests/commun.py
        with mock.patch.dict(os.environ, {"NEMOTRON": "1"}), mock.patch.object(L, "installer", return_value="/x"), \
             mock.patch.object(L.subprocess, "run", side_effect=subprocess.TimeoutExpired("x", 1)) as run:
            self.assertIsNone(L.voix(s)); self.assertIsNone(L.voix(s)); self.assertEqual(run.call_count, 1)   # en panne : pas réessayé

    def test_version_figee_et_fichiers_surs(self):
        for depot, version in L.MODELES.values(): self.assertRegex(version, r"^[0-9a-f]{40}$")
        self.assertFalse([f for f in L.FICHIERS if f.endswith((".py", ".bin", ".pt", ".nemo", ".pkl"))])
        src = open(L.__file__, encoding="utf-8").read(); self.assertNotIn("trust_remote_code", src); self.assertIn("use_kernels=False", src)

    def test_fiable(self):
        M = lambda t: [{"w": w} for w in t.split()]
        self.assertTrue(L.fiable(M("je suis là ce soir"), M("Je suis là, ce soir.")))
        self.assertFalse(L.fiable(M("merci beaucoup"), M("je suis là ce soir avec toi")))


class TestTemoinMots(unittest.TestCase):
    def _mots(self, t): return [{"w": w, "s": i * 0.3, "e": i * 0.3 + 0.25} for i, w in enumerate(t.split())]

    def test_ne_cree_pas_de_doute_mais_aide_a_corriger(self):
        a, b, c = self._mots("Je vais remis demain."), self._mots("Je vais revenir demain."), self._mots("Je vais revenir demain.")
        def ia(lignes, consigne, champ): return {} if "probleme" in champ else {0: {"texte": "Je vais revenir demain."}}
        with mock.patch.dict(os.environ, {"MOTS_JUSTES": "1"}):
            self.assertEqual([m["w"] for m in MJ.corriger(a, [a], journal=lambda t: None, demander=ia, temoins=[c])][2], "remis")
            self.assertEqual([m["w"] for m in MJ.corriger(a, [b], journal=lambda t: None, demander=ia, temoins=[c])][2], "revenir")


class TestOvhImages(unittest.TestCase):
    def test_image_sans_cle(self):
        class R(io.BytesIO): status, headers = 200, {}
        reseau._DERNIER.clear()
        with mock.patch.object(reseau.urllib.request, "urlopen", return_value=R(json.dumps({"choices": [{"message": {"content": "un salon"}}]}).encode())) as u:
            r = reseau._appel_openai("ovh", {"messages": [{"role": "user", "content": [{"type": "image", "source": {"media_type": "image/jpeg", "data": "QQ=="}}]}]})
        q = u.call_args[0][0]; self.assertEqual((r.content[0].text, r.model), ("un salon", "ovh:Qwen3.8-27B")); self.assertNotIn("Authorization", q.headers)
        self.assertEqual(json.loads(q.data)["reasoning_effort"], "none")

    def test_reponse_coupee_refusee(self):
        class R(io.BytesIO): status, headers = 200, {}
        d = {"choices": [{"finish_reason": "length", "message": {"content": '{"problemes": [{"t": 1'}}]}; reseau._DERNIER.clear()
        with mock.patch.object(reseau.urllib.request, "urlopen", return_value=R(json.dumps(d).encode())), self.assertRaises(RuntimeError):
            reseau._appel_openai("ovh", {"messages": [{"role": "user", "content": [{"type": "image", "source": {"data": "QQ=="}}]}]})


if __name__ == "__main__": unittest.main()
