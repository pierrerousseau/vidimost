# ADR-0005 : Écrire l'interface en HTML avec peu de JavaScript

Statut : accepté · 2026-12-27

## Contexte

L'interface est une page web locale ([ADR-0001](0001-proposer-une-interface-web-locale.md)), dont Flask construit les pages côté serveur ([ADR-0003](0003-servir-l-interface-avec-flask.md)). Il reste à choisir ce qui s'exécute dans le navigateur.

L'interface compte peu d'écrans. Le plus délicat est la saisie quotidienne : une cinquantaine de valeurs, au clavier, sans y passer plus de temps que dans le tableur ([PRD](../prd/produit.md), EX-02). L'utilisateur veut un formulaire qui présente une seule journée, et non une grille de plusieurs jours.

## Options étudiées

### HTML et un peu de JavaScript

Aucun outil de compilation et peu de code. La navigation au clavier et les petites interactions sont à écrire soi-même.

### HTML et htmx

Met à jour une partie de la page sans la recharger, avec très peu de JavaScript. C'est une dépendance de plus, qui n'aide ni à la saisie au clavier ni aux graphiques.

### Application Vue ou React

La plus adaptée à une interface très interactive, comme une grille éditable. Elle demande une API, une étape de compilation et presque un second projet à entretenir.

## Décision

Les pages sont en HTML, complétées par du JavaScript sans framework là où il est utile. Le choix d'un formulaire par journée a fait pencher la balance : le HTML gère déjà un formulaire, alors qu'une grille éditable aurait pu justifier Vue ou React.

## Conséquences

- Le projet n'a ni étape de compilation ni dépendances Node.js.
- Les champs du formulaire sont créés à partir des données suivies, puisque l'utilisateur les choisit lui-même (EX-01).
- Le contrôle des valeurs se fait toujours côté serveur. Le JavaScript peut signaler une erreur plus tôt, mais ne remplace pas ce contrôle.
- Le passage d'un champ à l'autre et l'enregistrement se font sans souris. C'est à concevoir et à essayer dès la première version de la saisie.
- Les fichiers JavaScript et CSS sont servis par Vidimost et non par un site tiers. Le produit fonctionne ainsi sans connexion et ne contacte personne.
- Sans framework, le JavaScript peut devenir difficile à suivre s'il grossit. Il doit rester limité à de petites interactions indépendantes.

La bibliothèque de graphiques reste à choisir (EX-06).

## À réexaminer si

- La saisie doit montrer et modifier plusieurs journées à la fois.
- Plusieurs écrans doivent se mettre à jour sans rechargement. L'ajout de htmx serait alors la première piste.
