"""Unit tests for DeferredToolRegistry (search_tools / call_found_tool)."""

from src.agents.deferred_tools import DeferredToolRegistry, RegisteredTool


def _make_registry(total: int = 35) -> DeferredToolRegistry:
    reg = DeferredToolRegistry(threshold=30)
    reg.register(RegisteredTool(name="read_file", description="Read a workspace file", is_core=True))
    reg.register(
        RegisteredTool(
            name="shopify__refund_order",
            description="Issue a refund for a Shopify order",
            app_id="shopify",
            handler=lambda args: {"refunded": args.get("order_id")},
        )
    )
    reg.register(
        RegisteredTool(
            name="gmail__list_messages",
            description="List emails from Gmail inbox",
            app_id="gmail",
            handler=lambda args: {"messages": []},
        )
    )
    for i in range(total - 3):
        reg.register(RegisteredTool(name=f"crm__action_{i}", description=f"CRM helper action {i}", app_id="crm"))
    return reg


def test_defers_above_threshold():
    reg = _make_registry(35)
    assert reg.should_defer() is True
    offered, deferred = reg.get_initial_tools()
    offered_names = {t["name"] for t in offered}
    assert "search_tools" in offered_names
    assert "call_found_tool" in offered_names
    assert "read_file" in offered_names
    assert "shopify__refund_order" in deferred
    assert "gmail__list_messages" in deferred


def test_search_and_select():
    reg = _make_registry(35)
    hits = reg.search_tools("refund shopify")
    assert len(hits) >= 1
    assert hits[0]["name"] == "shopify__refund_order"

    sel = reg.search_tools("select:gmail__list_messages,shopify__refund_order")
    assert [s["name"] for s in sel] == ["gmail__list_messages", "shopify__refund_order"]


def test_call_found_tool_enforces_policy_gateway():
    reg = _make_registry(35)
    # Refund is a 'payment' risk category -> MUST ask under manual mode (handler NOT called)
    res_pay = reg.call_found_tool("shopify__refund_order", {"order_id": "O-1"}, approval_mode="manual")
    assert res_pay["status"] == "ask"
    assert res_pay["result"] is None

    # Read-only deferred tool succeeds immediately
    res_read = reg.call_found_tool("gmail__list_messages", {}, approval_mode="manual")
    assert res_read["status"] == "ok"
    assert res_read["result"] == {"messages": []}
