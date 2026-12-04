
/* Home: the goal is question 1 (replaces the body figure). Card answers press the
   matching .goal-item, so the quiz, prices and lists work as before. */
(function () {
  var root = document.getElementById("goals");
  if (!root || !root.classList.contains("gs")) return;
  window.PV_GS = true;
  var skip = false;
  try { skip = location.hash === "#quiz" && !!new URLSearchParams(location.search).get("goal"); } catch (e) {}
  function txt(el) { return el ? el.textContent.trim() : ""; }
  function name(b) { return b.firstElementChild.firstChild.textContent.trim(); }
  function build() {
    var quiz = root.querySelector(".pv-quiz"), items = [].slice.call(root.querySelectorAll(".goal-item"));
    if (!quiz || !items.length || !quiz.querySelector(".pv-qmeta")) return false;
    var total = (quiz.querySelector(".pv-qmeta span") || {}).textContent || ""; var m = total.match(/of (\d+)/);
    var card = document.createElement("div"); card.className = "gs-card"; card.id = "goal-q";
    card.innerHTML = '<div class="gs-bar" aria-hidden="true"><i></i></div><p class="gs-eb">Question 1</p>' +
      '<h2 class="gs-h" id="gs-h">What do you want help with?</h2>' +
      '<p class="gs-sub">Pick one. Then a few short questions, and your answers pick the products, with real prices.</p>' +
      '<div class="gs-grid" role="group" aria-labelledby="gs-h">' + items.map(function (b) {
        return '<button type="button" class="gs-opt" data-goal="' + b.dataset.goal + '"><img class="gs-ic" src="/assets/gen/icon-' + b.dataset.goal + '.webp?v=g5" alt="" width="40" height="40" loading="lazy"><span class="gs-tx"><span class="gs-nm">' + name(b) + '</span></span></button>';
      }).join("") + "</div>";
    quiz.parentNode.insertBefore(card, quiz);
    var chip = document.createElement("p"); chip.className = "gs-chip";
    quiz.parentNode.insertBefore(chip, quiz);
    function label() { var b = root.querySelector('.goal-item[aria-pressed="true"]'); return b ? name(b) : ""; }
    function showQuiz(focus) {
      root.classList.remove("gs-ask");
      chip.innerHTML = 'Goal: <b>' + label() + '</b> <button type="button" class="gs-change">Change</button>';
      if (focus) {
        var t = chip.getBoundingClientRect().top; if (t < 64 || t > innerHeight * 0.5) chip.scrollIntoView({ block: "start", behavior: "smooth" });
        var f = quiz.querySelector(".pv-opt"); if (f) f.focus({ preventScroll: true });
      }
    }
    function ask() {
      root.classList.add("gs-ask");
      var t = card.getBoundingClientRect().top; if (t < 64) card.scrollIntoView({ block: "start", behavior: "smooth" });
      var f = card.querySelector('.gs-opt[data-goal="' + ((root.querySelector('.goal-item[aria-pressed="true"]') || {}).dataset || {}).goal + '"]') || card.querySelector(".gs-opt"); if (f) f.focus({ preventScroll: true });
    }
    card.addEventListener("click", function (e) {
      var o = e.target.closest(".gs-opt"); if (!o) return;
      var b = root.querySelector('.goal-item[data-goal="' + o.dataset.goal + '"]');
      if (b && b.getAttribute("aria-pressed") !== "true") b.click();
      setTimeout(function () { showQuiz(true); }, 30);
    });
    chip.addEventListener("click", function (e) { if (e.target.closest(".gs-change")) ask(); });
    if (skip) showQuiz(false); else root.classList.add("gs-ask");
    return true;
  }
  var t = 0;
  (function go() { if (!build() && t++ < 80) setTimeout(go, 50); })();
})();
