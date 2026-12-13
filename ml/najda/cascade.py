"""Prédicteur en cascade : étage 1 (normal/anormal) -> étage 2 (catégories) -> facteurs explicatifs."""
import joblib
import numpy as np
import pandas as pd
import shap
import torch

from . import models
from .config import SHORT


def assign_classes(P, thr):
    """Classes retenues = scores >= seuil. Un élève jugé anormal a AU MOINS une classe :
    si aucune ne passe son seuil, on prend celle dont le score/seuil est le plus grand."""
    flags = P >= np.asarray(thr)
    empty = ~flags.any(axis=1)
    if empty.any():
        best = np.argmax(P[empty] / np.asarray(thr), axis=1)
        idx = np.where(empty)[0]
        flags[idx, best] = True
    return flags


class Cascade:
    def __init__(self, bundle, mlp):
        self.b, self.mlp = bundle, mlp
        self.pre = bundle["preprocessor"]
        self._tree_explainers = None

    @classmethod
    def load(cls, artifacts="outputs/artifacts"):
        b = joblib.load(f"{artifacts}/bundle.joblib")
        mlp = models.NajdaMLP(**b["stage2"]["mlp_arch"])
        mlp.load_state_dict(torch.load(f"{artifacts}/stage2_mlp.pt", map_location="cpu"))
        mlp.eval()
        return cls(b, mlp)

    # -- probabilités calibrées -------------------------------------------------
    def probs(self, X):
        s1, s2 = self.b["stage1"], self.b["stage2"]
        p1 = s1["calibrator"].transform(models.proba1(s1["xgb"], X)[:, None])[:, 0]
        p2 = s2["calibrator"].transform(models.proba2_mlp(self.mlp, X))
        return p1, p2

    def predict_frame(self, df, explain=True, top_k=3):
        X = self.pre.transform(df)
        p1, p2 = self.probs(X)
        abnormal = p1 >= self.b["stage1"]["threshold"]
        flags = assign_classes(p2, self.b["stage2"]["thresholds"]) & abnormal[:, None]
        out = pd.DataFrame({"p_abnormal": p1.round(3), "abnormal": abnormal.astype(int)}, index=df.index)
        for k, s in enumerate(SHORT):
            out[f"p_{s}"] = p2[:, k].round(3)
            out[f"flag_{s}"] = flags[:, k].astype(int)
        if explain:
            sv = self._shap_stage2(X)
            cols = self.pre.columns_
            for k, s in enumerate(SHORT):
                out[f"factors_{s}"] = ["|".join(self._pos_top(sv[k][i], cols, top_k)) if flags[i, k] else ""
                                       for i in range(len(X))]
        return out

    # -- explications (XGBoost de l'étage 2, TreeExplainer rapide) ---------------
    def _shap_stage2(self, X):
        if self._tree_explainers is None:
            self._tree_explainers = [shap.TreeExplainer(m) for m in self.b["stage2"]["xgb_explain"]]
        return np.stack([np.asarray(e.shap_values(X)) for e in self._tree_explainers])

    @staticmethod
    def _pos_top(sv_row, columns, k):
        idx = [i for i in np.argsort(-sv_row) if sv_row[i] > 0][:k]
        return [columns[i] for i in idx]
