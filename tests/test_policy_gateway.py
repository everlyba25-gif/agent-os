"""Unit tests for fail-closed ActionPolicyGateway."""

import pytest
from src.safety.policy_gateway import (
    ActionContext,
    classify_risk,
    evaluate_action,
    is_read_only_action,
)


def test_read_only_shell_and_tools():
    assert is_read_only_action("get_user_profile") is True
    assert is_read_only_action("gmail__list_messages") is True
    assert is_read_only_action("run_command", command="ls -la") is True
    assert is_read_only_action("run_command", command="git status") is True
    assert is_read_only_action("run_command", command="git diff HEAD") is True

    # Chaining / redirects / destructive flags MUST NOT be read-only
    assert is_read_only_action("run_command", command="ls; rm -rf /") is False
    assert is_read_only_action("run_command", command="cat a.txt > b.txt") is False
    assert is_read_only_action("run_command", command="ls | sh") is False
    assert is_read_only_action("run_command", command="find . -delete") is False
    assert is_read_only_action("run_command", command="") is False


def test_classify_six_risk_categories():
    assert classify_risk("stripe__refund_charge") == "payment"
    assert classify_risk("transfer_funds") == "payment"
    assert classify_risk("update_password") == "credentials_security"
    assert classify_risk("custom_tool", {"new_password": "secret"}) == "credentials_security"
    assert classify_risk("delete_file") == "delete"
    assert classify_risk("hubspot__archive_contact") == "delete"
    assert classify_risk("unknown_tool", {}, mcp_destructive=True) == "delete"
    assert classify_risk("gmail__send_email") == "send"
    assert classify_risk("gdrive__share_file") == "share"
    assert classify_risk("blog__publish_post") == "publish"
    # Read-only or non-action words should not false-positive
    assert classify_risk("gmail__list_archived_mail") is None
    assert classify_risk("unarchive_contact") is None


def test_read_only_never_asks_even_on_every_change():
    ctx = ActionContext(tool_name="run_command", command="git status", approval_mode="manual", ask_before="every_change")
    dec = evaluate_action(ctx)
    assert dec.outcome == "allow"
    assert dec.rule == "builtin:read_only"


def test_strictest_rule_and_permission_win():
    ctx = ActionContext(
        tool_name="gmail__send_email",
        app_id="gmail",
        crew_id="c1",
        bot_id="b1",
        rules=[
            {"id": "r_allow", "scope": "bot", "scope_id": "b1", "effect": "allow", "tool_pattern": "gmail__*"},
            {"id": "r_ask", "scope": "org", "scope_id": "default", "effect": "ask", "category": "send"},
        ],
    )
    dec = evaluate_action(ctx)
    assert dec.outcome == "ask"
    assert dec.rule == "rule:org:r_ask"
    assert dec.allowed_choices == ("allow_once", "deny")

    ctx_blocked = ActionContext(
        tool_name="gmail__send_email",
        app_id="gmail",
        crew_id="c1",
        bot_id="b1",
        tool_permissions=[
            {"scope": "org", "scope_id": "default", "app_id": "gmail", "tool_name": "send_email", "level": "blocked"},
            {"scope": "bot", "scope_id": "b1", "app_id": "gmail", "tool_name": "*", "level": "always_allow"},
        ],
    )
    dec2 = evaluate_action(ctx_blocked)
    assert dec2.outcome == "deny"


def test_created_in_conversation_exception():
    ctx = ActionContext(
        tool_name="delete_file",
        target_resource_id="draft-123",
        created_artifact_ids={"draft-123"},
        approval_mode="manual",
    )
    dec = evaluate_action(ctx)
    assert dec.outcome == "allow"
    assert dec.rule == "builtin:created_in_conversation"

    # Resource NOT created in this conversation still asks
    ctx2 = ActionContext(
        tool_name="delete_file",
        target_resource_id="prod-999",
        created_artifact_ids={"draft-123"},
        approval_mode="manual",
    )
    assert evaluate_action(ctx2).outcome == "ask"


def test_one_way_safety_lock_blocks_unattended_loosening():
    ctx = ActionContext(
        tool_name="set_approval_mode",
        args={"mode": "auto"},
        initiator_kind="routine",
    )
    dec = evaluate_action(ctx)
    assert dec.outcome == "deny"
    assert dec.rule == "safety_lock:unattended_loosening"

    ctx_person = ActionContext(
        tool_name="set_approval_mode",
        args={"mode": "auto"},
        initiator_kind="person",
    )
    dec_p = evaluate_action(ctx_person)
    assert dec_p.outcome == "ask"
    assert dec_p.allowed_choices == ("allow_once", "deny")


def test_auto_mode_and_hold_caps():
    # Send is eligible for Auto mode check
    ctx_ok = ActionContext(tool_name="gmail__send_email", approval_mode="auto", auto_consecutive_holds=0)
    dec_ok = evaluate_action(ctx_ok)
    assert dec_ok.outcome == "allow"
    assert dec_ok.auto_safety_check_required is True

    # Delete always asks human even in Auto mode
    ctx_del = ActionContext(tool_name="delete_file", approval_mode="auto")
    assert evaluate_action(ctx_del).outcome == "ask"

    # 3 consecutive holds falls back to human card
    ctx_cap = ActionContext(tool_name="gmail__send_email", approval_mode="auto", auto_consecutive_holds=3)
    dec_cap = evaluate_action(ctx_cap)
    assert dec_cap.outcome == "ask"
    assert dec_cap.rule == "builtin:auto_hold_cap"


def test_simulate_writes_mode():
    ctx = ActionContext(tool_name="gmail__send_email", simulate_writes=True)
    assert evaluate_action(ctx).outcome == "simulate"

    ctx_ro = ActionContext(tool_name="gmail__list_messages", simulate_writes=True)
    assert evaluate_action(ctx_ro).outcome == "allow"


def test_fail_closed_on_malformed_rule():
    ctx = ActionContext(
        tool_name="write_file",
        rules=[{"id": "bad", "scope": "org", "scope_id": "default", "effect": "INVALID_EFFECT"}],
    )
    dec = evaluate_action(ctx)
    assert dec.outcome == "deny"
    assert dec.rule == "error:fail_closed"
