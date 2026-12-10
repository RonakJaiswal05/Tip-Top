"""Seed page texts, FAQ, media, workshop cards and the before/after pair from the prototype (see catalog.seed)."""
from pathlib import Path

from django.conf import settings
from django.core.files.base import ContentFile
from django.db import transaction

from catalog.models import RepairType
from catalog.seed import load

from .models import FAQ, BeforeAfter, ContentBlock, MediaAsset, WorkshopCard

IMG_DIR = Path(settings.REPO_DIR) / "prototype" / "img"
# Images the Django site adds itself (prototype/ belongs to the claude.ai chat): key -> title
SITE_IMG_DIR = Path(settings.BASE_DIR) / "seed" / "img"
SITE_IMGS = {
    # First frame of the hero film (prototype/img/hero-loop.mp4), shown on desktop until the film plays. When the film
    # is replaced in Settings, replace this image too (Inhalte > Medien, key hero-film) or the start will jump again.
    # The chat ships it as prototype/img/hero-film.jpg since 27 Nov 2026.
    "hero-film": "Hero film: first frame (desktop)",
    # "Fehlerdiagnose" photo for phone repair cards (catalog.services.REPAIR_PHOTO_KEYS), made in ChatGPT on 6 Dec 2026
    # in the repair photos' style (prompt in docs/Bildprompts-Fehlerdiagnose.md). An opened phone shows no brand, so
    # the same picture serves iPhones (rep-) and the other phones (and-).
    "rep-diagnosis": "Repair: fault diagnosis (phone)",
    "and-diagnosis": "Repair: fault diagnosis (phone)",
    # Call of 9 Dec 2026: a photo per repair (camera glass, Face ID etc. showed the display photo), Samsung pictures
    # only on Samsung phones, a Pixel set for Google, diagnosis photos for tablets, laptops and consoles. Made in Canva
    # in the repair photos' style; files in app/seed/img.
    "rep-camglass": "Repair: camera glass (iPhone)",
    "rep-frontcam": "Repair: front camera (iPhone)",
    "rep-faceid": "Repair: Face ID (iPhone)",
    "rep-speaker": "Repair: speaker (iPhone)",
    "rep-mainboard": "Repair: mainboard (phone)",
    "and-mainboard": "Repair: mainboard (phone)",
    "samsung-display": "Repair: display (Samsung)",
    "samsung-battery": "Repair: battery (Samsung)",
    "samsung-port": "Repair: charging port (Samsung)",
    "samsung-back": "Repair: back cover (Samsung)",
    "samsung-camera": "Repair: camera (Samsung)",
    "samsung-water": "Repair: water damage (Samsung)",
    "google-display": "Repair: display (Google Pixel)",
    "google-battery": "Repair: battery (Google Pixel)",
    "google-port": "Repair: charging port (Google Pixel)",
    "google-back": "Repair: back cover (Google Pixel)",
    "google-camera": "Repair: camera (Google Pixel)",
    "google-phone": "Device: Google Pixel",
    "tab-diagnosis": "Repair: fault diagnosis (tablet)",
    "lap-diagnosis": "Repair: fault diagnosis (laptop)",
    "con-diagnosis": "Repair: fault diagnosis (console)",
}

# The film the site shows, when it is not the chat's latest (6 Dec 2026, Ronak: back to the story film of 27 Nov).
# Files here win over prototype/img: hero-loop.mp4 (4:5, desktop hero), tiptop-film-m.mp4 (9:16, "Film ansehen")
# and hero-film.jpg (frame 0 of hero-loop.mp4, 720x900). Empty the folder to follow the prototype again.
FILM_DIR = Path(settings.BASE_DIR) / "seed" / "film"


def film_source(name: str) -> Path:
    """Where a film file comes from: app/seed/film if it has one, otherwise the chat's prototype/img."""
    own = FILM_DIR / name
    return own if own.is_file() else IMG_DIR / name


# Site images that share one file (key -> file name in app/seed/img)
SITE_IMG_FILE = {"and-diagnosis": "rep-diagnosis", "and-mainboard": "rep-mainboard"}

# Texts only the prototype needed (admin preview, image prompt tool, "saved in this browser" notes)
DROP = {
    "ad_title", "ad_sign", "ad_user", "ad_pass", "ad_demo", "ad_tabs", "ad_out", "ad_site", "ad_search", "ad_save",
    "ad_reset", "ad_saved", "ad_resetd", "ad_rep", "ad_price", "ad_pick", "ad_cat", "ad_brand", "ad_name", "ad_level",
    "levels", "ad_faceid", "ad_kind", "kinds", "ad_add", "ad_added", "ad_err", "ad_none", "ad_cols", "ad_reqs_note",
    "via_cb", "via_form", "via_wd", "q_p", "q_o", "img_btn", "img_h", "img_p", "copy", "copied_p", "attach", "real",
    "file", "proto", "proto_foot", "f_hours", "faq", "lab", "ad_dup", "via_sell",
}

# Texts that change for the live site. Opening hours now come from the admin ({hours}, {t}); prototype-only wording goes.
CHANGES = {
    "de": {
        "open": "Jetzt geöffnet, bis {t} Uhr",
        "closed": "Geschlossen, öffnet {d} um {t} Uhr",
        "shops_p": "Beusselstraße 18, 10553 Berlin. Ohne Termin, {hours}.",
        "wi_s": "Ohne Termin, {hours}",
        "lf_p": "Sag uns, was kaputt ist. Wir melden uns während der Öffnungszeiten, {hours}.",
        "ai_blocked": "Das Mikrofon ist gesperrt. Erlaube den Zugriff in deinem Browser oder tipp es einfach ein.",
    },
    "en": {
        "open": "Open now, until {t}",
        "closed": "Closed, opens {d} at {t}",
        "shops_p": "Beusselstraße 18, 10553 Berlin. No appointment needed, {hours}.",
        "wi_s": "No appointment, {hours}",
        "lf_p": "Tell us what's broken. We reply during opening hours, {hours}.",
        "ai_blocked": "The microphone is blocked. Allow access in your browser or just type it instead.",
    },
}

# New texts for the live site
NEW = {
    "price_note": ("Die Preise sind Platzhalter, bis die Preisliste des Shops eingespielt ist.",
                   "Prices are placeholders until the shop's price list is loaded."),
    "closed_now": ("Geschlossen", "Closed"),
    "cc_p_min": ("Wir nutzen nur notwendige Speichereinträge, damit die Seite funktioniert, etwa für deine Sprachwahl, "
                 "deine Auswahl hier und den Schutz unserer Formulare. Statistik- oder Werbedienste setzen wir nicht ein. "
                 "Du kannst deine Wahl jederzeit unter „Cookie-Einstellungen“ ändern.",
                 "We only use necessary storage so the site works, for example for your language, your choice here and to "
                 "protect our forms. We don't use any statistics or advertising services. You can change your choice any "
                 "time under “Cookie settings”."),
    "cc_p_stats": ("Wir nutzen notwendige Speichereinträge, damit die Seite funktioniert. Mit deiner Einwilligung nutzen wir außerdem "
                   "Statistik (Matomo, eigener Server). Ablehnen hat keine Nachteile, und du kannst deine Wahl jederzeit unter "
                   "„Cookie-Einstellungen“ ändern.",
                   "We use necessary storage so the site works. With your consent we also use statistics (Matomo, on our own "
                   "server). Rejecting costs you nothing, and you can change your choice any time under “Cookie settings”."),
    "cc_p_ads": ("Wir nutzen notwendige Speichereinträge, damit die Seite funktioniert. Mit deiner Einwilligung nutzen wir außerdem "
                 "Marketing (Google Ads, Meta-Pixel), wobei Daten in die USA übermittelt werden können. Ablehnen hat keine Nachteile, "
                 "und du kannst deine Wahl jederzeit unter „Cookie-Einstellungen“ ändern.",
                 "We use necessary storage so the site works. With your consent we also use marketing (Google Ads, Meta Pixel), "
                 "which can send data to the USA. Rejecting costs you nothing, and you can change your choice any time under "
                 "“Cookie settings”."),
    "err_send": ("Das hat nicht geklappt. Bitte versuch es noch einmal oder ruf uns an.",
                 "That didn't work. Please try again or give us a call."),
    "err_rate": ("Gerade kommen zu viele Anfragen von deinem Anschluss. Bitte versuch es in ein paar Minuten noch einmal oder ruf uns an.",
                 "Too many requests from your connection right now. Please try again in a few minutes or give us a call."),
    "sending": ("Wird gesendet …", "Sending…"),
    "lf_done_nojs": ("Danke! Deine Anfrage ist da. Wir melden uns während der Öffnungszeiten.",
                     "Thanks! We've got your request and will get back to you during opening hours."),
    "lab_count": ("20000", "20000"),  # "more than 20,000 customers" (client, 17 Nov 2026)
    # hours list, one day per line: "Sonntag geschlossen" ("closed" is the live status text, see CHANGES)
    "closed_day": ("geschlossen", "closed"),
    # model pages
    "mp_title": ("{m} Reparatur in Berlin · Preise", "{m} repair in Berlin · prices"),
    "mp_h1b": ("Reparatur in Berlin", "Repair in Berlin"),
    "mp_lead": ("Alle Reparaturpreise für dein {m} auf einen Blick. Komm ohne Termin in unseren Laden in Moabit, die meisten "
                "Reparaturen sind in unter einer Stunde fertig.",
                "Every repair price for your {m} at a glance. Walk in without an appointment at our shop in Moabit; most repairs "
                "are done in under an hour."),
    "mp_prices": ("Preise für {m}", "Prices for {m}"),
    "mp_book": ("Buchen", "Book"),
    "mp_wa": ("Per WhatsApp fragen", "Ask on WhatsApp"),
    "mp_wa_msg": ("Hallo TipTop, ich habe eine Frage zur Reparatur meines {m}.", "Hello TipTop, I have a question about repairing my {m}."),
    "mp_more": ("Weitere {b}-Modelle", "More {b} models"),
    "mp_home": ("Start", "Home"),
    "mp_models": ("Reparatur", "Repairs"),
    "mp_desc": ("{m} Reparatur in Berlin-Moabit: {list}. Preise inkl. MwSt., ohne Termin.",
                "{m} repair in Berlin-Moabit: {list}. Prices incl. VAT, no appointment needed."),
    "mi_p": ("Wähl dein Gerät und sieh alle Reparaturpreise auf einen Blick.", "Pick your device to see every repair price at a glance."),
    "all_models": ("Alle Modelle und Preise", "All models and prices"),
    "f_hours_sun": ("So geschlossen", "Sun closed"),
    "lab_go": ("Preis berechnen", "Get a price"),
    "guide": ("Richtwert für {m}: {p}", "Guide price for {m}: {p}"),
    "skip": ("Zum Inhalt springen", "Skip to content"),
    "lang_l": ("Sprache", "Language"),
    "menu": ("Menü", "Menu"),
    "nav_main": ("Hauptnavigation", "Main"),
    "bld_l": ("Reparaturpreis", "Repair price"),
    # Request inbox: one-tap WhatsApp status messages (owner, 27 Nov 2026, instead of live tracking)
    "wa_status_progress": ("Dein Gerät ist in Bearbeitung.", "Your device is being repaired."),
    "wa_status_ready": ("Dein Gerät ist fertig und kann abgeholt werden.", "Your device is ready for pickup."),
    # Repair tickets and the status page (client, 6 Dec 2026)
    "nav_status": ("Reparaturstatus", "Repair status"),
    "st_title": ("Reparaturstatus", "Repair status"),
    "st_lead": ("Gib deine Auftragsnummer ein. Du findest sie auf deinem Abholschein oder in unserer WhatsApp-Nachricht.",
                "Enter your ticket number. You'll find it on your receipt or in our WhatsApp message."),
    "st_label": ("Auftragsnummer", "Ticket number"),
    "st_ph": ("z. B. 482913", "e.g. 482913"),
    "st_btn": ("Status ansehen", "Check status"),
    "st_fine": ("Hier stehen nur dein Gerät und der Stand der Reparatur, kein Name und keine Telefonnummer.",
                "This page only shows your device and the repair status, no name or phone number."),
    "st_notfound": ("Diese Nummer finden wir nicht. Bitte prüf sie noch einmal oder ruf uns an.",
                    "We can't find this number. Please check it or give us a call."),
    "st_rate": ("Zu viele Versuche. Bitte versuch es in einer Stunde noch einmal oder ruf uns an.",
                "Too many attempts. Please try again in an hour or give us a call."),
    "st_order": ("Auftrag", "Ticket"),
    "st_note": ("Nachricht von uns", "A note from us"),
    "st_pickup": ("Abholen im Laden", "Pick up at the shop"),
    "st_updated": ("Zuletzt aktualisiert: {d}", "Last updated: {d}"),
    "st_help": ("Fragen zu deinem Auftrag?", "Questions about your repair?"),
    "st_received": ("Angenommen", "Received"),
    "st_diagnosis": ("Wir prüfen dein Gerät", "We're checking your device"),
    "st_parts": ("Wartet auf das Ersatzteil", "Waiting for the part"),
    "st_in_repair": ("In Reparatur", "Being repaired"),
    "st_ready": ("Fertig, du kannst es abholen", "Ready for pickup"),
    "st_collected": ("Abgeholt", "Picked up"),
    "st_closed": ("Ohne Reparatur abgeschlossen", "Closed without repair"),
    "wa_ticket": ("Hallo, hier ist TipTop Service 24. Dein Reparaturauftrag {nr} ({d}): {s}. Den Stand siehst du jederzeit hier: {u}",
                  "Hi, this is TipTop Service 24. Your repair {nr} ({d}): {s}. You can check the status any time here: {u}"),
    "wa_ticket_q": ("Hallo TipTop, ich habe eine Frage zu meinem Auftrag {nr}.", "Hi TipTop, I have a question about my repair {nr}."),
    # Call of 9 Dec 2026: display as two cards, direct call, route, walk-in booking with an order number, email status
    "tier_p_n": ("Premium", "Premium"),
    "tier_o_n": ("Original", "Original"),
    "call_b": ("Jetzt anrufen", "Call now"),
    "route_b": ("Route in Google Maps", "Directions in Google Maps"),
    "wb_b": ("Ohne Termin vorbeikommen", "Walk in without an appointment"),
    "wb_s": ("Online anmelden, Auftragsnummer sofort", "Book online, get your order number straight away"),
    "wb_when": ("Wann kommst du?", "When will you come?"),
    "wb_now": ("Jetzt gleich", "Right now"),
    "wb_email": ("E-Mail (freiwillig)", "Email (optional)"),
    "wb_notes": ("Hinweis für uns (freiwillig)", "Note for us (optional)"),
    "wb_notes_ph": ("z. B. Gerät ist nass geworden", "e.g. the phone got wet"),
    "wb_send": ("Anmelden und Auftragsnummer erhalten", "Book and get your order number"),
    "wb_closed": ("Gerade sind keine Zeiten frei. Ruf uns an oder schreib uns auf WhatsApp.",
                  "No times available right now. Give us a call or message us on WhatsApp."),
    "wb_done_t": ("Du bist angemeldet", "You're booked in"),
    "wb_done_nr": ("Deine Auftragsnummer", "Your order number"),
    "wb_done_p": ("Wir erwarten dich {w} in der Beusselstraße 18. Nenn uns im Laden einfach diese Nummer. Den Stand deiner "
                  "Reparatur siehst du danach jederzeit unter Reparaturstatus.",
                  "We expect you {w} at Beusselstraße 18. Just tell us this number in the shop. After that you can check your "
                  "repair any time under Repair status."),
    "wb_at": ("{d} um {t} Uhr", "{d} at {t}"),
    "wb_done_keep": ("Kommst du nicht, löschen wir die Anmeldung nach 48 Stunden.",
                     "If you don't come, we delete the booking after 48 hours."),
    "wb_status": ("Status ansehen", "Check status"),
    "fine_wb": ("Wir nutzen deine Angaben nur für diesen Reparaturauftrag. Mehr in der {p}.",
                "We only use your details for this repair. More in our {p}."),
    "err_arrival": ("Bitte wähl eine Uhrzeit.", "Please pick a time."),
    "err_email": ("Bitte prüf deine E-Mail-Adresse oder lass das Feld leer.", "Please check your email address or leave it empty."),
    "st_prebooked": ("Online angemeldet, bring dein Gerät vorbei", "Booked online, bring your device in"),
    "mail_ticket_subj": ("Dein Reparaturauftrag {nr}: {s}", "Your repair {nr}: {s}"),
    "wd_mail_err": ("Die Bestätigung konnte nicht sofort verschickt werden. Wir senden sie, sobald es geht, und melden uns.",
                    "We couldn't send the confirmation straight away. We'll send it as soon as possible and get in touch."),
    # Accessories page /de/zubehoer/ (owner, call of 9 Dec 2026). Products come from the admin (Zubehör); until he adds
    # them, the page says so honestly. {a} = the shop's street.
    "nav_acc": ("Zubehör", "Accessories"),
    "acc_h": ("Zubehör", "Accessories"),
    "acc_title": ("Zubehör im Laden in Berlin-Moabit", "Accessories at our shop in Berlin-Moabit"),
    "acc_desc": ("Zubehör von TipTop Service 24 in Berlin-Moabit: im Laden in der Beusselstraße 18. Frag per Telefon oder "
                 "WhatsApp, ob dein Artikel da ist.",
                 "Accessories from TipTop Service 24 in Berlin-Moabit, at our shop on Beusselstraße 18. Call or message us on "
                 "WhatsApp to check whether your item is in stock."),
    "acc_lead": ("Das bekommst du bei uns im Laden in der {a}. Frag gern vorher, ob dein Artikel da ist.",
                 "You can get these at our shop on {a}. Feel free to ask first whether your item is in stock."),
    "acc_empty": ("Zubehör bekommst du bei uns im Laden in der {a}. Bald zeigen wir dir die Auswahl hier mit Fotos. Bis dahin: "
                  "Ruf an oder schreib uns, was du suchst.",
                  "You can get accessories at our shop on {a}. We'll show the range here with photos soon. Until then, call "
                  "or message us with what you're looking for."),
    "acc_ask": ("Frag uns, ob dein Zubehör da ist", "Ask us whether your accessory is in stock"),
    "acc_ask_sub": ("Schreib uns, was du suchst", "Tell us what you're looking for"),
    "acc_in_shop": ("Preis im Laden", "Price in the shop"),
    "acc_vat": ("Alle Preise inklusive MwSt.", "All prices include VAT."),
    "wa_acc": ("Hallo TipTop, ich suche Zubehör: ", "Hello TipTop, I'm looking for an accessory: "),
}

GROUPS = [
    ("nav_", "Navigation"), ("cta", "Navigation"), ("h1", "Startseite: Kopf"), ("hero", "Startseite: Kopf"), ("stk_", "Startseite: Kopf"),
    ("pick", "Startseite: Kopf"), ("ask", "Startseite: Beschreiben"), ("mic", "Startseite: Beschreiben"), ("ai_", "Startseite: Beschreiben"),
    ("facts", "Startseite: Kopf"), ("glass", "Startseite: Kopf"), ("cat_", "Kategorien"), ("tip_", "Preisrechner"),
    ("pop_", "Startseite: Reparaturen"), ("br_", "Startseite: Marken"), ("cmp_", "Startseite: Vorher/nachher"),
    ("before", "Startseite: Vorher/nachher"), ("after", "Startseite: Vorher/nachher"), ("lab", "Startseite: Werkstatt"),
    ("sell", "Startseite: Ankauf"), ("conds", "Startseite: Ankauf"), ("wa_", "WhatsApp-Nachrichten"), ("shops", "Startseite: Filialen"),
    ("open", "Öffnungszeiten"), ("closed", "Öffnungszeiten"), ("today", "Öffnungszeiten"), ("tomorrow", "Öffnungszeiten"),
    ("days", "Öffnungszeiten"), ("ways", "Startseite: Filialen"), ("faq", "Startseite: FAQ"), ("f_", "Footer"),
    ("lf_", "Anfrageformular"), ("wheres", "Anfrageformular"), ("vias", "Anfrageformular"), ("cc_", "Cookie-Banner"),
    ("mic_", "Spracheingabe"), ("wd_", "Widerruf"), ("lg_", "Rechtstexte"), ("fine_", "Datenschutz-Hinweise"), ("lk_", "Datenschutz-Hinweise"),
    ("gmb_", "Google-Bewertungen"), ("sp_", "Startseite: Ankauf"), ("r_", "Preisrechner"), ("snd_", "Startseite: Kopf"),
    ("call_now", "Navigation"), ("err_", "Formulare"), ("cb_", "Preisrechner"), ("name_l", "Formulare"), ("phone_l", "Formulare"),
    ("acc_", "Zubehör"),
]

ALT = {
    "hero": ("Hände in blauen Handschuhen heben das gesprungene Display eines geöffneten Smartphones mit einem Saugnapf an",
             "Gloved hands lifting the cracked screen off an opened smartphone with a suction cup"),
    "cat-phone": ("Smartphone mit gesprungenem Display auf blauem Papier", "Smartphone with a cracked screen on blue paper"),
    "cat-tablet": ("Tablet mit gesprungenem Display auf rosa Papier", "Tablet with a cracked screen on pink paper"),
    "cat-laptop": ("Aufgeklappter Laptop mit gesprungenem Bildschirm auf grünem Papier", "Opened laptop with a cracked screen on green paper"),
    "cat-console": ("Spielkonsole und Controller auf orangem Papier", "Games console and controller on orange paper"),
    "rep-display": ("Smartphone mit zersplittertem Display neben einem neuen Ersatzdisplay", "Smartphone with a shattered screen next to a new replacement screen"),
    "rep-battery": ("Geöffnetes Smartphone, der alte Akku wird herausgenommen", "Opened smartphone with the old battery being lifted out"),
    "rep-port": ("Die Ladebuchse eines Smartphones wird mit einem Pinsel gereinigt", "A smartphone's charging port being cleaned with a brush"),
    "rep-back": ("Smartphone mit stark gesprungener Glasrückseite", "Smartphone with a badly cracked glass back"),
    "rep-camera": ("Kameramodul eines Smartphones in einer Pinzette", "A smartphone camera module held in tweezers"),
    "rep-water": ("Nasses, geöffnetes Smartphone, die Platine liegt im Ultraschallreiniger", "Wet opened smartphone with its board in an ultrasonic cleaner"),
    "before": ("Vorher: Smartphone mit zersplittertem Display", "Before: smartphone with a shattered screen"),
    "after": ("Nachher: dasselbe Smartphone mit neuem, unbeschädigtem Display", "After: the same smartphone with a new, undamaged screen"),
    "lab-solder": ("Techniker lötet unter dem Mikroskop an einer Platine", "Technician micro-soldering a board under the microscope"),
    "lab-ic": ("Heißluftdüse über einer Smartphone-Platine, eine Pinzette hebt einen Chip an", "Hot-air nozzle over a phone board while tweezers lift a chip"),
    "lab-water": ("Korrodierte Platine wird mit Pinsel und Isopropanol gereinigt", "Corroded board being cleaned with a brush and isopropyl alcohol"),
    "lab-data": ("Speicherchip auf einem Programmieradapter zur Datenrettung", "Memory chip on a programmer adapter for data recovery"),
    "sell": ("Gebrauchte Smartphones, Tablet und Controller auf farbigem Papier", "Used phones, a tablet and a controller on coloured paper"),
    "shop-moabit": ("Ladenfront von TipTop Service 24 in der Beusselstraße 18 am Abend",
                    "The TipTop Service 24 shop front on Beusselstraße 18 in the evening"),
}
DECORATIVE = {"hero", "cat-phone", "cat-tablet", "cat-laptop", "cat-console", "rep-display", "rep-battery", "rep-port",
              "rep-back", "rep-camera", "rep-water", "sell", "lab-solder", "lab-ic", "lab-water", "lab-data", "shop-moabit"}
# Repair photos per device type (catalog.services.REPAIR_PHOTO_KEYS): decorative, the card names the repair.
DECORATIVE_PREFIXES = ("and-", "tab-", "lap-", "con-", "rep-", "samsung-", "google-")
# The owner's own photos (CLAUDE.md "What already exists"); everything else was generated and gets replaced.
REAL_PHOTOS = {"lab-solder", "lab-ic", "lab-water", "lab-data", "shop-moabit"}
REP_IMG = {"display": "rep-display", "battery": "rep-battery", "port": "rep-port", "back": "rep-back", "camera": "rep-camera",
           "water": "rep-water", "cport": "rep-port"}
# Workshop cards, in the order of the prototype's T.lab texts (photo key, repair the card opens). The fourth,
# "Datenrettung" with lab-data (the owner at his desk), was removed at the owner's request on 9 Dec 2026 (migration
# content 0003); a new micro-soldering photo will come as a card added in the admin.
LAB = [("lab-solder", "mainboard"), ("lab-ic", "mainboard"), ("lab-water", "water"), ("lab-data", "data")]
LAB_REMOVED = {"lab-data"}


def group_of(key: str) -> str:
    for prefix, g in GROUPS:
        if key.startswith(prefix):
            return g
    return "Preisrechner"


def texts_from_prototype() -> dict[str, tuple]:
    d = load()
    T = d["T"]
    out = {}
    for key in T["de"]:
        if key in DROP:
            continue
        de, en = CHANGES["de"].get(key, T["de"][key]), CHANGES["en"].get(key, T["en"][key])
        out[key] = (de, en)
    for key, (de, en) in NEW.items():
        out[key] = (de, en)
    return out


@transaction.atomic
def seed_texts(overwrite: bool = False) -> int:
    n = 0
    for key, (de, en) in texts_from_prototype().items():
        fmt, raw_de = ContentBlock.serialise(de)
        _, raw_en = ContentBlock.serialise(en)
        obj = ContentBlock.objects.filter(key=key).first()
        if obj and not overwrite:
            continue
        ContentBlock.objects.update_or_create(key=key, defaults=dict(format=fmt, text_de=raw_de, text_en=raw_en, group=group_of(key)))
        n += 1
    return n


def seed_faq(overwrite: bool = False) -> int:
    """FAQ from the prototype. With overwrite, the questions are brought back to the prototype's wording (by order)."""
    if FAQ.objects.exists() and not overwrite:
        return 0
    T = load()["T"]
    rows = list(zip(T["de"]["faq"], T["en"]["faq"]))
    for i, ((qd, ad), (qe, ae)) in enumerate(rows):
        FAQ.objects.update_or_create(order=i, defaults=dict(question_de=qd, answer_de=ad, question_en=qe, answer_en=ae))
    FAQ.objects.filter(order__gte=len(rows)).delete()
    return len(rows)


def _same_file(asset, data: bytes) -> bool:
    try:
        with asset.image.open("rb") as a:
            return a.read() == data
    except (OSError, ValueError):
        return False


FILM_FRAME = (4, 5)  # the desktop hero film is 4:5 (720×900)


def _source_bytes(key: str, src: Path) -> bytes:
    """The file as it goes into the library. The film's first frame is cut to the film's 4:5 shape: the chat shipped
    it as 720×1280 (the phone film's frame) on 3 Dec 2026; a centre cut matches the desktop film, so the start does
    not jump."""
    data = src.read_bytes()
    if key != "hero-film":
        return data
    from io import BytesIO

    from PIL import Image

    im = Image.open(BytesIO(data))
    w, h = im.size
    fw, fh = FILM_FRAME
    if abs(w * fh - h * fw) <= max(w, h) // 100:
        return data
    if w * fh < h * fw:  # too tall
        nh = round(w * fh / fw)
        box = (0, (h - nh) // 2, w, (h - nh) // 2 + nh)
    else:
        nw = round(h * fw / fh)
        box = ((w - nw) // 2, 0, (w - nw) // 2 + nw, h)
    out = BytesIO()
    im.convert("RGB").crop(box).save(out, "JPEG", quality=90, optimize=True)
    return out.getvalue()


def seed_media(log=print, refresh: bool = False, keys=None) -> int:
    """Add the prototype's photos to the media library. With refresh, an existing photo is replaced when the
    prototype's file has changed (new photos from the client, retouched versions). keys limits it to those photos.
    A file of the same name in app/seed/img wins over the chat's prototype/img (rep-battery and rep-back as an
    iPhone 16 Pro Max, Yash, 9 Dec 2026)."""
    n = 0
    # hero-film: the site's own film choice (app/seed/film) first, then the chat's prototype/img, then app/seed/img
    def site_folder(k):
        if k == "hero-film" and film_source("hero-film.jpg").is_file():
            return film_source("hero-film.jpg").parent
        return IMG_DIR if k == "hero-film" and (IMG_DIR / f"{k}.jpg").is_file() else SITE_IMG_DIR

    own = lambda k: SITE_IMG_DIR if (SITE_IMG_DIR / f"{k}.jpg").is_file() else IMG_DIR  # noqa: E731
    items = [(m["id"], m["name"], own(m["id"])) for m in load()["IMGS"]] + [(k, v, site_folder(k)) for k, v in SITE_IMGS.items()]
    for key, name, folder in items:
        if keys is not None and key not in keys:
            continue
        src = folder / f"{SITE_IMG_FILE.get(key, key)}.jpg" if folder == SITE_IMG_DIR else folder / f"{key}.jpg"
        if not src.is_file():
            continue
        asset = MediaAsset.objects.filter(key=key).first()
        data = _source_bytes(key, src)
        if asset and (not refresh or _same_file(asset, data)):
            continue
        alt_de, alt_en = ALT.get(key, ("", ""))
        decorative = key in DECORATIVE or key.startswith(DECORATIVE_PREFIXES) or key in SITE_IMGS
        if asset is None:
            asset = MediaAsset(key=key, title=name, alt_de=alt_de, alt_en=alt_en, decorative=decorative,
                               published=decorative or bool(alt_de and alt_en))
        asset.generated = key not in REAL_PHOTOS
        asset.image.save(f"{key}.jpg", ContentFile(data), save=False)
        asset.save()
        n += 1
        log(f"  image {key}: {asset.variants.get('w')}×{asset.variants.get('h')}")
    for rkey, mkey in REP_IMG.items():
        RepairType.objects.filter(key=rkey, image__isnull=True).update(image=MediaAsset.objects.filter(key=mkey).first())
    from core.cache import bump

    bump()  # .update() sends no signal
    return n


def seed_workshop(overwrite: bool = False) -> int:
    """The workshop cards with the owner's photos. Cards are matched by their photo key, so a card added in the admin is
    never overwritten with the prototype's texts; the removed "Datenrettung" card (LAB_REMOVED) is never created."""
    T = load()["T"]
    rows = [(img, rep, de, en) for (img, rep), de, en in zip(LAB, T["de"]["lab"], T["en"]["lab"]) if img not in LAB_REMOVED]
    if WorkshopCard.objects.exists():
        if not overwrite:
            return 0
        n = 0
        for img, _rep, (td, xd), (te, xe) in rows:
            for c in WorkshopCard.objects.filter(image__key=img):
                c.title_de, c.text_de, c.title_en, c.text_en = td, xd, te, xe
                c.save()
                n += 1
        return n
    for i, (img, rep, (td, xd), (te, xe)) in enumerate(rows):
        WorkshopCard.objects.create(image=MediaAsset.objects.get(key=img), title_de=td, text_de=xd, title_en=te, text_en=xe,
                                    repair=RepairType.objects.filter(key=rep).first(), order=i)
    return len(rows)


def seed_before_after() -> int:
    if BeforeAfter.objects.exists():
        return 0
    b, a = MediaAsset.objects.filter(key="before").first(), MediaAsset.objects.filter(key="after").first()
    if b and a:
        BeforeAfter.objects.create(before=b, after=a)
        return 1
    return 0
