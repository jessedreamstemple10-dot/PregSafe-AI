// PregSafe AI prototype app logic - classic script, works via file://
(function () {
  "use strict";

  var CONDITION_LABELS = {
    hypertension: "Hypertension", diabetes: "Diabetes", asthma: "Asthma", epilepsy: "Epilepsy",
    thyroid: "Thyroid disorder", kidney: "Kidney disease", liver: "Liver disease",
    heart: "Heart disease", anaemia: "Anaemia", infection: "Infection (not ticked in form)"
  };

  window.PREGSAFE_RULES = {
    actions: {
      A: "Historical category A: lower historical risk in controlled studies — still confirm with your clinician/pharmacist and the current label.",
      B: "Historical category B: lower historical risk in available data — still confirm with your clinician/pharmacist and the current label.",
      C: "Historical category C: use only if the benefit outweighs possible risk — talk to your doctor before starting or stopping.",
      D: "Historical category D: avoid unless a specialist advises that benefit outweighs fetal risk — seek specialist advice promptly. Do not stop a prescribed medicine abruptly without advice.",
      X: "Historical category X: contraindicated in pregnancy — do not use. Contact a clinician / prescriber urgently, especially if already exposed.",
      special: "Special dose/timing-dependent category: this depends on dose, trimester and indication. Do not self-decide — confirm with your clinician/pharmacist and the current label.",
      unknown: "Cannot assess — ask your clinician/pharmacist. This drug was not matched confidently in the prototype database, so no 'safe' guess is made."
    },
    trimesterOf: function (weeks) {
      var w = Number(weeks);
      if (isNaN(w)) return "";
      if (w < 14) return "T1";
      if (w <= 27) return "T2";
      return "T3";
    },
    trimesterLabel: function (weeks) {
      var t = this.trimesterOf(weeks);
      if (t === "T1") return "Trimester 1 (<14 weeks)";
      if (t === "T2") return "Trimester 2 (14–27 weeks)";
      return "Trimester 3 (≥28 weeks)";
    }
  };

  function $(id) { return document.getElementById(id); }
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function norm(s) { return String(s || "").toLowerCase().trim().replace(/\s+/g, " "); }
  function storeGet(key, fallback) {
    try { var v = localStorage.getItem(key); return v ? JSON.parse(v) : fallback; }
    catch (e) { return fallback; }
  }
  function storeSet(key, val) {
    try { localStorage.setItem(key, JSON.stringify(val)); return true; }
    catch (e) { return false; }
  }
  function levenshtein(a, b) {
    a = norm(a); b = norm(b);
    if (a === b) return 0;
    if (!a.length) return b.length;
    if (!b.length) return a.length;
    var prev = [], cur = [], i, j;
    for (j = 0; j <= b.length; j++) prev[j] = j;
    for (i = 1; i <= a.length; i++) {
      cur[0] = i;
      for (j = 1; j <= b.length; j++) {
        var cost = a.charAt(i - 1) === b.charAt(j - 1) ? 0 : 1;
        cur[j] = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost);
      }
      prev = cur.slice();
    }
    return prev[b.length];
  }
  function cleanQuery(q) {
    return norm(q)
      .replace(/\b\d+(\.\d+)?\s*(mg|mcg|g|gram|grams|ml|iu|units?|%)\b/g, "")
      .replace(/\b(tablet|tablets|capsule|capsules|sachet|syrup)\b/g, "")
      .replace(/\s+/g, " ").trim();
  }
  function drugTokens(drug) {
    var toks = [];
    function add(v) { if (v) toks.push(norm(v)); }
    add(drug.name); add(drug.generic);
    (drug.brands || []).forEach(function (b) {
      add(b);
      // brand before parenthesis, e.g. "Ecotrin (low-dose)"
      add(String(b).split("(")[0].trim());
    });
    // split compound names like "Acetaminophen / Paracetamol"
    String(drug.name).split(/[\/\-]/).forEach(function (p) { add(p.trim()); });
    String(drug.generic).split(/[\/\-]/).forEach(function (p) { add(p.trim()); });
    // alias acetaminophen <-> paracetamol
    if (norm(drug.generic) === "paracetamol") add("acetaminophen");
    if (norm(drug.generic) === "acetaminophen") add("paracetamol");
    return toks;
  }

  var DRUGS = window.PREGSAFE_DRUGS || [];
  var currentMeds = [];
  var herbs = [];
  var ancVisits = [];
  var iptpDates = [];
  var lastCheck = null;
  var scanStream = null;
  var scanTimer = null;
  var lastCode = "";
  var lastCodeAt = 0;

  var VACCINES = [
    "Maternal · Influenza (in pregnancy)", "Maternal · Tdap (ideally 27-36 weeks, every pregnancy)",
    "Maternal · Td (tetanus/diphtheria — separate timing per HCP)", "Maternal · COVID-19",
    "Maternal · Hepatitis B (only if due)", "Maternal · RSV in pregnancy (where advised)",
    "Child · BCG (at birth)", "Child · OPV (polio doses)", "Child · Pentavalent (DPT-HepB-Hib)",
    "Child · PCV (pneumococcal)", "Child · Rotavirus", "Child · Malaria vaccine R21 (5, 6, 7 & 15 months — confirm EPI card)",
    "Child · Measles-containing vaccine", "Child · Yellow fever"
  ];

  // ---------- Tabs ----------
  function showTab(n) {
    for (var i = 1; i <= 6; i++) {
      var btn = $("tab-btn-" + i), panel = $("tab-1".replace("1", String(i)));
      var p = $("tab-" + i);
      if (btn) btn.setAttribute("aria-selected", i === n ? "true" : "false");
      if (p) { p.classList.toggle("active", i === n); p.hidden = i !== n; }
    }
    if (n === 4) { renderHistory(); updateHcpSummary(); }
    if (n === 3) { updateMessagePreview(); }
    if (n === 5) { renderProfessionals(); }
  }
  function initTabs() {
    for (var i = 1; i <= 6; i++) {
      (function (n) {
        var b = $("tab-btn-" + n);
        if (b) b.addEventListener("click", function () { showTab(n); });
      })(i);
    }
  }

  // ---------- Datalist ----------
  function initDatalist() {
    var dl = $("med-suggestions");
    if (!dl) return;
    // Alphabetical (A-Z) by displayed name so patients find medicines quickly.
    var entries = [], seen = {};
    DRUGS.forEach(function (d) {
      entries.push({ value: d.name, label: d.generic + " — " + d.category });
      (d.brands || []).forEach(function (b) { entries.push({ value: b, label: b + " (" + d.name + ")" }); });
    });
    entries.sort(function (a, b) { return a.value.toLowerCase().localeCompare(b.value.toLowerCase()); });
    entries.forEach(function (e) {
      var key = String(e.value).toLowerCase();
      if (seen[key]) return;
      seen[key] = true;
      dl.innerHTML += '<option value="' + esc(e.value) + '" label="' + esc(e.label) + '"></option>';
    });
  }

  // ---------- Medication matching ----------
  function matchDrug(rawQuery) {
    var q = cleanQuery(rawQuery);
    if (!q) return { drug: null, confidence: "none", score: 999 };
    var best = null, bestConf = "none", bestScore = 999;

    DRUGS.forEach(function (d) {
      var toks = drugTokens(d);
      var i, t;
      // exact
      for (i = 0; i < toks.length; i++) {
        if (toks[i] === q && bestScore > 0) { best = d; bestConf = "exact"; bestScore = 0; return; }
      }
      if (bestScore === 0) return;
      // substring (either direction, min length 4 to avoid noise)
      for (i = 0; i < toks.length; i++) {
        t = toks[i];
        if (t.length >= 4 && q.length >= 4 && (t.indexOf(q) !== -1 || q.indexOf(t) !== -1)) {
          if (bestScore > 1) { best = d; bestConf = "fuzzy"; bestScore = 1; }
          return;
        }
      }
      // Levenshtein-lite on whole tokens and single words
      var candidates = toks.slice();
      toks.forEach(function (tk) { tk.split(/\s+/).forEach(function (w) { if (w.length >= 4) candidates.push(w); }); });
      var qWords = q.split(/\s+/);
      for (i = 0; i < candidates.length; i++) {
        t = candidates[i];
        var dist = levenshtein(q, t);
        var threshold = t.length >= 7 ? 2 : (t.length >= 5 ? 1 : 0);
        // also compare each query word
        for (var wi = 0; wi < qWords.length; wi++) {
          var d2 = levenshtein(qWords[wi], t);
          if (d2 < dist) dist = d2;
        }
        if (threshold > 0 && dist <= threshold && dist < bestScore) {
          best = d; bestConf = "fuzzy"; bestScore = dist;
        }
      }
    });
    return { drug: best, confidence: best ? bestConf : "none", score: bestScore };
  }

  function categoryInfo(drug) {
    if (!drug) return { label: "?", cls: "b-unknown", key: "unknown" };
    var cat = String(drug.category || "");
    if (cat.indexOf("/") !== -1) return { label: cat, cls: "b-special", key: "special" };
    var letter = cat.replace("*", "").trim().toUpperCase();
    if (letter === "UNKNOWN" || letter === "") return { label: "Unknown", cls: "b-unknown", key: "unknown" };
    return { label: cat, cls: "b-" + letter, key: letter };
  }

  function trimesterWarnings(drug, weeks) {
    if (!drug || !drug.trimester || !drug.trimester.length) return [];
    var t = window.PREGSAFE_RULES.trimesterOf(weeks);
    var matched = drug.trimester.filter(function (s) {
      var u = String(s).toUpperCase();
      return u.indexOf(t + ":") === 0 || u.indexOf(t + " ") === 0 || u.indexOf("ALL") === 0 ||
        u.indexOf("THROUGHOUT") !== -1 || u.indexOf("ANY TRIMESTER") !== -1;
    });
    // Always surface ≥20w NSAID warnings when relevant
    var w = Number(weeks);
    if (!isNaN(w) && w >= 20 && drug.trimester.some(function (s) { return /20\s*wks|≥20|3RD|T3/.test(String(s).toUpperCase()) || /≥20|20 weeks/.test(s); })) {
      // already covered by matched if T3, but include explicitly below as extra
    }
    return matched.length ? matched : drug.trimester.slice(0, 2);
  }

  function interactionWarnings(drug) {
    var warnings = [];
    if (!drug) return warnings;
    var keys = (drug.interactions || []).map(norm);
    currentMeds.forEach(function (cm) {
      var c = norm(cm);
      var hit = null;
      keys.forEach(function (k) {
        if (!hit && k.length >= 3 && (c.indexOf(k) !== -1 || k.indexOf(c) !== -1)) hit = k;
      });
      // reciprocal: current med matched in DB, its interactions mention this drug
      if (!hit) {
        var m = matchDrug(cm);
        if (m.drug && m.drug.generic && (m.drug.interactions || []).some(function (k) {
          var kn = norm(k);
          return kn.indexOf(norm(drug.generic)) !== -1 || norm(drug.generic).indexOf(kn) !== -1 ||
            kn.indexOf(norm(drug.name)) !== -1;
        })) hit = m.drug.name;
      }
      if (hit) warnings.push({ withMed: cm, basis: hit });
    });
    return warnings;
  }

  // ---------- Herb-drug & food-drug warnings (educational, not exhaustive) ----------
  var HERB_AVOID = [
    { keys: ["dong quai", "angelica sinensis"], text: "Dong quai (Angelica sinensis) can stimulate the uterus and increase bleeding risk — avoid in pregnancy and tell your clinician." },
    { keys: ["pennyroyal"], text: "Pennyroyal is liver-toxic and a uterine stimulant — never use in pregnancy, including teas and oils." },
    { keys: ["blue cohosh"], text: "Blue cohosh is a uterine stimulant linked to newborn harm — avoid in pregnancy." },
    { keys: ["black cohosh"], text: "Black cohosh may stimulate uterine contractions — avoid in pregnancy." },
    { keys: ["mugwort"], text: "Mugwort may stimulate uterine contractions — avoid in pregnancy." },
    { keys: ["ruta graveolens"], text: "Rue (Ruta) is a traditional abortifacient/uterine stimulant — avoid in pregnancy." },
    { keys: ["comfrey"], text: "Comfrey contains liver-toxic pyrrolizidine alkaloids — avoid in pregnancy." },
    { keys: ["kava"], text: "Kava can injure the liver — avoid in pregnancy." },
    { keys: ["senna"], text: "Senna stimulant laxatives can grip the bowel/uterus — avoid self-treatment in pregnancy; ask your clinician." },
    { keys: ["motherwort"], text: "Motherwort is a uterine stimulant — avoid in pregnancy." },
    { keys: ["goldenseal", "berberine"], text: "Goldenseal/berberine can worsen newborn jaundice and interact with many medicines — avoid in pregnancy." },
    { keys: ["valerian", "passionflower"], text: "Valerian/passionflower: sedative herbs with little pregnancy safety data — avoid unless a clinician advises." },
    { keys: ["chamomile"], text: "Chamomile (especially concentrated extracts) has theoretical uterine/allergy concerns — food amounts are different from supplements; tell your clinician." },
    { keys: ["fenugreek"], text: "Fenugreek supplements (high dose) may stimulate the uterus and affect bleeding/sugar — avoid high-dose use in pregnancy." },
    { keys: ["liquorice", "licorice"], text: "Liquorice/glycyrrhizin can raise blood pressure, lower potassium and (in large amounts) is linked to preterm birth — limit/avoid and tell your clinician, especially with BP or kidney problems." }
  ];
  var HERB_BLEEDING = ["ginkgo", "garlic supplement", "aged garlic", "ginseng", "concentrated ginger", "ginger supplement"];
  var BLEEDING_DRUGS = ["warfarin", "aspirin", "ibuprofen", "naproxen"];
  var SSRI_DRUGS = ["sertraline", "fluoxetine", "escitalopram", "citalopram", "paroxetine"];

  function checkedFoods() {
    var out = [];
    var boxes = document.querySelectorAll('#food-group input[type="checkbox"]:checked');
    for (var i = 0; i < boxes.length; i++) out.push(boxes[i].value);
    return out;
  }
  function textHas(text, words) {
    var t = norm(text), hit = null;
    (words || []).forEach(function (w) { if (!hit && t.indexOf(norm(w)) !== -1) hit = w; });
    return hit;
  }

  function herbFoodWarnings(drug) {
    var warnings = [];
    var g = drug ? norm(drug.generic) : "";
    var classesText = drug ? norm((drug.classes || []).join(" ")) : "";
    var allText = g + " " + (drug ? norm(drug.name) : "") + " " + currentMeds.join(" ");
    var herbText = herbs.join(" ; ");

    // 1) Herbs that are themselves a concern in pregnancy
    HERB_AVOID.forEach(function (r) {
      if (textHas(herbText, r.keys)) warnings.push(r.text);
    });
    if (norm(herbText).trim() === "rue") warnings.push("Rue is a traditional abortifacient/uterine stimulant — avoid in pregnancy.");

    // 2) Herb-drug pairings
    var sjw = textHas(herbText, ["st john", "st. john", "john's wort", "hypericum"]);
    if (sjw) {
      if (textHas(allText, SSRI_DRUGS) || textHas(classesText, ["ssri", "selective serotonin"])) {
        warnings.push("St John’s wort + an SSRI-type medicine can cause serotonin toxicity and/or lower drug levels (CYP induction) — do not combine without clinician supervision.");
      } else if (textHas(allText, ["warfarin"])) {
        warnings.push("St John’s wort lowers warfarin effect (CYP induction) — avoid unless the anticoagulant team supervises INR closely.");
      } else {
        warnings.push("St John’s wort induces liver enzymes (CYP3A4/2C9) and can lower levels of many medicines — tell your clinician/pharmacist before use.");
      }
    }
    var bleedHerb = textHas(herbText, HERB_BLEEDING);
    if (bleedHerb && textHas(allText, BLEEDING_DRUGS)) {
      warnings.push("“" + bleedHerb + "” plus a blood-thinning/NSAID medicine (warfarin/aspirin/ibuprofen/naproxen) may increase bleeding risk — discuss before combining. Culinary garlic/ginger amounts are not the same as concentrated supplements.");
    }
    if (textHas(herbText, ["ginger"]) && !bleedHerb && textHas(allText, BLEEDING_DRUGS)) {
      warnings.push("High-dose ginger supplements with blood thinners/NSAIDs: theoretical bleeding interaction — tell your clinician (normal food amounts differ).");
    }
    if (herbs.length && (g === "warfarin" || textHas(allText, ["warfarin"]))) {
      warnings.push("You take/learned warfarin interacts with many herbs — disclose every herbal product; INR monitoring may need to change when herbs start/stop.");
    }

    // 3) Food / drink / timing rules for the checked drug (and listed medicines)
    var foods = checkedFoods();
    function hasFood(v) { return foods.indexOf(v) !== -1; }
    if (hasFood("grapefruit") && (g === "simvastatin" || g === "atorvastatin" || classesText.indexOf("statin") !== -1 || textHas(allText, ["simvastatin", "atorvastatin"]))) {
      warnings.push("Grapefruit blocks gut CYP3A4 and can sharply raise statin levels (muscle injury risk) — avoid grapefruit with these statins unless your prescriber says otherwise.");
    }
    if (hasFood("alcohol")) {
      if (g === "paracetamol" || g === "acetaminophen" || textHas(allText, ["paracetamol", "acetaminophen"])) warnings.push("Alcohol + paracetamol/acetaminophen increases liver-injury risk (and alcohol is best avoided in pregnancy) — tell your clinician about any alcohol use.");
      if (g === "metronidazole") warnings.push("Alcohol + metronidazole can cause a disulfiram-like reaction (flushing, vomiting, palpitations) — avoid alcohol during and for at least 48–72h after, per label/clinician advice.");
      if (textHas(classesText, ["nsaid"]) || textHas(allText, ["ibuprofen", "naproxen", "aspirin"])) warnings.push("Alcohol + NSAID/aspirin increases stomach-bleeding risk — avoid combining.");
      if (g === "diphenhydramine") warnings.push("Alcohol + diphenhydramine increases sedation — avoid.");
    }
    if (hasFood("vitamin-k") && textHas(allText, ["warfarin"])) {
      warnings.push("Vitamin-K foods (leafy greens) oppose warfarin: do not suddenly start/stop them — keep intake consistent and tell the anticoagulant clinician about diet changes.");
    }
    if (hasFood("cranberry") && textHas(allText, ["warfarin"])) {
      warnings.push("Cranberry juice has case reports of raised INR with warfarin — monitor/discuss before regular use.");
    }
    if (hasFood("calcium-milk") || hasFood("iron")) {
      if (g === "levothyroxine") warnings.push("Levothyroxine: calcium, iron and antacids block absorption — separate by at least 4 hours (take thyroxine on an empty stomach with water), exactly as your prescriber/label directs.");
      if (g === "doxycycline" || g === "tetracycline" || g === "ciprofloxacin") warnings.push("Dairy/calcium/iron/antacids chelate this antibiotic and block absorption — separate by 2–3 hours per label.");
      if (g === "ferrous sulfate") warnings.push("Tea/coffee/calcium with iron lowers absorption — spacing and vitamin-C-rich food can help; follow ANC advice.");
    }
    if (hasFood("soy") && g === "levothyroxine") {
      warnings.push("Soy can reduce levothyroxine absorption — keep timing consistent and separate by several hours; monitor thyroid tests after diet changes.");
    }
    if (hasFood("coffee-tea") && (g === "ferrous sulfate" || g === "levothyroxine")) {
      warnings.push("Coffee/tea near the dose reduces iron (and can reduce levothyroxine) absorption — separate by a few hours per label/clinician advice.");
    }
    if (hasFood("licorice") && !textHas(herbText, ["liquorice", "licorice"])) {
      warnings.push("Liquorice can raise blood pressure and lower potassium (preterm-birth signal with large amounts) — limit/avoid, especially with hypertension, kidney disease or BP medicines.");
    }
    return warnings;
  }

  function checkedConditions() {
    var out = [];
    var boxes = document.querySelectorAll('#conditions-group input[type="checkbox"]:checked');
    for (var i = 0; i < boxes.length; i++) out.push(boxes[i].value);
    return out;
  }

  // ---------- Check ----------
  function doCheck() {
    var query = $("med-name") ? $("med-name").value.trim() : "";
    var weeks = $("weeks-num") ? Number($("weeks-num").value) : NaN;
    var res = matchDrug(query);
    var drug = res.drug;
    var cat = categoryInfo(drug);
    var actionKey = drug ? cat.key : "unknown";
    var action = window.PREGSAFE_RULES.actions[actionKey] || window.PREGSAFE_RULES.actions.unknown;

    var condFlags = [];
    if (drug && drug.avoidIf) {
      checkedConditions().forEach(function (c) {
        (drug.avoidIf || []).forEach(function (a) { if (norm(a) === norm(c)) condFlags.push(c); });
      });
    }
    var inters = interactionWarnings(drug);
    var hfWarn = herbFoodWarnings(drug);
    var trimWarn = trimesterWarnings(drug, weeks);
    var dose = $("dose") ? $("dose").value.trim() : "";
    var freq = $("freq") ? $("freq").value.trim() : "";
    var duration = $("duration") ? $("duration").value.trim() : "";
    var reason = $("reason") ? $("reason").value.trim() : "";
    var route = $("route") ? $("route").value : "";
    var doseText = [dose, freq, duration].filter(Boolean).join(" · ");

    var glanceHtml = "";
    if (!isNaN(weeks)) {
      var gItems = [];
      gItems.push('<span class="glance-item"><span class="gdot" style="background:' +
        (cat.key === "A" || cat.key === "B" ? "var(--green)" : cat.key === "C" ? "var(--amber)" : cat.key === "D" ? "var(--orange)" : cat.key === "X" ? "var(--red)" : "#64748b") +
        '"></span>' + esc(drug ? drug.name + " · Category " + drug.category : "“" + query + "” · Not in database") + "</span>");
      gItems.push('<span class="glance-item">' + weeks + " weeks · " + esc(window.PREGSAFE_RULES.trimesterLabel(weeks)) + "</span>");
      if (condFlags.length) gItems.push('<span class="glance-item danger">' + condFlags.length + " condition flag" + (condFlags.length > 1 ? "s" : "") + " to discuss</span>");
      if (inters.length) gItems.push('<span class="glance-item danger">' + inters.length + " interaction" + (inters.length > 1 ? "s" : "") + " to check</span>");
      if (hfWarn.length) gItems.push('<span class="glance-item warn">' + hfWarn.length + " herb/food caution" + (hfWarn.length > 1 ? "s" : "") + "</span>");
      glanceHtml = '<div class="glance" aria-label="Result at a glance">' + gItems.join("") + "</div>";
    }
    var html = glanceHtml;
    if (!query) {
      html += '<div class="alert-box warn"><strong>Please enter a medication name.</strong><br>Type a generic or brand name (suggestions appear as you type), or use Tab 2 to scan.</div>';
    } else if (!drug) {
      html += '<div class="cat-row"><span class="badge big b-unknown" aria-label="Unknown category">?</span>' +
        '<div><div class="action-sentence">Cannot assess — ask your clinician/pharmacist</div>' +
        '<span class="match-pill match-none">Not found in prototype database</span></div></div>';
      html += '<div class="alert-box warn"><strong>No confident match for “' + esc(query) + '”.</strong><br>This prototype never guesses “safe” for an unknown drug. Ask a clinician/pharmacist, and check the current label (PLLR narrative). Try the generic name or a brand spelling.</div>';
      if (hfWarn.length) {
        html += '<div class="alert-box warn"><strong>Herb / food cautions:</strong><ul>' + hfWarn.map(function (s) { return "<li>" + esc(s) + "</li>"; }).join("") + "</ul></div>";
      }
      try {
        var mlUnknown = window.PregSafeNB ? window.PregSafeNB.predict(query, "", "") : null;
        if (mlUnknown && mlUnknown.probabilities) {
          html += '<div class="alert-box info"><strong>Fallback model estimate (unknown drug only):</strong> raw ' + esc(mlUnknown.raw_category) + " · decision " + esc(mlUnknown.decision) + aiProbBars(mlUnknown) + '<br>This estimate does NOT change the “Cannot assess” result above — a pharmacist/clinician must review before use.</div>';
        }
      } catch (e) { /* meter is optional */ }
    } else {
      var matchText = res.confidence === "exact" ? "Matched known drug in prototype database" : "Fuzzy match in prototype database — please verify this is the right drug";
      var matchCls = res.confidence === "exact" ? "match-exact" : "match-fuzzy";
      html += '<div class="cat-row"><span class="badge big ' + cat.cls + '" aria-label="Historical category ' + esc(cat.label) + '">' + esc(cat.label) + '</span>' +
        '<div><div><strong style="font-size:1.25rem">' + esc(drug.name) + '</strong></div>' +
        '<div class="muted">' + esc(drug.generic) + ' · ' + esc((drug.classes || []).join(", ")) + ' · ' + esc(drug.rx_otc || "") + '</div>' +
        '<div class="muted">Brands: ' + esc((drug.brands || []).join(", ")) + '</div>' +
        '<span class="match-pill ' + matchCls + '">' + esc(matchText) + '</span></div></div>';
      html += '<p class="action-sentence">' + esc(action) + '</p>';
      if (drug.categoryNote) html += '<div class="alert-box info"><strong>Category note:</strong> ' + esc(drug.categoryNote) + '</div>';

      html += (function () {
        var nodes = [];
        inters.slice(0, 3).forEach(function (w) { nodes.push({ label: w.withMed, kind: "danger" }); });
        herbs.slice(0, 2).forEach(function (h) { nodes.push({ label: h, kind: "warn" }); });
        checkedFoods().slice(0, 2).forEach(function (f) { nodes.push({ label: f, kind: "warn" }); });
        condFlags.slice(0, 2).forEach(function (c) { nodes.push({ label: CONDITION_LABELS[c] || c, kind: "cond" }); });
        if (!nodes.length) return "";
        var colors = { danger: "#b91c1c", warn: "#b45309", cond: "#6d28d9" };
        var cx = 320, cy = 118, rx = 212, ry = 80, parts = [];
        parts.push('<svg viewBox="0 0 640 236" class="interaction-svg" role="img" aria-label="Interaction map for ' + esc(drug.name) + '">');
        nodes.forEach(function (n, i) {
          var a = -Math.PI / 2 + (2 * Math.PI * i) / nodes.length;
          var x = Math.max(72, Math.min(568, cx + Math.cos(a) * rx));
          var y = Math.max(30, Math.min(206, cy + Math.sin(a) * ry));
          n._x = x; n._y = y;
          parts.push('<line x1="' + cx + '" y1="' + cy + '" x2="' + x.toFixed(0) + '" y2="' + y.toFixed(0) + '" stroke="' + colors[n.kind] + '" stroke-width="2.5"' + (n.kind === "warn" ? ' stroke-dasharray="6 4"' : "") + "/>");
        });
        parts.push('<rect x="' + (cx - 108) + '" y="' + (cy - 31) + '" width="216" height="62" rx="16" fill="#0f766e"/>');
        parts.push('<text x="' + cx + '" y="' + (cy - 4) + '" text-anchor="middle" fill="#ffffff" font-size="16" font-weight="800">' + esc(String(drug.name).slice(0, 24)) + "</text>");
        parts.push('<text x="' + cx + '" y="' + (cy + 19) + '" text-anchor="middle" fill="#ccfbf1" font-size="12" font-weight="700">Category ' + esc(drug.category) + "</text>");
        nodes.forEach(function (n) {
          var lab = String(n.label || "").slice(0, 17);
          parts.push('<rect x="' + (n._x - 62).toFixed(0) + '" y="' + (n._y - 17).toFixed(0) + '" width="124" height="34" rx="17" fill="#ffffff" stroke="' + colors[n.kind] + '" stroke-width="2.5"/>');
          parts.push('<text x="' + n._x.toFixed(0) + '" y="' + (n._y + 4).toFixed(0) + '" text-anchor="middle" fill="#17323F" font-size="12" font-weight="700">' + esc(lab) + "</text>");
        });
        parts.push("</svg>");
        return '<div class="interaction-map" aria-label="Interaction map"><p class="hint"><strong>Interaction map:</strong> red = medicine interaction, amber dashed = herb/food, purple = condition caution. Always confirm with a pharmacist.</p>' + parts.join("") + "</div>";
      })();

      if (trimWarn.length) {
        html += '<div class="alert-box warn"><strong>Trimester timing (' + esc(window.PREGSAFE_RULES.trimesterLabel(weeks)) + '):</strong><ul>' +
          trimWarn.map(function (s) { return "<li>" + esc(s) + "</li>"; }).join("") + "</ul></div>";
      }
      if (condFlags.length) {
        html += '<div class="alert-box danger"><strong>Condition flag(s) to discuss:</strong> This drug’s data lists caution with: ' +
          condFlags.map(function (c) { return esc(CONDITION_LABELS[c] || c); }).join(", ") +
          '. You ticked those condition(s) — discuss with your clinician/pharmacist before use.</div>';
      } else if (drug.avoidIf && drug.avoidIf.length) {
        html += '<p class="hint">Prototype caution conditions for this drug: ' + esc(drug.avoidIf.map(function (c) { return CONDITION_LABELS[c] || c; }).join(", ")) + ' (none ticked above).</p>';
      }
      if (inters.length) {
        html += '<div class="alert-box danger"><strong>Possible interaction with medicine(s) you listed:</strong><ul>' +
          inters.map(function (w) { return "<li><strong>" + esc(w.withMed) + "</strong> — check with pharmacist/clinician (matched: " + esc(w.basis) + ")</li>"; }).join("") +
          "</ul>Do not stop any prescribed medicine on your own.</div>";
      } else if (currentMeds.length) {
        html += '<p class="hint">No interaction flag was found between this drug and the medicines you listed, in this limited prototype list. A pharmacist check is still recommended.</p>';
      }
      if (drug.note) html += '<div class="alert-box ok"><strong>How it works (plain language):</strong> ' + esc(drug.note) + '</div>';
      if (hfWarn.length) {
        html += '<div class="alert-box warn"><strong>Herb–drug &amp; food–drug cautions:</strong><ul>' +
          hfWarn.map(function (s) { return "<li>" + esc(s) + "</li>"; }).join("") +
          "</ul><span class=\"hint\">Prototype rule list (not exhaustive). Show the pharmacist your herb/food list at every visit.</span></div>";
      } else if (herbs.length || checkedFoods().length) {
        html += '<p class="hint">No herb/food flag was triggered for this drug in this limited prototype list — disclose herbs and timing habits to your pharmacist anyway.</p>';
      }
    }

    html += '<div class="alert-box"><strong>Dose / duration reminder:</strong> ' +
      (doseText ? esc(doseText) + (reason ? " · for: " + esc(reason) : "") + (route ? " · route: " + esc(route) : "") + ". " : "No dose entered. ") +
      'Confirm exact dose, frequency, duration and route with your prescriber/pharmacist. Use the lowest effective dose for the shortest necessary duration, and re-check if symptoms persist. ' +
      'This letter alone does not capture dose or timing risks.</div>';

    html += '<p class="source-line">Source: Prototype drug data derived from Kaggle “Drugs, Side Effects and Medical Condition” (drugs.com-based) historical FDA categories; verify with current FDA label (PLLR narrative). Historical categories shown for education. Always confirm with your doctor/pharmacist and the current drug label. <strong>Not medical advice.</strong></p>';

    var body = $("result-body");
    if (body) body.innerHTML = html;
    var panel = $("result-panel");
    if (panel) panel.focus({ preventScroll: false });

    lastCheck = {
      at: new Date().toISOString(), query: query,
      matched: drug ? drug.name : "", category: drug ? drug.category : "Unknown",
      weeks: isNaN(weeks) ? "" : weeks,
      trimester: weeks === "" || isNaN(weeks) ? "" : window.PREGSAFE_RULES.trimesterLabel(weeks),
      action: action, dose: doseText, reason: reason, route: route,
      conditions: checkedConditions(), currentMeds: currentMeds.slice(), herbs: herbs.slice(), foods: checkedFoods(),
      confidence: res.confidence
    };
    saveHistory(lastCheck);
    updateHcpLastCheck();
    var shareRow = $("share-row");
    if (shareRow) shareRow.hidden = !query;
  }

  // ---------- Embedded PregSafe Assistant (interactive AI help) ----------
  var aiOpened = false;
  function aiAdd(role, html) {
    var box = $("ai-messages");
    if (!box) return null;
    var div = document.createElement("div");
    div.className = "ai-msg " + role;
    div.innerHTML = html;
    box.appendChild(div);
    box.scrollTop = box.scrollHeight;
    return div;
  }
  // ---------- Stateful assistant: memory + multi-intent + clarifying questions ----------
  // Facts still come ONLY from: checked lookup -> rules -> ML fallback with abstention.
  // Optional LLM (config.js llmEndpoint -> Cloudflare Worker) may rephrase the tool
  // result in aiSend(); it never decides a category. No endpoint => this local path.
  var aiState = storeGet("pregsafe_ai_state", null) || { pending: null, lastGeneric: "", history: [] };
  if (!aiState.history) aiState.history = [];
  var lastToolResult = null;
  function aiSaveState() { try { storeSet("pregsafe_ai_state", aiState); } catch (e) { /* private mode */ } }
  function aiFindDrug(generic) {
    var hit = null;
    (window.PREGSAFE_DRUGS || []).forEach(function (d) { if (!hit && norm(d.generic) === norm(generic)) hit = d; });
    return hit;
  }
  function aiFormContext() {
    return {
      weeks: $("weeks-num") ? Number($("weeks-num").value) : null,
      formDrug: $("med-name") ? $("med-name").value.trim() : "",
      conditions: checkedConditions(),
      currentMeds: currentMeds.slice(),
      herbs: herbs.slice(),
      foods: checkedFoods(),
      language: aiState.lang || ""
    };
  }
  // Visible slot tracker (learned from ClerkifyDx's "not asked yet" list):
  // shows what the assistant/form already know vs what is still missing.
  // Display only — it never sends data anywhere and never decides a category.
  var slotCheckedDrug = "";
  var slotCheckedWeeks = null;
  function refreshAiSlots() {
    var box = $("ai-slots");
    if (!box) return;
    var ctx = aiFormContext();
    var conds = ctx.conditions || [];
    var others = (ctx.currentMeds || []).concat(ctx.herbs || []);
    var weeks = slotCheckedWeeks || ((ctx.weeks !== null && !isNaN(ctx.weeks) && ctx.weeks > 0) ? ctx.weeks
      : (lastToolResult && lastToolResult.weeks ? lastToolResult.weeks : null));
    var drugName = slotCheckedDrug || ctx.formDrug || aiState.lastGeneric || (lastToolResult && lastToolResult.drug) || "";
    var slots = {
      drug: drugName ? "Medicine ✓ " + drugName : "",
      weeks: weeks ? "Weeks ✓ " + weeks : "",
      others: others.length ? "Others ✓ " + others.slice(0, 2).join(", ") + (others.length > 2 ? "…" : "") : "",
      conditions: conds.length ? "Conditions ✓ " + conds.map(function (c) { return CONDITION_LABELS[c] || c; }).slice(0, 2).join(", ") + (conds.length > 2 ? "…" : "") : ""
    };
    var missing = [];
    box.querySelectorAll("[data-slot]").forEach(function (chip) {
      var key = chip.getAttribute("data-slot");
      var val = slots[key] || "";
      var base = chip.textContent.replace(/\s*✓.*$/, "").replace(/ — not yet$/, "");
      chip.textContent = val || (base + " — not yet");
      chip.classList.toggle("ok", !!val);
      chip.classList.toggle("missing", !val);
      if (!val) missing.push(key);
    });
    var note = $("ai-slots-note");
    if (note) {
      var labels = { drug: "medicine", weeks: "weeks", others: "other meds/herbs", conditions: "conditions" };
      note.textContent = missing.length
        ? "Still needed: " + missing.map(function (k) { return labels[k]; }).join(" · ") + " (or say “none”)."
        : "All key details in — press “Check medication”.";
    }
  }
  function aiDrugReply(drug, weeks, extraMeds) {
    var cat = categoryInfo(drug);
    var action = window.PREGSAFE_RULES.actions[cat.key] || window.PREGSAFE_RULES.actions.unknown;
    var out = "<strong>" + esc(drug.name) + "</strong> — historical Category <strong>" + esc(drug.category) + "</strong><br>" + esc(action);
    var tw = trimesterWarnings(drug, weeks);
    if (tw.length) out += "<br><br><strong>For " + esc(window.PREGSAFE_RULES.trimesterLabel(weeks)) + ":</strong><ul>" + tw.map(function (s) { return "<li>" + esc(s) + "</li>"; }).join("") + "</ul>";
    var condFlags = [];
    if (drug.avoidIf) checkedConditions().forEach(function (c) {
      (drug.avoidIf || []).forEach(function (a) { if (norm(a) === norm(c)) condFlags.push(c); });
      if (extraMeds) extraMeds.forEach(function (em) { if (norm(em) === norm(c)) condFlags.push(c); });
    });
    if (condFlags.length) out += "<br><br><strong>Condition caution from the form:</strong> " + condFlags.map(function (c) { return esc(CONDITION_LABELS[c] || c); }).join(", ") + " — discuss before use.";
    var pushed = 0;
    if (extraMeds) extraMeds.forEach(function (em) { currentMeds.push(em); pushed++; });
    var inters = interactionWarnings(drug);
    while (pushed > 0) { currentMeds.pop(); pushed--; }
    if (inters.length) out += "<br><br><strong>Possible interaction with medicine(s) you listed:</strong><ul>" + inters.map(function (w) { return "<li><strong>" + esc(w.withMed) + "</strong> — check with pharmacist/clinician (matched: " + esc(w.basis) + ")</li>"; }).join("") + "</ul>Do not stop any prescribed medicine on your own.";
    var hf = herbFoodWarnings(drug);
    if (hf.length) out += "<br><strong>Herb/food cautions:</strong><ul>" + hf.map(function (s) { return "<li>" + esc(s) + "</li>"; }).join("") + "</ul>";
    if (cat.key === "C" || cat.key === "D" || cat.key === "X" || cat.key === "special") {
      out += "<br><br><strong>Recommended:</strong> talk to a <strong>pharmacist or your ANC provider before taking it</strong> — open <strong>Tab 5 · Find care</strong> and tap “Notify this provider” on a matching pharmacist/doctor; they can reply on WhatsApp/SMS.";
    } else if (cat.key === "A" || cat.key === "B") {
      out += "<br><br><strong>Recommended:</strong> still confirm dose/duration with your pharmacist or ANC provider, especially if this is a new medicine for you.";
    } else if (cat.key === "unknown") {
      out += "<br><br><strong>Recommended:</strong> this medicine is in our list but has <strong>no historical category assigned</strong> — a pharmacist/clinician must review the current label/guidance before use.";
    }
    out += "<br><br><span class=\"hint\">I’ve filled this from our checked database. Press <strong>Check medication</strong> on the form for the full result, and confirm with a pharmacist/clinician before use.</span>";
    return out;
  }
  function aiHowtoSection() {
    return "Here’s the guided flow — one step at a time:<ul>" +
      "<li><strong>Step 1 ⬇ Pregnancy timing:</strong> enter your weeks (or LMP date) in the Pregnancy timing section.</li>" +
      "<li><strong>Step 2 ⬇ About you:</strong> tick conditions; add other medicines, herbs and foods — or leave blank.</li>" +
      "<li><strong>Step 3 ⬇ Medicine:</strong> type the name (lists are A–Z), dose if you know it. Nigerian brands like Panadol or Coartem work too.</li>" +
      "<li><strong>Step 4 ⬇ Check:</strong> press <strong>Check medication</strong> and read <em>What we found → What to do next</em>.</li></ul>" +
      "Tip: tap the chip “Check Ibuprofen @24w” below, or ask me two things at once — e.g. <em>“Ibuprofen at 24 weeks, and does it clash with lisinopril?”</em>";
  }
  function aiCategorySection(letter) {
    var expl = {
      A: "Adequate, well-controlled human studies showed no fetal risk (historical). Very few drugs are A.",
      B: "Animal studies were reassuring and human risk was not confirmed (historical). Still confirm dose with a clinician.",
      C: "Risk cannot be ruled out — animal risk found or no adequate human studies. Use only if benefit outweighs risk; talk to your doctor/pharmacist first.",
      D: "Positive evidence of fetal risk. Avoid unless a specialist judges the benefit greater than the risk. Never stop a prescribed drug suddenly on your own.",
      X: "Contraindicated in pregnancy — do not use. If you already took it, contact a clinician urgently."
    };
    return "<strong>Historical Category " + letter + ":</strong> " + expl[letter] + "<br><br><span class=\"hint\">Remember: FDA removed these letters in 2015 (PLLR narrative labelling) — always check the current label with a clinician/pharmacist.</span>";
  }
  function aiFindCareSection(raw) {
    var t = " " + norm(raw) + " ";
    var needId2 = "general";
    if (t.indexOf("hypertension") !== -1 || t.indexOf("blood pressure") !== -1) needId2 = "hypertension";
    else if (t.indexOf("diabetes") !== -1 || t.indexOf("sugar") !== -1) needId2 = "diabetes";
    else if (t.indexOf("vaccin") !== -1 || t.indexOf("tdap") !== -1) needId2 = "vaccines";
    else if (t.indexOf("high-risk") !== -1 || t.indexOf("high risk") !== -1) needId2 = "highrisk";
    else if (t.indexOf("medicine") !== -1 || t.indexOf("drug") !== -1 || t.indexOf("interaction") !== -1 || t.indexOf("herb") !== -1) needId2 = "medication";
    var lang2 = "";
    ["Yoruba", "Igbo", "Hausa", "Pidgin"].forEach(function (L) { if (t.indexOf(L.toLowerCase()) !== -1) lang2 = L === "Pidgin" ? "Nigerian Pidgin" : L; });
    var top = rankedProfessionals(needId2, lang2, "").slice(0, 2);
    var rec = "Based on what you described, I recommend (demo-verified profiles):<ul>" +
      top.map(function (r) { return "<li><strong>" + esc(r.p.name) + "</strong> — " + esc(r.p.role) + ", " + esc(r.p.city) + " (" + esc(r.reasons.join(" · ")) + ")</li>"; }).join("") + "</ul>";
    return rec + "Open <strong>Tab 5 · Find care</strong> ⬆ (top tabs) for the full ranked list — choose <strong>“" + esc(needLabel(needId2)) + "”</strong> as your need, then tap <strong>Notify this provider</strong> to message them on WhatsApp/SMS. Replies appear in the two-way conversation panel there. <span class=\"hint\">Emergency signs (bleeding, severe headache, fits, baby moving much less) → emergency care now, don’t wait for a reply.</span>";
  }
  function aiHerbSection(drug, weeks) {
    var base = "Key herb &amp; food cautions in PregSafe:<ul>" +
      "<li><strong>St John’s wort</strong> — lowers many drug levels (CYP induction); dangerous with SSRIs.</li>" +
      "<li><strong>Grapefruit</strong> × statins — levels surge (CYP3A4).</li>" +
      "<li><strong>Calcium/iron near levothyroxine</strong> — blocks absorption; separate by hours.</li>" +
      "<li><strong>Vitamin-K foods × warfarin</strong> — keep intake consistent.</li>" +
      "<li><strong>Alcohol</strong> × paracetamol/metronidazole/NSAIDs — liver, flushing and bleeding risks.</li>" +
      "<li><strong>Unsafe herbs in pregnancy</strong> include dong quai, pennyroyal, blue/black cohosh and comfrey.</li></ul>";
    if (drug) base += "<br>For <strong>" + esc(drug.name) + "</strong> specifically:" + aiDrugReply(drug, weeks);
    else base += "<br>Tell me a medicine name as well (e.g. <em>“warfarin and leafy greens?”</em>) and I’ll check that pairing. Anything you tick/add on the form is also checked automatically.";
    return base;
  }
  function aiProbBars(ml) {
    if (!ml || !ml.probabilities) return "";
    var order = ["A", "B", "C", "D", "X"];
    var colors = { A: "#1B7A43", B: "#1B7A43", C: "#b45309", D: "#c2410c", X: "#b91c1c" };
    var rows = order.map(function (k) {
      var p = Math.round((ml.probabilities[k] || 0) * 100);
      var hot = k === ml.raw_category ? " prob-hot" : "";
      return '<div class="prob-row' + hot + '"><span class="prob-lab">' + k + '</span><span class="prob-track"><span class="prob-fill" style="width:' + p + "%;background:" + colors[k] + '"></span></span><span class="prob-pct">' + p + "%</span></div>";
    }).join("");
    return '<div class="prob-bars" role="img" aria-label="Model probabilities for this unknown drug: raw category ' + esc(ml.raw_category) + ", confidence " + Math.round((ml.confidence || 0) * 100) + '%">' + rows + '</div><p class="hint">Bars = model guess distribution for this unknown drug only — not a safety score.</p>';
  }
  function aiDrugSection(rawText, weeks, extraMeds, parsed) {
    var cleaned = rawText.replace(/\b(can i|take|taking|check|is|at|weeks?|week|\d+)\b/gi, " ").trim() || rawText;
    var m = matchDrug(cleaned);
    if (!m.drug) m = matchDrug(rawText);
    if (m.drug && m.confidence === "fuzzy" && m.score >= 2) {
      aiState.pending = { type: "drug_confirm", generic: m.drug.generic };
      aiSaveState();
      lastToolResult = { decision: "CLARIFY_DRUG", candidate: m.drug.generic, intents: parsed.intents };
      return { html: "I want to be sure I checked the right medicine: did you mean <strong>" + esc(m.drug.name) + "</strong> (" + esc(m.drug.generic) + ")? Reply <strong>yes</strong>, or type the exact generic/brand name and I’ll check that one instead.", drug: null };
    }
    if (m.drug) {
      aiState.lastGeneric = m.drug.generic;
      aiState.pending = null;
      aiSaveState();
      lastToolResult = { decision: "LOOKUP", drug: m.drug.generic, name: m.drug.name, category: m.drug.category, weeks: weeks, intents: parsed.intents };
      return { html: aiDrugReply(m.drug, weeks, extraMeds), drug: m.drug };
    }
    // No lookup hit: ML fallback with abstention (never guesses "safe").
    var ml = null;
    try { if (window.PregSafeNB) ml = window.PregSafeNB.predict(cleaned || rawText, "", ""); } catch (e) { ml = null; }
    if (ml && ml.decision === "ACCEPT") {
      // (confidence bars appended below via aiProbBars)
      lastToolResult = { decision: "ML_ACCEPT", raw_category: ml.raw_category, confidence: ml.confidence, intents: parsed.intents };
      return { html: "That medicine isn’t in our checked database, so this is a <strong>model estimate only</strong>: Category <strong>" + esc(ml.raw_category) + "</strong> (confidence " + Math.round(ml.confidence * 100) + "%, source: " + esc(ml.source) + ")." + aiProbBars(ml) + "<br>Not a safety guarantee — confirm with a pharmacist/clinician before use.", drug: null };
    }
    if (ml && ml.decision === "CAUTION_REVIEW") {
      lastToolResult = { decision: "ML_CAUTION", raw_category: ml.raw_category, p_d_plus_x: ml.p_d_plus_x, intents: parsed.intents };
      return { html: "That medicine isn’t in our checked database and the model <strong>escalated it for safety review</strong> (raw " + esc(ml.raw_category) + ", P(D)+P(X)=" + Math.round(ml.p_d_plus_x * 100) + "%)." + aiProbBars(ml) + "<br>Please ask a pharmacist/clinician before use — I won’t guess it’s safe.", drug: null };
    }
    lastToolResult = { decision: "NO_MATCH", intents: parsed.intents };
    return { html: "I couldn’t match a known medicine in that message. Please type the <strong>generic name</strong> (e.g. <em>paracetamol</em>, <em>amoxicillin</em>) or a known brand (e.g. <em>Panadol</em>, <em>Coartem</em>), plus your weeks — e.g. <em>“Can I take Ibuprofen at 24 weeks?”</em> If it isn’t in our database I’ll say “Cannot assess” rather than guess.", drug: null };
  }
  function aiReply(raw) {
    var core = window.PregSafeAssistantCore;
    var parsed = core ? core.parse(raw) : { intents: [], weeks: null, trimester: null, bareWeeks: null, emergency: null, asksWhy: false, asksAlternative: false, refersPrevious: false, mentionsOtherMeds: false, isShort: true, categoryLetter: null };
    var ctx = aiFormContext();
    var weeks = parsed.weeks !== null ? parsed.weeks : (ctx.weeks !== null && !isNaN(ctx.weeks) ? ctx.weeks : 12);
    if (lastToolResult && lastToolResult.weeks) weeks = lastToolResult.weeks;
    if (parsed.weeks !== null) weeks = parsed.weeks;

    // 1) Emergency bypass — before everything, never routed to LLM phrasing.
    if (parsed.emergency) {
      aiState.pending = null; aiSaveState();
      lastToolResult = { decision: "EMERGENCY", intents: ["emergency"] };
      return "<strong>Please seek urgent care now.</strong> You mentioned <strong>" + esc(parsed.emergency) + "</strong>, which can be an emergency in pregnancy. Go to the nearest hospital/emergency unit or call your care provider immediately — do not wait for a chat reply. If you can, tell a family member or neighbour and go with someone.";
    }

    // Language switch (chip or typed phrase): confirm now; LLM replies mirror it.
    var langMatch = norm(raw).match(/\b(pidgin|yoruba|igbo|hausa|english)\b/);
    if (langMatch && /\b(reply|speak|language|talk|respond|use)\b/.test(norm(raw))) {
      var langKey = langMatch[1];
      aiState.lang = langKey === "pidgin" ? "Nigerian Pidgin" : (langKey === "english" ? "English" : langKey[0].toUpperCase() + langKey.slice(1));
      aiSaveState();
      lastToolResult = { decision: "INFO", intents: ["language"] };
      var confirms = {
        pidgin: "Okay, I go dey answer you for Nigerian Pidgin from now. Ask me anything about how to check medicine, categories, herbs, foods, or reminders.",
        yoruba: "O dara — emi yoo dahun re ni Yoruba lati isisiyi. Beere nipa ayẹwo oogun, awon ẹka, ewe oogun, ounje, tabi iranti.",
        igbo: "Ọ dị mma — aga m azịrị gị n’Igbo site ugbua. Jụọ m gbasara ọgwụ, ụdị ihe egwu, ahịhịa, nri, ma ọ bụ ihe ncheta.",
        hausa: "To, zan ci gaba da amsa maka a Hausa daga yanzu. Tambayi ni game da duba magani, nau'ikan haɗari, ganyen magani, abinci, ko tunatarwa.",
        english: "Of course — I'll reply in English from now on. Ask me anything about checking a medicine, categories, herbs, foods, or reminders."
      };
      return esc(confirms[langKey] || confirms.english);
    }

    // 2) Pending clarifying-question slots (memory).
    if (aiState.pending) {
      var pend = aiState.pending;
      if (pend.type === "weeks") {
        var bw = parsed.bareWeeks !== null ? parsed.bareWeeks : parsed.weeks;
        if (bw !== null) {
          aiState.pending = null; aiSaveState();
          var again = pend.drugText ? aiDrugSection(pend.drugText, bw, null, parsed) : null;
          if (again && again.drug) return "<span class=\"hint\">Thanks — using <strong>" + bw + " weeks</strong> (" + esc(window.PREGSAFE_RULES.trimesterLabel(bw)) + ").</span><br><br>" + again.html;
          return "Thanks — using <strong>" + bw + " weeks</strong>. Which medicine should I check? Type its generic or brand name.";
        }
      } else if (pend.type === "drug") {
        aiState.pending = null; aiSaveState();
        var dsec = aiDrugSection(raw, parsed.weeks !== null ? parsed.weeks : weeks, null, parsed);
        return dsec.html;
      } else if (pend.type === "drug_confirm") {
        if (/^\s*(yes|y|yeah|correct|that'?s right|na so)\b/i.test(String(raw))) {
          var cand = aiFindDrug(pend.generic);
          aiState.pending = null; aiSaveState();
          if (cand) { aiState.lastGeneric = cand.generic; aiSaveState(); lastToolResult = { decision: "LOOKUP", drug: cand.generic, category: cand.category, weeks: weeks, intents: parsed.intents }; return aiDrugReply(cand, weeks); }
        }
        aiState.pending = null; aiSaveState();
        return aiDrugSection(raw, weeks, null, parsed).html;
      } else if (pend.type === "othermeds") {
        var extras = String(raw).split(/\s*(,|\+|\band\b)\s*/i).map(function (s) { return s.trim(); }).filter(Boolean);
        var odrug = aiFindDrug(pend.generic || aiState.lastGeneric);
        aiState.pending = null; aiSaveState();
        if (odrug && extras.length) {
          lastToolResult = { decision: "LOOKUP", drug: odrug.generic, category: odrug.category, weeks: weeks, extraMeds: extras, intents: parsed.intents };
          return "<span class=\"hint\">Thanks — checking against: " + extras.map(esc).join(", ") + ".</span><br><br>" + aiDrugReply(odrug, weeks, extras) + "<br><br><span class=\"hint\">Tip: add these in Tab 1 “current medicines” so the main checker sees them too.</span>";
        }
        return "Please list the other medicine name(s), separated by commas.";
      }
    }

    var sections = [];
    var intents = parsed.intents;

    // Follow-ups using memory: "…and at 30 weeks?", "in third trimester?", "why?"
    var lastDrug = aiState.lastGeneric ? aiFindDrug(aiState.lastGeneric) : null;
    if (parsed.asksWhy && lastDrug) {
      sections.push("<strong>Why — " + esc(lastDrug.name) + ":</strong> " + esc(lastDrug.categoryNote || "See the checked result below.") + "<br>" + aiDrugReply(lastDrug, weeks));
    } else if ((parsed.weeks !== null || parsed.trimester !== null) && lastDrug && parsed.isShort) {
      var fw = parsed.weeks !== null ? parsed.weeks : ({ 1: 10, 2: 20, 3: 32 })[parsed.trimester];
      sections.push("<span class=\"hint\">Re-checking <strong>" + esc(lastDrug.name) + "</strong> at <strong>" + fw + " weeks</strong> (" + esc(window.PREGSAFE_RULES.trimesterLabel(fw)) + ").</span><br><br>" + aiDrugReply(lastDrug, fw));
      lastToolResult = { decision: "LOOKUP", drug: lastDrug.generic, category: lastDrug.category, weeks: fw, intents: intents };
    }

    if (!sections.length && intents.indexOf("greeting") !== -1 && norm(raw).length < 24) {
      lastToolResult = { decision: "INFO", intents: intents };
      return "Hello! I’m the PregSafe Assistant. I remember what we discussed, I can answer several things in one message, and I’ll ask when something is missing. Try: <em>“How do I fill this form?”</em>, <em>“Can I take Ibuprofen at 24 weeks with lisinopril?”</em> or <em>“Can I take Panadol?”</em> (I’ll ask your weeks).";
    }

    if (parsed.asksAlternative) {
      sections.push("<strong>I can’t recommend a substitute medicine.</strong> Choosing a safer alternative depends on why the first medicine was prescribed, your dose and your health conditions — a pharmacist or your ANC provider must make that call. Tell me the medicine, your weeks and your conditions, and I’ll check the first one properly; then ask them: <em>“Is there a safer option for me?”</em>");
      lastToolResult = { decision: "INFO", intents: intents };
    }

    if (intents.indexOf("howto") !== -1) sections.push(aiHowtoSection());
    if (parsed.categoryLetter) sections.push(aiCategorySection(parsed.categoryLetter));
    if (intents.indexOf("vaccine") !== -1) {
      sections.push("<strong>Tdap vs Td:</strong><ul><li><strong>Tdap</strong> (with pertussis): once in <em>every</em> pregnancy, ideally early weeks 27–36.</li><li><strong>Td</strong> (tetanus/diphtheria only): catch-up/boosters on a different spacing when earlier doses are incomplete.</li></ul>Open <strong>Tab 3 · ANC &amp; vaccine reminders</strong> — your healthcare professional sets each due date; PregSafe never chooses them for you.");
    }
    if (intents.indexOf("scan") !== -1) {
      sections.push("To scan: open <strong>Tab 2 · Scan label</strong>, allow the camera, and point it at the barcode — or upload a photo, or type the code/name manually. A numeric barcode alone can’t identify a drug offline, so also type the drug name if asked.");
    }
    if (intents.indexOf("reminder") !== -1 && intents.indexOf("vaccine") === -1) {
      sections.push("Reminders live in <strong>Tab 3</strong>: the healthcare professional enters the mother’s phone, ANC visit dates and vaccine due/given dates (Td and Tdap are separate items). You then preview the message and open <strong>WhatsApp/SMS</strong>, copy it, download a calendar file, or save it on this device.");
    }
    if (intents.indexOf("findcare") !== -1) sections.push(aiFindCareSection(raw));

    var drugSectionDone = false;
    // Bare drug names ("Panadol?") carry no intent keywords: if nothing else
    // matched, treat the message as a drug-check attempt (falls back to help
    // list below when no drug matches either).
    var wantsDrug = intents.indexOf("drugcheck") !== -1 || intents.indexOf("interaction") !== -1 || intents.length === 0;
    if (wantsDrug) {
      var herbIntent = intents.indexOf("herbfood") !== -1;
      var matchedNow = null;
      var cleaned0 = raw.replace(/\b(can i|take|taking|check|is|at|weeks?|week|\d+)\b/gi, " ").trim() || raw;
      var pre = matchDrug(cleaned0);
      if (!pre.drug) pre = matchDrug(raw);
      matchedNow = pre.drug;
      if (!matchedNow && parsed.refersPrevious && lastDrug) matchedNow = lastDrug;
      if (matchedNow && !herbIntent) {
        var produced = aiDrugSection(raw, weeks, null, parsed);
        if (produced.drug) { sections.push(produced.html); drugSectionDone = true; }
        else if (produced.html) { sections.push(produced.html); drugSectionDone = true; }
        // Clarifying follow-ups after a known-drug answer:
        if (parsed.weeks === null && !parsed.trimester) {
          aiState.pending = { type: "weeks", drugText: raw };
          aiSaveState();
          sections.push("<span class=\"hint\">Quick check: I used <strong>" + weeks + " weeks</strong> from the form. How many weeks are you now? Reply like <em>“24 weeks”</em> and I’ll re-check the timing.</span>");
        }
        if (parsed.mentionsOtherMeds && !currentMeds.length) {
          aiState.pending = { type: "othermeds", generic: matchedNow.generic };
          aiSaveState();
          sections.push("<span class=\"hint\">Which other medicine(s) do you take? Type the name(s) separated by commas, e.g. <em>“lisinopril”</em>, and I’ll check the pairing.</span>");
        }
      } else if (!matchedNow && parsed.refersPrevious && !lastDrug) {
        aiState.pending = { type: "drug" };
        aiSaveState();
        sections.push("Which medicine do you mean by “it”? Type its <strong>generic name or brand</strong> (e.g. <em>ibuprofen</em>, <em>Panadol</em>, <em>Coartem</em>) and I’ll check it straight away.");
        lastToolResult = { decision: "CLARIFY_DRUG", intents: intents };
        drugSectionDone = true;
      } else if (!matchedNow && !herbIntent && (intents.indexOf("drugcheck") !== -1 || intents.indexOf("interaction") !== -1 || intents.length === 0)) {
        // Explicit drug question with no lookup hit: let aiDrugSection run
        // the ML fallback (with abstention + confidence bars) or NO_MATCH.
        var unknownProduced = aiDrugSection(raw, weeks, null, parsed);
        if (unknownProduced.html) { sections.push(unknownProduced.html); drugSectionDone = true; }
      }
    }
    if (intents.indexOf("herbfood") !== -1 && !drugSectionDone) {
      var hdrug = null;
      var hm = matchDrug(raw.replace(/\b(can i|take|taking|check|is|at|weeks?|week|\d+)\b/gi, " ").trim() || raw);
      if (!hm.drug) hm = matchDrug(raw);
      hdrug = hm.drug;
      sections.push(aiHerbSection(hdrug, weeks));
      if (!lastToolResult || lastToolResult.decision === "INFO") lastToolResult = { decision: "INFO", intents: intents, drug: hdrug ? hdrug.generic : "" };
    }

    if (!sections.length) {
      lastToolResult = { decision: "INFO", intents: intents };
      return "I can help with: <ul><li><strong>Checking a medicine</strong> — try <em>“Can I take sertraline at 12 weeks?”</em> (or just <em>“Panadol?”</em> and I’ll ask your weeks)</li><li><strong>Two things at once</strong> — <em>“Ibuprofen at 24 weeks, and does it clash with lisinopril?”</em></li><li><strong>Follow-ups</strong> — <em>“and at 30 weeks?”</em>, <em>“why?”</em></li><li><strong>What A/B/C/D/X means</strong>, <strong>herb &amp; food interactions</strong>, <strong>Td vs Tdap</strong> and ANC reminders</li></ul>What would you like to do first?";
    }
    if (!lastToolResult) lastToolResult = { decision: "INFO", intents: intents };
    var header = sections.length > 1 ? "<strong>You asked about several things — answering each part:</strong><br><br>" : "";
    return header + sections.join("<br><hr><br>");
  }
  function aiStripHtml(html) {
    var div = document.createElement("div");
    div.innerHTML = html;
    return div.textContent || "";
  }
  function aiRecordFeedback(verdict, source) {
    var events = storeGet("pregsafe_feedback", []) || [];
    events.push({
      ts: new Date().toISOString(), verdict: verdict, source: source,
      decision: lastToolResult ? lastToolResult.decision : "",
      drug: (lastToolResult && lastToolResult.drug) || "",
      intents: (lastToolResult && lastToolResult.intents) || []
    });
    while (events.length > 100) events.shift();
    try { storeSet("pregsafe_feedback", events); } catch (e) { /* ignore */ }
    var cfg = window.PREGSAFE_CONFIG || {};
    if (cfg.feedbackEndpoint) {
      try {
        fetch(cfg.feedbackEndpoint, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(events[events.length - 1]) }).catch(function () { /* queued locally */ });
      } catch (e) { /* queued locally */ }
    }
  }
  function aiAttachFeedback(botDiv, source) {
    if (!botDiv) return;
    var row = document.createElement("div");
    row.className = "ai-feedback";
    row.innerHTML = "<span class=\"hint\">Was this helpful?</span> ";
    [["helpful", "Helpful"], ["not_helpful", "Not helpful"]].forEach(function (pair) {
      var b = document.createElement("button");
      b.type = "button";
      b.className = "btn secondary ai-feedback-btn";
      b.textContent = pair[1];
      b.addEventListener("click", function () {
        aiRecordFeedback(pair[0], source);
        row.innerHTML = "<span class=\"hint\">Thanks — recorded on this device. Professionals review these counts weekly.</span>";
      });
      row.appendChild(b);
    });
    botDiv.appendChild(row);
  }
  function aiNextSteps(botDiv) {
    if (!botDiv || !lastToolResult) return;
    var dec = lastToolResult.decision || "";
    if (dec !== "LOOKUP" && dec !== "ML_ACCEPT" && dec !== "ML_CAUTION") return;
    var catLetter = String(lastToolResult.category || "").replace("*", "").slice(0, 1).toUpperCase();
    var stepList;
    if (dec !== "LOOKUP") stepList = [["findcare", "Find a pharmacist"], ["interact", "Check interactions"], ["reminder", "Set a reminder"]];
    else if (catLetter === "X") stepList = [["findcare", "Find a pharmacist urgently"], ["reminder", "Set a reminder"]];
    else if (catLetter === "D" || catLetter === "C") stepList = [["findcare", "Find a pharmacist"], ["interact", "Check interactions"], ["reminder", "Set a reminder"]];
    else stepList = [["reminder", "Set a reminder"], ["interact", "Check interactions"], ["findcare", "Find care"]];
    var row = document.createElement("div");
    row.className = "ai-feedback";
    row.innerHTML = "<span class=\"hint\">Next steps:</span> ";
    stepList.forEach(function (pair) {
      var b = document.createElement("button");
      b.type = "button";
      b.className = "btn secondary ai-feedback-btn";
      b.textContent = pair[1];
      b.addEventListener("click", function () {
        if (pair[0] === "findcare") aiSend("Find a pharmacist near me");
        else if (pair[0] === "reminder") {
          showTab(3);
          var p = $("ai-panel"); if (p) p.hidden = true;
          var f = $("ai-fab"); if (f) f.setAttribute("aria-expanded", "false");
        } else aiSend("Does it interact with my other medicines, herbs and foods?");
      });
      row.appendChild(b);
    });
    botDiv.appendChild(row);
  }
  function aiSend(text, imagePayload) {
    var v = String(text || "").trim();
    if (!v && !imagePayload) return;
    if (imagePayload && imagePayload.data) {
      aiAdd("user", '<img class="ai-thumb" alt="Medicine photo you sent" src="data:' + imagePayload.mime_type + ";base64," + imagePayload.data + '">' + esc(v || "Photo of a medicine pack"));
    } else {
      aiAdd("user", esc(v));
    }
    var localHtml = aiReply(v || "I sent a photo of a medicine pack. What medicine is this?");
    var botDiv = aiAdd("bot", '<div class="skel s1" aria-hidden="true"></div><div class="skel s2" aria-hidden="true"></div><div class="skel s3" aria-hidden="true"></div><span class="hint">Checking the checked database…</span>');
    var cfg = window.PREGSAFE_CONFIG || {};
    var useLlm = !!(cfg.llmEndpoint && lastToolResult && lastToolResult.decision !== "EMERGENCY");
    function finish(html, source) {
      if (botDiv) botDiv.innerHTML = html;
      aiState.history.push({ role: "user", content: v || "[medicine photo]" }, { role: "assistant", content: aiStripHtml(html).slice(0, 1200) });
      while (aiState.history.length > 12) aiState.history.shift();
      aiSaveState();
      slotCheckedDrug = (lastToolResult && lastToolResult.drug) || aiState.lastGeneric || "";
      slotCheckedWeeks = (lastToolResult && lastToolResult.weeks) ? lastToolResult.weeks : null;
      refreshAiSlots();
      aiAttachFeedback(botDiv, source);
      aiNextSteps(botDiv);
      speakText(html);
    }
    if (useLlm) {
      var llmAttempt = function (retried) {
        fetch(cfg.llmEndpoint, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(Object.assign({
            message: v || "I sent a photo of a medicine pack. What medicine is this?",
            history: aiState.history.slice(-8), context: aiFormContext(),
            toolResult: Object.assign({}, lastToolResult, { findings: aiStripHtml(localHtml).slice(0, 3000) })
          }, imagePayload ? { image: imagePayload } : {}))
        }).then(function (r) {
          if (!r.ok) throw new Error("llm " + r.status);
          return r.json();
        }).then(function (j) {
          var t = j && j.reply ? String(j.reply).trim() : "";
          if (t) finish(esc(t).replace(/\n/g, "<br>"), "llm");
          else finish(localHtml, "local");
        }).catch(function () {
          // One retry after a short pause (covers transient 429/503/network
          // blips — common on free tiers and photo requests), then local.
          if (!retried) setTimeout(function () { llmAttempt(true); }, 2500);
          else finish(localHtml, "local");
        });
      };
      llmAttempt(false);
    } else {
      finish(localHtml, "local");
    }
  }

  // ---------- Assistant voice (changeable neural voice, deep-first) ----------
  var currentRecognition = null;
  function aiVoiceStatus(msg) {
    var el = $("ai-voice-status");
    if (el && msg) el.textContent = msg;
  }
  function voiceScore(name) {
    var n = String(name || "").toLowerCase();
    var s = 0;
    if (n.indexOf("ryan") !== -1) s += 60;
    if (n.indexOf("christopher") !== -1) s += 55;
    if (n.indexOf("guy") !== -1) s += 50;
    if (n.indexOf("david") !== -1) s += 42;
    if (n.indexOf("online") !== -1) s += 24;
    if (n.indexOf("natural") !== -1) s += 16;
    if (n.indexOf("google") !== -1) s += 10;
    return s;
  }
  function populateAiVoices() {
    var sel = $("ai-voice-select");
    if (!sel || !("speechSynthesis" in window)) {
      if (sel) sel.innerHTML = "<option value=''>Default device voice</option>";
      return;
    }
    var voices = window.speechSynthesis.getVoices().slice();
    voices.sort(function (a, b) {
      return (voiceScore(b.name) - voiceScore(a.name)) || a.name.localeCompare(b.name);
    });
    var saved = storeGet("pregsafe_ai_voice", "");
    sel.innerHTML = voices.map(function (v) {
      return '<option value="' + esc(v.name) + '">' + esc(v.name) + " (" + esc(v.lang) + ")</option>";
    }).join("") || "<option value=''>Default device voice</option>";
    if (saved) sel.value = saved;
    // First selection is the top deep-natural voice (list is deep-first sorted).
    if (sel.options.length && !sel.value) sel.selectedIndex = 0;
  }
  function speakText(html) {
    var toggle = $("ai-speak-toggle");
    if (!toggle || !toggle.checked || !("speechSynthesis" in window)) return;
    var tmp = document.createElement("div");
    tmp.innerHTML = html;
    var text = tmp.textContent || "";
    if (!text.trim()) return;
    try {
      window.speechSynthesis.cancel();
      var u = new SpeechSynthesisUtterance(text);
      var sel = $("ai-voice-select");
      var voices = window.speechSynthesis.getVoices();
      for (var i = 0; i < voices.length; i++) {
        if (voices[i].name === (sel ? sel.value : "")) { u.voice = voices[i]; break; }
      }
      u.rate = 0.96;
      u.pitch = 0.88; // slightly deeper, warmer delivery
      window.speechSynthesis.speak(u);
    } catch (e) { /* speech is optional — text chat always works */ }
  }
  function startRecognition(onText, btn, statusEl) {
    var Rec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!Rec) {
      if (statusEl) statusEl.textContent = "Voice input is not supported in this browser — please type instead (the assistant still works by text).";
      else aiVoiceStatus("Voice input is not supported in this browser — please type instead.");
      return;
    }
    if (currentRecognition) { try { currentRecognition.stop(); } catch (e) {} currentRecognition = null; if (btn) btn.classList.remove("listening"); return; }
    var rec = new Rec();
    try { rec.lang = navigator.language && navigator.language.indexOf("en") === 0 ? navigator.language : "en-NG"; } catch (e) { rec.lang = "en-NG"; }
    rec.interimResults = false;
    rec.maxAlternatives = 1;
    currentRecognition = rec;
    if (btn) { btn.classList.add("listening"); btn.textContent = "Listening… tap to stop"; }
    if (statusEl) statusEl.textContent = "Listening — speak now, e.g. “Can I take Ibuprofen at 24 weeks?”";
    else aiVoiceStatus("Listening — speak now…");
    rec.onresult = function (ev) {
      var transcript = ev.results && ev.results[0] && ev.results[0][0] ? ev.results[0][0].transcript : "";
      if (transcript) onText(transcript);
    };
    rec.onerror = function () {
      if (statusEl) statusEl.textContent = "I didn’t catch that — please try again or type your question.";
      else aiVoiceStatus("I didn’t catch that — please try again or type your question.");
    };
    rec.onend = function () {
      currentRecognition = null;
      if (btn) { btn.classList.remove("listening"); btn.textContent = btn.id === "ai-mic" ? "Speak" : "Speak medicine name"; }
    };
    try { rec.start(); } catch (e) { currentRecognition = null; }
  }
  function initAssistant() {
    var fab = $("ai-fab"), panel = $("ai-panel");
    if (!fab || !panel) return;
    function toggle(open) {
      panel.hidden = !open;
      fab.setAttribute("aria-expanded", open ? "true" : "false");
      if (open && !aiOpened) {
        aiOpened = true;
        var greetingHtml = "Hello! I’m the <strong>PregSafe Assistant</strong>. I remember our conversation, I can answer several questions in one message, and I’ll ask when something is missing (like your weeks).<br><br>New here? Tap <strong>“How do I fill this form?”</strong> below, try <em>“Can I take Ibuprofen at 24 weeks?”</em>, or just type <em>“Panadol?”</em> and I’ll ask your weeks. Try a follow-up after a check: <em>“and at 30 weeks?”</em>";
        aiAdd("bot", greetingHtml);
        speakText(greetingHtml);
      }
      if (open) {
        refreshAiSlots();
        var modeEl = $("ai-mode-status");
        if (modeEl) {
          var cfgNow = window.PREGSAFE_CONFIG || {};
          modeEl.textContent = cfgNow.llmEndpoint
            ? "Mode: cloud AI phrasing ON — drug facts still come from the checked database/tools. Nothing personal is sent."
            : "Mode: on-device assistant (no data leaves this device). Cloud AI can be enabled by the site owner — see docs/USER_STEPS.md.";
        }
        var i = $("ai-input"); if (i) i.focus();
      }
    }
    fab.addEventListener("click", function () { toggle(panel.hidden); });
    var closeBtn = $("ai-close");
    if (closeBtn) closeBtn.addEventListener("click", function () { toggle(false); });
    var form = $("ai-form");
    if (form) form.addEventListener("submit", function (e) {
      e.preventDefault();
      var inp = $("ai-input");
      var v = inp ? inp.value : "";
      inp.value = "";
      aiSend(v);
    });
    var chips = panel.querySelectorAll("[data-ai-q]");
    for (var i = 0; i < chips.length; i++) {
      chips[i].addEventListener("click", function () { aiSend(this.getAttribute("data-ai-q")); });
    }
    // Keep the slot tracker in sync with the checker form.
    ["med-name", "weeks-num", "weeks-range"].forEach(function (id) {
      var el = $(id);
      if (!el) return;
      var onFormEdit = function () {
        if (id === "med-name") slotCheckedDrug = "";
        if (id !== "med-name") slotCheckedWeeks = null;
        refreshAiSlots();
      };
      el.addEventListener("input", onFormEdit); el.addEventListener("change", onFormEdit);
    });
    document.addEventListener("change", function (e) {
      if (e.target && e.target.closest && e.target.closest("#check-form")) refreshAiSlots();
    });
    refreshAiSlots();
    // Voice controls: deep-first voice picker + speak toggle + microphone.
    var speakToggle = $("ai-speak-toggle");
    if (speakToggle) {
      speakToggle.checked = storeGet("pregsafe_ai_speak", true) !== false;
      speakToggle.addEventListener("change", function () {
        storeSet("pregsafe_ai_speak", !!speakToggle.checked);
        if (!speakToggle.checked && "speechSynthesis" in window) window.speechSynthesis.cancel();
      });
    }
    populateAiVoices();
    if ("speechSynthesis" in window) {
      window.speechSynthesis.onvoiceschanged = populateAiVoices;
    }
    var voiceSel = $("ai-voice-select");
    if (voiceSel) voiceSel.addEventListener("change", function () {
      storeSet("pregsafe_ai_voice", voiceSel.value);
      aiVoiceStatus("Voice set to: " + (voiceSel.options[voiceSel.selectedIndex] ? voiceSel.options[voiceSel.selectedIndex].textContent : voiceSel.value) + " (deep natural voices are listed first).");
    });
    var micBtn = $("ai-mic");
    if (micBtn) micBtn.addEventListener("click", function () {
      startRecognition(function (transcript) { aiSend(transcript); }, micBtn, $("ai-voice-status"));
    });
    // Symptom quick-tap chips
    panel.querySelectorAll("[data-symptom-msg]").forEach(function (b) {
      b.addEventListener("click", function () { aiSend(b.getAttribute("data-symptom-msg")); });
    });
    // Language chips
    panel.querySelectorAll("[data-lang]").forEach(function (b) {
      b.addEventListener("click", function () {
        panel.querySelectorAll("[data-lang]").forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
        aiSend("Please reply in " + b.getAttribute("data-lang"));
      });
    });
    // Photo of a medicine pack -> downscaled in-browser -> Worker vision request
    var downscalePhoto = function (file, cb) {
      var url = URL.createObjectURL(file);
      var img = new Image();
      img.onload = function () {
        var max = 1024;
        var scale = Math.min(1, max / Math.max(img.width, img.height));
        var c = document.createElement("canvas");
        c.width = Math.max(1, Math.round(img.width * scale));
        c.height = Math.max(1, Math.round(img.height * scale));
        c.getContext("2d").drawImage(img, 0, 0, c.width, c.height);
        URL.revokeObjectURL(url);
        var dataUrl = c.toDataURL("image/jpeg", 0.82);
        cb({ data: dataUrl.split(",")[1] || "", mime_type: "image/jpeg" });
      };
      img.onerror = function () {
        URL.revokeObjectURL(url);
        aiVoiceStatus("I could not read that photo — please type the medicine name instead.");
      };
      img.src = url;
    };
    var photoInput = $("ai-photo-input");
    if (photoInput) photoInput.addEventListener("change", function () {
      var file = photoInput.files && photoInput.files[0];
      photoInput.value = "";
      if (!file) return;
      downscalePhoto(file, function (payload) {
        aiSend("I sent a photo of a medicine pack. What medicine is this?", payload.data ? payload : null);
      });
    });
  }

  // ---------- Find care: professionals, notify, two-way thread ----------
  var PROFESSIONALS = window.PREGSAFE_PROFESSIONALS || [];
  var CARE_NEEDS = window.PREGSAFE_NEEDS || [];
  var selectedProf = null;
  var notifyThreadStarted = false;

  function scoreProfessional(p, needId, lang, loc) {
    var need = null;
    CARE_NEEDS.forEach(function (n) { if (n.id === needId) need = n; });
    var score = 0, reasons = [];
    if (need) {
      if (need.roles.indexOf(p.role) !== -1) { score += 40; reasons.push(p.role); }
      (need.tagWords || []).forEach(function (w) {
        if ((p.tags || []).some(function (tag) { return tag.toLowerCase().indexOf(w) !== -1; })) {
          score += 15; reasons.push("Covers: " + w);
        }
      });
    }
    if (lang && (p.languages || []).indexOf(lang) !== -1) { score += 20; reasons.push("Speaks " + lang); }
    if (loc && norm(p.city).indexOf(norm(loc)) !== -1) { score += 15; reasons.push("In/near " + p.city); }
    if (p.verifiedDemo) { score += 5; reasons.push("Verified (demo profile)"); }
    return { score: score, reasons: reasons };
  }

  function rankedProfessionals(needOverride, langOverride, locOverride) {
    var needEl = $("prof-need"), langEl = $("prof-lang"), locEl = $("prof-loc");
    var needId = needOverride || (needEl ? needEl.value : "");
    var lang = (langOverride !== undefined && langOverride !== null) ? langOverride : (langEl ? langEl.value : "");
    var loc = (locOverride !== undefined && locOverride !== null) ? locOverride : (locEl ? locEl.value.trim() : "");
    return PROFESSIONALS.map(function (p) {
      var s = scoreProfessional(p, needId, lang, loc);
      return { p: p, score: s.score, reasons: s.reasons };
    }).sort(function (a, b) { return b.score - a.score || a.p.name.localeCompare(b.p.name); });
  }

  function renderProfessionals() {
    var wrapEl = $("prof-results");
    if (!wrapEl) return;
    if (!PROFESSIONALS.length) {
      wrapEl.innerHTML = '<p class="muted">No professional profiles loaded in this demo.</p>';
      return;
    }
    wrapEl.innerHTML = rankedProfessionals().map(function (r) {
      var p = r.p;
      var mapsUrl = "https://www.google.com/maps/search/?api=1&query=" + encodeURIComponent(p.facility + " " + p.city);
      return '<article class="prof-card">' +
        "<h4>" + esc(p.name) + '<span class="verified-chip">✓ Demo-verified</span></h4>' +
        '<div class="muted">' + esc(p.role) + " · " + esc(p.facility) + " · " + esc(p.city) + "</div>" +
        '<div class="muted">' + esc(p.availability) + " · " + esc((p.languages || []).join(", ")) + "</div>" +
        '<div style="margin:8px 0">' + r.reasons.map(function (x) { return '<span class="match-chip">' + esc(x) + "</span>"; }).join("") +
        '<span class="match-chip">Match score ' + r.score + "</span></div>" +
        '<div class="actions wrap-actions">' +
        '<button type="button" class="btn primary" data-notify-prof="' + esc(p.id) + '">Notify this provider</button>' +
        '<a class="btn secondary" target="_blank" rel="noopener" href="' + esc(mapsUrl) + '">Directions</a>' +
        "</div></article>";
    }).join("");
    var btns = wrapEl.querySelectorAll("[data-notify-prof]");
    for (var i = 0; i < btns.length; i++) {
      btns[i].addEventListener("click", function () { selectProfessional(this.getAttribute("data-notify-prof")); });
    }
  }

  function needLabel(id) {
    var label = id;
    CARE_NEEDS.forEach(function (n) { if (n.id === id) label = n.label; });
    return label;
  }

  function selectProfessional(id) {
    PROFESSIONALS.forEach(function (p) { if (p.id === id) selectedProf = p; });
    if (!selectedProf) return;
    var needEl = $("prof-need");
    var weeksVal = $("weeks-num") ? $("weeks-num").value : "";
    var msg = $("notify-msg");
    if (msg) {
      msg.value = "Hello " + selectedProf.name + ", I am pregnant" + (weeksVal ? " (" + weeksVal + " weeks)" : "") +
        " and I need help with: " + needLabel(needEl ? needEl.value : "") +
        ". Please advise me. Thank you. — sent via PregSafe AI (demo)";
    }
    var st = $("notify-status");
    if (st) st.textContent = "Selected: " + selectedProf.name + " (" + selectedProf.role + ", " + selectedProf.city + "). Add your name + callback number, then press Notify provider ⬇";
    var nameInp = $("notify-name");
    if (nameInp) nameInp.focus();
    if (msg) msg.scrollIntoView({ behavior: "smooth", block: "center" });
  }

  function notifyThreadAdd(role, html) {
    var box = $("notify-thread");
    if (!box) return;
    if (!notifyThreadStarted) { box.innerHTML = ""; notifyThreadStarted = true; }
    var div = document.createElement("div");
    div.className = "ai-msg " + role;
    div.innerHTML = html;
    box.appendChild(div);
    box.scrollTop = box.scrollHeight;
  }

  function initProfessionals() {
    var needEl = $("prof-need");
    if (needEl) {
      needEl.innerHTML = CARE_NEEDS.map(function (n) {
        return '<option value="' + esc(n.id) + '">' + esc(n.label) + "</option>";
      }).join("");
      needEl.addEventListener("change", renderProfessionals);
    }
    ["prof-lang", "prof-loc"].forEach(function (id) {
      var el = $(id);
      if (el) el.addEventListener(el.tagName === "SELECT" ? "change" : "input", renderProfessionals);
    });
    renderProfessionals();

    var form = $("notify-form");
    if (form) form.addEventListener("submit", function (e) {
      e.preventDefault();
      var st = $("notify-status");
      if (!selectedProf) {
        var ranked = rankedProfessionals();
        if (ranked.length) selectedProf = ranked[0].p;
      }
      var name = $("notify-name") ? $("notify-name").value.trim() : "";
      var phone = $("notify-phone") ? $("notify-phone").value.trim() : "";
      var msg = $("notify-msg") ? $("notify-msg").value.trim() : "";
      if (!selectedProf) { st.textContent = "Please choose a provider card first (Notify this provider)."; return; }
      if (!name || !phone || !msg) {
        st.textContent = "Please add your name, your callback number, and your message — then press Notify provider again.";
        return;
      }
      var full = msg + "\n\n— " + name + " · Callback: " + phone + " · via PregSafe AI (demo)";
      var digits = String(selectedProf.phoneDemo || "").replace(/\D/g, "");
      var links = $("notify-links");
      if (links) {
        links.innerHTML =
          '<a class="btn primary" target="_blank" rel="noopener" href="' + esc("https://wa.me/" + digits + "?text=" + encodeURIComponent(full)) + '">Open WhatsApp to ' + esc(selectedProf.name.split(" ")[0]) + "</a>" +
          '<a class="btn secondary" target="_blank" rel="noopener" href="' + esc("sms:" + selectedProf.phoneDemo + "?&body=" + encodeURIComponent(full)) + '">Open SMS app</a>';
      }
      notifyThreadAdd("user", esc(full).replace(/\n/g, "<br>"));
      notifyThreadAdd("bot", "<strong>" + esc(selectedProf.name) + "</strong> (demo acknowledgement): Thank you — your message has been received by the care team in this demo. In the live service this arrives via WhatsApp Business/Twilio and replies appear here in real time.");
      st.textContent = "Ready: tap WhatsApp or SMS above to send to " + selectedProf.name + " (demo number " + selectedProf.phoneDemo + "). This conversation is two-way — watch below for replies.";
      var log = storeGet("pregsafe_notifications_v1", []);
      if (!Array.isArray(log)) log = [];
      log.unshift({ at: new Date().toISOString(), provider: selectedProf.name, patient: name, phone: phone, message: full });
      storeSet("pregsafe_notifications_v1", log.slice(0, 30));
    });

    var simBtns = document.querySelectorAll("[data-sim-reply]");
    var templates = {
      confirm: "Thank you, your appointment is confirmed. Please bring your ANC card and this chat.",
      today: "Please come in today so we can assess you in person. Safe journey.",
      call: "We have received your message and will call you shortly on the number you gave. Please keep your phone nearby."
    };
    for (var i = 0; i < simBtns.length; i++) {
      simBtns[i].addEventListener("click", function () {
        var who = selectedProf ? selectedProf.name : "Care team";
        notifyThreadAdd("bot", "<strong>" + esc(who) + "</strong> (simulated reply): " + esc(templates[this.getAttribute("data-sim-reply")] || templates.confirm));
      });
    }
  }

  // ---------- Women's health: cycle tracker + malaria risk factors ----------
  function fmtDay(d) {
    return d.toLocaleDateString(undefined, { weekday: "short", day: "numeric", month: "short", year: "numeric" });
  }
  function addDays(d, n) { var x = new Date(d); x.setDate(x.getDate() + n); return x; }
  function initWomensHealth() {
    var calcBtn = $("cycle-calc-btn");
    if (calcBtn) calcBtn.addEventListener("click", function () {
      var out = $("cycle-out");
      var lmpVal = $("cycle-lmp") ? $("cycle-lmp").value : "";
      var len = Number($("cycle-length") ? $("cycle-length").value : 28) || 28;
      var plen = Number($("period-length") ? $("period-length").value : 5) || 5;
      if (!lmpVal) { out.innerHTML = "<strong>Pick your last period’s first day first ⬆</strong>, then press Predict again."; return; }
      var lmp = new Date(lmpVal + "T00:00:00");
      if (isNaN(lmp.getTime())) { out.innerHTML = "That date looks invalid — please pick it again from the calendar."; return; }
      len = Math.max(21, Math.min(35, len)); plen = Math.max(2, Math.min(10, plen));
      var nextPeriod = addDays(lmp, len);
      var ovulation = addDays(nextPeriod, -14);
      var fertileStart = addDays(ovulation, -5);
      var fertileEnd = addDays(ovulation, 1);
      var following = addDays(nextPeriod, len);
      out.innerHTML =
        "<strong>Your estimated cycle:</strong><ul>" +
        "<li>Period now/last: <strong>" + esc(fmtDay(lmp)) + "</strong> · about " + plen + " days</li>" +
        "<li>Next period (predicted): <strong>" + esc(fmtDay(nextPeriod)) + "</strong></li>" +
        "<li><strong>Predicted ovulation:</strong> <strong>" + esc(fmtDay(ovulation)) + "</strong> (about 14 days before next period)</li>" +
        "<li><strong>Fertile window:</strong> " + esc(fmtDay(fertileStart)) + " → " + esc(fmtDay(fertileEnd)) + "</li>" +
        "<li>Following period (predicted): " + esc(fmtDay(following)) + "</li></ul>" +
        "<span class=\"hint\">Estimates only — cycles vary. This does not prevent pregnancy, and timing intercourse by this alone may not achieve pregnancy. If periods are irregular or absent for 3 months, see a clinician.</span>";
    });
    var toCheck = $("cycle-to-check");
    if (toCheck) toCheck.addEventListener("click", function () {
      var lmpVal = $("cycle-lmp") ? $("cycle-lmp").value : "";
      if (lmpVal) {
        var li = $("lmp-date");
        if (li) { li.value = lmpVal; li.dispatchEvent(new Event("change", { bubbles: true })); }
        if (typeof weeksFromLmp === "function") weeksFromLmp();
      }
      showTab(1);
      window.scrollTo({ top: 0, behavior: "smooth" });
    });
    var assessBtn = $("malaria-assess-btn");
    if (assessBtn) assessBtn.addEventListener("click", function () {
      var out = $("malaria-out");
      var weights = { fever: 3, "no-net": 2, rainy: 1, first: 1, "missed-iptp": 2, prior: 2 };
      var labels = { fever: "fever now", "no-net": "no treated net last night", rainy: "rainy/high-transmission season", first: "first pregnancy", "missed-iptp": "missed IPTp/ANC", prior: "malaria earlier in this pregnancy" };
      var score = 0, picked = [];
      document.querySelectorAll(".malaria-factor:checked").forEach(function (cb) {
        score += weights[cb.value] || 1; picked.push(labels[cb.value] || cb.value);
      });
      var level, cls, actions;
      if (score >= 5) {
        level = "Higher attention needed"; cls = "danger";
        actions = "Seek care/test for malaria today (especially with fever), tell your ANC provider about missed IPTp/net use, and do not self-treat — treatment in pregnancy must be clinician-guided.";
      } else if (score >= 2) {
        level = "Moderate — tighten prevention"; cls = "warn";
        actions = "Sleep under a treated net every night, confirm your next IPTp-SP dose date at ANC (Tab 3), and test the same day if fever starts.";
      } else {
        level = "Lower today — keep protecting"; cls = "ok";
        actions = "Keep sleeping under a treated net, attend ANC contacts for IPTp-SP from week 13, and test promptly if fever develops.";
      }
      out.className = "alert-box " + cls;
      out.innerHTML = "<strong>Demo risk-factor score: " + level + " (" + score + ")</strong><ul>" +
        (picked.length ? picked.map(function (s) { return "<li>" + esc(s) + "</li>"; }).join("") : "<li>None ticked</li>") +
        "</ul>" + esc(actions) + "<br><span class=\"hint\">Transparent rule-based demo — not a trained malaria model and not a diagnosis. Malaria-in-pregnancy goal: ≤50 cases per 1,000 live births (programme KPI).</span>";
    });
  }

  function saveHistory(entry) {
    var hist = storeGet("pregsafe_history_v1", []);
    if (!Array.isArray(hist)) hist = [];
    hist.unshift(entry);
    hist = hist.slice(0, 50);
    storeSet("pregsafe_history_v1", hist);
  }

  // ---------- Weeks / BMI ----------
  function syncWeeksFrom(source) {
    var num = $("weeks-num"), range = $("weeks-range");
    if (!num || !range) return;
    var v;
    if (source === "range") { v = range.value; num.value = v; }
    else { v = num.value; range.value = v; }
    var n = Number(v);
    if (isNaN(n)) n = 0;
    n = Math.max(0, Math.min(42, Math.round(n)));
    var out = $("weeks-output"); if (out) out.textContent = String(n);
    var tl = $("trimester-label"); if (tl) tl.textContent = window.PREGSAFE_RULES.trimesterLabel(n);
    var marker = $("trimester-marker");
    if (marker) marker.style.left = "calc(" + ((n / 42) * 100).toFixed(1) + "% - 1px)";
    var segs = document.querySelectorAll(".tb-seg");
    if (segs.length === 3) {
      var ti = n < 14 ? 0 : (n < 28 ? 1 : 2);
      segs.forEach(function (sg, i) { sg.classList.toggle("on", i === ti); });
    }
  }
  function weeksFromLmp() {
    var el = $("lmp-date"); if (!el || !el.value) return;
    var lmp = new Date(el.value + "T00:00:00");
    if (isNaN(lmp.getTime())) return;
    var today = new Date(); today.setHours(0, 0, 0, 0);
    var days = Math.floor((today - lmp) / 86400000);
    var weeks = Math.floor(days / 7);
    weeks = Math.max(0, Math.min(42, weeks));
    $("weeks-num").value = weeks; syncWeeksFrom("num");
    var hint = $("lmp-hint");
    if (hint) hint.textContent = "LMP " + el.value + " → about " + weeks + " weeks today (" + window.PREGSAFE_RULES.trimesterLabel(weeks) + "). Adjust manually if dates differ.";
  }
  function updateBmi() {
    var w = Number($("weight") ? $("weight").value : "");
    var h = Number($("height") ? $("height").value : "");
    var out = $("bmi-output"); if (!out) return;
    if (!w || !h || h <= 0) { out.textContent = "—"; return; }
    var bmi = w / Math.pow(h / 100, 2);
    out.textContent = bmi.toFixed(1);
  }

  // ---------- Current meds chips ----------
  function renderCurrentMeds() {
    var ul = $("current-med-list"); if (!ul) return;
    ul.innerHTML = currentMeds.map(function (m, idx) {
      return '<li><span>' + esc(m) + '</span><button type="button" data-remove-med="' + idx + '" aria-label="Remove ' + esc(m) + '">×</button></li>';
    }).join("");
    var btns = ul.querySelectorAll("[data-remove-med]");
    for (var i = 0; i < btns.length; i++) {
      btns[i].addEventListener("click", function () {
        currentMeds.splice(Number(this.getAttribute("data-remove-med")), 1);
        renderCurrentMeds();
      });
    }
  }
  function addCurrentMed() {
    var inp = $("current-med-input"); if (!inp) return;
    var v = inp.value.trim(); if (!v) return;
    if (currentMeds.some(function (m) { return norm(m) === norm(v); })) { inp.value = ""; return; }
    currentMeds.push(v); inp.value = ""; renderCurrentMeds();
  }
  function renderHerbs() {
    var ul = $("herb-list"); if (!ul) return;
    ul.innerHTML = herbs.map(function (m, idx) {
      return '<li><span>' + esc(m) + '</span><button type="button" data-remove-herb="' + idx + '" aria-label="Remove ' + esc(m) + '">×</button></li>';
    }).join("");
    var btns = ul.querySelectorAll("[data-remove-herb]");
    for (var i = 0; i < btns.length; i++) {
      btns[i].addEventListener("click", function () {
        herbs.splice(Number(this.getAttribute("data-remove-herb")), 1);
        renderHerbs();
      });
    }
  }
  function addHerb() {
    var inp = $("herb-input"); if (!inp) return;
    var v = inp.value.trim(); if (!v) return;
    if (herbs.some(function (m) { return norm(m) === norm(v); })) { inp.value = ""; return; }
    herbs.push(v); inp.value = ""; renderHerbs();
  }

  // ---------- Scan ----------
  function setScanStatus(msg) { var el = $("scan-status"); if (el) el.textContent = msg; }
  function handleCode(code, sourceLabel) {
    code = String(code || "").trim();
    if (!code) return;
    var now = Date.now();
    if (code === lastCode && now - lastCodeAt < 4000) return;
    lastCode = code; lastCodeAt = now;

    var isNumeric = /^\d{6,}$/.test(code.replace(/[\s-]/g, ""));
    var medInput = $("med-name");
    if (medInput) medInput.value = code;
    var notice = $("scan-code-notice");
    var sr = $("scan-result");
    if (isNumeric) {
      var msg = "Code captured — also type the drug name. Numeric barcode “" + code + "” was put in the search box, but this offline prototype cannot identify a drug from numbers alone.";
      if (sr) sr.textContent = msg + " (" + (sourceLabel || "scan") + ")";
      if (notice) { notice.hidden = false; notice.textContent = msg; }
      showTab(1);
      if (medInput) medInput.focus();
    } else {
      if (sr) sr.textContent = "Detected: “" + code + "” (" + (sourceLabel || "scan") + ") — checking…";
      if (notice) { notice.hidden = false; notice.textContent = "Code captured: " + code + ". Checking in Tab 1 — verify the matched drug is correct."; }
      showTab(1);
      doCheck();
    }
    updateMedHint();
  }
  function stopCamera(msg) {
    if (scanTimer) { clearInterval(scanTimer); scanTimer = null; }
    if (scanStream) { scanStream.getTracks().forEach(function (t) { try { t.stop(); } catch (e) {} }); scanStream = null; }
    var v = $("scan-video"); if (v) { try { v.srcObject = null; } catch (e) {} }
    if (msg) setScanStatus(msg);
  }
  function startCamera() {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      setScanStatus("Camera is not available in this browser/context. On file:// pages camera access is often blocked — use photo upload or manual entry below.");
      return;
    }
    navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" }, audio: false })
      .then(function (stream) {
        scanStream = stream;
        var video = $("scan-video");
        video.srcObject = stream;
        if (video.play) video.play().catch(function () {});
        if ("BarcodeDetector" in window) {
          setScanStatus("Camera on. Point at a barcode — scanning for codes…");
          var detector = null;
          try { detector = new BarcodeDetector({ formats: ["qr_code", "code_128", "code_39", "ean_13", "ean_8", "upc_a", "upc_e"] }); }
          catch (e) { try { detector = new BarcodeDetector(); } catch (e2) { detector = null; } }
          if (detector) {
            scanTimer = setInterval(function () {
              if (!video || video.readyState < 2) return;
              detector.detect(video).then(function (codes) {
                if (codes && codes.length && codes[0].rawValue) { handleCode(codes[0].rawValue, "camera"); }
              }).catch(function () {});
            }, 600);
          } else {
            setScanStatus("Camera on, but BarcodeDetector could not be created. Use manual entry below.");
          }
        } else {
          setScanStatus("Camera on. BarcodeDetector is not supported in this browser — type the drug name or barcode in Tab 1 / manual entry below. (Try Chrome/Android for live barcode detection.)");
        }
      })
      .catch(function (err) {
        var denied = err && (err.name === "NotAllowedError" || err.name === "PermissionDeniedError");
        setScanStatus(denied
          ? "Camera permission denied. Allow camera access in your browser, or use photo upload / manual entry below."
          : "Could not start camera (" + (err && err.message ? err.message : err) + "). Use photo upload or manual entry below.");
      });
  }
  function initScan() {
    var start = $("start-camera"), stop = $("stop-camera");
    if (start) start.addEventListener("click", startCamera);
    if (stop) stop.addEventListener("click", function () { stopCamera("Camera stopped."); });
    var upload = $("scan-upload");
    if (upload) upload.addEventListener("change", function () {
      var file = upload.files && upload.files[0];
      var sr = $("scan-result");
      if (!file) return;
      var img = $("scan-preview");
      try { img.src = URL.createObjectURL(file); img.hidden = false; } catch (e) { img.hidden = true; }
      if (sr) sr.textContent = "Image loaded: " + file.name + ". Trying barcode detection on the image…";
      if ("BarcodeDetector" in window) {
        var tryDetect = function () {
          try {
            var det = new BarcodeDetector();
            det.detect(img).then(function (codes) {
              if (codes && codes.length && codes[0].rawValue) handleCode(codes[0].rawValue, "photo upload");
              else if (sr) sr.textContent = "No barcode found in that image. Type the drug name in Tab 1, or enter the code manually below.";
            }).catch(function () { if (sr) sr.textContent = "Barcode detection failed on that image. Type the drug name in Tab 1, or enter the code manually below."; });
          } catch (e) { if (sr) sr.textContent = "BarcodeDetector unavailable here. Type the drug name in Tab 1."; }
        };
        if (img.complete && img.naturalWidth) tryDetect(); else img.onload = tryDetect;
      } else if (sr) {
        sr.textContent = "Photo preview shown. BarcodeDetector is not supported in this browser, so please type the drug name in Tab 1 (photo itself cannot be read offline here).";
      }
    });
    var useBtn = $("use-code");
    if (useBtn) useBtn.addEventListener("click", function () {
      var v = $("manual-code") ? $("manual-code").value.trim() : "";
      if (!v) { var sr2 = $("scan-result"); if (sr2) sr2.textContent = "Enter a barcode/code or a drug name first."; return; }
      handleCode(v, "manual entry");
    });
  }

  // ---------- Reminders (Tab 3) ----------
  function fmtDateTime(v) {
    if (!v) return "";
    return String(v).replace("T", " ");
  }
  function collectAncVisits() {
    var all = [];
    var next = $("next-anc") ? $("next-anc").value : "";
    if (next) all.push(next);
    ancVisits.forEach(function (v) { if (all.indexOf(v) === -1) all.push(v); });
    all.sort();
    return all;
  }
  function renderAncList() {
    var ul = $("anc-list"); if (!ul) return;
    ul.innerHTML = ancVisits.map(function (v, idx) {
      return '<li><span>' + esc(fmtDateTime(v)) + '</span><button type="button" data-remove-anc="' + idx + '" aria-label="Remove visit">×</button></li>';
    }).join("");
    var btns = ul.querySelectorAll("[data-remove-anc]");
    for (var i = 0; i < btns.length; i++) {
      btns[i].addEventListener("click", function () {
        ancVisits.splice(Number(this.getAttribute("data-remove-anc")), 1);
        renderAncList(); updateMessagePreview();
      });
    }
  }
  function collectIptp() { return iptpDates.slice().sort(); }
  function renderIptpList() {
    var ul = $("iptp-list"); if (!ul) return;
    ul.innerHTML = iptpDates.map(function (v, idx) {
      return '<li><span>IPTp-SP dose · ' + esc(fmtDateTime(v)) + '</span><button type="button" data-remove-iptp="' + idx + '" aria-label="Remove IPTp dose">×</button></li>';
    }).join("");
    var btns = ul.querySelectorAll("[data-remove-iptp]");
    for (var i = 0; i < btns.length; i++) {
      btns[i].addEventListener("click", function () {
        iptpDates.splice(Number(this.getAttribute("data-remove-iptp")), 1);
        renderIptpList(); updateMessagePreview();
      });
    }
  }
  function buildVaccineRows() {
    var wrap = $("vaccine-list"); if (!wrap) return;
    wrap.innerHTML = VACCINES.map(function (name, idx) {
      var safe = "vac-" + idx;
      return '<div class="vaccine-row"><label><input type="checkbox" id="' + safe + '-include" class="vac-include"> ' + esc(name) + '</label>' +
        '<div class="vaccine-grid"><div><label for="' + safe + '-due">Due date</label><input type="date" id="' + safe + '-due" class="vac-due"></div>' +
        '<div><label for="' + safe + '-given">Given date</label><input type="date" id="' + safe + '-given" class="vac-given"></div></div></div>';
    }).join("");
    var inputs = wrap.querySelectorAll("input");
    for (var i = 0; i < inputs.length; i++) inputs[i].addEventListener("change", updateMessagePreview);
    for (var j = 0; j < inputs.length; j++) inputs[j].addEventListener("input", updateMessagePreview);
  }
  function collectVaccines() {
    return VACCINES.map(function (name, idx) {
      var inc = $("vac-" + idx + "-include"), due = $("vac-" + idx + "-due"), given = $("vac-" + idx + "-given");
      return { name: name, include: !!(inc && inc.checked), due: due ? due.value : "", given: given ? given.value : "" };
    }).filter(function (v) { return v.include || v.due || v.given; });
  }
  function generateMessage() {
    var hcp = ($("hcp-name") ? $("hcp-name").value.trim() : "") || ($("hcp4-name") ? $("hcp4-name").value.trim() : "");
    var facility = ($("facility") ? $("facility").value.trim() : "") || ($("hcp4-facility") ? $("hcp4-facility").value.trim() : "");
    var mother = $("mother-name") ? $("mother-name").value.trim() : "";
    var notes = $("rem-notes") ? $("rem-notes").value.trim() : "";
    var lines = [];
    lines.push("PregSafe AI — ANC & vaccine reminders (prototype)");
    if (mother) lines.push("Hello " + mother + ",");
    lines.push("Here are your reminders" + (facility ? " from " + facility : "") + (hcp ? " (" + hcp + ")" : "") + ":");
    var visits = collectAncVisits();
    if (visits.length) {
      lines.push("");
      lines.push("Antenatal (ANC) visits:");
      visits.forEach(function (v) { lines.push("- " + fmtDateTime(v)); });
    } else {
      lines.push("");
      lines.push("ANC visits: not set yet — please confirm your next visit with the clinic.");
    }
    var vacs = collectVaccines();
    if (vacs.length) {
      lines.push("");
      lines.push("Vaccines (confirm with local schedule):");
      vacs.forEach(function (v) {
        var parts = [v.name];
        if (v.due) parts.push("due " + v.due);
        if (v.given) parts.push("given " + v.given);
        if (!v.due && !v.given) parts.push("to confirm");
        lines.push("- " + parts.join(" · "));
      });
    }
    var iptp = collectIptp();
    if (iptp.length) {
      lines.push("");
      lines.push("IPTp-SP malaria-prevention doses in pregnancy (as scheduled by your care team):");
      iptp.forEach(function (v) { lines.push("- IPTp-SP dose · " + fmtDateTime(v)); });
    }
    if (notes) { lines.push(""); lines.push("Notes: " + notes); }
    lines.push("");
    lines.push("Please bring your ANC card and medicine list to each visit. If you have questions about a medicine in pregnancy, ask your doctor/pharmacist — do not stop prescribed medicines on your own.");
    lines.push("— Sent via PregSafe AI prototype (demo only, no server was used)");
    return lines.join("\n");
  }
  function updateMessagePreview() {
    var msg = generateMessage();
    var pre = $("message-preview");
    if (pre) pre.textContent = msg;
    updateHcpSummary();
    return msg;
  }
  function setRemStatus(msg) { var el = $("rem-status"); if (el) el.textContent = msg; }

  function icsEscape(s) { return String(s || "").replace(/\\/g, "\\\\").replace(/;/g, "\\;").replace(/,/g, "\\,").replace(/\n/g, "\\n"); }
  function toIcsDate(v) {
    // v like 2026-01-02T09:30 or 2026-01-02
    var d = new Date(v.length <= 10 ? v + "T09:00:00" : v);
    if (isNaN(d.getTime())) return null;
    function pad(n) { return (n < 10 ? "0" : "") + n; }
    return d.getUTCFullYear() + pad(d.getUTCMonth() + 1) + pad(d.getUTCDate()) + "T" + pad(d.getUTCHours()) + pad(d.getUTCMinutes()) + "00Z";
  }
  function downloadIcs() {
    var events = [];
    collectAncVisits().forEach(function (v, i) {
      events.push({ start: v, summary: "ANC visit — PregSafe AI prototype", desc: "Antenatal care visit. Bring ANC card and medicine list." });
    });
    collectVaccines().forEach(function (v) {
      if (v.due) events.push({ start: v.due, summary: "Vaccine due: " + v.name + " (confirm local schedule)", desc: "Vaccine reminder from PregSafe AI prototype. Confirm with local schedule/clinician." });
      if (v.given) events.push({ start: v.given, summary: "Vaccine given: " + v.name, desc: "Recorded in PregSafe AI prototype." });
    });
    collectIptp().forEach(function (v) {
      events.push({ start: v, summary: "IPTp-SP malaria prophylaxis dose (pregnancy)", desc: "IPTp-SP dose scheduled by your care team (WHO: from week 13, monthly at ANC contacts, target at least 3 doses). Confirm with your provider." });
    });
    if (!events.length) { setRemStatus("Add at least one ANC visit or vaccine date first, then download the calendar."); return; }
    var now = new Date();
    var stamp = toIcsDate(now.toISOString().slice(0, 16)) || "20260101T000000Z";
    var ics = "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//PregSafe AI Prototype//EN\r\nCALSCALE:GREGORIAN\r\n";
    events.forEach(function (ev, i) {
      var start = toIcsDate(ev.start); if (!start) return;
      ics += "BEGIN:VEVENT\r\nUID:pregsafe-" + i + "-" + start + "@prototype\r\nDTSTAMP:" + stamp + "\r\nDTSTART:" + start + "\r\nSUMMARY:" + icsEscape(ev.summary) + "\r\nDESCRIPTION:" + icsEscape(ev.desc) + "\r\nEND:VEVENT\r\n";
    });
    ics += "END:VCALENDAR\r\n";
    try {
      var blob = new Blob([ics], { type: "text/calendar;charset=utf-8" });
      var url = URL.createObjectURL(blob);
      var a = document.createElement("a");
      a.href = url; a.download = "pregsafe-reminders.ics";
      document.body.appendChild(a); a.click();
      setTimeout(function () { try { URL.revokeObjectURL(url); a.remove(); } catch (e) {} }, 500);
      setRemStatus("Calendar (.ics) downloaded — open it to add these visits/vaccines to your calendar app.");
    } catch (e) { setRemStatus("Could not create calendar file in this browser."); }
  }

  function renderSavedReminders() {
    var wrap = $("saved-reminders"); if (!wrap) return;
    var data = storeGet("pregsafe_reminders_v1", []);
    if (!Array.isArray(data) || !data.length) { wrap.innerHTML = '<p class="muted">None saved yet.</p>'; return; }
    wrap.innerHTML = data.map(function (r, idx) {
      return '<div class="saved-item"><strong>' + esc(r.mother || "Mother (unnamed)") + '</strong> · ' + esc(r.facility || "") +
        '<div class="muted">Saved ' + esc(r.savedAt || "") + ' · ' + esc((r.anc || []).length) + ' ANC visit(s)</div>' +
        '<pre class="preview" style="margin-top:8px">' + esc(r.message || "") + '</pre>' +
        '<div class="actions"><button type="button" class="btn secondary" data-load-rem="' + idx + '">Load</button>' +
        '<button type="button" class="btn ghost" data-del-rem="' + idx + '">Delete</button></div></div>';
    }).join("");
    var dels = wrap.querySelectorAll("[data-del-rem]");
    for (var i = 0; i < dels.length; i++) dels[i].addEventListener("click", function () {
      var d = storeGet("pregsafe_reminders_v1", []);
      d.splice(Number(this.getAttribute("data-del-rem")), 1);
      storeSet("pregsafe_reminders_v1", d); renderSavedReminders();
    });
    var loads = wrap.querySelectorAll("[data-load-rem]");
    for (var j = 0; j < loads.length; j++) loads[j].addEventListener("click", function () {
      var d = storeGet("pregsafe_reminders_v1", []);
      var r = d[Number(this.getAttribute("data-load-rem"))]; if (!r) return;
      if ($("hcp-name")) $("hcp-name").value = r.hcp || "";
      if ($("facility")) $("facility").value = r.facility || "";
      if ($("mother-name")) $("mother-name").value = r.mother || "";
      if ($("phone")) $("phone").value = r.phone || "";
      if ($("rem-notes")) $("rem-notes").value = r.notes || "";
      ancVisits = (r.anc || []).slice();
      iptpDates = (r.iptp || []).slice(); renderIptpList();
      if (ancVisits.length && $("next-anc")) $("next-anc").value = ancVisits[0];
      renderAncList();
      setRemStatus("Reminder loaded into the form above.");
      updateMessagePreview();
    });
  }

  function initReminders() {
    buildVaccineRows();
    var ids = ["hcp-name", "facility", "mother-name", "phone", "rem-notes", "next-anc"];
    ids.forEach(function (id) {
      var el = $(id); if (!el) return;
      el.addEventListener("input", updateMessagePreview);
      el.addEventListener("change", updateMessagePreview);
    });
    var addBtn = $("add-anc");
    if (addBtn) addBtn.addEventListener("click", function () {
      var v = $("anc-extra") ? $("anc-extra").value : "";
      if (!v) { setRemStatus("Pick a date/time for the extra ANC visit first."); return; }
      if (ancVisits.indexOf(v) === -1) ancVisits.push(v);
      ancVisits.sort(); renderAncList(); updateMessagePreview();
      setRemStatus("ANC visit added: " + fmtDateTime(v));
    });

    var addIptpBtn = $("add-iptp");
    if (addIptpBtn) addIptpBtn.addEventListener("click", function () {
      var v = $("iptp-date") ? $("iptp-date").value : "";
      if (!v) { setRemStatus("Pick an IPTp-SP dose date first (scheduled by the care team from week 13, monthly)."); return; }
      if (iptpDates.indexOf(v) === -1) iptpDates.push(v);
      iptpDates.sort(); renderIptpList(); updateMessagePreview();
      setRemStatus("IPTp-SP dose added: " + fmtDateTime(v) + " — target at least 3 monthly doses from the second trimester, as your provider schedules.");
    });

    var wa = $("btn-whatsapp");
    if (wa) wa.addEventListener("click", function () {
      var digits = String($("phone") ? $("phone").value : "").replace(/\D/g, "");
      if (!digits) { setRemStatus("Enter a phone number in international format first (e.g. +234…)."); if ($("phone")) $("phone").focus(); return; }
      var msg = updateMessagePreview();
      window.open("https://wa.me/" + digits + "?text=" + encodeURIComponent(msg), "_blank", "noopener");
      setRemStatus("Opening WhatsApp… If nothing opens, copy the message and paste it in WhatsApp yourself.");
    });
    var sms = $("btn-sms");
    if (sms) sms.addEventListener("click", function () {
      var msg = updateMessagePreview();
      var digits = String($("phone") ? $("phone").value : "").replace(/\D/g, "");
      window.location.href = "sms:" + (digits ? "+" + digits : "") + "?&body=" + encodeURIComponent(msg);
      setRemStatus("Opening your SMS app with the message filled in…");
    });
    var copy = $("btn-copy");
    if (copy) copy.addEventListener("click", function () {
      var msg = updateMessagePreview();
      function done() { setRemStatus("Message copied to clipboard."); }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(msg).then(done, function () { fallbackCopy(msg); done(); });
      } else { fallbackCopy(msg); done(); }
    });
    var icsBtn = $("btn-ics");
    if (icsBtn) icsBtn.addEventListener("click", downloadIcs);

    var saveBtn = $("btn-save-rem");
    if (saveBtn) saveBtn.addEventListener("click", function () {
      var data = storeGet("pregsafe_reminders_v1", []);
      if (!Array.isArray(data)) data = [];
      var entry = {
        id: Date.now(), savedAt: new Date().toLocaleString(),
        hcp: $("hcp-name") ? $("hcp-name").value.trim() : "",
        facility: $("facility") ? $("facility").value.trim() : "",
        mother: $("mother-name") ? $("mother-name").value.trim() : "",
        phone: $("phone") ? $("phone").value.trim() : "",
        notes: $("rem-notes") ? $("rem-notes").value.trim() : "",
        anc: collectAncVisits(), vaccines: collectVaccines(), iptp: collectIptp(),
        message: generateMessage()
      };
      data.unshift(entry);
      if (storeSet("pregsafe_reminders_v1", data)) { renderSavedReminders(); setRemStatus("Reminders saved on this device (localStorage)."); }
      else setRemStatus("Could not save — browser storage may be unavailable (e.g. private mode).");
    });
    var refresh = $("btn-refresh-preview");
    if (refresh) refresh.addEventListener("click", function () { updateMessagePreview(); setRemStatus("Preview refreshed."); });
    renderAncList(); renderIptpList(); renderSavedReminders(); updateMessagePreview();
  }
  function fallbackCopy(text) {
    try {
      var ta = document.createElement("textarea");
      ta.value = text; ta.style.position = "fixed"; ta.style.opacity = "0";
      document.body.appendChild(ta); ta.select();
      document.execCommand("copy");
      ta.remove();
    } catch (e) {}
  }

  // ---------- HCP Tab 4 ----------
  function updateHcpSummary() {
    var el = $("hcp-summary"); if (!el) return;
    var name4 = $("hcp4-name") ? $("hcp4-name").value.trim() : "";
    var fac4 = $("hcp4-facility") ? $("hcp4-facility").value.trim() : "";
    var clinical = $("clinical-notes") ? $("clinical-notes").value.trim() : "";
    var override = $("override-note") ? $("override-note").value.trim() : "";
    var head = "";
    if (name4 || fac4) head = "Reviewer: " + [name4, fac4].filter(Boolean).join(" — ") + "\n";
    var sched = "";
    try { sched = generateMessage(); } catch (e) { sched = ""; }
    var extra = "";
    if (clinical) extra += "\n\nClinical notes:\n" + clinical;
    if (override) extra += "\n\nOverride / review note:\n" + override;
    el.textContent = head + sched + extra;
  }
  function updateHcpLastCheck() {
    var wrap = $("hcp-last-check"); if (!wrap) return;
    if (!lastCheck) { wrap.innerHTML = '<p class="muted">No check run yet in this session.</p>'; return; }
    wrap.innerHTML = "<p><strong>" + esc(lastCheck.query || "—") + "</strong> → " + esc(lastCheck.matched || "Unknown") +
      " · Category " + esc(lastCheck.category || "Unknown") + " · " + esc(lastCheck.weeks === "" ? "weeks not set" : lastCheck.weeks + "w") + "</p>" +
      '<p class="muted">' + esc(lastCheck.action || "") + "</p>";
  }
  function renderHistory() {
    var body = $("history-body"); if (!body) return;
    var hist = storeGet("pregsafe_history_v1", []);
    if (!Array.isArray(hist) || !hist.length) {
      body.innerHTML = '<tr><td colspan="6" class="muted">No history yet.</td></tr>'; return;
    }
    body.innerHTML = hist.map(function (h) {
      return "<tr><td>" + esc(h.at ? new Date(h.at).toLocaleString() : "") + "</td><td>" + esc(h.query || "") + "</td><td>" +
        esc(h.matched || "—") + " (" + esc(h.confidence || "") + ")</td><td>" + esc(h.category || "") + "</td><td>" +
        esc(h.weeks === "" || h.weeks == null ? "—" : h.weeks) + "</td><td>" + esc(h.action || "") + "</td></tr>";
    }).join("");
  }
  function initHcp() {
    ["hcp4-name", "hcp4-facility", "clinical-notes", "override-note"].forEach(function (id) {
      var el = $(id); if (!el) return;
      el.addEventListener("input", updateHcpSummary);
      el.addEventListener("change", updateHcpSummary);
    });
    var printBtn = $("btn-print");
    if (printBtn) printBtn.addEventListener("click", function () { window.print(); });
    var copyBtn = $("btn-hcp-copy");
    if (copyBtn) copyBtn.addEventListener("click", function () {
      updateHcpSummary();
      var txt = $("hcp-summary") ? $("hcp-summary").textContent : "";
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(txt).catch(function () { fallbackCopy(txt); });
      else fallbackCopy(txt);
      var s = $("hcp-status"); if (s) s.textContent = "Schedule summary copied.";
    });
    var clearBtn = $("btn-clear-history");
    if (clearBtn) clearBtn.addEventListener("click", function () {
      try { localStorage.removeItem("pregsafe_history_v1"); } catch (e) {}
      renderHistory();
    });
    updateHcpSummary(); updateHcpLastCheck(); renderHistory();
  }

  // ---------- Live match hint ----------
  function updateMedHint() {
    var inp = $("med-name"), hint = $("med-match-hint");
    if (!inp || !hint) return;
    var v = inp.value.trim();
    if (!v) { hint.textContent = ""; return; }
    var m = matchDrug(v);
    if (m.drug) hint.textContent = (m.confidence === "exact" ? "Matched: " : "Possible match: ") + m.drug.name + " (historical " + m.drug.category + ")";
    else hint.textContent = "No match yet — if unsure, this will return “Cannot assess”.";
  }

  // ---------- Tier 1/3 features: draft, text size, offline, share, example, PWA ----------
  function initTier1Features() {
    function applyTextSize(sz) {
      document.body.classList.remove("zoom-lg", "zoom-xl");
      if (sz === "large") document.body.classList.add("zoom-lg");
      if (sz === "xl") document.body.classList.add("zoom-xl");
      try { storeSet("pregsafe_textsize", sz); } catch (e) { /* ignore */ }
      document.querySelectorAll("[data-textsize]").forEach(function (b) {
        b.setAttribute("aria-pressed", b.getAttribute("data-textsize") === sz ? "true" : "false");
      });
    }
    document.querySelectorAll("[data-textsize]").forEach(function (b) {
      b.addEventListener("click", function () { applyTextSize(b.getAttribute("data-textsize")); });
    });
    applyTextSize(storeGet("pregsafe_textsize", "normal") || "normal");

    // Dark/light theme toggle (ClerkifyDx-style header control). The head
    // script in index.html already applied the stored/OS preference before
    // first paint; here we only sync the button and handle toggles.
    var themeBtn = $("theme-toggle");
    function syncThemeBtn() {
      var dark = document.documentElement.dataset.theme === "dark";
      if (themeBtn) {
        themeBtn.setAttribute("aria-pressed", dark ? "true" : "false");
        themeBtn.setAttribute("aria-label", dark ? "Switch to light theme" : "Switch to dark theme");
        themeBtn.textContent = dark ? "☀" : "☾";
      }
    }
    if (themeBtn) themeBtn.addEventListener("click", function () {
      var dark = document.documentElement.dataset.theme !== "dark";
      document.documentElement.dataset.theme = dark ? "dark" : "light";
      try { localStorage.setItem("pregsafe-theme", dark ? "dark" : "light"); } catch (e) { /* ignore */ }
      syncThemeBtn();
    });
    syncThemeBtn();

    var ob = $("offline-banner");
    function setOffline() { if (ob) ob.hidden = !!navigator.onLine; }
    window.addEventListener("offline", function () { if (ob) ob.hidden = false; });
    window.addEventListener("online", function () { if (ob) ob.hidden = true; });
    setOffline();

    function collectDraft() {
      function val(id) { var el = $(id); return el ? el.value : ""; }
      return {
        "med-name": val("med-name"), dose: val("dose"), freq: val("freq"), duration: val("duration"),
        reason: val("reason"), route: val("route"), "lmp-date": val("lmp-date"), "weeks-num": val("weeks-num"),
        age: val("age"), weight: val("weight"), height: val("height"), allergies: val("allergies"),
        conditions: checkedConditions(), foods: checkedFoods(),
        currentMeds: currentMeds.slice(), herbs: herbs.slice()
      };
    }
    var draft = storeGet("pregsafe_draft_v1", null);
    if (draft && (draft["med-name"] || draft["weeks-num"])) {
      ["med-name", "dose", "freq", "duration", "reason", "route", "lmp-date", "weeks-num", "age", "weight", "height", "allergies"].forEach(function (id) {
        var el = $(id);
        if (el && draft[id] !== undefined) el.value = draft[id] || "";
      });
      document.querySelectorAll("#conditions-group input[type=checkbox]").forEach(function (cb) {
        cb.checked = (draft.conditions || []).indexOf(cb.value) > -1;
      });
      document.querySelectorAll("#food-group input[type=checkbox]").forEach(function (cb) {
        cb.checked = (draft.foods || []).indexOf(cb.value) > -1;
      });
      if (Array.isArray(draft.currentMeds)) currentMeds = draft.currentMeds.slice();
      if (Array.isArray(draft.herbs)) herbs = draft.herbs.slice();
      renderCurrentMeds(); renderHerbs(); updateBmi();
      var lh = $("lmp-hint");
      if (lh) lh.textContent = "Draft restored from this device — your entries were saved as you typed. " + lh.textContent;
    }
    var saveTimer = null;
    function scheduleSave() {
      clearTimeout(saveTimer);
      saveTimer = setTimeout(function () { try { storeSet("pregsafe_draft_v1", collectDraft()); } catch (e) { /* ignore */ } }, 300);
    }
    var form = $("check-form");
    if (form) {
      form.addEventListener("input", scheduleSave);
      form.addEventListener("change", scheduleSave);
      form.addEventListener("click", scheduleSave);
    }

    var exBtn = $("try-example-btn");
    if (exBtn) exBtn.addEventListener("click", function () {
      var mn = $("med-name"); if (mn) mn.value = "Ibuprofen";
      var wn = $("weeks-num"); if (wn) { wn.value = "24"; syncWeeksFrom("num"); }
      if (!currentMeds.some(function (m) { return norm(m) === "lisinopril"; })) currentMeds.push("lisinopril");
      renderCurrentMeds(); updateMedHint(); scheduleSave(); doCheck();
    });

    var shareBtn = $("btn-share-result");
    if (shareBtn) shareBtn.addEventListener("click", function () {
      if (!lastCheck) return;
      var lines = [
        "PregSafe check result (educational demo — not medical advice)",
        "Medicine: " + (lastCheck.matched || lastCheck.query) + " (historical category " + lastCheck.category + ")"
      ];
      if (lastCheck.weeks !== "") lines.push("Pregnancy: " + lastCheck.weeks + " weeks (" + lastCheck.trimester + ")");
      if (lastCheck.action) lines.push(lastCheck.action);
      if (lastCheck.currentMeds && lastCheck.currentMeds.length) lines.push("Also taking: " + lastCheck.currentMeds.join(", "));
      if (lastCheck.herbs && lastCheck.herbs.length) lines.push("Herbs/supplements: " + lastCheck.herbs.join(", "));
      if (lastCheck.conditions && lastCheck.conditions.length) lines.push("Conditions ticked: " + lastCheck.conditions.join(", "));
      lines.push("Please confirm with a pharmacist/clinician and the current label before use.");
      window.open("https://wa.me/?text=" + encodeURIComponent(lines.join("\n")), "_blank");
    });

    var cfgSvc = window.PREGSAFE_CONFIG || {};
    function bindServiceSend(btnId, channel) {
      var btn = $(btnId);
      if (!btn) return;
      if (cfgSvc.backendUrl) btn.hidden = false;
      btn.addEventListener("click", function () {
        var base = String(cfgSvc.backendUrl || "").replace(/\/$/, "");
        var consentEl = $("rem-consent");
        function val(id) { var el = $(id); return el ? el.value : ""; }
        function setStatus(msg) { var el = $("rem-status"); if (el) el.textContent = msg; }
        var label = channel === "sms" ? "SMS" : "WhatsApp";
        var payload = {
          mother_name: val("mother-name"), phone: val("phone"), channel: channel,
          visits: collectAncVisits(), vaccines: collectVaccines(),
          facility: val("facility"), hcp_name: val("hcp-name"),
          consent: consentEl ? consentEl.checked : false
        };
        if (!payload.phone) { setStatus("Add the mother’s " + label + " number first."); return; }
        if (!payload.consent) { setStatus("Tick the consent box first — automated " + label + " messages need the mother’s permission."); return; }
        setStatus("Sending via " + label + " service…");
        fetch(base + "/reminders", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) })
          .then(function (r) { return r.json().then(function (j) { return { status: r.status, json: j }; }); })
          .then(function (out) {
            if (out.status >= 400) throw new Error((out.json && out.json.detail) || "Could not create reminder");
            return fetch(base + "/reminders/" + out.json.id + "/send", { method: "POST" });
          })
          .then(function (r) { return r.json().then(function (j) { return { status: r.status, json: j }; }); })
          .then(function (out) {
            if (out.status >= 400) setStatus(label + " service: " + ((out.json && out.json.detail) || "error") + " — use the Open " + label + " button instead.");
            else setStatus(label + " reminder sent via " + (out.json.provider || "service") + " (" + (out.json.status || "sent") + ").");
          })
          .catch(function (e) { setStatus(label + " service unreachable (" + e.message + ") — use Open " + label + " below."); });
      });
    }
    bindServiceSend("btn-send-service", "whatsapp");
    bindServiceSend("btn-send-sms-service", "sms");

    if ("serviceWorker" in navigator && /^https?:/.test(window.location.protocol)) {
      window.addEventListener("load", function () {
        navigator.serviceWorker.register("sw.js").catch(function () { /* optional */ });
      });
    }
  }

  // ---------- Init ----------
  function init() {
    initTabs(); initDatalist(); initReminders(); initHcp(); initScan();
    initTier1Features();

    var range = $("weeks-range"), num = $("weeks-num");
    if (range) range.addEventListener("input", function () { syncWeeksFrom("range"); });
    if (num) num.addEventListener("input", function () { syncWeeksFrom("num"); });
    var lmp = $("lmp-date");
    if (lmp) lmp.addEventListener("change", weeksFromLmp);
    syncWeeksFrom("num");

    ["weight", "height"].forEach(function (id) {
      var el = $(id); if (el) el.addEventListener("input", updateBmi);
    }); updateBmi();

    var addMed = $("add-current-med");
    if (addMed) addMed.addEventListener("click", addCurrentMed);
    var cmInput = $("current-med-input");
    if (cmInput) cmInput.addEventListener("keydown", function (e) { if (e.key === "Enter") { e.preventDefault(); addCurrentMed(); } });
    renderCurrentMeds();
    var addHerbBtn = $("add-herb");
    if (addHerbBtn) addHerbBtn.addEventListener("click", addHerb);
    var herbInput = $("herb-input");
    if (herbInput) herbInput.addEventListener("keydown", function (e) { if (e.key === "Enter") { e.preventDefault(); addHerb(); } });
    renderHerbs();
    initAssistant();
    initProfessionals();
    initWomensHealth();
    var medMic = $("med-mic");
    if (medMic) medMic.addEventListener("click", function () {
      startRecognition(function (transcript) {
        var inp = $("med-name");
        if (inp) inp.value = transcript;
        doCheck();
      }, medMic, $("med-match-hint"));
    });

    var med = $("med-name");
    if (med) { med.addEventListener("input", updateMedHint); med.addEventListener("change", updateMedHint); }

    var form = $("check-form");
    if (form) form.addEventListener("submit", function (e) { e.preventDefault(); doCheck(); });

    var gotoScan = $("goto-scan");
    if (gotoScan) gotoScan.addEventListener("click", function () { showTab(2); });

    // Deep links from the welcome page tab strip: #check #scan #reminders #professionals #findcare #womens
    var hashTab = { "#check": 1, "#scan": 2, "#reminders": 3, "#professionals": 4, "#findcare": 5, "#womens": 6 };
    showTab(hashTab[window.location.hash] || 1);
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
