# Mission 207 — Matrice d'injection de pannes des archives

## Objectif

Compléter les tests de résistance locaux des archives d'audit, sans prétendre simuler une panne matérielle ni démarrer une infrastructure réelle.

## Scénarios ajoutés

1. **Écriture partielle pendant la création** : après une écriture partielle du journal temporaire, une erreur est injectée. La création ne doit publier aucun répertoire d'archive final et le temporaire doit être nettoyé lorsque le système de fichiers le permet.
2. **Échec de nettoyage d'un temporaire de création** : l'échec de suppression est injecté après publication du lien final. L'helper retire le lien final lorsqu'il le peut, l'appel de création échoue et l'inspecteur retrouve le temporaire résiduel sans le modifier.
3. **Rollback de création incomplet** : l'écriture du manifeste échoue après publication du journal, puis la suppression de rollback du journal échoue. L'opération doit signaler le rollback incomplet et préserver les éléments pour inspection.
4. **Échec de validation après publication de restauration** : la validation du journal restauré échoue après publication. Le rollback doit retirer la destination nouvellement créée lorsque possible ; le sidecar de verrouillage reste conservé.

## Fichiers modifiés

- `tests/test_audit_archive.py` : quatre tests de régression.
- `docs/AUDIT-ARCHIVES.md` : description des scénarios et limites.
- `docs/ROADMAP.md` : suivi des tests d'injection de pannes.

Aucun code runtime n'a été modifié dans cette mission.

## Validation

- Tests locaux : non exécutés dans cette session.
- Tête finale validée : `dae14f326fe8b5e00fd35a992cf8c151acacc7df`.
- [PAPI core tests — run #2894](https://github.com/sleepyshorts37-commits/papi-commerce-ai/actions/runs/46392892920) : succès, **269 tests réussis, 0 échec**.
- [PAPI registry validation — run #954](https://github.com/sleepyshorts37-commits/papi-commerce-ai/actions/runs/46392892937) : succès.
- [PAPI documentation checks — run #921](https://github.com/sleepyshorts37-commits/papi-commerce-ai/actions/runs/46392892891) : succès.
- Le workflow core confirme aussi le schéma PostgreSQL 16 jetable, les fixtures de compatibilité, la migration, la concurrence `SKIP LOCKED` et le rollback.
- `pip check` : succès ; deux audits `pip-audit` : aucune vulnérabilité connue détectée dans les graphes analysés.
- Première tentative core — run #2893 — échouée sur le nouveau test de rollback : le mock de suppression interceptait aussi le nettoyage d'un `TemporaryDirectory` de validation. Le test a été corrigé pour ne cibler que le descripteur du répertoire d'archive épinglé ; le run #2894 final est vert.
- Les tests utilisent le système de fichiers local et un adaptateur mémoire d'ancrage.

## Limites

Les exceptions injectées ne simulent pas un crash noyau, une coupure d'alimentation, une défaillance du contrôleur de stockage, une corruption matérielle ou les garanties de persistance d'un système de fichiers distant. Les fichiers et répertoires laissés après un rollback incomplet restent à inspecter manuellement. Aucun résidu n'est promu ou supprimé automatiquement.

Aucun stockage distant, WORM, chiffrement applicatif, réplication ou sauvegarde hors site n'est ajouté. Aucun secret, compte externe, paiement, contact commercial, déploiement, agent, worker permanent ou scheduler de production n'est utilisé ou activé.

## Dépendance et gouvernance

Cette branche est empilée sur Mission 206, PR #383, afin de préserver un incrément isolé. La PR reste en brouillon et aucune fusion ni modification de `main` n'est autorisée.
