# M7 local staging delivery report

13 December 2026 · Product Intelligence & Commercial Validation Engine

**Local M7 staging and recovery preparation is delivered. VPS deployment is NOT approved or completed.** The owner explicitly chose local staging first. Staging is a separate fictional-data stack at https://localhost:3443; its certificate is issued by a local test CA. The existing main app at http://localhost:3000 retains its M6 containers, account and database. No Hostinger or n8n service was accessed or changed.

## Deliverables

Isolated Compose with independent networks/volumes/credentials; loopback-only HTTPS proxy; Secure-cookie authentication; database readiness and container healthchecks; enforced CPU/RAM/process/temp/log limits; nonroot/read-only/capability-restricted application services; encrypted backup/new-database restore tools; source-expiry-aware archive deletion; local usage/service/backup/disk alerts; candidate schedules; Hostinger worksheet; operations/rollback runbook; updated story vault, traceability and release gate.

No application-domain schema, scoring rule or M5 financial formula changed. Head remains 0005_payment_validation with36 domain tables. Only the public database-readiness endpoint, administrator operations helpers and staging release labels/configuration were added. All paid calls, outbound n8n and payment callback/API access are disabled in the final staging configuration. Fixture callbacks were enabled only for the isolated browser tests.

## Executed evidence

| Check | Result |
|---|---|
| Backend |446 passed,0 failed, including7 M7 operations/security tests; one upstream test-client deprecation warning |
| Browser over HTTPS |7 passed: four M1–M3 journeys, M5 analytics, M6 signed fictional payments and M7 Secure-cookie/CSRF/logout/disabled-integration checks |
| TLS and headers |Certificate chain/hostname verified with explicit local CA; TLS1.3; HSTS/anti-framing/nosniff headers; no system trust-store change |
| Bounded load probe |120 public-page/health/readiness requests, concurrency8,0 errors; p95 about2.21 seconds in the local capped environment; no production throughput/SLO claim |
| Runtime isolation |4 services verified for separate networks, capped resources and loopback-only proxy; API/frontend/proxy nonroot/read-only/no capabilities/no-new-privileges |
| Backup |Authenticated encrypted custom pg_dump under the same exported snapshot as metadata; no plaintext dump on disk; expiry capped by source policy |
| Restore |New offline database; all36 table hashes/counts and earliest expiries matched; original sessions omitted; schema/grants verified; restore+hash phase about4.85 seconds |
| Independent restored-data audit |27 passed: three fictional score snapshots and original guards, M5 revenue/contribution, M6 capture/refund totals and immutable database protections |
| Rollback |Existing M6 API image exercised only in staging; returned to M7 with all table hashes unchanged; explicit health waits used |
| Frontend |TypeScript and Docker production build passed; desktop/390px screenshots inspected and no body overflow |
| Monitoring |Service/database health and usage report passed; low local disk headroom was correctly flagged, including nonzero alert status |

Restore fixture totals were independently checked: M5 net revenue48000 paise/contribution23000; M6 capture10000/refund2500/net cash7500. All are fictional tests, not evidence of commercial success. Old sessions were not restored and no database cutover took place. The offline drill database and encrypted QA archive are removed after verification; private local recovery key/configuration are excluded from the source package. Staging remains available with its fictional QA data and normal expiry maintenance; no scheduled backup/monitor job is installed.

## Open findings and release dependencies

Local monitoring observed only about2.1 GiB free on the workspace drive, below the proposed10 GiB headroom. No existing Docker images/volumes/data were pruned. This is an unresolved local capacity finding, not a Hostinger measurement. Resource caps sum to1408 MiB/2 CPUs for steady services plus migration and host backup overhead. The short probe and idle sample cannot establish VPS suitability, peak coexistence with n8n or an agreed performance SLA.

Actual Hostinger identity/plan, domain/DNS, authorized read-only access, existing n8n health and backups, proxy/80/443 ownership, resource trends and firewall remain NOT ASSESSED. Candidate production proxy and systemd files are review artifacts only. They must not be blindly applied to a shared host. RPO24h/RTO4h remain proposed; schedules, alert routing, off-host copies, recovery-key custody and cold-host recovery are not operationally accepted. Local drill timing does not prove an end-to-end recovery SLA.

Archives expire at the earlier of seven days or one hour before earliest included source expiry. Restore rejects expired/tampered/wrong-key files and overwrites; cleanup of external/offline copies and failed cleanup alerts remains an operator responsibility. Recovery is intentionally bounded to64 MiB compressed dumps/128 MiB encrypted archives. Larger databases need another reviewed approach. Candidate scheduled services require a restricted administrator-equivalent Docker operator and accepted retention/alert behavior; none was installed here.

Prior real M4/M5 acceptance and Razorpay/provider sandbox testing remain open. Fictional staging does not accept those dependencies or authorize real campaigns, payments or API costs. Dependency/image advisory scanning and OS patch acceptance must also be performed against the actual pinned production artifact; the local control checks are not a comprehensive vulnerability certification. No critical financial/security control check failed in final local verification, but **VPS release remains NO-GO pending assessment, capacity resolution and explicit owner approval of the concrete deployment plan**, as required by PRD M7.

## Stop point

Local staging preparation complete within the owner's selected scope; full M7 controlled deployment remains pending. Existing main owner records are preserved. No service purchase, external credential access, paid API call, live payment, n8n workflow modification, DNS/firewall/proxy change, Hostinger deployment or M8 calibration occurred. Work stops at this M7 local-staging gate.
