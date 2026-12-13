"""
NAJDA v2 - générateur de dataset synthétique à DEUX ÉTAGES.

Une ligne = un instantané d'élève (12 dernières semaines = 60 jours d'école).

Étage 1 : label_abnormal  (1 = au moins une des 3 catégories ci-dessous)
Étage 2 : trois catégories (multi-label) :
    label_learning_disorder  signaux de difficultés d'apprentissage
    label_psychological      signaux de détresse / difficultés psychologiques
    label_critical_social    situation sociale critique (accès, précarité, ruptures)

IMPORTANT : ce sont des SIGNAUX DE VIGILANCE, jamais des diagnostics. Les labels
viennent des règles de ce générateur (+5 % de bruit) : les métriques calculées
dessus montrent que le pipeline fonctionne, PAS la performance réelle.

Usage : python generate_dataset_v2.py [N_LIGNES] [DOSSIER_SORTIE]
"""
import sys

import numpy as np
import pandas as pd

N = int(sys.argv[1]) if len(sys.argv) > 1 else 4000
OUT = sys.argv[2] if len(sys.argv) > 2 else "."
DAYS, N_SCHOOLS = 60, 20
rng = np.random.default_rng(42)


def max_run(a):
    best = cur = 0
    for v in a:
        cur = cur + 1 if v else 0
        best = max(best, cur)
    return best


rows = []
for i in range(N):
    school = int(rng.integers(1, N_SCHOOLS + 1))
    grade = int(rng.integers(1, 10))
    area = rng.choice(["urban", "rural"], p=[0.65, 0.35])

    # ---- besoins latents (jamais donnés comme features) ---------------
    soc = rng.random() < (0.19 if area == "rural" else 0.11)               # social critique
    psy = rng.random() < (0.20 if soc else 0.08)                           # psychologique
    ld = rng.random() < (0.22 if soc else 0.15)                            # apprentissage
    onset = int(rng.integers(15, 45))
    any_need = soc or psy or ld

    # ---- assiduité ----------------------------------------------------
    base = np.clip(rng.normal(0.04, 0.015), 0.005, 0.1)
    absent = np.zeros(DAYS, dtype=int)
    for d in range(DAYS):
        p = base
        if soc and d >= onset:
            p += 0.22 + (0.10 if d % 5 in (0, 4) else 0)
        if psy and d >= onset:
            p += 0.08
        if ld:
            p += 0.015
        if d > 0 and absent[d - 1] and (soc or psy):
            p += 0.28
        absent[d] = rng.random() < min(p, 0.9)
    wk = absent.reshape(12, 5).mean(axis=1)
    n_abs = absent.sum()
    justified = rng.random(n_abs) < (0.65 if not (soc or psy) else 0.38)
    weekday = np.arange(DAYS) % 5
    mf_share = np.isin(weekday[absent == 1], [0, 4]).mean() if n_abs else np.nan
    late = (rng.random(20) < (0.05 + 0.10 * (soc or psy))).mean()

    # ---- notes (/20), 12 évaluations, 2 matières ----------------------
    ability = rng.normal(13.5, 2.6)
    read_b = ability + rng.normal(0, 1.2) - (3.5 if ld else 0)
    math_b = ability + rng.normal(0, 1.2) - (2.5 if ld and rng.random() < 0.6 else 0)
    t = np.arange(12)
    slope_pen = (-0.18 if ld else 0) + (-0.12 if psy else 0) + (-0.08 if soc else 0)
    noise_sd = 1.2 + (1.0 if psy else 0)
    reading = np.clip(read_b + slope_pen * t + rng.normal(0, noise_sd, 12), 0, 20)
    maths = np.clip(math_b + slope_pen * t + rng.normal(0, noise_sd, 12), 0, 20)
    allg = (reading + maths) / 2
    missing_ratio = (rng.random(12) < 0.04 + 0.12 * soc + 0.10 * psy).mean()
    incompl = np.clip(rng.normal(0.10 + 0.20 * ld + 0.12 * psy + 0.10 * soc, 0.07), 0, 1)
    participation_drop = np.clip(rng.normal(0.10 + 0.35 * psy + 0.10 * soc + 0.05 * ld, 0.10), 0, 1)

    # ---- signaux textuels (comptes de mentions dans des notes anonymisées)
    def mention(flag, p_true=0.55, p_false=0.04):
        return int(rng.poisson(1.0)) if rng.random() < (p_true if flag else p_false) else 0

    n_obs = int(rng.poisson(0.5 + 1.2 * any_need))
    complaints = int(rng.poisson(0.1 + 0.5 * psy + 0.3 * soc))
    hist = int(rng.poisson(0.2 + 0.5 * any_need))

    row = dict(
        snapshot_id=f"SNAP-{i:05d}", student_pseudo_id=f"STU-{i:05d}", school_id=school,
        snapshot_date=str(pd.Timestamp("2026-09-15") + pd.Timedelta(days=int(rng.integers(0, 75)))),
        grade_level=grade, area_type=area,
        absence_rate_12w=absent.mean(), absence_rate_4w=absent[-20:].mean(),
        absence_slope_weekly=np.polyfit(np.arange(12), wk, 1)[0],
        max_consecutive_absences=max_run(absent),
        unjustified_ratio=(1 - justified.mean()) if n_abs else np.nan,
        late_rate_4w=late, monday_friday_absence_share=mf_share,
        score_mean_recent4=allg[-4:].mean(), score_mean_prev8=allg[:8].mean(),
        score_delta=allg[-4:].mean() - allg[:8].mean(), score_slope=np.polyfit(t, allg, 1)[0],
        reading_mean=reading.mean(), math_mean=maths.mean(),
        reading_delta=reading[-4:].mean() - reading[:8].mean(),
        math_delta=maths[-4:].mean() - maths[:8].mean(),
        subject_gap=abs(reading.mean() - maths.mean()), score_std=allg.std(),
        missing_assessments_ratio=missing_ratio, incomplete_exercises_rate=incompl,
        participation_drop=participation_drop,
        n_observations_30d=n_obs, complaint_count_30d=complaints,
        kw_reading_difficulty=mention(ld),
        kw_transport=mention(soc),
        kw_family_hardship=mention(soc, 0.45, 0.03),
        kw_peer_conflict_or_withdrawal=mention(psy),
        kw_anxiety_or_low_mood=mention(psy, 0.50, 0.03),
        kw_irritability_or_aggression=mention(psy, 0.35, 0.04),
        previous_cases=hist,
    )
    for name, v in [("learning_disorder", ld), ("psychological", psy), ("critical_social", soc)]:
        flip = rng.random() < 0.05                      # bruit d'étiquetage 5 %
        row[f"label_{name}"] = int(v != flip)
    rows.append(row)

df = pd.DataFrame(rows)
cls = ["label_learning_disorder", "label_psychological", "label_critical_social"]
df["label_abnormal"] = (df[cls].sum(axis=1) > 0).astype(int)      # étage 1 = OU des 3 classes
df["label_source"] = "synthetic"

miss = rng.random(len(df)) < 0.08                                 # notes non importées
gcols = [c for c in df.columns if c.startswith(("score_", "reading_", "math_", "subject_"))]
df.loc[miss, gcols] = np.nan
df.round(4).to_csv(f"{OUT}/najda_dataset_v2.csv", index=False)

# ---- contacts FICTIFS pour la démo de l'agent (table séparée : minimisation) ----
first = ["Amine", "Yasmine", "Mehdi", "Sarra", "Omar", "Ines", "Karim", "Lina", "Youssef", "Nour"]
spec = pd.DataFrame({
    "student_pseudo_id": df.student_pseudo_id,
    "student_first_name": rng.choice(first, len(df)),
    "parent_email": [f"parent.{s.lower()}@example.org" for s in df.student_pseudo_id],
    "teacher_email": [f"enseignant.ecole{a}.classe{g}@example.org" for a, g in zip(df.school_id, df.grade_level)],
    "admin_email": [f"direction.ecole{a}@example.org" for a in df.school_id],
    "consent_health_referral": rng.choice(["yes", "pending", "no"], len(df), p=[0.5, 0.4, 0.1]),
})
spec.to_csv(f"{OUT}/contacts_demo.csv", index=False)
pd.DataFrame({
    "specialty": ["orthophoniste", "neuropsychologue", "pedopsychiatre", "psychologue_clinicien", "medecin_scolaire"],
    "name": ["Cabinet Orthophonie (démo)", "Cabinet Neuropsychologie (démo)", "Pédopsychiatrie (démo)",
             "Psychologue clinicien (démo)", "Médecine scolaire (démo)"],
    "email": [f"{s}@example.org" for s in
              ["orthophoniste", "neuropsychologue", "pedopsychiatre", "psychologue", "medecin.scolaire"]],
}).to_csv(f"{OUT}/specialists_demo.csv", index=False)

dictionary = [
    ("snapshot_id, student_pseudo_id", "id", "Identifiants pseudonymes. Jamais utilisés comme features", "-"),
    ("school_id", "group", "Groupe pour le split sans fuite (par école) ; pas une feature", "students.school_id"),
    ("snapshot_date", "meta", "Fin de la fenêtre de 12 semaines", "-"),
    ("grade_level, area_type", "feature", "Contexte. Aucun champ genre, revenu, handicap ou santé (équité, vie privée)", "students / schools"),
    ("absence_rate_12w, absence_rate_4w, absence_slope_weekly", "feature", "Assiduité : niveau et tendance", "attendance_records"),
    ("max_consecutive_absences, unjustified_ratio, late_rate_4w, monday_friday_absence_share", "feature", "Qualité du motif d'absence, retards, motif lundi/vendredi", "attendance_records"),
    ("score_mean_recent4, score_mean_prev8, score_delta, score_slope, score_std", "feature", "Niveau et évolution des notes (/20)", "grade_records"),
    ("reading_mean, math_mean, reading_delta, math_delta, subject_gap", "feature", "Performance par matière", "grade_records"),
    ("missing_assessments_ratio, incomplete_exercises_rate, participation_drop", "feature", "Engagement (participation_drop : baisse de participation notée par l'enseignant, 0-1)", "grade_records / teacher input"),
    ("n_observations_30d, complaint_count_30d, previous_cases", "feature", "Volume de notes du personnel / signalements antérieurs", "observations / cases"),
    ("kw_reading_difficulty, kw_transport, kw_family_hardship, kw_peer_conflict_or_withdrawal, kw_anxiety_or_low_mood, kw_irritability_or_aggression", "feature", "Comptes de mentions thématiques dans des notes anonymisées (NOUVEAU : kw_family_hardship, kw_anxiety_or_low_mood, kw_irritability_or_aggression, participation_drop)", "observations.body_scrubbed"),
    ("label_abnormal", "target (étage 1)", "1 = au moins une catégorie validée par un humain autorisé ; 0 = normal", "dérivé"),
    ("label_learning_disorder, label_psychological, label_critical_social", "target (étage 2)", "Multi-label, entraîné uniquement sur les élèves anormaux. Signaux de vigilance, PAS des diagnostics", "human_decisions + feedback_labels"),
    ("label_source", "meta", "'synthetic' maintenant ; 'human_validated' pour de vraies données", "feedback_labels.source"),
]
pd.DataFrame(dictionary, columns=["column(s)", "role", "meaning", "operational_source"]).to_csv(
    f"{OUT}/data_dictionary_v2.csv", index=False)

print(f"lignes={len(df)} colonnes={df.shape[1]}")
print(df[cls + ["label_abnormal"]].mean().round(3).to_string())
print("anormaux avec >=2 classes :", round(((df[cls].sum(axis=1)) >= 2).mean(), 3))
