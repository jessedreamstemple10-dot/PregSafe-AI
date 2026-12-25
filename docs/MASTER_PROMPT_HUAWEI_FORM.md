# PregSafe AI — MASTER PROMPT: Huawei Innovation Competition entry form (Team Blazers)

> Refined 22 Dec 2026. Execute this prompt to produce a submission-ready,
> filled entry form for **Team Blazers** presenting **PregSafe AI** under
> *Topic 1: Creating Innovative AI Applications Powered by Huawei Cloud*,
> delivered as a `.zip` (DOCX + PDF + README).

## Team & entry facts (use exactly; invent nothing)
- Team name: **Blazers** · Product/entry name: **PregSafe AI**
- Team Leader: **Jesse Ekpo** (final-year pharmacy student; leader)
- Members (students, max 3): **Jesse · Olatunji Victoria · Pirisola Divine-Favour**
- Instructor (1 person): **Owasanoye Adebowale** (provided 25 Dec 2026)
- University name: **Federal University, Oye-Ekiti** (provided 25 Dec 2026)
- Team Leader Tel: **+2349064316720** (provided 25 Dec 2026)
- Team Leader Email: `jessedreams10@gmail.com` (from owner's Google account
  display; owner to double-check before submitting)
- **All picture/photo spaces left blank** (team photo cell, demonstration media):
  no images embedded anywhere in the form; web links are text, which is allowed.

## Form requirements (from the template, page 93)
1. *Entry Introduction §1* — background & value, scenarios, real-world issues. **Max 500 words.**
2. *Entry Introduction §2* — how Huawei Cloud products are used across requirement
   analysis, code generation, project building, troubleshooting, deployment;
   efficient practices turning ideas into applications. **Max 1,000 words.**
3. *Technical Solution Introduction* — (1) overall solution + architecture
   description, (2) key technical modules with code snippets, (3) final
   achievements with measurable metrics (accuracy, expected cost reduction).
4. *Entry Demonstration* — links/evidence allowed; photos/videos may be uploaded
   separately (leave those spaces blank per owner instruction; list web links).

## Honesty constraints (non-negotiable)
- Current demo stack is GitHub Pages + Cloudflare Workers/D1 + Render + Streamlit
  + Gemini. The Huawei Cloud architecture is the **production target** mapped 1:1
  from demo components (OBS+CDN ← static hosting, CCE/ECS+APIG ← Worker/backend,
  RDS PostgreSQL ← D1, DCS Redis ← KV/cache, CodeArts CI/CD, AOM observability).
  Present it as target/migration architecture, never as already-deployed.
- Metrics must be the real grouped-holdout numbers (accuracy 0.8005, macro-F1
  0.7545, D-recall 0.8261, X-recall 0.6364, dangerous-as-safe 7.4% pre-layer,
  gate FAIL → abstention on). No inflated claims, no invented users/impact.
- Statistics reused from the product (572/100,000 maternal deaths; 50–85%
  self-medication; 32% Ibadan harmful-drug identification; WHO 8 contacts)
  keep their existing attributions. Safety: educational prototype, not medical advice.

## Deliverables & acceptance checks
- `tools/build_huawei_form.py` generates from one shared content source:
  `submission/PregSafe-AI_Blazers_Huawei-Entry-Form.docx` (same table layout as
  template: Team Information with instructor/students sub-table, Entry
  Information, Technical Solution, Entry Demonstration across 2 pages),
  the same as `.pdf`, plus `README.txt` (fields still to complete), zipped as
  `submission/PregSafe-AI_Blazers_Huawei-Entry-Form.zip`.
- Word counts printed by the script and within limits (§1 ≤500, §2 ≤1,000).
- Read-back verification: DOCX tables contain Blazers/Jesse/Victoria/Pirisola;
  zip listing shows all 3 files; PDF has ≥2 pages; no image parts in DOCX.

## Execution record
Generated 22 Dec 2026; team details completed 25 Dec 2026 (university,
instructor, leader phone). Owner must still add before submitting: team
photo, demonstration media if desired, and double-check the leader email.
