"""Chargement, prétraitement, split par école."""
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

from .config import (ABSENCE_QUALITY_COLS, GRADE_COLS, GROUP, NUMERIC, STAGE1_TARGET, TARGETS)


def load(path):
    df = pd.read_csv(path)
    need = NUMERIC + TARGETS + [STAGE1_TARGET, GROUP, "area_type"]
    miss = [c for c in need if c not in df.columns]
    if miss:
        raise ValueError(f"Colonnes manquantes : {miss}")
    return df


def split_by_school(df, val_frac=0.2, test_frac=0.2, seed=42, max_tries=500):
    """Split par école. Contrôle que chaque split contient des positifs ET des négatifs
    pour l'étage 1 et, parmi les élèves anormaux, pour chaque classe de l'étage 2."""
    schools = np.sort(df[GROUP].unique())
    rng = np.random.default_rng(seed)
    n = len(schools)
    n_val, n_test = max(1, round(n * val_frac)), max(1, round(n * test_frac))

    def ok(p):
        a = p[p[STAGE1_TARGET] == 1]
        return (0 < p[STAGE1_TARGET].sum() < len(p)) and all(0 < a[t].sum() < len(a) for t in TARGETS)

    for _ in range(max_tries):
        perm = rng.permutation(schools)
        s_te, s_va, s_tr = perm[:n_test], perm[n_test:n_test + n_val], perm[n_test + n_val:]
        parts = [df[df[GROUP].isin(s)].copy() for s in (s_tr, s_va, s_te)]
        if all(ok(p) for p in parts):
            return parts
    raise RuntimeError("Split par école valide introuvable.")


class Preprocessor:
    """Imputation médiane + indicateurs de manquants + one-hot + standardisation (fit sur TRAIN)."""

    def fit(self, df):
        raw = self._raw(df)
        self.medians_ = raw[NUMERIC].median()
        filled = self._impute(raw)
        self.columns_ = list(filled.columns)
        self.scaler_ = StandardScaler().fit(filled.values)
        return self

    @staticmethod
    def _raw(df):
        out = df[NUMERIC].copy()
        out["area_rural"] = (df["area_type"] == "rural").astype(float)
        out["grades_missing"] = df[GRADE_COLS].isna().any(axis=1).astype(float)
        out["no_absence_days"] = df[ABSENCE_QUALITY_COLS].isna().any(axis=1).astype(float)
        return out

    def _impute(self, raw):
        out = raw.copy()
        out[ABSENCE_QUALITY_COLS] = out[ABSENCE_QUALITY_COLS].fillna(0.0)
        out[NUMERIC] = out[NUMERIC].fillna(self.medians_)
        return out

    def transform(self, df):
        X = self._impute(self._raw(df))[self.columns_]
        return self.scaler_.transform(X.values)

    @property
    def n_features(self):
        return len(self.columns_)


def y1(df):
    return df[STAGE1_TARGET].values.astype(np.float32)


def y2(df):
    return df[TARGETS].values.astype(np.float32)
