# Rapport NAJDA v2 (deux étages)

> Données **synthétiques** : ces scores valident le pipeline, pas la performance réelle. Les sorties sont des signaux de vigilance, jamais des diagnostics.

Split par école : 12 train / 4 val / 4 test.

## Étage 1 (normal / anormal), test

| index | AP | AUC | precision | recall | F2 | specificity | brier | ECE |
|---|---|---|---|---|---|---|---|---|
| XGBoost | 0.853 | 0.863 | 0.865 | 0.743 | 0.764 | 0.924 | 0.115 | 0.039 |
| LogReg | 0.868 | 0.862 | 0.667 | 0.785 | 0.758 | 0.742 | 0.115 | 0.07 |

## Étage 2 (catégories), test, sur les élèves réellement anormaux

| index | AP | AUC | precision | recall | F1 | brier | ECE |
|---|---|---|---|---|---|---|---|
| MLP | 0.884 | 0.905 | 0.861 | 0.72 | 0.779 | 0.108 | 0.038 |
| XGBoost | 0.883 | 0.902 | 0.862 | 0.732 | 0.789 | 0.111 | 0.045 |
| LogReg | 0.861 | 0.879 | 0.839 | 0.71 | 0.768 | 0.122 | 0.062 |

## Cascade complète (étage 1 puis étage 2), test, tous les élèves

| index | prévalence | précision | rappel | F1 | TP | FP | FN |
|---|---|---|---|---|---|---|---|
| learning_disorder | 0.192 | 0.858 | 0.687 | 0.763 | 103.0 | 17.0 | 47.0 |
| psychological | 0.123 | 0.695 | 0.688 | 0.691 | 66.0 | 29.0 | 30.0 |
| critical_social | 0.172 | 0.882 | 0.667 | 0.759 | 90.0 | 12.0 | 45.0 |

## Accord SHAP MLP vs XGBoost (Spearman)

- learning_disorder : 0.69
- psychological : 0.62
- critical_social : 0.58
