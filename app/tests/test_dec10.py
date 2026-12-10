"""Owner call of 9 Dec 2026: 6-digit order numbers, online walk-in booking with "Kunde ist da" and the 48-hour clean-up,
several notes per order, PDF invoices with cancellation, pickup slip and device sticker, status chips, display as two
cards with fixed prices ("ab" only for the mainboard), and a photo per repair."""
import json
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import Group, User
from django.test import Client, override_settings
from django.utils import timezone

from catalog.models import Price, RepairType
from catalog.services import REPAIR_PHOTO_KEYS, snapshot
from core.models import SiteSettings
from leads.models import Invoice, RepairTicket, TicketNote, normalise_ticket, ticket_number

from .base import SeededTestCase

PW = "Test-Passwort-2026!"


class NumberTests(SeededTestCase):
    def test_new_numbers_are_six_digits(self):
        codes = {RepairTicket.objects.create(name="A", phone="030 1234567", repair="Display").code for _ in range(25)}
        self.assertEqual(len(codes), 25)
        for c in codes:
            self.assertRegex(c, r"^[1-9]\d{5}$")
            self.assertEqual(ticket_number(c), c)

    def test_old_letter_codes_still_work(self):
        self.assertEqual(normalise_ticket(" tt-7k4 q9m "), "7K4Q9M")
        self.assertEqual(normalise_ticket("482 913"), "482913")
        self.assertEqual(ticket_number("7K4Q9M"), "TT-7K4-Q9M")
        t = RepairTicket.objects.create(code="7K4Q9M", name="Alt", phone="030 1234567", repair="Akku")
        r = Client().get("/de/status/7K4Q9M/")
        self.assertIn(r.status_code, (301, 302))
        self.assertTrue(r["Location"].endswith("/status/TT-7K4-Q9M/"))  # the readable address
        self.assertEqual(Client().get(f"/de/status/{t.number}/").status_code, 200)

    def test_status_page_finds_a_numeric_order(self):
        t = RepairTicket.objects.create(name="A", phone="030 1234567", repair="Display")
        r = Client().get(f"/de/status/{t.number}/")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, t.number)
        self.assertNotContains(r, "030 1234567")


class VisitBookingTests(SeededTestCase):
    def post(self, body):
        c, token, ts = self.fresh_client()
        body = {"kind": "visit", "lang": "de", "ts": ts, **body}
        with self.captureOnCommitCallbacks(execute=True):
            return c.post("/api/requests/", json.dumps(body), content_type="application/json", HTTP_X_CSRFTOKEN=token)

    def booking(self, **kw):
        snap = snapshot()
        m = next(x for x in snap["models"] if x["slug"] == "apple-iphone-13")
        data = {"name": "Lena Test", "phone": "0176 1234567", "email": "", "arrival": "now", "notes": "Bitte schnell",
                "category": "phone", "model_id": m["id"], "device": "Apple iPhone 13",
                "repairs": [{"key": "display", "tier": "o", "name": "Display", "price": 219}],
                "repairs_text": "Display Reparatur (Original-Teil)", "total": "219 €", "total_amount": 219}
        data.update(kw)
        return self.post(data)

    def test_booking_creates_a_prebooked_order_with_a_number(self):
        r = self.booking()
        self.assertEqual(r.status_code, 200, r.content)
        j = r.json()
        self.assertRegex(j["nr"], r"^\d{6}$")
        self.assertTrue(j["status_url"].endswith(f"/status/{j['nr']}/"))
        t = RepairTicket.objects.get(code=j["nr"])
        self.assertEqual(t.status, RepairTicket.Status.PREBOOKED)
        self.assertEqual(t.source, RepairTicket.Source.ONLINE)
        self.assertEqual(t.device_model.slug, "apple-iphone-13")
        self.assertEqual(t.price, Decimal("219"))
        self.assertEqual(t.customer_note, "Bitte schnell")
        self.assertIsNotNone(t.arrival_at)
        page = Client().get(j["status_url"]).content.decode()
        self.assertIn("Online angemeldet", page)
        self.assertNotIn("Lena Test", page)

    def test_from_price_is_not_stored_as_the_agreed_price(self):
        r = self.booking(repairs=[{"key": "mainboard", "name": "Mainboard", "price": 149, "from": True}], total_amount=149)
        self.assertIsNone(RepairTicket.objects.get(code=r.json()["nr"]).price)

    def test_later_time_and_validation(self):
        later = (timezone.localtime() + timedelta(days=1)).replace(hour=15, minute=0, second=0, microsecond=0)
        r = self.booking(arrival=later.strftime("%Y-%m-%dT%H:%M"))
        self.assertEqual(r.status_code, 200, r.content)
        t = RepairTicket.objects.get(code=r.json()["nr"])
        self.assertEqual(timezone.localtime(t.arrival_at).hour, 15)
        far = (timezone.localtime() + timedelta(days=30)).strftime("%Y-%m-%dT%H:%M")
        with override_settings(FORM_RATE_LIMIT=100):
            self.assertEqual(self.booking(email="kein-at-zeichen").json()["field"], "email")
            self.assertEqual(self.booking(arrival="morgen irgendwann").json()["field"], "arrival")
            self.assertEqual(self.booking(arrival=far).json()["field"], "arrival")
            self.assertEqual(self.booking(name="").json()["field"], "name")
            self.assertEqual(self.booking(phone="12").json()["field"], "phone")
        self.assertEqual(RepairTicket.objects.count(), 1)

    def test_unconfirmed_bookings_are_deleted_after_48_hours(self):
        from core.tasks import purge_prebookings

        old = RepairTicket.objects.create(name="Alt", phone="030 1", repair="Display", status="prebooked", source="online")
        new = RepairTicket.objects.create(name="Neu", phone="030 2", repair="Display", status="prebooked", source="online")
        came = RepairTicket.objects.create(name="Da", phone="030 3", repair="Display", status="received", source="online")
        RepairTicket.objects.filter(pk__in=[old.pk, came.pk]).update(created_at=timezone.now() - timedelta(hours=49))
        purge_prebookings()
        self.assertEqual(set(RepairTicket.objects.values_list("name", flat=True)), {"Neu", "Da"})


@override_settings(OTP_ENFORCE=False)
class OrderAdminTests(SeededTestCase):
    def login(self, role="Owner"):
        u = User.objects.create_user(role.replace(" ", "").lower(), password=PW, is_staff=True)
        u.groups.add(Group.objects.get(name=role))
        c = Client()
        r = c.post("/admin/login/", {"username": u.username, "password": PW, "next": "/admin/"})
        self.assertEqual(r.status_code, 302)
        return c, u

    def prebooked(self):
        return RepairTicket.objects.create(name="Lena Test", phone="0176 1234567", email="lena@example.org",
                                           repair="Display Reparatur (Original-Teil)", price=219, status="prebooked",
                                           source="online", arrival_at=timezone.now(), customer_note="Bitte schnell")

    def test_start_page_lists_bookings_and_customer_arrives(self):
        c, u = self.login()
        t = self.prebooked()
        r = c.get("/admin/")
        self.assertContains(r, "Online angemeldet")
        self.assertContains(r, t.number)
        self.assertContains(r, "Kunde ist da")
        r = c.post(f"/admin/leads/repairticket/{t.pk}/angekommen/")
        self.assertEqual(r.status_code, 302)
        t.refresh_from_db()
        self.assertEqual(t.status, RepairTicket.Status.RECEIVED)
        self.assertIsNotNone(t.confirmed_at)
        self.assertEqual(c.get(f"/admin/leads/repairticket/{t.pk}/angekommen/").status_code, 405)

    def test_order_page_buttons_notes_and_history(self):
        c, u = self.login()
        t = self.prebooked()
        page = c.get(f"/admin/leads/repairticket/{t.pk}/change/").content.decode()
        for text in ("Kunde ist da", "Abholschein drucken", "Gerät-Aufkleber drucken", "WhatsApp: Status senden",
                     "E-Mail: Status senden", "mailto:lena@example.org", "Bitte schnell", "Rechnung erstellen"):
            self.assertIn(text, page)
        self.assertNotIn("Speichern und neu hinzufügen", page)
        TicketNote.objects.create(ticket=t, text="Display bestellt", author=u)
        page = c.get(f"/admin/leads/repairticket/{t.pk}/change/").content.decode()
        self.assertIn("Display bestellt", page)
        self.assertIn("Statusverlauf", page)

    def test_front_desk_sees_notes_and_history(self):
        c, u = self.login("Front desk")
        t = self.prebooked()
        TicketNote.objects.create(ticket=t, text="Kunde zahlt bar")
        page = c.get(f"/admin/leads/repairticket/{t.pk}/change/").content.decode()
        self.assertIn("Kunde zahlt bar", page)
        self.assertIn("Statusverlauf", page)

    def test_list_status_chips_and_search(self):
        c, u = self.login()
        t = self.prebooked()
        RepairTicket.objects.create(name="Fertig", phone="030 9", repair="Akku", status="collected")
        r = c.get("/admin/leads/repairticket/?status=offen")
        self.assertContains(r, "tt-chip")
        self.assertContains(r, "Lena Test")
        self.assertNotContains(r, ">Fertig<")
        self.assertContains(c.get("/admin/leads/repairticket/?status=prebooked"), "Lena Test")
        self.assertContains(c.get(f"/admin/leads/repairticket/?q={t.number}"), "Lena Test")

    def test_slip_and_sticker(self):
        c, u = self.login()
        t = self.prebooked()
        for url, size in ((f"/admin/leads/repairticket/{t.pk}/abholschein/", "62mm 100mm"),
                          (f"/admin/leads/repairticket/{t.pk}/abholschein/?format=a6", "A6"),
                          (f"/admin/leads/repairticket/{t.pk}/aufkleber/", "62mm 29mm")):
            r = c.get(url)
            self.assertEqual(r.status_code, 200)
            self.assertContains(r, t.number)
            self.assertContains(r, size)

    def test_invoice_numbers_vat_and_cancellation(self):
        c, u = self.login()
        t = self.prebooked()
        url = f"/admin/leads/repairticket/{t.pk}/rechnung/"
        self.assertContains(c.get(url), "Rechnung erstellen")
        today = timezone.localdate().isoformat()
        body = {"customer_name": "Lena Test", "customer_address": "", "service_date": today, "payment": "cash",
                "text0": "Display Reparatur", "amount0": "119,00", "text1": "", "amount1": ""}
        r = c.post(url, body)
        self.assertEqual(r.status_code, 302, r.content[:400])
        inv = Invoice.objects.get()
        year = timezone.localtime().year
        self.assertEqual(inv.number, f"RE-{year}-0001")
        self.assertEqual(inv.amounts(), (Decimal("100.00"), Decimal("19.00"), Decimal("119.00")))
        pdf = c.get(f"/admin/leads/invoice/{inv.pk}/pdf/")
        self.assertEqual(pdf.status_code, 200)
        self.assertTrue(b"".join(pdf.streaming_content).startswith(b"%PDF"))
        # over 250 euros the address is required
        r = c.post(url, {**body, "amount0": "300,00"})
        self.assertContains(r, "Adresse")
        self.assertEqual(Invoice.objects.count(), 1)
        # a small business invoice has no VAT
        S = SiteSettings.load()
        S.small_business = True
        S.save()
        c.post(url, {**body, "amount0": "50"})
        small = Invoice.objects.get(number=f"RE-{year}-0002")
        self.assertTrue(small.small_business)
        self.assertEqual(small.amounts()[1], Decimal("0"))
        # cancellation: a new invoice with negative amounts that points to the first one
        from leads.invoices import cancel

        st = cancel(inv, u)
        self.assertEqual(st.number, f"RE-{year}-0003")
        self.assertEqual(st.cancels, inv)
        self.assertEqual(st.total, Decimal("-119.00"))
        self.assertTrue(st.is_cancellation)

    def test_technician_cannot_make_invoices(self):
        c, u = self.login("Technician")
        t = self.prebooked()
        self.assertIn(c.get(f"/admin/leads/repairticket/{t.pk}/rechnung/").status_code, (302, 403))


class DisplayCardTests(SeededTestCase):
    def test_only_the_mainboard_has_from_prices(self):
        self.assertFalse(Price.objects.filter(is_from=True).exclude(repair__key="mainboard").exists())
        self.assertFalse(RepairType.objects.filter(default_from=True).exclude(key="mainboard").exists())

    def test_home_rail_shows_display_premium_and_original(self):
        html = Client().get("/de/").content.decode()
        rail = html[html.index('id="rail"'):html.index("</div>", html.index('id="rail"'))]
        self.assertIn('data-rail="display:p"', rail)
        self.assertIn('data-rail="display:o"', rail)
        self.assertIn("Display Reparatur Premium", rail)
        self.assertIn("Display Reparatur Original", rail)

    def test_texts_for_the_price_step(self):
        d = self.page_data(Client().get("/de/").content.decode())
        t = d["t"]
        for k in ("tier_p_n", "tier_o_n", "call_b", "route_b", "wb_b", "wb_send", "wb_done_nr", "st_prebooked"):
            self.assertIn(k, t)
        self.assertTrue(d["shops"][0]["route"].startswith("https://www.google.com/maps/dir/?api=1&destination="))


class RepairPhotoTests(SeededTestCase):
    def test_each_repair_has_its_own_photo_key(self):
        apple = REPAIR_PHOTO_KEYS["phone_apple"]
        for k in ("camglass", "frontcam", "faceid", "speaker"):
            self.assertEqual(apple[k], f"rep-{k}")
        self.assertEqual(len(set(apple.values())), len(apple))  # no repair borrows another repair's photo

    def test_other_android_phones_get_no_samsung_back_or_camera(self):
        generic = REPAIR_PHOTO_KEYS["phone"]
        for k in ("back", "camera", "battery", "water"):
            self.assertNotIn(k, generic)


class SettingsPageTests(SeededTestCase):
    """Audit of 10 Dec 2026: the invoice settings must be on the settings page, not only in the database."""

    def test_invoice_settings_on_page(self):
        from django.contrib.auth import get_user_model
        from django.core.management import call_command
        from django.contrib.auth.models import Group
        from core.models import SiteSettings

        call_command("setup_roles", verbosity=0)
        u = get_user_model().objects.create_user("owner10", password="Test-Passwort-2026!", is_staff=True)
        u.groups.add(Group.objects.get(name="Owner"))
        c = self.client
        with override_settings(OTP_ENFORCE=False):
            c.force_login(u)
            S = SiteSettings.load()
            page = c.get(f"/admin/core/sitesettings/{S.pk}/change/").content.decode()
        for name in ("vat_rate", "small_business", "invoice_note"):
            self.assertIn(f'name="{name}"', page)
