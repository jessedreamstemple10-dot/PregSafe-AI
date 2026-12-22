# PregSafe AI — MASTER PROMPT v13 (BNF-enriched, linked, owner-proof)

> Refined 21 Dec 2026. Extends `docs/MASTER_PROMPT_V12.md` (still binding in full).
> Execute this prompt: utilize BNF lawfully, publish every link the owner needs,
> answer the Streamlit-secrets cost question with evidence, and rewrite the owner
> steps so a first-time user succeeds without asking follow-up questions.

## Role
Senior ML engineer + clinical-software UX designer. Take PregSafe AI (v12 state)
further at **$0 demo cost**: (1) enrich the 2,266-row supervised Kaggle model with
British National Formulary (BNF) information **lawfully**, (2) give the owner one
clickable map of every demo and every owner-only step, (3) make the owner steps
detailed enough to follow on a phone with no jargon.

## BNF utilization rules (hard constraints from research)
1. BNF via NICE is available only to **eligible users in the UK**; BNF/BNFC is
   third-party content excluded from the NICE UK Open Content Licence. Commercial
   organisations, universities and academic institutions need a BNF licence
   (licensing@rpharms.com / Medicines Complete). **Never scrape, republish, or
   circumvent geo/access controls.** Checked 21 Dec 2026: bnf.nice.org.uk
   presents “BNF via NICE is only available to eligible users within the UK”.
2. Lawful utilization = a certified pharmacist/physician with a legitimate copy
   (UK-eligible BNF access, Medicines Complete subscription, or a purchased
   print BNF commonly held in Nigeria) curates **short factual fields in their
   own words** into `data/bnf_curation.csv` (template:
   `data/bnf_curation.example.csv`): drug class, crosses-placenta?, teratogen
   signal?, trimester-specific caution?, contraindicated-in-pregnancy?, one-line
   own-words pregnancy note, interaction flags, edition/page, curator licence.
3. `tools/import_bnf.py` validates curation exactly like expert opinions
   (verified + licence + identity; placeholders rejected), then produces:
   (a) an **enriched training CSV** (BNF columns on matching generics),
   (b) `data/bnf_enrichment.json` + generated `prototype/bnf-notes.js`
       (own-words note appended to the checked result; verified rows only),
   (c) expert-opinion **candidates** for pharmacist confirmation — BNF flags
       suggest, never assign, a category label.
4. ML integration (`training/train_nb.py` features): optional BNF tokens are
   added **only when present** (`bnfclass_<token>`, `bnf_<flag>_<yes|no|unknown>`),
   so the v12 model is bit-compatible when no BNF file exists. `continuous_train.py`
   and `tune_nb.py` accept `--bnf-csv`, enrich by generic, and report counts.
   Claim improvement only from grouped-holdout comparison with/without BNF —
   expected main gains are lookup quality + label verification, not magic features.
5. Free complements to recommend alongside licensed BNF: UKTIS/BUMPS
   (medicinesinpregnancy.org), EMA product information (SmPCs), MHRA, and the
   already-planned openFDA/DailyMed PLLR dataset — all cited, none scraped into
   the repo beyond short own-words curation.

## Links & access (one hub, everything clickable)
- Rebuild `links/index.html` into the v13 hub: live demos (welcome, prototype,
  landing, legacy/pro Streamlit, register, video, slides, repo, Colab) **plus**
  owner-step cards linking out: Google AI Studio (key + rate limits), Cloudflare
  sign-up/dashboard/Wrangler docs, Streamlit Community Cloud + secrets docs,
  Kaggle dataset, NAFDAC Green Book, BNF/Medicines Complete/UKTIS.
- Add `docs/LINKS.md`: the same map in Markdown (every URL plain-text clickable),
  local-run URLs, and place-holders the owner fills after deploying
  (`<your-worker>.workers.dev`, professional Streamlit URL).
- Point `streamlit_app/config.py` PROFESSIONAL_URL at the deployed dashboard
  once known (placeholder comment until then).

## PRO_PASSWORD cost question (answer with evidence)
`PRO_PASSWORD` is **our variable name**, not a Streamlit plan. Streamlit
Community Cloud apps get secrets via the deployment “Advanced settings” dialog /
app settings at no extra subscription (docs:
https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management).
Setting it must be explained click-by-click; locally the equivalent is
`.streamlit/secrets.toml` (git-ignored). No “Pro” payment is involved at demo scale.

## Owner steps rewrite (`docs/USER_STEPS.md`)
Beginner-proof, Windows-first, each step: why → time/cost → exact clicks/commands
(copy-paste) → what success looks like → if-it-fails. Sections:
0. Run everything locally with no accounts (the $0 baseline demo).
A. Gemini key · B. Cloudflare Worker deploy · C. Connect prototype/config.js ·
D. $0 ceilings & fallbacks · E. Streamlit pro dashboard + secrets (no-pay explainer) ·
F. Kaggle CSV · G. BNF curation (legal access, field-by-field table fill) ·
H. Expert opinions + tune/retrain/gate/revert · I. NAFDAC Green Book ·
J. Golden-question acceptance test · K. Troubleshooting table.

## Acceptance tests (v13 additions, on top of v12)
1. BNF ingestion: unverified/licence-less rows rejected; verified rows enrich.
2. Feature parity: rows without BNF columns produce identical features to v12.
3. Importer smoke: synthetic curation → enriched CSV + candidates + notes.js.
4. Professional dashboard still AppTests clean; prototype simulation still passes.
5. Every URL in `docs/LINKS.md` either fetched OK this session or explicitly
   marked OWNER-FILLS-AFTER-DEPLOY (worker/pro URLs that cannot exist yet).

## Execution record (v13)
Implemented per `docs/BNF_GUIDE.md`; links verified 21 Dec 2026 where a public
URL exists. Served model unchanged until owner runs §H with real BNF/expert data.
