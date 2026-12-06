  /* ---------- 3. Where to buy: a row per product at a seller, filters on the left like /sellers/ (26 Nov 2026) ---------- */
  var STATES = "AL Alabama,AK Alaska,AZ Arizona,AR Arkansas,CA California,CO Colorado,CT Connecticut,DE Delaware,DC District of Columbia,FL Florida,GA Georgia,HI Hawaii,ID Idaho,IL Illinois,IN Indiana,IA Iowa,KS Kansas,KY Kentucky,LA Louisiana,ME Maine,MD Maryland,MA Massachusetts,MI Michigan,MN Minnesota,MS Mississippi,MO Missouri,MT Montana,NE Nebraska,NV Nevada,NH New Hampshire,NJ New Jersey,NM New Mexico,NY New York,NC North Carolina,ND North Dakota,OH Ohio,OK Oklahoma,OR Oregon,PA Pennsylvania,RI Rhode Island,SC South Carolina,SD South Dakota,TN Tennessee,TX Texas,UT Utah,VT Vermont,VA Virginia,WA Washington,WV West Virginia,WI Wisconsin,WY Wyoming".split(",");
  var esc = function (v) { return String(v == null ? "" : v).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); };
  function money(n, unit) { return "$" + (n >= 100 ? Math.round(n) : (Math.round(n * 100) / 100)).toLocaleString("en-US") + "<small>/" + unit + "</small>"; }
  var FORM_DEF = { semaglutide: "shots", tirzepatide: "shots", liraglutide: "shots", sermorelin: "shots", bremelanotide: "shots", sildenafil: "pills", tadalafil: "pills" };
  var POWDER = /^(palmitoyl|acetyl|ghk)/;
  function formOf(r, sub) {
    var d = ((r.d || "") + " " + r.it).toLowerCase();
    if (/\bodt\b|drops|sublingual|\bgum\b|chew|troche|lozenge/.test(d)) return "mouth";
    if (/tablet|capsule|oral|pill/.test(d)) return "pills";
    if (/powder|\braw\b/.test(d)) return "powder";
    if (/inject|vial|\bpen\b|syringe/.test(d)) return "shots";
    if (/topical|cream|serum|solution|spray|foam|liquid|nasal|\bgel\b|tretinoin|fluocinolone|\d%/.test(d)) return "creams";
    if (/^other/.test((r.d || "").toLowerCase()) || /membership|program/.test(d)) return "plan";
    if (r.k !== "clinic") return POWDER.test(sub || "") ? "powder" : "shots";
    return FORM_DEF[sub] || "ask";
  }
  var FORMS = [["pills", "Pill"], ["shots", "Injection"], ["creams", "Cream or spray"], ["mouth", "Dissolves in the mouth"], ["powder", "Powder"], ["plan", "Depends on the plan"], ["ask", "Ask the clinic"]];
  var TYPES = [["fda-approved", "FDA approved", "chip-ok"], ["pharmacy-made", "Pharmacy-made", "chip-warn"], ["off-label", "Approved for another use", "chip-info"], ["plan", "Doctor plan", "chip-info"], ["not-stated", "Ask the clinic", "chip-neutral"], ["cosmetic", "Cosmetic", "chip-info"], ["research-use", "Research use only", "chip-neutral"]];
  var TIPS = {
    "FDA approved": "The FDA reviewed this drug and approved it as safe and effective for a use. Made in FDA-inspected factories.",
    "Pharmacy-made": "Made by a licensed pharmacy on prescription (compounded). Not FDA approved: the FDA does not check these for safety, effect or quality before sale.",
    "Ask the clinic": "The clinic's page doesn't say if this is the FDA-approved drug or a pharmacy-made version. Ask before you buy.",
    "Approved for another use": "The FDA approved this drug for a different condition. Doctors may still prescribe it for this goal (called off-label use).",
    "Doctor plan": "The price covers a doctor program with medicine. The clinic decides if the medicine is the brand drug or pharmacy-made.",
    "Cosmetic": "Sold as a skin-care product. Cosmetics need no FDA approval and may not claim to treat a condition.",
    "Research use only": "Sold for lab research, not for people. Not approved for any use, and not checked by the FDA.",
    "FDA letter": "The FDA sent this seller a warning letter. Open the seller to read it.",
    "Prescription": "Needs a prescription. An online doctor reviews your answers first.",
    "Prescription pill": "Needs a prescription. An online doctor reviews your answers first.",
    "Copper peptide": "A cosmetic peptide. Studied in small lab and skin studies only; no FDA approval.",
    "Applied to the scalp": "Minoxidil on the scalp is the FDA-approved drug for women's pattern hair loss.",
    "No approved option": "Nothing we track is FDA approved for this goal.",
    "Needs a diagnosis": "Approved only after a doctor diagnoses a deficiency with tests.",
    "Banned in tested sport": "On the WADA prohibited list, in and out of competition."
  };
  function chipTip(cls, label) { var tip = TIPS[label]; return '<span class="chip ' + cls + (tip ? ' pv-tip" tabindex="0" data-tip="' + esc(tip) + '"' : '"') + ">" + esc(label) + "</span>"; }
  var TYPE_FIX = {
    "rxspan-md|Minoxidil Tablet": "off-label", "rxspan-md|GHK-Cu": "pharmacy-made", "gala-health|Sermorelin Injection": "pharmacy-made", "mydrhank|Sermorelin": "pharmacy-made", "rxspan-md|Sermorelin ODT": "pharmacy-made",
    "hone-health|Testosterone Cream": "pharmacy-made", "hone-health|Testosterone Troches": "pharmacy-made", "maximus|Testosterone Cream": "pharmacy-made", "rxspan-md|PT-141 (Injection)": "pharmacy-made",
    "eden|NAD+ Injections 500mg": "pharmacy-made", "eden|NAD+ Nasal Spray": "pharmacy-made", "gala-health|NAD+ Injection": "pharmacy-made", "mydrhank|NAD+ Injection": "pharmacy-made", "rxspan-md|NAD+ Flex Dose Tablet": "pharmacy-made", "rxspan-md|NAD+ Injection": "pharmacy-made",
    "goodlife-health|Cardiometabolic Optimization Membership": "plan", "ivim-health|Membership and Medication": "plan", "oak-weight-loss|GLP-1 Treatments": "plan", "dudemeds|Injectable + Oral TRT Combo": "plan"
  };
  function typeOf(r) { var f = TYPE_FIX[r.sl + "|" + r.it]; if (f) return f; return r.rg === "fda_approved" ? "fda-approved" : r.rg === "compounded" ? "pharmacy-made" : r.rg === "cosmetic" || r.rg === "supplement" ? "cosmetic" : r.rg === "research_use_only" ? "research-use" : r.rg === "membership_or_bundle" ? "plan" : "not-stated"; }
  var PRICES = [["", "Any"], ["under-50", "Under $50"], ["50-100", "$50 to $100"], ["100-250", "$100 to $250"], ["over-250", "Over $250"]];
  var SCORES = [["", "Any"], ["2", "No red flags or better"], ["3", "Verified only"]];
  var SORTS = [["", "Recommended first"], ["price", "Price: low to high"], ["price-desc", "Price: high to low"], ["score", "Is the seller legit?"], ["product", "Product A to Z"], ["seller", "Seller A to Z"]];
  /* goal pages show every row at once; the home table pages by 25 */
  var LIM0 = window.PV_GOAL ? 1e9 : 25;
  var T = { fopen: {}, gopen: {}, shops: false, data: null, rows: [], tab: "clinics", goal: "", q: "", states: [], stQ: "", stOpen: false, prod: [], type: [], form: [], price: "", score: "", sort: "", lim: LIM0, picks: {}, picksGoal: "", showAllProd: false, openSide: false };

  (function tipsInit() {
    var box = null, cur = null, at = 0, y0 = 0, lastTouch = 0, byMouse = false;
    document.addEventListener("touchstart", function () { lastTouch = Date.now(); }, { passive: true, capture: true });
    function show(el) {
      if (!box) { box = document.createElement("div"); box.className = "pv-tipbox"; box.setAttribute("role", "tooltip"); box.id = "pv-tipbox"; document.body.appendChild(box); }
      cur = el; byMouse = false; at = Date.now(); y0 = scrollY; box.textContent = el.getAttribute("data-tip"); box.hidden = false; el.setAttribute("aria-describedby", "pv-tipbox");
      var r = el.getBoundingClientRect(); box.style.maxWidth = Math.min(280, innerWidth - 24) + "px";
      var w = box.offsetWidth, h = box.offsetHeight, left = Math.max(12, Math.min(innerWidth - w - 12, r.left + r.width / 2 - w / 2)), top = r.top - h - 10;
      var below = top < 8; box.classList.toggle("below", below); if (below) top = Math.min(r.bottom + 10, innerHeight - h - 8);
      box.style.left = left + "px"; box.style.top = top + "px"; box.style.setProperty("--ax", Math.round(r.left + r.width / 2 - left) + "px");
    }
    function hide() { if (box) box.hidden = true; if (cur) cur.removeAttribute("aria-describedby"); cur = null; }
    document.addEventListener("mouseover", function (e) { if (Date.now() - lastTouch < 1500) return; var el = e.target.closest && e.target.closest("[data-tip]"); if (el) { if (el !== cur) { show(el); byMouse = true; } } else if (cur && byMouse) hide(); });
    document.addEventListener("focusin", function (e) { var el = e.target.closest && e.target.closest("[data-tip]"); if (el) show(el); });
    document.addEventListener("focusout", function (e) { if (e.target.closest && e.target.closest("[data-tip]")) hide(); });
    document.addEventListener("click", function (e) { var el = e.target.closest && e.target.closest("[data-tip]"); if (el && el.hasAttribute("data-tiplink")) { hide(); return; } if (el) { if (el.closest("a")) e.preventDefault(); if (cur === el && box && !box.hidden && Date.now() - at > 450) hide(); else show(el); } else if (cur && !(e.target.closest && e.target.closest(".pv-tipbox"))) hide(); });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape") hide(); });
    window.addEventListener("scroll", function () { if (!cur) return; var r = cur.getBoundingClientRect(); if (r.bottom < 0 || r.top > innerHeight || !document.contains(cur)) hide(); else { var k = cur, m = byMouse; show(k); byMouse = m; } }, { passive: true });
  })();
  function buildRows(d) {
    var goalsOf = {}, out = [];
    var names = Object.keys(d.subs).map(function (k) { var n = d.subs[k].n.replace(/ \(.*\)$/, ""); return [k, n, new RegExp("\\b" + n.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + "\\b", "i")]; });
    d.goals.forEach(function (g) { g.s.forEach(function (s) { (goalsOf[s] = goalsOf[s] || []).push(g.g); }); });
    Object.keys(d.subs).forEach(function (k) {
      var s = d.subs[k];
      s.r.forEach(function (r) {
        var mo = r.k === "clinic";
        var pm = !mo && r.pd && r.pd.indexOf(" · ") > 0 ? parseFloat(r.pd.split(" · ")[1].replace(/[^0-9.]/g, "")) : null;
        var own = s.n.replace(/ \(.*\)$/, ""), also = names.filter(function (z) { return z[0] !== k && z[2].test(r.it); }).map(function (z) { return z[1]; });
        var pn = also.length ? [own].concat(also).sort().map(function (z, i) { return i ? z.charAt(0).toLowerCase() + z.slice(1) : z; }).join(" + ") : s.n;
        out.push({ r: r, sub: k, pn: pn, goals: goalsOf[k] || [], type: typeOf(r), form: formOf(r, k), mo: mo, price: mo ? r.p : pm, sc: tierOf(r), id: k + "|" + r.sl + "|" + r.it, key: r.sl + "|" + r.it });
      });
    });
    return out;
  }
  function initShops() {
    var old = $("#where"); if (!old) return;
    old.id = "where-old"; old.hidden = true;
    var sec = document.createElement("section"); sec.className = "section home-sec pv-where"; sec.id = "where";
    var GP = window.PV_GOAL ? (window.PV_GOAL_LABEL || window.PV_GOAL).toLowerCase() : "";
    /* on a goal page the table title is the page title (h1) and the table follows it straight away */
    sec.innerHTML = '<div class="wrap"><div class="sec-hd"><div>' + (GP ? '<h1 class="pt-h1">' + esc(window.PV_GOAL_H1 || "Best peptides for " + GP + " in 2026") + "</h1>" : "<h2>Where to buy best peptides in 2026</h2>" +
      '<p>Every product we price-checked, at every seller. Our picks for your goal come first.</p>') + "</div></div>" +
      '<div class="pt-top">' +
      '<div class="pt-search"><label class="pv-sr" for="pt-q">Search a product or seller</label>' + ICON_SEARCH + '<input class="input" id="pt-q" type="search" placeholder="Search a product or seller" autocomplete="off" role="combobox" aria-expanded="false" aria-controls="pt-sug" aria-autocomplete="list"><div class="pt-sug" id="pt-sug" role="listbox" hidden></div></div>' +
      '<div class="pt-sortw"><label class="pv-sr" for="pt-sort">Sort</label><select class="input" id="pt-sort">' + SORTS.map(function (o) { return '<option value="' + o[0] + '">' + o[1] + "</option>"; }).join("") + "</select></div></div>" +
      '<div class="pt-layout"><aside class="pt-side" aria-label="Filters"><button type="button" class="pt-sidebtn" aria-expanded="false">Filters</button><div class="pt-sidein"></div><p class="pt-cue" aria-hidden="true">More filters ↓</p></aside>' +
      '<div class="pt-main"><p class="pt-count pv-sr" aria-live="polite"></p><div class="pt-mpaid">' + paidLabel() + '</div><div class="pt-table" role="table" aria-label="Products and sellers"><p class="pv-load">Loading products…</p></div>' +
      '<div class="pt-foot"><button type="button" class="pv-morebtn pt-more" hidden></button></div>' +
      '<p class="pv-tnote">Prices checked by us. Lab research shops are not linked.</p>' +
      '<p class="pt-url">Preview only: on the live site this view lives at <code></code></p></div></div></div>';
    /* a substance page with the two-column first screen (pep-first, igf-1-lr3): the full table goes under the whole hero, full width, as on the goal pages; inside the half column it was squeezed to 238px */
    var half = old.closest(".pep-first"), hero = half && half.closest("section");
    if (hero) { half.classList.add("pep-one"); hero.parentNode.insertBefore(sec, hero.nextSibling); } else old.parentNode.insertBefore(sec, old);
    readUrl();
    loadData().then(function (d) { T.data = d; T.rows = buildRows(d); draw(); })
      .catch(function () { $(".pt-table").innerHTML = '<p class="pv-load">Could not load products.</p>'; });
    var q = $("#pt-q"), tmr;
    q.value = T.q;
    q.addEventListener("input", function () { clearTimeout(tmr); tmr = setTimeout(function () { T.q = q.value.trim(); T.lim = LIM0; draw(); sugShow(); }, 120); });
    q.addEventListener("focus", sugShow); q.addEventListener("keydown", sugKey);
    document.addEventListener("click", function (e) { if (!e.target.closest(".pt-search")) sugHide(); });
    $("#pt-sort").value = T.sort;
    $("#pt-sort").addEventListener("change", function () { T.sort = this.value; draw(); });
    $(".pt-more").addEventListener("click", function () { T.lim += 25; draw(); });
    $(".pt-side").addEventListener("scroll", sideCue, { passive: true }); window.addEventListener("resize", sideCue);
    $(".pt-sidebtn").addEventListener("click", function () { T.openSide = !T.openSide; this.setAttribute("aria-expanded", T.openSide); $(".pt-side").classList.toggle("open", T.openSide); });
    document.addEventListener("pc-goal", function (e) { if (e.detail && e.detail.goal) { T.goal = e.detail.goal; T.prod = []; T.autoProd = true; T.lim = LIM0; draw(); } });
    document.addEventListener("click", function (e) {
      var a = e.target.closest('a[href="#where"]'); if (!a) return;
      e.preventDefault();
      if (state && state.goal) { T.goal = state.goal; T.tab = "clinics"; T.q = ""; T.prod = []; T.autoProd = true; T.type = []; T.form = []; T.price = ""; T.score = ""; T.sort = ""; T.lim = LIM0; $("#pt-q").value = ""; $("#pt-sort").value = ""; draw(); }
      sec.scrollIntoView({ behavior: "smooth", block: "start" });
    });
  }
  /* address: the goal is the page (/{goal}/); every other filter is a query value (noindex, canonical to the goal page) */
  function readUrl() {
    var p = new URLSearchParams(location.search), list = function (k) { return (p.get(k) || "").split(",").filter(Boolean); };
    T.goal = p.get("goal") || window.PV_GOAL || T.goal || ""; T.q = p.get("q") || ""; T.states = list("state").map(function (z) { return z.toUpperCase(); }).filter(function (z) { return STATES.some(function (x) { return x.slice(0, 2) === z; }); }); T.prod = list("product"); T.type = list("type"); T.form = list("form");
    T.price = p.get("price") || ""; T.score = p.get("score") || ""; T.sort = p.get("sort") || ""; T.tab = "clinics"; T.shops = p.get("shops") === "1";
    T.autoProd = !!T.goal && !p.get("product"); if (p.get("goal") && T.goal !== p.get("goal")) T.goal = p.get("goal");
  }
  /* the home page at the site root: a chosen goal puts its goal page in the address (/hair/), as on the live site */
  var AT_ROOT = !window.PV_GOAL && /^\/(index\.html)?$/.test(location.pathname);
  /* only a goal the visitor picked moves the address; the goal shown by default on arrival keeps "/" */
  if (AT_ROOT) {
    if (new URLSearchParams(location.search).get("goal")) T.goalPicked = true;
    document.addEventListener("click", function (e) { if (e.isTrusted && e.target.closest && e.target.closest("[data-goal]:not(html)")) { T.goalPicked = true; setTimeout(function () { if (T.data) writeUrl(); }, 0); } }, true);
    document.addEventListener("keydown", function (e) { if (e.isTrusted && (e.key === "Enter" || e.key === " ") && e.target.closest && e.target.closest(".goal-item")) T.goalPicked = true; }, true);
  }
  function writeUrl() {
    var live = new URLSearchParams(), here = new URLSearchParams();
    /* X2 (owner, 5 Dec 2026): on the home page the default goal and its auto-picked products never go into the address;
       "/" stays until the visitor picks a goal or a filter */
    var quiet = AT_ROOT && !T.goalPicked;
    if (T.goal && T.goal !== window.PV_GOAL && !quiet) here.set("goal", T.goal);
    [["shops", T.shops ? "1" : ""], ["q", T.q], ["product", T.prod.join(",")], ["type", T.type.join(",")], ["form", T.form.join(",")], ["price", T.price], ["score", T.score], ["state", T.states.join(",").toLowerCase()], ["sort", T.sort]]
      .forEach(function (x) { if (x[1] && !((window.PV_GOAL || quiet) && x[0] === "product" && T.prod.join() === recSubs(T.goal).join())) { live.set(x[0], x[1]); here.set(x[0], x[1]); } });
    var ls = decodeURIComponent(live.toString()), hs = here.toString();
    $(".pt-url code").textContent = "peptidechooser.com" + livePath();
    try { history.replaceState(null, "", location.pathname + (hs ? "?" + hs : "") + location.hash); } catch (e) {}
  }
  /* address on the live site: /{goal}/, plus one sub-folder when exactly one simple filter is on
     (one state: /hair/connecticut/, one FDA status: /hair/fda-approved/, one form: /hair/pill/); anything more stays a query */
  function slugify(t) { return String(t).toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, ""); }
  function livePath() {
    var base = "/" + (T.goal ? T.goal + "/" : ""), q = new URLSearchParams(), sub = "";
    var one = [T.states.length === 1 ? ["state", slugify(stName(T.states[0]))] : null, T.type.length === 1 ? ["type", T.type[0]] : null, T.form.length === 1 ? ["form", T.form[0]] : null].filter(Boolean);
    var rest = (T.states.length > 1) || (T.type.length > 1) || (T.form.length > 1) || T.price || T.score || T.q || T.shops || T.sort || (T.prod.length && T.prod.join() !== recSubs(T.goal).join());
    if (T.goal && one.length === 1 && !rest) sub = one[0][1] + "/";
    else {
      if (T.states.length) q.set("state", T.states.join(",").toLowerCase()); if (T.type.length) q.set("type", T.type.join(",")); if (T.form.length) q.set("form", T.form.join(","));
      if (T.price) q.set("price", T.price); if (T.score) q.set("score", T.score); if (T.q) q.set("q", T.q); if (T.shops) q.set("shops", "1"); if (T.sort) q.set("sort", T.sort);
    }
    if (T.prod.length && T.prod.join() !== recSubs(T.goal).join()) q.set("product", T.prod.join(","));
    var qs = decodeURIComponent(q.toString());
    return base + sub + (qs ? "?" + qs : "");
  }
  function hit(x, skip) {
    var r = x.r;
    if (!x.mo && !T.shops) return false;
    if (T.states.length && T.states.some(function (z) { return r.x.indexOf(z) >= 0; })) return false;
    if (skip !== "goal" && skip !== "goalprod" && T.goal && x.goals.indexOf(T.goal) < 0) return false;
    if (x.mo && skip !== "prod" && skip !== "goal" && skip !== "goalprod" && T.prod.length && T.prod.indexOf(x.sub) < 0) return false;
    if (x.mo && skip !== "type" && T.type.length && T.type.indexOf(x.type) < 0) return false;
    if (skip !== "form" && T.form.length && T.form.indexOf(x.form) < 0) return false;
    if (skip !== "score" && T.score && x.sc < +T.score) return false;
    if (x.mo && skip !== "price" && T.price) { if (!x.price) return false; var p = x.price;
      if ((T.price === "under-50" && p >= 50) || (T.price === "50-100" && (p < 50 || p > 100)) || (T.price === "100-250" && (p <= 100 || p > 250)) || (T.price === "over-250" && p <= 250)) return false; }
    if (T.q && !fz(T.q, x.pn + " " + r.n + " " + r.it + " " + x.sub)) return false;
    return true;
  }
  /* smart search: every word must match the start of a word, a word with one typo (two in long words), or a word inside */
  function fzNorm(s) { return String(s || "").toLowerCase().replace(/[\u2010-\u2015-]/g, "").replace(/[^a-z0-9+ ]+/g, " ").replace(/\+/g, " plus").trim(); }
  function lev(a, b) { if (Math.abs(a.length - b.length) > 2) return 9; var d = []; for (var i = 0; i <= a.length; i++) { d[i] = [i]; } for (var j = 1; j <= b.length; j++) d[0][j] = j;
    for (i = 1; i <= a.length; i++) for (j = 1; j <= b.length; j++) d[i][j] = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1)); return d[a.length][b.length]; }
  function fzWord(w, words) {
    var tol = w.length >= 7 ? 2 : w.length >= 4 ? 1 : 0;
    return words.some(function (x) { return x.indexOf(w) === 0 || (w.length >= 3 && x.indexOf(w) > 0) || (tol && (lev(w, x) <= tol || lev(w, x.slice(0, w.length)) <= tol)); });
  }
  function fzCore(q, text) { var words = fzNorm(text).split(/\s+/), joined = fzNorm(text).replace(/\s+/g, ""); return fzNorm(q).split(/\s+/).filter(Boolean).every(function (w) { return fzWord(w, words) || joined.indexOf(w) >= 0; }); }
  /* brand names people type -> the generic name we list */
  var BRAND = { wegovy: "semaglutide", ozempic: "semaglutide", rybelsus: "semaglutide", zepbound: "tirzepatide", mounjaro: "tirzepatide", saxenda: "liraglutide", victoza: "liraglutide", foundayo: "orforglipron",
    propecia: "finasteride", proscar: "finasteride", rogaine: "minoxidil", vyleesi: "bremelanotide", pt141: "bremelanotide", viagra: "sildenafil", cialis: "tadalafil", addyi: "flibanserin",
    egrifta: "tesamorelin", alli: "orlistat", xenical: "orlistat", contrave: "naltrexone bupropion", genotropin: "somatropin", norditropin: "somatropin", pregnyl: "chorionic gonadotropin", novarel: "chorionic gonadotropin" };
  function fzAlias(q) { return fzNorm(q).split(/\s+/).map(function (w) { if (BRAND[w]) return BRAND[w]; if (w.length >= 5) for (var b in BRAND) if (lev(w, b) <= (w.length >= 7 ? 2 : 1)) return BRAND[b]; return w; }).join(" "); }
  function fz(q, text) { if (fzCore(q, text)) return true; var a = fzAlias(q); return a !== fzNorm(q) && fzCore(a, text); }
  var POPULAR = ["Semaglutide", "Tirzepatide", "BPC-157", "NAD+", "Finasteride", "Sermorelin", "GHK-Cu"];
  function sugList() {
    var q = ($("#pt-q").value || "").trim(), seen = {}, out = [];
    if (!q) return { head: "Popular searches", items: POPULAR };
    T.rows.forEach(function (x) { [x.pn, x.r.n].forEach(function (n) { var k = n.toLowerCase(); if (!seen[k] && fz(q, n)) { seen[k] = 1; out.push(n); } }); });
    out.sort(function (a, b) { var qa = fzNorm(a).indexOf(fzNorm(q)) === 0 ? 0 : 1, qb = fzNorm(b).indexOf(fzNorm(q)) === 0 ? 0 : 1; return qa - qb || a.length - b.length; });
    return { head: out.length ? "Suggestions" : "", items: out.slice(0, 6) };
  }
  function sugShow() {
    var box = $("#pt-sug"), q = $("#pt-q"); if (!box || !T.rows.length || document.activeElement !== q) return;
    var s = sugList(); if (!s.items.length || (s.items.length === 1 && s.items[0].toLowerCase() === q.value.trim().toLowerCase())) return sugHide();
    box.innerHTML = '<p class="pt-sugh">' + s.head + "</p>" + s.items.map(function (n, i) { return '<button type="button" role="option" class="pt-sugi" id="pt-sug-' + i + '" data-v="' + esc(n) + '">' + ICON_SEARCH + "<span>" + esc(n) + "</span></button>"; }).join("");
    box.hidden = false; q.setAttribute("aria-expanded", "true");
    $$(".pt-sugi", box).forEach(function (b) { b.addEventListener("click", function () { q.value = b.dataset.v; T.q = b.dataset.v; T.lim = LIM0; sugHide(); draw(); }); });
  }
  function sugHide() { var box = $("#pt-sug"); if (box) box.hidden = true; var q = $("#pt-q"); if (q) q.setAttribute("aria-expanded", "false"); }
  function sugKey(e) {
    var box = $("#pt-sug"); if (!box || box.hidden) return; var its = $$(".pt-sugi", box), cur = its.indexOf(document.activeElement);
    if (e.key === "ArrowDown") { e.preventDefault(); its[0] && its[0].focus(); } else if (e.key === "Escape") sugHide();
    box.onkeydown = function (ev) { var i = its.indexOf(document.activeElement); if (ev.key === "ArrowDown") { ev.preventDefault(); (its[i + 1] || its[0]).focus(); } if (ev.key === "ArrowUp") { ev.preventDefault(); if (i <= 0) $("#pt-q").focus(); else its[i - 1].focus(); } if (ev.key === "Escape") { sugHide(); $("#pt-q").focus(); } };
  }
  function byPrice(a, b) { return (a.price == null ? 1e9 : a.price) - (b.price == null ? 1e9 : b.price) || a.pn.localeCompare(b.pn); }
  function cmp(a, b) {
    switch (T.sort) {
      case "price-desc": return (b.price || -1) - (a.price || -1);
      case "score": return b.sc - a.sc || byPrice(a, b);
      case "product": return a.pn.localeCompare(b.pn) || byPrice(a, b);
      case "seller": return a.r.n.localeCompare(b.r.n) || byPrice(a, b);
    }
    return byPrice(a, b);
  }
  /* our three picks for the goal: the quiz's own picks if it was taken for this goal, else the same picker with no answers */
  function recFor(goal) {
    if (!goal) return {};
    if (T.picksGoal === goal && Object.keys(T.picks).length) return T.picks;
    var specs = (PICKS[goal] || function () { return []; })(function () { return null; }), out = {}, tags = specs.length === 3 ? TAGS : ["Cheapest", "Recommended"];
    specs.forEach(function (x, k) { var r = x.p ? pickRow(x.p) : null; if (r) out[r._sub + "|" + r.sl + "|" + r.it] = x.tag || tags[k] || "Recommended"; });
    return out;
  }
  function recSubs(goal) {
    var rec = recFor(goal), order = [];
    var tierOrder = { Cheapest: 0, Recommended: 1, Premium: 2 };
    Object.keys(rec).sort(function (a, b) { return (tierOrder[rec[a]] == null ? 3 : tierOrder[rec[a]]) - (tierOrder[rec[b]] == null ? 3 : tierOrder[rec[b]]); })
      .forEach(function (id) { var s = id.split("|")[0]; if (order.indexOf(s) < 0) order.push(s); });
    return order;
  }
  function logoHtml(r) {
    return r.lg ? '<img class="pv-lg" src="' + (window.PV_GOAL || AT_ROOT ? "/" : "") + esc(r.lg.replace(/^\//, "")) + '" alt="" width="32" height="32" loading="lazy">' :
      '<span class="pv-lg pv-mono">' + esc(r.n.replace(/[^A-Za-z0-9 ]/g, "").split(" ").filter(Boolean).map(function (w) { return w[0]; }).join("").slice(0, 2).toUpperCase()) + "</span>";
  }
  function checksOf(r) {
    var c = (window.PV_CHECKS || {})[r.sl]; if (!c) return null;
    return { lab: c[0] === "1", letter: c[1] === "1", company: c[2] === "1", legal: c[3] === "1", shop: r.k !== "clinic" };
  }
  var TIERS = [["FDA warning letter", "pt-v-bad"], ["Caution", "pt-v-low"], ["No red flags", "pt-v-mid"], ["Verified", "pt-v-yes"]];
  function tierOf(r) {
    var c = checksOf(r); if (!c) return -1;
    if (r.fl || !c.letter) return 0;
    if (!c.legal || (c.shop && !c.lab)) return 1;
    return c.company ? 3 : 2;
  }
  function verdict(r) {
    var c = checksOf(r), n = tierOf(r); if (n < 0) return null;
    var head = ["The FDA sent this seller a warning letter.", "We found a problem.", "No red flags found.", "All our checks passed."][n];
    var lines = [c.letter && !r.fl ? "✓ No FDA warning letter" : "✗ FDA warning letter on file",
      c.legal ? "✓ Terms, privacy and refund pages" : "✗ Terms, privacy or refund page missing"];
    if (c.shop) lines.push(c.lab ? "✓ Lab report from this year" : "✗ No lab report from this year");
    lines.push(c.company ? "✓ Registered company found" : "? Company registration not confirmed yet");
    return { label: TIERS[n][0], cls: TIERS[n][1], tip: head + "\n" + lines.join("\n") };
  }
  function scoreHtml(r) {
    var v = verdict(r); if (!v) return '<span class="pv-muted">Not checked yet</span>';
    return badge(v.label, v.tip);
  }
  function paidLabel() {
    var st = window.PV_STATS || {}, tip = "• Green buttons are paid links.\n• If you buy through one, the seller pays us a small fee.\n• Your price stays the same.\n• The fees keep Peptide Chooser free" + (st.sellers ? " and pay for checking " + st.sellers + " sellers and " + st.plans + " plans every month." : ".");
    return '<span class="pv-paidlbl pv-tip" tabindex="0" role="note" data-tip="' + esc(tip) + '"><span class="pv-pdot" aria-hidden="true"></span>Paid links <span class="pv-pi" aria-hidden="true">i</span></span>';
  }
  /* table badges: icon + short word, same width in a column; the full words are in the explanation */
  var BI = {
    ok: '<path d="M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6z"/><path d="m8.5 12 2.5 2.5 4.5-5"/>', sh: '<path d="M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6z"/>',
    warn: '<path d="M12 3 2 20h20z"/><path d="M12 10v4M12 17v.5"/>', bad: '<circle cx="12" cy="12" r="9"/><path d="M12 7v6M12 16v.5"/>',
    flask: '<path d="M9 3h6M10 3v6L4 19a1.5 1.5 0 0 0 1.3 2h13.4a1.5 1.5 0 0 0 1.3-2L14 9V3"/><path d="M7 14h10"/>', info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.5"/>',
    doc: '<path d="M6 3v6a6 6 0 0 0 12 0V3"/><circle cx="18" cy="16" r="2"/><path d="M12 15v1a5 5 0 0 0 6 0"/>', ask: '<circle cx="12" cy="12" r="9"/><path d="M9.5 9a2.5 2.5 0 1 1 3.5 2.3c-.7.3-1 .9-1 1.7M12 17v.5"/>',
    leaf: '<path d="M5 19c0-8 6-14 15-14 0 9-6 15-14 15"/><path d="M5 19 13 11"/>', lab: '<path d="M4 20h16M7 20V9l5-5 5 5v11"/><path d="M10 14h4"/>'
  };
  var GI = { fda: "fda-approved", ok: "shield-check", sh: "shield", warn: "warning", bad: "fda-letters", flask: "pharmacy", info: "info", doc: "doctor-plan", ask: "question", leaf: "leaf", lab: "not-for-people" };
  var BMAP = {
    "FDA approved": ["Approved", "fda", "b-g"], "Pharmacy-made": ["Pharmacy", "flask", "b-a"], "Approved for another use": ["Other use", "info", "b-b"],
    "Doctor plan": ["Plan", "doc", "b-b"], "Ask the clinic": ["Ask", "ask", "b-n"], "Cosmetic": ["Cosmetic", "leaf", "b-n"], "Research use only": ["Lab only", "lab", "b-r"],
    "Verified": ["Verified", "ok", "b-g"], "No red flags": ["No flags", "sh", "b-b"], "Caution": ["Caution", "warn", "b-a"], "FDA warning letter": ["FDA letter", "bad", "b-r"]
  };
  function badge(full, tip) {
    /* X5 (6 Dec 2026): one icon per status; a status with no map row gets no icon (never another status's icon),
       and run.py stops the build when a status the script knows has no row in BMAP and GI */
    var m = BMAP[full], ic = m && GI[m[1]];
    if (!ic) { if (window.console) console.error("pv: status without an icon: " + full); m = [full, "", "b-n"]; }
    return '<span class="pbadge pbadge-i ' + m[2] + ' pv-tip" tabindex="0" role="img" aria-label="' + esc(full) + '" data-tip="' + esc(full + (tip ? "\n" + tip : "")) + '">' + (ic ? '<img class="gi gi-p" src="/assets/gen/icon-' + ic + '.webp?v=g6" alt="" width="26" height="26">' : esc(m[0])) + '</span>';
  }
  function rowHtml(x, tag) {
    var r = x.r, t = TYPES.filter(function (z) { return z[0] === x.type; })[0], f = FORMS.filter(function (z) { return z[0] === x.form; })[0];
    var price = x.mo ? (r.p ? '<span class="pv-pr">' + money(r.p, "mo") + "</span>" : '<span class="pv-ask">On request</span>') :
      '<span class="pv-pr">' + (x.price != null ? money(x.price, "mg") : esc((r.pd || "").split(" · ")[0])) + '</span><span class="pv-it">' + esc((r.pd || "").split(" · ")[0]) + " a vial</span>";
    var act = r.u && x.mo ? buyBtn(r).replace("Buy at ", "Visit ").replace("Go to ", "Visit ") : '<a class="pt-ours" href="/sellers/' + esc(r.sl) + '/">Our checks</a><span class="pv-paid">Not linked</span>';
    return '<div class="pt-row' + (tag ? " pt-pick" : "") + '" role="row" data-it="' + esc(r.it) + '">' +
      '<div class="pt-c pt-prod" role="cell">' + (tag ? '<span class="pt-yours pt-t-' + tag.toLowerCase().replace(/\s+/g, "-") + '">' + esc(tag) + "</span>" : "") +
        '<a class="pt-pn' + (explain(x.pn) ? " pv-tip" : "") + '" href="' + (window.PV_PEPS && PV_PEPS.indexOf(x.sub) < 0 ? '/sellers/' + esc(r.sl) + '/' : '/peptides/' + esc(x.sub) + '/') + '"' + (explain(x.pn) ? ' data-tip="' + esc(explain(x.pn)) + '" data-tiplink' : "") + ">" + esc(x.pn) + "</a></div>" +
      '<div class="pt-c pt-seller" role="cell">' + logoHtml(r) + '<a class="pv-sn" href="/sellers/' + esc(r.sl) + '/">' + esc(r.n) + "</a></div>" +
      '<div class="pt-c pt-type" role="cell" data-l="FDA status">' + badge(t[1], TIPS[t[1]]) + "</div>" +
      '<div class="pt-c pt-form" role="cell" data-l="How you take it">' + (f ? '<span class="pt-fv' + (x.form === "ask" ? " pv-muted" : "") + '">' + f[1] + "</span>" : "") + "</div>" +
      '<div class="pt-c pt-score" role="cell" data-l="Is the seller legit?">' + scoreHtml(r) + "" + "</div>" +
      '<div class="pt-c pt-price" role="cell" data-l="Price">' + price + (r.f ? '<span class="pv-it">' + esc(r.f) + "</span>" : "") + "</div>" +
      '<div class="pt-c pt-act" role="cell">' + act + "</div></div>";
  }
  function groupRow(title, sub) { return '<div class="pt-group" role="row"><div role="cell"><strong>' + title + "</strong>" + (sub ? "<span>" + sub + "</span>" : "") + "</div></div>"; }
  /* left filters, the same pattern as /sellers/: a title, options with counts, "Show all" */
  function facet(key, title, opts, multi, max) {
    var base = T.rows.filter(function (x) { return hit(x, key) && (key !== "goal" || hit(x, "goalprod")); });
    var items = opts.map(function (o) {
      var n = o[0] === "" ? base.length : base.filter(function (x) {
        return key === "goal" ? x.goals.indexOf(o[0]) >= 0 : key === "prod" ? x.sub === o[0] : key === "type" ? x.type === o[0] : key === "form" ? x.form === o[0] :
          key === "score" ? x.sc >= +o[0] : key === "price" ? (function () { var keep = T.price; T.price = o[0]; var ok = hit(x); T.price = keep; return ok; })() : true;
      }).length;
      return { v: o[0], l: o[1], n: n };
    }).filter(function (it) { return it.n || it.v === "" || key === "goal" || (multi ? T[key].indexOf(it.v) >= 0 : T[key] === it.v); });
    if (multi) items.sort(function (a, b) { var ia = T[key].indexOf(a.v), ib = T[key].indexOf(b.v); if (ia >= 0 && ib >= 0) return ia - ib; return (ib >= 0) - (ia >= 0) || (key === "prod" ? b.n - a.n : 0); });
    var cut = max && !T.showAllProd && items.length > max ? items.length - max : 0, list = cut ? items.slice(0, max) : items;
    var cur = multi ? (T[key].length ? T[key].length + " chosen" : "Any") : ((opts.filter(function (o) { return o[0] === T[key]; })[0] || ["", "Any"])[1]);
    var open = T.fopen[key] != null ? T.fopen[key] : (key === "goal" || key === "prod" || (multi ? T[key].length : T[key]));
    return '<div class="pt-fg' + (open ? " open" : "") + '"><button type="button" class="pt-fh" data-f="' + key + '" aria-expanded="' + !!open + '"><span>' + title + "</span><em>" + esc(cur) + '</em><i aria-hidden="true"></i></button><ul>' + list.map(function (it) {
      var on = multi ? T[key].indexOf(it.v) >= 0 : T[key] === it.v;
      return '<li><label class="pt-opt' + (it.n ? "" : " pt-zero") + '"><input type="' + (multi ? "checkbox" : "radio") + '" name="pt-' + key + '" data-k="' + key + '" value="' + esc(it.v) + '"' + (on ? " checked" : "") + "><span>" + esc(it.l) + "</span></label></li>";
    }).join("") + "</ul>" + (cut ? '<button type="button" class="pt-showall">Show all</button>' : max && T.showAllProd && items.length > max ? '<button type="button" class="pt-showall">Show fewer</button>' : "") + "</div>";
  }
  /* state picker: one or more states; a seller shows only if it ships to every state picked */
  function stName(c) { for (var i = 0; i < STATES.length; i++) if (STATES[i].slice(0, 2) === c) return STATES[i].slice(3); return c; }
  function stSummary() { var n = T.states.length; return !n ? "All states" : n === 1 ? stName(T.states[0]) : n === 2 ? stName(T.states[0]) + ", " + stName(T.states[1]) : n + " states"; }
  function stMatches(q) {
    var n = fzNorm(q); if (!n) return STATES.slice();
    var starts = [], rest = [];
    STATES.forEach(function (s) { var c = s.slice(0, 2).toLowerCase(), nm = fzNorm(s.slice(3)); if (c === n || nm.indexOf(n) === 0) starts.push(s); else if (fz(q, s.slice(3))) rest.push(s); });
    return starts.concat(rest);
  }
  function stList() {
    var m = stMatches(T.stQ);
    if (!m.length) return '<p class="pt-stnone">No state matches "' + esc(T.stQ) + '".</p>';
    return m.map(function (s, i) { var c = s.slice(0, 2), on = T.states.indexOf(c) >= 0; return '<div class="pt-stopt' + (i === 0 && T.stQ ? " pt-stact" : "") + '" role="option" id="pt-st-' + c + '" data-st="' + c + '" aria-selected="' + on + '"><span class="pt-stbox" aria-hidden="true">' + (on ? "✓" : "") + "</span>" + esc(s.slice(3)) + '<span class="pt-stc">' + c + "</span></div>"; }).join("");
  }
  function stateBox() {
    return '<div class="pt-fg pt-stg"><div class="pt-fh"><label for="pt-stq" id="pt-stl">Your state</label>' + (T.states.length ? '<button type="button" class="pt-stclr" aria-label="Clear all states">Clear</button>' : '<span class="pt-fv">All states</span>') + "</div>" +
      (T.states.length ? '<div class="pt-stchips">' + T.states.map(function (c) { return '<button type="button" class="pt-stchip" data-st="' + c + '" aria-label="Remove ' + esc(stName(c)) + '">' + esc(stName(c)) + ' <span aria-hidden="true">×</span></button>'; }).join("") + "</div>" : "") +
      '<input class="input pt-stq" id="pt-stq" type="text" autocomplete="off" spellcheck="false" placeholder="' + (T.states.length ? "Add another state" : "Type or pick a state") + '" role="combobox" aria-autocomplete="list" aria-controls="pt-stlist" aria-expanded="' + (T.stOpen ? "true" : "false") + '" value="' + esc(T.stQ) + '">' +
      '<div class="pt-stlist" id="pt-stlist" role="listbox" aria-multiselectable="true" aria-labelledby="pt-stl"' + (T.stOpen ? "" : " hidden") + ">" + (T.stOpen ? stList() : "") + "</div>" +
      '<small class="pt-sthint">Pick one or more. We show sellers that ship to every state you pick.</small></div>';
  }
  function stateWire(side) {
    var inp = $("#pt-stq", side), box = $("#pt-stlist", side), act = 0;
    if (!inp) return;
    function paint() { box.innerHTML = stList(); act = 0; mark(); }
    function mark() { var o = $$(".pt-stopt", box); o.forEach(function (e, i) { e.classList.toggle("pt-stact", i === act); }); if (o[act]) { inp.setAttribute("aria-activedescendant", o[act].id); o[act].scrollIntoView({ block: "nearest" }); } else inp.removeAttribute("aria-activedescendant"); }
    function open() { if (T.stOpen) return; T.stOpen = true; box.hidden = false; inp.setAttribute("aria-expanded", "true"); paint(); }
    function close() { T.stOpen = false; box.hidden = true; inp.setAttribute("aria-expanded", "false"); inp.removeAttribute("aria-activedescendant"); }
    function toggle(c) {
      var i = T.states.indexOf(c); if (i >= 0) T.states.splice(i, 1); else T.states.push(c);
      T.stQ = ""; T.lim = LIM0; var keep = T.stOpen; draw();
      var ni = $("#pt-stq"); if (ni) { ni.focus(); if (keep) ni.dispatchEvent(new Event("pt-open")); }
    }
    inp.addEventListener("pt-open", function () { T.stOpen = false; open(); });
    inp.addEventListener("focus", open);
    inp.addEventListener("click", open);
    inp.addEventListener("input", function () { T.stQ = inp.value; if (!T.stOpen) open(); else paint(); });
    inp.addEventListener("keydown", function (e) {
      var o = $$(".pt-stopt", box);
      if (e.key === "ArrowDown") { e.preventDefault(); open(); act = Math.min(act + 1, o.length - 1); mark(); }
      else if (e.key === "ArrowUp") { e.preventDefault(); act = Math.max(act - 1, 0); mark(); }
      else if (e.key === "Enter") { if (T.stOpen && o[act]) { e.preventDefault(); toggle(o[act].dataset.st); } }
      else if (e.key === "Escape") { if (T.stOpen) { e.preventDefault(); e.stopPropagation(); close(); } }
      else if (e.key === "Backspace" && !inp.value && T.states.length) { toggle(T.states[T.states.length - 1]); }
      else if (e.key === "Tab") close();
    });
    box.addEventListener("mousedown", function (e) { e.preventDefault(); });
    box.addEventListener("click", function (e) { var o = e.target.closest(".pt-stopt"); if (o) toggle(o.dataset.st); });
    $$(".pt-stchip", side).forEach(function (b) { b.addEventListener("click", function () { var c = b.dataset.st; T.states.splice(T.states.indexOf(c), 1); T.lim = LIM0; draw(); var nx = $(".pt-stchip") || $("#pt-stq"); if (nx) nx.focus(); }); });
    var clr = $(".pt-stclr", side); if (clr) clr.addEventListener("click", function () { T.states = []; T.lim = LIM0; draw(); var ni = $("#pt-stq"); if (ni) ni.focus(); });
    if (!T.stDoc) { T.stDoc = 1; document.addEventListener("mousedown", function (e) { if (T.stOpen && !e.target.closest(".pt-stg")) { T.stOpen = false; var b = $("#pt-stlist"), i = $("#pt-stq"); if (b) b.hidden = true; if (i) i.setAttribute("aria-expanded", "false"); } }); }
  }
  function drawSide() {
    var d = T.data, active = (T.goal ? 1 : 0) + T.prod.length + T.type.length + T.form.length + (T.price ? 1 : 0) + (T.score ? 1 : 0) + T.states.length;
    var prods = Object.keys(d.subs).map(function (k) { return [k, d.subs[k].n.replace(/ \(.*\)$/, "")]; });
    var html = '<div class="pt-sh"><h3>Filters</h3>' + (active ? '<button type="button" class="pt-clearall">Clear all</button>' : "") + "</div>" +
      facet("goal", "Goal", [["", "Any goal"]].concat(d.goals.map(function (g) { return [g.g, g.l]; })), false) +
      facet("prod", "Product", prods, true, 8) +
      facet("states", "Your state", STATES.map(function (z) { return [z.slice(0, 2), z.slice(3)]; }), true) +
      facet("type", "FDA status", TYPES.filter(function (t) { return t[0] !== "research-use"; }).map(function (t) { return [t[0], t[1]]; }), true) +
      facet("form", "How you take it", FORMS, true) +
      facet("price", "Price per month", PRICES, false) +
      facet("score", "Is the seller legit?", SCORES, false) +
      '<div class="pt-labf"><label class="pt-labtog"><input type="checkbox" id="pt-shops"' + (T.shops ? " checked" : "") + '><span class="pt-labsw" aria-hidden="true"></span><span><b>Show lab research shops</b><small>Sold for lab use only, not for people. Not FDA approved. We don\'t link to them.</small></span></label></div>';
    var side = $(".pt-sidein"); side.innerHTML = html;
    $(".pt-sidebtn").textContent = "Filters" + (active ? " (" + active + ")" : "");
    $$("input[data-k]", side).forEach(function (inp) {
      inp.addEventListener("change", function () {
        var k = inp.dataset.k;
        if (inp.type === "checkbox") { var a = T[k].slice(), i = a.indexOf(inp.value); if (inp.checked && i < 0) a.push(inp.value); if (!inp.checked && i >= 0) a.splice(i, 1); T[k] = a; }
        else { T[k] = inp.value; if (k === "goal") { T.prod = []; T.autoProd = true; } }
        /* goal chosen in the table: the goal list and the body above follow it, and the quiz starts on that goal */
        if (k === "goal") T.goalPicked = true;
        if (k === "goal" && window.PV_GOAL) {
          var keep = new URLSearchParams(location.search); keep.delete("goal"); keep.delete("product");
          var ks = keep.toString(); location.href = (inp.value ? "/" + inp.value + "/" : "/") + (ks ? "?" + ks : "") + "#where"; return;
        }
        var wh = $("#where"), top0 = wh ? wh.getBoundingClientRect().top : 0, moved = false;
        if (k === "goal" && inp.value) { var gi = $('.goal-item[data-goal="' + inp.value + '"]'); if (gi && gi.getAttribute("aria-pressed") !== "true") { moved = true; T.fromTable = true; try { gi.click(); } finally { T.fromTable = false; } T.goal = inp.value; T.prod = []; T.autoProd = true; } }
        T.lim = LIM0; draw();
        if (k === "goal") {
          var val = inp.value, hold = function () { if (wh) { var d = wh.getBoundingClientRect().top - top0; if (Math.abs(d) > 1) scrollBy(0, d); } var bk = $('input[data-k="goal"][value="' + val + '"]'); if (bk && document.activeElement !== bk) bk.focus({ preventScroll: true }); };
          hold(); if (moved) { requestAnimationFrame(hold); setTimeout(hold, 60); setTimeout(hold, 350); }
        }
      });
    });
    $$(".pt-fh[data-f]", side).forEach(function (b) { b.addEventListener("click", function () { var k = b.dataset.f, g = b.parentNode; T.fopen[k] = !g.classList.contains("open"); g.classList.toggle("open", T.fopen[k]); b.setAttribute("aria-expanded", T.fopen[k]); sideCue(); }); });
    var sb = $(".pt-showall", side); if (sb) sb.addEventListener("click", function () { T.showAllProd = !T.showAllProd; drawSide(); });
    $("#pt-shops").addEventListener("change", function () { T.shops = this.checked; T.lim = LIM0; draw(); if (T.shops) { var b = $(".pt-band-lab"); if (b) b.scrollIntoView({ behavior: "smooth", block: "start" }); } });
    var ca = $(".pt-clearall", side); if (ca) ca.addEventListener("click", function () { T.goal = ""; T.prod = []; T.type = []; T.form = []; T.price = ""; T.score = ""; T.states = []; T.stQ = ""; T.q = ""; T.shops = false; $("#pt-q").value = ""; T.lim = LIM0; draw(); });
  }
  function sideCue() {
    var s = $(".pt-side"); if (!s) return;
    var more = s.scrollHeight - s.clientHeight - s.scrollTop > 8 && getComputedStyle(s).position === "sticky";
    s.classList.toggle("pt-more-below", more);
  }
  var COLS = [["product", "Product"], ["seller", "Seller"], ["", "FDA status"], ["", "How you take it"], ["score", "Is the seller legit?"], ["price", "Price"], ["", "PAID"]];
  (function headStick() {
    var on = function () { var h = document.querySelector(".pt-head"); if (!h) return; var r = h.getBoundingClientRect(), t = h.parentElement.getBoundingClientRect(); h.classList.toggle("pt-stuck", r.top <= 0.5 && t.top < -1); };
    window.addEventListener("scroll", on, { passive: true }); window.addEventListener("resize", on);
  })();
  function draw() {
    if (!T.data) return;
    if (T.autoProd) { T.autoProd = false; T.prod = recSubs(T.goal); }
    var uk = function (mo) { var s = {}; T.rows.forEach(function (x) { if (x.mo === mo) s[x.key] = 1; }); return Object.keys(s).length; };
    var nCl = uk(true), nSh = uk(false);
    drawSide();
    var shown = T.rows.filter(function (x) { return hit(x); }), g = T.data.goals.filter(function (z) { return z.g === T.goal; })[0];
    var rec = recFor(T.goal), recRows = [], rest = [], seenKey = {};
    shown.forEach(function (x) { if (rec[x.id]) { recRows.push(x); seenKey[x.key] = 1; } });
    var ord0 = T.prod.length ? T.prod : recSubs(T.goal);
    shown.slice().sort(function (a, b) { var ia = ord0.indexOf(a.sub), ib = ord0.indexOf(b.sub); return (ia < 0 ? 99 : ia) - (ib < 0 ? 99 : ib); })
      .forEach(function (x) { if (rec[x.id] || seenKey[x.key]) return; seenKey[x.key] = 1; rest.push(x); });
    shown = recRows.concat(rest);
    var tierOrder = { Cheapest: 0, Recommended: 1, Premium: 2 };
    recRows.sort(function (a, b) { return (tierOrder[rec[a.id]] == null ? 3 : tierOrder[rec[a.id]]) - (tierOrder[rec[b.id]] == null ? 3 : tierOrder[rec[b.id]]); });
    var prods = {}; shown.forEach(function (x) { prods[x.sub] = 1; });
    $(".pt-count").textContent = shown.length ? "" : "Nothing matches";
    var head = '<div class="pt-row pt-head" role="row">' + COLS.map(function (c) {
      if (!c[0]) return '<div class="pt-c" role="columnheader">' + (c[1] === "PAID" ? paidLabel() : c[1]) + "</div>";
      var on = T.sort === c[0] || (c[0] === "price" && T.sort === "price-desc");
      return '<div class="pt-c" role="columnheader"><button type="button" class="pt-sort' + (on ? " on" : "") + '" data-s="' + c[0] + '">' + c[1] + '<span aria-hidden="true">' + (on ? (T.sort === "price-desc" ? " ↓" : " ↑") : "") + "</span></button></div>";
    }).join("") + "</div>";
    var body = "", count = 0;
    if (recRows.length) body += '<div class="pt-band pt-band-top" role="row"><div role="cell"><strong>Our top ' + recRows.length + " picks for " + esc(g ? g.l.toLowerCase() : "you") + "</strong> <small>(" + (T.picksGoal === T.goal && Object.keys(T.picks).length ? "from your quiz answers" : "cheapest, best fit and premium") + ")</small></div></div>" + recRows.map(function (x) { return rowHtml(x, rec[x.id]); }).join("");
    if (false) body += groupRow("", (T.picksGoal === T.goal && Object.keys(T.picks).length ? "from your quiz answers" : "cheapest, best and premium")) + recRows.map(function (x) { return rowHtml(x, rec[x.id]); }).join("");
    if (T.sort) {
      rest.sort(cmp);
      if (recRows.length && rest.length) body += groupRow("Everything else", SORTS.filter(function (s) { return s[0] === T.sort; })[0][1].toLowerCase());
      body += rest.slice(0, T.lim).map(function (x) { return rowHtml(x); }).join(""); count = rest.length;
    } else {
      var restSh = rest.filter(function (x) { return !x.mo; }), restCl = rest.filter(function (x) { return x.mo; });
      var order = T.prod.length ? T.prod.slice() : recSubs(T.goal), groups = {}, names = {};
      restCl.forEach(function (x) { (groups[x.sub] = groups[x.sub] || []).push(x); names[x.sub] = T.data.subs[x.sub].n; });
      Object.keys(groups).sort(function (a, b) { return groups[b].length - groups[a].length || names[a].localeCompare(names[b]); }).forEach(function (k) { if (order.indexOf(k) < 0) order.push(k); });
      if (recRows.length && restCl.length) body += '<div class="pt-band" role="row"><div role="cell"><strong>Same products from other clinics</strong></div></div>';
      order.forEach(function (k) {
        var g2 = groups[k]; if (!g2) return;
        g2.sort(function (a, b) { return (a.r.o ? 0 : 1) - (b.r.o ? 0 : 1) || byPrice(a, b); });
        var open = !!window.PV_GOAL || !!T.gopen[k], part = open ? g2 : g2.slice(0, 3);
        body += '<div class="pt-group pt-pgroup" role="row"><div role="cell"><strong>' + esc(names[k]) + "</strong></div></div>" + '<div class="pt-gbody">' + part.map(function (x) { return rowHtml(x); }).join("") +
          (g2.length > 3 && !window.PV_GOAL ? '<div class="pt-gmore" role="row"><div role="cell"><button type="button" class="pt-gbtn" data-g="' + esc(k) + '" aria-expanded="' + open + '">' + (open ? "Show less" : "Show more " + esc(names[k].replace(/ \(.*\)$/, "")) + " options") + "</button></div></div>" : "") + "</div>";
      });
      if (T.shops && restSh.length) {
        restSh.sort(byPrice);
        body += '<div class="pt-band pt-band-lab" role="row"><div role="cell"><strong>Lab research shops</strong> <small>(sold for lab use only, not for people; not FDA approved; we don\'t link to them)</small></div></div>' + restSh.slice(0, T.lim).map(function (x) { return rowHtml(x); }).join("");
        count = restSh.length;
      }
    }
    var noClinic = !T.shops && g && !T.rows.some(function (x) { return x.mo && x.goals.indexOf(T.goal) >= 0; });
    var nShopG = g ? T.rows.filter(function (x) { return !x.mo && x.goals.indexOf(T.goal) >= 0; }).length : 0;
    $(".pt-table").innerHTML = shown.length ? head + body : noClinic ?
      '<div class="pt-empty"><p><strong>No online clinic sells anything for ' + esc(g.l.toLowerCase()) + " in our checks.</strong> " + (nShopG ? "Lab research shops sell it. They are sold for lab use only, and we don't link to them." : "") + "</p>" + (nShopG ? '<button type="button" class="pv-morebtn pt-toshops">Show lab research shops</button>' : "") + "</div>" :
      (T.states.length ? '<div class="pt-empty"><p><strong>No seller we checked ships to ' + (T.states.length > 1 ? "every state you picked" : esc(stName(T.states[0]))) + ' with these filters.</strong> Remove a state or a filter to see more.</p><button type="button" class="pv-morebtn pt-stall">Show all states</button></div>'
        : '<div class="pt-empty"><p><strong>Nothing matches.</strong> Try another word, or clear the filters.</p></div>');
    var ts = $(".pt-toshops"); if (ts) ts.addEventListener("click", function () { T.shops = true; T.lim = LIM0; draw(); });
    var sa = $(".pt-stall"); if (sa) sa.addEventListener("click", function () { T.states = []; T.lim = LIM0; draw(); });
    $$(".pt-gbtn").forEach(function (b) { b.addEventListener("click", function () { var k = b.dataset.g; T.gopen[k] = !T.gopen[k]; draw(); var nb = $('.pt-gbtn[data-g="' + k + '"]'); if (nb) nb.focus({ preventScroll: true }); }); });
    $$(".pt-sort").forEach(function (b) { b.addEventListener("click", function () { var s = b.dataset.s; T.sort = s === "price" && T.sort === "price" ? "price-desc" : T.sort === s ? "" : s; $("#pt-sort").value = T.sort; draw(); }); });
    var more = $(".pt-more"), left = count - T.lim;
    more.hidden = left <= 0; more.textContent = "Show more";
    writeUrl(); sideCue();
  }

