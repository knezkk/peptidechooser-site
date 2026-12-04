# Peptide pages: /peptides/x/?plan=wegovy#sold shows only that brand's plans in the clinic price table, with a chip to show all.
import sys, glob
R = sys.argv[1]
JS = r'''<script>(function(){var p=new URLSearchParams(location.search).get("plan");if(!p)return;var sec=document.getElementById("sold");if(!sec)return;
var rows=[].slice.call(sec.querySelectorAll("tbody tr")),q=p.toLowerCase(),n=0;rows.forEach(function(r){var t=(r.querySelector(".plan-cut")||r).getAttribute("title")||r.textContent;var ok=t.toLowerCase().indexOf(q)>=0;r.hidden=!ok;if(ok)n++;});
if(!n){rows.forEach(function(r){r.hidden=false;});return;}
var nm=p.charAt(0).toUpperCase()+p.slice(1),c=document.createElement("p");c.className="pf-chip";c.innerHTML='Showing '+n+' '+nm+' plan'+(n>1?'s':'')+' <button type="button">Show all plans ×</button>';
var tw=sec.querySelector(".tbl-wrap");tw.parentNode.insertBefore(c,tw);c.querySelector("button").addEventListener("click",function(){rows.forEach(function(r){r.hidden=false;});c.remove();history.replaceState(null,"",location.pathname+"#sold");});})();</script>'''
n = 0
for f in glob.glob(f'{R}/peptides/*/index.html'):
    s = open(f, encoding='utf-8').read()
    if 'id="sold"' not in s or 'pf-chip' in s: continue
    s = s.replace('</body>', JS + '</body>', 1); open(f, 'w', encoding='utf-8').write(s); n += 1
print('plan filter on', n, 'peptide pages')
