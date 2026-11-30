# Plan de réalisation

## Phase 0 — Fondations documentaires
- [x] Vision et activités définies.
- [x] Gouvernance et limites de sécurité documentées.
- [ ] Résoudre les collisions de noms.
- [ ] Valider l'organigramme final.

## Phase 1 — Socle technique minimal
- [x] Registre agents et tâches avec validation.
- [x] Noyau de coordination, audit, machine à états et stockage.
- [x] Le lecteur du journal JSONL rejette les clés JSON dupliquées à tout niveau, y compris dans les détails, sans imposer de re-sérialisation des lignes historiques.
- [x] Le lecteur du journal d'audit applique des limites de taille de fichier, de ligne et de nombre d'événements; les constantes JSON non standard sont refusées.
- [x] Le journal d'audit refuse la réutilisation d'un `event_id` avec un payload sémantique différent, tout en dédupliquant les retries équivalents (horodatage exclu).
- [x] Archives locales complètes du journal : manifeste canonique, empreinte SHA-256, correspondance avec un checkpoint vérifié, restauration vers un chemin absent, publication atomique sans écrasement après fsync et fermeture réussie du temporaire, tests d'écriture/fermeture interrompues et synchronisation fsync des fichiers/répertoires ; aucune rotation ou suppression automatique.
- [x] Inspection en lecture seule des archives incomplètes et des temporaires de restauration ; séparation explicite entre structure locale et vérification cryptographique, sans promotion ni suppression automatique.
- [x] Vérification et restauration des archives via descripteurs de répertoire épinglés et ouvertures relatives `O_NOFOLLOW` ; publication, verrouillage, relecture et `fsync` restent attachés au parent ouvert, et tout échec de suppression ou de synchronisation pendant le rollback est signalé explicitement comme incomplet.
- [x] File d'exécution contrôlée, handlers et worker à exécution désactivée.
- [x] Mémoire partagée locale.
- [x] Planificateur déterministe sans exécution autonome.
- [x] Outils commerciaux locaux : prospects, opportunités, offres, pipeline et interactions.
- [x] Registre financier append-only : recettes vérifiées, dépenses approuvées/payées, remboursements et rapports XOF.
- [x] Moteur commun d'évaluation des six activités PAPI (marge, commission, livraison, trésorerie, risque, délai de recette et coût initial), en lecture seule.
- [x] Contrat d'ancrage externe fournisseur-neutre avec hash SHA-256, CAS, vérification complète des ancêtres avant publication/reprise, rejet du JSON non canonique et des clés dupliquées, horodatage UTC canonique à la seconde, rollback et adaptateur mémoire réservé aux tests ; aucun fournisseur distant configuré.
- [x] Audit CI des dépendances directes et transitives avec pip-audit.
- [x] Contrôle local de posture de sécurité et checklist de préparation au déploiement.
- [ ] Configurer les secrets et permissions d'hébergement après choix explicite du propriétaire.
- [ ] Effectuer une revue indépendante de sécurité et un test d'intrusion avant toute production.
- [ ] Tester un workflow non sensible de bout en bout dans un environnement déployé.

## Phase 2 — Coordination
- [x] Briefing déterministe d'Astou.
- [x] PAPI COMMAND CENTER local en lecture seule.
- [x] PAPI CHAT : socle local de communication interne.
- [x] Contrôle d'accès local : statut actif, permissions déclarées, interdictions et garde-fous globaux.
- [x] Validation documentaire des profils : permissions limitées aux allowlists du registre central et exclusions des permissions interdites (tests CI ; aucun runtime activé).
- [x] Prototype local d'authentification cryptographique HMAC-SHA256, horodatage et anti-rejeu.\n- [x] Ajouter révocation et rotation locales des clés HMAC ; tests de rejet des identités révoquées et des signatures périmées.
- [x] Ajouter un prototype Ed25519, registre public versionné, révocation, rotation et tests unitaires.
- [x] Brancher Ed25519 au contrôle d'accès et au worker ; maintenir HMAC uniquement pour compatibilité transitoire.
- [x] Préparer dans le schéma SQL le registre central de clés publiques et l'anti-rejeu transactionnel partagé.\n- [x] Lier la preuve signée à la tâche et au handler ; vérification avant exécution worker.
- [x] Implémenter un adaptateur runtime Supabase injectable pour vérifier les clés publiques et consommer les nonces via RPC (tests simulés).\n- [ ] Exécuter les tests d'intégration sur un projet Supabase de test et valider les politiques/permissions avant production.
- [ ] Synchroniser mémoire et messages entre instances.
- [ ] Déployer et tester orchestration, scheduler et worker.

## Phase 3 — Première activité commerciale
- [ ] Comparer les opportunités sans frais initiaux.
- [ ] Vérifier éligibilité au Sénégal et moyens de paiement.
- [ ] Choisir une offre et un segment client.
- [ ] Préparer messages, livrables et suivi.
- [ ] Obtenir validation avant les premiers contacts externes.
- [ ] Mesurer les revenus réellement encaissés.

## Phase 4 — Extension
- [ ] PAPI BUSINESS PARTNERS.
- [ ] PAPI SERVICES et PAPI FREELANCE.
- [ ] PAPI AFFILIATION.
- [ ] PAPI MARKET et PAPI DROPSHIPPING.
- [ ] Intégrer les prestataires de paiement après validation de l'éligibilité, des frais, des permissions et des conditions.
- [ ] Mettre en place sauvegardes, rapprochement périodique et séparation des rôles comptables.

## Inspection sûre des archives après interruption
- [x] Inventorier les entrées et temporaires en lecture seule avec limites de taille et de nombre.
- [x] Parcourir les chemins parents par descripteurs relatifs avec `O_NOFOLLOW` à chaque composant pour réduire les courses de remplacement d'ancêtres.
- [x] Lire la source et créer/vérifier une archive via descripteurs épinglés, `dir_fd`, publication sans écrasement, synchronisation et rollback attachés au même répertoire.
- [x] Une suppression de temporaire échouée après publication de restauration est signalée explicitement ; le lien final nouvellement créé est retiré lorsque possible et les temporaires résiduels restent inspectables sans récupération automatique.
- [x] Ajouter des tests d'injection de pannes pour écriture partielle de création, temporaire orphelin, rollback de création incomplet et échec de validation après publication de restauration ; les résidus sont conservés pour inspection.
- [ ] Valider les scénarios de crash/panne d'alimentation sur des systèmes de fichiers représentatifs avant toute affirmation de durabilité opérationnelle.

## Mise en service
Un composant est opérationnel uniquement si code/configuration, accès autorisés, test reproductible, journaux et procédure d'arrêt sont présents.

## Statut
Fondations de code et documentation présentes. Le worker vérifie les identités Ed25519 en mode local par défaut, ou via un adaptateur Supabase explicitement injecté. Le schéma et l'adaptateur partagés sont codés et testés par simulation, mais aucun projet distant n'est configuré et aucune migration n'est exécutée. Aucun agent autonome, worker permanent, scheduler déployé, boutique, prospection externe ou paiement automatisé n'est actif. Aucun modèle IA n'est connecté à ce stade.
