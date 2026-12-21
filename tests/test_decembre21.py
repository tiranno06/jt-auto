"""Audit du 21 décembre 2026 (remarque de l'auteur : « l'attribution des voix n'est quasiment jamais sur le bon personnage »)."""
import os, sys, unittest, unittest.mock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "moteur"))
import tests.commun  # noqa: F401


def _sk(roles_vrais, roles_robot, sources=("Gemini (vidéo entière)", "visages", "qui parle à l'image (Light-ASD)"), hauteur_ok=()):
    """Dialogue alterné de 12 répliques ; le témoin image dit la vérité (personne 0 = presentateur)."""
    reps, vue = [], []
    for k, (v, r) in enumerate(zip(roles_vrais, roles_robot)):
        a = 2.0 * k
        reps.append({"p": r, "t": f"Phrase {k}.", "_deb": a, "_fin": a + 1.6, "_certitude": 100})
        if k in hauteur_ok: reps[-1]["_hauteur_ok"] = True
        vue.append([a + 0.1, a + 1.5, 0 if v == "presentateur" else 1, 1.0])
    return {"repliques": reps, "doublage": {"vue": vue, "vue_sources": list(sources), "meme_interprete": False, "ressemblance": 0.2}}


VRAI = ["presentateur", "invite"] * 6


class TestImageForte(unittest.TestCase):
    def test_visages_passent_avant_la_hauteur(self):
        import verif_finale as V
        robot = list(VRAI); robot[1] = robot[3] = "presentateur"           # « C'est la date de notre anniversaire » : déplacée par la
        sk = _sk(VRAI, robot, hauteur_ok=(1, 3))                           # hauteur (ton calme / ton énervé pris pour deux personnes)
        self.assertTrue(V.image_forte(sk))
        out = V.attribuer_par_image(sk, journal=lambda m: None)
        self.assertEqual(out, {1: "invite", 3: "invite"})
        self.assertTrue(all(r.get("_image_ok") for r in sk["repliques"]))  # confirmées : plus aucun contrôle de hauteur n'y touche

    def test_dessin_anime_sans_visages(self):
        import verif_finale as V
        robot = list(VRAI); robot[1] = "presentateur"
        sk = _sk(VRAI, robot, sources=("Gemini (vidéo entière)", "mouvements"))
        self.assertFalse(V.image_forte(sk))
        self.assertEqual(V.attribuer_par_image(sk, journal=lambda m: None), {})   # (deux acteurs, pas de visages : rien ne change)

    def test_interrupteur(self):
        import verif_finale as V
        os.environ["IMAGE_FORTE"] = "0"
        try: self.assertFalse(V.image_forte(_sk(VRAI, VRAI)))
        finally: os.environ.pop("IMAGE_FORTE")

    def test_compte_rendu_ne_defait_pas_l_image(self):
        import verif_finale as V
        sk = _sk(VRAI, VRAI); sk["repliques"][1]["_image_ok"] = True
        V.appliquer_voix(sk, [{"qui": {"replique": 1, "role": "presentateur"}}])
        self.assertEqual(sk["repliques"][1]["p"], "invite")

    def test_voix_dessin_respecte_l_image(self):
        src = open(os.path.join(os.path.dirname(__file__), "..", "moteur", "verif_finale.py"), encoding="utf-8").read()
        self.assertIn('a.get("_auteur") or a.get("_image_ok"): continue', src)

    def test_sources_gardees(self):
        src = open(os.path.join(os.path.dirname(__file__), "..", "moteur", "doublage.py"), encoding="utf-8").read()
        self.assertIn('sk["doublage"]["vue_sources"] = _L.ETAT.get("vue_sources")', src)


class TestBarriereSynchro(unittest.TestCase):
    def test_une_seule_replique_synchro_ne_recale_pas(self):
        import deuxieme_chance as D
        e = {"a_verifier": [{"poste": "synchro", "quoi": "pendant la réplique…", "grave": True}]}
        self.assertEqual(D.barriere(e), [])
        e3 = {"a_verifier": [{"poste": "synchro", "quoi": f"r{k}", "grave": True} for k in range(3)]}
        self.assertEqual(len(D.barriere(e3)), 3)
        e_att = {"a_verifier": [{"poste": "attribution", "quoi": "29 %", "grave": True}]}
        self.assertEqual(len(D.barriere(e_att)), 1)                        # les autres défauts mesurés recalent toujours


class TestPasDePersonnageObjet(unittest.TestCase):
    def test_casting_d_un_objet_ignore(self):
        import remarque, qualite
        sk = {"repliques": [{"p": "presentateur", "t": "Salut."}, {"p": "invite", "t": "Salut."}], "studio": {"personnages": {}}}
        corr = [{"type": "casting", "role": "ordinateur", "age": 30}, {"type": "casting", "role": "invite", "age": 30}]
        with unittest.mock.patch.object(remarque, "interpreter", return_value=({}, corr)), \
             unittest.mock.patch.object(qualite, "corriger", side_effect=lambda sk_, c: [x["role"] for x in c]) as m:
            remarque.appliquer(sk, "rapport", memoriser=False)
        self.assertEqual([x["role"] for x in m.call_args[0][1]], ["invite"])


class TestHauteurOubliee(unittest.TestCase):
    def test_etat_remis_a_zero(self):
        import locuteurs, numpy as np
        locuteurs.ETAT["hauteurs"] = {0: 102, 1: 235}                       # (son précédent de la réserve)
        try: locuteurs.temoin_hauteur([], np.zeros(16000, np.float32), 16000, lambda m: None)
        except Exception: pass
        self.assertNotIn("hauteurs", locuteurs.ETAT)
