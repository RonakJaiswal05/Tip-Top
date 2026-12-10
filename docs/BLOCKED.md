# Blocked and open items

Running list kept during the build. "Client" items are the open questions from CLAUDE.md; "Ronak" items are
decisions or access only Ronak can give. Last updated: 6 Dec 2026 (evening, server set up), after the client's lists of 6 Dec (repair
tickets, parts per device, SEO, AdSense, layout, repair order, images) and the workshop film v2.

## Needs the client

| # | What | Why it blocks | Current state on the site |
|---|------|---------------|---------------------------|
| 1 | Handwerksrolle entry and professional title (Meister) | Impressum cannot go live with placeholders | Yellow placeholders in the Impressum; owner, sole trader and VAT ID DE357158413 are filled in (Settings → Inhaber, USt-IdNr.) |
| 2 | Trading name: "TipTop Service 24 Handy Reparatur Berlin" or "Tiptop Handy Reparatur Service" | Footer ©, emails, contract PDF, structured data | "TipTop Service 24 Handy Reparatur Berlin" (Settings → Name des Geschäfts, one field) |
| 3 | Access to the domain's email (info@ forwarding to Gmail) | Contact address | tiptophandyreparatur@gmail.com everywhere (Settings → Kontakt-E-Mail). Emails are still *sent from* an address on the domain, which needs SPF/DKIM (Ronak 3); replies go to Gmail |
| 4 | Price list for all models and repairs (incl. iPhone 17e, 18 Pro/Pro Max, Duo, TMR sticks and the models added on 17 Nov) | Every price is a placeholder except iPhone 13 and 15 | Footer says prices are placeholders. Load with Admin → Preise → Import (CSV/Excel) or type them into Admin → Preise → Preisliste (all models of a device type in one table), then switch off "Preise sind Platzhalter" |
| 5 | Original logo file from the sign maker; authorised partner of any brand? | Logo is the interim redraw/cut-out (`app/templates/site/_logo.html`, one include); trademark note says "not an authorised service partner" | Since 6 Dec 2026 the client's gold logo without stars, cut out of the image Ronak sent (`app/seed/logo/`); a vector file would still be sharper for print |
| 6 | ~~Where the domain is registered, DNS access~~ Registered and managed at Shopify (Shopify DNS, Ronak has access, records seen 6 Dec 2026). Mail (MX) goes to `mx.tiptophandyreparatur.de.cust.b.hostedemail.com` (Shopify's email forwarding). Open: keep the domain at Shopify or transfer it out before the Shopify plan ends (closing the store without a transfer loses the domain) | Go-live | Nothing changed. At go-live: A @ → 179.67.234.95, AAAA @ → 2a02:4780:7e:5afe::1, CNAME www → tiptophandyreparatur.de; MX, SPF, DMARC and the DKIM CNAMEs stay |
| 7 | Google Business Profile access / Places API key | Daily rating update | 15 Nov 2026 snapshot (4.9 / 321); the badge opens the reviews |
| 8 | Analytics and ads: yes or no | Cookie banner categories | Statistics and marketing off, their categories and legal sections hidden |
| 9 | 100 real customer phrases | Acceptance test for the search/describe box (SOW F2) | – |
| 10 | Is "Ruf uns an" under the call buttons fine? | Copy in header, hero, shop card, footer | "Ruf uns an" (text `call_now`, editable in Admin → Texte) |
| 11 | AI provider for the chatbot (and its privacy text) | Chatbot can't be built without it | Not built. Live status via the WhatsApp Business API is dropped (owner, 27 Nov); the inbox has one-tap WhatsApp status buttons instead |
| 13 | The client's own Ankaufvertrag template | The SOW says the counter contract follows it | The admin's purchase contract PDF uses our own draft until the template arrives |
| 14 | Lawyer's review of the new privacy section "Karte von Google Maps (erst nach Klick)" | Part of the legal review before launch | Live on the site as drafted by the chat |
| 15 | Google AdSense: yes or no, and the publisher ID (`ca-pub-…`) | Ads on a repair shop's site can show competitors and slow the page; the privacy policy and cookie policy need an AdSense section first (lawyer) | Panel built (Settings → Google AdSense), switched off. When on, ads load only after "Marketing" consent; `/ads.txt` is generated |
| 16 | Lawyer's review: a privacy section for repair tickets and the status page | New processing: ticket data (device, repair, price, name, phone) and a public page that shows the device and status to anyone with the number | Built, legal texts not changed (needs your OK and the lawyer). The page shows no name or phone, is not indexed, rate-limited, gone 30 days after pickup |
| 17 | ~~Real photos per brand~~ Done 10 Dec 2026 (made by Claude Code, blue-mat daylight style, no text or logos): iPhone set incl. camera glass, front camera, Face ID, speaker, mainboard, water; Samsung set; Google Pixel set and `google-phone`; `tab-`/`lap-`/`con-diagnosis`. Still AI-made: the client's own photos would be better | Client asked for realistic, brand-correct pictures (call 9 Dec) | Each repair shows its own photo or an icon tile, never another repair's photo. Other Android brands (Xiaomi, OnePlus …) show `and-display`/`and-port` and icon tiles for the rest |
| 18 | VAT for invoices: 19 % or Kleinunternehmer (§ 19 UStG)? Ask the tax advisor | Invoices from the order page (call 9 Dec) | 19 % (Settings → Rechnungen); the client should confirm before the first real invoice. Invoices are numbered RE-YYYY-NNNN, never edited, cancelled with a Stornorechnung |
| 19 | A photo of the micro-soldering station (for the workshop section) | "Datenrettung" card removed at the owner's wish (9 Dec); a real microscope photo would make the workshop section stronger | Card hidden (Admin → Werkstatt-Karten, not deleted); the other workshop photos are his own |
| 20 | Accessory products (names, prices, photos) | Zubehör page (call 9 Dec) | Page and admin built (`/de/zubehoer/`, Admin → Zubehör); while empty it says accessories are in the shop, with call and WhatsApp buttons |
| 21 | Label printer for receipts and device stickers | Printing at the counter (call 9 Dec) | Receipt 62 × 100 mm and sticker 62 × 29 mm made for a Brother QL-800 / QL-820NWB with roll DK-22205 (or DK-11209); A6 on a normal printer also works |
| 12 | Legal placeholders: shipping partner, mail-in flat fee, storage period and fee, data protection officer, BFSG exemption | Privacy policy, AGB, accessibility statement | Yellow placeholders; every legal page shows the "have it checked by a lawyer" note |

## Needs Ronak

| # | What | Current state |
|---|------|---------------|
| 1 | "Geschäftskunden" footer link: build a page or redirect? | Link hidden; old URL `/pages/geschaftskunde-werden` redirects to the home page |
| 2 | ~~GoDaddy VPS~~ **Hostinger VPS** bought 6 Dec 2026 (Düsseldorf, Ubuntu 24.04, 179.67.234.95, SSH access given). This server runs the main live site and staging. Still open: Hostinger's contracting entity and any third-country transfers, from its data processing agreement (hPanel; the invoice names the entity) | Privacy policy names Hostinger, data centre Germany, Stand 6 Dec 2026 (approved by Ronak); entity and third-country transfers are yellow placeholders for the lawyer |
| 3 | Brevo account (API key) and sender domain | Emails go to the console in dev; withdrawal confirmation needs a working sender before launch |
| 4 | Google service account JSON and the Sheet ID(s) | Sheets sync off in Settings until set |
| 5 | Sentry (EU region) DSN, uptime monitor | – |
| 6 | Cookie banner with no optional category: keep it or drop it? | Kept: "Alle ablehnen" / "Alle akzeptieren" with the necessary-only text; decisions are logged |
| 7 | Google Maps Platform attribution: "Google" or "Google Maps" next to the rating | "Google" (one word in `templates/site/_gmb_badge.html`) |

## Decisions taken during the build (tell me if any is wrong)

- English pages use English slugs: `/en/legal-notice/`, `/en/privacy/`, `/en/terms/`, `/en/withdrawal/`,
  `/en/withdraw-contract/`, `/en/cookies/`, `/en/accessibility/`, `/en/request/`, `/en/repair/<model>/`.
- `tt-lang` is a cookie so "/" can send returning visitors to their language; the cookie table says so.
- Model URLs use `-plus` for "+" (`/de/reparatur/samsung-galaxy-s26-plus/`), the same rule as the prototype since 17 Nov.
- One shop since 17 Nov: the Spandau shop is switched off in the database, not deleted (older requests point to it).
  Request form: "Im Laden vorbeibringen" or "Einschicken"; old values (Spandau, pickup) stay readable on old requests.
- Business facts (trading name, owner, VAT ID, email, WhatsApp number, hero film) live in Settings, so the footer,
  emails, contract PDF and structured data change in one place.
- Repairs a device can't have (no fan, soldered SSD, AA batteries, no charging port) are a per-model field
  ("Nicht möglich") seeded from the prototype; the calculator, model pages, starting prices and the price list follow it.
- Repair photos per device type come from the media library by key (`rep-*` iPhone, `and-*` other phones, `tab-*`,
  `lap-*`, `con-*`); replacing a photo in Admin → Mediathek under the same key changes it everywhere.
- Buyback photos: re-encoded on the server (no EXIF/GPS), stored in `PRIVATE_ROOT` (not under `/media/`, never served
  by Nginx), shown only to staff in the request, deleted after 30 days unless a purchase contract is linked. They are
  **not** in the nightly backup, so a backup never keeps them longer than the 30 days the privacy policy promises.
- Two prototype layout issues fixed in `app/static/site/css/port-additions.css` (also listed for the chat in
  CLAUDE.md): at 320–380 px the German shop card clipped the rating and hours lines, and the footer hours overflowed
  their column.
- The prototype overwrote the text key `closed` with "geschlossen" (hours list), which breaks the live status
  ("Geschlossen, öffnet morgen um 10 Uhr"). The site keeps `closed` for the status and uses `closed_day` for the list.
- Legal texts: taken from the prototype of 26 Nov (Stand 26. November 2026), with statistics/Matomo and marketing
  removed as before. The seed adds a new version only on top of a version it wrote itself; anything edited or
  approved in the admin stays.
- Shopify redirects: products for models now in the catalogue (e.g. Huawei P30 lite) go to the model page.
- Client lists of 6 Dec 2026:
  - Repair order on every device: display, battery, charging port, then "Fehlerdiagnose" (now in every model's list,
    also where the prototype had none), then the rest. A device without one of the first three moves the diagnosis
    up (Xbox controller: no battery). The calculator's big cards follow the same order.
  - Premium/Original per device: two switches on the device ("Premium-Teil angeboten", "Original-Teil angeboten");
    a repair with one part left shows one price, labelled with that part.
  - Repair tickets: numbers like `TT-K7M-4QP` (24 letters and digits that cannot be mixed up: no 0/O, 1/I/L, 2/Z, 5/S, 8/B), created from a request or by hand, printable A6
    receipt with a QR code, status history, WhatsApp message with the status link. The public page `/de/status/`
    shows device, repair, agreed price, steps with dates and an optional note, never a name or phone number;
    30 lookups per hour per IP, noindex, no referrer, hidden 30 days after pickup.
  - Home order: hero, brand cabinet ("Modell auswählen"), repairs, sell your device, before/after, workshop, shop,
    FAQ. The four device tiles under the search bar are gone. Brand chips in the calculator wrap into rows on
    computers (no Shift+scroll needed); phones still swipe.
  - Header: "Reparaturstatus" in the menu, footer and header; in the header from 1024 px (links slightly tighter
    between 901 and 1279 px; the prototype's five links were already ~50 px too wide at 901 px).
  - Images: four sizes per photo (400, 760, 1100, 1600 px) in AVIF, WebP and JPEG; small cards and 3× phones no
    longer load the 1600 px file, and the calculator's side photo is not downloaded on phones (where it's hidden).
    `manage.py make_variants` creates missing sizes and runs on every deploy.
  - Model pages: the device photo was 577×721 px on a 1280×800 screen (taller than the screen) and the same generic
    photo for every phone. Now at most 440 px wide and never taller than the first screen on computers, and chosen
    per model, then per brand and device type, then the general one. A photo uploaded in the device's "Foto" field
    goes into the media library under the model's URL name, so it gets the four sizes (before, it was sent at full
    size).
  - SEO settings: home title and description (DE/EN), Search Console verification tag (home page only), share image.
- Workshop film v2 (3 Dec): the chat's `hero-film.jpg` is 720×1280 (the phone film's first frame); the seed crops it
  to 4:5 so it matches the desktop film's first frame.

## Not done yet

- **Live since 6 Dec 2026** at https://tiptophandyreparatur.de (Hostinger, certificates, old Shopify URLs redirect), staging at https://staging.tiptophandyreparatur.de/. Still to do: the Gmail app password (client; until then no email leaves the site: withdrawal confirmations retry for about 16 hours, staff alerts for about an hour, everything stays in the admin), staff accounts on production, restore test of the backups, backup copy off the server (`BACKUP_TARGET` in `/etc/tiptop/backup.env`), Search Console and the sitemap, uptime monitoring.
- AI chatbot: waits for the provider decision (client 11).
- The two training sessions (SOW deliverable). A short German admin guide is in `docs/Admin-Kurzanleitung.md`.
- Buyback guide prices (F9) work, but no ranges are entered yet (Admin → Ankaufpreise).
- The remaining SOW screen sizes, five browsers, real phones with VoiceOver/NVDA, voice input on HTTPS, Lighthouse
  on the live server, the 100 customer phrases (docs/TESTING.md).
