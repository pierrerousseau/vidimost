# Vidimost

Vidimost conserve des données relevées chaque jour (sommeil, météo, sport…), calcule leurs résumés par semaine, par mois et par année, et montre leur évolution. Il s'utilise dans le navigateur. Le programme et les données restent sur votre machine.

Vidimost permet de créer, de modifier, d'ordonner et de supprimer ses groupes et ses mesures, d'importer l'historique d'un tableur et la météo d'un fichier Open-Meteo, de saisir, de commenter et de corriger ses journées, de consulter leurs résumés et leurs commentaires, et de voir l'évolution d'une mesure. Les [specs](docs/specs/README.md) décrivent chaque fonction en détail.

## Installer

Il faut Linux (ou WSL sous Windows), Python 3.12 ou plus et [uv](https://docs.astral.sh/uv/getting-started/installation/). Depuis le dossier du projet :

```bash
uv sync
```

## Lancer

```bash
uv run vidimost
```

Ouvrez ensuite <http://127.0.0.1:8000> dans votre navigateur. Un menu mène à toutes les pages : commencez par « Mesures » pour créer un groupe, comme « météo », et ses mesures, comme « température ». `Ctrl+C` arrête le programme.

Vidimost s'ouvre sur la page « Journée », à aujourd'hui, avec le curseur dans la première mesure. Des liens mènent aux jours passés. `Entrée` passe au champ suivant et `Ctrl+Entrée` enregistre. Un champ vide compte comme une absence de valeur, et non comme zéro.

La page n'est accessible que depuis cette machine.

## Commenter une journée

En bas de la page « Journée », notez vos commentaires dans deux listes, « Positif » et « Négatif », avec un commentaire par ligne. Les deux sont facultatives. Dans ces champs, `Entrée` va à la ligne : passez à l'autre liste avec `Tab`, et enregistrez avec `Ctrl+Entrée`.

Pour changer un commentaire de liste, déplacez sa ligne dans l'autre champ. Une ligne vide est ignorée, et un commentaire répété dans la même liste n'est gardé qu'une fois. Une virgule fait partie du commentaire : elle ne le découpe pas.

Vos commentaires se retrouvent aussi dans les tableaux de la page « Résumés », comme expliqué dans « [Consulter les résumés](#consulter-les-résumés) ».

## Modifier les mesures

La page « Modifier les mesures », accessible depuis « Mesures », présente tous les groupes et toutes les mesures dans un seul tableau. Changez les noms, les groupes, les unités ou les décimales, puis enregistrez le tout. Vos valeurs, vos résumés et vos couleurs ne changent pas.

Le nombre de décimales ne règle que l'affichage des résultats : les valeurs restent enregistrées en entier. Le type d'une mesure ne peut pas changer : il faut la supprimer, avec ses valeurs, puis la recréer. Une mesure qui change de groupe se place à la fin du nouveau.

Dans la colonne « Ordre », les flèches `↑` et `↓` déplacent une mesure dans son groupe, ou un groupe avec toutes ses mesures. Le nouvel ordre s'enregistre avec le reste du tableau, et toutes les autres pages le suivent.

Décochez « Suivie » pour retirer une mesure de la page « Journée ». Elle garde ses valeurs et reste dans les autres pages. Cochez la case de nouveau pour reprendre la saisie.

Si vous importez encore un tableur, faites-y les mêmes changements de nom et de groupe, comme expliqué dans « [Importer un tableur](#importer-un-tableur) ».

## Supprimer une mesure ou un groupe

Dans la page « Mesures », le lien « Supprimer » d'une mesure mène à une confirmation, qui indique combien de valeurs seront effacées et de quelles dates. **La suppression est définitive** et Vidimost ne fait pas de copie avant : gardez la vôtre, comme expliqué dans « [Vos données](#vos-données) ». Pour garder les valeurs d'une mesure, décochez plutôt « Suivie ».

Une mesure qui sert de poids à une moyenne pondérée ne peut pas être supprimée : choisissez d'abord un autre poids dans « Choix des résumés ». Un groupe ne se supprime que s'il est vide.

Une journée qui n'a plus ni valeur ni commentaire disparaît avec la mesure. Si la mesure ou le groupe est encore dans votre tableur, le prochain import les créera de nouveau.

## Choisir les résumés

La page « Choix des résumés », accessible depuis « Mesures », présente toutes les mesures de type nombre. Cochez pour chacune la moyenne, le minimum, le maximum ou la progression, puis enregistrez tout le tableau. Un bouton par colonne coche toutes les mesures d'un coup.

La progression est le gain ou la perte sur une période. La moyenne pondérée tient compte d'une autre mesure, comme un score moyen selon le nombre d'essais : choisissez cette mesure dans « Moyenne pondérée par ».

Une nouvelle mesure n'a aucun résumé, même si elle vient d'un import.

## Choisir les couleurs

La page « Choix des couleurs », accessible depuis « Mesures », colore les cases des tableaux de « Résumés » selon leur valeur. Choisissez pour chaque mesure la couleur des valeurs basses, du milieu et des valeurs hautes : rouge, orange, jaune, vert, bleu ou gris. « Blanc » laisse la case sans couleur, et tout est blanc au départ.

La couleur est la plus marquée pour la plus petite et la plus grande valeur de la mesure, sur tout votre historique. Elle pâlit vers le milieu, qui est la médiane : la moitié des valeurs sont en dessous, l'autre moitié au-dessus. Un même nombre a la même couleur par jour, semaine, mois ou année.

À côté de chaque couleur, vous pouvez écrire un nombre pour fixer vous-même la valeur basse, le milieu ou la valeur haute, selon vos objectifs. Avec 6, 7 et 8, une valeur de 6 ou moins a la couleur basse la plus marquée, et une valeur de 8 ou plus la couleur haute la plus marquée. Une valeur exceptionnelle ne fait alors plus pâlir les autres.

Un champ vide laisse le calcul automatique, dont le résultat est affiché en gris. Vous pouvez donc ne fixer qu'un seul nombre, et vider un champ pour revenir en arrière. Les nombres fixés doivent aller en croissant.

La progression a sa propre échelle, avec zéro au milieu. Elle est commune aux semaines, aux mois et aux années, et les nombres fixés ne la changent pas.

## Consulter les résumés

La page « Résumés » montre les résumés choisis, avec une ligne par semaine, par mois ou par année, la plus récente en haut. Ils sont recalculés à chaque affichage : il n'y a rien à faire après une correction. Un tiret (`–`) indique qu'il n'y a pas de résultat.

Passez la souris sur une case : sa ligne et sa colonne sont entourées, pour retrouver sa période et sa mesure.

Les semaines vont du lundi au dimanche et suivent la norme ISO 8601 : la semaine `2025-S01` va du 30 décembre 2024 au 5 janvier 2025. Elles s'affichent une année à la fois, et des liens mènent aux autres années.

Le lien « Jours » montre les valeurs de chaque journée, telles que vous les avez saisies, une année à la fois. Toutes les mesures de type nombre y figurent, même sans résumé choisi. Cliquez sur une date pour corriger sa journée.

À côté d'une période ou d'une journée commentée, un bouton comme « +3 −12 » indique le nombre de commentaires positifs et négatifs. Cliquez dessus pour les lire sous la ligne, et de nouveau pour les masquer. Plusieurs lignes peuvent rester ouvertes.

Une semaine, un mois ou une année réunit les commentaires de ses journées. Un texte qui revient n'y figure qu'une fois, avec son nombre de journées et leurs dates, les plus fréquents en premier. Au-delà de 7 journées, cliquez sur le texte pour voir les dates. Deux textes différents, même d'une majuscule, restent séparés.

Pour corriger un commentaire, cliquez sur la date de sa journée.

## Voir l'évolution d'une mesure

La page « Évolution » montre la courbe d'une mesure de type nombre. Elle s'ouvre sur la première, par mois, sur un an. Choisissez la mesure, la durée que couvre chaque point, le résumé et les dates, puis « Afficher ». Les boutons « 3 mois », « 1 an » et « Tout » montrent une période qui finit aujourd'hui.

Par jour, la courbe montre les valeurs telles que vous les avez saisies. Par semaine, mois ou année, elle montre un résumé, même s'il n'est pas choisi pour cette mesure. Elle s'interrompt quand il n'y a pas de valeur. Un losange marque une période incomplète.

Passez la souris sur le graphique pour lire la date et la valeur exacte du point le plus proche. Au clavier, allez au graphique avec `Tab`, puis utilisez les flèches gauche et droite, ou `Début` et `Fin`.

## Importer un tableur

La page « Importer » reprend l'historique d'un fichier `.ods`. Elle ne lit que son onglet `jours`, qui doit avoir :

- les groupes sur la ligne 1 et les mesures sur la ligne 2 ;
- une journée par ligne, à partir de la ligne 3, avec sa date dans la première colonne ;
- une colonne `commentaire`, nommée sur la ligne 1 ou 2.

Une case vide ou un tiret (`-`) compte comme une absence de valeur.

Les virgules et les retours à la ligne séparent les commentaires : « Lyon, genou » en donne deux. Le tableur ne dit pas s'ils sont positifs ou négatifs, donc ils arrivent tous dans « Positif », et vous pouvez ensuite les changer de liste. Si une journée a déjà des commentaires dans Vidimost, l'import n'y ajoute rien et liste ceux qui n'y sont pas.

Vidimost crée les groupes et les mesures qui manquent. Il reconnaît une mesure à son groupe et à son nom : si vous changez l'un des deux dans Vidimost, changez-le aussi dans le tableur, sinon le prochain import créera la mesure en double.

Vous pouvez importer le fichier plusieurs fois, car ce que Vidimost contient déjà n'est jamais remplacé. Ce qui n'a pas pu être repris est listé à la fin, avec la raison.

Pour un premier essai, utilisez une autre base, comme indiqué ci-dessous.

## Importer la météo

La page « Importer » reprend aussi un fichier CSV d'[Open-Meteo](https://open-meteo.com). Sur ce site, demandez des valeurs par jour pour un seul lieu, avec votre fuseau horaire, et gardez les unités proposées. L'import reconnaît ces colonnes :

| Colonne du fichier | Valeur enregistrée |
|---|---|
| `weather_code` | le code de temps ; 1, 2 et 3 deviennent 10, 20 et 30 |
| `sunshine_duration` | la durée de soleil, en heures, arrondie au dixième |
| `temperature_2m_mean`, `temperature_2m_max`, `temperature_2m_min` | la température moyenne, maximale ou minimale, en °C |
| `precipitation_sum` | les précipitations, en mm |
| `precipitation_hours` | la durée de précipitations, en heures |

Créez d'abord vos mesures, de type nombre. Choisissez ensuite, pour chaque colonne, la mesure qui la reçoit, ou « Ne pas importer ». Vidimost retient vos choix après un import réussi, même si vous renommez une mesure.

Seules les journées terminées sont reprises : les valeurs du jour et des jours suivants sont des prévisions. Ce que Vidimost contient déjà n'est jamais remplacé, donc vous pouvez importer le même fichier plusieurs fois. Ce qui n'a pas pu être repris est listé à la fin, avec la raison.

Vidimost ne contrôle pas le lieu : vérifiez que le fichier est bien celui de votre ville.

## Vos données

Elles sont dans `data/vidimost.db`, créé au premier démarrage. Git ignore ce dossier, et seul votre compte peut lire le fichier.

**Gardez une copie ailleurs que dans le dossier du projet** : supprimer ce dossier ou lancer `git clean -x` efface aussi vos données. Arrêtez Vidimost avant de copier le fichier, sinon la copie peut être abîmée.

Pour faire des essais sans toucher à vos données, indiquez un autre fichier, dans un dossier qui existe déjà :

```bash
VIDIMOST_DB=/tmp/essai.db uv run vidimost
```

## Mettre à jour vos données

Une nouvelle version de Vidimost peut demander de mettre à jour le fichier de données. Dans ce cas, `uv run vidimost` ne démarre pas et vous le dit. Lancez alors, une seule fois :

```bash
uv run vidimost update-database
```

Vos données sont d'abord copiées dans le même dossier, par exemple dans `data/vidimost-avant-mise-a-jour-2026-12-28.db`, puis mises à jour. Si la mise à jour échoue, elles restent telles qu'elles étaient, et vous pouvez relancer la commande.

Vidimost n'efface jamais ces copies : supprimez-les quand vous n'en avez plus besoin. Elles ne remplacent pas une copie gardée ailleurs, car elles disparaissent avec le dossier.

La version qui ajoute les listes « Positif » et « Négatif » découpe vos anciens commentaires de journée comme le fait l'import, et les place tous dans « Positif ».

La version qui réunit les commentaires des journées dans les résumés efface ceux que vous aviez écrits pour une semaine, un mois ou une année. La copie les contient encore.

### Revenir à une copie

Ce que vous avez saisi depuis la copie n'y figure pas. Arrêtez Vidimost, mettez de côté le fichier actuel, puis copiez l'ancien à sa place, avec la date de votre copie :

```bash
mv -i data/vidimost.db data/vidimost-remplacee.db
cp data/vidimost-avant-mise-a-jour-2026-12-28.db data/vidimost.db
```

Si le dossier contient aussi `data/vidimost.db-journal`, une écriture a été interrompue. Mettez ce fichier de côté **avant de relancer Vidimost**, sinon il abîmerait la copie remise en place :

```bash
mv -i data/vidimost.db-journal data/vidimost-remplacee.db-journal
```

La version actuelle de Vidimost demandera de nouveau la mise à jour. Pour garder le fichier tel quel, utilisez la version précédente du programme.

## Vérifier

Ces commandes contrôlent le format, les règles de code, les types, les tests et l'état des documents :

```bash
uv run ruff format --check .
uv run ruff check .
uv run basedpyright
uv run pytest
uv run python tools/check_docs.py
```

## Documentation

- [Besoins du produit](docs/prd/produit.md)
- [Specs](docs/specs/README.md)
- [Décisions d'architecture](docs/adr/)
- [Modèle de données](docs/datamodel/mpd.md)
