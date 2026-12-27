# ADR-0008 : Dessiner les graphiques en SVG côté serveur

Statut : accepté · 2026-12-27

## Contexte

L'[ADR-0005](0005-ecrire-l-interface-en-html-avec-peu-de-javascript.md) laisse ouvert le choix de la bibliothèque de graphiques, nécessaire pour voir l'évolution d'une mesure ([PRD](../prd/produit.md), EX-06). Il impose des pages en HTML, peu de JavaScript, aucune étape de compilation et des fichiers servis par Vidimost.

Le besoin est limité :

- une seule courbe à la fois, avec une valeur par jour ou un résumé par semaine, mois ou année ;
- environ 1 100 points au plus aujourd'hui, et 365 de plus par an ;
- la date et la valeur exacte d'un point, au survol et au clavier, sans zoom ;
- une courbe interrompue quand une valeur manque, et une période incomplète reconnaissable sans la couleur.

Les valeurs affichées doivent être arrondies comme dans le tableau des résumés, ce que fait déjà le code Python. Le projet n'a pas de test dans un navigateur : un comportement écrit en JavaScript n'est vérifié qu'à la main.

## Options étudiées

Versions, licences et tailles relevées le 2026-12-27.

### SVG produit par le serveur

Python calcule la position des points et des graduations, et un modèle de page les écrit en [SVG](https://developer.mozilla.org/fr/docs/Web/SVG), que le navigateur affiche sans bibliothèque. Un petit script montre la valeur du point choisi. L'arrondi, les noms de période et les couleurs existants servent tels quels, et presque tout se teste avec `pytest`. En échange, le choix des graduations et la mise en place des textes sont à écrire et à entretenir.

### uPlot

[Bibliothèque JavaScript](https://github.com/leeoniya/uPlot) spécialisée dans les séries temporelles : version 1.6.32, licence MIT, 51 Ko, sans dépendance. Elle fournit les axes, le survol et les valeurs absentes, et reste rapide bien au-delà du besoin. Elle dessine dans un `canvas`, dont le contenu échappe au CSS et aux lecteurs d'écran, et ne gère pas le clavier. Ce dernier, la mise en forme des nombres et le signalement des périodes incomplètes resteraient à écrire en JavaScript.

### Chart.js

[Bibliothèque JavaScript](https://www.chartjs.org/) généraliste : version 4.6.4, licence MIT, 226 Ko. Elle a les mêmes limites qu'uPlot : [l'accessibilité du `canvas`](https://www.chartjs.org/docs/latest/general/accessibility.html) est laissée à la page, et le clavier n'est pas géré. Ses nombreux types de graphiques ne servent pas ici.

### Pygal

[Bibliothèque Python](https://www.pygal.org/) qui produit du SVG : version 3.1.3, licence LGPL. Elle calcule les axes et sait interrompre une courbe. Mais elle apporte son propre style, à remplacer par celui de Vidimost. Ses infobulles chargent par défaut un script depuis un autre site, à désactiver ou à héberger, et ne répondent pas au clavier.

## Décision

Le serveur produit les graphiques en SVG, sans bibliothèque. Un script court, sans framework, affiche la date et la valeur du point choisi à la souris ou au clavier.

Ce qui a fait pencher la balance : les bibliothèques épargnent surtout le calcul des axes, simple pour une seule courbe, alors que le clavier, l'arrondi et les périodes incomplètes seraient à écrire dans tous les cas. Côté serveur, ces règles réutilisent le code existant et sont couvertes par les tests.

## Conséquences

- Le projet n'a ni nouvelle dépendance, ni fichier tiers à tenir à jour.
- Le graphique suit la feuille de style commune et fonctionne hors connexion.
- Le calcul des positions et des graduations est séparé de la page, pour être testé sans navigateur.
- Les graduations sont à concevoir pour des échelles très différentes : de quelques jours à plusieurs années, de décimales à des milliers.
- Changer de mesure ou de période recharge la page.
- Le graphique s'agrandit avec la fenêtre, mais ses graduations ne s'y adaptent pas.
- Un zoom, une animation ou plusieurs courbes interactives demanderaient beaucoup plus de code qu'avec une bibliothèque.
- Le survol et le clavier restent à essayer à la main dans un navigateur.

## À réexaminer si

- Le graphique doit offrir un zoom ou un déplacement à la souris, ou superposer plusieurs mesures, par exemple pour les corrélations. uPlot serait alors la première piste.
- L'affichage d'un graphique dépasse 2 secondes.
- Le code des axes grossit au point de reproduire une bibliothèque.
