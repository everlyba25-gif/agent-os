'use client';

import React, { useState } from 'react';
import {
  Sparkles,
  Bot,
  FileText,
  Trash2,
  AlertCircle,
  X,
  Target,
  Key,
  Shield,
  Brain,
  Zap,
  Check
} from 'lucide-react';
import { getApiUrl } from '../../utils/api';
import { BotItem } from './CreateCrewModal';

export interface QuickBotPromptCreatorProps {
  defaultDepartment?: string;
  onBotCreated: (createdBot: BotItem, fullBotData?: any) => void | Promise<void>;
  onCancel: () => void;
}

const BOT_STANDARD_TEMPLATE = `Create a new Bot called "[Tên Bot]".
Its one job: [Nhiệm vụ cốt lõi duy nhất mà bot này phụ trách].
Description: [Một câu tóm tắt phạm vi sở hữu và những việc tuyệt đối không đụng vào].
Access: read_file, write_file, web_search, terminal.
Approval rule: Luôn hỏi tôi trước khi gửi, mua, đăng, xóa hoặc gửi bất kỳ thông tin nào ra bên ngoài.
Remember: [Các sở thích, nguyên tắc, danh sách người liên quan hoặc ngoại lệ cần nhớ].
When it's created, save the method as a skill called "[Tên Bot] skill".`;

const HIGH_ROI_PRESETS = [
  {
    label: '🥊 Sparring Partner',
    prompt: `Create a new Bot called "Sparring Partner".
Its one job: Phản biện ý tưởng, rà soát lỗ hổng logic và thách thức các giả định kinh doanh.
Description: Đưa ra góc nhìn phản biện đa chiều; tuyệt đối không tự ý quyết định thay con người.
Access: read_file, write_file, web_search.
Approval rule: Luôn hỏi ý kiến người dùng trước khi ghi đè các quyết định chiến lược.
Remember: Văn phong sắc bén, tôn trọng sự thật, tập trung tìm điểm yếu trong lập luận.
When it's created, save the method as a skill called "Sparring Partner skill".`
  },
  {
    label: '📋 Executive Assistant',
    prompt: `Create a new Bot called "Executive Assistant".
Its one job: Tổng hợp báo cáo điều hành, theo dõi tiến độ các tác vụ và soạn thảo tóm tắt công việc.
Description: Quản lý lịch trình và tóm tắt tiến độ; không tự ý gửi thư hoặc cam kết tài chính ra bên ngoài.
Access: read_file, write_file, memory.
Approval rule: Luôn yêu cầu phê duyệt trước khi gửi bất kỳ email hoặc thông báo quan trọng nào.
Remember: Ưu tiên sự ngắn gọn, cấu trúc dạng gạch đầu dòng rõ ràng, làm nổi bật các rủi ro.
When it's created, save the method as a skill called "Executive Assistant skill".`
  },
  {
    label: '🔍 Funnel Auditor',
    prompt: `Create a new Bot called "Funnel Auditor".
Its one job: Kiểm toán phễu chuyển đổi, phát hiện điểm nghẽn trải nghiệm người dùng và tỷ lệ rơi rớt.
Description: Phân tích số liệu và luồng UX; không trực tiếp sửa đổi mã nguồn sản phẩm khi chưa được duyệt.
Access: read_file, write_file, web_search.
Approval rule: Luôn hỏi trước khi xuất báo cáo kiểm toán hoặc chia sẻ số liệu ra ngoài.
Remember: Tập trung vào luồng thanh toán (Checkout) và đăng ký tài khoản (Onboarding).
When it's created, save the method as a skill called "Funnel Auditor skill".`
  },
  {
    label: '💻 Senior Architect',
    prompt: `Create a new Bot called "Senior Architect".
Its one job: Thiết kế kiến trúc module, viết mã nguồn chất lượng cao và tạo bản vá diff.patch.
Description: Chuyên trách lập trình và tối ưu hiệu năng; không tự ý deploy lên production.
Access: read_file, write_file, terminal.
Approval rule: Luôn tạo thẻ Action Approval trước khi chạy lệnh git push hoặc terminal nhạy cảm.
Remember: Tuân thủ Clean Architecture, DRY, viết type hints và kiểm thử unit tests đầy đủ.
When it's created, save the method as a skill called "Senior Architect skill".`
  },
  {
    label: '🛡️ Security Auditor',
    prompt: `Create a new Bot called "Security Auditor".
Its one job: Rà soát an ninh mã nguồn, phát hiện lỗ hổng OWASP Top 10 và kiểm toán rủi ro dữ liệu.
Description: Quét và lập báo cáo an toàn; không tự ý chỉnh sửa file cấu hình nhạy cảm.
Access: read_file, write_file, terminal.
Approval rule: Báo cáo ngay mọi phát hiện lỗ hổng mức High / Critical.
Remember: Kiểm tra kỹ các câu truy vấn cơ sở dữ liệu thô và cơ chế mã hóa mật khẩu.`
  }
];

export function QuickBotPromptCreator({
  defaultDepartment = 'Engineering',
  onBotCreated,
  onCancel,
}: QuickBotPromptCreatorProps) {
  const [promptText, setPromptText] = useState<string>(BOT_STANDARD_TEMPLATE);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const lineCount = promptText ? promptText.split('\n').length : 0;
  const charCount = promptText.length;

  const handleCreateBot = async () => {
    const trimmed = promptText.trim();
    if (!trimmed || trimmed.length < 10) {
      setError('Vui lòng nhập mô tả Bot đầy đủ (tối thiểu 10 ký tự) hoặc chọn một trong các Mẫu bên dưới.');
      return;
    }

    setLoading(true);
    setError(null);

    try {
      // 1. Synthesize structured bot specifications using AI Synthesizer API
      const synthRes = await fetch(getApiUrl('/api/v1/crews/synthesize-from-prompt'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt: trimmed }),
      });

      if (!synthRes.ok) {
        const errData = await synthRes.json().catch(() => ({}));
        throw new Error(errData.detail || 'Không thể phân tích đặc tả Bot. Vui lòng kiểm tra lại cấu trúc prompt.');
      }

      const synthData = await synthRes.json();
      const bots = synthData.bots || [];

      if (!bots || bots.length === 0) {
        throw new Error('Không nhận diện được Bot nào từ nội dung. Hãy dùng cú pháp "Create a new Bot called..." hoặc bấm "📋 Mẫu Bot chuẩn".');
      }

      // 2. Persist each synthesized Bot into /employees
      for (const bot of bots) {
        const empPayload = {
          id: bot.id,
          name: bot.name,
          avatar: bot.avatar || '🤖',
          role_title: bot.role_title || bot.name,
          department: bot.department || defaultDepartment || 'Engineering',
          is_human: false,
          soul_markdown: bot.soul_markdown,
          allowed_tools: bot.access || ['read_file', 'write_file'],
          allowed_skills: bot.skill ? [bot.skill] : [],
          user_prefs: bot.remember ? { remember: bot.remember } : {},
          require_human_approval: bot.require_human_approval ?? true,
          responsibilities: [bot.one_job],
          non_goals: bot.description && bot.description !== bot.one_job ? [bot.description] : [],
          model: 'deepseek/deepseek-v4-flash',
        };

        const empRes = await fetch(getApiUrl('/employees'), {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(empPayload),
        });

        if (!empRes.ok) {
          const empErr = await empRes.json().catch(() => ({}));
          throw new Error(empErr.detail || `Không thể lưu Bot ${bot.name} vào hệ thống.`);
        }

        const createdBotItem: BotItem = {
          id: bot.id,
          name: bot.name,
          role_title: bot.role_title || bot.name,
          department: bot.department || defaultDepartment || 'Engineering',
          avatar: bot.avatar || '🤖',
          color: '#818cf8',
          one_job: bot.one_job,
          description: bot.description,
        };

        await onBotCreated(createdBotItem, bot);
      }
    } catch (err: any) {
      console.error('Failed to create bot from prompt:', err);
      setError(err?.message || 'Có lỗi xảy ra trong quá trình khởi tạo Tác tử AI.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      style={{
        padding: '14px 16px',
        borderRadius: '14px',
        background: 'var(--bg-color)',
        border: '1.5px solid rgba(99, 102, 241, 0.45)',
        marginBottom: '14px',
        display: 'flex',
        flexDirection: 'column',
        gap: '12px',
        boxShadow: '0 8px 24px rgba(0, 0, 0, 0.12), 0 0 0 1px rgba(99, 102, 241, 0.1)',
      }}
    >
      {/* Header */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <div
            style={{
              width: '26px',
              height: '26px',
              borderRadius: '7px',
              background: 'linear-gradient(135deg, #6366f1, #8b5cf6)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              color: '#fff',
            }}
          >
            <Sparkles size={14} />
          </div>
          <div>
            <div style={{ fontSize: '0.82rem', fontWeight: 700, color: 'var(--text-primary)' }}>
              Khởi tạo Tác tử AI (Bot) mới theo chuẩn Markdown & Prompt
            </div>
            <div style={{ fontSize: '0.68rem', color: 'var(--text-secondary)' }}>
              Mô tả đầy đủ One Job, Scope/Non-goals, Quyền Tools, Quy tắc phê duyệt và Bộ nhớ để tạo Agent hoàn chỉnh.
            </div>
          </div>
        </div>

        <button
          type="button"
          onClick={onCancel}
          style={{
            background: 'transparent',
            border: 'none',
            color: 'var(--text-secondary)',
            cursor: 'pointer',
            padding: '4px',
            borderRadius: '6px',
          }}
          title="Đóng form tạo Bot"
        >
          <X size={15} />
        </button>
      </div>

      {/* Snippets & Preset Buttons Bar */}
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexWrap: 'wrap',
          gap: '8px',
          padding: '6px 10px',
          background: 'var(--panel-bg)',
          borderRadius: '8px',
          border: '1px solid var(--border-color)',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
          <span style={{ fontSize: '0.68rem', fontWeight: 600, color: 'var(--text-secondary)' }}>
            Mẫu nhanh:
          </span>
          <button
            type="button"
            onClick={() => setPromptText(BOT_STANDARD_TEMPLATE)}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '4px',
              padding: '3px 8px',
              borderRadius: '6px',
              border: '1px solid rgba(99, 102, 241, 0.3)',
              background: 'rgba(99, 102, 241, 0.08)',
              color: '#818cf8',
              fontSize: '0.72rem',
              fontWeight: 600,
              cursor: 'pointer',
              transition: 'all 0.15s ease',
            }}
            title="Chèn mẫu cấu trúc Bot chuẩn"
          >
            <FileText size={11} />
            <span>📋 Mẫu Bot chuẩn</span>
          </button>

          {HIGH_ROI_PRESETS.map((preset) => (
            <button
              key={preset.label}
              type="button"
              onClick={() => setPromptText(preset.prompt)}
              style={{
                background: 'rgba(255, 255, 255, 0.05)',
                border: '1px solid var(--border-color)',
                borderRadius: '6px',
                padding: '3px 8px',
                fontSize: '0.7rem',
                color: 'var(--text-primary)',
                cursor: 'pointer',
                transition: 'all 0.15s ease',
              }}
              onMouseEnter={(e) => {
                e.currentTarget.style.borderColor = '#818cf8';
                e.currentTarget.style.color = '#818cf8';
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.borderColor = 'var(--border-color)';
                e.currentTarget.style.color = 'var(--text-primary)';
              }}
            >
              {preset.label}
            </button>
          ))}
        </div>

        <button
          type="button"
          onClick={() => setPromptText('')}
          disabled={!promptText}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '4px',
            padding: '3px 8px',
            borderRadius: '6px',
            border: '1px solid transparent',
            background: 'transparent',
            color: !promptText ? 'var(--text-secondary)' : '#ef4444',
            fontSize: '0.7rem',
            cursor: !promptText ? 'default' : 'pointer',
            opacity: !promptText ? 0.4 : 1,
          }}
        >
          <Trash2 size={11} />
          <span>🧹 Xóa</span>
        </button>
      </div>

      {/* Error Alert */}
      {error && (
        <div
          style={{
            padding: '8px 12px',
            borderRadius: '8px',
            background: 'rgba(239, 68, 68, 0.1)',
            border: '1px solid rgba(239, 68, 68, 0.3)',
            color: '#ef4444',
            fontSize: '0.76rem',
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
          }}
        >
          <AlertCircle size={15} style={{ flexShrink: 0 }} />
          <span style={{ flex: 1 }}>{error}</span>
          <button
            type="button"
            onClick={() => setError(null)}
            style={{ background: 'transparent', border: 'none', color: '#ef4444', cursor: 'pointer', padding: 0 }}
          >
            <X size={13} />
          </button>
        </div>
      )}

      {/* Textarea Header / Indicators */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', fontSize: '0.68rem', color: 'var(--text-secondary)' }}>
        <span style={{ fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.04em' }}>
          Đặc tả Tác tử AI (Markdown / Cú pháp chuẩn)
        </span>
        <span>
          {lineCount} dòng • {charCount} ký tự
        </span>
      </div>

      {/* Prompt Textarea */}
      <textarea
        value={promptText}
        onChange={(e) => setPromptText(e.target.value)}
        placeholder={`Create a new Bot called "[Tên Bot]".
Its one job: [Nhiệm vụ cốt lõi].
Description: [Phạm vi sở hữu & non-goals].
Access: read_file, write_file, web_search, terminal.
Approval rule: Luôn hỏi ý kiến trước khi gửi/sửa/xóa.
Remember: [Nguyên tắc & ngoại lệ].`}
        style={{
          width: '100%',
          minHeight: '150px',
          maxHeight: '260px',
          padding: '10px 12px',
          borderRadius: '8px',
          border: '1px solid var(--border-color)',
          background: 'var(--panel-bg)',
          color: 'var(--text-primary)',
          fontSize: '0.76rem',
          fontFamily: 'ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace',
          lineHeight: '1.5',
          resize: 'vertical',
          outline: 'none',
          transition: 'border-color 0.15s ease',
        }}
        onFocus={(e) => { e.currentTarget.style.borderColor = '#818cf8'; }}
        onBlur={(e) => { e.currentTarget.style.borderColor = 'var(--border-color)'; }}
      />

      {/* 4 Pillars Legend Bar (Matching Image 2) */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))',
          gap: '8px',
          padding: '8px 10px',
          background: 'rgba(99, 102, 241, 0.04)',
          borderRadius: '8px',
          border: '1px solid rgba(99, 102, 241, 0.15)',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'flex-start', gap: '6px' }}>
          <Target size={13} style={{ color: '#ef4444', flexShrink: 0, marginTop: '2px' }} />
          <div>
            <div style={{ fontSize: '0.7rem', fontWeight: 700, color: 'var(--text-primary)' }}>One Job</div>
            <div style={{ fontSize: '0.64rem', color: 'var(--text-secondary)' }}>Nhiệm vụ cốt lõi duy nhất</div>
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'flex-start', gap: '6px' }}>
          <Key size={13} style={{ color: '#f59e0b', flexShrink: 0, marginTop: '2px' }} />
          <div>
            <div style={{ fontSize: '0.7rem', fontWeight: 700, color: 'var(--text-primary)' }}>Access / Tools</div>
            <div style={{ fontSize: '0.64rem', color: 'var(--text-secondary)' }}>read, write, search, terminal</div>
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'flex-start', gap: '6px' }}>
          <Shield size={13} style={{ color: '#10b981', flexShrink: 0, marginTop: '2px' }} />
          <div>
            <div style={{ fontSize: '0.7rem', fontWeight: 700, color: 'var(--text-primary)' }}>Approval & Rules</div>
            <div style={{ fontSize: '0.64rem', color: 'var(--text-secondary)' }}>House Rules & xin phép người dùng</div>
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'flex-start', gap: '6px' }}>
          <Brain size={13} style={{ color: '#ec4899', flexShrink: 0, marginTop: '2px' }} />
          <div>
            <div style={{ fontSize: '0.7rem', fontWeight: 700, color: 'var(--text-primary)' }}>Remember & Skills</div>
            <div style={{ fontSize: '0.64rem', color: 'var(--text-secondary)' }}>Sở thích, ngoại lệ và kỹ năng</div>
          </div>
        </div>
      </div>

      {/* Footer Actions */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'flex-end', gap: '8px', paddingTop: '4px' }}>
        <button
          type="button"
          onClick={onCancel}
          disabled={loading}
          style={{
            padding: '6px 14px',
            borderRadius: '7px',
            border: '1px solid var(--border-color)',
            background: 'transparent',
            color: 'var(--text-secondary)',
            fontSize: '0.76rem',
            cursor: loading ? 'default' : 'pointer',
          }}
        >
          Hủy
        </button>

        <button
          type="button"
          onClick={handleCreateBot}
          disabled={loading || !promptText.trim()}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
            padding: '6px 16px',
            borderRadius: '7px',
            border: 'none',
            background: loading || !promptText.trim()
              ? 'rgba(99, 102, 241, 0.4)'
              : 'linear-gradient(135deg, #6366f1, #8b5cf6)',
            color: '#fff',
            fontSize: '0.76rem',
            fontWeight: 700,
            cursor: loading || !promptText.trim() ? 'default' : 'pointer',
            boxShadow: loading || !promptText.trim() ? 'none' : '0 2px 10px rgba(99, 102, 241, 0.35)',
            transition: 'all 0.15s ease',
          }}
        >
          {loading ? (
            <>
              <div
                style={{
                  width: '12px',
                  height: '12px',
                  border: '2px solid rgba(255, 255, 255, 0.3)',
                  borderTopColor: '#fff',
                  borderRadius: '50%',
                  animation: 'spin 0.8s linear infinite',
                }}
              />
              <span>Đang phân tích & tạo Agent...</span>
            </>
          ) : (
            <>
              <Zap size={13} />
              <span>⚡ Phân Tích & Thêm Vào Đội</span>
            </>
          )}
        </button>
      </div>
    </div>
  );
}

export default QuickBotPromptCreator;

