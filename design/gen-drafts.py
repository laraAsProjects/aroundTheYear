import json, os, re, sys
# usage: python3 gen-drafts.py [project-dir]  (default: ./project next to this script)
# Writes the artboards and MERGES its boards/notes into the project's canvas.json:
# every other board and note (e.g. pen drawings) is kept as it is.
root = sys.argv[1] if len(sys.argv)>1 else os.path.dirname(os.path.abspath(__file__)) + '/project'
DRAFTS = {
 'A': dict(title='Draft A · fine lines', font='Pinyon Script', row='Draft A · fine lines',
   cfg=dict(nest=False, band=[150,248], fs=32, hs=1.15)),
 'B': dict(title='Draft B · growing rings', font='Italianno', row='Draft B · growing rings',
   cfg=dict(nest=True, band=[150,248], fs=40, hs=1.15)),
}
VIEWS = [
 ('year', dict(lvl='year', m=6, w=2), '{d} · year'),
 ('month', dict(lvl='month', m=6, w=0), '{d} · tap July'),
 ('week', dict(lvl='week', m=6, w=2), '{d} · tap 15–21'),
]
SUBS = {
 ('A','year'): 'The year. Tap a month to open its weeks.',
 ('A','month'): 'After tapping July: its weeks fill the whole circle.',
 ('A','week'): 'After tapping 15–21: the seven days fill the circle.',
 ('B','year'): 'The year. Tap a month to open its weeks around it.',
 ('B','month'): 'After tapping July: months shrink inward, weeks open outside.',
 ('B','week'): 'After tapping 15–21: weeks inside, the seven days outside.',
}
JS = r'''
const ML=[31,28,31,30,31,30,31,31,30,31,30,31];
const MN=['January','February','March','April','May','June','July','August','September','October','November','December'];
const MA=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
const PH={'0-14':2025,'1-3':2026,'2-21':2024,'3-9':2025,'4-17':2025,'5-24':2026,'6-6':2025,'6-19':2024,'6-27':2026,'7-2':2026,'8-12':2025,'9-30':2024,'11-23':2025};
const C=300, RAD=Math.PI/180;
const LINE='#b8975a', FINE='#d4c092', PAPER='#fffefb', CREAM='#fbf0d4', INK='#7a5d2a', NUM='#9c772f';
const SERIF="'Cormorant Garamond', serif";
const P=(r,a)=>[C+r*Math.sin(a*RAD), C-r*Math.cos(a*RAD)];
const F=n=>n.toFixed(1);
function sec(r0,r1,a0,a1){ if(a1-a0>359.8)a1=a0+359.8; const L=a1-a0>180?1:0; const [x0,y0]=P(r1,a0),[x1,y1]=P(r1,a1),[x2,y2]=P(r0,a1),[x3,y3]=P(r0,a0); return 'M'+F(x0)+' '+F(y0)+'A'+r1+' '+r1+' 0 '+L+' 1 '+F(x1)+' '+F(y1)+'L'+F(x2)+' '+F(y2)+'A'+r0+' '+r0+' 0 '+L+' 0 '+F(x3)+' '+F(y3)+'Z'; }
function chunks(m){ const n=ML[m], out=[]; for(let s=1;s<=n;s+=7){ out.push([s, Math.min(s+6,n)]); } return out; }
// house path spans y -63..31 in its own units: visual centre at y=-16
const houseY=hs=>F(C+16*hs);
class Component extends DCLogic {
  state = Object.assign({lvl:'year', m:6, w:2, ph:null}, CFG.init||{});
  renderVals(){
    const V=CFG, s=this.state, go=o=>()=>this.setState(o);
    const segs=[], up=[], dots=[];
    const ring=(items,r0,r1,o)=>{ const tot=items.reduce((a,b)=>a+b.n,0); let acc=0;
      items.forEach(it=>{ const a0=acc/tot*360; acc+=it.n; const a1=acc/tot*360; const mid=(a0+a1)/2;
        segs.push({d:sec(r0,r1,a0,a1), fill:it.sel?CREAM:(it.photo?'#fdf6e4':PAPER), stroke:o.faint?FINE:LINE, sw:it.sel?2.2:(o.faint?1:1.4), pick:it.pick});
        const fs=o.fs, fill=it.sel?INK:NUM, font=o.script?"'"+FONT+"', cursive":SERIF;
        const ty=it.sub?-fs*0.22:0;
        const [x,y]=P((r0+r1)/2, mid); up.push({x:F(x), y:F(y+ty), text:it.label, fs, font, fill});
        if(it.sub){ up.push({x:F(x), y:F(y+ty+fs*0.72), text:it.sub, fs:13, font:SERIF, fill:LINE}); }
      }); };
    // day dots sit ON the outer edge of the band
    const marks=(days,r)=>{ const n=days.length; days.forEach((dd,i)=>{ const a=(i+0.5)/n*360; const ph=PH[dd.m+'-'+dd.d];
      const [cx,cy]=P(r,a); dots.push({cx:F(cx),cy:F(cy),r:ph?4.4:(n>40?1.6:2.4),fill:(ph||n<=40)?LINE:FINE,pick:ph?go({ph:{m:dd.m,d:dd.d,y:ph}}):null}); }); };
    const dayList=ms=>{ const o=[]; ms.forEach(m=>{ for(let d=1;d<=ML[m];d++) o.push({m,d}); }); return o; };
    const hasPh=(m,a,b)=>{ for(let d=a;d<=b;d++) if(PH[m+'-'+d]) return true; return false; };
    const [b0,b1]=V.band;
    const months=sel=>MA.map((n,i)=>({n:ML[i], label:n, sel:sel===i, photo:hasPh(i,1,ML[i]), pick:go({lvl:'month', m:i, w:0})}));
    const weeks=(m,sel)=>chunks(m).map(([a,b],i)=>({n:b-a+1, label:a+'–'+b, sel:sel===i, photo:hasPh(m,a,b), pick:go({lvl:'week', w:i})}));
    let hs=V.hs, crumb='The year';
    if(s.lvl==='year'){ ring(months(-1),b0,b1,{fs:V.fs,script:true}); marks(dayList([0,1,2,3,4,5,6,7,8,9,10,11]),b1); }
    else if(s.lvl==='month'){
      crumb='The year  ›  '+MN[s.m];
      if(V.nest){ ring(months(s.m),92,140,{fs:24,script:true,faint:true}); ring(weeks(s.m,-1),160,b1,{fs:26}); hs=0.62; }
      else { ring(weeks(s.m,-1),b0,b1,{fs:28}); }
      marks(dayList([s.m]),b1);
    } else {
      const [a,b]=chunks(s.m)[s.w]; crumb='The year  ›  '+MN[s.m]+'  ›  '+a+'–'+b;
      const ds=[], dl=[]; for(let d=a;d<=b;d++){ const y=PH[s.m+'-'+d]; dl.push({m:s.m,d}); ds.push({n:1,label:String(d),sub:y?String(y):'',sel:!!y,pick:y?go({ph:{m:s.m,d,y}}):null}); }
      if(V.nest){ ring(weeks(s.m,s.w),92,140,{fs:16,faint:true}); ring(ds,160,b1,{fs:34}); hs=0.62; }
      else { ring(ds,b0,b1,{fs:34}); }
      marks(dl,b1);
    }
    const back = s.lvl==='week'?go({lvl:'month'}):go({lvl:'year'});
    const ph=s.ph;
    return { segs, up, dots, crumb, notYear:s.lvl!=='year', back,
      hs, hy:houseY(hs), ph:!!ph, phText: ph? ph.d+' '+MN[ph.m]+' '+ph.y : '', close:go({ph:null}) };
  }
}
'''
TPL = '''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>__TITLE__</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=__FONTQ__&amp;family=Cormorant+Garamond:ital,wght@0,400;0,500;1,400&amp;display=swap">
<style>
body{margin:0}
a{color:#9c772f}a:hover{color:#7a5d2a}
button:focus-visible{outline:2px solid #b8975a;outline-offset:2px}
</style>
</helmet>
<div style="position: relative; width: 640px; height: 800px; box-sizing: border-box; padding: 28px 28px 20px; background: #fcf9f3; color: #7a5d2a; font-family: 'Cormorant Garamond', Garamond, serif; display: flex; flex-direction: column; align-items: center; gap: 6px">
<h1 style="margin: 0; font-weight: 500; font-size: 30px; line-height: 1.1; color: #7a5d2a; align-self: flex-start">__TITLE__</h1>
<p style="margin: 0; font-size: 17px; line-height: 1.35; color: #8a6c36; align-self: flex-start">__SUB__</p>
<svg viewBox="0 0 600 600" width="560" height="560" role="img" aria-label="Year circle" style="display: block; margin-top: 4px">
<sc-for list="{{segs}}" as="s" hint-placeholder-count="0"><path d="{{s.d}}" fill="{{s.fill}}" stroke="{{s.stroke}}" stroke-width="{{s.sw}}" stroke-linejoin="round" onClick="{{s.pick}}" style="cursor: pointer"></path></sc-for>
<sc-for list="{{up}}" as="u" hint-placeholder-count="0"><text x="{{u.x}}" y="{{u.y}}" font-size="{{u.fs}}" fill="{{u.fill}}" font-family="{{u.font}}" text-anchor="middle" dominant-baseline="central" style="pointer-events: none">{{u.text}}</text></sc-for>
<sc-for list="{{dots}}" as="d" hint-placeholder-count="0"><circle cx="{{d.cx}}" cy="{{d.cy}}" r="{{d.r}}" fill="{{d.fill}}" onClick="{{d.pick}}"></circle></sc-for>
<g transform="translate(300 {{hy}}) scale({{hs}})" fill="none" stroke="#b8975a" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" style="pointer-events: none">
<path d="M-60 -16 L-1 -63 L1 -62 L60 -15"></path>
<path d="M-47 -26 L-46 31 M46 -26 L47 31"></path>
<path d="M27 -42 L27 -60 L37 -60 L37 -34"></path>
<path d="M-8 31 L-8 7 L8 7 L8 31"></path>
<path d="M-35 -10 L-19 -10 L-19 4 L-35 4 Z M-27 -10 L-27 4 M19 -10 L35 -10 L35 4 L19 4 Z M27 -10 L27 4"></path>
<path d="M-8 -38 L8 -38 L8 -26 L-8 -26 Z" stroke="#d4c092"></path>
<path d="M-72 31 C-40 30 -10 32 20 31 C40 30 60 31 74 31" stroke="#d4c092"></path>
</g>
</svg>
<div style="display: flex; align-items: center; justify-content: space-between; gap: 12px; width: 100%; min-height: 44px">
<span style="font-size: 17px; white-space: pre; color: #7a5d2a">{{crumb}}</span>
<sc-if value="{{notYear}}" hint-placeholder-val="{{false}}"><button onClick="{{back}}" style="min-height: 44px; padding: 0 18px; border: 1.5px solid #b08c45; border-radius: 22px; background: #fffefb; color: #7a5d2a; font: 17px 'Cormorant Garamond', serif; cursor: pointer">Back</button></sc-if>
</div>
<p style="margin: 0; font-size: 14px; color: #8a6c36; align-self: flex-start">Gold dots = sample photo days, made up for this draft.</p>
<sc-if value="{{ph}}" hint-placeholder-val="{{false}}">
<div style="position: absolute; inset: 0; background: rgba(252, 249, 242, 0.95); display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 18px">
<div style="width: 460px; height: 320px; background: #fffefb; box-shadow: 0 0 0 1.5px #b08c45, 0 0 0 9px #fffefb, 0 0 0 10px #e2d3ad, 0 12px 40px rgba(120, 90, 30, 0.18); display: flex; align-items: center; justify-content: center">
<svg viewBox="0 0 460 320" width="460" height="320" aria-hidden="true"><path d="M0 230 L90 120 L150 180 L240 70 L330 170 L380 130 L460 210" fill="none" stroke="#d4c092" stroke-width="1.5"></path><path d="M0 262 C120 250 300 270 460 258" fill="none" stroke="#d4c092" stroke-width="1.2"></path><text x="230" y="300" font-size="15" fill="#8a6c36" text-anchor="middle" font-family="'Cormorant Garamond', serif">photo from the house spot</text></svg>
</div>
<div style="font-family: '__FONT__', cursive; font-size: 38px; color: #7a5d2a">{{phText}}</div>
<button onClick="{{close}}" style="min-height: 44px; padding: 0 22px; border: 1.5px solid #b08c45; border-radius: 22px; background: #fffefb; color: #7a5d2a; font: 17px 'Cormorant Garamond', serif; cursor: pointer">Close</button>
</div>
</sc-if>
</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{"$preview":{"width":640,"height":800}}'>
__JS__
</script>
</body>
</html>
'''
boards={}; order=[]; notes={}
W,H,GX=640,800,80; ROW=[0, H+120+260]
OUTPUT={'D2'}   # what to write: 'AB', 'D1', 'D2' (A, B and D1 were dropped from the canvas on 17.12.2026)
for ri,(dk,d) in enumerate(DRAFTS.items() if 'AB' in OUTPUT else []):
    notes['row'+dk]=dict(x=0, y=ROW[ri]-260, text=d['row'], kind='title1', maxW=3*W+2*GX)
    for ci,(vk,init,bt) in enumerate(VIEWS):
        cfg=dict(d['cfg'], init=init)
        js = "const CFG=" + json.dumps(cfg) + ";\nconst FONT=" + json.dumps(d['font']) + ";\n" + JS
        html = (TPL.replace('__TITLE__', d['title']).replace('__SUB__', SUBS[(dk,vk)])
            .replace('__FONTQ__', d['font'].replace(' ', '+')).replace('__FONT__', d['font']).replace('__JS__', js))
        fn = 'Main.dc.html' if (dk,vk)==('A','year') else 'Draft'+dk+('' if vk=='year' else vk.capitalize())+'.dc.html'
        open(os.path.join(root, fn),'w').write(html)
        boards[fn]=dict(x=ci*(W+GX), y=ROW[ri], w=W, h=H, title=bt.format(d=dk), is_interactive=True)
        order.append(fn)

# ---------------- Draft D · month fans out (17.12.2026; D1/D2 round 2) ----------------
# The chosen month opens IN PLACE as a wider segment on a ring outside the
# year ring; a chosen part (1–10, 11–20, 21–last) fans out once more.
JS_D = r"""
const ML=[31,28,31,30,31,30,31,31,30,31,30,31];
const MN=['January','February','March','April','May','June','July','August','September','October','November','December'];
const MA=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
// sample photo days (made up); Feb, May and Sep have none on purpose, to show the "no photo" colour
const PH={'0-14':2025,'2-21':2024,'3-9':2025,'5-24':2026,'6-6':2025,'6-19':2024,'6-27':2026,'7-2':2026,'9-30':2024,'10-4':2025,'10-14':2024,'10-17':2026,'10-28':2025,'11-23':2025};
const C=300, RAD=Math.PI/180;
const LINE='#b8975a', FINE='#d4c092', INK='#7a5d2a', NUM='#9c772f';
// one colour rule on every level (months, parts, days):
const EMPTY='#fffefb', HAS='#faedcf', SEL='#f5e2b3', SELLINE='#a5803d', SELTXT=INK;   // white / light tint / deeper tint + gold outline
const SERIF="'Cormorant Garamond', serif";
const P=(r,a)=>[C+r*Math.sin(a*RAD), C-r*Math.cos(a*RAD)];
const F=n=>n.toFixed(1);
function sec(r0,r1,a0,a1){ if(a1-a0>359.8)a1=a0+359.8; const L=a1-a0>180?1:0; const [x0,y0]=P(r1,a0),[x1,y1]=P(r1,a1),[x2,y2]=P(r0,a1),[x3,y3]=P(r0,a0); return 'M'+F(x0)+' '+F(y0)+'A'+r1+' '+r1+' 0 '+L+' 1 '+F(x1)+' '+F(y1)+'L'+F(x2)+' '+F(y2)+'A'+r0+' '+r0+' 0 '+L+' 0 '+F(x3)+' '+F(y3)+'Z'; }
// a month in three parts: 1–10, 11–20, 21–last (no weeks: they differ every year)
const parts=m=>[[1,10],[11,20],[21,ML[m]]];
const YD=ML.reduce((a,b)=>a+b,0), MS=[]; ML.reduce((a,b,i)=>(MS[i]=a, a+b),0);
const mA=m=>[MS[m]/YD*360, (MS[m]+ML[m])/YD*360];
// radii per level (viewBox 600, centre 300). D1: year -> month in 3 parts -> part with its days.
// D2 (CFG.direct): year -> month opens straight to all its days (dcell degrees per day).
const LV = CFG.direct ? {
  year:{yr:[150,248], hs:1.25, yfs:40},
  month:{yr:[78,142], hs:0.62, yfs:25, ds:[172,292], dcell:8, dfs:26, dlr:266, dsr:238, dot:5.5}
} : {
  year:{yr:[150,248], hs:1.25, yfs:40},
  month:{yr:[92,158], hs:0.78, yfs:28, ms:[198,282], mspan:112, mfs:26, dot:5.5},
  part:{yr:[62,108], hs:0.52, yfs:19, ms:[132,190], mspan:112, mfs:18, dot:4.6, ps:[218,288], pcell:14}
};
class Component extends DCLogic {
  state = Object.assign({lvl:'year', m:10, p:1, ph:null}, CFG.init||{});
  renderVals(){
    const s=this.state, go=o=>()=>this.setState(o), L=LV[s.lvl];
    const segs=[], up=[], dots=[], hits=[];
    const hasPh=(m,a,b)=>{ for(let d=a;d<=b;d++) if(PH[m+'-'+d]) return true; return false; };
    const photo=(m,d)=>{ const y=PH[m+'-'+d]; return y?go({ph:{m,d,y}}):null; };
    // items over the angle span A0..A1, in proportion to n; labels stay upright
    const ring=(items,r0,r1,A0,A1,o)=>{ const tot=items.reduce((a,b)=>a+b.n,0); let acc=0; const out=[];
      items.forEach(it=>{ const a0=A0+acc/tot*(A1-A0); acc+=it.n; const a1=A0+acc/tot*(A1-A0); const mid=(a0+a1)/2; out.push([a0,a1]);
        segs.push({d:sec(r0,r1,a0,a1), fill:it.sel?SEL:(it.photo?HAS:EMPTY), stroke:it.sel?SELLINE:(o.faint?FINE:LINE), sw:it.sel?3:(o.faint?1:1.4), pick:it.pick});
        const fs=o.fs, font=o.script?"'"+FONT+"', cursive":SERIF, fill=it.sel?SELTXT:(it.photo?INK:NUM), ty=it.sub&&!o.lr?-fs*0.24:0;
        // long thin day cells (D2): number near the wide outer end, the year just inside it
        const [x,y]=P(o.lr||(r0+r1)/2, mid); up.push({x:F(x), y:F(y+ty), text:it.label, fs, font, fill});
        if(it.sub){ const [sx,sy]=o.sr?P(o.sr,mid):[x,y+ty+fs*0.78]; up.push({x:F(sx), y:F(sy), text:it.sub, fs:o.subfs||12, font:SERIF, fill:it.sel?SELTXT:INK}); }
      }); return out; };
    // day dots sit ON the outer edge of a band; photo days bigger and tappable.
    // o.all: also small dots for days without a photo (only in the year view)
    const marks=(days,r,A0,A1,o)=>{ const n=days.length; days.forEach((dd,i)=>{ const a=A0+(i+0.5)/n*(A1-A0); const pk=photo(dd.m,dd.d);
      if(!pk&&!o.all) return; const [cx,cy]=P(r,a); dots.push({cx:F(cx),cy:F(cy),r:pk?o.big:o.small,fill:pk?LINE:FINE,sw:pk?1.4:0});   // paper rim: visible on a dark (open) part too
      if(pk) hits.push({cx:F(cx),cy:F(cy),r:o.hit,pick:pk}); }); };
    const days=(m,a,b)=>{ const o=[]; for(let d=a;d<=b;d++) o.push({m,d}); return o; };
    const dayCells=(m,a,b)=>days(m,a,b).map(dd=>{ const y=PH[m+'-'+dd.d]; return {n:1,label:String(dd.d),sub:y?String(y):'',photo:!!y,pick:photo(m,dd.d)}; });
    const sel=s.lvl==='year'?-1:s.m;
    const months=MA.map((n,i)=>({n:ML[i], label:n, sel:sel===i, photo:hasPh(i,1,ML[i]), pick:sel===i&&s.lvl==='month'?go({lvl:'year'}):go({lvl:'month', m:i, p:1})}));
    const [y0,y1]=L.yr; ring(months,y0,y1,0,360,{fs:L.yfs,script:true,faint:s.lvl==='part'});
    let crumb='The year', back=null, bg=null;
    if(s.lvl==='year'){ const all=[]; for(let m=0;m<12;m++) all.push(...days(m,1,ML[m])); marks(all,y1,0,360,{all:true,big:4.4,small:1.6,hit:11}); }
    else if(CFG.direct){
      const m=s.m, [ma0,ma1]=mA(m), mid=(ma0+ma1)/2, span=L.dcell*ML[m], S0=mid-span/2, S1=mid+span/2, [r0,r1]=L.ds;
      ring(dayCells(m,1,ML[m]),r0,r1,S0,S1,{fs:L.dfs,subfs:12,lr:L.dlr,sr:L.dsr});   // no dots: the tinted cells show the photo days
      crumb='The year  ›  '+MN[m]; back=go({lvl:'year'}); bg=back;
    } else {
      const m=s.m, [ma0,ma1]=mA(m), mid=(ma0+ma1)/2, S0=mid-L.mspan/2, S1=mid+L.mspan/2, [r0,r1]=L.ms;
      const pl=parts(m).map(([a,b],i)=>({n:b-a+1, label:a+'–'+b, sel:s.lvl==='part'&&s.p===i, photo:hasPh(m,a,b), pick:s.lvl==='part'&&s.p===i?go({lvl:'month'}):go({lvl:'part', p:i})}));
      const pa=ring(pl,r0,r1,S0,S1,{fs:L.mfs});
      marks(days(m,1,ML[m]),r1,S0,S1,{big:L.dot,hit:13});
      crumb='The year  ›  '+MN[m]; back=go({lvl:'year'}); bg=back;
      if(s.lvl==='part'){
        const [a,b]=parts(m)[s.p], [pa0,pa1]=pa[s.p], pm=(pa0+pa1)/2, T0=pm-L.pcell*(b-a+1)/2, T1=pm+L.pcell*(b-a+1)/2, [q0,q1]=L.ps;
        ring(dayCells(m,a,b),q0,q1,T0,T1,{fs:25,subfs:12});
        crumb+='  ›  '+a+'–'+b; back=go({lvl:'month'}); bg=back;
      }
    }
    const hs=L.hs, ph=s.ph;
    return { segs, up, dots, hits, crumb, notYear:s.lvl!=='year', back, bg,
      hs, ph:!!ph, phText: ph? ph.d+' '+MN[ph.m]+' '+ph.y : '', close:go({ph:null}) };
  }
}
"""
_here=os.path.dirname(os.path.abspath(__file__))
# the house in the centre (17.12.2026: the pencil sketch was chosen): viewBox -100 -50 200 100, centred on 0,0
HOUSE_FILE='house-pencil.svg'   # or 'house-line.svg' (measured ink line)
_hp=os.path.join(_here,'..','data','house',HOUSE_FILE)  # the drawing lives only in gitignored data/, never in git
if not os.path.exists(_hp): _hp='/workspace/_public/2026-12_aroundTheYear/data/house/'+HOUSE_FILE
HOUSE=open(_hp).read()
def house_small(a):
    # the pencil sketch at circle size (17.12.2026): drop the faint construction lines, darker gold,
    # wider and less transparent strokes, so it reads at about 150-250 px wide. The large house keeps the file as it is.
    if 'stroke="#d4c092"' in a: return None
    a = a.replace('stroke="#b8975a"', 'stroke="#a5803d"')
    a = re.sub(r'stroke-width="([\d.]+)"', lambda m: 'stroke-width="%.2f"' % max(1.2, float(m.group(1)) * 1.5), a)
    a = re.sub(r'opacity="([\d.]+)"', lambda m: 'opacity="%.2f"' % min(1.0, float(m.group(1)) + 0.3), a)
    return a
def house_g():
    ps=re.findall(r'<path ([^>]*?)/?>', HOUSE)
    assert ps, 'no paths in '+_hp
    out=['<g transform="translate(300 300) scale({{hs}})" fill="none" stroke-linejoin="round" stroke-linecap="round" style="pointer-events: none">']
    for a in ps:
        a=house_small(a.strip())
        if a: out.append('<path %s vector-effect="non-scaling-stroke"></path>' % a)
    out.append('</g>')
    return '\n'.join(out)
SVG_D = ('<svg viewBox="0 0 600 600" width="560" height="560" role="img" aria-label="Year circle" style="display: block; margin-top: 4px">\n'
 '<rect x="0" y="0" width="600" height="600" fill="#fcf9f3" onClick="{{bg}}"></rect>\n'
 '<sc-for list="{{segs}}" as="s" hint-placeholder-count="0"><path d="{{s.d}}" fill="{{s.fill}}" stroke="{{s.stroke}}" stroke-width="{{s.sw}}" stroke-linejoin="round" onClick="{{s.pick}}" style="cursor: pointer"></path></sc-for>\n'
 '<sc-for list="{{up}}" as="u" hint-placeholder-count="0"><text x="{{u.x}}" y="{{u.y}}" font-size="{{u.fs}}" fill="{{u.fill}}" font-family="{{u.font}}" text-anchor="middle" dominant-baseline="central" style="pointer-events: none; font-variant-numeric: lining-nums">{{u.text}}</text></sc-for>\n'
 '<sc-for list="{{dots}}" as="d" hint-placeholder-count="0"><circle cx="{{d.cx}}" cy="{{d.cy}}" r="{{d.r}}" fill="{{d.fill}}" stroke="#fffefb" stroke-width="{{d.sw}}" style="pointer-events: none"></circle></sc-for>\n'
 '<sc-for list="{{hits}}" as="h" hint-placeholder-count="0"><circle cx="{{h.cx}}" cy="{{h.cy}}" r="{{h.r}}" fill="transparent" onClick="{{h.pick}}" style="cursor: pointer"></circle></sc-for>\n'
 + house_g() + '\n</svg>')
TPL_D = re.sub(r'<svg viewBox="0 0 600 600".*?</g>\n</svg>', lambda _: SVG_D, TPL, count=1, flags=re.S)
TPL_D = TPL_D.replace('Gold dots = sample photo days, made up for this draft.', 'Tinted = has a photo (sample days, made up; none in Feb, May, Sep). Gold outline = what is open.')
assert TPL_D != TPL and '{{hy}}' not in TPL_D and 'Year circle' in TPL_D
D_FONT='Italianno'
D_ROWS=[
 # (row note, title, x, y, direct, views)
 ('rowD', 'Draft D1 · month → 3 parts → days', 2240, 0, False, [   # D1, not written any more
  ('DraftD.dc.html', 'D · year', dict(lvl='year', m=10, p=1), 'The year. Tap a month: it fans out where it sits.'),
  ('DraftDMonth.dc.html', 'D · tap Nov', dict(lvl='month', m=10, p=1), 'After tapping Nov: it opens in place, in three parts. Gold days open their photo.'),
  ('DraftDPart.dc.html', 'D · tap 11–20', dict(lvl='part', m=10, p=1), 'After tapping 11–20: those days fan out once more, one by one.')]),
 ('rowD2', 'Draft D2 · month opens to all days', 0, 0, True, [
  # D2's year board becomes the canvas entry Main.dc.html once A/B/D1 are removed from the canvas;
  # until then it lives on the canvas as DraftD2.dc.html (publish this file under that name).
  ('Main.dc.html', 'D2 · year', dict(lvl='year', m=10), 'The year. Tap a month: it opens straight to all its days.'),
  ('DraftD2Nov.dc.html', 'D2 · tap Nov', dict(lvl='month', m=10), 'After tapping Nov: every day of it, where it sits. Tinted days open their photo.'),
  ('DraftD2Jul.dc.html', 'D2 · tap Jul', dict(lvl='month', m=6), 'After tapping Jul: the same at the bottom of the circle.')]),
]
D_TITLES={}   # note texts that changed since the first run: update them in canvas.json
for nk,rt,rx,ry,direct,views in D_ROWS:
    if ('D2' if direct else 'D1') not in OUTPUT: continue
    for ci,(fn,bt,init,sub) in enumerate(views):
        js = "const CFG=" + json.dumps(dict(init=init, direct=direct)) + ";\nconst FONT=" + json.dumps(D_FONT) + ";\n" + JS_D
        html = (TPL_D.replace('__TITLE__', rt).replace('__SUB__', sub)
            .replace('__FONTQ__', D_FONT).replace('__FONT__', D_FONT).replace('__JS__', js))
        open(os.path.join(root, fn),'w').write(html)
        boards[fn]=dict(x=rx+ci*(W+GX), y=ry, w=W, h=H, title=bt, is_interactive=True)
        order.append(fn)
    notes[nk]=dict(x=rx, y=ry-260, text=rt, kind='title1', maxW=3*W+2*GX)
    D_TITLES[nk]=rt

# merge into the existing canvas.json: add only boards/notes that are not there yet;
# every other key, board and note (pen drawings!) stays exactly as it is
cp=os.path.join(root,'canvas.json')
canvas=json.load(open(cp)) if os.path.exists(cp) else {}
cb=canvas.setdefault('boards',{}); cn=canvas.setdefault('notes',{})
co=canvas.setdefault('order',[]); cno=canvas.setdefault('noteOrder',[])
for fn,b in boards.items():
    if fn not in cb: cb[fn]=b
    if fn not in co: co.append(fn)
for k,n in notes.items():
    if k not in cn: cn[k]=n
    elif k in D_TITLES: cn[k]['text']=D_TITLES[k]   # renamed row title; position etc. stay as on the canvas
    if k not in cno: cno.insert(0,k)   # new titles go first (under the pen strokes); existing entries keep their lines
# same layout as the editor writes it ("v" first, other keys sorted, 2 spaces), so a diff shows only the new lines
srt=lambda o: {k:srt(o[k]) for k in sorted(o)} if isinstance(o,dict) else ([srt(x) for x in o] if isinstance(o,list) else o)
canvas=srt(canvas); canvas=dict([('v',canvas['v'])] if 'v' in canvas else [], **{k:v for k,v in canvas.items() if k!='v'})
open(cp,'w').write(json.dumps(canvas, indent=2, ensure_ascii=False, sort_keys=False).replace('\r','')+'\n')
print(order)
