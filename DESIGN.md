---
name: TipTop Service 24 admin
description: The shop's Django admin as a work tool at the counter, in the website's colours and Archivo.
colors:
  ink: "#12141C"
  paper: "#FFFFFF"
  fog: "#F1F3F6"
  fog-hover: "#E6E9EE"
  darkened-bg: "#F7F8FA"
  line: "#E3E6EB"
  line-strong: "#C9CED7"
  quiet: "#5A6070"
  body-medium: "#363A46"
  ink-hover: "#2C3140"
  cobalt: "#3048F0"
  cobalt-dark: "#2236C8"
  cobalt-soft: "#EEF1FF"
  lemon: "#FFE14D"
  selected-row: "#FFF7CF"
  status-received: "#4B5563"
  status-diagnosis: "#8A5A00"
  status-parts: "#B45309"
  status-in-repair: "#6B46C1"
  status-ready: "#1B7F4C"
  status-ready-bg: "#E4F5EB"
  status-done: "#5A606E"
  open-dot: "#22A55E"
  closed-dot: "#9AA1AE"
  error: "#B3261E"
  error-dark: "#8E1B14"
  error-bg: "#FDECEA"
  error-border: "#F0B8B3"
  warning-bg: "#FFF6CC"
  whatsapp: "#11733A"
  whatsapp-dark: "#0C5A2D"
typography:
  greeting:
    fontFamily: "Archivo, system-ui, Segoe UI, Roboto, Arial, sans-serif"
    fontSize: "1.75rem"
    fontWeight: 800
    lineHeight: 1.15
    letterSpacing: "-0.015em"
    fontVariation: "'wdth' 112"
  headline:
    fontFamily: "Archivo, system-ui, Segoe UI, Roboto, Arial, sans-serif"
    fontSize: "1.625rem"
    fontWeight: 800
    letterSpacing: "-0.01em"
    fontVariation: "'wdth' 112"
  title:
    fontFamily: "Archivo, system-ui, Segoe UI, Roboto, Arial, sans-serif"
    fontSize: "1.1875rem"
    fontWeight: 800
    letterSpacing: "-0.005em"
    fontVariation: "'wdth' 108"
  body:
    fontFamily: "Archivo, system-ui, Segoe UI, Roboto, Arial, sans-serif"
    fontSize: "0.9375rem"
    fontWeight: 400
    fontFeature: "tnum"
  body-small:
    fontFamily: "Archivo, system-ui, Segoe UI, Roboto, Arial, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 500
  label:
    fontFamily: "Archivo, system-ui, Segoe UI, Roboto, Arial, sans-serif"
    fontSize: "0.8125rem"
    fontWeight: 700
    letterSpacing: "0em"
  meta:
    fontFamily: "Archivo, system-ui, Segoe UI, Roboto, Arial, sans-serif"
    fontSize: "0.75rem"
    fontWeight: 400
rounded:
  badge: "6px"
  control: "8px"
  action: "10px"
  module: "12px"
  column: "16px"
  pill: "12px"
spacing:
  xs: "6px"
  sm: "8px"
  md: "10px"
  lg: "14px"
  xl: "18px"
  section: "26px"
  page-x: "28px"
  page-y: "24px"
components:
  button-primary:
    backgroundColor: "{colors.cobalt}"
    textColor: "{colors.paper}"
    rounded: "{rounded.action}"
    padding: "0 16px"
    height: "46px"
    typography: "{typography.body}"
  button-primary-hover:
    backgroundColor: "{colors.cobalt-dark}"
  button-counter:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    rounded: "{rounded.action}"
    padding: "0 16px"
    height: "46px"
  button-counter-hover:
    backgroundColor: "{colors.fog}"
  button-dark:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.paper}"
    rounded: "{rounded.control}"
    padding: "10px 16px"
  button-dark-hover:
    backgroundColor: "{colors.ink-hover}"
  button-whatsapp:
    backgroundColor: "{colors.whatsapp}"
    textColor: "{colors.paper}"
    rounded: "{rounded.control}"
    padding: "10px 16px"
  button-whatsapp-hover:
    backgroundColor: "{colors.whatsapp-dark}"
  input:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    rounded: "{rounded.control}"
    padding: "8px 10px"
  input-search-counter:
    backgroundColor: "{colors.paper}"
    rounded: "{rounded.action}"
    padding: "0 12px 0 38px"
    height: "46px"
  count-new:
    backgroundColor: "{colors.lemon}"
    textColor: "{colors.ink}"
    rounded: "{rounded.pill}"
    height: "24px"
  count-neutral:
    backgroundColor: "{colors.fog}"
    textColor: "{colors.quiet}"
    rounded: "{rounded.pill}"
    height: "24px"
  header:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.paper}"
    height: "56px"
    padding: "8px 28px"
  menu:
    backgroundColor: "{colors.fog}"
    width: "264px"
  menu-item-current:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.cobalt}"
    rounded: "{rounded.control}"
  board-column:
    backgroundColor: "{colors.fog}"
    rounded: "{rounded.column}"
    padding: "8px"
  board-column-ready:
    backgroundColor: "{colors.status-ready-bg}"
  ticket-card:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    rounded: "{rounded.control}"
    padding: "10px 12px"
  module:
    backgroundColor: "{colors.paper}"
    rounded: "{rounded.module}"
  module-heading:
    backgroundColor: "{colors.fog}"
    textColor: "{colors.ink}"
    padding: "10px 14px"
  request-kind-badge:
    backgroundColor: "{colors.fog}"
    textColor: "{colors.ink}"
    rounded: "{rounded.badge}"
    padding: "2px 8px"
---

# Design System: TipTop Service 24 admin

## Overview

**Creative North Star: "The Shop Counter"**

The admin is the website's world turned into a work tool for one person: Mostafa, at a laptop on the shop counter, between customers. An ink header carrying the gold logo sits over a white work surface; fog marks every second layer (the menu, board columns, table heads, module headings). The start page is a counter, not a report: the devices in the shop sorted by repair status, the requests waiting, and three counter actions. Rare work lives in a grouped menu on the left, with the technical sections folded away.

It stays a Django admin. The theme remaps Django's own colour variables and calms its chrome (no capitals, a 17 px root so text reads at 15 px) rather than replacing its layout, so every screen Django generates, including ones nobody styled by hand, lands in the same world. Density is moderate: generous click targets (46 px counter controls), short labels, tabular numbers.

Colour carries meaning, never decoration. Cobalt says "act here or you are here", lemon says "new", and each repair status owns one fixed colour that follows the order from the board to the list to the order page.

**Key Characteristics:**
- Ink header (56 px) with the gold logo and "Verwaltung"; white surface; fog second layers.
- Archivo everywhere; wide (112 %) and heavy (800) only for page headings and the greeting.
- One fixed colour per repair status, used as a dot plus coloured label.
- Flat surfaces with hairline borders; the only lift is the ticket card and the primary action.
- Light theme only (`color-scheme: light`).
- German UI addressed in "Sie", sentence case, no all-caps, no arrows in buttons.

## Colors

A neutral ink-and-paper work surface with one blue for action, one yellow for news, and a fixed status palette.

### Primary
- **Counter Cobalt** (cobalt): the primary action ("Neuer Reparaturauftrag", sign-in submit, add buttons top right), links, the current menu item, the selected filter, the focus ring and focused field border. Hover and pressed states go to **Deep Cobalt** (cobalt-dark). **Cobalt Mist** (cobalt-soft) tints changed price fields.

### Secondary
- **New Lemon** (lemon): the count badge on things that are new and need attention ("Anfragen 5", "Neue Anfragen 5"). The selected-row tint (selected-row) is its pale relative.

### Tertiary: repair status
One colour per status of a repair order, in the order a repair goes:
- **Slate** (status-received): Angenommen.
- **Ochre** (status-diagnosis): Diagnose läuft.
- **Amber** (status-parts): Wartet auf Ersatzteil.
- **Violet** (status-in-repair): In Reparatur.
- **Workshop Green** (status-ready): Abholbereit. Its column is tinted **Ready Mint** (status-ready-bg) and its count turns solid green when non-zero, because ready devices are what the counter hands back.
- **Spent Grey** (status-done): Abgeholt and closed orders.

### Neutral
- **Shop Ink** (ink): text, the header, dark secondary buttons ("Abholschein drucken", "Statusseite öffnen"). Hover is ink-hover.
- **Paper** (paper): the work surface, cards, fields.
- **Fog** (fog): menu, board columns, module and table headings, toolbar, submit row. Hover on fog is fog-hover.
- **Darkened** (darkened-bg): empty states and action bars.
- **Hairline** (line) and **Strong Line** (line-strong): borders of modules and of controls respectively.
- **Quiet** (quiet) and **Medium** (body-medium): secondary text, table heads, help text, repair lines on cards.

### Functional
- **Error Red** (error, error-dark, error-bg, error-border): delete buttons, the alert strip, late requests ("wartet seit 10 Tagen"), warning figures.
- **WhatsApp Green** (whatsapp, whatsapp-dark): only the button that opens WhatsApp with a status text. It is the channel's colour, darkened for contrast.
- **Open dot** (open-dot) / **Closed dot** (closed-dot): the shop's open status next to the date.

### Named Rules
**The Cobalt Means Act Rule.** Cobalt is used only for the primary action, links, the current item and focus. One cobalt-filled button per view.

**The Lemon Means New Rule.** A lemon fill appears only on a count of new things. A count that is not news uses fog.

**The One Status, One Colour Rule.** Each repair status has exactly one colour, and it is the same on the board column dot, the ticket number on the card, the order list's status label and the order page's status select. Never introduce a status without assigning it a colour token, and never reuse a status colour for anything else.

## Typography

**Display Font:** Archivo (variable, width 62–125 %, self-hosted from the website) with system-ui, Segoe UI, Roboto, Arial, sans-serif
**Body Font:** Archivo, same stack
**Numbers:** tabular figures on the whole admin (`font-variant-numeric: tabular-nums`)

**Character:** One family doing two jobs: wide and heavy for the one heading that names the page, normal width and medium weights for everything you read and click. The root is 17 px (106.25 %), so Django's 14 px text renders at 15 px and its 13 px table text at 14 px.

### Hierarchy
- **Greeting** (800, 1.75rem, line-height 1.15, -0.015em, width 112 %): "Guten Tag, Mostafa" on the start page only.
- **Headline** (800, 1.625rem, -0.01em, width 112 %): the page title of every other admin screen.
- **Title** (800, 1.1875rem, -0.005em, width 108 %): section headings on the start page ("Geräte im Laden", "Neue Anfragen"); the side panel uses 1rem.
- **Body** (400–700, 0.9375rem): field text, buttons (600; primary and counter buttons 700), menu items (500), ticket device names (700).
- **Body small** (500, 0.875rem): header links, breadcrumbs, module headings (700), board column heads (700), request meta.
- **Label** (700, 0.8125rem, no tracking, sentence case): menu group captions, table heads in the list (0.75rem elsewhere), filter headings, figure terms, count badges.
- **Meta** (400, 0.75rem): ticket card meta line; the ticket number uses 700 with +0.02em in the status colour.

### Named Rules
**The No Capitals Rule.** Django's uppercase, letter-spaced captions are switched off everywhere (`text-transform: none; letter-spacing: 0`). Labels are sentence case at 700 weight.

**The One Wide Heading Rule.** Width 112 % and weight 800 belong to the page's own heading (and the greeting). Everything else stays at normal width.

## Layout

Django's frame, retuned: an ink header (min-height 56 px, padding 8 px 28 px), breadcrumbs (10 px 28 px) on a hairline, a fog menu column (264 px, collapsible with a drawn chevron toggle) and the content area (padding 24 px 28 px). The start page's content is a single grid capped at 1480 px with 26 px between blocks.

Start page order: greeting row (greeting, date and open status left; order search, primary action, buyback, requests right, wrapping as needed), then the alert strip if any, then the status board (five equal columns, 10 px gap), then a split of requests (1.7 fr) and the "Zu erledigen" side panel (min 280 px, 1 fr) with 26 px gap, then the figures (four cells in one bordered strip) and two top-ten lists.

Rhythm: 6 / 8 / 10 / 14 / 18 / 26 px; 28 px page gutters on desktop, 16 px at 1024 px and below, 14 px header padding at 767 px and below.

Breakpoints, as shipped:
- **1300 px**: the list filter column narrows from 200 to 180 px.
- **1180 px**: the board goes from five columns to three.
- **1100 px**: requests and side panel stack; figures go to two by two.
- **1024 px**: header and content padding drop to 16 px.
- **767 px** (Django's mobile break; 768 px min-width for the shifted content): Django hides the left menu, so the start page shows "Alle Bereiche" at the bottom; header logo 30 px and "Verwaltung" hidden; name and password link hidden; search and buttons go full width; board one column; request rows wrap.
- **480 px**: figures one per row.

## Elevation & Depth

Flat by default, with tonal layering: paper on fog, separated by hairlines (line, 1 px). Depth is used in four places only, each to say "this is a thing you pick up or press".

### Shadow Vocabulary
- **Ticket card** (`box-shadow: 0px 0px 0px 1px oklch(0 0 0 / 0.06), 0px 1px 2px -1px oklch(0 0 0 / 0.06), 0px 2px 4px 0px oklch(0 0 0 / 0.04)`; hover raises each layer to 0.08 / 0.08 / 0.06): order cards on the board.
- **Primary glow** (`box-shadow: 0 2px 6px rgba(48,72,240,.28)`): the cobalt counter button only.
- **Current item** (`box-shadow: 0 1px 2px rgba(18,20,28,.08)`): the current menu item and "Startseite" when on the start page, lifting paper off fog.
- **Sign-in card** (`box-shadow: 0 12px 40px rgba(18,20,28,.12)`): the login box only.

### Named Rules
**The Lift Means Touch Rule.** Only things you click as objects (ticket cards, the primary action, the current menu item) and the sign-in card cast a shadow. Modules, tables and panels are flat with a hairline.

## Shapes

Softly rounded rectangles, the radius growing with the size of the container: badges 6 px, fields, buttons, menu items and ticket cards 8 px, counter controls, messages and the list toolbar 10 px, modules, lists, the submit row and the filter panel 12 px, board columns 16 px, the sign-in card 16 px. Counts are 24 px tall pills (radius 12 px). Status is a 9–10 px solid dot. Empty states use a dashed strong line. Icons are inline SVG strokes (search, plus, chevron), never glyphs.

## Components

### Buttons
Solid and plain; weight carries hierarchy.
- **Shape:** gently rounded (8 px for form buttons, 10 px and 46 px tall on the start page's counter row).
- **Primary:** cobalt fill, white text, 700, with the primary glow; a plus icon when it creates something. Hover deep cobalt. Pressed moves down 1 px.
- **Counter (secondary):** paper with a strong-line border, ink text, 700; hover fog.
- **Dark:** ink fill, white text (Django's default buttons, "Abholschein drucken", list search submit); hover ink-hover.
- **Plain submit-row buttons:** paper with a strong-line border next to the one cobalt "Sichern" button, inside a fog submit row (radius 12 px).
- **Delete:** error red, hover error-dark.
- **WhatsApp:** WhatsApp green, white text, the only green button.
- **Add (top right of a page):** cobalt with a white drawn plus; other page tools are paper with a strong-line border.
- **Hover / focus:** hover only under `@media (hover:hover)`; focus is a 3 px cobalt outline with 2 px offset; colour transitions 0.15 s ease-out only without reduced motion.

### Counts and badges
- **New count:** lemon pill, ink text, 800 weight, 24 px.
- **Neutral count:** fog pill, quiet text; on a board column head it sits on paper; on the ready column it turns solid status-ready with white text when non-zero.
- **Request kind badge:** 6 px radius, 12 px 700 text on a pale tint per kind (Rückruf blue, Formular mint, Widerruf peach, WhatsApp green, Ankauf yellow, Laufkunde pink).

### Cards / Containers
- **Module:** paper, 1 px hairline, 12 px radius, fog heading (0.875–0.9375rem, 700, padding 10 px 14 px).
- **Side panel:** hairline box, 12 px radius, padding 16 px 18 px, sections divided by hairlines.
- **Empty state:** dashed strong line, darkened background, 12 px radius, the next step written out and the primary action beside it.
- **Alert strip:** error-bg with error-border, 10 px radius, bold first sentence and a link to fix it.

### Inputs / Fields
- **Style:** paper, 1 px strong line, 8 px radius, padding 8 px 10 px, 0.9375rem ink text.
- **Focus:** border turns cobalt plus a 3 px outline in cobalt at 22 % opacity.
- **Order search (start page):** 46 px tall, 10 px radius, search icon inside on the left, width clamp(220px, 22vw, 370px), placeholder "Nummer, Name oder Telefon".
- **Status select (order page):** 2 px border and bold text in the current status colour, updated live when the value changes.
- **Error:** error note in error-bg with error-border, 10 px radius.

### Navigation
- **Header:** ink, 56 px, gold logo 37 px tall with "Verwaltung" after a thin divider; right side "Website ansehen", the user's name (muted), "Passwort ändern", "Abmelden" in white 500; hover lemon text with lemon underline.
- **Grouped menu:** fog column, 264 px. "Startseite" on top, then a menu filter field, then groups in work order: Tägliche Arbeit, Preise und Geräte, Weitere Preiseinstellungen (folded), Laden und Website, Rechtstexte, Einstellungen und Konten, Technik (folded, collects anything unlisted). Group captions are quiet 700 0.8125rem; items 0.9375rem 500 ink; hover fog-hover. "+ Neu" appears only on daily counter jobs (Reparaturaufträge, Ankaufverträge), in cobalt. The current item is paper with cobalt 700 text and the current-item lift. Folded groups open when the current page is inside them or when the menu filter has text.
- **Phones:** below 767 px the start page carries the same groups as "Alle Bereiche" at its bottom.

### Status board (signature)
Five columns in repair order (Angenommen, Diagnose läuft, Wartet auf Ersatzteil, In Reparatur, Abholbereit), each fog with 16 px radius and 8 px padding; head with the status dot, label and count; up to six ticket cards, then "N weitere"; "Keine" in a dashed box when empty. The ready column is tinted ready mint.

### Ticket card (signature)
Paper, 8 px radius, ticket-card shadow, padding 10 px 12 px: order number (0.75rem, 700, status colour), device (0.9375rem, 700), repair (0.8125rem, two lines max), meta "Name · seit 3 Tagen" (0.75rem, quiet). Hover deepens the shadow and turns the device name cobalt.

### Request row
A bordered list (12 px radius) with hairline rows: kind badge (150 px column), name and device (name turns cobalt and underlined on hover), time or "wartet …" in bold error red when late, and the phone as a tel link.

### To-do list and figures
To-dos are links with a neutral count on the right; "Nichts offen." when empty. Figures are one bordered strip of four cells divided by hairlines: quiet term, a 1.25rem bold number (error red when it warns) and a quiet breakdown. Top lists are numbered rows with hairlines and a muted counter.

### Order list
Django's change list with a fog toolbar (10 px radius), search field min 280 px, fog table head in quiet 700 0.8125rem, rows 10 px 8 px with hairlines and a near-white hover, selected rows in selected-row. Columns keep order number and date on one line; the status column shows the dot and label in the status colour; a quiet second line under the device. Bulk actions sit under the table and close it with bottom radii 10 px. The filter panel is a 12 px hairline box, selected filter in cobalt with a cobalt left rule.

### Order form
Django's change form: status, receipt and messages first in an unheaded module; buttons "Abholschein drucken" and "Statusseite öffnen" (dark) and "WhatsApp: Status senden" (WhatsApp green) side by side; the status select in its status colour; then headed modules (Gerät und Reparatur, Kunde) with fog headings and 600-weight labels.

### Sign-in
A centred card 28rem wide (max 100 % minus 32 px), 16 px radius, sign-in shadow, ink header with the logo at 44 px, 1rem fields with 10 px 12 px padding, a full-width cobalt submit, and the password reset link right-aligned.

## Do's and Don'ts

### Do:
- **Do** keep one cobalt-filled action per view; secondary actions are paper with a strong-line border.
- **Do** use the status tokens (status-received to status-done) for every place a repair status appears: dot plus coloured label, or a coloured border on the select.
- **Do** put lemon only behind counts of new things.
- **Do** wrap every hover rule in `@media (hover:hover)`; keep the 3 px cobalt focus outline visible.
- **Do** remap Django's own variables (`--primary`, `--header-bg`, `--button-bg` …) instead of restyling screens one by one, so unstyled Django screens stay in the world.
- **Do** write the UI in German addressed with "Sie", sentence case, plain verbs on buttons ("Neuer Reparaturauftrag", "Abholschein drucken").
- **Do** keep counter controls 46 px tall and headings at width 112 % only for the page's own heading.

### Don't:
- **Don't** add a dark theme; the admin is light only (`color-scheme: light`).
- **Don't** use uppercase or letter-spaced labels, or arrows in buttons.
- **Don't** use lemon as a button fill, a background panel or a decoration.
- **Don't** give a repair status a second colour, or use a status colour for anything that is not that status.
- **Don't** put shadows on modules, tables or panels; depth is for ticket cards, the primary action, the current menu item and the sign-in card.
- **Don't** use green for buttons except the WhatsApp action.
- **Don't** use glyph characters as icons (« », →); draw them as inline SVG or CSS strokes.

<!-- Divergences recorded as shipped (7 Dec 2026):
1. Lemon appears outside "new" counts: header link hover (lemon text and underline), ::selection, and the pale selected-row tint. The contract says "lemon only for new counts".
2. Start page section headings use width 108 % at weight 800; the contract reserves the wide heavy style for page headings. Recorded as the Title role.
3. The older top of admin.css (price grid, price list, inbox WhatsApp chips .tt-wa with #25D366 hover, kind badges) uses hard-coded hex values and fallback variables instead of the theme tokens. Not canonized beyond the kind badges; not repaired.
4. The shop's "open" text next to the date reuses status-ready (--s-ready) for its label colour, against the One Status, One Colour Rule. Recorded, not repaired.
-->
