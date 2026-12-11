# Mission 222 — Durcissement de l'agrégation des preuves

## Changements
- Une différence de valeurs pour un même critère produit désormais `conflicting`, même si aucune preuve n'a été marquée manuellement `contradicted`.
- L'agrégateur refuse les preuves correspondantes invalides et les identifiants dupliqués.
- Les URLs HTTPS locales/privées évidentes (localhost et IP non publiques) sont rejetées sans résolution DNS.
- Les champs de contrôle non textuels sont traités comme invalides plutôt que de provoquer une erreur de type.
- `valid_until` ne peut pas précéder la date d'observation.

## Tests ajoutés
- Valeurs divergentes sans statut contradictoire explicite.
- URLs localhost et IP privées.
- Types non valides pour les champs contrôlés.
- Identifiants dupliqués.
- Date de validité antérieure à l'observation.

## Validation
Les tests ont été ajoutés mais n'ont pas été exécutés localement. La CI GitHub sur le SHA final doit être vérifiée. Aucune réussite n'est présumée.

## Limites
La validation d'URL ne réalise aucune requête réseau et ne protège pas contre les changements DNS/SSRF lors d'une future collecte ; aucune collecte réseau n'est implémentée. Les preuves restent déclaratives et soumises à revue humaine. Aucun changement sur `main`, aucune fusion, dépense, contact externe, secret, déploiement ou activation d'agent/worker.
