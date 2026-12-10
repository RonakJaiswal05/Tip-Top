import subprocess, sys, os, re, struct
import numpy as np, imageio_ffmpeg
FF = imageio_ffmpeg.get_ffmpeg_exe()
def atoms(p):
    out = []; f = open(p, 'rb'); pos = 0; size = os.path.getsize(p)
    while pos < size:
        f.seek(pos); h = f.read(16)
        if len(h) < 8: break
        n, t = struct.unpack('>I4s', h[:8])
        if n == 1: n = struct.unpack('>Q', h[8:16])[0]
        out.append(t.decode('latin1')); pos += n if n else size
    return out
for p in sys.argv[1:]:
    info = subprocess.run([FF, '-hide_banner', '-i', p], capture_output=True, text=True).stderr
    dur = re.search(r'Duration: ([\d:.]+)', info).group(1)
    streams = [l.strip() for l in info.splitlines() if 'Stream #' in l]
    e = subprocess.run([FF, '-hide_banner', '-i', p, '-af', 'ebur128=peak=true', '-vn', '-f', 'null', '-'], capture_output=True, text=True).stderr
    I = re.findall(r'I:\s+(-?[\d.]+) LUFS', e)[-1]; TP = re.findall(r'Peak:\s+(-?[\d.]+) dBFS', e)[-1]; LRA = re.findall(r'LRA:\s+([\d.]+) LU', e)[-1]
    raw = subprocess.run([FF, '-v', 'error', '-i', p, '-vf', 'scale=64:-2', '-pix_fmt', 'gray', '-f', 'rawvideo', '-'], capture_output=True).stdout
    m = re.search(r', (\d{3,4})x(\d{3,4})', info); w, h = int(m.group(1)), int(m.group(2)); hh = int(round(64*h/w/2))*2
    fr = np.frombuffer(raw, np.uint8).reshape(-1, hh, 64).astype(np.float32)
    lum = fr.mean(axis=(1, 2))
    print(f'== {os.path.basename(p)}  {os.path.getsize(p)/1e6:.2f} MB  dur {dur}  frames {len(fr)}  atoms {atoms(p)[:4]}')
    for s in streams: print('   ', s[:150])
    print(f'    loudness I {I} LUFS, true peak {TP} dBTP, LRA {LRA} LU;  min frame luma {lum.min():.1f} at {lum.argmin()/24:.2f}s, frames with luma<16: {(lum<16).sum()}')
