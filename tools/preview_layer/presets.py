# /fda-approved/, /prescription/, /injections/ become the peptide list with a filter already on (local preview).
# Each keeps its own H1, short answer, guide text, FAQ and sources for Google; /peptides/ gets the same "views" row.
import sys, re, json, html as H
R = sys.argv[1]
def rd(p): return open(f'{R}/{p}/index.html', encoding='utf-8').read()
def wr(p, s): open(f'{R}/{p}/index.html', 'w', encoding='utf-8').write(s)
P = rd('peptides')
sec = re.search(r'<section class="section pl-sec" id="peptides-list">.*?</section>', P, re.S).group(0)
js = re.search(r'<script>\(function\(\)\{var R=document\.querySelector\("\.pl-sec"\).*?</script>', P, re.S).group(0)
rows = re.findall(r'<div class="pl-row" role="row" data-href="/peptides/([^/]+)/"([^>]*)>', sec)
N = len(rows)
n_ok = sum(1 for sl, a in rows if re.search(r'data-s="[^"]*\bok\b', a))
n_inj = sum(1 for sl, a in rows if re.search(r'data-f="[^"]*\binjection\b', a))
names = {}
for sl, a in rows:
    m = re.search(r'data-q="([^"]*)"', a); names[sl] = m.group(1) if m else sl
pres = rd('prescription'); t = pres[pres.find('<table'):pres.find('</table>')]
rx_names = [re.sub(r'\s*\(.*', '', x).strip().lower() for x in re.findall(r'class="name"[^>]*>([^<]+)', t)]
rx = [sl for sl in names if any(names[sl].startswith(n + ' ') or names[sl] == n for n in rx_names)]
VIEWS = [("/peptides/", "All peptides", N), ("/fda-approved/", "FDA approved", n_ok), ("/prescription/", "Compounded", len(rx)), ("/injections/", "Injections", n_inj)]
n_cos = sum(1 for sl, a in rows if re.search(r'data-s="[^"]*\binfo\b', a))
n_no = sum(1 for sl, a in rows if re.search(r'data-s="[^"]*\bneutral\b', a))
def views(cur):
    return ('<div class="pl-views" role="group" aria-label="Show">' + ''.join(
        f'<a href="{h}"{" aria-current=\"page\"" if h == cur else ""}>{l}<span>{n}</span></a>' for h, l, n in VIEWS)
        + f'<button type="button" class="pl-pill" data-s="info" aria-pressed="false">Cosmetic<span>{n_cos}</span></button>'
        + f'<button type="button" class="pl-pill" data-s="neutral" aria-pressed="false">Not approved<span>{n_no}</span></button></div>')
def nopills(x): return re.sub(r'<div class="pl-pills" role="group" aria-label="Status">.*?</div>', '', x, count=1, flags=re.S)
# the JS: a page can start with a status, a form or a fixed list of peptides; the fixed list shows as a removable chip
js2 = js.replace('st="";', 'st="",PR=R.dataset.pre?JSON.parse(R.dataset.pre):null,DF=R.dataset.def?JSON.parse(R.dataset.def):null,pc=R.querySelector(".pl-prechip");'
                 'function pok(r){return !PR||PR.indexOf(r.dataset.href.split("/")[2])>=0;}', 1)
assert js2 != js
a = '(!st||(" "+r.dataset.s+" ").indexOf(" "+st+" ")>=0)'
assert a in js2; js2 = js2.replace(a, a + '&&pok(r)', 1)
a = 'empty.hidden=n>0;'
js2 = js2.replace(a, a + 'if(pc)pc.hidden=!PR;', 1)
a = 'var any=q.value||g.value||f.value||c.checked||st;'
assert a in js2; js2 = js2.replace(a, 'var any=q.value||g.value||f.value||c.checked||st||PR;', 1)
a = 'clr.forEach(function(b){b.addEventListener("click",function(){q.value="";'
assert a in js2; js2 = js2.replace(a, 'if(pc)pc.addEventListener("click",function(){PR=null;apply();});' + a + 'PR=null;', 1)
a = 'st=p.get("status")||"";'
assert a in js2; js2 = js2.replace(a, a + 'if(DF&&!location.search){if(DF.status)st=DF.status;if(DF.form)f.value=DF.form;}', 1)
a = 'pills.forEach(function(b){b.addEventListener("click",function(){st=b.dataset.s;'
assert a in js2; js2 = js2.replace(a, a + 'PR=null;if(DF&&DF.form)f.value="";', 1)
a = 'pills.forEach(function(p){p.setAttribute("aria-pressed",p.dataset.s===st?"true":"false");});'
assert a in js2; js2 = js2.replace(a, a + 'var vw=R.querySelector(".pl-views");if(vw)vw.classList.toggle("pl-off",!!(st&&st!=="ok"&&st!==(DF&&DF.status))||(!!DF&&!DF.status&&!PR&&DF.form&&f.value!==DF.form)||(!DF&&!!(st||f.value)));', 1)
js2 = js2.replace('apply(false);})();</script>', 'apply(false);var vc=R.querySelector(".pl-views [aria-current]");if(vc){var vp=vc.parentNode;vp.scrollLeft=Math.max(0,vc.offsetLeft-vp.offsetLeft-16);}})();</script>', 1)
P = P.replace(js, js2, 1)
P = P.replace(sec, nopills(sec).replace('<div class="pl-tools">', views('/peptides/') + '<div class="pl-tools">', 1), 1)
wr('peptides', P)

PAGES = {"fda-approved": dict(df={"status": "ok"}), "injections": dict(df={"form": "injection"}),
         "prescription": dict(pre=rx, chip="A pharmacy may make it")}
for p, cfg in PAGES.items():
    s = rd(p)
    m0 = s.index('<main'); m0 = s.index('>', m0) + 1; m1 = s.index('</main>')
    main = s[m0:m1]
    h1 = re.search(r'<h1>(.*?)</h1>', main, re.S).group(1)
    short = re.search(r'<section class="short-answer".*?<p>(.*?)</p></section>', main, re.S).group(1)
    meta = re.search(r'<p class="small meta">.*?</p>', main, re.S).group(0)
    # guide text: drop H1, meta, short answer and the first heading with its old table
    g = re.sub(r'<h1>.*?</h1>\s*', '', main, count=1, flags=re.S)
    g = g.replace(meta, '', 1)
    g = re.sub(r'<section class="short-answer".*?</section>\s*', '', g, count=1, flags=re.S)
    g = re.sub(r'<h2>[^<]*</h2>\s*<p>.*?</p>\s*<div class="tbl-wrap">.*?</table></div>\s*', '', g, count=1, flags=re.S)
    x = nopills(sec)
    x = re.sub(r'<div class="pl-hero"><div><h1>.*?</h1><p class="pl-lede">.*?</p></div>',
               lambda m: f'<div class="pl-hero"><div><h1>{h1}</h1><p class="pl-lede pl-short">{short}</p>{meta}</div>', x, count=1, flags=re.S)
    attrs = ''
    if 'df' in cfg: attrs += " data-def='%s'" % json.dumps(cfg['df'])
    if 'pre' in cfg: attrs += " data-pre='%s'" % json.dumps(cfg['pre'])
    x = x.replace('<section class="section pl-sec" id="peptides-list">', f'<section class="section pl-sec pl-preset" id="peptides-list"{attrs}>', 1)
    x = x.replace('<div class="pl-tools">', views('/' + p + '/') + '<div class="pl-tools">', 1)
    if 'chip' in cfg:
        x = x.replace('<p class="pl-count" id="pl-count" aria-live="polite">', f'<button type="button" class="pl-prechip">{cfg["chip"]}<span aria-hidden="true">×</span><span class="pv-sr">, remove this filter</span></button><p class="pl-count" id="pl-count" aria-live="polite">', 1)
    # counts in the static HTML follow the preset (the script corrects them on load)
    s = s[:m0] + x + '<div class="pl-guide">' + g + '</div>' + s[m1:]
    s = s.replace('</main>', '</main>' + js2, 1)
    wr(p, s)
print('presets ok', N, 'peptides;', n_ok, 'approved;', len(rx), 'compounded', rx, ';', n_inj, 'injections')
