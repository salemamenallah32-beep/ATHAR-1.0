"""Reformulation OPTIONNELLE par un LLM (API Anthropic). Le LLM ne reçoit QUE le brouillon déjà
anonymisé (jamais de scores). Son résultat repasse par le linter ; en cas d'échec on garde le modèle.
Nécessite :  pip install anthropic   et   ANTHROPIC_API_KEY.  Modèle : variable ANTHROPIC_MODEL."""
import os

SYSTEM = (
    "Tu reformules des messages scolaires en français. Règles strictes : garde exactement les mêmes informations "
    "et les mêmes étapes ; ton chaleureux, clair, sans jargon ; n'ajoute AUCUN diagnostic, AUCUN chiffre, "
    "AUCUNE information nouvelle ; ne mentionne jamais d'outil statistique ni de score ; conserve la phrase "
    "précisant qu'il ne s'agit pas d'un diagnostic. Réponds uniquement par le corps du message.")


class LLMWriter:
    def __init__(self, client=None, model=None):
        if client is None:
            import anthropic
            client = anthropic.Anthropic()
        self.client = client
        self.model = model or os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5-5")

    def polish(self, role, body):
        try:
            r = self.client.messages.create(
                model=self.model, max_tokens=1200, system=SYSTEM,
                messages=[{"role": "user", "content": f"Destinataire : {role}.\n\nMessage à reformuler :\n\n{body}"}])
            return "".join(b.text for b in r.content if getattr(b, "type", "") == "text").strip() or None
        except Exception as e:                       # réseau, clé absente, quota...
            print(f"  (LLM indisponible : {e}) -> modèle de message conservé")
            return None
