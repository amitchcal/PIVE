# Requirements addendum

Owner request dated12 December2026. Original [M0 requirements](m0/docs/requirements.md) remain the baseline except where the [decision record](decisions/owner-decisions-2026-12-12.md) supersedes them. Implementation authorization came separately from the owner: M1 followed by “continue M2”; see the M2 implementation contract.

## REQ-034 semantic interpretation and idea refinement

Status: owner-requested enhancement outside PRD v1.0, identifier ENH-04. PIVE must assess the underlying structured offer and evidence rather than reward or penalize wording. If an idea is vague or poorly represented, the application may suggest a clearer tagline, a specific audience/use case, or a revised idea for the owner to consider. Suggestions are hypotheses, not findings of demand or validated commercial superiority.

Acceptance criteria, associated story US-031 and proposed backlog BL-M2D are defined in the [enhancement specification](enhancements/ENH-04-idea-refinement.md). M2 placement is now authorized and implemented for mock/manual operation, reusing its model-adapter and cost-control boundary. Live generation remains disabled and untested. Existing ten PCVI criteria, weights and commercial gates are unchanged. No extra lexical, creativity or tagline-quality scoring criterion is added.

## REQ-035 initial owner authentication

Owner accepted email/password login for initial single-owner access. Story US-032, BL-M1A. Public registration is excluded by the single-owner requirement. Bootstrap, recovery and session details remain design gaps. Passwords must never be requested in chat or stored in plain text. Existing cookie/CSRF/allowlist/rate-limit requirements remain applicable. Gmail OAuth is ENH-05, deferred beyond the initial login implementation, with no new subscription or provider configuration authorized.

## REQ-036 all project data retention

Owner accepted90-day retention for ALL project data. Story US-033, proposed BL-M1D. This includes aggregate and historical data, rather than an exemption for score history. Exact retention clock, project-file scope, linked-data expiry, backups/exports and external-copy treatment require Q-27 resolution before implementation. No automatic deletion has been configured or executed. Historical reproduction/M8 acceptance must be revised to reflect records that no longer exist.

## Approved scoring-policy amendment

The consumer economics sample minimum changes from five purchases to five independent buyers. Five purchases by one buyer do not satisfy it. WTP already counts independent buyers, and its level thresholds stay unchanged. B2B economics remains at least two independent customers. This is an explicit change to REQ-014; regenerate the rule candidate and boundary/sample tests before M1 rule publication.
