"use client";

import React, { useMemo } from "react";
import { Sparkles } from "lucide-react";

interface PromptChip {
  id: string;
  label: string;
  prompt: string;
  icon?: string;
}

interface PromptChipsBarProps {
  domainType?: string;
  onSelectPrompt: (prompt: string) => void;
}

export function PromptChipsBar({
  domainType = "SOFTWARE_ENGINEERING",
  onSelectPrompt,
}: PromptChipsBarProps) {
  const chips: PromptChip[] = useMemo(() => {
    switch (domainType) {
      case "FINANCE_ACCOUNTING":
        return [
          {
            id: "fin_1",
            label: "🧾 Đối soát công nợ tháng này",
            prompt: "Hãy đối soát toàn bộ công nợ khách hàng trong tháng này. Xuất bảng CSV so sánh Phải thu vs Thực nhận và highlight khoản chênh lệch.",
          },
          {
            id: "fin_2",
            label: "📊 Lập dự toán chi phí quý tới",
            prompt: "Lập bảng dự toán ngân sách và dòng tiền cho Quý tới, phân bổ chi phí hạ tầng máy chủ, lương nhân sự và vận hành.",
          },
          {
            id: "fin_3",
            label: "🛡️ Rà soát nghĩa vụ thuế & VAT",
            prompt: "Kiểm tra và thẩm định báo cáo thuế GTGT đầu vào/đầu ra, đảm bảo tuân thủ đầy đủ các chuẩn mực kế toán hiện hành.",
          },
        ];

      case "HR_RECRUITMENT":
        return [
          {
            id: "hr_1",
            label: "📋 Soạn JD Tuyển Dụng Chuyên Sâu",
            prompt: "Soạn thảo bản mô tả công việc (JD) tuyển dụng chuyên sâu kèm yêu cầu kỹ năng và tiêu chí đãi ngộ cạnh tranh.",
          },
          {
            id: "hr_2",
            label: "🎯 Lọc và chấm điểm hồ sơ CV",
            prompt: "Lọc và chấm điểm hồ sơ ứng viên theo ma trận scorecard 4 tiêu chí: Kỹ thuật (35%), Chuyên môn (25%), Problem Solving (20%), Văn hóa (20%).",
          },
          {
            id: "hr_3",
            label: "❓ Bộ câu hỏi phỏng vấn tình huống",
            prompt: "Thiết kế bộ 5 câu hỏi phỏng vấn tình huống thực tế chuyên sâu kèm thang điểm đánh giá chi tiết.",
          },
        ];

      case "SALES_OUTBOUND":
        return [
          {
            id: "sales_1",
            label: "💼 Báo giá gói Enterprise",
            prompt: "Soạn thảo bản đề xuất thương mại và bảng tính báo giá chi tiết gói Enterprise với chiết khấu 15%.",
          },
          {
            id: "sales_2",
            label: "✉️ Email tiếp cận khách hàng B2B",
            prompt: "Viết email Cold Outreach cá nhân hóa gửi Giám đốc Chuyển đổi số giới thiệu giải pháp tự động hóa tác vụ.",
          },
          {
            id: "sales_3",
            label: "💬 Kịch bản xử lý từ chối giá cao",
            prompt: "Lập kịch bản đối thoại xử lý khi khách hàng phàn nàn giá giải pháp cao hơn ngân sách dự kiến, nhấn mạnh ROI hoàn vốn.",
          },
        ];

      case "WRITING_STUDIO":
        return [
          {
            id: "write_1",
            label: "📖 Soạn thảo Chương sách mới",
            prompt: "Viết toàn văn Chương mới cuốn sách, mở đầu lôi cuốn bằng câu chuyện bước ngoặt đầy tính gợi mở.",
          },
          {
            id: "write_2",
            label: "📑 Hoàn thiện dàn ý 10 chương",
            prompt: "Lập dàn ý chi tiết 10 chương cho cuốn sách, mỗi chương gồm luận điểm chính, nút thắt và case study thực tế.",
          },
          {
            id: "write_3",
            label: "✍️ Biên tập & Nâng cao giọng văn",
            prompt: "Rà soát, biên tập lại bản thảo vừa viết: sửa lỗi ngữ pháp, loại bỏ từ thừa, tăng tính nhịp điệu và làm nổi bật cảm xúc.",
          },
        ];

      case "SOFTWARE_ENGINEERING":
      default:
        return [
          {
            id: "tech_1",
            label: "⚡ Tạo REST API & DB Schema",
            prompt: "Xây dựng REST API đăng nhập và làm mới Token sử dụng FastAPI và chuẩn JWT bảo mật cao kèm kiểm thử unit test.",
          },
          {
            id: "tech_2",
            label: "🔍 Audit bảo mật và Race Condition",
            prompt: "Thực hiện audit bảo mật mã nguồn đối với diff.patch hiện tại, kiểm tra lỗ hổng SQL Injection và Race Condition trong database transactions.",
          },
          {
            id: "tech_3",
            label: "🧪 Viết kiểm thử tự động toàn diện",
            prompt: "Viết bộ test suite tự động pytest bao phủ 100% các kịch bản ngoại lệ, timeout và edge cases cho module thanh toán.",
          },
        ];
    }
  }, [domainType]);

  return (
    <div className="tw-prompt-chips-container">
      <div style={{ display: 'flex', alignItems: 'center', gap: '4px', fontSize: '11px', fontWeight: 600, color: 'var(--text-secondary)', marginRight: '4px', flexShrink: 0 }}>
        <Sparkles size={13} style={{ color: '#f59e0b' }} />
        <span>Gợi ý:</span>
      </div>

      <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
        {chips.map((chip) => (
          <button
            key={chip.id}
            type="button"
            onClick={() => onSelectPrompt(chip.prompt)}
            className="tw-prompt-chip"
          >
            <span>{chip.label}</span>
          </button>
        ))}
      </div>
    </div>
  );
}

export default PromptChipsBar;
