# Mission 218 — Confidentialité des erreurs économiques

## Constat
La validation introduite en Mission 217 rejetait les clés inconnues, mais incorporait leurs noms dans le message d'erreur. Les noms de clés sont des entrées non fiables et peuvent eux-mêmes contenir des données personnelles ou des fragments de secrets.

## Correction
- Le calculateur rejette toujours les clés non documentées.
- Le message d'erreur est désormais générique et ne réémet aucune clé inconnue.
- Un test injecte une clé contenant une chaîne ressemblant à une donnée de contact et vérifie qu'elle n'apparaît pas dans l'exception.

## Validation
- Tests ajoutés dans `tests/test_opportunity_economics.py`.
- Tests locaux non exécutés dans cette session.
- Aucun workflow GitHub Actions retourné à la clôture pour la tête finale ; validation CI en attente.
- La PR est empilée sur la Mission 217 (#394), elle-même basée sur la Mission 216 (#393). La CI de PR peut ne pas se déclencher avec cette base empilée.

## Gouvernance
Aucun secret réel n'a été utilisé. Aucun réseau applicatif, transaction, revenu reconnu, inscription, candidature, publication, déploiement, agent ou worker permanent. Aucun changement sur `main`, aucune fusion.
