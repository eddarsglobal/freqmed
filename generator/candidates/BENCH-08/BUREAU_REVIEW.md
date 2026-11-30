# BENCH-08 — Native Acoustic Bench Qualification & Physical Safety Evidence Engine

## Périmètre
Base BENCH-07 R5 3840a8c1b051f32915ab5663743f290849870dfe, qualification propriétaire 30 novembre 2026 (PR #68, commentaire 7273617271). RoadMap 1.1.0, clauses A/E/F/G, P0.04 et P1.03 préparés seulement, sans promotion. G0 revue indépendante en attente ; G2 NOT_CERTIFIED ; G3 NOT_AUTHORIZED. Ni émission, acquisition, réglage, ouverture de flux ou expérience biologique.

## Nouvelle preuve matérielle, pas de rejeu des tests
Un seul collecteur natif mac_bench_identity.c, utilisant les helpers exacts BENCH-01, BENCH-02 et BENCH-06 en lecture seule. Deux instantanés actuels des endpoints audio, identité de périphérique et identité de modèle déclarées par HAL (SHA-256 dans le rapport, brut seulement en mémoire du sous-processus), canaux, route, activité, domaine d'horloge, défauts, formats virtuels/physiques du couple par défaut. Modèle du Mac lu via sysctl hw.model. Le modèle UID n'est pas une référence commerciale, ni une attestation d'identité physique. Le modèle peut être inconnu. Liaison stricte des descripteurs du couple avec l'inventaire, contrôle des deux instantanés, comparaison du condensat descriptif BENCH-06 R1 à titre informatif ; les identifiants OS peuvent changer après redémarrage. Pas de requalification des suites historiques ni de collecte EM dans cette étape. Les collecteurs réutilisés sont épinglés, pas modifiés. Le binaire n'importe parmi les symboles Audio* contrôlés que les deux fonctions de lecture HAL ; aucune écriture de propriétés ni opération de flux. Pas d'audit de sécurité exhaustif.

Le nouveau classement distingue les entrées USB disponibles ayant une identité distincte de la sortie par défaut, sans conclure qu'elles constituent un instrument indépendant ou étalonné. Le microphone interne ne constitue pas un témoin indépendant démontré. Une liste USB vide ne signifie pas absence d'appareil autonome, d'instrument non connecté ou de matériel hors CoreAudio. Le PASS d'inventaire signifie uniquement instantanés stables et liaison cohérente, même si le couple n'est pas prêt ou aucun appareil USB n'est présent. Un changement entre captures donne BLOCK_CHANGED, avec dossier de constat ; pas de mesures fictives. Identifiants inconnus non inventés.

## Preuves à obtenir pour le Bureau
| Élément | Déjà disponible | Action concrète / preuve manquante |
|---|---|---|
| Mac, transducteur, capteur | Inventaire historique et nouveau constat natif à exécuter | Relever référence commerciale réelle des appareils existants, documentation fabricant, configuration physique non biologique et identité du banc |
| Limites matérielles | Formats numériques déclarés | Limites physiques documentées, analyse de risques et critères approuvés par les spécialistes ; aucune limite déduite des dBFS ou d'un niveau numérique |
| Instrument indépendant | Aucune qualification indépendante attestée | Identifier le matériel de mesure autonome ou externe déjà disponible (référence, documentation, chaîne de mesure, étalonnage traçable et incertitude) |
| Arrêt indépendant | Interlock logiciel et quiescence privée qualifiés | Identifier dispositif d'arrêt distinct du processus et preuve de son efficacité, à évaluer dans le cadre autorisé |
| Cycle de vie réel | Syntaxe native R1/R4, intégration privée R5 | Détachement OS et délais réels non vérifiés ; preuve et revue avant admission |
| G2/G3 | RoadMap, dossiers propriétaires | Décisions tracées des fonctions compétentes, risque et autorisation spécifique du banc non biologique |

Aucun achat imposé. L'inventaire doit aider à déterminer si le matériel existant suffit ; s'il manque un instrument indépendant ou un arrêt physique vérifiable, documenter le manque au lieu de lever les verrous. Le JSON produit contient des champs de preuves requis à null : il ne constitue pas une attestation et n'autorise rien, même si les champs étaient renseignés ultérieurement. Les rôles B04/B06/B07/B08/B09/B10 sont des fonctions à solliciter, aucune approbation indépendante n'est présumée. Ne pas effectuer d'essai physique avant décision conforme à la RoadMap. Aucune exposition biologique ou revendication thérapeutique.

## Vérification
16/16 nouvelles assertions du parseur et du classement réellement exécutées sous Linux Python, fichier exact vérifié par git hash-object : 5320b549dd0ec7af3b56da522a8d06e372c57fdb. Vecteurs de contrat seulement, jamais exportés comme observations. Qualification Mac à réaliser : dix empreintes, une compilation stricte du nouveau collecteur, audit ciblé des imports et deux lectures réelles ; aucun résultat Mac anticipé. Aucun téléchargement de dépendance, installation, achat, rejeu historique ou modification RoadMap. 
