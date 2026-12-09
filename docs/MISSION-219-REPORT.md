# Mission 219 — Validation numérique stricte du registre commercial

## Objectif
Empêcher les montants XOF fractionnaires, booléens ou non finis, ainsi que les pourcentages NaN/Infinity, d'entrer dans le registre commercial local.

## Changements
- Ajout de validateurs dédiés pour les montants XOF et les pourcentages.
- Montants XOF : entiers Python non booléens et non négatifs uniquement.
- Pourcentages : nombres finis, non booléens, compris entre 0 et 100.
- Application aux opportunités, offres et éléments du pipeline.
- Ajout de quatre tests de régression : montant fractionnaire, booléen, pourcentage NaN et montant d'opportunité Infinity.

## Validation
- Tests locaux : non exécutés dans cette session.
- GitHub Actions sur le commit final : à vérifier après création de la PR.
- La validation doit être confirmée par le workflow CI ; aucun résultat n'est présumé.

## Limites
- Aucun calcul de rentabilité ou revenu réel ajouté.
- Aucun appel réseau, prospect, contact, publication ou action commerciale.
- Aucun secret, compte externe, paiement ou dépense.
- Aucun changement sur main ; PR brouillon, sans fusion.
