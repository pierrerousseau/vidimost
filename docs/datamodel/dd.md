# Dictionnaire de données

Statut : validé · Mis à jour le 2027-01-01

S'appuie sur le [PRD](../prd/produit.md), sur la structure du tableur actuel et sur la spec [Importer la météo depuis un fichier Open-Meteo](../specs/importer-open-meteo.md). Les exemples sont fictifs.

**Vocabulaire.** Une « mesure » est ce que le PRD appelle une donnée suivie : le sommeil, le nombre de pas, un score. Les colonnes du tableur ne figurent donc pas ici : chacune deviendra une mesure, que l'utilisateur crée et modifie lui-même (EX-01).

## Données élémentaires

| Mnémonique | Description | Type | Format | Divers | Exemple |
|---|---|---|---|---|---|
| catégorie-commentaire | liste dans laquelle le commentaire est noté | texte | - | « positif » ou « négatif », modifiable | négatif |
| colonne-météo | colonne d'un fichier Open-Meteo que l'import sait reprendre | texte | - | « code de temps », « durée de soleil », « température moyenne », « température maximale », « température minimale », « précipitations » ou « durée de précipitations » ; unique | durée de soleil |
| couleur-basse | teinte des valeurs basses d'une mesure dans les tableaux | texte | - | « rouge », « orange », « jaune », « vert », « bleu » ou « gris » ; facultatif, seulement pour un nombre ; son absence est présentée comme « blanc » | rouge |
| couleur-haute | teinte des valeurs hautes d'une mesure dans les tableaux | texte | - | mêmes choix que couleur-basse ; facultatif, seulement pour un nombre | vert |
| couleur-milieu | teinte des valeurs du milieu d'une mesure dans les tableaux | texte | - | mêmes choix que couleur-basse ; facultatif, seulement pour un nombre | vert |
| date-journée | jour auquel se rapportent les valeurs | date | AAAA-MM-JJ | unique | 2026-03-14 |
| id-groupe | identifiant d'un groupe de mesures | entier | - | séquentiel, unique | 4 |
| id-mesure | identifiant d'une mesure | entier | - | séquentiel, unique | 12 |
| mesure-suivie | la mesure est proposée à la saisie | booléen | - | « faux » quand on cesse de la suivre, sans effacer ses valeurs | vrai |
| nom-groupe | nom d'un groupe de mesures | texte | 50 car. max | unique, modifiable | sport |
| nom-mesure | nom d'une mesure | texte | 50 car. max | unique dans son groupe, modifiable | pas |
| nombre-décimales | décimales affichées dans les résumés | entier | - | de 0 à 10, seulement pour un nombre | 1 |
| ordre-commentaire | place du commentaire dans sa liste, pour une journée | entier | - | positif, suit l'ordre de saisie | 2 |
| ordre-groupe | place du groupe dans le formulaire de saisie | entier | - | positif, modifiable | 2 |
| ordre-mesure | place de la mesure dans son groupe | entier | - | positif, modifiable | 3 |
| seuil-bas | nombre à partir duquel, en descendant, la couleur-basse est la plus marquée | décimal | - | facultatif, seulement pour un nombre, peut être négatif, 15 chiffres au plus ; inférieur aux deux autres seuils | 4 |
| seuil-haut | nombre à partir duquel, en montant, la couleur-haute est la plus marquée | décimal | - | facultatif, seulement pour un nombre, peut être négatif, 15 chiffres au plus ; supérieur aux deux autres seuils | 9 |
| seuil-milieu | nombre qui sert de milieu entre les valeurs basses et hautes | décimal | - | facultatif, seulement pour un nombre, peut être négatif, 15 chiffres au plus ; entre les deux autres seuils | 7.5 |
| texte-commentaire | commentaire libre sur une journée | texte | - | une seule ligne, unique dans sa liste pour une même journée, donnée personnelle | jour de marche |
| type-mesure | nature des valeurs de la mesure | texte | - | « nombre » ou « texte », figé dès qu'une valeur existe | nombre |
| type-résumé | résumé à calculer pour une mesure | texte | - | « moyenne », « minimum », « maximum », « moyenne pondérée » ou « progression » ; plusieurs possibles par mesure, aucun pour un texte | moyenne |
| unité-mesure | unité affichée à la saisie et dans les graphiques | texte | 10 car. max | facultatif, seulement pour un nombre | km |
| valeur-nombre | valeur d'une mesure de type nombre pour une journée | décimal | - | facultatif, peut être négatif, 15 chiffres au plus, donnée personnelle | 7.5 |
| valeur-texte | valeur d'une mesure de type texte pour une journée | texte | - | facultatif, donnée personnelle | Lyon |

Une valeur absente n'est pas enregistrée. Elle reste ainsi distincte de zéro (EX-02). De même, une journée sans commentaire n'en a aucun d'enregistré, et non un texte vide.

## Données calculées ou composées (non stockées)

Les résumés sont recalculés à partir des valeurs quotidiennes. Une correction (EX-03) ou un changement de réglage s'applique donc aussi aux périodes passées. Seules les journées qui ont une valeur comptent, et l'arrondi à `nombre-décimales` ne se fait qu'à l'affichage.

| Mnémonique | Description | Formule ou composition |
|---|---|---|
| année-semaine | année ISO 8601 de la semaine | année du jeudi de la semaine |
| commentaires-période | commentaires d'une période, les positifs et les négatifs séparés (EX-11) | texte-commentaire, catégorie-commentaire et date-journée de toutes les journées, de début-période à fin-période |
| début-période | premier jour de la période | déduit de type-période et d'une date-journée : le lundi pour une semaine, le 1er pour un mois, le 1er janvier pour une année |
| échelle-mesure | valeur basse, milieu et valeur haute qui servent à colorer les valeurs, moyennes, minimums et maximums d'une mesure, quelle que soit la période | seuil-bas, seuil-milieu et seuil-haut ; à défaut, la plus petite, la médiane et la plus grande des valeur-nombre de la mesure. Si cette médiane n'est pas entre les deux extrêmes, le milieu est leur moyenne |
| échelle-progression | valeur basse, milieu et valeur haute qui servent à colorer les progressions d'une mesure | la plus petite et la plus grande progression-période, tous les type-période confondus, avec zéro pour milieu ; les seuils ne s'y appliquent pas |
| fin-période | dernier jour de la période | déduit de type-période et de début-période |
| libellé-période | nom affiché de la période | 2026-S11, 2026-03 ou 2026 |
| maximum-période | plus grande valeur | maximum des valeur-nombre |
| minimum-période | plus petite valeur | minimum des valeur-nombre |
| moyenne-période | moyenne d'une mesure sur la période | somme des valeur-nombre ÷ nombre de valeurs |
| moyenne-pondérée-période | moyenne d'une mesure, pondérée par une autre | somme des (valeur × poids) ÷ somme des poids, sur les journées où les deux sont présentes ; aucun résultat si la somme des poids est nulle |
| nombre-valeurs | nombre de valeurs d'une mesure, qu'effacerait sa suppression (EX-01) | nombre de valeurs enregistrées pour la mesure |
| nuance-case | teinte et intensité d'une case de tableau | déduites de la valeur affichée, de l'échelle et des couleurs de la mesure ; aucune sans valeur ou sans couleur choisie |
| numéro-semaine | numéro ISO 8601 de la semaine | déduit de début-période |
| période-incomplète | la période est encore en cours | fin-période est aujourd'hui ou plus tard |
| progression-période | gain ou perte sur la période | dernière valeur de la période − dernière valeur connue avant début-période ; aucun résultat si l'une manque |
| rejet-import | élément du tableur (EX-07) ou d'un fichier Open-Meteo non repris | date, colonne, contenu et raison ; pour une valeur d'Open-Meteo déjà différente dans Vidimost, le contenu est donné après conversion ; affiché à la fin de l'import, non conservé |
| type-période | sorte de période | « semaine », « mois » ou « année » : choix fait à l'affichage, non conservé |

La mesure qui sert de poids (EX-05) n'est pas une donnée de plus : c'est un lien entre deux mesures, à traiter dans le MCD. De même, la mesure qui reçoit une colonne-météo est un lien entre les deux.

## Choix à noter

- **Commentaires** : une journée peut en avoir plusieurs, chacun avec sa catégorie (EX-02). Le commentaire d'une journée du tableur est découpé à ses virgules et à ses retours à la ligne, et chaque élément devient un texte-commentaire « positif » (EX-07). Une virgule saisie dans Vidimost fait en revanche partie du texte.
- **colonne-météo** : contrairement à celles du tableur, les colonnes d'Open-Meteo ne deviennent pas des mesures. Leur liste est fixe, et l'utilisateur choisit la mesure existante qui reçoit chacune. Ce choix est conservé, pour ne pas être refait à chaque fichier.
- **Valeurs d'Open-Meteo** : seul le résultat de la conversion est conservé, comme valeur-nombre : des heures au dixième pour la durée de soleil, et 10, 20 ou 30 pour les codes de temps 1, 2 ou 3. Les secondes et le code d'origine ne le sont pas, ni le lieu du fichier.
- **Période** : elle n'a plus de commentaire propre (EX-09, retirée). Son type et son début ne sont donc plus des données à conserver : ils se déduisent des dates et de l'affichage choisi.
- **id-mesure** : le nom ne suffit pas à désigner une mesure, car il peut changer (EX-01) et exister dans deux groupes. C'est le cas de cinq noms de colonnes du tableur, comme « score ».
- **id-groupe** : le nom d'un groupe est unique mais modifiable, il ne peut donc pas servir d'identifiant.
- **type-mesure** : il ne change plus une fois des valeurs saisies, car elles deviendraient incohérentes. Pour en changer, on supprime la mesure, avec ses valeurs, et on la recrée (EX-01).
- **Couleurs et seuils** : ils sont propres à la mesure, et non à une période ou à un résumé, car un même nombre doit avoir la même couleur partout (EX-10). Chaque couleur et chaque seuil peut être choisi seul. La progression suit la même règle : une seule échelle pour les semaines, les mois et les années, à part de celle des valeurs.
- **Blanc** : ce n'est pas une couleur de plus, mais l'absence de couleur. L'enregistrer donnerait deux façons de dire la même chose.
- **Milieu fixé ou coloré** : sur les 179 règles des quatre onglets en usage du tableur, 83 fixent le milieu par un nombre, presque jamais à égale distance des extrêmes, et une trentaine le colorent, par exemple quand la bonne valeur est au milieu.
- **Suppression d'une mesure qui sert de poids** : elle est refusée tant qu'une autre mesure l'utilise, sinon la moyenne pondérée de celle-ci n'aurait plus de sens.
