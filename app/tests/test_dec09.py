"""Call with the owner, 9 Dec 2026: an accessories page ("Zubehör") with products from the admin, and the
"Datenrettung" workshop card removed."""
import importlib
import io

from django.apps import apps
from django.contrib.auth.models import Group, User
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, SimpleTestCase, override_settings
from PIL import Image

from content.models import Accessory, MediaAsset, WorkshopCard, fmt_price
from core.routes import page_url

from .base import SeededTestCase

WA = "https://wa.me/493081475791?text="


def jpeg(size=(900, 900), color=(30, 60, 200)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, "JPEG")
    return buf.getvalue()


def upload(name="foto.jpg", size=(900, 900)):
    return SimpleUploadedFile(name, jpeg(size), "image/jpeg")


def main(response) -> str:
    """The visible page content (the page script's data block holds every text of the site)."""
    html = response.content.decode()
    return html[html.index('<main id="main"'):html.index("</main>")]


def asset(key: str) -> MediaAsset:
    a = MediaAsset(key=key, title=key, alt_de=key, alt_en=key, decorative=True)
    a.image.save(f"{key}.jpg", ContentFile(jpeg((600, 400))), save=False)
    a.save()
    return a


class PriceFormatTests(SimpleTestCase):
    def test_cents_and_whole_euros(self):
        self.assertEqual(fmt_price("9.99", "de"), "9,99\u00a0€")
        self.assertEqual(fmt_price("9.99", "en"), "€9.99")
        self.assertEqual(fmt_price("15.00", "de"), "15\u00a0€")
        self.assertEqual(fmt_price(15, "en"), "€15")
        self.assertEqual(fmt_price("1234.50", "de"), "1.234,50\u00a0€")
        self.assertEqual(fmt_price("1234.50", "en"), "€1,234.50")
        self.assertEqual(fmt_price(None, "de"), "")


class AccessoryPageTests(SeededTestCase):
    def test_urls_and_wrong_language_slug(self):
        self.assertEqual(page_url("accessories", "de"), "/de/zubehoer/")
        self.assertEqual(page_url("accessories", "en"), "/en/accessories/")
        self.assertEqual(Client().get("/de/accessories/").headers["Location"], "/de/zubehoer/")
        self.assertEqual(Client().get("/en/zubehoer/").headers["Location"], "/en/accessories/")

    def test_empty_page_is_honest_with_call_and_whatsapp(self):
        for lang, lead, wa, title in (
            ("de", "Zubehör bekommst du bei uns im Laden in der Beusselstraße 18. Bald zeigen wir dir die Auswahl hier mit Fotos.",
             "Hallo%20TipTop%2C%20ich%20suche%20Zubeh%C3%B6r", "<title>Zubehör im Laden in Berlin-Moabit | TipTop Service 24</title>"),
            ("en", "You can get accessories at our shop on Beusselstraße 18. We&#x27;ll show the range here with photos soon.",
             "Hello%20TipTop%2C%20I%27m%20looking%20for%20an%20accessory", "<title>Accessories at our shop in Berlin-Moabit | TipTop Service 24</title>"),
        ):
            url = page_url("accessories", lang)
            r = Client().get(url)
            self.assertEqual(r.status_code, 200, url)
            html, body = r.content.decode(), main(r)
            self.assertIn(f'<html lang="{lang}">', html)
            self.assertIn(lead, body)
            self.assertIn(title, html)
            self.assertIn(f'{url}">', html.split('<link rel="canonical" href="')[1][:120])
            self.assertRegex(html, r'hreflang="de" href="[^"]*/de/zubehoer/"')
            self.assertRegex(html, r'hreflang="en" href="[^"]*/en/accessories/"')
            self.assertRegex(html, r'<meta name="description" content="[^"]{60,160}">')
            self.assertIn('href="tel:+493081475791"', body)
            self.assertIn(WA + wa, body)
            self.assertIn("Beusselstraße 18", body)
            self.assertNotIn("acc-grid", body)
            self.assertNotIn("acc-p", body)  # no price line, no invented products
            self.assertEqual(self.page_data(html)["page"], "accessories")

    def test_products_with_and_without_price(self):
        Accessory.objects.create(name_de="Ladekabel USB-C", description_de="1 m, für Android und iPhone 15", price="9.99", order=1)
        Accessory.objects.create(name_de="Schutzhülle", name_en="Protective case", description_de="Passend für viele Modelle",
                                 description_en="Fits many models", order=2)
        Accessory.objects.create(name_de="Versteckter Artikel", active=False, order=3)
        de = main(Client().get("/de/zubehoer/"))
        self.assertEqual(de.count('<li class="acc-card">'), 2)
        self.assertLess(de.index("Ladekabel USB-C"), de.index("Schutzhülle"))
        for text in ("9,99\u00a0€", "Preis im Laden", "1 m, für Android und iPhone 15", "Alle Preise inklusive MwSt.",
                     "Frag uns, ob dein Zubehör da ist", "Das bekommst du bei uns im Laden in der Beusselstraße 18."):
            self.assertIn(text, de)
        self.assertNotIn("Versteckter Artikel", de)
        self.assertNotIn("Bald zeigen wir dir die Auswahl", de)
        self.assertIn(WA, de)
        en = main(Client().get("/en/accessories/"))
        for text in ("€9.99", "Price in the shop", "Protective case", "Fits many models", "Ladekabel USB-C",
                     "1 m, für Android und iPhone 15", "Ask us whether your accessory is in stock", "All prices include VAT."):
            self.assertIn(text, en)  # no English name or description: the German one is shown
        self.assertNotIn("Schutzhülle", en)
        # no price on any product: no VAT note
        Accessory.objects.filter(price__isnull=False).update(price=None)
        self.assertNotIn("inklusive MwSt.", main(Client().get("/de/zubehoer/")))

    def test_photo_goes_through_the_media_library(self):
        a = Accessory.objects.create(name_de="Panzerglas", price="14.90")
        html = Client().get("/de/zubehoer/").content.decode()
        self.assertIn('class="acc-tile"', html)  # no photo yet: icon tile
        a.photo = upload()
        a.save()
        a.sync_photo()
        m = MediaAsset.objects.get(key=f"zubehoer-{a.pk}")
        self.assertTrue(m.published)
        self.assertEqual(m.variants["xs"]["w"], 400)
        self.assertEqual(a.image, m)
        html = Client().get("/de/zubehoer/").content.decode()
        self.assertIn(f"/zubehoer-{a.pk}.", html)
        self.assertIn(" 400w", html)  # every size, not the raw upload
        self.assertNotIn('class="acc-tile"', html)
        a.photo = None
        a.save()
        a.sync_photo()
        self.assertFalse(MediaAsset.objects.get(key=f"zubehoer-{a.pk}").published)
        self.assertIn('class="acc-tile"', Client().get("/de/zubehoer/").content.decode())
        # deleting the product hides its library photo too
        a.photo = upload()
        a.save()
        a.sync_photo()
        self.assertTrue(MediaAsset.objects.get(key=m.key).published)
        a.delete()
        self.assertFalse(MediaAsset.objects.get(key=m.key).published)

    def test_nav_menu_and_footer_link(self):
        for lang, url, label in (("de", "/de/zubehoer/", "Zubehör"), ("en", "/en/accessories/", "Accessories")):
            html = Client().get(page_url("home", lang)).content.decode()
            self.assertIn(f'<a class="nl-acc" href="{url}">{label}</a>', html)  # header
            self.assertIn(f'<a href="{url}">{label}</a>', html.split('id="mnav"')[1].split("</nav>")[0])  # phone menu
            self.assertIn(f'<li><a href="{url}">{label}</a></li>', html.split("<footer>")[1])  # footer
            # the status page, a legal page and the accessories page itself have it too
            for key in ("status", "impressum", "accessories"):
                self.assertIn(f'href="{url}"', Client().get(page_url(key, lang)).content.decode(), key)
        html = Client().get("/de/zubehoer/").content.decode()
        self.assertIn('<a class="nl-acc" href="/de/zubehoer/" aria-current="page">', html)

    def test_sitemap(self):
        xml = Client().get("/sitemap.xml").content.decode()
        self.assertIn("/de/zubehoer/</loc>", xml)
        self.assertIn("/en/accessories/</loc>", xml)
        self.assertRegex(xml, r'hreflang="en" href="[^"]*/en/accessories/"')


@override_settings(OTP_ENFORCE=False)
class AccessoryAdminTests(SeededTestCase):
    def client_for(self, role):
        u = User.objects.create_user(role.replace(" ", "").lower(), password="Sehr-sicheres-Passwort-1", is_staff=True)
        u.groups.add(Group.objects.get(name=role))
        c = Client()
        c.force_login(u)
        return c

    def test_owner_adds_a_product_with_photo(self):
        c = self.client_for("Owner")
        self.assertContains(c.get("/admin/content/accessory/add/"), "Preis in €")
        r = c.post("/admin/content/accessory/add/", {
            "name_de": "Ladegerät 20 W", "name_en": "", "description_de": "", "description_en": "", "price": "19,90",
            "order": "0", "active": "on", "photo": upload("lader.jpg"),
        })
        self.assertEqual(r.status_code, 302, r.context["adminform"].form.errors if r.status_code == 200 else "")
        a = Accessory.objects.get(name_de="Ladegerät 20 W")
        self.assertEqual(str(a.price), "19.90")
        self.assertTrue(MediaAsset.objects.get(key=f"zubehoer-{a.pk}").published)
        html = Client().get("/de/zubehoer/").content.decode()
        self.assertIn("Ladegerät 20 W", html)
        self.assertIn("19,90\u00a0€", html)
        self.assertIn(f"/zubehoer-{a.pk}.", html)
        lst = c.get("/admin/content/accessory/")
        self.assertContains(lst, "Ladegerät 20 W")
        # "7.50" with a point works too; a negative price does not
        data = {"name_de": "Kabel", "order": "1", "active": "on", "price": "7.50"}
        self.assertEqual(c.post("/admin/content/accessory/add/", data).status_code, 302)
        self.assertEqual(str(Accessory.objects.get(name_de="Kabel").price), "7.50")
        self.assertEqual(c.post("/admin/content/accessory/add/", {**data, "name_de": "Minus", "price": "-1"}).status_code, 200)
        self.assertFalse(Accessory.objects.filter(name_de="Minus").exists())
        # in the menu group "Laden und Website", before the legal texts
        menu = c.get("/admin/").content.decode()
        shop = menu[menu.index("Laden und Website"):menu.index("Rechtstexte")]
        self.assertIn("/admin/content/accessory/", shop)

    def test_roles(self):
        self.assertEqual(self.client_for("Manager").get("/admin/content/accessory/add/").status_code, 200)
        desk = self.client_for("Front desk")
        self.assertEqual(desk.get("/admin/content/accessory/").status_code, 200)  # looks up what is in stock
        self.assertEqual(desk.get("/admin/content/accessory/add/").status_code, 403)
        self.assertEqual(self.client_for("Technician").get("/admin/content/accessory/").status_code, 403)


class WorkshopCardTests(SeededTestCase):
    def test_seed_has_no_data_recovery_card(self):
        from content.seed import seed_workshop

        for key in ("lab-solder", "lab-ic", "lab-water", "lab-data"):
            asset(key)
        self.assertEqual(seed_workshop(), 3)
        self.assertEqual(sorted(WorkshopCard.objects.values_list("image__key", flat=True)), ["lab-ic", "lab-solder", "lab-water"])
        self.assertFalse(WorkshopCard.objects.filter(title_de="Datenrettung").exists())
        # overwriting the texts matches cards by their photo, so a card added in the admin keeps its own text
        own = WorkshopCard.objects.create(image=MediaAsset.objects.get(key="lab-data"), title_de="Eigene Karte", title_en="Own",
                                          text_de="x", text_en="x", order=9)
        self.assertEqual(seed_workshop(overwrite=True), 3)
        own.refresh_from_db()
        self.assertEqual(own.title_de, "Eigene Karte")
        html = Client().get("/de/").content.decode()
        self.assertIn('class="lgrid" id="labTrack"', html)  # four cards: the prototype's two columns
        own.delete()
        html = Client().get("/de/").content.decode()
        self.assertIn('class="lgrid lg3" id="labTrack"', html)  # three cards: one row of three
        self.assertNotIn("Datenrettung", html.split('id="workshop"')[1].split("</section>")[0])

    def test_migration_hides_only_the_lab_data_card(self):
        cards = {}
        for i, (key, title) in enumerate((("lab-solder", "Mikrolöten"), ("lab-ic", "IC-Reparatur"), ("lab-water", "Wasserschaden"),
                                          ("lab-data", "Datenrettung"))):
            cards[key] = WorkshopCard.objects.create(image=asset(key), title_de=title, title_en=title, text_de="t", text_en="t", order=i)
        # the owner had moved the card to the front: it is found by its photo, not its place
        WorkshopCard.objects.filter(pk=cards["lab-data"].pk).update(order=0)
        importlib.import_module("content.migrations.0003_hide_data_recovery_card").hide(apps, None)
        active = dict(WorkshopCard.objects.values_list("image__key", "active"))
        self.assertEqual(active, {"lab-solder": True, "lab-ic": True, "lab-water": True, "lab-data": False})
        html = Client().get("/de/").content.decode()
        lab = html.split('id="workshop"')[1].split("</section>")[0]
        self.assertNotIn("Datenrettung", lab)
        self.assertEqual(lab.count('<article class="lcard">'), 3)

    @override_settings(OTP_ENFORCE=False)
    def test_admin_adds_a_card_with_a_new_photo(self):
        u = User.objects.create_user("owner", password="Sehr-sicheres-Passwort-1", is_staff=True)
        u.groups.add(Group.objects.get(name="Owner"))
        c = Client()
        c.force_login(u)
        self.assertContains(c.get("/admin/content/workshopcard/add/"), "Neues Foto hochladen")
        base = {"title_de": "Mikrolöten", "title_en": "Micro-soldering", "text_de": "Unter dem Mikroskop.",
                "text_en": "Under the microscope.", "image": "", "repair": "", "order": "4", "active": "on"}
        r = c.post("/admin/content/workshopcard/add/", base)
        self.assertEqual(r.status_code, 200)  # neither a library photo nor an upload
        self.assertContains(r, "Bitte ein Foto aus der Mediathek wählen oder ein neues Foto hochladen.")
        r = c.post("/admin/content/workshopcard/add/", {**base, "upload": upload("loeten.jpg", (1500, 1000))})
        self.assertEqual(r.status_code, 302)
        card = WorkshopCard.objects.get(title_de="Mikrolöten")
        self.assertEqual(card.image.key, "lab-mikroloten")
        self.assertTrue(card.image.published)
        self.assertEqual(card.image.variants["l"]["w"], 1500)
        html = Client().get("/de/").content.decode()
        self.assertIn("/lab-mikroloten.", html.split('id="workshop"')[1])
        # a second card with the same title gets its own photo key
        r = c.post("/admin/content/workshopcard/add/", {**base, "upload": upload("loeten2.jpg")})
        self.assertEqual(r.status_code, 302)
        self.assertTrue(MediaAsset.objects.filter(key="lab-mikroloten-2").exists())
        # picking an existing library photo still works
        r = c.post("/admin/content/workshopcard/add/", {**base, "title_de": "Aus der Mediathek", "image": str(asset("lab-ic").pk)})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(WorkshopCard.objects.get(title_de="Aus der Mediathek").image.key, "lab-ic")
