'use client';

import React, { useState, useEffect, useCallback } from 'react';
import {
  X,
  Sparkles,
  Bot,
  Zap,
  Sliders,
  ShieldCheck,
  CheckCircle2,
  AlertCircle,
  FileText,
  Wrench,
  Clock,
  Cpu,
  Layers,
  ArrowRight,
  Plus,
  Trash2,
  Lock
} from 'lucide-react';
import { getApiUrl } from '@/utils/api';
import { useAppModal } from '@/components/AppModalProvider';

interface CreateBotModalProps {
  isOpen: boolean;
  onClose: () => void;
  onCreated: (newEmployee: any) => void;
  onOpenAdvancedDetail?: (employee: any) => void;
  initialPrompt?: string;
  initialTemplate?: any;
}

const SUGGESTION_CHIPS = [
  { icon: '📊', label: 'Phân tích số liệu kinh doanh từ file Excel / CSV', prompt: 'Bot chuyên phân tích dữ liệu kinh doanh từ file Excel và CSV, tính toán chỉ số KPI và tóm tắt xu hướng doanh thu hàng tháng.' },
  { icon: '📝', label: 'Viết bài truyền thông & SEO đa kênh', prompt: 'Bot viết bài truyền thông, bài viết dài chuẩn SEO và tối ưu hóa từ khóa nội dung theo hướng dẫn phong cách của công ty.' },
  { icon: '🛡️', label: 'Soát lỗi code & kiểm thử bảo mật tự động', prompt: 'Bot kiểm tra chất lượng mã nguồn, phát hiện lỗ hổng bảo mật và đề xuất bản vá code tự động theo tiêu chuẩn clean code.' },
  { icon: '📑', label: 'Đọc tài liệu hợp đồng & tóm tắt rủi ro', prompt: 'Bot chuyên đọc các hợp đồng pháp lý PDF, trích xuất điều khoản nghĩa vụ thanh toán và cảnh báo rủi ro bồi thường.' },
];

const DEPARTMENTS = [
  'Engineering',
  'Research',
  'Content',
  'Sales',
  'Operations',
  'Management',
  'Design',
  'People',
  'Finance'
];

const AVAILABLE_TOOLS = [
  { id: 'read_file', label: 'Đọc file workspace (Read File)', icon: '📖' },
  { id: 'write_file', label: 'Ghi file workspace (Write File)', icon: '✏️' },
  { id: 'web_search', label: 'Tìm kiếm Web (Web Search)', icon: '🔍' },
  { id: 'terminal', label: 'Thực thi Terminal (Sandbox)', icon: '💻' },
  { id: 'memory', label: 'Truy vấn Bộ nhớ (Memory)', icon: '🧠' },
];

export default function CreateBotModal({
  isOpen,
  onClose,
  onCreated,
  onOpenAdvancedDetail,
  initialPrompt = '',
  initialTemplate = null
}: CreateBotModalProps) {
  const { showConfirm } = useAppModal();
  const [mode, setMode] = useState<'quick' | 'advanced'>('quick');

  // Quick Mode States
  const [prompt, setPrompt] = useState(initialPrompt);
  const [customName, setCustomName] = useState('');
  const [selectedDept, setSelectedDept] = useState('Operations');
  const [reviewBeforeSave, setReviewBeforeSave] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');
  const [loadingStepText, setLoadingStepText] = useState('Đang phân tích nhiệm vụ & sinh cấu hình an toàn...');

  // Advanced Mode States (Full 6-Tab Specification)
  const [advTab, setAdvTab] = useState<'identity' | 'boundaries' | 'soul' | 'tools' | 'governance'>('identity');
  const [advId, setAdvId] = useState('');
  const [advName, setAdvName] = useState('');
  const [advAvatar, setAdvAvatar] = useState('🤖');
  const [advRoleTitle, setAdvRoleTitle] = useState('Chuyên viên Tác vụ AI');
  const [advDept, setAdvDept] = useState('Operations');
  const [advSoul, setAdvSoul] = useState('');
  const [advResponsibilities, setAdvResponsibilities] = useState<string[]>([]);
  const [advNonGoals, setAdvNonGoals] = useState<string[]>([]);
  const [advWorkingFiles, setAdvWorkingFiles] = useState<string[]>(['state/working_notes.md']);
  const [advTools, setAdvTools] = useState<string[]>(['read_file', 'write_file', 'memory']);
  const [advExecutionMode, setAdvExecutionMode] = useState('SANDBOX_WRITE');
  const [advModel, setAdvModel] = useState('deepseek/deepseek-v4-flash');
  const [advTemp, setAdvTemp] = useState(0.2);
  const [advMaxIter, setAdvMaxIter] = useState(8);
  const [advApproval, setAdvApproval] = useState(false);

  // Temporary item inputs for lists in Advanced Mode
  const [newResp, setNewResp] = useState('');
  const [newNonGoal, setNewNonGoal] = useState('');
  const [newFile, setNewFile] = useState('');

  // Synchronize initial prompt when passed
  useEffect(() => {
    if (initialPrompt) {
      setPrompt(initialPrompt);
    }
    if (initialTemplate) {
      setCustomName(initialTemplate.name ? `${initialTemplate.name} (Tùy biến)` : '');
      if (initialTemplate.department) setSelectedDept(initialTemplate.department);
    }
  }, [initialPrompt, initialTemplate]);

  // Loading text cycler
  useEffect(() => {
    if (!generating) return;
    const steps = [
      'Đang phân tích mục tiêu & phân loại chuyên môn...',
      'Đang tối ưu ranh giới trách nhiệm & quyền hạn...',
      'Đang tích hợp Bộ quy tắc an toàn House Rules...',
      'Đang thiết lập môi trường sandbox & bộ nhớ...',
      'Đang hoàn tất kích hoạt nhân sự...'
    ];
    let idx = 0;
    const interval = setInterval(() => {
      idx = (idx + 1) % steps.length;
      setLoadingStepText(steps[idx]);
    }, 1200);
    return () => clearInterval(interval);
  }, [generating]);

  // Keyboard navigation
  const handleKeyDown = useCallback((e: KeyboardEvent) => {
    if (!isOpen) return;
    if (e.key === 'Escape') {
      if (prompt.trim().length > 25 && mode === 'quick') {
        showConfirm(
          'Đóng trình tạo Bot',
          'Bạn có thay đổi chưa lưu trong khung nhập. Bạn có chắc muốn đóng?',
          () => onClose(),
          undefined,
          { confirmText: 'Đóng', cancelText: 'Tiếp tục soạn', variant: 'warning' }
        );
      } else {
        onClose();
      }
    } else if ((e.metaKey || e.ctrlKey) && e.key === 'Enter') {
      if (mode === 'quick' && !generating && prompt.trim().length >= 4) {
        handleQuickCreate();
      }
    }
  }, [isOpen, prompt, mode, generating, onClose]);

  useEffect(() => {
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [handleKeyDown]);

  if (!isOpen) return null;

  const populateFromSpec = (spec: any) => {
    setAdvId(spec.id || `emp_${Math.random().toString(36).substring(2, 7)}`);
    setAdvName(spec.name || 'AI Specialist');
    setAdvAvatar(spec.avatar || '🤖');
    setAdvRoleTitle(spec.role_title || 'Chuyên viên Tác vụ AI');
    setAdvDept(spec.department || 'Operations');
    setAdvSoul(spec.soul_markdown || '');
    setAdvResponsibilities(Array.isArray(spec.responsibilities) ? spec.responsibilities : []);
    setAdvNonGoals(Array.isArray(spec.non_goals) ? spec.non_goals : []);
    setAdvWorkingFiles(Array.isArray(spec.working_state_files) ? spec.working_state_files : ['state/working_notes.md']);
    setAdvTools(Array.isArray(spec.allowed_tools) ? spec.allowed_tools : ['read_file', 'write_file', 'memory']);
    setAdvExecutionMode(spec.execution_mode || 'SANDBOX_WRITE');
    setAdvModel(spec.model || 'deepseek/deepseek-v4-flash');
    setAdvTemp(spec.temperature ?? 0.2);
    setAdvMaxIter(spec.max_iterations ?? 8);
    setAdvApproval(Boolean(spec.require_human_approval));
  };

  const handleQuickCreate = async () => {
    if (!prompt.trim() || prompt.trim().length < 4) {
      setErrorMsg('Vui lòng nhập ít nhất 4 ký tự mô tả mục tiêu của bot.');
      return;
    }
    setErrorMsg('');
    setGenerating(true);

    try {
      const res = await fetch(getApiUrl('/employees/generate-spec'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          prompt: prompt.trim(),
          suggested_name: customName.trim() || undefined,
          domain_hint: selectedDept
        })
      });

      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || 'Không thể sinh cấu hình bot từ mục tiêu.');
      }

      const data = await res.json();
      const spec = data.spec;

      if (reviewBeforeSave) {
        // Switch to advanced mode with prefilled spec
        populateFromSpec(spec);
        setMode('advanced');
        setGenerating(false);
        return;
      }

      // Directly save the synthesized employee
      const saveRes = await fetch(getApiUrl('/employees'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(spec)
      });

      if (!saveRes.ok) {
        const saveErr = await saveRes.json().catch(() => ({}));
        throw new Error(saveErr.detail || 'Không thể lưu nhân sự vào hệ thống.');
      }

      const savedData = await saveRes.json();
      onCreated(savedData.employee || spec);
      onClose();
    } catch (e: any) {
      console.error('Failed to create bot:', e);
      setErrorMsg(e.message || 'Lỗi xử lý khi tạo bot. Vui lòng thử lại.');
    } finally {
      setGenerating(false);
    }
  };

  const handleSaveAdvanced = async () => {
    if (!advName.trim()) {
      setErrorMsg('Tên nhân sự không được để trống.');
      return;
    }
    setErrorMsg('');
    setGenerating(true);

    const payload = {
      id: advId || `emp_${Math.random().toString(36).substring(2, 7)}`,
      name: advName.trim(),
      avatar: advAvatar,
      role_title: advRoleTitle.trim(),
      department: advDept,
      reports_to: null,
      is_human: false,
      soul_markdown: advSoul,
      input_expectation: `Nhận yêu cầu liên quan đến ${advRoleTitle}`,
      output_standards: 'Báo cáo Markdown chuẩn hóa, kiểm chứng thực tế.',
      responsibilities: advResponsibilities,
      non_goals: advNonGoals,
      working_state_files: advWorkingFiles,
      allowed_tools: advTools,
      allowed_skills: [],
      execution_mode: advExecutionMode,
      llm_provider: 'OpenRouter',
      model: advModel,
      fallback_model: '',
      temperature: advTemp,
      max_iterations: advMaxIter,
      token_budget_per_task: 50000,
      require_human_approval: advApproval
    };

    try {
      const res = await fetch(getApiUrl('/employees'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });

      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || 'Không thể lưu nhân sự.');
      }

      const savedData = await res.json();
      onCreated(savedData.employee || payload);
      onClose();
    } catch (e: any) {
      console.error('Advanced save failed:', e);
      setErrorMsg(e.message || 'Lỗi lưu thông tin nhân sự.');
    } finally {
      setGenerating(false);
    }
  };

  return (
    <div
      style={{
        position: 'fixed',
        top: 0,
        left: 0,
        right: 0,
        bottom: 0,
        backgroundColor: 'rgba(0, 0, 0, 0.65)',
        backdropFilter: 'blur(8px)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        zIndex: 9999,
        padding: '20px',
        animation: 'fadeIn 0.2s ease-out'
      }}
      onClick={e => {
        if (e.target === e.currentTarget && !generating) onClose();
      }}
    >
      <div
        style={{
          width: '100%',
          maxWidth: mode === 'quick' ? '680px' : '860px',
          maxHeight: '90vh',
          backgroundColor: 'var(--panel-bg, #ffffff)',
          border: '1px solid var(--border-color, #e2e8f0)',
          borderRadius: '16px',
          boxShadow: '0 24px 60px rgba(0, 0, 0, 0.3)',
          display: 'flex',
          flexDirection: 'column',
          overflow: 'hidden',
          transition: 'max-width 0.25s ease'
        }}
      >
        {/* Header with Mode Switcher */}
        <div
          style={{
            padding: '16px 20px',
            borderBottom: '1px solid var(--border-color, #e2e8f0)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            background: 'var(--bg-color, #f8fafc)'
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <div
              style={{
                width: '32px',
                height: '32px',
                borderRadius: '8px',
                background: mode === 'quick' ? 'linear-gradient(135deg, #10b981 0%, #059669 100%)' : '#6366f1',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                color: '#ffffff',
                boxShadow: '0 2px 8px rgba(16, 185, 129, 0.25)'
              }}
            >
              {mode === 'quick' ? <Sparkles size={18} /> : <Sliders size={18} />}
            </div>
            <div>
              <div style={{ fontWeight: 700, fontSize: '1rem', color: 'var(--text-primary)' }}>
                {mode === 'quick' ? 'Tạo Bot Nhanh bằng AI' : 'Cấu hình Bot Chuyên sâu (Advanced)'}
              </div>
              <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)' }}>
                {mode === 'quick'
                  ? 'Nhập 1 câu mô tả — AI tự động tạo Soul, Tools và Ranh giới an toàn'
                  : 'Kiểm soát chi tiết mọi tham số ranh giới, mô hình và công cụ'}
              </div>
            </div>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            {/* Mode Switcher Tabs */}
            <div
              style={{
                display: 'flex',
                background: 'var(--card-bg, #ffffff)',
                border: '1px solid var(--border-color, #e2e8f0)',
                borderRadius: '8px',
                padding: '2px'
              }}
            >
              <button
                type="button"
                onClick={() => setMode('quick')}
                disabled={generating}
                style={{
                  padding: '5px 12px',
                  borderRadius: '6px',
                  border: 'none',
                  fontSize: '0.8rem',
                  fontWeight: 600,
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '4px',
                  background: mode === 'quick' ? 'var(--accent-color, #10b981)' : 'transparent',
                  color: mode === 'quick' ? '#ffffff' : 'var(--text-secondary)',
                  transition: 'all 0.15s ease'
                }}
              >
                <Zap size={13} /> Tạo Nhanh
              </button>
              <button
                type="button"
                onClick={() => {
                  if (mode === 'quick' && !advName) {
                    populateFromSpec({
                      name: customName || 'Chuyên viên Tác vụ',
                      department: selectedDept,
                      soul_markdown: prompt ? `# Chuyên viên Tác vụ\n\n${prompt}` : ''
                    });
                  }
                  setMode('advanced');
                }}
                disabled={generating}
                style={{
                  padding: '5px 12px',
                  borderRadius: '6px',
                  border: 'none',
                  fontSize: '0.8rem',
                  fontWeight: 600,
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '4px',
                  background: mode === 'advanced' ? '#6366f1' : 'transparent',
                  color: mode === 'advanced' ? '#ffffff' : 'var(--text-secondary)',
                  transition: 'all 0.15s ease'
                }}
              >
                <Sliders size={13} /> Chuyên sâu
              </button>
            </div>

            <button
              onClick={onClose}
              disabled={generating}
              style={{
                background: 'transparent',
                border: 'none',
                color: 'var(--text-secondary)',
                cursor: 'pointer',
                padding: '6px',
                borderRadius: '6px',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center'
              }}
              title="Đóng (Esc)"
            >
              <X size={18} />
            </button>
          </div>
        </div>

        {/* Error Banner */}
        {errorMsg && (
          <div
            style={{
              padding: '10px 16px',
              backgroundColor: 'rgba(239, 68, 68, 0.1)',
              borderBottom: '1px solid rgba(239, 68, 68, 0.25)',
              color: '#ef4444',
              fontSize: '0.85rem',
              display: 'flex',
              alignItems: 'center',
              gap: '8px'
            }}
          >
            <AlertCircle size={16} />
            <span>{errorMsg}</span>
          </div>
        )}

        {/* Modal Body */}
        <div style={{ flex: 1, overflowY: 'auto', padding: '20px' }}>
          {mode === 'quick' ? (
            /* QUICK MODE */
            <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
              <div>
                <label
                  style={{
                    display: 'block',
                    fontSize: '0.85rem',
                    fontWeight: 700,
                    marginBottom: '8px',
                    color: 'var(--text-primary)'
                  }}
                >
                  Mục tiêu hoặc nhiệm vụ của Bot <span style={{ color: '#ef4444' }}>*</span>
                </label>
                <textarea
                  value={prompt}
                  onChange={e => setPrompt(e.target.value)}
                  placeholder="Mô tả mục tiêu của bot bằng tiếng Việt hoặc tiếng Anh (VD: Bot chuyên đọc hợp đồng pháp lý PDF, trích xuất nghĩa vụ thanh toán và cảnh báo điều khoản phạt rủi ro)..."
                  rows={4}
                  style={{
                    width: '100%',
                    padding: '12px 14px',
                    borderRadius: '10px',
                    border: '1.5px solid var(--border-color, #cbd5e1)',
                    backgroundColor: 'var(--bg-color, #ffffff)',
                    color: 'var(--text-primary)',
                    fontSize: '0.92rem',
                    lineHeight: '1.5',
                    resize: 'vertical',
                    boxSizing: 'border-box',
                    outline: 'none',
                    transition: 'border-color 0.2s'
                  }}
                  onFocus={e => e.currentTarget.style.borderColor = 'var(--accent-color, #10b981)'}
                  onBlur={e => e.currentTarget.style.borderColor = 'var(--border-color, #cbd5e1)'}
                />
                <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: '4px', fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
                  <span>Nhấn <b>Ctrl+Enter</b> hoặc <b>Cmd+Enter</b> để tạo nhanh</span>
                  <span>{prompt.length} ký tự (tối thiểu 4)</span>
                </div>
              </div>

              {/* Suggestion Chips */}
              <div>
                <div style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '8px' }}>
                  Gợi ý nhanh (Click để chọn):
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '8px' }}>
                  {SUGGESTION_CHIPS.map((chip, idx) => (
                    <button
                      key={idx}
                      type="button"
                      onClick={() => setPrompt(chip.prompt)}
                      style={{
                        padding: '8px 12px',
                        background: 'var(--card-bg, #f8fafc)',
                        border: '1px solid var(--border-color, #e2e8f0)',
                        borderRadius: '8px',
                        textAlign: 'left',
                        fontSize: '0.8rem',
                        color: 'var(--text-primary)',
                        cursor: 'pointer',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '8px',
                        transition: 'all 0.15s ease'
                      }}
                      onMouseEnter={e => {
                        e.currentTarget.style.borderColor = 'var(--accent-color, #10b981)';
                        e.currentTarget.style.background = 'rgba(16, 185, 129, 0.05)';
                      }}
                      onMouseLeave={e => {
                        e.currentTarget.style.borderColor = 'var(--border-color, #e2e8f0)';
                        e.currentTarget.style.background = 'var(--card-bg, #f8fafc)';
                      }}
                    >
                      <span style={{ fontSize: '1.1rem' }}>{chip.icon}</span>
                      <span style={{ flex: 1, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                        {chip.label}
                      </span>
                    </button>
                  ))}
                </div>
              </div>

              {/* Optional Name & Department */}
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                <div>
                  <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '4px' }}>
                    Tên Bot (Tùy chọn)
                  </label>
                  <input
                    type="text"
                    value={customName}
                    onChange={e => setCustomName(e.target.value)}
                    placeholder="VD: Legal Guard, Data Copilot..."
                    style={{
                      width: '100%',
                      padding: '8px 12px',
                      borderRadius: '8px',
                      border: '1px solid var(--border-color, #cbd5e1)',
                      backgroundColor: 'var(--bg-color, #ffffff)',
                      color: 'var(--text-primary)',
                      fontSize: '0.85rem',
                      boxSizing: 'border-box'
                    }}
                  />
                </div>
                <div>
                  <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '4px' }}>
                    Phòng ban gợi ý
                  </label>
                  <select
                    value={selectedDept}
                    onChange={e => setSelectedDept(e.target.value)}
                    style={{
                      width: '100%',
                      padding: '8px 12px',
                      borderRadius: '8px',
                      border: '1px solid var(--border-color, #cbd5e1)',
                      backgroundColor: 'var(--bg-color, #ffffff)',
                      color: 'var(--text-primary)',
                      fontSize: '0.85rem',
                      boxSizing: 'border-box'
                    }}
                  >
                    {DEPARTMENTS.map(d => (
                      <option key={d} value={d}>{d}</option>
                    ))}
                  </select>
                </div>
              </div>

              {/* Safety & Checkbox Options */}
              <div
                style={{
                  padding: '12px 14px',
                  background: 'rgba(16, 185, 129, 0.05)',
                  border: '1px solid rgba(16, 185, 129, 0.2)',
                  borderRadius: '10px',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  gap: '12px'
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '0.8rem', color: '#059669' }}>
                  <ShieldCheck size={18} />
                  <span><b>An toàn mặc định</b>: Tự động nhúng House Rules & giới hạn sandbox file.</span>
                </div>
                <label style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.8rem', color: 'var(--text-primary)', cursor: 'pointer' }}>
                  <input
                    type="checkbox"
                    checked={reviewBeforeSave}
                    onChange={e => setReviewBeforeSave(e.target.checked)}
                    style={{ cursor: 'pointer' }}
                  />
                  <span>Xem lại chi tiết trước khi lưu</span>
                </label>
              </div>
            </div>
          ) : (
            /* ADVANCED 6-TAB MODE */
            <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
              {/* Tab Navigation */}
              <div
                style={{
                  display: 'flex',
                  gap: '6px',
                  borderBottom: '1px solid var(--border-color, #e2e8f0)',
                  paddingBottom: '8px',
                  overflowX: 'auto'
                }}
              >
                {[
                  { id: 'identity', label: '1. Định danh', icon: Bot },
                  { id: 'boundaries', label: '2. Ranh giới', icon: Lock },
                  { id: 'soul', label: '3. Chỉ thị Soul', icon: FileText },
                  { id: 'tools', label: '4. Công cụ & Sandbox', icon: Wrench },
                  { id: 'governance', label: '5. Quản trị LLM', icon: Cpu },
                ].map(tab => {
                  const Icon = tab.icon;
                  const isActive = advTab === tab.id;
                  return (
                    <button
                      key={tab.id}
                      type="button"
                      onClick={() => setAdvTab(tab.id as any)}
                      style={{
                        padding: '6px 12px',
                        borderRadius: '6px',
                        border: 'none',
                        background: isActive ? 'rgba(99, 102, 241, 0.1)' : 'transparent',
                        color: isActive ? '#6366f1' : 'var(--text-secondary)',
                        fontWeight: isActive ? 700 : 500,
                        fontSize: '0.82rem',
                        cursor: 'pointer',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '6px',
                        whiteSpace: 'nowrap'
                      }}
                    >
                      <Icon size={14} />
                      {tab.label}
                    </button>
                  );
                })}
              </div>

              {/* Sub-tab 1: Identity */}
              {advTab === 'identity' && (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                  <div style={{ display: 'grid', gridTemplateColumns: '70px 1fr 1fr', gap: '10px' }}>
                    <div>
                      <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '4px' }}>Avatar</label>
                      <input
                        type="text"
                        value={advAvatar}
                        onChange={e => setAdvAvatar(e.target.value)}
                        style={{ width: '100%', padding: '8px', textAlign: 'center', fontSize: '1.2rem', borderRadius: '8px', border: '1px solid var(--border-color)', boxSizing: 'border-box' }}
                      />
                    </div>
                    <div>
                      <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '4px' }}>Tên Bot *</label>
                      <input
                        type="text"
                        value={advName}
                        onChange={e => setAdvName(e.target.value)}
                        placeholder="VD: Senior Developer"
                        style={{ width: '100%', padding: '8px 12px', borderRadius: '8px', border: '1px solid var(--border-color)', boxSizing: 'border-box' }}
                      />
                    </div>
                    <div>
                      <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '4px' }}>Chức danh (Role Title)</label>
                      <input
                        type="text"
                        value={advRoleTitle}
                        onChange={e => setAdvRoleTitle(e.target.value)}
                        placeholder="VD: Kỹ sư Phần mềm"
                        style={{ width: '100%', padding: '8px 12px', borderRadius: '8px', border: '1px solid var(--border-color)', boxSizing: 'border-box' }}
                      />
                    </div>
                  </div>

                  <div>
                    <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '4px' }}>Phòng ban</label>
                    <select
                      value={advDept}
                      onChange={e => setAdvDept(e.target.value)}
                      style={{ width: '100%', padding: '8px 12px', borderRadius: '8px', border: '1px solid var(--border-color)', boxSizing: 'border-box' }}
                    >
                      {DEPARTMENTS.map(d => (
                        <option key={d} value={d}>{d}</option>
                      ))}
                    </select>
                  </div>
                </div>
              )}

              {/* Sub-tab 2: Boundaries */}
              {advTab === 'boundaries' && (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
                  {/* Responsibilities */}
                  <div>
                    <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '4px' }}>
                      Trách nhiệm chính (Responsibilities)
                    </label>
                    <div style={{ display: 'flex', gap: '8px', marginBottom: '8px' }}>
                      <input
                        type="text"
                        value={newResp}
                        onChange={e => setNewResp(e.target.value)}
                        placeholder="Thêm trách nhiệm (VD: Tự động trích xuất bảng biểu từ PDF)..."
                        style={{ flex: 1, padding: '7px 10px', borderRadius: '6px', border: '1px solid var(--border-color)', fontSize: '0.82rem' }}
                        onKeyDown={e => {
                          if (e.key === 'Enter' && newResp.trim()) {
                            e.preventDefault();
                            setAdvResponsibilities([...advResponsibilities, newResp.trim()]);
                            setNewResp('');
                          }
                        }}
                      />
                      <button
                        type="button"
                        onClick={() => {
                          if (newResp.trim()) {
                            setAdvResponsibilities([...advResponsibilities, newResp.trim()]);
                            setNewResp('');
                          }
                        }}
                        style={{ padding: '7px 14px', background: 'var(--card-bg)', border: '1px solid var(--border-color)', borderRadius: '6px', cursor: 'pointer', fontSize: '0.8rem' }}
                      >
                        + Thêm
                      </button>
                    </div>
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
                      {advResponsibilities.map((r, i) => (
                        <span key={i} style={{ display: 'inline-flex', alignItems: 'center', gap: '6px', padding: '4px 8px', background: 'rgba(16, 185, 129, 0.1)', color: '#059669', borderRadius: '6px', fontSize: '0.78rem' }}>
                          {r}
                          <X size={12} style={{ cursor: 'pointer' }} onClick={() => setAdvResponsibilities(advResponsibilities.filter((_, idx) => idx !== i))} />
                        </span>
                      ))}
                    </div>
                  </div>

                  {/* Non-goals */}
                  <div>
                    <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '4px' }}>
                      Ranh giới cấm (Non-Goals)
                    </label>
                    <div style={{ display: 'flex', gap: '8px', marginBottom: '8px' }}>
                      <input
                        type="text"
                        value={newNonGoal}
                        onChange={e => setNewNonGoal(e.target.value)}
                        placeholder="Thêm ranh giới cấm (VD: Không bao giờ tự gửi email mà chưa duyệt)..."
                        style={{ flex: 1, padding: '7px 10px', borderRadius: '6px', border: '1px solid var(--border-color)', fontSize: '0.82rem' }}
                        onKeyDown={e => {
                          if (e.key === 'Enter' && newNonGoal.trim()) {
                            e.preventDefault();
                            setAdvNonGoals([...advNonGoals, newNonGoal.trim()]);
                            setNewNonGoal('');
                          }
                        }}
                      />
                      <button
                        type="button"
                        onClick={() => {
                          if (newNonGoal.trim()) {
                            setAdvNonGoals([...advNonGoals, newNonGoal.trim()]);
                            setNewNonGoal('');
                          }
                        }}
                        style={{ padding: '7px 14px', background: 'var(--card-bg)', border: '1px solid var(--border-color)', borderRadius: '6px', cursor: 'pointer', fontSize: '0.8rem' }}
                      >
                        + Thêm
                      </button>
                    </div>
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
                      {advNonGoals.map((ng, i) => (
                        <span key={i} style={{ display: 'inline-flex', alignItems: 'center', gap: '6px', padding: '4px 8px', background: 'rgba(239, 68, 68, 0.1)', color: '#ef4444', borderRadius: '6px', fontSize: '0.78rem' }}>
                          {ng}
                          <X size={12} style={{ cursor: 'pointer' }} onClick={() => setAdvNonGoals(advNonGoals.filter((_, idx) => idx !== i))} />
                        </span>
                      ))}
                    </div>
                  </div>
                </div>
              )}

              {/* Sub-tab 3: Soul */}
              {advTab === 'soul' && (
                <div>
                  <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '6px' }}>
                    Chỉ thị Hệ thống cốt lõi (Soul Markdown)
                  </label>
                  <textarea
                    value={advSoul}
                    onChange={e => setAdvSoul(e.target.value)}
                    rows={8}
                    style={{
                      width: '100%',
                      padding: '10px 12px',
                      borderRadius: '8px',
                      border: '1px solid var(--border-color)',
                      fontFamily: 'monospace',
                      fontSize: '0.82rem',
                      lineHeight: '1.4',
                      boxSizing: 'border-box'
                    }}
                  />
                </div>
              )}

              {/* Sub-tab 4: Tools */}
              {advTab === 'tools' && (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
                  <div>
                    <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '8px' }}>
                      Công cụ được phép sử dụng (Allowed Tools)
                    </label>
                    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px' }}>
                      {AVAILABLE_TOOLS.map(t => {
                        const checked = advTools.includes(t.id);
                        return (
                          <label
                            key={t.id}
                            style={{
                              padding: '8px 12px',
                              background: checked ? 'rgba(16, 185, 129, 0.05)' : 'var(--card-bg)',
                              border: checked ? '1px solid #10b981' : '1px solid var(--border-color)',
                              borderRadius: '8px',
                              display: 'flex',
                              alignItems: 'center',
                              gap: '8px',
                              cursor: 'pointer',
                              fontSize: '0.82rem'
                            }}
                          >
                            <input
                              type="checkbox"
                              checked={checked}
                              onChange={() => {
                                if (checked) {
                                  setAdvTools(advTools.filter(x => x !== t.id));
                                } else {
                                  setAdvTools([...advTools, t.id]);
                                }
                              }}
                            />
                            <span>{t.icon}</span>
                            <span>{t.label}</span>
                          </label>
                        );
                      })}
                    </div>
                  </div>

                  <div>
                    <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '6px' }}>
                      Chế độ Sandbox (Execution Mode)
                    </label>
                    <select
                      value={advExecutionMode}
                      onChange={e => setAdvExecutionMode(e.target.value)}
                      style={{ width: '100%', padding: '8px 12px', borderRadius: '8px', border: '1px solid var(--border-color)', boxSizing: 'border-box' }}
                    >
                      <option value="SANDBOX_WRITE">SANDBOX_WRITE (Ghi file chỉ trong thư mục an toàn)</option>
                      <option value="SANDBOX_READ">SANDBOX_READ (Chỉ đọc, không cho phép ghi file)</option>
                      <option value="DIRECT">DIRECT (Quyền hạn đầy đủ - Cần phê duyệt)</option>
                    </select>
                  </div>
                </div>
              )}

              {/* Sub-tab 5: Governance */}
              {advTab === 'governance' && (
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                  <div>
                    <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '4px' }}>Mô hình LLM chính</label>
                    <input
                      type="text"
                      value={advModel}
                      onChange={e => setAdvModel(e.target.value)}
                      style={{ width: '100%', padding: '8px 12px', borderRadius: '8px', border: '1px solid var(--border-color)', boxSizing: 'border-box' }}
                    />
                  </div>
                  <div>
                    <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '4px' }}>Nhiệt độ (Temperature: {advTemp})</label>
                    <input
                      type="range"
                      min="0.0"
                      max="1.0"
                      step="0.05"
                      value={advTemp}
                      onChange={e => setAdvTemp(parseFloat(e.target.value))}
                      style={{ width: '100%', marginTop: '6px' }}
                    />
                  </div>
                  <div>
                    <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '4px' }}>Giới hạn vòng lặp (Max Iterations)</label>
                    <input
                      type="number"
                      min="1"
                      max="30"
                      value={advMaxIter}
                      onChange={e => setAdvMaxIter(parseInt(e.target.value) || 8)}
                      style={{ width: '100%', padding: '8px 12px', borderRadius: '8px', border: '1px solid var(--border-color)', boxSizing: 'border-box' }}
                    />
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', marginTop: '16px' }}>
                    <label style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '0.82rem', cursor: 'pointer' }}>
                      <input
                        type="checkbox"
                        checked={advApproval}
                        onChange={e => setAdvApproval(e.target.checked)}
                      />
                      <span>Bắt buộc con người phê duyệt (Require Approval)</span>
                    </label>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Modal Footer */}
        <div
          style={{
            padding: '14px 20px',
            borderTop: '1px solid var(--border-color, #e2e8f0)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            background: 'var(--bg-color, #f8fafc)'
          }}
        >
          <button
            type="button"
            onClick={onClose}
            disabled={generating}
            style={{
              padding: '8px 16px',
              borderRadius: '8px',
              border: '1px solid var(--border-color, #cbd5e1)',
              background: 'transparent',
              color: 'var(--text-primary)',
              fontSize: '0.85rem',
              fontWeight: 600,
              cursor: 'pointer'
            }}
          >
            Hủy
          </button>

          {mode === 'quick' ? (
            <button
              type="button"
              onClick={handleQuickCreate}
              disabled={generating || prompt.trim().length < 4}
              style={{
                padding: '9px 20px',
                borderRadius: '8px',
                border: 'none',
                background: generating || prompt.trim().length < 4
                  ? 'var(--border-color, #cbd5e1)'
                  : 'linear-gradient(135deg, #10b981 0%, #059669 100%)',
                color: '#ffffff',
                fontSize: '0.9rem',
                fontWeight: 700,
                cursor: generating || prompt.trim().length < 4 ? 'not-allowed' : 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                boxShadow: generating || prompt.trim().length < 4 ? 'none' : '0 4px 14px rgba(16, 185, 129, 0.35)',
                transition: 'all 0.15s ease'
              }}
            >
              {generating ? (
                <>
                  <Sparkles size={16} className="animate-spin" />
                  <span>{loadingStepText}</span>
                </>
              ) : (
                <>
                  <Sparkles size={16} />
                  <span>{reviewBeforeSave ? 'Tiếp tục tinh chỉnh' : 'Tạo Bot Tự Động (5 giây)'}</span>
                </>
              )}
            </button>
          ) : (
            <button
              type="button"
              onClick={handleSaveAdvanced}
              disabled={generating || !advName.trim()}
              style={{
                padding: '9px 20px',
                borderRadius: '8px',
                border: 'none',
                background: generating || !advName.trim()
                  ? 'var(--border-color, #cbd5e1)'
                  : 'linear-gradient(135deg, #6366f1 0%, #4f46e5 100%)',
                color: '#ffffff',
                fontSize: '0.9rem',
                fontWeight: 700,
                cursor: generating || !advName.trim() ? 'not-allowed' : 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                boxShadow: generating || !advName.trim() ? 'none' : '0 4px 14px rgba(99, 102, 241, 0.35)'
              }}
            >
              <CheckCircle2 size={16} />
              <span>Lưu & Kích hoạt Bot</span>
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
