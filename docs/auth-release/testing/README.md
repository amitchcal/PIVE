# Application browser test pack

All inputs in this pack are fictional. Final browser tests ran against the isolated `pive-m8-qa` Docker project at `http://localhost:43100`; they did not modify the owner's local app, deployed database, or existing n8n workflows. The current-source M7 HTTPS test used a disposable proxy at `https://localhost:43143`. Former ports3100/3443 were reserved by Windows after restart; the original M7 staging was unchanged. No live provider calls or payment creation were authorized. See [final execution report](execution-report.md).

`test-cases.csv` is the human-readable case inventory with input data and expected results. `fixture-data.json` describes shared fictional data. Executable journeys are in `frontend/tests/`. Each journey contains multiple assertions; the case inventory is not a count of independently executed Playwright tests. The final execution report distinguishes automated passes, blocked provider acceptance and any failures.

An isolated SMTP sink captures verification/reset messages without sending email to real people. Verification and recovery tests read its loopback HTTP inbox; credentials, links and token-bearing traces must not be published. Production delivery requires separately configured real SMTP and a real mailbox acceptance test.

For reproducibility, run with one browser worker. Login throttling remains enabled; isolated QA API restarts separate legacy regression groups. Such restarts are test setup, not evidence that rate limits are absent. New-user tests use unique `example.test` addresses. M8 elapsed-time scenarios use an explicitly fictional historical fixture created by `backend.qa_calibration`; this is not backdated commercial evidence.

Coverage includes portfolio, idea briefs, research/refinement, market context, evidence imports/review, scorecard/gates, decisions, experiments, financial analytics, payment-test reconciliation, retained outcome calibration, settings, authentication and mobile layouts. Exhaustive data-boundary/security coverage additionally belongs to backend and PostgreSQL tests; browser passes alone do not establish commercial validation, live integration acceptance, performance capacity or production email delivery.

## Reproduce in a fresh fictional environment

The portable [QA override](harness/compose.qa.yaml), [TLS override](harness/compose.tls.yaml), [SMTP sink](harness/smtp_sink.py) and [Caddy configuration](harness/Caddyfile) contain only fictional setup. They are equivalent to the executed work overrides; the executed run reused existing dependency images to reduce disk use. Use a **fresh separate project**, not the main app. Supply private local Docker database passwords through the root `.env` as described in the main README. Never point these commands at Supabase or use real data. Commands below assume PowerShell from the repository root.

```powershell
$qa=@('-p','pive-auth-qa','-f','compose.yaml','-f','docs/auth-release/testing/harness/compose.qa.yaml')
docker compose @qa up -d --build
docker compose @qa exec -T api python -m backend.qa_seed
$env:PIVE_TEST_URL='http://localhost:43100'
Push-Location frontend
npx.cmd playwright test tests/m1.spec.ts tests/m2.spec.ts tests/m3.spec.ts --reporter=list
Pop-Location
docker compose @qa restart api
Push-Location frontend
npx.cmd playwright test tests/m5.spec.ts tests/m6.spec.ts --reporter=list
Pop-Location
docker compose @qa exec -T api python -m backend.qa_calibration
docker compose @qa restart api
Push-Location frontend
npx.cmd playwright test tests/m8.spec.ts tests/manual.spec.ts --reporter=list
Pop-Location
foreach($journey in @('password policy','verified signup','change password','forgot and reset')) {
  docker compose @qa restart api
  Push-Location frontend
  npx.cmd playwright test tests/auth.spec.ts -g $journey --reporter=list
  Pop-Location
}
```

Stop on any failure and investigate before continuing; do not count a partial sequence as a complete pass. The calibration seed deliberately refuses existing calibration data and expects only the original fictional owner, so run it before creating auth-test users. Reusing a populated QA database requires explicit review/reset of **only** fictional QA records; seed commands refuse to overwrite accounts.

For HTTPS, add the TLS override, recreate only QA API/proxy, set `PIVE_TEST_URL=https://localhost:43143` and `PIVE_TEST_LOCAL_TLS=true`, then run `tests/m7.spec.ts`. Restore the HTTP override and stop `qa-tls` afterward. `ignoreHTTPSErrors` is enabled only for this local test certificate, never as a production recommendation. Review test traces locally; publish only the sanitized transcript and fictional screenshots.
