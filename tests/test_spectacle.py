"""Style « spectacle » (22 décembre 2026) : tout se construit autour des voix ; éteint par défaut ; jamais de vidéo perdue."""
import json, os, re, sys, unittest
import numpy as np
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(ICI, "..", "moteur"))
import spectacle as S, spectacle_catalogue as C, spectacle_voix as V


def dialogue(*l):
    out, t = [], 0.3
    for p, texte, emo in l:
        d = max(1.0, 0.33 * len(texte.split())); w = texte.split(); out.append(dict(p=p, texte=texte, emo=emo, intensite=2, deb=t, fin=t + d, kara=[(x, t + d * i / len(w), t + d * (i + 1) / len(w)) for i, x in enumerate(w)], lv=np.ones(int(d * 30)) * .5)); t += d + 0.2
    return out, t


class Partition(unittest.TestCase):
    def test_au_mot_pres(self):
        ph, d = dialogue(("a", "Franchement tu as été élevé par des loups", "neutre"), ("b", "Arrête tes bêtises", "colere"), ("a", "On t'a trouvé dans une forêt avec une bouteille de lait", "neutre"), ("b", "Je suis un loup", "choc"))
        P = V.partition(ph, d, "cuisine", ia=False, journal=lambda m: None)
        t = next(m[1] for m in ph[0]["kara"] if m[0] == "loups"); g = next(x for x in P["geants"] if x[2] == "loups"); self.assertAlmostEqual(g[0], t, delta=0.2)
        self.assertIn("foret", [x[2] for x in P["visions"]]); self.assertTrue({"lait", "bouteille"} & {x[2] for x in P["objets"]})
        self.assertTrue(all(q == "a" for _a, _b, k, q in P["objets"] if k in ("lait", "bouteille")))        # tenu par celui qui en parle
        self.assertAlmostEqual(float(P["final"][int(d * 30)]), 1.0, delta=0.05); self.assertEqual(float(P["final"][0]), 0.0)
        self.assertTrue(0 <= P["tension"].min() and P["tension"].max() <= 1)

    def test_une_grande_chose_a_la_fois_et_jamais_vide(self):
        ph, d = dialogue(*[("ab"[i % 2], "bon alors voilà c'est comme ça et puis c'est tout quoi", "neutre") for i in range(12)], ("a", "la police, un loup, un requin, un dragon et le juge", "cri"))
        P = V.partition(ph, d, "salon", ia=False, journal=lambda m: None); g = sorted(P["geants"]); self.assertTrue(all(a[1] <= b[0] for a, b in zip(g, g[1:])))
        t = sorted([x[0] for k in ("geants", "visions", "objets", "faits") for x in P[k]] + P["coups"]); self.assertLess(max(np.diff([0.0] + t)), 9.0)

    def test_couleur_de_fin_et_personnages_speciaux(self):
        ph, d = dialogue(("a", "Je t'aime mon amour", "amour"), ("b", "Moi aussi embrasse moi", "amour")); self.assertEqual(V.partition(ph, d, ia=False, journal=lambda m: None)["couleur"], "rose")
        self.assertEqual(V.special(["Ho ho ho ! Joyeux Noël"]), "noel"); self.assertEqual(V.special(["je suis la mort"]), "mort"); self.assertIsNone(V.special(["je suis fatigué", "mort de rire"]))

    def test_ia_jamais_de_nom_inconnu(self):
        import reseau
        vrai = reseau.claude
        try:
            reseau.claude = lambda *a, **k: '{"geants":[{"t":1,"nom":"loups"},{"t":2,"nom":"inconnu"}],"lieux":[{"t":1,"nom":"foret"}],"faits":[],"fin":"vert"}'
            I = V._ia([dict(deb=0, texte="x")], 10); self.assertEqual(I["geants"], [(1.0, "loups")]); self.assertIsNone(I["fin"])
            reseau.claude = lambda *a, **k: "désolé"; self.assertEqual(V._ia([dict(deb=0, texte="x")], 10).get("geants"), [])
        finally: reseau.claude = vrai


class Panoplie(unittest.TestCase):
    def test_catalogue_complet(self):
        for d, i in ((C.OBJETS, 1), (C.APPARITIONS, 1), (C.LIEUX, 1), (C.SPECIAUX, 0)):
            for k, v in d.items(): re.compile(v[i])
        for m in C.EVENEMENTS.values(): re.compile(m)
        self.assertTrue(set(C.COSTUME_DE.values()) | set(C.TENUE_DE.values()) | set(C.METIER_DE.values()) <= set(C.CORPS)); self.assertTrue(set(C.LIEU_PROCHE.values()) <= set(C.LIEUX))
        import studio
        src = open(os.path.join(ICI, "..", "moteur", "spectacle.py"), encoding="utf-8").read()
        for k in C.EVENEMENTS: self.assertIn(f'"{k}"', src, "effet du catalogue que personne ne dessine")

    def test_pieces_presentes_et_reperees(self):
        R = json.load(open(os.path.join(S.DOSSIER, "reperes.json"))); f = {x[:-5] for x in os.listdir(S.DOSSIER) if x.endswith(".webp")}
        for n in f:
            if n.startswith("v_") and not n.endswith("_manche"): self.assertIn(n + "_manche", f); self.assertIn("profil", R[n])
            if n in C.TETES: self.assertIn("lv", R[n])
        for n in ("t_court", "v_tshirt", "v_chemise", "m_ouverte"): self.assertIn(n, f)

    def test_deux_personnages_jamais_le_meme_costume(self):
        F = dict(genre="h", age=30); a = S.corps_de(F, dict(haut="tshirt")); self.assertNotEqual(a, S.corps_de(F, dict(haut="tshirt"), pris=[a]))


class Dessinateur(unittest.TestCase):
    def test_eteint_par_defaut(self):
        a = os.environ.pop("SPECTACLE", None)
        try: self.assertFalse(S.actif()); self.assertFalse(S.a_ce_lieu("cuisine"))
        finally:
            if a is not None: os.environ["SPECTACLE"] = a
        w = open(os.path.join(ICI, "..", ".github", "workflows", "emission.yml"), encoding="utf-8").read(); self.assertIn("SPECTACLE: ${{ vars.SPECTACLE }}", w)
        self.assertIn('data-var="SPECTACLE" data-def="0"', open(os.path.join(ICI, "..", "moteur", "site.py"), encoding="utf-8").read())

    def film(self, n=60, **k):
        ph, d = dialogue(("presentateur", "Je t'ai vu avec un loup", "neutre"), ("invite", "Jamais de la vie", "cri"))
        def piste(role, sc, i):
            x = 250 if role == "presentateur" else 830; R = 180.; cou = 1500 - 2.2 * R; b = [((x - 60, cou + 20), (x - 80, cou + 120), (x - 90, cou + 220)), ((x + 60, cou + 20), (x + 80, cou + 120), (x + 90, cou + 220))]
            return dict(vu=True, tc=(x, cou - .86 * R), R=R, x=x, cou=cou, y=1500., bras=b, tilt=2., bouche=.5 * (i % 7 < 4), viseme="A", regard=(.2, 0), cl=0., src=0., rg=0., tq=0., e="neutre", sueur=False, larme=False, mains=("ouverte", "poing"))
        F = {"presentateur": dict(genre="h", age=30, cheveux="court", barbe="trois_jours", peau=(234, 186, 146)), "invite": dict(genre="f", age=28, cheveux="long", peau=(246, 205, 172))}; F["invite"].update(k)
        return S.preparer({"_spectacle_ia": {}}, 1080, 1920, 30, n, ph, list(F), {0: list(F)}, F, dict(lieux=["cuisine"], costumes={"presentateur": dict(haut="tshirt"), "invite": dict(haut="chemise")}), {0: np.full((1920, 1080, 3), 120, np.uint8)}, piste, journal=lambda m: None)

    def test_image_et_repli(self):
        f = self.film(); a = f.sure(1.0, 0); self.assertEqual((a.shape, a.dtype), ((1920, 1080, 3), np.uint8)); self.assertGreater(a.std(), 15); np.testing.assert_array_equal(a, f.sure(1.0, 0))   # même image sur toutes les machines
        b = f.sure(1.0 + 1 / 30, 0); self.assertLess(np.abs(a.astype(int) - b).mean(), 12)                                                      # pas de saccade d'une image à l'autre
        f.places = None; self.assertIsNone(f.sure(1.0, 0))                                                                                      # panne : style actuel, jamais de plantage

    def test_animal_qui_parle_style_actuel(self): self.assertIsNone(self.film(espece="chat"))


if __name__ == "__main__": unittest.main()
