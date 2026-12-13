# M7 Hostinger assessment and deployment gate

Owner chose **Complete local staging first**. No VPS/domain/access details were provided; no SSH/hPanel/remote inspection occurred. Every host-specific result below is NOT ASSESSED, not inferred from local Docker Desktop.

| Required finding | Current status | Evidence required before release |
|---|---|---|
| VPS identity, plan/region/renewal and cost | Not provided | Owner identifies authorized host and current entitlements; no purchase/upgrade assumed |
| Read-only access / operator rights | Not provided | Approved SSH/admin method; never paste keys/passwords into chat |
| Representative capacity | Not assessed | OS/support/clock, CPU/load, RAM/swap, disk/inodes/IO and n8n peak cycle; reserve local measured limits plus backup/build/OS headroom |
| Existing n8n health | Not assessed | Container/image/status/restart baseline and owner-approved workflow/synthetic health evidence before and after proposed change; no workflow edits |
| Existing n8n backup/restore | Not assessed | Latest successful encrypted backup, key custody and verified recovery; do not restore over n8n |
| Proxy/DNS/TLS/ports | Not assessed | Existing80/443 owner, domain/DNS rights/cert/challenge routing; scoped route plan preserving n8n |
| PIVE isolation | Local staging verified only | Separate production project/volumes/roles/networks/subnets, no public DB/API, no Docker socket; actual firewall/proxy review |
| Build/image release | Local images recorded | Reproducible reviewed artifact, pinned IDs/digests, source checksum and prior rollback image; build away from busy VPS |
| Backup location/schedules | Local encrypted drill only | Accepted RPO/RTO, off-host encrypted destination, separate recovery key custody, successful schedule/expiry cleanup/restore evidence |
| Monitoring/alert ownership | Local structured reports only | Working service/budget/disk/backup/TLS/n8n health observation, approved alert route and on-call owner |
| Operating data/provider acceptance | Still pending | Real M4/M5 validation and actual Razorpay sandbox/provider tests; no fixture is real evidence |
| Deployment authorization | Not requested/granted | Owner reviews concrete host-specific route/resources/rollback and approves exact deployment scope |

Use [original read-only worksheet](../m0/docs/operations/hostinger-preflight.md) or infra/ops/host-preflight.sh only on an explicitly authorized host. Commands are read-only and deliberately avoid env files, full Docker inspection, workflow exports, installs, firewall edits, prune or restarts. Save redacted results with UTC time. Do not treat a single free-memory reading as capacity acceptance.

**VPS decision: NO-GO / pending inputs and explicit review.** Staging approval does not waive this gate. No n8n health-preservation claim can be made without a baseline and actual assessment. Local staging never attached to n8n networks or modified its services.
