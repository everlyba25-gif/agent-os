'use client';

import React from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import remarkMath from 'remark-math';
import rehypeKatex from 'rehype-katex';
import { KanbanTask } from './TaskCard';

interface TaskResultModalProps {
  task: KanbanTask;
  onClose: () => void;
  onOpenFileViewer: (filePath: string, taskId?: number) => void;
}

export default function TaskResultModal({
  task,
  onClose,
  onOpenFileViewer,
}: TaskResultModalProps) {
  const extractFileRefs = (text: string): string[] => {
    const matches = text.match(/["'`]([\w./-]+\.(?:md|txt|json|csv|html|py|js|ts))["'`]/g);
    if (!matches) return [];
    return [...new Set(matches.map((m) => m.replace(/["'`]/g, '')))];
  };

  const fileRefs = task.result ? extractFileRefs(task.result) : [];

  return (
    <div style={{ position: 'fixed', top: 0, left: 0, right: 0, bottom: 0, background: 'rgba(0,0,0,0.5)', zIndex: 1000, display: 'flex', alignItems: 'center', justifyContent: 'center', backdropFilter: 'blur(4px)' }}>
      <div style={{ background: 'var(--bg-color)', width: '800px', maxWidth: '90%', maxHeight: '85vh', borderRadius: '12px', boxShadow: '0 8px 32px rgba(0,0,0,0.15)', display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
        <div style={{ padding: '16px 24px', borderBottom: '1px solid var(--border-color)', display: 'flex', justifyContent: 'space-between', alignItems: 'center', background: 'var(--header-bg)' }}>
          <h2 style={{ margin: 0, fontSize: '1.1rem', color: 'var(--text-primary)' }}>Kết quả Task #{task.id}: {task.title}</h2>
          <button onClick={onClose} style={{ background: 'transparent', border: 'none', color: 'var(--text-primary)', cursor: 'pointer', fontSize: '1.2rem', lineHeight: 1 }}>&times;</button>
        </div>

        <div style={{ padding: '24px', overflowY: 'auto', flex: 1, display: 'flex', flexDirection: 'column', gap: '16px' }}>
          {task.result ? (
            <>
              {fileRefs.length > 0 && (
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', padding: '12px', background: 'rgba(9,105,218,0.06)', border: '1px solid var(--kanban-ready-border)', borderRadius: '8px' }}>
                  <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', alignSelf: 'center' }}>📂 File đã ghi:</span>
                  {fileRefs.map((fp) => (
                    <button
                      key={fp}
                      onClick={() => onOpenFileViewer(fp, task.id)}
                      style={{ display: 'flex', alignItems: 'center', gap: '6px', padding: '4px 12px', background: 'var(--accent-color)', color: '#fff', border: 'none', borderRadius: '6px', fontSize: '0.8rem', cursor: 'pointer', fontWeight: 600, transition: 'opacity 0.2s' }}
                      onMouseOver={(e) => (e.currentTarget.style.opacity = '0.85')}
                      onMouseOut={(e) => (e.currentTarget.style.opacity = '1')}
                    >
                      📄 {fp}
                    </button>
                  ))}
                </div>
              )}
              <div className="markdown-body">
                <ReactMarkdown
                  remarkPlugins={[remarkGfm, remarkMath]}
                  rehypePlugins={[rehypeKatex]}
                  components={{
                    pre: ({ node, ...props }) => <pre style={{ background: 'var(--bg-color)' }} {...props} />,
                  }}
                >
                  {task.result}
                </ReactMarkdown>
              </div>
            </>
          ) : (
            <div style={{ textAlign: 'center', color: 'var(--text-secondary)' }}>Không có kết quả nào được lưu.</div>
          )}
        </div>
      </div>
    </div>
  );
}
