'use client';

import React from 'react';
import TaskCard, { KanbanTask } from './TaskCard';

export interface ColumnConfig {
  id: string;
  title: string;
  count: number;
}

interface KanbanColumnProps {
  column: ColumnConfig;
  tasks: KanbanTask[];
  onDragOver: (e: React.DragEvent) => void;
  onDrop: (e: React.DragEvent, status: string) => void;
  onDragStart: (e: React.DragEvent, taskId: number) => void;
  onOpenTaskModal: (task: KanbanTask) => void;
  onOpenCheckpointsModal: (task: KanbanTask) => void;
  onOpenResultModal: (task: KanbanTask) => void;
  runningWorkflowsMap: Record<number, { done: number; total: number }>;
}

export default function KanbanColumn({
  column,
  tasks,
  onDragOver,
  onDrop,
  onDragStart,
  onOpenTaskModal,
  onOpenCheckpointsModal,
  onOpenResultModal,
  runningWorkflowsMap,
}: KanbanColumnProps) {
  return (
    <div
      onDragOver={onDragOver}
      onDrop={(e) => onDrop(e, column.id)}
      style={{
        flex: '0 0 310px',
        width: '310px',
        minWidth: '290px',
        background: 'var(--column-bg)',
        border: '1px solid var(--border-color)',
        borderRadius: '12px',
        display: 'flex',
        flexDirection: 'column',
        height: '100%',
        boxSizing: 'border-box',
      }}
    >
      <div
        style={{
          padding: '16px 20px',
          borderBottom: '1px solid var(--border-color)',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          background: 'var(--header-bg)',
          borderRadius: '12px 12px 0 0',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <h2 style={{ margin: 0, fontSize: '0.95rem', fontWeight: '700', color: 'var(--text-primary)', textTransform: 'uppercase', letterSpacing: '0.5px' }}>
            {column.title}
          </h2>
        </div>
        <span style={{ fontSize: '0.75rem', fontWeight: 600, background: 'var(--bg-color)', color: 'var(--text-secondary)', padding: '2px 8px', borderRadius: '12px', border: '1px solid var(--border-color)' }}>
          {column.count}
        </span>
      </div>

      <div className="column-card-list" style={{ padding: '16px', display: 'flex', flexDirection: 'column', gap: '12px', overflowY: 'auto', flex: 1 }}>
        {tasks.map((task) => (
          <TaskCard
            key={task.id}
            task={task}
            workflowTrace={runningWorkflowsMap[task.id]}
            onOpenTaskModal={onOpenTaskModal}
            onOpenCheckpointsModal={onOpenCheckpointsModal}
            onOpenResultModal={onOpenResultModal}
            onDragStart={onDragStart}
          />
        ))}

        {tasks.length === 0 && (
          <div
            style={{
              height: '100%',
              minHeight: '120px',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              color: 'var(--text-secondary)',
              fontSize: '0.85rem',
              border: '1px dashed var(--border-color)',
              borderRadius: '8px',
            }}
          >
            Kéo thả task vào đây
          </div>
        )}
      </div>
    </div>
  );
}
