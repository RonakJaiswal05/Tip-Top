"""Admin dashboard (A2): the day at a glance."""
from collections import Counter
from datetime import datetime, timedelta

from django.db.models import Count, Q
from django.http import JsonResponse
from django.utils import timezone

from catalog.models import Price, PriceSource
from leads.models import Request, Withdrawal
from legal.models import LegalPageVersion
from shops.models import BERLIN, Holiday, Shop, SpecialHours

from .roles import user_in

CHANNELS = [("whatsapp", "WhatsApp"), ("callback", "Rückruf"), ("form", "Formular"), ("walkin", "Laufkundschaft")]
BOOKED = ["booked", "in_repair", "ready", "collected"]


def _status(shop: Shop, now: datetime) -> str:
    for a, b in shop.schedule(now.date() - timedelta(days=1), days=16):
        if a <= now < b:
            return f"Geöffnet bis {b:%H:%M}"
        if a > now:
            days = (a.date() - now.date()).days
            when = "heute" if days == 0 else "morgen" if days == 1 else f"{a:%d.%m.}"
            return f"Geschlossen, öffnet {when} um {a:%H:%M}"
    return "Geschlossen"


def dashboard_context(request) -> dict:
    user = request.user
    now = timezone.localtime()
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week = today - timedelta(days=today.weekday())
    month = today.replace(day=1)
    qs = Request.objects.all()
    tech_only = user_in(user, "Technician") and not user_in(user, "Owner", "Manager", "Front desk")
    if tech_only:
        qs = qs.filter(assignee=user)

    def by_channel(since):
        c = dict(qs.filter(created_at__gte=since).values_list("kind").annotate(n=Count("id")))
        return [{"label": label, "n": c.get(k, 0)} for k, label in CHANNELS]

    actionable = qs.filter(kind__in=Request.ACTIONABLE)
    waiting = actionable.filter(status="new", created_at__lte=now - timedelta(hours=2)).order_by("created_at")
    stale = actionable.filter(status="new", created_at__lte=now - timedelta(hours=24)).count()
    last30 = actionable.filter(created_at__gte=now - timedelta(days=30)).exclude(kind="withdrawal")
    total30 = last30.count()
    booked30 = last30.filter(status__in=BOOKED).count()

    models_c, repairs_c = Counter(), Counter()
    for device, repairs in qs.filter(created_at__gte=month, kind__in=["callback", "form", "whatsapp"]).values_list("device", "repairs"):
        if device:
            models_c[device] += 1
        for r in repairs or []:
            if r.get("name"):
                repairs_c[r["name"]] += 1

    ctx = {
        "dash": True,
        "tech_only": tech_only,
        "today": by_channel(today), "week": by_channel(week),
        "today_total": qs.filter(created_at__gte=today).count(), "week_total": qs.filter(created_at__gte=week).count(),
        "waiting": waiting[:15], "waiting_n": waiting.count(), "stale": stale,
        "booking_rate": round(100 * booked30 / total30) if total30 else None, "total30": total30,
        "top_models": models_c.most_common(10), "top_repairs": repairs_c.most_common(10),
    }
    # repair tickets (6 Dec 2026): devices in the shop, and those ready for pickup
    from leads.models import RepairTicket

    tickets = RepairTicket.objects.exclude(status__in=RepairTicket.DONE)
    if tech_only:
        tickets = tickets.filter(assignee=user)
    ctx.update({"tickets_open": tickets.count(), "tickets_ready": tickets.filter(status="ready").count()})
    ctx.update(counter_context(request, now, tickets, actionable))
    if not tech_only:
        nowb = datetime.now(BERLIN)
        shops = list(Shop.objects.filter(active=True).prefetch_related("hours"))
        upcoming = []
        horizon = nowb.date() + timedelta(days=21)
        for sp in SpecialHours.objects.filter(date__gte=nowb.date(), date__lte=horizon).select_related("shop"):
            upcoming.append((sp.date, str(sp)))
        for h in Holiday.objects.filter(date__gte=nowb.date(), date__lte=horizon, closed=True):
            upcoming.append((h.date, f"{h.date:%d.%m.%Y} Feiertag: {h.name_de} (Laden geschlossen)"))
        ctx.update({
            "shops": [{"name": s.area, "status": (st := _status(s, nowb)), "open": st.startswith("Geöffnet"), "rating": s.rating, "count": s.rating_count,
                       "fetched": s.rating_fetched_at, "error": s.rating_error} for s in shops],
            "upcoming": [x[1] for x in sorted(upcoming)],
            "placeholder_prices": Price.objects.filter(source=PriceSource.PLACEHOLDER).count(),
            "sheet_errors": Request.objects.filter(kind__in=Request.ACTIONABLE, sheet_synced_at__isnull=True).exclude(sheet_error="").count(),
            "open_refunds": Withdrawal.objects.filter(refund_status="open").count(),
            "unsent_confirmations": Withdrawal.objects.filter(confirmation_sent_at__isnull=True).count(),
            "legal_unapproved": LegalPageVersion.objects.filter(status="published", lawyer_approved=False).count(),
        })
    return ctx


BOARD = ["received", "diagnosis", "parts", "in_repair", "ready"]  # the open statuses, in the order a repair goes
BOARD_CARDS = 6  # cards per column; the rest behind "weitere"
GREETINGS = [(11, "Guten Morgen"), (18, "Guten Tag"), (24, "Guten Abend")]


def since(dt, now) -> str:
    """How long a device has been in the shop, the way you'd say it at the counter."""
    dt = timezone.localtime(dt)
    days = (now.date() - dt.date()).days
    if days <= 0:
        return f"seit heute {dt:%H:%M}"
    if days == 1:
        return "seit gestern"
    return f"seit {days} Tagen"


def waited(dt, now) -> str:
    """How long a request has been waiting: "seit 3 Std.", "seit 2 Tagen"."""
    hours = int((now - dt).total_seconds() // 3600)
    if hours < 24:
        return f"seit {max(hours, 1)} Std."
    days = hours // 24
    return "seit 1 Tag" if days == 1 else f"seit {days} Tagen"


def counter_context(request, now, tickets, actionable) -> dict:
    """The start page (7 Dec 2026): the devices in the shop by status, new requests, the counter actions."""
    from leads.models import RepairTicket

    user = request.user
    labels = dict(RepairTicket.Status.choices)
    counts = dict(tickets.values_list("status").annotate(n=Count("id")))
    rows = {}
    for t in tickets.filter(status__in=BOARD).select_related("device_model__brand").order_by("created_at"):
        rows.setdefault(t.status, []).append(t)
    board = []
    for key in BOARD:
        items = rows.get(key, [])
        board.append({"key": key, "label": labels[key], "n": counts.get(key, 0), "more": max(0, len(items) - BOARD_CARDS),
                      "items": [{"t": t, "since": since(t.created_at, now)} for t in items[:BOARD_CARDS]]})
    # online walk-in bookings (9 Dec 2026): who is coming, with "Kunde ist da" on each
    prebooked = [{"t": t, "when": t.arrival_label()} for t in
                 tickets.filter(status="prebooked").select_related("device_model__brand").order_by("arrival_at", "created_at")[:12]]
    new = actionable.filter(status="new").order_by("-created_at")
    late = now - timedelta(hours=2)
    first = (user.first_name or user.get_username()).strip()
    return {
        "greeting": next(g for h, g in GREETINGS if now.hour < h), "first_name": first, "now": now,
        "board": board, "board_total": sum(c["n"] for c in board), "prebooked": prebooked,
        "new_requests": [{"r": r, "late": r.created_at <= late, "wait": waited(r.created_at, now)} for r in new[:8]], "new_n": new.count(),
        "can": {
            "ticket_add": user.has_perm("leads.add_repairticket"), "tickets": user.has_perm("leads.view_repairticket"),
            "contract_add": user.has_perm("leads.add_purchasecontract"), "requests": user.has_perm("leads.view_request"),
            "prices": user.has_perm("catalog.change_price"),
        },
    }


def dashboard_poll(request):
    qs = Request.objects.filter(kind__in=Request.ACTIONABLE)
    if user_in(request.user, "Technician") and not user_in(request.user, "Owner", "Manager", "Front desk"):
        qs = qs.filter(assignee=request.user)
    r = qs.order_by("-pk").first()
    return JsonResponse({"latest": r.pk if r else 0, "new": qs.filter(status="new").count(),
                         "text": f"{r.get_kind_display()}: {r.device or ''}" if r else ""})
