'use client';

import React, { useState, useMemo } from 'react';
import {
  Terminal,
  FileText,
  Layers,
  ChevronDown,
  ChevronUp,
  X,
  Copy,
  Check,
  Play,
  RotateCcw,
  Sparkles,
  Download,
  AlertCircle,
  CheckCircle2,
  Clock,
} from 'lucide-react';
import { WorkflowTaskStatus } from '@/lib/workflow-utils';

export type OutputDisplayType = 'json_table' | 'code' | 'markdown' | 'media' | 'text';

export function detectOutputDisplayType(output: string | null | undefined): OutputDisplayType {
  if (!output || typeof output !== 'string') return 'text';
  const trimmed = output.trim();

  // Check Media / file extension
  if (/\.(mp3|wav|ogg|m4a|mp4|mov|webm|png|jpg|jpeg|gif|webp|svg|pdf)$/i.test(trimmed)) {
    return 'media';
  }

  // Check JSON
  if (
    (trimmed.startsWith('{') && trimmed.endsWith('}')) ||
    (trimmed.startsWith('[') && trimmed.endsWith(']'))
  ) {
    try {
      JSON.parse(trimmed);
      return 'json_table';
    } catch {
      // not valid json, fall through
    }
  }

  // Check Code
  if (
    trimmed.startsWith('```') ||
    /(def |class |function |import |const |let |var |return )/.test(trimmed)
  ) {
    return 'code';
  }

  // Check Markdown
  if (/(^#+\s|\*\*|_|\* |- |\d+\. )/m.test(trimmed)) {
    return 'markdown';
  }

  return 'text';
}

export interface WorkflowTraceConsoleProps {
  selectedNodeId: string | null;
  selectedNodeLabel?: string;
  nodeStatus?: WorkflowTaskStatus;
  outputResult?: string;
  inputData?: Record<string, any>;
  logs?: string[];
  isStreaming?: boolean;
  onClose?: () => void;
  onRerunFromNode?: (nodeId: string) => void;
  onEditNode?: (nodeId: string) => void;
}

export default function WorkflowTraceConsole({
  selectedNodeId,
  selectedNodeLabel,
  nodeStatus = 'idle',
  outputResult,
  inputData = {},
  logs = [],
  isStreaming = false,
  onClose,
  onRerunFromNode,
  onEditNode,
}: WorkflowTraceConsoleProps) {
  const [isMinimized, setIsMinimized] = useState(false);
  const [activeTab, setActiveTab] = useState<'output' | 'logs' | 'inputs' | 'artifacts'>('output');
  const [copied, setCopied] = useState(false);

  const displayType = useMemo(() => detectOutputDisplayType(outputResult), [outputResult]);

  const handleCopy = () => {
    if (outputResult) {
      navigator.clipboard.writeText(outputResult);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  if (!selectedNodeId) return null;

  return (
    <div
      style={{
        position: 'absolute',
        bottom: 0,
        left: 0,
        right: 0,
        backgroundColor: '#ffffff',
        borderTop: '1px solid #e2e8f0',
        boxShadow: '0 -4px 16px rgba(0, 0, 0, 0.08)',
        zIndex: 40,
        display: 'flex',
        flexDirection: 'column',
        height: isMinimized ? 40 : 280,
        transition: 'height 0.2s cubic-bezier(0.16, 1, 0.3, 1)',
      }}
    >
      {/* Console Header Bar */}
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          padding: '0 14px',
          height: 40,
          background: '#f8fafc',
          borderBottom: isMinimized ? 'none' : '1px solid #e2e8f0',
          userSelect: 'none',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <button
            onClick={() => setIsMinimized((prev) => !prev)}
            style={{
              background: 'none',
              border: 'none',
              cursor: 'pointer',
              padding: 2,
              color: '#64748b',
              display: 'flex',
              alignItems: 'center',
            }}
            title={isMinimized ? 'Mở rộng Console' : 'Thu nhỏ Console'}
          >
            {isMinimized ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
          </button>

          <span style={{ fontSize: '0.84rem', fontWeight: 600, color: '#1e293b' }}>
            Trace Console
          </span>

          {/* Status Badge */}
          <span
            style={{
              fontSize: '0.72rem',
              fontWeight: 600,
              padding: '2px 8px',
              borderRadius: 12,
              display: 'inline-flex',
              alignItems: 'center',
              gap: 4,
              background:
                nodeStatus === 'running'
                  ? '#e0e7ff'
                  : nodeStatus === 'done'
                  ? '#dcfce7'
                  : nodeStatus === 'error'
                  ? '#fee2e2'
                  : '#f1f5f9',
              color:
                nodeStatus === 'running'
                  ? '#4338ca'
                  : nodeStatus === 'done'
                  ? '#15803d'
                  : nodeStatus === 'error'
                  ? '#b91c1c'
                  : '#64748b',
            }}
          >
            {nodeStatus === 'running' && <Clock size={11} className="animate-spin" />}
            {nodeStatus === 'done' && <CheckCircle2 size={11} />}
            {nodeStatus === 'error' && <AlertCircle size={11} />}
            {nodeStatus.toUpperCase()}
          </span>
        </div>

        {/* Tab Buttons & Action controls */}
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          {!isMinimized && (
            <div style={{ display: 'flex', gap: 4 }}>
              <button
                onClick={() => setActiveTab('output')}
                style={{
                  padding: '4px 10px',
                  borderRadius: 4,
                  fontSize: '0.78rem',
                  fontWeight: activeTab === 'output' ? 600 : 500,
                  background: activeTab === 'output' ? '#e2e8f0' : 'transparent',
                  color: activeTab === 'output' ? '#0f172a' : '#64748b',
                  border: 'none',
                  cursor: 'pointer',
                }}
              >
                Kết quả ({displayType})
              </button>
              <button
                onClick={() => setActiveTab('logs')}
                style={{
                  padding: '4px 10px',
                  borderRadius: 4,
                  fontSize: '0.78rem',
                  fontWeight: activeTab === 'logs' ? 600 : 500,
                  background: activeTab === 'logs' ? '#e2e8f0' : 'transparent',
                  color: activeTab === 'logs' ? '#0f172a' : '#64748b',
                  border: 'none',
                  cursor: 'pointer',
                }}
              >
                Live Logs {isStreaming && '●'}
              </button>
              <button
                onClick={() => setActiveTab('inputs')}
                style={{
                  padding: '4px 10px',
                  borderRadius: 4,
                  fontSize: '0.78rem',
                  fontWeight: activeTab === 'inputs' ? 600 : 500,
                  background: activeTab === 'inputs' ? '#e2e8f0' : 'transparent',
                  color: activeTab === 'inputs' ? '#0f172a' : '#64748b',
                  border: 'none',
                  cursor: 'pointer',
                }}
              >
                Đầu vào
              </button>
            </div>
          )}



          {/* Quick Rerun Button */}
          {onRerunFromNode && (
            <button
              onClick={() => onRerunFromNode(selectedNodeId)}
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: 4,
                padding: '4px 8px',
                borderRadius: 4,
                border: '1px solid #cbd5e1',
                background: '#ffffff',
                color: '#334155',
                fontSize: '0.75rem',
                fontWeight: 600,
                cursor: 'pointer',
              }}
              title="Chạy lại từ bước này bằng kết quả các bước trước"
            >
              <RotateCcw size={12} />
              Chạy lại từ node này
            </button>
          )}

          {/* Close button */}
          {onClose && (
            <button
              onClick={onClose}
              style={{
                background: 'none',
                border: 'none',
                cursor: 'pointer',
                padding: 2,
                color: '#64748b',
              }}
            >
              <X size={16} />
            </button>
          )}
        </div>
      </div>

      {/* Console Tab Content */}
      {!isMinimized && (
        <div style={{ flex: 1, overflowY: 'auto', padding: '12px 16px', background: '#ffffff' }}>
          {activeTab === 'output' && (
            <div style={{ position: 'relative', height: '100%' }}>
              <div style={{ position: 'absolute', top: 0, right: 0, zIndex: 10 }}>
                <button
                  onClick={handleCopy}
                  style={{
                    display: 'inline-flex',
                    alignItems: 'center',
                    gap: 4,
                    padding: '3px 8px',
                    borderRadius: 4,
                    border: '1px solid #cbd5e1',
                    background: '#ffffff',
                    color: '#64748b',
                    fontSize: '0.75rem',
                    cursor: 'pointer',
                  }}
                >
                  {copied ? <Check size={12} color="#16a34a" /> : <Copy size={12} />}
                  {copied ? 'Đã chép' : 'Sao chép'}
                </button>
              </div>

              {!outputResult ? (
                <div style={{ color: '#94a3b8', fontSize: '0.85rem', fontStyle: 'italic', paddingTop: 8 }}>
                  Chưa có kết quả hoặc node đang ở trạng thái chờ thực thi...
                </div>
              ) : displayType === 'media' ? (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 10, padding: 8 }}>
                  <span style={{ fontSize: '0.85rem', fontWeight: 600, color: '#334155' }}>
                    Tệp thành phẩm đa phương tiện:
                  </span>
                  <div
                    style={{
                      padding: 12,
                      background: '#f8fafc',
                      borderRadius: 8,
                      border: '1px solid #e2e8f0',
                      display: 'flex',
                      alignItems: 'center',
                      gap: 12,
                    }}
                  >
                    <Download size={20} color="#4f46e5" />
                    <span style={{ fontFamily: 'monospace', fontSize: '0.85rem', color: '#1e293b' }}>
                      {outputResult}
                    </span>
                  </div>
                </div>
              ) : displayType === 'code' ? (
                <pre
                  style={{
                    margin: 0,
                    padding: '10px 12px',
                    borderRadius: 6,
                    background: '#0f172a',
                    color: '#e2e8f0',
                    fontFamily: 'monospace',
                    fontSize: '0.82rem',
                    overflowX: 'auto',
                    whiteSpace: 'pre-wrap',
                  }}
                >
                  {outputResult}
                </pre>
              ) : (
                <div
                  style={{
                    fontSize: '0.85rem',
                    color: '#334155',
                    lineHeight: 1.6,
                    whiteSpace: 'pre-wrap',
                  }}
                >
                  {outputResult}
                </div>
              )}
            </div>
          )}

          {activeTab === 'logs' && (
            <div
              style={{
                height: '100%',
                background: '#0f172a',
                color: '#38bdf8',
                borderRadius: 6,
                padding: '10px 12px',
                fontFamily: 'monospace',
                fontSize: '0.78rem',
                overflowY: 'auto',
              }}
            >
              {logs.length === 0 ? (
                <div style={{ color: '#64748b' }}>Không có log ghi nhận cho bước này.</div>
              ) : (
                logs.map((log, idx) => (
                  <div key={idx} style={{ marginBottom: 3 }}>
                    <span style={{ color: '#64748b' }}>[{idx + 1}]</span> {log}
                  </div>
                ))
              )}
            </div>
          )}

          {activeTab === 'inputs' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
              {Object.keys(inputData).length === 0 ? (
                <div style={{ color: '#94a3b8', fontSize: '0.85rem', fontStyle: 'italic' }}>
                  Không có dữ liệu đầu vào riêng biệt.
                </div>
              ) : (
                <table style={{ width: '100%', fontSize: '0.82rem', borderCollapse: 'collapse' }}>
                  <thead>
                    <tr style={{ borderBottom: '1px solid #e2e8f0', textAlign: 'left', color: '#64748b' }}>
                      <th style={{ padding: '6px 8px' }}>Biến</th>
                      <th style={{ padding: '6px 8px' }}>Giá trị</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(inputData).map(([k, v]) => (
                      <tr key={k} style={{ borderBottom: '1px solid #f1f5f9' }}>
                        <td style={{ padding: '6px 8px', fontFamily: 'monospace', fontWeight: 600 }}>{k}</td>
                        <td style={{ padding: '6px 8px', color: '#334155' }}>{String(v)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
