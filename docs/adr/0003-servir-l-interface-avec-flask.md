# ADR-0003 : Servir l'interface avec Flask

Statut : accepté · 2026-12-27

## Contexte

Le programme est en Python ([ADR-0002](0002-developper-en-python.md)) et sert une interface web à une seule personne, sur sa machine ([ADR-0001](0001-proposer-une-interface-web-locale.md)). L'interface compte peu d'écrans : choix des données suivies, saisie d'une journée, résumés, graphiques, import. Il n'y a pas de comptes utilisateurs, et les données suivies sont définies par l'utilisateur et non par le code (EX-01 du [PRD](../prd/produit.md)).

L'utilisateur apprécie Flask.

## Options étudiées

Versions relevées sur [PyPI](https://pypi.org) le 2026-12-27.

### Flask 3.1

Un noyau réduit : routes, requêtes et modèles de page Jinja. Il [laisse choisir le reste](https://flask.palletsprojects.com/en/stable/design/), dont la base de données. Il faut donc ajouter soi-même la protection des formulaires et l'accès aux données.

### Django 6.1

Fournit d'emblée l'accès à la base, ses migrations, les formulaires et leur protection. Une bonne part du reste (comptes, droits, administration) ne servirait pas ici. Ses formulaires et son administration sont surtout pensés pour des champs connus à l'avance, alors que les données suivies changent selon l'utilisateur.

### FastAPI 0.168

Conçu d'abord pour des API, avec validation des données. Il convient surtout si l'interface est une application JavaScript séparée, ce qui ferait deux programmes à maintenir pour peu d'écrans. Il est encore en version 0.x.

## Décision

L'interface est écrite avec Flask, avec des pages construites côté serveur, et servie par Gunicorn. Flask couvre les quelques écrans prévus sans imposer de structure inutile, et l'utilisateur l'apprécie, ce qui compte pour un projet maintenu par une seule personne.

## Conséquences

- Le code reste court et ses choix visibles, mais rien ne guide l'organisation du projet : il faudra fixer une structure dès la première spec.
- Le serveur de développement de Flask [n'est pas fait pour l'usage courant](https://flask.palletsprojects.com/en/stable/deploying/). Gunicorn le remplace dès l'usage quotidien, même sur une seule machine. L'utilisateur l'a choisi d'emblée ; Waitress a été évoqué, sans comparaison détaillée.
- Gunicorn [ne fonctionne pas sous Windows](https://flask.palletsprojects.com/en/stable/deploying/gunicorn/), sauf avec WSL. C'est sans effet sur la machine actuelle, qui est sous Linux.
- Flask [ne protège pas lui-même](https://flask.palletsprojects.com/en/stable/web-security/) contre les requêtes venues d'un autre site, et accepte par défaut n'importe quel nom d'hôte. Pour tenir l'ADR-0001, il faut contrôler l'origine des requêtes qui modifient des données et limiter les hôtes acceptés.
- L'accès aux données et l'évolution du schéma restent à choisir, avec le stockage.

## À réexaminer si

- L'interface devient assez interactive pour que la plupart des écrans soient écrits en JavaScript.
- Le produit s'ouvre à plusieurs utilisateurs avec des comptes et des droits.
- Le produit doit tourner directement sous Windows.
