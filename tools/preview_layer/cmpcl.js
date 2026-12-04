(function(root){
// Clinic vs clinic: one renderer for the pair pages (run in Node at build time) and the "compare any two" page (run in the browser).
function e(s){return String(s==null?'':s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
function money(n){return '$'+(Math.round(n*100)%100?n.toFixed(2):Math.round(n).toLocaleString('en-US'));}
var CK='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>';
var YES='<span class="ccl-yn ccl-y" aria-label="Yes"><svg viewBox="0 0 20 20" aria-hidden="true"><circle cx="10" cy="10" r="10" fill="currentColor"/><path d="M6 10.3l2.6 2.5L14 7.4" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></span>';
var NO='<span class="ccl-yn ccl-n" aria-label="No"><svg viewBox="0 0 20 20" aria-hidden="true"><circle cx="10" cy="10" r="10" fill="currentColor"/><path d="M7 7l6 6M13 7l-6 6" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round"/></svg></span>';
var RANK={ok:4,info:3,warn:2,letter:1};
var TIPS={
 v:'Our verdict from the checks we run. Verified: passes every check. No red flags: passes all but one. Caution: fails two or more. FDA warning letter: the FDA wrote to it.',
 'No FDA letter':'The FDA has not sent this clinic a warning letter that we track.',
 'Found in a state registry':'We found the company that runs it in a US state business registry.',
 'Legal pages':'It shows terms, privacy and refund pages on its site.',
 'Fresh prices':'We checked its prices recently.',
 let:'FDA warning letters to this clinic that we track. They are about the clinic and its advertising.',
 tp:'Trustpilot score and number of reviews.',
 lo:'Its cheapest monthly plan, care fee included when the clinic shows one.',
 care:'A monthly fee for doctor visits and messages, on top of or inside the plan price.',
 plans:'Plans on its price page. Brand: the FDA-approved product. Generic: an FDA-approved copy. Compounded: made by a pharmacy, not FDA approved.',
 g:'What it treats, from the plans it sells.',
 u:'The medicines and peptides on its price page.',
 st:'The states it takes patients in, as its site shows.'};
function tip(t){return '<span class="tt tt-i" tabindex="0" role="note" aria-label="'+e(t)+'" data-tt="'+e(t)+'">i</span>';}
function lab(t,k){var w=t.split(' '),last=w.pop();return '<th scope="row">'+e(w.join(' '))+(w.length?' ':'')+'<span class="nw">'+e(last)+(k&&TIPS[k]?tip(TIPS[k]):'')+'</span></th>';}
function ini(x){var w=x.n.replace(/\(.*?\)/g,'').trim().split(/\s+/);return (w.length>1?w[0][0]+w[1][0]:x.n.slice(0,2)).toUpperCase();}
function av(x,c){return x.logo?'<span class="cv-av ccl-logo '+c+'" aria-hidden="true"><img src="'+e(x.logo)+'" alt="" width="40" height="40" loading="lazy"></span>':'<span class="cv-av '+c+'" aria-hidden="true">'+e(ini(x))+'</span>';}
function nm(x){return x.n.replace(/\s*\(.*?\)/g,'');}
var SHORT={'No FDA letter':'no FDA warning letter','Found in a state registry':'company in a state registry','Legal pages':'terms, privacy and refund pages','Fresh prices':'prices checked recently'};
function cktip(x){var h=x.checks.filter(function(c){return c[1];}).map(function(c){return SHORT[c[0]]||c[0];}),m=x.checks.filter(function(c){return !c[1];}).map(function(c){return SHORT[c[0]]||c[0];});
  return (h.length?'Has: '+h.join(', ')+'.':'')+(m.length?(h.length?' ':'')+'Missing: '+m.join(', ')+'.':'');}
function ckline(x,tag){tag=tag||'small';return '<'+tag+' class="ccl-ck tt" tabindex="0" data-tt="'+e(cktip(x))+'">'+x.s+' of '+x.max+' checks</'+tag+'>';}
function badge(x,D){return '<span class="sp-badge sp-b-'+x.v[0]+' sp-badge-s">'+(D.icons[x.v[0]]||'')+e(x.v[1])+'</span>';}
function dw(w,A,txt){return '<span class="sdw sdw-'+(w===A?'a':'b')+'"><span class="sdw-n">'+e(nm(w))+'</span><span class="sdw-d">'+CK+e(txt)+'</span></span>';}
function same(){return '<span class="sd sd-s">Same</span>';}
function none(){return '<span class="sd-none">No simple difference</span>';}
function only(x,A,txt){if(!txt)return '<span class="sd sd-o">Only '+e(nm(x))+'</span>';return '<span class="sdw sdw-'+(x===A?'a':'b')+'"><span class="sdw-n">Only '+e(nm(x))+'</span><span class="sd sd-o">'+e(txt)+'</span></span>';}
function td(x,v,win){return '<td class="sv'+(win?' sv-w':'')+'" data-n="'+e(nm(x))+'">'+v+'</td>';}
function chips(list,other,map){return list.length?'<span class="cv-fs">'+list.map(function(s){return '<span class="cv-f'+(other&&other.indexOf(s)<0?' cv-f-u':'')+'">'+e(map?map[s]||s:s)+'</span>';}).join('')+'</span>':'<span class="cv-na">Not listed</span>';}
function card(x,s,D){
  var price=x.lo?'<p class="cv-p"><b class="tt" tabindex="0" data-tt="'+e(TIPS.lo)+'">'+money(x.lo)+'/mo</b></p>':'<p class="cv-p cv-p-none"><b class="tt" tabindex="0" data-tt="No plan price on its site that we could read.">No price shown</b></p>';
  var act=x.out?'<a class="btn btn-action cv-go" href="'+e(x.out)+'" target="_blank" rel="sponsored noopener" aria-describedby="new-tab" data-ev="paid_link_click" data-ev-seller="'+e(x.sl)+'" data-ev-placement="compare clinics">Visit '+e(nm(x))+' <span aria-hidden="true">↗</span></a><span class="cv-paid">Paid link</span>'
    :'<a class="btn btn-line cv-go" href="/sellers/'+e(x.sl)+'/">Read the '+e(nm(x))+' review</a>';
  return '<div class="cv-card cv-'+s+'">'+av(x,'cv-av-'+s)+'<h2 class="cv-n"><a href="/sellers/'+e(x.sl)+'/">'+e(nm(x))+'</a></h2>'
    +ckline(x,'p')+badge(x,D)+price+act+(x.out?'<a class="cv-all-l" href="/sellers/'+e(x.sl)+'/">Read the review <span aria-hidden="true">→</span></a>':'')+'</div>';
}
function render(a,b,D){
  var I=D.items,A=I[a],B=I[b];if(!A||!B||a===b)return '';
  var shared=A.g.filter(function(g){return B.g.indexOf(g)>=0;}),CMP=!(A.g.length&&B.g.length&&!shared.length);
  var rows='',grp=function(n){rows+='<tr class="sg"><th scope="rowgroup">'+e(n)+'</th><td class="sv"></td><td class="sv"></td><td class="sdc"></td></tr>';};
  // ---- trust
  grp('Can you trust it?');
  var ra=RANK[A.v[0]]*10+A.s,rb=RANK[B.v[0]]*10+B.s,wv=ra===rb?null:(ra>rb?A:B);
  rows+='<tr'+(ra===rb?' class="s-same"':'')+'>'+lab('Our verdict','v')+td(A,badge(A,D)+ckline(A),wv===A)+td(B,badge(B,D)+ckline(B),wv===B)
    +'<td class="sdc">'+(wv?dw(wv,A,'Safer pick'):same())+'</td></tr>';
  var ck={};A.checks.forEach(function(c){ck[c[0]]=[c[1],null];});B.checks.forEach(function(c){ck[c[0]]=ck[c[0]]||[null,null];ck[c[0]][1]=c[1];});
  Object.keys(ck).forEach(function(k){var x=ck[k][0],y=ck[k][1];
    var sub=function(it,ok){return k==='Found in a state registry'&&it.co?'<small>'+e(it.co)+(it.cst?', '+e(it.cst):'')+'</small>':(k==='No FDA letter'&&!ok&&it.lastlet?'<small>Newest '+e(it.lastlet)+'</small>':'');};
    var cell=function(it,ok){return ok==null?'<span class="cv-na">Not listed</span>':(ok?YES:NO)+sub(it,ok);};
    rows+='<tr'+(x===y?' class="s-same"':'')+'>'+lab(k,k)+td(A,cell(A,x))+td(B,cell(B,y))+'<td class="sdc">'+(x===y?same():(x&&!y?only(A,A,''):y&&!x?only(B,A,''):none()))+'</td></tr>';});
  rows+='<tr class="s-soon">'+lab('Trustpilot','tp')+'<td class="sv" colspan="2"><span class="cv-na">Not rated yet</span></td><td class="sdc"></td></tr>';
  // ---- price
  grp('Price');
  var wl=A.lo&&B.lo&&A.lo!==B.lo?(A.lo<B.lo?A:B):null;
  rows+='<tr>'+lab('Lowest plan','lo')+td(A,A.lo?'<b>'+money(A.lo)+'/mo</b>':'<span class="cv-na">Not shown</span>',CMP&&wl===A)+td(B,B.lo?'<b>'+money(B.lo)+'/mo</b>':'<span class="cv-na">Not shown</span>',CMP&&wl===B)
    +'<td class="sdc">'+(A.lo&&B.lo&&A.lo===B.lo?same():CMP&&wl?dw(wl,A,money(Math.abs(A.lo-B.lo))+'/mo less'):none())+'</td></tr>';
  var cv=function(x){return x.care?'<b>'+e(x.care)+'</b><small>Included in the plan price</small>':'<span class="cv-na">Not shown</span>';};
  rows+='<tr'+(A.care===B.care?' class="s-same"':'')+'>'+lab('Care fee','care')+td(A,cv(A))+td(B,cv(B))+'<td class="sdc">'+(A.care===B.care?same():(!A.care?only(B,A,'shows its fee'):!B.care?only(A,A,'shows its fee'):none()))+'</td></tr>';
  var pk=function(x){var k=[];if(x.nbr)k.push(x.nbr+' brand');if(x.ngen)k.push(x.ngen+' generic');if(x.ncm)k.push(x.ncm+' compounded');
    return x.np?'<b>'+x.np+' plan'+(x.np!==1?'s':'')+'</b>'+(k.length?'<span class="cv-fs">'+k.map(function(s){return '<span class="cv-f'+(/brand|generic/.test(s)?' ccl-ok':'')+'">'+e(s)+'</span>';}).join('')+'</span>':''):'<span class="cv-na">None shown</span>';};
  var fa=(A.nbr||A.ngen)?1:0,fb=(B.nbr||B.ngen)?1:0;
  rows+='<tr>'+lab('Plans','plans')+td(A,pk(A),fa&&!fb)+td(B,pk(B),fb&&!fa)+'<td class="sdc">'+(fa&&!fb?only(A,A,'FDA-approved options'):fb&&!fa?only(B,A,'FDA-approved options'):none())+'</td></tr>';
  // ---- what it treats
  grp('What it treats');
  var gs=function(x,o){return chips(x.g,o.g,D.goals);};
  var ga=A.g.filter(function(g){return B.g.indexOf(g)<0;}),gb=B.g.filter(function(g){return A.g.indexOf(g)<0;});
  rows+='<tr>'+lab('Treats','g')+td(A,gs(A,B))+td(B,gs(B,A))+'<td class="sdc">'+(!ga.length&&!gb.length?same():[[A,ga],[B,gb]].filter(function(p){return p[1].length;}).map(function(p){return only(p[0],A,p[1].map(function(g){return D.goals[g]||g;}).join(', '));}).join(''))+'</td></tr>';
  var ua=A.u.filter(function(u){return B.u.indexOf(u)<0;}),ub=B.u.filter(function(u){return A.u.indexOf(u)<0;});
  var us=function(x,o){return x.u.length?'<span class="cv-fs">'+x.u.slice(0,8).map(function(u){return '<span class="cv-f'+(o.u.indexOf(u)<0?' cv-f-u':'')+'">'+e(D.subs[u]||u)+'</span>';}).join('')+'</span>'+(x.u.length>8?'<small>+'+(x.u.length-8)+' more</small>':''):'<span class="cv-na">Not listed</span>';};
  rows+='<tr>'+lab('Medicines','u')+td(A,us(A,B))+td(B,us(B,A))+'<td class="sdc">'+(!ua.length&&!ub.length?same():(function(){var sh=A.u.filter(function(u){return B.u.indexOf(u)>=0;});return sh.length?'<span class="sdw"><span class="sdw-n">Both</span><span class="sd sd-s">'+e(sh.slice(0,4).map(function(u){return D.subs[u]||u;}).join(', '))+'</span></span>':none();})())+'</td></tr>';
  var sa=50-A.nn,sb=50-B.nn,ws=sa===sb?null:(sa>sb?A:B);
  var stv=function(x){return '<b>'+(x.nn?(50-x.nn)+' of 50 states':'All 50 states')+'</b>'+(x.nn?'<small>Not in '+e(x.notin)+'</small>':'');};
  rows+='<tr'+(sa===sb?' class="s-same"':'')+'>'+lab('Ships to','st')+td(A,stv(A),ws===A)+td(B,stv(B),ws===B)+'<td class="sdc">'+(ws?dw(ws,A,Math.abs(sa-sb)+' more state'+(Math.abs(sa-sb)!==1?'s':'')):same())+'</td></tr>';
  var fb2=function(x){return x.out?'<a class="btn btn-action btn-sm" href="'+e(x.out)+'" target="_blank" rel="sponsored noopener" aria-describedby="new-tab">Visit '+e(nm(x))+' <span aria-hidden="true">↗</span></a>':'<a class="btn btn-line btn-sm" href="/sellers/'+e(x.sl)+'/">Read the review</a>';};
  var table='<div class="cv-tw st-w"><table class="st"><caption class="pv-sr">'+e(nm(A))+' and '+e(nm(B))+' side by side, with the difference</caption><colgroup><col class="c-l"><col class="c-v"><col class="c-v"><col class="c-d"></colgroup>'
    +'<thead><tr><td class="s-corner"></td><th scope="col" class="sh-a"><a href="/sellers/'+e(A.sl)+'/">'+av(A,'cv-av-a')+'<span>'+e(nm(A))+'</span></a></th><th scope="col" class="sh-b"><a href="/sellers/'+e(B.sl)+'/">'+av(B,'cv-av-b')+'<span>'+e(nm(B))+'</span></a></th><th scope="col" class="sdc">Difference</th></tr></thead>'
    +'<tbody>'+rows+'</tbody><tfoot><tr><td class="s-corner"></td><td>'+fb2(A)+'</td><td>'+fb2(B)+'</td><td class="sdc"></td></tr></tfoot></table></div>';
  // ---- question cards
  var q=[];
  q.push(['Which is safer?',wv?nm(wv):'Tie',wv?(wv.v[1]+' · '+wv.s+' of '+wv.max+' checks'):'Same verdict and checks']);
  if(!CMP)q.push(['Do they treat the same thing?','No','Different goals']);
  else if(wl)q.push(['Which is cheaper?',nm(wl),money(wl.lo)+'/mo vs '+money((wl===A?B:A).lo)+'/mo · <span class="qd">'+money(Math.abs(A.lo-B.lo))+'/mo less</span>']);
  if((A.nlet>0)!==(B.nlet>0)){var bad=A.nlet?A:B;q.push(['FDA warning letter?','Only '+nm(bad),'Newest '+e(bad.lastlet)]);}
  else q.push(['FDA warning letter?',A.nlet?'Both':'Neither','']);
  if(CMP&&fa!==fb)q.push(['FDA-approved medicine?','Only '+nm(fa?A:B),'Brand-name or generic plans']);
  else if(CMP&&ws)q.push(['Ships to more states?',nm(ws),Math.abs(sa-sb)+' more']);
  var cards=q.slice(0,4).map(function(c){return '<li class="cv-w cv-q'+(/^(Both|Neither|Tie)$/.test(c[1])?' cv-q-tie':'')+(/^Only /.test(c[1])&&c[0].indexOf('letter')>0?' cv-q-bad':'')+'"><span class="cv-wk">'+e(c[0])+'</span><b class="cv-wv">'+e(c[1])+'</b><span class="cv-wn">'+c[2]+'</span></li>';}).join('');
  var gl=function(x){return x.g.map(function(g){return '<a href="/'+g+'/">'+e((D.goals[g]||g).toLowerCase())+'</a>';}).join(', ');};
  var note=CMP?'':'<div class="cvx-warn" role="note"><b>These two clinics treat different things.</b> <span>'+e(nm(A))+': '+gl(A)+'. '+e(nm(B))+': '+gl(B)+'. Compare clinics for your goal instead.</span></div>';
  return note+'<div class="cv-cards">'+card(A,'a',D)+'<span class="cv-x" aria-hidden="true">vs</span>'+card(B,'b',D)+'</div>'
    +'<ul class="cv-wins" aria-label="Who wins on what">'+cards+'</ul>'
    +'<h2 class="cv-h">Side by side</h2>'+table
    +'<p class="cvx-note">Checks are facts we hold about each clinic, not a medical opinion. Prices checked '+e(A.checked||B.checked)+'.</p>';
}
var api={render:render,nm:nm};
if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.PCL=api;
if(typeof document==='undefined')return;
var D=root.PCLD;if(!D)return;
var rootEl=document.getElementById('cvx-root'),fa=document.getElementById('cvx-a'),fb=document.getElementById('cvx-b'),h1=document.getElementById('cvx-h1'),form=document.getElementById('cvx-f');
if(!rootEl)return;
function show(a,b,push){var I=D.items;
  if(!I[a]||!I[b]){rootEl.innerHTML='<p class="cvx-empty">Pick two clinics above to see them side by side.</p>';h1.textContent='Compare two clinics';if(I[a])fa.value=a;return;}
  if(a===b){rootEl.innerHTML='<p class="cvx-empty">Pick two different clinics.</p>';return;}
  var full=D.pairs[a+'|'+b];h1.textContent=nm(I[a])+' vs '+nm(I[b]);document.title=nm(I[a])+' vs '+nm(I[b])+': side by side | Peptide Chooser';
  rootEl.innerHTML=(full?'<p class="cvx-full"><a href="'+full+'">Open the '+e(nm(I[a]))+' vs '+e(nm(I[b]))+' page <span aria-hidden="true">→</span></a></p>':'')+render(a,b,D);
  fa.value=a;fb.value=b;if(push&&history.replaceState)history.replaceState(null,'','?a='+encodeURIComponent(a)+'&b='+encodeURIComponent(b));}
form.addEventListener('submit',function(ev){ev.preventDefault();var a=fa.value,b=fb.value;if(!a||!b)return;if(a===b){rootEl.innerHTML='<p class="cvx-empty">Pick two different clinics.</p>';return;}if(D.pairs[a+'|'+b]){location.href=D.pairs[a+'|'+b];return;}show(a,b,true);});
document.getElementById('cvx-swap').addEventListener('click',function(){var a=fa.value;fa.value=fb.value;fb.value=a;if(fa.value&&fb.value)show(fa.value,fb.value,true);});
var u=new URLSearchParams(location.search);show(u.get('a'),u.get('b'),false);
})(typeof window!=='undefined'?window:this);
