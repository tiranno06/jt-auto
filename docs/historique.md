# Historique complet du projet

Copie intégrale de l'ancien CLAUDE.md (22 décembre 2026), rangée ici pour que CLAUDE.md reste court. À relire (avec une recherche de mot) quand on touche
à une partie : pourquoi un réglage existe, ce qui a déjà été essayé, les mesures et les leçons. En cas de désaccord, CLAUDE.md gagne.

# Anciennes consignes du projet (préférences de l'auteur de la chaîne @petitsdramas)

À respecter pour toute modification du robot vidéo :

## PRIORITÉ (décision de l'auteur du 11 novembre 2026)
- **On ne travaille plus QUE sur la filière « Sons TikTok »** : reprise des sons et des voix des vidéos TikTok, profils TikTok,
  création des vidéos à partir de ces voix (écoute, qui parle, casting, mise en scène, dessin, contrôle, publication). Tout le reste
  (sketchs écrits par le robot, émissions, anciens styles de personnages toon / marionnettes, voix de synthèse des sketchs…) est mis de
  côté : on n'y touche plus, sauf si une modification de la filière TikTok l'exige, et on ne le propose plus dans les listes d'idées.
- **Grand ménage du 15 novembre 2026 (demande de l'auteur)** : sur le site, tout ce qui concerne les sketchs et les trois personnages du
  début (Jojo, Kévin, Lila : rôles « presentateur », « invite », « envoyee » dans le code, qui restent les noms internes des personnages
  des sons TikTok) est MASQUÉ, pas effacé : onglets Accueil et Vidéos (sketchs) cachés, l'onglet 🎵 TikTok est la page d'accueil (la
  fiche d'une vidéo TikTok s'ouvre toujours dans l'onglet Vidéos, filtre « tiktok »), réglages d'écriture, personnalités, séries,
  planning des sketchs, voix des personnages, mode réaliste, ma voix, bêtisier cachés ; « Refaire » ne propose que « nouveaux décors ».
  Mécanisme : classe CSS `ancien` + `body.tiktok-seul` (`site.modeSite`, `tiktokSeul`) ; variable GitHub SITE_COMPLET=1 pour tout
  réafficher. Les anciennes consignes (sketchs, style toon, marionnettes, voix de synthèse, montage dynamique…) sont rangées dans
  `docs/archives_sketchs.md` (à relire seulement si l'auteur reprend les sketchs).
- **Nouveau logo (15 novembre 2026, demande de l'auteur : plus de Jojo)** : `marque.duo` : deux personnages croquis (elle en colère,
  lui choqué avec une goutte de sueur) dans un médaillon rond sur papier, sur le fond jaune à rayons ; sert partout (`marque.logo` :
  icône de l'appli et photo de profil, `filigrane` en haut des vidéos, `signature` = carton de fin). Ancienne tête : `marque.tete_jojo`.

## Budget et outils
- **Outils payants activés par défaut** (Claude, ElevenLabs, décors et plans IA sur Modal, contrôle vidéo par Claude) : on vise
  toujours la meilleure qualité.
- **Bascule automatique sur les outils gratuits seulement s'il n'y a plus de crédit** (ou si l'outil ne répond pas) : chaque
  appel payant a un repli gratuit (Claude → IA gratuites (Gemini, Groq, Mistral, OpenRouter) puis studio sans IA ; isolation et
  transcription ElevenLabs → Demucs / Groq / Whisper ; décors IA → décors dessinés ; contrôle Claude → contrôle technique gratuit).
  La vidéo sort quoi qu'il arrive.
- Pas de nouveaux modèles d'IA plus coûteux : on garde les outils actuels (Modal, ElevenLabs, Buffer, dessin par le code).
- **Pas de 3D** (abandonnée : trop lourde et trop coûteuse).

## Style visuel
- **Le maximum de détails partout** : tenues, coiffures, barbes, chapeaux, accessoires, expressions du visage, décors.
- Tout l'univers visuel (lieu, tenues, plans, émotions) se construit autour de l'audio TikTok (paroles, intonations, émotions,
  ambiance) et de l'image de la vidéo d'origine ; la banque visuelle s'enrichit vidéo après vidéo.

## Montage (à garder en tête pour chaque vidéo)
- **Choix de l'auteur (25 octobre 2026) : montage « plan large » par défaut** (réglage MONTAGE = large) : un seul plan large et FIXE
  par scène, les personnages qui se parlent toujours à l'image, aucun zoom, aucun mouvement de caméra, aucune coupe sur la réaction
  (`studio.plans_larges`, `cartoon` → PLAN_LARGE) ; le jury n'ajoute jamais de plan serré dans ce mode. Le montage « dynamique »
  (plans serrés, caméra vivante : voir `docs/archives_sketchs.md`) reste au choix dans les Réglages.
- **Pas de rires enregistrés** (rires du public façon série américaine, « oooh » du public) : supprimés à la demande de l'auteur. Bruitages « tendance » : catalogue `moteur/bruitages.py` (nos propres versions, libres de droits), à enrichir.
- **Image toujours nette** : aucun flou de mise au point ni de premier plan, aucun flou de mouvement sur les zooms (il dédoublait
  les personnages). **Plan serré = seul le personnage filmé à l'image** (personne coupé en deux) ; plan large = tout le monde.
- **Recréer toute l'histoire** de la vidéo TikTok, à notre sauce, sans qu'on le demande : âge, genre, taille et allure de chacun
  d'après le dialogue, la voix et l'image (« fiston », « papa, … » = ado : plus petit, cheveux courts, jamais de barbe) ;
  personnages dans des lieux différents (appel, visio, l'un ailleurs) = un décor chacun et coupe franche (`studio.separer_lieux`) ;
  personnes muettes dont on parle ou qu'on voit = compagnons dessinés à côté (`studio.compagnons`) ; coupes calées sur la vidéo d'origine.
  Garde-fous quand l'IA (surtout gratuite) répond mal : `studio.accorder_roles` (descriptions remises sur les rôles qui parlent),
  `appel_devine` / `lieux_devines` (appel deviné : l'ado dehors, le parent chez lui), `figurants_devines` (« la dame » à côté),
  `gag_dans_le_sujet` (pas de gag d'actualité hors sujet) ; le jury tire aussi des corrections de ses remarques écrites.
- **Réalisme visuel** (octobre 2026) : jeu d'acteur copié sur l'original et exagéré façon toons (`studio` → "jeu" : émotion, geste,
  intensité 1-3 ; réglage EXAGERE, 1.25 par défaut) ; lèvres calées sur chaque son du français (`moteur/levres.py`) ; décors IA
  décrits d'après la vidéo d'origine ("decors_vus"), agrandis par l'IA (Real-ESRGAN) et sans flou, avec carte de profondeur
  (Depth Anything) pour la parallaxe (réglage PARALLAXE) ; personnages teintés par la lumière du lieu + liseré (LUMIERE_DECOR) ;
  contrôle image par image gratuit (têtes coupées, chevauchements, sous-titre sur un visage → corrections du jury).
- **Sons TikTok = filière totalement à part des sketchs** (demande de l'auteur) : onglet « 🎵 TikTok » du site (lien à coller, liste
  de profils PROFILS_TIKTOK, bouton « son au hasard », planning propre HEURE_TIKTOK + FREQUENCE_TIKTOK, liste de ses vidéos) ;
  jamais mélangée aux sketchs/idées du robot (plus de lien TikTok dans « Créer », vidéos TikTok absentes de l'onglet Vidéos des
  sketchs, plannings comptés à part : historique "filiere" = "tiktok", `planning` → FILIERE). Créneau TikTok lancé par le garde
  (garde.yml → emission.yml filiere=tiktok, file « sons-tiktok ») ; `moteur/profils_tiktok.py` choisit une vidéo au hasard (jamais
  déjà utilisée, 8 à 150 s ; yt-dlp puis tikwm) ; aucun son utilisable = pas de vidéo (jamais un sketch à la place).
  Profils déjà connus (`profils_tiktok.connus()` : comptes des sons déjà repris, jamais notre chaîne) = liste de départ tant que
  PROFILS_TIKTOK est vide ; sur le site, liste pré-remplie et bouton « ➕ Ajouter les profils déjà connus ».
- **Site toujours à jour** (`moteur/site.py`, site.yml) : GitHub Pages refuse au-delà de 1 Go → les 6 vidéos les plus récentes en
  pleine qualité (partage manuel), les autres en version légère 720p (~5 Mo, cache `.cache_site` du workflow), plafond 930 Mo
  (au-delà : vidéo lue depuis les Releases) ; après chaque mise en ligne, `moteur/verif_site.py` vérifie que la dernière vidéo est
  visible sur le site en ligne (sinon 2e mise en ligne puis alerte téléphone) ; l'appli relit l'historique à chaque retour
  (page jamais servie depuis un cache périmé) ; nouvelle vidéo TikTok = point rouge sur l'onglet 🎵 TikTok + message dans l'accueil.
- **Site et appli rapides (choix de l'auteur, 31 octobre 2026 : A 1-2-3-6, B 7-11, C 12-15, D 16-17)** : **suppression directe** depuis
  l'appli (API GitHub : historique.json modifié par l'appli avec 3 essais si le robot écrit en même temps, fichiers des archives
  effacés : vidéo, légende, _web.mp4, .jpg ; vérifiée, « ✅ Supprimée pour de bon » ou « ❌ Réessayer » ; mémorisée sur l'appareil
  « jt_supprimees » : jamais réaffichée ; sans droit d'écriture du jeton : supprimer.yml, sans ffmpeg) ; le robot fabrique lui-même
  la **version légère 720p (_web.mp4) et la couverture (.jpg)** rangées dans les archives (historique "web") : l'appli les lit
  directement, le site ne garde que les 6 pleines qualités pour le partage ; **site reconstruit seulement pour une nouvelle vidéo**
  (plus après suppression, publication, régie) ; ouverture instantanée (service worker : copie gardée tout de suite, version en ligne
  pour la fois suivante ; dernier historique gardé « jt_historique ») ; **tirer vers le bas / bouton 🔄** ; rafraîchissement dès
  qu'une fabrication finit ; lectures conditionnelles (ETag / 304, quota ménagé) ; **nouvelle version détectée** (version.txt =
  empreinte du code, bouton « ✨ Nouvelle version ») ; boutons à réponse immédiate avec retour en arrière si GitHub refuse ; voyant
  de connexion dans l'en-tête (🟢 à jour il y a… / 🟠 hors connexion / 🔴 clé expirée).
- **Liste du 31 octobre 2026 (choix de l'auteur 4, 6, 7, 9, 12, 14)** : **note de confiance** de chaque vidéo (`verif_finale.confiance` :
  100 moins les points à vérifier et contrôles ratés, jury < 6/10 ; historique "confiance", badge 🛡️ et tri « plus sûres d'abord ») ;
  **recherche et filtres** de l'onglet TikTok (texte, ⚠️ à vérifier, à publier, publiées, profil d'origine, date ; gardés sur
  l'appareil « jt_filtres ») ; **calendrier de publication** (prochains jours d'après PUBLI_FILE et l'heure, ▲▼ ou glisser pour
  changer le jour, vidéos programmées) ; **chaîne en parallèle** (PREPA_PARALLELE=1 : la vidéo k/n lance k+1 quand elle commence à
  dessiner (`principal.tour_de_dessiner`), k+1 prépare son écoute puis attend son tour avant de dessiner (`file_attente.prepa_parallele`,
  `attendre(avant_dessin=True)`) ; son déjà pris passé en entrée « eviter » (EVITER) ; nom du run « Son TikTok (k/n) », pas de
  doublon à la fin (sortie/.suivante_lancee)) ; **machines d'aide selon la durée** (`dessin_partage.nb_aides` : ~1 000 images par
  machine, 1 à 5 ; AIDES=n impose) ; **nouvelles poses croquis** (meubles `B["meubles"]` → p["meuble"] : malade au lit sous la
  couette dans sa chambre, canapé au salon, volant en voiture, accoudé au comptoir au bar / resto / magasin ; `croquis.lit_face`,
  `couette`, `canape_face`, `comptoir` ; couleurs en BGR). **Appels : écran coupé en deux du début à la fin** (chacun dans son décor,
  aucun changement de plan ; APPEL_CONTINU=0 pour l'ancien montage alterné). **Bouton « À publier » partout** : sur la vidéo ouverte
  (#aPublier) et sur les vidéos TikTok de la page Vidéos (état « ✅ À publier (n° k) » visible), même bouton que l'onglet TikTok
  (`boutonPubli`, `majPubliPartout`). **Onglet TikTok en menus déroulants** (demande de l'auteur, 1er novembre 2026) : chaque bloc
  (lien, profils, lancer des vidéos, vidéos automatiques, publication automatique, mes vidéos) est un `details.groupe.repliTk`,
  ouvert / fermé gardé sur l'appareil (« jt_replis ») ; « Lancer des vidéos » et « Mes vidéos TikTok » ouverts au départ ; la
  recherche et les filtres dans « 🔎 Rechercher et filtrer » (ouvert si un filtre est actif) ; la fabrication en cours reste visible.
- **Compteur « vidéos à publier » (demande de l'auteur du 15 novembre 2026)** : au-dessus de chaque cadre « ⏳ Fabrication en cours »
  (accueil et onglet TikTok), `site.rendreStock` : nombre de vidéos qui restent à envoyer sur TikTok (cochées « À publier » pas encore
  publiées + déjà programmées), jusqu'à quel jour elles tiennent (créneaux 1 ou 2 par jour) et un conseil en couleur (🔴 ≤ 2 jours :
  lancer une nouvelle salve, 🟠 ≤ 5 jours, 🟢 sinon) ; avertit si la publication automatique est coupée ; relu toutes les 30 s.
- **Vitrine du profil retirée (demande de l'auteur du 15 novembre 2026)** : cadre « 🏪 Vitrine du profil » masqué (classe `ancien`) et
  plus préparée chaque lundi (vitrine.yml : seulement si la variable VITRINE=1) ; les nouveaux créateurs proposés restent.
- **Ordre de l'onglet TikTok (demande de l'auteur du 15 novembre 2026)** : compteur des vidéos à publier, « ⏳ Fabrication en cours »,
  puis tout de suite « 🎬 Mes vidéos TikTok » (repliable comme les autres blocs), puis profils, « 🔗 Une vidéo sur un son TikTok » juste
  au-dessus de « 🎲 Lancer des vidéos », puis vidéos automatiques, publication…
- **Bouton « ⚡ Charger la dernière version maintenant »** (Réglages → Avancé → Application, demande de l'auteur du 15 novembre 2026) :
  version.txt relu sans cache ; nouvelle version -> copies gardées effacées et page rechargée (`rechargerPropre`) ; site en cours de
  reconstruction (site.yml) -> l'appli attend et se recharge toute seule dès que la nouvelle version est en ligne.
- **Barre de progression en temps réel** (accueil + onglet TikTok, PC et mobile) : le robot publie son avancement toutes les 8 s
  (`moteur/progression.py` → statut « progression-<run> » du commit : %, type, étape, heure de fin ; dessin des images = vitesse
  réelle) ; le site le relit toutes les 5 s, fait avancer barre et compte à rebours chaque seconde, montre la file d'attente et la
  mise en ligne du site (durées habituelles des derniers runs). Workflow emission.yml : permission `statuses: write`.
- **File d'attente des fabrications** (`moteur/file_attente.py`, job « file » d'emission.yml, 340 min max) : une seule vidéo fabriquée à
  la fois (sketch, son TikTok, manuelle, refaire, aperçu, série), dans l'ordre des demandes (heure de lancement de la tentative :
  une fabrication relancée par le garde repasse en fin de file, et revérifie son tour au début du job « emission ») ; aucune demande
  perdue (les files « concurrency » de GitHub n'en gardent qu'une en attente) ; les réveils « rien à faire » ne bloquent personne ;
  le site affiche « En file d'attente : n vidéo(s) avant ».
  Onglet TikTok : bouton « 🎲 Plusieurs vidéos à la chaîne » + nombre (1 à 10) → emission.yml chaine=« 1/n » ; chaque vidéo finie
  (même ratée) lance la suivante (« 2/n »…, dernière étape d'emission.yml, pas de doublon si le garde relance) ; la barre affiche
  « vidéo 2/n : … ». Le robot publie son avancement toutes les 8 s et la file regarde de moins en moins souvent (quota de l'API GitHub).
- **Plusieurs vidéos fabriquées en même temps (demande de l'auteur du 15 novembre 2026)** : réglage « ⚡ Vidéos fabriquées en même temps »
  (onglet TikTok, « Lancer des vidéos » ; variable EN_MEME_TEMPS, 2 par défaut, 1 à 8 ; 1 = l'ancien fonctionnement, une après l'autre
  avec la préparation de la suivante pendant le dessin). `file_attente.en_meme_temps` / `bloquants` : une fabrication n'attend que s'il
  y a déjà N fabrications lancées avant elle et pas finies. Chaîne « k/n » : avec N ≥ 2, la vidéo k lance k+1 dès que son son est choisi
  (`principal.lancer_suivante`, son passé en « eviter » : jamais deux fois le même), k+1 attend une place libre ; avec N = 1, lancement
  au moment de dessiner (`tour_de_dessiner`). Machines d'aide au dessin par vidéo selon N (`dessin_partage.nb_aides` : 5 / 3 / 2 / 1 /
  aucune au-delà de 4 ; GitHub : 20 machines à la fois pour le compte ; dépôt public = minutes gratuites). Pré-écoute : un son prêt n'est
  pris que par une seule fabrication (`pre_ecoute.reserver`). Limites : quotas à la minute des IA gratuites plus vite atteints (repli
  sur l'IA suivante), budget Modal inchangé au total.
- **Vitesse de fabrication** (octobre 2026) : dessin accéléré sans changer un pixel (toile des personnages remise à zéro seulement là où
  on a dessiné, comparaisons de couleurs par OpenCV, dégradés et barbe sans grille, grain de barbe calculé une fois) ; 2e version
  du jury = **redessin partiel** (`cartoon.images_a_refaire` : empreinte de chaque plan et réplique ; seules les images autour de ce
  qui change sont redessinées, le reste est recopié de la 1re version sans réencodage, coupé aux images clés, REDESSIN_PARTIEL=0
  pour couper) ; **jamais de vidéo perdue par la limite de temps** : job emission 180 min (LIMITE_JOB_MIN), mise en pause puis
  reprise automatique 25 min avant la limite (`principal.limite_job`, `cartoon.TempsDepasse`, voir « Pause et reprise »). Vérifier toute accélération image par image avec
  PYTHONHASHSEED fixé (le dessin varie très légèrement d'un lancement à l'autre sinon).
  **Dessin partagé entre plusieurs machines** (`moteur/dessin_partage.py`, `dessin_aide.py`, workflow dessin.yml) : au-delà de
  1 200 images (PARTAGE_MIN_IMAGES), la vidéo est coupée en morceaux ; 3 machines d'aide (AIDES) en dessinent chacune un pendant
  que la principale fait le sien (paquet + morceaux échangés par la release temporaire « dessins-temp », vidée ensuite, jamais de
  secret dans le paquet), puis recollage sans réencodage ; une aide en retard ou en échec → la principale redessine le morceau
  elle-même (rien n'est perdu). PYTHONHASHSEED=0 partout. DESSIN_PARTAGE=0 pour couper ; DESSIN_LOCAL=dossier pour les essais.
  **Pause et reprise** (`moteur/reprise.py`) : le dessin se fait par blocs (BLOC_IMAGES, 600) ; à 25 min de la limite, la fabrication
  (1re OU 2e version du jury) se met en pause : sketch, son, voix, décors, blocs déjà dessinés, 1re version et avis du jury sont
  sauvegardés (release « dessins-temp », 3 jours) et une fabrication « Reprise d'une fabrication en pause » est relancée avec les
  mêmes réglages (entrée chaine = « suite:<nom>|<chaîne d'origine> »), en tête de file ; elle repart du bloc suivant (vidéo
  identique à l'image près). Essai : entrée rendu = essai_pause (pause après le 1er bloc).
- **Améliorations d'octobre 2026, 3e liste (1-7, 9, 10 choisis par l'auteur)** : point de sauvegarde au fil du dessin (chaque bloc fini
  déposé en arrière-plan ; une relance repart du dernier bloc : `reprise.poser_point`, `deposer_bloc`, `point_existant`) ; Réveil
  de secours `moteur/relance.py` (relance aussi les fabrications annulées PAR GITHUB, jamais celles annulées par l'auteur) ; date
  des fichiers à l'heure de Paris ; alertes : appareils disparus notés par empreinte (`episodes/abonnements_morts.json`) et retirés
  par le site ; sous-titres : Whisper large-v3-turbo (en cache) + correction des mots mal entendus par l'IA (`doublage.corriger_textes`,
  jamais de réécriture) ; pyannote si le secret HF_TOKEN (clé Hugging Face gratuite) est réglé (`locuteurs.pyannote`) ;
  **pré-jury** : les règles sûres du jury appliquées avant de dessiner (`cartoon.rendre(plans_seuls=True)` + `qualite.jury_gratuit`,
  PRE_JURY=0 pour couper) ; quota de l'API GitHub surveillé (`moteur/quota.py` : barre et file ralentissent, voyant sur la barre) ;
  vidéos d'essai rangées à part (filtre « 🧪 Essais », historique "essai") et effacées au bout de 3 jours (garde → supprimer.yml ESSAIS).
  Réglages → notifications : « Activer » et « Désactiver sur cet appareil » (retire l'appareil de PUSH_ABONNEMENTS).
- **Corrections de l'audit (25 octobre 2026)** : le créneau d'une vidéo du planning est celui de sa DEMANDE (`planning.moment` : heure de
  création du run) : une vidéo qui a attendu son tour ou qui est relancée garde son créneau (plus d'abandon « rien à faire ») ; une
  2e demande pour le même créneau ne part pas (`planning.deja_en_file`, nom du run « Émission du jour (créneau) » / « Créneau son
  TikTok ») ; le Réveil de secours relance la fabrication EN ENTIER (elle attend dans la file, 340 min, plus dans la fabrication) ;
  une vidéo supprimée pendant une fabrication ne revient plus (`fusion.fusion_historique` avec le point de départ commun) ;
  versions des bibliothèques figées dans `contraintes.txt` (`pip … -c contraintes.txt` partout, sauf yt-dlp toujours à jour ;
  changer un numéro = le tester d'abord) ; musiques d'ambiance en MP3 ; essai complet appel + pause + reprise dans les tests
  (`TestVideoComplete.test_appel_pause_et_reprise`) ; aucun nom de réglage de `cartoon.rendre` réutilisé dans la fonction
  (test `test_rendre_garde_ses_parametres`) ; site sans connexion limité par GitHub : message « suivi en pause » au lieu d'une barre figée.
- **L'auteur n'utilise que la filière Sons TikTok (30 octobre 2026)** : priorité à cette partie. Réglages → « 🗂️ Onglets affichés »
  (Accueil, Vidéos, Stats masquables ; TikTok et Réglages toujours là ; variable ONGLETS_MASQUES, copie sur l'appareil ; onglet caché
  → TikTok). **Publication automatique** (onglet TikTok, `moteur/publication_auto.py` lancé par garde.yml) : case « À publier » sur
  chaque vidéo (variable PUBLI_FILE, ordre de coche), PUBLI_AUTO + PUBLI_HEURE (Paris) : une vidéo par jour, la plus ancienne cochée
  non publiée, envoyée à Buffer pour l'heure exacte (publier.yml auto=1, run « Publication automatique : … » = journée faite) ; une
  vidéo en échec est sautée. **Deux vidéos par jour** (demande de l'auteur, 1er novembre 2026) : case « Deux vidéos par jour »
  (PUBLI_DEUX) + 2e heure (PUBLI_HEURE2, 12:00 par défaut, au moins une heure d'écart) ; une vidéo par créneau
  (`publication_auto.creneaux`, chaque publication automatique du jour compte pour un créneau) ; calendrier du site sur les deux heures. **Réparé le 6 novembre** : aucune publication automatique n'était jamais partie (`gh api` refusait
  l'option « -R » ajoutée par `publication_auto._gh` : erreur avalée, journal « unknown shorthand flag »).
- **Métiers (30 octobre 2026, planches de référence de l'auteur)** : `moteur/metiers.py` : ~38 métiers et univers (pompier, policier,
  médecin, infirmier, chirurgien, dentiste, vétérinaire, prof, cuisinier, boulanger, serveur, ingénieur, ouvrier, électricien, plombier,
  mécanicien, agriculteur, jardinier, peintre, musicien, pilote, hôtesse, scientifique, informaticien, avocat, juge, astronaute,
  livreur, facteur, coiffeur, caissier, vigile, karatéka, sportif, cow-boy, sorcier, agent secret…) : costume complet (tenues toon
  `toon.metier_buste` : tablier, veste_chef, veste_pompier, salopette, kimono, combinaison, tunique_med, stéthoscope, nœud pap ;
  chapeaux `garde_robe.chapeau` : casque_pompier, casquette_officier, calot(_infirmier), charlotte, chapeau_paille,
  casque_astronaute, chapeau_cowboy, chapeau_sorcier, toque refaite) + outil en main (`metiers.outil`, tenu main gauche quand
  aucun autre objet). `qui_fait` : « je suis… » = celui qui parle ; « t'es… ? », « bonjour docteur », « monsieur l'agent » =
  l'autre ; un métier juste cité n'habille personne ; l'IA peut aussi choisir (studio → "metiers"). Les couleurs de la vidéo
  d'origine ne repeignent jamais un costume de métier.
- **Bonne voix sur le bon personnage (sons TikTok)** : `locuteurs.affiner` vérifie qui parle MOT PAR MOT (empreinte vocale ECAPA
  autour de chaque mot, comparée à chaque voix, fil le plus probable façon Viterbi, 2-3 tours ; une « voix » presque muette est
  rattachée à la plus proche) puis `caler_sur_phrases` met chaque changement de personne sur la fin de phrase la plus proche
  (3 mots au plus) ; chaque mot a sa certitude (`sure`) : l'IA qui ne lit que le texte ne peut plus déplacer une réplique « voix
  sûre » (`doublage.voix_sure`) ; deux voix ne jouent jamais le même personnage (`doublage.casting_unique`). Réglages `_P` trouvés
  sur un banc d'essai (dialogues montés avec nos voix, vérité connue : 84 % → 96 % de temps de parole bien attribué).
  **Voix trop proches** (même personne qui fait les deux voix, ressemblance ECAPA > 0,7 : `locuteurs.PROCHES`) : le son ne tranche
  plus, la vérification mot par mot est laissée de côté (aucune voix « sûre ») et le **contrôle questions-réponses** décide phrase
  par phrase (`locuteurs.fil_dialogue`) : logique du texte (`indices_dialogue` : après une question l'autre répond, « oui / bah /
  mais » = réponse, reprise des mots de l'autre, phrase coupée = la suite) + relecture du dialogue par l'IA, Gemini d'abord
  (`doublage.relire_dialogue`, `reseau.claude(raisonner=True)`, RELIRE_DIALOGUE=0 pour couper). « Battle d'aura » : 68 % → 97 %.
  **Corrections du 31 octobre 2026 (remarques de l'auteur)** : points oubliés par la transcription gratuite remis
  (`locuteurs.fins_de_phrase` : « …rouge Mais pourquoi… » -> nouvelle phrase ; jamais sur un nom propre) ; une phrase qui repart en
  minuscule reste à la même personne (`caler_sur_phrases`, `indices_dialogue`) ; contrôle questions-réponses aussi quand les voix se
  ressemblent « un peu » (ressemblance > 0,55 : `locuteurs.DOUTE`, le son garde du poids) et quand une seule voix est trouvée (l'IA dit
  si c'est un vrai monologue : jamais de personne inventée). **Un seul décor par son TikTok** (`studio.une_scene`, UNE_SCENE=0 pour
  couper ; appels et visios gardent un décor chacun) et personne n'entre en marchant (plus de bruits de pas « toc toc toc »).
  **Analyse des vidéos du 31 octobre (2e passe)** : l'IA gratuite ne peut plus inventer un appel (`separer_lieux` : lieux séparés
  refusés si rien dans le son ne parle d'appel ; téléphone en main retiré) ; proches présentés ou montrés (« je te présente mon
  père », « mon arrière-grand-père qui est là-bas ») dessinés à côté (`studio.famille_presentee`) ; Whisper qui tourne en boucle
  (« Oh mais non je suis sale » ×3 en 1 s) nettoyé (`locuteurs.sans_boucles`) ; une voix qui dit plus de 70 % du texte = souvent deux
  personnes à la même voix : l'IA la partage, l'autre voix devient une 3e personne (`doublage.scinder_voix_dominante`) ; réponses de
  l'IA gratuite remises en forme (indications de jeu en liste, personnages sans rôle) ; Groq réparé (refusé sans nom de robot,
  réponse mal lue) ; ressemblance des voix toujours notée dans le journal.
  **Équipe de fabrication contrôlée poste par poste (demande de l'auteur, 31 octobre 2026, `moteur/equipe.py`)** : chaque poste a
  son contrôleur qui vérifie, corrige ce qu'il peut et note le reste dans le bulletin (sk["equipe"] + journal « [équipe · …] ») :
  ingé son (boucles de Whisper, ponctuation isolée, mots impossibles, longs blancs) ; casting voix : TROIS témoins votent, le son
  (empreinte), le texte (questions / réponses relues par l'IA) et l'IMAGE de l'original (`moteur/regard.py` : qui bouge, gauche ou
  droite, quand la phrase est dite, images sans coupure seulement ; REGARD=0) ; si l'image contredit le son sur plus de 30 % des
  phrases, le fil du dialogue est repris avec les trois (`locuteurs.fil_dialogue(vue=…)`) ; une seule voix + deux personnes qui
  bougent à tour de rôle = deux personnages même sans IA ; une nouvelle réplique après chaque question ; scripte (une réplique = une
  personne, appel seulement si le son en parle, téléphone seulement s'il en est question, autant de personnages que de voix) ;
  monteur (ordre, durées, chevauchements, mots dans leur réplique, rien après la fin du son). Puis pré-jury, contrôle image et jury.
  Essai « Fierté familiale » (même voix pour les deux copains) : la parole passe de 85 % / 15 % à un vrai dialogue 57 % / 43 %.
  **Contrôles renforcés (choix de l'auteur 1, 2, 3, 4, 6, 7, 8, 9)** : deux transcriptions comparées (Groq + Whisper de la machine,
  `equipe.deux_transcriptions` : l'IA tranche les mots en désaccord, instants inchangés) ; deux IA relisent le dialogue chacune de
  leur côté (`relire_dialogue` : 2e avis par `reseau.claude(exclure=…)`, désaccord = la phrase est laissée au son et à l'image ;
  DEUX_AVIS=0) ; témoin image : plans larges = gauche / droite, gros plans = COULEURS de ce qui bouge (`regard.signature`, k-moyennes) ;
  **vidéo finie contrôlée** (`moteur/verif_finale.py`, VERIF_FINALE=0) : synchro des bouches (pendant chaque réplique c'est le bon
  personnage qui bouge ; positions `cartoon.RENDU["xs"]`) et décalage son / image mesuré puis corrigé au-delà de 0,12 s (son recalé,
  `recaler`) ; sous-titres vérifiés à l'oreille (son de la vidéo finie retranscrit, comparé réplique par réplique, voix sans
  sous-titre) ; technique (sauts d'image hors coupes prévues, clignotements, contrôle image du dessin) ; liste de contrôle par l'IA
  (une image toutes les 2 s, 6 questions fixes) ; **feu rouge** : points non corrigés -> historique "a_verifier" -> badge
  « ⚠️ À vérifier (n) » + moments sur l'onglet TikTok, et cocher « À publier » demande confirmation.
  **Leçons de la chaîne du 31 octobre** : le décalage son / image est seulement MESURÉ (jamais corrigé : le son et l'image sortent du même
  calcul, un « recalage » de +0,28 s avait décalé une vidéo juste ; `moteur/reparer.py` + workflow reparer.yml remettent le son d'une
  vidéo archivée à 0) ; l'IA de contrôle ne juge plus les sous-titres (vérifiés à l'oreille) ; fin d'une réplique = fin de son mot le
  plus tardif (`doublage.segments`). Mise en scène par l'IA gratuite : JSON lu aussi dans le texte (`ecrire._appel`), 2e essai sans les images
  (`doublage`) avant de retomber sur « une seule scène, casting par la hauteur des voix ».
  **Liste du 31 octobre au soir (choix de l'auteur 1, 3, 4, 5, 6, 7, 9, 11, 12, 16)** : jury jamais contre le montage « plan large »
  (`qualite.HORS_LARGE`, `sans_reproches_large` : remarques sur plans / zooms / caméra retirées, +0,8 point chacune ; consigne à l'IA) ;
  titre jamais coupé au milieu (`ecrire.titre_net`) ; lieu quand l'IA n'a pas fait la mise en scène : regardé sur 2 images de l'original
  par l'IA, sinon d'après les mots (2 indices au moins : `doublage.lieu_vu`, `decor_dessin.scores_lieux` ; animal de compagnie = salon ;
  LIEU_VU=0) ; le monteur CORRIGE (réplique élargie autour de ses mots, ordre du son avec découpage renuméroté, fin du son, un
  personnage qui se chevauche : `equipe.monteur(sk, duree, B, segs)`, avant le calcul des voix) ; 3e écoute (Whisper large-v3 de Groq)
  qui départage les deux transcriptions à la majorité, l'IA seulement pour le reste ; silence du début retiré (`doublage.debut_parole`
  sur la voix isolée, > 0,8 s : son, voix et vidéo d'origine coupés au même instant, `couper_debut`, sk["doublage"]["debut"] repris par
  « Corriger qui parle » ; DEBUT_COURT=0) ; IA gratuites : Groq = 3e IA (llama-3.3-70b…, vision llama-4), ordre texte Mistral → Groq →
  Gemini (quota de Gemini gardé pour les images), logique d'un dialogue Groq → Gemini → Mistral, quotas du jour lus dans les en-têtes
  (`reseau.QUOTA`, historique outils "appels" / "epuisees" / "quota") ; **voyant « 🤖 IA gratuites aujourd'hui »** sous le bouton de la
  chaîne (onglet TikTok, `rendreQuotaIA`) ; bouches corrigées : réplique où un autre bouge plus que celui qui parle (`verif_finale.synchro`
  → "i") redessinée avec celui qui écoute calme (`_calme` → ph "calme" dans `cartoon.pose`, redessin partiel, gardée seulement si
  mieux ; BOUCHES_CORRIGEES=0) ; **animaux et objets qui parlent** (`moteur/animaux.py`, style croquis : chat, chien, steak, pizza, œuf,
  banane, objet quelconque ; même visage et bouche que nos personnages ; fiche "espece" de l'IA ou `animaux.qui_est` d'après le dialogue :
  « je suis un chat » = lui, « mon chat, t'es… », « sale chien » = l'autre ; plus petits ; ESPECES=0).
  **Liste du 1er novembre (choix 4, 5, 6, 11)** : animaux et objets en plus (lapin, souris, oiseau, poisson qui flotte, voiture sur ses
  roues, frigo, téléphone, verre d'eau, croissant ; « je suis au téléphone » ne compte jamais ; un mot doux ou une insulte seuls
  (« mon lapin », « sale chien ») ne suffisent plus : il faut « je suis un… », un 2e indice ou l'IA) ; accessoires des animaux et objets
  (chapeau du costume ou du métier, lunettes, collier à médaille pour chat et chien, petit nœud pour une voix de femme) ; **deuxième
  chance** (`moteur/deuxieme_chance.py`) : vidéo TikTok à confiance < CONFIANCE_MIN (40) refaite une fois sur le même son (emission.yml
  theme « TIKTOK::lien##2e:fichier »), la moins sûre des deux supprimée (jamais une vidéo publiée ou cochée « À publier » : alors les
  deux restent ; DEUXIEME_CHANCE=0) ; **jamais deux sons du même profil d'affilée** à la publication (`publication_auto.alterner`,
  même ordre dans le calendrier du site : `alternerPubli`).
  **Liste du 1er novembre (choix 1, 2, 3, 8, 11, 12, 14, 15)** : **Gemini regarde la vidéo d'origine EN ENTIER**, image + son
  (`moteur/video_ia.py`, API native, vidéo réduite 360p ; personnages, lieu, résumé, qui dit chaque phrase ; consigne : une MÊME
  personne peut jouer 2-3 personnages -> on compte les personnages ; VIDEO_IA=0) ; **témoin visages** (`moteur/visages.py`, MediaPipe
  Face Landmarker : bouches qui bougent, pistes suivies dans chaque plan, personnages regroupés par apparence (haut, cheveux /
  perruque) ET regard gauche / droite -> la même personne qui se tourne ou change de tenue = deux personnages ; jamais deux visages
  vus ensemble dans le même personnage ; dessins animés : il se tait ; VISAGES=0) ; les trois témoins de l'image (Gemini 1, visages
  0,9, mouvements 0,6) votent (`equipe.combiner`, numéros alignés) ; 3 personnages vus ou plus = chaque phrase au personnage vu
  (`equipe.trois_personnages`) ; ce que Gemini a vu passe dans la mise en scène (lieu, espèce d'un animal / objet) ;
  **décors de saison** (`moteur/saisons.py` : Noël, Halloween, Saint-Valentin, été, posés sur les bords ; SAISON=0 / noel…) ;
  **sons du calendrier** (`saisons.mots_du_moment` : +30 au potentiel d'un son dont le titre parle de l'événement proche ;
  SONS_CALENDRIER=0) ; **« Dis ce qui ne va pas, le robot corrige »** (fiche d'une vidéo TikTok : remarque écrite ou dictée 🎤 ->
  refaire « fichier|remarque|texte » -> `moteur/remarque.py` : l'IA traduit en « qui dit quoi » + corrections du jury, règles simples
  sans IA ; même son, mêmes répliques ; remarque gardée pour le jury) ; (leçon du 1er novembre) « Maurice est censé être un chat » = le personnage qu'on APPELLE Maurice devient un chat (`remarque.role_nomme`), l'IA ne peut plus changer qui dit les répliques si la remarque n'en parle pas (`parle_de_qui_parle`), et jamais de deuxième chance sur une vidéo refaite à la main ; **OpenRouter** = 4e IA gratuite (secret OPENROUTER_API_KEY,
  modèles « :free » lus en direct sur openrouter.ai/api/v1/models par `reseau._openrouter_libres` : ils changent souvent) ;
  **notre IA de secours sur Modal** (`moteur/ia_modal.py`, Qwen2.5-VL 7B Apache 2.0 sous vLLM, GPU L4, arrêt
  2 min après ; app jt-ia, workflow « IA de secours sur Modal » ; utilisée en tout dernier recours si elle est déployée :
  IA_MODAL_PRETE ; IA_MODAL=0).
  **Tirage au hasard des sons TikTok** : le robot préfère les vidéos aux voix bien différentes (ressemblance ≤ 0,6, réglage
  VOIX_DIFFERENTES ; 1 = sans tri) : jusqu'à 6 vidéos écoutées (25 min au plus), sinon celle aux voix les plus nettes. Un lien collé
  à la main n'est jamais refusé (le contrôle questions-réponses s'en charge).
- **Idées choisies par l'auteur (30 octobre 2026, 1re partie)** : plus de figurants inutiles en arrière-plan (FIGURANTS=1 pour les
  remettre ; les compagnons dont on parle restent), plus de voiture qui passe au hasard (VOITURE_PASSE=1), plus de chute en arrière
  à la fin (CHUTE_KO=1) ; **fin en boucle** (`moteur/boucle.py` : la dernière image glisse vers la première, BOUCLE=0 pour couper) ;
  **note de potentiel** des sons avant fabrication + **sons qui montent** (`profils_tiktok.potentiel` / `vitesse` : vues par jour,
  durée 20-70 s) ; **profils pondérés par nos vues** (`profils_tiktok.poids_profils`) ; **heure de publication par les stats**
  (case « Heure choisie par les statistiques », PUBLI_HEURE_AUTO, `stats.meilleure_heure_publication` ; l'heure fixe reste au
  choix) ; **partage direct depuis l'appli TikTok** (site installé = cible de partage : `?partage=1` remplit le lien de l'onglet TikTok).
- **Idées choisies par l'auteur (30 octobre 2026, 2e partie)** : **écoute gratuite** (`moteur/ecoute.py`) : Demucs (voix sans la
  musique quand l'isolation ElevenLabs manque, DEMUCS=0), Groq (Whisper en quelques secondes, secret GROQ_API_KEY gratuit, avant le
  Whisper de Modal et de la machine), calage de chaque mot sur la voix façon WhisperX (wav2vec2 français Apache 2.0 + alignement forcé
  torchaudio, ALIGNEMENT=0), émotion de la voix (SpeechBrain, EMOTION_VOIX=0) et rires / cris / bruits de l'original (CLAP, seuils
  réglés sur ESC-50, CLAP=0) -> indications de jeu sur les répliques sans indication de l'IA (`ecoute.jeu_entendu`, jamais le texte) ;
  **Modal** (`moteur/ecoute_modal.py`, app jt-ecoute) : NeMo (qui parle quand, avant pyannote, quand une seule voix est trouvée) et
  Florence-2 (décrit les images clés quand ni Claude ni Gemini ne peuvent les regarder ; ECOUTE_MODAL=0) ; **postures** de l'original
  par MediaPipe (`moteur/postures.py` : bras croisés, mains sur les hanches, menton, téléphone, main sur la bouche, bras levés / ouverts,
  doigt pointé -> geste de la réplique, POSTURES=0) ; **décors des métiers** (`moteur/decor_metiers.py` : caserne, garage, boulangerie,
  ferme, tribunal, labo, cockpit, espace, coiffeur ; choisis par les mots ou par le métier reconnu quand rien d'autre ne dit le lieu,
  LIEU_METIER=0) ; **véhicules des métiers** (`vehicules.py` : police, ambulance, camion de pompiers, tracteur, fusée ; dehors
  seulement, quand on en parle ou que le métier est là, VEHICULES_METIERS=0) ; fiche d'une vidéo TikTok : **📺 Comparer avec
  l'original** (lecteur TikTok à côté de la nôtre) et **🗣️ Corriger qui parle** (personnage de chaque réplique -> Refaire
  « fichier|qui|0=invite;3=presentateur » : même son d'origine re-téléchargé, mêmes instants : `doublage.depuis_sketch`, mots gardés
  dans le sketch « _mots ») ; le bouton Refaire retrouve enfin le sketch gardé (nom sans « .mp4 »).
- **Description TikTok** (`moteur/legende.py`, demande de l'auteur) : description de la vidéo + question + « 🎧 Son original :
  @compte » **sans aucun lien**, puis ~15 hashtags liés à la vidéo (ceux de l'IA, sujet : famille / école / couple / travail…,
  métiers, émotions, puis #petitsdramas et la niche ; NB_HASHTAGS) ; `publier.py` nettoie aussi les anciennes légendes à l'envoi. **Phrase d'abonnement** (choix de l'auteur du 6 novembre, peu
  d'abonnés malgré les vues) : « 🔔 Abonne-toi : une nouvelle histoire chaque jour ! » avant la source du son (`legende.phrase_abonne`,
  réglage PHRASE_ABONNE = autre texte ou « 0 » ; ajoutée à l'envoi aux vidéos plus anciennes, jamais deux fois).
- **Style « croquis » = STYLE PAR DÉFAUT (validé par l'auteur le 30 octobre 2026)** : `moteur/croquis.py` (dessin) +
  `moteur/perso_croquis.py` (traduit la pose du moteur : bras en angles -> coude et main, émotion -> expression, bouche ouverte selon la
  voix en gardant l'expression, forme des lèvres par son, regard, larmes / sueur / rougeur, costume, métier, chapeau, lunettes, barbe
  mal rasée) ; STYLE_PERSO=croquis (défaut ; « toon » et « ancien » restent au choix) ; silhouette tirée par personnage, le PETIT ou
  le GRAND pour tous les âges (SILHOUETTE = petit / grand / les_deux) ; tête et pieds aux mêmes places que l'ancien style (cadrages,
  objets tenus, contrôle image inchangés) ; toujours debout (assis = jambes à travers les meubles) ; décors dessinés ou IA passés à
  l'encre + aquarelle sur papier (`croquis.croquifier`, DECOR_CROQUIS=0 pour couper). Vitesse : chaque personnage dessiné dans un petit
  cadre, aquarelle / hachures / flous calculés seulement dans la zone peinte (sinon 10 fois plus lent) ; une ombre ne déborde jamais
  d'une forme (sur la toile « vide » du super-échantillonnage, un débord devient une tache noire). Maquettes et références :
  `maquettes/croquis/` (images de l'auteur, faites par lui avec une IA ; rangées depuis le 17 novembre dans la release « archives-fichiers », maquettes.zip). Choix déjà faits : les DEUX silhouettes (le petit à grosse tête et le grand stickman), pour enfants, ados,
  adultes et seniors ; visuels 1-5 validés « pour le moment » ; animation BEAUCOUP plus fluide (poses fondues et adoucies, bouche
  qui s'ouvre selon la voix en gardant l'expression, expressions en fondu, clignements doux, 30 i/s ou plus, jamais saccadé).
  **Créé le 30 octobre 2026 (feu vert de l'auteur)** : mouvements dans le robot (micro-expressions quand il se tait : lèvre mordue si gêne,
  joues gonflées si soupir, rictus si sceptique ; rire qui secoue le corps + larmes de rire ; sursaut étiré / écrasé quand l'autre crie ;
  gestes avec élan et léger dépassement `_ressort`) ; position assise vue de face sur une chaise croquis (`croquis.chaise_face`,
  jambes « assis_face ») ; 39 lieux (`moteur/decor_lieux.py`, mots dans `REGLES`, ajoutés en dernier dans `lieu_de` : à égalité les
  anciens lieux gagnent) ; 45 métiers (`metiers.CATALOGUE`, 82 en tout ; mots retirés des anciens métiers quand un nouveau les prend :
  DJ, chanteur, maçon, footballeur, magicien, vendeur, gendarme, pâtissier, garde du corps) avec lieu (`decor_metiers.METIER_LIEU`) et
  véhicule ; tenues du contexte (`studio.habiller_contexte` : pyjama, peignoir, maillot de bain, doudoune + écharpe + gants, imperméable,
  survêtement, gilet jaune, uniforme, robe de mariée / de soirée, costume-cravate, déguisements d'Halloween ; clé costume « tenue »,
  jamais sur un costume imposé ou de métier, jamais repeinte par les couleurs de l'original) ; accessoires (montre, lunettes de ski,
  écharpe, gants) ; objets tenus d'après les mots (`studio.OBJETS_MOTS` : valise, parapluie, sac à main, casque de moto…). Croquis :
  chapeaux tricorne, bob, bandana, couronne, bonnet de père Noël, casque de chevalier, oreilles de lapin ; détails cravate, cape, logo,
  bandelettes, antennes, crocs, nez rouge, cache-œil, sifflet, boutons dorés, ceinture, barbe blanche (déguisement) ; teint du
  costume (zombie, extraterrestre, vampire) ; robe / jupe. Vitesse : flous sur entiers, grand flou de l'ombre de la tête calculé
  réduit (sinon 2 fois plus lent). **Liste d'origine (pour mémoire)** :
  lieux : salle de bain, jardin, balcon, garage de maison, grenier, salle à manger, cour de récré, cantine, bureau du proviseur,
  bibliothèque, amphi, arrêt de bus, métro, gare, aéroport, parking de supermarché, fast-food, kebab, cinéma, plage, piscine, parc,
  camping, montagne / ski, stade de foot, salle de concert, boîte de nuit, hôpital (chambre, urgences), pharmacie, commissariat,
  prison, banque, poste, mariage, église, plateau télé, studio radio, salle de jeux vidéo ; métiers : ambulancier, sage-femme, kiné,
  opticien, pharmacien, psychologue, vendeur, fleuriste, boucher, poissonnier, pâtissier, barista, livreur de pizza, chauffeur de
  bus, chauffeur VTC / taxi, conducteur de train, capitaine de bateau, contrôleur, militaire, gendarme, douanier, garde du corps,
  maître-nageur, journaliste, présentateur télé, youtubeur / streamer, chanteur, DJ, magicien, clown, footballeur, maçon, menuisier,
  peintre en bâtiment, agent d'entretien, baby-sitter, déménageur, pirate, chevalier, super-héros, père Noël, vampire, zombie, momie,
  extraterrestre ; tenues : pyjama, peignoir, maillot de bain, tenue de sport, survêtement, costume-cravate, robe de soirée, robe de
  mariée, doudoune, imperméable, déguisements (Halloween, fêtes : sorcière, citrouille, lapin), uniforme scolaire, gilet jaune ;
  accessoires : sac à main, valise, parapluie, écharpe, gants, lunettes de ski, montre, casque de moto. Et tout l'existant
  (25 lieux, 37 métiers, 20 outils, 28 hauts, 21 coiffures, 21 chapeaux, 44 objets, véhicules) redessiné en croquis.
- **Décors « Semi-réaliste » = STYLE PAR DÉFAUT (choix de l'auteur, 1er novembre 2026, après essais vidéo)** : réglage « Style des
  décors » (variable STYLE_DECOR : `semi_realiste` par défaut, `croquis` = décor dessiné à l'encre et à l'aquarelle) ; le décor est
  une PEINTURE semi-réaliste façon fond de film d'animation (même IA : SDXL sur Modal, `decor_modal.generer_semi`, 2 tirages par lieu,
  sans aplats ni aquarelle, rien de dessiné par-dessus : ni saison, ni premier plan, ni détails animés ; `cartoon` → `SEMI_`,
  sk["_decors_semi"]) ; personnages toujours en croquis ; **pieds VRAIMENT posés au sol** (`moteur/semi_realiste.py`) : grand sol
  libre demandé à l'IA, sol trouvé par la carte de profondeur (le sol = un plan mesuré en bas de l'image ; chaise, table, lit, mur
  = obstacles), cadrage 9:16 au zoom le plus faible qui met les pieds de chacun (places fixes du moteur, ligne 1500) sur le sol
  sans obstacle autour ; aucun cadrage possible / budget atteint / Modal absent -> décor dessiné en croquis (jamais de pieds qui
  flottent). Banque à part (descriptions « [semi] … », déjà cadrées, jamais mélangées aux décors croquis). Coût : ~3-10 centimes
  par lieu neuf, 60 lieux neufs par mois au plus (DECORS_MOIS). **Compteur du budget réparé** (`decors/compteur.json` : la date
  des fichiers ne veut rien dire sur GitHub, le budget paraissait toujours atteint). Essais visuels : `maquettes/photo/` (release « archives-fichiers », maquettes.zip). Leçons des 2 premières vidéos : description du lieu toujours en anglais
  (`studio.DECOR_EN` quand la mise en scène l'écrit en français : l'IA comprenait mal), lumière du moment ajoutée, 3 tirages, pas
  d'agrandisseur « anime » (il donnait un style BD : simple agrandissement doux). Soir du 1er novembre : lieux sans description
  anglaise complétés (`semi_realiste.LIEUX_EN` : cuisine, cabinet médical, salle de sport, classe…) ; deux fabrications qui finissent
  en même temps ne s'écrasent plus la banque des décors (`fusion.FUSIONNES` : index.tsv = lignes ajoutées, compteur.json = somme) ;
  « Dis ce qui ne va pas » et « Corriger qui parle » aussi sur les vidéos plus récentes que le site (`chargerRepliques` : répliques
  lues en direct dans le sketch gardé).
- **Analyse des 10 vidéos du 1er novembre (demande de l'auteur du 6 novembre : la vidéo doit sortir propre, sans points à vérifier
  inutiles)** : remarque « un seul personnage » = toutes les répliques (même les bruits du narrateur) au même personnage
  (`remarque` type "un_seul", champ IA `un_seul_personnage`) ; personnage DANS un objet (`animaux.CONTENANTS` : micro-ondes avec
  vitre, plateau et minuteur, four, frigo, poêle qui fume, bocal, carton, cage ; `contenant_de`, fiche "dans", dessiné en deux fois :
  fond avant le personnage, façade après) ; « il s'appelle comment » n'est plus un appel et un résumé « après une conversation
  téléphonique » non plus quand deux personnes sont à l'image ensemble (`studio.appel_devine` : nb_personnes ≥ 2 ou Gemini qui voit
  ≥ 2 personnages ensemble) ; phrases inventées par Whisper sur un silence (« Sous-titrage Société Radio-Canada », « Merci d'avoir
  regardé »…) retirées (`locuteurs.sans_hallucinations`, ingé son + contrôle final) ; le carton de fin « Abonne-toi » n'est plus un
  « saut d'image » (`RENDU["fin_carte"]`, 3,6 dernières s) ; l'IA de contrôle ne juge plus les textes affichés ni « personne ne parle » ;
  sous-titre « entendu autrement » grave seulement si presque rien ne correspond ; **seuls les défauts graves restent « à vérifier »**
  (le reste au journal) ; jury IA : la réponse en texte d'une IA de relais est lue (`ecrire._appel`, 2 essais) au lieu de retomber sur
  la note gratuite 9,8 ; Groq : modèles du jour lus en direct (`reseau._groq_modeles`, les « vision » changent) et outil mal formé
  -> réponse JSON en texte.
- **Homme / femme d'après la voix (remarque de l'auteur du 6 novembre : voix de femme sur un physique d'homme et inversement)** :
  `studio.genre_voix` décide dans cet ordre : 1. le TIMBRE (`studio.espacement_formants` : espacement des formants par LPC, longueur
  du conduit vocal ; < 1060 Hz = homme, > 1100 Hz = femme, calculé par `cartoon` -> sk["_voix_timbre"], "_voix_timbre_genre") —
  il ne bouge pas quand un homme crie ou quand la voix d'un dessin animé est accélérée (la hauteur seule avait mis des corps de
  femme sur 3 voix d'homme aiguës les 2-3 novembre) ; 2. la hauteur nette (vote) si Gemini ne voit pas l'inverse ; 3. ce que Gemini
  a vu dans l'original (`video_ia.genres_par_voix` -> personnages "genre_vu") ; 4. l'IA de mise en scène (« homme » / « femme »
  compris) ; 5. la hauteur moyenne. Un personnage à voix d'homme n'est jamais en robe / jupe (sauf mariée), coiffures déjà gardées
  par `humain.POUR_H / POUR_F`.
  **Revu le 11 novembre (analyse des 11 vidéos du jour : 6 femmes dessinées en homme)** : le timbre seul se trompait sur les dessins
  animés (un seul doubleur pour toutes les voix : 997-1045 Hz pour tout le monde). `genre_voix` fait maintenant VOTER les témoins :
  Gemini (ce qu'il a vu) 2, timbre 1,5 s'il est net (< 980 / > 1110 Hz) sinon 0,5, hauteur nette 1, IA de mise en scène 1, accords
  du texte (« je suis choquée » / « je suis content » : `ACCORD_F` / `ACCORD_H`) 1 ; à égalité Gemini, puis timbre, hauteur nette, IA.
  Le jury (`qualite`, « voix de femme mais dessiné en homme ») utilise le même vote (net seulement), plus la hauteur seule.
- **Liste du 6 novembre 2026 (choix de l'auteur 1, 2, 3, 4, 5, 7, 11, 18, 21, 23, 26, 27, 37, 40, 41, 45, 46, 48, 50)** :
  **machine toute prête** (1 + 2) : bibliothèques installées par `uv` (pip en repli) dans ~/venv, gardé en cache GitHub (clé = version
  de Python + requirements.txt + contraintes.txt ; yt-dlp toujours mis à jour) ; gain mesuré modeste (~1 à 2 min, l'installation prenait
  ~3 min sur 25) ; **pré-écoute la nuit** (3, option « 🌙 Pré-écoute la nuit » de l'onglet TikTok, PRE_ECOUTE=0 pour couper) :
  vers 2 h (garde.yml → pre_ecoute.yml, seulement si les vidéos TikTok automatiques sont activées) le robot écoute à l'avance un son par
  heure de HEURE_TIKTOK (STOCK_SONS, 1 à 4) et les range dans la release « sons-prets » (3 jours) ; la fabrication prend le plus ancien
  son prêt (`pre_ecoute.prendre`, états de l'écoute remis : événements, analyse Gemini, ressemblance des voix) et passe au dessin ;
  **dessin compilé** (4, `moteur/rapide.py`, Numba) : aquarelle, hachures, collage des personnages et ombre portée en une passe
  compilée, EXACTEMENT les mêmes pixels (vérifié image par image : 111 s → 74 s sur la vidéo d'essai, −33 %) ; NUMBA=0 = NumPy ;
  (5, personnage immobile gardé en mémoire : mesuré, rien à gagner, les personnages respirent et clignent à chaque image) ;
  **⏱️ temps par étape** (7, `progression.chrono` → historique "temps", "temps_lents" si 2 fois plus lent que la médiane des 20
  dernières ; carte « ⏱️ Temps de fabrication » des Réglages) ; **🎭 Changer les personnages** (11, fiche d'une vidéo TikTok : homme /
  femme, âge, silhouette, animal ou objet, coiffure, haut, couleur, chapeau, lunettes → refaire « fichier|casting|{json} » →
  sk["_casting_auteur"] → `studio.casting_auteur`, passe avant tout, sans IA) ; **raccourcis de l'icône** (18, manifeste « shortcuts » :
  son au hasard, 3 vidéos, mes vidéos ; confirmation avant de lancer) ; **sous-titres de l'original** (21, `moteur/ocr.py`, RapidOCR,
  une image / 0,6 s, OCR=0) : comparés LETTRE par LETTRE (la lecture colle les mots et perd les accents) ; si ≥ 60 % des lettres
  entendues sont écrites : les mots différents passent à l'arbitrage de l'IA (`equipe._arbitrer`), et une couleur de sous-titre par
  voix (≥ 75 %) remet les phrases mal rangées sur leur voix (jamais une voix sûre) ; **tendances** (23 ; le Creative Center de TikTok
  refuse les robots) : hashtag récent chez 2 de nos créateurs au moins (+20) ou recherche qui monte en France (Google Trends, +15),
  SONS_TENDANCE=0 ; **parties** (26 + 37, `moteur/suites.py`, SUITES=0) : « partie 2 / pt2 / épisode 3 / 2/3 » lu dans le titre de
  l'original (sk["doublage"]["titre"] → historique "titre_source") ; la suite d'une vidéo déjà faite passe devant au tirage (+60) et
  reprend les mêmes personnages (sk["_casting_final"] gardé dans chaque sketch, homme avec homme, femme avec femme) ; carte de fin
  « Partie N+1 bientôt ! Abonne-toi » et ligne « ➡️ Partie N+1 bientôt sur la chaîne ! » dans la description ; **liste noire** (27,
  PROFILS_INTERDITS + bio qui interdit la reprise lue par tikwm) ; **♻️ rediffusion** (40, REDIFFUSION, activée) : quand aucune vidéo
  cochée n'attend, la vidéo publiée il y a plus de 3 mois qui a fait le plus de vues repart (publier.yml forcer + rediffusion=1,
  « ♻️ On la remet pour ceux qui l'ont ratée 😂 », historique "rediffusee", jamais deux fois en 3 mois) ; **📈 recette du succès** (41,
  `moteur/recette.py` après stats.py → episodes/recette.json, bloc « 📈 Ce qui marche » de l'onglet TikTok ; historique "recette" :
  lieu, animal, personnages, partie ; la durée qui marche donne ±10 au potentiel d'un son, RECETTE=0) ; **couverture par les stats**
  (45, `moteur/couverture.py` : chute, réaction ou début, alternées puis la meilleure à 70 % ; historique "type_couverture",
  COUVERTURE_AUTO=0) ; **images de référence** (46, `moteur/references.py`, tests/references/*.png, TestImagesDeReference ; changement
  VOULU du dessin : `python moteur/references.py --refaire` puis regarder les images) ; **vrai compteur Modal** (48,
  `moteur/budget_modal.py` : `modal billing summary --json` au départ de chaque fabrication et dans credits.yml ; au-delà de
  BUDGET_MODAL − 2 $ (30 $ par défaut) Modal est coupé pour la fabrication (replis gratuits), alerte une fois par jour, voyant orange
  et montant sur le site) ; **mode panne** (50 : githubstatus.com lu toutes les 10 min, bandeau « 🛠️ Panne chez GitHub » si Actions,
  API ou Pages ne marchent pas).
- **Notes des vidéos TikTok au plus haut (demande de l'auteur du 7 novembre)** : deux notes : la **note de confiance** (/100,
  `verif_finale.confiance` : points graves non corrigés et contrôles d'équipe ratés) et la **note du jury** (/10, `qualite.evaluer`).
  Analyse des 40 dernières vidéos TikTok puis corrections : sous-titres lisibles même quand on parle vite (`jt.lisibles` : un groupe
  affiché moins de 0,45 s est fusionné avec son voisin s'il tient sur une ligne, chaque groupe reste jusqu'au suivant ; règle du jury
  par groupe affiché) ; début coupé au PREMIER MOT transcrit (`doublage.attente_premier_mot` : un bruit pris pour de la voix laissait
  la 1re parole à 5 s) ; durée jamais reprochée sur un son imposé ; jury IA : `CONSIGNE_SON_IMPOSE` + `sans_reproches_son_impose`
  (vannes, chute, rythme, voix, silences, volume = l'original : jamais reprochés, sauf correction « jeu » / « bruitage » possible ;
  +0,8 par remarque retirée), style croquis et animaux / objets qui parlent annoncés comme voulus ; contrôle IA final : plus de prénoms
  internes (« Kévin » faisait croire à un homme), « le personnage 1… » + espèce voulue, remarques « chat au lieu d'un humain » /
  « même apparence » écartées ; équipe : un défaut CORRIGÉ par son contrôleur compte comme bon (boucles de Whisper, téléphone retiré,
  appel refusé, désaccord son / image repris par le fil du dialogue, deux transcriptions dont chaque désaccord est tranché).
  **Compte rendu corrigé tout de suite** (précision de l'auteur, 7 novembre : les problèmes signalés dans le compte rendu de chaque
  vidéo doivent être réglés, pas seulement affichés ; `moteur/compte_rendu.py`) : pendant la fabrication d'un son TikTok, après le
  contrôle de la vidéo finie, les points à vérifier + remarques du jury + contrôles « à revoir » sont écrits comme une remarque d'auteur
  (`compte_rendu.texte`, sans les avis de goût ni les défauts techniques) et passent au correcteur de « Dis ce qui ne va pas »
  (`remarque.appliquer(…, memoriser=False)`) ; seuls les passages touchés sont redessinés (depuis la copie « _avant_boucle »), la vidéo
  est recontrôlée (verif_finale + jury) et gardée seulement si la confiance monte (à égalité : la note du jury) ; 2 tours au plus
  (COMPTE_RENDU_TOURS), jamais au-delà de la limite de temps, COMPTE_RENDU=0 pour couper. Vidéos déjà faites : fiche d'une vidéo TikTok
  « 🛠️ Corriger les n problèmes signalés » et onglet TikTok « 🛠️ Corriger les vidéos signalées » (non publiées, avec points à vérifier
  ou confiance < 70, 10 au plus) -> refaire « fichier|compte_rendu » ; la moins sûre des deux versions est retirée (sortie/.perdante),
  jamais une vidéo publiée ou cochée « À publier ».
- **Liste du 11 novembre 2026 (choix de l'auteur 1, 3, 4, 9)** : **jeu copié sur l'original** (1 + 3, `moteur/jeu_original.py`,
  JEU_ORIGINAL=0) : `visages.lire` (MediaPipe, 8 images/s, lecture gardée en mémoire pour le témoin et le jeu) note pour chaque visage
  ses expressions (sourire, sourcils levés / froncés, yeux plissés / écarquillés, bouche bée, moue), l'inclinaison et les mouvements
  de la tête, et le geste de la main la plus proche (Gesture Recognizer : index, pouce levé / baissé, V, main ouverte, poing ; MAINS=0) ;
  chaque visage suivi est rendu au rôle qui dit ses répliques (bouche qui bouge ; piste muette vue en même temps = l'autre rôle) ;
  sk["_jeu_original"] (4 valeurs / s) -> `cartoon.pose` -> `jeu_original.appliquer` : émotion lue seulement si rien de fort n'est déjà
  joué, sourcils et yeux d'après l'ÉCART au visage habituel de la personne, tête penchée / tournée / baissée d'après ses MOUVEMENTS,
  geste des doigts sur la main droite libre, bras tendu sur le côté à hauteur de poitrine (`BRAS_DOIGTS` : une main levée passait
  devant la grosse tête), doigts dessinés par `croquis.main` (formes index, deux, pouce, pouce_bas, poing ; p["doigts_d"]).
  **Dessins animés ignorés** : visage peint en aplat (`visages._plat` : dessin 0,84-0,92, vraie peau 0,58-0,74 ; PLAT_MAX 0,78) ou
  visages vus moins d'un quart du temps de parole -> rien de recopié. NB : la plupart des sons repris viennent de chaînes de dessins
  animés (vignianimation, yan_animation0, kodanimation…) : le jeu copié ne sert que pour les vidéos avec de vraies personnes.
  **Objets vus dans l'original** (4, `moteur/objets_vus.py`, OWL-ViT de Google, Apache 2.0, une image / 1,5 s, ~30 s par vidéo,
  OBJETS_VUS=0) : objets tenus seulement (téléphone, verre, tasse, livre, sac, parapluie, fleurs, cadeau, pizza, micro…, jamais
  l'ordinateur de bureau), vus sur 2 images au moins, donnés au personnage qui parle à ce moment si sa réplique n'a pas d'objet ;
  marche aussi sur les dessins animés ; le téléphone caché par la main à l'oreille n'est pas vu. Cache des modèles : hf-ecoute-v3.
  **Nom du compte** (9) : le petit logo existait mais il était caché par la barre du haut de l'appli TikTok (y = 118) et disait
  « Petits.Dramas » : il affiche maintenant le compte (`marque.compte`, TIKTOK_COMPTE, sinon @petitsdramas), à y = 215 (FIL_Y), et
  n'apparaît qu'après le titre (jamais par-dessus). **Bouton « 🔔 Abonne-toi pour la suite »** (demande de l'auteur du 23 novembre) : petit bouton rouge façon
  TikTok juste sous le nom (`marque.filigrane`, même apparition que le logo ; texte = réglage ABONNE_HAUT, « 0 » pour l'enlever ; la cloche
  est dessinée : la police de la chaîne n'a pas d'emoji).
- **Liste du 11 novembre 2026, 2e partie (choix de l'auteur 7, 8, 9, 14, 15, 20)** : **hashtags à risque** (7, `legende.RISQUES`,
  `hashtag_sur`, `sans_risque` ; contenu adulte, drogue, violence, automutilation, « follow4follow »… ; mots courts comparés en entier :
  « charmeur » ou « armée » restent ; HASHTAGS_INTERDITS pour en ajouter ; aussi retirés des anciennes descriptions à l'envoi) ;
  **variété du fil** (8, `publication_auto.alterner` + `alternerPubli` du site : changer de créateur ET de lieu d'une publication à
  l'autre, sinon au moins de créateur ; lieu = historique "recette", sinon la réalisation du sketch) ; **nouveaux créateurs** (9,
  `moteur/decouverte.py`, workflow vitrine.yml chaque lundi) : comptes cités « @… » dans les titres de vos créateurs et des originaux
  (la recherche par hashtag est cassée dans yt-dlp et tikwm refuse les robots), 30 vérifiés au plus (8 vidéos de 8 à 150 s, publié
  ces 30 jours, médiane ≥ 5 000 vues), 6 proposés (episodes/decouvertes.json ; site : « ➕ » / « 🚫 » dans « Mes profils » ; bouton
  « 🔄 Chercher maintenant » à côté du titre (demande de l'auteur du 21 novembre) = vitrine.yml tout de suite, liste relue à la fin) ; essai
  du 11 novembre : @enzolefrere, @aguerin30, @42malek, @brutuslerobuste, @jawedyoussef ; **paliers d'abonnés** (14, `moteur/paliers.py`
  après chaque relevé de stats.yml : 500, 1 000, 2 000… -> vidéo « merci » sur un script, vidéo manuelle jamais publiée seule, alerte ;
  episodes/paliers.json ; paliers déjà passés au 1er passage jamais fêtés après coup ; PALIERS=0) ; **vitrine du profil** (15,
  `moteur/vitrine.py`, chaque lundi : 3 bios de 80 caractères au plus par l'IA gratuite, sinon toutes prêtes ; 3 vidéos à épingler,
  les plus vues de créateurs différents ; logo à télécharger ; episodes/vitrine.json ; site : « 🏪 Vitrine du profil ») ; **registre
  des pannes** (20, `moteur/pannes.py` à la fin de chaque fabrication : lignes d'erreur / de repli du journal ramenées à leur forme
  (sans chiffres, liens, chemins, citations), comptées par jour, oubliées après 90 jours ; episodes/pannes.json, additionné par
  `fusion.FUSIONNES` ; site : Réglages → « 🧯 Registre des pannes », 30 derniers jours). Compte réel de la chaîne : **@petitsdramas**
  (`marque.COMPTE`, le logo disait « @petits.dramas »). NB du 11 novembre : le journal montre le crédit ElevenLabs épuisé (isolation et
  transcription passent par les outils gratuits).
- **Pas de personnage en trop (remarque de l'auteur du 11 novembre : 3 personnages au lieu de 2 quand on parle d'une personne absente)** :
  analyse des vidéos « grand frère » (yan_animation0) et « Débat loyer » : la séparation des voix trouvait 3 voix (doubleur qui change
  sa voix, ou message vocal du frère) -> 3 personnages, alors que l'original n'en montre que 2 ; et « Voilà, voilà mon frère » était
  pris pour une présentation (frère dessiné à côté). Corrections : Gemini dit qui est VISIBLE (`video_ia` : "visible", `visibles`,
  `voix_hors_champ` ; une personne dont on parle n'est pas un personnage) ; `equipe.presents` (fin du casting voix, PRESENTS=0) :
  plus de voix que de personnes à l'image (Gemini, sinon `nb_personnes` des mouvements ; jamais quand une seule personne est vue)
  -> la voix d'un message vocal / appel (Gemini, ou voix qui n'arrive qu'après « il m'a envoyé un vocal », « écoute ça »…) reste
  entendue et sous-titrée mais n'est pas dessinée (réplique "narrateur" + "_hors_champ" : sans carton de titre) ; sinon ses phrases
  retournent aux personnes à l'image, tour à tour ; « voilà » ne présente plus personne et jamais un absent (vocal, appel, pas là) ;
  son TikTok : jamais plus de personnes dessinées (qui parlent + muets) que dans l'original (`studio.compagnons`, sk["doublage"]["nb_vus"]).
  Aussi : textes de l'IA rendus en `{'texte': …}` (sous-titres « {'texte': 'Avec toi.'} » de « Robin, il faut que je te dise »)
  remis en texte (`doublage.texte_ia`).
  Même analyse : « Mais t'es où ? » répété dans une dispute (= « tu dis n'importe quoi ») faisait croire à un appel (écran coupé en
  deux) : `studio.appel_devine` compte les FORMES différentes des mots de l'appel, et avec une seule personne à l'image (créateur qui
  joue les deux rôles) « t'es où » / « je suis au… » seuls ne suffisent plus.
- **Outils libres du 11 novembre 2026 (choix de l'auteur 1, 2, 3, 4, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15)** : chaque outil a son
  interrupteur (réglage `=0`) et un repli sur l'ancien fonctionnement ; aucun appel payant. **Homme / femme** : inaSpeechSegmenter
  (INA, MIT, tensorflow-cpu installé à part ; `voix_genre.ina`, vote 1,5, INA_GENRE=0) et Praat (parselmouth, GPL ; longueur du conduit
  vocal sur F3/F4, réglée sur Jojo / Kévin / Lila : homme ≥ 16,35 cm, femme ≤ 16,2 ; `voix_genre.vtl`, vote 1, PRAAT=0), mesurés par
  `cartoon` (sk "_voix_ina", "_voix_vtl", "_voix_vtl_genre", une fois par rôle) et comptés dans `studio.genre_voix`. NB : une voix
  d'homme accélérée (dessin animé) sonne « femme » pour ina : Gemini (vote 2) reste le premier témoin. **Silero VAD** (MIT,
  `ecoute.parole`, VAD=0) : début de la parole (`doublage.debut_parole`) et mots écrits là où personne ne parle retirés (3 de suite au
  moins : `ecoute.mots_sans_voix`, ingé son). **WeSpeaker** (ResNet34 ONNX, CC-BY 4.0, `moteur/wespeaker.py`, outils/wespeaker,
  WESPEAKER=0) : 2e empreinte mise bout à bout avec ECAPA dans `locuteurs.rediariser` (`_avec_wespeaker` ; même voix ≈ 0,6, voix
  différentes ≈ 0,1). **emotion2vec+** (FunASR, `ecoute.emotion2vec`, EMOTION2VEC=0) : colère, joie, tristesse, SURPRISE, PEUR
  entendues (repli SpeechBrain). **pyloudnorm** (MIT, `jt.filtre_volume`, VOLUME_STATIQUE=0) : un seul réglage de volume pour toute la
  vidéo (-14 LUFS) + limiteur, au lieu du loudnorm dynamique. **Rhubarb Lip Sync** (MIT, `moteur/rhubarb.py`, outils/rhubarb téléchargé
  par emission.yml / pre_ecoute.yml, RHUBARB=0) : formes de bouche lues dans la voix (sk "_rhubarb"), elles remplacent celles du texte
  pour les sons TikTok (~2 s pour 10 s de voix). **TransNetV2** (MIT, `moteur/plans_video.py`, TRANSNET=0) : vraies coupes de
  l'original pour analyse_video et le témoin visages. **Grounding DINO + SAM 2** (Apache 2.0, `moteur/personnes_vues.py`,
  PERSONNES_VUES=0) : une image / 1,5 s, personnes (vraies ou dessinées) et objets tenus en une passe ; nombre de personnes vues
  ensemble -> `equipe.presents` et sk["doublage"]["nb_vus"] quand Gemini manque ; objets -> `objets_vus` (OWL-ViT en repli) ;
  silhouettes SAM 2 au début de chaque plan puis mouvement DANS chaque silhouette (décor et caméra retirés) -> témoin « qui parle »
  (poids 0,8). **Note de beauté** (prédicteur LAION v1, `moteur/beaute.py`, BEAUTE=0) : parmi les 3 décors semi-réalistes, le plus
  beau des cadrages pas plus de 25 % plus zoomés que le meilleur. **LanguageTool** (service public gratuit, `moteur/orthographe.py`,
  ORTHOGRAPHE=0) : sous-titres et description, seulement ce qui ne s'entend pas (accents, terminaisons muettes ajoutées) ; « J'sais
  pas » et les noms propres ne bougent jamais. **Pas fait** : RIFE (9) et LaMa (14) : leurs poids ne se trouvent que sur des copies non
  officielles, dans un format qui peut cacher du code (refusé par sécurité). Cache des modèles : hf-ecoute-v4 (+ outils/rhubarb,
  outils/wespeaker) ; venv refait une fois (contraintes.txt). Tests : ces outils sont coupés par défaut (`TestOutilsLibres`).
- **Registre des pannes du 15 novembre 2026 (demande de l'auteur : régler ce qui revient)** : Gemini « quota dépassé » (429) coupait
  Gemini pour toute la vidéo dès le 1er modèle : chaque modèle gratuit a SON quota -> modèle suivant ; limite « à la minute » -> attente
  du délai demandé (60 s au plus) ; « réponse trop lente » (timeout) -> 2e essai puis modèle suivant (`reseau._appel_openai`, texte de
  l'erreur gardé pour reconnaître un vrai quota épuisé). Aussi relevé dans le journal : corrections du compte rendu coupées à 1 500
  jetons (`remarque`, 4 000 maintenant) ; notification « vidéo prête » qui disait « note 0/100 » (note d'écriture des sketchs) ->
  confiance, jury et points à vérifier (`principal.resume_alerte`, sortie « resume » d'emission.yml) ; temps par étape faussés (contrôle
  de la vidéo finie et corrections du compte rendu comptés dans « jury » : étapes à part ; pas d'alerte « plus lent » sur une étape
  d'habitude < 1 min ni sur l'attente dans la file : `progression.lents`).
- **Liste du 15 novembre 2026 (choix de l'auteur 1, 4, 8, 14, 17, 18)** : **sous-titres karaoké avec un VRAI contrôle des paroles** (1,
  `jt.karaoke`, KARAOKE=0) : le mot dit passe en jaune à l'instant où on l'entend (instants des mots calés sur la voix) ; un mot affiché
  n'a un instant que s'il est retrouvé dans le son (même mot, ou corrigé à la même place avec le même début) ; moins de 85 % retrouvés
  ou ordre impossible -> sous-titres normaux pour cette réplique ; après la vidéo, le son de la vidéo FINIE est réécouté et l'écart
  mot jaune / mot entendu mesuré (`verif_finale.controle_karaoke` : > 0,3 s en médiane = point grave « karaoké décalé » ; le compte
  rendu retire alors le karaoké : sk["_sans_karaoke"]) ; **longs silences raccourcis** (4, `doublage.silences_a_couper` /
  `couper_silences` / `decaler`, SILENCES_COURTS=0) : blanc > 1 s sans voix (Silero) ni rire / souffle (voix isolée) ramené à 0,45 s,
  coupé au même instant dans la vidéo d'origine, la piste, le son mono et la voix ; sk["doublage"]["silences"] rejoué par « Corriger qui
  parle » ; **profils disparus** (8, `profils_tiktok.surveiller`, stats.yml une fois par jour, PROFILS_VEILLE=0) : introuvable deux jours
  de suite ou rien publié depuis 30 jours -> episodes/profils_etat.json, alerte téléphone, bandeau + « Retirer » dans « Mes profils » ;
  **courbe des vues des 48 premières heures** (14, `stats.noter_courbes` -> episodes/courbes.json, un point par relevé pendant 72 h,
  gardé 45 jours ; fiche d'une vidéo publiée : sa courbe en jaune, la médiane des autres en pointillés, « ×n la moyenne ») ;
  **meilleure heure selon le jour** (17, `stats.meilleure_heure_publication(jour=…)` : 6 vidéos au moins ce jour-là, sinon l'heure de
  la semaine ; `publication_auto.creneaux(…, jour)`, CONF["heures_jours"] et calendrier du site) ; **sujets qui marchent** (18,
  `recette.mots_gagnants` / `bonus_sujet` : mots et hashtags du titre des sons repris, 3 vidéos au moins, ±15 au potentiel d'un son ;
  créateurs et durée étaient déjà pris en compte). Réglages (Style) : cases « Sous-titres karaoké » et « Raccourcir les longs silences ».
  **Heure des statistiques affichée** (demande de l'auteur du 15 novembre) : sous la case « Heure choisie par les statistiques »
  (`#heureStats`, `site.heuresStats` = même calcul que `stats.meilleure_heure_publication`, refait dans l'appli à chaque relevé des vues :
  l'affichage et le calendrier suivent tout seuls quand l'heure change) : heure d'aujourd'hui et de demain, et de chaque jour.
- **Audit du 17 novembre 2026 (choix de l'auteur 1, 2, 8, 11, 14, 16, 19, 20, 21, 22, 23, 25, 29, 32)** : **contrôle IA trié**
  (`verif_finale.trier_ia` : les 132 anciennes remarques relues ; sous-titres, goût (« trop neutre »), âge / genre, personnes absentes,
  « question 3 non validée », décalé / flottant, animal voulu = fausses alertes écartées ; seuls les vrais défauts du dessin (bras en
  double, tête coupée, déformé) restent graves) ; **Gemini ÉCOUTE les passages en doute** (`video_ia.ecouter`, son mono 32 kb/s, ECOUTE_GEMINI=0) :
  désaccords des deux transcriptions encore ouverts après la 3e écoute (`equipe.departager`, avant l'IA texte) et sous-titres de la
  vidéo finie signalés faux (confirmé par Gemini = pas de point ; Gemini entend lui aussi autre chose = point grave) ; **décors variés**
  (`decors.recents` / `noter_usage`, decors/utilises.tsv fusionné : un décor de la banque déjà montré dans les 7 jours n'est pas repris,
  nouveau tirage `variante` si le budget le permet ; DECORS_VARIES=0) ; **publier plus vite quand ça décolle** (`publication_auto.decolle`
  / `avancer` : vidéo publiée < 48 h à plus de 2× la médiane des vues à 6 h (episodes/courbes.json) -> la vidéo en attente du même
  créateur, sinon du même lieu, passe en tête ; DECOLLE=0) ; **commentaire à épingler** (`legende.commentaire` : champ "commentaire" de
  l'IA, sinon « Team X ou team Y ? » avec les prénoms appelés, sinon une question générale ; historique "commentaire" ; fiche : « 💬
  Commentaire à épingler » + 📋 Copier ; TikTok ne laisse pas un robot épingler) ; **rappel avant expiration de la clé GitHub de
  l'appli** (date lue dans la réponse de GitHub quand il la donne, sinon champ « 📅 Date d'expiration » de Réglages → Connecter ;
  bandeau 14 jours avant, rouge les 3 derniers ; « jt_cle_expire » sur l'appareil) ; **dépôt allégé** (le téléchargement était déjà
  « dernière version seulement » ; maquettes (62 Mo, jamais lues) et anciens décors (style croquis + fichiers sans index, ~39 Mo)
  retirés du dépôt et rangés dans la release « archives-fichiers » par le workflow ranger.yml : dézipper à la racine pour les remettre ;
  les décors croquis seraient refaits si STYLE_DECOR=croquis revenait) ; **plus d'erreur silencieuse** (`pannes.avale` : les 51
  « except Exception: pass » écrivent « erreur avalée dans fichier.fonction » une fois par endroit -> registre des pannes ;
  moteur/pannes.py ajouté aux téléchargements partiels d'emission.yml et garde.yml) ; **dessin découpé** (bande son sortie de
  `cartoon.rendre` -> `cartoon._bande_son`, son identique à l'octet près ; `tache`, `keystone`, `rembobine`, `teinte_lut` remontés au
  niveau du module ; le reste de `rendre` dépend de dizaines de variables partagées : à découper petit à petit, toujours en vérifiant
  le son et l'image avant / après) ; **code des sketchs rangé** dans `moteur/sketchs/` (actu, serie, casting, realiste, betisier,
  voix_auteur, voix_design ; un petit fichier garde l'ancien nom dans moteur/ : « import actu » marche toujours) ; **tests découpés
  par sujet** (tests/commun.py = préparation commune ; test_ecriture, test_dessin, test_son_voix, test_site_publication, test_listes ;
  `python -m unittest discover -s tests`) ; **📅 Ma semaine** (onglet TikTok : vidéos fabriquées et publiées, vues gagnées
  (stats.json "vues_hist", un relevé par heure), abonnés gagnés, dépenses, confiance moyenne) ; **coût de chaque vidéo**
  (`principal.cout_estime` : Claude + ElevenLabs 0,00022 $ / caractère + GPU Modal 0,00031 $ / s ; historique couts "total_usd" et
  "modal_mesure_usd" = vraie dépense Modal pendant la fabrication ; ligne « 💶 Coût de cette vidéo » dans la fiche).
- **Registre des pannes relu le 19 novembre 2026 (demande de l'auteur : tout régler et que ça ne revienne plus)** : 23 lignes, dont
  la moitié n'étaient pas des pannes. **ElevenLabs** : le crédit était épuisé (offre gratuite 10 000 crédits), le robot le savait au
  départ (`reseau` -> ELEVENLABS=0) mais l'appelait quand même 2 à 4 fois par vidéo (~40 s perdues, une panne notée à chaque fois) :
  `doublage.eleven_ok` / `_eleven_echec` (crédit épuisé ou clé refusée = plus appelé jusqu'à la fin de la fabrication, Demucs et
  Whisper directement) ; **contrôle IA** : réponse vide -> 2e essai avec une autre IA (`verif_finale.liste_ia`, `reseau.claude(exclure=)`) ;
  **morceaux du dessin partagé** : 404 = release temporaire refaite entre-temps -> relue (`dessin_partage`) ; **messages techniques des
  bibliothèques coupés à la source** (TF_CPP_MIN_LOG_LEVEL, GLOG_minloglevel, TRANSFORMERS_VERBOSITY dans emission.yml, pre_ecoute.yml,
  dessin.yml ; avertissement torchcodec de pyannote masqué : le son lui est donné déjà en mémoire) ; **le registre ne compte plus**
  (`pannes.BRUIT` / `BANAL`) : messages des bibliothèques, textes de l'IA recopiés au journal (jury, scène reconstituée, « manque par
  rapport à l'original »), nouveaux essais automatiques (« erreur 503 passagère, nouvel essai »), garde-fous qui ont joué (« proposés
  par l'IA refusés »), crédit ElevenLabs épuisé (voyant des crédits) ; les anciennes fausses pannes sont retirées du registre au
  prochain passage (`pannes.ajouter`). **Prévention** : image NeMo de Modal passée de Python 3.10 à 3.11 (Modal 1.7 refusera 3.10 ;
  modal~=1.6 figé dans contraintes.txt ; musique_modal.py, des sketchs, est encore en 3.10 : à changer si on la relance).
  Restent des pannes de Google (Gemini surchargé, 503) : le relais vers l'IA suivante marche.
- **Décors et personnages en parfaite corrélation avec l'audio (choix de l'auteur du 20 novembre 2026 : 1-7, 9-16, 18-23, 25, + triple
  contrôle avec correction automatique avant la vidéo et avant le site)** : **fiche de tournage** (`moteur/fiche_tournage.py`, FICHE=0
  pour couper), écrite une fois à la fin de l'écoute (`doublage.preparer`) puis suivie par tous les postes : Gemini écoute ET regarde
  l'original en entier (repli : IA de texte sur le dialogue, puis règles seules) -> lieu exact (anglais), intérieur, moment, météo,
  occasion, ambiance, niveau de vie, 3-5 détails de l'histoire, lumière, panneaux en français, écran du téléphone, animations ; par
  personnage : genre, âge, corpulence, taille, coiffure et couleur, barbe, lunettes, tenue, haut et couleur, ÉTAT de la tenue, métier ;
  par réplique : émotion, intensité, geste, cible (« toi ! »), objet, action (tenir, téléphone à l'oreille, boire, manger, donner,
  poche, montrer, pianoter), signe d'émotion ; réactions de celui qui écoute AU BON MOT. Indices sans IA : paroles (`indices_texte` :
  « 3h du mat' », « il fait trop chaud », objets cités `OBJETS_MOTS` -> mains ou décor, occasion, niveau : loyer / bordel / villa),
  bruits de fond (`indices_son` : CLAP pluie, orage, sirène, klaxon, télé, chien… 2 s au moins), écho de la voix (`echo` : carrelage).
  **Triple contrôle** (bulletin de l'équipe, poste « fiche de tournage ») : 1. règles (`controle_regles` : ce qui est DIT gagne sur
  l'IA, maillot hors plage, pyjama dehors, robe sur un homme, enfant barbu, état de tenue que rien ne justifie, signe contraire à
  l'émotion, téléphone dont on ne parle pas, objet cité absent -> ajouté, enseigne dans un lieu privé, réaction à sa propre réplique) ;
  2. une 2e IA d'un AUTRE fournisseur relit la fiche contre le dialogue (`controle_ia`, champs autorisés `CHAMPS_AUTORISES`,
  FICHE_2E_AVIS=0) ; 3. ce que l'image de l'original a montré (`controle_image` : lieu et homme / femme vus) puis les règles une
  dernière fois. `appliquer` -> sk["studio"] (moment, lieux, personnages, tenues_fiche, metiers, jeu, reactions, ambiances, animations,
  panneaux, ecran_tel, lumiere_ambiance, interieur) et découpage (décor composé : lieu + niveau + « with » 3 détails).
  **Décors** : description = fiche (6), lumière de l'ambiance ajoutée (7, `LUMIERE_AMBIANCE`, jamais la nuit si on dit qu'il fait jour) ;
  Gemini choisit le tirage qui colle le mieux à la fiche parmi les bien cadrés et repère fenêtre / télé / panneau vide (9,
  `choisir_decor`, decors.ZONES, banque `<clé>_zones.json`, DECOR_GEMINI=0) ; composition copiée sur l'original (10,
  `decors.guide_original` : image où les personnes prennent le moins de place + leurs boîtes ; Modal : profondeur Depth Anything,
  personnes effacées, ControlNet depth SDXL « diffusers/controlnet-depth-sdxl-1.0-small », influence 0,45, 2 tirages guidés + 1 libre ;
  COMPO_ORIGINALE=0) ; décor de la banque repris seulement s'il colle à la fiche (11, `decor_convient`) ; partie 2, 3… : même décor
  (12, sk["_decors_cles"] -> `suites.preparer` -> sk["_suite_decors"], SUITE_DECORS=0). **Personnages** : casting et tenue de la fiche
  (13, `studio.habiller_fiche`, jamais par-dessus un costume imposé ou de métier, choix de l'auteur toujours prioritaire) ; état de la
  tenue dessiné (14, `perso_croquis.details` : mouillée + flaque, auréoles de sueur, tache, accroc ; maquillage qui coule dans
  `croquis.visage`) ; expression qui suit la voix PENDANT la phrase (15, `cartoon.emo_voix` : voix qui monte = colère qui grandit,
  voix qui retombe = abattement, tenue 0,4 s, EXPRESSION_VOIX=0) ; réaction de celui qui écoute au mot exact (16, `REAC_F`, instant du
  mot `t_mot`) ; « toi ! » = doigt pointé, « tiens » = l'objet passe de main en main (18) ; objet qui arrive quand on en parle, sert
  (boire, manger bouche pleine, montrer, pianoter, à l'oreille) puis repart ou va dans la poche (19) ; signes d'émotion au moment fort
  (20 : veine, nuage qui pleut, cœurs, étoiles, goutte, fumée des oreilles ; SIGNES=0). **Détails** : étiquette de l'écran du
  téléphone au-dessus de la tête (21, « Maman », seulement pour l'appel voulu par la fiche ; ECRAN_TEL=0) ; panneaux du décor écrits en
  français (22 : panneaux de la fiche d'abord, aussi dans le panneau vide repéré par Gemini) ; animations (23 : vapeur du café / de la
  poêle tenus, télé qui scintille, pluie dans la fenêtre ou dehors, tout le monde sursaute sur une porte qui claque / un verre cassé /
  le tonnerre ; ANIMATIONS=0). **Contrôle final « fidèle à l'audio »** (25, `fiche_tournage.fidelite` dans `verif_finale.verifier`,
  FIDELITE=0) : Gemini regarde et écoute NOTRE vidéo finie avec la fiche et le dialogue ; chaque écart = point grave « fidélité à
  l'audio », avec la correction de la fiche quand c'est possible ; le compte rendu (`principal.corriger_compte_rendu`) applique ces
  corrections (`corriger_depuis_points` : fiche -> studio, décor repeint si lieu / moment / météo changent) en plus de « Dis ce qui ne
  va pas », redessine et garde la meilleure version AVANT l'archivage et le site. Pas fait (non choisis) : 8, 17, 24.
- **Audit des 10 vidéos du 20 novembre 2026 (demande de l'auteur : tout ce qui ne va pas, et que ça ne revienne plus)** : outil
  d'audit indépendant (empreinte ECAPA de chaque réplique comparée à la voix moyenne de chaque personnage + hauteur de la voix).
  **Répliques sur le mauvais personnage** (remarque de l'auteur sur « Orientation scolaire ») : `equipe.voix_finales` à la fin de
  l'écoute (`doublage.preparer`, après scripte et monteur) : chaque réplique de 0,6 s ou plus comparée à la voix MOYENNE de chaque
  personnage (ses autres répliques) ; nettement plus proche de l'autre voix (écart ≥ 0,12, 0,09 si les voix sont bien distinctes)
  -> elle change de personnage ; rien si les deux voix moyennes se ressemblent trop (> 0,85 : même voix, le dialogue décide), une
  réplique sur 5 au plus, 2 passes ; VOIX_FINALES=0. Banc d'essai sur les vraies vidéos : 12 erreurs corrigées (« Ce n'est pas toi qui
  poses les questions », « Et toi tu deviens quoi », « Forcément, ça me fait des frais », 6 dans « Pire date »…), aucune réplique juste
  déplacée. **Personnage qui change de tête au milieu** (dessin partagé) : les machines d'aide recevaient l'état du DÉBUT du rendu,
  avant la mesure homme / femme (inaSpeechSegmenter / Praat absents chez elles), sans panneaux ni zones du décor -> autre casting :
  `cartoon.figer_pour_aides` (mesures des voix + decors.PROFONDEURS / PANNEAUX / ZONES / SEMI passés, `dessin_aide` les remet).
  **Fiche de tournage** : écrite seulement pour le son CHOISI (`principal`, plus dans `doublage.preparer` : elle était refaite pour
  chaque son écouté, quota de Gemini épuisé, écoute de 44 min, et la fiche d'un son écarté se mélangeait à celle du bon) ; lieu vu par
  Gemini rangé dans sk["doublage"]["lieu_ia"] ; « je dors plus » / « la nuit » ne mettent plus la scène de nuit ; « va te faire
  cuire » n'est plus une poêle ; un objet retiré par la 2e IA n'est plus remis par les règles (F["_retires"]) ; plus de « tiled walls »
  partout (écho non mesuré) ; jamais une coupe de fille sur un homme ; panneaux = le TEXTE entre guillemets, jamais la description
  (`texte_panneau`) ; le contrôle final ne peut plus inventer une météo (pluie vue dans NOTRE peinture). **Dessin** : pluie sur toute
  l'image seulement dehors (`cartoon.DEHORS_LIEUX`), sinon dans la fenêtre ; visage qui rosit peu à peu en colère (moyenne de la voix
  sur 0,6 s, `perso_croquis` : teint mêlé, plus de « cercle rouge » qui clignote) ; deux personnages plus écartés (260 / 820 au lieu de
  285 / 795, aussi `semi_realiste.PIEDS_X` : deux « petits » à grosse tête se touchaient) ; accoudé au comptoir seulement pour celui
  qui y travaille (métier) ; à 3 personnages : places 165 / 540 / 915 (au lieu de 190 / 540 / 890) et personne ne s'avance sur
  l'autre ; pendant un appel, « je suis couché / au lit » = chambre, « chez moi » = salon, « au boulot » = bureau
  (`studio.lieux_devines` : l'homme couché était dessiné dans la rue) ; panneau « Affiche: X » -> « X » ; le dernier contrôle des voix
  marche aussi avec un 3e personnage qui dit deux mots (le serveur). **Pannes** : modèles Gemini retirés sautés (`reseau.gemini_disponibles`, liste lue chez Google ;
  « gemini-2.5-flash » répondait 404 à chaque appel ; `video_ia.MODELES`) ; NeMo réparé (pyarrow>=15,<17 dans l'image Modal) ; tikwm
  (biographies) plus redemandé après un refus 403.
- **Vues dans le monde (analyse du 21 novembre 2026, choix de l'auteur 1, 2, 3, 7)** : les vidéos sont vues surtout en France parce que
  TikTok montre d'abord une vidéo aux gens qui la comprennent (voix, texte à l'écran, description, hashtags, pays du compte) et que nos
  vidéos (322 vues en médiane) sortent rarement du « premier essai » (petit groupe de 200-500 personnes). Pas de chiffres par pays dans
  le relevé (TikTok Studio → Spectateurs → Lieux). **Créneau francophonie** (1, `publication_auto.jour_franco` / `creneaux(…, date)`,
  site `jourFranco` / `creneauxPubli`) : un jour sur deux (jours impairs depuis 1970), la DERNIÈRE vidéo du jour part à PUBLI_HEURE_FRANCO
  (22:30 par défaut = fin d'après-midi au Québec) ; même nombre de vidéos par jour ; PUBLI_FRANCO=0 pour couper ; **seulement avec DEUX
  vidéos par jour, et alors TOUS les jours** (remarque de l'auteur du 24 novembre : avec une vidéo par jour à 7 h 30, c'était elle qui
  partait à 22 h 30 un jour sur deux, jusqu'à 39 h sans publication ; choix de l'auteur : 2 vidéos par jour, 7 h 30 pour la France et
  22 h 30 pour la francophonie chaque jour, case « Deux vidéos par jour » (PUBLI_DEUX) ; la 2e heure PUBLI_HEURE2 est alors remplacée
  par PUBLI_HEURE_FRANCO ; `publication_auto.creneaux` et `creneauxPubli` du site) ; **francophonie des
  descriptions** (2, `legende.FRANCE_SEULE` / `francophone` : jamais #france, #paris, #tiktokfrance, #fyp, #pourtoi… y compris retirés
  des anciennes descriptions à l'envoi ; niche + #francophone #humourfrancophone ; consigne de l'IA : légende comprise dans tous les pays
  francophones ; FRANCOPHONIE=0) ; **sous-titres anglais** (3, `moteur/anglais.py` : traduction de chaque réplique par l'IA gratuite,
  2 essais, refusée s'il manque une ligne ; sk["_anglais"] ; ligne anglaise plus petite juste au-dessus du sous-titre français, un morceau
  par groupe de sous-titres (`anglais.repartir`, `jt.carton_en`) ; réglage SOUS_TITRES_EN : « essai » par défaut = les 10 prochaines
  vidéos TikTok (historique "anglais"), « 1 » toujours, « 0 » jamais) ; **rétention** (7) : titre d'ouverture de 30 caractères / 6 mots au
  plus (`ecrire.titre_net(…, 32)` sur "titre_accroche"), 1re parole dans la 1re demi-seconde (`doublage.DEBUT_MAX` 0,5 s, marge 0,2 s ;
  `attente_premier_mot` limite 0,6 s) ; bloc « 📈 Ce qui marche » : **essais en cours** (`recette.ESSAIS` : créneau francophonie et
  sous-titres anglais comparés sur les vidéos depuis le 21 novembre) et **🚀 vidéos sorties du premier essai** (`recette.sorties` :
  1 000 vues et 3 × la médiane au moins, et ce qu'elles ont en commun). Pas fait (non choisis) : 2e compte en anglais, YouTube Shorts /
  Instagram Reels, bonus aux sons drôles sans les mots, carte des pays. Déconseillé : doublage des voix en anglais (coût, jeu perdu, droits).
  **Fausse alerte « profils introuvables » (21 novembre)** : depuis le 17 novembre la veille des profils déclarait les 8 créateurs
  « introuvables » (l'auteur en a retiré de « Mes profils ») : `profils_tiktok._ytdlp` importait `doublage` (numpy, absent de la machine
  des statistiques) et plantait avant d'interroger TikTok. Réparé (`profils_tiktok.VARIANTES`, curl_cffi installé dans stats.yml) ;
  et si AUCUN profil ne répond d'un coup (3 ou plus), c'est notre lecture qui est en panne : rien n'est compté ni signalé.
- **Registre des pannes relu le 21 novembre 2026 (demande de l'auteur : tout régler et que ça ne revienne plus)** : 17 lignes, toutes
  réglées ou fausses pannes ; registre vidé (une panne qui revient réapparaît ; `pannes.fusionner` : une panne retirée pendant une
  fabrication ne revient que par ses NOUVEAUX cas). **Modèle Gemini mort** : « gemini-2.5-flash » est encore dans la liste de Google
  mais répond 404 -> `reseau.gemini_mort` / GEMINI_MORTS : plus appelé jusqu'à la fin de la fabrication (video_ia, fiche_tournage,
  relais `_appel_openai`) ; « gemini-2.5-flash-lite » ajouté aux modèles voulus. **Gemini qui écoute les passages en doute**
  (`video_ia.ecouter`) : seuls les passages (± 0,6 s) mis bout à bout (son 3 à 10 fois plus court) et 90 s d'attente au plus, un seul
  essai par modèle (avant : son entier, 2 × 180 s, « The read operation timed out », contrôle de la vidéo finie 4 min au lieu de 1) ;
  contrôle « fidélité à l'audio » (`fiche_tournage._gemini_brut`) : 2 modèles au plus, 1 essai de 2 min chacun (il avait pris 10 min).
  **Fausses pannes** (`pannes.BANAL` / `BRUIT`) : ligne « Tendances : … » (« cargo échoué »), décor de la banque écarté exprès, Gemini
  503 / 429 / 404 (relais automatique vers le modèle suivant), « Idée n : », « Remarque comprise ». **Journal de la dernière
  fabrication** : réponse du jury coupée à 4 000 jetons -> 8 000 (`qualite`) ; une correction (« Refaire » compte rendu, remarque, qui
  parle, casting, voix, décors) demandait 6 idées de sketch à l'IA pour rien -> plus d'idées (`principal` : candidats « refaire ») ;
  **remarque « l'invitée doit être dans une poubelle bleue »** : ajoutait une personne à côté -> un HUMAIN peut être dans une
  poubelle ou un carton (`animaux.POUR_HUMAINS`, `contenant_humain` : l'objet devant lui des pieds à la taille, couleur dite
  `couleur_contenant` -> fiche "dans_coul"), le rôle nommé dans la remarque est visé (`remarque.role_par_nom` : « l'invitée »,
  « le présentateur »), « dans une poubelle » n'est plus pris pour un lieu, et aucun figurant n'est ajouté quand un contenant est
  compris ; « boîte de nuit » n'est plus un carton. **vitrine.yml illisible depuis le 15 novembre** (« : » dans le nom d'une étape) : GitHub
  refusait de le lancer (bouton « 🔄 Chercher maintenant » : erreur 422) et la recherche des nouveaux créateurs du lundi ne tournait
  plus -> nom entre guillemets ; test `test_tous_les_workflows_lisibles` (chaque workflow relu, nom et jobs présents).
- **Bonne voix sur le bon personnage, homme / femme (audit de « Pire date amoureux », 21 novembre 2026, remarque de l'auteur : le robot
  se trompe encore de personnage et entre voix d'homme et de femme)** : l'homme parle à 120-150 Hz, la femme à 240-300 Hz, mais
  l'empreinte vocale (ECAPA) confondait les deux voix (ressemblance 0,80) : 10 répliques sur le mauvais personnage, des répliques
  qui mélangeaient les deux (« C'est vrai ? / Pas du tout… »), et la voix de la femme mesurée « homme » ; la vidéo avait en plus été
  refaite deux fois avec les répliques de la 1re fabrication, faite avant le dernier contrôle des voix. **Témoin « hauteur de la
  voix »** : `locuteurs.f0_trames` (hauteur toutes les 10 ms, autocorrélation, sans bibliothèque en plus : 0,4 s pour une minute ;
  mêmes valeurs que pyin), `locuteurs.hauteurs_nettes` (une voix ≤ 175 Hz, l'autre ≥ 200 Hz, rapport ≥ 1,4 : sinon la hauteur ne
  dit rien, par ex. un même doubleur à 187 / 264 Hz) ; 1. **phrase par phrase avant de former les répliques**
  (`locuteurs.temoin_hauteur` dans `doublage.preparer`, après le casting voix) : deux groupes de hauteur (sans regarder les
  étiquettes, correspondance qui change le moins de mots), chaque phrase NETTEMENT d'un côté va à cette voix et ses mots deviennent
  « sûrs » ; une réplique ne mélange plus deux personnes ; 2. **réplique par réplique** (`equipe.hauteur_finale`, au début de
  `equipe.voix_finales`) : réplique du mauvais côté -> l'autre personnage, réplique du bon côté « confirmée » (l'empreinte vocale ne
  peut plus la déplacer), sk["_hauteurs_roles"] ; 3. **homme / femme** (`studio.genre_voix`) : vote 2,5 pour la voix grave = homme,
  l'aiguë = femme (sauf enfant) ; 4. **vidéo refaite** (« Refaire » compte rendu, remarque, casting) : `doublage.depuis_sketch(sk,
  controle=True)` refait passer `voix_finales` (hauteur + empreinte) sur le son re-téléchargé ; 5. **contrôle final « voix et dessin »**
  (`verif_finale.voix_dessin`, VOIX_DESSIN=0) sur le son de la vidéo FINIE : réplique sur la mauvaise voix, personnage à voix de femme
  dessiné en homme (ou l'inverse) = point grave, corrigé DIRECTEMENT par le compte rendu (`verif_finale.appliquer_voix` : réplique
  remise, genre par `_casting_auteur`), sans passer par l'IA. **Garde-fous** : jamais contre l'auteur (« Corriger qui parle » et
  remarques marquent les répliques `_auteur`), jamais si les empreintes sont nettement différentes (< 0,5), jamais si Gemini a vu deux
  personnes du même genre (l'écart = des cris) ni 3 personnes ou plus à l'image, jamais contre le genre que Gemini a vu pour ce
  personnage ; zone du milieu (un quart de l'écart) laissée aux autres témoins. HAUTEUR=0 pour couper. Banc d'essai : « Pire date »
  16 phrases corrigées sur 18 (2 dites très haut, sans doute justes) ; vidéos du 20 novembre : rien déplacé quand aucune voix n'est
  grave (« Manager toxique », « Self-défense »), « Et toi tu deviens quoi » corrigé comme par l'empreinte.
- **« Pire date amoureux » encore fausse (remarque de l'auteur du 22 novembre : le son se trompe souvent de personnage)** : la dernière
  version (21 novembre, 12h47) avait été fabriquée AVANT les contrôles de hauteur de voix (fusionnés à 16h51) et n'avait jamais été
  revérifiée : 57 % de la parole au bon personnage. Trois causes, réglées : 1. **zone du milieu trop large** (`locuteurs.MARGE_HAUTEUR`
  0,25 -> 0,15 de l'écart, aussi dans `equipe.hauteur_finale`) : « Bon, je vais commencer », une femme qui parle bas (224 Hz), restait
  à l'homme ; 2. **phrase où la voix change en cours de route** (« C'est vrai Pas du tout… » : « ? » oublié par la transcription) :
  `temoin_hauteur` coupe la phrase au mot où les deux morceaux sont chacun nettement d'un côté (0,2 s de voix au moins chacun) ;
  3. **ce que Gemini avait vu (un homme ET une femme) était oublié dans une vidéo refaite et au contrôle du soir** (lu dans la mémoire
  de la fabrication en cours, vide quand Gemini ne regarde pas l'original une 2e fois) : la prudence « sans homme ET femme vus »
  annulait alors TOUTES les corrections dès qu'il y en avait beaucoup ; `equipe.hauteur_finale` relit maintenant les "genre_vu" gardés
  dans le sketch. Banc d'essai « Pire date » : 90 % -> 96 % (test : 95 % au moins). **Contrôleur du soir** : revérifie toutes les vidéos
  pas encore publiées (les plus récentes d'abord, CONTROLE_SOIR_VIDEOS 12 par soir), une fois par VERSION des contrôles des voix
  (`controleur_soir.VERSION`, + 1 à chaque amélioration : tout ce qui n'est pas publié est revu) ; vidéo à problème non refaite
  (limite de 3) = reprise le lendemain ; une vidéo déjà refaite par lui (« |compte_rendu|soir » -> historique "refait_par_soir")
  n'est jamais refaite en boucle.
- **Audit complet du 22 novembre 2026 (demande de l'auteur : plus aucun bug)** : code Python (pyflakes), JavaScript du site (syntaxe +
  ESLint « no-undef », chaque `$("#…")` existe dans la page), site ouvert dans un vrai navigateur (Playwright, GitHub simulé avec les
  vraies données : chaque onglet, même masqué, et 8 fiches vidéo, ~30 sortes de boutons chacune, téléphone 420 px et PC 1280 px : 0 erreur,
  pas de débordement), journaux des dernières fabrications et registre des pannes. **Trouvé et réglé** : 1. **robots qui ne tournaient
  JAMAIS** : dans GitHub, `vars.X != '0'` est FAUX quand le réglage n'a jamais été créé (null et '0' deviennent 0) -> pré-écoute de la
  nuit (depuis le 6 novembre), réserve de sons, éclaireur, contrôleur du soir : 0 lancement ; écrit `(vars.X || '1') != '0'` partout +
  test `test_conditions_des_workflows` ; 2. **notifications coupées depuis le 3 novembre** : le seul téléphone inscrit avait été noté
  « disparu » et était sauté pour toujours, même réabonné avec la même adresse -> `alerte.alerter` essaie toujours chaque appareil, un envoi
  réussi le retire des disparus (`revivre`) ; l'appli ne retire jamais l'appareil où elle est ouverte (`nettoyerAbos`) ; 3. **« 🖼️ Juste le
  décor » ne marchait jamais** sur un son TikTok (seul « Refaire » proposé) : la bande son n'était pas retéléchargée (piste.wav introuvable)
  -> `depuis_sketch` aussi pour « decors » / « voix » ; et le rendu de secours plantait (« SILENCES » non défini, `cartoon.rendre`) ;
  4. **reprise depuis un point de sauvegarde** (fabrication coupée par GitHub) : plantait « str expected, not NoneType » (CHAINE_ORIG vide)
  et la vidéo était perdue ; 5. site : « Aperçu » sans vidéo = message au lieu d'une erreur, téléchargement du « Partage manuel » dans un
  nouvel onglet ; registre des pannes : essais de voix de synthèse (« refusée score ») plus comptés. **Contrôle qualité renforcé** :
  « Pire date » était notée 22/22 et confiance 100 avec 43 % de la parole au mauvais personnage -> contrôle final **« attribution »**
  (`verif_finale.attribution_image`, ATTRIBUTION=0) : qui parle d'après l'IMAGE de l'original, phrase par phrase (Gemini, visages,
  mouvements, certitude ≥ 0,3 : `equipe.casting_voix` -> `locuteurs.ETAT["vue_phrases"]` -> sk["doublage"]["vue"]), comparé aux répliques
  de la vidéo finie ; plus de 20 % de désaccord sur 4 phrases au moins = point grave (confiance qui baisse, « À vérifier », deuxième
  chance) ; jamais contre une réplique confirmée par la hauteur de la voix (`_hauteur_ok`) ou choisie par l'auteur ; jamais « corrigé »
  par l'IA qui lit le texte (compte rendu) ; aussi fait par le contrôleur du soir. Pas fait : actionlint (outil refusé par la sécurité de
  la session de travail).
- **Liste du 23 novembre 2026 (choix de l'auteur 5, 8, 10, 11, 13, 14, 16)** : **créateurs d'origine suivis** (5, `decouverte.origines`,
  eclaireur.yml une fois par jour, ORIGINES=0) : nos créateurs sont surtout des chaînes de dessin animé qui reprennent les voix de vrais
  créateurs crédités « @… » ; gardés : cités 2 fois au moins (+ « Nouveaux créateurs » + SEMENCE aguerin30 / zequoiza / jawedyoussef),
  titres en français (`francais` : apostrophes ’ comprises), 10 000 vues en médiane, 8 vidéos de 8 à 150 s, publié dans l'année (pas
  « actif ce mois-ci » : leurs anciens sons restent bons) ; noms affichés tombant sur un compte étranger (« @julie », « @nbl ») écartés ;
  episodes/createurs_origine.json (jamais oubliés) ; `profils_tiktok.liste()` les ajoute tout de suite (`origines`, sauf ceux de
  PROFILS_ORIGINE_AJOUTES) et le site les inscrit UNE fois dans « Mes profils » (`ajouterOrigines` : PROFILS_TIKTOK + PROFILS_ORIGINE_AJOUTES ;
  retirés ensuite = jamais remis) ; 1er passage : @aguerin30 (1,25 M vues), @zequoiza, @brutuslerobuste, @jayzocc, @jawedyoussef ;
  **nouvelle version d'une vidéo qui a marché** (8, `moteur/rejouer.py` dans stats.yml, REJOUER=0, REJOUER_JOURS 60) : une par semaine au
  plus, publiée il y a 2 mois, ≥ 2 × la médiane des vues et dans les 10 meilleures, jamais rejouée -> « Refaire » decors|rejouer (nouveaux
  décors, nouvelle couverture ; l'ancienne publiée reste) ; la nouvelle porte "rejoue_de" + "publier_auto" et entre SEULE dans la file de
  publication, en dernier (`publication_auto.file_attente`, `filePubli` du site) ; décochée sur le site = PUBLI_NON (jamais remise) ;
  **banc d'essai des voix élargi** (10, `banc_voix.ajouter`, cas dans episodes/banc_voix) : chaque « Corriger qui parle » ajoute la vidéo
  (répliques du robot = avant, correction de l'auteur = vérité) ; bouton « ✅ Les voix sont justes » de la fiche (banc.yml,
  `ajouter_juste`) ; le score du jour moins 2 points devient le minimum exigé par `TestBancVoix` ("attendu") ; **note de confiance
  honnête** (11, `verif_finale.confiance(…, sautes)`) : chaque contrôle important qui n'a pas pu se faire (Gemini muet, image de
  l'original illisible, contrôle en panne : sk["_controles_sautes"], historique "controles_sautes") retire 6 points, plafond 90 ; badge
  🛡️ avec « ⚠ » et la liste au survol ; aussi réparé : le site ne recevait pas "remplace" (place « À publier » d'une vidéo refaite) ;
  **bouche immobile quand on se tait** (13, `verif_finale.bouches_muettes`, BOUCHE_MUETTE=0) : mouvement du bas du visage de chaque
  personnage pendant SES répliques et pendant celles des autres ; ≥ 75 % = point grave « bouches » (vidéo juste mesurée : 24-28 % ;
  répliques inversées : 350-420 %) ; jamais envoyé à l'IA du compte rendu ; **expressions des dessins animés** (14, `moteur/jeu_dessin.py`,
  JEU_DESSIN=0) : quand le jeu copié ne lit aucune vraie personne, Gemini regarde une image au milieu de 14 répliques au plus (un seul
  appel, son choisi seulement) : qui parle, émotion et force de gauche / droite ; côtés déduits de « qui parle » (nets sinon rien) ->
  sk["_jeu_dessin"] -> `cartoon.pose` (celui qui parle et celui qui écoute, jamais par-dessus une émotion forte) ; **veille des robots**
  (16, `moteur/veille_robots.py` dans stats.yml, VEILLE_ROBOTS=0) : garde 2 h, réserve 6 h, éclaireur 8 h, contrôleur 27 h sans passage
  (compté depuis la dernière modification du workflow) ou 2 échecs de suite -> notification, une fois par jour et par robot
  (episodes/veille_robots.json) ; un robot coupé dans les réglages n'est pas surveillé.
- **Registre des pannes relu le 23 novembre 2026 (demande de l'auteur : régler définitivement)** : les 12 lignes dataient du 21 novembre et
  étaient déjà réglées le 22 (« Juste le décor » sans son, « SILENCES », reprise « NoneType », essais de voix) ; registre vidé ; en-têtes
  « Traceback… » / « During handling… » plus comptés (`pannes.BRUIT` : la vraie erreur a sa ligne). Journaux des nouveaux robots relus
  (réserve de sons : 6 sons prêts, remplie la nuit puis « pleine » ; éclaireur, statistiques, garde : tous réussis). **Gaspillages réglés** :
  modèles Gemini morts (« gemini-2.5-flash », « -lite » : 404) réessayés par CHAQUE machine -> mémoire de 7 jours
  (`reseau.MORTS_FICHIER` = episodes/gemini_morts.json, `_morts_lus`, fusionné par `fusion._union_dates`) ; la réserve de sons essayait
  Claude (« crédit trop bas ») et ElevenLabs à chaque son -> elle relit episodes/credits.json (CLAUDE_INDISPONIBLE, ELEVENLABS=0) ;
  l'éclaireur réessaie une fois un créateur refusé par TikTok (403 passager : @vincedessine).
- **Liste du 21 novembre 2026 au soir (choix de l'auteur 2, 3, 4, 5, 6, 8, 10, 11, 13, 14, 16, 22, 24)** : **sous-titres dans la zone
  visible de TikTok** (2) : ils étaient à 1 700 px, là où TikTok affiche pseudo, description et musique ; maintenant `cartoon.CAP_Y`
  1 380 px (sur les jambes, sous les têtes ; réglage SOUS_TITRES_Y) et `CAP_X` 470 (loin des boutons de droite), largeur
  `jt.LARG_SOUS_TITRE` 820 px, ligne anglaise au-dessus ; **instants des mots** (3) : déjà gardés dans chaque réplique (r["_mots"]) ;
  **bulles mélangées coupées dans une vidéo refaite** (14, `doublage.scinder_melangees` dans `depuis_sketch(controle=True)`) : les mots
  gardés repassent par le témoin hauteur, une réplique de deux voix devient deux répliques (texte coupé au même mot), tout ce qui
  désigne une réplique par son numéro suit (`doublage.renumeroter` : découpage, jeu, objets, plans, fiche de tournage) ; **banc d'essai
  permanent des voix** (16, `moteur/banc_voix.py`, tests/banc_voix/*.json + *.opus, test `TestBancVoix`) : « Pire date » avec la vérité
  phrase par phrase : 57 % du temps de parole au bon personnage avant, 90 % après (95 % avec l'empreinte vocale : `--ecapa`) ; ajouter
  une vidéo = un .opus + un .json ; **sons longs en deux parties** (5, `moteur/parties.py`, PARTIES=0, PARTIES_MIN 70 s, PARTIES_ECART
  4 h) : base_p1.mp4 (finit par « La suite dans la PARTIE 2 ») et base_p2.mp4 (« PARTIE 2 » en grand au début), coupés au blanc le
  plus proche du milieu, rangés dans les archives (historique "parties", "coupure") ; publication (`publier.preparer` /
  `publier_parties`, Buffer seulement) : partie 1 à l'heure prévue, partie 2 quatre heures après, descriptions « 👉 La partie 2 arrive… »
  / « Partie 2/2 » ; badge « 🎬 En 2 parties » et interrupteur dans « Publication automatique » ; **essai du carton de fin** (6,
  `principal.fin_carte_essai`, sk["_sans_fin"], réglage FIN_CARTE essai / 1 / 0) : une vidéo sur deux sans « Abonne-toi » (la vidéo
  repart au début), historique "fin_carte", comparé dans « Ce qui marche » (`recette.ESSAIS`) ; **hashtags qui marchent** (8,
  `recette.hashtags_gagnants` -> recette.json "hashtags", `legende.selon_vues` : les meilleurs en tête, ≤ ×0,6 retirés, jamais un
  hashtag ajouté ; HASHTAGS_VUES=0) ; **alerte « bientôt plus rien à publier »** (10, `moteur/stock.py` après les statistiques : ≤ 2 jours
  de vidéos, une fois par jour, episodes/stock_alerte.json ; STOCK_ALERTE=0) ; **assis à table** (11, `studio.TABLE_MOTS`, meuble
  "table" pour restaurant, salle à manger, cantine, fast-food, kebab, ou cuisine / bar si on parle de manger / rendez-vous ;
  `cartoon.table_devant` + `croquis.table_face` / `verre_table` / `assiette_table` : une seule table devant tous, juste sous la poitrine
  (d'après la tête dessinée), nappe jusqu'au sol, une assiette et un verre chacun ; TABLE=0) ; couleurs des meubles corrigées (images
  en RVB : le comptoir et le lit « bois » sortaient BLEUS) ; **gestes entre personnages** (13, `studio.GESTES_DUO` + `cartoon.duo`) :
  gifle (la main part au mot, tête qui part, étoiles), câlin (les deux se rapprochent sans que les têtes se chevauchent), poignée de
  main, « recule ! » (l'autre fait un pas en arrière), en plus de tope / épaule / donner / pousser ; **créateurs de toute la
  francophonie** (22, `decouverte.PAYS` / `pays` / `selection` : drapeaux, villes, pays dans leurs titres ; 2 des 6 places ; badge
  « 🌍 Pays » ; FRANCOPHONIE_DECOUVERTE=0) ; **sons déjà repris ailleurs** (24, `profils_tiktok.deja_repris` / `repris_ailleurs`, réglage
  CHAINES_CONCURRENTES sur le site : lien cité, ou créateur cité + titre qui ressemble à 50 % = son écarté). **Pas fait : lire les
  commentaires** (4) : yt-dlp ne lit pas les commentaires TikTok et l'adresse interne de TikTok n'est pas faite pour les robots (accès
  refusé) ; possible plus tard avec l'API officielle de TikTok (demande d'accès à faire par l'auteur).
  **Recherche de chaînes concurrentes** (demande de l'auteur du 21 novembre) : bouton « 🔍 Chercher » dans « 🥊 Chaînes concurrentes »
  (onglet TikTok, « Mes profils ») -> workflow concurrence.yml -> `moteur/concurrence.py` : candidats = comptes cités « @… » chez nos
  créateurs, chez les concurrentes déjà suivies (de proche en proche) et dans les titres des originaux ; TRIPLE vérification : texte
  (`texte` : les titres créditent un son / un créateur, ou ≥ 2 de nos créateurs repris), format (`format_` : ≥ 6 vidéos de 8 à 150 s,
  publié ces 30 jours, médiane ≥ 1 000 vues), image (`image` : une image d'une de ses vidéos montrée à Gemini : dessin animé qui met
  en scène un dialogue ? sans Gemini : « non vérifiée », jamais en tête) ; puis comparaison avec notre chaîne et les concurrentes
  actuelles (`ressemblance` : créateurs repris en commun 60 % + hashtags en commun 40 %) ; episodes/concurrentes_proposees.json
  (8 au plus), site : chaque vérification détaillée, « ➕ » (ajoute à CHAINES_CONCURRENTES) / « 🚫 » (liste noire) ; CONCURRENCE=0.
  **Pourquoi elle ne trouvait rien (22 novembre)** : les titres lus étaient COUPÉS par TikTok (« @AGUE… » au lieu de @aguerin30 ;
  `profils_tiktok.videos` lit maintenant la description entière), les noms affichés (« @Chou✨ », « @adam ») étaient pris pour des
  pseudos (`concurrence._mentions` les écarte ; un compte inexistant répond 403) et chaque refus est maintenant écrit au journal. Surtout :
  les « @… » des titres de nos créateurs désignent les VRAIS créateurs des voix (personnes filmées : aguerin30, zequoiza, jawedyoussef…),
  pas des chaînes qui font comme nous ; nos créateurs suivis (vignianimation, yan_animation0, kodanimation, motiontoonz, vincedessine…)
  sont eux-mêmes des chaînes de dessin animé qui reprennent ces voix.
- **Robots à part (choix de l'auteur du 22 novembre 2026 : 1, 2, 3)** pour soulager le robot qui fabrique : **📦 réserve de sons**
  (`pre_ecoute.py`, pre_ecoute.yml lancé par le garde toutes les 2 heures, heures paires à Paris, passage du quart d’heure 0-14 seulement (sinon lancé deux fois), si aucun n’est en cours ; un 1er job
  léger `--manque` regarde la réserve : pleine = aucune machine lourde) : RESERVE_SONS sons écoutés à l'avance (6 par défaut, 1 à 10 ;
  STOCK_SONS encore lu s'il est plus grand), même sans vidéos automatiques ; toutes les fabrications, salves à la main comprises, prennent
  dans la réserve et passent au dessin ; **🔭 éclaireur** (`profils_tiktok.eclairer` / `noter`, eclaireur.yml toutes les 3 heures, sans
  rien écouter) : tous les créateurs suivis (20 au plus) lus, sons jamais utilisés notés (potentiel, calendrier, tendances, recette,
  suites, déjà repris par une concurrente) -> episodes/sons_candidats.json ; `choisir` pioche dedans quand il a moins de 8 h
  (`candidats_frais`, ECLAIREUR=0 pour couper), sinon lecture des profils en direct comme avant ; **🌆 contrôleur du soir**
  (`moteur/controleur_soir.py`, controleur.yml vers 21 h) : vidéos TikTok du jour (et d'hier après 21 h) pas publiées, pas essais,
  jamais contrôlées : son de la vidéo archivée réécouté (`verif_finale.voix_dessin` : réplique sur la mauvaise voix, homme / femme ;
  `doublage.scinder_melangees` sur une copie : bulles mélangées) ; problème -> points ajoutés à "a_verifier" et « Refaire » compte
  rendu lancé APRÈS l'enregistrement de l'historique (3 au plus : CONTROLE_SOIR_MAX ; historique "controle_soir" ; CONTROLEUR_SOIR=0).
  Interrupteurs dans l'onglet TikTok, bloc « ⏰ Vidéos TikTok automatiques ». **Vidéo refaite = elle REMPLACE l'ancienne dans la liste**
  (demande de l'auteur, pas de doublon ; `deuxieme_chance.remplacement`, pour tout « Refaire » et la deuxième chance) : l'ancienne est
  retirée (sortie/.perdante -> supprimer.py), sauf si elle est déjà publiée sur TikTok (les deux restent) ; compte rendu automatique
  moins sûr que l'ancienne -> c'est la nouvelle qui est retirée ; la nouvelle porte "remplace" et reprend la place « À publier » de
  l'ancienne (la variable PUBLI_FILE n'est pas modifiable par le robot : `publication_auto.remplacant` et `remplacant` du site suivent la
  chaîne ; la liste est réécrite propre au prochain clic).
- **Audit des 10 vidéos du 23 novembre 2026 (demande de l'auteur : dialogues mélangés, caméras et scènes qui ne vont pas, erreurs
  signalées mais jamais réparées)** : chaque vidéo comparée image par image à l'original (yt-dlp + version légère des archives).
  **Gemini patient** (`video_ia.generer`, utilisé par la vidéo entière, la fiche de tournage, les images, le contrôle « fidélité » et
  l'écoute) : 5 vidéos sur 10 avaient perdu Gemini (503 « surchargé », 429) après un seul essai ; maintenant chaque modèle, puis
  attente 20 s / 40 s et nouveau tour (3 tours, GEMINI_TOURS) ; d'autres « flash » en service passent après les modèles voulus
  (`reseau.gemini_disponibles`). **Rôles joués par un acteur de l'autre sexe** (« comment les meufs organisent leurs plans » : un
  homme joue deux filles, dessinées en garçons) : `studio.un_acteur` (Gemini « même interprète », voix > 0,7, une seule personne vue,
  ou « voix proches » au bulletin) et `studio.genre_texte` (ce que dit le rôle : robe, talons, épiler, cils… ; comment l'autre
  l'appelle : « ma chérie », « frérot » ; texte posé sur la vidéo ou titre au pluriel : « les meufs », « les mecs ») : avec un seul
  acteur, ou des mots sans doute possible, les mots décident (voix et allure = l'acteur) ; aussi dans `fiche_tournage.controle_image`
  et `verif_finale.voix_dessin`. **Texte posé sur l'original** (`ocr.legende` -> sk["doublage"]["legende_ecran"], « Pov: t'es au
  bureau… ») : il donne le lieu (`fiche_tournage.lieu_ecrit`, jamais changé ensuite, F["_lieu_dit"]) ; **décor = le lieu de la fiche**
  (`decor_compose` : « bedroom with a messy bed » refusé pour un bureau, détails d'un autre lieu retirés). **L'image décide quand un
  acteur fait toutes les voix** (`verif_finale.vue_fiable` : le témoin image n'est cru que s'il ALTERNE vraiment ; sinon il dit qui est
  à l'image, pas qui parle : plus de fausse alerte « attribution » ; `attribuer_par_image` après le dernier contrôle des voix, à la
  fabrication et pour une vidéo refaite ; le contrôle « attribution » porte ses corrections, appliquées sans IA par le compte rendu ;
  IMAGE_DECIDE=0). **Contrôle « dialogue »** (`verif_finale.dialogue_logique`, un acteur seulement) : une question suivie d'une
  réponse ou d'une autre question du MÊME personnage, 3 fois et après la moitié des questions = point grave (DIALOGUE_LOGIQUE=0).
  **Appel : chacun dans son décor** (`studio.resynchroniser_lieux` au début du rendu : des répliques changées de personnage après le
  découpage restaient dans l'autre moitié de l'écran, les deux personnages étaient dans chaque moitié). **Plus de bascule homme /
  femme** : le contrôle « fidélité » et le compte rendu automatique (IA qui lit le rapport) ne changent jamais le genre (ils le
  faisaient passer de h à f puis de f à h d'un tour à l'autre) ; seule une remarque de l'auteur le peut. **Barrière de qualité**
  (`deuxieme_chance.barriere` / `recaler`, BARRIERE=0) : une vidéo tirée au hasard qui garde, après toutes les corrections, un défaut
  grave MESURÉ (attribution, voix et dessin, synchro, bouches, dialogue) est recalée : rangée avec les essais (« 🧪 Essais », effacée
  au bout de 3 jours, historique "recalee"), jamais sur la liste ni à publier, et une autre vidéo part sur un AUTRE son (emission.yml
  entrée « recale », sortie/.remplacante ; 2 remplaçantes à la suite au plus : REMPLACANTES_MAX) ; un lien collé ou une vidéo refaite
  à la demande de l'auteur n'est jamais recalée. NeMo réparé (datasets==2.21.0 dans l'image Modal). Tests : tests/test_audit23.py.
- **2e audit des 10 vidéos (24 novembre 2026, remarque de l'auteur : « tu n'as absolument rien corrigé »)** : 5 des 10 vidéos reprenaient
  des sons effacés la veille, comparées à nouveau image par image et voix par voix (hauteur de la voix de chaque phrase de l'original).
  Ce qui avait marché : filles jouées par un homme dessinées en filles, bureau au lieu de la chambre, Gemini qui répond après une
  attente. Causes des erreurs restantes : 1. **la réserve de sons** donnait des sons écoutés AVANT les corrections (écoute reprise
  telle quelle) -> `pre_ecoute.VERSION_ECOUTE` dans le nom de chaque son (« _v3 ») : une écoute plus ancienne est jetée et refaite
  (à augmenter à chaque amélioration de l'écoute) ; 2. **le compte rendu automatique cassait les vidéos** : une remarque de contrôle
  (« pas trois hommes… ») traduite par l'IA en « un seul personnage » -> les 20 répliques au même, et la confiance montait de 26 à 98
  (plus aucun écart de voix) ; maintenant l'IA du compte rendu ne change JAMAIS qui parle, ni le nombre de personnages, ni un appel
  (`remarque.appliquer(memoriser=False)` : plus de « qui », « un_seul », « lieux_separes », « figurant ») et une version qui PERD un
  personnage n'est jamais gardée (`compte_rendu.meilleure(…, sk_avant, sk_apres)`) ; ses changements ne sont plus marqués « _auteur »
  (sinon aucun contrôle n'osait les corriger) ; 3. **un personnage qui parle peu** (« Tes lacets » : l'homme 5 phrases à 120-165 Hz, la
  femme tout le reste à 250-300 Hz, 20 phrases sur 36 mal placées) : le témoin hauteur (`locuteurs.temoin_hauteur`,
  `equipe.hauteur_finale`) s'arrêtait sous 15 % de parole ou au-delà de 45 % de phrases à changer ; quand les deux voix sont
  nettement un homme (≤ 175 Hz) et une femme (≥ 230 Hz, 1,55 fois plus haut, « tres_nette »), il décide quand même (2 phrases au
  moins pour la voix rare) ; 4. **les cris ne sont pas une femme** (`locuteurs.CRIS_HZ` 340 : « Allez ! » d'hommes à 408 Hz au
  powerlifting dessinés en femme) : au-delà, la hauteur ne vote plus (témoins, `studio.genre_voix`, `verif_finale.voix_dessin`) ;
  5. **homme / femme d'après les mots** : « ta meuf », « ma sœur » parlent d'une AUTRE personne -> seulement les apostrophes en début ou
  fin de phrase (« Madame, excusez-moi », « ça va, frérot ? ») ; `un_acteur` ne croit plus « voix proches » du bulletin (répliques
  mélangées) ni « une seule personne vue » quand Gemini a dit deux acteurs (sk["doublage"]["meme_interprete"] = None si Gemini n'a
  pas regardé) ; 6. **personnages identiques** (classe : trois survêtements bleus ; deux garçons même coupe, mêmes lunettes) :
  `studio.distinguer` (couleur du haut, lunettes, coiffure et couleur des cheveux du 2e ; jamais sur un choix de l'auteur ou une
  partie suivante ; DISTINGUER=0) et la tenue VUE par Gemini passe avant une tenue devinée aux mots (`TENUES_DEVINEES`, « entraînement »
  avait mis tout le monde en survêtement) ; 7. **appel : tête coupée** dans la moitié d'écran (la grosse tête du « petit » croquis est
  plus haute que celle du squelette) -> cadrage sur la vraie tête dessinée (`HU.reperes`, TETES_R, chapeau compris) ; 8. **voix sans
  personnage** (son TikTok) = sous-titre seulement, plus de grosse bulle blanche. Le contrôleur du soir revoit toutes les vidéos non
  publiées (`controleur_soir.VERSION` 3). Tests : `TestAudit24Novembre` (tests/test_audit23.py).
- **3e audit des 10 vidéos + registre des pannes (24 novembre 2026 au soir, demande de l'auteur : analyser et corriger le robot, sans
  rien refaire)** : **noms écrits à l'écran** (zequoiza écrit « Lamine Yamal », « Pedri », « Hansi Flick », « Été 2026 » à chaque plan) :
  `ocr.etiquettes` (texte court qui commence par une majuscule, vu 2 fois, pas une ligne du titre posé : `ocr.lignes_legende`) ->
  sk["doublage"]["etiquettes"] -> `verif_finale.attribuer_par_etiquettes` (après l'image, à la fabrication et pour une vidéo refaite :
  chaque réplique au personnage nommé à l'écran ; un seul nom qui va et vient = les autres répliques à l'autre ; rôle ajouté s'il y a
  plus de noms que de personnages, 3 au plus ; sk["_noms_roles"] ; ETIQUETTES=0) ; **écran partagé** : chaque moitié recadrée sur la
  vraie tête, même taille de tête en haut et en bas, tête entière (`cartoon.partage` -> `bande`, TETES_X / TETES_R) ; **personnage
  fantôme** (`doublage.fantomes`) : un rôle d'UNE réplique qui répète celle d'à côté (écho de la transcription), ou de moins de 1,5 s et
  5 % de la parole -> entendue et sous-titrée, pas dessinée (plus d'écran partagé pour lui ; FANTOMES=0) ; **objet qui parle** (voiture,
  frigo…) seulement si les MOTS en parlent (Gemini avait vu une voiture : l'homme au volant dessiné en voiture bleue) ; **objets vus
  dans l'original** (`objets_vus.attribuer`) : objets rares (casque, colis, journal, marteau…) seulement s'ils sont dits (`MOTS_OBJETS`),
  4 répliques au plus par objet (« casque de moto » sur 18 répliques sur 20 : un dôme noir sur la tête) ; **lieu** : « vestiaire » = stade ;
  lieu proposé par une IA qui n'a PAS vu l'original gardé seulement si le dialogue ou le titre en parle, sinon le lieu des mots ou le
  salon (« l'été est passé » mis dans un aéroport) ; nom de lieu anglais (« hallway ») traduit (`studio.bible`), jamais un lieu deviné
  ailleurs (une classe) ; **panneaux** (son TikTok) : seulement ceux de la fiche (vus ou dits, `texte_panneau`), jamais les « gags » de
  l'IA ni un nom de rôle interne (« …l'ordinateur du présentateur ») ; panneaux d'une IA qui n'a pas vu l'original : seulement si le
  dialogue en parle ; **contrôle IA** (`trier_ia`) : « aucun problème… n'est visible » et les remarques sur le texte affiché ne sont
  plus des défauts graves (« déform », « dupliqu » passaient avant). **Registre des pannes** (≈ 90 lignes, 70 dues à Gemini) : la cause
  de fond était une **cascade** : Google écrit « You exceeded your current quota » AUSSI pour la limite à la MINUTE (deux vidéos en même
  temps + la réserve de sons) ; le robot coupait Gemini pour toute la fabrication (`reseau` HORS_SERVICE), et le contrôle « fidélité »,
  les expressions des dessins animés et « qui parle d'après l'image » étaient sautés ; maintenant `reseau.gemini_jour_epuise` (identifiant
  …PerDay… recopié dans l'erreur) : seul le quota du JOUR coupe Gemini, la limite à la minute le met en pause 60 s (EN_PAUSE), aussi au
  départ (`verifier_credits` -> « limite »). Autres : `jeu_original.appliquer` plantait sur un regard en tableau numpy (« truth value
  ambiguous ») ; barre de progression coupée pour toute la fabrication au 1er délai dépassé (`progression._signaler` : 3 échecs de suite,
  « URLError has no attribute read » réglé) ; réponse VIDE d'une IA gratuite -> redemandée à l'IA SUIVANTE (`ecrire._appel`), plus « une
  seule scène » ; relais réussis et modèles essayés parmi d'autres plus comptés (`pannes.BANAL`) ; registre vidé. Pas fait : deux appels
  dessinés dans la même pièce (« Refuser le barbecue », « Lycéens ») — aucun indice fiable dans les données (ni Gemini ni le détecteur
  n'ont vu de téléphone). Tests : `TestAudit24NovembreSoir` (tests/test_audit23.py).
- **Envois vers TikTok vérifiés (25 novembre 2026, remarque de l'auteur : « encore ce matin à 7h30 il n'a pas envoyé de vidéo, régler
  définitivement, pour tous les envois »)** : le 24 novembre à 17h17 un 2e compte TikTok (« buzz.insolite ») a été branché sur Buffer ;
  le robot prenait « le premier compte TikTok de la liste » -> les vidéos du 24 (22h30) et du 25 (7h30) sont parties sur @buzz.insolite,
  et le robot notait « publiée » dès que Buffer acceptait, sans jamais regarder la suite. Réglé : **bon compte** (`publier.choisir_canal` :
  le compte TikTok qui porte le nom de la chaîne, BUFFER_TIKTOK sinon TIKTOK_COMPTE sinon petitsdramas, `meme_compte` ignore points et
  « @ » ; aucun compte au bon nom = rien n'est envoyé, jamais au hasard, même s'il ne reste qu'un compte : corrigé le 4 décembre) ; **chaque envoi vérifié** (numéro Buffer gardé
  dans l'historique "buffer_post" ; `moteur/verif_envois.py`, workflow verif_envois.yml toutes les 30 min, VERIF_ENVOIS=0 pour couper) :
  une fois l'heure passée, Buffer est relu : parti sur @petitsdramas -> "envoi_verifie" ok + "lien_tiktok" ; parti sur un autre compte,
  erreur de TikTok / Buffer, ou pas parti 2 h après l'heure -> la vidéo redevient « à publier » ("erreur" lisible, "envoi_rate"),
  téléphone prévenu, et **rattrapage tout de suite** si l'envoi était prévu il y a moins de 12 h (une vidéo par passage, publier.yml
  sans « auto » : le créneau du jour n'est pas compté deux fois), sinon au prochain créneau ; 2e échec = mise de côté (publie False).
  Diagnostic : workflow « Vérifier Buffer » (entrée « envois » : numéros à examiner ; `publier.py --diagnostic` : comptes connectés,
  état complet de chaque envoi). NB : le seul téléphone abonné aux notifications ne répond plus (« un appareil n'existe plus ») :
  l'auteur doit réactiver les notifications dans Réglages.
- **Outils repris de l'autre robot, buzz-insolite (choix de l'auteur du 4 décembre 2026 : 1, 2, 3, 5)** : **GitHub Models** (1,
  `reseau.FOURNISSEURS["github"]`, IA de secours SANS clé : jeton de la tâche GITHUB_MODELS_TOKEN = github.token + permission
  « models: read » dans emission, pre_ecoute, credits, vitrine, concurrence, essai_nuit ; gpt-4.1-mini / gpt-4o-mini voient les images ;
  passe après Mistral / Groq / Gemini et avant OpenRouter ; limite du jour « UserByModelByDay » = modèle suivant ; voyants et « IA gratuites
  aujourd'hui » du site ; **essai réel du 4 décembre : toutes les adresses de GitHub Models répondent juste « OK » pour ce compte (même
  chose chez buzz-insolite) = service pas ouvert** -> `reseau` le met hors service pour la fabrication dès cette réponse (voyant gris
  « pas ouvert », état « ferme »), retenté à chaque fabrication : il servira tout seul si GitHub l'ouvre) ; **vidéo retirée de TikTok** (2, `moteur/retirees.py` appelé par `stats.collecter` : vidéo vue en ligne puis
  disparue alors que des plus anciennes sont encore là = retirée ; stats.json "retirees", historique "retiree_le", badge « 🚨 Retirée de
  TikTok », notification une fois ; lecture vide ou coupée (< 80 %) = rien de déclaré ; RETIREES=0) ; badge « ↩️ Envoi raté : elle repart »
  (historique "envoi_rate") ; **essai de la nuit** (3, `moteur/essai_nuit.py`, essai_nuit.yml à 2 h 47, bouton « 🩺 Essayer maintenant »
  des Réglages ; rien n'est fabriqué ni publié) : IA et crédits (credits.json à jour chaque matin), TikTok (liste d'un créateur suivi +
  téléchargement), Whisper chez Groq sur cette vidéo, Buffer (@petitsdramas connecté, pas verrouillé, file pas en pause), réserve de
  sons, site en ligne -> episodes/sante.json, carte « 🩺 Essai de la nuit », notification si un outil est en panne ; ESSAI_NUIT=0 ;
  essai de la nuit et vérification des envois surveillés par la veille des robots. **Bruitages libres (5) : pas fait** : dans les vidéos
  sur un son TikTok (`cartoon`, DOUB), le robot n'ajoute ni bruitage ni ambiance (la bande son d'origine a déjà les siens) ; ils ne
  serviraient qu'aux sketchs, mis de côté. **Corrigé au passage** : `publier.choisir_canal` prenait le seul compte TikTok connecté même
  au mauvais nom (si @petitsdramas se déconnectait de Buffer, les vidéos seraient parties sur buzz.insolite) : jamais un compte au
  mauvais nom. Pas repris : 3D, voix de synthèse, dictionnaires de prononciation, cartes (propres aux vidéos d'actualité de buzz-insolite).
- **Analyse des 12 vidéos du 5 décembre 2026 (choix de l'auteur 1-8, 10-14, 16, 17, 19, 20 ; remarque : « l'attribution des voix
  démarre bien, puis les voix sont mélangées avec les personnages pour finir par revenir au bon personnage »)** : audit voix par voix
  (hauteur de chaque réplique de la vidéo finie). **Voix** (`moteur/attribution.py`, appelé par `equipe.voix_finales`) : **passages
  inversés** (1, `passages_inverses`, PASSAGES=0) : tranches de 4 à 6 répliques comparées « telles quelles » / « échangées » avec la voix
  moyenne de chaque personnage calculée HORS de la tranche, la hauteur et l'image ; échangées d'un bloc si 75 % des répliques, deux
  témoins et le dialogue sont d'accord (2 tranches au plus) ; **3 personnages ou plus** (2, `hauteur_groupes`, HAUTEUR_GROUPES=0) :
  voix graves / aiguës, une phrase d'homme ne reste plus sur une fille (« La canicule en 2026 ») ; **ados** (3,
  `locuteurs.hauteurs_separees`) : empreintes distinctes (ressemblance < 0,45) + 1,22 fois plus haut suffisent pour dire QUI parle
  (pas homme / femme) ; **un personnage qui en cache deux** (4, `scinder_role`, SCINDER_ROLE=0) : deux voix nettement différentes
  sur un même personnage, la nouvelle d'un seul tenant (3 répliques d'affilée), plus de monde vu dans l'original -> personnage en
  plus (« eleve », 4 au plus : MAX_PERSONNAGES ; « Élection des délégués » : Jawad n'est plus sur Alice) ; **bulles coupées dès la
  1re fabrication** (5, `doublage.scinder_melangees(couper_seulement=True)` à la fin de `preparer`, BULLES_COUPEES=0 ; jamais à 3
  personnages) ; **témoin image à plusieurs** (6) : `locuteurs.ETAT["vue_phrases"]` garde toutes les personnes vues (seulement 0 / 1
  avant : « image illisible » dans les 4 vidéos en classe), `verif_finale.vue_fiable` et `_attribution_n` (3 personnages et plus :
  point grave au-delà de 30 % de désaccord sur 6 phrases, sans correction automatique), `attribution.carte_image` ; **Light-ASD**
  (7, `moteur/qui_parle_lasd.py`, LIGHT_ASD=0) : lèvres ET son, image par image, sur les visages suivis par MediaPipe ; témoin de
  `equipe.casting_voix` (poids 1,0) ; réseau recopié (licence MIT, Liao 2023), poids 4 Mo téléchargés du dépôt officiel, empreinte
  SHA-256 vérifiée, `torch.load(weights_only=True)`, cache ~/.cache/jt-auto (hf-ecoute-v5) ; MFCC recalculés à l'identique de
  python_speech_features ; essai « Élection » : 12/13 phrases lisibles, ~40 s ; **même doubleur** (8, `reponses_doubleur`,
  REPONSES_DOUBLEUR=0, ressemblance > 0,6) : réponse courte (« Donc j'y vais », « Oui, dis-moi ») après une question ou un ordre du
  même personnage -> l'autre ; + deux modèles Gemini qui ÉCOUTENT (`video_ia.qui_dit`, `generer(sauf=…)` : 2e avis d'un autre
  modèle, seulement quand ils sont d'accord ; QUI_DIT=0) ; **plus d'écart à tort** (10) : trames au-delà de 500 Hz ignorées
  (`locuteurs.parle`, VOIX_MAX_HZ : un son aigu par-dessus « Qu'est-ce que vous me faites maintenant ? » faisait d'un policier une
  femme et avait recalé la vidéo) + 2e mesure dans `verif_finale.voix_dessin` (la MAJORITÉ des trames doit être du côté de l'autre
  voix) ; **banc d'essai** (11) : tests/banc_voix/canicule et election (vérité phrase par phrase, 3 et 4 personnes ; « F » / « H »
  pour les groupes) : 77 % -> 90 % et 86 % -> 100 % au bon personnage, « Pire date » 96 % inchangé ; `banc_voix.cas` lance aussi
  les contrôles du 5 décembre. Écoute refaite (`pre_ecoute.VERSION_ECOUTE` 5) et vidéos non publiées revues (`controleur_soir.VERSION` 5).
  **Scène** : **appel vu par Gemini** (12, champ « appel » de `video_ia.CONSIGNE` -> `studio.appel_devine`) ; **lieu vu** (13) : contrôle
  routier ou drive (Gemini voit une voiture, la scène est dans la rue, l'un dit « permis / km/h / circulez… ») -> le conducteur est
  AU VOLANT (meuble "volant"), l'agent debout à côté ; **objets et tenues du gag** (14, `moteur/gag_visuel.py`, GAG_VISUEL=0) : champ
  « gag_visuel » de Gemini [{t, qui, objet, tenue}] -> sk["_gag_visuel"], objet donné à la réplique de cet instant, tenue (haut +
  couleur) changée à partir de cet instant (`costume_au`, appelé par `cartoon.pose` ; jamais un costume de métier) : les maillots de
  foot enfilés l'un après l'autre ; **personnes vues sans parler dessinées** (16, sk["doublage"]["muets_vus"] -> `studio.muets_vus` ->
  compagnons ; MUETS_VUS=0) et **personne ne se chevauche** (`semi_realiste.places(n)` : à 4 personnes et plus, réparties de 120 à
  960 px et dessinées plus petites, même marge entre les têtes qu'à 3 ; utilisé par `cartoon.position` et le cadrage semi-réaliste) ;
  **corrections de fidélité gardées** (17, `compte_rendu.meilleure(…, pts_avant, pts_apres)` : à confiance égale, moins d'écarts
  « fidélité à l'audio » = meilleure) ; **continuité des objets** (19, `cartoon.CONTINUITE`, CONTINUITE=0) : l'objet pris reste en main
  jusqu'à ce qu'on le range, le donne (l'autre le garde) ou en prenne un autre. **Sons** (20) : jamais deux fois le même : EVITER lu
  en numéros OU en liens (la vidéo de remplacement recevait un lien, ignoré), la remplaçante reçoit aussi les sons de la chaîne, et
  **registre partagé** (`profils_tiktok.marquer_pris` / `pris_ailleurs` : petit fichier « pris_<numéro>_<heure> » dans la release
  « sons-prets », lu 12 h par toutes les fabrications et la réserve ; SONS_PRIS=0). Pas fait (non choisis) : 9, 15, 18, 21, 22.
  Tests : tests/test_decembre5.py.
- **Liste du 11 décembre 2026 (l'auteur : « fais tout », 1-11)** : vidéos du 8 décembre relues (journaux, historique, essai de la nuit,
  registre des pannes). **Témoin image gardé** (1) : avec 5 témoins pas tous d'accord, aucune phrase n'atteignait 0,3 de certitude
  (« 70/70 phrases lisibles » mais rien de gardé, contrôle « attribution » sauté, confiance plafonnée) -> `equipe.casting_voix` et
  `verif_finale.vue_fiable` repassent à 0,15 quand moins de 4 phrases passent 0,3. **Quota de Gemini** (2 + 10) : la nuit du 8,
  plusieurs fabrications + la réserve -> « 429 » partout, contrôle « fidélité » sauté sur 9 vidéos sur 12 ; `video_ia.generer(…,
  essentiel=False)` : après 3 refus (REFUS, ECONOMIE_APRES), l'écoute des passages, « qui dit quoi » et les images de contrôle de la
  fiche ne partent plus (quota gardé pour la vidéo d'origine, la fiche de tournage et le contrôle final ; GEMINI_ECONOMIE=0).
  **Bêtisier coupé** (3) : betisier.yml désactivé et lancé seulement si BETISIER=1 (sketchs mis de côté). **Deux vidéos par jour** (4) :
  la case PUBLI_DEUX est à 0 (le robot ne peut pas changer les réglages : à recocher par l'auteur sur le site). **Musique de fond**
  (5) : `ecoute.bruits` (CLAP) mesure la part des fenêtres de 2 s où l'on entend de la musique (≥ 0,10 ; classe sans musique 0 %,
  dessins animés 18-33 %) -> `doublage.MUSIQUE`, sk["doublage"]["musique"], historique "musique", badge « 🎵 Musique de fond » (≥ 25 %) ;
  au tirage (principal, réserve de sons) un son avec de la musique presque tout du long (`doublage.trop_de_musique`, MUSIQUE_MAX 0,5)
  est écarté (gardé en tout dernier recours ; MUSIQUE_EVITEE=0) — TikTok coupe le son ou retire les vidéos à musique protégée.
  **Statistiques TikTok Studio** (6, `moteur/tiktok_studio.py`, workflow studio.yml lancé au dépôt) : fichier .xlsx / .csv exporté par
  l'auteur, déposé sur le site (Réglages -> « 📊 Statistiques TikTok Studio », episodes/tiktok_studio/) ; colonnes reconnues par leur
  nom (français ou anglais : durée moyenne, regardée en entier, vues, pays, sources…), rattachées à nos vidéos par le début de la
  description -> episodes/tiktok_studio.json (médianes, vidéos qui retiennent le mieux / le moins, par lieu, pays, sources) ; à
  ajuster au 1er vrai fichier. **Fabrication réglée sur le stock** (7, `stock.piloter` dans stats.yml, `stock.plein` dans garde.yml ;
  AUTO_STOCK=0) : stock = cochées + programmées + vidéos prêtes à cocher (confiance ≥ 70, 20 jours) ; moins de 3 jours -> série lancée
  pour revenir à 7 jours (1 à 5 vidéos, une fois par jour, jamais si une fabrication tourne ; episodes/stock_lance.json) ; plus de
  10 jours -> le créneau TikTok du garde ne fabrique pas. **Son qui monte** (8, `publication_auto.son_qui_monte`, SON_QUI_MONTE=0) :
  parmi les 4 premières vidéos de la file, celle dont l'original a 10 jours ou moins (historique "date_source", "vues_source" lus par
  yt-dlp) et le plus de vues par jour passe en tête. **Contrôles sautés refaits le soir** (9, `controleur_soir.refaire_sautes`,
  GEMINI_API_KEY dans controleur.yml, SAUTES_SOIR=0) : contrôle « fidélité » refait sur la vidéo archivée quand Gemini a de nouveau du
  quota ; retiré des contrôles sautés, confiance recalculée, écart = point grave (refaite comme les autres problèmes) ; Gemini toujours
  muet = réessayé le lendemain ; `controleur_soir.VERSION` 6. **Question à l'écran à la fin** (11, `cartoon` QUESTION_FIN, QUESTION_FIN=0) :
  « Team X ou team Y ? » (`legende.commentaire`, sans emoji : la police n'en a pas), de la fin de la dernière réplique au carton de
  fin, à 330 px (sous le nom du compte, jamais sur les têtes). Tests : tests/test_decembre11.py.
- **Audit du 18 décembre 2026 (prompt de ChatGPT, l'auteur : « fais tout », P1 à P19)** : rapport complet rangé hors du dépôt
  (69 vidéos publiées, 309 vues en médiane, confiance et vues sans lien). **Règle absolue du prompt : CRÉDITS DES AUTEURS : INTERDICTION
  DE MODIFICATION** : la ligne « 🎧 Son original : @créateur » (texte, place, fabrication, publication et tout le code qui la touche)
  ne se change JAMAIS. Fait : **accroche de l'original** (P1, `moteur/accroche.py`, ACCROCHE_ORIGINALE=0) : le texte « POV : … » posé
  sur l'original (OCR, remis en français par l'IA sans rien inventer) est le titre d'ouverture ; titre fixe pour tous les sons TikTok
  (`cartoon` TITRE_FIXE, plus le nom de la scène) ; **question finale visible** (P2 : 3 dernières secondes + arrêt sur image ; elle
  était invisible dans 4 vidéos sur 5) ; **version de l'écoute automatique** (P4, `pre_ecoute.VERSION_ECOUTE` = empreinte des fichiers
  de l'écoute `FICHIERS_ECOUTE` : plus jamais oubliée) ; **fiche de tournage faite dans la réserve** (P3, FICHE_RESERVE=0) ; **Gemini
  patient** sur les appels essentiels (P7, 35 s, GEMINI_PATIENT=0) ; **lieux inconnus ramenés à un lieu connu** (P7,
  `fiche_tournage.ALIAS_LIEUX` / `lieu_connu` : terrasse -> rue, café -> bar…) ; **banque de décors stricte** (P6, BANQUE_STRICTE=0) ;
  **objets triés** (P6, `moteur/objets_tri.py`, OBJETS_TRI=0 : un objet n'est gardé que s'il est dit, du gag ou choisi par l'auteur ;
  l'objet vu le plus souvent sur 2 répliques au plus ; nouveaux objets assiette et jeu_societe) ; **certitude de chaque réplique**
  (P8, `attribution.certitudes` / `prudence`, CERTITUDE=0 : r["_certitude"] 0-100, sous 50 = mise en scène prudente sans geste fort
  ni signe ; badge « ❓ n réplique(s) incertaine(s) » ; jamais comptée dans le contrôle « attribution ») ; **type de scène vu par Gemini**
  (P5, `moteur/formats.py`, FORMATS=0 : monologue, dialogue, groupe, acteur_unique, micro_trottoir -> passants qui se succèdent, chacun
  son allure) ; **réactions sans IA** (P9, `moteur/reactions_auto.py`, REACTIONS_AUTO=0 : insulte -> choqué, question -> sceptique,
  aveu -> gêné, chute -> rire, au mot exact, jamais par-dessus la fiche ni sur une réplique prudente) ; **gestes d'action** (P9,
  `studio.GESTES` ventre / cache_yeux / retient, ACTIONS=0 ; « retient » vise l'autre ; anticipation et retour existaient déjà :
  `_ressort`) ; **visage propre à chaque personnage** (P10, `perso_croquis.traits` -> `croquis.visage` : nez en c / rond / long /
  retroussé, sourcils, taille et écart des yeux, bouche, rousseur, grain de beauté ; tiré de la fiche, toujours le même ; TRAITS=0 ;
  images de référence refaites) ; **plan large fixe plus proche** (P11, `cartoon.cadre_large`, CADRAGE_LARGE 1,15 ; mesuré : les
  personnages remplissent déjà la hauteur de l'image, le zoom ne joue que s'il reste de la place, jamais une tête sous le titre ; pas
  pendant un appel) ; **pas de décor de saison ni de panneau inventé** sur un son TikTok (P12 : saison seulement si on en parle,
  panneaux de la fiche seulement) ; **unité personnages / peinture** (P13 : teinte du lieu plus forte sur les personnages,
  UNITE_LUMIERE=0 ; grain du papier à 12 % sur le décor semi-réaliste seulement À L'ESSAI, UNITE_PAPIER=1 : par défaut la peinture
  reste telle quelle, choix de l'auteur du 1er novembre protégé par `test_moteur_garde_la_peinture`) ; **jury en 8 notes** (P14, `qualite.axes_jury` :
  technique, dessin, fidélité, animation, jeu, compréhension, humour, rétention ; « non évalué » plutôt qu'une note inventée ;
  fidélité ≤ 5 si une réplique est incertaine ; historique "jury_axes", fiche « 🎬 Jury en détail ») ; **vrais essais comparatifs**
  (P15, `moteur/essais.py`, ESSAIS=0 : accroche original / IA et question finale oui / non tirées en alternance, vues à 24 h,
  test de Mann-Whitney, verdict à partir de 15 vidéos de chaque côté ; bloc « 🧪 Essais comparatifs ») ; **stock** (P16 : seuils 3 / 6 /
  7 jours, « son qui monte » cherché dans les 12 premières de la file) ; **2e version du jury seulement si elle sert** (P17,
  `qualite.v2_utile`, V2_UTILE=0 : défaut grave ou correction visible (casting, lieu, figurant, appel, tenue, objet) ; les retouches
  de goût ne relancent plus un rendu ; historique "jury_gains" / "jury_v2_sautee") ; **carte « 📌 Ce qu'il faut savoir aujourd'hui »**
  (P18, en haut de l'onglet TikTok : prêtes, à vérifier et pourquoi, stock, pannes du jour, essai de la nuit, ce qui est démontré) ;
  **simplifier** (P19 : `equipe.temoins_legers`, TEMOINS_LEGERS=0 : vraies personnes lues par les visages ET Light-ASD -> silhouettes
  et mouvements pas consultés ; sous-titres anglais : l'essai s'arrêtait déjà seul après 10 vidéos ; `moteur/interrupteurs.py` écrit
  docs/interrupteurs.md = tous les interrupteurs du robot au même endroit). Tests : tests/test_decembre18.py.
  **Salve du 18 décembre au soir** : la 2e IA qui relit la fiche de tournage (`fiche_tournage.controle_ia`) voyait les noms internes
  des rôles et a changé le père en femme « car le nom envoyée est féminin » : elle ne voit plus que des noms neutres (perso1, perso2…,
  remis sur les vrais rôles dans ses corrections) et la consigne lui interdit d'en tirer un genre ou un âge.
- **Audit des 10 vidéos de la nuit du 19 décembre 2026 (remarque de l'auteur : « beaucoup de dialogues et de répliques ne sont pas
  attribués à la bonne personne »)** : chaque réplique comparée à l'image de l'original (une image au milieu de chaque réplique, vérifiée
  à l'œil) et à la hauteur de la voix isolée (Demucs). Causes : 1. **le même comédien fait les deux voix** dans presque toutes nos
  sources (dessins animés) : sa voix monte en appuyant un mot, et le **contrôle par la hauteur** déplaçait de bonnes répliques
  (« Oubli anniversaire » : NeMo et l'empreinte vocale avaient juste, ressemblance 0,11, image d'accord à 95 %, puis la hauteur a passé
  5 répliques de l'homme chez la femme ; « Généalogie » : « Mais papa c'est ton père », la mère qui s'énerve, donnée au bébé) ;
  2. **phrases coupées entre deux personnages** par la découpe des bulles (`scinder_melangees`, à la fin de l'écoute) au mot où la voix
  monte (« Toi t'es » / « le fils de papa », « Oui, je suis ta » / « mère », « Pourquoi tu veux » / « t'habiller ») ; 3. les témoins image
  (visages, Light-ASD) ne lisent pas les dessins animés, alors que nos sources sont montées en **champ / contrechamp** (l'image montre
  celui qui parle : « Tenez » / « Merci » inversés, « 45 euros, s'il te plaît » donnée au client). Corrections : **témoin « plans de
  l'original »** (`moteur/plans_parole.py`, PLANS_PAROLE=0) : une vignette toutes les 0,2 s, regroupées par plan de caméra (écart
  < 0,025 : même plan < 0,012, changement 0,05-0,10), chaque plan rattaché au personnage qui y parle ≥ 70 % du temps (répliques
  pondérées par leur certitude) ; cru seulement si deux plans vont à deux personnages DIFFÉRENTS, couvrent la moitié de la parole et
  que les répliques sûres sont d'accord à 75 % ; alors une réplique dite aux trois quarts pendant le plan d'un autre passe chez lui
  (r["_plan_ok"], certitude 85 ; jamais l'auteur ; 25 % des répliques au plus, 40 % si l'accord atteint 90 % ; PLANS_MAX) ; passe EN
  DERNIER (fin de `doublage.preparer`, après les bulles, et dans `depuis_sketch(controle=True)`), respecté ensuite par l'attribution
  (`attribution._intouchable`) et le contrôle final (`verif_finale`) ; sur les vidéos de la nuit : Boulangerie 2, Généalogie 5, Prix
  d'ami 12 corrigées (vérifiées à l'image), abstention sur les 7 autres (un seul plan, appel, vraies personnes) ; **plus de coupe au
  milieu d'une phrase** (`locuteurs.frontiere` dans `temoin_hauteur`, donc aussi `scinder_melangees` : seulement après une ponctuation,
  une pause ≥ 0,25 s ou avant une majuscule ; COUPE_PHRASE=1 pour l'ancien) ; **phrases recousues** (`attribution.recoudre`, RECOUDRE=0,
  après les plans) : réplique sans ponctuation finale + suivante en minuscule à moins de 0,3 s + deux personnages = celui qui COMMENCE la
  phrase la dit (sa voix est calme au début), sauf si le plan a confirmé la 2e moitié seule ; « …qu'on va au » / « Béluga » (majuscule)
  jamais touché ; **la hauteur ne contredit plus l'empreinte vocale** (`equipe.hauteur_finale(…, empreintes=E)`, HAUTEUR_VETO=0 :
  voix distinctes à l'empreinte (< 0,7) et réplique plus proche de son personnage actuel d'au moins 0,05 -> laissée en place). Banc
  d'essai des voix inchangé. Écoute de la réserve refaite toute seule (plans_parole.py dans `pre_ecoute.FICHIERS_ECOUTE`).
  Tests : tests/test_decembre19.py. **Vidéo refaite = remplace TOUJOURS l'ancienne** (choix de l'auteur du 19 décembre : « pas de
  doublons ») : `deuxieme_chance.remplacement` n'a plus l'exception « compte rendu moins sûr -> la nouvelle est retirée » ; seule une
  ancienne déjà publiée sur TikTok reste (elle est en ligne).
  **Vidéos refaites le 19 décembre** : le contrôle final « voix et dessin » (`verif_finale.voix_dessin`, hauteur seule) et sa correction
  automatique défaisaient les phrases recousues et les corrections de l'image (« t'habiller, tu vas où ? » rendu à la femme parce que
  l'homme monte dans les aigus) : il ne conteste plus une réplique `_plan_ok`, `_recousue` (les deux moitiés sont marquées) ni de
  l'auteur ; le contrôle « attribution » non plus.
  **Témoin « plans » mot par mot (19 décembre au soir, « Généalogie » refaite : « Ma mère. » du bébé donnée à la mère, « Non papa
  c'est mon fils. Et moi je suis quoi alors » de la mère laissée au bébé, « Maman s'appelle comment » / « Maman. » d'une seule voix)** :
  une image toutes les 0,1 s (au lieu de 0,2 : une réplique courte près d'une coupe tombait sur le mauvais plan) ; seuls les instants
  où l'on PARLE comptent (mots gardés, chaque mot pour ses 0,35 premières secondes : l'alignement étire un « Et » sur le blanc où l'on
  montre l'autre) ; une réplique dite pendant les plans de DEUX personnages, avec un blanc d'au moins 0,4 s entre les deux, est coupée
  en deux répliques (`plans_parole.a_couper` / `couper`, numéros renumérotés ; jamais au milieu d'une phrase ; PLANS_COUPE=0).
  Vérifié à l'image : les 3 erreurs de « Généalogie » corrigées ; sur les autres vidéos du 19, une seule réplique de plus
  (« Bon je t'ai rendu ta monnaie… », remise au boulanger), abstention ailleurs.
  **Nom unique de chaque vidéo** (bug du 19 décembre : « Oubli anniversaire » et « Généalogie », refaites en parallèle, ont fini la même
  minute, ont pris toutes deux « 2026-12-19_14h18_emission » et l'une a écrasé l'autre) : `moteur/nom_video.py` RÉSERVE le nom auprès
  de GitHub avant de le prendre (étiquette « nom-video/<nom> », atomique : la 2e fabrication reçoit « existe déjà » et prend
  « emission2 ») ; réservation impossible -> numéro tiré du numéro de la fabrication ; réservations de plus de 2 jours effacées ;
  NOM_RESERVE=0 pour l'ancien. Aucune collision avant celle-ci dans l'historique.
- **Audit complet du 19 décembre 2026 au soir (demande de l'auteur : code, site, robots, données)** : code (pyflakes : aucune vraie
  erreur), 414 tests, site en ligne ouvert dans un navigateur (téléphone 420 px et PC 1280 px : aucune erreur de code, aucun
  débordement ; ESLint « no-undef » propre ; tous les `$("#…")` existent), robots GitHub (5 jours : tous réussis sauf 2 coupures du
  réseau de GitHub), secrets (aucun dans le dépôt), registre des pannes, historique. **Réglé** : 1. **noms écrits à l'écran** : les
  sous-titres incrustés en capitales de l'original étaient pris pour des noms de personnages (« Pipi », « BABy », « HEURe? », « J'ai pas
  du tout », « SCRABBLE »…) et avaient déplacé des répliques dans 16 vidéos (8 encore dans la liste, 2 publiées) ->
  `verif_finale.etiquettes_fiables` (texte prononcé au même moment = sous-titre ; « ? », « ! » ou mot de phrase (`MOTS_PHRASE` : je,
  est, pas, voilà…) = morceau de phrase ; plus de 4 textes différents = aucun nom) et les noms doivent CONFIRMER au moins 65 % des
  répliques déjà placées (`ETIQ_ACCORD`) ; jamais contre une réplique confirmée par l'image (`_plan_ok`) ou recousue ;
  verif_finale.py ajouté à `pre_ecoute.FICHIERS_ECOUTE` (réserve réécoutée) ; 2. **contrôleur du soir lancé 2-3 fois** le même soir
  (le garde passe plusieurs fois entre 21 h et 21 h 30) : une seule fois (garde.yml regarde s'il a tourné dans les 3 dernières heures) ;
  3. barre de progression : une vidéo TikTok refaite s'affichait « 🎭 Sketch » (`principal`, filière de la vidéo refaite) ; 4. âge écrit
  en mots par l'IA (« enfant ») : le compte rendu plantait (`studio.age_num`, aussi dans perso_croquis et toon) ; 5. « erreur avalée
  dans cartoon.pose : truth value… » (`jeu_original.appliquer` : valeurs ramenées à des nombres) ; 6. registre des pannes : « Gemini n'a pas
  pu écouter () » = appel secondaire sauté pour garder le quota (message clair, pas une panne), quotas gratuits d'OpenRouter et de Groq
  (relais prévu) plus comptés. **Restent à décider par l'auteur** (rapport rangé hors du dépôt) : refaire les 8 vidéos de la liste
  touchées par les faux noms ; 115 vidéos non publiées dont 43 d'octobre (ancien style) et 67 sous 70 de confiance ; 4 paires de vidéos
  sur le même son encore dans la liste ; budget Modal à 23,66 $ sur 30 $ le 19 du mois ; Silero VAD tombé une fois
  (« torch.jit has no attribute load ») ; vitrine.json / tiktok_studio.json absents (deux 404 sans gravité dans le site).
  **« Généalogie » refaite le soir du 19 décembre** : les répliques étaient justes, mais confiance 0 : 1. la mère (« Oui je suis ta mère »)
  dessinée en grand homme chauve : le bébé répond « Mon fils. » et cette réponse comptait comme « on l'appelle mon fils » ; avec un
  seul doubleur, ce seul indice décidait -> ce que le personnage dit ÊTRE compte fort (`studio.IDENT_F` / `IDENT_H` : « je suis ta
  mère / ton père / ta sœur… », ×3) et, avec un seul doubleur, les mots ne décident que s'ils sont nets (force ≥ 2) ; 2. fiche de
  tournage à l'envers (la mère « 10 ans », le bébé « 35 ans ») : `fiche_tournage.controle_regles` remet le genre dit, l'âge d'un parent
  qui le dit (40 ans) et celui de son enfant (bien plus jeune) ; casting : « je suis ta mère » = parent (`IDENT_PARENT`) ; 3. 11 fausses
  alertes « synchro » : le contrôle regardait la bouche de la fillette assise à la hauteur de la tête du grand debout (une seule hauteur
  par scène) -> hauteur de la tête de CHACUN (`cartoon` TETES_YR -> RENDU["tetes_yr"], `verif_finale._tete_y` pour la synchro et les
  bouches muettes).
- **RÈGLE « cohérence des personnages » (demande de l'auteur du 19 décembre 2026 : « que ce genre de problème n'arrive plus »)** :
  `moteur/coherence.py` (COHERENCE=0 pour couper) : ce que le DIALOGUE dit de chaque personnage est un fait qui passe avant la voix,
  l'image et l'IA (seul un choix de l'auteur passe avant) : ce qu'il dit être (« je suis ta mère / ton père / ta sœur / ton fils… »,
  force 3), ce que l'autre lui dit qu'il est (« t'es mon fils », « tu es ma fille », force 3), comment l'autre l'appelle seulement en
  VRAI appel (fin de phrase « merci maman », ou début suivi de tu / vous / ton… : « Papa, tu viens ? » ; « Papa, c'est mon fils » parle
  de papa, pas à lui ; « c'est mon fils » n'est pas un appel ; force 1) ; homme / femme décidé avec 3 points d'avance ; âge : parent
  ≥ 30 ans, grand-parent ≥ 60, couple ≥ 18, enfant d'un parent présent au moins 18 ans plus jeune. Appliquée à TROIS endroits : casting
  avant le dessin (`studio.genre_voix` : vote 6 ; âge du casting ramené dans ses bornes), fiche de tournage
  (`fiche_tournage.controle_regles`), et vidéo finie (`verif_finale.coherence_personnages` : point grave « cohérence des personnages »,
  corrigé sans IA ni décor neuf par le compte rendu via `appliquer_voix` -> `_casting_auteur` genre / âge (nouvel âge = nouvelle taille),
  et défaut BLOQUANT de la barrière de qualité s'il reste). Essai sur les 412 vidéos gardées : seule « Généalogie » est signalée (aucune
  fausse alerte) ; 14 vidéos ont des liens de famille lus dans le dialogue, toutes cohérentes avec leur dessin.
- **Audit du 21 décembre 2026 (remarque de l'auteur : « depuis le prompt de ChatGPT, l'attribution des voix n'est quasiment jamais sur
  le bon personnage ; ça démarre bien puis les voix sont au hasard »)** : salve du jour relue (journaux de la fabrication ET de la réserve
  de sons, où l'écoute est faite) ; « Oubli d'anniversaire » (@jawedyoussef, vraies personnes) vérifié image par image. Mesure sur les
  412 vidéos gardées (accord image de l'original / répliques finales) : pas de chute nette depuis le 18 décembre ; le problème est
  plus ancien (déjà signalé le 5 décembre) mais touche plus de vidéos depuis que les créateurs d'origine (vraies personnes) sont suivis.
  **Cause** : la femme parle entre 172 et 345 Hz, l'homme entre 139 et 196 Hz ; le témoin « hauteur » a pris le ton calme / le ton
  énervé pour deux personnes (« 166 et 260 Hz bien séparées » : 10 phrases déplacées, 7 bulles coupées), puis le compte rendu
  (`voix_dessin` + `appliquer_voix`, hauteur seule) a encore déplacé 3 bonnes répliques, alors que le témoin IMAGE (visages, Light-ASD)
  disait juste ; la vidéo a fini recalée. Le banc d'essai des voix ne pouvait pas le voir : ses 3 cas sont des voix homme / femme bien
  séparées. **Règle** : quand l'image lit de VRAIS visages (`verif_finale.image_forte` : sources « visages » ou « Light-ASD » gardées
  dans sk["doublage"]["vue_sources"], et `vue_fiable`), l'image passe AVANT la hauteur de la voix : `attribuer_par_image` décide aussi
  sans « un seul acteur », même contre une réplique confirmée par la hauteur, et marque `_image_ok` toutes les répliques qu'elle confirme
  ou corrige ; plus aucune étape « hauteur » n'y touche ensuite (`attribution._intouchable`, `equipe.voix_finales` / `hauteur_finale`,
  `doublage.scinder_melangees`, `verif_finale.voix_dessin`, `appliquer_voix`) ; IMAGE_FORTE=0 pour couper. Essai sur la vidéo : 9 répliques
  rendues (7 vérifiées justes à l'image, 2 en limite de plan), 31 sur 42 protégées. Dessins animés (pas de visages lus) : inchangé (le
  témoin « plans » du 19 décembre s'en charge). Aussi : **barrière de qualité** : il faut 3 répliques « synchro » pour recaler (une vidéo
  juste avait été recalée pour UNE fausse alerte ; `deuxieme_chance.SYNCHRO_MIN`) ; **compte rendu** : plus de « personnages » créés à
  partir d'objets (« casting de ordinateur / télévision / gâteau » : `remarque.appliquer` ignore un rôle inconnu) ; `locuteurs.ETAT
  ["hauteurs"]` remis à zéro à chaque son (le journal de la réserve affichait les hauteurs du son précédent). Écoute de la réserve
  refaite toute seule (fichiers changés). Tests : tests/test_decembre21.py.
- **« QUI PARLE » : UNE SEULE MÉTHODE, `moteur/fil_unique.py` (22 décembre 2026, l'auteur : « Fais tout »)** : passe EN DERNIER (fin de
  `doublage.preparer` et `depuis_sketch(controle=True)`) et pèse ENSEMBLE, phrase par phrase : le plan de caméra montré, la voix (empreinte
  WeSpeaker, poids mesuré sur la vidéo : faible si un doubleur fait tout), l'avis des contrôles précédents. Le nombre de personnages en
  sort. Un seul plan de caméra, plus de 4 personnes ou une correction de l'auteur : elle se tait. FIL_UNIQUE=0 pour couper.
  **Banc** : `python moteur/banc_fil.py` (15 vraies vidéos, vérité mot par mot, tests/banc_fil, 1 s) : 84,5 % -> 95 % de la parole au bon
  personnage (« Pire date » 56 -> 98, « Amis et tensions » 72 -> 99, père et fils 71 -> 99 ; « Vengeance » recule, 87 -> 77). TOUTE modification
  de « qui parle » passe d'abord par ce banc ; ne plus empiler de contrôle qui décide seul. Leçon : une étiquette de vérité tirée de
  l'image seule est fausse quand la caméra montre celui qui ÉCOUTE (« Mais papa c'est ton père » dite par la mère sur l'image du bébé).
  **Confiance honnête** : plus de 12 % de parole incertaine = point à vérifier (30 % : grave) ; méthode muette et image illisible = note
  plafonnée. **Bug réparé** : une réplique coupée par les plans (19 décembre) décalait d'un cran le son, donc les bouches, des suivantes.
- **Suite du 22 décembre 2026 (choix de l'auteur 5 à 8, 10, 11)** : **le texte ÉCRIT par le créateur fait foi** (5,
  `ocr.ecrit_fait_foi`, ECRIT=0) : si 75 % des lettres entendues sont écrites à l'écran, les passages mal entendus sont remplacés par ce
  qui est écrit (instants gardés ; l'IA remet accents et espaces mais ses lettres doivent être exactement les mêmes ; logos et enseignes
  ignorés ; nombres laissés) ; sk["doublage"]["ecrit"]. **Portraits** (6, `moteur/portraits.py`, PORTRAITS=0) : une image de chaque personnage
  prise sur SON plan (fil_unique "portraits"), une IA gratuite remplit une fiche à choix fermés -> cheveux, barbe, lunettes, couvre-chef,
  haut, couleurs, tranche d'âge ; l'auteur passe avant. Plus de personne inventée d'après les mots (« Bonjour Madame ») quand on sait qui est
  à l'image. **Contrôle final** (7) : sous-titre écrit par le créateur jamais compté comme faute grave. **Choix des sons** (8,
  `doublage.mal_compris`) : gardé si l'on sait qui parle, même avec un seul acteur ; écarté si plus de 15 % est incertain. **Écoute plus
  rapide** (10) : musique jugée AVANT la longue écoute (`doublage.TIRAGE`) ; son écarté retenu 30 jours (« ecarte_… » dans la release
  sons-prets : les mêmes étaient réécoutés à chaque réserve) ; 6 plans de caméra ou plus = témoins lents ou payants pas consultés
  (Grounding DINO, SAM 2, NeMo, relectures d'IA ; `fil_unique.regarder`, FIL_SEUL=0). **Modal** (11) : la réserve respecte le plafond ;
  décors neufs étalés sur le mois (`decors.budget_du_jour`, BUDGET_ETALE=0) ; sans budget, les peintures déjà payées du même genre de lieu
  resservent (`decors.meme_lieu`) au lieu de tout passer en croquis.
- **Barbes** : jamais de grosse barbe (barbe mal rasée au plus) ; adultes et 16-17 ans seulement, jamais d'enfant barbu.
- **Jury qualité** (`moteur/qualite.py`) : 5 critiques (humoriste, réalisateur, DA, son, spectateur), gratuit ET Claude, corrections
  automatiques puis nouvelle version (on garde la meilleure), mémoire des erreurs qui reviennent ; à enrichir à chaque remarque de l'auteur.
- Code : `moteur/studio.py` (`decouper`, `plans_larges`) et `moteur/cartoon.py` (`vue`, `cadre_plan`) ; réglage MONTAGE (large par défaut, dynamique, simple).

## Claude et les outils payants (sons TikTok)
- Claude (s'il a du crédit) : mise en scène du son TikTok (qui parle, découpage, émotions, indications de jeu, lieux, tenues, objets),
  analyse des images clés de la vidéo d'origine, jury et contrôle de la vidéo finie ; ElevenLabs : isolation de la voix et
  transcription ; Modal : décors semi-réalistes (SDXL) et écoute (NeMo, Florence-2). Le repli gratuit reste TOUJOURS disponible.

## Relais gratuits de Claude (branchés : secrets GitHub MISTRAL_API_KEY et GEMINI_API_KEY)
- Tous les appels passent par `reseau.claude()` : Claude d'abord (s'il a du crédit), puis **Mistral** (texte, humour en français)
  et **Gemini** (en premier pour les images : doublage, jury) ; offre gratuite Mistral : seuls ministral-14b (30/min, images) et
  ministral-8b (188/min) répondent (medium/small = 0/min, large = payant) ; un fournisseur à quota épuisé est sauté pour la fabrication ;
  sans aucune IA : sketchs de secours + studio sans IA. Coût compté à 0 pour Mistral / Gemini. Voyants du site : `moteur/credits.py`
  (episodes/credits.json, bouton « Vérifier maintenant » = workflow credits.yml, et à chaque vidéo).
- Branchés depuis : Groq, OpenRouter `:free`, IA de secours sur Modal, GitHub Models (sans clé, 4 décembre 2026). Pistes : Cerebras,
  Cloudflare Workers AI, Z AI (clés gratuites à créer) ; Cohere interdit l'usage commercial.
- **DeepSeek chez OVHcloud** (22 décembre 2026, l'auteur : « ajoute-le comme secours gratuit », « je ne veux rien payer ») :
  `reseau.FOURNISSEURS["ovh"]`, modèle DeepSeek-V4.1-Flash-1017, appelé SANS CLÉ = gratuit, 2 demandes par minute (31 s entre deux
  appels). Avec une clé OVH chaque mot serait facturé, et l'API officielle de DeepSeek est payante : `reseau._entetes` n'envoie jamais de clé.
  Texte seulement, passe après toutes les IA gratuites et avant Modal. Saturé (429) : 5 minutes sans lui, l'IA suivante prend le relais
  tout de suite. Pas testé par « Vérifier maintenant » (garde ses 2 demandes) et ne compte pas comme une IA qui répond. Appels du jour :
  « IA gratuites aujourd'hui » du site. Interrupteur `OVH_IA=0`. Tests : `test_outils_decembre.TestDeepSeekOVH`.

## Langue
- L'auteur parle français : répondre et documenter en français simple.


# Style « spectacle » : « Le décor réagit » (22 décembre 2026)

Demande de l'auteur, après plusieurs maquettes refusées (univers dessinés, scènes sans personnages, faux cinéma) : garder les personnages de la chaîne, mais
peints et spectaculaires, avec un décor qui réagit ; puis « aller bien plus loin » : une panoplie complète, tout construit autour des voix.
- `spectacle_catalogue.py` : la panoplie (têtes, costumes, mains, chapeaux, objets, apparitions, lieux en 3 états, effets, personnages extraordinaires) et les MOTS qui déclenchent.
- `spectacle_voix.py` : la partition. Règles gratuites (mots calés, émotions, force de la voix) + une seule demande à l'IA (SPECTACLE_IA=0 pour couper) limitée aux
  noms du catalogue. Une seule apparition à la fois ; un passage sans rien de neuf est relancé sur un mot. « Je suis un loup » = le personnage se transforme.
- `spectacle.py` : le dessinateur. Les poses viennent du moteur habituel (`cartoon._r_piste_spectacle`), lissées (fini les saccades) ; manches peintes recourbées le long du geste ;
  visage continu (regard, paupières, bouche) ; lumière du décor sur les personnages. Répétition de 5 images avant le rendu : un souci = style habituel.
  Animal ou objet qui parle = style habituel. Pas de redessin partiel dans ce style (les effets dépendent de toute la vidéo).
- `spectacle_pieces.py` : découpe des peintures sur fond vert. `peindre_spectacle.py` + `panoplie.yml` : peinture gratuite sur les machines GitHub (FLUX.2 klein 4B, poids officiels).
- Les machines d'aide reçoivent `_spectacle` et `_spectacle_ia` : même style et mêmes choix que la machine principale.
- Un lieu présent dans la panoplie n'est plus demandé (payant) à Modal quand ce style est allumé.

**Les personnages de la chaîne reviennent** (22 décembre 2026, soir). L'auteur a refusé les personnages peints (« je n'aime pas du tout le style de personnage »), puis
validé l'extrait avec ses personnages croquis (« Continue avec ce style »). Ce qui change :
- `spectacle.PersoCroquis` : même code de dessin que d'habitude (`perso_croquis.dessiner`, vérifié au pixel près par un test), dessiné sur blanc et sur noir pour en tirer la
  transparence, puis éclairé par le décor. Gestes lissés, corps qui rebondit sur la voix, clignement et ressort avant un changement d'émotion, sursaut quand le décor gronde,
  main écartée quand elle cache la bouche de celui qui parle. « Je suis un loup » : c'est LUI qui change (oreilles, crocs, fourrure, queue). `SPECTACLE_PERSOS=peints` : essai refusé.
- `peindre_spectacle.py` ne peint plus que lieux, apparitions et objets (`PANOPLIE_PERSOS=0`). Environ 1 min 15 par image sur une machine GitHub.
- 23 décembre : deux machines sur huit (processeur sans `avx512_bf16`) ont fait 1 image en 5 h ; elles passent maintenant leur tour tout de suite, relancer « Peindre la panoplie » reprend leur part. Descriptions corrigées : serpent et sapin (le vert est mangé au découpage), assiette, bar et classe (variante 2). Variantes extérieures de « voiture » retirées (jamais utilisées : le lieu est l'habitacle).
- Lieu « voiture » = `habitacle` : vu du pare-brise, comme les originaux ; `C.AVANT` = ce qui passe devant les personnages (tableau de bord, volant), effacé pendant une vision.
- La scène reste vivante jusqu'au bout (plus d'arrêt sur image dans ce style). L'apparition de la chute est servie en premier. Objets d'une même phrase : l'un chasse l'autre.
- Accroche coupée au milieu (« POV : Quand ta meuf », toutes vidéos) : `ecrire.titre_entier` garde la phrase entière jusqu'à 60 caractères (TITRE_ENTIER=0).

## 22 décembre 2026 (soir) : voix décalées et voix inversées sur la vidéo d'essai « POV : Quand ta meuf a planté son ex »
Remarque de l'auteur : « les voix sont mal calées par rapport aux images, il y a aussi inversion des voix ». Deux causes différentes, mesurées :
1. **Décalage (gros)** : la vidéo d'essai avait été montée à la main sur le son d'origine ENTIER, alors que répliques, bouches et sous-titres
   sont calés sur le son aux silences raccourcis (11,3 s de moins) : juste jusqu'à 7 s, 9,6 s de retard à la fin. Les vidéos du robot ne sont pas
   touchées : 7 vraies vidéos du 21 décembre comparées à leur bande son, écart de 0 à 0,01 s partout. Barrière : `doublage.piste_calee`, appelée par
   `cartoon._bande_son` : durée différente de celle de l'écoute (> 0,3 s) = silences retirés si c'est l'explication, sinon vidéo refusée. `PISTE_CALEE=0`.
2. **Une réplique inversée (dans le robot)** : à 48,1 s l'homme répète « C'est du passé » (124 Hz, sa bouche bouge). La hauteur l'avait bien confirmé,
   puis `verif_finale.attribuer_par_image` (visages : passent avant la hauteur depuis le 21 décembre) l'a donné à la femme (230 Hz). Règle à sens
   unique : un homme peut crier dans les aigus, une femme à 230 Hz ne descend pas à 124. `equipe.hauteur_finale` marque `_grave` (≤ 150 Hz et ≤ 65 % de
   la voix aiguë) et l'image ne peut plus la déplacer ; elle rattrape toujours les cris (répliques 4 et 8 de la même vidéo). « Oubli d'anniversaire »
   (femme calme à 172 Hz) n'est pas concerné. `VOIX_GRAVE=0`.

### Style « spectacle » allumé pour les vidéos automatiques (22 décembre 2026, soir)
Vidéo complète validée par l'auteur, qui a demandé de l'activer. `emission.yml` : `vars.SPECTACLE || '1'` (sans réglage = allumé ; le bouton du site met
0 pour l'éteindre). En dehors de ce robot (essais, tests, images de référence), le style reste éteint si `SPECTACLE` n'est pas donné.
Vérifié en même temps, aucun conflit avec buzz-insolite (« Curieuse Terre ») : dépôts, sites et réglages séparés ; Buffer commun mais chacun nomme son
compte TikTok (petitsdramas / curieuseterre) et refuse les autres ; elle n'utilise pas Modal. Partagés : les quotas des IA gratuites (le style ne
demande qu'un petit appel de plus par vidéo) et les 20 machines GitHub du compte (« Peindre la panoplie » limitée à 4 machines).

## 23 décembre 2026 : première vraie vidéo du style, « POV : Devine ce qui ne va pas » (recalée par le robot)
Couple en voiture, un seul doubleur (voix ressemblantes à 0,86), l'homme et la femme filmés tour à tour. Trois défauts, trois causes :
1. **24 répliques sur 25 au même personnage** : `fil_unique` avait bien séparé les deux plans, puis les avait FONDUS (même voix) et gardé la
   dernière image comme 2e personne. Mesure sur le banc : les bonnes fusions de grands cadres se répondent directement 0 à 2 fois, ici 11 fois.
   Règle : 4 échanges ou plus = deux personnes (`ECHANGES`, `FIL_ECHANGES=0`). Banc inchangé (95,0 %). Ce son reste difficile (beaucoup de plans sur
   celui qui écoute : 63 -> 69 % juste) mais le doute est maintenant dit (25 %) : au-dessus de 15 %, le tirage l'écarte. Cas : `tests/banc_echange`.
2. **La femme dessinée en homme à moustache** : le titre « Les hommes souffrent » valait pour tous les rôles et le portrait (« femme, tresses »)
   ne votait pas. `portraits.genres_vus` : portraits d'un homme ET d'une femme = 3 voix, titre ignoré, l'avis « un seul acteur » aussi. `PORTRAIT_GENRE=0`.
3. **Chien, lion, coffre sans rapport avec les mots** : choisis par l'IA. Elle ne propose plus que des effets et la couleur de fin
   (`SPECTACLE_IDEES=1` pour revenir). Mots ajoutés : aboyer, deviner, Jedi / Yoda. Cœur et œil géants nettoyés (restes du fond vert).

### Même jour, vidéo de remplacement « Rencontre avec ton beau-père » : deux personnes dans le même plan
Son calé (0,01 s au plus), mais environ 8 répliques du copain données à la fille : ils sont assis côte à côte et la méthode croyait qu'un plan de
caméra = une personne. Le doute annoncé était 0,4 % et aucun contrôle ne l'a vu. Pourtant les voix étaient très différentes (0,4 à 0,6 avec le bon
personnage, 0,1 avec les autres). `fil_unique.plans_a_deux` : si les voix entendues sur un cadre font deux paquets nets et que l'un est la voix d'un
personnage connu sur son propre plan (>= 0,5 ; l'autre paquet <= 0,3), l'image ne choisit plus entre eux, la voix décide. 77 -> 97 % sur ce son,
rien ne bouge ailleurs (seuils de 0,4 à 0,65 essayés : même résultat). Un seul doubleur : la règle se tait. Son ajouté au banc (16 vidéos, 95,1 %).
Limite : deux personnes TOUJOURS ensemble à l'image, jamais seules, restent à la charge des autres témoins. `FIL_DUO=0` pour couper.

## 23 décembre 2026 (suite) : les causes des défauts de « Le pire beau-père » (demande : « règle le souci à la source »)
- **Répliques très courtes au mauvais personnage** (« Papa. », « C'est pas vrai. ») : une voix de 0,3 s ne se reconnaît pas. Nouveau témoin
  dans `fil_unique.py` : `gestes` (où ça bouge à l'image pendant la phrase, plans zoomés recalés par points communs) et `_bouge` (comparé aux
  phrases sûres de chaque personne). Il n'est écouté que s'il donne raison à 85 % des phrases sûres de CETTE vidéo : « argent_mort » bouge
  partout, 68 %, ignoré. Seul dans son plan mais immobile = ce n'est pas lui. Banc : beau_pere 97 -> 100 %, moyenne 95,2 %, aucune baisse
  (`A` rangé dans les fichiers de `tests/banc_fil`). `FIL_GESTES=0`. Environ 15 à 30 s d'écoute en plus.
- **Mots faux à l'écran** (« films de bouleurs », « t'es laitise », « beau pape ») : les deux écoutes faisaient la même faute, donc aucun doute
  relevé ; et une phrase avec un mot en plus ou en moins n'était jamais comparée ; la 3e écoute était jetée quand A = B. `mots_justes.py` : toutes
  les versions comparées phrase par phrase, l'IA signale les phrases sans sens, Gemini réécoute, correction acceptée seulement si le mot a
  été entendu ou sonne presque pareil (`accepte`). `MOTS_JUSTES=0`. Le grand Whisper réécoute aussi chaque
  phrase bizarre TOUTE SEULE (`doublage.isolee`) : « chez Def » dans le son entier devient « chez EDF » (jeu de mots avec « OF »), « bouleurs » -> « boulard ».
- **Copain chauve** : « hérissé » = 9 traits au crayon et des points. Vrai volume pour hérissés, afro, bouclés, tresses. `CHEVEUX_PLEINS=0`.
- **Fausses alertes** : transformation du décor comptée comme « saut d'image » (`RENDU["visions"]`), sursaut compté comme « bouche qui bouge »
  (médiane des phrases écoutées). À la place, le contrôle cite les répliques vraiment incertaines (certitude < 75 %, `FLOU`).
- Limite : « Mal. » (0,16 s, à cheval sur un changement de plan) reste au père ; plus de poids à la voix ne suffit pas. Il est cité.
- Coupe « haute » (afro haute, dessus plat) ajoutée aux portraits et au dessin : celle du copain, rangée faute de mieux dans « hérissé ».
- **Coupe des silences exacte** : ffmpeg de secours (version du jour) coupait par gros paquets, 65 ms d'écart sur 3 s retirées ; `asetnsamples=64` avant `aselect`.

### Vérifié sur les vrais sons le soir même (journal de la pré-écoute du 23 décembre)
- La réécoute du passage seul (`doublage.isolee`) n'avait JAMAIS marché sur le robot : import oublié, erreur cachée par `pannes.avale`, et le test
  mettait un remplaçant à sa place. Réparé ; le test passe maintenant par la vraie fonction.
- Pour que ça ne se reproduise pas : `TestNomsOublies` (pyflakes) relit tout `moteur/` et refuse un nom jamais défini. Trouvé en même temps :
  `principal.py` plantait au lieu de finir proprement quand aucun son TikTok n'était utilisable (import mal placé).
- « sur un nifan » = « OnlyFans » : la consigne demande d'écrire juste les marques entendues de travers, et de chercher au son quand aucune
  écoute n'a de sens.
- 2e écoute (18 h) : la réécoute seule marche, mais « Non. » était devenu « Voulez-vous. » (début de la phrase d'à côté) et l'IA n'avait pas vu
  « nifan ». `accepte` refuse un morceau entendu qui ne ressemble pas au texte gardé, sauf si le reste de la phrase est le même ; le dictionnaire
  (`orthographe.mots_inconnus`, LanguageTool, déjà utilisé) signale les mots qui n'existent pas : nifan, Def, bouleurs, laitise (vérifié en vrai).
- 3e écoute (19 h) : passage bien repéré, mais l'IA gratuite laissait « nifan » et changeait « revenir » en « remis » (une seule écoute). Donc deux
  règles fixes : `MARQUES` (mot absent du dictionnaire qui sonne à 75 % comme une marque connue) ; un mot qui ne sonne pas comme le texte gardé
  doit avoir été entendu par DEUX écoutes.

## 25 décembre 2026 : treize améliorations choisies par l'auteur (points 2, 3, 4, 6, 7, 8, 13, 15, 16, 17, 18, 24, 26)

**Qui parle (2, 16).** « Historique compromettant », rejouée le matin, avait 3 phrases du frère données à sa sœur : une vidéo rejouée ne passait pas par
la méthode unique, puis la hauteur de voix seule (le frère s'énerve, sa voix monte) avait déplacé les répliques, et la confiance était passée de 28 à 64.
Corrigé : `FIL_REJOUER`, timbre exigé en plus de la hauteur (`verif_finale.empreintes_roles`, comparé au rangement PROPOSÉ, sinon « Pire date », mélangée à
57 %, n'était plus réparée). Plan fixe : `fil_unique.fixe` (deux voix nettes, écart 0,41 au moins ; 3e voix à 0,28 et 12 % de la parole). Banc : 16 -> 27
vidéos, 84,3 % -> 96,6 % (les 16 anciennes : 95,2 %, comme avant ; les 8 en plan fixe : 65-100 % -> 91-100 %). Les vérités des vidéos à plusieurs plans
ont été relues en partant de la réponse du robot : à prendre avec prudence. Encore muet : voix presque identiques (un seul acteur), 5 personnes et plus.

**Contrôles (3, 17).** Fidélité : 12 images + texte à une autre IA quand Gemini est muet. « Qui parle » sans image lisible : `voix_rangees` (chaque réplique ressemble-t-elle
à la voix de son personnage). Écoute complète : 9 doutes sur 12 levés sur la vidéo d'essai, 3 gardés. Correction toute seule seulement si deux écoutes sont d'accord,
jamais sur un texte écrit par le créateur ni corrigé par l'auteur.

**Erreurs cachées (4).** `main_d` (image comparée comme un oui / non), `lieu_precis` absent, `f` inconnu dans voix_banque, Silero (« torch.jit has no attribute load »),
et surtout les vidéos rejouées tournaient sans les outils d'écoute (condition du workflow : maintenant tout `|mode`).

**Jury (15).** 10/10 pour une vidéo avec 10 répliques douteuses : +0,8 point PAR reproche retiré. Maintenant 0,8 en tout, et `note_honnete` plafonne (notes détaillées,
répliques douteuses, défauts mesurés, contrôles sautés). `note_jury` garde l'avis d'origine ; les anciennes notes ne sont pas recalculées.

**Celui qui écoute (13).** Bouche toujours fermée, corps qui réagit (`cartoon.reaction_corps`), plus de mots reconnus (`reactions_auto.FORTS`), jamais deux fois la même réaction.

**Vues (7).** 75 vidéos suivies : octobre 786 vues (milieu), novembre 303, décembre 298. La chute date du 31 octobre - 1er novembre, trois semaines après l'ouverture du compte et AVANT
la publication par Buffer (25 novembre) : Buffer n'est donc pas la cause de départ. 10 % de « j'aime » (bon), mais 39 partages et 25 commentaires pour 34 000 vues (très faible).
Pistes, non prouvées : fin du coup de pouce aux nouveaux comptes, contenu jugé « non original » par TikTok. À vérifier par l'auteur : « État du compte » dans l'application.

**Son officiel (8).** Menu 🧪 : mode d'emploi, vidéos conseillées, comparaison automatique (une vidéo sans envoi Buffer mise en ligne depuis le 25 décembre = publiée à la main).

**Profils (18).** Créateurs crédités plusieurs fois par les profils suivis, lus sur TikTok le 25 décembre : ton_pote_gillian (1,2 M de vues au milieu), douglefrise (873 000), rockylevrai (280 000),
julieventurelli (72 000), guimauve.tv (67 000), estebanvial (1 M, plus rien depuis 166 jours). « ben » proposé par le robot est un compte anglais : à ignorer.

**Écoute (24).** ~9 min par son, 55 min pour la réserve. Un changement des fichiers `LEGERS` ne fait plus tout réécouter (`rafraichir`), les commentaires ne comptent plus, la réserve
vaut 7 jours (3 avant), textes à l'écran lus en parallèle (`OCR_AVANCE`) et arrêtés après une image sur 4 si rien ne change (`OCR_RAPIDE`), objets cherchés seulement s'ils sont dits (`OBJETS_RAPIDE`).

**Alléger (26).** Rien n'a été effacé. 23 Go de vidéos archivées, dont 8 Go qui ne sont plus dans la liste (~100 vidéos) : à l'auteur de décider. Les archives GitHub ne coûtent rien.

## 26 décembre 2026 : trois outils gratuits sans clé (accord de l'auteur : « Branche les trois »)

- **Nemotron 3 Diarization** (NVIDIA, 100 M, OpenMDW 1.1) : seul, 89 % de la parole au bon personnage sur les 15 vidéos du banc dont le son est gardé (notre méthode : 97 %),
  1 s de calcul. Branché en 5e témoin de `fil_unique` (`_entendu`), écouté seulement s'il retrouve 85 % des phrases déjà sûres. Accord mesuré : 89 à 100 % sur les vidéos où il a raison,
  13, 41 et 60 % sur les trois où il se trompe (canicule, couple en voiture, petit frère) : l'écart est net. Banc : 96,6 -> 96,9 % (ces 15 vidéos : 97,5 -> 98,1), aucune baisse.
  Les 12 autres vidéos du banc n'ont plus leur son : elles tournent sans ce témoin (clé « V » absente du fichier).
- **Cohere Transcribe 2 Nano** (450 M, Apache 2.0) : 86 % de mots communs avec nos textes sur 16 sons, ~5 s par son, début des mots à 0,05 s près (milieu) mais plus de 0,5 s pour un sur
  dix : il ne remplace pas le calage. Un son presque entièrement raté : `fiable` l'écarte sous 70 % de mots communs. Témoin de `mots_justes` (`temoins`) : il compte pour corriger une phrase
  en doute, ne crée pas de doute seul ; et il remplace Groq (2e et 3e écoute) quand Groq ne répond pas.
- Tous deux demandent transformers 5.27 (robot : 5.22.1) : version posée à part, programme séparé (`ecoute_libre._lancer`), donc rien d'autre ne change. Aucun code téléchargé
  (`use_kernels=False`, pas de `trust_remote_code`), poids .safetensors, versions figées. 1,3 Go de plus en cache (clé hf-ecoute-v6).
- **Qwen3.8 chez OVH** (images, sans clé) : dernier gratuit, avant Modal. OVH coupe les réponses sans clé à 500 jetons, la réflexion les mangeait : `reasoning_effort = none`, et une réponse
  coupée est refusée. Souvent saturé (2 demandes par minute). DeepSeek (texte) a peut-être le même plafond : pas pu être vérifié ce jour-là (saturé).
- Écartés : Pollinations (100 réponses par jour), LLM7 et Kilo (intermédiaires), MOSS et Trelis (code à télécharger), Gemma 4 et plus gros (trop lourds pour GitHub).

## 26 décembre 2026 (suite) : douze points contre les défauts (accord de l'auteur : « Fais tout »)

Point de départ : les 6 sons de la réserve relus et réécoutés un par un. Deux étaient mal répartis alors que le robot n'annonçait presque aucun doute.

1. **Qui parle, fausse certitude.** « Arbre généalogique » (25 répliques sur 26 au même homme, 2 % de doute) et « Le voisin du dessus » (couple fondu en une personne). Cause : les deux
   personnes sont dans le MÊME cadre et ont des voix proches. `fil_unique.cotes` : ça bouge à gauche puis à droite, à la même hauteur, jamais des deux côtés à la fois, pas au bord de
   l'image. Banc porté à 29 vidéos : 95,3 % sans, 96,9 % avec, aucune ancienne en baisse. `seul_a_parler` : 90 % de la parole au même alors qu'on en voit deux = doute de 30 % au moins.
2. **Points d'interrogation** (`relecture.est_question`) : tournures sûres, sans IA ; servent aussi à la mine de question. Banc des textes : 26 -> 70 % de questions trouvées, 0 à tort.
3. **Mots faux** : `FAUTES` (« évaluerais-vous », « c'est qui luit ») sans IA ; les autres par l'IA, gardés seulement si ça sonne pareil (80 %) ou si le passage réécouté seul le dit.
4. **Phrases mal coupées** : `coller` (« d 'abord », « ? » seul, « J. ») avant de couper en répliques, `recoudre` (« fière de son » / « corps. ») après « qui parle ».
5. **`banc_textes.py`** : 6 vrais sons, vérité dans tests/banc_textes.json (null = douteux même à la relecture : à compléter à l'oreille, jamais deviné).
6. **Hashtags** : #prof / #ecole sur 14 des 60 dernières vidéos à cause de « note », « cours », « classe ». Il faut maintenant 2 points (mot sûr 1, ambigu 0,5, sûr dans le résumé 2).
7. **Commentaire** « Donc ou Paris ? » : prénoms d'une liste, ou vraiment appelés (« Non Kenza ! »).
8. **Question répétée** (12 sur 60) : `varier`, et l'exemple est retiré de la consigne donnée à l'IA.
9. **Gros mots** : masqués à l'affichage seulement (`legende.masquer`). L'effet sur les vues n'est pas prouvé ; bouton sur le site.
10. **Expressions** : Gemini muet sur 4 sons sur 6 -> une autre IA gratuite (`jeu_dessin._autre_ia`) ; et un original en gros plans tour à tour, qui ne donnait jamais rien, est lu.
11. **Fausses alertes** : `fiche_tournage.trier_fidelite`, essayé sur les 22 remarques des 90 dernières vidéos : 7 écartées, 5 légères, 10 gardées graves.
12. **Relecture finale** : le dialogue entier, personnages compris ; une réplique qui n'a pas de sens dans cette bouche baisse la certitude, sans rien déplacer.

**Première vraie écoute (21 h, 6 sons neufs).** Relecture et autre IA pour les expressions : elles marchent. Trois défauts vus et corrigés : texte écrit mal lu à l'image (« troplalloco »,
« cceur ») préféré aux mots entendus -> contrôlé au dictionnaire (`ECRIT_CONTROLE`) ; « Sous-titres par Juanfrance » inventé par l'écoute -> retiré ; « chal chal chal » et 7 personnes
filmées dans la rue -> écartés au tirage (`SON_INEXPLOITABLE`).

**Phrase partagée entre deux personnages (27 décembre 2026, `RECOUDRE_LONG`).** Seconde écoute réelle : « Nan, je » (elle) / « parle avec ma copine Clara. » (lui) et « D. » / « Accord ». La règle de
`relecture.recoudre` ne rendait que 1 ou 2 mots. Une réplique qui finit par un mot appelant une suite (« je », « ma », « de »… jamais « mais » : c'est souvent quelqu'un qu'on coupe) est désormais recollée jusqu'à
6 mots, au plus 0,7 s après ; un seul mot isolé en fin de réplique part au contraire avec la suite. La certitude de ces répliques descend à 70 : le contrôle final sait qu'il y a un doute. `coller` refait « D'accord ».

**Points d'interrogation écrits par le créateur (27 décembre 2026, `ECRIT_QUESTIONS`).** Vidéo d'essai « Fausse dispute pour virer un pote » : 34 répliques sur 34 au bon personnage, mais « Pierre ? », « Donc tu prends
son parti ? », « Il parle de moi dans mon dos ? » étaient écrits avec leur « ? » dans l'original et l'avaient perdu chez nous (seuls les mots DIFFÉRENTS étaient repris). `ocr.questions_ecrites` les repose sur le mot entendu,
au même instant, si les textes à l'écran sont bien les sous-titres du dialogue. Mesuré sur 6 sons : 21 de plus, tous écrits par le créateur.
