# Mapping HL7 v2 → FHIR R4

Ce document décrit uniquement le sous-ensemble mis en œuvre. Le mapping n'est pas normatif.

| HL7 | FHIR | Règle locale |
|---|---|---|
| PID-3 CX | Patient.identifier | Premier identifiant ; autorité locale fictive |
| PID-5 XPN | Patient.name | Premier nom ; famille et prénoms simples |
| PID-7 | Patient.birthDate | Date ISO, précision année/mois/jour |
| PID-8 | Patient.gender | M/F/O/U ; autres valeurs omises |
| PV1-19 | Encounter.identifier | Identifiant du séjour |
| PV1-2 | Encounter.class | I → IMP, O → AMB, E → EMER |
| ADT A01 | Encounter.status | in-progress, hypothèse locale |
| OBX-3 | Observation.code | Code et libellé ; LN → LOINC, L ou vide → système fictif ; autres rejetés |
| OBX-2 / OBX-5 | Observation.value[x] | NM → valueQuantity ; ST → valueString |
| OBX-6 | Observation.valueQuantity | Unité ; système UCUM uniquement lorsqu'explicitement annoncé |
| OBX-11 | Observation.status | F/P/C/X → final/preliminary/corrected/cancelled |

Les Bundle sont de type collection, avec des fullUrl UUID et des références internes résolubles. Il ne s'agit pas de requêtes transactionnelles FHIR. Les messages ORU ne sont convertis que lorsqu'un seul OBR est présent et qu'il contient des observations simples. Les dates cliniques, les identifiants secondaires, les informations de prescripteur et le contexte d'ordre ne sont pas convertis ; les flottants ne garantissent pas la précision décimale arbitraire. Les codes locaux ne représentent aucune nomenclature clinique réelle.

Le parseur gère un message UTF-8 à la fois, séparateurs définis dans MSH, segments CR/LF et échappements simples F/S/R/E/T. Tous les autres échappements mappés échouent explicitement. Les structures et cardinalités HL7 complètes, le traitement des répétitions et les profils FHIR spécifiques doivent être gérés par un moteur qualifié. Les résultats d'exemples ne sont pas une validation officielle FHIR.

## Sources de référence
- [FHIR R4 Patient](https://hl7.org/fhir/R4/patient.html)
- [FHIR R4 Encounter](https://hl7.org/fhir/R4/encounter.html)
- [FHIR R4 Observation](https://hl7.org/fhir/R4/observation.html)
- [FHIR R4 Bundle](https://hl7.org/fhir/R4/bundle.html)
