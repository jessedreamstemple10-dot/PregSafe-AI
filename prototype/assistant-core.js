// PregSafe Assistant core — pure, DOM-free parsing logic (ES5, testable headless).
// The browser assistant (app.js) owns DOM, drug lookup, rules and voice; this file
// owns intent/slot parsing so memory, multi-intent and clarifying logic can be unit
// tested in Edge/cscript without a browser profile. No medical facts live here:
// emergency detection only routes to urgent care; drug facts come from app.js tools.
(function (global) {
  "use strict";

  function norm(s) {
    return String(s == null ? "" : s).toLowerCase().replace(/\s+/g, " ").trim();
  }

  var EMERGENCY_PATTERNS = [
    { re: /\bfever\b|\bfebrile\b|\btemperature\s+is\s+high\b/, label: "fever in pregnancy" },
    { re: /\b(vaginal\s+)?bleeding\b|\bblood\s+coming\s+out\b/, label: "bleeding" },
    { re: /\bsevere\s+headache\b|\bheadache\s+is\s+very\s+bad\b/, label: "severe headache" },
    { re: /\bfits\b|\bseizure\b|\bconvuls\w*\b/, label: "fits/seizure" },
    { re: /\b(baby|child)\b[^.]{0,30}\b(moving|move|kicking)\s+(much\s+)?(less|not|no)\b|\bno\s+(baby\s+)?movement\b|\breduced\s+(baby\s+)?movement\b/, label: "reduced baby movement" },
    { re: /\bsevere\s+(stomach|abdominal|belly)\s+pain\b|\b(pain|stomach pain)\s+is\s+severe\b/, label: "severe abdominal pain" },
    { re: /\bchest\s+pain\b|\bcan'?t\s+breathe\b|\bcannot\s+breathe\b|\bdifficulty\s+breathing\b/, label: "breathing difficulty" },
    { re: /\bunconscious\b|\bfainted\b|\bpassed\s+out\b/, label: "loss of consciousness" },
    { re: /\bwater\s+broke\b|\bmy\s+water\s+has\s+broken\b/, label: "waters broke" }
  ];

  function detectEmergency(text) {
    var t = " " + norm(text) + " ";
    for (var i = 0; i < EMERGENCY_PATTERNS.length; i++) {
      if (EMERGENCY_PATTERNS[i].re.test(t)) return EMERGENCY_PATTERNS[i].label;
    }
    return null;
  }

  function extractWeeks(text) {
    var t = norm(text);
    var m = t.match(/(\d{1,2})\s*weeks?\b/);
    if (m) {
      var w = parseInt(m[1], 10);
      if (w >= 0 && w <= 42) return w;
    }
    m = t.match(/\b(\d{1,2})\s*wks?\b/);
    if (m) {
      var w2 = parseInt(m[1], 10);
      if (w2 >= 0 && w2 <= 42) return w2;
    }
    return null;
  }

  function extractTrimester(text) {
    var t = norm(text);
    if (/\bfirst\s+trimester\b|\b1st\s+trimester\b/.test(t)) return 1;
    if (/\bsecond\s+trimester\b|\b2nd\s+trimester\b/.test(t)) return 2;
    if (/\bthird\s+trimester\b|\b3rd\s+trimester\b|\blast\s+trimester\b/.test(t)) return 3;
    return null;
  }

  // Bare short answers to a clarifying question, e.g. "24" or "24 weeks".
  function parseBareWeeks(text) {
    var t = norm(text).replace(/[?.!,]/g, " ").trim();
    var m = t.match(/^(\d{1,2})(\s*weeks?|\s*wks?)?$/);
    if (m) {
      var w = parseInt(m[1], 10);
      if (w >= 0 && w <= 42) return w;
    }
    return null;
  }

  function detectIntents(text) {
    var t = " " + norm(text) + " ";
    var intents = [];
    function has(re) { return re.test(t); }
    if (has(/\b(hi|hello|hey)\b/)) intents.push("greeting");
    if ((t.indexOf(" how ") !== -1 || t.indexOf("how do") !== -1) &&
        has(/\b(fill|use|start|form|complete)\b/)) intents.push("howto");
    if (has(/\bcategory\s*[abcdx]\b|\bwhat is\s*[abcdx]\s*($|[?.,])|\bletter\s*[abcdx]\b|\bmean(s)?\s+(by\s+)?[abcdx]\b/)) intents.push("category");
    if (has(/\btdap\b/) || has(/\s(td|tetanus)\s/) || (has(/\bdifference\b/) && has(/\btd\b/))) intents.push("vaccine");
    if (has(/\b(scan|camera|barcode)\b/)) intents.push("scan");
    if (has(/\b(reminder|reminders|antenatal|anc\b|vaccin\w*|whatsapp visit due)\b/)) intents.push("reminder");
    if ((has(/\bfind\b/) && has(/\b(doctor|care|professional|pharmacist|midwife|nurse|hospital|clinic)\b/)) ||
        has(/\brecommend\b|\bwho should\b|\bsee a\b|\bwhich (doctor|pharmacist|midwife|hospital)\b/)) intents.push("findcare");
    if (has(/\b(herb\w*|food|grapefruit|alcohol|calcium|iron|vitamin k|st john|ginger|garlic|leafy greens)\b/)) intents.push("herbfood");
    if (has(/\b(interact\w*|interaction|take together|taken together|same time)\b/)) intents.push("interaction");
    if (has(/\b(can i|should i|is it safe|safe to|safe in|take|taking|check|use|using)\b/) ||
        has(/\b(medicine|drug|tablet|capsule|pill)\b/)) intents.push("drugcheck");
    if (has(/\bwhy\b/)) intents.push("why");
    return intents;
  }

  function categoryLetter(text) {
    var t = norm(text);
    var m = t.match(/category\s*([abcdx])\b/) || t.match(/\bletter\s*([abcdx])\b/) ||
            t.match(/what is\s*([abcdx])\s*($|[?.,])/) || t.match(/means?\s+(by\s+)?category\s*([abcdx])\b/);
    if (m) return (m[1] || m[2] || "").toUpperCase() || null;
    return null;
  }

  function parse(raw) {
    var text = String(raw == null ? "" : raw);
    var intents = detectIntents(text);
    return {
      text: text,
      intents: intents,
      weeks: extractWeeks(text),
      trimester: extractTrimester(text),
      bareWeeks: parseBareWeeks(text),
      categoryLetter: categoryLetter(text),
      emergency: detectEmergency(text),
      asksWhy: intents.indexOf("why") !== -1,
      asksAlternative: /\b(alternative|instead|substitute|replace|another (drug|medicine|tablet|pill)|what else can i take)\b/.test(norm(text)),
      refersPrevious: /\b(it|this medicine|that medicine|this drug|that drug|this one|that one|the medicine|the drug)\b/.test(" " + norm(text) + " "),
      mentionsOtherMeds: /\b(other medicines|my medicines|my medication|my drugs|current medicines|with my)\b/.test(norm(text)) ||
                        /\binteract\w*\b/.test(norm(text)),
      isShort: norm(text).length <= 40
    };
  }

  global.PregSafeAssistantCore = {
    norm: norm,
    parse: parse,
    detectIntents: detectIntents,
    detectEmergency: detectEmergency,
    extractWeeks: extractWeeks,
    extractTrimester: extractTrimester,
    parseBareWeeks: parseBareWeeks
  };
})(typeof window !== "undefined" ? window : this);
