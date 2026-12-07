# Mission 216 — Calculateur économique déterministe

**Date : 7 décembre 2026**  
**Statut : code et tests ajoutés sur une branche dédiée ; validation CI à confirmer.**

## Changements
- Ajout de `runtime/papi_core/opportunity_economics.py`.
- Calcul des coûts obligatoires, contribution nette estimée et taux horaire.
- Rejet des champs manquants, montants négatifs, booléens, montants XOF fractionnaires et heures nulles/non finies.
- Conservation des résultats négatifs et mention explicite des taxes non évaluées.
- Aucun réseau ni effet externe.

## Tests ajoutés
Dix tests couvrent calcul positif, résultat négatif, revenu nul, coût manquant, types invalides, heures non finies et heures décimales.

## Vérification
Les tests locaux n'ont pas été exécutés dans cette session. La CI GitHub doit confirmer le résultat sur le commit de cette branche.

## Limites
Ce calculateur ne qualifie pas les sources, l'éligibilité au Sénégal, les frais inconnus ou les conditions contractuelles. Il ne reconnaît aucun revenu encaissé et ne classe aucune opportunité.

## Suite
Ajouter un validateur de fiche de preuve par champ (source primaire, date, pays, devise, frais, seuil et délai de paiement), puis intégrer le calcul au rapport commercial uniquement après tests et revue.
