# Mission 215 — Cadre de comparaison économique des opportunités

**Date : 6 décembre 2026**  
**Statut : spécification documentaire proposée ; aucun moteur de décision n'est implémenté par ce document.**  
**Périmètre : comparaison consultative, sans inscription, contact, candidature, publication, achat ni paiement.**

## 1. Constat sur l'état du dépôt

La branche `main` contient le registre commercial local décrit dans [SALES-TOOLS.md](SALES-TOOLS.md), avec des opportunités en XOF, un coût estimé, un risque, un délai et un niveau de confiance. Le rapport commercial existant est local et en lecture seule.

À la date de cette mission, le fichier `runtime/papi_core/sales_scoring.py` n'existe pas sur `main`. Le classement commercial présenté dans des rapports précédents ne doit donc pas être considéré comme une capacité livrée dans la branche principale. La présente PR ne prétend pas l'implémenter.

## 2. Familles à comparer

| Famille | Exemple de revenu | Contrôles spécifiques |
|---|---|---|
| Affiliation / promotions | Commission sur vente validée | Pays admis, règles de promotion, attribution, annulation, seuil et frais de paiement |
| Freelance / développement | Rémunération d'un livrable ou d'une mission | Pays admis, compétences réelles, frais de plateforme, modalités contractuelles et paiement |
| Services numériques | Prix d'une prestation | Coût de réalisation, périmètre, support, responsabilité et capacité réelle |
| Concours / récompenses | Prix annoncé | Éligibilité, gratuité réelle, règles, fiscalité éventuelle et preuve de remise |

Une récompense aléatoire ou un prix de concours ne doit pas être assimilé à un revenu récurrent.

## 3. Champs minimaux d'une fiche d'opportunité

Chaque fiche doit conserver, si disponible :

- identifiant interne et famille ;
- nom du programme et URL de la source primaire ;
- date de consultation et date d'expiration connue ;
- pays admissibles et preuve de l'admissibilité du Sénégal ;
- coût obligatoire initial, coût récurrent, frais de retrait et devise ;
- rémunération brute, base de calcul et conditions de validation ;
- annulations, remboursements, seuil de paiement et délai annoncé ;
- moyen de paiement et preuve de sa disponibilité pour le bénéficiaire au Sénégal ;
- temps estimé, compétences requises et hypothèses ;
- obligations contractuelles, restrictions et risques ;
- niveau de preuve pour chaque affirmation ;
- statut de qualification et blocages ;
- décision humaine, décideur et date, si une décision existe.

Ne jamais stocker de coordonnées privées, identifiants de compte, documents personnels, secrets ou informations bancaires.

## 4. Calculs comparables

Tous les montants doivent être ramenés en XOF avec le taux, la source et la date explicitement enregistrés. Si le taux ou les frais sont inconnus, le résultat net reste « non calculable » plutôt que d'utiliser une estimation silencieuse.

Pour une période d'analyse définie :

`Contribution nette estimée = rémunération brute admissible - coûts directs - frais de plateforme - frais de paiement - coûts de change - autres coûts obligatoires`

`Taux horaire net estimé = contribution nette estimée / heures de travail estimées`

Ne calculer un taux horaire que si les deux termes sont connus et si les heures sont strictement positives. Les impôts et obligations fiscales non évalués doivent apparaître comme réserve, pas être supposés nuls.

Pour l'affiliation, la rémunération brute doit être calculée sur la base contractuelle réellement publiée (par exemple hors livraison si les conditions l'indiquent), et non sur le panier supposé. Les commandes annulées ou non validées ne sont pas des commissions acquises.

Pour les concours, afficher séparément la valeur nominale du prix et sa probabilité. Ne pas calculer une valeur attendue lorsque la probabilité n'est pas publiée ou vérifiable. Les frais d'entrée, d'achat, de déplacement ou de livraison rendent l'opportunité non conforme au filtre strict « 0 FCFA initial » tant qu'ils sont obligatoires.

## 5. Portes éliminatoires — avant tout classement

Une opportunité ne peut pas être déclarée admissible si l'un des points suivants est inconnu ou négatif :

1. Éligibilité explicite du Sénégal, issue d'une source primaire actuelle.
2. Absence de paiement, dépôt, achat, abonnement ou dépense obligatoire avant revenu.
3. Conditions de rémunération et de validation accessibles.
4. Modalités de retrait, frais, seuil et moyen de paiement compatibles avec le Sénégal.
5. Identité de l'opérateur et conditions contractuelles suffisamment identifiables.
6. Absence de violation des règles de plateforme, de la loi ou des droits de tiers.
7. Compétences, capacité de livraison et disponibilité réalistes.

Statuts recommandés : `discovered`, `evidence_incomplete`, `blocked`, `eligible_for_human_review`, `rejected`, `expired`. Aucun de ces statuts n'autorise une action externe.

## 6. Niveau de preuve

- **A — primaire vérifiée :** règle publiée par l'opérateur ou source institutionnelle, datée et directement applicable.
- **B — primaire déclarative :** affirmation de l'opérateur non corroborée indépendamment.
- **C — secondaire :** source tierce identifiable, à confirmer par une source primaire.
- **U — inconnue :** aucune preuve suffisante.

Une page marketing ne prouve ni solvabilité, ni paiement passé, ni demande réelle, ni conformité réglementaire. Archiver la date de consultation et les contradictions. Ne pas transformer une auto-déclaration en fait indépendamment vérifié.

## 7. Application au dossier Garmi'Marketing

Le dossier de la PR #391 reste `pending_due_diligence`. La contradiction du seuil de paiement (5 000 FCFA dans plusieurs pages et les conditions générales, 2 000 FCFA dans une autre page) empêche de considérer les modalités de retrait comme cohérentes. Les identités juridiques complètes, la conformité des produits et les paiements réellement effectués restent à vérifier.

En conséquence :
- ne pas intégrer une commission comme revenu ;
- ne pas supposer le seuil le plus favorable ;
- ne pas promouvoir ni recommander les produits ;
- ne pas s'inscrire ni contacter l'opérateur dans le cadre de cette mission ;
- conserver la piste bloquée jusqu'à résolution documentée et revue humaine.

## 8. Gouvernance

Ce cadre est consultatif. Il ne déclenche aucune action, ne crée aucun prospect et ne reconnaît aucun revenu. Les revenus restent comptabilisés uniquement après preuve indépendante d'encaissement selon le registre financier.

Toute évolution vers un calcul automatique devra inclure des tests sur les valeurs manquantes, les nombres non finis, les devises, les coûts obligatoires, les remboursements, les hypothèses et les données contradictoires. Les résultats devront être reproductibles et accompagnés de leurs sources. Aucun score unique ne doit masquer une porte éliminatoire.

## 9. Prochaine étape

Implémenter, dans une PR séparée, un validateur local de fiches d'opportunité et des calculs déterministes de contribution nette, sans accès réseau ni action externe. Ajouter des tests couvrant les cas limites et documenter les champs non calculables. La qualification réelle des programmes restera une tâche de recherche fondée sur des sources primaires datées et une revue humaine.

## 10. Limites de cette mission

Aucun code runtime, test automatisé, connexion externe ou compte n'a été modifié ou utilisé. Aucun programme n'a été rejoint, aucune candidature soumise, aucun client contacté, aucun contenu publié, aucun achat ou paiement réalisé. Aucun agent, worker permanent ou scheduler de production n'a été activé.
