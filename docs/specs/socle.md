# Spec : Lancer Vidimost et l'ouvrir dans le navigateur

- **Statut :** Implémentée
- **Issue :** à créer
- **Mis à jour le :** 2026-12-27
- **Références :** [PRD](../prd/produit.md) (contraintes), [ADR-0001](../adr/0001-proposer-une-interface-web-locale.md), [ADR-0002](../adr/0002-developper-en-python.md), [ADR-0003](../adr/0003-servir-l-interface-avec-flask.md), [ADR-0004](../adr/0004-stocker-les-donnees-dans-sqlite.md), [ADR-0005](../adr/0005-ecrire-l-interface-en-html-avec-peu-de-javascript.md), [ADR-0006](../adr/0006-acceder-aux-donnees-en-sql-direct.md), [ADR-0007](../adr/0007-garder-les-donnees-dans-data.md)

## User story

En tant que personne qui suit ses données, je veux lancer Vidimost avec une seule commande, afin de l'ouvrir chaque jour sans effort et de garder mes données sur ma machine.

## Contexte

Le projet n'a pas encore de programme, seulement ses outils de vérification. Toutes les autres specs ont besoin d'un programme qui démarre, d'une base de données et d'une page où s'afficher.

## Comportement attendu

1. Après l'installation des dépendances avec `uv sync`, la commande `uv run vidimost` démarre le programme et affiche son adresse, `http://127.0.0.1:8000`.
2. Au premier démarrage, le fichier de données est créé dans `data/vidimost.db`, à la racine du projet (ADR-0007), avec les tables du [modèle physique](../datamodel/mpd.md). Aux démarrages suivants, il est réutilisé tel quel.
3. La variable d'environnement `VIDIMOST_DB` permet d'utiliser un autre fichier, pour essayer sans toucher à ses vraies données.
4. L'adresse affiche une page d'accueil en français, qui indique le nom du produit et qu'aucune mesure n'est encore suivie.
5. L'utilisateur ouvre lui-même son navigateur. `Ctrl+C` arrête le programme.

Le `README.md` explique comment installer, lancer et vérifier le projet.

### Cas limites et erreurs

Dans chacun de ces cas, le programme ne démarre pas, affiche un message en français qui nomme la cause, et ne modifie aucun fichier existant :

- le port 8000 est déjà pris ;
- le dossier ou le fichier de données n'est pas accessible en écriture, ou `VIDIMOST_DB` désigne un dossier qui n'existe pas (seul `data/` est créé automatiquement) ;
- le fichier désigné n'est pas une base de Vidimost ;
- la base vient d'une version plus récente de Vidimost.

## Hors périmètre

- Créer des groupes et des mesures : spec suivante. La protection contre les requêtes venues d'un autre site arrivera avec elle, car aucune page ne modifie encore de données.
- La sauvegarde avant migration (ADR-0006) : elle arrivera avec la première migration qui touche une base existante.
- Le démarrage automatique avec la machine.

## Critères d'acceptation

- [x] **CA-1 :** Quand je lance `uv run vidimost` sur une copie neuve du dépôt après `uv sync`, alors la page d'accueil s'affiche à l'adresse indiquée.
- [x] **CA-2 :** Quand le fichier de données n'existe pas, alors il est créé avec les mêmes tables que `docs/datamodel/schema.sql`, et seul son propriétaire peut le lire et l'écrire.
- [x] **CA-3 :** Quand je redémarre le programme, alors les données déjà présentes sont intactes.
- [x] **CA-4 :** Quand `VIDIMOST_DB` désigne un autre fichier, alors c'est lui qui est utilisé, et le fichier habituel n'est ni créé ni modifié.
- [x] **CA-5 :** Quand j'appelle l'adresse depuis une autre machine du réseau, ou avec un nom d'hôte autre que `127.0.0.1` ou `localhost`, alors la page n'est pas servie.
- [x] **CA-6 :** Quand la page s'affiche, alors le navigateur ne contacte aucun autre serveur.
- [x] **CA-7 :** Quand l'un des quatre cas d'erreur se produit, alors le programme s'arrête avec un code d'erreur et le message prévu, et aucun fichier existant n'est modifié.
- [x] **CA-8 :** Quand je lance les commandes de la section « Vérifications » de `CLAUDE.md`, alors toutes passent sans erreur.

## Repères techniques

Gunicorn sert la page (ADR-0003). Le numéro de version de la base est tenu par SQLite, et un test compare les migrations à `schema.sql` (ADR-0006).
