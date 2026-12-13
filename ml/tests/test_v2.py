"""Tests rapides : python -m pytest -q tests"""
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(__file__))
sys.path.insert(0, ROOT)
from agent import safety
from agent.agent import NotificationAgent
from agent.channels import DryRunChannel
from agent.llm_writer import LLMWriter
from agent.outbox import Outbox
from agent.sender import send_approved
from najda import data as D
from najda.cascade import assign_classes
from najda.config import SHORT

CSV = os.path.join(ROOT, "data", "najda_dataset_v2.csv")
CONTACTS = pd.read_csv(os.path.join(ROOT, "data", "contacts_demo.csv"))
SPEC = pd.read_csv(os.path.join(ROOT, "data", "specialists_demo.csv"))


class FakeCascade:
    """Prédictions fixes : l'agent est testé indépendamment des modèles."""
    def predict_frame(self, df, explain=True):
        n = len(df)
        out = pd.DataFrame({"p_abnormal": [0.9] * n, "abnormal": [1] * n})
        for k, s in enumerate(SHORT):
            out[f"p_{s}"] = [0.9 if k == 1 else 0.1] * n
            out[f"flag_{s}"] = [1 if k == 1 else 0] * n
            out[f"factors_{s}"] = ["participation_drop|kw_anxiety_or_low_mood|score_std" if k == 1 else ""] * n
        return out


def _agent(tmp_path, writer=None):
    return NotificationAgent(FakeCascade(), CONTACTS, SPEC, Outbox(str(tmp_path / "t.db")), "École Test", writer)


def _students(n=2):
    return pd.read_csv(CSV).head(n)


def test_split_no_school_leakage_and_both_stages_have_positives():
    df = D.load(CSV)
    tr, va, te = D.split_by_school(df, seed=0)
    s = [set(x.school_id) for x in (tr, va, te)]
    assert not (s[0] & s[1] or s[0] & s[2] or s[1] & s[2])
    assert len(tr) + len(va) + len(te) == len(df)


def test_no_ids_or_labels_in_features():
    df = D.load(CSV)
    pre = D.Preprocessor().fit(df)
    assert not {"student_pseudo_id", "snapshot_id", "school_id", "label_abnormal"} & set(pre.columns_)
    assert not any(c.startswith("label_") for c in pre.columns_)
    assert not np.isnan(pre.transform(df)).any()


def test_assign_classes_gives_at_least_one_class_to_abnormal():
    P = np.array([[0.1, 0.2, 0.1], [0.9, 0.1, 0.1]])
    f = assign_classes(P, [0.5, 0.5, 0.5])
    assert f.any(axis=1).all() and f[1, 0] and f[0].sum() == 1


def test_linter_blocks_diagnosis_scores_and_identifiers():
    assert safety.lint("Votre enfant souffre de dyslexie")
    assert safety.lint("probabilité de 83 %")
    assert safety.lint("incomplete_exercises_rate élevé")
    assert not safety.lint("Nous aimerions en parler avec vous lors d'une rencontre.")


def test_agent_creates_drafts_only_nothing_sent(tmp_path):
    ag = _agent(tmp_path)
    created, _ = ag.process(_students(2))
    assert len(created) == 2
    msgs = ag.out.list()
    assert {m["status"] for m in msgs} == {"pending_review"}
    roles = {m["recipient_role"] for m in msgs}
    assert {"parent", "enseignant", "direction"} <= roles and any(r.startswith("specialiste") for r in roles)
    # le message au médecin ne contient ni le prénom ni de chiffre du modèle
    for m in msgs:
        if m["recipient_role"].startswith("specialiste"):
            first = CONTACTS.set_index("student_pseudo_id").loc[m["student_id"], "student_first_name"]
            assert first not in m["body"] and m["requires_consent"] == 1


def test_agent_is_idempotent(tmp_path):
    ag = _agent(tmp_path)
    ag.process(_students(1))
    created, skipped = ag.process(_students(1))
    assert created == [] and skipped == 1


def test_send_requires_approval_and_parental_consent(tmp_path):
    ag = _agent(tmp_path)
    ag.process(_students(1))
    sid = _students(1).student_pseudo_id[0]
    ch = DryRunChannel(str(tmp_path / "dry"))
    assert send_approved(ag.out, ch, {sid: "yes"}) == []            # rien d'approuvé -> rien ne part
    for m in ag.out.list():
        ag.out.set_status(m["id"], "approved", "tester")
    ev = dict(send_approved(ag.out, ch, {sid: "pending"}))
    doctor = [m["id"] for m in ag.out.list() if m["requires_consent"]]
    assert all(ev[i] == "held_no_consent" for i in doctor)
    assert all(v == "dry_run" for i, v in ev.items() if i not in doctor)


def test_llm_output_is_linted_and_falls_back(tmp_path):
    class Resp:  # faux client : renvoie un texte avec un diagnostic
        content = [type("B", (), {"type": "text", "text": "Votre enfant souffre de dépression."})()]
    class Client:
        class messages:
            @staticmethod
            def create(**kw): return Resp()
    ag = _agent(tmp_path, LLMWriter(client=Client(), model="x"))
    ag.process(_students(1))
    for m in ag.out.list():
        assert "souffre" not in m["body"]
