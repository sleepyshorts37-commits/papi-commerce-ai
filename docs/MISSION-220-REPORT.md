# Mission 220 — Contrat de preuve commerciale

## Réalisation

Ajout de `docs/COMMERCIAL-EVIDENCE-CONTRACT.md`, une spécification documentaire pour tracer les affirmations commerciales par source, date, éditeur, type de source et statut de vérification.

Le contrat distingue explicitement la confirmation qu'une page publie une affirmation de la corroboration indépendante ou de la preuve d'un paiement réel. Il définit les états manquants, expirés et contradictoires et interdit de traiter une donnée inconnue comme zéro.

## Exemple conservé

Le seuil de paiement Garmi'Marketing précédemment documenté (5 000 FCFA sur plusieurs pages, 2 000 FCFA sur une autre) doit rester contradictoire tant que des sources actuelles ne résolvent pas l'écart.

## Validation et limites

- Modification documentaire uniquement ; aucun test Python n'est applicable à ce seul fichier.
- Contrôles GitHub Actions : à vérifier sur le SHA de tête de la PR après son ouverture.
- Aucune collecte automatisée, aucun contact, aucune inscription, candidature ou transaction.
- Aucun secret ou donnée personnelle ajouté.
- Cette mission ne met pas en œuvre de registre ni d'agrégateur logiciel ; la spécification reste proposée.

## Suite recommandée

Implémenter un modèle local append-only et un validateur strict (types, URL, dates, statuts, identifiants, absence de secrets), avec tests unitaires. Puis ajouter une agrégation conservatrice par critère, sans connexion réseau et sans action commerciale.
