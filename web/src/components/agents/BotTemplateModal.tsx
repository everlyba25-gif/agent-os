'use client';

import React, { useState, useEffect, useMemo } from 'react';
import {
  X,
  Search,
  Sparkles,
  Bot,
  ShieldCheck,
  ShieldAlert,
  Clock,
  Wrench,
  CheckCircle2,
  Layers,
  ArrowRight,
  Briefcase,
  Zap,
  Copy,
  Sliders,
  Loader2
} from 'lucide-react';
import { getApiUrl } from '@/utils/api';
import { clearWorkforceCache } from '@/utils/workforce-api';

export interface BotRoutineDef {
  id: string;
  title: string;
  description: string;
  cron_expression: string;
  deliver_to: string;
  default_enabled: boolean;
}

export interface BotTemplate {
  id: string;
  name: string;
  avatar: string;
  role_title: string;
  department: string;
  pack?: string;
  deprecated?: boolean;
  subsumed_by?: string;
  tagline: string;
  role_summary: string;
  responsibilities: string[];
  non_goals: string[];
  working_state_files: string[];
  user_prefs_schema: Record<string, any>;
  allowed_skills: string[];
  routines: BotRoutineDef[];
  allowed_tools: string[];
  execution_mode: string;
  llm_provider: string;
  model: string;
  temperature: number;
}

interface BotTemplateModalProps {
  isOpen: boolean;
  onClose: () => void;
  onHired: (newEmployee: any) => void;
  onRemix?: (template: BotTemplate) => void;
  onOpenArchetypes?: () => void;
}

const SOLUTION_PACKS = [
  { id: 'all', label: 'Tất cả' },
  { id: 'engineering', label: '💻 Kỹ thuật & Dev' },
  { id: 'research', label: '📚 Nghiên cứu & Tri thức' },
  { id: 'content', label: '✍️ Nội dung & Marketing' },
  { id: 'business', label: '💼 Kinh doanh & Vận hành' },
  { id: 'personal', label: '🎯 Cá nhân & Solo' },
];

const DEPT_COLORS: Record<string, { bg: string; text: string; border: string }> = {
  Management: { bg: 'rgba(99, 102, 241, 0.1)', text: '#6366f1', border: 'rgba(99, 102, 241, 0.25)' },
  Research: { bg: 'rgba(139, 92, 246, 0.1)', text: '#7c3aed', border: 'rgba(139, 92, 246, 0.25)' },
  Content: { bg: 'rgba(16, 185, 129, 0.1)', text: '#059669', border: 'rgba(16, 185, 129, 0.25)' },
  Sales: { bg: 'rgba(234, 88, 12, 0.1)', text: '#ea580c', border: 'rgba(234, 88, 12, 0.25)' },
  Engineering: { bg: 'rgba(59, 130, 246, 0.1)', text: '#2563eb', border: 'rgba(59, 130, 246, 0.25)' },
  Design: { bg: 'rgba(236, 72, 153, 0.1)', text: '#ec4899', border: 'rgba(236, 72, 153, 0.25)' },
  People: { bg: 'rgba(20, 184, 166, 0.1)', text: '#0d9488', border: 'rgba(20, 184, 166, 0.25)' },
  Finance: { bg: 'rgba(245, 158, 11, 0.1)', text: '#d97706', border: 'rgba(245, 158, 11, 0.25)' },
  Operations: { bg: 'rgba(14, 165, 233, 0.1)', text: '#0284c7', border: 'rgba(14, 165, 233, 0.25)' },
  Product: { bg: 'rgba(245, 158, 11, 0.1)', text: '#d97706', border: 'rgba(245, 158, 11, 0.25)' },
  Legal: { bg: 'rgba(239, 68, 68, 0.1)', text: '#dc2626', border: 'rgba(239, 68, 68, 0.25)' },
  Support: { bg: 'rgba(16, 185, 129, 0.1)', text: '#10b981', border: 'rgba(16, 185, 129, 0.25)' },
};

export default function BotTemplateModal({ isOpen, onClose, onHired, onRemix, onOpenArchetypes }: BotTemplateModalProps) {
  const [templates, setTemplates] = useState<BotTemplate[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedPack, setSelectedPack] = useState('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [previewTemplate, setPreviewTemplate] = useState<BotTemplate | null>(null);
  
  // Hiring Form State
  const [isHiring, setIsHiring] = useState(false);
  const [hireCustomName, setHireCustomName] = useState('');
  const [hireDepartment, setHireDepartment] = useState('');
  const [enableRoutines, setEnableRoutines] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');

  useEffect(() => {
    if (!isOpen) return;
    setLoading(true);
    fetch(getApiUrl('/employees/templates'))
      .then(res => res.json())
      .then(data => {
        setTemplates(data.templates || []);
        if (data.templates && data.templates.length > 0) {
          setPreviewTemplate(data.templates[0]);
        }
      })
      .catch(err => {
        console.error('Failed to load templates:', err);
      })
      .finally(() => setLoading(false));
  }, [isOpen]);

  const filteredTemplates = useMemo(() => {
    return templates.filter(t => {
      const p = (t.pack || '').toLowerCase();
      const d = (t.department || '').toLowerCase();
      const tid = (t.id || '').toLowerCase();

      let matchPack = selectedPack === 'all';
      if (!matchPack) {
        if (selectedPack === 'personal') {
          matchPack = p === 'personal' || tid.includes('personal') || d.includes('personal');
        } else if (selectedPack === 'engineering') {
          matchPack = p === 'engineering' || ['engineering', 'design'].includes(d);
        } else if (selectedPack === 'research') {
          matchPack = p === 'research' || d === 'research';
        } else if (selectedPack === 'content') {
          matchPack = p === 'content' || d === 'content';
        } else if (selectedPack === 'business') {
          matchPack = p === 'business' || ['sales', 'management', 'operations', 'people', 'finance', 'legal', 'support', 'product'].includes(d);
        }
      }

      const matchQuery = !searchQuery ||
        t.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
        t.role_title.toLowerCase().includes(searchQuery.toLowerCase()) ||
        t.tagline.toLowerCase().includes(searchQuery.toLowerCase()) ||
        (t.role_summary && t.role_summary.toLowerCase().includes(searchQuery.toLowerCase()));

      return matchPack && matchQuery;
    });
  }, [templates, selectedPack, searchQuery]);

  const handleStartHire = (tpl: BotTemplate) => {
    setPreviewTemplate(tpl);
    setHireCustomName(tpl.name);
    setHireDepartment(tpl.department);
    setEnableRoutines(tpl.routines && tpl.routines.length > 0);
    setIsHiring(true);
    setErrorMsg('');
  };

  const handleQuickInstantHire = async (tpl: BotTemplate) => {
    setSubmitting(true);
    setErrorMsg('');
    try {
      const res = await fetch(getApiUrl(`/employees/templates/${tpl.id}/instantiate`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          custom_name: tpl.name,
          department: tpl.department,
          enable_routines: tpl.routines && tpl.routines.length > 0
        })
      });
      if (res.ok) {
        const d = await res.json();
        clearWorkforceCache();
        if (typeof window !== 'undefined') {
          window.dispatchEvent(new CustomEvent('workforce-updated'));
          window.dispatchEvent(new CustomEvent('agent-profiles-updated'));
        }
        onClose();
        if (onHired) onHired(d.employee);
      } else {
        const err = await res.json().catch(() => ({}));
        setErrorMsg(err.detail || 'Không thể tuyển dụng nhân sự');
      }
    } catch (e: any) {
      setErrorMsg('Lỗi kết nối khi tuyển dụng nhân sự');
    } finally {
      setSubmitting(false);
    }
  };

  const handleConfirmHire = async () => {
    if (!previewTemplate) return;
    setSubmitting(true);
    setErrorMsg('');
    try {
      const res = await fetch(getApiUrl(`/employees/templates/${previewTemplate.id}/instantiate`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          custom_name: hireCustomName || previewTemplate.name,
          department: hireDepartment || previewTemplate.department,
          enable_routines: enableRoutines,
        })
      });

      if (res.ok) {
        const d = await res.json();
        clearWorkforceCache();
        if (typeof window !== 'undefined') {
          window.dispatchEvent(new CustomEvent('workforce-updated'));
          window.dispatchEvent(new CustomEvent('agent-profiles-updated'));
        }
        setIsHiring(false);
        onClose();
        if (onHired) onHired(d.employee);
      } else {
        const err = await res.json().catch(() => ({}));
        setErrorMsg(err.detail || 'Không thể tuyển dụng nhân sự từ mẫu');
      }
    } catch (e: any) {
      setErrorMsg('Lỗi kết nối khi tuyển dụng nhân sự');
    } finally {
      setSubmitting(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div style={{
      position: 'fixed',
      inset: 0,
      background: 'rgba(15, 23, 42, 0.65)',
      backdropFilter: 'blur(6px)',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      zIndex: 1000,
      padding: '20px'
    }}>
      <div style={{
        background: 'var(--card-bg, #ffffff)',
        width: '100%',
        maxWidth: '1200px',
        height: '88vh',
        borderRadius: '16px',
        border: '1px solid var(--border-color, #e2e8f0)',
        boxShadow: '0 25px 50px -12px rgba(0, 0, 0, 0.25)',
        display: 'flex',
        flexDirection: 'column',
        overflow: 'hidden'
      }}>
        {/* Modal Header */}
        <div style={{
          padding: '18px 24px',
          borderBottom: '1px solid var(--border-color, #e2e8f0)',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          background: 'var(--panel-bg, #f8fafc)'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <div style={{
              width: '36px',
              height: '36px',
              borderRadius: '10px',
              background: 'linear-gradient(135deg, #6366f1 0%, #4f46e5 100%)',
              color: '#ffffff',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              boxShadow: '0 2px 6px rgba(99, 102, 241, 0.3)'
            }}>
              <Sparkles size={20} />
            </div>
            <div>
              <h2 style={{ margin: 0, fontSize: '1.25rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                Thư Viện Bot Doanh Nghiệp Chuẩn Hóa
              </h2>
              <p style={{ margin: '2px 0 0', fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
                Chọn bot chuyên môn đã được chuẩn hóa ranh giới, quy trình SOP và lịch trình tự động để tuyển vào công ty.
              </p>
              {onOpenArchetypes && (
                <button
                  type="button"
                  onClick={onOpenArchetypes}
                  style={{
                    display: 'inline-flex',
                    alignItems: 'center',
                    gap: '6px',
                    fontSize: '0.78rem',
                    fontWeight: 600,
                    color: '#6366f1',
                    background: 'rgba(99, 102, 241, 0.1)',
                    border: '1px solid rgba(99, 102, 241, 0.25)',
                    padding: '3px 8px',
                    borderRadius: '6px',
                    cursor: 'pointer',
                    marginTop: '6px'
                  }}
                >
                  <Sparkles size={13} />
                  <span>Hoặc tuyển trọn gói theo Mô hình Doanh nghiệp (1-Click Squad) →</span>
                </button>
              )}
            </div>
          </div>
          <button
            onClick={onClose}
            style={{
              background: 'transparent',
              border: 'none',
              cursor: 'pointer',
              color: 'var(--text-secondary)',
              padding: '6px',
              borderRadius: '8px'
            }}
          >
            <X size={20} />
          </button>
        </div>

        {/* Toolbar: Solution Packs & Search */}
        <div style={{
          padding: '12px 24px',
          borderBottom: '1px solid var(--border-color, #e2e8f0)',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          gap: '16px',
          flexWrap: 'wrap',
          background: 'var(--panel-bg, #f8fafc)'
        }}>
          {/* Solution Packs */}
          <div style={{ display: 'flex', gap: '6px', overflowX: 'auto', paddingBottom: '2px' }}>
            {SOLUTION_PACKS.map(pack => (
              <button
                key={pack.id}
                onClick={() => setSelectedPack(pack.id)}
                style={{
                  padding: '6px 14px',
                  borderRadius: '20px',
                  border: selectedPack === pack.id ? '1px solid #6366f1' : '1px solid var(--border-color, #e2e8f0)',
                  background: selectedPack === pack.id ? 'rgba(99, 102, 241, 0.1)' : 'transparent',
                  color: selectedPack === pack.id ? '#6366f1' : 'var(--text-secondary)',
                  fontWeight: selectedPack === pack.id ? 700 : 500,
                  fontSize: '0.82rem',
                  cursor: 'pointer',
                  whiteSpace: 'nowrap',
                  transition: 'all 0.15s ease'
                }}
              >
                {pack.label}
              </button>
            ))}
          </div>

          {/* Search bar */}
          <div style={{ position: 'relative', width: '260px' }}>
            <Search size={16} style={{ position: 'absolute', left: '10px', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-secondary)' }} />
            <input
              type="text"
              placeholder="Tìm bot mẫu..."
              value={searchQuery}
              onChange={e => setSearchQuery(e.target.value)}
              style={{
                width: '100%',
                padding: '7px 12px 7px 32px',
                borderRadius: '8px',
                border: '1px solid var(--border-color, #e2e8f0)',
                background: 'var(--bg-color, #ffffff)',
                color: 'var(--text-primary)',
                fontSize: '0.85rem',
                outline: 'none'
              }}
            />
          </div>
        </div>

        {/* Modal Body: Split view (Left: Templates list, Right: Deep preview & Hire action) */}
        <div style={{ flex: 1, display: 'flex', overflow: 'hidden' }}>
          {/* LEFT: Template Cards List */}
          <div style={{
            width: '45%',
            borderRight: '1px solid var(--border-color, #e2e8f0)',
            overflowY: 'auto',
            padding: '16px',
            display: 'flex',
            flexDirection: 'column',
            gap: '12px'
          }}>
            {loading ? (
              <div style={{ textAlign: 'center', padding: '40px', color: 'var(--text-secondary)' }}>
                Đang tải danh mục bot...
              </div>
            ) : filteredTemplates.length === 0 ? (
              <div style={{ textAlign: 'center', padding: '40px', color: 'var(--text-secondary)' }}>
                Không tìm thấy mẫu bot phù hợp với tiêu chí lọc.
              </div>
            ) : (
              filteredTemplates.map(tpl => {
                const isSelected = previewTemplate?.id === tpl.id;
                const deptStyle = DEPT_COLORS[tpl.department] || { bg: 'rgba(100, 116, 139, 0.1)', text: '#64748b', border: 'rgba(100, 116, 139, 0.25)' };

                return (
                  <div
                    key={tpl.id}
                    onClick={() => {
                      setPreviewTemplate(tpl);
                      setIsHiring(false);
                    }}
                    style={{
                      padding: '16px',
                      borderRadius: '12px',
                      border: isSelected ? '2px solid #6366f1' : '1px solid var(--border-color, #e2e8f0)',
                      background: isSelected ? 'rgba(99, 102, 241, 0.04)' : 'var(--card-bg, #ffffff)',
                      cursor: 'pointer',
                      display: 'flex',
                      flexDirection: 'column',
                      gap: '10px',
                      transition: 'all 0.15s ease',
                      boxShadow: isSelected ? '0 4px 12px rgba(99, 102, 241, 0.1)' : '0 1px 3px rgba(0,0,0,0.02)'
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                      <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
                        <span style={{ fontSize: '1.6rem' }}>{tpl.avatar}</span>
                        <div>
                          <div style={{ fontWeight: 700, fontSize: '0.98rem', color: 'var(--text-primary)' }}>{tpl.name}</div>
                          <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>{tpl.role_title}</div>
                        </div>
                      </div>
                      <div style={{ display: 'flex', gap: '4px', alignItems: 'center' }}>
                        {tpl.deprecated && (
                          <span style={{
                            fontSize: '0.68rem',
                            fontWeight: 600,
                            padding: '2px 6px',
                            borderRadius: '10px',
                            background: 'rgba(239, 68, 68, 0.08)',
                            color: '#dc2626',
                            border: '1px solid rgba(239, 68, 68, 0.2)'
                          }}>
                            Kế thừa
                          </span>
                        )}
                        <span style={{
                          fontSize: '0.72rem',
                          fontWeight: 700,
                          padding: '2px 8px',
                          borderRadius: '12px',
                          background: deptStyle.bg,
                          color: deptStyle.text,
                          border: `1px solid ${deptStyle.border}`
                        }}>
                          {tpl.department}
                        </span>
                      </div>
                    </div>

                    <p style={{ margin: 0, fontSize: '0.82rem', color: 'var(--text-secondary)', lineHeight: 1.4 }}>
                      {tpl.tagline}
                    </p>

                    {/* 4 Pillars Mini Strip */}
                    <div style={{ display: 'flex', gap: '10px', fontSize: '0.75rem', color: 'var(--text-secondary)', paddingTop: '6px', borderTop: '1px dashed var(--border-color, #e2e8f0)' }}>
                      <span style={{ display: 'flex', alignItems: 'center', gap: '3px' }}>
                        <ShieldCheck size={12} color="#16a34a" /> {tpl.responsibilities?.length || 0} nhiệm vụ
                      </span>
                      <span style={{ display: 'flex', alignItems: 'center', gap: '3px' }}>
                        <ShieldAlert size={12} color="#e11d48" /> {tpl.non_goals?.length || 0} ranh giới cấm
                      </span>
                      {tpl.routines && tpl.routines.length > 0 && (
                        <span style={{ display: 'flex', alignItems: 'center', gap: '3px', color: '#6366f1' }}>
                          <Clock size={12} /> Tự động
                        </span>
                      )}
                    </div>

                    {/* 1-Click Action Buttons on Card */}
                    <div style={{ display: 'flex', gap: '8px', marginTop: '2px', paddingTop: '8px', borderTop: '1px solid var(--border-color, #f1f5f9)' }}>
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          handleQuickInstantHire(tpl);
                        }}
                        style={{
                          flex: 1,
                          padding: '6px 10px',
                          background: 'linear-gradient(135deg, #10b981 0%, #059669 100%)',
                          color: '#ffffff',
                          border: 'none',
                          borderRadius: '6px',
                          fontWeight: 700,
                          fontSize: '0.78rem',
                          cursor: 'pointer',
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'center',
                          gap: '4px'
                        }}
                        title="Tuyển ngay bot này vào đội ngũ với cấu hình chuẩn"
                      >
                        <Sparkles size={12} /> Tuyển Ngay
                      </button>
                      {onRemix && (
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            onRemix(tpl);
                          }}
                          style={{
                            padding: '6px 10px',
                            background: 'rgba(99, 102, 241, 0.08)',
                            color: '#6366f1',
                            border: '1px solid rgba(99, 102, 241, 0.25)',
                            borderRadius: '6px',
                            fontWeight: 600,
                            fontSize: '0.78rem',
                            cursor: 'pointer',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            gap: '4px'
                          }}
                          title="Tùy biến prompt của bot này trong Quick Mode"
                        >
                          <Zap size={12} /> Remix
                        </button>
                      )}
                    </div>
                  </div>
                );
              })
            )}
          </div>

          {/* RIGHT: Detailed Inspector & Instant Hire Panel */}
          <div style={{ width: '55%', overflowY: 'auto', padding: '24px', background: 'var(--panel-bg, #fafafa)' }}>
            {previewTemplate ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
                {/* Header Card */}
                <div style={{
                  padding: '20px',
                  background: 'var(--card-bg, #ffffff)',
                  borderRadius: '14px',
                  border: '1px solid var(--border-color, #e2e8f0)',
                  boxShadow: '0 2px 8px rgba(0,0,0,0.04)'
                }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                    <div style={{ display: 'flex', gap: '14px', alignItems: 'center' }}>
                      <span style={{ fontSize: '2.4rem' }}>{previewTemplate.avatar}</span>
                      <div>
                        <h3 style={{ margin: 0, fontSize: '1.3rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                          {previewTemplate.name}
                        </h3>
                        <p style={{ margin: '2px 0 0', fontSize: '0.88rem', color: 'var(--text-secondary)' }}>
                          {previewTemplate.role_title} • {previewTemplate.department}
                        </p>
                      </div>
                    </div>

                    {!isHiring && (
                      <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                        <button
                          type="button"
                          disabled={submitting}
                          onClick={() => handleQuickInstantHire(previewTemplate)}
                          style={{
                            padding: '9px 18px',
                            background: 'linear-gradient(135deg, #10b981 0%, #059669 100%)',
                            color: '#ffffff',
                            border: 'none',
                            borderRadius: '8px',
                            fontWeight: 700,
                            fontSize: '0.9rem',
                            cursor: submitting ? 'not-allowed' : 'pointer',
                            display: 'flex',
                            alignItems: 'center',
                            gap: '6px',
                            boxShadow: '0 3px 10px rgba(16, 185, 129, 0.3)',
                            opacity: submitting ? 0.75 : 1
                          }}
                          title="Tuyển dụng ngay tác nhân này với 1 click"
                        >
                          {submitting ? (
                            <>
                              <Loader2 size={16} className="spinning" /> Đang tuyển...
                            </>
                          ) : (
                            <>
                              <Sparkles size={16} /> Tuyển Ngay
                            </>
                          )}
                        </button>

                        <button
                          type="button"
                          disabled={submitting}
                          onClick={() => handleStartHire(previewTemplate)}
                          style={{
                            padding: '9px 14px',
                            background: 'rgba(16, 185, 129, 0.08)',
                            color: '#059669',
                            border: '1px solid rgba(16, 185, 129, 0.3)',
                            borderRadius: '8px',
                            fontWeight: 600,
                            fontSize: '0.88rem',
                            cursor: submitting ? 'not-allowed' : 'pointer',
                            display: 'flex',
                            alignItems: 'center',
                            gap: '6px'
                          }}
                          title="Chỉnh sửa tên, phòng ban hoặc kích hoạt lịch trình trước khi tuyển"
                        >
                          <Sliders size={15} /> Tùy biến & Tuyển
                        </button>

                        {onRemix && (
                          <button
                            type="button"
                            onClick={() => onRemix(previewTemplate)}
                            style={{
                              padding: '9px 14px',
                              background: 'rgba(99, 102, 241, 0.08)',
                              color: '#6366f1',
                              border: '1px solid rgba(99, 102, 241, 0.25)',
                              borderRadius: '8px',
                              fontWeight: 600,
                              fontSize: '0.88rem',
                              cursor: 'pointer',
                              display: 'flex',
                              alignItems: 'center',
                              gap: '6px'
                            }}
                            title="Tùy biến prompt của mẫu này trong Quick Mode"
                          >
                            <Zap size={15} /> Tùy biến (Remix)
                          </button>
                        )}
                      </div>
                    )}
                  </div>

                  <p style={{ margin: '14px 0 0', fontSize: '0.92rem', color: 'var(--text-primary)', lineHeight: 1.5 }}>
                    {previewTemplate.role_summary}
                  </p>
                </div>

                {/* If In Hiring Mode: Show Confirmation Form */}
                {isHiring ? (
                  <div style={{
                    padding: '20px',
                    background: 'var(--card-bg, #ffffff)',
                    borderRadius: '14px',
                    border: '2px solid #10b981',
                    boxShadow: '0 4px 16px rgba(16, 185, 129, 0.1)',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: '16px'
                  }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <h4 style={{ margin: 0, fontSize: '1.05rem', fontWeight: 700, color: '#059669', display: 'flex', alignItems: 'center', gap: '6px' }}>
                        <CheckCircle2 size={18} /> Xác Nhận Tuyển Dụng Vào Công Ty
                      </h4>
                      <button
                        onClick={() => setIsHiring(false)}
                        style={{ background: 'transparent', border: 'none', color: 'var(--text-secondary)', cursor: 'pointer', fontSize: '0.82rem' }}
                      >
                        Hủy
                      </button>
                    </div>

                    {errorMsg && (
                      <div style={{ padding: '8px 12px', background: 'rgba(239, 68, 68, 0.1)', color: '#dc2626', borderRadius: '6px', fontSize: '0.85rem' }}>
                        {errorMsg}
                      </div>
                    )}

                    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '14px' }}>
                      <div>
                        <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '4px' }}>
                          Tên nhân viên tùy biến:
                        </label>
                        <input
                          type="text"
                          value={hireCustomName}
                          onChange={e => setHireCustomName(e.target.value)}
                          style={{
                            width: '100%',
                            padding: '8px 12px',
                            borderRadius: '8px',
                            border: '1px solid var(--border-color, #e2e8f0)',
                            background: 'var(--bg-color, #ffffff)',
                            color: 'var(--text-primary)',
                            fontSize: '0.88rem'
                          }}
                        />
                      </div>

                      <div>
                        <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '4px' }}>
                          Phòng ban (Department):
                        </label>
                        <input
                          type="text"
                          value={hireDepartment}
                          onChange={e => setHireDepartment(e.target.value)}
                          style={{
                            width: '100%',
                            padding: '8px 12px',
                            borderRadius: '8px',
                            border: '1px solid var(--border-color, #e2e8f0)',
                            background: 'var(--bg-color, #ffffff)',
                            color: 'var(--text-primary)',
                            fontSize: '0.88rem'
                          }}
                        />
                      </div>
                    </div>

                    {previewTemplate.routines && previewTemplate.routines.length > 0 && (
                      <div style={{
                        padding: '12px',
                        background: 'rgba(99, 102, 241, 0.06)',
                        borderRadius: '8px',
                        border: '1px solid rgba(99, 102, 241, 0.2)',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between'
                      }}>
                        <div>
                          <div style={{ fontWeight: 600, fontSize: '0.88rem', color: '#4f46e5', display: 'flex', alignItems: 'center', gap: '6px' }}>
                            <Clock size={15} /> Kích hoạt Lịch Trình Tự Động ({previewTemplate.routines[0].title})
                          </div>
                          <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', marginTop: '2px' }}>
                            Cron: `{previewTemplate.routines[0].cron_expression}` • Tự động chạy định kỳ trong scheduler
                          </div>
                        </div>
                        <input
                          type="checkbox"
                          checked={enableRoutines}
                          onChange={e => setEnableRoutines(e.target.checked)}
                          style={{ width: '18px', height: '18px', cursor: 'pointer' }}
                        />
                      </div>
                    )}

                    <button
                      onClick={handleConfirmHire}
                      disabled={submitting}
                      style={{
                        padding: '10px',
                        background: 'linear-gradient(135deg, #10b981 0%, #059669 100%)',
                        color: '#ffffff',
                        border: 'none',
                        borderRadius: '8px',
                        fontWeight: 700,
                        fontSize: '0.95rem',
                        cursor: submitting ? 'not-allowed' : 'pointer',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        gap: '8px',
                        boxShadow: '0 4px 12px rgba(16, 185, 129, 0.3)',
                        opacity: submitting ? 0.75 : 1
                      }}
                    >
                      {submitting ? (
                        <>
                          <Loader2 size={16} className="spinning" /> Đang tuyển dụng...
                        </>
                      ) : (
                        <>
                          <CheckCircle2 size={16} /> Xác Nhận Tuyển Dụng Ngay
                        </>
                      )}
                    </button>
                  </div>
                ) : null}

                {/* 4 Pillars Detailed Specification */}
                <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
                  {/* Pillar 1: Boundaries */}
                  <div style={{
                    padding: '16px',
                    background: 'var(--card-bg, #ffffff)',
                    borderRadius: '12px',
                    border: '1px solid var(--border-color, #e2e8f0)'
                  }}>
                    <div style={{ fontWeight: 700, fontSize: '0.92rem', color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '10px' }}>
                      <ShieldCheck size={16} color="#16a34a" /> Ranh Giới Nhiệm Vụ (Strict Boundaries)
                    </div>

                    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
                      {/* Responsibilities */}
                      <div style={{ padding: '10px', background: 'rgba(22, 163, 74, 0.05)', borderRadius: '8px', border: '1px solid rgba(22, 163, 74, 0.15)' }}>
                        <div style={{ fontSize: '0.78rem', fontWeight: 700, color: '#16a34a', marginBottom: '6px', textTransform: 'uppercase' }}>
                          Việc Nhân Sự Bắt Buộc Làm:
                        </div>
                        <ul style={{ margin: 0, paddingLeft: '16px', fontSize: '0.82rem', color: 'var(--text-primary)', display: 'flex', flexDirection: 'column', gap: '4px' }}>
                          {previewTemplate.responsibilities?.map((r, i) => (
                            <li key={i}>{r}</li>
                          ))}
                        </ul>
                      </div>

                      {/* Strict Non-Goals */}
                      <div style={{ padding: '10px', background: 'rgba(225, 29, 72, 0.05)', borderRadius: '8px', border: '1px solid rgba(225, 29, 72, 0.15)' }}>
                        <div style={{ fontSize: '0.78rem', fontWeight: 700, color: '#e11d48', marginBottom: '6px', textTransform: 'uppercase' }}>
                          Việc Tuyệt Đối Không Được Làm:
                        </div>
                        <ul style={{ margin: 0, paddingLeft: '16px', fontSize: '0.82rem', color: 'var(--text-primary)', display: 'flex', flexDirection: 'column', gap: '4px' }}>
                          {previewTemplate.non_goals?.map((ng, i) => (
                            <li key={i}>{ng}</li>
                          ))}
                        </ul>
                      </div>
                    </div>
                  </div>

                  {/* Pillar 2: Working State Files */}
                  {previewTemplate.working_state_files && previewTemplate.working_state_files.length > 0 && (
                    <div style={{
                      padding: '14px 16px',
                      background: 'var(--card-bg, #ffffff)',
                      borderRadius: '12px',
                      border: '1px solid var(--border-color, #e2e8f0)'
                    }}>
                      <div style={{ fontWeight: 700, fontSize: '0.88rem', color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '6px' }}>
                        <Layers size={15} color="#0284c7" /> Nguồn Chân Lý Dữ Liệu (Working State Files):
                      </div>
                      <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                        {previewTemplate.working_state_files.map((wf, idx) => (
                          <code key={idx} style={{ padding: '3px 8px', background: 'var(--panel-bg, #f1f5f9)', borderRadius: '4px', fontSize: '0.8rem', color: '#0369a1' }}>
                            {wf}
                          </code>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Pillar 3 & 4: Skills & Tools */}
                  <div style={{
                    padding: '14px 16px',
                    background: 'var(--card-bg, #ffffff)',
                    borderRadius: '12px',
                    border: '1px solid var(--border-color, #e2e8f0)',
                    display: 'grid',
                    gridTemplateColumns: '1fr 1fr',
                    gap: '14px'
                  }}>
                    <div>
                      <div style={{ fontSize: '0.85rem', fontWeight: 700, color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '6px' }}>
                        <Briefcase size={14} color="#8b5cf6" /> Playbooks / Skills:
                      </div>
                      <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
                        {previewTemplate.allowed_skills?.map((sk, idx) => (
                          <span key={idx} style={{ fontSize: '0.75rem', padding: '2px 8px', background: 'rgba(139, 92, 246, 0.1)', color: '#7c3aed', borderRadius: '10px', fontWeight: 600 }}>
                            {sk}
                          </span>
                        ))}
                      </div>
                    </div>

                    <div>
                      <div style={{ fontSize: '0.85rem', fontWeight: 700, color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '6px' }}>
                        <Wrench size={14} color="#f59e0b" /> Phân Quyền Công Cụ (Tools):
                      </div>
                      <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
                        {previewTemplate.allowed_tools?.map((tl, idx) => (
                          <span key={idx} style={{ fontSize: '0.75rem', padding: '2px 8px', background: 'var(--panel-bg, #f1f5f9)', color: 'var(--text-secondary)', borderRadius: '10px', border: '1px solid var(--border-color)' }}>
                            {tl}
                          </span>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            ) : null}
          </div>
        </div>
      </div>
    </div>
  );
}
