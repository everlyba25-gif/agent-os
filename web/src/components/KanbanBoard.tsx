'use client';

import React, { useEffect, useState, useRef, useCallback } from 'react';
import { getApiUrl } from '../utils/api';
import { useKanbanEvents } from '../lib/useKanbanEvents';

import ProjectSidebar, { Project } from './kanban/ProjectSidebar';
import KanbanColumn, { ColumnConfig } from './kanban/KanbanColumn';
import TaskCard, { KanbanTask } from './kanban/TaskCard';
import TaskDetailModal, { AgentOption, WorkflowOption, EmployeeOption } from './kanban/TaskDetailModal';
import TaskResultModal from './kanban/TaskResultModal';
import CheckpointsModal from './kanban/CheckpointsModal';
import FileViewerModal from './kanban/FileViewerModal';
import CreateProjectModal from './kanban/CreateProjectModal';
import CreatePhaseModal from './kanban/CreatePhaseModal';
import CreateFeatureModal from './kanban/CreateFeatureModal';
import TaskWorkspaceDrawer from './kanban/TaskWorkspaceDrawer';

import 'katex/dist/katex.min.css';

interface KanbanBoardProps {
  onBack?: () => void;
  isSidebarCollapsed?: boolean;
  isAgentMode?: boolean;
  selectedProjectId?: number | null;
  selectedPhaseId?: number | null;
  selectedFeatureId?: number | null;
  hideSidebar?: boolean;
}

export default function KanbanBoard({
  onBack,
  isSidebarCollapsed = false,
  isAgentMode = false,
  selectedProjectId: initialProjectId = null,
  selectedPhaseId: propPhaseId = null,
  selectedFeatureId: propFeatureId = null,
  hideSidebar = false
}: KanbanBoardProps) {
  const [projects, setProjects] = useState<Project[]>([]);
  const [agents, setAgents] = useState<AgentOption[]>([]);
  const [workflows, setWorkflows] = useState<WorkflowOption[]>([]);
  const [employees, setEmployees] = useState<EmployeeOption[]>([]);
  const [selectedProjectId, setSelectedProjectId] = useState<number | null>(initialProjectId);

  useEffect(() => {
    if (initialProjectId !== null) {
      setSelectedProjectId(initialProjectId);
    }
  }, [initialProjectId]);
  const [tasks, setTasks] = useState<KanbanTask[]>([]);
  const [connected, setConnected] = useState<boolean | null>(null);
  const [activeTask, setActiveTask] = useState<KanbanTask | null>(null);
  const activeTaskIdRef = useRef<number | null>(null);

  // Agent Filter State for Agent Personal Kanban
  const [selectedAgentFilter, setSelectedAgentFilter] = useState<string>('ALL');

  const agentFilterOptions = [
    { id: 'ALL', label: 'Tất cả Tác nhân', avatar: '🌐' },
    { id: '@lead_pm', label: 'Lead PM (AI)', avatar: '👑' },
    { id: '@researcher', label: 'Researcher', avatar: '🔍' },
    { id: '@developer', label: 'Developer', avatar: '💻' },
    { id: '@qa', label: 'Sarah (QA)', avatar: '🧪' },
    { id: '@human', label: 'Founder / User', avatar: '👤' },
  ];

  // Quick task creation state
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [newTitle, setNewTitle] = useState('');
  const [newDesc, setNewDesc] = useState('');

  // AI Command Bar State
  const [aiCommand, setAiCommand] = useState('');
  const [aiLog, setAiLog] = useState<any | null>(null);
  const [aiRunning, setAiRunning] = useState(false);

  // Modal States
  const [showCreateProject, setShowCreateProject] = useState(false);
  const [suggestedDocs, setSuggestedDocs] = useState<Array<{ id: number; filename: string }>>([]);
  const [loadingDocs, setLoadingDocs] = useState(false);

  // Workflow Traces
  const [workflowTraces, setWorkflowTraces] = useState<Record<number, { done: number; total: number }>>({});

  // Checkpoints & Results Modals
  const [showCheckpointsModal, setShowCheckpointsModal] = useState(false);
  const [currentCheckpointsTask, setCurrentCheckpointsTask] = useState<KanbanTask | null>(null);
  const [checkpointsData, setCheckpointsData] = useState<any[]>([]);

  const [showResultModal, setShowResultModal] = useState(false);
  const [currentResultTask, setCurrentResultTask] = useState<KanbanTask | null>(null);

  // File Content Viewer Modal State
  const [showFileModal, setShowFileModal] = useState(false);
  const [fileViewerPath, setFileViewerPath] = useState('');
  const [fileViewerContent, setFileViewerContent] = useState('');
  const [fileViewerLoading, setFileViewerLoading] = useState(false);

  // Multi-Agent Workspace Drawer & Phases State
  const [workspaceTaskId, setWorkspaceTaskId] = useState<number | null>(null);
  const [phases, setPhases] = useState<any[]>([]);

  // Phase & Feature Modals
  const [showCreatePhase, setShowCreatePhase] = useState(false);
  const [selectedPhaseId, setSelectedPhaseId] = useState<number | null>(propPhaseId || null);
  const [selectedFeatureId, setSelectedFeatureId] = useState<number | null>(propFeatureId || null);
  const [features, setFeatures] = useState<any[]>([]);
  const [showCreateFeature, setShowCreateFeature] = useState(false);
  const [editingFeature, setEditingFeature] = useState<any | null>(null);
  const [featureSuccessMsg, setFeatureSuccessMsg] = useState('');

  const containerRef = useRef<HTMLDivElement>(null);

  const fetchProjects = async () => {
    try {
      const categoryParam = isAgentMode ? 'personal' : 'company';
      const res = await fetch(getApiUrl(`/kanban/projects?category=${categoryParam}`));
      if (res.ok) {
        const data = await res.json();
        const rawList = Array.isArray(data) ? data : (data.projects || []);
        const projectList = rawList.filter((p: any) => {
          const name = p.name || '';
          const lower = name.toLowerCase();
          return !name.startsWith('C-DB-') && !name.startsWith('P-DB-') && !lower.startsWith('test_') && !lower.startsWith('test-');
        });
        setProjects(projectList);
        if (projectList.length > 0) {
          if (selectedProjectId === null || !projectList.some((p: any) => p.id === selectedProjectId)) {
            setSelectedProjectId(projectList[0].id);
          }
        } else {
          setSelectedProjectId(null);
        }
      }
    } catch (e) {
      console.error('Failed to fetch projects', e);
    }
  };

  const fetchAgents = async () => {
    try {
      const res = await fetch(getApiUrl('/api/profiles'));
      if (res.ok) {
        const data = await res.json();
        setAgents(data.profiles || []);
      }
    } catch (e) {
      console.error('Failed to fetch agents', e);
    }
  };

  const fetchWorkflows = async () => {
    try {
      const res = await fetch(getApiUrl('/api/workflows/'));
      if (res.ok) {
        const data = await res.json();
        setWorkflows(data.workflows || []);
      }
    } catch (e) {
      console.error('Failed to fetch workflows', e);
    }
  };

  const fetchEmployees = async () => {
    try {
      const res = await fetch(getApiUrl('/employees'));
      if (res.ok) {
        const data = await res.json();
        setEmployees(data.employees || []);
      }
    } catch (e) {
      console.error('Failed to fetch employees', e);
    }
  };

  const fetchTasks = useCallback(async () => {
    try {
      const categoryParam = isAgentMode ? 'personal' : 'company';
      const activeProjId = initialProjectId !== null ? initialProjectId : selectedProjectId;
      if (projects.length === 0 && activeProjId === null && !isAgentMode) {
        setTasks([]);
        setConnected(true);
        return;
      }
      let url = getApiUrl(`/kanban/tasks?category=${categoryParam}`);
      if (activeProjId !== null) {
        url += `&projectId=${activeProjId}`;
      }
      if (propPhaseId !== null && propPhaseId !== undefined) {
        url += `&phaseId=${propPhaseId}`;
      }
      if (propFeatureId !== null && propFeatureId !== undefined) {
        url += `&featureId=${propFeatureId}`;
      }
      const res = await fetch(url, { signal: AbortSignal.timeout(3000) });
      if (!res.ok) throw new Error(`HTTP error! status: ${res.status}`);
      const data = await res.json();
      setTasks(data.tasks || []);
      setConnected(true);

      if (activeTaskIdRef.current !== null) {
        const updated = (data.tasks || []).find((t: KanbanTask) => t.id === activeTaskIdRef.current);
        if (updated) {
          setActiveTask(updated);
        }
      }

      // Fetch traces for running workflow tasks
      const newTraces: Record<number, { done: number; total: number }> = {};
      const runningWorkflowTasks = (data.tasks || []).filter(
        (t: KanbanTask) => t.status === 'running' && t.assigned_agent?.startsWith('workflow:')
      );

      await Promise.all(
        runningWorkflowTasks.map(async (t: KanbanTask) => {
          const crewId = t.assigned_agent!.replace('workflow:', '');
          try {
            const resTrace = await fetch(getApiUrl(`/api/workflows/${crewId}/trace`));
            if (resTrace.ok) {
              const traceData = await resTrace.json();
              const nodes = traceData.nodes || [];
              if (nodes.length > 0) {
                const doneCount = nodes.filter((n: any) => n.status === 'done' || n.status === 'error' || n.status === 'skipped').length;
                newTraces[t.id] = { done: doneCount, total: nodes.length };
              }
            }
          } catch (e) {}
        })
      );
      setWorkflowTraces((prev) => ({ ...prev, ...newTraces }));
    } catch (e) {
      setConnected(false);
    }
  }, [isAgentMode, initialProjectId, selectedProjectId, projects.length, propPhaseId, propFeatureId]);

  // Real-time Server-Sent Events listener for live multi-agent task sync
  useKanbanEvents(
    useCallback(() => {
      fetchTasks();
    }, [fetchTasks]),
    selectedProjectId || undefined
  );

  const fetchPhases = async () => {
    if (!selectedProjectId) {
      setPhases([]);
      setFeatures([]);
      return;
    }
    try {
      const res = await fetch(getApiUrl(`/kanban/projects/${selectedProjectId}/phases`));
      if (res.ok) {
        const d = await res.json();
        const loadedPhases = d.phases || [];
        setPhases(loadedPhases);

        // Fetch all features for all loaded phases to populate the sidebar tree
        const allFeats: any[] = [];
        for (const p of loadedPhases) {
          try {
            const fRes = await fetch(getApiUrl(`/kanban/phases/${p.id}/features`));
            if (fRes.ok) {
              const fData = await fRes.json();
              allFeats.push(...(fData.features || []));
            }
          } catch {
            // ignore
          }
        }
        setFeatures(allFeats);
      }
    } catch (e) {
      console.warn('Failed to fetch phases and features', e);
    }
  };

  useEffect(() => {
    fetchProjects();
    fetchAgents();
    fetchWorkflows();
    fetchEmployees();
  }, []);

  useEffect(() => {
    fetchTasks();
    fetchPhases();
    const interval = setInterval(() => {
      fetchTasks();
      fetchPhases();
    }, 5000);
    return () => clearInterval(interval);
  }, [connected, selectedProjectId, activeTask?.id, propPhaseId, propFeatureId, selectedPhaseId, selectedFeatureId]);

  const handleCreateProject = async (name: string, description: string) => {
    try {
      const category = isAgentMode ? 'personal' : 'company';
      const res = await fetch(getApiUrl('/kanban/projects'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name, description, category }),
      });
      if (res.ok) {
        const data = await res.json();
        await fetchProjects();
        if (data.id) setSelectedProjectId(data.id);
      }
    } catch (e) {
      console.error('Failed to create project', e);
    }
  };

  const handleCreatePhase = async (name: string) => {
    if (!selectedProjectId) return;
    const orderIndex = phases.length + 1;
    const res = await fetch(getApiUrl(`/kanban/projects/${selectedProjectId}/phases`), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name, order_index: orderIndex }),
    });
    if (res.ok) {
      await fetchPhases();
    }
  };

  const fetchFeatures = async (phaseId: number) => {
    try {
      const res = await fetch(getApiUrl(`/kanban/phases/${phaseId}/features`));
      if (res.ok) {
        const data = await res.json();
        setFeatures(data.features || []);
      }
    } catch {
      setFeatures([]);
    }
  };

  const handleSelectPhase = (phaseId: number) => {
    if (selectedPhaseId === phaseId) {
      setSelectedPhaseId(null);
      setFeatures([]);
    } else {
      setSelectedPhaseId(phaseId);
      fetchFeatures(phaseId);
    }
  };

  const handleFeatureCreated = ({ feature, tasksCreated }: { feature: any; tasksCreated: number }) => {
    if (selectedPhaseId) fetchFeatures(selectedPhaseId);
    fetchTasks();
    if (tasksCreated > 0) {
      setFeatureSuccessMsg(`✅ Tạo thành công! Đã sinh ${tasksCreated} tasks từ pattern.`);
      setTimeout(() => setFeatureSuccessMsg(''), 4000);
    }
  };

  const handleCreateTask = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTitle.trim()) return;

    try {
      const res = await fetch(getApiUrl('/kanban/tasks'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          title: newTitle,
          description: newDesc,
          project_id: selectedProjectId,
          phase_id: propPhaseId || selectedPhaseId || undefined,
          feature_id: propFeatureId || undefined,
        }),
      });

      if (res.ok) {
        setNewTitle('');
        setNewDesc('');
        setShowCreateForm(false);
        fetchTasks();
      }
    } catch (e) {
      console.error('Failed to create task', e);
    }
  };

  const handleUpdateStatus = async (taskId: number, newStatus: string) => {
    // 1. Optimistic Update: Snapshot previous tasks and update immediately
    const prevTasks = [...tasks];
    setTasks((current) =>
      current.map((t) => (t.id === taskId ? { ...t, status: newStatus } : t))
    );

    try {
      const res = await fetch(getApiUrl(`/kanban/tasks/${taskId}/status`), {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status: newStatus }),
      });

      if (!res.ok) {
        // Rollback on server error
        setTasks(prevTasks);
        console.error('Failed to update task status on server, rolling back');
      }
    } catch (e) {
      // Rollback on network error
      setTasks(prevTasks);
      console.error('Network error updating status, rolling back', e);
    }
  };

  const handleSaveTaskEdit = async (taskId: number, title: string, description: string) => {
    try {
      const res = await fetch(getApiUrl(`/kanban/tasks/${taskId}`), {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title, description }),
      });

      if (res.ok) {
        fetchTasks();
      }
    } catch (e) {
      console.error('Failed to edit task title/description', e);
    }
  };

  const handleToggleAutopilot = async (taskId: number, currentAutopilot: boolean) => {
    try {
      const newAutopilot = !currentAutopilot;
      const res = await fetch(getApiUrl(`/kanban/tasks/${taskId}/autopilot`), {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ autopilot: newAutopilot, trigger_now: true }),
      });

      if (res.ok) {
        fetchTasks();
      }
    } catch (e) {
      console.error('Failed to toggle autopilot', e);
    }
  };

  const handleAssignAgent = async (taskId: number, agentName: string, assigneeId?: string, isHumanTask?: boolean) => {
    try {
      const res = await fetch(getApiUrl(`/kanban/tasks/${taskId}/assign_agent`), {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          agent_name: agentName || null,
          assignee_id: assigneeId || null,
          is_human_task: isHumanTask ?? false
        }),
      });
      if (res.ok) fetchTasks();
    } catch (e) {
      console.error('Failed to assign agent', e);
    }
  };

  const handleAssignWorkflow = async (taskId: number, workflowId: string) => {
    try {
      const res = await fetch(getApiUrl(`/kanban/tasks/${taskId}/assign_workflow`), {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ workflow_id: workflowId }),
      });
      if (res.ok) fetchTasks();
    } catch (e) {
      console.error('Failed to assign workflow', e);
    }
  };

  const handleDecomposeTask = async (taskId: number) => {
    try {
      const res = await fetch(getApiUrl(`/kanban/tasks/${taskId}/decompose`), { method: 'POST' });
      if (res.ok) fetchTasks();
    } catch (e) {
      console.error('Failed to decompose task', e);
    }
  };

  const handleToggleChecklistItem = async (taskId: number, index: number) => {
    if (!activeTask) return;
    try {
      const currentList = activeTask.checklist ? JSON.parse(activeTask.checklist) : [];
      if (0 <= index && index < currentList.length) {
        currentList[index].done = !currentList[index].done;
        const res = await fetch(getApiUrl(`/kanban/tasks/${taskId}/checklist`), {
          method: 'PUT',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ checklist: currentList }),
        });
        if (res.ok) fetchTasks();
      }
    } catch (e) {
      console.error('Failed to toggle checklist item', e);
    }
  };

  const handleUploadDocument = async (file: File) => {
    if (!activeProject || !activeTask) return;
    try {
      const projRes = await fetch(getApiUrl('/api/projects'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: activeProject.name, description: activeProject.description || '' }),
      });
      if (!projRes.ok) throw new Error('Failed to create doc project');
      const projData = await projRes.json();
      const docProjectId = projData.id;

      const formData = new FormData();
      formData.append('project_id', docProjectId.toString());
      formData.append('file', file);

      const uploadRes = await fetch(getApiUrl('/api/documents/upload'), {
        method: 'POST',
        body: formData,
      });
      if (!uploadRes.ok) throw new Error('Failed to upload document');
      const docData = await uploadRes.json();

      if (docData.id) {
        await fetch(getApiUrl(`/api/documents/${docData.id}/process`), { method: 'POST' });
      }

      const resDocs = await fetch(getApiUrl(`/kanban/tasks/${activeTask.id}/suggested-docs`));
      if (resDocs.ok) {
        const dataDocs = await resDocs.json();
        setSuggestedDocs(dataDocs.documents || []);
      }
    } catch (e) {
      console.error('Failed to upload document', e);
    }
  };

  const handleRunAiCommand = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!aiCommand.trim()) return;

    setAiRunning(true);
    setAiLog(null);
    try {
      const res = await fetch(getApiUrl('/kanban/tasks/command'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ command: aiCommand, project_id: selectedProjectId }),
      });
      if (res.ok) {
        const data = await res.json();
        setAiLog(data.parsed);
        setAiCommand('');
        fetchTasks();
      }
    } catch (e) {
      console.error('Failed to execute AI command', e);
    } finally {
      setAiRunning(false);
    }
  };

  const openTaskModal = async (task: KanbanTask) => {
    setActiveTask(task);
    activeTaskIdRef.current = task.id;
    setLoadingDocs(true);
    setSuggestedDocs([]);

    try {
      const resDocs = await fetch(getApiUrl(`/kanban/tasks/${task.id}/suggested-docs`), {
        signal: AbortSignal.timeout(3000),
      });
      if (resDocs.ok) {
        const dataDocs = await resDocs.json();
        setSuggestedDocs(dataDocs.documents || []);
      }
    } catch (e) {
      console.warn('Failed to fetch suggested docs for task', task.id, e);
      setSuggestedDocs([]);
    } finally {
      setLoadingDocs(false);
    }
  };

  const closeTaskModal = () => {
    setActiveTask(null);
    activeTaskIdRef.current = null;
  };

  const openCheckpointsModal = async (task: KanbanTask) => {
    setCurrentCheckpointsTask(task);
    setShowCheckpointsModal(true);
    try {
      const res = await fetch(getApiUrl(`/kanban/tasks/${task.id}/checkpoints`), {
        signal: AbortSignal.timeout(3000),
      });
      if (res.ok) {
        const data = await res.json();
        setCheckpointsData(data.checkpoints || []);
      }
    } catch (e) {
      console.warn('Failed to fetch checkpoints', e);
      setCheckpointsData([]);
    }
  };

  const openResultModal = (task: KanbanTask) => {
    setCurrentResultTask(task);
    setShowResultModal(true);
  };

  const openFileViewer = async (filePath: string, taskId?: number) => {
    setFileViewerPath(filePath);
    setFileViewerContent('');
    setShowFileModal(true);
    setFileViewerLoading(true);
    try {
      let url = `/kanban/read-file?path=${encodeURIComponent(filePath)}`;
      if (taskId) {
        url += `&task_id=${taskId}`;
      }
      const res = await fetch(getApiUrl(url), {
        signal: AbortSignal.timeout(4000),
      });
      if (res.ok) {
        const data = await res.json();
        setFileViewerContent(data.content);
      } else {
        const err = await res.json();
        setFileViewerContent(`> ❌ Không thể đọc file: ${err.detail || res.statusText}`);
      }
    } catch (e) {
      setFileViewerContent('> ❌ Lỗi kết nối khi đọc file.');
    } finally {
      setFileViewerLoading(false);
    }
  };

  const handleDragStart = (e: React.DragEvent, taskId: number) => {
    e.dataTransfer.setData('text/plain', taskId.toString());
  };

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
  };

  const handleDrop = (e: React.DragEvent, status: string) => {
    e.preventDefault();
    const taskIdStr = e.dataTransfer.getData('text/plain');
    if (taskIdStr) {
      const taskId = parseInt(taskIdStr, 10);
      handleUpdateStatus(taskId, status);
    }
  };

  // Mouse Drag Panning (Click & Drag Horizontal Scroll)
  const [isPanning, setIsPanning] = useState(false);
  const [panStartX, setPanStartX] = useState(0);
  const [panScrollLeft, setPanScrollLeft] = useState(0);

  const handlePanMouseDown = (e: React.MouseEvent<HTMLDivElement>) => {
    const target = e.target as HTMLElement;
    if (
      target.closest('button') ||
      target.closest('input') ||
      target.closest('textarea') ||
      target.closest('select') ||
      target.closest('.task-card')
    ) {
      return;
    }
    setIsPanning(true);
    if (containerRef.current) {
      setPanStartX(e.clientX);
      setPanScrollLeft(containerRef.current.scrollLeft);
    }
  };

  const handlePanMouseMove = (e: React.MouseEvent<HTMLDivElement>) => {
    if (!isPanning || !containerRef.current) return;
    e.preventDefault();
    const deltaX = e.clientX - panStartX;
    containerRef.current.scrollLeft = panScrollLeft - deltaX;
  };

  const handlePanMouseUpOrLeave = () => {
    setIsPanning(false);
  };

  // Native non-passive wheel listener for smooth horizontal scrolling
  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;

    const handleNativeWheel = (e: WheelEvent) => {
      const target = e.target as HTMLElement;
      const cardList = target.closest('.column-card-list') as HTMLElement | null;

      if (Math.abs(e.deltaY) > Math.abs(e.deltaX)) {
        if (cardList) {
          const isScrollable = cardList.scrollHeight > cardList.clientHeight;
          const isAtTop = cardList.scrollTop === 0 && e.deltaY < 0;
          const isAtBottom = Math.ceil(cardList.scrollTop + cardList.clientHeight) >= cardList.scrollHeight && e.deltaY > 0;
          
          if (isScrollable && !isAtTop && !isAtBottom) {
            return;
          }
        }
        e.preventDefault();
        el.scrollLeft += e.deltaY * 1.2;
      }
    };

    el.addEventListener('wheel', handleNativeWheel, { passive: false });
    return () => el.removeEventListener('wheel', handleNativeWheel);
  }, []);

  const displayTasks = tasks.filter((t) => {
    // Strictly filter by feature if propFeatureId is specified
    if (propFeatureId !== null && propFeatureId !== undefined) {
      if (t.feature_id !== propFeatureId) return false;
    } else if (propPhaseId !== null && propPhaseId !== undefined) {
      // Filter by phase if propPhaseId is specified
      if (t.phase_id !== propPhaseId) return false;
    } else if (!hideSidebar) {
      if (selectedFeatureId !== null) {
        if (t.feature_id !== selectedFeatureId) return false;
      } else if (selectedPhaseId !== null) {
        if (t.phase_id !== selectedPhaseId) return false;
      }
    }

    if (!isAgentMode || selectedAgentFilter === 'ALL') return true;
    if (selectedAgentFilter === '@human') return t.assigned_agent?.includes('human') || t.assigned_agent === '@human';
    return t.assigned_agent === selectedAgentFilter;
  });

  const columns: ColumnConfig[] = [
    { id: 'todo', title: 'To Do', count: displayTasks.filter((t) => t.status === 'todo').length },
    { id: 'ready', title: 'Ready', count: displayTasks.filter((t) => t.status === 'ready').length },
    { id: 'running', title: 'Running', count: displayTasks.filter((t) => t.status === 'running').length },
    { id: 'blocked', title: 'Blocked', count: displayTasks.filter((t) => t.status === 'blocked').length },
    { id: 'done', title: 'Done', count: displayTasks.filter((t) => t.status === 'done').length },
  ];

  const activeProject = projects.find((p) => p.id === selectedProjectId);

  return (
    <div style={{ display: 'flex', width: '100%', height: '100%', background: 'var(--bg-color)', overflow: 'hidden', fontFamily: 'Inter, system-ui, sans-serif' }}>
      {/* Project Sidebar with Tree Structure */}
      {!hideSidebar && (
        <ProjectSidebar
          projects={projects}
          selectedProjectId={selectedProjectId}
          onSelectProject={(id) => {
            setSelectedProjectId(id);
            setSelectedPhaseId(null);
            setSelectedFeatureId(null);
          }}
          onOpenCreateProject={() => setShowCreateProject(true)}
          phases={phases}
          features={features}
          selectedPhaseId={selectedPhaseId}
          selectedFeatureId={selectedFeatureId}
          onSelectPhase={(phaseId) => {
            setSelectedPhaseId(phaseId);
            if (phaseId === null) setSelectedFeatureId(null);
          }}
          onSelectFeature={(featId, phaseId) => {
            setSelectedFeatureId(featId);
            if (phaseId) setSelectedPhaseId(phaseId);
          }}
          onOpenCreatePhase={() => setShowCreatePhase(true)}
          onOpenCreateFeature={(phaseId) => {
            if (phaseId) setSelectedPhaseId(phaseId);
            setShowCreateFeature(true);
          }}
          tasks={tasks}
          isSidebarCollapsed={isSidebarCollapsed}
          onBack={onBack}
        />
      )}

      {/* Main Board Content */}
      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', height: '100%', overflow: 'hidden', minWidth: 0 }}>
        {/* Header Bar */}
        {!hideSidebar && (
          <div style={{ height: '57px', padding: '0 24px', borderBottom: '1px solid var(--border-color)', display: 'flex', justifyContent: 'space-between', alignItems: 'center', background: 'var(--header-bg)', flexShrink: 0 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
              <h1 style={{ margin: 0, fontSize: '1.05rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                {isAgentMode ? (
                  `📋 Kanban Tác Nhân${selectedAgentFilter !== 'ALL' ? `: ${selectedAgentFilter}` : ''}`
                ) : (
                  `📋 ${activeProject ? activeProject.name : 'Dự Án Kanban'}`
                )}
              </h1>
              <span style={{ fontSize: '0.84rem', color: 'var(--text-secondary)', fontWeight: 500 }}>
                ({displayTasks.length} công việc)
              </span>
            </div>

            <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
              {selectedPhaseId && (
                <button
                  onClick={() => setShowCreateFeature(true)}
                  style={{
                    padding: '6px 12px',
                    borderRadius: '6px',
                    border: '1px solid rgba(59, 130, 246, 0.3)',
                    background: 'rgba(59, 130, 246, 0.08)',
                    color: '#2563eb',
                    fontWeight: 600,
                    fontSize: '0.82rem',
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '4px'
                  }}
                >
                  + Chức năng
                </button>
              )}

              {isAgentMode && (
                <div style={{ display: 'flex', alignItems: 'center', gap: '6px', background: 'var(--panel-bg)', padding: '3px 10px', borderRadius: '8px', border: '1px solid var(--border-color)' }}>
                  <span style={{ fontSize: '0.82rem', fontWeight: 600, color: 'var(--text-secondary)' }}>👤 Lọc Agent:</span>
                  <select
                    value={selectedAgentFilter}
                    onChange={(e) => setSelectedAgentFilter(e.target.value)}
                    style={{ padding: '4px 8px', borderRadius: '6px', border: '1px solid var(--border-color)', background: 'var(--bg-color)', color: 'var(--text-primary)', fontSize: '0.82rem', fontWeight: 600, cursor: 'pointer' }}
                  >
                    {agentFilterOptions.map((opt) => (
                      <option key={opt.id} value={opt.id}>
                        {opt.avatar} {opt.label}
                      </option>
                    ))}
                  </select>
                </div>
              )}

              <button
                onClick={() => setShowCreateForm(true)}
                style={{ padding: '8px 16px', borderRadius: '8px', border: 'none', background: 'var(--accent-color)', color: '#fff', fontWeight: 600, fontSize: '0.85rem', cursor: 'pointer' }}
              >
                + Tạo Task Mới
              </button>
            </div>
          </div>
        )}

        {/* AI Command Bar */}
        {!hideSidebar && (
          <div style={{ padding: '12px 24px', borderBottom: '1px solid var(--border-color)', background: 'var(--panel-bg)', display: 'flex', gap: '12px', alignItems: 'center', flexShrink: 0 }}>
            <form onSubmit={handleRunAiCommand} style={{ display: 'flex', gap: '10px', flex: 1 }}>
              <input
                type="text"
                value={aiCommand}
                onChange={(e) => setAiCommand(e.target.value)}
                placeholder="🪄 Nhập lệnh AI (ví dụ: 'tạo task Phân tích số liệu và tự động phân rã')..."
                style={{ flex: 1, padding: '8px 14px', borderRadius: '8px', border: '1px solid var(--border-color)', background: 'var(--bg-color)', color: 'var(--text-primary)', fontSize: '0.88rem' }}
              />
              <button
                type="submit"
                disabled={aiRunning}
                style={{ padding: '8px 18px', borderRadius: '8px', border: 'none', background: 'var(--accent-color)', color: '#fff', fontWeight: 600, fontSize: '0.85rem', cursor: 'pointer' }}
              >
                {aiRunning ? 'Đang xử lý...' : 'Chạy lệnh'}
              </button>
            </form>
          </div>
        )}

        {/* Quick Task Creation Popup Form */}
        {showCreateForm && (
          <div style={{ padding: '16px 24px', borderBottom: '1px solid var(--border-color)', background: 'var(--header-bg)', display: 'flex', gap: '12px', alignItems: 'flex-start', flexShrink: 0 }}>
            <form onSubmit={handleCreateTask} style={{ display: 'flex', flexDirection: 'column', gap: '10px', flex: 1 }}>
              <input
                type="text"
                required
                value={newTitle}
                onChange={(e) => setNewTitle(e.target.value)}
                placeholder="Tiêu đề task mới..."
                style={{ padding: '8px 12px', borderRadius: '6px', border: '1px solid var(--border-color)', background: 'var(--bg-color)', color: 'var(--text-primary)', fontSize: '0.9rem' }}
              />
              <textarea
                value={newDesc}
                onChange={(e) => setNewDesc(e.target.value)}
                rows={2}
                placeholder="Mô tả công việc..."
                style={{ padding: '8px 12px', borderRadius: '6px', border: '1px solid var(--border-color)', background: 'var(--bg-color)', color: 'var(--text-primary)', fontSize: '0.85rem', resize: 'vertical' }}
              />
              <div style={{ display: 'flex', gap: '8px', justifyContent: 'flex-end' }}>
                <button type="button" onClick={() => setShowCreateForm(false)} style={{ padding: '6px 12px', borderRadius: '6px', border: '1px solid var(--border-color)', background: 'transparent', color: 'var(--text-primary)', fontSize: '0.8rem', cursor: 'pointer' }}>
                  Hủy
                </button>
                <button type="submit" style={{ padding: '6px 16px', borderRadius: '6px', border: 'none', background: 'var(--accent-color)', color: '#fff', fontWeight: 600, fontSize: '0.8rem', cursor: 'pointer' }}>
                  Tạo Task
                </button>
              </div>
            </form>
          </div>
        )}
        <div
          ref={containerRef}
          onMouseDown={handlePanMouseDown}
          onMouseMove={handlePanMouseMove}
          onMouseUp={handlePanMouseUpOrLeave}
          onMouseLeave={handlePanMouseUpOrLeave}
          className="kanban-scroll-container"
          style={{
            flex: 1,
            padding: '24px',
            display: 'flex',
            gap: '20px',
            overflowX: 'auto',
            overflowY: 'hidden',
            minWidth: 0,
            cursor: isPanning ? 'grabbing' : 'default',
            userSelect: isPanning ? 'none' : 'auto',
          }}
        >
          {columns.map((col) => (
            <KanbanColumn
              key={col.id}
              column={col}
              tasks={displayTasks.filter((t) => t.status === col.id)}
              onDragOver={handleDragOver}
              onDrop={handleDrop}
              onDragStart={handleDragStart}
              onOpenTaskModal={openTaskModal}
              onOpenCheckpointsModal={openCheckpointsModal}
              onOpenResultModal={openResultModal}
              runningWorkflowsMap={workflowTraces}
            />
          ))}
        </div>
      </div>

      {/* Task Detail Modal */}
      {activeTask && (
        <TaskDetailModal
          task={activeTask}
          projectName={activeProject?.name}
          agents={agents}
          workflows={workflows}
          employees={employees}
          onClose={closeTaskModal}
          onUpdateStatus={handleUpdateStatus}
          onSaveTaskEdit={handleSaveTaskEdit}
          onToggleAutopilot={handleToggleAutopilot}
          onAssignAgent={handleAssignAgent}
          onAssignWorkflow={handleAssignWorkflow}
          onDecomposeTask={handleDecomposeTask}
          onToggleChecklistItem={handleToggleChecklistItem}
          onUploadDocument={handleUploadDocument}
          suggestedDocs={suggestedDocs}
          loadingDocs={loadingDocs}
          onOpenWorkspace={(id) => setWorkspaceTaskId(id)}
        />
      )}

      {/* Result Modal */}
      {showResultModal && currentResultTask && (
        <TaskResultModal
          task={currentResultTask}
          onClose={() => setShowResultModal(false)}
          onOpenFileViewer={openFileViewer}
        />
      )}

      {/* Checkpoints Modal */}
      {showCheckpointsModal && currentCheckpointsTask && (
        <CheckpointsModal
          task={currentCheckpointsTask}
          checkpoints={checkpointsData}
          onClose={() => setShowCheckpointsModal(false)}
        />
      )}

      {/* File Content Viewer Modal */}
      {showFileModal && (
        <FileViewerModal
          filePath={fileViewerPath}
          content={fileViewerContent}
          loading={fileViewerLoading}
          onClose={() => setShowFileModal(false)}
        />
      )}

      {/* Create Project Modal */}
      {showCreateProject && (
        <CreateProjectModal
          onClose={() => setShowCreateProject(false)}
          onCreate={handleCreateProject}
        />
      )}

      {/* Create Phase Modal */}
      {showCreatePhase && (
        <CreatePhaseModal
          onClose={() => setShowCreatePhase(false)}
          onCreate={handleCreatePhase}
        />
      )}

      {/* Create or Edit Feature Modal */}
      {(showCreateFeature || editingFeature) && (selectedPhaseId || phases[0]?.id) && (
        <CreateFeatureModal
          phaseId={selectedPhaseId || phases[0]?.id}
          phaseName={phases.find(p => p.id === (selectedPhaseId || phases[0]?.id))?.name || ''}
          projectId={selectedProjectId!}
          feature={editingFeature}
          onClose={() => {
            setShowCreateFeature(false);
            setEditingFeature(null);
          }}
          onCreate={handleFeatureCreated}
          onUpdate={(updatedFeat) => {
            setFeatures(prev => prev.map(f => f.id === updatedFeat.id ? updatedFeat : f));
            setFeatureSuccessMsg(`✅ Đã cập nhật chức năng "${updatedFeat.name}"`);
            setTimeout(() => setFeatureSuccessMsg(''), 3000);
            fetchTasks();
          }}
        />
      )}

      {/* Multi-Agent Task Workspace Drawer (Human-in-the-Loop & Hand-off) */}
      {workspaceTaskId && (
        <TaskWorkspaceDrawer
          taskId={workspaceTaskId}
          onClose={() => setWorkspaceTaskId(null)}
          onTaskUpdated={() => {
            fetchTasks();
            fetchPhases();
          }}
        />
      )}

      <style jsx global>{`
        .kanban-scroll-container {
          scrollbar-width: thin !important;
          scrollbar-color: var(--accent-color) rgba(0, 0, 0, 0.08) !important;
        }
        .kanban-scroll-container::-webkit-scrollbar {
          height: 12px !important;
          display: block !important;
        }
        .kanban-scroll-container::-webkit-scrollbar-track {
          background: rgba(0, 0, 0, 0.06) !important;
          border-radius: 6px !important;
        }
        .kanban-scroll-container::-webkit-scrollbar-thumb {
          background: var(--accent-color) !important;
          border-radius: 6px !important;
          border: 2px solid var(--bg-color) !important;
        }
        .kanban-scroll-container::-webkit-scrollbar-thumb:hover {
          opacity: 0.9 !important;
        }
        @keyframes pulse {
          0% { opacity: 1; }
          50% { opacity: 0.3; }
          100% { opacity: 1; }
        }
        @keyframes spin {
          0% { transform: rotate(0deg); }
          100% { transform: rotate(360deg); }
        }
      `}</style>
    </div>
  );
}
