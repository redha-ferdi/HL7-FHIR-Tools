# HL7 & FHIR Tools | Redha Ferdi

<!-- pinkred:identity:start -->
**pinkred Healthcare Interoperability Lab — Redha Ferdi**

*Architecture SI santé · Interopérabilité, intégration et sécurité*
<!-- pinkred:identity:end -->

Interopérabilité des SI de santé • HL7 v2.5 • FHIR R4 • IHE PAM • Intégration applicative

Ce laboratoire valorise mon expérience d'intégration de systèmes métiers dans la santé : ADT, SIU, ORM, ORU, intégration HL7 et orchestration d'interfaces dans des environnements critiques.

Il propose un parseur **de sous-ensemble** HL7 v2.5/2.5.1, des acquittements ACK simples et une conversion illustrative vers des ressources FHIR R4. Aucun message de production ni donnée de santé réelle ne figure dans le dépôt. Tous les exemples sont synthétiques.

## Fonctionnalités

| Outil | Périmètre |
|---|---|
| Inspecteur HL7 | Types ADT, SIU, ORM, ORU ; identification du message et des segments |
| ACK applicatif | Codes AA, AE, AR et corrélation MSA-2 / MSH-10 |
| Mapping ADT A01 | Patient et Encounter |
| Mapping ORU R01 | Patient et Observation (OBX NM/ST simples) |
| MLLP | Lecture de messages encadrés et génération de trames locales, sans écoute réseau |
| IHE PAM / Mirth | Guide d'intégration, flux, contrôle et recette |
| Tests | Parsing, conversion, cas d'erreur, ACK et export JSON |

## Démarrage

Python 3.10+ ; bibliothèque standard uniquement.

```bash
python src/hl7_tools.py inspect samples/adt-a01.hl7
python src/hl7_tools.py ack samples/adt-a01.hl7 --output ack.hl7
python src/hl7_tools.py fhir samples/adt-a01.hl7 --output adt-bundle.json
python src/hl7_tools.py fhir samples/oru-r01.hl7 --output oru-bundle.json
python -m unittest discover -s tests -v
```

Les résultats de démonstration sont disponibles dans [examples/](examples/). Les exports existants ne sont pas écrasés.

## Architecture d'intégration

```mermaid
flowchart LR
 HIS[SI hospitalier] -->|ADT / SIU / ORM| INT[Moteur d'intégration]
 LIS[Laboratoire] -->|ORU| INT
 INT --> CHECK[Validation et transformation]
 CHECK --> FHIR[Bundle FHIR]
 CHECK --> ACK[Acquittement applicatif]
 ACK --> HIS
 ACK --> LIS
```

Ce schéma est conceptuel : la validation métier et la persistance doivent précéder un ACK positif en production. L'outil local ne persiste pas de patient, n'envoie aucune donnée à un serveur et ne constitue pas un moteur Mirth ni une implémentation complète d'IHE PAM.

## Documentation

- [Mapping HL7 → FHIR](docs/mapping.md)
- [Intégration IHE PAM / Mirth et recette](docs/integration.md)
- [Jeux de messages fictifs](samples/)

## Limites

Il ne s'agit pas d'une validation HL7 complète ou d'une certification FHIR/IHE. Les répétitions complexes, groupes, extensions, nomenclatures, fuseaux horaires partiels, codages spécialisés et profils nationaux ne sont pas implémentés. Ne pas utiliser pour des décisions cliniques ou des données réelles sans qualification, validation par un validateur FHIR officiel, revue métier et sécurité.

**Redha Ferdi — Infrastructure & Operations / Healthcare Interoperability / Cybersecurity**

## Interface de démonstration

[Ouvrir le tableau de bord](dashboard/index.html) en local après téléchargement du dépôt (double-clic sur le fichier HTML). Aucun serveur, compte, dépendance externe ni accès réseau requis. Les indicateurs utilisent les exemples existants ; les résultats ne représentent pas un système réel.

<!-- pinkred:signature:start -->
Projet personnel de démonstration technique, développé dans le cadre de ma veille technologique et de ma démarche d'amélioration continue. Les scénarios sont documentés et validés dans un environnement de laboratoire contrôlé.

La validation porte exclusivement sur les scénarios explicitement testés ; les limites, prérequis et éléments non testés restent indiqués dans la documentation.

**Redha Ferdi — Infrastructure & Operations / IT Architecture / Cybersecurity**

**Redha Ferdi | pinkred**
<!-- pinkred:signature:end -->
