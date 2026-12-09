# Kế Hoạch Triển Kiện Nâng Cấp Agent-OS

## 1. Tổng Quan
Kế hoạch này dựa trên **Tài Liệu Thiết Kế Chi Tiết** (`docs/thietke_chitiet.md`) và chia thành ba giai đoạn: Ngắn hạn (1‑3 tháng), Trung hạn (3‑6 tháng), Dài hạn (6+ tháng). Mỗi giai đoạn có mục tiêu cụ thể, các工作包 (work packages) và giao đồn (deliverables) để tiến độ có thể đo lường.

## 2. Giai Đoạn 1 – Ngắn Hạn (1‑3 tháng)
**Mục tiêu**: Đặt nền tảng microservices cơ bản, cải thiện trải nghiệm trò chuyện và quản lý công việc, đồng thời xác thực quy trình CI/CD và monitoring.

### 2.1. Công Việc Chính
| ID | Công việc | Mô tả chi tiết | Thành phần liên quan |
|----|-----------|----------------|----------------------|
| S1-1 | Thiết lập môi trường dev/k8s local | Tạo cluster Kind hoặc minikube, cài đặt Helm, Istio (basic), Prometheus, Grafana, Loki. | DevOps / Platform |
| S1-2 | Xây dựng Auth Service (OIDC) | Đăng ký với Google/GitHub, issue JWT, middleware xác thực cho các service khác. | Auth Service |
| S1-3 | Xây dựng Console Service (phiên bản básic) | WebSocket endpoint, intent classification đơn giản (rule‑based + fallback LLM), profile management (CRUD) lưu trong PostgreSQL. | Console Service |
| S1-4 | Xây dựng Task Service (Kanban cơ bản) | Boards, columns, cards (title, description, status). API REST + gRPC. Lưu trữ PostgreSQL. | Task Service |
| S1-5 | Xây dựng Document Service (ingest podstawowy) | PDF/TXT extract, chia chunk, lưu trữ trong MinIO, metadata + vector embeddings (sentence‑transformers) vào PostgreSQL + pgvector. | Document Service |
| S1-6 | Xây dựng Message Broker (Redis Streams) | Cấu hình Redis cluster, định nghĩa các kênh sự kiện: `task.created`, `document.ingested`, `metrics.updated`. | Platform |
| S1-7 | Triển khai API Gateway (Kong) | Đึง razem Auth, Console, Task, Document services; thêm rate limiting, logging. | API Gateway |
| S1-8 | Thiết lập CI/CD pipeline cơ bản | GitHub Actions: build Docker images, chạy unit test, push tới ECR/Harbor, triển khai vào namespace `dev` qua Helm chart. | DevOps |
| S1-9 | Cài đặt monitoring & logging basic | Prometheus scraping каждого сервиса, Grafana dashboard (request rate, error rate, latency). Loki + Promtail cho logs. | Observability |
| S1-10 | Viết bài test tích hợp end‑to‑end (E2E) | Kịch bản: người dùng chat → tạo task → upload document → hỏi về nội dung → nhận câu trả lời có trích dẫn. Kiểm tra qua Cypress hoặc Playwright. | QA |

### 2.2. Giao Đồn (Deliverables) Cuối Giai Đoán 1
- **Running system** trên dev cluster với đầy đủ 5 services (Auth, Console, Task, Document, API Gateway) và observability stack.
- **Swagger / OpenAPI docs** cho tất cả các REST endpoints.
- **Helm charts** cho mỗi service (có values.yaml để tùy biến môi trường dev/staging/prod).
- **CI/CD pipeline** tự động build‑test‑deploy trên mỗi push tới nhánh `main`.
- **Bài test E2E** passing trong pipeline.
- **Hướng dẫn chạy local dev** (README) và **runbook** vận hành basic.

### 2.3. Kiểm Tra Mốc (Milestones)
- Tuần 2: Env & Auth Service sẵn sàng.
- Tuần 4: Console + Task services kết nối được qua API Gateway.
- Tuần 6: Document Service hoạt động, có thể ingest và trả lời đơn giản dựa trên vector search.
- Tuần 8: Full E2E test passing, monitoring hiển thị metrics.
- Tuần 12: Đánh giá nội bộ, lên kế hoạch Giai đoạn 2.

## 3. Giai Đoạn 2 – Trung Hạn (3‑6 tháng)
**Mục tiêu**: Nâng cấp các tính năng nâng cao (workflow, self‑healing, adaptive scheduling, smart alerts, skills marketplace, enhanced GraphRAG), đồng thời bắt đầu dịch vụ đa‑AZ và tối ưu hiệu suất.

### 3.1. Công Việc Chính
| ID | Công việc | Mô tả chi tiết | Thành phần liên quan |
|----|-----------|----------------|----------------------|
| M2-1 | Thiết lập môi trường staging (multi‑AZ) | Đ triển khai cùng một stack vào 2 availability zones (AZ) bằng Helm values `replicaCount: 2`, sử dụng AWS EKS hoặc GKE với node pools phân tán. | DevOps |
| M2-2 | Xây dựng Workflow Engine (phiên bản đầy đủ) | Hỗ trợ YAML/JSON definición, các loại bước: task, llm, external (skill/MCP), delay, conditional. Lưu trạng thái công việc trong PostgreSQL (JSONB) để hỗ trợ復구. Thêm cơ chế retry exponential backoff và dead‑letter queue. | Task Service |
| M2-3 | Triển khai Self‑Healing trong Workflows | Khi một bước thất bại quá max retry, tự động tạo một task sửa chữa trong Task Service và gửi cảnh báo qua Alert Manager. | Task Service + Alert Manager |
| M2-4 | Xây dựng Adaptive Scheduler & Smart Alerts | Scheduler Service đọc system load (CPU, RAM, queue length) từ Prometheus, tự động ưu tiên hoặc hoãn các job thấp priority. Smart Alerts gắn context (log excerpt, đề xuất khắc phục) và có mức độ escalation (Telegram → Email → Slack). | Scheduler Service |
| M2-5 | Phát triển Skills Service & Marketplace | Tạo registry (CRUD) các skill (manifest, container image). Cài đặt skill trong sandbox gVisor, cấp quyền dựa trên manifest (能力). Cung cấp UI để duyệt, xem đánh giá, try‑before‑install (sandboxed trial). | Skills Service |
| M2-6 | Nâng cao GraphRAG & Contradiction Detection | - Thêm entity resolution dựa trên fuzzy matching + LLM-based disambiguation.<br>- Chạy періодично SPARQL constraints để phát hiện mâu thuẫn, tạo task sửa chữa.<br>- Tối ưu truy vấn bằng cách dùng HNSW index trên pgvector và caching kết quả thường xuyên. | Memory Service |
| M2-7 | Cải thiện Document Service (OCR nâng cao & định dạng chuyên biệt) | - Tích hợp Tesseract + OpenCV pre‑processing.<br>- Thêmモデル Donut/TrOCR cho tài liệu scan yếu.<br>- Hỗ trợ ingest file CAD (DWG/DXF) qua teigha và mã nguồn (zip) để lưu trữ trong knowledge graph dưới dạng file‑level metadata. | Document Service |
| M2-8 | Mở rộng Gateway Service (IoT MQTT & bảo mật E2EE) | - Thêm kết nối MQTT broker (EMQX) để nhận/send dữ liệu từ cảm biến.<br>- Triển khai giao thức end‑to‑end encryption (AES‑256‑GCM) cho tất cả kênh gateway (Telegram, Slack, MQTT) dựa trên khóado được thống nhất khi thiết lập kết nối ban đầu. | Gateway Service |
| M2-9 | Nâng cao Analytics & Monitor (Predictive & Anomaly Detection) | - Huấn luyện mô hình Random Forest trên lịch sử metrics để dự đoán token consumption trong 15‑30 phút tới.<br>- Sử dụng Isolation Forest để phát hiện anomaly trên latency/error rate.<br>- Thêm dashboard Grafana cho dự báo và cảnh báo trước khi xảy ra. | Analytics Service |
| M2-10 | Triển khai Circuit Breaker & Bulkhead (Istio) | Định nghĩa DestinationRule và VirtualService cho mỗi service để timeout, connection pool, outlier detection. | Platform / Service Mesh |
| M2-11 | Thiết lập Chaos Testing định kỳ | Sử dụng LitmusChaos để inject pod latency, kill node, network partition trong môi trường staging, kiểm tra khả năng phục hồi. | DevOps / SRE |
| M2-12 | Viết tài liệu vận hành nâng cao (Runbook, Playbooks) | Hướng dẫn xử lý sự cố phổ biến (crash loop, OOM, network split), quy trình rollback, postupgrade. | DevOps |

### 3.2. Giao Đồn Cuối Giai Đoán 2
- **Staging environment** chạy trên ít nhất 2 AZ, có khả năng chịu lỗi node.
- **Full Workflow Engine** với self‑healing và khả năng chạy các workflow phức tạp (ví dụ: “nhận email → trích dẫn báo cáo → tạo task → thông báo qua Slack”).
- **Adaptive Scheduler** thực sự thay đổi thời gian chạy dựa trên load.
- **Skills Marketplace** hoạt động, người dùng có thể cài đặt và thử skill trong sandbox.
- **GraphRAG** có entity resolution và contradiction detection, giảm hallucination duidelijk hơn.
- **Document Service** hỗ trợ OCR tốt và định dạng CAD/mã nguồn.
- **Gateway Service** hỗ trợ MQTT và mã hoá E2EE.
- **Analytics Service** cung cấp dự đoán consommation và cảnh báo trước khi xảy ra vấn đề.
- **Service Mesh** (Istio) đã áp dụng circuit breaker, bulkhead, mTLS.
- **Chaos experiments** chạy mỗi tuần trong staging, kết quả báo cáo độ ổn định.
- **Runbook & Playbooks** đầy đủ cho các tác vụ vận hành thường見.
- **Bài kiểm tra tích hợp** mở rộng để bao gồm workflow, skill install, adaptive scheduler.

### 3.3. Kiểm Tra Mốc (Milestones)
- Tháng 4: Staging multi‑AZ lên và hoạt động.
- Tháng 5: Workflow Engine và Self‑Healing deployed.
- Tháng 6: Skills Service, Adaptive Scheduler, Smart Alerts完成.
- Tháng 7: Nâng cao GraphRAG và Document Service.
- Tháng 8: Gateway rozšíрения và Predictive Analytics.
- Tháng 9: Service Mesh + Chaos testing tích hợp vào CI.
- Tháng 10: Đánh giá nội bộ, lên kế hoạch Giai đoạn 3.

## 4. Giai Đoạn 3 – Dài Hạn (6+ tháng)
**Mục tiêu**: Hoàn thiện hệ thống với mức độ bảo mật cao (zero‑trust, audit), tối ưu chi phí và hiệu năng, phát triển UI/UX hoàn chỉnh, và sẵn sàng cho commercial launch.

### 4.1. Công Việc Chính
| ID | Công việc | Mô tả chi tiết | Thành phần liên quan |
|----|-----------|----------------|----------------------|
| L3-1 | Triển khai Zero‑Trust Security (Service Mesh mTLS + OPA) | Mọi trao đổi giữa các service bắt buộc mTLS, chính sách Authorization bằng OPA (Gatekeeper) để whitelist chiam. | Platform / Service Mesh |
| L3-2 | Thiết lập Audit Log 불변 (Append‑Only) | Mỗi request và thay đổi cấu hình được ghi vào Kafka topic compacted, lưu trữ vào S3 với Object Lock để đòi hỏi tuân thủ (GDPR, SOC 2). | Auth & API Gateway |
| L3-3 | Tối ưu chi phí tài nguyên (권重 Pod Autoscaling + Spot Instances) | HPA dựa trên custom metrics (queue length, request rate) + sử dụng AWS Spot 또는 GCP Preemptible VMs cho worker nodes không critical (skills sandbox, batch ingestion). | DevOps |
| L3-4 | Phát triển UI/UX hoàn chỉnh (Console Web App) | Ứng dụng React/Vue với thiết kế theo Design System (màu sắc, typography, components), hỗ trợ tema tối/สว่าง, tùy biến layout, Drag‑Drop Kanban board, realtime updates qua WebSocket. | Console Service |
| L3-5 | Tích hợp danh sách mẫu (templates) công việc & workflow | Thư viện mẫu công việc (việc viết báo cáo, kiểm tra lỗi mã nguồn) và workflow (CI/CD pipeline, thu thập tin tức hàng ngày) mà người dùng có thể import một click. | Task Service + Console Service |
| L3-6 | Mở rộng Multi‑Tenancy (cho doanh nghiệp) | Mỗi tenant có isolate namespace/kubernetes, riêng DB schema (PostgreSQL schema отдельный), cấu hình skills và gateway riêng. Tagging bằng tenant‑id ở mọi request. | Auth Service + API Gateway |
| L3-7 | Triển khẩu bản dịch và hỗ trợ quốc tế (i18n) | Hỗ trợ tiếng Việt, Anh, và các ngôn ngữ khác bằng i18n framework (react‑i18next). | Console Service |
| L3-8 | Hoàn thiện mô hình giá và billing (usage‑based) | Đo lường tài nguyên thực tế (CPU‑seconds, GB‑hours, token consumption) và tạo hóa đơn định kỳ theo gói (Free, Pro, Enterprise). Billing API kết nối với Stripe hoặc PayPal. | Analytics Service |
| L3-9 | Thiết lập Disaster Recovery (DR) site | Sao lưu etcd và PV mỗi 4 giờ qua Velero vào région phụ; có khả năng failover tự động khi chính región gặp sự cố. | DevOps |
| L3-10 | Đánh giá & cấp chứng nhận bảo mật (SOC 2 Type II, ISO 27001) | Thu thập 증거, thực hiện kiểm tra nội bộ,協助 bên ngoài thực hiện audit. | Compliance Team |
| L3-11 | Chuẩn bị và khởi chạy bản beta public | Mở rộng danh sách người dùng thử nghiệm, thu thập phản hồi, sửa lỗi, đưa ra bản 1.0. | Product / Marketing |

### 4.2. Giao Đồn Cuối Giai Đoán 3
- **Zero‑Trust architecture** hoàn toàn áp dụng: mTLS everywhere, OPA policies enforced, никакое прямой доступ без явного разрешения.
- **Immutable audit log**满足合规需求，可查询且不可篡改。
- **Cost‑optimized autoscaling** sử dụng điểm và trọng tài nguyên linh hoạt, giảm chi phí 운영 manteniendo hiệu suất.
- **Console Web App** hiện đại, đáp ứng được WCAG 2.1 AA, có thể sử dụng trên desktop và mobile.
- **Template library** cho công việc và workflow giúp người dùng bắt đầu nhanh.
- **Multi‑tenancy** sẵn sàng cho việc cung cấp dịch vụ cho các doanh nghiệp khác nhau.
- **Hỗ trợ đa ngôn ngữ** đầy đủ, dễ dàng mở rộng thêm.
- **Mô hình billing** minh bạch, dựa trên việc sử dụng thực tế.
- **DR site** đã được test failover ít nhất 1 lần trong kwartal.
- **Chứng nhận bảo mật** (SOC 2, ISO 27001) đã đạt hoặc đang trong quá trình audit.
- **Beta public** открыт, có báo cáo KPI (độ giữ chân, NPS, tỷ lệ chuyển đổi từ free tới paid).
- **Tài liệu sản phẩm** đầy đủ: hướng dẫn người dùng, API reference, runbook vận hành,faq.

### 4.3. Kiểm Tra Mốc (Milestones)
- Tháng 12: Zero‑Trust + Audit log triển khai.
- Tháng 14: UI/UX hoàn chỉnh và template library.
- Tháng 16: Multi‑tenancy và i18n.
- Tháng 18: Billing và mô hình giá.
- Tháng 20: DR site test và chuẩn bị chứng nhận bảo mật.
- Tháng 22: Chạy audit nội bộ, lên kế hoạchSS đầu tiên.
- Tháng 24: Khởi chạy beta public và thu thập phản hồi đầu tiên.

## 5. Quản Lý Rủi Ro và Chiến Lược Giảm Thần

| Rủi Ro | Mức độ | Hành động phòng ngừa |
|--------|--------|----------------------|
| Phân tán quá mức (over‑engineering) | Trung | Áp dụng nguyên tาค \"MVP first\": mỗi giai đoạn chỉ triển khai những tính năng tối thiểu để đạt được mục tiêu, sau đó mở rộng dựa trên phản hồi thực tế. |
| Trễ do phụ thuộc vào bên thứ 3 (skill/marketplace) | Trung | Phát triển Internal skill đầu tiên để có thể tự hoạt động; tạo ra \"skill wrapper\" để đóng gói các công cụ bên ngoài một cách linh hoạt. |
| Tăng chi phí infra do quá nhiều replicas | Thấp | Sử dụng HPA + Cluster autoscaling, chỉ scale khi metrics vượt ngưỡng; tối ưu запросы qua caching và indexing. |
| Rủi ro bảo mật từ skillsandbox | Cao | Enforce gVisor/Firecracker sandbox, 능력을 deklaratif trong manifest, thực hiện quét tĩnh trên images skill trước khi允许安装. |
| Độ trễ mạng giữa các services trong môi trường đa‑AZ | Th�� | Đặt các services fortemente liên kết (Console ↔ Task ↔ Document) trong cùng AZ khi 가능; sử dụng kết nối keep‑alive và kết nối kết nối kết nối gRPC với connection pooling. |
| Khó khăn trong việc tuân thủ quy định (GDPR, SOC 2) | Trung | Thiết kế từ đầu có khả năng xóa dữ liệu người dùng (right‑to‑be‑forgotten), pseudonymization, lưu trữ audit logUnchangeable, làm việc với tư vấn pháp lý sớm. |
| Lỗido việc cập nhật schema DB | Thấp | Sử dụng công cụ migration (Flyway/Liquibase) và thực hiện migration trong môi trường staging trước khi áp dụng tới prod. |

## 6. Tổng Ngân Sắc Dự Toán (Parametric – chỉ mang tính tham khảo)
| Giai đoạn | Chi phí dự kiến (USD) | Ghi chú |
|----------|----------------------|---------|
| 1 (1‑3 th) | $45,000 – $60,000 | Chi phí principalement cho dev salaries,-cluster dev, công cụ CI/CD cơ bản. |
| 2 (3‑6 th) | $120,000 – $160,000 | Thêm chi phí cho multi‑AZ, Istio, skills marketplace, ML models cho predictive analytics. |
| 3 (6+ th) | $200,000 – $260,000 | Zero‑trust, audit logging, UI/UX full, billing, DR, chuẩn bị chứng nhận. |
| **Tổng** | **$365,000 – $480,000** | Bao gồm cả chi phí phát triển và 운영 trong 24 tháng đầu. (Không bao gồm chi phí marketing và sale). |

> **Lưu ý**: Các con số trên là ước lượng dựa trên mức lương trung bình của phát triển phần mềm ở Việt Nam và chi phí hạ tầng cloud (AWS/EKS hoặc GCP/GKE). Thực tế có thể thay đổi tùy thuộc vào quy mô đội ngũ và lựa chọn nhà cung cấp.

## 7. Kết Luận
Kế hoạch triển khai trên cung cấp một con đường cụ thể, có thể đo lường để chuyển Agent-OS từ một prototype đơn thể sang một nền tảng microservices mạnh mẽ, bảo mật cao và có khả năng mở rộng. Bằng việc tập trung vào việc cung cấp giá trị ngay trong Giai đoạn 1 (cải thiện trải nghiệm trò chuyện và quản lý công việc), sau đó layers các tính năng nâng cao một cách có tính zu‑tinh, dự án có thể duy trì được tốc độ entrega và giảm thiểu rủi ro.

---  
*Kế hoạch hoàn thành ngày 2026‑10‑14*  