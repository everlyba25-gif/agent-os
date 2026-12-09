# Checker Agent: checker-4-e2e-integration

`checker-4-e2e-integration` chịu trách nhiệm chạy kịch bản tích hợp tự động toàn trình (End-to-End Simulation) nhằm kiểm chứng sự phối hợp nhịp nhàng giữa tất cả các thành phần theo đúng luồng tương tác thực tế của Grok Bot và Guaca.

---

## 1. Kịch Bản Tích Hợp Toàn Trình (Walkthrough Simulation)

Checker này mô phỏng luồng làm việc thực tế từ đầu đến cuối:

```mermaid
sequenceDiagram
    autonumber
    actor User as Người dùng
    participant CoS as Chief of Staff
    participant Dev as Senior Developer
    participant QA as QA Reviewer
    participant DB as SQLite & File Workspace
    
    User->>CoS: 1. Đặt mục tiêu "Implement OAuth Rate Limiting"
    Note over CoS: 2. Phân rã mục tiêu & gán Bot Template
    CoS->>DB: Ghi nhận task vào workspaces/{crew_id}/shared/specs.md
    CoS->>Dev: 3. Giao việc via A2A Bus: @SeniorDeveloper
    Note over Dev: 4. Dev sinh code diff trong Sandbox (diff.patch)
    Dev->>QA: 5. Gửi yêu cầu review via A2A Bus: @QAReviewer kèm diff.patch
    Note over QA: 6. QA chạy audit & test suite
    alt Lần 1: QA phát hiện lỗ hổng CSRF
        QA->>Dev: @SeniorDeveloper: Bổ sung CSRF Token
        Note over Dev: Dev vá lỗ hổng và xuất diff_v2.patch
        Dev->>QA: Đã bổ sung CSRF Token, nhờ kiểm tra lại
    end
    QA->>CoS: 7. Báo cáo PASS 100% test suite
    CoS->>User: 8. Tạo Action Approval Card: Yêu cầu Approve commit & push
    User->>CoS: 9. Bấm [Approve]
    CoS->>DB: 10. Hoàn tất chu trình & đánh dấu COMPLETED
```

---

## 2. Tiêu Chí Kiểm Tra (Verification Checklist)
- [ ] Khởi tạo một test Crew hoàn chỉnh trong SQLite.
- [ ] Liên kết một Git repository mẫu thông qua `CodingHarnessBridge`.
- [ ] Chief of Staff phân rã một mục tiêu mẫu và ánh xạ đúng bot template.
- [ ] Gửi thông điệp trao đổi A2A và nhận được sự phản hồi từ đúng bot được tag `@mention`.
- [ ] `TeamCollaborationGraph` chuyển trạng thái mượt mà qua các vòng lặp phản biện và dừng ở `AWAITING_APPROVAL`.
- [ ] Giải quyết approval và xác nhận trạng thái cuối cùng đạt `COMPLETED`.
- [ ] Thư mục làm việc `workspaces/{crew_id}/` chứa đầy đủ các artifact hợp lệ (`specs.md`, `diff.patch`, `qa_report.md`).

---

## 3. Lệnh Chạy Kiểm Thử

```bash
python .claude/goal/team-agents/scripts/validate_team_agents.py
```

- **Tiêu chuẩn PASS:** Kịch bản tích hợp chạy trơn tru từ bước 1 đến bước 10, in ra báo cáo `ALL CHECKS PASSED` với mã thoát exit code = 0.
