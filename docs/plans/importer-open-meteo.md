# Plan : Importer la météo depuis un fichier Open-Meteo

- **Origine :** [Importer la météo depuis un fichier Open-Meteo](../specs/importer-open-meteo.md)
- **Statut :** Terminé
- **Mis à jour le :** 2027-01-01

## Approche

L'import suit les mêmes temps que celui du tableur : lire et interpréter le fichier avec des fonctions pures, puis tout enregistrer dans une seule transaction. Il en reprend la comparaison avec les valeurs déjà enregistrées, le contrôle des nombres et la liste de ce qui n'est pas repris. Le fichier est lu avec le module `csv` de Python, sans dépendance nouvelle.

La migration n'arrive qu'à l'étape 3, car une base existante doit ensuite être mise à jour avec `update-database` pour que Vidimost démarre.

ADR appliqués : [0005](../adr/0005-ecrire-l-interface-en-html-avec-peu-de-javascript.md) (page construite côté serveur, sans JavaScript), [0006](../adr/0006-acceder-aux-donnees-en-sql-direct.md) (requêtes réunies, migration numérotée), [0007](../adr/0007-garder-les-donnees-dans-data.md) (essais hors de `data/`).

## Étapes

- [x] **1. Un fichier quotidien d'Open-Meteo est reconnu, et ses colonnes sont identifiées**
  - Modifications : un nouveau module dans `vidimost/`, un outil de test qui fabrique un fichier fictif, tests associés
  - Vérification : tests : les 7 colonnes dans n'importe quel ordre, colonne inconnue ou absente, autre unité, fichier vide, d'un autre format, heure par heure ou de plusieurs lieux
  - Critères : `CA-9` (colonnes), `CA-10` (fichier et unité)
- [x] **2. Les valeurs sont converties, et ce qui ne peut pas être repris est listé**
  - Modifications : le même module, tests associés
  - Vérification : tests : durées de soleil et codes de temps de la spec, arrondi au dixième, zéro distinct d'une case vide, contenu et date illisibles, journée en cours et jours futurs listés une seule fois
  - Critères : `CA-2`, `CA-3`, `CA-7`, `CA-9` (cases)
- [x] **3. La base retient la mesure qui reçoit chaque colonne**
  - Modifications : migration `0006` (nouvelle), `docs/datamodel/schema.sql`, `docs/datamodel/mpd.md` (« Évolution à appliquer » retirée), `vidimost/repository.py` (lecture et remplacement des choix), tests associés
  - Vérification : tests : mêmes tables que `schema.sql`, base de la version 5 mise à jour sans perte, choix interdits refusés, échange de deux colonnes, mesure renommée, changée de groupe ou supprimée
  - Critères : `CA-4` (base), `CA-11`, `CA-12`
- [x] **4. La météo et les choix sont enregistrés ensemble ou pas du tout, sans rien remplacer**
  - Modifications : `vidimost/importer.py`, tests associés
  - Vérification : tests : journées créées ou complétées, autres valeurs et commentaires inchangés, second import sans effet, valeur différente gardée et listée, base et choix inchangés après une erreur
  - Critères : `CA-1`, `CA-5`, `CA-6`, `CA-8`, `CA-10` (erreur d'enregistrement)
- [x] **5. La page « Importer » reçoit le fichier et les choix, et rend compte du résultat**
  - Modifications : `vidimost/web.py`, `vidimost/forms.py` (lecture et contrôle des choix), `vidimost/templates/import.html`, tests associés
  - Vérification : tests : choix proposés de nouveau, nombres affichés, colonnes non importées, refus avec message et choix encore affichés, mesure qui n'existe plus, envoi d'un autre site, import du tableur inchangé ; essai au clavier dans un navigateur
  - Critères : `CA-4`, `CA-7`, `CA-9`, `CA-10`, `CA-12`
- [x] **6. Un vrai fichier est importé dans une copie jetable et le `README.md` est à jour**
  - Modifications : `README.md`
  - Vérification : essai réel sur un autre port et une copie de la base, sans toucher à `data/` : mise à jour de la base, comparaison de chaque valeur avec le fichier, second import
  - Critères : contrôle d'ensemble de `CA-1` à `CA-12`

## Décisions et écarts

- Traiter aussi la remarque de `docs/differe.md` sur le zéro devant la virgule, compté dans la limite de 15 chiffres ? Non : les valeurs d'Open-Meteo sont trop courtes pour être touchées.
- Cas que la spec ne cite pas, validés à la relecture des étapes : une ligne qui n'a pas une case par colonne est écartée en entier, car ses valeurs seraient décalées ; un fichier qui a deux fois une colonne à importer est refusé, comme celui qui n'a aucune date lisible ; un import vers une mesure supprimée entre-temps est refusé.
- Si la base refuse l'enregistrement, le message s'affiche sur une page à part, sans formulaire. Cela vaut aussi pour l'import du tableur.
