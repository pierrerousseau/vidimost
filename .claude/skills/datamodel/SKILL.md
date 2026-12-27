---
name: datamodel
description: Modélise les données du projet avec une version légère de Merise, en quatre étapes lançables séparément - dd (dictionnaire de données), mcc (modèle conceptuel de communication), mcd (modèle conceptuel de données) et mpd (modèle physique, script SQL). À utiliser dès que l'utilisateur parle de modèle de données, schéma de base, dictionnaire de données, entités et associations, cardinalités, tables, Merise, DD, MCC, MCD, MLD ou MPD, ou qu'il demande quelles données stocker et comment les structurer, même sans nommer d'étape.
argument-hint: "[dd|mcc|mcd|mpd]"
---

# Modéliser les données

Étape demandée : $ARGUMENTS

Méthode tirée du cours https://pierrerousseau.github.io/cours-msi/ : une version allégée de Merise, où chaque étape ne pose qu'une question. Mélanger les étapes ramène les oublis que la méthode sert à éviter.

| Étape | Question | S'appuie sur | Produit | Consignes |
|---|---|---|---|---|
| `dd` | Quelles données ? | PRD, documents, entretien | `docs/datamodel/dd.md` | [references/dd.md](references/dd.md) |
| `mcc` | Qui échange quoi ? | DD | `docs/datamodel/mcc.md` | [references/mcc.md](references/mcc.md) |
| `mcd` | Comment les données sont-elles liées ? | MCC, DD | `docs/datamodel/mcd.md` | [references/mcd.md](references/mcd.md) |
| `mpd` | Comment les stocker ? | MCD, DD | `docs/datamodel/mpd.md` et `schema.sql` | [references/mpd.md](references/mpd.md) |

## Choisir l'étape

- **Étape nommée** : exécuter celle-là seulement.
- **Aucune étape nommée** : regarder les fichiers présents dans `docs/datamodel/`, annoncer la première étape manquante et l'exécuter.

Ne pas enchaîner sur l'étape suivante sans que l'utilisateur le demande : il relit chaque modèle avant qu'un autre s'appuie dessus.

## Dérouler l'étape

1. Lire le fichier de consignes de l'étape, et lui seul.
2. Lire les entrées, `docs/prd/` compris, ainsi que le fichier de sortie s'il existe déjà. Dans ce cas, le modifier sans réécrire ce qui n'est pas concerné.
3. Si une entrée manque, le dire. Si la conversation, le PRD ou le code en disent assez, continuer et noter en tête du document sur quoi il s'appuie. Sinon, poser les questions nécessaires ou proposer de commencer par l'étape manquante. Ne pas créer en passant les fichiers d'une autre étape.
4. Poser les questions métier qui changent le modèle, 4 au plus par tour. Les règles de gestion viennent de l'utilisateur : une cardinalité devinée devient une contrainte fausse en base. Marquer `[hypothèse]` ce qui reste déduit.
5. Écrire le document, puis dérouler les contrôles de l'étape.

## Garder les étapes cohérentes

Une donnée garde le même mnémonique du DD au MCD. Le MPD a ses propres noms, avec une table de correspondance.

Une étape révèle souvent un manque en amont, c'est normal. Lister alors ces écarts à la fin du document, sous « À reporter en amont », et proposer la correction. Ne pas modifier un document amont sans accord : il a peut-être déjà été validé. De même, après une modification, signaler les documents en aval devenus inexacts.

## Remettre

Écrire les documents en français, dans un ton neutre, quel que soit le ton du chat, avec en tête `Statut : brouillon | validé · Mis à jour le <AAAA-MM-JJ>`. Seul l'utilisateur fait passer un document à « validé ».

Dans le chat, donner le lien vers le fichier, les hypothèses à confirmer, les écarts trouvés et la commande de l'étape suivante, sans recopier le document.
