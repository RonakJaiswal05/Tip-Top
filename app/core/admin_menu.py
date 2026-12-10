"""The admin menu, grouped by the owner's work (7 Dec 2026, Ronak: "make it better for the client to use").

Django lists its apps alphabetically (Anfragen und Ankauf, Authentifizierung, Axes, Filialen ...). The owner works the
shop alone, so the menu starts with the daily jobs, then prices and devices, then the shop and website texts, legal
texts and settings. Everything technical (sign-in logs, authenticator devices, user groups, the change log) goes into
one folded "Technik" group at the end; the rarely used price screens fold into "Weitere Preiseinstellungen". A model nobody listed here lands in "Technik" too, so a new screen never
disappears from the menu.

Permissions are unchanged: the groups are built from Django's own app list for the signed-in user, so each role still
sees only what it may open. The app pages (/admin/leads/ etc.) keep Django's own list.
"""
from django.urls import NoReverseMatch, reverse

# (key, heading, entries). An entry is "app_label.model" with an optional menu label, or a custom screen.
MENU = [
    ("daily", "Tägliche Arbeit", [
        ("leads.repairticket", None), ("leads.request", None), ("leads.purchasecontract", None),
        ("leads.invoice", None), ("leads.withdrawal", None),
    ]),
    ("prices", "Preise und Geräte", [
        ("@price_grid", "Preisliste"), ("catalog.devicemodel", None), ("catalog.repairtype", None), ("catalog.buybackprice", None),
        ("catalog.brand", None),
    ]),
    ("prices-more", "Weitere Preiseinstellungen", [
        ("catalog.scheduledpricechange", None), ("catalog.price", "Preise einzeln"), ("catalog.categoryprice", None),
        ("catalog.repairoption", None), ("catalog.category", None), ("catalog.cabinetdrawer", None),
    ]),
    ("shop", "Laden und Website", [
        ("shops.shop", "Laden und Öffnungszeiten"), ("shops.specialhours", None), ("shops.holiday", None),
        ("content.accessory", None), ("content.contentblock", None), ("content.faq", None), ("content.mediaasset", None),
        ("content.beforeafter", None), ("content.workshopcard", None),
    ]),
    ("legal", "Rechtstexte", [("legal.legalpage", None), ("legal.legalpageversion", None), ("legal.consentrecord", None)]),
    ("settings", "Einstellungen und Konten", [("core.sitesettings", None), ("auth.user", None), ("core.redirect", None)]),
]
TECH = ("tech", "Technik")
FOLDED = {"prices-more", "tech"}  # shown folded; open when the current page is inside
# the menu offers "add" only where it is a daily job at the counter; elsewhere the list page has its own add button
ADD_IN_MENU = {"leads.repairticket", "leads.purchasecontract"}


def _custom(key, label, models):
    """Screens that are not a model list. Shown only to users who may change the model behind them."""
    if key == "@price_grid":
        price = models.get("catalog.price")
        if not price or price.get("view_only"):
            return None
        try:
            url = reverse("admin:catalog_price_grid")
        except NoReverseMatch:
            return None
        return {"name": label, "object_name": "pricegrid", "admin_url": url, "add_url": None, "view_only": False,
                "perms": price.get("perms", {}), "model": None}
    return None


def grouped_app_list(app_list, request):
    """Turn Django's app list (already filtered by the user's permissions) into the menu groups above."""
    models = {}
    for app in app_list:
        for m in app["models"]:
            models[f"{app['app_label']}.{m['object_name'].lower()}"] = m
    used, groups = set(), []
    path = request.path

    def entry(m, label=None, key=""):
        e = dict(m)
        if label:
            e["name"] = label
        if key not in ADD_IN_MENU:
            e["add_url"] = None
        return e

    for key, title, entries in [*MENU, (*TECH, [])]:
        items = []
        if key == TECH[0]:
            items = [entry(m) for k, m in models.items() if k not in used]
        for name, label in entries:
            if name.startswith("@"):
                e = _custom(name, label, models)
                if e:
                    items.append(e)
                continue
            m = models.get(name)
            if m:
                used.add(name)
                items.append(entry(m, label, name))
        if not items:
            continue
        groups.append({"name": title, "app_label": f"tt-{key}", "app_url": "", "has_module_perms": True, "models": items,
                       "tt_key": key, "tt_folded": key in FOLDED, "tt_current": False})
    # the current page: the longest menu link the path starts with ("Preisliste" /price/liste/ wins over "Preise einzeln" /price/)
    best = max((e for g in groups for e in g["models"] if e.get("admin_url") and path.startswith(e["admin_url"])),
               key=lambda e: len(e["admin_url"]), default=None)
    for g in groups:
        for e in g["models"]:
            e["tt_current"] = e is best
        g["tt_current"] = any(e["tt_current"] for e in g["models"])
    return groups
