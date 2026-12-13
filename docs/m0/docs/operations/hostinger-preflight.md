# Hostinger VPS infrastructure assessment

Prepared checklist only. No SSH connection, hPanel inspection, resource probe or remote command has been executed. Every result is NOT ASSESSED. Source requirements P0135, P0158–60, P0167–68 and P0206–07. Owner/admin records redacted findings, UTC timestamp, assessor and evidence reference for each item.

| Check | Evidence to collect later | Acceptance or action |
|---|---|---|
| Account/plan | VPS vs another hosting type, vCPU/RAM/disk/transfer limits, renewal/backup inclusion, region | Confirm actual allocated plan; public product descriptions do not establish this account's entitlement |
| Access | Approved SSH identity, sudo/root rights, Docker/Compose availability | No password/key pasted into chat or docs; no installation during read-only assessment |
| Resource baseline | Current/peak CPU/load, RAM/swap, disk/inodes, n8n container usage over representative business cycle | Proposed minimum spare 2GB RAM and10GB disk, then later load test; instantaneous free output insufficient |
| n8n inventory | Container names/image tags/status/health/port mapping, current workflow behavior baseline | Identify existing stack and owner; no stop/restart/update/export of credentials |
| Proxy/TLS | Current reverse proxy owner, port80/443 allocation, cert expiry, desired separate subdomain/DNS access | Later change plan must preserve n8n routes; no edits to current proxy during M0 |
| Networks | Docker project/network/subnet usage, listener inventory, firewall policy readout | New PIVE project/role/network, no public5432, no overlapping address plan |
| Storage | Docker data path, evidence volume allowance, DB/WAL/log growth and backup footprint | Capacity includes retained originals plus backups; no docker prune |
| Backups | Existing n8n backup schedule/last success/retention/restore evidence/encryption and key custody | Do not create or restore backup during M0; backup before future approved deployment |
| Reliability | OS/support status, clock sync, maintenance window, restart policy and monitoring | Plan updates separately; time sync needed for signatures; no package upgrades |
| Recovery | Proposed PIVE RPO24h/RTO4h, rollback owner, approved restore staging | Proposed targets Q-21; staging restore required before GO, never over live n8n |
| Security | SSH controls, allowlist, least privilege, firewall and secret isolation | Record gaps without exposing sensitive configs; critical issues block M7 |
| Cost | Existing allowance, renewal, any snapshot/traffic/domain or extra host fees | ₹0 extra hosting conditional only; no purchase/upgrade assumed |

## Read-only command worksheet

Commands are intended for a later approved Linux SSH session. Copy only the appropriate commands for the actual OS. Lack of permission or tool absence is a finding, not permission to install or change anything. Avoid dumping full `docker inspect`, environment, Compose configuration, `.env`, workflow exports or proxy files: they may contain credentials. No commands below initiate a workload or mutate a service. Shell execution itself may be logged by host policy.

```sh
date -u
uname -a
cat /etc/os-release
id
uptime
nproc
free -m
df -hT
df -i
docker version --format '{{.Server.Version}}'
docker compose version
docker ps --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}'
docker stats --no-stream --format 'table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.NetIO}}\t{{.BlockIO}}'
docker system df
docker network ls
ss -lnt
timedatectl status
```

After discovering an actual container name, substitute it locally into this narrow inspection; never run the literal placeholder:

```sh
docker inspect --format '{{.Name}} {{.State.Status}} {{if .State.Health}}{{.State.Health.Status}}{{else}}no-healthcheck{{end}} {{.RestartCount}}' ACTUAL_N8N_CONTAINER
```

Admin-only read commands, if already authorized: `sudo -n ufw status verbose` (if ufw is the actual firewall) and `sudo -n ss -lntp`. Do not escalate merely to complete this worksheet. Host firewall alternatives and provider firewall should be reviewed in their existing administrative surface. TLS certificate expiry and external route health may be checked later against a known authorized hostname; no hostname or open-port scan is assumed here.

## Go or no-go for future hosting

M0 status: UNKNOWN. M1 can be implemented locally once its policy blockers are resolved; VPS access is not an M1 prerequisite. M7 requires measured capacity, current n8n health and backup, accepted isolation/network/proxy plan, staging load/security/restore/E2E evidence and explicit owner deployment approval. If any fails, keep PIVE local or seek a separately approved host; never resize or migrate n8n implicitly.

Public reference consulted 12 December 2026: [Hostinger Support](https://www.hostinger.com/support/) is an entry point for current plan-specific help. No public webpage was used to infer this user's actual plan, capacity or backup access.
