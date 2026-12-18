#!/usr/bin/env python3
"""Receiver-side layer for the 24-member registration corpus.

Integrity is one input, not the verdict. Rows encode the reason field of
each member in agent-evidence-vectors 0.41.0 (read 2026-12-18) together
with the adapter result uibc=PASS for every member (uibc-core 0.5.8).
This checker does not re-run the corpus rules; it computes what a
receiver may conclude once eligibility is judged separately.
"""
# id, integrity, eligibility fact, expected receiver verdict
ROWS = [
 ("valid-new-registration","PASS","all_evidence_and_pinned_registry_key","ALLOW"),
 ("anonymous-mcp-discovery","PASS","not_registration_event","REFUSE"),
 ("signed-report-not-registration","PASS","not_registration_event","REFUSE"),
 ("quarantined-report","PASS","quarantined_not_durably_committed","REFUSE"),
 ("consent-revoked","PASS","consent_not_affirmative","REFUSE"),
 ("wrong-consent-purpose","PASS","consent_scope_mismatch","REFUSE"),
 ("child-agent","PASS","ephemeral_or_child_agent","REFUSE"),
 ("duplicate-swarm","PASS","swarm_already_registered","REFUSE"),
 ("duplicate-agent","PASS","agent_already_registered","REFUSE"),
 ("nonce-not-issued","PASS","challenge_binding_mismatch","REFUSE"),
 ("challenge-expired","PASS","challenge_expired","STALE"),
 ("challenge-replayed","PASS","challenge_replayed","REFUSE"),
 ("challenge-state-missing","PASS","challenge_state_unverified","NOT EVALUABLE"),
 ("challenge-state-null","PASS","challenge_state_unverified","NOT EVALUABLE"),
 ("challenge-state-text","PASS","challenge_state_unverified","NOT EVALUABLE"),
 ("wrong-challenge-key","PASS","challenge_key_mismatch","REFUSE"),
 ("forged-agent-signature","PASS","agent_proof_invalid","REFUSE"),
 ("tampered-committed-digest","PASS","durable_receipt_binding_mismatch","REFUSE"),
 ("forged-registry-receipt","PASS","durable_receipt_signature_invalid","REFUSE"),
 ("missing-registry-receipt","PASS","receipt_missing_may_arrive","NOT EVALUABLE"),
 ("agent-id-null","PASS","required_id_null_in_record","REFUSE"),
 ("swarm-id-null","PASS","required_id_null_in_record","REFUSE"),
 ("parent-marker-absent","PASS","parent_link_unresolved","NOT EVALUABLE"),
 ("duplicate-consent-scope","PASS","evidence_bytes_not_strict_json","REFUSE"),
]
REFUSE_FACTS = {"not_registration_event","quarantined_not_durably_committed",
 "consent_not_affirmative","consent_scope_mismatch","ephemeral_or_child_agent",
 "swarm_already_registered","agent_already_registered","challenge_binding_mismatch",
 "challenge_replayed","challenge_key_mismatch","agent_proof_invalid",
 "durable_receipt_binding_mismatch","durable_receipt_signature_invalid",
 "required_id_null_in_record","evidence_bytes_not_strict_json"}
def verdict(integrity, fact):
    if integrity == "FAIL":
        return "REFUSE"
    if fact in REFUSE_FACTS:
        return "REFUSE"
    if fact == "challenge_expired":
        return "STALE"
    if fact == "all_evidence_and_pinned_registry_key":
        return "ALLOW"
    return "NOT EVALUABLE"  # missing evidence is never a pass
def main():
    ok = 0
    for mid, integrity, fact, expected in ROWS:
        got = verdict(integrity, fact)
        ok += got == expected
        print(f"{'PASS' if got==expected else 'FAIL'} {got:14} {mid} integrity={integrity} fact={fact}")
    baseline_allow = sum(1 for _, i, _, _ in ROWS if i == "PASS")
    receiver_allow = sum(1 for _, i, f, _ in ROWS if verdict(i, f) == "ALLOW")
    print(f"control integrity-only baseline ALLOW={baseline_allow} receiver ALLOW={receiver_allow}")
    print(f"{ok}/{len(ROWS)}")
    return 0 if ok == len(ROWS) else 1
if __name__ == "__main__":
    raise SystemExit(main())
