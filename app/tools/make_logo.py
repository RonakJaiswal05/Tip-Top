"""Make the site's logo file from the client's logo image (6 Dec 2026, Ronak: the gold logo without the stars).

    python tools/make_logo.py path/to/logo.png [output folder]

Needs Pillow, numpy and opencv-python (a design-time tool; the server never runs it). The source may have a black
background (as the client sends it) or a transparent one.

A black background is cut away from the edges inwards. The phone's black frame is as black as the background and its
grey rim has small gaps, so the cut works on a "barrier": everything brighter than CORE, thickened by GAP pixels,
closes the gaps; the background is what can be reached from the image edge around that barrier, then grown back to
the artwork's edge. Closed areas that are pure black and not tiny (the insides of O and P, the gap between the crown,
the swoosh and the T) are background too; dark details inside the artwork (the mouth, pupils, eyebrows, the phone's
frame) are not pure black, or are small, and stay. The soft edge is un-mixed from black so the logo has no dark rim on
the white header.

Writes static/site/img/logo-tiptop.webp (header, footer, ticket slip) and logo-tiptop.png. The mascot icon
(logo-mark.webp, favicon logo-mark-180.png) is a separate file and is left alone.
"""
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parent.parent / "static" / "site" / "img"
HEIGHT = 192  # 4x the header logo, 3x the footer's 64 px
CORE = 28  # brighter than this is artwork (the barrier)
GAP = 4  # the barrier is thickened by this many pixels, closing gaps in the phone's rim up to 2 x GAP
HOLE_MEAN = 3  # a closed area this black on average ...
HOLE_AREA = 800  # ... and at least this big (at 2000 px width) is background seen through the artwork
EDGE = 72  # pixels next to the background up to this brightness get a soft edge
SOFT = 10  # at or below this brightness the soft edge is fully transparent


def cut_black(im: Image.Image) -> Image.Image:
    rgb = np.asarray(im.convert("RGB")).astype(np.float32)
    br = rgb.max(axis=2)
    h, w = br.shape
    k = np.ones((3, 3), np.uint8)
    barrier = cv2.dilate((br > CORE).astype(np.uint8), k, iterations=GAP)
    n, lab, stats, _ = cv2.connectedComponentsWithStats((1 - barrier).astype(np.uint8), connectivity=4)
    edge_ids = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    scale = (w * h) / (2000 * 668)
    bg_ids, holes = set(edge_ids), 0
    for i in range(1, n):
        if i in edge_ids or stats[i, cv2.CC_STAT_AREA] < HOLE_AREA * scale:
            continue
        if br[lab == i].mean() < HOLE_MEAN:
            bg_ids.add(i)
            holes += 1
    bg = np.isin(lab, list(bg_ids)).astype(np.uint8)
    # grow the background back over the barrier's thickening, only through dark pixels (never across the rim)
    dark = (br <= CORE).astype(np.uint8)
    for _ in range(GAP + 1):
        bg = cv2.dilate(bg, k) & dark
    # soft edge: dark pixels touching the background fade out with their brightness
    near = cv2.dilate(bg, k, iterations=2).astype(bool) & (br < EDGE)
    alpha = np.full((h, w), 255.0, np.float32)
    ramp = np.clip((br - SOFT) * 255.0 / (EDGE - SOFT), 0, 255)
    alpha[near] = ramp[near]
    alpha[bg.astype(bool)] = 0
    # un-mix the edge from black: colour / alpha
    a = np.maximum(alpha, 1)[..., None] / 255.0
    out_rgb = np.where(near[..., None], np.clip(rgb / a, 0, 255), rgb)
    out = np.dstack([out_rgb, alpha]).astype(np.uint8)
    print(f"closed background areas cut: {holes}")
    return Image.fromarray(out, "RGBA")


def main(src: str, out: Path = OUT) -> Image.Image:
    im = Image.open(src)
    im.load()
    has_alpha = im.mode in ("RGBA", "LA") and im.getchannel("A").getextrema()[0] < 250
    logo = im.convert("RGBA") if has_alpha else cut_black(im)
    box = logo.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
    logo = logo.crop(box)
    w = round(logo.width * HEIGHT / logo.height)
    small = logo.resize((w, HEIGHT), Image.LANCZOS)
    out.mkdir(parents=True, exist_ok=True)
    small.save(out / "logo-tiptop.webp", "WEBP", quality=90, method=6)
    small.save(out / "logo-tiptop.png", optimize=True)
    print(f"logo-tiptop.webp / .png: {w} x {HEIGHT} (header {round(w * 46 / HEIGHT)} x 46, footer {round(w * 64 / HEIGHT)} x 64)")
    return small


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]) if len(sys.argv) > 2 else OUT)
