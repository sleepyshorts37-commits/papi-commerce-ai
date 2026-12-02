# Outils commerciaux PAPI

## Périmètre
Le registre local organise prospects, opportunités, offres, pipeline et interactions. Il ne prospecte pas, ne contacte personne, ne publie rien et ne crée aucune commande.

## Données
- Prospect : identifiant interne, nom professionnel, source publique vérifiable, segment, pays, statut, priorité, dernière vérification, opposition et notes non sensibles.
- Opportunité : activité PAPI, besoin observé, valeur et coût estimés en XOF, risque, délai, confiance et statut.
- Offre : référence, activité, prix, coût direct, disponibilité, source fournisseur et conditions. Marge indicative = prix moins coût direct.
- Pipeline : prospect et offre référencés, étape, montant, probabilité et prochaine action.
- Interaction : note interne ou brouillon. Une action externe exige une approbation explicite et une preuve avant d'être marquée envoyée.

## Protection et gouvernance
- Utiliser uniquement des informations professionnelles publiques et nécessaires. Le dépôt étant public, ne jamais inscrire de données clients, coordonnées privées, conversations ou secrets.
- Un refus doit être enregistré avec opt_out=true et statut opted_out, puis respecté.
- Aucun email, DM, appel, publication, commande ou contrat n'est déclenché par ce module.
- Toute communication externe exige l'approbation explicite du propriétaire au moment de l'action.
- Aucun prix, marge, opportunité ou prospect ne constitue un revenu. Le revenu n'est comptabilisé qu'après vérification indépendante du paiement dans le futur module financier.

## Utilisation
PYTHONPATH=runtime python -m papi_core sales-validate
PYTHONPATH=runtime python -m papi_core sales-report

Le rapport est local et en lecture seule. Le registre initial est vide. Les exemples éventuels doivent être fictifs.


## Classement consultatif des opportunités

Le module `runtime/papi_core/sales_scoring.py` classe localement les opportunités déjà enregistrées, sans recherche, écriture, prospection ni action externe. La formule heuristique v1 pondère la marge estimée à 50 %, le délai à 25 % (référence de 30 jours) et la confiance déclarée à 25 %. Les scores et seuils sont des repères de tri non validés comme prévisions de revenu.

Les montants XOF sont exigés en entiers non négatifs ; la confiance doit être finie et comprise entre 0 et 100 ; le délai doit être un entier non négatif. Les statuts terminaux et les marges nulles ou négatives ne sont pas classés comme opportunités actives. Le risque n'est pas quantifié et doit toujours être revu humainement.

Avant toute décision, l'éligibilité au Sénégal, l'absence de frais initiaux, les moyens de paiement, les commissions, les conditions de plateforme et les obligations contractuelles/fiscales doivent être vérifiés séparément. Le résultat conserve human_review_required=true, decision_authority=false et external_actions_enabled=false.

Utilisation Python :

    from papi_core.sales import load_sales
    from papi_core.sales_scoring import rank_opportunities

    report = rank_opportunities(load_sales()["opportunities"])
