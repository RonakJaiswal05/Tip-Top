"""Requests from the website (A6), withdrawals (A8) and device purchase contracts (A7)."""
from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class Request(models.Model):
    class Kind(models.TextChoices):
        CALLBACK = "callback", "Rückruf"
        FORM = "form", "Anfrageformular"
        WHATSAPP = "whatsapp", "WhatsApp gestartet"
        SALE = "sale", "Ankauf: WhatsApp gestartet"
        OFFER = "offer", "Ankauf mit Fotos"
        WALKIN = "walkin", "Laufkundschaft"
        WITHDRAWAL = "withdrawal", "Widerruf"

    ACTIONABLE = [Kind.CALLBACK, Kind.FORM, Kind.OFFER, Kind.WALKIN, Kind.WITHDRAWAL]

    class Status(models.TextChoices):
        NEW = "new", "Neu"
        CONTACTED = "contacted", "Kontaktiert"
        BOOKED = "booked", "Gebucht"
        IN_REPAIR = "in_repair", "In Reparatur"
        READY = "ready", "Abholbereit"
        COLLECTED = "collected", "Abgeholt"
        LOST = "lost", "Verloren"

    class LostReason(models.TextChoices):
        PRICE = "price", "Zu teuer"
        NO_ANSWER = "no_answer", "Nicht erreicht"
        ELSEWHERE = "elsewhere", "Woanders repariert"
        NOT_REPAIRABLE = "not_repairable", "Nicht reparierbar"
        CANCELLED = "cancelled", "Abgesagt"
        SPAM = "spam", "Spam / Test"
        OTHER = "other", "Sonstiges"

    class Method(models.TextChoices):
        MOABIT = "moabit", "Im Laden vorbeibringen"
        MAILIN = "mailin", "Einschicken"
        # no longer offered (client, 17 Nov 2026), kept for older requests
        SPANDAU = "spandau", "Vorbeikommen in Spandau (alt)"
        PICKUP = "pickup", "Abholung (alt)"

    class Via(models.TextChoices):
        WHATSAPP = "whatsapp", "WhatsApp"
        PHONE = "phone", "Anruf"
        EMAIL = "email", "E-Mail"

    kind = models.CharField("Art", max_length=12, choices=Kind.choices)
    status = models.CharField("Status", max_length=12, choices=Status.choices, default=Status.NEW)
    lost_reason = models.CharField("Grund (verloren)", max_length=20, choices=LostReason.choices, blank=True)

    name = models.CharField("Name", max_length=120, blank=True)
    phone = models.CharField("Telefon", max_length=40, blank=True)
    email = models.EmailField("E-Mail", blank=True)

    category = models.CharField("Kategorie", max_length=20, blank=True)
    device_model = models.ForeignKey(
        "catalog.DeviceModel", verbose_name="Gerät (Katalog)", null=True, blank=True, on_delete=models.SET_NULL, related_name="requests"
    )
    device = models.CharField("Gerät", max_length=160, blank=True)
    repairs = models.JSONField("Reparaturen (Daten)", default=list, blank=True)
    repairs_text = models.CharField("Reparatur", max_length=400, blank=True)
    total_text = models.CharField("Angezeigter Preis", max_length=80, blank=True)
    total_amount = models.DecimalField("Summe (€)", max_digits=8, decimal_places=2, null=True, blank=True)
    problem = models.TextField("Beschreibung", blank=True)
    method = models.CharField("Reparaturweg", max_length=10, choices=Method.choices, blank=True)
    contact_via = models.CharField("Kontakt über", max_length=10, choices=Via.choices, blank=True)
    condition = models.CharField("Zustand (Ankauf)", max_length=40, blank=True)

    language = models.CharField("Sprache", max_length=2, default="de")
    source = models.CharField("Quelle", max_length=200, blank=True, help_text="Seite, von der die Anfrage kam.")
    shop = models.ForeignKey("shops.Shop", verbose_name="Filiale", null=True, blank=True, on_delete=models.SET_NULL)
    assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name="Zuständig", null=True, blank=True, on_delete=models.SET_NULL, related_name="requests"
    )
    notes = models.TextField("Interne Notizen", blank=True)

    created_at = models.DateTimeField("Eingegangen", default=timezone.now, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    first_contact_at = models.DateTimeField("Erster Kontakt", null=True, blank=True)
    status_changed_at = models.DateTimeField("Status geändert", null=True, blank=True)
    notified_at = models.DateTimeField("Team benachrichtigt", null=True, blank=True, editable=False)
    sheet_synced_at = models.DateTimeField("Im Google Sheet", null=True, blank=True, editable=False)
    sheet_attempts = models.PositiveSmallIntegerField(default=0, editable=False)
    sheet_error = models.CharField(max_length=300, blank=True, editable=False)

    class Meta:
        verbose_name = "Anfrage"
        verbose_name_plural = "Anfragen"
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["kind", "status"]), models.Index(fields=["status", "created_at"])]

    def __str__(self):
        who = self.name or self.get_kind_display()
        return f"#{self.pk} {who} · {self.device or '–'}"

    def clean(self):
        if self.status == self.Status.LOST and not self.lost_reason:
            raise ValidationError({"lost_reason": "Bitte einen Grund angeben."})

    def save(self, *args, **kwargs):
        if self.pk:
            old = Request.objects.filter(pk=self.pk).values_list("status", flat=True).first()
            if old is not None and old != self.status:
                self.status_changed_at = timezone.now()
                if old == self.Status.NEW and not self.first_contact_at:
                    self.first_contact_at = timezone.now()
        if self.shop_id is None and (self.method in ("moabit", "spandau", "mailin") or self.kind == self.Kind.OFFER):
            from shops.models import Shop

            # one shop since 17 Nov 2026: walk-ins, send-ins and buyback photos all go to Moabit
            self.shop = Shop.objects.filter(key="spandau" if self.method == "spandau" else "moabit").first()
        super().save(*args, **kwargs)

    @property
    def is_actionable(self) -> bool:
        return self.kind in self.ACTIONABLE

    @property
    def phone_digits(self) -> str:
        d = "".join(c for c in self.phone if c.isdigit())
        if d.startswith("00"):
            d = d[2:]
        elif d.startswith("0"):
            d = "49" + d[1:]
        return d


def _private_storage():
    from django.core.files.storage import FileSystemStorage

    return FileSystemStorage(location=settings.PRIVATE_ROOT, base_url=None)


def photo_upload(instance, filename):
    import secrets

    return f"offer-photos/{timezone.now():%Y/%m}/{instance.request_id}-{secrets.token_hex(8)}.jpg"


class RequestPhoto(models.Model):
    """A photo sent with a buyback request (F9). Re-encoded on upload (no EXIF or GPS data), stored outside the public
    media folder and only shown to signed-in staff. Deleted after 30 days unless a purchase contract follows."""

    request = models.ForeignKey(Request, on_delete=models.CASCADE, related_name="photos")
    image = models.FileField("Foto", upload_to=photo_upload, storage=_private_storage)
    thumb = models.FileField("Vorschau", upload_to=photo_upload, storage=_private_storage, blank=True)
    width = models.PositiveIntegerField(default=0)
    height = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        verbose_name = "Foto"
        verbose_name_plural = "Fotos"
        ordering = ["request", "pk"]

    def __str__(self):
        return f"Foto {self.pk} zu Anfrage #{self.request_id}"


class Withdrawal(models.Model):
    """An electronic withdrawal under § 356a BGB, with the confirmation email on record (A8)."""

    class Refund(models.TextChoices):
        OPEN = "open", "Offen"
        REFUNDED = "refunded", "Erstattet"
        NOTHING = "nothing", "Nichts zu erstatten"
        REJECTED = "rejected", "Abgelehnt (mit Begründung in den Notizen)"

    request = models.OneToOneField(Request, on_delete=models.CASCADE, related_name="withdrawal")
    reference = models.CharField("Auftragsnummer oder Datum", max_length=120)
    device = models.CharField("Gerät", max_length=160, blank=True)
    message = models.TextField("Nachricht", blank=True)
    received_at = models.DateTimeField("Eingegangen am", default=timezone.now)
    confirmation_to = models.EmailField("Bestätigung an")
    confirmation_subject = models.CharField("Betreff der Bestätigung", max_length=200, blank=True)
    confirmation_body = models.TextField("Text der Bestätigung", blank=True)
    confirmation_sent_at = models.DateTimeField("Bestätigung gesendet", null=True, blank=True)
    confirmation_error = models.CharField("Fehler beim Senden", max_length=300, blank=True)
    refund_status = models.CharField("Erstattung", max_length=10, choices=Refund.choices, default=Refund.OPEN)
    refunded_at = models.DateTimeField("Erstattet am", null=True, blank=True)

    class Meta:
        verbose_name = "Widerruf"
        verbose_name_plural = "Widerrufe"
        ordering = ["-received_at"]

    def __str__(self):
        return f"Widerruf {self.request.name} ({self.received_at:%d.%m.%Y %H:%M})"


def contract_upload(instance, filename):
    return f"contracts/{timezone.now():%Y/%m}/{instance.number or 'entwurf'}.pdf"


class PurchaseContract(models.Model):
    """Ankaufvertrag: guided purchase of a used device at the counter (A7)."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Entwurf"
        COMPLETED = "completed", "Abgeschlossen"
        CANCELLED = "cancelled", "Storniert"

    class IdType(models.TextChoices):
        ID_CARD = "id_card", "Personalausweis"
        PASSPORT = "passport", "Reisepass"
        RESIDENCE = "residence", "Aufenthaltstitel"
        OTHER = "other", "Anderer amtlicher Lichtbildausweis"

    class Payment(models.TextChoices):
        CASH = "cash", "Bar"
        TRANSFER = "transfer", "Überweisung"

    class Water(models.TextChoices):
        OK = "ok", "Nicht ausgelöst"
        TRIGGERED = "triggered", "Ausgelöst"
        UNKNOWN = "unknown", "Nicht prüfbar"

    number = models.CharField("Vertragsnummer", max_length=20, unique=True, blank=True)
    status = models.CharField("Status", max_length=10, choices=Status.choices, default=Status.DRAFT)
    shop = models.ForeignKey("shops.Shop", verbose_name="Filiale", null=True, on_delete=models.PROTECT)
    staff = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name="Mitarbeiter", null=True, blank=True, on_delete=models.SET_NULL)
    offer_request = models.ForeignKey(
        Request, verbose_name="Angebotsanfrage", null=True, blank=True, on_delete=models.SET_NULL,
        limit_choices_to={"kind__in": ["sale", "offer"]}, related_name="contracts",
    )

    seller_first_name = models.CharField("Vorname", max_length=80)
    seller_last_name = models.CharField("Nachname", max_length=80)
    seller_street = models.CharField("Straße und Hausnummer", max_length=120)
    seller_postal_code = models.CharField("PLZ", max_length=10)
    seller_city = models.CharField("Ort", max_length=80)
    seller_birth_date = models.DateField("Geburtsdatum")
    id_type = models.CharField("Ausweisart", max_length=10, choices=IdType.choices, default=IdType.ID_CARD)
    id_number = models.CharField("Ausweisnummer", max_length=40)

    category = models.CharField("Kategorie", max_length=20, blank=True)
    device = models.CharField("Gerät (Marke und Modell)", max_length=160)
    imei = models.CharField("IMEI oder Seriennummer", max_length=40, db_index=True)
    storage_colour = models.CharField("Speicher / Farbe", max_length=80, blank=True)
    accessories = models.CharField("Zubehör", max_length=200, blank=True)

    check_screen = models.BooleanField("Display geprüft, Touch funktioniert", default=False)
    check_battery_health = models.PositiveSmallIntegerField("Akkuzustand (%)", null=True, blank=True)
    check_activation_lock_off = models.BooleanField(
        "Aktivierungssperre aus („Wo ist?“ / Google-Konto)", default=False,
        help_text="Ohne aufgehobene Aktivierungssperre kann der Ankauf nicht abgeschlossen werden.",
    )
    check_water = models.CharField("Feuchtigkeitsindikator", max_length=10, choices=Water.choices, default=Water.UNKNOWN)
    check_notes = models.TextField("Prüfnotizen / Mängel", blank=True)
    blocklist_checked = models.BooleanField("IMEI gegen Sperrlisten geprüft", default=False)
    blocklist_reference = models.CharField("Prüfnachweis (Dienst, Ergebnis)", max_length=200, blank=True)
    blocklist_clear = models.BooleanField("Nicht gesperrt gemeldet", default=False)

    price = models.DecimalField("Kaufpreis (€)", max_digits=8, decimal_places=2)
    payment = models.CharField("Zahlung", max_length=10, choices=Payment.choices, default=Payment.CASH)
    iban = models.CharField("IBAN (bei Überweisung)", max_length=40, blank=True)

    data_erased = models.BooleanField("Daten auf dem Gerät gelöscht", default=False)
    data_erased_at = models.DateTimeField("Gelöscht am", null=True, blank=True)

    signature = models.TextField("Unterschrift (Bild)", blank=True, editable=False)
    signed_at = models.DateTimeField("Unterschrieben am", null=True, blank=True, editable=False)
    pdf = models.FileField("Vertrag (PDF)", upload_to=contract_upload, blank=True, editable=False)
    created_at = models.DateTimeField("Angelegt", auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Ankaufvertrag"
        verbose_name_plural = "Ankaufverträge"
        ordering = ["-created_at"]
        permissions = [("complete_purchasecontract", "Ankaufvertrag abschließen und unterschreiben lassen")]

    def __str__(self):
        return f"{self.number or 'Entwurf'} · {self.seller_first_name} {self.seller_last_name} · {self.device}"

    @property
    def seller_name(self):
        return f"{self.seller_first_name} {self.seller_last_name}"

    def completion_errors(self) -> list[str]:
        errs = []
        if not self.check_activation_lock_off:
            errs.append("Die Aktivierungssperre ist nicht aufgehoben. Ohne aufgehobene Sperre kein Ankauf (AGB § 14).")
        if not (self.blocklist_checked and self.blocklist_clear):
            errs.append("Die IMEI bzw. Seriennummer muss gegen Sperrlisten geprüft und als nicht gesperrt bestätigt sein.")
        if self.seller_birth_date:
            today = timezone.localdate()
            age = today.year - self.seller_birth_date.year - (
                (today.month, today.day) < (self.seller_birth_date.month, self.seller_birth_date.day)
            )
            if age < 18:
                errs.append("Der Verkäufer muss mindestens 18 Jahre alt sein (AGB § 14).")
        if self.payment == self.Payment.TRANSFER and not self.iban:
            errs.append("Für eine Überweisung fehlt die IBAN.")
        if not self.id_number:
            errs.append("Die Ausweisnummer fehlt.")
        return errs

    def save(self, *args, **kwargs):
        if not self.number:
            year = timezone.localdate().year
            last = PurchaseContract.objects.filter(number__startswith=f"AK-{year}-").order_by("-number").values_list("number", flat=True).first()
            n = int(last.rsplit("-", 1)[1]) + 1 if last else 1
            self.number = f"AK-{year}-{n:04d}"
        if self.data_erased and not self.data_erased_at:
            self.data_erased_at = timezone.now()
        super().save(*args, **kwargs)


# ---------- Repair tickets (client, 6 Dec 2026) ----------
# A ticket is opened when a device is handed in. The customer gets its number on the receipt or by WhatsApp and can
# look up the status on /de/status/. The page shows the device, the status and an optional note, never a name or a
# phone number. Since 10 Dec 2026 (owner, call of 9 Dec: "Auftragsnummer nur mit Zahlen") new numbers are six digits,
# random rather than counting up so they can't be guessed one after another; lookups are rate-limited per IP. Older
# tickets keep their letter codes (TT-NWA-4Q3), which still work everywhere.

TICKET_ALPHABET = "ACDEFGHJKMNPQRTUVWXY3479"  # the letter codes of tickets made before 10 Dec 2026
TICKET_VISIBLE_DAYS = 30  # after pickup the status page stops showing the ticket


def normalise_ticket(raw: str) -> str:
    """'482 913' -> '482913', 'tt-7k4 q9m' -> '7K4Q9M' (case, spaces, dashes and the TT prefix don't matter)."""
    s = "".join(ch for ch in (raw or "").upper() if ch.isalnum())
    if s.startswith("TT") and len(s) > 6:
        s = s[2:]
    return s[:12]


def ticket_number(code: str) -> str:
    """How a number is shown and printed: '482913' (since 10 Dec 2026) or 'TT-7K4-Q9M' (older tickets)."""
    c = code or "------"
    return c if c.isdigit() else f"TT-{c[:3]}-{c[3:]}"


def new_ticket_code() -> str:
    import secrets

    while True:
        code = str(100000 + secrets.randbelow(900000))
        if not RepairTicket.objects.filter(code=code).exists():
            return code


PREBOOK_HOURS = 48  # an online walk-in booking nobody confirmed at the counter is deleted after this (owner, 9 Dec 2026)


class RepairTicket(models.Model):
    class Status(models.TextChoices):
        # online booking "ohne Termin vorbeikommen" (call of 9 Dec 2026): the customer has a number but the device is not
        # here yet. At the counter: "Kunde ist da" sets it to Angenommen. Not confirmed within 48 hours: deleted.
        PREBOOKED = "prebooked", "Online angemeldet"
        RECEIVED = "received", "Angenommen"
        DIAGNOSIS = "diagnosis", "Diagnose läuft"
        PARTS = "parts", "Wartet auf Ersatzteil"
        IN_REPAIR = "in_repair", "In Reparatur"
        READY = "ready", "Abholbereit"
        COLLECTED = "collected", "Abgeholt"
        CLOSED = "closed", "Ohne Reparatur abgeschlossen"

    DONE = (Status.COLLECTED, Status.CLOSED)

    class Source(models.TextChoices):
        COUNTER = "counter", "Im Laden angelegt"
        ONLINE = "online", "Online angemeldet (Website)"

    code = models.CharField("Auftragsnummer", max_length=12, unique=True, editable=False)
    status = models.CharField("Status", max_length=12, choices=Status.choices, default=Status.RECEIVED, db_index=True)
    request = models.ForeignKey(
        Request, verbose_name="Anfrage", null=True, blank=True, on_delete=models.SET_NULL, related_name="tickets",
        help_text="Die Website-Anfrage, aus der der Auftrag entstanden ist (falls vorhanden).",
    )
    name = models.CharField("Name", max_length=120, blank=True)
    phone = models.CharField("Telefon", max_length=40, blank=True, help_text="Für die WhatsApp-Nachrichten zum Status.")
    email = models.EmailField("E-Mail", blank=True)
    address = models.TextField("Adresse", blank=True, help_text="Straße, PLZ und Ort. Nur nötig für eine Rechnung über 250 €.")
    language = models.CharField("Sprache des Kunden", max_length=2, choices=[("de", "Deutsch"), ("en", "Englisch")], default="de")
    source = models.CharField("Herkunft", max_length=8, choices=Source.choices, default=Source.COUNTER, editable=False)
    arrival_at = models.DateTimeField(
        "Kommt vorbei", null=True, blank=True, editable=False,
        help_text="Bei Online-Anmeldung: wann der Kunde kommen will.",
    )
    customer_note = models.TextField("Nachricht vom Kunden", blank=True, editable=False)
    confirmed_at = models.DateTimeField("Gerät abgegeben am", null=True, blank=True, editable=False)
    device_model = models.ForeignKey(
        "catalog.DeviceModel", verbose_name="Gerät (Katalog)", null=True, blank=True, on_delete=models.SET_NULL, related_name="tickets"
    )
    device = models.CharField("Gerät", max_length=160, blank=True, help_text="Leer lassen, wenn oben ein Gerät aus dem Katalog gewählt ist.")
    repair = models.CharField("Reparatur", max_length=400, help_text="Was gemacht wird, z. B. „Display (Original-Teil)“.")
    price = models.DecimalField("Vereinbarter Preis (€)", max_digits=8, decimal_places=2, null=True, blank=True)
    public_note = models.CharField(
        "Nachricht an den Kunden", max_length=300, blank=True,
        help_text="Steht auf der Statusseite, z. B. „Das Ersatzteil kommt am Donnerstag.“ Bitte keine Namen oder Telefonnummern.",
    )
    shop = models.ForeignKey("shops.Shop", verbose_name="Filiale", null=True, blank=True, on_delete=models.SET_NULL)
    assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name="Techniker", null=True, blank=True, on_delete=models.SET_NULL, related_name="tickets"
    )
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name="Angelegt von", null=True, blank=True,
                                   on_delete=models.SET_NULL, related_name="+", editable=False)
    created_at = models.DateTimeField("Angenommen am", default=timezone.now, db_index=True)
    status_changed_at = models.DateTimeField("Status geändert", default=timezone.now, editable=False)
    updated_at = models.DateTimeField("Zuletzt geändert", auto_now=True)

    class Meta:
        verbose_name = "Reparaturauftrag"
        verbose_name_plural = "Reparaturaufträge"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.number} · {self.device_label}"

    @property
    def number(self) -> str:
        return ticket_number(self.code)

    @property
    def device_label(self) -> str:
        return self.device or (self.device_model.full_name(self.language) if self.device_model_id else "")

    @property
    def phone_digits(self) -> str:
        return Request.phone_digits.fget(self)

    def arrival_label(self) -> str:
        """'jetzt gleich' or 'Do 10.12., 15:00 Uhr' for the board and the order page."""
        if not self.arrival_at:
            return ""
        if abs((self.arrival_at - self.created_at).total_seconds()) < 600:
            return "jetzt gleich"
        at = timezone.localtime(self.arrival_at)
        return f"{['Mo', 'Di', 'Mi', 'Do', 'Fr', 'Sa', 'So'][at.weekday()]} {at:%d.%m.}, {at:%H:%M} Uhr"

    def visible(self) -> bool:
        """The status page shows a ticket until 30 days after pickup."""
        if self.status not in self.DONE:
            return True
        return self.status_changed_at >= timezone.now() - timedelta(days=TICKET_VISIBLE_DAYS)

    def save(self, *args, **kwargs):
        if not self.code:
            self.code = new_ticket_code()
        old = None
        if self.pk:
            old = RepairTicket.objects.filter(pk=self.pk).values_list("status", flat=True).first()
        if old is not None and old != self.status:
            self.status_changed_at = timezone.now()
        if self.status != self.Status.PREBOOKED and self.source == self.Source.ONLINE and not self.confirmed_at:
            self.confirmed_at = timezone.now()
        super().save(*args, **kwargs)
        if old != self.status:
            TicketEvent.objects.create(ticket=self, status=self.status, user=getattr(self, "_changed_by", None))


class TicketEvent(models.Model):
    """Status history of a ticket; the status page lists the steps with their date."""
    ticket = models.ForeignKey(RepairTicket, on_delete=models.CASCADE, related_name="events")
    status = models.CharField("Status", max_length=12, choices=RepairTicket.Status.choices)
    at = models.DateTimeField("Zeit", default=timezone.now)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name="Von", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        verbose_name = "Statusänderung"
        verbose_name_plural = "Statusverlauf"
        ordering = ["at", "id"]

    def __str__(self):
        return f"{self.get_status_display()} · {timezone.localtime(self.at):%d.%m.%Y %H:%M}"


class TicketNote(models.Model):
    """Internal note on an order, with who wrote it and when (owner, 9 Dec 2026: several notes instead of one field)."""
    ticket = models.ForeignKey(RepairTicket, on_delete=models.CASCADE, related_name="notes_list")
    text = models.TextField("Notiz")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name="Von", null=True, blank=True, on_delete=models.SET_NULL,
                               related_name="+", editable=False)
    created_at = models.DateTimeField("Zeit", default=timezone.now, editable=False)

    class Meta:
        verbose_name = "Notiz"
        verbose_name_plural = "Interne Notizen (sieht nur das Team)"
        ordering = ["created_at", "id"]

    def __str__(self):
        return f"{timezone.localtime(self.created_at):%d.%m.%Y %H:%M} · {self.text[:40]}"


# ---------- Invoices (owner, call of 9 Dec 2026: "Rechnung als PDF direkt aus dem Auftrag") ----------
# Numbers count up without gaps per year (RE-2026-0001), as § 14 UStG requires. An invoice is never edited or deleted:
# a mistake is corrected with a cancellation invoice (Storno) and a new invoice. The PDF is stored privately, outside the
# public media folder, and handed out by the admin only.

def invoice_upload(instance, filename):
    return f"invoices/{instance.issued_at:%Y}/{instance.number}.pdf"


class Invoice(models.Model):
    class Payment(models.TextChoices):
        CASH = "cash", "Bar"
        CARD = "card", "EC- oder Kreditkarte"
        TRANSFER = "transfer", "Überweisung"

    number = models.CharField("Rechnungsnummer", max_length=20, unique=True, editable=False)
    ticket = models.ForeignKey(RepairTicket, verbose_name="Auftrag", null=True, blank=True, on_delete=models.SET_NULL,
                               related_name="invoices")
    cancels = models.OneToOneField("self", verbose_name="Storniert Rechnung", null=True, blank=True, on_delete=models.PROTECT,
                                   related_name="cancelled_by", editable=False)
    issued_at = models.DateTimeField("Rechnungsdatum", default=timezone.now, editable=False)
    service_date = models.DateField("Leistungsdatum")
    customer_name = models.CharField("Kunde", max_length=160)
    customer_address = models.TextField("Adresse des Kunden", blank=True)
    lines = models.JSONField("Positionen", default=list, help_text="[{\"text\": …, \"amount\": Bruttobetrag}]")
    vat_rate = models.DecimalField("MwSt.-Satz (%)", max_digits=4, decimal_places=2)
    small_business = models.BooleanField("Kleinunternehmer (§ 19 UStG)", default=False)
    total = models.DecimalField("Gesamt brutto (€)", max_digits=9, decimal_places=2)
    payment = models.CharField("Bezahlt mit", max_length=10, choices=Payment.choices, default=Payment.CASH)
    pdf = models.FileField("PDF", upload_to=invoice_upload, storage=_private_storage, blank=True, editable=False)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name="Erstellt von", null=True, blank=True,
                                   on_delete=models.SET_NULL, related_name="+", editable=False)

    class Meta:
        verbose_name = "Rechnung"
        verbose_name_plural = "Rechnungen"
        ordering = ["-issued_at", "-id"]

    def __str__(self):
        return f"{self.number} · {self.customer_name}"

    @property
    def is_cancellation(self) -> bool:
        return self.cancels_id is not None

    def amounts(self):
        """(net, vat, gross) for the whole invoice; prices are gross (incl. VAT) as on the website."""
        from decimal import ROUND_HALF_UP, Decimal

        gross = Decimal(self.total)
        if self.small_business or not self.vat_rate:
            return gross, Decimal("0.00"), gross
        net = (gross * Decimal(100) / (Decimal(100) + Decimal(self.vat_rate))).quantize(Decimal("0.01"), ROUND_HALF_UP)
        return net, gross - net, gross

    @staticmethod
    def next_number(year: int) -> str:
        prefix = f"RE-{year}-"
        last = Invoice.objects.filter(number__startswith=prefix).order_by("-number").values_list("number", flat=True).first()
        n = int(last.rsplit("-", 1)[1]) + 1 if last else 1
        return f"{prefix}{n:04d}"


from django.db.models.signals import post_delete  # noqa: E402
from django.dispatch import receiver  # noqa: E402


@receiver(post_delete, sender=RequestPhoto)
def _delete_photo_files(sender, instance, **kwargs):
    for f in (instance.image, instance.thumb):
        if f:
            f.storage.delete(f.name)
