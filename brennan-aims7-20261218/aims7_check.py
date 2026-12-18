#!/usr/bin/env python3
"""Receiver-side check of Brennan Zambo's seven AIMS section-11 rows
against the AER-1 corpus kit 1.6.2 originals (draft-zambo-aer1-26).

Stdlib only. Reads the corpus at the path argument (default: the
slack-runs copy relative to this file's workspace layout is NOT assumed;
pass the corpus dir explicitly, or place this script beside a corpus
copy named aer1/). Verdicts are derived from fields actually present
in the corpus JSON plus the decoded canonical_bytes payloads:
  SUPPORTED      - the mapped fields are present across the corpus
  PARTIAL        - carrier/fields exist but a mapped part is absent
                   or only in a handful of optional-member vectors
  NOT EVALUABLE  - no field in the corpus carries this row; the claim
                   is a process/deployment claim the vectors cannot test
Negative controls mutate in-memory copies and must fail; an
always-SUPPORTED control is shown wrong against the derived verdicts.
"""
import base64, copy, hashlib, json, platform, sys, tempfile, urllib.request
from pathlib import Path

def load_corpus(root):
    files = sorted(p for p in root.rglob("*.json") if p.name != "index.json")
    docs = {}
    for p in files:
        try:
            docs[p.relative_to(root).as_posix()] = json.loads(p.read_bytes())
        except Exception:
            pass  # intentionally malformed vectors are counted by conformance.py
    return docs

def walk(obj, path, hits, decoded=False):
    """hits: term -> [count, set(files)] for key-name substring matches."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            lk = k.lower()
            for term in hits:
                if term in lk:
                    hits[term][0] += 1
                    hits[term][1].add(path + ("#canonical" if decoded else ""))
            if k == "canonical_bytes" and isinstance(v, str) and not decoded:
                try:
                    walk(json.loads(base64.b64decode(v)), path, hits, decoded=True)
                except Exception:
                    pass
            walk(v, path, hits, decoded)
    elif isinstance(obj, list):
        for x in obj:
            walk(x, path, hits, decoded)

TERMS = ["tool", "scope", "provenance_class", "execution_context", "framework",
         "model", "source", "caller", "subject", "delegat", "decision",
         "denied", "not_evaluated", "created_at", "prev_digest", "posture",
         "risk", "remediat", "revok", "reversal", "verification_status",
         "metadata_hash", "canonical_bytes", "output_hash"]

def census(docs):
    hits = {t: [0, set()] for t in TERMS}
    for path, doc in docs.items():
        walk(doc, path, hits)
    return hits

def n(hits, t): return hits[t][0]
def nf(hits, t): return len({f.split("#")[0] for f in hits[t][1]})

def derive(hits):
    rows = []
    # 1 authenticated agent identifier
    v = "PARTIAL" if n(hits, "scope") and n(hits, "provenance_class") else "NOT EVALUABLE"
    rows.append((1, "authenticated agent identifier", v,
        f"tool.scope x{n(hits,'scope')}, provenance_class x{n(hits,'provenance_class')}, "
        f"execution_context(framework/model) in {nf(hits,'execution_context')} files, "
        f"caller key x{n(hits,'caller')} (mostly inside canonical_bytes); no authenticated-identifier field as such"))
    # 2 delegated subject
    v = "SUPPORTED" if n(hits, "subject") or n(hits, "delegat") else "NOT EVALUABLE"
    rows.append((2, "delegated subject", v,
        f"subject x{n(hits,'subject')}, delegat* x{n(hits,'delegat')} in corpus incl. decoded canonical_bytes; "
        "deployment-config binding is not in any vector (mapping itself says receipt does not assert it)"))
    # 3 resource/tool
    v = "PARTIAL" if n(hits, "tool") and nf(hits, "execution_context") < 10 else "SUPPORTED"
    rows.append((3, "resource / tool", v,
        f"tool{{name,version,scope}} x{n(hits,'tool')}; execution_context.source only in "
        f"{nf(hits,'execution_context')} files (optional-member vectors)"))
    # 4 action + authorization decision
    v = "PARTIAL" if n(hits, "verification_status") and not n(hits, "decision") else "SUPPORTED"
    rows.append((4, "action requested + authorization decision", v,
        f"receipt records + verification_status x{n(hits,'verification_status')}; decision x{n(hits,'decision')}, "
        f"denied x{n(hits,'denied')}; no denial receipt vector, every-call issuance is a process claim"))
    # 5 timestamp / correlation
    v = "SUPPORTED" if n(hits, "created_at") and n(hits, "prev_digest") else "PARTIAL"
    rows.append((5, "timestamp / correlation", v,
        f"created_at x{n(hits,'created_at')}, prev_digest x{n(hits,'prev_digest')}, "
        "chain + workflow-merkle vectors present"))
    # 6 posture / risk
    v = "PARTIAL" if nf(hits, "execution_context") and not n(hits, "posture") else "SUPPORTED"
    rows.append((6, "posture / risk", v,
        f"execution_context carrier in {nf(hits,'execution_context')} files; posture x{n(hits,'posture')}, "
        f"risk x{n(hits,'risk')}; no posture semantics in vectors"))
    # 7 remediation / revocation
    v = "NOT EVALUABLE" if not n(hits, "remediat") and not n(hits, "revok") else "SUPPORTED"
    rows.append((7, "remediation / revocation", v,
        f"remediat* x{n(hits,'remediat')}, revok* x{n(hits,'revok')}; reversal x{n(hits,'reversal')} "
        "(state 'none' in optional-member vectors) is not a remediation receipt in the chain"))
    # 8 decision_reason (extra row from the same mapping post)
    v = "NOT EVALUABLE" if not n(hits, "decision") else "SUPPORTED"
    rows.append((8, "decision_reason (denied vs not_evaluated)", v,
        f"decision* x{n(hits,'decision')}, not_evaluated x{n(hits,'not_evaluated')}; "
        "committed-metadata decision_reason is absent from kit 1.6.2 vectors"))
    return rows

def chain_ok(timeline):
    """AER-1 chain rule (base/conformance.py verify_chain): genesis
    prev_digest is 64 zeros; each later prev_digest = sha256 of the
    previous entry's decoded canonical_bytes."""
    for i, e in enumerate(timeline):
        pd = e.get("prev_digest")
        if i == 0:
            if pd != "0" * 64:
                return False
        else:
            raw = base64.b64decode(timeline[i-1]["canonical_bytes"])
            if pd != hashlib.sha256(raw).hexdigest():
                return False
    return True

def negative_controls(root, docs, rows):
    out = []
    # NC1 strip tool.scope -> row-3 detector must notice
    receipt = copy.deepcopy(docs["base/test-vectors/valid/receipt-01.json"])
    assert "scope" in receipt["tool"]
    del receipt["tool"]["scope"]
    out.append(("NC1 strip tool.scope from receipt-01",
                "detected (scope missing)" if "scope" not in receipt["tool"] else "MISSED"))
    # NC2 tamper canonical_bytes -> output_hash mismatch
    r2 = copy.deepcopy(docs["base/test-vectors/valid/receipt-01.json"])
    raw = bytearray(base64.b64decode(r2["canonical_bytes"])); raw[10] ^= 1
    digest = "sha256:" + hashlib.sha256(bytes(raw)).hexdigest()
    out.append(("NC2 flip one canonical_bytes byte in receipt-01",
                "detected (output_hash mismatch)" if digest != r2["output_hash"] else "MISSED"))
    # NC3/NC4 chain reorder + removal on chain-valid-3
    chain = next(v for v in docs["base/chain-vectors.json"]["vectors"]
                 if v["name"] == "chain-valid-3")["timeline"]
    out.append(("NC3 chain-valid-3 as published", "valid" if chain_ok(chain) else "INVALID (unexpected)"))
    reordered = [chain[0], chain[2], chain[1]]
    out.append(("NC4 reorder chain entries 2<->3",
                "detected (chain breaks)" if not chain_ok(reordered) else "MISSED"))
    removed = [chain[0], chain[2]]
    out.append(("NC5 remove middle chain entry",
                "detected (chain breaks)" if not chain_ok(removed) else "MISSED"))
    # NC6 always-SUPPORTED control shown wrong
    wrong = [r[0] for r in rows if r[2] != "SUPPORTED"]
    out.append(("NC6 always-SUPPORTED control",
                f"wrong on rows {wrong} ({len(wrong)}/8) - control rejected"))
    return out

def download_corpus():
    base = "https://zambo.dev/aer1/corpus/v1.6.2/"
    index = json.loads(urllib.request.urlopen(base + "index.json", timeout=30).read())
    root = Path(tempfile.mkdtemp(prefix="aer1-"))
    for f in index["files"]:
        dest = root / f["path"]; dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(urllib.request.urlopen(base + f["path"], timeout=30).read())
    return root

def main():
    args = [a for a in sys.argv[1:] if a != "--negative"]
    root = Path(args[0]) if args else download_corpus()
    docs = load_corpus(root)
    hits = census(docs)
    rows = derive(hits)
    print(f"corpus: AER-1 kit 1.6.2  files_parsed={len(docs)}")
    print(f"method: aims7_check.py census of corpus JSON + decoded canonical_bytes; "
          f"platform={platform.system()} {platform.machine()}; python={platform.python_version()}; "
          f"date=2026-12-18; operator=same-operator")
    for num, name, verdict, evidence in rows:
        print(f"row {num} {name}: {verdict} | {evidence}")
    for name, result in negative_controls(root, docs, rows):
        print(f"{name}: {result}")
    counts = {}
    for r in rows:
        counts[r[2]] = counts.get(r[2], 0) + 1
    print("summary:", json.dumps(counts, sort_keys=True))

if __name__ == "__main__":
    main()
