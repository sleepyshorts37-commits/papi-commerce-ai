# Contrat de preuve commerciale — proposition v1

## Statut

Spécification documentaire proposée. Aucun registre de preuves ni moteur de décision n'est implémenté par ce document. Les opportunités restent soumises à une revue humaine.

## Objectif

Séparer explicitement les affirmations commerciales, leurs sources et leur niveau de vérification. Une commission annoncée par un opérateur ne doit pas être confondue avec un paiement observé ; une page accessible ne prouve pas l'éligibilité d'un résident sénégalais.

## Modèle d'une preuve

Chaque preuve future devra contenir au minimum :

- `evidence_id` : identifiant interne stable, sans donnée personnelle.
- `subject_id` : identifiant de l'opportunité ou du champ documenté.
- `claim_type` : catégorie contrôlée (eligibility, initial_cost, commission, fees, payout_method, payout_threshold, payout_delay, legal_identity, product_compliance, terms).
- `claim_value` : valeur déclarée, conservée comme donnée non fiable ; ne jamais y placer de secret ni de donnée personnelle.
- `source_url` : URL publique exacte, HTTPS de préférence.
- `source_publisher` : éditeur de la source.
- `source_kind` : official_terms, official_help, official_page, regulator, independent_secondary.
- `observed_at` : date ISO 8601 UTC de consultation.
- `valid_until` : date facultative de réexamen ; une preuve expirée ne vaut pas preuve actuelle.
- `verification_status` : un des statuts ci-dessous.
- `review_note` : explication courte, sans contenu confidentiel.

## Statuts de preuve

| Statut | Sens |
|---|---|
| `unverified` | Affirmation collectée, source ou contenu non contrôlé |
| `source_confirmed` | La source citée publie effectivement l'affirmation |
| `independently_corroborated` | Une source indépendante concordante a été examinée |
| `contradicted` | Une source pertinente contredit l'affirmation |
| `expired` | La preuve dépasse sa date de validité ou doit être réactualisée |
| `rejected` | Source inadéquate, inaccessible ou non pertinente |

Ces statuts décrivent la preuve, pas l'opportunité. En particulier, `source_confirmed` signifie uniquement que la source affirme le fait ; cela ne confirme pas que le fait est vrai dans la pratique.

## Règles de décision conservatrices

1. L'absence de preuve n'est jamais interprétée comme une valeur nulle ou comme une réponse positive.
2. Un coût initial inconnu bloque l'admissibilité à un pilote strictement à 0 FCFA.
3. Une éligibilité Sénégal non explicitement établie bloque l'admissibilité.
4. Une méthode de paiement, un seuil ou un délai contradictoire bloque l'estimation ferme des encaissements.
5. Une commission publiée n'est ni un revenu acquis ni une preuve de paiement.
6. Une preuve expirée doit être revérifiée avant utilisation.
7. Les contradictions sont conservées ; elles ne sont pas résolues en choisissant arbitrairement la source la plus favorable.
8. Le calculateur économique ne doit consommer que des hypothèses explicitement sélectionnées et signalées comme telles. Il ne doit pas transformer un statut de source en certitude commerciale.

## Agrégation par opportunité

L'agrégateur futur devra produire, pour chaque critère obligatoire, l'un des états : `supported`, `contradicted`, `missing`, `expired` ou `conflicting`. L'opportunité ne pourra être marquée `eligible_for_human_review` que si tous les critères éliminatoires sont supportés et qu'aucune contradiction ouverte ne touche un critère obligatoire.

Ce statut n'autorise aucune inscription, candidature, communication, achat, publication ou transaction.

## Confidentialité et intégrité

- Le dépôt est public : ne conserver que des URLs et informations publiques strictement nécessaires.
- Ne pas enregistrer de noms de personnes privées, coordonnées, conversations, identifiants de compte, contrats confidentiels ou secrets.
- Ne pas récupérer automatiquement des pages ni appeler des services externes depuis le futur validateur.
- Conserver l'URL exacte, la date d'observation et l'éditeur ; ne pas présenter une capture ou un résumé comme une preuve si l'original n'est plus vérifiable.
- Les modifications futures devront préserver l'historique : une nouvelle observation crée une nouvelle preuve plutôt que d'écraser silencieusement l'ancienne.

## Exemple de qualification — Garmi'Marketing

Le seuil de paiement demeure contradictoire dans les sources précédemment examinées : 5 000 FCFA dans plusieurs pages et 2 000 FCFA sur une autre. Le contrat impose donc de conserver deux preuves distinctes avec leurs URLs et dates ; le critère agrégé doit rester `conflicting`. Aucun seuil unique ne doit être injecté dans une projection de rentabilité tant que la contradiction n'est pas levée.

## Hors périmètre

Cette proposition ne vérifie pas automatiquement les sociétés, la conformité réglementaire des produits, l'éligibilité contractuelle, les paiements réels ni les obligations fiscales. Ces vérifications exigent des sources actuelles et, selon le cas, une revue humaine compétente.
