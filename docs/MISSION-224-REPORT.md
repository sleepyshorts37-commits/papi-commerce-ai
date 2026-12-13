# Mission 224 — Correction du test d'expiration des preuves

## Constat vérifié

Le workflow `PAPI core tests` associé à la PR #400 a échoué le 12 décembre 2026 sur le commit `87e9de822ca873db3d96b006cb4bd83740575d23`. Le journal Actions indique 229 tests exécutés et une seule erreur : `test_expired_proof_is_not_current`.

La cause est une fixture incohérente avec le validateur introduit dans la PR #399 : elle déclarait une observation datée du 10 décembre 2026 avec une validité se terminant le 9 décembre 2026. Le validateur refuse correctement une date de validité antérieure à la date d'observation.

## Correction

Le test d'expiration utilise désormais une observation du 8 décembre 2026, valide jusqu'au 9 décembre, puis l'agrège au 10 décembre. Il vérifie d'abord que la preuve est valide structurellement, puis que son état agrégé est `expired`.

Le test de rejet d'une validité antérieure à l'observation est conservé séparément.

## Portée et sécurité

- Aucun changement du code runtime.
- Aucun relâchement des règles de validation.
- Aucun accès réseau, secret ou donnée personnelle.
- Aucun changement sur `main), aucune fusion et aucun déploiement.

## Validation

La correction est sauvegardée sur une branche dédiée empilée sur la PR #400. Les tests locaux ne sont pas exécutés dans cette session. La nouvelle exécution GitHub Actions sur le commit de correction reste nécessaire ; le résultat n'est pas présumé.

## Suite

Après le résultat CI, examiner séparément les limites du journal JSONL (mono-rédacteur, absence de verrouillage inter-processus et absence de garantie de durabilité contre toutes les interruptions). Ne pas exposer le journal à un worker partagé avant cette revue.
