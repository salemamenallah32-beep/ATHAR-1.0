"""SHAP global (figures + tableaux) pour les deux étages."""
import json

import numpy as np
import pandas as pd
import shap
import torch

from . import plots
from .config import SHORT


def run_shap(xgb1, xgb2, mlp, pre, Xtr2, Xte, Xte2, cfg, out):
    rng = np.random.default_rng(cfg.seed)
    cols = pre.columns_
    # étage 1
    s1 = Xte[rng.choice(len(Xte), min(cfg.shap_samples, len(Xte)), replace=False)]
    sv1 = np.asarray(shap.TreeExplainer(xgb1).shap_values(s1))
    pd.Series(np.abs(sv1).mean(0), index=cols).sort_values(ascending=False).round(4) \
        .to_csv(f"{out}/shap_importance_stage1.csv", header=["mean_abs_shap"])
    plots.shap_summary(sv1, s1, cols, "Étage 1 (XGBoost) : normal / anormal", f"{out}/figures/shap_stage1.png")
    # étage 2
    s2 = Xte2[rng.choice(len(Xte2), min(cfg.shap_samples, len(Xte2)), replace=False)]
    bg = Xtr2[rng.choice(len(Xtr2), min(cfg.shap_background, len(Xtr2)), replace=False)]
    sv_x = np.stack([np.asarray(shap.TreeExplainer(m).shap_values(s2)) for m in xgb2])
    mlp.eval()
    ex = shap.GradientExplainer(mlp, torch.as_tensor(bg, dtype=torch.float32))
    sv = ex.shap_values(torch.as_tensor(s2, dtype=torch.float32))
    sv_m = np.stack(sv) if isinstance(sv, list) else np.moveaxis(np.asarray(sv), -1, 0)
    imp_x = pd.DataFrame(np.abs(sv_x).mean(1).T, index=cols, columns=SHORT)
    imp_m = pd.DataFrame(np.abs(sv_m).mean(1).T, index=cols, columns=SHORT)
    imp_x.round(4).to_csv(f"{out}/shap_importance_stage2_xgb.csv")
    imp_m.round(4).to_csv(f"{out}/shap_importance_stage2_mlp.csv")
    for k, s in enumerate(SHORT):
        plots.shap_summary(sv_m[k], s2, cols, f"Étage 2 MLP : {s}", f"{out}/figures/shap_stage2_mlp_{s}.png")
    agree = {s: float(imp_x[s].corr(imp_m[s], method="spearman")) for s in SHORT}
    json.dump(agree, open(f"{out}/shap_agreement.json", "w"), indent=2)
    return agree
