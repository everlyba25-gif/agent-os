'use client';

import React, { useState, useEffect, useCallback, useMemo } from 'react';
import {
  ReactFlow,
  Background,
  Controls,
  useNodesState,
  useEdgesState,
  Connection,
  Edge,
  Node,
  MarkerType,
  Panel,
  BackgroundVariant
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import dagre from 'dagre';
import { useAppModal } from '@/components/AppModalProvider';

import { WorkflowStepNode, WorkflowNodeData } from './WorkflowStepNode';
import {
  Plus,
  Sparkles,
  X,
  UserCheck,
  Bot,
  Trash2,
  CheckCircle2,
  Save,
  Link2,
  Unlink,
  MousePointer
} from 'lucide-react';

interface Employee {
  id: string;
  name: string;
  avatar: string;
  role_title: string;
  is_human?: boolean | number;
  department?: string;
}

export interface InputArtifactItem {
  path: string;
  type?: 'file' | 'dir';
  from_node?: string;
}

export interface WorkflowNode {
  id: string;
  title: string;
  assignee_id: string;
  directive: string;
  input_artifact?: string;
  input_artifacts?: InputArtifactItem[];
  output_artifact?: string;
  output_artifact_type?: 'file' | 'dir';
  node_type?: 'WORKER' | 'REVIEWER';
  review_target_node?: string;
  max_retry_loops?: number;
  on_fail_action?: 'RETRY_TARGET' | 'ESCALATE_TO_HUMAN' | 'BLOCK_AND_NOTIFY';
  requires_approval?: number | boolean;
  max_retries?: number;
  tools?: string[];
  execution_mode?: 'SEQUENTIAL' | 'PARALLEL';
  parallel_assignees?: string[];
  join_strategy?: 'BARRIER_JOIN' | 'FIRST_COMPLETE';
}

interface WorkflowEdge {
  from: string;
  to: string;
  condition: string;
  max_loops?: number;
}

interface WorkflowCanvasProps {
  nodes: WorkflowNode[];
  edges: WorkflowEdge[];
  employees: Employee[];
  selectedNodeId: string | null;
  onSelectNode: (nodeId: string | null) => void;
  onUpdateNode: (node: WorkflowNode) => void;
  onAddNode: () => void;
  onDeleteNode: (nodeId: string) => void;
  onAddEdge: (edge: WorkflowEdge) => void;
  onDeleteEdge: (from: string, to: string, condition?: string) => void;
}

const nodeTypes = {
  workflowStep: WorkflowStepNode,
} as const;

const NODE_WIDTH = 290;
const NODE_HEIGHT = 180;

// Dagre Layout computation for clean Left-to-Right DAG alignment
function getLayoutedElements(nodes: Node[], edges: Edge[], direction = 'LR') {
  const dagreGraph = new dagre.graphlib.Graph();
  dagreGraph.setDefaultEdgeLabel(() => ({}));

  dagreGraph.setGraph({
    rankdir: direction,
    nodesep: 50,
    ranksep: 90,
    marginx: 40,
    marginy: 40
  });

  nodes.forEach(node => {
    dagreGraph.setNode(node.id, { width: NODE_WIDTH, height: NODE_HEIGHT });
  });

  edges.forEach(edge => {
    dagreGraph.setEdge(edge.source, edge.target);
  });

  dagre.layout(dagreGraph);

  const layoutedNodes = nodes.map(node => {
    const nodeWithPosition = dagreGraph.node(node.id);
    return {
      ...node,
      position: {
        x: nodeWithPosition.x - NODE_WIDTH / 2,
        y: nodeWithPosition.y - NODE_HEIGHT / 2,
      },
    };
  });

  return { layoutedNodes, layoutedEdges: edges };
}

export default function WorkflowCanvas({
  nodes: rawNodes,
  edges: rawEdges,
  employees,
  selectedNodeId,
  onSelectNode,
  onUpdateNode,
  onAddNode,
  onDeleteNode,
  onAddEdge,
  onDeleteEdge,
}: WorkflowCanvasProps) {
  const { showConfirm } = useAppModal();
  const [nodes, setNodes, onNodesChange] = useNodesState<Node>([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState<Edge>([]);
  const [isInspectorOpen, setIsInspectorOpen] = useState(false);

  // Selected Node data for Inspector
  const selectedNode = useMemo(() => {
    return rawNodes.find(n => n.id === selectedNodeId) || null;
  }, [rawNodes, selectedNodeId]);

  // Local draft state for inspector form to prevent accidental changes
  const [formNode, setFormNode] = useState<WorkflowNode | null>(null);
  const [saveSuccess, setSaveSuccess] = useState(false);
  const [isDirty, setIsDirty] = useState(false);

  useEffect(() => {
    if (selectedNode) {
      setFormNode({ ...selectedNode });
      setSaveSuccess(false);
      setIsDirty(false);
    } else {
      setFormNode(null);
      setIsDirty(false);
      setIsInspectorOpen(false);
    }
  }, [selectedNode]);

  const getEmployee = useCallback(
    (assigneeId: string) => {
      return employees.find(e => e.id === assigneeId) || {
        id: assigneeId,
        name: assigneeId,
        avatar: '🤖',
        role_title: 'Specialist',
        is_human: false
      };
    },
    [employees]
  );

  // Synchronize incoming props to React Flow nodes and edges
  useEffect(() => {
    const rfNodes: Node<WorkflowNodeData>[] = rawNodes.map((n, idx) => {
      const emp = getEmployee(n.assignee_id);
      return {
        id: n.id,
        type: 'workflowStep',
        position: { x: idx * (NODE_WIDTH + 80), y: 50 + (idx % 2) * 40 },
        data: {
          id: n.id,
          title: n.title,
          stepIndex: idx + 1,
          assigneeId: n.assignee_id,
          assigneeName: emp.name,
          assigneeAvatar: emp.avatar,
          isHuman: Boolean(emp.is_human),
          directive: n.directive,
          inputArtifact: n.input_artifact,
          inputArtifacts: n.input_artifacts,
          outputArtifact: n.output_artifact,
          outputArtifactType: n.output_artifact_type || 'file',
          nodeType: n.node_type || 'WORKER',
          reviewTargetNode: n.review_target_node,
          maxRetryLoops: n.max_retry_loops,
          requiresApproval: n.requires_approval,
          executionMode: n.execution_mode,
          parallelAssignees: n.parallel_assignees,
          joinStrategy: n.join_strategy,
          onDeleteNode: onDeleteNode
        } as WorkflowNodeData,
        selected: selectedNodeId === n.id
      };
    });

    const rfEdges: Edge[] = rawEdges.map((e, idx) => {
      const isLoop = e.condition === 'ON_QA_FAIL' || e.condition === 'LOOP';
      const isApproval = e.condition === 'ON_USER_APPROVAL';

      let strokeColor = '#0969da';
      let labelBg = '#ddf4ff';
      let labelColor = '#0969da';

      if (isLoop) {
        strokeColor = '#ef4444';
        labelBg = '#ffebe9';
        labelColor = '#cf222e';
      } else if (isApproval) {
        strokeColor = '#6366f1';
        labelBg = 'rgba(99, 102, 241, 0.12)';
        labelColor = '#4f46e5';
      }

      return {
        id: `e-${e.from}-${e.to}-${idx}`,
        source: e.from,
        target: e.to,
        type: 'smoothstep',
        animated: isLoop,
        style: {
          stroke: strokeColor,
          strokeWidth: 2,
          strokeDasharray: isLoop ? '5,5' : undefined
        },
        markerEnd: {
          type: MarkerType.ArrowClosed,
          color: strokeColor,
          width: 18,
          height: 18
        },
        label: isLoop ? `🔄 Loop (${e.max_loops || 3})` : `[${e.condition}]`,
        labelStyle: {
          fill: labelColor,
          fontWeight: 700,
          fontSize: 10
        },
        labelBgStyle: {
          fill: labelBg,
          fillOpacity: 0.9,
          rx: 4,
          ry: 4
        },
        labelBgPadding: [4, 2] as [number, number]
      };
    });

    const { layoutedNodes, layoutedEdges } = getLayoutedElements(rfNodes, rfEdges, 'LR');
    setNodes(layoutedNodes);
    setEdges(layoutedEdges);
  }, [rawNodes, rawEdges, getEmployee, onDeleteNode, selectedNodeId, setNodes, setEdges]);

  // Auto Layout trigger
  const handleAutoLayout = useCallback(() => {
    const { layoutedNodes, layoutedEdges } = getLayoutedElements(nodes, edges, 'LR');
    setNodes([...layoutedNodes]);
    setEdges([...layoutedEdges]);
  }, [nodes, edges, setNodes, setEdges]);

  // Selected edge state for deletion & condition updates directly on canvas
  const [selectedEdge, setSelectedEdge] = useState<WorkflowEdge | null>(null);

  // Connection Modal state
  const [showAddConnModal, setShowAddConnModal] = useState(false);
  const [connSource, setConnSource] = useState('');
  const [connTarget, setConnTarget] = useState('');
  const [connCondition, setConnCondition] = useState('ON_SUCCESS');

  // Handle Edge deletion from ReactFlow (keyboard Delete key or direct click)
  const onEdgesDelete = useCallback(
    (edgesToDelete: Edge[]) => {
      edgesToDelete.forEach(e => {
        onDeleteEdge(e.source, e.target);
      });
      setSelectedEdge(null);
    },
    [onDeleteEdge]
  );

  // Connect new edge via drag-and-drop
  const onConnect = useCallback(
    (connection: Connection) => {
      if (connection.source && connection.target) {
        onAddEdge({
          from: connection.source,
          to: connection.target,
          condition: 'ON_SUCCESS'
        });
        setSelectedEdge({
          from: connection.source,
          to: connection.target,
          condition: 'ON_SUCCESS'
        });
      }
    },
    [onAddEdge]
  );

  // Node Outgoing Edges
  const outgoingEdges = useMemo(() => {
    return rawEdges.filter(e => e.from === selectedNodeId);
  }, [rawEdges, selectedNodeId]);

  // Edge destination options
  const otherNodes = useMemo(() => {
    return rawNodes.filter(n => n.id !== selectedNodeId);
  }, [rawNodes, selectedNodeId]);

  const [newEdgeCond, setNewEdgeCond] = useState('ON_SUCCESS');
  const [newEdgeTo, setNewEdgeTo] = useState('');

  return (
    <div style={{ display: 'flex', width: '100%', height: '100%', position: 'relative', overflow: 'hidden', background: '#ffffff' }}>
      {/* Canvas Area */}
      <div style={{ flex: 1, height: '100%', position: 'relative' }}>
        <ReactFlow
          nodes={nodes}
          edges={edges}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          onConnect={onConnect}
          onEdgesDelete={onEdgesDelete}
          onEdgeClick={(_, edge) => {
            const found = rawEdges.find(e => e.from === edge.source && e.to === edge.target);
            if (found) {
              setSelectedEdge(found);
            } else {
              setSelectedEdge({ from: edge.source, to: edge.target, condition: 'ON_SUCCESS' });
            }
          }}
          nodeTypes={nodeTypes as any}
          onNodeClick={(_, node) => {
            onSelectNode(node.id);
            setIsInspectorOpen(true);
          }}
          onPaneClick={() => {
            onSelectNode(null);
            setSelectedEdge(null);
          }}
          fitView
          fitViewOptions={{ padding: 0.2 }}
          minZoom={0.2}
          maxZoom={2.0}
          style={{ background: '#ffffff' }}
          proOptions={{ hideAttribution: true }}
        >
          <Background variant={BackgroundVariant.Dots} gap={20} size={1.5} color="#d0d7de" />
          <Controls showInteractive={false} position="bottom-left" />

          {/* Top Control Bar Panel */}
          <Panel position="top-left" style={{ margin: '12px' }}>
            <div style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              background: '#ffffff',
              padding: '5px 8px',
              borderRadius: '8px',
              border: '1px solid #d0d7de',
              boxShadow: '0 4px 12px rgba(0,0,0,0.08)'
            }}>
              <button
                onClick={onAddNode}
                title="Thêm"
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  width: '32px',
                  height: '32px',
                  background: '#1f883d',
                  color: '#ffffff',
                  border: 'none',
                  borderRadius: '6px',
                  cursor: 'pointer',
                  transition: 'background 0.15s ease'
                }}
              >
                <Plus size={18} />
              </button>

              <button
                onClick={() => {
                  if (rawNodes.length >= 2) {
                    setConnSource(rawNodes[0].id);
                    setConnTarget(rawNodes[1]?.id || '');
                  } else if (rawNodes.length === 1) {
                    setConnSource(rawNodes[0].id);
                  }
                  setShowAddConnModal(true);
                }}
                title="Nối bước"
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  width: '32px',
                  height: '32px',
                  background: 'rgba(9, 105, 218, 0.08)',
                  color: '#0969da',
                  border: '1px solid rgba(9, 105, 218, 0.25)',
                  borderRadius: '6px',
                  cursor: 'pointer',
                  transition: 'all 0.15s ease'
                }}
              >
                <Link2 size={18} />
              </button>

              <button
                onClick={handleAutoLayout}
                title="Tự động căn chỉnh sơ đồ (Auto-Layout)"
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  width: '32px',
                  height: '32px',
                  background: '#f6f8fa',
                  color: '#24292f',
                  border: '1px solid #d0d7de',
                  borderRadius: '6px',
                  cursor: 'pointer',
                  transition: 'all 0.15s ease'
                }}
              >
                <Sparkles size={18} />
              </button>

              <div style={{ height: '18px', width: '1px', background: '#d0d7de', margin: '0 4px' }} />

              <span style={{ fontSize: '0.75rem', color: '#57606a', fontStyle: 'italic' }}>
                💡 Kéo chuột từ chấm tròn bên phải sang bên trái để nối | Click đường nối để xóa/sửa
              </span>
            </div>
          </Panel>

          {/* Floating Action Bar for Selected Edge */}
          {selectedEdge && (
            <Panel position="bottom-center" style={{ margin: '16px' }}>
              <div style={{
                display: 'flex',
                alignItems: 'center',
                gap: '12px',
                background: '#ffffff',
                padding: '8px 16px',
                borderRadius: '10px',
                border: '1.5px solid #0969da',
                boxShadow: '0 8px 24px rgba(0,0,0,0.15)'
              }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.82rem', fontWeight: 600, color: '#24292f' }}>
                  <span style={{ color: '#0969da' }}>🔗 Kết nối:</span>
                  <span>{rawNodes.find(n => n.id === selectedEdge.from)?.title || selectedEdge.from}</span>
                  <span>➔</span>
                  <span>{rawNodes.find(n => n.id === selectedEdge.to)?.title || selectedEdge.to}</span>
                </div>

                <select
                  value={selectedEdge.condition || 'ON_SUCCESS'}
                  onChange={e => {
                    const newCond = e.target.value;
                    onDeleteEdge(selectedEdge.from, selectedEdge.to, selectedEdge.condition);
                    onAddEdge({ from: selectedEdge.from, to: selectedEdge.to, condition: newCond });
                    setSelectedEdge({ ...selectedEdge, condition: newCond });
                  }}
                  style={{
                    padding: '5px 8px', fontSize: '0.78rem', fontWeight: 600,
                    border: '1px solid #d0d7de', borderRadius: '6px', background: '#f6f8fa', cursor: 'pointer'
                  }}
                >
                  <option value="ON_SUCCESS">ON_SUCCESS (Mặc định)</option>
                  <option value="ON_USER_APPROVAL">ON_USER_APPROVAL (Chờ duyệt)</option>
                  <option value="PARALLEL">PARALLEL (Song song)</option>
                  <option value="JOIN_ALL">JOIN_ALL (Gộp nhánh chờ hết)</option>
                  <option value="ON_QA_FAIL">ON_QA_FAIL (Loop làm lại)</option>
                </select>

                <button
                  onClick={() => {
                    onDeleteEdge(selectedEdge.from, selectedEdge.to, selectedEdge.condition);
                    setSelectedEdge(null);
                  }}
                  style={{
                    display: 'flex', alignItems: 'center', gap: '4px', padding: '5px 12px',
                    background: '#ffebe9', color: '#cf222e', border: '1px solid rgba(207, 34, 46, 0.3)',
                    borderRadius: '6px', fontSize: '0.8rem', fontWeight: 700, cursor: 'pointer'
                  }}
                >
                  <Unlink size={13} /> Xóa kết nối này
                </button>

                <button
                  onClick={() => setSelectedEdge(null)}
                  style={{ background: 'transparent', border: 'none', color: '#57606a', cursor: 'pointer', fontSize: '1.1rem' }}
                >
                  ×
                </button>
              </div>
            </Panel>
          )}
        </ReactFlow>
      </div>

      {/* Centered Wide Popup Modal: Node Inspector Dialog */}
      {formNode && isInspectorOpen && (
        <div
          onClick={e => {
            if (e.target === e.currentTarget) {
              onSelectNode(null);
              setIsInspectorOpen(false);
            }
          }}
          style={{
            position: 'fixed',
            top: 0,
            left: 0,
            right: 0,
            bottom: 0,
            backgroundColor: 'rgba(15, 23, 42, 0.45)',
            backdropFilter: 'blur(3px)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 1000,
            padding: '20px'
          }}
        >
          <div
            onClick={e => e.stopPropagation()}
            style={{
              width: '880px',
              maxWidth: '96vw',
              maxHeight: '90vh',
              background: '#ffffff',
              borderRadius: '14px',
              border: '1px solid #d0d7de',
              boxShadow: '0 20px 60px rgba(0, 0, 0, 0.25)',
              display: 'flex',
              flexDirection: 'column',
              overflow: 'hidden',
              animation: 'fadeInScale 0.15s ease-out'
            }}
          >
            {/* Modal Header */}
            <div style={{
              padding: '16px 24px',
              borderBottom: '1px solid #d0d7de',
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              background: '#f6f8fa'
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <span style={{ fontSize: '1.3rem' }}>🛠️</span>
                <div>
                  <h3 style={{ margin: 0, fontSize: '1.05rem', fontWeight: 700, color: '#24292f' }}>
                    Thuộc tính bước
                  </h3>
                  <span style={{ fontSize: '0.78rem', color: '#57606a' }}>
                    Đang sửa: <strong>{formNode.title || 'Chưa đặt tên'}</strong>
                  </span>
                </div>
              </div>

              <button
                onClick={() => {
                  onSelectNode(null);
                  setIsInspectorOpen(false);
                }}
                style={{
                  background: 'transparent',
                  border: 'none',
                  color: '#57606a',
                  cursor: 'pointer',
                  padding: '6px',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  borderRadius: '6px',
                  transition: 'background 0.15s ease'
                }}
                title="Đóng (Esc)"
                onMouseEnter={e => (e.currentTarget.style.background = 'rgba(0,0,0,0.08)')}
                onMouseLeave={e => (e.currentTarget.style.background = 'transparent')}
              >
                <X size={20} />
              </button>
            </div>

            {/* Modal Body: 2-Column Spacious Grid Layout */}
            <div style={{
              padding: '24px',
              overflowY: 'auto',
              display: 'grid',
              gridTemplateColumns: '1.25fr 1fr',
              gap: '24px',
              maxHeight: 'calc(90vh - 145px)'
            }}>
              {/* Left Column: Core Execution Configuration */}
              <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                {/* Title Field */}
                <div>
                  <label style={{ display: 'block', fontSize: '0.84rem', fontWeight: 700, color: '#24292f', marginBottom: '6px' }}>
                    Tiêu đề bước:
                  </label>
                  <input
                    type="text"
                    value={formNode.title}
                    onChange={e => {
                      setFormNode({ ...formNode, title: e.target.value });
                      setIsDirty(true);
                    }}
                    placeholder="Nhập tên bước..."
                    style={{
                      width: '100%',
                      padding: '9px 12px',
                      fontSize: '0.9rem',
                      border: '1px solid #d0d7de',
                      borderRadius: '6px',
                      background: '#ffffff',
                      color: '#24292f'
                    }}
                  />
                </div>

                {/* Assignee Field */}
                <div>
                  <label style={{ display: 'block', fontSize: '0.84rem', fontWeight: 700, color: '#24292f', marginBottom: '6px' }}>
                    Tác nhân phụ trách:
                  </label>
                  <select
                    value={formNode.assignee_id}
                    onChange={e => {
                      setFormNode({ ...formNode, assignee_id: e.target.value });
                      setIsDirty(true);
                    }}
                    style={{
                      width: '100%',
                      padding: '9px 12px',
                      fontSize: '0.88rem',
                      border: '1px solid #d0d7de',
                      borderRadius: '6px',
                      background: '#ffffff',
                      color: '#24292f'
                    }}
                  >
                    {employees.map(emp => (
                      <option key={emp.id} value={emp.id}>
                        {emp.avatar || (emp.is_human ? '👤' : '🤖')} {emp.name} ({emp.role_title}) {emp.is_human ? '[Human]' : '[AI Agent]'}
                      </option>
                    ))}
                  </select>
                </div>

                {/* Node Type Selector */}
                <div>
                  <label style={{ display: 'block', fontSize: '0.84rem', fontWeight: 700, color: '#24292f', marginBottom: '6px' }}>
                    Loại bước:
                  </label>
                  <select
                    value={formNode.node_type || 'WORKER'}
                    onChange={e => {
                      setFormNode({ ...formNode, node_type: e.target.value as any });
                      setIsDirty(true);
                    }}
                    style={{
                      width: '100%',
                      padding: '9px 12px',
                      fontSize: '0.88rem',
                      border: '1px solid #d0d7de',
                      borderRadius: '6px',
                      background: '#ffffff',
                      color: '#24292f'
                    }}
                  >
                    <option value="WORKER">⚙️ Worker (Thực thi công việc)</option>
                    <option value="REVIEWER">🔍 Reviewer (Kiểm thử / Phản biện)</option>
                  </select>
                </div>

                {/* Reviewer Settings (only if REVIEWER) */}
                {formNode.node_type === 'REVIEWER' && (
                  <div style={{
                    background: '#fff5f5',
                    padding: '12px',
                    borderRadius: '8px',
                    border: '1px solid #ffc9c9',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: '10px'
                  }}>
                    <span style={{ fontSize: '0.82rem', fontWeight: 700, color: '#cf222e' }}>
                      🔍 Cấu hình Review & Retry Loop
                    </span>

                    <div>
                      <label style={{ display: 'block', fontSize: '0.78rem', fontWeight: 600, color: '#24292f', marginBottom: '4px' }}>
                        Bước cần kiểm thử (Target Step):
                      </label>
                      <select
                        value={formNode.review_target_node || ''}
                        onChange={e => {
                          setFormNode({ ...formNode, review_target_node: e.target.value });
                          setIsDirty(true);
                        }}
                        style={{
                          width: '100%', padding: '7px 10px', fontSize: '0.84rem',
                          border: '1px solid #d0d7de', borderRadius: '6px', background: '#ffffff'
                        }}
                      >
                        <option value="">— Chọn bước cần kiểm tra —</option>
                        {rawNodes.filter(n => n.id !== formNode.id).map(n => (
                          <option key={n.id} value={n.id}>{n.title} ({n.id})</option>
                        ))}
                      </select>
                    </div>

                    <div style={{ display: 'flex', gap: '10px' }}>
                      <div style={{ flex: 1 }}>
                        <label style={{ display: 'block', fontSize: '0.78rem', fontWeight: 600, color: '#24292f', marginBottom: '4px' }}>
                          Số lần làm lại tối đa:
                        </label>
                        <input
                          type="number"
                          min={1}
                          max={10}
                          value={formNode.max_retry_loops || 3}
                          onChange={e => {
                            setFormNode({ ...formNode, max_retry_loops: parseInt(e.target.value, 10) || 3 });
                            setIsDirty(true);
                          }}
                          style={{
                            width: '100%', padding: '7px 10px', fontSize: '0.84rem',
                            border: '1px solid #d0d7de', borderRadius: '6px', background: '#ffffff'
                          }}
                        />
                      </div>

                      <div style={{ flex: 1 }}>
                        <label style={{ display: 'block', fontSize: '0.78rem', fontWeight: 600, color: '#24292f', marginBottom: '4px' }}>
                          Khi vượt giới hạn:
                        </label>
                        <select
                          value={formNode.on_fail_action || 'RETRY_TARGET'}
                          onChange={e => {
                            setFormNode({ ...formNode, on_fail_action: e.target.value as any });
                            setIsDirty(true);
                          }}
                          style={{
                            width: '100%', padding: '7px 10px', fontSize: '0.84rem',
                            border: '1px solid #d0d7de', borderRadius: '6px', background: '#ffffff'
                          }}
                        >
                          <option value="RETRY_TARGET">Lặp lại bước target</option>
                          <option value="ESCALATE_TO_HUMAN">Chuyển sang Human</option>
                          <option value="BLOCK_AND_NOTIFY">Tạm khóa quy trình</option>
                        </select>
                      </div>
                    </div>
                  </div>
                )}

                {/* Directive Field */}
                <div style={{ flex: 1, display: 'flex', flexDirection: 'column' }}>
                  <label style={{ display: 'block', fontSize: '0.84rem', fontWeight: 700, color: '#24292f', marginBottom: '6px' }}>
                    Chỉ thị thực thi (Prompt):
                  </label>
                  <textarea
                    rows={6}
                    value={formNode.directive}
                    onChange={e => {
                      setFormNode({ ...formNode, directive: e.target.value });
                      setIsDirty(true);
                    }}
                    placeholder="Mô tả cụ thể nhiệm vụ nhân sự cần thực hiện ở bước này..."
                    style={{
                      width: '100%',
                      flex: 1,
                      minHeight: '140px',
                      padding: '12px',
                      fontSize: '0.88rem',
                      fontFamily: 'inherit',
                      lineHeight: '1.45',
                      border: '1px solid #d0d7de',
                      borderRadius: '6px',
                      background: '#ffffff',
                      color: '#24292f',
                      resize: 'vertical'
                    }}
                  />
                </div>
              </div>

              {/* Right Column: Artifacts, Approvals & Outgoing Edges */}
              <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                {/* Artifacts Box */}
                <div style={{
                  background: '#f6f8fa',
                  padding: '14px',
                  borderRadius: '8px',
                  border: '1px solid #d0d7de',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '12px'
                }}>
                  <span style={{ fontSize: '0.82rem', fontWeight: 700, color: '#24292f' }}>
                    📁 Artifacts dữ liệu (Input / Output)
                  </span>

                  {/* Output Artifact */}
                  <div>
                    <label style={{ display: 'block', fontSize: '0.78rem', fontWeight: 600, color: '#0969da', marginBottom: '4px' }}>
                      📤 Output Artifact:
                    </label>
                    <div style={{ display: 'flex', gap: '6px' }}>
                      <select
                        value={formNode.output_artifact_type || 'file'}
                        onChange={e => {
                          setFormNode({ ...formNode, output_artifact_type: e.target.value as any });
                          setIsDirty(true);
                        }}
                        style={{
                          width: '110px', padding: '7px 8px', fontSize: '0.82rem',
                          border: '1px solid #d0d7de', borderRadius: '6px', background: '#ffffff'
                        }}
                      >
                        <option value="file">📄 File</option>
                        <option value="dir">📁 Thư mục</option>
                      </select>
                      <input
                        type="text"
                        value={formNode.output_artifact || ''}
                        onChange={e => {
                          setFormNode({ ...formNode, output_artifact: e.target.value });
                          setIsDirty(true);
                        }}
                        placeholder={formNode.output_artifact_type === 'dir' ? 'e.g. src/code/' : 'e.g. approved_specs.md'}
                        style={{
                          flex: 1, padding: '7px 10px', fontSize: '0.84rem',
                          border: '1px solid #d0d7de', borderRadius: '6px', background: '#ffffff', color: '#24292f'
                        }}
                      />
                    </div>
                  </div>

                  {/* Multiple Input Artifacts List */}
                  <div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                      <label style={{ fontSize: '0.78rem', fontWeight: 600, color: '#57606a' }}>
                        📥 Input Artifacts (Nhiều nguồn):
                      </label>
                      <button
                        type="button"
                        onClick={() => {
                          const currentInputs = formNode.input_artifacts || (formNode.input_artifact ? [{ path: formNode.input_artifact, type: 'file' }] : []);
                          const updated = [...currentInputs, { path: '', type: 'file', from_node: '' }];
                          setFormNode({ ...formNode, input_artifacts: updated as any });
                          setIsDirty(true);
                        }}
                        style={{
                          background: 'rgba(9,105,218,0.1)', border: 'none', borderRadius: '4px',
                          color: '#0969da', fontSize: '0.75rem', fontWeight: 600, padding: '2px 8px', cursor: 'pointer'
                        }}
                      >
                        + Thêm Input
                      </button>
                    </div>

                    {(!formNode.input_artifacts || formNode.input_artifacts.length === 0) && !formNode.input_artifact ? (
                      <div style={{ fontSize: '0.78rem', color: '#8b949e', fontStyle: 'italic' }}>
                        Chưa có input artifact. Click "+ Thêm Input" để thêm.
                      </div>
                    ) : (
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                        {(formNode.input_artifacts || (formNode.input_artifact ? [{ path: formNode.input_artifact, type: 'file' }] : [])).map((item, idx) => (
                          <div key={idx} style={{ display: 'flex', gap: '6px', alignItems: 'center' }}>
                            <select
                              value={item.type || 'file'}
                              onChange={e => {
                                const list = [...(formNode.input_artifacts || [{ path: formNode.input_artifact || '', type: 'file' }])];
                                list[idx] = { ...list[idx], type: e.target.value as any };
                                setFormNode({ ...formNode, input_artifacts: list });
                                setIsDirty(true);
                              }}
                              style={{ width: '85px', padding: '5px 6px', fontSize: '0.78rem', border: '1px solid #d0d7de', borderRadius: '4px', background: '#fff' }}
                            >
                              <option value="file">📄 File</option>
                              <option value="dir">📁 Folder</option>
                            </select>

                            <input
                              type="text"
                              value={item.path || ''}
                              onChange={e => {
                                const list = [...(formNode.input_artifacts || [{ path: formNode.input_artifact || '', type: 'file' }])];
                                list[idx] = { ...list[idx], path: e.target.value };
                                setFormNode({ ...formNode, input_artifacts: list, input_artifact: list[0]?.path || '' });
                                setIsDirty(true);
                              }}
                              placeholder="Path file/folder..."
                              style={{ flex: 1, padding: '5px 8px', fontSize: '0.8rem', border: '1px solid #d0d7de', borderRadius: '4px', background: '#fff' }}
                            />

                            <select
                              value={item.from_node || ''}
                              onChange={e => {
                                const list = [...(formNode.input_artifacts || [{ path: formNode.input_artifact || '', type: 'file' }])];
                                list[idx] = { ...list[idx], from_node: e.target.value };
                                setFormNode({ ...formNode, input_artifacts: list });
                                setIsDirty(true);
                              }}
                              style={{ width: '110px', padding: '5px 6px', fontSize: '0.78rem', border: '1px solid #d0d7de', borderRadius: '4px', background: '#fff' }}
                            >
                              <option value="">Nguồn: Tĩnh</option>
                              {rawNodes.filter(n => n.id !== formNode.id).map(n => (
                                <option key={n.id} value={n.id}>← {n.title}</option>
                              ))}
                            </select>

                            <button
                              type="button"
                              onClick={() => {
                                const list = (formNode.input_artifacts || []).filter((_, i) => i !== idx);
                                setFormNode({ ...formNode, input_artifacts: list, input_artifact: list[0]?.path || '' });
                                setIsDirty(true);
                              }}
                              style={{ background: 'transparent', border: 'none', color: '#cf222e', cursor: 'pointer', padding: '2px' }}
                            >
                              ✕
                            </button>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </div>

                {/* Approval Checkbox */}
                <div style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '10px',
                  padding: '12px 14px',
                  background: 'rgba(234, 179, 8, 0.08)',
                  border: '1px solid rgba(234, 179, 8, 0.3)',
                  borderRadius: '8px'
                }}>
                  <input
                    type="checkbox"
                    id="reqApprovalCheck"
                    checked={Boolean(formNode.requires_approval)}
                    onChange={e => {
                      setFormNode({ ...formNode, requires_approval: e.target.checked ? 1 : 0 });
                      setIsDirty(true);
                    }}
                    style={{ width: '17px', height: '17px', cursor: 'pointer' }}
                  />
                  <label htmlFor="reqApprovalCheck" style={{ fontSize: '0.82rem', color: '#854d0e', fontWeight: 600, cursor: 'pointer' }}>
                    Cần Founder duyệt trước khi chuyển bước
                  </label>
                </div>

                {/* Outgoing Edges Section */}
                <div style={{
                  background: '#ffffff',
                  padding: '14px',
                  borderRadius: '8px',
                  border: '1px solid #d0d7de',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '10px'
                }}>
                  <label style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.82rem', fontWeight: 700, color: '#24292f' }}>
                    <span>🔗</span> Chuyển tiếp (Outgoing Edges)
                  </label>

                  {outgoingEdges.length === 0 ? (
                    <div style={{ fontSize: '0.8rem', color: '#8b949e', fontStyle: 'italic' }}>
                      Chưa có nhánh chuyển tiếp nào.
                    </div>
                  ) : (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', maxHeight: '120px', overflowY: 'auto' }}>
                      {outgoingEdges.map((edge, eIdx) => {
                        const toNode = rawNodes.find(n => n.id === edge.to);
                        return (
                          <div
                            key={eIdx}
                            style={{
                              display: 'flex',
                              alignItems: 'center',
                              justifyContent: 'space-between',
                              padding: '6px 10px',
                              background: '#f6f8fa',
                              borderRadius: '6px',
                              fontSize: '0.82rem',
                              border: '1px solid #d0d7de'
                            }}
                          >
                            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', minWidth: 0 }}>
                              <span style={{
                                fontSize: '0.7rem',
                                fontWeight: 700,
                                padding: '1px 6px',
                                borderRadius: '4px',
                                background: edge.condition === 'ON_QA_FAIL' ? '#ffebe9' : '#ddf4ff',
                                color: edge.condition === 'ON_QA_FAIL' ? '#cf222e' : '#0969da'
                              }}>
                                [{edge.condition}]
                              </span>
                              <span style={{ fontWeight: 600, color: '#24292f' }}>➔ {toNode?.title || edge.to}</span>
                            </div>
                            <button
                              onClick={() => onDeleteEdge(edge.from, edge.to)}
                              style={{
                                background: 'transparent',
                                border: 'none',
                                color: '#cf222e',
                                cursor: 'pointer',
                                padding: '2px',
                                display: 'flex',
                                alignItems: 'center'
                              }}
                              title="Xóa nhánh này"
                            >
                              <X size={14} />
                            </button>
                          </div>
                        );
                      })}
                    </div>
                  )}

                  {/* Add New Edge Form */}
                  {otherNodes.length > 0 && (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', background: 'rgba(9, 105, 218, 0.03)', padding: '10px', borderRadius: '6px', border: '1px solid rgba(9, 105, 218, 0.15)' }}>
                      <span style={{ fontSize: '0.75rem', fontWeight: 600, color: '#0969da' }}>+ Thêm nhánh nối tiếp:</span>
                      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6px' }}>
                        <select
                          value={newEdgeCond}
                          onChange={e => setNewEdgeCond(e.target.value)}
                          style={{ padding: '5px 8px', fontSize: '0.78rem', border: '1px solid #d0d7de', borderRadius: '4px', background: '#fff' }}
                        >
                          <option value="ON_SUCCESS">ON_SUCCESS</option>
                          <option value="ON_USER_APPROVAL">ON_USER_APPROVAL</option>
                          <option value="ON_QA_FAIL">ON_QA_FAIL (Loop)</option>
                          <option value="ALWAYS">ALWAYS</option>
                        </select>

                        <select
                          value={newEdgeTo}
                          onChange={e => setNewEdgeTo(e.target.value)}
                          style={{ padding: '5px 8px', fontSize: '0.78rem', border: '1px solid #d0d7de', borderRadius: '4px', background: '#fff' }}
                        >
                          <option value="">Chọn bước tiếp theo...</option>
                          {otherNodes.map(n => (
                            <option key={n.id} value={n.id}>
                              {n.title}
                            </option>
                          ))}
                        </select>
                      </div>

                      <button
                        disabled={!newEdgeTo}
                        onClick={() => {
                          if (newEdgeTo && selectedNodeId) {
                            onAddEdge({
                              from: selectedNodeId,
                              to: newEdgeTo,
                              condition: newEdgeCond,
                              max_loops: newEdgeCond === 'ON_QA_FAIL' ? 3 : undefined
                            });
                            setNewEdgeTo('');
                          }
                        }}
                        style={{
                          padding: '5px 10px',
                          background: newEdgeTo ? '#0969da' : '#8b949e',
                          color: '#ffffff',
                          border: 'none',
                          borderRadius: '4px',
                          fontSize: '0.78rem',
                          fontWeight: 600,
                          cursor: newEdgeTo ? 'pointer' : 'not-allowed'
                        }}
                      >
                        Thêm liên kết
                      </button>
                    </div>
                  )}
                </div>
              </div>
            </div>

            {/* Modal Action Footer */}
            <div style={{
              padding: '16px 24px',
              borderTop: '1px solid #d0d7de',
              background: '#f6f8fa',
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center'
            }}>
              {/* Delete Node Button on Left */}
              <button
                onClick={() => {
                  if (formNode) {
                    showConfirm('Xác nhận xóa bước', `Bạn có chắc muốn xóa bước "${formNode.title}" khỏi quy trình?`, () => {
                      onDeleteNode(formNode.id);
                      onSelectNode(null);
                      setIsInspectorOpen(false);
                    });
                  }
                }}
                style={{
                  padding: '9px 14px',
                  background: 'transparent',
                  color: '#cf222e',
                  border: '1px solid #cf222e',
                  borderRadius: '6px',
                  fontSize: '0.84rem',
                  fontWeight: 600,
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px'
                }}
              >
                <Trash2 size={15} /> Xóa bước
              </button>

              {/* Close & Save Buttons on Right */}
              <div style={{ display: 'flex', gap: '10px' }}>
                <button
                  onClick={() => {
                    onSelectNode(null);
                    setIsInspectorOpen(false);
                  }}
                  style={{
                    padding: '9px 16px',
                    background: '#ffffff',
                    color: '#57606a',
                    border: '1px solid #d0d7de',
                    borderRadius: '6px',
                    fontSize: '0.84rem',
                    fontWeight: 600,
                    cursor: 'pointer'
                  }}
                >
                  Đóng
                </button>

                <button
                  onClick={() => {
                    if (formNode) {
                      onUpdateNode(formNode);
                      setSaveSuccess(true);
                      setIsDirty(false);
                      setTimeout(() => {
                        setSaveSuccess(false);
                        onSelectNode(null);
                        setIsInspectorOpen(false);
                      }, 700);
                    }
                  }}
                  style={{
                    padding: '9px 22px',
                    background: saveSuccess ? '#1f883d' : '#0969da',
                    color: '#ffffff',
                    border: 'none',
                    borderRadius: '6px',
                    fontSize: '0.84rem',
                    fontWeight: 600,
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px',
                    boxShadow: '0 2px 6px rgba(9, 105, 218, 0.25)',
                    transition: 'all 0.15s ease'
                  }}
                >
                  {saveSuccess ? (
                    <>
                      <CheckCircle2 size={16} /> Đã lưu!
                    </>
                  ) : (
                    <>
                      <Save size={16} /> Lưu {isDirty && '●'}
                    </>
                  )}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Connection Modal: Quick add new edge between 2 nodes */}
      {showAddConnModal && (
        <div
          onClick={e => { if (e.target === e.currentTarget) setShowAddConnModal(false); }}
          style={{
            position: 'fixed', top: 0, left: 0, right: 0, bottom: 0,
            backgroundColor: 'rgba(15, 23, 42, 0.45)', backdropFilter: 'blur(3px)',
            display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1050, padding: '20px'
          }}
        >
          <div style={{
            width: '460px', maxWidth: '92vw', background: '#ffffff', borderRadius: '12px',
            border: '1px solid #d0d7de', boxShadow: '0 16px 48px rgba(0,0,0,0.2)', overflow: 'hidden'
          }}>
            <div style={{ padding: '14px 20px', background: '#f6f8fa', borderBottom: '1px solid #d0d7de', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <span style={{ fontSize: '1.1rem' }}>🔗</span>
                <h3 style={{ margin: 0, fontSize: '0.95rem', fontWeight: 700, color: '#24292f' }}>Thêm Kết Nối Mới</h3>
              </div>
              <button onClick={() => setShowAddConnModal(false)} style={{ background: 'transparent', border: 'none', fontSize: '1.2rem', cursor: 'pointer', color: '#57606a' }}>×</button>
            </div>

            <form onSubmit={e => {
              e.preventDefault();
              if (!connSource || !connTarget || connSource === connTarget) return;
              onAddEdge({ from: connSource, to: connTarget, condition: connCondition });
              setShowAddConnModal(false);
            }} style={{ padding: '20px', display: 'flex', flexDirection: 'column', gap: '14px' }}>
              <div>
                <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, color: '#24292f', marginBottom: '4px' }}>
                  Bước nguồn (Source Node):
                </label>
                <select
                  value={connSource}
                  onChange={e => setConnSource(e.target.value)}
                  style={{ width: '100%', padding: '8px 10px', fontSize: '0.88rem', border: '1px solid #d0d7de', borderRadius: '6px', background: '#fff' }}
                >
                  {rawNodes.map(n => (
                    <option key={n.id} value={n.id}>📤 {n.title} ({n.id})</option>
                  ))}
                </select>
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, color: '#24292f', marginBottom: '4px' }}>
                  Bước đích (Target Node):
                </label>
                <select
                  value={connTarget}
                  onChange={e => setConnTarget(e.target.value)}
                  style={{ width: '100%', padding: '8px 10px', fontSize: '0.88rem', border: '1px solid #d0d7de', borderRadius: '6px', background: '#fff' }}
                >
                  <option value="">-- Chọn bước đích --</option>
                  {rawNodes.filter(n => n.id !== connSource).map(n => (
                    <option key={n.id} value={n.id}>📥 {n.title} ({n.id})</option>
                  ))}
                </select>
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, color: '#24292f', marginBottom: '4px' }}>
                  Loại điều kiện chuyển tiếp:
                </label>
                <select
                  value={connCondition}
                  onChange={e => setConnCondition(e.target.value)}
                  style={{ width: '100%', padding: '8px 10px', fontSize: '0.88rem', border: '1px solid #d0d7de', borderRadius: '6px', background: '#fff' }}
                >
                  <option value="ON_SUCCESS">ON_SUCCESS (Thành công → Chạy tiếp)</option>
                  <option value="ON_USER_APPROVAL">ON_USER_APPROVAL (Chờ User phê duyệt)</option>
                  <option value="PARALLEL">PARALLEL (Bước song song)</option>
                  <option value="JOIN_ALL">JOIN_ALL (Gộp nhánh song song)</option>
                  <option value="ON_QA_FAIL">ON_QA_FAIL (Loop làm lại từ Reviewer)</option>
                </select>
              </div>

              <div style={{ display: 'flex', gap: '8px', justifyContent: 'flex-end', marginTop: '6px' }}>
                <button type="button" onClick={() => setShowAddConnModal(false)} style={{ padding: '8px 16px', borderRadius: '6px', border: '1px solid #d0d7de', background: 'transparent', cursor: 'pointer', fontSize: '0.85rem' }}>Hủy</button>
                <button type="submit" disabled={!connSource || !connTarget || connSource === connTarget} style={{ padding: '8px 18px', borderRadius: '6px', border: 'none', background: connSource && connTarget && connSource !== connTarget ? '#0969da' : '#8b949e', color: '#fff', fontWeight: 600, cursor: connSource && connTarget && connSource !== connTarget ? 'pointer' : 'not-allowed', fontSize: '0.85rem' }}>🔗 Nối Bước</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

