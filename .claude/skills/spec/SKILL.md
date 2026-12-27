---
name: spec
description: Rédige ou met à jour la spécification d'une issue en français, un document court qui donne la user story, le comportement attendu et les critères d'acceptation d'une unité de travail, avec le strict minimum sur le code, la découpe en specs sœurs si elle dépasse la taille d'une issue, puis l'enregistre dans docs/specs/ et met à jour l'index du dossier. Utilise cette skill dès que l'utilisateur veut spécifier, détailler ou préparer une issue, un ticket, une tâche ou une user story avant son développement, même sans prononcer le mot spec. Ne l'utilise pas pour cadrer un produit ou une grande fonctionnalité (skill prd), pour structurer les données (skill datamodel), pour consigner une décision technique (skill adr), ni pour concevoir ou écrire le code.
---

# Rédiger la spécification d'une issue

Une spec décrit une unité de travail assez précisément pour qu'on puisse la développer et vérifier qu'elle est finie, sans avoir assisté à la conversation. Elle dit ce que le système doit faire, pas comment le coder : la conception et le code viennent ensuite, quand on peut choisir avec le code sous les yeux. Cette skill s'arrête donc au document.

## 1. Rassembler le contexte

Lis `README.md`, `CLAUDE.md`, les PRD de `docs/prd/`, les ADR de `docs/adr/` et l'index `docs/specs/README.md`, puis les specs proches du sujet. Si le développeur cite une issue existante, lis-la avec `gh issue view <numéro>`, ou demande son contenu si la commande échoue. Ne regarde le code que pour comprendre le comportement actuel.

Si `docs/datamodel/` existe, lis-le aussi : la spec reprend ses mnémoniques et ses entités. Si elle demande une donnée ou une règle que le modèle ne contient pas, signale-le et propose l'étape concernée de la skill `datamodel`, comme `/datamodel dd`.

Lis aussi `docs/differe.md`, la liste des remarques mises de côté. Si l'une d'elles touche au sujet, propose au développeur de la traiter dans cette spec.

Si une spec couvre déjà le sujet, mets-la à jour au lieu d'en créer une autre. Si l'index a une ligne `À rédiger` sur ce sujet, pars de son titre, de sa user story, de ses exigences et de ses dépendances.

Dans les trois cas suivants, ne commence pas tout de suite la spec :

- **Le besoin reste flou :** passe par la skill `prd`, car on ne peut pas écrire de critères d'acceptation sans savoir ce qu'on cherche à obtenir.
- **Une décision technique structurante manque :** passe par la skill `adr`, plutôt que de la trancher discrètement dans la spec.
- **Le sujet dépasse une issue :** découpe-le en specs sœurs (section 4) avant d'interroger le développeur. S'il couvre tout un PRD, vérifie en plus que chaque exigence non retirée revient à une spec, et signale celles qui restent de côté.

## 2. Interroger le développeur

Pars de ce qui a déjà été dit et de ce que disent le PRD et les ADR, puis demande seulement ce qui manque pour écrire la user story et les critères d'acceptation :

1. **Besoin :** qui veut quoi, et pour quel bénéfice ? Que doit-on pouvoir faire ou observer une fois le travail fini ?
2. **Limites :** qu'est-ce qui n'en fait pas partie, même si ce serait tentant ?
3. **Cas limites et erreurs :** que se passe-t-il si une entrée est invalide ou absente, ou si une dépendance échoue ?

Pose 3 questions par message au plus. Propose toi-même les cas limites auxquels personne n'a pensé, puis fais-les confirmer.

Passe à la rédaction dès que tu peux écrire la user story et les critères d'acceptation : le reste peut attendre dans « Questions ouvertes ». Si le développeur préfère aller vite, rédige un brouillon fondé sur des hypothèses explicites.

## 3. Rédiger

Rédige en français, sauf demande contraire, et dans un ton neutre, quel que soit le ton du chat.

Vise une page au plus. Suis ce modèle et retire ce qui resterait vide : seuls la user story, le comportement attendu et les critères d'acceptation sont indispensables.

```markdown
# Spec : <résultat attendu, formulé comme un titre d'issue>

- **Statut :** Brouillon
- **Issue :** #<numéro> ou « à créer »
- **Mis à jour le :** AAAA-MM-JJ
- **Références :** `EX-01`, `EX-03` ([PRD](../prd/produit.md)), [ADR-0002](../adr/0002-<titre>.md)
- **Dépend de :** [<titre>](<slug>.md)

## User story
En tant que <rôle>, je veux <action>, afin de <bénéfice>.

## Contexte
2 ou 3 phrases : la situation actuelle, et pourquoi ce travail est utile maintenant.

## Comportement attendu
Ce que le système fait, vu de l'extérieur, étape par étape.

### Cas limites et erreurs
- Si <situation>, alors <comportement>.

## Hors périmètre
Ce que cette issue ne fait pas, et où cela sera traité si on le sait.

## Critères d'acceptation
- [ ] **CA-1 :** Quand <situation>, alors <résultat observable>.

## Repères techniques
Au plus 3 lignes : la partie du projet concernée et les contraintes qui s'imposent.

## Questions ouvertes
- [ ] <question> : qui peut trancher, et ce que ça bloque
```

Règles de rédaction :

- **Écris une seule user story, centrée sur le besoin.** Prends le rôle dans la section « Utilisateurs » du PRD, ou le rôle réellement concerné pour une tâche technique (« mainteneur », par exemple). Le « je veux » exprime un besoin et non une solution, et le « afin de » donne une vraie raison : si tu ne la connais pas, demande-la plutôt que de paraphraser. Si une seule story ne suffit pas, découpe le sujet en specs sœurs (section 4).
- **Décris le comportement, pas le code.** Ne donne ni plan d'implémentation, ni liste de fichiers à modifier, ni pseudo-code, ni noms de classes ou de fonctions internes : ils se périmeraient vite ici.
- **Garde ce qui se voit de l'extérieur.** Un nom de commande, un message d'erreur ou un format de fichier visible par l'utilisateur ou par un autre système fait partie du comportement attendu : précise-le dès qu'il compte.
- **Rends la spec autonome, sans recopier.** Explique assez pour qu'on comprenne sans avoir lu la conversation, mais cite `EX-xx` et `ADR-NNNN` au lieu de recopier leur contenu, qui finirait par diverger.
- **Rends chaque critère vérifiable et numérote-le.** Un critère « quand X, alors Y » doit permettre de trancher sans interprétation si c'est fait, et son numéro (`CA-1`, `CA-2`…) permet au code, aux tests et aux commits de le citer : ne renumérote donc jamais, ne réutilise pas un numéro, et marque « retiré » un critère abandonné. Précise les critères du PRD sans les contredire, et couvre aussi les cas d'erreur importants.
- **Signale les écarts avec le PRD.** Si la spec ajoute un comportement absent d'un PRD, dis-le : soit le PRD doit évoluer, soit ce comportement sort du périmètre.
- **N'invente rien.** Ce que tu as proposé sans confirmation du développeur est une hypothèse : note-la dans « Questions ouvertes », avec tout ce qui manque. Un seuil que le développeur n'a pas donné s'écrit « à définir ».

## 4. Vérifier la taille

Une spec a la taille d'une issue : une seule user story, une page au plus et environ 7 étapes d'implémentation. Vérifie cette taille deux fois : sur le sujet avant d'interroger le développeur, puis sur ton brouillon avant de l'enregistrer, car l'entretien fait souvent apparaître des cas que la première estimation ignorait.

Si la spec dépasse cette taille, ne l'enregistre pas telle quelle : découpe-la en specs sœurs.

1. **Découpe par résultat, pas par couche.** Chaque partie apporte quelque chose qu'on peut utiliser ou observer, avec sa propre user story. Répartis entre elles les exigences et les critères d'acceptation, et dis laquelle dépend de laquelle.
2. **Fais valider.** Présente le découpage dans la conversation et attends la réponse du développeur, qui peut fusionner, scinder ou réordonner les parties.
3. **Rédige une partie à la fois.** Écris d'abord celle dont les autres dépendent, et inscris les autres dans l'index au statut `À rédiger` (section 5). Elles seront rédigées ensuite avec cette skill, une par une.

## 5. Enregistrer et faire relire

Enregistre le document dans `docs/specs/<slug>.md`, avec un slug en minuscules, sans accents et séparé par des tirets (par exemple `docs/specs/export-csv.md`).

Tiens à jour `docs/specs/README.md`, l'index qui permet de s'y retrouver sans ouvrir chaque spec, et crée-le s'il manque. Chaque spec y a une ligne, avec sa user story comme résumé, les exigences qu'elle couvre et les specs dont elle dépend :

```markdown
# Specs

| Spec | User story | Exigences | Dépend de | Statut | Issue |
|---|---|---|---|---|---|
| [<titre>](<slug>.md) | <user story> | `EX-01`, `EX-03` | <specs dont elle dépend> | <statut> | #<numéro> ou « à créer » |
```

Une spec `À rédiger` y figure avec une user story provisoire et un titre sans lien, puisque son fichier n'existe pas encore.

« Dépend de » cite les specs à implémenter avant celle-ci, avec un lien quand leur fichier existe, et reste vide sinon. Ajoute les nouvelles specs à la fin du tableau, ou reprends leur ligne si elle était `À rédiger`. Les parties d'une spec découpée se suivent, à la place de la ligne d'origine s'il y en avait une, pour qu'on les lise ensemble. Mets à jour la ligne dès que le titre, la user story, les exigences, les dépendances, le statut ou l'issue change.

Note dans `docs/differe.md`, au format indiqué en tête du fichier, les petites remarques sans rapport avec la spec faites en chemin, comme un défaut du code actuel ou une incohérence entre documents. Ce qui manque à la spec elle-même va dans ses « Questions ouvertes ».

Donne ensuite le chemin du fichier et liste dans la conversation les questions ouvertes, hypothèses comprises. Après un découpage, liste aussi les parties inscrites à l'index et propose de rédiger la suivante. Inutile de recopier le document, qui se relit mieux dans l'éditeur.

Le statut reste `Brouillon` jusqu'à ce que le développeur valide explicitement la spec ; passe-la alors à `Validée`. Tant qu'une question ouverte est bloquante, signale-la et garde le `Brouillon`, car le code devrait sinon deviner la réponse. Elle passe à `Implémentée` quand le développeur le demande et que chaque critère a été réellement vérifié et coché. Sinon, elle reste `Validée` et tu dis ce qui manque. Seule la skill `check` la passe ensuite à `Contrôlée`, après une relecture conforme.

Si une mise à jour change le fond d'une spec `Validée`, `Implémentée` ou `Contrôlée`, repasse-la en `Brouillon` jusqu'à une nouvelle validation, et décoche les critères touchés. Si le travail déjà livré reste valable et que la demande s'y ajoute, écris plutôt une nouvelle spec.

Ne crée ou ne modifie une issue sur GitHub que sur demande explicite, car elle sera visible par d'autres. Prépare alors le corps dans un fichier temporaire : la spec sans son titre ni ses lignes « Statut », « Issue » et « Mis à jour le », avec les liens relatifs remplacés par des adresses GitHub complètes, car ils ne fonctionnent pas dans une issue. Ces adresses ne mènent quelque part qu'une fois les documents poussés : préviens le développeur s'ils ne le sont pas. Crée ensuite l'issue avec `gh issue create --title "<titre>" --body-file <fichier temporaire>`, puis reporte le numéro dans la ligne « Issue » et dans l'index.
