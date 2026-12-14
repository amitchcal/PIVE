# Playwright execution report

14 December 2026 · Asia/Calcutta

**Final result: 12 application browser journeys and one manual-rendering check passed; zero final failures.** These 13 Playwright tests contain the assertions represented by the 33 rows in [test-cases.csv](test-cases.csv). The 33 rows are a finer-grained case inventory, not 33 independently executed tests. [Actual versus expected results](actual-results.csv), [fixture data](fixture-data.json), [sanitized execution transcript](execution-transcript.txt) and [machine-readable verification](verification.json) accompany this report.

## Final execution

| Executable journey | Final result | Main observations |
| --- | --- | --- |
| Auth policy/mobile/invalid links | PASS | All five invalid password categories rejected; confirmation mismatch rejected; Show/Hide works; 390px layout fits; invalid reset link rejected |
| Verified signup and tenant isolation | PASS | Eight-character password with boundary spaces accepted after trimming; unverified login denied; email verification succeeds once; duplicate signup remains generic; private portfolios and direct foreign idea/offer access isolated; cross-origin signup rejected |
| Change password | PASS | Wrong current password rejected; trimmed current password accepted; password changes; second active session revoked; old password denied and new password accepted |
| Forgot/reset password | PASS | Unknown and registered emails receive the same acknowledgement; captured local reset link works; already signed-in tab opens the reset screen; fragments are removed from the URL; all sessions revoked; reset token replay and old password rejected |
| M1 owner journey | PASS | Offer creation, JSON preview/commit, review, deterministic score, missing-data behavior, decision gate rejection and PARK decision |
| M1 mobile/logout | PASS | Mobile navigation, settings, logout and reload protection |
| M2 research/refinement | PASS | Approved mock extraction, pending evidence, wording review without score change and distinct audience offer version |
| M3 market/context | PASS | Manual research plan, invalid Trends index rejection, relative-context display, qualified search promotion and competitor asking-price context |
| M5 experiments/analytics | PASS | Two fictional authorized plans, cohort attribution, financial import/reconciliation, unmatched data and mobile layout |
| M6 payment-test ledger | PASS | Fictional signed capture, callback replay, partial refund, mapping and reconciliation; no outbound payment calls |
| M8 retained outcomes | PASS | Synthetic historical forecast, exact 30-day outcome, report versions/export, unchanged original scores and explicit retention limitations |
| M7 current-source HTTPS | PASS | Secure/HttpOnly/SameSite=Lax cookie, cross-origin and CSRF rejection, disabled integrations and 390px layout |
| HTML user manual | PASS | All menu anchors resolve; desktop 1280px and mobile 390px fit without horizontal overflow; section navigation works; no browser script errors |

The broader backend and database regression results are documented by the release owner separately. Their counts must not be added to this browser-case inventory or treated as real commercial validation.

## Defects found and resolved before final runs

1. The new authentication form initially omitted the inner container required by the existing flex CSS. At 390px, body width was 621px. Restoring the container fixed the layout; the final test and visual inspection passed.
2. Authentication links initially read the URL fragment only at component mount. Following a link in an already open app tab failed to open verification/reset. Hash navigation listeners and signed-in link handling fixed this; final same-tab and signed-in-tab assertions passed.
3. PostgreSQL verification failed with insufficient privilege because `SELECT FOR UPDATE` requires UPDATE privilege on at least one column. The migration now grants only `UPDATE(id)` on challenges and an immutable trigger still rejects actual changes. The equivalent fix was applied to the already-migrated disposable QA database; verification/reset then passed with the restricted runtime account.

Initial test-harness issues were also resolved: development-container generated-file permissions, a Next.js route-announcer selector collision and a fake inbox bound only to IPv4. Those setup failures are not included as final passes. Raw failure traces remain private and are not delivered.

## Isolation and reproducibility

All application browser mutations used the `pive-m8-qa` Docker project and fictional `example.test` accounts. The main local database, remote Supabase data, original M7 staging, existing n8n workflows and production deployment were not modified by browser QA. The fictional QA database was reset only after checking the complete account list against the explicit fictional address pattern. The existing legacy account password remains supported.

After a Windows/Docker restart, Windows reserved ports 3098–3597, including the former QA 3100 and staging 3443 ports. No host port reservations were changed. Final tests used loopback HTTP 43100 and a temporary Caddy HTTPS proxy on 43143, within the same disposable QA project. The original M7 staging was left unchanged. The temporary proxy was stopped after testing and HTTP QA configuration restored.

Services used source-mounted current application code, an existing dependency image and a development frontend. This verifies browser behavior against current source; it does not establish acceptance of a newly built Vercel artifact. Independent production build verification and deployment smoke testing are separate release checks. API restarts between selected test groups reset only local QA counters, preserving production throttle behavior. No rate-limit bypass was added to application routes.

The SMTP sink delivered messages only to local memory; it sent no external email. Verification links expire after 30 minutes, reset links after 15 minutes. Published screenshots contain fictional data only, and token-bearing URLs/traces are excluded. The HTML manual screenshots and mobile authentication screenshot were visually inspected in addition to automated layout checks.

## Remaining acceptance limits

- Real SMTP credentials, sender acceptance, spam/deliverability and a real mailbox round trip require configuration and a separate owner-controlled acceptance test.
- The updated release has not been deployed by the testing agent. Production signup/reset and real-user isolation must receive a post-deployment smoke test after migration and configuration.
- Live research integrations, real payment-provider acceptance, real commercial evidence, load/capacity and Hostinger suitability are outside these fictional browser results.
- Browser tests exercise representative end-to-end paths, not every possible input combination or every database race. Backend/property/database tests supply complementary boundary coverage.

## Inspected screenshots

[Authentication mobile](screenshots/auth-mobile-invalid-link.png) · [Portfolio desktop](screenshots/m1-portfolio.png) · [HTTPS mobile](screenshots/m7-staging-mobile.png) · [Calibration desktop](screenshots/m8-calibration-desktop.png) · [Manual desktop](screenshots/manual-desktop.png) · [Manual mobile](screenshots/manual-mobile.png)
