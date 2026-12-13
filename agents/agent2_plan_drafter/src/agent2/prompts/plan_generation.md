# Agent 2 - Génération du Plan d'Accompagnement

## Format de sortie attendu

Retourne un objet JSON conforme au schéma `PlanDraft` :

```json
{
  "objectives": ["Objectif 1", "Objectif 2"],
  "actions": [
    {
      "title": "Titre de l'action",
      "description": "Description détaillée",
      "support_class": "learning",
      "owner_role": "teacher",
      "owner_name": null,
      "due_date": "2026-02-15",
      "indicator": "Taux de réussite exercices multiplication",
      "target": "≥ 80% sur 4 semaines",
      "expected_outcome": "Amélioration de la fluidité en calcul",
      "factor_ids": [1, 2]
    }
  ],
  "summary": "Plan ciblant les difficultés en mathématiques et les absences liées au transport.",
  "model_version": "agent2-gemini-0.1"
}
```

## Règles de génération

### Objectifs (objectives)
- **Minimum 1**, maximum 5 objectifs
- Formulés positivement : "Améliorer...", "Réduire...", "Développer..."
- Liés aux classes de soutien identifiées (learning, attendance_access, social_wellbeing, accessibility)
- Mesurables dans la mesure du possible

### Actions (actions)
- **Minimum 1 action obligatoire**
- Chaque action doit avoir :
  - `title` : Court, orienté action (ex. "Mise en place d'un tutorat en mathématiques")
  - `description` : Détaillée, sans diagnostic médical
  - `support_class` : Une des 4 classes autorisées
  - `owner_role` : Un des 10 rôles autorisés
  - `owner_name` : Optionnel (nom de la personne responsable si connu)
  - `due_date` : Optionnel, format ISO YYYY-MM-DD
  - `indicator` : Optionnel, indicateur mesurable (ex. "taux d'absence lundi/vendredi")
  - `target` : Optionnel, cible chiffrée (ex. "< 10% sur 4 semaines")
  - `expected_outcome` : Résultat attendu (ex. "Réduction des absences du lundi")
  - `factor_ids` : **Obligatoire** - liste des IDs des facteurs de l'analyse des causes qui justifient cette action

### Facteurs IDs (factor_ids)
- Doivent correspondre aux IDs des facteurs dans `previous_factors` du contexte d'entrée
- Chaque action doit référencer **au moins un** `factor_id`
- Ne **jamais** inventer d'IDs

### Résumé (summary)
- 2 à 4 phrases
- Factuel, pseudonymisé
- Synthétise les axes du plan sans détail excessif

## Exemples d'actions par classe

### learning
- "Séances de remédiation en mathématiques (multiplications, problèmes à étapes)"
- "Adaptation des supports écrits (police plus grande, espacement)"

### attendance_access
- "Mise en place d'un transport adapté le lundi matin"
- "Accueil personnalisé à l'arrivée pour réduire l'anxiété matinale"

### social_wellbeing
- "Groupe de parole hebdomadaire encadré par le personnel de soutien"
- "Mentorat par un pair bénévole pour la récréation"

### accessibility
- "Fourniture d'un ordinateur avec logiciel de lecture vocale" (seulement si facteur accessibility documenté)

## Vérifications avant soumission

1. Au moins 1 objectif ✓
2. Au moins 1 action ✓
3. Toutes les actions ont `support_class` valide ✓
4. Toutes les actions ont `owner_role` valide ✓
5. Toutes les actions ont au moins 1 `factor_id` valide ✓
5. Aucun terme médical diagnostique ✓
6. Ton neutre, pseudonymisé ✓