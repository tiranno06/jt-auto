"""Choix de l'auteur du 5 décembre 2026 (1-8, 10-14, 16, 17, 19, 20) : voix et scène."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "moteur"))
import tests.commun  # noqa: F401  (réglages communs des tests)
import numpy as np


def rep(p, t, d, f, **k): return dict(p=p, t=t, _deb=d, _fin=f, **k)


class TestSonsUniques(unittest.TestCase):
    def test_eviter_lit_les_liens(self):
        import profils_tiktok as P
        os.environ["EVITER"] = "https://www.tiktok.com/@a/video/7635069843049352470,7650545216604212512"
        try: ids = P.deja_utilisees([])
        finally: os.environ.pop("EVITER")
        self.assertIn("7635069843049352470", ids); self.assertIn("7650545216604212512", ids)

    def test_registre_local(self):
        import tempfile, profils_tiktok as P, dessin_partage as DP
        d = tempfile.mkdtemp(); ancien = DP.LOCAL; DP.LOCAL = d; os.environ["DESSIN_LOCAL"] = d; os.environ["SONS_PRIS"] = "1"
        try:
            self.assertTrue(P.marquer_pris("https://www.tiktok.com/@a/video/7650545216604212512"))
            self.assertIn("7650545216604212512", P.pris_ailleurs())
        finally: DP.LOCAL = ancien; os.environ.pop("DESSIN_LOCAL"); os.environ["SONS_PRIS"] = "0"


class TestHauteurs(unittest.TestCase):
    def test_ado_face_a_une_fille(self):
        import locuteurs as L
        self.assertFalse(L.hauteurs_nettes(178, 225))
        self.assertTrue(L.hauteurs_separees(178, 225, 0.2))                 # deux personnes distinctes : la hauteur tranche
        self.assertFalse(L.hauteurs_separees(178, 225, 0.8))                # même doubleur : non

    def test_son_aigu_qui_nest_pas_une_voix(self):
        import locuteurs as L
        self.assertEqual(list(L.parle(np.array([0, 130, 300, 540, 740]))), [False, True, True, False, False])


class TestPassagesEtReponses(unittest.TestCase):
    def test_passage_inverse_echange(self):
        import attribution as AT
        a, b = np.array([1.0, 0, 0]), np.array([0, 1.0, 0])
        reps, E = [], {}
        for k in range(16):                                                # A et B alternent ; répliques 6-10 données à l'envers
            vrai = "presentateur" if k % 2 == 0 else "invite"
            faux = ("invite" if vrai == "presentateur" else "presentateur") if 6 <= k <= 10 else vrai
            reps.append(rep(faux, f"phrase {k}.", k * 2.0, k * 2.0 + 1.5)); E[k] = a if vrai == "presentateur" else b
        vue = [[k * 2.0, k * 2.0 + 1.5, 0 if k % 2 == 0 else 1, 0.9] for k in range(16)]
        sk = {"repliques": reps, "doublage": {"ressemblance": 0.3, "vue": vue}}
        n = AT.passages_inverses(sk, None, 16000, None, E)
        self.assertGreaterEqual(n, 4)
        self.assertEqual([r["p"] for r in reps], ["presentateur" if k % 2 == 0 else "invite" for k in range(16)])

    def test_rien_quand_tout_est_juste(self):
        import attribution as AT
        a, b = np.array([1.0, 0, 0]), np.array([0, 1.0, 0])
        reps = [rep("presentateur" if k % 2 == 0 else "invite", "x.", k * 2.0, k * 2.0 + 1.5) for k in range(12)]
        E = {k: (a if k % 2 == 0 else b) for k in range(12)}
        self.assertEqual(AT.passages_inverses({"repliques": reps, "doublage": {"ressemblance": 0.3}}, None, 16000, None, E), 0)

    def test_reponse_courte_meme_doubleur(self):
        import attribution as AT
        reps = [rep("invite", "Monte dans cette voiture, fiston.", 0, 2), rep("presentateur", "Mais papa…", 2, 3),
                rep("invite", "C'est ta destinée. Saisis-la.", 3, 5), rep("invite", "Donc j'y vais.", 5, 6),
                rep("presentateur", "J'ai peur.", 6, 7), rep("invite", "Va, sois sans crainte.", 7, 9)]
        n = AT.reponses_doubleur({"repliques": reps, "doublage": {"ressemblance": 0.74}}, None)
        self.assertEqual(n, 1); self.assertEqual(reps[3]["p"], "presentateur")

    def test_jamais_contre_l_auteur(self):
        import attribution as AT
        reps = [rep("invite", "Saisis-la.", 0, 2), rep("invite", "Donc j'y vais.", 2, 3, _auteur=True), rep("presentateur", "Ok.", 3, 4),
                rep("invite", "Va.", 4, 5), rep("presentateur", "Bon.", 5, 6)]
        AT.reponses_doubleur({"repliques": reps, "doublage": {"ressemblance": 0.74}}, None)
        self.assertEqual(reps[1]["p"], "invite")


class TestImageAPlusieurs(unittest.TestCase):
    def test_carte_image(self):
        import attribution as AT
        reps = [rep("presentateur", "a", 0, 2), rep("envoyee", "b", 2, 4), rep("invite", "c", 4, 6), rep("presentateur", "d", 6, 8)]
        vue = [[0, 2, 2, 0.9], [2, 4, 0, 0.9], [4, 6, 1, 0.8], [6, 8, 2, 0.9]]
        self.assertEqual(AT.carte_image(reps, vue, ["presentateur", "envoyee", "invite"]), {2: "presentateur", 0: "envoyee", 1: "invite"})


class TestPlacesSansChevauchement(unittest.TestCase):
    def test_places(self):
        import semi_realiste as SR
        for n in range(1, 7):
            xs, s = SR.places(n)
            self.assertEqual(len(xs), n)
            if n >= 2:
                ecart = min(b - a for a, b in zip(xs, xs[1:]))
                self.assertGreaterEqual(ecart / s, 375 / 0.86 - 1)            # même marge entre les têtes qu'à 3 personnages
                self.assertTrue(all(60 <= x <= 1020 for x in xs))


class TestGagVisuel(unittest.TestCase):
    def test_maillot_qui_change(self):
        import gag_visuel as G
        reps = [rep("presentateur", "Bonjour madame.", 0, 3), rep("invite", "Et maintenant ?", 3, 5), rep("presentateur", "Non.", 5, 7),
                rep("invite", "Et le Sénégal ?", 10, 12)]
        V = {"_ph": [(0, 3), (3, 5), (5, 7), (10, 12)], "phrases": [{"n": 0, "qui": "A"}, {"n": 1, "qui": "B"}, {"n": 2, "qui": "A"}, {"n": 3, "qui": "B"}],
             "gag_visuel": [{"t": 3.2, "qui": "B", "objet": "", "tenue": "maillot de foot bleu et blanc de l'Argentine"},
                            {"t": 10.1, "qui": "B", "objet": "", "tenue": "maillot vert du Sénégal"}]}
        sk = {"repliques": reps}
        self.assertEqual(G.preparer(sk, V, journal=lambda *_: None), 2)
        c0 = {"haut": "tshirt", "c_haut": (10, 10, 200)}
        self.assertEqual(G.costume_au(c0, sk["_gag_visuel"], "invite", 1.0)["haut"], "tshirt")
        self.assertEqual(G.costume_au(c0, sk["_gag_visuel"], "invite", 5.0)["haut"], "maillot")
        self.assertNotEqual(G.costume_au(c0, sk["_gag_visuel"], "invite", 11.0)["c_haut"], G.costume_au(c0, sk["_gag_visuel"], "invite", 5.0)["c_haut"])
        self.assertEqual(G.costume_au(dict(c0, metier="policier"), sk["_gag_visuel"], "invite", 5.0)["haut"], "tshirt")


class TestCompteRenduFidelite(unittest.TestCase):
    def test_moins_d_ecarts_de_fidelite(self):
        import compte_rendu as CR
        avant = [{"poste": "fidélité à l'audio"}, {"poste": "fidélité à l'audio"}]
        self.assertTrue(CR.meilleure(76, 76, 7.6, 7.6, None, None, avant, avant[:1]))
        self.assertFalse(CR.meilleure(76, 76, 7.6, 7.6, None, None, avant, avant))


class TestLightASD(unittest.TestCase):
    def test_mfcc(self):
        import qui_parle_lasd as Q
        c = Q.mfcc(np.random.RandomState(0).randn(32000) * 1000)
        self.assertEqual(c.shape, (199, 13))

    def test_poids_figes(self):
        import qui_parle_lasd as Q
        self.assertEqual(len(Q.SHA256), 64)
        self.assertIn("weights_only=True", open(Q.__file__, encoding="utf-8").read())


if __name__ == "__main__":
    unittest.main()
