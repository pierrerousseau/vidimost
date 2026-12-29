# Plan : Supprimer une mesure ou un groupe

- **Origine :** [Supprimer une mesure ou un groupe](../specs/supprimer-mesures.md)
- **Statut :** Terminé
- **Mis à jour le :** 2026-12-29

## Approche

La base efface déjà les valeurs et les résumés avec leur mesure, et refuse de supprimer un poids ou un groupe rempli : aucune mise à jour de la base n'est prévue. Le programme ajoute le décompte des valeurs, la suppression des journées devenues vides et une page de confirmation en HTML, sans JavaScript. Cette page renvoie le nombre de valeurs qu'elle a affiché, et rien n'est effacé s'il a changé.

ADR appliqués : [0005](../adr/0005-ecrire-l-interface-en-html-avec-peu-de-javascript.md) (HTML, contrôle côté serveur), [0006](../adr/0006-acceder-aux-donnees-en-sql-direct.md) (requêtes réunies et testées).

## Étapes

- [x] **1. Une mesure se supprime avec ses valeurs, en une seule fois**
  - Modifications : `vidimost/repository.py`, `tests/test_repository.py`
  - Vérification : tests SQL en mémoire : nombre et dates des valeurs, mesure sans valeur, valeurs et résumés effacés, autres mesures intactes, journée vide supprimée et journée commentée gardée, refus d'un poids, refus si le nombre a changé, mesure absente, rien d'effacé après une erreur
  - Critères : `CA-3`, `CA-4`, `CA-5`, `CA-6`
- [x] **2. La page de confirmation dit ce qui sera effacé**
  - Modifications : `vidimost/web.py`, `vidimost/display.py`, `vidimost/templates/measures.html`, page de confirmation (nouvelle), `vidimost/static/style.css`, tests associés
  - Vérification : tests : lien de chaque mesure et son nom annoncé, nombre, dates et avertissements, mesure sans valeur, mesure qui sert de poids, mesure déjà supprimée, rien d'effacé en ouvrant la page. Son bouton n'apparaît qu'à l'étape 3
  - Critères : `CA-1`, `CA-2`, `CA-4`, `CA-8`, `CA-12`
- [x] **3. Le bouton supprime la mesure**
  - Modifications : `vidimost/web.py`, page de confirmation, `vidimost/templates/measures.html`, tests associés
  - Vérification : tests : message avec le nom, absence de toutes les pages, nombre changé, demande écrite à la main pour un poids, double envoi, autre site, mesure recréée avec un autre type, page « Journée » ouverte avant la suppression
  - Critères : `CA-3`, `CA-4`, `CA-6`, `CA-8`, `CA-9`, `CA-10`, `CA-11`
- [x] **4. Un groupe vide se supprime**
  - Modifications : `vidimost/repository.py`, `vidimost/web.py`, page de confirmation, `vidimost/templates/measures.html`, tests associés
  - Vérification : tests : lien des seuls groupes vides, suppression, groupe rempli entre-temps, déjà supprimé, autre site
  - Critères : `CA-1`, `CA-7`, `CA-8`, `CA-11`, `CA-12`
- [x] **5. Le `README.md` explique la suppression, et le tout est essayé dans les deux navigateurs**
  - Modifications : `README.md`, `docs/differe.md`
  - Vérification : essai complet dans Chromium et Firefox sur une base fictive de 50 mesures : suppression à la souris et au clavier, refus, « Page précédente », rechargement, fenêtre étroite, durée de la suppression
  - Critères : `CA-2`, `CA-3`, `CA-7`, `CA-12`

## Décisions et écarts

- Un identifiant libéré peut-il resservir ? Oui, le développeur accepte ce cas rare, noté dans `docs/differe.md` à la fin du travail. Si la mesure la plus récente est supprimée puis une autre créée, SQLite donne à la nouvelle l'identifiant de l'ancienne. Une page « Journée » restée ouverte pendant ces deux opérations écrirait alors la valeur de l'ancienne mesure dans la nouvelle. L'empêcher demanderait une mise à jour de la base. La page de confirmation, elle, vérifie aussi le nom, pour ne jamais supprimer une autre mesure que celle affichée.
- Quel texte pour le lien d'un groupe vide ? « Supprimer le groupe », et non « Supprimer » comme dans la spec : il est seul sous le titre du groupe, sans colonne pour l'expliquer.
- Faut-il essayer `CA-12` avec un vrai lecteur d'écran ? Non, le développeur accepte le contrôle au clavier et celui du nom de chaque lien. L'essai reste noté dans `docs/differe.md`.
- Que faire d'une page « Choix des résumés » qui désigne encore une mesure supprimée comme poids ? Garder le refus, constaté par la relecture. La spec le précise.
