"""Builds the static Peptide Chooser site into ./dist. Run: python3 build.py

Design source: design/tokens.json and design/bundle.css (copies of the Master 1 design book).
Numbers source: data/site.json. Nothing numeric is typed into a template.
"""
from pathlib import Path
import hashlib
import json
import os
import sys
import re
from html import escape, unescape
from urllib.parse import urlparse
import shutil
import rating as RATING
import subprocess
from datetime import date

import guides
import parts
import home
import paid
import offers

ROOT = Path(__file__).parent
DIST = ROOT / "dist"
SITE = "https://peptidechooser.com"
EMAIL = "hello@peptidechooser.com"
AUTHOR = "Peptide Chooser editorial team"

# SITE_JSON points at another data file (a local preview with database rows); the deploy always reads data/site.json.
DATA = json.loads(Path(os.environ.get("SITE_JSON") or ROOT / "data" / "site.json").read_text(encoding="utf-8"))
# A seller's display name from data/seller_names.json (queue block 39): set on every row that carries its slug, so pages,
# windows, the search index and the paid links all read the same name; the slug stays.
SELLER_NAMES = ({k: v["name"] for k, v in json.loads((ROOT / "data" / "seller_names.json").read_text(encoding="utf-8"))["sellers"].items()}
                if (ROOT / "data" / "seller_names.json").exists() else {})


SELLER_DB_NAMES = {}  # the database name of a renamed seller, for addresses built from a name (compare pages)


def _rename_sellers(x):
    if isinstance(x, dict):
        if x.get("seller_slug") in SELLER_NAMES and "seller_name" in x:
            SELLER_DB_NAMES.setdefault(x["seller_slug"], x["seller_name"])
            x["seller_name"] = SELLER_NAMES[x["seller_slug"]]
        for v in x.values():
            _rename_sellers(v)
    elif isinstance(x, list):
        for v in x:
            _rename_sellers(v)


_rename_sellers(DATA)
# Draft pages (owner queue block 14, wave B, 8 Nov 2026): goals, legal rows and their sources in data/drafts.json join the
# data only when PC_DRAFTS=1, so a merge publishes nothing; going live moves an entry into site.json after ODOBRENO SEO.
if os.environ.get("PC_DRAFTS") and (ROOT / "data" / "drafts.json").exists():
    _drafts = json.loads((ROOT / "data" / "drafts.json").read_text(encoding="utf-8"))
    DATA["goals"] += _drafts.get("goals", [])
    for _g in DATA["goals"]:  # proposed changes to a live goal (block 14: /longevity/ without "energy"), drafts only
        _g.update(_drafts.get("goal_changes", {}).get(_g["slug"], {}))
        # rows added to a live goal (block 19: the third signal for cagrilintide, orforglipron and IGF-1 LR3), with their sources
        _add = _drafts.get("goal_rows", {}).get(_g["slug"], {})
        _g["peptides"] = _g["peptides"] + _add.get("peptides", [])
        if _add.get("sources"):
            _g["sources"] = _g.get("sources", []) + _add["sources"]
    DATA["legal"]["rows"] += _drafts.get("legal_rows", [])
    DATA["legal"]["sources"] += _drafts.get("legal_sources", [])
    DATA["subpages"] = (DATA.get("subpages") or []) + _drafts.get("subpages", [])
    # Group pages in the list layout (group.md, List layout; owner queue block 20, wave D): a group's members are the
    # database's substances of its class (site.substances.substance_class). A member without a database status gets the
    # group's checked status as its own hand row: no page of its own, shown only in the group's table.
    DATA["list_groups"] = (DATA.get("list_groups") or []) + _drafts.get("list_groups", [])
# Live list-layout groups sit in site.json (/bioregulators/ from 11 Nov 2026, owner: waves C and D go live), drafts join above.
_with_db = {r["substance_slug"] for r in DATA.get("legal_db") or []}
for _lg in DATA.get("list_groups") or []:
    DATA["legal"]["rows"] += [dict(_lg["status"], peptide=s["canonical_name"], substances=[s["substance_slug"]], no_page=True, goal_only=True)
                              for s in DATA.get("substances") or [] if s.get("substance_class") == _lg["class"] and s["substance_slug"] not in _with_db]
# The HHS compounding policy of 30 Oct 2026 is worded once, in legal.hhs_policy (owner queue block 4, 7 Nov 2026): every
# {hhs_<key>} in the data is that entry's text, so no page types its own version.
HHS = DATA["legal"].get("hhs_policy") or {}
if HHS:
    _raw = json.dumps(DATA, ensure_ascii=False)
    for _k, _v in HHS.items():
        if isinstance(_v, str):
            _raw = _raw.replace("{hhs_" + _k + "}", json.dumps(_v, ensure_ascii=False)[1:-1])
    DATA = json.loads(_raw)
    HHS = DATA["legal"]["hhs_policy"]

# Task 4C prep (site map rules, section 8; owner task 23, 8 Nov 2026): site.seller_redirects (old slug, new slug), empty until
# the owner runs the 4C-day script. Each row moves the seller to its new address everywhere: every `seller_slug` in the
# data and every /sellers/<old>/ in its text, so links, comparison pages and the sitemap use the new one; _redirects gets the
# 301. With no rows the output is unchanged.
SELLER_MOVES = {r["old_slug"]: r["new_slug"] for r in DATA.get("seller_redirects") or []
                if r.get("old_slug") and r.get("new_slug") and r["old_slug"] != r["new_slug"]}


def _move_sellers(x):
    if isinstance(x, dict):
        return {k: (SELLER_MOVES.get(v, v) if k in ("seller_slug", "other_seller_slug") and isinstance(v, str) else _move_sellers(v))
                for k, v in x.items()}  # other_seller_slug: site.cheapest_elsewhere (queue block 48)
    if isinstance(x, list):
        return [_move_sellers(v) for v in x]
    if isinstance(x, str) and "/sellers/" in x:
        return re.sub(r"/sellers/([a-z0-9-]+)/", lambda m: f"/sellers/{SELLER_MOVES.get(m.group(1), m.group(1))}/", x)
    return x


if SELLER_MOVES:
    DATA = _move_sellers(DATA)


def resolve_successors(pairs):
    """{closed seller: the last open seller its successor chain reaches} (queue block 46, 19 Nov 2026). A successor that is
    itself closed is followed to the next one; a chain that loops back never reaches an open seller and is left out."""
    nxt = {o: n for o, n in pairs if o and n and o != n}
    out = {}
    for old in nxt:
        seen, cur = {old}, nxt[old]
        while cur in nxt and cur not in seen:
            seen.add(cur)
            cur = nxt[cur]
        if cur not in nxt:
            out[old] = cur
    return out


# A closed seller with a successor (owner, queue block 46, 19 Nov 2026; site.seller_successors from
# sellers.successor_seller_id): its page, its offer pages and its comparison pages get a 301 to the successor, the same way a
# seller move does (_redirects plus a fallback page), and it gets no archive page. A closed seller without one keeps its
# archive page.
SUCCESSORS = resolve_successors((r.get("old_slug"), r.get("new_slug")) for r in DATA.get("seller_successors") or [])


def successor_moves(live_paths, built_page):
    """(old path, new path) for every live page of a closed seller in SUCCESSORS: /sellers/<old>/ and /sellers/<old>/<x>/ go
    to the same page of the successor when it is built, else to /sellers/<new>/; /compare/<a>-vs-<old>/ goes to its twin with
    the successor (names in alphabetical order) when built, else to /sellers/<new>/. A path the build has is never moved."""
    moves = {}
    for old, new in SUCCESSORS.items():
        moves[f"/sellers/{old}/"] = f"/sellers/{new}/"
        for p in sorted(live_paths):
            if built_page(p):
                continue
            m = re.fullmatch(rf"/sellers/{re.escape(old)}/([a-z0-9-]+)/", p)
            if m:
                twin = f"/sellers/{new}/{m.group(1)}/"
                moves[p] = twin if built_page(twin) else f"/sellers/{new}/"
            m = re.fullmatch(r"/compare/([a-z0-9-]+)-vs-([a-z0-9-]+)/", p)
            if m and old in m.groups():
                other = m.group(2) if m.group(1) == old else m.group(1)
                twin = "/compare/{}-vs-{}/".format(*sorted((other, new)))
                moves[p] = twin if other != new and built_page(twin) else f"/sellers/{new}/"
    return {o: n for o, n in moves.items() if not built_page(o)}


def hhs_sentence(what):
    """The policy in one sentence for the peptides named in `what` ("BPC-157 and TB-500"), from legal.hhs_policy."""
    return HHS["sentence"].replace("{what}", what) if HHS else ""
TOKENS = json.loads((ROOT / "design" / "tokens.json").read_text(encoding="utf-8"))
LIVE_GOALS = [g for g in DATA["goals"] if g.get("live")]
# the newest data date of this build: the database pull when connected, else the hand-checked date (owner, Q1 a, 2 Nov 2026)
DATA_CHECKED = max(DATA["checked"], (DATA.get("pulled_at") or "")[:10])
COLOR = {t["name"]: t["value"] for t in TOKENS["color"]["tokens"]}


def nice_date(iso):
    """US date (queue block 38, owner 14 Nov 2026): "Nov 13, 2026"."""
    d = date.fromisoformat(str(iso)[:10])
    return f"{d.strftime('%b')} {d.day}, {d.year}"


# The one date helper for written dates (queue block 38, rule 11.8 changed 14 Nov 2026): every "13 Nov 2026" and
# "22 April 2025" a page shows, also in text from the data or the database, becomes "Nov 13, 2026" and "April 22, 2025";
# "23 and 24 July 2026" becomes "July 23 and 24, 2026". Month-only dates ("Oct 2026") and ISO dates stay as they are.
_US_MONTH = r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|Sept?(?:ember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
_DAY_FIRST = re.compile(rf"\b(\d{{1,2}})((?: and | to |-|\u2013)\d{{1,2}})? ({_US_MONTH})(\.?) (\d{{4}})\b")


def us_dates(text):
    return _DAY_FIRST.sub(lambda m: f"{m[3]}{m[4]} {m[1]}{m[2] or ''}, {m[5]}", text)


def us_dates_dist():
    """Rewrites the built pages, the goal windows and the search index once, after everything is written."""
    for f in [*DIST.rglob("*.html"), *(DIST / "windows").glob("*.json"), DIST / "search-index.json"]:
        if f.exists():
            t = f.read_text(encoding="utf-8")
            u = us_dates(t)
            if u != t:
                f.write_text(u, encoding="utf-8")


CHECKED = nice_date(DATA["checked"])


def text_changed(*ranges):
    """The date of the last commit that changed these lines (owner answer Q2 b, 4 Nov 2026): "Last updated" on /privacy/ and
    /disclosure/, never typed. Each range is (first line regex, last line regex, file). A shallow clone would give the wrong
    date, so the build stops; lines with no commit yet take the newest commit's date, never the build clock."""
    def git(*args):
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    if git("rev-parse", "--is-shallow-repository").stdout.strip() == "true":
        sys.exit("build.py: a shallow clone has no text dates; check out with fetch-depth 0")
    dates = [git("log", "-1", "-s", "--format=%cs", "-L", f"/{a}/,/{b}/:{f}").stdout.strip()[:10] for a, b, f in ranges]
    newest = git("log", "-1", "--format=%cs").stdout.strip()
    return nice_date(max(d or newest for d in dates))


GA4_ID = DATA.get("ga4_id", "")

# Google Analytics 4 with Consent Mode v2. Everything starts denied; the cookie notice (design book,
# Pages and buttons, item 6) flips analytics_storage to granted only after "Accept". The choice is kept
# in localStorage under "pc-consent" so the bar is shown once.
# Google's script loads only after "Accept" (now or on an earlier visit), so nothing reaches Google before consent, as the
# privacy policy says; consent mode alone still sent cookieless pings (design/site-polish, 2 Nov 2026).
# The search words (?q=) never reach Google: the address and the referrer are sent without them (pages/every-page.md, Measurement).
ANALYTICS = f"""<script>
window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}
gtag('consent','default',{{ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied',analytics_storage:'denied'}});
window.pcLoadGA=function(){{if(window.pcGA)return;window.pcGA=1;gtag('consent','update',{{analytics_storage:'granted'}});
function noq(u){{try{{var x=new URL(u);x.searchParams.delete('q');return x.href;}}catch(e){{return '';}}}}
gtag('set',{{page_location:noq(location.href),page_referrer:noq(document.referrer)}});
gtag('js',new Date());gtag('config','{GA4_ID}',{{anonymize_ip:true}});var s=document.createElement('script');s.async=true;
s.src='https://www.googletagmanager.com/gtag/js?id={GA4_ID}';document.head.appendChild(s);}};
try{{if(localStorage.getItem('pc-consent')==='yes')pcLoadGA();}}catch(e){{}}
</script>""" if GA4_ID else ""

COOKIE_BAR = """<div class="cookie" id="cookie" hidden role="region" aria-label="Cookie notice">
  <div class="wrap">
    <p>We use Google Analytics to count visits<span class="cookie-long"> and see which pages help</span>. No ads, no selling of data. <a href="/privacy/">Privacy policy</a></p>
    <div class="cookie-btns"><button class="btn btn-ink btn-sm" type="button" data-consent="yes">Accept</button><button class="btn btn-line btn-sm" type="button" data-consent="no">Reject</button></div>
  </div>
</div>
<script>
(function(){var b=document.getElementById('cookie'),s=null;try{s=localStorage.getItem('pc-consent');}catch(e){}
if(!s){b.hidden=false;}
b.addEventListener('click',function(e){var v=e.target.getAttribute('data-consent');if(!v)return;
try{localStorage.setItem('pc-consent',v);}catch(e){}
if(v==='yes'&&window.pcLoadGA){pcLoadGA();}
b.hidden=true;});})();
</script>""" if GA4_ID else ""


def slash_break(text):
    """A plan name like "Quad (Sildenafil/Tadalafil/Vardenafil)" may break after each slash, so a phone never scrolls sideways
    (check-layout, 8 Nov 2026: DudeMeds, RxSpan MD and Follicle Fuel plans). Only between text, never inside a tag."""
    return re.sub(r"(?<=[^\s<])/(?=[^\s>])", "/<wbr>", text)


def ev(name, **params):
    """The data attributes the events script reads (pages/every-page.md, Measurement): slugs and numbers only."""
    return f' data-ev="{name}"' + "".join(f' data-ev-{k}="{escape(str(v))}"' for k, v in params.items() if v not in (None, ""))


def page_type(path):
    """`page_type` of every event, on <body data-pt> (pages/every-page.md, Measurement)."""
    bits = path.strip("/").split("/")
    if path == "/":
        return "home"
    if len(bits) == 1 and bits[0] in {g["slug"] for g in ALL_GOALS}:
        return "goal"
    if bits[0] == "compare":
        return "compare"
    if bits[0] == "fda-warning-letters":
        return "letters"
    if bits[0] == "search":
        return "search"
    if bits[0] == "sellers":
        return "offer" if len(bits) == 3 else "seller"  # seller offers in their own file (site map rules, section 1) if len(bits) > 1 else "sellers"
    if bits[0] == "peptides" and len(bits) > 1:
        return "peptide"
    if bits[0] == "learn" and len(bits) > 1:
        return "guide"
    return "other"


def author_line(iso):
    """The one author line of every inner page (goal, seller, peptide, compare, guide, letters; pages.md, Rules that apply
    to every page): the team linked to /about/ and the newest data date the page shows."""
    return f'<p class="small meta"><a href="/about/">{AUTHOR}</a>. Checked {nice_date(iso)}.</p>'


# its own line under the author line on the goal and peptide pages (owner answer Q2 b, 3 Nov 2026)
SOURCE_LINE = '\n        <p class="small meta">Every claim links to its source.</p>'

# Design book, Motion. The head script marks the page for motion only when the visitor allows it; CSS then
# pre-hides what will be revealed. If GSAP has not started within 3 s, the mark is removed and everything shows.
# With JavaScript off or reduced motion on, nothing is ever hidden.
MOTION_HEAD = """<script>
(function(d){if(matchMedia('(prefers-reduced-motion: reduce)').matches)return;d.classList.add('motion');
setTimeout(function(){if(!window.pcMotion)d.classList.remove('motion');},3000);})(document.documentElement);
</script>"""
# Design book, Every page, Header: up to 900px the nav sits behind "Menu". The head script marks the page before it
# paints, so the closed menu never flashes; with JavaScript off the mark is missing and the links show as a wrapped row.
NAV_HEAD = "<script>document.documentElement.classList.add('nav-js');</script>"
NAV_SCRIPT = """// Header categories (pages.md, Every page, Header; owner task 3 Nov 2026): one open at a time. From 1180px a mouse opens
// a category on hover and closes it 250ms after leaving; a click, Enter or Space opens it too (a mouse click never closes
// one the hover opened). Arrow keys: left and right between the categories, down into the panel, up and down inside it.
// Escape, a click outside or focus leaving closes it. Under 1180px the same buttons open the accordion inside the Menu.
(function(){var cats=[].slice.call(document.querySelectorAll('.nav-cat'));if(!cats.length)return;
var btns=cats.map(function(c){return c.querySelector('.nav-cat-btn');}),wide=matchMedia('(min-width: 1180px)'),t=null,ptr='';
function cur(){for(var j=0;j<cats.length;j++)if(cats[j].classList.contains('open'))return j;return -1;}
function set(i){clearTimeout(t);cats.forEach(function(c,j){c.classList.toggle('open',j===i);btns[j].setAttribute('aria-expanded',j===i?'true':'false');});if(i>=0)place(i);}
// the card under its item (owner task 3 Nov 2026): left edge on the item's, moved left so it ends 24px inside the container
function place(i){var pn=cats[i].querySelector('.nav-panel'),h=document.querySelector('.site-head'),w=h&&h.querySelector('.wrap');if(!w)return;
if(!wide.matches){pn.style.left='';return;}var r=w.getBoundingClientRect(),cs=getComputedStyle(w),L=r.left+parseFloat(cs.paddingLeft),R=r.right-parseFloat(cs.paddingRight);
var x=Math.max(L,Math.min(btns[i].getBoundingClientRect().left,R-24-pn.offsetWidth));pn.style.left=Math.round(x-h.getBoundingClientRect().left)+'px';}
window.addEventListener('resize',function(){var i=cur();if(i>=0)place(i);});
function links(i){return [].slice.call(cats[i].querySelectorAll('.nav-panel a'));}
cats.forEach(function(c,i){var b=btns[i];
b.addEventListener('pointerdown',function(e){ptr=e.pointerType;});
b.addEventListener('click',function(){var m=ptr==='mouse'&&wide.matches;ptr='';set(m||cur()!==i?i:-1);});
c.addEventListener('pointerenter',function(e){if(e.pointerType==='mouse'&&wide.matches)set(i);});
c.addEventListener('pointerleave',function(e){if(e.pointerType==='mouse'&&wide.matches&&cur()===i){clearTimeout(t);t=setTimeout(function(){set(-1);},250);}});
b.addEventListener('keydown',function(e){var k=e.key,n=btns.length;
if(wide.matches&&(k==='ArrowRight'||k==='ArrowLeft')){e.preventDefault();var j=(i+(k==='ArrowRight'?1:n-1))%n;btns[j].focus();if(cur()>=0)set(j);}
else if(k==='ArrowDown'){e.preventDefault();set(i);var l=links(i);if(l[0])l[0].focus();}});
c.querySelector('.nav-panel').addEventListener('keydown',function(e){var l=links(i),p=l.indexOf(document.activeElement);if(p<0)return;
if(e.key==='ArrowDown'){e.preventDefault();l[(p+1)%l.length].focus();}
else if(e.key==='ArrowUp'){e.preventDefault();if(p===0)b.focus();else l[p-1].focus();}});});
document.addEventListener('click',function(e){if(cur()>=0&&!e.target.closest('.nav-cat,.nav-toggle'))set(-1);});
document.addEventListener('focusin',function(e){if(wide.matches&&cur()>=0&&!e.target.closest('.nav-cat'))set(-1);});
// registered before the Menu's own Escape, so the first Escape closes only the open category
document.addEventListener('keydown',function(e){var i=cur();if(e.key==='Escape'&&i>=0&&wide.matches){e.stopImmediatePropagation();set(-1);btns[i].focus();}});
wide.addEventListener('change',function(){set(-1);});
var tg=document.querySelector('.nav-toggle');if(tg)tg.addEventListener('click',function(){if(tg.getAttribute('aria-expanded')!=='true'&&cur()<0)set(0);});})();
(function(){var b=document.querySelector('.nav-toggle'),n=document.getElementById('site-nav');if(!b||!n)return;
function set(o){n.classList.toggle('open',o);b.setAttribute('aria-expanded',o?'true':'false');}
// opening the menu moves focus to its first visible link: the links come before the button in the page, so Tab alone
// would skip them (design/site-polish, 2 Nov 2026)
b.addEventListener('click',function(){var o=!n.classList.contains('open');set(o);if(o){var f=[].filter.call(n.querySelectorAll('a,button,input'),function(x){return x.offsetParent;})[0];if(f)f.focus();}});
n.addEventListener('click',function(e){if(e.target.closest('a'))set(false);});
// phones (owner task 3 Nov 2026, the 390px walkthrough): "Search" beside "Menu" opens the menu with the search field
// focused, and a tap anywhere outside the open menu closes it
var st=document.querySelector('.search-toggle'),q=document.getElementById('hs-q');
if(st&&q)st.addEventListener('click',function(){if(!n.classList.contains('open'))b.click();q.focus();});
document.addEventListener('click',function(e){if(n.classList.contains('open')&&!e.target.closest('#site-nav,.nav-toggle,.search-toggle,.head-search,.head-cta'))set(false);});
document.addEventListener('keydown',function(e){if(e.key==='Escape'&&n.classList.contains('open')){set(false);b.focus();}});})();
"""
# Measurement (pages/every-page.md, Measurement; owner decision 5 Nov 2026): what visitors click, in the cached nav.js. One gate,
# the page view's (window.pcGA, set only after "Accept"): without consent an event is dropped, never queued. One listener per
# kind on `document`, so windows loaded on demand are covered; capture, so it runs before a click moves or removes anything.
# Parameters come from data-ev-* attributes the build writes (slugs and numbers), never from what a visitor typed.
# The state filter (pages/windows.md, State filter; owner task 5 Nov 2026): the choice stays in this browser, never in the URL.
STATE_SCRIPT = r"""(function(){var K='pc_state',S={AL:'Alabama',AK:'Alaska',AZ:'Arizona',AR:'Arkansas',CA:'California',CO:'Colorado',CT:'Connecticut',DE:'Delaware',DC:'District of Columbia',FL:'Florida',GA:'Georgia',HI:'Hawaii',ID:'Idaho',IL:'Illinois',IN:'Indiana',IA:'Iowa',KS:'Kansas',KY:'Kentucky',LA:'Louisiana',ME:'Maine',MD:'Maryland',MA:'Massachusetts',MI:'Michigan',MN:'Minnesota',MS:'Mississippi',MO:'Missouri',MT:'Montana',NE:'Nebraska',NV:'Nevada',NH:'New Hampshire',NJ:'New Jersey',NM:'New Mexico',NY:'New York',NC:'North Carolina',ND:'North Dakota',OH:'Ohio',OK:'Oklahoma',OR:'Oregon',PA:'Pennsylvania',RI:'Rhode Island',SC:'South Carolina',SD:'South Dakota',TN:'Tennessee',TX:'Texas',UT:'Utah',VT:'Vermont',VA:'Virginia',WA:'Washington',WV:'West Virginia',WI:'Wisconsin',WY:'Wyoming'},cur='';
try{cur=localStorage.getItem(K)||'';}catch(x){}if(!S[cur])cur='';
function one(s){if(s.options.length<2)Object.keys(S).sort(function(a,b){return S[a].localeCompare(S[b]);}).forEach(function(k){var o=document.createElement('option');o.value=k;o.textContent=k+' '+S[k];s.appendChild(o);});
s.value=cur||'all';s.closest('.state-filter').hidden=false;var id=s.getAttribute('data-state-for'),r=id?document.getElementById(id):s.closest('[data-state-root]');if(!r)return;
var all={},ok={};[].forEach.call(r.querySelectorAll('tr[data-clinic]'),function(t){var c=t.getAttribute('data-clinic'),out=cur&&(' '+(t.getAttribute('data-no')||'')+' ').indexOf(' '+cur+' ')>=0;
all[c]=1;if(out)t.setAttribute('data-state-out','');else{t.removeAttribute('data-state-out');ok[c]=1;}});
var n=r.querySelector('.state-n');if(n){var w=s.getAttribute('data-noun'),m=Object.keys(all).length,x=m-Object.keys(ok).length;n.hidden=!cur;
n.textContent=!cur?'':x?x+' of '+m+' '+w+' '+(x===1?'does':'do')+' not ship to '+S[cur]:'No '+w.slice(0,-1)+' here is known to skip '+S[cur];}}
function paint(){[].forEach.call(document.querySelectorAll('select[data-state]'),one);}
window.pcState=paint;
document.addEventListener('change',function(e){var s=e.target;if(!s.matches||!s.matches('select[data-state]'))return;cur=s.value==='all'?'':s.value;try{if(cur)localStorage.setItem(K,cur);else localStorage.removeItem(K);}catch(x){}paint();document.dispatchEvent(new Event('pc-state'));});
paint();if(cur)document.dispatchEvent(new Event('pc-state'));})();
"""
EVENTS_SCRIPT = r"""
(function(){var path=location.pathname,pt=document.body&&document.body.getAttribute('data-pt')||'other',bits=path.split('/'),base={page_type:pt,page_path:path};
if(pt==='seller')base.seller=bits[2];if(pt==='peptide')base.substance=bits[2];if(pt==='goal')base.goal=bits[1];
function send(n,o){try{if(!window.pcGA)return;var p={},k;for(k in base)p[k]=base[k];for(k in o)if(o[k]||o[k]===0)p[k]=o[k];gtag('event',n,p);}catch(x){}}
window.pcEv=send;
function own(el){var o={},g=el.closest('[data-goal]');[].forEach.call(el.attributes,function(a){if(a.name.indexOf('data-ev-')===0)o[a.name.slice(8)]=/^\d+(\.\d+)?$/.test(a.value)?Number(a.value):a.value;});
if(g&&!o.goal)o.goal=g.getAttribute('data-goal');return o;}
function typed(s){var i=document.querySelector(s);return i?i.value.trim().length:0;}
function letter(a){var m=/\/warning-letters\/([^\/]+)/.exec(a.pathname);return m&&m[1].indexOf('about-')!==0?m[1].slice(0,100):'none';}
document.addEventListener('click',function(e){try{var t=e.target;if(!t||!t.closest)return;
var a=t.closest('a[href]'),el=t.closest('[data-ev]'),c=t.closest('[data-card]'),f=t.closest('button[data-filter]'),r=t.closest('#hs-list a,#sp-results a');
if(a&&/(^|\.)fda\.gov$/.test(a.hostname))send('outbound_fda',{letter:letter(a)});
if(c&&t.closest('a,button')&&!t.closest('.ref'))send('decision_card_click',{card:c.getAttribute('data-card')});
var gp=t.closest('#nav-p-goal .nav-col a[href],#nav-p-goal .pv-groups a.pv-link[href]');if(gp)send('goal_pick',{goal:gp.pathname.split('/')[1]});
if(r){var k=r.querySelector('.chip');send('search_query',{query_length:typed(r.closest('#hs-list')?'#hs-q':'#sp-q'),result_type:k?k.textContent.toLowerCase():'other'});}
if(f&&!(f.classList.contains('seg-b')&&f.getAttribute('aria-pressed')==='true'))send('filter_change',{filter:f.getAttribute('data-filter'),value:f.getAttribute('data-value')});
if(el&&el.tagName!=='FORM'&&el.getAttribute('aria-pressed')!=='true'){var o=own(el),n=el.getAttribute('data-ev');
if(n==='paid_link_click'){o.transport_type='beacon';if(c)o.placement='decision card';}send(n,o);}
}catch(x){}},true);
document.addEventListener('change',function(e){try{var i=e.target;if(i&&i.getAttribute&&i.getAttribute('data-filter')&&i.tagName!=='BUTTON')send('filter_change',{filter:i.getAttribute('data-filter'),value:i.getAttribute('data-value')||i.value});}catch(x){}},true);
document.addEventListener('submit',function(e){try{var f=e.target;if(f.matches('.head-search,#sp-form')){var n=f.querySelector('input').value.trim().length;if(n)send('search_query',{query_length:n,result_type:'page'});}
else if(f.getAttribute('data-ev')==='newsletter_submit')send('newsletter_submit',{});}catch(x){}},true);})();
"""
# one cached file for every page instead of 4 KB inline on each (Home stays under its 60 KB check with the card menu)
NAV_JS = '<script src="/assets/nav.js" defer></script>'
# Design book, Every page, Header, Search (owner task 2 Nov 2026): a plain field right of the links on wide screens, the first
# item inside the phone Menu. Typing filters /search-index.json in the page (no library): at most 8 results under the field,
# arrow keys move, Enter opens the chosen one (none chosen: the form goes to /search/), Escape closes. With JavaScript off
# the form submits to /search/?q=... . window.pcSearch is shared with the /search/ page.
SEARCH_FORM = ('<form class="head-search" role="search" action="/search/" method="get">'
               '<label class="vh" for="hs-q">Search a peptide or seller</label>'
               '<input class="input" id="hs-q" name="q" type="search" placeholder="Search a peptide or seller" autocomplete="off" '
               'role="combobox" aria-expanded="false" aria-controls="hs-list" aria-autocomplete="list">'
               '<ul class="search-list" id="hs-list" role="listbox" aria-label="Search results" hidden></ul>'
               '<p class="vh search-n" role="status" aria-live="polite"></p></form>')
SEARCH_JS = """<script>
(function(){var idx=null,wait=[],ORDER={Goal:0,Peptide:1,Seller:2,Clinic:3,Comparison:4,Guide:5,Page:6};
function load(cb){if(idx)return cb(idx);wait.push(cb);if(wait.length>1)return;
fetch('/search-index.json').then(function(r){return r.json();}).then(function(d){idx=d;var w=wait;wait=[];w.forEach(function(f){f(d);});}).catch(function(){wait=[];});}
function c(s){return String(s||'').toLowerCase().replace(/[^a-z0-9]+/g,'');}
function near(a,b,m){if(Math.abs(a.length-b.length)>m)return false;var p=[],i,j;for(j=0;j<=b.length;j++)p[j]=j;
for(i=1;i<=a.length;i++){var q=[i],lo=i;for(j=1;j<=b.length;j++){q[j]=Math.min(p[j]+1,q[j-1]+1,p[j-1]+(a[i-1]===b[j-1]?0:1));if(q[j]<lo)lo=q[j];}if(lo>m)return false;p=q;}return p[b.length]<=m;}
function fuzzy(f,k){if(k.length<4)return 0;var m=k.length>6?2:1,ws=String(f).toLowerCase().split(/[^a-z0-9]+/).filter(Boolean);
for(var i=0;i<ws.length;i++){var w=c(ws.slice(i).join(''));if(near(k,w.slice(0,k.length),m)||near(k,w.slice(0,k.length+1),m))return 0.5;}return 0;}
function score(f,k){var cf=c(f);if(cf.indexOf(k)===0)return 3;var ws=String(f).toLowerCase().split(/[^a-z0-9]+/).filter(Boolean);
for(var i=1;i<ws.length;i++){if(c(ws.slice(i).join('')).indexOf(k)===0)return 2;}return cf.indexOf(k)>=0?1:fuzzy(f,k);}
function find(d,q,n){var k=c(q);if(!k)return[];var out=[];
d.forEach(function(e){var s=score(e.name,k);s=s>=1?s*2:s;(e.aliases||[]).forEach(function(a){var x=score(a,k);s=Math.max(s,x>=1?x*2-1:x*0.8);});if(s>0)out.push([s,e]);});
if(out.filter(function(x){return x[0]>=1;}).length>=3)out=out.filter(function(x){return x[0]>=1;});
function lv(s){return s>=5?2:s>=1?1:0;}
out.sort(function(x,y){return lv(y[0])-lv(x[0])||(y[1].pop||0)-(x[1].pop||0)||y[0]-x[0]||ORDER[x[1].type]-ORDER[y[1].type]||x[1].name.length-y[1].name.length||(x[1].name<y[1].name?-1:1);});
return out.slice(0,n).map(function(x){return x[1];});}
function row(e,tab){var li=document.createElement('li'),a=document.createElement('a');a.href=e.url;if(!tab)a.tabIndex=-1;
[['search-name',e.name],['chip chip-neutral',e.type],['search-line',e.line]].forEach(function(p){var s=document.createElement('span');s.className=p[0];s.textContent=p[1];a.appendChild(s);});
li.appendChild(a);return li;}
window.pcSearch={load:load,find:find,row:row};
var f=document.querySelector('.head-search');if(!f)return;var inp=f.querySelector('input'),list=f.querySelector('.search-list'),res=[],act=-1;
function close(){list.hidden=true;inp.setAttribute('aria-expanded','false');inp.removeAttribute('aria-activedescendant');act=-1;}
var said=f.querySelector('.search-n'),G={Peptide:'Peptides',Goal:'Goals',Clinic:'Sellers',Seller:'Sellers',Comparison:'Guides',Guide:'Guides',Page:'Guides'},GO=['Peptides','Goals','Sellers','Guides'];
function draw(){var v=inp.value.trim();if(!v){close();return;}load(function(d){if(inp.value.trim()!==v)return;
var all=find(d,v,40),by={};all.forEach(function(e){var g=G[e.type]||'Guides';(by[g]=by[g]||[]).push(e);});
res=[];GO.forEach(function(g){(by[g]||[]).slice(0,4).forEach(function(e){res.push(e);});});res=res.slice(0,10);list.textContent='';act=-1;
inp.removeAttribute('aria-activedescendant');
if(!res.length){var li=document.createElement('li');li.className='search-none';li.textContent='No match. Press Enter to search every page.';list.appendChild(li);}
var last='';res.forEach(function(e,i){var g=G[e.type]||'Guides';if(g!==last){var h=document.createElement('li');h.className='search-none search-group';h.setAttribute('role','presentation');h.textContent=g;list.appendChild(h);last=g;}
var li=row(e);li.id='hs-o'+i;li.setAttribute('role','option');li.setAttribute('aria-selected','false');list.appendChild(li);});
if(said)said.textContent=res.length?res.length+(res.length===1?' result':' results')+', use the arrow keys':'No match';
list.hidden=false;inp.setAttribute('aria-expanded','true');});}
function mark(i){var o=list.querySelectorAll('[role=option]');if(!o.length)return;act=(i+o.length)%o.length;
for(var j=0;j<o.length;j++)o[j].setAttribute('aria-selected',j===act?'true':'false');inp.setAttribute('aria-activedescendant',o[act].id);o[act].scrollIntoView({block:'nearest'});}
inp.addEventListener('input',draw);inp.addEventListener('focus',function(){load(function(){});if(inp.value.trim())draw();});
inp.addEventListener('keydown',function(e){if(e.key==='ArrowDown'){e.preventDefault();if(list.hidden)draw();else mark(act+1);}
else if(e.key==='ArrowUp'){e.preventDefault();if(!list.hidden)mark(act-1);}
else if(e.key==='Enter'&&!list.hidden&&act>=0&&res[act]){e.preventDefault();if(window.pcEv)pcEv('search_query',{query_length:inp.value.trim().length,result_type:String(res[act].type).toLowerCase()});location.href=res[act].url;}
else if(e.key==='Escape'&&!list.hidden){e.preventDefault();e.stopPropagation();close();}});
document.addEventListener('click',function(e){if(!f.contains(e.target))close();});})();
</script>"""
GSAP = "https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.5"
MOTION_INLINE = f"""<script defer src="{GSAP}/gsap.min.js"></script>
<script defer src="{GSAP}/ScrollTrigger.min.js"></script>
<script>
document.addEventListener('DOMContentLoaded',function(){{
var d=document.documentElement;if(!d.classList.contains('motion')||!window.gsap||!window.ScrollTrigger)return;
window.pcMotion=true;gsap.registerPlugin(ScrollTrigger);
var css=getComputedStyle(d),ms=function(n){{return parseFloat(css.getPropertyValue('--motion-'+n))/1000;}};
var rise=parseFloat(css.getPropertyValue('--motion-rise'));
// table rows rise only in tables of up to 25 rows; a long data table (letters, sellers, legal) shows at once, since one
// trigger per row cost seconds of layout on phones (design/site-polish, 2 Nov 2026). Without :has the rows are not pre-hidden.
var sel='.sec-hd, .criteria li, .creators li';try{{if(document.querySelector('.tbl tbody:not(:has(> tr:nth-child(26))) > tr'))sel+=', .tbl tbody:not(:has(> tr:nth-child(26))) > tr';}}catch(e){{}}
// a jump to an anchor (/weight-loss/#clinics) never lands on a hidden heading (owner UX audit B24, 3 Nov 2026): with a
// hash, or on a hash change, everything shows at once; otherwise what is already in or above the window shows on load
var show=function(els){{gsap.set(els,{{opacity:1,y:0}});}};
if(location.hash){{show(sel);return;}}
window.addEventListener('hashchange',function(){{ScrollTrigger.getAll().forEach(function(t){{t.kill();}});show(sel);}});
show([].filter.call(document.querySelectorAll(sel),function(el){{return el.getBoundingClientRect().top<innerHeight;}}));
ScrollTrigger.batch(sel,{{start:'top 92%',once:true,
onEnter:function(els){{els=els.filter(function(el){{return getComputedStyle(el).opacity!=='1';}});if(els.length)gsap.fromTo(els,{{opacity:0,y:rise}},{{opacity:1,y:0,duration:ms('reveal'),ease:'power2.out',stagger:ms('stagger'),overwrite:true}});}}}});
}});
</script>"""
# The motion script goes to one cached file (owner, 13 Nov 2026: Home at its 60 KB limit; it was 1.7 KB inline on every page).
# Deferred scripts run in document order before DOMContentLoaded, so it still runs after GSAP and still catches that event.
MOTION_CODE = re.search(r"<script>\n(.*)</script>$", MOTION_INLINE, re.S).group(1)
MOTION_JS = (f'<script defer src="{GSAP}/gsap.min.js"></script>\n<script defer src="{GSAP}/ScrollTrigger.min.js"></script>\n'
             '<script defer src="/assets/motion.js"></script>')

# Public Sans served from our own site (owner answer Q1 a, 2 Nov 2026; SIL Open Font License, assets/fonts/OFL.txt): one
# variable file per character set, the Latin one preloaded, so the first paint waits on no other server.
FONT_FACE = "".join(
    f"@font-face{{font-family:'Public Sans';font-style:normal;font-weight:100 900;font-display:swap;"
    f"src:url(/assets/fonts/public-sans-{sub}.woff2) format('woff2');unicode-range:{rng}}}"
    for sub, rng in (("latin-ext", "U+0100-02BA, U+02BD-02C5, U+02C7-02CC, U+02CE-02D7, U+02DD-02FF, U+0304, U+0308, U+0329, U+1D00-1DBF, U+1E00-1E9F, U+1EF2-1EFF, U+2020, U+20A0-20AB, U+20AD-20C4, U+2113, U+2C60-2C7F, U+A720-A7FF"), ("latin", "U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD")))
FONTS = ('<link rel="preload" href="/assets/fonts/public-sans-latin.woff2" as="font" type="font/woff2" crossorigin>'
         f'<style>{FONT_FACE}</style>')


def tokens_css():
    """Compile design/tokens.json into CSS custom properties."""
    out = [f"/* Generated from design/tokens.json ({TOKENS['name']}). Do not edit. */", ":root {"]
    for t in TOKENS["color"]["tokens"]:
        out.append(f"  --{t['name']}: {t['value']};")
        if t.get("tint"):
            out.append(f"  --{t['name']}-tint: {t['tint']};")
    for fam, stack in TOKENS["type"]["families"].items():
        out.append(f"  --font-{fam}: {stack};")
    for g in TOKENS["type"]["groups"]:
        for s in g["styles"]:
            out.append(f"  --{s['name']}-size: {s['fontSize']};")
            out.append(f"  --{s['name']}-lh: {s['lineHeight']};")
            out.append(f"  --{s['name']}-weight: {s['fontWeight']};")
            if "letterSpacing" in s:
                out.append(f"  --{s['name']}-ls: {s['letterSpacing']};")
    for fam in ("spacing", "radius", "border", "layout", "motion"):
        for t in TOKENS.get(fam, {}).get("tokens", []):
            out.append(f"  --{t['name']}: {t['value']};")
    out.append("}")
    return "\n".join(out) + "\n"


def goal_href(g):
    return f'/{g["slug"]}/' if g.get("page") else f'/#goals-{g["slug"]}'


def goals_strip(heading, skip=None):
    """The goals strip (pages.md, Category and Letters; owner task 2 Nov 2026): a heading and one row of btn-line links to
    the goal pages, each labelled with the goal's `label`; a goal page leaves itself out (`skip`)."""
    links = "".join(f'<a class="btn btn-line btn-sm" href="/{g["slug"]}/">{g["label"]}</a>'
                    for g in CHOOSER_GOALS if g.get("page") and g["slug"] != skip)
    return f"""
<section class="section goals-strip" id="other-goals">
  <div class="wrap">
    <h2 class="h-sources">{heading}</h2>
    <div class="btn-row">{links}</div>
  </div>
</section>""" if links else ""


# Header categories (pages.md, Every page, Header; owner task 3 Nov 2026, the "Home v2" sketch): five buttons, each opening
# a panel of links to pages (never a section of Home). A link shows only when its page is in this build, a category only
# when it has a link. By goal groups the goal pages as below, each with its option count and the cheapest price the data has.
# Wave B (design/pages/goal.md, By goal menu; ODOBRENO DIZAJN - Karlo - 8. 11. 2026 - PR #142; queue block 27, 9 Nov 2026):
# six groups (two columns until w1 widens the card; see nav_cats). A goal shows only when its page is in this build and has `page` in the data, so a
# draft goal (data/drafts.json, PC_DRAFTS=1 only) stays out of the deploy and joins by itself when it moves to site.json.
NAV_GOAL_GROUPS = [("Hair and skin", ("hair", "skin")), ("Weight", ("weight-loss",)),
                   ("Body", ("muscle", "recovery", "growth-hormone")), ("Hormones", ("testosterone",)),
                   ("Drive and aging", ("libido", "longevity")), ("Sleep and energy", ("sleep", "energy"))]
# "Body" added (owner answer 2 a to w2, 3 Nov 2026): /learn/ has a sixth topic for the muscle, skin, recovery, libido and aging guides
LEARN_TOPICS = [("hair", "Hair"), ("glp1", "GLP-1"), ("legal", "Legal"), ("buying", "Buying"), ("data", "Data"), ("body", "Body")]


def nav_link(path, href, label, sub="", attrs=""):
    cur = ' aria-current="page"' if href == path else ""
    sub = f'<span class="nav-sub">{sub}</span>' if sub else ""
    return f'<li><a href="{href}"{cur}{attrs}><span class="nav-l">{label}</span>{sub}</a></li>'


def nav_counts():
    """The count sentence under "Start here" (pages.md, Every page, Header; owner task 3 Nov 2026), from this build."""
    parts = [plural(site_count("sellers"), "seller") if PROFILES else "", plural(len(PEPTIDE_SLUGS), "substance") if PEPTIDE_SLUGS else "",
             plural(len(LETTERS_ALL), "FDA letter") if LETTERS_ALL else ""]
    parts = [x for x in parts if x]
    return (", ".join(parts) + ". " if parts else "") + f"Checked {nice_date(DATA_CHECKED)}."


def top_substances(n=2):
    """The substances the most sellers list (shops' substances and clinics' plan medicines), with a page in this build."""
    count = {}
    for r in PROFILES.values():
        for x in (clinic_subs(r) if r["seller_slug"] in CLINIC_PROFILES else shop_subs(r)):
            count[x] = count.get(x, 0) + 1
    return [x for x in sorted(count, key=lambda x: (-count[x], x)) if x in PEPTIDE_SLUGS][:n]


def nav_cats(path):
    goals = {g["slug"]: g for g in ALL_GOALS if g.get("page") and built(f'/{g["slug"]}/')}

    def goal_link(sl):
        g = goals[sl]
        low = legal_low(g)
        return nav_link(path, f"/{sl}/", g["label"], plural(len(g["peptides"]), "option") + (f", from {low['price']}" if low else ""))  # goal_pick: nav.js reads the goal from the link (13 Nov 2026, Home's 60 KB)

    def col(groups):
        out = "".join(f'<p class="nav-h">{head}</p><ul>{"".join(goal_link(x) for x in slugs if x in goals)}</ul>'
                      for head, slugs in groups if any(x in goals for x in slugs))
        return f'<div class="nav-col">{out}</div>' if out else ""

    # By goal in two columns, as in the sketch: Hair and skin with Weight, then the other groups. The book's three columns of
    # two (goal.md, By goal menu) wait for w1's card width (.handoff/to-w1.md, 9 Nov 2026): three 270px columns and
    # "Start here" leave the 1180px container (tools/check_layout.js).
    goal_cols = [col(NAV_GOAL_GROUPS[:2]), col(NAV_GOAL_GROUPS[2:])]
    letters_on = max((r["letter_date"] for r in LETTERS_ALL if r.get("letter_date")), default="")
    plans, sellers = compare_items() if (PLANS or PROFILES) else ([], [])
    legal = next((g["line"] for g in guides.GUIDES if g["slug"] == "are-peptides-legal-in-the-us"), "")
    topics = {t: sum(1 for g in guides.GUIDES if guides.TOPIC.get(g["slug"]) == t) for t, _ in LEARN_TOPICS}
    flat = {
        "sellers": ("Sellers", [("/sellers/#clinics", "Online clinics", plural(site_count("clinics"), "clinic") if CLINIC_PROFILES else ""),
                                ("/sellers/", "Research-use shops", plural(site_count("shops"), "shop") if SHOPS else ""),
                                ("/compare/", "Compare any two", " and ".join(x for x in (plural(site_count("plans"), "plan") if plans else "",
                                                                                          plural(site_count("sellers"), "seller") if sellers else "") if x))]),
        "peptides": ("Peptides", [("/peptides/", "A to Z", plural(len(PEPTIDE_SLUGS), "substance") if PEPTIDE_SLUGS else ""),
                                  ("/learn/are-peptides-legal-in-the-us/", "Legal status", legal),
                                  ("/fda-warning-letters/", "FDA warning letters",
                                   f'{plural(len(LETTERS_ALL), "letter")}, the newest {nice_date(letters_on)}' if letters_on else "")]),
        "learn": ("Learn", [(f"/learn/#{t}", label, plural(topics[t], "guide")) for t, label in LEARN_TOPICS if topics[t]]
                  + [("/learn/", "All guides", plural(len(guides.GUIDES), "guide"))]),
        "about": ("About", [("/how-we-rate/", "How we rate", ""), ("/about/", "About", ""), ("/contact/", "Contact", ""),
                            ("/disclosure/", "How we make money", "")]),
    }
    # "Start here", the card's right column: three links per category to pages in this build
    start = {
        "goal": [("/", "Cheapest approved option per goal"), ("/learn/are-peptides-legal-in-the-us/", "Is it legal today?"),
                 ("/how-we-rate/", "How we rate sellers")],
        "sellers": [("/sellers/#clinics", "Online clinics first"), ("/compare/", "Compare any two"), ("/how-we-rate/", "How we rate")],
        "peptides": [(f"/peptides/{x}/", re.sub(r" *\(.*\)$", "", sub_label(x))) for x in top_substances()]
                    + [("/fda-warning-letters/", "FDA warning letters")],
        # the guides added last; a "quiet" guide (guides.py, December core update, queue X8) stays out of this list
        "learn": [(f'/learn/{g["slug"]}/', g["title"]) for g in [g for g in guides.GUIDES if not g.get("quiet")][-3:]],
        "about": [("/disclosure/", "How we make money"), ("/contact/", "Contact"), ("/corrections/", "Corrections")],
    }
    panels = [("goal", "By goal", "".join(goal_cols))]
    for key, (label, items) in flat.items():
        links = "".join(nav_link(path, h, t, sub) for h, t, sub in items if built(h.split("#")[0])
                        and (t != "Online clinics" or CLINIC_PROFILES) and (t != "Research-use shops" or SHOPS))
        if links:
            panels.append((key, label, f'<div class="nav-col"><ul>{links}</ul></div>'))

    def side(key):
        links = "".join(f'<li><a href="{h}">{escape(t)}</a></li>' for h, t in start[key] if built(h.split("#")[0]))
        return (f'<div class="nav-side"><p class="nav-h">Start here</p><ul>{links}</ul><p class="nav-count">{nav_counts()}</p></div>'
                if links else "")
    return '<ul class="nav-cats">' + "".join(
        f'<li class="nav-cat"><button type="button" class="nav-cat-btn" aria-expanded="false" aria-controls="nav-p-{key}">{label}</button>'
        f'<div class="nav-panel nav-card" id="nav-p-{key}"><div class="nav-panel-in">{inner}{side(key)}</div></div></li>'
        for key, label, inner in panels if inner) + "</ul>"


def crumbs(items):
    if not items:
        return ""
    parts = ['<a href="/">Home</a>']
    for href, label in items[:-1]:
        parts.append(f'<a href="{href}">{label}</a>')
    parts.append(f"<span aria-current=\"page\">{items[-1][1]}</span>")
    return '<nav class="crumbs wrap" aria-label="Breadcrumb">' + '<span aria-hidden="true">/</span>'.join(parts) + "</nav>"


def og_name(path):
    name = "home" if path == "/" else path.strip("/").replace("/", "-")
    # a seller added to the database after tools/og.py last ran shares the /sellers/ image until og.py runs again
    if path.startswith("/sellers/") and not (ROOT / "assets" / "og" / f"{name}.png").exists():
        return "sellers"
    return name


FEED_LINK = '\n<link rel="alternate" type="application/rss+xml" title="FDA warning letters to peptide sellers" href="/fda-warning-letters/feed.xml">'


# One page per search (data/canonicals.json, queue block 8): a listed page points its canonical at the page that keeps the
# search, leaves the sitemap and llms.txt, and links to it from other pages go to that page.
CANON = json.loads((ROOT / "data" / "canonicals.json").read_text(encoding="utf-8"))["pages"] if (ROOT / "data" / "canonicals.json").exists() else {}


# "Source" in place of footnote numbers (parts.md, Source link; owner, 20 Nov 2026, point 5: ODOBRENO DIZAJN + SEO +
# PRAVILA - Karlo - 20.11.2026). Every footnote the templates draw (a number in <sup>, linked to its Sources entry) becomes
# the word "Source" after a space, so no number ever touches a price in the HTML. A claim with two or more sources in a
# row reads "Source, Source 2, Source 3" (the count inside the claim, never the page's number). The page's number stays
# in data-n, so the Sources list keeps its order and tools/check.py still checks that each link lands on its entry.
_REF_ONE = (r'<sup><a class="ref" href="(?P<a>[^"]+)" aria-label="Source (?P<an>\d+)">\d+</a></sup>'
            r'|<a class="ref" href="(?P<b>[^"]+)" aria-label="Source (?P<bn>\d+)"><sup>\d+</sup></a>'
            r'|<sup>(?P<c>(?:<a href="#[^"]+">\d+</a>(?:, )?)+)</sup>')
_REF_ANY = re.sub(r"\?P<\w+>", "", _REF_ONE)
_REF_RUN = re.compile(rf'(?:{_REF_ANY})(?:(?:,\s*)?(?:{_REF_ANY}))*')


def src_refs(html):
    def run(m):
        found = []
        for r in re.finditer(_REF_ONE, m.group(0)):
            if r["c"]:
                found += re.findall(r'<a href="(#[^"]+)">(\d+)</a>', r["c"])
            else:
                found.append((r["a"] or r["b"], r["an"] or r["bn"]))
        links = ", ".join(f'<a class="ref" href="{h}" data-n="{n}">Source{"" if i == 0 else " " + str(i + 1)}</a>'
                          for i, (h, n) in enumerate(found))
        before = m.string[m.start() - 1] if m.start() else " "
        return ("" if before.isspace() or before == "(" else " ") + links
    return _REF_RUN.sub(run, html)


# The parts of 20 Nov 2026 (nov20.md, Parts; ODOBRENO DIZAJN + PRAVILA - Karlo - 20.11.2026, queue
# block 18). w1 draws them; w2, w3 and w4 place them on the pages (their blocks 55, 35 and "Nov 20"). Every word and
# number comes from the caller (data or the approved Tier 1 text); these functions only give them their shape.
def pep_box(question, answer):
    """"What is a peptide?" under the Home H1: one box at the full content width at every width (point 1)."""
    return f'<div class="pep-box"><p><strong>{question}</strong> {answer}</p></div>' if answer else ""


NOT_PEPTIDE = '<span class="chip chip-np">Not a peptide</span>'  # point 3: every proven option that is not a peptide


def opt_group(name):
    """The group heading row in the option list (point 3): "Peptides", then "Proven alternative (not a peptide)"."""
    return f'<li class="opt-group"><h3>{name}</h3></li>'


def ru_act(shops, legal="", act="", paid=False):
    """The research-use row's action column (point 4): "Lab-use only. We don't link them.", the shops link (`shops`, the
    seller window's opener or a link, "See the N shops and their checks"), then the legal option for use in people: `legal`
    ("<name> from $X", from data) and its one button `act` (btn-action through /out/ with "Paid link" under it when
    `paid`, else btn-wait to our page). With no legal option: "No legal option for use in people yet"."""
    alt = (f'<span class="ru-alt">Legal option: {legal}</span>{act}' + ('<span class="paid">Paid link</span>' if paid else "")
           if legal else '<span class="ru-alt ru-none">No legal option for use in people yet</span>')
    return f'<span class="pick-act ru-act"><span class="ru-note">Lab-use only. We don\'t link them.</span>{shops}{alt}</span>'


def goal_filter(slug, goal, shown, total, change="#goals"):
    """"Where to get it" filtered by the chosen goal (point 6): the chip "Goal: <goal> ×" (the × clears it), "Change goal",
    "Show all N sellers" and "N of N sellers" (aria-live). The rows stay in the HTML; the page script hides and shows them
    and rewrites the chip, the count and data-goal on every goal click (w2 block 55, w4 "Nov 20"). The empty state sits
    under it, hidden until a goal has no clinic."""
    return (f'<div class="goal-filter" data-goal="{slug}">'
            f'<span class="chip-filter">Goal: <strong>{goal}</strong><button type="button" class="chip-x" '
            f'aria-label="Remove the goal filter, {goal}">×</button></span>'
            f'<a class="gf-change" href="{change}">Change goal</a>'
            f'<button type="button" class="gf-all">Show all {total} sellers</button>'
            f'<span class="gf-count" aria-live="polite">{shown} of {total} sellers</span></div>'
            f'<p class="gf-empty" hidden>No online clinic for this goal yet. '
            f'<a href="/sellers/">See all {total} sellers</a></p>')


def missing_line(missing):
    """The second line under "x of y" in the same cell (point 7): "Missing: <check>"; two or more, "Missing: N checks" with
    the list in the HTML, shown on hover, keyboard focus and tap, and read by a screen reader in place."""
    if not missing:
        return ""
    if len(missing) == 1:
        return f'<span class="missing">Missing: {missing[0]}</span>'
    return (f'<span class="missing missing-n" tabindex="0">Missing: {len(missing)} checks'
            f'<span class="missing-list"><span class="vh">: </span>{", ".join(missing)}</span></span>')


def page(path, title, description, body, schema="", crumb=None):
    body = src_refs(body)
    canonical = SITE + CANON.get(path, path)
    og = f"{SITE}/assets/og/{og_name(path)}.png"
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{description}">{'<meta name="robots" content="noindex,follow">' if path in NOINDEX_FOLLOW else '<meta name="robots" content="noindex">' if path in NOINDEX else ""}
<link rel="canonical" href="{canonical}">{FEED_LINK if LETTERS_ALL and path in ("/", "/fda-warning-letters/") else ""}
<meta property="og:type" content="website">
<meta property="og:site_name" content="Peptide Chooser">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{description}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{og}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#1a2330">
<link rel="icon" href="/assets/favicon-32.png" sizes="32x32" type="image/png">
<link rel="icon" href="/assets/favicon-16.png" sizes="16x16" type="image/png">
<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png" sizes="180x180">
<link rel="manifest" href="/site.webmanifest">
{FONTS}
<link rel="stylesheet" href="/assets/tokens.css">
<link rel="stylesheet" href="/assets/bundle.css">
<link rel="stylesheet" href="/assets/site.css">
{SITE_SCHEMA}
{schema}
{MOTION_HEAD}
{NAV_HEAD}
{ANALYTICS}
</head>
<body data-pt="{page_type(path)}">
<a class="skip" href="#main">Skip to content</a>
<div class="notice"><div class="wrap"><p>Independent. Every price checked and dated. Some links pay us. <a href="/disclosure/">How we make money</a></p></div></div>
<header class="site-head">
  <div class="wrap">
    <a class="brand" href="/"><img src="/assets/logo.svg" alt="" width="50" height="20">Peptide Chooser</a>
    <nav class="nav" id="site-nav" aria-label="Main">{nav_cats(path)}</nav>
    {SEARCH_FORM}
    {head_cta()}
    <button type="button" class="btn btn-line btn-sm search-toggle" aria-controls="site-nav">Search</button>
    <button type="button" class="btn btn-line btn-sm nav-toggle" aria-expanded="false" aria-controls="site-nav">Menu</button>
  </div>
</header>
{crumbs(crumb) if crumb else ""}
<main id="main">
{body}
</main>
<footer class="site-foot">
  <div class="wrap">
    <div class="foot-grid">
      <div>
        <a class="brand" href="/"><img src="/assets/logo-dark.svg" alt="" width="50" height="20">Peptide Chooser</a>
        <p>An independent comparison site for the United States. Not medical advice: talk to a doctor before starting any treatment.</p>
        <p>{OPERATOR_LINE}</p>
      </div>
      {foot_cols()}
    </div>
    <p class="trust">&copy; 2026 Peptide Chooser · {EMAIL} · Data checked {nice_date(DATA_CHECKED)}</p>
  </div>
</footer>
{COOKIE_BAR}
{NEW_TAB_NOTE}
{NAV_JS}
{"" if path == "/" else SEARCH_JS}
{MOTION_JS}
</body>
</html>
"""


# The company behind the site (owner queue block 26, 12 Nov 2026): Florida Division of Corporations (Sunbiz), document
# L21000493639, status active, principal address as below, read 12 Nov 2026. No names of people, no phone number.
OPERATOR = {"name": "Flywheel Solutions, LLC", "street": "81990 Overseas Highway, Ste. 202", "city": "Islamorada",
            "region": "FL", "zip": "33036", "country": "US"}
OPERATOR_LINE = (f"Peptide Chooser is operated by {OPERATOR['name']}, {OPERATOR['street']}, {OPERATOR['city']}, "
                 f"{OPERATOR['region']} {OPERATOR['zip']}, USA.")

# One schema block on every page (queue block 55, point 9; out-29 Fix S1; ODOBRENO DIZAJN + SEO + PRAVILA - Karlo -
# 20.11.2026): the Organization with the company's legal name and the footer's address, its three policy pages, and the
# WebSite, under the ids the site already used (#org, #site). No bank or account details, ever.
ORG_NODE = {"@type": "Organization", "@id": f"{SITE}/#org", "name": "Peptide Chooser", "legalName": OPERATOR["name"],
            "url": f"{SITE}/", "logo": f"{SITE}/assets/icon-512.png", "email": EMAIL,
            "address": {"@type": "PostalAddress", "streetAddress": OPERATOR["street"], "addressLocality": OPERATOR["city"],
                        "addressRegion": OPERATOR["region"], "postalCode": OPERATOR["zip"], "addressCountry": OPERATOR["country"]},
            "publishingPrinciples": f"{SITE}/how-we-rate/", "correctionsPolicy": f"{SITE}/corrections/",
            "ownershipFundingInfo": f"{SITE}/disclosure/"}
SITE_SCHEMA = ('<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@graph": [
    ORG_NODE, {"@type": "WebSite", "@id": f"{SITE}/#site", "url": f"{SITE}/", "name": "Peptide Chooser", "publisher": {"@id": f"{SITE}/#org"}}]},
    separators=(",", ":")) + "</script>")
# Home's own node is the goal list (home_goal_schema).
ORG_SCHEMA = ""
ABOUT_SCHEMA = ""  # the Organization with its legal name and address is on every page now (SITE_SCHEMA)


def home_goal_schema():
    """ItemList of the goals on Home's goal list (queue block 55, point 9), in the list's order."""
    return item_list_schema("Goals", [(g["label"], f"{SITE}/{g['slug']}/") for g in CHOOSER_GOALS if g.get("page")])


def breadcrumb_schema(items):
    els = [{"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"}]
    for i, (href, label) in enumerate(items, start=2):
        els.append({"@type": "ListItem", "position": i, "name": label, "item": SITE + href})
    return ('<script type="application/ld+json">'
            + json.dumps({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": els})
            + "</script>")


def item_list_schema(name, items):
    """ItemList JSON-LD (owner task 2 Nov 2026: on the letters page, and on /sellers/ once it exists): items are (name, url)."""
    els = [{"@type": "ListItem", "position": i, "name": n, "url": u} for i, (n, u) in enumerate(items, start=1)]
    return ('<script type="application/ld+json">'
            + json.dumps({"@context": "https://schema.org", "@type": "ItemList", "name": name,
                          "numberOfItems": len(els), "itemListElement": els}) + "</script>")


ALL_GOALS = DATA["goals"]
# Goal subpages /<goal>/<topic>/ (design/pages/group.md, Goal subpage; owner queue block 15; live ones in site.json, drafts in drafts.json): a goal-like entry
# with its own options, `parent`, `path` and `panel` (the parent goal's colour panel). Not in ALL_GOALS: a subpage is never
# on Home, in the menu, in the goals strip or in the legal tables; it is reached from its goal page.
SUBPAGES = DATA.get("subpages") or []


def option_subs(g):
    """Every medicine a goal's own options name: each option's substance, substances and plan_substances."""
    return {s for x in g.get("peptides") or [] for s in ([x["substance"]] if x.get("substance") else [])
            + list(x.get("substances") or []) + list(x.get("plan_substances") or [])}


# A goal's clinic table and its one "from" price use only the goal's own options (owner queue block 41, 16 Nov 2026: /longevity/
# showed "from $89/mo", a sermorelin plan, and sermorelin is not a Longevity option). One rule for every goal and subpage: a
# clinic_table or clinic_plans substance that no option names is dropped here, so the table, the menu, the Home card, the page
# price and every link from a medicine to a goal agree. check.py (check-goal-prices) checks the built tables.
for _g in ALL_GOALS + SUBPAGES:
    for _k in ("clinic_table", "clinic_plans"):
        if (_g.get(_k) or {}).get("substances"):
            _g[_k]["substances"] = [s for s in _g[_k]["substances"] if s in option_subs(_g)]
SUB_ORAL_FORMS = {"tablet", "odt", "capsule", "troche", "drops"}  # plan dosage forms taken by mouth
# The hair goal's cosmetic option is a scalp product (data agent's task 33): its window takes only listings named for hair or scalp.
SCALP_OPTIONS = {id(p) for g in ALL_GOALS if g["slug"] == "hair" for p in g.get("peptides") or [] if p["status"].startswith("Cosmetic")}
LEGAL = DATA["legal"]
CREATORS = DATA["creators"]
SOURCES_HOME = "".join(
    f'<li id="src-{s["n"]}">{s["text"]}: <a href="{s["url"]}" rel="nofollow">{s["url"]}</a></li>' for s in LEGAL["sources"]
) + "".join(f'<li id="src-price-{g["slug"]}">{g["price_source_name"]}: <a href="{g["price_source"]}" rel="nofollow">{g["price_source"]}</a></li>' for g in LIVE_GOALS)
# Price sources follow the legal ones in the same numbered list, so a price's footnote number is its place there.
PRICE_REF = {g["slug"]: len(LEGAL["sources"]) + i + 1 for i, g in enumerate(LIVE_GOALS)}
# An option can carry its own price source (data: price_source with name, url, checked); those come last.
OPT_SOURCES = [p for g in ALL_GOALS for p in g["peptides"] if p.get("price_source")]
SOURCES_HOME += "".join(f'<li id="src-opt-{i + 1}">{p["price_source"]["name"]}, {nice_date(p["price_source"]["checked"])}: '
                        f'<a href="{p["price_source"]["url"]}" rel="nofollow">{p["price_source"]["url"]}</a></li>' for i, p in enumerate(OPT_SOURCES))
OPT_REF = {id(p): (len(LEGAL["sources"]) + len(LIVE_GOALS) + i + 1, f"opt-{i + 1}") for i, p in enumerate(OPT_SOURCES)}

# Online-clinic plans from the database (site.plan_prices, tools/pull_data.py). A goal's substances are the `substance`
# of its options; its plan line shows the cheapest monthly plan among them, with the plan page as its footnote source and
# the day we last saw that price. A goal with no plan row shows nothing (owner, 31 Oct 2026). Compounded plans are left
# out: the line sits under an FDA-approved option, and a pharmacy-made copy is not that product (owner, 31 Oct 2026).
PLANS = DATA.get("plans") or []


def plan_subs(r):
    """Every medicine a plan covers (site.plan_prices substance_slugs; decision 0d, owner 8 Nov 2026: Ivim's one plan covers
    three), else its one substance."""
    return set(r.get("substance_slugs") or []) or ({r["substance_slug"]} if r.get("substance_slug") else set())


def on_sub(r, subs):
    """A plan shows on a medicine's page and goal row when it covers any of `subs`; a list holds it once (decision 0d)."""
    return bool(plan_subs(r) & set(subs))


def row_sub(g, r):
    """The medicine a plan's row stands for on a goal: its own substance when the goal lists it, else the first medicine it
    covers that the goal lists (decision 0d: a plan covering several shows under each)."""
    cp = g.get("clinic_plans") or g.get("clinic_table") or {}
    listed = set(cp.get("substances") or []) or {x["substance"] for x in g.get("peptides") or [] if x.get("substance")}
    if r.get("substance_slug") in listed:
        return r["substance_slug"]
    return next(iter(sorted(plan_subs(r) & listed)), r.get("substance_slug") or "")


def goal_list(g):
    """Every medicine a goal names: its clinic_plans or clinic_table substances, its options' substances and plan_substances."""
    out = set((g.get("clinic_plans") or {}).get("substances") or []) | set((g.get("clinic_table") or {}).get("substances") or [])
    for x in g.get("peptides") or []:
        out |= set([x["substance"]] if x.get("substance") else []) | set(x.get("plan_substances") or [])
    return out


def on_goal(g, r, subs):
    """A plan on a goal row or table: it covers one of `subs`, and a plan covering several medicines only when its main
    medicine is on the goal's list (owner answer Q2 A, 8 Nov 2026: no hair solution with progesterone on /menopause/)."""
    return on_sub(r, subs) and (len(plan_subs(r)) < 2 or r.get("substance_slug") in goal_list(g))


def no_lead(r):
    """A plan covering several medicines that is not the brand medicine or its generic: it never leads a substance page or
    names its price (owner answer Q1 A, 8 Nov 2026); it stays in the table with its note."""
    return len(plan_subs(r)) > 1 and r.get("product_kind") not in ("branded", "oral_branded", "generic")


def covers_note(r):
    """ "Plan covers N medicines" under the price of a plan that covers more than one (decision 0d, owner 8 Nov 2026)."""
    n = len(plan_subs(r))
    return f"<span class=sub>Plan covers {n} medicines</span>" if n > 1 else ""
# A per-order plan (peptide-data spec 0023: price_per_order, no monthly price) never shows as monthly (owner's assistant,
# task 22, 8 Nov 2026): until the book has a "per order" line it stays out of every "from $X/mo", count, sort, Cheapest
# card and clinic table. It is kept apart for that later design task.
PER_ORDER_PLANS = [r for r in PLANS if r.get("price_per_order") is not None]
PLANS = [r for r in PLANS if r.get("price_per_order") is None]
# One count source (spec 0040, site.counts; queue block 56, point 3): every count of sellers, shops, clinics and plans the
# site prints comes from here, never counted again elsewhere. Until the view exists, the build's own lists stand in.
COUNTS = DATA.get("counts") or {}


def site_count(key):
    """sellers, shops, clinics or plans: site.counts, else this build's lists (guides are counted by the site)."""
    if COUNTS.get(key) is not None:
        return int(COUNTS[key])
    return {"sellers": lambda: len(PROFILES), "shops": lambda: len(SHOPS), "clinics": lambda: len(CLINIC_PROFILES),
            "plans": lambda: len(PLANS) + len(PER_ORDER_PLANS)}[key]()
# A plan's monthly figure includes its monthly membership or care fee when the data has one (data agent's task 33, owner
# 7 Nov 2026: Ivim stores the medication, $65, and the membership, $74.99, apart; the reader pays $139.99). The medicine's
# own price stays in price_medicine; the care fee is shown as included, never added twice.
for _p in PLANS:
    _p["price_medicine"] = _p.get("price_monthly")
    _fee = _p.get("membership_fee_monthly")
    if _p.get("price_monthly") is not None and _fee is not None and float(_fee) > 0:
        _p["price_monthly"] = round(float(_p["price_monthly"]) + float(_fee), 2)
# "From $X" (owner, 20 Nov 2026; queue block 54; peptide-data task t63): where the page sells longer plans for less, the
# number every table, "from" price and sort reads is the cheapest monthly rate (lowest_monthly, membership included); the
# standard price stays in price_standard and "Cheapest elsewhere" still compares comparable_monthly. A plan with an intro
# or sale price keeps its standard price, so its "then" price is never below the intro.
for _p in PLANS:
    _low = _p.get("lowest_monthly")
    if (_low is not None and _p.get("price_monthly") is not None and float(_low) < float(_p["price_monthly"])
            and _p.get("price_first_month") is None and _p.get("promo_price") is None):
        _p["price_standard"] = _p["price_monthly"]
        _p["price_monthly"] = float(_low)


def cheapest_plan(g):
    subs = {p["substance"] for p in g["peptides"] if p.get("substance")}
    found = [r for r in PLANS if on_goal(g, r, subs) and r.get("price_monthly") is not None
             and r.get("product_kind") != "compounded"]
    return min(found, key=lambda r: (float(r["price_monthly"]), r["seller_name"])) if found else None


GOAL_PLANS = {g["slug"]: cheapest_plan(g) for g in ALL_GOALS}
GOAL_PLANS = {k: v for k, v in GOAL_PLANS.items() if v}
_n0 = len(LEGAL["sources"]) + len(LIVE_GOALS) + len(OPT_SOURCES)
PLAN_REF = {slug: _n0 + i + 1 for i, slug in enumerate(GOAL_PLANS)}
# "Strut Health (Strut Health, LLC)" -> "Strut Health"; "Shed (formerly ShedRx)" stays (queue block 39)
seller_base = lambda name: re.sub(r"\s*\((?!formerly )[^)]*\)", "", name).strip()
# A Visit button says the brand alone: "Visit EverPrime", not "Visit EverPrime (formerly Enhance MD)", which ran past the
# edge at 320px; the seller's full name stands next to the button (queue block 46, 19 Nov 2026)
button_name = lambda name: re.sub(r"\s*\(formerly [^)]*\)", "", seller_base(name)).strip()
SOURCES_HOME += "".join(f'<li id="src-plan-{slug}">{seller_base(r["seller_name"])}, {r["plan_name"]}, {nice_date(r["last_seen"])}: '
                        f'<a href="{r["pricing_url"]}" rel="nofollow">{r["pricing_url"]}</a></li>' for slug, r in GOAL_PLANS.items())


def usd(v):
    """$60, $149.50, $74.99: whole dollars without cents."""
    v = float(v)
    return f"${v:,.0f}" if v == int(v) else f"${v:,.2f}"


# The price per mg band (owner, 2 Nov 2026): a value outside $0.01 to $100/mg is a misread unit until the database fixes it.
PPM_LOW, PPM_HIGH = 0.01, 100


def per_mg(v):
    """A price per mg as people read it: cents from $0.10 up, else two significant figures ($0.019)."""
    return f"${v:,.2f}" if v >= 0.1 else f"${v:.2g}"


def plural(n, word):
    return f"{n} {word}{'' if n == 1 else 's'}"


# Kinds of price (queue block 48; peptide-data spec 0036, task t61, 20 Nov 2026). The number a table, a "from $X/mo" and a
# sort read is always the standard monthly price (the shortest commitment, no intro or sale) plus its monthly membership.
# An intro or sale price is shown only next to it, never alone; a 4-week bill, a commitment and a list price are said under it.
MEMBERSHIP_UNKNOWN = "plus membership (amount not published)"
LIST_PRICE_NOTE = "pharmacy list price, not a cash program"


def _with_care(r, amount):
    """An intro or sale amount as the page states it, plus the plan's monthly care fee, so it reads like the price above it."""
    fee = r.get("membership_fee_monthly")
    return float(amount) + (float(fee) if fee is not None and float(fee) > 0 else 0)


def intro_active(r):
    """An intro price the page still offers: one with no end date counts as running (spec 0036, decision 12)."""
    if r.get("price_first_month") is None or r.get("price_medicine", r.get("price_monthly")) is None:
        return False
    if float(r["price_first_month"]) == float(r.get("price_medicine", r["price_monthly"])):
        return False
    end = r.get("intro_ends_on")
    return not end or str(end)[:10] >= DATA_CHECKED


def promo_active(r):
    end = r.get("promo_ends_on")
    return r.get("promo_price") is not None and (not end or str(end)[:10] >= DATA_CHECKED)


def price_kind_notes(r):
    """The lines under a plan's monthly price, in this order: intro ("$199 first 2 months, then $349/mo"), sale ("$69 sale until
    Nov 30, 2026, then $299/mo"), a 4-week bill ("billed $149.50 every 4 weeks"), a commitment ("on a 12-month plan"), a list
    price and a membership whose amount is not published. Each intro or sale line names the standard price after it."""
    if r.get("price_monthly") is None:
        return []
    std, out = usd(r["price_monthly"]), []
    if intro_active(r):
        n = int(r.get("intro_months") or 1)
        out.append(f'{usd(_with_care(r, r["price_first_month"]))} first {"month" if n == 1 else plural(n, "month")}, then {std}/mo')
    if promo_active(r):
        until = f' until {nice_date(str(r["promo_ends_on"])[:10])}' if r.get("promo_ends_on") else ""
        out.append(f'{usd(_with_care(r, r["promo_price"]))} sale{until}, then {std}/mo')
    if r.get("billing_cycle") == "4_weeks" and r.get("price_per_cycle") is not None:
        out.append(f'billed {usd(r["price_per_cycle"])} every 4 weeks')
    if (r.get("commitment_months") or 0) > 1:
        out.append(f'on a {int(r["commitment_months"])}\u2011month plan')  # a hyphen that never breaks "9-" from "month"
    if r.get("price_basis") == "list":
        out.append(LIST_PRICE_NOTE)
    if r.get("membership_required") and r.get("membership_fee_monthly") is None:
        out.append(MEMBERSHIP_UNKNOWN)
    return out


def _short_lines(x):
    """A note broken into short lines for a price column that never wraps (.cp-price, nowrap): "$199 first 2 months,<br>then
    $349/mo", "billed $199<br>every 4 weeks" (the 320 px rule of tools/check_layout.js)."""
    x = escape(x)
    for a, b_ in ((", then ", ",<br>then "), (" sale until ", " sale<br>until "), ("list price, not", "list price,<br>not"),
                  (" every 4 weeks", "<br>every 4 weeks"), ("membership (", "membership<br>(")):
        x = x.replace(a, b_)
    return x


# A goal's clinic plans (pages.md, Category, weight loss; owner task 2 Nov 2026): the rows of site.plan_prices whose
# substance is one of the goal's `clinic_plans.substances`. A plan with no substance, or another one, shows only on the seller's
# own page, never on a goal page or in a clinic window, until the data carries a goal tag (owner answer to #104 Q2 A, 5 Nov 2026).
BRANDED = ("branded", "oral_branded")


def clinic_plans(g):
    cp = g.get("clinic_plans")
    if not cp:
        return []
    rows = [r for r in PLANS if r.get("price_monthly") is not None
            and on_goal(g, r, cp["substances"])]
    if cp.get("oral"):  # a subpage on pills: only plans taken by mouth (the approved pill, or a compounded tablet or drops)
        rows = [r for r in rows if r.get("product_kind") == "oral_branded" or (r.get("dosage_form") or "") in SUB_ORAL_FORMS]
    return sorted(rows, key=lambda r: (float(r["price_monthly"]), r["seller_name"], r["plan_name"]))


def goal_plans(g):
    """Every clinic plan for a goal, cheapest first: its `clinic_plans` rows, else the plans of its options' substances
    (any kind; the goal page's Cheapest card, owner task 3 Nov 2026)."""
    if g.get("clinic_plans"):
        return clinic_plans(g)
    subs = {s for p in g["peptides"] for s in ([p["substance"]] if p.get("substance") else [])}
    return sorted((r for r in PLANS if on_goal(g, r, subs) and r.get("price_monthly") is not None),
                  key=lambda r: (float(r["price_monthly"]), r["seller_name"], r["plan_name"]))


def other_use(g, r):
    """A brand plan whose brand is approved for another use (`clinic_plans.other_use`, e.g. Ozempic: diabetes), or ""."""
    return next((use for brand, use in (g.get("clinic_plans") or {}).get("other_use", {}).items()
                 if r.get("product_kind") in BRANDED and r["plan_name"].split()[0] == brand), "")


def needs_rx(p):
    """True when the option's "how" line says it takes a prescription, False when it says none is needed (over the
    counter, or "no prescription"), None when it says neither (owner UX audit, 3 Nov 2026)."""
    how = p.get("how", "").lower()
    if "no prescription" in how or "over the counter" in how:
        return False
    return True if how.startswith("prescription") else None


def plan_fits(p, r):
    """A plan fits a medicine sold without a prescription only when it is one too: never a compounded plan or a pill (owner
    answer Q5 a, 4 Nov 2026: Keeps' Oral Minoxidil stood on the Minoxidil row, "a liquid or foam, no prescription")."""
    if needs_rx(p) is not False:
        return True
    return (r.get("product_kind") != "compounded" and (r.get("dosage_form") or "") not in ("tablet", "capsule")
            and not re.search(r"\boral\b", r.get("plan_name") or "", re.I))


def row_fits(p, r):
    """A plan stands on an FDA-approved row when its substance is the row's `substance` or one of its `plan_substances` (the
    data's own slug: Winona's "estrogen" on the Estradiol row), and its name matches the row's `plan_name_match` when the row
    has one (only the forms the approval covers: tablets and patches, never a body cream; owner task 7 Nov 2026)."""
    if not on_sub(r, {p["substance"], *(p.get("plan_substances") or [])}):
        return False
    return not p.get("plan_name_match") or bool(re.search(p["plan_name_match"], r.get("plan_name") or "", re.I))


def form_fits(p, r, strict=True):
    """An option that names its form (`plan_form`, "shot" or "pill") takes only plans of that form: a card's price and window are
    the same medicine in the same form (owner's audit, 7 Nov 2026: the Wegovy shot card showed the Wegovy Pill's price). Its window
    (strict=False) leaves out only plans of another stated form, so a plan that states none still shows, as "Form not stated"."""
    if not p.get("plan_form"):
        return True
    f = (r.get("dosage_form") or "").lower()  # plan_form's words, read here because module-level tables call this first
    form = "pill" if f in ("tablet", "capsule", "oral", "odt") else "shot" if f in ("injection_vial", "pen", "injection") else ""
    return form == p["plan_form"] or (not strict and not f)


def compounded_subs(g, p):
    """The substances of a compounded row: its own `plan_substances` (the hair goal's minoxidil spray), else the goal's approved ones."""
    return set(p.get("plan_substances") or []) or {x["substance"] for x in g["peptides"] if x.get("substance") and x["status"].startswith("FDA approved")}


def _row_plan(g, p):
    """The plan behind an option row's "Online clinics from" line on a goal with clinic plans: an FDA-approved row, the
    cheapest brand plan (branded or oral_branded) of its substance; the compounded row (`plan_kind`), the cheapest
    compounded plan of the goal's approved substances. On a goal without clinic plans, an FDA-approved row with a
    substance gets its substance's cheapest plan that is not compounded (Home v2, 3 Nov 2026: minoxidil at Keeps).
    None for other rows."""
    if p.get("plan_kind") == "compounded" and not g.get("clinic_plans"):
        found = [r for r in PLANS if on_goal(g, r, compounded_subs(g, p)) and r.get("price_monthly") is not None
                 and r.get("product_kind") == "compounded"]
        return min(found, key=lambda r: (float(r["price_monthly"]), r["seller_name"])) if found else None
    if not g.get("clinic_plans"):
        if not (p.get("substance") and p["status"].startswith("FDA approved")):
            return None
        found = [r for r in PLANS if row_fits(p, r) and on_goal(g, r, plan_subs(r)) and r.get("price_monthly") is not None
                 and r.get("product_kind") != "compounded" and plan_fits(p, r) and form_fits(p, r)]
        best = min(found, key=lambda r: (float(r["price_monthly"]), r["seller_name"])) if found else None
        plan = GOAL_PLANS.get(g["slug"])
        return plan if best and plan and best["seller_slug"] == plan["seller_slug"] and best["plan_slug"] == plan["plan_slug"] else best
    rows = clinic_plans(g)
    if p.get("plan_kind") == "compounded":
        subs = compounded_subs(g, p)
        found = [r for r in rows if r.get("product_kind") == "compounded" and on_sub(r, subs)]
    elif p.get("substance") and p["status"].startswith("FDA approved"):
        found = [r for r in rows if row_fits(p, r) and r.get("product_kind") in BRANDED
                 and (p.get("other_use_ok") or not other_use(g, r)) and form_fits(p, r)]
    else:
        return None
    return found[0] if found else None


# Plans shown on a row or a price pad that are not a goal's GOAL_PLANS plan get their own source after the plan sources.
plan_key = lambda r: f'{r["seller_slug"]}-{r["plan_slug"]}'
EXTRA_PLANS = {}
for _g in ALL_GOALS + SUBPAGES:
    _rows = goal_plans(_g)
    for _r in [_row_plan(_g, _p) for _p in _g["peptides"]] + _rows[:1]:
        if _r and _r is not GOAL_PLANS.get(_g["slug"]):
            EXTRA_PLANS.setdefault(plan_key(_r), _r)
_n1 = _n0 + len(GOAL_PLANS)
EXTRA_REF = {k: _n1 + i + 1 for i, k in enumerate(EXTRA_PLANS)}
SOURCES_HOME += "".join(f'<li id="src-plan-{k}">{seller_base(r["seller_name"])}, {r["plan_name"]}, {nice_date(r["last_seen"])}: '
                        f'<a href="{r["pricing_url"]}" rel="nofollow">{r["pricing_url"]}</a></li>' for k, r in EXTRA_PLANS.items())


def plan_ref(g, r):
    """The source id and number of a plan row."""
    if r is GOAL_PLANS.get(g["slug"]):
        return f"src-plan-{g['slug']}", PLAN_REF[g["slug"]]
    return f"src-plan-{plan_key(r)}", EXTRA_REF[plan_key(r)]


def letter_href(slug):
    """Where a letter chip in a table goes (owner UX audit A17, 3 Nov 2026): the seller's own letters section,
    /sellers/<slug>/#fda-letters (the id the seller page template gives it), else the letters page."""
    return f"/sellers/{slug}/#fda-letters" if slug in PROFILES else LETTERS_URL


# "Closed by FDA <date>" (pages.md, Letters; a chip state, owner task 4 Nov 2026): only when the data has `closed_on` and
# the close-out letter on fda.gov (peptide-data task 12; both optional, nothing is drawn while they are missing).
LETTER_ROWS = (DATA.get("seller_letters") or []) + (DATA.get("letters_all") or [])
CLOSED = {r["letter_url"]: r for r in LETTER_ROWS if r.get("closed_on") and (r.get("closeout_url") or "").startswith("https://www.fda.gov/")}


def closed_chip(letter_url):
    r = CLOSED.get(letter_url)
    return (f' <a class="chip chip-ok chip-link" href="{escape(r["closeout_url"])}" rel="nofollow">Closed by FDA {nice_date(r["closed_on"][:10])}</a>'
            if r else "")


def seller_closed_chip(slug):
    """The seller window's chip: the newest letter's close-out, only when every letter the seller has is closed."""
    rows = sorted((r for r in DATA.get("seller_letters") or [] if r["seller_slug"] == slug), key=lambda r: r["letter_date"])
    return closed_chip(rows[-1]["letter_url"]) if rows and all(r["letter_url"] in CLOSED for r in rows) else ""


def paid_href(seller_slug, paid):
    """`paid_url` holds the /out/ path from site.paid_links; never a seller's own address."""
    return paid if paid.startswith("/out/") else f"/out/{seller_slug}/"


# A paid link opens in a new tab, our page stays in the first (owner, queue block 35, 12 Nov 2026): rel "sponsored noopener",
# never "noreferrer", so the network still sees our page; a screen reader hears it, nothing visible changes.
PAID_ATTRS = ' target="_blank" rel="sponsored noopener" aria-describedby="new-tab"'
NEW_TAB = ""  # said by aria-describedby: a hidden text inside the button escaped the scrolling tables at 768px (check_layout.js)
NEW_TAB_NOTE = '<span id="new-tab" hidden>Opens in a new tab</span>'


PLACEMENTS = ("option row", "clinic table", "window", "seller page", "decision card", "plan-name")


def paid_ev(seller_slug, paid, placement, plan=None):
    """`paid_link_click` (owner task 20, 8 Nov 2026): `partner` is the /out/ slug, `placement` where the button sits; `page_type`
    comes from <body data-pt>. nav.js sends it by beacon, so it leaves before /out/ redirects. A button on a plan row also
    carries the plan slug (queue block 44, 18 Nov 2026)."""
    assert placement in PLACEMENTS, placement
    out = paid_href(seller_slug, paid)
    return ev("paid_link_click", seller=seller_slug, partner=out.strip("/").split("/")[1], placement=placement, out_path=out,
              plan=(plan or {}).get("plan_slug"))


def plans_ev(seller_slug, plan=None):
    """"See plans": the plan the row shows, else the clinic's cheapest (the price its row shows)."""
    r = PROFILES.get(seller_slug)
    rows = [x for x in (clinic_plan_rows(r) if r else []) if x.get("price_monthly") is not None]
    shown = plan or (min(rows, key=lambda x: float(x["price_monthly"])) if rows else None)
    return ev("see_plans_click", seller=seller_slug, price_month=shown and shown.get("price_monthly"),
              kind=shown and plan_kind(shown), substance=plan and plan.get("substance_slug"))


def plan_letter(r):
    """The clinic's FDA letter chip beside a clinic price (owner decision 2 Nov 2026, enforced after the owner UX audit,
    3 Nov 2026: Strut Health's $25/mo showed no letter): every place a plan price appears, or "" without a letter."""
    if (r.get("fda_letter_count") or 0) and r.get("last_fda_letter_date"):
        return f' <a class="chip chip-warn chip-link" href="{letter_href(r["seller_slug"])}">FDA letter {nice_date(r["last_fda_letter_date"])}</a>'
    return ""

def is_pharmacy(slug, name=""):
    """A pharmacy among the plan sellers (owner queue block 25, 12 Nov 2026: "Online clinics from $149/mo (NovoCare Pharmacy)"
    called a pharmacy a clinic): its kind says pharmacy, or its own name ends in "Pharmacy" (the database files NovoCare
    Pharmacy as telehealth). A line whose cheapest seller is one says "clinics and pharmacies", the book's words for the mix."""
    r = PROFILES.get(slug) or SELLERS.get(slug) or {}
    k = r.get("seller_kind") or ""
    return ("PHARMACY" in k and "CLINIC" not in k and "TELEHEALTH" not in k) or seller_base(name or r.get("seller_name") or "").endswith(" Pharmacy")


def clinic_word(rows, cap=False):
    """"online clinics", or "online clinics and pharmacies" when a pharmacy is among the plan rows given."""
    w = "online clinics and pharmacies" if any(is_pharmacy(r["seller_slug"], r.get("seller_name")) for r in rows) else "online clinics"
    return w[0].upper() + w[1:] if cap else w



def plan_line(g, cls, r=None):
    """"Online clinics from $25/mo (Strut Health)" with its footnote: the goal's plan, or the plan row given; "" when
    there is none."""
    r = r or GOAL_PLANS.get(g["slug"])
    if not r:
        return ""
    sid, n = plan_ref(g, r)
    return (f'<span class="{cls}">{clinic_word([r], True)} from {usd(r["price_monthly"])}/mo ({clinic_link(r["seller_slug"], seller_base(r["seller_name"]), True)})'
            f'<sup><a class="ref" href="#{sid}" aria-label="Source {n}">{n}</a></sup>{plan_letter(r)}</span>')

# Numbers from the database (tools/pull_data.py writes these keys when SITE_DATABASE_URL is set). Without them the
# page renders the hand-written statuses and dates above, unchanged.
DB = DATA.get("db")
LEGAL_DB = DATA.get("legal_db")
# Until the database carries the HHS policy (regime hhs_503a_interim, status listed), its rows come from legal.hhs_policy,
# one per listed substance the database already names, so a database build shows the same status as the repo build.
if LEGAL_DB is not None and HHS and not any(r["regime"] == "hhs_503a_interim" for r in LEGAL_DB):
    _names = {r["substance_slug"]: r["canonical_name"] for r in LEGAL_DB}
    LEGAL_DB = LEGAL_DB + [{"substance_slug": x, "canonical_name": _names[x], "regime": "hhs_503a_interim", "status_value": "listed",
                            "source_url": HHS["url"], "source_id": "hand_hhs_policy", "first_seen_by_us": HHS["seen"], "valid_from": HHS["date"], "fda_listing": None}
                           for x in HHS["substances"] if x in _names]
APPROVED_DB = DATA.get("approved_db") or []
NOT_PEPTIDES_DB = {r["substance_slug"] for r in LEGAL_DB or [] if r.get("is_peptide") is False}  # the option rows' "Not a peptide"
_plan_seen = max((r["last_seen"] for r in GOAL_PLANS.values()), default="")
_prices_on = DB.get("prices_checked_on", "") if DB else ""
STAMP_CHECKED = nice_date(max(_prices_on, _plan_seen)) if (_prices_on or _plan_seen) else CHECKED
GOAL_CHECKED = max(DATA["checked"], _prices_on, _plan_seen)  # the goal pages' data date: hand check, prices, plans
# The one lookup from a database status to what the page shows: (regime, status_value) -> (rank, chip, label, sentence).
# Lower rank wins when a substance has several open statuses. Statuses not listed here (shortage, not_listed) are
# not legal statuses and are skipped.
DB_STATUS = {
    ("fda_approval", "approved"): (0, "ok", "FDA approved", "an FDA-approved product exists"),
    # the HHS policy of 30 Oct 2026 is newer than the FDA's lists for the six peptides it names, so it wins over them
    ("hhs_503a_interim", "listed"): (0.5, "neutral", "Not approved", HHS.get("note", "")),
    # the database carries the policy as "enforcement_discretion" (7 Nov 2026); the same fact, so the same words (owner: the HHS text stays)
    ("hhs_503a_interim", "enforcement_discretion"): (0.5, "neutral", "Not approved", HHS.get("note", "")),
    ("fda_cat2_safety", "category_2"): (1, "neutral", "Not approved", "on the FDA list of substances that may be unsafe to compound"),
    ("fda_503a_category", "category_2"): (2, "neutral", "Not approved", "the FDA found safety concerns; pharmacies may not compound it"),
    ("fda_503a_category", "category_3"): (3, "neutral", "Not approved", "nominated for compounding without enough data; pharmacies may not compound it"),
    ("fda_nomination_withdrawn", "withdrawn"): (4, "neutral", "Not approved", "its nomination for pharmacy compounding was withdrawn"),
    ("fda_503a_category", "category_1"): (5, "warn", "Pharmacy-made", "pharmacies may compound it while the FDA reviews it; no approved product"),
}


def brand_base(name):
    """"Mounjaro (Autoinjector)" and "Mounjaro Kwikpen" are both Mounjaro: the first word, without the bracket, title case."""
    words = [w for w in re.sub(r"\(.*?\)", "", name).split() if w.upper() not in ("MEN'S", "WOMEN'S")]
    return words[0].title()


def db_status(slug):
    """The substance's winning open status from the database, or None."""
    rows = [(DB_STATUS[(r["regime"], r["status_value"])], r) for r in LEGAL_DB or []
            if r["substance_slug"] == slug and (r["regime"], r["status_value"]) in DB_STATUS]
    if not rows:
        return None
    (rank, chip, label, sentence), row = min(rows, key=lambda x: x[0][0])
    # a status split by route (GHK-Cu: category 1 "except for injectable routes", a withdrawn nomination "for injectable
    # routes"; data agent's task 33): both rows are shown, each with its own words, listing and source, the same everywhere
    inj = [x for x in rows if re.search(r"\(for injectable routes", x[1].get("fda_listing") or "")]
    other = [x for x in rows if re.search(r"\(except for injectable routes", x[1].get("fda_listing") or "")]
    routes = [(by, x[0][3], x[1]) for by, x in (("by injection", min(inj, key=lambda x: x[0][0]) if inj else None),
                                                 ("by other routes", min(other, key=lambda x: x[0][0]) if other else None)) if x]
    if len(routes) == 2:
        sentence = "; ".join(f"{by}, {said}" for by, said, _ in routes)
    # generic products carry the substance's own name as their brand; those are not brands (Finasteride -> Propecia, Proscar)
    generic = row["canonical_name"].split()[0].title()
    brands = sorted({brand_base(a["brand_name"]) for a in APPROVED_DB if a["substance_slug"] == slug and a.get("brand_name")} - {generic})[:4]
    name = row["canonical_name"] + (f' ({", ".join(brands)})' if brands and chip == "ok" else "")
    # the FDA's own wording, from the same row as the status shown (fda_listing; shown in small, never required). GHK-Cu has
    # two rows with two wordings ("except for injectable" on category 1, "for injectable" on the withdrawn nomination);
    # another row's wording under this status would pair the wrong facts.
    listing = row.get("fda_listing") or ""
    split = [{"listing": r.get("fda_listing") or "", "url": r["source_url"]} for _, _, r in routes] if len(routes) == 2 else []
    return {"chip": chip, "label": label, "sentence": sentence, "name": name, "url": row["source_url"],
            "seen": min(r["first_seen_by_us"] for _, _, r in routes) if split else row["first_seen_by_us"],
            "listing": "; ".join(f'"{x["listing"]}"' for x in split)[1:-1] if split else listing, "routes": split,
            # the short form for a meta description (160 characters)
            "meta": "by injection, its compounding nomination was withdrawn; by other routes, pharmacies may compound it" if split else ""}


def source_word(url):
    """The link word for a status source: "FDA source" for fda.gov, else "Source" (the HHS policy)."""
    return "FDA source" if "fda.gov" in url else "Source"


def listing_html(s):
    """The FDA's own wording for a substance in small under its status, when the database has it (fda_listing). A status
    split by route shows both listings, each linked to its own FDA source."""
    if s and s.get("routes"):
        return ('<span class="listing">FDA listings: ' + "; ".join(
            f'<a href="{escape(x["url"])}" rel="nofollow">"{escape(x["listing"])}"</a>' for x in s["routes"]) + "</span>")
    return f'<span class="listing">FDA listing: "{escape(s["listing"])}"</span>' if s and s.get("listing") else ""


def status_chip(item, chip_key="chip", label_key="status"):
    """An option's status chip: the database's when it has a row for the substance, else the hand-written one. A cosmetic
    product (hand chip "info") keeps its own chip: the database status is for the substance as a drug, e.g. injectable
    GHK-Cu, not for a serum sold as a cosmetic (owner, 31 Oct 2026)."""
    s = db_status(item["substance"]) if item.get("substance") and item.get(chip_key) != "info" else None
    return f'<span class="chip chip-{s["chip"]}">{s["label"]}</span>' if s else f'<span class="chip chip-{item[chip_key]}">{item[label_key]}</span>'


def refs(item, goal, price=True):
    """Footnote links for the numbers in an option's copy (rulebook: no number without its source). price=False leaves
    out the price sources, for a row whose price pad links its own."""
    ns = [(n, n) for n in item.get("src", [])]
    if price:
        ns += ([(PRICE_REF[goal], "price-" + goal)] if item.get("price") in PRICE_REF else []) + ([OPT_REF[id(item)]] if id(item) in OPT_REF else [])
    return (" <sup>" + ", ".join(f'<a href="#src-{a}">{n}</a>' for n, a in ns) + "</sup>") if ns else ""


def plain_status(item, drop_price=False):
    """The plain status line. A price written in the copy is shown only when its source is on the page, and is left out
    when the row's price pad already shows it (drop_price)."""
    s = item["status_plain"]
    if "$" in s and (drop_price or not (item.get("price") or item.get("price_source"))):
        s = " ".join(part for part in s.replace(". ", ".\n").split("\n") if "$" not in part)
    return s

# The body figure (design book, The body figure): our own offline render of the CC0 MakeHuman model, made by
# tools/render_body/. Only the images and manifest.json ship; assets/body/ holds one folder per look. Pins sit where the
# render's own camera puts them; a goal's view (zoom z, centre v) comes from the manifest too.
BODY = json.loads((ROOT / "assets" / "body" / "manifest.json").read_text(encoding="utf-8"))
# Home's chooser, its goal cards and the 404 list hold the goals with a pin on the figure (every chooser goal is on the
# figure, pages.md, Home). A goal page without a pin (/menopause/) is built but stays off them until the figure has its pin.
# Menopause leaves the goal list and the menu (queue block 55, point 2; ODOBRENO DIZAJN - Karlo - 20.11.2026): /menopause/
# stays live and in the sitemap, and the seller pages it lists link to it (off_menu_links).
OFF_MENU_GOALS = {"menopause"}
CHOOSER_GOALS = [g for g in ALL_GOALS if all(g["slug"] in v["pins"] for v in BODY["variants"].values()) and g["slug"] not in OFF_MENU_GOALS]
BODY_DEFAULT = "neutral-clay"


def figure_3d(variant=BODY_DEFAULT):
    base = f"/assets/body/{variant}/"
    pins = BODY["variants"][variant]["pins"]
    btns = []
    for i, g in enumerate(CHOOSER_GOALS):
        u, v = pins[g["slug"]]
        on = i == 0
        btns.append(f'<span class="pin{" on" if on else ""}" aria-hidden="true" data-goal="{g["slug"]}" aria-pressed="{"true" if on else "false"}" '
                    f'aria-label="{g["label"]}" style="left:{u * 100:.2f}%;top:{v * 100:.2f}%"><span class="pin-ring"><span class="pin-dot"></span></span></span>')
    views = json.dumps({k: {"z": x["z"], "v": x["v"]} for k, x in BODY["views"].items()}, separators=(",", ":"))
    return (f"<div class=\"fig fig3d\" role=\"group\" aria-label=\"Choose a goal on the body\" data-base=\"{base}\" data-views='{views}'>"
            f'<div class="fig3d-view"><div class="fig3d-stage"><img class="fig3d-full" src="{base}full-744.webp" '
            f'srcset="{base}full-380.webp 190w, {base}full-744.webp 372w, {base}full-1080.webp 540w" '
            f'sizes="(max-width: 899px) 95px, (min-width: 2200px) 270px, (min-width: 1600px) 240px, 186px" '
            f'width="540" height="1080" alt="">{"".join(btns)}</div></div>'
            f'<span class="fig3d-label" hidden></span>'
            f'<button type="button" class="btn btn-line btn-sm fig3d-back" aria-label="Back to full body" hidden>Full body</button></div>')


# Research-use sellers per substance (site.products and site.sellers, tools/pull_data.py keeps each seller's cheapest
# listing, ten per substance). The seller window (pages.md, Home) shows them with their background check; seller names
# are plain text and nothing in the window links to a seller (owner, 31 Oct 2026; tools/check.py enforces it).
PRODUCTS = DATA.get("products") or []
# Supplement listings (site.json "supplement_products", tools/pull_data.py keep_supplements; queue block 42, 16 Nov 2026): each
# supplement shop's cheapest listing per substance, kept apart from PRODUCTS so they never enter a research-use window or count.
SUPPLEMENTS = DATA.get("supplement_products") or []
SELLERS = {r["seller_slug"]: r for r in DATA.get("sellers") or []}
# Seller pages (pages.md, Seller): one per seller in site.seller_profile, through tools/pull_data.py
PROFILES = {r["seller_slug"]: r for r in DATA.get("seller_profiles") or []}


def published_paths():
    """Every page the live site publishes, also one that is not in the sitemap (a noindex,follow comparison of two sellers,
    queue block 60): the live /pages.json the deploy fetches into LIVE_PAGES (tools/live_sitemap.py), else the last build's
    dist/pages.json (read before dist is cleared). Without it a live pair that left the sitemap lost its protection and its
    page left the build with no redirect (23 Nov 2026, w1 report: 32 comparisons on the deploy after block 60)."""
    for f in (os.environ.get("LIVE_PAGES"), DIST / "pages.json"):
        if f and Path(f).is_file():
            try:
                return {x["path"] for x in json.loads(Path(f).read_text(encoding="utf-8")) if str(x.get("path", "")).endswith("/")}
            except (ValueError, TypeError, AttributeError):
                return set()
    return set()


_PUBLISHED = published_paths()


def _live_seller_pages():
    """The seller pages already published: the live sitemap the deploy fetches into LIVE_SITEMAP, else the last build's own
    sitemap files (read before dist is cleared)."""
    f = os.environ.get("LIVE_SITEMAP")
    files = [Path(f)] if f and Path(f).is_file() else [DIST / "sitemap.xml"] + sorted(DIST.glob("sitemap-*.xml"))
    text = "".join(x.read_text(encoding="utf-8") for x in files if x.is_file())
    return set(re.findall(re.escape(SITE) + r"/sellers/([a-z0-9-]+)/</loc>", text))


def _live_paths():
    """Every path in the live sitemap (LIVE_SITEMAP), else in the last build's sitemap files; read once, before dist is cleared."""
    return _LIVE_PATHS


def _read_live_paths():
    f = os.environ.get("LIVE_SITEMAP")
    files = [Path(f)] if f and Path(f).is_file() else [DIST / "sitemap.xml"] + sorted(DIST.glob("sitemap-*.xml"))
    text = "".join(x.read_text(encoding="utf-8") for x in files if x.is_file())
    return {re.sub(r"^https?://[^/]+", "", u) or "/" for u in re.findall(r"<loc>([^<]+)</loc>", text)} | _PUBLISHED


_LIVE_PATHS = _read_live_paths() if SUCCESSORS else set()
SUCCESSOR_MOVES = {}
GONE_CMP_MOVES = {}  # live clinic comparisons this build no longer makes, filled in main() (owner, 20 Nov 2026)


# A seller that leaves the data keeps its page (site map rule 5.1, no page is deleted; owner task 25, 9 Nov 2026): when its
# page is live and data/redirects.json sends it nowhere, the page is built from its last profile, from data/seller_archive.json
# or the live /seller-archive.json the deploy fetches into LIVE_SELLER_ARCHIVE. It has no Visit button, no /out/ link and no
# compare button, says it left our data, and stays in the sitemap. Every build publishes the profiles it holds there.
_moved = json.loads((ROOT / "data" / "redirects.json").read_text(encoding="utf-8")) if (ROOT / "data" / "redirects.json").exists() else {}
_moved |= {f"/sellers/{r['old_slug']}/": f"/sellers/{r['new_slug']}/" for r in DATA.get("seller_redirects") or []}  # 4C moves
_moved |= {f"/sellers/{o}/": f"/sellers/{n}/" for o, n in SUCCESSORS.items()}  # closed with a successor (block 46)
SELLER_ARCHIVE = {}
for _f in (os.environ.get("LIVE_SELLER_ARCHIVE"), ROOT / "data" / "seller_archive.json"):
    if _f and Path(_f).is_file():
        try:
            SELLER_ARCHIVE.update(json.loads(Path(_f).read_text(encoding="utf-8")).get("sellers") or {})
        except ValueError:
            pass
GONE = {}
if PROFILES:
    _live = _live_seller_pages()
    GONE = {k: {**v, "gone": True, "paid_url": None} for k, v in SELLER_ARCHIVE.items()
            if k not in PROFILES and k in _live and f"/sellers/{k}/" not in _moved}
    PROFILES.update(GONE)
# Plan deep links (owner, queue block 44, 18 Nov 2026; paid.deep_links): a paid button on a plan row goes to
# /out/<seller>/<target>/, which lands on the plan's own page through the network. The deploy (DEEP_LINK_CHECK=1) asks each
# target once; a 404, a redirect to another host or no answer keeps /out/<seller>/ and is listed in the run log.
DEEP = paid.deep_links(PLANS, PROFILES)
if os.environ.get("DEEP_LINK_CHECK") == "1" and DEEP:
    DEEP, _dropped = paid.checked_deep_links(DEEP)
    for _out, _target, _why in _dropped:
        print(f"deep link: {_out} -> {_target}: {_why}, the button keeps the seller's home page", file=sys.stderr)
print(f"deep links: {len(DEEP)} plan rows to {len({v['out_path'] for v in DEEP.values()})} plan pages", file=sys.stderr)


def plan_paid(seller_slug, plan, paid_url):
    """The /out/ path of a paid button: the plan's deep link page when it has one, else the seller's `paid_url`."""
    d = DEEP.get((seller_slug, (plan or {}).get("plan_slug")))
    return d["out_path"] if d and paid_url == PROFILES.get(seller_slug, {}).get("paid_url") else paid_url


# A tool (pages.md, Category, Tools) does not prescribe: no seller page, not counted as a clinic. A shop stays a shop. An entry
# with `clinic` prescribes too (Vitals Vault, owner answer to #104 Q1 A): it keeps its seller page and counts as a clinic.
TOOL_PROFILES = {t["seller_slug"]: PROFILES.pop(t["seller_slug"]) for g in DATA.get("goals") or [] for t in g.get("tools") or []
                 if not t.get("clinic") and not (PROFILES.get(t["seller_slug"]) or {"product_count": 1}).get("product_count")}
# Shops and clinics (peptide-data decision 26; pages.md, Rules that apply to every page): a shop lists products
# (product_count > 0), a clinic only plans (product_count 0). Every list of shops takes SHOPS; a clinic is never in one.
SHOPS = {k: r for k, r in PROFILES.items() if (r.get("product_count") or 0) > 0}
CLINIC_PROFILES = {k: r for k, r in PROFILES.items() if k not in SHOPS}

# Seller offer pages, test of 20 (queue block 28, task 6A; site map rules section 1 and decision 3; design/pages/new-types.md,
# Seller offer; ODOBRENO PRAVILA - Karlo - 9. 11. 2026 - 6A test). The pairs are in data/offer_test.json. Off unless
# PC_OFFERS is set, except the pilot below, built indexable in its own sitemap file (sitemap-offer.xml);
# PC_OFFERS="preview" builds every listed pair that shows at least one of the three things, with noindex, for the owner to look at.
OFFERS_ON = os.environ.get("PC_OFFERS") or ""
OFFER_TEST = json.loads((ROOT / "data" / "offer_test.json").read_text(encoding="utf-8")) if (ROOT / "data" / "offer_test.json").exists() else {}
HIST_MIN_POINTS, HIST_MIN_DAYS = 3, 60  # price history: at least 3 checks over 60 days (nav-parts.md, Price history)


def plan_is_blend(p):
    """A plan of several ingredients (site map rules: blends never get an offer page). The data lists only the substances we
    track (substance_slugs), so "Red Pill (Tadalafil/Pycnogenol)" carries tadalafil alone: a plan whose name joins ingredients
    with "/", "+" or "with" counts as a blend too (decided in queue block 28, 9 Nov 2026; the data has no blend flag for plans)."""
    name = re.sub(r"\bNAD\+", "NAD", p.get("plan_name") or "", flags=re.I)  # "NAD+" is one substance's name, not a "+"
    return len(p.get("substance_slugs") or []) > 1 or bool(re.search(r"/|\+|\bwith\b", name, re.I))


def offer_plans(seller, sub):
    """The clinic's priced plans of exactly this one substance, cheapest first; blends never count."""
    return sorted((p for p in PLANS if p["seller_slug"] == seller and p["substance_slug"] == sub and p.get("price_monthly") is not None
                   and not plan_is_blend(p)), key=lambda p: (float(p["price_monthly"]), p["plan_name"]))


def plan_terms(p):
    """A plan's terms the seller and substance pages do not show: [(name, value)] for its commitment, its first-month price
    and its consult fee. The monthly price and the care fee are on the seller page already, so they do not count."""
    out = []
    if p.get("commitment_months"):
        out.append(("Commitment", plural(int(p["commitment_months"]), "month")))
    if p.get("price_standard") is not None and p.get("lowest_commitment_months"):
        out.append(("Lowest price", f'{usd(p["price_monthly"])} a month on a {int(p["lowest_commitment_months"])}\u2011month plan; '
                                    f'{usd(p["price_standard"])} a month on the shortest plan'))
    # queue block 48: the intro and sale lines name the standard price after them; a 4-week bill and a list price are said
    for x in price_kind_notes(p):
        name = ("Intro price" if " first " in x else "Sale" if " sale" in x else "Billing" if x.startswith("billed") else
                "Price basis" if x == LIST_PRICE_NOTE else "Membership" if x == MEMBERSHIP_UNKNOWN else None)
        if name:
            out.append((name, x))
    if p.get("consult_fee") is not None:
        out.append(("Consult fee", "none" if float(p["consult_fee"]) == 0 else usd(p["consult_fee"])))
    return out


def offer_history(p):
    """The plan's own price history, [(day, monthly with care fee)], when it has HIST_MIN_POINTS checks over HIST_MIN_DAYS."""
    pts = sorted({(r["observed_on"][:10], round(float(r["price_monthly"]) + float(r.get("membership_fee_monthly") or 0), 2))
                  for r in DATA.get("plan_price_history") or [] if r["seller_slug"] == p["seller_slug"] and r["plan_slug"] == p["plan_slug"]
                  and r.get("price_monthly") is not None})
    if len(pts) < HIST_MIN_POINTS or (date.fromisoformat(pts[-1][0]) - date.fromisoformat(pts[0][0])).days < HIST_MIN_DAYS:
        return []
    return pts


def offer_things(seller, sub):
    """Which of the three things the offer page shows that its parents do not (site map rules, section 1)."""
    plans = offer_plans(seller, sub)
    return {"price history": any(offer_history(p) for p in plans),
            "lab report": False,  # an online clinic publishes no lab reports (pages.md, Seller: checked on four facts)
            "plan terms": any(plan_terms(p) for p in plans)}


def offer_passes(pair):
    """The Google rule for a seller offer: at least one of the three things, and a measured search or two of the three."""
    n = sum(offer_things(pair["seller"], pair["substance"]).values())
    return n >= 1 and ((pair.get("search") or {}).get("volume", 0) > 0 or n >= 2)


OFFER_PAIRS = [x for x in OFFER_TEST.get("pairs") or [] if x["seller"] in CLINIC_PROFILES and offer_plans(x["seller"], x["substance"])]
# The pilot of 3 (queue block 28c; ODOBRENO PRAVILA - Karlo - 9. 11. 2026 - 6A pilot 3, template ODOBRENO SEO - Karlo -
# 9. 11. 2026 - PR #161): only the pairs in offer_test.json "pilot" are indexable, built without PC_OFFERS, while they pass.
OFFER_PILOT = {tuple(x) for x in (OFFER_TEST.get("pilot") or {}).get("pairs") or []}
OFFER_INDEXED = {(x["seller"], x["substance"]) for x in OFFER_PAIRS if (x["seller"], x["substance"]) in OFFER_PILOT and offer_passes(x)}
OFFER_BUILT = OFFER_INDEXED | {(x["seller"], x["substance"]) for x in OFFER_PAIRS
                               if OFFERS_ON == "preview" and sum(offer_things(x["seller"], x["substance"]).values()) >= 1}


def offer_link(seller, sub, text):
    """`text` linked to the offer page when that page is indexed (site map rule 4.3), else unchanged."""
    return f'<a href="/sellers/{seller}/{sub}/">{text}</a>' if (seller, sub) in OFFER_INDEXED else text
# A real logo (pages.md, Seller tile): the entry in data/seller_logos.json and the brand's file in assets/logos/, both, never a shop.
# A tool has no seller page: its logo is used only in the Tools block. An entry with neither a page nor a tool waits for its seller.
TOOL_LOGOS = {}
# Entries and files keep the slug they were saved under; a seller that moved (site.seller_redirects) finds its logo by the
# old one, so Strut Health (strut-health-strut-health-llc -> strut-health) keeps its logo after the move.
# Rule D-18 (owner, 6 Dec 2026, block X6; replaces the tile rule of 4 Nov 2026): a seller with a paid link shows its real
# logo wherever its tile is drawn; a seller without one shows the monogram tile, also when a logo file exists. Decided
# from the data at build time, so a seller that gains or loses its paid link switches by itself.
PAID_SLUGS = ({r["seller_slug"] for r in DATA.get("seller_profiles") or [] if r.get("paid_url")}
              | {r["seller_slug"] for r in paid.load().get("redirects") or []})
for _key, _logo in json.loads((ROOT / "data" / "seller_logos.json").read_text(encoding="utf-8")).items():
    _slug = SELLER_MOVES.get(_key, _key)
    _file = next((f for f in (ROOT / "assets" / "logos" / f"{_key}.{e}" for e in ("svg", "png")) if f.exists()), None)
    if _slug not in PAID_SLUGS:
        continue
    if _file and _slug in CLINIC_PROFILES:
        CLINIC_PROFILES[_slug].update(_logo, logo_path=f"/assets/logos/{_file.name}")
    elif _file and _slug in {t["seller_slug"] for g in DATA.get("goals") or [] for t in g.get("tools") or []} and _slug not in SHOPS:
        TOOL_LOGOS[_slug] = {**_logo, "logo_path": f"/assets/logos/{_file.name}"}


# States a clinic does not serve (pages.md, Category and Seller; owner task 4 Nov 2026): data/clinic_states.json, keyed by
# seller slug, until the database has a column. Never typed into a page.
# site.seller_states (a row per seller, or per seller and state) replaces the file once the database has it.
def clinic_states():
    view = {}
    for r in DATA.get("seller_states") or []:
        raw = r.get("excluded_states") or r.get("not_in") or r.get("state_code") or r.get("state") or []
        view.setdefault(r["seller_slug"], {"not_in": []})["not_in"] += re.findall(r"[A-Z]{2}", raw) if isinstance(raw, str) else list(raw)
    return view or {k: v for k, v in json.loads((ROOT / "data" / "clinic_states.json").read_text(encoding="utf-8")).items() if not k.startswith("_")}


CLINIC_STATES = clinic_states()


def strip_tags(t):
    return re.sub(r"<[^>]+>", "", t or "")


def state_attrs(slug):
    """A clinic's row for the state filter (pages/windows.md, State filter): its slug and the states it does not serve. No
    exclusion data means it serves every state."""
    states = (CLINIC_STATES.get(slug) or {}).get("not_in") or []
    return f' data-clinic="{slug}"' + (f' data-no="{" ".join(states)}"' if states else "")


def state_filter(noun="clinics", target=""):
    """"Your state": one control in a filter row. nav.js fills the select, keeps the choice in this browser and hides the rows of
    clinics that do not serve it. Hidden without JavaScript, where every row shows."""
    to = f' data-state-for="{target}"' if target else ""
    return (f'<label class="state-filter" hidden><span>Your state</span><select class="input" data-state data-noun="{noun}"{to} data-filter="state">'
            '<option value="all">All states</option></select></label>')


STATE_N = '<p class="small state-n" aria-live="polite" hidden></p>'


def not_in_line(slug, tag="span"):
    """"Not available in: AL, AK, ..." as one small line, or "" for a clinic that serves every state."""
    states = (CLINIC_STATES.get(slug) or {}).get("not_in")
    return f'<{tag} class="not-in">Not available in: {", ".join(states)}</{tag}>' if states else ""


def clinic_button(seller_slug, label, small="Our clinic page", plan=None, paid_ok=True, in_table=False, placement="clinic table"):
    """A clinic's one action (Home v2, 3 Nov 2026), on clinic_row_act's rule (owner answer Q1 a and decision C8, 3 Nov
    2026): btn-action "Visit <Name> ..." through /out/<seller>/ with "Paid link" under it only when the data carries the
    clinic's paid link (`paid_url` on the plan row, else on its profile; none yet; site.paid_links applies the paid link
    rule, pages.md, Buttons, and an FDA letter alone does not block it, owner decision 4 Nov 2026); else
    btn-wait `label` to our page on the clinic with `small` under it; "" when we have no page on the clinic."""
    r = PROFILES.get(seller_slug)
    if not r:
        return ""
    paid = (plan or {}).get("paid_url") or r.get("paid_url")
    if paid_ok and paid:
        tail = label.split(" · ", 1)[1] if " · " in label else ""
        paid = plan_paid(seller_slug, plan, paid)
        return (f'<span class="pick-act"><a class="btn btn-action btn-sm" href="{paid_href(seller_slug, paid)}"{paid_ev(seller_slug, paid, placement, plan)}{PAID_ATTRS}>'
                f'Visit {button_name(r["seller_name"])}{" · " + tail if tail else ""}{NEW_TAB}'
                + ('<span class="paid">Paid link</span></a></span>' if in_table else '</a><span class="paid">Paid link</span></span>'))
    return (f'<span class="pick-act"><a class="btn btn-wait btn-sm" href="/sellers/{seller_slug}/"{plans_ev(seller_slug, plan)}>{label}</a>'
            f'{"" if in_table else f"""<span class="paid">{small}</span>"""}</span>')


def end_dot(text):
    """A sentence ending in a company name gets one full stop: "Found Health, Inc." stays as it is, never "Inc.." (owner,
    ODOBRENO SEO - Karlo - 25. 11. 2026 - Inc dot fix)."""
    return text if text.endswith(".") else text + "."


def clinic_link(seller_slug, name, inline=False):
    """A clinic's name as a link to its page on our site when it has one, else plain text; never the clinic's own site.
    `inline` for a name inside a line of text (no name style)."""
    if seller_slug in PROFILES:
        return f'<a href="/sellers/{seller_slug}/">{name}</a>' if inline else f'<a class="name" href="/sellers/{seller_slug}/">{name}</a>'
    return name if inline else f'<span class="name">{name}</span>'



def clean(t):
    """Sellers' product names as text the site may show: no em or en dashes, single spaces."""
    return " ".join(str(t).replace("\u2014", "-").replace("\u2013", "-").split())


def seller_name(r):
    return seller_base(clean(r["seller_name"]))  # never a legal name in brackets, whatever the data holds


def money(v):
    return f"${v:,.2f}"


def month_year(iso):
    d = date.fromisoformat(iso)
    return d.strftime("%b %Y")


def substance_name(slug):
    """The window heading: the name readers already see for the substance (owner, 31 Oct 2026), never the slug: the
    "Is it legal today?" row for that substance alone, else the database's name for it, else the shortest option name
    that carries it."""
    row = next((r["peptide"] for r in LEGAL["rows"] if r.get("substances") == [slug]), None)
    db = next((r["canonical_name"] for r in LEGAL_DB or [] if r["substance_slug"] == slug), None)
    opts = [p["name"] for g in ALL_GOALS for p in g["peptides"] if slug in subs_of(p)]
    return row or db or min(opts, key=len)


# Cosmetic product forms (peptide-data products.product_form): a cosmetic option's window lists only these, a research-use
# option's window never does (owner UX audit, 3 Nov 2026: the GHK-Cu serum row opened injectable vials). "topical" counts
# too (owner answer, 3 Nov 2026); tools/pull_data.py keeps the same list.
COSMETIC_FORMS = ("cream", "serum", "lotion", "gel", "topical")
is_cosmetic = lambda p: p["status"].startswith("Cosmetic")


COSMETIC_KINDS = ("cosmetic", "scalp")
SCALP_WORDS = re.compile(r"\b(?:hair|scalp)\b", re.I)


def form_ok(r, kind):
    """kind None: every listing; "cosmetic": cosmetic forms only; "scalp": cosmetic forms whose name says hair or scalp (data
    agent's task 33: a body lotion or a skin cream is not a scalp serum); "research": every listing not of a cosmetic form."""
    if kind is None:
        return True
    if kind == "scalp":
        return r.get("form") in COSMETIC_FORMS and bool(SCALP_WORDS.search(r.get("product_name") or ""))
    return (r.get("form") in COSMETIC_FORMS) == (kind in COSMETIC_KINDS)


def vial_ppm(rows):
    """The prices per mg a research-use "from $X/mg" may use: vials only (site.products.form = 'vial'), inside the /compare/
    band; powders and listings with no form do not count (data agent's task 33, 7 Nov 2026)."""
    return [r["price_per_mg"] for r in rows if r.get("form") == "vial" and r.get("price_per_mg") is not None
            and PPM_LOW <= r["price_per_mg"] <= PPM_HIGH]


def seller_rows(slug, kind=None):
    """The listings for one substance, one per seller (its cheapest by price per mg, blends and unknown amounts last),
    of one kind (form_ok). The rows are sorted by the seller's score, high first, then by how many products it lists,
    more first, then by name (owner, 2 Nov 2026); a seller without a score goes last."""
    key = lambda r: (r.get("price_per_mg") is None, r.get("price_per_mg") or 0, r.get("price_usd") or 0, r["seller_slug"])
    best = {}
    for r in sorted((r for r in PRODUCTS if r["substance_slug"] == slug and r["seller_slug"] not in CLINIC_PROFILES
                     and form_ok(r, kind)), key=key):
        best.setdefault(r["seller_slug"], r)
    def order(r):
        s = SELLERS.get(r["seller_slug"], {})
        return (-(s.get("score") if s.get("score") is not None else -1), -(s.get("product_count") or 0),
                clean(s.get("seller_name") or r["seller_name"]).lower())
    return sorted(best.values(), key=order)


# The seller score (pages.md, Seller window, owner 2 Nov 2026): five yes/no checks from site.sellers, in this order, with
# the short name each mark carries. Facts we hold about the seller, never a safety or quality grade.
SCORE_CHECKS = [("score_lab_testing", "Lab reports"), ("score_no_fda_letter", "No FDA letter"),
                ("score_registered_company", "Found in a state registry"), ("score_legal_pages", "Legal pages"),
                ("score_fresh_prices", "Fresh prices")]
# Online clinics are scored out of 4 (owner decision C9, 3 Nov 2026; pages.md, Seller): they publish no lab reports, so
# the lab check is never counted for a clinic. A score is never compared across the two kinds.
CLINIC_RULE = ("Online clinics prescribe and ship medicines; they publish no lab reports, so a clinic is checked on four facts, "
               "not five: no FDA warning letter, registered company, legal pages, fresh prices. A shop is checked on five. "
               "A score is never compared across the two kinds.")


def seller_checks(r):
    """The checks this seller is scored on: a clinic's four, a shop's five."""
    return SCORE_CHECKS[1:] if r["seller_slug"] in CLINIC_PROFILES else SCORE_CHECKS


def score_of(r):
    """A clinic's score: the count of its four met checks, from the booleans (the lab check never counts). A shop's: `score`."""
    return sum(bool(r.get(k)) for k, _ in seller_checks(r)) if r["seller_slug"] in CLINIC_PROFILES else r.get("score")


def out_of(r):
    return len(seller_checks(r))


# the FDA letters matched by address, for the rating (the same rows as SELLER_LETTERS, which is built later in this file;
# the price windows draw the rating while the module loads)
RATING_LETTERS = {}
for _r in DATA.get("seller_letters") or []:
    if _r.get("match_kind") == "domain_or_address":
        RATING_LETTERS.setdefault(_r["seller_slug"], []).append(_r)


def seller_rating(r):
    """The seller's "Legit?" rating (rating.py; queue block 59, owner decisions 21 Nov 2026): the only way a page calls a
    seller "Legit". None for a seller with no score yet."""
    if not r or score_of(r) is None:
        return None
    return RATING.seller_rating(r, RATING_LETTERS.get(r["seller_slug"], []),
                                [(k, {"score_registered_company": "State registry"}.get(k, t)) for k, t in seller_checks(r)],
                                r.get("seller_kind") == "S1_RUO", lambda d: nice_date(d) if d else "")


def rating_chip(r):
    """The rating as one chip (existing book chips until w1 draws the rating part; to-w1.md, block 59)."""
    x = seller_rating(r)
    return f'<span class="chip {x["chip"]} rating" data-rating="{x["key"]}">{x["label"]}</span>' if x else ""


def score_line(r):
    """"N of 5 checks" with the five checks as small marks in one line: met chip-ok, not met chip-neutral with a dashed
    ink-muted border, so the state never rests on colour alone (owner answer Q1 a, 2 Nov 2026; it is also spoken).
    Nothing when the seller has no score yet."""
    s = SELLERS.get(r["seller_slug"], {})
    if s.get("score") is None:
        return ""
    marks = "".join(f'<span class="chip chip-{"ok" if s.get(k) else "neutral"} mark-{"yes" if s.get(k) else "no"}">'
                    f'<span class="vh">{t}: {"yes" if s.get(k) else "no"}</span><span aria-hidden="true">{t}</span></span>' for k, t in SCORE_CHECKS)
    return (f'{rating_chip(PROFILES.get(r["seller_slug"]))}<span class="score"><span class="score-n"><span class="num">{s["score"]}</span> of {len(SCORE_CHECKS)} checks</span>'
            f'<span class="score-marks">{marks}</span></span>')


def check_chips(r):
    """The six-point background check of one seller row: a chip each, never a blank."""
    s = SELLERS.get(r["seller_slug"], {})
    chip = lambda k, t: f'<span class="chip chip-{k}">{t}</span>'
    coa = chip("ok", f"This product: COA yes ({r.get('coa_count') or 0})") if r.get("has_coa") else chip("warn", "This product: no COA")
    n = s.get("fda_letter_count")
    letters = chip("neutral", "FDA warning letters: unknown") if n is None else (
        chip("ok", "FDA warning letters: none") if n == 0 else chip("warn", f"FDA warning letters: {n}"))
    company = (chip("ok", "Company: " + ", ".join(x for x in (s.get("legal_entity_name"), s.get("registry_state")) if x))
               if s.get("legal_entity_name") else chip("neutral", "Company: not verified"))
    st = r.get("seller_status")
    status = chip("ok" if st == "active" else "neutral", f"Status: {st or 'unknown'}")
    first = chip("neutral", f"First seen: {month_year(s['first_seen']) if s.get('first_seen') else 'unknown'}")
    seen = r.get("price_observed_at") or r.get("last_seen")
    checked = chip("neutral", f"Price checked: {nice_date(seen) if seen else 'unknown'}")
    return f'<span class="chips">{coa}{letters}{company}{status}{first}{checked}</span>'


def seller_table(slug, kind=None):
    """One substance's sellers as a table, its source lines and its newest last_seen. No link to a seller."""
    rows = seller_rows(slug, kind)
    newest = max((r["last_seen"] for r in rows if r.get("last_seen")), default="")
    scored = max((SELLERS.get(r["seller_slug"], {}).get("score_checked_on") or "" for r in rows), default="")
    trs, src = [], []
    for r in rows:
        name = clean(r["product_name"])
        variant = clean(r["variant_title"]) if r.get("variant_title") and r["variant_title"] != "Default Title" else ""
        if variant and variant.lower() not in name.lower():
            name += f", {variant}"
        size = f'{r["amount_mg"]:g} mg' if r.get("amount_mg") else "size unknown"
        if kind in COSMETIC_KINDS and r.get("form"):  # the form word per row in a cosmetic window ("Serum", "Cream", "Topical")
            size = f'{r["form"].capitalize()} · {size}'
        price = money(r["price_usd"]) if r.get("price_usd") is not None else "unknown"
        ppm = (f'{per_mg(r["price_per_mg"])}/mg' if r.get("price_per_mg") is not None else "blend" if r.get("is_blend") else "unknown")
        seller = seller_base(clean(SELLERS.get(r["seller_slug"], {}).get("seller_name") or r["seller_name"]))
        # the name opens our page on the seller when it has one (owner task 2 Nov 2026); never the seller's own site
        name_html = (f'<a class="name" href="/sellers/{r["seller_slug"]}/">{seller}</a>' if r["seller_slug"] in PROFILES
                     else f'<span class="name">{seller}</span>')
        trs.append(f'<tr data-seller="{r["seller_slug"]}" data-form="{escape(r.get("form") or "")}"><td>{name_html}</td><td data-l="Product">{name}<span class="sub">{size}</span></td>'
                   f'<td data-l="Price"><span class="num">{price}</span></td>'
                   + ("" if kind in COSMETIC_KINDS else f'<td data-l="Per mg"><span class="num">{ppm}</span></td>') +
                   f'<td class="checks">{score_line(r)}{check_chips(r)}{seller_closed_chip(r["seller_slug"])}</td></tr>')
        seen = r.get("price_observed_at") or r.get("last_seen")
        src.append(f'<li>{seller}, {name}{", " + nice_date(seen) if seen else ""}: {r["product_url"]}</li>')
    per_mg_th = "" if kind in COSMETIC_KINDS else '<th scope="col">Per mg</th>'  # a cream has no price per mg
    table = (f'<div class="tbl-wrap"><table class="tbl"><thead><tr><th scope="col">Seller</th><th scope="col">Product</th>'
             f'<th scope="col">Price</th>{per_mg_th}<th scope="col">Background check</th></tr></thead>'
             f'<tbody>{"".join(trs)}</tbody></table></div>')
    return table, src, newest, scored


def subs_of(p):
    """An option's substances for the seller window: its `substance`, or its `substances` list (a row that stands for
    several research-use peptides, e.g. "Injectable peptides sold for hair"; owner, 1 Nov 2026)."""
    return [p["substance"]] if p.get("substance") else list(p.get("substances") or [])


def window_kind(p):
    """"scalp" for a cosmetic option on the hair goal (its window lists scalp products only), "cosmetic" for another
    cosmetic option, else "research"."""
    return ("scalp" if id(p) in SCALP_OPTIONS else "cosmetic") if is_cosmetic(p) else "research"


def window_key(p):
    kind = window_kind(p)
    return {"scalp": "scalp-", "cosmetic": "cosmetics-"}.get(kind, "sellers-") + "-".join(s for s in subs_of(p) if seller_rows(s, kind))


def window_who(p):
    """Who sells in a window, from its listings' sellers (owner UX audit A18, 3 Nov 2026: NAD+ listings come from clinics, so
    the window may not say "Research-use sellers"): cosmetic listings "Cosmetic shops"; all research-use shops "Research-use
    sellers"; all clinics or pharmacies "Clinics and pharmacies"; a mix "Sellers"."""
    kind = window_kind(p)
    if kind in COSMETIC_KINDS:
        return "Cosmetic shops"
    kinds = {(SELLERS.get(r["seller_slug"]) or PROFILES.get(r["seller_slug"]) or {}).get("seller_kind") or ""
             for s in subs_of(p) for r in seller_rows(s, kind)}
    if kinds and all(k == "S1_RUO" for k in kinds):
        return "Research-use sellers"
    if kinds and all(any(w in k for w in ("CLINIC", "TELEHEALTH", "PHARMACY")) for k in kinds):
        return "Clinics and pharmacies"
    return "Sellers" if kinds - {""} else "Research-use sellers"


def seller_window(p):
    """One seller window for an option row (a dialog; a plain section with JavaScript off). One substance: its table
    under the substance name. Several: the option's name as the heading and one table per substance under the
    substance name as a sub-heading. No Visit, no link to a seller."""
    kind = window_kind(p)
    subs = [s for s in subs_of(p) if seller_rows(s, kind)]
    key = window_key(p)
    parts, src, newest, scored = [], [], "", ""
    for s in subs:
        table, lines, seen, sc = seller_table(s, kind)
        parts.append((f'<h3 class="dlg-sub">{substance_name(s)}</h3>' if len(subs) > 1 else "") + table)
        src += lines
        newest, scored = max(newest, seen), max(scored, sc)
    title = substance_name(subs[0]) if p.get("substance") else p["name"]
    checked = f" Prices checked {nice_date(newest)}." if newest else ""
    return f"""<dialog class="sellers-dlg" id="{key}" aria-labelledby="{key}-h"><div class="dlg-in">
  <div class="dlg-hd"><h2 id="{key}-h">{title}</h2><form method="dialog"><button class="btn btn-line btn-sm" type="submit">Close</button></form></div>
  <p class="dlg-lede">{window_who(p)}, with our checks.{checked}</p>
  {"".join(parts)}
  {"" if kind in COSMETIC_KINDS else '<p class="dlg-foot">Price per mg is price divided by the stated amount; blends have no per-mg price.</p>'}
  {f'<p class="dlg-foot dlg-score">Checks are facts we hold about the seller, not a safety or quality grade. Checked {nice_date(scored)}.</p>' if scored else ""}
  <ol class="dlg-src">{"".join(src)}</ol>
</div></dialog>"""


def approved_row(p):
    """An FDA-approved option (hand status or database status). Its row gets no seller window: we do not send people
    from an approved medicine to research-use sellers (owner, 31 Oct 2026)."""
    s = db_status(p["substance"]) if p.get("substance") else None
    return p["status"].startswith("FDA approved") or bool(s and s["label"] == "FDA approved")


def has_window(p):
    return not approved_row(p) and any(seller_rows(s, window_kind(p)) for s in subs_of(p))


def how_line(p):
    """The option's "how you get it" line, true to its window: a research-use row whose window lists shops but whose
    line names none (sermorelin: "Prescription through clinics.") says where the window's listings come from, and
    whether any clinic plan in our data carries the substance (owner UX audit, 3 Nov 2026)."""
    if has_window(p) and window_kind(p) == "research" and not re.search(r"shop|do not link", p["how"], re.I):
        clinics = any(on_sub(r, subs_of(p)) for r in PLANS)
        return "Research-use shops, with our checks." + (" Online clinics also prescribe it." if clinics else "")
    # a link to a substance page this build does not have (no status in the data) keeps its words without the link (block 21)
    return re.sub(r'<a href="/peptides/([a-z0-9-]+)/">(.*?)</a>',
                  lambda m: m.group(0) if m.group(1) in PEPTIDE_SLUGS else m.group(2), p["how"])


# A row whose data has no listing says so where the button would be, by its kind (owner, 4 Nov 2026), never an empty space.
NO_LISTING_TEXTS = {"otc": "Any pharmacy, no prescription", "rx": "On prescription; no clinic prices yet",
                    "cosmetic": "Sold in creams and serums; no prices checked", "research": "No listings yet",
                    "scalp": "No scalp product listed yet"}


def no_listing_text(p):
    # the hair goal's scalp row never opens face or body creams (owner answer 2 b to block 34, 12 Nov 2026)
    if id(p) in SCALP_OPTIONS:
        return NO_LISTING_TEXTS["scalp"]
    if is_cosmetic(p):
        return NO_LISTING_TEXTS["cosmetic"]
    if needs_rx(p) is False:
        return NO_LISTING_TEXTS["otc"]
    return NO_LISTING_TEXTS["rx"] if approved_row(p) or p.get("plan_kind") == "compounded" else NO_LISTING_TEXTS["research"]


# The substance page's line for a cosmetic with no listing (unchanged by the option rows' rule).
COSMETIC_LATER = "Sold as a cosmetic; no prices checked."


# One window per distinct set of substances (two rows for the same substance share it).
# Home loads them on demand from /windows/<key>.json (sellers_button, lazy); goal pages keep their own inline.
SELLER_WINDOWS = {window_key(p): seller_window(p) for g in ALL_GOALS for p in g["peptides"] if has_window(p)}


# The plans that may stand under an FDA-approved card (owner task 21, 8 Nov 2026: "only plans of the brand medicine").
BRAND_KINDS = ("branded", "oral_branded", "generic")


def option_plans(g, p):
    """The rows of an option's clinic window (pages.md, Clinic window; owner decision 4 Nov 2026): every priced plan of the
    option's substance at any clinic that is the brand medicine or its generic (BRAND_KINDS), leaving out a brand approved for another use on this goal
    (Ozempic on weight loss); the compounded row, the compounded plans of the goal's approved substances. A compounded plan
    never stands under an FDA-approved card (owner task 21, 8 Nov 2026: HealthRX's compounded PT-141 sold as "Vyleesi from
    $170" on /libido/), and neither does a plan of unknown kind ("other": RxSpan MD's PT-141 injection as Vyleesi, 8 Nov
    2026). A research-use or cosmetic row has none: its window lists shops, and a window never mixes the two."""
    priced = [r for r in PLANS if r.get("price_monthly") is not None]
    if p.get("plan_kind") == "compounded":
        subs = compounded_subs(g, p)
        # a compounded row that names its form takes only plans that state that form (block 15: tablets, not every copy)
        return [r for r in priced if on_goal(g, r, subs) and r.get("product_kind") == "compounded"
                and (not p.get("plan_form") or form_fits(p, r, strict=True))]
    if not (p.get("substance") and approved_row(p)):
        return []
    # other_use_ok: a row about the other use itself (block 15: "Ozempic or Rybelsus tablets", approved for diabetes)
    return [r for r in priced if r.get("product_kind") in BRAND_KINDS and row_fits(p, r) and on_goal(g, r, plan_subs(r))
            and (p.get("other_use_ok") or not other_use(g, r))
            and plan_fits(p, r) and form_fits(p, r, strict=False)]


def row_plan(g, p):
    """The plan behind an option row's "Online clinics from" line, the same plan its button names (queue block 34, audit of
    11 Nov 2026: /libido/ Testosterone said "from $60/mo (Hone Health)" while its button said "Buy from $115/mo"; Bremelanotide
    said "from $199/mo (RxSpan MD)" next to "no clinic prices yet"): _row_plan's plan when the row's window holds it, else the
    window's cheapest; None when the window is empty, so a row never names a price its button does not open."""
    rp = _row_plan(g, p)
    rows = option_plans(g, p) if rp else []
    if not rows:
        return None
    return rp if any(r is rp for r in rows) else min(rows, key=lambda r: (float(r["price_monthly"]), r["seller_name"]))


# The plans row_plan names that _row_plan did not get a source for (the window's cheapest): numbered after the others.
for _g in ALL_GOALS + SUBPAGES:
    for _p in _g["peptides"]:
        _r = row_plan(_g, _p)
        if _r and _r is not GOAL_PLANS.get(_g["slug"]) and plan_key(_r) not in EXTRA_PLANS:
            EXTRA_PLANS[plan_key(_r)] = _r
            EXTRA_REF[plan_key(_r)] = max(list(EXTRA_REF.values()) + list(PLAN_REF.values()) + [_n1]) + 1
            SOURCES_HOME += (f'<li id="src-plan-{plan_key(_r)}">{seller_base(_r["seller_name"])}, {_r["plan_name"]}, {nice_date(_r["last_seen"])}: '
                             f'<a href="{_r["pricing_url"]}" rel="nofollow">{_r["pricing_url"]}</a></li>')


def clinic_key(g, p):
    # `key`: a row's own window name when two rows share a substance (block 15: the Wegovy pill and Ozempic rows)
    return f'clinics-{g["slug"]}-{p.get("key") or ("compounded" if p.get("plan_kind") == "compounded" else p["substance"])}'


def clinic_open(g, p, rp=None, low=None):
    """The option's button (pages.md, Clinic window): "Buy from $X/mo · N clinics", opening the window from /windows/<key>.json,
    N the clinics in the window, $X the row's own plan (a row's price is its brand plan; a compounded plan's price never stands
    on an FDA-approved row), `low` for a card that names another plan. Without JavaScript it opens the goal page's clinic table,
    or the plan's clinic page on a goal without one. "" for an option with no clinic plan."""
    rows = option_plans(g, p)
    if not rows:
        return ""
    # the row's plan only when its window holds it (9 Nov 2026: Peter MD's TRT plan of unknown kind on /libido/ is the row's
    # cheapest, but the window lists only brand and generic plans, so the button names the window's cheapest)
    plan = low or (rp if any(r is rp for r in rows) else None) or min(rows, key=lambda r: (float(r["price_monthly"]), r["seller_name"]))
    otc = needs_rx(p) is False
    noun = "seller" if otc else "clinic"
    n = len({r["seller_slug"] for r in rows})
    key = clinic_key(g, p)
    href = f'{g.get("path") or "/" + g["slug"] + "/"}#clinics' if (g.get("clinic_plans") or g.get("clinic_table")) and g.get("page") else f'/sellers/{plan["seller_slug"]}/'
    small = '<span class="paid">Pharmacy, no prescription</span>' if otc else ""
    return (f'<span class="pick-act"><a class="btn btn-wait btn-sm btn-cta sellers-open" href="{href}" data-dlg="{key}" data-src="/windows/{key}.json"{ev("prices_window_open", substance="compounded" if p.get("plan_kind") == "compounded" else p.get("substance"), window_kind="clinic", rows=len(rows))}>'
            f'Buy from {usd(plan["price_monthly"])}/mo · {plural(n, noun)}</a>{small}</span>')


def clinic_window(g, p):
    """One option's clinic window (pages.md, Clinic window): the shop window's part with every clinic that has a plan for the
    option, brand plans first, then compounded, each cheapest first. The clinic's name opens our page on it; its one action is
    btn-wait "See plans" until the data carries its paid link (clinic_row_act), and only then btn-action "Visit <Name>"."""
    # what is not compounded first (brand, generic and other), so the first row is the button's price; each cheapest first
    rows = sorted(option_plans(g, p), key=lambda r: (paid_rank(r["seller_slug"]), r.get("product_kind") == "compounded", clinic_order(r)))
    key, named, trs = clinic_key(g, p), set(), []
    otc = needs_rx(p) is False
    first_h = first_price_head(rows)
    care_col = any(r.get("membership_fee_monthly") is not None for r in rows)  # no column when no fee is known (owner, 20 Nov 2026)
    for r in rows:
        fee = r.get("membership_fee_monthly")
        prof = PROFILES.get(r["seller_slug"], {})
        base = seller_base(r["seller_name"])
        checks = f'{rating_chip(prof)}{score_of(prof) or 0} of {out_of(prof)}' if prof else "not checked"
        trs.append(f'<tr{state_attrs(r["seller_slug"])}><td><span class="cell-pic">{parts.tile(r["seller_slug"], base, 28, seller=prof)}{clinic_link(r["seller_slug"], base)}</span>{not_in_line(r["seller_slug"])}</td>'
                   f'<td data-l="Plan"><span class="cell-pic">{parts.plan_picture(r)}<span>{explain_brand(r["plan_name"], named)}</span></span></td>'
                   f'<td data-l="What it is">{plan_chip(g, r)}</td>'
                   f'<td data-l="Form">{plan_form_word(r)}</td>'
                   f'{first_cell(r, first_h)}<td data-l="Per month"><span class="num">{usd(r["price_monthly"])}</span>{plan_letter(r)}{seller_closed_chip(r["seller_slug"])}</td>'
                   + (f'<td data-l="Care fee">{"" if fee is None else "none" if float(fee) == 0 else usd(fee) + "/mo, included"}</td>' if care_col else "") +
                   f'<td data-l="Checks">{checks}</td>'
                   f'<td class="act">{clinic_row_act(r, "window")}</td></tr>')
    newest = max(r["last_seen"] for r in rows)
    who = "Sellers" if otc else "Clinics"
    return f"""<dialog class="sellers-dlg clinic-dlg" id="{key}" aria-labelledby="{key}-h"><div class="dlg-in" data-state-root>
  <div class="dlg-hd"><h2 id="{key}-h">{p["name"]}</h2><form method="dialog"><button class="btn btn-line btn-sm" type="submit">Close</button></form></div>
  <p class="dlg-lede">{who} with plans, prices checked {nice_date(newest)}.</p>
  {state_filter(who.lower())}{STATE_N}
  <div class="tbl-wrap"><table class="tbl tbl-cards tbl-compact tbl-window"><thead><tr><th scope="col">{who[:-1]}</th><th scope="col">Plan</th><th scope="col">What it is</th><th scope="col">Form</th>{f'<th scope="col">{first_h}</th>' if first_h else ""}<th scope="col">{"Then monthly" if first_h else "Per month"}</th>{'<th scope="col">Care fee</th>' if care_col else ""}<th scope="col">Checks</th><th scope="col"><span class="vh">Our page</span></th></tr></thead><tbody>{"".join(trs)}</tbody></table></div>
  <p class="dlg-foot">Prices are the clinics' published monthly prices on {nice_date(newest)}. A clinic with an FDA warning letter is still listed; the letter is public record.</p>
</div></dialog>"""


def option_picture(p, rp):
    """A row's drawing (pages.md, Pictures and the clinic window): the compounded row, a cosmetic and a research-use row their
    own; an approved option, the form its own lines name (a row says what it is), else the form of the row's plan."""
    if p.get("plan_kind") == "compounded":
        return parts.thumb("vial-compounded")
    if is_cosmetic(p):
        return parts.thumb("serum-dropper")
    if not approved_row(p):
        return parts.thumb("vial-research")
    if p.get("drawing"):  # the form its own lines do not name (data/site.json, with its source)
        return parts.thumb(p["drawing"])
    key = parts.form_drawing(" ".join((p["name"], p.get("plain", ""), p.get("how", ""))))
    return parts.thumb(key) if key else parts.plan_picture(rp) if rp else parts.thumb("")


def sellers_button(p, lazy=False, label=None, kind="btn-line"):
    """"Prices at N shops" on a research-use option row with listings, N the distinct sellers across its substances;
    a link to the window without JS. FDA-approved rows never get it. lazy (Home): the window is not in the page; the
    script loads it from /windows/<key>.json on the first click, and without JS the button opens the substance page's
    shop table (owner UX audit, 3 Nov 2026: every window inline made Home about 148 KB)."""
    if not has_window(p):
        return ""
    n = len({r["seller_slug"] for s in subs_of(p) for r in seller_rows(s, window_kind(p))})
    key = window_key(p)
    kind_w = window_kind(p)
    subs = [s for s in subs_of(p) if seller_rows(s, kind_w)]
    opens = ev("prices_window_open", substance=subs[0], window_kind=kind_w, rows=sum(len(seller_rows(s, kind_w)) for s in subs))
    label = label or f'Prices at {n} shop{"s" if n != 1 else ""}'
    if lazy:
        first = next(s for s in subs_of(p) if seller_rows(s, window_kind(p)))
        href = f"/peptides/{first}/#sold" if first in PEPTIDE_SLUGS else "/sellers/"
        return f'<a class="btn {kind} btn-sm btn-cta sellers-open" href="{href}" data-dlg="{key}" data-src="/windows/{key}.json"{opens}>{label}</a>'
    return f'<a class="btn {kind} btn-sm btn-cta sellers-open" href="#{key}" data-dlg="{key}"{opens}>{label}</a>'


def opt_price(p, slug):
    """The price on an option row, only where its price has a source in data/site.json (the goal's price source for the
    option marked price, or the option's own price_source with price_from_usd), with its footnote. Returns html or ""."""
    if p.get("price") in PRICE_REF:
        g = next(x for x in LIVE_GOALS if x["slug"] == p["price"])
        usd, n, href = g["price_from_usd"], PRICE_REF[p["price"]], f"#src-price-{slug}"
    elif p.get("price_source") and p.get("price_from_usd") is not None and id(p) in OPT_REF:
        usd, n, href = p["price_from_usd"], OPT_REF[id(p)][0], f"#src-{OPT_REF[id(p)][1]}"
    else:
        return ""
    # the source and its check date are in the numbered list under the page; the footnote links there (owner, 31 Oct 2026)
    return f'<span class="price-pad">from ${usd}/mo</span><sup><a class="ref" href="{href}" aria-label="Source {n}">{n}</a></sup>'


def price_sentence(p, pad):
    """The option's price as a sentence for its "how" line, with the footnote of its source: the price sentence of
    `status_plain` when the copy has one ("From $10/mo (generic, pharmacy coupon)."), else "From $X/mo."."""
    if not pad:
        return ""
    sup = re.search(r"<sup>.*</sup>", pad).group(0)
    said = " ".join(x for x in p["status_plain"].replace(". ", ".\n").split("\n") if "$" in x).strip()
    if not said:
        said = re.search(r"from \$[\d.,]+/mo", pad).group(0).capitalize() + "."
    return f" {said}{sup}"


RX_LINE = {True: " Needs a prescription.", False: " No prescription needed.", None: ""}


def cosmetic_word(p):
    """"serum" when every listing in a cosmetic window is a serum, else "product" (owner task 3 Nov 2026, the 390px walkthrough:
    "Compare 8 serums" opened creams and lotions)."""
    rows = [r for s in subs_of(p) for r in seller_rows(s, window_kind(p))]
    return "serum" if rows and all("serum" in clean(r.get("product_name") or "").lower() for r in rows) else "product"


def window_low(p):
    """(lowest price, shops) in an option's window: the lowest price per mg inside the /compare/ band for research-use
    listings, the lowest price for cosmetic ones; (None, n) without a price."""
    kind = window_kind(p)
    rows = [r for s in subs_of(p) for r in seller_rows(s, kind)]
    n = len({r["seller_slug"] for r in rows})
    if kind in COSMETIC_KINDS:
        vals = [r["price_usd"] for r in rows if r.get("price_usd") is not None]
    else:
        vals = vial_ppm(r for s in subs_of(p) for r in PRODUCTS if r["substance_slug"] == s and r["seller_slug"] not in CLINIC_PROFILES)
    return (min(vals) if vals else None), n


def off_goal(p):
    """An option whose approval is for another use than the page's goal (queue block 34, audit of 11 Nov 2026): its own lines say
    "not for" (the Ozempic tablets on /weight-loss/pills/, tesamorelin on /muscle/), or the data marks it `off_goal` (testosterone
    on /libido/ and /muscle/: approved only for low testosterone from a medical condition). A top card never names it."""
    said = " ".join(p.get(k) or "" for k in ("line_one", "plain", "status_plain"))
    return bool(p.get("off_goal") or re.search(r"\bnot for\b", said, re.I))


def goal_low(g):
    """The goal's one "from" price (queue block 34): the lowest price its page shows, in the page's own unit, for the header
    menu, the Home goal card and the goal page. Clinic plans first (its clinic table and every option row's window: "from $25/mo",
    the lowest clinic price; owner's assistant, 11 Nov 2026: one rule, said in the label), else its cosmetic window ("from $24.95
    a product"), else its research-use windows ("from $1.28/mg"). A dict (price, kind, plan) or None when the page shows none."""
    subs = (g.get("clinic_table") or {}).get("substances") or []
    table = clinic_plans(g) or [r for r in PLANS if on_goal(g, r, subs) and r.get("price_monthly") is not None]
    shown = table + [r for p in g["peptides"] for r in option_plans(g, p)]
    if shown:
        r = min(shown, key=lambda r: (float(r["price_monthly"]), r["seller_name"], r["plan_name"]))
        return {"price": f'{usd(r["price_monthly"])}/mo', "kind": "clinic", "plan": r}
    for kinds, fmt in ((COSMETIC_KINDS, lambda v, p: f'{money(v)} a {"bottle" if cosmetic_word(p) == "serum" else "product"}'),
                       (("research",), lambda v, p: f"{per_mg(v)}/mg")):
        lows = [(window_low(p)[0], p) for p in g["peptides"] if has_window(p) and window_kind(p) in kinds]
        lows = [x for x in lows if x[0] is not None]
        if lows:
            v, p = min(lows, key=lambda x: x[0])
            return {"price": fmt(v, p), "kind": "cosmetic" if kinds == COSMETIC_KINDS else "research", "plan": None}
    return None


def legal_low(g):
    """The goal's lowest legal price (queue block 55, point 2): goal_low unless it is a research-use price, which is not a
    legal option for use in people. The Home goal list and the header menu show it as "from $X/mo"; a goal with none shows none."""
    low = goal_low(g)
    return low if low and low["kind"] != "research" else None


def plan_clinics(g, p, rp):
    """How many clinics have a plan like the row's: the same substances, compounded or not as the row's plan."""
    comp = rp.get("product_kind") == "compounded"
    subs = compounded_subs(g, p) if p.get("plan_kind") == "compounded" else {rp["substance_slug"]}
    return len({r["seller_slug"] for r in PLANS if on_goal(g, r, subs) and r.get("price_monthly") is not None
                and (r.get("product_kind") == "compounded") == comp})


def opt_line(g, p, rp, tag="p"):
    """The opened row's first line: the option's `plain` sentence, with the footnote of the row's plan. It never repeats the price:
    the button carries it (opt_action), and a row with no button has it in its CTA text."""
    sup = ""
    if rp:
        sid, n = plan_ref(g, rp)
        sup = f'<sup><a class="ref" href="#{sid}" aria-label="Source {n}">{n}</a></sup>'
    text = p.get("plain", "")
    return f'<{tag} class="opt-plain">{text}{sup}</{tag}>' if text else ""


def no_listing_cta(p, pad):
    """A row with no button: its text, with the row's price and footnote when it has one, so no row loses it (option rows v4)."""
    text = no_listing_text(p)
    if not pad:
        return text
    price = re.search(r"from (\$[\d.,]+/mo)", pad).group(1)
    sup = re.search(r"<sup>.*</sup>", pad).group(0)
    return f"From {price} at any pharmacy, no prescription{sup}" if needs_rx(p) is False else f"From {price}. {text}{sup}"


def opt_action(g, p, rp, lazy, pad=""):
    """The row's one button, one width on every row (pages.md, Home, Option rows): a row with clinic plans, "Buy from $X/mo · N
    clinics", opening the clinic window (clinic_open); a research-use row, "Prices at N shops" ("Our checks, no shop links"); a
    cosmetic row, "Compare N products" (its window); a row with no listing, its text by kind (no_listing_text)."""
    btn = clinic_open(g, p, rp)
    if btn:
        return btn
    if has_window(p) and window_kind(p) in COSMETIC_KINDS:
        low, n = window_low(p)
        label = f"From {money(low)} · {plural(n, cosmetic_word(p))}" if low is not None else f"Compare {plural(n, cosmetic_word(p))}"
        return f'<span class="pick-act">{sellers_button(p, lazy, label, "btn-wait")}</span>'
    if has_window(p):
        low, n = window_low(p)
        label = f'From {per_mg(low)}/mg · {plural(n, "shop")}' if low is not None else None
        return f'<span class="pick-act">{sellers_button(p, lazy, label, "btn-wait")}<span class="paid">Our checks, no shop links</span></span>'
    return f'<span class="pick-act"><span class="paid no-link">{no_listing_cta(p, pad)}</span></span>'


# "We do not link to them" and its variants (pages.md, Home): said once on Home, in the label legend.
NO_LINK_SAID = re.compile(r"\s*[Ww]e (?:do not|don't|never) link(?: to (?:them|shops|these shops|it))?\.?")


def unsaid(t):
    """A line with its "we do not link" sentence taken out ("Research-use shops; we do not link to them." ->
    "Research-use shops."); a line that said nothing else reads "Research-use shops."."""
    out = NO_LINK_SAID.sub("", t).strip().rstrip(";,") 
    return (out + ("" if out.endswith(".") else ".")) if out else "Research-use shops."


def opt_facts(g, p):
    """The facts the goal page's old "Every option, side by side" table showed that the row does not (owner task 3 Nov
    2026): from the goal's hand-checked `options` entry for this row, its evidence chip, and whether it needs a prescription."""
    first = p["name"].split()[0].lower()
    o = next((o for o in g.get("options") or [] if first in o["name"].lower()), None)
    if not o:
        return ""
    rx = {True: "Needs a prescription", False: "No prescription needed", None: ""}[needs_rx(p)]
    return (f'<p class="opt-facts">Evidence in people: <span class="chip chip-{o["evidence_chip"]}">{o["evidence"]}</span>'
            f'{" · " + rx if rx else ""}</p>')


# Options that are not peptides (owner, queue block 35, 20 Nov 2026: finasteride, minoxidil, TRT, tretinoin, tadalafil,
# sildenafil, NAD+, estradiol, enclomiphene, CBT-I and the like): the database's is_peptide flag first (NOT_PEPTIDES_DB),
# then the owner's list by option name until w2 sets the flag for these rows (to-w2.md, 20 Nov 2026).
NOT_PEPTIDE_WORDS = ("finasteride", "minoxidil", "testosterone", "tretinoin", "tadalafil", "sildenafil", "nad+", "estradiol",
                     "enclomiphene", "cbt-i", "fezolinetant", "naltrexone", "orlistat", "flibanserin", "orforglipron",
                     "compounded hormones")
PEPTIDE_WORDS = ("pt-141", "peptide", "hcg", "gonadorelin")  # a row that also names a peptide keeps no label


def is_not_peptide(p):
    n = p["name"].lower()
    if any(w in n for w in PEPTIDE_WORDS):
        return False
    return bool(p.get("substance") and p["substance"] in NOT_PEPTIDES_DB) or any(w in n for w in NOT_PEPTIDE_WORDS)


def np_chip(p):
    """The "Not a peptide" chip (group.md; home.md 1 Nov 2026, chip-neutral) after an option's status chip."""
    return NOT_PEPTIDE if is_not_peptide(p) else ""


def grouped_rows(g, rows):
    """The option list in two groups (nov20.md, Parts, b2; owner, queue block 36): "Peptides" first, then "Proven
    alternative (not a peptide)". The order inside a group stays as order_options set it; a group with no rows has no
    heading."""
    pep = [r for p, r in zip(g["peptides"], rows) if not is_not_peptide(p)]
    alt = [r for p, r in zip(g["peptides"], rows) if is_not_peptide(p)]
    return ((opt_group("Peptides") + "".join(pep) if pep else "") +
            (opt_group("Proven alternative (not a peptide)") + "".join(alt) if alt else ""))


def opt_head(p):
    """The collapsed row (pages/parts.md, Option rows): "<name> · <what it does>", then the status chip with the prescription fact."""
    # the dot and the subtitle in their own spans: Home sets the subtitle on its own line (home.md, Look v3), goal pages keep the dot
    return (f'<span class="opt-one"><span class="name">{p["name"]}</span><span class="opt-dot"> · </span><span class="opt-sub">{p["line_one"]}</span></span>'
            f'<span class="opt-two">{status_chip(p)}{np_chip(p)}<span class="opt-rx">{p["rx_word"]}</span></span>')


# The legal option for a substance a research-use shop sells (spec 0040, site.legal_alternatives; queue block 56, point 2):
# one row per substance, a clinic plan (the data's pick: paid link first, then the substance alone, then the lowest
# monthly price) or, with no plan, the FDA approved drug. No row: NO_LEGAL_OPTION.
LEGAL_ALTERNATIVES = {r["substance_slug"]: r for r in DATA.get("legal_alternatives") or [] if r.get("substance_slug")}
NO_LEGAL_OPTION = "No legal option for use in people yet"


def goal_legal_plan(g):
    """The goal's legal option for a research-use row with no row in site.legal_alternatives (queue block 58; owner's
    answer to data task 64, Q2 A, 20 Nov 2026): of the clinic plans the goal page shows (goal_low's plans, priced per
    month, at an online clinic), a clinic with a paid link first (windows.md), then the lowest monthly price. None: no plan."""
    if not g:
        return None
    subs = (g.get("clinic_table") or {}).get("substances") or []
    table = clinic_plans(g) or [r for r in PLANS if on_goal(g, r, subs) and r.get("price_monthly") is not None]
    shown = [r for r in table + [r for p in g["peptides"] for r in option_plans(g, p)]
             if r.get("price_monthly") is not None and r.get("seller_slug") in CLINIC_PROFILES]
    return min(shown, key=lambda r: (not has_paid(r["seller_slug"]), float(r["price_monthly"]), r["seller_name"], r["plan_name"])) if shown else None


def goal_legal_text(g, placement="option row", button=True):
    """ "Legal option for <goal>: <plan> from $X/mo at <Seller>" with "Visit <Seller>" and "Paid link" when the clinic has
    one (queue block 58): the goal's plan (goal_legal_plan), not one for the substance; "" when the goal has none."""
    gp = goal_legal_plan(g)
    if not gp:
        return ""
    btn = clinic_button(gp["seller_slug"], "", placement=placement) if button and has_paid(gp["seller_slug"]) else ""
    return (f'Legal option for {escape(g["name"].lower())}: {escape(clean(gp["plan_name"]))} from <span class="num">{usd(gp["price_monthly"])}/mo</span> '
            f'at {clinic_link(gp["seller_slug"], seller_base(gp["seller_name"]), True)}{btn}')


def legal_plan(r):
    """The plan row (site.plans) a site.legal_alternatives row names, for its current price: the data copies lowest_monthly
    into legal_alternatives and that copy can lag (block 59 fix, 23 Nov 2026: Hone Health liraglutide $185 there, $160 on
    the plan). None: no such plan."""
    return next((x for x in PLANS if x.get("seller_slug") == r.get("seller_slug") and x.get("plan_slug") == r.get("plan_slug")), None)


def legal_price(r):
    """A legal option's monthly price, from its plan row when there is one (the block 54 "from" rule: the cheapest monthly
    rate, membership included), else the legal_alternatives copy; and the note "on a 12-month plan; $199/mo on the shortest
    plan" when that rate needs a longer plan (block 59 fix, 23 Nov 2026: HealthRX BPC-157 $129 is its 12-month rate)."""
    pl = legal_plan(r)
    if not pl or pl.get("price_monthly") is None:
        return r.get("lowest_monthly"), ""
    note = ""
    if pl.get("price_standard") is not None and pl.get("lowest_commitment_months"):
        note = (f' on a {int(pl["lowest_commitment_months"])}\u2011month plan; <span class="num">{usd(pl["price_standard"])}/mo</span>'
                f' on the shortest plan,')
    return pl["price_monthly"], note


def legal_alt_text(rs, label="Legal option", button=True):
    """One legal option line from site.legal_alternatives rows that share one option (legal_option_line): a clinic plan
    "<label>: <option> from $X/mo at <Seller>" with "Visit <Seller>" and "Paid link" when the clinic has one (button), a
    plan priced per order "<label>: <option> at <Seller>, priced per order", an approved drug "<label>: <brand>
    (<substance>), FDA approved, on prescription"."""
    r = rs[0]
    names = [clean(x.get("option_name") or "") for x in rs]
    name = escape(names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1])
    if r.get("option_kind") == "fda_approved_drug":
        return f'{label}: {name} ({escape(r.get("substance_name") or sub_label(r["substance_slug"]))}), FDA approved, on prescription'
    who = clinic_link(r["seller_slug"], seller_base(r.get("seller_name") or ""), True) if r.get("seller_slug") else ""
    price, note = legal_price(r)
    if price is None:
        return f"{label}: {name} at {who}, priced per order"
    btn = (clinic_button(r["seller_slug"], "", placement="option row")
           if button and r.get("has_paid_link") and has_paid(r["seller_slug"]) else "")
    return f'{label}: {name} from <span class="num">{usd(price)}/mo</span>{note} at {who}{btn}'


def legal_option_line(p, g=None):
    """The research-use row's legal option lines (queue block 56, point 2), one per option, the row's substances that share
    one clinic and price on one line ("BPC-157 and TB-500 from $129/mo at HealthRX", one Visit): "Legal option: <option>
    from $X/mo at <Seller>" with "Visit <Seller>" and "Paid link" when the clinic has one; a plan priced per order
    "Legal option: <option> at <Seller>, priced per order"; an approved drug "Legal option: <brand> (<substance>), FDA
    approved, on prescription", no button; none: "No legal option for use in people yet". One block under the row."""
    subs = [p["substance"]] if p.get("substance") else list(p.get("substances") or [])
    groups = {}
    for s in subs:
        r = LEGAL_ALTERNATIVES.get(s)
        if not r:
            continue
        if r.get("option_kind") == "fda_approved_drug":
            key = ("drug", r.get("option_name"), s)
        else:
            key = ("plan", r.get("seller_slug"), legal_price(r))
        groups.setdefault(key, []).append(r)
    lines = [legal_alt_text(rs) for rs in groups.values()]
    gl = goal_legal_text(g) if not lines else ""
    if gl:
        lines = [gl]
    if not lines:
        lines = [NO_LEGAL_OPTION]
    def one(x):  # the sentence in one span, its button beside it (the line is a two-column grid, site.css)
        t, sep, act = x.partition('<span class="pick-act">')
        return f'<p class="small opt-legal"><span class="opt-legal-t">{t}</span>{sep}{act}</p>'
    return '<div class="opt-legal-list">' + "".join(one(x) for x in lines[:3]) + "</div>"


def research_row(p):
    """A research-use option row: its button opens a window of research-use shops."""
    return has_window(p) and window_kind(p) not in COSMETIC_KINDS


def option_rows(g, lazy=False):
    """One goal's step 2 option rows (pages.md, Home, Option rows; also the goal pages): collapsed, the name and chips,
    the `plain` sentence and the price in bold, and one button (opt_action); opened, the does, status and how lines with
    their footnotes. lazy (Home): the windows load on demand, and the rows say "we do not link" nowhere (the label legend
    says it once)."""
    slug = g["slug"]
    rows = []
    for p in g["peptides"]:
        pad = opt_price(p, slug)
        rp = row_plan(g, p)
        cost = price_sentence(p, pad) + (" " + plan_line(g, "plan-in", rp).replace(")<sup>", ").<sup>", 1) if rp else "")
        how, status = how_line(p), plain_status(p, drop_price=bool(pad))
        if lazy:
            how, status = unsaid(how), (unsaid(status) if NO_LINK_SAID.search(status) else status)
        # one status chip next to the name; no seller fact on the row (pages/parts.md, Option rows, 5 Nov 2026)
        head = opt_head(p) if not lazy else tip_chips(opt_head(p)).replace('<span class="name">', '<span class="name tip-o">', 1)
        # goal pages (goal.md, Goal page v2): the open row's three lines in labelled columns; Home keeps its lines as they are
        # Home too since block 14 (parts.md, Option rows, the open control)
        c0, c1, c2, c3 = ('<div class="opt-cols"><div><span class="opt-lab">What it does</span>',
                          '</div><div><span class="opt-lab">FDA status</span>',
                          '</div><div><span class="opt-lab">How to get it</span>', "</div></div>")
        rows.append(f'<li class="opt"><details class="opt-more"><summary class="opt-sum">{option_picture(p, rp)}<span class="opt-m" aria-hidden="true"></span>{head}</summary>'
                    f'<div class="opt-body">{opt_line(g, p, rp, "p")}{c0}<p class="opt-does">{p["does"]}{refs(p, slug, price=not pad)}</p>'
                    f'{c1}<p class="opt-status">{status}</p>{c2}<p class="opt-how">{how}{cost}</p>{c3}{"" if lazy else opt_facts(g, p)}</div></details>{opt_action(g, p, rp, lazy, pad)}{legal_option_line(p, g) if not lazy and research_row(p) else ""}</li>')
    return rows


def approved_instead(g):
    """Under a goal's options when none of them has a clinic or a cosmetic button (pages.md, Home, Option rows): one line
    to the goal's guide (`approved_instead_guide`), never an invented clinic row."""
    gd = next((x for x in guides.GUIDES if x["slug"] == g.get("approved_instead_guide")), None)
    linkable = any(row_plan(g, p) and p.get("substance") or (has_window(p) and window_kind(p) in COSMETIC_KINDS) for p in g["peptides"])
    return f'<p class="opt-instead">What is approved instead: <a href="/learn/{gd["slug"]}/">{gd["title"]}</a></p>' if gd and not linkable else ""


def has_paid(slug):
    """A seller with a paid link (site.paid_links, `paid_url` on its profile)."""
    return bool((PROFILES.get(slug) or {}).get("paid_url"))


def seller_score(slug):
    sc = (PROFILES.get(slug) or SELLERS.get(slug) or {}).get("score")
    return sc if sc is not None else -1


def paid_rank(slug):
    """The order of every list of sellers or clinics (owner, queue block 33, 11 Nov 2026): sellers with a paid link
    first, then those without; in each, the five-check score high to low. The list's own order breaks a tie."""
    return (not has_paid(slug), -seller_score(slug))


def option_group(g, p):
    """An option row's group (owner, queue block 33): 1 its button reaches a clinic with a paid link; 2 not FDA approved
    (compounded, cosmetic, research-use) without one; 3 every other row (FDA approved, no paid clinic or no price)."""
    paid = [r for r in option_plans(g, p) if has_paid(r["seller_slug"])]
    if paid:
        return 1, -max(seller_score(r["seller_slug"]) for r in paid), min(float(r["price_monthly"]) for r in paid)
    rp = row_plan(g, p)
    price = float(rp["price_monthly"]) if rp and rp.get("price_monthly") is not None else float("inf")
    return (3 if approved_row(p) and p.get("plan_kind") != "compounded" else 2), 0, price


def order_options():
    """Every goal's option rows in the owner's order (queue block 33): group 1, 2, 3; in a group the best score among its
    paid clinics, then the lowest monthly price, then the order in data/site.json. build.py sorts; the data stays as it is."""
    for g in ALL_GOALS + [s for s in SUBPAGES if s.get("peptides")]:
        idx = {id(p): i for i, p in enumerate(g["peptides"])}
        g["peptides"].sort(key=lambda p: (*option_group(g, p), idx[id(p)]))


# before any page is drawn: some pages are built while this module loads
order_options()


GOAL_PANELS = {}  # goal slug -> its step 2 panel, for /windows/goal-<slug>.json


def goal_from(g):
    """ "from $25/mo" on its own line under a goal item's name (queue block 55, point 2: visible at 390 px, where the option
    count hides), from legal_low, never typed."""
    low = legal_low(g)
    return f'<span class="listing">from <span class="num">{low["price"]}</span></span>' if low else ""


def rail():
    """The flow (design book, pages.md, Home): the goal rows, then per goal the option list, where the top pick's row
    carries the Visit button. Every goal's options are in the page; only the first goal's show until another is chosen."""
    chips, compare = [], []
    for i, g in enumerate(CHOOSER_GOALS):
        slug, hide = g["slug"], "" if i == 0 else " hidden"
        chips.append(f'<button type="button" class="goal-item" data-goal="{slug}"{ev("goal_pick", goal=slug)} aria-pressed="{"true" if i == 0 else "false"}" '
                     f'aria-controls="opts-{slug}"><span>{g["label"]}{goal_from(g)}</span><span class="small">{plural(len(g["peptides"]), "option")}</span></button>')
        rows = option_rows(g, lazy=True)
        link = (f'<a class="btn btn-ink" href="/{slug}/">Compare {g["short"].lower()} options</a>' if g.get("page") else
                '<p class="small">Full comparison for this goal is not published yet. The legal status above is current as of ' + CHECKED + '.</p>')
        inner = (f'<p class="goal-for">{g["for"]}</p><p class="goal-intro">{g["intro"]}</p>'
                 f'<ul class="opts">{grouped_rows(g, rows)}</ul>{approved_instead(g)}{link}')
        # Home lists no sources: a footnote opens its line on /sources/, which carries the same ids (owner answer Q3 a, 3 Nov 2026)
        inner = inner.replace('href="#src-', 'href="/sources/#src-')
        # A goal's own sources that /sources/ does not carry (/menopause/'s goal_only rows) open on the goal's page,
        # which keeps the same ids (design/pages/goal.md, Footnotes per page).
        legal_ids = {s["n"] for s in LEGAL["sources"]}
        for s in g.get("sources", []) if g.get("page") else []:
            if s["n"] not in legal_ids:
                inner = inner.replace(f'href="/sources/#src-{s["n"]}"', f'href="/{slug}/#src-{s["n"]}"')
        # Only the first goal's options are in the page; the others load from /windows/goal-<slug>.json when chosen
        # (Home under 60 KB, Home v2, 3 Nov 2026). Without JavaScript only the first goal shows, as before.
        if i:
            GOAL_PANELS[slug] = inner
        src = f' data-src="/windows/goal-{slug}.json"' if i else ""
        compare.append(f'<div class="step-panel" id="opts-{slug}" data-goal="{slug}" data-title="{g["panel_title"]}"'
                       f'{src}{hide}>{"" if i else inner}</div>')
    # The chosen goal's panel title follows the step name in the step 2 heading (ODOBRENO SEO 30 Oct 2026, copy doc
    # section 2); the page carries the first goal's, the goal switch puts in the next one.
    return "".join(chips), "".join(compare), f'<span class="goal-t">: {ALL_GOALS[0]["panel_title"]}</span>'


def renumber_sources():
    """The price, option and plan sources numbered in the order the option rows link them, goal by goal (on /hair/:
    finasteride's price 8 and clinic plan 9, then minoxidil's own source 10; owner UX audit, 3 Nov 2026), so footnotes
    count up down the page. A source no row links keeps its place after them."""
    global SOURCES_HOME
    lis = {m.group(2): m.group(1) for m in re.finditer(r'(<li id="(src-(?:price|opt|plan)-[^"]+)">.*?</li>)', SOURCES_HOME)}
    seen = list(dict.fromkeys(s for g in ALL_GOALS for s in re.findall(r'href="#(src-(?:price|opt|plan)-[^"]+)"', "".join(option_rows(g)))))
    order = [s for s in seen if s in lis] + [s for s in lis if s not in seen]
    num = {s: len(LEGAL["sources"]) + i + 1 for i, s in enumerate(order)}
    PRICE_REF.update({k: num[f"src-price-{k}"] for k in PRICE_REF})
    OPT_REF.update({k: (num[f"src-{a}"], a) for k, (_, a) in OPT_REF.items()})
    PLAN_REF.update({k: num[f"src-plan-{k}"] for k in PLAN_REF})
    EXTRA_REF.update({k: num[f"src-plan-{k}"] for k in EXTRA_REF})
    SOURCES_HOME = SOURCES_HOME.split('<li id="src-price-', 1)[0] + "".join(lis[s] for s in order)



# Peptide pages (pages.md, Peptide; owner task 2 Nov 2026): one page per substance with a status, from the database or
# from its own hand-written "Is it legal today?" row; `no_page` for a medicine that is not a peptide (sildenafil). Defined here because the legal tables link each name to its page.
def hand_legal(slug):
    """The hand-written legal row that carries the substance and a status (not a db_only row), or None."""
    return next((r for r in LEGAL["rows"] if slug in (r.get("substances") or []) and r.get("status") and not r.get("db_only")), None)


PEPTIDE_SLUGS = sorted({r["substance_slug"] for r in LEGAL_DB or [] if db_status(r["substance_slug"])}
                       | {s for r in LEGAL["rows"] for s in r.get("substances") or [] if not db_status(s) and hand_legal(s) and not r.get("no_page")})


def legal_name(slugs, name):
    """A legal table's name cell: a link to the substance's page when the row is one substance with a page."""
    if len(slugs) == 1 and slugs[0] in PEPTIDE_SLUGS:
        return f'<a class="name" href="/peptides/{slugs[0]}/">{name}</a>'
    return f'<span class="name">{name}</span>'


ALL_SUBSTANCES = '<a href="/peptides/">All substances</a>'


def legal_rows(only=None):
    """"Is it legal today?": each hand-written row, or, when the database has a status for its substances, one row per
    substance from the database with its own source link and the date we first saw that status. `only` keeps the rows
    for those substances (a goal page shows the rows for its own options)."""
    keep = lambda slugs: only is None or bool(set(slugs) & only)
    # A substance that is both a drug row and a cosmetic row says which is which (owner UX audit, 3 Nov 2026: two rows
    # both named "GHK-Cu"): the drug row takes its route from the FDA listing ("injection"), the cosmetic row on a page
    # that shows one of its substances names that one "(cream or serum)".
    cosmetic = {x for r in LEGAL["rows"] if r.get("status") == "Cosmetic" and keep(r.get("substances", []))
                for x in r.get("substances", [])}
    route = lambda slug, s: (f' ({"injection" if "inject" in (s.get("listing") or "").lower() else "as a drug"})'
                             if slug in cosmetic else "")

    def hand_name(r):
        mine = [x for x in r.get("substances") or [] if only is not None and x in only]
        if r.get("status") == "Cosmetic" and len(mine) == 1 and len(r["substances"]) > 1:
            return f"{substance_name(mine[0])} (cream or serum)"
        return r["peptide"]
    hand = lambda r: (f'<tr><td>{legal_name(r.get("substances") or [], hand_name(r))}</td><td><span class="chip chip-{r["chip"]}">{r["status"]}</span></td>'
                      f'<td>{r["note"]} <a class="ref" href="#src-{r["src"]}" aria-label="Source {r["src"]}"><sup>{r["src"]}</sup></a></td></tr>')
    out, seen = [], []
    for r in LEGAL["rows"]:
        if not keep(r.get("substances", [])) or (only is None and r.get("goal_only")):
            continue  # a goal_only row and its source live on that goal's page, not in Home's table
        if set(r.get("substances") or []) <= set(PEP_WAITING) and r.get("wait"):
            continue  # a waiting substance is listed nowhere yet
        if only is not None and r.get("checked"):
            seen.append(r["checked"])
        found = [db_status(slug) for slug in r.get("substances", [])] if LEGAL_DB else []
        if not found or not all(found):
            if not r.get("db_only"):  # a db_only row (finasteride, minoxidil) is shown only from the database
                out.append(hand(r))  # a row switches to the database only when every substance in it has a status there
                if r.get("checked"):  # a hand row checked later than the table (the HHS rows, 7 Nov 2026) dates the stamp
                    seen.append(r["checked"])
            continue
        for slug, s in zip(r["substances"], found):
            if not keep([slug]):
                continue
            seen.append(s["seen"])
            # A row marked note_with_db keeps its hand-written note (e.g. the July 2026 PCAC proposal) as a second sentence.
            n = r.get("note_each", r.get("note", ""))  # the note for one substance when a grouped row splits ("them" -> "it")
            note = (f'. {n[0].upper() + n[1:]}. <a class="ref" href="#src-{r["src"]}" aria-label="Source {r["src"]}">'
                    f'<sup>{r["src"]}</sup></a>') if r.get("note_with_db") else ""
            out.append(f'<tr><td>{legal_name([slug], s["name"] + route(slug, s))}</td><td><span class="chip chip-{s["chip"]}">{s["label"]}</span></td>'
                       f'<td>{s["sentence"]}{" " + r["use"] if r.get("use") else ""} <a class="ref" href="{s["url"]}" rel="nofollow">{source_word(s["url"])}</a>, {nice_date(s["seen"])}{note}{listing_html(s)}</td></tr>')
    # Every other substance with a database status gets its own row (owner, 1 Nov 2026: the table lists every substance
    # the database has a status for, plus the hand rows it lacks), then all rows are sorted by name.
    shown = {slug for r in LEGAL["rows"] for slug in r.get("substances", [])
             if all(db_status(x) for x in r.get("substances", [])) and LEGAL_DB}
    for slug in sorted({r["substance_slug"] for r in LEGAL_DB or []} - shown):
        s = db_status(slug)
        if not s or not keep([slug]):
            continue
        seen.append(s["seen"])
        out.append(f'<tr><td>{legal_name([slug], s["name"] + route(slug, s))}</td><td><span class="chip chip-{s["chip"]}">{s["label"]}</span></td>'
                   f'<td>{s["sentence"]} <a class="ref" href="{s["url"]}" rel="nofollow">{source_word(s["url"])}</a>, {nice_date(s["seen"])}{listing_html(s)}</td></tr>')
    out.sort(key=lambda row: re.sub(r"<[^>]+>", "", row.split("</td>")[0]).strip().lower())
    checked = nice_date(max(seen)) if seen else nice_date(LEGAL["checked"])
    return out, checked


LEGAL_NOTE = ("Approved means the FDA approved a product containing it for a stated use. Not approved means no approved product "
              "exists, and nobody has checked what is in the vial.")

# Latest FDA warning letters (pages.md, Home, after "Is it legal today?"): from site.seller_enforcement through
# tools/pull_data.py (site.fda_letters), newest first. Without `letters` in site.json the section is not drawn (never drawn empty).
LETTERS = DATA.get("letters") or []
LETTERS_ALL = DATA.get("letters_all") or []
# Which substances each letter names (site.letter_substances; owner task 2 Nov 2026): per substance its letters, newest first,
# one row per letter, and per letter its substances. Only letters on the letters page count.
LETTER_SUBS_ON = "letter_substances" in DATA
_on_page = {r["letter_url"] for r in LETTERS_ALL}
LETTER_SUBS, SUBS_OF_LETTER = {}, {}
for _r in sorted(DATA.get("letter_substances") or [], key=lambda r: (r["letter_date"] or "", r["letter_url"]), reverse=True):
    if _r["letter_url"] not in _on_page:
        continue
    if all(x["letter_url"] != _r["letter_url"] for x in LETTER_SUBS.get(_r["substance_slug"], [])):
        LETTER_SUBS.setdefault(_r["substance_slug"], []).append(_r)
    SUBS_OF_LETTER.setdefault(_r["letter_url"], []).append(_r["substance_slug"])
LETTER_CO = {r["letter_url"]: r["company_name"] for r in LETTERS_ALL}
LETTERS_URL = "/fda-warning-letters/" if LETTERS_ALL else "/#letters"


# Waiting substances (owner's assistant, queue block 27, 9 Nov 2026; peptide-data spec 0027): a hand row marked `wait`
# (cagrilintide, IGF-1 LR3) has no official status in the database, so the site carries its own row with its own
# `source`. Until its page has three of the six signals (pages.md, Peptide, Thin pages) the page is built with noindex
# but listed nowhere: not in the legal tables, the A to Z, the counts, search or a comparison, and its source takes no
# number. Once it has them it joins PEPTIDE_SLUGS and its source the numbered list, by itself. Counted here, before the
# sources are numbered; a waiting row is never FDA approved, so the clinic plan and approved brand signals do not apply.
# pep_signals() must agree (checked where PEP_THIN is set).
def wait_signals(slug):
    words = {re.sub(r"\s*\(.*\)", "", hand_legal(slug)["peptide"]).strip().lower(), slug.replace("-", " ")}
    return {"goal page": any(slug in subs_of(p) for g in ALL_GOALS if g.get("page") for p in g["peptides"]),
            "shop table": bool(seller_rows(slug, "research")), "FDA letter": bool(LETTER_SUBS_ON and LETTER_SUBS.get(slug)),
            "guide": any(w in g["title"].lower() for g in guides.GUIDES for w in words)}


PEP_WAITING = []
for _r in LEGAL["rows"]:
    if not _r.get("wait"):
        continue
    assert _r["status"] != "FDA approved" and len(_r["substances"]) == 1 and not _r.get("src"), _r["peptide"]
    _x = _r["substances"][0]
    if db_status(_x):
        continue  # the database has a status now: its row wins, the hand row is not used
    if sum(wait_signals(_x).values()) < 3:
        PEP_WAITING.append(_x)
        continue
    _r["src"] = len(LEGAL["sources"]) + 1
    LEGAL["sources"].append({"n": _r["src"], **_r["source"]})
    _head, _sep, _rest = SOURCES_HOME.partition('<li id="src-price-')
    SOURCES_HOME = (_head + f'<li id="src-{_r["src"]}">{_r["source"]["text"]}: <a href="{_r["source"]["url"]}" rel="nofollow">'
                    f'{_r["source"]["url"]}</a></li>' + _sep + _rest)
PEPTIDE_SLUGS[:] = [x for x in PEPTIDE_SLUGS if x not in PEP_WAITING]
renumber_sources()  # after LETTERS_URL: the option rows' plan lines carry the letter chip

# The letters page (pages.md, Letters, owner 1 Nov 2026): every letter in `letters_all` (site.fda_letters_all through
# tools/pull_data.py: peptide-related or sent to a seller we know), newest first. With JavaScript, a company filter and one
# chip per year above the table, and the first 25 rows until "Show all N"; without it, the whole table. Not built without
# `letters_all` (never drawn empty); the nav's "FDA letters" then keeps pointing at Home's section.
FDA_ABOUT_LETTERS = "https://www.fda.gov/inspections-compliance-enforcement-and-criminal-investigations/warning-letters/about-warning-and-close-out-letters"
LETTERS_FIRST = 25


def office(t):
    """The issuing office as the FDA writes it, one spelling per office ("Center for ... | CDER" reads "(CDER)")."""
    return re.sub(r"\s*\|\s*([A-Z]+)$", r" (\1)", clean(t or ""))


def office_cell(t):
    """The Office column (owner, 2 Nov 2026): the short form in brackets at the end of the name ("CDER"), the full name
    as its title; the full name alone when it has no bracket."""
    full = office(t)
    m = re.search(r"\(([^()]+)\)$", full)
    return f'<td class="office" title="{escape(full)}">{escape(m.group(1))}</td>' if m else f'<td class="office">{escape(full)}</td>'


# "Maker of an approved drug" (owner UX audit B21, 3 Nov 2026): a letter's company that is the applicant (sponsor) of an
# approved drug in our data, matched on the name's words without "Inc", "LLC", "and Company" and the like.
CO_STOP = {"inc", "llc", "co", "company", "and", "corp", "corporation", "ltd", "limited", "plc", "the", "usa", "us", "a", "s", "as"}
co_words = lambda n: tuple(w for w in re.findall(r"[a-z0-9]+", (n or "").lower()) if w not in CO_STOP)
MAKERS = {co_words(a["sponsor"]) for a in APPROVED_DB if a.get("sponsor")} - {()}
is_maker = lambda company: any(co_words(company)[:len(m)] == m for m in MAKERS)
MAKER_CHIP = ' <span class="chip chip-neutral">Maker of an approved drug</span>'


def letters_all_rows():
    out, more = [], ' class="more"'
    for i, r in enumerate(LETTERS_ALL):
        seller = f'<span class="co-seller">In our database: {escape(seller_name(r))}</span>' if r.get("seller_slug") and r.get("seller_name") else ""
        subj = escape(clean(r["letter_subject"]))
        out.append(
            f'<tr{more if i >= LETTERS_FIRST else ""}{" data-closed" if r["letter_url"] in CLOSED else ""} data-year="{r["letter_date"][:4]}" data-subs="{" ".join(SUBS_OF_LETTER.get(r["letter_url"], []))}"><td class="num">{nice_date(r["letter_date"])}</td>'
            # the subject once, in its own column (owner UX audit A27, 3 Nov 2026: it was repeated in the company cell for
            # phones, and the Office column, always CDER, went); phones stack the row as a card
            f'<td data-l="Company"><span class="name">{escape(clean(r["company_name"]))}</span>{MAKER_CHIP if is_maker(r["company_name"]) else ""}{seller}</td>'
            f'<td class="subj" data-l="Subject">{subj.replace("/", "/<wbr>")}</td>'
            f'<td><a href="{escape(r["letter_url"])}" rel="nofollow">FDA letter</a>{closed_chip(r["letter_url"])}</td></tr>')
    return "".join(out)


LETTERS_YEARS = sorted({r["letter_date"][:4] for r in LETTERS_ALL}, reverse=True)
# The substance filter (pages.md, Letters; owner task 2 Nov 2026): every substance a letter names, most letters first
SUB_NAME = {r["substance_slug"]: clean(r["substance_name"] or r["substance_slug"]) for r in DATA.get("letter_substances") or []}
SUB_COUNTS = sorted(((slug, len(v)) for slug, v in LETTER_SUBS.items()), key=lambda x: (-x[1], SUB_NAME[x[0]].lower()))
SUB_SELECT = ('<div class="legal-filter sub-filter"><label for="letters-sub">Substance</label><select class="input" id="letters-sub" data-filter="substance">'
              '<option value="">Any substance</option>'
              + "".join(f'<option value="{slug}">{escape(SUB_NAME[slug])} ({n})</option>' for slug, n in SUB_COUNTS)
              + "</select></div>") if SUB_COUNTS else ""
YEAR_CHIPS = "".join(
    f'<button type="button" class="year-chip" data-year="{y}" data-filter="year" data-value="{y}" aria-pressed="false">{y} <span>{sum(r["letter_date"][:4] == y for r in LETTERS_ALL)}<span class="vh"> letters</span></span></button>'
    for y in LETTERS_YEARS)
# The "Closed" chip (pages.md, Letters): only when at least one letter on the page has its close-out letter.
N_CLOSED = sum(r["letter_url"] in CLOSED for r in LETTERS_ALL)
CLOSED_CHIP = (f'<div class="year-chips" role="group" aria-labelledby="letters-status"><span id="letters-status">Status</span><button type="button" class="year-chip" id="letters-closed" data-filter="status" data-value="closed" aria-pressed="false">Closed <span>{N_CLOSED}<span class="vh"> letters</span></span></button></div>'
               if N_CLOSED else "")
LETTERS_PAGE_JS = """<script>
(function(){var tb=document.getElementById('letters-table');if(!tb)return;var f=document.querySelector('.letters-filter'),q=document.getElementById('letters-q'),
c=document.getElementById('letters-clear'),m=document.querySelector('.letters-more'),all=document.getElementById('letters-all'),n=document.getElementById('letters-n'),
chips=[].slice.call(document.querySelectorAll('.year-chip[data-year]')),cl=document.getElementById('letters-closed'),rows=[].slice.call(tb.tBodies[0].rows),lim=25,sb=document.getElementById('letters-sub');
var P=new URLSearchParams(location.search);if(sb&&P.get('sub')&&sb.querySelector('option[value="'+P.get('sub')+'"]'))sb.value=P.get('sub');if(P.get('q'))q.value=P.get('q');
function draw(){var s=q.value.trim().toLowerCase(),u=sb?sb.value:'',ys=chips.filter(function(x){return x.getAttribute('aria-pressed')==='true';}).map(function(x){return x.getAttribute('data-year');}),z=!!cl&&cl.getAttribute('aria-pressed')==='true',k=0;
rows.forEach(function(r,i){var hit=(!s||r.cells[1].textContent.toLowerCase().indexOf(s)>=0)&&(!ys.length||ys.indexOf(r.getAttribute('data-year'))>=0)
&&(!u||(' '+r.getAttribute('data-subs')+' ').indexOf(' '+u+' ')>=0)&&(!z||r.hasAttribute('data-closed'));
r.hidden=!hit||(!s&&!u&&!z&&!ys.length&&i>=lim);if(hit)k++;});
if(m)m.hidden=lim>=rows.length||!!s||!!u||z||ys.length>0;n.textContent=(s||u||z||ys.length)?k+' of '+rows.length+' letters match.':'';}
f.hidden=false;if(m)m.hidden=false;q.addEventListener('input',draw);if(sb)sb.addEventListener('change',draw);
(cl?chips.concat(cl):chips).forEach(function(x){x.addEventListener('click',function(){x.setAttribute('aria-pressed',x.getAttribute('aria-pressed')==='true'?'false':'true');draw();});});
c.addEventListener('click',function(){q.value='';if(sb)sb.value='';(cl?chips.concat(cl):chips).forEach(function(x){x.setAttribute('aria-pressed','false');});draw();q.focus();});
if(all)all.addEventListener('click',function(){lim+=25;draw();});draw();})();
</script>"""
# Get new letters (pages.md, Letters, owner 2 Nov 2026): one white card under the explanation line with the RSS feed and a
# plain form that posts to Buttondown (double opt-in, set in the Buttondown account). Not drawn while
# `newsletter.buttondown` in data/site.json is empty (never drawn empty).
BUTTONDOWN = (DATA.get("newsletter") or {}).get("buttondown", "")
FEED_PATH = "/fda-warning-letters/feed.xml"
FEED_N = 50
SUBSCRIBE_BOX = f"""<section class="subscribe" aria-labelledby="sub-h">
      <h2 id="sub-h">Get new letters</h2>
      <p>New FDA warning letters to peptide sellers, by email or RSS. No ads, no selling of data.</p>
      <form class="sub-form" action="https://buttondown.com/api/emails/embed-subscribe/{escape(BUTTONDOWN)}" method="post" target="_blank" data-ev="newsletter_submit">
        <label for="sub-email">Your email</label>
        <div class="sub-row"><input class="input" type="email" id="sub-email" name="email" autocomplete="email" required><button class="btn btn-ink" type="submit">Subscribe</button><a class="btn btn-line" href="{FEED_PATH}">RSS feed</a></div>
      </form>
      <p class="small">Double opt-in. Unsubscribe in one click.</p>
    </section>""" if BUTTONDOWN else ""


def rss_date(iso):
    d = date.fromisoformat(iso)
    return d.strftime("%a, %d %b %Y 00:00:00 +0000")


def letters_feed():
    """RSS 2.0 of the newest FEED_N letters on the letters page (owner, 2 Nov 2026): title "<company>: <subject>", the link
    and guid are the letter on fda.gov, the description holds the date, company, subject, office and our seller match."""
    items = []
    for r in LETTERS_ALL[:FEED_N]:
        company, subj = clean(r["company_name"]), clean(r["letter_subject"])
        desc = f"{nice_date(r['letter_date'])}. {company}. {subj}. {office(r.get('issuing_office'))}."
        if r.get("seller_slug") and r.get("seller_name"):
            desc += f" In our database: {seller_name(r)}."
        items.append(f"<item><title>{escape(company)}: {escape(subj)}</title><link>{escape(r['letter_url'])}</link>"
                     f"<guid isPermaLink=\"true\">{escape(r['letter_url'])}</guid><pubDate>{rss_date(r['letter_date'])}</pubDate>"
                     f"<description>{escape(desc)}</description></item>")
    built = rss_date(DATA["pulled_at"][:10]) if DATA.get("pulled_at") else rss_date(LETTERS_ALL[0]["letter_date"])
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>'
            f'<title>FDA warning letters to peptide sellers (Peptide Chooser)</title><link>{SITE}/fda-warning-letters/</link>'
            f'<atom:link href="{SITE}{FEED_PATH}" rel="self" type="application/rss+xml"/>'
            '<description>New FDA warning letters to peptide sellers, compounders and online clinics, with a link to each letter on fda.gov.</description>'
            f'<language>en-us</language><lastBuildDate>{built}</lastBuildDate>{"".join(items)}</channel></rss>\n')


def jump_row(links):
    """"Jump to" on a long page (pages.md, Every page, Jump row; owner task 3 Nov 2026, the 390px walkthrough): a row of
    links to the page's own sections, under the H1, on phones only (from 641px it is not drawn)."""
    if not links:
        return ""
    return ('<nav class="jump" aria-label="On this page"><span>Jump to</span>'
            + "".join(f'<a href="{h}">{escape(t)}</a>' for h, t in links) + "</nav>")


LETTERS_PAGE = f"""
<section class="section letters-hd">
  <div class="wrap">
    <h1>FDA warning letters to peptide sellers and online clinics</h1>
    <p class="letters-what">A warning letter is about how a company sold or advertised a product. It does not withdraw any approval and is not a safety finding about an approved medicine. When the FDA verifies the corrections it publishes a close-out letter; we show it next to the letter when one exists.</p>
    {jump_row([("#letters-list", "The letters"), ("#sub-h", "Get new letters by email")] if BUTTONDOWN else [("#letters-list", "The letters")])}
    {author_line(DATA["pulled_at"][:10]) if DATA.get("pulled_at") else ""}
    <p class="letters-stamp"><span class="small">{len(LETTERS_ALL)} letters since {nice_date(DATA["letters_all_oldest"]) if DATA.get("letters_all_oldest") else ""}, newest first. Each links to the letter on fda.gov.</span></p>
    {SUBSCRIBE_BOX}
  </div>
</section>
<section class="band-2" id="letters-list">
  <div class="wrap">
    <div class="letters-filter" hidden>
      <div class="legal-filter"><label for="letters-q">Filter by company</label><input class="input" id="letters-q" type="text" autocomplete="off" data-filter="company" data-value="text"><button type="button" class="btn btn-line btn-sm" id="letters-clear">Clear</button></div>
      {SUB_SELECT}
      <div class="year-chips" role="group" aria-labelledby="letters-years"><span id="letters-years">Year</span>{YEAR_CHIPS}</div>
      {CLOSED_CHIP}
      <p class="small" id="letters-n" aria-live="polite"></p>
    </div>
    <div class="tbl-wrap"><table class="tbl tbl-letters tbl-letters-all tbl-cards" id="letters-table"><caption class="vh">FDA warning letters, newest first</caption>
      <thead><tr><th scope="col">Date</th><th scope="col">Company</th><th scope="col" class="subj">Subject</th><th scope="col">Source</th></tr></thead>
      <tbody>{letters_all_rows()}</tbody>
    </table></div>
    {f'<p class="letters-more" hidden><button type="button" class="btn btn-line" id="letters-all">Show 25 more</button></p>' if len(LETTERS_ALL) > LETTERS_FIRST else ""}
    <p class="small" style="margin-top:16px">Company names are as the FDA lists them. "In our database" names the seller we matched the letter to.</p>
    <p class="letters-formal">A warning letter is the FDA's formal notice that it found what it believes are significant violations of the law; the company is asked to reply within 15 business days. It is public record. <a href="{FDA_ABOUT_LETTERS}" rel="nofollow">What the FDA says about warning letters</a></p>
  </div>
</section>{goals_strip("Compare peptides by goal")}
{LETTERS_PAGE_JS}
""" if LETTERS_ALL else ""
FIGURE = figure_3d()
def chip_title(t):
    return f'<span class="chip chip-{t["chip"]}">{t["term"]}</span>' if t.get("chip") else t["term"]


# Each label's title carries the chip the option rows use for that status (`chip` in data/site.json); "Is it safe?" has none.
GLOSSARY = "".join(
    f'<div><dt>{chip_title(t)}</dt><dd>{t["text"]}</dd></div>' for t in DATA["glossary"])

# Home's label explanations (owner video 13 Nov 2026): each status chip in the option rows shows its label's text from
# data/site.json glossary on hover, keyboard focus and tap; the texts sit once on the page, hidden, and each chip points to
# its text with aria-describedby, so a screen reader reads it without the script. A label with no chip has no place to show.
TIP_CHIPS = {t["chip"] for t in DATA["glossary"] if t.get("chip")}
TIP_DEFS = "".join(f'<p id="tip-{t["chip"]}"><strong>{t["term"]}:</strong> {t["text"]}</p>' for t in DATA["glossary"] if t.get("chip"))


def tip_chips(html):
    """Home's option rows: a status chip with a label text becomes a tooltip trigger (focusable, described by its text)."""
    return re.sub(r'<span class="chip chip-([a-z]+)">', lambda m: (f'<span class="chip chip-{m[1]} tip-t" tabindex="0" aria-describedby="tip-{m[1]}">'
                  if m[1] in TIP_CHIPS else m[0]), html)


# One tooltip for Home (one part, tokens only, no library): a status chip shows its label's text; an option's name shows
# the row's own "what it does" line, on screens with hover, under the whole row. Below the trigger, or above when there is no room; Esc, a
# click elsewhere or leaving closes it; it floats, so nothing moves.
TIP_JS = """<script>
(function(){var tip=document.createElement('div'),cur=null,at0=0,touch=false,hov=window.matchMedia&&matchMedia('(hover: hover)').matches;
tip.id='pc-tip';tip.className='pc-tip';tip.setAttribute('role','tooltip');tip.hidden=true;document.body.appendChild(tip);
function fill(t){if(t.classList.contains('tip-t')){var d=document.getElementById(t.getAttribute('aria-describedby'));tip.innerHTML=d?d.innerHTML:'';return !!d;}
var o=t.closest('.opt'),d=o&&o.querySelector('.opt-does');if(!d)return false;var c=d.cloneNode(true);c.querySelectorAll('sup,a.ref').forEach(function(x){x.remove();});
tip.textContent=c.textContent.trim();return !!tip.textContent;}
function show(t){if(cur===t)return;if(!fill(t))return hide();cur=t;at0=Date.now();tip.hidden=false;var r=(t.classList.contains('tip-o')?t.closest('.opt-sum'):t).getBoundingClientRect(),w=tip.offsetWidth,h=tip.offsetHeight,
x=Math.max(16,Math.min(r.left,document.documentElement.clientWidth-w-16)),y=r.bottom+8;if(y+h>innerHeight-8&&r.top-h-8>0)y=r.top-h-8;
tip.style.left=(x+scrollX)+'px';tip.style.top=(y+scrollY)+'px';}
function hide(){cur=null;tip.hidden=true;}
function at(e){var t=e.target.closest&&e.target.closest('.tip-t,.tip-o');return t&&(t.classList.contains('tip-t')||hov)?t:null;}
document.addEventListener('pointerdown',function(e){touch=e.pointerType==='touch';},true);
document.addEventListener('mouseover',function(e){if(touch)return;var t=at(e);if(t)show(t);else if(cur&&!cur.contains(e.target))hide();});
document.addEventListener('focusin',function(e){var t=e.target.closest('.tip-t')||(hov&&!touch&&e.target.matches('.opt-sum')&&e.target.querySelector('.tip-o'));if(t)show(t);else hide();});
document.addEventListener('click',function(e){var t=e.target.closest('.tip-t');if(t){e.preventDefault();if(cur===t&&Date.now()-at0>400)hide();else show(t);}else if(cur)hide();});
document.addEventListener('keydown',function(e){if(e.key==='Escape'&&cur)hide();});})();
</script>"""
GOAL_CHIPS, STEP_COMPARE, GOAL_TITLES = rail()

# The seller window (pages.md, Home): with JavaScript the windows hide until "Compare N sellers" opens one as a modal
# dialog (Esc and "Close" are the dialog's own; a click on the dimmed area outside closes it; focus returns to the button).
SELLERS_JS = """<script>
(function(){if(!window.HTMLDialogElement)return;document.documentElement.classList.add('sellers-js');
document.addEventListener('click',function(e){var b=e.target.closest('.sellers-open');if(b){var d=document.getElementById(b.getAttribute('data-dlg'));
if(d){e.preventDefault();d.showModal();return;}var src=b.getAttribute('data-src');if(!src)return;e.preventDefault();
fetch(src).then(function(r){return r.json();}).then(function(j){document.querySelector('.sellers-all').insertAdjacentHTML('beforeend',j.html);
var n=document.getElementById(b.getAttribute('data-dlg'));n.querySelectorAll('tbody > tr').forEach(function(t){t.style.opacity='1';});
if(window.pcState)pcState();n.showModal();}).catch(function(){location.href=b.href;});return;}
var d=e.target.closest('.sellers-dlg');if(d&&e.target===d)d.close();});})();
</script>"""

# The goal switch (design book, pages.md, Home, the three steps): chips and pins are one control. Steps 2 and 3
# cross-fade (GSAP, motion-swap) only while motion is on; otherwise they swap at once. The stamp lands once.
# The figure's zoom (design book, Motion): GSAP moves the whole stage, the sharp close-up and the highlight fade in when it
# lands. They are the same camera, so nothing shifts. Close-ups load on first hover, focus or click. No GSAP or reduced
# motion: it swaps straight to the close-up. No JavaScript: the full figure and the goal list.
# Option rows (parts.md, the open control; queue block 14): one row open at a time in a list, and the first row of a
# visible list open on load, so people see that rows open. Home calls pcOptFirst when a goal's panel is shown.
OPT_SCRIPT = r"""(function(){document.addEventListener('toggle',function(e){var d=e.target;if(!d.matches||!d.matches('details.opt-more')||!d.open)return;
var ul=d.closest('.opts');if(ul)[].forEach.call(ul.querySelectorAll('details.opt-more[open]'),function(x){if(x!==d)x.open=false;});},true);
function first(root){[].forEach.call((root||document).querySelectorAll('.opts'),function(ul){if(ul.closest('[hidden]')||ul.querySelector('details.opt-more[open]'))return;
var f=ul.querySelector('details.opt-more');if(f)f.open=true;});}
window.pcOptFirst=first;if(document.readyState!=='loading')first();else document.addEventListener('DOMContentLoaded',function(){first();});})();
"""


FIG_JS = """<script>
window.pcFig=function(box,choose){
var stage=box.querySelector('.fig3d-stage'),label=box.querySelector('.fig3d-label'),back=box.querySelector('.fig3d-back');
var base=box.getAttribute('data-base'),views=JSON.parse(box.getAttribute('data-views')),pins=[].slice.call(box.querySelectorAll('.pin'));
var view=box.querySelector('.fig3d-view'),cur=null,layers={},tween=null,token=0;
var zoomS=parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--motion-zoom'))/1000||0.7;
// From 900px a pin is a control of its own. Below that seven do not fit: they are markers, and the whole figure and the goal rows are the targets.
var wide=window.matchMedia('(min-width: 900px)');
function roles(){pins.forEach(function(p){if(wide.matches){p.setAttribute('role','button');p.tabIndex=0;p.removeAttribute('aria-hidden');}else{p.removeAttribute('role');p.removeAttribute('tabindex');p.setAttribute('aria-hidden','true');}});}
roles();if(wide.addEventListener)wide.addEventListener('change',roles);
function rect(k){var z=views[k].z,h=1/z;return {z:z,x:(1-h)/2,y:Math.min(1-h,Math.max(0,views[k].v-h/2))};}
function ensure(k){if(layers[k])return layers[k];var r=rect(k),out=[];
function add(name){var i=new Image();i.alt='';i.className='fig3d-layer';i.style.left=r.x*100+'%';i.style.top=r.y*100+'%';i.style.width=100/r.z+'%';i.style.height=100/r.z+'%';i.src=base+name;stage.insertBefore(i,pins[0]);out.push(i);}
if(r.z>1)add(k+'.webp');add(k+'-glow.webp');layers[k]=out;return out;}
function ready(l){return Promise.all(l.map(function(i){return i.decode?i.decode().catch(function(){}):0;}));}
function move(r,animate,done){if(tween){tween.kill();tween=null;}
var to={xPercent:-r.x*r.z*100,yPercent:-r.y*r.z*100,scale:r.z};
if(animate){to.duration=zoomS;to.ease='power2.out';to.onUpdate=function(){stage.style.setProperty('--s',gsap.getProperty(stage,'scaleX'));};
to.onComplete=function(){stage.style.setProperty('--s',r.z);done();};tween=gsap.to(stage,to);return;}
if(window.gsap)gsap.set(stage,to);else stage.style.transform='translate('+to.xPercent+'%,'+to.yPercent+'%) scale('+r.z+')';
stage.style.setProperty('--s',r.z);done();}
function clear(){Object.keys(layers).forEach(function(k){layers[k].forEach(function(i){i.classList.remove('in');});});label.hidden=true;}
function place(k){var p=box.querySelector('.pin[data-goal="'+k+'"]');label.textContent=p.getAttribute('aria-label');label.hidden=false;label.style.left='0';label.style.top='0';
var b=box.getBoundingClientRect(),q=p.getBoundingClientRect(),x=q.left+q.width/2-b.left,y=q.top+q.height/2-b.top,w=label.offsetWidth,h=label.offsetHeight,g=14,lx,ly=y-h/2;
if(x+g+w<=b.width-4)lx=x+g;else if(x-g-w>=4)lx=x-g-w;else{lx=Math.max(4,Math.min(b.width-w-4,x-w/2));ly=y+g;if(ly+h>(back.hidden?b.height:back.offsetTop)-4)ly=y-g-h;}
label.style.left=lx+'px';label.style.top=Math.max(4,Math.min(b.height-h-4,ly))+'px';}
function go(k){if(cur===k)return;var t=++token,list=ensure(k),anim=!!window.pcMotion;cur=k;clear();box.classList.add('zoomed');view.classList.toggle('near',rect(k).z>1);back.hidden=false;
pins.forEach(function(p){var on=p.getAttribute('data-goal')===k;p.classList.toggle('on',on);p.setAttribute('aria-pressed',on?'true':'false');});
var land=function(){ready(list).then(function(){if(t!==token)return;list.forEach(function(i){i.classList.add('in');});place(k);});};
if(anim)move(rect(k),true,land);else ready(list).then(function(){if(t===token)move(rect(k),false,land);});}
function out(refocus){if(!cur)return;var k=cur;token++;cur=null;clear();box.classList.remove('zoomed');view.classList.remove('near');back.hidden=true;
move({z:1,x:0,y:0},!!window.pcMotion,function(){});
if(refocus){var p=box.querySelector('.pin[data-goal="'+k+'"]');if(p)p.focus();}}
box.addEventListener('click',function(e){
if(e.target.closest('.fig3d-back')){out(true);return;}
var p=e.target.closest('.pin');
if(cur){if(!p)out(false);return;}
var best=null,d=Infinity;pins.forEach(function(x){var q=x.getBoundingClientRect(),n=Math.hypot(e.clientX-q.left-q.width/2,e.clientY-q.top-q.height/2);if(n<d){d=n;best=x;}});
if(best&&d<=Math.max(44,box.offsetHeight*0.2))pinPick(best.getAttribute('data-goal'));});
function pinPick(k){if(window.pcEv)pcEv('goal_pick',{goal:k});choose(k);}
function pre(e){var p=e.target.closest&&e.target.closest('.pin');if(p)ensure(p.getAttribute('data-goal'));}
box.addEventListener('mouseover',pre);box.addEventListener('focusin',pre);
box.addEventListener('keydown',function(e){if((e.key==='Enter'||e.key===' ')&&e.target.classList.contains('pin')){e.preventDefault();pinPick(e.target.getAttribute('data-goal'));}});
document.addEventListener('keydown',function(e){if(e.key==='Escape'&&cur)out(box.contains(document.activeElement));});
// Look v3 (home.md): the chosen goal's pin carries its name from the start, and again after zooming out.
function mark(){var p=box.querySelector('.pin.on');if(p&&!cur)place(p.getAttribute('data-goal'));}
requestAnimationFrame(mark);window.addEventListener('resize',function(){if(!cur)mark();});
return {go:go,out:function(r){out(r);setTimeout(mark,zoomS*1000+30);},preload:ensure,mark:mark};};
</script>"""


MAP_JS = """<script>
(function(){var root=document.getElementById('goals');if(!root)return;
var chips=[].slice.call(root.querySelectorAll('.goal-item')),cur=chips[0].getAttribute('data-goal');
var figBox=root.querySelector('.fig3d'),fig=figBox&&window.pcFig?pcFig(figBox,act):null;
function act(k){pick(k);if(fig)fig.go(k);}
var swapS=parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--motion-swap'))/1000||0.2;
root.addEventListener('animationend',function(e){if(e.target.classList.contains('stamp'))root.classList.add('landed');});
function show(k){var p=root.querySelector('.step-panel[data-goal="'+k+'"][data-src]');
if(p){var src=p.getAttribute('data-src');p.removeAttribute('data-src');fetch(src).then(function(r){return r.json();}).then(function(j){p.innerHTML=j.html;if(cur===k)show(k);})
.catch(function(){location.href='/'+k+'/';});return;}
root.querySelectorAll('.step-panel').forEach(function(x){x.hidden=x.getAttribute('data-goal')!==k;if(!x.hidden)root.querySelector('.goal-t').textContent=': '+x.getAttribute('data-title');});
if(window.pcOptFirst)pcOptFirst(root.querySelector('.step-panel[data-goal="'+k+'"]'));
if(!window.pcMotion)return;var on=root.querySelectorAll('.step-panel[data-goal="'+k+'"]');
gsap.fromTo(on,{opacity:0},{opacity:1,duration:swapS,ease:'power1.out'});
gsap.fromTo(root.querySelectorAll('.step-panel[data-goal="'+k+'"] .opt'),{opacity:0,y:4},{opacity:1,y:0,duration:swapS,ease:'power1.out',stagger:0.04});}
// Every goal choice (pin, list, arrow keys, the menu's #goals-<slug>) tells the page: "pc-goal" on document with
// detail.goal, and html[data-goal] (also set on load, without the event) for scripts that start later (owner, 20 Nov 2026, point 6: the seller filter follows).
// It fires also for the goal already chosen (after the filter's × cleared it; queue block 55, .handoff/to-w4.md).
function tell(k){document.documentElement.setAttribute('data-goal',k);document.dispatchEvent(new CustomEvent('pc-goal',{detail:{goal:k}}));}
document.documentElement.setAttribute('data-goal',cur);
function pick(k){tell(k);if(k===cur)return;cur=k;
root.querySelectorAll('.goal-item,.pin').forEach(function(x){var on=x.getAttribute('data-goal')===k;
if(x.hasAttribute('aria-pressed'))x.setAttribute('aria-pressed',on?'true':'false');x.classList.toggle('on',on);});
if(fig&&fig.mark)setTimeout(fig.mark);
var old=root.querySelectorAll('.step-panel:not([hidden])');
if(window.pcMotion&&old.length){gsap.killTweensOf(old);gsap.to(old,{opacity:0,duration:swapS/2,ease:'power1.in',onComplete:function(){gsap.set(old,{opacity:1});if(cur===k)show(k);}});}else{show(k);}}
function hover(k){root.querySelectorAll('.pin').forEach(function(x){x.classList.toggle('hov',x.getAttribute('data-goal')===k);});if(k&&fig)fig.preload(k);}
root.addEventListener('click',function(e){var b=e.target.closest('.goal-item');if(b)act(b.getAttribute('data-goal'));});
root.addEventListener('mouseover',function(e){var b=e.target.closest('.goal-item,.pin');hover(b?b.getAttribute('data-goal'):null);});
root.addEventListener('mouseleave',function(){hover(null);});
root.addEventListener('keydown',function(e){var t=e.target;
// Arrow keys move to the next or previous chip and choose it (Tab, Enter and Space work as on any button).
var i=chips.indexOf(t);if(i<0)return;var d={ArrowRight:1,ArrowDown:1,ArrowLeft:-1,ArrowUp:-1}[e.key];if(!d)return;
e.preventDefault();var n=chips[(i+d+chips.length)%chips.length];n.focus();if(window.pcEv)pcEv('goal_pick',{goal:n.getAttribute('data-goal')});act(n.getAttribute('data-goal'));});
// /#goals-<slug> (the header's goal menu) chooses that goal on load and when the hash changes.
function fromHash(){var m=location.hash.match(/^#goals-([a-z0-9-]+)$/);
if(m&&root.querySelector('.goal-item[data-goal="'+m[1]+'"]')){act(m[1]);root.scrollIntoView();}}
fromHash();window.addEventListener('hashchange',fromHash);})();
</script>"""

# What we track (owner task 2 Nov 2026): the counts the trust pages and Home's sellers card show, all from site.json;
# each line is drawn only when its data is there (never a placeholder).
N_SELLERS = site_count("shops") if SHOPS else 0
N_CLINIC_PAGES = site_count("clinics") if CLINIC_PROFILES else 0
# One number on Home and /about/ (owner task, 5 Nov 2026): the clinics on /sellers/, that is the clinic pages. A seller with a plan and no
# page (a tool, pages.md, Category) is not counted. Plan sellers only when the data has no seller pages at all.
N_CLINICS = N_CLINIC_PAGES or len({r["seller_slug"] for r in PLANS})
N_LETTERS = DATA.get("letters_all_total") or len(LETTERS_ALL)
N_STATUS = len({r["substance_slug"] for r in LEGAL_DB or []})
PULLED = nice_date(DATA["pulled_at"][:10]) if DATA.get("pulled_at") else ""
# Home's hero counts (pages.md, Home; owner task 2 Nov 2026): one sentence, only when every count and the pull date are there.
# owner answer Q1 c (2 Nov 2026): shops and online clinics counted apart, as on /sellers/
_ns, _nc = N_SELLERS, N_CLINIC_PAGES
HERO_COUNTS = (f" {_ns} shop{'' if _ns == 1 else 's'}, {f'{_nc} online clinic' + ('' if _nc == 1 else 's') + ', ' if _nc else ''}"
               f"{len(PEPTIDE_SLUGS)} substances and {N_LETTERS} FDA warning letters, checked {PULLED}."
               if SHOPS and PEPTIDE_SLUGS and N_LETTERS and PULLED else "")


# Home (pages.md, Home; the "Home v2" sketch, 3 Nov 2026): the hero with the chooser and the label legend, then the
# sections home.py fills in at the markers once every helper exists.
# The year in Home's title and H1 (owner, 13 Nov 2026: "2026" now, "2027" in January). One line to change; the change is
# Tier 1 and needs its own ODOBRENO SEO.
SEO_YEAR = "2026"
HOME_H1 = f"Best peptides in {SEO_YEAR}, compared by goal"
# Under the H1 (owner's words, 13 Nov 2026): what the site does, then the live counts on their own line.
HOME_LEDE = "Find the right peptide for your goal and what it costs where it is sold." + \
    (f"<br>{HERO_COUNTS.strip()}" if HERO_COUNTS else "")
# Home's description (owner, ODOBRENO SEO - Karlo - 14. 11. 2026 - block 29): the counts and date from data, as in the hero;
# without them the plain line stays.
HOME_DESC = (f"Compare the best peptides by goal: FDA status and the lowest price at {_nc} online clinics and {_ns} shops, "
             f"checked {PULLED}." if _nc and _ns and PULLED else
             "Find the right option for your goal and where to get it at the best price. Research-use peptides with "
             "their real status.")
# "What is a peptide?" (owner's words, block 35; ODOBRENO SEO - Karlo - 20. 11. 2026 - PR #239), in w1's box under the H1
PEP_BOX = pep_box("What is a peptide?", "A short chain of amino acids. Some are FDA-approved medicines, like semaglutide (Wegovy). "
                  "Many sold online, like BPC-157, are not approved for any use. Not everything on this page is a peptide: proven "
                  'options that aren\'t are labeled "Not a peptide".')
HOME = f"""
<section class="hero hero-clinic">
  <div class="wrap">
    <h1 class="hero-h1">{HOME_H1}</h1>
    <p class="hero-lede">{HOME_LEDE}</p>
    {PEP_BOX}
    <div class="chooser flow" id="goals">
      <div class="flow-hd fh-goal"><span class="step-n" aria-hidden="true">1</span><h2 id="step-goal">Choose a goal</h2></div>
      <div class="figure">{FIGURE}</div>
      <div class="goal-list" role="group" aria-labelledby="step-goal">{GOAL_CHIPS}</div>
      <div class="flow-hd fh-compare"><span class="step-n" aria-hidden="true">2</span><h2>Compare the options{GOAL_TITLES}</h2><a class="step-legal" href="#legal"><strong>Is it legal today?</strong></a></div>
      <div class="flow-compare">{STEP_COMPARE}</div>
    </div>
    <div class="tip-defs" hidden>{TIP_DEFS}</div>
  </div>
</section>
<!--home:where-->
<!--home:compare-->
<!--home:learn-->
<!--home:legal-->
<!--home:letters-->
<!--home:creators-->

<div class="wrap sellers-all"></div>
{FIG_JS}
{MAP_JS}
{SELLERS_JS}
{TIP_JS}
"""

CORRECTIONS = f"""
<section class="page"><div class="wrap prose">
<h1>Mistakes we fixed</h1>
<p class="lede">Every factual error we correct is listed here with the date, what was wrong and what we changed.</p>
<p>No corrections have been needed yet. The site went live in October 2026. If you find an error, email <a href="mailto:{EMAIL}">{EMAIL}</a> with a source; we check within a few days and list the fix here.</p>
<p class="small">Last checked {CHECKED}.</p>
</div></section>
"""

# What we track (pages.md, Trust pages, About; owner task 2 Nov 2026): one line per count that site.json holds.
_track = [f'<li><a href="/sellers/">{N_SELLERS} shops</a> that sell peptides online, each with its five checks.</li>' if N_SELLERS else "",
          (f'<li><a href="/sellers/#clinics">{N_CLINICS} online clinics</a> with plan prices, each with its four checks.</li>' if N_CLINIC_PAGES
           else f"<li>{N_CLINICS} online clinics with plan prices.</li>") if N_CLINICS else "",
          (f'<li><a href="/fda-warning-letters/">{N_LETTERS} FDA warning letters</a> to peptide sellers, compounders and online clinics.</li>'
           if LETTERS_ALL else f"<li>{N_LETTERS} FDA warning letters to peptide sellers, compounders and online clinics.</li>") if N_LETTERS else "",
          # the same count as Home's hero, every substance with a page (owner UX audit A25, 3 Nov 2026: About said 38, Home 41)
          f'<li><a href="/peptides/">{len(PEPTIDE_SLUGS)} substances</a> with an FDA status, each with its source.</li>' if PEPTIDE_SLUGS else ""]
ABOUT_TRACK = (f"""<h2>What we track</h2>
<ul>
{"".join(x + chr(10) for x in _track if x)}</ul>
<p>{f"Last data pull: {PULLED}. " if PULLED else ""}The data comes from the sellers' public pages, the FDA and state business registries, read by our own crawler. Items marked for review are checked by a person before they are published.</p>
""" if any(_track) else "")

ABOUT = f"""
<section class="page"><div class="wrap prose">
<h1>About Peptide Chooser</h1>
<p class="lede">An independent site that helps people in the United States compare peptide products and the sellers behind them.</p>
<h2>Why this site exists</h2>
<p>Peptides are sold in very different ways: as approved prescription drugs, as cosmetics, as supplements and as research chemicals. The same name can mean a lab-tested product from a licensed pharmacy or an untested vial. Most websites that rank them are run by sellers or paid by sellers, and few show where their claims come from.</p>
<p>We built Peptide Chooser to put that information in one place: what each product is, how it is regulated, what the evidence says, what it really costs and who is selling it.</p>
<h2>What we do</h2>
<ul>
<li>Compare peptide products and sellers using the same published criteria for everyone.</li>
<li>Show the source and date behind every claim, including FDA status and warning letters.</li>
<li>Include FDA-approved alternatives when they are the better-supported option.</li>
</ul>
{ABOUT_TRACK}<h2>What we do not do</h2>
<ul>
<li>We do not sell peptides or any other product.</li>
<li>We do not give personal medical advice or dosing instructions.</li>
<li>We do not accept payment for a higher rating or position.</li>
</ul>
<h2>Who runs this site</h2>
<p>{OPERATOR_LINE}</p>
<h2>Who writes this site</h2>
<p>Pages are written and checked by the {AUTHOR}. We have no medical reviewer yet; until we do, every claim links to its source and no page gives dosing advice.</p>
<h2>How we make money</h2>
<p>Some links on this site are paid links. If you buy through one, the seller may pay us a commission at no extra cost to you. These links are labeled. See our <a href="/disclosure/">affiliate and medical disclosure</a> for details.</p>
<h2>Contact</h2>
<p>Questions, corrections or partnership requests: <a href="mailto:{EMAIL}">{EMAIL}</a>.</p>
</div></section>
"""

# How we rate (pages.md, Trust pages; owner task 2 Nov 2026): the five seller checks exactly as the seller pages and
# the price windows show them (site.sellers in peptide-data), then the goal page rule. URL, title and H1 unchanged.
HOW = f"""
<section class="page"><div class="wrap prose">
<h1>How we rate peptide products and sellers</h1>
<p class="lede">We judge every shop by five checks and every online clinic by four, and build every goal page by the same rule. The checks are facts we hold about a seller, not a safety grade.</p>
<p class="small meta">{AUTHOR}. Last updated {STAMP_CHECKED}. Every claim links to its source. Prices checked {STAMP_CHECKED}.</p>
<h2>The seller checks</h2>
<p>{CLINIC_RULE}</p>
<p>{f'We track <a href="/sellers/">{N_SELLERS} shops{f" and {N_CLINIC_PAGES} online clinics" if N_CLINIC_PAGES else ""}</a>. ' if N_SELLERS else ""}Every shop page and every price window shows a line such as "3 of 5 checks", every clinic page "3 of 4 checks". These are the five, in the order the seller page shows them; a clinic has all but the first. We recompute them each time we pull our data, and the seller page shows the date as "Checked" and a date{f"; the last pull was on {PULLED}" if PULLED else ""}.</p>
<h3>Lab reports</h3>
<p>Met when the seller has published at least one lab report (a certificate of analysis) dated in the last 12 months, for any of its products. We read the reports on the seller's own pages. A miss means we found no report from the last 12 months; it does not mean a product failed a test. A lab report shows what one batch contained on the day it was tested, not that a product is safe or that it works.</p>
<h3>No FDA letter</h3>
<p>Met when the FDA's public list of warning letters holds no letter matched to the seller by its web address or street address. A letter that only shares a company name is not counted, because names repeat. A miss means the FDA sent the seller at least one warning letter; the seller page links each one.{f' We keep every letter to peptide sellers, compounders and online clinics, {N_LETTERS} so far, on our <a href="/fda-warning-letters/">FDA warning letters</a> page.' if LETTERS_ALL and N_LETTERS else ""}</p>
<p>A warning letter is the FDA's notice of violations it believes it found. The company responds, and when the FDA has verified the corrections a close-out letter follows. A letter does not withdraw any approval. We show a seller's letter next to its price and every letter on its page, and a letter alone does not stop a paid link. We still refuse a paid link in two cases: a research-use shop, always, and a seller whose letter is about adulterated drug products while the FDA has published no close-out letter. <a href="{FDA_ABOUT_LETTERS}" rel="nofollow">What the FDA says about warning letters</a></p>
<h3>Found in a state registry</h3>
<p>Met when we find the business behind the shop in a state business registry, matched with high confidence. A miss means we did not find it. We do not search every state's registry yet, so a real company can still show as not found. When an FDA letter names the company, the seller page says so, but that alone does not meet this check.</p>
<h3>Legal pages</h3>
<p>Met when the seller's site has a terms page and a privacy or refund page, seen by our crawler in the last 30 days. A miss means we did not see those pages in that time. Having them says nothing about what they promise.</p>
<h3>Fresh prices</h3>
<p>Met when our own price crawl saw at least one price per milligram on the seller's site in the last 30 days. A miss means our prices for this seller are older than that, so read them with care.</p>
<h3>What the score does not tell you</h3>
<p>A seller with 5 of 5 can still sell a product that is not approved for any use. A seller with 0 of 5 is one where we found none of the five facts, not one where we found five problems; only a missed "No FDA letter" check means we found something against the seller. Read the checks one by one.</p>
<h2 id="rating">How we rate sellers</h2>
<p>Every seller page shows one rating at the top, worked out from the checks above; the sellers list, the goal pages and the comparisons show the same one. It is not a safety grade or medical advice.</p>
<ul>
<li><span class="chip chip-neutral rating" data-rating="lab">Lab-use only</span>: every research-use shop, also one that meets all five checks. These shops sell for research use only, not for use in people, so none is rated higher. Its page names the legal option for the peptide it lists most, when one exists.</li>
<li><span class="chip chip-ok rating" data-rating="legit">Legit</span>: an online clinic, a supplement shop or a cosmetics shop that meets every check it is rated on.</li>
<li><span class="chip chip-info rating" data-rating="gaps">Legit, with gaps</span>: one check missing, or an FDA warning letter the FDA has closed out with a close-out letter.</li>
<li><span class="chip chip-warn rating" data-rating="caution">Caution</span>: an FDA warning letter without a close-out letter, or two checks or more missing.</li>
</ul>
<p>The state registry check never lowers the rating. We do not search every state's registry yet, so a seller we have not found in one is rated on its other checks, and its page says "Not found in a state business registry yet".</p>
<p>The fresh prices check never counts toward the rating either: it says how recently we saw the seller's prices, not something the seller does. It stays on the seller's list of checks.</p>
<h2>How a goal page is built</h2>
<ul>
<li>When the FDA has approved a treatment for the goal, it is listed first.</li>
<li>Research-use peptides are shown with one sentence on their FDA status. We never link to a research-use seller: the price window lists the shops by name, and each name opens our page on that seller.</li>
<li>Online clinics get a white "See plans" button to our own page on the clinic until we have a paid link with that clinic. A paid link is a green button with "Paid link" under it.</li>
<li>Every price shows the date we checked it, and every claim links to its source.</li>
</ul>
<h2>What does not change a check</h2>
<p>Paid links, partnership requests and a seller asking us. A seller with a paid link is checked the same way as one without, and no one can buy a higher score or a better place on a page.</p>
<h2>Corrections</h2>
<p>If you find an error, email <a href="mailto:{EMAIL}">{EMAIL}</a> with the page and the source. We correct confirmed errors, note the date of the change and list it on our <a href="/corrections/">corrections page</a>.</p>
</div></section>
"""

CONTACT = f"""
<section class="page"><div class="wrap prose">
<h1>Contact</h1>
<p class="lede">Email is the fastest way to reach us.</p>
<div class="btn-row"><a class="btn btn-ink" href="mailto:{EMAIL}">Email {EMAIL}</a></div>
<h2>What to write to us about</h2>
<ul>
<li>Corrections to any information on the site, with a link to your source.</li>
<li>Sellers and brands: questions about a listing or about working with us.</li>
<li>Press and partnerships.</li>
</ul>
<p>We cannot answer personal medical questions. For advice about your health, please speak to a licensed clinician.</p>
<p>{OPERATOR_LINE}</p>
</div></section>
"""

DISCLOSURE_UPDATED = text_changed(("^DISCLOSURE = f", '^"""$', "build.py"), ("^NETWORKS = ", "^}", "paid.py"))
PRIVACY_UPDATED = text_changed(("^PRIVACY_NEWSLETTER = ", '^"""$', "build.py"))
DISCLOSURE = f"""
<section class="page"><div class="wrap prose">
<h1>Affiliate and medical disclosure</h1>
<p class="small meta">Last updated {DISCLOSURE_UPDATED}</p>
<h2>Paid links</h2>
<p>Peptide Chooser is supported by affiliate commissions. Some links on this site go to sellers or services that pay us a commission if you make a purchase or sign up. This costs you nothing extra.</p>
<p>Paid links are labeled where they appear. Commissions do not affect our ratings, rankings or which products we include. Sellers without an affiliate program are rated and listed on the same terms.</p>
<p>A paid link may lead to a seller that has an FDA warning letter; the letter is shown next to the price and on the seller's page.</p>
{paid.networks_block()}
<h2>Not medical advice</h2>
<p>Everything on this site is general information for education. It is not medical advice, diagnosis or treatment, and it does not replace a consultation with a licensed clinician.</p>
<p>Some products discussed on this site are not approved by the U.S. Food and Drug Administration for the uses described. Where that is the case, we say so. Do not start, stop or combine any treatment without speaking to a clinician.</p>
<h2>No sales</h2>
<p>We do not manufacture, sell or ship any product.</p>
<h2>Questions</h2>
<p>{OPERATOR_LINE} Email <a href="mailto:{EMAIL}">{EMAIL}</a>.</p>
</div></section>
"""

# The newsletter paragraph (owner, 2 Nov 2026; Tier 1): only while the subscribe box exists.
PRIVACY_NEWSLETTER = ('<li><strong>Email alerts, only if you sign up.</strong> If you sign up for new FDA warning letters, we ask only for your email '
                      'address. Buttondown, our email provider, stores it and sends the emails on our behalf; when you sign up it also records '
                      'technical data such as your IP address, under its own <a href="https://buttondown.com/legal/privacy" rel="nofollow noopener">privacy policy</a>. '
                      'You get a confirmation email first, and nothing is sent until you confirm (double opt-in). Every email has a link to '
                      'unsubscribe in one click; after that we send nothing more. We never sell or share the list.</li>\n') if BUTTONDOWN and LETTERS_ALL else ""
PRIVACY = f"""
<section class="page"><div class="wrap prose">
<h1>Privacy policy</h1>
<p class="small meta">Last updated {PRIVACY_UPDATED}</p>
<p>This policy explains what information Peptide Chooser ("we") collects when you visit peptidechooser.com and how we use it. {OPERATOR_LINE}</p>
<h2>Information we collect</h2>
<ul>
<li><strong>Email you send us.</strong> If you contact us, we receive your email address and whatever you include in your message. We use it only to reply.</li>
<li><strong>Server logs.</strong> Our hosting provider (GitHub Pages) may record technical data such as IP address, browser type and the pages requested, for security and to operate the service. We do not use this data to identify you.</li>
<li><strong>Analytics, only if you accept.</strong> We use Google Analytics 4 to count visits and see which pages people find useful. It also counts which buttons people click, including clicks on our paid links, and never which words you type in our search. It runs only after you press "Accept" on the cookie notice. If you press "Reject", no analytics cookie is set and nothing is sent to Google. Google Analytics keeps this data for 14 months, then deletes it. Google processes this data under its own <a href="https://policies.google.com/privacy" rel="nofollow noopener">privacy policy</a>. We do not use advertising trackers, and we do not sell or share visitor data.</li>
{PRIVACY_NEWSLETTER}</ul>
<h2>Cookies</h2>
<p>The site sets one small value in your browser to remember your cookie choice. Google Analytics sets its own cookies (named _ga and similar) only after you accept. You can change your mind by clearing the site's data in your browser; the notice will then appear again.</p>
<h2>Paid links</h2>
<p>When you click a paid link, you leave our site. The seller or affiliate network may set cookies to record that you came from us. Their own privacy policies apply to that data. The address of a paid link also carries the path of our page you clicked from, never anything about you.</p>
<h2>How long we keep information</h2>
<p>We keep email correspondence for as long as needed to answer you and to keep a record of corrections, and no longer than 24 months unless the law requires otherwise.</p>
<h2>Your rights</h2>
<p>You can ask us to see, correct or delete the personal information we hold about you. Residents of the European Economic Area, the United Kingdom and some U.S. states, including California, have additional rights under their local laws. Email <a href="mailto:{EMAIL}">{EMAIL}</a> and we will respond within 30 days.</p>
<h2>Children</h2>
<p>This site is intended for adults. We do not knowingly collect information from anyone under 18.</p>
<h2>Contact</h2>
<p><a href="mailto:{EMAIL}">{EMAIL}</a></p>
</div></section>
"""

def page_sources(rows_html, own):
    """The Home source entries an option row on another page links to (price, option and plan sources), kept under
    their Home numbers so a footnote reads the same everywhere. A row may not link a number the page uses itself."""
    used = list(dict.fromkeys(re.findall(r'href="#(src-[^"]+)"[^>]*>(?:<sup>)?(\d+)', rows_html)))
    clash = {i for i, _ in used} & own & set(re.findall(r'<li id="(src-[^"]+)">', SOURCES_HOME))
    assert not clash, f"option rows link sources that this page numbers differently: {clash}"
    out = []
    for sid, n in sorted(used, key=lambda x: int(x[1])):
        m = re.search(rf'<li id="{sid}">(.*?)</li>', SOURCES_HOME)
        if m:
            out.append(f'<li value="{n}" id="{sid}">{m.group(1)}</li>')
    return "".join(out)


def page_footnotes(body):
    """A goal page's footnotes numbered 1 to N in the order the page cites them, and its Sources list made of exactly those
    entries in that order (owner UX audit A13, 3 Nov 2026: weight loss cited 1, 7, 11, 12 and 13 from Home's list while
    its own list had five entries). Each entry keeps its id, the one /sources/ links to."""
    head, sep, tail = body.partition('<section class="section" id="sources">')
    order = list(dict.fromkeys(re.findall(r'<a\b[^>]*href="#(src-[^"]+)"[^>]*>(?:<sup>)?\d+(?:</sup>)?</a>', head)))
    num = {sid: i + 1 for i, sid in enumerate(order)}

    def link(m):
        if m.group(2) not in num:
            return m.group(0)
        n = num[m.group(2)]
        a = re.sub(r'aria-label="Source \d+"', 'aria-label="Source %d"' % n, m.group(1))
        return f'{a}{m.group(3) or ""}{n}{m.group(4) or ""}</a>'
    head = re.sub(r'(<a\b[^>]*href="#(src-[^"]+)"[^>]*>)(<sup>)?\d+(</sup>)?</a>', link, head)
    if not sep:
        return head
    ol = re.search(r'(<ol class="small sources"[^>]*>)(.*?)(</ol>)', tail, re.S)
    items = {m.group(1): m.group(2) for m in re.finditer(r'<li(?: value="\d+")? id="(src-[^"]+)">(.*?)</li>', ol.group(2), re.S)}
    lis = "".join(f'<li value="{num[sid]}" id="{sid}">{items[sid]}</li>' for sid in order if sid in items)
    return head + sep + tail[:ol.start()] + ol.group(1) + lis + ol.group(3) + tail[ol.end():]


def narrower(g):
    """"Narrower questions" under a goal's options (group.md, Goal subpage): its subpages as text links between hairlines,
    only when one is in this build."""
    subs = [x for x in SUBPAGES if x.get("parent") == g["slug"]]
    if not subs:
        return ""
    items = "".join(f'<li><a href="{x["path"]}">{escape(x["link"])}</a></li>' for x in subs)
    return f'<div class="goal-narrow"><h3 class="h-sources">Narrower questions</h3><ul class="next-list">{items}</ul></div>'


def category_page(g):
    return page_footnotes(category_body(g))


# Questions on a goal page (SEO round c, group 2, queue block 9): the searches "peptides for skin", "best peptides for
# muscle growth" and the like, answered from the goal's approved texts and its option rows; no new claim.
GOAL_FAQ = {"skin", "muscle", "weight-loss", "hair", "growth-hormone", "sleep", "energy", "weight-loss-pills",
            "weight-loss-new-drugs", "testosterone",  # all after "hair": wave A and B (queue blocks 18 and 21)
            "recovery", "libido", "longevity", "menopause"}  # owner queue block 25, 12 Nov 2026 (SEO audit 11 Nov)
# The words a question uses when the goal's main search does not read as a plural subject ("What are the best pt 141?"):
# the page's own H1 words (owner queue block 25).
FAQ_QUERY = {"libido": "peptides for sex drive", "longevity": "peptides for longevity", "menopause": "menopause treatments"}


def goal_price_word(g, p):
    """The row's own price words in plain text: its cost line ("From $10/mo (generic, pharmacy coupon). Online clinics from
    $50/mo (Winona)."), else its button ("From $0.10/mg · 16 shops" -> "from $0.10/mg at 16 shops"), or ""."""
    plain = lambda t: " ".join(unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<sup>.*?</sup>", "", t, flags=re.S))).split())
    pad, rp = opt_price(p, g["slug"]), row_plan(g, p)
    cost = plain(price_sentence(p, pad) + (" " + plan_line(g, "plan-in", rp) if rp else ""))
    cost = re.sub(r"\s+([).,])", r"\1", re.sub(r"\(\s+", "(", cost)).strip()
    cost = re.sub(r"\) FDA letter (\d{1,2} \w{3} \d{4})", r", FDA warning letter \1)", cost)
    if re.search(r"\$\d", cost):
        return cost.rstrip(".")
    t = re.sub(r'<span class="paid[^"]*">.*?</span>', "", opt_action(g, p, rp, False, pad), flags=re.S)
    t = plain(t).replace("Buy from", "from").replace(" · ", " at ").replace("From", "from").rstrip(".")
    t = re.sub(r" at (\d+ (?:products|creams|serums))", r" across \1", t)
    return t if re.search(r"\$\d", t) else ""


def goal_faq_pairs(g):
    if g["slug"] not in GOAL_FAQ or not g.get("main_query"):
        return []
    mq, opts = mq_cap(g), g["peptides"]
    first = re.split(r"(?<=\.)\s", g["short_answer"], 1)[0]
    pairs = [(f"Which {mq} are there?",
              f"{first} The options on this page: " + "; ".join(f'{p["name"]}, {p["line_one"]}' for p in opts) + ".")]
    groups = {}
    for p in opts:
        groups.setdefault(p["status"], []).append(p["name"])
    pairs.append((f"Are {mq} FDA approved?",
                  " ".join(f"{st}: {and_list(ns)}." for st, ns in groups.items())
                  + (' Each status has its source under "Is it legal today?".' if g.get("legal_section") else "")))
    prices = [(p["name"], goal_price_word(g, p)) for p in opts]
    prices = [(n, w) for n, w in prices if re.search(r"\$\d", w)]
    if prices:
        pairs.append((f"How much do {mq} cost?",
                      " ".join(f"{n}: {w[0].lower() + w[1:]}." for n, w in prices) + f" Prices checked {nice_date(GOAL_CHECKED)}."))
    rx = {}
    for p in opts:
        rx.setdefault(p["rx_word"], []).append(p["name"])
    pairs.append((f"Do I need a prescription for {mq}?",
                  " ".join(f"{w[0].upper() + w[1:]}: {and_list(ns)}." for w, ns in rx.items())))
    return pairs


def goal_faq(g):
    pairs = goal_faq_pairs(g)
    return f'<section class="section goal-sec" id="faq"><div class="wrap">{faq_block(mq_cap(g), pairs, "faq-h", fold=True)}</div></section>' if pairs else ""


def mq_cap(g):
    return FAQ_QUERY.get(g["slug"], g["main_query"])


# Like with like (owner UX audit A26, 3 Nov 2026: a pair compared a pill with an injection): a plan's form from its
# dosage_form, and per clinic the cheapest compounded plan of each form.
PLAN_FORM_WORD = {"injection_vial": "Injection", "pen": "Pen", "tablet": "Pill", "capsule": "Pill", "topical": "Topical",
                  "solution": "Topical", "bundle": "Bundle", "drops": "Drops", "troche": "Troche", "odt": "Dissolving tablet"}
FORM_NOT_STATED = "Form not stated"
# its own name (owner, 3 Nov 2026): plan_form is the goal page filter's "pill"/"shot"; the same name made the later
# definition replace the earlier one
def plan_form_word(r):
    """The form the data names. The data has no membership field: a plan with no form counts as one only when its own name
    says so (Ivim's "Membership and Medication"; owner decision 4 Nov 2026, answer 3 A)."""
    word = PLAN_FORM_WORD.get(r.get("dosage_form") or "")
    return word or ("Membership" if "membership" in (r.get("plan_name") or "").lower() else FORM_NOT_STATED)


KIND_CHIP = {"brand": ("ok", "Brand"), "compounded": ("warn", "Compounded"), "program": ("neutral", "Program"),
             # owner task 2 Nov 2026: "other" is never called compounded, and its label is the plan's form (kind_chip);
             # "generic" (an approved medicine under its own name) renders once the data side sends it
             "generic": ("ok", "Generic"),
             # queue block 30-31 (owner's assistant, 10 Nov 2026): the data's "not_stated" kind (regulatory_group not_stated)
             # is never called compounded or brand; it says the seller does not say
             "not_stated": ("neutral", "Seller does not say")}


def kind_chip(r):
    """(chip class, label) of a plan's kind. Owner decision 4 Nov 2026 (answer 3 A): an "other" plan says only what the
    data names, its form or "Form not stated"."""
    k = plan_kind(r)
    return ("neutral", plan_form_word(r)) if k == "other" else KIND_CHIP[k]


def plan_chip(g, r):
    """What a plan is, as a chip: "Brand, diabetes" (chip-info) for a brand approved for another use (owner answer Q1 a,
    2 Nov 2026: Ozempic is approved for diabetes, not weight loss), else the KIND_CHIP of its kind."""
    use = other_use(g, r)
    chip, label = ("info", f"Brand, {use}") if use else kind_chip(r)
    return f'<span class="chip chip-{chip}">{label}</span>'


def plan_kind(r):
    """"program" for a plan that names no medication, "brand" for branded or oral_branded, "other", "generic" and
    "not_stated" as the data names them, else "compounded"."""
    k = r.get("product_kind")
    if k == "not_stated" and r["substance_slug"]:  # the seller does not say which kind (queue block 31)
        return k
    if k in ("other", "generic"):  # the data's own kind first: Ivim's membership names no medicine and is still "other"
        return k
    if not r["substance_slug"]:
        return "program"
    return "brand" if k in BRANDED else "compounded"


def care_note(r):
    """"incl. $99/mo care" when the price holds a monthly membership (task 33), "all-in" when it adds none, "care fee not known" when the
    data has no fee (owner answer Q3 b, 2 Nov 2026); "plus membership (amount not published)" when the page says a membership
    is needed but not its amount (queue block 48)."""
    fee = r.get("membership_fee_monthly")
    if fee is None and r.get("membership_required"):
        return MEMBERSHIP_UNKNOWN
    return "care fee not known" if fee is None else "all-in" if float(fee) == 0 else f"incl. {usd(fee)}/mo care"


CLINICS_FIRST = 20  # Goal page v2 (goal.md): the first 20 rows at every width, then Show all N
# "Compare any two" (btn-line) under the clinic table and under the sellers table; /compare/ is built when plans or sellers exist
COMPARE_LINK = ('<p class="cmp-link"><a class="btn btn-line" href="/compare/">Compare any two</a></p>'
                if DATA.get("plans") or DATA.get("seller_profiles") else "")
# With JavaScript the clinic table is clipped on phones (CSS hides tr.more under .clip) and "Show all N" opens it; without
# JavaScript every row shows and the button stays hidden.
CLINICS_JS = """<script>(function(){var s=document.getElementById('clinics')||document.querySelector('.pep-sold'),m=s&&s.querySelector('.clinics-more');if(!m)return;
s.classList.add('clip');m.hidden=false;document.getElementById('clinics-all').addEventListener('click',function(){s.classList.remove('clip');m.hidden=true;});})();</script>"""


# Brand names explained once (owner UX audit B23, 3 Nov 2026): a brand our data maps to a substance (approved_drugs:
# brand and substance) gets the substance in brackets at its first mention in a plan table, "Foundayo (orforglipron)".
BRAND_SUB = {}
for _a in APPROVED_DB:
    if _a.get("brand_name") and _a["substance_slug"]:
        BRAND_SUB.setdefault(brand_base(_a["brand_name"]).lower(), _a["substance_slug"])


def explain_brand(plan_name, seen):
    """The plan name with "(substance)" after its brand the first time the brand appears (seen: brands already named)."""
    first = plan_name.split()[0] if plan_name else ""
    slug = BRAND_SUB.get(first.lower())
    if not slug or first.lower() in seen or slug.replace("-", " ") in plan_name.lower():
        return plan_name
    seen.add(first.lower())
    name = next((r["canonical_name"] for r in LEGAL_DB or [] if r["substance_slug"] == slug and r.get("canonical_name")), slug.replace("-", " "))
    name = escape(re.sub(r"\s*\(.*\)", "", name).lower())
    return f"{first} ({name}){plan_name[len(first):]}"


def clinic_row_act(r, placement="clinic table"):
    """A clinic plan's button, every kind (owner answer Q1 a, 3 Nov 2026; for compounded plans owner decision C8, 3 Nov 2026, labelled compounded): btn-action "Visit <Name>" with "Paid link"
    only when the data carries the clinic's paid link, on the plan row or its profile (the paid link rule, pages.md, Buttons;
    owner decision 4 Nov 2026); otherwise btn-wait "See plans" to our clinic page."""
    name, paid = button_name(r["seller_name"]), r.get("paid_url") or PROFILES.get(r["seller_slug"], {}).get("paid_url")
    if paid:
        paid = plan_paid(r["seller_slug"], r, paid)
        return (f'<span class="pick-act"><a class="btn btn-action btn-sm" href="{paid_href(r["seller_slug"], paid)}"{paid_ev(r["seller_slug"], paid, placement, r)}{PAID_ATTRS}>Visit {name}{NEW_TAB}'
                '<span class="paid">Paid link</span></a></span>')
    if r["seller_slug"] not in PROFILES:
        return ""
    return (f'<span class="pick-act"><a class="btn btn-wait btn-sm" href="/sellers/{r["seller_slug"]}/"{plans_ev(r["seller_slug"], r)}>See plans</a></span>')


def plan_name_link(r, text):
    """A plan's name in a price table (seller page "Plans and prices", goal page clinic rows): the clinic's paid link to the
    same /out/ page the row's Visit button uses (the plan deep link where it exists), a plain link in the site's link colour
    with no "Paid link" of its own, the page's Visit carries it (owner, queue block 47, 19 Nov 2026; README rule 6). Its own
    offer page wins where that page is indexed. No paid link, a research-use shop or a closed seller: the name stays text."""
    seller = r["seller_slug"]
    if (seller, r.get("substance_slug")) in OFFER_INDEXED:
        return offer_link(seller, r["substance_slug"], text)
    prof = PROFILES.get(seller) or {}
    paid = r.get("paid_url") or prof.get("paid_url")
    if not paid or seller in SHOPS or prof.get("gone"):
        return text
    paid = plan_paid(seller, r, paid)
    # class "name": the table's plan name size (site.css `.tbl .name`), not the 13px a compact table gives its links
    return (f'<a class="name" href="{paid_href(seller, paid)}"{paid_ev(seller, paid, "plan-name", r)}'
            f'{PAID_ATTRS.replace("sponsored noopener", "sponsored nofollow noopener")}>{text}</a>')


def clinic_section(g, rows, orders=()):
    """"Online clinic prices" (pages.md, Category, weight loss; owner task 2 Nov 2026): one row per plan, cheapest first;
    the clinic in plain text (no link to any clinic site), its FDA letter chip beside the price, and btn-wait "See plans"
    to our clinic page until a paid link exists per seller (clinic_row_act). Stacked cards on phones (bundle.css, Clinic table)."""
    if not rows and not orders:
        return ""
    rows = sorted(rows, key=lambda r: paid_rank(r["seller_slug"]))  # the caller's order (cheapest first) breaks a tie
    newest = max(r["last_seen"] for r in rows) if rows else ""
    trs, named = [], set()
    first_h = first_price_head(rows)
    for i, r in enumerate(rows):
        care = known_care(r)
        # on phones the first CLINICS_FIRST rows show until "Show all N" (owner answer Q2 a, 2 Nov 2026; bundle.css, Clinic table)
        more = ' class="more"' if i >= CLINICS_FIRST else ""
        plan = explain_brand(r["plan_name"], named)
        trs.append(f'<tr{more} data-s="{row_sub(g, r)}"{state_attrs(r["seller_slug"])}><td>{clinic_link(r["seller_slug"], seller_base(r["seller_name"]))}</td><td data-l="Plan"><span class="plan-cut" title="{escape(strip_tags(plan))}">{plan_name_link(r, slash_break(plan))}</span></td>'
                   f'<td>{plan_chip(g, r)}</td>'
                   f'{first_cell(r, first_h)}<td data-l="Per month"><span class="num">{usd(r["price_monthly"])}</span>{plan_letter(r)}{f"<span class=sub>{care}</span>" if care else ""}{covers_note(r)}</td>'
                   # every row: the letter chip by the price, no FDA letter column, "See plans" to our clinic page (owner answers
                   # Q1 a and Q2 b, 3 Nov 2026)
                   f'<td class="act">{clinic_row_act(r)}</td></tr>')
    per_order = order_table("tbl tbl-cards tbl-clinics", (("Clinic", ""), ("Plan", ""), ("What it is", ""), ("Per order", ""), ('<span class="vh">Action</span>', "")),
                            [f'<tr data-s="{row_sub(g, r)}"{state_attrs(r["seller_slug"])}><td>{clinic_link(r["seller_slug"], seller_base(r["seller_name"]))}</td>'
                             f'<td data-l="Plan"><span class="plan-cut" title="{escape(clean(r["plan_name"]))}">{plan_name_link(r, slash_break(escape(clean(r["plan_name"]))))}</span></td>'
                             f'<td>{plan_chip(g, r)}</td><td data-l="Per order">{order_price(r)}{plan_letter(r)}</td><td class="act">{clinic_row_act(r)}</td></tr>'
                             for r in orders]) if orders else ""
    lede = (f'<p>{plural(len(rows), "plan")} at the online clinics we track: clinics with a paid link first, then the most checks, then the lowest price.</p>'
            if rows else "")
    monthly = f"""
    <div class="tbl-wrap"><table class="tbl tbl-cards tbl-clinics">
      <thead><tr><th scope="col">Clinic</th><th scope="col">Plan</th><th scope="col">What it is</th>{f'<th scope="col">{first_h}</th>' if first_h else ""}<th scope="col">{"Then monthly" if first_h else "Per month"}</th><th scope="col"><span class="vh">Action</span></th></tr></thead>
      <tbody>{"".join(trs)}</tbody>
    </table></div>
    {f'<p class="clinics-more" hidden><button type="button" class="btn btn-line" id="clinics-all">Show all {len(rows)}</button></p>{CLINICS_JS}' if len(rows) > CLINICS_FIRST else ""}""" if rows else ""
    foot = f"""
    <p class="small" style="margin-top:16px">Prices are the clinics' published monthly prices on {nice_date(newest)}; "from" prices are the lowest shown. A clinic with an FDA warning letter is still listed; the letter is public record.</p>
    {COMPARE_LINK}""" if rows else ""
    return f"""
<section class="band-2" id="clinics" data-state-root>
  <div class="wrap">
    <div class="sec-hd"><div><h2>Online clinic prices</h2>{lede}</div></div>
    <div class="clinic-filter">{state_filter()}</div>{STATE_N}{monthly}
    {per_order}{foot}
  </div>
</section>"""


def order_cost(r):
    """One order's price with its per-order fee when the data has one."""
    return float(r["price_per_order"]) + float(r.get("fee_per_order") or 0)


# Per-order plans in price tables (design/pages/seller.md, Per-order plans; ODOBRENO DIZAJN - Karlo - 20. 11. 2026 -
# per-order line in plan tables; queue block 51): a second table of the same part under the monthly one, an h3 "Priced
# per order", the same columns with "Per order", cheapest order first; never monthly, no care fee, no "Cheapest elsewhere".
ORDER_H = '<h3 class="h-sources">Priced per order</h3>'


def order_price(r, narrow=False):
    """The price cell: "$299.99 per order", a fee joined to it ("$80 + $54 fee per order"), what one order holds under it.
    narrow: the goal table's price column (150px at 1440, queue block 52) breaks a fee price before "per order"."""
    fee = float(r.get("fee_per_order") or 0)
    price = (f'{usd(r["price_per_order"])} + {usd(fee)} fee{"<br>" if narrow else " "}per order' if fee > 0
             else f'{usd(r["price_per_order"])} per order')
    days = r.get("order_supply_days")
    qty = escape(r.get("order_quantity") or "")
    # the goal table's price column never wraps (site.css .cp-price): a long quantity breaks before its bracket, and the
    # supply goes on its own line, so a 320px phone does not scroll sideways
    if len(qty) > 24 and " (" in qty:
        qty = qty.replace(" (", "<br>(", 1)
    holds = ",<br>".join(x for x in (qty, f"{days}-day supply" if days else "") if x)
    return f'<span class="num">{price}</span>' + (f'<span class="sub">{holds}</span>' if holds else "")


def order_sort(rows):
    return sorted(rows, key=lambda r: (order_cost(r), r["seller_name"], r["plan_name"]))


def order_table(cls, head, trs):
    """The per-order table: the monthly table's part (same classes), marked data-per-order for check-per-order."""
    return (f'{ORDER_H}<div class="tbl-wrap"><table class="{cls}" data-per-order><thead><tr>'
            + "".join(f'<th scope="col"{a}>{h}</th>' for h, a in head) + f'</tr></thead><tbody>{"".join(trs)}</tbody></table></div>')


def seller_order_rows(r):
    return order_sort(p for p in PER_ORDER_PLANS if p["seller_slug"] == r["seller_slug"])


def goal_order_plans(g):
    """A goal's per-order plans: the plans of its clinic_table substances, as table_plans takes the monthly ones; none where
    the goal lists its own clinic_plans (approved medicines)."""
    if clinic_plans(g):
        return []
    subs = (g.get("clinic_table") or {}).get("substances") or []
    return order_sort(r for r in PER_ORDER_PLANS if on_goal(g, r, subs) and r["seller_slug"] in PROFILES)


def table_plans(g):
    """The plans a goal's clinic table lists: its `clinic_plans`, else the plans of its `clinic_table` substances (hair,
    libido, longevity, muscle; owner task 4 Nov 2026: a clinic shows on the goal its plans belong to, from data, no brand named)."""
    subs = (g.get("clinic_table") or {}).get("substances") or []
    return clinic_plans(g) or sorted((r for r in PLANS if on_goal(g, r, subs) and r.get("price_monthly") is not None),
                                     key=lambda r: (float(r["price_monthly"]), r["seller_name"], r["plan_name"]))


def tools_block(g, first_n):
    """The goal's "Tools" block (pages.md, Category; owner answer Q4 a, 4 Nov 2026): what helps but does not prescribe. Name and one
    sentence. A tool has no seller page, so no green button, whatever the data carries (owner task, 5 Nov 2026: a green button only
    where the seller page exists); an entry with `clinic` has that page, so it keeps the button; a row with `needs` shows nothing until the seller's data sets that flag, and a research-use
    shop never shows. Returns the block and its source entries, numbered from first_n."""
    # Drawn only with at least two priced tools in the data for this goal (owner, 5 Nov 2026); otherwise no block and no heading.
    if sum(any(r["seller_slug"] == t["seller_slug"] and r.get("price_monthly") is not None for r in PLANS)
           for t in g.get("tools") or []) < 2:
        return "", ""
    items, srcs = [], []
    for t in g.get("tools") or []:
        slug, prof = t["seller_slug"], TOOL_PROFILES.get(t["seller_slug"]) or {}
        if slug in SHOPS or (t.get("needs") and prof.get(t["needs"]) is not True):
            continue
        line, source, act = t["line"], t["source"], ""
        if t.get("clinic"):  # also a clinic: its cheapest plan comes from the data, and the row keeps the clinic's one button
            plan = min((r for r in PLANS if r["seller_slug"] == slug and r.get("price_monthly")), key=lambda r: r["price_monthly"], default=None)
            if not plan or slug not in PROFILES:
                continue
            line = line.format(plan=f'{plan["plan_name"]} at {usd(plan["price_monthly"])} a month')
            source = source.format(checked=nice_date(plan["observed_at"]))
            act = clinic_button(slug, "See plans", plan=plan, placement="option row")
        n = first_n + len(srcs)
        url = t.get("url")
        where = f': <a href="{url}" rel="nofollow">{url}</a>' if url and "fda.gov" in url else f": {url}" if url else ""
        srcs.append(f'<li value="{n}" id="src-tool-{slug}">{source}{where}</li>')
        name = f'{parts.tile(slug, t["name"], 28, seller=TOOL_LOGOS[slug]) if slug in TOOL_LOGOS else ""}<strong>{t["name"]}</strong>'
        items.append(f'<li class="tool-row"><p>{name}: {line} <a class="ref" href="#src-tool-{slug}" aria-label="Source {n}"><sup>{n}</sup></a></p>{act}</li>')
    if not items:
        return "", ""
    return (f'''<section class="section goal-sec" id="tools">
  <div class="wrap">
    <h2>Tools</h2>
    <ul class="tool-list">{"".join(items)}</ul>
  </div>
</section>''', "".join(srcs))


def plan_form(r):
    """"pill" or "shot" from the plan's dosage form; "" when the data names none or another form (it counts under All only)."""
    f = (r.get("dosage_form") or "").lower()
    return "pill" if f in ("tablet", "capsule", "oral", "odt") else "shot" if f in ("injection_vial", "pen", "injection") else ""


def clinic_order(r):
    """Brand plans first, then compounded, then the rest, each by price (owner task 3 Nov 2026)."""
    k = plan_kind(r)
    return (0 if k in ("brand", "generic") else 1 if k == "compounded" else 2, float(r["price_monthly"]), r["seller_name"], r["plan_name"])



# The clinic filter (pages.md, Category, Clinic prices; the Letters filter parts): kind, form and "No FDA letter" hide rows by
# their data- attributes; the count line says how many show. Without JavaScript the filter stays hidden and every row shows.
CLINIC_FILTER_JS = """<script>
(function(){var s=document.getElementById('clinics'),f=s&&s.querySelector('.clinic-filter');if(!f)return;var
rows=[].slice.call(s.querySelectorAll('tbody tr')),n=document.getElementById('clinic-n'),no=f.querySelector('.year-chip');
function val(g){var on=f.querySelector('[data-g="'+g+'"][aria-pressed="true"]');return on?on.getAttribute('data-v'):'';}
function draw(){var k=val('kind'),fm=val('form'),nl=no.getAttribute('aria-pressed')==='true',i=0;s.classList.remove('clip');
rows.forEach(function(r){var ok=(!k||r.getAttribute('data-k')===k)&&(!fm||r.getAttribute('data-f')===fm)&&(!nl||r.getAttribute('data-l')==='0')&&!r.hasAttribute('data-state-out');
r.hidden=!ok;r.style.opacity=1;if(ok)i++;});n.textContent=i+' of '+rows.length+' plans';var m=s.querySelector('.clinics-more');if(m)m.hidden=true;}
f.hidden=false;f.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;
if(b.classList.contains('year-chip')){b.setAttribute('aria-pressed',b.getAttribute('aria-pressed')==='true'?'false':'true');}
else{f.querySelectorAll('[data-g="'+b.getAttribute('data-g')+'"]').forEach(function(x){x.setAttribute('aria-pressed',x===b?'true':'false');});}draw();});
document.addEventListener('pc-state',draw);})();
</script>"""


def goal_clinic_section(g, rows, orders=()):
    """"Online clinic prices" on a goal page (pages.md, Category, Clinic prices; owner task 3 Nov 2026): brand plans first, then compounded,
    each by price; compact rows: the plan (a brand's substance in brackets at its first mention), its kind chip, the price
    per month with the clinic's FDA letter chip beside it and the care fee, the clinic (our page), and btn-wait "See plans"
    (clinic_row_act). Above it the clinic filter. Stacked cards on phones (bundle.css, Clinic table)."""
    if not rows and not orders:
        return ""
    rows = sorted(rows, key=lambda r: (paid_rank(r["seller_slug"]), clinic_order(r)))
    newest = max(r["last_seen"] for r in rows) if rows else ""
    trs, named = [], set()
    first_h = first_price_head(rows)
    for i, r in enumerate(rows):
        care = known_care(r)
        k = plan_kind(r)
        kind = "brand" if k in ("brand", "generic") else "compounded" if k == "compounded" else "other"
        more = ' class="more"' if i >= CLINICS_FIRST else ""
        plan = explain_brand(r["plan_name"], named)
        trs.append(f'<tr{more} data-s="{row_sub(g, r)}"{state_attrs(r["seller_slug"])} data-k="{kind}" data-f="{plan_form(r)}" data-l="{1 if (r.get("fda_letter_count") or 0) else 0}">'
                   f'<td><span class="cell-pic">{parts.plan_picture(r)}<span class="cp-txt"><span class="name plan-cut" title="{escape(strip_tags(plan))}">{plan_name_link(r, slash_break(plan))}</span>'
                   f'<span class="cp-sub"><span class="cell-pic">{parts.tile(r["seller_slug"], seller_base(r["seller_name"]), 20, seller=PROFILES.get(r["seller_slug"]))}{clinic_link(r["seller_slug"], seller_base(r["seller_name"]), True)}</span>{plan_chip(g, r)}{plan_letter(r)}{covers_note(r)}</span></span></span></td>'
                   f'{first_cell(r, first_h, CP_PRICE)}<td class="cp-price" data-l="Per month"><span class="num">{usd(r["price_monthly"])}</span>{f"<span class=sub>{care}</span>" if care else ""}</td>'
                   f'<td class="act">{clinic_row_act(r)}</td></tr>')
    otrs = []
    for r in orders:
        plan = escape(clean(r["plan_name"]))
        otrs.append(f'<tr data-s="{row_sub(g, r)}"{state_attrs(r["seller_slug"])} data-k="compounded" data-f="{plan_form(r)}" data-l="{1 if (r.get("fda_letter_count") or 0) else 0}">'
                    f'<td><span class="cell-pic">{parts.plan_picture(r)}<span class="cp-txt"><span class="name plan-cut" title="{plan}">{plan_name_link(r, slash_break(plan))}</span>'
                    f'<span class="cp-sub"><span class="cell-pic">{parts.tile(r["seller_slug"], seller_base(r["seller_name"]), 20, seller=PROFILES.get(r["seller_slug"]))}{clinic_link(r["seller_slug"], seller_base(r["seller_name"]), True)}</span>{plan_chip(g, r)}{plan_letter(r)}{covers_note(r)}</span></span></span></td>'
                    f'<td class="cp-price" data-l="Per order">{order_price(r, narrow=True)}</td>'
                    f'<td class="act">{clinic_row_act(r)}</td></tr>')
    per_order = order_table("tbl tbl-compact tbl-cards tbl-clinics", (("Plan and clinic", ""), ("Per order", ' class="cp-price"'), ('<span class="vh">Action</span>', "")), otrs) if otrs else ""
    monthly = f"""<div class="tbl-wrap"><table class="tbl tbl-compact tbl-cards tbl-clinics">
      <thead><tr><th scope="col">Plan and clinic</th>{f'<th scope="col" class="cp-price">{first_h}</th>' if first_h else ""}<th scope="col" class="cp-price">{"Then monthly" if first_h else "Per month"}</th><th scope="col"><span class="vh">Action</span></th></tr></thead>
      <tbody>{"".join(trs)}</tbody>
    </table></div>""" if rows else ""
    foot = f"""<p class="small" style="margin-top:12px">Clinics with a paid link first, then the most checks; then brand plans before compounded, cheapest first. Prices are the clinics' published monthly prices on {nice_date(newest)}. A clinic with an FDA warning letter is still listed; the letter is public record.</p>
    {COMPARE_LINK}""" if rows else ""
    seg = lambda grp, opts: (f'<div class="seg" role="group" aria-label="{grp[1]}">'
                             + "".join(f'<button type="button" class="seg-b" data-g="{grp[0]}" data-v="{v}" data-filter="{grp[0]}" data-value="{v or "all"}" aria-pressed="{"true" if not v else "false"}">{t}</button>'
                                       for v, t in opts) + "</div>")
    filt = (f'<div class="clinic-filter" hidden>{seg(("kind", "Kind of plan"), (("brand", "Brand"), ("compounded", "Compounded"), ("", "All")))}'
            f'{seg(("form", "Form"), (("pill", "Pill"), ("shot", "Shot"), ("", "All")))}'
            '<button type="button" class="year-chip" data-filter="fda_letter" data-value="none" aria-pressed="false">No FDA letter</button>'
            f'{state_filter()}</div>')
    return f"""
<section class="band-2 goal-sec" id="clinics" data-state-root>
  <div class="wrap">
    <h2 class="goal-h2">Online clinic prices</h2>
    <div class="clinic-bar">{filt}<p class="small clinic-n" id="clinic-n" aria-live="polite">{len(rows) + len(otrs)} of {len(rows) + len(otrs)} plans</p></div>{STATE_N}
    {monthly}
    {f'<p class="clinics-more" hidden><button type="button" class="btn btn-line" id="clinics-all">Show all {len(rows)}</button></p>{CLINICS_JS}' if len(rows) > CLINICS_FIRST else ""}
    {per_order}
    {foot}
  </div>
</section>{CLINIC_FILTER_JS}"""


def plan_src(g, r):
    """A plan's footnote on the goal page, when the plan has a numbered source; else ""."""
    try:
        sid, n = plan_ref(g, r)
    except KeyError:
        return ""
    return f'<sup><a class="ref" href="#{sid}" aria-label="Source {n}">{n}</a></sup>'


def card_slug(key):
    return key.lower().replace(" ", "-")


def decide_card(key, name, chips, price, act, pic="", label=None, ink=False):
    # Goal page v2 (goal.md): the Best approved card carries the page's ink button, the Cheapest an outline one; the goal
    # page's first-screen "Peptide" card (`ink`) the same ink button as "Proven alternative" (owner, PR #242, 23 Nov 2026)
    act = re.sub(r'\bbtn-wait\b', "btn-ink" if ink or key == "Best approved" else "btn-line", act, count=1)
    shown = label or {"Best approved": "On prescription"}.get(key, key)  # no "best" outside title and H1 (owner, queue block 35, 20 Nov 2026)
    return (f'<li class="panel-line decide-card" data-card="{card_slug(key)}">{pic}<p class="decide-k">{shown}</p><h2>{name}</h2>'
            f'{f"<span class=chips>{chips}</span>" if chips else ""}<p class="decide-price">{price}</p>{act}</li>')


def decide_cards(g):
    """The goal page's decision cards (pages.md, Category; owner task 3 Nov 2026), in place of the price pad: Best approved,
    Cheapest, No prescription. Every number from data; a card whose data is missing is left out."""
    cards = []
    # Best approved: the FDA-approved option with the most clinics, its cheapest plan that is not compounded; never an option
    # approved for another use (off_goal; queue block 34). A goal's `best_approved` (its substance) names the approved option
    # for the page's own search (/libido/: bremelanotide, Vyleesi, the one approved for low desire), with or without a plan.
    best = None
    named = next((p for p in g["peptides"] if g.get("best_approved") and p.get("substance") == g["best_approved"]
                  and approved_row(p) and not off_goal(p)), None)
    if named and not row_plan(g, named):
        on_page = named["substance"] in PEPTIDE_SLUGS
        page, label = (f'/peptides/{named["substance"]}/', "FDA status and sources") if on_page else ("/learn/", "Read the guides")
        cards.append(decide_card("Best approved", named["name"], status_chip(named) + np_chip(named), no_listing_text(named),
                                 f'<span class="pick-act"><a class="btn btn-wait btn-sm" href="{page}" data-card="{card_slug("Best approved")}">{label}</a></span>',
                                 option_picture(named, None)))
    for p in g["peptides"]:
        if not (approved_row(p) and p.get("top_pick", True) and needs_rx(p) is not False) or off_goal(p) or cards:
            continue
        if named and p is not named:
            continue
        rp = row_plan(g, p)
        if not rp or rp.get("product_kind") == "compounded":
            continue
        n = plan_clinics(g, p, rp)
        if not best or (n, -float(rp["price_monthly"])) > (best[2], -float(best[1]["price_monthly"])):
            best = (p, rp, n)
    if best:
        p, rp, n = best
        name = seller_base(rp["seller_name"])
        cards.append(decide_card("Best approved", p["name"], status_chip(p) + np_chip(p),
                                 f'At online clinics{plan_src(g, rp)}',
                                 clinic_open(g, p, rp), option_picture(p, rp)))
    # Cheapest: the lowest monthly price among the goal's plans, labelled with its kind
    # (queue block 34: the cheapest plan an option for the page's goal opens; a plan only an off-goal row opens, the Ozempic pill on
    # /weight-loss/pills/, stays in its row and the table; its chip says what the plan is: "Generic" for a generic, not "Brand")
    fit = [x for x in sorted(g["peptides"], key=lambda x: x.get("plan_kind") != "compounded") if not off_goal(x)]
    c = next((r for r in goal_plans(g) if any(any(o is r for o in option_plans(g, x)) for x in fit)), None)
    if c and not (best and c is best[1]):
        name = seller_base(c["seller_name"])
        k = plan_kind(c)
        chip = '<span class="chip chip-warn">Compounded, not FDA approved</span>' if k == "compounded" else plan_chip(g, c)
        opens = next((b for b in (clinic_open(g, x, None, c) for x in fit if any(r is c for r in option_plans(g, x))) if b), "")
        if opens:  # a plan no option row opens (compounded sermorelin on /muscle/) stays in the clinic table, without a card
            cards.append(decide_card("Cheapest", clean(c["plan_name"]), chip,
                                     f'At {name}{plan_src(g, c)}{plan_letter(c)}',
                                     opens, parts.plan_picture(c)))
    # No prescription: the over-the-counter or cosmetic option; a goal without one, its research-use option
    otc = next((p for p in g["peptides"] if approved_row(p) and needs_rx(p) is False), None)
    cos = next((p for p in g["peptides"] if is_cosmetic(p)), None)
    if otc:
        rp = row_plan(g, otc)
        if rp:
            name = seller_base(rp["seller_name"])
            cards.append(decide_card("No prescription", otc["name"], status_chip(otc) + np_chip(otc),
                                     f'Sold without a prescription{plan_src(g, rp)}{plan_letter(rp)}',
                                     clinic_open(g, otc, rp), option_picture(otc, rp)))
        else:
            # no plan that fits a medicine sold without a prescription: its checked price and the row's own text, never a clinic's plan
            pad = opt_price(otc, g["slug"])
            if pad:
                on_page = otc.get("substance") in PEPTIDE_SLUGS
                page = f'/peptides/{otc["substance"]}/' if on_page else "/learn/"
                label = "FDA status and sources" if on_page else "Read the guides"
                price = re.search(r"from (\$[\d.,]+/mo)", pad).group(1)
                cards.append(decide_card("No prescription", otc["name"], status_chip(otc) + np_chip(otc),
                                         f'<strong>From {price}</strong>{re.search(r"<sup>.*</sup>", pad).group(0)}',
                                         # the card's one button (tools/check.py) goes to our own page on the medicine, or the goal's guide
                                         f'<span class="pick-act"><a class="btn btn-wait btn-sm" href="{page}" data-card="{card_slug("No prescription")}">{label}</a>'
                                         f'<span class="paid">{no_listing_text(otc)}</span></span>',
                                         option_picture(otc, None)))
    elif cos:
        if has_window(cos) and window_kind(cos) in COSMETIC_KINDS:
            low, n = window_low(cos)
            what = cosmetic_word(cos)
            if low is not None:
                cards.append(decide_card("No prescription", cos["name"], status_chip(cos),
                                         f'<strong>From {money(low)} a {"bottle" if what == "serum" else "product"}</strong>, {plural(n, "shop")}',
                                         f'<span class="pick-act">{sellers_button(cos, False, f"Compare {plural(n, what)}", "btn-wait")}</span>', parts.thumb("serum-dropper")))
    else:
        # a row sold only for research use first: sermorelin has a shop window too, but clinics prescribe it (owner answer
        # 9 Nov 2026, /muscle/), so the card names it only when no research-use-only row has a window
        rus = [p for p in g["peptides"] if has_window(p) and window_kind(p) == "research"]
        ru = next((p for p in rus if p.get("rx_word") == "research use only"), rus[0] if rus else None)
        if ru:
            low, n = window_low(ru)
            if low is not None:
                cards.append(decide_card("No prescription", ru["name"], status_chip(ru),
                                         f'Research-use only, not approved. <strong>From {per_mg(low)}/mg at {plural(n, "shop")}</strong>',
                                         f'<span class="pick-act">{sellers_button(ru, False, kind="btn-wait")}<span class="paid">Our checks, no shop links</span></span>', parts.thumb("vial-research")))
    return f'<ul class="decide">{"".join(cards)}</ul>' if cards else ""


# Goal pages, first screen peptide-first (owner chose option B, 21 Nov 2026; queue block 38, wave 1): a lede that answers
# the search peptide-first, and two cards, "Peptide" and "Proven alternative". Tier 1 text: each lede waits for the owner's
# ODOBRENO SEO at the PR. The old first two sentences move to "Is it legal today?" (nothing deleted). The second item is the
# goal's peptide for its card (substance slug or the row's name); None: no peptide card.
HERO_FIRST = {
    "hair": ("ghk-cu", "No peptide is FDA approved for hair loss. The peptide with the most evidence is GHK-Cu, a cosmetic copper "
             "peptide scalp serum, backed by lab studies, not large trials in people. The FDA-approved options are finasteride and "
             "minoxidil, which are not peptides."),
    "skin": ("ghk-cu", "No peptide is FDA approved for skin aging. Peptide creams and serums, like GHK-Cu, Matrixyl and Argireline, "
             "are cosmetics: legal to sell without approval, judged on small studies of their own. The FDA-approved option for fine "
             "wrinkles is tretinoin, on prescription, which is not a peptide."),
    "weight-loss": ("semaglutide", "Three peptides are FDA approved for weight management, all on prescription: semaglutide (Wegovy), "
                    "tirzepatide (Zepbound) and liraglutide (Saxenda). Online clinics also sell compounded copies, cheaper and not "
                    "checked by the FDA batch by batch. The approved options that are not peptides are pills: orforglipron (Foundayo), "
                    "naltrexone-bupropion (Contrave) and orlistat (Alli)."),
    "muscle": ("sermorelin", "No peptide is FDA approved for building muscle. Online clinics prescribe sermorelin, whose approved "
               "product left the market years ago, and tesamorelin is approved for one use only, belly fat in people with HIV. The "
               "FDA-approved option is testosterone (TRT), only for men with low testosterone from a medical condition; it is a "
               "hormone, not a peptide."),
    "recovery": ("bpc-157", "No peptide is FDA approved for healing or joints. BPC-157 and TB-500 are the peptides sold for it, with "
                 "animal studies only; in July 2026 the FDA proposed keeping both off the pharmacy compounding list. Since 30 Oct 2026 "
                 "an HHS policy lets licensed pharmacies compound them under conditions, which is not FDA approval."),
    "libido": ("bremelanotide", "One peptide is FDA approved for low desire: bremelanotide, sold as Vyleesi, for premenopausal women, "
               "on prescription. PT-141 and melanotan II sold online are not approved products. For erections, sildenafil and "
               "tadalafil are FDA-approved pills, and flibanserin (Addyi) is an approved pill for low desire; none of them is a peptide."),
    "longevity": ("epitalon", "No peptide is FDA approved for longevity or aging. Epitalon and MOTS-c are the peptides sold for it; in "
                  "July 2026 the FDA proposed keeping both off the pharmacy compounding list, and since 30 Oct 2026 an HHS policy lets "
                  "licensed pharmacies compound them under conditions. NAD+, sold at clinics as shots and drips, is not a peptide and "
                  "not FDA approved."),
    "menopause": (None, "No peptide is FDA approved for menopause symptoms, and none on our lists is sold for them. The FDA-approved "
                  "options are estradiol, alone or with progesterone, and one non-hormonal pill, fezolinetant (Veozah); none of them "
                  "is a peptide."),
    "growth-hormone": ("tesamorelin", "Tesamorelin (Egrifta) is the growth hormone peptide with FDA approval, only to reduce belly fat "
                       "in adults with HIV and lipodystrophy. CJC-1295, ipamorelin and IGF-1 LR3 sold online are not approved, and "
                       "sermorelin's approved product left the market years ago, though online clinics prescribe it. Growth hormone "
                       "itself (somatropin) is FDA approved, mainly for children and adults with growth hormone deficiency."),
    "sleep": ("dsip", "No peptide is FDA approved for sleep. DSIP (delta sleep-inducing peptide) is the peptide sold for it; its trials "
              "in people are small and from the 1980s. Its nomination for pharmacy compounding was withdrawn, and the FDA says it lacks "
              "the safety information to know whether it would cause harm."),
    "energy": ("mots-c", "No peptide is FDA approved for energy. MOTS-c is the peptide sold for it, tested in animals only; since "
               "30 Oct 2026 an HHS policy lets licensed pharmacies compound it under conditions, which is not FDA approval. NAD+ and "
               "sermorelin are sold for energy at clinics without approval for it, and NAD+ is not a peptide."),
    "testosterone": ("hCG (Pregnyl, Novarel)", "hCG, a peptide hormone sold as Pregnyl and Novarel, is FDA approved for some men whose "
                     "low testosterone comes from the pituitary. Gonadorelin and kisspeptin-10 sold online to raise testosterone have no "
                     "approved product on the market. Testosterone itself (TRT) is FDA approved, on prescription, only for men with low "
                     "testosterone from a medical condition; it is a hormone, not a peptide."),
}


def hero_peptide_card(g, key):
    """Card 1, "Peptide" (queue block 38): the goal's peptide, its status, then its legal option from data: an approved
    peptide's clinic plans (its button as today); else a cosmetic product's lowest price and the clinic plan from
    site.legal_alternatives with its one button ("Visit <clinic>" and "Paid link" when the clinic pays us, else our page);
    an approved drug with no plan; none: "No legal option for use in people yet" and no button."""
    p = next((x for x in g["peptides"] if not is_not_peptide(x) and (x.get("substance") == key or x["name"] == key)), None)
    if not p:
        return ""
    rp = row_plan(g, p)
    if approved_row(p) and rp and rp.get("product_kind") != "compounded":
        return decide_card("Peptide", p["name"], status_chip(p), f'At online clinics{plan_src(g, rp)}', clinic_open(g, p, rp),
                           option_picture(p, rp), ink=True)
    lines, act = [], ""
    if has_window(p) and window_kind(p) in COSMETIC_KINDS:
        low, n = window_low(p)
        if low is not None:
            lines.append(f'<strong>{cosmetic_word(p).capitalize()} from {usd(low)}</strong> at {plural(n, "shop")}')
    la = LEGAL_ALTERNATIVES.get(p.get("substance") or "")
    if la and la.get("option_kind") != "fda_approved_drug" and la.get("lowest_monthly") is not None and la.get("seller_slug"):
        lines.append(f'On prescription from <strong>{usd(la["lowest_monthly"])}/mo</strong> at '
                     f'{clinic_link(la["seller_slug"], seller_base(la.get("seller_name") or ""), True)}')
        act = clinic_button(la["seller_slug"], "See plans", placement="decision card")
    elif la and la.get("option_kind") == "fda_approved_drug":
        brand = clean(la.get("option_name") or "")
        lines.append(f'FDA approved as {escape(brand.title() if brand.isupper() else brand)}, on prescription')
    if p.get("substance") in PEPTIDE_SLUGS and not act:
        act = f'<span class="pick-act"><a class="btn btn-wait btn-sm" href="/peptides/{p["substance"]}/">FDA status and sources</a></span>'
    if approved_row(p) and not lines:  # an approved peptide with no plan in our data (hCG): its own row's text
        lines.append(no_listing_text(p))
    elif not (la and (la.get("lowest_monthly") is not None or la.get("option_kind") == "fda_approved_drug")):
        lines.append(f'<span class="ru-none">{NO_LEGAL_OPTION}</span>')
        act = ""
    return decide_card("Peptide", p["name"], status_chip(p), " · ".join(lines), act, option_picture(p, rp), ink=True)


def hero_alt_card(g):
    """Card 2, "Proven alternative" (queue block 38): the FDA-approved option that is not a peptide, the one with the most
    clinics on its own plan, with the "Not a peptide" pill and today's button."""
    alts = [p for p in g["peptides"] if approved_row(p) and is_not_peptide(p) and not off_goal(p)]
    if not alts:
        return ""
    def reach(p):
        rp = row_plan(g, p)
        return (plan_clinics(g, p, rp) if rp and rp.get("product_kind") != "compounded" else -1)
    p = max(alts, key=reach)
    rp = row_plan(g, p)
    if rp and rp.get("product_kind") != "compounded":
        return decide_card("Best approved", p["name"], status_chip(p) + np_chip(p), f'At online clinics{plan_src(g, rp)}',
                           clinic_open(g, p, rp), option_picture(p, rp), label="Proven alternative")
    on_page = p.get("substance") in PEPTIDE_SLUGS
    page, label = (f'/peptides/{p["substance"]}/', "FDA status and sources") if on_page else ("/learn/", "Read the guides")
    return decide_card("Best approved", p["name"], status_chip(p) + np_chip(p), no_listing_text(p),
                       f'<span class="pick-act"><a class="btn btn-wait btn-sm" href="{page}">{label}</a></span>',
                       option_picture(p, None), label="Proven alternative")


def hero_cards(g):
    cards = hero_peptide_card(g, HERO_FIRST[g["slug"]][0]) + hero_alt_card(g)
    return f'<ul class="decide hero-cards">{cards}</ul>' if cards else ""


def intro_split(text):
    """The intro's first two sentences for the first screen, the rest for "Is it legal today?" (owner task 3 Nov 2026:
    nothing deleted, only moved)."""
    parts = re.split(r"(?<=\.)\s+(?=[A-Z])", text.strip())
    return " ".join(parts[:2]), " ".join(parts[2:])


# The legal accordion opens on a #legal link (the Compare heading's "Is it legal today?") and for print.
LEGAL_ACC_JS = """<script>
(function(){var d=document.getElementById('legal-acc');if(!d)return;function o(){if(location.hash==='#legal')d.open=true;}
o();window.addEventListener('hashchange',o);window.addEventListener('beforeprint',function(){d.open=true;});})();
</script>"""


def category_body(g):
    """The goal page (pages.md, Category; owner task 3 Nov 2026, UX audit 11.2 and 12): the first screen decides (H1, the
    intro's first two sentences, three decision cards), the option rows follow, then the clinic prices, then the reference
    material: "Is it legal today?" as an accordion, the goals strip, "What to do next" and the sources. The old "Every option,
    side by side" table is gone; its facts the rows did not show are in the opened rows (opt_facts)."""
    srcs = "".join(f'<li id="src-{s["n"]}">{s["text"]}: <a href="{s["url"]}" rel="nofollow">{s["url"]}</a></li>' for s in g.get("sources", []))
    opt_html = grouped_rows(g, option_rows(g))
    instead = approved_instead(g)
    lead, moved = intro_split(g["short_answer"])
    hero = g["slug"] in HERO_FIRST
    if hero:  # queue block 38: the new lede on the first screen, the old first sentences move to "Is it legal today?"
        lead, moved = HERO_FIRST[g["slug"]][1], g["short_answer"].strip()
    subs = {x for p in g["peptides"] for x in subs_of(p)}
    legal, legal_checked = legal_rows(subs) if g.get("legal_section") else ([], "")
    legal_html = f"""
<section class="section goal-sec" id="legal">
  <div class="wrap">
    <details class="legal-acc" id="legal-acc"><summary><h2>Is it legal today?</h2><span class="stamp">FDA status checked {legal_checked}</span></summary>
    <div class="legal-acc-in">
      {f"<p>{moved}</p>" if moved else ""}
      <p class="small">FDA status of the {g.get("legal_noun", "peptide")}s on this page, each with its source.</p>
      <div class="tbl-wrap"><table class="tbl tbl-legal">
        <thead><tr><th scope="col">{g.get("legal_noun", "peptide").capitalize()}</th><th scope="col">Status</th><th scope="col">What that means</th></tr></thead>
        <tbody>{"".join(legal)}</tbody>
      </table></div>
      <p class="small" style="margin-top:12px">{g.get("legal_note", LEGAL_NOTE)} {ALL_SUBSTANCES}</p>
    </div></details>
  </div>
</section>{LEGAL_ACC_JS}""" if legal else (f'<section class="section goal-sec"><div class="wrap"><p>{moved}</p></div></section>' if moved else "")
    plans = table_plans(g)
    cards = hero_cards(g) if hero else decide_cards(g)
    own = {f'src-{s["n"]}' for s in g.get("sources", [])}
    srcs += page_sources(opt_html + legal_html + cards, own)
    if plans or goal_plans(g):
        # no link to any clinic site on a page with clinic plans: the plan sources show their address as plain text
        srcs = re.sub(r'(<li value="\d+" id="src-plan-[^"]+">.*?)<a href="([^"]+)" rel="nofollow">\2</a>', r"\1\2", srcs)
    tools_html, tool_srcs = tools_block(g, max([int(x) for x in re.findall(r'<li value="(\d+)"', srcs)] + [len(re.findall(r"<li", srcs))]) + 1)
    srcs += tool_srcs
    sources_html = f"""<section class="section" id="sources">
  <div class="wrap">
    <h2 class="h-sources">Sources</h2>
    <ol class="small sources" style="padding-left:1.2em">{srcs}</ol>
  </div>
</section>""" if srcs else ""
    windows = "".join({window_key(p): seller_window(p) for p in g["peptides"] if has_window(p)}.values())
    return f"""
<section class="hero hero-goal goal-first">
  <div class="wrap">
    <div class="goal-top"><div>
    <h1>{g["h1"]}</h1>
    {author_line(GOAL_CHECKED)}{SOURCE_LINE}
    <p class="intro{" intro-wide" if hero else ""}">{lead}</p>{cards if hero else ""}
    </div><div class="goal-panel goal-c-{g.get("panel", g["slug"])}">{parts.goal_photo(g.get("panel", g["slug"]), 120)}</div></div>
    {"" if hero else cards}
  </div>
</section>
<section class="goal-sec goal-opts">
  <div class="wrap">
    <div class="chooser flow flow-solo">
      <div class="flow-hd fh-compare"><h2>Compare the options</h2><a class="step-legal" href="{"#legal" if legal else "/#legal"}"><strong>Is it legal today?</strong></a></div>
      <div class="flow-compare"><div class="step-panel"><p class="goal-for">{g["for"]}</p><ul class="opts">{opt_html}</ul>{instead}{narrower(g)}</div></div>
    </div>
  </div>
</section>{goal_clinic_section(g, plans, goal_order_plans(g))}{tools_html}{legal_html}{goal_faq(g)}
<!--next:{g["slug"]}-->
{sources_html}
<div class="wrap sellers-all">{windows}</div>
{SELLERS_JS}
"""


# Seller pages (pages.md, Sellers and Seller; owner task, phase 4d, 2 Nov 2026): /sellers/ lists every seller in
# site.seller_profile; /sellers/<slug>/ is one seller's profile. Built only from `seller_profiles` (never drawn empty).
# Nothing on them links to a seller's site (tools/check.py enforces it); every sentence comes from a field, and a missing
# field drops its sentence.
SELLER_SUBS = {}
for _r in DATA.get("seller_substances") or []:
    SELLER_SUBS.setdefault(_r["seller_slug"], []).append(_r)
SELLER_LETTERS = {}
for _r in DATA.get("seller_letters") or []:
    if _r.get("match_kind") == "domain_or_address":  # a name-only match is left out, as on Home's letters
        SELLER_LETTERS.setdefault(_r["seller_slug"], []).append(_r)
# seller_kind in plain words: in the short answer, in the index's Kind column, and the line under the check card
KIND_WORDS = {"S1_RUO": ("research-use peptide shop", "Research-use shop", "Research-use seller. We do not link to it."),
              "S4_SUPPLEMENT_COSMETIC": ("supplement and cosmetics shop", "Supplement and cosmetics shop",
                                         "Supplement and cosmetics seller. We do not link to it.")}
STATES = dict(x.split(":") for x in (
    "AL:Alabama AK:Alaska AZ:Arizona AR:Arkansas CA:California CO:Colorado CT:Connecticut DE:Delaware DC:Washington, DC "
    "FL:Florida GA:Georgia HI:Hawaii ID:Idaho IL:Illinois IN:Indiana IA:Iowa KS:Kansas KY:Kentucky LA:Louisiana ME:Maine "
    "MD:Maryland MA:Massachusetts MI:Michigan MN:Minnesota MS:Mississippi MO:Missouri MT:Montana NE:Nebraska NV:Nevada "
    "NH:New_Hampshire NJ:New_Jersey NM:New_Mexico NY:New_York NC:North_Carolina ND:North_Dakota OH:Ohio OK:Oklahoma "
    "OR:Oregon PA:Pennsylvania RI:Rhode_Island SC:South_Carolina SD:South_Dakota TN:Tennessee TX:Texas UT:Utah "
    "VT:Vermont VA:Virginia WA:Washington WV:West_Virginia WI:Wisconsin WY:Wyoming").replace("Washington, DC", "Washington,_DC").split())
STATES = {k: v.replace("_", " ") for k, v in STATES.items()}
EVIDENCE_WORDS = {"registry": "state registry", "fda_letter": "named in an FDA letter", "site": "the seller's own pages"}
SELLERS_FIRST = 25


def shown_company(r):
    """A company name we show: one from a state registry or an FDA letter, never one read off the seller's own pages."""
    return bool(r.get("entity_name")) and r.get("entity_evidence") in ("registry", "fda_letter")


def kind_words(r):
    k = r.get("seller_kind") or ""
    if k in KIND_WORDS:
        return KIND_WORDS[k]
    if "CLINIC" in k or "TELEHEALTH" in k:
        return ("online clinic", "Online clinic", "")
    if "PHARMACY" in k:
        return ("pharmacy", "Pharmacy", "Pharmacy. We do not link to it.")
    return ("seller", "Seller", "We do not link to it.")


def is_clinic(r):
    return kind_words(r)[0] == "online clinic"



def per_mg_range(lo, hi):
    if lo is None:
        return "unknown"
    return per_mg(lo) if hi is None or per_mg(lo) == per_mg(hi) else f"{per_mg(lo)} to {per_mg(hi)}"


def sub_label(slug):
    """A substance's own name (not an option's): the database's name for it, else the "Is it legal today?" row for it
    alone, else the slug in readable case."""
    db = next((r["canonical_name"] for r in LEGAL_DB or [] if r["substance_slug"] == slug), None)
    row = next((r["peptide"] for r in LEGAL["rows"] if r.get("substances") == [slug]), None)
    if db or row:
        return db or row
    parts = [p.upper() if (any(c.isdigit() for c in p) or len(p) <= 3) else p for p in slug.split("-")]
    return "-".join(parts)[:1].upper() + "-".join(parts)[1:]


# a substance links to the first goal page whose options carry it
SUB_GOAL = {}
for _g in ALL_GOALS:
    if _g.get("page"):
        for _p in _g["peptides"]:
            for _s in subs_of(_p):
                SUB_GOAL.setdefault(_s, _g)


def newest_letter(r):
    return max((x["letter_date"] for x in SELLER_LETTERS.get(r["seller_slug"], [])), default=r.get("last_fda_letter_date"))


def short_answer(r):
    """The short answer (pages.md, Seller; Tier 1 template): one sentence per field, a missing field drops its sentence."""
    name, (kind, _, _) = seller_name(r), kind_words(r)
    state = STATES.get(r.get("entity_state") or "") if shown_company(r) else ""  # the state of a company we show
    out = [f"{name} is a {kind}{' in ' + state if state else ''}."]
    if r.get("product_count") is not None and r.get("substance_count") is not None:
        # no "prices from" under $0.01/mg: those minimums are data errors until the database fixes them (owner answer Q6 a)
        low = r.get("price_per_mg_min")
        price = f"; prices from {per_mg(low)}/mg" if low is not None and low >= 0.01 else ""
        out.append(f"It lists {plural(r['product_count'], 'product')} across {plural(r['substance_count'], 'substance')}{price}.")
    if r.get("score_lab_testing") and r.get("coa_count") and r.get("newest_coa_date"):
        out.append(f"Lab reports: {r['coa_count']}, the newest dated {nice_date(r['newest_coa_date'])}.")
    elif r.get("score_lab_testing") is not None:
        out.append("No lab reports found in the last 12 months.")
    n = r.get("fda_letter_count")
    if n == 0:
        out.append("No FDA warning letter.")
    elif n:
        out.append(f"{plural(n, 'FDA warning letter')}, the newest on {nice_date(newest_letter(r))}.")
    # "Registered company" only with a registry match; a name from an FDA letter says so; a name from the seller's own
    # pages is not shown (owner answer Q4 a, 2 Nov 2026)
    state = STATES.get(r.get("entity_state") or "")
    if shown_company(r) and r.get("entity_evidence") == "registry":
        out.append(end_dot(f"Registered company: {clean(r['entity_name'])}{' (' + state + ')' if state else ''}"))
    elif shown_company(r) and r.get("entity_evidence") == "fda_letter":
        out.append(end_dot(f"Company named in an FDA letter: {clean(r['entity_name'])}"))
    else:
        out.append("No registered company found.")
    return out


# Rule 8 (CLAUDE.md): pages with Search Console impressions keep their live title and H1 (data/rule8.json, owner task 7 Nov 2026).
RULE8 = json.loads((Path(__file__).parent / "data" / "rule8.json").read_text(encoding="utf-8"))["pages"] if (Path(__file__).parent / "data" / "rule8.json").exists() else {}


def seller_title(r):
    """Title (Tier 1): the full pattern, shortened step by step to the 60 characters tools/check.py allows, always ending in
    "| Peptide Chooser" (owner queue block 5, round a, 7 Nov 2026): the middle words shorten, the brand stays."""
    if r["seller_slug"] in REVIEW_DESC or r["seller_slug"] in REVIEW_TITLE_ONLY:
        n = search_name(r)
        t = f"{n} reviews {SEO_YEAR}: is it legit? Prices and FDA checks"
        return t if len(t) <= 60 else f"{n} reviews {SEO_YEAR}: is it legit?"
    kept = RULE8.get(f'/sellers/{r["seller_slug"]}/')
    if kept:
        return kept["title"]
    if r.get("gone"):
        return gone_title(r)
    # one pattern for every seller page (queue block 39; Sheet rows 569 and 582): the name first, then "review <year>: is it
    # legit?", the middle words dropped first when the title runs over 60 characters, then the year; the brand stays
    end, n = " | Peptide Chooser", search_name(r)
    mid = "Prices, FDA check" if r["seller_slug"] in CLINIC_PROFILES else "Prices, lab reports"
    # "reviews", as the title rule allows it (ODOBRENO PRAVILA - Karlo - 14. 11. 2026 - legit in seller titles; tools/check.py)
    tries = [f"{n} reviews {SEO_YEAR}: is it legit? {mid}{end}", f"{n} reviews {SEO_YEAR}: is it legit?{end}",
             f"{n} reviews {SEO_YEAR}: is it legit?", f"{n} review{end}"]
    return next((t for t in tries if len(t) <= 60), f"{n} review")


def gone_title(r):
    """A seller no longer in our data keeps the title its page had while it was tracked. The live pages come from the preview
    layer's base (tools/preview_layer/base.py), so this is that build's pattern, not the one above: a shop that locks its
    catalog, or opens it again, must not change its title, which stops the whole deploy at the Tier 1 guard (28 Dec 2026)."""
    name, end = seller_name(r), " | Peptide Chooser"
    if r["seller_slug"] in CLINIC_PROFILES:
        base = re.sub(r"\s*\(.*\)", "", name).strip()
        tries = [f"{n} review{w}{end}" for n in dict.fromkeys((name, base))
                 for w in (": plans, prices and checks", ": plans, prices, checks", ": plans and prices", "")]
        return next((t for t in tries if len(t) <= 60), f"{base} review")
    tries = [f"{name} review{w}{end}" for w in (": prices, lab reports, FDA letters", ": prices, lab reports", ": lab reports", "")]
    return next((t for t in tries if len(t) <= 60), f"{name} review")


# Affiliate clinics people search as "<brand> reviews" and "is <brand> legit" (owner, ODOBRENO SEO - Karlo - 14. 11. 2026 -
# block 30): the title "<Name> reviews <year>: is it legit? Prices and FDA checks" and the approved description per clinic.
# Each description is fixed words with the facts filled in from data at build time; a missing fact or a text over 160
# characters falls back to clinic_description. tools/check.py allows "legit" in these titles (w1 block 9).
# Title only, no new description (ODOBRENO SEO - Karlo - 14. 11. 2026 - block 30: "Shed (formerly ShedRx) reviews 2026:
# is it legit?" once the database carries the name, done in PR #203).
REVIEW_TITLE_ONLY = {"shedrx"}
REVIEW_DESC = {
    "wellmedr": "{name} prescribes {subs} online. {letter}; {checks} of our checks met. See its plans and every check.",
    "direct-meds": "{name} prescribes {subs} online: {plans}. {letter}. See the plans and our {out} checks.",
    "coreage-rx": "{name} prescribes {subs} online: {plans}. {letter}; {checks} of our checks met. See every plan and check.",
    "embody": "{name} prescribes {subs} online: {plans}. {letter}; {checks} of our checks met. See the plans and checks.",
    "wisp": "{name} prescribes {subs} online: {plans}. {letter}; {checks} of our checks met. See the plan, the care fee and every check.",
    "bmimd": "{name} prescribes {subs} online: {plans}. {letter}; {checks} of our checks met. See every plan and what we could not check.",
    "curex": "{name} prescribes {subs} online: {plans}, {care}. {letter}; {checks} of our checks met. See the details.",
    "peter-md": "{name} prescribes {subs} online: {plans}. {letter}; {checks} of our checks met. See every plan and what we could not check.",
    "skinnyrx": "{name} prescribes {subs} online: {plans}, {care}. {letter}; {checks} of our checks met.",
}
# The clinic's own new brand, said once in its short answer (owner, block 30). Empty since the database carries the new
# name itself ("welludr (formerly WellMedr)", 18 Nov 2026), which would say it twice.
BRAND_NOW = {}
# Rule 8 (CLAUDE.md): a page Google already shows keeps its title and H1. The name people search stays in those two when
# the database renames the clinic (owner queue block W3-WELLMEDR, 18 Nov 2026: /sellers/wellmedr/ has impressions).
SEARCH_NAME = {"wellmedr": "WellMedr"}


def search_name(r):
    """The name in the seller page's title and H1: the searched name when rule 8 keeps it, else the page's name."""
    return SEARCH_NAME.get(r["seller_slug"]) or seller_base(seller_name(r))


def review_description(r):
    t = REVIEW_DESC.get(r["seller_slug"])
    plans = clinic_plan_rows(r)
    if not t or not plans or not r.get("score_checked_on") or r.get("fda_letter_count") is None:
        return None
    subs = sorted({sub_label(p["substance_slug"]).lower() for p in plans if p["substance_slug"]})
    if not subs:
        return None
    n = r["fda_letter_count"]
    fee = plans[0].get("membership_fee_monthly")
    d = t.format(
        name=seller_name(r),
        subs=and_list(subs) if len(subs) <= 2 else f"{len(subs)} medicines",
        plans=(f"1 plan at {usd(plans[0]['price_monthly'])}/mo" if len(plans) == 1
               else f"{len(plans)} plans from {usd(plans[0]['price_monthly'])}/mo"),
        care="care fee not known" if fee is None else "care included" if float(fee) == 0 else f"{usd(fee)}/mo care included",  # owner Q5 A, 6 Dec 2026: $0 means the plan price includes care
        letter=("No FDA warning letter" if not n else f"1 FDA warning letter ({nice_date(newest_letter(r))})" if n == 1
                else f"{n} FDA warning letters (newest {nice_date(newest_letter(r))})"),
        checks=f"{score_of(r)} of {out_of(r)}", out=out_of(r))
    return d if len(d) <= 160 else None


def clinic_description(r):
    """Clinic meta description (owner task 2 Nov 2026: 150 to 160 characters), from data. Facts in a fixed order (the
    clinic and every medicine it prescribes, the lowest monthly price with its care fee, the FDA letters, the check date,
    the tracking date); the first version from 150 to 160 characters wins, trying the clinic's short name and "N medicines"
    before dropping facts from the end. Never a partial list of medicines."""
    rd = review_description(r)
    if rd:
        return rd
    plans, base = clinic_plan_rows(r), seller_base(seller_name(r))
    subs = sorted({sub_label(p["substance_slug"]) for p in plans if p["substance_slug"]}, key=str.lower)
    n = r.get("fda_letter_count") or 0
    letters = "No FDA warning letter." if not n else f"{plural(n, 'FDA warning letter')}, the newest {nice_date(newest_letter(r))}."
    fee = plans[0].get("membership_fee_monthly") if plans else None
    care = "care fee not known" if fee is None else "care included" if float(fee) == 0 else f"{usd(fee)}/mo care included"  # owner Q5 A, 6 Dec 2026: $0 means the plan price includes care
    price = f"{plural(len(plans), 'plan')} from {usd(plans[0]['price_monthly'])}/mo, {care}." if plans else ""
    on = nice_date(r["score_checked_on"]) if r.get("score_checked_on") else ""
    score = f"{score_of(r)} of {out_of(r)} checks met on {on}." if on else ""
    checked = f"{score_of(r)} of {out_of(r)} checks met." if on else ""
    since = f"Tracked since {nice_date(r['first_seen'])}." if r.get("first_seen") else ""
    whats = ([subs[0] if len(subs) == 1 else ", ".join(subs[:-1]) + " and " + subs[-1], f"{len(subs)} medicines"] if len(subs) > 1
             else [subs[0]] if subs else [""])
    tries = []
    for what in whats:
        for name in (seller_name(r), base):
            first = f"{name} is an online clinic{' that prescribes ' + what if what else ''}."
            for parts in ((first, price, letters, score, since), (first, price, letters, checked, since), (first, price, letters, score),
                          (first, price, letters, since), (first, price, letters, checked), (first, price, letters)):
                tries.append(" ".join(x for x in parts if x))
    return next((t for t in tries if 150 <= len(t) <= 160), next((t for t in tries if len(t) <= 160), tries[-1]))


# Shops whose description leads with what a searcher wants to verify (owner, ODOBRENO SEO - Karlo - 14. 11. 2026 - block 29:
# Lost Coast Aminos first, ranked in the top 10 with no clicks; other shops keep the short-answer form until the owner decides).
SHOP_DESC_CHECKS = {"lost-coast-aminos"}


def seller_description(r):
    """Meta description: the short answer's first two sentences; a third, fourth... joins while the text is under the
    110 characters tools/check.py asks for and stays within 160."""
    low = r.get("price_per_mg_min")
    if (r["seller_slug"] in SHOP_DESC_CHECKS and r.get("product_count") and r.get("substance_count")
            and low is not None and low >= 0.01):
        d = (f"{seller_name(r)} sells {plural(r['product_count'], 'research-use peptide product')} across "
             f"{plural(r['substance_count'], 'substance')}, from {per_mg(low)}/mg. See its lab reports, FDA letters and our "
             "five background checks.")
        if len(d) <= 160:
            return d
    out = ""
    for s in short_answer(r):
        nxt = f"{out} {s}".strip()
        if out and (len(out) >= 110 or len(nxt) > 160) and out.count(".") >= 2:
            break
        out = nxt
    return out


def legal_state(r):
    """The Legal pages check in one of five states (owner task 3 Nov 2026; pages.md, Seller), from the newest legal-pages
    crawl (site.seller_profile legal_check_outcome and legal_checked_on): (state, sentence). A blocked or failed attempt
    is not met; the score does not change. Data from before the two columns falls back to the seen pages alone."""
    pages = (("terms", "Terms"), ("privacy", "Privacy"), ("refund", "Refund"))
    seen = [r.get(f"{k}_seen") for k, _ in pages]
    out, on = r.get("legal_check_outcome"), r.get("legal_checked_on")
    date = f" ({nice_date(on)})" if on else ""
    if r.get("score_legal_pages"):
        return "Met", "Terms, privacy and refund pages found."
    if out == "blocked":
        return "Could not check", f"the site blocks our crawler{date}."
    if out == "failed":
        return "Could not check", f"the site did not answer{date}."
    if out is None and all(x is None for x in seen):
        return "Not checked yet", "Terms, privacy and refund pages."
    return "Not met", "Missing: " + ", ".join(t.lower() for (k, t), x in zip(pages, seen) if not x) + " page."


LEGAL_STATES = ("Met", "Not met", "Could not check", "Not checked yet")


def check_lines(r):
    """One plain line per check for the Background check card, each with its date."""
    lab = "None found." if r["seller_slug"] in CLINIC_PROFILES else (f"{plural(r['coa_count'], 'lab report')}, the newest dated {nice_date(r['newest_coa_date'])}."
           if r.get("score_lab_testing") and r.get("newest_coa_date") else
           f"No lab report in the last 12 months; the newest is dated {nice_date(r['newest_coa_date'])}."
           if r.get("newest_coa_date") else "No lab report found.")
    n = r.get("fda_letter_count") or 0
    letter = ("No FDA warning letter to this seller." if r.get("score_no_fda_letter") else
              f"{plural(n, 'FDA warning letter')}, the newest on {nice_date(newest_letter(r))}." if n else "FDA warning letter found.")
    company = (f"{clean(r['entity_name'])}, {STATES.get(r.get('entity_state') or '', r.get('entity_state') or '')}: "
               f"{r['registry_status']} in the state registry on {nice_date(r['registry_checked_on'])}."
               if r.get("score_registered_company") and r.get("entity_name") and r.get("registry_status") and r.get("registry_checked_on")
               else "Not found in a state registry.")
    state, said = legal_state(r)
    legal = ({"Not checked yet": "Terms, privacy and refund pages: not checked yet.",
              "Could not check": f"Could not check: {said}"}.get(state, said))
    seen_on = prices_checked(r)  # the same date as "Prices checked" above the table: one price date per page (audit, 7 Nov 2026)
    # the check is the data's (site.sellers.score_fresh_prices: a price per mg in the last 30 days); the date never decides it
    fresh = (f"Prices checked {nice_date(seen_on)}." if r.get("score_fresh_prices") and seen_on else
             f"No price per mg seen in the last 30 days; the newest price we hold is from {nice_date(seen_on)}." if seen_on else "No price seen.")
    return dict(zip([k for k, _ in SCORE_CHECKS], (lab, letter, company, legal, fresh)))


CLINIC_LAB_LINE = '<p class="check-nolab">Online clinics prescribe and publish no lab reports, so a clinic is checked on four facts, not five.</p>'


def card_chip(k, t, r):
    """One check's chip in the Background check card and the "Is <Name> legit?" list: its name, with the state spoken.
    The letter check says what it found instead of "No FDA letter: no" (owner UX audit, 3 Nov 2026): "FDA letter: none"
    when met, "FDA letter: yes (N)" when not ("FDA warning letter: ..." does not fit the card's 124px chip column on
    phones; the line beside the chip says "FDA warning letter")."""
    on = bool(r.get(k))
    if k == "score_no_fda_letter":
        t, state = ("FDA letter: none" if on else f'FDA letter: yes ({r.get("fda_letter_count") or 1})'), ""
    else:
        # the spoken state goes first, with the name, so a long name never pushes it past the edge (320px, task 33)
        state = f'<span class="vh">{t}: {"yes" if on else "no"}</span>'
    shown = f'<span aria-hidden="true">{t}</span>' if state else t
    return f'<span class="chip chip-{"ok" if on else "neutral"} mark-{"yes" if on else "no"}">{state}{shown}</span>'


# The state registry never counts toward the rating (rating.py); a missed one says so (owner, 23 Nov 2026)
NOT_RATED = " \u00b7 not used in the rating"


def check_state(k, r):
    """A check's state in the Background check card: "Met", "Not met", a missed state registry "Not met · not used in the
    rating"."""
    # its own line (the state column does not wrap: /sellers/zealthy/ at 1024, tools/check_layout.js)
    return "Met" if r.get(k) else "Not met" + (NOT_RATED.replace(" \u00b7 ", " \u00b7<br>") if k == RATING.REGISTRY else "")


def check_card(r):
    """Background check card (pages.md, Seller; owner task 3 Nov 2026): a summary in the right column, sticky from 900px.
    The seller's checks as one chip each (a shop's five, a clinic's four), the name only: their facts and dates live in the
    legit section, once. The count "N of M checks" stands once, in the checks box at the top (owner, ODOBRENO DIZAJN - Karlo -
    25. 11. 2026 - background check count once)."""
    rows = "".join(f'<li>{card_chip(k, t, r)}<span class="cc-st" aria-hidden="true">{check_state(k, r)}</span></li>' for k, t in seller_checks(r))
    return f"""
      <div class="board check-card" aria-labelledby="check-h">
        <div class="check-head"><h2 id="check-h">Background check</h2></div>
        <ul class="check-chips">{rows}</ul>{CLINIC_LAB_LINE if r["seller_slug"] in CLINIC_PROFILES else ""}
        <div class="rx-foot"><span class="stamp">Checked {nice_date(r["score_checked_on"])}</span><span class="fine">Checks are facts we hold about the seller, not a safety or quality grade.</span></div>
        <p class="check-how"><a href="/how-we-rate/">How we rate</a></p>
      </div>"""


def prices_checked(r):
    """The newest price date the seller's table shows: plans' last_seen for a clinic, the substances' newest price for a shop."""
    if r["seller_slug"] in CLINIC_PROFILES:
        days = [p.get("last_seen") or "" for p in clinic_plan_rows(r) + seller_order_rows(r)]
    else:
        days = [(x.get("newest_price_observed_at") or "")[:10] for x in SELLER_SUBS.get(r["seller_slug"], [])]
    days = [d for d in days + [(r.get("price_updated_at") or "")[:10]] if d]
    return max(days) if days else ""


def seller_subs_section(r):
    rows = SELLER_SUBS.get(r["seller_slug"], [])
    if not rows:
        return ""
    trs = []
    for s in rows:
        label = escape(sub_label(s["substance_slug"]))
        page = f'/peptides/{s["substance_slug"]}/'  # the substance's own page (audit A24: not the first goal page)
        name = f'<a class="name" href="{page}">{label}</a>' if s["substance_slug"] in PEPTIDE_SLUGS else f'<span class="name">{label}</span>'
        coa = '<span class="chip chip-ok">Yes</span>' if s.get("has_coa") else '<span class="chip chip-neutral">No</span>'
        trs.append(f'<tr><td>{name}</td><td class="num" data-l="Listings">{s["listing_count"]}</td>'
                   f'<td class="num" data-l="Per mg">{per_mg_range(s.get("price_per_mg_min"), s.get("price_per_mg_max"))}</td>'
                   f'<td data-l="Lab report">{coa}</td></tr>')
    total = r.get("substance_count") or len(rows)
    on = prices_checked(r)
    more = f'<p class="small seller-more">{plural(total, "substance")} in all.</p>' if total > len(rows) else ""
    return f"""
<section class="seller-sec" id="sells" aria-labelledby="sells-h">
  <h2 id="sells-h">What it sells</h2>
  {f'<p class="small seller-lede">Prices checked {nice_date(on)}.</p>' if on else ""}
  <div class="tbl-wrap"><table class="tbl tbl-cards tbl-compact tbl-sells">
    <thead><tr><th scope="col">Substance</th><th scope="col">Listings</th><th scope="col">Per mg</th><th scope="col">Lab report</th></tr></thead>
    <tbody>{"".join(trs)}</tbody>
  </table></div>
  {more}<p class="small seller-note">Per mg is the price divided by the stated amount; blends and listings without an amount have none. A substance name opens our page on that substance.</p>
</section>"""


def seller_letters_section(r):
    rows = SELLER_LETTERS.get(r["seller_slug"], [])
    if not rows:
        return ""
    trs = "".join(f'<tr><td class="num">{nice_date(x["letter_date"])}</td><td>{escape(clean(x["letter_subject"]))}</td>'
                  f'<td><a href="{escape(x["letter_url"])}" rel="nofollow">FDA letter</a>{closed_chip(x["letter_url"])}</td></tr>' for x in rows)
    more = '<p class="small seller-note"><a href="/fda-warning-letters/">Every FDA warning letter to peptide sellers</a></p>' if LETTERS_ALL else ""
    # id="fda-letters": the letter chips in the tables link here (owner task 3 Nov 2026)
    return f"""
<section class="seller-sec" id="fda-letters" aria-labelledby="fda-letters-h">
  <h2 id="fda-letters-h">FDA warning letters</h2>
  <p class="small seller-lede">Matched by the seller's web address or street address.</p>
  <div class="tbl-wrap"><table class="tbl tbl-compact tbl-letters">
    <thead><tr><th scope="col">Date</th><th scope="col">Subject</th><th scope="col">Source</th></tr></thead>
    <tbody>{trs}</tbody>
  </table></div>
  {more}
</section>"""


def company_source(r):
    """The company's source: the FDA letter as a nofollow link; the state registry as plain text. Names from the
    seller's own pages are not shown (owner answer Q4 a), so the seller is never a source here."""
    url = r.get("entity_source_url") or ""
    host = re.sub(r"^[a-z]+://", "", url).split("/")[0].lower()
    if url.startswith("https://www.fda.gov/"):
        return f'<a href="{escape(url)}" rel="nofollow">The FDA warning letter</a>'
    if host.endswith("floridados.gov"):
        return "Florida Department of State, Division of Corporations, corporate data file"
    return ""


def company_ledger(r):
    """The company as a 3-row ledger under the "Found in a state registry" check (owner task 3 Nov 2026): Name, State, Found in with
    its source; only with a company from a state registry or an FDA letter (owner answer Q4 a)."""
    if not shown_company(r):
        return ""
    rows = [("Name", escape(clean(r["entity_name"])))]
    if r.get("entity_state"):
        rows.append(("State", STATES.get(r["entity_state"], r["entity_state"])))
    found = EVIDENCE_WORDS.get(r.get("entity_evidence"), "")
    found = found[:1].upper() + found[1:]
    if r.get("registry_status"):
        found += f', {r["registry_status"]}' + (f' on {nice_date(r["registry_checked_on"])}' if r.get("registry_checked_on") else "")
    src = company_source(r)
    if found or src:
        rows.append(("Found in", found + (": " + src if found and src else src)))
    return '<div class="company-ledger">' + "".join(f'<div class="ledger"><span>{k}</span><span>{v}</span></div>' for k, v in rows) + "</div>"


def similar_sellers(r, n=3):
    """Three sellers of the same kind: with a paid link first, then the highest score (owner, queue block 33), then the
    most products, then by name."""
    group = CLINIC_PROFILES if r["seller_slug"] in CLINIC_PROFILES else SHOPS
    same = [x for x in group.values() if x["seller_slug"] != r["seller_slug"] and x.get("seller_kind") == r.get("seller_kind")]
    same.sort(key=lambda x: (*paid_rank(x["seller_slug"]), -(x.get("product_count") or 0), seller_name(x).lower()))
    return same[:n]


def card_count(x):
    """A card's second line: "61 products" for a shop, "6 plans from $70/mo" for a clinic."""
    if x["seller_slug"] in CLINIC_PROFILES:
        plans = clinic_plan_rows(x)
        low = min((float(p["price_monthly"]) for p in plans if p.get("price_monthly") is not None), default=None)
        return plural(len(plans), "plan") + (f" from {usd(low)}/mo" if low is not None else "")
    return plural(x.get("product_count") or 0, "product")


def similar_section(r):
    """"Similar sellers" under the card (owner task 3 Nov 2026): the three sellers similar_sellers picks, as small links."""
    items = "".join(f'<li>{parts.tile(x["seller_slug"], seller_base(seller_name(x)), 28, shop=x["seller_slug"] in SHOPS, seller=x)}<a href="/sellers/{x["seller_slug"]}/">{seller_name(x)}</a><span class="sim-n">{score_of(x)} of {out_of(x)} checks</span></li>'
                    for x in similar_sellers(r))
    return f"""
      <nav class="seller-similar" aria-labelledby="similar-h">
        <h2 id="similar-h" class="h-sources">Similar sellers</h2>
        <ul class="small">{items}</ul>
        <p class="small"><a href="/sellers/">All sellers we track</a></p>
      </nav>""" if items else ""


# Clinic profile (pages.md, Seller, clinics; owner task 2 Nov 2026): the Seller page type for a seller with plans and no
# products. Plans from site.plan_prices; no price per mg anywhere; the lab-report check is never met (clinics publish none).
def clinic_plan_rows(r):
    return sorted((p for p in PLANS if p["seller_slug"] == r["seller_slug"] and p.get("price_monthly") is not None),
                  key=lambda p: (float(p["price_monthly"]), p["plan_name"]))


def plan_goal(p):
    """The goal whose clinic plans carry the plan's medication (for the "Brand, diabetes" chip), else {}."""
    return next((g for g in ALL_GOALS if p["substance_slug"] in ((g.get("clinic_plans") or {}).get("substances") or [])), {})


def care_words(p):
    fee = p.get("membership_fee_monthly")
    return "care fee not known" if fee is None else "no separate care fee" if float(fee) == 0 else f"{usd(fee)} a month for care included"


def plan_cost(x):
    """What a month of the plan costs the reader, for comparing two plans: the monthly figure (care fee included) plus a
    consult fee when the data has one (data agent's task 33, 7 Nov 2026)."""
    return float(x["price_monthly"]) + float(x.get("consult_fee") or 0)


# Cheapest elsewhere (queue block 48): the database's site.cheapest_elsewhere (peptide-data spec 0036, decision 5), the cheapest
# comparable plan of another seller with the same medicine, regulatory group and form family (a vial and a pen are both an
# injection), compared on the standard monthly price plus membership. With no such view (repo data) the old rule stays:
# same medicine, kind and stated dosage form (data agent's task 33, 7 Nov 2026).
ELSEWHERE = {(r["seller_slug"], r["plan_slug"]): r for r in DATA.get("cheapest_elsewhere") or []}


def cheapest_elsewhere(p):
    """{"seller_slug", "seller_name", "price", "notes"} for the cheapest comparable plan at another clinic, or None."""
    if ELSEWHERE:
        e = ELSEWHERE.get((p["seller_slug"], p["plan_slug"]))
        if not e:
            return None
        other = next((x for x in PLANS if (x["seller_slug"], x["plan_slug"]) == (e["other_seller_slug"], e["other_plan_slug"])), None)
        return {"seller_slug": e["other_seller_slug"], "seller_name": e["other_seller_name"],
                # the price that clinic's own row shows (its "From" price after block 54), chosen on comparable_monthly
                "price": float(other["price_monthly"]) if other else float(e["other_comparable_monthly"]),
                "notes": [x for x in price_kind_notes(other) if x != MEMBERSHIP_UNKNOWN] if other else []}
    if not p["substance_slug"] or not p.get("dosage_form"):
        return None
    rows = [x for x in PLANS if x["seller_slug"] != p["seller_slug"] and x["substance_slug"] == p["substance_slug"]
            and x.get("dosage_form") == p["dosage_form"] and plan_kind(x) == plan_kind(p) and x.get("price_monthly") is not None]
    x = min(rows, key=lambda x: (plan_cost(x), x["seller_name"]), default=None)
    return {"seller_slug": x["seller_slug"], "seller_name": x["seller_name"], "price": plan_cost(x),
            "notes": price_kind_notes(x)} if x else None


def clinic_answer(r):
    """The clinic short answer (Tier 1 template): one sentence per field, a missing field drops its sentence."""
    plans, name = clinic_plan_rows(r), seller_name(r)
    subs = sorted({sub_label(p["substance_slug"]) for p in plans if p["substance_slug"]}, key=str.lower)
    what = (subs[0] if len(subs) == 1 else ", ".join(subs[:-1]) + " and " + subs[-1]) if subs else ""
    out = [f"{name} is an online clinic{' that prescribes ' + what if what else ''}."]
    if plans:
        low = plans[0]
        out.append(f"It has {plural(len(plans), 'plan')} on its price page; the lowest is {usd(low['price_monthly'])} a month "
                   f"({clean(low['plan_name'])}), {care_words(low)}." if len(plans) > 1 else
                   f"It has one plan on its price page, {clean(low['plan_name'])}, at {usd(low['price_monthly'])} a month, {care_words(low)}.")
    n = r.get("fda_letter_count")
    if n == 0:
        out.append("No FDA warning letter.")
    elif n:
        out.append(f"{plural(n, 'FDA warning letter')}, the newest on {nice_date(newest_letter(r))}.")
    if shown_company(r) and r.get("entity_evidence") == "registry":
        out.append(end_dot(f"Registered company: {clean(r['entity_name'])}"))
    elif shown_company(r) and r.get("entity_evidence") == "fda_letter":
        out.append(end_dot(f"Company named in an FDA letter: {clean(r['entity_name'])}"))
    else:
        out.append("No registered company found.")
    if BRAND_NOW.get(r["seller_slug"]):
        out.append(BRAND_NOW[r["seller_slug"]])
    return out


def first_price(p):
    """The intro or sale price with the plan's care fee (what the reader pays first), or None when the plan has neither."""
    if intro_active(p):
        return _with_care(p, p["price_first_month"])
    if promo_active(p):
        return _with_care(p, p["promo_price"])
    return None


CP_PRICE = ' class="cp-price"'


def first_cell(r, head, cls=""):
    """The intro or sale price cell of a goal, substance or window table that has the column (owner, 20 Nov 2026); empty and
    unlabelled when the plan has none, so a phone card does not say the same price twice; nothing without the column."""
    if not head:
        return ""
    first = first_price(r)
    return f'<td{cls} data-l="{head}"><span class="num">{usd(first)}</span></td>' if first is not None else f'<td{cls}></td>'


def known_care(r):
    """The care note only when the data knows the fee (owner, 20 Nov 2026: "not known" is not shown in a price table)."""
    c = care_note(r)
    return "" if c == "care fee not known" else c


def first_price_head(plans):
    """"First 2 months" when every intro in the table lasts the same, "Intro price" when they differ or a sale has no length;
    None when no plan has one."""
    firsts = [p for p in plans if first_price(p) is not None]
    if not firsts:
        return None
    n = {int(p.get("intro_months") or 1) if intro_active(p) else None for p in firsts}
    if len(n) == 1 and None not in n:
        m = n.pop()
        return "First month" if m == 1 else f"First {m} months"
    return "Intro price"


def clinic_plans_section(r):
    plans, orders = clinic_plan_rows(r), seller_order_rows(r)
    if not plans and not orders:
        return ""
    trs = []
    # columns (owner, 20 Nov 2026): with an intro or sale price, "First N months" and "Then monthly"; else one price column
    first_h = first_price_head(plans)
    price_h = "Then monthly" if first_h else "From, per month" if any(p.get("price_standard") for p in plans) else "Per month"
    for p in plans:
        other = cheapest_elsewhere(p)
        # the name the site shows for that clinic (data/seller_names.json), without "(formerly ...)": Shed, not ShedRx
        shown = next((x["seller_name"] for x in PLANS if x["seller_slug"] == other["seller_slug"]), None) if other else None
        short = re.sub(r"\s*\(formerly [^)]*\)", "", seller_base(shown or other["seller_name"])) if other else ""
        # one line (owner, 20 Nov 2026): a small logo, the price, the clinic's short name; its intro price stays on its own row
        elsewhere = (f'<span class="cell-pic">{parts.tile(other["seller_slug"], short, 24, seller=PROFILES.get(other["seller_slug"]))}<span><span class="num">{usd(other["price"])}</span> {clinic_link(other["seller_slug"], short, True)}</span></span>'
                     if other else '<span class="sub">no medication named</span>' if not p["substance_slug"]
                     else '<span class="sub">form not stated</span>' if not (p.get("dosage_form") or p.get("form_family")) else '<span class="sub">no other clinic</span>')
        price = usd(p["price_monthly"])
        first = first_price(p)
        cols = ((f'<td class="num" data-l="{first_h}">{usd(first)}</td>' if first is not None else
                 f'<td data-l="{first_h}"><span class="sub">{price}</span></td>') if first_h else "")
        trs.append(f'<tr><td><span class="cell-pic">{parts.plan_picture(p)}<span class="name">{plan_name_link(p, slash_break(clean(p["plan_name"])))}</span></span></td><td data-l="What it is">{plan_chip(plan_goal(p), p)}</td>'
                   f'{cols}<td class="num" data-l="{price_h}">{price}</td><td data-l="Cheapest elsewhere">{elsewhere}</td></tr>')
    on = prices_checked(r)
    heads = "".join(f'<th scope="col">{h}</th>' for h in ("Plan", "What it is", first_h, price_h, "Cheapest elsewhere") if h)
    monthly = f"""
  <div class="tbl-wrap"><table class="tbl tbl-cards tbl-clinics tbl-compact tbl-plans">
    <thead><tr>{heads}</tr></thead>
    <tbody>{"".join(trs)}</tbody>
  </table></div>
  <p class="small seller-note">Prices are per month, with the clinic's monthly membership included when it shows one.{" An intro or sale price lasts only its first months; the regular price follows it." if first_h else ""}{" From is the lowest monthly price on any plan length the clinic sells; a longer plan can cost less a month." if any(p.get("price_standard") for p in plans) else ""} Cheapest elsewhere is the lowest regular monthly price for the same medication, kind and form at another clinic we track.</p>""" if plans else ""
    per_order = order_table("tbl tbl-cards tbl-clinics tbl-compact tbl-plans", (("Plan", ""), ("What it is", ""), ("Per order", "")),
                            [f'<tr><td><span class="cell-pic">{parts.plan_picture(p)}<span class="name">{plan_name_link(p, slash_break(clean(p["plan_name"])))}</span></span></td>'
                             f'<td data-l="What it is">{plan_chip(plan_goal(p), p)}</td><td data-l="Per order">{order_price(p)}</td></tr>' for p in orders]) if orders else ""
    return f"""
<section class="seller-sec" id="plans" aria-labelledby="plans-h">
  <h2 id="plans-h">Plans and prices</h2>
  {f'<p class="small seller-lede">Prices checked {nice_date(on)}.</p>' if on else ""}{monthly}
  {per_order}{off_menu_links(r)}
</section>"""


def off_menu_links(r):
    """A clinic page links each goal page that lists its plans but is off the goal list and the menu (OFF_MENU_GOALS; queue
    block 55, point 2: /menopause/ from Winona and CoreAge Rx), so that page keeps links from the pages it shows."""
    plans = [x for x in PLANS + PER_ORDER_PLANS if x["seller_slug"] == r["seller_slug"]]
    goals = [g for g in ALL_GOALS if g["slug"] in OFF_MENU_GOALS and g.get("page")
             and any(on_goal(g, x, goal_list(g)) for x in plans)]
    return "".join(f'\n  <p class="small seller-note">Compared with other clinics: <a href="/{g["slug"]}/">{g["label"]}</a>.</p>' for g in goals)


# the closing sentence under the checks (queue block 59, point 3): "we do not call any seller legit or safe" went when the
# rating came; the link sentence stays where it was (owner decision C1, 3 Nov 2026)
RATING_CLOSE = "The rating at the top of this page comes from these facts. We never link to the shop."
# a clinic is not a research-use shop: no link until a paid one exists, and then it is marked (owner UX audit, 3 Nov 2026)
RATING_CLOSE_CLINIC = ("The rating at the top of this page comes from these facts. We do not link to the clinic "
                       "until it has a paid link, and we say so when it does.")
# a clinic with a paid link: the no-link sentence goes and nothing replaces it; "Paid link" under its button says it (owner, 5 Nov 2026)
RATING_CLOSE_PAID = "The rating at the top of this page comes from these facts."


def legit_heading(r):
    """The one place the site may write "legit" (owner decision 2 Nov 2026; pages.md, Rules that apply to every page):
    this question, as the H2 of a seller page. tools/check.py allows the word nowhere else."""
    return f"Is {seller_base(seller_name(r))} legit? What we can check"


LEGIT_TAIL = " Is it legit? See the five checks."
LEGIT_TAIL_CLINIC = " Is it legit? See the four checks."


def legit_description(d, r):
    """A seller page's description under 150 characters gets LEGIT_TAIL (owner task 2 Nov 2026), when it still fits
    in the 160 characters tools/check.py allows."""
    tail = LEGIT_TAIL_CLINIC if r["seller_slug"] in CLINIC_PROFILES else LEGIT_TAIL
    return d + tail if len(d) < 150 and len(d) + len(tail) <= 160 else d


def and_list(xs):
    xs = list(xs)
    return "" if not xs else xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


def legit_more(r):
    """The "Is <Name> legit?" section's longer text (owner queue block 7, round a2, 7 Nov 2026: about 400 words, from data,
    additions only). One paragraph per field group; a missing field drops its sentence, and nothing here is a verdict."""
    name, clinic = seller_base(seller_name(r)), is_clinic(r)
    kind = kind_words(r)[0]
    out = []
    first, on = r.get("first_seen"), r.get("score_checked_on")
    who = [f"{name} is {'an' if kind[0] in 'aeiou' else 'a'} {kind}."]
    if first and on:
        who.append(f"We have tracked it since {nice_date(first[:10])} and last checked it on {nice_date(on[:10])}.")
    out.append(" ".join(who))
    if clinic:
        plans = clinic_plan_rows(r)
        if plans:
            lo, hi = plans[0]["price_monthly"], max(p["price_monthly"] for p in plans)
            comp = sum(1 for p in plans if plan_kind(p) == "compounded")
            brand = sum(1 for p in plans if plan_kind(p) == "brand")
            t = [f"Its price page shows {plural(len(plans), 'plan')}" + (f", from {usd(lo)} to {usd(hi)} a month." if hi != lo else f" at {usd(lo)} a month.")]
            if comp:
                lead = ("The plan is" if len(plans) == 1 else f"All {len(plans)} are") if comp == len(plans) else f"{plural(comp, 'plan')} {'are' if comp > 1 else 'is'}"
                t.append(f"{lead} compounded: made by a pharmacy and not FDA approved, even when an approved medicine has the same ingredient.")
            if brand:
                t.append(f"{plural(brand, 'plan')} {'are brand-name medicines' if brand > 1 else 'is a brand-name medicine'}.")
            fees = {care_words(p) for p in plans}
            t.append("The care fee is not shown on its price page." if fees == {"care fee not known"} else f"Care fees, where shown: {and_list(sorted(fees - {'care fee not known'}))}.")
            out.append(" ".join(t))
        states = (CLINIC_STATES.get(r["seller_slug"]) or {}).get("not_in") or []
        out.append(f"It does not take patients in {and_list([STATES.get(x, x) for x in states])}." if states
                   else "We have no state limits on file for it.")
        out.append("An online clinic publishes no lab reports: a pharmacy fills each prescription, so we check the clinic on four facts, not five.")
    else:
        subs = sorted(SELLER_SUBS.get(r["seller_slug"], []), key=lambda s: (-(s.get("listing_count") or 0), s["substance_slug"]))
        t = []
        if r.get("product_count") is not None and r.get("substance_count") is not None:
            t.append(f"It lists {plural(r['product_count'], 'product')} across {plural(r['substance_count'], 'substance')}.")
        if subs:
            top = [f"{sub_label(s['substance_slug'])} ({plural(s['listing_count'], 'listing')})" for s in subs[:3] if s.get("listing_count")]
            if top:
                t.append(f"The most listed: {and_list(top)}.")
        lo, hi = r.get("price_per_mg_min"), r.get("price_per_mg_max")
        if lo is not None and lo >= 0.01 and hi is not None:
            t.append(f"Price per mg: {per_mg_range(lo, hi)}.")
        if r.get("seller_kind") == "S1_RUO":
            t.append("These are research-use peptides: vials labelled for lab use, not approved for use in people.")
            ok = [sub_label(s["substance_slug"]) for s in subs if (db_status(s["substance_slug"]) or {}).get("chip") == "ok"]
            if ok:
                t.append(f"{and_list(ok[:3])} {'is' if len(ok[:3]) == 1 else 'are'} in FDA-approved medicines, but a research-use vial is not that medicine.")
        elif r.get("seller_kind") == "S4_SUPPLEMENT_COSMETIC":
            t.append("Supplements and cosmetics do not need FDA approval before they are sold.")
        if t:
            out.append(" ".join(t))
        if subs:
            withc = [sub_label(s["substance_slug"]) for s in subs if s.get("has_coa")]
            lab = (f"We found a lab report for {len(withc)} of the {plural(len(subs), 'substance')} in the table above" + (f": {and_list(withc[:4])}." if len(withc) <= 4 else ".")
                   if withc else f"We found no lab report for any of the {plural(len(subs), 'substance')} in the table above.")
            if r.get("newest_coa_date"):
                lab += f" The newest is dated {nice_date(r['newest_coa_date'])}."
            out.append(lab + " A lab report tests one batch; it says nothing about a vial from another batch, and we do not test products ourselves.")
    letters = sorted(SELLER_LETTERS.get(r["seller_slug"], []), key=lambda x: x["letter_date"], reverse=True)
    if letters:
        t = [f"The FDA sent {name} {plural(len(letters), 'warning letter')}."]
        for x in letters[:3]:
            t.append(f"On {nice_date(x['letter_date'])}: {clean(x['letter_subject'])}" + (f", closed on {nice_date(x['closed_on'])}." if x.get("closed_on") else "."))
        out.append(" ".join(t))
    elif r.get("score_no_fda_letter"):
        out.append(f"We found no FDA warning letter to {name} in the letters the FDA publishes" + (f", as of {nice_date(on[:10])}." if on else "."))
    if shown_company(r) and r.get("entity_evidence") == "registry":
        st = STATES.get(r.get("entity_state") or "", r.get("entity_state") or "")
        out.append(f"The company behind it is {clean(r['entity_name']).rstrip('.')}" + (f", {r['registry_status']} in the {st} business registry" if r.get("registry_status") and st else "")
                   + (f" on {nice_date(r['registry_checked_on'])}." if r.get("registry_checked_on") else "."))
    elif shown_company(r):
        out.append(f"The FDA's letter names the company: {clean(r['entity_name']).rstrip('.')}. We did not find it in a state business registry.")
    else:
        out.append(f"We could not match {name} to a company in a state business registry. We show a company only from a registry or an FDA letter, never from the seller's own pages.")
    state, _ = legal_state(r)
    legal_on = r.get("legal_checked_on") or r.get("terms_checked_on")
    when = f" on {nice_date(legal_on[:10])}" if legal_on else ""
    if state == "Met":
        out.append(f"Its terms, privacy and refund pages were all there when we looked{when}.")
    elif state == "Not met":
        miss = [w for k, w in (("terms", "terms"), ("privacy", "privacy"), ("refund", "refund")) if not r.get(f"{k}_seen")]
        out.append(f"When we looked{when}, we could not find its {and_list(miss)} {'page' if len(miss) == 1 else 'pages'}.")
    elif state == "Could not check":
        out.append(f"Its site did not let us read its terms, privacy and refund pages{when}.")
    else:
        out.append("We have not yet checked its terms, privacy and refund pages.")
    return "".join(f"\n  <p>{escape(p, quote=False)}</p>" for p in out)


def seller_org_schema(r):
    """The seller as an Organization (owner queue block 7, round a2, 7 Nov 2026): its name, and the company and state only
    when the page shows them (a state registry or an FDA letter). No url or sameAs: we never link to a seller's site."""
    org = {"@context": "https://schema.org", "@type": "Organization", "@id": f"{SITE}/sellers/{r['seller_slug']}/#seller",
           "name": seller_base(seller_name(r))}
    if shown_company(r):
        org["legalName"] = clean(r["entity_name"]).rstrip(".")
        if r.get("entity_state") in STATES:
            org["address"] = {"@type": "PostalAddress", "addressRegion": r["entity_state"], "addressCountry": "US"}
    return '<script type="application/ld+json">' + json.dumps(org, ensure_ascii=False) + "</script>"


def legit_section(r):
    """"Is <Name> legit? What we can check" (pages.md, Seller; owner tasks 2 and 3 Nov 2026): the seller's checks by name (a shop's five, a clinic's four), each
    "Met:" or "Not met:" with its fact and date (the only place they appear; the marks are in the card), the company
    ledger under "Found in a state registry", then the closing sentence."""
    lines = check_lines(r)
    legal = legal_state(r)
    line = lambda k: f"{legal[0]}: {legal[1]}" if k == "score_legal_pages" else f'{"Met" if r.get(k) else "Not met"}: {lines[k]}'
    items = "".join(
        f'<li class="{"met" if r.get(k) else "unmet"}"><span class="check-key">{t}</span><span class="check-line">{line(k)}'
        f'{company_ledger(r) if k == "score_registered_company" else ""}</span></li>'
        for k, t in seller_checks(r))
    return f"""
<section class="seller-sec legit" id="legit" aria-labelledby="legit-h">
  <h2 id="legit-h">{legit_heading(r)}</h2>
  <ul class="check-list legit-list">{items}</ul>{legit_more(r)}
  <p class="small legit-close">{(RATING_CLOSE_PAID if r.get("paid_url") else RATING_CLOSE_CLINIC) if is_clinic(r) else RATING_CLOSE}</p>
</section>"""


# The FAQ part (pages/parts.md, FAQ; owner's assistant task, 7 Nov 2026): first on one seller page as the book's example, then
# on every seller page with its FAQPage schema (owner queue block 5, round a, 7 Nov 2026). Every answer is a sentence the page
# already holds from data, never a new claim.


def faq_schema(pairs):
    """FAQPage JSON-LD with the same questions and answers the page shows, tags stripped."""
    plain = lambda x: re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", "", x))).strip()
    els = [{"@type": "Question", "name": plain(q), "acceptedAnswer": {"@type": "Answer", "text": plain(a)}} for q, a in pairs if q and a]
    if not els:
        return ""
    return ('<script type="application/ld+json">'
            + json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": els}, ensure_ascii=False) + "</script>")


def faq_block(name, pairs, heading_id, cls="seller-sec faq", fold=False):
    """Questions as h3 with their answers, between hairlines; no accordion, no icon. A guide passes cls="faq", so its h2
    is the guide's own prose h2 (pages/learn.md, Guide)."""
    if not pairs:
        return ""
    # fold (Goal page v2, goal.md): each question opens and closes; the answer is in the page and in the FAQPage schema
    items = "".join((f'<details class="faq-item"><summary><h3>{q}</h3></summary><p>{a}</p></details>' if fold else
                     f'<div class="faq-item"><h3>{q}</h3><p>{a}</p></div>') for q, a in pairs if a)
    return (f'\n<section class="{cls}" aria-labelledby="{heading_id}">\n  <h2 id="{heading_id}">Questions about {name}</h2>\n'
            f'  <div class="faq-list">{items}</div>\n</section>')


def seller_faq_pairs(r):
    """A seller's questions, answered from its data."""
    name, lines, clinic = seller_base(seller_name(r)), check_lines(r), is_clinic(r)
    states = (CLINIC_STATES.get(r["seller_slug"]) or {}).get("not_in") or []
    ans = clinic_answer(r) if clinic else short_answer(r)
    checks = [t for _, t in seller_checks(r)]
    pairs = [
        (f"What does {name} {'prescribe' if clinic else 'sell'}?", ans[0]),
        # the price sentence only: a clinic with no monthly plan (Rx Peps Direct, per-order prices, task 26) has none, and the
        # next sentence of its answer is not a price
        (f"How much does {name} cost?", ans[1] if clinic and clinic_plan_rows(r) and len(ans) > 1 else ""),
        (f"Has the FDA sent {name} a warning letter?", lines["score_no_fda_letter"]),
        (f"Does {name} ship to every state?", f"Not to {', '.join(STATES.get(x, x) for x in states)}." if states else f"We have no state limits on file for {name}.") if clinic else ("", ""),
        (f"How do we check {name}?", f"On {home.num_word(len(checks)).lower()} facts: {', '.join(checks[:-1])} and {checks[-1]}. Each is a yes or no with its date, in the list above."),
    ]
    return name, [(q, a) for q, a in pairs if q and a]


def seller_faq(r):
    name, pairs = seller_faq_pairs(r)
    return faq_block(name, pairs, "faq-h")


def score_bar(r):
    """The score card's bar (seller.md, Seller v2): one segment per check, met or not; spoken by the number above it."""
    return '<span class="score-bar" aria-hidden="true">' + "".join(f'<span class="{"on" if r.get(k) else ""}"></span>' for k, _ in seller_checks(r)) + "</span>"


def seller_action(r):
    """The page's one action on the H1's row (owner task 3 Nov 2026): a clinic compares with another clinic, a shop with
    another shop, on /compare/ (built whenever seller pages are). A clinic with a paid link in the data also gets "Visit <Name>"
    with "Paid link" under it, the same size beside it: the one pair of actions (pages.md, Seller, Top block; owner answer
    Q1 b, 4 Nov 2026)."""
    if r.get("gone"):
        return ""
    if r["seller_slug"] in CLINIC_PROFILES:
        plans = clinic_plan_rows(r)
        compare = (f'<a class="btn btn-line" href="/compare/?a=p.{r["seller_slug"]}.{plans[0]["plan_slug"]}" rel="nofollow"{ev("compare_pick", kind="plan")}>Compare with another clinic</a>'
                   if plans else "")
        if not r.get("paid_url"):
            return compare
        return (f'<div class="seller-pair"><span class="pick-act"><a class="btn btn-action" href="{paid_href(r["seller_slug"], r["paid_url"])}"{paid_ev(r["seller_slug"], r["paid_url"], "seller page")}{PAID_ATTRS}>'
                f'Visit {button_name(seller_name(r))}{NEW_TAB}</a><span class="paid">Paid link</span></span>{compare}</div>')
    return f'<a class="btn btn-line" href="/compare/?a=s.{r["seller_slug"]}" rel="nofollow"{ev("compare_pick", kind="seller")}>Compare with another shop</a>'




def seller_page(r):
    clinic = r["seller_slug"] in CLINIC_PROFILES
    answer = " ".join(clinic_answer(r) if clinic else short_answer(r))
    if r.get("gone"):  # proposal for the owner's ODOBRENO SEO (task 25): what is true for a closed and a gated seller alike
        answer = (f'No longer in our data: the facts below are from {nice_date(r["archived_on"])}, the last day we tracked '
                  f'{seller_base(seller_name(r))}. ' + answer)
    checked = max((r.get("price_updated_at") or "")[:10], (r.get("score_checked_on") or "")[:10], (r.get("first_seen") or "")[:10])
    on = prices_checked(r)
    meta = " · ".join(x for x in ("Prices, checks and what we found",
                                  f'Tracked since {nice_date(r["first_seen"][:10])}' if r.get("first_seen") else "",
                                  f"Prices checked {nice_date(on)}" if on else "") if x)
    return f"""
<section class="seller-top">
  <div class="wrap">
    <div class="seller-head">
      <div class="seller-id">
        {parts.tile(r["seller_slug"], seller_base(seller_name(r)), 72, shop=not clinic, seller=r)}
        <h1>{search_name(r)} review</h1>
        <div class="seller-id-text">
        <div class="seller-line"><p class="seller-kind"><span class="chip chip-{"info" if clinic else "neutral"}">{kind_words(r)[1]}</span></p>{author_line(checked) if checked else ""}<p class="small seller-meta"{' role="tooltip"' if checked else ""}>{meta}</p></div>{not_in_line(r["seller_slug"], "p")}
        <p class="intro seller-answer">{answer}</p>
        </div>
      </div>
      <div class="seller-score">{rating_block(r)}<p class="check-n"><span class="num-xl">{score_of(r)}</span> <span class="num-unit">of {out_of(r)} checks</span></p>{score_bar(r)}{missing_line(r, page=True)}{seller_action(r)}</div>
    </div>
  </div>
</section>
<div class="wrap seller-body">
  <div class="seller-main">{clinic_plans_section(r) if clinic else seller_subs_section(r)}{legit_section(r)}{seller_letters_section(r)}{seller_faq(r)}</div>
  <aside class="seller-side" aria-label="Background check">{check_card(r)}{similar_section(r)}</aside>
</div>
"""



def compare_ppm(r):
    """The seller's price per mg range from listings between $0.01 and $100/mg: its own lowest and highest, and those of
    its top substances; a value outside the band is a misread unit until the database fixes it (owner, 2 Nov 2026, the
    seller pages' Q6 a rule widened to the top). (None, None) when nothing is left."""
    vals = [r.get("price_per_mg_min"), r.get("price_per_mg_max")]
    vals += [x.get(k) for x in SELLER_SUBS.get(r["seller_slug"], []) for k in ("price_per_mg_min", "price_per_mg_max")]
    vals = [v for v in vals if v is not None and PPM_LOW <= v <= PPM_HIGH]
    return (min(vals), max(vals)) if vals else (None, None)


def sellers_order(x):
    return (not has_paid(x["seller_slug"]), -(x.get("score") if x.get("score") is not None else -1), -(x.get("product_count") or 0), seller_name(x).lower())


# Filters and sort on /sellers/ (pages.md, Sellers; owner task 2 Nov 2026): with JavaScript, one filter block above the
# shops (name, substance, minimum checks, sort, the five checks as chips) that also filters the clinics where a filter
# applies (a clinic has no lab-report check); the clinics keep their own sort. The state lives in the URL hash
# (#substance=bpc-157&min=3), so a link carries a filter; the page stays one URL. The script reads only the rows' data-
# attributes, so it names no seller. Without JavaScript the controls stay hidden and every shop and clinic shows.
# chip labels in plain words (owner task w2, UX audit B7, 3 Nov 2026)
SELLER_CHECKS = [("lab", "score_lab_testing", "Lab report this year"), ("letter", "score_no_fda_letter", "No FDA letter"),
                 ("company", "score_registered_company", "Found in a state registry"), ("legal", "score_legal_pages", "Legal pages found"),
                 ("fresh", "score_fresh_prices", "Prices this month")]
SELLER_SORTS = [("checks", "Most checks"), ("products", "Most products"), ("price", "Lowest price per mg"), ("name", "Name"),
                ("since", "Tracked since, oldest first")]


def met_checks(r):
    return " ".join(k for k, f, _ in SELLER_CHECKS if r.get(f))


# Filters by how a substance is sold and its form (architecture step 9; owner, 11 Nov 2026): the values come from
# site.json "filters" (tools/pull_data.py, w2 block 32), shown as chips in the filter look (nav-parts.md). A chip only
# narrows the rows already on the page: the state lives in the hash, never in a path or query (site map rules 3.7).
FILTERS = DATA.get("filters") or {}
FILTER_GROUPS = [("regulation", "sold", "Sold as", {"fda_approved": "FDA approved", "compounded": "Compounded",
                                                    "not_stated": "Clinic, type not stated", "research_use_only": "Research use",
                                                    "supplement": "Supplement", "cosmetic": "Cosmetic"}),
                 ("route", "form", "Form", {"injection": "Injection", "oral": "Oral", "topical": "Topical", "nasal": "Nasal"})]


def filter_tokens(kind, slug, extra=()):
    """The chip keys a row matches ("sold-compounded form-oral"), from the filter data of a substance or a seller."""
    f = (FILTERS.get(kind) or {}).get(slug) or {}
    return [f"{p}-{v}" for g, p, _, _ in FILTER_GROUPS for v in f.get(g, [])] + list(extra)


def filter_values(group):
    return [v for v in (FILTERS.get("values") or {}).get(group, []) if v in dict((g, w) for g, _, _, w in FILTER_GROUPS)[group]]


def clinic_subs(r):
    return sorted({p["substance_slug"] for p in clinic_plan_rows(r) if p.get("substance_slug")})


def shop_subs(r):
    return sorted({s["substance_slug"] for s in SELLER_SUBS.get(r["seller_slug"], []) if s.get("substance_slug")})


def sellers_filter(shops, clinics, tabs=""):
    """The filter block above the shops: substances the shops list (from seller_substances) and the clinics' plans
    carry, most shops first."""
    n_shop, n_clinic = {}, {}
    for r in shops:
        for s in shop_subs(r):
            n_shop[s] = n_shop.get(s, 0) + 1
    for r in clinics:
        for s in clinic_subs(r):
            n_clinic[s] = n_clinic.get(s, 0) + 1
    subs = sorted(set(n_shop) | set(n_clinic), key=lambda s: (-n_shop.get(s, 0), -n_clinic.get(s, 0), sub_label(s).lower()))
    def count(s):
        parts = [plural(n_shop[s], "shop")] if n_shop.get(s) else []
        return ", ".join(parts + ([plural(n_clinic[s], "clinic")] if n_clinic.get(s) else []))
    def short(s):  # the name without its bracket, as in the peptide page titles (owner answer Q3 a, 3 Nov 2026)
        return re.sub(r" *\(.*\)$", "", sub_label(s))
    opts = "".join(f'<option value="{s}">{escape(short(s))} ({count(s)})</option>' for s in subs)
    mins = "".join(f'<option value="{i}">{"Any" if i == 0 else f"{i} of {len(SCORE_CHECKS)}" if i == len(SCORE_CHECKS) else f"{i} or more"}</option>'
                   for i in range(len(SCORE_CHECKS) + 1))
    sorts = "".join(f'<option value="{k}">{t}</option>' for k, t in SELLER_SORTS)
    # each chip carries its count of clinics and of shops; the script shows the open tab's (owner task w2, 3 Nov 2026)
    chips = "".join(
        f'<button type="button" class="year-chip" data-check="{k}" data-filter="check" data-value="{k}" data-nc="{sum(bool(r.get(f)) for r in clinics)}" data-ns="{sum(bool(r.get(f)) for r in shops)}" aria-pressed="false">'
        f'{t} <span class="chip-n">{sum(bool(r.get(f)) for r in shops)}</span></button>'
        for k, f, t in SELLER_CHECKS)
    tok = {id(r): filter_tokens("sellers", r["seller_slug"]) for r in shops + clinics}
    groups = ""
    for g, pre, label, words in FILTER_GROUPS:
        bs = "".join(
            f'<button type="button" class="year-chip" data-check="{pre}-{v}" data-filter="{pre}" data-value="{v}" '
            f'data-nc="{sum(f"{pre}-{v}" in tok[id(r)] for r in clinics)}" data-ns="{sum(f"{pre}-{v}" in tok[id(r)] for r in shops)}" aria-pressed="false">'
            f'{words[v]} <span class="chip-n">{sum(f"{pre}-{v}" in tok[id(r)] for r in shops)}</span></button>'
            for v in filter_values(g))
        if bs and any(tok.values()):
            groups += f'\n      <div class="year-chips" role="group" aria-labelledby="sellers-{pre}"><span id="sellers-{pre}">{label}</span>{bs}</div>'
    # Filter layout A (owner pick 13 Nov 2026; parts.md, Filter toolbar): one row with the tabs, the name search, Sort and
    # "Filters"; the rest in a panel under it; the active filters as pills (CF_JS).
    return f"""<div class="letters-filter sellers-filter cf" hidden>
      <div class="cf-bar">{tabs}
      <div class="sf-field sf-name"><label class="vh" for="sellers-q">Filter by name</label><span class="sf-q"><input class="input" id="sellers-q" type="text" autocomplete="off" placeholder="Filter by name" data-filter="name" data-value="text"><button type="button" class="sf-clear" id="sellers-clear">Clear</button></span></div>
      <div class="sf-field sf-sort sort-shops"><label for="sellers-sort">Sort</label><select class="input" id="sellers-sort" data-filter="sort">{sorts}</select></div>
      <div class="sf-field sf-sort sort-clinics"><label for="clinics-sort">Sort</label><select class="input" id="clinics-sort" data-filter="sort"><option value="checks">Most checks</option><option value="low">Lowest monthly price</option></select></div>
      <button type="button" class="btn btn-line cf-btn" aria-expanded="false" aria-controls="sellers-fbody">Filters <span class="cf-count"></span></button>
      <p class="small cf-n" id="sellers-n" aria-live="polite"></p>
      </div>
      <div class="cf-pills" aria-label="Active filters" role="group"></div>
      <div class="cf-panel" id="sellers-fbody" hidden>
      <div class="sf-field"><label for="sellers-sub">Substance</label><select class="input" id="sellers-sub" data-filter="substance"><option value="">Any substance</option>{opts}</select></div>
      <span class="sf-field sort-clinics">{state_filter("clinics", "clinics")}</span>
      <div class="sf-field"><label for="sellers-min">Minimum checks</label><select class="input" id="sellers-min" data-filter="min_checks">{mins}</select></div>
      <div class="year-chips" role="group" aria-labelledby="sellers-checks"><span id="sellers-checks">Checks met</span>{chips}</div>{groups}
      </div>
    </div>"""


CF_JS = """<script>
// Filter layout A (parts.md, Filter toolbar): "Filters" opens the panel; every filter that is on shows as a pill with "remove",
// "Clear all" from two; the count sits on the button. Reads the panel's selects (off their first option) and pressed chips.
(function(){[].forEach.call(document.querySelectorAll('.cf'),function(f){var b=f.querySelector('.cf-btn'),p=f.querySelector('.cf-panel'),
x=f.querySelector('.cf-pills'),k=f.querySelector('.cf-count');if(!b||!p)return;b.hidden=false;
b.addEventListener('click',function(){var o=b.getAttribute('aria-expanded')!=='true';b.setAttribute('aria-expanded',o?'true':'false');p.hidden=!o;});
function on(){var a=[];[].forEach.call(p.querySelectorAll('select'),function(s){var w=s.closest('label,.sf-field');var h=w&&w.closest('[hidden]');if(s.selectedIndex<1||(h&&h!==p))return;
var l=w&&w.querySelector('label,span');a.push({t:(l?l.textContent.trim()+': ':'')+s.options[s.selectedIndex].text.replace(/ \\(.*\\)$/,''),
c:function(){s.selectedIndex=0;s.dispatchEvent(new Event('change',{bubbles:true}));}});});
[].forEach.call(p.querySelectorAll('.year-chip[aria-pressed="true"]'),function(c){if(!c.hidden)a.push({t:c.firstChild.textContent.trim(),c:function(){c.click();}});});return a;}
function pill(t,cls,go){var e=document.createElement('button');e.type='button';e.className=cls;e.innerHTML=t;e.addEventListener('click',function(){go();setTimeout(function(){draw();(x.querySelector('button')||b).focus();});});x.appendChild(e);}
function draw(){var a=on();k.textContent=a.length||'';x.innerHTML='';a.forEach(function(o){pill(o.t.replace(/&/g,'&amp;').replace(/</g,'&lt;')+' <span class="rm">remove</span>','cf-pill',o.c);});
if(a.length>1)pill('Clear all','cf-clear',function(){a.forEach(function(o){o.c();});});}
function later(){setTimeout(draw);}f.addEventListener('change',later);f.addEventListener('click',function(e){if(e.target.closest('.year-chip,.seg-b,.sf-clear'))later();});
window.addEventListener('hashchange',later);document.addEventListener('pc-state',later);draw();});})();
</script>"""
SELLERS_INDEX_JS = """<script>
// The sellers index (pages.md, Sellers; owner task w2, 3 Nov 2026): two tabs, clinics first, one filter block for both; the
// state in the hash (type, q, substance, min, check, sort, csort). Reads only the rows' data- attributes.
(function(){var tb=document.getElementById('sellers-table'),ct=document.getElementById('clinics-table'),f=document.querySelector('.sellers-filter');if(!f||(!tb&&!ct))return;
var tabs=document.querySelector('.sellers-tabs'),segs=tabs?[].slice.call(tabs.querySelectorAll('.seg-b')):[],
q=document.getElementById('sellers-q'),c=document.getElementById('sellers-clear'),m=document.querySelector('.sellers-more'),all=document.getElementById('sellers-all'),
n=document.getElementById('sellers-n'),sb=document.getElementById('sellers-sub'),mn=document.getElementById('sellers-min'),so=document.getElementById('sellers-sort'),
cs=document.getElementById('clinics-sort'),chips=[].slice.call(f.querySelectorAll('.year-chip')),
rows=tb?[].slice.call(tb.tBodies[0].rows):[],crows=ct?[].slice.call(ct.tBodies[0].rows):[],secS=document.getElementById('shops'),secC=document.getElementById('clinics'),
open=false,FIRST=FIRST_N,type=ct?'clinics':'shops';
rows.concat(crows).forEach(function(r,i){r._i=i;});
function num(r,k){var v=r.getAttribute('data-'+k);return v===''||v===null?null:parseFloat(v);}
function has(r,k,v){return(' '+r.getAttribute('data-'+k)+' ').indexOf(' '+v+' ')>=0;}
var SORT={checks:function(a,b){return a._i-b._i;},products:function(a,b){return num(b,'p')-num(a,'p')||a._i-b._i;},
price:function(a,b){var x=num(a,'m'),y=num(b,'m');return x===null?(y===null?a._i-b._i:1):y===null?-1:x-y||a._i-b._i;},
name:function(a,b){return a.getAttribute('data-n').localeCompare(b.getAttribute('data-n'));},
since:function(a,b){return a.getAttribute('data-t').localeCompare(b.getAttribute('data-t'))||a._i-b._i;},
low:function(a,b){var x=num(a,'low'),y=num(b,'low');return x===null?(y===null?a._i-b._i:1):y===null?-1:x-y||a._i-b._i;}};
function opt(el,v){return!!el&&!!el.querySelector('option[value="'+v+'"]');}
function on(){return chips.filter(function(x){return x.getAttribute('aria-pressed')==='true'&&!x.hidden;}).map(function(x){return x.getAttribute('data-check');});}
function hit(r,s,u,k,cks){return!r.hasAttribute('data-state-out')&&(!s||r.cells[0].textContent.toLowerCase().indexOf(s)>=0)&&(!u||has(r,'subs',u))&&num(r,'s')>=k
&&cks.every(function(x){return has(r,'c',x);});}
function save(){var h=[],cks=on();if(type==='shops'&&ct)h.push('type=shops');if(q.value.trim())h.push('q='+encodeURIComponent(q.value.trim()));if(sb.value)h.push('substance='+sb.value);
if(mn.value!=='0')h.push('min='+mn.value);if(cks.length)h.push('check='+cks.join(','));if(so&&so.value!=='checks')h.push('sort='+so.value);
if(cs&&cs.value!=='checks')h.push('csort='+cs.value);var u=location.pathname+location.search+(h.length?'#'+h.join('&'):'');
if(u!==location.pathname+location.search+location.hash)history.replaceState(null,'',u);}
function load(){var hs=location.hash.slice(1);
if(hs.indexOf('=')<0){if(hs==='shops'&&tb)type='shops';else if(hs==='clinics'&&ct)type='clinics';return;}
var P=new URLSearchParams(hs),cks=(P.get('check')||'').split(','),t=P.get('type');
q.value=P.get('q')||'';sb.value=opt(sb,P.get('substance'))?P.get('substance'):'';mn.value=opt(mn,P.get('min'))?P.get('min'):'0';
if(so)so.value=opt(so,P.get('sort'))?P.get('sort'):'checks';if(cs)cs.value=opt(cs,P.get('csort'))?P.get('csort'):'checks';
chips.forEach(function(x){x.setAttribute('aria-pressed',cks.indexOf(x.getAttribute('data-check'))>=0?'true':'false');});
// Home's "See all" sends type=clinic or type=shop; a substance link without a type opens the tab that carries it
type=(t==='shops'||t==='shop')&&tb?'shops':(t==='clinics'||t==='clinic')&&ct?'clinics':ct?'clinics':'shops';
if(!t&&sb.value&&ct&&tb&&!crows.some(function(r){return has(r,'subs',sb.value);}))type='shops';}
function mins(){var c=type==='clinics';[].forEach.call(mn.options,function(o){if(o.value==='5'){o.hidden=c;o.disabled=c;}if(o.value==='4')o.textContent=c?'4 of 4':'4 or more';});if(c&&mn.value==='5')mn.value='4';}
function draw(){mins();var s=q.value.trim().toLowerCase(),u=sb.value,k=parseInt(mn.value,10),cl=type==='clinics',
any=false,j=0,R=cl?crows:rows,T=cl?ct:tb;
segs.forEach(function(b){b.setAttribute('aria-pressed',b.getAttribute('data-type')===type?'true':'false');});
if(secC)secC.hidden=!cl;if(secS)secS.hidden=cl;
[].forEach.call(f.querySelectorAll('.sort-shops'),function(x){x.hidden=cl;});[].forEach.call(f.querySelectorAll('.sort-clinics'),function(x){x.hidden=!cl;});
chips.forEach(function(x){var v=x.getAttribute(cl?'data-nc':'data-ns');x.hidden=cl&&x.getAttribute('data-check')==='lab';x.querySelector('.chip-n').textContent=v;
x.disabled=v==='0'&&x.getAttribute('aria-pressed')!=='true';});
var cks=on();any=!!(s||u||k||cks.length);
R.sort(SORT[cl?cs.value:so.value]).forEach(function(r){T.tBodies[0].appendChild(r);var ok=hit(r,s,u,k,cks);
r.hidden=!ok||(!cl&&!open&&!any&&j>=FIRST);if(ok)j++;r.style.opacity=1;});
if(m)m.hidden=cl||open||any||rows.length<=FIRST;n.textContent=any?j+' of '+R.length+(cl?' clinics':' shops')+' match.':'';}
function ch(){draw();save();}
f.hidden=false;if(tabs)tabs.hidden=false;load();
q.addEventListener('input',ch);[sb,mn,so,cs].forEach(function(x){if(x)x.addEventListener('change',ch);});
chips.forEach(function(x){x.addEventListener('click',function(){x.setAttribute('aria-pressed',x.getAttribute('aria-pressed')==='true'?'false':'true');ch();});});
segs.forEach(function(b){b.addEventListener('click',function(){type=b.getAttribute('data-type');ch();});});
c.addEventListener('click',function(){q.value='';sb.value='';mn.value='0';chips.forEach(function(x){x.setAttribute('aria-pressed','false');});ch();q.focus();});
window.addEventListener('hashchange',function(){load();draw();});
document.addEventListener('pc-state',draw);
if(all)all.addEventListener('click',function(){open=true;draw();});draw();})();
</script>""".replace("FIRST_N", str(SELLERS_FIRST))


def subs_words(names, total=None, n=3):
    """"BPC-157, TB-500, GHK-Cu and 35 more": the first names, then how many more of `total` (default: the names)."""
    short = [re.sub(r" *\(.*\)$", "", sub_label(x)) for x in names]
    rest = max(total or 0, len(short)) - min(n, len(short))
    return ", ".join(short[:n]) + (f" and {rest} more" if rest > 0 else "") if short else "Not named"


def check_bar(r):
    """"4 of 5" (a clinic: "3 of 4") and the seller's checks as a bar of miniature marks (the Background check card's chips at 10px; pages.md,
    Sellers), each spoken."""
    marks = "".join(f'<span class="chip chip-{"ok" if r.get(k) else "neutral"} mark-{"yes" if r.get(k) else "no"}">'
                    f'<span class="vh">{t}: {"yes" if r.get(k) else "no"}</span></span>' for k, t in seller_checks(r))
    # the chip on its own line, so the narrow checks column of /sellers/ keeps its width (Visit stays in view at 1440)
    chip = rating_chip(r)
    chip = f'<span class="sub">{chip}</span>' if chip else ""
    return f'{chip}<span class="num">{score_of(r)} of {out_of(r)}</span><span class="check-bar">{marks}</span>{missing_line(r)}'


MISSING_NAME = {"score_registered_company": "State registry"}


def missing_line(r, page=False):
    """ "Missing: <check>" under an "x of y" (queue block 55, point 7; ODOBRENO DIZAJN + SEO + PRAVILA - Karlo - 20.11.2026),
    the second line of the same cell: one check by name; two or more as "Missing: N checks", their names in the HTML
    in the HTML (a title on hover, spoken). Nothing when every check is met or the seller has no score."""
    if score_of(r) is None:
        return ""
    # a seller with an FDA letter shows the letter, never "Missing: No FDA letter" (queue block 56, point 1)
    letter = ""
    if not r.get("score_no_fda_letter"):
        on = newest_letter(r)
        letter = f'<span class="sub missing">FDA letter{", " + nice_date(on[:10]) if on else ""}</span>'
    # short names, so the line stays narrow in the /sellers/ table (owner: no overflow at 1440)
    # on the seller page a missed state registry adds "· not used in the rating" (owner, 23 Nov 2026); lists stay short
    # (its own line, so the score box keeps its width: /sellers/zealthy/ at 1024, tools/check_layout.js)
    miss = [MISSING_NAME.get(k, t) + (NOT_RATED.replace(" \u00b7 ", " \u00b7<br>") if page and k == RATING.REGISTRY else "")
            for k, t in seller_checks(r) if not r.get(k) and k != "score_no_fda_letter"]
    if not miss:
        return letter
    if len(miss) == 1:
        return letter + f'<span class="sub missing">Missing: {miss[0]}</span>'
    # the names on hover (title) and for screen readers; a tap target waits for book part 2f (a <details> summary is
    # under 44px without its CSS, tools/check_layout.js)
    names = ", ".join(x.replace("<br>", " ") for x in miss)
    return letter + (f'<span class="sub missing" title="{names}">Missing: {len(miss)} checks'
            f'<span class="vh">: {names}</span></span>')


def shop_top_substance(r):
    """A research-use shop's most-listed substance (site.seller_substances.listing_count; ties: the name A to Z), for its
    legal option (owner, block 59 Q2 B, 22 Nov 2026). None: no listings."""
    rows = [x for x in SELLER_SUBS.get(r["seller_slug"], []) if x.get("substance_slug")]
    if not rows:
        return None
    return min(rows, key=lambda x: (-(x.get("listing_count") or 0), sub_label(x["substance_slug"]).lower()))["substance_slug"]


def shop_legal_line(r):
    """The legal option on a research-use shop's page (owner, block 59 Q2 B, 22 Nov 2026): the site.legal_alternatives row
    of its most-listed substance, "Legal option: <substance> on prescription at <clinic>, from $X/mo", no button (tools/check.py, paid rule: no green
    button on a research-use shop's page; the clinic's name opens our page on it). "": that substance has none."""
    s = shop_top_substance(r)
    alt = LEGAL_ALTERNATIVES.get(s) if s else None
    if not alt:
        return ""
    if alt.get("option_kind") == "fda_approved_drug":
        return legal_alt_text([alt], button=False)
    # owner's words, 23 Nov 2026: "Legal option: <substance> on prescription at <clinic>, from $X/mo on a 12-month plan
    # ($Y/mo month to month)"; one price only: "..., from $X/mo"
    sub = escape(alt.get("substance_name") or sub_label(s))
    who = clinic_link(alt["seller_slug"], seller_base(alt.get("seller_name") or ""), True) if alt.get("seller_slug") else ""
    head = f"Legal option: {sub} on prescription at {who}"
    pl = legal_plan(alt)
    price = pl.get("price_monthly") if pl else alt.get("lowest_monthly")
    if price is None:
        return f"{head}, priced per order"
    num = lambda x: f'<span class="num">{usd(x)}/mo</span>'
    if pl and pl.get("price_standard") is not None and pl.get("lowest_commitment_months"):
        return (f'{head}, from {num(price)} on a {int(pl["lowest_commitment_months"])}\u2011month plan '
                f'({num(pl["price_standard"])} month to month)')
    return f"{head}, from {num(price)}"


def rating_block(r):
    """The rating at the top of a seller page (queue block 59, point 2): the chip, the one-line reason, "Checked <date>",
    "Not a safety grade or medical advice" and the link to /how-we-rate/#rating. A research-use shop adds its checks
    count and the legal option for its most-listed substance (shop_legal_line)."""
    x = seller_rating(r)
    if not x:
        return ""
    why = x["reason"] + "".join(f" {n}." for n in x["notes"])
    extra = ""
    if x["key"] == "lab":
        why += f" {score_of(r)} of {out_of(r)} checks met."
        gl = shop_legal_line(r)
        extra = f'<p class="small opt-legal">{gl}</p>' if gl else ""
    # Seller head D (wave1.md; ODOBRENO DIZAJN - Karlo - 25. 11. 2026 - seller head D): the block sits in the checks box;
    # the note is the chip's Tooltip, kept in the HTML; the author line on the left carries the date
    return (f'<div class="seller-rating"><p class="seller-kind">Is {search_name(r)} legit? {rating_chip(r)}</p>'
            f'<p class="small rating-note" role="tooltip">Not a safety grade or medical advice. <a href="/how-we-rate/#rating">How we rate</a></p>'
            f'<p class="small rating-why">{why}</p>{extra}</div>')


ACT_TH = '<th scope="col"><span class="vh">Our page</span></th>'


def sellers_index():
    """/sellers/ (pages.md, Sellers; Sellers v2, sellers-list.md, owner prototype 18 Nov 2026): two tabs, the online clinics
    first, then the shops, with the Filter column (sellers_list.py)."""
    import sellers_list
    return sellers_list.page(sys.modules[__name__])


def clinics_directory(clinics):
    """The online clinics table on /sellers/ (pages.md, Sellers): the first tab, first in the HTML."""
    if not clinics:
        return ""
    me = sys.modules[__name__]
    trs = []
    for r in clinics:
        plans = clinic_plan_rows(r)
        low = min((float(p["price_monthly"]) for p in plans), default=None)
        trs.append(f'<tr{state_attrs(r["seller_slug"])} data-c="{" ".join([met_checks(r)] + filter_tokens("sellers", r["seller_slug"])).strip()}" data-s="{r["score"]}" data-subs="{" ".join(clinic_subs(r))}" data-low="{low if low is not None else ""}">'
                   f'<td><span class="cell-pic">{parts.tile(r["seller_slug"], seller_base(seller_name(r)), 40, seller=r)}<a class="name" href="/sellers/{r["seller_slug"]}/">{seller_name(r)}</a></span></td>'
                   f'<td data-l="What it prescribes">{escape(subs_words(sorted(clinic_subs(r), key=lambda x: sub_label(x).lower())))}</td>'
                   f'<td class="num" data-l="From">{usd(low) + "/mo" if low is not None else "unknown"}</td>'
                   f'<td data-l="Checks">{check_bar(r)}</td><td data-l="FDA letters">{home.where_letters(me, r)}</td>'
                   f'<td class="act">{clinic_button(r["seller_slug"], "See plans", in_table=True)}</td></tr>')
    return f"""
    <section class="sellers-sec" id="clinics" aria-labelledby="clinics-h">
      <h2 id="clinics-h" class="h-sources">Online clinics</h2>{STATE_N}
      <div class="tbl-wrap"><table class="tbl tbl-cards tbl-sellers tbl-where" id="clinics-table"><caption class="vh">Online clinics, most checks first</caption>
        <thead><tr><th scope="col">Clinic</th><th scope="col">What it prescribes</th><th scope="col">From</th><th scope="col">Checks</th><th scope="col">FDA letters</th>{ACT_TH}</tr></thead>
        <tbody>{"".join(trs)}</tbody>
      </table></div>
      <p class="small sellers-note">Online clinics publish no lab reports, so a clinic is checked on four facts, a shop on five. A score is never compared across the two kinds.</p>
    </section>"""


# 404 (pages.md, 404; owner task 2 Nov 2026): the goal pages, then the sections that exist, and the search line.
_NF_MORE = [("/sellers/", "Sellers we track", PROFILES), ("/peptides/", "Peptides A to Z", PEPTIDE_SLUGS), ("/learn/", "Guides", True)]
NOT_FOUND = f"""
<section class="page"><div class="wrap prose">
<h1>This page doesn't exist</h1>
<p class="lede">The link may be old or mistyped. Try the search above.</p>
<div class="btn-row"><a class="btn btn-ink" href="/">Go to the home page</a></div>
<ul class="nf-links">{"".join(f'<li><a href="{goal_href(g)}">{g["label"]}</a></li>' for g in CHOOSER_GOALS)}</ul>
<ul class="nf-links">{"".join(f'<li><a href="{u}">{t}</a></li>' for u, t, ok in _NF_MORE if ok)}</ul>
</div></section>
"""

# Home sits at its 60 KB limit (tools/check.py): its source indentation goes (queue block 35, 12 Nov 2026: the spoken "opens in a
# new tab" on its paid link tipped it over); a line break stays where the indent was, so nothing on the page moves.
HOME = re.sub(r"\n[ \t]+", "\n", HOME)

PAGES = [
    ("/", "index.html", f"{HOME_H1} | Peptide Chooser",
     HOME_DESC, HOME, home_goal_schema(), None),
    ("/about/", "about/index.html", "About Peptide Chooser",
     "Peptide Chooser is an independent site that compares peptide products and sellers for people in the United States.", ABOUT, ABOUT_SCHEMA, [("/about/", "About")]),
    ("/how-we-rate/", "how-we-rate/index.html", "How we rate peptide products and sellers | Peptide Chooser",
     "The checks Peptide Chooser runs on every peptide seller (lab reports for shops, FDA letters, company, legal pages, fresh prices) and how goal pages are built.", HOW, "", [("/how-we-rate/", "How we rate")]),
    ("/contact/", "contact/index.html", "Contact | Peptide Chooser",
     "Email Peptide Chooser for corrections with a source, questions about a listing, press and partnerships. We cannot answer personal medical questions.", CONTACT, "", [("/contact/", "Contact")]),
    ("/disclosure/", "disclosure/index.html", "Affiliate and medical disclosure | Peptide Chooser",
     "How Peptide Chooser earns money through labeled paid links, why commissions never change a rating, and why nothing on the site is medical advice.", DISCLOSURE, "", [("/disclosure/", "Disclosure")]),
    ("/privacy/", "privacy/index.html", "Privacy policy | Peptide Chooser",
     "What information Peptide Chooser collects when you visit or email us, how long we keep it, your rights, and how to contact us about your data.", PRIVACY, "", [("/privacy/", "Privacy")]),
    ("/corrections/", "corrections/index.html", "Mistakes we fixed | Peptide Chooser",
     "Every factual error Peptide Chooser has corrected, with the date, what was wrong and what changed. Send corrections with a source and we list the fix here.", CORRECTIONS, "", [("/corrections/", "Corrections")]),
]

if LETTERS_ALL:
    _d = DATA["pulled_at"][:10]
    PAGES.append(("/fda-warning-letters/", "fda-warning-letters/index.html", "FDA warning letters to peptide sellers | Peptide Chooser",
                  f"Every FDA warning letter to peptide sellers, compounders and online clinics in our database, with its date, subject and fda.gov link. Checked {nice_date(_d)}.",
                  LETTERS_PAGE, item_list_schema("FDA warning letters to peptide sellers and online clinics",
                                                 [(f'{clean(r["company_name"])}: {clean(r["letter_subject"])}', r["letter_url"]) for r in LETTERS_ALL]),
                  [("/fda-warning-letters/", "FDA warning letters")]))

for _g in ALL_GOALS:
    if _g.get("page"):
        PAGES.append((f"/{_g['slug']}/", f"{_g['slug']}/index.html", _g["title"], _g["description"],
                      category_page(_g), faq_schema(goal_faq_pairs(_g)), [(f"/{_g['slug']}/", _g["name"])]))

for _g in SUBPAGES:  # live ones from site.json, drafts with PC_DRAFTS=1
    _p = next(x for x in ALL_GOALS if x["slug"] == _g["parent"])
    PAGES.append((_g["path"], _g["path"].strip("/") + "/index.html", _g["title"], _g["description"], category_page(_g),
                  faq_schema(goal_faq_pairs(_g)), [(f"/{_p['slug']}/", _p["name"]), (_g["path"], _g["name"])]))

if PROFILES:
    PAGES.append(("/sellers/", "sellers/index.html", "Peptide sellers and their checks | Peptide Chooser",
                  (f"The {site_count('shops')} peptide shops and {site_count('clinics')} online clinics in our database, each on its own page "
                   "with background checks, products or plans and FDA warning letters.") if CLINIC_PROFILES else
                  (f"Every peptide seller in our database, {site_count('sellers')} in all, each on its own page with five background checks, "
                   "product and substance counts and FDA warning letters."),
                  sellers_index(),
                  # ItemList (owner task 2 Nov 2026): one item per seller page on our site, never the seller's own domain
                  item_list_schema("Peptide sellers and their checks",
                                   [(seller_name(r), f"{SITE}/sellers/{r['seller_slug']}/") for r in sorted(PROFILES.values(), key=lambda x: x["seller_slug"])]),
                  [("/sellers/", "Sellers")]))
    for _r in sorted(PROFILES.values(), key=lambda x: x["seller_slug"]):
        PAGES.append((f"/sellers/{_r['seller_slug']}/", f"sellers/{_r['seller_slug']}/index.html", seller_title(_r),
                      legit_description(clinic_description(_r) if _r["seller_slug"] in CLINIC_PROFILES else seller_description(_r), _r), seller_page(_r),
                      seller_org_schema(_r) + faq_schema(seller_faq_pairs(_r)[1]),
                      [("/sellers/", "Sellers"), (f"/sellers/{_r['seller_slug']}/", seller_name(_r))]))


# Site search and "Compare any two" (pages.md, Every page, Header, Search; Search; Compare; owner task 2 Nov 2026).
# /search-index.json holds one entry per page, substance with a database status and seller; the header field and /search/
# filter it in the page. /compare/ puts two clinic plans or two sellers side by side from data embedded in the page.
NOINDEX = {"/search/"}
# T4 (queue block 60, owner 22 Nov 2026, wave 1 quality fix after the core update): every comparison of two sellers
# (/compare/<seller>-vs-<seller>/) carries noindex,follow and leaves sitemap.xml and llms.txt; the page stays live, linked and
# in the site search. False puts them back in Google's index.
T4_NOINDEX = True
NOINDEX_FOLLOW = set()
# a comparison before a guide of the same name (owner UX audit, 3 Nov 2026: "BPC-157 vs TB-500" listed twice alike)
TYPE_ORDER = {"Goal": 0, "Peptide": 1, "Seller": 2, "Clinic": 3, "Comparison": 4, "Guide": 5, "Page": 6}


# the most searched first (queue block 37, owner 13 Nov 2026): no Search Console impressions per substance yet, so the
# owner's fixed list of the big ones, first = heaviest; an entry without a weight is 0
SEARCH_POP = ["semaglutide", "tirzepatide", "bpc-157", "ghk-cu", "bremelanotide", "finasteride", "minoxidil", "nad",
              "sermorelin", "tb-500"]
# one short line under each result (queue block 37): a status, never a legal sentence; anything longer is cut with an ellipsis
SEARCH_LINE_MAX = 44
SEARCH_STATUS = {"Not approved": "Not approved: research use"}


def search_line(s):
    return s if len(s) <= SEARCH_LINE_MAX else s[:SEARCH_LINE_MAX - 1].rsplit(" ", 1)[0].rstrip(",:;") + "\u2026"


def search_index():
    """{type, name, aliases, url, line} per page we have (not /search/ or the seller pages, which are Seller entries), per
    substance with a database status and per seller page. `line` is one plain line: the goal page, the substance's status,
    the seller's kind and "N of 5 checks"."""
    out = []
    goal_pages = {f"/{g['slug']}/": g for g in ALL_GOALS if g.get("page")}
    for path, _, title, desc, *_ in PAGES:
        if path in NOINDEX or path.startswith("/sellers/") and path != "/sellers/" or path.startswith("/peptides/") and path != "/peptides/":
            continue
        g = goal_pages.get(path)
        if g:
            # its options' names too (queue block 36): "Viagra" finds Sex drive, where sildenafil has no page of its own
            opts = {p["name"] for p in g["peptides"]} | {p["name"] for sp in SUBPAGES if sp.get("parent") == g["slug"] for p in sp["peptides"]}
            out.append({"type": "Goal", "name": g["label"], "aliases": sorted(({g["name"], g["short"], g["slug"].replace("-", " ")} | opts) - {g["label"]}),
                        "url": path, "line": f"Goal page, {plural(len(g['peptides']), 'option')}"})
        else:
            kind = ("Comparison" if re.match(r"/compare/[^/]+-vs-[^/]+/$", path) else
                    "Guide" if path.startswith("/learn/") and path != "/learn/" else "Page")
            out.append({"type": kind, "name": "Home" if path == "/" else title.replace(" | Peptide Chooser", ""), "aliases": [],
                        "url": path, "line": "Site page" if kind == "Page" else kind})
    for slug in PEPTIDE_SLUGS:  # a substance goes to its own page (owner task 2 Nov 2026)
        s = pep_status(slug)
        names = {r["peptide"] for r in LEGAL["rows"] if slug in (r.get("substances") or [])}
        names |= {p["name"] for g in ALL_GOALS for p in g["peptides"] if subs_of(p) == [slug]}
        names |= {sub_label(slug), slug.replace("-", " ")}
        out.append({"type": "Peptide", "name": s["name"], "aliases": sorted(names - {s["name"]}),
                    "url": f"/peptides/{slug}/", "line": SEARCH_STATUS.get(s["label"], s["label"])})
    for r in sorted(CLINIC_PROFILES.values(), key=sellers_order):
        out.append({"type": "Clinic", "name": seller_name(r), "aliases": [r["domain"]] if r.get("domain") else [],
                    "url": f"/sellers/{r['seller_slug']}/", "line": f"Online clinic, {score_of(r)} of {out_of(r)} checks"})
    for r in sorted(SHOPS.values(), key=sellers_order):
        out.append({"type": "Seller", "name": seller_name(r), "aliases": [r["domain"]] if r.get("domain") else [],
                    "url": f"/sellers/{r['seller_slug']}/", "line": f"{kind_words(r)[1]}, {r['score']} of {len(SCORE_CHECKS)} checks"})
    for e in out:
        e["line"] = search_line(e["line"])
        slug = e["url"].strip("/").split("/")[-1]
        if e["type"] == "Peptide" and slug in SEARCH_POP:
            e["pop"] = len(SEARCH_POP) - SEARCH_POP.index(slug)
    return sorted(out, key=lambda e: (TYPE_ORDER[e["type"]], e["name"].lower()))


SEARCH_PAGE_JS = """<script>
document.addEventListener('DOMContentLoaded',function(){var S=window.pcSearch,f=document.getElementById('sp-form'),inp=document.getElementById('sp-q'),
ol=document.getElementById('sp-results'),st=document.getElementById('sp-status');if(!S||!f)return;f.querySelector('.search-js').hidden=false;
inp.value=new URLSearchParams(location.search).get('q')||'';
function draw(){var v=inp.value.trim();S.load(function(d){var r=S.find(d,v,50);ol.textContent='';r.forEach(function(e){ol.appendChild(S.row(e,true));});
st.textContent=!v?'Type a peptide, a goal or a seller.':r.length?r.length+(r.length===1?' result':' results')+' for "'+v+'".':'Nothing found for "'+v+'". Browse by goal instead.';});}
inp.addEventListener('input',draw);
f.addEventListener('submit',function(e){e.preventDefault();history.replaceState(null,'','/search/'+(inp.value.trim()?'?q='+encodeURIComponent(inp.value.trim()):''));draw();});
draw();});
</script>"""


def search_page():
    # with a query the results take the first screen: its height is reserved before the first paint, so the goals strip
    # under the form does not jump when they arrive (Lighthouse, CLS 0.388, 4 Nov 2026; pages.md, Search)
    return f"""
<script>if(/[?&]q=./.test(location.search))document.documentElement.classList.add('has-q');</script>
<section class="section letters-hd search-pg">
  <div class="wrap">
    <h1>Search</h1>
    <form class="search-form" id="sp-form" action="/search/" method="get" role="search">
      <label for="sp-q">Search a peptide, a goal or a seller</label>
      <div class="search-row"><input class="input" id="sp-q" name="q" type="search" autocomplete="off"><button class="btn btn-ink" type="submit">Search</button></div>
      <div class="search-js" hidden><p class="small" id="sp-status" aria-live="polite"></p><ol class="search-results" id="sp-results"></ol></div>
      <noscript><p class="search-nojs">Search needs JavaScript; browse by goal instead.</p></noscript>
    </form>
  </div>
</section>{goals_strip("Browse by goal")}
{SEARCH_PAGE_JS}
"""


def plan_other_use(r):
    return next((u for g in ALL_GOALS for u in [other_use(g, r)] if u), "")


def compare_plan(r):
    """One clinic plan's column: the head and the six rows (pages.md, Compare)."""
    seller = escape(seller_base(r["seller_name"]))
    who = (f'<a class="name" href="/sellers/{r["seller_slug"]}/">{seller}</a>' if r["seller_slug"] in PROFILES
           else f'<span class="name">{seller}</span>')
    use = plan_other_use(r)
    chip, label = ("info", f"Brand, {use}") if use else kind_chip(r)
    n = r.get("fda_letter_count") or 0
    letter = (f'<a class="chip chip-warn chip-link" href="{letter_href(r["seller_slug"])}">FDA letter {nice_date(r["last_fda_letter_date"])}</a>'
              if n and r.get("last_fda_letter_date") else "None")
    fee = r.get("membership_fee_monthly")
    care = "Not known" if fee is None else "None, all-in" if float(fee) == 0 else f"{usd(fee)}/mo, included"
    return {"k": "plan", "h": f'{parts.tile(r["seller_slug"], seller_base(r["seller_name"]), 40, seller=PROFILES.get(r["seller_slug"]))}{who}<span class="cmp-sub">{escape(r["plan_name"])}</span>', "c": [
        ("Per month", f'<span class="num">{usd(r["price_monthly"])}/mo</span>'),
        ("Care fee", care),
        ("What it is", f'<span class="chip chip-{chip}">{label}</span>'),
        ("Substance", escape(sub_label(r["substance_slug"])) if r.get("substance_slug") else "Names no medication"),
        ("FDA letter", letter),
        ("Prices checked", nice_date(r["last_seen"]))]}


def compare_seller(r):
    """One seller's column: the head (a link to its page) and the seven rows (pages.md, Compare)."""
    marks = "".join(f'<span class="chip chip-{"ok" if r.get(k) else "neutral"} mark-{"yes" if r.get(k) else "no"}">'
                    f'<span class="vh">{t}: {"yes" if r.get(k) else "no"}</span><span aria-hidden="true">{t}</span></span>' for k, t in SCORE_CHECKS)
    ppm = per_mg_range(*compare_ppm(r))
    ppm = ppm[:1].upper() + ppm[1:]
    n = r.get("fda_letter_count")
    letters = ("None" if n == 0 else "Unknown" if n is None else
               f"{n}, the newest on {nice_date(newest_letter(r))}" if newest_letter(r) else str(n))
    state = STATES.get(r.get("entity_state") or "", r.get("entity_state") or "")
    company = ("No registered company found" if not shown_company(r) else
               f'{escape(clean(r["entity_name"]))}{", " + state if state else ""}'
               f'<span class="cmp-sub">{"State registry" if r["entity_evidence"] == "registry" else "Named in an FDA letter"}</span>')
    return {"k": "seller", "h": f'{parts.tile(r["seller_slug"], seller_base(seller_name(r)), 40, shop=True)}<a class="name" href="/sellers/{r["seller_slug"]}/">{escape(seller_name(r))}</a><span class="cmp-sub">{kind_words(r)[1]}</span>', "c": [
        ("Checks", f'<span class="score"><span class="score-n"><span class="num">{r["score"]}</span> of {len(SCORE_CHECKS)} checks</span>'
                   f'<span class="score-marks">{marks}</span></span>'),
        ("Products", str(r.get("product_count") or 0)),
        ("Substances", str(r.get("substance_count") or 0)),
        ("Per mg", ppm),
        ("FDA letters", letters),
        ("Company", company),
        ("Tracked since", nice_date(r["first_seen"]) if r.get("first_seen") else "Unknown")]}


def compare_items():
    """Every priced clinic plan ("<clinic>: <plan>", by clinic) and every seller page (by name), keyed for the URL."""
    plans = sorted((r for r in PLANS if r.get("price_monthly") is not None),
                   key=lambda r: (seller_base(r["seller_name"]).lower(), r["plan_name"].lower()))
    sellers = sorted(SHOPS.values(), key=lambda r: seller_name(r).lower())
    return ([(f'p.{r["seller_slug"]}.{r["plan_slug"]}', f'{seller_base(r["seller_name"])}: {r["plan_name"]}', compare_plan(r)) for r in plans],
            [(f's.{r["seller_slug"]}', seller_name(r), compare_seller(r)) for r in sellers])


COMPARE_JS = """<script>
// Compare any two (pages.md, Compare any two; owner task w2, 3 Nov 2026): each select becomes a text field with a
// grouped list under it (the header search's list part; arrows, Enter, Escape); two substances with a pair page open
// that page; otherwise the two columns are drawn from /compare/data.json. Without JavaScript the selects submit.
(function(){var D={},f=document.getElementById('cmp-form'),a=f.elements.a,b=f.elements.b,
out=document.getElementById('cmp-out'),p=new URLSearchParams(location.search);
function label(s){return s.selectedIndex>0?s.options[s.selectedIndex].text:'';}
function pick(sel){var w=sel.parentNode,inp=document.createElement('input'),ul=document.createElement('ul'),act=-1,res=[],id=sel.id+'-list';
inp.className='input';inp.type='text';inp.id=sel.id+'-q';inp.autocomplete='off';inp.placeholder='Type a plan, shop or substance';
inp.setAttribute('role','combobox');inp.setAttribute('aria-expanded','false');inp.setAttribute('aria-controls',id);inp.setAttribute('aria-autocomplete','list');
ul.className='search-list cmp-list';ul.id=id;ul.setAttribute('role','listbox');ul.hidden=true;
w.querySelector('label').setAttribute('for',inp.id);sel.hidden=true;sel.tabIndex=-1;w.appendChild(inp);w.appendChild(ul);
var items=[].slice.call(sel.querySelectorAll('option')).filter(function(o){return o.value;}).map(function(o){return{v:o.value,t:o.text,g:o.parentNode.label||''};});
function close(){ul.hidden=true;inp.setAttribute('aria-expanded','false');inp.removeAttribute('aria-activedescendant');act=-1;}
function choose(x){sel.value=x.v;inp.value=x.t;close();if(window.pcEv)pcEv('compare_pick',{kind:(D[x.v]||{}).k});}
// names that start with what was typed come first, then the others, each in group order
function draw(){var q=inp.value.trim().toLowerCase(),st=function(x){return q&&x.t.toLowerCase().indexOf(q)===0?0:1;};
res=items.filter(function(x){return!q||x.t.toLowerCase().indexOf(q)>=0;}).map(function(x,i){return[st(x),i,x];})
.sort(function(m,n){return m[0]-n[0]||m[1]-n[1];}).map(function(m){return m[2];}).slice(0,60);
ul.textContent='';act=-1;var g=null;res.forEach(function(x,i){if(x.g!==g){g=x.g;var h=document.createElement('li');h.className='cmp-group';h.setAttribute('role','presentation');h.textContent=g;ul.appendChild(h);}
var li=document.createElement('li');li.id=id+'-'+i;li.setAttribute('role','option');li.setAttribute('aria-selected','false');li.textContent=x.t;
li.addEventListener('mousedown',function(e){e.preventDefault();choose(x);});ul.appendChild(li);});
if(!res.length){var n=document.createElement('li');n.className='search-none';n.textContent='No match.';ul.appendChild(n);}
ul.hidden=false;inp.setAttribute('aria-expanded','true');}
function mark(i){var o=ul.querySelectorAll('[role=option]');if(!o.length)return;act=(i+o.length)%o.length;
for(var j=0;j<o.length;j++)o[j].setAttribute('aria-selected',j===act?'true':'false');inp.setAttribute('aria-activedescendant',o[act].id);o[act].scrollIntoView({block:'nearest'});}
inp.addEventListener('input',function(){sel.value='';draw();});inp.addEventListener('focus',draw);
inp.addEventListener('keydown',function(e){if(e.key==='ArrowDown'){e.preventDefault();if(ul.hidden)draw();else mark(act+1);}
else if(e.key==='ArrowUp'){e.preventDefault();mark(act-1);}
else if(e.key==='Enter'&&!ul.hidden&&act>=0){e.preventDefault();choose(res[act]);}
else if(e.key==='Escape'&&!ul.hidden){e.preventDefault();close();}});
inp.addEventListener('blur',function(){setTimeout(close,100);});
return function(){inp.value=label(sel);};}
var sa=pick(a),sb=pick(b);
function pair(){var P=D._pairs||{};return P[a.value+'|'+b.value]||P[b.value+'|'+a.value];}
function show(){var x=D[a.value],y=D[b.value];if(!x||!y){out.innerHTML='<p class="cmp-note">Choose two to see them side by side.</p>';return;}
if(x.k!==y.k){out.innerHTML='<p class="cmp-note">Choose two of the same kind: two clinic plans, two shops or two substances.</p>';return;}
var h='<table class="cmp"><caption class="vh">'+label(a)+' and '+label(b)+'</caption><thead><tr><td></td><th scope="col">'+x.h+'</th><th scope="col">'+y.h+'</th></tr></thead><tbody>';
x.c.forEach(function(c,i){h+='<tr><th scope="row">'+c[0]+'</th><td>'+c[1]+'</td><td>'+y.c[i][1]+'</td></tr>';});
out.innerHTML=h+'</tbody></table>';}
f.addEventListener('submit',function(e){e.preventDefault();var to=pair();if(to){location.href=to;return;}
history.replaceState(null,'','/compare/?a='+encodeURIComponent(a.value)+'&b='+encodeURIComponent(b.value));show();});
out.hidden=false;out.innerHTML='<p class="cmp-note">Loading the plans, shops and substances.</p>';
// the facts load once, after the page (/compare/data.json), so the page itself stays small (design/site-polish)
fetch('/compare/data.json').then(function(r){return r.json();}).then(function(d){D=d;
if(D[p.get('a')])a.value=p.get('a');if(D[p.get('b')])b.value=p.get('b');sa();sb();show();})
.catch(function(){out.innerHTML='<p class="cmp-note">The comparison could not load. Open each seller from <a href="/sellers/">the sellers we track</a>.</p>';});})();
</script>"""


COMPARE_DATA = ""


def compare_page():
    plans, sellers = compare_items()
    data = {k: v for k, _, v in plans + sellers}
    opts = lambda items: "".join(f'<option value="{k}">{escape(label)}</option>' for k, label, _ in items)
    # three groups (owner task w2, 3 Nov 2026): the substances join after the pair pages are built (cmp_links_in)
    groups = ((f'<optgroup label="Online clinic plans">{opts(plans)}</optgroup>' if plans else "")
              + (f'<optgroup label="Research-use shops">{opts(sellers)}</optgroup>' if sellers else "") + "<!--cmp-subs-->")
    select = lambda name, label: (f'<div class="cmp-field"><label for="cmp-{name}">{label}</label><select class="input" id="cmp-{name}" name="{name}">'
                                  f'<option value="">Choose a plan, shop or substance</option>{groups}</select></div>')
    checked = max([r["last_seen"] for r in PLANS if r.get("last_seen")] + [r["score_checked_on"] for r in PROFILES.values() if r.get("score_checked_on")], default="")
    global COMPARE_DATA
    COMPARE_DATA = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return f"""
<section class="section letters-hd">
  <div class="wrap">
    <h1>Compare any two plans or sellers</h1>
    <p class="lede">Pick two online clinic plans, two peptide shops or two substances and see them side by side: price and care fee for a plan; the five checks, products, price per mg and FDA letters for a shop; FDA status, prices and letters for a substance. Seller names open our page on the seller.</p>
    <p class="letters-stamp">{f'<span class="stamp">Checked {nice_date(checked)}</span>' if checked else ""}<span class="small">{plural(site_count("plans"), "clinic plan")} and {plural(site_count("sellers"), "seller")}.</span></p>
  </div>
</section>
<section class="band-2" id="compare-two">
  <div class="wrap">
    <form class="cmp-form" id="cmp-form" action="/compare/" method="get">
      {select("a", "First")}{select("b", "Second")}
      <button class="btn btn-ink" type="submit">Compare</button>
    </form>
    <noscript><p class="cmp-note">The side by side view needs JavaScript. Without it, open each seller from <a href="/sellers/">the sellers we track</a>.</p></noscript>
    <div class="cmp-out" id="cmp-out" aria-live="polite" hidden></div>
    <p class="small" style="margin-top:16px">Checks are facts we hold about the seller, not a safety or quality grade. <a href="/how-we-rate/">How we rate</a></p>
  </div>
</section>
{COMPARE_JS}
"""


PAGES.append(("/search/", "search/index.html", "Search | Peptide Chooser",
              "Search Peptide Chooser for a peptide, a goal or a seller: FDA status, background checks and prices from our data, each with a link to its page.",
              search_page(), "", [("/search/", "Search")]))
if PLANS or PROFILES:
    PAGES.append(("/compare/", "compare/index.html", "Compare any two plans or sellers | Peptide Chooser",
                  "Put two online clinic plans or two peptide sellers side by side: monthly price, care fee, five background checks and FDA warning letters, from our data.",
                  compare_page(), "", [("/compare/", "Compare any two")]))


# Peptide pages (pages.md, Peptide and Peptides; owner task 2 Nov 2026): /peptides/ and one page per substance in
# PEPTIDE_SLUGS, everything from data; a missing fact drops its block. No dose anywhere, no link to a shop or a clinic.
REGIME_WORDS = {"fda_approval": "Drugs@FDA", "fda_503a_category": "503A list", "fda_cat2_safety": "Category 2 list",
                "fda_nomination_withdrawn": "503A nomination", "fda_shortage": "Shortage list",
                "hhs_503a_interim": "HHS compounding policy"}
VALUE_WORDS = {"approved": "approved", "category_1": "category 1", "category_2": "category 2", "category_3": "category 3",
               "withdrawn": "withdrawn", "listed": "listed", "enforcement_discretion": "listed", "in_shortage": "in shortage", "to_be_discontinued": "to be discontinued"}
# forms read off the shops' product names and the clinics' plan forms (only words we find; nothing is guessed)
FORM_WORDS = [("nasal spray", "nasal spray"), ("spray", "spray"), ("capsule", "capsule"), ("serum", "serum"), ("cream", "cream"),
              ("tablet", "tablet"), ("powder", "powder"), ("vial", "vial"), ("pen", "pen")]
PLAN_FORMS = {"injection_vial": "vial", "pen": "pen", "tablet": "tablet", "capsule": "capsule", "topical": "topical", "solution": "topical"}


def pep_status(slug):
    """The substance's status as the legal tables show it: the database's, else its own hand-written row, with the
    source url and the date. None without either."""
    s = db_status(slug)
    if s:
        return dict(s, hand=False)
    r = hand_legal(slug)
    if not r:
        return None
    src = r.get("source") or next(x for x in LEGAL["sources"] if x["n"] == r["src"])  # a waiting row's own source
    name = re.sub(r"\s*\(.*\)", "", r["peptide"]) if r.get("substances") == [slug] else substance_name(slug)
    return {"chip": r["chip"], "label": r["status"], "sentence": r["note"], "name": name, "url": src["url"],
            "seen": r.get("checked") or LEGAL["checked"], "hand": True}


def pep_name(slug):
    """The page's name: the database's name for the substance, else the hand row's (without its brands)."""
    s = pep_status(slug)
    db = next((r["canonical_name"] for r in LEGAL_DB or [] if r["substance_slug"] == slug), None)
    return db or s["name"]


def pep_short(slug):
    """The name for titles: without a bracket ("TB-500 (thymosin beta-4 fragment 17-23)" -> "TB-500")."""
    return re.sub(r"\s*\(.*\)", "", pep_name(slug)).strip()


def pep_group(s):
    return "approved" if s["label"] == "FDA approved" else "cosmetic" if s["chip"] == "info" else "not"


def pep_goals(slug):
    """(goal, option) for every option row on a goal page that carries the substance, in the goals' order."""
    return [(g, p) for g in ALL_GOALS if g.get("page") for p in g["peptides"] if slug in subs_of(p)]


def pep_shops(slug):
    """The window's rows (shops only, the same ten), never for an FDA-approved substance (no window there)."""
    s = pep_status(slug)
    return [] if pep_group(s) == "approved" else seller_rows(slug, "research")  # the research-use window's rows


def pep_low_shop(slug):
    """The lowest price per mg among the shops shown, within the /compare/ band ($0.01 to $100/mg), or None."""
    rows = [r for r in pep_shops(slug) if r.get("price_per_mg") is not None and PPM_LOW <= r["price_per_mg"] <= PPM_HIGH]
    return min(rows, key=lambda r: (r["price_per_mg"], r["seller_slug"]), default=None)


def pep_plans(slug):
    return sorted((r for r in PLANS if on_sub(r, {slug}) and r.get("price_monthly") is not None),
                  key=lambda r: (float(r["price_monthly"]), r["seller_name"], r["plan_name"]))


def pep_clinic_plans(slug):
    """The clinic plans of a substance that is not an approved drug, at clinics with a page of ours, cheapest first."""
    return [r for r in pep_plans(slug) if r["seller_slug"] in PROFILES] if pep_group(pep_status(slug)) == "not" else []


def pep_order_plans(slug):
    """The per-order plans of one substance that is not an approved drug (spec 0023: price_per_order, never a monthly figure),
    at clinics with a page of ours, cheapest order first; a plan covering several medicines is left out (queue block 49)."""
    if pep_group(pep_status(slug)) != "not":
        return []
    return sorted((r for r in PER_ORDER_PLANS if plan_subs(r) == {slug} and r["seller_slug"] in PROFILES),
                  key=lambda r: (order_cost(r), r["seller_name"], r["plan_name"]))




def order_words(r):
    """"$299.99 for 2 vials at Precision Telemed", ", fees included" when a per-order fee is in the figure."""
    qty = escape(r["order_quantity"]) if r.get("order_quantity") else "one order"
    fee = ", fees included" if float(r.get("fee_per_order") or 0) > 0 else ""
    return f'{usd(order_cost(r))} for {qty} at {clinic_link(r["seller_slug"], seller_base(r["seller_name"]), True)}{fee}'


guides.gate(sys.modules[__name__])  # guides whose data is missing are dropped before any page links to them


def pep_low_plan(slug):
    """The cheapest plan of the brand medicine or its generic: a pharmacy-made copy, or a plan of unknown kind, is not the
    approved product (the goal pages' rule, owner 31 Oct 2026; task 21, 8 Nov 2026). None without one."""
    return next((r for r in pep_plans(slug) if r.get("product_kind") in BRAND_KINDS), None)


def pep_forms(slug):
    names = [clean(f'{r["product_name"]} {r.get("variant_title") or ""}').lower() for r in pep_shops(slug)]
    found = []
    for n in names:
        for word, form in FORM_WORDS:
            if word in n and form not in found and not (form == "spray" and "nasal spray" in found):
                found.append(form)
                break
    found += [PLAN_FORMS[r["dosage_form"]] for r in pep_plans(slug) if PLAN_FORMS.get(r.get("dosage_form") or "")]
    return list(dict.fromkeys(found))


def pep_rx(slug, s):
    """Prescription needed, from the status: an approved medicine needs one unless the goal page sells it over the counter."""
    group = pep_group(s)
    if group == "approved":
        otc = any("over the counter" in p["how"].lower() for _, p in pep_goals(slug) if subs_of(p) == [slug])
        return ("No, sold over the counter", "Over the counter") if otc else ("Yes", "Prescription")
    if group == "cosmetic":
        return "No, sold as a cosmetic", ""
    if s["label"] == "Pharmacy-made" or pep_clinic_plans(slug):  # online clinics prescribe it (owner queue block 13)
        return "Yes, when a pharmacy compounds it", "Prescription"
    return "Not applicable: not approved for use in people", "Research-use"


def pep_db_rows(slug):
    return [r for r in LEGAL_DB or [] if r["substance_slug"] == slug]


def pep_answer(slug, first=None):
    """The short answer, one sentence per fact, each with its link; a missing fact drops its sentence. The price sentence
    names the seller shown first in "Where to get it" (`first`; owner task 3 Nov 2026), else the cheapest."""
    s = pep_status(slug)
    host = source_word(s["url"])
    links = (" and ".join(f'<a href="{escape(x["url"])}" rel="nofollow">{source_word(x["url"])}</a>' for x in s["routes"])
             if s.get("routes") else f'<a href="{escape(s["url"])}" rel="nofollow">{host}</a>')
    out = [f'{s["label"]}: {s["sentence"]}. {links}, {nice_date(s["seen"])}.']
    n = len(pep_status_rows(slug))
    if n > 1:  # several current rows, each a line in the facts card (owner task 2 Nov 2026)
        who = "The FDA lists it" if not any(r["regime"] == "hhs_503a_interim" for r in pep_status_rows(slug)) else "The FDA and HHS list it"
        out.append(f'{who} in {n} places; <a href="#facts-h">see the facts</a>.')
    goals = list(dict.fromkeys(g["slug"] for g, _ in pep_goals(slug)))
    if goals:
        gs = [next(g for g in ALL_GOALS if g["slug"] == x) for x in goals]
        links = [f'<a href="/{g["slug"]}/">{g["name"].lower()}</a>' for g in gs]
        joined = links[0] if len(links) == 1 else ", ".join(links[:-1]) + " and " + links[-1]
        out.append(f'Our {joined} page{"s list" if len(links) > 1 else " lists"} it.')
    cp = pep_clinic_plans(slug)
    if cp:  # clinics first, as in "Where to get it" (design/pages/peptide.md, PR #142)
        r = cp[0]
        out.append(f'The cheapest online clinic plan we track is {usd(r["price_monthly"])}/mo '
                   f'({clinic_link(r["seller_slug"], seller_base(r["seller_name"]), True)}, {clean(r["plan_name"])}), checked '
                   f'{nice_date(r["last_seen"])}; it is not an FDA-approved product.')
    low = first if first is not None and pep_group(s) != "approved" and first.get("price_per_mg") is not None else (pep_low_shop(slug) if first is None else None)
    if low:
        n = len({r["seller_slug"] for r in pep_shops(slug)})
        seen = low.get("price_observed_at") or low.get("last_seen")
        sc = SELLERS.get(low["seller_slug"], {}).get("score")
        out.append(f'The best-checked of the {plural(n, "shop")} shown below{f" ({sc} of {len(SCORE_CHECKS)} checks)" if sc is not None else ""} lists it at {per_mg(low["price_per_mg"])}/mg '
                   f'({clinic_link(low["seller_slug"], seller_base(clean(SELLERS.get(low["seller_slug"], {}).get("seller_name") or low["seller_name"])), True)})'
                   f'{", checked " + nice_date(seen) if seen else ""}.')
    n = len(LETTER_SUBS.get(slug, [])) if pep_group(s) != "approved" else 0
    # an approved medicine's letters are about sellers, not its approval: the count stays in the letters section (owner
    # UX audit B15, 3 Nov 2026)
    if n:  # the count of letters that name it (owner task 2 Nov 2026), linking the section below
        out.append(f'<a href="#letters">{plural(n, "FDA warning letter")}</a> name{"s" if n == 1 else ""} it.')
    p = (first or pep_low_plan(slug)) if pep_group(s) == "approved" else None
    if p:
        # "The first plan below" only while the cheapest stands first: a clinic with a paid link may stand above it (block 33)
        top = WHERE_TOP.get(slug, True)
        out.append(f'{"The first plan below, the" if top else "The"} lowest {"compounded plan" if p.get("product_kind") == "compounded" else "monthly plan, whose kind the seller does not say," if p.get("product_kind") == "not_stated" else "monthly plan that is not compounded"} at the {clinic_word([p])} we track{"," if top else ""} is {usd(p["price_monthly"])} '
                   f'({clinic_link(p["seller_slug"], seller_base(p["seller_name"]), True)}, {clean(p["plan_name"])}), checked {nice_date(p["last_seen"])}.')
    return out


def pep_checked(slug):
    s = pep_status(slug)
    dates = [s["seen"]] + [r.get("price_observed_at") or r.get("last_seen") or "" for r in pep_shops(slug)]
    dates += [r["last_seen"] for r in pep_plans(slug)] if pep_group(s) == "approved" else []
    return max(d for d in dates if d)


def pep_title(slug):
    n = pep_short(slug)
    for t in (f"{n}: FDA status, prices and where it is sold | Peptide Chooser", f"{n}: FDA status, prices and where it is sold",
              f"{n}: FDA status and prices | Peptide Chooser", f"{n}: FDA status and prices"):
        if len(t) <= 60:
            return t
    return n


def pep_description(slug):
    """110 to 160 characters from the same facts: status, the price, the goal pages, the check date."""
    s, n = pep_status(slug), pep_short(slug)
    # the HHS policy's long note does not fit a description; its short form does (legal.hhs_policy.meta)
    parts = [us_dates(f'{n}{f" ({NAMES[slug][0]})" if NAMES.get(slug) else ""}: {s["label"]}, {HHS["meta"] if HHS and s["sentence"] in (HHS["note"], HHS["note_many"]) else s.get("meta") or s["sentence"]}.')]
    low = pep_low_shop(slug)
    plan = pep_low_plan(slug) if pep_group(s) == "approved" else None
    if low:
        parts.append(f'Lowest shop price {per_mg(low["price_per_mg"])}/mg.')
    elif plan:
        parts.append(f'Online clinic plans from {usd(plan["price_monthly"])} a month.')
    goals = list(dict.fromkeys(g["name"].lower() for g, _ in pep_goals(slug)))
    if goals:
        # a goal name with "and" in it ("muscle and hormones") names each page apart (queue block 21: "On our muscle and
        # hormones and growth hormone pages")
        two = goals[:2]
        parts.append(f'On our {two[0]} page and our {two[1]} page.' if len(two) > 1 and any(" and " in x for x in two)
                     else f'On our {" and ".join(two)} page{"s" if len(two) > 1 else ""}.')
    brands = sorted({brand_base(a["brand_name"]) for a in APPROVED_DB if a["substance_slug"] == slug and a.get("brand_name")}
                    - {n.split()[0].title()})
    if brands and pep_group(s) == "approved":
        parts.append(f'Approved brand{"s" if len(brands) > 1 else ""}: {", ".join(brands[:3])}.')
    # too short for the 110-character rule (vardenafil, task 26, 9 Nov 2026: no goal page, no brand or generic plan): the clinic
    # table's own count line, a fact the page shows
    if len(" ".join(parts + ["Checked Sep 30, 2026."])) < 110 and pep_plans(slug):
        parts.append(f'{plural(len(pep_plans(slug)), "plan")} at the online clinics we track.')
    # still too short with no plan (queue block 57, 21 Nov 2026, after "We compare and never sell." went): the letters
    # section's own count line, with the name while it fits and "it" when the name would push the date out
    if len(" ".join(parts + ["Checked Sep 30, 2026."])) < 110 and LETTERS_ALL and LETTER_SUBS_ON:
        k = len(LETTER_SUBS.get(slug, []))
        line = lambda who: (f'{plural(k, "FDA warning letter")} name{"s" if k == 1 else ""} {who}.' if k
                            else f"No FDA warning letter we track names {who}.")
        fits = len(" ".join(parts + [line(n), "Checked Sep 30, 2026."])) <= 160
        parts.append(line(n if fits else "it"))
    parts.append(f"Checked {nice_date(pep_checked(slug))}.")
    out = parts[0]
    for x in parts[1:]:
        # the date is measured at its widest ("Sep 30, 2026"), so a short date never adds the sentence
        # and a long one never drops it: the words of the description stay the same from day to day
        fit = len("Checked Sep 30, 2026.") if x.startswith("Checked ") else len(x)
        if len(out) + 1 + fit <= 160:
            out += " " + x
    return out


def pep_chips(slug, s):
    rx = pep_rx(slug, s)[1]
    rx = f'<span class="chip chip-neutral">{rx}</span>' if rx else ""
    return (f'<p class="pep-chips"><span class="chip chip-{s["chip"]}">{s["label"]}</span>{rx}'
            f'<span class="stamp">Checked {nice_date(pep_checked(slug))}</span></p>')


def pep_status_rows(slug):
    """The substance's current status rows (a status the legal tables know), newest first."""
    rows = [r for r in pep_db_rows(slug) if (r["regime"], r["status_value"]) in DB_STATUS]
    return sorted(rows, key=lambda r: (r.get("valid_from") or r.get("first_seen_by_us") or "", r["regime"]), reverse=True)


# Each list entry in plain words (owner UX audit A22 and A23, 3 Nov 2026: "503A nomination: Not approved withdrawn (503A)"
# and "FDA approved approved"): (row name, sentence). The date is the list's own date, else the day we first saw it.
PLAIN_STATUS = {
    ("fda_approval", "approved"): ("FDA approval", "An approved product is listed in Drugs@FDA"),
    ("fda_nomination_withdrawn", "withdrawn"): ("Pharmacy compounding", "Not on the list of substances pharmacies may compound; its nomination was withdrawn"),
    ("hhs_503a_interim", "listed"): ("HHS compounding policy", HHS.get("note", "")[:1].upper() + HHS.get("note", "")[1:]),
    ("hhs_503a_interim", "enforcement_discretion"): ("HHS compounding policy", HHS.get("note", "")[:1].upper() + HHS.get("note", "")[1:]),
    ("fda_503a_category", "category_1"): ("Pharmacy compounding", "On the list of substances pharmacies may compound while the FDA reviews it"),
    ("fda_503a_category", "category_2"): ("Pharmacy compounding", "On the FDA list of substances with safety concerns; pharmacies may not compound it"),
    ("fda_503a_category", "category_3"): ("Pharmacy compounding", "Nominated without enough data; pharmacies may not compound it"),
    ("fda_cat2_safety", "category_2"): ("Outsourcing facilities", "On the FDA list of substances with safety concerns; outsourcing facilities (503B) may not compound it"),
    ("fda_shortage", "in_shortage"): ("Shortage list", "On the FDA shortage list"),
    ("fda_shortage", "to_be_discontinued"): ("Shortage list", "On the FDA shortage list as to be discontinued"),
}


def list_words(r):
    """(row name, sentence) for one database list entry, from PLAIN_STATUS, the form it applies to and its date."""
    name, said = PLAIN_STATUS.get((r["regime"], r["status_value"]), (REGIME_WORDS.get(r["regime"], "FDA list"), fact_words(r)))
    if r["regime"] == "fda_cat2_safety" and r.get("scope") == "503A":
        name, said = "Pharmacy compounding", "On the FDA list of substances with safety concerns; pharmacies may not compound it"
    form = f' for the {r["scope"]}' if r["regime"] == "fda_shortage" and r.get("scope") else ""
    day = r.get("valid_from") or r.get("first_seen_by_us")
    return name, f"{said}{form}{f' ({nice_date(day)})' if day else ''}."


def fact_words(r):
    """A list entry in the database's words: "category 1 (scope), since 1 Jan 2024"."""
    v = VALUE_WORDS.get(r["status_value"], r["status_value"].replace("_", " "))
    scope = f' ({r["scope"]})' if r.get("scope") and r["regime"] != "fda_approval" else ""
    since = f', since {nice_date(r["valid_from"])}' if r.get("valid_from") else ""
    return f"{v}{scope}{since}"


def pep_brands(slug):
    return sorted({brand_base(a["brand_name"]) for a in APPROVED_DB if a["substance_slug"] == slug and a.get("brand_name")}
                  - {pep_short(slug).split()[0].title()})


def pep_facts(slug, s):
    """The facts ledger in the Background check card's frame: FDA status and every open list entry in the database's
    words, the approved brands, forms, prescription needed, first seen by us."""
    rows = [("FDA status", f'<span class="chip chip-{s["chip"]}">{s["label"]}</span>')]
    # every current status row on its own line, newest first: its chip, the FDA's wording and its source (owner task
    # 2 Nov 2026; GHK-Cu is on the 503A list and has a withdrawn nomination, each with its own wording)
    for r in pep_status_rows(slug):
        chip, label = DB_STATUS[(r["regime"], r["status_value"])][1:3]
        listing = f'<span class="listing">FDA listing: "{escape(r["fda_listing"])}"</span>' if r.get("fda_listing") else ""
        host = source_word(r["source_url"])
        name, said = list_words(r)
        rows.append((name, f'<span class="chip chip-{chip}">{label}</span> {said}{listing}'
                     f' <a href="{escape(r["source_url"])}" rel="nofollow">{host}</a>'))
    for r in sorted(pep_db_rows(slug), key=lambda r: r["regime"]):
        if r["regime"] not in REGIME_WORDS or (r["regime"], r["status_value"]) in DB_STATUS:
            continue
        rows.append(list_words(r))
    brands = pep_brands(slug)
    if brands and pep_group(s) == "approved":
        rows.append(("Approved brands", ", ".join(brands)))
    forms = pep_forms(slug)
    if forms:
        rows.append(("Forms sold", ", ".join(forms)))
    rows.append(("Prescription needed", pep_rx(slug, s)[0]))
    first = min((r["first_seen_by_us"] for r in pep_db_rows(slug) if r.get("first_seen_by_us")), default=None)
    if first:
        rows.append(("First seen by us", nice_date(first)))
    li = "".join(f'<li><span>{k}</span><span>{v}</span></li>' for k, v in rows)
    return f"""
      <aside class="board check-card facts-card" aria-labelledby="facts-h">
        <div class="check-head"><h2 id="facts-h">Facts</h2></div>
        <ul class="facts-list">{li}</ul>
        <p class="check-nolink">Facts from the FDA lists and our data. Not medical advice.</p>
      </aside>"""


class PepSources:
    """The page's numbered sources: the status source first, then each outside source the evidence rows use."""
    def __init__(self):
        self.items = []

    def n(self, text, url):
        key = (text, url)
        if key not in self.items:
            self.items.append(key)
        return self.items.index(key) + 1

    def ref(self, text, url):
        k = self.n(text, url)
        return f'<a class="ref" href="#src-{k}" aria-label="Source {k}"><sup>{k}</sup></a>'

    def html(self):
        return "".join(f'<li id="src-{i}">{escape(t)}: <a href="{escape(u)}" rel="nofollow">{escape(u)}</a></li>'
                       for i, (t, u) in enumerate(self.items, start=1))


# Above an approved medicine's letters (owner UX audit B15, 3 Nov 2026)
APPROVED_LETTERS_LINE = "<p>These letters are about sellers and advertising, not about the medicine's approval.</p>"


def approved_evidence(slug, p):
    """An approved medicine's evidence cell instead of "Not rated" (owner UX audit B15): "FDA approved for <use>
    (Drugs@FDA, <date>)", the use from the goal page's own checked line, the date the first approval in Drugs@FDA, else
    the day the status was seen. None when the goal's line names no use."""
    use = re.search(r"FDA approved for ([^.;]+)", p.get("status_plain", ""))
    if not use or pep_group(pep_status(slug)) != "approved":
        return None
    # the date only of the brand the option names ("Semaglutide (Wegovy)": Wegovy's approval, not Ozempic's 2017 one for
    # diabetes); an option that names no brand in Drugs@FDA shows no date
    named = {w.lower() for w in re.findall(r"[A-Za-z]+", p.get("name", ""))}
    day = min((a["approval_date"] for a in APPROVED_DB if a["substance_slug"] == slug and a.get("approval_date")
               and a.get("brand_name") and brand_base(a["brand_name"]).lower() in named), default=None)
    return f'<span class="chip chip-ok">FDA approved</span> <span class="small">for {use.group(1)} (Drugs@FDA{", " + nice_date(str(day)[:10]) if day else ""})</span>'


def pep_evidence(slug, src):
    """One row per goal page option that carries the substance: the goal, the option, its evidence chip (from the goal's
    checked options table when it has one) and the line that page shows for it, with that page's sources."""
    trs = []
    for g, p in pep_goals(slug):
        o = next((o for o in g.get("options") or [] if o["name"] == p["name"] or o.get("substance") == slug and subs_of(p) == [slug]
                  or subs_of(p) == [slug] and sub_label(slug).lower().split()[0] in o["name"].lower()), None)
        chip = (f'<span class="chip chip-{o["evidence_chip"]}">{o["evidence"]}</span>' if o else
                approved_evidence(slug, p) or '<span class="small">Not rated</span>')
        refs_ = [(x["text"], x["url"]) for x in g.get("sources", []) if o and x["n"] in o["sources"]]
        refs_ += [(x["text"], x["url"]) for x in LEGAL["sources"] if x["n"] in (p.get("src") or [])]
        sup = "".join(src.ref(t, u) for t, u in refs_)
        trs.append(f'<tr><td><a class="name" href="/{g["slug"]}/">{g["name"]}</a><span class="note">{p["name"]}</span></td>'
                   f'<td data-l="Evidence in people">{chip}</td><td data-l="What the goal page says">{p["does"]}{sup}</td></tr>')
    if not trs:
        return ""
    return f"""
<section class="band-2" id="evidence">
  <div class="wrap">
    <div class="sec-hd"><div><h2>Evidence by goal</h2><p>What each goal page that lists it says, word for word, with its sources. The evidence rating comes from a goal page's checked options table; a goal without one shows "Not rated".</p></div></div>
    <div class="tbl-wrap"><table class="tbl tbl-cards tbl-evidence">
      <thead><tr><th scope="col">Goal</th><th scope="col">Evidence in people</th><th scope="col">What the goal page says</th></tr></thead>
      <tbody>{"".join(trs)}</tbody>
    </table></div>
  </div>
</section>"""


def shop_checks(r):
    """"N of 5 checks" in one line for a compact table (the five marks are on the seller's page), or "not checked yet"."""
    sc = SELLERS.get(r["seller_slug"], {}).get("score")
    return f'<span class="num">{sc}</span> of {len(SCORE_CHECKS)} checks' if sc is not None else "not checked yet"


# Owner task 24 (9 Nov 2026; peptide-data spec 0025): the lab mark and the price history (design/pages/nav-parts.md,
# peptide.md "Substance page parts for the new types"). On by default from 11 Nov 2026 (owner, queue block 24: make them
# live); PC_ARCH_DATA=0 turns them off. Each reads its view from site.json and is left out while the view is empty.
ARCH = os.environ.get("PC_ARCH_DATA", "1") == "1"
COA_REPORTS = DATA.get("coa_reports") or []
PRICE_HISTORY = DATA.get("price_history") or []
PLAN_PRICE_HISTORY = DATA.get("plan_price_history") or []
# a substance the data marks as no peptide (substance_status.is_peptide; finasteride, minoxidil, orforglipron, NAD+):
# the "Not a peptide" chip of the group and /fda-approved/ tables (group.md) reads this set, never a typed list
NOT_PEPTIDES = {r["substance_slug"] for r in DATA.get("legal_db") or [] if r.get("is_peptide") is False}


def not_peptide_chip(slug):
    return '<span class="chip chip-neutral">Not a peptide</span>' if ARCH and slug in NOT_PEPTIDES else ""


def month_year(iso):
    return date.fromisoformat(str(iso)[:10]).strftime("%b %Y")


def lab_mark(r):
    """The lab mark (nav-parts.md): "Lab report · <Lab> · <Mon YYYY>", the newest report we hold for this listing; nothing
    for a listing without one or for a clinic. A lab with an indexed page would link it; none is built yet, so the chip
    names the report's source in its title (never a link to a shop). A report without its lab's name (a shop's own report,
    source q_vendor_coa) makes no mark: the mark always names the lab, or there is none (owner, 11 Nov 2026)."""
    if not ARCH or r.get("product_id") is None or is_clinic(PROFILES.get(r["seller_slug"]) or SELLERS.get(r["seller_slug"]) or {}):
        return ""
    found = [c for c in COA_REPORTS if c.get("product_id") == r["product_id"] and c["seller_slug"] == r["seller_slug"] and c.get("coa_date")
             and (c.get("lab_name") or "").strip()]
    if not found:
        return ""
    c = max(found, key=lambda c: c["coa_date"])
    text = " · ".join(("Lab report", c["lab_name"].strip(), month_year(c["coa_date"])))
    return f' <span class="chip chip-lab" title="Source: {escape(c.get("source_url") or "")}">{escape(text)}</span>'


def hist_series(slug):
    """(points, what): the price history the substance page draws, or ([], ""). An approved medicine: the cheapest plan that
    is not compounded (brand or generic, pep_low_plan), per month with its care fee; otherwise the size with the lowest price
    per mg at the shops shown. Only with HIST_MIN_POINTS checks over HIST_MIN_DAYS days."""
    s = pep_status(slug)
    if pep_group(s) == "approved":
        p = pep_low_plan(slug)
        if not p:
            return [], ""
        pts = [(r["observed_on"], round(float(r["price_monthly"]) + float(r.get("membership_fee_monthly") or 0), 2))
               for r in PLAN_PRICE_HISTORY if r["seller_slug"] == p["seller_slug"] and r["plan_slug"] == p["plan_slug"]]
        what = f'{seller_base(p["seller_name"])}\'s {clean(p["plan_name"])} per month', "/mo"
    else:
        low = pep_low_shop(slug)
        if not low or low.get("variant_id") is None:
            return [], ""
        pts = [(r["observed_on"], float(r["price_per_mg"])) for r in PRICE_HISTORY
               if r.get("variant_id") == low["variant_id"] and r.get("price_per_mg") is not None]
        name = seller_base(clean(SELLERS.get(low["seller_slug"], {}).get("seller_name") or low["seller_name"]))
        what = f"lowest per mg at {name}", "/mg"
    pts = sorted(pts)
    if len(pts) < HIST_MIN_POINTS or (date.fromisoformat(pts[-1][0][:10]) - date.fromisoformat(pts[0][0][:10])).days < HIST_MIN_DAYS:
        return [], ""
    return pts, what


def price_history(slug):
    """"Price over time" (nav-parts.md): a step line on white, three hairlines with their prices, months along the bottom,
    the newest point as a dot with its label, and the same points as a table under it. "" without enough points."""
    if not ARCH:
        return ""
    pts, what = hist_series(slug)
    if not pts:
        return ""
    label, unit = what
    fmt = (lambda v: f"{per_mg(v)}/mg") if unit == "/mg" else (lambda v: f"{usd(v)}/mo")
    d0, d1 = date.fromisoformat(pts[0][0][:10]), date.fromisoformat(pts[-1][0][:10])
    lo, hi = min(v for _, v in pts), max(v for _, v in pts)
    W, H, L, R, T, B = 640, 160, 64, 112, 12, 24
    x = lambda d: L + (date.fromisoformat(d[:10]) - d0).days / max((d1 - d0).days, 1) * (W - L - R)
    y = lambda v: T + (1 - ((v - lo) / (hi - lo) if hi > lo else .5)) * (H - T - B)
    path = f"M{x(pts[0][0]):.1f},{y(pts[0][1]):.1f}"
    for (d, v), (_, prev) in zip(pts[1:], pts):
        path += f" H{x(d):.1f} V{y(v):.1f}"
    lines = "".join(f'<line class="ph-hair" x1="{L}" x2="{W - R}" y1="{y(v):.1f}" y2="{y(v):.1f}"/>'
                    f'<text class="ph-label" x="{L - 8}" y="{y(v) + 4:.1f}" text-anchor="end">{fmt(v)}</text>'
                    for v in sorted({lo, round((lo + hi) / 2, 2), hi}))
    months, m = [], date(d0.year, d0.month, 1)
    while m <= d1:
        if m >= d0:
            months.append(f'<text class="ph-label" x="{x(m.isoformat()):.1f}" y="{H - 4}" text-anchor="middle">{m.strftime("%b")}</text>')
        m = date(m.year + (m.month == 12), m.month % 12 + 1, 1)
    last_d, last_v = pts[-1]
    aria = f"Price over time: {fmt(pts[0][1])} on {nice_date(pts[0][0][:10])}, {fmt(last_v)} on {nice_date(last_d[:10])}."
    svg = (f'<svg class="price-hist" viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="{escape(aria)}">'
           f'{lines}{"".join(months)}<path class="ph-step" d="{path}"/>'
           f'<circle class="ph-dot" cx="{x(last_d):.1f}" cy="{y(last_v):.1f}" r="3"/>'
           f'<text class="ph-now" x="{x(last_d) + 8:.1f}" y="{y(last_v) + 4:.1f}">{fmt(last_v)}, {nice_date(last_d[:10])}</text></svg>')
    rows_ = "".join(f'<tr><td>{nice_date(d[:10])}</td><td class="num">{fmt(v)}</td></tr>' for d, v in pts)
    return (f'<h3>Price over time</h3><p class="small">{escape(label[0].upper() + label[1:])}. Checked {nice_date(pts[0][0][:10])} to {nice_date(last_d[:10])}.</p>'
            f'{svg}<details><summary>Prices as a table</summary><div class="tbl-wrap"><table class="tbl tbl-compact">'
            f'<thead><tr><th scope="col">Date</th><th scope="col">Price</th></tr></thead><tbody>{rows_}</tbody></table></div></details>')


def pep_shops_section(slug):
    rows = sorted(pep_shops(slug), key=shop_rank)  # the same order as "Where to get it": best-checked first
    if not rows:
        return ""
    trs, newest = [], ""
    for r in rows:
        seller = seller_base(clean(SELLERS.get(r["seller_slug"], {}).get("seller_name") or r["seller_name"]))
        name = clinic_link(r["seller_slug"], seller)
        size = f'{r["amount_mg"]:g} mg' if r.get("amount_mg") else "unknown"
        price = money(r["price_usd"]) if r.get("price_usd") is not None else "unknown"
        ppm = (f'{per_mg(r["price_per_mg"])}/mg' if r.get("price_per_mg") is not None else "blend" if r.get("is_blend") else "unknown")
        seen = r.get("price_observed_at") or r.get("last_seen") or ""
        newest = max(newest, seen)
        trs.append(f'<tr><td>{name}</td><td class="num" data-l="Size">{size}</td><td class="num" data-l="Price">{price}</td>'
                   f'<td class="num" data-l="Per mg">{ppm}</td><td data-l="Checks">{shop_checks(r)}{lab_mark(r)}</td></tr>')
    return f"""
<section class="section" id="sold">
  <div class="wrap">
    <div class="sec-hd"><div><h2>Where it is sold</h2><p>The {plural(len(rows), "shop")} in the price window on our goal pages, each with its cheapest listing by price per mg, most checks first. Research-use sellers, with our checks.{" Prices checked " + nice_date(newest) + "." if newest else ""}</p></div></div>
    <div class="tbl-wrap"><table class="tbl tbl-cards tbl-sold">
      <thead><tr><th scope="col">Shop</th><th scope="col">Size</th><th scope="col">Price</th><th scope="col">Per mg</th><th scope="col">Checks</th></tr></thead>
      <tbody>{"".join(trs)}</tbody>
    </table></div>
    <p class="small" style="margin-top:16px">Price per mg is the price divided by the stated amount. Checks are facts we hold about the seller, not a safety or quality grade. <a href="/how-we-rate/">How we rate</a></p>
  </div>
</section>"""


def pep_plans_section(slug):
    """An approved medicine: the clinic table of the goal page whose plans carry it (Category, weight loss), filtered to
    the substance; else the clinic plans of the substance in the same table."""
    rows, orders = pep_plans(slug), pep_order_plans(slug)
    if not rows and not orders:
        return ""
    g = next((g for g in ALL_GOALS if slug in ((g.get("clinic_plans") or {}).get("substances") or [])), None) or SUB_GOAL.get(slug) or {}
    return clinic_section(g, rows, orders).replace('id="clinics"', 'id="sold"', 1)


PEP_LETTERS_SHOWN = 5  # the five newest on the substance page; the letters page has them all (owner task 3 Nov 2026)


def quote_text(q):
    """A letter's first mention as the site shows it: clean spacing, and the FDA's own short bracket marks without their
    brackets ("eye[,]" -> "eye,", "[GLP-1]" -> "GLP-1"), which the placeholder check would read as a template gap."""
    return re.sub(r"\[([^\[\]]{1,40})\]", r"\1", clean(q))


def pep_letters_section(slug):
    """FDA warning letters that name the substance (site.letter_substances; pages.md, Peptide): the count, then up to ten
    newest as the letters page's table (date, company, the first mention in small, the letter on fda.gov), and the link
    to the letters page filtered to the substance. Without the data: the link to the letters page alone."""
    if not LETTERS_ALL:
        return ""
    name = pep_short(slug)
    if not LETTER_SUBS_ON:
        return f"""
<section class="section" id="letters">
  <div class="wrap">
    <div class="sec-hd"><div><h2>FDA warning letters</h2><p>Our letters list is by company, not by substance. The letters page lists all {len(LETTERS_ALL)}, each with its subject and a link to fda.gov; filter it by a company name.</p></div><a href="/fda-warning-letters/">FDA warning letters</a></div>
  </div>
</section>"""
    rows = LETTER_SUBS.get(slug, [])
    if not rows:
        return f"""
<section class="section" id="letters">
  <div class="wrap">
    <div class="sec-hd"><div><h2>FDA warning letters</h2><p>No FDA warning letter we track names {escape(name)}.</p></div><a href="/fda-warning-letters/">FDA warning letters</a></div>
  </div>
</section>"""
    trs = "".join(
        f'<tr><td class="num">{nice_date(r["letter_date"])}</td><td><span class="name">{escape(clean(LETTER_CO.get(r["letter_url"], "")))}</span>'
        + (f'<span class="sub-quote">"{escape(quote_text(r["first_mention"]))}"</span>' if r.get("first_mention") else "")
        + f'</td><td><a href="{escape(r["letter_url"])}" rel="nofollow">FDA letter</a></td></tr>' for r in rows[:PEP_LETTERS_SHOWN])
    shown = (f" The {PEP_LETTERS_SHOWN} newest are below." if len(rows) > PEP_LETTERS_SHOWN else "")
    return f"""
<section class="section" id="letters">
  <div class="wrap">
    <div class="sec-hd"><div><h2>FDA warning letters</h2>{APPROVED_LETTERS_LINE if pep_group(pep_status(slug)) == "approved" else ""}<p>{plural(len(rows), "FDA warning letter")} name{"s" if len(rows) == 1 else ""} {escape(name)}.{shown} Each quote is where the letter first names it.</p></div></div>
    <div class="tbl-wrap"><table class="tbl tbl-letters tbl-pep-letters">
      <thead><tr><th scope="col">Date</th><th scope="col">Company</th><th scope="col">Source</th></tr></thead>
      <tbody>{trs}</tbody>
    </table></div>
    <p class="small" style="margin-top:16px"><a href="/fda-warning-letters/?sub={slug}">See all on the letters page</a></p>
  </div>
</section>"""


def pep_guides(slug):
    words = {pep_short(slug).lower(), slug.replace("-", " ")}
    found = [g for g in guides.GUIDES if not g.get("quiet") and any(w in g["title"].lower() for w in words)]
    if not found:
        return ""
    items = "".join(f'<li><a href="/learn/{g["slug"]}/">{g["title"]}</a></li>' for g in found)
    return (f'<section class="related" aria-labelledby="guides-h"><h2 id="guides-h" class="h-sources">Guides</h2>'
            f'<ul>{items}</ul></section>')


def unwrap(section):
    """(id, inner html) of a "<section ... id=..."><div class="wrap">...</div></section>" block, for a page that places it
    in its own grid; ("", "") for an empty block."""
    m = re.match(r'\s*<section[^>]*?(?:id="([^"]*)")?[^>]*>\s*<div class="wrap">(.*)</div>\s*</section>\s*$', section, re.S)
    return (m.group(1) or "", m.group(2)) if m else ("", section)


def shop_rank(r):
    """Best-checked first (owner task 3 Nov 2026, audit 11.3: BPC-157 led with a 2-of-5 shop): most checks, then the lowest
    price per mg, then the name."""
    sc = SELLERS.get(r["seller_slug"], {}).get("score")
    return (-(sc if sc is not None else -1), r.get("price_per_mg") is None, r.get("price_per_mg") or 0, r["seller_slug"])


WHERE_TOP = {}  # slug -> the cheapest plan stands first in "Where to get it" (pep_answer's wording)


def pep_where(slug):
    """"Where to get it", the substance page's first block (pages.md, Peptide; owner task 3 Nov 2026): an approved medicine's
    three cheapest clinic plans (brand first, then compounded), each with btn-wait "See plans", and the compare pair with the
    most plans; a research-use peptide's three best-checked shops with btn-line "Our review"; a cosmetic's serums and creams;
    a cosmetic with none says "Sold as a cosmetic; no prices checked." Returns (html, the seller shown first or None)."""
    s = pep_status(slug)
    grp = pep_group(s)
    lines, first, foot = [], None, ""
    if grp == "approved":
        plans = [r for r in pep_plans(slug) if r["seller_slug"] in PROFILES]
        # a plan covering several medicines leads only when it is the brand medicine or its generic (owner answer Q1 A,
        # 8 Nov 2026: Oak's "GLP-1 Treatments" never leads /peptides/tirzepatide/); it stays in the table with its note
        low_key = lambda r: (no_lead(r), r.get("product_kind") == "compounded", float(r["price_monthly"]), r["seller_name"])
        plans = sorted(plans, key=low_key)[:3]
        cheapest = plans[0] if plans else None
        # the three cheapest, clinics with a paid link first (owner, queue block 33)
        plans = sorted(plans, key=lambda r: (paid_rank(r["seller_slug"]), low_key(r)))
        WHERE_TOP[slug] = not plans or plans[0] is cheapest
        named = set()
        for r in plans:
            kind = '<span class="chip chip-warn">Compounded</span>' if r.get("product_kind") == "compounded" else ""
            lines.append(f'<li><span class="where-who">{clinic_link(r["seller_slug"], seller_base(r["seller_name"]))}'
                         f'<span class="sub">{explain_brand(r["plan_name"], named)}{kind}</span></span>'
                         f'<span class="where-price"><span class="num">{usd(r["price_monthly"])}/mo</span>{plan_letter(r)}</span>'
                         f'{clinic_button(r["seller_slug"], "See plans", plan=r)}</li>')
        # the short answer names the cheapest of the three, wherever it stands
        first = cheapest if cheapest and not no_lead(cheapest) else None
        # the pair pages are built after the substance pages: cmp_links_in fills the marker (or drops it)
        foot = f"<!--pair-foot:{slug}-->"
    elif grp == "not" and pep_clinic_plans(slug):
        # a substance that is not an approved drug but is prescribed by clinics (sermorelin; design/pages/peptide.md, "Clinics
        # on a substance that is not an approved drug", ODOBRENO DIZAJN - Karlo - 8. 11. 2026 - PR #142): the three cheapest
        # clinic plans with their kind chip and the table button, then one line to the shops table; no shop is listed here
        named = set()
        for r in sorted(pep_clinic_plans(slug)[:3], key=lambda r: paid_rank(r["seller_slug"])):
            chip, label = kind_chip(r)
            lines.append(f'<li><span class="where-who">{clinic_link(r["seller_slug"], seller_base(r["seller_name"]))}'
                         f'<span class="sub">{explain_brand(r["plan_name"], named)}<span class="chip chip-{chip}">{label}</span></span></span>'
                         f'<span class="where-price"><span class="num">{usd(r["price_monthly"])}/mo</span>{plan_letter(r)}</span>'
                         f'{clinic_button(r["seller_slug"], "See plans", plan=r)}</li>')
        shops = sorted(pep_shops(slug), key=shop_rank)
        first = shops[0] if shops else None  # the intro's shop sentence keeps naming the best-checked shop
        if shops:
            # the book's "we do not link to them" is a phrase tools/check.py keeps to set places (owner decision C1)
            foot = (f'<p class="small">Also sold by <a href="#shops">{plural(len(shops), "research-use shop")}</a>, '
                    f'listed below with no link to them.</p>')
        return (f'<div class="panel-line pep-where" id="where"><h2>Where to get it</h2><p class="small">The cheapest plans at '
                f'the online clinics we track. None is an FDA-approved product.</p>'
                f'<ul class="where-list">{"".join(lines)}</ul>{foot}</div>'), first
    else:
        kind = "cosmetic" if grp == "cosmetic" else "research"
        rows = sorted(seller_rows(slug, kind), key=shop_rank)[:3]
        for r in rows:
            sc = SELLERS.get(r["seller_slug"], {}).get("score")
            ppm = f'{per_mg(r["price_per_mg"])}/mg' if r.get("price_per_mg") is not None else money(r["price_usd"]) if r.get("price_usd") is not None else "price unknown"
            what = clean(r["product_name"]) if kind == "cosmetic" else f'{sc} of {len(SCORE_CHECKS)} checks' if sc is not None else "not checked yet"
            review = (f'<a class="btn btn-line btn-sm" href="/sellers/{r["seller_slug"]}/">Our review</a>' if r["seller_slug"] in PROFILES else "")
            lines.append(f'<li><span class="where-who"><span class="name">{escape(seller_base(clean(SELLERS.get(r["seller_slug"], {}).get("seller_name") or r["seller_name"])))}</span>'
                         f'<span class="sub">{escape(what)}</span></span><span class="where-price"><span class="num">{ppm}</span></span>{review}</li>')
        first = rows[0] if rows else None
        if not rows and grp == "cosmetic":
            return f'<div class="panel-line pep-where"><h2>Where to get it</h2><p class="small">{COSMETIC_LATER}</p></div>', None
    if not lines:
        # nothing to list: the block still says so, from data (owner task 3 Nov 2026: every substance page has it)
        none = ("No clinic plan we track carries it yet." if grp == "approved" else "No shop we track lists it yet.")
        return f'<div class="panel-line pep-where" id="where"><h2>Where to get it</h2><p class="small">{none}</p></div>', None
    lede = ("The cheapest plans at the online clinics we track, clinics with a paid link first." if grp == "approved" else
            "Serums and creams from the shops we track." if grp == "cosmetic" else
            "The best-checked shops first. Research-use shops; every name opens our review.")
    return (f'<div class="panel-line pep-where" id="where"><h2>Where to get it</h2><p class="small">{lede}</p>'
            f'<ul class="where-list">{"".join(lines)}</ul>{foot}</div>'), first


def pep_next(slug):
    """"What to do next" before the sources (pages.md, Peptide; as on the goal page): the goal page, the compare pair with
    the most plans and shops, and /sellers/ filtered to the substance; each left out when its target is missing."""
    links = []
    goals = list(dict.fromkeys(g["slug"] for g, _ in pep_goals(slug)))
    if goals:
        g = next(x for x in ALL_GOALS if x["slug"] == goals[0])
        links.append(f'<li><a href="/{g["slug"]}/">Compare every option for {g["name"].lower()}</a></li>')
    links.append(f"<!--pair-li:{slug}-->")  # every pair with the substance, filled by cmp_links_in once the pair pages exist
    # /sellers/ is built whenever the data has seller pages (it is added after the substance pages)
    if PROFILES and (any(slug in shop_subs(r) for r in SHOPS.values()) or any(slug in clinic_subs(r) for r in CLINIC_PROFILES.values())):
        links.append(f'<li><a href="/sellers/#substance={slug}">Every seller of {escape(pep_short(slug))}, with its checks</a></li>')
    return f'<div><h2 class="h-sources">What to do next</h2><ul class="next-list">{"".join(links)}</ul></div>' if links else ""


# Other names (data/names.json; SEO round c, queue block 9): a substance sold or searched under another name ("PT-141")
# gets a section and questions on its page, from data; its title and H1 stay (rule 8).
NAMES = json.loads((ROOT / "data" / "names.json").read_text(encoding="utf-8"))["names"] if (ROOT / "data" / "names.json").exists() else {}


def pep_shop_row(slug):
    """The goal page's research-use row for an approved substance ("PT-141 from online shops"), or None."""
    return next((p for _, p in pep_goals(slug) if subs_of(p) == [slug] and p.get("rx_word") == "research use only"), None)


def pep_alias_facts(slug):
    """(alias, letters that quote it, letters that name the substance, clinic plans that carry it) or None."""
    if not NAMES.get(slug):
        return None
    alias = NAMES[slug][0]
    rows = LETTER_SUBS.get(slug, []) if LETTER_SUBS_ON else []
    quoted = [r for r in rows if alias.lower() in (r.get("first_mention") or "").lower()]
    plans = [r for r in pep_plans(slug) if alias.lower() in r["plan_name"].lower()]
    return alias, quoted, rows, plans


def pep_alias_section(slug):
    f = pep_alias_facts(slug)
    if not f:
        return ""
    alias, quoted, rows, plans = f
    name, brands, shop = pep_short(slug), pep_brands(slug), pep_shop_row(slug)
    out = [f"{alias} is another name for {name}."]
    if brands and pep_group(pep_status(slug)) == "approved":
        out.append(f'The FDA-approved product is {and_list(brands)}, on prescription.')
    if shop:
        g = next(g for g, p in pep_goals(slug) if p is shop)
        out.append(f'<a href="/{g["slug"]}/">{escape(shop["name"])}</a>: {escape(shop["plain"])}')
    if quoted:
        out.append(f'{"All " + str(len(rows)) if len(quoted) == len(rows) else f"{len(quoted)} of the {len(rows)}"} FDA warning letter{"s" if len(rows) != 1 else ""} that name {name} call it {alias}.')
    if plans:
        out.append(f'{plural(len(plans), "online clinic plan")} we track {"carries" if len(plans) == 1 else "carry"} {alias} in {"its" if len(plans) == 1 else "their"} name.')
    return f"""
<section class="section" id="names">
  <div class="wrap">
    <div class="sec-hd"><div><h2>{escape(alias)} and {escape(name)}</h2><p>{" ".join(out)}</p></div></div>
  </div>
</section>"""


ORAL_FORMS = {"tablet", "odt", "capsule", "troche", "drops"}  # plan dosage forms taken by mouth


def pep_pill_section(slug):
    """"<Name> as a pill" (owner queue block 13, wave A, 8 Nov 2026; the site map keeps "oral semaglutide" on the substance
    page): for an approved substance that Drugs@FDA lists both by injection and by mouth, the brands approved by mouth with
    their first approval date and Drugs@FDA link, the clinic plans for the approved pill, and the compounded plans taken by
    mouth, which are not approved. Nothing without both routes in the data."""
    rows = [a for a in APPROVED_DB if a["substance_slug"] == slug and a.get("brand_name") and a.get("approval_date")]
    oral = [a for a in rows if (a.get("route") or "").upper() == "ORAL"]
    shot = any(any(w in (a.get("route") or "").upper() for w in ("SUBCUTANEOUS", "INTRAMUSCULAR", "INTRAVENOUS")) for a in rows)
    if not oral or not shot or pep_group(pep_status(slug)) != "approved":
        return ""
    first = {}  # each brand's first approval by mouth; brands under one approval are named together
    for a in sorted(oral, key=lambda a: (str(a["approval_date"]), a["application_no"])):
        first.setdefault(brand_base(a["brand_name"]), a)
    apps = {}
    for b, a in first.items():
        apps.setdefault(a["application_no"], (a, []))[1].append(b)
    daf = "https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo="
    brands = and_list([f'{" and ".join(bs)} ({"one approval, " if len(bs) > 1 else ""}<a href="{daf}{re.sub(r"[^0-9]", "", a["application_no"])}" rel="nofollow">Drugs@FDA</a>, '
                       f'{nice_date(str(a["approval_date"])[:10])})' for a, bs in apps.values()])
    name = pep_short(slug)
    out = [f"{name} is also FDA approved as a pill, taken by mouth. Drugs@FDA lists it by mouth as {brands}."]
    pills = [r for r in pep_plans(slug) if r.get("product_kind") == "oral_branded"]
    if pills:
        by = {}
        for r in pills:
            by.setdefault(clean(r["plan_name"]), []).append(r)
        parts = [f'{p} from {usd(min(float(r["price_monthly"]) for r in rs))}/mo at {plural(len({r["seller_slug"] for r in rs}), "clinic")}'
                 for p, rs in sorted(by.items(), key=lambda kv: (-len(kv[1]), kv[0]))]
        out.append(f'At the online clinics we track: {and_list(parts)}, checked {nice_date(max(r["last_seen"] for r in pills))}. '
                   f'They are in the <a href="#sold">clinic table</a> above.')
    comp = [r for r in pep_plans(slug) if r.get("product_kind") == "compounded" and (r.get("dosage_form") or "") in ORAL_FORMS]
    if comp:
        out.append(f'{plural(len(comp), "compounded plan")} we track {"is" if len(comp) == 1 else "are"} also taken by mouth; '
                   f'{"it is" if len(comp) == 1 else "they are"} pharmacy-made, not FDA approved.')
    return f"""
<section class="section" id="pill">
  <div class="wrap">
    <div class="sec-hd"><div><h2>{escape(name)} as a pill</h2><p>{" ".join(out)}</p></div></div>
  </div>
</section>"""


def pep_hhs_section(slug):
    """"<Name> on prescription" (owner queue block 13, wave A, 8 Nov 2026): for a peptide under the HHS policy of 30 Oct
    2026, the policy in one sentence, its routes for this peptide, the clinic plans we track, and the guide that lists the
    ten conditions; all from legal.hhs_policy, the database's status row and the plans. Built like the PT-141 section."""
    if not HHS or slug not in (HHS.get("substances") or []):
        return ""
    name = pep_short(slug)
    row = next((r for r in pep_status_rows(slug) if r["regime"] == "hhs_503a_interim"), None)
    url = (row or {}).get("source_url") or HHS["url"]
    out = [f'{hhs_sentence(name)} <a href="{escape(url)}" rel="nofollow">{source_word(url)}</a>']
    if HHS.get("routes", {}).get(slug):
        out.append(f'For {name} it covers these routes: {HHS["routes"][slug]}.')
    plans, orders = pep_clinic_plans(slug), pep_order_plans(slug)
    if plans:
        r = plans[0]
        out.append(f'{plural(len(plans), "online clinic plan")} we track {"carries" if len(plans) == 1 else "carry"} it'
                   f'{"" if len(plans) == 1 else ", the cheapest"} at {usd(r["price_monthly"])}/mo '
                   f'({clinic_link(r["seller_slug"], seller_base(r["seller_name"]), True)}), checked {nice_date(r["last_seen"])}.')
        # per-order plans (queue block 49): their own sentence, an order's price, never a monthly figure (spec 0023)
        if orders:
            out.append(f'{plural(len(orders), "more plan")} {"is" if len(orders) == 1 else "are"} priced per order, '
                       f'{"" if len(orders) == 1 else "the cheapest "}{order_words(orders[0])}.')
    elif orders:
        r = orders[0]
        out.append(f'{plural(len(orders), "online clinic plan")} we track {"carries" if len(orders) == 1 else "carry"} it, priced per order'
                   f'{": " if len(orders) == 1 else "; the cheapest is "}{order_words(r)}, checked {nice_date(r["last_seen"])}.')
    else:
        out.append("No online clinic plan we track carries it yet.")
    out.append('Our guide <a href="/learn/is-bpc-157-legal/">Is BPC-157 legal?</a> lists the ten conditions.')
    return f"""
<section class="section" id="prescription">
  <div class="wrap">
    <div class="sec-hd"><div><h2>{escape(name)} on prescription</h2><p>{" ".join(out)}</p></div></div>
  </div>
</section>"""


def pep_faq_pairs(slug):
    """The questions on a substance page with another name, answered from its data."""
    f = pep_alias_facts(slug)
    if not f:
        return []
    alias, quoted, rows, plans = f
    s, name, brands, shop = pep_status(slug), pep_short(slug), pep_brands(slug), pep_shop_row(slug)
    approved = pep_group(s) == "approved"
    pairs = [(f"Is {alias} the same as {name}?",
              f"Yes. {alias} is another name for {name}"
              + (f", the molecule in {and_list(brands)}" if brands and approved else "") + "."
              + (f' {"All " + str(len(rows)) if len(quoted) == len(rows) else f"{len(quoted)} of the {len(rows)}"} FDA warning letter{"s" if len(rows) != 1 else ""} that name it call it {alias}.' if quoted else ""))]
    status = f'{name} is {s["label"]}' + (f" as {and_list(brands)}" if brands and approved else "") + f': {pep_means(slug)[0].lower()}{pep_means(slug)[1:]}'
    pairs.append((f"Is {alias} FDA approved?",
                  status + (f' {escape(shop["name"])}: {escape(shop["plain"])}' if shop else "")))
    p = [r for r in pep_plans(slug) if not no_lead(r)]
    if p:
        r = p[0]
        what = ("compounded, made by a pharmacy and not FDA approved, even when an approved medicine has the same ingredient"
                if r.get("product_kind") == "compounded" else "the seller does not say whether it is compounded"
                if r.get("product_kind") == "not_stated" else "not compounded")
        pairs.append((f"How much does {alias} cost?",
                      f'The lowest plan at the online clinics we track is {usd(r["price_monthly"])} a month '
                      f'({clinic_link(r["seller_slug"], seller_base(r["seller_name"]), True)}, {escape(clean(r["plan_name"]))}), {what}. '
                      f'Checked {nice_date(r["last_seen"])}.'))
    rx = pep_rx(slug, s)[0]
    if approved:
        pairs.append((f"Do I need a prescription for {alias}?",
                      f"{rx}: {name} is an FDA-approved medicine." + (" Research-use shops sell it without one; that is not an approved product." if shop else "")))
    if rows:
        pairs.append((f"Has the FDA warned sellers of {alias}?",
                      f'{plural(len(rows), "FDA warning letter")} we track {"names" if len(rows) == 1 else "name"} {name}, the latest on '
                      f'{nice_date(max(r["letter_date"] for r in rows))}. '
                      + ("These letters are about sellers and advertising, not about the medicine's approval." if approved else "")))
    return pairs


def pep_page(slug):
    """The substance page in one screen (pages.md, Peptide; owner task 3 Nov 2026, audit 11.3, B14, B15): H1, the author
    line, the status line in plain words, "Where to get it"; then the full table (tbl-compact); then Evidence and Facts
    side by side (8 + 4) and the FDA letters; then "What to do next", the guides and the sources."""
    s = pep_status(slug)
    src = PepSources()
    src.n(f'{"FDA" if "fda.gov" in s["url"] else "Source"}, status of {pep_short(slug)}, {nice_date(s["seen"])}', s["url"])
    host = source_word(s["url"])
    status_src = (" and ".join(f'<a href="{escape(x["url"])}" rel="nofollow">{source_word(x["url"])}</a>' for x in s["routes"])
                  if s.get("routes") else f'<a href="{escape(s["url"])}" rel="nofollow">{host}</a>')
    status = (f'<p class="pep-status"><span class="chip chip-{s["chip"]}">{s["label"]}</span> {pep_means(slug)} {status_src}</p>')
    where, first = pep_where(slug)
    ev_id, evidence = unwrap(pep_evidence(slug, src))
    lt_id, letters = unwrap(pep_letters_section(slug))
    clin = bool(pep_clinic_plans(slug) or pep_order_plans(slug))
    sold_id, sold = unwrap(pep_plans_section(slug) if pep_group(s) == "approved" or clin else pep_shops_section(slug))
    sold = sold.replace('class="tbl tbl-cards', 'class="tbl tbl-compact tbl-cards')  # the per-order table too
    hist = price_history(slug)
    # clinics and shops are never mixed in one table (every-page.md): the shops get their own section under the clinics
    _, shops = unwrap(pep_shops_section(slug)) if clin else ("", "")
    shops = shops.replace('class="tbl tbl-cards', 'class="tbl tbl-compact tbl-cards', 1).replace("<h2>Where it is sold</h2>", "<h2>Research-use shops</h2>", 1)
    left = ((f'<div class="panel-line pep-block" id="evidence">{evidence}</div>' if evidence else "")
            + (f'<div class="panel-line pep-block" id="history">{hist}</div>' if hist else "")
            + (f'<div class="panel-line pep-block" id="letters">{letters}</div>' if letters else ""))
    blocks = f'<div class="pep-body"><div class="pep-left">{left}</div><div class="pep-right">{pep_facts(slug, s)}{pep_guides(slug)}{group_link(slug)}</div></div>'
    nxt = pep_next(slug)
    faq = (f'\n<section class="section"><div class="wrap">{faq_block(pep_name(slug) + (f" ({NAMES[slug][0]})" if NAMES.get(slug) else ""), pep_faq_pairs(slug), "faq-h")}</div></section>'
           if pep_faq_pairs(slug) else "")
    return f"""
<section class="hero hero-goal seller-pg pep-pg">
  <div class="wrap">
    <div class="pep-first">
      <div>
        <h1>{escape(pep_name(slug))}</h1>
        {author_line(pep_checked(slug))}
        {status}
        <p class="intro">{" ".join(([f'{escape(pep_name(slug))} ({escape(NAMES[slug][0])}) is one molecule under two names (<a href="#names">see below</a>).'] if pep_alias_facts(slug) else []) + pep_answer(slug, first)[1:])}</p>
      </div>
      {where}
    </div>
  </div>
</section>
{f'<section class="section pep-sold" id="{sold_id or "sold"}"><div class="wrap">{sold}</div></section>' if sold else ""}{f'<section class="section pep-sold" id="shops"><div class="wrap">{shops}</div></section>' if shops else ""}
<section class="section pep-blocks"><div class="wrap">{blocks}</div></section>{pep_pill_section(slug)}{pep_hhs_section(slug)}{pep_alias_section(slug)}{faq}
<section class="section pep-foot">
  <div class="wrap">
    <div class="goal-two">{nxt}
    <section class="pep-sources" aria-labelledby="sources-h"><h2 id="sources-h" class="h-sources">Sources</h2>
    <ol class="small sources">{src.html()}</ol></section></div>
  </div>
</section>
"""


PEP_GROUPS = [("approved", "FDA approved", "Approved medicines: an FDA-approved product exists for a stated use."),
              ("not", "Not approved", "No approved product; research-use shops sell most of them, and some may be made by pharmacies."),
              ("cosmetic", "Cosmetic", "Sold in creams and serums; cosmetics do not need FDA approval.")]


def pep_checked_price(slug):
    """A goal page's hand-checked price for the substance (the option row's price with its source), as (dollars, word):
    the word is the last item of the price's bracket in the option's copy ("generic, pharmacy coupon" -> "pharmacy
    coupon"), else the source's name ("Keeps"). None without one."""
    for g in ALL_GOALS:
        for p in g["peptides"]:
            if subs_of(p) != [slug]:
                continue
            if p.get("price") in PRICE_REF:
                g2 = next(x for x in LIVE_GOALS if x["slug"] == p["price"])
                dollars, name = g2["price_from_usd"], g2["price_source_name"]
            elif p.get("price_source") and p.get("price_from_usd") is not None:
                dollars, name = p["price_from_usd"], p["price_source"]["name"]
            else:
                continue
            said = re.search(r"\$[\d.,]+/mo \(([^)]*)\)", p.get("status_plain", ""))
            return dollars, said.group(1).split(",")[-1].strip() if said else name.split(",")[0].strip()
    return None


def pep_low(slug):
    """One rule for a substance's lowest price (owner UX audit A20, 3 Nov 2026: /peptides/ showed minoxidil at $30/mo from
    a clinic plan, /hair/ at $10/mo checked): the goal page's checked price with its source word, else the lowest clinic
    plan that is not compounded for an approved medicine, else the lowest price per mg at the shops shown."""
    checked = pep_checked_price(slug)
    if checked:
        return f"${checked[0]}/mo, {checked[1]}"
    plan = pep_low_plan(slug) if pep_group(pep_status(slug)) == "approved" else None
    if plan:
        return f'{usd(plan["price_monthly"])}/mo, clinic'
    low = pep_low_shop(slug)
    return f'{per_mg(low["price_per_mg"])}/mg, shop' if low else "none shown"


# A substance that is a drug in one form and a cosmetic in another (GHK-Cu) gets a row in each group, named apart as on
# the goal pages' legal tables (owner UX audit A21, 3 Nov 2026): "GHK-Cu (injection)" under Not approved, "GHK-Cu (cream
# or serum)" under Cosmetic, from the hand-written cosmetic row and the FDA listing.
PEP_COSMETIC_TOO = {x: r for r in LEGAL["rows"] if r.get("status") == "Cosmetic" for x in r.get("substances") or []
                    if x in PEPTIDE_SLUGS and pep_group(pep_status(x)) != "cosmetic"}
PEP_ROUTE = {x: f' ({"injection" if "inject" in (pep_status(x).get("listing") or "").lower() else "as a drug"})' for x in PEP_COSMETIC_TOO}


def pep_means(slug):
    """"What it means" in plain words (owner UX audit B16): the sentence of the status row the legal tables show (the
    lowest rank, as db_status picks it), from list_words; a hand-written status keeps its own sentence."""
    rows = sorted(pep_status_rows(slug), key=lambda r: DB_STATUS[(r["regime"], r["status_value"])][0])
    st = db_status(slug)
    if st and st.get("routes"):  # a status split by route: both rows, each with its route (task 33)
        by = {x["listing"]: ("By injection" if "(for injectable" in x["listing"] else "By other routes") for x in st["routes"]}
        return " ".join(f'{by[r["fda_listing"]]}: {list_words(r)[1][0].lower()}{list_words(r)[1][1:]}'
                        for r in sorted(rows, key=lambda r: by.get(r.get("fda_listing"), "")) if r.get("fda_listing") in by)
    if rows:
        return list_words(rows[0])[1]
    t = pep_status(slug)["sentence"]
    return t[0].upper() + t[1:] + ("" if t.endswith(".") else ".")


PEP_FILTERS = [("approved", "Approved"), ("cosmetic", "Cosmetic"), ("not", "Not approved")]
PEPTIDES_JS = """<script>
(function(){var t=document.getElementById('pep-table'),f=document.querySelector('.pep-filter');if(!t||!f)return;f.hidden=false;
var n=document.getElementById('pep-n'),rows=[].slice.call(t.querySelectorAll('tbody tr')),no=document.getElementById('pep-none'),
nw=[].slice.call(document.querySelectorAll('.pep-narrow'));nw.forEach(function(x){x.hidden=false;});
var ks=[].slice.call(document.querySelectorAll('.pep-narrow .year-chip')),h=new URLSearchParams(location.hash.slice(1)).get('f');
// the narrowing chips keep their state in the hash only (f=sold-compounded,form-oral; site map rules 3.7)
if(h)ks.forEach(function(b){if(h.split(',').indexOf(b.getAttribute('data-check'))>=0)b.setAttribute('aria-pressed','true');});
function draw(){var on={},c=0,p=ks.filter(function(b){return b.getAttribute('aria-pressed')==='true';}).map(function(b){return b.getAttribute('data-check');});
f.querySelectorAll('.year-chip').forEach(function(b){on[b.getAttribute('data-group')]=b.getAttribute('aria-pressed')==='true';});
rows.forEach(function(r){var tk=' '+(r.getAttribute('data-c')||'')+' ',s=on[r.getAttribute('data-group')]&&p.every(function(k){return tk.indexOf(' '+k+' ')>=0;});r.hidden=!s;if(s)c++;});
n.textContent=c+' of '+rows.length+' shown.';if(no){no.hidden=c>0;t.closest('.tbl-wrap').hidden=c===0;}
var u=location.pathname+location.search+(p.length?'#f='+p.join(','):'');if(u!==location.pathname+location.search+location.hash)history.replaceState(null,'',u);}
function tog(e){var b=e.target.closest('.year-chip');if(!b||b.disabled)return;b.setAttribute('aria-pressed',b.getAttribute('aria-pressed')==='true'?'false':'true');draw();}
f.addEventListener('click',tog);nw.forEach(function(x){x.addEventListener('click',tog);});
var rs=document.getElementById('pep-reset');if(rs)rs.addEventListener('click',function(e){e.preventDefault();ks.forEach(function(b){b.setAttribute('aria-pressed','false');});
f.querySelectorAll('.year-chip').forEach(function(b){b.setAttribute('aria-pressed','true');});draw();});
draw();})();
</script>"""


def not_peptide(slug):
    """The database says the substance is not a peptide (site.substance_status.is_peptide; finasteride, minoxidil, orforglipron)."""
    return any(r.get("is_peptide") is False for r in LEGAL_DB or [] if r["substance_slug"] == slug)


def group_table(slugs, caption):
    """The substances of a group page (design/pages/group.md): the /peptides/ A to Z table cut to the group, a "Not a
    peptide" chip right after a name the database flags, a thin (noindex) substance as plain text, and no filter row at
    12 rows or fewer (none of the draft groups has more). Returns (html, rows)."""
    rows = sorted((x for x in slugs if x in PEPTIDE_SLUGS or hand_legal(x)), key=lambda x: pep_name(x).lower())
    name = lambda x: (f'<a class="name" href="/peptides/{x}/">{escape(pep_name(x))}</a>' if x in PEPTIDE_SLUGS and x not in PEP_THIN
                      else f'<span class="name">{escape(pep_name(x))}</span>')
    np_chip = ' <span class="chip chip-neutral">Not a peptide</span>'
    trs = "".join(
        f'<tr><td>{name(x)}{np_chip if not_peptide(x) else ""}</td>'
        f'<td data-l="Status"><span class="chip chip-{pep_status(x)["chip"]}">{pep_status(x)["label"]}</span></td>'
        f'<td data-l="What it means">{pep_means(x)}</td><td class="num" data-l="Lowest price">{pep_low(x)}</td></tr>' for x in rows)
    return (f'<div class="tbl-wrap"><table class="tbl tbl-cards tbl-peptides"><caption class="vh">{escape(caption)}</caption>'
            f'<thead><tr><th scope="col">Substance</th><th scope="col">Status</th><th scope="col">What it means</th>'
            f'<th scope="col">Lowest price</th></tr></thead><tbody>{trs}</tbody></table></div>'), rows


LIST_GROUPS = DATA.get("list_groups") or []  # live ones in site.json, drafts with PC_DRAFTS=1
GROUP_SHOPS_FIRST = 10  # with JavaScript the shops table shows its first ten and "Show all N" (as /sellers/)


def list_members(g):
    """A list-layout group's substances: every database substance of its class that has a status (database or the group's
    checked row), in the table's order."""
    slugs = [s["substance_slug"] for s in DATA.get("substances") or [] if s.get("substance_class") == g["class"]]
    return sorted((x for x in slugs if x in PEPTIDE_SLUGS or hand_legal(x)), key=lambda x: pep_name(x).lower())


def group_link(slug):
    """On a substance page, its list-layout group page (group.md: the group and its main substance link each other)."""
    gs = [g for g in LIST_GROUPS if slug in list_members(g)]
    if not gs:
        return ""
    items = "".join(f'<li><a href="{g["path"]}">{escape(g["crumb"])}</a></li>' for g in gs)
    return f'<section class="related" aria-labelledby="group-h"><h2 id="group-h" class="h-sources">Group</h2><ul>{items}</ul></section>'


GROUP_FILTER_JS = """<script>
(function(){var t=document.getElementById('grp-table'),f=document.querySelector('.grp-filter');if(!t||!f)return;
var q=document.getElementById('grp-q'),c=document.getElementById('grp-clear'),n=document.getElementById('grp-n'),e=document.getElementById('grp-none'),
rows=[].slice.call(t.tBodies[0].rows);var h=new URLSearchParams(location.hash.slice(1));if(h.get('name'))q.value=h.get('name');
function draw(){var s=q.value.trim().toLowerCase(),k=0;rows.forEach(function(r){var hit=!s||r.cells[0].textContent.toLowerCase().indexOf(s)>=0;r.hidden=!hit;if(hit)k++;});
n.textContent=k+' of '+rows.length+' shown.';e.hidden=k>0;t.parentNode.hidden=k===0;
history.replaceState(null,'',s?'#name='+encodeURIComponent(s):location.pathname+location.search);}
var sb=document.getElementById('grp-shops'),mo=document.getElementById('grp-more');if(sb&&mo){var sr=[].slice.call(sb.rows);
sr.forEach(function(r,i){r.hidden=i>=10;});mo.hidden=false;mo.querySelector('button').addEventListener('click',function(){sr.forEach(function(r){r.hidden=false;});mo.hidden=true;});}
f.hidden=false;q.addEventListener('input',draw);[c,document.getElementById('grp-reset')].forEach(function(b){b.addEventListener('click',function(v){v.preventDefault();q.value='';draw();q.focus();});});draw();})();
</script>"""


def list_group_page(g):
    """A group page in the list layout (design/pages/group.md, List layout; owner queue block 20, wave D): the top with the
    short answer and the facts pad, the substances with the name filter, where to buy by kind, guides, what to do next and
    sources. Research-use shops get "Our review" only; a clinic's button follows the paid link rule (clinic_button)."""
    rows = list_members(g)
    table, _ = group_table(rows, f"{g['crumb']} and their FDA status")
    table = table.replace('<table class="tbl', '<table id="grp-table" class="tbl', 1)
    approved = [x for x in rows if pep_group(pep_status(x)) == "approved"]
    checked = max(pep_checked(x) for x in rows)
    srcs = [g["what_src"]]
    hand = {pep_status(x)["url"]: next(s for s in LEGAL["sources"] if s["n"] == hand_legal(x)["src"]) for x in rows if not db_status(x)}
    srcs += list({s["url"]: {"text": s["text"], "url": s["url"]} for s in hand.values()}.values())
    srcs += list({db_status(x)["url"]: {"text": f'{source_word(db_status(x)["url"])}, the status of {pep_name(x)}, first seen by us {nice_date(db_status(x)["seen"])}',
                                         "url": db_status(x)["url"]} for x in rows if db_status(x)}.values())
    ref = lambda i: f'<a class="ref" href="#gsrc-{i}" aria-label="Source {i}"><sup>{i}</sup></a>'
    sold = f'research-use shops sell {"them" if not approved else "the others"}, labelled not for use in people.{ref(2) if len(srcs) > 1 else ""}'
    none = ("None of them is FDA approved; " if not approved else
            f"{and_list([pep_name(x) for x in approved])} {'is' if len(approved) == 1 else 'are'} FDA approved; ")
    lede = f'{escape(g["what"])}{ref(1)} We track {len(rows)} of them. {none}{sold}'
    pad = (f'<aside class="board rx grp-pad" aria-label="The group in numbers"><ul class="facts-list">'
           f'<li><span>Substances</span><span class="num">{len(rows)}</span></li>'
           f'<li><span>FDA approved</span><span class="num">{len(approved)}</span></li></ul>'
           f'<p class="letters-stamp"><span class="stamp">Checked {nice_date(checked)}</span></p></aside>')
    main = "".join(f'<p class="small">{escape(t)}: <a href="/peptides/{x}/">{escape(pep_name(x))}</a>.</p>'
                   for x, t in (g.get("main") or {}).items() if x in PEPTIDE_SLUGS and x not in PEP_THIN)
    shops = sorted((r for r in SHOPS.values() if any(p["seller_slug"] == r["seller_slug"] and p["substance_slug"] in rows for p in PRODUCTS)),
                   key=sellers_order)
    me = sys.modules[__name__]
    def shop_tr(r):
        mine = sorted({p["substance_slug"] for p in PRODUCTS if p["seller_slug"] == r["seller_slug"] and p["substance_slug"] in rows}, key=lambda x: pep_name(x).lower())
        low = vial_ppm([p for p in PRODUCTS if p["seller_slug"] == r["seller_slug"] and p["substance_slug"] in rows])
        names = [pep_name(x) for x in mine]
        return (f'<tr><td><span class="cell-pic">{parts.tile(r["seller_slug"], seller_base(seller_name(r)), 40, shop=True)}<a class="name" href="/sellers/{r["seller_slug"]}/">{seller_name(r)}</a></span></td>'
                f'<td data-l="Sells">{escape(", ".join(names[:3]) + (f" and {len(names) - 3} more" if len(names) > 3 else ""))}</td>'
                f'<td class="num" data-l="From">{per_mg(min(low)) + "/mg" if low else "unknown"}</td>'
                f'<td data-l="Checks">{check_bar(r)}</td><td data-l="FDA letters">{home.where_letters(me, r)}</td>'
                f'<td class="act"><a class="btn btn-line btn-sm" href="/sellers/{r["seller_slug"]}/">Our review</a></td></tr>')
    clinics = sorted((r for r in CLINIC_PROFILES.values() if set(clinic_subs(r)) & set(rows)), key=sellers_order)
    def clinic_tr(r):
        plans = [p for p in clinic_plan_rows(r) if p.get("substance_slug") in rows and p.get("price_monthly") is not None]
        low = min((float(p["price_monthly"]) for p in plans), default=None)
        mine = sorted({p["substance_slug"] for p in plans}, key=lambda x: pep_name(x).lower())
        return (f'<tr><td><span class="cell-pic">{parts.tile(r["seller_slug"], seller_base(seller_name(r)), 40, seller=r)}<a class="name" href="/sellers/{r["seller_slug"]}/">{seller_name(r)}</a></span></td>'
                f'<td data-l="What it prescribes">{escape(", ".join(pep_name(x) for x in mine))}</td>'
                f'<td class="num" data-l="From">{usd(low) + "/mo" if low is not None else "unknown"}</td>'
                f'<td data-l="Checks">{check_bar(r)}</td><td data-l="FDA letters">{home.where_letters(me, r)}</td>'
                f'<td class="act">{clinic_button(r["seller_slug"], "See plans", in_table=True)}</td></tr>')
    th = lambda who, what: (f'<thead><tr><th scope="col">{who}</th><th scope="col">{what}</th><th scope="col">From</th>'
                            f'<th scope="col">Checks</th><th scope="col">FDA letters</th>{ACT_TH}</tr></thead>')
    where = ""
    if clinics:
        where += (f'<h3 class="h-sources">Online clinics</h3><div class="tbl-wrap"><table class="tbl tbl-cards tbl-sellers tbl-where">'
                  f'<caption class="vh">Online clinics that prescribe one of them</caption>{th("Clinic", "What it prescribes")}'
                  f'<tbody>{"".join(clinic_tr(r) for r in clinics)}</tbody></table></div>')
    if shops:
        where += (f'<h3 class="h-sources">Research-use shops</h3><div class="tbl-wrap"><table class="tbl tbl-cards tbl-sellers tbl-where">'
                  f'<caption class="vh">Research-use shops that list one of them, most checks first</caption>{th("Shop", "Sells")}'
                  f'<tbody id="grp-shops">{"".join(shop_tr(r) for r in shops)}</tbody></table></div>'
                  + (f'<p class="legal-more" id="grp-more" hidden><button type="button" class="btn btn-line">Show all {len(shops)}</button></p>'
                     if len(shops) > GROUP_SHOPS_FIRST else "")
                  + '<p class="small sellers-note">A research-use shop sells vials labelled not for use in people. We link to our review of it, never to the shop.</p>')
    where = (f'<section class="section" id="where"><div class="wrap"><h2>Where they are sold</h2>{where}'
             '<p class="small" style="margin-top:16px">Checks are facts we hold about the seller, not a safety or quality grade. <a href="/how-we-rate/">How we rate</a></p>'
             '</div></section>') if where else ""
    words = {w for x in rows for w in (pep_short(x).lower(), x.replace("-", " "))}
    gds = [x for x in guides.GUIDES if not x.get("quiet") and any(w in x["title"].lower() for w in words)][:5]
    guide_li = lambda x: f'<li><a href="/learn/{x["slug"]}/">{escape(x["title"])}</a></li>'
    gd = (f'<section class="section"><div class="wrap"><section class="related" aria-labelledby="gguides-h"><h2 id="gguides-h" class="h-sources">Guides</h2>'
          f'<ul>{"".join(guide_li(x) for x in gds)}</ul></section></div></section>') if gds else ""
    nxt = [f'<li><a href="/peptides/{x}/">{escape(t)}: {escape(pep_name(x))}</a></li>' for x, t in (g.get("main") or {}).items()
           if x in PEPTIDE_SLUGS and x not in PEP_THIN]
    nxt += ['<li><a href="/peptides/">Every peptide we track, with its FDA status</a></li>',
            '<li><a href="/learn/are-peptides-legal-in-the-us/">Are peptides legal in the US?</a></li>']
    src_li = "".join(f'<li id="gsrc-{i}">{escape(s["text"])}: <a href="{escape(s["url"])}" rel="nofollow">{escape(s["url"])}</a></li>'
                     for i, s in enumerate(srcs, start=1))
    return f"""
<section class="section letters-hd">
  <div class="wrap hero-grid">
    <div>
      <h1>{escape(g["h1"])}</h1>
      {author_line(checked)}
      <p class="lede">{lede}</p>
    </div>
    {pad}
  </div>
</section>
<section class="band-2" id="substances">
  <div class="wrap">
    <h2>The {plural(len(rows), "substance")} in this group</h2>
    <div class="letters-filter grp-filter" hidden>
      <div class="legal-filter"><label for="grp-q">Filter by name</label><input class="input" id="grp-q" type="text" autocomplete="off"><button type="button" class="btn btn-line btn-sm" id="grp-clear">Clear</button></div>
      <p class="small" id="grp-n" aria-live="polite"></p>
    </div>
    {table}
    <p class="small" id="grp-none" hidden>Nothing matches these filters. <a href="#substances" id="grp-reset">Clear filters</a></p>
    {main}
  </div>
</section>
{where}{gd}
<section class="section goal-sec goal-next" id="next"><div class="wrap"><div><h2 class="h-sources">What to do next</h2><ul class="next-list">{"".join(nxt)}</ul></div></div></section>
<section class="section" id="sources">
  <div class="wrap">
    <h2 class="h-sources">Sources</h2>
    <ol class="small sources" style="padding-left:1.2em">{src_li}</ol>
  </div>
</section>
{GROUP_FILTER_JS}
"""


def peptides_index():
    """/peptides/ (owner UX audit B16, 3 Nov 2026): one table in A to Z order with a Status column, a row of letters to jump
    to, and the three statuses as filter chips (all on; shown with JavaScript only). Title and H1 unchanged (rule 8)."""
    rows = [(pep_name(x) + PEP_ROUTE.get(x, ""), x, pep_group(pep_status(x)), pep_status(x)["chip"], pep_status(x)["label"],
             pep_means(x), pep_low(x)) for x in PEPTIDE_SLUGS]
    rows += [(f"{pep_name(x)} (cream or serum)", x, "cosmetic", r["chip"], r["status"], r["note"][0].upper() + r["note"][1:] + ".",
              "none shown") for x, r in PEP_COSMETIC_TOO.items()]
    # a cream or serum row is sold as a cosmetic and put on the skin; every other row takes its substance's filter data
    # a row whose status is Cosmetic also counts as sold as a cosmetic, so "Show: Cosmetic" and "Sold as: Cosmetic" agree
    tok = lambda t: (["sold-cosmetic", "form-topical"] if t[0].endswith("(cream or serum)")
                     else filter_tokens("substances", t[1], ["sold-cosmetic"] if t[2] == "cosmetic" and "cosmetic" not in
                                        ((FILTERS.get("substances") or {}).get(t[1]) or {}).get("regulation", []) else []))
    rows.sort(key=lambda t: t[0].lower())
    letter = lambda name: name[0].upper() if name[0].isalpha() else "#"
    firsts = {}
    for t in rows:
        firsts.setdefault(letter(t[0]), t)
    anchor = lambda t: f' id="az-{letter(t[0]).lower()}"' if firsts[letter(t[0])] is t else ""
    trs = "".join(
        f'<tr data-group="{grp}" data-c="{" ".join(tok(t))}"{anchor(t)}>'
        f'<td><a class="name" href="/peptides/{x}/">{escape(name)}</a></td>'
        f'<td data-l="Status"><span class="chip chip-{chip}">{label}</span></td>'
        f'<td data-l="What it means">{sentence}</td><td class="num" data-l="Lowest price">{low}</td></tr>'
        for t in rows for name, x, grp, chip, label, sentence, low in [t])
    jump = "".join(f'<a class="year-chip" href="#az-{k.lower()}">{k}</a>' for k in firsts)
    counts = {k: sum(t[2] == k for t in rows) for k, _ in PEP_FILTERS}
    chips = "".join(f'<button type="button" class="year-chip" data-group="{k}" data-filter="group" data-value="{k}" aria-pressed="true">{w} <span>{counts[k]}</span></button>'
                    for k, w in PEP_FILTERS if counts[k])
    narrow = ""
    for g, pre, label, words in FILTER_GROUPS:
        bs = "".join(f'<button type="button" class="year-chip" data-check="{pre}-{v}" aria-pressed="false"{" disabled" if not k else ""}>{words[v]} <span>{k}</span></button>'
                     for v in filter_values(g) for k in [sum(f"{pre}-{v}" in tok(t) for t in rows)])
        if bs and any(tok(t) for t in rows):
            narrow += f'\n    <div class="year-chips pep-narrow" role="group" aria-labelledby="pep-{pre}" hidden><span id="pep-{pre}">{label}</span>{bs}</div>'
    checked = max(pep_checked(x) for x in PEPTIDE_SLUGS)
    return f"""
<section class="section letters-hd">
  <div class="wrap">
    <h1>Peptides and their FDA status</h1>
    <p class="lede">Every peptide and approved alternative we track, {len(PEPTIDE_SLUGS)} in all, with its FDA status, its source and the lowest price we show. Each name opens its page.</p>
    <p class="letters-stamp"><span class="stamp">Checked {nice_date(checked)}</span><span class="small">Lowest price: the price a goal page checked by hand, else per month at the online clinics for an approved medicine, else per mg at the shops we show.</span></p>
  </div>
</section>
<section class="band-2" id="peptides-list">
  <div class="wrap">
    <nav class="year-chips az-jump" aria-label="Jump to a letter">{jump}</nav>
    <div class="cf pep-cf">
      <div class="cf-bar">
        <div class="year-chips pep-filter" role="group" aria-labelledby="pep-show" hidden><span id="pep-show">Show</span>{chips}</div>
        <button type="button" class="btn btn-line cf-btn" aria-expanded="false" aria-controls="pep-fbody" hidden>Filters <span class="cf-count"></span></button>
        <p class="small cf-n" id="pep-n" aria-live="polite"></p>
      </div>
      <div class="cf-pills" aria-label="Active filters" role="group"></div>
      <div class="cf-panel" id="pep-fbody" hidden>{narrow}
      </div>
    </div>
    <p class="small" id="pep-none" hidden>Nothing matches these filters. <a href="#peptides-list" id="pep-reset">Clear filters</a></p>
    <div class="tbl-wrap"><table class="tbl tbl-cards tbl-peptides" id="pep-table"><caption class="vh">Peptides A to Z with their FDA status</caption>
      <thead><tr><th scope="col">Substance</th><th scope="col">Status</th><th scope="col">What it means</th><th scope="col">Lowest price</th></tr></thead>
      <tbody>{trs}</tbody>
    </table></div>
  </div>
</section>
{PEPTIDES_JS}
{CF_JS}
"""


def pep_signals(slug):
    """What a peptide page carries beyond its status, each as the page shows it (pages.md, Peptide, Thin pages)."""
    s = pep_status(slug)
    approved = pep_group(s) == "approved"
    return {"goal page": bool(pep_goals(slug)), "shop table": bool(pep_shops(slug)),
            "clinic plan": approved and bool(pep_plans(slug)), "FDA letter": bool(LETTER_SUBS_ON and LETTER_SUBS.get(slug)),
            "guide": bool(pep_guides(slug)), "approved brand": approved and bool(pep_brands(slug))}


# Thin pages (pages.md, Peptide; owner task 2 Nov 2026): a page with fewer than three of the six is still built and
# linked, but carries noindex and leaves the sitemap and llms.txt, as /search/ does.
PEP_MIN_SIGNALS = 3
PEP_THIN = [x for x in PEPTIDE_SLUGS + PEP_WAITING if sum(pep_signals(x).values()) < PEP_MIN_SIGNALS]
for _x in [s for r in LEGAL["rows"] if r.get("wait") and not db_status(r["substances"][0]) for s in r["substances"]]:
    assert sum(wait_signals(_x).values()) == sum(pep_signals(_x).values()), f"wait_signals and pep_signals differ for {_x}"

if PEPTIDE_SLUGS:
    PAGES.append(("/peptides/", "peptides/index.html", "Peptides A to Z: FDA status and prices | Peptide Chooser",
                  (f"Every peptide and approved alternative we track, {len(PEPTIDE_SLUGS)} in all, grouped FDA approved, not "
                   "approved and cosmetic, with its source and the lowest price we show."),
                  peptides_index(), item_list_schema("Peptides and their FDA status",
                                                     [(pep_name(x), f"{SITE}/peptides/{x}/") for x in PEPTIDE_SLUGS]),
                  [("/peptides/", "Peptides")]))
    for _x in PEP_THIN:
        NOINDEX.add(f"/peptides/{_x}/")
    for _x in PEPTIDE_SLUGS + PEP_WAITING:  # a waiting page is built, noindex and linked from nowhere
        PAGES.append((f"/peptides/{_x}/", f"peptides/{_x}/index.html", pep_title(_x), pep_description(_x), pep_page(_x), faq_schema(pep_faq_pairs(_x)),
                      [("/peptides/", "Peptides"), (f"/peptides/{_x}/", pep_short(_x))]))

for _g in LIST_GROUPS:  # list-layout group pages (group.md), after the substance pages they link
    if list_members(_g):
        PAGES.append((_g["path"], _g["path"].strip("/") + "/index.html", _g["title"], _g["description"], list_group_page(_g),
                      item_list_schema(_g["crumb"], [(pep_name(x), f"{SITE}/peptides/{x}/" if x in PEPTIDE_SLUGS and x not in PEP_THIN else f"{SITE}{_g['path']}")
                                                     for x in list_members(_g)]),
                      [(_g["path"], _g["crumb"])]))


# Seller offer pages (queue block 28, offers.py): only with PC_OFFERS; nothing is built or linked without it.
_offer_pages, _offer_noindex = offers.pages(sys.modules[__name__])
PAGES += _offer_pages
NOINDEX |= _offer_noindex


# Comparison pages (pages.md, Compare `/compare/<a>-vs-<b>/`; owner task 2 Nov 2026): static, indexable pairs from the
# data /compare/ uses, built after every other page so the "Compared with" lines and "Popular comparisons" can be added
# to /compare/, the /peptides/ pages and the clinic pages here. Substance pairs: every two substances with a page that
# share a goal page. Clinic pairs: every two clinics with a compounded plan of the same substance. One page per pair
# (a-vs-b in alphabetical order, never b-vs-a); no shop pairs; no link to a shop or a clinic.
CMP_CLINIC_SUBS = ("semaglutide", "tirzepatide")
CMP_MAX = 40
CMP_POPULAR = 12


def cmp_slugify(t):
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


def cmp_sub_pairs():
    """{(a, b): [goals they share]} for every two substances with a page on one goal page and the same kind of status
    (both FDA approved, both not approved, or both cosmetic; owner answer Q1 b, 2 Nov 2026), a < b."""
    out = {}
    for g in ALL_GOALS:
        if not g.get("page"):
            continue
        subs = sorted({s for p in g["peptides"] for s in subs_of(p) if s in PEPTIDE_SLUGS})
        for i, a in enumerate(subs):
            for b in subs[i + 1:]:
                if pep_group(pep_status(a)) == pep_group(pep_status(b)) and cmp_sub_searched(a, b):
                    out.setdefault((a, b), []).append(g)
    return out


# A new substance pair needs a measured search (owner, 10 Nov 2026; site map rules, Google rule for /compare/): built only
# when live already (rule 8) or measured above 0 in data/compare_searches.json, with that file's source and check date.
CMP_SEARCHES = json.loads((Path(__file__).parent / "data" / "compare_searches.json").read_text(encoding="utf-8"))


def cmp_sub_searched(a, b):
    key = cmp_path(a, b).strip("/").split("/")[-1]
    m = (CMP_SEARCHES["measured"]["pairs"].get(key) or {}).get("volume") or 0
    return key in CMP_SEARCHES["live"]["pairs"] or m > 0


def cmp_clinic_plan(clinic, sub):
    """The clinic's cheapest compounded plan of the substance, or None."""
    rows = [r for r in PLANS if r["seller_slug"] == clinic and r["substance_slug"] == sub
            and r.get("product_kind") == "compounded" and r.get("price_monthly") is not None]
    return min(rows, key=lambda r: (float(r["price_monthly"]), r["plan_name"]), default=None)


def cmp_clinic_name(slug):
    return seller_base(PROFILES[slug]["seller_name"])


def cmp_url_name(slug):
    """A clinic's part of a compare address: from its database name, so a new display name (data/seller_names.json)
    never moves a live page (site map rules 3.2)."""
    name = SELLER_DB_NAMES.get(slug) or PROFILES[slug]["seller_name"]
    # a database rename to "<new> (formerly <old>)" keeps the old name in the address (queue block W3-WELLMEDR, 18 Nov
    # 2026: "welludr (formerly WellMedr)" stays alan-meds-vs-wellmedr, the slug's name, not ...-welludr-formerly-wellmedr)
    was = re.search(r"\(formerly ([^)]+)\)", name)
    return cmp_slugify(was.group(1) if was else seller_base(name))


# The sitemap index (site map rules 4.4; owner task 23, 8 Nov 2026): sitemap.xml points to one file per page type, and each
# URL carries the date its visible content last changed. dist/lastmod.json keeps each page's visible-text fingerprint and
# that date; the deploy fetches the live copy into LIVE_LASTMOD (tools/live_sitemap.py), so an unchanged page keeps its
# date. A date stamp alone ("Checked 8 Nov 2026") is not a change. Without the live copy every date is DATA_CHECKED.
SITEMAP_TYPES = ("main", "goal", "group", "substance", "seller", "offer", "compare", "guide", "trust")
TRUST_PAGES = {"about", "how-we-rate", "sources", "contact", "corrections", "disclosure", "privacy"}
LIST_PAGES = {"peptides", "sellers", "compare", "learn", "fda-warning-letters", "search"}
_MONTHS = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?"
_DATES = re.compile(rf"\b\d{{1,2}} {_MONTHS} \d{{4}}\b|\b{_MONTHS} \d{{1,2}}, \d{{4}}\b|\b\d{{4}}-\d{{2}}-\d{{2}}\b")


def sitemap_type(path):
    """The sitemap file a page goes in: home and the list pages "main", then the page types of site map rules section 1."""
    bits = path.strip("/").split("/")
    if path == "/" or (len(bits) == 1 and bits[0] in LIST_PAGES):
        return "main"
    if bits[0] in {g["slug"] for g in ALL_GOALS}:
        return "goal"
    if bits[0] in TRUST_PAGES:
        return "trust"
    if bits[0] == "peptides":
        return "substance"
    if bits[0] == "sellers":
        return "offer" if len(bits) == 3 else "seller"  # seller offers in their own file (site map rules, section 1)
    if bits[0] == "compare":
        return "compare"
    if bits[0] == "learn":
        return "guide"
    return "group" if len(bits) == 1 else "main"


def visible_print(html):
    """A page's own words, inside <main> (header, mega menu, footer and cookie panel are outside it), with its dates taken
    out, as a short fingerprint (block D3, 6 Dec 2026: a menu price or a footer count no longer moves every page's date;
    the same rule as tools/lastmod_stable.py, which dates the deployed pages)."""
    m = re.search(r"<main\b[^>]*>(.*)</main>", html, re.S | re.I)
    body = re.sub(r"<(script|style|head|template|svg)\b.*?</\1>", " ", m.group(1) if m else html, flags=re.S | re.I)
    text = " ".join(unescape(re.sub(r"<[^>]+>", " ", body)).split())
    return hashlib.sha256(_DATES.sub("", text).encode("utf-8")).hexdigest()[:16]


def write_sitemaps():
    prev = {}
    if os.environ.get("LIVE_LASTMOD") and Path(os.environ["LIVE_LASTMOD"]).is_file():
        try:
            prev = json.loads(Path(os.environ["LIVE_LASTMOD"]).read_text(encoding="utf-8"))
        except ValueError:
            prev = {}
    marks, files = {}, {t: [] for t in SITEMAP_TYPES}
    for path, out, *_ in PAGES:
        if path in NOINDEX or path in NOINDEX_FOLLOW or path in CANON:
            continue
        h = visible_print((DIST / out).read_text(encoding="utf-8"))
        old = prev.get(path) or {}
        # same own content; or a live mark from before the <main> rule (no "v": 2), which keeps its date once (block D3)
        same = old.get("h") == h if old.get("v") == 2 else bool(old)
        day = old["d"] if same and old.get("d") else DATA_CHECKED
        marks[path] = {"h": h, "d": day, "v": 2}
        files[sitemap_type(path)].append((path, day))
    ns = 'xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"'
    index = []
    for t, urls in files.items():
        if not urls:
            continue
        body = "".join(f"<url><loc>{SITE}{path}</loc><lastmod>{day}</lastmod></url>" for path, day in urls)
        (DIST / f"sitemap-{t}.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset {ns}>{body}</urlset>\n')
        index.append(f"<sitemap><loc>{SITE}/sitemap-{t}.xml</loc><lastmod>{max(d for _, d in urls)}</lastmod></sitemap>")
    (DIST / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><sitemapindex {ns}>{"".join(index)}</sitemapindex>\n')
    (DIST / "lastmod.json").write_text(json.dumps(marks, indent=0, sort_keys=True) + "\n", encoding="utf-8")


def live_paths():
    """The paths already published: the live sitemap the deploy fetches into LIVE_SITEMAP, else the last build's
    dist/sitemap.xml (read before dist is cleared), else none; plus every page of the live pages.json (published_paths)."""
    for f in (os.environ.get("LIVE_SITEMAP"), DIST / "sitemap.xml"):
        if f and Path(f).is_file():
            # the sitemap index (task 23): the last build's own files; the deploy's live copy is flat (tools/live_sitemap.py)
            files = [Path(f)] + (sorted(DIST.glob("sitemap-*.xml")) if Path(f) == DIST / "sitemap.xml" else [])
            text = "".join(x.read_text(encoding="utf-8") for x in files)
            return {x for x in re.findall(re.escape(SITE) + r"(/[^<]*)</loc>", text) if not x.endswith(".xml")} | _PUBLISHED
    return set(_PUBLISHED)


LIVE_PATHS = live_paths()


def cmp_clinic_pairs():
    """{(a, b): [substances]} for every two clinic pages that both have a compounded plan of a substance in
    CMP_CLINIC_SUBS, keyed by the clinics' URL names in alphabetical order. Over CMP_MAX pairs, a pair already live
    always stays (owner answer Q2 a, 3 Nov 2026; rule 8); the others fill up to CMP_MAX, only those where both clinics
    meet 2 or more of the 5 checks (owner task 2 Nov 2026), in order."""
    out = {}
    for sub in CMP_CLINIC_SUBS:
        clinics = sorted({r["seller_slug"] for r in PLANS if r["seller_slug"] in CLINIC_PROFILES and cmp_clinic_plan(r["seller_slug"], sub)},
                         key=cmp_url_name)
        for i, a in enumerate(clinics):
            for b in clinics[i + 1:]:
                out.setdefault((a, b), []).append(sub)
    if len(out) <= CMP_MAX:
        return out
    live = {k: v for k, v in out.items() if cmp_path(*k, clinic=True) in LIVE_PATHS}
    rest = [(k, v) for k, v in out.items() if k not in live and all((PROFILES[x].get("score") or 0) >= 2 for x in k)]
    keep = set(live) | {k for k, _ in rest[:max(CMP_MAX - len(live), 0)]}
    return {k: v for k, v in out.items() if k in keep}


def cmp_path(a, b, clinic=False):
    name = cmp_url_name if clinic else (lambda x: x)
    return f"/compare/{name(a)}-vs-{name(b)}/"


def cmp_table(caption, heads, rows):
    """The /compare/ two-column table, static: the row name, then one cell per side."""
    trs = "".join(f'<tr><th scope="row">{k}</th><td>{x}</td><td>{y}</td></tr>' for k, x, y in rows)
    return (f'<table class="cmp"><caption class="vh">{escape(caption)}</caption><thead><tr><td></td>'
            f'<th scope="col">{heads[0]}</th><th scope="col">{heads[1]}</th></tr></thead><tbody>{trs}</tbody></table>')


STATUS_WORDS = {"approved": "FDA approved", "cosmetic": "sold as a cosmetic"}


def cmp_status_words(slug):
    s = pep_status(slug)
    return STATUS_WORDS.get(pep_group(s), s["label"].lower())


def cmp_status_is(slug, both=False):
    """The status with its verb: "is not approved", "has no approved product on the market" (owner, 10 Nov 2026: "is no
    approved product" was wrong English)."""
    w = cmp_status_words(slug)
    return ("have " if both else "has ") + w if w.startswith("no ") else ("are " if both else "is ") + w


def cmp_sub_cell(slug, goals):
    """One substance's cells, in the row order of cmp_sub_rows."""
    s = pep_status(slug)
    host = source_word(s["url"])
    approved = pep_group(s) == "approved"
    low, n = pep_low_shop(slug), len({r["seller_slug"] for r in pep_shops(slug)})
    # an approved medicine: its cheapest brand or generic plan; a substance that is not approved: its cheapest clinic plan,
    # the same one "<Substance> on prescription: prices" starts with (w3 to-w1, owner task 20 Nov 2026)
    plan = pep_low_plan(slug) if approved else next(iter(pep_clinic_plans(slug)), None)
    opt = next((p for g in goals for p in g["peptides"] if subs_of(p) == [slug]), None) or \
        next((p for g in goals for p in g["peptides"] if slug in subs_of(p)), None)
    guides_ = [g for g in guides.GUIDES if not g.get("quiet") and any(w in g["title"].lower() for w in (pep_short(slug).lower(), slug.replace("-", " ")))]
    return [
        f'<span class="chip chip-{s["chip"]}">{s["label"]}</span><span class="cmp-sub">{s["sentence"]}. '
        f'<a href="{escape(s["url"])}" rel="nofollow">{host}</a>, {nice_date(s["seen"])}</span>',
        ", ".join(f'<a href="/{g["slug"]}/">{g["name"]}</a>' for g in ALL_GOALS if g.get("page") and any(slug in subs_of(p) for p in g["peptides"])),
        ("Not shown: we list clinics, not shops, for an approved medicine" if approved else
         f'<span class="num">{per_mg(low["price_per_mg"])}/mg</span><span class="cmp-sub">lowest of {plural(n, "shop")}</span>' if low else "None shown"),
        (f'<span class="num">{usd(plan["price_monthly"])}/mo</span><span class="cmp-sub">{clinic_link(plan["seller_slug"], seller_base(plan["seller_name"]), True)}, {escape(clean(plan["plan_name"]))}</span>'
         if plan else "No plan we track" if approved else "Not applicable"),
        ", ".join(pep_forms(slug)) or "Unknown",
        opt["does"] if opt else "Not on this goal page",
        ((f'<a href="/fda-warning-letters/?sub={slug}">{plural(len(LETTER_SUBS.get(slug, [])), "letter")}</a><span class="cmp-sub">name{"s" if len(LETTER_SUBS.get(slug, [])) == 1 else ""} it</span>'
          if LETTER_SUBS.get(slug) else "None we track names it") if LETTER_SUBS_ON else
         f'<a href="/fda-warning-letters/">FDA warning letters</a><span class="cmp-sub">listed by company, not by substance</span>') if LETTERS_ALL else "Not listed by substance",
        ", ".join(f'<a href="/learn/{g["slug"]}/">{g["title"]}</a>' for g in guides_) or "No guide names it",
    ]


CMP_SUB_ROWS = ["FDA status", "Goal pages", "Lowest price at shops", "Clinic plans from", "Forms sold", "What the goal page says",
                "FDA letters", "Guides"]


def cmp_sub_answer(a, b):
    """Two or three sentences from data: the statuses, then the prices that can be set side by side."""
    na, nb = pep_short(a), pep_short(b)
    wa, wb = cmp_status_words(a), cmp_status_words(b)
    out = [f"Both {cmp_status_is(a, True)}." if wa == wb else f"{na} {cmp_status_is(a)}; {nb} {cmp_status_is(b)}."]
    la, lb = pep_low_shop(a), pep_low_shop(b)
    pa = pep_low_plan(a) if pep_group(pep_status(a)) == "approved" else None
    pb = pep_low_plan(b) if pep_group(pep_status(b)) == "approved" else None
    if la and lb:
        lo, hi = sorted(((na, la), (nb, lb)), key=lambda x: x[1]["price_per_mg"])
        out.append(f"At the shops we show, {lo[0]} is cheaper per mg: {per_mg(lo[1]['price_per_mg'])}/mg against {per_mg(hi[1]['price_per_mg'])}/mg.")
    elif pa and pb:
        # like with like (owner task w2, 3 Nov 2026): the brand plans of a form both sell, never a pill against a pen
        fa, fb = sub_form_lows(a), sub_form_lows(b)
        common = sorted((k for k in fa if k in fb and k[0] == "brand"), key=lambda k: float(fa[k]["price_monthly"]) + float(fb[k]["price_monthly"]))
        if common:
            k = common[0]
            lo, hi = sorted(((na, fa[k]), (nb, fb[k])), key=lambda x: float(x[1]["price_monthly"]))
            if float(lo[1]["price_monthly"]) != float(hi[1]["price_monthly"]):
                out.append(f"At the online clinics we track, brand {FORM_PLURAL[k[1]]} of {lo[0]} start lower: "
                           f"{usd(lo[1]['price_monthly'])} a month against {usd(hi[1]['price_monthly'])}.")
    else:
        for n, l, p in ((na, la, pa), (nb, lb, pb)):
            if l:
                out.append(f"{n} is from {per_mg(l['price_per_mg'])}/mg at the shops we show.")
            elif p:
                out.append(f"{n} plans start at {usd(p['price_monthly'])} a month at the online clinics we track.")
    return out[:3]


def cmp_title(base, *tails):
    for t in [t for x in tails for t in (f"{base}: {x} | Peptide Chooser", f"{base}: {x}")] + [base]:
        if len(t) <= 60:
            return t
    return base


def cmp_fit(parts):
    """A description from parts, 110 to 160 characters: parts are added while they fit. A date is measured with a
    two-digit day, so the same parts fit on the 9th and on the 11th and the words do not change with the day (tier 1)."""
    out = parts[0]
    for x in parts[1:]:
        if len(out) + 1 + len(re.sub(r"\b(\d) ([A-Z][a-z]{2} \d{4})", r"0\1 \2", x)) <= 160:
            out += " " + x
    return out


# Verdict on the pair pages (pages.md, Compare pairs; owner task w2, UX audit 7.4, B17, B18, 3 Nov 2026): from data only,
# each fact favours one side: the cheaper plan of a form and kind both sell (pen with pen, the #65 rule), the lower
# price per mg at the shops, more clinics or shops selling it, fewer FDA letters naming a research-use substance, a
# different FDA status. "Pick A if ... Pick B if ..." when each side has a fact; one side with two facts names both;
# one fact alone reads "Same FDA status; the difference is ..."; no fact, no block. No effect or side-effect claim.
FORM_PLURAL = {"Pen": "pens", "Pill": "pills", "Injection": "injections", "Topical": "topicals"}


def sub_form_lows(slug):
    """{(kind, form): the substance's cheapest plan of that kind (brand or compounded) and form}."""
    out = {}
    for r in pep_plans(slug):
        kind = "compounded" if plan_kind(r) == "compounded" else "brand" if plan_kind(r) in ("brand", "generic") else None
        if kind and plan_form_word(r) in FORM_PLURAL:
            out.setdefault((kind, plan_form_word(r)), r)
    return out


def cmp_sub_facts(a, b):
    """([(pick, diff)] for a, [(pick, diff)] for b): the facts that favour each side, strongest first."""
    na, nb = pep_short(a), pep_short(b)
    fa, fb = [], []
    side = lambda first: fa if first else fb
    ga, gb = pep_group(pep_status(a)), pep_group(pep_status(b))
    if ga != gb and "approved" in (ga, gb):
        w, o = (a, b) if ga == "approved" else (b, a)
        side(w == a).append(("you want an FDA-approved medicine", f"{pep_short(w)} is FDA approved and {pep_short(o)} {cmp_status_is(o)}"))
    approved = ga == gb == "approved"
    if approved:
        la, lb = sub_form_lows(a), sub_form_lows(b)
        common = sorted((k for k in la if k in lb), key=lambda k: float(la[k]["price_monthly"]) + float(lb[k]["price_monthly"]))
        if common:
            k = common[0]
            x, y = float(la[k]["price_monthly"]), float(lb[k]["price_monthly"])
            if x != y:
                what = f"{k[0]} {FORM_PLURAL[k[1]]}"
                lo = (na, x, y) if x < y else (nb, y, x)
                side(x < y).append((f"price matters most: {what} from {usd(lo[1])}/mo against {usd(lo[2])}",
                                    f"price: {what} of {lo[0]} start at {usd(lo[1])} a month, against {usd(lo[2])}"))
        ca, cb = (len({r["seller_slug"] for r in pep_plans(x)}) for x in (a, b))
        where = "clinic"
    else:
        sa, sb = pep_low_shop(a), pep_low_shop(b)
        if sa and sb and sa["price_per_mg"] != sb["price_per_mg"]:
            x, y = sa["price_per_mg"], sb["price_per_mg"]
            lo = (na, x, y) if x < y else (nb, y, x)
            side(x < y).append((f"price per mg matters most: from {per_mg(lo[1])}/mg against {per_mg(lo[2])}/mg",
                                f"price: {lo[0]} starts at {per_mg(lo[1])}/mg at the shops we show, against {per_mg(lo[2])}/mg"))
        ca, cb = (len({r["seller_slug"] for r in pep_shops(x)}) for x in (a, b))
        where = "shop"
    if ca != cb and min(ca, cb) > 0:
        more = ca > cb
        side(more).append((f"you want more {where}s to choose from: {max(ca, cb)} against {min(ca, cb)}",
                           f"{plural(max(ca, cb), where)} sell {na if more else nb}, against {min(ca, cb)} for {nb if more else na}"))
    if not approved and LETTER_SUBS_ON:
        la_, lb_ = len(LETTER_SUBS.get(a, [])), len(LETTER_SUBS.get(b, []))
        if la_ != lb_:
            side(la_ < lb_).append((f"you want fewer FDA letters naming it: {min(la_, lb_)} against {max(la_, lb_)}",
                                    f"FDA letters: {plural(min(la_, lb_), 'letter')} {'names' if min(la_, lb_) == 1 else 'name'} {na if la_ < lb_ else nb}, against {max(la_, lb_)}"))
    return fa, fb


def cmp_verdict(na, nb, fa, fb, same="Same FDA status; the difference is"):
    """The verdict block and how many facts it states (2, or 0 when it is left out; never 1). `same` opens the one-fact
    sentence: the substances share their FDA status (pairs are built only from the same kind of status)."""
    if fa and fb:
        text, n = f"Pick {na} if {fa[0][0]}. Pick {nb} if {fb[0][0]}.", 2
    elif len(fa) >= 2 or len(fb) >= 2:
        name, f = (na, fa) if len(fa) >= 2 else (nb, fb)
        text, n = f"Pick {name} if {f[0][0]}, or if {f[1][0]}.", 2
    elif fa or fb:
        f = fa or fb
        text, n = f"{same} {f[0][1]}.", 2
    else:
        return "", 0
    return (f'<section class="cmp-verdict" aria-labelledby="verdict-h" data-facts="{n}"><h2 id="verdict-h" class="h-sources">Which to pick</h2>'
            f"<p>{text}</p></section>"), n


def cmp_next(links):
    """"What to do next" on a pair page: the pages the pair has in this build, as a plain link list."""
    items = "".join(f'<li><a href="{h}">{escape(t)}</a></li>' for h, t in links)
    return (f'<section class="cmp-next" aria-labelledby="next-h"><h2 id="next-h" class="h-sources">What to do next</h2>'
            f'<ul class="next-links">{items}</ul></section>') if items else ""


def cmp_brand_table(a, b):
    """Two FDA-approved substances that both have clinic plans (SEO round c, queue block 9): the approved brands, then the
    cheapest brand or generic plan and the cheapest compounded plan per form, and how many clinics sell each, from data."""
    if not (pep_group(pep_status(a)) == pep_group(pep_status(b)) == "approved" and pep_plans(a) and pep_plans(b)):
        return ""
    def forms(x, kind):
        lows = sub_form_lows(x)
        cell = "".join(f'<span class="cmp-form">{f} from <span class="num">{usd(r["price_monthly"])}/mo</span></span>'
                       for (k, f), r in sorted(lows.items(), key=lambda i: float(i[1]["price_monthly"])) if k == kind)
        return cell or "No plan we track"
    def clinics(x, kind):
        n = len({r["seller_slug"] for r in pep_plans(x) if ("compounded" if plan_kind(r) == "compounded" else
                 "brand" if plan_kind(r) in ("brand", "generic") else None) == kind})
        return f'<span class="num">{n}</span>'
    na, nb = pep_short(a), pep_short(b)
    rows = [("Approved brands", *(and_list(pep_brands(x)) or "None listed" for x in (a, b))),
            ("Brand or generic plans", *(forms(x, "brand") for x in (a, b))),
            ("Clinics with a brand or generic plan", *(clinics(x, "brand") for x in (a, b))),
            ("Compounded plans", *(forms(x, "compounded") for x in (a, b))),
            ("Clinics with a compounded plan", *(clinics(x, "compounded") for x in (a, b)))]
    heads = [f'<span class="name">{escape(pep_short(x))}</span>' for x in (a, b)]  # the first table links the sides (check-parts)
    return (f'<section class="cmp-brand" aria-labelledby="brand-h"><h2 id="brand-h">Brand and compounded {escape(na)} and {escape(nb)}</h2>'
            "<p>A brand or generic plan is an FDA-approved product. A compounded plan is made by a pharmacy and not FDA approved, "
            "even when an approved medicine has the same ingredient. Prices are the lowest monthly price per form at the online "
            f"clinics we track, checked {nice_date(max(pep_checked(a), pep_checked(b)))}.</p>"
            + cmp_table(f"Brand and compounded {na} and {nb}", heads, rows) + "</section>")


def cmp_sub_faq_pairs(a, b):
    """The questions on a substance pair page, answered from its data (SEO round c, queue block 9)."""
    na, nb = pep_short(a), pep_short(b)
    ans = cmp_sub_answer(a, b)
    sa, sb = pep_status(a), pep_status(b)
    approved = {x: pep_group(pep_status(x)) == "approved" for x in (a, b)}
    if not any(approved.values()) and sa["sentence"] == sb["sentence"]:
        st = ans[0] + f' For both, {sa["sentence"]}.'
    else:
        st = ans[0] + "".join(f' {pep_short(x)}: {pep_status(x)["sentence"]}.' for x in (a, b) if not approved[x])
    br = [f"{pep_short(x)}: {and_list(pep_brands(x))}" for x in (a, b) if approved[x] and pep_brands(x)]
    if br:
        st += f' Approved brands: {"; ".join(br)}.'
    st += f" Checked against the FDA lists on {nice_date(max(sa['seen'], sb['seen']))}."
    pairs = [(f"Is {na} or {nb} FDA approved?", st)]
    price = [x for x in ans[1:]]
    # the cheapest compounded plan of a form the table shows, so the answer and the table agree
    comp = [(pep_short(x), min((r for (k, _), r in sub_form_lows(x).items() if k == "compounded"),
                               key=lambda r: float(r["price_monthly"]), default=None)) for x in (a, b) if approved[x]]
    comp = [(n, r) for n, r in comp if r]
    if len(comp) == 2:
        price.append(f"Compounded plans, made by a pharmacy and not FDA approved, start at {usd(comp[0][1]['price_monthly'])} a month for "
                     f"{comp[0][0]} and {usd(comp[1][1]['price_monthly'])} for {comp[1][0]}.")
    if price:
        pairs.append((f"Which is cheaper, {na} or {nb}?", " ".join(price)))
    cnt = {x: len({r["seller_slug"] for r in (pep_plans(x) if approved[x] else pep_shops(x))}) for x in (a, b)}
    say = lambda x: (f'{plural(cnt[x], "online clinic")} we track {"has" if cnt[x] == 1 else "have"} a plan for {pep_short(x)}' if approved[x] else
                     f'{plural(cnt[x], "research-use shop" if pep_group(pep_status(x)) == "not" else "shop")} we show {"lists" if cnt[x] == 1 else "list"} {pep_short(x)}')
    if cnt[a] and cnt[b] and approved[a] == approved[b]:
        where = f"{say(a)}, and {cnt[b]} {'for' if approved[b] else 'list'} {nb}"
    else:
        where = "; ".join(say(x) for x in (a, b) if cnt[x])
    if where:
        pairs.append((f"Where can I get {na} or {nb}?", where + ". Each seller's page shows its checks."))
    if LETTERS_ALL and LETTER_SUBS_ON:
        la, lb = len(LETTER_SUBS.get(a, [])), len(LETTER_SUBS.get(b, []))
        pairs.append((f"Do FDA warning letters name {na} or {nb}?",
                      (f'{plural(la, "FDA warning letter")} we track {"names" if la == 1 else "name"} {na}' if la else f"No FDA warning letter we track names {na}")
                      + (f', and {lb} {"names" if lb == 1 else "name"} {nb}.' if lb else f", and none names {nb}.")
                      + (" These letters are about sellers and advertising, not about the medicine's approval." if all(approved.values()) else "")))
    return pairs


def cmp_sub_page(a, b, goals):
    na, nb = pep_short(a), pep_short(b)
    checked = max(pep_checked(a), pep_checked(b))
    heads = [f'<a class="name" href="/peptides/{x}/">{escape(pep_short(x))}</a><span class="cmp-sub">{pep_status(x)["label"]}</span>' for x in (a, b)]
    ca, cb = cmp_sub_cell(a, goals), cmp_sub_cell(b, goals)
    both_ok = pep_group(pep_status(a)) == pep_group(pep_status(b)) == "approved"
    # an approved medicine has no shop price row; the letters are one line under the table (owner task w2, 3 Nov 2026)
    rows = [r for r in zip(CMP_SUB_ROWS, ca, cb) if r[0] != "FDA letters" and not (both_ok and r[0] == "Lowest price at shops")]
    table = cmp_table(f"{na} and {nb}", heads, rows)
    if LETTERS_ALL and LETTER_SUBS_ON:
        cnt = lambda x: (f'<a href="/fda-warning-letters/?sub={x}">{plural(len(LETTER_SUBS.get(x, [])), "letter")}</a> '
                         f'{"names" if len(LETTER_SUBS.get(x, [])) == 1 else "name"} {escape(pep_short(x))}')
        table += (f'<p class="small cmp-letters">FDA warning letters we track: {cnt(a)}, {cnt(b)}. '
                  "These letters are about sellers and advertising, not about the medicine's approval.</p>")
    verdict, _ = cmp_verdict(na, nb, *cmp_sub_facts(a, b))
    sold = {x for r in PROFILES.values() for x in (clinic_subs(r) if r["seller_slug"] in CLINIC_PROFILES else shop_subs(r))}
    nxt = cmp_next([(f"/peptides/{x}/", f"{pep_short(x)}: FDA status and prices") for x in (a, b)]
                   + [(f'/{g["slug"]}/', f'{g["label"]}: every option compared') for g in goals[:1]]
                   + ([(f"/sellers/#substance={a}", f"Sellers of {na} we track")] if a in sold and PROFILES else []))
    plans = [pep_low_plan(x) if pep_group(pep_status(x)) == "approved" else None for x in (a, b)]
    pre = f'?a=p.{plans[0]["seller_slug"]}.{plans[0]["plan_slug"]}&amp;b=p.{plans[1]["seller_slug"]}.{plans[1]["plan_slug"]}' if all(plans) else ""
    more = cmp_brand_table(a, b) + faq_block(f"{na} and {nb}", cmp_sub_faq_pairs(a, b), "faq-h")
    body = cmp_body(f"{na} vs {nb}", checked, cmp_sub_answer(a, b), table,
                    [(f"/peptides/{a}/", na), (f"/peptides/{b}/", nb)], pre,
                    "Statuses come from the FDA lists; prices are the lowest we show, per mg at the shops or per month at the online clinics.",
                    verdict, "")
    body += cmp_rx_prices(a, b)
    # the brand table and the questions in their own section, then "What to do next" (SEO round c, queue block 9)
    body += (f'<section class="section" id="more"><div class="wrap">{more}</div></section>\n' if more else "") \
        + (f'<section class="section"><div class="wrap">{nxt}</div></section>\n' if nxt else "")
    dparts = [f"{na} vs {nb}: {cmp_sub_answer(a, b)[0][:-1]}.", *cmp_sub_answer(a, b)[1:2],
              f'Both on our {goals[0]["name"].lower()} page.']
    # too short (queue block 57, 21 Nov 2026): the vardenafil sentence, with the clinic counts "Which to pick" shows
    nc = [len({r["seller_slug"] for r in pep_plans(x)}) for x in (a, b)]
    if len(cmp_fit(dparts + ["Checked 30 Sep 2026."])) < 110 and both_ok and all(nc):
        dparts.append(f"Plans at {nc[0]} and {nc[1]} online clinics we track.")
    desc = cmp_fit(dparts + [f"Checked {nice_date(checked)}."])
    return cmp_title(f"{na} vs {nb}", "FDA status and prices"), desc, body


def cmp_rx_prices(a, b):
    """"<Substance> on prescription: prices" under the comparison band of a substance pair (design/pages/compare.md; queue
    block 17, ODOBRENO DIZAJN - Karlo - 20. 11. 2026 - sermorelin on compare): the substance page's clinic table for the
    side that clinics prescribe, only when that side has clinic plans and the other has none."""
    sides = [x for x in (a, b) if pep_clinic_plans(x)]
    if len(sides) != 1:
        return ""
    x = sides[0]
    o = b if x == a else a
    _, sec = unwrap(pep_plans_section(x))
    sec = (sec.replace('class="tbl tbl-cards', 'class="tbl tbl-compact tbl-cards', 1)
           .replace("<h2>Online clinic prices</h2>", f'<h2 id="rx-h">{escape(pep_short(x))} on prescription: prices</h2>', 1)
           .replace('</h2><p>', f'</h2><p>{cmp_rx_lead(x, o)} ', 1))
    return f'<section class="section pep-sold cmp-rx" id="clinics" aria-labelledby="rx-h"><div class="wrap">{sec}</div></section>\n'


def cmp_rx_lead(x, o):
    """The lead of "<Substance> on prescription: prices" on a substance pair (queue block 34, w3, 20 Nov 2026): which side
    clinics prescribe, how many plans and clinics we track and the lowest monthly price, how many say a compounding
    pharmacy makes it, and the other side's FDA status sentence, so each pair reads apart from the substance page."""
    plans = pep_clinic_plans(x)
    clinics = len({r["seller_slug"] for r in plans})
    low = min(float(r["price_monthly"]) for r in plans if r.get("price_monthly"))
    made = sum(1 for r in plans if r.get("product_kind") == "compounded")
    nx, no = escape(pep_short(x)), escape(pep_short(o))
    st = (pep_status(o) or {}).get("sentence")
    out = (f"{nx} is not FDA approved, and online clinics prescribe it after a visit: from {usd(low)}/mo at the "
           f"{clinics} clinics we track.")
    if made:
        out += f" {made} of the {len(plans)} plans say a compounding pharmacy makes it."
    out += f" We track no clinic plan for {no}" + (f", whose FDA status reads: {escape(st)}." if st else ".")
    return out


def cmp_body(h1, checked, answer, table, links, pre, note, verdict="", nxt=""):
    more = " and ".join(f'<a href="{u}">{escape(t)}</a>' for u, t in links)
    return f"""
<section class="section letters-hd">
  <div class="wrap">
    <h1>{escape(h1)}</h1>
    <p class="lede">{" ".join(answer)}</p>
    {author_line(checked)}
    {verdict}
    <p class="small">{note}</p>
  </div>
</section>
<section class="band-2" id="compare-two">
  <div class="wrap">
    {table}
    <p class="small" style="margin-top:16px">Our pages on each: {more}.</p>
    {f'<p class="cmp-link"><a class="btn btn-line" href="/compare/{pre}">Compare any two</a></p>' if pre else ""}
    {nxt}
  </div>
</section>
"""


def clinic_forms(c, sub):
    """{form: the clinic's cheapest compounded plan of the substance in that form}, cheapest form first."""
    out = {}
    for r in sorted((r for r in PLANS if r["seller_slug"] == c and r["substance_slug"] == sub and r.get("product_kind") == "compounded"
                     and r.get("price_monthly") is not None), key=lambda r: (float(r["price_monthly"]), r["plan_name"])):
        out.setdefault(plan_form_word(r), r)
    return out


def cmp_form_cell(c, other, sub):
    """One side's price cell: the plan and its form when both clinics sell the substance in the same single form, else one
    line per form ("Pen from $299/mo")."""
    mine, theirs = clinic_forms(c, sub), clinic_forms(other, sub)
    if len(mine) == 1 and list(mine) == list(theirs):
        (form, r), = mine.items()
        return f'<span class="num">{usd(r["price_monthly"])}/mo</span><span class="cmp-sub">{escape(clean(r["plan_name"]))} · {form}</span>'
    return "".join(f'<span class="cmp-form">{form} from <span class="num">{usd(r["price_monthly"])}/mo</span></span>' for form, r in mine.items())


def cmp_clinic_cells(c, subs, other=None):
    p = PROFILES[c]
    plans = [cmp_clinic_plan(c, s) for s in subs]
    marks = "".join(f'<span class="chip chip-{"ok" if p.get(k) else "neutral"} mark-{"yes" if p.get(k) else "no"}">'
                    f'<span class="vh">{t}: {"yes" if p.get(k) else "no"}</span><span aria-hidden="true">{t}</span></span>' for k, t in seller_checks(p))
    fee = plans[0].get("membership_fee_monthly")
    n, last = p.get("fda_letter_count") or 0, p.get("last_fda_letter_date")
    state = STATES.get(p.get("entity_state") or "", p.get("entity_state") or "")
    company = ("No registered company found" if not shown_company(p) else
               f'{escape(clean(p["entity_name"]))}{", " + state if state else ""}'
               f'<span class="cmp-sub">{"State registry" if p["entity_evidence"] == "registry" else "Named in an FDA letter"}</span>')
    return [cmp_form_cell(c, other, s) for s in subs] + [
        "Not known" if fee is None else "None, all-in" if float(fee) == 0 else f"{usd(fee)}/mo, included",
        f'<a class="chip chip-warn chip-link" href="{letter_href(p["seller_slug"])}">FDA letter {nice_date(last)}</a>' if n and last else "None",
        f'{rating_chip(p)}<span class="score"><span class="score-n"><span class="num">{score_of(p)}</span> of {out_of(p)} checks</span>'
        f'<span class="score-marks">{marks}</span></span>',
        company,
        nice_date(max(r["last_seen"] for r in plans)),
    ]


def first_month(r):
    """What a plan costs in its first month with the care or membership fee (owner's audit, 7 Nov 2026: a "cheaper" verdict
    compares this total, not the price alone). A fee the data does not know counts as none and is said so. An intro price
    counts only while the page still offers it (queue block 48)."""
    return float(r["price_first_month"] if intro_active(r) else r["price_medicine"]) + float(r.get("membership_fee_monthly") or 0)


def first_month_note(r):
    """"$286 with care ($151 a month + $135/mo care)", "$159 all-in" or "$129 (care fee not known)"; an intro price always
    names the standard price after it: "$199 first month, then $349/mo" (queue block 48)."""
    intro = intro_active(r)
    fee, base = r.get("membership_fee_monthly"), float(r["price_first_month"] if intro else r["price_medicine"])
    month = "first month" if intro else "a month"
    then = f", then {usd(r['price_monthly'])}/mo" if intro else ""
    if fee is None:
        return f"{usd(base)}{' first month' if intro else ''}{then} ({MEMBERSHIP_UNKNOWN if r.get('membership_required') else 'care fee not known'})"
    if float(fee) == 0:
        return f"{usd(base)} all-in{' first month' if intro else ''}{then}"
    return f"{usd(first_month(r))} with care ({usd(base)} {month} + {usd(fee)}/mo care){then}"


def cmp_clinic_answer(a, b, subs):
    na, nb = cmp_clinic_name(a), cmp_clinic_name(b)
    out = []
    for s in subs:
        fa, fb = clinic_forms(a, s), clinic_forms(b, s)
        # the verdict compares one form both sell (the cheapest such form), and names it
        common = sorted((f for f in fa if f in fb and f != FORM_NOT_STATED), key=lambda f: first_month(fa[f]) + first_month(fb[f]))
        if list(fa) == list(fb) == [FORM_NOT_STATED]:
            common = [FORM_NOT_STATED]
        if not common:
            # no form both state: no "cheaper", each side's lowest price with its form, or that it states none
            side = lambda n, fs: "; ".join(f"{n} {usd(r['price_monthly'])} a month" + ("" if f == FORM_NOT_STATED else f" ({f.lower()})")
                                           for f, r in list(fs.items())[:1]) + (", form not stated" if list(fs)[0] == FORM_NOT_STATED else "")
            out.append(f"For compounded {s}, the two do not list the same form, so neither is called cheaper: "
                       f"{side(na, fa)}; {side(nb, fb)}.")
            continue
        form = common[0]
        pa, pb = fa[form], fb[form]
        what = (f"compounded {s} (neither plan states the form)" if form == FORM_NOT_STATED else
                f"compounded {s} as {'' if form == 'Drops' else 'an ' if form[0] in 'AEIOU' else 'a '}{form.lower()}")
        if first_month(pa) == first_month(pb):
            out.append(f"For {what}, both come to {usd(first_month(pa))} in the first month, care included.")
            continue
        lo, hi = sorted(((na, pa), (nb, pb)), key=lambda x: first_month(x[1]))
        out.append(f"For {what}, {lo[0]} is cheaper in the first month: {first_month_note(lo[1])} against {first_month_note(hi[1])}.")
    la, lb = [(PROFILES[x].get("fda_letter_count") or 0, PROFILES[x].get("last_fda_letter_date")) for x in (a, b)]
    if la[0] and lb[0]:
        out.append("Both have an FDA warning letter.")
    elif la[0] or lb[0]:
        (n, (_, d)), other = ((na, la), nb) if la[0] else ((nb, lb), na)
        out.append(f"{n} has an FDA warning letter{' from ' + nice_date(d) if d else ''}; {other} has none.")
    else:
        out.append("Neither has an FDA warning letter.")
    return out[:3]


def cmp_clinic_facts(a, b, subs):
    """The clinic pair's facts (as cmp_sub_facts): the cheaper plan of a form both sell, no FDA letter, more checks met."""
    na, nb = cmp_clinic_name(a), cmp_clinic_name(b)
    fa, fb = [], []
    side = lambda first: fa if first else fb
    for sub in subs[:1]:
        xa, xb = clinic_forms(a, sub), clinic_forms(b, sub)
        common = sorted((f for f in xa if f in xb and f in FORM_PLURAL), key=lambda f: first_month(xa[f]) + first_month(xb[f]))
        if common:
            f = common[0]
            x, y = first_month(xa[f]), first_month(xb[f])
            if x != y:
                lo, hi = (na, xa[f], xb[f]) if x < y else (nb, xb[f], xa[f]), (xb[f] if x < y else xa[f])
                what = f"compounded {sub} {FORM_PLURAL[f]}"
                side(x < y).append((f"price matters most: in the first month, {what} cost {first_month_note(lo[1])} against {first_month_note(hi)}",
                                    f"price: in the first month, {what} at {lo[0]} cost {first_month_note(lo[1])} against {first_month_note(hi)}"))
    la, lb = (PROFILES[x].get("fda_letter_count") or 0 for x in (a, b))
    if bool(la) != bool(lb):
        side(not la).append(("you want a clinic with no FDA warning letter",
                             f"{nb if lb else na} has an FDA warning letter and {na if lb else nb} has none"))
    sa, sb = (score_of(PROFILES[x]) or 0 for x in (a, b))
    if sa != sb:
        side(sa > sb).append((f"you want more of our four checks met: {max(sa, sb)} against {min(sa, sb)}",
                              f"{na if sa > sb else nb} meets {max(sa, sb)} of our four checks, against {min(sa, sb)}"))
    return fa, fb


def cmp_clinic_page(a, b, subs):
    na, nb = cmp_clinic_name(a), cmp_clinic_name(b)
    plans = [cmp_clinic_plan(x, subs[0]) for x in (a, b)]
    checked = max(r["last_seen"] for x in (a, b) for r in (cmp_clinic_plan(x, s) for s in subs))
    heads = [f'{parts.tile(x, cmp_clinic_name(x), 40, seller=PROFILES.get(x))}<a class="name" href="/sellers/{x}/">{escape(cmp_clinic_name(x))}</a><span class="cmp-sub">Online clinic</span>' for x in (a, b)]
    rows = [f"Compounded {s}" for s in subs] + ["Care fee", "FDA letter", "Checks", "Company", "Prices checked"]
    table = cmp_table(f"{na} and {nb}", heads, list(zip(rows, cmp_clinic_cells(a, subs, b), cmp_clinic_cells(b, subs, a))))
    pre = f'?a=p.{plans[0]["seller_slug"]}.{plans[0]["plan_slug"]}&amp;b=p.{plans[1]["seller_slug"]}.{plans[1]["plan_slug"]}'
    answer = cmp_clinic_answer(a, b, subs)
    verdict, _ = cmp_verdict(na, nb, *cmp_clinic_facts(a, b, subs), same="The one difference we hold is")
    nxt = cmp_next([(f"/sellers/{x}/", f"{cmp_clinic_name(x)}: plans, prices and checks") for x in (a, b)]
                   + [(f"/peptides/{x}/", f"{pep_short(x)}: FDA status and prices") for x in subs if x in PEPTIDE_SLUGS]
                   + ([("/weight-loss/", "Weight loss: every option compared")] if any(p[0] == "/weight-loss/" for p in PAGES) else []))
    body = cmp_body(f"{na} vs {nb}", checked, answer, table, [(f"/sellers/{a}/", na), (f"/sellers/{b}/", nb)], pre,
                    "Prices are the clinics' published monthly prices. Checks are facts we hold about the clinic, not a safety or quality grade.",
                    verdict, nxt)
    what = " and ".join(f"compounded {s}" for s in subs)
    first = f"{na} vs {nb} for {what}: monthly price, care fee, FDA warning letters and four background checks."
    if len(first) > 160:  # a long clinic name ("Shed (formerly ShedRx)", queue block 39): "compounded" once
        first = f"{na} vs {nb} for compounded {' and '.join(subs)}: monthly price, care fee, FDA warning letters and four background checks."
    desc = cmp_fit([first,
                    answer[-1], f"Checked {nice_date(checked)}."])
    return cmp_title(f"{na} vs {nb}", "prices, care fees and checks", "prices and checks"), desc, body


CMP_PAGES = []  # (path, title, kind, weight, a, b): one per pair, for the links in
HAS_COMPARE = any(p[0] == "/compare/" for p in PAGES)  # the pairs hang under /compare/ (breadcrumb, "Compare any two")
if PEPTIDE_SLUGS and HAS_COMPARE:
    for (_a, _b), _goals in cmp_sub_pairs().items():
        _t, _d, _body = cmp_sub_page(_a, _b, _goals)
        _w = sum(len({r["seller_slug"] for r in pep_shops(x)}) + len(pep_plans(x)) for x in (_a, _b))
        CMP_PAGES.append((cmp_path(_a, _b), f"{pep_short(_a)} vs {pep_short(_b)}", "sub", _w, _a, _b))
        PAGES.append((cmp_path(_a, _b), cmp_path(_a, _b).strip("/") + "/index.html", _t, _d, _body, faq_schema(cmp_sub_faq_pairs(_a, _b)),
                      [("/compare/", "Compare any two"), (cmp_path(_a, _b), f"{pep_short(_a)} vs {pep_short(_b)}")]))
if CLINIC_PROFILES and HAS_COMPARE:
    for (_a, _b), _subs in cmp_clinic_pairs().items():
        _t, _d, _body = cmp_clinic_page(_a, _b, _subs)
        _w = len(clinic_plan_rows(PROFILES[_a])) + len(clinic_plan_rows(PROFILES[_b]))
        _p = cmp_path(_a, _b, clinic=True)
        if T4_NOINDEX:
            NOINDEX_FOLLOW.add(_p)
        CMP_PAGES.append((_p, f"{cmp_clinic_name(_a)} vs {cmp_clinic_name(_b)}", "clinic", _w, _a, _b))
        PAGES.append((_p, _p.strip("/") + "/index.html", _t, _d, _body, "",
                      [("/compare/", "Compare any two"), (_p, f"{cmp_clinic_name(_a)} vs {cmp_clinic_name(_b)}")]))


def gone_compare_moves(live_paths, built_page, clinics, compared):
    """(old path, new path) for every live clinic comparison this build no longer makes (owner, 20 Nov 2026: Good Life Meds'
    only plan lost its standard price, spec 0036, and its six comparisons left the build; no page just disappears).
    `clinics` maps a clinic's address name to its seller slug, `compared` holds the address names still in a built pair. The
    page goes to the seller page of the side that left every comparison, else of its first side, else to /compare/. A pair
    of substances, a path the build has and a page whose target is not built are never moved."""
    moves = {}
    for p in sorted(live_paths):
        m = re.fullmatch(r"/compare/([a-z0-9-]+)-vs-([a-z0-9-]+)/", p)
        if not m or built_page(p):
            continue
        sides = [x for x in m.groups() if x in clinics]
        if len(sides) != 2:
            continue
        left = [x for x in sides if x not in compared] or sides
        target = f"/sellers/{clinics[left[0]]}/"
        moves[p] = target if built_page(target) else "/compare/"
    return {o: n for o, n in moves.items() if built_page(n)}


def cmp_compared_with(key):
    """"Compared with: A, B." for a /peptides/ page or a clinic page, or "" when it is in no pair."""
    links = [f'<a href="{p}">{escape(t)}</a>' for p, t, _, _, a, b in CMP_PAGES if key in (a, b)]
    return f'<p class="compared"><strong>Compared with:</strong> {", ".join(links)}</p>' if links else ""


def compare_sub(slug):
    """One substance's column in the tool (owner task w2, 3 Nov 2026): status, clinic price per form, lowest per mg, letters,
    goal pages."""
    s = pep_status(slug)
    forms = {}
    for r in pep_plans(slug):
        forms.setdefault(plan_form_word(r), r)
    low, n = pep_low_shop(slug), len({r["seller_slug"] for r in pep_shops(slug)})
    nl = len(LETTER_SUBS.get(slug, []))
    return {"k": "sub", "h": f'<a class="name" href="/peptides/{slug}/">{escape(pep_short(slug))}</a><span class="cmp-sub">{s["label"]}</span>', "c": [
        ("FDA status", f'<span class="chip chip-{s["chip"]}">{s["label"]}</span><span class="cmp-sub">{s["sentence"]}.</span>'),
        ("Clinic plans from", "".join(f'<span class="cmp-form">{f} from <span class="num">{usd(r["price_monthly"])}/mo</span></span>'
                                      for f, r in forms.items()) or "No plan we track"),
        ("Lowest per mg", f'<span class="num">{per_mg(low["price_per_mg"])}/mg</span><span class="cmp-sub">lowest of {plural(n, "shop")}</span>' if low else "None shown"),
        ("FDA letters", (f'{plural(nl, "letter")} {"names" if nl == 1 else "name"} it' if nl else "None we track names it") if LETTER_SUBS_ON else "Not listed by substance"),
        ("Goal pages", ", ".join(f'<a href="/{g["slug"]}/">{g["name"]}</a>' for g in ALL_GOALS if g.get("page") and any(slug in subs_of(p) for p in g["peptides"])) or "None")]}


def cmp_tool_subs():
    """Adds the substances to /compare/: their options (the third group) and data, with the pair pages the tool opens."""
    global COMPARE_DATA
    if not COMPARE_DATA:
        return ""
    data = json.loads(COMPARE_DATA)
    subs = sorted(PEPTIDE_SLUGS, key=lambda x: pep_short(x).lower())
    data.update({f"u.{x}": compare_sub(x) for x in subs})
    data["_pairs"] = {f"u.{a}|u.{b}": p for p, _, kind, _, a, b in CMP_PAGES if kind == "sub"}
    COMPARE_DATA = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return ('<optgroup label="Substances">' + "".join(f'<option value="u.{x}">{escape(pep_short(x))}</option>' for x in subs) + "</optgroup>") if subs else ""


def cmp_links_in():
    """Popular comparisons on /compare/ (the substance pairs the tool can make, the most shops or plans first), the
    substances in the tool and the "Compared with" lines."""
    sub_opts = cmp_tool_subs()
    top = sorted((x for x in CMP_PAGES if x[2] == "sub"), key=lambda x: (-x[3], x[1].lower()))[:CMP_POPULAR]
    popular = (f'<section class="section" id="popular"><div class="wrap"><section class="related" aria-labelledby="popular-h">'
               f'<h2 id="popular-h" class="h-sources">Popular comparisons</h2><ul>'
               + "".join(f'<li><a href="{p}">{escape(t)}</a></li>' for p, t, *_ in top) + "</ul></section></div></section>\n") if top else ""
    for i, (path, out, title, desc, body, schema, crumb) in enumerate(PAGES):
        if path == "/compare/":
            body = body.replace("<!--cmp-subs-->", sub_opts)
            if popular:
                body = body.replace(COMPARE_JS, popular + COMPARE_JS, 1)
        elif path.startswith("/peptides/") and path.count("/") == 3:
            slug = path.split("/")[2]
            pairs = [c for c in CMP_PAGES if slug in (c[4], c[5])]
            c = max(pairs, key=lambda c: (c[3], c[1])) if pairs else None
            body = body.replace(f"<!--pair-foot:{slug}-->", f'<p class="small where-foot"><a href="{c[0]}">Compare side by side: {escape(c[1])}</a></p>' if c else "")
            body = body.replace(f"<!--pair-li:{slug}-->", "".join(f'<li><a href="{x[0]}">Compare side by side: {escape(x[1])}</a></li>'
                                                                 for x in sorted(pairs, key=lambda x: (-x[3], x[1]))))
            line = ""  # the pair is in "What to do next" now (owner task 3 Nov 2026)
            body = body.replace('<section class="section pep-foot">\n  <div class="wrap">', '<section class="section pep-foot">\n  <div class="wrap">\n    ' + line, 1)
        elif path.startswith("/sellers/") and path.count("/") == 3 and path.split("/")[2] in CLINIC_PROFILES:  # not an offer page
            line = cmp_compared_with(path.split("/")[2])
            body += f'<section class="section"><div class="wrap">{line}</div></section>\n' if line else ""
        PAGES[i] = (path, out, title, desc, body, schema, crumb)


cmp_links_in()


# Home, footer and llms.txt catch up with the site (pages.md, Home, Every page, 404; owner task 2 Nov 2026). Built after
# every other page so they list only what this build has.
def built(path):
    return any(p[0] == path for p in PAGES)


def head_cta():
    """The header's one btn-ink, "Find a seller" (owner task 3 Nov 2026); under 1180px the last row of the open Menu."""
    return '<div class="head-cta"><a class="btn btn-ink" href="/sellers/">Find a seller</a></div>' if built("/sellers/") else ""


# Footer (pages.md, Every page; owner task 3 Nov 2026, the "Home v2" sketch): the logo column, then Browse, Trust and Data,
# each link only when its page is in this build.
FOOT_COLS = [("Browse", [("/", "Peptides by goal"), ("/sellers/", "Sellers"), ("/peptides/", "Peptides A to Z"), ("/compare/", "Compare"),
                         ("/learn/", "Guides")]),
             ("Trust", [("/how-we-rate/", "How we rate"), ("/disclosure/", "How we make money"), ("/corrections/", "Corrections"),
                        ("/privacy/", "Privacy")]),
             ("Data", [("/sources/", "Sources"), ("/fda-warning-letters/feed.xml", "FDA warning letters feed"), ("/about/", "About and contact")])]


def foot_cols():
    out = []
    for head, items in FOOT_COLS:
        links = "".join(f'<li><a href="{u}">{t}</a></li>' for u, t in items
                        if built(u) or u.endswith("feed.xml") and LETTERS_ALL)
        if links:
            hid = f"foot-{head.lower()}-h"
            out.append(f'<nav class="foot-col" aria-labelledby="{hid}"><h2 class="foot-h" id="{hid}">{head}</h2><ul class="foot-links">{links}</ul></nav>')
    return "".join(out)


LLMS_SECTIONS = [("/sellers/", "Sellers and online clinics"), ("/peptides/", "Peptides"), ("/compare/", "Comparisons"),
                 ("/learn/", "Guides"), ("/fda-warning-letters/", "FDA warning letters")]


def llms_sections():
    """llms.txt (pages.md, Every page): the pages by section, each heading with its page count from this build."""
    goal_paths = {goal_href(g) for g in ALL_GOALS if g.get("page")}
    groups = {"Home and goals": [], **{name: [] for _, name in LLMS_SECTIONS}, "About the site": []}
    for p, _, t, d, *_ in PAGES:
        if p in NOINDEX or p in NOINDEX_FOLLOW or p in CANON:
            continue
        name = ("Home and goals" if p in goal_paths or p == "/" else
                next((n for pre, n in LLMS_SECTIONS if p.startswith(pre)), "About the site"))
        groups[name].append(f"- [{t}]({SITE}{p}): {d}\n")
    return "".join(f"\n## {name} ({plural(len(rows), 'page')})\n\n" + "".join(rows) for name, rows in groups.items() if rows)




def main():
    if DIST.exists():
        shutil.rmtree(DIST)
    (DIST / "assets" / "og").mkdir(parents=True)
    for f in (ROOT / "assets").iterdir():
        if f.is_file():
            shutil.copy(f, DIST / "assets" / f.name)
    (DIST / "assets" / "fonts").mkdir()
    for f in (ROOT / "assets" / "fonts").iterdir():
        shutil.copy(f, DIST / "assets" / "fonts" / f.name)
    if (ROOT / "assets" / "photos").exists():
        shutil.copytree(ROOT / "assets" / "photos", DIST / "assets" / "photos")
    if (ROOT / "assets" / "logos").exists():
        shutil.copytree(ROOT / "assets" / "logos", DIST / "assets" / "logos")
    for f in (ROOT / "assets" / "og").glob("*.png"):
        shutil.copy(f, DIST / "assets" / "og" / f.name)
    shutil.copytree(ROOT / "assets" / "body", DIST / "assets" / "body")
    (DIST / "assets" / "tokens.css").write_text(tokens_css(), encoding="utf-8")
    shutil.copy(ROOT / "design" / "bundle.css", DIST / "assets" / "bundle.css")
    for path, out, title, desc, body, schema, crumb in PAGES:
        if crumb:
            schema = schema + breadcrumb_schema(crumb)
        for c, t in CANON.items():
            if path not in (c, t):
                body = body.replace(f'href="{c}"', f'href="{t}"')
        target = DIST / out
        target.parent.mkdir(parents=True, exist_ok=True)
        # a page scheduled for a later day (guides.py, publish_on) is not built, so a link to it keeps only its words
        target.write_text(guides.unlink_held(page(path, title, desc, body, schema, crumb)), encoding="utf-8")
    (DIST / "404.html").write_text(page("/404", "Page not found | Peptide Chooser",
                                        "This page does not exist on Peptide Chooser. Go to the home page or compare peptide options by goal; the link may be old or mistyped.", NOT_FOUND), encoding="utf-8")
    # Redirects (owner task w2, 3 Nov 2026; empty until the owner approves a URL change, rule 8): data/redirects.json maps
    # an old path to its new one; GitHub Pages has no server redirects, so each old path gets a page with a meta refresh,
    # the canonical of the new page and noindex. Never a path the build already has. A redirect to a page this data does
    # not build (/sellers/ in the repo data, which holds no sellers) is left out, never pointed at a missing page.
    # every seller move (site.seller_redirects, task 4C) gets the same fallback page at its old address, so a host without
    # server redirects, and tools/tier1_guard.py, see the move (queue block 29, 9 Nov 2026)
    moves = list(REDIRECTS.items()) + [(f"/sellers/{o}/", f"/sellers/{n}/") for o, n in sorted(SELLER_MOVES.items())
                                       if f"/sellers/{o}/" not in REDIRECTS]
    # closed sellers with a successor (block 46): every live page of theirs, read from the live sitemap
    SUCCESSOR_MOVES.update(successor_moves(_live_paths(), lambda p: built(p) or (DIST / p.strip("/") / "index.html").exists()))
    moves += [(o, n) for o, n in sorted(SUCCESSOR_MOVES.items()) if o not in REDIRECTS and o not in dict(moves)]
    # a live clinic comparison this build no longer makes (owner, 20 Nov 2026): a 301 to the closest page, never a 404
    _built = lambda p: built(p) or (DIST / p.strip("/") / "index.html").exists()  # noqa: E731
    GONE_CMP_MOVES.update(gone_compare_moves(
        LIVE_PATHS, _built, {cmp_url_name(s): s for s in CLINIC_PROFILES},
        {x for p, _, k, _, a, b in CMP_PAGES if k == "clinic" for x in (cmp_url_name(a), cmp_url_name(b))}))
    moves += [(o, n) for o, n in sorted(GONE_CMP_MOVES.items()) if o not in REDIRECTS and o not in dict(moves)]
    for old_path, new_path in moves:
        assert not built(old_path), f"redirect from {old_path}, which is still a page"
        if not built(new_path) and not (DIST / new_path.strip("/") / "index.html").exists():
            print(f"redirect {old_path} left out: {new_path} is not built with this data")
            continue
        target = DIST / old_path.strip("/") / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Moved</title>'
                          f'<meta name="robots" content="noindex"><link rel="canonical" href="{SITE}{new_path}">'
                          f'<meta http-equiv="refresh" content="0; url={new_path}"></head>'
                          f'<body><p>This page moved: <a href="{new_path}">{SITE}{new_path}</a></p></body></html>\n', encoding="utf-8")
    if LETTERS_ALL:
        (DIST / "fda-warning-letters" / "feed.xml").write_text(letters_feed(), encoding="utf-8")
    # Web app manifest (design book, README, Logo): the name and the icons drawn from the mark by tools/og.py.
    (DIST / "site.webmanifest").write_text(json.dumps({
        "name": "Peptide Chooser", "short_name": "Peptide Chooser", "start_url": "/", "display": "browser",
        "background_color": COLOR["white"], "theme_color": COLOR["white"],
        "icons": [{"src": "/assets/apple-touch-icon.png", "sizes": "180x180", "type": "image/png"},
                  {"src": "/assets/icon-512.png", "sizes": "512x512", "type": "image/png"}]}, indent=2) + "\n")
    paid.write_out_pages(DIST, {slug: seller_base(r["seller_name"]) for slug, r in PROFILES.items()}, deep=DEEP)
    (DIST / "CNAME").write_text("peptidechooser.com\n")
    (DIST / ".nojekyll").write_text("")
    # Cloudflare Pages, the new host (owner queue block 5, step 4A); GitHub Pages serves both as plain files and ignores them.
    # _redirects (task 4C, site map rules, section 8): every move in data/redirects.json and every seller move is a server
    # 301; the meta-refresh pages above stay as the fallback. The project's own *.pages.dev address never competes with
    # peptidechooser.com in Google.
    _301 = {o: n for o, n in REDIRECTS.items() if built(n) or (DIST / n.strip("/") / "index.html").exists()}
    _301 |= {f"/sellers/{o}/": f"/sellers/{n}/" for o, n in SELLER_MOVES.items()}
    _301 |= {o: n for o, n in SUCCESSOR_MOVES.items() if o not in _301}
    _301 |= {o: n for o, n in GONE_CMP_MOVES.items() if o not in _301}
    # an old paid link of a closed seller still pays: /out/<old>/ -> /out/<successor>/ when only the successor has one
    _301 |= {f"/out/{o}/": f"/out/{n}/" for o, n in SUCCESSORS.items()
             if (DIST / "out" / n / "index.html").exists() and not (DIST / "out" / o / "index.html").exists()}
    (DIST / "_redirects").write_text("# Server redirects on Cloudflare Pages (301), task 4C (site map rules, section 8).\n"
                                     + "".join(f"{o} {n} 301\n" for o, n in sorted(_301.items())))
    (DIST / "_headers").write_text("# Cloudflare Pages only: keep the project's pages.dev address out of Google.\n"
                                   "https://:project.pages.dev/*\n  X-Robots-Tag: noindex\n"
                                   "# data files the pages read: fetched by Google, never indexed (task X1)\n"
                                   + "".join(f"{p}\n  X-Robots-Tag: noindex\n" for p in ("/*.json", "/windows/*")))
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nDisallow: /out/\nSitemap: {SITE}/sitemap.xml\n")
    (DIST / "llms.txt").write_text(
        "# Peptide Chooser\n\n> An independent US comparison site: peptide products next to FDA-approved alternatives, "
        "with evidence, FDA status and price per month for each goal.\n\n"
        + llms_sections())
    # the search index (pages.md, Every page, Header, Search): one entry per page, substance and seller
    if COMPARE_DATA:
        (DIST / "compare" / "data.json").write_text(COMPARE_DATA, encoding="utf-8")
    (DIST / "windows").mkdir(exist_ok=True)
    for k, html in GOAL_PANELS.items():
        (DIST / "windows" / f"goal-{k}.json").write_text(json.dumps({"html": guides.unlink_held(html)}), encoding="utf-8")
    (DIST / "assets" / "nav.js").write_text(NAV_SCRIPT + STATE_SCRIPT + EVENTS_SCRIPT + OPT_SCRIPT, encoding="utf-8")
    (DIST / "assets" / "motion.js").write_text(MOTION_CODE, encoding="utf-8")
    if home.JS:
        # Home carries the header search in its cached file too (queue block 21: the wave B goals took Home past 60 KB)
        search = SEARCH_JS.strip()[len("<script>"):-len("</script>")]
        (DIST / "assets" / "home.js").write_text(search + "\n" + home.JS, encoding="utf-8")
    if home.ROWS:
        (DIST / home.WHERE_JSON).write_text(home.ROWS, encoding="utf-8")
    (DIST / "windows").mkdir(exist_ok=True)
    for key, html in SELLER_WINDOWS.items():
        (DIST / "windows" / f"{key}.json").write_text(json.dumps({"html": guides.unlink_held(html)}), encoding="utf-8")
    for g in ALL_GOALS + SUBPAGES:
        for p in g["peptides"]:
            if option_plans(g, p):
                (DIST / "windows" / f"{clinic_key(g, p)}.json").write_text(json.dumps({"html": guides.unlink_held(clinic_window(g, p))}), encoding="utf-8")
    (DIST / "search-index.json").write_text(json.dumps(search_index(), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    write_sitemaps()
    us_dates_dist()
    # every profile the site holds, so a seller that leaves the data later keeps its page (GONE, owner task 25)
    (DIST / "seller-archive.json").write_text(json.dumps({"sellers": {k: {kk: vv for kk, vv in v.items() if kk not in ("gone", "paid_url")}
                                                                      | {"archived_on": v.get("archived_on") or DATA_CHECKED[:10]}
                                                                      for k, v in sorted(PROFILES.items())}},
                                                         ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    (DIST / "pages.json").write_text(json.dumps([{"path": p[0], "title": p[2]} for p in PAGES] + [{"path": "/404", "title": "Page not found | Peptide Chooser"}]))
    asset_versions()
    print("built", len(PAGES) + 1, "pages")
    if PEPTIDE_SLUGS:
        print(f"peptide pages: {len(PEPTIDE_SLUGS) - len(PEP_THIN)} indexed, {len(PEP_THIN)} noindex (fewer than {PEP_MIN_SIGNALS} of the six)")
        for x in PEP_THIN:
            print(f"  noindex /peptides/{x}/: has {', '.join(k for k, v in pep_signals(x).items() if v) or 'only its status'}")
    if PROFILES:  # the Legal pages check per state on the seller pages (owner task 3 Nov 2026), for the report
        n = {k: 0 for k in LEGAL_STATES}
        for r in PROFILES.values():
            n[legal_state(r)[0]] += 1
        out = [r.get("legal_check_outcome") for r in PROFILES.values() if legal_state(r)[0] == "Could not check"]
        print("legal pages: " + ", ".join(f"{k} {v}" for k, v in n.items())
              + (f" (blocked {out.count('blocked')}, failed {out.count('failed')})" if out else ""))


def asset_versions():
    """Cache busting (owner queue block 12, 18 Nov 2026): every /assets/*.css and *.js link in the built pages gets
    ?v=<first 8 of the file's sha256>, so a changed file has a new URL while the 4-hour cache stays (_headers). Runs last,
    on the files as written."""
    ver = {f.name: hashlib.sha256(f.read_bytes()).hexdigest()[:8]
           for f in (DIST / "assets").iterdir() if f.is_file() and f.suffix in (".css", ".js")}
    link = re.compile(r'((?:href|src)="/assets/)([a-z0-9-]+\.(?:css|js))(")')
    for f in DIST.rglob("*.html"):
        t = f.read_text(encoding="utf-8")
        n = link.sub(lambda m: f"{m[1]}{m[2]}?v={ver[m[2]]}{m[3]}" if m[2] in ver else m[0], t)
        if n != t:
            f.write_text(n, encoding="utf-8")


# The Learn section (pages.md, Learn and Guide): /learn/ and the guides, from guides.py, which reads this module's helpers.
# A guide whose path is in data/redirects.json is not built; its path becomes a redirect page in main() (owner answers
# 1 a and 5 a, ODOBRENO PRAVILA - Karlo - 3. 11. 2026)
REDIRECTS = json.loads((ROOT / "data" / "redirects.json").read_text()) if (ROOT / "data" / "redirects.json").exists() else {}
guides.GUIDES[:] = [g for g in guides.GUIDES if f"/learn/{g['slug']}/" not in REDIRECTS]
PAGES += guides.pages(sys.modules[__name__])
# Home's sections under the hero (pages.md, Home), from home.py, once every helper above exists.
PAGES = [home.finish(sys.modules[__name__], p) if p[0] == "/" else p for p in PAGES]


def what_next(g):
    """"What to do next" on a goal page (pages.md, Category; owner UX audit B12, 3 Nov 2026), before the sources: three
    links from data, each left out when its target is missing: the goal's guide (`guide`), the compare pair with the most
    plans and shops among the goal's substances, and /sellers/ filtered to the goal's substance with the most sellers."""
    subs = {x for p in g["peptides"] for x in subs_of(p)}
    links = []
    if g.get("parent"):  # a subpage: its goal first, then the goal's other subpages (group.md, Goal subpage; rule 4.3)
        par = next(x for x in ALL_GOALS if x["slug"] == g["parent"])
        links.append(f'<li><a href="/{par["slug"]}/">Every {escape(par["label"].lower())} option, compared</a></li>')
        links += [f'<li><a href="{x["path"]}">{escape(x["link"])}</a></li>' for x in SUBPAGES
                  if x.get("parent") == g["parent"] and x is not g][:4]
    # the twin goal page of an overlap, with its own search words (site map rules 6; block 14: /energy/ and /longevity/),
    # only when that page is in this build
    tw = g.get("pair") or {}
    if tw.get("slug") and built(f'/{tw["slug"]}/'):
        links.append(f'<li><a href="/{tw["slug"]}/">{escape(tw["text"])}</a></li>')
    gd = next((x for x in guides.GUIDES if x["slug"] == g.get("guide")), None)
    if gd:
        links.append(f'<li><a href="/learn/{gd["slug"]}/">Read the guide: {gd["title"]}</a></li>')
    pairs = [c for c in CMP_PAGES if c[2] == "sub" and (c[4] in subs or c[5] in subs) and built(c[0])]
    if pairs:
        c = max(pairs, key=lambda c: (c[3], c[1]))
        links.append(f'<li><a href="{c[0]}">Compare side by side: {escape(c[1])}</a></li>')
    if built("/sellers/"):
        count = {s: sum(s in shop_subs(r) for r in SHOPS.values()) + sum(s in clinic_subs(r) for r in CLINIC_PROFILES.values()) for s in subs}
        best = max((s for s in count if count[s]), key=lambda s: (count[s], s), default=None)
        if best:
            name = escape(re.sub(r" *\(.*\)$", "", sub_label(best)))
            links.append(f'<li><a href="/sellers/#substance={best}">Every seller of {name}, with its checks</a></li>')
    # beside it from 900px, the goals strip (pages.md, Category): one section, two columns, so the page stays short
    strip = re.search(r'<div class="wrap">(.*?)</div>\s*</section>', goals_strip("Compare other goals", g["slug"]), re.S)
    # Goal page v2 (goal.md): the links as cards with the part before ":" as a kicker; the goals as pills with their photo
    links = [re.sub(r'(<a href="[^"]+">)(Read the guide|Compare side by side): ', r'\1<span class="nx-k">\2<span class="vh">:</span></span> ', x, count=1) for x in links]
    nxt = f'<div><h2 class="h-sources">What to do next</h2><ul class="next-list next-cards">{"".join(links)}</ul></div>' if links else ""
    pills = re.sub(r'<a class="btn btn-line btn-sm" href="/([a-z0-9-]+)/">',
                   lambda m: f'<a class="goal-pill" href="/{m[1]}/"><span class="gp-pic">{parts.goal_photo(m[1], 28, small=True)}</span>', strip.group(1)) if strip else ""
    other = f'<div id="other-goals">{pills}</div>' if strip else ""
    return f'<section class="section goal-sec goal-next" id="next"><div class="wrap goal-two">{nxt}{other}</div></section>' if nxt or other else ""


_GOALS_BY_SLUG = {g["slug"]: g for g in ALL_GOALS + SUBPAGES}
PAGES = [p[:4] + (re.sub(r"<!--next:([a-z0-9-]+)-->", lambda m: what_next(_GOALS_BY_SLUG[m.group(1)]), p[4]),) + p[5:]
         if "<!--next:" in p[4] else p for p in PAGES]


# /sources/ (pages.md, Sources; owner task 3 Nov 2026): every source the site cites, read from the numbered source lists of
# the pages this build has, plus the database's own sources (FDA status rows, warning letters, state registries, the pages
# the crawler reads). Nothing is typed: a name, link and date come from the list item or the data, and a group with no
# entries is left out.
def cited_sources():
    """{url: [text, has_link, [(path, title), ...]]} from every page's source lists, in first-cited order."""
    out = {}
    for path, _, title, _, body, *_ in PAGES:
        if path in {f"/peptides/{x}/" for x in PEP_WAITING}:
            continue  # a waiting page is listed nowhere, /sources/ included (queue block 27)
        for ol in re.findall(r'<ol class="[^"]*\bsources\b[^"]*"[^>]*>(.*?)</ol>', body, re.S):
            for li in re.findall(r"<li[^>]*>(.*?)</li>", ol, re.S):
                m = re.match(r'(.*?):\s*(?:<a href="(https?://[^"]+)"[^>]*>[^<]*</a>|(https?://\S+))\s*$', li.strip(), re.S)
                if not m:
                    continue
                url = unescape(m.group(2) or m.group(3))
                e = out.setdefault(url, [m.group(1).strip(), bool(m.group(2)), []])
                # a list the database reads for many substances is cited on each peptide page as "FDA, status of X";
                # the page's own title, where another page cites one, names it better
                if e[0].startswith("FDA, status of ") and not m.group(1).startswith("FDA, status of "):
                    e[0] = m.group(1).strip()
                name = "Home" if path == "/" else title.replace(" | Peptide Chooser", "")
                if (path, name) not in e[2]:
                    e[2].append((path, name))
    return out


def host(url):
    return re.sub(r"^www\.", "", urlparse(url).netloc)


def used_on(pages, most=3):
    links = ", ".join(f'<a href="{p}">{escape(t)}</a>' for p, t in pages[:most])
    return f"Cited on {links}" + (f" and {plural(len(pages) - most, 'more page')}" if len(pages) > most else "") + "."


def source_id(url):
    """The /sources/ entry id of a source url: "src-u" and 8 hex characters of its sha1, so /sources/#<id> opens that entry."""
    return "src-u" + hashlib.sha1(url.encode("utf-8")).hexdigest()[:8]


def src_li(name, url, link, take, checked="", ids=()):
    """One /sources/ entry. `ids`: the ids Home's footnotes link (src-1, src-price-hair, src-plan-...), so a footnote on Home
    lands on its line here (owner answer Q3 a, 3 Nov 2026); the first is the item's id, the rest empty anchors in it."""
    head = (f'<a href="{url}" rel="nofollow">{name}</a>' if link and url.startswith("http") else
            f'<a href="{url}">{name}</a>' if link else f"{name}: {url}" if url else name)
    when = f'<span class="src-date">Checked {nice_date(checked)}</span>' if checked else ""
    # every entry has its own address (queue block 55, point 5; out-29 Fix S2): the id of its url, stable while the url is
    ids = list(dict.fromkeys(list(ids) + ([source_id(url)] if url else [])))
    anchors = "".join(f'<span id="{i}"></span>' for i in ids[1:])
    id_attr = f' id="{ids[0]}"' if ids else ""
    return f'<li{id_attr}>{anchors}<span class="src-name">{head}</span><span class="src-take">{take}</span>{when}</li>'


def sources_body():
    cited = cited_sources()
    # Home's source ids by url (SOURCES_HOME: the numbered list Home's option rows link), placed on the entry for that url
    home_ids = {}
    for sid, url in re.findall(r'<li id="(src-[^"]+)">.*?<a href="([^"]+)"', SOURCES_HOME):
        home_ids.setdefault(unescape(url), []).append(sid)
    plan_ids = [sid for sid in re.findall(r'<li id="(src-plan-[^"]+)">', SOURCES_HOME)]
    seller_hosts = {host("https://" + r["domain"]) for r in PROFILES.values() if r.get("domain")}
    seller_hosts |= {host(r["pricing_url"]) for r in PLANS if r.get("pricing_url")}
    db_urls = {r["source_url"] for r in LEGAL_DB or [] if r.get("source_id") != "hand_hhs_policy"}
    fda, medline, pubmed, prices = [], [], {}, []
    for url, (text, link, pages) in cited.items():
        h = host(url)
        if url in db_urls:
            continue  # listed once below, with every substance the database reads from it
        if h.endswith("fda.gov") or h in ("dailymed.nlm.nih.gov", "www.hhs.gov", "www.federalregister.gov"):
            fda.append(src_li(text, url, link, used_on(pages), ids=home_ids.get(url, ())))
        elif h == "medlineplus.gov":
            medline.append(src_li(text, url, link, used_on(pages), ids=home_ids.get(url, ())))
        elif h == "pubmed.ncbi.nlm.nih.gov":
            for p in [p for p in pages if p[0].startswith("/learn/")] or pages:  # by guide; a study no guide cites, by its page
                pubmed.setdefault(p, []).append(src_li(text, url, link, ""))
        elif h not in seller_hosts:
            prices.append(src_li(text, url, link, used_on(pages), ids=home_ids.get(url, ())))
    # the database's FDA sources: one entry per source list (the status rows link one page, or one openFDA query per substance)
    by_src = {}
    for r in LEGAL_DB or []:
        if r.get("source_id") == "hand_hhs_policy":  # the HHS rows come from legal.hhs_policy, whose sources are listed above
            continue
        by_src.setdefault(r["source_id"], []).append(r)
    for rows in by_src.values():
        urls = sorted({r["source_url"] for r in rows})
        url = urls[0] if len(urls) == 1 else urls[0].split("?")[0]
        name = cited[url][0] if url in cited and not cited[url][0].startswith("FDA, status of ") else host(url) + urlparse(url).path
        subs = sorted({r["canonical_name"] for r in rows})
        pages = [pg for u in urls if u in cited for pg in cited[u][2]]
        fda.append(src_li(name, url, True, ids=[i for u in urls for i in home_ids.get(u, ())], take=f"FDA status of {plural(len(subs), 'substance')} in our database: {', '.join(subs[:6])}"
                          + (f" and {len(subs) - 6} more" if len(subs) > 6 else "") + f", first seen {nice_date(min(r['first_seen_by_us'] for r in rows))}."
                          + (" " + used_on(list(dict.fromkeys(pages))) if pages else "")))
    if LETTERS_ALL:
        urls = [r["letter_url"] for r in LETTERS_ALL if r.get("letter_url")]
        index = os.path.commonprefix(urls).rsplit("/", 1)[0] + "/" if len(urls) > 1 else ""
        dates = sorted(r["letter_date"] for r in LETTERS_ALL if r.get("letter_date"))
        if index.count("/") > 3 and dates:
            fda.append(src_li("FDA warning letters", index, True,
                              f'{plural(len(LETTERS_ALL), "letter")} to peptide sellers, compounders and online clinics, '
                              f'{nice_date(dates[0])} to {nice_date(dates[-1])}, each read and listed on '
                              f'<a href="/fda-warning-letters/">our letters page</a>.'))
    # state registries: the seller checks that found the company in a state's own file
    regs = {}
    for r in PROFILES.values():
        if r.get("entity_evidence") == "registry" and r.get("entity_source_url"):
            regs.setdefault((r.get("entity_state") or "", r["entity_source_url"]), []).append(r)
    registries = [src_li(f"{st} state company registry" if st else "State company registry", url, url.startswith("http"),
                         f'Found in a state registry for {plural(len(rows), "seller")}: '
                         + ", ".join(f'<a href="/sellers/{r["seller_slug"]}/">{escape(seller_name(r))}</a>' for r in rows) + ".",
                         max((r.get("registry_checked_on") or "" for r in rows), default=""))
                  for (st, url), rows in sorted(regs.items())]
    # our own database: what the crawler reads, with the newest date each part was seen
    own = []
    if PRODUCTS:
        shops = {r["seller_slug"] for r in PRODUCTS}
        own.append(src_li("Shop product pages", "/sellers/", True, f"Price, amount and lab report of {plural(len(PRODUCTS), 'product')} "
                          f"at {plural(len(shops), 'shop')}.", max((r.get("last_seen") or "" for r in PRODUCTS), default="")))
    if PLANS:
        clinics = {r["seller_slug"] for r in PLANS}
        own.append(src_li("Online clinic plan pages", "/sellers/#clinics" if built("/sellers/") else "", built("/sellers/"),
                          f"Monthly price and fees of {plural(site_count('plans'), 'plan')} at {plural(site_count('clinics'), 'clinic')}.",
                          max((r.get("last_seen") or "" for r in PLANS), default=""),
                          ids=plan_ids + [i for u, ids in home_ids.items() if host(u) in seller_hosts for i in ids]))
    if PROFILES:
        own.append(src_li("Seller checks", "/how-we-rate/", True, f"The checks on {plural(site_count('sellers'), 'seller')}.",
                          max((r.get("score_checked_on") or "" for r in PROFILES.values()), default="")))
    if DATA.get("pulled_at") and own:
        own.append(src_li("Peptide Chooser database", "", False, "The copy this build of the site was made from.", DATA["pulled_at"][:10]))
    groups = [("src-fda", "FDA and HHS" if HHS else "FDA", fda), ("src-medlineplus", "MedlinePlus", medline)]
    sec = []
    for gid, head, items in groups + [("src-prices", "Price pages", prices), ("src-registries", "State registries", registries),
                                      ("src-database", "Our own database", own)]:
        if gid == "src-prices" and pubmed:
            sec.append('<section class="src-group" id="src-pubmed" aria-labelledby="src-pubmed-h"><h2 id="src-pubmed-h">PubMed studies</h2>'
                       + "".join(f'<h3><a href="{p}">{escape(t)}</a></h3><ul class="src-list">{"".join(items)}</ul>' for (p, t), items in pubmed.items())
                       + "</section>")
        if items:
            sec.append(f'<section class="src-group" id="{gid}" aria-labelledby="{gid}-h"><h2 id="{gid}-h">{head}</h2>'
                       f'<ul class="src-list">{"".join(items)}</ul></section>')
    jumps = [(f"#{m.group(1)}", m.group(2)) for m in re.finditer(r'<section class="src-group" id="([^"]+)"[^>]*><h2 id="[^"]+">([^<]+)</h2>', "".join(sec))]
    return f"""
<section class="page sources-page"><div class="wrap prose">
<h1>Sources</h1>
<p class="lede">Where every number on this site comes from: each source, what we take from it and when we last checked it.</p>
{jump_row(jumps)}
{"".join(sec)}
</div></section>
"""


PAGES.append(("/sources/", "sources/index.html", "Sources: where every number comes from | Peptide Chooser",
              "Every source behind the numbers on Peptide Chooser: FDA pages and openFDA, MedlinePlus, PubMed studies, state registries and our own database.",
              sources_body(), "", [("/sources/", "Sources")]))


if __name__ == "__main__":
    main()
