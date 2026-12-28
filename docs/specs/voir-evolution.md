# Spec : Voir l'évolution d'une mesure

- **Statut :** Implémentée
- **Issue :** à créer
- **Mis à jour le :** 2026-12-28
- **Références :** `EX-06`, `EX-01` (unité dans les graphiques) ([PRD](../prd/produit.md)), [ADR-0008](../adr/0008-dessiner-les-graphiques-en-svg-cote-serveur.md), [dictionnaire de données](../datamodel/dd.md)
- **Dépend de :** [Consulter les résumés par semaine, mois et année](consulter-resumes.md), [Passer d'une page à l'autre avec un menu commun](menu-commun.md)

## User story

En tant que personne qui suit ses données, je veux visualiser une mesure dans le temps, afin de repérer une tendance ou un changement.

## Contexte

Vidimost montre les résumés dans un tableau, où une tendance se lit mal sur des dizaines de lignes. C'est la dernière exigence indispensable du PRD qui n'a encore aucune réponse.

## Comportement attendu

1. Une page « Évolution », accessible depuis le menu entre « Résumés » et « Mesures », affiche la courbe d'une seule mesure. La liste propose toutes les mesures de type nombre, rangées par groupe, y compris celles qui ne sont plus suivies.
2. Je choisis d'afficher la mesure par jour, semaine, mois ou année. Par jour, la courbe montre les valeurs saisies. Sinon, elle montre un résumé, à choisir entre moyenne, minimum, maximum et progression, plus la moyenne pondérée si la mesure a un poids. Le résumé proposé d'abord est le premier choisi pour la mesure, ou la moyenne si aucun ne l'est.
3. Je choisis la période affichée par sa date de début et sa date de fin, ou par un raccourci qui finit aujourd'hui : « 3 mois », « 1 an » ou « Tout ». Changer un choix garde les autres.
4. La page s'ouvre sur la première mesure, par mois, sur un an.
5. L'axe horizontal respecte l'écart entre les dates. L'axe vertical indique l'unité et s'adapte aux valeurs affichées, sans partir forcément de zéro.
6. Au survol d'un point, ou avec les flèches gauche et droite quand le graphique est actif, la page affiche sa date ou le nom de sa période, et sa valeur exacte. Une valeur quotidienne s'affiche telle que saisie, et un résumé comme dans le tableau des résumés.

### Cas limites et erreurs

- Si un jour ou une période n'a pas de résultat, alors la courbe s'interrompt. Une valeur isolée entre deux absences reste visible, sous la forme d'un point.
- Si une semaine, un mois ou une année n'est que partiellement dans la période choisie, alors son point est affiché, avec le résumé de la période entière.
- Si une semaine, un mois ou une année n'est pas terminé, alors son point a une autre forme, et la mention « incomplète » accompagne sa valeur.
- Si toutes les valeurs affichées sont égales, ou s'il n'y en a qu'une, alors le graphique reste lisible.
- Si le résumé choisi n'existe pas pour la mesure, alors son résumé proposé d'abord le remplace.
- Si la mesure n'a aucun résultat dans la période choisie, alors un message le dit à la place du graphique.
- Si une date est invalide, ou si le début est après la fin, alors un message l'explique et les choix restent affichés.
- Si aucune mesure de type nombre n'existe, alors la page invite à en créer une.

## Hors périmètre

- Superposer plusieurs mesures ou résumés, et chercher des corrélations : autre PRD.
- Zoomer ou se déplacer à la souris, exporter ou imprimer le graphique (ADR-0008).
- Afficher les commentaires d'une journée ou d'une période sur la courbe.

## Critères d'acceptation

- [x] **CA-1 :** Quand j'ouvre la liste des mesures, alors elle contient toutes les mesures de type nombre, suivies ou non, avec leur groupe, et aucune mesure de type texte.
- [x] **CA-2 :** Quand j'affiche une mesure par jour, alors chaque valeur saisie dans la période choisie a un point, à sa date.
- [x] **CA-3 :** Quand j'affiche une mesure par semaine, mois ou année, alors chaque point a la même valeur que dans le tableau des résumés, même si ce résumé n'est pas choisi pour la mesure.
- [x] **CA-4 :** Quand la mesure a un poids, alors la moyenne pondérée est proposée ; sinon, elle ne l'est pas.
- [x] **CA-5 :** Quand j'utilise un raccourci ou deux dates libres, alors seuls les jours et les périodes concernés sont affichés, et la mesure choisie ne change pas.
- [x] **CA-6 :** Quand une mesure vaut 1, rien, puis 4 sur trois jours, alors aucun trait ne relie 1 et 4, les deux points sont visibles, et rien n'est affiché à zéro.
- [x] **CA-7 :** Quand une mesure varie entre 1 200 et 1 230, alors cette variation occupe l'essentiel de la hauteur du graphique, et l'unité est affichée.
- [x] **CA-8 :** Quand je survole un point ou que je l'atteins au clavier, alors sa date ou sa période et sa valeur exacte s'affichent, et un lecteur d'écran peut les lire.
- [x] **CA-9 :** Quand une période est incomplète, alors son point se distingue des autres sans la couleur, et la mention « incomplète » accompagne sa valeur.
- [x] **CA-10 :** Quand une date est invalide, que le début est après la fin, qu'il n'y a aucun résultat ou aucune mesure de type nombre, alors la page affiche le message prévu, sans erreur.
- [x] **CA-11 :** Quand la base contient trois ans de journées et 50 mesures, alors tout graphique s'affiche en moins de 2 secondes sur la machine du développeur.

## Repères techniques

Aucune donnée à ajouter. Le menu passe de quatre à cinq entrées, ce qui complète la spec [menu-commun](menu-commun.md). Le survol, le clavier et le rendu s'essaient à la main dans un navigateur.
