# Spec : Donner un style cohérent à toutes les pages

- **Statut :** Implémentée
- **Issue :** à créer
- **Mis à jour le :** 2026-12-27
- **Références :** [PRD](../prd/produit.md) (contraintes), [ADR-0005](../adr/0005-ecrire-l-interface-en-html-avec-peu-de-javascript.md), [palette](../palette.png)
- **Dépend de :** [Consulter les résumés par semaine, mois et année](consulter-resumes.md)

## User story

En tant que personne qui suit ses données, je veux que toutes les pages partagent un style sobre et moderne, afin d'utiliser un outil à l'aspect fini et cohérent.

## Contexte

Les pages ont l'apparence par défaut du navigateur, sauf le tableau des résumés. Les champs de la page « Journée » sont empilés, alors qu'il peut y en avoir une cinquantaine. Le style vient avant le menu commun et les graphiques, qui le reprendront.

## Comportement attendu

1. Toutes les pages ont la même typographie, les mêmes espacements et les mêmes boutons, champs et tableaux. Le style est minimaliste : fonds unis, bordures fines, ni ombre, ni dégradé, ni image décorative. La police est celle du système.
2. L'interface utilise les cinq couleurs de la palette :

   | Couleur | Usage |
   |---|---|
   | Blanc fumée `#F7F7F6` | fond des pages, des groupes de champs et des champs |
   | Albâtre `#EDECEB` | fond des titres de tableau et des boutons secondaires |
   | Platine `#E5E4E2` | filets, contour des groupes de champs, survol |
   | Gris fumée `#898988` | bordures sur Blanc fumée, jamais du texte |
   | Anthracite `#2E2E2D` | texte, liens, bouton principal, focus |

3. Quatre teintes pâles s'y ajoutent, seulement en fond et sous un texte Anthracite : rouge `#F3D9D6` pour une erreur, vert `#D9E8D8` pour un enregistrement ou un import réussi, orange `#F6E3CC` pour un avertissement ou une période incomplète, bleu `#D8E4EE` pour une information, comme « Aucune mesure n'est suivie ».
4. Sur la page « Journée », les champs d'un groupe se répartissent sur plusieurs colonnes quand la fenêtre est assez large. `Tab` et `Entrée` suivent toujours l'ordre des mesures.

### Cas limites et erreurs

- Si un champ est refusé, alors il a aussi une bordure plus épaisse : la couleur n'est jamais le seul signal.
- Si un nom atteint 50 caractères, alors il passe à la ligne sans recouvrir ses voisins. Dans le tableau des résumés, il reste sur une ligne.
- Si la fenêtre est étroite, alors les champs reviennent sur une colonne.

## Hors périmètre

- Les contrôles que dessine le navigateur : cases à cocher et boutons radio, sauf leur couleur cochée, liste ouverte d'un menu déroulant et calendrier du champ de date.
- Le menu commun à toutes les pages : spec suivante de l'[index](README.md).
- Les textes, les liens et le comportement des pages, un thème sombre, l'adaptation au téléphone et les pages d'erreur du serveur (404, 405).

## Critères d'acceptation

- [x] **CA-1 :** Quand j'ouvre l'accueil, « Journée », « Résumés », « Mesures », « Choix des résumés » ou « Importer », alors la page suit le style commun, et ses couleurs sont toutes dans la palette ou les quatre teintes, sauf dans les contrôles dessinés par le navigateur.
- [x] **CA-2 :** Quand un texte est affiché, alors son contraste avec le fond est d'au moins 4,5:1 ; celui des bordures de champ et du focus est d'au moins 3:1.
- [x] **CA-3 :** Quand une valeur est refusée, alors le message est sur fond rouge pâle et le champ a une bordure plus épaisse que les autres.
- [x] **CA-4 :** Quand un enregistrement ou un import réussit, qu'une période est incomplète ou qu'une page n'a rien à montrer, alors le fond est respectivement vert, orange ou bleu pâle, et le texte suffit à comprendre sans la couleur.
- [x] **CA-5 :** Quand la fenêtre fait 1 280 px de large et qu'un groupe a au moins quatre mesures, alors ses champs occupent plusieurs colonnes, et `Tab` les parcourt dans l'ordre des mesures.
- [x] **CA-6 :** Quand une mesure a un nom de 50 caractères, alors il ne recouvre aucun autre élément.
- [x] **CA-7 :** Quand je fais défiler le tableau des résumés, alors les titres et les périodes restent visibles et rien ne transparaît dessous ; la page des semaines s'affiche toujours en moins de 2 secondes, dans les conditions du `CA-14` de [sa spec](consulter-resumes.md).
- [x] **CA-8 :** Quand j'utilise une page au clavier, alors l'élément actif est toujours visible.
- [x] **CA-9 :** Quand la machine est hors connexion, alors les pages ont la même apparence, et aucune ne contacte un autre site.

## Repères techniques

Ni dépendance ni étape de compilation (ADR-0005). L'accueil ne charge pas encore la feuille de style commune. Le rendu s'essaie à la main, car `CLAUDE.md` exclut les tests dans un navigateur.
