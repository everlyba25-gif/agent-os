'use client';

import React, { useState, useEffect, useMemo } from 'react';
import {
  X,
  FileText,
  GitBranch,
  ShieldCheck,
  Save,
  Trash2,
  AlertTriangle,
  Clock,
  RefreshCw,
  Sliders,
  CheckCircle2,
  Sparkles,
  Plus,
  User,
  Wrench,
} from 'lucide-react';
import { WorkflowTask } from '@/lib/workflow-utils';
import { getApiUrl } from '@/utils/api';

export interface AgentOsTool {
  id: string;
  name: string;
  description: string;
  category: string;
}

export const AGENT_OS_TOOLS: AgentOsTool[] = [
  { id: 'read_file', name: 'read_file', description: 'Đọc nội dung tệp tin từ hệ thống', category: 'I/O' },
  { id: 'write_file', name: 'write_file', description: 'Ghi/lưu nội dung vào tệp tin', category: 'I/O' },
  { id: 'tts_synthesize', name: 'tts_synthesize', description: 'Tổng hợp giọng đọc AI đa ngôn ngữ (TTS)', category: 'Media' },
  { id: 'create_slideshow', name: 'create_slideshow', description: 'Ghép video slideshow từ ảnh và âm thanh', category: 'Media' },
  { id: 'image_generate', name: 'image_generate', description: 'Tạo hình ảnh minh họa AI theo mô tả', category: 'Media' },
  { id: 'web_search', name: 'web_search', description: 'Tìm kiếm thông tin trên Internet', category: 'Web' },
  { id: 'web_extract', name: 'web_extract', description: 'Bóc tách văn bản/dữ liệu từ đường dẫn Web', category: 'Web' },
  { id: 'terminal', name: 'terminal', description: 'Thực thi câu lệnh Bash/Shell an toàn', category: 'System' },
  { id: 'run_skill', name: 'run_skill', description: 'Gọi kỹ năng CLI mở rộng của Agent-OS', category: 'System' },
  { id: 'memory', name: 'memory', description: 'Truy vấn & lưu trữ tri thức bộ nhớ dài hạn', category: 'System' },
  { id: 'sandbox_execute', name: 'sandbox_execute', description: 'Thực thi code Python an toàn trong Sandbox', category: 'System' },
  { id: 'create_kanban_task', name: 'create_kanban_task', description: 'Tạo thẻ nhiệm vụ lên bảng Kanban', category: 'Workflow' },
  { id: 'run_workflow', name: 'run_workflow', description: 'Kích hoạt workflow DAG con lồng nhau', category: 'Workflow' },
  { id: 'git_create_branch_and_commit', name: 'git_create_branch_and_commit', description: 'Tạo nhánh và commit mã nguồn Git', category: 'System' },
];

export interface AgentProfileOption {
  id: string;
  name: string;
  roleTitle: string;
  avatar: string;
}

export const DEFAULT_AGENT_PROFILES: AgentProfileOption[] = [
  { id: 'emp_tech_lead', name: 'Tech Lead / System Architect', roleTitle: 'Kiến trúc sư Trưởng Hệ thống', avatar: '💻' },
  { id: 'emp_lead_pm', name: 'Product Lead', roleTitle: 'Lead Product Manager & Chief of Staff', avatar: '📋' },
  { id: 'emp_developer', name: 'Senior Fullstack Developer', roleTitle: 'Lập trình viên Fullstack', avatar: '⚡' },
  { id: 'emp_qa', name: 'QA & Security Reviewer', roleTitle: 'Kiểm thử & Đảm bảo Chất lượng', avatar: '🛡️' },
  { id: 'emp_researcher', name: 'Senior Researcher', roleTitle: 'Nghiên cứu & Khảo sát Thị trường', avatar: '🔍' },
  { id: 'emp_content_writer', name: 'Creative Copywriter & Author', roleTitle: 'Sáng tạo Nội dung & Biên kịch', avatar: '✍️' },
  { id: 'emp_seo_analyst', name: 'SEO & Growth Analyst', roleTitle: 'Chuyên gia Tối ưu Tìm kiếm & AEO', avatar: '📈' },
  { id: 'emp_sales_specialist', name: 'Sales Strategist', roleTitle: 'Chiến lược Bán hàng B2B', avatar: '💼' },
  { id: 'emp_accountant', name: 'Accountant AI', roleTitle: 'Kế toán Quản trị & Đối soát', avatar: '📊' },
  { id: 'emp_executive_assistant', name: 'Executive Assistant', roleTitle: 'Trợ lý Điều hành', avatar: '👔' },
  { id: 'emp_sparring_partner', name: "Sparring Partner (Devil's Advocate)", roleTitle: 'Phản biện Ý tưởng', avatar: '🥊' },
  { id: 'emp_funnel_auditor', name: 'Product & Funnel Auditor', roleTitle: 'Kiểm toán Phễu & UX', avatar: '🎯' },
  { id: 'emp_book_writer', name: 'Book-Writer', roleTitle: 'AI Book Production Agent', avatar: '📚' },
  { id: 'emp_human', name: 'Founder / User (You)', roleTitle: 'Con người phê duyệt (Human-in-the-Loop)', avatar: '👤' },
];

export interface ExtractedVariable {
  name: string;
  defaultValue: string;
  isRequired: boolean;
  type: 'text' | 'file' | 'dropdown' | 'number';
}

export function extractVariablesFromPrompt(prompt: string): ExtractedVariable[] {
  if (!prompt) return [];
  const regex = /\{\{([^}]+)\}\}/g;
  const variables: ExtractedVariable[] = [];
  const seen = new Set<string>();

  let m: RegExpExecArray | null;
  while ((m = regex.exec(prompt)) !== null) {
    const raw = m[1].trim();
    const [rawNamePart, def = ''] = raw.split('|').map((s) => s.trim());
    let namePart = rawNamePart;
    let isRequired = false;
    if (namePart.endsWith('*')) {
      isRequired = true;
      namePart = namePart.slice(0, -1).trim();
    }
    if (namePart && !seen.has(namePart)) {
      seen.add(namePart);
      let type: ExtractedVariable['type'] = 'text';
      if (/file|path|folder|dir|source|document/i.test(namePart)) {
        type = 'file';
      } else if (/count|limit|delay|timeout|number|retries/i.test(namePart)) {
        type = 'number';
      } else if (/format|style|model|voice|type|language|lang/i.test(namePart)) {
        type = 'dropdown';
      }

      variables.push({
        name: namePart,
        defaultValue: def,
        isRequired,
        type,
      });
    }
  }

  return variables;
}

export function buildTaskUpdatePayload(original: any, updates: any): any {
  const nextWorkspaceOutputs =
    updates.workspace_outputs !== undefined ? updates.workspace_outputs : original?.workspace_outputs;
  return {
    ...original,
    ...updates,
    agentId: updates.agentId,
    assignee_id: updates.agentId ?? original?.assignee_id,
    toolName: updates.toolName,
    tool_name: updates.toolName ?? original?.tool_name,
    ...(nextWorkspaceOutputs !== undefined ? { workspace_outputs: nextWorkspaceOutputs } : {}),
    retryPolicy: {
      maxRetries: updates.maxRetries ?? original?.retryPolicy?.maxRetries ?? 0,
      backoffFactor: updates.backoffFactor ?? original?.retryPolicy?.backoffFactor ?? 1.5,
    },
    timeoutSeconds: updates.timeoutSeconds ?? original?.timeoutSeconds ?? 180,
  };
}

export interface UniversalNodeInspectorProps {
  task: WorkflowTask | null;
  isOpen: boolean;
  onClose: () => void;
  onUpdateTask: (updatedTask: WorkflowTask) => void;
  onDeleteTask?: (taskId: string) => void;
}

export default function UniversalNodeInspector({
  task,
  isOpen,
  onClose,
  onUpdateTask,
  onDeleteTask,
}: UniversalNodeInspectorProps) {
  const [activeTab, setActiveTab] = useState<'task' | 'flow' | 'resilience'>('task');

  // Form states
  const [label, setLabel] = useState('');
  const [type, setType] = useState('agent');
  const [prompt, setPrompt] = useState('');
  const [toolName, setToolName] = useState('');
  const [agentId, setAgentId] = useState('');
  const [condition, setCondition] = useState('');
  const [branchPorts, setBranchPorts] = useState<string[]>([]);
  const [newPortInput, setNewPortInput] = useState('');
  const [batchConcurrency, setBatchConcurrency] = useState(3);
  const [timeoutSeconds, setTimeoutSeconds] = useState(180);
  const [maxRetries, setMaxRetries] = useState(0);
  const [backoffFactor, setBackoffFactor] = useState(1.5);
  const [onErrorAction, setOnErrorAction] = useState('fail_workflow');
  // Concurrency & Rate Limiting config (for for_each / batch nodes)
  const [concurrencyLimit, setConcurrencyLimit] = useState<number | undefined>(undefined);
  const [rateLimitRpm, setRateLimitRpm] = useState<number | undefined>(undefined);
  const [rateLimitTpm, setRateLimitTpm] = useState<number | undefined>(undefined);
  const [minConcurrency, setMinConcurrency] = useState<number | undefined>(undefined);
  const [itemsSource, setItemsSource] = useState('');
  const [itemsMode, setItemsMode] = useState('auto');
  const [batchSize, setBatchSize] = useState<number | undefined>(undefined);
  const [itemMaxRetries, setItemMaxRetries] = useState<number | undefined>(undefined);
  const [failFast, setFailFast] = useState(false);
  const [workspaceOutputsText, setWorkspaceOutputsText] = useState('');

  const [agentsList, setAgentsList] = useState<AgentProfileOption[]>(DEFAULT_AGENT_PROFILES);
  const [customToolInput, setCustomToolInput] = useState('');

  // Fetch dynamic employees from backend if available
  useEffect(() => {
    let isMounted = true;
    async function loadAgents() {
      try {
        const res = await fetch(getApiUrl('/api/employees'));
        if (res.ok) {
          const data = await res.json();
          const emps = data.employees || [];
          if (Array.isArray(emps) && emps.length > 0) {
            const mapped: AgentProfileOption[] = emps.map((e: any) => ({
              id: e.id,
              name: e.name || e.id,
              roleTitle: e.role_title || '',
              avatar: e.avatar || (e.is_human ? '👤' : '🤖'),
            }));
            if (isMounted) {
              setAgentsList(mapped);
            }
          }
        }
      } catch {
        // Fallback to DEFAULT_AGENT_PROFILES
      }
    }
    loadAgents();
    return () => {
      isMounted = false;
    };
  }, []);

  // Load task values when task changes
  useEffect(() => {
    if (task) {
      setLabel(task.label || '');
      setType(task.type || 'agent');
      setPrompt(task.prompt || '');
      setToolName((task as any).toolName || (task as any).tool_name || '');
      setAgentId((task as any).agentId || (task as any).agent_id || (task as any).assignee_id || '');
      setCondition((task as any).condition || '');
      setBranchPorts((task as any).branchPorts || ['YES', 'NO']);
      setBatchConcurrency((task as any).batchConcurrency || 3);
      setTimeoutSeconds((task as any).timeoutSeconds || 180);
      setMaxRetries((task as any).retryPolicy?.maxRetries || 0);
      setBackoffFactor((task as any).retryPolicy?.backoffFactor || 1.5);
      setOnErrorAction((task as any).onErrorAction || 'fail_workflow');
      // Concurrency & Rate Limiting config
      setConcurrencyLimit((task as any).concurrency_limit);
      setRateLimitRpm((task as any).rate_limit_rpm);
      setRateLimitTpm((task as any).rate_limit_tpm);
      setMinConcurrency((task as any).min_concurrency);
      const rawSrc = (task as any).items_source;
      setItemsSource(
        Array.isArray(rawSrc) ? JSON.stringify(rawSrc) : typeof rawSrc === 'string' ? rawSrc : ''
      );
      setItemsMode((task as any).items_mode || 'auto');
      setBatchSize((task as any).batch_size);
      setItemMaxRetries((task as any).item_max_retries);
      setFailFast(Boolean((task as any).fail_fast));
      const rawWsOut = (task as any).workspace_outputs ?? (task as any).workspaceOutputs;
      setWorkspaceOutputsText(
        Array.isArray(rawWsOut) ? rawWsOut.join('\n') : typeof rawWsOut === 'string' ? rawWsOut : ''
      );
    }
  }, [task]);

  const selectedTools = useMemo(() => {
    return toolName
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean);
  }, [toolName]);

  const toggleTool = (id: string) => {
    const current = toolName
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean);
    let next: string[];
    if (current.includes(id)) {
      next = current.filter((t) => t !== id);
    } else {
      next = [...current, id];
    }
    setToolName(next.join(', '));
  };

  const handleAddCustomTool = () => {
    const trimmed = customToolInput.trim();
    if (trimmed && !selectedTools.includes(trimmed)) {
      setToolName(selectedTools.concat(trimmed).join(', '));
      setCustomToolInput('');
    }
  };

  const selectedAgentValue = useMemo(() => {
    if (!agentId) return '';
    const match = agentsList.find(
      (a) => a.id === agentId || a.id.replace('emp_', '') === agentId.replace('emp_', '')
    );
    return match ? match.id : agentId;
  }, [agentId, agentsList]);

  const extractedVars = useMemo(() => extractVariablesFromPrompt(prompt), [prompt]);

  if (!isOpen || !task) return null;

  const handleSave = () => {
    const parsedWorkspaceOutputs = workspaceOutputsText
      .split(/[\n,]+/)
      .map((s) => s.trim())
      .filter(Boolean);
    const updated: WorkflowTask = buildTaskUpdatePayload(task, {
      label,
      type,
      prompt,
      toolName,
      agentId,
      condition,
      branchPorts,
      batchConcurrency,
      timeoutSeconds,
      maxRetries,
      backoffFactor,
      onErrorAction,
      // Concurrency & Rate Limiting config
      concurrency_limit: concurrencyLimit,
      rate_limit_rpm: rateLimitRpm,
      rate_limit_tpm: rateLimitTpm,
      min_concurrency: minConcurrency,
      items_source: itemsSource.trim() || undefined,
      items_mode: itemsMode === 'auto' ? undefined : itemsMode,
      batch_size: batchSize,
      item_max_retries: itemMaxRetries,
      fail_fast: failFast,
      workspace_outputs: parsedWorkspaceOutputs.length > 0 ? parsedWorkspaceOutputs : undefined,
    });
    onUpdateTask(updated);
    onClose();
  };

  const handleAddPort = () => {
    if (newPortInput.trim() && !branchPorts.includes(newPortInput.trim().toUpperCase())) {
      setBranchPorts([...branchPorts, newPortInput.trim().toUpperCase()]);
      setNewPortInput('');
    }
  };

  const handleRemovePort = (port: string) => {
    setBranchPorts(branchPorts.filter((p) => p !== port));
  };

  return (
    <div
      onClick={onClose}
      style={{
        position: 'fixed',
        inset: 0,
        backgroundColor: 'rgba(15, 23, 42, 0.45)',
        backdropFilter: 'blur(4px)',
        zIndex: 1100,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        padding: '20px',
      }}
    >
      <div
        onClick={(e) => e.stopPropagation()}
        style={{
          width: 'min(940px, 94vw)',
          maxHeight: '88vh',
          backgroundColor: '#ffffff',
          border: '1px solid #e2e8f0',
          borderRadius: '14px',
          boxShadow: '0 24px 60px rgba(15, 23, 42, 0.22)',
          display: 'flex',
          flexDirection: 'column',
          overflow: 'hidden',
          transition: 'all 0.2s ease-in-out',
        }}
      >
      {/* Header */}
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          padding: '8px 14px',
          borderBottom: '1px solid #f1f5f9',
          background: '#f8fafc',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 7 }}>
          <Sliders size={16} color="#6366f1" />
          <span style={{ fontWeight: 600, fontSize: '0.88rem', color: '#1e293b' }}>
            Thuộc tính
          </span>
        </div>
        <button
          onClick={onClose}
          style={{
            background: 'none',
            border: 'none',
            cursor: 'pointer',
            padding: 3,
            borderRadius: 4,
            color: '#64748b',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          <X size={16} />
        </button>
      </div>

      {/* 3 Tabs Header */}
      <div
        style={{
          display: 'flex',
          borderBottom: '1px solid #e2e8f0',
          background: '#f8fafc',
        }}
      >
        <button
          onClick={() => setActiveTab('task')}
          style={{
            flex: 1,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            gap: 6,
            padding: '10px 8px',
            fontSize: '0.82rem',
            fontWeight: activeTab === 'task' ? 600 : 500,
            color: activeTab === 'task' ? '#4f46e5' : '#64748b',
            borderBottom: activeTab === 'task' ? '2px solid #4f46e5' : '2px solid transparent',
            background: 'none',
            borderTop: 'none',
            borderLeft: 'none',
            borderRight: 'none',
            cursor: 'pointer',
          }}
        >
          <FileText size={15} />
          Nghiệp vụ
        </button>
        <button
          onClick={() => setActiveTab('flow')}
          style={{
            flex: 1,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            gap: 6,
            padding: '10px 8px',
            fontSize: '0.82rem',
            fontWeight: activeTab === 'flow' ? 600 : 500,
            color: activeTab === 'flow' ? '#4f46e5' : '#64748b',
            borderBottom: activeTab === 'flow' ? '2px solid #4f46e5' : '2px solid transparent',
            background: 'none',
            borderTop: 'none',
            borderLeft: 'none',
            borderRight: 'none',
            cursor: 'pointer',
          }}
        >
          <GitBranch size={15} />
          Điều kiện
        </button>
        <button
          onClick={() => setActiveTab('resilience')}
          style={{
            flex: 1,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            gap: 6,
            padding: '10px 8px',
            fontSize: '0.82rem',
            fontWeight: activeTab === 'resilience' ? 600 : 500,
            color: activeTab === 'resilience' ? '#4f46e5' : '#64748b',
            borderBottom: activeTab === 'resilience' ? '2px solid #4f46e5' : '2px solid transparent',
            background: 'none',
            borderTop: 'none',
            borderLeft: 'none',
            borderRight: 'none',
            cursor: 'pointer',
          }}
        >
          <ShieldCheck size={15} />
          Độ bền
        </button>
      </div>

      {/* Tab Body */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '20px 24px' }}>
        {activeTab === 'task' && (
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, minmax(0, 1fr))', gap: '16px 20px', alignItems: 'start' }}>
            <div>
              <label style={{ fontSize: '0.8rem', fontWeight: 600, color: '#475569', marginBottom: 4, display: 'block' }}>
                Tên / Nhãn Node
              </label>
              <input
                type="text"
                value={label}
                onChange={(e) => setLabel(e.target.value)}
                style={{
                  width: '100%',
                  padding: '8px 10px',
                  borderRadius: 6,
                  border: '1px solid #cbd5e1',
                  fontSize: '0.88rem',
                }}
              />
            </div>

            <div>
              <label style={{ fontSize: '0.8rem', fontWeight: 600, color: '#475569', marginBottom: 4, display: 'block' }}>
                Loại Node
              </label>
              <select
                value={type}
                onChange={(e) => setType(e.target.value)}
                style={{
                  width: '100%',
                  padding: '8px 10px',
                  borderRadius: 6,
                  border: '1px solid #cbd5e1',
                  fontSize: '0.88rem',
                }}
              >
                <option value="input">Input (Đầu vào)</option>
                <option value="agent">Agent (Chuyên gia AI)</option>
                <option value="tool">Tool (Công cụ / Script)</option>
                <option value="router">Router (Bộ rẽ nhánh)</option>
                <option value="for_each">For-Each (Xử lý song song)</option>
                <option value="batch">Batch (Xử lý hàng loạt - Legacy)</option>
                <option value="gate">Human Gate (Duyệt thủ công)</option>
                <option value="output">Output (Đầu ra thành phẩm)</option>
              </select>
            </div>

            <div style={{ gridColumn: '1 / -1' }}>
              <label style={{ fontSize: '0.8rem', fontWeight: 600, color: '#475569', marginBottom: 4, display: 'block' }}>
                Prompt Template
              </label>
              <textarea
                rows={8}
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                placeholder="Nhập prompt... sử dụng {{var*}} cho bắt buộc, {{var|default}} cho giá trị mặc định"
                style={{
                  width: '100%',
                  padding: '10px 12px',
                  borderRadius: 8,
                  border: '1px solid #cbd5e1',
                  fontSize: '0.85rem',
                  fontFamily: 'monospace',
                  lineHeight: 1.5,
                  resize: 'vertical',
                }}
              />
            </div>

            {/* Auto Extracted Variables */}
            {extractedVars.length > 0 && (
              <div
                style={{
                  gridColumn: '1 / -1',
                  background: '#f8fafc',
                  border: '1px solid #e2e8f0',
                  borderRadius: 8,
                  padding: '10px 12px',
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 8 }}>
                  <Sparkles size={14} color="#8b5cf6" />
                  <span style={{ fontSize: '0.78rem', fontWeight: 600, color: '#475569' }}>
                    Tự động nhận diện biến ({extractedVars.length})
                  </span>
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                  {extractedVars.map((v) => (
                    <div
                      key={v.name}
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                        fontSize: '0.75rem',
                        background: '#ffffff',
                        padding: '4px 8px',
                        borderRadius: 4,
                        border: '1px solid #e2e8f0',
                      }}
                    >
                      <span style={{ fontFamily: 'monospace', fontWeight: 600, color: '#1e293b' }}>
                        {v.name} {v.isRequired && <span style={{ color: '#ef4444' }}>*</span>}
                      </span>
                      <span style={{ color: '#64748b' }}>
                        {v.type} {v.defaultValue ? `(mặc định: ${v.defaultValue})` : ''}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Tool Name: Checkbox list of Agent-OS tools */}
            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
                <label style={{ fontSize: '0.8rem', fontWeight: 600, color: '#475569' }}>
                  Tool Name (Công cụ Agent-OS)
                </label>
                {selectedTools.length > 0 && (
                  <span
                    style={{
                      fontSize: '0.7rem',
                      fontWeight: 600,
                      color: '#4f46e5',
                      background: 'rgba(99, 102, 241, 0.1)',
                      padding: '2px 8px',
                      borderRadius: 10,
                    }}
                  >
                    Đã chọn {selectedTools.length}
                  </span>
                )}
              </div>

              {/* Selected tools chips */}
              {selectedTools.length > 0 && (
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4, marginBottom: 8 }}>
                  {selectedTools.map((t) => (
                    <span
                      key={t}
                      style={{
                        display: 'inline-flex',
                        alignItems: 'center',
                        gap: 4,
                        padding: '2px 7px',
                        borderRadius: 4,
                        background: '#e0e7ff',
                        color: '#3730a3',
                        fontSize: '0.72rem',
                        fontFamily: 'monospace',
                        fontWeight: 600,
                      }}
                    >
                      {t}
                      <button
                        type="button"
                        onClick={() => toggleTool(t)}
                        style={{
                          background: 'none',
                          border: 'none',
                          cursor: 'pointer',
                          padding: 0,
                          color: '#4338ca',
                          display: 'flex',
                          alignItems: 'center',
                        }}
                        title={`Xóa tool ${t}`}
                      >
                        <X size={11} />
                      </button>
                    </span>
                  ))}
                </div>
              )}

              {/* Checkboxes scrollable list */}
              <div
                style={{
                  maxHeight: 180,
                  overflowY: 'auto',
                  border: '1px solid #cbd5e1',
                  borderRadius: 6,
                  padding: 6,
                  background: '#f8fafc',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: 4,
                }}
              >
                {AGENT_OS_TOOLS.map((tool) => {
                  const isChecked = selectedTools.includes(tool.id);
                  return (
                    <label
                      key={tool.id}
                      style={{
                        display: 'flex',
                        alignItems: 'flex-start',
                        gap: 8,
                        padding: '5px 8px',
                        borderRadius: 5,
                        border: isChecked ? '1px solid #a5b4fc' : '1px solid transparent',
                        background: isChecked ? '#eef2ff' : '#ffffff',
                        cursor: 'pointer',
                        transition: 'all 0.12s ease',
                      }}
                    >
                      <input
                        type="checkbox"
                        checked={isChecked}
                        onChange={() => toggleTool(tool.id)}
                        style={{ marginTop: 2, cursor: 'pointer', accentColor: '#4f46e5' }}
                      />
                      <div style={{ flex: 1, minWidth: 0 }}>
                        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 4 }}>
                          <span style={{ fontSize: '0.78rem', fontWeight: 600, color: isChecked ? '#3730a3' : '#1e293b' }}>
                            {tool.id}
                          </span>
                          <span
                            style={{
                              fontSize: '0.62rem',
                              padding: '1px 5px',
                              borderRadius: 4,
                              background: '#f1f5f9',
                              color: '#64748b',
                              fontWeight: 500,
                            }}
                          >
                            {tool.category}
                          </span>
                        </div>
                        <div style={{ fontSize: '0.7rem', color: '#64748b', marginTop: 1 }}>
                          {tool.description}
                        </div>
                      </div>
                    </label>
                  );
                })}
              </div>

              {/* Quick custom tool input */}
              <div style={{ display: 'flex', gap: 6, marginTop: 6 }}>
                <input
                  type="text"
                  value={customToolInput}
                  onChange={(e) => setCustomToolInput(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') {
                      e.preventDefault();
                      handleAddCustomTool();
                    }
                  }}
                  placeholder="Thêm tool khác (nếu có)..."
                  style={{
                    flex: 1,
                    padding: '5px 8px',
                    borderRadius: 5,
                    border: '1px solid #cbd5e1',
                    fontSize: '0.75rem',
                    background: '#ffffff',
                  }}
                />
                <button
                  type="button"
                  onClick={handleAddCustomTool}
                  disabled={!customToolInput.trim()}
                  style={{
                    padding: '5px 10px',
                    borderRadius: 5,
                    border: '1px solid #cbd5e1',
                    background: customToolInput.trim() ? '#e0e7ff' : '#f1f5f9',
                    color: customToolInput.trim() ? '#4338ca' : '#94a3b8',
                    fontSize: '0.75rem',
                    fontWeight: 600,
                    cursor: customToolInput.trim() ? 'pointer' : 'default',
                  }}
                >
                  Thêm
                </button>
              </div>
            </div>

            {/* Employee / Agent Profile: Dropdown */}
            <div>
              <label style={{ fontSize: '0.8rem', fontWeight: 600, color: '#475569', marginBottom: 4, display: 'block' }}>
                Employee / Agent Profile
              </label>
              <select
                value={selectedAgentValue}
                onChange={(e) => setAgentId(e.target.value)}
                style={{
                  width: '100%',
                  padding: '8px 10px',
                  borderRadius: 6,
                  border: '1px solid #cbd5e1',
                  fontSize: '0.82rem',
                  background: '#ffffff',
                  color: '#1e293b',
                  cursor: 'pointer',
                }}
              >
                <option value="">-- Tự động chọn Agent (Mặc định) --</option>
                {agentsList.map((emp) => (
                  <option key={emp.id} value={emp.id}>
                    {emp.avatar} {emp.name} {emp.roleTitle ? `(${emp.roleTitle})` : ''}
                  </option>
                ))}
                {agentId && !agentsList.some((a) => a.id === agentId || a.id.replace('emp_', '') === agentId.replace('emp_', '')) && (
                  <option value={agentId}>🤖 {agentId} (Tùy chỉnh)</option>
                )}
              </select>
            </div>
          </div>
        )}

        {activeTab === 'flow' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
            <div>
              <label style={{ fontSize: '0.8rem', fontWeight: 600, color: '#475569', marginBottom: 4, display: 'block' }}>
                Biểu thức điều kiện rẽ nhánh (Router Condition)
              </label>
              <input
                type="text"
                value={condition}
                onChange={(e) => setCondition(e.target.value)}
                placeholder="ví dụ: output_format == 'video'"
                style={{
                  width: '100%',
                  padding: '8px 10px',
                  borderRadius: 6,
                  border: '1px solid #cbd5e1',
                  fontSize: '0.85rem',
                  fontFamily: 'monospace',
                }}
              />
            </div>

            <div>
              <label style={{ fontSize: '0.8rem', fontWeight: 600, color: '#475569', marginBottom: 6, display: 'block' }}>
                Các cổng rẽ nhánh (Branch Ports)
              </label>
              <div style={{ display: 'flex', gap: 6, marginBottom: 8 }}>
                <input
                  type="text"
                  value={newPortInput}
                  onChange={(e) => setNewPortInput(e.target.value)}
                  placeholder="Thêm cổng (ví dụ: AUDIO, VIDEO)..."
                  style={{
                    flex: 1,
                    padding: '6px 10px',
                    borderRadius: 6,
                    border: '1px solid #cbd5e1',
                    fontSize: '0.82rem',
                  }}
                  onKeyDown={(e) => e.key === 'Enter' && handleAddPort()}
                />
                <button
                  onClick={handleAddPort}
                  style={{
                    padding: '6px 12px',
                    background: '#4f46e5',
                    color: '#ffffff',
                    border: 'none',
                    borderRadius: 6,
                    fontSize: '0.82rem',
                    fontWeight: 600,
                    cursor: 'pointer',
                  }}
                >
                  Thêm
                </button>
              </div>

              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                {branchPorts.map((p) => (
                  <span
                    key={p}
                    style={{
                      display: 'inline-flex',
                      alignItems: 'center',
                      gap: 4,
                      background: '#ede9fe',
                      color: '#6d28d9',
                      padding: '4px 8px',
                      borderRadius: 4,
                      fontSize: '0.75rem',
                      fontWeight: 600,
                    }}
                  >
                    {p}
                    <button
                      onClick={() => handleRemovePort(p)}
                      style={{
                        border: 'none',
                        background: 'none',
                        cursor: 'pointer',
                        padding: 0,
                        color: '#6d28d9',
                      }}
                    >
                      <X size={12} />
                    </button>
                  </span>
                ))}
              </div>
            </div>

            <div>
              <label style={{ fontSize: '0.8rem', fontWeight: 600, color: '#475569', marginBottom: 4, display: 'block' }}>
                Giới hạn Batch Concurrency (Nếu là Batch node)
              </label>
              <input
                type="number"
                min={1}
                max={10}
                value={batchConcurrency}
                onChange={(e) => setBatchConcurrency(parseInt(e.target.value, 10) || 1)}
                style={{
                  width: '100%',
                  padding: '8px 10px',
                  borderRadius: 6,
                  border: '1px solid #cbd5e1',
                  fontSize: '0.85rem',
                }}
              />
            </div>

            {/* Concurrency & Rate Limiting Config (for for_each / batch nodes) */}
            <div style={{ gridColumn: '1 / -1', marginTop: '8px', paddingTop: '12px', borderTop: '1px solid #e2e8f0' }}>
              <div style={{ fontSize: '0.75rem', fontWeight: 600, color: '#64748b', marginBottom: '8px', textTransform: 'uppercase', letterSpacing: '0.04em' }}>
                Cấu hình Song song & Giới hạn API (Rate Limiting)
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, minmax(0, 1fr))', gap: '12px 20px' }}>
                <div>
                  <label style={{ fontSize: '0.8rem', fontWeight: 600, color: '#475569', marginBottom: 4, display: 'block' }}>
                    Concurrency Limit (Max workers đồng thời)
                  </label>
                  <input
                    type="number"
                    min={1}
                    max={50}
                    value={concurrencyLimit || ''}
                    onChange={(e) => setConcurrencyLimit(parseInt(e.target.value, 10) || undefined)}
                    placeholder="Mặc định: 5 (từ env WORKFLOW_DEFAULT_CONCURRENCY)"
                    style={{
                      width: '100%',
                      padding: '8px 10px',
                      borderRadius: 6,
                      border: '1px solid #cbd5e1',
                      fontSize: '0.85rem',
                    }}
                  />
                  <div style={{ fontSize: '0.7rem', color: '#64748b', marginTop: 4 }}>
                    Trần cứng workers. Không bao giờ vượt quá giá trị này.
                  </div>
                </div>

                <div>
                  <label style={{ fontSize: '0.8rem', fontWeight: 600, color: '#475569', marginBottom: 4, display: 'block' }}>
                    Min Concurrency (Sàn khi bị throttle)
                  </label>
                  <input
                    type="number"
                    min={1}
                    max={10}
                    value={minConcurrency || ''}
                    onChange={(e) => setMinConcurrency(parseInt(e.target.value, 10) || undefined)}
                    placeholder="Mặc định: 1"
                    style={{
                      width: '100%',
                      padding: '8px 10px',
                      borderRadius: 6,
                      border: '1px solid #cbd5e1',
                      fontSize: '0.85rem',
                    }}
                  />
                  <div style={{ fontSize: '0.7rem', color: '#64748b', marginTop: 4 }}>
                    Giảm xuống tới mức này khi bị rate limit nặng.
                  </div>
                </div>

                <div>
                  <label style={{ fontSize: '0.8rem', fontWeight: 600, color: '#475569', marginBottom: 4, display: 'block' }}>
                    Rate Limit RPM (Requests/phút)
                  </label>
                  <input
                    type="number"
                    min={1}
                    max={10000}
                    value={rateLimitRpm || ''}
                    onChange={(e) => setRateLimitRpm(parseInt(e.target.value, 10) || undefined)}
                    placeholder="Mặc định: 60 (từ env LLM_RPM)"
                    style={{
                      width: '100%',
                      padding: '8px 10px',
                      borderRadius: 6,
                      border: '1px solid #cbd5e1',
                      fontSize: '0.85rem',
                    }}
                  />
                  <div style={{ fontSize: '0.7rem', color: '#64748b', marginTop: 4 }}>
                    Giới hạn request/phút của provider (OpenAI, Anthropic, Groq...).
                  </div>
                </div>

                <div>
                  <label style={{ fontSize: '0.8rem', fontWeight: 600, color: '#475569', marginBottom: 4, display: 'block' }}>
                    Rate Limit TPM (Tokens/phút)
                  </label>
                  <input
                    type="number"
                    min={1000}
                    max={10000000}
                    value={rateLimitTpm || ''}
                    onChange={(e) => setRateLimitTpm(parseInt(e.target.value, 10) || undefined)}
                    placeholder="Mặc định: 100000 (từ env LLM_TPM)"
                    style={{
                      width: '100%',
                      padding: '8px 10px',
                      borderRadius: 6,
                      border: '1px solid #cbd5e1',
                      fontSize: '0.85rem',
                    }}
                  />
                  <div style={{ fontSize: '0.7rem', color: '#64748b', marginTop: 4 }}>
                    Giới hạn token/phút của provider. Để trống nếu không áp dụng.
                  </div>
                </div>

                <div style={{ gridColumn: '1 / -1' }}>
                  <label style={{ fontSize: '0.8rem', fontWeight: 600, color: '#475569', marginBottom: 4, display: 'block' }}>
                    Items Source (Nguồn danh sách / Glob cho For-Each)
                  </label>
                  <input
                    type="text"
                    value={itemsSource}
                    onChange={(e) => setItemsSource(e.target.value)}
                    placeholder="VD: {{n1.output}} hoặc glob:chunks/*.md hoặc [&quot;a&quot;,&quot;b&quot;]"
                    style={{
                      width: '100%',
                      padding: '8px 10px',
                      borderRadius: 6,
                      border: '1px solid #cbd5e1',
                      fontSize: '0.84rem',
                      fontFamily: 'monospace',
                    }}
                  />
                </div>

                <div>
                  <label style={{ fontSize: '0.8rem', fontWeight: 600, color: '#475569', marginBottom: 4, display: 'block' }}>
                    Chế độ Items Source (Items Mode)
                  </label>
                  <select
                    value={itemsMode}
                    onChange={(e) => setItemsMode(e.target.value)}
                    style={{
                      width: '100%',
                      padding: '8px 10px',
                      borderRadius: 6,
                      border: '1px solid #cbd5e1',
                      fontSize: '0.85rem',
                    }}
                  >
                    <option value="auto">Auto (JSON / Dòng / Upstream)</option>
                    <option value="glob">Glob (Quét file trong workspace)</option>
                    <option value="json">JSON Array</option>
                    <option value="lines">Từng dòng (Lines)</option>
                  </select>
                </div>

                <div>
                  <label style={{ fontSize: '0.8rem', fontWeight: 600, color: '#475569', marginBottom: 4, display: 'block' }}>
                    Batch Size (Số mục mỗi đợt / Wave)
                  </label>
                  <input
                    type="number"
                    min={0}
                    max={500}
                    value={batchSize || ''}
                    onChange={(e) => setBatchSize(parseInt(e.target.value, 10) || undefined)}
                    placeholder="Để trống = chạy toàn bộ"
                    style={{
                      width: '100%',
                      padding: '8px 10px',
                      borderRadius: 6,
                      border: '1px solid #cbd5e1',
                      fontSize: '0.85rem',
                    }}
                  />
                </div>

                <div>
                  <label style={{ fontSize: '0.8rem', fontWeight: 600, color: '#475569', marginBottom: 4, display: 'block' }}>
                    Item Max Retries (Thử lại mỗi mục)
                  </label>
                  <input
                    type="number"
                    min={0}
                    max={10}
                    value={itemMaxRetries ?? ''}
                    onChange={(e) => {
                      const val = e.target.value.trim();
                      setItemMaxRetries(val === '' ? undefined : parseInt(val, 10) || 0);
                    }}
                    placeholder="Mặc định: 0"
                    style={{
                      width: '100%',
                      padding: '8px 10px',
                      borderRadius: 6,
                      border: '1px solid #cbd5e1',
                      fontSize: '0.85rem',
                    }}
                  />
                </div>

                <div style={{ display: 'flex', alignItems: 'center', paddingTop: 22 }}>
                  <label style={{ display: 'inline-flex', alignItems: 'center', gap: 8, fontSize: '0.82rem', fontWeight: 600, color: '#334155', cursor: 'pointer' }}>
                    <input
                      type="checkbox"
                      checked={failFast}
                      onChange={(e) => setFailFast(e.target.checked)}
                    />
                    Dừng ngay khi có 1 item lỗi (Fail Fast)
                  </label>
                </div>

                <div style={{ gridColumn: '1 / -1' }}>
                  <label style={{ fontSize: '0.8rem', fontWeight: 600, color: '#475569', marginBottom: 4, display: 'block' }}>
                    Workspace Outputs (File/Thư mục tự động dọn khi Chạy lại)
                  </label>
                  <textarea
                    rows={2}
                    value={workspaceOutputsText}
                    onChange={(e) => setWorkspaceOutputsText(e.target.value)}
                    placeholder="Mỗi dòng 1 đường dẫn tương đối hoặc glob, VD: chunks/*.md, output_merged/"
                    style={{
                      width: '100%',
                      padding: '8px 10px',
                      borderRadius: 6,
                      border: '1px solid #cbd5e1',
                      fontSize: '0.82rem',
                      fontFamily: 'monospace',
                      resize: 'vertical',
                    }}
                  />
                </div>
              </div>
            </div>
          </div>
        )}

        {activeTab === 'resilience' && (
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, minmax(0, 1fr))', gap: '16px 20px', alignItems: 'start' }}>
            <div>
              <label style={{ fontSize: '0.8rem', fontWeight: 600, color: '#475569', marginBottom: 4, display: 'block' }}>
                <Clock size={14} style={{ display: 'inline', marginRight: 4 }} />
                Timeout (giây)
              </label>
              <input
                type="number"
                value={timeoutSeconds}
                onChange={(e) => setTimeoutSeconds(parseInt(e.target.value, 10) || 0)}
                style={{
                  width: '100%',
                  padding: '8px 10px',
                  borderRadius: 6,
                  border: '1px solid #cbd5e1',
                  fontSize: '0.88rem',
                }}
              />
            </div>

            <div>
              <label style={{ fontSize: '0.8rem', fontWeight: 600, color: '#475569', marginBottom: 4, display: 'block' }}>
                <RefreshCw size={14} style={{ display: 'inline', marginRight: 4 }} />
                Số lần tự động thử lại (Max Retries)
              </label>
              <input
                type="number"
                min={0}
                max={5}
                value={maxRetries}
                onChange={(e) => setMaxRetries(parseInt(e.target.value, 10) || 0)}
                style={{
                  width: '100%',
                  padding: '8px 10px',
                  borderRadius: 6,
                  border: '1px solid #cbd5e1',
                  fontSize: '0.88rem',
                }}
              />
            </div>

            <div>
              <label style={{ fontSize: '0.8rem', fontWeight: 600, color: '#475569', marginBottom: 4, display: 'block' }}>
                Hệ số lũy thừa thời gian chờ (Backoff Factor)
              </label>
              <input
                type="number"
                step="0.5"
                min={1}
                max={5}
                value={backoffFactor}
                onChange={(e) => setBackoffFactor(parseFloat(e.target.value) || 1.0)}
                style={{
                  width: '100%',
                  padding: '8px 10px',
                  borderRadius: 6,
                  border: '1px solid #cbd5e1',
                  fontSize: '0.88rem',
                }}
              />
            </div>

            <div>
              <label style={{ fontSize: '0.8rem', fontWeight: 600, color: '#475569', marginBottom: 4, display: 'block' }}>
                <AlertTriangle size={14} style={{ display: 'inline', marginRight: 4 }} />
                Hành động khi gặp sự cố (On Error)
              </label>
              <select
                value={onErrorAction}
                onChange={(e) => setOnErrorAction(e.target.value)}
                style={{
                  width: '100%',
                  padding: '8px 10px',
                  borderRadius: 6,
                  border: '1px solid #cbd5e1',
                  fontSize: '0.88rem',
                }}
              >
                <option value="fail_workflow">Dừng workflow và báo lỗi (Fail workflow)</option>
                <option value="ignore_and_continue">Bỏ qua lỗi và tiếp tục (Ignore & Continue)</option>
                <option value="route_to_fallback">Rẽ nhánh sang cổng dự phòng (Route to fallback)</option>
              </select>
            </div>
          </div>
        )}
      </div>

      {/* Footer Actions */}
      <div
        style={{
          padding: '12px 16px',
          borderTop: '1px solid #e2e8f0',
          background: '#f8fafc',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
        }}
      >
        {onDeleteTask ? (
          <button
            onClick={() => {
              if (confirm(`Bạn có chắc chắn muốn xóa node ${task.label || task.id}?`)) {
                onDeleteTask(task.id);
                onClose();
              }
            }}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: 4,
              padding: '6px 12px',
              color: '#ef4444',
              background: '#fee2e2',
              border: 'none',
              borderRadius: 6,
              fontSize: '0.8rem',
              fontWeight: 600,
              cursor: 'pointer',
            }}
          >
            <Trash2 size={14} />
            Xóa Node
          </button>
        ) : (
          <div />
        )}

        <div style={{ display: 'flex', gap: 8 }}>
          <button
            onClick={onClose}
            style={{
              padding: '6px 12px',
              border: '1px solid #cbd5e1',
              background: '#ffffff',
              borderRadius: 6,
              fontSize: '0.82rem',
              cursor: 'pointer',
            }}
          >
            Hủy
          </button>
          <button
            onClick={handleSave}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: 6,
              padding: '6px 14px',
              background: '#4f46e5',
              color: '#ffffff',
              border: 'none',
              borderRadius: 6,
              fontSize: '0.82rem',
              fontWeight: 600,
              cursor: 'pointer',
            }}
          >
            <Save size={14} />
            Lưu thay đổi
          </button>
        </div>
      </div>
      </div>
    </div>
  );
}
