# Guide d'intégration et de recette

## Flux fonctionnels

| Flux | Exemple | Objet |
|---|---|---|
| ADT | A01 admission | Identité administrative et séjour |
| SIU | S12 notification nouveau RDV | Agenda / rendez-vous |
| ORM | O01 ordre générique HL7 v2 | Requête ou ordre de service |
| ORU | R01 résultat non sollicité | Transmission des observations |

Le profil IHE PAM décrit notamment ITI-30 (gestion de l'identité patient) et ITI-31 (gestion des rencontres/séjours). Les exemples du dépôt ne couvrent pas les événements, options, contrôles et exigences de conformité de PAM.

## Mirth / moteur d'intégration : conception de canal

1. Source : réception HL7 sur un transport explicitement convenu et sécurisé. Le framing MLLP n'apporte pas de chiffrement ni d'authentification.
2. Validation : structure, version, profil, contrôles d'identité et règles de routage ; quarantainer les rejets.
3. Transformation : versionner les mappings, conserver la traçabilité et les références métier.
4. Destination : acheminer vers le système cible autorisé ; gérer temporisation, reprise et surveillance.
5. ACK : produire AA après les contrôles et le traitement convenus, AE/AR selon le contrat d'interface. MSA-2 reprend le MSH-10 original. Le CLI génère uniquement une trame d'exemple dans le mode applicatif ; il ne valide pas la persistance, ne gère pas le mode enhanced ACK et un code AA n'atteste aucune livraison.

## Checklist de recette

| Test | Résultat attendu |
|---|---|
| Message nominal | Structure et champs requis selon profil |
| ACK | Identifiant MSA-2 corrélé au message initial |
| Doublon / reprise | Idempotence durable avec clé de corrélation définie |
| Erreur de syntaxe | Rejet contrôlé, diagnostic sans dévoilement de données sensibles |
| Identité ambiguë | Blocage/revue métier, pas de rapprochement automatique |
| Perte de transport | Reprise et réconciliation côté émetteur/récepteur |
| Mapping FHIR | Validateur officiel et vérification métier des ressources |
| Journalisation | Accès limité, rétention, minimisation et audit |

Dans un environnement de santé réel, vérifier le cadre réglementaire, les habilitations, l'hébergement, la protection des données de santé, la réconciliation et les profils nationaux applicables. L'outil n'est pas destiné à une utilisation clinique.

Références : [IHE ITI-30](https://profiles.ihe.net/ITI/TF/Volume2/ITI-30.html), [IHE ITI-31](https://profiles.ihe.net/ITI/TF/Volume2/ITI-31.html).
