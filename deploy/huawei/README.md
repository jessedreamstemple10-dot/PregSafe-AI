# PregSafe AI on Huawei Cloud — activation guide (Team Blazers)

> Status at writing (25 Dec 2026): demo runs on free tiers (GitHub Pages +
> Cloudflare + Render). **No Huawei account/resource has been provisioned yet**
> — this pack is the ready-to-apply deployment for when competition resources
> are distributed (**Jan–Mar 2027**, regional round). The agent has no access
> to the owner's logged-in Huawei Talent/Cloud accounts; steps below are yours.

## What you get (maps 1:1 from the current demo)
| Demo today | Huawei Cloud target |
|---|---|
| GitHub Pages (home/prototype) | OBS static website + CDN (optional mirror; Pages URL stays the demo link) |
| Cloudflare Worker chat + D1 accounts | CCE/ECS FastAPI service behind APIG; RDS PostgreSQL (users/reminders), DCS Redis (sessions/cache/rate-limit) |
| Render backend (in-memory) | Same FastAPI container on ECS/CCE; set `PREGSAFE_SQLITE_PATH=/data/pregsafe.db` for restart-proof reminders today, RDS via SQLAlchemy swap next |
| Streamlit Cloud dashboards | ECS/CCE container (same Docker image) or keep Streamlit for preliminary |
| Gemini via Worker | Unchanged (external API, called server-side) |

## Activation steps (when your voucher/account arrives)
1. **Account:** register/verify at huaweicloud.com (international site), claim
   the competition voucher in the Talent portal, note the available region
   (Johannesburg `af-south-1` recommended for Nigerian latency — verify in console).
2. **Terraform path (fastest reproducible):** install Terraform ≥1.5, set
   `HW_ACCESS_KEY`/`HW_SECRET_KEY` env (console → My Credentials → Access Keys;
   never commit them), copy AZ/flavor/image IDs from the console into
   `terraform.tfvars` (git-ignored), then `terraform init && terraform apply`
   in this folder. Clusters/buckets from `main.tf` come up empty.
3. **Or console path:** create VPC/subnet + security group (22 from your IP,
   80/443 public), ECS instance (2 vCPU Ubuntu), RDS PostgreSQL (single-node is
   fine for pilot), one DCS Redis instance (single-node), OBS bucket (private).
4. **Backend:** SSH to ECS → install Docker → build/push the image:
   `docker build -t pregsafe-backend backend/` then push to SWR
   (Software Repository for Container) if using CCE, or just run locally:
   `docker run -d -p 80:8000 -e WHATSAPP_PROVIDER=twilio … pregsafe-backend`
   with env from step 5. For CCE: `kubectl apply -f k8s.yaml` after creating
   the `pregsafe` namespace + `pregsafe-env` secret (see comments in the file).
5. **Environment variables** (ECS/CCE secret or Render-style dashboard):
   `WHATSAPP_PROVIDER`, Meta or Twilio credentials (as in `backend/render.yaml`),
   `PREGSAFE_SQLITE_PATH=/data/pregsafe.db`. RDS endpoint/credentials go here
   once the SQLAlchemy migration lands (schema: users/reminders mirror the
   current D1 `users` + JSON reminder records).
6. **Verify:** `curl https://<ecs-public-ip-or-apig-domain>/health` and
   `/whatsapp/status` → `configured:true` after credentials are set.
7. **Point the prototype at Huawei:** set `backendUrl` in `prototype/config.js`
   to the Huawei endpoint, commit + push (Pages redeploys). Keep the Render URL
   as fallback note in git history.
8. **Template-2 evidence (regional):** screenshot the ECS/RDS/DCS console
   resources + the live `/health` response into the presentation; README
   reproduction steps = this folder + repo root README.

## Official Huawei resources (competition Learning & Deployment Resources — verified live 25 Dec 2026)
- Elastic Cloud Server (ECS): https://www.huaweicloud.com/intl/en-us/product/ecs.html
- Relational Database Service (RDS): https://www.huaweicloud.com/intl/en-us/product/mysql.html
- Distributed Cache Service (DCS) for Redis: https://www.huaweicloud.com/intl/en-us/product/dcs.html
- More Huawei Cloud products: https://www.huaweicloud.com/intl/en-us/product/
- Console (international): https://console-intl.huaweicloud.com/?locale=en-us
- Competition Learning Space (login required — your account): https://talent.shixizhi.huawei.com/h5/weportal/
  (course screenshots in the project record summarise: at least one Huawei Cloud
  service required; resources distributed Jan–Mar 2027 for regional/global rounds;
  open-source on GitHub/Gitee if shortlisted; results will be reproduced.)

## Costs
Covered by the competition voucher during distribution; afterwards the pilot
footprint (1 small ECS/CCE node, 1 small RDS, 1 small DCS, OBS negligible)
stays in the low tens of USD/month at most — set balance alerts (BSS) on day one.

## Security checklist before any public traffic
- Restrict SSH (port 22) to your IP in the security group.
- Secrets only in env/secret stores — never in git (`.gitignore` covers
  `.env`, `.streamlit/secrets.toml`, `*.tfvars` secrets — double-check).
- Enable RDS backups (already in `main.tf`: daily, 7-day retention).
- Put APIG/WAF in front before exposing WhatsApp webhooks publicly; verify
  Meta webhook signature with `META_APP_SECRET`.
