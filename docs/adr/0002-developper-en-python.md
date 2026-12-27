# ADR-0002 : Développer en Python

Statut : accepté · 2026-12-27

## Contexte

Vidimost a besoin d'un programme qui tourne sur la machine de l'utilisateur et sert l'interface web ([ADR-0001](0001-proposer-une-interface-web-locale.md)). Il doit conserver les données, calculer les résumés par période et importer un tableur. Le [PRD](../prd/produit.md) prévoit ensuite des corrélations et des prédictions simples.

## Options étudiées

Aucun autre langage n'a été étudié : l'utilisateur a choisi Python d'emblée.

## Décision

Le programme est écrit en Python, version 3.12 au minimum. C'est la version installée sur la machine de l'utilisateur.

## Conséquences

- Les calculs de la première version (moyennes, minimums, semaines ISO) tiennent dans la bibliothèque standard.
- Python dispose de bibliothèques éprouvées pour les corrélations et les prédictions prévues plus tard. Les choisir fera l'objet d'une autre décision.
- L'installation demande Python et un environnement virtuel. C'est moins direct qu'un exécutable unique, si le produit devait être utilisé par d'autres.
- Les parties interactives de la page, comme les graphiques, peuvent demander du JavaScript en plus.

## À réexaminer si

- Le produit doit être installé par des personnes qui n'ont pas Python.
