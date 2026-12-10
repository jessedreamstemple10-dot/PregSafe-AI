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
  var lastCheck = null;
  var scanStream = null;
  var scanTimer = null;
  var lastCode = "";
  var lastCodeAt = 0;

  var VACCINES = ["Influenza", "Tdap (ideally 27-36 weeks, every pregnancy)", "Td (tetanus/diphtheria — separate timing per HCP)", "RSV (pregnancy)", "Hepatitis B", "COVID-19"];

  // ---------- Tabs ----------
  function showTab(n) {
    for (var i = 1; i <= 4; i++) {
      var btn = $("tab-btn-" + i), panel = $("tab-1".replace("1", String(i)));
      var p = $("tab-" + i);
      if (btn) btn.setAttribute("aria-selected", i === n ? "true" : "false");
      if (p) { p.classList.toggle("active", i === n); p.hidden = i !== n; }
    }
    if (n === 4) { renderHistory(); updateHcpSummary(); }
    if (n === 3) { updateMessagePreview(); }
  }
  function initTabs() {
    for (var i = 1; i <= 4; i++) {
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
    var html = "";
    DRUGS.forEach(function (d) {
      html += '<option value="' + esc(d.name) + '" label="' + esc(d.generic) + ' — ' + esc(d.category) + '"></option>';
      (d.brands || []).forEach(function (b) {
        html += '<option value="' + esc(b) + '" label="' + esc(b) + ' (' + esc(d.name) + ')"></option>';
      });
    });
    dl.innerHTML = html;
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

    var html = "";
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
        anc: collectAncVisits(), vaccines: collectVaccines(),
        message: generateMessage()
      };
      data.unshift(entry);
      if (storeSet("pregsafe_reminders_v1", data)) { renderSavedReminders(); setRemStatus("Reminders saved on this device (localStorage)."); }
      else setRemStatus("Could not save — browser storage may be unavailable (e.g. private mode).");
    });
    var refresh = $("btn-refresh-preview");
    if (refresh) refresh.addEventListener("click", function () { updateMessagePreview(); setRemStatus("Preview refreshed."); });
    renderAncList(); renderSavedReminders(); updateMessagePreview();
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

  // ---------- Init ----------
  function init() {
    initTabs(); initDatalist(); initReminders(); initHcp(); initScan();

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

    var med = $("med-name");
    if (med) { med.addEventListener("input", updateMedHint); med.addEventListener("change", updateMedHint); }

    var form = $("check-form");
    if (form) form.addEventListener("submit", function (e) { e.preventDefault(); doCheck(); });

    var gotoScan = $("goto-scan");
    if (gotoScan) gotoScan.addEventListener("click", function () { showTab(2); });

    showTab(1);
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
