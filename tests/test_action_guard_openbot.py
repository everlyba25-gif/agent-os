"""Unit tests for OpenBot-style LoopDetector, Pre-send Grounding Check, and Continuation Check."""

from src.agents.grounding_check import (
    LoopDetector,
    check_pre_send_grounding,
    check_unattended_continuation,
)
from src.agents.action_guard import verify_runtime_guardrails


def test_loop_detector_warns_then_stops():
    det = LoopDetector(warn_at=2, stop_at=3)
    r1 = det.record("search_web", {"q": "openbot"}, {"hits": []})
    r2 = det.record("search_web", {"q": "openbot"}, {"hits": []})
    r3 = det.record("search_web", {"q": "openbot"}, {"hits": []})

    assert r1.status == "ok"
    assert r2.status == "warning"
    assert r3.status == "stop"

    # Different result resets progress (different fingerprint)
    r4 = det.record("search_web", {"q": "openbot"}, {"hits": ["new result"]})
    assert r4.status == "ok"


def test_pre_send_grounding_check_catches_fabricated_items():
    sources = [
        "Email from alice@acme.com regarding invoice #123 for $1,250.00.",
        "Reference docs: https://docs.acme.com/billing",
    ]

    ok = check_pre_send_grounding(
        "Hi alice@acme.com, please review $1,250.00 at https://docs.acme.com/billing.",
        sources,
    )
    assert ok.passed is True
    assert ok.status == "ok"

    bad = check_pre_send_grounding(
        "Send $9,999.00 to fake@evil.com via https://phishing.example.com/pay",
        sources,
    )
    assert bad.passed is False
    assert bad.status == "held_for_check"
    assert "https://phishing.example.com/pay" in bad.ungrounded_urls
    assert "fake@evil.com" in bad.ungrounded_emails
    assert len(bad.ungrounded_amounts) == 1


def test_unattended_continuation_check():
    nudge, msg = check_unattended_continuation(
        "Tôi sẽ kiểm tra tiếp file cấu hình ở bước sau.",
        steps_count=0,
        initiator_kind="routine",
        nudges_sent=0,
    )
    assert nudge is True
    assert "tool" in msg.lower()

    # Person turns do NOT get auto-nudged
    nudge_p, _ = check_unattended_continuation(
        "Tôi sẽ kiểm tra tiếp file cấu hình ở bước sau.",
        steps_count=0,
        initiator_kind="person",
        nudges_sent=0,
    )
    assert nudge_p is False

    # Respect max_nudges=2
    nudge_cap, _ = check_unattended_continuation(
        "Tôi sẽ kiểm tra tiếp",
        steps_count=0,
        initiator_kind="routine",
        nudges_sent=2,
    )
    assert nudge_cap is False


def test_verify_runtime_guardrails_integration():
    rep = verify_runtime_guardrails(
        "Forwarding $500 to bob@fake.org",
        steps=[],
        check_outbound=True,
        sources=["Only alice@real.org is approved."],
    )
    assert rep.is_valid is False
    assert rep.violation_type == "HELD_FOR_CHECK"
