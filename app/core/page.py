"""Everything a public page needs: texts, shops, images and the data block for the page script."""
import json
from urllib.parse import quote
import time
from datetime import date, datetime

from django.core import signing

from django.middleware.csrf import get_token
from django.utils import translation

from catalog.services import fmt_eur, min_price, snapshot
from content.models import MediaAsset
from content.texts import fill, texts
from core.cache import cached, site_version
from shops.hours import day_list, footer_lines, open_data, summary
from shops.models import BERLIN, Shop

from legal.cookies import cookie_table

from .models import SiteSettings
from .routes import PAGES, alternates, page_url

# The only inline script: adds the motion class before first paint so the hero animation starts with the page.
# Its hash is allowed in the Content-Security-Policy (see core.middleware); keep the two in sync via HEAD_JS_HASH.
HEAD_JS = 'if(!matchMedia("(prefers-reduced-motion: reduce)").matches)document.documentElement.classList.add("anim")'
HEAD_JS_HASH = "sha256-" + __import__("base64").b64encode(__import__("hashlib").sha256(HEAD_JS.encode()).digest()).decode()

MONTHS = {
    "de": ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"],
    "en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
}


def date_long(d: date, lang: str) -> str:
    if lang == "de":
        return f"{d.day}. {MONTHS['de'][d.month - 1]} {d.year}"
    return f"{d.day} {MONTHS['en'][d.month - 1]} {d.year}"


def images() -> dict:
    def build():
        out = {}
        for a in MediaAsset.objects.filter(published=True):
            u = a.urls()
            if "s" not in u:
                continue
            u["alt"] = {"de": a.alt("de"), "en": a.alt("en")}
            out[a.key] = u
        return out

    return cached("images", build)


def shops_data(lang: str) -> list[dict]:
    def build():
        out = []
        shops = list(Shop.objects.filter(active=True).prefetch_related("hours").order_by("order"))
        for s in shops:
            # "10553 Berlin-Moabit" (Bezirk Mitte, Ortsteil Moabit), as on the shop card since 25 Nov 2026
            place = s.area if s.area.startswith(s.city) else s.city
            weekly = s.weekly_hours()
            out.append({
                "key": s.key, "area": s.area, "short": s.short, "street": s.street, "zip": f"{s.postal_code} {place}",
                "postal_code": s.postal_code, "city": s.city, "tel": s.phone, "telTxt": s.phone_display, "email": s.email,
                "maps": s.maps_url, "route": s.route_url, "rating": float(s.rating) if s.rating is not None else None, "count": s.rating_count,
                "asof": date_long(s.rating_fetched_at.date(), lang) if s.rating_fetched_at else "",
                "photo": s.photo.key if s.photo_id else f"shop-{s.key}", "workshop": s.is_workshop, "mailin": s.is_mail_in,
                "hours": summary([s], lang), "lat": float(s.latitude) if s.latitude is not None else None,
                "lng": float(s.longitude) if s.longitude is not None else None, "place_id": s.google_place_id,
                "weekly": {d: [(o.strftime("%H:%M"), c.strftime("%H:%M")) for o, c in iv] for d, iv in weekly.items()},
                "days": day_list(weekly, lang),
                # Google reviews open directly (call with the owner, 25 Nov 2026)
                "reviews": f"https://search.google.com/local/reviews?placeid={s.google_place_id}" if s.google_place_id else s.maps_url,
                # Google Maps embed, loaded only after the visitor clicks "Karte laden" (call with the owner, 27 Nov 2026)
                "embed": "https://www.google.com/maps?q=" + quote(
                    s.maps_query or f"{s.street}, {s.postal_code} {s.city}") + f"&z=16&hl={lang}&output=embed",
            })
        return out

    return cached(f"shops-{lang}", build)


def page_texts(lang: str) -> dict:
    def build():
        T = dict(texts(lang))
        shops = list(Shop.objects.filter(active=True).prefetch_related("hours").order_by("order"))
        long_h, short_h = summary(shops, lang, long=True), summary(shops, lang)
        for k in ("shops_p", "lf_p"):
            if isinstance(T.get(k), str):
                T[k] = fill(T[k], hours=long_h)
        if isinstance(T.get("wi_s"), str):
            T["wi_s"] = fill(T["wi_s"], hours=short_h)
        T["f_hours_lines"] = footer_lines(shops, lang, T.get("f_hours_sun", ""))
        return T

    return cached(f"page-texts-{lang}", build)


JS_IMAGES = ("hero", "cat-phone", "cat-tablet", "cat-laptop", "cat-console", "rep-display", "rep-battery", "rep-port",
             "rep-back", "rep-camera", "rep-water")


def base_context(request, key: str = "home", alt: dict | None = None, title: str = "", description: str = "") -> dict:
    lang = translation.get_language() or "de"
    S = SiteSettings.load()
    T = page_texts(lang)
    IMGS = images()
    snap = snapshot()
    shops = shops_data(lang)
    request.alternates = alt or alternates(key)
    get_token(request)  # sets the csrftoken cookie the page script sends with form posts
    consent_cats = S.consent_categories
    data = {
        "lang": lang,
        "t": T,
        "wa": S.whatsapp_number,
        "urls": {k: page_url(k, lang) for k in PAGES},
        "api": {"catalog": f"/api/catalog.json?v={site_version()}", "request": "/api/requests/", "consent": "/api/consent/"},
        "shops": [{k: s[k] for k in ("key", "area", "short", "street", "zip", "tel", "telTxt", "maps", "route", "mailin")} for s in shops],
        "open": open_data(),
        "img": {k: IMGS[k] for k in JS_IMAGES if k in IMGS},
        "consent": {"v": S.consent_version, "cats": consent_cats},
        "mailin": next((f"TipTop Service 24, {s['street']}, {s['postal_code']} {s['city']}" for s in shops if s["mailin"]), ""),
        "home": key == "home",
        "page": key,
        "ts": signing.dumps(int(time.time()), salt="form-ts"),
        "cookies": cookie_table(lang, consent_cats),
    }
    if S.analytics_enabled and S.matomo_url:
        data["matomo"] = {"url": S.matomo_url, "site": S.matomo_site_id}
    if S.ads_enabled and S.google_ads_id:
        data["ads"] = {"gads": S.google_ads_id}
    if S.adsense_on:
        data.setdefault("ads", {})["adsense"] = S.adsense_client
    main = next((s for s in shops if s["workshop"]), shops[0] if shops else None)
    return {
        "ts": data["ts"],
        "T": T, "IMGS": IMGS, "SHOPS": shops, "MAIN_SHOP": main, "snap": snap, "page_key": key,
        "page_title": title, "page_description": description,
        "page_data": json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"),
        "hero_price": fmt_eur(min_price(snap, "phone", "display"), lang) if snap["models"] else "",
        "consent_cats": consent_cats,
        "today_wd": datetime.now(BERLIN).weekday(),
        # Settings → Google-Suche (6 Dec 2026): the picture shown when a link to the site is shared
        "og_image": _og_image(S, IMGS),
    }


def _og_image(S, IMGS) -> str:
    img = IMGS.get(S.share_image.key) if S.share_image_id and S.share_image else None
    img = img or IMGS.get("hero")
    try:
        return img["l"]["jpg"]
    except (TypeError, KeyError):
        return ""
