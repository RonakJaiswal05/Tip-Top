"""The accessories page /de/zubehoer/ and /en/accessories/ (owner, call of 9 Dec 2026).

The products come from the admin (Laden und Website > Zubehör). Until the owner adds some, the page says honestly that
accessories are sold in the shop and the selection will follow here with photos, with call and WhatsApp buttons.
"""
from django.shortcuts import render
from django.utils import translation

from core.models import SiteSettings
from core.page import base_context
from core.routes import alternates
from core.views import wa_link
from legal.views import canonical_redirect

from .models import Accessory, fmt_price
from .texts import fill


def accessories_page(request):
    lang = translation.get_language()
    redirect = canonical_redirect(request, "accessories", lang)
    if redirect:
        return redirect
    ctx = base_context(request, "accessories", alt=alternates("accessories"))
    T, IMGS = ctx["T"], ctx["IMGS"]
    S = SiteSettings.load()
    items = []
    for a in Accessory.objects.filter(active=True).select_related("image"):
        key = a.image.key if a.photo and a.image_id else ""
        items.append({"name": a.name(lang), "text": a.description(lang), "price": fmt_price(a.price, lang),
                      "img": key if key in IMGS else ""})
    street = (ctx["MAIN_SHOP"] or {}).get("street", "")
    ctx.update({
        "items": items,
        "has_prices": any(x["price"] for x in items),
        "acc_text": fill(T.get("acc_lead" if items else "acc_empty", ""), a=street),
        "acc_wa": wa_link(S.whatsapp_number, T.get("wa_acc", "")),
        "page_title": T.get("acc_title", ""),
        "page_description": T.get("acc_desc", ""),
    })
    return render(request, "site/accessories.html", ctx)
