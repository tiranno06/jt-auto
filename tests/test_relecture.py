"""26 décembre 2026 : les douze points (textes, qui parle, hashtags, commentaire, gros mots, expressions, fausses alertes)."""
import os, sys, unittest
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "moteur"))


def rep(p, t, deb, pas=0.3):
    m = [[w, round(k * pas, 2), round((k + 1) * pas, 2)] for k, w in enumerate(t.split())]
    return {"p": p, "t": t, "_deb": deb, "_fin": deb + pas * len(m), "_mots": m}


class TestQuiParleSeul(unittest.TestCase):
    def test_cotes(self):
        """Deux personnes dans le MÊME cadre : l'image bouge à gauche, puis à droite."""
        import numpy as np, fil_unique as F
        B = np.zeros((10, 40, 24), np.float32)
        for k in range(10): B[k, 15:20, (4 if k % 2 else 16):(4 if k % 2 else 16) + 4] = 1.0
        Q = np.ones((10, 1)); par = np.zeros(10, int); L = F.cotes(B, Q, par, np.full(10, 1.5))
        self.assertEqual(len(L), 1); c = L[0][2]
        self.assertTrue(len({c[k] for k in range(0, 10, 2)}) == 1 and c[0] != c[1])
        self.assertEqual(F.cotes(np.repeat(B[:1], 10, 0), Q, par, np.full(10, 1.5)), [])

    def test_seul_a_parler(self):
        import fil_unique as F
        reps = [rep("presentateur", "Tu viens ce soir ?" if k % 3 == 0 else "Non je peux pas.", k * 2.0) for k in range(12)] + [rep("invite", "Oui.", 30)]
        self.assertGreater(F.seul_a_parler(reps, {"nb_vus": 2}), 0.9); self.assertEqual(F.seul_a_parler(reps, {"nb_vus": 1}), 0.0)
        with mock.patch.dict(os.environ, SEUL_A_PARLER="0"): self.assertEqual(F.seul_a_parler(reps, {"nb_vus": 2}), 0.0)


class TestRelecture(unittest.TestCase):
    def test_questions(self):
        import relecture as R
        for t in ("Êtes-vous prêt.", "C'est qui ça.", "Pouvez-vous me les citer.", "Papa, il s'appelle comment", "Tu fais quoi dans la vie.", "Est-ce que tu viens.", "Quoi."): self.assertTrue(R.est_question(t), t)
        for t in ("Taisez-vous.", "Je sais pas où.", "Tu sais comment.", "Dépêchez-vous un peu.", "Peut-être.", "Voilà pourquoi.", "Tu viens.", "Allons-y.", "Lève-toi.", "Asseyez-vous madame."): self.assertFalse(R.est_question(t), t)

    def test_coller(self):
        import relecture as R
        m = lambda *l: [{"w": w, "s": k * 0.3, "e": k * 0.3 + 0.25} for k, w in enumerate(l)]
        self.assertEqual([x["w"] for x in R.coller(m("D", "'abord", "allons", "-y", "Quoi", "?"))], ["D'abord", "allons-y", "Quoi?"])
        l = [{"w": "ok.", "s": 0, "e": 0.3}, {"w": "J.", "s": 0.8, "e": 0.86}, {"w": "J'ai", "s": 1.0, "e": 1.2}, {"w": "a", "s": 1.2, "e": 1.25}]
        self.assertEqual([x["w"] for x in R.coller(l)], ["ok.", "J'ai", "a"])
        with mock.patch.dict(os.environ, RELECTURE="0"): self.assertEqual(R.coller(l), l)

    def test_fin_de_phrase_rendue(self):
        import relecture as R
        a, b = rep("invite", "une femme libérée et fière de son", 0), rep("envoyee", "corps. Et pour la vidéo ?", 2.1)
        b["_mots"] = [["corps.", 0, 0.4], ["Et", 0.5, 0.7], ["pour", 0.7, 0.9], ["la", 0.9, 1.0], ["vidéo?", 1.0, 1.4]]; b["_fin"] = 3.5
        sk = {"repliques": [a, b], "decoupage": [{"repliques": [0, 1]}]}
        self.assertEqual(R.recoudre(sk, lambda m: None), 1)
        self.assertEqual([r["t"] for r in sk["repliques"]], ["une femme libérée et fière de son corps.", "Et pour la vidéo ?"])
        self.assertAlmostEqual(sk["repliques"][1]["_deb"], 2.6); self.assertAlmostEqual(sk["repliques"][1]["_mots"][0][1], 0)
        c = rep("envoyee", "corps.", 2.1); sk = {"repliques": [rep("invite", "fière de son", 1.2), c, rep("envoyee", "Oui.", 4)], "decoupage": [{"repliques": [0, 1, 2]}]}
        R.recoudre(sk, lambda m: None); self.assertEqual(len(sk["repliques"]), 2); self.assertEqual(sk["decoupage"][0]["repliques"], [0, 1])
        sk = {"repliques": [dict(rep("invite", "fière de son", 1.2), _auteur=True), rep("envoyee", "corps.", 2.1)]}
        self.assertEqual(R.recoudre(sk, lambda m: None), 0)                 # correction de l'auteur : jamais touchée

    def test_ia_controlee(self):
        import relecture as R
        sk = {"repliques": [rep("invite", "C'est une autre sur 10.", 0), rep("envoyee", "Tu viens demain.", 3), rep("invite", "Ma vie est une pute.", 6), rep("envoyee", "Il est parti hier.", 9)]}
        ia = lambda l, c, ch: {0: {"texte": "C'est une note sur 10.", "question": False}, 1: {"question": True}, 2: {"texte": "Ma fille est une pute."}, 3: {"texte": "Il est venu hier soir.", "autre": True}}
        entend = lambda a, b: ["C'est une note sur 10"] if a < 2 else ["ma vie est une pute"]
        self.assertEqual(R.appliquer(sk, entend, ia, lambda m: None), (1, 1, 1))
        self.assertEqual([r["t"] for r in sk["repliques"]], ["C'est une note sur 10.", "Tu viens demain?", "Ma vie est une pute.", "Il est parti hier."])
        self.assertTrue(sk["repliques"][3]["_sens_doute"]); self.assertEqual(sk["repliques"][3]["p"], "envoyee")   # seulement un doute
        self.assertEqual([m[0] for m in sk["repliques"][0]["_mots"]], sk["repliques"][0]["t"].split())
        sk = {"repliques": [rep("invite", "C'est qui luit.", 0)], "doublage": {"ecrit": True}}
        R.appliquer(sk, None, ia, lambda m: None); self.assertEqual(sk["repliques"][0]["t"], "C'est qui luit?")   # écrit par le créateur : mots gardés

    def test_banc(self):
        """Point 5 : la relecture ne doit jamais abîmer une phrase juste ni perdre ce qu'elle gagne sur les vrais sons."""
        import banc_textes
        r = banc_textes.tout()
        self.assertEqual(r["abimees"], []); self.assertEqual(r["apres"]["a_tort"], 0)
        self.assertGreaterEqual(r["apres"]["mots"], 0.967); self.assertGreaterEqual(r["apres"]["questions"], 0.68)


class TestLegendeJuste(unittest.TestCase):
    def test_themes(self):
        import legende as L
        h = lambda **k: L.hashtags(k, n=60)
        self.assertNotIn("prof", h(sujet="Achat boulangerie", repliques=[{"t": "Vous me faites une note ? J'ai cours."}]))
        with mock.patch.object(L, "selon_vues", lambda t, r=None: t):
            self.assertIn("prof", h(sujet="Le prof absent", repliques=[])); self.assertIn("fete", h(sujet="Oubli d'anniversaire"))
        with mock.patch.dict(os.environ, THEMES_STRICTS="0"): self.assertIn("prof", h(repliques=[{"t": "j'ai cours"}]))

    def test_commentaire(self):
        import legende as L
        c = L.commentaire({"sujet": "x", "repliques": [{"t": "Donc, on regarde Emily in Paris, d'accord ?"}]}); self.assertNotIn("Paris", c); self.assertNotIn("Donc", c)

    def test_varier(self):
        import legende as L
        H = [{"legende": "Texte.\n\nVous auriez fait quoi à sa place ? 👇\n\n🎧 Son original : @x", "commentaire": "Team a ou team b ?"}]
        sk = {"sujet": "y", "question": "Vous auriez fait quoi à sa place ? 😂", "commentaire": "Team chat ou team chien ?"}
        self.assertEqual(L.varier(sk, H), 1); self.assertNotIn("auriez fait quoi", sk["question"]); self.assertIn("chien", sk["commentaire"])
        with mock.patch.dict(os.environ, VARIER_QUESTION="0"): self.assertEqual(L.varier(sk, H), 0)

    def test_gros_mots(self):
        import legende as L
        with mock.patch.dict(os.environ, MASQUER_GROS_MOTS="1"):
            self.assertEqual(L.masquer("Putain, la dispute habite ici, connard"), "P*tain, la dispute habite ici, c*nnard")
            t = L.composer({"legende": "Une salope"}, "🎧 Son original : @putain_drole"); self.assertIn("s*lope", t); self.assertIn("🎧 Son original : @putain_drole", t)   # crédit intact
        with mock.patch.dict(os.environ, MASQUER_GROS_MOTS="0"): self.assertEqual(L.masquer("Putain"), "Putain")


class TestExpressionsEtAlertes(unittest.TestCase):
    def test_gros_plans(self):
        import jeu_dessin as J
        ch = [(k, {"p": p, "_deb": k, "_fin": k + 1}) for k, p in enumerate(["invite", "envoyee"] * 2)]
        r = {"images": [{"i": k, "parle": "gauche" if k < 3 else "?", "gauche": {"emotion": "colere", "force": 2}, "droite": None} for k in range(4)]}
        out = J.interpreter(r, ch); self.assertEqual(len(out["invite"]), 2); self.assertEqual(len(out["envoyee"]), 1)   # image 3 : on ne sait pas qui parle

    def test_autre_ia(self):
        import jeu_dessin as J, controle, ecrire, reseau
        ch = [(k, {"p": "invite", "_deb": k, "_fin": k + 1}) for k in range(4)]
        with mock.patch.object(controle, "planches", lambda v, t: [b"x"]), mock.patch.object(reseau, "ia_disponible", lambda: True), mock.patch.object(reseau, "claude", lambda **k: None), \
             mock.patch.object(ecrire, "_appel", lambda *a, **k: {"images": [{"i": 1, "parle": "gauche", "gauche": {"emotion": "joie", "force": 1}}]}):
            self.assertEqual(J._autre_ia("v", ch, "numérotées de 0 à 3")["images"][0]["i"], 0)
            with mock.patch.dict(os.environ, JEU_AUTRE_IA="0"): self.assertIsNone(J._autre_ia("v", ch, ""))

    def test_fausses_alertes(self):
        import fiche_tournage as F
        sk = {"repliques": [{"t": "Tu veux un café ?"}]}
        self.assertEqual(F.trier_fidelite("Aucun café n'est visible", sk), "grave")
        self.assertIsNone(F.trier_fidelite("La bouteille de la fiche n'apparaît pas", sk))
        self.assertIsNone(F.trier_fidelite("Il porte un chapeau de cowboy non prévu", sk))
        self.assertEqual(F.trier_fidelite("Le lieu indiqué dans la fiche est une cuisine, on voit un salon", sk), "leger")
        self.assertEqual(F.trier_fidelite("Le personnage est en slip", sk), "grave")
        with mock.patch.dict(os.environ, FAUSSES_ALERTES="0"): self.assertEqual(F.trier_fidelite("Il porte un chapeau", sk), "grave")


class TestSonsReels(unittest.TestCase):
    """Défauts vus sur la 1re vraie écoute avec le nouveau code (26 décembre, 21 h)."""
    def test_mal_lus(self):
        import ocr
        mots = [{"w": w} for w in "tu sens trop l'alloco mon coeur est ouvert va te faire enculer sur nifan".split()]
        P = [(0, 3, "tu sens troplalloco"), (4, 7, "Mon coeur est ouvert"), (8, 11, "Va te faire enc*ler"), (12, 13, "sur onlifan")]
        dico = lambda l: {k: ["x"] for k, t in enumerate(l) if any(x in t for x in ("troplalloco", "nifan", "onlifan"))}
        self.assertEqual(ocr._mal_lus(P, {k: t for k, (_, _, t) in enumerate(P)}, mots, dico), {0, 2})
        with mock.patch.dict(os.environ, ECRIT_CONTROLE="0"): self.assertEqual(ocr._mal_lus(P, {}, mots, dico), set())

    def test_phrase_inventee(self):
        import locuteurs
        m = [{"w": w, "s": k, "e": k + 1} for k, w in enumerate("Bon jeu. Sous-titres par Juanfrance".split())]
        self.assertEqual([x["w"] for x in locuteurs.sans_hallucinations(m)], ["Bon", "jeu."])

    def test_phrase_partagee(self):
        import relecture as R
        def rep(p, t, deb, pas=0.1):
            L = t.split(); return {"p": p, "t": t, "_deb": deb, "_fin": deb + len(L) * pas, "_certitude": 95, "_mots": [[w, k * pas, (k + 1) * pas] for k, w in enumerate(L)]}
        def lire(*reps):
            sk = {"repliques": list(reps)}; R.recoudre(sk, lambda *a: None); return [(r["p"], r["t"]) for r in sk["repliques"]], sk["repliques"]
        t, reps = lire(rep("a", "Nan, je", 5.0), rep("b", "parle avec ma copine Clara. Ouais, c'est ça.", 5.77))
        self.assertEqual(t, [("a", "Nan, je parle avec ma copine Clara."), ("b", "Ouais, c'est ça.")]); self.assertLessEqual(reps[0]["_certitude"], 70)
        self.assertAlmostEqual(reps[1]["_deb"], 6.27, 2); self.assertAlmostEqual(reps[0]["_mots"][2][1], 0.77, 2)   # chaque mot garde son instant
        t, reps = lire(rep("a", "Je t'avais prévenu. Je", 0.0), rep("b", "t'avais prévenu maman, les retombées sont là.", 0.5))
        self.assertEqual(t, [("a", "Je t'avais prévenu."), ("b", "Je t'avais prévenu maman, les retombées sont là.")])
        self.assertAlmostEqual(reps[1]["_deb"], 0.3, 2); self.assertAlmostEqual(reps[1]["_mots"][1][1], 0.2, 2)
        seul = [("a", "Mais"), ("b", "non papa c'est ton père.")]
        self.assertEqual(lire(rep("a", "Mais", 0.0), rep("b", "non papa c'est ton père.", 0.2))[0], seul)   # quelqu'un qu'on coupe : rien
        with mock.patch.dict(os.environ, RECOUDRE_LONG="0"): self.assertEqual(len(lire(rep("a", "Nan, je", 5.0), rep("b", "parle avec ma copine Clara.", 5.3))[0]), 2)
        d = R.coller([{"w": "portugais.", "s": 0, "e": 1}, {"w": "D.", "s": 1, "e": 1.1}, {"w": "Accord", "s": 1.2, "e": 1.5}])
        self.assertEqual([m["w"] for m in d], ["portugais.", "D'accord"])

    def test_questions_ecrites(self):
        import ocr
        mots = [{"w": w, "s": k * 0.3, "e": k * 0.3 + 0.25} for k, w in enumerate("Pierre. Ouais. Donc tu prends son parti. Ah non, je prends pas son parti.".split())]
        L = [{"t": "Pierre ?", "deb": 0, "fin": 0.4, "n": 1}, {"t": "Ouais", "deb": 0.4, "fin": 0.6, "n": 1}, {"t": "Donctuprends son parti ?", "deb": 0.6, "fin": 2, "n": 2}, {"t": "Ah non je prends pas son parti", "deb": 2, "fin": 4, "n": 2}]
        self.assertEqual(" ".join(m["w"] for m in ocr.questions_ecrites(mots, L, lambda *a: None)), "Pierre? Ouais. Donc tu prends son parti? Ah non, je prends pas son parti.")
        with mock.patch.dict(os.environ, ECRIT_QUESTIONS="0"): self.assertEqual(ocr.questions_ecrites(mots, L), mots)
        self.assertEqual(ocr.questions_ecrites(mots, [{"t": "MENU DU JOUR ?", "deb": 0, "fin": 9, "n": 9}]), mots)   # une pancarte : rien

    def test_inexploitable(self):
        import doublage as D
        sk = {"repliques": [{"t": "chal " * 15}, {"t": "un prénom basque original"}], "doublage": {"fil": {"muet": "7 personnes à l'image"}}}
        self.assertIn("chal", D.mal_compris(sk)); self.assertEqual(D.mal_compris(sk, seuil=1), "")   # lien collé à la main : jamais refusé
        sk["repliques"] = [{"t": "Bonjour à tous"}]; self.assertIn("7 personnes", D.mal_compris(sk))
        with mock.patch.dict(os.environ, SON_INEXPLOITABLE="0"): self.assertEqual(D.mal_compris(sk), "")


if __name__ == "__main__": unittest.main()
