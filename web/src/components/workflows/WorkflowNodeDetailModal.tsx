'use client';

import React, { useEffect, useId, useRef, useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import {
  Check,
  CheckCircle2,
  Clock,
  Copy,
  Download,
  Eye,
  Loader2,
  RotateCcw,
  SkipForward,
  X,
  XCircle,
} from 'lucide-react';
import type { RerunEligibility, WorkflowTask, WorkflowTaskStatus } from '@/lib/workflow-utils';
import type { PreviewableWorkflowFile } from './WorkflowFileViewerModal';
import { parseForEachProgress } from './workflowTypes';

export interface NodeDetailDocItem {
  url: string;
  name: string;
  ext: string;
  size?: number;
}

export interface WorkflowNodeDetailModalProps {
  isOpen: boolean;
  task: WorkflowTask | null;
  status: WorkflowTaskStatus | string;
  durationMs?: number;
  result: string;
  steps: any[];
  docItems: NodeDetailDocItem[];
  nodeIcon: React.ReactNode;
  rerunEligibility?: RerunEligibility;
  onRetryFromNode?: (nodeId: string) => void;
  onPreviewFile: (file: PreviewableWorkflowFile) => void;
  onOpenDubbingPreview?: () => void;
  onClose: () => void;
}

function getDetailStatusBadge(status: WorkflowTaskStatus | string) {
  switch (status) {
    case 'running':
      return {
        label: 'Đang chạy',
        color: '#2563eb',
        bg: 'rgba(37, 99, 235, 0.12)',
        icon: <Loader2 size={13} className="animate-spin" />,
      };
    case 'done':
      return {
        label: 'Thành công',
        color: '#16a34a',
        bg: 'rgba(22, 163, 74, 0.12)',
        icon: <CheckCircle2 size={13} />,
      };
    case 'error':
      return {
        label: 'Lỗi',
        color: '#dc2626',
        bg: 'rgba(220, 38, 38, 0.12)',
        icon: <XCircle size={13} />,
      };
    case 'aborted':
      return {
        label: 'Đã dừng',
        color: '#d97706',
        bg: 'rgba(217, 119, 6, 0.12)',
        icon: <XCircle size={13} />,
      };
    case 'skipped':
      return {
        label: 'Bỏ qua',
        color: '#64748b',
        bg: 'rgba(100, 116, 139, 0.12)',
        icon: <SkipForward size={13} />,
      };
    default:
      return {
        label: 'Chờ thực thi',
        color: '#64748b',
        bg: 'rgba(148, 163, 184, 0.14)',
        icon: <Clock size={13} />,
      };
  }
}

function formatBytes(bytes?: number): string {
  if (bytes === undefined || bytes === null) return '';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export default function WorkflowNodeDetailModal({
  isOpen,
  task,
  status,
  durationMs,
  result,
  steps,
  docItems,
  nodeIcon,
  rerunEligibility,
  onRetryFromNode,
  onPreviewFile,
  onOpenDubbingPreview,
  onClose,
}: WorkflowNodeDetailModalProps) {
  const dialogRef = useRef<HTMLDialogElement | null>(null);
  const titleId = useId();
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;

    if (isOpen && task) {
      if (!dialog.open) {
        if (typeof dialog.showModal === 'function') {
          dialog.showModal();
        } else {
          dialog.setAttribute('open', '');
        }
      }
    } else if (dialog.open) {
      if (typeof dialog.close === 'function') {
        dialog.close();
      } else {
        dialog.removeAttribute('open');
      }
    }
  }, [isOpen, task]);

  // Light-dismiss fallback for browsers without native dialog closedby="any"
  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog || !isOpen) return;
    if ('closedBy' in HTMLDialogElement.prototype) return;

    const outside = (e: PointerEvent) => {
      const r = dialog.getBoundingClientRect();
      return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
    };
    let pressedOutside = false;
    const onPointerDown = (e: PointerEvent) => {
      pressedOutside = outside(e);
    };
    const onPointerUp = (e: PointerEvent) => {
      if (pressedOutside && outside(e)) {
        onClose();
      }
    };

    dialog.addEventListener('pointerdown', onPointerDown);
    dialog.addEventListener('pointerup', onPointerUp);
    return () => {
      dialog.removeEventListener('pointerdown', onPointerDown);
      dialog.removeEventListener('pointerup', onPointerUp);
    };
  }, [isOpen, onClose]);

  if (!isOpen || !task) {
    return (
      <dialog
        ref={dialogRef}
        className="wf-node-detail-dialog"
        aria-labelledby={titleId}
        {...({ closedby: 'any' } as any)}
      />
    );
  }

  const badge = getDetailStatusBadge(status);
  const instructionText = task.type === 'router' ? task.condition : task.prompt;

  const handleCopy = () => {
    if (!result) return;
    navigator.clipboard.writeText(result);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  return (
    <>
      <style>{`
        dialog.wf-node-detail-dialog {
          margin: auto;
          padding: 0;
          border: 1px solid var(--border-color, #e2e8f0);
          border-radius: 14px;
          background: var(--panel-bg, #ffffff);
          color: var(--text-primary, #0f172a);
          width: min(760px, 92vw);
          max-height: 85vh;
          box-shadow: 0 24px 60px rgba(15, 23, 42, 0.28);
          overflow: hidden;
        }
        dialog.wf-node-detail-dialog[open] {
          display: flex;
          flex-direction: column;
        }
        dialog.wf-node-detail-dialog:modal {
          overscroll-behavior: contain;
        }
        dialog.wf-node-detail-dialog::backdrop {
          background: rgba(15, 23, 42, 0.52);
          backdrop-filter: blur(4px);
          overflow: hidden;
          overscroll-behavior: contain;
        }
      `}</style>
      <dialog
        ref={dialogRef}
        className="wf-node-detail-dialog"
        aria-labelledby={titleId}
        onCancel={(e) => {
          e.preventDefault();
          onClose();
        }}
        onClose={() => {
          if (isOpen) onClose();
        }}
        {...({ closedby: 'any' } as any)}
      >
        {/* Header */}
        <div
          style={{
            padding: '14px 18px',
            borderBottom: '1px solid var(--border-color, #e2e8f0)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: '12px',
            background: 'var(--bg-color, #f8fafc)',
            flexShrink: 0,
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px', minWidth: 0, flex: 1 }}>
            <div
              style={{
                width: '32px',
                height: '32px',
                borderRadius: '50%',
                background: 'rgba(99, 102, 241, 0.1)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                flexShrink: 0,
              }}
            >
              {nodeIcon}
            </div>
            <div style={{ minWidth: 0, flex: 1 }}>
              <h1
                id={titleId}
                style={{
                  margin: 0,
                  fontSize: '0.98rem',
                  fontWeight: 700,
                  color: 'var(--text-primary, #0f172a)',
                  overflow: 'hidden',
                  textOverflow: 'ellipsis',
                  whiteSpace: 'nowrap',
                }}
              >
                {task.label}
              </h1>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginTop: '3px', flexWrap: 'wrap' }}>
                <span
                  style={{
                    fontSize: '0.68rem',
                    fontWeight: 700,
                    textTransform: 'uppercase',
                    color: 'var(--text-secondary, #64748b)',
                  }}
                >
                  {task.type || 'agent'}
                  {task.toolName ? ` · ${task.toolName}` : ''}
                </span>
                <span
                  style={{
                    fontSize: '0.7rem',
                    fontWeight: 600,
                    color: badge.color,
                    background: badge.bg,
                    padding: '1px 8px',
                    borderRadius: '999px',
                    display: 'inline-flex',
                    alignItems: 'center',
                    gap: '4px',
                  }}
                >
                  {badge.icon}
                  {badge.label}
                </span>
                {durationMs != null && (
                  <span style={{ fontSize: '0.7rem', color: 'var(--text-secondary, #64748b)', fontFamily: 'monospace' }}>
                    {(durationMs / 1000).toFixed(1)}s
                  </span>
                )}
              </div>
            </div>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexShrink: 0 }}>
            {result && (
              <button
                type="button"
                onClick={handleCopy}
                title="Sao chép kết quả"
                style={{
                  height: '30px',
                  padding: '0 10px',
                  borderRadius: '7px',
                  border: '1px solid var(--border-color, #e2e8f0)',
                  background: 'var(--panel-bg, #ffffff)',
                  color: 'var(--text-secondary, #475569)',
                  fontSize: '0.75rem',
                  fontWeight: 600,
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: '5px',
                  cursor: 'pointer',
                }}
              >
                {copied ? <Check size={13} color="#16a34a" /> : <Copy size={13} />}
                <span>{copied ? 'Đã chép' : 'Sao chép'}</span>
              </button>
            )}
            <button
              type="button"
              onClick={onClose}
              aria-label="Đóng chi tiết node"
              title="Đóng"
              style={{
                width: '30px',
                height: '30px',
                borderRadius: '7px',
                border: '1px solid var(--border-color, #e2e8f0)',
                background: 'var(--panel-bg, #ffffff)',
                color: 'var(--text-secondary, #64748b)',
                display: 'inline-flex',
                alignItems: 'center',
                justifyContent: 'center',
                cursor: 'pointer',
              }}
            >
              <X size={16} />
            </button>
          </div>
        </div>

        {/* Scrollable Body */}
        <div
          style={{
            flex: 1,
            minHeight: 0,
            overflowY: 'auto',
            padding: '16px 18px',
            display: 'flex',
            flexDirection: 'column',
            gap: '14px',
            background: 'var(--panel-bg, #ffffff)',
          }}
        >
          {/* Instruction / Prompt */}
          {instructionText && (
            <div
              style={{
                padding: '10px 12px',
                borderRadius: '9px',
                border: '1px solid var(--border-color, #e2e8f0)',
                background: 'var(--bg-color, #f8fafc)',
              }}
            >
              <div
                style={{
                  fontSize: '0.7rem',
                  fontWeight: 700,
                  textTransform: 'uppercase',
                  letterSpacing: '0.04em',
                  color: 'var(--text-secondary, #64748b)',
                  marginBottom: '4px',
                }}
              >
                {task.type === 'router' ? 'Điều kiện rẽ nhánh' : 'Cấu hình / Prompt của node'}
              </div>
              <div
                style={{
                  fontSize: '0.78rem',
                  color: 'var(--text-primary, #334155)',
                  whiteSpace: 'pre-wrap',
                  wordBreak: 'break-word',
                  maxHeight: '110px',
                  overflowY: 'auto',
                  fontFamily: task.type === 'tool' ? 'monospace' : 'inherit',
                }}
              >
                {String(instructionText)}
              </div>
            </div>
          )}

          {/* Steps executed */}
          {steps.length > 0 && (() => {
            const batchProgress = parseForEachProgress(steps);
            return (
            <div
              style={{
                padding: '10px 12px',
                borderRadius: '9px',
                border: '1px solid var(--border-color, #e2e8f0)',
                background: 'var(--bg-color, #f8fafc)',
                display: 'flex',
                flexDirection: 'column',
                gap: '8px',
              }}
            >
              <div
                style={{
                  fontSize: '0.7rem',
                  fontWeight: 700,
                  textTransform: 'uppercase',
                  letterSpacing: '0.04em',
                  color: 'var(--text-secondary, #64748b)',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                }}
              >
                <span>Nhật ký các bước thực thi ({steps.length} bước)</span>
                {batchProgress && (
                  <span style={{ color: batchProgress.error > 0 ? '#dc2626' : '#2563eb' }}>
                    {batchProgress.done}/{batchProgress.total} ({batchProgress.pct}%)
                  </span>
                )}
              </div>
              {batchProgress && (
                <div style={{ width: '100%', height: '6px', borderRadius: '999px', background: '#e2e8f0', overflow: 'hidden' }}>
                  <div
                    style={{
                      width: `${batchProgress.pct}%`,
                      height: '100%',
                      borderRadius: '999px',
                      background: batchProgress.error > 0 ? '#f59e0b' : status === 'done' ? '#16a34a' : '#3b82f6',
                    }}
                  />
                </div>
              )}
              <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', maxHeight: '220px', overflowY: 'auto' }}>
                {steps.map((st: any, idx: number) => {
                  const outStr = String(st?.output || '');
                  const isStepError = outStr.startsWith('❌') || String(st?.tool || '').endsWith('· error');
                  const isStepRunning = outStr.includes('Đang chạy') || outStr.includes('Chờ xử lý') || outStr.includes('Thử lại') || outStr.startsWith('⏳');
                  return (
                    <div
                      key={idx}
                      style={{
                        padding: '8px 10px',
                        borderRadius: '7px',
                        border: '1px solid var(--border-color, #e2e8f0)',
                        background: 'var(--panel-bg, #ffffff)',
                        fontSize: '0.76rem',
                        display: 'flex',
                        flexDirection: 'column',
                        gap: '4px',
                      }}
                    >
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '8px' }}>
                        <span style={{ fontWeight: 700, color: '#4f46e5', fontFamily: 'monospace' }}>
                          #{idx + 1} · {st?.tool || 'step'}
                        </span>
                        <span style={{ fontSize: '0.7rem', fontWeight: 600, color: isStepError ? '#dc2626' : isStepRunning ? '#2563eb' : '#16a34a' }}>
                          {isStepError ? '❌ Lỗi' : isStepRunning ? (outStr.includes('Chờ') ? '⏳ Chờ' : '⏳ Đang chạy...') : '✓ Xong'}
                        </span>
                      </div>
                      {st?.input && (
                        <div
                          style={{
                            fontFamily: 'monospace',
                            fontSize: '0.71rem',
                            color: 'var(--text-secondary, #64748b)',
                            whiteSpace: 'pre-wrap',
                            wordBreak: 'break-word',
                          }}
                        >
                          In: {String(st.input)}
                        </div>
                      )}
                      {st?.output && !isStepRunning && (
                        <div
                          style={{
                            fontSize: '0.73rem',
                            color: 'var(--text-primary, #1e293b)',
                            whiteSpace: 'pre-wrap',
                            wordBreak: 'break-word',
                            maxHeight: '110px',
                            overflowY: 'auto',
                          }}
                        >
                          Out: {String(st.output)}
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>
            );
          })()}

          {/* Deliverable files */}
          {docItems.length > 0 && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
              <div
                style={{
                  fontSize: '0.7rem',
                  fontWeight: 700,
                  textTransform: 'uppercase',
                  letterSpacing: '0.04em',
                  color: 'var(--text-secondary, #64748b)',
                }}
              >
                Tệp đầu ra ({docItems.length})
              </div>
              {docItems.map((d, idx) => (
                <div
                  key={idx}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    gap: '8px',
                    padding: '7px 10px',
                    borderRadius: '8px',
                    border: '1px solid var(--border-color, #e2e8f0)',
                    background: 'var(--bg-color, #f8fafc)',
                  }}
                >
                  <div style={{ display: 'inline-flex', alignItems: 'center', gap: '7px', minWidth: 0, flex: 1 }}>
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
                        fontSize: '0.78rem',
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
                      <span style={{ fontSize: '0.7rem', color: 'var(--text-secondary, #64748b)', flexShrink: 0 }}>
                        {formatBytes(d.size)}
                      </span>
                    )}
                  </div>
                  <div style={{ display: 'inline-flex', alignItems: 'center', gap: '4px', flexShrink: 0 }}>
                    <button
                      type="button"
                      onClick={() => {
                        onClose();
                        onPreviewFile({ url: d.url, name: d.name, ext: d.ext });
                      }}
                      title={`Xem ${d.name}`}
                      aria-label={`Xem ${d.name}`}
                      style={{
                        width: '28px',
                        height: '28px',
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
                      <Eye size={14} />
                    </button>
                    <a
                      href={d.url}
                      download={d.name}
                      title={`Tải ${d.name}`}
                      aria-label={`Tải ${d.name}`}
                      style={{
                        width: '28px',
                        height: '28px',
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
                      <Download size={14} />
                    </a>
                  </div>
                </div>
              ))}
            </div>
          )}

          {/* Executed Output Markdown */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
            <div
              style={{
                fontSize: '0.7rem',
                fontWeight: 700,
                textTransform: 'uppercase',
                letterSpacing: '0.04em',
                color: 'var(--text-secondary, #64748b)',
              }}
            >
              Nội dung đã thực hiện
            </div>
            <div
              className="markdown-table-wrapper"
              style={{
                padding: '12px 14px',
                borderRadius: '9px',
                border: '1px solid var(--border-color, #e2e8f0)',
                background: 'var(--bg-color, #f8fafc)',
                fontSize: '0.84rem',
                color: 'var(--text-primary, #1e293b)',
                lineHeight: 1.6,
              }}
            >
              {result ? (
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
                          background: 'var(--panel-bg, #ffffff)',
                          border: '1px solid var(--border-color, #e2e8f0)',
                          overflowX: 'auto',
                          fontSize: '0.76rem',
                        }}
                        {...props}
                      />
                    ),
                  }}
                >
                  {String(result)}
                </ReactMarkdown>
              ) : (
                <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary, #64748b)', fontStyle: 'italic' }}>
                  {status === 'running'
                    ? 'Node đang trong quá trình xử lý...'
                    : status === 'skipped'
                    ? 'Node này đã được bỏ qua trong lần chạy.'
                    : status === 'aborted'
                    ? 'Node này đã bị dừng trước khi hoàn thành.'
                    : 'Chưa có nội dung đầu ra cho node này.'}
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Footer */}
        <div
          style={{
            padding: '12px 18px',
            borderTop: '1px solid var(--border-color, #e2e8f0)',
            background: 'var(--bg-color, #f8fafc)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: '10px',
            flexShrink: 0,
            flexWrap: 'wrap',
          }}
        >
          <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary, #64748b)' }}>
            {rerunEligibility && !rerunEligibility.allowed && rerunEligibility.reason ? rerunEligibility.reason : ''}
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            {task.type === 'output' && status === 'done' && onOpenDubbingPreview && (
              <button
                type="button"
                onClick={() => {
                  onClose();
                  onOpenDubbingPreview();
                }}
                style={{
                  height: '34px',
                  padding: '0 14px',
                  borderRadius: '8px',
                  border: 'none',
                  background: '#16a34a',
                  color: '#ffffff',
                  fontSize: '0.8rem',
                  fontWeight: 600,
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: '6px',
                  cursor: 'pointer',
                }}
              >
                <span>📺</span>
                <span>Xem Preview Lồng Tiếng</span>
              </button>
            )}
            {onRetryFromNode && (
              <button
                type="button"
                disabled={!rerunEligibility?.allowed}
                onClick={() => {
                  if (!rerunEligibility?.allowed) return;
                  onClose();
                  onRetryFromNode(task.id);
                }}
                title={
                  rerunEligibility?.reason ||
                  'Chạy lại từ đầu node này (không tiếp tục phần việc đã làm trước đó của node)'
                }
                style={{
                  height: '34px',
                  padding: '0 14px',
                  borderRadius: '8px',
                  border: '1px solid var(--border-color, #cbd5e1)',
                  background: rerunEligibility?.allowed ? '#4f46e5' : 'var(--bg-color, #f1f5f9)',
                  color: rerunEligibility?.allowed ? '#ffffff' : '#94a3b8',
                  fontSize: '0.8rem',
                  fontWeight: 600,
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: '6px',
                  cursor: rerunEligibility?.allowed ? 'pointer' : 'not-allowed',
                }}
              >
                <RotateCcw size={14} />
                <span>Chạy lại từ node này</span>
              </button>
            )}
            <button
              type="button"
              autoFocus
              onClick={onClose}
              style={{
                height: '34px',
                padding: '0 16px',
                borderRadius: '8px',
                border: '1px solid var(--border-color, #cbd5e1)',
                background: 'var(--panel-bg, #ffffff)',
                color: 'var(--text-primary, #1e293b)',
                fontSize: '0.8rem',
                fontWeight: 600,
                cursor: 'pointer',
              }}
            >
              Đóng
            </button>
          </div>
        </div>
      </dialog>
    </>
  );
}
