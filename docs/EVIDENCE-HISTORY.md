# Journal historique des preuves commerciales — Mission 223

## Portée

La PR ajoute un journal local JSON Lines append-only à chaîne SHA-256. Chaque entrée conserve l'observation validée, son numéro de séquence, le hash précédent et son propre hash. Une observation ultérieure ne remplace pas la précédente.

## Utilisation

- `append_observation(path, record)` valide puis ajoute une observation.
- `verify_history(path)` relit toutes les lignes et vérifie séquence, chaînage, schéma et intégrité.
- Les identifiants d'observation sont uniques dans un journal.
- Une ligne finale incomplète, une altération ou un doublon entraîne un rejet.

## Limites de sécurité

Ce mécanisme détecte certaines altérations accidentelles ou non coordonnées ; il ne constitue pas une preuve cryptographique d'auteur. Un acteur capable de réécrire tout le fichier peut recalculer la chaîne. Le module est prévu pour un rédacteur unique : aucune garantie de concurrence multi-processus n'est fournie. Pas de chiffrement, signature, réseau, synchronisation distante, sauvegarde ou contrôle d'accès. Les sauvegardes et permissions du système de fichiers restent à définir avant tout usage sensible.

Le journal n'est pas une base de données transactionnelle et ne doit pas être exposé à un worker permanent. Aucune preuve n'est réputée confirmer un paiement réel.

## Validation

Quatre tests sont ajoutés : append sans écrasement, identifiant dupliqué, altération et ligne finale incomplète. Leur exécution reste à confirmer par GitHub Actions.
