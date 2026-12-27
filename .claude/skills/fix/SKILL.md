---
name: fix
description: Corrige un bug en remontant à sa cause, en le reproduisant d'abord, en écrivant un test qui échoue et en faisant valider le diagnostic par le développeur avant de toucher au code. Utilise cette skill dès que l'utilisateur signale un bug, une erreur, une régression, un plantage ou un comportement inattendu à corriger, même sans prononcer le mot bug. Ne l'utilise pas pour ajouter un comportement nouveau (skill spec), pour traiter les corrections d'une review dans le plan d'une spec (skill implement), ni pour une simple question sur une erreur.
---

# Corriger un bug

Un correctif n'est fiable que si on a vu le bug se produire, compris pourquoi, et vu un test passer de l'échec au succès. Suis donc cet ordre au lieu de corriger à l'aveugle, et laisse le développeur valider le diagnostic avant de toucher au code.

## 1. Comprendre le signalement

Lis le signalement (message, trace d'erreur, rapport de review, ou issue avec `gh issue view <numéro>`), `CLAUDE.md` et le code concerné. Cherche aussi le comportement attendu dans `docs/specs/README.md`, les specs et les ADR qui touchent au sujet. Regarde `git status` et signale les modifications sans rapport, car elles se mêleraient au commit.

Si le bug touche aux données et que `docs/datamodel/` existe, lis-le aussi, car il dit ce que le code doit stocker. Si le correctif doit s'en écarter, signale-le dans la pause de l'étape 4, puis reporte le changement accepté dans les niveaux qu'il touche : cet accord y vaut validation.

Arrête-toi et interroge le développeur dans ces deux cas :

- **Attendu flou :** rien ne dit quel comportement est attendu, ni le signalement, ni les documents, ni le code.
- **Évolution plutôt que bug :** le comportement actuel est conforme à ce qui a été spécifié, mais il ne convient plus. Propose alors la skill `spec`.

## 2. Reproduire

Fais se produire le bug, et note la commande, l'entrée et le résultat réels. Si tu n'y arrives pas, dis ce que tu as essayé et demande ce qui manque (version, données, environnement) : sans reproduction, tu ne pourrais pas savoir si un correctif fonctionne.

## 3. Écrire un test qui échoue

Écris le plus petit test de régression qui montre le bug, lance-le et vérifie qu'il échoue pour la bonne raison, pas à cause d'une erreur dans le test.

Si le projet n'a pas encore d'outil de test, pose la question au lieu d'en choisir un. Si un test automatisé n'est pas réaliste, dis pourquoi et garde la reproduction de l'étape 2 comme contrôle.

## 4. Trouver la cause

Remonte du symptôme à la cause, en confirmant chaque hypothèse par une observation : une trace, une exécution, ou `git log` et `git bisect` pour une régression. Vérifie aussi si la même cause agit ailleurs.

Fais ensuite une pause : termine ton message et attends la réponse du développeur avant de corriger, sauf demande contraire. Ton message contient :

- **Reproduction :** la commande et le résultat constaté.
- **Test :** le test ajouté et son échec réel.
- **Cause :** une ou deux phrases avec `fichier:ligne`, en disant si elle est confirmée ou seulement probable.
- **Correctif prévu :** ce que tu comptes changer et ce que cela peut affecter. S'il existe plusieurs options, donne-les avec ta recommandation.

Signale aussi dans ce message si le correctif changerait un comportement décrit par une spec, ou s'il demande une décision structurante, auquel cas propose la skill `adr`.

## 5. Corriger

Corrige la cause plutôt que le symptôme, avec le plus petit changement qui suffit. N'ajoute ni refactoring ni amélioration au passage : signale-les plutôt. Retire tes traces de débogage, et n'affaiblis jamais le test pour le faire passer.

Vérifie ensuite, dans cet ordre :

1. Le test de régression passe.
2. La reproduction de l'étape 2 ne montre plus le bug.
3. Toutes les vérifications du projet (tests, lint, build) passent, pour écarter une régression.

Si le développeur a accepté de changer un comportement décrit par une spec, mets à jour la spec et sa ligne dans l'index.

## 6. Terminer

Résume la cause, le correctif et le résultat réel des vérifications, y compris ce qui a échoué ou n'a pas pu être vérifié. Signale les autres endroits où la même cause agit, sans les corriger sans accord.

Propose un message de commit au format décrit dans `CLAUDE.md`. Ne commite que sur demande.
