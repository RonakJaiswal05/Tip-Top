# Explainer film (10 Dec 2026)

The site's film since 10 Dec 2026: the story film of 27 Nov (Lena, `video/TipTop-Story-*`) with four inserts recorded
from the running dev site. Output goes to `app/seed/film/` (`hero-loop.mp4` 4:5, `tiptop-film-m.mp4` 9:16,
`hero-film.jpg`) and `video/TipTop-Erklaervideo-9x16.mp4`.

Order: `rec.py` (Playwright recordings of home page + calculator, status page; needs `manage.py runserver` on :8000
and a demo order 482913), `assets.py` (receipt card, captions, WhatsApp banner), `compose.py` (cut list and inserts),
`mix.py` (music bed `video/workshop-film/music-bed.wav` under the inserts, -14 LUFS), `finalize.py` (encode the three
sizes), `verify.py` (frames and loudness), `env.py` (prints a loudness envelope of a WAV). Paths are written at the top of each
script (project folder on the Windows machine, working files in a scratch folder); adjust them before re-running.
ffmpeg comes from `imageio_ffmpeg`.

Re-record insert A whenever the calculator's look changes. After a new film: `manage.py refresh_films --frame` on each
server, then `bump_cache`.
