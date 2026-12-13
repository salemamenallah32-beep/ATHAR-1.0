"""Vocabulaire partagé par toute l'équipe (backend, agents, orchestrateur, dashboard).

Ne renommez pas une valeur sans prévenir l'équipe : ces chaînes circulent dans le JSON.
"""
from enum import Enum


class SupportClass(str, Enum):
    """Les 4 classes de besoin (Agent 1, multi-label)."""
    LEARNING = "learning"
    ATTENDANCE_ACCESS = "attendance_access"
    SOCIAL_WELLBEING = "social_wellbeing"
    ACCESSIBILITY = "accessibility"  # seulement si une source autorisée le confirme


class CaseStatus(str, Enum):
    """Statut du cas = état du graphe LangGraph (M5)."""
    NEW = "new_case"                                   # phase 1 : cas créé
    ROUTINE_MONITORING = "routine_monitoring"          # phase 2 : pas de signal, sortie
    NEEDS_INVESTIGATION = "needs_investigation"        # phase 2 : info insuffisante -> questionnaires
    SURVEY_PENDING_APPROVAL = "survey_pending_approval"  # phase 3 : attend verrou 1
    SURVEYS_SENT = "surveys_sent"                      # phase 3 : envoyés
    INCOMPLETE_RESPONSES = "incomplete_responses"      # phase 3 : relance
    RESPONSES_COMPLETE = "responses_complete"          # phase 3 : toutes les réponses -> Agent 2
    CAUSE_ANALYSIS_PENDING = "cause_analysis_pending"  # phase 4 : attend verrou 2
    PLANNING = "planning"                              # phases 5-7 : Agent 3, 4, validateur
    PLAN_PENDING_APPROVAL = "plan_pending_approval"    # phase 8 : attend verrou 3
    ACTIVE = "active"                                  # phase 8 : plan activé
    FOLLOW_UP_REVIEW = "follow_up_review"              # phase 9 : attend verrou 4
    CLOSED = "closed"                                  # fin


class Priority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"  # escalade immédiate vers la personne référente


class Confidence(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class EventType(str, Enum):
    """Donnée brute importée (entrée A) ou saisie (entrée B)."""
    ABSENCE = "absence"
    GRADE = "grade"
    PROGRESS = "progress"
    COMPLAINT = "complaint"
    TEACHER_OBSERVATION = "teacher_observation"
    FAMILY_REQUEST = "family_request"
    STAFF_REPORT = "staff_report"
    SELF_CHECKIN = "self_checkin"


class RespondentType(str, Enum):
    FAMILY = "family"
    TEACHER = "teacher"
    SUPPORT_STAFF = "support_staff"
    STUDENT = "student"


class QuestionnaireStatus(str, Enum):
    DRAFT = "draft"              # généré par Agent 1
    APPROVED = "approved"        # verrou 1 OK
    SENT = "sent"
    ANSWERED = "answered"
    INCOMPLETE = "incomplete"
    REJECTED = "rejected"


class FactorStatus(str, Enum):
    CONFIRMED = "confirmed"      # soutenu par une source validée
    HYPOTHESIS = "hypothesis"    # toujours affiché comme tel, jamais un diagnostic
    UNKNOWN = "unknown"          # manquant ou contradictoire


class PlanStatus(str, Enum):
    DRAFT = "draft"                    # Agent 3
    NEEDS_REVISION = "needs_revision"  # validateur (Agent 5)
    VALIDATED = "validated"            # validateur OK, attend verrou 3
    APPROVED = "approved"              # verrou 3
    REJECTED = "rejected"
    SUPERSEDED = "superseded"          # remplacé par une nouvelle version


class ActionStatus(str, Enum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    DELAYED = "delayed"
    NOT_AVAILABLE = "not_available"
    CANCELLED = "cancelled"


class ResourceType(str, Enum):
    EDUCATIONAL = "educational"
    SOCIAL = "social"
    ACCESSIBILITY = "accessibility"
    HEALTH = "health"
    TRANSPORT = "transport"
    FINANCIAL = "financial"


class LockNumber(int, Enum):
    """Les 4 verrous humains du parcours."""
    SURVEY = 1        # questionnaire approuvé
    CAUSES = 2        # analyse des causes validée
    PLAN = 3          # approbation finale du plan
    FOLLOW_UP = 4     # maintenir / adapter / clôturer


class LockDecision(str, Enum):
    APPROVE = "approve"
    MODIFY = "modify"   # le relecteur a modifié, nouvelle version
    REJECT = "reject"
    # verrou 2 : demander plus d'investigation
    MORE_INFO = "more_info"
    # verrou 4
    MAINTAIN = "maintain"
    ADAPT = "adapt"
    CLOSE = "close"


class Role(str, Enum):
    ADMIN = "admin"
    CASE_MANAGER = "case_manager"
    TEACHER = "teacher"
    SUPPORT_STAFF = "support_staff"
    AUTHORIZED_REVIEWER = "authorized_reviewer"
    FOLLOW_UP_STAFF = "follow_up_staff"
    LEADERSHIP = "leadership"
    FAMILY = "family"            # lié à un student_id
    STUDENT = "student"          # lié à un student_id
    AGENT = "agent"              # compte de service : agents + orchestrateur


class FollowUpEvolution(str, Enum):
    PROGRESS = "progress"
    INSUFFICIENT_PROGRESS = "insufficient_progress"
    NEW_SIGNAL = "new_signal"


class FollowUpProposal(str, Enum):
    MAINTAIN = "maintain"
    PROPOSE_CLOSURE = "propose_closure"
    ADAPT_PLAN = "adapt_plan"        # retour Agent 3
    REASSESS = "reassess"            # retour Agent 1
