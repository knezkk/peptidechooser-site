(function(){
var D=window.PCMP||{items:{},pairs:{}},I=D.items;
function e(s){return String(s==null?'':s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
function num(t){var m=String(t||'').replace(/,/g,'').match(/[\d.]+/);return m?parseFloat(m[0]):null;}
function money(n){return '$'+Math.round(n).toLocaleString('en-US');}
var GN={"hair":"Hair loss","skin":"Skin","weight-loss":"Weight loss","muscle":"Muscle","recovery":"Healing","libido":"Sex drive","longevity":"Longevity","growth-hormone":"Growth hormone","sleep":"Sleep","energy":"Energy","testosterone":"Testosterone"};
var CHIP={ok:'chip-ok',warn:'chip-warn',info:'chip-info'};
var CK='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>';
var TIPS={status:'FDA approved: a product passed FDA review for a stated use. Pharmacy-made: a licensed pharmacy may make it for one patient on a prescription. Not approved: no approved product; often sold as research-use vials.',
use:'What it is approved for, or what it is sold for when there is no approval.',forms:'The forms sold by the clinics and shops we track, plus the form of any approved product.',
se:'The most common side effects listed on each FDA label. Ask a doctor or pharmacist about your own risk.',bw:'The strongest warning the FDA puts on a label. For GLP-1 medicines it is about thyroid tumors seen in rodents; it is unknown whether they happen in people.',
clinic:'The cheapest monthly plan at the online clinics we track, membership included when shown. A doctor prescribes it.',ncl:'How many of the online clinics we track prescribe it.',
shop:'The lowest price per mg at research-use shops. Their vials are labelled for lab use, not for people.',letters:'FDA warning letters we track that name this substance. The letters are about sellers and their advertising, not about the medicine itself.'};
function tip(t){return '<span class="tt tt-i" tabindex="0" role="note" aria-label="'+e(t)+'" data-tt="'+e(t)+'">i</span>';}
function lab(t,k){var w=t.split(' '),last=w.pop();return '<th scope="row">'+e(w.join(' '))+(w.length?' ':'')+'<span class="nw">'+e(last)+(k?tip(TIPS[k]):'')+'</span></th>';}
function av(x,c){var n=x.n,t=n.indexOf('-')>0&&n.split('-')[0].length<=4?n.split('-')[0].slice(0,4):n.split(' ')[0].replace(/[^A-Za-z0-9+]/g,'').slice(0,2);return '<span class="cv-av '+c+'" aria-hidden="true">'+e(t)+'</span>';}
function chip(x){var c='<span class="chip '+(CHIP[x.st]||'chip-neutral')+(x.stn?' tt" tabindex="0" data-tt="'+e(x.stn):'')+'">'+e(x.stl)+'</span>';return c;}
function cf(x){return num(x.cf);}
function card(x,s){
  var price,act;
  if(x.pt){price='<p class="cv-p"><b class="tt" tabindex="0" data-tt="'+e(TIPS.clinic)+'">'+e(x.cf||money(x.pt.p)+'/mo')+'</b></p>';
    act='<a class="btn btn-action cv-go" href="'+e(x.pt.out)+'" target="_blank" rel="sponsored noopener" aria-describedby="new-tab" data-ev="paid_link_click" data-ev-seller="'+e(x.pt.cl)+'" data-ev-placement="compare any two">Get '+e(x.n)+' at '+e(x.pt.n)+'<span class="cv-go-p"> · '+money(x.pt.p)+'/mo</span> <span aria-hidden="true">↗</span></a>'
      +(Math.max(x.nall||0,x.ncl||0)>1?'<a class="cv-all-l" href="'+e(x.buy)+'">All '+Math.max(x.nall||0,x.ncl||0)+' clinics with '+e(x.n)+' <span aria-hidden="true">→</span></a>':'')+'<span class="cv-paid">Paid link</span>';}
  else if(x.cf){price='<p class="cv-p"><b class="tt" tabindex="0" data-tt="'+e(TIPS.clinic)+'">'+e(x.cf)+'</b></p>';act='<a class="btn btn-action cv-go" href="'+e(x.buy)+'">See clinics<span class="cv-go-n"> for '+e(x.n)+'</span></a>';}
  else{price='<p class="cv-p cv-p-none"><b class="tt" tabindex="0" data-tt="None of the online clinics we track sell it.">Not sold</b></p>';act='<a class="btn btn-line cv-go" href="'+e(x.href)+'">About '+e(x.n)+'</a>';}
  return '<div class="cv-card cv-'+s+'">'+av(x,'cv-av-'+s)+'<h2 class="cv-n"><a href="'+e(x.href)+'">'+e(x.n)+'</a></h2><p class="cv-s">'+(e(x.sub)||'&nbsp;')+'</p>'+chip(x)+price+act+'</div>';
}
function winner(A,B,key){
  if(!CMP&&key!=='status')return null;
  if(key==='status'){if((A.st==='ok')!==(B.st==='ok'))return [A.st==='ok'?A:B,'FDA approved'];return null;}
  if(key==='clinic'){var a=cf(A),b=cf(B);if(a&&b&&a!==b){var w=a<b?A:B;return [w,money(Math.abs(a-b))+'/mo less'];}if(a&&!b)return [A,'Only one sold by clinics'];if(b&&!a)return [B,'Only one sold by clinics'];return null;}
  if(key==='ncl'){var c=A.ncl||0,d=B.ncl||0;if(c!==d){var n=Math.abs(c-d);return [c>d?A:B,n+' more clinic'+(n!==1?'s':'')];}return null;}
  if(key==='let'){if(A.let!=null&&B.let!=null&&A.let!==B.let){var m=Math.abs(A.let-B.let);return [A.let<B.let?A:B,m+' fewer letter'+(m!==1?'s':'')];}return null;}
  return null;
}
function dw(w,A){return '<span class="sdw sdw-'+(w[0]===A?'a':'b')+'"><span class="sdw-n">'+e(w[0].n)+'</span><span class="sdw-d">'+CK+e(w[1])+'</span></span>';}
function same(){return '<span class="sd sd-s">Same</span>';}
function none(){return '<span class="sd-none">No simple difference</span>';}
function val(x,key,win){
  var v;
  if(key==='status')v=chip(x);
  else if(key==='use')v=e(x.use||'Not listed');
  else if(key==='forms')v=x.forms.length?'<span class="cv-fs">'+x.forms.map(function(f){return '<span class="cv-f">'+e(f)+'</span>';}).join('')+'</span>':'<span class="cv-na">Not listed</span>';
  else if(key==='clinic')v=x.cf?'<b>'+e(x.cf)+'</b>'+(x.cw?'<small>'+e(x.cw)+'</small>':''):'<span class="cv-na">Not sold</span>';
  else if(key==='ncl')v='<b>'+(x.ncl||0)+'</b>';
  else if(key==='shop')v=x.shop?'<b>'+e(x.shop)+'</b>'+(x.shopn?'<small>lowest of '+e(x.shopn)+'</small>':''):'<span class="cv-na">Not listed</span>';
  else if(key==='let')v=x.let!=null?'<b>'+x.let+'</b>':'<span class="cv-na">Not listed</span>';
  return '<td class="sv'+(win?' sv-w':'')+'" data-n="'+e(x.n)+'">'+v+'</td>';
}
function seCell(x,o){
  if(!x.se)return '<td class="sv" data-n="'+e(x.n)+'"><span class="cv-na">No FDA label</span></td>';
  var ol=o.se?o.se.l:[],l=x.se.l;
  var ch=l.slice(0,8).map(function(s){return '<span class="cv-f'+(o.se&&ol.indexOf(s)<0?' cv-f-u':'')+'">'+e(s)+'</span>';}).join('');
  return '<td class="sv" data-n="'+e(x.n)+'"><span class="cv-fs">'+ch+'</span>'+(l.length>8?'<small>+'+(l.length-8)+' more on the label</small>':'')
    +'<small>From the '+e(x.se.lbl)+' label · <a href="'+e(x.se.u)+'" target="_blank" rel="noopener nofollow" aria-describedby="new-tab">FDA label <span aria-hidden="true">↗</span></a></small></td>';
}
var CMP=true;
function render(a,b){
  var A=I[a],B=I[b];if(!A||!B||a===b)return '';
  CMP=!(A.g.length&&B.g.length&&!A.g.some(function(g){return B.g.indexOf(g)>=0;}));
  var rows='',grp=function(n){rows+='<tr class="sg"><th scope="rowgroup">'+e(n)+'</th><td class="sv"></td><td class="sv"></td><td class="sdc"></td></tr>';};
  grp('The basics');
  var w=winner(A,B,'status');
  rows+='<tr'+(A.stl===B.stl?' class="s-same"':'')+'>'+lab('FDA status','status')+val(A,'status',w&&w[0]===A)+val(B,'status',w&&w[0]===B)+'<td class="sdc">'+(A.stl===B.stl?same():w?dw(w,A):none())+'</td></tr>';
  var su=A.use&&A.use!=='Not listed'&&A.use===B.use;
  rows+='<tr>'+lab(A.uselbl||B.uselbl?'Approved for':'What it does','use')+val(A,'use')+val(B,'use')+'<td class="sdc">'+(su?same():none())+'</td></tr>';
  var fa=A.forms,fb=B.forms,oa=fa.filter(function(f){return fb.indexOf(f)<0;}),ob=fb.filter(function(f){return fa.indexOf(f)<0;}),fd;
  if(!fa.length||!fb.length)fd=none();else if(!oa.length&&!ob.length)fd=same();
  else fd=[[A,oa],[B,ob]].filter(function(p){return p[1].length;}).map(function(p){return '<span class="sdw sdw-'+(p[0]===A?'a':'b')+'"><span class="sdw-n">Only '+e(p[0].n)+'</span><span class="sd sd-o">'+e(p[1].join(', '))+'</span></span>';}).join('');
  rows+='<tr>'+lab('How you take it','forms')+val(A,'forms')+val(B,'forms')+'<td class="sdc">'+fd+'</td></tr>';
  if(A.se||B.se){var sd;if(A.se&&B.se){var sh=A.se.l.filter(function(s){return B.se.l.indexOf(s)>=0;});sd=A.se.lbl===B.se.lbl?'<span class="sd sd-s">Same label</span>':(sh.length?'<span class="sdw"><span class="sdw-n">Both</span><span class="sd sd-s">'+e(sh.slice(0,4).join(', '))+'</span></span>':none());}
    else sd='<span class="sd sd-o">Only '+e((A.se?A:B).n)+' has an FDA label</span>';
    rows+='<tr>'+lab('Most common side effects','se')+seCell(A,B)+seCell(B,A)+'<td class="sdc">'+sd+'</td></tr>';}
  else rows+='<tr class="s-soon">'+lab('Side effects','se')+'<td class="sv" colspan="2"><span class="cv-na">Neither has an FDA label that lists side effects</span></td><td class="sdc"></td></tr>';
  if(A.bw||B.bw){var bc=function(x){return '<td class="sv" data-n="'+e(x.n)+'">'+(x.bw?'<b class="bw">'+e(x.bw)+'</b>':'<span class="cv-na">'+(x.st==='ok'?'None':'No FDA label')+'</span>')+'</td>';};
    rows+='<tr'+(A.bw===B.bw?' class="s-same"':'')+'>'+lab('FDA boxed warning','bw')+bc(A)+bc(B)+'<td class="sdc">'+(A.bw===B.bw?same():'<span class="sd sd-o">Only '+e((A.bw?A:B).n)+'</span>')+'</td></tr>';}
  grp('Price and where to get it');
  [['Online clinics from','clinic','clinic'],['Clinics that prescribe it','ncl','ncl']].concat(A.shop||B.shop?[['Research-use shops from','shop','shop']]:[]).concat(A.let!=null||B.let!=null?[['FDA warning letters','let','letters']]:[]).forEach(function(r){
    var key=r[1],sm=(key==='ncl'&&(A.ncl||0)===(B.ncl||0))||(key==='let'&&A.let!=null&&A.let===B.let),w=sm||key==='shop'?null:winner(A,B,key);
    rows+='<tr'+(sm?' class="s-same"':'')+'>'+lab(r[0],r[2])+val(A,key,w&&w[0]===A)+val(B,key,w&&w[0]===B)+'<td class="sdc">'+(sm?same():w?dw(w,A):none())+'</td></tr>';
  });
  var fb2=function(x){return x.pt?'<a class="btn btn-action btn-sm" href="'+e(x.pt.out)+'" target="_blank" rel="sponsored noopener" aria-describedby="new-tab">Get it at '+e(x.pt.n)+' <span aria-hidden="true">↗</span></a>':x.cf?'<a class="btn btn-action btn-sm" href="'+e(x.buy)+'">See clinics</a>':'<a class="btn btn-line btn-sm" href="'+e(x.href)+'">About '+e(x.n)+'</a>';};
  var table='<div class="cv-tw st-w"><table class="st"><caption class="pv-sr">'+e(A.n)+' and '+e(B.n)+' side by side, with the difference</caption><colgroup><col class="c-l"><col class="c-v"><col class="c-v"><col class="c-d"></colgroup>'
    +'<thead><tr><td class="s-corner"></td><th scope="col" class="sh-a"><a href="'+e(A.href)+'">'+av(A,'cv-av-a')+'<span>'+e(A.n)+'</span></a></th><th scope="col" class="sh-b"><a href="'+e(B.href)+'">'+av(B,'cv-av-b')+'<span>'+e(B.n)+'</span></a></th><th scope="col" class="sdc">Difference</th></tr></thead>'
    +'<tbody>'+rows+'</tbody><tfoot><tr><td class="s-corner"></td><td>'+fb2(A)+'</td><td>'+fb2(B)+'</td><td class="sdc"></td></tr></tfoot></table></div>';
  // question cards
  var q=[];
  if((A.st==='ok')!==(B.st==='ok')){var wf=A.st==='ok'?A:B;q.push(['FDA approved?',wf.n,'Only '+e(wf.n)+' has an approved product']);}
  else q.push(['FDA approved?',A.st==='ok'?'Both':'Neither','']);
  var pa=cf(A),pb=cf(B);
  if(!CMP){q.push(['Used for the same thing?','No','Different goals']);}
  else if(pa&&pb&&pa!==pb){var wc=pa<pb?A:B,lc=wc===A?B:A;q.push(['Which is cheaper?',wc.n,e(wc.cf)+' vs '+e(lc.cf)+' · <span class="qd">'+money(Math.abs(pa-pb))+'/mo less</span>']);}
  else if(pa&&pb)q.push(['Which is cheaper?','Same price','Both from '+e(A.cf)]);
  else if(pa||pb){var ws=pa?A:B;q.push(['Sold by online clinics?','Only '+ws.n,'From '+e(ws.cf)]);}
  else q.push(['Sold by online clinics?','Neither','']);
  if(CMP&&(A.ncl||0)!==(B.ncl||0)){var wn=(A.ncl||0)>(B.ncl||0)?A:B,ln=wn===A?B:A;q.push(['Easier to get?',wn.n,(wn.ncl||0)+' clinics vs '+(ln.ncl||0)+' · <span class="qd">'+((wn.ncl||0)-(ln.ncl||0))+' more</span>']);}
  if(CMP&&A.let!=null&&B.let!=null&&A.let!==B.let){var wl=A.let<B.let?A:B,ll=wl===A?B:A;q.push(['Fewer FDA warning letters?',wl.n,wl.let+' vs '+ll.let+' letters · <span class="qd">'+(ll.let-wl.let)+' fewer</span>']);}
  var cards=q.slice(0,4).map(function(c){return '<li class="cv-w cv-q'+(/^(Both|Neither|Same price)$/.test(c[1])?' cv-q-tie':'')+'"><span class="cv-wk">'+e(c[0])+'</span><b class="cv-wv">'+e(c[1])+'</b><span class="cv-wn">'+c[2]+'</span></li>';}).join('');
  var shared=A.g.filter(function(g){return B.g.indexOf(g)>=0;}),note='';
  var gl=function(x){return x.g.map(function(g){return '<a href="/'+g+'/">'+e((GN[g]||g).toLowerCase())+'</a>';}).join(', ');};
  if(!CMP)note='<div class="cvx-warn" role="note"><b>These two are used for different things.</b> <span>'+e(A.n)+': '+gl(A)+'. '+e(B.n)+': '+gl(B)+'. One does not replace the other, so compare options for your goal instead.</span></div>';
  return note+'<div class="cv-cards">'+card(A,'a')+'<span class="cv-x" aria-hidden="true">vs</span>'+card(B,'b')+'</div>'
    +'<ul class="cv-wins" aria-label="Who wins on what">'+cards+'</ul>'
    +'<h2 class="cv-h">Side by side</h2>'+table
    +'<p class="cvx-note">Facts we track, not advice about your health. A doctor decides what fits you.</p>';
}
window.PCMP_render=render;
var root=document.getElementById('cvx-root'),fa=document.getElementById('cvx-a'),fb=document.getElementById('cvx-b'),h1=document.getElementById('cvx-h1'),form=document.getElementById('cvx-f');
if(!root)return;
function show(a,b,push){
  if(!I[a]||!I[b]){root.innerHTML='<p class="cvx-empty">Pick two peptides above to see them side by side.</p>';h1.textContent='Compare two peptides';return;}
  if(a===b){root.innerHTML='<p class="cvx-empty">Pick two different peptides.</p>';return;}
  var full=D.pairs[a+'|'+b];
  h1.textContent=I[a].n+' vs '+I[b].n;document.title=I[a].n+' vs '+I[b].n+': side by side | Peptide Chooser';
  root.innerHTML=(full?'<p class="cvx-full"><a href="'+full+'">Read the full '+e(I[a].n)+' vs '+e(I[b].n)+' comparison, with sources <span aria-hidden="true">→</span></a></p>':'')+render(a,b);
  fa.value=a;fb.value=b;
  if(push&&history.replaceState)history.replaceState(null,'','?a='+encodeURIComponent(a)+'&b='+encodeURIComponent(b));
}
form.addEventListener('submit',function(ev){ev.preventDefault();var a=fa.value,b=fb.value;if(!a||!b)return;if(a===b){root.innerHTML='<p class="cvx-empty">Pick two different peptides.</p>';return;}
  if(D.pairs[a+'|'+b]){location.href=D.pairs[a+'|'+b];return;}show(a,b,true);});
document.getElementById('cvx-swap').addEventListener('click',function(){var a=fa.value;fa.value=fb.value;fb.value=a;if(fa.value&&fb.value)show(fa.value,fb.value,true);});
var u=new URLSearchParams(location.search);show(u.get('a'),u.get('b'),false);
})();
