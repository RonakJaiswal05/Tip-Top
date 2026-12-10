from django import forms
from django.contrib import admin, messages
from django.utils.html import format_html

from core.roles import RoleAdminMixin

from .models import FAQ, Accessory, BeforeAfter, ContentBlock, MediaAsset, WorkshopCard

CONTENT = {"view": ["Owner", "Manager"], "add": ["Owner", "Manager"], "change": ["Owner", "Manager"], "delete": ["Owner", "Manager"]}

WHERE = [
    ("Startseite", "/de/", "/en/"), ("Navigation", "/de/", "/en/"), ("Footer", "/de/#shops", "/en/#shops"),
    ("Preisrechner", "/de/#rechner=phone", "/en/#calculator=phone"), ("Kategorien", "/de/", "/en/"),
    ("Anfrageformular", "/de/anfrage/", "/en/request/"), ("Widerruf", "/de/vertrag-widerrufen/", "/en/withdraw-contract/"),
    ("Rechtstexte", "/de/impressum/", "/en/legal-notice/"), ("Cookie-Banner", "/de/cookies/", "/en/cookies/"),
    ("Zubehör", "/de/zubehoer/", "/en/accessories/"),
]


@admin.register(ContentBlock)
class ContentBlockAdmin(RoleAdminMixin, admin.ModelAdmin):
    list_display = ["key", "group", "short_de", "short_en", "updated_at"]
    list_filter = ["group", "format"]
    search_fields = ["key", "text_de", "text_en", "note"]
    readonly_fields = ["key", "format", "preview"]
    fields = ["key", "group", "format", "text_de", "text_en", "note", "preview"]
    role_perms = {**CONTENT, "add": [], "delete": []}

    def has_add_permission(self, request):
        return False

    @admin.display(description="Deutsch")
    def short_de(self, b):
        return (b.text_de[:90] + "…") if len(b.text_de) > 90 else b.text_de

    @admin.display(description="Englisch")
    def short_en(self, b):
        return (b.text_en[:90] + "…") if len(b.text_en) > 90 else b.text_en

    @admin.display(description="Vorschau auf der Website")
    def preview(self, b):
        de, en = next(((d, e) for g, d, e in WHERE if (b.group or "").startswith(g)), ("/de/", "/en/"))
        return format_html('<a href="{}" target="_blank">Deutsch ansehen</a> · <a href="{}" target="_blank">Englisch ansehen</a> '
                           '(nach dem Speichern sofort sichtbar)', de, en)


@admin.register(FAQ)
class FAQAdmin(RoleAdminMixin, admin.ModelAdmin):
    list_display = ["question_de", "question_en", "order", "active"]
    list_editable = ["order", "active"]
    role_perms = CONTENT


@admin.register(MediaAsset)
class MediaAssetAdmin(RoleAdminMixin, admin.ModelAdmin):
    list_display = ["thumb", "key", "title", "published", "decorative", "generated", "size", "updated_at"]
    list_filter = ["published", "generated", "decorative"]
    search_fields = ["key", "title", "alt_de", "alt_en"]
    readonly_fields = ["thumb_large", "size", "variants_list"]
    fields = ["key", "title", "image", "thumb_large", "size", ("alt_de", "alt_en"), ("focus_x", "focus_y"), "published", "decorative",
              "generated", "variants_list"]
    actions = ["regenerate"]
    role_perms = CONTENT

    @admin.display(description="")
    def thumb(self, a):
        u = a.urls()
        return format_html('<img src="{}" alt="" style="height:48px;border-radius:6px">', u["s"]["jpg"]) if "s" in u else "–"

    @admin.display(description="Vorschau mit Fokuspunkt")
    def thumb_large(self, a):
        u = a.urls()
        if "s" not in u:
            return "–"
        return format_html(
            '<img src="{}" alt="" style="width:280px;border-radius:10px;object-fit:cover;object-position:{}% {}%;aspect-ratio:1"> '
            '<img src="{}" alt="" style="width:420px;border-radius:10px;object-fit:cover;object-position:{}% {}%;aspect-ratio:16/9">',
            u["s"]["jpg"], a.focus_x, a.focus_y, u["s"]["jpg"], a.focus_x, a.focus_y)

    @admin.display(description="Größe")
    def size(self, a):
        return f"{a.width} × {a.height}" if a.width else "–"

    @admin.display(description="Erzeugte Dateien")
    def variants_list(self, a):
        u = a.urls()
        rows = [f"{k}: {v.get('w')} px · " + ", ".join(f for f in ("avif", "webp", "jpg") if f in v) for k, v in u.items() if isinstance(v, dict)]
        return format_html("<br>".join(["{}"] * len(rows)), *rows) if rows else "–"

    @admin.action(description="Größen und Formate neu erzeugen")
    def regenerate(self, request, queryset):
        for a in queryset:
            a.save(regenerate=True)
        messages.success(request, f"{queryset.count()} Bilder neu erzeugt.")


@admin.register(BeforeAfter)
class BeforeAfterAdmin(RoleAdminMixin, admin.ModelAdmin):
    list_display = ["__str__", "order", "active"]
    list_editable = ["order", "active"]
    autocomplete_fields = ["before", "after"]
    role_perms = CONTENT


def _thumb(asset, height=48):
    u = asset.urls() if asset else {}
    if "s" not in u:
        return "–"
    return format_html('<img src="{}" alt="" style="height:{}px;border-radius:6px">', u["xs" if "xs" in u else "s"]["jpg"], height)


def library_photo(upload, key: str, title: str, alt_de: str, alt_en: str) -> MediaAsset:
    """A photo uploaded in a card's form goes into the media library (four sizes in AVIF/WebP/JPEG) under a new key."""
    from pathlib import Path

    from django.core.files.base import ContentFile

    from catalog.models import slugify_de

    base = (slugify_de(key) or "foto")[:50]
    key, n = base, 1
    while MediaAsset.objects.filter(key=key).exists():
        n += 1
        key = f"{base}-{n}"
    a = MediaAsset(key=key, title=title[:120], alt_de=alt_de[:200], alt_en=alt_en[:200], published=True, decorative=True,
                   generated=False)
    upload.seek(0)
    a.image.save(f"{key}{Path(upload.name).suffix.lower() or '.jpg'}", ContentFile(upload.read()), save=False)
    a.save()
    return a


class WorkshopCardForm(forms.ModelForm):
    upload = forms.ImageField(
        label="Neues Foto hochladen", required=False,
        help_text="Statt eines Fotos aus der Mediathek: hier ein Foto vom Computer oder Handy wählen. Es kommt automatisch in "
                  "die Mediathek und wird in allen Größen gespeichert. Am besten quer (3:2).",
    )

    class Meta:
        model = WorkshopCard
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["image"].required = False
        self.fields["image"].help_text = ("Ein Foto aus der Mediathek (Suche nach dem Schlüssel, z. B. lab-solder). "
                                          "Oder darunter ein neues Foto hochladen.")

    def clean(self):
        data = super().clean()
        if not data.get("image") and not data.get("upload"):
            self.add_error("image", "Bitte ein Foto aus der Mediathek wählen oder ein neues Foto hochladen.")
        return data


@admin.register(WorkshopCard)
class WorkshopCardAdmin(RoleAdminMixin, admin.ModelAdmin):
    form = WorkshopCardForm
    list_display = ["thumb", "title_de", "title_en", "repair", "order", "active"]
    list_display_links = ["thumb", "title_de"]
    list_editable = ["order", "active"]
    autocomplete_fields = ["image"]
    fields = [("title_de", "title_en"), ("text_de", "text_en"), "image", "upload", "repair", ("order", "active")]
    role_perms = CONTENT

    @admin.display(description="Foto")
    def thumb(self, c):
        return _thumb(c.image)

    def save_model(self, request, obj, form, change):
        upload = form.cleaned_data.get("upload")
        if upload:
            obj.image = library_photo(upload, f"lab-{obj.title_de}", f"Werkstatt: {obj.title_de}", obj.title_de,
                                      obj.title_en or obj.title_de)
        super().save_model(request, obj, form, change)


class AccessoryForm(forms.ModelForm):
    class Meta:
        model = Accessory
        fields = "__all__"
        localized_fields = ["price"]  # "19,90" as typed in German; "19.90" works too


@admin.register(Accessory)
class AccessoryAdmin(RoleAdminMixin, admin.ModelAdmin):
    form = AccessoryForm
    list_display = ["thumb", "name_de", "price_label", "order", "active"]
    list_display_links = ["thumb", "name_de"]
    list_editable = ["order", "active"]
    list_filter = ["active"]
    search_fields = ["name_de", "name_en", "description_de", "description_en"]
    readonly_fields = ["photo_preview", "page_links"]
    fieldsets = [
        (None, {
            "fields": [("name_de", "name_en"), ("description_de", "description_en"), "price", "photo", "photo_preview"],
            "description": "Jeder Artikel erscheint als Karte auf der Seite „Zubehör“, in der Reihenfolge unten. Ohne "
                           "sichtbaren Artikel zeigt die Seite einen kurzen Hinweis mit Anruf- und WhatsApp-Knopf.",
        }),
        ("Anzeige", {"fields": [("order", "active"), "page_links"]}),
    ]
    # the counter gets "Habt ihr …?" and "Was kostet …?", so the front desk can look it up; Owner and Manager edit
    role_perms = {**CONTENT, "view": ["Owner", "Manager", "Front desk"]}

    @admin.display(description="Foto")
    def thumb(self, a):
        return _thumb(a.image if a.photo else None)

    @admin.display(description="Preis", ordering="price")
    def price_label(self, a):
        from .models import fmt_price

        return fmt_price(a.price, "de") or "Preis im Laden"

    @admin.display(description="Vorschau")
    def photo_preview(self, a):
        return _thumb(a.image if a.photo else None, 160)

    @admin.display(description="Auf der Website")
    def page_links(self, a):
        from core.routes import page_url

        return format_html('<a href="{}" target="_blank">Deutsch ansehen</a> · <a href="{}" target="_blank">Englisch ansehen</a> '
                           '(nach dem Speichern sofort sichtbar)', page_url("accessories", "de"), page_url("accessories", "en"))

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if "photo" in form.changed_data:
            obj.sync_photo()
