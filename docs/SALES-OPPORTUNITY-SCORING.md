# Classement consultatif des opportunités commerciales

## Périmètre

Le module runtime/papi_core/sales_scoring.py fournit un classement déterministe et local des opportunités déjà présentes dans le registre. Il ne recherche aucune opportunité, ne contacte personne, ne modifie pas data/sales.json, ne crée aucune offre et ne déclenche aucune action externe.

## Modèle heuristique v1

Le score sur 100 combine trois composantes :

- Marge estimée (50 %) : max(0, valeur - coût) / valeur, plafonné à 100 % ; score nul si la valeur ou la marge est nulle ou négative.
- Délai estimé (25 %) : 100 × 30 / (30 + jours), avec 30 jours comme référence.
- Confiance déclarée (25 %) : confidence_pct, comprise entre 0 et 100.

Le résultat est arrondi à deux décimales. Les seuils high (70 et plus), medium (40 à moins de 70) et low (moins de 40) sont des repères de tri, pas des niveaux de rentabilité validés.

Les montants XOF doivent être des nombres entiers non négatifs. Le délai doit être un entier non négatif. Les booléens, valeurs non numériques et nombres non finis sont rejetés. Le classement est limité à 1 000 opportunités par appel.

## Limites et contrôles humains obligatoires

Le modèle ne quantifie pas le risque et ne dispose pas des champs nécessaires pour établir :

- l'éligibilité effective au Sénégal ;
- l'absence de frais initiaux ;
- la disponibilité d'un moyen de paiement utilisable ;
- les commissions, frais de plateforme et conditions d'utilisation ;
- les obligations fiscales, contractuelles ou réglementaires.

Ces vérifications restent bloquantes avant tout choix commercial. Un score élevé ne signifie ni approbation, ni engagement, ni prévision de revenu. Les statuts existants ne sont jamais modifiés. Les opportunités rejetées, gagnées ou perdues ne sont pas classées comme opportunités actives.

Chaque résultat porte human_review_required=true, decision_authority=false et external_actions_enabled=false. Le risque exige toujours une revue humaine, même si un texte de risque est présent.

## Utilisation depuis Python

    from papi_core.sales import load_sales
    from papi_core.sales_scoring import rank_opportunities

    report = rank_opportunities(load_sales()["opportunities"])
    print(report)

Le module n'expose pas de commande d'exécution commerciale. Le rapport est consultatif et en lecture seule. Aucun revenu n'est reconnu par ce classement.
