"""
Fail-Closed Action Policy Gateway (OpenBot Chat-First Control Plane)
==================================================================
Centralized action decision boundary for Team Workspace:
  1. One-way safety lock (no loosening from unattended runs)
  2. Read-only detection (with strict shell injection/chaining guards)
  3. Explicit rules & per-tool permissions (strictest wins: deny > ask > allow)
  4. 6 sensitive action categories (payment, credentials_security, delete, send, share, publish)
  5. Created-in-conversation exception for newly created scratch work
  6. Manual vs Auto approval mode (with 3-consecutive / 20-conversation hold caps)
  7. Dry-run / simulate_writes mode for Routine testing
  8. Fail-closed on any evaluation error
"""

from __future__ import annotations

import fnmatch
import logging
import re
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

logger = logging.getLogger(__name__)

RISK_CATEGORIES: Tuple[str, ...] = (
    "payment",
    "credentials_security",
    "delete",
    "send",
    "share",
    "publish",
)

# Actions that loosen security settings; never permitted unattended.
SAFETY_LOOSENING_ACTIONS: Set[str] = {
    "set_approval_mode_auto",
    "set_tool_permission_always_allow",
    "delete_approval_rule",
    "enable_proactivity",
    "disable_auto_review",
    "set_ask_before_risky",
}

_CATEGORY_VERBS: Dict[str, Set[str]] = {
    "payment": {
        "pay", "purchase", "buy", "checkout", "transfer", "payout", "withdraw",
        "charge", "refund", "invoice_pay", "run_payroll", "upgrade_plan",
        "downgrade_plan", "change_plan", "subscribe", "order_place",
    },
    "credentials_security": {
        "update_password", "change_password", "reset_password", "create_api_key",
        "rotate_key", "revoke_key", "update_2fa", "disable_2fa", "enable_2fa",
        "update_security", "update_permissions", "grant_role", "set_secret",
    },
    "delete": {
        "delete", "remove", "trash", "destroy", "erase", "purge", "wipe",
        "discard", "archive", "drop",
    },
    "send": {
        "send", "reply", "forward", "respond", "notify", "broadcast",
        "email_send", "post_message", "send_message", "schedule_send", "comment",
    },
    "share": {
        "share", "invite", "add_collaborator", "add_people", "grant_access",
        "make_public", "publish_link",
    },
    "publish": {
        "publish", "tweet", "repost", "release", "deploy", "go_live",
    },
}

_CREDENTIAL_FIELD_NAMES = {
    "password", "new_password", "old_password", "current_password",
    "api_key", "client_secret", "private_key", "two_factor", "totp_secret",
}

_READ_ONLY_TOOL_PREFIXES = (
    "get_", "list_", "read_", "search_", "fetch_", "find_",
    "describe_", "inspect_", "check_", "view_", "count_", "stat_",
    "show_", "query_", "lookup_",
)

_SAFE_SHELL_COMMANDS = {
    "ls", "cat", "head", "tail", "grep", "find", "wc", "diff",
    "stat", "du", "pwd", "echo", "which",
}

_SAFE_GIT_SUBCOMMANDS = {"status", "log", "diff", "show"}

_SHELL_META_RE = re.compile(r"[>|;&`$()]|\n|\r")

_ALL_CHOICES = ("allow_once", "allow_conversation", "always_allow_bot", "deny")
_STRICT_CHOICES = ("allow_once", "deny")

_SCOPE_ORDER = {"org": 0, "crew": 1, "bot": 2, "user": 3, "conversation": 4}


@dataclass
class ActionContext:
    tool_name: str
    args: Dict[str, Any] = field(default_factory=dict)
    app_id: str = "internal"
    crew_id: Optional[str] = None
    session_id: Optional[str] = None
    bot_id: Optional[str] = None
    actor_id: Optional[str] = "user"
    initiator_kind: str = "person"  # person | routine | goal | handoff | memory | deployment | unknown
    initiator_id: Optional[str] = None
    credential_kind: Optional[str] = "session"
    command: Optional[str] = None
    mcp_destructive: bool = False
    target_resource_id: Optional[str] = None
    created_artifact_ids: Set[str] = field(default_factory=set)
    approval_mode: str = "manual"  # manual | auto
    ask_before: str = "risky"      # risky | every_change
    auto_consecutive_holds: int = 0
    auto_conversation_holds: int = 0
    simulate_writes: bool = False
    is_safety_loosening: bool = False
    # Optional preloaded rules/permissions for fast evaluation (or unit tests)
    rules: List[Dict[str, Any]] = field(default_factory=list)
    tool_permissions: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class PolicyDecision:
    outcome: str  # allow | ask | deny | simulate
    reason: str
    rule: Optional[str] = None
    risk_category: Optional[str] = None
    allowed_choices: Tuple[str, ...] = ()
    auto_safety_check_required: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "outcome": self.outcome,
            "reason": self.reason,
            "rule": self.rule,
            "risk_category": self.risk_category,
            "allowed_choices": list(self.allowed_choices),
            "auto_safety_check_required": self.auto_safety_check_required,
        }


def _tokenize_tool_name(tool_name: str) -> List[str]:
    clean = (tool_name or "").strip().lower()
    # Strip optional app prefix like "gmail__send_email"
    if "__" in clean:
        clean = clean.split("__", 1)[1]
    return [tok for tok in re.split(r"[^a-z0-9]+", clean) if tok]


def is_read_only_action(tool_name: str, command: Optional[str] = None) -> bool:
    """Returns True only for strictly read-only tools or safe shell commands."""
    name = (tool_name or "").strip().lower()
    action_part = name.split("__", 1)[1] if "__" in name else name

    # Shell execution tools must validate command content strictly
    if action_part in ("run_command", "shell", "bash", "exec", "terminal_exec", "sandbox_exec"):
        if not command or not command.strip():
            return False
        cmd = command.strip()
        if _SHELL_META_RE.search(cmd):
            return False
        parts = cmd.split()
        head = parts[0].lower()
        if head == "git":
            return len(parts) >= 2 and parts[1].lower() in _SAFE_GIT_SUBCOMMANDS
        if head == "find" and any(flag in parts for flag in ("-exec", "-execdir", "-delete", "-ok")):
            return False
        return head in _SAFE_SHELL_COMMANDS

    # Known read-only tool prefixes (never classify delete/send/etc. as read-only)
    if action_part.startswith(_READ_ONLY_TOOL_PREFIXES):
        return True
    return False


def classify_risk(
    tool_name: str,
    args: Optional[Dict[str, Any]] = None,
    mcp_destructive: bool = False,
) -> Optional[str]:
    """
    Classifies a tool invocation into one of the 6 sensitive risk categories.
    Matches the action name/verb and field *names*, never free-text message bodies.
    """
    if mcp_destructive:
        return "delete"

    clean = (tool_name or "").strip().lower()
    action_part = clean.split("__", 1)[1] if "__" in clean else clean
    # Avoid false positives on unarchive / HTTP POST route names / spam labeling
    if action_part.startswith("unarchive") or action_part.startswith("list_") or action_part.startswith("get_"):
        return None

    tokens = _tokenize_tool_name(tool_name)
    first_verb = tokens[0] if tokens else ""

    # Check exact action phrases first
    for category, verbs in _CATEGORY_VERBS.items():
        if action_part in verbs:
            return category
        for v in verbs:
            if "_" in v and action_part.startswith(v):
                return category
        if first_verb in verbs:
            return category

    # Check sensitive credential field *names* in args (never values)
    if isinstance(args, dict):
        lower_keys = {str(k).lower() for k in args.keys()}
        if lower_keys & _CREDENTIAL_FIELD_NAMES:
            return "credentials_security"

    return None


def _matches_rule(rule: Dict[str, Any], ctx: ActionContext, risk_category: Optional[str]) -> bool:
    r_scope = str(rule.get("scope") or "").lower()
    r_scope_id = str(rule.get("scope_id") or "")

    if r_scope == "conversation" and r_scope_id != str(ctx.session_id or ""):
        return False
    if r_scope == "bot" and r_scope_id != str(ctx.bot_id or ""):
        return False
    if r_scope == "crew" and r_scope_id != str(ctx.crew_id or ""):
        return False
    if r_scope == "user" and r_scope_id != str(ctx.actor_id or ""):
        return False

    r_app = rule.get("app_id")
    if r_app and r_app != "*" and str(r_app).lower() != str(ctx.app_id).lower():
        return False

    r_cat = rule.get("category")
    if r_cat and str(r_cat).lower() != str(risk_category or "").lower():
        return False

    pattern = rule.get("tool_pattern")
    if pattern:
        pat = str(pattern).lower()
        t_full = str(ctx.tool_name).lower()
        t_short = t_full.split("__", 1)[1] if "__" in t_full else t_full
        if not (fnmatch.fnmatch(t_full, pat) or fnmatch.fnmatch(t_short, pat)):
            return False

    return True


def _resolve_tool_permission(ctx: ActionContext) -> Optional[Tuple[str, str]]:
    """Returns (strictest_level, scope_label) among matching tool_permissions."""
    matched: List[Tuple[int, str, str]] = []
    severity = {"blocked": 4, "always_ask": 3, "needs_approval": 2, "always_allow": 1}

    for perm in ctx.tool_permissions:
        if not isinstance(perm, dict):
            raise ValueError("Invalid tool_permission record")
        p_scope = str(perm.get("scope") or "").lower()
        p_scope_id = str(perm.get("scope_id") or "")
        if p_scope == "crew" and p_scope_id != str(ctx.crew_id or ""):
            continue
        if p_scope == "bot" and p_scope_id != str(ctx.bot_id or ""):
            continue
        if p_scope == "user" and p_scope_id != str(ctx.actor_id or ""):
            continue

        p_app = str(perm.get("app_id") or "*").lower()
        p_tool = str(perm.get("tool_name") or "*").lower()
        t_full = str(ctx.tool_name).lower()
        t_short = t_full.split("__", 1)[1] if "__" in t_full else t_full

        if p_app != "*" and p_app != str(ctx.app_id).lower():
            continue
        if p_tool != "*" and not (fnmatch.fnmatch(t_full, p_tool) or fnmatch.fnmatch(t_short, p_tool)):
            continue

        level = str(perm.get("level") or "needs_approval").lower()
        if level not in severity:
            raise ValueError(f"Unknown tool permission level: {level}")
        matched.append((severity[level], level, f"tool_permission:{p_scope}:{p_tool}"))

    if not matched:
        return None
    matched.sort(key=lambda x: x[0], reverse=True)
    return matched[0][1], matched[0][2]


def _resolve_rules(ctx: ActionContext, risk_category: Optional[str]) -> Optional[Tuple[str, str]]:
    """Returns (strictest_effect, rule_label) among matching approval_rules."""
    severity = {"deny": 3, "ask": 2, "allow": 1}
    matched: List[Tuple[int, str, str]] = []

    for rule in ctx.rules:
        if not isinstance(rule, dict):
            raise ValueError("Invalid approval_rule record")
        if not _matches_rule(rule, ctx, risk_category):
            continue
        eff = str(rule.get("effect") or "").lower()
        if eff not in severity:
            raise ValueError(f"Unknown rule effect: {eff}")
        rid = str(rule.get("id") or rule.get("scope") or "rule")
        matched.append((severity[eff], eff, f"rule:{rule.get('scope')}:{rid}"))

    if not matched:
        return None
    matched.sort(key=lambda x: x[0], reverse=True)
    return matched[0][1], matched[0][2]


def _is_loosening_action(ctx: ActionContext) -> bool:
    if ctx.is_safety_loosening:
        return True
    name = (ctx.tool_name or "").strip().lower()
    if name in SAFETY_LOOSENING_ACTIONS:
        return True
    if name == "set_approval_mode" and str(ctx.args.get("mode", "")).lower() == "auto":
        return True
    if name == "set_tool_permission" and str(ctx.args.get("level", "")).lower() == "always_allow":
        return True
    return False


def evaluate_action(ctx: ActionContext) -> PolicyDecision:
    """
    Evaluates an action context and returns a fail-closed PolicyDecision.
    Any internal evaluation error strictly returns outcome='deny'.
    """
    try:
        # 0. One-way safety lock for config-loosening actions
        if _is_loosening_action(ctx):
            if ctx.initiator_kind != "person":
                return PolicyDecision(
                    outcome="deny",
                    reason="Safety-loosening changes are forbidden in unattended runs.",
                    rule="safety_lock:unattended_loosening",
                    risk_category="credentials_security",
                )
            return PolicyDecision(
                outcome="ask",
                reason="This change loosens safety settings and requires explicit confirmation.",
                rule="safety_lock:loosening_confirm",
                risk_category="credentials_security",
                allowed_choices=_STRICT_CHOICES,
            )

        read_only = is_read_only_action(ctx.tool_name, command=ctx.command)
        risk = None if read_only else classify_risk(
            ctx.tool_name, ctx.args, mcp_destructive=ctx.mcp_destructive
        )

        # 1. Explicit tool permissions (strictest wins)
        perm_res = _resolve_tool_permission(ctx)
        if perm_res:
            p_level, p_rule = perm_res
            if p_level == "blocked":
                return PolicyDecision(
                    outcome="deny",
                    reason=f"Tool '{ctx.tool_name}' is blocked by policy.",
                    rule=p_rule,
                    risk_category=risk,
                )
            if p_level == "always_ask":
                return PolicyDecision(
                    outcome="simulate" if ctx.simulate_writes and not read_only else "ask",
                    reason=f"Tool '{ctx.tool_name}' is configured to always ask.",
                    rule=p_rule,
                    risk_category=risk,
                    allowed_choices=_STRICT_CHOICES,
                )
            if p_level == "always_allow":
                # Note: explicit always_allow never bypasses delete/share/pay/credentials_security
                if risk not in ("payment", "credentials_security", "delete", "share"):
                    return PolicyDecision(
                        outcome="simulate" if ctx.simulate_writes and not read_only else "allow",
                        reason=f"Tool '{ctx.tool_name}' is always allowed.",
                        rule=p_rule,
                        risk_category=risk,
                    )

        # 2. Explicit approval rules (strictest wins)
        rule_res = _resolve_rules(ctx, risk)
        if rule_res:
            eff, r_label = rule_res
            if eff == "deny":
                return PolicyDecision(
                    outcome="deny",
                    reason="Action denied by explicit approval rule.",
                    rule=r_label,
                    risk_category=risk,
                )
            if eff == "ask":
                return PolicyDecision(
                    outcome="simulate" if ctx.simulate_writes and not read_only else "ask",
                    reason="Action requires approval per explicit rule.",
                    rule=r_label,
                    risk_category=risk,
                    allowed_choices=_STRICT_CHOICES,
                )

        # 3. Read-only actions never ask
        if read_only:
            return PolicyDecision(
                outcome="allow",
                reason="Read-only action.",
                rule="builtin:read_only",
                risk_category=None,
            )

        # 4. Dry-run / Simulate writes for routine testing
        if ctx.simulate_writes:
            return PolicyDecision(
                outcome="simulate",
                reason="Write simulated during routine test run.",
                rule="builtin:simulate_writes",
                risk_category=risk,
            )

        # 5. Created-in-conversation exception for newly created scratch work
        if (
            ctx.target_resource_id
            and ctx.target_resource_id in ctx.created_artifact_ids
            and risk in (None, "delete")
        ):
            return PolicyDecision(
                outcome="allow",
                reason="Resource was created by this Bot in the current conversation.",
                rule="builtin:created_in_conversation",
                risk_category=risk,
            )

        # 6. Sensitive risk categories
        if risk is not None:
            # If user explicitly allowed this exact category/tool in rules (not org-blocked)
            if rule_res and rule_res[0] == "allow":
                return PolicyDecision(
                    outcome="allow",
                    reason="Allowed by explicit rule.",
                    rule=rule_res[1],
                    risk_category=risk,
                )

            # High-impact categories always ask human directly even in Auto mode
            always_human = risk in ("payment", "credentials_security", "delete", "share")
            if ctx.approval_mode == "auto" and not always_human:
                if ctx.auto_consecutive_holds >= 3 or ctx.auto_conversation_holds >= 20:
                    return PolicyDecision(
                        outcome="ask",
                        reason="Auto mode paused after reaching hold limit; asking for confirmation.",
                        rule="builtin:auto_hold_cap",
                        risk_category=risk,
                        allowed_choices=_ALL_CHOICES,
                    )
                return PolicyDecision(
                    outcome="allow",
                    reason="Eligible for Auto mode safety check.",
                    rule=f"builtin:auto_check:{risk}",
                    risk_category=risk,
                    auto_safety_check_required=True,
                )

            return PolicyDecision(
                outcome="ask",
                reason=f"Action belongs to sensitive category '{risk}'.",
                rule=f"builtin:risk:{risk}",
                risk_category=risk,
                allowed_choices=_ALL_CHOICES if ctx.initiator_kind == "person" else _STRICT_CHOICES,
            )

        # 7. Ordinary writes follow ask_before & approval_mode
        if ctx.ask_before == "every_change":
            if ctx.approval_mode == "auto" and ctx.auto_consecutive_holds < 3 and ctx.auto_conversation_holds < 20:
                return PolicyDecision(
                    outcome="allow",
                    reason="Ordinary change eligible for Auto mode safety check.",
                    rule="builtin:auto_check:ordinary_change",
                    risk_category=None,
                    auto_safety_check_required=True,
                )
            return PolicyDecision(
                outcome="ask",
                reason="Ask before is set to every change.",
                rule="builtin:ask_before:every_change",
                risk_category=None,
                allowed_choices=_ALL_CHOICES,
            )

        return PolicyDecision(
            outcome="allow",
            reason="Ordinary change allowed under 'risky' ask_before setting.",
            rule="builtin:ordinary_change",
            risk_category=None,
        )
    except Exception as exc:
        logger.error(f"[ActionPolicyGateway] Fail-closed due to evaluation error: {exc}")
        return PolicyDecision(
            outcome="deny",
            reason="Action refused (fail-closed) due to policy evaluation error.",
            rule="error:fail_closed",
            risk_category="credentials_security",
        )


def load_policy_snapshot(
    conn: Any,
    crew_id: Optional[str] = None,
    bot_id: Optional[str] = None,
    session_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Loads active approval_policy, approval_rules, and tool_permissions from DB."""
    cursor = conn.cursor()
    mode, ask_before = "manual", "risky"
    for scope, scope_id in (("org", "default"), ("crew", crew_id or ""), ("bot", bot_id or "")):
        if not scope_id:
            continue
        row = cursor.execute(
            "SELECT mode, ask_before FROM approval_policies WHERE scope = ? AND scope_id = ?",
            (scope, scope_id),
        ).fetchone()
        if row:
            mode, ask_before = row[0], row[1]

    rules_rows = cursor.execute(
        """
        SELECT id, scope, scope_id, effect, category, tool_pattern, app_id
        FROM approval_rules
        WHERE (expires_at IS NULL OR expires_at > CURRENT_TIMESTAMP)
          AND (
              (scope = 'org' AND scope_id = 'default')
              OR (scope = 'crew' AND scope_id = ?)
              OR (scope = 'bot' AND scope_id = ?)
              OR (scope = 'conversation' AND scope_id = ?)
          )
        """,
        (crew_id or "", bot_id or "", session_id or ""),
    ).fetchall()
    rules = [
        {
            "id": r[0], "scope": r[1], "scope_id": r[2], "effect": r[3],
            "category": r[4], "tool_pattern": r[5], "app_id": r[6],
        }
        for r in rules_rows
    ]

    perms_rows = cursor.execute(
        """
        SELECT scope, scope_id, app_id, tool_name, level
        FROM tool_permissions
        WHERE (scope = 'org' AND scope_id = 'default')
           OR (scope = 'crew' AND scope_id = ?)
           OR (scope = 'bot' AND scope_id = ?)
        """,
        (crew_id or "", bot_id or ""),
    ).fetchall()
    perms = [
        {"scope": r[0], "scope_id": r[1], "app_id": r[2], "tool_name": r[3], "level": r[4]}
        for r in perms_rows
    ]

    return {"mode": mode, "ask_before": ask_before, "rules": rules, "tool_permissions": perms}
