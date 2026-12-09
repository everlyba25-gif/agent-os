# AI Company: Grok Bot Architecture Standardization Guide

## 1. Tổng Quan Kiến Trúc 4 Cột Trụ (4-Pillar Blueprint)

Hệ thống AI Company trong `agent-os` được chuẩn hóa theo mô hình kiến trúc của Grok Bot (xAI), giải quyết triệt để vấn đề "role creep" (nhân sự làm trái vai trò), suy thoái ngữ cảnh bộ nhớ (dirty conversational context), và thiếu tính tự chủ (autonomy).

```mermaid
graph TD
    subgraph Blueprint ["Kiến Trúc 4 Cột Trụ Của AI Employee"]
        P1["1. Ký Ức & Ranh Giới (Memories & Role Boundaries)<br/>• Nhiệm vụ bắt buộc (Core Responsibilities)<br/>• Ranh giới cấm tuyệt đối (Strict Non-Goals)<br/>• File trạng thái nguồn sự thật (Working State Files)"]
        P2["2. Kỹ Năng & Quy Trình SOPs (Modular Skills)<br/>• Playbooks chuyên môn hóa<br/>• Chứng chỉ SOP kích hoạt theo yêu cầu"]
        P3["3. Lịch Trình Tự Động Độc Lập (Autonomous Routines)<br/>• Cron jobs định kỳ độc lập<br/>• Tự chủ quét tin, đồng bộ tiến độ, audit bảo mật"]
        P4["4. Phân Quyền & Công Cụ (Tool Containment)<br/>• Scoped Tools theo vai trò<br/>• Gated approval cho các hành động rủi ro"]
    end
```

---

## 2. Danh Mục 14 Bot Templates Doanh Nghiệp (Enterprise Bot Marketplace)

Hệ thống tích hợp sẵn 14 mẫu nhân sự chuyên môn hóa cao cấp thuộc 9 phòng ban doanh nghiệp:

| Phòng Ban | Template ID | Tên Nhân Sự | Nhiệm Vụ Cốt Lõi | Ranh Giới Cấm Tuyệt Đối (Non-Goals) |
|---|---|---|---|---|
| **Management** | `projects_manager` | Projects Manager | Theo dõi Kanban, gán task cho specialist, phát hiện blockers | **KHÔNG BAO GIỜ** tự viết code, thiết kế màn hình hay sáng tác content |
| **Research & Intel** | `cooper_intel` | Cooper Intelligence | Quét tech news, VC funding, AI feeds (Routine 08:00 AM) | Không xuất bản bài viết công khai, không sửa code |
| **Content** | `writing_bot` | Writing Bot | Soạn thảo, chuốt văn, bảo toàn sự thật & giọng điệu | **KHÔNG BAO GIỜ** bịa đặt sự thật mới, không tự ý publish |
| **Content** | `seo_aeo_desk` | SEO & AEO Desk | Nghiên cứu keyword, lập dàn ý cho Google & AI Engines | Không viết bài hoàn chỉnh, không tự publish lên CMS |
| **Content** | `stills_clips_desk` | Stills & Clips Desk | Xử lý ảnh, video, tạo thumbnail, metadata & alt text | Không quản lý ngân sách quảng cáo, không post trực tiếp |
| **Sales & GTM** | `outbound_prospecting` | Outbound PG | Nghiên cứu doanh nghiệp B2B, soạn thảo email outreach | **KHÔNG BAO GIỜ** tự gửi email khi chưa có duyệt của con người |
| **Sales & GTM** | `gtm_loop_closer` | GTM Loop Closer | Rà soát cam kết bị tồn đọng, theo dõi follow-up khách hàng | Không đánh dấu hoàn thành nếu thiếu bằng chứng nghiệm thu |
| **Engineering** | `engineer_supervisor` | Engineer Supervisor | Giám sát PR, chạy CI/CD sanity checks, điều phối review | **KHÔNG BAO GIỜ** tự merge vào default branch khi chưa duyệt |
| **Engineering** | `senior_developer` | Senior Developer | Inner loop code, TDD unit tests, tạo diff chuẩn | Không thay đổi kiến trúc hệ thống khi chưa có spec duyệt |
| **Engineering** | `qa_security_reviewer` | QA Reviewer | Chạy test suite, kiểm tra lỗ hổng bảo mật, đánh giá PASS/FAIL | Không viết code tính năng; chỉ đánh giá và phản biện code |
| **Design** | `figma_bro` | Figma Bro | Phân tích design frame, trích xuất Design Tokens, CSS specs | Không deploy trực tiếp frontend |
| **People / HR** | `recruiting_coordinator` | Recruiting Coordinator | Sắp xếp hồ sơ ứng viên, chuẩn bị scorecard phỏng vấn | Không đưa ra quyết định tuyển dụng hay đàm phán lương |
| **Finance** | `haggle_bot` | Haggle Bot | Phân tích chi phí SaaS, phát hiện lãng phí, soạn script deal giá | **KHÔNG BAO GIỜ** tự hủy hợp đồng hay chuyển tiền thanh toán |
| **Operations** | `office_ops_desk` | Office Ops Desk | Quản lý thiết bị phần cứng, vật tư văn phòng, lịch bảo trì | Không tự phê duyệt chi tiêu tài chính |

---

## 3. Hợp Đồng Handoff Bằng File Artifacts (State-in-Files Contracts)

Nhằm loại bỏ hiện tượng suy thoái ngữ cảnh (context degradation) khi giao tiếp qua chuỗi hội thoại dài, hệ thống sử dụng cơ chế **Artifact Handoff**:

1. **Input Artifact**: File tài liệu lưu trữ trạng thái nguồn sự thật (VD: `specs.md`, `content/seo/briefs.md`). Engine sẽ nạp trực tiếp toàn bộ nội dung thật của file vào prompt của agent thay vì dựa vào bộ nhớ hội thoại rời rạc.
2. **Output Artifact**: File kết quả bắt buộc (VD: `code_diff.md`, `qa_report.md`). Agent được chỉ định bắt buộc phải ghi kết quả ra file này. Nếu agent hoàn thành, Engine sẽ tự động đảm bảo file này được cập nhật đầy đủ để bước tiếp theo tiêu thụ.

---

## 4. API Endpoints

- `GET /employees/templates`: Liệt kê danh sách template (hỗ trợ query `?category=...`).
- `GET /employees/templates/{id}`: Xem chi tiết cấu hình 4 cột trụ của template.
- `POST /employees/templates/{id}/instantiate`: Tuyển dụng nhân sự từ mẫu vào công ty:
  ```json
  {
    "custom_name": "Senior Fullstack Developer",
    "department": "Engineering",
    "enable_routines": true
  }
  ```
- `GET /employees/{id}/routines`: Danh sách các lịch trình tự động của nhân sự.
- `DELETE /employees/{id}`: Sa thải nhân sự và tự động dọn dẹp sạch sẽ các cron routine liên kết.
