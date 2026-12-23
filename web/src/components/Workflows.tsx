"use client";

import React, { useEffect, useRef, useState } from 'react';
import { useAppModal } from './AppModalProvider';
import {
  canRerunFromNode,
  computeAutoLayout,
  getDescendantNodeIds,
} from '../lib/workflow-utils';
import type {
  WorkflowTaskStatus,
  WorkflowTask,
  WorkflowEdge,
  NodeType,
} from '../lib/workflow-utils';
import { getApiUrl } from '../utils/api';
import {
  ArrowLeft,
  Layers,
  Puzzle,
  Sparkles,
  Loader2,
  Maximize2,
  Minimize2,
  Save,
  Play,
  Square,
  BarChart2,
  X,
} from 'lucide-react';
import ModernWorkflowCanvas from './workflows/ModernWorkflowCanvas';
import UniversalNodeInspector from './workflows/UniversalNodeInspector';
import WorkflowRunChatPanel from './workflows/WorkflowRunChatPanel';
import WorkflowFileViewerModal, { PreviewableWorkflowFile } from './workflows/WorkflowFileViewerModal';
import RunVarsModal from './workflows/RunVarsModal';
import GenerateWorkflowModal from './workflows/GenerateWorkflowModal';
import ScheduleWorkflowModal, { ScheduleConfigPayload } from './workflows/ScheduleWorkflowModal';
import WorkflowResultModal from './workflows/WorkflowResultModal';
import DubbingPreviewModal from './workflows/DubbingPreviewModal';
import WorkflowGalleryView from './workflows/WorkflowGalleryView';
import WorkflowManagerTableView from './workflows/WorkflowManagerTableView';
import {
  TERMINAL_STATUSES,
  isAllNodesFinished,
  formatRunLabel,
  extractWorkflowVariables,
  mapNodeResultsArray,
  parseForEachProgress,
  type WorkflowListItem,
  type WorkflowRunItem,
  type RunVarSchemaItem,
} from './workflows/workflowTypes';

export type { WorkflowTaskStatus, WorkflowTask, WorkflowEdge, NodeType, WorkflowListItem, WorkflowRunItem };
export { TERMINAL_STATUSES, isAllNodesFinished };

interface VisualWorkflowBuilderProps {
  onBack?: () => void;
}

const filterNonChatRuns = (runs: any[]): WorkflowRunItem[] =>
  (runs || []).filter(
    (r: any) => !r.run_id?.startsWith('chat_') && !r.run_id?.startsWith('chat-')
  );

// ─── Component ──────────────────────────────────────────────────────────
export default function VisualWorkflowBuilder({ onBack }: VisualWorkflowBuilderProps = {}) {
  const { showAlert, showConfirm, showPrompt, confirmAsync } = useAppModal();
  const apiBase = getApiUrl('');

  const [viewMode, setViewMode] = useState<'gallery' | 'studio' | 'manager'>('gallery');
  const [isExpandedFullscreen, setIsExpandedFullscreen] = useState(false);

  const [workflowId, setWorkflowId] = useState<string>('tts-file-reader-workflow');
  const [workflowName, setWorkflowName] = useState<string>('TTS File Reader');
  const [workflowList, setWorkflowList] = useState<WorkflowListItem[]>([]);

  const [tasks, setTasks] = useState<WorkflowTask[]>([]);
  const [edges, setEdges] = useState<WorkflowEdge[]>([]);
  const [dirty, setDirty] = useState(false);

  // Studio Interaction State
  const [selectedTaskId, setSelectedTaskId] = useState<string | null>(null);
  const [isRunPanelOpen, setIsRunPanelOpen] = useState(false);
  const [editingTask, setEditingTask] = useState<WorkflowTask | null>(null);
  const [coeditPrompt, setCoeditPrompt] = useState('');
  const [isCoediting, setIsCoediting] = useState(false);
  const [coeditFeedback, setCoeditFeedback] = useState<string | null>(null);

  // Execution State
  const [runState, setRunState] = useState<Record<string, WorkflowTaskStatus>>({});
  const [isRunning, setIsRunning] = useState(false);
  const [nodeResults, setNodeResults] = useState<Record<string, string>>({});
  const [nodeMeta, setNodeMeta] = useState<Record<string, { duration_ms?: number; node_type?: string }>>({});
  const [nodeSteps, setNodeSteps] = useState<Record<string, any[]>>({});
  const [workflowRuns, setWorkflowRuns] = useState<WorkflowRunItem[]>([]);
  const [selectedRunId, setSelectedRunId] = useState<string | null>(null);

  // Modals State
  const [showResultModal, setShowResultModal] = useState(false);
  const [selectedResultNodeId, setSelectedResultNodeId] = useState<string | null>(null);
  const [showRunVarsModal, setShowRunVarsModal] = useState(false);
  const [runVariables, setRunVariables] = useState<Record<string, string>>({});
  const [extractedVarDefaults, setExtractedVarDefaults] = useState<Record<string, string>>({});
  const [extractedVarOptions, setExtractedVarOptions] = useState<Record<string, string[]>>({});
  const [extractedVarSchema, setExtractedVarSchema] = useState<Record<string, RunVarSchemaItem>>({});
  const [requiredVariables, setRequiredVariables] = useState<string[]>([]);
  const [previewFile, setPreviewFile] = useState<PreviewableWorkflowFile | null>(null);
  const [showPreviewModal, setShowPreviewModal] = useState(false);
  const [showGenerateModal, setShowGenerateModal] = useState(false);
  const [isGenerating, setIsGenerating] = useState(false);
  const [scheduleTargetWf, setScheduleTargetWf] = useState<WorkflowListItem | null>(null);

  const pollIntervalRef = useRef<NodeJS.Timeout | null>(null);
  const activeRunIdRef = useRef<string | null>(null);

  useEffect(() => {
    fetchWorkflowsList();
    return () => {
      if (pollIntervalRef.current) {
        clearInterval(pollIntervalRef.current);
        pollIntervalRef.current = null;
      }
    };
  }, []);

  async function fetchWorkflowsList() {
    try {
      const res = await fetch(`${apiBase}/api/workflows`);
      const data = await res.json();
      setWorkflowList(data.workflows || []);
    } catch (e) {
      console.error(e);
    }
  }

  async function loadWorkflow(id: string) {
    try {
      const res = await fetch(`${apiBase}/api/workflows/${id}`);
      const data = await res.json();
      setWorkflowId(data.crewId);
      setWorkflowName(data.name || 'Untitled Workflow');
      setSelectedTaskId(null);
      setEditingTask(null);

      if (data.tasks.length > 0) {
        const needsLayout = data.tasks.some((t: any) => t.x == null || t.y == null);
        const laidOut = needsLayout
          ? data.tasks.map((t: any) => ({ ...t, ...(computeAutoLayout(data.tasks, data.edges)[t.id] ?? {}) }))
          : data.tasks;
        setTasks(laidOut);
        setEdges(data.edges);
      } else {
        setTasks([
          { id: 't1', label: 'Research API', prompt: 'Find the API documentation', x: 100, y: 300 },
          { id: 't2', label: 'Write Code', prompt: 'Write a script using the API', x: 400, y: 200 },
        ]);
        setEdges([{ from: 't1', to: 't2' }]);
      }

      setRunState({});
      setNodeResults({});
      setNodeSteps({});
      setNodeMeta({});
      setSelectedRunId(null);
      setWorkflowRuns([]);
      setDirty(false);
      fetchWorkflowRuns(data.crewId || id, true);
    } catch (e) {
      console.error(e);
    }
  }

  async function fetchWorkflowRuns(wfId: string, autoSelectLatest: boolean = false) {
    if (!wfId) return;
    try {
      const res = await fetch(`${apiBase}/api/workflows/${wfId}/runs`);
      if (!res.ok) return;
      const data = await res.json();
      const runs = filterNonChatRuns(data.runs);
      setWorkflowRuns(runs);
      if (autoSelectLatest && runs.length > 0) {
        const latestValid = runs.find(
          (r) => (r.status && r.status !== 'unknown') || (r.done_count ?? 0) > 0
        );
        if (latestValid) {
          setSelectedRunId(latestValid.run_id);
          await loadRunResults(wfId, latestValid.run_id);
        } else {
          setSelectedRunId(null);
        }
      }
    } catch (e) {
      console.warn('Failed to fetch workflow runs', e);
    }
  }

  async function loadRunResults(wfId: string, runId: string) {
    try {
      const res = await fetch(`${apiBase}/api/workflows/${wfId}/results?run_id=${encodeURIComponent(runId)}`);
      if (!res.ok) return;
      const data = await res.json();
      const mapped = mapNodeResultsArray(data.results || []);
      setRunState(mapped.runState);
      setNodeResults(mapped.nodeResults);
      setNodeSteps(mapped.nodeSteps);
      setNodeMeta(mapped.nodeMeta);
    } catch (e) {
      console.warn('Failed to load run results', e);
    }
  }

  async function handleSelectRun(runId: string) {
    setSelectedRunId(runId);
    setSelectedResultNodeId(null);
    await loadRunResults(workflowId, runId);
  }

  async function handleOpenResultModal() {
    setShowResultModal(true);
    try {
      const res = await fetch(`${apiBase}/api/workflows/${workflowId}/runs`);
      if (res.ok) {
        const data = await res.json();
        const runs = filterNonChatRuns(data.runs);
        setWorkflowRuns(runs);
        const targetRun =
          isRunning && activeRunIdRef.current
            ? activeRunIdRef.current
            : selectedRunId || (runs.length > 0 ? runs[0].run_id : null);
        if (targetRun) {
          setSelectedRunId(targetRun);
          if (!(isRunning && targetRun === activeRunIdRef.current)) {
            await loadRunResults(workflowId, targetRun);
          }
        }
      }
    } catch (e) {
      console.warn('Failed to open result modal', e);
    }
  }

  async function handlePublishSkill() {
    if (!workflowId) return;
    try {
      const res = await fetch(`${apiBase}/api/workflows/${workflowId}/publish-skill`, {
        method: 'POST',
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || 'Không thể xuất bản kỹ năng');
      }
      const data = await res.json();
      showAlert(
        'Xuất bản thành công 🎉',
        `Workflow "${workflowName}" (${workflowId}) đã được đóng gói thành AI Agent Tool: "${data.tool_name}". Bất kỳ Chatbot Agent nào trong hệ thống giờ đây có thể tự động gọi quy trình này qua Function Calling!`
      );
    } catch (e: any) {
      showAlert('Lỗi', e.message || 'Lỗi khi xuất bản workflow thành tool');
    }
  }

  async function handleSaveSchedule(crewId: string, payload: ScheduleConfigPayload) {
    try {
      const res = await fetch(`${apiBase}/api/workflows/${crewId}/schedule`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || 'Không thể lưu cấu hình lịch trình');
      }
      setScheduleTargetWf(null);
      fetchWorkflowsList();
      showAlert('Thành công', 'Đã lưu cấu hình lịch trình tự động thành công!');
    } catch (err: any) {
      showAlert('Lỗi', err.message || 'Lỗi khi lưu lịch trình');
    }
  }

  async function handleToggleSchedule(wf: WorkflowListItem, e?: React.MouseEvent) {
    if (e) e.stopPropagation();
    const newStatus = wf.schedule_status === 'active' ? 'paused' : 'active';
    try {
      const res = await fetch(`${apiBase}/api/workflows/${wf.crew_id}/schedule/toggle`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status: newStatus }),
      });
      if (!res.ok) throw new Error('Không thể chuyển đổi trạng thái');
      fetchWorkflowsList();
    } catch (err: any) {
      showAlert('Lỗi', err.message || 'Lỗi khi cập nhật trạng thái');
    }
  }

  async function handleGenerateWorkflow(description: string): Promise<boolean> {
    if (!description.trim()) return false;
    setIsGenerating(true);
    try {
      const res = await fetch(`${apiBase}/api/workflows/generate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ description }),
      });
      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || 'Failed to generate workflow');
      }
      const data = await res.json();
      showAlert('Thành công', `Đã tạo thành công workflow "${data.name}" bằng AI!`);
      setShowGenerateModal(false);

      setWorkflowId(data.crewId);
      setWorkflowName(data.name);
      setTasks(data.tasks);
      setEdges(data.edges);
      loadWorkflow(data.crewId);
      setViewMode('studio');
      fetchWorkflowsList();
      return true;
    } catch (e: any) {
      showAlert('Lỗi', e.message || 'Có lỗi xảy ra khi tạo workflow.');
      return false;
    } finally {
      setIsGenerating(false);
    }
  }

  function updateTask(id: string, data: Partial<WorkflowTask>) {
    setTasks((prev) => prev.map((t) => (t.id === id ? { ...t, ...data } : t)));
    setDirty(true);
    setEditingTask(null);
  }

  function deleteTask(id: string) {
    showConfirm('Xác nhận', 'Are you sure you want to delete this task?', () => {
      setTasks((ts) => ts.filter((t) => t.id !== id));
      setEdges((es) => es.filter((e) => e.from !== id && e.to !== id));
      if (selectedTaskId === id) setSelectedTaskId(null);
      setDirty(true);
    });
  }

  async function handleCoeditWorkflow() {
    if (!coeditPrompt.trim() || isCoediting) return;
    setIsCoediting(true);
    setCoeditFeedback(null);
    try {
      const res = await fetch(`${apiBase}/api/workflows/${workflowId}/co-edit`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ instruction: coeditPrompt, tasks, edges }),
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: 'Lỗi chỉnh sửa quy trình' }));
        throw new Error(err.detail || 'Lỗi khi can thiệp quy trình');
      }
      const data = await res.json();
      if (data.tasks && data.edges) {
        setTasks(data.tasks);
        setEdges(data.edges);
        setDirty(true);
        setCoeditFeedback(data.explanation || 'Đã áp dụng các thay đổi vào sơ đồ DAG thành công.');
        setCoeditPrompt('');
        setTimeout(() => setCoeditFeedback(null), 8000);
      }
    } catch (err: any) {
      console.error('Co-edit workflow error:', err);
      showAlert('Lỗi can thiệp AI', err.message || 'Không thể chỉnh sửa quy trình.');
    } finally {
      setIsCoediting(false);
    }
  }

  async function saveWorkflow() {
    const finalName = !workflowName || workflowName === 'Untitled Workflow' ? 'My Workflow' : workflowName;
    try {
      const res = await fetch(`${apiBase}/api/workflows/${workflowId}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: finalName, tasks, edges }),
      });
      if (res.ok) {
        setDirty(false);
        fetchWorkflowsList();
        showAlert('Thành công', 'Workflow saved!');
      } else {
        showAlert('Lỗi', 'Error saving workflow');
      }
    } catch (e) {
      console.error(e);
      showAlert('Lỗi', 'Error saving workflow');
    }
  }

  async function simulateRun() {
    if (tasks.length === 0) return;

    const { varDefaults, varOptions, varSchema, requiredVars } = extractWorkflowVariables(tasks);
    if (Object.keys(varDefaults).length > 0) {
      setExtractedVarDefaults(varDefaults);
      setExtractedVarOptions(varOptions);
      setExtractedVarSchema(varSchema);
      setRequiredVariables(requiredVars);

      const initialVars: Record<string, string> = { ...runVariables };
      Object.entries(varDefaults).forEach(([name, def]) => {
        if (initialVars[name] === undefined || initialVars[name] === '') {
          initialVars[name] = def;
        }
      });
      setRunVariables(initialVars);
      setShowRunVarsModal(true);
      return;
    }

    await executeRun({});
  }

  async function handleStopWorkflow() {
    if (pollIntervalRef.current) {
      clearInterval(pollIntervalRef.current);
      pollIntervalRef.current = null;
    }
    activeRunIdRef.current = null;
    setIsRunning(false);
    setRunState((prev) => {
      const next = { ...prev };
      Object.keys(next).forEach((k) => {
        if (next[k] === 'running' || next[k] === 'idle') {
          next[k] = 'aborted';
        }
      });
      return next;
    });
    try {
      await fetch(`${apiBase}/api/workflows/${workflowId}/stop`, { method: 'POST' });
    } catch (e) {
      console.warn('Failed to stop backend workflow', e);
    }
  }

  function startPollingRun(
    targetWfId: string,
    targetRunId: string | undefined,
    baseState: Record<string, WorkflowTaskStatus>,
    openResultModalOnFinish: boolean = true
  ) {
    if (pollIntervalRef.current) {
      clearInterval(pollIntervalRef.current);
      pollIntervalRef.current = null;
    }

    const interval = setInterval(async () => {
      try {
        const resultsUrl = targetRunId
          ? `${apiBase}/api/workflows/${targetWfId}/results?run_id=${encodeURIComponent(targetRunId)}`
          : `${apiBase}/api/workflows/${targetWfId}/results`;
        const res = await fetch(resultsUrl);
        const data = await res.json();
        const resultsArray = data.results || [];

        const mapped = mapNodeResultsArray(resultsArray, baseState);
        setRunState(mapped.runState);
        setNodeResults(mapped.nodeResults);
        setNodeSteps(mapped.nodeSteps);
        setNodeMeta((prev) => ({ ...prev, ...mapped.nodeMeta }));

        const allNodesAccountedFor =
          tasks.length > 0 &&
          tasks.every((t) => {
            const r = resultsArray.find((res: any) => res.node_id === t.id);
            return r !== undefined && TERMINAL_STATUSES.has(r.status);
          });

        if (allNodesAccountedFor) {
          clearInterval(interval);
          pollIntervalRef.current = null;
          activeRunIdRef.current = null;
          setIsRunning(false);
          if (openResultModalOnFinish) {
            setShowResultModal(true);
          }
          if (targetRunId) {
            setSelectedRunId(targetRunId);
          }
          fetchWorkflowRuns(targetWfId);
        }
      } catch (err) {
        console.error('Polling error', err);
      }
    }, 2000);
    pollIntervalRef.current = interval;
  }

  async function handleRetryFromNode(nodeId: string) {
    if (!workflowId) return;
    const check = canRerunFromNode(nodeId, edges, runState, isRunning, selectedRunId);
    if (!check.allowed || !selectedRunId) {
      showAlert('Không thể chạy lại', check.reason || 'Không thể chạy lại từ node này.');
      return;
    }

    const targetTask = tasks.find((t) => t.id === nodeId);
    const nodeLabel = targetTask?.label || nodeId;
    const hasPriorWork =
      ['done', 'error', 'aborted', 'skipped'].includes(runState[nodeId] || '') ||
      Boolean(nodeResults[nodeId]) ||
      (nodeSteps[nodeId]?.length ?? 0) > 0;

    if (hasPriorWork) {
      const confirmed = await confirmAsync(
        `Chạy lại từ node "${nodeLabel}"?`,
        'Lưu ý: "Chạy lại" sẽ chạy lại từ đầu của node này (không thể tiếp tục phần việc đã làm trước đó của node) cùng với các node phía sau.\nKết quả các node phía trước vẫn được giữ nguyên.',
        {
          variant: 'warning',
          confirmText: 'Chạy lại từ đầu node',
          cancelText: 'Hủy',
        }
      );
      if (!confirmed) return;
    }

    try {
      const payload: Record<string, any> = {
        from_node_id: nodeId,
        node_id: nodeId,
      };
      if (Object.keys(runVariables).length > 0) {
        payload.variables = runVariables;
      }

      const res = await fetch(
        `${apiBase}/api/workflows/${encodeURIComponent(workflowId)}/runs/${encodeURIComponent(selectedRunId)}/resume`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
        }
      );
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        const errMsg = data?.detail || data?.message || `HTTP ${res.status}`;
        showAlert('Không thể chạy lại từ node', errMsg);
        return;
      }

      const descendants = getDescendantNodeIds(nodeId, edges);
      const toReset = new Set<string>([nodeId, ...descendants]);
      const nextBaseState: Record<string, WorkflowTaskStatus> = Object.fromEntries(
        tasks.map((t) => [t.id, toReset.has(t.id) ? 'idle' : runState[t.id] || 'idle'])
      );

      setIsRunning(true);
      activeRunIdRef.current = selectedRunId;
      setIsRunPanelOpen(true);
      setRunState({ ...nextBaseState, [nodeId]: 'running' });
      setNodeResults((prev) => {
        const next = { ...prev };
        toReset.forEach((id) => delete next[id]);
        return next;
      });
      setNodeSteps((prev) => {
        const next = { ...prev };
        toReset.forEach((id) => delete next[id]);
        return next;
      });
      setNodeMeta((prev) => {
        const next = { ...prev };
        toReset.forEach((id) => delete next[id]);
        return next;
      });
      setWorkflowRuns((prev) =>
        prev.map((r) => (r.run_id === selectedRunId ? { ...r, status: 'running' } : r))
      );

      startPollingRun(workflowId, selectedRunId, nextBaseState, false);
    } catch (e: any) {
      showAlert('Lỗi kết nối', e?.message || 'Không thể gửi yêu cầu chạy lại node.');
    }
  }

  async function executeRun(variables: Record<string, string>) {
    if (pollIntervalRef.current) {
      clearInterval(pollIntervalRef.current);
      pollIntervalRef.current = null;
    }
    const initialState = Object.fromEntries(tasks.map((t) => [t.id, 'idle' as WorkflowTaskStatus]));
    setShowRunVarsModal(false);
    setIsRunning(true);
    setRunState(initialState);
    setNodeResults({});
    setNodeSteps({});
    setNodeMeta({});
    activeRunIdRef.current = null;
    setSelectedRunId(null);
    setIsRunPanelOpen(true);

    let activeRunId: string | undefined;
    try {
      let finalName = workflowName;
      if (finalName === 'Untitled Workflow' || !finalName) {
        finalName = 'Auto-saved Workflow';
        setWorkflowName(finalName);
      }
      await fetch(`${apiBase}/api/workflows/${workflowId}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: finalName, tasks, edges }),
      });

      const dispatchRes = await fetch(`${apiBase}/api/workflows/${workflowId}/dispatch`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ tasks, edges, variables }),
      });
      const dispatchData = await dispatchRes.json().catch(() => ({}));
      if (!dispatchRes.ok) {
        const errMsg = dispatchData?.detail || dispatchData?.message || `HTTP ${dispatchRes.status}`;
        setIsRunning(false);
        setIsRunPanelOpen(false);
        showAlert('Kiểm tra trước khi chạy thất bại', errMsg);
        return;
      }

      activeRunId = dispatchData?.run_id;
      if (activeRunId) {
        activeRunIdRef.current = activeRunId;
        setSelectedRunId(activeRunId);
        setWorkflowRuns((prev) => {
          if (prev.some((r) => r.run_id === activeRunId)) return prev;
          return [
            {
              run_id: activeRunId!,
              short_id: activeRunId!.slice(0, 8),
              started_at: new Date().toISOString(),
              status: 'running',
              total_nodes: tasks.length,
              done_count: 0,
              error_count: 0,
              has_audio: false,
              has_preview: false,
            },
            ...prev,
          ];
        });
        fetchWorkflowRuns(workflowId);
      }
    } catch (e) {
      console.warn('Backend execution failed', e);
      setIsRunning(false);
      return;
    }

    startPollingRun(workflowId, activeRunId, initialState, true);
  }

  async function handleRenameWorkflow(id: string, currentName: string) {
    showPrompt('Sửa tên Workflow', 'Nhập tên mới cho workflow:', currentName, async (newName) => {
      const trimmed = (newName || '').trim();
      if (!trimmed || trimmed === currentName) return;
      try {
        let targetTasks = tasks;
        let targetEdges = edges;
        if (id !== workflowId) {
          const res = await fetch(`${apiBase}/api/workflows/${id}`);
          if (res.ok) {
            const data = await res.json();
            targetTasks = typeof data.tasks === 'string' ? JSON.parse(data.tasks) : (data.tasks || []);
            targetEdges = typeof data.edges === 'string' ? JSON.parse(data.edges) : (data.edges || []);
          }
        }
        const putRes = await fetch(`${apiBase}/api/workflows/${id}`, {
          method: 'PUT',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ name: trimmed, tasks: targetTasks, edges: targetEdges }),
        });
        if (!putRes.ok) throw new Error(`HTTP ${putRes.status}`);
        if (id === workflowId) {
          setWorkflowName(trimmed);
        }
        fetchWorkflowsList();
      } catch (e) {
        console.error(e);
        showAlert('Lỗi', 'Không thể đổi tên workflow');
      }
    });
  }

  async function handleDeleteWorkflow(id: string) {
    showConfirm('Xác nhận', 'Are you sure you want to delete this workflow?', async () => {
      try {
        await fetch(`${apiBase}/api/workflows/${id}`, { method: 'DELETE' });
        if (workflowId === id) {
          setWorkflowId('');
          setWorkflowName('');
          setTasks([]);
          setEdges([]);
        }
        fetchWorkflowsList();
      } catch (e) {
        console.error(e);
        showAlert('Lỗi', 'Error deleting workflow');
      }
    });
  }

  function createRandomWorkflow() {
    const ts = Date.now().toString().slice(-4);
    const newId = `crew_${ts}`;
    setWorkflowId(newId);
    setWorkflowName(`Branching Workflow ${ts}`);
    setTasks([
      { id: 't1', label: 'Research', prompt: 'Gather data', x: 80, y: 350 },
      { id: 't2', label: 'Draft A', prompt: 'Write section A', x: 380, y: 200 },
      { id: 't3', label: 'Draft B', prompt: 'Write section B', x: 380, y: 500 },
      { id: 't4', label: 'Review & Merge', prompt: 'Merge drafts', x: 680, y: 350 },
    ]);
    setEdges([
      { from: 't1', to: 't2' },
      { from: 't1', to: 't3' },
      { from: 't2', to: 't4' },
      { from: 't3', to: 't4' },
    ]);
    setRunState({});
    setNodeResults({});
    setDirty(true);
    setViewMode('studio');
  }

  const sharedModals = (
    <>
      <GenerateWorkflowModal
        isOpen={showGenerateModal}
        isGenerating={isGenerating}
        onClose={() => setShowGenerateModal(false)}
        onGenerate={handleGenerateWorkflow}
      />
      <ScheduleWorkflowModal
        workflow={scheduleTargetWf}
        onClose={() => setScheduleTargetWf(null)}
        onSave={handleSaveSchedule}
      />
    </>
  );

  if (viewMode === 'gallery') {
    return (
      <>
        <WorkflowGalleryView
          workflowList={workflowList}
          onBack={onBack}
          onOpenManager={() => setViewMode('manager')}
          onOpenGenerateModal={() => setShowGenerateModal(true)}
          onCreateNew={createRandomWorkflow}
          onOpenWorkflow={(w) => {
            loadWorkflow(w.crew_id);
            setIsRunPanelOpen(true);
            setViewMode('studio');
          }}
          onRenameWorkflow={handleRenameWorkflow}
          onDeleteWorkflow={handleDeleteWorkflow}
        />
        {sharedModals}
      </>
    );
  }

  if (viewMode === 'manager') {
    return (
      <>
        <WorkflowManagerTableView
          workflowList={workflowList}
          activeWorkflowId={workflowId}
          isRunning={isRunning}
          onBackToGallery={() => setViewMode('gallery')}
          onOpenGenerateModal={() => setShowGenerateModal(true)}
          onCreateNew={createRandomWorkflow}
          onOpenSchedule={(w) => setScheduleTargetWf(w)}
          onToggleSchedule={handleToggleSchedule}
          onOpenStudio={(w) => {
            loadWorkflow(w.crew_id);
            setViewMode('studio');
          }}
          onRunWorkflow={(w) => {
            loadWorkflow(w.crew_id);
            setViewMode('studio');
            setTimeout(simulateRun, 500);
          }}
          onStopWorkflow={handleStopWorkflow}
          onDeleteWorkflow={handleDeleteWorkflow}
        />
        {sharedModals}
      </>
    );
  }

  const doneCount = tasks.filter((t) => TERMINAL_STATUSES.has(runState[t.id])).length;
  const runningTasks = tasks.filter((t) => runState[t.id] === 'running');

  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'row',
        height: '100%',
        width: '100%',
        position: isExpandedFullscreen ? 'fixed' : 'relative',
        top: isExpandedFullscreen ? 0 : 'auto',
        left: isExpandedFullscreen ? 0 : 'auto',
        right: isExpandedFullscreen ? 0 : 'auto',
        bottom: isExpandedFullscreen ? 0 : 'auto',
        zIndex: isExpandedFullscreen ? 1000 : 1,
        background: '#f8fafc',
        overflow: 'hidden',
      }}
    >
      {/* ─── LIVING CANVAS WORKSPACE ─── */}
      <div
        style={{
          flex: 1,
          minWidth: 0,
          display: 'flex',
          flexDirection: 'column',
          height: '100%',
          position: 'relative',
          overflow: 'hidden',
        }}
      >
        {/* Top Header & Action Toolbar */}
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            height: 46,
            minHeight: 46,
            maxHeight: 46,
            boxSizing: 'border-box',
            background: '#ffffff',
            borderBottom: '1px solid #e2e8f0',
            padding: '0 14px',
            userSelect: 'none',
            flexShrink: 0,
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: 10, minWidth: 0 }}>
            <button
              type="button"
              onClick={() => {
                setViewMode('gallery');
                fetchWorkflowsList();
              }}
              title="Quay lại danh sách Workflows"
              aria-label="Quay lại danh sách Workflows"
              style={{
                width: 28,
                height: 28,
                borderRadius: 6,
                border: '1px solid #e2e8f0',
                background: '#ffffff',
                color: '#0f172a',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                cursor: 'pointer',
                flexShrink: 0,
              }}
            >
              <ArrowLeft size={15} />
            </button>
            <div
              style={{
                width: 28,
                height: 28,
                borderRadius: 6,
                background: 'linear-gradient(135deg, #4f46e5, #7c3aed)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                color: '#ffffff',
                flexShrink: 0,
              }}
            >
              <Layers size={16} />
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8, minWidth: 0 }}>
              <span
                style={{
                  fontWeight: 700,
                  fontSize: '0.95rem',
                  color: '#0f172a',
                  whiteSpace: 'nowrap',
                  overflow: 'hidden',
                  textOverflow: 'ellipsis',
                  maxWidth: 320,
                }}
                title={workflowName || workflowId}
              >
                {workflowName || workflowId}
              </span>
              {dirty && (
                <span
                  style={{
                    fontSize: '0.7rem',
                    fontWeight: 600,
                    color: '#d97706',
                    background: '#fef3c7',
                    padding: '2px 6px',
                    borderRadius: 4,
                    border: '1px solid #fde68a',
                    whiteSpace: 'nowrap',
                  }}
                >
                  ● Chưa lưu
                </span>
              )}
            </div>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexShrink: 0 }}>
            {dirty && (
              <button
                onClick={saveWorkflow}
                style={{
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: 4,
                  padding: '6px 12px',
                  borderRadius: 6,
                  border: 'none',
                  background: '#16a34a',
                  color: '#ffffff',
                  fontSize: '0.78rem',
                  fontWeight: 600,
                  cursor: 'pointer',
                  boxShadow: '0 1px 3px rgba(22, 163, 74, 0.25)',
                }}
                title="Lưu thay đổi đồ thị vào cơ sở dữ liệu"
              >
                <Save size={13} />
                <span>Lưu</span>
              </button>
            )}

            {isRunning ? (
              <button
                onClick={handleStopWorkflow}
                style={{
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: 4,
                  padding: '6px 14px',
                  borderRadius: 6,
                  border: 'none',
                  background: '#ef4444',
                  color: '#ffffff',
                  fontSize: '0.78rem',
                  fontWeight: 700,
                  cursor: 'pointer',
                }}
              >
                <Square size={13} />
                <span>Dừng</span>
              </button>
            ) : (
              <button
                onClick={simulateRun}
                style={{
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: 4,
                  padding: '6px 14px',
                  borderRadius: 6,
                  border: 'none',
                  background: 'linear-gradient(135deg, #4f46e5, #7c3aed)',
                  color: '#ffffff',
                  fontSize: '0.78rem',
                  fontWeight: 700,
                  boxShadow: '0 2px 6px rgba(79, 70, 229, 0.25)',
                  cursor: 'pointer',
                }}
              >
                <Play size={13} />
                <span>Run</span>
              </button>
            )}

            <button
              onClick={handlePublishSkill}
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                justifyContent: 'center',
                padding: '6px 9px',
                borderRadius: 6,
                border: '1px solid #cbd5e1',
                background: '#ffffff',
                color: '#334155',
                cursor: 'pointer',
              }}
              title="Publish Tool: Đóng gói xuất bản thành Agent Tool qua Function Calling"
            >
              <Puzzle size={14} color="#8b5cf6" />
            </button>

            <button
              onClick={handleOpenResultModal}
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                justifyContent: 'center',
                padding: '6px 9px',
                borderRadius: 6,
                border: '1px solid #cbd5e1',
                background: '#ffffff',
                color: '#334155',
                cursor: 'pointer',
              }}
              title="Lịch sử: Xem lịch sử chạy"
            >
              <BarChart2 size={14} />
            </button>

            <button
              onClick={() => setIsExpandedFullscreen((prev) => !prev)}
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                justifyContent: 'center',
                padding: '6px 9px',
                borderRadius: 6,
                border: '1px solid #cbd5e1',
                background: '#ffffff',
                color: '#334155',
                cursor: 'pointer',
              }}
              title={
                isExpandedFullscreen
                  ? 'Thu nhỏ về bình thường'
                  : 'Toàn màn hình: Phóng to toàn trang (Full page)'
              }
            >
              {isExpandedFullscreen ? <Minimize2 size={14} /> : <Maximize2 size={14} />}
            </button>
          </div>
        </div>

        {/* Main Workspace Row: Left DAG Panel + Right Chatbot Run Panel */}
        <div style={{ flex: 1, display: 'flex', flexDirection: 'row', minHeight: 0, width: '100%', position: 'relative', overflow: 'hidden' }}>
          <div style={{ flex: 1, height: '100%', minWidth: 0, display: 'flex', flexDirection: 'column', position: 'relative', overflow: 'hidden' }}>
            {/* AI Prompt Co-Editing Intervene Bar */}
            <div
              style={{
                display: 'flex',
                flexDirection: 'column',
                borderBottom: '1px solid #e2e8f0',
                background: 'linear-gradient(90deg, #f8fafc 0%, #f1f5f9 100%)',
                flexShrink: 0,
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '8px 14px' }}>
                <input
                  type="text"
                  value={coeditPrompt}
                  onChange={(e) => setCoeditPrompt(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' && !isCoediting && coeditPrompt.trim()) {
                      handleCoeditWorkflow();
                    }
                  }}
                  placeholder="Nhập yêu cầu để AI chỉnh sửa quy trình (ví dụ: 'Thêm node dịch tiếng Nhật trước node TTS', 'Xóa node X')..."
                  disabled={isCoediting}
                  style={{
                    flex: 1,
                    minWidth: 0,
                    padding: '7px 12px',
                    borderRadius: 6,
                    border: '1px solid #cbd5e1',
                    fontSize: '0.82rem',
                    outline: 'none',
                    background: '#ffffff',
                    color: '#1e293b',
                  }}
                />

                <button
                  type="button"
                  onClick={handleCoeditWorkflow}
                  disabled={isCoediting || !coeditPrompt.trim()}
                  title={isCoediting ? 'Đang xử lý...' : 'Áp dụng chỉnh sửa bằng AI'}
                  aria-label="Áp dụng chỉnh sửa bằng AI"
                  style={{
                    display: 'inline-flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    width: 34,
                    height: 34,
                    borderRadius: 8,
                    border: 'none',
                    background: isCoediting ? '#94a3b8' : 'linear-gradient(135deg, #6366f1, #8b5cf6)',
                    color: '#ffffff',
                    cursor: isCoediting ? 'not-allowed' : 'pointer',
                    boxShadow: '0 2px 4px rgba(99, 102, 241, 0.25)',
                    flexShrink: 0,
                  }}
                >
                  {isCoediting ? <Loader2 size={15} className="animate-spin" /> : <Sparkles size={15} />}
                </button>
              </div>

              {coeditFeedback && (
                <div
                  style={{
                    margin: '0 14px 8px 14px',
                    padding: '6px 12px',
                    borderRadius: 6,
                    background: '#ecfdf5',
                    border: '1px solid #a7f3d0',
                    color: '#065f46',
                    fontSize: '0.78rem',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                  }}
                >
                  <span>✨ {coeditFeedback}</span>
                  <button
                    onClick={() => setCoeditFeedback(null)}
                    style={{ border: 'none', background: 'none', cursor: 'pointer', color: '#047857', padding: 2 }}
                  >
                    <X size={12} />
                  </button>
                </div>
              )}
            </div>

            {/* Canvas Container */}
            <div style={{ flex: 1, minHeight: 0, position: 'relative', overflow: 'hidden' }}>
              <ModernWorkflowCanvas
                tasks={tasks}
                edges={edges}
                runState={runState}
                nodeResults={nodeResults}
                nodeMeta={nodeMeta}
                selectedTaskId={selectedTaskId}
                inspectingTask={editingTask}
                onSelectTask={(id) => setSelectedTaskId(id)}
                onTasksChange={(newTasks) => {
                  setTasks(newTasks);
                  setDirty(true);
                }}
                onEdgesChange={(newEdges) => {
                  setEdges(newEdges);
                  setDirty(true);
                }}
                onEditTask={(task) => setEditingTask(task)}
                onDeleteTask={deleteTask}
                onPreviewOutput={(task) => setSelectedResultNodeId(task.id)}
                onEdgeClick={(edge) => {
                  showPrompt(
                    'Nhãn liên kết',
                    'Nhập nhãn cho liên kết (ví dụ: YES, NO) hoặc để trống để xóa:',
                    edge.label || '',
                    (newLabel) => {
                      setEdges((prev) =>
                        prev.map((e) =>
                          e.from === edge.from && e.to === edge.to ? { ...e, label: newLabel } : e
                        )
                      );
                      setDirty(true);
                    }
                  );
                }}
              />

              {/* Live Execution Monitor Bar */}
              {isRunning && !showResultModal && (
                <div
                  style={{
                    position: 'absolute',
                    bottom: '16px',
                    left: '16px',
                    right: '16px',
                    maxWidth: '680px',
                    margin: '0 auto',
                    background: '#ffffff',
                    color: '#111827',
                    padding: '10px 16px',
                    borderRadius: '14px',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '12px',
                    zIndex: 30,
                    boxShadow: '0 10px 32px rgba(0,0,0,0.16)',
                    border: '1px solid #c7d2fe',
                  }}
                >
                  <div
                    style={{
                      width: '18px',
                      height: '18px',
                      border: '3px solid rgba(99,102,241,0.15)',
                      borderTopColor: '#6366f1',
                      borderRadius: '50%',
                      animation: 'spin 1s linear infinite',
                      flexShrink: 0,
                    }}
                  />
                  <div style={{ fontSize: '0.82rem', fontWeight: 500, display: 'flex', flexDirection: 'column', gap: '2px', flex: 1, minWidth: 0 }}>
                    {runningTasks.length > 0 ? (() => {
                      const firstRunning = runningTasks[0];
                      const steps = nodeSteps[firstRunning.id] || [];
                      const lastStep = steps.length > 0 ? steps[steps.length - 1] : null;
                      const batchProgress = parseForEachProgress(steps);
                      return (
                        <>
                          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                            <span style={{ fontWeight: 700, color: '#312e81', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                              Đang chạy ({doneCount}/{tasks.length} node): {runningTasks.map((t) => t.label).join(', ')}
                            </span>
                          </div>
                          <span style={{ fontSize: '0.76rem', color: '#4b5563', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                            {batchProgress
                              ? `Tiến độ song song: ${batchProgress.done}/${batchProgress.total} mục (${batchProgress.pct}%)${batchProgress.error > 0 ? ` · ${batchProgress.error} lỗi` : ''}`
                              : lastStep
                                ? `Bước ${steps.length}: [${lastStep.tool || 'tool'}] ${String(lastStep.output || lastStep.input || '').slice(0, 110)}`
                                : runningTasks
                                    .map((t) => (t.type === 'tool' ? `[Công cụ ${t.toolName}]` : `[${(t.type || 'agent').toUpperCase()}]`) + (t.prompt ? ` ${t.prompt}` : ''))
                                    .join(' | ')}
                          </span>
                          {batchProgress && (
                            <div style={{ width: '100%', height: '5px', borderRadius: '999px', background: '#e0e7ff', overflow: 'hidden', marginTop: '2px' }}>
                              <div
                                style={{
                                  width: `${batchProgress.pct}%`,
                                  height: '100%',
                                  borderRadius: '999px',
                                  background: batchProgress.error > 0 ? '#f59e0b' : '#4f46e5',
                                  transition: 'width 0.25s ease',
                                }}
                              />
                            </div>
                          )}
                        </>
                      );
                    })() : (
                      <span style={{ fontWeight: 600 }}>
                        Đang khởi tạo các luồng xử lý ({doneCount}/{tasks.length} node)...
                      </span>
                    )}
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexShrink: 0 }}>
                    <button
                      onClick={handleStopWorkflow}
                      style={{
                        padding: '6px 10px',
                        borderRadius: '8px',
                        border: 'none',
                        background: '#fee2e2',
                        color: '#dc2626',
                        fontSize: '0.78rem',
                        fontWeight: 600,
                        cursor: 'pointer',
                        whiteSpace: 'nowrap',
                      }}
                    >
                      Dừng
                    </button>
                  </div>
                </div>
              )}
            </div>
          </div>

          <WorkflowRunChatPanel
            isOpen={isRunPanelOpen}
            onToggleOpen={setIsRunPanelOpen}
            workflowId={workflowId}
            tasks={tasks}
            edges={edges}
            runState={runState}
            nodeResults={nodeResults}
            nodeSteps={nodeSteps}
            nodeMeta={nodeMeta}
            isRunning={isRunning}
            workflowRuns={workflowRuns}
            selectedRunId={selectedRunId}
            onSelectRun={handleSelectRun}
            onRetryFromNode={handleRetryFromNode}
            onPreviewFile={(file) => setPreviewFile(file)}
            onOpenDubbingPreview={workflowId === 'video-dubbing-online' ? () => setShowPreviewModal(true) : undefined}
            apiBase={apiBase}
            formatRunLabel={formatRunLabel}
          />
        </div>
      </div>

      <style
        dangerouslySetInnerHTML={{
          __html: `
        .toolbar-btn {
          background: rgba(255,255,255,0.05);
          border: 1px solid var(--border-color);
          color: var(--text-secondary);
          padding: 6px 12px;
          border-radius: 6px;
          font-size: 0.85rem;
          cursor: pointer;
          transition: all 0.2s;
        }
        .toolbar-btn:hover:not(:disabled) {
          background: rgba(255,255,255,0.1);
          color: #fff;
        }
        .toolbar-btn:disabled {
          opacity: 0.5;
          cursor: not-allowed;
        }
        @keyframes spin {
          to { transform: rotate(360deg); }
        }
      `,
        }}
      />

      <WorkflowResultModal
        isOpen={showResultModal}
        workflowId={workflowId}
        tasks={tasks}
        runState={runState}
        nodeResults={nodeResults}
        nodeSteps={nodeSteps}
        nodeMeta={nodeMeta}
        isRunning={isRunning}
        isLiveRunSelected={isRunning && (!activeRunIdRef.current || selectedRunId === activeRunIdRef.current)}
        workflowRuns={workflowRuns}
        selectedRunId={selectedRunId}
        selectedResultNodeId={selectedResultNodeId}
        apiBase={apiBase}
        onSelectRun={handleSelectRun}
        onSelectNode={(nodeId) => setSelectedResultNodeId(nodeId)}
        onPreviewFile={(file) => setPreviewFile(file)}
        onOpenDubbingPreview={
          workflowId === 'video-dubbing-online'
            ? () => {
                setShowResultModal(false);
                setShowPreviewModal(true);
                setSelectedResultNodeId(null);
              }
            : undefined
        }
        onClose={() => {
          setShowResultModal(false);
          setSelectedResultNodeId(null);
        }}
      />

      <UniversalNodeInspector
        task={editingTask}
        isOpen={!!editingTask}
        onClose={() => setEditingTask(null)}
        onUpdateTask={(updatedTask) => {
          updateTask(updatedTask.id, updatedTask);
          setEditingTask(null);
        }}
        onDeleteTask={(taskId) => {
          deleteTask(taskId);
          setEditingTask(null);
        }}
      />

      {showRunVarsModal && (
        <RunVarsModal
          workflowName={workflowName}
          extractedVarDefaults={extractedVarDefaults}
          extractedVarOptions={extractedVarOptions}
          extractedVarSchema={extractedVarSchema}
          requiredVariables={requiredVariables}
          initialVariables={runVariables}
          onClose={(latestVars) => {
            setRunVariables(latestVars);
            setShowRunVarsModal(false);
          }}
          onAlert={showAlert}
          onExecute={(latestVars) => {
            setRunVariables(latestVars);
            executeRun(latestVars);
          }}
        />
      )}

      {sharedModals}

      <WorkflowFileViewerModal file={previewFile} onClose={() => setPreviewFile(null)} />

      <DubbingPreviewModal
        isOpen={showPreviewModal}
        onClose={() => setShowPreviewModal(false)}
        workflowId={workflowId}
        runId={selectedRunId || undefined}
        videoUrl={runVariables.input_source}
        audioUrl={`temp/workflows/workflow_${workflowId}/latest/${runVariables.job_prefix || 'dubbing'}_vi_audio.mp3`}
        apiBase={apiBase}
      />
    </div>
  );
}
