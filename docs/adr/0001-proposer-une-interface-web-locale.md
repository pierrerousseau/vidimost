# ADR-0001 : Proposer une interface web locale

Statut : accepté · 2026-12-27

## Contexte

Le [PRD](../prd/produit.md) demande de saisir chaque jour une cinquantaine de valeurs sans y passer plus de temps que dans le tableur (EX-02), et de voir l'évolution des données sous forme graphique (EX-06).

La saisie se fait sur un ordinateur, par une seule personne. Le produit et ses données restent pour l'instant sur la machine de cette personne, et une partie des données peut concerner la santé.

## Options étudiées

L'utilisateur a choisi la page web d'emblée. Une application de bureau et un outil en ligne de commande ont été évoqués, sans comparaison détaillée.

## Décision

Vidimost s'utilise dans une page web, ouverte dans le navigateur de l'ordinateur. Le programme qui sert cette page tourne sur la même machine.

Le navigateur est déjà installé, sait afficher des formulaires et des graphiques, et la même interface pourrait servir si le produit quittait un jour cette machine.

## Conséquences

- Rien n'est à installer pour l'interface, et la saisie comme les graphiques tiennent dans un même endroit.
- Un programme doit tourner sur la machine pour que la page fonctionne. Son démarrage doit rester simple, car il s'ajoute à chaque saisie.
- Le programme n'écoute que sur la machine elle-même (`localhost`), pour que les données ne soient pas accessibles depuis le réseau.
- Un autre site ouvert dans le navigateur peut tenter d'envoyer des requêtes à ce programme. Celles qui viennent d'ailleurs que de Vidimost doivent être refusées.
- Une page web n'offre pas d'elle-même le confort d'un tableur au clavier. La saisie sans souris est à concevoir et à tester tôt.

## À réexaminer si

- La saisie d'une journée reste plus longue que dans le tableur après une semaine d'essai réel.
- La saisie doit se faire sans que le programme tourne, par exemple sur un téléphone hors de la maison.
