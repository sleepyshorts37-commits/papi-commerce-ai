# Archives vérifiables du journal d'audit

## Objectif et périmètre

`runtime/papi_core/audit_archive.py` fournit un format local de snapshot complet du journal JSONL. Il ne réalise ni rotation, ni purge, ni découpage du journal source. L'archive est une copie autonome du journal entier au moment de l'ancrage.

La création exige :
- un journal source lisible et vérifié par `read_events` ;
- un checkpoint déjà publié et dont toute la chaîne d'ancêtres est vérifiable ;
- un checkpoint courant dont le numéro de séquence et le hash de tête correspondent exactement au journal copié ;
- un nouveau répertoire de destination, qui ne doit pas déjà exister.

Aucun adaptateur d'ancrage de production n'est configuré. Le seul adaptateur concret du dépôt reste le stockage mémoire des tests. Cette API n'est donc pas un service d'archivage opérationnel.

## Format d'archive

Le répertoire contient exactement deux fichiers :
- `journal.jsonl` : copie exacte des octets du journal ;
- `manifest.json` : JSON canonique contenant version, identifiant d'archive, date UTC, SHA-256 et taille du journal, nombre d'événements, hashes du premier et du dernier événement, identifiant/digest/séquence du checkpoint.

Le manifeste ne contient ni chemin source, ni contenu d'événement, ni donnée client supplémentaire. Les fichiers sont créés en mode privé 0600 et le répertoire en 0700. Les liens symboliques, fichiers non réguliers, propriétaires inattendus, permissions trop ouvertes, fichiers trop volumineux, clés JSON dupliquées et encodages non canoniques sont refusés.

## API locale

L'appelant fournit un `AnchorClient` déjà configuré avec un adaptateur autorisé :

```python
from pathlib import Path
from papi_core.audit_archive import (
    create_verified_archive,
    verify_archive,
    restore_verified_archive,
)

summary = create_verified_archive(
    Path("data/events.jsonl"),
    Path("private-archives/audit-2026-11-24"),
    anchor_client,
)
verified = verify_archive(
    Path("private-archives/audit-2026-11-24"),
    anchor_client,
)
restored = restore_verified_archive(
    Path("private-archives/audit-2026-11-24"),
    Path("recovery/events.jsonl"),
    anchor_client,
)
```

- `create_verified_archive` vérifie la source, relit et valide la copie exacte, puis lie le manifeste au checkpoint courant.
- `verify_archive` recalcule l'empreinte, vérifie le JSONL complet et retrouve le checkpoint dans la chaîne d'ancrage vérifiée. Une archive ancienne reste vérifiable si son checkpoint demeure un ancêtre présent.
- `restore_verified_archive` vérifie d'abord l'archive, puis restaure vers un chemin absent en mode 0600 et relit le journal restauré. Un chemin existant n'est jamais remplacé ni supprimé.

La restauration crée aussi le fichier de verrouillage local attendu par le lecteur du journal. Le journal source n'est jamais modifié.

Les fichiers restaurés sont d'abord écrits dans un fichier temporaire privé du même répertoire, synchronisés puis fermés avec succès avant publication par lien matériel atomique sans écrasement. Si la fermeture échoue, le lien final n'est pas créé et le temporaire est supprimé lorsque possible. Une interruption pendant l'écriture ne rend donc pas visible un journal final partiel. Le système de fichiers doit prendre en charge les liens matériels ; sinon, la restauration échoue fermé. Un arrêt brutal peut laisser un temporaire caché ; un dossier d'archive contenant un tel résidu ne passe pas la vérification stricte et doit être examiné manuellement. Lorsqu'une suppression de temporaire échoue pendant une restauration, l'écriture ne renvoie pas un succès : elle tente de retirer le lien final qu'elle vient de publier, puis synchronise le parent. Si le temporaire reste présent, une erreur explicite impose une inspection avec `audit-archive-inspect --kind restore-target` ; aucun temporaire n'est promu ou supprimé automatiquement.

## Durabilité locale

Chaque fichier est synchronisé (fsync) avant fermeture. Après création, le code synchronise le répertoire de l'archive puis son répertoire parent afin de persister les deux fichiers et l'entrée du dossier d'archive. Après restauration, il synchronise le répertoire parent après la vérification du journal restauré et la création du fichier de verrouillage. Si la plateforme ne permet pas d'ouvrir un répertoire sans suivre un lien symbolique, ou si la synchronisation échoue, l'opération échoue fermé et la cible nouvellement créée est supprimée lorsque possible.

Ces appels améliorent la durabilité locale face à un crash du processus ou du système, mais ne prouvent pas la persistance matérielle du contrôleur/disque, la réplication, la sauvegarde hors site ni la durabilité d'un stockage distant.

## Lecture de vérification attachée aux descripteurs

`verify_archive` et la vérification préalable à `restore_verified_archive` ouvrent le répertoire parent composant par composant, avec un descripteur conservé pour chaque niveau. Le dossier d'archive est ensuite ouvert relativement au parent épinglé avec `O_NOFOLLOW` et `O_DIRECTORY`. `manifest.json` et `journal.jsonl` sont ouverts relativement au descripteur du dossier, sans re-résoudre leur chemin depuis la racine. La lecture contrôle le type régulier, le propriétaire, les permissions, la taille et la stabilité des métadonnées entre le début et la fin de lecture.

Cette protection empêche qu'un remplacement ultérieur d'un ancêtre par un lien symbolique redirige la vérification vers un autre arbre. Elle ne protège pas contre un acteur qui contrôle le contenu du répertoire déjà ouvert, les permissions, les montages ou le système de fichiers. Elle ne remplace pas la vérification cryptographique du manifeste, du journal et du checkpoint.

## Restauration attachée au descripteur de destination

La restauration ouvre le parent cible composant par composant et conserve son descripteur. Le dernier répertoire doit appartenir au processus courant et ne pas être modifiable par le groupe ou les autres. Le fichier de verrouillage est ouvert relativement à ce descripteur, validé comme fichier régulier privé et vide, puis verrouillé avec flock. Le temporaire, la publication par lien matériel sans écrasement, la relecture des octets, le rollback et le fsync du répertoire utilisent tous le même descripteur ; aucun de ces accès ne re-résout le chemin parent.

Le sidecar .lock peut rester présent après un échec de restauration. Il est volontairement conservé lorsqu'il a été créé : le supprimer alors qu'un autre processus peut déjà l'avoir ouvert risquerait de créer deux inodes de verrou distincts. Un verrou existant n'est réutilisé que s'il est régulier, vide, privé et appartient au processus courant.  Une destination déjà présente n'est jamais remplacée.

Si une restauration échoue après publication, le rollback tente de retirer la destination via le même descripteur puis de synchroniser le parent. Toute erreur de suppression, de déverrouillage/fermeture ou de synchronisation est remontée comme un rollback incomplet ; l'appelant doit inspecter la destination et le sidecar avant toute nouvelle tentative. Le programme ne présente jamais un rollback non confirmé comme réussi. Le fichier .lock peut rester présent et ne doit pas être supprimé automatiquement, afin de ne pas créer deux inodes de verrou concurrents.

La garantie suppose que les répertoires ancêtres sont des emplacements de confiance et ne protège pas contre un processus de même UID qui peut modifier le répertoire déjà ouvert ou le système de fichiers. Les plateformes sans primitives dir_fd, O_NOFOLLOW, O_DIRECTORY ou lien matériel échouent fermé.

## Création attachée aux descripteurs

La création ouvre le parent du journal source composant par composant et lit le fichier relativement au descripteur épinglé. Elle ouvre ensuite le parent de destination, vérifie son propriétaire et refuse les répertoires modifiables par le groupe ou les autres. Le dossier d'archive est créé par `mkdir(dir_fd=...)`, ouvert avec `O_NOFOLLOW | O_DIRECTORY`, puis les deux fichiers sont écrits dans des temporaires privés et publiés par lien matériel relativement au descripteur du dossier.

La synchronisation du parent après `mkdir`, du dossier après écriture, puis du parent après publication est effectuée sans re-résoudre les chemins. La vérification finale relit manifeste et journal via le descripteur d'archive déjà ouvert. Le rollback supprime uniquement les entrées attendues relativement à ce même descripteur et ne retire le dossier que si son identité inode correspond encore au descripteur épinglé. Si le rollback ne peut pas être prouvé complet, l'opération signale qu'une inspection manuelle est nécessaire ; aucun temporaire ambigu n'est promu ou supprimé automatiquement.

La protection suppose que les ancêtres et le système de fichiers restent des emplacements de confiance. Un processus de même UID qui contrôle le répertoire déjà ouvert demeure hors du modèle de menace. Les plateformes sans ouvertures relatives, création/suppression par descripteur, liens matériels ou synchronisation de répertoire échouent fermé.

## Tests et limites

`tests/test_audit_archive.py` couvre la création, la vérification, le checkpoint périmé, l'absence d'ancrage, la collision de destination, l'altération des octets, les clés dupliquées du manifeste, les liens symboliques, la restauration et la vérification d'une archive après un checkpoint plus récent.

Ces tests utilisent uniquement un adaptateur mémoire en processus. Ils ne prouvent pas la durabilité d'un stockage distant, la rétention WORM, la sauvegarde hors site, la restauration après sinistre ou la protection contre un administrateur qui contrôle à la fois le journal et le stockage d'ancrage.

Aucune suppression du journal source, aucun transfert réseau, aucun chiffrement par clé secrète et aucune rotation automatique ne sont implémentés. Les archives contiennent le journal complet : elles doivent rester dans un stockage privé, chiffré au niveau du système ou du volume selon la politique retenue. Ne jamais les committer dans le dépôt public.

## Statut

Prototype local codé ; tests CI à confirmer sur le SHA de la PR. Aucun fournisseur externe, compte, worker, scheduler ou processus permanent n'est configuré. Une revue indépendante et un adaptateur de stockage autorisé restent requis avant toute utilisation opérationnelle.


## Inspection après interruption

Commandes locales en lecture seule :

    PYTHONPATH=runtime python -m papi_core audit-archive-inspect private-archives/audit-2026-11-26 --kind archive-directory
    PYTHONPATH=runtime python -m papi_core audit-archive-inspect recovery/events.jsonl --kind restore-target

- **structurally_complete_unverified** signifie que seuls manifest.json et journal.jsonl sont présents et que leurs métadonnées locales respectent les limites. Ce statut ne vérifie pas les empreintes, le contenu JSONL ni l'ancrage.
- **incomplete** indique un fichier attendu manquant, une entrée supplémentaire ou un temporaire orphelin.
- **temporary_candidates_review_required** indique qu'un fichier correspondant au motif temporaire de la cible existe à côté du chemin de restauration absent.
- **unsafe_archive_directory**, **unsafe_archive_path** et les entrées non régulières signalent un chemin qui ne doit pas être suivi ou modifié.
- **scan_limit_exceeded** signifie que l'inventaire a atteint sa limite de 4096 entrées ; aucune conclusion d'exhaustivité n'est permise.

Le chemin parent est ouvert composant par composant avec des descripteurs relatifs et `O_NOFOLLOW` à chaque niveau. Les opérations suivantes restent attachées aux descripteurs déjà ouverts : remplacer ensuite un ancêtre par un lien symbolique ne redirige pas l'inspection. Cette protection réduit la fenêtre TOCTOU du parcours du chemin, sans protéger contre un acteur qui contrôle les répertoires eux-mêmes.

L'inspection n'ouvre pas le contenu des temporaires. Elle ne les promeut, ne les renomme et ne les supprime jamais. Un temporaire n'est pas accompagné d'une preuve indépendante de son contenu attendu ; sa taille ou son nom ne suffisent donc pas à le restaurer. Préserver les éléments pour une revue humaine. Si l'archive source est intacte, restaurer vers un nouveau chemin absent avec restore_verified_archive, après vérification cryptographique par un AnchorClient autorisé.

Le rapport **structurally_complete_unverified** reste volontairement distinct du résultat verify_archive : seule cette dernière fonction valide le manifeste, les octets du journal, la chaîne d'événements et le checkpoint.


## Matrice d'injection de pannes locale

La suite `tests/test_audit_archive.py` ajoute des scénarios déterministes qui distinguent les étapes de préparation, publication, vérification et rollback :

- **Création interrompue pendant l'écriture** : une écriture partielle suivie d'une erreur ne publie pas de journal partiel et le temporaire est retiré lorsque le nettoyage fonctionne.
- **Nettoyage temporaire impossible pendant la création** : la création échoue ; le répertoire incomplet et le temporaire restent disponibles pour inspection en lecture seule.
- **Rollback de création incomplet** : si la suppression du journal déjà publié échoue après une erreur de publication du manifeste, l'opération remonte une erreur explicite et préserve le fichier résiduel pour inspection.
- **Vérification post-publication impossible pendant la restauration** : la destination nouvellement publiée est retirée lorsque le rollback fonctionne ; le sidecar de verrouillage reste conservé.

Ces scénarios vérifient le comportement du code face à des exceptions injectées. Ils ne simulent pas une coupure d'alimentation, un crash noyau, une panne matérielle, un contrôleur de stockage ou les garanties d'un système de fichiers distant. Un résidu conservé après un rollback incomplet doit être examiné manuellement ; l'inspecteur ne le promeut ni ne le supprime.
