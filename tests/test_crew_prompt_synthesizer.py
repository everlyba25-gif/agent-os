import pytest
from fastapi.testclient import TestClient
from src.agents.collaboration.crew_synthesizer import synthesize_crew_and_bots
from src.api.main import app

def test_synthesize_from_structured_bot_template():
    raw_prompt = """
    Tạo đội ngũ phát triển sản phẩm SaaS mới.
    
    Create a new Bot called "Payment Hunter".
    Its one job: Rà soát các giao dịch thanh toán Stripe bất thường và đối soát hóa đơn VAT.

    Description: Phụ trách toàn bộ webhook thanh toán và đối soát giao dịch; tuyệt đối không tự ý hoàn tiền khi chưa có lệnh.

    Access: stripe_api, read_file, write_file, web_search. Don't give it access to anything else.

    Approval rule: always ask me before sending, buying, posting, deleting or submitting anything.

    Remember: Doanh nghiệp chỉ dùng tiền tệ VND và USD. Khách hàng VIP được miễn phí chuyển khoản.

    When it's created, run the job once with me watching. Then save the method as a skill called "payment_hunter_skill".
    """
    result = synthesize_crew_and_bots(raw_prompt)
    assert result["status"] == "success"
    assert "crew" in result
    assert "bots" in result
    assert len(result["bots"]) == 1
    
    bot = result["bots"][0]
    assert bot["name"] == "Payment Hunter"
    assert "Stripe" in bot["one_job"] or "thanh toán" in bot["one_job"]
    assert "read_file" in bot["access"]
    assert "write_file" in bot["access"]
    assert bot["require_human_approval"] is True
    assert "QUY TẮC VẬN HÀNH BẤT BIẾN" in bot["soul_markdown"] or "HOUSE RULES" in bot["soul_markdown"]
    assert bot["skill"] == "payment_hunter_skill"

def test_synthesize_from_multi_bot_markdown():
    raw_prompt = """
    # Squad Tăng Trưởng B2B
    Mục tiêu: Tìm kiếm khách hàng tiềm năng và gửi đề xuất hợp tác.
    
    Create a new Bot called "Lead Prospector".
    Its one job: Cào dữ liệu doanh nghiệp từ web và lập danh sách 50 khách hàng tiềm năng.
    Description: Sở hữu danh sách leads; không tự ý gửi email.
    Access: web_search, read_file, write_file.
    Approval rule: Hỏi tôi trước khi xuất file.
    Remember: Ưu tiên ngành Logistics.
    
    Create a new Bot called "Email Drafter".
    Its one job: Soạn email chào hàng cá nhân hóa cho từng lead.
    Description: Viết thư nháp; không gửi email thật.
    Access: read_file, write_file.
    Approval rule: Luôn trình duyệt trước khi gửi.
    Remember: Tone giọng lịch sự, chuyên nghiệp.
    """
    result = synthesize_crew_and_bots(raw_prompt)
    assert result["status"] == "success"
    assert len(result["bots"]) == 2
    names = [b["name"] for b in result["bots"]]
    assert "Lead Prospector" in names
    assert "Email Drafter" in names
    assert result["crew"]["domain_type"] == "SALES_OUTBOUND"

def test_synthesize_from_freeform_vietnamese_text():
    raw_prompt = "Tôi muốn lập một đội ngũ kế toán gồm 1 bot chuyên đọc hóa đơn PDF và 1 bot lập báo cáo doanh thu Excel hàng tháng."
    result = synthesize_crew_and_bots(raw_prompt)
    assert result["status"] == "success"
    assert len(result["bots"]) >= 2
    assert result["crew"]["domain_type"] == "FINANCE_ACCOUNTING"

def test_api_synthesize_endpoint():
    client = TestClient(app)
    response = client.post("/api/v1/crews/synthesize-from-prompt", json={
        "prompt": "Create a new Bot called \"Security Guard\". Its one job: Audit source code for vulnerabilities."
    })
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert len(data["bots"]) == 1
    assert data["bots"][0]["name"] == "Security Guard"

    err_res = client.post("/api/v1/crews/synthesize-from-prompt", json={"prompt": "abc"})
    assert err_res.status_code == 400


