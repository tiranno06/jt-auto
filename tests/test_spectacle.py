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
        ph, d = dialogue(*[("a", "bla bla bla bla bla", "neutre")] * 5, ("b", "Je suis un loup", "cri")); self.assertEqual([(r, k) for t, r, k in V.metamorphoses(ph, d) if t > 5], [("b", "loup")])
        self.assertEqual(V.special(["Ho ho ho ! Joyeux Noël"]), "noel"); self.assertEqual(V.special(["je suis la mort"]), "mort"); self.assertIsNone(V.special(["je suis fatigué", "mort de rire"]))

    def test_ia_jamais_de_nom_inconnu(self):
        import ecrire, reseau
        vrai = ecrire._appel, reseau.ia_disponible, reseau.claude
        try:
            reseau.ia_disponible = lambda: True; reseau.claude = lambda *a, **k: None
            ecrire._appel = lambda *a, **k: {"geants": [{"t": 1, "nom": "loups"}, {"t": 2, "nom": "inconnu"}, {"t": 99, "nom": "loups"}], "lieux": [{"t": 1, "nom": "foret"}], "faits": [], "fin": "vert"}
            os.environ["SPECTACLE_IDEES"] = "1"; I = V._ia([dict(deb=0, texte="x")], 10); self.assertEqual(I["geants"], [(1.0, "loups")]); self.assertIsNone(I["fin"])
            ecrire._appel = lambda *a, **k: None; self.assertEqual(V._ia([dict(deb=0, texte="x")], 10).get("geants"), [])
            def panne(*a, **k): raise OSError("réseau")
            ecrire._appel = panne; self.assertEqual(V._ia([dict(deb=0, texte="x")], 10), {})
        finally: ecrire._appel, reseau.ia_disponible, reseau.claude = vrai; os.environ.pop("SPECTACLE_IDEES", None)


class FauxAmis(unittest.TestCase):
    def test_expressions(self):
        """Une expression toute faite ne fait apparaître ni train, ni vache, ni forêt ; le vrai mot, si."""
        def g(t, d, k): return bool(V.instants(dict(deb=0, fin=2, texte=t), d[k][1]))
        A, L, O = C.APPARITIONS, C.LIEUX, C.OBJETS
        for t, d, k in (("T'es en train de me mentir", A, "train"), ("Oh la vache !", A, "vache"), ("Tu bois quoi ?", L, "foret"), ("Du coup je viens", O, "gants_boxe"), ("Tu tombes bien", L, "cimetiere"),
                        ("Fais-moi confiance", A, "bague"), ("Ferme ta gueule", L, "campagne"), ("Je suis à Paris.", L, "casino"), ("Passe l'aspirateur", A, "bateau"), ("Ça sort de là", O, "baguette_magique")): self.assertFalse(g(t, d, k), t)
        for t, d, k in (("Le train arrive", A, "train"), ("On vit à la ferme", L, "campagne"), ("Dans les bois", L, "foret"), ("Une photo de toi bébé", O, "photo_bebe"), ("Le tribunal a tranché", L, "tribunal")): self.assertTrue(g(t, d, k), t)

    def test_parent_present(self):
        ph, d = dialogue(*[("a", "bla bla bla bla", "neutre")] * 2, ("b", "Je vais le dire à maman", "neutre"), ("a", "bla bla", "neutre")); self.assertIn("maman", [x[2] for x in V.partition(ph, d, ia=False)["geants"]])
        ph, d = dialogue(("a", "Maman, tu m'entends", "neutre"), ("b", "bla bla bla", "neutre"), ("a", "Je t'aime maman.", "neutre")); self.assertNotIn("maman", [x[2] for x in V.partition(ph, d, ia=False)["geants"]])


class PasDeClignotement(unittest.TestCase):
    def test_flashs(self):
        """Personnes sensibles : jamais plus de 3 éclairs par seconde, quel que soit l'effet (la clarté de l'image ne fait pas d'allers-retours)."""
        f = Dessinateur("test_image_et_repli").film(120); f.P["coups"] = [1.0]
        for k in ("eclair", "gyrophare", "electricite"):
            f.P["faits"] = [(1.0, 4.0, k, 1.0)]; L = [float(f.image(1 + i / 15, 0)[::8, ::8].mean()) for i in range(16)]
            sens, tours, ref = 0, 0, L[0]
            for x in L[1:]:
                if abs(x - ref) >= 20:
                    s = 1 if x > ref else -1; tours += s != sens; sens = s; ref = x
                elif (x - ref) * sens > 0: ref = x
            self.assertLessEqual(tours, 4, (k, [round(x) for x in L]))


class Variantes(unittest.TestCase):
    def test_choix(self):
        """Lieu fréquent : plusieurs peintures, choix stable pour une même vidéo ; lieu inconnu : aucun choix (décor habituel gardé)."""
        vrai = S.existe; S.existe = lambda n: n in ("d_salon_1", "d_salon_v2_1", "d_salon_v3_1")
        try:
            v = {S.variante("salon", str(i)) for i in range(40)}; self.assertEqual(v, {"salon", "salon_v2", "salon_v3"}); self.assertEqual(S.variante("salon", "a"), S.variante("salon", "a")); self.assertIsNone(S.variante("vaisseau_zzz", "a"))
        finally: S.existe = vrai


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
        w = open(os.path.join(ICI, "..", ".github", "workflows", "emission.yml"), encoding="utf-8").read(); self.assertIn("SPECTACLE: ${{ vars.SPECTACLE || '1' }}", w)
        self.assertIn('data-var="SPECTACLE" data-def="1"', open(os.path.join(ICI, "..", "moteur", "site.py"), encoding="utf-8").read())

    def film(self, n=60, **k):
        ph, d = dialogue(("presentateur", "Je t'ai vu avec un loup", "neutre"), ("invite", "Jamais de la vie", "cri"))
        def piste(role, sc, i):
            x = 250 if role == "presentateur" else 830; R = 180.; cou = 1500 - 2.2 * R; b = [((x - 60, cou + 20), (x - 80, cou + 120), (x - 90, cou + 220)), ((x + 60, cou + 20), (x + 80, cou + 120), (x + 90, cou + 220))]
            import marionnette as M
            pose = dict(M.pose_neutre() if hasattr(M, "pose_neutre") else {}, x=x, y=1500., s=1.25, sq=0., tilt=2., bras_g=(-20, -10), bras_d=(20, 10), bouche=.5 * (i % 7 < 4), emo="neutre" if i < 30 else "cri", t=i / 30, _ech=1.)
            return dict(pose=pose, vu=True, tc=(x, cou - .86 * R), R=R, x=x, cou=cou, y=1500., bras=b, tilt=2., bouche=.5 * (i % 7 < 4), viseme="A", regard=(.2, 0), cl=0., src=0., rg=0., tq=0., e="neutre", sueur=False, larme=False, mains=("ouverte", "poing"))
        F = {"presentateur": dict(genre="h", age=30, cheveux="court", barbe="trois_jours", peau=(234, 186, 146)), "invite": dict(genre="f", age=28, cheveux="long", peau=(246, 205, 172))}; F["invite"].update(k)
        return S.preparer({"_spectacle_ia": {}}, 1080, 1920, 30, n, ph, list(F), {0: list(F)}, F, dict(lieux=["cuisine"], costumes={"presentateur": dict(haut="tshirt"), "invite": dict(haut="chemise")}), {0: np.full((1920, 1080, 3), 120, np.uint8)}, piste, journal=lambda m: None)

    def test_image_et_repli(self):
        f = self.film(); a = f.sure(1.0, 0); self.assertEqual((a.shape, a.dtype), ((1920, 1080, 3), np.uint8)); self.assertGreater(a.std(), 15); np.testing.assert_array_equal(a, f.sure(1.0, 0))   # même image sur toutes les machines
        b = f.sure(1.0 + 1 / 30, 0); self.assertLess(np.abs(a.astype(int) - b).mean(), 12)                                                      # pas de saccade d'une image à l'autre
        f.places = None; self.assertIsNone(f.sure(1.0, 0))                                                                                      # panne : style actuel, jamais de plantage

    def test_les_personnages_sont_ceux_de_la_chaine(self):
        """22 décembre 2026 : l'auteur a refusé les personnages peints ; ce sont les croquis habituels, au même trait, qui jouent."""
        import perso_croquis as PC
        self.assertTrue(S.CROQUIS); f = self.film(); p = f.persos["invite"]; self.assertIsInstance(p, S.PersoCroquis); o = np.zeros((1920, 1080, 4), np.float32); p.dessine(o, 20, 20 / 30)
        im = np.full((1920, 1080, 3), 255, np.uint8); PC.dessiner(im, p.F, dict(p.poses[20])); v = o[..., :3] + 1 - o[..., 3:]; self.assertLess(np.abs(v * 255 - im).max(), 12)   # même dessin, au pixel près
        y = [q["y"] - q["s"] * 100 * (1 + q["sq"]) for q in p.poses]; self.assertLess(np.abs(np.diff(y)).max(), 14)                                  # le ressort reste souple

    def test_je_suis_un_loup_c_est_lui_qui_change(self):
        f = self.film(); a, b = f.persos["presentateur"], None; b = S.PersoCroquis("presentateur", a.F, [dict(pose=q, vu=True, R=a.R) for q in a.poses], f.P, 30, mue="loup"); z = []
        for p in (a, b): o = np.zeros((1920, 1080, 4), np.float32); p.dessine(o, 20, .7); z.append(o)
        self.assertGreater(z[1][..., 3].sum(), z[0][..., 3].sum() * 1.05); self.assertTrue(np.isfinite(z[1]).all())

    def test_personnages_peints_encore_possibles(self):
        S.CROQUIS = False
        try: self.assertIsInstance(self.film().persos["invite"], S.Perso)
        finally: S.CROQUIS = True

    def test_animal_qui_parle_style_actuel(self): self.assertIsNone(self.film(espece="chat"))


if __name__ == "__main__": unittest.main()
