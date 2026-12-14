# Mission 225 — Revue de sécurité du journal de preuves

Date : 14 décembre 2026

## Périmètre vérifié

Revue statique de `runtime/papi_core/evidence_history.py`, de son validateur et des tests présents sur la base de la PR #401 (SHA `4e2e7fac14a6604f190e567ad96da2e6564d3293`). Aucun service ni base distante n'a été contacté.

## Constats

1. **Le mono-rédacteur est une précondition de cohérence, pas une garantie runtime.** Deux processus peuvent lire la même dernière séquence, calculer le même numéro de séquence et le même parent, puis ajouter chacun une ligne avec `O_APPEND`. L'append évite le remplacement du fichier, mais ne rend pas atomiques la lecture-vérification-déduplication-calcul-écriture. Le résultat peut contenir une chaîne incohérente ou deux observations concurrentes portant le même identifiant.
2. **La vérification et l'ouverture sont séparées.** `verify_history` lit le chemin avant que `os.open` ne l'ouvre. `O_NOFOLLOW` protège le dernier composant lors de l'ouverture lorsqu'il est disponible, et le descripteur est contrôlé comme fichier régulier ; cela ne fournit pas à lui seul une protection contre toutes les substitutions de chemin ni contre les modifications concurrentes après vérification.
3. **L'écriture partielle est détectée mais non réparée.** Un `os.write` plus court que le payload lève une erreur après qu'un préfixe a potentiellement été ajouté. La ligne finale incomplète fera échouer la vérification ultérieure, ce qui est fail-closed, mais peut rendre le journal indisponible jusqu'à intervention contrôlée.
4. **La durabilité du fichier est renforcée, celle de la création du nom ne l'est pas explicitement.** `fsync` est appelé sur le descripteur du fichier. Après création initiale, le répertoire parent n'est pas synchronisé ; la persistance du nom après une panne brutale dépend donc du système de fichiers et de son comportement.
5. **La chaîne SHA-256 détecte des altérations accidentelles ou partielles, pas un attaquant capable de réécrire toute la chaîne.** Il n'existe ni signature d'auteur, ni ancrage distant indépendant, ni contrôle d'accès/retention externe dans ce composant.

## Décision de sûreté

Conserver strictement l'usage local mono-rédacteur et ne pas brancher ce journal à un worker partagé, à plusieurs processus ou à plusieurs hôtes. Ne pas annoncer une immutabilité ni une garantie exactly-once.

## Suite technique proposée

- Ajouter un verrou inter-processus portable ou remplacer le JSONL par un stockage transactionnel avec contrainte unique sur `evidence_id` et séquence attribuée dans la transaction.
- Faire la vérification, la déduplication et l'ajout dans la même section critique ; rejeter explicitement les écritures si le verrou ne peut être acquis.
- Tester deux rédacteurs concurrents, collision d'identifiant, crash avant/après append, écriture courte, substitution de chemin et redémarrage.
- Pour la création du fichier, synchroniser le répertoire parent lorsque la plateforme le permet et documenter le comportement non portable.
- Prévoir une procédure d'export/restauration vérifiée et, seulement après autorisation, un ancrage indépendant avec rétention et séparation des droits.

## Validation et limites de cette session

- Revue statique du code et des tests : effectuée.
- Tests exécutés : 0. Aucun test local n'a été exécuté et aucun résultat CI n'est revendiqué.
- Aucun changement runtime, aucune migration, aucun service, aucun accès Supabase, aucune clé, aucun secret et aucun fournisseur externe.
- Cette PR documentaire ne corrige pas les risques listés ; elle les rend explicites et fixe les conditions préalables à une évolution sûre.
