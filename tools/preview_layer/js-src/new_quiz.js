  /* ---------- 2. Quiz: a proven fact for every answer, then your answers and three products (26 Nov 2026) ---------- */
  var low = function (a) { return a.charAt(0).toLowerCase() + a.slice(1); };
  var map = function (m) { return function (a) { return m[a]; }; };
  var DATA = null, dataP = null;
  function loadData() {
    if (!dataP) dataP = fetch(window.PV_GOAL || document.body.getAttribute("data-pt") === "seller" ? "/assets/pv-table.json" : "assets/pv-table.json").then(function (r) { if (!r.ok) throw 0; return r.json(); })
      .catch(function () { return fetch("/assets/pv-table.json").then(function (r) { return r.json(); }); })
      .then(function (d) { DATA = d; return d; });
    return dataP;
  }
  /* sources: [label, url] */
  var SRC = {
    SP: ["StatPearls (NIH)", "https://www.ncbi.nlm.nih.gov/books/NBK430924/"],
    MP: ["MedlinePlus (NIH)", "https://medlineplus.gov/genetics/condition/androgenetic-alopecia/"],
    Y30: ["Mu et al., 2021", "https://pmc.ncbi.nlm.nih.gov/articles/PMC8487794/"],
    AAD: ["American Academy of Dermatology", "https://www.aad.org/public/diseases/hair-loss/insider/shedding"],
    PIL: ["Propecia patient leaflet", "https://www.medicines.org.uk/emc/product/2194/pil"],
    PIL2: ["Propecia patient leaflet (SAHPRA)", "https://pi-pil-repository.sahpra.org.za/wp-content/uploads/2024/01/Propecia-Tabs-EN-PIL_2018-10-31-Rev-02.pdf"],
    FIN: ["Review of finasteride trials (1999)", "https://pubmed.ncbi.nlm.nih.gov/9951956/"],
    SMOKE: ["Archives of Dermatology, 2007", "https://doi.org/10.1001/archderm.143.11.1401"],
    MIN: ["Mayo Clinic", "https://www.mayoclinic.org/drugs-supplements/minoxidil-topical-route/precautions/drg-20068750"],
    SUN: ["Annals of Internal Medicine, 2013", "https://pubmed.ncbi.nlm.nih.gov/23732711/"],
    UV: ["Flament et al., 2013", "https://pubmed.ncbi.nlm.nih.gov/24101874/"],
    MENO: ["British Skin Foundation", "https://www.britishskinfoundation.org.uk/resources/the-impact-of-the-menopause-on-your-skin"],
    TWINS: ["Plastic and Reconstructive Surgery, 2013", "https://www.plasticsurgery.org/news/press-releases/face-it-twins-who-smoke-look-older-says-study-in-plastic-and-reconstructive-surgery"],
    RET: ["Harvard Health", "https://www.health.harvard.edu/staying-healthy/do-retinoids-really-reduce-wrinkles"],
    RET2: ["UNC Health", "https://healthtalk.unchealthcare.org/frequently-asked-questions-about-retinoids/"],
    RET3: ["GoodRx", "https://www.goodrx.com/retin-a/how-long-does-it-take-for-retin-a-to-work"],
    W510: ["health.gov (U.S. HHS)", "https://odphp.health.gov/myhealthfinder/health-conditions/diabetes/watch-your-weight"],
    TRI: ["Weill Cornell Medicine, 2025", "https://news.weill.cornell.edu/news/2025/05/head-to-head-trial-compares-weight-loss-drugs"],
    REG: ["Diabetes, Obesity and Metabolism, 2022", "https://pubmed.ncbi.nlm.nih.gov/35441470/"],
    META: ["Science, 2021 (Duke University)", "https://today.duke.edu/2021/08/metabolism-changes-age-just-not-when-you-might-think"],
    LEAN: ["STEP 1 and SUSTAIN 8 body scans", "https://www.drugdiscoverytrends.com/glp-1-impact-lean-mass/"],
    FOUND: ["Healio, April 2026", "https://www.healio.com/news/endocrinology/20260401/fda-approves-orforglipron-an-oral-glp1-for-adults-with-obesity"],
    WEG: ["Wegovy label (FDA)", "https://www.accessdata.fda.gov/drugsatfda_docs/label/2026/215256Orig1s029,%20218316Orig1s005lbl.pdf"],
    SARC: ["Harvard Health", "https://www.health.harvard.edu/healthy-aging-and-longevity/a-guide-to-combatting-sarcopenia-and-preserving-muscle-mass-as-you-get-older"],
    WH: ["womenshealth.gov", "https://womenshealth.gov/sarcopenia"],
    PROT: ["British Journal of Sports Medicine, 2018", "https://pmc.ncbi.nlm.nih.gov/articles/PMC5867436/"],
    PROTW: ["McMaster University", "https://news.mcmaster.ca/how-to-build-whey-more-muscle/"],
    CDC: ["CDC", "https://www.cdc.gov/physical-activity-basics/guidelines/adults.html"],
    TDEC: ["Reviews in Urology, 2003", "https://pmc.ncbi.nlm.nih.gov/articles/PMC1502324/"],
    TLOW: ["J Clin Endocrinol Metab, 2001", "https://academic.oup.com/jcem/article/86/2/724/2849467"],
    WADA: ["WADA Prohibited List", "https://rm.coe.int/1680b2f847"],
    ED: ["Massachusetts Male Aging Study, 1994", "https://pubmed.ncbi.nlm.nih.gov/8254833/"],
    SLEEP: ["CDC", "https://archive.cdc.gov/www_cdc_gov/media/releases/2016/p0215-enough-sleep.html"],
    FDASUP: ["FDA", "https://www.fda.gov/food/dietary-supplements"],
    LET: ["Our FDA warning letters page", "/fda-warning-letters/"],
    OUR: ["Our price checks, Nov 21, 2026", "#where"],
    FPA: ["Dermatologic Surgery, 2001", "https://pubmed.ncbi.nlm.nih.gov/11231244/"],
    HW: ["Androgenetic alopecia study, 2025 (NIH All of Us)", "https://pmc.ncbi.nlm.nih.gov/articles/PMC11867384/"],
    LIFE: ["CDC, Mortality in the United States, 2024", "https://www.cdc.gov/nchs/products/databriefs/db548.htm"],
    ARTH: ["CDC arthritis statistics", "https://www.cdc.gov/arthritis/data_statistics/arthritis-related-stats.htm"],
    ARTHS: ["CDC MMWR, 2023", "https://www.cdc.gov/mmwr/volumes/72/wr/mm7241a1.htm"],
    GHAGE: ["J Clin Endocrinol Metab, 1996", "https://pubmed.ncbi.nlm.nih.gov/8636250/"],
    INS: ["Sleep Foundation", "https://www.sleepfoundation.org/insomnia/insomnia-you/insomnia-women"],
    FPHL: ["Female pattern hair loss review, 2014 (Norwood data)", "https://pmc.ncbi.nlm.nih.gov/articles/PMC4000932/"],
    MLPMIN: ["MedlinePlus (NIH)", "https://medlineplus.gov/druginfo/meds/a689003.html"],
    PRES: ["Obstetrics & Gynecology, 2008 (PRESIDE)", "https://pubmed.ncbi.nlm.nih.gov/18978095/"],
    ZUM: ["J Clin Endocrinol Metab, 1995", "https://pubmed.ncbi.nlm.nih.gov/7714119/"],
    HIM: ["HIM study, Int J Clin Pract, 2006", "https://pmc.ncbi.nlm.nih.gov/articles/PMC1569444/"],
    FSMOKE: ["American Society of Plastic Surgeons, 2011", "https://www.globenewswire.com/news-release/2011/09/21/456869/15925/en/Marital-Status-Smoking-Heavy-Drinking-Increase-Risk-of-Hair-Loss-for-Women.html"]
  };
  /* a fact: n = the figure that leads (may be empty), t = one plain sentence, s = source */
  function F(n, t, s) { return { n: n, t: t, s: s }; }

  /* our own numbers, from the same file as the table */
  function goalSubs(g) { var x = DATA ? DATA.goals.filter(function (z) { return z.g === g; })[0] : null; return x ? x.s : []; }
  function goalPlans(g) {
    var out = [], seen = {};
    goalSubs(g).forEach(function (k) { var s = DATA.subs[k]; if (!s) return; s.r.forEach(function (r) { if (r.k !== "clinic" || !r.p) return; var id = r.sl + "|" + r.it; if (seen[id]) return; seen[id] = 1; out.push(r); }); });
    return out.sort(function (a, b) { return a.p - b.p; });
  }
  function uniqN(rows) { var s = {}; rows.forEach(function (r) { s[r.sl] = 1; }); return Object.keys(s).length; }
  function cheapestIn(subs, rgs) {
    var best = null; subs.forEach(function (k) { var s = DATA && DATA.subs[k]; if (!s) return; s.r.forEach(function (r) { if (r.k === "clinic" && r.p && rgs.indexOf(r.rg) >= 0 && (!best || r.p < best.p)) best = r; }); });
    return best;
  }
  var LBL = function (st) { return st.label.toLowerCase(); };
  function fBudget(a, st) {
    if (!DATA) return F("", "We check every plan against your budget on the results screen.", SRC.OUR);
    var all = goalPlans(st.goal); if (!all.length) return F("0", "online clinics we checked sell a " + LBL(st) + " treatment, so there is no price to compare. Talk to a doctor first.", SRC.OUR);
    var under = a === "Under $50", m = { "Under $50": 50, "$50–$100": 100, "$100–$250": 250 }[a];
    var fit = all.filter(function (r) { return under ? r.p < 50 : r.p <= m; }), c = all[0];
    if (!m) return F("All " + all.length, LBL(st) + " plans we priced fit your budget. They run from " + c.pd + " to " + all[all.length - 1].pd + ".", SRC.OUR);
    return F(fit.length + " of " + all.length, LBL(st) + " plans we priced cost " + (under ? "under $50" : "$" + m + " or less") + " a month. Cheapest: " + c.pd + " at " + c.n + ".", SRC.OUR);
  }
  function fRx(a, st) {
    if (a === "No, only without a prescription") {
      if (st.goal === "hair") return F("2", "hair loss medicines are proven in large trials. Minoxidil needs no prescription; finasteride does.", SRC.FIN);
      if (st.goal === "weight-loss") return F("1", "weight-loss medicine is sold without a prescription: orlistat (Alli). Every shot and pill here needs one.", SRC.OUR);
      var nr = DATA ? goalPlans(st.goal).length : 0;
      return nr ? F(String(nr), LBL(st) + " plans we priced at online clinics, and each one needs a prescription. Each card says what it is.", SRC.OUR)
        : F("0", "online clinics we checked sell a " + LBL(st) + " treatment without a prescription.", SRC.OUR);
    }
    var pl = DATA ? goalPlans(st.goal) : [];
    if (!pl.length) return F("0", "online clinics we checked sell a " + LBL(st) + " treatment yet, so a doctor visit is the way in.", SRC.OUR);
    return F(String(uniqN(pl)), "online clinics we checked treat " + LBL(st) + ". Cheapest plan: " + pl[0].pd + " at " + pl[0].n + ".", SRC.OUR);
  }
  function fForm(a, st) {
    if (!DATA) return F("", "Any form works, so the table below shows them all, cheapest first.", SRC.OUR);
    if (!goalPlans(st.goal).length) return F("0", "online clinics we checked sell a " + LBL(st) + " treatment yet. What exists is sold for lab use only.", SRC.OUR);
    if (a === "No preference") return F(String(goalPlans(st.goal).length), LBL(st) + " plans we priced, in every form. The table shows them all, cheapest first.", SRC.OUR);
    var all = goalPlans(st.goal), re = a === "Pill" ? /tablet|capsule|oral|pill|troche/i : a === "Injection" ? /inject|vial|pen|shot/i : /topical|cream|serum|solution|spray|foam|nasal/i;
    var n = all.filter(function (r) { return re.test((r.d || "") + " " + r.it); }).length;
    return F(n + " of " + all.length, LBL(st) + " plans we priced come as " + (a === "Pill" ? "a pill." : a === "Injection" ? "an injection." : "a cream, serum or spray."), SRC.OUR);
  }
  var AGEO = ["Under 25", "25–34", "35–44", "45–54", "55–64", "65 or older"];
  var AGETXT = { "Under 25": "under 25", "25–34": "25 to 34", "35–44": "35 to 44", "45–54": "45 to 54", "55–64": "55 to 64", "65 or older": "65 or older" };
  var ageN = function (a) { return AGEO.indexOf(a); };
  function AGE(f) { return { k: "age", l: "Age", q: "How old are you?", o: AGEO, f: f }; }
  /* need = the products we pick differ by sex, so there is no "prefer not to say" */
  function SEX(f, h, need) { return { k: "sex", l: "Sex", q: "Are you male or female?", h: h || (need ? "We ask because the right products are different for men and women." : "Some options are approved for one sex only."), o: need ? ["Male", "Female"] : ["Male", "Female", "Prefer not to say"], f: f }; }
  var RX = { k: "rx", l: "Prescription", q: "Are you open to a prescription from an online doctor?", h: "Most proven options need one. A licensed doctor reviews your answers online.", o: ["Yes", "Maybe, if it is cheaper", "No, only without a prescription"],
    say: map({ "Yes": "You are open to an online doctor.", "Maybe, if it is cheaper": "You would take a prescription if it costs less.", "No, only without a prescription": "You want something without a prescription." }), f: fRx };
  var BUDGET = { k: "budget", l: "Budget", q: "What can you spend per month?", o: ["Under $50", "$50–$100", "$100–$250", "More than $250"], say: function (a) { return "Your budget is " + low(a) + " a month."; }, f: fBudget };
  var FORM = { k: "form", l: "Form", q: "How would you take it?", o: ["Pill", "Cream, serum or spray", "Injection", "No preference"],
    say: map({ "Pill": "You would take a pill.", "Cream, serum or spray": "You prefer a cream, serum or spray.", "Injection": "You are fine with injections.", "No preference": "Any form works for you." }), f: fForm };
  var DUR = { k: "dur", l: "How long", q: "How long has it been going on?", o: ["Less than 6 months", "6–12 months", "1–3 years", "More than 3 years"] };
  var DURTXT = { "Less than 6 months": "for less than 6 months", "6–12 months": "for 6 to 12 months", "1–3 years": "for 1 to 3 years", "More than 3 years": "for more than 3 years" };
  var SMOKE = function (f) { return { k: "smoke", l: "Smoking", q: "Do you smoke?", o: ["Yes", "Sometimes", "No"], say: map({ "Yes": "You smoke.", "Sometimes": "You smoke now and then.", "No": "You don't smoke." }), f: f }; };

  var HAIRMAIN = {
    now: map({ "Thinning all over": "your hair is thinning all over", "Receding hairline": "your hairline is receding", "Bald spot on the crown": "you have a bald spot on the crown", "Mostly bald": "you are mostly bald", "Shedding more than usual": "you shed more hair than usual" }),
    past: map({ "Thinning all over": "Your hair has been thinning all over", "Receding hairline": "Your hairline has been receding", "Bald spot on the crown": "You have had a bald spot on the crown", "Mostly bald": "You have been mostly bald", "Shedding more than usual": "You have been shedding more hair than usual" })
  };
  var Q = {
    hair: [
      { k: "main", l: "Your hair", q: "What is happening with your hair?", o: ["Thinning all over", "Receding hairline", "Bald spot on the crown", "Mostly bald", "Shedding more than usual"], now: HAIRMAIN.now, past: HAIRMAIN.past,
        f: function (a, st) {
          if (a === "Shedding more than usual") return F("6–9 months", "is how long sudden shedding usually lasts. It tends to follow an illness, surgery, stress or a birth, and stops on its own.", SRC.AAD);
          if (a !== "Shedding more than usual" && st && st.v && st.v("sex") === "Female") return F("19%", "of about 1,000 women in a U.S. study had pattern hair loss. It often starts in the late 20s and peaks after 50.", SRC.FPHL);
          if (a === "Mostly bald") return F("9–12 months", "is how fast regrown hair falls out again if you stop finasteride. Hair gone for years may not return; treatment protects what is left.", SRC.PIL);
          return F("1 in 2", "men have pattern hair loss by 50 (studies of white men). It is the most common kind.", SRC.SP);
        } },
      { k: "dur", l: "How long", q: DUR.q, o: DUR.o, f: function (a, st) {
          var early = a === "Less than 6 months" || a === "6–12 months";
          if (st && st.v && st.v("sex") === "Female") return early ? F("4 months", "of daily minoxidil is the least before you can judge it, so starting early pays off.", SRC.MLPMIN)
            : F("4 months", "of daily minoxidil is the least before you can judge it. Hair lost years ago may not grow back.", SRC.MLPMIN);
          if (early) return F("3–6 months", "before finasteride shows its full effect, so starting early pays off.", SRC.PIL);
          return F("3–6 months", "before finasteride shows its full effect. Hair lost years ago may not grow back, but treatment keeps what you have.", SRC.PIL);
        } },
      SEX(function (a) {
        if (a === "Male") return F("83%", "of men on finasteride had no further hair loss after 2 years. On a dummy pill, 28%.", SRC.FIN);
        if (a === "Female") return F("0", "finasteride uses are approved for women. Minoxidil is the drug women use.", SRC.PIL);
        return F("1 of 2", "proven hair loss medicines, finasteride, is for men only, so we show options that work for everyone.", SRC.PIL);
      }, "We ask because finasteride is approved for men only.", true),
      AGE(function (a, st) {
        var n = ageN(a), fem = st.v("sex") === "Female";
        if (n === 0) return fem ? F("3%", "of women in their 20s have pattern hair loss. By their 70s and 80s, 29% do.", SRC.FPHL) : F("30%", "of men have pattern hair loss by 30 (study of white men). It can start in the teens.", SRC.Y30);
        if (fem && n === 5) return F("29%", "of women aged 70 to 89 had pattern hair loss in a U.S. study, up from 3% in their 20s.", SRC.FPHL);
        if (fem && n >= 3) return F("After 50", "is when pattern hair loss in women peaks, in a U.S. study of about 1,000 women.", SRC.FPHL);
        if (fem) return F("Up to 50%", "of women get pattern hair loss by 70. In women it often starts in the late 20s.", SRC.HW);
        if (n === 1) return F("30%", "of men have pattern hair loss by 30 (study of white men).", SRC.Y30);
        if (n <= 3) return F("50%", "of men have pattern hair loss by 50 (studies of white men).", SRC.SP);
        return F("80%", "of men have pattern hair loss by 70 (studies of white men).", SRC.SP);
      }),
      SMOKE(function (a, st) {
        if (st && st.v && st.v("sex") === "Female") return a === "No" ? F("84", "female identical twins were studied: heavy smoking added hair loss at the temples. You avoid that risk.", SRC.FSMOKE)
          : F("84", "female identical twins were studied: heavy smoking added hair loss at the temples.", SRC.FSMOKE);
        if (a === "Yes") return F("2×", "the odds of moderate or severe hair loss in men who smoke 20 or more cigarettes a day. Study of 740 men.", SRC.SMOKE);
        if (a === "Sometimes") return F("1.8×", "the odds of moderate or severe hair loss in men who smoke or used to. Study of 740 men.", SRC.SMOKE);
        return F("2×", "the odds of severe hair loss in heavy smokers, in a study of 740 men. You avoid that risk.", SRC.SMOKE);
      }),
      { k: "tried", l: "Tried", q: "What have you tried already?", o: ["Minoxidil", "Finasteride", "Serums or shampoos", "Nothing yet"], say: function (a) { return a === "Nothing yet" ? "You haven't tried anything yet." : "You have tried " + low(a) + "."; },
        f: function (a, st) {
          if (a === "Finasteride" && st && st.v && st.v("sex") === "Female") return F("Up to 50%", "of women get pattern hair loss by 70, so you are far from alone.", SRC.HW);
          if (a === "Minoxidil") return F("4+ months", "of daily use before minoxidil shows. Stop, and most new hair is lost within a few months.", SRC.MLPMIN);
          if (a === "Finasteride") return F("3+ months", "of daily use before finasteride shows. It keeps working only as long as you take it.", SRC.PIL2);
          if (a === "Serums or shampoos") return F("2", "medicines have passed large trials for pattern hair loss: finasteride and minoxidil.", SRC.FIN);
          return F("4 months to 1 year", "of daily minoxidil before you see any effect. It works only while you use it.", SRC.MLPMIN);
        } },
      RX, BUDGET
    ],
    skin: [
      { k: "main", l: "Your skin", q: "What bothers you most about your skin?", o: ["Fine lines and wrinkles", "Sagging skin", "Dark spots", "Acne scars", "Dull or dry skin"],
        now: function (a) { return low(a) + " bother you most"; }, line: function (a) { return a + " bother you most."; },
        f: function (a) {
          if (a === "Fine lines and wrinkles") return F("80%", "of visible facial aging came from the sun in a study of 298 women, wrinkles included.", SRC.UV);
          if (a === "Sagging skin") return F("80%", "of visible facial aging comes from the sun, but sagging is driven mostly by age. Study of 298 women.", SRC.UV);
          if (a === "Dark spots") return F("80%", "of visible facial aging comes from the sun, and dark spots most of all. Study of 298 women.", SRC.UV);
          if (a === "Acne scars") return F("3–6 months", "for a retinoid cream to fade marks left by acne.", SRC.RET2);
          return F("24%", "less skin aging in people who wore sunscreen every day for 4.5 years.", SRC.SUN);
        } },
      AGE(function (a) {
        var n = ageN(a);
        if (n <= 2) return F("24%", "less skin aging after 4.5 years of daily sunscreen. Starting young counts.", SRC.SUN);
        if (n === 3) return F("24%", "less skin aging after 4.5 years of daily sunscreen. It worked for middle-aged adults too.", SRC.SUN);
        return F("6–12 months", "for a retinoid to give its best results. Wrinkles start to soften at 3 to 6.", SRC.RET);
      }),
      SEX(function (a, st) {
        if (a === "Female") return ageN(st.v("age")) >= 3 ? F("30%", "of skin collagen is lost in the first 5 years after menopause. After that, about 2% a year.", SRC.MENO)
          : F("30%", "of skin collagen is lost in the 5 years after menopause, so protecting it early pays off.", SRC.MENO);
        return F("24%", "less skin aging after 4.5 years of daily sunscreen, in men and women alike.", SRC.SUN);
      }),
      SMOKE(function (a) {
        if (a === "No") return F("5+ years", "of smoking was enough to make one identical twin look older than the other. You skip that risk.", SRC.TWINS);
        return F("5+ years", "of extra smoking gave identical twins more wrinkles, eye bags and sagging jowls than their twin.", SRC.TWINS);
      }),
      { k: "sun", l: "Sunscreen", q: "How often do you wear sunscreen?", o: ["Every day", "Sometimes", "Rarely or never"], say: map({ "Every day": "You wear sunscreen every day.", "Sometimes": "You wear sunscreen sometimes.", "Rarely or never": "You rarely wear sunscreen." }),
        f: function (a) {
          if (a === "Every day") return F("0", "detectable increase in skin aging over 4.5 years for people who wore sunscreen daily.", SRC.SUN);
          return F("24%", "less skin aging for people who wore it daily instead of now and then, over 4.5 years.", SRC.SUN);
        } },
      { k: "type", l: "Skin type", q: "What is your skin type?", o: ["Dry", "Oily", "Combination", "Sensitive", "Not sure"], say: function (a) { return a === "Not sure" ? "You are not sure of your skin type." : "Your skin is " + low(a) + "."; },
        f: function (a) {
          if (a === "Oily" || a === "Combination") return F("6–12 weeks", "for tretinoin to clear acne. Wrinkles take 3 to 6 months.", SRC.RET3);
          return F("Every other day", "is how doctors often start retinoids, because they can sting and dry the skin at first.", SRC.RET);
        } },
      { k: "retinoid", l: "Retinoid", q: "Have you used a retinoid (retinol or tretinoin)?", o: ["Yes, now", "Yes, in the past", "No"], say: map({ "Yes, now": "You use a retinoid now.", "Yes, in the past": "You have used a retinoid before.", "No": "You have never used a retinoid." }),
        f: function (a) {
          if (a === "Yes, now") return F("6–12 months", "for a retinoid's best results. Wrinkles start to soften at 3 to 6.", SRC.RET);
          if (a === "Yes, in the past") return F("6–12 months", "is when retinoids give their best results. Retinol is the gentle one; tretinoin, on prescription, does more.", SRC.RET);
          return F("3–6 months", "of regular use before retinoids smooth wrinkles. The best results take 6 to 12 months.", SRC.RET);
        } },
      BUDGET
    ],
    "weight-loss": [
      { k: "main", l: "Goal", q: "How much weight do you want to lose?", o: ["Under 15 lb", "15–30 lb", "30–60 lb", "More than 60 lb"],
        now: function (a) { return "you want to lose " + low(a); }, line: function (a) { return "You want to lose " + low(a) + "."; },
        f: function (a) {
          if (a === "Under 15 lb" || a === "15–30 lb") return F("5–10%", "weight loss can lower blood pressure and blood sugar. At 200 lb, that is 10 to 20 lb.", SRC.W510);
          return F("20.9%", "average weight loss on tirzepatide after 72 weeks in trials. Semaglutide: 14.9% at 68 weeks.", SRC.TRI);
        } },
      SEX(function (a) {
        if (a === "Female") return F("2 months", "before a planned pregnancy is when the Wegovy label says to stop.", SRC.WEG);
        return F("39%", "of the weight lost on semaglutide was lean mass, muscle included, in trial body scans. Lifting weights helps keep it.", SRC.LEAN);
      }),
      AGE(function (a) {
        var n = ageN(a);
        if (n === 0) return F("3%", "a year is how much metabolism slows until your 20s. Then it holds steady.", SRC.META);
        if (n === 5) return F("0.7%", "a year is how much metabolism slows after 60.", SRC.META);
        return F("20 to 60", "is the age span where metabolism holds steady. Midlife weight gain has other causes.", SRC.META);
      }),
      { k: "glp", l: "GLP-1", q: "Have you used a GLP-1 like Wegovy, Ozempic or Zepbound?", o: ["Yes, now", "Yes, in the past", "No"], say: map({ "Yes, now": "You are on a GLP-1 now.", "Yes, in the past": "You have used a GLP-1 before.", "No": "You have never used a GLP-1." }),
        f: function (a) {
          if (a === "No") return F("20% vs 14%", "weight loss on tirzepatide against semaglutide, head to head, after 72 weeks.", SRC.TRI);
          return F("2/3", "of the lost weight came back within a year after people stopped semaglutide.", SRC.REG);
        } },
      { k: "ins", l: "Insurance", q: "Would insurance cover it?", h: "Brand-name GLP-1s cost far less with coverage.", o: ["Yes", "No", "Not sure"], say: map({ "Yes": "Your insurance would cover it.", "No": "You would pay without insurance.", "Not sure": "You are not sure about insurance." }),
        f: function () {
          var c = cheapestIn(["semaglutide", "tirzepatide"], ["compounded"]), b = cheapestIn(["semaglutide", "tirzepatide", "orforglipron"], ["fda_approved"]);
          return F(c ? c.pd : "$49/mo", "is the cheapest pharmacy-made shot we found without insurance. FDA-approved brands start at " + (b ? b.pd : "$248/mo") + ".", SRC.OUR);
        } },
      { k: "form", l: "Form", q: "Pill or weekly injection?", o: ["Pill", "Weekly injection", "No preference"], say: map({ "Pill": "You prefer a pill.", "Weekly injection": "A weekly injection is fine for you.", "No preference": "Pill or injection, either works for you." }),
        f: function (a) {
          if (a === "Pill") return F("12.4%", "average loss on Foundayo, the daily pill approved in April 2026 (highest dose, 72 weeks). No food or water rules.", SRC.FOUND);
          if (a === "Weekly injection") return F("20.9%", "average loss on weekly tirzepatide shots after 72 weeks.", SRC.TRI);
          return F("20.9% vs 12.4%", "average loss on tirzepatide shots against the newest pill. Shots still lose more.", SRC.TRI);
        } },
      RX, BUDGET
    ],
    muscle: [
      { k: "main", l: "Goal", q: "What is your main goal?", o: ["Build muscle", "Keep muscle as I age", "Recover faster between workouts", "Lose fat, keep muscle"],
        now: function (a) { return "you want to " + low(a).replace(" I ", " you "); }, line: function (a) { return "You want to " + low(a).replace(" I ", " you ") + "."; },
        f: function (a) {
          if (a === "Build muscle") return F("1.6 g", "of protein per kg of body weight a day is where the gains stopped, across 49 trials.", SRC.PROT);
          if (a === "Keep muscle as I age") return F("3–5%", "of muscle is lost every decade after 30. Lifting slows it.", SRC.SARC);
          if (a === "Recover faster between workouts") return F("1.6 g", "of protein per kg a day helps muscles adapt to training. More adds nothing.", SRC.PROT);
          return F("2 days", "a week of strength training helps you keep muscle while you lose weight.", SRC.W510);
        } },
      { k: "train", l: "Training", q: "How often do you train?", o: ["Not yet", "1–2 times a week", "3–4 times a week", "5 or more times a week"], say: function (a) { return a === "Not yet" ? "You don't train yet." : "You train " + a + "."; },
        f: function (a) {
          if (a === "Not yet" || a === "1–2 times a week") return F("2 days", "a week of strength training, all major muscles, is the CDC minimum.", SRC.CDC);
          return F("1.6 g", "of protein per kg a day is your next lever. Above that, 49 trials found no extra muscle.", SRC.PROT);
        } },
      SEX(function (a) {
        if (a === "Male") return F("1%", "a year is how fast testosterone drops after 30. Only a blood test shows if yours is low.", SRC.TDEC);
        if (a === "Female") return F("49", "trials found protein during strength training helped women as much as men.", SRC.PROTW);
        return F("3–5%", "of muscle is lost every decade after 30.", SRC.SARC);
      }, null, true),
      AGE(function (a, st) {
        var n = ageN(a);
        if (n <= 1) return F("3–5%", "of muscle is lost every decade from 30. Build now, keep more later.", SRC.SARC);
        if (n <= 3) return F("3–5%", "of muscle is lost every decade from 30. Lifting slows it at any age.", SRC.SARC);
        if (st.v("sex") === "Male") return F("20%", "of men over 60 have low testosterone. Over 70, it is 30%.", SRC.TLOW);
        return F("3–5%", "of muscle is lost every decade from 30. Strength training slows it at any age.", SRC.SARC);
      }),
      { k: "sport", l: "Tested sport", q: "Do you compete in a tested sport?", h: "Most growth peptides are banned in tested sport.", o: ["Yes", "No"], say: map({ "Yes": "You compete in a tested sport.", "No": "You don't compete in a tested sport." }),
        f: function (a) {
          if (a === "Yes") return F("3", "peptides sold for muscle are banned by WADA at all times, in and out of competition: BPC-157, CJC-1295 and ipamorelin.", SRC.WADA);
          return F("3", "peptides sold for muscle are banned by WADA at all times, if you ever compete: BPC-157, CJC-1295 and ipamorelin.", SRC.WADA);
        } },
      { k: "inj", l: "Injections", q: "Would you consider injections?", o: ["Yes", "Only if proven", "No"], say: map({ "Yes": "You would consider injections.", "Only if proven": "Injections only if they are proven.", "No": "No injections for you." }),
        f: function (a) {
          if (a === "Yes") return F("0", "research peptides for muscle are FDA approved. CJC-1295 and others are sold for lab use only.", ["Our CJC-1295 page", "/peptides/cjc-1295/"]);
          if (a === "Only if proven") return F("1", "FDA-approved option for muscle in our checks: testosterone, for men with low testosterone.", SRC.OUR);
          if (DATA) { var mp = goalPlans("muscle"), ni = mp.filter(function (r) { return !/inject|vial|pen|shot|syringe/i.test((r.d || "") + " " + r.it); }).length; return F(ni + " of " + mp.length, "muscle plans we priced are not injections.", SRC.OUR); }
          return F("", "Testosterone also comes as a cream or a pill from online clinics we checked.", SRC.OUR);
        } },
      RX, BUDGET
    ]
  };
  var GOALFACT = {
    recovery: F("0", "uses of BPC-157 are FDA approved. It is sold for lab use only.", ["Our BPC-157 page", "/peptides/bpc-157/"]),
    libido: F("52%", "of men aged 40 to 70 had some erection problems in a large Massachusetts study.", SRC.ED),
    longevity: F("0", "anti-aging peptides we track are FDA approved. Most are sold for lab use only.", SRC.OUR),
    "growth-hormone": F("2", "growth-hormone releasers sold online, CJC-1295 and ipamorelin, are banned by WADA at all times.", SRC.WADA),
    sleep: F("1 in 3", "U.S. adults sleep less than the 7 hours a night experts recommend.", SRC.SLEEP),
    energy: F("20 to 60", "is the age span where metabolism holds steady, so age alone isn't draining your energy.", SRC.META),
    testosterone: F("39%", "of U.S. men 45 or older who saw a doctor had low testosterone, in a study of 2,162 men.", SRC.HIM)
  };
  function generic(goal, label) {
    return [
      { k: "main", l: "What matters", q: "What do you want most from " + label.toLowerCase() + " help?", o: ["Proven results", "Lowest price", "Fewest side effects", "Fastest start"],
        now: function (a) { return "you want " + low(a) + " for " + label.toLowerCase(); }, line: function (a) { return "You want " + ({ "Proven results": "proven results", "Lowest price": "the lowest price", "Fewest side effects": "the fewest side effects", "Fastest start": "the fastest start" })[a] + " for " + label.toLowerCase() + "."; },
        f: function () { return GOALFACT[goal] || F("", "Every option below shows its FDA status.", SRC.OUR); } },
      { k: "dur", l: "How long", q: "How long has this bothered you?", o: DUR.o, f: function () {
          if (goal === "sleep") return F("Under 7 hours", "of sleep a night is linked to obesity, diabetes, high blood pressure, heart disease and stroke.", SRC.SLEEP);
          var pl = DATA ? goalPlans(goal) : [];
          return pl.length ? F(String(uniqN(pl)), "online clinics we checked offer a doctor visit for " + label.toLowerCase() + ". Cheapest: " + pl[0].pd + ".", SRC.OUR)
            : F("0", "online clinics we checked treat " + label.toLowerCase() + ", so a doctor's visit is the way in.", SRC.OUR);
        } },
      SEX(function (a) {
        if (goal === "libido" && a === "Female") return F("1 in 10", "U.S. women has low desire that bothers her. Before menopause, bremelanotide (Vyleesi) is approved for it.", SRC.PRES);
        if (goal === "testosterone" && a === "Female") return F("0", "testosterone products are FDA approved for women. Clinics we checked sell them for men.", SRC.OUR);
        if (goal === "testosterone" && a === "Male") return F("1 in 10", "men with low testosterone was getting treatment, in a study of 2,162 men.", SRC.HIM);
        var fem = a === "Female";
        if (goal === "longevity") return fem ? F("81.4 years", "is how long U.S. women live on average. Men: 76.5.", SRC.LIFE) : F("76.5 years", "is how long U.S. men live on average, almost 5 years less than women.", SRC.LIFE);
        if (goal === "recovery") return fem ? F("20.9%", "of U.S. women have diagnosed arthritis, more than men (16.3%).", SRC.ARTHS) : F("16.3%", "of U.S. men have diagnosed arthritis. Women: 20.9%.", SRC.ARTHS);
        if (goal === "sleep") return fem ? F("40%", "more likely: women get insomnia more often than men.", SRC.INS) : F("1 in 3", "U.S. adults sleep less than the 7 hours a night experts recommend.", SRC.SLEEP);
        if (goal === "growth-hormone") return F("14%", "less growth hormone is made with each decade of adult life, in men and women.", SRC.GHAGE);
        if (goal === "energy") return F("1 in 3", "U.S. adults sleep less than 7 hours a night, a common reason for low energy.", SRC.SLEEP);
        if (goal === "libido") return F("1%", "a year is how fast men's testosterone drops after 30.", SRC.TDEC);
        return F("", "Some options are approved for one sex only, so we filter them for you.", SRC.OUR);
      }, null, goal === "testosterone" || goal === "libido"),
      AGE(function (a, st) {
        var n = ageN(a), male = st.v("sex") === "Male";
        if (goal === "libido" && male) return F("5% → 15%", "of men have complete erection problems at 40 and at 70.", SRC.ED);
        if (goal === "testosterone" && male) return n >= 4 ? F("20%", "of men over 60 have low testosterone. Over 70, it is 30%.", SRC.TLOW) : F("Around 30", "is when men's testosterone starts to fall, by about 1% a year.", SRC.TDEC);
        if (goal === "sleep") return n === 5 ? F("7–8 hours", "a night is what adults over 60 need.", SRC.SLEEP) : F("7 hours", "a night is the minimum for adults 18 to 60.", SRC.SLEEP);
        if (goal === "recovery") return n <= 1 ? F("5.4%", "of adults 18 to 44 have arthritis. The risk climbs with age.", SRC.ARTH) : n <= 4 ? F("26%", "of adults 45 to 64 have arthritis, one in four.", SRC.ARTH) : F("47%", "of adults 65 and older have arthritis, almost half.", SRC.ARTH);
        if (goal === "growth-hormone") return n <= 1 ? F("14%", "less growth hormone is made with each decade after your 20s.", SRC.GHAGE) : F("14%", "less growth hormone per decade adds up: by " + (n >= 4 ? "60" : "50") + ", you make far less than at 20.", SRC.GHAGE);
        if (goal === "longevity") return n >= 4 ? F(st.v("sex") === "Female" ? "20.8 years" : st.v("sex") === "Male" ? "18.4 years" : "19.7 years", "is how long people in the U.S. live on average after 65.", SRC.LIFE) : F("3–5%", "of muscle is lost every decade after 30. Strength is one of the best signs of healthy aging.", SRC.SARC);
        if (goal === "libido") return n <= 2 ? F("8.9%", "of U.S. women aged 18 to 44 have low desire that bothers them.", SRC.PRES) : n <= 4 ? F("12.3%", "of U.S. women aged 45 to 64 have low desire that bothers them, the most of any age.", SRC.PRES) : F("7.4%", "of U.S. women over 65 have low desire that bothers them.", SRC.PRES);
        if (goal === "testosterone") return F("About half", "of a woman's testosterone is gone between age 21 and 40, in a hormone study.", SRC.ZUM);
        if (goal === "energy") return n === 5 ? F("0.7%", "a year is how much metabolism slows after 60.", SRC.META) : F("7 hours", "of sleep a night is the minimum for adults 18 to 60. Too little is a common reason for low energy.", SRC.SLEEP);
        return n === 5 ? F("0.7%", "a year is how much metabolism slows after 60.", SRC.META) : F("20 to 60", "is the age span where metabolism holds steady.", SRC.META);
      }),
      { k: "tried", l: "Tried", q: "Have you tried anything for it?", o: ["A prescription", "Supplements", "Research peptides", "Nothing yet"], say: function (a) { return a === "Nothing yet" ? "You haven't tried anything yet." : "You have tried " + low(a) + "."; },
        f: function (a) {
          if (a === "Research peptides") return F("81", "FDA warning letters to peptide sellers so far in 2026. Check yours before you buy again.", SRC.LET);
          if (a === "Supplements") return F("0", "supplements are approved by the FDA before they go on sale. Every option below shows its FDA status.", SRC.FDASUP);
          var tp = DATA ? goalPlans(goal) : [];
          if (!tp.length) return F("0", "online clinics we checked sell a " + label.toLowerCase() + " treatment yet, so start with a doctor.", SRC.OUR);
          if (a === "A prescription") return F(String(uniqN(tp)), "online clinics we checked treat " + label.toLowerCase() + ". They can review what you took and switch you.", SRC.OUR);
          var ap = tp.filter(function (r) { return r.rg === "fda_approved"; }).length;
          return F(ap + " of " + tp.length, label.toLowerCase() + " plans we priced use an FDA-approved medicine. Each card shows its status.", SRC.OUR);
        } },
      FORM, RX, BUDGET
    ];
  }

  var quiz, state;
  function goalLabel(g) { var b = $('.goal-item[data-goal="' + g + '"]'); return b ? b.firstElementChild.firstChild.textContent.trim() : g; }
  (function () { var m = (location.search.match(/[?&]mob=([abc])/) || [])[1] || "a"; document.documentElement.setAttribute("data-mob", m); })();
  function goalPicker() {
    var items = $$(".goal-item"); if (!items.length) return "";
    return '<label class="pv-goalsel"><span>Your goal</span><select class="input" id="pv-gsel">' + items.map(function (b) { var g = b.dataset.goal; return '<option value="' + g + '"' + (g === state.goal ? " selected" : "") + ">" + esc(goalLabel(g)) + "</option>"; }).join("") + "</select></label>";
  }
  function shortNotice() {
    var p = $(".pv-proof"); if (!p || $(".pv-proof-m", p)) return;
    var a = $("a", p); if (!a) return;
    var m = document.createElement("a"); m.className = "pv-proof-m"; m.href = a.getAttribute("href"); m.textContent = "81 FDA warning letters to peptide sellers in 2026. Check yours →";
    p.appendChild(m);
  }
  function initQuiz() { if (window.PV_GOAL || document.body.getAttribute("data-pt") === "seller") return;
    shortNotice();
    var compare = $(".flow-compare"); if (!compare) return;
    quiz = document.createElement("div"); quiz.className = "pv-quiz"; quiz.id = "quiz";
    compare.parentNode.insertBefore(quiz, compare);
    compare.hidden = true;
    /* the card ends at the bottom of the first screen: its top is measured once the page has laid out */
    var qtop = function () { document.documentElement.style.setProperty("--qtop", Math.round(quiz.getBoundingClientRect().top + scrollY) + "px"); };
    qtop(); addEventListener("load", qtop); addEventListener("resize", qtop);
    loadData();
    var start = ($('.goal-item[aria-pressed="true"]') || {}).dataset; start = start ? start.goal : "hair";
    /* a quiz link from a goal page (/?goal=sleep#quiz) opens the quiz for that goal */
    var qg = null; try { qg = new URLSearchParams(location.search).get("goal"); } catch (e) {}
    var qgi = qg ? $('.goal-item[data-goal="' + qg + '"]') : null;
    if (qgi) start = qg;
    reset(start);
    $$(".goal-item").forEach(function (b) { b.addEventListener("click", function () { reset(b.dataset.goal); }); });
    $$(".pin").forEach(function (p) { p.addEventListener("click", function () { reset(p.dataset.goal); }); });
    document.addEventListener("keydown", function (e) {
      if (!state || state.done || e.target.matches("input, select, textarea")) return;
      var r = quiz.getBoundingClientRect(); if (r.bottom < 0 || r.top > innerHeight) return;
      var k = e.key.toUpperCase(), i = k.charCodeAt(0) - 65;
      var opts = $$(".pv-opt", quiz); if (k.length === 1 && i >= 0 && i < opts.length) { opts[i].click(); }
    });
    if (qgi) { if (qgi.getAttribute("aria-pressed") !== "true") qgi.click(); if (location.hash === "#quiz") setTimeout(function () { quiz.scrollIntoView({ block: "start" }); }, 60); }
    var t = 0, iv = setInterval(function () { var b = $(".fig3d-back"); t++; if (b && !b.hidden) { b.click(); clearInterval(iv); } if (t > 30) clearInterval(iv); }, 100);
  }
  function reset(goal) {
    var label = goalLabel(goal);
    state = { goal: goal, label: label, qs: Q[goal] || generic(goal, label), i: 0, a: [], done: false };
    state.v = function (k) { for (var i = 0; i < state.qs.length; i++) if (state.qs[i].k === k) return state.a[i]; return null; };
    var h = $(".fh-compare h2"); if (h) h.innerHTML = 'Answer a few questions<span class="goal-t">: ' + label + "</span>";
    syncTable(goal, false);
    var gl = $(".goal-list"), gi = $('.goal-item[data-goal="' + goal + '"]');
    if (gl && gi && gl.scrollWidth > gl.clientWidth) { var l = gi.offsetLeft - gl.offsetLeft - 16; try { gl.scrollTo({ left: Math.max(0, l), behavior: "smooth" }); } catch (e) { gl.scrollLeft = l; } }
    var d = $(".pv-res"); if (d) d.remove();
    quiz.hidden = false; $(".flow-compare").hidden = true;
    render();
  }
  /* the table below follows the quiz: same goal, the quiz picks on top once the quiz is done */
  function syncTable(goal, done) {
    if (typeof T === "undefined") return;
    if (T.fromTable) { T.goal = goal; T.picks = {}; T.picksGoal = ""; return; }
    T.goal = goal; T.tab = "clinics"; T.q = ""; T.prod = []; T.type = []; T.form = []; T.price = ""; T.score = ""; T.sort = ""; T.lim = 25; T.autoProd = true;
    if (!done) { T.picks = {}; T.picksGoal = ""; }
    var q = document.getElementById("pt-q"), so = document.getElementById("pt-sort"); if (q) q.value = ""; if (so) so.value = "";
    if (T.data) draw();
  }
  function factOf(i) { var q = state.qs[i]; return q && q.f && state.a[i] != null ? q.f(state.a[i], state) : null; }
  function facts() { var out = []; for (var i = 0; i < state.a.length; i++) { var f = factOf(i); if (f) { f.ctx = state.qs[i].l || ""; f.k = state.qs[i].k; f.ans = state.a[i]; out.push(f); } } return out; }
  function srcLink(s) { var ext = /^https?:/.test(s[1]); return '<a href="' + esc(s[1]) + '"' + (ext ? ' target="_blank" rel="noopener"' : "") + ">" + esc(s[0]) + (ext ? '<span class="pv-ext" aria-hidden="true">↗</span>' : "") + "</a>"; }
  function factLine(f, big) {
    if (big) return '<div class="pv-fnew' + (f.n ? "" : " pv-nonum") + '">' + (f.n ? '<span class="pv-fn">' + esc(f.n) + "</span>" : "") + '<p class="pv-ft">' + esc(f.t) + "</p></div>";
    return '<p class="pv-fline">' + (f.n ? "<b>" + esc(f.n) + "</b> " : "") + esc(f.t) + "</p>";
  }
  function pickWords() {
    var n = ((PICKS[state.goal] || function () { return [DOC]; })(state.v)).length;
    return n === 3 ? { short: "3 best products", long: "the three products", the: "these three" } : n === 2 ? { short: "2 best options", long: "the two options", the: "these two" } : { short: "best option", long: "the option", the: "this option" };
  }
  /* ---------- story variants (26 Nov 2026): ?story=a chat guide, b narrowing, c journey ---------- */
  var SV = "a";
  document.documentElement.setAttribute("data-story", SV);
  var IC = {
    who: '<circle cx="12" cy="8" r="4"/><path d="M4 21c1.5-4 4.5-6 8-6s6.5 2 8 6"/>',
    age: '<path d="M6 3h12M6 21h12M7 3c0 5 10 5 10 9s-10 4-10 9M17 3c0 5-10 5-10 9s10 4 10 9"/>',
    cal: '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
    smoke: '<path d="M2 16h15v4H2zM19 16v4M22 16v4M18 12c0-2 2-2 2-4s-2-2-2-4"/>',
    flask: '<path d="M9 3h6M10 3v6L4 19a1.5 1.5 0 0 0 1.3 2h13.4a1.5 1.5 0 0 0 1.3-2L14 9V3"/><path d="M7 14h10"/>',
    doc: '<path d="M6 3v6a6 6 0 0 0 12 0V3"/><circle cx="18" cy="16" r="2"/><path d="M12 15v1a5 5 0 0 0 6 0"/>',
    wallet: '<rect x="3" y="6" width="18" height="14" rx="2"/><path d="M3 10h18M16 15h2"/>',
    pill: '<rect x="3" y="9" width="18" height="6" rx="3" transform="rotate(-35 12 12)"/><path d="m9.5 8.5 5 7"/>',
    sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
    drop: '<path d="M12 3s6 6.5 6 11a6 6 0 0 1-12 0c0-4.5 6-11 6-11z"/>',
    shot: '<path d="m18 2 4 4M15 5l4 4M10 10l4 4M17 7 7 17l-3 1 1-3L15 5"/>',
    shield: '<path d="M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6z"/>',
    medal: '<circle cx="12" cy="15" r="5"/><path d="M8 3l4 7 4-7"/>',
    lift: '<path d="M6 7v10M18 7v10M3 10v4M21 10v4M6 12h12"/>',
    target: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/>',
    mail: '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/>',
    flag: '<path d="M5 21V4M5 4h11l-2 4 2 4H5"/>',
    spark: '<path d="M12 3v5M12 16v5M3 12h5M16 12h5M6 6l3 3M15 15l3 3M6 18l3-3M15 9l3-3"/>'
  };
  var IKEY = { sex: "who", age: "age", dur: "cal", smoke: "smoke", tried: "flask", rx: "doc", budget: "wallet", form: "pill", sun: "sun", type: "drop", glp: "shot", inj: "shot", ins: "shield", sport: "medal", train: "lift", retinoid: "drop", main: "target" };
  function icon(k, cls) { return '<svg class="' + (cls || "pvs-ic") + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + (IC[IKEY[k] || k] || IC.spark) + "</svg>"; }
  function lineFor(i) { var s = story().filter(function (x) { return x.i === i; }); return s.length ? s.map(function (x) { return x.t; }).join(" ") : ""; }
  function shortAns(i) { var q = state.qs[i], a = state.a[i]; return q.k === "sex" ? ({ Male: "I'm a man", Female: "I'm a woman" })[a] || a : a; }
  function teaser() {
    if (!DATA) return "";
    var specs = (PICKS[state.goal] || function () { return [DOC]; })(state.v), n = specs.length, tags = n === 3 ? TAGS : n === 2 ? ["Cheapest", "Recommended"] : ["Recommended"];
    return '<div class="pvs-teaser">' + specs.map(function (x, k) {
      var r = x.p ? pickRow(x.p) : null;
      return '<div class="pvs-tz" style="--d:' + (k * 140 + 200) + 'ms"><span class="pvs-tzt">' + esc(tagFor(x, k, specs, tags)) + '</span><b>' + esc(x.n) + "</b>" + (r ? '<span class="pvs-tzp">' + money(r.p, "mo") + " · " + esc(r.n) + "</span>" : '<span class="pvs-tzp">Talk to a doctor</span>') + "</div>";
    }).join("") + "</div>";
  }
  /* A. a guide who talks back: your answer, then what it means for you */
  function svChat(final) {
    var last = state.a.length - 1, html = "", seenF = {};
    for (var i = 0; i <= last; i++) {
      var f = factOf(i), q = state.qs[i], isNew = i === last && !final;
      if (f) { var fk = f.t.replace(/^[^a-z]*/i, "").slice(0, 28).toLowerCase(); if (seenF[fk] || (f.n && /% of white men/.test(f.n + " " + f.t) && seenF["1in2"])) f = null; else { seenF[fk] = 1; if (/white men have pattern/.test(f.t)) seenF["1in2"] = 1; } }
      html += '<p class="pvs-q' + (isNew ? " pvs-in" : "") + '">' + esc(q.q) + "</p>" + '<div class="pvs-me' + (isNew ? " pvs-in" : "") + '"><span>' + esc(shortAns(i)) + "</span></div>";
      var say = f ? (f.n ? "<b>" + esc(f.n) + "</b> " : "") + esc(f.t) : esc(lineFor(i) || "Noted.");
      html += '<div class="pvs-bot' + (isNew ? " pvs-in pvs-typing" : "") + '">' + icon(q.k, "pvs-bic") + '<p>' + say + "</p></div>";
    }
    if (final) return finalChat();
    if (last < 0) html = '<div class="pvs-bot pvs-in">' + icon("spark", "pvs-bic") + "<p>Hi! Answer a few questions and I'll tell you what each answer means for you, with the proof.</p></div>";
    return '<div class="pvs pvs-chat' + (final ? " pvs-final" : "") + '" aria-live="polite"><p class="pvs-src">Every reply is backed by a <button type="button" class="pvs-srcbtn" aria-expanded="false">source</button>.</p><div class="pvs-log">' + html + "</div>" + (final ? teaser() : "") + "</div>";
  }
  /* the /out/ redirects only exist on the real site build, not in the preview copies */
  var OUT_OK = /\/preview-home\//.test(location.pathname) || !/^(file:|https:\/\/pv\.local)/.test(location.href) && !/claude/.test(location.hostname) && location.hostname !== "";
  var GLOSS = [[/\bDSIP\b/, "Delta sleep-inducing peptide"], [/\bBPC-157\b/, "Body protection compound, a lab-made peptide"], [/\bTB-500\b/, "A lab-made piece of thymosin beta-4"], [/\bGHK-Cu\b/, "Copper peptide, used on skin and hair"],
    [/\bNAD\+/, "A coenzyme found in every cell"], [/\bMOTS-c\b/, "A peptide made by mitochondria"], [/\bPT-141\b/, "Bremelanotide, sold as Vyleesi"], [/\bCJC-1295\b/, "Makes the body release more growth hormone"],
    [/\bIGF-1 LR3\b/, "Long-acting insulin-like growth factor 1"], [/\bIpamorelin\b/, "Makes the body release more growth hormone"], [/\bSermorelin\b/, "Makes the body release more growth hormone"], [/\bTesamorelin\b/, "Sold as Egrifta; makes the body release growth hormone"],
    [/\bEpitalon\b/, "A lab-made pineal gland peptide"], [/\bSelank\b/, "A lab-made anti-anxiety peptide"], [/\bSemax\b/, "A lab-made brain peptide"], [/\bKisspeptin\b/, "A hormone that drives sex hormones"], [/\bHCG\b/, "Human chorionic gonadotropin, a hormone"], [/\bEnclomiphene\b/, "A pill that raises your own testosterone"]];
  function explain(n) { for (var i = 0; i < GLOSS.length; i++) if (GLOSS[i][0].test(n)) return GLOSS[i][1]; return ""; }
  function finalChat() {
    var st = story(), seen = {}, items = st.filter(function (x) { var k = x.t; if (seen[k]) return false; seen[k] = 1; return true; });
    var fseen = {};
    var bullets = items.map(function (x, n) {
      var f = factOf(x.i), fk = f ? (f.n + f.t) : "";
      if (f && fseen[fk]) f = null; else if (f) fseen[fk] = 1;
      return '<li style="--d:' + (n * 70) + 'ms">' + icon(state.qs[x.i] ? state.qs[x.i].k : "spark", "pvs-bi") + "<span>" + esc(x.t.replace(/\.$/, "")) +
        (f ? '<small class="pvs-bstat">' + (f.n ? "<b>" + esc(f.n) + "</b> " : "") + esc(f.t.replace(/^./, function (c) { return f.n ? c : c.toUpperCase(); })) + "</small>" : "") + "</span></li>";
    }).join("");
    return '<div class="pvs pvs-chat pvs-final">' +
      picksCards() + '<div class="pvs-sum"><p class="pvs-sumh">Your story</p><ul class="pvs-bul">' + bullets + "</ul></div></div>";
  }
  function picksCards() {
    if (!DATA) return '<p class="pvs-load">Finding your products…</p>';
    var v = state.v, specs = (PICKS[state.goal] || function () { return [DOC]; })(v), n = specs.length, tags = n === 3 ? TAGS : n === 2 ? ["Cheapest", "Recommended"] : ["Recommended"];
    var bmax = { "Under $50": 49.99, "$50–$100": 100, "$100–$250": 250 }[v("budget")];
    T.picks = {}; T.picksGoal = state.goal;
    var cards = specs.map(function (x, k) {
      var r = x.p ? pickRow(x.p) : null, tag = tagFor(x, k, specs, tags);
      if (r) T.picks[r._sub + "|" + r.sl + "|" + r.it] = tag;
      var over = r && bmax && r.p > bmax, cls = "pvs-pc" + (tag === "Recommended" ? " pvs-pc-rec" : "") + (x.research ? " pvs-pc-info" : "") + (r ? "" : " pvs-pc-nolink");
      var inner = '<span class="pvs-pctag">' + esc(tag) + "</span>" + (over ? '<span class="pvs-over">Above your budget</span>' : "") +
        '<b class="pvs-pcn">' + esc(x.n) + "</b>" + (explain(x.n) ? '<span class="pvs-pcx">' + esc(explain(x.n)) + "</span>" : "") +
        (x.research ? '<span class="pvs-lab">Lab only</span><span class="pvs-pcs">Research use only. Not for people, not FDA approved. We don\'t link to it.</span>' : "") +
        (r ? '<dl class="pvs-kv"><dt>Price</dt><dd class="pvs-pcp">' + money(r.p, "mo") + '</dd><dt>Seller</dt><dd>' + esc(r.n) + "</dd></dl>" + (function () { var vd = verdict(r); return '<span class="pvs-pcchips">' + chipTip(x.chip, x.st) + (vd ? '<span class="pt-verdict ' + vd.cls + ' pv-tip" tabindex="0" data-tip="' + esc(vd.tip) + '">' + esc(vd.label) + "</span>" : "") + "</span>"; })() : '<span class="pvs-pcs">' + (x.research ? "" : esc(x.why || "A doctor can tell you what is proven for your case.")) + "</span>") +
        (r ? '<span class="pvs-pcgo' + (r.o ? " pvs-pcgo-aff" : "") + '"' + (r.o ? ' data-tip="Paid link: the seller pays us a small fee if you buy. Your price stays the same." data-tiplink' : "") + '>' + (r.o ? "Buy at " : "Go to ") + esc(r.n) + '</span>' : "");
      return r ? '<a class="' + cls + '" style="--d:' + (k * 140 + 250) + 'ms" href="' + esc(r.o && OUT_OK ? r.o : r.u) + '" target="_blank" rel="' + (r.o ? "sponsored " : "") + 'noopener" data-out="' + esc(r.o || "") + '">' + inner + "</a>"
        : '<div class="' + cls + '" style="--d:' + (k * 140 + 250) + 'ms">' + inner + "</div>";
    }).join("");
    return '<div class="pvs-picks"><div class="pvs-pickh"><p class="pvs-sumh">' + (n === 1 ? "Your best product option" : "Your best " + n + " product options") + "</p>" + (specs.some(function (x) { var r = x.p ? pickRow(x.p) : null; return r && r.o; }) ? paidLabel() : "") + "</div>" + '<div class="pvs-pcs-row pvs-n' + n + '">' + cards + "</div>" +
      '<p class="pvs-disc">Not medical advice. Prices checked ' + esc(niceDate(DATA && DATA.checked)) + ".</p>" +
      '<button type="button" class="pvs-mail" id="pv-mailme">' + icon("mail", "pvs-mic") + "Email me " + (n === 1 ? "this option" : "these " + n) + "</button></div>";
  }
  /* B. watch the list shrink: every plan we priced is a dot; answers rule plans out */
  function fits(r, k, a) {
    var t = ((r.d || "") + " " + r.it).toLowerCase();
    if (k === "sex" && a === "Female" && state.goal === "hair") return !/finasteride|dutasteride/.test(t);
    if (k === "rx" && /without/.test(a)) return r.rg === "cosmetic" || r.rg === "supplement";
    if (k === "budget") { var m = { "Under $50": 50, "$50–$100": 100, "$100–$250": 250 }[a]; return !m || r.p <= m; }
    if (k === "form") {
      if (/pill/i.test(a)) return /tablet|capsule|oral|pill|odt|troche/.test(t) || !/inject|vial|pen|topical|cream|serum|spray|solution/.test(t) && /finasteride|sildenafil|tadalafil|orforglipron/.test(t);
      if (/injection/i.test(a)) return /inject|vial|pen|syringe|semaglutide|tirzepatide/.test(t) && !/oral|tablet|drops|odt/.test(t);
      if (/cream/i.test(a)) return /topical|cream|serum|spray|solution|foam/.test(t);
    }
    return true;
  }
  function svNarrow(final) {
    if (!DATA) return '<div class="pvs pvs-narrow"><p class="pvs-load">Loading the plans we priced…</p></div>';
    var rows = goalPlans(state.goal), alive = rows.map(function () { return -1; }), steps = [];
    for (var i = 0; i < state.a.length; i++) {
      var k = state.qs[i].k, a = state.a[i], cut = 0, keep = rows.map(function (r, j) { return alive[j] < 0 && !fits(r, k, a); });
      var left = alive.filter(function (x, j) { return x < 0 && !keep[j]; }).length;
      if (left === 0) { steps.push({ i: i, cut: 0, none: 1 }); continue; }
      keep.forEach(function (out, j) { if (out) { alive[j] = i; cut++; } });
      steps.push({ i: i, cut: cut });
    }
    var picks = {};
    if (state.a.length) ((PICKS[state.goal] || function () { return []; })(state.v)).forEach(function (x) { var r = x.p ? pickRow(x.p) : null; if (r) picks[r.sl + "|" + r.it] = 1; });
    var prevKey = null;
    steps.forEach(function (s) {
      var keep = state.a; state.a = keep.slice(0, s.i + 1);
      var k2 = ((PICKS[state.goal] || function () { return []; })(state.v)).map(function (x) { var r = x.p ? pickRow(x.p) : null; return r ? r.sl + r.it : "-"; }).join(",");
      state.a = keep; s.moved = prevKey !== null && k2 !== prevKey; prevKey = k2;
    });
    var nLeft = alive.filter(function (x) { return x < 0; }).length, last = state.a.length - 1;
    var dots = rows.map(function (r, j) {
      var gone = alive[j] >= 0, fresh = alive[j] === last && !final, pk = picks[r.sl + "|" + r.it];
      return '<i class="pvs-dot' + (gone ? " pvs-gone" : "") + (fresh ? " pvs-fresh" : "") + (pk ? " pvs-pick" : "") + (r.o ? " pvs-aff" : "") + '" title="' + esc(r.n + " · $" + r.p + "/mo") + '"></i>';
    }).join("");
    var nowTop = state.a.length && !final ? ((PICKS[state.goal] || function () { return []; })(state.v)).map(function (x) { var r = x.p ? pickRow(x.p) : null; return r ? esc(r.n) + " " + money(r.p, "mo") : ""; }).filter(Boolean).join(" · ") : "";
    var shown = final ? steps.filter(function (s) { return s.cut; }) : steps.slice().reverse().slice(0, 3);
    var log = shown.map(function (s, n) {
      var q = state.qs[s.i];
      return '<li class="' + (n === 0 && !final ? "pvs-in" : "") + '">' + icon(q.k) + '<span class="pvs-lt">' + esc(lineFor(s.i) || shortAns(s.i)) + "</span>" +
        (s.cut ? '<span class="pvs-cut">−' + s.cut + " plans</span>" : s.none ? '<span class="pvs-keep">kept the closest</span>' : s.moved ? '<span class="pvs-mv">new top 3</span>' : '<span class="pvs-keep">✓ noted</span>') + "</li>";
    }).join("");
    return '<div class="pvs pvs-narrow' + (final ? " pvs-final" : "") + '" aria-live="polite"><div class="pvs-count"><span class="pvs-big">' + (final ? Object.keys(picks).length || nLeft : nLeft) + "</span><span>" +
      (final ? "picked for you, out of " + rows.length + " " + esc(state.label.toLowerCase()) + " plans we priced" : "of " + rows.length + " " + esc(state.label.toLowerCase()) + " plans still fit you" + (state.a.length ? '<em class="pvs-legend"><i class="pvs-dot pvs-pick"></i> your top 3 so far</em>' : "")) + "</span></div>" +
      '<div class="pvs-dots">' + dots + "</div>" + (nowTop ? '<p class="pvs-now"><span>Top 3 right now</span>' + nowTop + "</p>" : "") + (final ? '<p class="pvs-now"><span>How we got here</span>' + steps.length + " answers. " + (steps.filter(function (s) { return s.cut; }).length ? "These ruled plans out:" : "None ruled plans out; they shaped the advice.") + "</p>" : "") + (state.a.length ? '<ul class="pvs-log2">' + log + "</ul>" : '<p class="pvs-hint">Each dot is a plan we price-checked. Your answers rule out the ones that don\'t fit.</p>') + (final ? teaser() : "") + "</div>";
  }
  /* C. a path with a stop for every answer, ending at your three products */
  function svJourney(final) {
    var nq = state.qs.length, last = state.a.length - 1, stops = "";
    for (var i = 0; i < nq; i++) {
      var done = state.a[i] != null && i <= last, cur = i === last + 1 && !final;
      stops += '<li class="pvs-stop' + (done ? " pvs-done" : "") + (cur ? " pvs-cur" : "") + (i === last && !final ? " pvs-in" : "") + '"' + (done ? ' data-tip="' + esc(lineFor(i) || shortAns(i)) + '" tabindex="0"' : "") + ">" + icon(state.qs[i].k) + "</li>";
    }
    stops += '<li class="pvs-stop pvs-goal' + (final ? " pvs-done pvs-in" : "") + '">' + icon("flag") + "</li>";
    var pct = Math.round((final ? nq : last + 1) / nq * 100), body;
    if (final) body = '<div class="pvs-chap pvs-in"><p class="pvs-ck">The end of your story</p><p class="pvs-ct">' + esc(lines().join(" ")) + "</p></div>" + teaser();
    else if (last < 0) body = '<div class="pvs-chap"><p class="pvs-ck">Chapter 1</p><p class="pvs-ct">Your story starts with your first answer. Each stop on the path is one part of it.</p></div>';
    else {
      var f = factOf(last);
      body = '<div class="pvs-chap pvs-in"><p class="pvs-ck">Chapter ' + (last + 1) + " of " + nq + "</p>" + '<div class="pvs-crow">' + icon(state.qs[last].k, "pvs-cbig") + '<p class="pvs-ct">' + esc(lineFor(last) || shortAns(last)) + "</p></div>" +
        (f ? '<p class="pvs-cf">' + (f.n ? "<b>" + esc(f.n) + "</b> " : "") + esc(f.t) + "</p>" : "") + "</div>" +
        (last > 0 && lines().slice(0, -1).join("") ? '<p class="pvs-prev">So far: ' + esc(lines().slice(0, -1).join(" ").slice(0, 160)) + (lines().slice(0, -1).join(" ").length > 160 ? "…" : "") + "</p>" : "");
    }
    return '<div class="pvs pvs-journey' + (final ? " pvs-final" : "") + '" aria-live="polite"><div class="pvs-path"><div class="pvs-track"><i style="width:' + pct + '%"></i></div><ol>' + stops + "</ol></div>" + body + "</div>";
  }
  function storyPanelNew(final) { return SV === "b" ? svNarrow(final) : SV === "c" ? svJourney(final) : svChat(final); }
  (function goalTips() { var go = function () { $$(".goal-item").forEach(function (g) { g.classList.add("pv-tip"); g.setAttribute("data-tip", "Finish the quiz to find the right peptide for your problem."); }); }; if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", go); else go(); })();
  function srcPop(btn) {
    var old = $(".pvs-srcpop"); if (old) { old.remove(); btn.setAttribute("aria-expanded", "false"); return; }
    var seen = {}, list = facts().filter(function (f) { if (!f.s || seen[f.s[1]]) return false; seen[f.s[1]] = 1; return true; });
    var d = document.createElement("div"); d.className = "pvs-srcpop"; d.setAttribute("role", "dialog"); d.setAttribute("aria-label", "Sources");
    d.innerHTML = '<p class="pvs-srch">Sources for your answers so far</p>' + (list.length ? "<ul>" + list.map(function (f) { return "<li>" + srcLink(f.s) + '<span>' + esc(f.ctx || "") + "</span></li>"; }).join("") + "</ul>" : '<p class="pvs-srce">They appear here as you answer.</p>') +
      '<a class="pvs-srcall" href="/sources/">All our sources →</a>';
    btn.parentNode.appendChild(d); btn.setAttribute("aria-expanded", "true");
    setTimeout(function () { document.addEventListener("click", function off(e) { if (!d.contains(e.target) && e.target !== btn) { d.remove(); btn.setAttribute("aria-expanded", "false"); document.removeEventListener("click", off); } }); }, 0);
  }
  function storyAfter() {
    if (!DATA) { loadData().then(function () { if (!state.done && (SV === "b" || state.i >= state.qs.length)) render(); }); }
    var sb = $(".pvs-srcbtn", quiz); if (sb) sb.addEventListener("click", function () { srcPop(sb); });
    var log = $(".pvs-log", quiz); if (log) log.scrollTop = log.scrollHeight;
    var ty = $(".pvs-typing", quiz); if (ty) setTimeout(function () { ty.classList.remove("pvs-typing"); if (log) log.scrollTop = log.scrollHeight; }, 700);
  }
  function storyPanel(final) {
    return storyPanelNew(final);
    var st = story(), last = state.a.length - 1;
    if (!st.length) return '<div class="pv-tale pv-tale-empty"><p class="pv-taleh">Your story</p><p class="pv-talet">Each answer adds a line here. At the end, the story decides which products we recommend.</p></div>';
    var txt = st.map(function (x) { return x.i === last && !final ? '<mark class="pv-new">' + esc(x.t) + "</mark>" : esc(x.t); }).join(" ");
    return '<div class="pv-tale' + (final ? " pv-tale-final" : "") + '" aria-live="polite"><p class="pv-taleh">Your story</p><p class="pv-talet">' + txt +
      (final ? ' <mark class="pv-new">Based on this, we picked ' + pickWords().long + ' that fit you best.</mark>' : "") + "</p></div>";
  }
  /* short chips that stand for the answers, e.g. "Man · 45–54 · Smokes" */
  function chips() {
    var out = [];
    state.qs.forEach(function (q, i) {
      var a = state.a[i]; if (a == null) return;
      var t = q.k === "sex" ? ({ Male: "Man", Female: "Woman" })[a] : q.k === "age" ? a.replace("Under 25", "Under 25").replace("65 or older", "65+") + " yrs" :
        q.k === "smoke" ? ({ Yes: "Smokes", Sometimes: "Smokes sometimes", No: "Doesn't smoke" })[a] :
        q.k === "tried" ? (a === "Nothing yet" ? "Tried nothing yet" : "Tried " + low(a)) :
        q.k === "rx" ? ({ "Yes": "Open to an online doctor", "Maybe, if it is cheaper": "Prescription if cheaper", "No, only without a prescription": "No prescription" })[a] :
        q.k === "budget" ? a + " a month" : q.k === "dur" ? (function (d) { return d.charAt(0).toUpperCase() + d.slice(1); })(DURTXT[a].replace("for ", "")) : q.k === "sun" ? "Sunscreen: " + low(a) : q.k === "glp" ? "GLP-1: " + low(a) :
        q.k === "ins" ? "Insurance: " + low(a) : q.k === "sport" ? (a === "Yes" ? "Tested sport" : "") : q.k === "inj" ? "Injections: " + low(a) : q.k === "retinoid" ? "Retinoid: " + low(a) :
        q.k === "type" ? (a === "Not sure" ? "" : a + " skin") : q.k === "train" ? "Trains: " + low(a) :
        q.k === "form" ? (a === "No preference" ? "Any form" : a) : q.k === "main" && state.qs[i].o.indexOf("Proven results") >= 0 ? "Wants " + ({ "Proven results": "proven results", "Lowest price": "the lowest price", "Fewest side effects": "fewest side effects", "Fastest start": "a fast start" })[a] : a;
      if (t) out.push(t);
    });
    return out;
  }
  function chipLine(cls) { var c = chips(); return c.length ? '<ul class="' + cls + '">' + c.map(function (t) { return "<li>" + esc(t) + "</li>"; }).join("") + "</ul>" : ""; }
  /* the story before results: answer chips, the three strongest findings, the rest folded */
  function storyBox() {
    var fs = facts(); if (!fs.length) return "";
    var PRI = ["smoke", "sex", "sun", "glp", "form", "main", "tried", "retinoid", "train", "sport", "inj", "dur", "type", "ins", "age", "rx", "budget"];
    var seen = {}, uniq = fs.filter(function (f) { var k = f.s[1] + (/pattern hair loss by/.test(f.t) ? "|pattern" : "|" + f.t.slice(0, 20)); if (/pattern hair loss by/.test(f.t)) k = "pattern"; if (seen[k]) return false; seen[k] = 1; return true; });
    var sc = function (f) { return (f.n ? 100 : 0) + (f.s !== SRC.OUR ? 50 : 0) - (PRI.indexOf(f.k) < 0 ? 20 : PRI.indexOf(f.k)); };
    var ranked = uniq.slice().sort(function (a, b) { return sc(b) - sc(a); });
    var top = ranked.slice(0, 3), rest = ranked.slice(3);
    return '<div class="pv-storyb"><p class="pv-sth">Your story</p>' + chipLine("pv-chips") +
      '<div class="pv-tiles">' + top.map(function (f) {
        return '<div class="pv-tile"><p class="pv-fctx">' + esc(f.ctx) + ": <strong>" + esc(f.ans) + "</strong></p>" + (f.n ? '<p class="pv-tn">' + esc(f.n) + "</p>" : "") + '<p class="pv-tt">' + esc(f.t) + '</p><p class="pv-fs">' + srcLink(f.s) + "</p></div>";
      }).join("") + "</div>" +
      (rest.length ? '<details class="pv-moref"><summary>' + rest.length + " more findings</summary>" + rest.map(function (f) { return '<div class="pv-frow"><span class="pv-fctx2">' + esc(f.ctx) + ": " + esc(f.ans) + "</span><div>" + factLine(f, false) + '<p class="pv-fs">' + srcLink(f.s) + "</p></div></div>"; }).join("") + "</details>" : "") + "</div>";
  }
  function render() {
    var n = state.qs.length + 1, i = state.i, nq = state.qs.length, gl = state.label.toLowerCase();
    var bar = '<div class="pv-qbar" aria-hidden="true"><i style="width:' + Math.round(i / n * 100) + '%"></i></div>';
    var intro = (i === 0 ? goalPicker() : "") + (i === 0 ? '<div class="pv-qintro"><p class="pv-qih">Find the ' + esc(gl) + ' treatment that fits you</p><p class="pv-qit">Answer ' + nq + " short questions. Your answers pick the products, with real prices.</p>" + '<p class="pv-qit-m">' + nq + " short questions. Your answers pick the products.</p></div>" : "");
    if (i < nq) {
      var q = state.qs[i];
      var opts = q.o.map(function (o, k) {
        return '<button type="button" class="pv-opt" aria-pressed="' + (state.a[i] === o) + '"><span class="pv-key">' + String.fromCharCode(65 + k) + "</span>" + o + "</button>";
      }).join("");
      quiz.innerHTML = intro + bar + '<div class="pv-step"><p class="pv-qmeta"><span>Question ' + (i + (document.querySelector('#goals.gs') ? 2 : 1)) + " of " + (nq + (document.querySelector('#goals.gs') ? 1 : 0)) + '</span><span class="pv-arrow">→</span><span>' + state.label + '</span></p>' +
        '<h3 class="pv-q pv-tip" tabindex="0" data-tip="Choose one. You can also press the letter (A, B, C…).">' + q.q + "</h3>" + (q.h ? '<p class="pv-qhelp">' + q.h + "</p>" : "") +
        '<div class="pv-opts' + (q.o.every(function (o) { return o.length <= 14; }) && q.o.length > 2 ? " pv-opts-short" : "") + '">' + opts + "</div></div>" + storyPanel(false) + nav();
      $$(".pv-opt", quiz).forEach(function (b, k) {
        b.addEventListener("click", function () {
          state.a[i] = q.o[k]; state.a.length = i + 1; $$(".pv-opt", quiz).forEach(function (x) { x.setAttribute("aria-pressed", x === b); });
          setTimeout(function () { state.i++; render(); }, 240);
        });
      });
    } else {
      var fs = facts();
      quiz.innerHTML = bar.replace(/width:\d+%/, "width:100%") + '<div class="pv-step"><div class="pv-donerow"><p class="pv-qmeta"><span>Done</span><span class="pv-arrow">→</span><span>' + state.label + '</span></p><button type="button" class="pvs-edit pvs-edit-top" id="pv-edit"><span aria-hidden="true">←</span> Change my answers</button></div>' +
        '</div>' + storyPanel(true) +
        '<div class="pvs-go"><button type="button" class="pv-big pvs-allbtn" id="pv-all2">Show all options <span aria-hidden="true">↓</span></button>' +
        '</div>' + nav(true);
      if (DATA) syncTable(state.goal, true);
      var mm = $("#pv-mailme", quiz); if (mm) mm.addEventListener("click", function () { openMail(true); });
      $("#pv-all2").addEventListener("click", function () { syncTable(state.goal, true); var w = $("#where"); if (w) w.scrollIntoView({ behavior: "smooth", block: "start" }); });
      $("#pv-edit").addEventListener("click", function () { state.i = 0; state.a = state.a.slice(); render(); quiz.scrollIntoView({ behavior: "smooth", block: "start" }); });
    }
    storyAfter();
    var tt = $(".pv-tale:not(.pv-tale-final) .pv-talet", quiz); if (tt) { tt.scrollTop = tt.scrollHeight; tt.classList.toggle("pv-long", tt.scrollHeight > tt.clientHeight + 2); }
    var gs = $("#pv-gsel", quiz); if (gs) gs.addEventListener("change", function () { var b = $('.goal-item[data-goal="' + gs.value + '"]'); if (b) b.click(); });
    var back = $(".pv-back", quiz); if (back) back.addEventListener("click", function () { state.i--; state.a.length = state.i; render(); });
    var sk = $(".pv-skip", quiz); if (sk) sk.addEventListener("click", function (e) { e.preventDefault(); finish(); });
  }
  /* optional email, only after the click: a small window with "skip" as an equal choice */
  function openMail(inline) {
    var old = $(".pv-emodal"); if (old) old.remove();
    var m = document.createElement("div"); m.className = "pv-emodal";
    m.innerHTML = '<div class="pv-mbox" role="dialog" aria-modal="true" aria-labelledby="pv-mh"><button type="button" class="pv-mx" aria-label="' + (inline ? "Close" : "Close and show results") + '">×</button>' +
      (inline ? '<p class="pv-mh" id="pv-mh">Email me ' + (pickWords().short === "best option" ? "this option" : "these " + pickWords().short.replace(/ best .*/, "")) + '</p><p class="pv-mt">We send your story and the products, and tell you when their prices change.</p>'
        : '<p class="pv-mh" id="pv-mh">Your ' + pickWords().short + ' ' + (pickWords().short === "best option" ? "is" : "are") + ' ready</p><p class="pv-mt">Want a copy by email? We will also tell you when their prices change. This is optional.</p>') +
      '<form class="pv-mform" novalidate><label for="pv-mmail">Email</label><input class="input" id="pv-mmail" type="email" autocomplete="email" placeholder="you@email.com">' +
      '<p class="pv-merr" hidden>Please check the email address.</p>' +
      '<label class="pv-consent"><input type="checkbox" id="pv-mok" checked><span>Email me my results and price changes for ' + esc(state.label.toLowerCase()) + '. Unsubscribe anytime. <a href="/privacy/">Privacy</a></span></label>' +
      '<button type="submit" class="pv-big pv-big-main">' + (inline ? "Send them to me" : "Email me and show results") + '</button><button type="button" class="pv-big pv-big-alt pv-mskip">' + (inline ? "Cancel" : "Skip, show my results") + "</button></form></div>";
    document.body.appendChild(m);
    var opener = document.activeElement;
    var close = function () { m.remove(); document.removeEventListener("keydown", onKey); if (!inline) finish(); else if (opener && opener.focus) opener.focus(); };
    var onKey = function (e) { if (e.key === "Escape") close(); };
    document.addEventListener("keydown", onKey);
    $(".pv-mx", m).addEventListener("click", close); $(".pv-mskip", m).addEventListener("click", close);
    m.addEventListener("click", function (e) { if (e.target === m) close(); });
    $(".pv-mform", m).addEventListener("submit", function (e) {
      e.preventDefault(); var v = $("#pv-mmail").value.trim();
      if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(v)) { $(".pv-merr", m).hidden = false; $("#pv-mmail").focus(); return; }
      close();
      if (inline) { var lk = $("#pv-mailme"); if (lk) lk.outerHTML = '<p class="pvs-sent" role="status">✓ We will send them to ' + esc(v) + ". Check your inbox to confirm.</p>"; }
    });
    setTimeout(function () { $("#pv-mmail").focus(); }, 30);
  }
  function nav(final) {
    return '<div class="pv-qnav">' + (state.i > 0 && !final ? '<button type="button" class="pv-back">← Back</button>' : "<span></span>") +
      (final ? "" : '<a href="#" class="pv-skip"><span class="pv-skl">Skip the questions, show all options</span><span class="pv-sks">Skip to all options</span></a>') + "</div>";
  }
  /* "your answers" as short lines, like "You are 45 to 54 years old." */
  function tidy(t) { return t.replace(/^You are /, "You're ").replace(/^You have /, "You've ").replace(/^You would /, "You'd ").replace(/ you are /g, " you're "); }
  /* the running story: [{i: question index it came from, t: sentence}] */
  function story() {
    var out = [], v = state.v, idx = function (k) { for (var i = 0; i < state.qs.length; i++) if (state.qs[i].k === k) return i; return -1; };
    var sexI = idx("sex"), ageI = idx("age"), mainI = idx("main"), durI = idx("dur");
    var sex = v("sex"), age = v("age");
    if (sex || age) {
      var who = sex === "Male" ? "a man" : sex === "Female" ? "a woman" : "";
      var ag = age ? (age === "Under 25" ? "under 25" : age === "65 or older" ? "65 or older" : AGETXT[age]) : "";
      var t = who ? "You're " + who + (ag ? (age === "Under 25" || age === "65 or older" ? ", " + ag : " aged " + ag) : "") + "." : ag ? "You're " + ag + (age === "Under 25" || age === "65 or older" ? "" : " years old") + "." : "";
      if (t) out.push({ i: Math.max(state.a[sexI] != null ? sexI : -1, state.a[ageI] != null ? ageI : -1), t: t });
    }
    if (mainI >= 0 && state.a[mainI] != null) {
      var q = state.qs[mainI], a = state.a[mainI], dur = v("dur");
      if (q.past && dur) out.push({ i: Math.max(mainI, durI), t: q.past(a) + " " + DURTXT[dur] + "." });
      else {
        out.push({ i: mainI, t: tidy(q.line ? q.line(a) : (function (x) { return x.charAt(0).toUpperCase() + x.slice(1) + "."; })(q.now(a))) });
        if (dur) out.push({ i: durI, t: "It has been going on " + DURTXT[dur] + "." });
      }
    }
    state.qs.forEach(function (q, i) { if (q.say && state.a[i] != null) out.push({ i: i, t: tidy(q.say(state.a[i])) }); });
    return out;
  }
  function lines() { return story().map(function (x) { return x.t; }); }

  /* three products per goal: each card picks one real plan from our price checks, paid partner first, then cheapest */
  var OK = "chip-ok", COS = "chip-info", PH = "chip-warn", NA = "chip-neutral";
  function T3(n, p, st, chip, why, extra) { var o = { n: n, p: p, st: st, chip: chip, why: why }; if (extra) for (var k in extra) o[k] = extra[k]; return o; }
  var DOC = T3("Talk to a doctor first", null, "No approved option", NA, "Nothing we track is FDA approved for this. A doctor can tell you what is proven for your case.", { doc: 1 });
  var RESEARCH = function (n, why, info) { return T3(n, null, "Research use only", NA, why, { research: 1, info: info }); };
  /* tags: a lab-only product is never "Recommended" or "Premium"; when one is shown, the doctor card is the recommendation */
  function tagFor(x, k, specs, tags) {
    if (x.research) return x.info || "For info only";
    if (x.tag) return x.tag;
    var n = specs.length, lab = specs.some(function (z) { return z.research; });
    if (x.doc) return n > 1 && k !== 1 && !lab ? "Ask first" : "Recommended";
    return tags[k] || "Recommended";
  }
  var PICKS = {
    hair: function (v) {
      if (v("sex") === "Female") return [
        T3("Oral minoxidil", { sub: "minoxidil", re: /oral|tablet/i, no: /finasteride|dutasteride/i }, "Prescription pill", PH, "Low-dose pill. Doctors prescribe it off-label for hair loss in women and men."),
        T3("Minoxidil for the scalp", { sub: "minoxidil", re: /serum|spray|foam|solution/i, no: /finasteride|dutasteride|tretinoin/i }, "Applied to the scalp", OK, "Minoxidil on the scalp is the FDA-approved drug for women's pattern hair loss.", { src: SRC.MIN }),
        T3("Minoxidil with spironolactone", { sub: "minoxidil", re: /spironolactone/i }, "Pharmacy-made", PH, "Adds spironolactone, which doctors prescribe off-label for women's hair loss.")];
      return [
        T3("Finasteride", { sub: "finasteride", rg: ["fda_approved"] }, "FDA approved", OK, "Approved for male hair loss. One pill a day stopped further loss in 83% of men in 2-year trials.", { src: SRC.FIN }),
        T3("Finasteride + minoxidil pill", { sub: "minoxidil", re: /finasteride/i, no: /dutasteride|solution|topical/i, form: /tablet|capsule/i }, "Pharmacy-made", PH, "Two proven drugs in one daily pill, made by a pharmacy on prescription.", { src: SRC.FIN }),
        T3("Finasteride + minoxidil for the scalp", { sub: "minoxidil", re: /finasteride/i, form: /topical|solution/i }, "Pharmacy-made", PH, "Goes on the scalp instead of being swallowed.")];
    },
    skin: function () { return [
      T3("GHK-Cu (copper peptide)", { sub: "ghk-cu", re: /^GHK-Cu$/ }, "Copper peptide", COS, "Studied in small lab and skin studies only."),
      T3("Tretinoin", null, "FDA approved", OK, "The most studied cream for wrinkles. Results after 3 to 6 months.", { sub: "prescription cream", none: 1 }),
      T3("Copper peptide cream", { sub: "ghk-cu", re: /cream/i }, "Pharmacy-made", PH, "GHK-Cu in a cream made by a pharmacy, on prescription.")]; },
    "weight-loss": function (v) {
      var sem = T3("Compounded semaglutide", { sub: "semaglutide", rg: ["compounded"] }, "Pharmacy-made", PH, "The lowest monthly price. Not FDA approved; made by a pharmacy.");
      var pill = T3("Foundayo (orforglipron)", { sub: "orforglipron", rg: ["fda_approved"] }, "FDA approved", OK, "Daily pill, approved April 2026. 12.4% average weight loss at the highest dose.", { src: SRC.FOUND });
      var zep = T3("Zepbound (tirzepatide)", { sub: "tirzepatide", rg: ["fda_approved"] }, "FDA approved", OK, "Brand-name weekly shot. 20.9% average weight loss in 72-week trials.", { src: SRC.TRI });
      if (v("form") === "Weekly injection") { pill.tag = "Pill option"; return [sem, zep, pill]; }
      return [sem, pill, zep];
    },
    muscle: function (v) {
      if (v("sport") === "Yes") return [T3("Talk to a sports doctor", null, "Banned in tested sport", NA, "WADA bans testosterone, growth-hormone releasers and BPC-157 at all times. A sports doctor can tell you what is allowed.", { doc: 1 })];
      if (v("sex") === "Female") return [T3("Sermorelin", { sub: "sermorelin", rg: ["compounded"] }, "Pharmacy-made", PH, "Raises your own growth hormone. No approved product is sold now."), DOC];
      return [
        T3("Testosterone (TRT) plan", { sub: "testosterone", re: /TRT 12-Month/i }, "Prescription", PH, "Only for men with low testosterone, after a blood test."),
        T3("Testosterone injection", { sub: "testosterone", rg: ["fda_approved"] }, "FDA approved", OK, "The approved treatment for low testosterone, after a blood test."),
        T3("Injection + oral TRT combo", { sub: "testosterone", rg: ["membership_or_bundle"] }, "Prescription", PH, "Two forms of testosterone in one plan.")];
    },
    recovery: function () { return [T3("BPC-157", { sub: "bpc-157", rg: ["compounded"] }, "Pharmacy-made", PH, "Popular, but tested in animals, not people. Banned in tested sport."), DOC,
      T3("TB-500", { sub: "tb-500", rg: ["compounded"] }, "Pharmacy-made", PH, "No trials in people. Banned in tested sport.")]; },
    libido: function (v) {
      if (v("sex") === "Female") return [T3("PT-141 (bremelanotide)", { sub: "bremelanotide", re: /^PT-141/i }, "Pharmacy-made", PH, "Same molecule as Vyleesi, approved for low desire in women before menopause."), DOC];
      return [T3("Sildenafil (Viagra)", { sub: "sildenafil", rg: ["fda_approved"] }, "FDA approved", OK, "Approved and cheap. Taken before sex."),
        T3("Tadalafil (Cialis)", { sub: "tadalafil", rg: ["fda_approved"], re: /^Generic/i }, "FDA approved", OK, "Lasts up to 36 hours, so less planning."),
        T3("Tadalafil + PT-141", { sub: "bremelanotide", re: /tadalafil/i }, "Pharmacy-made", PH, "Two drugs in one, on prescription.")];
    },
    longevity: function () { return [T3("NAD+", { sub: "nad-plus" }, "Pharmacy-made", PH, "Sold by clinics as shots or nasal spray. Benefits in people are unproven."), DOC,
      T3("Epitalon", { sub: "epitalon", rg: ["compounded"] }, "Pharmacy-made", PH, "Studied mostly in animals.")]; },
    "growth-hormone": function () { return [T3("Sermorelin", { sub: "sermorelin", rg: ["compounded"] }, "Pharmacy-made", PH, "Raises your own growth hormone. No approved product is sold now."),
      T3("Talk to a doctor first", null, "Needs a diagnosis", NA, "Growth hormone itself is approved only for a diagnosed deficiency. A doctor tests first.", { doc: 1 }),
      RESEARCH("CJC-1295", "Sold for lab use only. Banned in tested sport.")]; },
    sleep: function () { return [DOC, RESEARCH("DSIP", "The only sleep peptide we track. Sold for lab use only.", "Only sleep peptide")]; },
    energy: function () { return [T3("NAD+", { sub: "nad-plus" }, "Pharmacy-made", PH, "Sold by clinics as shots or nasal spray. Benefits in people are unproven."), DOC,
      T3("MOTS-c", { sub: "mots-c", rg: ["compounded"] }, "Pharmacy-made", PH, "Early research only.")]; },
    testosterone: function (v) {
      if (v("sex") === "Female") return [DOC];
      return [T3("Compounded testosterone", { sub: "testosterone", rg: ["compounded"] }, "Pharmacy-made", PH, "The lowest monthly price, on prescription."),
        T3("Testosterone injection", { sub: "testosterone", rg: ["fda_approved"] }, "FDA approved", OK, "The approved treatment, after a blood test."),
        T3("Injection + oral TRT combo", { sub: "testosterone", rg: ["membership_or_bundle"] }, "Prescription", PH, "Two forms of testosterone in one plan.")];
    }
  };
  function pickRow(p) {
    var s = p && DATA && DATA.subs[p.sub]; if (!s) return null;
    var rows = s.r.filter(function (r) {
      var txt = (r.d || "") + " " + r.it;
      return r.k === "clinic" && r.u && r.p && (!p.rg || p.rg.indexOf(r.rg) >= 0) && (!p.re || p.re.test(r.it)) && (!p.no || !p.no.test(r.it)) && (!p.form || p.form.test(txt));
    });
    function letter(r) { var c = (window.PV_CHECKS || {})[r.sl]; return r.fl || (c && c[1] === "0") ? 1 : 0; }
    rows.sort(function (a, b) { return letter(a) - letter(b) || (a.o ? 0 : 1) - (b.o ? 0 : 1) || a.p - b.p; });
    if (rows[0]) rows[0]._sub = p.sub;
    return rows[0] || null;
  }
  var TAGS = ["Cheapest", "Recommended", "Premium"];
  function niceDate(s) { var d = s ? new Date(s) : null; return d && !isNaN(d) ? d.toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric", timeZone: "UTC" }) : "Nov 21, 2026"; }
  function buyBtn(r) {
    return '<a class="pv-buy' + (r.o ? " pv-buy-aff" : "") + '" href="' + esc(r.u) + '" target="_blank" rel="' + (r.o ? "sponsored " : "") + 'noopener" data-out="' + esc(r.o || "") + '"' + (r.o ? ' data-tip="Paid link: the seller pays us a small fee if you buy. Your price stays the same." data-tiplink' : "") + ">" +
      (r.o ? "Buy at " : "Go to ") + esc(r.n) + '</a>' + "";
  }
  function finish() {
    state.done = true; quiz.hidden = true;
    var h = $(".fh-compare h2"); if (h) h.innerHTML = 'Your best options<span class="goal-t">: ' + state.label + "</span>";
    var res = document.createElement("div"); res.className = "pv-res"; res.innerHTML = '<p class="pv-load">Finding your options…</p>';
    quiz.parentNode.insertBefore(res, quiz);
    res.scrollIntoView({ behavior: "smooth", block: "start" });
    loadData().then(function () { drawResult(res); }).catch(function () { drawResult(res); });
  }
  function drawResult(res) {
    var v = state.v, specs = (PICKS[state.goal] || function () { return [DOC]; })(v);
    var ls = lines(), fs = facts(), budget = v("budget"), bmax = { "Under $50": 49.99, "$50–$100": 100, "$100–$250": 250 }[budget];
    var n = specs.length, tags = n === 3 ? TAGS : n === 2 ? ["Cheapest", "Recommended"] : ["Recommended"];
    T.picks = {}; T.picksGoal = state.goal;
    var cards = specs.map(function (x, k) {
      var r = x.p ? pickRow(x.p) : null, tag = tagFor(x, k, specs, tags);
      if (r) T.picks[r._sub + "|" + r.sl + "|" + r.it] = tag;
      var over = r && bmax && r.p > bmax;
      return '<article class="pv-card' + (tag === "Recommended" ? " pv-rec" : "") + '"><div class="pv-ctop"><span class="pv-tag pv-tag-' + tag.toLowerCase().replace(/\s+/g, "-") + '">' + tag + "</span>" + (over ? '<span class="pv-over">Above your budget</span>' : "") + "</div>" +
        "<h3>" + esc(x.n) + "</h3>" + chipTip(x.chip, x.st) +
        (r ? '<p class="pv-price">' + esc(r.pd) + "<small>at " + esc(r.n) + "</small></p>" : "") + '<p class="pv-why">' + esc(x.why) + "</p>" + (x.src ? '<p class="pv-cproof">Proof: ' + srcLink(x.src) + "</p>" : "") +
        (r ? buyBtn(r) : x.research ? '<p class="pv-nolink">Sold for lab use only. We don\'t link to these shops.</p>' : x.none ? '<p class="pv-nolink">No seller in our price checks yet.</p>' : "") + "</article>";
    }).join("");
    var notes = [];
    if (v("rx") === "No, only without a prescription") notes.push(state.goal === "hair" ? "You want no prescription: minoxidil foam or liquid is sold at any U.S. pharmacy. The options below need an online doctor." : "You want no prescription, but the options below need one from an online doctor.");
    var NUM = ["", "one", "two", "three"], fsN = fs.length;
    res.innerHTML =
      '<div class="pv-reshd"><p class="pv-resh">' + (n === 1 ? "Your best option" : "Your " + NUM[n] + " best options") + '</p><button type="button" class="pv-again">Change answers</button></div>' +
      (ls.length ? chipLine("pv-chips pv-chips-sm") : "") +
      (notes.length ? '<p class="pv-note">' + esc(notes.join(" ")) + "</p>" : "") +
      '<div class="pv-cards pv-n' + n + '">' + cards + "</div>" +
      '<p class="pv-disc">Not medical advice. Prices checked by us on ' + esc(niceDate(DATA && DATA.checked)) + '. Green buttons are paid links: we may earn a commission, at no cost to you.</p>' +
      '<div class="pv-resact"><a class="btn btn-ink" href="#where" id="pv-all">Show all options</a>' +
      (fsN ? '<details class="pv-moref pv-why2"><summary>Why ' + pickWords().the + ": " + fsN + " findings from your answers</summary>" + fs.map(function (f) { return '<div class="pv-frow"><span class="pv-fctx2">' + esc(f.ctx) + ": " + esc(f.ans) + "</span><div>" + factLine(f, false) + '<p class="pv-fs">' + srcLink(f.s) + "</p></div></div>"; }).join("") + "</details>" : "") + "</div>";
    syncTable(state.goal, true);
    $(".pv-again", res).addEventListener("click", function () { T.picks = {}; reset(state.goal); quiz.scrollIntoView({ behavior: "smooth", block: "center" }); });
  }

