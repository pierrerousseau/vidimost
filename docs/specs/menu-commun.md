# Spec : Passer d'une page à l'autre avec un menu commun

- **Statut :** Implémentée
- **Issue :** à créer
- **Mis à jour le :** 2026-12-27
- **Références :** `EX-02` (saisie d'une journée, [PRD](../prd/produit.md)), [ADR-0005](../adr/0005-ecrire-l-interface-en-html-avec-peu-de-javascript.md)
- **Dépend de :** [Donner un style cohérent à toutes les pages](style-interface.md)

## User story

En tant que personne qui suit ses données, je veux atteindre chaque page depuis n'importe quelle autre, afin de saisir et de consulter mes données sans détour.

## Contexte

Pour changer de page, il faut repasser par l'accueil, qui ne contient que quatre liens. Un menu présent partout le rend inutile. Mais il ajoute des liens à franchir au clavier sur la page « Journée », où il faut déjà 8 `Tab` pour atteindre la première mesure : cette spec règle aussi ce point.

## Comportement attendu

1. Toutes les pages commencent par le même menu, avec quatre entrées dans cet ordre : « Journée », « Résumés », « Mesures » et « Importer ». « Journée » mène à aujourd'hui et « Résumés » aux semaines.
2. L'entrée de la page affichée est mise en évidence, y compris pour un lecteur d'écran. « Journée » l'est pour toutes les journées, « Résumés » pour les semaines, les mois et les années, et « Mesures » aussi pour « Choix des résumés ».
3. Les liens de retour en haut des pages (« Accueil », et « Mesures » sur « Choix des résumés ») disparaissent. Le lien de « Mesures » vers « Choix des résumés » reste.
4. L'adresse de Vidimost, `http://127.0.0.1:8000`, mène directement à la journée d'aujourd'hui. La page d'accueil n'existe plus.
5. La page « Journée » s'ouvre avec le curseur dans le champ de la première mesure, y compris pour une journée passée ou déjà remplie. Sa valeur n'est pas modifiée, mais elle est sélectionnée, comme avec `Tab` : taper la remplace.

### Cas limites et erreurs

- Si aucune mesure n'est suivie, alors l'adresse de Vidimost mène aussi à « Journée », qui invite déjà à en créer une.
- Si une saisie est refusée, alors le curseur va dans le champ à corriger, comme aujourd'hui.
- Si des changements ne sont pas enregistrés sur « Journée » ou « Choix des résumés », alors quitter la page par le menu demande la même confirmation qu'aujourd'hui.
- Si la date demandée est invalide ou future, alors la page d'erreur de « Journée » a aussi le menu.

## Hors périmètre

- Un menu qui reste visible pendant le défilement : il défile avec la page, pour laisser la place aux titres fixes du tableau des résumés.
- De nouvelles pages : les graphiques ajouteront leur entrée avec leur propre spec.
- Les pages d'erreur du serveur (404, 405).

## Critères d'acceptation

- [x] **CA-1 :** Quand j'ouvre « Journée », « Résumés », « Mesures », « Choix des résumés » ou « Importer », alors les quatre entrées du menu sont présentes, dans le même ordre, et chacune mène à sa page.
- [x] **CA-2 :** Quand une page est affichée, alors seule son entrée est mise en évidence, autrement que par la seule couleur, et elle est annoncée comme active à un lecteur d'écran.
- [x] **CA-3 :** Quand j'ouvre « Choix des résumés », alors l'entrée « Mesures » est mise en évidence.
- [x] **CA-4 :** Quand j'ouvre `http://127.0.0.1:8000`, avec ou sans mesure suivie, alors la journée d'aujourd'hui s'affiche, et aucune page n'a de lien « Accueil ».
- [x] **CA-5 :** Quand j'ouvre une journée qui a au moins une mesure à saisir, alors je peux taper la première valeur sans souris ni `Tab`, et `Ctrl+Entrée` enregistre.
- [x] **CA-6 :** Quand une valeur est refusée, alors le curseur est dans un champ à corriger, et non dans la première mesure.
- [x] **CA-7 :** Quand je quitte par le menu une page dont les changements ne sont pas enregistrés, alors une confirmation est demandée.
- [x] **CA-8 :** Quand j'utilise le menu au clavier, alors je peux atteindre et ouvrir chaque entrée.

## Repères techniques

Cette spec remplace la page d'accueil décrite par [socle](socle.md) et les liens qui en partent dans les specs suivantes. Le curseur et la confirmation de sortie s'essaient à la main dans un navigateur.
