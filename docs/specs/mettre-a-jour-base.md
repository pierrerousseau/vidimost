# Spec : Mettre à jour une base existante sans risque

- **Statut :** Implémentée
- **Issue :** à créer
- **Mis à jour le :** 2026-12-28
- **Références :** `EX-10` ([PRD](../prd/produit.md)), [ADR-0004](../adr/0004-stocker-les-donnees-dans-sqlite.md), [ADR-0006](../adr/0006-acceder-aux-donnees-en-sql-direct.md), [ADR-0007](../adr/0007-garder-les-donnees-dans-data.md), [modèle physique](../datamodel/mpd.md)
- **Dépend de :** [Lancer Vidimost et l'ouvrir dans le navigateur](socle.md)

## User story

En tant que personne qui suit ses données, je veux mettre à jour ma base quand Vidimost évolue, afin de profiter des nouveautés sans risquer de perdre mon historique.

## Contexte

`EX-10` ajoute six colonnes à la table des mesures, alors que Vidimost ne sait créer que des bases neuves. C'est la première évolution qui touche des bases déjà remplies. L'ADR-0006 demande une sauvegarde avant.

## Comportement attendu

1. Quand la base vient d'une version plus ancienne, `uv run vidimost` ne démarre pas et ne modifie rien. Le message donne la commande à lancer.
2. `uv run vidimost update-database` copie la base, puis la met à jour. Elle affiche l'emplacement de la copie et confirme la mise à jour, sans ouvrir Vidimost.
3. La copie est à côté de la base et porte son nom suivi de la date, par exemple `data/vidimost-avant-mise-a-jour-2026-12-28.db`. Seul son propriétaire peut la lire et l'écrire. Vidimost ne l'efface jamais.
4. Cette première mise à jour ajoute les six colonnes de couleurs et de seuils du modèle physique, vides. Les pages ne changent pas.

Une base neuve a directement ces colonnes. La commande utilise le fichier désigné par `VIDIMOST_DB`, comme le lancement.

Le `README.md` explique comment mettre à jour sa base et remettre une copie en place. Il rappelle que cette copie ne protège pas de la perte du dossier.

### Cas limites et erreurs

- Si la base est déjà à jour, la commande le dit et ne fait pas de copie.
- Si une copie du même nom existe, elle est gardée et la nouvelle prend un numéro : `…-2026-12-28-2.db`.
- Si la copie échoue, par exemple parce que le disque est plein, la base n'est pas modifiée et aucune copie incomplète ne reste.
- Si la mise à jour échoue ou est interrompue, la base garde son état d'avant et la commande peut être relancée. En cas d'échec, le message donne aussi l'emplacement de la copie.
- Si Vidimost est ouvert, la commande demande de l'arrêter et ne fait rien.
- Si le fichier n'existe pas, n'est pas une base de Vidimost, vient d'une version plus récente ou n'est pas accessible en écriture, la commande le dit et ne crée ni ne modifie aucun fichier.
- Si la commande est mal écrite, Vidimost ne démarre pas et indique les commandes possibles.

Tous les messages sont en français. Un refus ou un échec donne un code d'erreur.

## Hors périmètre

- Choisir et afficher les couleurs : spec « Colorer les valeurs hautes et basses ».
- Les sauvegardes régulières, et une commande pour remettre une copie en place.
- Revenir à une version plus ancienne de Vidimost avec une base déjà mise à jour.

## Critères d'acceptation

- [x] **CA-1 :** Quand je lance `uv run vidimost` avec une base plus ancienne, alors il s'arrête avec un code d'erreur, le message donne la commande de mise à jour, et aucun fichier n'est créé ni modifié.
- [x] **CA-2 :** Quand je lance la commande sur une base plus ancienne, alors la base a les mêmes tables que `docs/datamodel/schema.sql`, et l'emplacement de la copie est affiché.
- [x] **CA-3 :** Quand la mise à jour est finie, alors toutes les données d'avant sont présentes et identiques, et `uv run vidimost` démarre.
- [x] **CA-4 :** Quand la copie est faite, alors elle contient les données et les tables d'avant la mise à jour, et seul son propriétaire peut la lire et l'écrire.
- [x] **CA-5 :** Quand une copie du même nom existe déjà, alors elle reste intacte et la nouvelle a un autre nom.
- [x] **CA-6 :** Quand la copie échoue, alors la base est intacte, aucune copie incomplète ne reste, et la commande donne la raison et un code d'erreur.
- [x] **CA-7 :** Quand la mise à jour échoue ou est interrompue, alors la base a les données et les tables d'avant, et relancer la commande une fois la cause levée réussit. En cas d'échec, le message donne l'emplacement de la copie.
- [x] **CA-8 :** Quand la base est déjà à jour, alors la commande le dit, sans copie ni code d'erreur.
- [x] **CA-9 :** Quand Vidimost est ouvert, alors la commande refuse d'agir et la base est intacte.
- [x] **CA-10 :** Quand `VIDIMOST_DB` désigne un autre fichier, alors c'est lui qui est mis à jour, avec sa copie à côté, et la base habituelle n'est pas touchée.
- [x] **CA-11 :** Quand le fichier est absent, étranger à Vidimost, plus récent ou protégé en écriture, alors la commande le dit avec un code d'erreur, et aucun fichier n'est créé ni modifié.
- [x] **CA-12 :** Quand la base est neuve, alors elle a les six colonnes dès sa création, sans copie.
- [x] **CA-13 :** Quand la commande est mal écrite, alors Vidimost ne démarre pas et indique les commandes possibles, avec un code d'erreur.
- [x] **CA-14 :** Quand je suis le `README.md`, alors je peux mettre à jour une base d'essai, puis remettre sa copie en place.

## Repères techniques

La copie passe par la fonction de sauvegarde de SQLite (ADR-0004). La migration et `schema.sql` changent ensemble, et la section « Évolution à appliquer » du modèle physique disparaît. Les essais n'utilisent jamais `data/`.
