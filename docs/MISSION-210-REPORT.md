# Mission 210 — Classement consultatif des opportunités commerciales

Date : 2026-12-02

## État réel vérifié

- Dépôt : sleepyshorts37-commits/papi-commerce-ai, branche par défaut main.
- Tête de main observée : 34959b32eb99366c83d3b6e750ffd993fe4c0602.
- PR #385 : ouverte, brouillon, base main, tête c10c15f0d834396d182f9875ca7ee13049294f71. Les workflows core (#2898), registre (#958) et documentation (#925) sont terminés avec succès ; le core rapporte 216 tests réussis.
- PR #386 : ouverte, brouillon, base mission-208-sales-registry-privacy-allowlists, tête 07484832d830e71c6ce2c2ae1a94ac7b53dc4b36. Elle contient le garde-fou des valeurs numériques non finies de la Mission 209, mais aucun workflow Actions n'est retourné pour cette tête. Les tests ajoutés à #386 ne sont donc pas encore validés par CI.
- La PR #386 reste intacte et empilée sur #385. Cette mission crée une branche indépendante depuis main afin de ne pas incorporer ni dupliquer les modifications non validées de #386.

## Changements

- Ajoute runtime/papi_core/sales_scoring.py, un classement déterministe en lecture seule.
- Score heuristique v1 : marge estimée 50 %, délai 25 %, confiance 25 %, avec une référence de 30 jours.
- Exige des montants XOF entiers, une confiance finie entre 0 et 100 et un délai entier non négatif.
- Refuse les booléens, valeurs numériques non finies, statuts inconnus et identifiants dupliqués.
- Exclut du classement actif les statuts terminaux rejected, won et lost, et les marges nulles ou négatives.
- Ajoute des tests unitaires déterministes et une documentation des limites.
- N'ajoute aucune opportunité réelle ou donnée personnelle au dépôt.

## Gouvernance

Le score est une heuristique de tri, pas une décision commerciale, une prévision de revenu ou un conseil d'investissement. Le modèle ne vérifie pas l'éligibilité au Sénégal, les coûts initiaux, les moyens de paiement, les frais/commissions ni les conditions contractuelles. Ces contrôles restent obligatoires et humains. Le risque n'est pas quantifié.

Aucun prospect n'est recherché ou contacté. Aucune candidature, publication, commande, inscription, participation à un concours, paiement, abonnement, dépense, secret, déploiement, worker permanent ou activation d'agent n'est effectué. Aucun changement de main ni aucune fusion.

## Validation

- Les tests locaux n'ont pas été exécutés dans cette session.
- Sur la tête `f0c0638191530288186ecfb00637de9a8674d0d0`, les trois workflows GitHub Actions ont réussi : [core #2900](https://github.com/sleepyshorts37-commits/papi-commerce-ai/actions/runs/46847201632) (**227 tests réussis** et schéma appliqué sur PostgreSQL 16 jetable), [validation du registre #960](https://github.com/sleepyshorts37-commits/papi-commerce-ai/actions/runs/46847201671) et [documentation #927](https://github.com/sleepyshorts37-commits/papi-commerce-ai/actions/runs/46847201517).
- Les trois workflows ont été observés terminés avec la conclusion `success`. Les 15 méthodes de tests de classement sont incluses dans les 227 tests réussis. Les tests locaux n'ont pas été exécutés.
