# Mission 226 — Décision de conception du stockage transactionnel des preuves

Date : 16 décembre 2026

## Statut

**Proposé — non implémenté, non testé en intégration, non opérationnel.**

Cette note suit la revue statique de la PR #402. Elle ne modifie pas le runtime et ne remplace pas les préconditions de sécurité documentées dans `docs/MISSION-225-REPORT.md`.

## Décision proposée

Ne pas ajouter un verrou artisanal autour du journal JSONL comme solution multi-plateforme. Pour un futur usage local multi-processus sur un seul hôte, évaluer SQLite (bibliothèque standard Python) comme stockage transactionnel, en conservant le JSONL uniquement comme format d'export vérifiable si ce besoin est confirmé.

SQLite ne rendrait pas automatiquement le composant adapté à plusieurs hôtes, à un partage réseau ou à la production.

## Invariants requis avant implémentation

1. `evidence_id` est une clé primaire ou possède une contrainte UNIQUE en base.
2. L'allocation de la séquence, la lecture du dernier hash, la validation de l'entrée et l'insertion sont réalisées dans une transaction d'écriture unique.
3. Un échec avant COMMIT ne laisse ni séquence consommée ni observation visible.
4. Deux écrivains concurrents ne peuvent pas publier deux entrées pour le même `evidence_id`, ni deux successeurs du même parent.
5. La vérification de chaîne se fait depuis les données persistées ; toute incohérence bloque les nouvelles écritures.
6. Le mode de journalisation et les réglages de synchronisation sont explicités et testés sur le système de fichiers cible.
7. Les chemins de base de données, permissions, liens symboliques, sauvegardes et restauration sont traités comme une frontière de sécurité distincte.

## Schéma logique minimal à évaluer

- `evidence_entries`
  - `sequence INTEGER PRIMARY KEY`
  - `evidence_id TEXT NOT NULL UNIQUE`
  - `previous_hash TEXT NOT NULL`
  - `record_json TEXT NOT NULL`
  - `entry_hash TEXT NOT NULL UNIQUE`
- `journal_metadata`
  - une ligne singleton contenant la version de schéma et le dernier hash attendu, ou une stratégie équivalente dérivée de la dernière entrée.

La conception finale devra définir explicitement l'ordre de verrouillage, la transaction (`BEGIN IMMEDIATE` à évaluer), le comportement BUSY/timeout, les migrations et la récupération après interruption. Le schéma ci-dessus est indicatif, pas une migration prête à exécuter.

## Tests d'acceptation à écrire avant toute activation

- Plusieurs processus ajoutent simultanément des identifiants distincts : toutes les entrées validées sont présentes, séquences uniques et chaîne vérifiable.
- Plusieurs processus ajoutent le même identifiant : exactement une insertion réussit, les autres reçoivent un conflit déterministe.
- Interruption avant COMMIT : aucune entrée partielle visible après réouverture.
- Échec de validation : aucune écriture persistée.
- Base altérée ou chaîne incohérente : lecture et écriture refusées sans réparation silencieuse.
- Base remplacée par un lien symbolique ou placée dans un chemin non autorisé : accès refusé selon la politique retenue.
- Sauvegarde/restauration : intégrité vérifiée avant réouverture en écriture.
- Tests sur les versions Python et systèmes d'exploitation réellement pris en charge.

## Limites et décisions humaines

- SQLite convient d'abord à un seul hôte ; ne pas placer la base sur un système de fichiers réseau sans preuve spécifique.
- Un service partagé multi-hôtes nécessiterait une base serveur (par exemple PostgreSQL/Supabase) avec transactions et contraintes côté serveur, politiques d'accès vérifiées et tests d'intégration dédiés.
- Aucun projet distant, secret, fournisseur, migration, paiement ou accès externe n'est requis ni autorisé par cette proposition.
- Ne pas activer de worker ni annoncer de garantie exactly-once avant les tests reproductibles et une revue indépendante.

## État de validation

- Revue de conception documentaire : effectuée.
- Code runtime : inchangé.
- Tests : aucun exécuté dans cette mission documentaire.
- CI : à vérifier sur le SHA de la PR ; aucune réussite présumée.
