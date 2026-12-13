# Rapport NAJDA v2 (deux étages)

> Données **synthétiques** : ces scores valident le pipeline, pas la performance réelle. Les sorties sont des signaux de vigilance, jamais des diagnostics.

Split par école : 12 train / 4 val / 4 test.

## Étage 1 (normal / anormal), test

| index | AP | AUC | precision | recall | F2 | specificity | brier | ECE |
|---|---|---|---|---|---|---|---|---|
| XGBoost | 0.875 | 0.864 | 0.82 | 0.778 | 0.786 | 0.888 | 0.109 | 0.041 |
| LogReg | 0.868 | 0.862 | 0.667 | 0.785 | 0.758 | 0.742 | 0.115 | 0.07 |

## Étage 2 (catégories), test, sur les élèves réellement anormaux

| index | AP | AUC | precision | recall | F1 | brier | ECE |
|---|---|---|---|---|---|---|---|
| MLP | 0.884 | 0.905 | 0.861 | 0.72 | 0.779 | 0.108 | 0.038 |
| XGBoost | 0.879 | 0.901 | 0.784 | 0.787 | 0.779 | 0.113 | 0.043 |
| LogReg | 0.861 | 0.879 | 0.839 | 0.71 | 0.768 | 0.122 | 0.062 |

## Cascade complète (étage 1 puis étage 2), test, tous les élèves

| index | prévalence | précision | rappel | F1 | TP | FP | FN |
|---|---|---|---|---|---|---|---|
| learning_disorder | 0.192 | 0.82 | 0.727 | 0.77 | 109.0 | 24.0 | 41.0 |
| psychological | 0.123 | 0.617 | 0.688 | 0.65 | 66.0 | 41.0 | 30.0 |
| critical_social | 0.172 | 0.867 | 0.674 | 0.758 | 91.0 | 14.0 | 44.0 |

## Accord SHAP MLP vs XGBoost (Spearman)

- learning_disorder : 0.66
- psychological : 0.60
- critical_social : 0.52
