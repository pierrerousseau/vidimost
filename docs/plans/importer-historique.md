# Plan : Importer l'historique du tableur

- **Origine :** [Importer l'historique du tableur](../specs/importer-historique.md)
- **Statut :** Terminé
- **Mis à jour le :** 2026-12-27

## Approche

L'import suit trois temps séparés : lire le fichier, interpréter son contenu avec des fonctions pures, puis tout enregistrer dans une seule transaction. Le fichier est lu avec la bibliothèque standard, sans dépendance nouvelle. Les requêtes restent dans `vidimost/repository.py` ([ADR-0006](../adr/0006-acceder-aux-donnees-en-sql-direct.md)) et la page est construite côté serveur, sans JavaScript ([ADR-0005](../adr/0005-ecrire-l-interface-en-html-avec-peu-de-javascript.md)). Aucune migration.

## Étapes

- [x] **1. Le contenu d'un fichier `.ods` est lu onglet par onglet**
  - Modifications : un nouveau module de lecture dans `vidimost/`, un outil de test qui fabrique un tableur fictif, tests associés
  - Vérification : tests : nombre exact et non son affichage, texte sur plusieurs lignes, erreur de formule, cases fusionnées ou répétées, million de lignes vides, onglet manquant, fichier illisible ou d'un autre format
  - Critères : préparation de `CA-1` et de `CA-10`
- [x] **2. L'onglet `jours` donne les mesures, les valeurs et ce qui n'est pas repris**
  - Modifications : un nouveau module d'interprétation dans `vidimost/`, tests associés
  - Vérification : tests des groupes, du type et des décimales déduits, de l'absence distincte de zéro, de chaque raison de lister une valeur et de chaque en-tête refusé
  - Critères : `CA-2`, `CA-4`, `CA-7` (journées), `CA-10` (en-têtes)
- [x] **3. Les commentaires des onglets `semaines` et `mois` trouvent leur période**
  - Modifications : le module d'interprétation, tests associés
  - Vérification : tests : `2024//53`, `2025//01`, mois, année de 52 ou 53 lundis, période qui n'existe pas, commentaire absent
  - Critères : `CA-5`, `CA-6`, `CA-7` (périodes)
- [x] **4. L'historique est enregistré en entier ou pas du tout, sans rien remplacer**
  - Modifications : `vidimost/repository.py` (ajout de l'historique, et création d'un groupe ou d'une mesure utilisable dans une transaction plus large), tests associés
  - Vérification : tests SQL en mémoire : base vide, mesure réutilisée avec ses réglages, type incompatible, second import sans effet, valeur et commentaire différents gardés, période sans journée, base inchangée après une erreur
  - Critères : `CA-1`, `CA-3`, `CA-8`, `CA-9`, `CA-10` (type, erreur d'enregistrement)
- [x] **5. La page « Importer » reçoit le fichier et rend compte du résultat**
  - Modifications : `vidimost/web.py`, page « Importer », lien sur l'accueil, tests associés
  - Vérification : tests : import complet, nombres affichés, liste de ce qui n'est pas repris, HTML affiché tel quel, refus avec message et base inchangée, aucun fichier choisi, envoi d'un autre site
  - Critères : `CA-7`, `CA-8`, `CA-10`, `CA-11`
- [x] **6. Le vrai tableur est importé dans une base jetable et le `README.md` est à jour**
  - Modifications : `README.md`
  - Vérification : essai réel sur un autre port et avec une base jetable, sans toucher à `data/` : comparaison de chaque valeur et commentaire avec le tableur, second import, durée
  - Critères : contrôle d'ensemble de `CA-1` à `CA-11`

## Décisions et écarts

- Que faire si la colonne `commentaire` manque dans l'un des trois onglets ? : refuser l'import en nommant l'onglet, car une colonne mal nommée ferait sinon perdre tous ses commentaires sans prévenir. La spec est complétée.
