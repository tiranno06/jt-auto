"""« Qui parle » : une seule méthode, plans de caméra + voix + contrôles précédents (22 décembre 2026)."""
import os, sys, unittest, unittest.mock
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "moteur"))
import tests.commun  # noqa: F401
MOTEUR = os.path.join(os.path.dirname(__file__), "..", "moteur")
# score exigé sur chaque vidéo du banc (score du 22 décembre moins 2 points) : une amélioration qui en casse une autre se voit
EXIGE = {"amis_tensions": .97, "argent_mort": .94, "boulangerie": .95, "canicule": .74, "couple_voiture": .98, "dispute_voiture": .97, "election": .97,
         "fils_harceleur": .95, "genealogie": .85, "noel_ivre": .97, "petit_frere": .95, "pire_date": .96, "prix_ami": .94, "vengeance": .75, "virement_banque": .96}


class TestBancFil(unittest.TestCase):
    def test_banc(self):
        import banc_fil
        R = banc_fil.tout()
        self.assertEqual(set(R), set(EXIGE))
        for v, m in EXIGE.items(): self.assertGreaterEqual(R[v][1], m, v)
        self.assertGreaterEqual(np.mean([b for _, b in R.values()]), .94)

    def test_nombre_de_personnages(self):
        import banc_fil, fil_unique as F
        for v, k in {"fils_harceleur": 2, "amis_tensions": 3, "election": 4, "argent_mort": 2, "petit_frere": 2}.items():
            c = banc_fil.charger(os.path.join(banc_fil.DOSSIER, v + ".npz"))
            _, i = F.fil(c["M"], c["T"], c["lab"], F.phrases(c["M"]), c["E"], c["nb"])
            self.assertEqual(i["personnes"], k, v)


def _faux(roles, n_mots=3):
    """12 phrases de 2 s, plan A quand la personne 0 parle, plan B quand c'est la 1, deux voix nettes."""
    vrai = [k % 2 for k in range(12)]; reps = []
    for k, r in enumerate(roles):
        reps.append({"p": r, "t": "Bonjour toi là.", "_deb": 2.0 * k, "_fin": 2.0 * k + 1.5, "_mots": [["Bonjour", 0, .4], ["toi", .45, .8], ["là.", .9, 1.4]]})
    T = np.arange(0, 24, .1); X = np.zeros((len(T), 64, 36, 3), np.uint8)
    X[:, :, :18] = 60; X[:] = np.where((np.array(vrai)[(T // 2).astype(int)] == 0)[:, None, None, None], 60, 190); X[..., 1:] = 128
    voix = lambda s, a, b: np.eye(8)[vrai[int(a // 2 + (a % 2 > 1.9))]] + .01
    return {"repliques": reps, "doublage": {}}, T, X, voix


class TestAppliquer(unittest.TestCase):
    def _lance(self, sk, T, X, voix, **env):
        import fil_unique as F
        with unittest.mock.patch.object(F, "lire", return_value=(T, X)), unittest.mock.patch.object(F, "_voix", side_effect=voix), \
             unittest.mock.patch.dict(os.environ, env):
            return F.appliquer(sk, __file__, np.zeros(16000, np.float32), 16000, journal=lambda m: None)

    def test_personnage_invente_retire(self):
        roles = ["presentateur", "invite"] * 6; roles[4] = roles[8] = "envoyee"          # le père, son fils… et un 3e qui n'existe pas
        sk, *a = _faux(roles); self.assertGreater(self._lance(sk, *a), 0)
        self.assertEqual([r["p"] for r in sk["repliques"]], ["presentateur", "invite"] * 6)
        self.assertTrue(all(r["_plan_ok"] for r in sk["repliques"]))

    def test_replique_de_deux_personnes_coupee(self):
        sk, *a = _faux(["presentateur", "invite"] * 6)
        r, r2 = sk["repliques"][4], sk["repliques"].pop(5)
        r.update(t="Bonjour toi là ? Bonjour toi là.", _fin=r2["_fin"], _mots=r["_mots"][:2] + [["là ?", .9, 1.4]] + [[w, x + 2, y + 2] for w, x, y in r2["_mots"]])
        sk["decoupage"] = [{"repliques": list(range(11))}]
        self._lance(sk, *a); R = sk["repliques"]
        self.assertEqual(len(R), 12); self.assertEqual((R[4]["p"], R[5]["p"]), ("presentateur", "invite"))
        self.assertEqual((R[4]["t"], R[5]["t"]), ("Bonjour toi là ?", "Bonjour toi là."))
        self.assertAlmostEqual(R[5]["_deb"], 10.0, places=2); self.assertEqual(sk["decoupage"][0]["repliques"], list(range(12)))

    def test_jamais_contre_l_auteur_et_interrupteur(self):
        roles = ["presentateur", "invite"] * 6; roles[3] = "presentateur"
        sk, *a = _faux(roles); sk["repliques"][0]["_auteur"] = True
        self.assertEqual(self._lance(sk, *a), 0); self.assertEqual(sk["repliques"][3]["p"], "presentateur")
        sk, *a = _faux(roles); self.assertEqual(self._lance(sk, *a, FIL_UNIQUE="0"), 0)

    def test_un_seul_plan_muet(self):
        import fil_unique as F
        sk, T, X, v = _faux(["presentateur", "invite"] * 6); X[:] = X[0]
        self.assertEqual(self._lance(sk, T, X, v), 0); self.assertIn("muet", sk["doublage"]["fil"]); self.assertEqual(F.points(sk), ([], False))


class TestBranchement(unittest.TestCase):
    def test_son_recoupe_apres_la_derniere_coupe(self):
        with open(os.path.join(MOTEUR, "doublage.py"), encoding="utf-8") as f: s = f.read()
        i = s.index('__import__("fil_unique").appliquer(sk, info.get("_fichier") or "", sig, SR'); j = s.index("audios, mots = [], []", i)
        self.assertLess(j - i, 500); self.assertGreater(i, s.index('__import__("plans_parole").appliquer'))

    def test_confiance_honnete(self):
        import fil_unique as F
        self.assertEqual(F.points({"doublage": {"fil": {"doute": .05}}}), ([], True))
        self.assertTrue(F.points({"doublage": {"fil": {"doute": .4}}})[0][0][1])          # grave
        self.assertEqual(F.points({"doublage": {}}), ([], None))
