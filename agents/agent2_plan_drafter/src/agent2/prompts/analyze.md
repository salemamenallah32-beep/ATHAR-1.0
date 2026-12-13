# Agent 2 - Analyse des facteurs (contexte pour génération de plan)

## Structure des données d'entrée

Le message utilisateur contient un objet JSON avec la structure suivante :

```json
{
  "student_id": "STU-0010",
  "grade": "4e année primaire",
  "campus": "Tunis",
  "language": "fr",
  "consents": {"academic_records": true, "surveys": true, "family_contact": true, "guardian_consent": true},
  "signals": [...],
  "classification": [...],
  "events": [...],
  "questionnaires": [...],
  "previous_factors": [...]
}
```

### Description des champs

- **student_id** : Identifiant unique de l'élève (pseudonymisé)
- **grade** : Niveau scolaire descriptif
- **campus** : Établissement (pseudonymisé)
- **language** : Langue de réponse (généralement "fr")
- **consents** : Consents accordés
- **signals** : Signaux détectés par Agent 1 (indicateurs avec valeurs before/after, classe de soutien, sources)
- **classification** : Classifications multi-label d'Agent 1 avec confiance
- **events** : Événements bruts sur 12 semaines (absences, notes, observations)
- **questionnaires** : Questionnaires répondus avec paires Q/R (ref_id = "Q{id_questionnaire}:{id_question}")
- **previous_factors** : Facteurs identifiés précédemment (actifs uniquement) avec leurs IDs

## Consignes d'analyse

1. **Identifier les besoins prioritaires** : Croiser signaux, classification, événements et réponses questionnaires
2. **Pondérer les répondants adultes** : Famille/enseignant > élève (si < 12 ans)
3. **Respecter "je ne sais pas" / "préfère ne pas répondre"** : Ce sont des réponses valides, pas des signaux négatifs
4. **Noter les contradictions** : Si famille et enseignant se contredisent, documenter sans trancher
5. **Accessibilité seulement avec preuve** : Classe `accessibility` seulement si source `kind="record"` dans les facteurs précédents
6. **Signaux de protection** : Escalade immédiate humaine, pas d'analyse

Cette analyse sert de base à la génération du plan (voir plan_generation.md).