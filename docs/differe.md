# Remarques mises de côté

Petits défauts et améliorations repérés en chemin, à traiter plus tard. Rien ici n'est bloquant : un problème bloquant se corrige tout de suite.

Une remarque par ligne, ajoutée à la fin, au format ci-dessous. Une remarque traitée est retirée : git en garde la trace.

`- **<constat>** (<fichier ou document>) : <conséquence>. Piste : <action possible>. Source : <skill et slug>, <AAAA-MM-JJ>.`

## Remarques

- **Quatre connexions muettes retardent la page d'environ 5 s** (`vidimost/server.py`) : elles occupent les 4 fils d'exécution, puis le blocage se lève seul. Piste : augmenter `THREAD_COUNT` si cela se produit à l'usage. Source : check socle, 2026-12-27.
- **Un disque plein à la création de la base donne une erreur Python brute** (`vidimost/database.py`) : le démarrage échoue sans message en français. Piste : transformer l'erreur en `StartupError`. Source : implement socle, 2026-12-27.
- **Le nombre maximal de décimales n'est pas dans le modèle de données** (`docs/datamodel/dd.md`) : la spec fixe 10, le dictionnaire dit seulement « 0 ou plus ». Piste : l'ajouter avec `/datamodel dd`. Source : spec creer-mesures, 2026-12-27.
- **Après l'ajout d'une mesure, le premier groupe est de nouveau sélectionné** (`vidimost/web.py`) : il faut rechoisir le groupe à chaque ajout. Piste : garder le dernier groupe choisi. Source : implement creer-mesures, 2026-12-27.
- **L'adresse `/measure-groups` donne une erreur 405 si on la valide à la main** (`vidimost/web.py`) : elle apparaît dans la barre du navigateur après un nom de groupe refusé. Piste : la rediriger vers `/measures`. Source : implement creer-mesures, 2026-12-27.
- **Les tests des requêtes SQL utilisent une base dans un fichier temporaire** (`tests/conftest.py`) : `CLAUDE.md` demande une base SQLite en mémoire. Piste : ouvrir une base en mémoire pour `tests/test_repository.py`, ou assouplir la règle. Source : check creer-mesures, 2026-12-27.
- **Une spec reste `Contrôlée` après un correctif fait plus tard** (`.claude/skills/fix/SKILL.md`) : le statut dit que la spec a été relue une fois, pas que le code actuel l'a été. Piste : la repasser à `Implémentée` quand un correctif touche à son comportement. Source : implement statut-controlee, 2026-12-27.
- **Vider une journée peut laisser un commentaire de période sans aucune journée** (`vidimost/repository.py`) : le modèle de données réserve ce commentaire aux périodes qui couvrent au moins une journée, et supprimer la dernière ne le retire pas. Piste : décider du comportement dans la spec « Commenter une période ». Source : implement saisir-journee, 2026-12-27.
- **Le clavier et la confirmation de sortie n'ont pas de test automatisé** (`vidimost/static/day.js`) : `CLAUDE.md` exclut les tests dans un navigateur, donc une régression ne se verrait qu'à l'usage. Le script a été essayé dans Chromium, pas dans Firefox. Piste : refaire l'essai à la main à chaque changement de ce fichier. Source : implement saisir-journee, 2026-12-27.
- **Aucun champ n'a le focus à l'ouverture de la page « Journée »** (`vidimost/templates/day.html`) : il faut 8 `Tab` dans Chromium pour atteindre la première mesure, et `Ctrl+Entrée` ne fait rien tant qu'on n'est pas dans le formulaire. Piste : donner le focus au premier champ, sauf après un refus. Source : check saisir-journee, 2026-12-27.
- **La limite de 15 chiffres n'est pas dans le modèle de données** (`docs/datamodel/dd.md`) : la page « Journée » et la spec de l'import l'appliquent, mais la base accepte un nombre plus long. Piste : l'ajouter à `valeur-nombre` avec `/datamodel dd`. Source : check saisir-journee, 2026-12-27.
- **Deux ADR citent un objectif retiré du PRD** (`docs/adr/0001-proposer-une-interface-web-locale.md`, `docs/adr/0005-ecrire-l-interface-en-html-avec-peu-de-javascript.md`) : ils demandent une saisie pas plus longue que dans le tableur, et l'ADR-0001 en fait un motif de réexamen. Piste : mettre à jour ces passages avec `/adr`. Source : check saisir-journee, 2026-12-27.
- **Le MCC classe toute valeur déjà présente parmi les rejets de l'import** (`docs/datamodel/mcc.md`) : la spec de l'import ne liste que les valeurs différentes, et applique la même règle aux commentaires. Piste : préciser « compte rendu de reprise » avec `/datamodel mcc`. Source : spec importer-historique, 2026-12-27.
- **Une mesure renommée dans Vidimost serait recréée par un nouvel import** (`vidimost/importer.py`) : l'import reconnaît une mesure à son groupe et à son nom. Piste : en tenir compte dans la spec « Modifier et ordonner ses mesures ». Source : implement importer-historique, 2026-12-27.
- **Une erreur de formule n'est reconnue que dans un fichier écrit par LibreOffice** (`vidimost/spreadsheet.py`) : avec un autre logiciel, un commentaire `#VALUE!` pourrait être importé comme un texte. Piste : reconnaître aussi ces textes si un autre logiciel est utilisé. Source : implement importer-historique, 2026-12-27.
