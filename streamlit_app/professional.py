"""PregSafe AI — Professional dashboard (Streamlit, professionals only).

Run locally:  pip install -r requirements.txt && streamlit run professional.py
Deploy:       Streamlit Community Cloud -> second app, main file
              streamlit_app/professional.py (same repo/requirements).

Access control: each professional has their OWN username/password pair in
Streamlit secrets as a [pro_passwords] table (username = "their-password").
A single shared PRO_PASSWORD secret is still accepted as a fallback. Until
any secret is set the app shows a loud DEMO-OPEN warning and must not hold
real expert data. True self-service sign-up would need a database backend;
the secrets table is the $0 Community Cloud pattern (owner adds a line per
professional — see docs/USER_STEPS.md §E).

Role split (v12): patients/public use the static prototype
(https://jessedreamstemple10-dot.github.io/PregSafe-AI/prototype/). This app is
for healthcare professionals: model gate/metrics, tuning leaderboard, verified
expert-opinion review queue, anonymised feedback counts, NAFDAC brand coverage,
and the retrain checklist. It never serves drug-safety answers to patients.

Safety: educational demo only, historical FDA letters (PLLR since 2015).
"""

import csv
import hmac
import io
import json
import os
import sys
import tempfile

import streamlit as st

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "training"))
sys.path.insert(0, HERE)

st.set_page_config(page_title="PregSafe — Professionals", page_icon="🩺", layout="wide")

# ---------------------------------------------------------------- access gate --
# Self-service professional accounts (v14): register / sign in / change own
# password against the Cloudflare Worker auth API (D1 users table, PBKDF2
# hashes). The Streamlit [pro_passwords] secrets table remains as owner
# bootstrap fallback. Professionals choose and change their OWN passwords;
# the owner no longer edits secrets per person. Licence verification flag
# (verified) is set by the owner in D1 after council-register checks.
import re as _re
import urllib.error as _urlerr
import urllib.request as _urlreq

try:
    _AUTH_API_URL = str(st.secrets.get("AUTH_API_URL", "") or "")
except Exception:
    _AUTH_API_URL = ""
if not _AUTH_API_URL:
    _AUTH_API_URL = "https://pregsafe-chat.jessedream-pregsafe.workers.dev"


def _load_credentials():
    creds = {}
    try:
        table = st.secrets.get("pro_passwords", None)
        if table:
            for k, v in dict(table).items():
                if str(v or ""):
                    creds[str(k).strip()] = str(v)
    except Exception:
        pass
    if not creds:
        try:
            single = str(st.secrets.get("PRO_PASSWORD", "") or "")
        except Exception:
            single = ""
        if single:
            creds["professional"] = single
    return creds


_credentials = _load_credentials()


def _backend_post(path, payload, token=None):
    headers = {
        "Content-Type": "application/json",
        # Cloudflare blocks bare Python-urllib user agents (error 1010);
        # a normal browser UA is required for server-side calls to the Worker.
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = _urlreq.Request(_AUTH_API_URL + path, data=json.dumps(payload).encode("utf-8"),
                          headers=headers, method="POST")
    try:
        with _urlreq.urlopen(req, timeout=15) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8") or "{}")
    except _urlerr.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode("utf-8") or "{}")
        except Exception:
            return e.code, {"error": "request_failed", "message": f"Request failed (HTTP {e.code})."}
    except Exception as e:
        return 0, {"error": "unreachable", "message": f"Account service unreachable: {e}"}


if _credentials or _AUTH_API_URL:
    if not st.session_state.get("pro_authed"):
        st.title("PregSafe AI — Professionals")
        st.caption("Sign in with your own professional account — or create one below and choose your own password. "
                   "Patients: please use the static prototype website instead.")
        _tab_login, _tab_register = st.tabs(["Sign in", "Create professional account"])
        with _tab_login:
            _user = st.text_input("Your username", key="login_user",
                                  help="Lowercase letters, numbers, _ or - (3-32 characters), as chosen at registration.")
            _pw = st.text_input("Your password", type="password", key="login_pw",
                                help="Your own password. Case-sensitive; use the eye icon to check.")
            if st.button("Unlock dashboard", type="primary", key="login_btn"):
                _u = (_user or "").strip().lower()
                _p = _pw or ""
                _done = False
                _err = "Incorrect username or password. Check spelling and capitals, then try again."
                if _AUTH_API_URL:
                    _status, _resp = _backend_post("/auth/login", {"username": _u, "password": _p})
                    if _status == 200 and _resp.get("token"):
                        _info = _resp.get("user", {}) or {}
                        st.session_state["pro_authed"] = True
                        st.session_state["pro_user"] = _info.get("username", _u)
                        st.session_state["pro_source"] = "account"
                        st.session_state["pro_token"] = _resp.get("token", "")
                        st.session_state["pro_verified"] = bool(_info.get("verified"))
                        _done = True
                    elif _status == 0:
                        _err = "Account service is unreachable right now — the owner login (secrets) is tried next."
                    else:
                        _err = str(_resp.get("message") or _err)
                if not _done:
                    _expected = _credentials.get(_u)
                    if _expected is not None and hmac.compare_digest(_p, _expected):
                        st.session_state["pro_authed"] = True
                        st.session_state["pro_user"] = _u
                        st.session_state["pro_source"] = "owner"
                        st.session_state["pro_token"] = ""
                        st.session_state["pro_verified"] = True
                        _done = True
                if _done:
                    st.rerun()
                else:
                    st.error(_err)
            st.caption("No account yet? Open the **Create professional account** tab — you choose your username and password yourself. "
                       "Forgot your password? Ask the dashboard owner to reset it (change-password is in your account menu after sign-in).")
        with _tab_register:
            _r_name = st.text_input("Full name", key="reg_name", help="As it appears on your professional licence, e.g. Adaeze Okafor.")
            _r_user = st.text_input("Choose a username", key="reg_user", help="3-32 characters: lowercase letters, numbers, _ or - . This is what you'll type to sign in.")
            _r_role = st.selectbox("Your profession", ["Pharmacist", "Physician / Doctor", "Nurse-Midwife", "Nurse", "Other healthcare professional"], key="reg_role")
            _r_lic = st.text_input("Licence number (optional now, required for verified status)", key="reg_lic",
                                   help="Your council licence/registration number. The owner verifies it against the register before marking your account verified.")
            _r_pw = st.text_input("Choose your password (at least 8 characters)", type="password", key="reg_pw")
            _r_pw2 = st.text_input("Type the same password again", type="password", key="reg_pw2")
            if st.button("Create my account", type="primary", key="reg_btn"):
                _ru = (_r_user or "").strip().lower()
                if not _re.match(r"^[a-z0-9_-]{3,32}$", _ru):
                    st.error("Username must be 3-32 characters: lowercase letters, numbers, _ or - .")
                elif len(_r_pw or "") < 8:
                    st.error("Password must be at least 8 characters.")
                elif _r_pw != _r_pw2:
                    st.error("The two passwords do not match — type the same one twice.")
                else:
                    _status, _resp = _backend_post("/auth/register", {
                        "username": _ru, "password": _r_pw, "display_name": (_r_name or "").strip(),
                        "role": _r_role, "licence_no": (_r_lic or "").strip(),
                    })
                    if _status in (200, 201):
                        st.success(f"Account **{_ru}** created. Go to the Sign in tab and log in with your username and password. "
                                   "Your licence will be marked verified after the owner checks the register.")
                    elif _status == 409:
                        st.error("That username is already taken — choose another (try adding your surname or numbers).")
                    elif _status == 0:
                        st.error("Account service is unreachable right now — please try again in a minute.")
                    else:
                        st.error(str(_resp.get("message") or "Could not create the account — please try again."))
        st.stop()

    _signed_in_as = st.session_state.get("pro_user", "professional")
    _source = st.session_state.get("pro_source", "owner")
    _top1, _top2 = st.columns([5, 1])
    _verified_note = " · licence verified" if st.session_state.get("pro_verified") else " · licence verification pending"
    _top1.success(f"Signed in as **{_signed_in_as}** ({'your own account' if _source == 'account' else 'owner login'}{_verified_note if _source == 'account' else ''}).")
    if _top2.button("Log out", key="pro_logout"):
        for _k in ("pro_authed", "pro_user", "pro_source", "pro_token", "pro_verified"):
            st.session_state.pop(_k, None)
        st.rerun()
    if _source == "account":
        with st.expander("My account — change my password"):
            _cur = st.text_input("Current password", type="password", key="chg_cur")
            _new = st.text_input("New password (at least 8 characters)", type="password", key="chg_new")
            _new2 = st.text_input("Type the new password again", type="password", key="chg_new2")
            if st.button("Change my password", key="chg_btn"):
                if len(_new or "") < 8:
                    st.error("New password must be at least 8 characters.")
                elif _new != _new2:
                    st.error("The two new passwords do not match.")
                else:
                    _status, _resp = _backend_post(
                        "/auth/change-password",
                        {"current_password": _cur or "", "new_password": _new},
                        token=st.session_state.get("pro_token", ""),
                    )
                    if _status == 200:
                        if _resp.get("token"):
                            st.session_state["pro_token"] = _resp["token"]
                        st.success("Password changed. Use the new password next time you sign in.")
                    elif _status == 401:
                        st.error("Your current password is incorrect — or your session expired; sign in again and retry.")
                    elif _status == 0:
                        st.error("Account service is unreachable right now — try again in a minute.")
                    else:
                        st.error(str(_resp.get("message") or "Could not change the password — please try again."))
else:
    st.warning("DEMO MODE — no professional login configured, so this dashboard is open to anyone with the link. "
               "Do not upload real licence-bearing expert data until accounts are configured (see docs/USER_STEPS.md §E).")

st.title("PregSafe AI — Professional dashboard")
st.caption("Model quality, verified training data, anonymised feedback, and NAFDAC brand coverage. "
           "Educational demo only — not medical advice. Historical FDA categories (PLLR).")
st.info("Patients and the public use the static prototype: https://jessedreamstemple10-dot.github.io/PregSafe-AI/prototype/ "
        "This dashboard exists to improve the model safely between releases.")


def find_file(*rel_parts):
    for base in (ROOT, os.getcwd()):
        p = os.path.join(base, *rel_parts)
        if os.path.exists(p):
            return p
    return None


def load_json(*rel_parts):
    p = find_file(*rel_parts)
    if not p:
        return None
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def read_csv_rows(path):
    with open(path, newline="", encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh))


tab_overview, tab_tune, tab_expert, tab_feedback, tab_nafdac, tab_retrain = st.tabs([
    "Model & gate", "Hyperparameter tuning", "Expert review queue",
    "Feedback & unknown drugs", "NAFDAC brands", "Retrain checklist",
])

# ------------------------------------------------------------------- overview --
with tab_overview:
    metrics = load_json("streamlit_app", "assets", "model_metrics.json")
    st.header("Served fallback model — grouped holdout")
    if not metrics:
        st.error("model_metrics.json not found. Run training/train_nb.py or training/continuous_train.py first.")
    else:
        gate = bool(metrics.get("gate_pass_on_holdout"))
        if gate:
            st.success("Acceptance gate PASS (macro-F1 ≥ 0.92 and D/X-recall ≥ 0.90 on grouped holdout).")
        else:
            st.warning("Acceptance gate FAIL — abstention stays ON. This model is a fallback for unknown drugs only; "
                       "lookup + rules always win. Do not present it as clinically ready.")
        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("Accuracy", metrics.get("accuracy"))
        c2.metric("Macro-F1", metrics.get("macro_f1"))
        c3.metric("D-recall", metrics.get("per_class", {}).get("D", {}).get("recall"))
        c4.metric("X-recall", metrics.get("per_class", {}).get("X", {}).get("recall"))
        c5.metric("Dangerous-as-safe", metrics.get("dangerous_as_safe_rate"))
        per_class = metrics.get("per_class", {})
        if per_class:
            st.dataframe(
                [{"class": k, **v} for k, v in per_class.items()],
                use_container_width=True, hide_index=True,
            )
            try:
                st.subheader("Recall by historical category (grouped holdout)")
                st.bar_chart(
                    [{"class": k, "recall": float(v.get("recall", 0) or 0)} for k, v in per_class.items()],
                    x="class", y="recall",
                )
                st.caption("D and X recall are the safety-critical bars: missing a D/X drug is the worst error. "
                           "The gate needs both ≥ 0.90 (with macro-F1 ≥ 0.92) before abstention can be reconsidered.")
            except Exception:
                pass
        st.caption(f"Split: {metrics.get('split', '—')} · n_test={metrics.get('n_test')} · "
                   f"features: {metrics.get('features', '—')}")
        report = metrics.get("training_report")
        if report:
            st.subheader("Last verified retrain")
            st.json(report)
        hp = metrics.get("hyperparams")
        if hp:
            st.subheader("Hyperparameters in use")
            st.json(hp)
    best = load_json("training", "output", "best_params.json")
    if best:
        st.header("Tuned hyperparameters (latest tune_nb.py run)")
        st.json(best.get("params", {}))
        st.caption(f"Calibration ECE (top class): {best.get('calibration', {}).get('ece_top_class')} · "
                   f"abstention feasible under 5% dangerous-as-safe cap: {best.get('abstention_feasible_under_cap')}")
        sweep = best.get("abstention_sweep") or []
        if sweep:
            st.dataframe(sweep, use_container_width=True, hide_index=True)
            try:
                st.bar_chart(
                    [{"threshold": str(r.get("threshold")), "coverage": float(r.get("coverage", 0) or 0)} for r in sweep],
                    x="threshold", y="coverage",
                )
                st.caption("Abstention sweep: coverage falls as the confidence threshold rises. "
                           "The chosen threshold maximises coverage under the 5% dangerous-as-safe cap (see best_params.json).")
            except Exception:
                pass
    else:
        st.info("No tuning output yet. Run: `py training/tune_nb.py --csv <Kaggle CSV>` (see Retrain checklist tab).")

# ---------------------------------------------------------------------- tuning --
with tab_tune:
    st.header("Hyperparameter leaderboard")
    st.caption("Grouped-by-generic holdout. Ranking: dangerous-as-safe ≤ 5% first, then mean D/X recall, "
               "macro-F1, accuracy. Full method: docs/TRAINING_GUIDE.md.")
    lb_path = find_file("training", "output", "leaderboard.csv")
    if lb_path:
        rows = read_csv_rows(lb_path)
        st.dataframe(rows, use_container_width=True, hide_index=True)
        st.caption(f"{len(rows)} configurations evaluated. Best params feed training/continuous_train.py automatically.")
    else:
        st.info("No leaderboard yet — run tune_nb.py (Retrain checklist tab).")

# --------------------------------------------------------------- expert queue --
with tab_expert:
    st.header("Certified healthcare-professional opinions — review queue")
    st.markdown(
        "Only rows with **verified=true**, a real **licence number**, reviewer name and role are accepted. "
        "Conflicting categories for the same generic are **quarantined** for a second reviewer. "
        "Template: `data/expert_opinions.example.csv`. Real file: `data/expert_opinions.csv` (git-ignored fields may include licence numbers — handle as sensitive professional data)."
    )
    uploaded = st.file_uploader("Upload expert_opinions.csv to validate", type=["csv"], key="expert_upload")
    source_path = None
    tmp_path = None
    if uploaded is not None:
        tmp = tempfile.NamedTemporaryFile("wb", suffix=".csv", delete=False)
        tmp.write(uploaded.getvalue())
        tmp.close()
        tmp_path = tmp.name
        source_path = tmp_path
    else:
        source_path = find_file("data", "expert_opinions.csv") or find_file("data", "expert_opinions.example.csv")
    if source_path and os.path.exists(source_path):
        st.caption(f"Validating: {os.path.basename(source_path)}")
        try:
            import continuous_train as ct

            accepted, rejected, quarantined = ct.load_verified_expert_rows(source_path)
        except Exception as exc:  # keep dashboard alive on import/path issues
            st.error(f"Validation unavailable ({exc}). Run locally: py training/continuous_train.py --csv <Kaggle CSV>")
            accepted, rejected, quarantined = [], [], []
        c1, c2, c3 = st.columns(3)
        c1.metric("Accepted (trainable)", len(accepted))
        c2.metric("Rejected", len(rejected))
        c3.metric("Quarantined (conflict)", len(quarantined))
        if accepted:
            st.dataframe([{k: r.get(k, "") for k in ("generic_clean", "y", "reviewer_name", "reviewer_role", "licence_no", "verified")}
                          for r in accepted], use_container_width=True, hide_index=True)
            fields = ["generic_name", "pregnancy_category", "drug_classes", "rx_otc", "reviewer_name",
                      "reviewer_role", "licence_no", "verified", "source_label", "notes"]
            buf = io.StringIO()
            w = csv.DictWriter(buf, fieldnames=fields)
            w.writeheader()
            for r in accepted:
                w.writerow({f: r.get(f, "") for f in fields})
            st.download_button("Download accepted rows as training CSV",
                               data=buf.getvalue().encode("utf-8"),
                               file_name="expert_opinions_approved.csv", mime="text/csv")
            st.caption("Save the approved file privately as data/expert_opinions.csv (git-ignored — it contains licence numbers; "
                       "commit only the retrain outputs), then run the continuous retrain (checklist tab). "
                       "The example file is rejected on purpose until a certified reviewer replaces it.")
        if rejected:
            st.subheader("Rejected (fix and re-upload)")
            st.dataframe([{"generic": r["row"].get("generic_name", ""), "reason": r["reason"]} for r in rejected],
                         use_container_width=True, hide_index=True)
        if quarantined:
            st.subheader("Quarantined — needs a second certified reviewer")
            st.dataframe([{"generic": r["row"].get("generic_clean", ""), "suggested": r["row"].get("y", ""), "reason": r["reason"]}
                          for r in quarantined], use_container_width=True, hide_index=True)
    else:
        st.info("No expert CSV found. Copy data/expert_opinions.example.csv to data/expert_opinions.csv and have a certified pharmacist/physician complete it.")

# ------------------------------------------------------------------ feedback --
with tab_feedback:
    st.header("Anonymised assistant feedback & unknown-drug queue")
    st.markdown(
        "Counts only — the patient frontend stores **verdict + intent + matched generic + decision type**, never raw chat text. "
        "Use repeated `not_helpful` / `NO_MATCH` drugs as the pharmacist's curation queue: the most-asked unknown drugs are the next lookup entries."
    )
    fb_file = st.file_uploader("Upload feedback events JSON (exported from a browser's localStorage key pregsafe_feedback, or backend export)",
                               type=["json"], key="feedback_upload")
    events = []
    if fb_file is not None:
        try:
            events = json.loads(fb_file.getvalue().decode("utf-8"))
            if isinstance(events, dict):
                events = events.get("events", [])
        except Exception as exc:
            st.error(f"Could not parse JSON: {exc}")
    backend_url = st.text_input("Or backend feedback summary URL (optional, e.g. https://…/feedback/summary)",
                                help="If your FastAPI backend is deployed, paste its /feedback/summary URL.")
    if backend_url and not events:
        try:
            import urllib.request

            with urllib.request.urlopen(backend_url, timeout=8) as resp:  # noqa: S310 - owner-supplied pro URL
                st.json(json.loads(resp.read().decode("utf-8")))
        except Exception as exc:
            st.error(f"Could not fetch backend summary: {exc}")
    if events:
        from collections import Counter

        c1, c2 = st.columns(2)
        c1.metric("Events", len(events))
        c2.metric("Not helpful", sum(1 for e in events if e.get("verdict") == "not_helpful"))
        st.subheader("By decision type")
        _by_decision = [{"decision": k, "count": v} for k, v in Counter(e.get("decision", "") for e in events).most_common()]
        st.dataframe(_by_decision, use_container_width=True, hide_index=True)
        try:
            st.bar_chart(_by_decision, x="decision", y="count")
            st.caption("NO_MATCH / CLARIFY spikes = medicines or phrasings to add to clarifier handling or the pharmacist curation queue.")
        except Exception:
            pass
        st.subheader("Top matched / requested drugs in not-helpful answers")
        nh = Counter(e.get("drug", "") for e in events if e.get("verdict") == "not_helpful" and e.get("drug"))
        st.dataframe([{"drug": k, "count": v} for k, v in nh.most_common(15)] or [{"drug": "(none recorded)", "count": 0}],
                     use_container_width=True, hide_index=True)
        st.caption("Next actions: add the top generic to the lookup only after pharmacist curation; fix clarifying questions/prompts for repeated INFO misses.")
    elif not backend_url:
        st.info("Upload a feedback JSON export, or enter a deployed backend /feedback/summary URL above. "
                "Sampling: open the patient site, use the assistant, click Helpful/Not helpful, then copy localStorage['pregsafe_feedback'] from DevTools.")

# --------------------------------------------------------------------- nafdac --
with tab_nafdac:
    st.header("NAFDAC Green Book — Nigerian brand coverage")
    st.markdown(
        "Source database: [greenbook.nafdac.gov.ng](https://greenbook.nafdac.gov.ng) (NAFDAC registered-drug database). "
        "Green Book rows provide **brand ↔ generic** mapping only — no pregnancy categories. "
        "Workflow: search/export in the Green Book → `py tools/import_nafdac.py --input <export.csv>` → pharmacist verifies → commit."
    )
    brands_path = find_file("data", "nigerian_brands.csv")
    drugs_path = find_file("data", "drugs.json")
    if brands_path:
        rows = read_csv_rows(brands_path)
        from collections import Counter

        by_status = Counter(r.get("status", "") for r in rows)
        c1, c2, c3 = st.columns(3)
        c1.metric("Brand rows", len(rows))
        c2.metric("Aliases active in DB generics", sum(1 for r in rows if r.get("status") != "gap_not_in_db"))
        c3.metric("Coverage gaps", by_status.get("gap_not_in_db", 0))
        _total_brands = len(rows)
        _gaps = by_status.get("gap_not_in_db", 0)
        if _total_brands:
            st.progress((_total_brands - _gaps) / _total_brands,
                        text=f"Brand-to-generic coverage: {_total_brands - _gaps}/{_total_brands} rows map to curated generics ({_gaps} gaps await pharmacist curation)")
        st.dataframe([{"status": k, "rows": v} for k, v in by_status.most_common()],
                     use_container_width=True, hide_index=True)
        gaps = [r for r in rows if r.get("status") == "gap_not_in_db"]
        if gaps:
            st.subheader("Coverage gaps — common Nigerian generics with NO curated safety entry yet")
            st.caption("These brands deliberately do not answer in the checker until a pharmacist curates a safety entry (current label/guidance) with a recorded source.")
            st.dataframe(gaps, use_container_width=True, hide_index=True)
        if drugs_path:
            drugs = load_json("data", "drugs.json") or []
            covered = {str(r.get("generic", "")).lower() for r in rows if r.get("status") != "gap_not_in_db"}
            st.subheader("Prototype DB generics without any Nigerian brand alias yet")
            missing = [d.get("generic", "") for d in drugs if str(d.get("generic", "")).lower() not in covered]
            st.write(", ".join(sorted(missing)) if missing else "None — every listed generic has at least one alias row.")
            st.caption(f"Prototype DB size: {len(drugs)} generics. See docs/NAFDAC_GREEN_BOOK.md.")
        # ------------------------------------------------------------ BNF --
        st.subheader("BNF curation (British National Formulary)")
        st.markdown(
            "BNF via NICE is **UK-eligible-only and third-party licensed** — never scrape it. "
            "A certified pharmacist curates short own-words factual fields from a licensed copy "
            "(print BNF, Medicines Complete, or eligible UK access) into `data/bnf_curation.csv` "
            "(template: `data/bnf_curation.example.csv`; guide: `docs/BNF_GUIDE.md`). "
            "Validated rows enrich training (`--bnf-csv`), append a BNF note in the checker, "
            "and generate expert-label *candidates* for manual confirmation."
        )
        bnf_path = find_file("data", "bnf_curation.csv")
        if bnf_path:
            try:
                import continuous_train as _ct

                _map, _rej, _quar = _ct.load_bnf_curation(bnf_path)
                _c1, _c2, _c3 = st.columns(3)
                _c1.metric("BNF-verified generics", len(_map))
                _c2.metric("BNF rejected rows", len(_rej))
                _c3.metric("BNF quarantined generics", len(_quar))
                if _map:
                    st.dataframe(
                        [{"generic": g, "bnf_drug_class": b["bnf_drug_class"], **b["flags"],
                          "curated_by": b["curated_by"], "curated_date": b["curated_date"]}
                         for g, b in sorted(_map.items())],
                        use_container_width=True, hide_index=True)
            except Exception as exc:
                st.error(f"BNF validation unavailable ({exc}). Run locally: py tools/import_bnf.py --input data/bnf_curation.csv")
        else:
            st.info("No data/bnf_curation.csv yet — copy the example template and have a certified pharmacist complete it from a licensed BNF copy. "
                    "Per-generic search links are pre-generated in data/bnf_links.csv.")
    else:
        st.error("data/nigerian_brands.csv not found.")

# -------------------------------------------------------------------- retrain --
with tab_retrain:
    st.header("Continuous retrain checklist (all $0, local Python)")
    st.markdown(
        """
**Monthly, or whenever ≥20 new verified expert rows / top unknown drugs accumulate:**

1. **Curate inputs**
   - Download/refresh the Kaggle CSV (one-off, see `docs/USER_STEPS.md` §F).
   - Ensure `data/expert_opinions.csv` contains only certified-HCP rows (validate in the Expert tab above).
   - Optionally export fresh NAFDAC rows: `py tools/import_nafdac.py --input <greenbook_export.csv>`
2. **Tune** (grouped holdout, safety-first ranking):
   `py training/tune_nb.py --csv <path\\drugs_side_effects_drugs_com.csv> --expert-csv data/expert_opinions.csv --bnf-csv data/bnf_curation.csv`
   (omit `--bnf-csv` until a pharmacist has curated BNF rows; compare with/without to measure lift)
3. **Retrain + export** (uses `training/output/best_params.json` if present):
   `py training/continuous_train.py --csv <path\\drugs_side_effects_drugs_com.csv> --bnf-csv data/bnf_curation.csv`
   → writes Streamlit assets, `prototype/nb-model.js`, metrics, and `training/CHANGELOG.md`.
4. **Read the gate verdict in the output.** If D/X-recall or macro-F1 got worse, do not ship the new model files — keep the previous ones (git revert the export files) and investigate data quality first.
5. **Run tests:** `py training/test_continuous.py`
6. **Commit & push.** GitHub Pages (patient site) and Streamlit Cloud (this dashboard) redeploy automatically.
7. **Review feedback counts** (Feedback tab / backend `/feedback/summary`): add the most-asked UNKNOWN generics to the pharmacist curation queue — that is how lookup coverage, hence real-world accuracy, grows.

**Ways models can be trained** — full detail in `docs/TRAINING_GUIDE.md`:
NB refit with verified expert rows · hyperparameter tuning · calibration/abstention
thresholds · Colab sklearn pipeline (bigger models) · fuzzy brand matching eval ·
LLM prompt/tool-grounding improvement from feedback (no LLM fine-tuning needed).
        """
    )
    st.caption("Costs: GitHub Pages $0 · Streamlit Cloud $0 (sleeps) · Cloudflare Worker chat $0 within free limits · Gemini free tier within quota (see USER_STEPS). "
               "At any quota limit the patient assistant falls back to the on-device rule assistant — never to an ungrounded LLM.")
