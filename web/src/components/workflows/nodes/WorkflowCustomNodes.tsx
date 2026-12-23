'use client';

import React, { memo } from 'react';
import { Handle, Position, NodeProps } from '@xyflow/react';
import {
  Bot,
  Sliders,
  Search,
  Terminal,
  FileText,
  Wrench,
  GitBranch,
  FileOutput,
  Download,
  Eye,
  CheckCircle2,
  AlertCircle,
  Clock,
  Sparkles,
  Cpu,
} from 'lucide-react';
import { WorkflowTask, WorkflowTaskStatus } from '@/lib/workflow-utils';

export interface WorkflowCustomNodeData extends Record<string, unknown> {
  label: string;
  rawTask: WorkflowTask;
  status?: WorkflowTaskStatus;
  duration_ms?: number;
  result?: string;
  onEdit?: (task: WorkflowTask) => void;
  onDelete?: (id: string) => void;
  onPreviewOutput?: (task: WorkflowTask, result?: string) => void;
}

const handleBaseStyle: React.CSSProperties = {
  width: 12,
  height: 12,
  borderRadius: '50%',
  border: '2.5px solid #ffffff',
  boxShadow: '0 0 6px rgba(0, 0, 0, 0.2)',
  cursor: 'crosshair',
  zIndex: 10,
};

function StatusBadge({
  status,
  duration_ms,
}: {
  status?: WorkflowTaskStatus;
  duration_ms?: number;
}) {
  if (!status || status === 'idle') return null;

  const config: Record<
    WorkflowTaskStatus,
    { label: string; bg: string; color: string; border: string }
  > = {
    idle: { label: 'IDLE', bg: 'rgba(148, 163, 184, 0.1)', color: '#64748b', border: '#cbd5e1' },
    running: { label: 'RUNNING', bg: 'rgba(34, 197, 94, 0.15)', color: '#16a34a', border: '#86efac' },
    done: { label: 'DONE', bg: 'rgba(99, 102, 241, 0.15)', color: '#6366f1', border: '#c7d2fe' },
    error: { label: 'ERROR', bg: 'rgba(239, 68, 68, 0.15)', color: '#dc2626', border: '#fca5a5' },
    skipped: { label: 'SKIPPED', bg: 'rgba(156, 163, 175, 0.15)', color: '#6b7280', border: '#d1d5db' },
    aborted: { label: 'ABORTED', bg: 'rgba(249, 115, 22, 0.15)', color: '#ea580c', border: '#fdba74' },
  };

  const current = config[status] || config.idle;

  return (
    <div
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: '4px',
        padding: '2px 6px',
        borderRadius: '999px',
        fontSize: '0.68rem',
        fontWeight: 700,
        backgroundColor: current.bg,
        color: current.color,
        border: `1px solid ${current.border}`,
        letterSpacing: '0.04em',
      }}
    >
      {status === 'running' && (
        <span
          style={{
            width: '6px',
            height: '6px',
            borderRadius: '50%',
            backgroundColor: current.color,
            animation: 'pulse 1s infinite',
          }}
        />
      )}
      <span>{current.label}</span>
      {duration_ms != null && (
        <span style={{ opacity: 0.85, fontSize: '0.62rem', fontWeight: 500 }}>
          ({duration_ms}ms)
        </span>
      )}
    </div>
  );
}

function AssigneeBadge({ assigneeId }: { assigneeId?: string }) {
  if (!assigneeId) return null;
  return (
    <span
      data-testid="assignee-badge"
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: '3px',
        padding: '2px 6px',
        borderRadius: '4px',
        fontSize: '0.65rem',
        fontWeight: 600,
        backgroundColor: 'rgba(99, 102, 241, 0.12)',
        color: '#4f46e5',
        border: '1px solid rgba(99, 102, 241, 0.25)',
        letterSpacing: '0.02em',
      }}
      title={`AI Employee: ${assigneeId}`}
    >
      <span style={{ fontSize: '0.72rem' }}>👤</span>
      <span>{assigneeId}</span>
    </span>
  );
}

// ─── 1. InputNode ────────────────────────────────────────────────────────
export const InputNode = memo(function InputNode({ data, selected }: NodeProps) {
  const nodeData = (data || {}) as unknown as WorkflowCustomNodeData;
  const rawTask = nodeData.rawTask || ({} as WorkflowTask);
  const status = nodeData.status || 'idle';

  return (
    <div
      style={{
        width: '230px',
        background: '#ffffff',
        borderRadius: '12px',
        border: selected
          ? '2px solid #10b981'
          : status === 'running'
          ? '2px solid #22c55e'
          : '1px solid #e2e8f0',
        boxShadow: selected
          ? '0 0 0 3px rgba(16, 185, 129, 0.25), 0 8px 20px rgba(0, 0, 0, 0.08)'
          : '0 4px 12px rgba(0, 0, 0, 0.05)',
        overflow: 'hidden',
        position: 'relative',
        transition: 'all 0.15s ease',
      }}
      onDoubleClick={() => nodeData.onEdit?.(rawTask)}
    >
      {/* Top emerald accent bar */}
      <div style={{ height: '4px', background: 'linear-gradient(90deg, #10b981, #059669)' }} />

      <div style={{ padding: '10px 12px' }}>
        {/* Header with Badge */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
          <div
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '4px',
              padding: '2px 8px',
              borderRadius: '6px',
              fontSize: '0.68rem',
              fontWeight: 700,
              background: 'rgba(16, 185, 129, 0.12)',
              color: '#059669',
            }}
          >
            <Sliders size={12} />
            <span>Input Parameters</span>
          </div>
        </div>

        {/* Title */}
        <div style={{ fontWeight: 700, fontSize: '0.88rem', color: '#0f172a', marginBottom: '4px' }}>
          {nodeData.label || rawTask.label || 'Input'}
        </div>

        {/* Description / Prompt */}
        <div
          style={{
            fontSize: '0.74rem',
            color: '#64748b',
            overflow: 'hidden',
            textOverflow: 'ellipsis',
            display: '-webkit-box',
            WebkitLineClamp: 2,
            WebkitBoxOrient: 'vertical',
            lineHeight: 1.35,
          }}
        >
          {rawTask.prompt || 'Nhập tham số khởi chạy quy trình...'}
        </div>
      </div>

      {/* Source Handle (Right) */}
      <Handle
        type="source"
        position={Position.Right}
        title="Dữ liệu đầu ra (Output Source)"
        style={{
          ...handleBaseStyle,
          background: '#10b981',
          right: -6,
        }}
      />
    </div>
  );
});

// ─── 2. AgentNode ────────────────────────────────────────────────────────
export const AgentNode = memo(function AgentNode({ data, selected }: NodeProps) {
  const nodeData = (data || {}) as unknown as WorkflowCustomNodeData;
  const rawTask = nodeData.rawTask || ({} as WorkflowTask);
  const status = nodeData.status || 'idle';

  return (
    <div
      style={{
        width: '250px',
        background: '#ffffff',
        borderRadius: '12px',
        border: selected
          ? '2px solid #3b82f6'
          : status === 'running'
          ? '2px solid #22c55e'
          : '1px solid #e2e8f0',
        boxShadow: selected
          ? '0 0 0 3px rgba(59, 130, 246, 0.25), 0 8px 20px rgba(0, 0, 0, 0.08)'
          : '0 4px 12px rgba(0, 0, 0, 0.05)',
        overflow: 'hidden',
        position: 'relative',
        transition: 'all 0.15s ease',
      }}
      onDoubleClick={() => nodeData.onEdit?.(rawTask)}
    >
      {/* Target Handle (Left) */}
      <Handle
        type="target"
        position={Position.Left}
        title="Đầu vào Agent (Input Target)"
        style={{
          ...handleBaseStyle,
          background: '#3b82f6',
          left: -6,
        }}
      />

      {/* Top blue accent bar */}
      <div style={{ height: '4px', background: 'linear-gradient(90deg, #3b82f6, #6366f1)' }} />

      <div style={{ padding: '10px 12px' }}>
        {/* Header with Avatar & Model Badge */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
            <div
              style={{
                width: '24px',
                height: '24px',
                borderRadius: '6px',
                background: 'linear-gradient(135deg, #3b82f6, #6366f1)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                color: '#ffffff',
              }}
            >
              <Bot size={14} />
            </div>
            <span
              style={{
                fontSize: '0.68rem',
                fontWeight: 700,
                padding: '2px 6px',
                borderRadius: '4px',
                background: 'rgba(59, 130, 246, 0.1)',
                color: '#2563eb',
                border: '1px solid rgba(59, 130, 246, 0.2)',
              }}
            >
              AI Agent · Claude/Gemini
            </span>
            <AssigneeBadge assigneeId={rawTask.assignee_id} />
          </div>
        </div>

        {/* Title */}
        <div style={{ fontWeight: 700, fontSize: '0.88rem', color: '#0f172a', marginBottom: '4px' }}>
          {nodeData.label || rawTask.label || 'AI Task'}
        </div>

        {/* Prompt */}
        <div
          style={{
            fontSize: '0.74rem',
            color: '#64748b',
            overflow: 'hidden',
            textOverflow: 'ellipsis',
            display: '-webkit-box',
            WebkitLineClamp: 2,
            WebkitBoxOrient: 'vertical',
            lineHeight: 1.35,
          }}
        >
          {rawTask.prompt || 'Chỉ thị thực thi AI...'}
        </div>
      </div>

      {/* Source Handle (Right) */}
      <Handle
        type="source"
        position={Position.Right}
        title="Kết quả Agent (Output Source)"
        style={{
          ...handleBaseStyle,
          background: '#3b82f6',
          right: -6,
        }}
      />
    </div>
  );
});

// ─── 3. ToolNode ─────────────────────────────────────────────────────────
export const ToolNode = memo(function ToolNode({ data, selected }: NodeProps) {
  const nodeData = (data || {}) as unknown as WorkflowCustomNodeData;
  const rawTask = nodeData.rawTask || ({} as WorkflowTask);
  const status = nodeData.status || 'idle';
  const toolName = rawTask.toolName || 'tool';

  function renderToolIcon() {
    const t = toolName.toLowerCase();
    if (t.includes('search') || t.includes('web') || t.includes('google')) {
      return <Search size={14} />;
    }
    if (t.includes('term') || t.includes('shell') || t.includes('cmd') || t.includes('exec') || t.includes('bash')) {
      return <Terminal size={14} />;
    }
    if (t.includes('file') || t.includes('doc') || t.includes('read') || t.includes('write')) {
      return <FileText size={14} />;
    }
    return <Wrench size={14} />;
  }

  return (
    <div
      style={{
        width: '240px',
        background: '#ffffff',
        borderRadius: '12px',
        border: selected
          ? '2px solid #f59e0b'
          : status === 'running'
          ? '2px solid #22c55e'
          : '1px solid #e2e8f0',
        boxShadow: selected
          ? '0 0 0 3px rgba(245, 158, 11, 0.25), 0 8px 20px rgba(0, 0, 0, 0.08)'
          : '0 4px 12px rgba(0, 0, 0, 0.05)',
        overflow: 'hidden',
        position: 'relative',
        transition: 'all 0.15s ease',
      }}
      onDoubleClick={() => nodeData.onEdit?.(rawTask)}
    >
      {/* Target Handle (Left) */}
      <Handle
        type="target"
        position={Position.Left}
        title="Tham số Tool (Input Target)"
        style={{
          ...handleBaseStyle,
          background: '#f59e0b',
          left: -6,
        }}
      />

      {/* Top amber accent bar */}
      <div style={{ height: '4px', background: 'linear-gradient(90deg, #f59e0b, #d97706)' }} />

      <div style={{ padding: '10px 12px' }}>
        {/* Header with Tool Icon & Badge */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
            <div
              style={{
                width: '24px',
                height: '24px',
                borderRadius: '6px',
                background: 'linear-gradient(135deg, #f59e0b, #d97706)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                color: '#ffffff',
              }}
            >
              {renderToolIcon()}
            </div>
            <span
              style={{
                fontSize: '0.68rem',
                fontWeight: 700,
                padding: '2px 6px',
                borderRadius: '4px',
                background: 'rgba(245, 158, 11, 0.12)',
                color: '#b45309',
                border: '1px solid rgba(245, 158, 11, 0.25)',
              }}
            >
              {rawTask.toolName || 'Công cụ'}
            </span>
            <AssigneeBadge assigneeId={rawTask.assignee_id} />
          </div>
        </div>

        {/* Title */}
        <div style={{ fontWeight: 700, fontSize: '0.88rem', color: '#0f172a', marginBottom: '4px' }}>
          {nodeData.label || rawTask.label || 'Tool Task'}
        </div>

        {/* Prompt */}
        <div
          style={{
            fontSize: '0.74rem',
            color: '#64748b',
            overflow: 'hidden',
            textOverflow: 'ellipsis',
            display: '-webkit-box',
            WebkitLineClamp: 2,
            WebkitBoxOrient: 'vertical',
            lineHeight: 1.35,
          }}
        >
          {rawTask.prompt || `Thực thi công cụ ${rawTask.toolName || ''}...`}
        </div>
      </div>

      {/* Source Handle (Right) */}
      <Handle
        type="source"
        position={Position.Right}
        title="Dữ liệu trả về (Output Source)"
        style={{
          ...handleBaseStyle,
          background: '#f59e0b',
          right: -6,
        }}
      />
    </div>
  );
});

// ─── 4. RouterNode ───────────────────────────────────────────────────────
export const RouterNode = memo(function RouterNode({ data, selected }: NodeProps) {
  const nodeData = (data || {}) as unknown as WorkflowCustomNodeData;
  const rawTask = nodeData.rawTask || ({} as WorkflowTask);
  const status = nodeData.status || 'idle';

  return (
    <div
      style={{
        width: '240px',
        minHeight: '120px',
        position: 'relative',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
      }}
      onDoubleClick={() => nodeData.onEdit?.(rawTask)}
    >
      {/* Target Handle (Left) */}
      <Handle
        type="target"
        position={Position.Left}
        id="in"
        title="Đầu vào Router (Condition Target)"
        style={{
          ...handleBaseStyle,
          background: '#8b5cf6',
          left: 4,
          top: '50%',
        }}
      />

      {/* Diamond Card Container */}
      <div
        style={{
          width: '210px',
          background: '#ffffff',
          borderRadius: '14px',
          border: selected
            ? '2px solid #8b5cf6'
            : status === 'running'
            ? '2px solid #22c55e'
            : '1.5px solid #c4b5fd',
          boxShadow: selected
            ? '0 0 0 3px rgba(139, 92, 246, 0.25), 0 8px 20px rgba(0, 0, 0, 0.08)'
            : '0 4px 14px rgba(139, 92, 246, 0.12)',
          padding: '12px 14px',
          position: 'relative',
          transition: 'all 0.15s ease',
          textAlign: 'center',
        }}
      >
        {/* Diamond Header Badge & Edit Button */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
          <div
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '4px',
              padding: '2px 8px',
              borderRadius: '999px',
              fontSize: '0.68rem',
              fontWeight: 700,
              background: 'rgba(139, 92, 246, 0.12)',
              color: '#7c3aed',
            }}
          >
            <GitBranch size={12} />
            <span>Router / Condition</span>
          </div>
        </div>

        {/* Title */}
        <div style={{ fontWeight: 700, fontSize: '0.86rem', color: '#0f172a', marginBottom: '4px' }}>
          {nodeData.label || rawTask.label || 'Condition Check'}
        </div>

        {/* Condition text */}
        <div
          style={{
            fontSize: '0.72rem',
            color: '#6b7280',
            fontFamily: 'monospace',
            background: 'rgba(139, 92, 246, 0.05)',
            padding: '4px 6px',
            borderRadius: '6px',
            border: '1px dashed #d8b4fe',
            overflow: 'hidden',
            textOverflow: 'ellipsis',
            whiteSpace: 'nowrap',
          }}
          title={rawTask.condition || rawTask.prompt}
        >
          {rawTask.condition || rawTask.prompt || 'Kiểm tra điều kiện rẽ nhánh...'}
        </div>

        {/* Ports Labels Indicator inside */}
        <div
          style={{
            display: 'flex',
            justifyContent: 'flex-end',
            flexDirection: 'column',
            position: 'absolute',
            right: '8px',
            top: '50%',
            transform: 'translateY(-50%)',
            gap: '24px',
            fontSize: '0.65rem',
            fontWeight: 800,
          }}
        >
          <span style={{ color: '#16a34a', textShadow: '0 0 2px rgba(255,255,255,0.8)' }}>YES ➔</span>
          <span style={{ color: '#dc2626', textShadow: '0 0 2px rgba(255,255,255,0.8)' }}>NO ➔</span>
        </div>
      </div>

      {/* YES Handle (Right, Top) */}
      <Handle
        type="source"
        position={Position.Right}
        id="yes"
        title="Nhánh YES (True)"
        style={{
          ...handleBaseStyle,
          background: '#22c55e',
          right: 2,
          top: '32%',
        }}
      />

      {/* NO Handle (Right, Bottom) */}
      <Handle
        type="source"
        position={Position.Right}
        id="no"
        title="Nhánh NO (False)"
        style={{
          ...handleBaseStyle,
          background: '#ef4444',
          right: 2,
          top: '68%',
        }}
      />
    </div>
  );
});

// ─── 5. OutputNode ───────────────────────────────────────────────────────
export const OutputNode = memo(function OutputNode({ data, selected }: NodeProps) {
  const nodeData = (data || {}) as unknown as WorkflowCustomNodeData;
  const rawTask = nodeData.rawTask || ({} as WorkflowTask);
  const status = nodeData.status || 'idle';
  const hasResult = Boolean(nodeData.result);

  return (
    <div
      style={{
        width: '240px',
        background: '#ffffff',
        borderRadius: '12px',
        border: selected
          ? '2px solid #ef4444'
          : status === 'running'
          ? '2px solid #22c55e'
          : '1px solid #e2e8f0',
        boxShadow: selected
          ? '0 0 0 3px rgba(239, 68, 68, 0.25), 0 8px 20px rgba(0, 0, 0, 0.08)'
          : '0 4px 12px rgba(0, 0, 0, 0.05)',
        overflow: 'hidden',
        position: 'relative',
        transition: 'all 0.15s ease',
      }}
      onDoubleClick={() => nodeData.onEdit?.(rawTask)}
    >
      {/* Target Handle (Left) */}
      <Handle
        type="target"
        position={Position.Left}
        title="Đầu vào Kết quả (Input Target)"
        style={{
          ...handleBaseStyle,
          background: '#ef4444',
          left: -6,
        }}
      />

      {/* Top red accent bar */}
      <div style={{ height: '4px', background: 'linear-gradient(90deg, #ef4444, #dc2626)' }} />

      <div style={{ padding: '10px 12px' }}>
        {/* Header with Badge */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
            <div
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '4px',
                padding: '2px 8px',
                borderRadius: '6px',
                fontSize: '0.68rem',
                fontWeight: 700,
                background: 'rgba(239, 68, 68, 0.12)',
                color: '#dc2626',
              }}
            >
              <FileOutput size={12} />
              <span>Output / Delivery</span>
            </div>
            <AssigneeBadge assigneeId={rawTask.assignee_id} />
          </div>
        </div>

        {/* Title */}
        <div style={{ fontWeight: 700, fontSize: '0.88rem', color: '#0f172a', marginBottom: '4px' }}>
          {nodeData.label || rawTask.label || 'Final Output'}
        </div>

        {/* Description */}
        <div
          style={{
            fontSize: '0.74rem',
            color: '#64748b',
            overflow: 'hidden',
            textOverflow: 'ellipsis',
            display: '-webkit-box',
            WebkitLineClamp: 2,
            WebkitBoxOrient: 'vertical',
            lineHeight: 1.35,
            marginBottom: '8px',
          }}
        >
          {rawTask.prompt || 'Xuất file hoặc gửi kết quả báo cáo...'}
        </div>

        {/* Action Buttons: Preview / Download */}
        <div style={{ display: 'flex', gap: '6px' }}>
          <button
            type="button"
            onClick={(e) => {
              e.stopPropagation();
              nodeData.onPreviewOutput?.(rawTask, nodeData.result);
            }}
            style={{
              flex: 1,
              padding: '4px 8px',
              borderRadius: '6px',
              border: '1px solid #cbd5e1',
              background: hasResult ? 'rgba(99, 102, 241, 0.08)' : '#f8fafc',
              color: hasResult ? '#4f46e5' : '#475569',
              fontSize: '0.72rem',
              fontWeight: 600,
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              gap: '4px',
            }}
            title="Xem trước kết quả xuất"
          >
            <Eye size={12} />
            <span>Preview</span>
          </button>

          <button
            type="button"
            onClick={(e) => {
              e.stopPropagation();
              if (nodeData.result) {
                const blob = new Blob([nodeData.result], { type: 'text/plain;charset=utf-8' });
                const url = URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = `${rawTask.label || 'output'}.txt`;
                a.click();
                URL.revokeObjectURL(url);
              } else {
                nodeData.onPreviewOutput?.(rawTask, nodeData.result);
              }
            }}
            style={{
              flex: 1,
              padding: '4px 8px',
              borderRadius: '6px',
              border: '1px solid #cbd5e1',
              background: '#f8fafc',
              color: '#475569',
              fontSize: '0.72rem',
              fontWeight: 600,
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              gap: '4px',
            }}
            title="Tải kết quả về máy"
          >
            <Download size={12} />
            <span>Download</span>
          </button>
        </div>
      </div>
    </div>
  );
});

export const workflowCustomNodeTypes = {
  input: InputNode,
  agent: AgentNode,
  tool: ToolNode,
  router: RouterNode,
  for_each: AgentNode,
  batch: AgentNode,
  output: OutputNode,
};
