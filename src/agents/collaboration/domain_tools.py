from __future__ import annotations
import io
import csv
import re
from typing import List, Dict, Any, Optional
from langchain.tools import tool

# 1. FINANCE & RECONCILIATION
def parse_reconciliation_csv(csv_content: str) -> Dict[str, Any]:
    """Parses a bank/client reconciliation CSV table, calculates sums and flags discrepancies."""
    reader = csv.DictReader(io.StringIO(csv_content.strip()))
    total_receivable = 0.0
    total_received = 0.0
    flagged_rows = []
    rows = []

    for row in reader:
        # Find receivable and received keys flexibly
        rec_key = next((k for k in row.keys() if 'phải thu' in k.lower() or 'receivable' in k.lower()), None)
        got_key = next((k for k in row.keys() if 'thực nhận' in k.lower() or 'received' in k.lower() or 'thực thu' in k.lower()), None)

        val_rec = float(re.sub(r'[^0-9.]', '', str(row.get(rec_key, 0))) or 0)
        val_got = float(re.sub(r'[^0-9.]', '', str(row.get(got_key, 0))) or 0)

        total_receivable += val_rec
        total_received += val_got

        diff = val_rec - val_got
        row_dict = dict(row)
        row_dict['chênh_lệch'] = diff

        if abs(diff) > 0.01:
            flagged_rows.append(row_dict)
        rows.append(row_dict)

    return {
        "total_receivable": total_receivable,
        "total_received": total_received,
        "total_discrepancy": total_receivable - total_received,
        "total_records": len(rows),
        "flagged_rows": flagged_rows,
        "rows": rows
    }

@tool
def tool_parse_reconciliation(csv_content: str) -> str:
    """Công cụ phân tích và đối soát công nợ từ file CSV."""
    import json
    return json.dumps(parse_reconciliation_csv(csv_content), ensure_ascii=False, indent=2)

# 2. HR & SCORECARD
def calculate_candidate_scorecard(candidate_name: str, criteria: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Calculates weighted scorecard for interview candidates."""
    total_weighted_score = 0.0
    total_weight = 0.0

    scored_criteria = []
    for c in criteria:
        weight = float(c.get('weight', 1.0))
        score = float(c.get('score', 0.0))
        total_weight += weight
        weighted = weight * score
        total_weighted_score += weighted
        scored_criteria.append({
            "criterion": c.get('criterion', ''),
            "weight": weight,
            "score": score,
            "weighted_score": weighted
        })

    final_score = total_weighted_score / total_weight if total_weight > 0 else 0.0

    if final_score >= 8.5:
        recommendation = "OFFER"
    elif final_score >= 7.0:
        recommendation = "STRONG_HIRE"
    elif final_score >= 5.5:
        recommendation = "CONSIDER"
    else:
        recommendation = "REJECT"

    return {
        "candidate_name": candidate_name,
        "final_weighted_score": round(final_score, 2),
        "recommendation": recommendation,
        "details": scored_criteria
    }

@tool
def tool_calculate_candidate_score(candidate_name: str, criteria_json: str) -> str:
    """Công cụ tính điểm phỏng vấn ứng viên theo ma trận trọng số %."""
    import json
    criteria = json.loads(criteria_json)
    return json.dumps(calculate_candidate_scorecard(candidate_name, criteria), ensure_ascii=False, indent=2)

# 3. SALES & QUOTATION PRICING
def calculate_quotation_pricing(
    items: List[Dict[str, Any]],
    discount_percent: float = 0.0,
    vat_percent: float = 10.0
) -> Dict[str, Any]:
    """Calculates B2B quotation pricing including subtotal, discount, VAT, and grand total."""
    subtotal = 0.0
    calculated_items = []

    for it in items:
        price = float(it.get('unit_price', 0))
        qty = float(it.get('quantity', 1))
        line_total = price * qty
        subtotal += line_total
        calculated_items.append({
            "service": it.get('service', ''),
            "unit_price": price,
            "quantity": qty,
            "line_total": line_total
        })

    discount_amount = subtotal * (discount_percent / 100.0)
    total_before_vat = subtotal - discount_amount
    vat_amount = total_before_vat * (vat_percent / 100.0)
    grand_total = total_before_vat + vat_amount

    return {
        "subtotal": subtotal,
        "discount_percent": discount_percent,
        "discount_amount": discount_amount,
        "total_before_vat": total_before_vat,
        "vat_percent": vat_percent,
        "vat_amount": vat_amount,
        "grand_total": grand_total,
        "items": calculated_items
    }

@tool
def tool_calculate_quotation(items_json: str, discount_percent: float = 0.0) -> str:
    """Công cụ lập bảng báo giá B2B tự động tính chiết khấu và thuế VAT."""
    import json
    items = json.loads(items_json)
    return json.dumps(calculate_quotation_pricing(items, discount_percent), ensure_ascii=False, indent=2)

# 4. WRITING & CONTENT STATISTICS
def analyze_writing_statistics(text: str) -> Dict[str, Any]:
    """Analyzes text statistics for book writers and content creators."""
    words = [w for w in re.findall(r'\w+', text) if w.strip()]
    word_count = len(words)
    char_count = len(text)
    paragraphs = [p for p in text.splitlines() if p.strip()]

    # Standard reading speed ~ 200 words per minute for Vietnamese
    reading_minutes = round(word_count / 200.0, 2)

    return {
        "word_count": word_count,
        "character_count": char_count,
        "paragraph_count": len(paragraphs),
        "estimated_reading_minutes": reading_minutes
    }

@tool
def tool_analyze_writing(text: str) -> str:
    """Công cụ đếm từ và phân tích thời gian đọc bản thảo sách/nội dung."""
    import json
    return json.dumps(analyze_writing_statistics(text), ensure_ascii=False, indent=2)
