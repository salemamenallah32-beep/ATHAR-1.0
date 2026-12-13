"""Escalade de risque urgent (lacune n°1 de l'architecture).

Un texte (plainte, observation, réponse) qui évoque violence, abus ou auto-agression
ne doit pas attendre le pipeline : le cas passe en priorité 'urgent' et l'audit le trace.
C'est un filet de sécurité par mots-clés, pas une analyse : un humain décide toujours.
"""
import re

URGENT_PATTERNS = [
    r"suicid", r"me tuer", r"en finir", r"automutil", r"me faire du mal", r"self[- ]harm", r"kill myself",
    r"violence", r"frapp[ée]", r"battu", r"abus", r"harc[eè]lement", r"agress", r"menac",
    r"انتحار", r"عنف", r"تحرش",
]
_URGENT = re.compile("|".join(URGENT_PATTERNS), re.IGNORECASE)


def urgent_hits(*texts: str | None) -> list[str]:
    hits = []
    for t in texts:
        if t:
            hits += [m.group(0) for m in _URGENT.finditer(t)]
    return sorted(set(hits))
