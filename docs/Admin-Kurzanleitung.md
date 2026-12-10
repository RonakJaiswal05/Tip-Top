# TipTop Admin: Kurzanleitung

Für Mostafa Khodr und das Team. Stand: 10. Dezember 2026. Der Admin ist unter `/admin/` der Website erreichbar
(https://tiptophandyreparatur.de/admin/).

## Anmelden

- Benutzername und Passwort eingeben, fertig. (Die Bestätigung mit einem Code aus einer Authenticator-App ist seit
  dem 6. Dezember 2026 ausgeschaltet. Sie lässt sich wieder einschalten, wenn Sie mehr Schutz möchten.) Wählen Sie
  deshalb ein langes Passwort, das Sie nirgends sonst benutzen.
- **Passwort vergessen?** Auf der Anmeldeseite „Passwort vergessen?“ anklicken und die
  E-Mail-Adresse Ihres Kontos eingeben. Sie bekommen einen Link, mit dem Sie ein neues Passwort setzen. Pro Stunde
  gehen höchstens fünf solcher E-Mails raus.
- Passwort ändern: oben rechts „Passwort ändern“.

## Die Startseite

Nach dem Anmelden sehen Sie die Theke auf einen Blick:

- **Oben:** Auftrag suchen (Auftragsnummer wie auf dem Abholschein, Name oder Telefonnummer), **Neuer
  Reparaturauftrag**, **Ankauf an der Theke** und **Anfragen** (die gelbe Zahl sind die neuen Anfragen).
- **Geräte im Laden:** alle offenen Reparaturaufträge in fünf Spalten, von links nach rechts so, wie eine Reparatur
  läuft: Angenommen, Diagnose läuft, Wartet auf Ersatzteil, In Reparatur, Abholbereit (grün). Ein Klick auf eine
  Karte öffnet den Auftrag.
- **Neue Anfragen** von der Website, mit Telefonnummer zum Anrufen; rot ist, was schon über 2 Stunden wartet.
- **Zu erledigen** und **Laden** (offen oder geschlossen, Google-Bewertung, Feiertage), darunter der **Überblick**
  mit den Zahlen des Tages und des Monats.
- **Das Menü links** ist nach Ihrer Arbeit sortiert: Tägliche Arbeit, Preise und Geräte, Laden und Website,
  Rechtstexte, Einstellungen und Konten. Selten gebrauchte Preisseiten (Preise einzeln, Grundpreise,
  Reparaturlisten, Kategorien, Markenschrank, Geplante Preisänderungen) liegen eingeklappt unter **Weitere
  Preiseinstellungen**, Technisches (Anmeldeprotokolle, Gruppen, Änderungsprotokoll) unter **Technik**. Ein Klick auf
  die Überschrift klappt sie auf. Auf dem Handy steht das Menü unten auf der Startseite.

## Anfragen bearbeiten

**Tägliche Arbeit → Anfragen** zeigt alles, was über die Website reinkommt: Rückrufe, Reparaturanfragen,
Ankauf mit Fotos und Widerrufe. Neue Anfragen stehen oben.

- **Status setzen:** Anfrage öffnen, Status wählen (Neu, Kontaktiert, Gebucht, In Reparatur, Abholbereit,
  Abgeholt, Verloren mit Grund), speichern. Mehrere auf einmal: anhaken, oben eine Aktion wählen.
- **Kunden per WhatsApp informieren:** In der Liste stehen bei jeder Anfrage mit Telefonnummer zwei grüne Knöpfe,
  „In Bearbeitung“ und „Abholbereit“. Ein Klick öffnet WhatsApp mit dem fertigen Text in der Sprache des Kunden
  („Dein Gerät ist in Bearbeitung.“ / „Dein Gerät ist fertig und kann abgeholt werden.“). Sie müssen nur noch auf
  Senden tippen. Die Texte ändern Sie unter **Laden und Website → Seitentexte** (`wa_status_progress`, `wa_status_ready`).
- **Ankauf mit Fotos:** Die Fotos sehen Sie in der Anfrage. Sie werden nach 30 Tagen automatisch gelöscht, wenn
  kein Ankaufvertrag dazu angelegt wird.

## Reparaturaufträge und Reparaturstatus

Wenn ein Kunde sein Gerät abgibt, legen Sie einen **Reparaturauftrag** an. Der Kunde bekommt eine **sechsstellige
Auftragsnummer** (z. B. `482913`) und kann den Stand jederzeit auf der Website unter **Reparaturstatus** nachsehen
(Link im Menü und im Footer, Adresse `/de/status/`). Alte Nummern mit Buchstaben (`TT-K7M-4QP`) funktionieren weiter.

- **Anlegen:** auf der Startseite **Neuer Reparaturauftrag**, oder bei einer Anfrage den Knopf
  „Reparaturauftrag anlegen“ (dann sind Gerät, Reparatur, Name und Telefon schon ausgefüllt). Preis eintragen, wenn
  er vereinbart ist. Für eine Rechnung über 250 € auch die **Adresse** des Kunden.
- **Speichern:** „Speichern“ (zurück zur Liste) oder „Speichern und hier bleiben“ (der Auftrag bleibt offen, z. B. um
  gleich den Abholschein zu drucken).
- **Abholschein und Gerät-Aufkleber drucken:** im Auftrag unter „Für den Kunden“. Der Abholschein (Auftragsnummer,
  Gerät, Reparatur, Preis, QR-Code zur Statusseite) ist für einen Etikettendrucker mit 62-mm-Rolle gemacht
  (62 × 100 mm), der Aufkleber für das Gerät ist 62 × 29 mm mit derselben Nummer. Empfohlen: **Brother QL-800** (USB)
  oder **QL-820NWB** (WLAN) mit der Endlosrolle **DK-22205** (62 mm); für fertige Aufkleber passt auch **DK-11209**.
  Im Druckfenster „Ränder: Keine“ wählen. Ohne Etikettendrucker: auf der Druckseite „Normaler Drucker (A6)“.
- **Status ändern:** Auftrag öffnen, Status wählen (Angenommen, Diagnose läuft, Wartet auf Ersatzteil, In Reparatur,
  Abholbereit, Abgeholt, Ohne Reparatur abgeschlossen), speichern. Mehrere auf einmal: in der Liste anhaken, unter
  der Liste eine Aktion wählen. Jede Änderung steht mit Uhrzeit im **Statusverlauf** und auf der Statusseite.
- **Finden:** Auftragsnummer, Name oder Telefonnummer oben auf der Startseite oder über der Liste ins Suchfeld
  eingeben. Über der Liste stehen Knöpfe je Status mit der Anzahl (z. B. „Abholbereit 3“): ein Klick zeigt nur diese.
- **Kunden informieren:** „Senden“ in der Spalte WhatsApp der Liste oder im Auftrag der grüne Knopf
  „WhatsApp: Status senden“ öffnet WhatsApp mit Auftragsnummer, aktuellem Status und dem Link zur Statusseite. Hat der
  Kunde eine E-Mail-Adresse angegeben, öffnet „E-Mail: Status senden“ Ihr E-Mail-Programm mit demselben Text. Sie
  tippen nur noch auf Senden.
- **Interne Notizen:** so viele, wie Sie möchten (z. B. „Display bestellt“, „Kunde zahlt bar“). Jede Notiz zeigt, wer
  sie geschrieben hat und wann. Der Kunde sieht sie nie. Löschen darf nur der Inhaber.
- **„Nachricht an den Kunden“** erscheint auf der Statusseite (z. B. „Ersatzteil kommt am Dienstag“). Name,
  Telefonnummer und Notizen sieht der Kunde nie.
- 30 Tage nach „Abgeholt“ ist der Auftrag auf der Website nicht mehr abrufbar; im Admin bleibt er.
- Die Startseite zeigt jedes Gerät im Laden mit seinem Status (siehe „Die Startseite“).

### Online angemeldet (Kunde kommt ohne Termin)

Im Preisrechner auf der Website kann sich ein Kunde mit **„Ohne Termin vorbeikommen“** anmelden: Name, Telefon,
wann er kommt (jetzt gleich oder eine halbe Stunde zur Auswahl, bis drei Tage im Voraus) und auf Wunsch E-Mail und
eine Nachricht. Er bekommt sofort seine Auftragsnummer.

- Im Admin steht der Auftrag mit dem Status **„Online angemeldet“** (blau) oben auf der Startseite, mit Uhrzeit,
  Gerät, Reparatur und Preis aus dem Rechner.
- Kommt der Kunde: Auftrag öffnen (oder auf der Startseite) **„Kunde ist da: Gerät annehmen“**. Der Status wird
  „Angenommen“, die Uhrzeit steht im Verlauf, und Sie drucken Abholschein und Aufkleber wie sonst.
- Kommt niemand, wird die Anmeldung nach 48 Stunden automatisch gelöscht.

### Rechnungen

- **Rechnung erstellen:** im Auftrag unter „Rechnung“ **„Rechnung erstellen (PDF)“**. Positionen und Beträge sind aus
  dem Auftrag vorausgefüllt (Bruttopreise, so wie der Kunde zahlt), Zahlungsart wählen, erstellen. Die Rechnung
  bekommt eine fortlaufende Nummer (`RE-2026-0001`, `RE-2026-0002` …) und lässt sich als PDF öffnen und drucken.
- Über 250 € braucht die Rechnung die Adresse des Kunden; ohne Adresse sagt das Formular Bescheid.
- **Eine Rechnung wird nie geändert oder gelöscht.** Ist eine falsch: **Tägliche Arbeit → Rechnungen**, die Rechnung
  anhaken, Aktion **„Stornieren“**. Das erzeugt eine Stornorechnung mit eigener Nummer und negativem Betrag (nur
  Inhaber und Manager). Danach eine neue, richtige Rechnung erstellen.
- **Mehrwertsteuer:** unter **Einstellungen und Konten → Einstellungen → Rechnungen**: MwSt.-Satz (19 %) oder
  „Kleinunternehmer (§ 19 UStG)“ (dann ohne Mehrwertsteuer), dazu ein Hinweis unter jeder Rechnung (z. B.
  Bankverbindung). **Bitte mit Ihrem Steuerberater abstimmen, bevor Sie die erste echte Rechnung schreiben.**

## Preise

### So ändern Sie Preise (Kurzfassung)

1. **Preise und Geräte → Preisliste** öffnen.
2. Oben die Geräteart wählen: Smartphone, Tablet, Laptop oder Konsole. Mit dem Suchfeld finden Sie ein Modell
   schnell (z. B. „iPhone 13“).
3. In der Zeile des Modells den Preis in die Spalte der Reparatur schreiben, z. B. `149` oder `149,90`. Das Feld wird
   blau.
4. Unten **„Geänderte Preise speichern“**. Fertig: Website, Preisrechner und Modellseite zeigen sofort den neuen Preis.

- **Display:** zwei Spalten, **Premium** (gutes Nachbau-Display) und **Original**. Der Rechner zeigt dafür zwei
  Karten mit festem Preis, z. B. „Display Reparatur Premium 149 €“ und „Display Reparatur Original 219 €“. Gibt es
  für ein Gerät kein Original, unter **Geräte** „Original-Teil angeboten“ ausschalten (siehe unten).
- **„ab“-Preise:** nur die **Mainboard-Reparatur** steht als „ab …“ da, weil der Preis erst nach der Diagnose feststeht.
  Alle anderen Preise sind Festpreise. Auf der Startseite steht bei den Reparaturen „ab“, weil dort der günstigste
  Preis über alle Modelle gezeigt wird.
- **Leeres Feld** = „Preis auf Anfrage“, **„–“** = gibt es bei diesem Gerät nicht. Mit „Alle Reparaturen“ sehen Sie
  jede Spalte.
- **Viele Preise auf einmal:** **Preisliste → Export** (Excel) herunterladen, in Excel ändern, unter
  **Preisliste → Import (CSV oder Excel)** wieder hochladen. Sie sehen vorher eine Vorschau und bestätigen erst dann.
- **Viele Preise um X % oder X € ändern** (z. B. alle Akku-Preise von Samsung um 10 %): **Preisliste → Gesammelt
  ändern**. Auf Wunsch mit Datum „Gültig ab“, dann ändert die Website die Preise an dem Tag selbst.
- **Ein Gerät einzeln:** **Preisliste → Einzelnes Modell bearbeiten**, Gerät links wählen.
- Jede Änderung steht in der Historie und lässt sich zurücknehmen. Wenn die echten Preise drin sind: unter
  **Einstellungen und Konten → Einstellungen** „Preise sind Platzhalter“ ausschalten.

## Geräte

**Preise und Geräte → Geräte**

- **Neues Gerät:** „Gerät hinzufügen“, Kategorie, Marke, Modellname und Preisstufe wählen. Darunter:
  - **Schalter** Face ID, Touch ID und Kopfhörerbuchse: was das Gerät hat. Reparaturen wie „Face ID Reparatur“
    erscheinen nur bei Geräten mit dem passenden Schalter.
  - **Reparaturen:** Haken setzen bei allem, was Sie für dieses Gerät anbieten. Leer lassen = alle Reparaturen,
    die es für diese Geräteart gibt. Ein Haken bei einer Reparatur einer anderen Geräteart fügt sie nur für dieses
    Gerät hinzu.
  - Beim Speichern werden Startpreise aus der Preisstufe berechnet; danach in der Preisliste anpassen. Das Gerät
    hat sofort eine eigene Seite auf der Website.
- **Premium und Original je Gerät:** Schalter „Premium-Teil angeboten“ und „Original-Teil angeboten“. Wenn es für
  ein Gerät zum Beispiel kein Originaldisplay gibt, „Original-Teil angeboten“ ausschalten: Rechner und Modellseite
  zeigen dann nur den Premium-Preis. Mindestens eins muss an bleiben. In der Preisliste sind ausgeschaltete Preise
  durchgestrichen.
- **Reihenfolge der Reparaturen:** Display, Akku und Ladebuchse stehen bei jedem Gerät oben, danach die
  Fehlerdiagnose, dann der Rest. Die Fehlerdiagnose ist bei jedem Gerät dabei.
- **Gerät ausblenden:** „Aktiv“ ausschalten (Historie bleibt). **Gerät löschen:** Gerät öffnen, unten „Löschen“
  (nur Inhaber). Dabei werden seine Preise mit gelöscht.

## Reparaturarten

**Preise und Geräte → Reparaturarten**

- **Neue Reparatur oder Kombination** (z. B. „Display + Backcover“ zu einem Paketpreis): „Reparaturart
  hinzufügen“, Name Deutsch und Englisch (z. B. „Display + Backcover Reparatur“ / „Screen + back cover repair“),
  Symbol, dann unten:
  - **Für welche Geräte?** eine Zeile je Geräteart (bei Konsolen je Konsolentyp). Unter „Bedingung“ können Sie
    sie auf Geräte mit Face ID, Touch ID oder Kopfhörerbuchse beschränken.
  - **Grundpreise:** ein Preis je Geräteart. Daraus berechnet die Website beim Speichern Startpreise für alle
    passenden Geräte.
- **Premium und Original:** Haken = zwei Preise (Premium-Teil und Original-Teil). Ausschalten macht den
  Premium-Preis zum einzigen Preis; Einschalten übernimmt den bisherigen Preis für beide Teile.
  Danach in der **Preisliste** die Preise je Modell eintragen. Die Kombination erscheint im Rechner als eigene Karte;
  der Kunde kann weiterhin auch beide Reparaturen einzeln wählen.
- **Reparatur nur bei einer Geräteart entfernen** (z. B. bei Tablets): Reparaturart öffnen, die Zeile dieser
  Geräteart unter „Für welche Geräte?“ löschen.
- **Ganz löschen** (z. B. „Fehlerdiagnose“): Reparaturart öffnen, „Löschen“. Ihre Preise werden mit gelöscht.
  Ohne Fehlerdiagnose verschwindet auch der Knopf „Nicht sicher?“ im Preisrechner.

## Fotos und Film

- **Fotos:** **Laden und Website → Mediathek**. Ein Foto ersetzen: Eintrag öffnen (z. B. `shop-moabit`, `rep-display`,
  `before`), neues Bild hochladen, speichern. Die Website erzeugt vier Größen selbst (400 bis 1600 Pixel breit, als
  AVIF, WebP und JPEG), jedes Handy lädt nur die Größe, die es braucht. Bitte bei echten Fotos „KI-generiert“
  ausschalten.
- **Reparaturfotos:** jede Reparatur zeigt ihr eigenes Foto (Kameraglas, Frontkamera, Face ID, Lautsprecher, Mainboard
  usw.), nie das Foto einer anderen Reparatur. iPhones zeigen die `rep-…`-Fotos, Samsung die `samsung-…`-Fotos,
  Google Pixel die `google-…`-Fotos, alle anderen Handys die `and-…`-Fotos (wo es keins gibt, ein Symbol in der
  Gerätefarbe). Tablets, Laptops und Konsolen haben `tab-…`, `lap-…`, `con-…`. Eine weitere Marke bekommt eigene
  Fotos, indem Sie ein Bild mit dem Schlüssel `<marke>-<reparatur>` hochladen, z. B. `xiaomi-display` oder
  `xiaomi-battery`. Dann sehen alle Handys dieser Marke dieses Foto; die übrigen Reparaturen behalten das allgemeine.
- **Gerätefoto (Modellseite und Preisrechner):** Die Website nimmt das erste, das es gibt:
  1. ein Foto genau dieses Modells: im Gerät unter „Foto“ hochladen (es landet automatisch in der Mediathek, unter
     dem URL-Namen des Geräts, z. B. `google-pixel-9`);
  2. ein Foto der Marke für diese Geräteart: in der Mediathek mit dem Schlüssel `<marke>-<geräteart>`, z. B.
     `google-phone`, `samsung-tablet`, `apple-laptop` (Gerätearten: `phone`, `tablet`, `laptop`, `console`);
  3. sonst das allgemeine Foto der Geräteart (`cat-phone` usw.).
  Am Computer ist das Foto höchstens 440 Pixel breit und passt neben den Text, ohne über den Bildschirm zu ragen.
- **Film:** Seit 10. Dezember 2026 zeigt die Website den **Erklärfilm** (91 Sekunden): Lena lässt ihr Handy fallen,
  findet TipTop online, sieht den Preis, kommt ohne Termin vorbei, bekommt ihren Abholschein mit Auftragsnummer,
  verfolgt den Status online und holt das Handy ab. Die Hochkant-Fassung für Instagram, TikTok und den WhatsApp-Status
  ist `video/TipTop-Erklaervideo-9x16.mp4`. Austauschen: **Einstellungen und Konten → Einstellungen**: „Video im Kopfbereich“ (4:5, stumm, für Computer) und „Film für Handys und
  Tablets“ (9:16 mit Ton, hinter dem Knopf „Film ansehen“). Wenn Sie den Computer-Film austauschen, bitte auch das
  erste Bild ersetzen (Mediathek, Eintrag `hero-film`), sonst springt das Bild beim Start.
- **Werkstatt-Karten (Startseite, blauer Bereich):** **Laden und Website → Werkstatt-Karten**. Neue Karte: Titel und
  Text (Deutsch und Englisch), dann unter „Neues Foto hochladen“ das Foto wählen (am besten quer); es kommt
  automatisch in die Mediathek. „Sichtbar“ ausschalten blendet eine Karte aus, ohne sie zu löschen (so ist die Karte
  „Datenrettung“ seit 9. Dezember 2026 ausgeblendet). Drei oder sechs Karten stehen am Computer nebeneinander.

## Zubehör

**Laden und Website → Zubehör** (Seite `/de/zubehoer/`, im Menü „Zubehör“)

- **Neuer Artikel:** „Zubehör-Artikel hinzufügen“, Name, kurze Beschreibung (kann leer bleiben), Preis (z. B. `19,90`)
  und ein Foto. Englisch nur ausfüllen, wenn es anders heißt; sonst steht auf der englischen Seite der deutsche Text.
- **Ohne Preis** steht „Preis im Laden“, **ohne Foto** ein Symbol. Das Foto wird wie alle Bilder in vier Größen
  gespeichert.
- **Nicht vorrätig:** „Sichtbar“ ausschalten. **Reihenfolge:** kleinere Zahlen stehen weiter vorn.
- Solange kein Artikel sichtbar ist, sagt die Seite, dass es Zubehör im Laden gibt und die Auswahl bald mit Fotos
  folgt, mit Anruf- und WhatsApp-Knopf.

## Google-Suche und Werbung

**Einstellungen und Konten → Einstellungen**

- **Google-Suche (SEO):** Titel und Beschreibung der Startseite in den Google-Ergebnissen (Deutsch und Englisch),
  der Bestätigungscode der Google Search Console und das Bild, das beim Teilen eines Links erscheint. Leer lassen =
  die Standardtexte. Die Modellseiten haben eigene Titel („iPhone 13 Reparatur in Berlin“); die Sitemap mit allen
  Seiten erzeugt die Website selbst.
- **Google AdSense:** ist aus. Einschalten erst, wenn Sie sich dafür entschieden haben und Datenschutzerklärung und
  Cookie-Richtlinie (Anwalt) ergänzt sind. Dann Ihre Publisher-ID (`ca-pub-…`) eintragen. Die Anzeigen laden nur bei
  Besuchern, die im Cookie-Banner „Marketing“ zustimmen; die Datei `ads.txt` erzeugt die Website selbst.

## Texte, Öffnungszeiten, Rechtstexte

- **Laden und Website → Seitentexte:** alle Texte der Website in Deutsch und Englisch (auch die der Statusseite,
  Schlüssel `st_…`, und die WhatsApp-Nachricht zum Auftrag, `wa_ticket`).
- **Geschäftsdaten:** Name des Geschäfts, Inhaber und USt-IdNr. unter **Einstellungen → Geschäft**; sie stehen im
  Footer, im Impressum, in den E-Mails und auf dem Abholschein.
- **Laden und Website → Laden und Öffnungszeiten**: normale Zeiten, Sonderöffnungszeiten (z. B. Heiligabend) und Feiertage. Die
  Anzeige „Jetzt geöffnet“ richtet sich danach.
- **Rechtstexte → Rechtstexte:** bitte nur nach Rücksprache mit Ihrem Anwalt ändern. Jede Fassung wird gespeichert.
