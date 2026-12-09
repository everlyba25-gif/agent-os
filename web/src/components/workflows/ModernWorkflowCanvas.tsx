'use client';

import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  ReactFlow,
  Background,
  Controls,
  useNodesState,
  useEdgesState,
  addEdge,
  Connection,
  Edge,
  Node,
  MarkerType,
  BackgroundVariant,
  NodeChange,
  EdgeChange,
  applyNodeChanges,
  applyEdgeChanges,
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import dagre from 'dagre';
import {
  WorkflowTask,
  WorkflowEdge,
  WorkflowTaskStatus,
  wouldCreateCycle,
} from '@/lib/workflow-utils';
import { workflowCustomNodeTypes } from './nodes/WorkflowCustomNodes';
import UniversalNodeInspector from './UniversalNodeInspector';

export function convertTasksToReactFlowNodes(
  tasks: Array<{ id: string; label: string; type?: string; x: number; y: number; prompt?: string; toolName?: string; condition?: string }>,
  extraData?: {
    runState?: Record<string, WorkflowTaskStatus>;
    nodeMeta?: Record<string, { duration_ms?: number; node_type?: string }>;
    nodeResults?: Record<string, string>;
    selectedTaskId?: string | null;
    onEdit?: (task: WorkflowTask) => void;
    onDelete?: (id: string) => void;
    onPreviewOutput?: (task: WorkflowTask, result?: string) => void;
  }
): Node[] {
  return tasks.map((t) => {
    const isSelected = extraData?.selectedTaskId === t.id;
    return {
      id: t.id,
      type: t.type || 'agent',
      position: { x: t.x || 0, y: t.y || 0 },
      selected: isSelected,
      data: {
        label: t.label,
        rawTask: t as WorkflowTask,
        status: extraData?.runState?.[t.id] || 'idle',
        duration_ms: extraData?.nodeMeta?.[t.id]?.duration_ms,
        result: extraData?.nodeResults?.[t.id],
        onEdit: extraData?.onEdit,
        onDelete: extraData?.onDelete,
        onPreviewOutput: extraData?.onPreviewOutput,
      },
    };
  });
}

export function convertEdgesToReactFlowEdges(
  edges: Array<{ from: string; to: string; label?: string }>,
  runState?: Record<string, WorkflowTaskStatus>
): Edge[] {
  return edges.map((e, idx) => {
    const isSourceActive =
      runState &&
      (runState[e.from] === 'running' || runState[e.from] === 'done');

    return {
      id: `e-${e.from}-${e.to}-${idx}`,
      source: e.from,
      target: e.to,
      label: e.label || undefined,
      animated: true,
      style: {
        stroke: isSourceActive ? '#6366f1' : 'rgba(100, 116, 139, 0.45)',
        strokeWidth: isSourceActive ? 2.5 : 1.8,
      },
      markerEnd: {
        type: MarkerType.ArrowClosed,
        color: isSourceActive ? '#6366f1' : 'rgba(100, 116, 139, 0.6)',
        width: 16,
        height: 16,
      },
      data: { rawEdge: e },
    };
  });
}

export function layoutWithDagre(
  nodes: Node[],
  edges: Edge[],
  direction: 'LR' | 'TB' = 'LR'
): Node[] {
  const dagreGraph = new dagre.graphlib.Graph();
  dagreGraph.setDefaultEdgeLabel(() => ({}));

  dagreGraph.setGraph({
    rankdir: direction,
    nodesep: 50,
    ranksep: 90,
    marginx: 40,
    marginy: 40,
  });

  nodes.forEach((node) => {
    const width = node.type === 'router' ? 240 : 250;
    const height = node.type === 'router' ? 120 : 110;
    dagreGraph.setNode(node.id, { width, height });
  });

  edges.forEach((edge) => {
    dagreGraph.setEdge(edge.source, edge.target);
  });

  dagre.layout(dagreGraph);

  return nodes.map((node) => {
    const nodeWithPosition = dagreGraph.node(node.id);
    const width = node.type === 'router' ? 240 : 250;
    const height = node.type === 'router' ? 120 : 110;

    return {
      ...node,
      position: {
        x: Math.round(nodeWithPosition.x - width / 2),
        y: Math.round(nodeWithPosition.y - height / 2),
      },
    };
  });
}

export interface ModernWorkflowCanvasProps {
  tasks: WorkflowTask[];
  edges: WorkflowEdge[];
  runState?: Record<string, WorkflowTaskStatus>;
  nodeResults?: Record<string, string>;
  nodeMeta?: Record<string, { duration_ms?: number; node_type?: string }>;
  selectedTaskId?: string | null;
  inspectingTask?: WorkflowTask | null;
  onSelectTask?: (taskId: string | null) => void;
  onTasksChange?: (tasks: WorkflowTask[]) => void;
  onEdgesChange?: (edges: WorkflowEdge[]) => void;
  onEditTask?: (task: WorkflowTask | null) => void;
  onOpenTraceConsole?: (taskId: string) => void;
  onDeleteTask?: (taskId: string) => void;
  onPreviewOutput?: (task: WorkflowTask, result?: string) => void;
  onEdgeClick?: (edge: WorkflowEdge) => void;
}

export default function ModernWorkflowCanvas({
  tasks,
  edges,
  runState = {},
  nodeResults = {},
  nodeMeta = {},
  selectedTaskId,
  inspectingTask,
  onSelectTask,
  onTasksChange,
  onEdgesChange,
  onEditTask,
  onOpenTraceConsole,
  onDeleteTask,
  onPreviewOutput,
  onEdgeClick,
}: ModernWorkflowCanvasProps) {
  const containerRef = useRef<HTMLDivElement>(null);

  const [internalInspectingTask, setInternalInspectingTask] = useState<WorkflowTask | null>(null);
  const activeInspectingTask = inspectingTask !== undefined ? inspectingTask : internalInspectingTask;

  const handleEditTaskInternal = useCallback(
    (task: WorkflowTask) => {
      setInternalInspectingTask(task);
      onEditTask?.(task);
    },
    [onEditTask]
  );

  const handleCloseInspector = useCallback(() => {
    setInternalInspectingTask(null);
    onEditTask?.(null);
  }, [onEditTask]);

  const handleUpdateTask = useCallback(
    (updatedTask: WorkflowTask) => {
      const nextTasks = tasks.map((t) => (t.id === updatedTask.id ? updatedTask : t));
      onTasksChange?.(nextTasks);
      setInternalInspectingTask(updatedTask);
      onEditTask?.(updatedTask);
    },
    [tasks, onTasksChange, onEditTask]
  );

  // Sync ReactFlow nodes with tasks & execution state
  const initialNodes = useMemo(
    () =>
      convertTasksToReactFlowNodes(tasks, {
        runState,
        nodeMeta,
        nodeResults,
        selectedTaskId,
        onEdit: handleEditTaskInternal,
        onDelete: onDeleteTask,
        onPreviewOutput,
      }),
    [tasks, runState, nodeMeta, nodeResults, selectedTaskId, handleEditTaskInternal, onDeleteTask, onPreviewOutput]
  );

  const initialEdges = useMemo(
    () => convertEdgesToReactFlowEdges(edges, runState),
    [edges, runState]
  );

  const [nodes, setNodes] = useState<Node[]>(initialNodes);
  const [rfEdges, setRfEdges] = useState<Edge[]>(initialEdges);

  useEffect(() => {
    setNodes(initialNodes);
  }, [initialNodes]);

  useEffect(() => {
    setRfEdges(initialEdges);
  }, [initialEdges]);

  // Handle Drag Stop: Sync position back to parent tasks
  const onNodeDragStop = useCallback(
    (_: any, node: Node) => {
      const updatedTasks = tasks.map((t) =>
        t.id === node.id ? { ...t, x: Math.round(node.position.x), y: Math.round(node.position.y) } : t
      );
      onTasksChange?.(updatedTasks);
    },
    [tasks, onTasksChange]
  );

  // Handle Node Changes (selection, dragging in progress)
  const onNodesChangeHandler = useCallback(
    (changes: NodeChange[]) => {
      setNodes((nds) => applyNodeChanges(changes, nds));
    },
    []
  );

  // Handle Edge Changes (removal, etc.)
  const onEdgesChangeHandler = useCallback(
    (changes: EdgeChange[]) => {
      setRfEdges((eds) => applyEdgeChanges(changes, eds));
    },
    []
  );

  // Connect Handle to Handle
  const onConnect = useCallback(
    (connection: Connection) => {
      if (!connection.source || !connection.target) return;
      if (connection.source === connection.target) return;

      // Duplicate check
      if (edges.some((e) => e.from === connection.source && e.to === connection.target)) {
        return;
      }

      // Cycle check
      if (wouldCreateCycle(tasks, edges, connection.source, connection.target)) {
        alert('Không thể tạo liên kết: Thao tác này sẽ tạo chu trình (cycle) trong DAG!');
        return;
      }

      let label: string | undefined = undefined;
      if (connection.sourceHandle === 'yes') {
        label = 'YES';
      } else if (connection.sourceHandle === 'no') {
        label = 'NO';
      }

      const newEdge: WorkflowEdge = {
        from: connection.source,
        to: connection.target,
        label,
      };

      const updatedEdges = [...edges, newEdge];
      onEdgesChange?.(updatedEdges);
    },
    [edges, tasks, onEdgesChange]
  );

  // Dagre Auto-Layout action
  const handleAutoLayout = useCallback(() => {
    const layouted = layoutWithDagre(nodes, rfEdges, 'LR');
    setNodes(layouted);

    const updatedTasks = tasks.map((t) => {
      const match = layouted.find((n) => n.id === t.id);
      return match ? { ...t, x: match.position.x, y: match.position.y } : t;
    });

    onTasksChange?.(updatedTasks);
  }, [nodes, rfEdges, tasks, onTasksChange]);

  return (
    <div
      ref={containerRef}
      style={{
        width: '100%',
        height: '100%',
        position: 'relative',
        background: '#f8fafc',
      }}
    >
      <ReactFlow
        nodes={nodes}
        edges={rfEdges}
        nodeTypes={workflowCustomNodeTypes}
        onNodesChange={onNodesChangeHandler}
        onEdgesChange={onEdgesChangeHandler}
        onConnect={onConnect}
        onNodeDragStop={onNodeDragStop}
        onNodeClick={(_, node) => {
          onSelectTask?.(node.id);
          const task = tasks.find((t) => t.id === node.id);
          if (task) handleEditTaskInternal(task);
        }}
        onPaneClick={() => {
          onSelectTask?.(null);
        }}
        onNodeDoubleClick={(_, node) => {
          const task = tasks.find((t) => t.id === node.id);
          if (task) handleEditTaskInternal(task);
        }}
        onEdgeClick={(_, edge) => {
          const raw = edges.find((e) => e.from === edge.source && e.to === edge.target);
          if (raw) onEdgeClick?.(raw);
        }}
        fitView
        snapToGrid={true}
        snapGrid={[15, 15]}
        defaultEdgeOptions={{
          animated: true,
          style: { strokeWidth: 2 },
        }}
      >
        {/* Controls: Zoom in/out, fit view */}
        <Controls
          style={{
            borderRadius: '8px',
            border: '1px solid #e2e8f0',
            boxShadow: '0 4px 12px rgba(0, 0, 0, 0.08)',
            background: '#ffffff',
          }}
        />

        {/* Background Grid */}
        <Background
          variant={BackgroundVariant.Dots}
          gap={20}
          size={1.2}
          color="#cbd5e1"
        />
      </ReactFlow>

      {/* Universal Node Property Inspector Drawer */}
      <UniversalNodeInspector
        task={activeInspectingTask}
        isOpen={!!activeInspectingTask}
        onClose={handleCloseInspector}
        onUpdateTask={handleUpdateTask}
        onDeleteTask={onDeleteTask}
      />

      {/* Global CSS enhancements for React Flow elements */}
      <style
        dangerouslySetInnerHTML={{
          __html: `
        .react-flow__handle {
          transition: transform 0.15s ease, background-color 0.15s ease;
        }
        .react-flow__handle:hover {
          transform: scale(1.3);
        }
        .react-flow__edge-path {
          transition: stroke 0.2s ease, stroke-width 0.2s ease;
        }
        .react-flow__edge:hover .react-flow__edge-path {
          stroke: #6366f1 !important;
          stroke-width: 3px !important;
        }
      `,
        }}
      />
    </div>
  );
}
