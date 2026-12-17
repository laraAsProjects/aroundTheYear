import json, os, re, sys
# Photo view drafts for "Around the Year(s)" (17.12.2026).
# usage: python3 gen-photoview.py [project-dir]  (default: ./project next to this script)
# usage for the clean canvas: python3 gen-photoview.py <project-dir> --new-canvas
# Writes the photo-view artboards (PhotoOpening, PhotoOne, PhotoTwo) and the House board; see the
# canvas.json part at the end for how they get into the canvas.
root = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('--') else os.path.dirname(os.path.abspath(__file__)) + '/project'
# the house: the same file the circle drafts use (gen-drafts.py HOUSE_FILE), read at generation time
HOUSE_FILE = 'house-pencil.svg'
_hp = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'house', HOUSE_FILE)
if not os.path.exists(_hp): _hp = '/workspace/_public/2026-12_aroundTheYear/data/house/' + HOUSE_FILE
HOUSE_SVG = open(_hp).read()
HOUSE = re.findall(r'<path ([^>]*?)/?>', HOUSE_SVG)
assert HOUSE, 'no paths in ' + _hp

FONT = 'Italianno'
W, H, GX = 640, 800, 80

# ---------------------------------------------------------------- logic (shared)
# The circle is Draft D2 (year -> month opens to all days), simplified from gen-drafts.py.
# PH: photo days -> list of years. Nov 17 has two photos only in the two-photo board.
JS = r"""
const ML=[31,28,31,30,31,30,31,31,30,31,30,31];
const MN=['January','February','March','April','May','June','July','August','September','October','November','December'];
const MA=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
// sample photo days (made up, as in Draft D2); Nov 17 has two photos only on the two-photo board
const PH={'0-14':[2025],'2-21':[2024],'3-9':[2025],'5-24':[2026],'6-6':[2025],'6-19':[2024],'6-27':[2026],'7-2':[2026],'9-30':[2024],'10-4':[2025],'10-14':[2024],'10-17':CFG.two?[2024,2026]:[2026],'10-28':[2025],'11-23':[2025]};
// which placeholder picture a year gets (made up): snow or a clear autumn day
const SNOW={2024:true,2025:true,2026:false};
const C=300, RAD=Math.PI/180;
const LINE='#b8975a', FINE='#d4c092', INK='#7a5d2a', NUM='#9c772f';
// D2 colour rule: white = no photo, light cream = has a photo, deeper cream + gold outline = open
const EMPTY='#fffefb', HAS='#faedcf', SEL='#f5e2b3', SELLINE='#a5803d', SELTXT=INK;
const SERIF="'Cormorant Garamond', serif";
const P=(r,a)=>[C+r*Math.sin(a*RAD), C-r*Math.cos(a*RAD)];
const F=n=>n.toFixed(1);
function sec(r0,r1,a0,a1){ if(a1-a0>359.8)a1=a0+359.8; const L=a1-a0>180?1:0; const [x0,y0]=P(r1,a0),[x1,y1]=P(r1,a1),[x2,y2]=P(r0,a1),[x3,y3]=P(r0,a0); return 'M'+F(x0)+' '+F(y0)+'A'+r1+' '+r1+' 0 '+L+' 1 '+F(x1)+' '+F(y1)+'L'+F(x2)+' '+F(y2)+'A'+r0+' '+r0+' 0 '+L+' 0 '+F(x3)+' '+F(y3)+'Z'; }
const YD=ML.reduce((a,b)=>a+b,0), MS=[]; ML.reduce((a,b,i)=>(MS[i]=a, a+b),0);
const mA=m=>[MS[m]/YD*360, (MS[m]+ML[m])/YD*360];
// D2 radii (viewBox 600, centre 300): year -> month opens straight to all its days
const LV={ year:{yr:[150,248], hs:1.25, yfs:40},
  month:{yr:[78,142], hs:0.62, yfs:25, ds:[172,292], dcell:8, dfs:26, dlr:266, dsr:238} };
// the svg circle sits at x 40, y 126 in the 640x800 screen, 560 px for 600 units
const SX=40, SY=126, SK=560/600;
const toScreen=([x,y])=>[SX+x*SK-320, SY+y*SK-400];   // offset from the screen centre
// centre of a day cell in the month view
function dayA(m,d){ const L=LV.month, [ma0,ma1]=mA(m), mid=(ma0+ma1)/2, S0=mid-L.dcell*ML[m]/2; return S0+(d-0.5)*L.dcell; }
const dayPt=(m,d)=>P((LV.month.ds[0]+LV.month.ds[1])/2, dayA(m,d));
const rm=()=>typeof matchMedia==='function' && matchMedia('(prefers-reduced-motion: reduce)').matches;
const START=CFG.start? (()=>{ const [ox,oy]=toScreen(dayPt(10,CFG.start)); return {m:10,d:CFG.start,i:0,ox:F(ox),oy:F(oy)}; })() : null;

class Component extends DCLogic {
  state = {lvl:CFG.variant==='house'?'year':'month', m:10, ph:START, out:false, show:true};
  componentWillUnmount(){ clearTimeout(this._t); }
  openAt(m,d,pt){ const [ox,oy]=toScreen(pt); clearTimeout(this._t); this.setState({ph:{m,d,i:0,ox:F(ox),oy:F(oy)}, out:false}); }
  close(){ clearTimeout(this._t); if(rm()) return this.setState({ph:null,out:false});
    this.setState({out:true}); this._t=setTimeout(()=>this.setState({ph:null,out:false}),230); }
  pickYear(i,e){ const s=this.state; if(!s.ph) return;
    if(e && e.currentTarget && e.currentTarget.closest){ const ov=e.currentTarget.closest('[data-ov]'); const st=ov&&ov.querySelector('[data-strip]');
      if(st) st.scrollTo({left:i*480, behavior:rm()?'auto':'smooth'}); }
    this.setState({ph:Object.assign({},s.ph,{i})}); }
  circle(){
    const s=this.state, go=o=>()=>this.setState(o), L=LV[s.lvl];
    const segs=[], up=[], dots=[], hits=[];
    const hasPh=m=>{ for(let d=1;d<=ML[m];d++) if(PH[m+'-'+d]) return true; return false; };
    const ring=(items,r0,r1,A0,A1,o)=>{ const tot=items.reduce((a,b)=>a+b.n,0); let acc=0;
      items.forEach(it=>{ const a0=A0+acc/tot*(A1-A0); acc+=it.n; const a1=A0+acc/tot*(A1-A0); const mid=(a0+a1)/2;
        const pick = it.pd ? ()=>this.openAt(it.pd.m,it.pd.d,P((r0+r1)/2,mid)) : it.pick;
        segs.push({d:sec(r0,r1,a0,a1), fill:it.sel?SEL:(it.photo?HAS:EMPTY), stroke:it.sel?SELLINE:LINE, sw:it.sel?3:1.4, pick, cur:pick?'pointer':'default'});
        const fs=o.fs, font=o.script?"'"+FONT+"', cursive":SERIF, fill=it.sel?SELTXT:(it.photo?INK:NUM);
        const [x,y]=P(o.lr||(r0+r1)/2, mid); up.push({x:F(x), y:F(y), text:it.label, fs, font, fill});
        // the year(s) of the photo(s), one under the other towards the centre
        (it.subs||[]).forEach((t,j)=>{ const [sx,sy]=P(o.sr-j*16,mid); up.push({x:F(sx), y:F(sy), text:t, fs:12, font:SERIF, fill:INK}); });
      }); };
    // year view only: dots on the outer edge, photo days bigger and tappable (they open that month)
    const marks=(r)=>{ let n=0; for(let m=0;m<12;m++) for(let d=1;d<=ML[m];d++){ const a=(n+0.5)/YD*360; n++; const ys=PH[m+'-'+d]; const [cx,cy]=P(r,a);
      dots.push({cx:F(cx),cy:F(cy),r:ys?4.4:1.6,fill:ys?LINE:FINE,sw:ys?1.4:0});
      if(ys) hits.push({cx:F(cx),cy:F(cy),r:11,pick:go({lvl:'month',m})}); } };
    const sel=s.lvl==='year'?-1:s.m;
    const months=MA.map((n,i)=>({n:ML[i], label:n, sel:sel===i, photo:hasPh(i), pick:sel===i?go({lvl:'year'}):go({lvl:'month', m:i})}));
    const [y0,y1]=L.yr; ring(months,y0,y1,0,360,{fs:L.yfs,script:true});
    let crumb='The year';
    if(s.lvl==='year') marks(y1);
    else {
      const m=s.m, [ma0,ma1]=mA(m), mid=(ma0+ma1)/2, span=L.dcell*ML[m], S0=mid-span/2, S1=mid+span/2, [r0,r1]=L.ds;
      const cells=[]; for(let d=1;d<=ML[m];d++){ const ys=PH[m+'-'+d]; cells.push({n:1,label:String(d),subs:ys?ys.map(String):[],photo:!!ys,pd:ys?{m,d}:null}); }
      ring(cells,r0,r1,S0,S1,{fs:L.dfs,lr:L.dlr,sr:L.dsr});   // no dots: the tinted cells show the photo days
      crumb='The year  ›  '+MN[m];
    }
    return {segs, up, dots, hits, crumb, notYear:s.lvl!=='year', back:go({lvl:'year'}), hs:L.hs};
  }
  photoVals(ph){
    const ys=PH[ph.m+'-'+ph.d]||[2024], i=Math.min(ph.i||0, ys.length-1);
    const pics=ys.map(y=>({snow:!!SNOW[y], clear:!SNOW[y], y:String(y)}));
    return { phDate: ph.d+' '+MN[ph.m], phYear: String(ys[i]), many: ys.length>1, count: ys.length+' photos of this day',
      pics, one:[pics[i]], ox:ph.ox, oy:ph.oy,
      chips: ys.map((y,j)=>({y:String(y), pick:e=>this.pickYear(j,e), bg:j===i?SELLINE:'transparent', cur:j===i?'true':'false'})),
      hasPrev:i>0, hasNext:i<ys.length-1, prev:e=>this.pickYear(i-1,e), next:e=>this.pickYear(i+1,e),
      onStrip:e=>{ const t=e.currentTarget; if(!t) return; const j=Math.round(t.scrollLeft/480); const s=this.state; if(s.ph&&j!==s.ph.i&&j>=0&&j<ys.length) this.setState({ph:Object.assign({},s.ph,{i:j})}); } };
  }
  renderVals(){
    const s=this.state, c=this.circle();
    const v=Object.assign({}, c, { ph:!!s.ph, ovCls:s.out?'pv-out':'', close:()=>this.close() });
    if(s.ph) Object.assign(v, this.photoVals(s.ph));
    if(CFG.variant==='story'){
      // the three storyboard stages: tap -> growing -> open (static), plus a live replay
      const [ox,oy]=toScreen(dayPt(10,17)), [tx,ty]=dayPt(10,17);
      Object.assign(v, this.photoVals({m:10,d:17,i:0,ox:F(ox),oy:F(oy)}), {
        tapX:F(tx), tapY:F(ty), midX:F(ox*0.45), midY:F(oy*0.45),
        show:s.show && !!s.ph, replay:()=>{ clearTimeout(this._t); this.setState({show:false, ph:START, out:false}); this._t=setTimeout(()=>this.setState({show:true}),40); } });
      v.ph=!!s.ph;
    }
    return v;
  }
}
"""

# ---------------------------------------------------------------- markup pieces
def house_small(a):
    # the pencil sketch at circle size (17.12.2026): drop the faint construction lines, darker gold,
    # wider and less transparent strokes, so it reads at about 150-250 px wide. The large house keeps the file as it is.
    if 'stroke="#d4c092"' in a: return None
    a = a.replace('stroke="#b8975a"', 'stroke="#a5803d"')
    a = re.sub(r'stroke-width="([\d.]+)"', lambda m: 'stroke-width="%.2f"' % max(1.2, float(m.group(1)) * 1.5), a)
    a = re.sub(r'opacity="([\d.]+)"', lambda m: 'opacity="%.2f"' % min(1.0, float(m.group(1)) + 0.3), a)
    return a
def house_g(tf='translate(300 300) scale({{hs}})'):
    out = ['<g transform="%s" fill="none" stroke-linejoin="round" stroke-linecap="round" style="pointer-events: none">' % tf]
    for a in HOUSE:
        a = house_small(a.strip())
        if a: out.append('<path %s vector-effect="non-scaling-stroke"></path>' % a)
    out.append('</g>')
    return '\n'.join(out)

def circle_svg(interactive=True):
    pick = ' onClick="{{s.pick}}" style="cursor: {{s.cur}}"' if interactive else ''
    hit = ('<sc-for list="{{hits}}" as="h" hint-placeholder-count="0"><circle cx="{{h.cx}}" cy="{{h.cy}}" r="{{h.r}}" fill="transparent" onClick="{{h.pick}}" style="cursor: pointer"></circle></sc-for>\n' if interactive else '')
    return ('<svg viewBox="0 0 600 600" width="560" height="560" role="img" aria-label="Year circle" style="position: absolute; left: 40px; top: 126px; display: block">\n'
     '<sc-for list="{{segs}}" as="s" hint-placeholder-count="0"><path d="{{s.d}}" fill="{{s.fill}}" stroke="{{s.stroke}}" stroke-width="{{s.sw}}" stroke-linejoin="round"' + pick + '></path></sc-for>\n'
     '<sc-for list="{{up}}" as="u" hint-placeholder-count="0"><text x="{{u.x}}" y="{{u.y}}" font-size="{{u.fs}}" fill="{{u.fill}}" font-family="{{u.font}}" text-anchor="middle" dominant-baseline="central" style="pointer-events: none; font-variant-numeric: lining-nums">{{u.text}}</text></sc-for>\n'
     '<sc-for list="{{dots}}" as="d" hint-placeholder-count="0"><circle cx="{{d.cx}}" cy="{{d.cy}}" r="{{d.r}}" fill="{{d.fill}}" stroke="#fffefb" stroke-width="{{d.sw}}" style="pointer-events: none"></circle></sc-for>\n'
     + hit + house_g() + '\n__EXTRA__</svg>')

# placeholder picture, gold line art, 480x320: fjord, mountains, the house small on the shore.
# p.snow: first snow (caps, flakes, snow on the roof); p.clear: clear autumn day (sun, boat, birds)
PIC = '''<svg viewBox="0 0 480 320" width="100%" height="100%" aria-hidden="true" style="display: block" fill="none" stroke-linecap="round" stroke-linejoin="round">
<rect x="0" y="0" width="480" height="320" fill="#fffefb" stroke="none"></rect>
<path d="M0 142 L52 108 L96 124 L150 92 L196 112 L248 86 L300 110 L352 80 L410 104 L480 90" stroke="#e2d3ad" stroke-width="1.1"></path>
<path d="M0 170 L48 122 L80 140 L134 66 L180 118 L214 98 L250 130 L300 82 L336 110 L376 56 L424 112 L452 96 L480 118" stroke="#b8975a" stroke-width="1.6"></path>
<path d="M0 188 C120 183 360 192 480 185" stroke="#b8975a" stroke-width="1.2"></path>
<path d="M36 204 L104 204 M168 210 L262 210 M318 202 L414 202 M88 226 L196 226 M276 230 L362 230 M396 220 L452 220 M262 244 L330 244 M360 250 L440 250" stroke="#d4c092" stroke-width="1.1"></path>
<path d="M0 266 C70 254 140 250 232 256 C312 262 400 252 480 260" stroke="#b8975a" stroke-width="1.5"></path>
<path d="M86 258 L86 236 M142 236 L142 258 M80 238 L114 214 L148 238 M104 242 L114 232 L124 242 L124 258 M104 242 L104 258 M92 242 L99 242 L99 249 L92 249 Z M131 242 L138 242 L138 249 L131 249 Z M110 258 L110 250 L118 250 L118 258 M78 258 L152 258" stroke="#b8975a" stroke-width="1.4"></path>
<path d="M170 258 L182 220 L194 258 Z M196 258 L206 228 L216 258 Z M182 258 L182 264 M206 258 L206 264" stroke="#b8975a" stroke-width="1.3"></path>
<sc-if value="{{p.snow}}" hint-placeholder-val="{{true}}">
<path d="M122 82 L128 76 L134 82 L140 77 L146 84 M290 94 L295 88 L300 93 L306 88 L311 95 M364 70 L370 63 L376 69 L382 63 L388 72 M40 132 L48 124 L56 131" stroke="#b8975a" stroke-width="1.1"></path>
<path d="M82 234 L114 211 L146 234 M172 250 L182 230 L192 250 M198 252 L206 236 L214 252" stroke="#d4c092" stroke-width="2.2"></path>
<g fill="#d4c092" stroke="none"><circle cx="40" cy="40" r="1.8"></circle><circle cx="92" cy="72" r="1.5"></circle><circle cx="160" cy="34" r="1.9"></circle><circle cx="214" cy="60" r="1.5"></circle><circle cx="262" cy="28" r="1.8"></circle><circle cx="318" cy="52" r="1.5"></circle><circle cx="402" cy="30" r="1.9"></circle><circle cx="446" cy="62" r="1.5"></circle><circle cx="240" cy="160" r="1.4"></circle><circle cx="300" cy="170" r="1.5"></circle><circle cx="430" cy="156" r="1.4"></circle><circle cx="24" cy="292" r="1.5"></circle><circle cx="260" cy="290" r="1.6"></circle><circle cx="440" cy="288" r="1.4"></circle></g>
</sc-if>
<sc-if value="{{p.clear}}" hint-placeholder-val="{{false}}">
<circle cx="412" cy="46" r="17" stroke="#b8975a" stroke-width="1.4"></circle>
<path d="M412 18 L412 12 M412 74 L412 80 M384 46 L378 46 M440 46 L446 46 M392 26 L388 22 M432 26 L436 22 M392 66 L388 70 M432 66 L436 70" stroke="#d4c092" stroke-width="1.2"></path>
<path d="M300 222 L340 222 L333 230 L307 230 Z M320 222 L320 196 L336 219 M320 200 L306 219" stroke="#b8975a" stroke-width="1.3"></path>
<path d="M196 56 Q202 50 208 56 Q214 50 220 56 M232 72 Q237 67 242 72 Q247 67 252 72" stroke="#b8975a" stroke-width="1.2"></path>
<path d="M236 258 C238 246 236 236 238 226 M238 238 C244 232 250 232 254 228 M237 246 C231 240 226 240 222 236" stroke="#b8975a" stroke-width="1.2"></path>
</sc-if>
<text x="466" y="304" text-anchor="end" font-size="13" font-style="italic" fill="#8a6c36" stroke="none" font-family="'Cormorant Garamond', serif">placeholder · the real photo goes here</text>
</svg>'''

FRAME_SHADOW = '0 0 0 1.5px #b08c45, 0 0 0 9px #fffefb, 0 0 0 10px #e2d3ad, 0 12px 40px rgba(120, 90, 30, 0.18)'
BTN = 'min-height: 44px; padding: 0 22px; border: 1.5px solid #b08c45; border-radius: 22px; background: #fffefb; color: #7a5d2a; font: 17px \'Cormorant Garamond\', serif; cursor: pointer'

CAPTION = ('<div class="pv-cap" style="display: flex; flex-direction: column; align-items: center; gap: 2px; line-height: 1">\n'
 '<div style="font-family: \'Italianno\', cursive; font-size: 50px; color: #7a5d2a; line-height: 1">{{phDate}}</div>\n'
 '<div style="font-size: 21px; font-weight: 500; letter-spacing: 0.14em; color: #8a6c36; font-variant-numeric: lining-nums">{{phYear}}</div>\n'
 '</div>')
CLOSE = '<button onClick="{{close}}" style="' + BTN + '; pointer-events: auto">Close</button>'

def frame_one(extra_style=''):
    return ('<div style="width: 480px; height: 320px; background: #fffefb; box-shadow: ' + FRAME_SHADOW + '; pointer-events: auto' + extra_style + '">\n'
            '<sc-for list="{{one}}" as="p" hint-placeholder-count="1">' + PIC + '</sc-for>\n</div>')

def overlay(body):
    # veil = a real button (tap outside closes); the column grows from the tapped day (--dx/--dy)
    return ('<sc-if value="{{ph}}" hint-placeholder-val="{{false}}">\n'
     '<div data-ov="1" class="{{ovCls}}" style="position: absolute; inset: 0; display: flex; align-items: center; justify-content: center">\n'
     '<button class="pv-veil" aria-label="Close photo" onClick="{{close}}" style="position: absolute; inset: 0; width: 100%; height: 100%; border: 0; padding: 0; margin: 0; background: rgba(252, 249, 243, 0.94); cursor: pointer"></button>\n'
     '<div class="pv-col" style="--dx: {{ox}}px; --dy: {{oy}}px; position: relative; display: flex; flex-direction: column; align-items: center; gap: 24px; pointer-events: none">\n'
     + body + '\n</div>\n</div>\n</sc-if>')

ONE_BODY = frame_one() + '\n' + CAPTION + '\n' + CLOSE

CHEV = lambda d: '<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" fill="none" stroke="#7a5d2a" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="%s"></path></svg>' % d
ARROW = 'position: absolute; top: 138px; width: 44px; height: 44px; border-radius: 22px; border: 1.5px solid #b08c45; background: rgba(255, 254, 251, 0.92); display: flex; align-items: center; justify-content: center; padding: 0; cursor: pointer'
SWIPE_BODY = ('<div style="position: relative; width: 480px; height: 320px; background: #fffefb; box-shadow: ' + FRAME_SHADOW + '; pointer-events: auto">\n'
 '<div data-strip="1" class="pv-strip" onScroll="{{onStrip}}" style="display: flex; width: 480px; height: 320px; overflow-x: auto; overflow-y: hidden; scroll-snap-type: x mandatory; overscroll-behavior-x: contain">\n'
 '<sc-for list="{{pics}}" as="p" hint-placeholder-count="2"><div style="flex: 0 0 480px; height: 320px; scroll-snap-align: center">' + PIC + '</div></sc-for>\n'
 '</div>\n'
 '<sc-if value="{{hasPrev}}" hint-placeholder-val="{{false}}"><button aria-label="Earlier photo" onClick="{{prev}}" style="' + ARROW + '; left: 10px">' + CHEV('M15 5 L8 12 L15 19') + '</button></sc-if>\n'
 '<sc-if value="{{hasNext}}" hint-placeholder-val="{{true}}"><button aria-label="Later photo" onClick="{{next}}" style="' + ARROW + '; right: 10px">' + CHEV('M9 5 L16 12 L9 19') + '</button></sc-if>\n'
 '</div>\n'
 + CAPTION + '\n'
 '<div style="display: flex; flex-direction: column; align-items: center; gap: 0; pointer-events: auto">\n'
 '<div role="group" aria-label="{{count}}" style="display: flex; gap: 0">\n'
 '<sc-for list="{{chips}}" as="c" hint-placeholder-count="2"><button onClick="{{c.pick}}" aria-pressed="{{c.cur}}" aria-label="Photo from {{c.y}}" style="width: 44px; height: 44px; padding: 0; border: 0; background: transparent; display: flex; align-items: center; justify-content: center; cursor: pointer"><span style="display: block; width: 11px; height: 11px; border-radius: 50%; box-sizing: border-box; border: 1.5px solid #a5803d; background: {{c.bg}}"></span></button></sc-for>\n'
 '</div>\n'
 '<span style="font-size: 15px; font-style: italic; color: #8a6c36">{{count}} · swipe, or tap the arrow or a dot</span>\n'
 '</div>\n'
 + CLOSE)
STYLE = '''body{margin:0}
a{color:#9c772f}a:hover{color:#7a5d2a}
button:focus-visible{outline:2px solid #b8975a;outline-offset:2px}
.pv-strip{scrollbar-width:none}.pv-strip::-webkit-scrollbar{display:none}
@keyframes pvGrow{from{transform:translate(var(--dx),var(--dy)) scale(.05);opacity:.3}55%{opacity:1}to{transform:none;opacity:1}}
@keyframes pvShrink{to{transform:translate(var(--dx),var(--dy)) scale(.05);opacity:0}}
@keyframes pvFade{from{opacity:0}}
@keyframes pvFadeOut{to{opacity:0}}
@keyframes pvRipple{from{transform:scale(.4);opacity:1}to{transform:scale(1.6);opacity:0}}
.pv-col{animation:pvGrow .48s cubic-bezier(.2,.8,.25,1)}
.pv-cap{animation:pvFade .3s .3s ease-out backwards}
.pv-veil{animation:pvFade .3s ease-out}
.pv-out .pv-col{animation:pvShrink .22s ease-in forwards}
.pv-out .pv-veil{animation:pvFadeOut .22s ease-in forwards}
.pv-pic{transition:opacity .35s ease}
@media (prefers-reduced-motion: reduce){.pv-col,.pv-cap,.pv-veil,.pv-out .pv-col,.pv-out .pv-veil{animation:none}.pv-pic{transition:none}}'''

HEAD = '''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>__TITLE__</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Italianno&amp;family=Cormorant+Garamond:ital,wght@0,400;0,500;1,400&amp;display=swap">
<style>
''' + STYLE + '''
</style>
</helmet>
'''
FOOT = '''
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{"$preview":{"width":640,"height":800}}'>
__JS__
</script>
</body>
</html>
'''
ROOT = 'position: relative; width: 640px; height: 800px; box-sizing: border-box; overflow: hidden; background: #fcf9f3; color: #7a5d2a; font-family: \'Cormorant Garamond\', Garamond, serif'
HEADER = ('<div style="position: absolute; left: 28px; right: 28px; top: 28px; height: 92px; display: flex; flex-direction: column; gap: 6px">\n'
 '<h1 style="margin: 0; font-weight: 500; font-size: 30px; line-height: 1.1; color: #7a5d2a">__TITLE__</h1>\n'
 '<p style="margin: 0; font-size: 17px; line-height: 1.35; color: #8a6c36">__SUB__</p>\n</div>')
FOOTBAR = ('<div style="position: absolute; left: 28px; right: 28px; top: 694px; display: flex; align-items: center; justify-content: space-between; gap: 12px; min-height: 44px">\n'
 '<span style="font-size: 17px; white-space: pre; color: #7a5d2a">{{crumb}}</span>\n'
 '<sc-if value="{{notYear}}" hint-placeholder-val="{{true}}"><button onClick="{{back}}" style="' + BTN + '">Back</button></sc-if>\n</div>\n'
 '<p style="position: absolute; left: 28px; right: 28px; top: 750px; margin: 0; font-size: 14px; color: #8a6c36">__NOTE__</p>')

def circle_board(title, sub, note, body):
    return (HEAD.replace('__TITLE__', title) + '<div style="' + ROOT + '">\n' + HEADER.replace('__TITLE__', title).replace('__SUB__', sub) + '\n'
            + circle_svg().replace('__EXTRA__', '') + '\n' + FOOTBAR.replace('__NOTE__', note) + '\n' + overlay(body) + '\n</div>' + FOOT)

# ---------------------------------------------------------------- storyboard board
def screen(scale, inner, extra_svg=''):
    # a 640x800 phone screen drawn at a smaller scale (stage of the storyboard)
    w, h = round(640 * scale), round(800 * scale)
    return ('<div style="position: relative; width: %dpx; height: %dpx; overflow: hidden; border-radius: 14px; box-shadow: 0 0 0 1.5px #d4c092; background: #fcf9f3">\n'
            '<div style="position: absolute; left: 0; top: 0; width: 640px; height: 800px; transform: scale(%s); transform-origin: 0 0">\n'
            '<div style="position: absolute; left: 28px; top: 60px; font-size: 26px; white-space: pre; color: #7a5d2a">{{crumb}}</div>\n'
            % (w, h, scale) + circle_svg(False).replace('__EXTRA__', extra_svg) + '\n' + inner + '\n</div>\n</div>')

RIPPLE = ('<circle cx="{{tapX}}" cy="{{tapY}}" r="30" fill="none" stroke="#a5803d" stroke-width="7"></circle>'
          '<circle cx="{{tapX}}" cy="{{tapY}}" r="50" fill="none" stroke="#d4c092" stroke-width="4"></circle>')
VEIL = '<div style="position: absolute; inset: 0; background: rgba(252, 249, 243, %s)"></div>'
COL = '<div style="position: absolute; inset: 0; display: flex; align-items: center; justify-content: center">\n<div style="%s display: flex; flex-direction: column; align-items: center; gap: 16px">\n%s\n</div>\n</div>'
STATIC_BODY = frame_one() + '\n' + CAPTION.replace('class="pv-cap" ', '') + '\n<span style="' + BTN + '; display: inline-flex; align-items: center">Close</span>'
STAGE1 = screen(0.275, '', RIPPLE)
STAGE2 = screen(0.275, (VEIL % '0.7') + COL % ('transform: translate({{midX}}px, {{midY}}px) scale(0.5);', frame_one()), RIPPLE)
STAGE3 = screen(0.275, (VEIL % '0.94') + COL % ('', STATIC_BODY))
LIVE = screen(0.4375, overlay(ONE_BODY))
LABEL = '<div style="display: flex; flex-direction: column; gap: 2px; width: 176px"><span style="font-size: 18px; font-weight: 500; color: #7a5d2a">%s</span><span style="font-size: 15px; line-height: 1.3; color: #8a6c36">%s</span></div>'
def stage(n, scr, t, d):
    return '<div style="display: flex; flex-direction: column; gap: 10px">\n' + scr + '\n' + LABEL % (t, d) + '\n</div>'
STORY = (HEAD.replace('__TITLE__', 'Photo · opening') + '<div style="' + ROOT + '; padding: 28px; display: flex; flex-direction: column; gap: 18px">\n'
 '<div style="display: flex; flex-direction: column; gap: 6px">\n<h1 style="margin: 0; font-weight: 500; font-size: 30px; line-height: 1.1; color: #7a5d2a">Photo · opening</h1>\n'
 '<p style="margin: 0; font-size: 17px; line-height: 1.35; color: #8a6c36">Tap a tinted day: its photo grows out of it into a gold frame.</p>\n</div>\n'
 '<div style="display: flex; gap: 28px">\n'
 + stage(1, STAGE1, '1 · tap', 'Tap 17 Nov (a tinted day).') + '\n'
 + stage(2, STAGE2, '2 · grows', 'The frame grows from the day, the circle fades back.') + '\n'
 + stage(3, STAGE3, '3 · open', 'Frame in the middle, date and year below.') + '\n'
 '</div>\n'
 '<div style="display: flex; gap: 24px; align-items: flex-start">\n' + LIVE + '\n'
 '<div style="display: flex; flex-direction: column; gap: 12px; flex: 1; min-width: 0">\n'
 '<span style="font-size: 18px; font-weight: 500; color: #7a5d2a">Live</span>\n'
 '<p style="margin: 0; font-size: 16px; line-height: 1.4; color: #8a6c36">Grow: 0.5 s, soft ease-out; the date fades in at the end.</p>\n'
 '<p style="margin: 0; font-size: 16px; line-height: 1.4; color: #8a6c36">Close or tap outside: it shrinks back into the day (0.2 s). The circle is still where you were.</p>\n'
 '<p style="margin: 0; font-size: 16px; line-height: 1.4; color: #8a6c36">With “reduce motion” on: the photo simply appears.</p>\n'
 '<button onClick="{{replay}}" style="' + BTN + '; align-self: flex-start">Replay</button>\n'
 '</div>\n</div>\n</div>' + FOOT)
# the live mini only shows when "show" is on (Replay remounts it so the animation runs again)
STORY = STORY.replace(overlay(ONE_BODY), overlay(ONE_BODY).replace('<sc-if value="{{ph}}"', '<sc-if value="{{show}}"', 1))

# ---------------------------------------------------------------- house board
HOUSE_BIG = ('<svg viewBox="-100 -50 200 100" width="584" height="292" role="img" aria-label="The house, front view, pencil sketch" style="position: absolute; left: 28px; top: 120px; display: block" fill="none" stroke-linejoin="round" stroke-linecap="round">\n'
 + '\n'.join('<path %s></path>' % a.strip() for a in HOUSE) + '\n</svg>')
HOUSE_RING = circle_svg(False).replace('__EXTRA__', '').replace('width="560" height="560"', 'width="330" height="330"').replace('left: 40px; top: 126px', 'left: 155px; top: 408px')
HOUSE_BOARD = (HEAD.replace('__TITLE__', 'House · pencil sketch') + '<div style="' + ROOT + '">\n'
 + HEADER.replace('__TITLE__', 'House · pencil sketch').replace('__SUB__', 'The architect’s pencil sketch, large, and as it sits inside the year ring.') + '\n'
 + HOUSE_BIG + '\n' + HOUSE_RING + '\n'
 '<p style="position: absolute; left: 28px; right: 28px; top: 750px; margin: 0; font-size: 14px; color: #8a6c36">Drawn from design/house/' + HOUSE_FILE + ' (the same file the circle boards use).</p>\n'
 '</div>' + FOOT)

# ---------------------------------------------------------------- boards
NOTE = 'Tinted = has a photo (sample days, made up). The pictures are placeholders.'
ROWS = [
 # (note id, row title, y, boards: (file, board title, html, cfg))
 ('rowPhoto', 'Photo view', 1180, [
  ('PhotoOpening.dc.html', 'Photo · opening', STORY, dict(variant='story', two=False, start=17)),
  ('PhotoOne.dc.html', 'Photo · one photo', circle_board('Photo · one photo',
     'Opens on 17 Nov. Close (or tap outside) to go back, then tap 4, 14, 17 or 28 to see it grow from the day.', NOTE, ONE_BODY),
     dict(variant='one', two=False, start=17)),
  ('PhotoTwo.dc.html', 'Photo · two photos', circle_board('Photo · two photos',
     '17 Nov has photos from 2024 and 2026 (both years show on the day): swipe sideways or use the arrows.', NOTE, SWIPE_BODY),
     dict(variant='swipe', two=True, start=17))]),
 ('rowHouse', 'House', 2360, [
  ('House.dc.html', 'House · pencil sketch', HOUSE_BOARD, dict(variant='house', two=False, start=0))]),
]
os.makedirs(root, exist_ok=True)
for _, _, _, bl in ROWS:
    for fn, bt, html, cfg in bl:
        js = 'const CFG=' + json.dumps(cfg) + ';\nconst FONT=' + json.dumps(FONT) + ';\n' + JS
        open(os.path.join(root, fn), 'w').write(html.replace('__JS__', js))

# ---------------------------------------------------------------- canvas.json
# --new-canvas: also write the D2 circle boards (from gen-drafts.py, run into a temp folder) and a
# fresh canvas.json with three rows. Without it: merge only this file's boards and row titles into an
# existing canvas.json, keeping every other key, board and note as it is.
cp = os.path.join(root, 'canvas.json')
CIRCLE = [('Main.dc.html', 'D2 · year'), ('DraftD2Nov.dc.html', 'D2 · tap Nov'), ('DraftD2Jul.dc.html', 'D2 · tap Jul')]
if '--new-canvas' in sys.argv:
    import subprocess, tempfile, shutil, datetime
    gd = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gen-drafts.py')
    if not os.path.exists(gd): gd = '/workspace/_public/2026-12_aroundTheYear/design/gen-drafts.py'
    with tempfile.TemporaryDirectory() as td:
        subprocess.run([sys.executable, gd, td], check=True, stdout=subprocess.DEVNULL)
        for fn, _ in CIRCLE: shutil.copy(os.path.join(td, fn), os.path.join(root, fn))
    canvas = {'v': 3, 'createdOnFiles': {'v': 1, 'at': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')},
              'title': 'Around the Year – design', 'launch': {'view': 'canvas'}, 'pages': [], 'boards': {}, 'order': [],
              'notes': {'rowCircle': dict(x=0, y=-260, text='Circle (D2)', kind='title1', maxW=3 * W + 2 * GX)}, 'designSystems': []}
    for ci, (fn, bt) in enumerate(CIRCLE):
        canvas['boards'][fn] = dict(x=ci * (W + GX), y=0, w=W, h=H, title=bt, is_interactive=True); canvas['order'].append(fn)
    raw = ''
else:
    raw = open(cp).read() if os.path.exists(cp) else ''
    canvas = json.loads(raw) if raw else {}
cb = canvas.setdefault('boards', {}); cn = canvas.setdefault('notes', {}); co = canvas.setdefault('order', [])
for nk, rt, ry, bl in ROWS:
    for ci, (fn, bt, _, cfg) in enumerate(bl):
        if fn not in cb: cb[fn] = dict(x=ci * (W + GX), y=ry, w=W, h=H, title=bt, **({} if cfg['variant'] == 'house' else {'is_interactive': True}))
        if fn not in co: co.append(fn)
    if nk not in cn: cn[nk] = dict(x=0, y=ry - 260, text=rt, kind='title1', maxW=len(bl) * W + (len(bl) - 1) * GX)
    if 'noteOrder' in canvas and nk not in canvas['noteOrder']: canvas['noteOrder'].insert(0, nk)
if raw:   # keep the editor's layout ("v" first, other keys sorted, 2 spaces)
    srt = lambda o: {k: srt(o[k]) for k in sorted(o)} if isinstance(o, dict) else ([srt(x) for x in o] if isinstance(o, list) else o)
    canvas = srt(canvas); canvas = dict([('v', canvas['v'])] if 'v' in canvas else [], **{k: v for k, v in canvas.items() if k != 'v'})
open(cp, 'w').write(json.dumps(canvas, indent=2, ensure_ascii=False) + ('\n' if (raw.endswith('\n') or not raw) else ''))
print(canvas['order'])
