"""Choix de l'auteur du 11 décembre 2026 (1 à 11)."""
import datetime, json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "moteur"))
import tests.commun  # noqa: F401


class TestTemoinImage(unittest.TestCase):
    def test_certitude_basse_quand_tous_lisent(self):
        import verif_finale as VF
        vue = [[k * 2.0, k * 2.0 + 1.5, k % 2, 0.2] for k in range(10)]   # 5 témoins pas tous d'accord : certitude 0,2
        reps = [dict(p="presentateur" if k % 2 == 0 else "invite", t="x", _deb=k * 2.0, _fin=k * 2.0 + 1.5) for k in range(10)]
        self.assertTrue(VF.vue_fiable({"doublage": {"vue": vue}, "repliques": reps}))


class TestQuotaGemini(unittest.TestCase):
    def test_appels_secondaires_sautes(self):
        import video_ia
        os.environ["GEMINI_API_KEY"] = "x"
        try:
            video_ia.REFUS[0] = 5
            self.assertIsNone(video_ia.generer({}, essentiel=False))       # sauté avant tout appel réseau
        finally: video_ia.REFUS[0] = 0; os.environ.pop("GEMINI_API_KEY")


class TestControleurSoir(unittest.TestCase):
    def test_fidelite_refaite(self):
        import controleur_soir as C, fiche_tournage as FT
        h = {"controles_sautes": ["fidélité à l'audio (Gemini n'a pas répondu)"], "jury": {"note": 8}}
        self.assertTrue(C.a_refaire_sautes(h))
        ancien = FT.fidelite
        FT.fidelite = lambda v, sk, R=None: [{"t": 3.0, "probleme": "pas de tablier", "champ": "", "valeur": None}]
        try: pts = C.refaire_sautes("v.mp4", {"equipe": []}, h)
        finally: FT.fidelite = ancien
        self.assertEqual(len(pts), 1); self.assertFalse(h["controles_sautes"]); self.assertTrue(h["sautes_refaits"])
        self.assertFalse(C.a_refaire_sautes(h))

    def test_gemini_muet_reessaye_demain(self):
        import controleur_soir as C, fiche_tournage as FT
        h = {"controles_sautes": ["fidélité à l'audio (Gemini n'a pas répondu)"]}
        ancien = FT.fidelite; FT.fidelite = lambda v, sk, R=None: None
        try: self.assertIsNone(C.refaire_sautes("v.mp4", {}, h))
        finally: FT.fidelite = ancien
        self.assertTrue(C.a_refaire_sautes(h))


class TestMusique(unittest.TestCase):
    def test_seuil(self):
        import doublage
        self.assertFalse(doublage.trop_de_musique(0.33))                   # dessin animé avec un fond musical léger
        self.assertTrue(doublage.trop_de_musique(0.8))                     # musique tout du long
        self.assertFalse(doublage.trop_de_musique(None))


class TestSonQuiMonte(unittest.TestCase):
    def test_original_recent_passe_devant(self):
        import publication_auto as P
        now = datetime.datetime(2026, 12, 11, 7, 30)
        hist = [{"fichier": "a", "date_source": "20261001", "vues_source": 900000},
                {"fichier": "b", "date_source": "20261209", "vues_source": 200000},
                {"fichier": "c", "date_source": "20261205", "vues_source": 50000}]
        self.assertEqual(P.son_qui_monte(["a", "b", "c"], hist, now)[0], "b")
        self.assertEqual(P.son_qui_monte(["a"], hist, now), ["a"])


class TestStock(unittest.TestCase):
    def reglages(self, file_=""): return {"PUBLI_AUTO": "1", "PUBLI_HEURE": "07:30", "PUBLI_FILE": file_}

    def test_lance_quand_le_stock_est_bas(self):
        import stock
        now = datetime.datetime(2026, 12, 11, 12, 0)
        d = tempfile.mkdtemp(); ancien = stock.LANCE; stock.LANCE = os.path.join(d, "l.json")
        lances = []
        try:
            n = stock.piloter(now, self.reglages(), [], lancer=lambda k: lances.append(k) or True, en_cours=lambda: False)
            self.assertEqual(n, 5); self.assertEqual(lances, [5])
            self.assertEqual(stock.piloter(now, self.reglages(), [], lancer=lambda k: True, en_cours=lambda: False), 0)   # une fois par jour
        finally: stock.LANCE = ancien

    def test_rien_si_une_fabrication_tourne_ou_stock_plein(self):
        import stock
        now = datetime.datetime(2026, 12, 11, 12, 0)
        d = tempfile.mkdtemp(); ancien = stock.LANCE; stock.LANCE = os.path.join(d, "l.json")
        try:
            self.assertEqual(stock.piloter(now, self.reglages(), [], lancer=lambda k: True, en_cours=lambda: True), 0)
            hist = [{"filiere": "tiktok", "fichier": f"2026-12-{10 - k % 9:02d}_{k}.mp4", "confiance": 90} for k in range(12)]
            self.assertTrue(stock.plein(now, self.reglages(), hist))
            self.assertEqual(stock.piloter(now, self.reglages(), hist, lancer=lambda k: True, en_cours=lambda: False), 0)
        finally: stock.LANCE = ancien


class TestTikTokStudio(unittest.TestCase):
    def test_fichier_csv(self):
        import tiktok_studio as T
        d = tempfile.mkdtemp(); f = os.path.join(d, "a.csv")
        open(f, "w", encoding="utf-8").write("Video title;Post time;Video views;Average watch time;Watched full video\n"
                                             "Quand ta mère trouve le tupperware;2026-12-08;1 200;0:09;18%\nAutre;2026-12-07;300;0:05;7%\n")
        r = T.analyser([f], [{"publie": True, "legende": "Quand ta mère trouve le tupperware 😂", "fichier": "x.mp4", "duree": 30}])
        self.assertEqual(r["videos"], 2); self.assertEqual(r["meilleures"][0]["fichier"], "x.mp4")
        self.assertAlmostEqual(r["meilleures"][0]["complet"], 0.18); self.assertAlmostEqual(r["meilleures"][0]["part_regardee"], 0.3)


class TestBetisierCoupe(unittest.TestCase):
    def test_plus_de_lancement_tout_seul(self):
        t = open(os.path.join(os.path.dirname(__file__), "..", ".github", "workflows", "betisier.yml"), encoding="utf-8").read()
        self.assertIn("vars.BETISIER == '1'", t)


if __name__ == "__main__":
    unittest.main()
