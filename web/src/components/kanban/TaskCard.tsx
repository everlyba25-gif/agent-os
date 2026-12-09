'use client';

import React from 'react';

export interface KanbanTask {
  id: number;
  title: string;
  description: string;
  status: string;
  assigned_agent: string | null;
  assignee_id?: string | null;
  is_human_task?: boolean | number;
  project_id: number | null;
  phase_id?: number | null;
  feature_id?: number | null;
  checklist?: string;
  autopilot?: number;
  workflow_inputs?: string;
  result?: string;
  node_type?: string;
  retry_count?: number;
  max_retry_loops?: number;
  input_artifact_paths?: string;
  output_artifact_path?: string;
  output_artifact_type?: string;
}

interface TaskCardProps {
  task: KanbanTask;
  workflowTrace?: { done: number; total: number };
  onOpenTaskModal: (task: KanbanTask) => void;
  onOpenCheckpointsModal: (task: KanbanTask) => void;
  onOpenResultModal: (task: KanbanTask) => void;
  onDragStart: (e: React.DragEvent, taskId: number) => void;
}

export default function TaskCard({
  task,
  workflowTrace,
  onOpenTaskModal,
  onOpenCheckpointsModal,
  onOpenResultModal,
  onDragStart,
}: TaskCardProps) {
  const isAutopilot = task.autopilot === 1;

  let checklistCountStr = null;
  if (task.checklist) {
    try {
      const items = JSON.parse(task.checklist);
      if (Array.isArray(items) && items.length > 0) {
        const doneCount = items.filter((i: any) => i.done).length;
        checklistCountStr = `${doneCount}/${items.length} mục hoàn thành`;
      }
    } catch (e) {
      // ignore
    }
  }

  return (
    <div
      draggable
      onDragStart={(e) => onDragStart(e, task.id)}
      onClick={() => onOpenTaskModal(task)}
      style={{
        background: 'var(--card-bg)',
        border: isAutopilot ? '1px dashed var(--accent-color)' : '1px solid var(--border-color)',
        borderRadius: '10px',
        padding: '14px',
        fontSize: '0.9rem',
        boxShadow: isAutopilot ? '0 2px 8px rgba(9, 105, 218, 0.08)' : '0 2px 6px rgba(0,0,0,0.04)',
        transition: 'all 0.2s ease',
        cursor: 'grab',
        position: 'relative',
      }}
      onMouseOver={(e) => {
        e.currentTarget.style.transform = 'translateY(-2px)';
        e.currentTarget.style.borderColor = 'var(--accent-color)';
        e.currentTarget.style.boxShadow = '0 4px 12px rgba(0,0,0,0.08)';
      }}
      onMouseOut={(e) => {
        e.currentTarget.style.transform = 'translateY(0)';
        e.currentTarget.style.borderColor = isAutopilot ? 'var(--accent-color)' : 'var(--border-color)';
        e.currentTarget.style.boxShadow = isAutopilot ? '0 2px 8px rgba(9, 105, 218, 0.08)' : '0 2px 6px rgba(0,0,0,0.04)';
      }}
    >
      {isAutopilot && (
        <div
          style={{
            position: 'absolute',
            top: '10px',
            right: '10px',
            display: 'flex',
            alignItems: 'center',
            gap: '4px',
            fontSize: '0.68rem',
            color: 'var(--accent-color)',
            fontWeight: 600,
            background: 'rgba(9, 105, 218, 0.08)',
            padding: '2px 6px',
            borderRadius: '4px',
          }}
        >
          <span
            style={{
              display: 'inline-block',
              width: '6px',
              height: '6px',
              borderRadius: '50%',
              background: 'var(--accent-color)',
              animation: 'pulse 1.5s infinite',
            }}
          ></span>
          AUTOPILOT
        </div>
      )}
      <div style={{ fontWeight: '600', color: 'var(--text-primary)', marginBottom: '6px', paddingRight: isAutopilot ? '80px' : '0' }}>
        #{task.id}: {task.title}
      </div>
      <div
        style={{
          color: 'var(--text-secondary)',
          fontSize: '0.82rem',
          lineHeight: '1.4',
          minHeight: '34px',
          display: '-webkit-box',
          WebkitLineClamp: 3,
          WebkitBoxOrient: 'vertical',
          overflow: 'hidden',
        }}
      >
        {task.description || 'No description'}
      </div>

      {checklistCountStr && (
        <div style={{ marginTop: '8px', fontSize: '0.72rem', color: 'var(--text-secondary)' }}>
          📋 {checklistCountStr}
        </div>
      )}

      <div style={{ marginTop: '10px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div style={{ display: 'flex', gap: '6px', alignItems: 'center', flexWrap: 'wrap' }}>
          {task.feature_id && (
            <span
              style={{
                fontSize: '0.68rem',
                fontWeight: 700,
                background: 'rgba(9, 105, 218, 0.1)',
                border: '1px solid rgba(9, 105, 218, 0.25)',
                color: 'var(--accent-color, #0969da)',
                padding: '1px 6px',
                borderRadius: '4px',
                display: 'inline-flex',
                alignItems: 'center',
                gap: '3px'
              }}
            >
              ⚡ Feature #{task.feature_id}
            </span>
          )}
          {task.node_type === 'REVIEWER' && (
            <span
              style={{
                fontSize: '0.7rem',
                fontWeight: 700,
                background: 'rgba(239, 68, 68, 0.15)',
                border: '1px solid #ef4444',
                color: '#cf222e',
                padding: '2px 8px',
                borderRadius: '6px',
                display: 'inline-flex',
                alignItems: 'center',
                gap: '4px'
              }}
            >
              🔍 Reviewer {task.retry_count ? `(${task.retry_count}/${task.max_retry_loops || 3})` : ''}
            </span>
          )}

          {task.is_human_task || task.assignee_id === 'emp_human' ? (
            <span
              style={{
                fontSize: '0.7rem',
                fontWeight: 700,
                background: 'rgba(56, 139, 253, 0.15)',
                border: '1px solid #388bfd',
                color: '#388bfd',
                padding: '2px 8px',
                borderRadius: '6px',
                display: 'inline-flex',
                alignItems: 'center',
                gap: '4px'
              }}
            >
              👤 Human Action
            </span>
          ) : task.assignee_id ? (
            <span
              style={{
                fontSize: '0.7rem',
                fontWeight: 600,
                background: 'rgba(255, 255, 255, 0.05)',
                border: '1px solid var(--border-color)',
                color: 'var(--text-secondary)',
                padding: '2px 8px',
                borderRadius: '6px',
              }}
            >
              🤖 @{task.assignee_id.replace('emp_', '')}
            </span>
          ) : task.assigned_agent ? (
            <span
              style={{
                fontSize: '0.72rem',
                fontWeight: 600,
                display: 'inline-block',
                background: 'rgba(9, 105, 218, 0.08)',
                border: '1px solid var(--kanban-ready-border)',
                color: 'var(--accent-color)',
                padding: '2px 8px',
                borderRadius: '6px',
              }}
            >
              @{task.assigned_agent}
            </span>
          ) : null}
        </div>
        <div style={{ display: 'flex', gap: '6px' }}>
          {task.status === 'running' && !task.assigned_agent?.startsWith('workflow:') && (
            <button
              onClick={(e) => {
                e.stopPropagation();
                onOpenCheckpointsModal(task);
              }}
              title="Xem các bước"
              style={{ background: 'transparent', border: 'none', cursor: 'pointer', fontSize: '0.85rem' }}
            >
              👁️
            </button>
          )}
          {task.status === 'done' && task.result && (
            <button
              onClick={(e) => {
                e.stopPropagation();
                onOpenResultModal(task);
              }}
              title="Xem kết quả"
              style={{ background: 'transparent', border: 'none', cursor: 'pointer', fontSize: '0.85rem' }}
            >
              📄
            </button>
          )}
        </div>
      </div>

      {task.assigned_agent?.startsWith('workflow:') && task.status === 'running' && workflowTrace && (
        <div style={{ marginTop: '8px', fontSize: '0.75rem', fontWeight: 600, color: '#b08000', display: 'flex', alignItems: 'center', gap: '6px' }}>
          <span
            style={{
              display: 'inline-block',
              width: '10px',
              height: '10px',
              border: '2px solid #b08000',
              borderTopColor: 'transparent',
              borderRadius: '50%',
              animation: 'spin 1s linear infinite',
            }}
          ></span>
          Đang chạy: Node {workflowTrace.done}/{workflowTrace.total}
        </div>
      )}
    </div>
  );
}
