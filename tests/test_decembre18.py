"""Audit du 18 décembre 2026 (propositions P1 à P19)."""
import os, sys, tempfile, unittest
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "moteur"))
import tests.commun  # noqa: F401


class TestAccroche(unittest.TestCase):                                     # P1
    def test_regle(self):
        import accroche
        self.assertEqual(accroche.regle("Pov:tu  apprends"), "POV : tu apprends")

    def test_choisir_sans_original(self):
        import accroche
        t, src = accroche.choisir({"titre_accroche": "Le repas surprise", "doublage": {}})
        self.assertEqual(src, "ia"); self.assertTrue(t)

    def test_choisir_original_en_essai(self):
        import accroche
        sk = {"titre_accroche": "Le repas", "doublage": {"accroche_originale": "POV : ta sœur a cuisiné"}, "_essais": {"accroche": "original"}}
        t, src = accroche.choisir(sk)
        self.assertEqual(src, "original"); self.assertIn("sœur", t)


class TestVersionEcoute(unittest.TestCase):                                # P4
    def test_version_suit_le_code(self):
        import pre_ecoute
        self.assertEqual(pre_ecoute.VERSION_ECOUTE, pre_ecoute.version_ecoute())
        self.assertGreater(pre_ecoute.VERSION_ECOUTE, 0)


class TestEssais(unittest.TestCase):                                       # P15
    def test_alternance(self):
        import essais
        h = [{"essais": {"question": "oui"}}] * 3 + [{"essais": {"question": "non"}}]
        self.assertEqual(essais.tirer("question", {}, h), "non")

    def test_mann_whitney(self):
        import essais
        self.assertLess(essais.mann_whitney([100 + k for k in range(20)], [10 + k for k in range(20)]), 0.05)
        self.assertGreater(essais.mann_whitney([5, 6, 7, 8] * 5, [5, 6, 7, 8] * 5), 0.5)

    def test_coupe(self):
        import essais
        os.environ["ESSAIS"] = "0"
        try: self.assertIsNone(essais.tirer("question", {}, []))
        finally: os.environ.pop("ESSAIS")


class TestObjetsTri(unittest.TestCase):                                    # P6
    def test_objet_non_dit_retire(self):
        import objets_tri
        sk = {"repliques": [{"p": "a", "t": "Tu viens ?", "objet": "casque"}, {"p": "b", "t": "Je mange mon plat", "objet": "assiette"},
                            {"p": "a", "t": "Bon.", "objet": "parapluie"}]}
        objets_tri.trier(sk, journal=lambda m: None)
        self.assertEqual(sk["repliques"][1].get("objet"), "assiette")
        self.assertEqual(sum(1 for r in sk["repliques"] if r.get("objet")), 1)


class TestCertitude(unittest.TestCase):                                    # P8
    def test_prudence(self):
        import attribution
        sk = {"repliques": [{"p": "presentateur", "t": "x", "_geste": "pointe"}, {"p": "invite", "t": "y"}], "doublage": {"ressemblance": 0.8}}
        attribution.certitudes(sk)
        self.assertLess(sk["repliques"][0]["_certitude"], 50)
        attribution.prudence(sk)
        self.assertTrue(sk["repliques"][0].get("_prudent")); self.assertNotIn("_geste", sk["repliques"][0])

    def test_auteur_toujours_sur(self):
        import attribution
        sk = {"repliques": [{"p": "presentateur", "t": "x", "_auteur": True}, {"p": "invite", "t": "y"}]}
        attribution.certitudes(sk)
        self.assertEqual(sk["repliques"][0]["_certitude"], 100)


class TestFormats(unittest.TestCase):                                      # P5
    def test_monologue(self):
        import formats
        sk = {"doublage": {"nb_vus": 1}, "repliques": [{"p": "presentateur", "t": "a"}] * 1 + [{"p": "presentateur", "t": "b"}, {"p": "invite", "t": "c"}]}
        sk["repliques"] = [dict(r) for r in sk["repliques"]]
        formats.appliquer(sk, {"format": "monologue"}, journal=lambda m: None)
        self.assertEqual(sk["repliques"][2]["p"], "narrateur"); self.assertTrue(sk["repliques"][2]["_hors_champ"])

    def test_inconnu(self):
        import formats
        self.assertIsNone(formats.lire({"format": "opéra"}))


class TestJuryAxes(unittest.TestCase):                                     # P14 + P17
    def test_axes_et_doute(self):
        import qualite
        A = qualite.axes_jury({"axes": {"fidelite": 9, "humour": 12}}, {"repliques": [{"_certitude": 30}]})
        self.assertEqual(A["fidelite"], 5.0); self.assertEqual(A["humour"], 10.0); self.assertIsNone(A["dessin"])

    def test_v2_utile(self):
        import qualite
        self.assertFalse(qualite.v2_utile({"defauts_graves": [], "corrections": [{"type": "jeu"}, {"type": "bruitage"}]})[0])
        self.assertTrue(qualite.v2_utile({"defauts_graves": [], "corrections": [{"type": "casting", "role": "invite"}]})[0])
        self.assertTrue(qualite.v2_utile({"defauts_graves": ["tête coupée"], "corrections": []})[0])


class TestLieux(unittest.TestCase):                                        # P7
    def test_alias(self):
        import fiche_tournage as FT
        self.assertEqual(FT.lieu_connu("terrasse"), "rue")
        self.assertEqual(FT.lieu_connu("cuisine"), "cuisine")


class TestNomsNeutres(unittest.TestCase):                                  # salve du 18 décembre : « envoyee » lu comme féminin
    def test_controle_ia_sans_noms_internes(self):
        import fiche_tournage as FT, ecrire, reseau
        vu = {}
        def faux(cl, sysm, msgs, outil, **k):
            vu["t"] = msgs[0]["content"]; return {"corrections": [{"champ": "personnages.perso2.age", "valeur": 70, "raison": "x"}]}
        anc = (ecrire._appel, reseau.ia_disponible, reseau.claude)
        ecrire._appel, reseau.ia_disponible, reseau.claude = faux, (lambda: True), (lambda **k: None)
        try:
            F = {"lieu": "salon", "lieu_precis": "", "moment": "jour", "meteo": "", "ambiance": "", "niveau": "", "occasion": "",
                 "personnages": {"presentateur": {"genre": "h"}, "envoyee": {"genre": "h"}}, "repliques": {0: {"qui": "envoyee"}}}
            c = FT.controle_ia(F, {"repliques": [{"p": "presentateur", "t": "Salut"}, {"p": "envoyee", "t": "Coucou"}]})
        finally: ecrire._appel, reseau.ia_disponible, reseau.claude = anc
        self.assertNotIn("envoyee", vu["t"]); self.assertNotIn("presentateur", vu["t"])
        self.assertEqual(c[0]["champ"], "personnages.envoyee.age")


class TestReactions(unittest.TestCase):                                    # P9
    def test_regles(self):
        import reactions_auto as RA
        self.assertEqual(RA.regle("T'es vraiment un gros nul !")[0], "choque")
        self.assertEqual(RA.regle("Tu viens ce soir ?")[0], "sceptique")
        self.assertEqual(RA.regle("Bon, j'avoue, c'était moi.")[0], "gene")
        self.assertIsNone(RA.regle("Il fait beau.")[0])

    def test_plan_sans_double(self):
        import reactions_auto as RA
        reps = [{"p": "a", "texte": "T'es nul !", "scene": 0}, {"p": "b", "texte": "Quoi ?", "scene": 0}]
        p = RA.plan(reps, deja={0}, roles_scene={0: ["a", "b"]})
        self.assertEqual([x["n"] for x in p], [1]); self.assertEqual(p[0]["qui"], "a")

    def test_gestes_actions(self):
        import studio
        self.assertEqual(studio.geste("J'ai trop mal au ventre", "neutre"), "ventre")
        self.assertEqual(studio.geste("Je veux pas regarder", "neutre"), "cache_yeux")
        self.assertEqual(studio.geste("Reste là, pars pas", "neutre"), "retient")


class TestTraits(unittest.TestCase):                                       # P10
    def test_traits_stables_et_distincts(self):
        import perso_croquis as PC
        a = PC.traits({"genre": "h", "age": 30, "cheveux": "court", "c_cheveux": [60, 40, 30]})
        self.assertEqual(a, PC.traits({"genre": "h", "age": 30, "cheveux": "court", "c_cheveux": [60, 40, 30]}))
        vus = {str(PC.traits({"genre": g, "age": k, "cheveux": c})) for g in "hf" for k in (12, 30, 70) for c in ("court", "long", "chignon")}
        self.assertGreater(len(vus), 10)
        os.environ["TRAITS"] = "0"
        try: self.assertEqual(PC.traits({"genre": "h"}), {})
        finally: os.environ.pop("TRAITS")

    def test_visage_avec_traits(self):
        import croquis
        img = np.full((400, 400, 3), 240, np.uint8)
        for nez in ("c", "rond", "long", "retrousse"):
            croquis.tete(img, (200, 200), 80, fx={"traits": {"nez": nez, "rousseur": True, "grain": True, "sourcils": 1.3}})


class TestInterrupteurs(unittest.TestCase):                                # P19
    def test_liste(self):
        import interrupteurs
        L = interrupteurs.lister()
        for k in ("REACTIONS_AUTO", "ACTIONS", "TRAITS", "V2_UTILE", "TEMOINS_LEGERS", "UNITE_LUMIERE", "FORMATS"):
            self.assertIn(k, L)

    def test_temoins_legers(self):
        import equipe
        v = [(0, 1.0)] * 10
        self.assertTrue(equipe.temoins_legers([("visages", v, 0.9), ("qui parle à l'image (Light-ASD)", v, 1.0)]))
        self.assertFalse(equipe.temoins_legers([("visages", [(None, 0.0)] * 10, 0.9), ("qui parle à l'image (Light-ASD)", v, 1.0)]))


class TestRenduAudit(unittest.TestCase):                                   # P1, P2, P9, P11 dans une vraie image
    def test_apercu(self):
        import cartoon
        L = [("presentateur", "J'ai trop mal au ventre."), ("invite", "T'es vraiment un gros nul !"), ("presentateur", "Reste là, pars pas !")]
        sk = {"titre_accroche": "Essai", "_accroche": "POV : essai", "commentaire": "Team A ou team B ?",
              "repliques": [dict(p=p, t=t, _deb=k * 1.6, _fin=k * 1.6 + 1.4) for k, (p, t) in enumerate(L)],
              "decoupage": [{"scene": "salon", "repliques": [0, 1, 2], "decor": "a living room"}], "doublage": {"duree": 5.0, "source": "x"}}
        auds = [(0.3 * np.sin(np.arange(int(22050 * 1.4)) / 22050 * 2 * np.pi * 150)).astype(np.float32) for _ in L]
        with tempfile.TemporaryDirectory() as d:
            self.assertGreater(cartoon.rendre(sk, d, auds, apercu=True), 4.0)


if __name__ == "__main__":
    unittest.main()
