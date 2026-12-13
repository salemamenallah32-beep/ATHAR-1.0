"""Agent de notification : à partir des prédictions en cascade, prépare des messages pour les parents,
l'enseignant, la direction et le spécialiste, les contrôle (linter) puis les place dans une file
d'ATTENTE DE VALIDATION HUMAINE. L'agent ne décide jamais seul d'envoyer."""
import pandas as pd

from najda.config import SHORT

from . import drafting, safety
from .outbox import Outbox
from .policy import POLICY, priority


class NotificationAgent:
    def __init__(self, cascade, contacts, specialists, outbox: Outbox, school_name="de votre enfant", writer=None):
        self.cascade = cascade
        self.contacts = contacts.set_index("student_pseudo_id")
        self.spec = specialists.set_index("specialty")
        self.out = outbox
        self.school = school_name
        self.writer = writer

    def _case(self, row, pred):
        sid = row["student_pseudo_id"]
        flagged = [(s, float(pred[f"p_{s}"])) for s in SHORT if pred[f"flag_{s}"] == 1]
        classes = [{"name": s, "prob": p, "factors": [f for f in str(pred[f"factors_{s}"]).split("|") if f]}
                   for s, p in flagged]
        return {"student_id": sid, "first_name": self.contacts.loc[sid, "student_first_name"],
                "grade": int(row["grade_level"]), "school_id": int(row["school_id"]),
                "classes": classes, "priority": priority(flagged)}

    def _store(self, case, role, recipient, subject, body, category, requires_consent=False, forbidden=()):
        if self.writer is not None:
            new = self.writer.polish(role, body)
            if new and not safety.lint(new, forbidden):
                body = new
        issues = safety.lint(subject + "\n" + body, forbidden)
        status = "blocked_by_safety" if issues else "pending_review"
        return self.out.add(student_id=case["student_id"], category=category, recipient_role=role,
                            recipient=recipient, channel="email", subject=subject, body=body,
                            priority=case["priority"], status=status,
                            requires_consent=int(requires_consent), lint="; ".join(issues))

    def process(self, df, max_cases=None):
        pred = self.cascade.predict_frame(df, explain=True)
        df = df.reset_index(drop=True)
        pred = pred.reset_index(drop=True)
        created, skipped = [], 0
        for i in range(len(df)):
            if max_cases and len(created) >= max_cases:
                break
            if pred.loc[i, "abnormal"] != 1 or not any(pred.loc[i, f"flag_{s}"] for s in SHORT):
                continue
            case = self._case(df.loc[i], pred.loc[i])
            sid = case["student_id"]
            if sid not in self.contacts.index or self.out.has_recent(sid):
                skipped += 1
                continue
            c = self.contacts.loc[sid]
            cats = "+".join(x["name"] for x in case["classes"])
            ids = []
            subj, body = drafting.draft_parent(case, self.school)
            ids.append(self._store(case, "parent", c["parent_email"], subj, body, cats))
            subj, body = drafting.draft_teacher(case, self.school)
            ids.append(self._store(case, "enseignant", c["teacher_email"], subj, body, cats))
            subj, body = drafting.draft_admin(case, self.school)
            ids.append(self._store(case, "direction", c["admin_email"], subj, body, cats))
            for cl in case["classes"]:
                spec = POLICY[cl["name"]]["specialty"]
                to = self.spec.loc[spec, "email"] if spec in self.spec.index else ""
                subj, body = drafting.draft_doctor(case, cl, self.school, c["admin_email"])
                ids.append(self._store(case, f"specialiste:{spec}", to, subj, body, cl["name"],
                                       requires_consent=True, forbidden=(case["first_name"],)))
            created.append((sid, case["priority"], cats, ids))
        return created, skipped
