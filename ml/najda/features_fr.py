"""Traduction des features en thèmes neutres, lisibles par un humain.
Les messages parlent de « points d'attention » (thèmes), jamais de scores ni de noms de colonnes.
None = feature non communicable (contexte)."""
FEATURE_THEME = {
    "absence_rate_12w": "l'assiduité (absences)", "absence_rate_4w": "l'assiduité récente",
    "absence_slope_weekly": "l'évolution des absences", "max_consecutive_absences": "des absences prolongées",
    "unjustified_ratio": "des absences sans motif communiqué", "late_rate_4w": "les retards",
    "monday_friday_absence_share": "des absences en début ou fin de semaine",
    "score_mean_recent4": "les résultats récents", "score_mean_prev8": "les résultats du début de période",
    "score_delta": "l'évolution des résultats", "score_slope": "la tendance des résultats",
    "score_std": "la régularité des résultats", "reading_mean": "les résultats en lecture",
    "math_mean": "les résultats en mathématiques", "reading_delta": "l'évolution en lecture",
    "math_delta": "l'évolution en mathématiques", "subject_gap": "l'écart entre lecture et mathématiques",
    "missing_assessments_ratio": "des évaluations manquées", "incomplete_exercises_rate": "des exercices non terminés",
    "participation_drop": "la participation en classe", "n_observations_30d": "les observations récentes du personnel",
    "complaint_count_30d": "des signalements récents", "kw_reading_difficulty": "des remarques sur la lecture",
    "kw_transport": "des remarques sur le transport", "kw_family_hardship": "des remarques sur la situation familiale",
    "kw_peer_conflict_or_withdrawal": "des remarques sur les relations avec les camarades",
    "kw_anxiety_or_low_mood": "des remarques sur l'état émotionnel",
    "kw_irritability_or_aggression": "des remarques sur le comportement",
    "previous_cases": "un suivi antérieur",
    "grade_level": None, "area_rural": None, "grades_missing": None, "no_absence_days": None,
}
