"""Métriques : AP, AUC, Brier, ECE, F-beta, choix de seuils par classe."""
import numpy as np
from sklearn.metrics import (average_precision_score, brier_score_loss, f1_score,
                             precision_score, recall_score, roc_auc_score)

from .config import SHORT


def ece(y, p, bins=10):
    """Expected Calibration Error (bins de même largeur)."""
    edges = np.linspace(0, 1, bins + 1)
    idx = np.clip(np.digitize(p, edges[1:-1]), 0, bins - 1)
    err = 0.0
    for b in range(bins):
        m = idx == b
        if m.any():
            err += m.mean() * abs(y[m].mean() - p[m].mean())
    return float(err)


def best_threshold(y, p, beta=1.0):
    """Seuil qui maximise F-beta sur (y, p)."""
    grid = np.unique(np.clip(np.r_[np.linspace(0.02, 0.98, 97), p], 0.01, 0.99))
    b2 = beta ** 2
    best_t, best_f = 0.5, -1.0
    for t in grid:
        pred = p >= t
        tp = (pred & (y == 1)).sum(); fp = (pred & (y == 0)).sum(); fn = ((~pred) & (y == 1)).sum()
        denom = (1 + b2) * tp + b2 * fn + fp
        f = (1 + b2) * tp / denom if denom else 0.0
        if f > best_f:
            best_f, best_t = f, float(t)
    return best_t


def fit_thresholds(Y, P, beta=1.0):
    return [best_threshold(Y[:, k], P[:, k], beta) for k in range(Y.shape[1])]


def evaluate(Y, P, thresholds, with_none=False):
    """Dictionnaire de métriques par classe + macro."""
    out = {}
    for k, name in enumerate(SHORT):
        y, p, t = Y[:, k], P[:, k], thresholds[k]
        pred = (p >= t).astype(int)
        out[name] = {
            "prevalence": float(y.mean()),
            "AP": float(average_precision_score(y, p)),
            "AUC": float(roc_auc_score(y, p)),
            "brier": float(brier_score_loss(y, p)),
            "ECE": ece(y, p),
            "threshold": float(t),
            "precision": float(precision_score(y, pred, zero_division=0)),
            "recall": float(recall_score(y, pred, zero_division=0)),
            "F1": float(f1_score(y, pred, zero_division=0)),
        }
    for key in ("AP", "AUC", "brier", "ECE", "precision", "recall", "F1"):
        out.setdefault("macro", {})[key] = float(np.mean([out[n][key] for n in SHORT]))
    if with_none:
        none_true = (Y.sum(1) == 0)
        none_pred = np.all(P < np.array(thresholds), axis=1)
        out["macro"]["none_accuracy"] = float((none_true == none_pred).mean())
    return out


def evaluate_binary(y, p, t):
    """Métriques de l'étage 1 (normal / anormal)."""
    pred = (p >= t).astype(int)
    tp = int(((pred == 1) & (y == 1)).sum()); fp = int(((pred == 1) & (y == 0)).sum())
    fn = int(((pred == 0) & (y == 1)).sum()); tn = int(((pred == 0) & (y == 0)).sum())
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f2 = 5 * prec * rec / (4 * prec + rec) if (4 * prec + rec) else 0.0
    return {"prevalence": float(y.mean()), "AP": float(average_precision_score(y, p)),
            "AUC": float(roc_auc_score(y, p)), "brier": float(brier_score_loss(y, p)),
            "ECE": ece(y, p), "threshold": float(t), "precision": prec, "recall": rec,
            "F1": float(f1_score(y, pred, zero_division=0)), "F2": f2,
            "specificity": tn / (tn + fp) if tn + fp else 0.0,
            "TP": tp, "FP": fp, "FN": fn, "TN": tn}
