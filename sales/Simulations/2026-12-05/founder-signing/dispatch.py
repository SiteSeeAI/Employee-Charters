"""Last-mile decision for a simulated Founder signing text."""
from collections.abc import Mapping
from urllib.parse import urlsplit

IDENTITY = ("agreement", "version", "envelope", "signer")
KINDS = {"notify_founder", "remind_founder"}

def dispatch(job, provider, gateway):
    """Return sent, suppressed or unknown. Unknown jobs keep their original retry key."""
    if job.get("kind") not in KINDS or job.get("signer") != "Founder":
        return "suppressed"
    if not all(job.get(field) for field in (*IDENTITY, "key")):
        return "unknown"
    try:
        view = provider.current(job["agreement"])
    except Exception:
        return "unknown"
    if not isinstance(view, Mapping):
        return "unknown"
    if any(view.get(field) != job[field] for field in IDENTITY):
        return "suppressed"
    if any(type(view.get(flag)) is not bool for flag in ("active", "signed", "customer_signed")):
        return "unknown"
    if view["signed"] or not view["active"] or not view["customer_signed"]:
        return "suppressed"
    link = view.get("link")
    if not isinstance(link, str) or not link or any(c.isspace() for c in link):
        return "unknown"
    try:
        url = urlsplit(link)
        if url.scheme != "https" or not url.hostname or url.username is not None:
            return "unknown"
        # Discard any link cached at queue time. Approval of this snapshot and
        # enqueue at the modeled carrier boundary must be conditional and idempotent.
        outbound = dict(job, link=link)
        result = gateway.send_if_current(outbound, dict(view), provider)
    except Exception:
        return "unknown"
    return result if result in ("sent", "suppressed") else "unknown"
