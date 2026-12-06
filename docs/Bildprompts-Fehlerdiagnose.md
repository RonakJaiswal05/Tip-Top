# Image prompts: "Fehlerdiagnose" (fault diagnosis)

6 December 2026. Photos for the "Fehlerdiagnose" card on the home page and in the price calculator. Since 6 Dec diagnosis is the 4th repair in every model's list; without a photo the card shows the magnifier icon in the device colour.

Same style as the other repair photos (`prototype/src/imgs4.js`): portrait 2:3, 1024×1536, blue anti-static mat, macro lens, daylight, generic devices. Make them in ChatGPT, ideally in the chat that made the other repair photos, attaching `rep-display.jpg` as a style reference.

Where they go on the site: Django admin > Inhalte > Medien, upload with the key below (or put the file in `app/seed/img/` and run `manage.py seed_site --refresh-media`). The site picks them up by key, no code change.

| Key | Shown for | File |
|---|---|---|
| `rep-diagnosis` | iPhones (home page card and calculator) | `app/seed/img/rep-diagnosis.jpg` |
| `and-diagnosis` | all other phones (same picture until an Android one is made) | same file |
| `tab-diagnosis` | tablets | not made yet |
| `lap-diagnosis` | laptops | not made yet |
| `con-diagnosis` | consoles and controllers | not made yet |
| `<brand>-diagnosis` | one phone brand only, e.g. `google-diagnosis` | optional |

The style line every prompt ends with (`SHOT`):

> Candid documentary photo, shot on a 35mm camera, bright natural window daylight, true-to-life colours, slight film grain, real dust and fingerprints. Not a render, no dramatic or moody lighting, no dark background. No text, no logos, no brand names.

## rep-diagnosis (phones)

> An opened smartphone lies face up on a blue anti-static mat, its screen folded open to the side like a book and still connected by its thin flex cable, the logic board and battery visible. A technician's hands in blue nitrile gloves hold the red and black probes of a small digital multimeter against the logic board. The multimeter lies beside the phone, its display blurred and unreadable. Fine tweezers, a pink opening pick and a small magnetic screw tray at the edge of the frame. Macro lens, shallow depth of field. The phone is generic: no logo, no brand name, not resembling a specific model. Portrait 2:3. Candid documentary photo, shot on a 35mm camera, bright natural window daylight, true-to-life colours, slight film grain, real dust and fingerprints. Not a render, no dramatic or moody lighting, no dark background. No text, no logos, no brand names.

## tab-diagnosis (tablets)

> An opened tablet lies on a blue anti-static mat, its screen lifted off and laid beside it, still connected by its flex cable, the logic board and the two large battery cells visible. Gloved hands (blue nitrile) hold the red and black probes of a small digital multimeter against the logic board; the multimeter's display is blurred and unreadable. A green opening pick and a suction cup nearby. Macro lens. Same set-up as the phone repair photos: blue anti-static mat, macro lens, bright daylight. The device is generic: no logo, no brand name, not resembling any real product. Portrait 2:3. (+ style line)

## lap-diagnosis (laptops)

> A laptop lies upside down on a blue anti-static mat with its bottom cover removed and set aside, the motherboard, fan and battery visible. Gloved hands (blue nitrile) hold the red and black probes of a small digital multimeter against the motherboard near the charging port; a USB-C charger cable runs through a small inline power meter whose display is blurred and unreadable. A precision screwdriver with an orange handle and a magnetic screw tray nearby. Macro lens. Same set-up as the phone repair photos: blue anti-static mat, macro lens, bright daylight. The device is generic: no logo, no brand name, not resembling any real product. Portrait 2:3. (+ style line)

## con-diagnosis (consoles)

> A compact white home game console with its top cover removed lies on a blue anti-static mat, the power supply board and the main board visible. Gloved hands (blue nitrile) hold the red and black probes of a small digital multimeter against the board; the multimeter's display is blurred and unreadable. A plain white game controller and an orange opening pick beside it. Macro lens. Same set-up as the phone repair photos: blue anti-static mat, macro lens, bright daylight. The console and controller are generic: no logo, no brand name, not resembling any real product (no PlayStation or Xbox shapes). Portrait 2:3. (+ style line)
