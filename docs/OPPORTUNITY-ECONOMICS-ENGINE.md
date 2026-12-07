# Calculateur économique des opportunités — Mission 216

## Périmètre
Le module `papi_core.opportunity_economics` calcule localement une contribution nette estimée en XOF et un taux horaire. Il ne consulte aucune source externe, ne crée aucun dossier commercial et ne déclenche aucune action.

## Entrées requises
Tous les montants sont obligatoires et doivent être des entiers XOF non négatifs :
- `gross_revenue_xof`
- `direct_cost_xof`
- `platform_fee_xof`
- `payout_fee_xof`
- `fx_fee_xof`
- `other_mandatory_cost_xof`

`hours` doit être un nombre fini strictement positif. Un champ de coût inconnu doit rester non calculable : il ne faut pas le remplacer par zéro.

## Calculs
`total_cost_xof` est la somme des cinq postes de coûts. La contribution nette estimée est le revenu brut moins ce total. Le taux horaire net est la contribution divisée par les heures, arrondie à deux décimales.

Le résultat conserve les contributions négatives. La rentabilité affichée est avant taxes non évaluées. Les taxes ne sont jamais implicitement considérées nulles.

## Limites et gouvernance
- Les montants doivent déjà être convertis en XOF par une procédure distincte qui conserve taux, source et date.
- Le module ne vérifie ni l'éligibilité Sénégal, ni les conditions contractuelles, ni l'admissibilité d'une commission.
- Un calcul positif ne prouve ni une vente, ni un paiement, ni une opportunité exploitable.
- Aucun score global, classement ou décision d'approbation n'est produit.
- Aucune connexion réseau, inscription, candidature, publication, commande ou paiement n'est effectué.
- La revue humaine et les preuves primaires datées définies dans `MISSION-215-OPPORTUNITY-ECONOMICS.md` restent obligatoires.
