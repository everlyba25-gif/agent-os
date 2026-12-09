'use client';

import React, { useState, useEffect, useCallback, useMemo } from 'react';
import {
  X,
  Plus,
  Play,
  RotateCcw,
  Sparkles,
  Maximize2,
  Minimize2,
  ChevronRight,
  ChevronDown,
  Layers,
  Settings,
  Sliders,
} from 'lucide-react';
import { useCanvas } from '../../context/CanvasContext';
import ModernWorkflowCanvas from '../workflows/ModernWorkflowCanvas';
import WorkflowTraceConsole from '../workflows/WorkflowTraceConsole';
import { WorkflowTask, WorkflowEdge, WorkflowTaskStatus } from '@/lib/workflow-utils';

export interface WorkflowTab {
  id: string;
  title: string;
}

export function addWorkflowTab(tabs: WorkflowTab[], newTab: WorkflowTab): { tabs: WorkflowTab[]; activeId: string } {
  const existing = tabs.find((t) => t.id === newTab.id);
  if (existing) {
    return { tabs, activeId: existing.id };
  }
  return {
    tabs: [...tabs, newTab],
    activeId: newTab.id,
  };
}

export function closeWorkflowTab(
  tabs: WorkflowTab[],
  idToClose: string,
  currentActiveId: string
): { tabs: WorkflowTab[]; activeId: string | null } {
  const nextTabs = tabs.filter((t) => t.id !== idToClose);
  if (nextTabs.length === 0) {
    return { tabs: [], activeId: null };
  }
  if (currentActiveId === idToClose) {
    return { tabs: nextTabs, activeId: nextTabs[nextTabs.length - 1].id };
  }
  return { tabs: nextTabs, activeId: currentActiveId };
}

export default function CanvasWorkflowView() {
  const {
    payload,
    isExpandedFullscreen,
    toggleFullscreen,
    collapseCanvas,
  } = useCanvas();

  const [tabs, setTabs] = useState<WorkflowTab[]>(() => {
    if (payload?.workflowId) {
      return [{ id: payload.workflowId, title: payload.title || payload.workflowId }];
    }
    return [{ id: 'tts-file-reader-workflow', title: 'TTS File Reader' }];
  });

  const [activeTabId, setActiveTabId] = useState<string>(() => {
    return payload?.workflowId || 'tts-file-reader-workflow';
  });

  // Workflow graph state
  const [tasks, setTasks] = useState<WorkflowTask[]>([]);
  const [edges, setEdges] = useState<WorkflowEdge[]>([]);
  const [isLoading, setIsLoading] = useState(false);

  // Execution & Trace state
  const [runState, setRunState] = useState<Record<string, WorkflowTaskStatus>>({});
  const [nodeResults, setNodeResults] = useState<Record<string, string>>({});
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);
  const [traceConsoleNodeId, setTraceConsoleNodeId] = useState<string | null>(null);
  const [selectedNodeOutput, setSelectedNodeOutput] = useState<string | undefined>(undefined);
  const [activeRunId, setActiveRunId] = useState<string | null>(null);

  // Sync when payload changes externally
  useEffect(() => {
    if (payload?.workflowId) {
      const res = addWorkflowTab(tabs, {
        id: payload.workflowId,
        title: payload.title || payload.workflowId,
      });
      setTabs(res.tabs);
      setActiveTabId(res.activeId);
    }
  }, [payload?.workflowId, payload?.title]);

  // Load active workflow tasks and edges
  useEffect(() => {
    if (!activeTabId) return;
    let isCancelled = false;
    setIsLoading(true);

    fetch(`/api/workflows/${activeTabId}`)
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json();
      })
      .then((data) => {
        if (isCancelled) return;
        if (data.tasks) setTasks(data.tasks);
        if (data.edges) setEdges(data.edges);
      })
      .catch((err) => {
        console.warn(`Could not load workflow ${activeTabId}:`, err);
      })
      .finally(() => {
        if (!isCancelled) setIsLoading(false);
      });

    return () => {
      isCancelled = true;
    };
  }, [activeTabId]);

  const handleCloseTab = (idToClose: string, e: React.MouseEvent) => {
    e.stopPropagation();
    const res = closeWorkflowTab(tabs, idToClose, activeTabId);
    setTabs(res.tabs);
    if (res.activeId) {
      setActiveTabId(res.activeId);
    } else {
      collapseCanvas();
    }
  };

  const handleSelectNode = (nodeId: string | null) => {
    setSelectedNodeId(nodeId);
    if (nodeId && nodeResults[nodeId]) {
      setSelectedNodeOutput(nodeResults[nodeId]);
    } else {
      setSelectedNodeOutput(undefined);
    }
  };

  const handlePreviewOutput = (task: WorkflowTask, result?: string) => {
    setSelectedNodeId(task.id);
    setSelectedNodeOutput(result || nodeResults[task.id] || '');
  };

  const handleRerunFromNode = async (nodeId: string) => {
    if (!activeRunId) {
      alert('Vui lòng khởi chạy quy trình trước khi can thiệp chạy lại từ node.');
      return;
    }
    try {
      const res = await fetch(`/api/workflows/${activeTabId}/runs/${activeRunId}/resume`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ from_node_id: nodeId }),
      });
      if (!res.ok) {
        const err = await res.json();
        alert(`Lỗi khi chạy lại từ node: ${err.detail || 'Không thể khôi phục'}`);
        return;
      }
      const data = await res.json();
      setRunState((prev) => ({ ...prev, [nodeId]: 'running' }));
    } catch (e: any) {
      alert(`Lỗi kết nối: ${e.message}`);
    }
  };

  const activeTask = useMemo(() => tasks.find((t) => t.id === selectedNodeId), [tasks, selectedNodeId]);

  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        height: '100%',
        width: '100%',
        backgroundColor: '#f8fafc',
        position: 'relative',
        overflow: 'hidden',
      }}
    >
      {/* Top Tab Bar & Global Action Controls */}
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          height: 42,
          backgroundColor: '#f1f5f9',
          borderBottom: '1px solid #e2e8f0',
          padding: '0 8px',
          userSelect: 'none',
        }}
      >
        {/* Workflow Tabs */}
        <div style={{ display: 'flex', alignItems: 'center', gap: 4, overflowX: 'auto', flex: 1 }}>
          {tabs.map((tab) => {
            const isActive = tab.id === activeTabId;
            return (
              <div
                key={tab.id}
                onClick={() => setActiveTabId(tab.id)}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: 6,
                  padding: '6px 12px',
                  borderRadius: '6px 6px 0 0',
                  fontSize: '0.8rem',
                  fontWeight: isActive ? 600 : 500,
                  backgroundColor: isActive ? '#ffffff' : 'transparent',
                  color: isActive ? '#4f46e5' : '#64748b',
                  borderBottom: isActive ? '2px solid #4f46e5' : '2px solid transparent',
                  cursor: 'pointer',
                  maxWidth: 200,
                  whiteSpace: 'nowrap',
                }}
              >
                <Layers size={13} />
                <span style={{ overflow: 'hidden', textOverflow: 'ellipsis' }}>{tab.title}</span>
                <button
                  onClick={(e) => handleCloseTab(tab.id, e)}
                  style={{
                    border: 'none',
                    background: 'none',
                    cursor: 'pointer',
                    padding: 2,
                    color: '#94a3b8',
                    display: 'flex',
                    alignItems: 'center',
                  }}
                  title="Đóng tab"
                >
                  <X size={12} />
                </button>
              </div>
            );
          })}
        </div>

        {/* Canvas Toolbar Controls: Fullscreen & Collapse */}
        <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
          <button
            onClick={toggleFullscreen}
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: 4,
              padding: '5px 10px',
              borderRadius: 6,
              border: '1px solid #cbd5e1',
              backgroundColor: '#ffffff',
              color: '#475569',
              fontSize: '0.78rem',
              fontWeight: 500,
              cursor: 'pointer',
            }}
            title={isExpandedFullscreen ? 'Thu nhỏ về chia đôi' : 'Phóng to toàn trang (Full page)'}
          >
            {isExpandedFullscreen ? <Minimize2 size={13} /> : <Maximize2 size={13} />}
            <span>{isExpandedFullscreen ? 'Thu nhỏ' : 'Toàn màn hình'}</span>
          </button>

          <button
            onClick={collapseCanvas}
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: 4,
              padding: '5px 8px',
              borderRadius: 6,
              border: '1px solid #cbd5e1',
              backgroundColor: '#ffffff',
              color: '#64748b',
              fontSize: '0.78rem',
              cursor: 'pointer',
            }}
            title="Thu gọn Living Canvas"
          >
            <X size={13} />
          </button>
        </div>
      </div>

      {/* Canvas Area */}
      <div style={{ flex: 1, position: 'relative', overflow: 'hidden' }}>
        <ModernWorkflowCanvas
          tasks={tasks}
          edges={edges}
          runState={runState}
          nodeResults={nodeResults}
          selectedTaskId={selectedNodeId}
          onSelectTask={handleSelectNode}
          onTasksChange={setTasks}
          onEdgesChange={setEdges}
          onPreviewOutput={handlePreviewOutput}
          onOpenTraceConsole={(nodeId) => setTraceConsoleNodeId(nodeId)}
        />

        {/* Bottom Trace Console */}
        <WorkflowTraceConsole
          selectedNodeId={traceConsoleNodeId}
          selectedNodeLabel={tasks.find((t) => t.id === traceConsoleNodeId)?.label || traceConsoleNodeId || undefined}
          nodeStatus={traceConsoleNodeId ? runState[traceConsoleNodeId] || 'idle' : 'idle'}
          outputResult={traceConsoleNodeId ? nodeResults[traceConsoleNodeId] : undefined}
          onClose={() => setTraceConsoleNodeId(null)}
          onRerunFromNode={handleRerunFromNode}
        />
      </div>
    </div>
  );
}
