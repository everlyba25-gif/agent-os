'use client';

import React from 'react';
import { KanbanTask } from './TaskCard';

interface CheckpointsModalProps {
  task: KanbanTask;
  checkpoints: any[];
  onClose: () => void;
}

export default function CheckpointsModal({
  task,
  checkpoints,
  onClose,
}: CheckpointsModalProps) {
  return (
    <div style={{ position: 'fixed', top: 0, left: 0, right: 0, bottom: 0, background: 'rgba(0,0,0,0.5)', zIndex: 1000, display: 'flex', alignItems: 'center', justifyContent: 'center', backdropFilter: 'blur(4px)' }}>
      <div style={{ background: 'var(--bg-color)', width: '700px', maxWidth: '90%', maxHeight: '85vh', borderRadius: '12px', boxShadow: '0 8px 32px rgba(0,0,0,0.15)', display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
        <div style={{ padding: '16px 24px', borderBottom: '1px solid var(--border-color)', display: 'flex', justifyContent: 'space-between', alignItems: 'center', background: 'var(--header-bg)' }}>
          <h2 style={{ margin: 0, fontSize: '1.1rem', color: 'var(--text-primary)' }}>Tiến trình thực thi Agent (Task #{task.id})</h2>
          <button onClick={onClose} style={{ background: 'transparent', border: 'none', color: 'var(--text-primary)', cursor: 'pointer', fontSize: '1.2rem', lineHeight: 1 }}>&times;</button>
        </div>

        <div style={{ padding: '24px', overflowY: 'auto', flex: 1 }}>
          {checkpoints.length > 0 ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
              {checkpoints.map((cp, idx) => (
                <div key={idx} style={{ padding: '12px', borderRadius: '8px', background: 'var(--header-bg)', border: '1px solid var(--border-color)' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '8px' }}>
                    <span style={{ fontWeight: 600, color: 'var(--accent-color)', fontSize: '0.85rem' }}>
                      Bước #{cp.step_index}: Tool `{cp.action_tool}`
                    </span>
                    <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>{cp.created_at}</span>
                  </div>
                  {cp.action_input && (
                    <pre style={{ margin: '0 0 8px 0', padding: '8px', background: 'var(--bg-color)', borderRadius: '6px', fontSize: '0.78rem', overflowX: 'auto', color: 'var(--text-primary)' }}>
                      Input: {cp.action_input}
                    </pre>
                  )}
                  {cp.observation && (
                    <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', maxHeight: '150px', overflowY: 'auto' }}>
                      Observation: {cp.observation}
                    </div>
                  )}
                </div>
              ))}
            </div>
          ) : (
            <div style={{ textAlign: 'center', color: 'var(--text-secondary)' }}>Chưa có checkpoint nào. Agent đang bắt đầu thực thi...</div>
          )}
        </div>
      </div>
    </div>
  );
}
