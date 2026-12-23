'use client';

import React, { useEffect, useMemo, useRef, useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import {
  Bot,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Clock,
  Download,
  Eye,
  FileOutput,
  FileText,
  GitBranch,
  Layers,
  Loader2,
  Maximize2,
  Menu,
  Minimize2,
  PanelRightClose,
  PanelRightOpen,
  PlayCircle,
  RotateCcw,
  SkipForward,
  Wrench,
  XCircle,
} from 'lucide-react';
import { canRerunFromNode, WorkflowEdge, WorkflowTask, WorkflowTaskStatus } from '@/lib/workflow-utils';
import { PreviewableWorkflowFile } from './WorkflowFileViewerModal';
import WorkflowNodeDetailModal from './WorkflowNodeDetailModal';
import { parseForEachProgress } from './workflowTypes';

export interface WorkflowRunSummary {
  run_id: string;
  started_at?: string;
  status?: string;
  folder?: string;
  [key: string]: any;
}

interface WorkflowRunChatPanelProps {
  isOpen: boolean;
  onToggleOpen: (open: boolean) => void;
  workflowId: string | null;
  tasks: WorkflowTask[];
  edges?: WorkflowEdge[];
  runState: Record<string, WorkflowTaskStatus>;
  nodeResults: Record<string, string>;
  nodeSteps: Record<string, any[]>;
  nodeMeta: Record<string, { duration_ms?: number; node_type?: string }>;
  isRunning: boolean;
  workflowRuns: WorkflowRunSummary[];
  selectedRunId: string | null;
  onSelectRun: (runId: string) => void;
  onRetryFromNode?: (nodeId: string) => void;
  onPreviewFile: (file: PreviewableWorkflowFile) => void;
  onOpenDubbingPreview?: () => void;
  apiBase: string;
  formatRunLabel: (run: any, idx: number, total: number) => string;
}

function getNodeTypeIcon(type: string) {
  switch (type) {
    case 'input':
      return <PlayCircle size={15} color="#10b981" />;
    case 'tool':
      return <Wrench size={15} color="#f59e0b" />;
    case 'router':
      return <GitBranch size={15} color="#8b5cf6" />;
    case 'for_each':
    case 'batch':
      return <Layers size={15} color="#0ea5e9" />;
    case 'output':
      return <FileOutput size={15} color="#ef4444" />;
    default:
      return <Bot size={15} color="#4f46e5" />;
  }
}

function getStatusBadge(status: WorkflowTaskStatus | string) {
  switch (status) {
    case 'running':
      return { label: 'Đang chạy', color: '#2563eb', dot: '#3b82f6', icon: <Loader2 size={12} className="animate-spin" /> };
    case 'done':
      return { label: 'Xong', color: '#16a34a', dot: '#22c55e', icon: <CheckCircle2 size={12} /> };
    case 'error':
      return { label: 'Lỗi', color: '#dc2626', dot: '#ef4444', icon: <XCircle size={12} /> };
    case 'aborted':
      return { label: 'Dừng', color: '#d97706', dot: '#f59e0b', icon: <XCircle size={12} /> };
    case 'skipped':
      return { label: 'Bỏ qua', color: '#64748b', dot: '#94a3b8', icon: <SkipForward size={12} /> };
    default:
      return { label: 'Chờ', color: '#94a3b8', dot: '#cbd5e1', icon: <Clock size={12} /> };
  }
}

export default function WorkflowRunChatPanel({
  isOpen,
  onToggleOpen,
  workflowId,
  tasks,
  edges = [],
  runState,
  nodeResults,
  nodeSteps,
  nodeMeta,
  isRunning,
  workflowRuns,
  selectedRunId,
  onSelectRun,
  onRetryFromNode,
  onPreviewFile,
  onOpenDubbingPreview,
  apiBase,
  formatRunLabel,
}: WorkflowRunChatPanelProps) {
  const [showSessionsMenu, setShowSessionsMenu] = useState(false);
  const [expandedNodes, setExpandedNodes] = useState<Record<string, boolean>>({});
  const [panelWidth, setPanelWidth] = useState<number>(440);
  const [isMaximized, setIsMaximized] = useState<boolean>(false);
  const [isResizing, setIsResizing] = useState<boolean>(false);
  const [runArtifacts, setRunArtifacts] = useState<Array<{ url: string; name: string; ext: string; size?: number }>>([]);
  const [openMenu, setOpenMenu] = useState<{
    nodeId: string;
    top: number;
    left: number;
    flipped: boolean;
  } | null>(null);
  const [detailNodeId, setDetailNodeId] = useState<string | null>(null);
  const menuRef = useRef<HTMLDivElement | null>(null);
  const menuTriggerRef = useRef<HTMLButtonElement | null>(null);

  const handleStartResize = (e: React.MouseEvent) => {
    e.preventDefault();
    if (isMaximized) return;
    setIsResizing(true);
    const startX = e.clientX;
    const startWidth = panelWidth;
    const prevUserSelect = document.body.style.userSelect;
    document.body.style.userSelect = 'none';

    const onMouseMove = (ev: MouseEvent) => {
      const delta = startX - ev.clientX;
      const maxAllowed = Math.max(480, Math.floor(window.innerWidth * 0.8));
      const nextWidth = Math.min(maxAllowed, Math.max(320, startWidth + delta));
      setPanelWidth(nextWidth);
    };

    const onMouseUp = () => {
      setIsResizing(false);
      document.body.style.userSelect = prevUserSelect;
      window.removeEventListener('mousemove', onMouseMove);
      window.removeEventListener('mouseup', onMouseUp);
    };

    window.addEventListener('mousemove', onMouseMove);
    window.addEventListener('mouseup', onMouseUp);
  };

  // Auto-expand running nodes and completed output nodes
  useEffect(() => {
    setExpandedNodes((prev) => {
      const next = { ...prev };
      let changed = false;
      tasks.forEach((t) => {
        const st = runState[t.id];
        if (st === 'running' && prev[t.id] === undefined) {
          next[t.id] = true;
          changed = true;
        } else if (t.type === 'output' && st === 'done' && prev[t.id] === undefined) {
          next[t.id] = true;
          changed = true;
        }
      });
      return changed ? next : prev;
    });
  }, [tasks, runState]);

  // Reset collapse state & close menus when switching run session
  useEffect(() => {
    const initial: Record<string, boolean> = {};
    tasks.forEach((t) => {
      const st = runState[t.id];
      if (st === 'running' || st === 'error' || (t.type === 'output' && st === 'done')) {
        initial[t.id] = true;
      }
    });
    setExpandedNodes(initial);
    setOpenMenu(null);
    setDetailNodeId(null);
  }, [selectedRunId]);

  useEffect(() => {
    if (!openMenu) return;

    const handlePointerDown = (e: PointerEvent) => {
      const target = e.target as Node | null;
      if (menuRef.current?.contains(target) || menuTriggerRef.current?.contains(target)) {
        return;
      }
      setOpenMenu(null);
    };

    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        e.preventDefault();
        setOpenMenu(null);
        menuTriggerRef.current?.focus();
      } else if (e.key === 'Tab') {
        setOpenMenu(null);
      }
    };

    document.addEventListener('pointerdown', handlePointerDown);
    window.addEventListener('keydown', handleKeyDown);
    return () => {
      document.removeEventListener('pointerdown', handlePointerDown);
      window.removeEventListener('keydown', handleKeyDown);
    };
  }, [openMenu]);

  const visibleTasks = useMemo(() => {
    const active = tasks.filter((t) => {
      const st = runState[t.id];
      return st && st !== 'idle';
    });
    return active.length > 0 ? active : tasks;
  }, [tasks, runState]);

  const currentRunIndex = selectedRunId ? workflowRuns.findIndex((r) => r.run_id === selectedRunId) : -1;
  const currentRunObj = currentRunIndex >= 0 ? workflowRuns[currentRunIndex] : null;
  const doneSignature = useMemo(
    () => tasks.map((t) => `${t.id}:${runState[t.id] || ''}`).join('|'),
    [tasks, runState]
  );

  useEffect(() => {
    if (!workflowId || !selectedRunId) {
      setRunArtifacts([]);
      return;
    }
    let cancelled = false;
    fetch(`${apiBase}/api/workflows/${encodeURIComponent(workflowId)}/artifacts?run_id=${encodeURIComponent(selectedRunId)}`)
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (cancelled || !data || !Array.isArray(data.artifacts)) return;
        setRunArtifacts(
          data.artifacts.map((a: any) => ({
            url: `${apiBase}${a.url}`,
            name: a.name,
            ext: a.ext,
            size: typeof a.size === 'number' ? a.size : undefined,
          }))
        );
      })
      .catch(() => {
        if (!cancelled) setRunArtifacts([]);
      });
    return () => {
      cancelled = true;
    };
  }, [apiBase, workflowId, selectedRunId, isRunning, doneSignature]);

  const resolveTempUrl = (clean: string) => {
    if (/^https?:\/\//i.test(clean)) return clean;
    const tempIdx = clean.indexOf('temp/');
    if (tempIdx !== -1) {
      return `${apiBase}/${clean.slice(tempIdx)}`;
    }
    const cleanWf = String(workflowId || '')
      .replace(/^workflows_/, '')
      .replace(/^workflow_/, '')
      .replace(/^workflow-/, '');
    const runFolder = currentRunObj?.folder_name || currentRunObj?.folder;
    const folderPart = runFolder ? `runs/${runFolder}` : 'latest';
    const fileName = clean.replace(/^\.\//, '');
    return `${apiBase}/temp/workflows/workflow_${cleanWf}/${folderPart}/${fileName}`;
  };

  const formatBytes = (bytes?: number) => {
    if (bytes === undefined || bytes === null) return '';
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  const extractDocItems = (resultVal: string, stepsList: any[], isOutputNode: boolean) => {
    const stepsText = (stepsList || []).map((s: any) => `${s?.input || ''} ${s?.output || ''}`).join('\n');
    const combined = `${stepsText}\n${resultVal || ''}`.trim();
    const docItems: Array<{ url: string; name: string; ext: string; size?: number }> = [];

    const seen = new Set<string>();
    const byName = new Map<string, number>();
    const DOC_RE = /\.(md|txt|json|csv|tsv|html|htm|xml|yaml|yml|log|pdf|docx|epub|xlsx|pptx|png|jpg|jpeg|webp|gif|svg|bmp|py|js|ts|sql)(\?.*)?$/i;

    const addDoc = (raw: string, size?: number) => {
      const clean = raw.trim().replace(/[),.;'"]+$/, '');
      if (!clean || !DOC_RE.test(clean)) return;
      if (!/^https?:\/\//i.test(clean) && !clean.includes('temp/') && !clean.startsWith('/temp/')) return;
      const url = clean.startsWith('/temp/') ? `${apiBase}${clean}` : resolveTempUrl(clean);
      if (seen.has(url)) return;
      seen.add(url);
      const name = url.split('?')[0].split('/').pop() || url;
      const ext = (name.split('.').pop() || 'txt').toLowerCase();
      const idx = byName.get(name);
      if (idx !== undefined) {
        if (url.includes('/runs/') && !docItems[idx].url.includes('/runs/')) {
          docItems[idx] = { url, name, ext, size: size ?? docItems[idx].size };
        }
        return;
      }
      byName.set(name, docItems.length);
      docItems.push({ url, name, ext, size });
    };

    if (combined) {
      const httpMatches =
        combined.match(
          /https?:\/\/[^\s"'<>)\]]+\.(?:md|txt|json|csv|tsv|html|htm|pdf|docx|epub|xlsx|pptx|png|jpg|jpeg|webp|gif|svg)(?:\?[^\s"'<>)\]]*)?/gi
        ) || [];
      httpMatches.forEach((m) => addDoc(m));

      const pathMatches = combined.match(/(?:\/[^\s"'<>`)\]]*\/temp\/[^\s"'<>`)\]]+|temp\/[^\s"'<>`)\]]+)/gi) || [];
      pathMatches.forEach((m) => addDoc(m));
    }

    if (isOutputNode && runArtifacts.length > 0) {
      runArtifacts.forEach((art) => addDoc(art.url, art.size));
    }

    return docItems;
  };

  const toggleNode = (nodeId: string) => {
    setExpandedNodes((prev) => ({ ...prev, [nodeId]: !prev[nodeId] }));
  };

  const handleOpenNodeMenu = (e: React.MouseEvent<HTMLButtonElement>, nodeId: string) => {
    e.stopPropagation();
    if (openMenu?.nodeId === nodeId) {
      setOpenMenu(null);
      return;
    }
    const triggerEl = e.currentTarget;
    menuTriggerRef.current = triggerEl;
    const rect = triggerEl.getBoundingClientRect();
    const MENU_WIDTH = 240;
    const MENU_HEIGHT = 132;
    const spaceBelow = window.innerHeight - rect.bottom;
    const flipped = spaceBelow < MENU_HEIGHT + 12 && rect.top > MENU_HEIGHT + 12;
    const top = flipped ? Math.max(8, rect.top - MENU_HEIGHT - 6) : Math.min(window.innerHeight - MENU_HEIGHT - 8, rect.bottom + 6);
    const left = Math.max(8, Math.min(window.innerWidth - MENU_WIDTH - 8, rect.left));
    setOpenMenu({ nodeId, top, left, flipped });
  };

  const handleMenuKeyDown = (e: React.KeyboardEvent<HTMLDivElement>) => {
    if (!['ArrowDown', 'ArrowUp', 'Home', 'End'].includes(e.key)) return;
    const items = Array.from(e.currentTarget.querySelectorAll<HTMLButtonElement>('button[role="menuitem"]'));
    if (items.length === 0) return;
    e.preventDefault();
    const currentIndex = items.indexOf(document.activeElement as HTMLButtonElement);
    let nextIndex = 0;
    if (e.key === 'ArrowDown') {
      nextIndex = currentIndex < 0 ? 0 : (currentIndex + 1) % items.length;
    } else if (e.key === 'ArrowUp') {
      nextIndex = currentIndex < 0 ? items.length - 1 : (currentIndex - 1 + items.length) % items.length;
    } else if (e.key === 'End') {
      nextIndex = items.length - 1;
    }
    items[nextIndex]?.focus();
  };

  const menuTask = openMenu ? tasks.find((t) => t.id === openMenu.nodeId) || null : null;
  const menuRerunCheck = menuTask
    ? canRerunFromNode(menuTask.id, edges, runState, isRunning, selectedRunId)
    : { allowed: false };

  const detailTask = detailNodeId ? tasks.find((t) => t.id === detailNodeId) || null : null;
  const detailStatus = detailTask ? runState[detailTask.id] || 'idle' : 'idle';
  const detailResult = detailTask ? nodeResults[detailTask.id] || '' : '';
  const detailSteps = detailTask ? nodeSteps[detailTask.id] || [] : [];
  const detailMeta = detailTask ? nodeMeta[detailTask.id] : undefined;
  const detailDocs = detailTask ? extractDocItems(detailResult, detailSteps, detailTask.type === 'output') : [];
  const detailRerunCheck = detailTask
    ? canRerunFromNode(detailTask.id, edges, runState, isRunning, selectedRunId)
    : { allowed: false };

  // Collapsed state: slim vertical rail on the right edge
  if (!isOpen) {
    return (
      <div
        style={{
          width: '44px',
          height: '100%',
          borderLeft: '1px solid var(--border-color, #e2e8f0)',
          background: 'var(--panel-bg, #ffffff)',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          paddingTop: '12px',
          gap: '10px',
          flexShrink: 0,
        }}
      >
        <button
          type="button"
          onClick={() => onToggleOpen(true)}
          title="Mở bảng tiến trình thực thi"
          aria-label="Mở bảng tiến trình thực thi"
          style={{
            width: '32px',
            height: '32px',
            borderRadius: '8px',
            border: '1px solid var(--border-color, #e2e8f0)',
            background: isRunning ? '#eef2ff' : 'var(--bg-color, #f8fafc)',
            color: isRunning ? '#4f46e5' : 'var(--text-primary, #334155)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            cursor: 'pointer',
            position: 'relative',
          }}
        >
          <PanelRightOpen size={16} />
          {isRunning && (
            <span
              style={{
                position: 'absolute',
                top: -3,
                right: -3,
                width: '9px',
                height: '9px',
                borderRadius: '50%',
                background: '#22c55e',
                border: '2px solid #ffffff',
              }}
            />
          )}
        </button>
      </div>
    );
  }

  return (
    <div
      style={{
        width: isMaximized ? '100%' : `${panelWidth}px`,
        maxWidth: isMaximized ? '100%' : '82vw',
        flex: isMaximized ? 1 : undefined,
        height: '100%',
        borderLeft: isMaximized ? 'none' : '1px solid var(--border-color, #e2e8f0)',
        background: 'var(--panel-bg, #ffffff)',
        display: 'flex',
        flexDirection: 'column',
        position: isMaximized ? 'absolute' : 'relative',
        inset: isMaximized ? 0 : undefined,
        zIndex: isMaximized ? 45 : undefined,
        flexShrink: 0,
        transition: isResizing ? 'none' : 'width 0.15s ease',
      }}
    >
      {/* Left Resize Handle (drag with mouse) */}
      {!isMaximized && (
        <div
          onMouseDown={handleStartResize}
          title="Kéo để thay đổi độ rộng panel"
          style={{
            position: 'absolute',
            top: 0,
            left: -3,
            width: '7px',
            height: '100%',
            cursor: 'col-resize',
            zIndex: 30,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          <div
            style={{
              width: '3px',
              height: '42px',
              borderRadius: '999px',
              background: isResizing ? '#6366f1' : '#cbd5e1',
              transition: 'background 0.15s ease',
            }}
          />
        </div>
      )}
      {/* Panel Header */}
      <div
        style={{
          padding: '10px 14px',
          borderBottom: '1px solid var(--border-color, #e2e8f0)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: '8px',
          background: 'var(--panel-bg, #ffffff)',
          flexShrink: 0,
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', minWidth: 0 }}>
          <button
            type="button"
            onClick={() => onToggleOpen(false)}
            title="Thu gọn panel"
            aria-label="Thu gọn panel"
            style={{
              width: '28px',
              height: '28px',
              borderRadius: '7px',
              border: '1px solid var(--border-color, #e2e8f0)',
              background: 'var(--bg-color, #f8fafc)',
              color: 'var(--text-secondary, #64748b)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              cursor: 'pointer',
              flexShrink: 0,
            }}
          >
            <PanelRightClose size={15} />
          </button>
          <span style={{ fontSize: '0.84rem', fontWeight: 700, color: 'var(--text-primary, #0f172a)', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
            {currentRunObj && currentRunIndex >= 0
              ? formatRunLabel(currentRunObj, currentRunIndex, workflowRuns.length)
              : isRunning
              ? 'Đang thực thi...'
              : 'Phiên thực thi'}
          </span>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexShrink: 0 }}>
          {isRunning && (
            <span
              style={{
                fontSize: '0.68rem',
                fontWeight: 700,
                color: '#15803d',
                background: '#dcfce7',
                padding: '2px 8px',
                borderRadius: '999px',
                display: 'inline-flex',
                alignItems: 'center',
                gap: '4px',
              }}
            >
              <Loader2 size={11} className="animate-spin" />
              Live
            </span>
          )}
          <button
            type="button"
            onClick={() => setIsMaximized((prev) => !prev)}
            title={isMaximized ? 'Thu về kích thước vừa' : 'Mở rộng toàn khung để xem rõ hơn'}
            aria-label={isMaximized ? 'Thu về kích thước vừa' : 'Mở rộng toàn khung'}
            style={{
              width: '30px',
              height: '30px',
              borderRadius: '8px',
              border: '1px solid var(--border-color, #e2e8f0)',
              background: isMaximized ? '#eef2ff' : 'var(--bg-color, #ffffff)',
              color: isMaximized ? '#4f46e5' : 'var(--text-primary, #334155)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              cursor: 'pointer',
            }}
          >
            {isMaximized ? <Minimize2 size={15} /> : <Maximize2 size={15} />}
          </button>
          <button
            type="button"
            onClick={() => setShowSessionsMenu((prev) => !prev)}
            title="Danh sách các lần chạy (Sessions)"
            aria-label="Danh sách các lần chạy"
            style={{
              width: '30px',
              height: '30px',
              borderRadius: '8px',
              border: '1px solid var(--border-color, #e2e8f0)',
              background: showSessionsMenu ? '#eef2ff' : 'var(--bg-color, #ffffff)',
              color: showSessionsMenu ? '#4f46e5' : 'var(--text-primary, #334155)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              cursor: 'pointer',
            }}
          >
            <Menu size={16} />
          </button>
        </div>
      </div>

      {/* Sessions Dropdown Overlay (triggered by 3-line Menu button) */}
      {showSessionsMenu && (
        <div
          style={{
            position: 'absolute',
            top: '50px',
            right: '12px',
            width: 'calc(100% - 24px)',
            maxHeight: '320px',
            overflowY: 'auto',
            background: 'var(--panel-bg, #ffffff)',
            border: '1px solid var(--border-color, #cbd5e1)',
            borderRadius: '10px',
            boxShadow: '0 14px 36px rgba(15, 23, 42, 0.16)',
            zIndex: 40,
            padding: '8px',
            display: 'flex',
            flexDirection: 'column',
            gap: '4px',
          }}
        >
          <div style={{ fontSize: '0.72rem', fontWeight: 700, color: 'var(--text-secondary, #64748b)', padding: '4px 8px', textTransform: 'uppercase' }}>
            Lịch sử các lần chạy ({workflowRuns.length})
          </div>
          {workflowRuns.length === 0 ? (
            <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', padding: '10px 8px' }}>
              Chưa có phiên chạy nào được lưu.
            </div>
          ) : (
            workflowRuns.map((r, idx) => {
              const isSelected = r.run_id === selectedRunId;
              return (
                <button
                  key={r.run_id}
                  type="button"
                  onClick={() => {
                    onSelectRun(r.run_id);
                    setShowSessionsMenu(false);
                  }}
                  style={{
                    width: '100%',
                    textAlign: 'left',
                    padding: '8px 10px',
                    borderRadius: '8px',
                    border: isSelected ? '1px solid #6366f1' : '1px solid transparent',
                    background: isSelected ? 'rgba(99, 102, 241, 0.08)' : 'transparent',
                    color: isSelected ? '#4f46e5' : 'var(--text-primary, #1e293b)',
                    fontSize: '0.8rem',
                    fontWeight: isSelected ? 700 : 500,
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    gap: '8px',
                  }}
                >
                  <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                    {formatRunLabel(r, idx, workflowRuns.length)}
                  </span>
                  <span style={{ fontSize: '0.68rem', fontFamily: 'monospace', color: 'var(--text-secondary, #94a3b8)', flexShrink: 0 }}>
                    {r.run_id.slice(0, 8)}
                  </span>
                </button>
              );
            })
          )}
        </div>
      )}

      {/* Chatbot-style Clean Message Stream */}
      <div
        onScroll={() => {
          if (openMenu) setOpenMenu(null);
        }}
        style={{
          flex: 1,
          minHeight: 0,
          overflowY: 'auto',
          padding: '12px 14px',
          display: 'flex',
          flexDirection: 'column',
          gap: '14px',
          background: 'var(--panel-bg, #ffffff)',
        }}
      >
        {(!selectedRunId && !isRunning) || visibleTasks.length === 0 ? (
          <div style={{ color: 'var(--text-secondary)', fontSize: '0.85rem', textAlign: 'center', padding: '32px 16px' }}>
            Chưa có phiên chạy nào. Nhấn nút <strong>Run</strong> để bắt đầu thực thi workflow.
          </div>
        ) : (
          visibleTasks.map((task) => {
            const st = runState[task.id] || 'idle';
            const badge = getStatusBadge(st);
            const resultVal = nodeResults[task.id] || '';
            const stepsList = nodeSteps[task.id] || [];
            const durMs = nodeMeta[task.id]?.duration_ms;
            const isExpanded = !!expandedNodes[task.id];
            const docItems = extractDocItems(resultVal, stepsList, task.type === 'output');
            const latestStep = stepsList.length > 0 ? stepsList[stepsList.length - 1] : null;
            const batchProgress = parseForEachProgress(stepsList);

            return (
              <div
                key={task.id}
                style={{
                  flexShrink: 0,
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '6px',
                  paddingBottom: '12px',
                  borderBottom: '1px solid var(--border-color, #f1f5f9)',
                }}
              >
                {/* Node Message Header (single toggle icon button on the right) */}
                <div
                  onClick={() => toggleNode(task.id)}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    gap: '8px',
                    cursor: 'pointer',
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', minWidth: 0, flex: 1 }}>
                    <button
                      type="button"
                      onClick={(e) => handleOpenNodeMenu(e, task.id)}
                      title="Tùy chọn node (Chạy lại / Chi tiết)"
                      aria-label={`Tùy chọn cho ${task.label}`}
                      aria-haspopup="menu"
                      aria-expanded={openMenu?.nodeId === task.id}
                      data-testid={`node-icon-menu-trigger-${task.id}`}
                      style={{
                        width: '28px',
                        height: '28px',
                        borderRadius: '50%',
                        border:
                          openMenu?.nodeId === task.id
                            ? '1.5px solid #6366f1'
                            : '1px solid rgba(99, 102, 241, 0.22)',
                        background:
                          openMenu?.nodeId === task.id
                            ? 'rgba(99, 102, 241, 0.16)'
                            : 'rgba(99, 102, 241, 0.08)',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        flexShrink: 0,
                        cursor: 'pointer',
                        padding: 0,
                        transition: 'border-color 0.15s ease, background 0.15s ease, transform 0.1s ease',
                      }}
                    >
                      {getNodeTypeIcon(task.type || 'agent')}
                    </button>
                    <div style={{ minWidth: 0, flex: 1 }}>
                      <div style={{ fontSize: '0.84rem', fontWeight: 700, color: 'var(--text-primary, #0f172a)', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                        {task.label}
                      </div>
                    </div>
                  </div>

                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexShrink: 0 }}>
                    <span
                      style={{
                        fontSize: '0.7rem',
                        fontWeight: 600,
                        color: badge.color,
                        display: 'inline-flex',
                        alignItems: 'center',
                        gap: '4px',
                      }}
                    >
                      {badge.icon}
                      {durMs != null ? `${(durMs / 1000).toFixed(1)}s` : badge.label}
                    </span>
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        toggleNode(task.id);
                      }}
                      title={isExpanded ? 'Thu hẹp' : 'Mở rộng'}
                      aria-label={isExpanded ? 'Thu hẹp' : 'Mở rộng'}
                      style={{
                        width: '24px',
                        height: '24px',
                        borderRadius: '6px',
                        border: 'none',
                        background: 'transparent',
                        color: 'var(--text-secondary, #64748b)',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        cursor: 'pointer',
                      }}
                    >
                      {isExpanded ? <ChevronDown size={15} /> : <ChevronRight size={15} />}
                    </button>
                  </div>
                </div>

                {/* Expanded Content (Clean Chatbot Markdown + Icon-only file view buttons) */}
                {batchProgress && (
                  <div
                    data-testid={`foreach-progress-${task.id}`}
                    style={{ paddingLeft: '36px', display: 'flex', flexDirection: 'column', gap: '3px' }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '0.7rem', color: 'var(--text-secondary, #64748b)' }}>
                      <span>
                        {batchProgress.done}/{batchProgress.total} mục
                        {batchProgress.error > 0 ? ` · ${batchProgress.error} lỗi` : ''}
                        {batchProgress.running > 0 ? ` · ${batchProgress.running} đang chạy` : ''}
                      </span>
                      <span style={{ fontWeight: 700, color: batchProgress.error > 0 ? '#dc2626' : '#2563eb' }}>
                        {batchProgress.pct}%
                      </span>
                    </div>
                    <div style={{ width: '100%', height: '5px', borderRadius: '999px', background: '#e2e8f0', overflow: 'hidden' }}>
                      <div
                        style={{
                          width: `${batchProgress.pct}%`,
                          height: '100%',
                          borderRadius: '999px',
                          background: batchProgress.error > 0 ? '#f59e0b' : st === 'done' ? '#16a34a' : '#3b82f6',
                          transition: 'width 0.25s ease',
                        }}
                      />
                    </div>
                  </div>
                )}
                {isExpanded && (
                  <div style={{ paddingLeft: '34px', display: 'flex', flexDirection: 'column', gap: '8px' }}>
                    {/* Markdown Output */}
                    {resultVal ? (
                      <div
                        className="markdown-table-wrapper"
                        style={{
                          fontSize: '0.83rem',
                          color: 'var(--text-primary, #1e293b)',
                          lineHeight: 1.6,
                        }}
                      >
                        <ReactMarkdown
                          remarkPlugins={[remarkGfm]}
                          components={{
                            p: ({ node, ...props }) => <p style={{ margin: '4px 0' }} {...props} />,
                            ul: ({ node, ...props }) => <ul style={{ margin: '4px 0', paddingLeft: '18px' }} {...props} />,
                            ol: ({ node, ...props }) => <ol style={{ margin: '4px 0', paddingLeft: '18px' }} {...props} />,
                            h1: ({ node, ...props }) => <h1 style={{ fontSize: '1.05rem', margin: '8px 0 4px' }} {...props} />,
                            h2: ({ node, ...props }) => <h2 style={{ fontSize: '0.96rem', margin: '8px 0 4px' }} {...props} />,
                            h3: ({ node, ...props }) => <h3 style={{ fontSize: '0.88rem', margin: '6px 0 2px' }} {...props} />,
                            pre: ({ node, ...props }) => (
                              <pre
                                style={{
                                  margin: '6px 0',
                                  padding: '8px 10px',
                                  borderRadius: '8px',
                                  background: 'var(--bg-color, #f8fafc)',
                                  overflowX: 'auto',
                                  fontSize: '0.76rem',
                                }}
                                {...props}
                              />
                            ),
                          }}
                        >
                          {String(resultVal)}
                        </ReactMarkdown>
                      </div>
                    ) : (
                      <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary, #64748b)', fontStyle: 'italic' }}>
                        {st === 'running'
                          ? latestStep
                            ? `⏳ Đang chạy (${stepsList.length} bước): ${latestStep?.tool || 'step'}...`
                            : '⏳ Đang xử lý...'
                          : st === 'skipped'
                          ? 'Đã bỏ qua bước này.'
                          : st === 'aborted'
                          ? 'Đã dừng thực thi.'
                          : 'Chờ thực thi...'}
                      </div>
                    )}

                    {/* Action button for final output node when completed (e.g., Dubbing Preview) */}
                    {task.type === 'output' && st === 'done' && onOpenDubbingPreview && (
                      <div style={{ display: 'flex', justifyContent: 'flex-start', paddingTop: '2px' }}>
                        <button
                          type="button"
                          onClick={onOpenDubbingPreview}
                          title="Mở trình phát Preview Lồng Tiếng đồng bộ"
                          style={{
                            height: '30px',
                            padding: '0 12px',
                            borderRadius: '8px',
                            border: 'none',
                            background: '#16a34a',
                            color: '#ffffff',
                            fontSize: '0.76rem',
                            fontWeight: 600,
                            display: 'inline-flex',
                            alignItems: 'center',
                            gap: '5px',
                            cursor: 'pointer',
                          }}
                        >
                          <span>📺</span>
                          <span>Xem Preview Lồng Tiếng</span>
                        </button>
                      </div>
                    )}

                    {/* Deliverable files with format badge + View button */}
                    {docItems.length > 0 && (
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '5px', paddingTop: '4px' }}>
                        {docItems.map((d, idx) => (
                          <div
                            key={idx}
                            style={{
                              display: 'flex',
                              alignItems: 'center',
                              justifyContent: 'space-between',
                              gap: '8px',
                              padding: '6px 9px',
                              borderRadius: '8px',
                              border: '1px solid var(--border-color, #e2e8f0)',
                              background: 'var(--bg-color, #f8fafc)',
                            }}
                          >
                            <div
                              style={{
                                display: 'inline-flex',
                                alignItems: 'center',
                                gap: '7px',
                                minWidth: 0,
                                flex: 1,
                              }}
                            >
                              <span
                                style={{
                                  fontSize: '0.64rem',
                                  fontWeight: 700,
                                  textTransform: 'uppercase',
                                  padding: '1px 6px',
                                  borderRadius: '5px',
                                  background: 'rgba(99, 102, 241, 0.12)',
                                  color: '#4f46e5',
                                  flexShrink: 0,
                                }}
                              >
                                {d.ext}
                              </span>
                              <span
                                title={d.name}
                                style={{
                                  fontSize: '0.76rem',
                                  color: 'var(--text-primary, #1e293b)',
                                  fontFamily: 'monospace',
                                  overflow: 'hidden',
                                  textOverflow: 'ellipsis',
                                  whiteSpace: 'nowrap',
                                }}
                              >
                                {d.name}
                              </span>
                              {d.size !== undefined && (
                                <span style={{ fontSize: '0.68rem', color: 'var(--text-secondary, #64748b)', flexShrink: 0 }}>
                                  {formatBytes(d.size)}
                                </span>
                              )}
                            </div>
                            <div style={{ display: 'inline-flex', alignItems: 'center', gap: '4px', flexShrink: 0 }}>
                              <button
                                type="button"
                                onClick={() => onPreviewFile({ url: d.url, name: d.name, ext: d.ext })}
                                title={`Xem ${d.name}`}
                                aria-label={`Xem ${d.name}`}
                                style={{
                                  width: '26px',
                                  height: '26px',
                                  borderRadius: '6px',
                                  border: '1px solid rgba(14, 165, 233, 0.35)',
                                  background: 'rgba(14, 165, 233, 0.1)',
                                  color: '#0284c7',
                                  display: 'inline-flex',
                                  alignItems: 'center',
                                  justifyContent: 'center',
                                  cursor: 'pointer',
                                }}
                              >
                                <Eye size={13} />
                              </button>
                              <a
                                href={d.url}
                                download={d.name}
                                title={`Tải ${d.name}`}
                                aria-label={`Tải ${d.name}`}
                                style={{
                                  width: '26px',
                                  height: '26px',
                                  borderRadius: '6px',
                                  border: '1px solid var(--border-color, #e2e8f0)',
                                  background: 'var(--panel-bg, #ffffff)',
                                  color: 'var(--text-secondary, #475569)',
                                  display: 'inline-flex',
                                  alignItems: 'center',
                                  justifyContent: 'center',
                                  textDecoration: 'none',
                                }}
                              >
                                <Download size={13} />
                              </a>
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>
            );
          })
        )}
      </div>

      {/* Node Icon Action Dropdown Menu */}
      {openMenu && menuTask && (
        <div
          ref={menuRef}
          role="menu"
          aria-label={`Tùy chọn cho ${menuTask.label}`}
          onKeyDown={handleMenuKeyDown}
          style={{
            position: 'fixed',
            top: `${openMenu.top}px`,
            left: `${openMenu.left}px`,
            width: '240px',
            background: 'var(--panel-bg, #ffffff)',
            border: '1px solid var(--border-color, #cbd5e1)',
            borderRadius: '10px',
            boxShadow: '0 14px 36px rgba(15, 23, 42, 0.18)',
            zIndex: 95,
            padding: '5px',
            display: 'flex',
            flexDirection: 'column',
            gap: '2px',
          }}
        >
          <button
            type="button"
            role="menuitem"
            disabled={!menuRerunCheck.allowed}
            aria-disabled={!menuRerunCheck.allowed}
            title={
              menuRerunCheck.reason ||
              'Chạy lại từ đầu node này (không tiếp tục phần việc đã làm trước đó của node)'
            }
            onClick={() => {
              if (!menuRerunCheck.allowed) return;
              const targetId = menuTask.id;
              setOpenMenu(null);
              onRetryFromNode?.(targetId);
            }}
            style={{
              width: '100%',
              textAlign: 'left',
              padding: '8px 10px',
              borderRadius: '7px',
              border: 'none',
              background: 'transparent',
              color: menuRerunCheck.allowed ? 'var(--text-primary, #0f172a)' : 'var(--text-secondary, #94a3b8)',
              fontSize: '0.82rem',
              fontWeight: 600,
              cursor: menuRerunCheck.allowed ? 'pointer' : 'not-allowed',
              display: 'flex',
              flexDirection: 'column',
              gap: '2px',
              opacity: menuRerunCheck.allowed ? 1 : 0.65,
            }}
            onMouseEnter={(e) => {
              if (menuRerunCheck.allowed) {
                e.currentTarget.style.background = 'rgba(99, 102, 241, 0.08)';
              }
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.background = 'transparent';
            }}
          >
            <span style={{ display: 'inline-flex', alignItems: 'center', gap: '8px' }}>
              <RotateCcw size={14} color={menuRerunCheck.allowed ? '#4f46e5' : '#94a3b8'} />
              <span>Chạy lại</span>
            </span>
            {menuRerunCheck.allowed ? (
              <span style={{ fontSize: '0.68rem', fontWeight: 500, color: 'var(--text-secondary, #64748b)', paddingLeft: '22px', lineHeight: 1.3 }}>
                Chạy lại từ đầu node này
              </span>
            ) : (
              menuRerunCheck.reason && (
                <span style={{ fontSize: '0.68rem', fontWeight: 500, color: '#dc2626', paddingLeft: '22px', lineHeight: 1.3 }}>
                  {menuRerunCheck.reason}
                </span>
              )
            )}
          </button>

          <button
            type="button"
            role="menuitem"
            onClick={() => {
              const targetId = menuTask.id;
              setOpenMenu(null);
              setDetailNodeId(targetId);
            }}
            style={{
              width: '100%',
              textAlign: 'left',
              padding: '8px 10px',
              borderRadius: '7px',
              border: 'none',
              background: 'transparent',
              color: 'var(--text-primary, #0f172a)',
              fontSize: '0.82rem',
              fontWeight: 600,
              cursor: 'pointer',
              display: 'inline-flex',
              alignItems: 'center',
              gap: '8px',
            }}
            onMouseEnter={(e) => {
              e.currentTarget.style.background = 'rgba(14, 165, 233, 0.08)';
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.background = 'transparent';
            }}
          >
            <FileText size={14} color="#0284c7" />
            <span>Chi tiết</span>
          </button>
        </div>
      )}

      {/* Node Execution Detail Modal */}
      <WorkflowNodeDetailModal
        isOpen={!!detailTask}
        task={detailTask}
        status={detailStatus}
        durationMs={detailMeta?.duration_ms}
        result={detailResult}
        steps={detailSteps}
        docItems={detailDocs}
        nodeIcon={detailTask ? getNodeTypeIcon(detailTask.type || 'agent') : null}
        rerunEligibility={detailRerunCheck}
        onRetryFromNode={onRetryFromNode}
        onPreviewFile={onPreviewFile}
        onOpenDubbingPreview={onOpenDubbingPreview}
        onClose={() => setDetailNodeId(null)}
      />
    </div>
  );
}
