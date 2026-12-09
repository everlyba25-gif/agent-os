'use client';

import React, { useState, useEffect, useCallback } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import remarkMath from 'remark-math';
import rehypeKatex from 'rehype-katex';
import { KanbanTask } from './TaskCard';
import { getApiUrl } from '../../utils/api';
import { useAppModal } from '../AppModalProvider';
import FileViewerModal from './FileViewerModal';

export interface AgentOption {
  id: string;
  name: string;
}

export interface WorkflowOption {
  crew_id: string;
  name: string;
}

export interface EmployeeOption {
  id: string;
  name: string;
  avatar?: string;
  role_title?: string;
  department?: string;
  is_human?: boolean;
}

interface ArtifactFile {
  name: string;
  path: string;
  size_bytes: number;
  type: string;
  inherited?: boolean;
}

interface TaskActivity {
  id: number;
  task_id: number;
  author_id: string;
  author_name: string;
  activity_type: string;
  content: string;
  created_at: string;
}

interface TaskDetailModalProps {
  task: KanbanTask;
  projectName?: string;
  agents: AgentOption[];
  workflows: WorkflowOption[];
  employees?: EmployeeOption[];
  onClose: () => void;
  onUpdateStatus: (taskId: number, newStatus: string) => Promise<void>;
  onSaveTaskEdit: (taskId: number, newTitle: string, newDescription: string) => Promise<void>;
  onToggleAutopilot: (taskId: number, currentAutopilot: boolean) => Promise<void>;
  onAssignAgent: (taskId: number, agentName: string, assigneeId?: string, isHumanTask?: boolean) => Promise<void>;
  onAssignWorkflow: (taskId: number, workflowId: string) => Promise<void>;
  onDecomposeTask: (taskId: number) => Promise<void>;
  onToggleChecklistItem: (taskId: number, index: number) => Promise<void>;
  onUploadDocument?: (file: File) => Promise<void>;
  suggestedDocs: Array<{ id: number; filename: string }>;
  loadingDocs: boolean;
  onOpenWorkspace?: (taskId: number) => void;
}

function formatBytes(bytes: number): string {
  if (!bytes || bytes === 0) return '0 B';
  const k = 1024;
  const sizes = ['B', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
}

export default function TaskDetailModal({
  task,
  projectName,
  agents,
  workflows,
  employees = [],
  onClose,
  onUpdateStatus,
  onSaveTaskEdit,
  onToggleAutopilot,
  onAssignAgent,
  onAssignWorkflow,
  onDecomposeTask,
  onUploadDocument,
  suggestedDocs,
  loadingDocs,
  onOpenWorkspace,
}: TaskDetailModalProps) {
  const { showAlert, showConfirm } = useAppModal();
  const isRunning = task.status === 'running';
  const isDone = task.status === 'done' || task.status === 'completed';

  // Navigation Tabs: 'input' | 'detail' | 'output'
  const [activeTab, setActiveTab] = useState<'input' | 'detail' | 'output'>(
    isDone ? 'output' : 'detail'
  );

  // Confirmed States
  const [confirmedTitle, setConfirmedTitle] = useState(task.title);
  const [confirmedDescription, setConfirmedDescription] = useState(task.description || '');

  // Draft Edit States
  const [draftTitle, setDraftTitle] = useState(task.title);
  const [draftDescription, setDraftDescription] = useState(task.description || '');
  const [isEditingText, setIsEditingText] = useState(false);

  const [draftAutopilot, setDraftAutopilot] = useState(task.autopilot === 1);
  const [draftAssignedAgent, setDraftAssignedAgent] = useState<string | null>(task.assigned_agent);

  // Internal Employees
  const [internalEmployees, setInternalEmployees] = useState<EmployeeOption[]>(employees);

  useEffect(() => {
    if (employees && employees.length > 0) {
      setInternalEmployees(employees);
    } else {
      fetch(getApiUrl('/employees'))
        .then((res) => (res.ok ? res.json() : null))
        .then((data) => {
          if (data?.employees) setInternalEmployees(data.employees);
        })
        .catch((e) => console.warn('Failed to load employees in modal', e));
    }
  }, [employees]);

  const humanEmployees = internalEmployees.filter((e) => e.is_human);

  const getInitialAssignMode = (t: KanbanTask, emps: EmployeeOption[]): 'auto' | 'human' | 'agent' | 'workflow' => {
    if (t.assigned_agent?.startsWith('workflow:')) return 'workflow';
    const isHuman = Boolean(
      t.is_human_task ||
      t.assignee_id === 'emp_human' ||
      emps.some((e) => e.is_human && (e.id === t.assignee_id || e.name === t.assigned_agent))
    );
    if (isHuman) return 'human';
    if (t.assigned_agent) return 'agent';
    return 'auto';
  };

  const [draftAssignMode, setDraftAssignMode] = useState<'auto' | 'human' | 'agent' | 'workflow'>(() =>
    getInitialAssignMode(task, internalEmployees)
  );

  const [draftHumanAssignee, setDraftHumanAssignee] = useState<string>(() => {
    if (task.assignee_id && humanEmployees.some((h) => h.id === task.assignee_id)) {
      return task.assignee_id;
    }
    const matchedByName = humanEmployees.find((h) => h.name === task.assigned_agent);
    if (matchedByName) return matchedByName.id;
    return humanEmployees[0]?.id || 'emp_human';
  });

  const [draftChecklist, setDraftChecklist] = useState<Array<{ text: string; done: boolean }>>(() => {
    if (task.checklist) {
      try {
        return JSON.parse(task.checklist);
      } catch (e) {
        return [];
      }
    }
    return [];
  });

  // Artifacts & Files State (Inputs & Outputs)
  const [outputFilesList, setOutputFilesList] = useState<ArtifactFile[]>([]);
  const [deliverableMode, setDeliverableMode] = useState<'files' | 'text'>('files');
  const [refinedOutputContent, setRefinedOutputContent] = useState<string>(task.result || '');
  const [isEditingOutputText, setIsEditingOutputText] = useState(false);
  const [handOffNotes, setHandOffNotes] = useState('');
  const [activities, setActivities] = useState<TaskActivity[]>([]);

  // Input tab states
  const [inputTextContent, setInputTextContent] = useState<string>(
    task.workflow_inputs || task.description || ''
  );
  const [isEditingInputText, setIsEditingInputText] = useState(false);
  const [inputFilesList, setInputFilesList] = useState<ArtifactFile[]>([]);

  // Selected file for Markdown Viewer/Editor Modal
  const [selectedFilePath, setSelectedFilePath] = useState<string | null>(null);
  const [selectedFileContent, setSelectedFileContent] = useState<string>('');
  const [fileLoading, setFileLoading] = useState(false);

  const [decomposing, setDecomposing] = useState(false);
  const [savingAll, setSavingAll] = useState(false);
  const [actionStatusMsg, setActionStatusMsg] = useState('');

  // Load Task Artifacts & Activities
  const fetchTaskDetails = useCallback(async () => {
    try {
      const [resActs, resArtifacts] = await Promise.all([
        fetch(getApiUrl(`/kanban/tasks/${task.id}/activities`)),
        fetch(getApiUrl(`/kanban/tasks/${task.id}/artifacts`))
      ]);

      if (resActs.ok) {
        const d = await resActs.json();
        setActivities(d.activities || []);
      }

      if (resArtifacts.ok) {
        const artData = await resArtifacts.json();
        const files: ArtifactFile[] = artData.files || [];
        setOutputFilesList(files);
        if (files.length > 0) {
          setDeliverableMode('files');
        } else {
          setDeliverableMode('text');
        }
        if (artData.text_deliverable && !refinedOutputContent) {
          setRefinedOutputContent(artData.text_deliverable);
        }
      }
    } catch (e) {
      console.warn('Failed to load task details in modal', e);
    }
  }, [task.id, refinedOutputContent]);

  useEffect(() => {
    fetchTaskDetails();
  }, [fetchTaskDetails]);

  // Reset & initialize modal states ONLY when task.id changes
  useEffect(() => {
    setIsEditingText(false);
    setIsEditingInputText(false);
    setIsEditingOutputText(false);
    setConfirmedTitle(task.title);
    setConfirmedDescription(task.description || '');
    setDraftTitle(task.title);
    setDraftDescription(task.description || '');
    setDraftAutopilot(task.autopilot === 1);
    const mode = getInitialAssignMode(task, internalEmployees);
    setDraftAssignMode(mode);
    const isHuman = mode === 'human';
    if (isDone) {
      setRefinedOutputContent(task.result || '');
    } else if (isHuman) {
      // Đối với Human Task chưa Done: Kế thừa từ đầu vào nếu chưa có output
      setRefinedOutputContent(task.result || task.workflow_inputs || task.description || '');
    } else {
      // Đối với Agent Task chưa Done: Đầu ra chưa có
      setRefinedOutputContent('');
    }

    if (task.assignee_id && humanEmployees.some((h) => h.id === task.assignee_id)) {
      setDraftHumanAssignee(task.assignee_id);
    } else {
      const matchedByName = humanEmployees.find((h) => h.name === task.assigned_agent);
      if (matchedByName) {
        setDraftHumanAssignee(matchedByName.id);
      } else if (humanEmployees.length > 0) {
        setDraftHumanAssignee(humanEmployees[0].id);
      }
    }

    if (task.checklist) {
      try {
        setDraftChecklist(JSON.parse(task.checklist));
      } catch (e) {
        setDraftChecklist([]);
      }
    } else {
      setDraftChecklist([]);
    }

    // Input files list mapping from suggestedDocs or task paths
    if (task.input_artifact_paths) {
      try {
        const paths = JSON.parse(task.input_artifact_paths);
        if (Array.isArray(paths)) {
          setInputFilesList(paths.map((p: any) => {
            if (typeof p === 'string') {
              return {
                name: p.split('/').pop() || p,
                path: p,
                size_bytes: 0,
                type: 'input'
              };
            }
            const filePath = p.resolved_path || p.path || '';
            return {
              name: filePath.split('/').pop() || filePath || 'Input Artifact',
              path: filePath,
              size_bytes: 0,
              type: p.type || 'input'
            };
          }));
        }
      } catch {
        setInputFilesList([]);
      }
    }
  }, [task.id]);

  // Local checklist toggle
  const handleToggleChecklistLocal = (index: number) => {
    if (isRunning) return;
    const updated = [...draftChecklist];
    if (0 <= index && index < updated.length) {
      updated[index] = { ...updated[index], done: !updated[index].done };
      setDraftChecklist(updated);
    }
  };

  // Local AI decompose
  const handleDecomposeLocal = async () => {
    if (isRunning) return;
    setDecomposing(true);
    try {
      const res = await fetch(getApiUrl(`/kanban/tasks/${task.id}/decompose`), { method: 'POST' });
      if (res.ok) {
        const data = await res.json();
        if (data.checklist) {
          setDraftChecklist(data.checklist);
        }
      }
    } catch (e) {
      console.error('Failed to decompose subtasks', e);
    } finally {
      setDecomposing(false);
    }
  };

  // Open file in Markdown / Code editor modal
  const handleOpenFile = async (filePath: string) => {
    setSelectedFilePath(filePath);
    setSelectedFileContent('');
    setFileLoading(true);
    try {
      const res = await fetch(getApiUrl(`/kanban/read-file?path=${encodeURIComponent(filePath)}&task_id=${task.id}`));
      if (res.ok) {
        const d = await res.json();
        setSelectedFileContent(d.content || '');
      } else {
        setSelectedFileContent('> ❌ Không thể mở file.');
      }
    } catch {
      setSelectedFileContent('> ❌ Lỗi kết nối khi đọc file.');
    } finally {
      setFileLoading(false);
    }
  };

  // Create File modal state
  const [createFileModal, setCreateFileModal] = useState<{
    open: boolean;
    target: 'input' | 'output';
    fileName: string;
    content: string;
    loading: boolean;
  }>({
    open: false,
    target: 'output',
    fileName: '',
    content: '',
    loading: false,
  });

  // Direct Upload file handler
  const handleFileUploadDirect = async (e: React.ChangeEvent<HTMLInputElement>, target: 'input' | 'output') => {
    if (e.target.files && e.target.files.length > 0) {
      const file = e.target.files[0];
      setActionStatusMsg(`Đang tải lên "${file.name}"...`);
      try {
        const formData = new FormData();
        formData.append('file', file);
        formData.append('target', target);
        const res = await fetch(getApiUrl(`/kanban/tasks/${task.id}/upload_artifact`), {
          method: 'POST',
          body: formData,
        });
        if (res.ok) {
          setActionStatusMsg(`✅ Đã tải lên "${file.name}" thành công!`);
          fetchTaskDetails();
          setTimeout(() => setActionStatusMsg(''), 3000);
        } else {
          setActionStatusMsg(`❌ Lỗi tải lên file`);
        }
      } catch {
        setActionStatusMsg(`❌ Lỗi kết nối khi tải lên file`);
      }
    }
  };

  // Create file handler
  const handleCreateFileSubmit = async () => {
    if (!createFileModal.fileName.trim()) return;
    setCreateFileModal((prev) => ({ ...prev, loading: true }));
    try {
      const res = await fetch(getApiUrl(`/kanban/tasks/${task.id}/create_file`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          file_name: createFileModal.fileName,
          content: createFileModal.content,
          target: createFileModal.target,
        }),
      });
      if (res.ok) {
        setActionStatusMsg(`✅ Đã tạo file "${createFileModal.fileName}" thành công!`);
        setCreateFileModal({ open: false, target: 'output', fileName: '', content: '', loading: false });
        fetchTaskDetails();
        setTimeout(() => setActionStatusMsg(''), 3000);
      } else {
        const err = await res.json().catch(() => ({}));
        showAlert('Lỗi tạo file', err || 'Không thể tạo file');
      }
    } catch {
      showAlert('Lỗi kết nối', 'Lỗi kết nối khi tạo file');
    } finally {
      setCreateFileModal((prev) => ({ ...prev, loading: false }));
    }
  };

  // Reset outputs from inputs (Method B safety net)
  const handleResetOutputsFromInputs = () => {
    showConfirm('Xác nhận khôi phục', 'Bạn có chắc muốn khôi phục lại toàn bộ file đầu ra về bản gốc từ đầu vào không?', async () => {
      setActionStatusMsg('Đang khôi phục bản gốc...');
      try {
        const res = await fetch(getApiUrl(`/kanban/tasks/${task.id}/reset_outputs_from_inputs`), {
          method: 'POST',
        });
        if (res.ok) {
          const d = await res.json();
          setActionStatusMsg(`✅ ${d.message || 'Đã khôi phục bản gốc thành công!'}`);
          fetchTaskDetails();
          setTimeout(() => setActionStatusMsg(''), 3500);
        } else {
          setActionStatusMsg(`❌ Lỗi khi khôi phục bản gốc`);
        }
      } catch {
        setActionStatusMsg(`❌ Lỗi kết nối`);
      }
    });
  };

  // Delete artifact handler
  const handleDeleteArtifact = (e: React.MouseEvent, filePath: string, target: 'input' | 'output') => {
    e.stopPropagation();
    const fname = filePath.split('/').pop() || filePath;
    showConfirm('Xác nhận xóa', `Bạn có chắc muốn xóa file "${fname}" không?`, async () => {
      setActionStatusMsg('Đang xóa file...');
      try {
        const res = await fetch(getApiUrl(`/kanban/tasks/${task.id}/artifacts?file_path=${encodeURIComponent(filePath)}&target=${target}`), {
          method: 'DELETE',
        });
        if (res.ok) {
          setActionStatusMsg(`✅ Đã xóa file thành công!`);
          fetchTaskDetails();
          setTimeout(() => setActionStatusMsg(''), 3000);
        } else {
          setActionStatusMsg(`❌ Lỗi khi xóa file`);
        }
      } catch {
        setActionStatusMsg(`❌ Lỗi kết nối`);
      }
    });
  };

  // Save changes & Confirm
  const handleSaveAllChanges = async (shouldRun: boolean = false) => {
    setSavingAll(true);
    setActionStatusMsg('Đang lưu thông tin...');
    try {
      // 1. Title & Description
      if (confirmedTitle !== task.title || confirmedDescription !== (task.description || '')) {
        await onSaveTaskEdit(task.id, confirmedTitle, confirmedDescription);
      }

      // 2. Autopilot
      await fetch(getApiUrl(`/kanban/tasks/${task.id}/autopilot`), {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ autopilot: draftAutopilot ? 1 : 0, trigger_now: false }),
      });

      // 3. Assignment
      if (draftAssignMode === 'human') {
        const matched = humanEmployees.find((h) => h.id === draftHumanAssignee);
        const humanName = matched ? matched.name : 'Founder / User (You)';
        await onAssignAgent(task.id, humanName, draftHumanAssignee || 'emp_human', true);
      } else if (draftAssignMode === 'workflow') {
        const wfId = (draftAssignedAgent || '').replace('workflow:', '');
        if (wfId) {
          await onAssignWorkflow(task.id, wfId);
        }
      } else if (draftAssignMode === 'agent') {
        await onAssignAgent(task.id, draftAssignedAgent || '', draftAssignedAgent || '', false);
      } else {
        await onAssignAgent(task.id, '', '', false);
      }

      // 4. Checklist
      const originalChecklistStr = task.checklist || '[]';
      const draftChecklistStr = JSON.stringify(draftChecklist);
      if (draftChecklistStr !== originalChecklistStr) {
        await fetch(getApiUrl(`/kanban/tasks/${task.id}/checklist`), {
          method: 'PUT',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ checklist: draftChecklist }),
        });
      }

      // 5. Trigger RUN if requested
      if (shouldRun) {
        await onUpdateStatus(task.id, 'running');
        await fetch(getApiUrl(`/kanban/tasks/${task.id}/trigger`), { method: 'POST' });
        onClose();
        return;
      }

      setActionStatusMsg('✅ Đã lưu thay đổi!');
      setTimeout(() => {
        setActionStatusMsg('');
        onClose();
      }, 800);
    } catch (e) {
      console.error('Failed to confirm task edits', e);
      setActionStatusMsg('❌ Lỗi khi lưu dữ liệu');
    } finally {
      setSavingAll(false);
    }
  };

  // Abort / Stop task when RUNNING -> return to READY
  const handleAbortTask = () => {
    showConfirm('Xác nhận dừng tác vụ', 'Bạn có chắc chắn muốn DỪNG công việc đang chạy và chuyển về trạng thái READY để chỉnh sửa?', async () => {
      setSavingAll(true);
      try {
        await onUpdateStatus(task.id, 'ready');
        onClose();
      } catch (e) {
        console.error('Failed to abort task', e);
      } finally {
        setSavingAll(false);
      }
    });
  };

  // Hand-off action in DONE
  const handleHandOffTask = async () => {
    setSavingAll(true);
    setActionStatusMsg('Đang bàn giao và chuyển giao dữ liệu...');
    try {
      const res = await fetch(getApiUrl(`/kanban/tasks/${task.id}/hand-off`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          refined_content: refinedOutputContent,
          notes: handOffNotes
        })
      });
      if (res.ok) {
        const d = await res.json();
        setActionStatusMsg(`✅ Bàn giao thành công! (${d.unblocked_task_ids?.length || 0} tasks kế tiếp đã sẵn sàng)`);
        setTimeout(() => {
          onClose();
        }, 1200);
      } else {
        const err = await res.json();
        setActionStatusMsg(`❌ Lỗi: ${err.detail || 'Không thể bàn giao'}`);
      }
    } catch {
      setActionStatusMsg('❌ Lỗi kết nối khi bàn giao');
    } finally {
      setSavingAll(false);
    }
  };

  // Combine suggested docs + uploaded files
  const combinedInputFiles = [
    ...inputFilesList,
    ...suggestedDocs.map(d => ({
      name: d.filename,
      path: d.filename,
      size_bytes: 0,
      type: 'document'
    }))
  ];

  return (
    <>
      <div style={{
        position: 'fixed',
        top: 0, left: 0, right: 0, bottom: 0,
        background: 'rgba(0,0,0,0.65)',
        zIndex: 1000,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        backdropFilter: 'blur(8px)'
      }}>
        {/* Main 2-Panel Modal Window */}
        <div style={{
          background: 'var(--bg-color, #ffffff)',
          width: '1080px',
          maxWidth: '96vw',
          height: '88vh',
          maxHeight: '92vh',
          borderRadius: '16px',
          boxShadow: '0 20px 60px rgba(0,0,0,0.3)',
          border: '1px solid var(--border-color, #d0d7de)',
          display: 'flex',
          flexDirection: 'column',
          overflow: 'hidden'
        }}>
          {/* Header */}
          <div style={{
            padding: '14px 24px',
            borderBottom: '1px solid var(--border-color, #d0d7de)',
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            background: 'var(--header-bg, #f6f8fa)',
            flexShrink: 0
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
              <span style={{ fontSize: '1.3rem' }}>
                {task.is_human_task || task.assignee_id === 'emp_human' ? '👤' : '🤖'}
              </span>
              <div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <span style={{ fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-secondary, #57606a)' }}>
                    TASK #{task.id}
                  </span>
                  <span style={{
                    fontSize: '0.72rem',
                    fontWeight: 700,
                    padding: '2px 8px',
                    borderRadius: '12px',
                    background: isRunning ? 'rgba(9, 105, 218, 0.15)' : isDone ? 'rgba(46, 160, 67, 0.15)' : 'var(--panel-bg, #ffffff)',
                    color: isRunning ? '#0969da' : isDone ? '#2ea043' : 'var(--text-primary, #24292f)',
                    border: '1px solid var(--border-color, #d0d7de)'
                  }}>
                    {task.status.toUpperCase()}
                  </span>
                  {projectName && (
                    <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary, #57606a)' }}>
                      📁 {projectName}
                    </span>
                  )}
                </div>
                <h3 style={{ margin: '2px 0 0 0', fontSize: '1.05rem', fontWeight: 700, color: 'var(--text-primary, #24292f)' }}>
                  {confirmedTitle}
                </h3>
              </div>
            </div>

            <button
              onClick={onClose}
              style={{
                background: 'transparent',
                border: 'none',
                color: 'var(--text-secondary, #57606a)',
                cursor: 'pointer',
                fontSize: '1.3rem',
                lineHeight: 1,
                padding: '4px 8px',
                borderRadius: '6px'
              }}
            >
              ✕
            </button>
          </div>

          {/* 2-Panel Content Area */}
          <div style={{ display: 'flex', flex: 1, overflow: 'hidden' }}>
            
            {/* LEFT PANEL: Navigation Sidebar */}
            <div style={{
              width: '230px',
              borderRight: '1px solid var(--border-color, #d0d7de)',
              background: 'var(--header-bg, #f6f8fa)',
              display: 'flex',
              flexDirection: 'column',
              padding: '16px 12px',
              gap: '8px',
              flexShrink: 0
            }}>
              <div style={{ fontSize: '0.74rem', fontWeight: 700, color: 'var(--text-secondary, #57606a)', textTransform: 'uppercase', paddingLeft: '8px', marginBottom: '4px' }}>
                Danh mục chức năng
              </div>

              {/* Tab 1: Đầu vào */}
              <button
                type="button"
                onClick={() => setActiveTab('input')}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '10px',
                  padding: '10px 14px',
                  borderRadius: '8px',
                  border: 'none',
                  background: activeTab === 'input' ? 'var(--bg-color, #ffffff)' : 'transparent',
                  color: activeTab === 'input' ? 'var(--accent-color, #0969da)' : 'var(--text-primary, #24292f)',
                  fontWeight: activeTab === 'input' ? 700 : 500,
                  fontSize: '0.88rem',
                  cursor: 'pointer',
                  textAlign: 'left',
                  boxShadow: activeTab === 'input' ? '0 1px 3px rgba(0,0,0,0.08)' : 'none',
                  transition: 'all 0.15s ease'
                }}
              >
                <span style={{ fontSize: '1.1rem' }}>📥</span>
                <span>Đầu vào (Input)</span>
              </button>

              {/* Tab 2: Chi tiết */}
              <button
                type="button"
                onClick={() => setActiveTab('detail')}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '10px',
                  padding: '10px 14px',
                  borderRadius: '8px',
                  border: 'none',
                  background: activeTab === 'detail' ? 'var(--bg-color, #ffffff)' : 'transparent',
                  color: activeTab === 'detail' ? 'var(--accent-color, #0969da)' : 'var(--text-primary, #24292f)',
                  fontWeight: activeTab === 'detail' ? 700 : 500,
                  fontSize: '0.88rem',
                  cursor: 'pointer',
                  textAlign: 'left',
                  boxShadow: activeTab === 'detail' ? '0 1px 3px rgba(0,0,0,0.08)' : 'none',
                  transition: 'all 0.15s ease'
                }}
              >
                <span style={{ fontSize: '1.1rem' }}>⚙️</span>
                <span>Chi tiết (Detail)</span>
              </button>

              {/* Tab 3: Đầu ra / Live Logs / Hiệu chỉnh & Hand-off */}
              <button
                type="button"
                onClick={() => setActiveTab('output')}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '10px',
                  padding: '10px 14px',
                  borderRadius: '8px',
                  border: 'none',
                  background: activeTab === 'output' ? 'var(--bg-color, #ffffff)' : 'transparent',
                  color: activeTab === 'output' ? 'var(--accent-color, #0969da)' : 'var(--text-primary, #24292f)',
                  fontWeight: activeTab === 'output' ? 700 : 500,
                  fontSize: '0.88rem',
                  cursor: 'pointer',
                  textAlign: 'left',
                  boxShadow: activeTab === 'output' ? '0 1px 3px rgba(0,0,0,0.08)' : 'none',
                  transition: 'all 0.15s ease'
                }}
              >
                <span style={{ fontSize: '1.1rem' }}>
                  {isRunning ? '⚡' : isDone ? '✏️' : '📤'}
                </span>
                <span>
                  {isRunning ? 'Tiến độ Live' : isDone ? 'Hiệu chỉnh & Hand-off' : 'Đầu ra (Output)'}
                </span>
              </button>

              {/* Quick info summary at sidebar bottom */}
              <div style={{ marginTop: 'auto', padding: '12px', borderRadius: '8px', background: 'rgba(0,0,0,0.03)', border: '1px solid var(--border-color, #d0d7de)', fontSize: '0.78rem', color: 'var(--text-secondary, #57606a)', display: 'flex', flexDirection: 'column', gap: '4px' }}>
                <div><strong>Phụ trách:</strong> {task.assigned_agent || task.assignee_id || 'Tự động'}</div>
                <div><strong>Autopilot:</strong> {draftAutopilot ? '🟢 ON' : '⚪ OFF'}</div>
                <div><strong>Checklist:</strong> {draftChecklist.filter(c => c.done).length}/{draftChecklist.length}</div>
              </div>
            </div>

            {/* RIGHT PANEL: Dynamic View Controls */}
            <div style={{ flex: 1, padding: '24px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '20px' }}>
              
              {/* TAB 1: ĐẦU VÀO (INPUT) */}
              {activeTab === 'input' && (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '18px' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid var(--border-color, #d0d7de)', paddingBottom: '10px' }}>
                    <div>
                      <h4 style={{ margin: 0, fontSize: '1.05rem', fontWeight: 700, color: 'var(--text-primary, #24292f)' }}>
                        📥 Dữ Liệu & Tài Liệu Đầu Vào (Inputs)
                      </h4>
                      <p style={{ margin: '4px 0 0 0', fontSize: '0.8rem', color: 'var(--text-secondary, #57606a)' }}>
                        Kết quả hoặc tài liệu bàn giao từ các bước phía trước để thực hiện công việc này.
                      </p>
                    </div>

                    {!isRunning && (
                      <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                        <input
                          type="file"
                          id={`upload-input-${task.id}`}
                          style={{ display: 'none' }}
                          onChange={(e) => handleFileUploadDirect(e, 'input')}
                        />
                        <label
                          htmlFor={`upload-input-${task.id}`}
                          style={{
                            padding: '6px 12px',
                            borderRadius: '7px',
                            border: '1px solid var(--border-color, #d0d7de)',
                            background: 'var(--panel-bg, #ffffff)',
                            color: 'var(--accent-color, #0969da)',
                            fontWeight: 600,
                            fontSize: '0.82rem',
                            cursor: 'pointer',
                            display: 'inline-flex',
                            alignItems: 'center',
                            gap: '6px'
                          }}
                        >
                          ➕ Tải lên file
                        </label>
                        <button
                          type="button"
                          onClick={() => setCreateFileModal({ open: true, target: 'input', fileName: '', content: '', loading: false })}
                          style={{
                            padding: '6px 12px',
                            borderRadius: '7px',
                            border: '1px solid var(--border-color, #d0d7de)',
                            background: 'var(--panel-bg, #ffffff)',
                            color: 'var(--text-primary, #24292f)',
                            fontWeight: 600,
                            fontSize: '0.82rem',
                            cursor: 'pointer',
                            display: 'inline-flex',
                            alignItems: 'center',
                            gap: '4px'
                          }}
                        >
                          📝 Tạo file mới
                        </button>
                      </div>
                    )}
                  </div>

                  {/* 1.1 Danh sách files đầu vào */}
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                    <div style={{ fontSize: '0.85rem', fontWeight: 700, color: 'var(--text-primary, #24292f)' }}>
                      📁 Files tài liệu đính kèm ({combinedInputFiles.length}):
                    </div>

                    {combinedInputFiles.length > 0 ? (
                      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))', gap: '10px' }}>
                        {combinedInputFiles.map((file, idx) => {
                          const isCustomUploaded = file.path.includes('/inputs/') || file.type === 'input';
                          return (
                            <div
                              key={idx}
                              onClick={() => handleOpenFile(file.path)}
                              style={{
                                padding: '12px 14px',
                                background: 'var(--panel-bg, #ffffff)',
                                border: '1px solid var(--border-color, #d0d7de)',
                                borderRadius: '8px',
                                cursor: 'pointer',
                                display: 'flex',
                                flexDirection: 'column',
                                gap: '6px',
                                transition: 'all 0.15s ease',
                                position: 'relative'
                              }}
                              onMouseOver={(e) => {
                                e.currentTarget.style.borderColor = '#0969da';
                                e.currentTarget.style.transform = 'translateY(-1px)';
                              }}
                              onMouseOut={(e) => {
                                e.currentTarget.style.borderColor = 'var(--border-color, #d0d7de)';
                                e.currentTarget.style.transform = 'none';
                              }}
                            >
                              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                                <span style={{ fontWeight: 700, fontSize: '0.86rem', color: 'var(--text-primary, #24292f)', fontFamily: 'monospace', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', maxWidth: '190px' }}>
                                  📄 {file.name}
                                </span>
                                <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                                  {file.size_bytes > 0 && (
                                    <span style={{ fontSize: '0.72rem', color: 'var(--text-secondary, #57606a)' }}>
                                      {formatBytes(file.size_bytes)}
                                    </span>
                                  )}
                                  {isCustomUploaded && !isRunning && (
                                    <button
                                      type="button"
                                      onClick={(e) => handleDeleteArtifact(e, file.path, 'input')}
                                      title="Xóa file này"
                                      style={{
                                        background: 'transparent',
                                        border: 'none',
                                        cursor: 'pointer',
                                        fontSize: '0.8rem',
                                        padding: '0 2px',
                                        color: '#cf222e'
                                      }}
                                    >
                                      🗑️
                                    </button>
                                  )}
                                </div>
                              </div>
                              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                <span style={{
                                  fontSize: '0.68rem',
                                  fontWeight: 600,
                                  padding: '1px 6px',
                                  borderRadius: '4px',
                                  background: isCustomUploaded ? 'rgba(9, 105, 218, 0.1)' : 'rgba(46, 160, 67, 0.1)',
                                  color: isCustomUploaded ? '#0969da' : '#2ea043'
                                }}>
                                  {isCustomUploaded ? '📎 Đính kèm bổ sung' : '🔗 Bàn giao từ bước trước'}
                                </span>
                                <span style={{ fontSize: '0.74rem', color: 'var(--accent-color, #0969da)', fontWeight: 600 }}>
                                  👁️ Xem/Sửa →
                                </span>
                              </div>
                            </div>
                          );
                        })}
                      </div>
                    ) : (
                      <div style={{ padding: '20px', textAlign: 'center', background: 'var(--panel-bg, #ffffff)', borderRadius: '8px', border: '1px dashed var(--border-color, #d0d7de)', color: 'var(--text-secondary, #57606a)', fontSize: '0.84rem' }}>
                        Chưa có file đầu vào nào. Nhấn <b>"➕ Tải lên file"</b> để bổ sung tài liệu phục vụ thực thi.
                      </div>
                    )}
                  </div>

                  {/* 1.2 Văn bản đầu vào */}
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', marginTop: '6px' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <span style={{ fontSize: '0.85rem', fontWeight: 700, color: 'var(--text-primary, #24292f)' }}>
                        📝 Văn bản chỉ dẫn / Dữ liệu đầu vào:
                      </span>
                      {!isRunning && (
                        <button
                          type="button"
                          onClick={() => setIsEditingInputText(!isEditingInputText)}
                          style={{
                            padding: '4px 10px',
                            borderRadius: '6px',
                            border: '1px solid var(--border-color, #d0d7de)',
                            background: 'var(--panel-bg, #ffffff)',
                            color: '#0969da',
                            fontSize: '0.8rem',
                            fontWeight: 600,
                            cursor: 'pointer'
                          }}
                        >
                          {isEditingInputText ? '👁️ Xem render Markdown' : '✏️ Chỉnh sửa văn bản'}
                        </button>
                      )}
                    </div>

                    {isEditingInputText && !isRunning ? (
                      <textarea
                        rows={8}
                        value={inputTextContent}
                        onChange={(e) => setInputTextContent(e.target.value)}
                        placeholder="Nhập nội dung văn bản đầu vào..."
                        style={{
                          width: '100%',
                          padding: '12px',
                          borderRadius: '8px',
                          border: '1px solid var(--accent-color, #0969da)',
                          background: 'var(--bg-color, #ffffff)',
                          color: 'var(--text-primary, #24292f)',
                          fontSize: '0.88rem',
                          fontFamily: 'monospace',
                          lineHeight: 1.5,
                          boxSizing: 'border-box'
                        }}
                      />
                    ) : (
                      <div style={{
                        padding: '14px',
                        borderRadius: '8px',
                        background: 'var(--panel-bg, #ffffff)',
                        border: '1px solid var(--border-color, #d0d7de)',
                        minHeight: '120px',
                        maxHeight: '260px',
                        overflowY: 'auto'
                      }}>
                        {inputTextContent ? (
                          <div className="markdown-body" style={{ fontSize: '0.88rem' }}>
                            <ReactMarkdown remarkPlugins={[remarkGfm, remarkMath]} rehypePlugins={[rehypeKatex]}>
                              {inputTextContent}
                            </ReactMarkdown>
                          </div>
                        ) : (
                          <span style={{ color: 'var(--text-secondary, #57606a)', fontStyle: 'italic', fontSize: '0.84rem' }}>
                            (Chưa có nội dung văn bản đầu vào)
                          </span>
                        )}
                      </div>
                    )}
                  </div>
                </div>
              )}

              {/* TAB 2: CHI TIẾT (DETAIL) */}
              {activeTab === 'detail' && (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '18px' }}>
                  {/* Title & Description */}
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                    {isEditingText && !isRunning ? (
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                        <input
                          type="text"
                          value={draftTitle}
                          onChange={(e) => setDraftTitle(e.target.value)}
                          style={{
                            fontSize: '1.1rem',
                            fontWeight: 700,
                            padding: '8px 12px',
                            borderRadius: '6px',
                            border: '1px solid var(--accent-color, #0969da)',
                            background: 'var(--bg-color, #ffffff)',
                            color: 'var(--text-primary, #24292f)',
                            outline: 'none',
                          }}
                          placeholder="Tiêu đề task..."
                        />
                        <textarea
                          value={draftDescription}
                          onChange={(e) => setDraftDescription(e.target.value)}
                          rows={3}
                          style={{
                            fontSize: '0.88rem',
                            padding: '8px 12px',
                            borderRadius: '6px',
                            border: '1px solid var(--border-color, #d0d7de)',
                            background: 'var(--bg-color, #ffffff)',
                            color: 'var(--text-primary, #24292f)',
                            outline: 'none',
                            resize: 'vertical',
                          }}
                          placeholder="Mô tả công việc..."
                        />
                        <div style={{ display: 'flex', gap: '8px', justifyContent: 'flex-end' }}>
                          <button
                            type="button"
                            onClick={() => {
                              setDraftTitle(confirmedTitle);
                              setDraftDescription(confirmedDescription);
                              setIsEditingText(false);
                            }}
                            style={{
                              padding: '4px 12px',
                              fontSize: '0.8rem',
                              borderRadius: '4px',
                              border: '1px solid var(--border-color, #d0d7de)',
                              background: 'var(--panel-bg, #ffffff)',
                              color: 'var(--text-secondary, #57606a)',
                              cursor: 'pointer',
                            }}
                          >
                            Hủy
                          </button>
                          <button
                            type="button"
                            onClick={() => {
                              setConfirmedTitle(draftTitle);
                              setConfirmedDescription(draftDescription);
                              setIsEditingText(false);
                            }}
                            style={{
                              padding: '4px 12px',
                              fontSize: '0.8rem',
                              borderRadius: '4px',
                              border: 'none',
                              background: 'var(--accent-color, #0969da)',
                              color: '#fff',
                              fontWeight: 600,
                              cursor: 'pointer',
                            }}
                          >
                            Lưu
                          </button>
                        </div>
                      </div>
                    ) : (
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                        <div>
                          <h2 style={{ margin: 0, fontSize: '1.2rem', fontWeight: 700, color: 'var(--text-primary, #24292f)' }}>
                            {confirmedTitle}
                          </h2>
                          <p style={{ margin: '6px 0 0 0', fontSize: '0.88rem', color: 'var(--text-secondary, #57606a)', whiteSpace: 'pre-wrap' }}>
                            {confirmedDescription || '(Chưa có mô tả công việc)'}
                          </p>
                        </div>
                        {!isRunning && (
                          <button
                            type="button"
                            onClick={() => {
                              setDraftTitle(confirmedTitle);
                              setDraftDescription(confirmedDescription);
                              setIsEditingText(true);
                            }}
                            style={{
                              padding: '4px 10px',
                              fontSize: '0.78rem',
                              borderRadius: '6px',
                              border: '1px solid var(--border-color, #d0d7de)',
                              background: 'var(--panel-bg, #ffffff)',
                              color: 'var(--text-primary, #24292f)',
                              cursor: 'pointer',
                              display: 'flex',
                              alignItems: 'center',
                              gap: '4px',
                              flexShrink: 0,
                            }}
                          >
                            ✏️ Sửa
                          </button>
                        )}
                      </div>
                    )}
                  </div>

                  {/* Autopilot Switch */}
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '12px 16px', borderRadius: '8px', background: 'var(--header-bg, #f6f8fa)', border: '1px solid var(--border-color, #d0d7de)' }}>
                    <div>
                      <div style={{ fontSize: '0.88rem', fontWeight: 600, color: 'var(--text-primary, #24292f)' }}>🤖 Chế độ Autopilot</div>
                      <div style={{ fontSize: '0.76rem', color: 'var(--text-secondary, #57606a)', marginTop: '2px' }}>Tự động trigger Agent thực thi khi task ở trạng thái Ready</div>
                    </div>
                    <button
                      disabled={isRunning}
                      onClick={() => setDraftAutopilot(!draftAutopilot)}
                      style={{
                        width: '54px',
                        height: '26px',
                        borderRadius: '20px',
                        border: 'none',
                        background: draftAutopilot ? 'var(--accent-color, #0969da)' : 'rgba(128,128,128,0.2)',
                        color: draftAutopilot ? '#fff' : 'var(--text-primary, #24292f)',
                        fontWeight: 600,
                        fontSize: '0.8rem',
                        cursor: isRunning ? 'not-allowed' : 'pointer',
                        transition: 'all 0.2s',
                      }}
                    >
                      {draftAutopilot ? 'ON' : 'OFF'}
                    </button>
                  </div>

                  {/* Phân công thực thi */}
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '12px', padding: '16px', borderRadius: '8px', background: 'var(--header-bg, #f6f8fa)', border: '1px solid var(--border-color, #d0d7de)' }}>
                    <div style={{ fontSize: '0.86rem', fontWeight: 700, color: 'var(--text-primary, #24292f)' }}>
                      ⚙️ Lựa chọn thực thi (Nhân sự / Agent / Workflow):
                    </div>
                    
                    <div style={{ display: 'flex', gap: '18px', alignItems: 'center', flexWrap: 'wrap' }}>
                      {/* Option 1: Auto */}
                      <label style={{ display: 'flex', alignItems: 'center', gap: '6px', cursor: isRunning ? 'default' : 'pointer', fontSize: '0.86rem', color: 'var(--text-primary, #24292f)' }}>
                        <input
                          type="radio"
                          disabled={isRunning}
                          name={`assign_mode_${task.id}`}
                          checked={draftAssignMode === 'auto'}
                          onChange={() => {
                            setDraftAssignMode('auto');
                            setDraftAssignedAgent(null);
                          }}
                          style={{ accentColor: 'var(--accent-color, #0969da)' }}
                        />
                        <span>⚡ <strong>Tự động</strong></span>
                      </label>

                      {/* Option 2: Human */}
                      <label style={{ display: 'flex', alignItems: 'center', gap: '6px', cursor: isRunning ? 'default' : 'pointer', fontSize: '0.86rem', color: 'var(--text-primary, #24292f)' }}>
                        <input
                          type="radio"
                          disabled={isRunning}
                          name={`assign_mode_${task.id}`}
                          checked={draftAssignMode === 'human'}
                          onChange={() => {
                            setDraftAssignMode('human');
                            const selectedHuman = humanEmployees.find((h) => h.id === draftHumanAssignee) || humanEmployees[0];
                            if (selectedHuman) {
                              setDraftHumanAssignee(selectedHuman.id);
                              setDraftAssignedAgent(selectedHuman.name);
                            }
                          }}
                          style={{ accentColor: 'var(--accent-color, #0969da)' }}
                        />
                        <span>🧑‍💼 <strong>Nhân sự (Human)</strong></span>
                      </label>

                      {/* Option 3: Agent */}
                      <label style={{ display: 'flex', alignItems: 'center', gap: '6px', cursor: isRunning ? 'default' : 'pointer', fontSize: '0.86rem', color: 'var(--text-primary, #24292f)' }}>
                        <input
                          type="radio"
                          disabled={isRunning}
                          name={`assign_mode_${task.id}`}
                          checked={draftAssignMode === 'agent'}
                          onChange={() => {
                            setDraftAssignMode('agent');
                            const defaultAgent = agents.length > 0 ? agents[0].name : '';
                            setDraftAssignedAgent(defaultAgent);
                          }}
                          style={{ accentColor: 'var(--accent-color, #0969da)' }}
                        />
                        <span>🤖 <strong>Agent Chuyên Hóa</strong></span>
                      </label>

                      {/* Option 4: Workflow */}
                      <label style={{ display: 'flex', alignItems: 'center', gap: '6px', cursor: isRunning ? 'default' : 'pointer', fontSize: '0.86rem', color: 'var(--text-primary, #24292f)' }}>
                        <input
                          type="radio"
                          disabled={isRunning}
                          name={`assign_mode_${task.id}`}
                          checked={draftAssignMode === 'workflow'}
                          onChange={() => {
                            setDraftAssignMode('workflow');
                            const defaultWf = workflows.length > 0 ? workflows[0].crew_id : '';
                            setDraftAssignedAgent(defaultWf ? `workflow:${defaultWf}` : '');
                          }}
                          style={{ accentColor: 'var(--accent-color, #0969da)' }}
                        />
                        <span>🔄 <strong>Workflow</strong></span>
                      </label>
                    </div>

                    {/* Human Dropdown */}
                    {draftAssignMode === 'human' && (
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '4px', paddingTop: '4px' }}>
                        <label style={{ fontSize: '0.78rem', color: 'var(--text-secondary, #57606a)', fontWeight: 600 }}>
                          Chọn vị trí / nhân sự Human trong Orgchart:
                        </label>
                        <select
                          disabled={isRunning}
                          value={draftHumanAssignee}
                          onChange={(e) => {
                            setDraftHumanAssignee(e.target.value);
                            const matched = humanEmployees.find((h) => h.id === e.target.value);
                            setDraftAssignedAgent(matched ? matched.name : e.target.value);
                          }}
                          style={{ width: '100%', padding: '8px 12px', borderRadius: '6px', border: '1px solid var(--border-color, #d0d7de)', background: 'var(--panel-bg, #ffffff)', color: 'var(--text-primary, #24292f)', fontSize: '0.85rem' }}
                        >
                          {humanEmployees.length === 0 ? (
                            <option value="emp_human">👤 Founder / User (You) (Founder & Chief Executive)</option>
                          ) : (
                            humanEmployees.map((h) => (
                              <option key={h.id} value={h.id}>
                                {h.avatar || '👤'} {h.name} — {h.role_title} ({h.department || 'Management'})
                              </option>
                            ))
                          )}
                        </select>
                      </div>
                    )}

                    {/* Agent Dropdown */}
                    {draftAssignMode === 'agent' && (
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '4px', paddingTop: '4px' }}>
                        <label style={{ fontSize: '0.78rem', color: 'var(--text-secondary, #57606a)', fontWeight: 600 }}>
                          Chọn Agent Profile trong danh sách:
                        </label>
                        <select
                          disabled={isRunning}
                          value={
                            agents.find(a => a.name.toLowerCase() === (draftAssignedAgent || '').toLowerCase() || (a.id && a.id.toLowerCase() === (draftAssignedAgent || '').toLowerCase()))?.name || draftAssignedAgent || ''
                          }
                          onChange={(e) => setDraftAssignedAgent(e.target.value)}
                          style={{ width: '100%', padding: '8px 12px', borderRadius: '6px', border: '1px solid var(--border-color, #d0d7de)', background: 'var(--panel-bg, #ffffff)', color: 'var(--text-primary, #24292f)', fontSize: '0.85rem' }}
                        >
                          <option value="">-- Chọn Agent Profile --</option>
                          {agents.map((a) => (
                            <option key={a.id || a.name} value={a.name}>
                              🤖 {a.name}
                            </option>
                          ))}
                        </select>
                      </div>
                    )}

                    {/* Workflow Dropdown */}
                    {draftAssignMode === 'workflow' && (
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '4px', paddingTop: '4px' }}>
                        <label style={{ fontSize: '0.78rem', color: 'var(--text-secondary, #57606a)', fontWeight: 600 }}>
                          Chọn Workflow trong danh sách:
                        </label>
                        <select
                          disabled={isRunning}
                          value={draftAssignedAgent ? draftAssignedAgent.replace('workflow:', '') : ''}
                          onChange={(e) => {
                            if (e.target.value) {
                              setDraftAssignedAgent(`workflow:${e.target.value}`);
                            }
                          }}
                          style={{ width: '100%', padding: '8px 12px', borderRadius: '6px', border: '1px solid var(--border-color, #d0d7de)', background: 'var(--panel-bg, #ffffff)', color: 'var(--text-primary, #24292f)', fontSize: '0.85rem' }}
                        >
                          <option value="">-- Chọn Workflow --</option>
                          {workflows.map((wf) => (
                            <option key={wf.crew_id} value={wf.crew_id}>
                              {wf.name} ({wf.crew_id})
                            </option>
                          ))}
                        </select>
                      </div>
                    )}
                  </div>

                  {/* Checklist */}
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <span style={{ fontSize: '0.88rem', fontWeight: 700, color: 'var(--text-primary, #24292f)' }}>📋 Checklist Công Việc</span>
                      {!isRunning && (
                        <button
                          onClick={handleDecomposeLocal}
                          disabled={decomposing}
                          style={{ padding: '4px 12px', borderRadius: '6px', border: 'none', background: 'rgba(9,105,218,0.1)', color: 'var(--accent-color, #0969da)', fontWeight: 600, fontSize: '0.8rem', cursor: 'pointer' }}
                        >
                          {decomposing ? 'Đang phân rã...' : '🪄 Phân rã tự động via AI'}
                        </button>
                      )}
                    </div>

                    {draftChecklist.length > 0 ? (
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                        {draftChecklist.map((item, idx) => (
                          <label key={idx} style={{ display: 'flex', alignItems: 'center', gap: '10px', padding: '6px 10px', borderRadius: '6px', background: 'var(--header-bg, #f6f8fa)', cursor: isRunning ? 'default' : 'pointer', fontSize: '0.85rem', color: item.done ? 'var(--text-secondary, #57606a)' : 'var(--text-primary, #24292f)', textDecoration: item.done ? 'line-through' : 'none' }}>
                            <input type="checkbox" disabled={isRunning} checked={item.done} onChange={() => handleToggleChecklistLocal(idx)} />
                            {item.text}
                          </label>
                        ))}
                      </div>
                    ) : (
                      <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary, #57606a)', fontStyle: 'italic' }}>Chưa có checklist. Click "Phân rã tự động via AI" để sinh công việc nhỏ.</div>
                    )}
                  </div>
                </div>
              )}              {/* TAB 3: ĐẦU RA / TIẾN ĐỘ LIVE / HIỆU CHỈNH & HAND-OFF */}
              {activeTab === 'output' && (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '16px', flex: 1 }}>
                  
                  {/* CASE A: AGENT TASK RUNNING - LIVE LOGS & THOUGHT STREAM (READ-ONLY) */}
                  {isRunning && draftAssignMode !== 'human' ? (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '14px', flex: 1 }}>
                      <div style={{ padding: '12px 16px', borderRadius: '8px', background: 'rgba(9, 105, 218, 0.08)', border: '1px solid rgba(9, 105, 218, 0.2)', display: 'flex', alignItems: 'center', gap: '10px' }}>
                        <div style={{ width: '12px', height: '12px', borderRadius: '50%', background: '#0969da', animation: 'pulse 1.5s infinite' }} />
                        <div>
                          <strong style={{ fontSize: '0.88rem', color: '#0969da' }}>Agent Task đang trong tiến trình RUNNING</strong>
                          <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary, #57606a)' }}>
                            AI Agent đang xử lý và sinh tài liệu. Cấu hình được khóa Read-only. Muốn chỉnh sửa, vui lòng bấm nút <b>"Dừng & Quay lại sửa"</b> ở góc dưới.
                          </div>
                        </div>
                      </div>

                      <div style={{ flex: 1, minHeight: '260px', background: '#0d1117', color: '#58a6ff', borderRadius: '10px', padding: '16px', fontFamily: 'monospace', fontSize: '0.84rem', overflowY: 'auto' }}>
                        <div style={{ color: '#8b949e', marginBottom: '8px' }}>--- NHẬT KÝ THỰC THI (LIVE AGENT THOUGHT & ACTIVITIES) ---</div>
                        {activities.length === 0 ? (
                          <div style={{ color: '#8b949e', fontStyle: 'italic' }}>Agent đang xử lý các bước logic và truy vấn dữ liệu...</div>
                        ) : (
                          activities.map((act) => (
                            <div key={act.id} style={{ marginBottom: '8px' }}>
                              <span style={{ color: '#7ee787' }}>[{act.created_at}] {act.author_name}:</span> {act.content}
                            </div>
                          ))
                        )}
                      </div>
                    </div>
                  ) : (
                    /* CASE B: TODO/READY, DONE, HOẶC HUMAN TASK ĐANG RUNNING */
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '16px', flex: 1 }}>
                      {isRunning && draftAssignMode === 'human' && (
                        <div style={{ padding: '10px 14px', borderRadius: '8px', background: 'rgba(46, 160, 67, 0.1)', border: '1px solid rgba(46, 160, 67, 0.3)', display: 'flex', alignItems: 'center', gap: '10px' }}>
                          <span style={{ fontSize: '1.2rem' }}>🧑‍💻</span>
                          <div>
                            <strong style={{ fontSize: '0.86rem', color: '#2ea043' }}>Human Task đang trong tiến trình Thực Hiện (RUNNING)</strong>
                            <div style={{ fontSize: '0.76rem', color: 'var(--text-secondary, #57606a)' }}>
                              Bạn đang trực tiếp xử lý task này. Hãy hiệu đính Markdown hoặc bổ sung file đầu ra, sau đó nhấn <b>"🚀 Hoàn tất & Hand-off"</b>.
                            </div>
                          </div>
                        </div>
                      )}

                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid var(--border-color, #d0d7de)', paddingBottom: '10px' }}>
                        <div>
                          <h4 style={{ margin: 0, fontSize: '1.05rem', fontWeight: 700, color: 'var(--text-primary, #24292f)' }}>
                            {isDone || (isRunning && draftAssignMode === 'human') ? '✏️ Hiệu Chỉnh Kết Quả & Hand-off' : '📤 Kết Quả / Bản Nháp Đầu Ra'}
                          </h4>
                          <span style={{ fontSize: '0.78rem', color: 'var(--text-secondary, #57606a)' }}>
                            {isDone || (isRunning && draftAssignMode === 'human')
                              ? 'Xem trước và chỉnh sửa file hoặc văn bản kết quả trước khi bấm Hand-off sang bước tiếp theo.'
                              : draftAssignMode === 'human'
                              ? 'Với Human Task, đầu ra mặc định kế thừa từ đầu vào. Bạn có thể soạn trước hoặc thêm files.'
                              : 'Với Agent Task, đầu ra sẽ được sinh tự động sau khi Agent chạy xong.'}
                          </span>
                        </div>

                        {/* Mode Switcher Files vs Text */}
                        <div style={{ display: 'flex', background: 'rgba(0,0,0,0.06)', borderRadius: '8px', padding: '3px', border: '1px solid var(--border-color, #d0d7de)' }}>
                          <button
                            type="button"
                            onClick={() => setDeliverableMode('files')}
                            style={{
                              padding: '4px 10px',
                              borderRadius: '6px',
                              border: 'none',
                              background: deliverableMode === 'files' ? 'var(--panel-bg, #ffffff)' : 'transparent',
                              color: deliverableMode === 'files' ? 'var(--accent-color, #0969da)' : 'var(--text-secondary, #57606a)',
                              fontWeight: 600,
                              fontSize: '0.78rem',
                              cursor: 'pointer',
                              boxShadow: deliverableMode === 'files' ? '0 1px 3px rgba(0,0,0,0.1)' : 'none',
                            }}
                          >
                            📁 Danh Sách Files ({outputFilesList.length})
                          </button>
                          <button
                            type="button"
                            onClick={() => setDeliverableMode('text')}
                            style={{
                              padding: '4px 10px',
                              borderRadius: '6px',
                              border: 'none',
                              background: deliverableMode === 'text' ? 'var(--panel-bg, #ffffff)' : 'transparent',
                              color: deliverableMode === 'text' ? 'var(--accent-color, #0969da)' : 'var(--text-secondary, #57606a)',
                              fontWeight: 600,
                              fontSize: '0.78rem',
                              cursor: 'pointer',
                              boxShadow: deliverableMode === 'text' ? '0 1px 3px rgba(0,0,0,0.1)' : 'none',
                            }}
                          >
                            📄 Dạng Văn Bản
                          </button>
                        </div>
                      </div>

                      {/* Nếu là Agent Task và chưa DONE (và không phải human đang running) */}
                      {!isDone && !isRunning && draftAssignMode !== 'human' ? (
                        <div style={{
                          padding: '40px 24px',
                          textAlign: 'center',
                          background: 'var(--panel-bg, #ffffff)',
                          borderRadius: '12px',
                          border: '1px dashed var(--border-color, #d0d7de)',
                          display: 'flex',
                          flexDirection: 'column',
                          alignItems: 'center',
                          gap: '12px',
                          margin: 'auto 0'
                        }}>
                          <span style={{ fontSize: '2.5rem' }}>🤖</span>
                          <div style={{ fontWeight: 700, fontSize: '1.05rem', color: 'var(--text-primary, #24292f)' }}>
                            Chưa có kết quả đầu ra
                          </div>
                          <p style={{ margin: 0, maxWidth: '440px', fontSize: '0.86rem', color: 'var(--text-secondary, #57606a)', lineHeight: 1.5 }}>
                            Nhiệm vụ này do <b>{task.assigned_agent || 'AI Agent'}</b> phụ trách. Kết quả (văn bản & files) sẽ được Agent tự động sinh ra sau khi nhấn nút <b>"Run / Bắt đầu"</b> và hoàn tất.
                          </p>
                        </div>
                      ) : (
                        /* Trường hợp: Human Task (chưa DONE hoặc đang RUNNING) HOẶC bất kỳ Task nào đã DONE */
                        <>
                          {deliverableMode === 'files' ? (
                            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '8px' }}>
                                <span style={{ fontSize: '0.84rem', color: 'var(--text-secondary, #57606a)', fontWeight: 600 }}>
                                  Nhấp vào file để <b>Mở Trình Soạn Thảo & Hiệu Đính Markdown</b>:
                                </span>
                                <div style={{ display: 'flex', gap: '6px', alignItems: 'center' }}>
                                  {(draftAssignMode === 'human' || isDone) && (
                                    <button
                                      type="button"
                                      onClick={handleResetOutputsFromInputs}
                                      title="Khôi phục lại toàn bộ file đầu ra theo bản gốc từ đầu vào"
                                      style={{
                                        padding: '4px 10px',
                                        borderRadius: '6px',
                                        border: '1px solid var(--border-color, #d0d7de)',
                                        background: 'var(--panel-bg, #ffffff)',
                                        color: '#cf222e',
                                        fontWeight: 600,
                                        fontSize: '0.78rem',
                                        cursor: 'pointer',
                                        display: 'inline-flex',
                                        alignItems: 'center',
                                        gap: '4px'
                                      }}
                                    >
                                      🔄 Khôi phục bản gốc
                                    </button>
                                  )}
                                  <input
                                    type="file"
                                    id={`upload-output-${task.id}`}
                                    style={{ display: 'none' }}
                                    onChange={(e) => handleFileUploadDirect(e, 'output')}
                                  />
                                  <label
                                    htmlFor={`upload-output-${task.id}`}
                                    style={{
                                      padding: '4px 10px',
                                      borderRadius: '6px',
                                      border: '1px solid var(--border-color, #d0d7de)',
                                      background: 'var(--panel-bg, #ffffff)',
                                      color: 'var(--accent-color, #0969da)',
                                      fontWeight: 600,
                                      fontSize: '0.78rem',
                                      cursor: 'pointer',
                                      display: 'inline-flex',
                                      alignItems: 'center',
                                      gap: '4px'
                                    }}
                                  >
                                    ➕ Bổ sung file
                                  </label>
                                  <button
                                    type="button"
                                    onClick={() => setCreateFileModal({ open: true, target: 'output', fileName: '', content: '', loading: false })}
                                    style={{
                                      padding: '4px 10px',
                                      borderRadius: '6px',
                                      border: '1px solid var(--border-color, #d0d7de)',
                                      background: 'var(--panel-bg, #ffffff)',
                                      color: 'var(--text-primary, #24292f)',
                                      fontWeight: 600,
                                      fontSize: '0.78rem',
                                      cursor: 'pointer',
                                      display: 'inline-flex',
                                      alignItems: 'center',
                                      gap: '4px'
                                    }}
                                  >
                                    📝 Tạo file mới
                                  </button>
                                </div>
                              </div>

                              {outputFilesList.length > 0 ? (
                                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))', gap: '12px' }}>
                                  {outputFilesList.map((file) => (
                                    <div
                                      key={file.path}
                                      onClick={() => handleOpenFile(file.path)}
                                      style={{
                                        padding: '12px 14px',
                                        background: 'var(--panel-bg, #ffffff)',
                                        border: '1px solid var(--border-color, #d0d7de)',
                                        borderRadius: '8px',
                                        cursor: 'pointer',
                                        display: 'flex',
                                        flexDirection: 'column',
                                        gap: '6px',
                                        transition: 'all 0.15s ease',
                                        position: 'relative'
                                      }}
                                      onMouseOver={(e) => {
                                        e.currentTarget.style.borderColor = '#0969da';
                                        e.currentTarget.style.transform = 'translateY(-1px)';
                                      }}
                                      onMouseOut={(e) => {
                                        e.currentTarget.style.borderColor = 'var(--border-color, #d0d7de)';
                                        e.currentTarget.style.transform = 'none';
                                      }}
                                    >
                                      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                                        <span style={{ fontWeight: 700, fontSize: '0.86rem', color: 'var(--text-primary, #24292f)', fontFamily: 'monospace', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', maxWidth: '190px' }}>
                                          📄 {file.name}
                                        </span>
                                        <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                                          {file.size_bytes > 0 && (
                                            <span style={{ fontSize: '0.72rem', color: 'var(--text-secondary, #57606a)' }}>
                                              {formatBytes(file.size_bytes)}
                                            </span>
                                          )}
                                          {!isRunning && (
                                            <button
                                              type="button"
                                              onClick={(e) => handleDeleteArtifact(e, file.path, 'output')}
                                              title="Gỡ bỏ file này khỏi đầu ra"
                                              style={{
                                                background: 'transparent',
                                                border: 'none',
                                                cursor: 'pointer',
                                                fontSize: '0.8rem',
                                                padding: '0 2px',
                                                color: '#cf222e'
                                              }}
                                            >
                                              🗑️
                                            </button>
                                          )}
                                        </div>
                                      </div>
                                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                        <span style={{
                                          fontSize: '0.68rem',
                                          fontWeight: 600,
                                          padding: '1px 6px',
                                          borderRadius: '4px',
                                          background: file.inherited ? 'rgba(9, 105, 218, 0.1)' : 'rgba(46, 160, 67, 0.1)',
                                          color: file.inherited ? '#0969da' : '#2ea043'
                                        }}>
                                          {file.inherited ? '⚡ Kế thừa từ đầu vào' : '📎 File đầu ra'}
                                        </span>
                                        <span style={{ fontSize: '0.74rem', color: 'var(--accent-color, #0969da)', fontWeight: 600 }}>
                                          ✏️ Xem & sửa →
                                        </span>
                                      </div>
                                    </div>
                                  ))}
                                </div>
                              ) : (
                                <div style={{ padding: '30px', textAlign: 'center', background: 'var(--panel-bg, #ffffff)', borderRadius: '8px', border: '1px dashed var(--border-color, #d0d7de)', color: 'var(--text-secondary, #57606a)', fontSize: '0.84rem' }}>
                                  Chưa có file kết quả. Bạn có thể nhấn <b>"➕ Bổ sung file"</b> hoặc chuyển sang tab <b>"Dạng Văn Bản"</b> để soạn thảo.
                                </div>
                              )}
                            </div>
                          ) : (
                            /* VIEW 2: TEXT / MARKDOWN */
                            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', flex: 1 }}>
                              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                <span style={{ fontSize: '0.84rem', color: 'var(--text-secondary, #57606a)', fontWeight: 600 }}>
                                  {isEditingOutputText ? '✏️ Soạn thảo kết quả Markdown:' : '👁️ Xem trước Markdown rendered:'}
                                </span>
                                <button
                                  type="button"
                                  onClick={() => setIsEditingOutputText(!isEditingOutputText)}
                                  style={{
                                    padding: '4px 10px',
                                    borderRadius: '6px',
                                    border: '1px solid var(--border-color, #d0d7de)',
                                    background: 'var(--panel-bg, #ffffff)',
                                    color: '#0969da',
                                    fontSize: '0.8rem',
                                    fontWeight: 600,
                                    cursor: 'pointer'
                                  }}
                                >
                                  {isEditingOutputText ? '👁️ Xem Trước' : '✏️ Chỉnh Sửa Trực Tiếp'}
                                </button>
                              </div>

                              {isEditingOutputText ? (
                                <textarea
                                  rows={10}
                                  value={refinedOutputContent}
                                  onChange={(e) => setRefinedOutputContent(e.target.value)}
                                  placeholder="Nhập hoặc chỉnh sửa nội dung kết quả..."
                                  style={{
                                    width: '100%',
                                    padding: '12px',
                                    fontFamily: 'monospace',
                                    fontSize: '0.88rem',
                                    lineHeight: 1.5,
                                    background: 'var(--bg-color, #ffffff)',
                                    border: '1px solid var(--accent-color, #0969da)',
                                    borderRadius: '8px',
                                    color: 'var(--text-primary, #24292f)',
                                    resize: 'vertical',
                                    outline: 'none',
                                    boxSizing: 'border-box'
                                  }}
                                />
                              ) : (
                                <div
                                  onClick={() => setIsEditingOutputText(true)}
                                  style={{
                                    minHeight: '160px',
                                    maxHeight: '280px',
                                    overflowY: 'auto',
                                    padding: '14px',
                                    background: 'var(--panel-bg, #ffffff)',
                                    border: '1px solid var(--border-color, #d0d7de)',
                                    borderRadius: '8px',
                                    cursor: 'text'
                                  }}
                                >
                                  {refinedOutputContent ? (
                                    <div className="markdown-body" style={{ fontSize: '0.88rem' }}>
                                      <ReactMarkdown remarkPlugins={[remarkGfm, remarkMath]} rehypePlugins={[rehypeKatex]}>
                                        {refinedOutputContent}
                                      </ReactMarkdown>
                                    </div>
                                  ) : (
                                    <span style={{ color: 'var(--text-secondary, #57606a)', fontStyle: 'italic', fontSize: '0.84rem' }}>
                                      (Chưa có nội dung văn bản kết quả. Nhấp vào đây để soạn thảo)
                                    </span>
                                  )}
                                </div>
                              )}
                            </div>
                          )}

                          {/* Hand-off Notes (Chỉ hiển thị khi đã DONE hoặc Human đang hoàn tất) */}
                          {(isDone || (isRunning && draftAssignMode === 'human')) && (
                            <div style={{ background: 'rgba(9, 105, 218, 0.04)', padding: '12px 14px', borderRadius: '8px', border: '1px solid rgba(9, 105, 218, 0.2)', display: 'flex', flexDirection: 'column', gap: '6px' }}>
                              <label style={{ fontSize: '0.82rem', fontWeight: 700, color: '#0969da' }}>
                                📌 Ghi chú bàn giao (Hand-off Notes cho bước kế tiếp):
                              </label>
                              <input
                                type="text"
                                value={handOffNotes}
                                onChange={(e) => setHandOffNotes(e.target.value)}
                                placeholder="VD: Đã chỉnh sửa Section 3 và kiểm thử xong, chuyển sang bước tiếp theo..."
                                style={{
                                  width: '100%',
                                  padding: '8px 12px',
                                  fontSize: '0.86rem',
                                  background: 'var(--bg-color, #ffffff)',
                                  border: '1px solid var(--border-color, #d0d7de)',
                                  borderRadius: '6px',
                                  color: 'var(--text-primary, #24292f)',
                                  boxSizing: 'border-box'
                                }}
                              />
                            </div>
                          )}
                        </>
                      )}
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>

          {/* Feedback banner */}
          {actionStatusMsg && (
            <div style={{
              padding: '8px 20px',
              fontSize: '0.82rem',
              fontWeight: 600,
              background: actionStatusMsg.startsWith('✅') ? 'rgba(46, 160, 67, 0.1)' : 'rgba(207, 34, 46, 0.1)',
              color: actionStatusMsg.startsWith('✅') ? '#2ea043' : '#cf222e',
              borderTop: '1px solid var(--border-color, #d0d7de)'
            }}>
              {actionStatusMsg}
            </div>
          )}

          {/* Modal Footer with Actions depending on State */}
          <div style={{
            padding: '14px 24px',
            borderTop: '1px solid var(--border-color, #d0d7de)',
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            background: 'var(--header-bg, #f6f8fa)',
            flexShrink: 0
          }}>
            <div>
              {onOpenWorkspace && (
                <button
                  type="button"
                  onClick={() => {
                    onClose();
                    onOpenWorkspace(task.id);
                  }}
                  style={{
                    padding: '6px 12px',
                    borderRadius: '6px',
                    border: '1px solid var(--border-color, #d0d7de)',
                    background: 'var(--panel-bg, #ffffff)',
                    color: 'var(--text-secondary, #57606a)',
                    fontSize: '0.8rem',
                    cursor: 'pointer',
                  }}
                >
                  🛠️ Mở Drawer Chi Tiết
                </button>
              )}
            </div>

            {/* State-specific Action Buttons */}
            <div style={{ display: 'flex', gap: '10px' }}>
              {isRunning ? (
                /* RUNNING STATE ACTIONS */
                draftAssignMode === 'human' ? (
                  /* HUMAN TASK IN RUNNING: Allow Save, Pause (to Ready), and Complete & Hand-off */
                  <>
                    <button
                      onClick={onClose}
                      disabled={savingAll}
                      style={{
                        padding: '8px 18px',
                        borderRadius: '8px',
                        border: '1px solid var(--border-color, #d0d7de)',
                        background: 'var(--panel-bg, #ffffff)',
                        color: 'var(--text-primary, #24292f)',
                        fontWeight: 600,
                        fontSize: '0.86rem',
                        cursor: 'pointer',
                      }}
                    >
                      Đóng (Để làm sau)
                    </button>
                    <button
                      onClick={() => handleSaveAllChanges(false)}
                      disabled={savingAll}
                      style={{
                        padding: '8px 16px',
                        borderRadius: '8px',
                        border: '1px solid var(--border-color, #d0d7de)',
                        background: 'var(--panel-bg, #ffffff)',
                        color: 'var(--text-primary, #24292f)',
                        fontWeight: 600,
                        fontSize: '0.86rem',
                        cursor: savingAll ? 'wait' : 'pointer',
                      }}
                    >
                      {savingAll ? 'Đang lưu...' : '💾 Lưu Thay Đổi'}
                    </button>
                    <button
                      onClick={handleAbortTask}
                      disabled={savingAll}
                      style={{
                        padding: '8px 16px',
                        borderRadius: '8px',
                        border: '1px solid var(--border-color, #d0d7de)',
                        background: 'var(--panel-bg, #ffffff)',
                        color: '#d97706',
                        fontWeight: 600,
                        fontSize: '0.86rem',
                        cursor: savingAll ? 'wait' : 'pointer',
                      }}
                    >
                      ⏸️ Tạm dừng (Về READY)
                    </button>
                    <button
                      onClick={handleHandOffTask}
                      disabled={savingAll}
                      style={{
                        padding: '8px 22px',
                        borderRadius: '8px',
                        border: 'none',
                        background: '#2ea043',
                        color: '#fff',
                        fontWeight: 600,
                        fontSize: '0.88rem',
                        cursor: savingAll ? 'wait' : 'pointer',
                        boxShadow: '0 2px 6px rgba(46, 160, 67, 0.3)',
                      }}
                    >
                      🚀 Hoàn tất & Hand-off
                    </button>
                  </>
                ) : (
                  /* AGENT TASK IN RUNNING */
                  <>
                    <button
                      onClick={onClose}
                      style={{
                        padding: '8px 18px',
                        borderRadius: '8px',
                        border: '1px solid var(--border-color, #d0d7de)',
                        background: 'var(--panel-bg, #ffffff)',
                        color: 'var(--text-primary, #24292f)',
                        fontWeight: 600,
                        fontSize: '0.86rem',
                        cursor: 'pointer',
                      }}
                    >
                      Đóng (Chạy Ngầm)
                    </button>
                    <button
                      onClick={handleAbortTask}
                      disabled={savingAll}
                      style={{
                        padding: '8px 20px',
                        borderRadius: '8px',
                        border: 'none',
                        background: '#cf222e',
                        color: '#ffffff',
                        fontWeight: 600,
                        fontSize: '0.86rem',
                        cursor: savingAll ? 'wait' : 'pointer',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '6px'
                      }}
                    >
                      🛑 Dừng & Quay lại sửa
                    </button>
                  </>
                )
              ) : isDone ? (
                /* DONE STATE ACTIONS */
                <>
                  <button
                    onClick={onClose}
                    disabled={savingAll}
                    style={{
                      padding: '8px 18px',
                      borderRadius: '8px',
                      border: '1px solid var(--border-color, #d0d7de)',
                      background: 'var(--panel-bg, #ffffff)',
                      color: 'var(--text-primary, #24292f)',
                      fontWeight: 600,
                      fontSize: '0.86rem',
                      cursor: 'pointer',
                    }}
                  >
                    Đóng
                  </button>
                  <button
                    onClick={() => handleSaveAllChanges(true)}
                    disabled={savingAll}
                    style={{
                      padding: '8px 16px',
                      borderRadius: '8px',
                      border: '1px solid var(--border-color, #d0d7de)',
                      background: 'var(--panel-bg, #ffffff)',
                      color: 'var(--text-primary, #24292f)',
                      fontWeight: 600,
                      fontSize: '0.86rem',
                      cursor: 'pointer',
                    }}
                  >
                    🔄 Chạy lại (Re-run)
                  </button>
                  <button
                    onClick={handleHandOffTask}
                    disabled={savingAll}
                    style={{
                      padding: '8px 22px',
                      borderRadius: '8px',
                      border: 'none',
                      background: '#2ea043',
                      color: '#fff',
                      fontWeight: 600,
                      fontSize: '0.88rem',
                      cursor: savingAll ? 'wait' : 'pointer',
                      boxShadow: '0 2px 6px rgba(46, 160, 67, 0.3)',
                    }}
                  >
                    🚀 Hand-off & Bàn Giao
                  </button>
                </>
              ) : (
                /* TODO / READY STATE ACTIONS */
                <>
                  <button
                    onClick={onClose}
                    disabled={savingAll}
                    style={{
                      padding: '8px 18px',
                      borderRadius: '8px',
                      border: '1px solid var(--border-color, #d0d7de)',
                      background: 'var(--panel-bg, #ffffff)',
                      color: 'var(--text-primary, #24292f)',
                      fontWeight: 600,
                      fontSize: '0.86rem',
                      cursor: 'pointer',
                    }}
                  >
                    Hủy
                  </button>
                  <button
                    onClick={() => handleSaveAllChanges(false)}
                    disabled={savingAll}
                    style={{
                      padding: '8px 18px',
                      borderRadius: '8px',
                      border: '1px solid var(--border-color, #d0d7de)',
                      background: 'var(--panel-bg, #ffffff)',
                      color: 'var(--text-primary, #24292f)',
                      fontWeight: 600,
                      fontSize: '0.86rem',
                      cursor: savingAll ? 'wait' : 'pointer',
                    }}
                  >
                    {savingAll ? 'Đang lưu...' : 'Lưu Thay Đổi'}
                  </button>

                  {/* HUMAN TASK ACTIONS IN READY/TODO */}
                  {draftAssignMode === 'human' || task.is_human_task || task.assignee_id === 'emp_human' ? (
                    <>
                      <button
                        onClick={() => handleSaveAllChanges(true)}
                        disabled={savingAll}
                        style={{
                          padding: '8px 16px',
                          borderRadius: '8px',
                          border: '1px solid var(--border-color, #d0d7de)',
                          background: 'var(--panel-bg, #ffffff)',
                          color: 'var(--text-primary, #24292f)',
                          fontWeight: 600,
                          fontSize: '0.86rem',
                          cursor: savingAll ? 'wait' : 'pointer',
                        }}
                      >
                        ▶️ Đang Xử Lý (In Progress)
                      </button>
                      <button
                        onClick={handleHandOffTask}
                        disabled={savingAll}
                        style={{
                          padding: '8px 22px',
                          borderRadius: '8px',
                          border: 'none',
                          background: '#2ea043',
                          color: '#fff',
                          fontWeight: 600,
                          fontSize: '0.88rem',
                          cursor: savingAll ? 'wait' : 'pointer',
                          boxShadow: '0 2px 8px rgba(46, 160, 67, 0.3)',
                        }}
                      >
                        🚀 Hoàn Tất & Hand-off
                      </button>
                    </>
                  ) : (
                    /* AI AGENT TASK ACTION */
                    <button
                      onClick={() => handleSaveAllChanges(true)}
                      disabled={savingAll}
                      style={{
                        padding: '8px 24px',
                        borderRadius: '8px',
                        border: 'none',
                        background: 'var(--accent-color, #0969da)',
                        color: '#fff',
                        fontWeight: 600,
                        fontSize: '0.88rem',
                        cursor: savingAll ? 'wait' : 'pointer',
                        boxShadow: '0 2px 8px rgba(9, 105, 218, 0.3)',
                      }}
                    >
                      ▶️ Run / Bắt đầu
                    </button>
                  )}
                </>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Create File Modal Popup */}
      {createFileModal.open && (
        <div style={{
          position: 'fixed',
          top: 0, left: 0, right: 0, bottom: 0,
          background: 'rgba(0,0,0,0.65)',
          zIndex: 1300,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          backdropFilter: 'blur(8px)'
        }}>
          <div style={{
            background: 'var(--panel-bg, #ffffff)',
            borderRadius: '12px',
            border: '1px solid var(--border-color, #d0d7de)',
            padding: '24px',
            width: '520px',
            maxWidth: '92vw',
            boxShadow: '0 20px 50px rgba(0,0,0,0.3)',
            display: 'flex',
            flexDirection: 'column',
            gap: '16px'
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <h3 style={{ margin: 0, fontSize: '1.1rem', fontWeight: 700, color: 'var(--text-primary, #24292f)' }}>
                📝 Tạo File Mới ({createFileModal.target === 'input' ? 'Đầu vào' : 'Đầu ra'})
              </h3>
              <button
                type="button"
                onClick={() => setCreateFileModal({ open: false, target: 'output', fileName: '', content: '', loading: false })}
                style={{ background: 'transparent', border: 'none', cursor: 'pointer', fontSize: '1.2rem', color: 'var(--text-secondary, #57606a)' }}
              >
                ✕
              </button>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
              <label style={{ fontSize: '0.82rem', fontWeight: 600, color: 'var(--text-primary, #24292f)' }}>
                Tên file (VD: <code>specs.md</code>, <code>api_schema.json</code>, <code>notes.txt</code>):
              </label>
              <input
                type="text"
                value={createFileModal.fileName}
                onChange={(e) => setCreateFileModal(prev => ({ ...prev, fileName: e.target.value }))}
                placeholder="VD: business_rules.md"
                autoFocus
                style={{
                  padding: '8px 12px',
                  borderRadius: '6px',
                  border: '1px solid var(--border-color, #d0d7de)',
                  background: 'var(--bg-color, #ffffff)',
                  color: 'var(--text-primary, #24292f)',
                  fontSize: '0.9rem',
                  outline: 'none'
                }}
              />
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
              <label style={{ fontSize: '0.82rem', fontWeight: 600, color: 'var(--text-primary, #24292f)' }}>
                Nội dung khởi tạo ban đầu (Tùy chọn):
              </label>
              <textarea
                rows={6}
                value={createFileModal.content}
                onChange={(e) => setCreateFileModal(prev => ({ ...prev, content: e.target.value }))}
                placeholder="# Tiêu đề file..."
                style={{
                  padding: '8px 12px',
                  borderRadius: '6px',
                  border: '1px solid var(--border-color, #d0d7de)',
                  background: 'var(--bg-color, #ffffff)',
                  color: 'var(--text-primary, #24292f)',
                  fontSize: '0.85rem',
                  outline: 'none',
                  resize: 'vertical'
                }}
              />
            </div>

            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '6px' }}>
              <button
                type="button"
                onClick={() => setCreateFileModal({ open: false, target: 'output', fileName: '', content: '', loading: false })}
                style={{
                  padding: '8px 16px',
                  borderRadius: '6px',
                  border: '1px solid var(--border-color, #d0d7de)',
                  background: 'var(--panel-bg, #ffffff)',
                  color: 'var(--text-primary, #24292f)',
                  fontWeight: 600,
                  fontSize: '0.84rem',
                  cursor: 'pointer'
                }}
              >
                Hủy
              </button>
              <button
                type="button"
                onClick={handleCreateFileSubmit}
                disabled={!createFileModal.fileName.trim() || createFileModal.loading}
                style={{
                  padding: '8px 20px',
                  borderRadius: '6px',
                  border: 'none',
                  background: 'var(--accent-color, #0969da)',
                  color: '#ffffff',
                  fontWeight: 600,
                  fontSize: '0.84rem',
                  cursor: createFileModal.loading || !createFileModal.fileName.trim() ? 'not-allowed' : 'pointer',
                  opacity: createFileModal.loading || !createFileModal.fileName.trim() ? 0.6 : 1
                }}
              >
                {createFileModal.loading ? 'Đang tạo...' : '💾 Tạo File'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Full Markdown & Code Editor Modal when clicked on any file */}
      {selectedFilePath && (
        <FileViewerModal
          filePath={selectedFilePath}
          content={selectedFileContent}
          loading={fileLoading}
          taskId={task.id}
          onClose={() => setSelectedFilePath(null)}
          onSaved={(newContent) => {
            setSelectedFileContent(newContent);
            fetchTaskDetails();
          }}
        />
      )}
    </>
  );
}
