# Spec : Importer l'historique du tableur

- **Statut :** Contrôlée
- **Issue :** à créer
- **Mis à jour le :** 2026-12-31
- **Références :** `EX-07` ([PRD](../prd/produit.md)), [ADR-0003](../adr/0003-servir-l-interface-avec-flask.md), [ADR-0005](../adr/0005-ecrire-l-interface-en-html-avec-peu-de-javascript.md), [ADR-0006](../adr/0006-acceder-aux-donnees-en-sql-direct.md), [dictionnaire de données](../datamodel/dd.md), [MCC](../datamodel/mcc.md)
- **Dépend de :** [Créer ses groupes et ses mesures](creer-mesures.md)
- **Modifiée par :** [Commenter une journée en positif et en négatif](commenter-journee.md) : le commentaire d'une journée est découpé et placé dans « Positif » ; [Lire les commentaires des journées dans les résumés](lire-commentaires-resumes.md) : seul l'onglet `jours` est exigé et lu, donc `CA-5` et `CA-6` ne s'appliquent plus.

## User story

En tant que personne qui suit déjà ses données, je veux importer mes journées passées, afin de garder mon historique et de quitter le tableur.

## Contexte

Vidimost sait créer des mesures et enregistrer une journée, mais l'historique est encore dans un tableur : environ trois ans de journées et une cinquantaine de colonnes, trop pour une reprise à la main. Le tableur peut continuer à servir quelque temps, donc l'import doit pouvoir être refait.

## Comportement attendu

1. L'accueil a un lien vers la page « Importer », où je choisis un fichier `.ods` et lance l'import.
2. L'onglet `jours` donne les groupes (ligne 1, chaque nom valant jusqu'au suivant), les mesures (ligne 2), puis une journée par ligne, avec sa date en première colonne. La colonne `commentaire` contient le commentaire de la journée.
3. Les groupes et les mesures qui manquent sont créés, dans l'ordre du tableur et avec ses noms. Une mesure est de type nombre si sa colonne contient au moins un nombre, et de type texte sinon. Une colonne sans aucune valeur ne crée pas de mesure. Son nombre de décimales est le plus grand de la colonne, jusqu'à 10, et son unité reste vide. Une mesure qui a déjà ce nom dans ce groupe est réutilisée sans changer ses réglages.
4. Les commentaires des onglets `semaines` et `mois` sont rattachés à leur période. `2025//03` désigne, dans `mois`, mars 2025 et, dans `semaines`, la semaine qui commence le 3ᵉ lundi de 2025, et non la semaine ISO 3.
5. La page affiche ensuite le nombre de groupes, de mesures, de journées, de valeurs et de commentaires ajoutés, puis la liste de ce qui n'a pas été repris : date ou période, colonne, contenu d'origine et raison. Cette liste n'est pas conservée.

Une case vide ou un tiret (`-`) est une absence de valeur ou de commentaire. Une journée sans valeur ni commentaire n'est pas créée. Un nombre est repris tel qu'il est enregistré dans le tableur, sans l'arrondi de l'affichage.

### Cas limites et erreurs

Dans les cas suivants, l'élément est listé et le reste est importé :

- Si une valeur n'est pas un nombre alors que la mesure en attend un, comme `12;5`, ou si elle dépasse 15 chiffres.
- Si une case contient une erreur du tableur, comme `#VALUE!`.
- Si une valeur est dans une colonne sans nom, ou sur une ligne dont la date est absente, illisible ou future.
- Si un commentaire vise une période qui n'existe pas ou ne couvre aucune journée enregistrée.
- Si Vidimost a déjà une valeur ou un commentaire différent au même endroit : celui de Vidimost est gardé. S'ils sont identiques, rien n'est listé.

Une valeur effacée dans Vidimost revient au prochain import si le tableur l'a encore : rien ne la distingue d'une valeur jamais importée.

Dans les cas suivants, l'import est refusé avec un message qui nomme la cause, et rien n'est enregistré :

- Si aucun fichier n'est choisi, si le fichier n'est pas un `.ods` lisible, ou s'il manque l'un des trois onglets.
- Si la colonne `commentaire` manque dans l'un des trois onglets : tous ses commentaires seraient sinon perdus sans prévenir.
- Si une mesure existante n'a pas le type de sa colonne.
- Si un nom de groupe ou de mesure dépasse 50 caractères, si une mesure n'a pas de groupe, ou si deux colonnes d'un groupe ont le même nom.
- Si une erreur survient pendant l'enregistrement, ou si la demande vient d'un autre site.

## Hors périmètre

- Un aperçu avant l'enregistrement : `VIDIMOST_DB` permet un essai sur une autre base.
- Les autres onglets du tableur, et tout autre format de fichier.
- Renommer une mesure ou lui donner une unité, choisir ses résumés, et comparer les résumés à ceux du tableur (`EX-07`) : specs suivantes de l'[index](README.md).

## Critères d'acceptation

- [x] **CA-1 :** Quand j'importe le tableur dans une base vide, alors chaque journée qui y a une valeur ou un commentaire est dans Vidimost, avec les mêmes valeurs et le même commentaire, sauf ce qui est listé.
- [x] **CA-2 :** Quand un groupe ou une mesure manque, alors il est créé dans l'ordre du tableur, avec le type et les décimales déduits de sa colonne.
- [x] **CA-3 :** Quand une mesure du même groupe et du même nom existe déjà, alors elle reçoit les valeurs et garde ses réglages.
- [x] **CA-4 :** Quand une case est vide ou contient `-`, alors la mesure n'a pas de valeur ce jour-là ; quand elle contient `0`, alors la valeur est zéro.
- [x] **CA-5 :** Quand j'importe les commentaires des semaines `2024//53` et `2025//01`, alors ils sont rattachés aux semaines du 30 décembre 2024 et du 6 janvier 2025.
- [x] **CA-6 :** Quand j'importe le commentaire du mois `2025//03`, alors il est rattaché à mars 2025.
- [x] **CA-7 :** Quand un élément ne peut pas être repris pour l'une des raisons ci-dessus, alors il est listé avec sa date ou sa période, sa colonne, son contenu et la raison, et le reste est importé.
- [x] **CA-8 :** Quand j'importe deux fois le même fichier, alors le second import n'ajoute rien et ne liste aucune valeur déjà reprise.
- [x] **CA-9 :** Quand une valeur ou un commentaire diffère de celui de Vidimost, alors celui de Vidimost est gardé et celui du tableur est listé.
- [x] **CA-10 :** Quand l'import est refusé pour l'une des raisons ci-dessus, alors un message nomme la cause et la base est inchangée.
- [x] **CA-11 :** Quand l'import est fini, alors les nombres affichés correspondent à ce qui a été ajouté, et Vidimost n'a gardé aucune copie du fichier.

## Repères techniques

- Un `.ods` est une archive ZIP qui contient du XML. Ses onglets déclarent plus d'un million de lignes, presque toutes vides et répétées.
- Tout s'enregistre dans une seule transaction, avec les tables existantes.
- Les tests utilisent un tableur fictif : le vrai ne doit jamais être versionné.
