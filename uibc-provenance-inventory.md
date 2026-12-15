# UIBC provenance inventory — first pass (discussion draft v0.1)

Date: 2026-12-15
Maintainer / author of this inventory: Xinghua Zhao (`zhaoxinghua09-cell`)
Subject: **uibc-core** at `7f7f695c3a926541d1dca1257da5c2a16591fda4` (main, 2026-12-14); latest release v0.5.8 (2026-11-29)
Basis of this document: `declared_by_producer` — a **self-declaration**, not an independent review.
Status: first pass, draft for NOSAI Discussion #14 and #11; I will align the shape with the APS inventory once it appears.

> Why this exists. In #14 I said: *“Publish an inventory of what UIBC builds on as a second test case after APS,
> including the links I cannot establish.”* This is that first pass: what UIBC explicitly cites, what it reuses,
> what it was reviewed on, and — importantly — **what I cannot establish**.

---

## 1. What UIBC is (one paragraph, for the inventory reader)

`uibc-core` is a receipt-side admission gate for agent actions: it verifies a sealed submission package
(identity + lifecycle events + content-hashed evidence + evidence root + optional seal) and emits a report.
A PASS means *within the observed evidence boundary, no violation was detected*. It does not say the agent
was correct, safe or wise, that the inputs were true or complete, or that any real-world outcome followed.
The plain statement is in README → “The claim we make (and the claim we refuse to make)”.

The map from UIBC to NOSAI vocabulary is `crosswalk/uibc.yaml` (PR #268, revised in #280).
This inventory is not that crosswalk: the crosswalk says which governance **signals** UIBC emits; this
inventory says which **earlier work** UIBC says it builds on, and which links are not established.

---

## 2. What UIBC explicitly says it builds on

### 2.1 Public specifications cited by its conformance cases

`docs/CITES.md` (read at the pin) maps every one of the 58 conformance cases to its source documents.
What that page says — quoted as its own limit, not as an achievement:

- **58 / 58 cases carry a citation.**
- **42 / 58** cite at least one public standard. The remaining **16 / 58** cite only this repository's own spec clause
  — no public clause states those requirements, and the page says it would be “decoration” to attach an RFC.
- Public standards used, with number of cases citing each:

| Public document | Cases | What it is used for in the cited rows |
|---|---:|---|
| FIPS 180-4 (SHA-256) | 14 | content hashes |
| RFC 9162 (Certificate Transparency v2 Merkle trees) | 11 | Merkle/log structure checks |
| draft-ietf-scitt-architecture (signed receipts) | 6 | signed-receipt shape |
| RFC 3339 (date and time) | 5 | timestamps |
| RFC 4648 (Base64) | 3 | encodings |
| RFC 8032 (Ed25519) | 3 | signatures |
| RFC 8785 (JCS canonicalization) | 1 | canonical bytes |
| RFC 8259 (JSON) | 1 | JSON syntax |

The page also states two rules it followed: citation is **document-level, not section-level** unless the
section text was actually read; and no standard is attached where none applies. The source counts are the
page's own facts; I have not re-derived every row here.

**Other specifications the repo references and compares against** (not limited to conformance rows):
- RFC 6962 (Merkle / transparency log) — cited in README for transparency-log verification;
- RFC 3161 timestamp anchors — referenced in README and test fixtures;
- RFC 9943 (SCITT architecture) — in `docs/STANDARDS-MATRIX.md` row STD-001 with level `EXTENSION`;
- `draft-ietf-scitt-scrapi-11` (SCRAPI) — a `GAP`: UIBC has no transparency service/HTTP API;
- W3C Verifiable Credentials Data Model 2.0 — `GAP`; 2.1 — `NOT_VERIFIED` (not read yet);
- the remaining rows of the 12-row `docs/STANDARDS-MATRIX.md`; summary at the pin: **2 EXTENSION, 4 GAP,
  6 NOT_VERIFIED; 0 reviewer; 0 adoption claims**.
- The matrix's own warning: “**映射不等于采纳**” — no standard organization has adopted, cited, or endorsed UIBC.

`docs/COMPARISON-CAPABILITY.md` is the companion page where each dimension notes “someone already has this,
we don't” (the repo calls it a comparison of capabilities, not a ranking).

### 2.2 Similar shapes I deliberately align to (not adoption)

The README's “Terminology alignment · 术语与上游对齐” says UIBC does **not** invent words. The same-shape
references it names:
- `draft-raskar-scitt-agent-provenance-00` — Package Digest; UIBC says it does not add a new format, only a verdict on the package;
- `draft-stone-aivs-01` — AIVS bundle; same-shape;
- EP-AEC `-08` — three-value UIBC verdict is **not** a coarse projection of that draft's SATISFIED/UNSATISFIED;
  the repo records the difference rather than claiming alignment;
- 1F916 witnessed / anchored / unanchored — UIBC is a **subset** (anchored ⊃ unanchored); it has no witnesses
  and therefore never says “witnessed”;
- RFC 6962 STH vs UIBC `checkpoint_head` — same family, different strength: UIBC has a single hash, no Merkle
  tree of checkpoints, no consistency proof (README);
- GAR-08 `governance_decision` — orthogonal: UIBC gives verifiability, not an allow/deny decision.

### 2.3 Names / fields reused verbatim where the repo says so

From README → “Terminology alignment”:
- `principal_type`, `sequence_number`, `policy_hash` — “逐字复用” from noa-01; `policy_hash` also aligns with GAR-08 `cap_profile_hash`.
- lifecycle event names — the repo says it does not invent them; it reuses GAR's ALE six classes.
- It deliberately does **not** create a `uibc://` URI scheme, does not clone the OTel namespace (only adds `uibc.verdict` / `uibc.rule_id`).

### 2.4 Reviews / independent readings of this work

| Who | What | Where | What it does and does not establish |
|---|---|---|---|
| `@aeoess` (Tymofii Pidlisnyi) | Review comments on `crosswalk/uibc.yaml` in PR #268 and the revision in #280; asked for the SKOS/SEMAPV mapping layer to be moved out to a separate issue (#286) | https://github.com/NOSAI-Federation/agent-governance-vocabulary/pull/268 , .../pull/280 | A review of the vocabulary mapping, not an audit of UIBC's verifier; and **not endorsement by NOSAI** |
| `@Poke-nushi` (VATE) | An independent reader that does **not import UIBC**; compared against UIBC on a fixed set of conditions. Reported in issue #177 on 2026-11-17: at `dc9eba3` (v0.3.0), across 22 fixed conditions all 66 selected S4/S5/S6 status comparisons agreed; earlier `ab87ea2` gave 18 comparisons across six conditions | https://github.com/NOSAI-Federation/agent-governance-vocabulary/issues/177#issuecomment-6936957567 | **A named subset** of checks agreed between two independently written readers — not a full S1–S6 verdict, not proof UIBC is correct. The comparison was reported by the two projects themselves. |
| external organizations | `docs/PORTABILITY.md` etc. state 0 external organizations have run the conformance suite, 0 deployments; witnesses = 0 | repo docs | There is **no** third-party adoption or endorsement to claim. |

The crosswalk's own words say it was “written by the mapped system's own author, not by the vocabulary
maintainers” and where no corresponding property exists it records `no_mapping` / `false_analog` rather than
stretching a label. At the version I read: **2 partial, 1 false_analog, 14 no_mapping** — an honest mapping,
not a compatibility proof.

### 2.5 Code / runtime dependencies

The repo's supply-chain page says runtime dependencies = 0; build/test/lint/CI dependencies are each logged
and marked where they are not hash-pinned; “same-machine two builds differ in bytes; cross-machine
reproduction not done”. I did not reproduce those numbers for this inventory; they are the repo's statements.
UIBC's verifier and Ed25519 implementation are pure standard-library Python per README.

### 2.6 My own prior work (self-lineage, not external credit)

CITATION.cff describes UIBC as “built on the LGD principles of Registry, Evidence and Gates.”
That is my own earlier framework — a self-citation, not an independent source. It is listed here so the
inventory is not silently hiding a large influence. I am not claiming the LGD name/idea is novel here.

---

## 3. What I cannot establish (please read this part first)

This is the part I most want reviewers to attack, because #14 explicitly asks for it.

1. **I cannot establish influence from any particular prior system** on UIBC's design.
   I did not keep an idea-level provenance log and I did not do a systematic prior-art search; I cannot
   reconstruct which paper, repo or conversation preceded each design choice. “I cannot establish it”
   is not the same as “it is independent”.
2. **I cannot claim novelty or priority** for UIBC's ideas. There may be (and probably are) earlier systems
   that did parts of this; I make no priority, originality or “we were first” claim.
3. **I cannot claim standards adoption/alignment beyond the recorded levels.** The standards matrix has
   0 reviewers, 6 NOT_VERIFIED, 4 GAP, 2 EXTENSION, 0 adoption claims. A mapping is not adoption.
4. **I cannot claim independent validation of the whole verifier.** VATE's reader compared selected S4/S5/S6
   statuses; that is bounded. 0 external organizations have run the conformance suite.
5. **I cannot claim UIBC's PASS means correct/safe.** The repo's narrow claim is only “within the observed
   evidence boundary, no violation detected”; outside it the verdict is INCONCLUSIVE.
6. **I cannot claim the UIBC crosswalk is more than self-attested.** Its rows were written by the mapped
   system's own author; a vocabulary review did not turn them into independent verification.
7. **I cannot make a legal conclusion** about license, ownership, or copyright. The inventory is not a
   legal opinion and not a claim of ownership.
8. **I cannot claim this inventory is exhaustive.** It is based on what the public docs state at the pin;
   things not listed are not thereby denied.
9. I have **not** kept/recorded every informal influence (people I talked to, ideas in conversations, my own
   memory). This is exactly the “missing record” condition and should be read as such, not as a clean bill.

---

## 4. Links I would like someone else to check

- The **relation of UIBC's terms to the NOSAI vocabulary** — is the mapping as conservative as claimed?
  (crosswalk is self-authored; a reviewer could propose corrections.)
- The **VATE comparison's scope** — does the selected subset really match what UIBC's README claims those
  checks cover? The boundary matters more than the 66/66 number.
- The **standards matrix levels** — are any `NOT_VERIFIED` or `GAP` rows wrong/stale?
- Whether anything I declared as a "similar shape" is in fact closer than I wrote (or vice versa).
- This is the hardest one: **what else did I build on but not record?** I welcome concrete corrections
  with a file/commit/time. I would rather add a row than defend my memory.

---

## 5. How to read / reproduce this inventory

- Pin: `uibc-core` main `7f7f695c3a926541d1dca1257da5c2a16591fda4` (2026-12-14), latest release v0.5.8 (2026-11-29).
- `docs/CITES.md` and `docs/cites.json`: the 58-case citation mapping and its counts.
- `docs/STANDARDS-MATRIX.md`: 12-row standards comparison; generated from `governance/standards.json`.
- `docs/COMPARISON-CAPABILITY.md`: capabilities where others are ahead.
- README: narrow claim, terminology alignment, boundaries.
- NOSAI vocabulary `crosswalk/uibc.yaml` (PR #268 / #280) — separate from this inventory.

All these are public GitHub files; the pinned commit should be used rather than `main` as links move.

---

## 6. Changelog and boundary

- **v0.1, 2026-12-15** — first pass; self-declaration only; no external review.
- This is a discussion draft, not a NOSAI / ITU / W3C / vendor position; participation is not endorsement.
- It is designed to become a **second inventory** after APS's, and to be checked under the same neutral review
  discussed in #11. If the APS format differs, I would rather adapt than insist on this shape.
- I welcome edits: drop a row, add a missing influence, or mark one of my claims `not_established`.
  Attribution is not a score and this is not a competition to look clean.

---
© 2026 Xinghua Zhao (ORCID 0009-0001-0512-1237). This is a public record of a discussion draft; you may quote and reproduce it with attribution.
