"use client";

import React from 'react';
import { Clock, LayoutGrid } from 'lucide-react';
import type { WorkflowListItem } from './workflowTypes';

export interface WorkflowManagerTableViewProps {
  workflowList: WorkflowListItem[];
  activeWorkflowId: string;
  isRunning: boolean;
  onBackToGallery: () => void;
  onOpenGenerateModal: () => void;
  onCreateNew: () => void;
  onOpenSchedule: (wf: WorkflowListItem) => void;
  onToggleSchedule: (wf: WorkflowListItem, e?: React.MouseEvent) => void;
  onOpenStudio: (wf: WorkflowListItem) => void;
  onRunWorkflow: (wf: WorkflowListItem) => void;
  onStopWorkflow: () => void;
  onDeleteWorkflow: (crewId: string) => void;
}

export default function WorkflowManagerTableView({
  workflowList,
  activeWorkflowId,
  isRunning,
  onBackToGallery,
  onOpenGenerateModal,
  onCreateNew,
  onOpenSchedule,
  onToggleSchedule,
  onOpenStudio,
  onRunWorkflow,
  onStopWorkflow,
  onDeleteWorkflow,
}: WorkflowManagerTableViewProps) {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', gap: '20px', padding: '24px' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <h1 style={{ fontSize: '1.25rem', color: 'var(--text-primary)', fontWeight: 700, margin: 0, letterSpacing: '-0.2px' }}>
            Workflow Manager
          </h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem', marginTop: '2px', margin: 0 }}>
            Manage and monitor your DAG workflows.
          </p>
        </div>
        <div style={{ display: 'flex', gap: '10px' }}>
          <button
            className="toolbar-btn"
            style={{
              background: 'linear-gradient(135deg,#4f46e5,#7c3aed)',
              color: '#fff',
              fontWeight: 700,
              padding: '10px 20px',
              border: 'none',
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              borderRadius: '8px',
              cursor: 'pointer',
              boxShadow: '0 2px 8px rgba(79,70,229,0.3)',
            }}
            onClick={onBackToGallery}
          >
            <LayoutGrid size={16} />
            <span>Xem dạng thẻ</span>
          </button>
          <button
            className="toolbar-btn"
            style={{
              background: 'linear-gradient(135deg,#6366f1,#8b5cf6)',
              color: '#fff',
              fontWeight: 700,
              padding: '10px 20px',
              border: 'none',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
            }}
            onClick={onOpenGenerateModal}
          >
            <span>🪄</span> Create with AI
          </button>
          <button
            className="toolbar-btn"
            style={{
              background: 'var(--accent-color)',
              color: '#fff',
              fontWeight: 700,
              padding: '10px 20px',
              border: 'none',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
            }}
            onClick={onCreateNew}
          >
            <span style={{ fontSize: '1.2rem', fontWeight: 800 }}>+</span> New
          </button>
        </div>
      </div>

      <div style={{ background: 'var(--panel-bg)', borderRadius: '12px', border: '1px solid var(--border-color)', overflow: 'auto', flex: 1, minHeight: 0 }}>
        <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', display: 'block', overflowY: 'auto' }}>
          <thead style={{ position: 'sticky', top: 0, zIndex: 1, display: 'table', width: '100%', tableLayout: 'fixed' }}>
            <tr style={{ background: 'var(--panel-bg)', borderBottom: '1px solid var(--border-color)' }}>
              <th style={{ padding: '16px', color: 'var(--text-secondary)', fontWeight: 600, width: '26%' }}>Workflow Name</th>
              <th style={{ padding: '16px', color: 'var(--text-secondary)', fontWeight: 600, width: '18%' }}>ID</th>
              <th style={{ padding: '16px', color: 'var(--text-secondary)', fontWeight: 600, width: '22%' }}>Trigger / Lịch trình</th>
              <th style={{ padding: '16px', color: 'var(--text-secondary)', fontWeight: 600, width: '14%' }}>Created At</th>
              <th style={{ padding: '16px', color: 'var(--text-secondary)', fontWeight: 600, textAlign: 'right', width: '20%' }}>Actions</th>
            </tr>
          </thead>
          <tbody style={{ display: 'table', width: '100%', tableLayout: 'fixed' }}>
            {workflowList.length === 0 ? (
              <tr>
                <td colSpan={5} style={{ padding: '32px', textAlign: 'center', color: 'var(--text-secondary)' }}>
                  No workflows found.
                </td>
              </tr>
            ) : (
              workflowList.map((w) => {
                const isScheduled = w.trigger_type === 'schedule';
                const isActive = w.schedule_status === 'active';
                return (
                  <tr key={w.crew_id} style={{ borderBottom: '1px solid var(--border-color)', display: 'table', width: '100%', tableLayout: 'fixed' }}>
                    <td style={{ padding: '16px', fontWeight: 600, color: 'var(--text-primary)', width: '26%' }}>{w.name}</td>
                    <td style={{ padding: '16px', color: 'var(--text-secondary)', fontSize: '0.85rem', width: '18%' }}>{w.crew_id}</td>
                    <td style={{ padding: '16px', width: '22%' }}>
                      {isScheduled ? (
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
                          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                            <span
                              onClick={(e) => onToggleSchedule(w, e)}
                              title={isActive ? 'Bấm để tạm dừng' : 'Bấm để kích hoạt'}
                              style={{
                                display: 'inline-flex',
                                alignItems: 'center',
                                gap: '4px',
                                padding: '2px 8px',
                                borderRadius: '12px',
                                fontSize: '0.75rem',
                                fontWeight: 600,
                                cursor: 'pointer',
                                background: isActive ? 'rgba(34, 197, 94, 0.12)' : 'rgba(107, 114, 128, 0.12)',
                                color: isActive ? '#16a34a' : 'var(--text-secondary)',
                                border: `1px solid ${isActive ? 'rgba(34, 197, 94, 0.3)' : 'rgba(107, 114, 128, 0.3)'}`,
                              }}
                            >
                              <span>{isActive ? '● Active' : '○ Paused'}</span>
                            </span>
                            <span style={{ fontSize: '0.8rem', color: 'var(--text-primary)', fontFamily: 'monospace' }}>
                              ⏰ {w.cron_expression || '0 8 * * *'}
                            </span>
                          </div>
                          {w.next_run_at && isActive && (
                            <div style={{ fontSize: '0.72rem', color: 'var(--text-secondary)' }}>
                              Lần tới: {new Date(w.next_run_at).toLocaleString([], { month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit' })}
                            </div>
                          )}
                        </div>
                      ) : (
                        <span
                          style={{
                            display: 'inline-flex',
                            alignItems: 'center',
                            gap: '4px',
                            padding: '2px 8px',
                            borderRadius: '12px',
                            fontSize: '0.75rem',
                            background: 'rgba(0, 0, 0, 0.04)',
                            color: 'var(--text-secondary)',
                            border: '1px solid var(--border-color)',
                          }}
                        >
                          🖐️ Thủ công
                        </span>
                      )}
                    </td>
                    <td style={{ padding: '16px', color: 'var(--text-secondary)', fontSize: '0.85rem', width: '14%' }}>
                      {new Date(w.created_at).toLocaleDateString()}
                    </td>
                    <td style={{ padding: '16px', textAlign: 'right', width: '20%' }}>
                      <div style={{ display: 'flex', gap: '6px', justifyContent: 'flex-end', alignItems: 'center' }}>
                        <button
                          className="toolbar-btn"
                          title="Cấu hình lịch trình tự động"
                          onClick={() => onOpenSchedule(w)}
                          style={{ padding: '6px 10px', display: 'flex', alignItems: 'center', gap: '4px', fontSize: '0.8rem' }}
                        >
                          <Clock size={13} />
                          <span>Lịch</span>
                        </button>
                        <button
                          className="toolbar-btn"
                          onClick={() => onOpenStudio(w)}
                          style={{ padding: '6px 12px', fontSize: '0.8rem', background: '#e0e7ff', color: '#4338ca', fontWeight: 600, border: '1px solid #c7d2fe' }}
                        >
                          🎨 Studio
                        </button>
                        {isRunning && activeWorkflowId === w.crew_id ? (
                          <button
                            className="toolbar-btn"
                            style={{ color: '#ef4444', borderColor: '#ef4444', background: 'rgba(239,68,68,0.1)', padding: '6px 10px', fontSize: '0.8rem' }}
                            onClick={onStopWorkflow}
                          >
                            🛑 Dừng
                          </button>
                        ) : (
                          <button
                            className="toolbar-btn"
                            style={{ color: '#22c55e', borderColor: '#22c55e', padding: '6px 10px', fontSize: '0.8rem' }}
                            onClick={() => onRunWorkflow(w)}
                          >
                            ▶️ Run
                          </button>
                        )}
                        <button
                          className="toolbar-btn"
                          style={{ color: '#ef4444', borderColor: '#ef4444', padding: '6px 8px', fontSize: '0.8rem' }}
                          onClick={() => onDeleteWorkflow(w.crew_id)}
                        >
                          🗑️
                        </button>
                      </div>
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
      <style
        dangerouslySetInnerHTML={{
          __html: `
          .toolbar-btn {
            background: var(--panel-bg);
            border: 1px solid var(--border-color);
            color: var(--text-primary);
            padding: 8px 16px;
            border-radius: 8px;
            font-size: 0.875rem;
            font-weight: 500;
            cursor: pointer;
            transition: all 0.2s;
          }
          .toolbar-btn:hover:not(:disabled) {
            background: var(--bg-color);
            opacity: 0.85;
          }
          .toolbar-btn:disabled {
            opacity: 0.5;
            cursor: not-allowed;
          }
        `,
        }}
      />
    </div>
  );
}
