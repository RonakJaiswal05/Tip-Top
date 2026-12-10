"""Seed the catalogue from the approved prototype.

The data comes from app/seed/prototype.json, which seed/extract_prototype.js builds from prototype/index.html
(the catalogue part is prototype/src/js/engine.js, spliced in by assemble.py). Prices are the prototype's
placeholders, computed by the prototype's own price() so they match it exactly, until the client's price list is
imported with `manage.py import_prices`.

Running the seed again is safe: it adds what is missing and never overwrites a price that was imported or edited in
the admin (unless reset_prices=True). Since the owner manages repair types in the admin (27 Nov 2026), repair names,
settings, the per-device lists and base prices are only written on a fresh database, or with from_prototype=True when
a new prototype from the chat should be taken over (dev). Repair types added in the admin are never touched.
"""
import json
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.db import transaction
from simple_history.utils import bulk_create_with_history

from .models import (
    Brand, CabinetDrawer, Category, CategoryPrice, DeviceModel, FeaturedRepair, Price, PriceSource, RepairName,
    RepairOption, RepairType, Tier, slugify_de,
)
from .services import prioritise

SEED_FILE = Path(settings.BASE_DIR) / "seed" / "prototype.json"
LOGO_DIR = Path(settings.REPO_DIR) / "prototype" / "img" / "brands"

# Brand -> logo file name in prototype/img/brands (see README.txt there). Valve has no own logo; its drawer uses steam.svg.
BRAND_LOGO_FILE = {
    "Apple": "apple", "Samsung": "samsung", "Google": "google", "Xiaomi": "xiaomi", "Huawei": "huawei",
    "OnePlus": "oneplus", "Oppo": "oppo", "Sony": "sony", "Motorola": "motorola", "Lenovo": "lenovo", "HP": "hp",
    "Dell": "dell", "ASUS": "asus", "Acer": "acer", "Microsoft": "microsoft", "MSI": "msi", "Nintendo": "nintendo",
}
# Drawers whose logo differs from the brand's own
DRAWER_OWN_LOGO = {"PlayStation": "playstation", "DualSense": "playstation", "Xbox": "xbox", "Steam Deck": "steam"}
# Logos that are a wordmark (the prototype's BRAND_WORDMARK): the drawer label drops the repeated brand word.
WORDMARK_BRANDS = {"Samsung", "Sony", "Lenovo", "ASUS", "Acer", "MSI", "Oppo"}
CONSOLE_TYPES = "BbHP"


def load() -> dict:
    return json.loads(SEED_FILE.read_text(encoding="utf-8"))


def _logo_path(name: str) -> Path | None:
    for ext in ("svg", "png", "webp"):
        p = LOGO_DIR / f"{name}.{ext}"
        if p.is_file():
            return p
    return None


def _seed_lists(d: dict, cats: dict, reps: dict):
    """The prototype's LISTS / CON (which repairs each device type gets) and TOP6 (big cards), for its own repairs."""
    keys = set(reps)
    diag = "diagnosis" in reps
    RepairOption.objects.filter(repair__key__in=keys).delete()
    # Client, 6 Dec 2026: display, battery, charging port, diagnosis first, the diagnosis in every list (prioritise)
    for cat in ("phone", "tablet", "laptop"):
        for i, key in enumerate(prioritise(d["LISTS"][cat], diag)):
            req = "face_id" if key == "faceid" and cat == "phone" else "jack" if key == "jack" and cat == "phone" else ""
            RepairOption.objects.create(category=cats[cat], repair=reps[key], order=i, requires=req)
    for ctype, ks in d["CON"].items():
        for i, key in enumerate(prioritise(ks, diag)):
            RepairOption.objects.create(category=cats["console"], console_type="" if ctype == "X" else ctype, repair=reps[key], order=i)
    FeaturedRepair.objects.filter(repair__key__in=keys).delete()
    for cat, ks in d["TOP6"].items():
        for i, key in enumerate(prioritise(ks, diag)):
            FeaturedRepair.objects.get_or_create(category=cats[cat], repair=reps[key], defaults={"order": i})


def _seed_base(d: dict, cats: dict, reps: dict, only_missing: bool = False):
    """Base prices (BASE). Only in the shape the repair currently has (the admin can switch Premium/Original off)."""
    for cat, m in d["BASE"].items():
        for key, v in m.items():
            rep = reps[key]
            rows = ((Tier.ORIGINAL, v[0]), (Tier.PREMIUM, v[1])) if isinstance(v, list) else ((Tier.STANDARD, v),)
            if rep.has_tiers != isinstance(v, list):
                rows = ((Tier.STANDARD, v[1]),) if isinstance(v, list) else ((Tier.ORIGINAL, v), (Tier.PREMIUM, v))
            for tier, amount in rows:
                if only_missing:
                    CategoryPrice.objects.get_or_create(category=cats[cat], repair=rep, tier=tier, defaults={"amount": amount})
                else:
                    CategoryPrice.objects.update_or_create(category=cats[cat], repair=rep, tier=tier, defaults={"amount": amount})


@transaction.atomic
def seed_catalog(reset_prices: bool = False, from_prototype: bool = False, log=print) -> dict:
    d = load()
    T, SV, SV_CAT = d["T"], d["SV"], d["SV_CAT"]
    stats = {}

    # Categories
    cats = {}
    for i, key in enumerate(d["CATS"]):
        cats[key], _ = Category.objects.update_or_create(key=key, defaults=dict(
            name_de=T["de"][f"cat_{key}"], name_en=T["en"][f"cat_{key}"],
            subtitle_de=T["de"][f"cat_{key}_s"], subtitle_en=T["en"][f"cat_{key}_s"],
            tip_de=T["de"][f"tip_{key}"], tip_en=T["en"][f"tip_{key}"], order=i,
        ))
    stats["categories"] = len(cats)

    # Repair types, per-category names
    # only the mainboard keeps an "ab" price (owner, call of 9 Dec 2026); the prototype also has the SSD upgrade
    fixed, frm, K = set(d["FIXED"]), set(d["FROM"]) & {"mainboard"}, d["K"]
    icon_of = d.get("ICON_OF") or {"cport": "port", "tmr": "drift"}
    reps = {}
    fresh = not RepairOption.objects.exists()
    sync = from_prototype or fresh
    for i, (key, (en, de)) in enumerate(SV.items()):
        values = dict(name_de=de, name_en=en, icon=icon_of.get(key, key), has_tiers=(key == "display"), fixed_price=key in fixed,
                      default_from=key in frm, price_weight=Decimal(str(K.get(key, 0.5))), order=i)
        if sync:
            reps[key], _ = RepairType.objects.update_or_create(key=key, defaults=values)
        else:
            reps[key], _ = RepairType.objects.get_or_create(key=key, defaults=values)
    for cat, m in SV_CAT.items():
        for key, (en, de) in m.items():
            if sync:
                RepairName.objects.update_or_create(repair=reps[key], category=cats[cat], defaults=dict(name_de=de, name_en=en))
            else:
                RepairName.objects.get_or_create(repair=reps[key], category=cats[cat], defaults=dict(name_de=de, name_en=en))
    stats["repair_types"] = len(reps)
    stats["lists"] = "from prototype" if sync else "kept (admin)"

    # Which repairs each device gets (LISTS, CON). Console rows with no type are the list for unknown consoles (CON.X).
    # Rows of repair types added in the admin stay; without from_prototype the lists are left as the admin has them.
    if sync:
        _seed_lists(d, cats, reps)
        _seed_base(d, cats, reps)
    else:
        _seed_base(d, cats, reps, only_missing=True)

    # Brands, in order of first appearance
    brands = {}
    order = 0
    for cat in d["CATS"]:
        for b in d["M"][cat]:
            if b not in brands:
                brands[b], created = Brand.objects.get_or_create(name=b, defaults={"slug": slugify_de(b), "order": order})
                if not created and brands[b].order != order:
                    brands[b].order = order
                    brands[b].save(update_fields=["order"])
                order += 1
    logos = 0
    for name, brand in brands.items():
        f = BRAND_LOGO_FILE.get(name)
        p = _logo_path(f) if f else None
        if p and not brand.logo:
            with p.open("rb") as fh:
                brand.logo.save(p.name, File(fh), save=False)
            brand.logo_is_wordmark = name in WORDMARK_BRANDS
            brand.save()
            logos += 1
    stats["brands"] = len(brands)

    # Brand cabinet
    labels = {"br_phone": "phone", "br_laptop": "laptop", "br_console": "console"}
    for lab, items in d["BRANDWALL"]:
        for i, item in enumerate(items):
            label, cat, b = item[:3]
            own = DRAWER_OWN_LOGO.get(label)
            drawer, _ = CabinetDrawer.objects.update_or_create(group=labels[lab], label=label, defaults=dict(
                category=cats[cat], brand=brands[b], order=i, use_brand_logo=own is None,
            ))
            p = _logo_path(own) if own else None
            if p and not drawer.logo:
                with p.open("rb") as fh:
                    drawer.logo.save(p.name, File(fh), save=True)
                logos += 1
    stats["logos_attached"] = logos

    # Device models, newest first as in the prototype lists
    real_ids = set(d["REAL"])
    no_repairs = {(p["cat"], p["brand"], p["name"]): sorted(set(p["all"]) - set(p["services"])) for p in d["PRICES"]}
    models = []
    for cat in d["CATS"]:
        for b, entries in d["M"][cat].items():
            for i, e in enumerate(entries.split("|")):
                name, f, fl = e.split(":")
                ctype = next((c for c in fl if c in CONSOLE_TYPES), "")
                dm = DeviceModel.objects.filter(category=cats[cat], brand=brands[b], name=name).first() or DeviceModel(
                    category=cats[cat], brand=brands[b], name=name
                )
                dm.price_factor = Decimal(f)
                dm.popular = "p" in fl
                dm.has_face_id = "F" in fl
                dm.has_headphone_jack = "J" in fl
                dm.console_type = ctype
                dm.sort_order = i * 10
                dm.legacy_key = slugify_de(f"{cat}-{b}-{name}")
                dm.save(keep_factor=True)
                # Repairs this model physically can't have (the prototype's NOSV). Set once; the admin can change them.
                no = no_repairs.get((cat, b, name), [])
                if no and not dm.excluded_repairs.exists():
                    dm.excluded_repairs.set([reps[k] for k in no])
                models.append(dm)
    stats["models"] = len(models)
    seeded = {dm.id for dm in models}
    others = DeviceModel.objects.exclude(id__in=seeded).filter(active=True)
    stats["models_not_in_prototype"] = others.count()  # added in the admin, or renamed in the prototype: left alone

    # Placeholder prices exactly as the prototype computed them
    created = 0
    by_entry = {(p["cat"], p["brand"], p["name"]): p for p in d["PRICES"]}
    if reset_prices:
        Price.objects.all().delete()
    existing = {(m, r, t): (pk, amount, src) for pk, m, r, t, amount, src in
                Price.objects.values_list("id", "model_id", "repair_id", "tier", "amount", "source")}
    new, changed = [], []
    for dm in models:
        p = by_entry[(dm.category.key, dm.brand.name, dm.name)]
        source = PriceSource.WEBSITE if p["id"] in real_ids else PriceSource.PLACEHOLDER
        for key, v in p["prices"].items():
            rep = reps[key]
            if rep.fixed_price:
                continue  # comes from the category base price
            rows = [(Tier.PREMIUM, v[0]), (Tier.ORIGINAL, v[1])] if isinstance(v, list) else [(Tier.STANDARD, v)]
            for tier, amount in rows:
                if amount is None:
                    continue
                cur = existing.get((dm.id, rep.id, tier))
                if cur is None:
                    new.append(Price(model=dm, repair=rep, tier=tier, amount=amount, is_from=rep.default_from, source=source))
                elif cur[2] == PriceSource.PLACEHOLDER and cur[1] != Decimal(str(amount)):
                    changed.append((cur[0], amount))  # a placeholder the prototype has since changed (never an edited price)
    bulk_create_with_history(new, Price, batch_size=500, default_change_reason="Startdaten aus dem Prototyp")
    created += len(new)
    for pk, amount in changed:
        pr = Price.objects.get(pk=pk)
        pr.amount = amount
        pr._change_reason = "Platzhalter aus dem Prototyp aktualisiert"
        pr.save(update_fields=["amount", "updated_at"])
    stats["prices_created"] = created
    stats["placeholders_updated"] = len(changed)
    stats["prices_total"] = Price.objects.count()
    # bulk writes send no post_save signal: rebuild cached catalogue data once this transaction is committed
    from core.cache import bump

    transaction.on_commit(bump)
    log(", ".join(f"{k}: {v}" for k, v in stats.items()))
    return stats
