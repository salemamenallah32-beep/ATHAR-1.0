"""Étage 1 : ML (XGBoost binaire + LogReg). Étage 2 : deep learning (MLP multi-label) + comparaisons."""
import copy
import warnings

import numpy as np
import torch
import torch.nn as nn
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from torch.utils.data import DataLoader, TensorDataset
from xgboost import XGBClassifier

warnings.filterwarnings("ignore", category=FutureWarning)


# ---------------------------------------------------------------- Étage 1
def train_stage1_xgb(Xtr, ytr, Xva, yva, cfg):
    spw = float((1 - ytr.mean()) / ytr.mean())
    m = XGBClassifier(n_estimators=600, learning_rate=0.05, max_depth=4, min_child_weight=3,
                      subsample=0.8, colsample_bytree=0.8, reg_lambda=2.0, scale_pos_weight=spw,
                      eval_metric="aucpr", early_stopping_rounds=30, tree_method="hist",
                      random_state=cfg.seed, n_jobs=-1)
    m.fit(Xtr, ytr, eval_set=[(Xva, yva)], verbose=False)
    return m


def train_stage1_logreg(Xtr, ytr, cfg):
    return LogisticRegression(class_weight="balanced", max_iter=2000, random_state=cfg.seed).fit(Xtr, ytr)


def proba1(model, X):
    return model.predict_proba(X)[:, 1]


# ---------------------------------------------------------------- Étage 2
class NajdaMLP(nn.Module):
    """3 logits indépendants (sigmoïde dans la perte / à l'inférence) : un élève peut cumuler des besoins."""

    def __init__(self, d_in, d_out=3, hidden=(64, 32), p=0.35):
        super().__init__()
        layers, d = [], d_in
        for h in hidden:
            layers += [nn.Linear(d, h), nn.ReLU(), nn.Dropout(p)]
            d = h
        layers.append(nn.Linear(d, d_out))
        self.net = nn.Sequential(*layers)

    def forward(self, x):
        return self.net(x)


def proba2_mlp(model, X):
    model.eval()
    with torch.no_grad():
        return torch.sigmoid(model(torch.as_tensor(X, dtype=torch.float32))).numpy()


def train_stage2_mlp(Xtr, Ytr, Xva, Yva, cfg, save_path=None, verbose=True):
    torch.manual_seed(cfg.seed)
    np.random.seed(cfg.seed)
    Xt, Yt = torch.as_tensor(Xtr, dtype=torch.float32), torch.as_tensor(Ytr, dtype=torch.float32)
    model = NajdaMLP(Xtr.shape[1], Ytr.shape[1], cfg.hidden, cfg.dropout)
    pos = Yt.mean(0).clamp(1e-3, 1 - 1e-3)
    loss_fn = nn.BCEWithLogitsLoss(pos_weight=(1 - pos) / pos)
    opt = torch.optim.AdamW(model.parameters(), lr=cfg.lr, weight_decay=cfg.weight_decay)
    g = torch.Generator().manual_seed(cfg.seed)
    loader = DataLoader(TensorDataset(Xt, Yt), batch_size=cfg.batch_size, shuffle=True, generator=g)
    best, wait, state, hist = -1.0, 0, None, []
    for ep in range(cfg.max_epochs):
        model.train()
        tot = 0.0
        for xb, yb in loader:
            opt.zero_grad()
            loss = loss_fn(model(xb), yb)
            loss.backward()
            opt.step()
            tot += loss.item() * len(xb)
        score = average_precision_score(Yva, proba2_mlp(model, Xva), average="macro")
        hist.append({"epoch": ep, "train_loss": tot / len(Xtr), "val_macro_AP": float(score)})
        if score > best:
            best, wait, state = score, 0, copy.deepcopy(model.state_dict())
            if save_path:
                torch.save(state, save_path)
        else:
            wait += 1
            if wait >= cfg.patience:
                break
    model.load_state_dict(state)
    if verbose:
        print(f"  Étage 2 MLP : meilleure AP macro val = {best:.4f} (arrêt à l'époque {ep})")
    return model, hist


def train_stage2_xgb(Xtr, Ytr, Xva, Yva, cfg):
    out = []
    for k in range(Ytr.shape[1]):
        spw = float((1 - Ytr[:, k].mean()) / max(Ytr[:, k].mean(), 1e-3))
        m = XGBClassifier(n_estimators=400, learning_rate=0.05, max_depth=3, min_child_weight=3,
                          subsample=0.8, colsample_bytree=0.8, reg_lambda=3.0, scale_pos_weight=spw,
                          eval_metric="aucpr", early_stopping_rounds=30, tree_method="hist",
                          random_state=cfg.seed, n_jobs=-1)
        m.fit(Xtr, Ytr[:, k], eval_set=[(Xva, Yva[:, k])], verbose=False)
        out.append(m)
    return out


def train_stage2_logreg(Xtr, Ytr, cfg):
    return [LogisticRegression(class_weight="balanced", max_iter=2000, random_state=cfg.seed)
            .fit(Xtr, Ytr[:, k]) for k in range(Ytr.shape[1])]


def proba2_sk(models, X):
    return np.column_stack([m.predict_proba(X)[:, 1] for m in models])
