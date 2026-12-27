# Plan : Passer d'une page à l'autre avec un menu commun

- **Origine :** [Passer d'une page à l'autre avec un menu commun](../specs/menu-commun.md)
- **Statut :** Terminé
- **Mis à jour le :** 2026-12-27

## Approche

Le menu est écrit une seule fois, dans la page de base, en HTML et CSS seuls ([ADR-0005](../adr/0005-ecrire-l-interface-en-html-avec-peu-de-javascript.md)). Chaque page y déclare l'entrée dont elle dépend, si bien qu'une page réaffichée après un refus garde la bonne entrée active. L'accueil disparaît ensuite, puis la page « Journée » reçoit le curseur à l'ouverture.

## Étapes

- [x] **1. Toutes les pages ont le menu, avec leur entrée mise en évidence**
  - Modifications : page de base, pages existantes (entrée active, liens de retour retirés), `vidimost/static/style.css`, tests associés
  - Vérification : tests : sur chaque page, y compris après un refus et pour une date refusée, les quatre entrées dans l'ordre et une seule active, « Mesures » pour « Choix des résumés », aucun lien « Accueil » ; essai jetable dans Chromium avec une capture de chaque page
  - Critères : `CA-1`, `CA-2`, `CA-3`
- [x] **2. L'adresse de Vidimost mène à la journée d'aujourd'hui**
  - Modifications : `vidimost/web.py`, page d'accueil supprimée, tests associés
  - Vérification : tests : redirection avec et sans mesure suivie, contrôles d'hôte et d'origine conservés
  - Critères : `CA-4`
- [x] **3. La page « Journée » s'ouvre avec le curseur dans la première mesure**
  - Modifications : `vidimost/static/day.js`, test associé
  - Vérification : test : seule une journée refusée demande elle-même le curseur, dans le champ à corriger ; essai dans Chromium : saisie directe, `Ctrl+Entrée`, journée vide, remplie et refusée
  - Critères : `CA-5`, `CA-6`
- [x] **4. Le parcours complet est contrôlé et le `README.md` est à jour**
  - Modifications : `README.md`, `docs/differe.md` (remarque sur le curseur retirée), défauts trouvés
  - Vérification : essai dans Chromium avec le vrai serveur et une base jetable, sans toucher à `data/` : confirmation de sortie par le menu sur « Journée » et « Choix des résumés », menu au clavier, contrastes et focus, titres fixes du tableau des résumés
  - Critères : `CA-7`, `CA-8`, contrôle d'ensemble de `CA-1` à `CA-6`

## Décisions et écarts

- Le contenu du premier champ est-il sélectionné à l'ouverture d'une journée déjà remplie ? : oui, comme avec `Tab` et `Entrée`, où taper remplace l'ancienne valeur. Sinon, le curseur se place au début, et taper « 12 » devant « 7,5 » donne « 127,5 ». La spec le précise.
- Faut-il traiter la remarque de [differe.md](../differe.md) sur les tests du style ? : en partie, à l'étape 1. Le test qui parcourt les pages vérifie aussi le lien vers la feuille de style ; les couleurs nommées restent mises de côté.
- Étape 3 : le curseur est placé par `day.js` seul, et non par la page, car la sélection demande déjà du JavaScript. Aucun test automatisé ne le couvre, puisque `CLAUDE.md` exclut les tests dans un navigateur.
- Faut-il essayer un vrai lecteur d'écran pour `CA-2` ? : non, le développeur accepte le contrôle de l'attribut `aria-current` sur chaque page.
