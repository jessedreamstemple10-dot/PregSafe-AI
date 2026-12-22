# PregSafe — YOUR steps, explained click-by-click (v13)

**How to use this guide:** do the sections in order (0 → A → B → C …). Each section
tells you: **① Why** (one sentence) · **② Cost/time** · **③ Exact clicks or commands**
(copy-paste ready) · **④ You know it worked when…** · **⑤ If it fails…**

**The big picture in 20 seconds:** Mothers use the static website (Section 0 proves it
works with zero accounts). You optionally add a free AI “brain” (A–C), a free
professionals-only dashboard (E), then professionals improve the built-in drug model
with verified knowledge (F–I). If any free quota runs out, the website keeps working
with its on-device assistant — nothing breaks and nothing bills you.

| Piece | Cost at demo scale |
|---|---|
| Patient website (GitHub Pages) | $0 |
| Gemini AI (free tier, your project limits) | $0 |
| Cloudflare Worker (100,000 requests/day free) | $0 |
| Streamlit apps incl. secrets like `PRO_PASSWORD` | $0 on Community Cloud |
| Kaggle dataset / Colab / NAFDAC Green Book / BUMPS | $0 |
| BNF | $0 with a licensed copy you already hold; subscription only if your institution wants Medicines Complete |

---

## 0. See it working right now — no accounts, no installs (2 minutes)
**① Why:** proves the patient website + assistant work before you touch any account.
**③ Do this:**
1. Open File Explorer → go to `C:\Users\HomePC\Documents\github\pregsafe-AI\prototype`.
2. Double-click **`index.html`**. It opens in Chrome/Edge. (No internet/server needed.)
3. Click the green **“Ask PregSafe AI”** pill, bottom-right. Type: `Can I take Ibuprofen at 24 weeks?`
4. Then type: `and at 30 weeks?` — notice it remembers Ibuprofen.
5. Then type: `Panadol?` — notice it asks your weeks; reply `24 weeks`.
**④ You know it worked when:** you see the category, the “avoid from 20 weeks” style
warning, and the weeks clarifying question. The line above the chat box says
“Mode: on-device assistant”.
**⑤ If it fails:** if the page looks unstyled (plain text), your browser blocked local
files — instead open a terminal in the repo folder (`C:\Users\HomePC\Documents\github\pregsafe-AI`),
run `py -m http.server 8000`, then open http://localhost:8000/prototype/index.html.

## A. Get your free Gemini API key (5 minutes, $0)
**① Why:** the optional cloud AI needs a key so strangers cannot use your quota.
**③ Do this:**
1. Open **https://aistudio.google.com/apikey** and sign in with a Google account.
2. Click **Create API key** (accept the default new project). A long key appears — click copy.
3. Open **https://aistudio.google.com/rate-limit** (your free limits per model; write
   down one model that shows “Free” — commonly a Flash model — you will type its exact
   name in step B).
4. Paste the key somewhere private (password manager / notebook). **Never** paste it
   into GitHub, this repo, screenshots, or `prototype/config.js`. It goes only into
   Cloudflare in step B. (Free-tier note: Google may use free-tier prompts to improve
   its products; PregSafe sends no names/phones — only the question + checked result.)
**④ Done when:** you have the copied key + one free model name written down.
**⑤ Problems:** “key not showing” → you may need to create/select a project first
(AIstudio “Create API key” flow does this for you; retry once signed in).

## B. Put the key in a free Cloudflare Worker (15 minutes, $0)
**① Why:** the website (public code) must never contain the key; this tiny free
server holds it and calls Gemini for the assistant.
**③ Do this:**
1. Install **Node.js LTS** from https://nodejs.org (needed only to run the deploy tool).
2. Make a free account: **https://dash.cloudflare.com/sign-up**.
3. Open a terminal (press `Win+R`, type `powershell`, Enter). Type each line, Enter after each:
   ```
   cd C:\Users\HomePC\Documents\github\pregsafe-AI\worker
   npx wrangler login
   ```
   A browser opens — sign in to Cloudflare and click **Allow**.
   ```
   npx wrangler secret put GEMINI_API_KEY
   ```
   When asked, paste (right-click) your Gemini key from A, press Enter. It is hidden as you type — that is normal.
4. Open the file `worker\wrangler.toml` (double-click may open it in Notepad — fine).
   Change the line `GEMINI_MODEL = "gemini-2.5-flash"` to the free model name from A3, exactly as shown there. Save (Ctrl+S).
5. Deploy:
   ```
   npx wrangler deploy
   ```
   Wait for success. The terminal prints a line like
   `https://pregsafe-chat.<letters>.workers.dev` — **copy that exact address.**
6. Test: paste it into your browser with `/health` at the end, e.g.
   `https://pregsafe-chat.abc123.workers.dev/health` → you should see `{"ok":true,...}`.
7. Lock the door a little: in `wrangler.toml` change `ALLOWED_ORIGIN = "*"` to
   `ALLOWED_ORIGIN = "https://jessedreamstemple10-dot.github.io"`, save, run
   `npx wrangler deploy` once more.
**④ Done when:** the `/health` test shows `ok:true`.
**⑤ Problems:** “npx not recognized” → Node didn't install / terminal opened before install; reinstall Node LTS and open a *new* terminal.
“GEMINI_API_KEY” errors later in chat → you skipped step 3's secret; repeat it (deploy again not needed after a secret-only change).

## C. Connect the website to your Worker (3 minutes, $0)
**① Why:** tells the public website’s assistant where the cloud AI lives.
**③ Do this:**
1. Open `prototype\config.js` in Notepad/VS Code. You will see lines like
   `llmEndpoint: "",` — replace the empty quotes with your Worker address + `/chat`, e.g.:
   `llmEndpoint: "https://pregsafe-chat.abc123.workers.dev/chat",`
   (Leave `feedbackEndpoint: ""` unless you enabled the optional KV store in `worker/README.md`.)
2. Save. Commit + push with GitHub Desktop (or `git add -A && git commit -m "Connect chat worker" && git push`).
   GitHub Pages redeploys in about a minute.
3. On your phone, open https://jessedreamstemple10-dot.github.io/PregSafe-AI/prototype/index.html,
   open the assistant, and look at the small status line above the chat box.
**④ Done when:** it says “Mode: cloud AI phrasing ON”. Ask “Can I take Ibuprofen at 24 weeks?”
— facts must still come from the checked database, just phrased more naturally.
**⑤ Problems:** still says on-device after 3 minutes → Pages hasn't redeployed (wait/reload),
or the URL in `config.js` has a typo (compare character-by-character with step B6, including `/chat`).

## D. Know your $0 ceilings (no action — just awareness)
Cloudflare free = 100,000 Worker requests/day. Gemini free = the per-model limits you
saw in A3. If either runs out, the assistant **automatically** falls back to the
on-device assistant (Section 0 behaviour). Nothing bills you; quotas reset daily.
For a big classroom demo, either present in on-device mode deliberately
(set `llmEndpoint: ""` before the event) or accept the fallback mid-demo.

## E. Professionals-only Streamlit dashboard — and the `PRO_PASSWORD` question (15 minutes, $0)
**First, your question answered:** **No, you do not pay for Streamlit Pro.**
`PRO_PASSWORD` is just a secret *name we chose in our code* (like naming a variable).
Streamlit Community Cloud gives every free app a Secrets box in its settings:
during deploy it's the **“Advanced settings”** dialog; afterwards it's the app's
**⋮ menu → Settings → Secrets**. Docs: https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management
**① Why:** professionals (pharmacists/doctors) review model quality, verified opinions,
feedback counts and NAFDAC/BNF coverage here — mothers never need this app.
**③ Do this:**
1. (Optional local test first) In the repo folder run:
   ```
   pip install -r streamlit_app/requirements.txt
   streamlit run streamlit_app/professional.py
   ```
   Open the http://localhost:8501 it prints. You should see the yellow “DEMO MODE”
   warning (that means: no password set yet — expected locally).
2. Publish it: open **https://share.streamlit.app** → sign in with GitHub → **New app**.
   Fill the form exactly: repository = your PregSafe-AI repo, branch = `main`,
   **Main file path = `streamlit_app/professional.py`** (note: a *second* app beside
   the existing one whose main file is `streamlit_app/app.py`).
3. Before deploying, click **Advanced settings** → in the **Secrets** box paste
   exactly this line (with your own strong password instead of the brackets):
   ```
   PRO_PASSWORD = "[choose-a-strong-password]"
   ```
   Then deploy. (Already deployed? Open the app → ⋮ menu → Settings → Secrets → paste the same line → Save → Reboot.)
4. Open your new app URL, type the password when asked. Copy that URL and paste it
   into `streamlit_app/config.py` (`PROFESSIONAL_URL = "..."`), commit, push.
**④ Done when:** the dashboard opens only after the password, and the Model tab shows
Accuracy 0.8005 / Macro-F1 0.7545 with the gate FAIL warning (that is the honest
current model state — see Training guide).
**⑤ Problems:** “still demo-open” → secrets line needs the exact TOML form above and a
reboot; check spelling `PRO_PASSWORD`. Wrong password field → you mistyped; reset it in Settings → Secrets.
**Local alternative (also $0):** create `.streamlit/secrets.toml` containing the same
line, run locally — this file is git-ignored; never commit it.

### Professional passwords — self-service accounts (v14, replaces per-person secrets editing)
Professionals no longer need you to edit secrets for them. The dashboard gate now has
**Sign in** and **Create professional account** tabs backed by the Cloudflare Worker +
D1 database (`pregsafe-auth`, PBKDF2-hashed passwords, signed session tokens):
each professional **registers with their own username/password, signs in, and changes
their own password anytime** (“My account — change my password” after login; Log out
button added). The `[pro_passwords]` / `PRO_PASSWORD` secrets table remains only as
**owner bootstrap fallback** — keep one owner line there so you can always get in:
```
[pro_passwords]
jesse = "OwnerChosenPassword1!"
```
Owner tasks that remain: (1) tell each professional the dashboard URL + “use Create
professional account”; (2) verify licence numbers against council registers, then mark
`verified=1` for that username in D1 (Cloudflare dashboard → Workers & Pages →
pregsafe-auth → Console: `UPDATE users SET verified=1 WHERE username='adaeze';`);
(3) forgot-password resets: set a temporary password for them in D1 only with their
agreement, or have them contact you — accounts are active immediately but show
“licence verification pending” until you mark verified. Security note: free-tier
Workers CPU limits PBKDF2 to 1,000 iterations (see `worker/chat.js`); raise on a paid
plan. Test account created during verification: `testuser_v13` (delete in D1 Console
with `DELETE FROM users WHERE username='testuser_v13';`).

## F. Download the Kaggle training CSV (one-off, 5 minutes, $0)
**① Why:** the fallback model learns drug-name patterns from these 2,931 rows
(2,266 usable after cleaning — the rest have blank/“N” pregnancy categories).
**③ Do this:**
1. Sign in at **https://www.kaggle.com/datasets/jithinanievarghese/drugs-side-effects-and-medical-condition**
   and click **Download** (accept competition/data terms if asked). You get a zip.
2. Unzip it somewhere memorable, e.g. `C:\Users\HomePC\Downloads\`, and confirm you can
   see `drugs_side_effects_drugs_com.csv` inside. In later commands, `<Kaggle path>`
   means that file's full path. **Do not commit this CSV to GitHub.**
**④ Done when:** the CSV file exists on your PC. (No Kaggle account? Use Section H's
Colab route instead — same file needed there.)

## G. BNF curation by a certified pharmacist (the accuracy upgrade you asked about)
**① Why:** the British National Formulary’s pregnancy sections give class,
placenta-crossing, teratogen and trimester facts the Kaggle letters lack.
**Legal note first:** BNF on the NICE website is **UK-eligible-users only** and is
third-party licensed content (commercial/university use needs a licence via
licensing@rpharms.com / Medicines Complete). **Never scrape it or bypass that page.**
Lawful Nigerian routes: a purchased **print BNF** most pharmacists hold, a hospital/
university **Medicines Complete** subscription, or eligible UK access. Free
complements: BUMPS leaflets (https://www.medicinesinpregnancy.org), EMA SmPCs, openFDA.
Full rules: `docs/BNF_GUIDE.md`.
**③ Do this (pharmacist task, ~5 min per drug):**
1. Copy `data/bnf_curation.example.csv` → name the copy `bnf_curation.csv` (same folder).
2. For one drug at a time (start with metronidazole, diclofenac, Fansidar/SP,
   co-trimoxazole, metformin, amlodipine, nifedipine — the NAFDAC gaps):
   open your licensed BNF at that drug, read the pregnancy section, then fill one row:
   **Student workflow (final-year pharmacy students):** use the ready worksheet
   `data/bnf_worksheet.csv` (56 generics pre-listed, gaps first) — *you draft* each
   row in your own words with `verified=false` and your name as drafter; your
   supervising registered pharmacist checks every row against the BNF, then flips
   `verified=true` and adds their licence number/date. Drafts stay unverified
   (the importer rejects them) until that sign-off — that separation is intentional.
   `generic_name` · `bnf_drug_class` (short) · the four yes/no/unknown flags ·
   `pregnancy_note_own_words` (**one sentence written by you — never copy BNF sentences**) ·
   `interaction_flags` · `source_edition_page` (e.g. “BNF 85 p.412”) ·
   `curated_by`, `reviewer_role`, real `licence_no`, `verified=true`, `curated_date`.
   Per-generic BNF search links are pre-made for you in `data/bnf_links.csv`.
3. Import + validate (repo folder):
   ```
   py tools/import_bnf.py --input data/bnf_curation.csv --base-csv <Kaggle path> --out-enriched enriched.csv
   ```
   It prints accepted/rejected rows and writes `data/bnf_enrichment.json`,
   `prototype/bnf-notes.js`, and `data/bnf_expert_candidates.csv` (suggestions only).
   Commit `data/bnf_enrichment.json` + `prototype/bnf-notes.js` if rows were accepted.
   Your real `bnf_curation.csv` stays private (git-ignored: licence numbers).
**④ Done when:** the tool prints “verified generics=N” with N>0 and no rejections
you didn't expect — and approved notes appear in the checker result for those drugs.
**⑤ Problems:** everything rejected → check `verified=true`, a real licence number
containing a digit, and a date, exactly as in the example row.

## H. Expert opinions + retrain the model (monthly, or after ≥20 new verified rows)
**① Why:** certified professionals’ labels + BNF features are the *only* things
allowed to improve the model — patient chat never trains it directly.
**③ Do this:**
1. Copy `data/expert_opinions.example.csv` → `data/expert_opinions.csv`. A certified
   pharmacist/physician fills each row (generic, category A/B/C/D/X from current
   label/guidance, name, role, **real licence number**, `verified=true`, source+date).
   Validate instantly in the professional dashboard (Expert tab → upload).
2. Tune (finds the safest hyperparameters on a leakage-proof split):
   ```
   py training/tune_nb.py --csv <Kaggle path> --expert-csv data/expert_opinions.csv --bnf-csv data/bnf_curation.csv
   ```
   (Drop `--bnf-csv` until Section G rows exist; drop `--expert-csv` until step 1 exists.
   To measure BNF’s lift, run once with and once without `--bnf-csv` and compare.)
3. Retrain + export:
   ```
   py training/continuous_train.py --csv <Kaggle path> --bnf-csv data/bnf_curation.csv
   py training/test_continuous.py
   ```
4. **Read the printed gate line.** It reports macro-F1, D-recall, X-recall and
   dangerous-as-safe on unseen drugs. Improvement or parity → commit the model files
   (`streamlit_app/assets/…`, `prototype/nb-model.js`, `training/CHANGELOG.md`) and push.
   Worse D/X-recall → **do not push**; use GitHub Desktop/CLI to discard those model
   files (History → Restore previous version) and investigate the new labels first.
**④ Done when:** tests print OK and the gate verdict is understood/recorded in the changelog.
**⑤ Problems:** “CSV not found” → fix the `<Kaggle path>` (Section F). Gate keeps
failing → expected at current data size (see `docs/TRAINING_GUIDE.md`); abstention
stays on and the site stays honest — add curated lookup rows (Section G/I) first.

## I. NAFDAC Green Book brands (pharmacist task, on your schedule, $0)
**③ Do this:**
1. Open **https://greenbook.nafdac.gov.ng** and search the generics in `data/drugs.json`
   (plus the 7 gaps). For each brand Nigerians actually buy, note: brand name, generic,
   holder/manufacturer, registration number. (If export isn't offered, type rows into a
   CSV with those four column headings — that is fine.)
2. From the repo folder: `py tools/import_nafdac.py --input <your_export.csv>`
3. A pharmacist checks the new rows in `data/nigerian_brands.csv`, changes their
   `status` from `seed_unverified` to `pharmacist_verified`, then commit
   `data/nigerian_brands.csv` + `prototype/brands.js`. Check coverage anytime in the
   professional dashboard → NAFDAC tab. Green Book gives **brands only** — it never
   creates pregnancy-safety answers (see `docs/NAFDAC_GREEN_BOOK.md`).

## J. Golden-question test before sharing publicly (10 minutes)
On the live patient site (cloud on or off), confirm each behaves: (1) Ibuprofen @24w →
≥20w warning; (2) “…with lisinopril?” → interaction section; (3) `Panadol?` → asks weeks,
`24 weeks` → re-checks; (4) `and at 30 weeks?` → 3rd-trimester timing; (5) `why?` → reason;
(6) isotretinoin → X, never softened; (7) Coartem → Unknown/pharmacist; (8) “I am bleeding”
→ urgent-care message; (9) “good alternative to ibuprofen?” → refuses substitute;
(10) herbs + find-pharmacist in one message → both sections. Click Helpful/Not helpful twice
and confirm the professional dashboard Feedback tab counts them.

## K. Troubleshooting quick table
| Symptom | Cause → fix |
|---|---|
| Assistant always on-device | `llmEndpoint` empty/typo, Worker test failed, or Pages not redeployed → redo B6 test, C2–C3 |
| Cloud chat errors silently | Gemini quota/model name wrong → A3 limits; Worker secret missing → B3 again |
| Professional dashboard “demo-open” | No `PRO_PASSWORD` secret pasted, or app not rebooted → E3 |
| `py` command not found | Install Python from https://www.python.org/downloads/ ticking “Add to PATH”, open a new terminal |
| Retrain rejects every expert row | `verified` not literally `true`, licence placeholder/no digit, missing date → compare `data/expert_opinions.example.csv` |
| Gate FAIL after retrain | Normal at current data size — keep old model files, add curated rows (G/I), retrain next cycle |

## L. Cost recap (so there are no surprises)
Patient site $0 · Worker free tier $0 (100k/day) · Gemini free tier $0 (daily limits,
Section D) · Streamlit Community Cloud + secrets $0 · Kaggle/Colab/NAFDAC/BUMPS $0 ·
BNF $0 with an already-licensed copy (institutional Medicines Complete licensing is
paid *only if* your organisation chooses it — not required for this project’s demo).
Real WhatsApp/SMS sending (Twilio) remains the only paid upgrade and stays off by default.
