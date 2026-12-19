"""Audit des 10 vidéos de la nuit du 19 décembre 2026 : répliques sur le mauvais personnage."""
import os, sys, unittest, unittest.mock
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "moteur"))
import tests.commun  # noqa: F401


def _vigs(seq, pas=0.2):
    """Vignettes de deux plans de caméra (A : sombre, B : clair) selon une suite de (plan, durée)."""
    A = np.full((28, 16, 3), 0.2, np.float32); B = np.full((28, 16, 3), 0.8, np.float32)
    out, t = [], 0.0
    for plan, d in seq:
        for _ in range(int(round(d / pas))):
            out.append((round(t, 3), (A if plan == "A" else B) + np.random.default_rng(int(t * 10)).normal(0, 0.002, A.shape).astype(np.float32)))
            t += pas
    return out


class TestPlansParole(unittest.TestCase):
    def _sk(self, roles, cert=90):
        reps, t = [], 0.0
        for p in roles:
            reps.append({"p": p, "t": "Bonjour.", "_deb": t + 0.1, "_fin": t + 1.9, "_certitude": cert}); t += 2.0
        return {"repliques": reps, "doublage": {}}

    def test_champ_contrechamp_corrige(self):
        import plans_parole as PP
        vrai = ["presentateur", "invite"] * 6
        faux = list(vrai); faux[3] = "presentateur"                         # une réplique sur le mauvais personnage
        sk = self._sk(faux)
        sk["repliques"][3]["_certitude"] = 40
        vigs = _vigs([("A" if p == "presentateur" else "B", 2.0) for p in vrai])
        n = PP.appliquer(sk, None, journal=lambda m: None, vigs=vigs)
        self.assertEqual(n, 1)
        self.assertEqual([r["p"] for r in sk["repliques"]], vrai)
        self.assertTrue(sk["repliques"][3]["_plan_ok"])

    def test_un_seul_plan(self):
        import plans_parole as PP
        sk = self._sk(["presentateur", "invite"] * 6)
        self.assertEqual(PP.appliquer(sk, None, journal=lambda m: None, vigs=_vigs([("A", 24.0)])), 0)

    def test_jamais_contre_l_auteur_et_coupe(self):
        import plans_parole as PP
        vrai = ["presentateur", "invite"] * 6
        faux = list(vrai); faux[3] = "presentateur"
        sk = self._sk(faux); sk["repliques"][3]["_auteur"] = True
        vigs = _vigs([("A" if p == "presentateur" else "B", 2.0) for p in vrai])
        self.assertEqual(PP.appliquer(sk, None, journal=lambda m: None, vigs=vigs), 0)
        os.environ["PLANS_PAROLE"] = "0"
        try: self.assertEqual(PP.appliquer(self._sk(faux), None, journal=lambda m: None, vigs=vigs), 0)
        finally: os.environ.pop("PLANS_PAROLE")

    def test_montage_sans_lien(self):
        import plans_parole as PP
        roles = ["presentateur", "invite"] * 6
        sk = self._sk(roles)
        vigs = _vigs([("A" if k % 3 else "B", 2.0) for k in range(12)])   # plans sans rapport avec qui parle
        self.assertEqual(PP.appliquer(sk, None, journal=lambda m: None, vigs=vigs), 0)

    def test_mots_et_coupe_au_blanc(self):
        """19 décembre au soir (« Généalogie ») : seuls les instants où l'on parle comptent, et une réplique dite pendant les plans de
        deux personnages, avec un blanc entre les deux, est coupée (« Maman s'appelle comment » / « Maman. »)."""
        import plans_parole as PP
        vrai = ["presentateur", "invite"] * 6
        sk = self._sk(vrai, cert=95)
        mots = lambda l: [[w, a, b] for w, a, b in l]
        r = sk["repliques"][4]                                              # 8,1-9,9 s : plan A, puis B à partir de 9,0 s
        r.update(t="Maman s'appelle comment Maman.", _deb=8.1, _fin=9.9,
                 _mots=mots([["Maman", 0.0, 0.2], ["s'appelle", 0.25, 0.5], ["comment", 0.5, 0.7], ["Maman.", 1.1, 1.6]]))
        r2 = sk["repliques"][6]                                             # 12-14 s, plan A ; un « Et » étiré sur un plan B
        r2.update(p="invite", _certitude=45, t="Non papa c'est mon fils. Et moi je suis quoi", _deb=12.0, _fin=13.95,
                  _mots=mots([["Non", 0.0, 0.1], ["papa", 0.1, 0.25], ["c'est", 0.25, 0.35], ["mon", 0.35, 0.45], ["fils.", 0.45, 0.6],
                              ["Et", 0.65, 1.4], ["moi", 1.45, 1.55], ["je", 1.55, 1.65], ["suis", 1.65, 1.8], ["quoi", 1.8, 1.95]]))
        seq = [("A" if p == "presentateur" else "B", 2.0) for p in vrai]
        seq[4] = ("A", 0.9); seq.insert(5, ("B", 1.1))
        seq[7] = ("A", 0.6); seq.insert(8, ("B", 0.8)); seq.insert(9, ("A", 0.6))
        vigs = _vigs(seq, pas=0.1)
        sk["doublage"]["decoupage"] = [{"repliques": [4, 5, 6]}]
        n = PP.appliquer(sk, None, journal=lambda m: None, vigs=vigs)
        self.assertEqual(n, 2)
        R = sk["repliques"]
        self.assertEqual(len(R), 13)
        self.assertEqual((R[4]["p"], R[4]["t"]), ("presentateur", "Maman s'appelle comment"))
        self.assertEqual((R[5]["p"], R[5]["t"]), ("invite", "Maman."))
        self.assertAlmostEqual(R[5]["_deb"], 9.2, places=2)
        self.assertEqual(R[7]["p"], "presentateur")                         # la réplique au « Et » étiré : l'image la donne au plan A
        self.assertEqual(sk["doublage"]["decoupage"][0]["repliques"], [4, 5, 6, 7])   # numéros renumérotés

    def test_pas_de_coupe_sans_blanc(self):
        import plans_parole as PP
        vrai = ["presentateur", "invite"] * 6
        sk = self._sk(vrai, cert=95)
        sk["repliques"][4].update(t="Toi t'es le fils", _deb=8.1, _fin=9.9,
                                  _mots=[["Toi", 0.0, 0.3], ["t'es", 0.3, 0.7], ["le", 0.75, 1.0], ["fils", 1.0, 1.6]])
        seq = [("A" if p == "presentateur" else "B", 2.0) for p in vrai]
        seq[4] = ("A", 0.9); seq.insert(5, ("B", 1.1))
        PP.appliquer(sk, None, journal=lambda m: None, vigs=_vigs(seq, pas=0.1))
        self.assertEqual(len(sk["repliques"]), 12)                          # jamais coupée au milieu d'une phrase


class TestFrontiere(unittest.TestCase):
    def test_pas_au_milieu_d_une_phrase(self):
        import locuteurs as L
        m = lambda w, s, e: {"w": w, "s": s, "e": e}
        self.assertFalse(L.frontiere(m("t'es", 1.0, 1.2), m("le", 1.25, 1.4)))     # « Toi t'es | le fils de papa »
        self.assertTrue(L.frontiere(m("vrai", 1.0, 1.2), m("Pas", 1.25, 1.4)))     # « C'est vrai Pas du tout » (« ? » oublié)
        self.assertTrue(L.frontiere(m("fils.", 1.0, 1.2), m("non", 1.25, 1.4)))
        self.assertTrue(L.frontiere(m("veux", 1.0, 1.2), m("quoi", 1.6, 1.8)))     # vraie pause


class TestRecoudre(unittest.TestCase):
    def test_phrase_partagee(self):
        import attribution as AT
        sk = {"repliques": [{"p": "invite", "t": "Pourquoi tu veux", "_deb": 1.0, "_fin": 1.8},
                            {"p": "presentateur", "t": "t'habiller, tu vas où ?", "_deb": 1.85, "_fin": 3.0},
                            {"p": "invite", "t": "Non, me dis pas qu'on va au", "_deb": 3.5, "_fin": 4.5},
                            {"p": "presentateur", "t": "Béluga !", "_deb": 4.55, "_fin": 5.0}]}
        self.assertEqual(AT.recoudre(sk, journal=lambda m: None), 1)
        self.assertEqual([r["p"] for r in sk["repliques"]], ["invite", "invite", "invite", "presentateur"])
        self.assertTrue(sk["repliques"][0]["_recousue"] and sk["repliques"][1]["_recousue"])   # le contrôle final ne les sépare plus

    def test_controle_final_respecte_les_phrases_recousues(self):
        src = open(os.path.join(os.path.dirname(__file__), "..", "moteur", "verif_finale.py"), encoding="utf-8").read()
        i = src.index("def voix_dessin"); self.assertIn('a.get("_recousue")', src[i:i + 3000])

    def test_auteur_et_pause(self):
        import attribution as AT
        sk = {"repliques": [{"p": "invite", "t": "Pourquoi tu veux", "_deb": 1.0, "_fin": 1.8},
                            {"p": "presentateur", "t": "t'habiller ?", "_deb": 1.85, "_fin": 3.0, "_auteur": True},
                            {"p": "invite", "t": "Et puis", "_deb": 3.5, "_fin": 4.0},
                            {"p": "presentateur", "t": "voilà.", "_deb": 4.8, "_fin": 5.2}]}
        self.assertEqual(AT.recoudre(sk, journal=lambda m: None), 0)

    def test_plan_de_la_seconde_moitie(self):
        import attribution as AT
        sk = {"repliques": [{"p": "invite", "t": "Oui, je suis ta", "_deb": 1.0, "_fin": 1.8},
                            {"p": "presentateur", "t": "mère.", "_deb": 1.85, "_fin": 2.3, "_plan_ok": True}]}
        AT.recoudre(sk, journal=lambda m: None)
        self.assertEqual(sk["repliques"][0]["p"], "presentateur")


class TestBranchements(unittest.TestCase):
    def test_ecoute_et_version(self):
        ici = os.path.join(os.path.dirname(__file__), "..", "moteur")
        src = open(os.path.join(ici, "doublage.py"), encoding="utf-8").read()
        self.assertEqual(src.count('__import__("plans_parole").appliquer'), 2)   # 1re écoute et vidéo refaite
        self.assertEqual(src.count('__import__("attribution").recoudre'), 2)
        import pre_ecoute
        self.assertIn("plans_parole.py", pre_ecoute.FICHIERS_ECOUTE)          # la réserve réécoute ses sons
        import equipe
        self.assertIn("empreintes", equipe.hauteur_finale.__code__.co_varnames)


if __name__ == "__main__":
    unittest.main()


class TestNomUnique(unittest.TestCase):                                    # deux fabrications en parallèle, même minute
    def test_reservation(self):
        import nom_video as NV
        pris = {"2026-12-19_14h18_emission.mp4"}
        deja = set()
        def reserver(n):
            if n in deja: return False
            deja.add(n); return True
        a = NV.choisir("2026-12-19", "14h20", pris, reserver)
        b = NV.choisir("2026-12-19", "14h20", pris, reserver)              # l'autre fabrication, même minute
        self.assertEqual(a, "2026-12-19_14h20_emission"); self.assertEqual(b, "2026-12-19_14h20_emission2")
        self.assertEqual(NV.choisir("2026-12-19", "14h18", pris, reserver), "2026-12-19_14h18_emission2")

    def test_sans_github(self):
        import nom_video as NV
        with unittest.mock.patch.dict(os.environ, {"GITHUB_RUN_ID": "1234"}):
            n = NV.choisir("2026-12-19", "14h20", set(), lambda n: None)
        self.assertEqual(n, f"2026-12-19_14h20_emission{1234 % 89 + 2}")
        with unittest.mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("GITHUB_RUN_ID", None)
            self.assertEqual(NV.choisir("2026-12-19", "14h20", set(), lambda n: None), "2026-12-19_14h20_emission")


class TestAuditComplet19(unittest.TestCase):
    """Audit complet du 19 décembre 2026 (code, site, robots, données)."""
    def _reps(self):
        reps, t = [], 0.0
        for k in range(8):
            p = "presentateur" if k % 2 == 0 else "invite"
            mots = [["Oui", 0.0, 0.3], ["ou", 0.3, 0.5], ["non", 0.5, 0.9]] if k == 3 else [["Bonjour", 0.0, 0.5], ["toi", 0.5, 0.9]]
            reps.append({"p": p, "t": " ".join(m[0] for m in mots), "_deb": t, "_fin": t + 1.0, "_mots": mots, "_certitude": 90}); t += 2.0
        return reps

    def test_sous_titres_pas_des_noms(self):
        import verif_finale as V
        reps = self._reps()
        et = [[6.0, 7.0, "OUI OU NON"], [6.0, 7.0, "OUI OU NON"], [1.0, 1.5, "Quand ton copain te"], [3.0, 3.5, "HEURe?"],
              [0.0, 1.0, "Cupidon"], [4.0, 5.0, "Cupidon"]]
        g = {e[2] for e in V.etiquettes_fiables(et, reps, journal=lambda m: None)}
        self.assertEqual(g, {"Cupidon"})                                   # prononcé, morceau de phrase, « ? » : retirés
        trop = [[float(k), k + 0.5, f"Nom{k}x"] for k in range(6)]
        self.assertEqual(V.etiquettes_fiables(trop, reps, journal=lambda m: None), [])

    def test_noms_qui_contredisent_tout(self):
        import verif_finale as V
        reps = self._reps()                                                # répliques alternées p / i
        et = [[r["_deb"], r["_fin"], "Alpha" if k < 4 else "Beta"] for k, r in enumerate(reps)]   # étiquettes sans rapport
        sk = {"repliques": reps, "doublage": {"etiquettes": et}}
        self.assertEqual(V.attribuer_par_etiquettes(sk, journal=lambda m: None), {})
        et_ok = [[r["_deb"], r["_fin"], "Alpha" if r["p"] == "presentateur" else "Beta"] for r in reps]
        reps2 = self._reps(); reps2[2]["p"] = "invite"                     # une réplique à corriger, les noms confirment le reste
        sk2 = {"repliques": reps2, "doublage": {"etiquettes": et_ok}}
        self.assertEqual(V.attribuer_par_etiquettes(sk2, journal=lambda m: None), {2: "presentateur"})

    def test_age_en_mots(self):
        import studio
        self.assertEqual(studio.age_num("enfant"), 8.0)
        self.assertEqual(studio.age_num("35 ans"), 35.0)
        self.assertEqual(studio.age_num(None), 30)
        self.assertEqual(studio.age_num("n'importe quoi", 40), 40.0)

    def test_jeu_original_valeurs_en_tableau(self):
        import jeu_original
        class J:
            def valeurs(self, role, tm): return {k: np.array([0.1, 0.2]) for k in ("sourire", "bas", "grand", "bee", "moue", "haut", "plisse", "roll", "yaw", "pitch")}
            def main(self, role, tm): return None, 0
        p = {"emo": "neutre"}
        jeu_original.appliquer(p, J(), "presentateur", 1.0, True)          # ne plante plus
        self.assertIn("tilt", p)

    def test_registre_relais_pas_des_pannes(self):
        import pannes
        for t in ["IA groq indisponible (groq 413 : Request too large for model qwen) : on passe à l'IA suivante",
                  "openrouter : openrouter 429 : Rate limit exceeded: free-models-per-day",
                  "Gemini n'a pas pu écouter (appel secondaire sauté pour garder le quota)"]:
            self.assertTrue(pannes.BANAL.search(t), t)

    def test_type_tiktok_pour_une_video_refaite(self):
        src = open(os.path.join(os.path.dirname(__file__), "..", "moteur", "principal.py"), encoding="utf-8").read()
        self.assertIn('(ANCIEN or {}).get("filiere") == "tiktok"', src)

    def test_controleur_une_fois_par_soir(self):
        src = open(os.path.join(os.path.dirname(__file__), "..", ".github", "workflows", "garde.yml"), encoding="utf-8").read()
        self.assertIn("Contrôleur du soir : déjà lancé ce soir", src)


class TestGenealogieCasting(unittest.TestCase):
    """« Généalogie » refaite le 19 décembre : la mère (« Oui je suis ta mère ») dessinée en homme, le bébé en adulte dans la fiche,
    et 11 fausses alertes « synchro » (une fillette assise à côté d'un grand debout)."""
    def _sk(self):
        R = [("presentateur", "Papa c'est mon fils."), ("invite", "Oui je suis ta mère. Et t'es mon fils."), ("presentateur", "Mon fils."),
             ("invite", "Toi, tu es le fils de papa."), ("presentateur", "Fils.")]
        return {"repliques": [{"p": p, "t": t, "_deb": 2.0 * k, "_fin": 2.0 * k + 1.5} for k, (p, t) in enumerate(R)],
                "doublage": {"meme_interprete": True}, "_hauteurs_roles": {"invite": 214, "presentateur": 336},
                "studio": {"personnages": {"invite": {"genre": "h", "age": 15, "genre_vu": "f"}, "presentateur": {"genre": "f", "age": 2}}}}

    def test_je_suis_ta_mere(self):
        import studio
        sk = self._sk()
        self.assertEqual(studio.genre_texte(sk, "invite")[0], "f")
        self.assertEqual(studio.genre_voix(sk, "invite", sk["studio"]["personnages"]["invite"]), "f")

    def test_fiche_parent_et_enfant(self):
        import fiche_tournage as FT
        sk = self._sk()
        F = {"personnages": {"invite": {"genre": "h", "age": 10}, "presentateur": {"genre": "f", "age": 35}}, "details": [], "animations": [], "repliques": {}, "panneaux": [], "reactions": []}
        FT.controle_regles(F, sk, FT.indices_texte(sk["repliques"]))
        self.assertEqual((F["personnages"]["invite"]["genre"], F["personnages"]["invite"]["age"]), ("f", 40))
        self.assertLessEqual(F["personnages"]["presentateur"]["age"], F["personnages"]["invite"]["age"] - 18)   # son enfant : 18 ans de moins au moins

    def test_tete_de_chacun(self):
        import verif_finale as V
        R = {"tetes_y": {0: 400.0}, "tetes_yr": {"0|presentateur": 1230.0, "0|invite": 400.0}}
        self.assertEqual(V._tete_y(R, 0, "presentateur"), 1230.0)
        self.assertEqual(V._tete_y(R, 0, "invite"), 400.0)
        self.assertEqual(V._tete_y({"tetes_y": {0: 400.0}}, 0, "presentateur"), 400.0)


class TestCoherencePersonnages(unittest.TestCase):
    """Règle du 19 décembre (moteur/coherence.py) : ce que le dialogue dit de chaque personnage passe avant la voix et l'image."""
    def _sk(self, lignes):
        return {"repliques": [{"p": p, "t": t, "_deb": 2.0 * k, "_fin": 2.0 * k + 1.5} for k, (p, t) in enumerate(lignes)], "doublage": {}}

    def test_faits(self):
        import coherence as C
        sk = self._sk([("presentateur", "Papa, c'est mon fils."), ("invite", "Oui je suis ta mère. Et t'es mon fils."),
                       ("presentateur", "Mon fils."), ("invite", "Oui, je suis ta mère.")])
        F = C.faits(sk)
        self.assertEqual(F["invite"]["genre"], "f")                        # « Papa, c'est mon fils » ne l'appelle pas « papa »
        self.assertEqual(F["presentateur"]["genre"], "h")
        B = C.bornes_age(F, {"invite": 15, "presentateur": 35})
        self.assertGreaterEqual(B["invite"][0], 30)
        self.assertLessEqual(B["presentateur"][1], 12)

    def test_appel_vrai_ou_non(self):
        import coherence as C
        F = C.faits(self._sk([("presentateur", "Papa, tu viens manger ?"), ("invite", "J'arrive."), ("presentateur", "Merci papa.")]))
        self.assertEqual(F["invite"]["votes"]["h"], 2)                      # deux vrais appels (force 1 chacun) : pas encore décidé
        self.assertIsNone(F["invite"]["genre"])
        F2 = C.faits(self._sk([("presentateur", "Le papa de Léo est là."), ("invite", "Ah bon.")]))
        self.assertEqual(F2["invite"]["votes"]["h"], 0)

    def test_controle_final_et_correction(self):
        import verif_finale as V
        sk = self._sk([("presentateur", "Papa c'est mon fils."), ("invite", "Oui je suis ta mère. Et t'es mon fils.")])
        R = {"fiches": {"invite": {"genre": "h", "age": 15}, "presentateur": {"genre": "f", "age": 35}}}
        pts = V.coherence_personnages(sk, R)
        self.assertTrue(pts and all(p["grave"] for p in pts))
        faits = V.appliquer_voix(sk, pts)
        self.assertEqual(sk["_casting_auteur"]["invite"]["genre"], "f")
        self.assertEqual(sk["_casting_auteur"]["invite"]["age"], "adulte")
        self.assertEqual(sk["_casting_auteur"]["presentateur"]["genre"], "h")
        self.assertTrue(faits)
        sk2 = dict(sk, _casting_auteur={"invite": {"genre": "h"}})          # jamais contre l'auteur
        self.assertFalse([p for p in V.coherence_personnages(sk2, R) if (p.get("genre") or {}).get("role") == "invite"])

    def test_interrupteur(self):
        import coherence as C
        os.environ["COHERENCE"] = "0"
        try: self.assertEqual(C.faits(self._sk([("invite", "Je suis ta mère."), ("presentateur", "Oui.")])), {})
        finally: os.environ.pop("COHERENCE")
