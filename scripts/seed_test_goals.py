import sqlite3
import json
import os
from pathlib import Path
from datetime import datetime, timezone

DB_PATH = "memory.db"
WORKSPACE_BASE = Path("workspaces/crew_default/goals")

goals = [
    {
        "id": "goal_rate_limiting_auth",
        "crew_id": "crew_default",
        "title": "Triển Khai Rate Limiting & Brute-force Shield Cho Auth API",
        "raw_prompt": "@chief_of_staff Hãy phân tích và chỉ đạo Senior Developer thiết kế module Rate Limiting sử dụng thuật toán Sliding Window / Token Bucket bằng Redis cho endpoint /api/auth/login (tối đa 5 lần thử sai / phút). Sau đó yêu cầu QA Reviewer audit an ninh và viết bộ unit test kiểm thử race conditions.",
        "status": "in_progress",
        "progress_percentage": 65,
        "active_agent_id": "senior_developer",
        "domain_type": "SOFTWARE_ENGINEERING",
        "target_deliverables": ["specs.md", "diff.patch", "qa_audit.md"],
        "metadata": {
            "priority": "HIGH",
            "feature_tag": "security_rate_limit",
            "framework": "FastAPI + Redis"
        },
        "specs": """# Technical Spec Sheet: Rate Limiting & Brute-force Shield
**Feature:** API Rate Limiting Middleware (FastAPI + Redis)  
**Status:** In Progress (Spec Approved, Implementation Working)  
**Author:** Senior Developer (Reviewed by Chief of Staff)

## 1. Mục Tiêu Kỹ Thuật
- Ngăn chặn brute-force password spraying và credential stuffing trên `/api/auth/login`.
- Giới hạn: Tối đa 5 requests lỗi / 60 giây cho mỗi IP hoặc tài khoản email.
- Trả về mã lỗi `HTTP 429 Too Many Requests` kèm headers:
  - `Retry-After: <seconds>`
  - `X-RateLimit-Limit: 5`
  - `X-RateLimit-Remaining: <count>`
  - `X-RateLimit-Reset: <timestamp>`

## 2. Kiến Trúc Thuật Toán (Sliding Window Log via Redis)
```python
# Redis Key Schema
key = f"ratelimit:login:{client_ip}"
# Redis Sorted Set lưu timestamps
current_ts = time.time()
window_start = current_ts - 60
pipe.zremrangebyscore(key, 0, window_start)
pipe.zadd(key, {str(uuid.uuid4()): current_ts})
pipe.zcard(key)
pipe.expire(key, 60)
```

## 3. Ranh Giới An Ninh & Loại Trừ (Non-Goals)
- Không block vĩnh viễn IP (chỉ throttle trong sliding window 60s).
- Không ảnh hưởng đến các API nội bộ từ VPC Whitelist (10.0.0.0/8).
""",
        "diff": """--- a/src/api/auth_middleware.py
+++ b/src/api/auth_middleware.py
@@ -12,6 +12,38 @@ from fastapi import Request, HTTPException, status
 import redis.asyncio as aioredis
+import time
+import uuid
 
+class RateLimiter:
+    def __init__(self, redis_client: aioredis.Redis, max_requests: int = 5, window_seconds: int = 60):
+        self.redis = redis_client
+        self.max_requests = max_requests
+        self.window_seconds = window_seconds
+
+    async def check_rate_limit(self, client_identifier: str) -> dict:
+        key = f"ratelimit:auth:{client_identifier}"
+        now = time.time()
+        cutoff = now - self.window_seconds
+        
+        pipe = self.redis.pipeline()
+        pipe.zremrangebyscore(key, 0, cutoff)
+        pipe.zadd(key, {str(uuid.uuid4()): now})
+        pipe.zcard(key)
+        pipe.expire(key, self.window_seconds)
+        _, _, count, _ = await pipe.execute()
+        
+        if count > self.max_requests:
+            retry_after = int(self.window_seconds - (now - cutoff))
+            raise HTTPException(
+                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
+                detail="Too many authentication attempts. Please try again later.",
+                headers={"Retry-After": str(max(1, retry_after))}
+            )
+        return {"remaining": max(0, self.max_requests - count)}
""",
        "qa_audit": """# QA & Security Audit Report: Rate Limiting Module
**Auditor:** QA & Security Reviewer (Sam)  
**Target:** `src/api/auth_middleware.py`  
**Verdict:** **PASSED WITH MINOR OBSERVATIONS** (Score: 9.2/10)

## Kết Quả Quét An Toàn
1. **Timing Attack Resistance:** Đạt chuẩn. Độ trễ xác thực phân bố đồng đều.
2. **Race Condition Testing:** 50 requests đồng thời trong 100ms được Redis Atomic Pipeline xử lý chính xác, chỉ 5 requests đầu được chấp nhận.
3. **Whitelist Bypass:** Đã kiểm tra header `X-Forwarded-For` chống IP Spoofing qua reverse proxy trusted CIDRs.
""",
        "todos": [
            {"id": "todo_1", "title": "Soạn Technical Spec cho thuật toán Redis Sliding Window", "status": "completed", "assignee": "senior_developer"},
            {"id": "todo_2", "title": "Lập trình RateLimiter middleware trong auth_middleware.py", "status": "completed", "assignee": "senior_developer"},
            {"id": "todo_3", "title": "Audit an ninh và kiểm thử race condition 50 requests/100ms", "status": "in_progress", "assignee": "qa_security_reviewer"}
        ]
    },
    {
        "id": "goal_mfa_totp_auth",
        "crew_id": "crew_default",
        "title": "Xây Dựng Module Xác Thực Đa Yếu Tố (MFA / TOTP & Backup Codes)",
        "raw_prompt": "@chief_of_staff Chúng ta cần xây dựng tính năng Xác thực 2 bước (MFA) chuẩn RFC 6238 (hỗ trợ Google Authenticator / Authy) kèm mã khôi phục khẩn cấp (8 backup codes hash SHA-256). Hãy chỉ đạo Senior Developer lập specs.md và sinh diff.patch hoàn chỉnh, sau đó giao QA Reviewer audit an toàn lưu trữ secret key.",
        "status": "in_progress",
        "progress_percentage": 30,
        "active_agent_id": "senior_developer",
        "domain_type": "SOFTWARE_ENGINEERING",
        "target_deliverables": ["specs.md", "diff.patch"],
        "metadata": {
            "priority": "HIGH",
            "feature_tag": "security_mfa_totp",
            "rfc": "RFC 6238"
        },
        "specs": """# Technical Spec Sheet: Multi-Factor Authentication (MFA / TOTP)
**Feature:** TOTP RFC 6238 & One-time Emergency Backup Codes  
**Status:** In Progress (Architecture Defined)  
**Author:** Senior Developer

## 1. Đặc Tả Thuật Toán
- Chuẩn TOTP: HMAC-SHA1, time step = 30s, code length = 6 chữ số.
- Cho phép time skew window: $\pm 1$ step (chống lệch đồng hồ điện thoại $\pm 30s$).
- Lưu trữ Secret Key: Mã hóa AES-256-GCM với Master Key từ biến môi trường `MFA_ENCRYPTION_KEY`.

## 2. Backup Codes Dự Phòng
- Khi kích hoạt MFA, sinh 8 mã backup ngẫu nhiên (định dạng `XXXX-XXXX`).
- Mỗi mã được băm bằng SHA-256 trước khi lưu vào database.
- Mã chỉ có giá trị sử dụng 1 lần duy nhất (đánh dấu `is_used = true`).
""",
        "diff": """--- a/src/services/mfa_service.py
+++ b/src/services/mfa_service.py
@@ -1,5 +1,32 @@
+import pyotp
+import secrets
+import hashlib
+from typing import Tuple, List
+
+class MFAService:
+    @staticmethod
+    def generate_secret() -> str:
+        return pyotp.random_base32()
+
+    @staticmethod
+    def verify_totp(secret: str, code: str) -> bool:
+        totp = pyotp.TOTP(secret)
+        # Allow valid_window=1 for clock drift (+- 30s)
+        return totp.verify(code, valid_window=1)
+
+    @staticmethod
+    def generate_backup_codes(count: int = 8) -> Tuple[List[str], List[str]]:
+        raw_codes = [f"{secrets.token_hex(2).upper()}-{secrets.token_hex(2).upper()}" for _ in range(count)]
+        hashed_codes = [hashlib.sha256(c.encode()).hexdigest() for c in raw_codes]
+        return raw_codes, hashed_codes
""",
        "qa_audit": """# QA Audit: MFA Secret Storage & Clock Drift
**Verdict:** Đang chờ Senior Developer hoàn tất endpoint Verify Token.
""",
        "todos": [
            {"id": "mfa_1", "title": "Thiết kế Schema bảng user_mfa_credentials và backup_codes", "status": "completed", "assignee": "senior_developer"},
            {"id": "mfa_2", "title": "Lập trình hàm generate_secret và verify_totp với valid_window=1", "status": "completed", "assignee": "senior_developer"},
            {"id": "mfa_3", "title": "Viết endpoint kích hoạt MFA và xuất QR code SVG an toàn", "status": "todo", "assignee": "senior_developer"}
        ]
    },
    {
        "id": "goal_db_pooling_optimization",
        "crew_id": "crew_default",
        "title": "Tối Ưu Hóa Database Connection Pooling & Async Engine PostgreSQL",
        "raw_prompt": "@chief_of_staff Hệ thống đang gặp hiện tượng nghẽn kết nối khi có 500 CCU đồng thời. Hãy yêu cầu Senior Developer cấu hình SQLAlchemy async engine với pool_size=20, max_overflow=30 và recycle sau 1800s. QA Reviewer kiểm thử rò rỉ kết nối (connection leak).",
        "status": "paused",
        "progress_percentage": 50,
        "active_agent_id": "senior_developer",
        "domain_type": "SOFTWARE_ENGINEERING",
        "target_deliverables": ["specs.md", "diff.patch"],
        "metadata": {
            "priority": "MEDIUM",
            "feature_tag": "perf_db_pool",
            "state_note": "Tạm dừng để chờ cấp phát cụm PostgreSQL Staging dedicated."
        },
        "specs": """# Technical Spec: PostgreSQL Connection Pool Optimization
**Feature:** Async SQLAlchemy Connection Pool Hardening  
**Trạng Thái:** TẠM DỪNG (PAUSED)  

## Cấu Hình Mục Tiêu:
- `pool_size`: 20 connections cố định.
- `max_overflow`: 30 connections dự phòng cho traffic spike.
- `pool_timeout`: 10 giây (ngắt ngay thay vì treo luồng HTTP worker).
- `pool_recycle`: 1800 giây (30 phút) để tránh stale sockets từ firewall.
- `pool_pre_ping`: True (chủ động test socket trước khi giao cho transaction).
""",
        "diff": """--- a/src/database/session.py
+++ b/src/database/session.py
@@ -15,8 +15,13 @@ engine = create_async_engine(
     DATABASE_URL,
-    echo=False
+    echo=False,
+    pool_size=20,
+    max_overflow=30,
+    pool_timeout=10,
+    pool_recycle=1800,
+    pool_pre_ping=True
 )
""",
        "qa_audit": """# Audit Ghi Chú
Quy trình đang được tạm dừng tại checkpoint cấu hình SQLAlchemy. Sẽ tiếp tục khi cụm Staging sẵn sàng.
""",
        "todos": [
            {"id": "pool_1", "title": "Đánh giá benchmark số lượng connection tối đa của PostgreSQL RDS", "status": "completed", "assignee": "senior_developer"},
            {"id": "pool_2", "title": "Cấu hình async engine với pre-ping và recycle 1800s", "status": "completed", "assignee": "senior_developer"},
            {"id": "pool_3", "title": "Stress test Locust 500 CCU đo tỷ lệ connection timeout", "status": "todo", "assignee": "qa_security_reviewer"}
        ]
    },
    {
        "id": "goal_webhook_idempotency",
        "crew_id": "crew_default",
        "title": "Xây Dựng Webhook Receiver Idempotency & HMAC Signature Verification",
        "raw_prompt": "@chief_of_staff Triển khai endpoint nhận Webhook bảo mật cao với cơ chế xác thực chữ ký HMAC-SHA256 và bảng khóa Idempotency Key để chống tấn công replay. QA Reviewer đã audit đạt chuẩn 100%.",
        "status": "completed",
        "progress_percentage": 100,
        "active_agent_id": "alex",
        "domain_type": "SOFTWARE_ENGINEERING",
        "target_deliverables": ["specs.md", "diff.patch", "qa_audit.md"],
        "metadata": {
            "priority": "HIGH",
            "feature_tag": "webhook_idempotency",
            "completion_verdict": "PRODUCTION_READY"
        },
        "specs": """# Technical Spec: Webhook Idempotency & HMAC Security
**Feature:** Secure Webhook Dispatcher & Receiver  
**Trạng Thái:** HOÀN THÀNH (COMPLETED)  

## Cơ Chế Bảo Vệ:
1. **HMAC-SHA256 Signature:** Xác thực chữ ký số trên header `X-Hub-Signature-256` bằng secret key chia sẻ.
2. **Idempotency Key:** Lưu trữ `event_id` vào Redis kèm TTL 24 giờ. Nếu event_id đã tồn tại, trả ngay `HTTP 200 OK (Duplicate Ignored)` mà không xử lý lại logic giao dịch.
3. **Replay Window:** Từ chối mọi webhook có timestamp lệch quá 5 phút so với đồng hồ máy chủ.
""",
        "diff": """--- a/src/api/webhook_handler.py
+++ b/src/api/webhook_handler.py
@@ -1,5 +1,28 @@
+import hmac
+import hashlib
+from fastapi import Header, HTTPException, status
+
+def verify_webhook_signature(payload_bytes: bytes, signature_header: str, secret: str) -> bool:
+    if not signature_header or not signature_header.startswith("sha256="):
+        return False
+    expected_sig = signature_header.split("sha256=")[1]
+    computed_sig = hmac.new(secret.encode(), payload_bytes, hashlib.sha256).hexdigest()
+    return hmac.compare_digest(expected_sig, computed_sig)
""",
        "qa_audit": """# QA & Security Review: Webhook Idempotency
**Verdict:** **PASSED 100% (No Vulnerabilities Found)**  
- Chống thành công Timing Attack bằng `hmac.compare_digest`.  
- Chống thành công Replay Attack khi gửi trùng event_id 10 lần.
""",
        "todos": [
            {"id": "wb_1", "title": "Đặc tả kỹ thuật xác thực HMAC và bảng Idempotency", "status": "completed", "assignee": "senior_developer"},
            {"id": "wb_2", "title": "Lập trình hàm verify_webhook_signature", "status": "completed", "assignee": "senior_developer"},
            {"id": "wb_3", "title": "Kiểm thử replay attack và ký giả mạo", "status": "completed", "assignee": "qa_security_reviewer"}
        ]
    }
]

def main():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    for g in goals:
        # 1. Upsert into database
        cursor.execute(
            """
            INSERT OR REPLACE INTO crew_goals (
                id, crew_id, title, raw_prompt, status, progress_percentage,
                active_agent_id, created_at, updated_at, metadata, domain_type, target_deliverables
            ) VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, ?, ?, ?)
            """,
            (
                g["id"],
                g["crew_id"],
                g["title"],
                g["raw_prompt"],
                g["status"],
                g["progress_percentage"],
                g["active_agent_id"],
                json.dumps(g["metadata"]),
                g["domain_type"],
                json.dumps(g["target_deliverables"])
            )
        )

        # 2. Setup workspace directory
        goal_dir = WORKSPACE_BASE / g["id"]
        goal_dir.mkdir(parents=True, exist_ok=True)
        (goal_dir / "artifacts").mkdir(parents=True, exist_ok=True)

        # Write specs.md
        with open(goal_dir / "specs.md", "w", encoding="utf-8") as f:
            f.write(g["specs"].strip())

        # Write diff.patch
        with open(goal_dir / "diff.patch", "w", encoding="utf-8") as f:
            f.write(g["diff"].strip())

        # Write qa_audit.md
        with open(goal_dir / "qa_audit.md", "w", encoding="utf-8") as f:
            f.write(g["qa_audit"].strip())

        # Write todos.json
        with open(goal_dir / "todos.json", "w", encoding="utf-8") as f:
            json.dump(g["todos"], f, ensure_ascii=False, indent=2)

        print(f"✓ Initialized goal: {g['id']} -> {g['title']} ({g['status']})")

    conn.commit()
    conn.close()
    print("\nAll 4 test goals created successfully!")

if __name__ == "__main__":
    main()

