"use client";

import React, { useState, useEffect, useRef } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import remarkMath from 'remark-math';
import rehypeKatex from 'rehype-katex';
import 'katex/dist/katex.min.css';
import { Copy, Check, Download, FileText, X } from 'lucide-react';
import { VisualChartRenderer } from './chat/VisualChartRenderer';
import { useAppModal } from './AppModalProvider';
import { getApiUrl } from '../utils/api';

const MarkdownCodeBlock = React.memo(function MarkdownCodeBlock({ language, code }: { language: string; code: string }) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(code);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (err) {
      console.error('Failed to copy code:', err);
    }
  };

  return (
    <div style={{
      margin: '12px 0',
      borderRadius: '8px',
      overflow: 'hidden',
      border: '1px solid var(--border-color, #d0d7de)',
      background: 'var(--panel-bg, #f6f8fa)'
    }}>
      <div style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: '6px 14px',
        background: 'rgba(0, 0, 0, 0.04)',
        borderBottom: '1px solid var(--border-color, #d0d7de)',
        fontSize: '0.78rem',
        color: 'var(--text-secondary, #57606a)',
        fontWeight: 600
      }}>
        <span>{language || 'text'}</span>
        <button
          onClick={handleCopy}
          style={{
            background: 'transparent',
            border: 'none',
            color: copied ? '#2da44e' : 'var(--text-secondary, #57606a)',
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
            gap: '4px',
            fontSize: '0.75rem',
            padding: '2px 8px',
            borderRadius: '4px'
          }}
          title="Sao chép mã"
        >
          {copied ? <Check size={13} /> : <Copy size={13} />}
          {copied ? 'Đã sao chép' : 'Sao chép'}
        </button>
      </div>
      <pre style={{
        margin: 0,
        padding: '14px',
        overflowX: 'auto',
        fontSize: '0.86rem',
        lineHeight: 1.55,
        fontFamily: 'ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace'
      }}>
        <code>{code}</code>
      </pre>
    </div>
  );
});

interface CronJob {
  id: number;
  name: string;
  expression: string;
  status: 'active' | 'disabled' | 'running';
  description?: string;
  script_path?: string;
  deliver_to?: string;
  agent_profile?: string;
  no_agent?: boolean;
  max_runs?: number | null;
  run_count?: number;
  schedule_kind?: 'cron' | 'interval' | 'once';
  schedule_interval_minutes?: number | null;
  schedule_run_at?: string | null;
}

interface CronRun {
  id: string;
  cron_task_id: number;
  status: 'running' | 'success' | 'error';
  log_output: string;
  created_at: string;
  completed_at: string | null;
}

export default function CronManager() {
  const { showAlert, showConfirm } = useAppModal();
  const [jobs, setJobs] = useState<CronJob[]>([]);
  const [runs, setRuns] = useState<CronRun[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedJobId, setSelectedJobId] = useState<number | null>(null);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [isLogPanelExpanded, setIsLogPanelExpanded] = useState(true);
  const [panelWidth, setPanelWidth] = useState(450);
  const [isResizing, setIsResizing] = useState(false);
  
  // Markdown File / Result Modal State
  const [viewingFile, setViewingFile] = useState<{
    isOpen: boolean;
    path: string;
    filename: string;
    content: string;
    loading: boolean;
    error: string | null;
  }>({
    isOpen: false,
    path: '',
    filename: '',
    content: '',
    loading: false,
    error: null,
  });
  const [copiedFileContent, setCopiedFileContent] = useState(false);

  useEffect(() => {
    const handleMouseMove = (e: MouseEvent) => {
      if (!isResizing) return;
      const newWidth = window.innerWidth - e.clientX;
      if (newWidth > 300 && newWidth < 800) {
        setPanelWidth(newWidth);
      }
    };
    const handleMouseUp = () => setIsResizing(false);
    
    if (isResizing) {
      document.addEventListener('mousemove', handleMouseMove);
      document.addEventListener('mouseup', handleMouseUp);
    }
    return () => {
      document.removeEventListener('mousemove', handleMouseMove);
      document.removeEventListener('mouseup', handleMouseUp);
    };
  }, [isResizing]);

  // Modal Form State
  const [editingJobId, setEditingJobId] = useState<number | null>(null);

  // AI-generate from prompt state
  const [isAiModalOpen, setIsAiModalOpen] = useState(false);
  const [aiPrompt, setAiPrompt] = useState('');
  const [aiGenerating, setAiGenerating] = useState(false);

  const fetchJobs = async () => {
    try {
      const res = await fetch(getApiUrl('/cron'));
      const data = await res.json();
      
      const mappedJobs = (data.tasks || []).map((t: any) => ({
        id: t.id,
        name: t.title,
        expression: t.cron_expression,
        status: t.status || 'active',
        description: t.description,
        script_path: t.script_path,
        deliver_to: t.deliver_to || 'Local',
        agent_profile: t.agent_profile || '',
        no_agent: Boolean(t.no_agent),
        max_runs: t.max_runs ?? null,
        run_count: t.run_count || 0,
        schedule_kind: t.schedule_kind || 'cron',
        schedule_interval_minutes: t.schedule_interval_minutes ?? null,
        schedule_run_at: t.schedule_run_at ?? null,
      }));
      setJobs(mappedJobs);
      setLoading(false);
    } catch (err) {
      console.error("Failed to fetch cron tasks", err);
      setLoading(false);
    }
  };


  const fetchRuns = async (jobId?: number) => {
    try {
      let url = '/cron/runs';
      if (jobId) url = `/cron/${jobId}/runs`;
      const res = await fetch(getApiUrl(url));
      const data = await res.json();
      setRuns(data.runs || []);
    } catch (err) {
      console.error("Failed to fetch cron runs", err);
    }
  };

  // Adaptive polling: 2s when any run is 'running', 5s when idle
  const hasRunningRun = runs.some(r => r.status === 'running');
  const pollInterval = hasRunningRun ? 2000 : 5000;

  useEffect(() => {
    fetchJobs();
    fetchRuns(selectedJobId || undefined);

    if (isModalOpen) return;

    const interval = setInterval(() => {
      fetchJobs();
      fetchRuns(selectedJobId || undefined);
    }, pollInterval);
    return () => clearInterval(interval);
  }, [selectedJobId, pollInterval, isModalOpen]);

  const handleToggleStatus = async (jobId: number, currentStatus: string) => {
    const nextStatus = currentStatus === 'active' ? 'disabled' : 'active';
    try {
      const res = await fetch(getApiUrl(`/cron/${jobId}/toggle`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status: nextStatus })
      });
      if (res.ok) fetchJobs();
    } catch (err) {
      showAlert("Lỗi", "Lỗi khi chuyển trạng thái.");
    }
  };

  const [triggeringJobs, setTriggeringJobs] = useState<Record<number, boolean>>({});

  const handleTriggerJob = async (jobId: number) => {
    if (triggeringJobs[jobId]) return;

    try {
      setTriggeringJobs(prev => ({ ...prev, [jobId]: true }));
      const res = await fetch(getApiUrl(`/cron/${jobId}/trigger`), { method: 'POST' });
      if (res.ok) {
        const data = await res.json();
        setSelectedJobId(jobId);
        setIsLogPanelExpanded(true);
        if (data.status === 'stopped') {
          // Force-stop was performed — fetch immediately to reflect stopped state
          fetchRuns(jobId);
        } else {
          // New run started in background — wait briefly for DB record to be created
          // before fetching, then retry once more after another short delay
          setTimeout(() => {
            fetchRuns(jobId);
            setTimeout(() => fetchRuns(jobId), 1500);
          }, 600);
        }
      } else {
        showAlert("Lỗi", "Không thể chạy Job.");
      }
    } catch (err) {
      showAlert("Lỗi", "Lỗi kết nối khi chạy Job.");
    } finally {
      setTriggeringJobs(prev => ({ ...prev, [jobId]: false }));
    }
  };

  const handleDeleteJob = (jobId: number) => {
    showConfirm("Xác nhận", "Bạn có chắc muốn xoá Job này?", async () => {
      try {
        const res = await fetch(getApiUrl(`/cron/${jobId}`), { method: 'DELETE' });
        if (res.ok) {
          if (selectedJobId === jobId) setSelectedJobId(null);
          fetchJobs();
        }
      } catch (err) {
        showAlert("Lỗi", "Lỗi khi xoá Job.");
      }
    });
  };

  const handleEditJob = (job: CronJob) => {
    setEditingJobId(job.id);
    setIsModalOpen(true);
  };

  const handleGenerateFromPrompt = async () => {
    if (!aiPrompt.trim()) return;
    setAiGenerating(true);
    try {
      const res = await fetch(getApiUrl('/cron/generate'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt: aiPrompt.trim() }),
      });
      if (!res.ok) {
        const err = await res.json();
        showAlert('Lỗi', `Không thể tạo job: ${err.detail || res.statusText}`);
        return;
      }
      const data = await res.json();
      // Refresh jobs list, then open edit modal with generated data
      await fetchJobs();
      setEditingJobId(data.task_id);
      setIsAiModalOpen(false);
      setAiPrompt('');
      setIsModalOpen(true);
    } catch (err) {
      showAlert('Lỗi', 'Lỗi kết nối khi tạo job.');
    } finally {
      setAiGenerating(false);
    }
  };



  const handleSaveJob = async (jobData: {
    title: string;
    description: string;
    cron_expression: string;
    script_path?: string | null;
    deliver_to: string;
    agent_profile: string | null;
    no_agent?: boolean;
    max_runs?: number | null;
    schedule_kind?: string;
    schedule_interval_minutes?: number | null;
    schedule_run_at?: string | null;
  }) => {
    const endpoint = editingJobId ? `/cron/${editingJobId}` : '/cron';
    const method = editingJobId ? 'PUT' : 'POST';

    try {
      const res = await fetch(getApiUrl(endpoint), {
        method: method,
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          cron_expression: jobData.cron_expression,
          title: jobData.title,
          description: jobData.description,
          script_path: jobData.script_path || null,
          skills: null,
          deliver_to: jobData.deliver_to,
          agent_profile: jobData.agent_profile,
          no_agent: jobData.no_agent || false,
          max_runs: jobData.max_runs ?? null,
          schedule_kind: jobData.schedule_kind || 'cron',
          schedule_interval_minutes: jobData.schedule_interval_minutes ?? null,
          schedule_run_at: jobData.schedule_run_at || null
        })
      });
      if (res.ok) {
        setIsModalOpen(false);
        setEditingJobId(null);
        fetchJobs();
      } else {
        const err = await res.json();
        showAlert("Lỗi", `Lỗi khi lưu Job: ${err.detail || err.error || res.statusText}`);
      }
    } catch (err) {
      showAlert("Lỗi", "Lỗi khi kết nối.");
    }
  };

  const handleDeleteRun = async (runId: string) => {
    showConfirm(
      "Xóa nhật ký",
      "Bạn có chắc chắn muốn xóa nhật ký thực thi này không?",
      async () => {
        try {
          const res = await fetch(getApiUrl(`/cron/runs/${runId}`), { method: 'DELETE' });
          if (res.ok) {
            fetchRuns(selectedJobId || undefined);
          } else {
            showAlert("Lỗi", "Không thể xóa nhật ký này.");
          }
        } catch (err) {
          showAlert("Lỗi", "Lỗi kết nối khi xóa.");
        }
      }
    );
  };

  // ESC key listener for markdown preview modal
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setViewingFile(prev => ({ ...prev, isOpen: false }));
      }
    };
    if (viewingFile.isOpen) {
      window.addEventListener('keydown', handleKeyDown);
    }
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [viewingFile.isOpen]);

  const handleOpenFile = async (filePath: string) => {
    let cleanPath = filePath.trim();
    if (cleanPath.startsWith('file://')) {
      cleanPath = cleanPath.replace('file://', '');
    }
    cleanPath = cleanPath.replace(/^[`'"]+|[`'"]+$/g, '');
    const filename = cleanPath.split('/').pop() || cleanPath;

    setViewingFile({
      isOpen: true,
      path: cleanPath,
      filename,
      content: '',
      loading: true,
      error: null,
    });

    try {
      const res = await fetch(getApiUrl(`/cron/result/file?path=${encodeURIComponent(cleanPath)}`));
      if (res.ok) {
        const data = await res.json();
        setViewingFile(prev => ({
          ...prev,
          loading: false,
          content: data.content || '',
        }));
      } else {
        const err = await res.json().catch(() => ({ detail: res.statusText }));
        setViewingFile(prev => ({
          ...prev,
          loading: false,
          error: err.detail || 'Không thể đọc nội dung file.',
        }));
      }
    } catch (err) {
      setViewingFile(prev => ({
        ...prev,
        loading: false,
        error: 'Lỗi kết nối khi tải file.',
      }));
    }
  };

  // Helper to extract file path from block or log text
  const extractFileFromText = (text: string): string | null => {
    // 1. Line starting with File đã lưu: ... or File lưu tại: ... or Primary: ... or Saved to: ...
    const match1 = text.match(/(?:📄\s*)?(?:\*\*|\b)?(?:File\s+đã\s+lưu|File\s+lưu(?:\s+tại)?|Saved\s+to|Primary|Result\s+(?:delivered\s+to\s+local\s+file|saved\s+locally))(?:\*\*|\b)?:\s*[`'"]?([^\s`'"\n]+\.(?:md|txt|json|csv|pdf|docx|xlsx|pptx|html)|(?:[a-zA-Z0-9_\-./\\]*temp\/crons\/[^\s`'"\n]+))[`'"]?/i);
    if (match1 && match1[1]) return match1[1].replace(/^[.,;:]+|[.,;:]+$/g, '');

    // 2. Info delivery line
    const match2 = text.match(/\[INFO\]\s*(?:\d+\s*file\(s\)\s*resolved\s*for\s*delivery.*?Primary|Result\s+delivered\s+to\s+local\s+file|Result\s+saved\s+locally):\s*[`'"]?([^\s`'"\n]+)[`'"]?/i);
    if (match2 && match2[1]) return match2[1].replace(/^[.,;:]+|[.,;:]+$/g, '');

    // 3. Any temp/crons/ path
    const match3 = text.match(/(?:[a-zA-Z0-9_\-./\\]*temp\/crons\/[^\s`'"\n]+\.(?:md|txt|json|csv|pdf|docx|xlsx|pptx|html))/i);
    if (match3 && match3[0]) return match3[0].replace(/^[.,;:]+|[.,;:]+$/g, '');

    return null;
  };

  const handleViewResult = async (run: CronRun) => {
    // 1. Check for file path in log
    const fileMatch = extractFileFromText(run.log_output);
    if (fileMatch) {
      handleOpenFile(fileMatch);
      return;
    }

    // 2. Not a local file, extract agent result text
    const resultMatch = run.log_output.match(/\[AGENT SUCCESS\] Agent completed execution\. Result:([\s\S]*)/);
    if (resultMatch && resultMatch[1]) {
      let text = resultMatch[1];
      text = text.replace(/\[INFO\] Result saved locally:[\s\S]*/, '');
      text = text.replace(/\[WARNING\] Channel[\s\S]*/, '');
      setViewingFile({
        isOpen: true,
        path: 'Agent Execution Result',
        filename: 'Kết quả thực thi Agent',
        content: text.trim(),
        loading: false,
        error: null,
      });
    } else {
      setViewingFile({
        isOpen: true,
        path: 'Execution Log',
        filename: 'Nhật ký thực thi',
        content: run.log_output || 'Không tìm thấy kết quả hoặc file.',
        loading: false,
        error: null,
      });
    }
  };

  const renderLogSteps = (log: string, run: CronRun) => {
    if (!log) return "Đang khởi tạo job...";
    let cleanLog = log;
    
    // Remove the giant result text so it doesn't clutter
    cleanLog = cleanLog.replace(/\[AGENT SUCCESS\] Agent completed execution\. Result:[\s\S]*/, '[AGENT SUCCESS] Agent completed execution.');
    
    // Split by tags like [INFO], [ERROR], etc using positive lookahead to keep multi-line steps intact
    const blocks = cleanLog.split(/(?=\[[A-Z\s]+\])/).filter(b => b.trim() !== '');
    
    const localFileMatch = extractFileFromText(log);
    const hasResult = log.includes('Result delivered to local file') || log.includes('Agent completed execution. Result:');

    return (
      <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
        {blocks.map((block, idx) => {
          const isError = block.includes('[ERROR]') || block.includes('[WARNING]');
          const blockFile = extractFileFromText(block);
          
          return (
            <div key={idx} style={{ 
              padding: '4px 0', 
              color: isError ? '#f85149' : 'var(--text-primary)'
            }} className="cron-log-block">
              {/* Highlighted Saved File Card */}
              {blockFile && (
                <div style={{
                  margin: '6px 0 10px 0',
                  padding: '10px 14px',
                  borderRadius: '8px',
                  border: '1px solid #f85149',
                  background: 'rgba(248, 81, 73, 0.08)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  gap: '12px',
                  boxShadow: '0 2px 6px rgba(0,0,0,0.04)'
                }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', overflow: 'hidden', flex: 1 }}>
                    <span style={{ fontSize: '1.25rem', flexShrink: 0 }}>📄</span>
                    <div style={{ overflow: 'hidden' }}>
                      <div style={{ fontSize: '0.74rem', color: '#f85149', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.04em' }}>
                        File đã lưu
                      </div>
                      <div 
                        onClick={() => handleOpenFile(blockFile)}
                        style={{
                          fontSize: '0.86rem',
                          fontWeight: 600,
                          color: '#0969da',
                          cursor: 'pointer',
                          textDecoration: 'underline',
                          textUnderlineOffset: '3px',
                          overflow: 'hidden',
                          textOverflow: 'ellipsis',
                          whiteSpace: 'nowrap'
                        }}
                        title={`Nhấp để mở tập tin ${blockFile}`}
                      >
                        {blockFile}
                      </div>
                    </div>
                  </div>
                  <button
                    onClick={() => handleOpenFile(blockFile)}
                    style={{
                      padding: '5px 12px',
                      borderRadius: '6px',
                      border: '1px solid #0969da',
                      background: '#0969da',
                      color: '#fff',
                      fontSize: '0.8rem',
                      fontWeight: 600,
                      cursor: 'pointer',
                      display: 'inline-flex',
                      alignItems: 'center',
                      gap: '5px',
                      flexShrink: 0,
                      transition: 'all 0.15s ease'
                    }}
                  >
                    <FileText size={13} />
                    Xem file
                  </button>
                </div>
              )}

              <ReactMarkdown 
                remarkPlugins={[remarkGfm, remarkMath]}
                rehypePlugins={[rehypeKatex]}
                components={{
                  p: ({node, ...props}) => <div style={{ whiteSpace: 'pre-wrap', wordBreak: 'break-word', overflowWrap: 'anywhere', margin: 0, fontSize: '0.85rem' }} {...props} />,
                  table: ({node, ...props}) => <table style={{ borderCollapse: 'collapse', width: '100%', marginTop: '8px', marginBottom: '8px', fontSize: '0.85rem' }} {...props} />,
                  th: ({node, ...props}) => <th style={{ border: '1px solid var(--border-color)', padding: '6px 12px', background: 'rgba(0,0,0,0.05)', textAlign: 'left' }} {...props} />,
                  td: ({node, ...props}) => <td style={{ border: '1px solid var(--border-color)', padding: '6px 12px' }} {...props} />,
                  code({ node, className, children, ...props }: any) {
                    const codeStr = String(children || '').trim();
                    const isFilePath = /(?:temp\/crons\/|\b[\w\-./\\]+\.(?:md|txt|json|csv|pdf|docx|xlsx|pptx|html)\b|^\/Users\/)/i.test(codeStr);
                    
                    if (isFilePath) {
                      return (
                        <span
                          onClick={(e) => {
                            e.preventDefault();
                            e.stopPropagation();
                            handleOpenFile(codeStr);
                          }}
                          style={{
                            display: 'inline-flex',
                            alignItems: 'center',
                            gap: '4px',
                            background: 'rgba(248, 81, 73, 0.12)',
                            color: '#d1242f',
                            border: '1px solid rgba(248, 81, 73, 0.4)',
                            borderRadius: '4px',
                            padding: '1px 6px',
                            fontSize: '0.84em',
                            fontWeight: 600,
                            cursor: 'pointer',
                            textDecoration: 'underline',
                            textUnderlineOffset: '2px',
                            margin: '0 2px'
                          }}
                          title={`Xem trước tệp: ${codeStr}`}
                        >
                          📄 {children}
                        </span>
                      );
                    }

                    return (
                      <code style={{ background: 'rgba(0,0,0,0.06)', padding: '2px 5px', borderRadius: '4px', fontSize: '0.85em', fontFamily: 'monospace' }} {...props}>
                        {children}
                      </code>
                    );
                  },
                  a({ href, children, ...props }: any) {
                    const isFile = href && (
                      href.startsWith('file://') ||
                      href.startsWith('temp/') ||
                      href.startsWith('./temp/') ||
                      href.startsWith('/Users/') ||
                      /\.(md|txt|json|csv|pdf|docx|xlsx|pptx|html)$/i.test(href)
                    );
                    if (isFile) {
                      return (
                        <span
                          onClick={(e) => {
                            e.preventDefault();
                            e.stopPropagation();
                            handleOpenFile(href || '');
                          }}
                          style={{
                            color: '#0969da',
                            textDecoration: 'underline',
                            cursor: 'pointer',
                            fontWeight: 600
                          }}
                          title={`Xem trước tệp ${href}`}
                        >
                          {children}
                        </span>
                      );
                    }
                    return (
                      <a href={href} target="_blank" rel="noopener noreferrer" style={{ color: '#0969da', textDecoration: 'underline' }} {...props}>
                        {children}
                      </a>
                    );
                  }
                }}
              >
                {block.trim()}
              </ReactMarkdown>
            </div>
          );
        })}
        {hasResult && !localFileMatch && (
           <div style={{ marginTop: '4px' }}>
             <a href="#" onClick={(e) => { e.preventDefault(); handleViewResult(run); }} style={{ color: '#0969da', textDecoration: 'underline', fontSize: '0.9rem', fontWeight: 600, display: 'inline-flex', alignItems: 'center', gap: '5px' }}>
               📄 Xem kết quả thực thi
             </a>
           </div>
        )}
      </div>
    );
  };

  const activeCount = jobs.filter(j => j.status === 'active' || j.status === 'running').length;

  return (
    <div style={{ display: 'flex', height: '100%', borderTop: '1px solid var(--border-color)', overflow: 'hidden' }}>
      
      {/* LEFT PANEL */}
      <div style={{ flex: 1, minWidth: 0, padding: '24px', overflowY: 'auto', background: 'var(--panel-bg)' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
          <h2 style={{ fontSize: '1.4rem', fontWeight: 600 }}>Cron Jobs</h2>
          <div style={{ display: 'flex', gap: '6px', alignItems: 'center' }}>
            <button
              title="Tạo bằng AI Prompt"
              onClick={() => setIsAiModalOpen(true)}
              style={{
                display: 'flex', alignItems: 'center', gap: '5px',
                padding: '0 14px', height: '36px',
                background: 'linear-gradient(135deg, #6e40c9 0%, #0969da 100%)',
                border: 'none', color: '#fff', borderRadius: '8px',
                fontWeight: 600, cursor: 'pointer', fontSize: '0.85rem',
                whiteSpace: 'nowrap', letterSpacing: '0.01em',
              }}
            >
              ✨ AI
            </button>
            <button
              onClick={() => { setIsModalOpen(true); }}
              style={{
                display: 'flex', alignItems: 'center', gap: '5px',
                padding: '0 14px', height: '36px',
                background: '#0969da',
                border: 'none', color: '#fff', borderRadius: '8px',
                fontWeight: 600, cursor: 'pointer', fontSize: '0.85rem',
                whiteSpace: 'nowrap', letterSpacing: '0.01em',
              }}
            >
              + Mới
            </button>
          </div>
        </div>

        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
          <div style={{ display: 'flex', background: 'var(--panel-bg)', border: '1px solid var(--border-color)', borderRadius: '6px', padding: '4px' }}>
            <button style={{ padding: '4px 12px', background: 'var(--border-color)', border: 'none', borderRadius: '4px', color: 'var(--text-primary)', fontSize: '0.85rem', cursor: 'pointer' }}>Danh sách</button>
            <button style={{ padding: '4px 12px', background: 'transparent', border: 'none', color: 'var(--text-secondary)', fontSize: '0.85rem', cursor: 'pointer' }}>Cards</button>
          </div>
          <span style={{ fontSize: '0.9rem', color: 'var(--text-secondary)' }}>{activeCount} Job đang hoạt động</span>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
          {jobs.map(job => (
            <div 
              key={job.id} 
              onClick={() => setSelectedJobId(job.id)}
              style={{ 
                border: `1px solid ${selectedJobId === job.id ? '#0969da' : 'var(--border-color)'}`, 
                borderRadius: '8px', 
                padding: '16px', 
                background: selectedJobId === job.id ? 'rgba(9, 105, 218, 0.05)' : 'transparent',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'flex-start',
                gap: '12px',
                transition: 'all 0.2s'
              }}
            >
              <div style={{ width: '40px', height: '40px', borderRadius: '50%', background: 'rgba(255,255,255,0.05)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '1.2rem', flexShrink: 0 }}>
                🔄
              </div>
              <div style={{ flex: 1 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <h3 style={{ fontSize: '1rem', fontWeight: 600, margin: 0 }}>{job.name}</h3>
                    {job.no_agent ? (
                      <span style={{ fontSize: '0.72rem', padding: '2px 6px', borderRadius: '4px', background: 'rgba(234, 179, 8, 0.15)', color: '#eab308', fontWeight: 600 }}>⚡ SCRIPT</span>
                    ) : (
                      <span style={{ fontSize: '0.72rem', padding: '2px 6px', borderRadius: '4px', background: 'rgba(56, 139, 253, 0.15)', color: '#388bfd', fontWeight: 600 }}>🤖 AI AGENT</span>
                    )}
                  </div>
                  <span className={`badge ${job.status}`}>{job.status.toUpperCase()}</span>
                </div>
                <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', display: 'flex', flexWrap: 'wrap', gap: '12px' }}>
                  <span>Lịch trình: <strong style={{ color: 'var(--text-primary)' }}>{job.schedule_kind === 'once' ? `Chạy 1 lần (${job.schedule_run_at || job.expression})` : job.schedule_kind === 'interval' ? `Mỗi ${job.schedule_interval_minutes || 5} phút` : job.expression}</strong></span>
                  <span>Đã chạy: <strong style={{ color: 'var(--text-primary)' }}>{job.run_count || 0}{job.max_runs ? ` / ${job.max_runs}` : ''}</strong></span>
                  <span>Gửi đến: <strong style={{ color: 'var(--text-primary)' }}>{job.deliver_to || 'Local'}</strong></span>
                </div>
                
                {/* Actions */}
                <div style={{ display: 'flex', gap: '8px', marginTop: '12px' }}>
                  {(() => {
                    const isJobRunning = runs.some(r => r.cron_task_id === job.id && r.status === 'running');
                    const isRequesting = triggeringJobs[job.id];
                    return (
                      <button 
                        title={isRequesting ? "Đang gửi..." : isJobRunning ? "Dừng bắt buộc" : "Chạy ngay"} 
                        disabled={isRequesting}
                        onClick={(e) => { e.stopPropagation(); handleTriggerJob(job.id); }} 
                        style={{ 
                          padding: '4px 10px', 
                          fontSize: '1rem', 
                          borderRadius: '4px', 
                          border: '1px solid var(--border-color)', 
                          background: isRequesting ? 'rgba(255,255,255,0.05)' : isJobRunning ? 'rgba(248, 81, 73, 0.1)' : 'transparent', 
                          color: isJobRunning ? '#f85149' : 'var(--text-primary)', 
                          cursor: isRequesting ? 'not-allowed' : 'pointer',
                          opacity: isRequesting ? 0.6 : 1
                        }}
                      >
                        {isRequesting ? '⏳' : isJobRunning ? '🛑' : '🚀'}
                      </button>
                    );
                  })()}
                  <button title="Chỉnh sửa" onClick={(e) => { e.stopPropagation(); handleEditJob(job); }} style={{ padding: '4px 10px', fontSize: '1rem', borderRadius: '4px', border: '1px solid var(--border-color)', background: 'transparent', color: 'var(--text-primary)', cursor: 'pointer' }}>
                    ✏️
                  </button>
                  <button title={job.status === 'active' ? 'Tạm dừng' : 'Kích hoạt'} onClick={(e) => { e.stopPropagation(); handleToggleStatus(job.id, job.status); }} style={{ padding: '4px 10px', fontSize: '1rem', borderRadius: '4px', border: '1px solid var(--border-color)', background: 'transparent', color: 'var(--text-primary)', cursor: 'pointer' }}>
                    {job.status === 'active' ? '⏸️' : '▶️'}
                  </button>
                  <button title="Xoá" onClick={(e) => { e.stopPropagation(); handleDeleteJob(job.id); }} style={{ padding: '4px 10px', fontSize: '1rem', borderRadius: '4px', border: '1px solid #f85149', background: 'rgba(248, 81, 73, 0.1)', color: '#f85149', cursor: 'pointer' }}>
                    🗑️
                  </button>
                </div>
              </div>
            </div>
          ))}
          {jobs.length === 0 && !loading && (
            <div style={{ textAlign: 'center', padding: '40px', color: 'var(--text-secondary)' }}>
              Chưa có Cron Job nào.
            </div>
          )}
        </div>
      </div>

      {/* RESIZER */}
      {isLogPanelExpanded && (
        <div 
          onMouseDown={() => setIsResizing(true)}
          style={{ 
            width: '4px', 
            background: isResizing ? '#0969da' : 'var(--border-color)', 
            cursor: 'col-resize',
            transition: 'background 0.2s',
            zIndex: 10
          }}
        />
      )}

      {/* RIGHT PANEL */}
      <div style={{ 
        width: isLogPanelExpanded ? `${panelWidth}px` : '60px', 
        padding: isLogPanelExpanded ? '16px 12px' : '24px 10px', 
        overflowY: 'auto', 
        background: 'var(--bg-color)', 
        position: 'relative',
        transition: isResizing ? 'none' : 'width 0.3s ease',
        borderLeft: isLogPanelExpanded ? 'none' : '1px solid var(--border-color)'
      }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '24px' }}>
          {isLogPanelExpanded ? (
            <div>
              <h2 style={{ fontSize: '1.2rem', fontWeight: 600 }}>Nhật ký thực thi</h2>
              <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem' }}>
                {selectedJobId 
                  ? `Trạng thái theo thời gian thực cho: ${jobs.find(j => j.id === selectedJobId)?.name}` 
                  : "Tất cả các job"}
              </p>
            </div>
          ) : (
            <div style={{ writingMode: 'vertical-rl', transform: 'rotate(180deg)', whiteSpace: 'nowrap', color: 'var(--text-secondary)', fontWeight: 600, fontSize: '0.9rem', marginTop: '40px' }}>
              Nhật ký thực thi
            </div>
          )}
          <button 
            onClick={() => setIsLogPanelExpanded(!isLogPanelExpanded)}
            style={{ 
              background: 'transparent', border: 'none', color: 'var(--text-primary)', 
              fontSize: '1.2rem', cursor: 'pointer', padding: '4px',
              display: 'flex', alignItems: 'center', justifyContent: 'center',
              width: '32px', height: '32px', borderRadius: '4px'
            }}
            title={isLogPanelExpanded ? "Thu hẹp panel" : "Mở rộng panel"}
          >
            {isLogPanelExpanded ? '»' : '«'}
          </button>
        </div>

        {isLogPanelExpanded && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            {runs.map(run => (
              <div key={run.id} style={{ display: 'flex', gap: '8px', position: 'relative' }}>
                <div style={{ position: 'relative', zIndex: 1, width: '24px', height: '24px', borderRadius: '50%', background: 'var(--bg-color)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                  {run.status === 'running' ? (
                    <div style={{ width: '16px', height: '16px', border: '2px solid #0969da', borderTopColor: 'transparent', borderRadius: '50%', animation: 'spin 1s linear infinite' }}></div>
                  ) : run.status === 'success' ? (
                    <span style={{ color: '#2ea043', fontSize: '1.2rem' }}>✓</span>
                  ) : (
                    <span style={{ color: '#f85149', fontSize: '1.2rem' }}>✗</span>
                  )}
                </div>

                <div style={{ flex: 1 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                    <h4 style={{ fontWeight: 600, color: run.status === 'running' ? '#0969da' : 'var(--text-primary)', fontSize: '0.95rem' }}>
                      {run.status === 'running' ? "Đang xử lý..." : run.status === 'success' ? "Hoàn tất thành công" : "Lỗi thực thi"}
                    </h4>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
                        {new Date(run.created_at.replace(' ', 'T') + (run.created_at.includes('Z') ? '' : 'Z')).toLocaleTimeString()}
                      </span>
                      <button 
                        onClick={() => handleDeleteRun(run.id)}
                        title="Xóa nhật ký này"
                        style={{ 
                          background: 'transparent', border: 'none', color: '#f85149', 
                          cursor: 'pointer', fontSize: '1rem', padding: '0 4px',
                          display: 'flex', alignItems: 'center', justifyContent: 'center'
                        }}
                      >
                        🗑️
                      </button>
                    </div>
                  </div>
                  <div style={{ padding: '4px 0', fontSize: '0.9rem', color: 'var(--text-primary)' }}>
                    {renderLogSteps(run.log_output, run)}
                  </div>
                </div>
              </div>
            ))}
            {runs.length === 0 && (
              <div style={{ color: 'var(--text-secondary)', textAlign: 'center', padding: '40px' }}>
                Chưa có lịch sử thực thi.
              </div>
            )}
          </div>
        )}
      </div>

      {/* NEW TASK MODAL */}
      <CronJobModal
        isOpen={isModalOpen}
        onClose={() => { setIsModalOpen(false); setEditingJobId(null); }}
        onSave={handleSaveJob}
        editingJob={jobs.find(j => j.id === editingJobId) || null}
        showAlert={showAlert}
      />

      {/* AI GENERATE MODAL */}
      {isAiModalOpen && (
        <div style={{ position: 'fixed', top: 0, left: 0, right: 0, bottom: 0, background: 'rgba(0,0,0,0.65)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 9998 }}>
          <div style={{ background: 'var(--bg-color)', width: '560px', maxWidth: '95vw', borderRadius: '14px', border: '1px solid var(--border-color)', boxShadow: '0 16px 48px rgba(0,0,0,0.45)' }}>
            {/* Header */}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '20px 24px', borderBottom: '1px solid var(--border-color)', background: 'linear-gradient(135deg, rgba(110,64,201,0.12), rgba(9,105,218,0.08))', borderTopLeftRadius: '14px', borderTopRightRadius: '14px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <span style={{ fontSize: '1.4rem' }}>✨</span>
                <div>
                  <div style={{ fontWeight: 700, fontSize: '1.05rem' }}>Tạo Cron Job bằng AI</div>
                  <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', marginTop: '2px' }}>Mô tả bằng ngôn ngữ tự nhiên, AI sẽ tự cấu hình</div>
                </div>
              </div>
              <button onClick={() => { setIsAiModalOpen(false); setAiPrompt(''); }} style={{ background: 'transparent', border: 'none', fontSize: '1.2rem', cursor: 'pointer', color: 'var(--text-secondary)' }}>✖</button>
            </div>

            {/* Body */}
            <div style={{ padding: '24px' }}>
              <label style={{ display: 'block', marginBottom: '10px', fontSize: '0.9rem', fontWeight: 500 }}>
                Mô tả yêu cầu của bạn
              </label>
              <textarea
                autoFocus
                placeholder={'Ví dụ:\n• Mỗi sáng thứ 2 lúc 8h, tìm 5 tin tức AI mới nhất và gửi lên Telegram\n• Mỗi ngày lúc 6h, tổng hợp báo cáo thị trường chứng khoán Việt Nam'}
                value={aiPrompt}
                onChange={e => setAiPrompt(e.target.value)}
                onKeyDown={e => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) handleGenerateFromPrompt(); }}
                disabled={aiGenerating}
                style={{ width: '100%', minHeight: '120px', padding: '12px 14px', borderRadius: '8px', border: '1px solid var(--border-color)', background: 'var(--bg-color)', color: 'var(--text-primary)', fontSize: '0.9rem', resize: 'vertical', lineHeight: 1.6, opacity: aiGenerating ? 0.6 : 1 }}
              />
              <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: '6px' }}>
                Ctrl+Enter để xác nhận · AI sẽ tự suy ra lịch, tiêu đề và mô tả chi tiết
              </div>

              {aiGenerating && (
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginTop: '16px', color: 'var(--text-secondary)', fontSize: '0.88rem' }}>
                  <div style={{ width: '16px', height: '16px', border: '2px solid #6e40c9', borderTopColor: 'transparent', borderRadius: '50%', animation: 'spin 1s linear infinite', flexShrink: 0 }} />
                  AI đang phân tích và tạo cấu hình...
                </div>
              )}
            </div>

            {/* Footer */}
            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '12px', padding: '16px 24px', borderTop: '1px solid var(--border-color)', background: 'var(--panel-bg)', borderBottomLeftRadius: '14px', borderBottomRightRadius: '14px' }}>
              <button
                type="button"
                onClick={() => { setIsAiModalOpen(false); setAiPrompt(''); }}
                disabled={aiGenerating}
                style={{ padding: '8px 16px', background: 'transparent', border: 'none', color: 'var(--text-secondary)', fontWeight: 600, cursor: 'pointer' }}
              >
                Hủy
              </button>
              <button
                type="button"
                onClick={handleGenerateFromPrompt}
                disabled={aiGenerating || !aiPrompt.trim()}
                style={{ padding: '8px 24px', background: aiGenerating || !aiPrompt.trim() ? 'var(--border-color)' : 'linear-gradient(135deg, #6e40c9, #0969da)', border: 'none', color: '#fff', borderRadius: '6px', fontWeight: 600, cursor: aiGenerating || !aiPrompt.trim() ? 'not-allowed' : 'pointer' }}
              >
                {aiGenerating ? 'Đang tạo...' : '✨ Tạo Job'}
              </button>
            </div>
          </div>
        </div>
      )}

      <style>{`
        @keyframes spin {
          0% { transform: rotate(0deg); }
          100% { transform: rotate(360deg); }
        }
      `}</style>
      {/* FULL-FEATURED MARKDOWN RESULT / FILE PREVIEW MODAL */}
      {viewingFile.isOpen && (
        <div 
          onClick={() => setViewingFile(prev => ({ ...prev, isOpen: false }))}
          style={{
            position: 'fixed',
            top: 0,
            left: 0,
            right: 0,
            bottom: 0,
            background: 'rgba(0,0,0,0.65)',
            backdropFilter: 'blur(6px)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 9999,
            padding: '24px'
          }}
        >
          <div 
            onClick={(e) => e.stopPropagation()}
            style={{
              background: 'var(--bg-color)',
              width: '92%',
              maxWidth: '1100px',
              height: '88vh',
              borderRadius: '16px',
              border: '1px solid var(--border-color)',
              boxShadow: '0 24px 60px rgba(0,0,0,0.4)',
              display: 'flex',
              flexDirection: 'column',
              overflow: 'hidden'
            }}
          >
            {/* Header */}
            <div style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              padding: '16px 24px',
              borderBottom: '1px solid var(--border-color)',
              background: 'var(--panel-bg)',
              borderTopLeftRadius: '16px',
              borderTopRightRadius: '16px'
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '12px', overflow: 'hidden', flex: 1 }}>
                <div style={{ width: '38px', height: '38px', borderRadius: '10px', background: 'rgba(9, 105, 218, 0.1)', color: '#0969da', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '1.25rem', flexShrink: 0 }}>
                  📄
                </div>
                <div style={{ overflow: 'hidden' }}>
                  <h2 style={{ fontSize: '1.15rem', fontWeight: 700, margin: 0, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                    {viewingFile.filename || 'Xem nội dung'}
                  </h2>
                  <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', fontFamily: 'monospace', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', marginTop: '2px' }}>
                    {viewingFile.path}
                  </div>
                </div>
              </div>

              {/* Header Actions */}
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexShrink: 0, marginLeft: '16px' }}>
                {viewingFile.content && (
                  <>
                    <button
                      onClick={async () => {
                        try {
                          await navigator.clipboard.writeText(viewingFile.content);
                          setCopiedFileContent(true);
                          setTimeout(() => setCopiedFileContent(false), 2000);
                        } catch (err) {
                          console.error(err);
                        }
                      }}
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        gap: '6px',
                        padding: '6px 14px',
                        background: copiedFileContent ? 'rgba(46, 160, 67, 0.15)' : 'var(--bg-color)',
                        color: copiedFileContent ? '#2da44e' : 'var(--text-primary)',
                        border: `1px solid ${copiedFileContent ? '#2da44e' : 'var(--border-color)'}`,
                        borderRadius: '8px',
                        fontSize: '0.84rem',
                        fontWeight: 600,
                        cursor: 'pointer',
                        transition: 'all 0.2s ease'
                      }}
                      title="Sao chép toàn bộ Markdown"
                    >
                      {copiedFileContent ? <Check size={14} /> : <Copy size={14} />}
                      {copiedFileContent ? 'Đã sao chép' : 'Sao chép'}
                    </button>

                    <button
                      onClick={() => {
                        if (!viewingFile.content) return;
                        const blob = new Blob([viewingFile.content], { type: 'text/markdown;charset=utf-8;' });
                        const url = URL.createObjectURL(blob);
                        const link = document.createElement('a');
                        link.href = url;
                        link.setAttribute('download', viewingFile.filename || 'cron_result.md');
                        document.body.appendChild(link);
                        link.click();
                        document.body.removeChild(link);
                        URL.revokeObjectURL(url);
                      }}
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        gap: '6px',
                        padding: '6px 14px',
                        background: 'var(--bg-color)',
                        color: 'var(--text-primary)',
                        border: '1px solid var(--border-color)',
                        borderRadius: '8px',
                        fontSize: '0.84rem',
                        fontWeight: 600,
                        cursor: 'pointer'
                      }}
                      title="Tải xuống tập tin"
                    >
                      <Download size={14} />
                      Tải file
                    </button>
                  </>
                )}

                <button 
                  onClick={() => setViewingFile(prev => ({ ...prev, isOpen: false }))} 
                  style={{
                    background: 'transparent',
                    border: 'none',
                    fontSize: '1.25rem',
                    cursor: 'pointer',
                    color: 'var(--text-secondary)',
                    width: '36px',
                    height: '36px',
                    borderRadius: '8px',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    transition: 'background 0.2s'
                  }}
                  title="Đóng (ESC)"
                >
                  <X size={18} />
                </button>
              </div>
            </div>
            
            {/* Modal Body - Markdown Content */}
            <div style={{ flex: 1, padding: '28px 36px', overflowY: 'auto' }} className="markdown-body">
              {viewingFile.loading ? (
                <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '100%', gap: '16px', color: 'var(--text-secondary)' }}>
                  <div style={{ width: '32px', height: '32px', border: '3px solid var(--accent-color, #0969da)', borderTopColor: 'transparent', borderRadius: '50%', animation: 'spin 1s linear infinite' }} />
                  <span style={{ fontSize: '0.95rem', fontWeight: 500 }}>Đang tải nội dung Markdown...</span>
                </div>
              ) : viewingFile.error ? (
                <div style={{ color: '#cf222e', background: 'rgba(248,81,73,0.1)', border: '1px solid #f85149', padding: '18px 24px', borderRadius: '10px', display: 'flex', alignItems: 'center', gap: '12px' }}>
                  <span style={{ fontSize: '1.4rem' }}>⚠️</span>
                  <div>
                    <div style={{ fontWeight: 700, fontSize: '0.95rem' }}>Không thể đọc file</div>
                    <div style={{ fontSize: '0.85rem', marginTop: '4px' }}>{viewingFile.error}</div>
                  </div>
                </div>
              ) : (
                <ReactMarkdown
                  remarkPlugins={[remarkMath, remarkGfm]}
                  rehypePlugins={[rehypeKatex]}
                  components={{
                    h1: ({node, ...props}) => <h1 style={{ fontSize: '1.65rem', fontWeight: 700, margin: '20px 0 12px 0', borderBottom: '1px solid var(--border-color)', paddingBottom: '8px', color: 'var(--text-primary)' }} {...props} />,
                    h2: ({node, ...props}) => <h2 style={{ fontSize: '1.35rem', fontWeight: 600, margin: '18px 0 10px 0', borderBottom: '1px solid var(--border-color)', paddingBottom: '6px', color: 'var(--text-primary)' }} {...props} />,
                    h3: ({node, ...props}) => <h3 style={{ fontSize: '1.15rem', fontWeight: 600, margin: '14px 0 8px 0', color: 'var(--text-primary)' }} {...props} />,
                    h4: ({node, ...props}) => <h4 style={{ fontSize: '1rem', fontWeight: 600, margin: '12px 0 6px 0', color: 'var(--text-primary)' }} {...props} />,
                    p: ({node, ...props}) => <p style={{ fontSize: '0.95rem', lineHeight: 1.75, margin: '10px 0', color: 'var(--text-primary)', wordBreak: 'break-word' }} {...props} />,
                    table: ({node, ...props}) => (
                      <div style={{ overflowX: 'auto', margin: '14px 0', border: '1px solid var(--border-color)', borderRadius: '8px' }}>
                        <table style={{ borderCollapse: 'collapse', width: '100%', fontSize: '0.88rem', margin: 0 }} {...props} />
                      </div>
                    ),
                    thead: ({node, ...props}) => <thead style={{ background: 'rgba(0,0,0,0.04)', borderBottom: '2px solid var(--border-color)' }} {...props} />,
                    th: ({node, ...props}) => <th style={{ border: '1px solid var(--border-color)', padding: '10px 14px', textAlign: 'left', fontWeight: 600 }} {...props} />,
                    td: ({node, ...props}) => <td style={{ border: '1px solid var(--border-color)', padding: '8px 14px' }} {...props} />,
                    blockquote: ({node, ...props}) => (
                      <blockquote style={{
                        borderLeft: '4px solid #0969da',
                        background: 'rgba(9, 105, 218, 0.05)',
                        padding: '10px 18px',
                        borderRadius: '0 8px 8px 0',
                        margin: '14px 0',
                        color: 'var(--text-secondary)'
                      }} {...props} />
                    ),
                    ul: ({node, ...props}) => <ul style={{ paddingLeft: '24px', margin: '10px 0', fontSize: '0.95rem', lineHeight: 1.7 }} {...props} />,
                    ol: ({node, ...props}) => <ol style={{ paddingLeft: '24px', margin: '10px 0', fontSize: '0.95rem', lineHeight: 1.7 }} {...props} />,
                    li: ({node, ...props}) => <li style={{ margin: '4px 0' }} {...props} />,
                    hr: ({node, ...props}) => <hr style={{ border: 'none', borderTop: '1px solid var(--border-color)', margin: '24px 0' }} {...props} />,
                    code({ node, className, children, ...props }: any) {
                      const match = /language-(\w+(:?\w+)?)/.exec(className || '');
                      const lang = match ? match[1].toLowerCase() : '';
                      const codeString = String(children || '').replace(/\n$/, '');

                      if (['mermaid', 'chart', 'json:chart', 'recharts'].includes(lang)) {
                        return <VisualChartRenderer language={lang} code={codeString} />;
                      }

                      const isInline = !match && !String(children).includes('\n');
                      if (isInline) {
                        return (
                          <code style={{
                            background: 'rgba(0, 0, 0, 0.06)',
                            padding: '2px 6px',
                            borderRadius: '5px',
                            fontSize: '0.86em',
                            fontFamily: 'ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace'
                          }} {...props}>
                            {children}
                          </code>
                        );
                      }

                      return <MarkdownCodeBlock language={lang} code={codeString} />;
                    },
                    img: ({src, alt, ...props}) => (
                      <img src={src} alt={alt || 'Hình ảnh'} style={{ maxWidth: '100%', maxHeight: '480px', borderRadius: '8px', border: '1px solid var(--border-color)', margin: '12px 0', objectFit: 'contain' }} {...props} />
                    ),
                    a: ({href, children, ...props}) => (
                      <a href={href} target="_blank" rel="noopener noreferrer" style={{ color: '#0969da', textDecoration: 'underline' }} {...props}>
                        {children}
                      </a>
                    )
                  }}
                >
                  {viewingFile.content || "Không có nội dung"}
                </ReactMarkdown>
              )}
            </div>
            
            {/* Modal Footer */}
            <div style={{
              padding: '14px 24px',
              borderTop: '1px solid var(--border-color)',
              background: 'var(--panel-bg)',
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              borderBottomLeftRadius: '16px',
              borderBottomRightRadius: '16px'
            }}>
              <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)' }}>
                {viewingFile.content ? (
                  <span>
                    {viewingFile.content.trim().split(/\s+/).filter(Boolean).length.toLocaleString()} từ · {viewingFile.content.length.toLocaleString()} ký tự
                  </span>
                ) : (
                  <span>0 ký tự</span>
                )}
              </div>
              <button 
                onClick={() => setViewingFile(prev => ({ ...prev, isOpen: false }))} 
                style={{
                  padding: '8px 20px',
                  background: 'var(--border-color)',
                  color: 'var(--text-primary)',
                  border: 'none',
                  borderRadius: '8px',
                  cursor: 'pointer',
                  fontWeight: 600,
                  fontSize: '0.88rem'
                }}
              >
                Đóng
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

interface CronJobModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSave: (data: {
    title: string;
    description: string;
    cron_expression: string;
    script_path?: string | null;
    deliver_to: string;
    agent_profile: string | null;
    no_agent?: boolean;
    max_runs?: number | null;
    schedule_kind?: string;
    schedule_interval_minutes?: number | null;
    schedule_run_at?: string | null;
  }) => Promise<void>;
  editingJob: CronJob | null;
  showAlert: (title: string, message: string) => void;
}

function CronJobModal({ isOpen, onClose, onSave, editingJob, showAlert }: CronJobModalProps) {
  const [name, setName] = useState('');
  const [freq, setFreq] = useState('Daily');
  const [interval, setIntervalVal] = useState('5');
  const [timeVal, setTimeVal] = useState('09:00');
  const [day, setDay] = useState('1');
  const [onceDateTime, setOnceDateTime] = useState('');
  const [customExpr, setCustomExpr] = useState('0 9 * * 1-5');
  const [prompt, setPrompt] = useState('');
  const [scriptPath, setScriptPath] = useState('');
  const [noAgent, setNoAgent] = useState(false);
  const [maxRuns, setMaxRuns] = useState('');
  const [deliverTo, setDeliverTo] = useState('Local');
  const [agentProfile, setAgentProfile] = useState('');
  const [agentProfiles, setAgentProfiles] = useState<string[]>([]);

  const fetchAgentProfiles = async () => {
    try {
      const res = await fetch(getApiUrl('/settings/profiles'));
      const data = await res.json();
      const names = (data.profiles || []).map((p: any) => p.name).filter(Boolean);
      setAgentProfiles(names);
    } catch (err) {
      console.error('Failed to fetch agent profiles', err);
    }
  };

  useEffect(() => {
    if (isOpen) {
      if (editingJob) {
        setName(editingJob.name);
        setPrompt(editingJob.description || '');
        setScriptPath(editingJob.script_path || '');
        setNoAgent(Boolean(editingJob.no_agent));
        setMaxRuns(editingJob.max_runs ? String(editingJob.max_runs) : '');
        setDeliverTo(editingJob.deliver_to || 'Local');
        setAgentProfile(editingJob.agent_profile || '');

        if (editingJob.schedule_kind === 'once') {
          setFreq('Once');
          setOnceDateTime(editingJob.schedule_run_at || '');
        } else if (editingJob.schedule_kind === 'interval') {
          setFreq('Minutes');
          setIntervalVal(String(editingJob.schedule_interval_minutes || 5));
        } else {
          setFreq('Custom');
          setCustomExpr(editingJob.expression);
        }
      } else {
        setName('');
        setPrompt('');
        setScriptPath('');
        setNoAgent(false);
        setMaxRuns('');
        setFreq('Daily');
        setCustomExpr('0 9 * * *');
        setDeliverTo('Local');
        setAgentProfile('');
        setIntervalVal('5');
        setDay('1');
        setTimeVal('09:00');
        
        // Default once to 1 hour in future
        const now = new Date();
        now.setHours(now.getHours() + 1);
        const iso = now.toISOString().slice(0, 16);
        setOnceDateTime(iso);
      }
      fetchAgentProfiles();
    }
  }, [isOpen, editingJob?.id]);

  const mapFrequencyToCron = () => {
    const [hour, minute] = timeVal.split(':');
    switch (freq) {
      case 'Minutes': return `*/${interval} * * * *`;
      case 'Hourly': return `0 */${interval} * * *`;
      case 'Daily': return `${minute || '0'} ${hour || '9'} * * *`;
      case 'Weekly': return `${minute || '0'} ${hour || '9'} * * ${day}`;
      case 'Once': return `0 0 1 1 *`; // Placeholder cron expr for once
      case 'Custom': return customExpr;
      default: return `0 9 * * *`;
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) {
      showAlert("Lỗi", "Vui lòng nhập tên Job.");
      return;
    }
    if (noAgent && !scriptPath.trim()) {
      showAlert("Lỗi", "Chế độ Script yêu cầu phải nhập đường dẫn script (script_path).");
      return;
    }

    let scheduleKind = 'cron';
    let intervalMins: number | null = null;
    let runAt: string | null = null;

    if (freq === 'Once') {
      scheduleKind = 'once';
      runAt = onceDateTime;
    } else if (freq === 'Minutes') {
      scheduleKind = 'interval';
      intervalMins = parseInt(interval, 10) || 5;
    } else if (freq === 'Hourly') {
      scheduleKind = 'interval';
      intervalMins = (parseInt(interval, 10) || 1) * 60;
    }

    const expression = mapFrequencyToCron();
    await onSave({
      title: name.trim(),
      description: prompt.trim(),
      cron_expression: expression,
      script_path: scriptPath.trim() || null,
      deliver_to: deliverTo,
      agent_profile: agentProfile || null,
      no_agent: noAgent,
      max_runs: maxRuns ? parseInt(maxRuns, 10) : null,
      schedule_kind: scheduleKind,
      schedule_interval_minutes: intervalMins,
      schedule_run_at: runAt
    });
  };

  if (!isOpen) return null;

  return (
    <div style={{ position: 'fixed', top: 0, left: 0, right: 0, bottom: 0, background: 'rgba(0,0,0,0.6)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 9999, padding: '24px' }}>
      <div style={{ background: 'var(--panel-bg)', width: '560px', borderRadius: '12px', border: '1px solid var(--border-color)', boxShadow: '0 10px 30px rgba(0,0,0,0.3)', overflow: 'hidden', display: 'flex', flexDirection: 'column', maxHeight: '90vh' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '20px', borderBottom: '1px solid var(--border-color)' }}>
          <h2 style={{ fontSize: '1.25rem', fontWeight: 600 }}>{editingJob ? 'Cập nhật Job' : 'Tạo Job Mới'}</h2>
          <button type="button" onClick={onClose} style={{ background: 'transparent', border: 'none', fontSize: '1.2rem', cursor: 'pointer', color: 'var(--text-secondary)' }}>✖</button>
        </div>
        <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', flex: 1, overflow: 'hidden' }}>
          <div style={{ padding: '20px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '18px' }}>
            <div>
              <label style={{ display: 'block', marginBottom: '8px', fontSize: '0.9rem', fontWeight: 500 }}>Tên Job <span style={{ color: '#f85149' }}>*</span></label>
              <input 
                type="text" 
                placeholder="Vd: Nhắc nhở backup hàng ngày"
                value={name}
                onChange={e => setName(e.target.value)}
                required
                style={{ width: '100%', padding: '10px 12px', borderRadius: '6px', border: '1px solid var(--border-color)', background: 'var(--bg-color)', color: 'var(--text-primary)', fontSize: '0.9rem' }}
              />
            </div>

            {/* Execution Mode */}
            <div style={{ padding: '12px', background: 'rgba(255,255,255,0.03)', border: '1px solid var(--border-color)', borderRadius: '8px' }}>
              <label style={{ display: 'flex', alignItems: 'center', gap: '10px', cursor: 'pointer', fontWeight: 600, fontSize: '0.9rem' }}>
                <input 
                  type="checkbox" 
                  checked={noAgent} 
                  onChange={e => setNoAgent(e.target.checked)} 
                  style={{ width: '16px', height: '16px', accentColor: '#0969da' }}
                />
                ⚡ Chế độ Script (no_agent: Không gọi AI, chỉ chạy script)
              </label>
              <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: '4px', marginLeft: '26px' }}>
                {noAgent ? 'Script sẽ chạy trực tiếp và trả kết quả/gửi thông báo, tiết kiệm 100% chi phí token.' : 'AI Agent sẽ tiếp nhận yêu cầu, lập luận và thực thi các tools để hoàn thành task.'}
              </div>
            </div>

            <div>
              <label style={{ display: 'block', marginBottom: '8px', fontSize: '0.9rem', fontWeight: 500 }}>
                Đường dẫn Script {noAgent && <span style={{ color: '#f85149' }}>*</span>} <span style={{ color: 'var(--text-secondary)', fontWeight: 400 }}>(Python hoặc Bash)</span>
              </label>
              <input 
                type="text" 
                placeholder="Vd: scripts/health_check.py hoặc scripts/digest.py"
                value={scriptPath}
                onChange={e => setScriptPath(e.target.value)}
                required={noAgent}
                style={{ width: '100%', padding: '10px 12px', borderRadius: '6px', border: '1px solid var(--border-color)', background: 'var(--bg-color)', color: 'var(--text-primary)', fontSize: '0.9rem' }}
              />
            </div>

            <div>
              <label style={{ display: 'block', marginBottom: '8px', fontSize: '0.9rem', fontWeight: 500 }}>Tần suất / Lịch trình <span style={{ color: '#f85149' }}>*</span></label>
              <div style={{ display: 'flex', background: 'rgba(255,255,255,0.05)', borderRadius: '6px', overflow: 'hidden' }}>
                {['Minutes', 'Hourly', 'Daily', 'Weekly', 'Once', 'Custom'].map(f => (
                  <button 
                    key={f}
                    type="button"
                    onClick={() => setFreq(f)}
                    style={{ 
                      flex: 1, 
                      padding: '8px 0', 
                      border: 'none', 
                      background: freq === f ? '#0969da' : 'transparent',
                      color: freq === f ? '#ffffff' : 'var(--text-secondary)',
                      fontSize: '0.85rem',
                      fontWeight: freq === f ? 600 : 400,
                      cursor: 'pointer'
                    }}
                  >
                    {f === 'Once' ? 'Chạy 1 lần' : f}
                  </button>
                ))}
              </div>
            </div>

            {freq === 'Minutes' && (
              <div>
                <label style={{ display: 'block', marginBottom: '8px', fontSize: '0.9rem', fontWeight: 500 }}>Mỗi bao nhiêu phút?</label>
                <select 
                  value={interval}
                  onChange={e => setIntervalVal(e.target.value)}
                  style={{ width: '100%', padding: '10px 12px', borderRadius: '6px', border: '1px solid var(--border-color)', background: 'var(--bg-color)', color: 'var(--text-primary)', fontSize: '0.9rem', cursor: 'pointer' }}
                >
                  <option value="1">Mỗi 1 phút</option>
                  <option value="5">Mỗi 5 phút</option>
                  <option value="10">Mỗi 10 phút</option>
                  <option value="15">Mỗi 15 phút</option>
                  <option value="30">Mỗi 30 phút</option>
                </select>
              </div>
            )}

            {freq === 'Hourly' && (
              <div>
                <label style={{ display: 'block', marginBottom: '8px', fontSize: '0.9rem', fontWeight: 500 }}>Mỗi bao nhiêu giờ?</label>
                <select 
                  value={interval}
                  onChange={e => setIntervalVal(e.target.value)}
                  style={{ width: '100%', padding: '10px 12px', borderRadius: '6px', border: '1px solid var(--border-color)', background: 'var(--bg-color)', color: 'var(--text-primary)', fontSize: '0.9rem', cursor: 'pointer' }}
                >
                  <option value="1">Mỗi 1 giờ</option>
                  <option value="2">Mỗi 2 giờ</option>
                  <option value="4">Mỗi 4 giờ</option>
                  <option value="6">Mỗi 6 giờ</option>
                  <option value="12">Mỗi 12 giờ</option>
                </select>
              </div>
            )}

            {freq === 'Weekly' && (
              <div>
                <label style={{ display: 'block', marginBottom: '8px', fontSize: '0.9rem', fontWeight: 500 }}>Ngày trong tuần</label>
                <select 
                  value={day}
                  onChange={e => setDay(e.target.value)}
                  style={{ width: '100%', padding: '10px 12px', borderRadius: '6px', border: '1px solid var(--border-color)', background: 'var(--bg-color)', color: 'var(--text-primary)', fontSize: '0.9rem', cursor: 'pointer' }}
                >
                  <option value="1">Thứ Hai (Monday)</option>
                  <option value="2">Thứ Ba (Tuesday)</option>
                  <option value="3">Thứ Tư (Wednesday)</option>
                  <option value="4">Thứ Năm (Thursday)</option>
                  <option value="5">Thứ Sáu (Friday)</option>
                  <option value="6">Thứ Bảy (Saturday)</option>
                  <option value="0">Chủ Nhật (Sunday)</option>
                </select>
              </div>
            )}

            {(freq === 'Daily' || freq === 'Weekly') && (
              <div>
                <label style={{ display: 'block', marginBottom: '8px', fontSize: '0.9rem', fontWeight: 500 }}>Thời gian thực thi</label>
                <input 
                  type="time" 
                  value={timeVal}
                  onChange={e => setTimeVal(e.target.value)}
                  style={{ width: '100%', padding: '10px 12px', borderRadius: '6px', border: '1px solid var(--border-color)', background: 'var(--bg-color)', color: 'var(--text-primary)', fontSize: '0.9rem' }}
                  required
                />
              </div>
            )}

            {freq === 'Once' && (
              <div>
                <label style={{ display: 'block', marginBottom: '8px', fontSize: '0.9rem', fontWeight: 500 }}>Thời điểm thực thi duy nhất</label>
                <input 
                  type="datetime-local" 
                  value={onceDateTime}
                  onChange={e => setOnceDateTime(e.target.value)}
                  style={{ width: '100%', padding: '10px 12px', borderRadius: '6px', border: '1px solid var(--border-color)', background: 'var(--bg-color)', color: 'var(--text-primary)', fontSize: '0.9rem' }}
                  required
                />
                <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: '6px' }}>Sau khi chạy xong một lần, job sẽ tự động chuyển sang trạng thái Tạm dừng (Disabled).</div>
              </div>
            )}

            {freq === 'Custom' && (
              <div>
                <label style={{ display: 'block', marginBottom: '8px', fontSize: '0.9rem', fontWeight: 500 }}>Biểu thức Cron</label>
                <input 
                  type="text" 
                  placeholder="Vd: 0 9 * * 1-5"
                  value={customExpr}
                  onChange={e => setCustomExpr(e.target.value)}
                  style={{ width: '100%', padding: '10px 12px', borderRadius: '6px', border: '1px solid var(--border-color)', background: 'var(--bg-color)', color: 'var(--text-primary)', fontSize: '0.9rem' }}
                  required
                />
                <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: '6px' }}>Định dạng chuẩn: phút giờ ngày tháng thứ</div>
              </div>
            )}

            <div>
              <label style={{ display: 'block', marginBottom: '8px', fontSize: '0.9rem', fontWeight: 500 }}>Số lần chạy tối đa <span style={{ color: 'var(--text-secondary)', fontWeight: 400 }}>(tùy chọn)</span></label>
              <input 
                type="number" 
                min="1"
                placeholder="Để trống nếu muốn chạy không giới hạn"
                value={maxRuns}
                onChange={e => setMaxRuns(e.target.value)}
                style={{ width: '100%', padding: '10px 12px', borderRadius: '6px', border: '1px solid var(--border-color)', background: 'var(--bg-color)', color: 'var(--text-primary)', fontSize: '0.9rem' }}
              />
              <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: '4px' }}>Tự động dừng job sau khi hoàn thành đủ số lần thiết lập.</div>
            </div>

            {!noAgent && (
              <div>
                <label style={{ display: 'block', marginBottom: '8px', fontSize: '0.9rem', fontWeight: 500 }}>Yêu cầu (Prompt cho AI Agent)</label>
                <textarea 
                  placeholder="Nhập mô tả chi tiết công việc cho AI agent..."
                  value={prompt}
                  onChange={e => setPrompt(e.target.value)}
                  style={{ width: '100%', padding: '10px 12px', borderRadius: '6px', border: '1px solid var(--border-color)', background: 'var(--bg-color)', color: 'var(--text-primary)', fontSize: '0.9rem', minHeight: '100px', resize: 'vertical' }}
                />
              </div>
            )}

            <div>
              <label style={{ display: 'block', marginBottom: '8px', fontSize: '0.9rem', fontWeight: 500 }}>Nơi lưu kết quả (Deliver To)</label>
              <select 
                value={deliverTo}
                onChange={e => setDeliverTo(e.target.value)}
                style={{ width: '100%', padding: '10px 12px', borderRadius: '6px', border: '1px solid var(--border-color)', background: 'var(--bg-color)', color: 'var(--text-primary)', fontSize: '0.9rem', cursor: 'pointer' }}
              >
                <option value="Local">Local (./temp)</option>
                <option value="Telegram">Telegram</option>
                <option value="Zalo OA">Zalo OA</option>
                <option value="Zalo Cá Nhân">Zalo Cá Nhân</option>
                <option value="Discord">Discord</option>
                <option value="Slack">Slack</option>
              </select>
            </div>

            {!noAgent && (
              <div>
                <label style={{ display: 'block', marginBottom: '8px', fontSize: '0.9rem', fontWeight: 500 }}>Agent Profile <span style={{ color: 'var(--text-secondary)', fontWeight: 400 }}>(tùy chọn)</span></label>
                <select
                  value={agentProfile}
                  onChange={e => setAgentProfile(e.target.value)}
                  style={{ width: '100%', padding: '10px 12px', borderRadius: '6px', border: '1px solid var(--border-color)', background: 'var(--bg-color)', color: 'var(--text-primary)', fontSize: '0.9rem', cursor: 'pointer' }}
                >
                  <option value="">— Mặc định từ Hệ thống (.env) —</option>
                  {agentProfiles.map(name => (
                    <option key={name} value={name}>{name}</option>
                  ))}
                </select>
                <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: '4px' }}>Kế thừa cấu hình LLM/Iterations (File luôn được cô lập an toàn trong temp/crons/cron_ID)</div>
              </div>
            )}
          </div>

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '12px', borderTop: '1px solid var(--border-color)', padding: '20px', background: 'var(--panel-bg)' }}>
            <button type="button" onClick={onClose} style={{ padding: '8px 16px', background: 'transparent', border: 'none', color: 'var(--text-secondary)', fontWeight: 600, cursor: 'pointer' }}>Hủy</button>
            <button type="submit" style={{ padding: '8px 24px', background: '#0969da', border: 'none', color: '#fff', borderRadius: '6px', fontWeight: 600, cursor: 'pointer' }}>{editingJob ? 'Cập nhật' : 'Tạo mới'}</button>
          </div>
        </form>
      </div>
    </div>
  );
}
