# Consignes du projet (préférences de l'auteur de la chaîne @petitsdramas)

À respecter pour toute modification du robot vidéo. **Le détail de chaque choix, les mesures et les leçons sont dans `docs/historique.md`**
(copie intégrale des anciennes consignes) : y chercher le nom du fichier ou du réglage AVANT de modifier une partie. Tous les
interrupteurs (`REGLAGE=0`) : `docs/interrupteurs.md` (refait par `python moteur/interrupteurs.py`). Sketchs : `docs/archives_sketchs.md`.

## Règles absolues
- **CRÉDITS DES AUTEURS : INTERDICTION DE MODIFICATION.** La ligne « 🎧 Son original : @créateur » (texte, place, fabrication,
  publication, tout le code qui la touche) ne se change JAMAIS.
- **On ne travaille QUE sur la filière « Sons TikTok »** (11 novembre 2026). Sketchs, émissions, personnages Jojo / Kévin / Lila,
  styles toon et marionnettes, voix de synthèse, vitrine, bêtisier : masqués ou coupés, pas effacés ; on n'y touche pas, on ne les
  propose pas. (« presentateur », « invite », « envoyee », « eleve » = noms internes des personnages : jamais montrés à une IA ni à l'écran :
  passer par `noms_roles.py`, « Personnage 1, 2, 3 ».)
- **Répondre et documenter en français simple.** L'auteur n'est pas développeur.
- **Jamais de vidéo supprimée, refaite ou publiée sans l'accord de l'auteur** (sauf ce que les robots font déjà). Une vidéo refaite
  REMPLACE toujours l'ancienne (pas de doublon), sauf si l'ancienne est déjà sur TikTok.
- **Budget** : meilleure qualité avec les outils actuels ; pas d'abonnement ni de modèle plus cher ; Modal 30 $ / mois au plus ; chaque
  outil payant a un repli gratuit et la vidéo sort quoi qu'il arrive. Pas de 3D. Pas de poids non officiels ni de fichiers pouvant
  cacher du code. Clés seulement dans les secrets GitHub.
- **Un choix de l'auteur (« Corriger qui parle », « Changer les personnages », « Dis ce qui ne va pas ») passe avant tout le reste.**

## Avant de modifier le code
- Chaque amélioration : un interrupteur, un repli, un test ; un paragraphe COURT ici si une règle change, le détail dans `docs/historique.md`.
- Tests : `python -m unittest discover -s tests` (~4 min ; possible par fichier, 4 à la fois). Ils modifient `episodes/` : `git checkout episodes`
  ensuite ; ne jamais committer `episodes/alertes.json`.
- **Toute modification de « qui parle » passe d'abord par `python moteur/banc_fil.py`** (27 vraies vidéos, 96 % de la parole au bon
  personnage ; le test refuse une baisse) et `moteur/banc_voix.py`. Une vérité tirée de l'image seule est fausse quand la caméra montre
  celui qui ÉCOUTE. **Ne plus empiler de contrôle qui décide seul** : ajouter un témoin à la méthode unique.
- Dessin : comparer les images BRUTES avant / après (`PYTHONHASHSEED=0`, empreinte de `cartoon._image_octets`) : l'encodeur vidéo, lui,
  varie d'un lancement à l'autre. Changement voulu : `python moteur/references.py --refaire`, puis regarder les images.
- Workflows : `vars.X != '0'` est FAUX si le réglage n'existe pas -> écrire `(vars.X || '1') != '0'`. Un « : » dans un nom d'étape = guillemets.
- Erreur attrapée = `pannes.avale(e)`, jamais `except: pass`. Bibliothèques figées dans `contraintes.txt` (sauf yt-dlp).

## Le chemin d'une vidéo
1. **Trouver le son** : `profils_tiktok.py` (profils suivis, note de potentiel, déjà utilisé, déjà repris ailleurs, liste noire),
   `eclaireur.yml` (toutes les 3 h, liste de candidats), `decouverte.py` (nouveaux créateurs, créateurs d'origine), `concurrence.py`.
   Jamais deux fois le même son (registre « pris_ » de la release « sons-prets ») ; un son écarté est retenu 30 jours (« ecarte_ »).
2. **Écouter** : `pre_ecoute.py` (réserve de RESERVE_SONS = 6 sons, toutes les 2 h ; sa version = empreinte de `FICHIERS_ECOUTE`, une écoute
   plus ancienne est refaite ; si seuls les fichiers `LEGERS` ont changé, elle est remise à jour en quelques secondes) ou en direct dans `doublage.preparer`. Au tirage : trop de musique (≥ 50 %) écarté AVANT la longue écoute ;
   « qui parle » incertain plus de 15 % du temps = écarté (`doublage.mal_compris`), comme une écoute ratée ou 6 personnes et plus à l'image (`SON_INEXPLOITABLE`). Un lien collé à la main n'est jamais refusé.
   Voix isolée (Demucs), deux transcriptions + une 3e pour départager, calage de chaque mot ; chaque phrase différente ou bizarre
   est relue avec toutes les écoutes (`mots_justes.py` ; jamais un mot que personne n'a entendu ; écoute Cohere en plus, `COHERE_NANO`) ; **si le créateur a écrit ses sous-titres,
   son texte fait foi** (`ocr.ecrit_fait_foi`), sauf mal lu à l'image (mots absents du dictionnaire, `ECRIT_CONTROLE`).
3. **Qui parle** : anciens témoins (empreintes, hauteur, visages, Light-ASD, Gemini, dialogue : `equipe.py`, `attribution.py`,
   `plans_parole.py`) puis **`fil_unique.py` décide EN DERNIER** (plan de caméra + voix + avis précédents, phrase par phrase, et nombre de
   personnages ; deux personnes dans le MÊME cadre = séparées par le côté qui bouge, `FIL_COTES` ; presque tout au même alors qu'on en voit deux = doute, `SEUL_A_PARLER` ; deux plans qui se répondent 4 fois ou plus = deux personnes, `FIL_ECHANGES` ; plan à deux = la voix choisit, `FIL_DUO` ;
   l'endroit qui bouge à l'image, seulement s'il est d'accord avec les phrases sûres, `FIL_GESTES` ; même règle pour l'écoute Nemotron, `NEMOTRON`). Un seul plan fixe : les deux voix décident si elles sont nettement différentes (`FIL_FIXE`) ; un personnage
   presque muet qui a la voix d'un autre = la même personne (`FIL_FANTOME`). Muette si voix trop proches, plus de 4 personnes ou correction de l'auteur.
   Une vidéo rejouée ou « juste le décor » y passe aussi (`FIL_REJOUER`). 6 plans ou plus : témoins lents / payants sautés.
   Voix hors champ ou écho = sous-titre sans personnage. Jamais plus de personnes que dans l'original.
   Une voix nettement grave (≤ 150 Hz, l'autre voix étant bien plus aiguë) n'est jamais donnée à la voix aiguë par l'image (`VOIX_GRAVE`).
   La hauteur seule ne déplace plus une réplique : le timbre doit être d'accord (`HAUTEUR_SEULE=1` pour l'ancien). La bande
   son montée doit durer ce que l'écoute a mesuré, sinon recalée ou refusée (`doublage.piste_calee`) : tout essai fait à la main passe par elle.
   Puis **`relecture.py`** relit tout juste avant le dessin (points d'interrogation, mots qui sonnent pareil, fin de phrase rendue à celui qui l'a commencée ;
   l'IA propose, le son décide ; « ce n'est pas lui qui dit ça » = seulement un doute ; `RELECTURE`). Toute modification des textes passe par
   `python moteur/banc_textes.py` (0 phrase juste abîmée, le test refuse une baisse).
4. **Mettre en scène** : `fiche_tournage.py` (Gemini écoute et regarde l'original, 3 contrôles ; ce qui est DIT gagne) ; `coherence.py` (« je suis
   ta mère » passe avant la voix, l'image et l'IA) ; `studio.genre_voix` (vote homme / femme ; un homme ET une femme vus sur les portraits comptent) ; `portraits.py` (cheveux, barbe, haut… vus sur
   l'original) ; `studio.distinguer` (deux personnages jamais identiques) ; `gag_visuel.py`, `objets_tri.py` (objet gardé seulement s'il est
   dit ou sert au gag) ; `suites.py` (partie 2 = mêmes personnages et même décor).
5. **Dessiner** : `cartoon.rendre` (outils `_r_…` au niveau du module), `croquis.py` + `perso_croquis.py`, décors `decors.py` + `semi_realiste.py` ;
   dessin partagé entre machines (`dessin_partage.py`), pause / reprise (`reprise.py`), redessin partiel.
6. **Contrôler** : `verif_finale.py` (qui parle, voix et dessin, synchro, sous-titres, fidélité, karaoké), `qualite.py` (jury), `compte_rendu.py`
   (corrige tout de suite, 2 tours ; n'a pas le droit de changer qui parle, le genre ou le nombre de personnages), `deuxieme_chance.py`
   (barrière : une vidéo tirée au hasard avec un défaut grave mesuré est recalée et remplacée, 2 fois au plus). **Confiance honnête** : un
   contrôle sauté ou une parole incertaine (> 12 %) baisse la note. Un écart avec la fiche ne compte que si le dialogue
   en parle (`FAUSSES_ALERTES`). **Écoute complète** (`ECOUTE_COMPLETE`) : chaque écart entre sous-titre et voix est réécouté à part.
   La note du jury ne dépasse jamais ce qui est mesuré (`JURY_HONNETE`). Gemini muet = une autre IA contrôle sur images (`FIDELITE_IMAGES`).
7. **Publier** : `publication_auto.py` + `publier.py` (Buffer, seulement le compte @petitsdramas), `verif_envois.py` (chaque envoi relu),
   `legende.py` (description, ~15 hashtags, francophonie, phrase d'abonnement, commentaire à épingler).

## Image et montage (choix de l'auteur)
- Personnages **croquis**, décors **semi-réalistes** (peinture, rien de dessiné par-dessus), pieds vraiment posés au sol ; sans budget Modal,
  une peinture déjà payée du même genre de lieu, sinon décor dessiné. Décors neufs : 60 par mois, étalés.
- **Plan large FIXE** : tous ceux qui se parlent à l'image, aucun zoom, aucune coupe. **Un seul décor par son**, sauf appel ou visio : écran
  coupé en deux du début à la fin, chacun dans son décor (seulement si l'original le montre ou si les mots le disent).
- Image toujours nette ; pas de rires enregistrés, pas de bruitages ajoutés sur un son TikTok ; pas de figurants, de voiture ou de chute au hasard ;
  pas de saison ni de panneau inventé.
- **Le maximum de détails** (tenues, coiffures, expressions, décors), construits autour de l'audio ET de l'original : âge, genre, allure,
  émotions, gestes, réactions au bon mot. Celui qui écoute réagit bouche FERMÉE (`ECOUTE_VIVANTE`). Barbe mal rasée au plus, jamais sur un enfant.
- Cheveux hérissés, afro, bouclés ou tresses : dessinés avec du VOLUME, jamais un crâne qui a l'air chauve (`CHEVEUX_PLEINS`).
- Titre d'ouverture = accroche de l'original (30 caractères, 6 mots visés ; jamais coupée au milieu de la phrase, 60 au plus) ; 1re parole dans la 1re demi-seconde ; longs silences raccourcis ;
  sous-titres karaoké à y = 1380 (zone visible de TikTok) ; @petitsdramas et « Abonne-toi pour la suite » en haut ; question à l'écran à la fin.
- Le jury ne reproche jamais ce qui est voulu : plan fixe, vannes, rythme et durée du son d'origine, style croquis.

## Style « spectacle » (ALLUMÉ à la demande de l'auteur le 22 décembre 2026, choix « Le décor réagit » ; `SPECTACLE=0` pour revenir au style habituel)
- **Personnages croquis de la chaîne, jamais de personnages peints** (refusés par l'auteur le 22 décembre ; visages humains peints écartés : `C.HUMAINS`), plus vivants :
  gestes souples, ressort, sursaut, lumière du décor, main jamais devant la bouche de celui qui parle. Mêmes voix, textes et crédits. **Tout est construit autour des voix** au mot près
  (`spectacle_voix.py`) : décor calme / tendu / final, visions (le décor devient le lieu dont on parle), apparitions géantes, objets, effets, métamorphoses.
- Apparitions et lieux = seulement ce qui est DIT (dictionnaire) ; l'IA ne choisit plus que les effets et la couleur de fin (`SPECTACLE_IDEES`).
- Plan toujours fixe et un seul lieu par son, mais ce lieu a le droit de se transformer. Rien devant les visages. Souci = style habituel.
- Couvrir une situation de plus = une ligne dans `spectacle_catalogue.py`, puis « Peindre la panoplie » (gratuit), regarder, `spectacle_pieces.py`.

## Site et appli (`moteur/site.py`)
- L'onglet 🎵 TikTok est la page d'accueil, en menus déroulants, dans cet ordre : « 📌 Ce qu'il faut savoir aujourd'hui », vidéos à publier,
  fabrication en cours, mes vidéos, profils, un lien, lancer des vidéos, automatiques, publication… `SITE_COMPLET=1` réaffiche l'ancien site.
- Réponse immédiate aux boutons, suppression vérifiée, site reconstruit seulement pour une nouvelle vidéo, plafond 930 Mo.
- Le robot ne peut PAS changer les réglages (variables GitHub) : l'auteur le fait sur le site.

## Publication
- Une vidéo mise en file par le ROBOT ne part que sans défaut grave et avec une confiance de 75 ou plus (`AUTO_SUR`) ; cochée par l'auteur : toujours.
- Essai « son officiel » (5 vidéos publiées à la main) : menu 🧪 de l'onglet TikTok, suivi tout seul.
- File « À publier » (PUBLI_FILE) ; deux vidéos par jour si PUBLI_DEUX : heure de France + 22 h 30 pour la francophonie ; jamais deux fois de suite le
  même créateur ni le même lieu ; son récent qui monte et vidéo qui décolle passent devant ; son long = deux parties.
- Descriptions pour toute la francophonie, sans lien, sans #france / #fyp ; hashtags à risque retirés ; un thème
  (#prof, #couple…) seulement si la vidéo en parle vraiment (`THEMES_STRICTS`) ; question jamais répétée sur 12 vidéos (`VARIER_QUESTION`).
- Gros mots masqués à l'écran et dans la description (`MASQUER_GROS_MOTS`), jamais dans la voix ni dans la ligne du crédit.
- TikTok ne permet pas à un robot d'épingler ni de lire les commentaires.

## Robots de fond (GitHub Actions)
garde (15 min : relances, créneaux, publication), pré-écoute, éclaireur, contrôleur du soir (21 h : revoit les vidéos non publiées,
`controleur_soir.VERSION` + 1 quand les contrôles changent), essai de la nuit, statistiques (stock, recette, essais comparatifs, paliers, veille
des robots), crédits. Une seule demande perdue = un bug : la file (`file_attente.py`) garde tout. Registre des pannes : `pannes.py`.

## IA et quotas
- Tous les appels passent par `reseau.claude()` : Claude (s'il a du crédit) puis gratuites (Mistral, Groq, Gemini, OpenRouter, GitHub Models,
  DeepSeek chez OVH, notre IA sur Modal). Images : Gemini d'abord.
- **DeepSeek chez OVH** (`OVH_IA`) : gratuit SANS clé seulement ; **ne jamais ajouter de clé OVH ni DeepSeek** (payant). 2 demandes / minute, réponses
  coupées à 500 jetons ; les images y sont lues par Qwen3.8 en tout dernier gratuit (`OVH_IMAGES`).
- **`ecoute_libre.py`** (Nemotron de NVIDIA, Cohere Transcribe Nano) : gratuits, sans clé, sur la machine du robot, dans un programme à part avec sa
  propre version de transformers (ne pas toucher à celle de `contraintes.txt` pour eux) ; versions des poids figées.
- **Gemini** : quota du JOUR (coupe) ≠ limite à la MINUTE (pause de 60 s) ; ses appels vont d'abord à la vidéo d'origine, à la fiche et au
  contrôle final ; modèle mort retenu 7 jours.
- Modal : `budget_modal.py` coupe à BUDGET_MODAL − 2 $, réserve de sons comprise. ElevenLabs épuisé = plus appelé de la fabrication.
