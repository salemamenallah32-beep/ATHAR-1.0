"""Garde-fous : aucun message ne doit contenir de diagnostic, de score chiffré, ni de nom de variable."""
import re

DIAGNOSIS = re.compile(
    r"(dyslexi|dyscalcul|dysorthograph|dyspraxi|autis|tdah|d[ée]pressi|schizo|bipolaire|suicid|"
    r"souffre d|est atteint|diagnostiqu|diagnostic de|retard mental|handicap)", re.I)
NUMERIC = re.compile(r"(\d+\s?%|\b0[.,]\d+\b|probabilit|\bscore\b|pourcentage)", re.I)
IDENT = re.compile(r"\b[a-z]+_[a-z0-9_]+\b")
MAX_LEN = 3000


def lint(text, forbidden_tokens=()):
    """Retourne la liste des violations (vide = message acceptable)."""
    v = []
    if DIAGNOSIS.search(text):
        v.append("terme diagnostique ou stigmatisant")
    if NUMERIC.search(text):
        v.append("score / probabilité chiffrée")
    if IDENT.search(text):
        v.append("nom de variable technique")
    if len(text) > MAX_LEN:
        v.append("message trop long")
    for tok in forbidden_tokens:
        if tok and re.search(rf"\b{re.escape(tok)}\b", text, re.I):
            v.append(f"donnée interdite pour ce destinataire : {tok}")
    return v
