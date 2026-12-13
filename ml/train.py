"""Entraînement complet NAJDA v2 (deux étages) + évaluation en cascade.

  Étage 1 (ML)            : XGBoost binaire normal / anormal (+ LogReg de comparaison)
  Étage 2 (deep learning) : MLP multi-label sur les élèves ANORMAUX uniquement
                            (apprentissage / psychologique / social critique)
                            (+ XGBoost et LogReg de comparaison)
Calibration + seuils appris sur la validation. Split par école.

Usage : python train.py [--data data/najda_dataset_v2.csv] [--out outputs] [--seed 42]
"""
import argparse
import json
import os
import time
import warnings

import joblib
import numpy as np
import pandas as pd
import torch

from najda import data as D
from najda import explain_utils, metrics, models, plots
from najda.calibration import Calibrator
from najda.cascade import assign_classes
from najda.config import SHORT, TARGETS, Config

warnings.filterwarnings("ignore", category=FutureWarning)
pd.set_option("display.width", 250)
pd.set_option("display.max_columns", 30)


def md_table(df, index=False):
    d = df.reset_index() if index else df.copy()
    d.columns = [" / ".join(map(str, c)) if isinstance(c, tuple) else str(c) for c in d.columns]
    lines = ["| " + " | ".join(d.columns) + " |", "|" + "---|" * len(d.columns)]
    lines += ["| " + " | ".join(map(str, r)) + " |" for r in d.values.tolist()]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/najda_dataset_v2.csv")
    ap.add_argument("--out", default="outputs")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--beta1", type=float, default=2.0, help="F-beta étage 1 (>1 = favorise le rappel)")
    ap.add_argument("--skip-shap", action="store_true")
    a = ap.parse_args()
    cfg = Config(seed=a.seed, stage1_beta=a.beta1)
    os.makedirs(f"{a.out}/figures", exist_ok=True)
    os.makedirs(f"{a.out}/artifacts", exist_ok=True)
    t0 = time.time()

    # ---------------------------------------------------------------- données
    print("[1/6] Données et split par école")
    df = D.load(a.data)
    tr, va, te = D.split_by_school(df, cfg.val_schools, cfg.test_schools, cfg.seed)
    for n, p in (("train", tr), ("val", va), ("test", te)):
        print(f"  {n:5s}: {len(p):5d} élèves ({int(p.label_abnormal.sum())} anormaux), "
              f"écoles {sorted(int(x) for x in p.school_id.unique())}")
    pre = D.Preprocessor().fit(tr)
    Xtr, Xva, Xte = (pre.transform(p) for p in (tr, va, te))
    print(f"  {pre.n_features} features")
    te[["snapshot_id", "student_pseudo_id", "school_id"]].to_csv(f"{a.out}/test_students.csv", index=False)

    # --------------------------------------------------------------- ÉTAGE 1
    print("[2/6] Étage 1 (ML) : normal / anormal")
    y1tr, y1va, y1te = D.y1(tr), D.y1(va), D.y1(te)
    xgb1 = models.train_stage1_xgb(Xtr, y1tr, Xva, y1va, cfg)
    lr1 = models.train_stage1_logreg(Xtr, y1tr, cfg)
    s1 = {}
    for name, m in (("XGBoost", xgb1), ("LogReg", lr1)):
        pva, pte = models.proba1(m, Xva), models.proba1(m, Xte)
        cal = Calibrator(cfg.calibration).fit(pva[:, None], y1va[:, None])
        cva, cte = cal.transform(pva[:, None])[:, 0], cal.transform(pte[:, None])[:, 0]
        thr = metrics.best_threshold(y1va, cva, cfg.stage1_beta)
        s1[name] = dict(cal=cal, thr=thr, pva=cva, pte=cte, raw_te=pte,
                        res=metrics.evaluate_binary(y1te, cte, thr),
                        res_raw=metrics.evaluate_binary(y1te, pte, metrics.best_threshold(y1va, pva, cfg.stage1_beta)))
    t1 = pd.DataFrame({k: {m: v["res"][m] for m in ("AP", "AUC", "precision", "recall", "F2", "specificity", "brier", "ECE")}
                       for k, v in s1.items()}).T.round(3)
    print(t1.to_string())

    # --------------------------------------------------------------- ÉTAGE 2
    print("[3/6] Étage 2 (deep learning) : catégories, entraîné sur les anormaux")
    ab = lambda p, X: X[(p.label_abnormal == 1).values]
    Xtr2, Xva2, Xte2 = ab(tr, Xtr), ab(va, Xva), ab(te, Xte)
    trA, vaA, teA = (p[p.label_abnormal == 1] for p in (tr, va, te))
    Ytr2, Yva2, Yte2 = D.y2(trA), D.y2(vaA), D.y2(teA)
    print(f"  entraînement sur {len(Xtr2)} anormaux (val {len(Xva2)}, test {len(Xte2)})")
    mlp, hist = models.train_stage2_mlp(Xtr2, Ytr2, Xva2, Yva2, cfg, f"{a.out}/artifacts/stage2_mlp.pt")
    xgb2 = models.train_stage2_xgb(Xtr2, Ytr2, Xva2, Yva2, cfg)
    lr2 = models.train_stage2_logreg(Xtr2, Ytr2, cfg)
    pd.DataFrame(hist).to_csv(f"{a.out}/stage2_training_history.csv", index=False)
    raw2 = {"MLP": lambda X: models.proba2_mlp(mlp, X),
            "XGBoost": lambda X: models.proba2_sk(xgb2, X),
            "LogReg": lambda X: models.proba2_sk(lr2, X)}
    s2 = {}
    for name, f in raw2.items():
        pva, pte = f(Xva2), f(Xte2)
        cal = Calibrator(cfg.calibration).fit(pva, Yva2)
        cva, cte = cal.transform(pva), cal.transform(pte)
        thr = metrics.fit_thresholds(Yva2, cva, cfg.stage2_beta)
        s2[name] = dict(cal=cal, thr=thr, pte=cte, res=metrics.evaluate(Yte2, cte, thr),
                        res_raw=metrics.evaluate(Yte2, pte, metrics.fit_thresholds(Yva2, pva, cfg.stage2_beta)))
    t2 = pd.DataFrame({k: {m: v["res"]["macro"][m] for m in ("AP", "AUC", "precision", "recall", "F1", "brier", "ECE")}
                       for k, v in s2.items()}).T.round(3)
    print(t2.to_string())

    # ------------------------------------------------------------ CASCADE (test complet)
    print("[4/6] Cascade complète sur le test (écoles jamais vues)")
    p1 = s1["XGBoost"]["pte"]
    abn_pred = p1 >= s1["XGBoost"]["thr"]
    p2_all = s2["MLP"]["cal"].transform(models.proba2_mlp(mlp, Xte))
    flags = assign_classes(p2_all, s2["MLP"]["thr"]) & abn_pred[:, None]
    Yfull = D.y2(te)
    casc = {}
    for k, s in enumerate(SHORT):
        y, pr = Yfull[:, k], flags[:, k]
        tp, fp, fn = int((pr & (y == 1)).sum()), int((pr & (y == 0)).sum()), int((~pr & (y == 1)).sum())
        prec, rec = tp / max(tp + fp, 1), tp / max(tp + fn, 1)
        casc[s] = {"prévalence": y.mean(), "précision": prec, "rappel": rec,
                   "F1": 2 * prec * rec / max(prec + rec, 1e-9), "TP": tp, "FP": fp, "FN": fn}
    casc_df = pd.DataFrame(casc).T.round(3)
    print(casc_df.to_string())
    casc_df.to_csv(f"{a.out}/cascade_metrics.csv")

    # ------------------------------------------------------------ fichiers + figures
    json.dump({"config": cfg.__dict__ | {"hidden": list(cfg.hidden)},
               "stage1": {k: {"test": v["res"], "test_raw": v["res_raw"], "threshold": v["thr"]} for k, v in s1.items()},
               "stage2": {k: {"test_oracle": v["res"], "thresholds": v["thr"]} for k, v in s2.items()},
               "cascade": casc_df.to_dict("index")},
              open(f"{a.out}/metrics.json", "w"), indent=2, default=float)
    t1.to_csv(f"{a.out}/stage1_metrics.csv"); t2.to_csv(f"{a.out}/stage2_metrics.csv")
    pd.DataFrame({f"{k}/{c}": v["res"][c] for k, v in s2.items() for c in SHORT}).T.round(3) \
        .to_csv(f"{a.out}/stage2_per_class.csv")
    plots.stage1_curves(y1te, {k: v["pte"] for k, v in s1.items()}, f"{a.out}/figures/stage1_curves.png")
    plots.pr_curves(Yte2, {k: v["pte"] for k, v in s2.items()}, f"{a.out}/figures/stage2_pr_curves.png")
    plots.reliability(Yte2, raw2["MLP"](Xte2), s2["MLP"]["pte"], f"{a.out}/figures/stage2_reliability.png",
                      "Calibration étage 2 (MLP, test)")

    agreement = None
    if not a.skip_shap:
        print("[5/6] SHAP")
        agreement = explain_utils.run_shap(xgb1, xgb2, mlp, pre, Xtr2, Xte, Xte2, cfg, a.out)
        print("  Accord MLP/XGBoost (Spearman, étage 2) :", {k: round(v, 2) for k, v in agreement.items()})

    # ------------------------------------------------------------------ artefacts
    print("[6/6] Sauvegarde")
    joblib.dump({
        "preprocessor": pre,
        "stage1": {"xgb": xgb1, "calibrator": s1["XGBoost"]["cal"], "threshold": float(s1["XGBoost"]["thr"]),
                   "logreg": lr1},
        "stage2": {"mlp_arch": {"d_in": pre.n_features, "d_out": 3, "hidden": cfg.hidden, "p": cfg.dropout},
                   "calibrator": s2["MLP"]["cal"], "thresholds": [float(t) for t in s2["MLP"]["thr"]],
                   "xgb_explain": xgb2},
    }, f"{a.out}/artifacts/bundle.joblib")
    with open(f"{a.out}/report.md", "w", encoding="utf-8") as f:
        f.write("# Rapport NAJDA v2 (deux étages)\n\n> Données **synthétiques** : ces scores valident le pipeline, "
                "pas la performance réelle. Les sorties sont des signaux de vigilance, jamais des diagnostics.\n\n")
        f.write(f"Split par école : {tr.school_id.nunique()} train / {va.school_id.nunique()} val / "
                f"{te.school_id.nunique()} test.\n\n## Étage 1 (normal / anormal), test\n\n" + md_table(t1, True) +
                "\n\n## Étage 2 (catégories), test, sur les élèves réellement anormaux\n\n" + md_table(t2, True) +
                "\n\n## Cascade complète (étage 1 puis étage 2), test, tous les élèves\n\n" + md_table(casc_df, True) + "\n")
        if agreement:
            f.write("\n## Accord SHAP MLP vs XGBoost (Spearman)\n\n" + "\n".join(f"- {k} : {v:.2f}" for k, v in agreement.items()) + "\n")
    print(f"Terminé en {time.time() - t0:.0f}s -> {a.out}/")


if __name__ == "__main__":
    main()
