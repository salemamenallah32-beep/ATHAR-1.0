"""Envoi des messages APPROUVÉS uniquement. Un message au spécialiste exige le consentement parental."""
from .outbox import Outbox, now


def send_approved(ob: Outbox, channel, consent):
    """consent : dict/Series {student_id: 'yes'|'pending'|'no'}. Retourne la liste des événements."""
    events = []
    for m in ob.list("approved"):
        if m["requires_consent"] and consent.get(m["student_id"], "no") != "yes":
            ob.set_status(m["id"], "held_no_consent", "agent", error="consentement parental absent")
            events.append((m["id"], "held_no_consent"))
            continue
        try:
            res = channel.send(m["recipient"], m["subject"], m["body"], m["id"])
            if channel.live:
                ob.set_status(m["id"], "sent", "agent", sent_at=now())
                events.append((m["id"], "sent"))
            else:
                ob.audit("agent", "dry_run_send", m["id"], res)
                events.append((m["id"], "dry_run"))
        except Exception as e:
            ob.set_status(m["id"], "failed", "agent", error=str(e))
            events.append((m["id"], "failed"))
    return events
