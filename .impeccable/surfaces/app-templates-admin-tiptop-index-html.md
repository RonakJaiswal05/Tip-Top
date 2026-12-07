---
version: 1
slug: "app-templates-admin-tiptop-index-html"
primary_target: "app/templates/admin/tiptop_index.html"
related_targets: ["app/templates/admin/base_site.html","app/static/admin/tiptop/theme.css"]
---

Mode: Operate. Surface: the TipTop admin (Django admin), start page plus the shared chrome of every admin screen.

## Direction contract

THESIS: The start page is the shop counter, not a report. It shows the devices in the shop by status, the requests waiting, and the counter actions. It refuses Django's default: an alphabetical list of every database table under a wall of metric cards and red banners.

OWN-WORLD: The site's world turned into a work tool. Ink header with the gold logo, white work surface, fog for second layers (menu, board columns, table heads). Cobalt only for the primary action, links and the current item; lemon only for "new" counts. Archivo everywhere, wide and heavy (112 %, 800) for page headings only. One fixed colour per repair status, the same on the board, the order list and the order page.

STORY: Mostafa opens the admin between customers. He sees what is in the shop and what is ready for pickup. He finds an order by number, name or phone, and starts a repair order or a buyback in one click. He answers new website requests. Rare work (prices, devices, texts, legal, settings) sits in a grouped menu below; technical sections are folded away.

FIRST VIEWPORT: At 1366×768 the ink header is 56 px: logo left; "Website ansehen", his name and "Abmelden" right. Left: "Guten Tag, Mostafa", the date and the shop's open status. Right: order search, then "Neuer Reparaturauftrag" (cobalt, primary), "Ankauf an der Theke" and "Anfragen" with the new count. Below that, the "Geräte im Laden" board: five status columns across the full width, holding order cards. Requests and to-dos follow.

FORM: Counter board (status columns) plus a grouped menu. seed: none (pinned) Pinned by the user's answers: users "Mostafa (owner)", device "Laptop/PC at counter", daily jobs "Repair orders, Customer requests, Buyback (Ankauf)"; brand tokens (ink, paper, fog, cobalt, lemon, Archivo) and "must stay a Django admin" with per-role permissions from the request. No variant round: the user asked to continue without further questions.

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
