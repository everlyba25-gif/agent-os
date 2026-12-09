'use client';

import React, { useState, useEffect, useCallback, useRef } from 'react';
import { getApiUrl } from '@/utils/api';
import { useAppModal } from '@/components/AppModalProvider';
import WorkflowCanvas from './WorkflowCanvas';

interface GraphNode {
  id: string;
  title: string;
  assignee_id: string;
  recommended_role?: string;
  is_human?: boolean;
  instruction: string;
  input_artifact?: string;
  output_artifact?: string;
  x?: number;
  y?: number;
  execution_mode?: 'SEQUENTIAL' | 'PARALLEL';
  assignee_mode?: 'SINGLE_AGENT' | 'MULTI_AGENT';
  parallel_assignees?: string[];
  split_strategy?: 'BY_AGENT_ROLE' | 'AUTO_DECOMPOSE';
  join_strategy?: 'BARRIER_JOIN' | 'FIRST_COMPLETE';
}

interface GraphEdge {
  from: string;
  to: string;
  condition: string;
  max_loops?: number;
  fallback?: string;
}

interface CollaborationPattern {
  id: string;
  name: string;
  description: string;
  category: string;
  graph_definition: {
    nodes: GraphNode[];
    edges: GraphEdge[];
  };
}

interface ProjectOption {
  id: number;
  name: string;
}

interface EmployeeOption {
  id: string;
  name: string;
  avatar: string;
  role_title: string;
  is_human?: boolean | number;
}

export const RECOMMENDED_TEMPLATE_ROLES = [
  { id: 'projects_manager', title: 'Projects Manager', department: 'Management', badge: '🏢 Quản Trị Dự Án' },
  { id: 'cooper_intel', title: 'Cooper Intelligence', department: 'Research', badge: '🔍 Nghiên Cứu & Intel' },
  { id: 'writing_bot', title: 'Writing Bot', department: 'Content', badge: '✍️ Soạn Thảo & Chuốt Văn' },
  { id: 'seo_aeo_desk', title: 'SEO & AEO Desk', department: 'Content', badge: '🔎 SEO & AI Engine Briefs' },
  { id: 'stills_clips_desk', title: 'Stills & Clips Desk', department: 'Content', badge: '🎬 Xử Lý Hình Ảnh & Clip' },
  { id: 'outbound_prospecting', title: 'Outbound Prospecting (PG)', department: 'Sales', badge: '💼 Tiếp Cận Khách Hàng' },
  { id: 'gtm_loop_closer', title: 'GTM Loop Closer', department: 'Sales', badge: '🔄 Đóng Vòng Lặp & Cam Kết' },
  { id: 'engineer_supervisor', title: 'Engineer Supervisor', department: 'Engineering', badge: '🛡️ Giám Sát Kỹ Thuật & CI' },
  { id: 'senior_developer', title: 'Senior Fullstack Developer', department: 'Engineering', badge: '💻 Lập Trình Viên Cao Cấp' },
  { id: 'qa_security_reviewer', title: 'QA & Security Reviewer', department: 'Engineering', badge: '🧪 Kiểm Thử & Bảo Mật' },
  { id: 'figma_bro', title: 'Figma Bro', department: 'Design', badge: '🎨 Thiết Kế & Design Token' },
  { id: 'recruiting_coordinator', title: 'Recruiting Coordinator', department: 'People', badge: '👥 Điều Phối Tuyển Dụng' },
  { id: 'haggle_bot', title: 'Haggle Bot', department: 'Finance', badge: '💰 Đàm Phán & Tiết Kiệm SaaS' },
  { id: 'office_ops_desk', title: 'Office Ops Desk', department: 'Operations', badge: '📦 Vận Hành & Thiết Bị' },
];

// Built-in presets for quick instantiation
const PATTERN_PRESETS: Partial<CollaborationPattern>[] = [
  {
    name: 'Quy Trình Phát Triển Tính Năng (Feature Dev Loop)',
    category: 'Software Engineering',
    description: 'Quy trình chuẩn: Elena phân tích yêu cầu -> User hiệu đính specs -> Nhiều Coders lập trình song song -> Barrier Join -> QA Test & Loop phản biện -> User nghiệm thu.',
    graph_definition: {
      nodes: [
        { id: 'step_spec', title: '1. Nghiên cứu & Soạn Specs', assignee_id: 'emp_researcher', is_human: false, instruction: 'Thu thập tài liệu, nghiên cứu kiến trúc và viết specs chi tiết.', output_artifact: 'specs.md' },
        { id: 'step_human_review', title: '2. User Hiệu Đính Specs', assignee_id: 'emp_human', is_human: true, instruction: 'Xem lại specs, bổ sung ràng buộc kinh doanh và phê duyệt.', input_artifact: 'specs.md', output_artifact: 'approved_specs.md' },
        { id: 'step_dev', title: '3. Lập Trình & Viết Code', assignee_id: 'emp_developer', is_human: false, instruction: 'Hiện thực tính năng dựa trên specs đã duyệt.', input_artifact: 'approved_specs.md', output_artifact: 'code_diff.md', execution_mode: 'PARALLEL', assignee_mode: 'MULTI_AGENT', parallel_assignees: ['emp_developer', 'emp_qa'], join_strategy: 'BARRIER_JOIN' },
        { id: 'step_qa', title: '4. Kiểm Thử Tự Động & QA', assignee_id: 'emp_qa', is_human: false, instruction: 'Chạy test suite, kiểm tra edge cases và đánh giá PASS/FAIL.', input_artifact: 'code_diff.md', output_artifact: 'qa_report.md' },
        { id: 'step_final_signoff', title: '5. Nghiệm Thu & Release', assignee_id: 'emp_human', is_human: true, instruction: 'User kiểm tra báo cáo QA và bàn giao triển khai.', input_artifact: 'qa_report.md' }
      ],
      edges: [
        { from: 'step_spec', to: 'step_human_review', condition: 'ON_SUCCESS' },
        { from: 'step_human_review', to: 'step_dev', condition: 'ON_USER_APPROVAL' },
        { from: 'step_dev', to: 'step_qa', condition: 'ON_SUCCESS' },
        { from: 'step_qa', to: 'step_dev', condition: 'ON_QA_FAIL', max_loops: 3, fallback: 'ESCALATE_TO_HUMAN' },
        { from: 'step_qa', to: 'step_final_signoff', condition: 'ON_SUCCESS' }
      ]
    }
  },
  {
    name: 'Quy Trình Nghiên Cứu & Báo Cáo Chuyên Sâu (Research & Synthesis)',
    category: 'Research & Content',
    description: 'Elena tổng hợp dữ liệu -> AI Lead PM cấu trúc bài viết -> User hiệu đính và xuất bản.',
    graph_definition: {
      nodes: [
        { id: 'step_crawl', title: '1. Khảo sát & Thu thập Dữ liệu', assignee_id: 'emp_researcher', is_human: false, instruction: 'Search web, tổng hợp số liệu và phân tích đối thủ.', output_artifact: 'raw_research.json' },
        { id: 'step_draft', title: '2. Soạn Thảo Báo Cáo', assignee_id: 'emp_lead_pm', is_human: false, instruction: 'Đúc kết insight và viết báo cáo hoàn chỉnh dạng Markdown.', input_artifact: 'raw_research.json', output_artifact: 'draft_report.md' },
        { id: 'step_refine', title: '3. Founder Hiệu Đính & Xuất Bản', assignee_id: 'emp_human', is_human: true, instruction: 'Chỉnh sửa giọng điệu, kiểm tra insight và xuất bản.', input_artifact: 'draft_report.md', output_artifact: 'final_report.md' }
      ],
      edges: [
        { from: 'step_crawl', to: 'step_draft', condition: 'ON_SUCCESS' },
        { from: 'step_draft', to: 'step_refine', condition: 'ON_SUCCESS' }
      ]
    }
  }
];

export default function PatternStudio() {
  const { showAlert } = useAppModal();
  const [patterns, setPatterns] = useState<CollaborationPattern[]>([]);
  const [employees, setEmployees] = useState<EmployeeOption[]>([]);
  const [projects, setProjects] = useState<ProjectOption[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedPattern, setSelectedPattern] = useState<CollaborationPattern | null>(null);
  
  // View mode: 'block' (Block Editor), 'canvas' (Visual Node Graph Canvas), 'json' (JSON Code)
  const [viewMode, setViewMode] = useState<'block' | 'canvas' | 'json'>('block');
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);
  const [showNodeModal, setShowNodeModal] = useState(false);

  // Apply Modal state
  const [applyModalOpen, setApplyModalOpen] = useState(false);
  const [targetProjectId, setTargetProjectId] = useState<number | null>(null);
  const [applyStatus, setApplyStatus] = useState('');

  // Import / Export JSON modal state
  const [importModalOpen, setImportModalOpen] = useState(false);
  const [importJsonText, setImportJsonText] = useState('');
  const [importError, setImportError] = useState('');
  const [importing, setImporting] = useState(false);

  // Canvas View state
  const [zoomLevel, setZoomLevel] = useState(1);
  const [panOffset, setPanOffset] = useState({ x: 40, y: 40 });
  const [isPanning, setIsPanning] = useState(false);
  const [startPan, setStartPan] = useState({ x: 0, y: 0 });
  const canvasRef = useRef<HTMLDivElement>(null);

  const fetchInitialData = useCallback(async () => {
    setLoading(true);
    try {
      const [resPat, resEmp, resProj] = await Promise.all([
        fetch(getApiUrl('/patterns')),
        fetch(getApiUrl('/employees')),
        fetch(getApiUrl('/kanban/projects'))
      ]);
      if (resPat.ok) {
        const d = await resPat.json();
        setPatterns(d.patterns || []);
        if (d.patterns && d.patterns.length > 0 && !selectedPattern) {
          setSelectedPattern(d.patterns[0]);
          setSelectedNodeId(null);
        }
      }
      if (resEmp.ok) {
        const d = await resEmp.json();
        setEmployees(d.employees || []);
      }
      if (resProj.ok) {
        const d = await resProj.json();
        setProjects(d.projects || []);
        if (d.projects?.length > 0) {
          setTargetProjectId(d.projects[0].id);
        }
      }
    } catch (e) {
      console.error('Failed to load pattern studio data:', e);
    } finally {
      setLoading(false);
    }
  }, [selectedPattern]);

  useEffect(() => {
    fetchInitialData();
  }, [fetchInitialData]);

  const getEmployeeDisplay = (empId: string) => {
    const emp = employees.find(e => e.id === empId);
    if (!emp) return { name: empId, avatar: '🤖', isHuman: false, role: 'Agent' };
    return { name: emp.name, avatar: emp.avatar || '🤖', isHuman: Boolean(emp.is_human), role: emp.role_title || 'Specialist' };
  };

  const handleSavePattern = async () => {
    if (!selectedPattern) return;
    try {
      const res = await fetch(getApiUrl('/patterns'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(selectedPattern)
      });
      if (res.ok) {
        showAlert('Thành công', 'Đã lưu quy trình phối hợp thành công!');
        fetchInitialData();
      } else {
        const err = await res.json().catch(() => ({}));
        showAlert('Lỗi lưu quy trình', err.detail || 'Không thể lưu quy trình.');
      }
    } catch (e) {
      console.error('Failed to save pattern:', e);
      showAlert('Lỗi kết nối', 'Lỗi kết nối khi lưu quy trình.');
    }
  };

  const handleApplyPattern = async () => {
    if (!selectedPattern || !targetProjectId) return;
    setApplyStatus('Đang khởi tạo các thẻ Task & Giai đoạn cho dự án...');
    try {
      const res = await fetch(getApiUrl(`/patterns/${selectedPattern.id}/apply-to-project`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          project_id: targetProjectId,
          phase_name: `Phase: ${selectedPattern.name}`
        })
      });
      if (res.ok) {
        const d = await res.json();
        setApplyStatus(`✅ Đã áp dụng thành công! Khởi tạo ${d.tasks_created_count} tasks trên Kanban.`);
        setTimeout(() => {
          setApplyModalOpen(false);
          setApplyStatus('');
        }, 2000);
      } else {
        const err = await res.json();
        setApplyStatus(`❌ Lỗi: ${err.detail || 'Không thể áp dụng'}`);
      }
    } catch (e) {
      setApplyStatus('❌ Lỗi kết nối khi áp dụng pattern');
    }
  };

  const handleCreateNewPattern = (presetIndex?: number) => {
    const preset = presetIndex !== undefined ? PATTERN_PRESETS[presetIndex] : null;
    const newPat: CollaborationPattern = {
      id: `pat_${Math.random().toString(36).substring(2, 7)}`,
      name: preset?.name || 'New Custom Collaboration Flow',
      description: preset?.description || 'Mô tả quy trình phối hợp mới...',
      category: preset?.category || 'General',
      graph_definition: preset?.graph_definition ? JSON.parse(JSON.stringify(preset.graph_definition)) : {
        nodes: [
          {
            id: 'step_1',
            title: '1. Khởi tạo & Nghiên Cứu',
            assignee_id: 'emp_researcher',
            is_human: false,
            instruction: 'Thu thập thông tin và tạo bản phác thảo...',
            output_artifact: 'step1_draft.md'
          },
          {
            id: 'step_2',
            title: '2. User Hiệu Đính & Bàn Giao',
            assignee_id: 'emp_human',
            is_human: true,
            instruction: 'User kiểm tra và hiệu đính bản phác thảo...',
            input_artifact: 'step1_draft.md',
            output_artifact: 'step2_approved.md'
          }
        ],
        edges: [
          { from: 'step_1', to: 'step_2', condition: 'ON_SUCCESS' }
        ]
      }
    };
    setSelectedPattern(newPat);
    setSelectedNodeId(newPat.graph_definition.nodes[0]?.id || null);
  };

  const handleExportPattern = () => {
    if (!selectedPattern) return;
    const jsonStr = JSON.stringify(selectedPattern, null, 2);
    const blob = new Blob([jsonStr], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${selectedPattern.id || 'pattern'}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleImportPattern = async () => {
    if (!importJsonText.trim()) {
      setImportError('Vui lòng dán nội dung JSON hợp lệ hoặc chọn file!');
      return;
    }
    setImporting(true);
    setImportError('');
    try {
      const res = await fetch(getApiUrl('/patterns/import'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ json: importJsonText }),
      });
      if (res.ok) {
        const d = await res.json();
        await fetchInitialData();
        if (d.pattern) {
          setSelectedPattern(d.pattern);
          setSelectedNodeId(d.pattern.graph_definition?.nodes?.[0]?.id || null);
        }
        setImportModalOpen(false);
        setImportJsonText('');
      } else {
        const err = await res.json();
        setImportError(err.detail || 'Lỗi nhập dữ liệu Pattern JSON');
      }
    } catch (e: any) {
      setImportError(`Lỗi kết nối máy chủ: ${e.message}`);
    } finally {
      setImporting(false);
    }
  };

  // Node manipulation helpers for Block and Canvas Editor
  const handleUpdateNode = (nodeId: string, updates: Partial<GraphNode>) => {
    if (!selectedPattern) return;
    const updatedNodes = selectedPattern.graph_definition.nodes.map(n => {
      if (n.id === nodeId) {
        const merged = { ...n, ...updates };
        if (updates.assignee_id) {
          merged.is_human = updates.assignee_id === 'emp_human';
        }
        return merged;
      }
      return n;
    });
    setSelectedPattern({
      ...selectedPattern,
      graph_definition: {
        ...selectedPattern.graph_definition,
        nodes: updatedNodes
      }
    });
  };

  const handleAddNode = (afterNodeId?: string) => {
    if (!selectedPattern) return;
    const newId = `step_${Date.now().toString(36).substring(3, 7)}`;
    const newNode: GraphNode = {
      id: newId,
      title: `Bước ${selectedPattern.graph_definition.nodes.length + 1}`,
      assignee_id: 'emp_developer',
      is_human: false,
      instruction: 'Nhập hướng dẫn thực hiện cho tác nhân...',
      output_artifact: `${newId}_out.md`
    };

    const newNodes = [...selectedPattern.graph_definition.nodes];
    const newEdges = [...selectedPattern.graph_definition.edges];

    if (afterNodeId) {
      const idx = newNodes.findIndex(n => n.id === afterNodeId);
      if (idx !== -1) {
        newNodes.splice(idx + 1, 0, newNode);
        newEdges.push({ from: afterNodeId, to: newId, condition: 'ON_SUCCESS' });
      } else {
        newNodes.push(newNode);
      }
    } else {
      if (newNodes.length > 0) {
        const lastNode = newNodes[newNodes.length - 1];
        newEdges.push({ from: lastNode.id, to: newId, condition: 'ON_SUCCESS' });
      }
      newNodes.push(newNode);
    }

    setSelectedPattern({
      ...selectedPattern,
      graph_definition: { nodes: newNodes, edges: newEdges }
    });
    setSelectedNodeId(newId);
    setShowNodeModal(true);
  };

  const handleDeleteNode = (nodeId: string) => {
    if (!selectedPattern) return;
    if (selectedPattern.graph_definition.nodes.length <= 1) {
      showAlert('Thông báo', 'Một quy trình phải có ít nhất 1 Node!');
      return;
    }
    const filteredNodes = selectedPattern.graph_definition.nodes.filter(n => n.id !== nodeId);
    const filteredEdges = selectedPattern.graph_definition.edges.filter(e => e.from !== nodeId && e.to !== nodeId);
    setSelectedPattern({
      ...selectedPattern,
      graph_definition: { nodes: filteredNodes, edges: filteredEdges }
    });
    setSelectedNodeId(filteredNodes[0]?.id || null);
  };

  const handleAddEdge = (fromNodeId: string, toNodeId: string, condition: string = 'ON_SUCCESS') => {
    if (!selectedPattern || fromNodeId === toNodeId) return;
    const exists = selectedPattern.graph_definition.edges.some(e => e.from === fromNodeId && e.to === toNodeId && e.condition === condition);
    if (exists) return;
    const newEdge: GraphEdge = {
      from: fromNodeId,
      to: toNodeId,
      condition,
      max_loops: condition === 'ON_QA_FAIL' ? 3 : undefined,
      fallback: condition === 'ON_QA_FAIL' ? 'ESCALATE_TO_HUMAN' : undefined
    };
    setSelectedPattern({
      ...selectedPattern,
      graph_definition: {
        ...selectedPattern.graph_definition,
        edges: [...selectedPattern.graph_definition.edges, newEdge]
      }
    });
  };

  const handleDeleteEdge = (from: string, to: string, condition: string) => {
    if (!selectedPattern) return;
    const filteredEdges = selectedPattern.graph_definition.edges.filter(
      e => !(e.from === from && e.to === to && e.condition === condition)
    );
    setSelectedPattern({
      ...selectedPattern,
      graph_definition: {
        ...selectedPattern.graph_definition,
        edges: filteredEdges
      }
    });
  };

  const selectedNode = selectedPattern?.graph_definition?.nodes?.find(n => n.id === selectedNodeId) || null;

  return (
    <div style={{ height: '100%', display: 'flex', flexDirection: 'column', padding: '16px 20px', overflow: 'hidden' }}>
      {/* Top Header Bar */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px', flexShrink: 0 }}>
        <div>
          <h2 style={{ margin: 0, fontSize: '1.35rem', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '8px' }}>
            <span>🔄</span> Mô hình Cộng tác
          </h2>
          <p style={{ margin: '3px 0 0', fontSize: '0.82rem', color: 'var(--text-secondary)' }}>
            Thiết kế quy trình phối hợp
          </p>
        </div>

        {/* Action Buttons */}
        <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
          {/* Preset templates dropdown */}
          <select
            onChange={e => {
              if (e.target.value !== '') {
                handleCreateNewPattern(parseInt(e.target.value));
                e.target.value = '';
              }
            }}
            style={{
              padding: '7px 12px',
              fontSize: '0.82rem',
              background: 'var(--input-bg)',
              border: '1px solid var(--border-color)',
              borderRadius: '6px',
              color: 'var(--text-primary)',
              cursor: 'pointer'
            }}
          >
            <option value="">📁 Nạp Quy Trình Mẫu...</option>
            {PATTERN_PRESETS.map((p, idx) => (
              <option key={idx} value={idx}>{p.name}</option>
            ))}
          </select>

          <button
            onClick={() => handleCreateNewPattern()}
            style={{ padding: '7px 14px', background: '#2ea043', color: '#fff', border: 'none', borderRadius: '6px', fontWeight: 600, fontSize: '0.82rem', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '6px' }}
          >
            ➕ Tạo Mới
          </button>

          <button
            onClick={() => {
              setImportError('');
              setImportJsonText('');
              setImportModalOpen(true);
            }}
            style={{ padding: '7px 12px', background: 'var(--card-bg)', color: 'var(--text-primary)', border: '1px solid var(--border-color)', borderRadius: '6px', fontWeight: 600, fontSize: '0.82rem', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '6px' }}
            title="Nhập quy trình từ file hoặc chuỗi JSON"
          >
            📥 Nhập JSON
          </button>

          {selectedPattern && (
            <>
              <button
                onClick={handleExportPattern}
                style={{ padding: '7px 12px', background: 'var(--card-bg)', color: 'var(--text-primary)', border: '1px solid var(--border-color)', borderRadius: '6px', fontWeight: 600, fontSize: '0.82rem', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '6px' }}
                title="Tải cấu hình Pattern dạng file .json"
              >
                📤 Xuất JSON
              </button>
              <button
                onClick={handleSavePattern}
                style={{ padding: '7px 14px', background: 'var(--accent-color)', color: '#fff', border: 'none', borderRadius: '6px', fontWeight: 600, fontSize: '0.82rem', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '6px' }}
              >
                💾 Lưu Pattern
              </button>
              <button
                onClick={() => setApplyModalOpen(true)}
                style={{ padding: '7px 14px', background: '#8957e5', color: '#fff', border: 'none', borderRadius: '6px', fontWeight: 600, fontSize: '0.82rem', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '6px' }}
              >
                🚀 Áp Dụng Cho Dự Án
              </button>
            </>
          )}
        </div>
      </div>

      {loading ? (
        <div style={{ textAlign: 'center', padding: '40px', color: 'var(--text-secondary)' }}>Đang tải quy trình mẫu...</div>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: '280px 1fr', gap: '16px', flex: 1, minHeight: 0 }}>
          {/* Left Column: Patterns Navigation List */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', overflowY: 'auto', paddingRight: '4px' }}>
            <div style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.5px', padding: '4px 0' }}>
              Danh Sách Quy Trình ({patterns.length})
            </div>

            {patterns.map(pat => {
              const isSelected = selectedPattern?.id === pat.id;
              return (
                <div
                  key={pat.id}
                  onClick={() => {
                    setSelectedPattern(pat);
                    setSelectedNodeId(null);
                  }}
                  style={{
                    padding: '12px 14px',
                    background: isSelected ? 'rgba(9, 105, 218, 0.12)' : 'var(--card-bg)',
                    border: isSelected ? '1px solid var(--accent-color)' : '1px solid var(--border-color)',
                    borderRadius: '8px',
                    cursor: 'pointer',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: '4px',
                    transition: 'all 0.15s ease'
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span style={{ fontWeight: 700, fontSize: '0.9rem', color: isSelected ? 'var(--accent-color)' : 'var(--text-primary)' }}>
                      {pat.name}
                    </span>
                  </div>
                  <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', display: '-webkit-box', WebkitLineClamp: 2, WebkitBoxOrient: 'vertical', overflow: 'hidden' }}>
                    {pat.description}
                  </div>
                  <div style={{ fontSize: '0.72rem', color: 'var(--text-secondary)', marginTop: '2px', display: 'flex', gap: '8px' }}>
                    <span>🔢 {pat.graph_definition?.nodes?.length || 0} nodes</span>
                    <span>🔗 {pat.graph_definition?.edges?.length || 0} edges</span>
                  </div>
                </div>
              );
            })}
          </div>

          {/* Right Main Column: Pattern Details & Dual-Mode Studio */}
          {selectedPattern ? (
            <div style={{ background: 'var(--card-bg)', border: '1px solid var(--border-color)', borderRadius: '10px', display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
              {/* Pattern Info & Mode Switcher Bar */}
              <div style={{ padding: '10px 16px', borderBottom: '1px solid var(--border-color)', display: 'flex', justifyContent: 'space-between', alignItems: 'center', background: 'rgba(0,0,0,0.02)' }}>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '2px', flex: 1, minWidth: 0, marginRight: '16px' }}>
                  <input
                    type="text"
                    value={selectedPattern.name}
                    onChange={e => setSelectedPattern({ ...selectedPattern, name: e.target.value })}
                    style={{
                      fontSize: '1.15rem',
                      fontWeight: 700,
                      background: 'transparent',
                      border: '1px solid transparent',
                      borderRadius: '4px',
                      padding: '2px 4px',
                      color: 'var(--text-primary)',
                      width: '100%',
                      maxWidth: '650px'
                    }}
                    placeholder="Tên quy trình..."
                  />
                  <div style={{ paddingLeft: '4px' }}>
                    <span style={{ fontSize: '0.72rem', color: 'var(--text-secondary)', fontWeight: 500 }}>
                      🏷️ {selectedPattern.category}
                    </span>
                  </div>
                </div>

                {/* View Mode Segmented Control */}
                <div style={{ display: 'flex', background: 'var(--input-bg)', border: '1px solid var(--border-color)', borderRadius: '6px', padding: '2px' }}>
                  <button
                    onClick={() => setViewMode('block')}
                    style={{
                      padding: '5px 12px',
                      fontSize: '0.78rem',
                      fontWeight: 600,
                      border: 'none',
                      borderRadius: '4px',
                      cursor: 'pointer',
                      background: viewMode === 'block' ? 'var(--accent-color)' : 'transparent',
                      color: viewMode === 'block' ? '#fff' : 'var(--text-secondary)'
                    }}
                  >
                    📋 Khối
                  </button>
                  <button
                    onClick={() => setViewMode('canvas')}
                    style={{
                      padding: '5px 12px',
                      fontSize: '0.78rem',
                      fontWeight: 600,
                      border: 'none',
                      borderRadius: '4px',
                      cursor: 'pointer',
                      background: viewMode === 'canvas' ? 'var(--accent-color)' : 'transparent',
                      color: viewMode === 'canvas' ? '#fff' : 'var(--text-secondary)'
                    }}
                  >
                    🎨 Sơ đồ
                  </button>
                  <button
                    onClick={() => setViewMode('json')}
                    style={{
                      padding: '5px 12px',
                      fontSize: '0.78rem',
                      fontWeight: 600,
                      border: 'none',
                      borderRadius: '4px',
                      cursor: 'pointer',
                      background: viewMode === 'json' ? 'var(--accent-color)' : 'transparent',
                      color: viewMode === 'json' ? '#fff' : 'var(--text-secondary)'
                    }}
                  >
                    🛠️ JSON
                  </button>
                </div>
              </div>

              {/* View Mode 1: Block Editor (Danh sách các khối nhiệm vụ dạng Full-Width) */}
              {viewMode === 'block' && (
                <div style={{ flex: 1, padding: '20px 24px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '14px' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid var(--border-color)', paddingBottom: '12px' }}>
                    <span style={{ fontSize: '0.9rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                      CÁC BƯỚC THỰC THI (GRAPH NODES)
                    </span>
                    <button
                      onClick={() => handleAddNode()}
                      style={{ padding: '6px 14px', fontSize: '0.82rem', background: '#2ea043', color: '#fff', border: 'none', borderRadius: '6px', cursor: 'pointer', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '6px' }}
                    >
                      ➕ Thêm
                    </button>
                  </div>

                  {selectedPattern.graph_definition?.nodes?.map((node, idx) => {
                    const emp = getEmployeeDisplay(node.assignee_id);
                    const isSelected = selectedNodeId === node.id;
                    const outgoingEdges = selectedPattern.graph_definition?.edges?.filter(e => e.from === node.id) || [];

                    return (
                      <div
                        key={node.id}
                        onClick={() => {
                          setSelectedNodeId(node.id);
                          setShowNodeModal(true);
                        }}
                        style={{
                          padding: '16px 20px',
                          background: isSelected ? 'rgba(9, 105, 218, 0.08)' : 'var(--panel-bg)',
                          border: isSelected ? '1px solid var(--accent-color)' : '1px solid var(--border-color)',
                          borderRadius: '10px',
                          cursor: 'pointer',
                          display: 'flex',
                          flexDirection: 'column',
                          gap: '10px',
                          transition: 'all 0.15s ease-in-out',
                          boxShadow: '0 2px 8px rgba(0,0,0,0.03)',
                        }}
                      >
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                            <span style={{ width: '26px', height: '26px', borderRadius: '50%', background: 'var(--accent-color)', color: '#fff', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '0.8rem', fontWeight: 700 }}>
                              {idx + 1}
                            </span>
                            <span style={{ fontSize: '1.25rem' }}>{emp.avatar}</span>
                            <span style={{ fontWeight: 700, fontSize: '0.98rem', color: 'var(--text-primary)' }}>
                              {node.title}
                            </span>
                            {emp.isHuman && (
                              <span style={{ fontSize: '0.68rem', padding: '2px 8px', background: '#388bfd', color: '#fff', borderRadius: '6px', fontWeight: 600 }}>
                                HUMAN CHECKPOINT
                              </span>
                            )}
                          </div>

                          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                            <button
                              onClick={(e) => {
                                e.stopPropagation();
                                setSelectedNodeId(node.id);
                                setShowNodeModal(true);
                              }}
                              style={{ padding: '4px 10px', fontSize: '0.78rem', background: 'rgba(9,105,218,0.1)', color: 'var(--accent-color)', border: '1px solid rgba(9,105,218,0.2)', borderRadius: '6px', cursor: 'pointer', fontWeight: 600 }}
                            >
                              ✏️ Thuộc tính
                            </button>
                            <button
                              onClick={e => { e.stopPropagation(); handleDeleteNode(node.id); }}
                              style={{ background: 'transparent', border: 'none', color: '#f85149', cursor: 'pointer', fontSize: '0.9rem', padding: '4px' }}
                              title="Xóa node này"
                            >
                              🗑️
                            </button>
                          </div>
                        </div>

                        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
                          <span style={{ fontSize: '0.83rem', color: 'var(--text-secondary)' }}>
                            Phụ trách: <strong>{emp.name} ({emp.role})</strong>
                          </span>
                          {node.recommended_role && (
                            <span style={{
                              fontSize: '0.72rem',
                              padding: '2px 8px',
                              borderRadius: '12px',
                              background: 'rgba(99, 102, 241, 0.1)',
                              color: '#6366f1',
                              border: '1px solid rgba(99, 102, 241, 0.25)',
                              fontWeight: 600
                            }}>
                              🎯 Mẫu: {RECOMMENDED_TEMPLATE_ROLES.find(r => r.id === node.recommended_role)?.title || node.recommended_role}
                            </span>
                          )}
                        </div>

                        <div style={{ fontSize: '0.82rem', color: 'var(--text-primary)', background: 'var(--bg-color)', padding: '8px 12px', borderRadius: '6px', border: '1px solid var(--border-color)', lineHeight: 1.5 }}>
                          <em>{node.instruction || 'Chưa có chỉ thị'}</em>
                        </div>

                        {(node.input_artifact || node.output_artifact) && (
                          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', marginTop: '3px' }}>
                            {node.input_artifact && (
                              <span style={{
                                fontSize: '0.74rem',
                                padding: '3px 8px',
                                borderRadius: '6px',
                                background: 'rgba(2, 132, 199, 0.08)',
                                color: '#0284c7',
                                border: '1px solid rgba(2, 132, 199, 0.25)',
                                fontWeight: 600,
                                display: 'inline-flex',
                                alignItems: 'center',
                                gap: '4px'
                              }}>
                                📥 Hợp đồng vào: <code style={{ fontFamily: 'monospace', fontWeight: 700 }}>{node.input_artifact}</code>
                              </span>
                            )}
                            {node.output_artifact && (
                              <span style={{
                                fontSize: '0.74rem',
                                padding: '3px 8px',
                                borderRadius: '6px',
                                background: 'rgba(16, 185, 129, 0.08)',
                                color: '#059669',
                                border: '1px solid rgba(16, 185, 129, 0.25)',
                                fontWeight: 600,
                                display: 'inline-flex',
                                alignItems: 'center',
                                gap: '4px'
                              }}>
                                📤 Hợp đồng ra: <code style={{ fontFamily: 'monospace', fontWeight: 700 }}>{node.output_artifact}</code>
                              </span>
                            )}
                          </div>
                        )}

                        {/* Outgoing transitions */}
                        {outgoingEdges.length > 0 && (
                          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', marginTop: '4px' }}>
                            {outgoingEdges.map((edge, eIdx) => (
                              <span
                                key={eIdx}
                                style={{
                                  fontSize: '0.75rem',
                                  padding: '3px 10px',
                                  borderRadius: '6px',
                                  background: edge.condition === 'ON_QA_FAIL' ? 'rgba(248, 81, 73, 0.12)' : 'rgba(9, 105, 218, 0.12)',
                                  color: edge.condition === 'ON_QA_FAIL' ? '#f85149' : 'var(--accent-color)',
                                  border: '1px solid rgba(255,255,255,0.06)'
                                }}
                              >
                                {edge.condition === 'ON_QA_FAIL' ? '🔄 Loop' : '➔'} [{edge.condition}] ➔ {selectedPattern.graph_definition.nodes.find(n => n.id === edge.to)?.title || edge.to}
                              </span>
                            ))}
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              )}

              {/* View Mode 2: Canvas View (Sơ đồ Node Graph Canvas trực quan với React Flow) */}
              {viewMode === 'canvas' && selectedPattern && (
                <div style={{ flex: 1, height: '100%', position: 'relative', overflow: 'hidden' }}>
                  <WorkflowCanvas
                    nodes={selectedPattern.graph_definition.nodes.map(n => ({
                      id: n.id,
                      title: n.title,
                      assignee_id: n.assignee_id,
                      directive: n.instruction || '',
                      input_artifact: n.input_artifact || '',
                      output_artifact: n.output_artifact || '',
                      requires_approval: n.is_human || n.assignee_id === 'emp_human' ? 1 : 0
                    }))}
                    edges={selectedPattern.graph_definition.edges.map(e => ({
                      from: e.from,
                      to: e.to,
                      condition: e.condition || 'ON_SUCCESS',
                      max_loops: e.max_loops
                    }))}
                    employees={employees}
                    selectedNodeId={selectedNodeId}
                    onSelectNode={nodeId => setSelectedNodeId(nodeId)}
                    onUpdateNode={updatedNode => {
                      handleUpdateNode(updatedNode.id, {
                        title: updatedNode.title,
                        assignee_id: updatedNode.assignee_id,
                        instruction: updatedNode.directive,
                        input_artifact: updatedNode.input_artifact,
                        output_artifact: updatedNode.output_artifact,
                        is_human: Boolean(updatedNode.requires_approval) || updatedNode.assignee_id === 'emp_human'
                      });
                    }}
                    onAddNode={() => handleAddNode(selectedNodeId || undefined)}
                    onDeleteNode={nodeId => handleDeleteNode(nodeId)}
                    onAddEdge={edge => handleAddEdge(edge.from, edge.to, edge.condition)}
                    onDeleteEdge={(from, to, condition) => {
                      if (!selectedPattern) return;
                      const filtered = selectedPattern.graph_definition.edges.filter(
                        e => !(e.from === from && e.to === to && (condition ? e.condition === condition : true))
                      );
                      setSelectedPattern({
                        ...selectedPattern,
                        graph_definition: {
                          ...selectedPattern.graph_definition,
                          edges: filtered
                        }
                      });
                    }}
                  />
                </div>
              )}

              {/* View Mode 3: JSON Config Mode */}
              {viewMode === 'json' && (
                <div style={{ flex: 1, padding: '16px', display: 'flex', flexDirection: 'column', gap: '10px', overflow: 'hidden' }}>
                  <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
                    Chỉnh sửa trực tiếp cấu hình StateGraph (Nodes, Edges, Loop Controllers):
                  </div>
                  <textarea
                    value={JSON.stringify(selectedPattern.graph_definition, null, 2)}
                    onChange={e => {
                      try {
                        const parsed = JSON.parse(e.target.value);
                        setSelectedPattern({ ...selectedPattern, graph_definition: parsed });
                      } catch (err) {}
                    }}
                    style={{
                      flex: 1,
                      padding: '12px',
                      fontFamily: 'monospace',
                      fontSize: '0.82rem',
                      background: 'var(--input-bg)',
                      border: '1px solid var(--border-color)',
                      borderRadius: '6px',
                      color: 'var(--text-primary)',
                      lineHeight: 1.4
                    }}
                  />
                </div>
              )}
            </div>
          ) : null}
        </div>
      )}

      {/* Apply Pattern to Project Modal */}
      {applyModalOpen && selectedPattern && (
        <div style={{
          position: 'fixed',
          top: 0, left: 0, right: 0, bottom: 0,
          background: 'rgba(0,0,0,0.7)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          zIndex: 1000,
          padding: '20px'
        }}>
          <div style={{
            background: 'var(--card-bg, #161b22)',
            border: '1px solid var(--border-color)',
            borderRadius: '12px',
            width: '480px',
            padding: '22px',
            display: 'flex',
            flexDirection: 'column',
            gap: '14px'
          }}>
            <h3 style={{ margin: 0, fontSize: '1.15rem', color: 'var(--text-primary)' }}>🚀 Áp Dụng Quy Trình Vào Dự Án</h3>
            <p style={{ margin: 0, fontSize: '0.82rem', color: 'var(--text-secondary)' }}>
              Quy trình <strong>{selectedPattern.name}</strong> sẽ tạo ra một Giai đoạn (Phase) mới và tự động sinh các Thẻ Task tương ứng trên bảng Kanban.
            </p>

            <div>
              <label style={{ display: 'block', fontSize: '0.82rem', marginBottom: '6px', fontWeight: 600 }}>
                Chọn Dự án Mục Tiêu (Target Project):
              </label>
              <select
                value={targetProjectId || ''}
                onChange={e => setTargetProjectId(parseInt(e.target.value) || null)}
                style={{ width: '100%', padding: '8px 12px', background: 'var(--input-bg)', border: '1px solid var(--border-color)', borderRadius: '6px', color: 'var(--text-primary)', fontSize: '0.85rem' }}
              >
                {projects.map(p => (
                  <option key={p.id} value={p.id}>{p.name}</option>
                ))}
              </select>
            </div>

            {applyStatus && (
              <div style={{ fontSize: '0.82rem', padding: '8px 12px', borderRadius: '6px', background: 'rgba(255,255,255,0.05)', fontWeight: 600 }}>
                {applyStatus}
              </div>
            )}

            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '8px', marginTop: '6px' }}>
              <button
                onClick={() => setApplyModalOpen(false)}
                style={{ padding: '7px 14px', background: 'transparent', border: '1px solid var(--border-color)', color: 'var(--text-primary)', borderRadius: '6px', cursor: 'pointer', fontSize: '0.82rem' }}
              >
                Hủy
              </button>
              <button
                onClick={handleApplyPattern}
                style={{ padding: '7px 18px', background: '#388bfd', color: '#fff', border: 'none', borderRadius: '6px', fontWeight: 600, fontSize: '0.82rem', cursor: 'pointer' }}
              >
                Khởi Tạo Tasks Ngay
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Node Inspector Large Modal Popup */}
      {selectedPattern && selectedNode && showNodeModal && (
        <div
          style={{
            position: 'fixed',
            top: 0,
            left: 0,
            right: 0,
            bottom: 0,
            background: 'rgba(0,0,0,0.65)',
            zIndex: 1100,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            backdropFilter: 'blur(5px)',
            padding: '20px',
          }}
          onClick={(e) => {
            if (e.target === e.currentTarget) setShowNodeModal(false);
          }}
        >
          <div
            style={{
              background: 'var(--bg-color)',
              width: '850px',
              maxWidth: '95vw',
              maxHeight: '90vh',
              borderRadius: '14px',
              boxShadow: '0 20px 60px rgba(0,0,0,0.35)',
              overflow: 'hidden',
              display: 'flex',
              flexDirection: 'column',
              border: '1px solid var(--border-color)',
            }}
          >
            {/* Modal Header */}
            <div
              style={{
                padding: '16px 24px',
                borderBottom: '1px solid var(--border-color)',
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                background: 'var(--header-bg)',
                flexShrink: 0,
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <span style={{ fontSize: '1.25rem' }}>🛠️</span>
                <div>
                  <h3 style={{ margin: 0, fontSize: '1.05rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                    Thuộc Tính Bước: {selectedNode.title}
                  </h3>
                  <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
                    ID: <code>{selectedNode.id}</code>
                  </span>
                </div>
              </div>
              <button
                onClick={() => setShowNodeModal(false)}
                style={{
                  background: 'transparent',
                  border: 'none',
                  color: 'var(--text-secondary)',
                  cursor: 'pointer',
                  fontSize: '1.4rem',
                  lineHeight: 1,
                  padding: '4px 8px',
                }}
              >
                ✕
              </button>
            </div>

            {/* Modal Body */}
            <div style={{ padding: '24px', overflowY: 'auto', flex: 1, display: 'flex', flexDirection: 'column', gap: '20px' }}>
              
              {/* Row 1: Title, Assignee & Recommended Template Role */}
              <div style={{ display: 'grid', gridTemplateColumns: '1.2fr 1fr 1fr', gap: '16px' }}>
                <div>
                  <label style={{ display: 'block', fontSize: '0.82rem', fontWeight: 600, color: 'var(--text-primary)', marginBottom: '6px' }}>
                    Tiêu Đề Bước:
                  </label>
                  <input
                    type="text"
                    value={selectedNode.title}
                    onChange={(e) => handleUpdateNode(selectedNode.id, { title: e.target.value })}
                    style={{
                      width: '100%',
                      padding: '9px 12px',
                      borderRadius: '7px',
                      border: '1px solid var(--border-color)',
                      background: 'var(--panel-bg)',
                      color: 'var(--text-primary)',
                      fontSize: '0.9rem',
                      boxSizing: 'border-box',
                    }}
                  />
                </div>

                <div>
                  <label style={{ display: 'block', fontSize: '0.82rem', fontWeight: 600, color: 'var(--text-primary)', marginBottom: '6px' }}>
                    Tác Nhân Phụ Trách (Assignee):
                  </label>
                  <select
                    value={selectedNode.assignee_id}
                    onChange={(e) => handleUpdateNode(selectedNode.id, { assignee_id: e.target.value })}
                    style={{
                      width: '100%',
                      padding: '9px 12px',
                      borderRadius: '7px',
                      border: '1px solid var(--border-color)',
                      background: 'var(--panel-bg)',
                      color: 'var(--text-primary)',
                      fontSize: '0.88rem',
                      boxSizing: 'border-box',
                      cursor: 'pointer',
                    }}
                  >
                    {employees.map((emp) => (
                      <option key={emp.id} value={emp.id}>
                        {emp.avatar} {emp.name} ({emp.role_title})
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label style={{ display: 'block', fontSize: '0.82rem', fontWeight: 600, color: '#6366f1', marginBottom: '6px' }}>
                    🎯 Vai Trò Mẫu Đề Xuất (Recommended Role):
                  </label>
                  <select
                    value={selectedNode.recommended_role || ''}
                    onChange={(e) => {
                      const roleId = e.target.value;
                      const matchedEmp = employees.find(emp => 
                        emp.role_title?.toLowerCase().includes(roleId.replace(/_/g, ' ')) ||
                        emp.name?.toLowerCase().includes(roleId.replace(/_/g, ' '))
                      );
                      handleUpdateNode(selectedNode.id, {
                        recommended_role: roleId,
                        ...(matchedEmp && selectedNode.assignee_id.startsWith('emp_') ? { assignee_id: matchedEmp.id } : {})
                      });
                    }}
                    style={{
                      width: '100%',
                      padding: '9px 12px',
                      borderRadius: '7px',
                      border: '1px solid rgba(99, 102, 241, 0.35)',
                      background: 'rgba(99, 102, 241, 0.04)',
                      color: 'var(--text-primary)',
                      fontSize: '0.86rem',
                      boxSizing: 'border-box',
                      cursor: 'pointer',
                    }}
                  >
                    <option value="">— Tự do (Không cố định) —</option>
                    {RECOMMENDED_TEMPLATE_ROLES.map((r) => (
                      <option key={r.id} value={r.id}>
                        {r.badge} — {r.title}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              {/* Execution Mode & Parallel Options */}
              <div style={{ background: 'rgba(9, 105, 218, 0.04)', padding: '14px', borderRadius: '8px', border: '1px solid rgba(9, 105, 218, 0.2)', display: 'flex', flexDirection: 'column', gap: '12px' }}>
                <label style={{ fontSize: '0.85rem', fontWeight: 700, color: 'var(--accent-color, #0969da)', display: 'flex', alignItems: 'center', gap: '6px' }}>
                  ⚡ Chế Độ Thực Thi (Parallel Execution Attribute):
                </label>
                <div style={{ display: 'flex', gap: '20px' }}>
                  <label style={{ display: 'flex', alignItems: 'center', gap: '6px', cursor: 'pointer', fontSize: '0.85rem', color: 'var(--text-primary)' }}>
                    <input
                      type="radio"
                      name={`execution_mode_${selectedNode.id}`}
                      checked={selectedNode.execution_mode !== 'PARALLEL'}
                      onChange={() => handleUpdateNode(selectedNode.id, { execution_mode: 'SEQUENTIAL' })}
                    />
                    ▶️ Tuần Tự (Sequential)
                  </label>
                  <label style={{ display: 'flex', alignItems: 'center', gap: '6px', cursor: 'pointer', fontSize: '0.85rem', color: 'var(--text-primary)', fontWeight: 600 }}>
                    <input
                      type="radio"
                      name={`execution_mode_${selectedNode.id}`}
                      checked={selectedNode.execution_mode === 'PARALLEL'}
                      onChange={() => handleUpdateNode(selectedNode.id, { execution_mode: 'PARALLEL', assignee_mode: 'MULTI_AGENT', join_strategy: 'BARRIER_JOIN' })}
                    />
                    ⚡ Song Song (Multi-Agent Parallel: Nghiên cứu, Content, Design, Software, Analytics...)
                  </label>
                </div>

                {selectedNode.execution_mode === 'PARALLEL' && (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', paddingTop: '10px', borderTop: '1px dashed rgba(9, 105, 218, 0.3)' }}>
                    <label style={{ fontSize: '0.82rem', fontWeight: 600, color: 'var(--text-primary)' }}>
                      Chọn Các Tác Nhân Cùng Thực Thi Song Song:
                    </label>
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '8px' }}>
                      {employees.map((emp) => {
                        const currentAssignees = selectedNode.parallel_assignees || [selectedNode.assignee_id];
                        const isChecked = currentAssignees.includes(emp.id);
                        return (
                          <label key={emp.id} style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.8rem', cursor: 'pointer' }}>
                            <input
                              type="checkbox"
                              checked={isChecked}
                              onChange={(e) => {
                                const updated = e.target.checked
                                  ? [...currentAssignees, emp.id]
                                  : currentAssignees.filter((id) => id !== emp.id);
                                handleUpdateNode(selectedNode.id, { parallel_assignees: updated });
                              }}
                            />
                            <span>{emp.avatar} {emp.name}</span>
                          </label>
                        );
                      })}
                    </div>

                    <div style={{ marginTop: '6px' }}>
                      <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, color: 'var(--text-primary)', marginBottom: '4px' }}>
                        Chiến Lược Hội Tụ Kết Quả (Join Strategy):
                      </label>
                      <select
                        value={selectedNode.join_strategy || 'BARRIER_JOIN'}
                        onChange={(e) => handleUpdateNode(selectedNode.id, { join_strategy: e.target.value as any })}
                        style={{ width: '100%', padding: '6px 10px', borderRadius: '6px', border: '1px solid var(--border-color)', background: 'var(--panel-bg)', color: 'var(--text-primary)', fontSize: '0.82rem' }}
                      >
                        <option value="BARRIER_JOIN">🔒 Barrier Join (Chờ 100% Agent làm xong mới gộp file)</option>
                        <option value="FIRST_COMPLETE">⚡ First Complete (Mở khóa ngay khi Agent đầu tiên xong)</option>
                      </select>
                    </div>
                  </div>
                )}
              </div>

              {/* Row 2: Instruction / Directive */}
              <div>
                <label style={{ display: 'block', fontSize: '0.82rem', fontWeight: 600, color: 'var(--text-primary)', marginBottom: '6px' }}>
                  Chỉ Thị Thực Thi (Directive / Prompt):
                </label>
                <textarea
                  rows={5}
                  value={selectedNode.instruction}
                  onChange={(e) => handleUpdateNode(selectedNode.id, { instruction: e.target.value })}
                  placeholder="Mô tả cụ thể nhiệm vụ, tiêu chuẩn đầu ra, hướng dẫn quy trình cho bước này..."
                  style={{
                    width: '100%',
                    padding: '10px 12px',
                    borderRadius: '7px',
                    border: '1px solid var(--border-color)',
                    background: 'var(--panel-bg)',
                    color: 'var(--text-primary)',
                    fontSize: '0.88rem',
                    resize: 'vertical',
                    boxSizing: 'border-box',
                    lineHeight: 1.6,
                  }}
                />
              </div>

              {/* Row 3: Artifacts Contract (State-in-Files Architecture) */}
              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px', padding: '16px', borderRadius: '8px', background: 'var(--panel-bg)', border: '1px solid var(--border-color)' }}>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                  <div style={{ fontSize: '0.86rem', fontWeight: 700, color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '6px' }}>
                    📁 Hợp Đồng Bàn Giao Artifact (State-in-Files Contracts)
                  </div>
                  <span style={{ fontSize: '0.72rem', padding: '2px 8px', borderRadius: '12px', background: 'rgba(2, 132, 199, 0.1)', color: '#0284c7', fontWeight: 600 }}>
                    CHUẨN BÀN GIAO FILE
                  </span>
                </div>
                <p style={{ margin: '0', fontSize: '0.78rem', color: 'var(--text-secondary)' }}>
                  Trạng thái và bàn giao ngữ cảnh giữa các bước được đọc & ghi trực tiếp qua file artifacts, loại bỏ hoàn toàn suy thoái ngữ cảnh bộ nhớ (dirty context).
                </p>

                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
                  <div>
                    <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, color: '#0284c7', marginBottom: '4px' }}>
                      📥 Input Artifact (File nguồn sự thật đầu vào):
                    </label>
                    <input
                      type="text"
                      value={selectedNode.input_artifact || ''}
                      onChange={(e) => handleUpdateNode(selectedNode.id, { input_artifact: e.target.value })}
                      placeholder="vd: specs.md hoặc content/seo/ideas.md"
                      style={{
                        width: '100%',
                        padding: '8px 12px',
                        borderRadius: '6px',
                        border: '1px solid rgba(2, 132, 199, 0.3)',
                        background: 'var(--bg-color)',
                        color: 'var(--text-primary)',
                        fontSize: '0.85rem',
                        boxSizing: 'border-box',
                      }}
                    />
                  </div>

                  <div>
                    <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, color: '#059669', marginBottom: '4px' }}>
                      📤 Output Artifact (File kết quả bàn giao đầu ra):
                    </label>
                    <input
                      type="text"
                      value={selectedNode.output_artifact || ''}
                      onChange={(e) => handleUpdateNode(selectedNode.id, { output_artifact: e.target.value })}
                      placeholder="vd: code_diff.md hoặc draft_report.md"
                      style={{
                        width: '100%',
                        padding: '8px 12px',
                        borderRadius: '6px',
                        border: '1px solid rgba(16, 185, 129, 0.3)',
                        background: 'var(--bg-color)',
                        color: 'var(--text-primary)',
                        fontSize: '0.85rem',
                        boxSizing: 'border-box',
                      }}
                    />
                  </div>
                </div>
              </div>

              {/* Row 4: Outgoing Edges (Transitions) */}
              <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', padding: '16px', borderRadius: '8px', background: 'var(--panel-bg)', border: '1px solid var(--border-color)' }}>
                <div style={{ fontSize: '0.85rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                  🔗 Chuyển Tiếp Tới Các Bước Tiếp Theo (Outgoing Edges):
                </div>

                {selectedPattern.graph_definition.edges.filter((e) => e.from === selectedNode.id).map((edge, idx) => (
                  <div
                    key={idx}
                    style={{
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                      padding: '8px 14px',
                      borderRadius: '6px',
                      background: 'var(--bg-color)',
                      border: '1px solid var(--border-color)',
                      fontSize: '0.84rem',
                    }}
                  >
                    <div>
                      <span style={{ fontWeight: 700, color: edge.condition === 'ON_QA_FAIL' ? '#f85149' : 'var(--accent-color)' }}>
                        [{edge.condition}]
                      </span>
                      <span style={{ margin: '0 8px', color: 'var(--text-secondary)' }}>➔</span>
                      <span style={{ fontWeight: 600, color: 'var(--text-primary)' }}>
                        {selectedPattern.graph_definition.nodes.find((n) => n.id === edge.to)?.title || edge.to}
                      </span>
                    </div>
                    <button
                      onClick={() => handleDeleteEdge(edge.from, edge.to, edge.condition)}
                      style={{ background: 'transparent', border: 'none', color: '#f85149', cursor: 'pointer', fontSize: '0.9rem', padding: '2px 6px' }}
                      title="Xóa kết nối này"
                    >
                      ✕
                    </button>
                  </div>
                ))}

                {/* Form nối edge mới */}
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr auto', gap: '8px', marginTop: '6px' }}>
                  <select
                    id="newEdgeConditionModal"
                    defaultValue="ON_SUCCESS"
                    style={{ padding: '8px 10px', fontSize: '0.82rem', background: 'var(--bg-color)', border: '1px solid var(--border-color)', borderRadius: '6px', color: 'var(--text-primary)' }}
                  >
                    <option value="ON_SUCCESS">ON_SUCCESS (Hoàn thành)</option>
                    <option value="ON_QA_FAIL">ON_QA_FAIL (Lặp / Sửa lại)</option>
                    <option value="ON_USER_APPROVAL">ON_USER_APPROVAL (Duyệt)</option>
                    <option value="ALWAYS">ALWAYS (Luôn chuyển)</option>
                  </select>

                  <select
                    id="newEdgeTargetModal"
                    defaultValue={selectedPattern.graph_definition.nodes.find((n) => n.id !== selectedNode.id)?.id || ''}
                    style={{ padding: '8px 10px', fontSize: '0.82rem', background: 'var(--bg-color)', border: '1px solid var(--border-color)', borderRadius: '6px', color: 'var(--text-primary)' }}
                  >
                    {selectedPattern.graph_definition.nodes.filter((n) => n.id !== selectedNode.id).map((n) => (
                      <option key={n.id} value={n.id}>{n.title}</option>
                    ))}
                  </select>

                  <button
                    type="button"
                    onClick={() => {
                      const condEl = document.getElementById('newEdgeConditionModal') as HTMLSelectElement;
                      const targetEl = document.getElementById('newEdgeTargetModal') as HTMLSelectElement;
                      if (condEl && targetEl && targetEl.value) {
                        handleAddEdge(selectedNode.id, targetEl.value, condEl.value);
                      }
                    }}
                    style={{ padding: '8px 16px', fontSize: '0.82rem', background: 'var(--accent-color)', color: '#fff', border: 'none', borderRadius: '6px', cursor: 'pointer', fontWeight: 600 }}
                  >
                    + Nối Bước
                  </button>
                </div>
              </div>

            </div>

            {/* Modal Footer */}
            <div style={{ padding: '14px 24px', borderTop: '1px solid var(--border-color)', display: 'flex', justifyContent: 'flex-end', background: 'var(--header-bg)' }}>
              <button
                type="button"
                onClick={() => setShowNodeModal(false)}
                style={{ padding: '8px 24px', borderRadius: '7px', border: 'none', background: 'var(--accent-color)', color: '#fff', fontWeight: 600, fontSize: '0.88rem', cursor: 'pointer' }}
              >
                Hoàn Tất
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Import Pattern JSON Modal */}
      {importModalOpen && (
        <div style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.65)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 9999, backdropFilter: 'blur(3px)' }}>
          <div style={{ background: 'var(--card-bg)', border: '1px solid var(--border-color)', borderRadius: '12px', width: '600px', maxWidth: '92vw', boxShadow: '0 20px 40px rgba(0,0,0,0.4)', overflow: 'hidden', display: 'flex', flexDirection: 'column' }}>
            <div style={{ padding: '16px 20px', borderBottom: '1px solid var(--border-color)', display: 'flex', justifyContent: 'space-between', alignItems: 'center', background: 'var(--header-bg)' }}>
              <h3 style={{ margin: 0, fontSize: '1.05rem', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '8px' }}>
                📥 Nhập Mô hình Quy trình (Import JSON)
              </h3>
              <button onClick={() => setImportModalOpen(false)} style={{ background: 'transparent', border: 'none', color: 'var(--text-secondary)', cursor: 'pointer', fontSize: '1.1rem' }}>✕</button>
            </div>

            <div style={{ padding: '20px', display: 'flex', flexDirection: 'column', gap: '14px' }}>
              <p style={{ margin: 0, fontSize: '0.84rem', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
                Tải lên file <code>.json</code> hoặc dán trực tiếp mã JSON của Collaboration Pattern. Hệ thống sẽ tự động kiểm tra tính hợp lệ của đồ thị DAG và phát hiện chu trình (cycle detection).
              </p>

              <div>
                <input
                  type="file"
                  accept=".json,application/json"
                  onChange={e => {
                    const file = e.target.files?.[0];
                    if (file) {
                      const reader = new FileReader();
                      reader.onload = ev => {
                        const content = ev.target?.result as string;
                        setImportJsonText(content);
                      };
                      reader.readAsText(file);
                    }
                  }}
                  style={{ fontSize: '0.82rem', marginBottom: '8px', color: 'var(--text-primary)' }}
                />
              </div>

              <textarea
                value={importJsonText}
                onChange={e => setImportJsonText(e.target.value)}
                placeholder='{\n  "id": "custom_flow",\n  "name": "My Custom Flow",\n  "graph_definition": { ... }\n}'
                rows={10}
                style={{
                  width: '100%',
                  boxSizing: 'border-box',
                  fontFamily: 'monospace',
                  fontSize: '0.8rem',
                  padding: '10px',
                  background: 'var(--input-bg)',
                  border: '1px solid var(--border-color)',
                  borderRadius: '6px',
                  color: 'var(--text-primary)',
                  resize: 'vertical'
                }}
              />

              {importError && (
                <div style={{ padding: '10px 12px', background: 'rgba(248, 81, 73, 0.15)', border: '1px solid rgba(248, 81, 73, 0.4)', borderRadius: '6px', color: '#f85149', fontSize: '0.82rem' }}>
                  {importError}
                </div>
              )}
            </div>

            <div style={{ padding: '12px 20px', borderTop: '1px solid var(--border-color)', display: 'flex', justifyContent: 'flex-end', gap: '10px', background: 'var(--header-bg)' }}>
              <button
                type="button"
                onClick={() => setImportModalOpen(false)}
                style={{ padding: '7px 16px', background: 'transparent', border: '1px solid var(--border-color)', borderRadius: '6px', color: 'var(--text-secondary)', cursor: 'pointer', fontSize: '0.84rem' }}
              >
                Hủy bỏ
              </button>
              <button
                type="button"
                onClick={handleImportPattern}
                disabled={importing}
                style={{ padding: '7px 20px', background: '#2ea043', border: 'none', borderRadius: '6px', color: '#fff', fontWeight: 600, cursor: importing ? 'not-allowed' : 'pointer', fontSize: '0.84rem' }}
              >
                {importing ? 'Đang xác thực & Nhập...' : 'Xác thực & Nhập Pattern'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
