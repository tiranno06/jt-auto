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


class TestVoixGraveEtBandeSon(unittest.TestCase):
    """22 décembre, vidéo « POV : Quand ta meuf a planté son ex » : un « C'est du passé » dit par l'homme (124 Hz) donné à la femme
    (230 Hz) par le témoin image ; et une bande son sans ses silences raccourcis, donc 9,6 s de retard à la fin."""
    def test_limage_ne_donne_jamais_une_voix_grave_a_la_femme(self):
        import verif_finale as V
        sk = _sk(VRAI, VRAI); avant = [r["p"] for r in sk["repliques"]]
        faux = _sk(VRAI, VRAI); i = next(k for k, r in enumerate(faux["repliques"]) if r["p"] == avant[0] and k > 2)
        autre = next(p for p in avant if p != avant[0]); faux["repliques"][i]["p"] = autre
        self.assertIn(i, V.attribuer_par_image(faux, journal=lambda m: None))                  # l'image déplacerait cette réplique…
        faux = _sk(VRAI, VRAI); faux["repliques"][i]["p"] = autre; faux["repliques"][i].update(_hauteur_ok=True, _grave=True)
        self.assertNotIn(i, V.attribuer_par_image(faux, journal=lambda m: None))               # … mais jamais une voix nettement grave
        self.assertEqual(faux["repliques"][i]["p"], autre)

    def test_hauteur_marque_les_voix_graves(self):
        import equipe, locuteurs, numpy as np
        reps = [{"p": "a" if k % 2 else "b", "t": "x", "_deb": float(k), "_fin": k + 0.9} for k in range(10)]; hz = [230, 120] * 5; hz[7] = 172
        t = np.arange(0, 10, 0.01); f0 = np.array([hz[min(9, int(x))] for x in t], float)
        with unittest.mock.patch.object(locuteurs, "f0_trames", lambda *a, **k: (t, f0)):
            equipe.hauteur_finale({"repliques": reps, "doublage": {"ressemblance": 0.1}}, reps, ["a", "b"], None, 16000)
        self.assertEqual([k for k, r in enumerate(reps) if r.get("_grave")], [1, 3, 5, 9])      # 172 Hz : une femme calme peut le dire

    def test_vraie_video_validee_par_l_auteur(self):
        """Vraies mesures de la vidéo : hauteur puis image, dans l'ordre du robot ; chaque réplique reste à la bonne personne."""
        import copy, equipe, json, locuteurs, numpy as np, verif_finale as V
        D = json.load(open(os.path.join(os.path.dirname(__file__), "banc_image", "plante_son_ex.json"), encoding="utf-8"))
        f0 = np.array(D["f0"], float); t = D["t0"] + D["pas"] * np.arange(len(f0)); vrai = [r["p"] for r in D["repliques"]]
        def passe(regle):
            sk = {"repliques": copy.deepcopy(D["repliques"]), "doublage": {k: D[k] for k in ("vue", "vue_sources", "ressemblance")}}
            with unittest.mock.patch.object(locuteurs, "f0_trames", lambda *a, **k: (t, f0)), unittest.mock.patch.dict(os.environ, {"VOIX_GRAVE": regle}):
                equipe.hauteur_finale(sk, sk["repliques"], ["invite", "presentateur"], None, 16000, bavard=False)
            V.attribuer_par_image(sk, journal=lambda m: None); return [i for i, r in enumerate(sk["repliques"]) if r["p"] != vrai[i]]
        self.assertEqual(passe("1"), [])                                   # tout est juste
        self.assertEqual(passe("0"), [13])                                 # sans la règle : l'erreur vue par l'auteur revient

    def test_bande_son_recalee_ou_refusee(self):
        import tempfile, wave, doublage, numpy as np
        def piste(s):
            f = os.path.join(tempfile.mkdtemp(), "piste.wav"); n = int(s * doublage.SRM)
            with wave.open(f, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(doublage.SRM); w.writeframes(np.zeros((n, 2), np.int16).tobytes())
            return f
        dit = []; f = piste(10.0)
        self.assertEqual(doublage.piste_calee({"piste": f, "duree": 10.0}, dit.append), f); self.assertEqual(dit, [])
        g = doublage.piste_calee({"piste": piste(10.0), "duree": 7.0, "silences": [[2.0, 4.0], [6.0, 7.0]]}, dit.append)   # silences oubliés
        with wave.open(g) as w: self.assertAlmostEqual(w.getnframes() / w.getframerate(), 7.0, delta=0.01)   # exact, quelle que soit la version de ffmpeg
        self.assertEqual(len(dit), 1)
        with self.assertRaises(ValueError): doublage.piste_calee({"piste": piste(10.0), "duree": 7.0}, dit.append)           # inexplicable : jamais montée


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
