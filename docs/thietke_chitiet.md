# Tài Liệu Thiết Kế Chi Tiết
## Nâng Cấp Hệ Thống Agent-OS

### 1. Mục Tiêu
Thiết kế tổng thể để cải thiện hiệu suất, mở rộng khả năng, tăng cường bảo mật và nâng cao trải nghiệm người dùng dựa trên các khuyến nghị trong文件 `docs/nangcap1.md`.

### 2. Tổng Quan Kiến Trúc
Chuyển từ kiến trúc đơn thể (monolith) sang kiến trúc microservices có tính mô-đun cao, sử dụng service mesh để quản lý giao tiếp. Mỗi thành phần chính của Agent-OS sẽ trở thành một service độc lập:

- **Console Service**: Xử lý giao diện trò chuyện, phân tích ý định, quản lý profiles.
- **Task Service**: Quản lý Kanban, workflows, task queues.
- **Memory Service**: Bộ nhớ dài hạn, knowledge graph, GraphRAG.
- **Document Service**: Ingest, lưu trữ, truy xuất tài liệu (RAG/GraphRAG).
- **Scheduler Service**: Cron, adaptive scheduling, smart alerts.
- **Skills Service**: Quản lý và triển khai skills/MCP plugins.
- **Analytics & Monitor Service**: Thu thập metrics, cảnh báo, predictive analytics.
- **Gateway Service**: Kết nối với các kênh nhắn tin, IoT, webhook.
- **Auth & API Gateway**: Xác thực,授权, rate limiting, ingress/egress.

Mỗi service comunica qua **gRPC** hoặc **REST/JSON** qua **message broker** (Redis Streams / RabbitMQ) để hỗ trợ event-driven.

### 3. Các Thành Phần Chính và Thiết Kế Chi Tiết

#### 3.1. Console Service
- **Input Layer**: WebSocket/HTTP endpoint nhận tin nhắn từ người dùng.
- **Intent Classification**: Sử dụng mô hình lightweight (fallback) hoặc gọi LLM để xác định intent. Thêm lớp **Intent Confirmation** (hỏi lại khi confidence < threshold).
- **Profile Management**: CRUD profiles; mỗi profile lưu system prompt, model config, temperature. Lưu trong Memory Service.
- **Proactive Suggestions**: Phân tích lịch sử hội thoại, đề xuất hành động tiếp theo dựa trên rule-based + ML model (optional).
- **Output Formatter**: Định dạng phản hồi (markdown, card, audio) tùy theo kênh gateway.

#### 3.2. Task Service (Kanban & Workflows)
- **Data Model**: Boards, Columns, Cards, Checklists, Dependencies (directed acyclic graph), Timestamps.
- **API**: Tạo/cập nhật boards, thẻ, di chuyển thẻ giữa cột, thiết lập phụ thuộc.
- **Gantt View Generator**: Tạo biểu đồ Gantt dựa trên start/due dates và dependencies (thuật toán critical path).
- **Workflow Engine**: 
  - Định nghĩa workflow bằng YAML/JSON (steps: action, condition, retry, timeout).
  - Cada step có thể là: 
    - `task`: gọi Task Service API
    - `llm`: gọi Console Service để sinh văn bản
    - `external`: gọi Skills/MCP
    - `delay`: chờ thời gian
  - Trạng thái lưu trữ trong DB (PostgreSQL) để hỗ trợ復구.
- **Self-Healing**: Khi step thất bại, tự động thử lại với exponential backoff; nếu vẫn thất bại, tạo cảnh báo và tùy chọn bỏ qua hoặc áp dụng fallback step đã định nghĩa trước.
- **Event Publisher**: Mỗi thay đổi trạng thái công việc phát sự kiện tới Message Broker để các service khác lắng nghe (ví dụ: Analytics cập nhật metrics).

#### 3.3. Memory Service & Knowledge Graph
- **Layers**: 
  - USER layer: lưu trữ sở thích, lịch sử hội thoại, cá nhân hóa.
  - SYSTEM layer: règles التشغيل, hướng dẫn sử dụng, constraints.
- **Storage**: 
  - Short-term: Redis (caching recent interactions).
  - Long-term: PostgreSQL + pgvector (for embeddings) + Neo4j or JanusGraph (for knowledge graph).
- **Ingestion Pipeline**: 
  - Nhận tài liệu từ Document Service → chunking → tạo embedding (sentence-transformers) → lưu vào pgvector.
  - Trích xuất entities qua spaCy + custom NER → liên kết vào knowledge graph (entity resolution qua fuzzy matching + LLM-based disambiguation).
- **GraphRAG Query Engine**: 
  - Nhận câu hỏi → tạo embedding → tìm top-K vectors trong pgvector.
  - Lấy subgraph liên quan từ Neo4j (k-hop neighborhood).
  - Rerank bằng cross-encoder hoặc LLM để trả lời với nguồn trích dẫn rõ ràng.
- **Contradiction Detection**: Định kỳ chạy các quy tắc logic trên knowledge graph (ví dụ: qua SPARQL constraints) để phát hiện mâu thuẫn và tạo task sửa chữa.

#### 3.4. Document Service
- **Supported Formats**: PDF, DOCX, PPTX, XLSX, MD, TXT, HTML, ảnh (JPEG/PNG), CAD (DWG/DXF), mã nguồn (zip, tar).
- **OCR Layer**: Sử dụng Tesseract + OpenCV預處理; cho tài liệu scan low-quality, dùng модели OCR nhỏ như Donut hoặc TrOCR.
- **Chunking Strategies**: 
  - By paragraph (default)
  - By section (markdown headings)
  - By code blocks (for source code)
  - Sliding window với overlap.
- **Metadata Enrichment**: Trích xuất author, created date, tags tự động qua mô hình clasificación.
- **Version Control**: Mỗi upload tạo phiên bản mới; hỗ trợ diff và rollback (lưu trữ trong object storage như MinIO/S3).
- **Access Control**: ACL per document/topic; tích hợp với Auth Service.

#### 3.5. Scheduler Service
- **Cron Parser**: Thư viện cron-parser chuẩn; hỗ trợ định dạng rozšíření (seconds, L, W, #).
- **Adaptive Scheduling**: 
  - Mỗi task có mức ưu tiên (priority) và trọng tải dự đoán (estimated runtime).
  - Service监控 system load (CPU, RAM, queue length); nếu tải cao, tự động trì hoãn các tasks низкого priority hoặc chia nhỏ task.
- **Smart Alerts**: 
  - Thay vì thông báo đơn giản, gửi cảnh báo có context (log excerpt, suggested actions).
  - Có thể cấu hình escalation (nếu không acknowledged trong X phút → gửi tới kênh khác).
- **Fallback & Retry**: Mỗi scheduled job có max retry, backoff policy, dead-letter queue để lưu các 실패 lần cuối cùng để التحقيق sau.
- **Integration**: Có thể expose API để tạo/cancel schedule động từ Console Service hoặc других services.

#### 3.6. Skills Service & MCP Integration
- **Skill Registry**: Repository các skill (package zip hoặc container image) chứa manifest (name, version, dependencies, entrypoint, permissions).
- **Installation Flow**: 
  - User yêu cầu "cài đặt skill X" → Service kiểm tra manifest, tự động tải về, chạy trong sandbox (gVisor/Firecracker) để isolates.
  - Sau khi cài đặt thành công, đăng ký endpoints (REST, gRPC, event subscription) vào Service Mesh.
- **MCP Plugins**: 
  - Agent-OS chạy một MCP broker; các máy chủ MCP bên ngoài có thể đăng ký qua standard MCP handshake.
  - Skills Service cung cấp adapter để chuyển đổi giữa internal skill API và MCP.
- **Sandbox & Security**: 
  - Mỗi skill chạy trong VM containers riêng với giới hạn CPU, RAM, filesystem access (read-only except tmp).
  - Capability-based permissions (đọc file Gửi email, truy cập DB, etc.) được khai báo trong manifest và được kiểm tra trước khi cấp.
- **Auto‑Suggestion**: Khi người dùng hỏi một câu liên quan tới một domaine (ví dụ: "tạo báo cáo tài chính") → Service tra cứu registry dựa trên keywords và đề xuất skill phù hợp.

#### 3.7. Analytics & Monitor Service
- **Metrics Collection**: 
  - Counter: số token input/output per session, số lượng requests per service.
  - Histogram: latency của gRPC/REST calls, thời gian xử lý task.
  - Gauge: CPU, RAM, disk usage của mỗi container/node.
- **Storage**: 
  - Time‑series DB (Prometheus) để lưu metrics.
  - Elasticsearch để lưu logs cấu trúc (JSON logs từ mọi service).
- **Predictive Analytics**: 
  - Huấn luyện mô hình лёг 정도의 (Linear Regression, Random Forest) trên dữ liệu lịch sử để dự đoán:
    - Token consumption trong 10‑15 phút tới.
    - Xác suất overload của hệ thống dựa trên current load và lịch sử.
  - Khi vượt ngưỡng, tạo cảnh báo đề xuất ação (scale‑up, throttling).
- **Anomaly Detection**: 
  - Sử dụng mô hình không giám sát (Isolation Forest, Autoencoder) trên metrics để phát hiện điểm ungewö common (sudden spike in latency, error rate).
- **Dashboard**: 
  - Grafana panels pre‑built cho từng service.
  - Cho phép người dùng tạo custom dashboard với drag‑drop widgets.
- **Alert Manager**: 
  - Định nghĩa routing rules (slack, email, telegram, webhook) dựa trên severity và service.
  - Có inhibition và silencing để tránh alert storm.

#### 3.8. Gateway Service
- **Channels Supported**: 
  - Telegram Bot API
  - Slack (Events API + Webhook)
  - Discord (Bot token)
  - Feishu (Open Platform)
  - Webhook generic (POST JSON)
  - MQTT broker (for IoT)
- **Message Normalization**: Mỗi kênh chuyển đổi tin nhắn vào dạng internal message object (userId, platform, timestamp, rawText, attachments).
- **Security**: 
  - Mỗi kết nối yêu cầu xác thực token (Bot secret, подпись запроса).
  - Mã hoá end‑to‑end cho nội dung tin nhắn (AES‑256‑GCM) nếu cả hai bên có khóa chung (được thiết lập qua trình kết nối ban đầu).
- **Rate Limiting & Quota**: Per‑channel límites để tránh lạm dụng.
- **Fallback**: Nếu một kêng недоступний, tự động chuyển sang kênh cấu hình thay thế (ví dụ: nếu Telegram 실패, gửi qua email).

#### 3.9. Auth & API Gateway
- **Authentication**: 
  - OIDC / OAuth2.0 (supports Google, GitHub, Azure AD) để cho người dùng đăng nhập.
  - Đối với dịch vụ nội bộ: sử dụng JWT signé bằng secret chung.
- **Authorization**: 
  - RBAC với vai trò: admin, developer, regular_user, guest.
  - Mỗi endpoint/service có danh sách quyền cần thiết.
- **API Gateway** (Kong / Envoy): 
  - Throttling, SSL termination, request/response transformation, logging, monitoring.
  - Cung cấp OpenAPI/Swagger docs cho tất cả services.
- **Audit Log**: Mọi truy cập và thay đổi cấu trúc được ghi log immutable (append‑only) vào Kafka hoặc AWS CloudTrail‑style storage để đòi hỏi tuân thủ.

### 4. Lưu Trữ và Cơ Sở Dữ Liệu
| Thành Phần | Loại Dữ liệu | Công nghệ đề xuất |
|------------|--------------|-------------------|
| Session & short‑term cache | K/V, TTL | Redis |
| User profiles, metadata | JSON/documents | PostgreSQL (JSONB) |
| Task & workflow state | relational + DAG | PostgreSQL + материализованные пути |
| Document binaries | oggetti large | MinIO (S3‑compatible) |
| Document metadata & chunks | vectors + text | PostgreSQL + pgvector |
| Knowledge Graph | triples (subject‑predicate‑object) | Neo4j ( hoặc JanusGraph avec Cassandra backend) |
| Metrics | time‑series | Prometheus |
| Logs | structured JSON | Elasticsearch + Logstash / Filebeat |
| Audit trail | append‑only | Apache Kafka (compacted topic) hoặc AWS QLDB |
| Config & feature flags | key‑value | Consul hoặc etcd |
| Secrets management | secret store | HashiCorp Vault hoặc AWS Secrets Manager |

### 5. Giao Thức Liên Lệ
- **Internal RPC**: gRPC (với protobuf định nghĩa services) cho low‑latency calls.
- **Event Streaming**: Redis Streams hoặc Apache Kafka cho pub/sub (task completed, document ingested, metric threshold crossed).
- **REST/JSON**: Được expose qua API Gateway cho bên ngoài (gateway channels, UI, third‑party integrations).
- **WebSocket**: Được Console Service sử dụng để duy trì kết nối real‑time với người dùng (chat UI).
- **GraphQL**: Tùy chọn cho các truy vấn phức tạp (data federation) cho frontend.

### 6. Bảo Mật
- **Transport Security**: TLS 1.3 everywhere (service‑to‑service via Istio/Linkerd mTLS, внешние kết nối qua API Gateway TLS termination).
- **Identity & Access Management**: JWT với short expiration (15 phút) + refresh token lưu trữ httpOnly cookie; OIDC provider hỗ trợ MFA.
- **Data Encryption**: 
  - At rest: AES‑256‑GCM cho object storage, Transparent Data Encryption (TDE) cho PostgreSQL.
  - In transit: như trên.
- **Secrets**: Không lưu trữ mã nguồn code trong repo; tất cả secrets được inject tại runtime qua Vault sidecar hoặc 환경 zmienные.
- **Network Isolation**: Service mesh (Istio) để enforce zero‑trust: mỗi service chỉ có thể gọi những service được phép trong chính sách AuthorizationPolicy.
- **Vulnerability Scanning**: CI pipeline chạy Trivy/Grype trên images; OWASP ZAP/API Security scanning cho endpoints.
- **Privacy**: Tuân thủ GDPR/CCPA: 
  - Cung cấp API để xuất/xóa toàn bộ dữ liệu người dùng (Right to be Forgotten).
  - Pseudonymization của personal identifiers trong logs và analytics.

### 7. Khả Năng Mở rộng & Tính Sẵn Sàng
- **Horizontal Pod Autoscaler (HPA)** trên Kubernetes dựa trên CPU utilization và custom metrics (queue length, request rate).
- **Read Replicas** cho PostgreSQL để scale các truy vấn read‑heavy (knowledge graph search, analytics queries).
- **Sharding** cho Redis cluster (nut hash slots) nếu cần lưu lượng lớn.
- **Multi‑AZ/Kubernetes clusters** cho disaster recovery; sử dụng Velero để backup/restore etcd & PV.
- **Circuit Breaker** (Istio) để ngăn lỗi lây lan giữa services.
- **Bulkhead**: Giới hạn số kết nối đồng thời tới từng service để ngănกระชับ nguồn lực.

### 8. Quản Lý Triển khai & DevOps
- **Infrastructure as Code**: Terraform để cung cấp VPC, subnets, security groups, IAM roles, EKS cluster, RDS, ElastiCache, S3 buckets.
- **Container Images**: Được build bằng GitHub Actions (GitLab CI) → push tới Amazon ECR hoặc Harbor.
- **CI/CD Pipeline**: 
  - Pull request → chạy unit tests, lint, security scan.
  - Merge tới main → tự động build image, triển khai tới môi trường staging (canary 10% traffic).
  - Sau khi passed smoke test → продвигать tới production (blue‑green hoặc rolling update).
- **Monitoring & Logging**: 
  - Metrics scrape bởi Prometheus từ mỗi pod.
  - Logs streamed via Fluentbit → Elasticsearch.
  - Tracing: OpenTelemetry instrumentation trong mỗi service → Jaeger/Tempo.
- **Chaos Engineering**: Định kỳ chạy Chaos Monkey (LitmusChaos) để kiểm tra khả năng chịu lỗi.
- **Feature Flags**: Sử dụng LaunchDarkly hoặc homemade service (Redis‑backed) để bật/tắt tính năng mà không cần redeploy.

### 9. Đánh Giá Rủi Ro và Khả N抗衡
| Rủi Ro | Mức độ | Chiến lược giảm thiểu |
|--------|--------|----------------------|
| Over‑engineering (phức tạp quá) | Trung | Bắt đầu với MVP (3‑5 services core), mở rộng dần theo nhu cầu thực tế. |
| Latency tăng do mạng dienst‑tásticos | Thấp | Đặt services cùng vùng, sử dụng gRPC + keep‑alive, bật connection pooling. |
| Khó khẩn trong vận hành microservices | Trung | Đ đầu tư vào observability (metrics, logs, tracing) và tự động hóa運維 (helm charts, operators). |
| Rủi ro bảo mật từ third‑party skills | Cao | enforcing sandbox, capability‑based permissions, rigorously review manifest trước khi cho phép cài đặt. |
| Chi phí tài nguyên tăng vì nhiều services | Trung | Tối ưu utilization qua權重 pod autoscaling, Spot instances, sử dụng multi‑tenant khi có thể. |
| Sự không nhất quán dữ liệu giữa services | Thấp | Sử dụng saga pattern hoặc transactional outbox cho các tác vụ cần atomicity; akzeptable eventual consistency cho hầu hết các use case. |

### 10. Kế Hoạch Ngắn Hạn (Proof of Concept)
- Xây dựng **Console Service** + **Task Service** cơ bản (chat + simple Kanban) trên Docker‑Compose.
- Thực hiện **Document Service** với ingest PDF/TXT + pgvector search.
- Triển khai **Auth Service** với OIDC (Google).
- Kết hợp qua **API Gateway** (Kong) và **Redis** cho pub/sub.
- Thực hiện thử nghiệm end‑to‑end: người dùng chat → tạo task → upload document → hỏi về nội dung → nhận câu trả lời trích dẫn.

Sau khi POC ổn định, sẽ mở rộng tới các услуга còn lại dựa trên kế hoạch triển khai chi tiết trong file kế hoạch tiếp theo.

---  
*Thiết kế hoàn thành ngày 2026‑10‑14*  