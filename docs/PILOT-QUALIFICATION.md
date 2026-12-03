# Cadre de qualification des pilotes commerciaux

**Statut :** proposition documentaire ; aucune opportunité réelle évaluée et aucun pilote autorisé.

## Objectif

Comparer les trois familles de pilotes sans prospecter, s'inscrire, publier, acheter, participer ni engager PAPI. Le cadre complète le classement consultatif de `sales_scoring.py` : il constitue une porte de qualification distincte, pas un score de rentabilité ni une décision automatique.

## Règles éliminatoires

Une opportunité reste `blocked` tant que l'un des points suivants est inconnu ou non prouvé :

1. **Éligibilité Sénégal :** pays de résidence accepté, restrictions territoriales et éventuelles exigences d'identité clairement documentées par une source officielle.
2. **Coût initial nul :** aucun paiement, dépôt, abonnement, achat minimum, publicité, crédit API payant ou frais obligatoires avant revenu. Un coût incertain n'est pas assimilé à zéro.
3. **Paiement :** méthode réellement accessible depuis le Sénégal, devise, seuil minimum, frais, calendrier et éventuelles exigences de compte vérifiés.
4. **Conditions :** activité autorisée, droits d'utilisation, règles anti-spam, restrictions de revente et conditions de sortie compatibles.
5. **Risque :** absence d'obligation contractuelle non approuvée, de promesse de résultat, de transfert de droits ou d'accès à un environnement client.
6. **Preuves :** chaque affirmation déterminante possède une URL officielle, une date de consultation et un extrait ou une référence précise.

Une seule condition éliminatoire non satisfaite interdit le passage à `eligible_for_human_review`.

## Grille de preuve

Chaque pilote doit être documenté avec les champs suivants :

| Champ | Valeur attendue |
|---|---|
| `pilot_type` | `voucher`, `freelance` ou `contest` |
| `opportunity_id` | Identifiant interne non sensible |
| `provider_name` | Nom public de l'organisateur ou de la plateforme |
| `official_source_url` | Page officielle des conditions |
| `checked_at` | Date UTC de vérification |
| `senegal_eligibility` | `yes`, `no`, `unknown` |
| `upfront_cost_xof` | Entier ; zéro uniquement si prouvé |
| `payment_method` | Moyen et preuve d'accessibilité |
| `payout_threshold` | Seuil et devise, ou `unknown` |
| `payout_timing` | Délai documenté, ou `unknown` |
| `commission_or_reward` | Montant/formule et conditions |
| `platform_terms_status` | `verified`, `incompatible`, `unknown` |
| `contract_risk` | `low`, `review_required`, `prohibited` |
| `evidence_confidence` | `high`, `medium`, `low` |
| `human_decision` | `pending`, `approved_for_next_step`, `rejected` |

Ne jamais stocker de pièce d'identité, coordonnées privées, données bancaires, conversation client ou secret dans le dépôt public.

## Critères propres aux pilotes

### Promotions et vouchers

- Vérifier que le programme autorise explicitement l'apport d'affaires ou l'affiliation.
- Vérifier si la remise est destinée à l'utilisateur final et si sa transmission/revente est interdite.
- Documenter attribution, annulation, retour, fraude, commission et délai de validation.
- Rejeter toute stratégie fondée sur l'achat-revente de codes lorsque les conditions ne l'autorisent pas.

### Freelance et développement logiciel

- Vérifier que la plateforme accepte les résidents du Sénégal et les modalités de vérification d'identité.
- Distinguer les missions réellement exécutables par le titulaire du compte de celles exigeant une personne, une licence ou une présence locale.
- Évaluer périmètre, compétences, livrables, propriété intellectuelle, confidentialité, révisions, échéance et paiement avant toute candidature.
- Aucune candidature, acceptation de contrat, promesse de délai ou accès client n'est autorisé par ce cadre.

### Concours et récompenses

- Vérifier pays admissibles, âge, période, frais d'entrée, achat obligatoire, règles de participation et méthode de remise du prix.
- Exclure les concours payants, les mécanismes assimilables à un jeu d'argent et toute participation nécessitant une fausse identité.
- La valeur annoncée d'un prix n'est pas un revenu ; seule une récompense effectivement reçue et vérifiée pourra être rapprochée du registre financier.

## Statuts de décision

- `discovered` : piste non vérifiée.
- `evidence_incomplete` : une ou plusieurs preuves manquent.
- `blocked` : condition éliminatoire inconnue, non satisfaite ou incompatible.
- `eligible_for_human_review` : toutes les preuves minimales sont présentes ; revue humaine encore obligatoire.
- `approved_for_next_step` : autorisation humaine limitée à l'étape explicitement décrite ; ne vaut jamais autorisation de paiement, contact ou contrat.
- `rejected` : piste écartée avec motif non sensible.

Aucun statut ne déclenche une action externe. Les statuts ci-dessus sont une convention documentaire et ne sont pas présentés comme des statuts déjà implémentés dans le registre.

## Ordre de traitement recommandé

1. Étudier d'abord les programmes gratuits d'affiliation/promotions dont les conditions officielles sont accessibles.
2. Étudier ensuite les plateformes freelance avec éligibilité Sénégal et paiement documentés.
3. Examiner enfin les concours gratuits, sans achat obligatoire, dont les règles autorisent explicitement la participation depuis le Sénégal.

Cet ordre est une priorité de recherche, pas un classement de revenus.

## Limites

Les conditions des plateformes changent. Une page officielle doit être recontrôlée avant toute décision. Le score de `sales_scoring.py` reste une heuristique de tri ; il ne remplace ni cette qualification, ni une vérification juridique/comptable, ni l'approbation humaine. Aucun pilote n'est actuellement déclaré opérationnel.
