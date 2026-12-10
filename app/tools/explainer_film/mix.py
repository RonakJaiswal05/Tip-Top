import numpy as np, soundfile as sf, subprocess, re, sys, os
from scipy import signal
import imageio_ffmpeg
FF = imageio_ffmpeg.get_ffmpeg_exe()
HERE = os.path.dirname(os.path.abspath(__file__))
SR = 48000; FPS = 24
story, sr = sf.read(os.path.join(HERE, 'work', 'story.wav'), dtype='float32'); assert sr == SR
music, sr2 = sf.read(r'C:/Users/HP/OneDrive/Desktop/projects/TipTop/video/workshop-film/music-bed.wav', dtype='float32'); assert sr2 == SR
TOTAL_FR = 2190
N = int(TOTAL_FR / FPS * SR)
mix = np.zeros((N, 2), np.float32)
f2t = lambda f: f / FPS

def ramp(n, up=True):
    x = np.linspace(0, 1, n, dtype=np.float32); x = 0.5 - 0.5*np.cos(np.pi*x)
    return x if up else x[::-1]

def place(src, s0, s1, out_t, fin=0.012, fout=0.012, gain=1.0, buf=None):
    buf = mix if buf is None else buf
    a = src[int(s0*SR):int(s1*SR)].copy() * gain
    n = len(a)
    fi = max(1, int(fin*SR)); fo = max(1, int(fout*SR))
    a[:fi] *= ramp(fi)[:, None]; a[-fo:] *= ramp(fo, False)[:, None]
    i = int(out_t*SR); j = min(N, i+n)
    buf[i:j] += a[:j-i]

# story pieces: (src_start_frame, src_end_frame, out_start_frame, head_fade, tail_extra_sec)
DIS = 10/FPS
place(story, 0, 8.75+0.5, 0.0, fin=0.01, fout=0.5)                                   # S1 + ambient tail into A
place(story, f2t(210), f2t(532)+0.30, f2t(538), fin=DIS, fout=0.16)                  # S2 (speech tail to 22.47)
place(story, f2t(540), f2t(1039)+0.28, f2t(960), fin=DIS, fout=0.18)                 # S3
place(story, f2t(1047), f2t(1184)+0.25, f2t(1646), fin=DIS, fout=0.2)                # S4
place(story, f2t(1191), 62.0, f2t(1893), fin=DIS, fout=0.05)                         # S5

# music under the inserts
mus = np.zeros_like(mix)
def music_at(m0, out0, out1, fin=0.6, fout=0.8, target_db=-25.0):
    seg = music[int(m0*SR):int((m0 + out1-out0)*SR)]
    rms = np.sqrt((seg**2).mean()); g = 10**(target_db/20) / rms
    print('music', m0, 'gain dB', round(20*np.log10(g), 1))
    place(music, m0, m0 + (out1-out0), out0, fin=fin, fout=fout, gain=g, buf=mus)
music_at(10.0, f2t(210),  f2t(548)+0.45)      # A  (beat section)
music_at(25.0, f2t(860),  f2t(970)+0.40)      # B  (lift)
music_at(30.0, f2t(1459), f2t(1656)+0.45)     # C
music_at(37.0, f2t(1783), f2t(1903)+0.40)     # D  (into the outro)
place(music, 40.0, 40.0 + (TOTAL_FR/FPS - 86.45), 86.45, fin=0.9, fout=0.3, gain=10**(-27/20)/np.sqrt((music[int(40*SR):int(44*SR)]**2).mean()), buf=mus)   # end card: the music's own ending
mix += mus

# UI sounds
rng = np.random.default_rng(5)
def tap(t, lvl=0.07):
    n = int(0.045*SR); tt = np.arange(n)/SR
    b, a = signal.butter(2, [1500/(SR/2), 7000/(SR/2)], 'band')
    x = signal.lfilter(b, a, rng.standard_normal(n)) * np.exp(-tt*220)
    x += np.sin(2*np.pi*2600*tt) * np.exp(-tt*300) * 0.5
    x = (x/np.abs(x).max()*lvl).astype(np.float32)
    i = int(t*SR); mix[i:i+n] += x[:, None]
def chime(t, lvl=0.08):
    for k, (f, dt) in enumerate([(1318.5, 0), (1975.5, 0.11)]):
        n = int(0.7*SR); tt = np.arange(n)/SR
        x = (np.sin(2*np.pi*f*tt) + 0.25*np.sin(2*np.pi*2*f*tt)) * np.exp(-tt*6) * np.minimum(1, tt/0.004)
        x = (x/np.abs(x).max()*lvl).astype(np.float32)
        i = int((t+dt)*SR); mix[i:i+n] += x[:, None]
A0, C0, D0 = f2t(210), f2t(1459), f2t(1783)
for lt in (5.32, 8.24, 10.44): tap(A0 + lt)
for lt in (1.45, 3.33): tap(C0 + lt)
chime(D0 + 0.95)

raw = os.path.join(HERE, 'work', 'mix_raw.wav'); sf.write(raw, mix, SR, subtype='FLOAT')
def measure(path):
    e = subprocess.run([FF, '-hide_banner', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    I = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', e)[-1]); P = float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS', e)[-1])
    return I, P
I, P = measure(raw); print('raw I', I, 'peak', P)
g = -14.0 - I + 1.0
out = os.path.join(HERE, 'work', 'mix.wav')
subprocess.run([FF, '-v', 'error', '-y', '-i', raw, '-af', f'volume={g:.2f}dB,alimiter=limit=0.72:attack=3:release=60:level=false', '-c:a', 'pcm_s16le', out], check=True)
print('final', measure(out))
