# Plan : Donner un style cohérent à toutes les pages

- **Origine :** [Donner un style cohérent à toutes les pages](../specs/style-interface.md)
- **Statut :** Terminé
- **Mis à jour le :** 2026-12-27

## Approche

Tout passe par la feuille de style commune, `vidimost/static/style.css`, en CSS seul et sans dépendance ([ADR-0005](../adr/0005-ecrire-l-interface-en-html-avec-peu-de-javascript.md)). Les couleurs y sont déclarées une seule fois, en variables nommées selon leur rôle. Les styles visent d'abord les éléments HTML et les rôles déjà présents (`button`, `table`, `role="alert"`) : les pages ne reçoivent une classe que là où rien ne distingue deux cas.

## Étapes

- [x] **1. Toutes les pages ont la même typographie, les mêmes couleurs et les mêmes contrôles**
  - Modifications : `vidimost/static/style.css` (couleurs, police, espacements, liens, boutons, champs, tableaux, focus), page d'accueil construite sur la page de base, tests associés
  - Vérification : tests : l'accueil charge la feuille de style, celle-ci ne contient que les neuf couleurs de la spec et aucune adresse externe ; essai jetable dans Chromium, avec une capture de chaque page
  - Critères : `CA-1`, `CA-2`, `CA-8`, `CA-9`
- [x] **2. Les messages et les champs refusés se distinguent**
  - Modifications : `vidimost/static/style.css`, messages des pages concernées, tests associés
  - Vérification : tests : chaque type de message est présent dans la bonne page ; essai dans Chromium d'une saisie refusée, d'un enregistrement, d'un import avec des rejets, d'une période incomplète et des pages vides
  - Critères : `CA-3`, `CA-4`
- [x] **3. La page « Journée » répartit ses champs en colonnes**
  - Modifications : `vidimost/static/style.css`, page « Journée », test associé
  - Vérification : essai dans Chromium avec 50 mesures : nombre de colonnes à 1 280 px, retour à une colonne dans une fenêtre étroite, ordre de `Tab` et d'`Entrée`, message d'erreur sous son champ, nom de 50 caractères
  - Critères : `CA-5`, `CA-6` pour les formulaires
- [x] **4. Le tableau des résumés suit le style commun**
  - Modifications : `vidimost/static/style.css`
  - Vérification : essai dans Chromium avec une base jetable de trois ans et 50 mesures à trois résumés : titres et périodes visibles et opaques dans les deux sens de défilement, nom de 50 caractères, temps d'affichage
  - Critères : `CA-6` pour les tableaux, `CA-7`
- [x] **5. Le parcours complet est contrôlé**
  - Modifications : seulement les défauts trouvés et `docs/differe.md`
  - Vérification : essai réel sur un autre port et avec une base jetable, sans toucher à `data/` : contrastes et couleurs relevés dans Chromium sur chaque page, focus visible sur chaque élément au clavier, aucune requête vers un autre site
  - Critères : contrôle d'ensemble de `CA-1` à `CA-9`

## Décisions et écarts

- Faut-il redessiner les cases à cocher et les boutons radio, dont le navigateur choisit la bordure ? : non, seule leur couleur cochée devient Anthracite. La liste ouverte d'un menu déroulant et le calendrier du champ de date restent aussi ceux du navigateur. La spec le précise, et `CA-1` ne porte pas sur eux.
- Quel fond pour les groupes de champs ? : Blanc fumée avec un filet Platine, car le Gris fumée des bordures de champ tombe à 2,97:1 sur l'Albâtre, sous le minimum de `CA-2`. L'Albâtre sert aux titres de tableau et aux boutons secondaires. La spec est ajustée.
- Étape 1 : l'accueil charge la feuille de style commune sans être reconstruit sur la page de base, car la spec du [menu commun](../specs/menu-commun.md) le supprime.
