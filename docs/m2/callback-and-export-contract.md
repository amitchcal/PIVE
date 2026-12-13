# M2 connector and consumer export contracts

## Signed n8n boundary

Owner POST /api/v1/research-runs creates an approved reservation with mode=n8n. POST /research-runs/{id}/prepare-connector-job returns a JSON envelope and changes status to waiting_callback. Preparing/downloading is local only. Default execution_mode is mock_only and paid_calls_authorized=false. Never attach this to an existing workflow. Optional outbound sending is disabled in Compose and requires a separately reviewed new endpoint and operator flags.

Headers: X-PIVE-Key-Id, X-PIVE-Timestamp (Unix seconds), X-PIVE-Nonce (16–128 characters; use random hex), X-PIVE-Signature (64 lowercase hex). HMAC-SHA256 key is PIVE_N8N_CALLBACK_SECRET (minimum32 characters). Signed bytes are UTF-8 `domain.timestamp.nonce.` followed by the exact raw HTTP body bytes. Domain `job` for outbound envelope; `callback` for incoming result. Re-serializing JSON changes the signature. Timestamp must be within±300 seconds. Current key local-v1 and explicitly configured previous key support rotation. Do not use the same key across unrelated applications.

POST /api/v1/webhooks/n8n accepts a signed body with run_id, provider (gemini/openai), event_id, status (succeeded/partial/failed), result or error_code. Result contains claims/suggestions/gaps/limitations matching OpenAPI. Never include a cost settlement or a score. Callback must match an unexpired waiting run's provider/mode and owner. Cancellation imports no late claims. Completed outputs create candidates only; uncertain cost remains reserved until manual final billing.

Exact same event/body retries return accepted duplicate=true. Same event with different body, reused nonce across events, wrong provider/run, stale timestamp, tampering, missing signature and job-signature reflection are rejected. Receipts are durable within retained lifetime. Concurrent duplicates may return409; sender retries exact body/event after transport failure. Retry at most3 times, obey Retry-After and never extend original approved ceiling. Event identifiers must be globally unique for the configured key. No raw request/error body logging is enabled.

An n8n operator must explicitly implement raw-byte HMAC verification, timestamp/nonce checks and callback signing. This is an application protocol, not a claim that native n8n header authentication alone provides HMAC verification. The local tests exercise the receiving application, not a real n8n workflow.

## Consumer exports

POST /research-documents multipart fields: file, offer_id, provider_label. UTF-8 .md/.txt/.json, max10 MiB. Markdown/text is unverified qualitative context; no quantitative facts or sales are inferred from prose alone. Binary/PDF/DOCX are rejected with a clear format error; export or convert to UTF-8 before upload. JSON normalizes sources plus claims with exact quote/date/metric/scope mappings; see consumer-export-example.json. Fixture identifiers in the example are fictional.

Create mode=manual run with document_ids and zero ceiling, approve, then dispatch. No API key/call/billing occurs. Numeric candidates remain subject to original-source review and separate Evidence approval. Research exports are never commands or automatic new requirements. Unknown JSON fields are rejected. Original file text/hash, provider label, mapped sources and expiry are retained; do not upload secrets/personal data.

## Provider references

Adapter request shapes checked against official documentation during M2 preparation: [OpenAI Responses create](https://developers.openai.com/api/reference/resources/responses/methods/create), [OpenAI structured outputs](https://developers.openai.com/api/docs/guides/structured-outputs?api-mode=responses), [Gemini generateContent](https://ai.google.dev/api/generate-content), [n8n webhook documentation](https://github.com/n8n-io/n8n-docs/blob/main/docs/integrations/builtin/core-nodes/n8n-nodes-base.webhook/README.md). No model availability, price, account quota or production endpoint has been live-validated. Model names are configuration, never a claim of current access.
