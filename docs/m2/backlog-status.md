# M2 backlog acceptance

| Item | Delivered behavior | Verification |
|---|---|---|
| BL-M2A research lifecycle | Approval/reservation/dispatch/cancel; durable states; signed scoped callback; bounded retries; cache; unavailable/live-disabled states | API/security tests, PostgreSQL guards, browser journey |
| BL-M2B model extraction | Gemini/OpenAI mock-first and constrained HTTP adapters; consumer exports; exact source checks; unsupported/conflicting outputs rejected; prior evidence preserved | MockTransport tests without network, candidate/review browser path |
| BL-M2C budget/callback | Atomic ₹1,500 cap; ₹100 explicit override; truthful unknown/overrun/final billing; replay/key rotation/wrong-run checks; daily manual reconciliation procedure | SQLite and PostgreSQL reservation races; cost/FX/replay tests |
| BL-M2D ENH-04 | Edited/accepted/rejected wording and material variants; preserve original; no score gain from wording; new offer without evidence transfer | API invariants and browser acceptance |
| M3–M8 | Not started | No later connectors, experiments, payment processing, VPS deployment or calibration |

Live Gemini/OpenAI, actual n8n dispatch/callback and provider billing reconciliation remain untested and administratively disabled. These are explicit operational gates before live use, not hidden completed integrations. Mock/manual M2 can be accepted independently.
