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
- Le validateur applique une allowlist de champs distincte pour chaque collection et rejette les propriétés non déclarées.
- Tous les champs numériques rejettent les booléens et les flottants non finis (`NaN`, `Infinity`, `-Infinity`), y compris lors d'un appel direct à `validate_sales` ; le chargement JSON refuse aussi ces constantes non conformes au standard.
- Les noms de clés sensibles sont normalisés (casse et séparateurs ignorés) avant comparaison ; les alias courants de secrets, moyens de paiement, coordonnées et données d'identité sont refusés, y compris dans les objets imbriqués.
- Ce contrôle est structurel : il ne détecte pas une donnée personnelle dissimulée dans une valeur de texte libre. Garder les champs `notes`, `terms`, `evidence` et autres valeurs textuelles minimaux, non sensibles et sans contenu client.
- Un refus doit être enregistré avec `opt_out=true` et statut `opted_out`, puis respecté.
- Aucun email, DM, appel, publication, commande ou contrat n'est déclenché par ce module.
- Toute communication externe exige l'approbation explicite du propriétaire au moment de l'action.
- Aucun prix, marge, opportunité ou prospect ne constitue un revenu. Le revenu n'est comptabilisé qu'après vérification indépendante du paiement dans le futur module financier.

## Contrat des champs
Le schéma `schemas/sales.schema.json` documente les champs autorisés et les types attendus. Le validateur Python applique également les allowlists à l'exécution afin qu'un champ inconnu ne puisse pas être ajouté silencieusement au registre.

## Utilisation
```bash
PYTHONPATH=runtime python -m papi_core sales-validate
PYTHONPATH=runtime python -m papi_core sales-report
```

Le rapport est local et en lecture seule. Le registre initial est vide. Les exemples éventuels doivent être fictifs.
