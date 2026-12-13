"""Calibration par classe (Platt ou isotonique), apprise sur la validation.

Pourquoi : pos_weight / scale_pos_weight rééquilibrent l'apprentissage mais
déforment les probabilités (elles sont gonflées). La calibration les remet à
l'échelle : « 0.7 » doit vouloir dire ~70 % de cas réellement positifs."""
import warnings

import numpy as np
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression


def _logit(p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


class Calibrator:
    def __init__(self, method="sigmoid"):
        assert method in ("sigmoid", "isotonic")
        self.method = method

    def fit(self, P, Y):
        self.cals_ = []
        for k in range(P.shape[1]):
            if self.method == "sigmoid":
                with warnings.catch_warnings():          # 'C' devient 'alpha' dans sklearn >= 1.10
                    warnings.simplefilter("ignore", FutureWarning)
                    c = LogisticRegression(C=1e6, max_iter=1000).fit(_logit(P[:, [k]]), Y[:, k])
            else:
                c = IsotonicRegression(out_of_bounds="clip", y_min=0, y_max=1).fit(P[:, k], Y[:, k])
            self.cals_.append(c)
        return self

    def transform(self, P):
        cols = []
        for k, c in enumerate(self.cals_):
            cols.append(c.predict_proba(_logit(P[:, [k]]))[:, 1] if self.method == "sigmoid"
                        else c.predict(P[:, k]))
        return np.column_stack(cols)
