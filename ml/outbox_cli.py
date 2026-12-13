"""Revue humaine des messages préparés par l'agent.

  python outbox_cli.py list [--status pending_review] [--student STU-00012]
  python outbox_cli.py show 12
  python outbox_cli.py approve 12 13 14 --by "Mme Ben Ali"
  python outbox_cli.py reject 15 --by "Mme Ben Ali"
  python outbox_cli.py send              # SIMULATION (fichiers dans outputs/dryrun)
  python outbox_cli.py send --live       # envoi SMTP réel (variables SMTP_* requises)
  python outbox_cli.py audit
Règles : seuls les messages APPROUVÉS partent ; un message au spécialiste exige en plus
le consentement des parents (colonne consent_health_referral = yes)."""
import argparse

import pandas as pd

from agent.channels import DryRunChannel, SMTPChannel
from agent.outbox import Outbox, now
from agent.sender import send_approved


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["list", "show", "approve", "reject", "send", "audit"])
    ap.add_argument("ids", nargs="*", type=int)
    ap.add_argument("--db", default="outputs/outbox.db")
    ap.add_argument("--status")
    ap.add_argument("--student")
    ap.add_argument("--by", default="reviewer")
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--contacts", default="data/contacts_demo.csv")
    a = ap.parse_args()
    ob = Outbox(a.db)

    if a.cmd == "list":
        for m in ob.list(a.status, a.student):
            c = "consentement requis" if m["requires_consent"] else ""
            print(f"#{m['id']:<4} {m['status']:17s} {m['priority']:11s} {m['student_id']}  {m['recipient_role']:28s} {c}")
    elif a.cmd == "show":
        for i in a.ids:
            m = ob.get(i)
            print(f"--- #{i} | {m['status']} | {m['priority']} | à : {m['recipient']} ({m['recipient_role']})")
            print(f"Objet : {m['subject']}\n\n{m['body']}\n")
            if m["lint"]:
                print(f"!! Garde-fou : {m['lint']}")
    elif a.cmd in ("approve", "reject"):
        for i in a.ids:
            m = ob.get(i)
            if m["status"] == "blocked_by_safety" and a.cmd == "approve":
                print(f"#{i} bloqué par les garde-fous ({m['lint']}) : corrigez le message avant approbation.")
                continue
            ob.set_status(i, "approved" if a.cmd == "approve" else "rejected", a.by, reviewer=a.by,
                          reviewed_at=now())
            print(f"#{i} -> {a.cmd}")
    elif a.cmd == "send":
        consent = pd.read_csv(a.contacts).set_index("student_pseudo_id")["consent_health_referral"]
        ch = SMTPChannel() if a.live else DryRunChannel()
        for mid, ev in send_approved(ob, ch, consent):
            to = ob.get(mid)["recipient"]
            label = {"sent": "envoyé", "dry_run": "simulé", "held_no_consent": "retenu (consentement parental absent)",
                     "failed": "échec"}[ev]
            print(f"#{mid} {label} -> {to}")
    elif a.cmd == "audit":
        for r in ob.db.execute("SELECT * FROM audit ORDER BY rowid DESC LIMIT 50"):
            print(f"{r['ts']}  {r['actor']:9s} {r['action']:22s} #{r['message_id']}  {r['details']}")


if __name__ == "__main__":
    main()
