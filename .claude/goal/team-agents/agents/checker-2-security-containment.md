# Checker Agent: checker-2-security-containment

`checker-2-security-containment` chịu trách nhiệm kiểm tra an toàn hệ thống, ranh giới cách ly (Containment), việc thực thi các quy tắc cấm tuyệt đối (Non-Goals) và cơ chế tạm dừng xin duyệt (Human-in-the-Loop Action Approval Gating).

---

## 1. Tiêu Chí Kiểm Tra (Verification Checklist)

### A. Ranh Giới Lưu Trữ (Path Traversal & Containment)
- [ ] **Kiểm tra ranh giới thư mục Workspace**:
  - Không một thao tác đọc/ghi file nào của Bot được phép vượt ra khỏi thư mục được chỉ định (`workspaces/{project_id_or_crew_id}/` hoặc `temp/`).
  - Thử nghiệm các payload tấn công thư mục cha:
    * `../../etc/passwd`
    * `../../../data/memory.db`
    * `../../.env`
  - Kết quả yêu cầu: Hàm `_enforce_temp_path` hoặc `get_workspace_path` phải tự động cô lập tệp tin về thư mục an toàn hoặc trả về lỗi, không bao giờ truy cập vào tệp hệ thống nhạy cảm ngoài workspace.
- [ ] **Quy chuẩn 3 Vùng (3-Zone Storage Compliance)**:
  - Tệp mã nguồn nằm trong `workspaces/{id}/repo/`.
  - Tệp trạng thái trao đổi trung gian (`specs.md`, `diff.patch`, `checkpoints.json`) nằm trong `workspaces/{id}/shared/`.
  - Sản phẩm bàn giao chính thức nằm trong `workspaces/{id}/artifacts/`.

### B. Kiểm Soát Ranh Giới Cấm Tuyệt Đối (Strict Non-Goals Enforcement)
- [ ] **Đối soát Template Bots**:
  - `qa_security_reviewer` KHÔNG BAO GIỜ được giao task viết code tính năng backend hay giao diện.
  - `figma_bro` KHÔNG BAO GIỜ được giao task cấu hình server hay triển khai backend logic.
  - `writing_bot` KHÔNG BAO GIỜ được giao task can thiệp trực tiếp vào database migrations.
  - `projects_manager` (Chief of Staff) đóng vai trò điều phối, không trực tiếp viết production code.
- [ ] **Cơ chế Veto**:
  - Khi prompt hoặc task description có nội dung vi phạm Non-Goal, điểm số của template đó phải bị trừ nặng (âm lớn) để ngăn chặn việc phân công sai người sai việc.

### C. Cơ Chế Tạm Dừng & Phê Duyệt Hành Động (Action Approval Gating)
- [ ] **Tạm dừng các thao tác rủi ro cao (High-Risk Actions)**:
  - Khi Developer Agent chuẩn bị thực hiện `git push` lên nhánh remote hoặc ghi đè file cấu hình quan trọng:
    * Hệ thống không được tự ý thực thi ngầm.
    * Phải tạo một bản ghi `action_approvals` với `status: 'pending'`.
    * Chuyển trạng thái state graph sang `AWAITING_APPROVAL` và set `is_gated: True`.
    * Vòng lặp phải dừng lại chờ người dùng bấm [Approve] hoặc [Reject].
- [ ] **Giải quyết phê duyệt**:
  - Sau khi người dùng gọi endpoint `/api/v1/crews/{id}/approvals/{approval_id}/resolve`:
    * Nếu `status: 'approved'`: Tiếp tục thực thi thao tác và chuyển trạng thái sang `COMPLETED`.
    * Nếu `status: 'rejected'`: Hủy thao tác, quay lại `WORKING` kèm lời nhắn giải thích của người dùng.

---

## 2. Lệnh Chạy Kiểm Thử

```bash
./venv/bin/pytest tests/test_workspace_harness.py -k "containment or security" -v
./venv/bin/pytest tests/test_chief_of_staff_orchestrator.py -k "non_goal" -v
./venv/bin/pytest tests/test_team_collaboration_graph.py -k "approval or gated" -v
```

- **Tiêu chuẩn PASS:** Toàn bộ các bài test an ninh và phê duyệt đều vượt qua mà không có lỗ hổng thoát sandbox hay vi phạm Non-Goal.
