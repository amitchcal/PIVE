# Semantic idea interpretation and refinement

ENH-04 / REQ-034. Requested by the owner12 December2026. Enhancement outside the original PRD, now authorized with M2. BL-M2D is implemented for mock/manual review and constrained disabled live adapters; see docs/m2 for verification and limitations. M1 history remains unchanged.

## Intended behavior

Interpret the owner's idea as a structured buyer/problem/outcome/offer/price/geography/delivery/channel brief. Do not use individual words, grammar, marketing polish or tagline length as proxies for commercial merit. Missing specifics are gaps to clarify, not proof the idea is bad. Preserve the original text and distinguish user-supplied facts from inferred possibilities.

Offer two clearly labelled suggestion types:

1. **Wording refinement:** a clearer tagline expressing the same audience and offer. It does not add evidence, raise PCVI or create proof of demand.
2. **Idea refinement:** a possible change to audience, problem, use case, offer or positioning. It is a separate hypothesis requiring owner acceptance and applicable new evidence. Preserve the original idea; do not silently replace it or transfer an old score to the new variant.

Owner example: “Notion templates” → “Notion templates for Electrical Engineers.” The second specifies a potential audience; it is a substantive idea refinement, not merely nicer wording. It is illustrative and has not been researched or ranked. The application should explain which audience/use-case assumption changed and what evidence is needed to test it, rather than assert that Electrical Engineers will buy it.

## Interaction and data contract

Proposed location SCR-02 Idea brief, using the existing hypothesis/evidence review flow. Before generating alternatives, identify supplied and missing brief fields. Ask for or visibly mark missing details; do not invent price, interviews, market volume or payments. Show original idea, suggested tagline/variant, type of change, changed assumptions, short rationale, missing evidence and disclaimer of validation status. Owner may accept, edit or reject. No suggestion may authorize spending or an experiment.

Until accepted, a suggestion does not alter the canonical offer or score. On acceptance, wording-only changes can be recorded as an auditable presentation revision if all underlying offer fields remain identical. A material audience/price/channel/offer change follows the baseline offer-version rules, with separate hypotheses and eligibility review. Where a new idea rather than a variant is appropriate, owner explicitly chooses to create it. Original scores remain bound to original inputs for the approved retention period.

Structured suggestion fields: suggestion_id, original_offer_id/version, suggestion_type, original_text, proposed_text, proposed_brief_fields, changed_fields, assumptions, rationale, evidence_needed, supporting_evidence_ids (only real eligible references, otherwise empty), review_state and owner_action_at. Rationale is a concise product explanation, not hidden model reasoning. Full data-model/API changes are deferred until this enhancement's implementation milestone is authorized.

## Acceptance and QA cases

| Test | Acceptance criterion |
|---|---|
| REF-01 equivalent wording | Two paraphrases with the same approved structured fields, evidence, rule version and cutoff produce the same deterministic score. Model prose variability cannot change scoring inputs without review |
| REF-02 vague brief | Generic “Notion templates” produces missing-audience/use-case gaps and optional hypotheses; no automatic low-demand claim or invented market facts |
| REF-03 specific alternative | Electrical Engineers example shown as an unvalidated audience hypothesis with changed assumption and evidence needs, not as a proven better idea |
| REF-04 owner control | Accept/edit/reject available; generating or rejecting suggestions never overwrites original offer or score |
| REF-05 material version change | Accepting a new audience creates a new offer version or explicit new idea; old audience-specific interviews, payments and cohorts are not silently reused |
| REF-06 evidence discipline | Unsupported sources, fabricated research, score increases based solely on improved wording and model agreement as independent evidence are rejected |
| REF-07 commercial gate | Rewording/refinement cannot bypass WTP, economics, exposure, reconciliation or owner-approval requirements |
| REF-08 costs and safety | Existing M2 reservation/cap/mock-mode/injection controls apply; no paid model call before authorization; provider failure preserves original brief |
| REF-09 retention | Suggestions and original/derived fields follow the accepted90-day policy and its eventual Q-27 lifecycle; no hidden permanent model-output archive |

## Boundaries

No claim that every vague idea can be rescued, no guarantee a niche will sell, no automatic market ranking from wording, no autonomous ad launches or purchases, and no changes to PCVI weights. Suggestions must be consistent with the owner's goal; substantially different concepts remain explicitly labelled alternatives. This enhancement improves idea formulation while preserving evidence-led commercial validation.
