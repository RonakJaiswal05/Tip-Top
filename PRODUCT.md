# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

- **Website visitors:** people in and around Berlin-Moabit with a broken phone, tablet, laptop or console (about 90 % on phones, owner, 25 Nov 2026). They want a price, the shop's hours and a way to reach it, or to sell a used device.
- **Admin, daily:** Mostafa Khodr, the owner, alone (Ronak, 7 Dec 2026). He works on a **laptop/PC at the shop counter**, between customers, in German. Not technical. His daily jobs in the admin: **repair orders** (take a device in, change its status, send the WhatsApp update, print the receipt), **customer requests** from the website (callbacks, price requests, buyback photos), and **buyback at the counter** (Ankauf: checklist, ID, signed contract).
- **Admin, rarely:** prices and devices (price list per device type, add or remove models), texts, legal pages, settings. Ronak (agency) handles setup and settings.
- Staff roles exist in the admin (Manager, Front desk, Technician) but nobody else uses it day to day yet.

## Product Purpose

The website of TipTop Service 24 Handy Reparatur Berlin, a phone, tablet, laptop and console repair shop at Beusselstraße 18, 10553 Berlin-Moabit. Visitors get a price for their device and repair, contact the shop (call or WhatsApp 030 814 757 91), send a request, or offer a used device for sale. Customers track their repair with an order number. The admin lets the owner run this himself: requests, repair orders, buyback contracts, prices, devices, texts.

Success for the admin: Mostafa does the daily jobs without help, quickly, between customers.

## Positioning

One shop with its own board-level workshop in Moabit since 2009 (micro-soldering since 2013), more than 20,000 customers, walk-in without appointment, up to 12 months guarantee, mail-in with free return. No pickup service.

## Operating Context

- Repair order flow: device handed in → order with number (TT-XXX-XXX) → printed A6 receipt with QR code → customer checks `/de/status/` → owner changes the status (Angenommen, Diagnose läuft, Wartet auf Ersatzteil, In Reparatur, Abholbereit, Abgeholt) → optional one-click WhatsApp message with the status link. Nothing is sent automatically (owner's choice, 27 Nov 2026).
- Requests arrive from the website forms, callbacks and buyback photo uploads; they appear in the admin inbox with a pipeline (New, Contacted, Booked, In repair, Ready for pickup, Collected, Lost).
- Buyback contracts are filled in at the counter and signed on screen; the PDF is stored.
- Live since 6 Dec 2026 at https://tiptophandyreparatur.de (Django 5.2, server-rendered templates, vanilla JavaScript, Hostinger VPS).

## Capabilities and Constraints

- The admin is the Django admin with custom screens (dashboard, price grid, repair tickets, contracts). It must stay a Django admin: role permissions (Owner, Manager, Front desk, Technician), history, audit log.
- German is the admin language; anything addressed to the client uses "Sie". Customer-facing copy uses "du".
- Two-step sign-in is built but switched off on the live site (Ronak, 6 Dec 2026).
- Prices are placeholders until the client's price list arrives.

## Brand Commitments

- Name: TipTop Service 24 (legal: TipTop Service 24 Handy Reparatur Berlin, owner Mostafa Khodr, sole trader).
- Logo: the client's gold logo with the crowned thumbs-up phone (`app/static/site/img/logo-tiptop.webp`), mascot icon `logo-mark.webp`.
- Colours: ink #12141C, paper #FFFFFF, fog #F1F3F6, cobalt #3048F0, lemon #FFE14D; device colours phone #3D69E5, tablet #FC80B3, laptop #1FBB8A, console #FC691E. Font: Archivo (self-hosted), headings wide (font-stretch 112 %) and heavy.
- Plain, specific copy, sentence case, no all-caps labels, no arrows in buttons, no filler claims.

## Evidence on Hand

- Google rating 4.9 from 321 reviews (snapshot 15 Nov 2026). Real photos of the shop and workshop; the films. No testimonials: never invent reviews, ratings, numbers or prices.

## Product Principles

1. The owner runs it alone: every daily job must be findable and finishable without help.
2. Counter speed: the next action is always visible; fewer screens beat more options.
3. Honest and local: only confirmed facts, one shop, one number.
4. Customers' data stays private: status pages show no names or phone numbers.

## Accessibility & Inclusion

WCAG 2.1 AA for the public site (SOW). Respect `prefers-reduced-motion`. The admin is used by one non-technical person in German.
