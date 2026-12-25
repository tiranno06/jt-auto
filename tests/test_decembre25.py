"""Améliorations du 25 décembre 2026 : « qui parle » (rejouées, timbre), écoute complète, contrôles remplacés, jury honnête, réactions, noms neutres."""
import json, os, re, shutil, subprocess, sys, unittest
from unittest import mock
import numpy as np
RACINE = os.path.join(os.path.dirname(__file__), "..")
sys.path[:0] = [os.path.join(RACINE, "moteur"), os.path.dirname(__file__)]
import tests.commun  # noqa: F401


def _lire(n):
    with open(os.path.join(RACINE, "moteur", n), encoding="utf-8") as f: return f.read()


class TestNoms(unittest.TestCase):
    CAS = {"la bouche de l'invitée bouge": "la bouche de Personnage 2 bouge", "réplique de presentateur": "réplique de Personnage 1",
           "c'est la voix du présentateur, pas de l'envoyée": "c'est la voix de Personnage 1, pas de Personnage 3",
           "sous-titre « il invite sa copine »": "sous-titre « il invite sa copine »", "il invite sa copine": "il invite sa copine"}

    def test_clair(self):
        import noms_roles as N
        for a, b in self.CAS.items(): self.assertEqual(N.clair(a), b)

    @unittest.skipUnless(shutil.which("node"), "node absent")
    def test_site_meme_resultat(self):
        import site as _s  # noqa: F401
        js = re.search(r"const clair=t=>.*?\.join\(\"\"\);", _lire("site.py"), re.S).group(0)
        out = subprocess.run(["node", "-e", js + f"console.log(JSON.stringify({json.dumps(list(self.CAS))}.map(clair)))"], capture_output=True, text=True, timeout=30)
        self.assertEqual(json.loads(out.stdout), list(self.CAS.values()), out.stderr[-300:])

    def test_masque_aller_retour(self):
        import noms_roles as N
        self.assertEqual(N.demasque({"qui": "perso2", "champ": "personnages.perso1.tenue", "perso3": [1, "superperso1x"]}),
                         {"qui": "invite", "champ": "personnages.presentateur.tenue", "envoyee": [1, "superperso1x"]})


class TestJury(unittest.TestCase):
    def test_note_honnete(self):
        import qualite as Q
        sk = {"repliques": [{"p": "invite", "_certitude": 20}] * 10 + [{"p": "presentateur"}] * 20}
        q = dict(note=10.0, axes={k: 7.5 for k in "abcd"}, source="ia"); Q.note_honnete(q, sk)
        self.assertEqual((q["note"], q["note_jury"]), (6.0, 10.0)); Q.note_honnete(q, {"repliques": []}); self.assertEqual(q["note"], 8.2)   # recalculée, jamais cumulée
        q = dict(note=8.0, axes={}, source="ia"); Q.note_honnete(q, {}, [{"grave": True}] * 2); self.assertEqual(q["note"], 7.0)
        with mock.patch.dict(os.environ, {"JURY_HONNETE": "0"}): self.assertEqual(Q.note_honnete(dict(note=10.0), sk)["note"], 10.0)

    def test_points_rendus_une_fois(self):
        import qualite as Q
        v = {"note": 7.0}; Q.rendre_points(v, 3); self.assertEqual(v["note"], 7.8); Q.rendre_points(v, 0); self.assertEqual(v["note"], 7.8)


class TestPublicationSure(unittest.TestCase):
    def test_pas_seule_avec_un_defaut(self):
        import publication_auto as P
        H = [dict(fichier=f"{i}.mp4", publie=None, publier_auto=True, **x) for i, x in enumerate([{"confiance": 90}, {"confiance": 64}, {"confiance": 90, "a_verifier": [{"grave": True}]}])]
        with mock.patch.dict(os.environ, {"PUBLI_NON": ""}):
            self.assertEqual(P.file_attente("", H), ["0.mp4"]); self.assertEqual(P.file_attente("1.mp4", H), ["1.mp4", "0.mp4"])   # coché par l'auteur : gardé
        self.assertIn("autoOk(v)&&v.fichier", _lire("site.py"))


class TestEcouteComplete(unittest.TestCase):
    def _joue(self, texte, entendu, seule, **env):
        import doublage, verif_finale as V
        q = {"i": 0, "p": "invite", "deb": 1.0, "fin": 2.0, "texte": texte}; out = []
        with mock.patch.object(doublage, "isolee", return_value=seule):
            return V._reecouter("x.wav", [(q, V._nu(entendu), env.get("r", .4))], out, env.get("ecrit", False)), out

    def test_confirme(self): self.assertEqual(self._joue("Je pars demain matin.", "je parle de main", "Je pars demain matin"), ([], []))

    def test_corrige_si_deux_ecoutes_d_accord(self):
        reste, out = self._joue("Je mange une pomme verte.", "je mange une poire verte", "Je mange une poire verte")
        self.assertEqual(reste, []); self.assertEqual(out[0]["texte"]["t"], "Je mange une poire verte.")
        reste, out = self._joue("Je mange une pomme verte.", "je mange une poire verte", "Je mange une poire verte", ecrit=True)
        self.assertEqual(out, [])                                                        # texte écrit par le créateur : jamais changé

    def test_doute_si_desaccord(self):
        reste, out = self._joue("Je mange une pomme verte.", "il fait froid ici", "On part au ski")
        self.assertEqual((len(reste), out), (1, []))

    def test_correction_appliquee_sauf_auteur(self):
        import verif_finale as V
        for auteur in (False, True):
            r = {"p": "invite", "t": "Je mange une pomme.", "_mots": [["Je", 0, .2], ["mange", .2, .5], ["une", .5, .6], ["pomme.", .6, 1]]}
            if auteur: r["_auteur"] = True
            sk = {"repliques": [r, {"p": "presentateur", "t": "Ok."}]}
            V.appliquer_voix(sk, [{"texte": {"replique": 0, "t": "Je mange une poire.", "avant": "Je mange une pomme."}}])
            self.assertEqual(sk["repliques"][0]["t"], "Je mange une pomme." if auteur else "Je mange une poire.")
            if not auteur: self.assertEqual([m[0] for m in sk["repliques"][0]["_mots"]][-1], "poire.")


class TestTimbre(unittest.TestCase):
    def test_voix_rangees(self):
        import fil_unique as F, verif_finale as V
        reps = [{"p": ("presentateur", "invite")[k % 2], "t": "x", "_deb": 2.0 * k, "_fin": 2.0 * k + 1.5} for k in range(12)]; son = np.zeros(16000 * 24, np.float32)
        voix = lambda s, a, b: np.eye(4)[int(a // 2) % 2] + .01
        with mock.patch.object(F, "_voix", side_effect=voix):
            self.assertEqual(V.voix_rangees({"repliques": reps}, son, 16000), (1.0, []))
            faux = [dict(r) for r in reps]; faux[4]["p"] = "invite"
            p, d = V.voix_rangees({"repliques": faux}, son, 16000); self.assertLess(p, 1); self.assertEqual(d, [4])
        with mock.patch.object(F, "_voix", side_effect=lambda s, a, b: np.ones(4)): self.assertIsNone(V.voix_rangees({"repliques": reps}, son, 16000))


class TestReactionsVivantes(unittest.TestCase):
    def test_mots_forts_et_variete(self):
        import reactions_auto as RA
        self.assertEqual(RA.regle("Elle est enceinte.")[0], "mains_bouche"); self.assertEqual(RA.regle("Ça coûte mille euros.")[0], "choque")
        reps = [{"p": "a", "texte": "Alors moi je suis allé là-bas ce matin tranquillement", "scene": 0}] * 4
        p = RA.plan(reps, roles_scene={0: ["a", "b"]}); self.assertEqual(len(p), 4); self.assertGreaterEqual(len({x["reaction"] for x in p}), 3)
        with mock.patch.dict(os.environ, {"ECOUTE_VIVANTE": "0"}):
            self.assertIsNone(RA.regle("Elle est enceinte.")[0]); self.assertLessEqual(len(RA.plan(reps, roles_scene={0: ["a", "b"]})), 1)   # (le rire de fin existait déjà)

    def test_bouche_fermee_quand_il_ecoute(self):
        import humain as HU, references as R
        F = dict(HU.creer(7, genre="f", age=28), silhouette="petit")
        sombre = lambda ec: int((np.abs(R._perso(F, "joie", 0.0, {"haut": "tshirt"}, ecoute=ec).astype(int) - (95, 35, 40)).sum(-1) < 12).sum())
        self.assertGreater(sombre(False), 200); self.assertLess(sombre(True), sombre(False) // 5)   # plus d'intérieur de bouche visible


class TestRemplacants(unittest.TestCase):
    def test_fidelite_sans_gemini(self):
        import controle, ecrire, fiche_tournage as FT, reseau
        with mock.patch.object(controle, "planches", return_value=[b"x"]), mock.patch.object(reseau, "ia_disponible", return_value=True), mock.patch.object(reseau, "claude", return_value=None), \
             mock.patch.object(ecrire, "_appel", return_value={"problemes": [{"probleme": "perso2 tient un chat, jamais dit"}, {"probleme": "expression trop triste"}]}):
            r = FT._fidelite_images("v.mp4", {}, {"total": 30, "ph": []}, "Regarde ET écoute la vidéo.")
            self.assertEqual([x["probleme"] for x in r["problemes"]], ["perso2 tient un chat, jamais dit"]); self.assertTrue(r["images"])
            with mock.patch.dict(os.environ, {"FIDELITE_IMAGES": "0"}): self.assertIsNone(FT._fidelite_images("v.mp4", {}, {}, ""))

    def test_rejouee_passe_par_la_methode_unique(self):
        s = _lire("doublage.py"); i = s.index("def depuis_sketch"); self.assertIn("FIL_REJOUER", s[i:i + 9000]); self.assertIn("_mots_estimes", s[i:])

    def test_outils_d_ecoute_pour_toute_vidéo_refaite(self):
        with open(os.path.join(RACINE, ".github", "workflows", "emission.yml"), encoding="utf-8") as f: self.assertNotIn("contains(inputs.refaire, '|qui|')", f.read())
