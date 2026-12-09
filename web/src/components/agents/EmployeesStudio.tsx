'use client';

import React, { useState, useEffect, useCallback } from 'react';
import {
  Users,
  Bot,
  UserCheck,
  Crown,
  Cpu,
  Wrench,
  Zap,
  ShieldCheck,
  ShieldAlert,
  Pencil,
  Trash2,
  Plus,
  ArrowLeft,
  Save,
  Sparkles,
  Sliders,
  FileText,
  CheckCircle2,
  LayoutGrid,
  GitFork,
  Layers,
  Clock,
  Target,
  Ban,
  BookOpen,
  FileCheck,
  Copy
} from 'lucide-react';
import { getApiUrl } from '@/utils/api';
import { useAppModal } from '@/components/AppModalProvider';
import OrgChartCanvas from './OrgChartCanvas';
import BotTemplateModal from './BotTemplateModal';
import CreateBotModal from './CreateBotModal';
import ArchetypeSquadModal from './ArchetypeSquadModal';

interface Employee {
  id: string;
  name: string;
  avatar: string;
  role_title: string;
  department: string;
  reports_to: string | null;
  is_human: boolean | number;
  soul_markdown: string;
  input_expectation: string;
  output_standards: string;
  allowed_tools: string[];
  allowed_skills: string[];
  execution_mode: string;
  llm_provider: string;
  model: string;
  fallback_model: string;
  temperature: number;
  max_iterations: number;
  token_budget_per_task: number;
  require_human_approval: boolean | number;
  responsibilities?: string[];
  non_goals?: string[];
  working_state_files?: string[];
  user_prefs?: Record<string, any>;
  subordinates?: Employee[];
}

const AVAILABLE_TOOLS = [
  { id: 'web_search', label: 'Web Search', icon: '🔍' },
  { id: 'web_extract', label: 'Web Scraper / Extract', icon: '🌐' },
  { id: 'read_file', label: 'Read Workspace File', icon: '📖' },
  { id: 'write_file', label: 'Write Workspace File', icon: '✏️' },
  { id: 'terminal', label: 'Execute Terminal Commands', icon: '💻' },
  { id: 'memory', label: 'Knowledge & Memory Query', icon: '🧠' },
  { id: 'update_memory', label: 'Update Knowledge Base', icon: '💾' },
];

const DEPT_BADGES: Record<string, { bg: string; text: string; border: string }> = {
  Leadership: { bg: 'rgba(99, 102, 241, 0.1)', text: '#6366f1', border: 'rgba(99, 102, 241, 0.25)' },
  Management: { bg: 'rgba(99, 102, 241, 0.1)', text: '#6366f1', border: 'rgba(99, 102, 241, 0.25)' },
  Product: { bg: 'rgba(245, 158, 11, 0.1)', text: '#d97706', border: 'rgba(245, 158, 11, 0.25)' },
  Engineering: { bg: 'rgba(59, 130, 246, 0.1)', text: '#2563eb', border: 'rgba(59, 130, 246, 0.25)' },
  Design: { bg: 'rgba(236, 72, 153, 0.1)', text: '#ec4899', border: 'rgba(236, 72, 153, 0.25)' },
  QA: { bg: 'rgba(244, 63, 94, 0.1)', text: '#e11d48', border: 'rgba(244, 63, 94, 0.25)' },
  Research: { bg: 'rgba(139, 92, 246, 0.1)', text: '#7c3aed', border: 'rgba(139, 92, 246, 0.25)' },
  Content: { bg: 'rgba(16, 185, 129, 0.1)', text: '#059669', border: 'rgba(16, 185, 129, 0.25)' },
  Operations: { bg: 'rgba(14, 165, 233, 0.1)', text: '#0284c7', border: 'rgba(14, 165, 233, 0.25)' },
  People: { bg: 'rgba(20, 184, 166, 0.1)', text: '#0d9488', border: 'rgba(20, 184, 166, 0.25)' },
  Finance: { bg: 'rgba(245, 158, 11, 0.1)', text: '#d97706', border: 'rgba(245, 158, 11, 0.25)' },
  Legal: { bg: 'rgba(239, 68, 68, 0.1)', text: '#dc2626', border: 'rgba(239, 68, 68, 0.25)' },
  Support: { bg: 'rgba(16, 185, 129, 0.1)', text: '#10b981', border: 'rgba(16, 185, 129, 0.25)' },
};

export default function EmployeesStudio() {
  const { showAlert, showConfirm } = useAppModal();
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [orgChart, setOrgChart] = useState<Employee[]>([]);
  const [loading, setLoading] = useState(true);
  const [activeView, setActiveView] = useState<'grid' | 'org'>('grid');
  const [selectedEmp, setSelectedEmp] = useState<Employee | null>(null);
  const [isEditing, setIsEditing] = useState(false);
  const [editTab, setEditTab] = useState<'identity' | 'boundaries' | 'soul' | 'tools' | 'routines' | 'governance'>('identity');
  const [statusMsg, setStatusMsg] = useState('');

  // Bot Template Marketplace & Routines state
  const [showTemplateModal, setShowTemplateModal] = useState(false);
  const [showArchetypeModal, setShowArchetypeModal] = useState(false);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [createInitialPrompt, setCreateInitialPrompt] = useState('');
  const [createInitialTemplate, setCreateInitialTemplate] = useState<any>(null);
  const [cloningId, setCloningId] = useState<string | null>(null);
  const [routines, setRoutines] = useState<any[]>([]);
  const [loadingRoutines, setLoadingRoutines] = useState(false);

  // Pillar 1 & 2 Editing inputs
  const [newRespInput, setNewRespInput] = useState('');
  const [newNonGoalInput, setNewNonGoalInput] = useState('');
  const [newStateFileInput, setNewStateFileInput] = useState('');
  const [newSkillInput, setNewSkillInput] = useState('');

  const fetchEmployees = useCallback(async () => {
    setLoading(true);
    try {
      const [resEmp, resOrg] = await Promise.all([
        fetch(getApiUrl('/employees')),
        fetch(getApiUrl('/employees/org-chart'))
      ]);
      if (resEmp.ok) {
        const d = await resEmp.json();
        setEmployees(d.employees || []);
      }
      if (resOrg.ok) {
        const d = await resOrg.json();
        setOrgChart(d.org_chart || []);
      }
    } catch (e) {
      console.error('Failed to load employees:', e);
    } finally {
      setLoading(false);
    }
  }, []);

  const fetchEmployeeRoutines = useCallback(async (empId: string) => {
    setLoadingRoutines(true);
    try {
      const res = await fetch(getApiUrl(`/employees/${empId}/routines`));
      if (res.ok) {
        const d = await res.json();
        setRoutines(d.routines || []);
      } else {
        setRoutines([]);
      }
    } catch (e) {
      console.error('Failed to load employee routines:', e);
      setRoutines([]);
    } finally {
      setLoadingRoutines(false);
    }
  }, []);

  useEffect(() => {
    fetchEmployees();
  }, [fetchEmployees]);

  useEffect(() => {
    if (selectedEmp?.id) {
      fetchEmployeeRoutines(selectedEmp.id);
    } else {
      setRoutines([]);
    }
  }, [selectedEmp?.id, fetchEmployeeRoutines]);

  const handleSaveEmployee = async () => {
    if (!selectedEmp) return;
    try {
      const res = await fetch(getApiUrl(`/employees/${selectedEmp.id}`), {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(selectedEmp)
      });
      if (res.ok) {
        setStatusMsg('Đã lưu thông tin nhân sự thành công!');
        setTimeout(() => setStatusMsg(''), 3000);
        setIsEditing(false);
        fetchEmployees();
      } else {
        const err = await res.json().catch(() => ({}));
        showAlert('Lỗi lưu thông tin', err.detail || 'Không thể lưu nhân sự');
      }
    } catch (e) {
      console.error('Save failed:', e);
      showAlert('Lỗi kết nối', 'Lỗi kết nối khi lưu nhân sự');
    }
  };

  const handleDeleteEmployee = (id: string) => {
    showConfirm('Xác nhận xóa', `Bạn có chắc chắn muốn xóa nhân sự "${id}" không? Toàn bộ routines liên quan sẽ được dọn dẹp.`, async () => {
      try {
        const res = await fetch(getApiUrl(`/employees/${id}`), { method: 'DELETE' });
        if (res.ok) {
          fetchEmployees();
          if (selectedEmp?.id === id) {
            setIsEditing(false);
            setSelectedEmp(null);
          }
        } else {
          const err = await res.json().catch(() => ({}));
          showAlert('Lỗi xóa', err.detail || 'Không thể xóa nhân sự');
        }
      } catch (e) {
        console.error('Delete failed:', e);
        showAlert('Lỗi kết nối', 'Lỗi kết nối khi xóa nhân sự');
      }
    });
  };

  const handleCreateNew = () => {
    setCreateInitialPrompt('');
    setCreateInitialTemplate(null);
    setShowCreateModal(true);
  };

  const handleCloneEmployee = async (empId: string) => {
    setCloningId(empId);
    try {
      const res = await fetch(getApiUrl(`/employees/${empId}/clone`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({})
      });
      if (res.ok) {
        const data = await res.json();
        setStatusMsg(`Đã nhân bản thành công bot "${data.employee?.name || 'mới'}"!`);
        setTimeout(() => setStatusMsg(''), 3500);
        await fetchEmployees();
      } else {
        const err = await res.json().catch(() => ({}));
        showAlert('Lỗi nhân bản', err.detail || 'Không thể nhân bản bot này.');
      }
    } catch (e) {
      console.error('Clone failed:', e);
      showAlert('Lỗi kết nối', 'Không thể kết nối đến máy chủ để nhân bản.');
    } finally {
      setCloningId(null);
    }
  };

  const handleAddSubordinate = (parentEmp: Employee) => {
    const newEmp: Employee = {
      id: `emp_${Math.random().toString(36).substring(2, 7)}`,
      name: 'New AI Specialist',
      avatar: '🤖',
      role_title: 'Specialist',
      department: parentEmp.department || 'Engineering',
      reports_to: parentEmp.id,
      is_human: 0,
      soul_markdown: `You are an AI specialist in ${parentEmp.department || 'Engineering'} reporting to ${parentEmp.name}.`,
      input_expectation: 'Clear instructions and upstream context.',
      output_standards: 'Clean, verified, and complete outputs.',
      responsibilities: [`Support ${parentEmp.name} in executing department tasks`],
      non_goals: ['Never bypass reporting hierarchy without explicit instruction'],
      working_state_files: [],
      user_prefs: {},
      allowed_tools: ['read_file', 'write_file', 'memory'],
      allowed_skills: [],
      execution_mode: 'SANDBOX_WRITE',
      llm_provider: 'OpenRouter',
      model: 'deepseek/deepseek-v4-flash',
      fallback_model: '',
      temperature: 0.2,
      max_iterations: 8,
      token_budget_per_task: 50000,
      require_human_approval: 0,
    };
    setSelectedEmp(newEmp);
    setIsEditing(true);
    setEditTab('identity');
  };

  // Metrics
  const totalCount = employees.length;
  const humanCount = employees.filter(e => Boolean(e.is_human)).length;
  const aiCount = totalCount - humanCount;
  const deptCount = new Set(employees.map(e => e.department).filter(Boolean)).size;

  if (isEditing && selectedEmp) {
    const isHuman = Boolean(selectedEmp.is_human);
    return (
      <div style={{ height: '100%', display: 'flex', flexDirection: 'column', padding: '24px 32px', overflowY: 'auto', background: 'var(--bg-color)' }}>
        {/* Full-Page Editor Header */}
        <div style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          marginBottom: '20px',
          paddingBottom: '16px',
          borderBottom: '1px solid var(--border-color)'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
            <button
              onClick={() => setIsEditing(false)}
              style={{
                padding: '8px 14px',
                background: 'var(--card-bg, #ffffff)',
                border: '1px solid var(--border-color)',
                borderRadius: '8px',
                color: 'var(--text-primary)',
                fontSize: '0.88rem',
                fontWeight: 600,
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                boxShadow: '0 1px 3px rgba(0,0,0,0.05)'
              }}
            >
              <ArrowLeft size={16} /> Quay lại
            </button>
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <span style={{ fontSize: '1.8rem' }}>{selectedEmp.avatar || (isHuman ? '👤' : '🤖')}</span>
                <h2 style={{ margin: 0, fontSize: '1.35rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                  Hồ sơ Nhân sự: {selectedEmp.name}
                </h2>
                {isHuman ? (
                  <span style={{
                    display: 'inline-flex',
                    alignItems: 'center',
                    gap: '4px',
                    fontSize: '0.75rem',
                    padding: '3px 10px',
                    background: 'rgba(99, 102, 241, 0.12)',
                    color: '#6366f1',
                    border: '1px solid rgba(99, 102, 241, 0.3)',
                    borderRadius: '20px',
                    fontWeight: 700
                  }}>
                    <UserCheck size={13} /> FOUNDER (Human)
                  </span>
                ) : (
                  <span style={{
                    display: 'inline-flex',
                    alignItems: 'center',
                    gap: '4px',
                    fontSize: '0.75rem',
                    padding: '3px 10px',
                    background: 'rgba(14, 165, 233, 0.12)',
                    color: '#0284c7',
                    border: '1px solid rgba(14, 165, 233, 0.3)',
                    borderRadius: '20px',
                    fontWeight: 700
                  }}>
                    <Bot size={13} /> AI AGENT
                  </span>
                )}
              </div>
              <p style={{ margin: '4px 0 0', fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
                {selectedEmp.role_title} • {selectedEmp.department}
              </p>
            </div>
          </div>

          <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
            {statusMsg && <span style={{ color: '#16a34a', fontSize: '0.9rem', fontWeight: 600 }}>{statusMsg}</span>}
            <button
              onClick={() => setIsEditing(false)}
              style={{
                padding: '8px 16px',
                background: 'transparent',
                border: '1px solid var(--border-color)',
                color: 'var(--text-primary)',
                borderRadius: '8px',
                fontWeight: 600,
                cursor: 'pointer'
              }}
            >
              Hủy
            </button>
            <button
              onClick={handleSaveEmployee}
              style={{
                padding: '8px 22px',
                background: '#16a34a',
                color: '#fff',
                border: 'none',
                borderRadius: '8px',
                fontWeight: 700,
                fontSize: '0.92rem',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                boxShadow: '0 2px 8px rgba(22, 163, 74, 0.3)'
              }}
            >
              <Save size={16} /> Lưu Thay Đổi
            </button>
          </div>
        </div>

        {/* Tab Navigation */}
        <div style={{
          display: 'flex',
          gap: '8px',
          marginBottom: '20px',
          borderBottom: '1px solid var(--border-color)'
        }}>
          {[
            { id: 'identity', label: '1. Danh tính & Vai trò', icon: <UserCheck size={16} /> },
            { id: 'boundaries', label: '2. Ranh giới & Nguồn Sự Thật', icon: <ShieldAlert size={16} /> },
            { id: 'soul', label: '3. Tâm hồn & Kỹ năng SOPs', icon: <Sparkles size={16} /> },
            { id: 'tools', label: '4. Phân quyền Công cụ', icon: <Wrench size={16} /> },
            { id: 'routines', label: `5. Lịch trình Tự động (${routines.length})`, icon: <Clock size={16} /> },
            { id: 'governance', label: '6. Mô hình LLM & Kiểm soát', icon: <Sliders size={16} /> }
          ].map(t => (
            <button
              key={t.id}
              onClick={() => setEditTab(t.id as any)}
              style={{
                padding: '10px 18px',
                border: 'none',
                borderBottom: editTab === t.id ? '3px solid var(--accent-color, #0969da)' : '3px solid transparent',
                background: editTab === t.id ? 'rgba(9, 105, 218, 0.08)' : 'transparent',
                color: editTab === t.id ? 'var(--accent-color, #0969da)' : 'var(--text-secondary)',
                fontWeight: editTab === t.id ? 700 : 500,
                fontSize: '0.9rem',
                cursor: 'pointer',
                borderRadius: '6px 6px 0 0',
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                transition: 'all 0.15s ease'
              }}
            >
              {t.icon} {t.label}
            </button>
          ))}
        </div>

        {/* Expansive Form Container */}
        <div style={{
          flex: 1,
          background: 'var(--card-bg, #ffffff)',
          border: '1px solid var(--border-color)',
          borderRadius: '12px',
          padding: '24px 28px',
          boxShadow: '0 2px 10px rgba(0,0,0,0.04)',
          overflowY: 'auto'
        }}>
          {editTab === 'identity' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '18px', maxWidth: '900px' }}>
              <div style={{ display: 'grid', gridTemplateColumns: '90px 1fr 1fr', gap: '16px' }}>
                <div>
                  <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, marginBottom: '6px' }}>Avatar</label>
                  <input
                    type="text"
                    value={selectedEmp.avatar}
                    onChange={e => setSelectedEmp({ ...selectedEmp, avatar: e.target.value })}
                    style={{ width: '100%', padding: '10px', textAlign: 'center', fontSize: '1.5rem', background: 'var(--input-bg)', border: '1px solid var(--border-color)', borderRadius: '8px', color: 'var(--text-primary)' }}
                  />
                </div>
                <div>
                  <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, marginBottom: '6px' }}>Tên Nhân viên</label>
                  <input
                    type="text"
                    value={selectedEmp.name}
                    onChange={e => setSelectedEmp({ ...selectedEmp, name: e.target.value })}
                    style={{ width: '100%', padding: '10px 14px', background: 'var(--input-bg)', border: '1px solid var(--border-color)', borderRadius: '8px', color: 'var(--text-primary)' }}
                  />
                </div>
                <div>
                  <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, marginBottom: '6px' }}>Chức danh (Role Title)</label>
                  <input
                    type="text"
                    value={selectedEmp.role_title}
                    onChange={e => setSelectedEmp({ ...selectedEmp, role_title: e.target.value })}
                    style={{ width: '100%', padding: '10px 14px', background: 'var(--input-bg)', border: '1px solid var(--border-color)', borderRadius: '8px', color: 'var(--text-primary)' }}
                  />
                </div>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
                <div>
                  <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, marginBottom: '6px' }}>Phòng ban (Department)</label>
                  <select
                    value={selectedEmp.department}
                    onChange={e => setSelectedEmp({ ...selectedEmp, department: e.target.value })}
                    style={{ width: '100%', padding: '10px 14px', background: 'var(--input-bg)', border: '1px solid var(--border-color)', borderRadius: '8px', color: 'var(--text-primary)' }}
                  >
                    <option value="Leadership">Leadership</option>
                    <option value="Management">Management</option>
                    <option value="Product">Product</option>
                    <option value="Engineering">Engineering</option>
                    <option value="Research">Research</option>
                    <option value="QA">QA & Testing</option>
                    <option value="Content">Content & Marketing</option>
                    <option value="Sales">Sales & GTM</option>
                    <option value="Design">Design</option>
                    <option value="People">People & HR</option>
                    <option value="Finance">Finance & Legal</option>
                    <option value="Operations">Operations</option>
                  </select>
                </div>
                <div>
                  <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, marginBottom: '6px' }}>Báo cáo cho (Reports To)</label>
                  <select
                    value={selectedEmp.reports_to || ''}
                    onChange={e => setSelectedEmp({ ...selectedEmp, reports_to: e.target.value || null })}
                    style={{ width: '100%', padding: '10px 14px', background: 'var(--input-bg)', border: '1px solid var(--border-color)', borderRadius: '8px', color: 'var(--text-primary)' }}
                  >
                    <option value="">(Không có - Cấp cao nhất / Founder)</option>
                    {employees.filter(e => e.id !== selectedEmp.id).map(e => (
                      <option key={e.id} value={e.id}>{e.name} ({e.role_title}) - {e.department}</option>
                    ))}
                  </select>
                </div>
              </div>

              <div style={{ padding: '14px 18px', background: 'rgba(99, 102, 241, 0.06)', border: '1px solid rgba(99, 102, 241, 0.2)', borderRadius: '8px', display: 'flex', alignItems: 'center', gap: '12px' }}>
                <input
                  type="checkbox"
                  id="isHumanCheck"
                  checked={Boolean(selectedEmp.is_human)}
                  onChange={e => setSelectedEmp({ ...selectedEmp, is_human: e.target.checked ? 1 : 0 })}
                  style={{ width: '18px', height: '18px', cursor: 'pointer' }}
                />
                <label htmlFor="isHumanCheck" style={{ fontSize: '0.9rem', cursor: 'pointer' }}>
                  <strong>Đây là Con người (Human / Founder Node)</strong> — Các task giao cho nhân sự này sẽ tạm dừng workflow và chờ bạn thao tác trực tiếp.
                </label>
              </div>
            </div>
          )}

          {editTab === 'boundaries' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '22px', maxWidth: '900px' }}>
              {/* Pillar 1.1: Core Responsibilities */}
              <div style={{ background: 'var(--bg-color)', padding: '18px 20px', borderRadius: '10px', border: '1px solid var(--border-color)' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
                  <Target size={18} color="#10b981" />
                  <label style={{ fontSize: '0.95rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                    Nhiệm Vụ Cốt Lõi (Core Responsibilities)
                  </label>
                </div>
                <p style={{ margin: '0 0 12px', fontSize: '0.82rem', color: 'var(--text-secondary)' }}>
                  Những trách nhiệm và phạm vi công việc chuyên môn mà nhân sự AI này bắt buộc phải đảm trách.
                </p>

                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', marginBottom: '12px' }}>
                  {(selectedEmp.responsibilities || []).map((resp, idx) => (
                    <span
                      key={idx}
                      style={{
                        fontSize: '0.82rem',
                        padding: '5px 12px',
                        background: 'rgba(16, 185, 129, 0.1)',
                        color: '#059669',
                        border: '1px solid rgba(16, 185, 129, 0.25)',
                        borderRadius: '6px',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '8px',
                        fontWeight: 600
                      }}
                    >
                      <span>{resp}</span>
                      <button
                        type="button"
                        onClick={() => {
                          const updated = [...(selectedEmp.responsibilities || [])];
                          updated.splice(idx, 1);
                          setSelectedEmp({ ...selectedEmp, responsibilities: updated });
                        }}
                        style={{ background: 'transparent', border: 'none', color: '#059669', cursor: 'pointer', fontWeight: 700, padding: 0 }}
                      >
                        ×
                      </button>
                    </span>
                  ))}
                  {(!selectedEmp.responsibilities || selectedEmp.responsibilities.length === 0) && (
                    <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', fontStyle: 'italic' }}>Chưa có nhiệm vụ cụ thể</span>
                  )}
                </div>

                <div style={{ display: 'flex', gap: '8px' }}>
                  <input
                    type="text"
                    value={newRespInput}
                    onChange={e => setNewRespInput(e.target.value)}
                    onKeyDown={e => {
                      if (e.key === 'Enter' && newRespInput.trim()) {
                        e.preventDefault();
                        const updated = [...(selectedEmp.responsibilities || []), newRespInput.trim()];
                        setSelectedEmp({ ...selectedEmp, responsibilities: updated });
                        setNewRespInput('');
                      }
                    }}
                    placeholder="Nhập nhiệm vụ mới và nhấn Enter..."
                    style={{ flex: 1, padding: '8px 12px', fontSize: '0.85rem', background: 'var(--input-bg)', border: '1px solid var(--border-color)', borderRadius: '6px', color: 'var(--text-primary)' }}
                  />
                  <button
                    type="button"
                    onClick={() => {
                      if (newRespInput.trim()) {
                        const updated = [...(selectedEmp.responsibilities || []), newRespInput.trim()];
                        setSelectedEmp({ ...selectedEmp, responsibilities: updated });
                        setNewRespInput('');
                      }
                    }}
                    style={{ padding: '8px 14px', fontSize: '0.85rem', background: '#10b981', color: '#fff', border: 'none', borderRadius: '6px', cursor: 'pointer', fontWeight: 600 }}
                  >
                    + Thêm
                  </button>
                </div>
              </div>

              {/* Pillar 1.2: Explicit Non-Goals (Hard Boundary) */}
              <div style={{
                background: 'rgba(239, 68, 68, 0.04)',
                padding: '18px 20px',
                borderRadius: '10px',
                border: '1.5px solid rgba(239, 68, 68, 0.35)'
              }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
                  <Ban size={18} color="#ef4444" />
                  <label style={{ fontSize: '0.95rem', fontWeight: 700, color: '#dc2626' }}>
                    Ranh Giới Cấm Tuyệt Đối (Explicit Non-Goals)
                  </label>
                  <span style={{ fontSize: '0.72rem', padding: '2px 8px', background: 'rgba(239, 68, 68, 0.15)', color: '#dc2626', borderRadius: '12px', fontWeight: 700 }}>
                    RANH GIỚI BẤT BIẾN
                  </span>
                </div>
                <p style={{ margin: '0 0 12px', fontSize: '0.82rem', color: 'var(--text-secondary)' }}>
                  Những điều Agent tuyệt đối <strong>KHÔNG ĐƯỢC PHÉP</strong> tự ý thực hiện (VD: Không gửi email không duyệt, không code thay specialist, không hủy hợp đồng).
                </p>

                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', marginBottom: '12px' }}>
                  {(selectedEmp.non_goals || []).map((ng, idx) => (
                    <span
                      key={idx}
                      style={{
                        fontSize: '0.82rem',
                        padding: '5px 12px',
                        background: 'rgba(239, 68, 68, 0.1)',
                        color: '#dc2626',
                        border: '1px solid rgba(239, 68, 68, 0.25)',
                        borderRadius: '6px',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '8px',
                        fontWeight: 600
                      }}
                    >
                      <span>🚫 {ng}</span>
                      <button
                        type="button"
                        onClick={() => {
                          const updated = [...(selectedEmp.non_goals || [])];
                          updated.splice(idx, 1);
                          setSelectedEmp({ ...selectedEmp, non_goals: updated });
                        }}
                        style={{ background: 'transparent', border: 'none', color: '#dc2626', cursor: 'pointer', fontWeight: 700, padding: 0 }}
                      >
                        ×
                      </button>
                    </span>
                  ))}
                  {(!selectedEmp.non_goals || selectedEmp.non_goals.length === 0) && (
                    <span style={{ fontSize: '0.8rem', color: '#dc2626', fontStyle: 'italic' }}>Chưa thiết lập ranh giới cấm</span>
                  )}
                </div>

                <div style={{ display: 'flex', gap: '8px' }}>
                  <input
                    type="text"
                    value={newNonGoalInput}
                    onChange={e => setNewNonGoalInput(e.target.value)}
                    onKeyDown={e => {
                      if (e.key === 'Enter' && newNonGoalInput.trim()) {
                        e.preventDefault();
                        const updated = [...(selectedEmp.non_goals || []), newNonGoalInput.trim()];
                        setSelectedEmp({ ...selectedEmp, non_goals: updated });
                        setNewNonGoalInput('');
                      }
                    }}
                    placeholder="Nhập hành vi bị cấm tuyệt đối (VD: Không gửi email khi chưa duyệt)..."
                    style={{ flex: 1, padding: '8px 12px', fontSize: '0.85rem', background: 'var(--input-bg)', border: '1px solid rgba(239, 68, 68, 0.3)', borderRadius: '6px', color: 'var(--text-primary)' }}
                  />
                  <button
                    type="button"
                    onClick={() => {
                      if (newNonGoalInput.trim()) {
                        const updated = [...(selectedEmp.non_goals || []), newNonGoalInput.trim()];
                        setSelectedEmp({ ...selectedEmp, non_goals: updated });
                        setNewNonGoalInput('');
                      }
                    }}
                    style={{ padding: '8px 14px', fontSize: '0.85rem', background: '#ef4444', color: '#fff', border: 'none', borderRadius: '6px', cursor: 'pointer', fontWeight: 600 }}
                  >
                    + Thêm Cấm
                  </button>
                </div>
              </div>

              {/* Pillar 1.3: Working State Files */}
              <div style={{ background: 'var(--bg-color)', padding: '18px 20px', borderRadius: '10px', border: '1px solid var(--border-color)' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
                  <FileText size={18} color="#0284c7" />
                  <label style={{ fontSize: '0.95rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                    File Trạng Thái Nguồn Sự Thật (Working State Files)
                  </label>
                </div>
                <p style={{ margin: '0 0 12px', fontSize: '0.82rem', color: 'var(--text-secondary)' }}>
                  File văn bản tài liệu trong workspace đóng vai trò là bộ nhớ trạng thái duy nhất. Agent luôn đồng bộ và cập nhật file này.
                </p>

                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', marginBottom: '12px' }}>
                  {(selectedEmp.working_state_files || []).map((sf, idx) => (
                    <span
                      key={idx}
                      style={{
                        fontSize: '0.82rem',
                        padding: '5px 12px',
                        background: 'rgba(14, 165, 233, 0.1)',
                        color: '#0284c7',
                        border: '1px solid rgba(14, 165, 233, 0.25)',
                        borderRadius: '6px',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '8px',
                        fontFamily: 'monospace'
                      }}
                    >
                      <span>📄 {sf}</span>
                      <button
                        type="button"
                        onClick={() => {
                          const updated = [...(selectedEmp.working_state_files || [])];
                          updated.splice(idx, 1);
                          setSelectedEmp({ ...selectedEmp, working_state_files: updated });
                        }}
                        style={{ background: 'transparent', border: 'none', color: '#0284c7', cursor: 'pointer', fontWeight: 700, padding: 0 }}
                      >
                        ×
                      </button>
                    </span>
                  ))}
                  {(!selectedEmp.working_state_files || selectedEmp.working_state_files.length === 0) && (
                    <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', fontStyle: 'italic' }}>Chưa chỉ định file trạng thái</span>
                  )}
                </div>

                <div style={{ display: 'flex', gap: '8px' }}>
                  <input
                    type="text"
                    value={newStateFileInput}
                    onChange={e => setNewStateFileInput(e.target.value)}
                    onKeyDown={e => {
                      if (e.key === 'Enter' && newStateFileInput.trim()) {
                        e.preventDefault();
                        const updated = [...(selectedEmp.working_state_files || []), newStateFileInput.trim()];
                        setSelectedEmp({ ...selectedEmp, working_state_files: updated });
                        setNewStateFileInput('');
                      }
                    }}
                    placeholder="VD: docs/PROJECT_STATE.md hoặc docs/NEWS_BRIEFING.md..."
                    style={{ flex: 1, padding: '8px 12px', fontSize: '0.85rem', background: 'var(--input-bg)', border: '1px solid var(--border-color)', borderRadius: '6px', color: 'var(--text-primary)' }}
                  />
                  <button
                    type="button"
                    onClick={() => {
                      if (newStateFileInput.trim()) {
                        const updated = [...(selectedEmp.working_state_files || []), newStateFileInput.trim()];
                        setSelectedEmp({ ...selectedEmp, working_state_files: updated });
                        setNewStateFileInput('');
                      }
                    }}
                    style={{ padding: '8px 14px', fontSize: '0.85rem', background: '#0284c7', color: '#fff', border: 'none', borderRadius: '6px', cursor: 'pointer', fontWeight: 600 }}
                  >
                    + Thêm File
                  </button>
                </div>
              </div>
            </div>
          )}

          {editTab === 'soul' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
              <div>
                <label style={{ display: 'block', fontSize: '0.92rem', fontWeight: 700, marginBottom: '6px' }}>
                  🔥 Soul Markdown (Định hình phong cách, tư duy, nhân dạng & kiến thức nền)
                </label>
                <p style={{ margin: '0 0 8px', fontSize: '0.82rem', color: 'var(--text-secondary)' }}>
                  Viết chi tiết bằng Markdown các quy tắc tư duy, vai trò và phạm vi trách nhiệm của AI Agent này.
                </p>
                <textarea
                  rows={12}
                  value={selectedEmp.soul_markdown}
                  onChange={e => setSelectedEmp({ ...selectedEmp, soul_markdown: e.target.value })}
                  placeholder="Mô tả chi tiết nguyên tắc làm việc, phong cách suy nghĩ, định dạng bài viết..."
                  style={{ width: '100%', padding: '14px', fontFamily: 'SFMono-Regular, Consolas, monospace', fontSize: '0.9rem', lineHeight: '1.5', background: 'var(--input-bg)', border: '1px solid var(--border-color)', borderRadius: '8px', color: 'var(--text-primary)' }}
                />
              </div>

              {/* SOPs & Allowed Skills Editor */}
              <div style={{ background: 'var(--bg-color)', padding: '16px 18px', borderRadius: '8px', border: '1px solid var(--border-color)' }}>
                <label style={{ display: 'block', fontSize: '0.9rem', fontWeight: 700, marginBottom: '4px' }}>
                  ⚡ Kỹ năng & Quy chuẩn Vận hành (SOPs / Skills)
                </label>
                <p style={{ margin: '0 0 10px', fontSize: '0.82rem', color: 'var(--text-secondary)' }}>
                  Danh sách skills / playbooks chuyên biệt agent này được hướng dẫn thực thi (VD: <code>skills/brainstorming</code>, <code>skills/seo-aeo-sop</code>).
                </p>
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', marginBottom: '10px' }}>
                  {(selectedEmp.allowed_skills || []).map((sk, idx) => (
                    <span
                      key={idx}
                      style={{
                        fontSize: '0.82rem',
                        padding: '4px 10px',
                        background: 'rgba(139, 92, 246, 0.1)',
                        color: '#7c3aed',
                        border: '1px solid rgba(139, 92, 246, 0.25)',
                        borderRadius: '6px',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '6px',
                        fontFamily: 'monospace'
                      }}
                    >
                      <span>⚡ {sk}</span>
                      <button
                        type="button"
                        onClick={() => {
                          const updated = [...(selectedEmp.allowed_skills || [])];
                          updated.splice(idx, 1);
                          setSelectedEmp({ ...selectedEmp, allowed_skills: updated });
                        }}
                        style={{ background: 'transparent', border: 'none', color: '#7c3aed', cursor: 'pointer', fontWeight: 700, padding: 0 }}
                      >
                        ×
                      </button>
                    </span>
                  ))}
                  {(!selectedEmp.allowed_skills || selectedEmp.allowed_skills.length === 0) && (
                    <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', fontStyle: 'italic' }}>Chưa gán kỹ năng SOPs</span>
                  )}
                </div>
                <div style={{ display: 'flex', gap: '8px' }}>
                  <input
                    type="text"
                    value={newSkillInput}
                    onChange={e => setNewSkillInput(e.target.value)}
                    onKeyDown={e => {
                      if (e.key === 'Enter' && newSkillInput.trim()) {
                        e.preventDefault();
                        const updated = [...(selectedEmp.allowed_skills || []), newSkillInput.trim()];
                        setSelectedEmp({ ...selectedEmp, allowed_skills: updated });
                        setNewSkillInput('');
                      }
                    }}
                    placeholder="VD: skills/seo-aeo-sop hoặc skills/code-review..."
                    style={{ flex: 1, padding: '8px 12px', fontSize: '0.85rem', background: 'var(--input-bg)', border: '1px solid var(--border-color)', borderRadius: '6px', color: 'var(--text-primary)' }}
                  />
                  <button
                    type="button"
                    onClick={() => {
                      if (newSkillInput.trim()) {
                        const updated = [...(selectedEmp.allowed_skills || []), newSkillInput.trim()];
                        setSelectedEmp({ ...selectedEmp, allowed_skills: updated });
                        setNewSkillInput('');
                      }
                    }}
                    style={{ padding: '8px 14px', fontSize: '0.85rem', background: '#7c3aed', color: '#fff', border: 'none', borderRadius: '6px', cursor: 'pointer', fontWeight: 600 }}
                  >
                    + Thêm Kỹ năng
                  </button>
                </div>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
                <div>
                  <label style={{ display: 'block', fontSize: '0.9rem', fontWeight: 600, marginBottom: '6px' }}>
                    📥 Tiêu chuẩn Đầu vào (Input Expectations)
                  </label>
                  <textarea
                    rows={4}
                    value={selectedEmp.input_expectation}
                    onChange={e => setSelectedEmp({ ...selectedEmp, input_expectation: e.target.value })}
                    placeholder="Dữ liệu đầu vào cần có để bắt đầu công việc..."
                    style={{ width: '100%', padding: '10px 14px', fontSize: '0.88rem', background: 'var(--input-bg)', border: '1px solid var(--border-color)', borderRadius: '8px', color: 'var(--text-primary)' }}
                  />
                </div>
                <div>
                  <label style={{ display: 'block', fontSize: '0.9rem', fontWeight: 600, marginBottom: '6px' }}>
                    📤 Tiêu chuẩn Đầu ra & Chất lượng (Output Standards)
                  </label>
                  <textarea
                    rows={4}
                    value={selectedEmp.output_standards}
                    onChange={e => setSelectedEmp({ ...selectedEmp, output_standards: e.target.value })}
                    placeholder="Quy chuẩn kết quả nộp về (phải có trích dẫn, code có test, định dạng Markdown...)"
                    style={{ width: '100%', padding: '10px 14px', fontSize: '0.88rem', background: 'var(--input-bg)', border: '1px solid var(--border-color)', borderRadius: '8px', color: 'var(--text-primary)' }}
                  />
                </div>
              </div>
            </div>
          )}

          {editTab === 'tools' && (
            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px' }}>
                <div>
                  <label style={{ display: 'block', fontSize: '0.95rem', fontWeight: 700 }}>
                    🛠️ Phân quyền Công cụ (Role-based Scoped Tools)
                  </label>
                  <p style={{ margin: '2px 0 0', fontSize: '0.82rem', color: 'var(--text-secondary)' }}>
                    Chỉ những công cụ được tích chọn mới khả dụng cho nhân sự này khi thực thi task.
                  </p>
                </div>
                <div style={{ display: 'flex', gap: '8px' }}>
                  <button
                    type="button"
                    onClick={() => setSelectedEmp({ ...selectedEmp, allowed_tools: AVAILABLE_TOOLS.map(t => t.id) })}
                    style={{ padding: '6px 12px', fontSize: '0.8rem', background: 'transparent', border: '1px solid var(--border-color)', borderRadius: '6px', cursor: 'pointer' }}
                  >
                    Chọn tất cả
                  </button>
                  <button
                    type="button"
                    onClick={() => setSelectedEmp({ ...selectedEmp, allowed_tools: [] })}
                    style={{ padding: '6px 12px', fontSize: '0.8rem', background: 'transparent', border: '1px solid var(--border-color)', borderRadius: '6px', cursor: 'pointer' }}
                  >
                    Bỏ chọn hết
                  </button>
                </div>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(260px, 1fr))', gap: '12px' }}>
                {AVAILABLE_TOOLS.map(tool => {
                  const isAllowed = selectedEmp.allowed_tools?.includes(tool.id) || selectedEmp.allowed_tools?.includes('all');
                  return (
                    <div
                      key={tool.id}
                      onClick={() => {
                        let updated = [...(selectedEmp.allowed_tools || [])];
                        if (isAllowed) {
                          updated = updated.filter(t => t !== tool.id && t !== 'all');
                        } else {
                          updated.push(tool.id);
                        }
                        setSelectedEmp({ ...selectedEmp, allowed_tools: updated });
                      }}
                      style={{
                        padding: '14px 16px',
                        background: isAllowed ? 'rgba(9, 105, 218, 0.08)' : 'var(--card-bg)',
                        border: isAllowed ? '1.5px solid var(--accent-color, #0969da)' : '1px solid var(--border-color)',
                        borderRadius: '10px',
                        cursor: 'pointer',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '12px',
                        transition: 'all 0.15s ease'
                      }}
                    >
                      <span style={{ fontSize: '1.4rem' }}>{tool.icon}</span>
                      <div style={{ flex: 1 }}>
                        <div style={{ fontSize: '0.9rem', fontWeight: isAllowed ? 700 : 500, color: isAllowed ? 'var(--accent-color, #0969da)' : 'var(--text-primary)' }}>
                          {tool.label}
                        </div>
                        <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: '2px' }}>
                          <code>{tool.id}</code>
                        </div>
                      </div>
                      <input
                        type="checkbox"
                        checked={isAllowed}
                        readOnly
                        style={{ width: '16px', height: '16px', cursor: 'pointer' }}
                      />
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {editTab === 'routines' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '18px', maxWidth: '900px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div>
                  <h3 style={{ margin: 0, fontSize: '1.05rem', fontWeight: 700, color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <Clock size={18} color="#6366f1" /> Lịch Trình Tự Động Độc Lập (Autonomous Routines)
                  </h3>
                  <p style={{ margin: '4px 0 0', fontSize: '0.82rem', color: 'var(--text-secondary)' }}>
                    Nhân sự AI tự động kích hoạt theo lịch định kỳ để thu thập tin tức, đồng bộ task hoặc kiểm tra chất lượng.
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => selectedEmp && fetchEmployeeRoutines(selectedEmp.id)}
                  style={{ padding: '6px 12px', fontSize: '0.8rem', background: 'transparent', border: '1px solid var(--border-color)', borderRadius: '6px', cursor: 'pointer' }}
                >
                  🔄 Làm mới
                </button>
              </div>

              {loadingRoutines ? (
                <div style={{ padding: '30px', textAlign: 'center', color: 'var(--text-secondary)' }}>Đang tải lịch trình...</div>
              ) : routines.length === 0 ? (
                <div style={{
                  padding: '36px',
                  textAlign: 'center',
                  background: 'var(--bg-color)',
                  borderRadius: '10px',
                  border: '1px dashed var(--border-color)'
                }}>
                  <Clock size={32} color="var(--text-secondary)" style={{ opacity: 0.5, marginBottom: '8px' }} />
                  <div style={{ fontSize: '0.92rem', fontWeight: 600, color: 'var(--text-primary)' }}>
                    Nhân sự này chưa có Routine định kỳ nào
                  </div>
                  <p style={{ margin: '6px 0 0', fontSize: '0.82rem', color: 'var(--text-secondary)', maxWidth: '500px', marginInline: 'auto' }}>
                    Khi tuyển dụng từ các Bot Template như Cooper Intel hay SEO Desk và bật "Kích hoạt Routines", các cron jobs sẽ tự động được liên kết và hiển thị tại đây.
                  </p>
                </div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                  {routines.map((r, idx) => (
                    <div
                      key={r.id || idx}
                      style={{
                        padding: '16px 18px',
                        background: 'var(--bg-color)',
                        border: '1px solid var(--border-color)',
                        borderRadius: '10px',
                        display: 'flex',
                        flexDirection: 'column',
                        gap: '10px'
                      }}
                    >
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                          <span style={{ fontWeight: 700, fontSize: '0.95rem', color: 'var(--text-primary)' }}>
                            {r.description || `Routine #${r.id}`}
                          </span>
                          <span style={{
                            fontSize: '0.75rem',
                            padding: '2px 8px',
                            background: r.status === 'active' ? 'rgba(16, 185, 129, 0.12)' : 'rgba(100, 116, 139, 0.12)',
                            color: r.status === 'active' ? '#10b981' : '#64748b',
                            borderRadius: '12px',
                            fontWeight: 700,
                            border: `1px solid ${r.status === 'active' ? 'rgba(16, 185, 129, 0.3)' : 'rgba(100, 116, 139, 0.3)'}`
                          }}>
                            ● {r.status?.toUpperCase() || 'ACTIVE'}
                          </span>
                        </div>
                        <span style={{
                          fontFamily: 'monospace',
                          fontSize: '0.8rem',
                          padding: '3px 8px',
                          background: 'rgba(99, 102, 241, 0.1)',
                          color: '#6366f1',
                          borderRadius: '6px',
                          border: '1px solid rgba(99, 102, 241, 0.25)',
                          fontWeight: 600
                        }}>
                          ⏰ {r.cron_expression}
                        </span>
                      </div>

                      {r.prompt && (
                        <div style={{
                          fontSize: '0.82rem',
                          background: 'var(--card-bg)',
                          padding: '10px 12px',
                          borderRadius: '6px',
                          border: '1px solid var(--border-color)',
                          color: 'var(--text-primary)',
                          fontFamily: 'SFMono-Regular, Consolas, monospace',
                          whiteSpace: 'pre-wrap',
                          maxHeight: '120px',
                          overflowY: 'auto'
                        }}>
                          {r.prompt}
                        </div>
                      )}

                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '0.78rem', color: 'var(--text-secondary)' }}>
                        <span>Lần chạy gần nhất: {r.last_run_at ? new Date(r.last_run_at).toLocaleString() : 'Chưa chạy'}</span>
                        <span>Lần chạy tiếp theo: {r.next_run_at ? new Date(r.next_run_at).toLocaleString() : 'Chờ lên lịch'}</span>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {editTab === 'governance' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '20px', maxWidth: '900px' }}>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
                <div>
                  <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, marginBottom: '6px' }}>LLM Provider</label>
                  <input
                    type="text"
                    value={selectedEmp.llm_provider}
                    onChange={e => setSelectedEmp({ ...selectedEmp, llm_provider: e.target.value })}
                    style={{ width: '100%', padding: '10px 14px', background: 'var(--input-bg)', border: '1px solid var(--border-color)', borderRadius: '8px', color: 'var(--text-primary)' }}
                  />
                </div>
                <div>
                  <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, marginBottom: '6px' }}>Mô hình LLM Chính</label>
                  <input
                    type="text"
                    value={selectedEmp.model}
                    onChange={e => setSelectedEmp({ ...selectedEmp, model: e.target.value })}
                    style={{ width: '100%', padding: '10px 14px', background: 'var(--input-bg)', border: '1px solid var(--border-color)', borderRadius: '8px', color: 'var(--text-primary)' }}
                  />
                </div>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '16px' }}>
                <div>
                  <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, marginBottom: '6px' }}>Temperature (0.0 - 1.0)</label>
                  <input
                    type="number"
                    step="0.05"
                    min="0"
                    max="1"
                    value={selectedEmp.temperature}
                    onChange={e => setSelectedEmp({ ...selectedEmp, temperature: parseFloat(e.target.value) || 0.2 })}
                    style={{ width: '100%', padding: '10px 14px', background: 'var(--input-bg)', border: '1px solid var(--border-color)', borderRadius: '8px', color: 'var(--text-primary)' }}
                  />
                </div>
                <div>
                  <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, marginBottom: '6px' }}>Max Tool Iterations</label>
                  <input
                    type="number"
                    value={selectedEmp.max_iterations}
                    onChange={e => setSelectedEmp({ ...selectedEmp, max_iterations: parseInt(e.target.value) || 8 })}
                    style={{ width: '100%', padding: '10px 14px', background: 'var(--input-bg)', border: '1px solid var(--border-color)', borderRadius: '8px', color: 'var(--text-primary)' }}
                  />
                </div>
                <div>
                  <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, marginBottom: '6px' }}>Token Budget / Task</label>
                  <input
                    type="number"
                    step="5000"
                    value={selectedEmp.token_budget_per_task}
                    onChange={e => setSelectedEmp({ ...selectedEmp, token_budget_per_task: parseInt(e.target.value) || 50000 })}
                    style={{ width: '100%', padding: '10px 14px', background: 'var(--input-bg)', border: '1px solid var(--border-color)', borderRadius: '8px', color: 'var(--text-primary)' }}
                  />
                </div>
              </div>

              <div style={{ padding: '14px 18px', background: 'rgba(234, 179, 8, 0.08)', border: '1px solid rgba(234, 179, 8, 0.3)', borderRadius: '8px', display: 'flex', alignItems: 'center', gap: '12px' }}>
                <input
                  type="checkbox"
                  id="requireApproval"
                  checked={Boolean(selectedEmp.require_human_approval)}
                  onChange={e => setSelectedEmp({ ...selectedEmp, require_human_approval: e.target.checked ? 1 : 0 })}
                  style={{ width: '18px', height: '18px', cursor: 'pointer' }}
                />
                <label htmlFor="requireApproval" style={{ fontSize: '0.9rem', cursor: 'pointer' }}>
                  <strong>Bắt buộc Con người Phê duyệt trước khi ghi file hoặc gọi tool quan trọng (Human-in-the-loop)</strong>
                </label>
              </div>
            </div>
          )}
        </div>
      </div>
    );
  }

  return (
    <div style={{ height: '100%', display: 'flex', flexDirection: 'column', padding: '24px 28px', overflowY: 'auto', background: 'var(--bg-color)' }}>
      {/* Header Bar */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px', flexWrap: 'wrap', gap: '12px' }}>
        <div>
          <h2 style={{ margin: 0, fontSize: '1.4rem', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '10px', color: 'var(--text-primary)' }}>
            <span style={{
              display: 'inline-flex',
              alignItems: 'center',
              justifyContent: 'center',
              width: '36px',
              height: '36px',
              borderRadius: '10px',
              background: 'rgba(9, 105, 218, 0.1)',
              color: 'var(--accent-color, #0969da)'
            }}>
              <Users size={20} />
            </span>
            Nhân sự AI & Tổ chức
          </h2>
          <p style={{ margin: '4px 0 0', fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
            Định danh, phân quyền công cụ và chuyên môn hóa từng nhân sự AI chuyên biệt trong công ty.
          </p>
        </div>

        <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
          {statusMsg && <span style={{ color: '#16a34a', fontSize: '0.85rem', fontWeight: 600 }}>{statusMsg}</span>}
          
          {/* Quick Metrics Bar */}
          <div style={{
            display: 'flex',
            alignItems: 'center',
            gap: '12px',
            background: 'var(--card-bg, #ffffff)',
            border: '1px solid var(--border-color)',
            borderRadius: '8px',
            padding: '5px 12px',
            fontSize: '0.8rem',
            boxShadow: '0 1px 2px rgba(0,0,0,0.03)'
          }}>
            <span style={{ display: 'flex', alignItems: 'center', gap: '5px', color: 'var(--text-primary)', fontWeight: 600 }}>
              <Users size={14} color="#6366f1" /> {totalCount} Tổng
            </span>
            <span style={{ color: 'var(--border-color)' }}>|</span>
            <span style={{ display: 'flex', alignItems: 'center', gap: '5px', color: '#0284c7', fontWeight: 600 }}>
              <Bot size={14} /> {aiCount} AI
            </span>
            <span style={{ color: 'var(--border-color)' }}>|</span>
            <span style={{ display: 'flex', alignItems: 'center', gap: '5px', color: '#6366f1', fontWeight: 600 }}>
              <UserCheck size={14} /> {humanCount} Human
            </span>
          </div>

          {/* View Switcher */}
          <div style={{
            display: 'flex',
            background: 'rgba(0, 0, 0, 0.04)',
            border: '1px solid var(--border-color)',
            borderRadius: '8px',
            padding: '3px',
            gap: '4px'
          }}>
            <button
              onClick={() => setActiveView('grid')}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                padding: '6px 14px',
                background: activeView === 'grid' ? 'var(--card-bg, #ffffff)' : 'transparent',
                color: activeView === 'grid' ? 'var(--accent-color, #0969da)' : 'var(--text-secondary)',
                border: activeView === 'grid' ? '1px solid var(--border-color)' : '1px solid transparent',
                borderRadius: '6px',
                cursor: 'pointer',
                fontSize: '0.85rem',
                fontWeight: activeView === 'grid' ? 700 : 500,
                boxShadow: activeView === 'grid' ? '0 1px 3px rgba(0,0,0,0.08)' : 'none',
                transition: 'all 0.15s ease'
              }}
            >
              <LayoutGrid size={15} /> Danh sách
            </button>
            <button
              onClick={() => setActiveView('org')}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                padding: '6px 14px',
                background: activeView === 'org' ? 'var(--card-bg, #ffffff)' : 'transparent',
                color: activeView === 'org' ? 'var(--accent-color, #0969da)' : 'var(--text-secondary)',
                border: activeView === 'org' ? '1px solid var(--border-color)' : '1px solid transparent',
                borderRadius: '6px',
                cursor: 'pointer',
                fontSize: '0.85rem',
                fontWeight: activeView === 'org' ? 700 : 500,
                boxShadow: activeView === 'org' ? '0 1px 3px rgba(0,0,0,0.08)' : 'none',
                transition: 'all 0.15s ease'
              }}
            >
              <GitFork size={15} /> Sơ đồ tổ chức
            </button>
          </div>

          <button
            onClick={() => setShowTemplateModal(true)}
            style={{
              padding: '7px 16px',
              background: 'linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%)',
              color: '#ffffff',
              border: 'none',
              borderRadius: '8px',
              fontWeight: 700,
              fontSize: '0.88rem',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              boxShadow: '0 2px 8px rgba(99, 102, 241, 0.3)',
              transition: 'all 0.15s ease'
            }}
            onMouseOver={e => e.currentTarget.style.opacity = '0.9'}
            onMouseOut={e => e.currentTarget.style.opacity = '1.0'}
            title="Tuyển dụng nhân sự từ thư viện Bot Template chuẩn chuyên môn"
          >
            <Sparkles size={16} strokeWidth={2.2} /> Tuyển Dụng Từ Mẫu
          </button>

          <button
            onClick={() => setShowArchetypeModal(true)}
            style={{
              padding: '7px 16px',
              background: 'linear-gradient(135deg, rgba(99, 102, 241, 0.15) 0%, rgba(59, 130, 246, 0.15) 100%)',
              color: '#818cf8',
              border: '1px solid rgba(99, 102, 241, 0.3)',
              borderRadius: '8px',
              fontWeight: 700,
              fontSize: '0.88rem',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              boxShadow: '0 2px 6px rgba(0, 0, 0, 0.05)',
              transition: 'all 0.15s ease'
            }}
            onMouseOver={e => {
              e.currentTarget.style.borderColor = 'rgba(99, 102, 241, 0.6)';
              e.currentTarget.style.background = 'linear-gradient(135deg, rgba(99, 102, 241, 0.25) 0%, rgba(59, 130, 246, 0.25) 100%)';
            }}
            onMouseOut={e => {
              e.currentTarget.style.borderColor = 'rgba(99, 102, 241, 0.3)';
              e.currentTarget.style.background = 'linear-gradient(135deg, rgba(99, 102, 241, 0.15) 0%, rgba(59, 130, 246, 0.15) 100%)';
            }}
            title="Khởi tạo trọn bộ đội ngũ tác nhân AI theo mô hình doanh nghiệp chỉ với 1 cú click"
          >
            <Sparkles size={16} strokeWidth={2.2} /> Gói Mô Hình Squad (1-Click)
          </button>

          <button
            onClick={handleCreateNew}
            style={{
              padding: '7px 16px',
              background: 'linear-gradient(135deg, #10b981 0%, #059669 100%)',
              color: '#ffffff',
              border: 'none',
              borderRadius: '8px',
              fontWeight: 700,
              fontSize: '0.88rem',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              boxShadow: '0 2px 8px rgba(16, 185, 129, 0.3)',
              transition: 'all 0.15s ease'
            }}
            onMouseOver={e => e.currentTarget.style.opacity = '0.9'}
            onMouseOut={e => e.currentTarget.style.opacity = '1.0'}
            title="Thêm nhân sự mới"
          >
            <Plus size={16} strokeWidth={2.5} /> Mới
          </button>
        </div>
      </div>

      {loading ? (
        <div style={{ textAlign: 'center', padding: '40px', color: 'var(--text-secondary)' }}>Đang tải danh sách nhân sự...</div>
      ) : activeView === 'org' ? (
        /* Org Chart Interactive Canvas View */
        <div style={{ flex: 1, minHeight: '650px', display: 'flex', flexDirection: 'column' }}>
          <OrgChartCanvas
            data={orgChart as any}
            onEditEmployee={emp => {
              setSelectedEmp(emp as Employee);
              setIsEditing(true);
            }}
            onAddSubordinate={emp => handleAddSubordinate(emp as Employee)}
          />
        </div>
      ) : (
        /* Grid View */
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(330px, 1fr))', gap: '18px' }}>
          {employees.map(emp => {
            const isHuman = Boolean(emp.is_human);
            const deptStyle = DEPT_BADGES[emp.department] || { bg: 'rgba(100, 116, 139, 0.1)', text: '#64748b', border: 'rgba(100, 116, 139, 0.25)' };

            return (
              <div
                key={emp.id}
                style={{
                  background: 'var(--card-bg, #ffffff)',
                  border: isHuman ? '1.5px solid rgba(99, 102, 241, 0.4)' : '1px solid var(--border-color, #e2e8f0)',
                  borderRadius: '14px',
                  padding: '18px',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '14px',
                  boxShadow: isHuman
                    ? '0 4px 16px rgba(99, 102, 241, 0.08)'
                    : '0 2px 8px rgba(0,0,0,0.04)',
                  transition: 'all 0.2s ease',
                  position: 'relative'
                }}
                onMouseEnter={e => {
                  e.currentTarget.style.transform = 'translateY(-2px)';
                  e.currentTarget.style.boxShadow = isHuman
                    ? '0 8px 24px rgba(99, 102, 241, 0.15)'
                    : '0 8px 20px rgba(0,0,0,0.08)';
                }}
                onMouseLeave={e => {
                  e.currentTarget.style.transform = 'translateY(0)';
                  e.currentTarget.style.boxShadow = isHuman
                    ? '0 4px 16px rgba(99, 102, 241, 0.08)'
                    : '0 2px 8px rgba(0,0,0,0.04)';
                }}
              >
                {/* Card Top: Avatar, Name & Type Badge */}
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '8px' }}>
                  <div style={{ display: 'flex', gap: '12px', alignItems: 'center', minWidth: 0 }}>
                    <div style={{
                      width: '46px',
                      height: '46px',
                      borderRadius: '12px',
                      background: isHuman
                        ? 'linear-gradient(135deg, rgba(99, 102, 241, 0.15) 0%, rgba(168, 85, 247, 0.15) 100%)'
                        : 'linear-gradient(135deg, rgba(14, 165, 233, 0.12) 0%, rgba(99, 102, 241, 0.08) 100%)',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      fontSize: '1.5rem',
                      border: isHuman ? '1.5px solid rgba(99, 102, 241, 0.3)' : '1px solid var(--border-color)',
                      flexShrink: 0,
                      boxShadow: '0 2px 6px rgba(0,0,0,0.04)'
                    }}>
                      {emp.avatar || (isHuman ? '👤' : '🤖')}
                    </div>
                    <div style={{ minWidth: 0, flex: 1 }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
                        <span style={{
                          fontWeight: 700,
                          fontSize: '0.98rem',
                          color: 'var(--text-primary)',
                          whiteSpace: 'nowrap',
                          overflow: 'hidden',
                          textOverflow: 'ellipsis'
                        }} title={emp.name}>
                          {emp.name}
                        </span>
                      </div>
                      <div style={{
                        fontSize: '0.8rem',
                        color: 'var(--text-secondary)',
                        marginTop: '2px',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '6px',
                        whiteSpace: 'nowrap',
                        overflow: 'hidden',
                        textOverflow: 'ellipsis'
                      }}>
                        <span>{emp.role_title}</span>
                      </div>
                    </div>
                  </div>

                  {/* Type Badge with Icon */}
                  {isHuman ? (
                    <span style={{
                      display: 'inline-flex',
                      alignItems: 'center',
                      gap: '4px',
                      fontSize: '0.72rem',
                      padding: '3px 8px',
                      borderRadius: '20px',
                      background: 'rgba(99, 102, 241, 0.12)',
                      color: '#4f46e5',
                      border: '1px solid rgba(99, 102, 241, 0.25)',
                      fontWeight: 700,
                      flexShrink: 0,
                      letterSpacing: '0.3px'
                    }}>
                      <Crown size={12} /> Human
                    </span>
                  ) : (
                    <span style={{
                      display: 'inline-flex',
                      alignItems: 'center',
                      gap: '4px',
                      fontSize: '0.72rem',
                      padding: '3px 8px',
                      borderRadius: '20px',
                      background: 'rgba(14, 165, 233, 0.12)',
                      color: '#0284c7',
                      border: '1px solid rgba(14, 165, 233, 0.25)',
                      fontWeight: 700,
                      flexShrink: 0,
                      letterSpacing: '0.3px'
                    }}>
                      <Bot size={12} /> AI Agent
                    </span>
                  )}
                </div>

                {/* Department Tag & 4-Pillar Badges */}
                <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                    <span style={{
                      fontSize: '0.73rem',
                      padding: '2px 8px',
                      borderRadius: '6px',
                      background: deptStyle.bg,
                      color: deptStyle.text,
                      border: `1px solid ${deptStyle.border}`,
                      fontWeight: 600,
                      display: 'inline-flex',
                      alignItems: 'center',
                      gap: '4px'
                    }}>
                      <Layers size={11} /> {emp.department || 'General'}
                    </span>
                  </div>

                  {/* 4-Pillar Spec Badges */}
                  {!isHuman && (
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '5px' }}>
                      {emp.responsibilities && emp.responsibilities.length > 0 && (
                        <span style={{ fontSize: '0.7rem', padding: '2px 6px', background: 'rgba(16, 185, 129, 0.1)', color: '#059669', border: '1px solid rgba(16, 185, 129, 0.25)', borderRadius: '5px', fontWeight: 600 }}>
                          🎯 {emp.responsibilities.length} Nhiệm vụ
                        </span>
                      )}
                      {emp.non_goals && emp.non_goals.length > 0 && (
                        <span style={{ fontSize: '0.7rem', padding: '2px 6px', background: 'rgba(239, 68, 68, 0.1)', color: '#dc2626', border: '1px solid rgba(239, 68, 68, 0.25)', borderRadius: '5px', fontWeight: 600 }}>
                          🚫 {emp.non_goals.length} Ranh giới
                        </span>
                      )}
                      {emp.allowed_skills && emp.allowed_skills.length > 0 && (
                        <span style={{ fontSize: '0.7rem', padding: '2px 6px', background: 'rgba(139, 92, 246, 0.1)', color: '#7c3aed', border: '1px solid rgba(139, 92, 246, 0.25)', borderRadius: '5px', fontWeight: 600 }}>
                          ⚡ {emp.allowed_skills.length} SOPs
                        </span>
                      )}
                      {emp.working_state_files && emp.working_state_files.length > 0 && (
                        <span style={{ fontSize: '0.7rem', padding: '2px 6px', background: 'rgba(14, 165, 233, 0.1)', color: '#0284c7', border: '1px solid rgba(14, 165, 233, 0.25)', borderRadius: '5px', fontWeight: 600 }}>
                          📄 {emp.working_state_files.length} State files
                        </span>
                      )}
                    </div>
                  )}
                </div>

                {/* Specs Box: Clean, High-Contrast, Elegant Background with Icons */}
                <div style={{
                  fontSize: '0.82rem',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '6px',
                  background: 'rgba(9, 105, 218, 0.03)',
                  border: '1px solid var(--border-color)',
                  padding: '10px 12px',
                  borderRadius: '8px'
                }}>
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '8px' }}>
                    <span style={{ display: 'flex', alignItems: 'center', gap: '6px', color: 'var(--text-secondary)' }}>
                      <Cpu size={13} color="#6366f1" /> Mô hình:
                    </span>
                    <span style={{
                      fontWeight: 600,
                      color: 'var(--text-primary)',
                      fontSize: '0.78rem',
                      background: 'var(--card-bg)',
                      padding: '1px 6px',
                      borderRadius: '4px',
                      border: '1px solid var(--border-color)',
                      maxWidth: '180px',
                      whiteSpace: 'nowrap',
                      overflow: 'hidden',
                      textOverflow: 'ellipsis'
                    }} title={`${emp.llm_provider} / ${emp.model}`}>
                      {emp.model.split('/').pop() || emp.model}
                    </span>
                  </div>

                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '8px' }}>
                    <span style={{ display: 'flex', alignItems: 'center', gap: '6px', color: 'var(--text-secondary)' }}>
                      <Wrench size={13} color="#0284c7" /> Công cụ:
                    </span>
                    <span style={{ fontWeight: 600, color: 'var(--text-primary)' }}>
                      {emp.allowed_tools?.length || 0} tools
                    </span>
                  </div>

                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '8px' }}>
                    <span style={{ display: 'flex', alignItems: 'center', gap: '6px', color: 'var(--text-secondary)' }}>
                      <Zap size={13} color="#eab308" /> Hạn mức:
                    </span>
                    <span style={{ fontWeight: 600, color: 'var(--text-primary)' }}>
                      {(emp.token_budget_per_task || 50000).toLocaleString()} <span style={{ fontSize: '0.72rem', color: 'var(--text-secondary)' }}>tokens/task</span>
                    </span>
                  </div>

                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '8px' }}>
                    <span style={{ display: 'flex', alignItems: 'center', gap: '6px', color: 'var(--text-secondary)' }}>
                      {emp.require_human_approval ? (
                        <ShieldAlert size={13} color="#d97706" />
                      ) : (
                        <ShieldCheck size={13} color="#16a34a" />
                      )}
                      Phê duyệt:
                    </span>
                    <span style={{
                      fontSize: '0.75rem',
                      fontWeight: 600,
                      padding: '1px 6px',
                      borderRadius: '4px',
                      background: emp.require_human_approval ? 'rgba(217, 119, 6, 0.1)' : 'rgba(22, 163, 74, 0.1)',
                      color: emp.require_human_approval ? '#d97706' : '#16a34a',
                      border: emp.require_human_approval ? '1px solid rgba(217, 119, 6, 0.25)' : '1px solid rgba(22, 163, 74, 0.25)'
                    }}>
                      {emp.require_human_approval ? 'Cần User duyệt' : 'Tự động'}
                    </span>
                  </div>
                </div>

                {/* Footer Action Buttons */}
                <div style={{ display: 'flex', gap: '8px', marginTop: 'auto', paddingTop: '6px' }}>
                  <button
                    onClick={() => { setSelectedEmp(emp); setIsEditing(true); }}
                    style={{
                      flex: 1,
                      padding: '7px 12px',
                      background: 'rgba(9, 105, 218, 0.08)',
                      color: 'var(--accent-color, #0969da)',
                      border: '1px solid rgba(9, 105, 218, 0.25)',
                      borderRadius: '7px',
                      fontSize: '0.82rem',
                      fontWeight: 600,
                      cursor: 'pointer',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      gap: '6px',
                      transition: 'all 0.15s ease'
                    }}
                    onMouseOver={e => e.currentTarget.style.background = 'rgba(9, 105, 218, 0.15)'}
                    onMouseOut={e => e.currentTarget.style.background = 'rgba(9, 105, 218, 0.08)'}
                  >
                    <Pencil size={13} /> Chỉnh sửa
                  </button>
                  {!isHuman && (
                    <button
                      onClick={() => handleCloneEmployee(emp.id)}
                      disabled={cloningId === emp.id}
                      style={{
                        padding: '7px 10px',
                        background: 'rgba(16, 185, 129, 0.08)',
                        color: '#059669',
                        border: '1px solid rgba(16, 185, 129, 0.25)',
                        borderRadius: '7px',
                        fontSize: '0.82rem',
                        fontWeight: 600,
                        cursor: cloningId === emp.id ? 'wait' : 'pointer',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        gap: '4px',
                        transition: 'all 0.15s ease'
                      }}
                      onMouseOver={e => e.currentTarget.style.background = 'rgba(16, 185, 129, 0.15)'}
                      onMouseOut={e => e.currentTarget.style.background = 'rgba(16, 185, 129, 0.08)'}
                      title="Nhân bản bot này"
                    >
                      <Copy size={13} /> Nhân bản
                    </button>
                  )}
                  {!isHuman && emp.id !== 'emp_lead_pm' && (
                    <button
                      onClick={() => handleDeleteEmployee(emp.id)}
                      style={{
                        padding: '7px 10px',
                        background: 'transparent',
                        color: '#ef4444',
                        border: '1px solid rgba(239, 68, 68, 0.25)',
                        borderRadius: '7px',
                        fontSize: '0.82rem',
                        cursor: 'pointer',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        transition: 'all 0.15s ease'
                      }}
                      onMouseOver={e => e.currentTarget.style.background = 'rgba(239, 68, 68, 0.08)'}
                      onMouseOut={e => e.currentTarget.style.background = 'transparent'}
                      title="Xóa nhân sự"
                    >
                      <Trash2 size={14} />
                    </button>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Create Bot Modal (Dual-Mode Quick & Advanced) */}
      <CreateBotModal
        isOpen={showCreateModal}
        onClose={() => setShowCreateModal(false)}
        initialPrompt={createInitialPrompt}
        initialTemplate={createInitialTemplate}
        onCreated={async (newEmp) => {
          setStatusMsg(`Đã tạo thành công bot "${newEmp.name}"!`);
          setTimeout(() => setStatusMsg(''), 3500);
          await fetchEmployees();
        }}
      />

      {/* Bot Template Marketplace Modal */}
      <BotTemplateModal
        isOpen={showTemplateModal}
        onClose={() => setShowTemplateModal(false)}
        onHired={(newEmp) => {
          fetchEmployees();
          if (newEmp) {
            setSelectedEmp(newEmp);
            setIsEditing(true);
            setEditTab('boundaries');
          }
        }}
        onRemix={(tpl) => {
          setShowTemplateModal(false);
          setCreateInitialPrompt(tpl.role_summary || tpl.tagline || '');
          setCreateInitialTemplate(tpl);
          setShowCreateModal(true);
        }}
        onOpenArchetypes={() => {
          setShowTemplateModal(false);
          setShowArchetypeModal(true);
        }}
      />

      {/* 1-Click Archetype Squad Setup Modal */}
      <ArchetypeSquadModal
        isOpen={showArchetypeModal}
        onClose={() => setShowArchetypeModal(false)}
        currentEmployees={employees}
        onSquadHired={async (result) => {
          setStatusMsg(`🎉 Đã kích hoạt ${result.archetype_name || 'Squad'}! Tuyển mới ${result.created_count} bot.`);
          setTimeout(() => setStatusMsg(''), 4000);
          await fetchEmployees();
        }}
      />
    </div>
  );
}
