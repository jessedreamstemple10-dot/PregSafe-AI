# PregSafe AI — MASTER PROMPT: use Huawei Cloud resources (Team Blazers)

> Refined 25 Dec 2026. Execute this prompt: make PregSafe genuinely run on
> Huawei Cloud services (at least one, per competition rules), using the
> official resources/guidelines, and upgrade the filled entry form to reflect
> the real deployment — without claiming access or deployments we don't have.

## Access reality (checked 25 Dec 2026)
- The Huawei Talent Learning Space link
  (`talent.shixizhi.huawei.com/h5/weportal/#/resourceLearning/…`) loads blank
  without the owner's logged-in session. The agent **cannot** sign in as the
  owner, download authenticated course assets, or provision cloud resources.
  The owner's screenshots of the course/rules are the accessible source, plus
  public Huawei Cloud docs/product pages (ECS, RDS, DCS links in the screenshots).
- Competition schedule (from screenshots): registration Sep–Dec 2026,
  preliminary review Dec 2026–Feb 2027, **resource distribution Jan–Mar 2027**,
  regional competition Mar 2027. Huawei Cloud resources are provided to teams
  in regional/global rounds — **not** preliminary/national. Therefore:
  preliminary submission = form + links (current $0 demo); Huawei deployment
  activates when the voucher/account lands in the distribution window.

## Official resources verified live (25 Dec 2026)
From the competition's Learning and Deployment Resources (screenshots provided
by the owner; each URL fetched and confirmed HTTP 200 the same day):
- ECS: https://www.huaweicloud.com/intl/en-us/product/ecs.html
- RDS: https://www.huaweicloud.com/intl/en-us/product/mysql.html
- DCS (Redis): https://www.huaweicloud.com/intl/en-us/product/dcs.html
- All products: https://www.huaweicloud.com/intl/en-us/product/
- Console: https://console-intl.huaweicloud.com/?locale=en-us
These links live in `deploy/huawei/README.md` and the form's Demonstration
section. The Talent Learning Space itself needs the owner's login (see
Access reality) — its slide content was supplied by the owner as screenshots.

## Hard rules (from the attached guidelines)
1. **At least one Huawei Cloud service** must be used for development or
   deployment (examples: ECS, RDS, Redis/DCS). We use three: ECS/CCE compute,
   RDS for PostgreSQL, DCS Redis — plus OBS/CDN for static assets.
2. **Visual demo page required** (already live: home + prototype). Deployment on
   Huawei Cloud is staged to the resource-distribution window (above).
3. **Open-source if shortlisted** (regional/global): public GitHub/Gitee with
   source, dependency env, deployment guide, user guide, license, demo links.
   The repo already satisfies most of this; add LICENSE + deployment pack.
4. **Reproducibility is verified** ("results will be reproduced"): README +
   one-command local runs + tests must let a stranger rerun everything.
5. Preliminary review criteria: **Innovation 60%** (AI scenario innovation,
   differentiation), **Application Value 40%** (real need solved, scalability/
   replicability, technically complete & ready). Form text must foreground
   scenario innovation (deterministic safety core + grounded LLM, abstention,
   voice/photo, Nigerian-language, verified learning loop) and scalability
   (Huawei-mapped architecture), with quantifiable metrics.

## Execution steps
1. **Deployment pack** (`deploy/huawei/` + `backend/Dockerfile`):
   containerised FastAPI backend; CCE Kubernetes manifests; Terraform skeleton
   (ECS/VPC, RDS PostgreSQL, DCS Redis, OBS) with account-specific IDs as
   variables; step-by-step README for voucher/account activation.
2. **Real persistence upgrade:** backend gains optional SQLite persistence for
   reminders (`PREGSAFE_SQLITE_PATH`) so ECS restarts don't lose data; RDS
   migration path documented (same schema, SQLAlchemy swap). Default behaviour
   (in-memory) unchanged; existing tests keep passing.
3. **Form upgrade:** strengthen §1 with an explicit differentiation paragraph
   (vs generic drug pages/chatbots), §2 with the resource-distribution timeline
   and service-by-service mapping (ECS/CCE, RDS, DCS, OBS+CDN, APIG, CodeArts,
   AOM), Technologies Used naming ECS/RDS/DCS/Redis, achievements adding the
   Huawei deployment pack. Word limits: §1 ≤500, §2 ≤1,000. Regenerate both
   DOCX (template-filled + recreated) and ZIP.
4. **Verify:** backend tests, SQLite persistence round-trip, DOCX/PDF read-back
   (Blazers, ECS/RDS/DCS mentions, no `XXXX`), zip listing.

## Owner actions when resources land (Jan–Mar 2027)
Follow `deploy/huawei/README.md`: create/claim Huawei Cloud account + voucher,
set region (Johannesburg recommended for Nigeria latency), apply Terraform or
console-create ECS+RDS+DCS, set env vars on the backend service, point
`prototype/config.js backendUrl` at the Huawei endpoint, verify
`/health` + `/whatsapp/status`, screenshot for Template-2 materials.

## Execution record
Deployment pack + persistence + form upgrade implemented 25 Dec 2026;
live Huawei provisioning awaits the owner's account/voucher (see above).
