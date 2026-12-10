import json, os, sys
from playwright.sync_api import sync_playwright
HERE=os.path.dirname(os.path.abspath(__file__)); A=os.path.join(HERE,'assets')
G=json.load(open(os.path.join(HERE,'geom.json')))
FONT='file:///C:/Users/HP/OneDrive/Desktop/projects/TipTop/prototype/fonts/'
LOGO='file:///C:/Users/HP/OneDrive/Desktop/projects/TipTop/app/static/site/img/logo-tiptop.webp'
HEAD=f'''<meta charset="utf-8"><style>
@font-face{{font-family:"Archivo";font-weight:100 900;font-stretch:62% 125%;src:url({FONT}archivo-latin-ext.woff2) format("woff2");unicode-range:U+0100-02BA,U+02BD-02C5,U+1E00-1E9F,U+20A0-20AB,U+20AD-20C0}}
@font-face{{font-family:"Archivo";font-weight:100 900;font-stretch:62% 125%;src:url({FONT}archivo-latin.woff2) format("woff2");unicode-range:U+0000-00FF,U+0131,U+0152-0153,U+2000-206F,U+20AC,U+2122,U+2212}}
html,body{{margin:0;background:transparent}} *{{box-sizing:border-box}}
body{{font-family:"Archivo",system-ui,sans-serif;-webkit-font-smoothing:antialiased;color:#12141C}}
</style>'''
WA_SVG='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 20l1.3-3.9A8 8 0 1 1 8.2 19z"/><path d="M9 9.5c0 2.8 2.2 5 5 5l1.2-1.4-2-1-.8.8a3.5 3.5 0 0 1-1.8-1.8l.8-.8-1-2z"/></svg>'

CAPS={
 'A1':("TipTop online finden","tiptophandyreparatur.de"),
 'A2':("Den Preis online sehen","Dann ohne Termin vorbeikommen"),
 'B':("Dein Abholschein mit Auftragsnummer","Damit siehst du den Stand online"),
 'C':("Status online ansehen","Auftragsnummer eingeben"),
 'D':("Fertig: Wir schreiben dir per WhatsApp","Abholen in der Beusselstraße 18"),
}

def shot(pg, html, path, w, h, dsf, clip=None):
    fn=os.path.join(A,'_tmp.html'); open(fn,'w',encoding='utf-8').write(HEAD+html)
    pg.set_viewport_size({'width':w,'height':h})
    pg.goto('file:///'+fn.replace('\\','/')); pg.evaluate('document.fonts.ready'); pg.wait_for_timeout(150)
    fit=pg.evaluate('window.__fit ? window.__fit() : null')
    pg.screenshot(path=path, omit_background=True, clip=clip)
    return fit

def phone_html(g):
    p=g['phone']; b=p['bezel']
    return f'''<div style="position:absolute;left:{p['x']}px;top:{p['y']}px;width:{p['w']}px;height:{p['h']}px;border-radius:{p['r']}px;
 box-shadow:0 {p['h']*0.03:.0f}px {p['h']*0.07:.0f}px rgba(0,0,0,.55),0 0 0 1.5px rgba(255,255,255,.16);
 -webkit-mask:linear-gradient(#000 0 0) exclude,linear-gradient(#000 0 0) content-box; mask-composite:exclude;
 padding:{b}px;background:linear-gradient(160deg,#2a2d36,#0b0c10 40%,#16181f)"></div>'''

def cap_html(g, key):
    c=g['cap']; hl,sub=CAPS[key]
    if c['mode']=='top':
        pos=f"left:{c['x']}px;top:{c['y']}px;width:{c['w']}px;text-align:center;align-items:center"
    else:
        pos=f"left:{c['x']}px;bottom:{g['H']-c['bottom']}px;width:{c['w']}px;text-align:left;align-items:flex-start"
    return f'''<div id="cap" style="position:absolute;{pos};display:flex;flex-direction:column;gap:{c['hl']*0.28:.0f}px">
 <i style="display:block;width:{c['hl']*0.9:.0f}px;height:{max(3,c['hl']*0.09):.0f}px;border-radius:9px;background:#FFE14D"></i>
 <h1 id="hl" style="margin:0;width:100%;max-width:100%;font-weight:850;font-stretch:112%;font-size:{c['hl']}px;line-height:1.05;letter-spacing:-.012em;color:#fff;text-wrap:balance;text-shadow:0 2px 18px rgba(0,0,0,.35)">{hl}</h1>
 <p id="sub" style="margin:0;font-weight:650;font-size:{c['sub']}px;line-height:1.25;color:#FFE14D;text-shadow:0 2px 14px rgba(0,0,0,.45)">{sub}</p>
</div>
<script>window.__fit=()=>{{const h=document.getElementById('hl');let fs={c['hl']};const lh=()=>Math.round(h.getBoundingClientRect().height/(fs*1.05));
 while((h.scrollWidth>h.clientWidth+1||lh()>{c['maxlines']})&&fs>10){{fs-=1;h.style.fontSize=fs+'px'}}
 return {{fs, lines:lh(), w:h.scrollWidth, cw:h.clientWidth}}}}</script>'''

RECEIPT='''<div style="padding:40px 46px 70px;display:inline-block">
<div style="filter:drop-shadow(0 22px 30px rgba(0,0,0,.45)) drop-shadow(0 2px 3px rgba(0,0,0,.2))">
<div style="width:300px;background:#fff;border-radius:12px 12px 0 0;padding:22px 22px 30px;text-align:center;
 clip-path:polygon(0 0,100% 0,100% calc(100% - 9px),95% 100%,90% calc(100% - 9px),85% 100%,80% calc(100% - 9px),75% 100%,70% calc(100% - 9px),65% 100%,60% calc(100% - 9px),55% 100%,50% calc(100% - 9px),45% 100%,40% calc(100% - 9px),35% 100%,30% calc(100% - 9px),25% 100%,20% calc(100% - 9px),15% 100%,10% calc(100% - 9px),5% 100%,0 calc(100% - 9px))">
 <img src="LOGO" style="width:170px;display:block;margin:0 auto 8px">
 <div style="font-size:11.5px;color:#5b5f6b;line-height:1.35">Beusselstraße 18 · 10553 Berlin-Moabit<br>030 814 757 91</div>
 <div style="border-top:2px dashed #d7dae1;margin:16px 0 14px"></div>
 <div style="font-size:14px;font-weight:650;color:#5b5f6b">Auftragsnummer</div>
 <div style="display:inline-block;margin:8px 0 8px;padding:2px 14px 4px;border-radius:12px;background:#FFE14D;font-weight:850;font-stretch:112%;font-size:50px;letter-spacing:.03em;line-height:1.1;font-variant-numeric:tabular-nums">482913</div>
 <div style="font-size:13.5px;font-weight:600">iPhone 13 · Display (Original-Teil)</div>
 <div style="border-top:2px dashed #d7dae1;margin:16px 0 12px"></div>
 <div style="font-size:12.5px;color:#5b5f6b">Status ansehen:</div>
 <div style="font-size:15px;font-weight:750;color:#3048F0;margin-top:2px">tiptophandyreparatur.de/status</div>
</div></div></div>'''.replace('LOGO',LOGO)

NOTIF=f'''<div style="padding:10px 10px 30px;width:390px">
<div style="background:rgba(255,255,255,.98);border-radius:20px;padding:12px 14px 13px;display:flex;gap:11px;align-items:flex-start;
 box-shadow:0 10px 30px rgba(18,20,28,.28),0 0 0 1px rgba(18,20,28,.06)">
 <span style="flex:none;width:38px;height:38px;border-radius:11px;background:#25D366;color:#fff;display:grid;place-items:center"><span style="width:24px;height:24px;display:block">{WA_SVG}</span></span>
 <div style="flex:1;min-width:0">
  <div style="display:flex;justify-content:space-between;align-items:baseline"><b style="font-size:14.5px;font-weight:750">TipTop Service 24</b><small style="font-size:12px;color:#6b6f7b">jetzt</small></div>
  <div style="font-size:13.5px;line-height:1.32;color:#2a2d36;margin-top:2px">Hallo, hier ist TipTop Service 24. Dein Reparaturauftrag 482913 (iPhone 13): Fertig, du kannst es abholen.</div>
 </div></div></div>'''

def main():
    with sync_playwright() as p:
        b=p.chromium.launch()
        for name,g in G.items():
            ctx=b.new_context(device_scale_factor=g['dsf']); pg=ctx.new_page()
            W,H=g['W'],g['H']
            shot(pg, phone_html(g), os.path.join(A,f'phone_{name}.png'), W, H, g['dsf'])
            for k in CAPS:
                fit=shot(pg, cap_html(g,k), os.path.join(A,f'cap_{name}_{k}.png'), W, H, g['dsf'])
                print(name,k,fit)
            ctx.close()
        ctx=b.new_context(device_scale_factor=3); pg=ctx.new_page()
        fn=os.path.join(A,'_tmp.html'); open(fn,'w',encoding='utf-8').write(HEAD+RECEIPT)
        pg.set_viewport_size({'width':420,'height':640}); pg.goto('file:///'+fn.replace('\\','/')); pg.evaluate('document.fonts.ready'); pg.wait_for_timeout(300)
        bb=pg.evaluate("(()=>{const r=document.body.firstElementChild.getBoundingClientRect();return [r.width,r.height]})()")
        pg.screenshot(path=os.path.join(A,'receipt.png'), omit_background=True, clip={'x':0,'y':0,'width':bb[0],'height':bb[1]})
        ctx.close()
        ctx=b.new_context(device_scale_factor=2); pg=ctx.new_page()
        open(fn,'w',encoding='utf-8').write(HEAD+NOTIF)
        pg.set_viewport_size({'width':390,'height':200}); pg.goto('file:///'+fn.replace('\\','/')); pg.evaluate('document.fonts.ready'); pg.wait_for_timeout(200)
        hh=pg.evaluate("document.body.firstElementChild.getBoundingClientRect().height")
        pg.screenshot(path=os.path.join(A,'notif.png'), omit_background=True, clip={'x':0,'y':0,'width':390,'height':hh})
        b.close()
main()
