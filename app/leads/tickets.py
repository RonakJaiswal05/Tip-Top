"""Repair tickets (client, 6 Dec 2026): the public status page, the WhatsApp message with the ticket number and the
printed receipt with a QR code.

The ticket number is the only key: the page shows the device, the status steps with dates, the agreed price and an
optional note from the shop, never a name, phone number or email. Lookups are rate-limited per IP, the page is not
indexed and sends no referrer, and a ticket disappears from it 30 days after pickup.
"""
import io
from urllib.parse import quote

from django.conf import settings
from django.http import HttpResponseRedirect
from django.shortcuts import render
from django.utils import timezone, translation
from django.views.decorators.cache import never_cache

from content.texts import fill, texts
from core.page import base_context
from core.routes import page_url

from .models import RepairTicket, normalise_ticket, ticket_number
from .spam import rate_limited

# Steps shown on the status page, in order. "parts" and "closed" only appear when they happened.
STEPS = ["received", "diagnosis", "in_repair", "ready", "collected"]
LOOKUPS_PER_HOUR = 30


def status_text(status: str, lang: str) -> str:
    return texts(lang).get(f"st_{status}") or RepairTicket.Status(status).label


def status_url(ticket: RepairTicket, lang: str | None = None) -> str:
    lang = lang or ticket.language
    return f"{page_url('status', lang)}{ticket.number}/"


def wa_ticket_link(ticket: RepairTicket) -> str:
    """WhatsApp to the customer with the ticket number, the current status and the link to the status page."""
    if not ticket.phone_digits:
        return ""
    lang = "en" if ticket.language == "en" else "de"
    T = texts(lang)
    msg = fill(T.get("wa_ticket") or "{nr}: {s} {u}", nr=ticket.number, d=ticket.device_label, s=status_text(ticket.status, lang),
               u=settings.SITE_URL + status_url(ticket, lang))
    return f"https://wa.me/{ticket.phone_digits}?text={quote(msg)}"


def ticket_message(ticket: RepairTicket) -> tuple[str, str]:
    """(subject, text) of the status message, the same words as the WhatsApp message."""
    lang = "en" if ticket.language == "en" else "de"
    T = texts(lang)
    msg = fill(T.get("wa_ticket") or "{nr}: {s} {u}", nr=ticket.number, d=ticket.device_label, s=status_text(ticket.status, lang),
               u=settings.SITE_URL + status_url(ticket, lang))
    subject = fill(T.get("mail_ticket_subj") or "{nr}", nr=ticket.number, s=status_text(ticket.status, lang))
    return subject, msg


def mail_ticket_link(ticket: RepairTicket) -> str:
    """The status message as an email from the staff member's own mail program (owner, 9 Dec 2026: "Status per E-Mail").
    A mailto link, so it works before the site can send email itself."""
    if not ticket.email:
        return ""
    subject, msg = ticket_message(ticket)
    return f"mailto:{quote(ticket.email, safe='@')}?subject={quote(subject)}&body={quote(msg)}"


def qr_svg(url: str) -> str:
    import qrcode
    import qrcode.image.svg

    img = qrcode.make(url, image_factory=qrcode.image.svg.SvgPathImage, box_size=10, border=2)
    buf = io.BytesIO()
    img.save(buf)
    svg = buf.getvalue().decode()
    return svg[svg.index("<svg"):]


def _timeline(ticket: RepairTicket, lang: str) -> list[dict]:
    """The steps with the date each was reached. A ticket closed without repair ends at that step."""
    reached = {}
    for e in ticket.events.all():
        reached.setdefault(e.status, e.at)  # first time each status was set
    steps = list(STEPS)
    if "prebooked" in reached or ticket.status == "prebooked":  # booked online before coming in (since 10 Dec 2026)
        steps.insert(0, "prebooked")
    if "parts" in reached or ticket.status == "parts":
        steps.insert(steps.index("in_repair"), "parts")
    if ticket.status == "closed":
        steps = [s for s in steps if s in reached and s not in ("ready", "collected")] + ["closed"]
    cur = steps.index(ticket.status) if ticket.status in steps else 0
    out = []
    for i, s in enumerate(steps):
        at = reached.get(s)
        out.append({
            "key": s, "label": status_text(s, lang), "done": i < cur, "current": i == cur,
            "at": timezone.localtime(at) if at and i <= cur else None,
        })
    return out


MONTHS_EN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def _when(at, lang: str) -> str:
    t = timezone.localtime(at)
    if lang == "en":
        return f"{t.day} {MONTHS_EN[t.month - 1]} {t.year}, {t:%H:%M}"
    return f"{t:%d.%m.%Y}, {t:%H:%M} Uhr"


@never_cache
def status_page(request, code: str | None = None):
    lang = translation.get_language()
    if request.GET.get("nr") is not None:  # the form: go to the ticket's own address
        nr = normalise_ticket(request.GET["nr"])
        return HttpResponseRedirect(f"{page_url('status', lang)}{ticket_number(nr)}/" if nr else page_url("status", lang))
    ctx = base_context(request, "status", alt={lg: page_url("status", lg) + (f"{code}/" if code else "") for lg in ("de", "en")})
    T = ctx["T"]
    ticket, error = None, ""
    if code:
        nr = normalise_ticket(code)
        if rate_limited(request, "ticket", LOOKUPS_PER_HOUR, 3600):
            error = T.get("st_rate", "")
        else:
            ticket = RepairTicket.objects.filter(code=nr).select_related("device_model__brand").prefetch_related("events").first()
            if ticket and not ticket.visible():
                ticket = None
            if ticket is None:
                error = T.get("st_notfound", "")
            elif ticket.number != code:
                return HttpResponseRedirect(status_url(ticket, lang))
    from catalog.services import fmt_eur
    from core.models import SiteSettings
    from core.views import wa_link

    S = SiteSettings.load()
    ctx.update({
        "page_title": T.get("st_title", ""), "ticket": ticket, "error": error, "code": code or "",
        "steps": [dict(s, at=_when(s["at"], lang) if s["at"] else "") for s in _timeline(ticket, lang)] if ticket else [],
        "device": (ticket.device or (ticket.device_model.full_name(lang) if ticket.device_model_id else "")) if ticket else "",
        "price": fmt_eur(ticket.price, lang) if ticket and ticket.price is not None else "",
        "updated": fill(T.get("st_updated", "{d}"), d=_when(ticket.status_changed_at, lang)) if ticket else "",
        "ready": ticket is not None and ticket.status == "ready",
        "wa": wa_link(S.whatsapp_number, fill(T.get("wa_ticket_q", ""), nr=ticket.number) if ticket else T.get("wa_general", "")),
    })
    resp = render(request, "site/status.html", ctx, status=404 if code and ticket is None and error != T.get("st_rate") else 200)
    resp["X-Robots-Tag"] = "noindex, nofollow"
    resp["Referrer-Policy"] = "no-referrer"
    return resp
