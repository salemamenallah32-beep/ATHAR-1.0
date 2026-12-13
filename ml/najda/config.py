"""Constantes : colonnes, classes, hyperparamètres."""
from dataclasses import dataclass

STAGE1_TARGET = "label_abnormal"
TARGETS = ["label_learning_disorder", "label_psychological", "label_critical_social"]
SHORT = ["learning_disorder", "psychological", "critical_social"]
FR_CLASS = {
    "learning_disorder": "difficultés d'apprentissage",
    "psychological": "bien-être psychologique",
    "critical_social": "situation sociale / accès à l'école",
}
GROUP = "school_id"

NUMERIC = [
    "grade_level",
    "absence_rate_12w", "absence_rate_4w", "absence_slope_weekly",
    "max_consecutive_absences", "unjustified_ratio", "late_rate_4w", "monday_friday_absence_share",
    "score_mean_recent4", "score_mean_prev8", "score_delta", "score_slope", "score_std",
    "reading_mean", "math_mean", "reading_delta", "math_delta", "subject_gap",
    "missing_assessments_ratio", "incomplete_exercises_rate", "participation_drop",
    "n_observations_30d", "complaint_count_30d",
    "kw_reading_difficulty", "kw_transport", "kw_family_hardship",
    "kw_peer_conflict_or_withdrawal", "kw_anxiety_or_low_mood", "kw_irritability_or_aggression",
    "previous_cases",
]
GRADE_COLS = ["score_mean_recent4", "score_mean_prev8", "score_delta", "score_slope", "score_std",
              "reading_mean", "math_mean", "reading_delta", "math_delta", "subject_gap"]
ABSENCE_QUALITY_COLS = ["unjustified_ratio", "monday_friday_absence_share"]


@dataclass
class Config:
    seed: int = 42
    val_schools: float = 0.2
    test_schools: float = 0.2
    # étage 1 (ML) : on privilégie le RAPPEL (dépistage) -> beta=2
    stage1_beta: float = 2.0
    # étage 2 (deep learning MLP)
    hidden: tuple = (64, 32)
    dropout: float = 0.35
    lr: float = 1e-3
    weight_decay: float = 1e-3
    batch_size: int = 64
    max_epochs: int = 300
    patience: int = 25
    stage2_beta: float = 1.0
    calibration: str = "sigmoid"
    shap_background: int = 100
    shap_samples: int = 300
