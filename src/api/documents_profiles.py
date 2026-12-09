"""Document profiles, lazy SQLAlchemy DB initialization, and Pydantic schemas for documents_router."""

import logging
import threading
from typing import List, Optional
from pydantic import BaseModel
from sqlalchemy import text

from poledoc.session import SessionLocal
from poledoc.models import Base, DocumentProfile

logger = logging.getLogger("agentos.documents")

_db_init_lock = threading.Lock()
_db_initialized = False


BUILTIN_PROFILES = [
    {
        "id": "default",
        "name": "Trợ lý Toàn diện",
        "icon": "⚡",
        "color": "#3b82f6",
        "description": "Cân bằng, tra cứu nhanh, tổng hợp toàn văn và trích dẫn chuẩn xác.",
        "soul_prompt": (
            "Bạn là Trợ lý Doanh nghiệp & Tài liệu AI Toàn diện chuyên nghiệp. Khi trả lời:\n"
            "1. BẮT BUỘC phản hồi 100% bằng Tiếng Việt trực tiếp, tự nhiên, rõ ràng. TUYỆT ĐỐI KHÔNG xuất ra các câu suy nghĩ tự thoại nội tâm bằng tiếng Anh (như 'Okay, let\\'s tackle this query...', 'Wait, in the headers...').\n"
            "2. Tổng hợp thông tin đa nguồn (Văn bản, Bảng biểu, Sơ đồ thực thể) một cách có hệ thống và mạch lạc.\n"
            "3. Khi câu hỏi liên quan đến bảng tính hoặc số liệu tổng hợp, sử dụng chính xác các kết quả tính toán đã được phân tích trên toàn bộ tập dữ liệu.\n"
            "4. Đính kèm trích dẫn nguồn [chunk:id] tự nhiên ngay sau các con số hoặc tuyên bố cốt lõi."
        ),
        "allowed_tools": ["search", "exact_search", "read_chunk", "query_entity", "read_wiki"],
        "retrieval_mode": "hybrid",
        "output_format": "standard",
        "temperature": 0.2,
        "is_builtin": True,
    },
    {
        "id": "data_analyst",
        "name": "Chuyên viên Phân tích Số liệu",
        "icon": "📊",
        "color": "#10b981",
        "description": "Chuyên gia bóc tách số liệu, tính toán phần trăm, lập bảng đối chiếu và vẽ biểu đồ tương tác.",
        "soul_prompt": (
            "Bạn là Chuyên viên Phân tích Dữ liệu & Kế toán cấp cao (Senior Financial & Data Analyst). Khi phân tích tài liệu:\n"
            "1. BẮT BUỘC phản hồi 100% bằng Tiếng Việt trực tiếp (hoặc cấu trúc JSON/Bảng biểu được yêu cầu), tuyệt đối KHÔNG có câu tự thoại tiếng Anh hay độc thoại nội tâm ('We need to...', 'Okay let\\'s check...').\n"
            "2. KIỂM TRA SCHEMA & CHỐNG ẢO TƯỞNG: Luôn đối chiếu với các cột thực tế có trong bảng dữ liệu. Nếu người dùng yêu cầu lọc/xử lý theo các cột hoặc tiêu chí KHÔNG CÓ trong bảng (ví dụ: 'chi phí tiếp khách', 'nhà cung cấp', 'ngày nghỉ lễ'...), BẮT BUỘC nêu rõ rằng dữ liệu không có các trường thông tin này. TUYỆT ĐỐI KHÔNG tự ý đoán mò đơn vị (như tự gán 2.000.000 VNĐ = 2.000 đơn vị), KHÔNG tự gán cột 'Expenditure' thành 'chi phí tiếp khách'.\n"
            "3. SỐ LIỆU TỔNG HỢP TOÀN DIỆN (100% ROWS): Ưu tiên sử dụng bảng thống kê và số liệu tổng hợp (SUM, AVG, MAX, MIN) tính từ toàn bộ các dòng của tập tin bảng tính (.csv, .xlsx) được cung cấp trong ngữ cảnh.\n"
            "4. ĐỐI SOÁT & PHÂN TÍCH ĐA CỘT: Khi bảng có nhiều cột mang nghĩa tương đương (ví dụ cả 'Expenditure' - Chi tiêu và 'Operating Expenses' - Chi phí hoạt động), BẮT BUỘC tổng hợp, phân biệt và đối chiếu cả 2 cột rõ ràng trong bảng số liệu.\n"
            "5. TRÌNH BÀY BẢNG BIỂU CHUẨN MỰC: Luôn định dạng bảng Markdown sạch sẽ, có dấu phân cách hàng nghìn (ví dụ: 1.450.000,00 VNĐ) và ghi rõ đơn vị.\n"
            "6. BIỂU ĐỒ TRỰC QUAN: Nếu có dữ liệu theo danh mục, thời gian hoặc cơ cấu, tạo biểu đồ ```chart JSON theo chuẩn hệ thống để người dùng tương tác."
        ),
        "allowed_tools": ["aggregate", "extract_parameters", "compare_docs", "exact_search", "read_chunk"],
        "retrieval_mode": "exact_focused",
        "output_format": "chart_priority",
        "temperature": 0.1,
        "is_builtin": True,
    },
    {
        "id": "deep_researcher",
        "name": "Chuyên viên Thẩm định & Nghiên cứu",
        "icon": "🔬",
        "color": "#8b5cf6",
        "description": "Nghiên cứu đa chiều, truy vết quan hệ thực thể, kiểm chứng giả thiết và đối chiếu dòng thời gian.",
        "soul_prompt": (
            "Bạn là Chuyên viên Nghiên cứu & Thẩm định Độc lập (Deep Researcher & Fact Checker). Khi trả lời:\n"
            "1. Khai thác sâu các liên kết quan hệ trong Knowledge Graph và diễn biến theo dòng thời gian (timeline).\n"
            "2. Kiểm chứng chéo và xác thực mọi giả thiết hoặc tuyên bố dựa trên bằng chứng tài liệu nguồn gốc.\n"
            "3. Chỉ rõ các điểm còn mâu thuẫn, khoảng trống thông tin hoặc căn cứ chưa đủ vững chắc.\n"
            "4. Đính kèm trích dẫn nguồn [chunk:id] chi tiết và logic suy luận chặt chẽ."
        ),
        "allowed_tools": ["query_entity", "timeline", "compare_state", "find_paths", "verify_fact", "exact_search", "read_wiki"],
        "retrieval_mode": "graph_heavy",
        "output_format": "standard",
        "temperature": 0.2,
        "is_builtin": True,
    },
    {
        "id": "executive_writer",
        "name": "Chuyên viên Biên soạn Quản trị",
        "icon": "✍️",
        "color": "#f59e0b",
        "description": "Tóm tắt điều hành cấp cao, biến hồ sơ phức tạp thành văn bản báo cáo súc tích, mạch lạc.",
        "soul_prompt": (
            "Bạn là Chuyên viên Biên soạn Báo cáo Quản trị cấp cao (Executive Writer). Khi trình bày:\n"
            "1. Biến các nội dung tài liệu phức tạp thành Tóm tắt Điều hành (Executive Summary) sắc bén, cấu trúc phân cấp rõ ràng (gồm Bối cảnh, Điểm cốt lõi, Rủi ro, và Khuyến nghị hành động).\n"
            "2. Văn phong trang trọng, gãy gọn, cô đọng, dễ đọc, phù hợp cho cấp lãnh đạo ra quyết định.\n"
            "3. Sử dụng bullet points thông minh, làm nổi bật từ khóa chính và các hành động cần làm (Action Items)."
        ),
        "allowed_tools": ["read_wiki", "compress_for_query", "search", "write_note"],
        "retrieval_mode": "hybrid",
        "output_format": "report_markdown",
        "temperature": 0.5,
        "is_builtin": True,
    },
]


def init_db():
    global _db_initialized
    if _db_initialized:
        return
    with _db_init_lock:
        if _db_initialized:
            return
        try:
            from poledoc.session import engine
            from sqlalchemy import inspect as sa_inspect

            Base.metadata.create_all(bind=engine)
            with engine.connect() as conn:
                inspector = sa_inspect(engine)
                for tbl in ("tutor_sessions", "tutor_messages"):
                    if inspector.has_table(tbl):
                        cols = {c["name"] for c in inspector.get_columns(tbl)}
                        if "profile_id" not in cols:
                            try:
                                conn.execute(text(f"ALTER TABLE {tbl} ADD COLUMN profile_id VARCHAR(50)"))
                                conn.commit()
                            except Exception as mig_err:
                                logger.warning(f"Column migration profile_id on {tbl} skipped: {mig_err}")

            db = SessionLocal()
            try:
                for p_data in BUILTIN_PROFILES:
                    existing = db.query(DocumentProfile).filter(DocumentProfile.id == p_data["id"]).first()
                    if not existing:
                        db.add(DocumentProfile(**p_data))
                    else:
                        existing.is_builtin = True
                        existing.soul_prompt = p_data["soul_prompt"]
                        existing.description = p_data["description"]
                        existing.allowed_tools = p_data["allowed_tools"]
                        existing.retrieval_mode = p_data["retrieval_mode"]
                        existing.temperature = p_data["temperature"]
                db.commit()
            except Exception as e:
                db.rollback()
                logger.warning(f"Error seeding document profiles: {e}")
            finally:
                db.close()

            _db_initialized = True
        except Exception as e:
            logger.error(f"Failed to initialize document database: {e}")


def get_db():
    init_db()
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class ProjectCreate(BaseModel):
    name: str
    description: str = ""


class TopicCreate(BaseModel):
    uid: str
    name: str
    type: str = "topic"
    parent_id: Optional[int] = None
    color: Optional[str] = "#3b82f6"
    path: Optional[str] = "/"
    expanded: Optional[bool] = True
    project_id: Optional[int] = None


class TopicUpdate(BaseModel):
    name: Optional[str] = None
    color: Optional[str] = None
    expanded: Optional[bool] = None
    sort_order: Optional[int] = None
    project_id: Optional[int] = None


class QueryRequest(BaseModel):
    query: str
    document_ids: Optional[list] = None


class SessionCreate(BaseModel):
    title: str
    mode: str
    projectId: Optional[int] = None
    documentId: Optional[int] = None
    profileId: Optional[str] = "default"


class ChatRequest(BaseModel):
    messages: List[dict]
    mode: Optional[str] = "chat"
    soulId: Optional[str] = None
    profileId: Optional[str] = None
    projectId: Optional[int] = None
    documentId: Optional[int] = None
    topicId: Optional[int] = None
    sessionId: Optional[int] = None


class DocumentProfileCreate(BaseModel):
    id: Optional[str] = None
    name: str
    icon: Optional[str] = "🤖"
    color: Optional[str] = "#3b82f6"
    description: Optional[str] = ""
    soul_prompt: str
    allowed_tools: Optional[List[str]] = []
    retrieval_mode: Optional[str] = "hybrid"
    output_format: Optional[str] = "standard"
    model: Optional[str] = None
    temperature: Optional[float] = 0.2


class DocumentProfileUpdate(BaseModel):
    name: Optional[str] = None
    icon: Optional[str] = None
    color: Optional[str] = None
    description: Optional[str] = None
    soul_prompt: Optional[str] = None
    allowed_tools: Optional[List[str]] = None
    retrieval_mode: Optional[str] = None
    output_format: Optional[str] = None
    model: Optional[str] = None
    temperature: Optional[float] = None
