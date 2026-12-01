# Mission 208 — Durcissement du registre commercial et revue de la pile de sécurité

Date : 2026-12-01

## État réel du dépôt avant modification

- Dépôt public : `sleepyshorts37-commits/papi-commerce-ai`.
- Branche par défaut : `main`.
- SHA de `main` observé : `34959b32eb99366c83d3b6e750ffd993fe4c0602` (dernier commit du 16 novembre 2026).
- PR #378 à #384 : ouvertes, en brouillon, non fusionnées et empilées séquentiellement. La #378 dépend de la #377 ; chaque PR suivante utilise la branche de la PR précédente comme base, jusqu'à la #384 basée sur #383.
- Les têtes des sept PR ont chacune trois workflows Actions terminés avec succès (core, registre et documentation). Pour la #384, la tête `3439855542527cf475b7c2f826a893725d946e5e` a 269 tests Python réussis.
- Aucun statut combiné de commit n'est publié par l'API des statuts pour ces têtes ; les résultats ci-dessus proviennent directement des exécutions GitHub Actions.
- La revue des métadonnées confirme que les PR #381 et #384 n'ont pas de revue enregistrée. Aucune fusion, aucun changement de `main`.

## Revue de la pile d'archives

- Les sept PR restent dépendantes les unes des autres : il ne faut pas traiter la #384 comme une PR autonome à fusionner directement vers `main`.
- La #384 n'ajoute pas de code runtime ; elle ajoute quatre tests de panne et la documentation associée.
- Les rapports des missions précédentes limitent explicitement les garanties aux exceptions injectées sur un système de fichiers local et à un adaptateur mémoire. Ils ne prouvent ni la persistance après coupure d'alimentation, ni le comportement d'un stockage distant, ni une protection WORM.
- Les workflows verts ne remplacent pas une revue humaine indépendante de la pile, ni un test sur des systèmes de fichiers représentatifs.

## Incrément de cette mission

Le registre commercial `runtime/papi_core/sales.py` rejetait quelques noms de clés sensibles connus, mais acceptait toute autre propriété à l'intérieur des objets de prospects, opportunités, offres, pipeline et interactions. Le schéma JSON n'imposait pas non plus de propriétés autorisées au niveau des enregistrements.

Changements :
- Ajout d'une allowlist de champs par collection ; tout champ inconnu est rejeté.
- Normalisation des noms de clés avant détection des champs sensibles : casse et séparateurs ignorés.
- Extension de la liste des alias sensibles aux secrets, coordonnées, moyens de paiement et identifiants personnels courants.
- Mise à jour de `schemas/sales.schema.json` avec les propriétés, types, statuts et contraintes de base documentés.
- Ajout de tests pour les champs documentés, les champs inconnus dans les cinq collections et les alias sensibles imbriqués.
- Documentation de la limite : le contrôle porte sur la structure et les noms de clés ; il ne détecte pas une donnée personnelle dissimulée dans une valeur de texte libre.

## Fichiers modifiés

- `runtime/papi_core/sales.py`
- `tests/test_sales.py`
- `schemas/sales.schema.json`
- `docs/SALES-TOOLS.md`
- `docs/ROADMAP.md`
- `docs/MISSION-208-REPORT.md`

## Validation sur le commit final `87b3613749f809ee34c41c2ad81e99bc055ed060`

- Tests locaux : non exécutés dans cette session.
- [PAPI core tests — run #2897](https://github.com/sleepyshorts37-commits/papi-commerce-ai/actions/runs/46607611303) : succès, **216 tests réussis, 0 échec**.
- Le job core confirme également le schéma PostgreSQL 16 jetable et l'étape d'application du schéma : succès.
- [PAPI registry validation — run #957](https://github.com/sleepyshorts37-commits/papi-commerce-ai/actions/runs/46607611253) : succès.
- [PAPI documentation checks — run #924](https://github.com/sleepyshorts37-commits/papi-commerce-ai/actions/runs/46607611368) : succès.
- Les nouveaux tests de champs documentés, champs inconnus, alias sensibles imbriqués et types incorrects sont tous réussis.
- Les résultats ci-dessus concernent exactement le SHA final indiqué ; aucune validation locale n'est revendiquée.

## Limites et gouvernance

- Le registre de production est vide ; aucun enregistrement commercial réel n'est modifié.
- Aucun prospect n'est contacté, aucune candidature ou participation à un concours n'est soumise.
- Aucun secret, compte externe, fournisseur, paiement, publication, déploiement ou worker permanent n'est utilisé.
- Aucun agent n'est activé.
- La branche est créée depuis `main`, sans dépendre de la pile #378–#384. Aucune fusion et aucun changement de `main`.

## Prochaine étape

Après validation CI et revue humaine de cette PR, préparer un document de sélection en lecture seule pour les trois pilotes proposés : promotions/vouchers autorisés, freelance/développement logiciel et concours/récompenses. Chaque pilote devra avoir ses critères d'éligibilité, règles de plateforme, coût initial nul, droits, charge de travail, risque de fraude, délai de paiement et preuve de revenu ; aucune inscription ni action externe ne sera déclenchée.
