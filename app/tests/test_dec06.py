"""Client feedback of 6 Dec 2026: repair order (display, battery, charging port, diagnosis) with the diagnosis for
every model, Premium/Original switches per device, repair tickets with a public status page, SEO settings, the
AdSense panel and the home layout."""
from urllib.parse import quote

from django.core.cache import cache
from django.test import Client, SimpleTestCase

from catalog.models import DeviceModel, Price, RepairType, Tier
from catalog.services import fmt_eur, min_price, model_repairs, price, services_for, snapshot

from .base import SeededTestCase
from .test_admin import AdminTests
from .test_nov27 import DeviceAdminTests


class RepairOrderTests(SeededTestCase):
    def test_every_model_offers_the_diagnosis_fourth(self):
        snap = snapshot()
        for m in snap["models"]:
            keys = services_for(snap, m)
            self.assertIn("diagnosis", keys, m["slug"])
            self.assertLessEqual(keys.index("diagnosis"), 3, m["slug"])

    def test_most_asked_repairs_first(self):
        snap = snapshot()
        by = {m["slug"]: m for m in snap["models"]}
        self.assertEqual(services_for(snap, by["apple-iphone-15"])[:4], ["display", "battery", "port", "diagnosis"])
        self.assertEqual(services_for(snap, by["samsung-galaxy-tab-s9"])[:4], ["display", "battery", "port", "diagnosis"])
        self.assertEqual(services_for(snap, by["nintendo-switch-oled"])[:4], ["display", "battery", "cport", "diagnosis"])
        ps5 = next(m for m in snap["models"] if m["name"] == "PlayStation 5")
        self.assertEqual(services_for(snap, ps5)[:4], ["hdmi", "tmr", "fan", "diagnosis"])  # no display, battery or port

    def test_home_rail_and_model_page(self):
        html = Client().get("/de/").content.decode()
        rail = html[html.index('id="rail"'):html.index("</div>", html.index('id="rail"'))]
        keys = [k for k in ("display:p", "battery", "port", "diagnosis") if f'data-rail="{k}"' in rail]
        self.assertEqual(keys, ["display:p", "battery", "port", "diagnosis"])
        self.assertLess(rail.index('data-rail="port"'), rail.index('data-rail="diagnosis"'))
        self.assertIn('class="icon-tile"', rail)  # the diagnosis has no photo: an icon tile, not another repair's photo
        page = Client().get("/de/reparatur/apple-iphone-15/").content.decode()
        self.assertEqual(page.count(">Fehlerdiagnose<"), 1)

    def test_excluded_diagnosis_disappears(self):
        m = DeviceModel.objects.get(slug="apple-iphone-15")
        m.excluded_repairs.add(RepairType.objects.get(key="diagnosis"))
        cache.clear()
        snap = snapshot()
        sm = next(x for x in snap["models"] if x["slug"] == "apple-iphone-15")
        self.assertNotIn("diagnosis", services_for(snap, sm))
        self.assertNotIn(">Fehlerdiagnose<", Client().get("/de/reparatur/apple-iphone-15/").content.decode())


class OfferedPartsTests(SeededTestCase):
    user = AdminTests.user
    login = AdminTests.login
    device_form = DeviceAdminTests.device_form

    def test_only_premium(self):
        m = DeviceModel.objects.get(slug="apple-iphone-13")
        premium = Price.objects.get(model=m, repair__key="display", tier=Tier.PREMIUM).amount
        original = Price.objects.get(model=m, repair__key="display", tier=Tier.ORIGINAL).amount
        c, _ = self.login("Owner", otp=True)
        ids = [r.pk for r in model_repairs(m)]
        r = c.post(f"/admin/catalog/devicemodel/{m.pk}/change/", self.device_form(m, repairs=ids, offer_original=""))
        self.assertEqual(r.status_code, 302, r.content[:3000])
        m.refresh_from_db()
        self.assertFalse(m.offer_original)
        self.assertTrue(Price.objects.filter(model=m, repair__key="display", tier=Tier.ORIGINAL).exists())  # kept
        cache.clear()
        snap = snapshot()
        sm = next(x for x in snap["models"] if x["slug"] == "apple-iphone-13")
        self.assertEqual(sm["tr"], "p")
        self.assertEqual(price(snap, sm, "display", "o"), float(premium))  # any request falls back to the part offered
        page = Client().get("/de/reparatur/apple-iphone-13/").content.decode()
        self.assertIn("(Premium-Teil)", page)
        self.assertNotIn("(Original-Teil)", page)
        self.assertNotIn(f"{int(original)} €", page.split("mp-lines", 1)[1].split("</div></div>", 1)[0])

    def test_only_original_and_lowest_price(self):
        m = DeviceModel.objects.get(slug="apple-iphone-13")
        m.offer_premium = False
        m.save()
        cache.clear()
        snap = snapshot()
        sm = next(x for x in snap["models"] if x["slug"] == "apple-iphone-13")
        self.assertEqual(sm["tr"], "o")
        original = float(Price.objects.get(model=m, repair__key="display", tier=Tier.ORIGINAL).amount)
        self.assertEqual(price(snap, sm, "display"), original)
        self.assertGreaterEqual(min_price(snap, "phone", "display"), 0)

    def test_one_part_must_stay_on(self):
        m = DeviceModel.objects.get(slug="apple-iphone-13")
        c, _ = self.login("Owner", otp=True)
        r = c.post(f"/admin/catalog/devicemodel/{m.pk}/change/", self.device_form(m, offer_premium="", offer_original=""))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Mindestens ein Teil")


class TicketTests(SeededTestCase):
    user = AdminTests.user
    login = AdminTests.login

    def make(self, **kw):
        from leads.models import RepairTicket

        data = {"device_model": DeviceModel.objects.get(slug="apple-iphone-15"), "repair": "Display (Original-Teil)", "price": 289,
                "name": "Erika Muster", "phone": "0176 1234567", "public_note": "Das Ersatzteil kommt am Donnerstag."}
        data.update(kw)
        return RepairTicket.objects.create(**data)

    def test_numbers_are_random_and_readable(self):
        from leads.models import normalise_ticket

        codes = {self.make().code for _ in range(20)}
        self.assertEqual(len(codes), 20)
        for c in codes:
            self.assertRegex(c, r"^\d{6}$")  # 6 digits since the call of 9 Dec 2026
        self.assertEqual(normalise_ticket(" tt-7k4 q9m "), "7K4Q9M")

    def test_status_page_shows_device_and_steps_not_the_customer(self):
        t = self.make()
        t.status = "parts"
        t.save()
        r = Client().get(f"/de/status/{t.number}/")
        self.assertEqual(r.status_code, 200)
        html = r.content.decode()
        for s in ("Apple iPhone 15", "Display (Original-Teil)", fmt_eur(289, "de"), "Angenommen", "Wartet auf das Ersatzteil",
                  "Das Ersatzteil kommt am Donnerstag.", 'aria-current="step"'):
            self.assertIn(s, html)
        for private in ("Erika", "Muster", "1234567"):
            self.assertNotIn(private, html)
        self.assertEqual(r["X-Robots-Tag"], "noindex, nofollow")
        self.assertEqual(r["Referrer-Policy"], "no-referrer")
        self.assertIn("no-store", r["Cache-Control"])
        en = Client().get(f"/en/status/{t.number}/").content.decode()
        self.assertIn("Waiting for the part", en)

    def test_form_lookup_and_unknown_numbers(self):
        t = self.make()
        r = Client().get("/de/status/", {"nr": t.number.lower().replace("-", " ")})
        self.assertRedirects(r, f"/de/status/{t.number}/")
        r = Client().get("/de/status/TT-AAA-AAA/")
        self.assertEqual(r.status_code, 404)
        self.assertIn("Diese Nummer finden wir nicht", r.content.decode())

    def test_lookups_are_rate_limited(self):
        from leads.tickets import LOOKUPS_PER_HOUR

        c = Client()
        for _ in range(LOOKUPS_PER_HOUR):
            c.get("/de/status/TT-AAA-AAA/")
        t = self.make()
        r = c.get(f"/de/status/{t.number}/")
        self.assertIn("Zu viele Versuche", r.content.decode())
        self.assertNotIn("Apple iPhone 15", r.content.decode().split("<footer", 1)[0].split("tk-lead", 1)[1])

    def test_hidden_30_days_after_pickup(self):
        from datetime import timedelta

        from django.utils import timezone

        from leads.models import RepairTicket

        t = self.make()
        t.status = "collected"
        t.save()
        self.assertEqual(Client().get(f"/de/status/{t.number}/").status_code, 200)
        RepairTicket.objects.filter(pk=t.pk).update(status_changed_at=timezone.now() - timedelta(days=31))
        cache.clear()
        self.assertEqual(Client().get(f"/de/status/{t.number}/").status_code, 404)

    def test_admin_create_update_whatsapp_and_slip(self):
        from leads.models import RepairTicket, Request

        req = Request.objects.create(kind="form", name="Erika Muster", phone="0176 1234567", device="iPhone 15",
                                     repairs_text="Display Reparatur", language="en")
        c, _ = self.login("Front desk")
        r = c.get(f"/admin/leads/repairticket/add/?request={req.pk}")
        self.assertContains(r, "Erika Muster")
        r = c.post("/admin/leads/repairticket/add/", {
            "status": "received", "repair": "Display Reparatur", "name": "Erika Muster", "phone": "0176 1234567", "language": "en",
            "device": "iPhone 15", "request": req.pk, "created_at_0": "06.12.2026", "created_at_1": "12:00:00",
            "events-TOTAL_FORMS": "0", "events-INITIAL_FORMS": "0", "events-MIN_NUM_FORMS": "0", "events-MAX_NUM_FORMS": "1000",
            "notes_list-TOTAL_FORMS": "1", "notes_list-INITIAL_FORMS": "0", "notes_list-MIN_NUM_FORMS": "0",
            "notes_list-MAX_NUM_FORMS": "1000", "notes_list-0-text": "Kunde zahlt bar",
        })
        self.assertEqual(r.status_code, 302, r.content[:3000])
        t = RepairTicket.objects.get()
        self.assertEqual(t.created_by.username, "frontdesk")
        self.assertEqual(t.notes_list.get().author.username, "frontdesk")  # a note on the new order, with its author
        req.refresh_from_db()
        self.assertEqual(req.status, "in_repair")
        page = c.get(f"/admin/leads/repairticket/{t.pk}/change/").content.decode()
        self.assertIn(t.number, page)
        self.assertIn("https://wa.me/491761234567?text=", page)
        self.assertIn(quote(t.number), page)
        self.assertIn(quote("/en/status/"), page)
        slip = c.get(f"/admin/leads/repairticket/{t.pk}/abholschein/")
        self.assertContains(slip, t.number)
        self.assertContains(slip, "<svg")
        # a technician moves it on; the history records who and when
        tc, _ = self.login("Technician")
        r = tc.post("/admin/leads/repairticket/", {"action": "ticket_ready", "_selected_action": [t.pk]})
        self.assertEqual(r.status_code, 302)
        t.refresh_from_db()
        self.assertEqual(t.status, "ready")
        self.assertEqual(list(t.events.values_list("status", flat=True)), ["received", "ready"])
        self.assertEqual(t.events.last().user.username, "technician")
        self.assertIn("Abholen im Laden", Client().get(f"/de/status/{t.number}/").content.decode())

    def test_links_and_robots(self):
        html = Client().get("/de/").content.decode()
        self.assertGreaterEqual(html.count('href="/de/status/"'), 3)  # header, mobile menu, footer
        robots = Client().get("/robots.txt").content.decode()
        self.assertNotIn("/status/", Client().get("/sitemap.xml").content.decode())
        self.assertTrue("Disallow: /" in robots)


class SeoAdsenseTests(SeededTestCase):
    user = AdminTests.user
    login = AdminTests.login

    def test_home_title_description_and_verification(self):
        from core.models import SiteSettings

        S = SiteSettings.load()
        S.seo_title_de = "Handy-Reparatur Berlin-Moabit ohne Termin | TipTop"
        S.seo_description_de = "Display, Akku und Ladebuchse in Moabit reparieren lassen."
        S.google_site_verification = "abc123XYZ"
        S.save()
        cache.clear()
        html = Client().get("/de/").content.decode()
        self.assertIn("<title>Handy-Reparatur Berlin-Moabit ohne Termin | TipTop</title>", html)
        self.assertIn('content="Display, Akku und Ladebuchse in Moabit reparieren lassen."', html)
        self.assertIn('<meta name="google-site-verification" content="abc123XYZ">', html)
        en = Client().get("/en/").content.decode()
        self.assertNotIn("Handy-Reparatur Berlin-Moabit ohne Termin", en)  # English keeps its default until filled in
        model = Client().get("/de/reparatur/apple-iphone-15/").content.decode()
        self.assertNotIn("google-site-verification", model)

    def test_adsense_off_by_default(self):
        self.assertEqual(Client().get("/ads.txt").status_code, 404)
        r = Client().get("/de/")
        self.assertNotIn("googlesyndication", r["Content-Security-Policy"])
        self.assertNotIn("adsense", self.page_data(r.content.decode()).get("ads", {}))

    def test_adsense_on_loads_only_after_consent(self):
        from core.models import SiteSettings

        S = SiteSettings.load()
        v = S.consent_version
        S.adsense_enabled, S.adsense_client = True, "ca-pub-1234567890123456"
        S.save()
        S.refresh_from_db()
        self.assertEqual(S.consent_version, v + 1)  # the banner asks everyone again, now with "Marketing"
        cache.clear()
        r = Client().get("/de/")
        html = r.content.decode()
        data = self.page_data(html)
        self.assertEqual(data["ads"]["adsense"], "ca-pub-1234567890123456")
        self.assertIn("marketing", data["consent"]["cats"])
        self.assertNotIn("adsbygoogle.js", html)  # no ad script in the page itself; site.js adds it after consent
        self.assertIn("https://pagead2.googlesyndication.com", r["Content-Security-Policy"])
        txt = Client().get("/ads.txt")
        self.assertEqual(txt.content.decode(), "google.com, pub-1234567890123456, DIRECT, f08c47fec0942fa0\n")

    def test_adsense_needs_a_publisher_id(self):
        from django.core.exceptions import ValidationError

        from core.models import SiteSettings

        S = SiteSettings.load()
        S.adsense_enabled = True
        with self.assertRaises(ValidationError):
            S.full_clean()
        c, _ = self.login("Owner", otp=True)
        page = c.get(f"/admin/core/sitesettings/{S.pk}/change/").content.decode()
        for label in ("Google AdSense", "Google-Suche (SEO)", "Name des Geschäfts", "Video im Kopfbereich"):
            self.assertIn(label, page)


class ImageTests(SeededTestCase):
    """Smaller image sizes (400 and 1100 px) and repair photos per phone brand."""

    def _asset(self, key, w=1800, h=1200):
        import io

        from django.core.files.uploadedfile import SimpleUploadedFile
        from PIL import Image

        from content.models import MediaAsset

        buf = io.BytesIO()
        Image.new("RGB", (w, h), (40, 80, 200)).save(buf, "JPEG")
        return MediaAsset.objects.create(key=key, image=SimpleUploadedFile(f"{key}.jpg", buf.getvalue(), "image/jpeg"))

    def test_every_size_is_made_and_offered(self):
        from core.templatetags.tt import picture_html

        a = self._asset("google-display")
        self.assertEqual({k: a.variants[k]["w"] for k in ("xs", "s", "m", "l")}, {"xs": 400, "s": 760, "m": 1100, "l": 1600})
        html = picture_html(a.urls(), "160px")
        for w in (400, 760, 1100, 1600):
            self.assertIn(f" {w}w", html)

    def test_small_original_is_not_listed_twice(self):
        from core.templatetags.tt import _srcset

        a = self._asset("small-photo", 700, 500)
        self.assertEqual(_srcset(a.urls(), "jpg").count(" 700w"), 1)

    def test_brand_set_is_used_for_that_brands_phones_only(self):
        from catalog.services import repair_photo

        self._asset("google-display")
        cache.clear()
        snap = snapshot()
        self.assertEqual(repair_photo(snap, "phone", "Google", "display"), "google-display")
        self.assertEqual(repair_photo(snap, "phone", "Google", "battery"), snap["rimg"]["phone"].get("battery"))
        self.assertEqual(repair_photo(snap, "phone", "Samsung", "display"), snap["rimg"]["phone"].get("display"))
        self.assertNotEqual(repair_photo(snap, "tablet", "Google", "display"), "google-display")

    def test_diagnosis_photo_per_device_type(self):
        """Fehlerdiagnose: the icon tile until a photo exists, then the device type's own photo (never a phone on a
        laptop), on the home page card and in the calculator data."""
        from catalog.services import repair_photo
        from content.models import MediaAsset

        def rail_card(html):
            card = html[html.index('data-rail="diagnosis"'):]
            return card[:card.index("</button>")]

        MediaAsset.objects.filter(key__endswith="-diagnosis").delete()
        cache.clear()
        snap = snapshot()
        self.assertIsNone(repair_photo(snap, "phone", "Apple", "diagnosis"))
        self.assertIn("icon-tile", rail_card(Client().get("/de/").content.decode()))
        self._asset("rep-diagnosis")
        self._asset("lap-diagnosis")
        cache.clear()
        snap = snapshot()
        self.assertEqual(repair_photo(snap, "phone", "Apple", "diagnosis"), "rep-diagnosis")
        self.assertIsNone(repair_photo(snap, "phone", "Samsung", "diagnosis"))  # and-diagnosis not there
        self.assertEqual(repair_photo(snap, "laptop", "Dell", "diagnosis"), "lap-diagnosis")
        self.assertIsNone(repair_photo(snap, "tablet", "Apple", "diagnosis"))
        self.assertIn("/rep-diagnosis.", rail_card(Client().get("/de/").content.decode()))

    def test_model_page_photo_model_then_brand_then_type(self):
        from catalog.services import model_photo

        def page_img():
            cache.clear()
            html = Client().get("/de/reparatur/google-pixel-9/").content.decode()
            hero = html[html.index('class="hero mp-hero"'):]
            return hero[:hero.index("</picture>")]

        from content.models import MediaAsset

        if not MediaAsset.objects.filter(key="cat-phone").exclude(image="").exists():
            MediaAsset.objects.filter(key="cat-phone").delete()
            self._asset("cat-phone")
        self.assertIn("/cat-phone.", page_img())
        self._asset("google-phone")
        self.assertIn("/google-phone.", page_img())
        self.assertIn("/cat-phone.", Client().get("/de/reparatur/samsung-galaxy-s24/").content.decode())  # other brands
        self._asset("google-pixel-9")
        html = page_img()
        self.assertIn("/google-pixel-9.", html)
        self.assertIn(" 400w", html)  # every size, not the raw upload
        m = next(m for m in snapshot()["models"] if m["slug"] == "google-pixel-9")
        self.assertEqual(model_photo(m, {"google-pixel-9": {}, "google-phone": {}}), "google-pixel-9")

    def test_device_photo_upload_goes_to_the_media_library(self):
        import io

        from django.core.files.uploadedfile import SimpleUploadedFile
        from PIL import Image

        from catalog.services import sync_model_photo
        from content.models import MediaAsset

        dm = DeviceModel.objects.get(slug="google-pixel-9")
        buf = io.BytesIO()
        Image.new("RGB", (1200, 1500), (10, 10, 10)).save(buf, "JPEG")
        dm.photo = SimpleUploadedFile("pixel.jpg", buf.getvalue(), "image/jpeg")
        dm.save()
        sync_model_photo(dm)
        a = MediaAsset.objects.get(key="google-pixel-9")
        self.assertTrue(a.published)
        self.assertEqual(a.variants["xs"]["w"], 400)
        self.assertEqual(a.alt_de, dm.full_name("de"))
        dm.photo = None
        dm.save()
        sync_model_photo(dm)
        self.assertFalse(MediaAsset.objects.get(key="google-pixel-9").published)


class FilmChoiceTests(SimpleTestCase):
    """Ronak, 6 Dec 2026: back to the story film of 27 Nov. The site's own film folder wins over the chat's latest."""

    def test_site_film_folder_wins(self):
        from content.seed import FILM_DIR, IMG_DIR, film_source

        for name in ("hero-loop.mp4", "tiptop-film-m.mp4", "hero-film.jpg"):
            self.assertEqual(film_source(name), FILM_DIR / name)
            self.assertTrue(film_source(name).is_file())
        self.assertEqual(film_source("other.mp4"), IMG_DIR / "other.mp4")


class SitePhotoTests(SeededTestCase):
    """Yash, 9 Dec 2026: battery and back cover photos as an iPhone 16 Pro Max. The site's own app/seed/img wins over
    the chat's prototype/img for the same key, and refresh_media replaces only the photos it is given."""

    def test_site_photo_wins_and_only_named_keys_change(self):
        import hashlib

        from django.core.management import call_command

        from content.models import MediaAsset
        from content.seed import IMG_DIR, SITE_IMG_DIR

        for key in ("rep-battery", "rep-back"):
            self.assertTrue((SITE_IMG_DIR / f"{key}.jpg").is_file(), key)
            self.assertTrue((IMG_DIR / f"{key}.jpg").is_file(), key)
        call_command("refresh_media", "rep-back", stdout=open(__import__("os").devnull, "w"))
        self.assertEqual(list(MediaAsset.objects.values_list("key", flat=True)), ["rep-back"])
        a = MediaAsset.objects.get(key="rep-back")
        with a.image.open("rb") as f:
            got = f.read()
        self.assertEqual(hashlib.sha1(got).hexdigest(), hashlib.sha1((SITE_IMG_DIR / "rep-back.jpg").read_bytes()).hexdigest())
        self.assertNotEqual(got, (IMG_DIR / "rep-back.jpg").read_bytes())
