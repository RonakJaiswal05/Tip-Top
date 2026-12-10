"""Request inbox (A6), withdrawals (A8) and purchase contracts (A7) in the admin."""
import csv
import re
from datetime import timedelta

from django.contrib import admin, messages
from django.db.models import Q
from django.http import HttpResponse
from django.urls import reverse
from django.utils import timezone
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from core.roles import RoleAdminMixin, user_in

from .models import PurchaseContract, Request, RequestPhoto, Withdrawal

STATUS_COLOURS = {
    "new": "#3048F0", "contacted": "#8A5A00", "booked": "#1FA67A", "in_repair": "#6B46C1", "ready": "#0E7490",
    "collected": "#5A606E", "lost": "#B3261E",
}


class KindFilter(admin.SimpleListFilter):
    title = "Art"
    parameter_name = "art"

    """Defaults to the requests staff have to work; 'Alle Arten' also shows WhatsApp starts and sale offers."""

    def lookups(self, request, model_admin):
        return ([("actionable", "Zu bearbeiten (Rückruf, Formular, Ankauf mit Fotos, Widerruf, Laufkundschaft)"), ("all", "Alle Arten")]
                + list(Request.Kind.choices))

    def queryset(self, request, qs):
        v = self.value() or "actionable"
        if v == "actionable":
            return qs.filter(kind__in=Request.ACTIONABLE)
        if v == "all":
            return qs
        return qs.filter(kind=v)

    def choices(self, changelist):
        current = self.value() or "actionable"
        for value, label in self.lookup_choices:
            yield {"selected": current == value, "query_string": changelist.get_query_string({self.parameter_name: value}),
                   "display": label}


class WaitingFilter(admin.SimpleListFilter):
    title = "Wartet"
    parameter_name = "wartet"

    def lookups(self, request, model_admin):
        return [("2h", "Neu seit über 2 Stunden"), ("24h", "Ohne Status seit über 24 Stunden")]

    def queryset(self, request, qs):
        hours = {"2h": 2, "24h": 24}.get(self.value())
        if hours:
            return qs.filter(kind__in=Request.ACTIONABLE, status=Request.Status.NEW, created_at__lte=timezone.now() - timedelta(hours=hours))
        return qs


# One-tap WhatsApp status messages (owner, 27 Nov 2026: live tracking dropped; he updates chosen customers himself).
# The texts are page texts (Inhalte > Texte, wa_status_progress / wa_status_ready), in the customer's language.
WA_STATUS = [("wa_status_progress", "In Bearbeitung", "Dein Gerät ist in Bearbeitung.", "Your device is being repaired."),
             ("wa_status_ready", "Abholbereit", "Dein Gerät ist fertig und kann abgeholt werden.", "Your device is ready for pickup.")]


def wa_status_links(r) -> list[tuple[str, str]]:
    """(label, wa.me link with the prefilled text) for a request with a phone number."""
    from urllib.parse import quote

    from content.texts import texts

    if not r.phone_digits:
        return []
    lang = "en" if r.language == "en" else "de"
    tx = texts(lang)
    return [(label, f"https://wa.me/{r.phone_digits}?text={quote(tx.get(key) or (en if lang == 'en' else de))}")
            for key, label, de, en in WA_STATUS]


@admin.action(description="Ausgewählte als CSV exportieren")
def export_csv(modeladmin, request, queryset):
    if not user_in(request.user, "Owner", "Manager"):
        messages.error(request, "Exporte sind Inhaber und Filialleitung vorbehalten.")
        return None
    resp = HttpResponse(content_type="text/csv; charset=utf-8")
    resp["Content-Disposition"] = f'attachment; filename="anfragen-{timezone.localdate():%Y-%m-%d}.csv"'
    resp.write("﻿")
    w = csv.writer(resp, delimiter=";")
    w.writerow(["Nr.", "Eingegangen", "Art", "Status", "Name", "Telefon", "E-Mail", "Gerät", "Reparatur", "Preis", "Beschreibung",
                "Reparaturweg", "Kontakt", "Filiale", "Zuständig", "Sprache"])
    for r in queryset.select_related("shop", "assignee"):
        w.writerow([r.pk, timezone.localtime(r.created_at).strftime("%d.%m.%Y %H:%M"), r.get_kind_display(), r.get_status_display(),
                    r.name, r.phone, r.email, r.device, r.repairs_text, r.total_text, r.problem, r.get_method_display() if r.method else "",
                    r.get_contact_via_display() if r.contact_via else "", r.shop or "", r.assignee or "", r.language])
    return resp


def _set_status(status):
    @admin.action(description=f"Status: {Request.Status(status).label}")
    def act(modeladmin, request, queryset):
        n = 0
        for r in queryset:
            if status == Request.Status.LOST and not r.lost_reason:
                continue
            r.status = status
            r.save()
            n += 1
        messages.success(request, f"{n} Anfragen auf „{Request.Status(status).label}“ gesetzt.")
    act.__name__ = f"set_{status}"
    return act


class WithdrawalInline(admin.StackedInline):
    model = Withdrawal
    can_delete = False
    extra = 0
    readonly_fields = ["reference", "device", "message", "received_at", "confirmation_to", "confirmation_sent_at",
                       "confirmation_error", "confirmation_subject", "confirmation_body"]
    fields = ["reference", "device", "message", "received_at", "confirmation_to", "confirmation_sent_at", "confirmation_error",
              "confirmation_subject", "confirmation_body", "refund_status", "refunded_at"]


class PhotoInline(admin.TabularInline):
    """Buyback photos: thumbnails link to the full photo, both served only to signed-in staff (never from /media/)."""

    model = RequestPhoto
    extra = 0
    can_delete = True
    fields = ["preview", "size", "created_at"]
    readonly_fields = ["preview", "size", "created_at"]
    verbose_name_plural = "Fotos (werden nach 30 Tagen gelöscht, wenn kein Ankaufvertrag folgt)"

    # Photos have no admin page of their own: whoever may see a request sees its photos, whoever may change it may
    # remove one (for example a photo sent by mistake).
    def has_add_permission(self, request, obj=None):
        return False

    def has_view_permission(self, request, obj=None):
        return request.user.has_perm("leads.view_request")

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return request.user.has_perm("leads.change_request")

    @admin.display(description="Foto")
    def preview(self, p):
        if not p.pk:
            return "–"
        full = reverse("admin:leads_request_photo", args=[p.request_id, p.pk])
        thumb = reverse("admin:leads_request_photo", args=[p.request_id, p.pk]) + "?thumb=1"
        return format_html('<a href="{}" target="_blank" rel="noopener"><img src="{}" alt="Foto {}" '
                           'style="height:120px;border-radius:6px;object-fit:cover"></a>', full, thumb, p.pk)

    @admin.display(description="Größe")
    def size(self, p):
        return f"{p.width} × {p.height} px" if p.width else "–"


@admin.register(Request)
class RequestAdmin(RoleAdminMixin, admin.ModelAdmin):
    list_display = ["number", "received", "kind_badge", "status_badge", "name", "phone_link", "wa_status", "device", "repairs_text", "total_text",
                    "shop", "assignee", "sheet"]
    list_display_links = ["number", "name"]
    list_filter = [KindFilter, "status", WaitingFilter, "assignee", "language", ("created_at", admin.DateFieldListFilter)]
    show_facets = admin.ShowFacets.NEVER
    search_fields = ["name", "phone", "email", "device", "repairs_text", "problem", "notes", "withdrawal__reference"]
    date_hierarchy = "created_at"
    list_per_page = 50
    actions = [_set_status(s) for s in ("contacted", "booked", "in_repair", "ready", "collected")] + [export_csv, "make_ticket"]
    autocomplete_fields = ["device_model"]
    readonly_fields = ["created_at", "kind", "language", "source", "repairs_view", "first_contact_at", "status_changed_at",
                       "notified_at", "sheet_synced_at", "sheet_error_view", "quick_contact"]
    inlines = [PhotoInline, WithdrawalInline]

    def get_inlines(self, request, obj):
        if obj and obj.kind == Request.Kind.OFFER:
            return [PhotoInline]
        if obj and obj.kind == Request.Kind.WITHDRAWAL:
            return [WithdrawalInline]
        return []
    fieldsets = [
        (None, {"fields": [("kind", "created_at"), ("status", "lost_reason"), ("shop", "assignee"), "quick_contact"]}),
        ("Kunde", {"fields": [("name", "phone", "email"), "contact_via"]}),
        ("Gerät und Reparatur", {"fields": [("category", "device", "device_model"), "repairs_text", "repairs_view",
                                            ("total_text", "total_amount"), "problem", ("method", "condition")]}),
        ("Intern", {"fields": ["notes"]}),
        ("Verlauf", {"classes": ["collapse"], "fields": [("first_contact_at", "status_changed_at"), ("notified_at", "sheet_synced_at"),
                                                         "sheet_error_view", ("language", "source")]}),
    ]
    role_perms = {"view": ["Owner", "Manager", "Front desk", "Technician"], "change": ["Owner", "Manager", "Front desk", "Technician"],
                  "add": ["Owner", "Manager", "Front desk"], "delete": ["Owner"]}

    class Media:
        js = ["admin/tiptop/inbox.js"]
        css = {"all": ["admin/tiptop/admin.css"]}

    @admin.action(description="Reparaturauftrag anlegen (Gerät abgegeben)")
    def make_ticket(self, request, queryset):
        """Opens a new repair ticket filled in from the request; the staff checks it and saves."""
        from django.shortcuts import redirect

        r = queryset.first()
        if queryset.count() != 1:
            messages.warning(request, "Bitte genau eine Anfrage auswählen.")
            return None
        return redirect(f"{reverse('admin:leads_repairticket_add')}?request={r.pk}")

    def get_queryset(self, request):
        qs = super().get_queryset(request).select_related("shop", "assignee")
        # Technicians only see requests assigned to them (A1 matrix)
        if user_in(request.user, "Technician") and not user_in(request.user, "Owner", "Manager", "Front desk") and not request.user.is_superuser:
            qs = qs.filter(assignee=request.user)
        return qs

    @admin.display(description="Nr.", ordering="pk")
    def number(self, r):
        return f"#{r.pk}"

    @admin.display(description="Eingegangen", ordering="created_at")
    def received(self, r):
        local = timezone.localtime(r.created_at)
        late = r.status == Request.Status.NEW and r.is_actionable and timezone.now() - r.created_at > timedelta(hours=2)
        return format_html('<span class="{}">{}</span>', "tt-late" if late else "", local.strftime("%d.%m. %H:%M"))

    @admin.display(description="Art", ordering="kind")
    def kind_badge(self, r):
        return format_html('<span class="tt-badge tt-k-{}">{}</span>', r.kind, r.get_kind_display())

    @admin.display(description="Status", ordering="status")
    def status_badge(self, r):
        return format_html('<span class="tt-badge" style="background:{};color:#fff">{}</span>', STATUS_COLOURS.get(r.status, "#555"),
                           r.get_status_display())

    @admin.display(description="Telefon")
    def phone_link(self, r):
        if not r.phone:
            return r.email or "–"
        return format_html('<a href="tel:{}">{}</a>', r.phone, r.phone)

    @admin.display(description="Status per WhatsApp")
    def wa_status(self, r):
        links = wa_status_links(r)
        if not links:
            return "–"
        return format_html(" ".join(['<a href="{}" target="_blank" rel="noopener" class="tt-wa">{}</a>'] * len(links)),
                           *[x for label, url in links for x in (url, label)])

    @admin.display(description="Sheet", boolean=True)
    def sheet(self, r):
        return bool(r.sheet_synced_at) if r.is_actionable else None

    @admin.display(description="Kontakt")
    def quick_contact(self, r):
        if not r.pk:
            return "–"
        parts = []
        if r.phone:
            parts.append(format_html('<a class="button" href="tel:{}">Anrufen</a>', r.phone))
        if r.phone_digits:
            parts.append(format_html('<a class="button" href="https://wa.me/{}" target="_blank" rel="noopener">WhatsApp</a>', r.phone_digits))
            for label, url in wa_status_links(r):
                parts.append(format_html('<a class="button" href="{}" target="_blank" rel="noopener" title="WhatsApp mit fertigem Text öffnen">'
                                         'WhatsApp: {}</a>', url, label))
        if r.email:
            parts.append(format_html('<a class="button" href="mailto:{}">E-Mail</a>', r.email))
        if r.kind not in (Request.Kind.WITHDRAWAL, Request.Kind.SALE, Request.Kind.OFFER):
            for t in r.tickets.all():
                parts.append(format_html('<a class="button" href="{}">Auftrag {}</a>', reverse("admin:leads_repairticket_change", args=[t.pk]), t.number))
            parts.append(format_html('<a class="button" href="{}?request={}">Reparaturauftrag anlegen</a>',
                                     reverse("admin:leads_repairticket_add"), r.pk))
        return format_html(" ".join(["{}"] * len(parts)), *parts) if parts else "–"

    @admin.display(description="Positionen")
    def repairs_view(self, r):
        if not r.repairs:
            return "–"
        rows = "".join(
            format_html("<tr><td>{}</td><td>{}</td><td style='text-align:right'>{}</td></tr>", x.get("name") or x.get("key"),
                        {"p": "Premium", "o": "Original"}.get(x.get("tier"), ""),
                        ("ab " if x.get("from") else "") + (f"{x['price']:.0f} €" if x.get("price") is not None else "auf Anfrage"))
            for x in r.repairs
        )
        # rows are escaped by format_html above; they must not be used as a format string again (visitor data)
        return mark_safe(f"<table>{rows}</table>")

    @admin.display(description="Sheet-Fehler")
    def sheet_error_view(self, r):
        return r.sheet_error or "–"

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if not change and obj.is_actionable:
            from django.db import transaction

            from .tasks import sync_to_sheet

            transaction.on_commit(lambda: sync_to_sheet.delay(obj.pk))

    def get_urls(self):
        from django.urls import path

        return [path("poll/", self.admin_site.admin_view(self.poll), name="leads_request_poll"),
                path("<int:rid>/photo/<int:pid>/", self.admin_site.admin_view(self.photo), name="leads_request_photo"),
                ] + super().get_urls()

    def photo(self, request, rid, pid):
        """Stream a buyback photo to staff who may see the request. Private: no caching, never indexed."""
        from django.http import FileResponse, Http404

        if not self.has_view_permission(request):
            raise Http404
        req = self.get_queryset(request).filter(pk=rid).first()
        p = RequestPhoto.objects.filter(pk=pid, request=req).first() if req else None
        f = (p.thumb if request.GET.get("thumb") and p and p.thumb else p.image) if p else None
        if not f:
            raise Http404
        resp = FileResponse(f.open("rb"), content_type="image/jpeg")
        resp["Cache-Control"] = "private, no-store"
        resp["X-Robots-Tag"] = "noindex"
        return resp

    def poll(self, request):
        """Latest actionable request for the inbox's 5-second check (no personal data beyond what the inbox shows)."""
        from django.http import JsonResponse

        qs = self.get_queryset(request).filter(kind__in=Request.ACTIONABLE).order_by("-pk")
        r = qs.first()
        return JsonResponse({"latest": r.pk if r else 0, "text": f"{r.get_kind_display()}: {r.device or ''}" if r else ""})


@admin.register(Withdrawal)
class WithdrawalAdmin(RoleAdminMixin, admin.ModelAdmin):
    list_display = ["received_at", "name", "reference", "confirmation_to", "confirmation_ok", "refund_status"]
    list_filter = ["refund_status", ("received_at", admin.DateFieldListFilter)]
    search_fields = ["request__name", "confirmation_to", "reference", "device"]
    readonly_fields = ["request_link", "reference", "device", "message", "received_at", "confirmation_to", "confirmation_sent_at",
                       "confirmation_error", "confirmation_subject", "confirmation_body"]
    fields = ["request_link", "reference", "device", "message", "received_at", "confirmation_to", "confirmation_sent_at",
              "confirmation_error", "confirmation_subject", "confirmation_body", "refund_status", "refunded_at"]
    actions = ["resend"]
    role_perms = {"view": ["Owner", "Manager", "Front desk"], "change": ["Owner", "Manager"], "add": [], "delete": []}

    def has_add_permission(self, request):
        return False

    @admin.display(description="Name", ordering="request__name")
    def name(self, w):
        return w.request.name

    @admin.display(description="Bestätigung gesendet", boolean=True)
    def confirmation_ok(self, w):
        return bool(w.confirmation_sent_at)

    @admin.display(description="Anfrage")
    def request_link(self, w):
        return format_html('<a href="{}">#{}</a>', reverse("admin:leads_request_change", args=[w.request_id]), w.request_id)

    @admin.action(description="Bestätigung erneut senden (nur wenn noch nicht gesendet)")
    def resend(self, request, queryset):
        from .tasks import send_withdrawal_confirmation

        ok = sum(1 for w in queryset if send_withdrawal_confirmation(w.pk, inline=True))
        messages.info(request, f"{ok} von {queryset.count()} Bestätigungen gesendet.")


@admin.register(PurchaseContract)
class PurchaseContractAdmin(RoleAdminMixin, admin.ModelAdmin):
    list_display = ["number", "created_at", "seller", "device", "imei", "price", "status", "has_pdf"]
    list_filter = ["status", "payment", ("created_at", admin.DateFieldListFilter)]
    search_fields = ["number", "seller_first_name", "seller_last_name", "imei", "device", "id_number"]
    readonly_fields = ["number", "status", "signed_at", "pdf_link", "created_at", "data_erased_at", "complete_link"]
    autocomplete_fields = ["offer_request"]
    fieldsets = [
        (None, {"fields": [("number", "status"), ("shop", "staff"), "offer_request", "complete_link"]}),
        ("Verkäufer", {"fields": [("seller_first_name", "seller_last_name"), "seller_street", ("seller_postal_code", "seller_city"),
                                  "seller_birth_date", ("id_type", "id_number")]}),
        ("Gerät", {"fields": [("category", "device"), ("imei", "storage_colour"), "accessories"]}),
        ("Prüfung", {"fields": [("check_screen", "check_battery_health"), "check_activation_lock_off", "check_water", "check_notes",
                                ("blocklist_checked", "blocklist_clear"), "blocklist_reference"]}),
        ("Kaufpreis", {"fields": [("price", "payment"), "iban"]}),
        ("Abschluss", {"fields": [("data_erased", "data_erased_at"), "signed_at", "pdf_link", "created_at"]}),
    ]
    role_perms = {"view": ["Owner", "Manager", "Front desk"], "change": ["Owner", "Manager", "Front desk"],
                  "add": ["Owner", "Manager", "Front desk"], "delete": ["Owner"]}

    def get_readonly_fields(self, request, obj=None):
        ro = list(super().get_readonly_fields(request, obj))
        if obj and obj.status == PurchaseContract.Status.COMPLETED:
            # a signed contract is a record: only the data-erasure note may still change
            ro += [f.name for f in obj._meta.fields if f.name not in ("data_erased",) and f.name not in ro and f.editable]
        return ro

    @admin.display(description="Verkäufer", ordering="seller_last_name")
    def seller(self, c):
        return c.seller_name

    @admin.display(description="PDF", boolean=True)
    def has_pdf(self, c):
        return bool(c.pdf)

    @admin.display(description="Vertrag (PDF)")
    def pdf_link(self, c):
        return format_html('<a href="{}" target="_blank">PDF öffnen</a>', reverse("admin:leads_purchasecontract_pdf", args=[c.pk])) if c.pdf else "–"

    @admin.display(description="Unterschrift")
    def complete_link(self, c):
        if not c.pk:
            return "Erst speichern, dann unterschreiben lassen."
        if c.status == PurchaseContract.Status.COMPLETED:
            return f"Unterschrieben am {timezone.localtime(c.signed_at):%d.%m.%Y %H:%M}"
        return format_html('<a class="button" href="{}">Prüfen und am Tablet unterschreiben lassen</a>',
                           reverse("admin:leads_purchasecontract_sign", args=[c.pk]))

    def save_model(self, request, obj, form, change):
        if not obj.staff_id:
            obj.staff = request.user
        super().save_model(request, obj, form, change)

    def get_urls(self):
        from django.urls import path

        from .contracts import pdf_view, sign_view

        return [
            path("<int:pk>/sign/", self.admin_site.admin_view(sign_view), name="leads_purchasecontract_sign"),
            path("<int:pk>/pdf/", self.admin_site.admin_view(pdf_view), name="leads_purchasecontract_pdf"),
        ] + super().get_urls()


# ---------- Repair tickets (client, 6 Dec 2026) ----------
from .models import Invoice, RepairTicket, TicketEvent, TicketNote  # noqa: E402

def _ticket_status(status):
    @admin.action(description=f"Status: {RepairTicket.Status(status).label}")
    def act(modeladmin, request, queryset):
        n = 0
        for t in queryset:
            if t.status != status:
                t.status = status
                t._changed_by = request.user
                t.save()
                n += 1
        messages.success(request, f"{n} Aufträge auf „{RepairTicket.Status(status).label}“ gesetzt. Die Statusseite zeigt es sofort.")
    act.__name__ = f"ticket_{status}"
    return act


class TicketEventInline(admin.TabularInline):
    model = TicketEvent
    extra = 0
    can_delete = False
    classes = ["tt-inline"]
    fields = ["when", "status", "user"]
    readonly_fields = fields

    @admin.display(description="Zeit")
    def when(self, e):
        return f"{timezone.localtime(e.at):%d.%m.%Y, %H:%M} Uhr" if e and e.pk else ""
    verbose_name_plural = "Statusverlauf (mit Datum und Uhrzeit, steht so auch auf der Statusseite)"

    def has_add_permission(self, request, obj=None):
        return False


class TicketNoteInline(admin.TabularInline):
    """Several internal notes, each with who wrote it and when (owner, 9 Dec 2026). The empty row at the end is for a
    new note; only the owner can delete one."""
    model = TicketNote
    extra = 1
    classes = ["tt-inline"]
    fields = ["text", "author", "when"]
    readonly_fields = ["author", "when"]

    @admin.display(description="Zeit")
    def when(self, n):
        return f"{timezone.localtime(n.created_at):%d.%m.%Y, %H:%M} Uhr" if n and n.pk else "wird beim Speichern eingetragen"
    verbose_name = "Notiz"
    verbose_name_plural = "Interne Notizen (sieht nur das Team, nie der Kunde)"

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        field = super().formfield_for_dbfield(db_field, request, **kwargs)
        if db_field.name == "text":
            field.widget.attrs.update(rows=2, placeholder="Neue Notiz, z. B. „Kunde zahlt bar“ oder „Display bestellt“")
            field.required = False
        return field

    def has_delete_permission(self, request, obj=None):
        return user_in(request.user, "Owner")


class TicketStatusFilter(admin.SimpleListFilter):
    """Status as chips above the list (template admin/leads/repairticket/change_list.html); "Offen" is every order not
    yet collected or closed."""
    title = "Status"
    parameter_name = "status"

    def lookups(self, request, model_admin):
        return [("offen", "Offen")] + list(RepairTicket.Status.choices)

    def queryset(self, request, qs):
        v = self.value()
        if v == "offen":
            return qs.exclude(status__in=RepairTicket.DONE)
        if v in RepairTicket.Status.values:
            return qs.filter(status=v)
        return qs


@admin.register(RepairTicket)
class RepairTicketAdmin(RoleAdminMixin, admin.ModelAdmin):
    # 7 Dec 2026: every column fits a laptop screen (status right after the number, repair under the device, name and
    # phone in one cell); one shop and one person, so no shop or technician filter; bulk actions below the list
    list_display = ["order_col", "status_col", "device_col", "customer_col", "wa_col", "created_col"]
    list_display_links = ["order_col", "device_col"]
    list_filter = [TicketStatusFilter, ("created_at", admin.DateFieldListFilter)]
    search_fields = ["code", "name", "phone", "email", "device", "device_model__name", "repair"]
    search_help_text = "Auftragsnummer (wie auf dem Abholschein), Name oder Telefonnummer"
    show_facets = admin.ShowFacets.NEVER
    actions_on_top = False
    actions_on_bottom = True
    list_per_page = 50
    actions = [_ticket_status(s) for s in RepairTicket.Status.values]
    autocomplete_fields = ["device_model"]
    raw_id_fields = ["request"]
    readonly_fields = ["number_col", "links", "online_col", "invoices_col", "created_by", "status_changed_at", "updated_at"]
    inlines = [TicketNoteInline, TicketEventInline]
    fieldsets = [
        (None, {"fields": [("number_col", "status"), "links", "public_note"]}),
        ("Online angemeldet", {"fields": ["online_col"]}),
        ("Gerät und Reparatur", {"fields": [("device_model", "device"), "repair", "price"]}),
        ("Kunde", {"fields": [("name", "phone", "email"), "address", "language"]}),
        ("Rechnung", {"fields": ["invoices_col"]}),
        ("Techniker", {"fields": ["assignee"]}),
        ("Weitere Angaben", {"classes": ["collapse"], "fields": ["request", ("created_at", "created_by"), ("status_changed_at", "updated_at")]}),
    ]
    role_perms = {"view": ["Owner", "Manager", "Front desk", "Technician"], "change": ["Owner", "Manager", "Front desk", "Technician"],
                  "add": ["Owner", "Manager", "Front desk"], "delete": ["Owner"]}

    class Media:
        css = {"all": ["admin/tiptop/admin.css"]}
        js = ["admin/tiptop/ticket.js"]

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("device_model__brand", "assignee")

    def get_fieldsets(self, request, obj=None):
        fs = super().get_fieldsets(request, obj)
        drop = set()
        if not (obj and obj.source == RepairTicket.Source.ONLINE):
            drop.add("Online angemeldet")
        if not obj:
            drop.add("Rechnung")
        return [f for f in fs if f[0] not in drop]

    def changeform_view(self, request, object_id=None, form_url="", extra_context=None):
        # one order at a time: no "save and add another" (after saving a new order its page opens, with the receipt)
        return super().changeform_view(request, object_id, form_url, dict(extra_context or {}, show_save_and_add_another=False))

    def changelist_view(self, request, extra_context=None):
        from django.db.models import Count

        counts = dict(RepairTicket.objects.values_list("status").annotate(n=Count("id")))
        cur = request.GET.get("status", "")
        chips = [("", "Alle", sum(counts.values())),
                 ("offen", "Offen", sum(n for k, n in counts.items() if k not in RepairTicket.DONE))]
        chips += [(k, label, counts.get(k, 0)) for k, label in RepairTicket.Status.choices]
        extra = {"tt_chips": [{"v": v, "label": label, "n": n, "on": v == cur,
                               "url": "?" + (f"status={v}" if v else "")} for v, label, n in chips]}
        return super().changelist_view(request, dict(extra_context or {}, **extra))

    def response_add(self, request, obj, post_url_continue=None):
        if "_save" in request.POST:  # straight to the order page: print the receipt, send the WhatsApp message
            from django.http import HttpResponseRedirect

            messages.success(request, f"Auftrag {obj.number} angelegt. Jetzt Abholschein drucken und Gerät-Aufkleber aufkleben.")
            return HttpResponseRedirect(reverse("admin:leads_repairticket_change", args=[obj.pk]))
        return super().response_add(request, obj, post_url_continue)

    def save_formset(self, request, form, formset, change):
        if formset.model is TicketNote:
            for n in formset.save(commit=False):
                if not n.text.strip():
                    continue  # an empty row is not a note
                if not n.pk:
                    n.author = request.user
                n.save()
            for n in formset.deleted_objects:
                n.delete()
            return
        super().save_formset(request, form, formset, change)

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        field = super().formfield_for_dbfield(db_field, request, **kwargs)
        # no pencil, plus, red X or eye next to the device and the technician: from inside an order they would edit or
        # delete a catalogue device or a user account
        w = getattr(field, "widget", None)
        if db_field.name in ("device_model", "assignee") and hasattr(w, "can_add_related"):
            w.can_add_related = w.can_change_related = w.can_delete_related = w.can_view_related = False
        if db_field.name == "address":
            w.attrs.update(rows=3, cols=60)
        return field

    def get_search_results(self, request, queryset, search_term):
        """The number as printed on the receipt ("482913", "482 913", older "TT-NWA-4Q3") finds the order too; the code is
        stored without spaces or dashes."""
        qs, dup = super().get_search_results(request, queryset, search_term)
        digits = re.sub(r"[\s-]", "", search_term or "")
        if digits.isdigit() and len(digits) == 6:
            qs = qs | queryset.filter(code=digits)
        m = re.fullmatch(r"\s*(?:tt)?[-\s]*([a-z0-9]{3})[-\s]*([a-z0-9]{3})\s*", search_term or "", re.I)
        if m:
            qs = qs | queryset.filter(code=(m.group(1) + m.group(2)).upper())
        return qs, dup

    def get_changeform_initial_data(self, request):
        from shops.models import Shop

        data = super().get_changeform_initial_data(request)
        shop = Shop.objects.filter(active=True).order_by("order").first()
        if shop:
            data.setdefault("shop", shop.pk)
        rid = request.GET.get("request")
        if rid and rid.isdigit():
            r = Request.objects.filter(pk=int(rid)).first()
            if r:
                data.update({"request": r.pk, "name": r.name, "phone": r.phone, "email": r.email, "language": r.language or "de",
                             "device_model": r.device_model_id, "device": "" if r.device_model_id else r.device,
                             "repair": r.repairs_text or r.problem[:400], "price": r.total_amount})
        return data

    def save_model(self, request, obj, form, change):
        if "_arrived" in request.POST and obj.status == RepairTicket.Status.PREBOOKED:
            obj.status = RepairTicket.Status.RECEIVED  # "Kunde ist da": the device is handed in now
        if not change:
            obj.created_by = request.user
        if not obj.shop_id:  # one shop: no field for it on the form
            from shops.models import Shop

            obj.shop = Shop.objects.filter(active=True).order_by("order").first()
        obj._changed_by = request.user
        super().save_model(request, obj, form, change)
        if not change and obj.request_id and obj.request.status in (Request.Status.NEW, Request.Status.CONTACTED, Request.Status.BOOKED):
            obj.request.status = Request.Status.IN_REPAIR
            obj.request.save()

    @admin.display(description="Auftragsnummer", ordering="code")
    def number_col(self, t):
        return t.number if t.code else "wird beim Speichern vergeben"

    @admin.display(description="Auftrag", ordering="code")
    def order_col(self, t):  # the list's short heading; the order page keeps "Auftragsnummer"
        return t.number

    @admin.display(description="Kunde", ordering="name")
    def customer_col(self, t):
        if not t.phone:
            return t.name or "–"
        return format_html('{}<br><a href="tel:{}">{}</a>', t.name or "", t.phone, t.phone)

    @admin.display(description="Datum", ordering="created_at")
    def created_col(self, t):
        at = timezone.localtime(t.created_at)
        return format_html('{}<span class="tt-sub">{} Uhr</span>', f"{at:%d.%m.%Y}", f"{at:%H:%M}")

    @admin.display(description="Gerät und Reparatur", ordering="device")
    def device_col(self, t):
        if not t.repair:
            return t.device_label or "–"
        return format_html('{}<span class="tt-sub">{}</span>', t.device_label or "–", t.repair)

    @admin.display(description="Status", ordering="status")
    def status_col(self, t):
        # the start page's colour per status: a dot and the label in that colour (static/admin/tiptop/admin.css, .tt-s-*)
        return format_html('<span class="tt-st tt-s-{}"><span class="tt-dot" aria-hidden="true"></span>{}</span>', t.status,
                           t.get_status_display())

    @admin.display(description="WhatsApp")
    def wa_col(self, t):
        from .tickets import wa_ticket_link

        url = wa_ticket_link(t)
        return format_html('<a href="{}" target="_blank" rel="noopener" class="tt-wa" title="WhatsApp mit Auftragsnummer, Status und Link zur Statusseite">Senden</a>', url) if url else "–"

    @admin.display(description="Für den Kunden")
    def links(self, t):
        from django.conf import settings

        from .tickets import mail_ticket_link, status_url, wa_ticket_link

        if not t.pk:
            return "Nach dem Speichern: Abholschein und Gerät-Aufkleber drucken, Status per WhatsApp oder E-Mail senden."
        parts = []
        if t.status == RepairTicket.Status.PREBOOKED:
            parts.append(mark_safe('<button type="submit" name="_arrived" value="1" class="button tt-arrived" '
                                   'title="Setzt den Status auf „Angenommen“ und speichert">Kunde ist da: Gerät annehmen</button>'))
        parts += [format_html('<a class="button" href="{}" target="_blank">Abholschein drucken</a>',
                              reverse("admin:leads_repairticket_slip", args=[t.pk])),
                  format_html('<a class="button" href="{}" target="_blank">Gerät-Aufkleber drucken</a>',
                              reverse("admin:leads_repairticket_sticker", args=[t.pk])),
                  format_html('<a class="button" href="{}" target="_blank" rel="noopener">Statusseite öffnen</a>',
                              settings.SITE_URL + status_url(t))]
        wa = wa_ticket_link(t)
        if wa:
            parts.append(format_html('<a class="button tt-wa-btn" href="{}" target="_blank" rel="noopener" '
                                     'title="Öffnet WhatsApp mit Auftragsnummer, Status und Link zur Statusseite">WhatsApp: Status senden</a>', wa))
        mail = mail_ticket_link(t)
        if mail:
            parts.append(format_html('<a class="button" href="{}" title="Öffnet Ihr E-Mail-Programm mit demselben Text wie die '
                                     'WhatsApp-Nachricht">E-Mail: Status senden</a>', mail))
        hint = "" if t.phone or t.email else format_html('<p class="help">Für WhatsApp oder E-Mail bitte Telefonnummer oder E-Mail eintragen.</p>')
        return format_html('<div class="tt-linkrow">' + "".join(["{}"] * len(parts)) + "</div>{}", *parts, hint)

    @admin.display(description="Anmeldung")
    def online_col(self, t):
        if not t.pk or t.source != RepairTicket.Source.ONLINE:
            return "–"
        rows = [("Kommt vorbei", t.arrival_label() or "–"),
                ("Angemeldet am", f"{timezone.localtime(t.created_at):%d.%m.%Y, %H:%M} Uhr")]
        if t.customer_note:
            rows.append(("Nachricht vom Kunden", t.customer_note))
        if t.confirmed_at:
            rows.append(("Gerät abgegeben", f"{timezone.localtime(t.confirmed_at):%d.%m.%Y, %H:%M} Uhr"))
        else:
            rows.append(("Hinweis", "Kommt der Kunde nicht, wird die Anmeldung 48 Stunden nach dem Anmelden automatisch gelöscht."))
        return format_html("<dl class=\"tt-dl\">{}</dl>", format_html("".join(["<dt>{}</dt><dd>{}</dd>"] * len(rows)),
                                                                   *[x for r in rows for x in r]))

    @admin.display(description="Rechnungen")
    def invoices_col(self, t):
        if not t.pk:
            return "–"
        items = [format_html('<li><a href="{}" target="_blank">{}</a> · {} · {} €{}</li>',
                             reverse("admin:leads_invoice_pdf", args=[i.pk]), i.number,
                             f"{timezone.localtime(i.issued_at):%d.%m.%Y}", f"{i.total:.2f}".replace(".", ","),
                             " (storniert)" if hasattr(i, "cancelled_by") else "")
                 for i in t.invoices.all().order_by("issued_at")]
        btn = format_html('<a class="button" href="{}">Rechnung erstellen (PDF)</a>', reverse("admin:leads_repairticket_invoice", args=[t.pk]))
        return format_html("{}{}", format_html("<ul class=\"tt-inv\">{}</ul>", mark_safe("".join(items))) if items else "", btn)

    def get_urls(self):
        from django.urls import path

        from . import invoices

        return [path("<int:pk>/abholschein/", self.admin_site.admin_view(self.slip), name="leads_repairticket_slip"),
                path("<int:pk>/aufkleber/", self.admin_site.admin_view(self.sticker), name="leads_repairticket_sticker"),
                path("<int:pk>/rechnung/", self.admin_site.admin_view(invoices.create_view), name="leads_repairticket_invoice"),
                path("<int:pk>/angekommen/", self.admin_site.admin_view(self.arrived), name="leads_repairticket_arrived"),
                ] + super().get_urls()

    def arrived(self, request, pk):
        """"Kunde ist da" from the start page: the online booking becomes a normal order (status Angenommen)."""
        from django.http import Http404, HttpResponseNotAllowed, HttpResponseRedirect

        if request.method != "POST":
            return HttpResponseNotAllowed(["POST"])
        t = RepairTicket.objects.filter(pk=pk).first()
        if t is None or not self.has_change_permission(request, t):
            raise Http404
        if t.status == RepairTicket.Status.PREBOOKED:
            t.status = RepairTicket.Status.RECEIVED
            t._changed_by = request.user
            t.save()
            messages.success(request, f"Auftrag {t.number}: Gerät angenommen. Jetzt Abholschein drucken.")
        return HttpResponseRedirect(reverse("admin:leads_repairticket_change", args=[t.pk]))

    def sticker(self, request, pk):
        """Sticker for the device with the same number (owner, 9 Dec 2026), 62 x 29 mm."""
        return self.slip(request, pk, mode="sticker")

    def slip(self, request, pk, mode="slip"):
        """Printable receipt for the customer: ticket number, device, repair, date and a QR code to the status page."""
        from django.conf import settings
        from django.http import Http404
        from django.shortcuts import render
        from django.utils.safestring import mark_safe

        from core.models import SiteSettings
        from core.routes import page_url

        from .tickets import qr_svg, status_text, status_url

        t = RepairTicket.objects.filter(pk=pk).select_related("device_model__brand", "shop").first()
        if t is None or not self.has_view_permission(request, t):
            raise Http404
        lang = "en" if t.language == "en" else "de"
        url = settings.SITE_URL + status_url(t, lang)
        page = (settings.SITE_URL + page_url("status", lang)).split("://", 1)[-1].rstrip("/")  # where to type the number
        S = SiteSettings.load()
        return render(request, "admin/leads/ticket_slip.html", {
            "t": t, "lang": lang, "url": url, "page": page, "qr": mark_safe(qr_svg(url)), "status": status_text(t.status, lang), "S": S,
            "shop": t.shop, "created": timezone.localtime(t.created_at), "mode": mode,
            "fmt": "a6" if request.GET.get("format") == "a6" else "62",
            "slip_url": reverse("admin:leads_repairticket_slip", args=[t.pk]),
            "sticker_url": reverse("admin:leads_repairticket_sticker", args=[t.pk]),
        })


@admin.register(Invoice)
class InvoiceAdmin(RoleAdminMixin, admin.ModelAdmin):
    """Invoices (owner, 9 Dec 2026). Made from the order page; never edited or deleted, a mistake is cancelled."""
    list_display = ["number", "issued_col", "customer_name", "total_col", "ticket_col", "pdf_col"]
    list_display_links = ["number"]
    search_fields = ["number", "customer_name", "ticket__code"]
    list_filter = [("issued_at", admin.DateFieldListFilter)]
    show_facets = admin.ShowFacets.NEVER
    actions = ["cancel_invoices"]
    readonly_fields = ["number", "issued_at", "service_date", "customer_name", "customer_address", "lines_col", "vat_rate",
                       "small_business", "total", "payment", "ticket", "cancels", "created_by", "pdf_col"]
    fields = readonly_fields
    role_perms = {"view": ["Owner", "Manager", "Front desk"], "change": ["Owner", "Manager", "Front desk"],
                  "add": [], "delete": []}

    def has_add_permission(self, request):
        return False  # from the order page: "Rechnung erstellen"

    def has_delete_permission(self, request, obj=None):
        return False

    def get_urls(self):
        from django.urls import path

        from . import invoices

        return [path("<int:pk>/pdf/", self.admin_site.admin_view(invoices.pdf_view), name="leads_invoice_pdf")] + super().get_urls()

    @admin.display(description="Datum", ordering="issued_at")
    def issued_col(self, i):
        return f"{timezone.localtime(i.issued_at):%d.%m.%Y}"

    @admin.display(description="Betrag", ordering="total")
    def total_col(self, i):
        return f"{i.total:.2f} €".replace(".", ",") + (" (Storno)" if i.is_cancellation else "")

    @admin.display(description="Auftrag")
    def ticket_col(self, i):
        if not i.ticket_id:
            return "–"
        return format_html('<a href="{}">{}</a>', reverse("admin:leads_repairticket_change", args=[i.ticket_id]), i.ticket.number)

    @admin.display(description="PDF")
    def pdf_col(self, i):
        return format_html('<a href="{}" target="_blank">PDF öffnen</a>', reverse("admin:leads_invoice_pdf", args=[i.pk]))

    @admin.display(description="Positionen")
    def lines_col(self, i):
        return format_html("<br>".join(["{} · {} €"] * len(i.lines)), *[x for ln in i.lines for x in (ln["text"], ln["amount"])])

    @admin.action(description="Stornieren (erstellt eine Stornorechnung)")
    def cancel_invoices(self, request, queryset):
        from . import invoices

        if not user_in(request.user, "Owner", "Manager"):
            messages.error(request, "Stornieren dürfen nur Inhaber und Manager.")
            return
        done = []
        for inv in queryset:
            try:
                done.append(invoices.cancel(inv, request.user).number)
            except ValueError:
                messages.warning(request, f"{inv.number} ist schon storniert oder selbst eine Stornorechnung.")
        if done:
            messages.success(request, f"Stornorechnung erstellt: {', '.join(done)}. Danach bei Bedarf eine neue Rechnung aus dem Auftrag erstellen.")
