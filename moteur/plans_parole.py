"""Témoin « plans de l'original » (audit du 19 décembre 2026, remarque de l'auteur : « beaucoup de répliques ne sont pas attribuées à la
bonne personne »).

Constat sur les 10 vidéos de la nuit : les chaînes de dessins animés que nous reprenons (yan_animation0, vignianimation…) montent leurs
vidéos en CHAMP / CONTRECHAMP : quand un personnage parle, l'image le montre (gros plan sur la fille, plan large sur le boulanger ; gros
plan sur la mère, plan sur le bébé dans son lit ; le client en gris, le caissier à casquette rouge). Or le même comédien fait souvent
toutes les voix (la hauteur de la voix ne tranche pas : la mère qui s'énerve monte aussi haut que le bébé) et les témoins image
existants (visages, Light-ASD) ne lisent pas les dessins animés : « Tenez » / « Merci » inversés, « Mais papa c'est ton père » donnée
au bébé, « 45 euros, s'il te plaît » donnée au client…

Ici :
  1. l'image de l'original est lue 5 fois par seconde et réduite à une vignette ; les vignettes qui se ressemblent forment un « cadre »
     (même plan de caméra : gros plan de la fille, plan du boulanger…) ;
  2. chaque cadre est rattaché au personnage qui parle le plus souvent quand on le voit (répliques des autres témoins, pondérées par
     leur certitude) : un cadre n'est rattaché que s'il est NET (≥ 70 % du temps de parole pour un même personnage) ;
  3. le montage n'est cru que s'il est vraiment en champ / contrechamp : au moins deux cadres rattachés à deux personnages DIFFÉRENTS,
     qui couvrent la moitié du temps de parole au moins, et avec lesquels les répliques sûres sont d'accord à 75 % ;
  4. alors une réplique dite (aux trois quarts de sa durée) pendant un cadre rattaché à un autre personnage passe à ce personnage
     (jamais un choix de l'auteur, jamais plus d'un quart des répliques, 40 % quand les répliques sûres sont d'accord à 90 % : au-delà,
     c'est le montage qui ne suit pas la parole).
Une vidéo filmée en un seul plan (appel, une seule personne à l'image, plan large fixe) n'a qu'un cadre : rien ne change.
PLANS_PAROLE=0 pour couper.
"""
import os

import numpy as np

PAS = 0.2            # une image toutes les 0,2 s
SEUIL_CADRE = 0.025  # écart moyen (sur 1) entre deux vignettes d'un même cadre (mesuré : même plan < 0,012, changement de plan 0,05-0,10)
NET = 0.70           # part du temps de parole d'un personnage pour qu'un cadre lui soit rattaché
ACCORD = 0.75        # accord minimal des répliques sûres avec les cadres rattachés
COUVERTURE = 0.5     # part du temps de parole passée dans des cadres rattachés
MAX_CHANGE = float(os.environ.get("PLANS_MAX", "0.25"))    # au-delà, le montage ne suit pas la parole : on ne touche à rien


def journal(m): print(m, flush=True)


def actif():
    return os.environ.get("PLANS_PAROLE", "1") != "0"


def vignettes(video, pas=PAS):
    """[(instant, vignette 16x28 en Lab, valeurs 0-1)] de la vidéo."""
    import cv2
    c = cv2.VideoCapture(video)
    if not c.isOpened(): return []
    fps = c.get(cv2.CAP_PROP_FPS) or 25.0
    n = int(c.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    out, k = [], 0
    pas_i = max(1, int(round(fps * pas)))
    while True:
        ok = c.grab()
        if not ok: break
        if k % pas_i == 0:
            ok, im = c.retrieve()
            if ok:
                v = cv2.cvtColor(cv2.resize(im, (16, 28), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2LAB).astype(np.float32) / 255.0
                out.append((k / fps, v))
        k += 1
        if n and k > n + 2: break
    c.release()
    return out


def cadres(vigs, seuil=SEUIL_CADRE):
    """Numéro de cadre de chaque vignette (regroupement glouton par ressemblance, centres mis à jour)."""
    centres, nb, lab = [], [], []
    for _, v in vigs:
        if centres:
            d = [float(np.mean(np.abs(v - c))) for c in centres]
            j = int(np.argmin(d))
            if d[j] < seuil:
                nb[j] += 1; centres[j] = centres[j] + (v - centres[j]) / nb[j]; lab.append(j); continue
        centres.append(v.copy()); nb.append(1); lab.append(len(centres) - 1)
    return lab


def _dans(reps, temps, lab):
    """Pour chaque réplique : (cadre dominant, part de la réplique passée dans ce cadre, durée)."""
    t = np.asarray(temps)
    out = []
    for r in reps:
        try: a, z = float(r["_deb"]), float(r["_fin"])
        except (KeyError, TypeError, ValueError): out.append((None, 0.0, 0.0)); continue
        k = np.where((t >= a) & (t <= z))[0]
        if len(k) == 0:
            k = np.array([int(np.argmin(np.abs(t - (a + z) / 2)))]) if len(t) else k
        if len(k) == 0: out.append((None, 0.0, z - a)); continue
        vals, cnt = np.unique(np.asarray(lab)[k], return_counts=True)
        j = int(np.argmax(cnt)); out.append((int(vals[j]), float(cnt[j] / cnt.sum()), max(0.05, z - a)))
    return out


def rattacher(reps, dans):
    """{cadre: personnage} pour les cadres nets, et le poids total vu dans chaque cadre."""
    votes = {}
    for r, (c, part, d) in zip(reps, dans):
        p = r.get("p")
        if c is None or part < 0.6 or p in (None, "narrateur") or r.get("_hors_champ"): continue
        w = d * (0.5 + float(r.get("_certitude") if r.get("_certitude") is not None else 60) / 100)
        votes.setdefault(c, {}); votes[c][p] = votes[c].get(p, 0.0) + w
    carte = {}
    for c, v in votes.items():
        tot = sum(v.values()); p, w = max(v.items(), key=lambda kv: kv[1])
        if tot > 0 and w / tot >= NET: carte[c] = p
    return carte, votes


def appliquer(sk, video, journal=journal, vigs=None):
    """Remet les répliques sur le personnage que l'image montre (montage champ / contrechamp). Renvoie le nombre de changements."""
    if not actif() or not sk.get("repliques"): return 0
    if vigs is None:
        if not video or not os.path.exists(video): return 0
        vigs = vignettes(video)
    if len(vigs) < 10: return 0
    reps = sk["repliques"]
    roles = {r.get("p") for r in reps if r.get("p") not in (None, "narrateur") and not r.get("_hors_champ")}
    if len(roles) < 2: return 0
    lab = cadres(vigs); temps = [t for t, _ in vigs]
    if len(set(lab)) < 2: journal("  plans de l'original : un seul plan de caméra, l'image ne dit pas qui parle"); return 0
    dans = _dans(reps, temps, lab)
    carte, _v = rattacher(reps, dans)
    if len(set(carte.values())) < 2:
        journal("  plans de l'original : pas de champ / contrechamp (un seul personnage rattaché à l'image)"); return 0
    parle = [(r, c, part, d) for r, (c, part, d) in zip(reps, dans) if r.get("p") not in (None, "narrateur") and not r.get("_hors_champ")]
    tot = sum(d for *_, d in parle) or 1.0
    couv = sum(d for r, c, part, d in parle if c in carte and part >= 0.6) / tot
    sures = [(r, c) for r, c, part, d in parle if c in carte and part >= 0.6 and (r.get("_certitude") or 0) >= 80]
    accord = (sum(1 for r, c in sures if carte[c] == r.get("p")) / len(sures)) if len(sures) >= 4 else 0.0
    if couv < COUVERTURE or accord < ACCORD:
        journal(f"  plans de l'original : montage pas assez lié à la parole (couverture {couv:.0%}, accord {accord:.0%}) : rien de changé")
        return 0
    a_changer = [(i, r, carte[c]) for i, (r, (c, part, d)) in enumerate(zip(reps, dans))
                 if c in carte and part >= 0.75 and r.get("p") not in (None, "narrateur") and not r.get("_hors_champ")
                 and carte[c] != r.get("p") and not r.get("_auteur")]
    lim = MAX_CHANGE if accord < 0.9 else max(MAX_CHANGE, 0.4)            # montage très fiable : il peut corriger davantage
    if len(a_changer) > lim * len(parle):
        journal(f"  plans de l'original : {len(a_changer)} réplique(s) en désaccord, trop pour un vrai champ / contrechamp : rien de changé")
        return 0
    for i, r, p in a_changer:
        journal(f"    plans de l'original : réplique {i} (« {str(r.get('t'))[:40]} ») -> {p} (c'est lui que l'image montre)")
        r["p"] = p; r["_plan_ok"] = True; r["_certitude"] = max(int(r.get("_certitude") or 0), 85)
    for r, (c, part, d) in zip(reps, dans):                                 # les répliques que l'image confirme sont sûres
        if c in carte and part >= 0.75 and carte[c] == r.get("p"):
            r["_plan_ok"] = True; r["_certitude"] = max(int(r.get("_certitude") or 0), 85)
    sk.setdefault("doublage", {})["plans_parole"] = {"cadres": len(set(lab)), "rattaches": len(carte), "accord": round(accord, 2),
                                                     "changees": len(a_changer)}
    journal(f"  [équipe · casting voix] ✔ plans de l'original (champ / contrechamp, accord {accord:.0%}) : "
            f"{len(a_changer)} réplique(s) remise(s) sur le personnage que l'image montre")
    return len(a_changer)
