"""Figures : courbes PR, fiabilité (calibration), SHAP."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shap
from sklearn.calibration import calibration_curve
from sklearn.metrics import precision_recall_curve

from .config import SHORT


def pr_curves(Y, probs: dict, path):
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.2))
    for k, ax in enumerate(axes):
        for name, P in probs.items():
            pr, rc, _ = precision_recall_curve(Y[:, k], P[:, k])
            ax.plot(rc, pr, label=name)
        ax.axhline(Y[:, k].mean(), color="gray", ls=":", label="hasard")
        ax.set(title=SHORT[k], xlabel="rappel", ylabel="précision", ylim=(0, 1.02))
        ax.legend(fontsize=8)
    fig.suptitle("Courbes précision-rappel (test, écoles jamais vues)")
    fig.tight_layout(); fig.savefig(path, dpi=130); plt.close(fig)


def reliability(Y, before, after, path, title):
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.2))
    for k, ax in enumerate(axes):
        for P, lab in ((before, "avant calibration"), (after, "après calibration")):
            fr, mp = calibration_curve(Y[:, k], P[:, k], n_bins=8, strategy="quantile")
            ax.plot(mp, fr, "o-", label=lab)
        ax.plot([0, 1], [0, 1], "k:", label="parfait")
        ax.set(title=SHORT[k], xlabel="probabilité prédite", ylabel="fréquence observée")
        ax.legend(fontsize=8)
    fig.suptitle(title)
    fig.tight_layout(); fig.savefig(path, dpi=130); plt.close(fig)


def shap_summary(sv_class, X, columns, title, path):
    plt.figure()
    shap.summary_plot(sv_class, X, feature_names=columns, show=False, max_display=12, rng=np.random.RandomState(0))
    plt.title(title)
    plt.tight_layout(); plt.savefig(path, dpi=130, bbox_inches="tight"); plt.close()


def stage1_curves(y, probs: dict, path):
    from sklearn.metrics import roc_curve
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
    for name, p in probs.items():
        pr, rc, _ = precision_recall_curve(y, p)
        ax[0].plot(rc, pr, label=name)
        fpr, tpr, _ = roc_curve(y, p)
        ax[1].plot(fpr, tpr, label=name)
    ax[0].axhline(y.mean(), color="gray", ls=":")
    ax[0].set(title="Étage 1 : précision-rappel", xlabel="rappel", ylabel="précision")
    ax[1].plot([0, 1], [0, 1], "k:")
    ax[1].set(title="Étage 1 : ROC", xlabel="faux positifs", ylabel="vrais positifs")
    ax[0].legend(); ax[1].legend()
    fig.tight_layout(); fig.savefig(path, dpi=130); plt.close(fig)
