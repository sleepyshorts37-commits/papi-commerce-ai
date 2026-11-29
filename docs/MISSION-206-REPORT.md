# Mission 206 — Nettoyage vérifiable des temporaires de restauration

Date : 2026-11-29

## État de départ vérifié

- Dépôt : `sleepyshorts37-commits/papi-commerce-ai`.
- Branche par défaut : `main`.
- Mission 205 : PR #382, brouillon ouverte et non fusionnée.
- Tête de Mission 205 : `3b34772782a7e0cc8279d59c37dc602b74ed1256`.
- Les trois workflows GitHub Actions de Mission 205 sont terminés avec succès : 264 tests Python, validation des registres et documentation.
- Aucune modification de `main`, aucune fusion ni aucun déploiement.

## Objectif

Ne jamais signaler une restauration réussie si le fichier temporaire privé créé pour la publication atomique n'a pas pu être supprimé.

## Changements

- `_write_new_private_file_at` collecte désormais les erreurs de fermeture et de nettoyage au lieu de les ignorer.
- Si le lien matériel final a été créé mais que la suppression du temporaire échoue, le helper tente de retirer le lien final via le même descripteur de répertoire.
- Le parent est synchronisé après cette tentative de rollback.
- Une erreur explicite est remontée si le temporaire reste présent, si le retrait du lien final échoue ou si la fermeture n'a pas pu être confirmée.
- Un test simule l'échec de suppression du temporaire après publication. Il vérifie que la destination finale est retirée lorsque possible et que l'inspection en lecture seule détecte le temporaire orphelin.
- La documentation et la roadmap précisent qu'aucune récupération automatique n'est autorisée.

## Validation

- Un nouveau test de régression est ajouté ; la suite complète a exécuté **265 tests, tous réussis** sur le SHA de code `05d0fb4c4632d0f737e1849a41ab7c02ca376ef9`.
- [PAPI core tests — run #2891](https://github.com/sleepyshorts37-commits/papi-commerce-ai/actions/runs/46242272086) : succès, 265 tests réussis, PostgreSQL 16 jetable (schéma, fixtures legacy, migration, concurrence `SKIP LOCKED` et rollback) réussi.
- [PAPI registry validation — run #951](https://github.com/sleepyshorts37-commits/papi-commerce-ai/actions/runs/46242272031) : succès.
- [PAPI documentation checks — run #918](https://github.com/sleepyshorts37-commits/papi-commerce-ai/actions/runs/46242272207) : succès.
- `pip check` : succès ; deux audits `pip-audit` : aucune vulnérabilité connue détectée dans les graphes analysés.
- Supabase Preview : ignorée, aucune preview associée.
- Les tests locaux ne sont pas exécutés dans cette session.
- Première CI sur le SHA `c64d74dc1d76007d87eda518552d1bc49af4a600` : 264 tests réussis, mais le nouveau test échouait avant le scénario car le mock de `os.unlink` modifiait la détection dynamique de capacité `dir_fd`. La capacité est désormais capturée à l'import, comme celle de `os.open`; le run #2891 confirme la correction.

## Limites

- Un temporaire résiduel est conservé pour inspection humaine ; il n'est ni promu ni supprimé automatiquement.
- Si le retrait du lien final échoue également, l'erreur indique que la destination et le temporaire doivent être inspectés.
- Les tests utilisent des répertoires temporaires locaux et l'adaptateur mémoire d'ancrage ; ils ne prouvent pas la durabilité matérielle, la réplication ou le comportement d'un stockage distant.
- Aucun fournisseur externe, compte, secret, paiement, contact commercial, worker permanent, scheduler ou agent réel n'a été utilisé ou activé.

## Reprise

La session suivante doit vérifier les trois workflows CI de la PR Mission 206, puis poursuivre la matrice de pannes de création/restauration sans supprimer automatiquement les éléments ambigus.
