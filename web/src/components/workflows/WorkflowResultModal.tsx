"use client";

import React from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Eye, Download, ExternalLink } from 'lucide-react';
import type { WorkflowTask, WorkflowTaskStatus } from '../../lib/workflow-utils';
import type { WorkflowRunItem } from './workflowTypes';
import { formatRunLabel } from './workflowTypes';
import type { PreviewableWorkflowFile } from './WorkflowFileViewerModal';

export interface WorkflowResultModalProps {
  isOpen: boolean;
  workflowId: string;
  tasks: WorkflowTask[];
  runState: Record<string, WorkflowTaskStatus>;
  nodeResults: Record<string, string>;
  nodeSteps: Record<string, any[]>;
  nodeMeta: Record<string, { duration_ms?: number; node_type?: string }>;
  isRunning: boolean;
  isLiveRunSelected: boolean;
  workflowRuns: WorkflowRunItem[];
  selectedRunId: string | null;
  selectedResultNodeId: string | null;
  apiBase: string;
  onSelectRun: (runId: string) => void;
  onSelectNode: (nodeId: string) => void;
  onPreviewFile: (file: PreviewableWorkflowFile) => void;
  onOpenDubbingPreview?: () => void;
  onClose: () => void;
}

const STATUS_COLORS: Record<string, string> = {
  done: '#22c55e',
  error: '#ef4444',
  aborted: '#f59e0b',
  running: '#3b82f6',
  skipped: '#9ca3af',
  idle: '#cbd5e1',
};

const VIDEO_RE = /\.(mp4|webm|mov)(\?.*)?$/i;
const AUDIO_RE = /\.(mp3|wav|ogg|m4a)(\?.*)?$/i;
const DOC_EXT_RE =
  /\.(md|txt|json|csv|tsv|html|htm|xml|yaml|yml|log|pdf|docx|xlsx|pptx|png|jpg|jpeg|webp|gif|svg|bmp|py|js|ts|sql)(\?.*)?$/i;
const IMG_EXT_RE = /^(png|jpg|jpeg|webp|gif|svg|bmp)$/i;

function resolveArtifactUrl(
  clean: string,
  workflowId: string,
  workflowRuns: WorkflowRunItem[],
  selectedRunId: string | null,
  apiBase: string
): string {
  if (/^https?:\/\//i.test(clean)) return clean;
  const tempIdx = clean.indexOf('temp/');
  if (tempIdx !== -1) {
    return `${apiBase}/${clean.slice(tempIdx)}`;
  }
  const cleanWf = String(workflowId || '')
    .replace(/^workflows_/, '')
    .replace(/^workflow_/, '')
    .replace(/^workflow-/, '');
  const currentRunObj = workflowRuns.find((r) => r.run_id === selectedRunId);
  const runFolder = (currentRunObj as any)?.folder;
  const folderPart = runFolder ? `runs/${runFolder}` : 'latest';
  const fileName = clean.replace(/^\.\//, '');
  return `${apiBase}/temp/workflows/workflow_${cleanWf}/${folderPart}/${fileName}`;
}

function extractNodeArtifacts(
  stepsList: any[],
  resultVal: string | undefined,
  workflowId: string,
  workflowRuns: WorkflowRunItem[],
  selectedRunId: string | null,
  apiBase: string
) {
  const stepsText = (stepsList || []).map((s: any) => `${s?.input || ''} ${s?.output || ''}`).join('\n');
  const combinedArtifactText = `${stepsText}\n${resultVal ? String(resultVal) : ''}`.trim();
  const mediaItems: Array<{ url: string; kind: 'video' | 'audio'; name: string }> = [];
  const docItems: Array<{ url: string; name: string; ext: string; isImage: boolean }> = [];

  if (!combinedArtifactText) return { mediaItems, docItems };

  const seenUrls = new Set<string>();
  const docByName = new Map<string, number>();

  const addArtifact = (rawUrl: string) => {
    const clean = rawUrl.trim().replace(/[),.;'"]+$/, '');
    if (!clean) return;
    const isVideo = VIDEO_RE.test(clean);
    const isAudio = AUDIO_RE.test(clean);
    const isDoc = DOC_EXT_RE.test(clean);
    if (!isVideo && !isAudio && !isDoc) return;

    const resolvedUrl = resolveArtifactUrl(clean, workflowId, workflowRuns, selectedRunId, apiBase);
    if (seenUrls.has(resolvedUrl)) return;
    seenUrls.add(resolvedUrl);

    const name = resolvedUrl.split('?')[0].split('/').pop() || resolvedUrl;
    if (isVideo || isAudio) {
      mediaItems.push({ url: resolvedUrl, kind: isVideo ? 'video' : 'audio', name });
      return;
    }

    if (!/^https?:\/\//i.test(clean) && !clean.includes('temp/')) return;
    const ext = (name.split('.').pop() || '').toLowerCase();
    const isImage = IMG_EXT_RE.test(ext);
    const existingIdx = docByName.get(name);
    if (existingIdx !== undefined) {
      if (resolvedUrl.includes('/runs/') && !docItems[existingIdx].url.includes('/runs/')) {
        docItems[existingIdx] = { url: resolvedUrl, name, ext, isImage };
      }
      return;
    }
    docByName.set(name, docItems.length);
    docItems.push({ url: resolvedUrl, name, ext, isImage });
  };

  const httpMatches =
    combinedArtifactText.match(
      /https?:\/\/[^\s"'<>)\]]+\.(?:mp4|webm|mov|mp3|wav|ogg|m4a|md|txt|json|csv|tsv|html|htm|pdf|docx|xlsx|pptx|png|jpg|jpeg|webp|gif|svg)(?:\?[^\s"'<>)\]]*)?/gi
    ) || [];
  httpMatches.forEach(addArtifact);

  const pathMatches =
    combinedArtifactText.match(
      /(?:\/[^\s"'<>`)\]]*\/temp\/[^\s"'<>`)\]]+|temp\/[^\s"'<>`)\]]+|[\w./-]+\.(?:mp4|webm|mov|mp3|wav|ogg|m4a))/gi
    ) || [];
  pathMatches.forEach(addArtifact);

  return { mediaItems, docItems };
}

export default function WorkflowResultModal({
  isOpen,
  workflowId,
  tasks,
  runState,
  nodeResults,
  nodeSteps,
  nodeMeta,
  isRunning,
  isLiveRunSelected,
  workflowRuns,
  selectedRunId,
  selectedResultNodeId,
  apiBase,
  onSelectRun,
  onSelectNode,
  onPreviewFile,
  onOpenDubbingPreview,
  onClose,
}: WorkflowResultModalProps) {
  if (!isOpen) return null;

  const visibleTasks = isRunning ? tasks : tasks.filter((t) => runState[t.id] && runState[t.id] !== 'idle');
  const fallbackTasks = visibleTasks.length > 0 ? visibleTasks : tasks;
  const runningFirst = fallbackTasks.find((t) => runState[t.id] === 'running');
  const currentSelectedNodeId =
    selectedResultNodeId || (runningFirst ? runningFirst.id : fallbackTasks.length > 0 ? fallbackTasks[0].id : null);

  const selectedTask = currentSelectedNodeId ? tasks.find((t) => t.id === currentSelectedNodeId) : undefined;
  const resultVal = currentSelectedNodeId ? nodeResults[currentSelectedNodeId] : undefined;
  const selectedStatus = currentSelectedNodeId ? runState[currentSelectedNodeId] || 'idle' : 'idle';
  const stepsList = currentSelectedNodeId ? nodeSteps[currentSelectedNodeId] || [] : [];

  const { mediaItems, docItems } = selectedTask
    ? extractNodeArtifacts(stepsList, resultVal, workflowId, workflowRuns, selectedRunId, apiBase)
    : { mediaItems: [], docItems: [] };

  const declaredArt = selectedTask
    ? (selectedTask as any).output_artifact || (selectedTask as any).output_artifact_path || ''
    : '';
  const declaredArtName = declaredArt ? String(declaredArt).split('/').pop() || '' : '';
  const primaryOutputDoc =
    (declaredArtName ? docItems.find((d) => d.name === declaredArtName) : undefined) ||
    docItems.find((d) => !d.name.startsWith('read_file_')) ||
    null;

  const currentRun = workflowRuns.find((r) => r.run_id === selectedRunId);

  return (
    <div
      style={{
        position: 'fixed',
        inset: 0,
        background: 'rgba(0,0,0,0.7)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        zIndex: 200,
        backdropFilter: 'blur(4px)',
      }}
    >
      <div
        style={{
          background: 'var(--panel-bg)',
          padding: '0',
          borderRadius: '16px',
          width: '1000px',
          maxWidth: '95vw',
          height: '80vh',
          maxHeight: '90vh',
          display: 'flex',
          flexDirection: 'column',
          border: '1px solid var(--border-color)',
          boxShadow: '0 25px 50px -12px rgba(0,0,0,0.5)',
          overflow: 'hidden',
        }}
      >
        {/* Modal Header */}
        <div
          style={{
            padding: '14px 24px',
            borderBottom: '1px solid var(--border-color)',
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            background: 'rgba(99,102,241,0.05)',
            gap: '16px',
            flexWrap: 'wrap',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '14px', flex: 1, minWidth: '300px' }}>
            <h2 style={{ margin: 0, fontSize: '1.2rem', display: 'flex', alignItems: 'center', gap: '8px', whiteSpace: 'nowrap' }}>
              🎉{' '}
              <span
                style={{
                  background: 'linear-gradient(90deg, #6366f1, #a855f7)',
                  WebkitBackgroundClip: 'text',
                  color: 'transparent',
                  fontWeight: 700,
                }}
              >
                Kết Quả Thực Thi Workflow
              </span>
            </h2>

            {workflowRuns.length > 0 && (
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', fontWeight: 600, whiteSpace: 'nowrap' }}>
                  Lịch sử chạy:
                </span>
                <select
                  value={selectedRunId || ''}
                  onChange={(e) => onSelectRun(e.target.value)}
                  style={{
                    padding: '6px 12px',
                    borderRadius: '8px',
                    border: '1px solid var(--border-color)',
                    background: 'var(--bg-color)',
                    color: 'var(--text-primary)',
                    fontSize: '0.82rem',
                    fontWeight: 600,
                    cursor: 'pointer',
                    outline: 'none',
                    maxWidth: '420px',
                    boxShadow: '0 1px 2px rgba(0,0,0,0.05)',
                  }}
                >
                  {workflowRuns.map((r, idx) => (
                    <option key={r.run_id} value={r.run_id}>
                      {formatRunLabel(r, idx, workflowRuns.length)}
                    </option>
                  ))}
                </select>
              </div>
            )}
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            {isLiveRunSelected && (
              <span
                style={{
                  fontSize: '0.75rem',
                  fontWeight: 700,
                  color: '#15803d',
                  background: '#dcfce7',
                  padding: '4px 10px',
                  borderRadius: '999px',
                  border: '1px solid #86efac',
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: '6px',
                }}
              >
                <span style={{ width: '7px', height: '7px', borderRadius: '50%', background: '#16a34a', animation: 'pulse 1s infinite' }} />
                Đang chạy trực tiếp
              </span>
            )}
            {selectedRunId && (
              <span
                style={{
                  fontSize: '0.75rem',
                  color: 'var(--text-secondary)',
                  background: 'var(--bg-color)',
                  padding: '4px 8px',
                  borderRadius: '6px',
                  border: '1px solid var(--border-color)',
                  fontFamily: 'monospace',
                }}
              >
                ID: {selectedRunId.length > 18 ? `${selectedRunId.slice(0, 8)}...` : selectedRunId}
              </span>
            )}
            <button
              onClick={onClose}
              style={{
                background: 'none',
                border: 'none',
                fontSize: '1.25rem',
                cursor: 'pointer',
                color: 'var(--text-secondary)',
                padding: '2px 6px',
                lineHeight: 1,
              }}
            >
              ✕
            </button>
          </div>
        </div>

        {/* Modal Body */}
        <div style={{ flex: 1, display: 'flex', overflow: 'hidden', background: 'var(--bg-color)' }}>
          {/* Left Column: Node List */}
          <div
            style={{
              width: '320px',
              borderRight: '1px solid var(--border-color)',
              overflowY: 'auto',
              padding: '16px',
              display: 'flex',
              flexDirection: 'column',
              gap: '8px',
              background: 'var(--panel-bg)',
            }}
          >
            <span
              style={{
                fontSize: '0.75rem',
                fontWeight: 700,
                color: 'var(--text-secondary)',
                textTransform: 'uppercase',
                letterSpacing: '0.05em',
                marginBottom: '4px',
              }}
            >
              Danh sách tiến trình
            </span>
            {fallbackTasks.length === 0 ? (
              <div style={{ color: 'var(--text-secondary)', fontSize: '0.85rem', padding: '12px' }}>
                Chưa có tiến trình nào chạy.
              </div>
            ) : (
              fallbackTasks.map((task) => {
                const status = runState[task.id] || 'idle';
                const color = STATUS_COLORS[status] || '#d0d7de';
                const isSelected = task.id === currentSelectedNodeId;
                const stepsCount = (nodeSteps[task.id] || []).length;
                const durMs = nodeMeta[task.id]?.duration_ms;

                return (
                  <div
                    key={task.id}
                    onClick={() => onSelectNode(task.id)}
                    style={{
                      padding: '10px 12px',
                      borderRadius: '8px',
                      border: isSelected ? '1px solid var(--accent-color, #6366f1)' : '1px solid var(--border-color)',
                      background: isSelected ? 'rgba(99,102,241,0.08)' : 'var(--bg-color)',
                      cursor: 'pointer',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '10px',
                      opacity: status === 'idle' ? 0.65 : 1,
                      transition: 'all 0.15s ease',
                    }}
                  >
                    <span
                      style={{
                        width: '8px',
                        height: '8px',
                        borderRadius: '50%',
                        background: color,
                        flexShrink: 0,
                        animation: status === 'running' ? 'pulse 1s infinite' : undefined,
                      }}
                    />
                    <div style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: '2px', overflow: 'hidden' }}>
                      <span
                        style={{
                          fontWeight: 600,
                          fontSize: '0.82rem',
                          whiteSpace: 'nowrap',
                          overflow: 'hidden',
                          textOverflow: 'ellipsis',
                          color: isSelected ? 'var(--accent-color, #6366f1)' : 'var(--text-primary)',
                        }}
                      >
                        {task.label}
                      </span>
                      <span style={{ fontSize: '0.68rem', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>
                        {task.type} · {status === 'idle' ? 'chờ chạy' : status}
                        {stepsCount > 0 ? ` · ${stepsCount} bước` : ''}
                        {durMs != null ? ` · ${(durMs / 1000).toFixed(1)}s` : ''}
                      </span>
                    </div>
                  </div>
                );
              })
            )}
          </div>

          {/* Right Column: Detail Content Viewer */}
          <div style={{ flex: 1, overflowY: 'auto', padding: '24px', display: 'flex', flexDirection: 'column', background: 'var(--bg-color)' }}>
            {!selectedTask ? (
              <div style={{ flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
                Chọn một tiến trình ở danh sách bên trái để xem chi tiết kết quả.
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                <div style={{ borderBottom: '1px solid var(--border-color)', paddingBottom: '12px', display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '12px' }}>
                  <div>
                    <h3 style={{ margin: 0, fontSize: '1.15rem', color: 'var(--text-primary)' }}>{selectedTask.label}</h3>
                    <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
                      Loại Node: <strong style={{ textTransform: 'uppercase' }}>{selectedTask.type}</strong> · Trạng Thái:{' '}
                      <strong style={{ textTransform: 'uppercase' }}>{selectedStatus}</strong>
                    </span>
                  </div>
                  {(resultVal || primaryOutputDoc || declaredArt) && (
                    <button
                      type="button"
                      onClick={() => {
                        if (primaryOutputDoc) {
                          onPreviewFile({
                            url: primaryOutputDoc.url,
                            name: primaryOutputDoc.name,
                            ext: primaryOutputDoc.ext,
                          });
                          return;
                        }
                        if (declaredArt) {
                          const fileName = declaredArtName || `${selectedTask.id}.md`;
                          const ext = (fileName.split('.').pop() || 'md').toLowerCase();
                          onPreviewFile({
                            url: resolveArtifactUrl(String(declaredArt), workflowId, workflowRuns, selectedRunId, apiBase),
                            name: fileName,
                            ext,
                          });
                          return;
                        }
                        onPreviewFile({
                          url: '',
                          name: `${selectedTask.label || selectedTask.id}.md`,
                          ext: 'md',
                          inlineContent: String(resultVal || ''),
                        });
                      }}
                      title="Xem rộng kết quả"
                      aria-label="Xem rộng kết quả"
                      style={{
                        height: '32px',
                        padding: '0 12px',
                        borderRadius: '8px',
                        border: 'none',
                        background: '#0ea5e9',
                        color: '#ffffff',
                        display: 'inline-flex',
                        alignItems: 'center',
                        gap: '6px',
                        fontSize: '0.8rem',
                        fontWeight: 600,
                        cursor: 'pointer',
                        flexShrink: 0,
                      }}
                    >
                      <Eye size={14} />
                      <span>View</span>
                    </button>
                  )}
                </div>

                {(mediaItems.length > 0 || docItems.length > 0) && (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                    {mediaItems.map((m, idx) => (
                      <div key={`media-${idx}`} style={{ background: 'var(--panel-bg)', border: '1px solid var(--border-color)', borderRadius: '10px', padding: '12px 14px', display: 'flex', flexDirection: 'column', gap: '10px' }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '10px', flexWrap: 'wrap' }}>
                          <span style={{ fontWeight: 700, fontSize: '0.85rem', color: 'var(--text-primary)', fontFamily: 'monospace' }}>
                            {m.kind === 'video' ? '🎬' : '🔊'} {m.name}
                          </span>
                          <div style={{ display: 'flex', gap: '6px' }}>
                            <a
                              href={m.url}
                              download={m.name}
                              title="Tải về"
                              aria-label="Tải về"
                              style={{ width: '32px', height: '32px', borderRadius: '8px', background: '#4f46e5', color: '#ffffff', display: 'flex', alignItems: 'center', justifyContent: 'center', textDecoration: 'none' }}
                            >
                              <Download size={15} />
                            </a>
                            <a
                              href={m.url}
                              target="_blank"
                              rel="noreferrer"
                              title="Mở tab mới"
                              aria-label="Mở tab mới"
                              style={{ width: '32px', height: '32px', borderRadius: '8px', border: '1px solid var(--border-color)', background: 'var(--bg-color)', color: 'var(--text-primary)', display: 'flex', alignItems: 'center', justifyContent: 'center', textDecoration: 'none' }}
                            >
                              <ExternalLink size={15} />
                            </a>
                          </div>
                        </div>
                        {m.kind === 'video' ? (
                          <video controls preload="metadata" src={m.url} style={{ width: '100%', maxHeight: '360px', borderRadius: '8px', background: '#000' }} />
                        ) : (
                          <audio controls preload="metadata" src={m.url} style={{ width: '100%' }} />
                        )}
                      </div>
                    ))}

                    {docItems.map((d, idx) => (
                      <div key={`doc-${idx}`} style={{ background: 'var(--panel-bg)', border: '1px solid var(--border-color)', borderRadius: '10px', padding: '12px 14px', display: 'flex', flexDirection: 'column', gap: '10px' }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '10px', flexWrap: 'wrap' }}>
                          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', minWidth: 0 }}>
                            <span style={{ fontWeight: 700, fontSize: '0.85rem', color: 'var(--text-primary)', fontFamily: 'monospace', wordBreak: 'break-all' }}>
                              {d.isImage ? '🖼️' : d.ext === 'pdf' ? '📕' : d.ext === 'csv' || d.ext === 'xlsx' ? '📊' : '📄'} {d.name}
                            </span>
                            <span style={{ fontSize: '0.68rem', fontWeight: 700, textTransform: 'uppercase', padding: '1px 6px', borderRadius: '999px', background: 'rgba(99, 102, 241, 0.12)', color: '#6366f1' }}>
                              {d.ext}
                            </span>
                          </div>
                          <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
                            <button
                              type="button"
                              onClick={() => onPreviewFile({ url: d.url, name: d.name, ext: d.ext })}
                              title="Xem file"
                              aria-label="Xem file"
                              style={{ height: '30px', padding: '0 10px', borderRadius: '8px', border: 'none', background: '#0ea5e9', color: '#ffffff', display: 'inline-flex', alignItems: 'center', gap: '5px', fontSize: '0.78rem', fontWeight: 600, cursor: 'pointer' }}
                            >
                              <Eye size={14} />
                              <span>View</span>
                            </button>
                          </div>
                        </div>
                        {d.isImage && (
                          <img
                            src={d.url}
                            alt={d.name}
                            onClick={() => onPreviewFile({ url: d.url, name: d.name, ext: d.ext })}
                            style={{ maxWidth: '100%', maxHeight: '220px', objectFit: 'contain', borderRadius: '8px', cursor: 'pointer', alignSelf: 'flex-start', border: '1px solid var(--border-color)' }}
                          />
                        )}
                      </div>
                    ))}
                  </div>
                )}

                {stepsList.length > 0 && (
                  <div style={{ background: 'var(--panel-bg)', border: '1px solid var(--border-color)', borderRadius: '10px', padding: '12px 14px', display: 'flex', flexDirection: 'column', gap: '8px' }}>
                    <div style={{ fontSize: '0.76rem', fontWeight: 700, color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.04em' }}>
                      Nhật ký thực thi từng bước ({stepsList.length} bước)
                    </div>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', maxHeight: '240px', overflowY: 'auto' }}>
                      {stepsList.map((st: any, sIdx: number) => (
                        <div key={sIdx} style={{ fontSize: '0.78rem', padding: '8px 10px', borderRadius: '6px', background: 'var(--bg-color)', border: '1px solid var(--border-color)', display: 'flex', flexDirection: 'column', gap: '3px' }}>
                          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '8px' }}>
                            <span style={{ fontWeight: 700, color: '#4f46e5', fontFamily: 'monospace' }}>
                              #{sIdx + 1} · {st?.tool || 'step'}
                            </span>
                            <span style={{ fontSize: '0.72rem', color: String(st?.output || '').includes('Đang chạy') ? '#2563eb' : '#16a34a', fontWeight: 600 }}>
                              {String(st?.output || '').includes('Đang chạy') ? '⏳ Đang chạy...' : '✓ Xong'}
                            </span>
                          </div>
                          {st?.input && (
                            <div style={{ color: 'var(--text-secondary)', fontFamily: 'monospace', fontSize: '0.72rem', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                              In: {String(st.input)}
                            </div>
                          )}
                          {st?.output && !String(st.output).includes('Đang chạy') && (
                            <div style={{ color: 'var(--text-primary)', fontSize: '0.74rem', whiteSpace: 'pre-wrap', wordBreak: 'break-word', maxHeight: '80px', overflow: 'hidden' }}>
                              Out: {String(st.output)}
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                <div className="markdown-table-wrapper" style={{ fontSize: '0.88rem', color: 'var(--text-primary)', lineHeight: '1.5' }}>
                  {resultVal ? (
                    <ReactMarkdown
                      remarkPlugins={[remarkGfm]}
                      components={{
                        p: ({ node, ...props }) => <p style={{ margin: '8px 0', lineHeight: '1.6' }} {...props} />,
                        ul: ({ node, ...props }) => <ul style={{ margin: '8px 0', paddingLeft: '24px' }} {...props} />,
                        ol: ({ node, ...props }) => <ol style={{ margin: '8px 0', paddingLeft: '24px' }} {...props} />,
                        li: ({ node, ...props }) => <li style={{ margin: '4px 0' }} {...props} />,
                        pre: ({ node, ...props }) => <pre style={{ margin: '12px 0', background: 'rgba(0,0,0,0.05)', border: '1px solid var(--border-color)', padding: '12px', borderRadius: '8px', overflowX: 'auto' }} {...props} />,
                        code: ({ node, ...props }) => <code style={{ fontFamily: 'monospace', background: 'rgba(0,0,0,0.03)', padding: '3px 6px', borderRadius: '4px' }} {...props} />,
                      }}
                    >
                      {String(resultVal)}
                    </ReactMarkdown>
                  ) : (
                    <div style={{ color: 'var(--text-secondary)', fontStyle: 'italic' }}>
                      {selectedStatus === 'running'
                        ? 'Node đang thực thi... Theo dõi các bước xử lý ở khung nhật ký phía trên.'
                        : selectedStatus === 'idle'
                          ? 'Node đang chờ các bước trước hoàn thành.'
                          : 'Không có dữ liệu đầu ra cho bước này.'}
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Modal Footer */}
        <div style={{ padding: '14px 24px', borderTop: '1px solid var(--border-color)', display: 'flex', justifyContent: 'space-between', alignItems: 'center', background: 'rgba(0,0,0,0.02)' }}>
          <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)' }}>
            {currentRun?.started_at && (
              <span>
                Thời điểm chạy: <strong>{new Date(currentRun.started_at).toLocaleString('vi-VN')}</strong>
              </span>
            )}
          </div>
          <div style={{ display: 'flex', gap: '10px' }}>
            {onOpenDubbingPreview && (
              <button
                onClick={onOpenDubbingPreview}
                style={{
                  background: '#3fb950',
                  color: '#fff',
                  padding: '9px 20px',
                  borderRadius: '8px',
                  border: 'none',
                  fontWeight: 600,
                  cursor: 'pointer',
                  fontSize: '0.92rem',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                }}
              >
                📺 Xem Preview Lồng Tiếng
              </button>
            )}
            <button
              onClick={onClose}
              style={{
                background: 'var(--accent-color, #6366f1)',
                color: '#fff',
                padding: '9px 20px',
                borderRadius: '8px',
                border: 'none',
                fontWeight: 600,
                cursor: 'pointer',
                fontSize: '0.92rem',
              }}
            >
              Đóng
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
