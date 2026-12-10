"""Record the website on a phone viewport with the CDP screencast (780x1688 frames + timestamps)."""
import sys, os, time, json, base64, threading
from playwright.sync_api import sync_playwright

TAP_JS = r"""
(()=>{ if (window.__tapInd) return; window.__tapInd=1;
 const css='.__tap{position:fixed;z-index:2147483647;width:46px;height:46px;margin:-23px 0 0 -23px;border-radius:50%;background:rgba(18,20,28,.22);box-shadow:0 0 0 2px rgba(255,255,255,.9),0 2px 10px rgba(0,0,0,.25);pointer-events:none;animation:__tp .6s cubic-bezier(.2,.7,.3,1) forwards}@keyframes __tp{0%{transform:scale(.5);opacity:1}60%{transform:scale(1);opacity:.9}100%{transform:scale(1.25);opacity:0}}';
 window.addEventListener('pointerdown',e=>{
   if(!document.getElementById('__tapcss')){const st=document.createElement('style');st.id='__tapcss';st.textContent=css;document.head.appendChild(st);}
   const d=document.createElement('div');d.className='__tap';d.style.left=e.clientX+'px';d.style.top=e.clientY+'px';document.body.appendChild(d);d.addEventListener('animationend',()=>d.remove())},true);
})();
"""

SMOOTH_SCROLL_JS = r"""
([el, dy, ms]) => new Promise(res => {
  const t = el ? document.querySelector(el) : null;
  const sc = t || document.scrollingElement;
  const y0 = sc.scrollTop, t0 = performance.now();
  const ease = x => x<.5 ? 4*x*x*x : 1-Math.pow(-2*x+2,3)/2;
  function step(now){ const k=Math.min(1,(now-t0)/ms); sc.scrollTop = y0 + dy*ease(k); if(k<1) requestAnimationFrame(step); else res(sc.scrollTop); }
  requestAnimationFrame(step);
})
"""

class Rec:
    def __init__(self, page, outdir):
        self.page=page; self.out=outdir; os.makedirs(outdir, exist_ok=True)
        self.cdp=page.context.new_cdp_session(page)
        self.frames=[]; self.n=0; self.marks=[]
        self.cdp.on('Page.screencastFrame', self._on)
    def _on(self, ev):
        ts=ev['metadata'].get('timestamp')
        fn=os.path.join(self.out, f'f{self.n:05d}.jpg'); self.n+=1
        with open(fn,'wb') as f: f.write(base64.b64decode(ev['data']))
        self.frames.append((ts, fn))
        try: self.cdp.send('Page.screencastFrameAck', {'sessionId': ev['sessionId']})
        except Exception: pass
    def start(self):
        self.cdp.send('Page.startScreencast', {'format':'jpeg','quality':95,'maxWidth':780,'maxHeight':1688,'everyNthFrame':1})
        self.t_start=time.time()
    def mark(self, label):
        self.marks.append((time.time(), label))
    def stop(self):
        self.cdp.send('Page.stopScreencast')
        json.dump({'frames':self.frames,'marks':self.marks,'t_start':self.t_start}, open(os.path.join(self.out,'index.json'),'w'))

def pump(page, sec):
    """wait while letting events dispatch"""
    end=time.time()+sec
    while time.time()<end:
        page.wait_for_timeout(min(40, max(1,int((end-time.time())*1000))))

def new_page(p, base):
    b=p.chromium.launch(args=['--force-device-scale-factor=2'])
    c=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True,locale='de-DE',timezone_id='Europe/Berlin')
    c.add_init_script(TAP_JS)
    pg=c.new_page()
    return b, pg

def prep_home(pg, base):
    pg.goto(base+'/de/', wait_until='networkidle')
    btn=pg.get_by_role('button', name='Alle ablehnen')
    if btn.count(): btn.first.tap()
    # trigger lazy images
    h=pg.evaluate('document.documentElement.scrollHeight')
    for y in range(0, min(h, 3000), 400):
        pg.evaluate(f'window.scrollTo(0,{y})'); pg.wait_for_timeout(120)
    pg.evaluate('window.scrollTo(0,0)')
    pg.wait_for_load_state('networkidle')
    pg.wait_for_timeout(3500)   # toast gone

def scroll(pg, dy, ms, el=None):
    sel = repr(el) if el else 'null'
    y0 = pg.evaluate(f"(()=>{{const s={('document.querySelector('+sel+')') if el else 'document.scrollingElement'};return s.scrollTop}})()")
    n = max(2, int(ms/1000*40))
    for i in range(1, n+1):
        k=i/n; e = 4*k**3 if k<.5 else 1-((-2*k+2)**3)/2
        y = y0 + dy*e
        pg.evaluate(f"(()=>{{const s={('document.querySelector('+sel+')') if el else 'document.scrollingElement'};s.scrollTop={y:.1f}}})()")
        pg.wait_for_timeout(int(ms/n*0.6))

def record_home(base, out):
    with sync_playwright() as p:
        b,pg=new_page(p, base)
        prep_home(pg, base)
        r=Rec(pg, out); r.start(); pump(pg, 0.3)
        r.mark('top'); pump(pg, 1.0)
        r.mark('s1a'); scroll(pg, 640, 1400); r.mark('s1b'); pump(pg, 0.6)
        r.mark('s2a'); scroll(pg, -640, 1100); r.mark('s2b'); pump(pg, 0.4)
        r.mark('tap_search'); pg.locator('#askIn').tap(); pump(pg, 0.45)
        r.mark('type_a')
        for ch in 'iPhone 13 Display':
            pg.keyboard.type(ch); pump(pg, 0.075)
        r.mark('type_b'); pump(pg, 1.2)
        r.mark('tap_sugg'); pg.locator('#askO0').tap(); pump(pg, 1.6)
        r.mark('calc_open')
        pump(pg, 0.6)
        r.mark('tap_orig'); pg.get_by_text('Original-Teil', exact=True).first.tap(); pump(pg, 1.2)
        r.mark('orig_done')
        sc = pg.evaluate("""()=>{const p=document.querySelector('#bldPanel');const els=[p,...p.querySelectorAll('*')];const s=els.find(e=>e.scrollHeight>e.clientHeight+20&&/(auto|scroll)/.test(getComputedStyle(e).overflowY));if(!s)return null;s.id=s.id||'__sc';return '#'+s.id}""")
        r.mark('s3a')
        if sc: scroll(pg, 330, 1100, sc)
        r.mark('s3b'); pump(pg, 1.5)
        r.mark('end')
        r.stop(); b.close()
        print('frames', r.n, 'scroller', sc)

def record_status(base, out, code, scroll_px=440):
    with sync_playwright() as p:
        b,pg=new_page(p, base)
        pg.goto(base+'/de/status/', wait_until='networkidle')
        btn=pg.get_by_role('button', name='Alle ablehnen')
        if btn.count(): btn.first.tap()
        pg.wait_for_timeout(3500)
        r=Rec(pg, out); r.start(); pump(pg,0.3)
        r.mark('top'); pump(pg, 1.0)
        r.mark('tap_field'); pg.locator('#tkNr').tap(); pump(pg, 0.45)
        r.mark('type_a')
        for ch in code:
            pg.keyboard.type(ch); pump(pg, 0.14)
        r.mark('type_b'); pump(pg, 0.5)
        r.mark('tap_btn')
        with pg.expect_navigation():
            pg.get_by_role('button', name='Status ansehen').tap()
        pg.wait_for_load_state('networkidle')
        r.mark('result'); pump(pg, 0.8)
        r.mark('s1a'); scroll(pg, scroll_px, 1200); r.mark('s1b')
        pump(pg, 2.0)
        r.mark('end')
        r.stop(); b.close(); print('frames', r.n)

def record_status_direct(base, out, code, scroll_px=440):
    with sync_playwright() as p:
        b,pg=new_page(p, base)
        pg.goto(base+'/de/status/', wait_until='networkidle')
        btn=pg.get_by_role('button', name='Alle ablehnen')
        if btn.count(): btn.first.tap()
        pg.wait_for_timeout(3500)
        pg.goto(base+f'/de/status/{code}/', wait_until='networkidle'); pg.wait_for_timeout(800)
        if scroll_px: pg.evaluate(f'window.scrollTo(0,{scroll_px})'); pg.wait_for_timeout(400)
        pg.screenshot(path=os.path.join(out,'still.png'))
        r=Rec(pg, out); r.start(); pump(pg,0.3)
        r.mark('top'); pump(pg, 1.0); r.mark('end')
        r.stop(); b.close(); print('frames', r.n)

if __name__=='__main__':
    what, base, out = sys.argv[1], sys.argv[2], sys.argv[3]
    if what=='home': record_home(base, out)
    elif what=='status': record_status(base, out, sys.argv[4], scroll_px=int(sys.argv[5]) if len(sys.argv)>5 else 440)
    elif what=='status_direct':
        os.makedirs(out, exist_ok=True); record_status_direct(base, out, sys.argv[4], scroll_px=int(sys.argv[5]) if len(sys.argv)>5 else 440)
