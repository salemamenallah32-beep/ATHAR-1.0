"""Lance la cascade + l'agent sur des élèves et remplit la file de validation.

  python run_agent.py --limit 15                 # 15 élèves des écoles de TEST (jamais vues à l'entraînement)
  python run_agent.py --input mes_eleves.csv     # un CSV au même format que le dataset
  python run_agent.py --limit 15 --llm           # reformulation par un LLM (clé ANTHROPIC_API_KEY requise)
Rien n'est envoyé : tout attend la validation humaine (outbox_cli.py)."""
import argparse
import os
import warnings

import pandas as pd

from agent.agent import NotificationAgent
from agent.llm_writer import LLMWriter
from agent.outbox import Outbox
from najda.cascade import Cascade

warnings.filterwarnings("ignore")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="data/najda_dataset_v2.csv")
    ap.add_argument("--artifacts", default="outputs/artifacts")
    ap.add_argument("--contacts", default="data/contacts_demo.csv")
    ap.add_argument("--specialists", default="data/specialists_demo.csv")
    ap.add_argument("--db", default="outputs/outbox.db")
    ap.add_argument("--school-name", default="NAJDA (démo)")
    ap.add_argument("--limit", type=int, default=15)
    ap.add_argument("--llm", action="store_true")
    a = ap.parse_args()

    df = pd.read_csv(a.input)
    if a.input.endswith("najda_dataset_v2.csv") and os.path.exists("outputs/test_students.csv"):
        test_ids = pd.read_csv("outputs/test_students.csv").student_pseudo_id
        df = df[df.student_pseudo_id.isin(test_ids)]          # uniquement des écoles jamais vues
    casc = Cascade.load(a.artifacts)
    agent = NotificationAgent(casc, pd.read_csv(a.contacts), pd.read_csv(a.specialists), Outbox(a.db),
                              a.school_name, LLMWriter() if a.llm else None)
    created, skipped = agent.process(df, max_cases=a.limit)
    print(f"{len(df)} élèves analysés -> {len(created)} dossiers créés ({skipped} ignorés : déjà traités ou sans contact)")
    for sid, prio, cats, ids in created:
        print(f"  {sid}  priorité={prio:11s} classes={cats:55s} messages #{ids[0]}..#{ids[-1]}")
    print("\nProchaine étape : python outbox_cli.py list --status pending_review")


if __name__ == "__main__":
    main()
