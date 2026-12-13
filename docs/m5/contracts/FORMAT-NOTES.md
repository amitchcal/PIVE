# Normalized manual source format

fictional-normalized-source.json is a QA example, not real revenue/evidence. Replace its dates/campaign/IDs with authorized source-backed records; never import it as real findings. It matches the hand fixture:82600 paise captures,17700 refunds,9900 net included tax,55000 net revenue,45000 total costs including10000 fixed,20000 contribution,5 net paid buyers and4 new buyers.

JSON fields/defaults/validation are in openapi.json. CSV uses the same field names, with JSON-encoded array/FX cells and blank optional cells. Source event IDs and provider-namespaced order/allocation references must be stable. Campaign key maps the registered UTM campaign; keep other UTM metadata optional. Use project-stable pseudonyms across cohorts. GA4/funnel/CRM money events must be intent, not capture/refund. Correct a current row with a new event_ref and supersedes_id; never edit imported originals.

INR source amounts are paise; USD/EUR/GBP use cents/pence and explicit INR FX per major unit; JPY source units are whole yen. Refunds retain the original booked FX object/reference. Foreign currency without FX is rejected. Unknown costs require review or explicit documented zero categories at reconciliation; absence is never proof of zero.
