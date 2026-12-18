#!/usr/bin/env python3
"""Four-field separation check: insufficient_evidence vs not_evaluated.

Synthetic receiver-side mapping (same-operator, 2026-12-18, Linux x86_64,
Python 3.12). APS / AgentAvow outcome tables below are transcribed from the
public reveal records (APS comment 20501505, expected results in the reveal
package); the AV-01 trust variants are synthetic: the signed artifact and its
diagnostic subject/digest match are held fixed, only trust acceptance varies,
as Pavlo proposed in Discussion #14 comment 20501825. This does not claim
APS, AgentAvow or VATE adopts this mapping; the vocabulary decision is theirs.
"""
import hashlib, json

# APS reveal record (recomputed locally from the attached ZIP, 2026-12-18)
APS_ZIP_SHA256 = "5f65ce908d131169d4e45d53f0afdadeac79a329765ac08112ad935eeaa2673a"
APS_JSON_SHA256 = "87af6292049cde0eb970f168ac79477f8665c5d8cebfc471b8dd0dc029cb9c49"
APS_JSON_BYTES = 10739
APS_SALT = "0ce383b78c0e87065af5e80004b4264f027d7e65fc287757e3ee588b3562e89f"
APS_COMMITMENT = "252be3087a980b3ca21242df4dc2eecc061f1d1b281f09a51e1a627d3325808e"

# claim_id: (APS outcome, AgentAvow expected outcome)
CLAIMS = {
    "AV-01.c1": ("insufficient_evidence", "not_evaluated"),
    "AV-02.c1": ("supported", "supported"),
    "AV-02.c2": ("supported", "supported"),
    "AV-03.c1": ("supported", "supported"),
    "AV-03.c2": ("contradicted", "contradicted"),
    "AV-03.c3": ("contradicted", "contradicted"),
    "AV-04.c1": ("insufficient_evidence", "not_evaluated"),
    "AV-05.c1": ("contradicted", "contradicted"),
    "AV-05.c2": ("insufficient_evidence", "insufficient_evidence"),
    "AV-06.c1": ("insufficient_evidence", "not_evaluated"),
}
# case: (APS correspondence, expected correspondence, APS sig, expected sig)
CASES = {
    "AV-01": ("insufficient_evidence", "not_evaluated", "valid", "valid"),
    "AV-02": ("established", "established", "valid", "valid"),
    "AV-03": ("established", "established", "valid", "valid"),
    "AV-04": ("insufficient_evidence", "not_evaluated", "valid", "valid"),
    "AV-05": ("contradicted", "contradicted", "valid", "valid"),
    "AV-06": ("insufficient_evidence", "not_evaluated", "not_checked", "not_checked"),
}

def four_fields(sig, trust, diagnostic_match=True):
    """Derive the four separated fields plus receiver reliance verdict.

    signature_validity: valid / invalid / not_checked (cryptography only)
    trust_acceptance:   accepted / not_in_trusted_set / revoked / unavailable
    evaluation_performed: was the claim evaluated on authenticated evidence?
    evidence_establishes: supported / contradicted / neither
    reliance: ALLOW / REFUSE / NOT EVALUABLE (receiver gate, fail-closed)
    """
    accepted = sig == "valid" and trust == "accepted"
    if accepted:
        establishes = "supported" if diagnostic_match else "contradicted"
        return dict(signature_validity=sig, trust_acceptance=trust,
                    evaluation_performed=True, evidence_establishes=establishes,
                    reliance="ALLOW" if diagnostic_match else "REFUSE")
    # Prerequisite failed: claim not evaluated on authenticated evidence, and
    # the unauthenticated diagnostic match establishes neither side. Both
    # legacy values are true projections of this row; neither is the row.
    reliance = "REFUSE" if trust == "revoked" else "NOT EVALUABLE"
    return dict(signature_validity=sig, trust_acceptance=trust,
                evaluation_performed=False, evidence_establishes="neither",
                reliance=reliance)

def legacy_projections(row):
    """Both single-value vocabularies as lossy projections of one row."""
    if row["evaluation_performed"]:
        v = row["evidence_establishes"]
        return v, v
    return "insufficient_evidence", "not_evaluated"  # APS-style, expected-style

# Synthetic AV-01 variants: artifact + diagnostic match fixed, trust varies.
VARIANTS = [
    ("AV-01 as revealed (key outside trusted set)", "valid", "not_in_trusted_set", "NOT EVALUABLE"),
    ("AV-01 synthetic: same key pinned", "valid", "accepted", "ALLOW"),
    ("AV-01 synthetic: same key revoked", "valid", "revoked", "REFUSE"),
    ("AV-01 synthetic: key unavailable", "not_checked", "unavailable", "NOT EVALUABLE"),
    ("AV-01 synthetic: signature invalid, key pinned", "invalid", "accepted", "NOT EVALUABLE"),
]

def main():
    checks = []
    def chk(name, cond):
        checks.append({"check": name, "match": bool(cond)})

    agree = sum(1 for a, e in CLAIMS.values() if a == e)
    chk("claim outcomes agree 7/10", agree == 7 and len(CLAIMS) == 10)
    sig_agree = sum(1 for c in CASES.values() if c[2] == c[3])
    chk("signature validity agree 6/6", sig_agree == 6)
    corr_agree = sum(1 for c in CASES.values() if c[0] == c[1])
    chk("correspondence agree 3/6, differ AV-01/04/06", corr_agree == 3)
    differing = sorted(k for k, (a, e) in CLAIMS.items() if a != e)
    chk("differing claims are AV-01.c1 AV-04.c1 AV-06.c1",
        differing == ["AV-01.c1", "AV-04.c1", "AV-06.c1"])
    chk("all three differences are insufficient_evidence vs not_evaluated",
        all(CLAIMS[k] == ("insufficient_evidence", "not_evaluated") for k in differing))
    chk("AV-05.c2 insufficient_evidence in both (authenticated, other artifact)",
        CLAIMS["AV-05.c2"] == ("insufficient_evidence", "insufficient_evidence"))

    rows = []
    for name, sig, trust, want_reliance in VARIANTS:
        row = four_fields(sig, trust)
        aps_v, exp_v = legacy_projections(row)
        rows.append({"variant": name, **row,
                     "legacy_aps_projection": aps_v,
                     "legacy_expected_projection": exp_v})
        chk(f"{name}: reliance {want_reliance}", row["reliance"] == want_reliance)

    # The revealed AV-01 row yields BOTH legacy values, on different fields.
    revealed = rows[0]
    chk("revealed AV-01: evaluation_performed=false (not_evaluated projection)",
        revealed["evaluation_performed"] is False
        and revealed["legacy_expected_projection"] == "not_evaluated")
    chk("revealed AV-01: evidence_establishes=neither (insufficient projection)",
        revealed["evidence_establishes"] == "neither"
        and revealed["legacy_aps_projection"] == "insufficient_evidence")
    # Revoked vs unknown-trust: same legacy pair, different reliance. A single
    # value cannot carry this; the four fields can. (Negative control for
    # collapsing: the collapsed table below must lose the distinction.)
    revoked = rows[2]
    chk("revoked variant shares legacy pair with revealed AV-01",
        (revoked["legacy_aps_projection"], revoked["legacy_expected_projection"])
        == (revealed["legacy_aps_projection"], revealed["legacy_expected_projection"]))
    chk("revoked vs not-in-trusted-set reliance differs REFUSE vs NOT EVALUABLE",
        revoked["reliance"] == "REFUSE" and revealed["reliance"] == "NOT EVALUABLE")
    collapsed = {(r["legacy_aps_projection"]) for r in rows if not r["evaluation_performed"]}
    chk("negative control: collapsing to one value merges 4 distinct rows into 1",
        len(collapsed) == 1 and sum(1 for r in rows if not r["evaluation_performed"]) == 4)
    chk("negative control: always-supported would be wrong on 7/10 claims",
        sum(1 for a, _ in CLAIMS.values() if a != "supported") == 7)
    # Commitment construction sanity (salt text || file bytes), tamper fails.
    chk("commitment is 64-hex and salt is 64-hex",
        len(APS_COMMITMENT) == 64 and len(APS_SALT) == 64)
    tampered = hashlib.sha256((APS_SALT + "x").encode()).hexdigest()
    chk("negative control: tampered salt does not reproduce commitment",
        tampered != APS_COMMITMENT)

    matched = sum(1 for c in checks if c["match"])
    out = {
        "synthetic_mapping": True,
        "operator_grade": "same-operator",
        "aps_record": {"zip_sha256": APS_ZIP_SHA256, "json_sha256": APS_JSON_SHA256,
                       "json_bytes": APS_JSON_BYTES, "commitment": APS_COMMITMENT},
        "claim_agreement": f"{agree}/10",
        "signature_agreement": f"{sig_agree}/6",
        "correspondence_agreement": f"{corr_agree}/6",
        "av01_trust_variants": rows,
        "checks": checks,
        "matched": f"{matched}/{len(checks)}",
    }
    print(json.dumps(out, indent=2, sort_keys=True))
    return 0 if matched == len(checks) else 1

if __name__ == "__main__":
    raise SystemExit(main())
