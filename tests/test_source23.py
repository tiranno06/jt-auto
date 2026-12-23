"""23 décembre 2026 : « règle le souci à la source » (Le pire beau-père) : bouche à l'image, mots faux, cheveux, fausses alertes."""
import os, sys, unittest
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "moteur"))
import numpy as np
import banc_fil as B, croquis as C, fil_unique as F, mots_justes as J, perso_croquis as PC, verif_finale as V


def mots(t, s0=0.0): return [{"w": w, "s": round(s0 + i * .3, 2), "e": round(s0 + i * .3 + .28, 2), "voix": "s"} for i, w in enumerate(t.split())]


class TestGestes(unittest.TestCase):
    def setUp(self): self.c = B.charger(os.path.join(B.DOSSIER, "beau_pere.npz")); self.U = F.phrases(self.c["M"])
    def _qui(self, A): return F.fil(self.c["M"], self.c["T"], self.c["lab"], self.U, self.c["E"], self.c["nb"], A)
    def test_phrase_rendue_a_celle_qui_bouge(self):
        i = next(k for k, m in enumerate(self.c["M"]) if m[2] == "Mes"); f = next(k for k, m in enumerate(self.c["M"]) if m[2].startswith("Only"))
        sans, avec = self._qui(None)[0], self._qui(self.c["A"])[0]
        self.assertNotEqual(sans[i], sans[f]); self.assertEqual(avec[i], avec[f])
    def test_interrupteur(self):
        with mock.patch.dict(os.environ, FIL_GESTES="0"): self.assertEqual(list(self._qui(self.c["A"])[0]), list(self._qui(None)[0]))
    def test_temoin_pas_fiable_ignore(self):
        Q = np.full((10, 2), .02); Q[np.arange(10), np.arange(10) % 2] = .98; A = np.full((10, 10), .1); A[np.add.outer(range(10), range(10)) % 2 == 1] = .9
        Z, accord = F._bouge(A, Q, np.ones(10)); self.assertLess(accord, .5); self.assertEqual(np.abs(Z).sum(), 0)
    def test_endroit_qui_bouge(self):
        import cv2, tempfile
        p = os.path.join(tempfile.mkdtemp(), "v.mp4"); w = cv2.VideoWriter(p, cv2.VideoWriter_fourcc(*"mp4v"), 25, (480, 270))
        fond = cv2.resize(np.random.default_rng(1).integers(0, 255, (54, 96, 3), np.uint8), (480, 270), interpolation=cv2.INTER_NEAREST)
        for i in range(100):
            x = fond.copy(); cv2.circle(x, (120 if (i // 25) % 2 == 0 else 360, 150), 6 + 8 * (i % 3), (0, 0, 0), -1); w.write(x)
        w.release(); A = F.gestes(p, [(k + .1, k + .9) for k in range(4)]); self.assertGreater(A[0, 2], .8); self.assertLess(A[0, 1], .4)


class TestMotsJustes(unittest.TestCase):
    def _ia(self, juste, louches=()):
        return lambda lignes, consigne, champ: {k: {} for k in louches} if "probleme" in champ else {k: {"texte": t} for k, t in juste.items()}
    def test_meme_faute_dans_deux_ecoutes(self):
        m = mots("Producteur de films de bouleurs."); out = J.corriger(m, [mots("Producteur de films de bouleurs.")], demander=self._ia({0: "Producteur de films de boules."}, [0]), journal=lambda *_: None)
        self.assertEqual(out[-1]["w"], "boules."); self.assertEqual([x["s"] for x in out], [x["s"] for x in m])
    def test_mot_manquant(self):
        out = J.corriger(mots("Nickel, va bosser."), [mots("Nickel, elle va bosser.")], demander=self._ia({0: "Nickel, elle va bosser."}), journal=lambda *_: None)
        self.assertEqual([x["w"] for x in out], ["Nickel,", "elle", "va", "bosser."]); self.assertTrue(all(a["e"] <= b["s"] + .021 for a, b in zip(out, out[1:])))
    def test_ia_n_invente_pas(self):
        m = mots("Tu bosses pas chez Def."); out = J.corriger(m, [], demander=self._ia({0: "Tu bosses pas chez Dorcel."}, [0]), journal=lambda *_: None); self.assertEqual(out, m)
    def test_passage_bizarre_reecoute_seul(self):
        vu = []; out = J.corriger(mots("Tu bosses pas chez Def."), [], demander=self._ia({0: "Tu bosses pas chez EDF ?"}, [0]), journal=lambda *_: None,
                                  isoler=lambda a, b: vu.append((a, b)) or "tu bosses pas chez EDF ?")
        self.assertEqual(len(vu), 1); self.assertIn("EDF", " ".join(x["w"] for x in out))
    def test_marque_ecrite_comme_elle_s_entend(self):
        out = J.corriger(mots("Je vends mon corps sur un nifan."), [], demander=self._ia({0: "Je vends mon corps sur OnlyFans."}, [0]), journal=lambda *_: None)
        self.assertEqual(out[-1]["w"], "OnlyFans.")
    def test_phrase_d_a_cote_refusee(self):
        self.assertFalse(J.accepte(["Non."], ["Voulez-vous."], ["Voulez-vous"])); self.assertTrue(J.accepte("Je prends mon corps".split(), "Je vends mon corps".split(), ["je vends mon corps"]))
        self.assertTrue(J.accepte("tu le connais douce mec".split(), "tu le connais d'où ce mec".split(), ["tu le connais d'où ce mec"]))
    def test_mot_different_deux_ecoutes(self):
        A = "Moi ! Tu peux revenir.".split(); N = "Moi ! Tu peux remis.".split()
        self.assertFalse(J.accepte(A, N, ["Moi tu peux remis"])); self.assertTrue(J.accepte(A, N, ["Moi tu peux remis", "Moi ! Tu peux remis."]))
    def test_marques(self):
        self.assertEqual(J.marque("Bah, je vends mon corps sur un nifan.", ["nifan"]), "Bah, je vends mon corps sur OnlyFans.")
        self.assertEqual(J.marque("Je suis sur Omni-Fan !", ["Omni-Fan"]), "Je suis sur OnlyFans !")
        for t, m in (("Il est teubé, lui.", "teubé"), ("Wallah, starfoullah !", "starfoullah"), ("Demande à Kylian.", "Kylian"), ("Le daron est là.", "daron"), ("T'es laitise.", "laitise"), ("Salut Mathéo.", "Mathéo"),
                     ("La puissance du chenet.", "chenet"), ("Ouais, frérot.", "frérot"), ("Elle s'appelle Tiffany.", "Tiffany"), ("Un truc de boloss.", "boloss"), ("Je sors avec Vianney.", "Vianney")): self.assertEqual(J.marque(t, [m]), t)
        for ia in ({0: "Je vends mon corps sur un nifan."}, {}):              # l'IA ne trouve pas, ou ne répond pas
            out = J.corriger(mots("Je vends mon corps sur un nifan."), [], demander=self._ia(ia), journal=lambda *_: None, dico=lambda T: {0: ["nifan"]})
            self.assertEqual([x["w"] for x in out][-2:], ["sur", "OnlyFans."]); self.assertAlmostEqual(out[-1]["e"], 2.08, 1)
    def test_mot_absent_du_dictionnaire(self):
        import orthographe
        t = ["Bah, ça va.", "Je vends mon corps sur un nifan."]; o = "\n\n".join(t).index("nifan"); regle = lambda c: {"category": {"id": c}}
        faux = lambda texte: {"matches": [{"offset": o, "length": 5, "rule": regle("TYPOS")}, {"offset": 0, "length": 3, "rule": regle("CAT_GRAMMAIRE")}]}
        with mock.patch.dict(os.environ, ORTHOGRAPHE="1"): self.assertEqual(orthographe.mots_inconnus(t, faux), {1: ["nifan"]})
        with mock.patch.dict(os.environ, ORTHOGRAPHE="0"): self.assertEqual(orthographe.mots_inconnus(t, faux), {})
        vu = []; out = J.corriger(mots(t[1]), [], demander=self._ia({0: "Je vends mon corps sur OnlyFans."}), journal=lambda *_: None, dico=lambda T: {0: ["nifan"]}, isoler=lambda a, b: vu.append(a) or "")
        self.assertEqual((len(vu), out[-1]["w"]), (1, "OnlyFans."))
    def test_isolee_pour_de_vrai(self):
        """La vraie fonction (pas un remplaçant) : l'import oublié la rendait muette sur le robot."""
        import doublage, ecoute, tempfile, wave
        p = os.path.join(tempfile.mkdtemp(), "son.wav")
        with wave.open(p, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000); w.writeframes(bytes(64000))
        with mock.patch.object(ecoute, "groq", side_effect=lambda c, **k: mots("chez EDF") if os.path.getsize(c) > 1000 else []): self.assertEqual(doublage.isolee(p, .2, 1.2), "chez EDF")
    def test_replis(self):
        m = mots("Je suis bouleurs.")
        def casse(*a): raise RuntimeError("quota")
        self.assertEqual(J.corriger(m, [mots("Je suis boules.")], demander=casse, journal=lambda *_: None), m)
        with mock.patch.dict(os.environ, MOTS_JUSTES="0"): self.assertIs(J.corriger(m, [], demander=self._ia({0: "x"}, [0])), m)


class TestNomsOublies(unittest.TestCase):
    def test_aucun_nom_inconnu(self):
        """Un import oublié ne se voit qu'au moment où la ligne tourne (et `pannes.avale` le cache) : tout le code est relu ici."""
        try: from pyflakes import checker, messages as M
        except ImportError: self.skipTest("pyflakes absent")
        import ast, glob
        faux = []
        for f in sorted(glob.glob(os.path.join(os.path.dirname(__file__), "..", "moteur", "**", "*.py"), recursive=True)):
            with open(f, encoding="utf-8") as h: arbre = ast.parse(h.read())
            faux += [f"{os.path.basename(f)}:{m.lineno} {m.message % m.message_args}" for m in checker.Checker(arbre, f).messages if isinstance(m, (M.UndefinedName, M.UndefinedLocal))]
        self.assertEqual(faux, [])


class TestCheveux(unittest.TestCase):
    def _sombre(self, st, **env):
        with mock.patch.dict(os.environ, env):
            T = PC._tenue({"genre": "h", "age": 15, "cheveux": st, "c_cheveux": (35, 30, 32)}, {"haut": "tshirt"}); im = np.full((400, 400, 3), 220, np.uint8)
            C.tete(im, (200, 220), 80, cheveux=T["cheveux"])
            for f in T["extras"]: f(im, (200, 220), 80)
        return float((im[80:170, 110:290].sum(2) < 200).mean())
    def test_herisse_n_est_plus_chauve(self): self.assertGreater(self._sombre("herisse"), .3); self.assertLess(self._sombre("herisse", CHEVEUX_PLEINS="0"), .15)
    def test_ado_garde_sa_coupe(self):
        import humain
        for st in ("haute", "afro"): self.assertEqual(humain.creer(3, genre="h", age=15, cheveux=st)["cheveux"], st)
        self.assertEqual(humain.creer(3, genre="f", age=15, cheveux="haute")["cheveux"], "afro")
    def test_les_autres(self):
        for st in ("tresses", "afro", "boucles", "haute"): self.assertGreater(self._sombre(st), .15, st)


class TestFaussesAlertes(unittest.TestCase):
    def test_transformation_du_decor_voulue(self):
        fr = [np.full((160, 90), 20 if i < 60 else 200, np.int16) for i in range(240)]; R = {"plans": [{"t0": 0}]}
        saut = lambda R: [x for x in V.technique(None, R, fr, 30.0) if "saut" in x["quoi"]]
        self.assertTrue(saut(R)); self.assertFalse(saut(dict(R, visions=[[1.8, 5.0]])))
    def test_replique_incertaine_citee(self):
        sk = {"doublage": {"fil": {"doute": .02}}, "repliques": [{"t": "Papa.", "_certitude": 60}, {"t": "Oui.", "_certitude": 60, "_auteur": True}, {"t": "Bonjour", "_certitude": 99}]}
        p, ok = F.points(sk); self.assertTrue(ok); self.assertEqual(len(p), 1); self.assertIn("Papa", p[0][0]); self.assertNotIn("Oui", p[0][0]); self.assertFalse(p[0][1])


if __name__ == "__main__": unittest.main()
