# BENCH-08 R2 — Existing Hardware Eligibility & Independent Metrology Qualification

Base BENCH-08 849021ba52c2c4c7c46a8b318fe95a526ad55a1d, qualification propriétaire PR #69 commentaire 7284006199. RoadMap 1.1.0 inchangée. Le constat précédent indique quatre endpoints, aucun candidat USB et une entrée OTHER mono non identifiée. L'objectif est de résoudre cette lacune ciblée, pas de réexécuter la suite précédente.

## Identification ciblée
Le fichier JSON BENCH-08 local est requis ; son snapshot canonique est comparé au SHA-256 rapporté par le propriétaire. Le modèle et l'architecture hôtes doivent correspondre. Ceci ne constitue pas une attestation cryptographique de la machine ou de l'ensemble du rapport. Le collecteur liste uniquement les UID nécessaires à la résolution de l'identité, puis lit les propriétés du périphérique correspondant à l'empreinte cible. Le numéro OS 128 n'est pas figé. Deux captures ciblées encadrées par la résolution de l'UID ; vérification de l'empreinte modèle. Lecture du transport brut et FourCC, canaux, activité, domaine d'horloge, nom et fabricant déclarés par HAL. Les UID bruts ne sont pas conservés ; les noms/fabricants peuvent être personnalisés et restent dans le JSON local, non affichés par le lanceur. Aucun flux, modification ou ouverture d'instrument. Absence, ambiguïté, changement ou métadonnées partielles sont des états distincts ; exit 0 signifie capture stable, non éligibilité physique. Une identité HAL peut être logicielle et ne prouve pas une référence commerciale, une chaîne indépendante ou un étalonnage.

## Éligibilité indépendante
- Entrée intégrée : compatibilité descriptive uniquement, pas de preuve métrologique indépendante.
- Sortie intégrée : compatibilité descriptive uniquement, pas de limites physiques ni arrêt indépendant qualifiés.
- Interface virtuelle : non admissible comme témoin matériel.
- OTHER : identification déclarative à effectuer, aucun statut physique présumé.
- Instrument autonome/non connecté : non détectable par ce collecteur ; vérifier l'existence auprès du propriétaire sans achat présumé.

Pour toute qualification, B04/B06/B07/B08/B10 doivent disposer de la référence réelle de l'instrument, de son identité physique, de la chaîne de mesure indépendante, du certificat d'étalonnage applicable, de l'incertitude documentée, des limites du transducteur, de l'arrêt indépendant et de l'analyse du banc non biologique. Ces huit preuves sont explicitement nulles dans le nouveau dossier, et le module n'a aucun chemin d'autorisation même si des documents sont apportés ultérieurement. G2 non certifié, G3 non autorisé. Aucun avis indépendant présumé. Aucune émission, acquisition, expérience biologique ou revendication médicale.

## Preuves de développement
18 nouvelles assertions réellement exécutées sous Linux Python, après correction d'une valeur numérique FourCC erronée dans un vecteur de test. Fichier final exact vérifié par git hash-object : 61d54148897d89c0f1594fa1d8b08974ca17bcd6. Vecteurs de contrat seulement. Qualification Mac à réaliser : cinq empreintes, une compilation stricte, audit ciblé des imports audio et lecture de métadonnées ciblée. Le collecteur Apple et le lanceur complet n'ont pas été exécutés ici. Aucun test historique répété, aucun achat, installation ou changement de RoadMap. La prochaine décision doit dépendre des observations et des instruments existants attestés, sans créer de preuve de métrologie fictive.
