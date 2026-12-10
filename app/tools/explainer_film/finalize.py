import subprocess, os, sys
import imageio_ffmpeg
from PIL import Image
FF = imageio_ffmpeg.get_ffmpeg_exe()
HERE = os.path.dirname(os.path.abspath(__file__)); W = os.path.join(HERE, 'work')
OUTDIR = os.path.join(HERE, 'out'); os.makedirs(OUTDIR, exist_ok=True)
MIX = os.path.join(W, 'mix.wav')
def run(a): print(' '.join(a[-1:])); subprocess.run([FF, '-v', 'error', '-y'] + a, check=True)
def twopass(src, vf, vb, ab, out, maxrate, buf):
    log = os.path.join(W, 'x264_' + os.path.basename(out))
    common = ['-i', src, '-i', MIX, '-map', '0:v', '-map', '1:a', '-vf', vf, '-c:v', 'libx264', '-preset', 'slow',
              '-b:v', vb, '-maxrate', maxrate, '-bufsize', buf, '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-level', '4.0',
              '-g', '48', '-passlogfile', log]
    run(common + ['-pass', '1', '-an', '-f', 'null', '-'])
    run(common + ['-pass', '2', '-c:a', 'aac', '-b:a', ab, '-ar', '48000', '-ac', '2', '-movflags', '+faststart', '-shortest', out])
which = sys.argv[1:] or ['H', 'M', 'IG']
if 'H' in which:
    twopass(os.path.join(W, 'master_H.mp4'), 'null', '720k', '80k', os.path.join(OUTDIR, 'hero-loop.mp4'), '1400k', '2800k')
    run(['-i', os.path.join(OUTDIR, 'hero-loop.mp4'), '-frames:v', '1', os.path.join(W, 'hero0.png')])
    Image.open(os.path.join(W, 'hero0.png')).convert('RGB').save(os.path.join(OUTDIR, 'hero-film.jpg'), quality=88, optimize=True, progressive=True)
if 'M' in which:
    twopass(os.path.join(W, 'master_V.mp4'), 'scale=720:1280:flags=lanczos', '860k', '96k', os.path.join(OUTDIR, 'tiptop-film-m.mp4'), '1700k', '3400k')
if 'IG' in which:
    run(['-i', os.path.join(W, 'master_V.mp4'), '-i', MIX, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'slow', '-crf', '19',
         '-maxrate', '10M', '-bufsize', '20M', '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-level', '4.1', '-c:a', 'aac', '-b:a', '192k',
         '-ar', '48000', '-movflags', '+faststart', '-shortest', os.path.join(OUTDIR, 'TipTop-Erklaervideo-9x16.mp4')])
for f in sorted(os.listdir(OUTDIR)):
    print(f, os.path.getsize(os.path.join(OUTDIR, f)))
