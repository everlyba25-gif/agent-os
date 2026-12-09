from __future__ import annotations
import pytest
from src.agents.collaboration.domain_tools import (
    parse_reconciliation_csv,
    calculate_candidate_scorecard,
    calculate_quotation_pricing,
    analyze_writing_statistics
)

def test_parse_reconciliation_csv():
    csv_data = """Mã KH,Tên KH,Phải thu,Thực nhận
KH01,Công ty Alpha,50000000,50000000
KH02,Công ty Beta,30000000,25000000
KH03,Công ty Gamma,20000000,20000000"""
    res = parse_reconciliation_csv(csv_data)
    assert res["total_receivable"] == 100000000
    assert res["total_received"] == 95000000
    assert res["total_discrepancy"] == 5000000
    assert len(res["flagged_rows"]) == 1
    assert res["flagged_rows"][0]["Mã KH"] == "KH02"

def test_calculate_candidate_scorecard():
    criteria = [
        {"criterion": "Kinh nghiệm chuyên môn", "weight": 0.4, "score": 9.0},
        {"criterion": "Kỹ năng giao tiếp", "weight": 0.3, "score": 8.0},
        {"criterion": "Thái độ & Văn hóa", "weight": 0.3, "score": 8.5}
    ]
    res = calculate_candidate_scorecard(candidate_name="Nguyễn Văn A", criteria=criteria)
    assert pytest.approx(res["final_weighted_score"], 0.01) == 8.55
    assert res["recommendation"] in ["OFFER", "STRONG_HIRE", "CONSIDER"]

def test_calculate_quotation_pricing():
    items = [
        {"service": "Gói Triển khai Phần mềm AI", "unit_price": 100000000, "quantity": 1},
        {"service": "Bảo trì & Hỗ trợ 12 tháng", "unit_price": 20000000, "quantity": 1}
    ]
    res = calculate_quotation_pricing(items=items, discount_percent=10.0)
    assert res["subtotal"] == 120000000
    assert res["discount_amount"] == 12000000
    assert res["total_before_vat"] == 108000000
    assert res["vat_amount"] == 10800000
    assert res["grand_total"] == 118800000

def test_analyze_writing_statistics():
    text = "Chương 1: Bình minh trên cao nguyên. Mặt trời vừa ló rạng qua màn sương sớm."
    res = analyze_writing_statistics(text)
    assert res["word_count"] > 5
    assert res["estimated_reading_minutes"] >= 0.05
