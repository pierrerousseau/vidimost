# Spec : Commenter une période

- **Statut :** Contrôlée
- **Issue :** à créer
- **Mis à jour le :** 2026-12-31
- **Références :** `EX-09` ([PRD](../prd/produit.md)), [ADR-0005](../adr/0005-ecrire-l-interface-en-html-avec-peu-de-javascript.md), [dictionnaire de données](../datamodel/dd.md) (`commentaire-période`, `type-période`, `début-période`)
- **Dépend de :** [Consulter les résumés par semaine, mois et année](consulter-resumes.md), [Importer l'historique du tableur](importer-historique.md)
- **Remplacée par :** [Lire les commentaires des journées dans les résumés](lire-commentaires-resumes.md) : la page, la colonne et les commentaires décrits ici n'existent plus.

## User story

En tant que personne qui suit ses données, je veux commenter une semaine, un mois ou une année, afin de noter ce qui explique ses résultats.

## Contexte

L'import a déjà repris les commentaires des semaines et des mois du tableur, mais aucune page ne les montre. Rien ne permet non plus d'en écrire un nouveau.

## Comportement attendu

1. Dans « Résumés », les vues « Semaines », « Mois » et « Années » ont une colonne « Commentaire », juste après la période. Elle défile avec les autres colonnes.
2. Le nom de chaque période est un lien vers une page qui lui est propre, comme une date de la vue « Jours » mène à sa journée.
3. Cette page nomme la période, avec ses dates pour une semaine, et contient un seul champ, rempli avec le commentaire actuel. Le curseur y est placé.
4. `Entrée` va à la ligne. `Ctrl+Entrée` ou le bouton « Enregistrer » enregistre.
5. Après l'enregistrement, le tableau réapparaît sur la même vue et la même année, à la ligne de cette période, avec un message de confirmation. Un lien permet aussi d'y revenir sans rien enregistrer.

### Cas limites et erreurs

- Si le champ est vide ou ne contient que des espaces, alors le commentaire est effacé.
- Si le commentaire a plusieurs lignes, alors elles sont gardées et affichées. Un long texte passe à la ligne dans sa colonne, sans l'élargir.
- Si la période est en cours, alors elle peut être commentée.
- Si la période ne couvre aucune journée enregistrée, ou si l'adresse ne désigne pas une période, alors la page le dit, et rien n'est enregistré.
- Si une période perd sa dernière journée, alors son commentaire est gardé sans être affiché. Il réapparaît dès qu'une de ses journées est de nouveau enregistrée.
- Si je quitte la page avec un texte changé et non enregistré, alors elle demande une confirmation.
- Si un import contient un autre commentaire pour la même période, alors celui de Vidimost est gardé, comme aujourd'hui.
- Si aucun résumé n'est choisi, alors « Résumés » n'a pas de tableau, donc pas de commentaires non plus.

## Hors périmètre

- Afficher les commentaires des journées dans la vue « Jours ».
- Afficher des commentaires sur le graphique de la page « Évolution ».
- Chercher un texte dans les commentaires.

## Critères d'acceptation

- [x] **CA-1 :** Quand j'ouvre la vue « Semaines », « Mois » ou « Années », alors chaque commentaire est affiché sur la ligne de sa période, y compris ceux de l'import, et les autres cases de la colonne sont vides.
- [x] **CA-2 :** Quand je clique sur une période, alors sa page s'ouvre, la nomme et montre son commentaire actuel.
- [x] **CA-3 :** Quand j'enregistre un commentaire, alors je reviens à la ligne de la période, une confirmation s'affiche, et le texte est encore là après un redémarrage.
- [x] **CA-4 :** Quand je modifie un commentaire, alors seul celui de cette période change. Une semaine, un mois et une année qui commencent le même jour ont chacun le leur.
- [x] **CA-5 :** Quand je vide le champ et que j'enregistre, alors la période n'a plus de commentaire.
- [x] **CA-6 :** Quand le commentaire contient plusieurs lignes ou des caractères comme `<` et `"`, alors il est affiché tel qu'il a été tapé.
- [x] **CA-7 :** Quand la période n'a aucune journée, ou que l'adresse est incorrecte, alors la page le dit sans erreur technique, et rien n'est enregistré.
- [x] **CA-8 :** Quand la dernière journée d'une période commentée disparaît puis revient, alors le commentaire réapparaît.
- [x] **CA-9 :** Quand j'importe un tableur dont le commentaire est différent, alors celui de Vidimost est gardé.
- [x] **CA-10 :** Quand je quitte la page avec un texte non enregistré, alors une confirmation est demandée ; sans changement, elle ne l'est pas.
- [x] **CA-11 :** Quand j'utilise seulement le clavier, alors je peux ouvrir une période, écrire, enregistrer avec `Ctrl+Entrée` et retrouver sa ligne.
- [x] **CA-12 :** Quand un commentaire est long, alors sa colonne garde une largeur limitée, et les titres et la colonne des périodes restent visibles pendant le défilement.
- [x] **CA-13 :** Quand la demande vient d'un autre site, alors rien n'est enregistré.

## Repères techniques

Aucune mise à jour de la base : elle a déjà une place pour ces commentaires. Une période est désignée par son type et son premier jour, et une semaine suit la norme ISO 8601. Le contour de la ligne et de la colonne sous la souris doit rester juste avec la nouvelle colonne.
