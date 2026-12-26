"""« Qui parle » : une seule méthode, plans de caméra + voix + contrôles précédents (22 décembre 2026)."""
import os, sys, unittest, unittest.mock
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "moteur"))
import tests.commun  # noqa: F401
MOTEUR = os.path.join(os.path.dirname(__file__), "..", "moteur")
# score exigé sur chaque vidéo du banc (score du 22 décembre moins 2 points) : une amélioration qui en casse une autre se voit
EXIGE = {"beau_pere": 0.95, "amis_tensions": .97, "argent_mort": .94, "boulangerie": .95, "canicule": .74, "couple_voiture": .98, "dispute_voiture": .97, "election": .97,
         "fils_harceleur": .95, "genealogie": .85, "noel_ivre": .97, "petit_frere": .95, "pire_date": .96, "prix_ami": .94, "vengeance": .75, "virement_banque": .96,
         # 25 décembre 2026 : 8 vidéos filmées en plan fixe (deux voix), « Historique », « Psychologie », et une à 3 personnes
         "fixe_ce_soir": .97, "fixe_allo_bebe": .95, "fixe_gaetan": .97, "fixe_tupperware": .97, "fixe_audience": .97, "fixe_anniversaire": .97,
         "fixe_voiture_odeur": .89, "fixe_voiture_age": .97, "historique": .97, "psychologie": .97, "acteur_menage": .97,
         "genealogie_ancetres": .94, "voisin_couple": .97}


class TestBancFil(unittest.TestCase):
    def test_banc(self):
        import banc_fil
        R = banc_fil.tout()
        self.assertEqual(set(R), set(EXIGE))
        for v, m in EXIGE.items(): self.assertGreaterEqual(R[v][1], m, v)
        self.assertGreaterEqual(np.mean([b for _, b in R.values()]), .955)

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

    def test_plan_fixe_les_voix_decident(self):
        roles = ["presentateur", "invite"] * 6; roles[4] = "invite"                      # une réplique mal rangée, caméra immobile
        sk, T, X, v = _faux(roles); X[:] = X[0]
        self.assertGreater(self._lance(sk, T, X, v), 0); self.assertEqual([r["p"] for r in sk["repliques"]], ["presentateur", "invite"] * 6)
        self.assertGreater(sk["doublage"]["fil"]["fixe"], 0.4)

    def test_plan_fixe_muet_si_voix_semblables_ou_coupe(self):
        import fil_unique as F
        sk, T, X, v = _faux(["presentateur", "invite"] * 6); X[:] = X[0]
        self.assertEqual(self._lance(sk, T, X, lambda s, a, b: np.ones(8)), 0); self.assertIn("muet", sk["doublage"]["fil"]); self.assertEqual(F.points(sk), ([], False))
        sk, T, X, v = _faux(["presentateur", "invite"] * 6); X[:] = X[0]
        self.assertEqual(self._lance(sk, T, X, v, FIL_FIXE="0"), 0); self.assertIn("muet", sk["doublage"]["fil"])


class TestBranchement(unittest.TestCase):
    def test_son_recoupe_apres_la_derniere_coupe(self):
        with open(os.path.join(MOTEUR, "doublage.py"), encoding="utf-8") as f: s = f.read()
        i = s.index('__import__("fil_unique").appliquer(sk, info.get("_fichier") or "", sig, SR'); j = s.index("audios, mots = [], []", i)
        self.assertLess(j - i, 1200); self.assertGreater(i, s.index('__import__("plans_parole").appliquer'))

    def test_confiance_honnete(self):
        import fil_unique as F
        self.assertEqual(F.points({"doublage": {"fil": {"doute": .05}}}), ([], True))
        self.assertTrue(F.points({"doublage": {"fil": {"doute": .4}}})[0][0][1])          # grave
        self.assertEqual(F.points({"doublage": {}}), ([], None))


class TestTexteEcrit(unittest.TestCase):
    """Sous-titres écrits par le créateur : ils remplacent ce qui a été mal entendu (22 décembre)."""
    def setUp(self):
        import ocr
        p = unittest.mock.patch.dict(ocr.ETAT); p.start(); self.addCleanup(p.stop)     # (réglage remis comme avant pour les autres tests)
        def m(t, s, v): return [{"w": w, "s": s + .3 * k, "e": s + .3 * k + .25, "voix": v} for k, w in enumerate(t.split())]
        self.M = m("On peut faire confiance à personne vraiment.", 0, "A") + m("Fais-le changer tous les deux.", 3, "B") + m("Bah c'est la pointe dure monsieur.", 6, "A") + m("On va dans votre chambre maintenant.", 9, "B")
        L = lambda t, a, b, n=2: {"t": t, "deb": a, "fin": b, "n": n, "couleur": None}
        self.L = [L("On peut faire confiance a personne vraiment", 0, 2), L("BANQUE", 0, 12, 20), L("On va se venger tous les deux", 3, 5), L("bah c'estlaprocedure monsieur", 6, 8), L("On va dans votre chambre maintenant", 9, 11)]

    def test_remplace_et_garde_voix_et_instants(self):
        import ocr
        with unittest.mock.patch.object(ocr, "_remettre", side_effect=lambda P, M: {k: "C'est la procédure" for k, p in enumerate(P) if "procedure" in p[2]}):
            N = ocr.ecrit_fait_foi(self.M, self.L, journal=lambda m: None)
        t = " ".join(m["w"] for m in N)
        self.assertIn("On va se venger tous les deux.", t); self.assertIn("la procédure monsieur.", t); self.assertNotIn("BANQUE", t)
        self.assertEqual({m["voix"] for m in N if 3 <= m["s"] < 5}, {"B"}); self.assertTrue(all(x["s"] <= y["s"] + 1e-6 for x, y in zip(N, N[1:])))

    def test_l_ia_ne_peut_rien_inventer(self):
        import ocr, ecrire, reseau
        P = [(0, 1, "c'estlaprocedure"), (2, 3, "bonjour")]
        with unittest.mock.patch.object(reseau, "ia_disponible", return_value=True), unittest.mock.patch.object(reseau, "claude", return_value=None), \
             unittest.mock.patch.object(ecrire, "_appel", return_value={"textes": [{"n": 0, "texte": "C'est la procédure"}, {"n": 1, "texte": "bonsoir"}]}):
            self.assertEqual(ocr._remettre(P, self.M), {0: "C'est la procédure"})

    def test_pas_des_sous_titres(self):
        import ocr
        self.assertEqual(ocr.ecrit_fait_foi(self.M, [self.L[1]], journal=lambda m: None), self.M)


class TestPortraits(unittest.TestCase):
    def _sk(self):
        return {"titre": "t", "repliques": [{"p": "presentateur", "t": "Je veux faire un virement."}, {"p": "invite", "t": "Désolé monsieur, bonjour madame."}],
                "decoupage": [{"repliques": [0, 1], "lieu": "administration"}], "studio": {"personnages": {"presentateur": {"genre": "h", "age": 15}, "invite": {"genre": "f", "age": 28}}},
                "doublage": {"fil": {"personnes": 2}, "portraits": {
                    "presentateur": {"genre": "homme", "age": "adulte", "coiffure": "court", "couleur_cheveux": "brun", "barbe": True, "lunettes": False, "chapeau": "casquette",
                                     "couleur_chapeau": "noir", "haut": "tshirt", "couleur_haut": "gris"},
                    "invite": {"genre": "femme", "age": "adulte", "coiffure": "long", "couleur_cheveux": "blond", "barbe": False, "lunettes": True, "chapeau": "aucun", "haut": "debardeur", "couleur_haut": "blanc"}}}}

    def test_dessin_fidele(self):
        import studio, fiche_tournage as FT
        B = studio.bible(self._sk(), ["presentateur", "invite"]); F, C = B["fiches"], B["costumes"]
        self.assertGreaterEqual(F["presentateur"]["age"], 18); self.assertEqual(C["presentateur"]["chapeau"], "casquette")
        self.assertEqual((F["presentateur"]["barbe"], F["presentateur"]["lunettes"]), ("trois_jours", ""))
        self.assertEqual(F["invite"]["cheveux"], "long"); self.assertEqual(tuple(F["invite"]["c_cheveux"]), FT.COULEURS_CHEVEUX["blond"])
        self.assertEqual((C["invite"]["haut"], tuple(C["invite"]["c_haut"])), ("debardeur", studio.NOMS_COULEURS["blanc"])); self.assertTrue(F["invite"]["lunettes"])

    def test_coupe_et_auteur(self):
        import studio
        with unittest.mock.patch.dict(os.environ, {"PORTRAITS": "0"}):
            self.assertNotEqual((studio.bible(self._sk(), ["presentateur", "invite"])["costumes"]["presentateur"] or {}).get("chapeau"), "casquette")
        sk = self._sk(); sk["_casting_auteur"] = {"presentateur": {"chapeau": "aucun"}}
        self.assertFalse(studio.bible(sk, ["presentateur", "invite"])["costumes"]["presentateur"].get("chapeau"))

    def test_lecture_de_la_reponse(self):
        import portraits, ecrire, reseau
        sk = {"doublage": {"fil": {"portraits": {"presentateur": 1.0, "invite": 2.0}}}}
        with unittest.mock.patch.object(portraits, "images", return_value={"presentateur": b"a", "invite": b"b"}), unittest.mock.patch.object(reseau, "ia_disponible", return_value=True), \
             unittest.mock.patch.object(reseau, "claude", return_value=None), \
             unittest.mock.patch.object(ecrire, "_appel", return_value={"portraits": [{"n": 1, "net": True, "genre": "femme", "age": "ado"}, {"n": 0, "net": False}, {"n": 7}]}):
            self.assertEqual(portraits.prendre(sk, "v.mp4", journal=lambda m: None), 1)
        self.assertEqual(sk["doublage"]["portraits"], {"invite": {"genre": "femme", "age": "ado"}})

    def test_personne_inventee_non_dessinee(self):
        import studio
        sk = self._sk(); sk["doublage"]["nb_vus"] = 1; sk["studio"]["figurants"] = [{"avec": "invite", "genre": "f"}]
        self.assertEqual(studio.compagnons(sk, sk["decoupage"], ["administration"], "jour", 3), [])


class TestEconomies(unittest.TestCase):
    """22 décembre : moins d'écoutes jetées, moins de Modal et de Gemini, peintures déjà payées réutilisées."""
    def test_son_bien_ou_mal_compris(self):
        import doublage as D
        f = lambda **k: {"doublage": {"fil": k}}
        self.assertEqual(D.mal_compris(f(personnes=2, doute=.03), .9), "")              # un seul acteur, mais on sait qui parle
        self.assertTrue(D.mal_compris(f(personnes=2, doute=.3), .2)); self.assertTrue(D.mal_compris(f(muet="un seul plan"), .8))
        self.assertEqual(D.mal_compris(f(muet="un seul plan"), .3), ""); self.assertEqual(D.mal_compris({}, None), "")

    def test_temoins_lents_pas_consultes(self):
        import fil_unique as F, personnes_vues as P
        with unittest.mock.patch.dict(F.ETAT, {"suffit": True}), unittest.mock.patch.object(P, "_dino", side_effect=AssertionError):
            self.assertEqual(P.lire(__file__), [])
        T = np.arange(0, 20, .1); X = np.zeros((200, 64, 36, 3), np.uint8); X[:] = np.where(((T // 2).astype(int) % 2 == 0)[:, None, None, None], 60, 190); X[..., 1:] = 128
        with unittest.mock.patch.object(F, "lire", return_value=(T, X)): self.assertTrue(F.regarder(__file__))
        X[:] = X[0]
        with unittest.mock.patch.object(F, "lire", return_value=(T, X)): self.assertFalse(F.regarder(__file__))
        F._VU.clear()

    def test_son_ecarte_jamais_reecoute(self):
        import tempfile, profils_tiktok as PT, pre_ecoute as PE
        with tempfile.TemporaryDirectory() as d, unittest.mock.patch.dict(os.environ, {"DESSIN_LOCAL": d, "SONS_PRIS": "1"}), unittest.mock.patch.object(PE.DP, "LOCAL", d):
            u = "https://www.tiktok.com/@a/video/7631973505239649558"
            self.assertTrue(PT.marquer_ecarte(u, musique=True)); self.assertTrue(PT.marquer_ecarte(u.replace("558", "559")))
            self.assertEqual(PT.pris_ailleurs(), {"7631973505239649558", "7631973505239649559"})
            with unittest.mock.patch.object(PE, "VERSION_ECOUTE", 1): self.assertEqual(PT.pris_ailleurs(), {"7631973505239649558"})   # écoute améliorée : redonner sa chance

    def test_budget_etale_et_banque(self):
        import datetime, decors as D
        with unittest.mock.patch.dict(os.environ, {"DECORS_MOIS": "60"}):
            self.assertEqual([D.budget_du_jour(datetime.date(2026, 12, j)) for j in (1, 15, 31)], [9, 37, 60])
        self.assertEqual(D.genre_lieu("[semi] cozy apartment kitchen, chairs against the living room wall"), "kitchen")
        self.assertIsNotNone(D.meme_lieu("[semi] cozy living room, sofa")); self.assertIsNone(D.meme_lieu("[semi] spaceship"))

    def test_image_illisible_secourue(self):
        import subprocess, tempfile, doublage as D
        with tempfile.TemporaryDirectory() as d:
            bon = os.path.join(d, "bon.mp4"); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=d=2:s=64x64", "-pix_fmt", "yuv420p", bon], check=True)
            self.assertEqual(D.secourir_image(bon, "x", d), bon)
            with unittest.mock.patch.object(D, "image_lisible", side_effect=lambda f: f != bon): r = D.secourir_image(bon, "x", d)
            self.assertTrue(r.endswith("image_h264.mp4")); self.assertTrue(D.image_lisible(r))
            faux = os.path.join(d, "faux.mp4"); open(faux, "wb").write(b"rien")
            os.remove(r)
            with unittest.mock.patch.object(D.subprocess, "run"): self.assertEqual(D.secourir_image(faux, "x", d), faux)   # jamais de fabrication perdue


class TestSuppressionEnLot(unittest.TestCase):
    def test_liste(self):
        import json, tempfile, supprimer as SP
        with tempfile.TemporaryDirectory() as d:
            h = os.path.join(d, "h.json"); lire = lambda: [x["fichier"] for x in json.load(open(h))]
            json.dump([{"fichier": f"{k}.mp4"} for k in "abc"], open(h, "w"))
            with unittest.mock.patch.object(SP, "HIST", h), unittest.mock.patch.object(SP.subprocess, "run") as r:
                r.return_value.returncode = 0
                with unittest.mock.patch.dict(os.environ, {"FICHIER": "a.mp4,../x"}): self.assertEqual(SP.main(), 1)
                self.assertEqual(lire(), ["a.mp4", "b.mp4", "c.mp4"])      # un nom douteux : rien n'est supprimé
                with unittest.mock.patch.dict(os.environ, {"FICHIER": "a.mp4,c.mp4"}):
                    self.assertEqual(SP.main(), 0); self.assertEqual(os.environ["FICHIER"], "a.mp4,c.mp4")
                self.assertEqual(lire(), ["b.mp4"])
