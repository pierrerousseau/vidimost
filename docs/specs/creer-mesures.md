# Spec : Créer ses groupes et ses mesures

- **Statut :** Validée
- **Issue :** à créer
- **Mis à jour le :** 2026-12-27
- **Références :** `EX-01` ([PRD](../prd/produit.md)), [ADR-0001](../adr/0001-proposer-une-interface-web-locale.md), [ADR-0003](../adr/0003-servir-l-interface-avec-flask.md), [ADR-0004](../adr/0004-stocker-les-donnees-dans-sqlite.md), [ADR-0005](../adr/0005-ecrire-l-interface-en-html-avec-peu-de-javascript.md), [ADR-0006](../adr/0006-acceder-aux-donnees-en-sql-direct.md), [dictionnaire de données](../datamodel/dd.md)
- **Dépend de :** [Lancer Vidimost et l'ouvrir dans le navigateur](socle.md)

## User story

En tant que personne qui suit ses données, je veux créer moi-même mes groupes et mes mesures, afin de suivre ce qui m'intéresse sans modifier le code.

## Contexte

Vidimost démarre et crée ses tables, mais rien ne permet encore de les remplir. L'import de l'historique et la saisie d'une journée ont besoin de mesures existantes. C'est aussi la première page qui enregistre des données : elle doit donc refuser les requêtes venues d'un autre site.

## Comportement attendu

1. La page d'accueil a un lien vers la page « Mesures ». Le texte « Aucune mesure n'est encore suivie. » n'y apparaît plus dès qu'une mesure existe.
2. La page « Mesures » liste les groupes et, dans chacun, ses mesures avec leur type, leur unité et leur nombre de décimales. Un groupe vide y figure aussi.
3. Un formulaire crée un groupe à partir de son nom.
4. Un formulaire crée une mesure avec son groupe, son nom et son type, « nombre » ou « texte ». Pour un nombre, il demande aussi une unité, facultative, et le nombre de décimales, prérempli à 1. Pour un texte, ces deux champs ne sont pas demandés.
5. Après un ajout, la page « Mesures » montre le nouvel élément : un groupe à la fin de la liste, une mesure à la fin de son groupe. La mesure est suivie, sans résumé choisi. Recharger la page n'ajoute rien.

### Cas limites et erreurs

Une demande refusée n'enregistre rien. Le formulaire réapparaît avec les valeurs saisies et un message en français qui nomme le champ et la cause :

- Si le nom est vide ou dépasse 50 caractères, ou si l'unité dépasse 10 caractères, alors l'ajout est refusé.
- Si un groupe porte déjà ce nom, ou si une mesure du même groupe le porte déjà, alors l'ajout est refusé. Le même nom reste permis dans deux groupes différents, et « Sport » et « sport » sont deux noms différents.
- Si le nombre de décimales n'est pas un entier compris entre 0 et 10, alors l'ajout est refusé.
- Si le groupe ou le type envoyé n'existe pas, alors l'ajout est refusé.

Autres cas :

- Les espaces au début et à la fin d'un nom ou d'une unité sont retirés avant tout contrôle.
- S'il n'y a encore aucun groupe, alors la page invite à en créer un avant d'ajouter une mesure.
- Si une demande d'ajout vient d'un autre site, alors elle est refusée et rien n'est enregistré.

## Hors périmètre

- Modifier, ordonner ou cesser de suivre une mesure, la supprimer, choisir ses résumés et son poids : trois specs suivantes de l'[index](README.md).
- Saisir des valeurs, et créer des mesures à partir du tableur : specs de saisie et d'import.

## Critères d'acceptation

- [ ] **CA-1 :** Quand je crée le groupe « météo », puis la mesure « température » de type nombre, avec l'unité « °C » et 1 décimale, alors la page « Mesures » les affiche avec ces réglages.
- [ ] **CA-2 :** Quand je crée une mesure de type texte, alors elle est enregistrée sans unité ni décimales.
- [ ] **CA-3 :** Quand j'ajoute un groupe ou une mesure, alors il apparaît en dernier, et recharger la page ne l'ajoute pas une seconde fois.
- [ ] **CA-4 :** Quand j'arrête puis relance Vidimost, alors les groupes et les mesures créés sont toujours là, dans le même ordre.
- [ ] **CA-5 :** Quand une valeur est refusée pour l'une des raisons ci-dessus, alors rien n'est enregistré, le message nomme le champ et la cause, et ma saisie est conservée.
- [ ] **CA-6 :** Quand je crée la mesure « score » dans deux groupes différents, alors les deux sont acceptées.
- [ ] **CA-7 :** Quand aucun groupe n'existe, alors la page invite à en créer un et ne permet pas d'ajouter une mesure.
- [ ] **CA-8 :** Quand une demande d'ajout vient d'un autre site, alors elle est refusée et rien n'est enregistré.
- [ ] **CA-9 :** Quand un nom contient du HTML, comme `<b>pas</b>`, alors il s'affiche tel quel, sans être interprété.
- [ ] **CA-10 :** Quand une mesure existe, alors l'accueil n'indique plus qu'aucune mesure n'est suivie, et son lien mène à la page « Mesures ».

## Repères techniques

Les tables `measure_group` et `measure` existent déjà. Les clés étrangères sont à activer à chaque connexion (ADR-0004, [remarque mise de côté](../differe.md)). Les valeurs sont contrôlées côté serveur (ADR-0005).
