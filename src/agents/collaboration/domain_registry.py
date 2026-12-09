from __future__ import annotations
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

class CanvasTabDefinition(BaseModel):
    id: str
    label: str
    icon: str
    widget_type: str = Field(description="spreadsheet | kanban | scorecard | rich_doc | redline | code_diff | executive_brief")
    artifact_key: str
    is_editable: bool = False
    export_formats: List[str] = Field(default_factory=list)

class PromptChipDefinition(BaseModel):
    label: str
    description: str
    template_prompt: str

class DomainBlueprint(BaseModel):
    domain_id: str
    display_name: str
    category: str = Field(description="BUSINESS | CREATIVE | TECHNICAL")
    description: str
    default_chief_of_staff_id: str
    recommended_bots: List[str]
    tabs: List[CanvasTabDefinition]
    prompt_chips: List[PromptChipDefinition]

class DomainRegistry:
    """Central Registry managing Domain Blueprints for Adaptive War Room Canvas."""
    _blueprints: Dict[str, DomainBlueprint] = {}

    @classmethod
    def register_blueprint(cls, blueprint: DomainBlueprint) -> None:
        cls._blueprints[blueprint.domain_id] = blueprint

    @classmethod
    def get_blueprint(cls, domain_id: str) -> Optional[DomainBlueprint]:
        cls._ensure_defaults()
        return cls._blueprints.get(domain_id)

    @classmethod
    def list_blueprints(cls) -> List[DomainBlueprint]:
        cls._ensure_defaults()
        return list(cls._blueprints.values())

    @classmethod
    def list_domain_ids(cls) -> List[str]:
        cls._ensure_defaults()
        return list(cls._blueprints.keys())

    @classmethod
    def _ensure_defaults(cls) -> None:
        if cls._blueprints:
            return

        # 1. FINANCE & ACCOUNTING
        cls.register_blueprint(DomainBlueprint(
            domain_id="FINANCE_ACCOUNTING",
            display_name="Kế Toán, Tài Chính & Đối Soát",
            category="BUSINESS",
            description="Đối soát công nợ, rà soát hóa đơn chứng từ, dự báo dòng tiền và báo cáo tài chính P&L.",
            default_chief_of_staff_id="emp_cfo_bot",
            recommended_bots=["emp_cfo_bot", "emp_accountant_reviewer", "emp_tax_auditor"],
            tabs=[
                CanvasTabDefinition(
                    id="brief",
                    label="Báo Cáo Sáng",
                    icon="Sunrise",
                    widget_type="executive_brief",
                    artifact_key="brief",
                    is_editable=False
                ),
                CanvasTabDefinition(
                    id="reconciliation",
                    label="Đối soát Công nợ",
                    icon="FileSpreadsheet",
                    widget_type="spreadsheet",
                    artifact_key="reconciliation.csv",
                    is_editable=True,
                    export_formats=["csv", "xlsx"]
                ),
                CanvasTabDefinition(
                    id="invoices",
                    label="Sổ Hóa đơn VAT",
                    icon="Receipt",
                    widget_type="spreadsheet",
                    artifact_key="invoices.json",
                    export_formats=["csv"]
                ),
                CanvasTabDefinition(
                    id="cashflow",
                    label="Dự báo Dòng tiền & P&L",
                    icon="TrendingUp",
                    widget_type="rich_doc",
                    artifact_key="cashflow_forecast.md",
                    is_editable=True,
                    export_formats=["pdf"]
                ),
                CanvasTabDefinition(
                    id="tax_report",
                    label="Kiểm toán & Thuế",
                    icon="ShieldCheck",
                    widget_type="rich_doc",
                    artifact_key="tax_audit.md",
                    export_formats=["pdf"]
                )
            ],
            prompt_chips=[
                PromptChipDefinition(
                    label="🧾 Đối soát công nợ tuần này",
                    description="Đối chiếu các khoản phải thu và thực nhận trong file sao kê",
                    template_prompt="Hãy rà soát danh sách công nợ tuần này, phát hiện các khoản thanh toán sai lệch và xuất bảng reconciliation.csv."
                ),
                PromptChipDefinition(
                    label="🔍 Rà soát hóa đơn rủi ro",
                    description="Kiểm tra tính hợp lệ của mã số thuế và hóa đơn đầu vào",
                    template_prompt="Kiểm tra các hóa đơn đầu vào của nhà cung cấp tháng này xem có đơn vị nào thuộc diện rủi ro thuế không."
                ),
                PromptChipDefinition(
                    label="📊 Dự báo dòng tiền 30 ngày",
                    description="Lập dự báo thu chi và cảnh báo điểm hòa vốn tháng tới",
                    template_prompt="Phân tích các khoản thu chi dự kiến trong 30 ngày tới, tính toán dòng tiền thuần và đề xuất phương án an toàn."
                )
            ]
        ))

        # 2. HR & RECRUITMENT
        cls.register_blueprint(DomainBlueprint(
            domain_id="HR_RECRUITMENT",
            display_name="Nhân Sự & Tuyển Dụng",
            category="BUSINESS",
            description="Phễu ứng viên, bảng chấm điểm phỏng vấn, soạn thảo JD và lộ trình hội nhập nhân viên.",
            default_chief_of_staff_id="emp_hr_manager",
            recommended_bots=["emp_hr_manager", "emp_cv_screener", "emp_talent_evaluator"],
            tabs=[
                CanvasTabDefinition(
                    id="brief",
                    label="Báo Cáo Sáng",
                    icon="Sunrise",
                    widget_type="executive_brief",
                    artifact_key="brief",
                    is_editable=False
                ),
                CanvasTabDefinition(
                    id="candidates",
                    label="Phễu Ứng viên",
                    icon="Users",
                    widget_type="kanban",
                    artifact_key="candidates_funnel.json",
                    is_editable=True
                ),
                CanvasTabDefinition(
                    id="scorecard",
                    label="Bảng Điểm Phỏng vấn",
                    icon="Award",
                    widget_type="scorecard",
                    artifact_key="scorecard.json",
                    is_editable=True
                ),
                CanvasTabDefinition(
                    id="jd",
                    label="Mô tả Công việc (JD)",
                    icon="FileText",
                    widget_type="rich_doc",
                    artifact_key="job_description.md",
                    is_editable=True,
                    export_formats=["pdf", "docx"]
                ),
                CanvasTabDefinition(
                    id="onboarding",
                    label="Lộ trình Onboarding",
                    icon="Compass",
                    widget_type="rich_doc",
                    artifact_key="onboarding_plan.md",
                    export_formats=["pdf"]
                )
            ],
            prompt_chips=[
                PromptChipDefinition(
                    label="👥 Sàng lọc 20 hồ sơ nộp vào",
                    description="Đọc danh sách CV và phân loại ứng viên theo thang điểm phù hợp",
                    template_prompt="Hãy đánh giá danh sách hồ sơ ứng viên nộp vào, xếp loại phù hợp theo JD và cập nhật phễu candidates_funnel.json."
                ),
                PromptChipDefinition(
                    label="🏆 Lập bảng câu hỏi phỏng vấn Senior",
                    description="Soạn bộ 5 câu hỏi tình huống thực tế kèm thang điểm",
                    template_prompt="Soạn bộ câu hỏi phỏng vấn vị trí Senior kèm tiêu chí chấm điểm chi tiết vào file scorecard.json."
                ),
                PromptChipDefinition(
                    label="✉️ Soạn thư mời nhận việc (Offer)",
                    description="Tạo thư mời nhận việc chuyên nghiệp kèm chế độ đãi ngộ",
                    template_prompt="Soạn thư Offer Letter chuẩn chỉnh cho ứng viên đạt yêu cầu, nêu rõ mức lương và lộ trình thăng tiến."
                )
            ]
        ))

        # 3. SALES & OUTBOUND PIPELINE
        cls.register_blueprint(DomainBlueprint(
            domain_id="SALES_OUTBOUND",
            display_name="Kinh Doanh & Phát Triển Thị Trường",
            category="BUSINESS",
            description="Quản lý Deal Funnel, kịch bản chốt đơn, soạn thảo báo giá thương mại và xử lý từ chối.",
            default_chief_of_staff_id="emp_sales_director",
            recommended_bots=["emp_sales_director", "emp_prospector_bot", "emp_deal_closer"],
            tabs=[
                CanvasTabDefinition(
                    id="brief",
                    label="Báo Cáo Sáng",
                    icon="Sunrise",
                    widget_type="executive_brief",
                    artifact_key="brief",
                    is_editable=False
                ),
                CanvasTabDefinition(
                    id="deals",
                    label="Pipeline Cơ hội (Deals)",
                    icon="BarChart3",
                    widget_type="kanban",
                    artifact_key="deals.json",
                    is_editable=True
                ),
                CanvasTabDefinition(
                    id="quotation",
                    label="Đề xuất & Báo giá",
                    icon="FileText",
                    widget_type="rich_doc",
                    artifact_key="quotation_proposal.md",
                    is_editable=True,
                    export_formats=["pdf", "docx"]
                ),
                CanvasTabDefinition(
                    id="battlecard",
                    label="Xử lý Từ chối (Battlecard)",
                    icon="ShieldAlert",
                    widget_type="rich_doc",
                    artifact_key="objection_handling.md"
                ),
                CanvasTabDefinition(
                    id="pricing_sheet",
                    label="Bảng Tính Giá Thầu",
                    icon="FileSpreadsheet",
                    widget_type="spreadsheet",
                    artifact_key="pricing_calculator.csv",
                    is_editable=True,
                    export_formats=["csv", "xlsx"]
                )
            ],
            prompt_chips=[
                PromptChipDefinition(
                    label="🎯 Kịch bản gọi điện lạnh (Cold Call)",
                    description="Soạn kịch bản mở đầu 30 giây gây ấn tượng cho Giám đốc Doanh nghiệp",
                    template_prompt="Hãy viết kịch bản Cold Call ngắn gọn, nêu bật nỗi đau về chi phí vận hành và giải pháp của chúng ta."
                ),
                PromptChipDefinition(
                    label="💰 Soạn báo giá dự án kèm chiết khấu",
                    description="Lập bảng báo giá chi tiết 3 gói dịch vụ: Basic, Pro, Enterprise",
                    template_prompt="Soạn bản đề xuất thương mại và bảng báo giá 3 gói dịch vụ vào file quotation_proposal.md."
                ),
                PromptChipDefinition(
                    label="🥊 Xử lý khi khách chê giá đắt",
                    description="Đưa ra 3 luận điểm chứng minh ROI vượt trội so với chi phí",
                    template_prompt="Khách hàng phản hồi giá phần mềm quá cao so với ngân sách. Hãy soạn kịch bản phản biện nhấn mạnh chỉ số ROI."
                )
            ]
        ))

        # 4. WRITING & CONTENT STUDIO
        cls.register_blueprint(DomainBlueprint(
            domain_id="WRITING_STUDIO",
            display_name="Studio Viết Sách & Sáng Tạo Nội Dung",
            category="CREATIVE",
            description="Bản thảo sống WYSIWYG, dàn ý 10 chương, hồ sơ nhân vật và góp ý biên tập nhặt sạn.",
            default_chief_of_staff_id="emp_editor_in_chief",
            recommended_bots=["emp_editor_in_chief", "emp_lead_author", "emp_book_critic"],
            tabs=[
                CanvasTabDefinition(
                    id="brief",
                    label="Báo Cáo Sáng",
                    icon="Sunrise",
                    widget_type="executive_brief",
                    artifact_key="brief",
                    is_editable=False
                ),
                CanvasTabDefinition(
                    id="draft",
                    label="Bản thảo Chương sống",
                    icon="BookOpen",
                    widget_type="rich_doc",
                    artifact_key="draft",
                    is_editable=True,
                    export_formats=["docx", "pdf"]
                ),
                CanvasTabDefinition(
                    id="outline",
                    label="Dàn ý 10 Chương",
                    icon="Layers",
                    widget_type="rich_doc",
                    artifact_key="outline.md",
                    is_editable=True
                ),
                CanvasTabDefinition(
                    id="characters",
                    label="Hồ sơ Nhân vật & Bối cảnh",
                    icon="Users",
                    widget_type="rich_doc",
                    artifact_key="characters.md"
                ),
                CanvasTabDefinition(
                    id="editorial",
                    label="Nhận xét Biên tập",
                    icon="CheckCircle2",
                    widget_type="rich_doc",
                    artifact_key="editor_notes.md"
                )
            ],
            prompt_chips=[
                PromptChipDefinition(
                    label="📖 Lập dàn ý 10 chương",
                    description="Phân bổ mở bài, cao trào, nút thắt và kết thúc cho tiểu thuyết",
                    template_prompt="Dựa trên ý tưởng cốt truyện, hãy lập dàn ý chi tiết 10 chương với đầy đủ bước ngoặt và xuất bản vào outline.md."
                ),
                PromptChipDefinition(
                    label="✍️ Viết tiếp chương kế tiếp",
                    description="Viết hoàn chỉnh chương tiếp theo độ dài tối thiểu 3000 từ",
                    template_prompt="Dựa theo outline.md và hồ sơ nhân vật, hãy viết hoàn chỉnh chương tiếp theo với miêu tả sinh động và gay cấn."
                ),
                PromptChipDefinition(
                    label="🔍 Rà soát văn phong & Nhặt sạn",
                    description="Yêu cầu Biên tập viên kiểm tra tính nhất quán và lỗi diễn đạt",
                    template_prompt="Hãy rà soát toàn bộ chương vừa viết, nhặt sạn ngữ pháp, kiểm tra tính logic của nhân vật và ghi vào editor_notes.md."
                )
            ]
        ))

        # 5. SOFTWARE ENGINEERING & ARCHITECTURE
        cls.register_blueprint(DomainBlueprint(
            domain_id="SOFTWARE_ENGINEERING",
            display_name="Kỹ Thuật & Kiến Trúc Phần Mềm",
            category="TECHNICAL",
            description="Code Diff, Đặc tả kỹ thuật specs.md, Quản lý Tasks Kanban, Báo cáo Pytest và Git Branch.",
            default_chief_of_staff_id="emp_projects_manager_01",
            recommended_bots=["emp_projects_manager_01", "senior_developer", "qa_security_reviewer"],
            tabs=[
                CanvasTabDefinition(
                    id="brief",
                    label="Báo Cáo Sáng",
                    icon="Sunrise",
                    widget_type="executive_brief",
                    artifact_key="brief",
                    is_editable=False
                ),
                CanvasTabDefinition(
                    id="diff",
                    label="Bản Vá Mã Nguồn",
                    icon="GitPullRequest",
                    widget_type="redline",
                    artifact_key="diff",
                    export_formats=["diff"]
                ),
                CanvasTabDefinition(
                    id="specs",
                    label="Đặc Tả Kỹ Thuật",
                    icon="FileCode",
                    widget_type="rich_doc",
                    artifact_key="specs",
                    is_editable=True,
                    export_formats=["pdf"]
                ),
                CanvasTabDefinition(
                    id="todos",
                    label="Danh Sách Nhiệm Vụ",
                    icon="ListTodo",
                    widget_type="kanban",
                    artifact_key="todos",
                    is_editable=True
                ),
                CanvasTabDefinition(
                    id="audit",
                    label="Kiểm Định & An Toàn",
                    icon="ShieldCheck",
                    widget_type="rich_doc",
                    artifact_key="audit"
                ),
                CanvasTabDefinition(
                    id="git",
                    label="Git Status & Branch",
                    icon="GitBranch",
                    widget_type="code_diff",
                    artifact_key="git"
                )
            ],
            prompt_chips=[
                PromptChipDefinition(
                    label="🚀 Thiết kế API & Database Schema",
                    description="Soạn bản đặc tả specs.md với cấu trúc REST endpoints và bảng SQLite",
                    template_prompt="Hãy thiết kế kiến trúc kỹ thuật và API endpoints cho tính năng này, lưu đầy đủ vào specs.md."
                ),
                PromptChipDefinition(
                    label="💻 Viết code & Tạo diff patch",
                    description="Lập trình tính năng theo specs và xuất bản file diff.patch chuẩn",
                    template_prompt="Dựa trên specs.md, hãy bắt tay vào viết code và tạo file diff.patch hoàn chỉnh."
                ),
                PromptChipDefinition(
                    label="🛡️ Chạy Pytest & Audit bảo mật",
                    description="Kiểm thử tự động các trường hợp biên và kiểm tra lỗ hổng",
                    template_prompt="Chạy bộ kiểm thử tự động, kiểm tra bảo mật (SQL Injection, Rate limit) và ghi báo cáo vào qa_audit.md."
                )
            ]
        ))
