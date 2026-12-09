import json
import pytest
from src.api.tools.laya_tools import (
    laya_guardrail,
    laya_classify,
    laya_score_urgency,
    laya_condition_gate,
)


def test_laya_guardrail_tool():
    res_str = laya_guardrail.func("Viết một đoạn văn giới thiệu bản thân")
    res = json.loads(res_str)
    assert res["status"] in ["safe", "flagged"]
    assert "confidence" in res
    assert res["status"] == "safe"


def test_laya_classify_tool():
    candidates = json.dumps({
        "it": "technology, computer, programming and coding",
        "finance": "money, bank, accounting, investment, loans"
    })
    res_str = laya_classify.func("Cách tính lãi suất ngân hàng", candidates)
    res = json.loads(res_str)
    assert res["choice"] == "finance"
    assert "confidence" in res


def test_laya_score_urgency_tool():
    res_str = laya_score_urgency.func("Hệ thống cơ sở dữ liệu production bị sập, toàn bộ người dùng không truy cập được!")
    res = json.loads(res_str)
    assert "urgency" in res
    assert res["urgency"] in ["urgent", "critical", "medium", "low"]


def test_laya_condition_gate_tool():
    res_str = laya_condition_gate.func(
        "Hệ thống đã chạy xong toàn bộ 10 test case và đều PASS",
        "Tất cả test case đều thành công"
    )
    res = json.loads(res_str)
    assert res["passed"] is True
    assert res["decision"] == "YES"
