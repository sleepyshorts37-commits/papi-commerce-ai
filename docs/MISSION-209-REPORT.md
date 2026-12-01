# Mission 209 — Rejet des valeurs numériques non finies du registre commercial

Date : 2026-12-01

## État réel vérifié avant modification

- Dépôt : `sleepyshorts37-commits/papi-commerce-ai`, public ; branche par défaut `main`.
- Tête de `main` : `34959b32eb99366c83d3b6e750ffd993fe4c0602`.
- PR #362 : ouverte, brouillon, non fusionnée, base `feat/durable-job-attempt-ids-2026-11-17`, tête `integration/attempt-audit-authz-2026-11-18` (`9719394b50fb9f3eca97019df3067ccb04f3699a`), mergeable selon les métadonnées GitHub.
- PR #364 : ouverte, brouillon, non fusionnée, empilée sur #362, tête `reliability/worker-audit-identities-2026-11-19` (`66f6a00ed60a766130c2df74b1d94eceded1e9f3`).
- PR #366 : ouverte, brouillon, non fusionnée, base `mission-188-agent-profile-permission-boundary`, tête `mission-189-commercial-opportunity-anchor-2026-11-20` (`f245372ea5cac41094f6a1549dacbf61195fef59`).
- PR #382, #383 et #384 : ouvertes, brouillons, non fusionnées ; elles forment une pile séquentielle d'archives et de restauration. Elles ne sont pas modifiées par cette mission.
- PR #385 : ouverte, brouillon, non fusionnée, base `main`, tête `mission-208-sales-registry-privacy-allowlists` (`c10c15f0d834396d182f9875ca7ee13049294f71`), 3 commits en avance et 0 en retard sur `main`. Aucune revue, aucun commentaire ni fil de revue enregistré.
- Les trois workflows de PR #385 sont terminés avec succès sur cette tête : core (#2898), registre (#958) et documentation (#925). Le rapport de PR indique 216 tests core réussis. L'API de statuts combinés ne retourne aucun statut distinct.
- Les PR #362, #364 et #366 n'ont aucune revue ni aucun commentaire enregistré au moment du contrôle.
- Les protections de branche `main` n'ont pas pu être lues : l'API a répondu 403 `Resource not accessible by integration`. La lecture des rulesets a retourné une liste vide ; cela ne prouve pas à lui seul l'absence de toute protection.
- Les documents `README.md`, `docs/ROADMAP.md`, `docs/GOUVERNANCE-SECURITE.md` et `docs/SECURITY-RELEASE.md` ont été consultés.

## Défaut reproductible retenu

Le décodeur standard de Python accepte par défaut les constantes non conformes au JSON strict `NaN`, `Infinity` et `-Infinity`. En outre, la validation numérique précédente testait surtout le type et les comparaisons avec zéro ; un `float('nan')` ou `float('inf')` pouvait donc traverser plusieurs champs de montants ou de coûts. Ces valeurs peuvent contaminer les rapports financiers et les agrégats.

## Changements

- Ajoute `_is_finite_number` : accepte les entiers et flottants, refuse les booléens et les flottants non finis.
- Applique ce contrôle aux estimations d'opportunités, aux prix/coûts d'offres et aux montants/probabilités du pipeline.
- Rend le chargement JSON strict en rejetant explicitement `NaN`, `Infinity` et `-Infinity`.
- Ajoute deux méthodes de tests de régression : validation directe des sept champs numériques contre les trois valeurs non finies (21 sous-cas) et rejet des trois constantes lors du chargement JSON.
- Documente le comportement et met à jour la roadmap.
- Les erreurs restent génériques et n'incluent aucune valeur potentiellement sensible.

## Fichiers modifiés

- `runtime/papi_core/sales.py`
- `tests/test_sales.py`
- `docs/SALES-TOOLS.md`
- `docs/ROADMAP.md`
- `docs/MISSION-209-REPORT.md`

## Validation et limites

- Commit du correctif `runtime/papi_core/sales.py` : `f2bf52fa3db86f4bb34a6b55a06eee2d129a20f6` ; commit des tests `tests/test_sales.py` : `69c5726213025ca82a5ce1df5e641116fd144982`.
- Première tête contenant code, tests et documents initiaux : `edabce3c133d8c371daaac284e76d6e955dc052c`.
- Tests locaux : non exécutés. Une tentative de clone public a échoué faute de résolution DNS ; aucun résultat local n'est revendiqué.
- Deux méthodes de test ont été ajoutées, avec 24 sous-cas au total (21 combinaisons champ/valeur et 3 constantes JSON). Ces tests restent à exécuter.
- Aucun run GitHub Actions n'a été retourné pour le SHA `edabce3c133d8c371daaac284e76d6e955dc052c`. Les trois workflows du dépôt ciblent les PR vers `main`, les pushes sur `main` ou `workflow_dispatch`. La PR empilée a été brièvement retargetée vers `main` pour tenter de déclencher la CI ; aucun run n'est apparu. Sa base a ensuite été restaurée sur la tête de #385 afin de préserver la pile. La CI de cette mission n'est donc pas validée.
- Les tests ajoutés couvrent les données en mémoire et les fichiers JSON locaux ; aucun système externe, base de production ou fournisseur n'est utilisé.
- Les contrôles ne détectent toujours pas une donnée personnelle cachée dans une valeur de texte libre ; la limite sémantique documentée en Mission 208 demeure.
- Aucun prospect réel, contact, message, achat, paiement, dépense, secret, agent ou worker n'est utilisé ou activé.
- Aucune fusion, aucun déploiement et aucun changement de `main`.
