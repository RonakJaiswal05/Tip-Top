"""Legal pages from the prototype (prototype/src/legal_de.js and legal_en.js, as built into index.html).

Changes made for the live site, all following the build instructions and kept to the minimum:
* internal links point to the real pages (/de/datenschutz/ instead of #datenschutz),
* statistics (Matomo) and marketing (Google Ads, Meta Pixel) are not used, so their sections, cookie tables and the
  sentences announcing them are removed (privacy policy and cookie policy),
* the cookie table lists what the live site stores (tt-lang is a cookie; prototype-only entries removed),
* confirmed facts that changed later and that Ronak approved (LIVE_FACTS: hosting at Hostinger in Germany, 6 Dec 2026).
Nothing else is reworded. Yellow <mark class="fill"> placeholders stay for the client to fill; every page shows the
"template, have it checked by a lawyer" note until a version is marked as lawyer-approved in the admin.
"""
import re

from django.db import transaction

from catalog.seed import load
from core.routes import LEGAL_KEYS, page_url

from .cookies import COOKIES
from .models import LegalPage, LegalPageVersion

STAND = {"de": "26. November 2026", "en": "26 November 2026"}  # fallback; the prototype's LEGAL_UPD wins

DROP_SECTIONS = {
    "de": {"datenschutz": {"Statistik mit Matomo (nur mit Einwilligung)", "Marketing (nur mit Einwilligung)"},
           "cookies": {"Statistik", "Marketing"}},
    "en": {"datenschutz": {"Statistics with Matomo (consent only)", "Marketing (consent only)"},
           "cookies": {"Statistics", "Marketing"}},
}
REPLACE = {
    "de": [
        ("<li>Statistik- und Marketing-Dienste laden nur, wenn du ihnen in den Cookie-Einstellungen zustimmst.</li>",
         "<li>Wir setzen keine Statistik- oder Marketing-Dienste ein.</li>"),
        (" Statistik und Marketing setzen wir nur mit deiner Einwilligung ein (§ 25 Abs. 1 TDDDG, Art. 6 Abs. 1 lit. a DSGVO).", ""),
    ],
    "en": [
        ("<li>Statistics and marketing services only load if you agree to them in the cookie settings.</li>",
         "<li>We don't use any statistics or marketing services.</li>"),
        (" We only use statistics and marketing with your consent (§ 25(1) TDDDG, Art. 6(1)(a) GDPR).", ""),
    ],
}

# Confirmed facts that changed after the prototype's texts (approved by Ronak). Each entry replaces one exact passage;
# placeholders for what isn't known yet stay yellow. The page's "Stand" moves to LIVE_UPD when a fact applies.
LIVE_FACTS = {
    "datenschutz": {
        # 6 Dec 2026: the server is a Hostinger VPS in Germany, not GoDaddy. Hostinger's contracting entity comes from
        # its data processing agreement; the GoDaddy-specific USA/Data Privacy Framework sentence no longer applies.
        "de": [(
            '<p>Die Website läuft auf einem virtuellen Server, den wir bei GoDaddy gemietet haben (<mark class="fill">'
            'Vertragspartner und Anschrift laut Auftragsverarbeitungsvertrag</mark>). Das Rechenzentrum steht in '
            '<mark class="fill">Land</mark>. Mit GoDaddy besteht ein Vertrag zur Auftragsverarbeitung nach Art. 28 '
            'DSGVO. Eine Übermittlung an GoDaddy in den USA ist nicht ausgeschlossen; GoDaddy ist nach dem EU-US Data '
            'Privacy Framework zertifiziert, für das ein Angemessenheitsbeschluss der EU-Kommission besteht (Art. 45 '
            'DSGVO).</p>',
            '<p>Die Website läuft auf einem virtuellen Server, den wir bei Hostinger gemietet haben (<mark class="fill">'
            'Vertragspartner und Anschrift laut Auftragsverarbeitungsvertrag</mark>). Das Rechenzentrum steht in '
            'Deutschland. Mit Hostinger besteht ein Vertrag zur Auftragsverarbeitung nach Art. 28 DSGVO. '
            '<mark class="fill">Übermittlung in Drittländer: laut Auftragsverarbeitungsvertrag und Liste der '
            'Unterauftragsverarbeiter von Hostinger ergänzen</mark></p>',
        )],
        "en": [(
            '<p>The website runs on a virtual server we rent from GoDaddy (<mark class="fill">contracting entity and '
            'address from the data processing agreement</mark>). The data centre is in <mark class="fill">country'
            '</mark>. We have a data processing agreement with GoDaddy under Art. 28 GDPR. A transfer to GoDaddy in '
            'the USA cannot be ruled out; GoDaddy is certified under the EU-US Data Privacy Framework, which is covered '
            'by an adequacy decision of the European Commission (Art. 45 GDPR).</p>',
            '<p>The website runs on a virtual server we rent from Hostinger (<mark class="fill">contracting entity and '
            'address from the data processing agreement</mark>). The data centre is in Germany. We have a data '
            'processing agreement with Hostinger under Art. 28 GDPR. <mark class="fill">Transfers to third countries: '
            "add from Hostinger's data processing agreement and list of sub-processors</mark></p>",
        )],
    },
}
LIVE_UPD = {"datenschutz": {"de": "6. Dezember 2026", "en": "6 December 2026"}}
LIVE_NOTE = {"datenschutz": "Hosting: Hostinger statt GoDaddy, Rechenzentrum Deutschland"}

_MONTHS = {m: i for i, m in enumerate(
    ["januar", "februar", "märz", "april", "mai", "juni", "juli", "august", "september", "oktober", "november", "dezember"], 1)}
_MONTHS.update({m: i for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"], 1)})


def _when(stand: str) -> tuple:
    """'26. November 2026' / '26 November 2026' -> (2026, 11, 26); unknown formats sort first."""
    m = re.match(r"\s*(\d{1,2})\.?\s+(\S+)\s+(\d{4})", stand or "")
    if not m or m.group(2).lower() not in _MONTHS:
        return (0, 0, 0)
    return (int(m.group(3)), _MONTHS[m.group(2).lower()], int(m.group(1)))


def _cookie_table(lang: str) -> str:
    h = ["Name", "Anbieter", "Zweck", "Dauer"] if lang == "de" else ["Name", "Provider", "Purpose", "Duration"]
    rows = "".join(f"<tr><td><code>{r[0]}</code></td><td>{r[1]}</td><td>{r[2]}</td><td>{r[3]}</td></tr>" for r in COOKIES[lang]["necessary"])
    head = "".join(f'<th scope="col">{x}</th>' for x in h)
    return f'<div class="lg-tw"><table class="lg-tbl"><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>'


def build(lang: str, key: str, d: dict) -> tuple[dict, bool, bool]:
    """Returns the page data, whether statistics/marketing parts were removed, and whether a LIVE_FACTS entry applied."""
    src = (d["LEGAL_DE"] if lang == "de" else d["LEGAL_EN"])[key]
    parts, changed, facts = [], False, False
    for s in src["sec"]:
        title = s[0]
        if title.startswith("@"):
            parts.append(f'<p class="lg-part">{title[1:]}</p>')
            continue
        if title in DROP_SECTIONS[lang].get(key, set()):
            changed = True
            continue
        body = s[1]
        if key == "cookies" and re.search(r'<table class="lg-tbl">', body) and title in ("Notwendig", "Necessary"):
            body = re.sub(r'<div class="lg-tw">.*?</div>', _cookie_table(lang), body, flags=re.S)
            changed = True
        parts.append(f"<h2>{title}</h2>{body}")
    html = "".join(parts)
    for old, new in REPLACE[lang]:
        if old in html:
            html = html.replace(old, new)
            changed = True
    for old, new in LIVE_FACTS.get(key, {}).get(lang, []):
        if old in html:
            html = html.replace(old, new)
            facts = True
    # internal links: #datenschutz -> /de/datenschutz/
    for k in LEGAL_KEYS + ["withdraw"]:
        anchor = "vertrag-widerrufen" if k == "withdraw" else k
        html = html.replace(f'href="#{anchor}"', f'href="{page_url(k, lang)}"')
    html = html.replace('href="#top"', f'href="{page_url("home", lang)}"').replace('href="#anfrage"', f'href="{page_url("request", lang)}"')
    return {"title": src["h"], "nav_title": src["nav"], "intro": src.get("intro", ""), "body_html": html}, changed, facts


SEED_NOTE = "Aus dem Prototyp übernommen"


@transaction.atomic
def seed_legal(force: bool = False) -> int:
    """Create a published version per page and language. When the prototype's text has changed since (new client
    facts), a new version is added, but only on top of a version this seed wrote: a version edited or approved in
    the admin is never replaced (use --force to add one anyway)."""
    d = load()
    upd = d.get("LEGAL_UPD") or STAND
    n = 0
    for i, key in enumerate(LEGAL_KEYS):
        page, _ = LegalPage.objects.get_or_create(key=key, defaults={"order": i})
        for lang in ("de", "en"):
            data, changed, facts = build(lang, key, d)
            last = page.versions.filter(language=lang).order_by("-version").first()
            if last and not force:
                if last.body_html == data["body_html"] and last.title == data["title"]:
                    continue
                if not last.change_note.startswith(SEED_NOTE) or last.lawyer_approved:
                    continue
            stand = upd[lang]
            if facts and _when(LIVE_UPD[key][lang]) > _when(stand):
                stand = LIVE_UPD[key][lang]
            LegalPageVersion.objects.create(
                page=page, language=lang, status=LegalPageVersion.Status.PUBLISHED, stand=stand,
                change_note=f"{SEED_NOTE} (Stand {stand})"
                + ("; Statistik und Marketing entfernt, Cookie-Tabelle an das Live-System angepasst" if changed else "")
                + (f"; {LIVE_NOTE[key]}" if facts else ""),
                **data,
            )
            n += 1
    return n
