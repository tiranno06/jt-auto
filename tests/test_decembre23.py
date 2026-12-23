"""23 décembre 2026 : « POV : Devine ce qui ne va pas » (1re vraie vidéo du style « le décor réagit ») : 24 répliques sur 25 au même
personnage, la femme dessinée en homme à moustache, un chien et un coffre sans rapport avec les mots."""
import os, sys, unittest
from unittest import mock
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(ICI, "..", "moteur"))


class TestEchanges(unittest.TestCase):
    def fil(self):
        import banc_fil as B, fil_unique as F
        c = B.charger(os.path.join(ICI, "banc_echange", "devine.npz")); U = F.phrases(c["M"])
        out, i = F.fil(c["M"], c["T"], c["lab"], U, c["E"], c["nb"]); return c, out, i

    def test_champ_contrechamp_jamais_fondus(self):
        import doublage as D
        c, out, i = self.fil(); qui = lambda mot: next(o for m, o in zip(c["M"], out) if m[2].startswith(mot))
        self.assertNotEqual(qui("Mais"), qui("pourquoi"))                  # elle, puis lui
        self.assertIn("incertain", D.mal_compris({"doublage": {"fil": i}}))   # trop de plans sur celui qui écoute : son écarté au tirage

    def test_interrupteur(self):
        with mock.patch.dict(os.environ, {"FIL_ECHANGES": "0"}): c, out, _i = self.fil()
        qui = lambda mot: next(o for m, o in zip(c["M"], out) if m[2].startswith(mot)); self.assertEqual(qui("Mais"), qui("pourquoi"))


class TestPlanADeux(unittest.TestCase):
    """« Rencontre avec ton beau-père » : la fille et le copain assis côte à côte, tout donné à la fille (« ravi de vous rencontrer monsieur »)."""
    def juste(self):
        import banc_fil as B, fil_unique as F
        c = B.charger(os.path.join(B.DOSSIER, "beau_pere.npz")); out, _i = F.fil(c["M"], c["T"], c["lab"], F.phrases(c["M"]), c["E"], c["nb"])
        return B.score(c["M"], c["vrai"], out)

    def test_deux_personnes_dans_le_meme_plan(self):
        self.assertGreater(self.juste(), 0.95)
        with mock.patch.dict(os.environ, {"FIL_DUO": "0"}): self.assertLess(self.juste(), 0.8)


class TestGenreDuPortrait(unittest.TestCase):
    def sk(self, a, b):
        return {"repliques": [{"p": "presentateur", "t": "Qu'est-ce qu'il y a encore ?"}, {"p": "invite", "t": "Il n'y a rien."}],
                "_voix_genre": {"presentateur": "f", "invite": "f"}, "_voix_vtl_genre": {"presentateur": "h", "invite": "h"},
                "doublage": {"titre": "Les hommes souffrent #couple", "ressemblance": 0.77, "meme_interprete": True,
                             "portraits": {"presentateur": {"genre": a}, "invite": {"genre": b}}}}

    def test_homme_et_femme_a_l_image(self):
        import studio as S
        sk = self.sk("homme", "femme")
        self.assertEqual((S.genre_voix(sk, "presentateur", {"genre": "homme"}), S.genre_voix(sk, "invite", {"genre": "femme"})), ("h", "f"))

    def test_un_acteur_pour_tous_ne_compte_pas(self):
        import portraits as P
        self.assertEqual(P.genres_vus(self.sk("homme", "homme")), {})
        with mock.patch.dict(os.environ, {"PORTRAIT_GENRE": "0"}): self.assertEqual(P.genres_vus(self.sk("homme", "femme")), {})


class TestApparitionsDites(unittest.TestCase):
    PH = [dict(deb=0, fin=2, texte="Qu'est-ce qu'il y a encore.", p="a", emo="", intensite=1)]

    def ia(self):
        import ecrire, reseau, spectacle_voix as V
        rep = {"geants": [{"t": 0.5, "nom": "chien"}], "lieux": [{"t": 1, "nom": "coffre"}], "faits": [{"t": 1, "nom": "etoiles"}], "fin": "or"}
        with mock.patch.object(reseau, "ia_disponible", return_value=True), mock.patch.object(reseau, "claude"), mock.patch.object(ecrire, "_appel", return_value=rep):
            return V._ia(self.PH, 3.0)

    def test_ia_n_invente_plus_d_apparition(self):
        r = self.ia(); self.assertEqual((r["geants"], r["lieux"]), ([], [])); self.assertTrue(r["faits"])
        with mock.patch.dict(os.environ, {"SPECTACLE_IDEES": "1"}): self.assertEqual(self.ia()["geants"], [(0.5, "chien")])

    def test_ce_qui_est_dit(self):
        import spectacle_voix as V
        q = lambda t: [dict(deb=0, fin=3, texte=t, p="a", emo="", intensite=1), dict(deb=4, fin=6, texte="Ok.", p="b", emo="", intensite=1)]
        self.assertEqual(V.partition(q("tu as l'habitude d'aboyer là"), 6, ia=False, idees={}, journal=lambda m: 0)["geants"][0][2], "chien")
        self.assertEqual(V.partition(q("je suis un maître Jedi"), 6, ia=False, idees={}, journal=lambda m: 0)["visions"][0][2], "espace")


if __name__ == "__main__": unittest.main()
