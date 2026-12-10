"""Invoices from the order page (owner, call of 9 Dec 2026: "Rechnung als PDF, mit Mehrwertsteuer").

A form prefilled from the order (customer, device and repair, agreed price), then a PDF with everything § 14 UStG asks
for: seller's full name and address, VAT ID, invoice date, a number that counts up without gaps, the date of the
service, what was done, net amount, VAT rate and amount, gross total. Prices on the site and at the counter include VAT,
so the amounts entered are gross. A Kleinunternehmer (Settings) gets no VAT lines and the § 19 UStG sentence instead.

An invoice is never edited or deleted. A wrong one is cancelled with a cancellation invoice (Stornorechnung, negative
amounts, its own number), then a new invoice is made.
"""
import io
from datetime import date
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.core.files.base import ContentFile
from django.db import transaction
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from core.models import SiteSettings
from core.roles import user_in

from .models import Invoice, RepairTicket

LINES = 4  # rows on the form
SMALL_INVOICE = Decimal("250")  # up to this total the customer's address is not required (§ 33 UStDV)


def _check_access(request):
    if not user_in(request.user, "Owner", "Manager", "Front desk"):
        raise PermissionDenied


def _eur(v) -> str:
    q = Decimal(v).quantize(Decimal("0.01"), ROUND_HALF_UP)
    s = f"{abs(q):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{'-' if q < 0 else ''}{s} €"


def _amount(raw):
    """'139', '139,00', '1.299,50' or '139.00' -> Decimal; None if it isn't a positive amount."""
    s = str(raw or "").replace("€", "").replace(" ", "").strip()
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    try:
        d = Decimal(s)
    except (InvalidOperation, ValueError):
        return None
    return d.quantize(Decimal("0.01"), ROUND_HALF_UP) if Decimal("0") < d < Decimal("100000") else None


def create_view(request, pk):
    _check_access(request)
    t = get_object_or_404(RepairTicket.objects.select_related("device_model__brand"), pk=pk)
    S = SiteSettings.load()
    errors = []
    first = f"{t.device_label}: {t.repair}" if t.device_label else t.repair
    form = {
        "customer_name": t.name, "customer_address": t.address, "service_date": timezone.localdate().isoformat(),
        "payment": Invoice.Payment.CASH,
        "lines": [{"text": first, "amount": f"{t.price:.2f}".replace(".", ",") if t.price is not None else ""}]
                 + [{"text": "", "amount": ""} for _ in range(LINES - 1)],
    }
    if request.method == "POST":
        P = request.POST
        form = {
            "customer_name": P.get("customer_name", "").strip()[:160], "customer_address": P.get("customer_address", "").strip()[:500],
            "service_date": P.get("service_date", ""), "payment": P.get("payment", "cash"),
            "lines": [{"text": P.get(f"text{i}", "").strip()[:300], "amount": P.get(f"amount{i}", "").strip()} for i in range(LINES)],
        }
        lines = []
        for i, ln in enumerate(form["lines"]):
            if not ln["text"] and not ln["amount"]:
                continue
            a = _amount(ln["amount"])
            if not ln["text"] or a is None:
                errors.append(f"Position {i + 1}: bitte Beschreibung und Betrag (z. B. 139,00) eintragen.")
                continue
            lines.append({"text": ln["text"], "amount": f"{a:.2f}"})
        if not lines and not errors:
            errors.append("Bitte mindestens eine Position mit Betrag eintragen.")
        if not form["customer_name"]:
            errors.append("Bitte den Namen des Kunden eintragen.")
        try:
            service = date.fromisoformat(form["service_date"])
        except ValueError:
            service = None
            errors.append("Bitte das Leistungsdatum eintragen (Tag der Reparatur).")
        total = sum((Decimal(x["amount"]) for x in lines), Decimal("0"))
        if total > SMALL_INVOICE and not form["customer_address"]:
            errors.append("Über 250 € braucht die Rechnung die Adresse des Kunden.")
        if form["payment"] not in Invoice.Payment.values:
            form["payment"] = Invoice.Payment.CASH
        if not errors:
            with transaction.atomic():
                now = timezone.now()
                # lock the year's numbers so two invoices at once can't get the same number
                list(Invoice.objects.select_for_update().filter(number__startswith=f"RE-{now:%Y}-").values_list("id", flat=True))
                inv = Invoice.objects.create(
                    number=Invoice.next_number(timezone.localtime(now).year), ticket=t, issued_at=now, service_date=service,
                    customer_name=form["customer_name"], customer_address=form["customer_address"], lines=lines,
                    vat_rate=S.vat_rate, small_business=S.small_business, total=total, payment=form["payment"], created_by=request.user,
                )
                inv.pdf.save(f"{inv.number}.pdf", ContentFile(build_pdf(inv)), save=True)
            if form["customer_address"] and not t.address:
                RepairTicket.objects.filter(pk=t.pk).update(address=form["customer_address"])
            messages.success(request, f"Rechnung {inv.number} erstellt.")
            return redirect("admin:leads_repairticket_change", t.pk)
    return render(request, "admin/leads/invoice_form.html", {
        "t": t, "form": form, "errors": errors, "S": S, "payments": Invoice.Payment.choices,
        "title": f"Rechnung für Auftrag {t.number}", "opts": RepairTicket._meta, "has_view_permission": True,
    })


def pdf_view(request, pk):
    _check_access(request)
    inv = get_object_or_404(Invoice, pk=pk)
    if not inv.pdf:
        inv.pdf.save(f"{inv.number}.pdf", ContentFile(build_pdf(inv)), save=True)
    return FileResponse(inv.pdf.open("rb"), content_type="application/pdf", filename=f"{inv.number}.pdf")


@transaction.atomic
def cancel(inv: Invoice, user) -> Invoice:
    """A cancellation invoice for inv: same lines with negative amounts, its own number."""
    if inv.is_cancellation or Invoice.objects.filter(cancels=inv).exists():
        raise ValueError("already cancelled")
    now = timezone.now()
    list(Invoice.objects.select_for_update().filter(number__startswith=f"RE-{now:%Y}-").values_list("id", flat=True))
    st = Invoice.objects.create(
        number=Invoice.next_number(timezone.localtime(now).year), ticket=inv.ticket, cancels=inv, issued_at=now,
        service_date=inv.service_date, customer_name=inv.customer_name, customer_address=inv.customer_address,
        lines=[{"text": x["text"], "amount": f"{-Decimal(x['amount']):.2f}"} for x in inv.lines],
        vat_rate=inv.vat_rate, small_business=inv.small_business, total=-inv.total, payment=inv.payment, created_by=user,
    )
    st.pdf.save(f"{st.number}.pdf", ContentFile(build_pdf(st)), save=True)
    return st


def build_pdf(inv: Invoice) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    from xml.sax.saxutils import escape

    from shops.models import Shop

    S = SiteSettings.load()
    shop = inv.ticket.shop if inv.ticket_id and inv.ticket.shop_id else Shop.objects.filter(active=True).order_by("order").first()
    street = shop.street if shop else "Beusselstraße 18"
    place = f"{shop.postal_code} {shop.city}" if shop else "10553 Berlin"
    title = f"Stornorechnung {inv.number}" if inv.is_cancellation else f"Rechnung {inv.number}"

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm, bottomMargin=18 * mm,
                            title=title, author=S.business_name)
    ss = getSampleStyleSheet()
    p = ParagraphStyle("p", parent=ss["BodyText"], fontSize=10, leading=14)
    small = ParagraphStyle("s", parent=p, fontSize=8.5, leading=11.5, textColor=colors.HexColor("#3A3F4B"))
    h = ParagraphStyle("h", parent=ss["Heading1"], fontSize=18, leading=22, spaceAfter=2)
    right = ParagraphStyle("r", parent=p, alignment=2)
    e = lambda s: escape(str(s or "")).replace("\n", "<br/>")  # noqa: E731

    seller = f"<b>{e(S.business_name)}</b><br/>Inhaber {e(S.owner_name)}<br/>{e(street)}<br/>{e(place)}"
    contact = f"Telefon {e(S.phone_display)}<br/>{e(S.contact_email)}" + (f"<br/>USt-IdNr. {e(S.vat_id)}" if S.vat_id else "")
    head = Table([[Paragraph(seller, p), Paragraph(contact, right)]], colWidths=[95 * mm, None])
    head.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))

    issued = timezone.localtime(inv.issued_at)
    meta_rows = [("Rechnungsnummer", inv.number), ("Rechnungsdatum", f"{issued:%d.%m.%Y}"),
                 ("Leistungsdatum", f"{inv.service_date:%d.%m.%Y}")]
    if inv.ticket_id:
        meta_rows.append(("Auftrag", inv.ticket.number))
    if inv.is_cancellation:
        meta_rows.append(("Storniert", f"Rechnung {inv.cancels.number} vom {timezone.localtime(inv.cancels.issued_at):%d.%m.%Y}"))
    meta = Table([[Paragraph(a, small), Paragraph(f"<b>{e(b)}</b>", p)] for a, b in meta_rows], colWidths=[35 * mm, None])
    meta.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (-1, -1), 1)]))
    customer = Paragraph(f"<b>{e(inv.customer_name)}</b>" + (f"<br/>{e(inv.customer_address)}" if inv.customer_address else ""), p)
    top = Table([[customer, meta]], colWidths=[85 * mm, None])
    top.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))

    rows = [[Paragraph("<b>Pos.</b>", small), Paragraph("<b>Leistung</b>", small), Paragraph("<b>Betrag</b>", ParagraphStyle("rs", parent=small, alignment=2))]]
    for i, x in enumerate(inv.lines, 1):
        rows.append([Paragraph(str(i), p), Paragraph(e(x["text"]), p), Paragraph(_eur(x["amount"]), right)])
    net, vat, gross = inv.amounts()
    rate = f"{Decimal(inv.vat_rate).normalize():f}".replace(".", ",")
    if inv.small_business:
        sums = [("Gesamtbetrag", _eur(gross))]
    else:
        sums = [("Nettobetrag", _eur(net)), (f"Umsatzsteuer {rate} %", _eur(vat)), ("Gesamtbetrag", _eur(gross))]
    for label, val in sums:
        bold = label == "Gesamtbetrag"
        rows.append(["", Paragraph(f"<b>{label}</b>" if bold else label, right), Paragraph(f"<b>{val}</b>" if bold else val, right)])
    n = len(inv.lines)
    tbl = Table(rows, colWidths=[12 * mm, None, 32 * mm], repeatRows=1)
    tbl.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, 0), 0.8, colors.black),
        ("LINEBELOW", (0, n), (-1, n), 0.5, colors.HexColor("#9AA0AC")), ("LINEABOVE", (1, -1), (-1, -1), 0.8, colors.black),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4), ("LEFTPADDING", (0, 0), (0, -1), 0),
    ]))

    pay = dict(Invoice.Payment.choices).get(inv.payment, "")
    notes = []
    if inv.is_cancellation:
        notes.append(f"Diese Stornorechnung hebt die Rechnung {e(inv.cancels.number)} vollständig auf.")
    elif pay:
        notes.append(f"Betrag dankend erhalten ({e(pay)}) am {issued:%d.%m.%Y}." if inv.payment != Invoice.Payment.TRANSFER
                     else "Bitte überweisen Sie den Betrag unter Angabe der Rechnungsnummer.")
    if inv.small_business:
        notes.append("Gemäß § 19 UStG wird keine Umsatzsteuer berechnet.")
    else:
        notes.append("Alle Beträge enthalten die gesetzliche Umsatzsteuer.")
    if S.invoice_note:
        notes.append(e(S.invoice_note))

    story = [head, Spacer(1, 14 * mm), top, Spacer(1, 10 * mm), Paragraph(e(title), h), Spacer(1, 4 * mm), tbl, Spacer(1, 8 * mm)]
    story += [Paragraph(x, p) for x in notes]
    story += [Spacer(1, 12 * mm), Paragraph(
        f"{e(S.business_name)} · Inhaber {e(S.owner_name)} · {e(street)}, {e(place)}"
        + (f" · USt-IdNr. {e(S.vat_id)}" if S.vat_id else ""), small)]
    doc.build(story)
    return buf.getvalue()
