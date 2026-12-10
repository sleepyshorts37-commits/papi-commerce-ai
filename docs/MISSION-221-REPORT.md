# Mission 221 — Validateur local de preuves commerciales

## Réalisation
- Ajoute un validateur strict de preuves individuelles : champs fermés, identifiants, catégories contrôlées, URL HTTPS, horodatage avec fuseau, date de validité et valeurs JSON scalaires finies.
- Rejette les clés sensibles et les champs inconnus sans réémettre leur nom ni leur valeur.
- Ajoute une agrégation conservatrice d'un critère : absence de preuve = `missing`, expiration = `expired`, contradiction = `conflicting`.
- Aucun accès réseau, registre persistant, collecte automatisée ou action commerciale n'est ajouté.

## Validation
- Huit tests unitaires ajoutés dans `tests/test_commercial_evidence.py`.
- Exécution locale non disponible dans cette session ; aucun résultat de test n'est présumé.
- Les workflows GitHub Actions sur le SHA final doivent être vérifiés après ouverture de la PR.

## Limites
- `supported` signifie que les sources enregistrées étayent le critère selon les statuts fournis ; il ne prouve ni paiement réel ni éligibilité contractuelle.
- L'append-only et l'historique de révision restent à implémenter.
- La spécification documentaire de la Mission 220 reste la référence de gouvernance.
- Aucun changement sur `main`, aucune fusion, dépense, transaction, publication externe, déploiement ou activation d'agent/worker.
