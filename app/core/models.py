from django.core.cache import cache
from django.core.validators import FileExtensionValidator, RegexValidator
from django.db import models


class SiteSettings(models.Model):
    """One place for the details that rarely change (A11). There is exactly one row."""

    whatsapp_number = models.CharField(
        "WhatsApp-Nummer", max_length=20, default="493081475791",
        validators=[RegexValidator(r"^\d{8,15}$", "Nur Ziffern im internationalen Format ohne +, z. B. 493081475791.")],
        help_text="Wird für alle WhatsApp-Schaltflächen und vorausgefüllten Nachrichten verwendet (WhatsApp Business auf der Ladennummer).",
    )
    phone = models.CharField("Telefon (Hauptnummer, international)", max_length=20, default="+493081475791")
    phone_display = models.CharField("Telefon (Anzeige)", max_length=30, default="030 814 757 91")
    contact_email = models.EmailField("Kontakt-E-Mail", default="tiptophandyreparatur@gmail.com")
    business_name = models.CharField(
        "Name des Geschäfts", max_length=120, default="TipTop Service 24 Handy Reparatur Berlin",
        help_text="Steht im Footer (©), in E-Mails, im Ankaufvertrag und in den strukturierten Daten für Google.",
    )
    owner_name = models.CharField(
        "Inhaber", max_length=120, default="Mostafa Khodr", help_text="Vor- und Nachname, wie im Impressum (Einzelunternehmer).",
    )
    vat_id = models.CharField("USt-IdNr.", max_length=20, blank=True, default="DE357158413")
    # Invoices from the order page (owner, 9 Dec 2026). 19 % until the client or his tax advisor says otherwise; a
    # Kleinunternehmer (§ 19 UStG) shows no VAT at all.
    vat_rate = models.DecimalField("MwSt.-Satz für Rechnungen (%)", max_digits=4, decimal_places=2, default=19,
                                   help_text="Normalerweise 19. Bitte mit Ihrem Steuerberater abstimmen.")
    small_business = models.BooleanField(
        "Kleinunternehmer (§ 19 UStG)", default=False,
        help_text="Nur anhaken, wenn Sie Kleinunternehmer sind: Rechnungen zeigen dann keine Mehrwertsteuer.",
    )
    invoice_note = models.TextField(
        "Hinweis unter Rechnungen", blank=True,
        help_text="Zum Beispiel Bankverbindung oder „Vielen Dank für Ihren Auftrag“. Erscheint unten auf jeder Rechnung.",
    )
    instagram_url = models.URLField("Instagram", blank=True, default="https://www.instagram.com/tiptopservice24/")
    b2b_url = models.CharField(
        "Link „Geschäftskunden“", max_length=200, blank=True,
        help_text="Leer lassen, um den Link im Footer auszublenden.",
    )

    notify_emails = models.TextField(
        "Empfänger für neue Anfragen", blank=True, default="tiptophandyreparatur@gmail.com",
        help_text="Eine E-Mail-Adresse pro Zeile.",
    )
    summary_emails = models.TextField(
        "Empfänger der Tageszusammenfassung", blank=True, default="tiptophandyreparatur@gmail.com",
        help_text="Eine E-Mail-Adresse pro Zeile.",
    )

    sheets_enabled = models.BooleanField("Google Sheets aktiv", default=False)
    google_sheet_id = models.CharField(
        "Google-Sheet-ID", max_length=120, blank=True,
        help_text="Der lange Teil der Sheet-URL zwischen /d/ und /edit. Das Sheet muss für das Dienstkonto freigegeben sein.",
    )
    google_sheet_tab = models.CharField("Tabellenblatt", max_length=60, default="Anfragen")

    analytics_enabled = models.BooleanField(
        "Statistik (Matomo) aktiv", default=False,
        help_text="Erst einschalten, wenn Matomo läuft. Zeigt die Kategorie „Statistik“ im Cookie-Banner.",
    )
    matomo_url = models.URLField("Matomo-URL", blank=True)
    matomo_site_id = models.CharField("Matomo-Site-ID", max_length=10, blank=True)
    ads_enabled = models.BooleanField(
        "Werbe-Tracking aktiv", default=False,
        help_text="Nur einschalten, wenn Anzeigen geschaltet werden. Zeigt die Kategorie „Marketing“ im Cookie-Banner.",
    )
    google_ads_id = models.CharField("Google-Ads-ID", max_length=40, blank=True)
    meta_pixel_id = models.CharField("Meta-Pixel-ID", max_length=40, blank=True)
    # Google AdSense, ads shown on the website (client, 6 Dec 2026). Off until the client decides and the privacy and
    # cookie texts cover it (lawyer). Loads only after the visitor allows "Marketing" in the cookie banner.
    adsense_enabled = models.BooleanField(
        "Google AdSense aktiv", default=False,
        help_text="Zeigt Google-Anzeigen auf der Website, aber erst, wenn ein Besucher im Cookie-Banner „Marketing“ erlaubt. "
                  "Vor dem Einschalten: Datenschutzerklärung und Cookie-Richtlinie um Google AdSense ergänzen lassen (Anwalt).",
    )
    adsense_client = models.CharField(
        "AdSense-Publisher-ID", max_length=40, blank=True,
        validators=[RegexValidator(r"^ca-pub-\d{10,20}$", "Bitte im Format ca-pub-1234567890123456 eingeben.")],
        help_text="Steht im AdSense-Konto unter Konto → Kontoinformationen, z. B. ca-pub-1234567890123456. Die Website "
                  "stellt damit auch /ads.txt bereit.",
    )

    # Google search (SEO), client 6 Dec 2026. Empty = the website's own default.
    seo_title_de = models.CharField(
        "Titel der Startseite (Deutsch)", max_length=70, blank=True,
        help_text="Die blaue Zeile in den Google-Ergebnissen. Am besten 50 bis 60 Zeichen. Leer = „TipTop Service 24 · "
                  "Handy-Reparatur in Berlin-Moabit“.",
    )
    seo_title_en = models.CharField("Titel der Startseite (Englisch)", max_length=70, blank=True)
    seo_description_de = models.CharField(
        "Beschreibung der Startseite (Deutsch)", max_length=170, blank=True,
        help_text="Der graue Text unter dem Titel in Google. Am besten 140 bis 160 Zeichen. Leer = der Einleitungstext der Startseite.",
    )
    seo_description_en = models.CharField("Beschreibung der Startseite (Englisch)", max_length=170, blank=True)
    google_site_verification = models.CharField(
        "Google Search Console: Bestätigungscode", max_length=100, blank=True,
        help_text="Nur der Code aus dem HTML-Tag (content=\"…\"), den die Search Console zur Bestätigung anzeigt.",
    )
    share_image = models.ForeignKey(
        "content.MediaAsset", verbose_name="Bild beim Teilen", null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
        help_text="Erscheint, wenn jemand einen Link zur Website teilt (WhatsApp, Facebook). Leer = das Foto im Kopfbereich.",
    )

    consent_version = models.PositiveIntegerField(
        "Version des Cookie-Hinweises", default=1,
        help_text="Wird automatisch erhöht, wenn sich die Kategorien ändern. Danach fragt die Website alle Besucher erneut.",
    )

    hero_video_mobile = models.FileField(
        "Film für Handys und Tablets", upload_to="video/", blank=True,
        validators=[FileExtensionValidator(["mp4", "webm"])],
        help_text="Hochformat 9:16 mit Ton. Öffnet sich über „Film ansehen“ auf dem Foto im Kopfbereich, wo das stumme "
                  "Video nicht läuft. Leer = kein Knopf.",
    )
    hero_video = models.FileField(
        "Video im Kopfbereich", upload_to="video/", blank=True,
        validators=[FileExtensionValidator(["mp4", "webm"])],
        help_text="Kurzes, stummes Video in Endlosschleife (MP4). Läuft nur am Computer, nicht auf Handys und nicht bei "
                  "„weniger Bewegung“. Leer = Foto.",
    )

    prices_are_placeholders = models.BooleanField(
        "Preise sind Platzhalter", default=True,
        help_text="Zeigt einen Hinweis im Footer. Nach dem Import der echten Preisliste ausschalten.",
    )
    maintenance_mode = models.BooleanField("Wartungsmodus", default=False)
    maintenance_text_de = models.TextField(
        "Wartungstext (Deutsch)", blank=True,
        default="Wir arbeiten gerade an der Website. Ruf uns an oder schreib uns auf WhatsApp, wir sind wie gewohnt für dich da.",
    )
    maintenance_text_en = models.TextField(
        "Wartungstext (Englisch)", blank=True,
        default="We're working on the website right now. Call us or message us on WhatsApp, we're here for you as usual.",
    )

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Einstellungen"
        verbose_name_plural = "Einstellungen"

    def __str__(self):
        return "Einstellungen"

    CACHE_KEY = "site-settings"

    def save(self, *args, **kwargs):
        self.pk = 1
        if SiteSettings.objects.filter(pk=1).exists():
            old = SiteSettings.objects.get(pk=1)
            if old.consent_categories != self.consent_categories:
                self.consent_version = old.consent_version + 1
        super().save(*args, **kwargs)
        cache.delete(self.CACHE_KEY)

    @classmethod
    def load(cls) -> "SiteSettings":
        obj = cache.get(cls.CACHE_KEY)
        if obj is None:
            obj, _ = cls.objects.get_or_create(pk=1)
            cache.set(cls.CACHE_KEY, obj, 300)
        return obj

    @staticmethod
    def _lines(value: str) -> list[str]:
        return [x.strip() for x in value.replace(",", "\n").splitlines() if x.strip()]

    @property
    def notify_list(self) -> list[str]:
        return self._lines(self.notify_emails)

    @property
    def summary_list(self) -> list[str]:
        return self._lines(self.summary_emails)

    @property
    def consent_categories(self) -> list[str]:
        cats = ["necessary"]
        if self.analytics_enabled:
            cats.append("stats")
        if self.ads_enabled or self.adsense_on:
            cats.append("marketing")
        return cats

    @property
    def adsense_on(self) -> bool:
        return bool(self.adsense_enabled and self.adsense_client)

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.adsense_enabled and not self.adsense_client:
            raise ValidationError({"adsense_client": "Ohne Publisher-ID kann AdSense nicht eingeschaltet werden."})


class Redirect(models.Model):
    """A 301 redirect from an old (Shopify) address to a page on the new site."""

    old_path = models.CharField("Alte Adresse", max_length=300, unique=True, help_text="Pfad ohne Domain, z. B. /pages/kontakt")
    new_path = models.CharField("Neue Adresse", max_length=300, help_text="Pfad ohne Domain, z. B. /de/#shops")
    note = models.CharField("Notiz", max_length=200, blank=True)
    active = models.BooleanField("Aktiv", default=True)

    class Meta:
        verbose_name = "Weiterleitung"
        verbose_name_plural = "Weiterleitungen"
        ordering = ["old_path"]

    def __str__(self):
        return f"{self.old_path} → {self.new_path}"

    def save(self, *args, **kwargs):
        self.old_path = normalise_path(self.old_path)
        super().save(*args, **kwargs)
        cache.delete("redirect-map")


def normalise_path(p: str) -> str:
    p = (p or "").strip()
    if "://" in p:
        p = "/" + p.split("://", 1)[1].split("/", 1)[-1]
    p = p.split("?", 1)[0].split("#", 1)[0]
    if not p.startswith("/"):
        p = "/" + p
    return p.rstrip("/").lower() or "/"
