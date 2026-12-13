"""Politique de l'agent : qui est prévenu, quelle spécialité est sollicitée, quelles actions proposer.
Modifiable sans toucher au code : ces règles sont de simples dictionnaires."""

POLICY = {
    "learning_disorder": {
        "label_fr": "difficultés d'apprentissage",
        "specialty": "orthophoniste",
        "specialty_fr": "bilan orthophonique / neuropsychologique",
        "teacher_actions": [
            "Observer pendant 2 semaines : lecture à voix haute, copie, consignes écrites, fatigue sur les tâches de lecture.",
            "Adapter temporairement : consignes orales en plus de l'écrit, temps supplémentaire, exercices plus courts.",
            "Noter vos observations (dates, situations) pour les transmettre au spécialiste.",
        ],
        "admin_actions": [
            "Planifier une rencontre parents / enseignant sous 2 semaines.",
            "Vérifier les aménagements pédagogiques possibles et l'accès à un soutien.",
            "Recueillir l'accord des parents avant toute orientation vers un spécialiste.",
        ],
    },
    "psychological": {
        "label_fr": "bien-être psychologique",
        "specialty": "pedopsychiatre",
        "specialty_fr": "consultation de pédopsychiatrie / psychologie clinique de l'enfant",
        "teacher_actions": [
            "Prendre un moment individuel et bienveillant avec l'élève, sans pression ni étiquette.",
            "Noter factuellement ce que vous observez (comportement, participation, relations), sans interprétation.",
            "Prévenir immédiatement la direction si l'élève exprime une détresse, ou si vous êtes inquiet pour sa sécurité.",
        ],
        "admin_actions": [
            "Mobiliser le psychologue ou le conseiller de l'école pour un premier entretien.",
            "Organiser rapidement une rencontre avec la famille, dans un cadre rassurant.",
            "Recueillir l'accord des parents avant toute orientation vers un spécialiste.",
            "Appliquer le protocole d'urgence de l'établissement si une détresse est exprimée.",
        ],
    },
    "critical_social": {
        "label_fr": "situation sociale / accès à l'école",
        "specialty": "medecin_scolaire",
        "specialty_fr": "avis de la médecine scolaire et orientation vers le service social",
        "teacher_actions": [
            "Rester attentif aux absences, aux retards, au matériel scolaire et à la fatigue de l'élève.",
            "Éviter toute remarque publique sur les absences ou la situation familiale.",
            "Signaler à la direction toute information utile sur les obstacles (transport, ressources).",
        ],
        "admin_actions": [
            "Contacter la famille pour comprendre les obstacles (transport, ressources, organisation).",
            "Solliciter l'assistant(e) social(e) ou le service d'aide aux familles de l'école.",
            "Étudier les aides disponibles (transport, cantine, fournitures).",
            "Recueillir l'accord des parents avant toute transmission à un professionnel de santé.",
        ],
    },
}

# Délais indicatifs pour la relecture humaine (heures)
REVIEW_DEADLINE_H = {"prioritaire": 48, "normale": 168}


def priority(flagged):
    """flagged = liste de (classe, probabilité). Prioritaire si >= 2 classes ou une probabilité très élevée."""
    if len(flagged) >= 2 or any(p >= 0.85 for _, p in flagged):
        return "prioritaire"
    return "normale"
