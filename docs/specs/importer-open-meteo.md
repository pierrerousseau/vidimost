# Spec : Importer la météo depuis un fichier Open-Meteo

- **Statut :** Validée
- **Issue :** à créer
- **Mis à jour le :** 2027-01-01
- **Références :** `EX-01`, `EX-02` ([PRD](../prd/produit.md)), [ADR-0006](../adr/0006-acceder-aux-donnees-en-sql-direct.md), [dictionnaire de données](../datamodel/dd.md) (`colonne-météo`)
- **Dépend de :** [Importer l'historique du tableur](importer-historique.md), [Mettre à jour une base existante sans risque](mettre-a-jour-base.md)

## User story

En tant que personne qui suit ses données, je veux importer la météo de mes journées depuis un fichier Open-Meteo, afin de ne plus recopier ces valeurs à la main.

## Contexte

[Open-Meteo](https://open-meteo.com) fournit la météo quotidienne d'un lieu dans un fichier CSV. Vidimost n'importe aujourd'hui que le tableur `.ods`, donc ces valeurs se saisissent jour par jour. Leur format diffère aussi de celui de l'historique : la durée de soleil, par exemple, est en secondes et non en heures.

## Comportement attendu

1. La page « Importer » a un second formulaire, « Importer la météo ». J'y choisis un fichier `.csv` et, pour chacune des 7 colonnes ci-dessous, la mesure de type nombre qui la reçoit, ou « Ne pas importer », le choix de départ.
2. Un import réussi retient ces choix, et le formulaire les propose ensuite. Ils suivent une mesure renommée ou changée de groupe.
3. Chaque valeur est ajoutée à sa journée, qui est créée si elle manque :

| Colonne du fichier | Valeur enregistrée |
|---|---|
| `weather_code (wmo code)` | le code, sauf 1, 2 et 3, qui deviennent 10, 20 et 30 |
| `sunshine_duration (s)` | la durée en heures : les secondes divisées par 3 600, arrondies au dixième |
| `temperature_2m_mean (°C)`, `temperature_2m_max (°C)`, `temperature_2m_min (°C)`, `precipitation_sum (mm)`, `precipitation_hours (h)` | la valeur du fichier |

4. La page affiche le nombre de journées et de valeurs ajoutées, les colonnes du fichier qui n'ont pas été importées, puis la liste de ce qui n'a pas été repris, comme pour le tableur.

### Cas limites et erreurs

- Si Vidimost a déjà une valeur différente, alors il la garde, et celle du fichier est listée après conversion. Si les deux sont identiques, rien n'est listé.
- Si une journée est en cours ou future, alors elle est écartée et listée sur une seule ligne : ses valeurs sont des prévisions.
- Si une case est vide, alors la mesure n'a pas de valeur ce jour-là. Si elle contient autre chose qu'un nombre, ou si une date est illisible, alors l'élément est listé et le reste est importé.
- Si une colonne associée manque dans le fichier, alors la page le signale et importe les autres.
- Si une mesure associée est supprimée, alors sa colonne revient à « Ne pas importer ».

Dans les cas suivants, l'import est refusé avec un message qui nomme la cause, et ni les valeurs ni les choix ne sont enregistrés :

- Si aucun fichier n'est choisi, ou s'il n'est pas un fichier quotidien d'Open-Meteo pour un seul lieu.
- Si une colonne associée a une autre unité, comme `°F`.
- Si aucune colonne n'est associée, ou si deux colonnes visent la même mesure.
- Si une erreur survient pendant l'enregistrement, ou si la demande vient d'un autre site.

## Hors périmètre

- Récupérer la météo sans fichier, par internet (question ouverte 1 du PRD).
- Importer d'autres colonnes d'Open-Meteo, ou des valeurs heure par heure.
- Créer des mesures, ou remplacer des valeurs déjà enregistrées, même par lot.
- Contrôler le lieu : rien ne signale un fichier d'une autre ville.

## Critères d'acceptation

- [ ] **CA-1 :** Quand j'importe un fichier dont les 7 colonnes sont associées, alors chaque journée terminée a ses 7 valeurs dans les mesures choisies.
- [ ] **CA-2 :** Quand la durée de soleil est `9000.00`, alors la valeur enregistrée est 2,5 ; quand elle est `12000.00`, 3,3 ; quand elle est `0.00`, zéro.
- [ ] **CA-3 :** Quand le code de temps est 1, 2 ou 3, alors la valeur est 10, 20 ou 30 ; quand il est 0 ou 61, alors il est inchangé.
- [ ] **CA-4 :** Quand je reviens sur la page après un import réussi, même après avoir renommé une mesure ou relancé Vidimost, alors mes choix sont déjà faits.
- [ ] **CA-5 :** Quand j'importe deux fois le même fichier, alors le second import n'ajoute rien et ne liste aucune valeur déjà reprise.
- [ ] **CA-6 :** Quand une valeur diffère de celle de Vidimost, alors celle de Vidimost est gardée et l'autre est listée avec sa date, sa colonne et la raison.
- [ ] **CA-7 :** Quand le fichier contient aujourd'hui et des jours futurs, alors aucune de leurs valeurs n'est enregistrée et chacun de ces jours est listé une fois.
- [ ] **CA-8 :** Quand une journée a déjà d'autres valeurs ou des commentaires, alors ils sont inchangés après l'import.
- [ ] **CA-9 :** Quand une case est vide, illisible, ou qu'une colonne manque ou n'est pas associée, alors le reste est importé et la page signale ce qui doit l'être.
- [ ] **CA-10 :** Quand l'import est refusé pour l'une des raisons ci-dessus, alors un message nomme la cause, et la base et les choix retenus sont inchangés.
- [ ] **CA-11 :** Quand je supprime une mesure associée, alors la suppression réussit et sa colonne revient à « Ne pas importer ».
- [ ] **CA-12 :** Quand je mets à jour une base existante, alors toutes ses données sont identiques et l'import du tableur fonctionne comme avant.

## Repères techniques

- Le fichier commence par deux lignes sur le lieu et une ligne vide ; le tableau quotidien vient ensuite. Son nom varie et ne sert pas à le reconnaître.
- Retenir les choix demande la migration décrite dans le [modèle physique](../datamodel/mpd.md) (« Évolution à appliquer »), et `docs/datamodel/schema.sql` change avec elle.
- Les vrais fichiers ne doivent jamais être versionnés : leur nom et leur contenu donnent un lieu précis. Les tests utilisent un fichier fictif.

## Questions ouvertes

- [ ] Aucune exigence du PRD ne couvre cet import. Le développeur décide s'il en ajoute une avec `/prd` ; cela ne bloque pas le code.
