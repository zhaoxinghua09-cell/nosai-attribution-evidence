#!/usr/bin/env python3
"""Outside rerun of trusthandoff 0.4.0 (PyPI): identity binding on the default path.

Run:  pip install trusthandoff==0.4.0 && python3 trusthandoff_identity_check.py
Expected last line: trusthandoff-identity: 9/9

Each case asserts the behaviour observed on 2026-12-17 (Linux x86_64,
Python 3.12.3, same-operator). Cases marked GAP assert the current
accepting behaviour, so a fix will turn exactly those cases red.
"""
import base64
import hashlib
import json
import sys
from datetime import datetime, timedelta, timezone

# Local rerun convenience only; harmless when the package is installed.
sys.path.insert(0, "/home/hatch/workspace/.pylibs")

from trusthandoff import (  # noqa: E402
    AgentIdentity,
    AgentRegistry,
    DelegationChain,
    DelegationEnvelope,
    Permissions,
    SignedTaskPacket,
    TrustHandoffMiddleware,
    sign_packet,
    verify_packet,
)
from trusthandoff.wire import envelope_from_json  # noqa: E402


def derived_id(public_key_pem: str) -> str:
    digest = hashlib.sha256(public_key_pem.encode("utf-8")).digest()
    return "agent:" + base64.b64encode(digest).decode("utf-8")[:16]


def make_packet(sender, claimed_from, packet_id, nonce):
    now = datetime.now(timezone.utc)
    return SignedTaskPacket(
        packet_id=packet_id,
        task_id="t1",
        from_agent=claimed_from,
        to_agent="agent:researcher",
        issued_at=now,
        expires_at=now + timedelta(minutes=10),
        nonce=nonce,
        intent="read",
        permissions=Permissions(allowed_actions=["read"]),
        signature_algo="Ed25519",
        signature="",
        public_key=sender.public_key_pem,
    )


def envelope(packet):
    return DelegationEnvelope(
        packet=packet,
        chain=DelegationChain(packet_ids=[packet.packet_id], agents=[packet.from_agent]),
    )


def main() -> int:
    victim = AgentIdentity.generate()
    attacker = AgentIdentity.generate()
    registry = AgentRegistry()
    registry.register(victim.agent_id, victim.public_key_pem)

    legit = sign_packet(make_packet(victim, victim.agent_id, "pk-1", "n1"), victim)
    # Attacker signs with the attacker's own key, claiming the victim's id.
    forged = sign_packet(make_packet(attacker, victim.agent_id, "pk-2", "n2"), attacker)

    cases = []

    def case(name, got, want):
        cases.append((name, got, want, got == want))

    case("legit verify_packet", verify_packet(legit), True)
    case("legit verify_packet with registry", verify_packet(legit, registry=registry), True)

    tampered = SignedTaskPacket.model_validate(
        {**legit.model_dump(mode="json"), "intent": "write"}
    )
    case("tampered intent verify_packet", verify_packet(tampered), False)

    case("derived id of victim key equals victim id",
         derived_id(victim.public_key_pem) == victim.agent_id, True)
    case("derived id of attacker key differs from claimed id",
         derived_id(attacker.public_key_pem) == victim.agent_id, False)

    case("GAP substituted key, verify_packet no registry", verify_packet(forged), True)
    try:
        verify_packet(forged, registry=registry)
        substituted_registry = "accepted"
    except Exception as exc:  # PublicKeyMismatchError expected
        substituted_registry = type(exc).__name__
    case("substituted key, verify_packet with registry", substituted_registry, "PublicKeyMismatchError")

    mw = TrustHandoffMiddleware(max_depth=5)
    case("GAP substituted key, default middleware", mw.handle(envelope(forged)).decision, "ACCEPT")

    mw2 = TrustHandoffMiddleware(max_depth=5)
    first = mw2.handle(envelope(legit)).decision
    replay = mw2.handle(envelope(legit))
    case("legit middleware accept then replay reject",
         (first, replay.decision, replay.reason), ("ACCEPT", "REJECT", "Replay detected"))

    # Duplicate JSON keys at the wire boundary: last value wins, no error.
    raw = json.dumps(envelope(legit).model_dump(mode="json"))
    raw_dup = raw.replace('"packet_id": "pk-1"', '"packet_id": "pk-OTHER", "packet_id": "pk-1"', 1)
    parsed = envelope_from_json(raw_dup)
    dup_ok = parsed.packet.packet_id == "pk-1"  # silently took the last value
    print(f"note duplicate-key envelope_from_json silently last-wins: {dup_ok}")

    passed = 0
    for name, got, want, ok in cases:
        passed += ok
        print(f"{'PASS' if ok else 'FAIL'} {name}: got={got!r} want={want!r}")
    print(f"trusthandoff-identity: {passed}/{len(cases)}")
    return 0 if passed == len(cases) else 1


if __name__ == "__main__":
    raise SystemExit(main())
