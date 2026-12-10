"""Build the explainer film (video only) for one format: V (1080x1920) or H (720x900)."""
import sys, os, json, subprocess, math, bisect
import numpy as np
from PIL import Image, ImageFilter, ImageDraw
import imageio_ffmpeg
FF = imageio_ffmpeg.get_ffmpeg_exe()
HERE = os.path.dirname(os.path.abspath(__file__))
FMT = sys.argv[1]; OUT = sys.argv[2]
LIMIT = float(sys.argv[3]) if len(sys.argv) > 3 else None   # debug: only first N seconds
G = json.load(open(os.path.join(HERE, 'geom.json')))[FMT]
W, H = G['W'], G['H']
FPS = 24
SRC = {'V': r'C:/Users/HP/OneDrive/Desktop/projects/TipTop/video/TipTop-Story-vertical.mp4',
       'H': r'C:/Users/HP/OneDrive/Desktop/projects/TipTop/video/TipTop-Story-hero-4x5.mp4'}[FMT]
DISS = 10   # frames, insert -> story dissolve

PIECES = [('story', 0, 210), ('insert', 'A'), ('story', 210, 532), ('insert', 'B'),
          ('story', 540, 1039), ('insert', 'C'), ('story', 1047, 1184), ('insert', 'D'), ('story', 1191, 1488)]
DUR = {'A': 14.1, 'B': 4.6, 'C': 8.2, 'D': 5.0}

def ease_out(x): x = min(1, max(0, x)); return 1 - (1 - x) ** 3
def ease_io(x): x = min(1, max(0, x)); return 4*x**3 if x < .5 else 1 - (-2*x+2)**3/2

# ---------------- story reader ----------------
class Reader:
    def __init__(self, src):
        self.p = subprocess.Popen([FF, '-v', 'error', '-i', src, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                                  stdout=subprocess.PIPE, bufsize=10**8)
        self.i = -1; self.last = None
    def get(self, idx):
        assert idx >= self.i, (idx, self.i)
        while self.i < idx:
            raw = self.p.stdout.read(W*H*3)
            if len(raw) < W*H*3: raise EOFError(idx)
            self.i += 1; self.last = np.frombuffer(raw, np.uint8).reshape(H, W, 3)
        return self.last

# ---------------- assets ----------------
def load_layer(name):
    im = Image.open(os.path.join(HERE, 'assets', name)).convert('RGBA')
    if im.size != (W, H): im = im.resize((W, H), Image.LANCZOS)
    return im
PH = G['phone']; B = PH['bezel']
SX, SY, SW, SH = PH['x']+B, PH['y']+B, PH['w']-2*B, PH['h']-2*B
phone_layer = load_layer(f'phone_{FMT}.png')
caps = {k: load_layer(f'cap_{FMT}_{k}.png') for k in ['A1', 'A2', 'B', 'C', 'D']}
cap_bbox = {k: v.getbbox() for k, v in caps.items()}
cap_crop = {k: caps[k].crop(cap_bbox[k]) for k in caps}
# phone group bbox (incl. shadow)
pb = phone_layer.getbbox()
def rr_mask(w, h, r, ss=4):
    m = Image.new('L', (w*ss, h*ss), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w*ss-1, h*ss-1], r*ss, fill=255)
    return m.resize((w, h), Image.LANCZOS)
scr_mask = rr_mask(SW, SH, PH['r'] - B)

# ---------------- recordings ----------------
class Rec:
    def __init__(self, d, blend=()):
        j = json.load(open(os.path.join(HERE, 'rec', d, 'index.json')))
        t0 = j['t_start']
        self.ts = [f[0]-t0 for f in j['frames']]; self.fn = [f[1] for f in j['frames']]
        self.blend = blend; self.cache = {}
    def img(self, i):
        if i not in self.cache:
            if len(self.cache) > 40: self.cache.pop(next(iter(self.cache)))
            self.cache[i] = Image.open(self.fn[i]).convert('RGB').resize((SW, SH), Image.LANCZOS)
        return self.cache[i]
    def at(self, rt):
        i = max(0, bisect.bisect_right(self.ts, rt) - 1)
        for a, b in self.blend:
            if a <= rt <= b and i+1 < len(self.ts):
                t1, t2 = self.ts[i], self.ts[i+1]
                k = (rt - t1) / max(1e-6, t2 - t1)
                if 0 < k < 1: return Image.blend(self.img(i), self.img(i+1), k)
        return self.img(i)

def tmap(points, t):
    xs, ys = zip(*points); return float(np.interp(t, xs, ys))

REC_A = Rec('home', blend=[(8.95, 9.75)])
REC_C = Rec('status')
ready = Image.open(os.path.join(HERE, 'rec', 'ready', 'still.png')).convert('RGB')
notif = Image.open(os.path.join(HERE, 'assets', 'notif.png')).convert('RGBA')
MAP_A = [(0, 0.31), (2.0, 1.32), (3.5, 3.09), (4.0, 3.70), (5.0, 4.94), (5.25, 5.35), (5.8, 6.00), (7.3, 7.66),
         (8.2, 8.87), (9.3, 9.97), (10.4, 11.19), (11.4, 12.19), (11.9, 12.47), (12.9, 13.63), (14.1, 15.15)]
MAP_C = [(0, 0.31), (1.4, 1.32), (1.9, 1.82), (2.9, 2.75), (3.3, 3.25), (3.55, 3.45), (3.56, 4.80), (4.6, 4.80),
         (5.8, 5.79), (8.2, 7.8)]
TAPS = {'A': [], 'C': []}   # filled for audio (out times of taps)

def screen_A(t): return REC_A.at(tmap(MAP_A, t))
def screen_C(t): return REC_C.at(tmap(MAP_C, t))
def screen_D(t):
    base = ready.copy().convert('RGBA')
    k = ease_out((t - 0.9) / 0.4)
    if t > 0.9:
        y = int(-notif.height + (notif.height) * k)
        base.alpha_composite(notif, (0, max(-notif.height, y)) if y >= 0 else (0, 0)) if y >= 0 else None
        if y < 0:
            crop = notif.crop((0, -y, notif.width, notif.height)); base.alpha_composite(crop, (0, 0))
    return base.convert('RGB').resize((SW, SH), Image.LANCZOS)

# receipt
rc = Image.open(os.path.join(HERE, 'assets', 'receipt.png')).convert('RGBA')
RW = int(G['receipt']['w'] * rc.width / (300*3 + 0) * 3) if False else None
card_w_px = G['receipt']['w'] * 0.88               # visible card width
scale = card_w_px / (300*3)
rc = rc.resize((int(rc.width*scale), int(rc.height*scale)), Image.LANCZOS)

# ---------------- insert rendering ----------------
R_BLUR = 40 if FMT == 'V' else 26
def make_bg_levels(still):
    im = Image.fromarray(still)
    lv = []
    for k in range(16):
        e = ease_out(k/15)
        b = im.filter(ImageFilter.GaussianBlur(R_BLUR*e)) if k else im.copy()
        arr = np.asarray(b).astype(np.float32) * (1 - 0.52*e)
        lv.append(Image.fromarray(arr.clip(0, 255).astype(np.uint8)))
    return lv

def paste_alpha(dst, src_rgba, pos, alpha):
    if alpha <= 0: return
    if alpha < 1:
        a = src_rgba.getchannel('A').point(lambda v: int(v*alpha))
        src_rgba = src_rgba.copy(); src_rgba.putalpha(a)
    dst.alpha_composite(src_rgba, (int(pos[0]), int(pos[1])))

def draw_caption(frame, key, t, t_in, t_out=None):
    a = ease_out((t - t_in) / 0.35)
    if t_out is not None: a = min(a, 1 - ease_out((t - t_out) / 0.3))
    if a <= 0: return
    x0, y0, _, _ = cap_bbox[key]
    dy = (1 - ease_out((t - t_in) / 0.45)) * (18 if FMT == 'V' else 10)
    paste_alpha(frame, cap_crop[key], (x0, y0 + dy), a)

def phone_group(screen_rgb):
    g = phone_layer.crop(pb).copy()
    scr = screen_rgb.convert('RGBA'); scr.putalpha(scr_mask)
    g2 = Image.new('RGBA', g.size, (0, 0, 0, 0))
    g2.alpha_composite(scr, (SX - pb[0], SY - pb[1]))
    g2.alpha_composite(g)
    return g2

def render_insert(key, t, bg_levels):
    lvl = min(15, int(round(15 * min(1, t / 0.6))))
    frame = bg_levels[lvl].convert('RGBA')
    if key == 'B':
        k = ease_out((t - 0.1) / 0.7)
        ang = -10 + 7.5*k
        r = rc.rotate(ang, resample=Image.BICUBIC, expand=True)
        cx, cy = G['receipt']['cx'], G['receipt']['cy'] + (1-k)*(120 if FMT == 'V' else 70)
        paste_alpha(frame, r, (cx - r.width/2, cy - r.height/2), min(1, (t-0.1)/0.3))
        draw_caption(frame, 'B', t, 0.35)
    else:
        scr = {'A': screen_A, 'C': screen_C, 'D': screen_D}[key](t)
        grp = phone_group(scr)
        k = ease_out((t - 0.1) / 0.55)
        dy = (1-k) * (110 if FMT == 'V' else 60)
        paste_alpha(frame, grp, (pb[0], pb[1] + dy), min(1, max(0, (t-0.1)/0.3)))
        if key == 'A':
            draw_caption(frame, 'A1', t, 0.35, 5.1)
            draw_caption(frame, 'A2', t, 5.35)
        else:
            draw_caption(frame, key, t, 0.35)
    return np.asarray(frame.convert('RGB'))

# ---------------- main ----------------
def main():
    rd = Reader(SRC)
    enc = subprocess.Popen([FF, '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                            '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '12', '-pix_fmt', 'yuv420p', OUT],
                           stdin=subprocess.PIPE)
    timeline = []; n = 0
    pending = None   # (key, frames list of last DISS insert frames)
    def emit(arr):
        nonlocal n
        enc.stdin.write(np.ascontiguousarray(arr).tobytes()); n += 1
    for pi, pc in enumerate(PIECES):
        if LIMIT and n/FPS > LIMIT: break
        if pc[0] == 'story':
            _, a, b = pc
            timeline.append(('story', n, a, b, pending is not None))
            for idx in range(a, b):
                fr = rd.get(idx)
                if pending and pending[1]:
                    ins = pending[1].pop(0); k = (DISS - len(pending[1])) / (DISS + 1)
                    fr = (ins.astype(np.float32)*(1-k) + fr.astype(np.float32)*k).astype(np.uint8)
                    if not pending[1]: pass
                else:
                    pending = None
                emit(fr)
            pending = None
        else:
            key = pc[1]; still = rd.last.copy()
            bgl = make_bg_levels(still)
            nf = int(round(DUR[key] * FPS))
            timeline.append(('insert', n, key, nf))
            held = []
            for f in range(nf):
                arr = render_insert(key, f / FPS, bgl)
                if f >= nf - DISS: held.append(arr)
                else: emit(arr)
            pending = (key, held)
            print(key, 'done at', n, flush=True)
    enc.stdin.close(); enc.wait()
    json.dump({'timeline': timeline, 'frames': n, 'fps': FPS}, open(OUT + '.json', 'w'))
    print('frames', n, 'dur', n / FPS)
main()
