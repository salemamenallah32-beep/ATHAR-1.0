"""Données 100 % synthétiques. Aucun vrai étudiant, aucun vrai partenaire.

    python -m app.seed            # réinitialise athar.db et la remplit

30 étudiants, 12 semaines d'absences et de notes, 15 ressources d'exemple, et 4 cas scénarisés
qui passent par l'API elle-même (donc par les mêmes règles que les agents) :
  CASE-2026-001  Transport        -> new_case      (scénario de démo : on part de là)
  CASE-2026-002  Accessibilité    -> active        (parcours complet, exemple pour le dashboard)
  CASE-2026-003  Socio-économique -> cause_analysis_pending (attend le verrou 2)
  CASE-2026-004  Fausse alerte    -> closed au verrou 1
"""
from __future__ import annotations

import random
from datetime import date, timedelta

from fastapi.testclient import TestClient
from sqlmodel import Session

from .db import engine, reset_db
from .models import Event, Resource, Student, StudentIdentity, User
from .security import hash_password

RNG = random.Random(2026)
TODAY = date.today()
START = TODAY - timedelta(weeks=12)

FIRST = ["Yasmine", "Aziz", "Mariem", "Skander", "Ines", "Hamza", "Rania", "Youssef", "Nour", "Mehdi",
         "Salma", "Omar", "Eya", "Firas", "Amira", "Karim", "Lina", "Wassim", "Asma", "Bilel",
         "Sarra", "Ayoub", "Chaima", "Malek", "Hela", "Aymen", "Rim", "Seif", "Dorra", "Anis"]
LAST = ["Ben Salah", "Trabelsi", "Gharbi", "Jaziri", "Mansouri", "Bouazizi", "Hammami", "Chaabane",
        "Ayari", "Khelifi", "Dridi", "Sassi", "Mejri", "Belhadj", "Zouari"]
GRADES = ["L1 Gestion", "L2 Gestion", "L1 Informatique", "L2 Informatique", "L3 Économie"]
CAMPUSES = ["Tunis", "Tunis", "Ariana"]
SUBJECTS = ["Mathématiques", "Comptabilité", "Anglais", "Algorithmique", "Économie"]

RESOURCES = [
    ("Tutorat entre pairs du campus", "educational", ["learning"], "Tunis", "Tous les étudiants inscrits", ["fr", "ar"]),
    ("Atelier méthodologie et examens", "educational", ["learning"], "Tunis", "L1 et L2", ["fr"]),
    ("Cours de soutien en mathématiques (association de quartier)", "educational", ["learning"], "Ariana", "Gratuit, sur inscription", ["fr", "ar", "darja"]),
    ("Abonnement de transport étudiant subventionné", "transport", ["attendance_access"], "Tunis", "Étudiants boursiers ou domicile > 10 km", ["ar", "fr"]),
    ("Navette inter-campus", "transport", ["attendance_access"], "Ariana", "Étudiants inscrits à Ariana", ["ar", "fr"]),
    ("Aménagement d'emploi du temps (scolarité)", "educational", ["attendance_access"], "Tunis", "Sur demande motivée", ["fr"]),
    ("Bureau des bourses et aides sociales", "financial", ["social_wellbeing"], "Tunis", "Revenu familial sous le plafond", ["ar", "fr"]),
    ("Fonds d'urgence étudiant", "financial", ["social_wellbeing"], "Tunis", "Situation financière soudaine, dossier simplifié", ["ar", "fr"]),
    ("Restaurant universitaire à tarif réduit", "social", ["social_wellbeing"], "Tunis", "Étudiants boursiers", ["ar", "fr"]),
    ("Cellule d'écoute psychologique", "health", ["social_wellbeing"], "Tunis", "Gratuit, confidentiel", ["ar", "fr", "darja"]),
    ("Association d'entraide étudiante", "social", ["social_wellbeing"], "Ariana", "Ouvert à tous", ["ar", "darja"]),
    ("Cellule handicap et accessibilité", "accessibility", ["accessibility"], "Tunis", "Sur avis d'un professionnel qualifié", ["fr", "ar"]),
    ("Consultation ophtalmologique solidaire", "health", ["accessibility"], "Tunis", "Étudiants, tarif solidaire", ["ar", "fr"]),
    ("Tiers temps et supports agrandis aux examens", "accessibility", ["accessibility", "learning"], "Tunis", "Après évaluation spécialisée", ["fr"]),
    ("Job étudiant compatible avec les cours", "financial", ["social_wellbeing", "attendance_access"], "Tunis", "Max 10 h/semaine", ["ar", "fr"]),
]


DEMO_PASSWORD = "Athar2026!"  # comptes de démo uniquement, données synthétiques
USERS = [
    ("ADMIN-01", "admin@athar.demo", "Admin ATHAR", "admin", None),
    ("CM-01", "cm1@athar.demo", "Case manager 1", "case_manager", None),
    ("CM-02", "cm2@athar.demo", "Case manager 2", "case_manager", None),
    ("REV-01", "relecteur@athar.demo", "Relecteur autorisé", "authorized_reviewer", None),
    ("T-03", "t03@athar.demo", "Enseignant T-03", "teacher", None),
    ("T-07", "t07@athar.demo", "Enseignant T-07", "teacher", None),
    ("T-11", "t11@athar.demo", "Enseignant T-11", "teacher", None),
    ("SS-01", "ss01@athar.demo", "Vie étudiante SS-01", "support_staff", None),
    ("SS-02", "ss02@athar.demo", "Vie étudiante SS-02", "support_staff", None),
    ("DIR-01", "direction@athar.demo", "Direction", "leadership", None),
    ("FAM-0002", "famille0002@athar.demo", "Famille de STU-0002", "family", "STU-0002"),
    ("FAM-0003", "famille0003@athar.demo", "Famille de STU-0003", "family", "STU-0003"),
    ("ETU-0002", "etudiant0002@athar.demo", "Étudiant STU-0002", "student", "STU-0002"),
    ("AGENT-1", "agents@athar.demo", "Compte de service agents", "agent", None),
]


def seed_users(session: Session) -> None:
    pw = hash_password(DEMO_PASSWORD)
    for uid, email, name, role, sid in USERS:
        session.add(User(id=uid, email=email, display_name=name, role=role, password_hash=pw, student_id=sid))
    session.commit()


EMAIL = {u[0]: u[1] for u in USERS}
_TOKENS: dict = {}


def as_(c: TestClient, uid: str) -> None:
    """Le client agit désormais en tant que uid (connexion réelle par /auth/login)."""
    key = (id(c), uid)
    if key not in _TOKENS:
        r = c.post("/auth/login", json={"email": EMAIL[uid], "password": DEMO_PASSWORD})
        assert r.status_code == 200, r.text
        _TOKENS[key] = r.json()["access_token"]
    c.headers["Authorization"] = f"Bearer {_TOKENS[key]}"


def _weeks():
    for w in range(12):
        yield w, START + timedelta(weeks=w)


def seed_base(session: Session) -> None:
    for i in range(30):
        sid = f"STU-{i + 1:04d}"
        consents = {"academic_records": True, "surveys": True, "family_contact": i % 5 != 4}
        session.add(Student(id=sid, grade=GRADES[i % len(GRADES)], campus=CAMPUSES[i % 3],
                            language=["fr", "ar", "darja"][i % 3], consents=consents))
        session.add(StudentIdentity(student_id=sid, first_name=FIRST[i], last_name=LAST[i % len(LAST)]))
    session.commit()
    seed_users(session)

    for i in range(30):
        sid = f"STU-{i + 1:04d}"
        base_grade = RNG.uniform(9, 15)
        for w, monday in _weeks():
            # absences : 5 jours ouvrés, taux de base faible
            for d in range(5):
                p = 0.04
                if sid == "STU-0001" and w >= 6 and d in (0, 4):   # transport : lundi/vendredi
                    p = 0.75
                if sid == "STU-0003" and w >= 7:                    # socio-économique
                    p = 0.25
                if sid == "STU-0004" and w == 10 and d in (1, 2, 3):  # fausse alerte : maladie documentée
                    p = 1.0
                if RNG.random() < p:
                    session.add(Event(student_id=sid, date=monday + timedelta(days=d), type="absence",
                                      value=1, source="import_csv"))
            # une note par quinzaine
            if w % 2 == 1:
                subj = SUBJECTS[(w + i) % len(SUBJECTS)]
                g = base_grade + RNG.uniform(-1.5, 1.5)
                if sid == "STU-0002":  # accessibilité : chute seulement à l'écrit
                    g = 14 - (w * 0.6)
                if sid == "STU-0003" and w >= 7:
                    g -= 3
                session.add(Event(student_id=sid, date=monday + timedelta(days=3), type="grade",
                                  value=round(max(0, min(20, g)), 1), subject=subj, source="import_csv"))
    obs = [
        ("STU-0001", 50, "teacher_observation", "Semble fatigué en début de semaine, arrive souvent en retard le lundi.", "teacher:T-07"),
        ("STU-0002", 60, "teacher_observation", "Difficulté à lire le tableau depuis le fond de la salle ; à l'oral, très bonnes réponses.", "teacher:T-03"),
        ("STU-0002", 40, "staff_report", "Note du service médical scolaire : gêne visuelle signalée, consultation conseillée.", "record:medical_office"),
        ("STU-0003", 45, "family_request", "Demande d'information sur l'échelonnement des frais d'inscription.", "family"),
        ("STU-0003", 55, "teacher_observation", "Devoirs rendus en retard ; l'étudiant mentionne un travail le soir.", "teacher:T-11"),
        ("STU-0004", 72, "staff_report", "Certificat médical reçu pour une absence de 3 jours (grippe).", "record:student_affairs"),
    ]
    for sid, day, typ, text, src in obs:
        session.add(Event(student_id=sid, date=START + timedelta(days=day), type=typ, text=text, source=src))
    for name, typ, classes, city, elig, langs in RESOURCES:
        session.add(Resource(name=name, type=typ, support_classes=classes, city=city, eligibility=elig,
                             languages=langs, contact="contact@exemple.tn", description=f"{name} (donnée d'exemple)",
                             last_verified=TODAY - timedelta(days=RNG.randint(10, 200)), is_sample=True))
    session.commit()




def ok(r):
    assert r.status_code < 300, (r.status_code, r.text)
    return r.json()


def seed_cases(c: TestClient) -> None:
    _TOKENS.clear()
    as_(c, "AGENT-1")
    res = {r["name"]: r["id"] for r in ok(c.get("/resources"))}

    # ---------- CASE-2026-001 : transport (point de départ de la démo)
    ok(c.post("/cases", json={"student_id": "STU-0001", "source": "agent1",
                              "reason": "Hausse des absences du lundi et du vendredi depuis 6 semaines", "owner": "CM-01"}))

    # ---------- CASE-2026-002 : accessibilité, parcours complet jusqu'à 'active'
    cid = ok(c.post("/cases", json={"student_id": "STU-0002", "source": "agent1",
                                    "reason": "Baisse régulière des notes à l'écrit", "owner": "CM-01"}))["case_id"]
    ok(c.post(f"/cases/{cid}/situation-report", json={
        "signals": [
            {"indicator": "written_exam_avg", "description": "Moyenne à l'écrit de 13,4 à 7,4 en 12 semaines",
             "value_before": 13.4, "value_after": 7.4, "support_class": "learning",
             "sources": [{"kind": "event", "ref_id": "grades:STU-0002", "excerpt": "notes écrites semaines 1 à 11"}]},
            {"indicator": "board_reading", "description": "Gêne visuelle signalée par le service médical scolaire",
             "support_class": "accessibility",
             "sources": [{"kind": "record", "ref_id": "medical_office", "excerpt": "consultation conseillée"}]}],
        "classes": [{"support_class": "learning", "confidence": 0.81, "justification": "Chute continue à l'écrit uniquement"},
                    {"support_class": "accessibility", "confidence": 0.62, "justification": "Source autorisée : service médical"}],
        "needs_investigation": True, "missing_information": ["Avis de l'étudiant", "Conditions en classe"],
        "proposed_priority": "medium", "summary": "Baisse à l'écrit, oral bon, gêne visuelle signalée.",
        "model_version": "agent1-xgb-0.1"}))
    q = ok(c.post(f"/cases/{cid}/questionnaires", json={
        "respondent_type": "teacher", "language": "fr", "purpose": "Comprendre la différence écrit / oral",
        "questions": [
            {"id": "q1", "text": "Où l'étudiant est-il assis en cours ?", "answer_type": "single_choice",
             "options": ["Devant", "Milieu", "Fond"]},
            {"id": "q2", "text": "Avez-vous remarqué une difficulté à lire les supports projetés ?", "answer_type": "yes_no"},
            {"id": "q3", "text": "Quelle adaptation simple vous semble possible ?", "answer_type": "free_text"}],
        "model_version": "agent1-llm-0.1"}))
    as_(c, "CM-01")
    ok(c.post(f"/cases/{cid}/locks/1", json={"decision": "approve", "target_id": q["id"], "edits": {"recipient_id": "T-03"}}))
    as_(c, "T-03")
    ok(c.post(f"/questionnaires/{q['id']}/answers", json={"respondent_label": "teacher:T-03", "answers": [
        {"question_id": "q1", "value": "Fond"}, {"question_id": "q2", "value": "oui"},
        {"question_id": "q3", "value": "Le placer devant et lui donner les supports imprimés en grand"}]}))
    as_(c, "AGENT-1")
    f = ok(c.post(f"/cases/{cid}/cause-analysis", json={
        "factors": [
            {"support_class": "accessibility", "description": "Difficulté à lire le tableau à distance",
             "status": "confirmed", "confidence": "high",
             "justification": "Observation enseignant + service médical",
             "sources": [{"kind": "questionnaire_answer", "ref_id": f"Q{q['id']}:q2"},
                         {"kind": "record", "ref_id": "medical_office"}]},
            {"support_class": "learning", "description": "Retard accumulé sur les cours écrits",
             "status": "hypothesis", "confidence": "medium", "justification": "Chute des notes écrites seulement",
             "sources": [{"kind": "event", "ref_id": "grades:STU-0002"}]}],
        "unknowns": ["Avis de l'étudiant"], "information_sufficient": True,
        "specialised_assessment_suggested": True,
        "summary": "Une évaluation visuelle spécialisée pourrait être utile. Aucun diagnostic n'est posé.",
        "model_version": "agent2-llm-0.1"}))
    as_(c, "CM-01")
    ok(c.post(f"/cases/{cid}/locks/2", json={"decision": "approve"}))
    as_(c, "AGENT-1")
    f1, f2 = f["factor_ids"]
    p = ok(c.post(f"/cases/{cid}/plans", json={
        "objectives": ["Rendre les supports de cours lisibles", "Remonter la moyenne à l'écrit au-dessus de 10"],
        "actions": [
            {"title": "Placement au premier rang et supports imprimés agrandis", "support_class": "accessibility",
             "owner_role": "teacher", "owner_name": "T-03", "due_date": str(TODAY + timedelta(days=7)),
             "indicator": "Supports agrandis fournis à chaque cours", "target": "100 % des cours sur 4 semaines",
             "expected_outcome": "L'étudiant lit les supports sans gêne", "factor_ids": [f1]},
            {"title": "Orientation vers une consultation visuelle", "support_class": "accessibility",
             "owner_role": "case_manager", "owner_name": "CM-01", "due_date": str(TODAY + timedelta(days=14)),
             "indicator": "Rendez-vous pris", "target": "Rendez-vous sous 2 semaines",
             "expected_outcome": "Une évaluation spécialisée est faite par un professionnel", "factor_ids": [f1]},
            {"title": "Tutorat écrit 2 fois par semaine", "support_class": "learning",
             "owner_role": "support_staff", "owner_name": "SS-02", "due_date": str(TODAY + timedelta(days=30)),
             "indicator": "Moyenne aux écrits", "target": ">= 10/20 au prochain contrôle",
             "expected_outcome": "Rattrapage du retard à l'écrit", "factor_ids": [f2]}],
        "summary": "Adapter l'accès aux supports puis rattraper à l'écrit.", "model_version": "agent3-llm-0.1"}))
    a1, a2, a3 = p["action_ids"]
    ok(c.post(f"/plans/{p['plan_id']}/matches", json={"model_version": "agent4-rag-0.1", "matches": [
        {"action_id": a2, "resource_id": res["Consultation ophtalmologique solidaire"], "score": 0.88,
         "justification": "Besoin visuel, tarif solidaire, à Tunis"},
        {"action_id": a3, "resource_id": res["Tutorat entre pairs du campus"], "score": 0.79,
         "justification": "Soutien écrit gratuit sur le campus"}]}))
    v = ok(c.post(f"/plans/{p['plan_id']}/validate"))
    assert v["verdict"] == "valid", v
    as_(c, "CM-01")
    ok(c.post(f"/cases/{cid}/locks/3", json={"decision": "approve", "target_id": p["plan_id"]}))
    as_(c, "T-03")
    ok(c.patch(f"/actions/{a1}", json={"status": "in_progress"}))

    # ---------- CASE-2026-003 : socio-économique, attend le verrou 2
    as_(c, "SS-02")
    cid = ok(c.post("/cases", json={"student_id": "STU-0003", "source": "staff:student_life",
                                    "reason": "Demande famille sur les frais + devoirs en retard", "owner": "CM-02"}))["case_id"]
    as_(c, "AGENT-1")
    ok(c.post(f"/cases/{cid}/situation-report", json={
        "signals": [{"indicator": "absence_rate", "description": "Absences de 4 % à 25 % depuis 5 semaines",
                     "value_before": 0.04, "value_after": 0.25, "support_class": "attendance_access",
                     "sources": [{"kind": "event", "ref_id": "absences:STU-0003"}]},
                    {"indicator": "grade_avg", "description": "Moyenne en baisse de 3 points",
                     "value_before": 12.1, "value_after": 9.0, "support_class": "learning",
                     "sources": [{"kind": "event", "ref_id": "grades:STU-0003"}]}],
        "classes": [{"support_class": "social_wellbeing", "confidence": 0.71, "justification": "Demande sur les frais"},
                    {"support_class": "attendance_access", "confidence": 0.66, "justification": "Absences en hausse"}],
        "needs_investigation": True, "missing_information": ["Situation financière", "Horaires de travail"],
        "proposed_priority": "high", "model_version": "agent1-xgb-0.1"}))
    q = ok(c.post(f"/cases/{cid}/questionnaires", json={
        "respondent_type": "family", "language": "ar", "purpose": "Comprendre les contraintes financières et horaires",
        "questions": [{"id": "q1", "text": "L'étudiant a-t-il un emploi en parallèle des cours ?", "answer_type": "yes_no"},
                      {"id": "q2", "text": "Combien d'heures par semaine ?", "answer_type": "single_choice",
                       "options": ["< 10 h", "10-20 h", "> 20 h"]},
                      {"id": "q3", "text": "Une aide pour les frais d'inscription serait-elle utile ?", "answer_type": "yes_no"}],
        "model_version": "agent1-llm-0.1"}))
    as_(c, "CM-02")
    ok(c.post(f"/cases/{cid}/locks/1", json={"decision": "approve", "target_id": q["id"]}))
    as_(c, "FAM-0003")
    ok(c.post(f"/questionnaires/{q['id']}/answers", json={"respondent_label": "family", "answers": [
        {"question_id": "q1", "value": "oui"}, {"question_id": "q2", "value": "> 20 h"},
        {"question_id": "q3", "value": None, "prefer_not_to_answer": True}]}))
    as_(c, "AGENT-1")
    ok(c.post(f"/cases/{cid}/cause-analysis", json={
        "factors": [{"support_class": "social_wellbeing", "description": "Travail de plus de 20 h par semaine",
                     "status": "confirmed", "confidence": "high", "justification": "Réponse famille",
                     "sources": [{"kind": "questionnaire_answer", "ref_id": f"Q{q['id']}:q2"}]},
                    {"support_class": "social_wellbeing", "description": "Difficulté à payer les frais",
                     "status": "hypothesis", "confidence": "medium",
                     "justification": "Demande d'échelonnement ; la famille a préféré ne pas répondre à q3",
                     "sources": [{"kind": "event", "ref_id": "family_request:STU-0003"}]}],
        "unknowns": ["Besoin d'aide financière (non répondu)"], "information_sufficient": True,
        "model_version": "agent2-llm-0.1"}))

    # ---------- CASE-2026-004 : fausse alerte, rejetée au verrou 1
    cid = ok(c.post("/cases", json={"student_id": "STU-0004", "source": "agent1",
                                    "reason": "3 jours d'absence consécutifs", "owner": "CM-01"}))["case_id"]
    ok(c.post(f"/cases/{cid}/situation-report", json={
        "signals": [{"indicator": "consecutive_absences", "description": "3 jours d'absence consécutifs",
                     "support_class": "attendance_access", "sources": [{"kind": "event", "ref_id": "absences:STU-0004"}]}],
        "classes": [{"support_class": "attendance_access", "confidence": 0.41, "justification": "Absence courte"}],
        "needs_investigation": True, "proposed_priority": "low", "model_version": "agent1-xgb-0.1"}))
    q = ok(c.post(f"/cases/{cid}/questionnaires", json={
        "respondent_type": "teacher", "purpose": "Vérifier l'absence",
        "questions": [{"id": "q1", "text": "Avez-vous remarqué un changement ?", "answer_type": "free_text"}],
        "model_version": "agent1-llm-0.1"}))
    as_(c, "CM-01")
    ok(c.post(f"/cases/{cid}/locks/1", json={"decision": "reject", "target_id": q["id"],
                                             "reason": "Absence justifiée par certificat médical : fausse alerte",
                                             "edits": {"dismiss_case": True}}))


def backdate(session: Session) -> None:
    """Étale les dates pour que le dashboard (délais, historique) soit réaliste."""
    from datetime import datetime, time, timezone
    from sqlmodel import select
    from .models import Case, HumanValidation

    def at(days_ago: int):
        return datetime.combine(TODAY - timedelta(days=days_ago), time(9, 0), tzinfo=timezone.utc)

    opened = {"CASE-2026-001": 1, "CASE-2026-002": 24, "CASE-2026-003": 12, "CASE-2026-004": 6}
    for cid, d in opened.items():
        case = session.get(Case, cid)
        case.created_at = at(d)
        session.add(case)
    lock_days = {("CASE-2026-002", 1): 21, ("CASE-2026-002", 2): 15, ("CASE-2026-002", 3): 10,
                 ("CASE-2026-003", 1): 9, ("CASE-2026-004", 1): 5}
    for hv in session.exec(select(HumanValidation)):
        if (hv.case_id, hv.lock) in lock_days:
            hv.created_at = at(lock_days[(hv.case_id, hv.lock)])
            session.add(hv)
    session.commit()


def main() -> None:
    from .main import app
    reset_db()
    with Session(engine) as s:
        seed_base(s)
    with TestClient(app) as c:
        seed_cases(c)
        with Session(engine) as s:
            backdate(s)
        as_(c, "CM-01")
        summary = c.get("/dashboard/summary").json()
    print("Base remplie :", summary["total_students"], "étudiants,", summary["total_cases"], "cas")
    print("Statuts :", dict(summary["by_status"]))
    print(f"Comptes de démo (mot de passe {DEMO_PASSWORD}) :")
    for uid, email, _, role, _ in USERS:
        print(f"  {role:20s} {email}")


if __name__ == "__main__":
    main()
