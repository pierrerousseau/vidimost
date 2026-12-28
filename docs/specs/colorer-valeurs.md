# Spec : Colorer les valeurs hautes et basses

- **Statut :** Validée
- **Issue :** à créer
- **Mis à jour le :** 2026-12-28
- **Références :** `EX-10` ([PRD](../prd/produit.md)), [ADR-0005](../adr/0005-ecrire-l-interface-en-html-avec-peu-de-javascript.md), [dictionnaire de données](../datamodel/dd.md), [style](style-interface.md)
- **Dépend de :** [Mettre à jour une base existante sans risque](mettre-a-jour-base.md), [Consulter les résumés par semaine, mois et année](consulter-resumes.md), [Consulter les valeurs jour par jour, une année à la fois](consulter-jours.md)

## User story

En tant que personne qui suit ses données, je veux que les cases des tableaux se colorent selon leur valeur, afin de repérer d'un coup d'œil les périodes hautes et basses.

## Contexte

Les tableaux de « Résumés » n'affichent que des nombres, alors que le tableur colorait déjà ses cases. La base peut enregistrer les couleurs, mais rien ne permet encore de les choisir.

## Comportement attendu

1. La page « Mesures » mène à une page « Choix des couleurs ». Son tableau a une ligne par mesure de type nombre, dans l'ordre des groupes et des mesures.
2. Chaque ligne a trois listes : valeurs basses, milieu et valeurs hautes. Chacune propose blanc, rouge, orange, jaune, vert et bleu. Tout est blanc au départ, donc sans couleur.
3. Le bouton « Enregistrer » enregistre tout le tableau, et la page le réaffiche avec une confirmation.
4. Les vues « Jours », « Semaines », « Mois » et « Années » colorent les cases des mesures qui ont une couleur. La nuance suit l'échelle du dictionnaire : `échelle-mesure`, calculée sur toutes les valeurs de la mesure, ou `échelle-progression` pour les progressions.
5. À l'extrême, une case a la teinte ci-dessous. Vers le milieu, elle s'en éloigne régulièrement jusqu'au blanc, qui est le fond de la page. Un milieu coloré a sa propre teinte, plus pâle.

   | Couleur | Extrême | Milieu |
   |---|---|---|
   | Rouge | `#E2938C` | `#EECAC6` |
   | Orange | `#ECB273` | `#F2D8BB` |
   | Jaune | `#E9D36A` | `#F1E7B7` |
   | Vert | `#8FC48C` | `#C8E0C6` |
   | Bleu | `#8DB4DB` | `#C7D9EA` |

### Cas limites et erreurs

- Si une seule couleur est choisie, alors les autres positions restent blanches.
- Si toutes les valeurs d'une mesure sont égales, alors ses cases ont la couleur du milieu.
- Si un résultat dépasse l'échelle, comme une moyenne pondérée avec un poids négatif, alors il a la teinte de l'extrême.
- Si une période est incomplète, alors elle est colorée comme les autres et garde sa mention.
- Si une valeur est ajoutée ou corrigée, alors l'échelle est recalculée, et d'autres cases de la mesure peuvent changer de nuance.
- Si une mesure n'est plus suivie, alors elle garde ses couleurs et reste dans la page de choix.
- Si une couleur envoyée n'existe pas, alors rien n'est enregistré, et la page réapparaît avec les choix valables et un message qui nomme la mesure.
- La page suit les règles de « [Choix des résumés](choisir-resumes.md) » pour une mesure créée entre-temps, l'absence de mesure de type nombre, la sortie avec des choix non enregistrés et une demande venue d'un autre site.

## Hors périmètre

- Fixer l'échelle par des nombres : spec « Fixer les seuils des couleurs ».
- Reprendre les règles du tableur : spec « Reprendre les couleurs du tableur ».
- Colorer le graphique « Évolution » ou les champs de la page « Journée ».

## Critères d'acceptation

- [ ] **CA-1 :** Quand j'ouvre la page depuis « Mesures », alors toutes les mesures de type nombre y sont, avec leurs couleurs enregistrées, et aucune mesure de type texte n'y est.
- [ ] **CA-2 :** Quand je change les couleurs de plusieurs mesures et que j'enregistre une fois, alors une confirmation s'affiche, et ces choix sont encore là après un redémarrage.
- [ ] **CA-3 :** Quand une mesure va de rouge à vert et vaut 5, 7 et 10, alors 5 a la teinte extrême rouge, 7 est blanc, 10 a la teinte extrême verte, et 8,5 a une teinte à mi-chemin entre blanc et vert.
- [ ] **CA-4 :** Quand une mesure va de rouge à rouge avec un milieu vert, alors sa médiane a la teinte verte du milieu, et ses deux extrêmes ont la teinte extrême rouge.
- [ ] **CA-5 :** Quand la médiane d'une mesure est aussi sa plus petite ou sa plus grande valeur, alors le milieu est la moyenne de ces deux extrêmes.
- [ ] **CA-6 :** Quand un même nombre apparaît pour une mesure par jour, semaine, mois ou année, ou dans deux résumés autres que la progression, alors il a la même nuance partout.
- [ ] **CA-7 :** Quand la progression est affichée, alors zéro a la couleur du milieu, et la plus forte hausse et la plus forte baisse, toutes périodes confondues, ont les teintes extrêmes.
- [ ] **CA-8 :** Quand une case n'a pas de valeur, que la mesure est de type texte ou que ses trois couleurs sont blanches, alors la case n'est pas colorée, et un tiret reste distinct d'un zéro.
- [ ] **CA-9 :** Quand toutes les valeurs sont égales, ou qu'un résultat dépasse l'échelle, alors la page s'affiche sans erreur, avec la nuance prévue ci-dessus.
- [ ] **CA-10 :** Quand je corrige une valeur, alors les nuances sont justes au prochain affichage, sans autre action.
- [ ] **CA-11 :** Quand une case est colorée, alors le contraste de son nombre est d'au moins 4,5:1, et le contour de la ligne et de la colonne sous la souris reste visible.
- [ ] **CA-12 :** Quand toutes les mesures sont colorées, alors chaque vue s'affiche en moins de 2 secondes, dans les conditions du `CA-14` de [Consulter les résumés](consulter-resumes.md).
- [ ] **CA-13 :** Quand une couleur inconnue est envoyée, ou que la demande vient d'un autre site, alors rien n'est enregistré.
- [ ] **CA-14 :** Quand une mesure est créée pendant que la page est ouverte, qu'aucune mesure de type nombre n'existe ou que je quitte la page avec des choix non enregistrés, alors la page se comporte comme « Choix des résumés ».
- [ ] **CA-15 :** Quand j'utilise la page de choix au clavier ou avec un lecteur d'écran, alors tout est accessible, et chaque liste annonce sa mesure et sa position.

## Repères techniques

Les six colonnes existent déjà dans `measure`. Les cinq couleurs s'ajoutent à celles que permet la spec du style, dans ces seules cases. La vue « Semaines » prenait déjà jusqu'à 1,97 s : si `CA-12` ne peut pas être tenu, l'affichage par année est à proposer au développeur.
