"""Rédaction des messages (modèles en français). Aucun diagnostic, aucun chiffre du modèle.
Parents : langage simple et bienveillant. Enseignant / direction : actions concrètes.
Médecin : demande d'avis avec l'identifiant pseudonyme uniquement (jamais le nom de l'élève)."""
from najda.config import FR_CLASS
from najda.features_fr import FEATURE_THEME

from .policy import POLICY, REVIEW_DEADLINE_H

NOT_A_DIAGNOSIS = ("Ce message est un signal de vigilance issu d'un outil d'aide au repérage, "
                   "relu par un membre du personnel. Ce n'est pas un diagnostic.")


def themes(features, k=3):
    out = []
    for f in features:
        t = FEATURE_THEME.get(f)
        if t and t not in out:
            out.append(t)
    return out[:k]


def _bullets(items):
    return "\n".join(f"- {i}" for i in items)


def draft_parent(case, school):
    n = case["first_name"]
    parts = []
    for c in case["classes"]:
        name = c["name"]
        if name == "learning_disorder":
            parts.append(f"l'équipe a remarqué que {n} pourrait avoir besoin d'un accompagnement pour ses apprentissages")
        elif name == "psychological":
            parts.append(f"l'équipe souhaite prendre des nouvelles du bien-être de {n} à l'école")
        else:
            parts.append(f"l'équipe aimerait comprendre si {n} rencontre des difficultés pratiques pour venir à l'école, et proposer un soutien")
    body = (
        f"Bonjour,\n\nNous vous écrivons au sujet de {n}. Suite à un suivi régulier, " + " ; ".join(parts) + ".\n\n"
        "Il n'y a rien d'alarmant dans ce message : nous préférons simplement en parler tôt, avec vous, pour trouver ensemble "
        "ce qui peut aider.\n\n"
        "Prochaine étape : nous vous proposons une courte rencontre avec l'enseignant et la direction. "
        "Si cela vous semble utile, un professionnel de santé pourra aussi être consulté, uniquement avec votre accord. "
        "Aucune information ne sera transmise à un médecin sans votre consentement.\n\n"
        f"Vous pouvez répondre à ce message ou contacter la direction de l'école {school}.\n\n"
        f"Cordialement,\nLa direction de l'école {school}\n\n{NOT_A_DIAGNOSIS}"
    )
    return f"Un échange à propos de {n}", body


def draft_teacher(case, school):
    sections = []
    for c in case["classes"]:
        p = POLICY[c["name"]]
        th = themes(c["factors"])
        seen = ("Points d'attention relevés : " + ", ".join(th) + ".") if th else "Points d'attention : voir le dossier."
        sections.append(f"### {p['label_fr'].capitalize()}\n{seen}\nActions suggérées :\n{_bullets(p['teacher_actions'])}")
    body = (
        f"Bonjour,\n\nL'outil d'aide au repérage a signalé des points d'attention pour {case['first_name']} "
        f"(classe de niveau {case['grade']}). Vos observations sont déterminantes : confirmez-les ou corrigez-les.\n\n"
        + "\n\n".join(sections) +
        f"\n\nMerci de transmettre vos observations à la direction sous {REVIEW_DEADLINE_H[case['priority']] // 24} jours.\n\n"
        f"Cordialement,\nL'équipe d'appui de l'école {school}\n\n{NOT_A_DIAGNOSIS}")
    return f"Observation demandée : {case['first_name']}", body


def draft_admin(case, school):
    sections = []
    for c in case["classes"]:
        p = POLICY[c["name"]]
        th = themes(c["factors"])
        sections.append(f"### {p['label_fr'].capitalize()}\nPoints d'attention : {', '.join(th) if th else 'voir le dossier'}.\n"
                        f"Spécialiste envisagé (avec accord des parents) : {p['specialty_fr']}.\nActions :\n{_bullets(p['admin_actions'])}")
    tag = "[PRIORITAIRE] " if case["priority"] == "prioritaire" else ""
    deadline = REVIEW_DEADLINE_H[case["priority"]]
    body = (
        f"Bonjour,\n\nDossier {case['student_id']} ({case['first_name']}, niveau {case['grade']}), priorité {case['priority']}. "
        f"Relecture souhaitée sous {deadline} h.\n\n" + "\n\n".join(sections) +
        "\n\nRappels : (1) les messages aux parents, à l'enseignant et au spécialiste sont en attente de votre validation ; "
        "(2) toute transmission à un médecin exige le consentement des parents ; (3) l'outil n'établit aucun diagnostic.\n\n"
        f"Cordialement,\nOutil d'aide au repérage, école {school}")
    return f"{tag}Dossier {case['student_id']} à examiner", body


def draft_doctor(case, cls, school, reply_to):
    """Demande d'avis : identifiant pseudonyme uniquement, thèmes observés, aucun score, aucun nom."""
    p = POLICY[cls["name"]]
    th = themes(cls["factors"], k=4)
    body = (
        f"Bonjour Docteur / Madame, Monsieur,\n\nL'école {school} sollicite votre avis pour un élève (identifiant pseudonyme "
        f"{case['student_id']}, niveau scolaire {case['grade']}), dans le cadre d'un repérage scolaire : "
        f"{p['label_fr']}.\n\n"
        f"Motif d'orientation envisagé : {p['specialty_fr']}.\n"
        f"Points relevés par l'équipe éducative sur les 12 dernières semaines : {', '.join(th) if th else 'voir échange avec la famille'}.\n\n"
        "Cette demande est envoyée avec l'accord des parents. Il s'agit d'un signal de vigilance, non d'un diagnostic. "
        "Le nom de l'élève et ses coordonnées seront communiqués par la famille ou par la direction lors de la prise de rendez-vous.\n\n"
        f"Réponse ou prise de rendez-vous : {reply_to}\n\nCordialement,\nLa direction de l'école {school}")
    return f"Demande d'avis : {case['student_id']} ({p['label_fr']})", body
