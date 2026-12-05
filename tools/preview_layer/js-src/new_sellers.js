  /* ---------- 5. Sellers page: the same table idea, one row per seller ---------- */
  function initSellers() {
    if (document.body.getAttribute("data-pt") !== "seller") return;
    var old = $("#sellers-list") || $(".sellers-sec"); if (!old) return;
    var PM = location.pathname.match(/\/sellers\/(online-clinics\/|research-peptide-companies\/)?(index\.html)?$/); if (!PM) return;
    var MODE = PM[1] === "online-clinics/" ? "clinics" : PM[1] ? "shops" : "all";
    var S = { rows: [], goal: "", prod: [], states: [], score: "", noletter: false, shops: false, q: "", sort: "", lim: 25, fopen: {}, allProd: false };
    var GOALS = [["hair", "Hair loss"], ["skin", "Skin"], ["weight-loss", "Weight loss"], ["muscle", "Muscle growth"], ["recovery", "Healing and joints"], ["libido", "Sex drive"], ["longevity", "Longevity and aging"], ["growth-hormone", "Growth hormone"], ["sleep", "Sleep"], ["energy", "Energy"], ["testosterone", "Testosterone"]];
    var SSORT = [["", "Recommended first"], ["price", "Cheapest first"], ["score", "Most checks first"], ["name", "A to Z"]];
    var SCORE = [["", "Any"], ["all", "Passes every check"], ["3", "At least 3 checks"]];
    $$(".sellers-sec, #sellers-list").forEach(function (e) { e.hidden = true; });
    var sec = document.createElement("section"); sec.className = "section home-sec pv-where pv-sellers"; sec.id = "sellers";
    sec.innerHTML = '<div class="wrap">' + (MODE !== "all" ? '<div class="sec-hd pv-sr"><div><h2>' : '<div class="sec-hd"><div><h2>') + (MODE === "shops" ? "All research peptide companies we checked" : MODE === "clinics" ? "All online peptide clinics we checked" : "Best online peptide clinics in 2026") + "</h2><p>" + (MODE === "shops" ? "Every lab research shop we track, with its checks and FDA letters. Sold for lab use only, so we don\'t link to them." : "Every online clinic we checked, with what it sells, its checks and its lowest price.") + '</p></div></div>' +
      '<div class="pt-top"><div class="pt-search"><label class="pv-sr" for="sl-q">Search a seller or product</label>' + ICON_SEARCH + '<input class="input" id="sl-q" type="search" placeholder="Search a seller or product" autocomplete="off"></div>' +
      '<div class="pt-sortw"><label class="pv-sr" for="sl-sort">Sort</label><select class="input" id="sl-sort">' + SSORT.map(function (o) { return '<option value="' + o[0] + '">' + o[1] + "</option>"; }).join("") + "</select></div></div>" +
      '<div class="pt-layout"><aside class="pt-side" aria-label="Filters"><button type="button" class="pt-sidebtn" aria-expanded="false">Filters</button><div class="pt-sidein"></div></aside>' +
      '<div class="pt-main"><p class="pv-sr" id="sl-count" aria-live="polite"></p><div class="pt-mpaid">' + paidLabel() + '</div><div class="pt-table sl-table" role="table" aria-label="Sellers"><p class="pv-load">Loading sellers…</p></div>' +
      '<div class="pt-foot"><button type="button" class="pv-morebtn sl-more" hidden></button></div><p class="pv-tnote">Checks and prices by us. Lab research shops are not linked.</p></div></div></div>';
    old.parentNode.insertBefore(sec, old);
    var p = new URLSearchParams(location.search), list = function (k) { return (p.get(k) || "").split(",").filter(Boolean); };
    S.goal = p.get("goal") || ""; S.prod = list("product"); S.states = list("state").map(function (z) { return z.toUpperCase(); }); S.score = p.get("score") || ""; S.noletter = p.get("letters") === "none"; S.shops = MODE === "all" && p.get("shops") === "1"; S.q = p.get("q") || ""; S.sort = p.get("sort") || "";
    $("#sl-q").value = S.q; $("#sl-sort").value = S.sort;
    var tb = $(".sl-table");
    Promise.all([fetch("home.json").then(function (r) { if (!r.ok) throw 0; return r.json(); }).catch(function () { return fetch("/sellers/home.json").then(function (r) { return r.json(); }); }), loadData()]).then(function (res) {
      var home = res[0], d = res[1], bySl = {}; S.d = d;
      Object.keys(d.subs).forEach(function (k) { d.subs[k].r.forEach(function (r) { var b = bySl[r.sl] = bySl[r.sl] || { x: {}, lg: r.lg, o: r.o }; (r.x || []).forEach(function (z) { b.x[z] = 1; }); if (r.o) b.o = r.o; if (r.lg) b.lg = r.lg; }); });
      var tmp = document.createElement("table");
      S.rows = home.map(function (h) {
        tmp.innerHTML = h.h; var tr = tmp.querySelector("tr"); if (!tr) return null;
        var a = tr.querySelector("a.name"), href = a ? a.getAttribute("href") : "", sl = (href.match(/\/sellers\/([^/]+)\//) || [])[1] || h.n;
        var img = tr.querySelector(".cell-pic img"), ini = tr.querySelector(".cell-pic .tile"), sub = tr.querySelector(".cell-pic .sub");
        var chk = tr.querySelector('[data-l="Checks"]'), miss = chk && chk.querySelector(".missing"), from = tr.querySelector('[data-l="From"]'), lt = tr.querySelector('[data-l="FDA letters"]'), act = tr.querySelector("td.act a");
        var fromParts = from ? from.innerHTML.split(/<br\s*\/?>/i).map(function (z) { var e = document.createElement("div"); e.innerHTML = z; return e.textContent.replace(/\s+/g, " ").trim(); }).filter(Boolean) : [], fromTxt = fromParts.join(" "), fromN = parseFloat((fromTxt.match(/\$([\d,.]+)/) || [])[1] ? fromTxt.match(/\$([\d,.]+)/)[1].replace(/,/g, "") : "") || null;
        var letTxt = lt ? lt.textContent.replace(/\s+/g, " ").trim() : "", hasLet = letTxt && !/^none$/i.test(letTxt);
        var ex = bySl[sl] || bySl[h.n] || { x: {} };
        return { sl: sl, n: a ? a.textContent.trim() : h.n, href: href, logo: img ? img.getAttribute("src").replace(/^\/?/, "/") : (ex.lg ? "/" + ex.lg.replace(/^\//, "") : ""), ini: ini && !img ? ini.textContent.trim() : "",
          sub: sub ? sub.textContent.trim() : "", shop: h.t === "shop", score: h.s || 0, max: h.t === "shop" ? 5 : 4, miss: miss ? miss.textContent.replace(/^Missing:\s*/, "").trim() : "",
          fromTxt: fromTxt.replace(/^From\s*/i, ""), fromMain: (fromParts[0] || "").replace(/^From\s*/i, ""), fromNote: fromParts.slice(1).join(" "), from: fromN, letTxt: letTxt, hasLet: !!hasLet, goals: h.g || [], prods: h.u || [], x: Object.keys(ex.x),
          out: act && /\/out\//.test(act.getAttribute("href")) ? act.getAttribute("href") : "", ext: act && !/\/out\//.test(act.getAttribute("href") || "") && /^https?:/.test(act.getAttribute("href") || "") ? act.getAttribute("href") : "" };
      }).filter(Boolean);
      draw();
    }).catch(function () { tb.innerHTML = '<p class="pv-load">Could not load the sellers. Reload the page.</p>'; });

    function hit(r, skip) {
      if (MODE === "shops" ? !r.shop : (r.shop && !S.shops)) return false;
      if (skip !== "goal" && S.goal && r.goals.indexOf(S.goal) < 0) return false;
      if (skip !== "prod" && S.prod.length && !S.prod.some(function (z) { return r.prods.indexOf(z) >= 0; })) return false;
      if (S.states.length && S.states.some(function (z) { return r.x.indexOf(z) >= 0; })) return false;
      if (S.score === "all" && r.score < r.max) return false;
      if (S.score === "3" && r.score < 3) return false;
      if (S.noletter && r.hasLet) return false;
      if (S.q && !(fz(S.q, r.n) || fz(S.q, r.sub))) return false;
      return true;
    }
    function opt(name, type, v, l, on) { return '<li><label class="pt-opt"><input type="' + type + '" name="sl-' + name + '" data-k="' + name + '" value="' + esc(v) + '"' + (on ? " checked" : "") + "><span>" + esc(l) + "</span></label></li>"; }
    function group(key, title, cur, body, defOpen) {
      var open = S.fopen[key] != null ? S.fopen[key] : defOpen;
      return '<div class="pt-fg' + (open ? " open" : "") + '"><button type="button" class="pt-fh" data-f="' + key + '" aria-expanded="' + !!open + '"><span>' + title + "</span><em>" + esc(cur) + '</em><i aria-hidden="true"></i></button><ul>' + body + "</ul></div>";
    }
    function side() {
      var prods = {}; S.rows.forEach(function (r) { if (hit(r, "prod") && (MODE === "shops" ? r.shop : !r.shop)) r.prods.forEach(function (z) { prods[z] = (prods[z] || 0) + 1; }); });
      S.prod.forEach(function (z) { prods[z] = prods[z] || 1; });
      var pl = Object.keys(prods).sort(function (a, b) { var ia = S.prod.indexOf(a) >= 0, ib = S.prod.indexOf(b) >= 0; return (ib - ia) || prods[b] - prods[a] || a.localeCompare(b); });
      var cut = !S.allProd && pl.length > 8; if (cut) pl = pl.slice(0, 8);
      var nm = function (z) { var s = S.d && S.d.subs[z]; return s ? s.n.replace(/ \(.*\)$/, "") : z.charAt(0).toUpperCase() + z.slice(1); };
      var active = (S.goal ? 1 : 0) + S.prod.length + S.states.length + (S.score ? 1 : 0) + (S.noletter ? 1 : 0);
      var h = '<div class="pt-sh"><h3>Filters</h3>' + (active ? '<button type="button" class="pt-clearall sl-clear">Clear all</button>' : "") + "</div>" +
        group("goal", "Goal", S.goal ? GOALS.filter(function (g) { return g[0] === S.goal; })[0][1] : "Any goal", opt("goal", "radio", "", "Any goal", !S.goal) + GOALS.map(function (g) { return opt("goal", "radio", g[0], g[1], S.goal === g[0]); }).join(""), true) +
        group("prod", "Product", S.prod.length ? S.prod.length + " chosen" : "Any", pl.map(function (z) { return opt("prod", "checkbox", z, nm(z), S.prod.indexOf(z) >= 0); }).join("") + (cut || S.allProd ? '<li><button type="button" class="pt-showall sl-allp">' + (S.allProd ? "Show fewer" : "Show all") + "</button></li>" : ""), true) +
        group("states", "Your state", S.states.length ? S.states.length + " chosen" : "Any", STATES.slice().sort(function (a, b) { var ia = S.states.indexOf(a.slice(0, 2)) >= 0, ib = S.states.indexOf(b.slice(0, 2)) >= 0; return (ib - ia); }).map(function (z) { return opt("states", "checkbox", z.slice(0, 2), z.slice(3), S.states.indexOf(z.slice(0, 2)) >= 0); }).join(""), !!S.states.length) +
        group("score", "Is the seller legit?", (SCORE.filter(function (o) { return o[0] === S.score; })[0] || SCORE[0])[1], SCORE.map(function (o) { return opt("score", "radio", o[0], o[1], S.score === o[0]); }).join("") + opt("noletter", "checkbox", "1", "No FDA warning letter", S.noletter), !!(S.score || S.noletter)) +
        (MODE === "shops" ? '<div class="pt-labf sl-swap"><a href="/sellers/online-clinics/"><b>Prefer a legal option?</b><small>See online clinics where a doctor prescribes.</small></a></div>' : MODE === "clinics" ? '<div class="pt-labf sl-swap sl-swap-lab"><a href="/sellers/research-peptide-companies/"><b>Lab research shops</b><small>Sold for lab use only. See our checks on them.</small></a></div>' : '<div class="pt-labf"><label class="pt-labtog"><input type="checkbox" id="sl-shops"' + (S.shops ? " checked" : "") + '><span class="pt-labsw" aria-hidden="true"></span><span><b>Show lab research shops</b><small>Sold for lab use only, not for people. Not FDA approved. We don\'t link to them.</small></span></label></div>');
      var si = $(".pt-sidein", sec); si.innerHTML = h;
      $(".pt-sidebtn", sec).textContent = "Filters" + (active ? " (" + active + ")" : "");
      $$("input[data-k]", si).forEach(function (inp) {
        inp.addEventListener("change", function () {
          var k = inp.dataset.k;
          if (k === "noletter") S.noletter = inp.checked;
          else if (inp.type === "checkbox") { var a = S[k], i = a.indexOf(inp.value); if (inp.checked && i < 0) a.push(inp.value); if (!inp.checked && i >= 0) a.splice(i, 1); }
          else { S[k] = inp.value; if (k === "goal") S.prod = []; }
          S.lim = 25; draw();
          var back = $('input[data-k="' + k + '"][value="' + inp.value + '"]', sec); if (back) back.focus({ preventScroll: true });
        });
      });
      $$(".pt-fh[data-f]", si).forEach(function (b) { b.addEventListener("click", function () { var k = b.dataset.f, g = b.parentNode; S.fopen[k] = !g.classList.contains("open"); g.classList.toggle("open", S.fopen[k]); b.setAttribute("aria-expanded", S.fopen[k]); }); });
      var ap = $(".sl-allp", si); if (ap) ap.addEventListener("click", function () { S.allProd = !S.allProd; side(); });
      if ($("#sl-shops")) $("#sl-shops").addEventListener("change", function () { S.shops = this.checked; S.lim = 25; draw(); });
      var ca = $(".sl-clear", si); if (ca) ca.addEventListener("click", function () { S.goal = ""; S.prod = []; S.states = []; S.score = ""; S.noletter = false; S.q = ""; $("#sl-q").value = ""; S.lim = 25; draw(); });
    }
    function alt() {
      var fit = function (r) { return (S.goal && r.goals.indexOf(S.goal) >= 0 ? 2 : 0) + (S.prod.some(function (z) { return r.prods.indexOf(z) >= 0; }) ? 2 : 0); };
      var top = S.rows.filter(function (r) { return !r.shop && r.out && !r.hasLet && r.score >= r.max - 1; }).sort(function (a, b) { return fit(b) - fit(a) || (b.score / b.max) - (a.score / a.max) || (a.from || 9e9) - (b.from || 9e9); }).slice(0, 3); if (!top.length) return "";
      return '<div class="sl-alt" role="row"><div class="sl-alt-hd" role="cell"><b>Prefer a legal option?</b><span>At these online clinics a US doctor checks you, then a licensed pharmacy ships what you are prescribed. <a href="/sellers/online-clinics/">See all online clinics</a></span></div></div>' + top.map(row).join("").replace(/class="pt-row sl-row"/g, 'class="pt-row sl-row sl-alt-r"');
    }
    function legit(r) {
      var label = r.hasLet ? "FDA warning letter" : r.score >= r.max ? "Verified" : r.score >= r.max - 1 ? "No red flags" : "Caution";
      var tip = (r.hasLet ? "FDA warning letter: " + r.letTxt + ". " : "No FDA warning letter. ") + r.score + " of " + r.max + " checks passed" + (r.miss ? ". Missing: " + r.miss : "") + ".";
      return badge(label, tip);
    }
    function row(r) {
      var logo = r.logo ? '<img class="sl-logo" src="' + esc(r.logo) + '" alt="" width="32" height="32" loading="lazy">' : '<span class="sl-logo sl-ini" aria-hidden="true">' + esc(r.ini || r.n.slice(0, 2).toUpperCase()) + "</span>";
      var btn = r.shop ? '<a class="pt-ours" href="' + esc(r.href) + '">Our checks</a><span class="pv-paid">Not linked</span>'
        : r.out ? '<a class="pv-buy pv-buy-aff" href="' + esc(r.out) + '" target="_blank" rel="sponsored noopener">Visit ' + esc(r.n.replace(/ \(.*\)$/, "")) + "</a>"
        : '<a class="pv-buy" href="' + esc(r.ext || r.href) + '"' + (r.ext ? ' target="_blank" rel="noopener"' : "") + ">See plans</a>";
      return '<div class="pt-row sl-row" role="row"><div class="pt-c sl-who" role="cell">' + logo + '<span><a class="sl-n" href="' + esc(r.href) + '">' + esc(r.n) + '</a><span class="sl-sub">' + esc(subOf(r)) + "</span></span></div>" +
        '<div class="pt-c sl-legit pt-score" role="cell" data-l="Is the seller legit?">' + legit(r) + "</div>" +
        '<div class="pt-c sl-from" role="cell" data-l="From">' + (r.from ? '<span class="pv-pr">' + prHtml(r.fromMain) + "</span>" + (r.fromNote ? '<small class="sl-inc">' + esc(r.fromNote) + "</small>" : "") : '<span class="sl-na">No price yet</span>') + "</div>" +
        '<div class="pt-c pt-act" role="cell">' + btn + "</div></div>";
    }
    function subOf(r) {
      var gl = r.goals.slice().sort(function (a, b) { return (b === S.goal) - (a === S.goal); }).map(function (g) { var x = GOALS.filter(function (z) { return z[0] === g; })[0]; return x ? x[1] : ""; }).filter(Boolean);
      var pr = r.prods.slice().sort(function (a, b) { return (S.prod.indexOf(b) >= 0) - (S.prod.indexOf(a) >= 0); });
      var nm = function (z) { var s = S.d && S.d.subs[z]; return s ? s.n.replace(/ \(.*\)$/, "") : z; };
      return (gl.length ? gl.slice(0, 2).join(", ") + (gl.length > 2 ? " +" + (gl.length - 2) : "") : "") + (pr.length ? " · " + pr.slice(0, 3).map(nm).join(", ") + (pr.length > 3 ? " +" + (pr.length - 3) : "") : "");
    }
    function prHtml(t) { var m = t.match(/^(\$[\d,.]+)(\/\w+)?(.*)$/); return m ? "<b>" + esc(m[1]) + "</b>" + (m[2] ? "<small>" + esc(m[2]) + "</small>" : "") + esc(m[3] || "") : esc(t); }
    function sorted(list) {
      var by = { price: function (a, b) { return (a.from || 9e9) - (b.from || 9e9); }, score: function (a, b) { return (b.score / b.max) - (a.score / a.max) || (a.from || 9e9) - (b.from || 9e9); }, name: function (a, b) { return a.n.localeCompare(b.n); } }[S.sort] ||
        function (a, b) { return (!!b.out - !!a.out) || (b.score / b.max) - (a.score / a.max) || (a.from || 9e9) - (b.from || 9e9); };
      return list.slice().sort(by);
    }
    function url() {
      var q = new URLSearchParams(); if (S.goal) q.set("goal", S.goal); if (S.prod.length) q.set("product", S.prod.join(",")); if (S.states.length) q.set("state", S.states.join(",").toLowerCase());
      if (S.score) q.set("score", S.score); if (S.noletter) q.set("letters", "none"); if (S.shops && MODE === "all") q.set("shops", "1"); if (S.q) q.set("q", S.q); if (S.sort) q.set("sort", S.sort);
      var qs = decodeURIComponent(q.toString()); try { history.replaceState(null, "", location.pathname + (qs ? "?" + qs : "") + location.hash); } catch (e) {}
    }
    function draw() {
      side(); url();
      var all = sorted(S.rows.filter(function (r) { return hit(r); })), cl = all.filter(function (r) { return MODE === "shops" ? r.shop : !r.shop; }), sh = MODE === "all" ? all.filter(function (r) { return r.shop; }) : [];
      var head = '<div class="pt-row pt-head sl-row" role="row"><div class="pt-c" role="columnheader">Seller</div><div class="pt-c" role="columnheader">Is the seller legit?</div><div class="pt-c" role="columnheader">From</div><div class="pt-c" role="columnheader">' + paidLabel() + "</div></div>";
      var shown = cl.slice(0, S.lim);
      var body = shown.map(function (r, i) { return row(r) + (MODE === "shops" && i === 4 ? alt() : ""); }).join("");
      if (S.shops && sh.length) body += '<div class="pt-band pt-band-lab"><strong>Lab research shops</strong> <small>(sold for lab use only, not for people; we don\'t link to them)</small></div>' + sh.slice(0, Math.max(0, S.lim - shown.length) || 25).map(row).join("");
      if (!cl.length && !(S.shops && sh.length)) body = '<div class="pt-empty"><p><strong>No seller matches.</strong> ' + (S.states.length ? "Remove a state or a filter to see more." : "Try another word, or clear the filters.") + "</p></div>";
      tb.innerHTML = head + body;
      $("#sl-count").textContent = cl.length + (cl.length === 1 ? " seller" : " sellers") + " shown";
      var more = $(".sl-more", sec), left = cl.length - shown.length;
      more.hidden = left <= 0; more.textContent = "Show more";
    }
    $(".sl-more", sec).addEventListener("click", function () { S.lim += 25; draw(); });
    var tmr; $("#sl-q").addEventListener("input", function () { var v = this.value; clearTimeout(tmr); tmr = setTimeout(function () { S.q = v.trim(); S.lim = 25; draw(); }, 150); });
    $("#sl-sort").addEventListener("change", function () { S.sort = this.value; draw(); });
    $(".pt-sidebtn", sec).addEventListener("click", function () { var sd = $(".pt-side", sec), o = !sd.classList.contains("open"); sd.classList.toggle("open", o); this.setAttribute("aria-expanded", o); });
  }
  /* ---------- 6. Sources list: publisher, title, date and a short address instead of a raw link ---------- */
  function initSources() {
    $$("ol.sources").forEach(function (ol) {
      if (ol.dataset.pv) return; ol.dataset.pv = "1"; ol.classList.add("pv-src"); ol.removeAttribute("style");
      $$(":scope > li", ol).forEach(function (li, i) {
        var a = li.querySelector("a[href^='http']"), url = a ? a.getAttribute("href") : "", txt = li.textContent.replace(/\s+/g, " ").trim();
        if (!url) { var m = txt.match(/(https?:\/\/\S+)\s*$/); if (m) url = m[1]; }
        var left = url ? txt.slice(0, txt.lastIndexOf(url)).replace(/[:\s]+$/, "") : txt;
        var dm = left.match(/,\s*([A-Z][a-z]{2,8}\.? \d{1,2}, \d{4})$/), date = dm ? dm[1] : "";
        if (dm) left = left.slice(0, dm.index);
        var c = left.indexOf(", "), pub = c > 0 ? left.slice(0, c) : left, title = c > 0 ? left.slice(c + 2) : ""; if (/^\s*source\s*$/i.test(pub) && url) pub = url.replace(/^https?:\/\/(www\.)?/, "").split("/")[0];
        var short = url.replace(/^https?:\/\/(www\.)?/, "").replace(/\/$/, ""); if (short.length > 42) short = short.slice(0, 40) + "…";
        var n = li.getAttribute("value") || String(i + 1);
        var link = !url ? "" : a ? '<a href="' + esc(url) + '" rel="' + esc(a.getAttribute("rel") || "nofollow") + ' noopener" target="_blank" title="' + esc(url) + '">' + esc(short) + '<span aria-hidden="true"> ↗</span></a>'
          : '<span class="src-u" title="' + esc(url) + '">' + esc(short) + "</span>";
        li.innerHTML = '<span class="src-n" aria-hidden="true">' + esc(n) + '</span><div class="src-b"><p class="src-t"><b>' + esc(pub) + "</b>" + (title ? '<span class="src-dot" aria-hidden="true">·</span>' + esc(title) : "") + '</p><p class="src-m">' + (date ? "<span>" + esc(date) + "</span>" : "") + link + "</p></div>";
      });
    });
  }
  /* ---------- 7. "Legal option" lines under a research-only option: text on the left, button on the right ---------- */
  function initLegal() {
    $$("p.opt-legal").forEach(function (p) {
      if (p.dataset.pv) return; p.dataset.pv = "1";
      var act = p.querySelector(".pick-act"), t = document.createElement("span"); t.className = "ol-txt";
      Array.prototype.slice.call(p.childNodes).forEach(function (n) { if (n !== act) t.appendChild(n); });
      p.insertBefore(t, act || null);
    });
  }
