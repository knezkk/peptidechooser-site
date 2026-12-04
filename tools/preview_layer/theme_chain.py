"""Peptide-chain theme (v89): writes the block between markers in preview.css."""
import math,random,urllib.parse,re
import os; P=os.path.join(os.path.dirname(os.path.abspath(__file__)),'preview.css')
def uri(svg): return "url(\"data:image/svg+xml,"+urllib.parse.quote(svg)+"\")"
pal=['#0B5CAD','#3B82C4','#14B8A6','#7DD3FC','#0E7490','#93C5FD']
def chain(x0,x1,yc,amp,per,N,seed,op=1,scale=1):
  random.seed(seed); pts=[(x0+i/(N-1)*(x1-x0), yc(i/(N-1))+amp*math.sin(i/(N-1)*math.pi*per)) for i in range(N)]
  s=''
  for i,(x,y) in enumerate(pts):
    if i: px,py=pts[i-1]; s+=f'<line x1="{px:.0f}" y1="{py:.0f}" x2="{x:.0f}" y2="{y:.0f}" stroke="#B7D3EE" stroke-width="{4*scale:.1f}"/>'
  for i,(x,y) in enumerate(pts):
    r=random.choice([14,18,22,26,30])*scale; c=pal[i%len(pal)]
    if i%4==3: s+=f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r:.0f}" fill="#fff" stroke="{c}" stroke-width="{4*scale:.1f}"/>'
    else: s+=f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r:.0f}" fill="{c}" fill-opacity=".9"/><circle cx="{x-r*.3:.0f}" cy="{y-r*.35:.0f}" r="{r*.28:.0f}" fill="#fff" fill-opacity=".45"/>'
    if i%5==2:
      bx,by=x+random.choice([-1,1])*60*scale,y+70*scale; s+=f'<line x1="{x:.0f}" y1="{y:.0f}" x2="{bx:.0f}" y2="{by:.0f}" stroke="#B7D3EE" stroke-width="3"/><circle cx="{bx:.0f}" cy="{by:.0f}" r="{10*scale:.0f}" fill="#C7E7F9"/>'
  return f'<g opacity="{op}">{s}</g>'
svg=lambda w,h,b:f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{b}</svg>'
HERO=svg(1600,980,chain(640,1640,lambda t:170,95,2.2,22,7)+chain(-60,1660,lambda t:520+120*t,110,1.4,34,9,op=.55,scale=.85))
TOP=svg(1000,360,chain(60,1040,lambda t:150+40*t,80,1.8,16,7,op=.42,scale=.8))
def vchain(seed,op):
  random.seed(seed); N=18; pts=[(80+38*math.sin(i/(N-1)*math.pi*2.4), 30+i*52) for i in range(N)]
  o=''
  for i,(x,y) in enumerate(pts):
    if i: px,py=pts[i-1]; o+=f'<line x1="{px:.0f}" y1="{py:.0f}" x2="{x:.0f}" y2="{y:.0f}" stroke="#B7D3EE" stroke-width="3"/>'
  for i,(x,y) in enumerate(pts):
    r=random.choice([9,11,13,16,18]); c=pal[i%len(pal)]
    o+=(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="#fff" stroke="{c}" stroke-width="3"/>' if i%4==3 else f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="{c}" fill-opacity=".9"/><circle cx="{x-r*.3:.0f}" cy="{y-r*.35:.0f}" r="{r*.28:.0f}" fill="#fff" fill-opacity=".45"/>')
  return svg(160,940,f'<g opacity="{op}">{o}</g>')
SIDE_R=vchain(7,.55); SIDE_L=vchain(12,.35)
CORNER=svg(900,420,chain(80,940,lambda t:120+160*t,70,1.6,14,4,op=.35,scale=.8))
TILE='<svg xmlns="http://www.w3.org/2000/svg" width="260" height="200" viewBox="0 0 260 200"><g fill="none" stroke="#0B5CAD" stroke-opacity=".06" stroke-width="2"><path d="M20 60 L70 40 L120 70 L170 50"/><path d="M150 150 L200 130 L245 160"/></g><g fill="#0B5CAD" fill-opacity=".05"><circle cx="20" cy="60" r="9"/><circle cx="70" cy="40" r="7"/><circle cx="120" cy="70" r="10"/><circle cx="170" cy="50" r="6"/><circle cx="150" cy="150" r="7"/><circle cx="200" cy="130" r="10"/><circle cx="245" cy="160" r="6"/></g></svg>'
SH='0 1px 2px rgba(15,29,43,.05),0 14px 36px rgba(11,92,173,.08)'
CARDS='.tbl-wrap,.pt-table,.pl-table,.pp-ft,.cv-tw,.sp-alts,.fw-card,.ab-card,.ab-check,.faq-item,.lx-card,.lg-answer,.lg-next,.pt-side'
css=f"""/* v89 theme: peptide chain (BEGIN) */
body{{background:{uri(TILE)} 0 0/260px 200px repeat,linear-gradient(180deg,#EAF3FB 0,#F3F8FD 520px,#F1F6FC 100%)!important;background-attachment:scroll!important}}
.site-head{{position:relative;z-index:60;background:rgba(255,255,255,.82)!important;backdrop-filter:saturate(1.3) blur(10px);-webkit-backdrop-filter:saturate(1.3) blur(10px);border-bottom-color:#DCE7F2!important}}
{CARDS}{{background-color:#fff;border-color:#DCE7F2!important;box-shadow:{SH}!important}}
.tbl-wrap,.pt-table,.pl-table,.pp-ft,.cv-tw{{border-radius:18px!important;overflow:hidden}}
.pt-side{{border-radius:16px;padding:16px 16px 8px}}
.pt-cue{{background-image:linear-gradient(rgba(255,255,255,0),#fff 55%)!important}}
.pt-head,.pt-group,.pl-head,.pp-fgh{{background:linear-gradient(180deg,#F3F8FD,#EDF4FB)!important}}
.pt-band:not(.pt-band-top){{background:linear-gradient(90deg,#0F1D2B 0%,#12324A 100%)!important}}
.pt-band-top{{background:linear-gradient(90deg,#E3F4EA 0%,#E6F1FB 100%)!important}}
.pv-buy.pv-buy-aff{{background:linear-gradient(180deg,#139160 0%,#0E7C4F 100%)!important;color:#fff!important;box-shadow:0 1px 0 rgba(255,255,255,.18) inset,0 4px 12px rgba(14,124,79,.22)}}
.pv-buy.pv-buy-aff:hover{{background:linear-gradient(180deg,#0E7C4F 0%,#0B6A43 100%)!important}}
.pv-buy:not(.pv-buy-aff){{background:#fff!important;color:#0F1D2B!important;border-color:#0F1D2B!important;box-shadow:none}}
.pv-buy:not(.pv-buy-aff):hover{{background:#EEF4FA!important}}
.pv-buy{{white-space:normal!important;line-height:1.2;padding-top:6px;padding-bottom:6px;overflow-wrap:anywhere}}
.btn-ink{{background:linear-gradient(180deg,#1B3048 0%,#0F1D2B 100%)!important}}
.site-foot{{background:radial-gradient(900px 400px at 90% 0%,rgba(20,184,166,.16),transparent 60%),linear-gradient(180deg,#0F1D2B 0%,#0B1622 100%)!important}}
input.input,select.input{{background-color:#fff}}
@media(min-width:1360px){{body{{background:{uri(SIDE_R)} no-repeat right calc((100vw - 1132px)/2 - 150px) top 110px/160px 940px,{uri(SIDE_L)} no-repeat left calc((100vw - 1132px)/2 - 150px) top 700px/160px 940px,{uri(TILE)} 0 0/260px 200px repeat,linear-gradient(180deg,#EAF3FB 0,#F3F8FD 520px,#F1F6FC 100%)!important}}}}
/* home hero: chain passes behind the goal card */
.hero.hero-clinic{{position:relative;background:{uri(HERO)} no-repeat center top/1600px 980px,linear-gradient(180deg,#EAF3FB 0%,#F3F8FD 100%)!important;padding-top:64px!important;padding-bottom:72px!important}}
.hero.hero-clinic h1{{margin-bottom:150px!important;position:relative}}
.hero.hero-clinic~*,.home-sec,.hero-more{{background-color:transparent!important}}
.home-sec,.hero-more{{background:{uri(CORNER)} no-repeat right -160px top -170px/900px 420px!important}}
.gs-card,.pv-quiz{{background:rgba(255,255,255,.74)!important;backdrop-filter:blur(5px) saturate(1.1);-webkit-backdrop-filter:blur(5px);border:1px solid rgba(255,255,255,.95)!important;border-radius:20px!important;box-shadow:0 24px 60px rgba(11,92,173,.12)!important}}
.gs-opt{{background:rgba(255,255,255,.92)!important;border-color:#D3E2F0!important}}
.gs-opt:hover{{border-color:#0B5CAD!important;box-shadow:0 0 0 1px #0B5CAD,0 6px 18px rgba(11,92,173,.12)!important}}
.gs-bar i{{background:linear-gradient(90deg,#0B5CAD,#14B8A6)!important}}
@media(max-width:899px){{
 body{{background:{uri(TILE)} 0 0/260px 200px repeat,linear-gradient(180deg,#EAF3FB 0,#F3F8FD 520px,#F1F6FC 100%)!important}}
 .hero.hero-clinic{{background-size:1000px 612px,cover!important;background-position:right -330px top -20px,center!important;padding-top:28px!important}}
 .hero.hero-clinic h1{{margin-bottom:110px!important}}
 .home-sec,.hero-more{{background-size:600px 280px!important;background-position:right -260px top -150px!important}}
 .pt-side{{background:transparent;box-shadow:none!important;padding:0}}
}}
/* v91: generated images (gpt-image-2, 3840px) with soft alpha fades; same top band on every page */
body{{background:url(/assets/gen/band.webp?v=g5) no-repeat right top/max(100%,1500px) auto,{uri(TILE)} 0 0/260px 200px repeat,linear-gradient(180deg,#EAF3FB 0,#F3F8FD 520px,#F1F6FC 100%)!important}}
@media(min-width:1360px){{body{{background:url(/assets/gen/band.webp?v=g5) no-repeat right top/max(100%,1500px) auto,url(/assets/gen/side.webp?v=g5) no-repeat left calc((100vw - 1132px)/2 - 135px) top 760px/120px 180px,url(/assets/gen/side.webp?v=g5) no-repeat right calc((100vw - 1132px)/2 - 135px) top 1500px/120px 180px,{uri(TILE)} 0 0/260px 200px repeat,linear-gradient(180deg,#EAF3FB 0,#F3F8FD 520px,#F1F6FC 100%)!important}}}}
.hero.hero-clinic{{background:transparent!important;position:relative;isolation:isolate}}
.hero.hero-clinic::before{{content:"";position:absolute;inset:0;z-index:-1;pointer-events:none;background:url(/assets/gen/hero.webp?v=g5) no-repeat center top/max(100%,1500px) auto;-webkit-mask-image:linear-gradient(180deg,#000 0,#000 calc(100% - 260px),transparent 100%);mask-image:linear-gradient(180deg,#000 0,#000 calc(100% - 260px),transparent 100%)}}
.hero.hero-clinic~.home-sec,.hero.hero-clinic~* .home-sec,.home-sec,.hero-more{{background:transparent!important}}
.site-foot{{background:linear-gradient(90deg,#0B1622 0%,rgba(11,22,34,.94) 40%,rgba(11,22,34,.45) 100%),url(/assets/gen/footer.webp?v=g5) no-repeat right center/cover,#0B1622!important}}
/* goal question: icon tiles, no prices, all tiles the same size, last row centred */
.gs-ic{{width:44px;height:44px;flex:none;object-fit:contain}}
.gs-opt{{flex-direction:row!important;align-items:center!important;justify-content:flex-start!important;gap:14px!important;min-height:76px!important}}
.gs-opt .gs-tx{{display:flex;min-width:0;justify-content:flex-start!important;text-align:left}}
.gs-grid{{display:flex!important;flex-wrap:wrap!important;justify-content:center!important;gap:16px!important}}
.gs-grid>.gs-opt{{flex:0 0 calc((100% - 48px)/4)!important;width:auto!important;max-width:none!important;box-sizing:border-box}}
@media(max-width:1100px){{.gs-grid>.gs-opt{{flex-basis:calc((100% - 32px)/3)!important}}}}
@media(max-width:899px){{.gs-grid{{gap:12px!important}}.gs-grid>.gs-opt{{flex-basis:calc((100% - 12px)/2)!important}}
 .hero.hero-clinic::before{{background-position:right -260px top 0;background-size:1000px auto}}
 body{{background:url(/assets/gen/band.webp?v=g5) no-repeat right -300px top 0/900px auto,{uri(TILE)} 0 0/260px 200px repeat,linear-gradient(180deg,#EAF3FB 0,#F3F8FD 520px,#F1F6FC 100%)!important}}}}
@media(max-width:599px){{.gs-grid>.gs-opt{{flex-basis:100%!important}}.gs-ic{{width:34px;height:34px}}.gs-opt{{min-height:58px!important}}}}
/* home spacing: room for the picture only while the goal question shows */
.hero.hero-clinic h1{{margin-bottom:96px!important}}
.hero.hero-clinic:has(#goals.gs:not(.gs-ask)) h1{{margin-bottom:24px!important}}
.hero.hero-clinic{{padding-bottom:48px!important}}
@media(max-width:899px){{.hero.hero-clinic h1{{margin-bottom:72px!important}}}}
/* megamenu: generated icons, same as the goal question */
.pv-ic.pv-ic3d{{background:none!important;border:0!important;box-shadow:none!important;width:36px!important;height:36px!important;padding:0!important}}
.pv-ic3d img{{width:36px;height:36px;object-fit:contain;display:block}}
/* product pictures sit on white, like the generated renders */
.pp-pic{{padding:0!important;overflow:hidden;background:#EAF3FB!important}}
.pp-pic .pp-pic-img{{width:100%!important;height:100%!important;max-width:none!important;max-height:none!important;object-fit:cover;object-position:center 60%;display:block}}
@media(max-width:899px){{.pp-pic{{height:auto!important;min-height:0!important;aspect-ratio:1/1;width:100%;max-width:520px;margin-left:auto;margin-right:auto}}.pp-pic .pp-pic-img{{object-position:center}}}}
/* product thumbs everywhere use the generated product pictures */
.thumb-foam-bottle{{background:#EAF3FB url(/assets/art3d/foam-bottle-480.webp?v=g5) center 62%/cover no-repeat!important}}.thumb-foam-bottle svg{{visibility:hidden}}
.thumb-pen-brand{{background:#EAF3FB url(/assets/art3d/pen-brand-480.webp?v=g5) center 62%/cover no-repeat!important}}.thumb-pen-brand svg{{visibility:hidden}}
.thumb-pill-bottle{{background:#EAF3FB url(/assets/art3d/pill-bottle-480.webp?v=g5) center 62%/cover no-repeat!important}}.thumb-pill-bottle svg{{visibility:hidden}}
.thumb-serum-dropper{{background:#EAF3FB url(/assets/art3d/serum-dropper-480.webp?v=g5) center 62%/cover no-repeat!important}}.thumb-serum-dropper svg{{visibility:hidden}}
.thumb-vial-brand{{background:#EAF3FB url(/assets/art3d/vial-brand-480.webp?v=g5) center 62%/cover no-repeat!important}}.thumb-vial-brand svg{{visibility:hidden}}
.thumb-vial-compounded{{background:#EAF3FB url(/assets/art3d/vial-compounded-480.webp?v=g5) center 62%/cover no-repeat!important}}.thumb-vial-compounded svg{{visibility:hidden}}
.thumb-vial-research{{background:#EAF3FB url(/assets/art3d/vial-research-480.webp?v=g5) center 62%/cover no-repeat!important}}.thumb-vial-research svg{{visibility:hidden}}
.thumb-cream-tube{{background:#EAF3FB url(/assets/art3d/cream-tube-480.webp?v=g5) center 62%/cover no-repeat!important}}.thumb-cream-tube svg{{visibility:hidden}}
/* generated icons in badges, seller facts, checks */
.pbadge-i{{background:transparent!important;border:0!important;box-shadow:none!important;width:34px!important;height:34px!important;display:inline-grid!important;place-items:center}}
.pbadge-i .gi-p{{width:30px;height:30px;object-fit:contain}}
.gi-wrap{{background:transparent!important;border:0!important;box-shadow:none!important;display:inline-grid!important;place-items:center;color:inherit}}
.sp-t-ic.gi-wrap{{width:40px!important;height:40px!important}}.sp-t-ic .gi{{width:34px;height:34px}}
@media(max-width:1099px){{.sp-tiles{{grid-template-columns:repeat(2,minmax(0,1fr))!important}}.sp-tiles .sp-t{{min-width:0}}}}
@media(max-width:640px){{.sp-t-ic.gi-wrap{{display:flex!important;width:30px!important;height:30px!important}}.sp-t-ic .gi{{width:28px;height:28px}}.sp-tiles .sp-t{{overflow-wrap:anywhere}}}}
.tt:not(:hover):not(:focus):not(:focus-within)::after{{display:none!important}}
.sp-tiles .sp-t{{position:relative}}.sp-tiles .sp-t .tt{{position:static}}
.sp-tiles .sp-t .tt::after,.sp-tiles .sp-t:nth-child(n) .tt::after{{left:6px!important;right:6px!important;width:auto!important;max-width:none!important}}
.sp-badge .gi-b{{width:18px;height:18px;object-fit:contain;vertical-align:-4px;margin-right:4px}}
.ab-ic.gi-wrap{{width:26px!important;height:26px!important}}.ab-ic .gi{{width:24px;height:24px}}
.ccl-yn .gi{{width:20px;height:20px;vertical-align:-5px}}
.ccl-gi.gi-wrap,.cp2-gi.gi-wrap{{width:40px!important;height:40px!important}}.ccl-gi .gi,.cp2-gi .gi{{width:36px;height:36px}}
/* standard widths and headings on every page */
main .wrap{{max-width:1180px!important}}
.cv-hero h1,.cv-hero .cv-sub,.cv-sec>.wrap>h2,.cv-sec h2,.compare-clinics h1{{text-align:left!important}}
.lg-wrap{{max-width:1180px!important}}
.lg-wrap>*{{max-width:760px}}
main h1{{font-size:44px!important;line-height:1.12!important;margin-top:0!important}}
/* one rhythm under the breadcrumb on every page */
.crumbs{{padding-top:16px!important;padding-bottom:28px!important;margin-bottom:0!important}}
.crumbs+main,.crumbs+main>*:first-child,.crumbs+main>*:first-child>.wrap:first-child,.crumbs~main section.page,.crumbs~main .ab-grid,.crumbs~main .lx-head,.crumbs~main .lg-top,.crumbs~main .sp-hero,.crumbs~main .letters-hd,.crumbs~main .hero-goal,.crumbs~main .pp-pdp,.crumbs~main .lg-hero{{padding-top:0!important;margin-top:0!important}}.ab-grid,.lx-head,.lg-top{{padding-top:0!important}}
.crumbs+* .section:first-child,.crumbs+*>.wrap:first-child,.crumbs+.section>.wrap{{padding-top:0!important;margin-top:0!important}}
td.act .pick-act,td.act .pick-act .btn{{max-width:100%!important;min-width:0!important;width:100%!important;white-space:normal!important;text-align:center}}
@media(max-width:899px){{main h1{{font-size:32px!important}}}}
/* v92 tactile 3D buttons and tiles (same look as the green Visit button) */
.pv-buy.pv-buy-aff,.btn-action{{background:linear-gradient(180deg,#139160 0%,#0E7C4F 100%)!important;border-color:#0B6A43!important;color:#fff!important;box-shadow:0 1px 0 rgba(255,255,255,.22) inset,0 -2px 0 rgba(0,0,0,.12) inset,0 4px 12px rgba(14,124,79,.24)!important;transition:transform .12s,box-shadow .12s}}
.pv-buy.pv-buy-aff:hover,.btn-action:hover{{background:linear-gradient(180deg,#0E7C4F 0%,#0B6A43 100%)!important;transform:translateY(-1px);box-shadow:0 1px 0 rgba(255,255,255,.22) inset,0 -2px 0 rgba(0,0,0,.12) inset,0 8px 18px rgba(14,124,79,.30)!important}}
.btn-ink{{box-shadow:0 1px 0 rgba(255,255,255,.14) inset,0 -2px 0 rgba(0,0,0,.25) inset,0 4px 12px rgba(15,29,43,.22)!important;transition:transform .12s,box-shadow .12s}}
.btn-ink:hover{{transform:translateY(-1px);box-shadow:0 1px 0 rgba(255,255,255,.14) inset,0 -2px 0 rgba(0,0,0,.25) inset,0 8px 18px rgba(15,29,43,.28)!important}}
.gs-opt,.pv-opt,.pv-buy:not(.pv-buy-aff),.btn-line,.goal-pill{{background:linear-gradient(180deg,#FFFFFF 0%,#F3F7FC 100%)!important;border:1px solid #CBD9E8!important;border-bottom-color:#B3C6DA!important;box-shadow:0 1px 0 #fff inset,0 -2px 0 rgba(11,92,173,.05) inset,0 3px 10px rgba(11,52,96,.08)!important;transition:transform .12s,box-shadow .12s,border-color .12s}}
.pv-buy:not(.pv-buy-aff){{border-color:#0F1D2B!important;border-bottom-color:#0F1D2B!important}}
.gs-opt:hover,.pv-opt:hover,.pv-buy:not(.pv-buy-aff):hover,.btn-line:hover,.goal-pill:hover{{transform:translateY(-2px);border-color:#0B5CAD!important;box-shadow:0 1px 0 #fff inset,0 -2px 0 rgba(11,92,173,.06) inset,0 10px 22px rgba(11,92,173,.16)!important}}
.pv-buy:not(.pv-buy-aff):hover{{border-color:#0F1D2B!important}}
.gs-opt:active,.pv-opt:active,.pv-buy:active,.btn-line:active,.goal-pill:active,.btn-action:active,.btn-ink:active{{transform:translateY(1px)}}
.pv-opt[aria-pressed="true"],.gs-opt[aria-pressed="true"]{{background:linear-gradient(180deg,#F2F8FF 0%,#E3EFFB 100%)!important;border-color:#0B5CAD!important;box-shadow:0 0 0 1px #0B5CAD inset,0 4px 12px rgba(11,92,173,.14)!important}}
.gs-opt .gs-ic{{filter:drop-shadow(0 2px 3px rgba(11,52,96,.18))}}
@media(prefers-reduced-motion:reduce){{.gs-opt,.pv-opt,.pv-buy,.btn-line,.goal-pill,.btn-action,.btn-ink{{transition:none!important;transform:none!important}}}}
/* v93 header and megamenu: no yellow, blue accent */
.nav-js .nav-cat.open .nav-cat-btn::after{{background:#0B5CAD!important;height:2px!important;border-radius:2px}}
.nav-cat-btn{{transition:color .15s}}
.nav-cat-btn:hover{{background:transparent!important;color:#0B4A8B}}
.nav-js .nav-cat.open .nav-cat-btn{{background:transparent!important;color:#0B4A8B!important}}
.nav-js .nav-col a:hover .nav-l,.nav-js .nav-col a:focus-visible .nav-l,.nav-js .nav-col a[aria-current="page"] .nav-l,.nav-js .nav-side a:hover,.nav-js .nav-side a:focus-visible,.pv-link:hover .pv-t{{text-decoration-color:#0B5CAD!important;text-decoration-thickness:2px!important}}
.site-head .nav-panel .pv-cta a.btn::after{{color:inherit!important}}
/* v89 theme: peptide chain (END) */"""
s=open(P).read()
s=re.sub(r'\n?/\* v89 theme: peptide chain \(BEGIN\) \*/.*?/\* v89 theme: peptide chain \(END\) \*/','',s,flags=re.S)
open(P,'w').write(s.rstrip()+'\n\n'+css+'\n'); print('theme written',len(css))
