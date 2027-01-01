# PRD : Vidimost

Statut : validé · Mis à jour le 2027-01-01

## Résumé

Une personne qui suit chaque jour de nombreuses données sur elle-même le fait aujourd'hui dans un tableur, où elle doit créer à la main chaque semaine, chaque mois et chaque année. Vidimost conserve ces données quotidiennes, calcule seul les résumés par période et montre leur évolution. Il servira ensuite à chercher des corrélations, puis à faire des prédictions simples.

## Problème

Les données sont saisies une fois par jour, à raison d'une ligne par jour et d'une colonne par donnée. Le tableur actuel en compte une cinquantaine.

Des feuilles de résumé donnent la moyenne, le maximum et le minimum par semaine, par mois et par année. Chaque nouvelle période demande d'écrire des formules qui désignent les bonnes lignes, par exemple :

- moyenne simple : `=round(average(jours!AT1081:AT1111); 1)`
- moyenne pondérée par une autre colonne : `=round(SUMPRODUCT(jours!AU1081:AU1111;jours!AV1081:AV1111)/sum(jours!AV1081:AV1111);1)`

Ce travail est répétitif et source d'erreurs que rien ne signale. L'analyse du tableur actuel, qui couvre environ trois ans, le montre pour les semaines :

- 22 plages de cellules sur 7 601 ne correspondent pas à la bonne période ;
- pendant 3 semaines, une moyenne et un minimum ont été intervertis ;
- 16 résultats affichés sur 6 665 vérifiés sont donc faux ;
- 3 valeurs mal tapées (un point-virgule au lieu de la virgule) sont prises pour du texte et ignorées dans les moyennes.

La saisie elle-même n'est pas le problème à résoudre, à une exception près : la météo est déjà publiée par des services en ligne, et la recopier jour par jour n'apporte rien.

## Utilisateurs

Une personne seule, qui pratique le suivi de soi (*quantified self*), saisit ses données chaque jour et les consulte pour comprendre leur évolution. Elle choisit ce qu'elle suit : sommeil, météo, activité physique, scores de jeu, ou toute autre donnée quotidienne. Rien dans le produit ne doit dépendre d'une personne ou d'une liste de données particulière.

## Objectifs et mesures

| Objectif | Mesure | Cible |
|---|---|---|
| Ne plus créer les périodes à la main | Actions manuelles pour obtenir le résumé d'une nouvelle semaine, d'un nouveau mois ou d'une nouvelle année | 0 |
| Pouvoir se fier aux résumés | Écarts inexpliqués avec le tableur sur une même période | 0 |
| Suivre n'importe quelle donnée | Modifications du code pour ajouter une donnée à suivre | 0 |
| Voir l'évolution | Données numériques dont l'évolution est consultable dans le temps | toutes |
| Ne plus recopier la météo | Valeurs de météo recopiées à la main pour les journées terminées | 0 |

## Périmètre

### Dans la première version

- Choix des données suivies
- Saisie et correction d'une journée
- Résumés automatiques par semaine, par mois et par année
- Visualisation de l'évolution
- Commentaires positifs et négatifs sur une journée, réunis dans les résumés
- Reprise de l'historique du tableur
- Import de la météo depuis un fichier
- Couleurs des valeurs hautes et basses dans les tableaux

### Plus tard

1. Recherche de corrélations entre les données
2. Prédictions simples

Ces deux étapes auront leur propre PRD. Elles supposent un historique fiable, que la première version doit fournir.

### Hors périmètre

- **Plusieurs utilisateurs** : le produit s'adresse à une personne seule.
- **Onglets d'archives du tableur** : plus anciens et organisés autrement, ils ne sont pas repris. Seul l'onglet quotidien actuel l'est.

## Exigences

### EX-01 : Choisir les données suivies (indispensable)

En tant que personne qui suit ses données, je veux définir moi-même ce que je suis afin d'adapter l'outil à mes besoins, qui changent avec le temps.

Critères d'acceptation :

- Je peux ajouter une donnée à tout moment, avec son nom, son type et son groupe (« météo », « sport »…), sans modifier le code.
- Une donnée est de type nombre ou texte.
- Je peux donner une unité à une donnée de type nombre. Elle s'affiche à la saisie et dans les graphiques.
- Pour chaque donnée de type nombre, je choisis les résumés à calculer parmi moyenne, minimum, maximum, moyenne pondérée (EX-05) et progression (EX-08), ainsi que le nombre de décimales affichées.
- Je peux modifier une donnée (nom, unité, groupe, ordre, décimales, résumés) ou cesser de la suivre, sans perdre les valeurs déjà saisies.
- Le type d'une donnée ne peut plus changer une fois qu'elle a des valeurs. Pour en changer, je supprime la donnée et je la recrée.
- Je peux supprimer une donnée. Ses valeurs sont effacées avec elle, après une confirmation qui indique combien le seront.
- Je peux créer, renommer et ordonner les groupes, et supprimer un groupe vide.
- Le formulaire de saisie suit l'ordre choisi pour les groupes et les données.
- Une donnée ajoutée après coup apparaît comme non renseignée pour les jours passés, et non comme valant zéro. Je peux ensuite la renseigner pour ces jours (EX-03).

### EX-02 : Saisir une journée (indispensable)

En tant que personne qui suit ses données, je veux enregistrer les valeurs d'une journée afin de constituer mon historique.

Critères d'acceptation :

- Je peux saisir toutes les données suivies d'une journée.
- Je peux aussi noter des commentaires libres dans deux listes, l'une pour le positif et l'autre pour le négatif. Chaque liste est facultative et peut en contenir plusieurs.
- Je peux enregistrer une journée incomplète et la compléter plus tard.
- Une journée future est refusée.
- Une valeur absente reste distincte de zéro.
- Une valeur incompatible avec le type de la donnée est refusée, avec un message qui dit laquelle : `12;5` n'est pas accepté comme nombre.

### EX-03 : Corriger une journée passée (indispensable)

En tant que personne qui suit ses données, je veux modifier une journée passée afin de réparer un oubli ou une erreur.

Critères d'acceptation :

- Je peux ouvrir et modifier n'importe quelle journée passée.
- Après une correction, les résumés de la semaine, du mois et de l'année concernés sont justes sans autre action de ma part.

### EX-04 : Obtenir les résumés sans les créer (indispensable)

En tant que personne qui suit ses données, je veux que les résumés par semaine, par mois et par année se construisent seuls afin de ne plus écrire de formules.

Critères d'acceptation :

- Dès qu'une journée est saisie, sa semaine, son mois et son année ont un résumé.
- Le résumé donne, pour chaque donnée, les résultats choisis dans EX-01, avec le nombre de décimales choisi.
- Les jours sans valeur sont ignorés dans le calcul.
- Une donnée de type texte n'a pas de résumé calculé.
- Les semaines suivent la norme ISO 8601 : elles vont du lundi au dimanche et appartiennent à l'année de leur jeudi. Du 30 décembre 2024 au 5 janvier 2025, c'est la semaine 1 de 2025.
- Une période en cours est signalée comme incomplète.

### EX-05 : Calculer une moyenne pondérée (indispensable)

En tant que personne qui suit ses données, je veux pondérer la moyenne d'une donnée par une autre afin d'obtenir un résultat juste quand les jours n'ont pas le même poids, par exemple un score moyen selon le nombre d'essais.

Critères d'acceptation :

- Je peux désigner, pour une donnée, celle qui sert de poids.
- Avec une moyenne de 10 sur 1 essai un jour et de 20 sur 3 essais le lendemain, le résumé affiche 17,5.
- Si la somme des poids est nulle, le résumé indique qu'il n'y a pas de résultat, sans erreur.

### EX-06 : Voir l'évolution (indispensable)

En tant que personne qui suit ses données, je veux visualiser une donnée dans le temps afin de repérer une tendance ou un changement.

Critères d'acceptation :

- Je peux afficher l'évolution de toute donnée numérique, par jour, semaine, mois ou année.
- Je peux choisir la période affichée.
- Une absence de valeur se voit comme une absence, et non comme un zéro.

### EX-07 : Reprendre l'historique du tableur (important)

En tant que personne qui suit déjà ses données, je veux importer mes journées passées afin de garder mon historique et de quitter le tableur.

Critères d'acceptation :

- Toutes les journées de l'onglet quotidien du tableur sont présentes après l'import, avec leurs valeurs et leurs commentaires.
- Un tiret (`-`) ou une case vide est repris comme une absence de valeur.
- Dans le commentaire d'une journée, les éléments séparés par des virgules ou des retours à la ligne deviennent des commentaires distincts. Le tableur ne dit pas s'ils sont positifs ou négatifs : ils sont placés dans la liste positive, et je peux ensuite les changer de liste.
- Retiré le 2026-12-31 : reprendre les commentaires de semaine et de mois. Une période n'a plus de commentaire propre (EX-09).
- Les valeurs qui n'ont pas pu être reprises sont listées, avec leur date et leur raison.
- Sur une année complète, les résumés de Vidimost et ceux du tableur sont identiques, ou l'écart est expliqué, par exemple par une erreur de plage du tableur.

### EX-08 : Mesurer une progression (indispensable)

En tant que personne qui suit ses données, je veux connaître le gain ou la perte d'une donnée sur une période afin de suivre un niveau, comme un classement, pour lequel une moyenne dit peu de chose.

Critères d'acceptation :

- Je peux choisir la progression comme résumé d'une donnée de type nombre.
- La progression est la dernière valeur de la période moins la dernière valeur connue avant son début : de 1 200 à 1 230, le résumé affiche +30.
- Sans valeur antérieure ou sans valeur dans la période, le résumé indique qu'il n'y a pas de résultat.

### EX-09 : Commenter une période (retirée)

Retirée le 2026-12-31 : un commentaire ne s'écrit plus que sur une journée (EX-02), et les périodes réunissent ceux de leurs journées (EX-11). Cette exigence permettait d'écrire, de modifier et d'effacer un commentaire sur une semaine, un mois ou une année, et de le voir avec son résumé. Les commentaires de période déjà enregistrés étaient des essais : ils ne sont pas conservés.

### EX-10 : Colorer les valeurs hautes et basses (important)

En tant que personne qui suit ses données, je veux que les cases des tableaux se colorent selon leur valeur afin de repérer d'un coup d'œil les périodes hautes et basses.

Le tableur actuel le fait déjà. Ses quatre onglets en usage ont 179 règles, toutes des dégradés, dont 159 à trois couleurs.

Critères d'acceptation :

- Pour chaque donnée de type nombre, je peux choisir une couleur pour les valeurs basses et une autre pour les valeurs hautes, ou n'en choisir aucune. Selon la donnée, une valeur haute peut ainsi être une bonne ou une mauvaise nouvelle.
- Les couleurs d'une donnée sont les mêmes par jour, semaine, mois et année.
- Le milieu est blanc, ou d'une troisième couleur que je choisis, par exemple quand la bonne valeur est au centre.
- La couleur est pâle près du milieu et plus marquée aux extrêmes. Le nombre reste lisible dans tous les cas.
- Les extrêmes et le milieu suivent les valeurs de la donnée sans réglage de ma part. Je peux aussi les fixer par des nombres.
- Une donnée a une seule échelle : un même nombre a la même couleur par jour, semaine, mois ou année, et pour tous ses résumés sauf la progression.
- La progression garde les couleurs de la donnée, mais elle a sa propre échelle, commune aux semaines, aux mois et aux années. Cette échelle suit toujours les progressions, même si celle de la donnée est fixée par des nombres.
- Une absence de valeur n'est pas colorée, et se distingue de zéro.
- Retiré le 2026-12-28 : reprendre les règles de couleur du tableur. Les couleurs ont été choisies dans Vidimost avant que cette reprise existe, donc elle n'apporterait plus rien.

### EX-11 : Retrouver les commentaires des journées dans les résumés (important)

En tant que personne qui suit ses données, je veux retrouver dans les résumés les commentaires positifs et négatifs des journées afin de comprendre les résultats d'une période sans surcharger le tableau.

Critères d'acceptation :

- Chaque semaine, mois et année réunit les commentaires de toutes ses journées, sans action de ma part. Les positifs et les négatifs restent séparés.
- Les commentaires sont masqués à l'ouverture du tableau. Un clic sur une période affiche les siens sous sa ligne.
- Chaque commentaire porte la date de sa journée, qui mène à cette journée.
- Dans le tableau des valeurs jour par jour, un clic affiche de la même façon les commentaires d'une journée.
- Une période ou une journée sans commentaire n'a rien à afficher.

### EX-12 : Importer la météo depuis un fichier (important)

En tant que personne qui suit ses données, je veux importer la météo de mes journées depuis un fichier Open-Meteo afin de ne plus recopier ces valeurs à la main.

Critères d'acceptation :

- Je choisis la donnée qui reçoit chaque colonne du fichier, ou de ne pas l'importer. Aucun nom de donnée n'est imposé.
- Mes choix sont retenus d'un import à l'autre, même si je renomme une donnée.
- Les valeurs sont enregistrées dans l'unité et la notation de mon historique : la durée de soleil, donnée en secondes, est enregistrée en heures.
- Une journée en cours ou future n'est pas importée, car ses valeurs sont des prévisions.
- Une valeur déjà enregistrée n'est jamais remplacée. Je peux donc importer plusieurs fois le même fichier.
- Une case vide est reprise comme une absence de valeur, et non comme un zéro.
- Les valeurs qui n'ont pas pu être reprises sont listées, avec leur date et leur raison.

## Contraintes

- **Appareil** : la saisie se fait sur un ordinateur.
- **Hébergement** : le produit et ses données restent sur la machine de l'utilisateur pour l'instant.
- **Données personnelles** : une partie des données peut concerner la santé. Elles ne doivent être accessibles qu'à leur propriétaire.
- **Dépôt public** : aucune donnée réelle, ni aucune liste personnelle de données suivies, ne doit figurer dans le dépôt. Les exemples et les tests utilisent des données fictives.

## Risques

- **Des résumés différents du tableur** : le tableur contient des erreurs, donc un écart ne vient pas forcément de Vidimost. À vérifier en comparant une année complète et en examinant chaque écart.
- **Des corrélations trompeuses, plus tard** : avec une cinquantaine de données, plus de mille paires sont possibles, et certaines sembleront liées par hasard. Le PRD des corrélations devra en tenir compte.

## Questions ouvertes

1. La météo doit-elle être récupérée un jour sans passer par un fichier (EX-12), et d'autres données automatiquement ? Ne bloque pas la première version.
