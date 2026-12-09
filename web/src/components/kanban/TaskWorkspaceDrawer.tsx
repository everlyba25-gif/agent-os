'use client';

import React, { useState, useEffect, useCallback } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import remarkMath from 'remark-math';
import rehypeKatex from 'rehype-katex';
import { getApiUrl } from '@/utils/api';
import FileViewerModal from './FileViewerModal';

interface TaskActivity {
  id: number;
  task_id: number;
  author_id: string;
  author_name: string;
  activity_type: string;
  content: string;
  created_at: string;
}

interface ArtifactFile {
  name: string;
  path: string;
  size_bytes: number;
  type: string;
}

interface TaskWorkspaceDrawerProps {
  taskId: number | null;
  onClose: () => void;
  onTaskUpdated?: () => void;
}

function formatBytes(bytes: number): string {
  if (bytes === 0) return '0 B';
  const k = 1024;
  const sizes = ['B', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
}

export default function TaskWorkspaceDrawer({ taskId, onClose, onTaskUpdated }: TaskWorkspaceDrawerProps) {
  const [task, setTask] = useState<any>(null);
  const [activities, setActivities] = useState<TaskActivity[]>([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<'editor' | 'activities' | 'overview'>('editor');

  // Artifacts & Files State
  const [filesList, setFilesList] = useState<ArtifactFile[]>([]);
  const [deliverableMode, setDeliverableMode] = useState<'files' | 'text'>('files');
  const [refinedContent, setRefinedContent] = useState('');
  const [isEditingText, setIsEditingText] = useState(false);
  const [handOffNotes, setHandOffNotes] = useState('');
  const [isSaving, setIsSaving] = useState(false);
  const [statusMsg, setStatusMsg] = useState('');

  // Selected file for full editor modal
  const [selectedFilePath, setSelectedFilePath] = useState<string | null>(null);
  const [selectedFileContent, setSelectedFileContent] = useState<string>('');
  const [fileLoading, setFileLoading] = useState(false);

  // Comment state
  const [newComment, setNewComment] = useState('');

  const fetchTaskDetails = useCallback(async () => {
    if (!taskId) return;
    setLoading(true);
    try {
      const [resTasks, resActs, resArtifacts] = await Promise.all([
        fetch(getApiUrl('/kanban/tasks')),
        fetch(getApiUrl(`/kanban/tasks/${taskId}/activities`)),
        fetch(getApiUrl(`/kanban/tasks/${taskId}/artifacts`))
      ]);

      if (resTasks.ok) {
        const d = await resTasks.json();
        const found = d.tasks?.find((t: any) => t.id === taskId);
        if (found) {
          setTask(found);
          setRefinedContent(found.result || found.description || '');
        }
      }

      if (resActs.ok) {
        const d = await resActs.json();
        setActivities(d.activities || []);
      }

      if (resArtifacts.ok) {
        const artData = await resArtifacts.json();
        const files = artData.files || [];
        setFilesList(files);
        if (files.length > 0) {
          setDeliverableMode('files');
        } else {
          setDeliverableMode('text');
        }
        if (artData.text_deliverable && !refinedContent) {
          setRefinedContent(artData.text_deliverable);
        }
      }
    } catch (e) {
      console.error('Failed to load task workspace:', e);
    } finally {
      setLoading(false);
    }
  }, [taskId]);

  useEffect(() => {
    fetchTaskDetails();
  }, [fetchTaskDetails]);

  // Open full file editor
  const handleOpenFile = async (file: ArtifactFile) => {
    setSelectedFilePath(file.path);
    setSelectedFileContent('');
    setFileLoading(true);
    try {
      const res = await fetch(getApiUrl(`/kanban/read-file?path=${encodeURIComponent(file.path)}&task_id=${taskId}`));
      if (res.ok) {
        const d = await res.json();
        setSelectedFileContent(d.content || '');
      } else {
        setSelectedFileContent('> ❌ Không thể mở file.');
      }
    } catch {
      setSelectedFileContent('> ❌ Lỗi kết nối khi đọc file.');
    } finally {
      setFileLoading(false);
    }
  };

  const handleHandOff = async () => {
    if (!taskId) return;
    setIsSaving(true);
    setStatusMsg('Đang bàn giao và kích hoạt Agent tiếp theo...');
    try {
      const res = await fetch(getApiUrl(`/kanban/tasks/${taskId}/hand-off`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          refined_content: refinedContent,
          notes: handOffNotes
        })
      });
      if (res.ok) {
        const d = await res.json();
        setStatusMsg(`✅ Đã bàn giao thành công! (${d.unblocked_task_ids?.length || 0} tasks đã được mở khóa)`);
        setTimeout(() => {
          if (onTaskUpdated) onTaskUpdated();
          onClose();
        }, 1500);
      } else {
        const err = await res.json();
        setStatusMsg(`❌ Lỗi: ${err.detail || 'Không thể bàn giao'}`);
      }
    } catch (e) {
      setStatusMsg('❌ Lỗi kết nối khi bàn giao');
    } finally {
      setIsSaving(false);
    }
  };

  const handleReview = async (result: 'PASS' | 'FAIL') => {
    if (!taskId) return;
    setIsSaving(true);
    setStatusMsg(result === 'PASS' ? 'Đang duyệt PASS...' : 'Đang gửi phản hồi FAIL...');
    try {
      const res = await fetch(getApiUrl(`/kanban/tasks/${taskId}/review`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          result,
          feedback: handOffNotes,
          reviewer_id: task?.assignee_id || 'emp_qa'
        })
      });
      if (res.ok) {
        const d = await res.json();
        if (result === 'PASS') {
          setStatusMsg(`✅ Kiểm thử PASS thành công! (${d.unblocked_task_ids?.length || 0} tasks đã được mở khóa)`);
        } else {
          setStatusMsg(`🔄 Đã yêu cầu làm lại bước target (Lần ${d.retry_count || 1}/${d.max_retries || 3})`);
        }
        setTimeout(() => {
          if (onTaskUpdated) onTaskUpdated();
          onClose();
        }, 1500);
      } else {
        const err = await res.json();
        setStatusMsg(`❌ Lỗi: ${err.detail || 'Không thể gửi kết quả review'}`);
      }
    } catch {
      setStatusMsg('❌ Lỗi kết nối khi review');
    } finally {
      setIsSaving(false);
    }
  };

  const handleAddComment = async () => {
    if (!newComment.trim() || !taskId) return;
    try {
      const res = await fetch(getApiUrl(`/kanban/tasks/${taskId}/activities`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          content: newComment,
          author_id: 'emp_human',
          author_name: 'Founder / User (You)',
          activity_type: 'FEEDBACK'
        })
      });
      if (res.ok) {
        setNewComment('');
        fetchTaskDetails();
      }
    } catch (e) {
      console.error('Failed to post comment:', e);
    }
  };

  if (!taskId) return null;

  return (
    <>
      {/* Centered Modal Backdrop */}
      <div style={{
        position: 'fixed',
        top: 0, left: 0, right: 0, bottom: 0,
        background: 'rgba(0,0,0,0.65)',
        zIndex: 1050,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        backdropFilter: 'blur(8px)'
      }}>
        {/* Main Modal Container */}
        <div style={{
          width: '980px',
          maxWidth: '94vw',
          height: '88vh',
          maxHeight: '90vh',
          background: 'var(--panel-bg, #ffffff)',
          borderRadius: '16px',
          border: '1px solid var(--border-color, #d0d7de)',
          boxShadow: '0 20px 60px rgba(0,0,0,0.3)',
          display: 'flex',
          flexDirection: 'column',
          overflow: 'hidden'
        }}>
          {/* Header */}
          <div style={{
            padding: '16px 24px',
            borderBottom: '1px solid var(--border-color, #d0d7de)',
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            background: 'var(--header-bg, #f6f8fa)',
            flexShrink: 0
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
              <span style={{ fontSize: '1.4rem' }}>
                {task?.is_human_task || task?.assignee_id === 'emp_human' ? '👤' : '🤖'}
              </span>
              <div>
                <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary, #57606a)', fontWeight: 600 }}>
                  TASK #{taskId} • Phụ trách: <span style={{ color: 'var(--accent-color, #0969da)' }}>{task?.assignee_id || 'AI Agent'}</span>
                </div>
                <h3 style={{ margin: 0, fontSize: '1.15rem', color: 'var(--text-primary, #24292f)', fontWeight: 700 }}>
                  {task?.title || 'Đang tải thông tin task...'}
                </h3>
              </div>
            </div>
            <button
              onClick={onClose}
              style={{
                background: 'transparent',
                border: 'none',
                color: 'var(--text-secondary, #57606a)',
                fontSize: '1.3rem',
                cursor: 'pointer',
                padding: '4px 8px',
                borderRadius: '6px'
              }}
            >
              ✕
            </button>
          </div>

          {/* Tabs */}
          <div style={{
            display: 'flex',
            borderBottom: '1px solid var(--border-color, #d0d7de)',
            background: 'var(--panel-bg, #f6f8fa)',
            flexShrink: 0
          }}>
            {[
              { id: 'editor', label: '✍️ Live Artifact Editor & Hand-off' },
              { id: 'activities', label: `💬 Discussion & Logs (${activities.length})` },
              { id: 'overview', label: 'ℹ️ Overview & Contracts' }
            ].map(t => (
              <button
                key={t.id}
                onClick={() => setActiveTab(t.id as any)}
                style={{
                  flex: 1,
                  padding: '12px 16px',
                  border: 'none',
                  borderBottom: activeTab === t.id ? '2px solid var(--accent-color, #0969da)' : '2px solid transparent',
                  background: activeTab === t.id ? 'var(--bg-color, #ffffff)' : 'transparent',
                  color: activeTab === t.id ? 'var(--accent-color, #0969da)' : 'var(--text-secondary, #57606a)',
                  fontWeight: activeTab === t.id ? 700 : 600,
                  fontSize: '0.86rem',
                  cursor: 'pointer',
                  transition: 'all 0.15s ease'
                }}
              >
                {t.label}
              </button>
            ))}
          </div>

          {/* Body Content */}
          <div style={{ flex: 1, padding: '24px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '18px' }}>
            {loading ? (
              <div style={{ textAlign: 'center', padding: '60px', color: 'var(--text-secondary, #57606a)' }}>
                ⏳ Đang tải dữ liệu Task & Artifacts...
              </div>
            ) : activeTab === 'editor' ? (
              /* Live Editor Tab */
              <div style={{ display: 'flex', flexDirection: 'column', gap: '16px', flex: 1 }}>
                {/* Deliverables Header with Type Switcher */}
                <div style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  paddingBottom: '10px',
                  borderBottom: '1px solid var(--border-color, #d0d7de)'
                }}>
                  <div>
                    <label style={{ fontSize: '0.92rem', fontWeight: 700, color: 'var(--text-primary, #24292f)', display: 'flex', alignItems: 'center', gap: '8px' }}>
                      📝 Mục Kết Quả / Bản Nháp Cần Hiệu Đính
                    </label>
                    <span style={{ fontSize: '0.78rem', color: 'var(--text-secondary, #57606a)' }}>
                      Xem trước và trực tiếp chỉnh sửa files hoặc văn bản trước khi bàn giao cho Agent tiếp theo.
                    </span>
                  </div>

                  {/* Mode Toggle (Files vs Text) */}
                  {filesList.length > 0 && (
                    <div style={{
                      display: 'flex',
                      background: 'rgba(0,0,0,0.06)',
                      borderRadius: '8px',
                      padding: '3px',
                      border: '1px solid var(--border-color, #d0d7de)'
                    }}>
                      <button
                        type="button"
                        onClick={() => setDeliverableMode('files')}
                        style={{
                          padding: '5px 12px',
                          borderRadius: '6px',
                          border: 'none',
                          background: deliverableMode === 'files' ? 'var(--panel-bg, #ffffff)' : 'transparent',
                          color: deliverableMode === 'files' ? 'var(--accent-color, #0969da)' : 'var(--text-secondary, #57606a)',
                          fontWeight: 600,
                          fontSize: '0.8rem',
                          cursor: 'pointer',
                          boxShadow: deliverableMode === 'files' ? '0 1px 3px rgba(0,0,0,0.1)' : 'none',
                        }}
                      >
                        📁 Danh Sách Files ({filesList.length})
                      </button>
                      <button
                        type="button"
                        onClick={() => setDeliverableMode('text')}
                        style={{
                          padding: '5px 12px',
                          borderRadius: '6px',
                          border: 'none',
                          background: deliverableMode === 'text' ? 'var(--panel-bg, #ffffff)' : 'transparent',
                          color: deliverableMode === 'text' ? 'var(--accent-color, #0969da)' : 'var(--text-secondary, #57606a)',
                          fontWeight: 600,
                          fontSize: '0.8rem',
                          cursor: 'pointer',
                          boxShadow: deliverableMode === 'text' ? '0 1px 3px rgba(0,0,0,0.1)' : 'none',
                        }}
                      >
                        📄 Dạng Văn Bản
                      </button>
                    </div>
                  )}
                </div>

                {/* DELIVERABLES VIEW: CASE 1 - FILES LIST */}
                {deliverableMode === 'files' && filesList.length > 0 ? (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                    <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary, #57606a)', fontWeight: 600 }}>
                      Các tài liệu & files đã sinh ra cho tính năng này. Nhấp vào bất kỳ file nào để <b>Mở Trình Soạn Thảo & Hiệu Đính Markdown</b>:
                    </div>
                    <div style={{
                      display: 'grid',
                      gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))',
                      gap: '12px'
                    }}>
                      {filesList.map((file) => {
                        const isMd = file.name.endsWith('.md');
                        const isHtml = file.name.endsWith('.html') || file.name.endsWith('.svg');
                        const isPy = file.name.endsWith('.py');
                        const icon = isMd ? '📄' : isHtml ? '🌐' : isPy ? '🐍' : '📝';

                        return (
                          <div
                            key={file.path}
                            onClick={() => handleOpenFile(file)}
                            style={{
                              padding: '14px 16px',
                              background: 'var(--bg-color, #ffffff)',
                              border: '1px solid var(--border-color, #d0d7de)',
                              borderRadius: '10px',
                              cursor: 'pointer',
                              display: 'flex',
                              flexDirection: 'column',
                              gap: '8px',
                              transition: 'all 0.15s ease',
                              boxShadow: '0 1px 3px rgba(0,0,0,0.04)'
                            }}
                            onMouseOver={(e) => {
                              e.currentTarget.style.borderColor = '#0969da';
                              e.currentTarget.style.transform = 'translateY(-2px)';
                              e.currentTarget.style.boxShadow = '0 4px 12px rgba(9, 105, 218, 0.12)';
                            }}
                            onMouseOut={(e) => {
                              e.currentTarget.style.borderColor = 'var(--border-color, #d0d7de)';
                              e.currentTarget.style.transform = 'none';
                              e.currentTarget.style.boxShadow = '0 1px 3px rgba(0,0,0,0.04)';
                            }}
                          >
                            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                                <span style={{ fontSize: '1.2rem' }}>{icon}</span>
                                <span style={{
                                  fontWeight: 700,
                                  fontSize: '0.88rem',
                                  color: 'var(--text-primary, #24292f)',
                                  fontFamily: 'monospace',
                                  whiteSpace: 'nowrap',
                                  overflow: 'hidden',
                                  textOverflow: 'ellipsis',
                                  maxWidth: '180px'
                                }}>
                                  {file.name}
                                </span>
                              </div>
                              <span style={{
                                fontSize: '0.72rem',
                                background: 'rgba(9, 105, 218, 0.08)',
                                color: '#0969da',
                                padding: '2px 6px',
                                borderRadius: '4px',
                                fontWeight: 600
                              }}>
                                {formatBytes(file.size_bytes)}
                              </span>
                            </div>

                            <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary, #57606a)', wordBreak: 'break-all' }}>
                              {file.path}
                            </div>

                            <div style={{
                              marginTop: '4px',
                              fontSize: '0.78rem',
                              color: '#0969da',
                              fontWeight: 600,
                              display: 'flex',
                              alignItems: 'center',
                              gap: '4px'
                            }}>
                              ✏️ Nhấn để xem & chỉnh sửa →
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                ) : (
                  /* DELIVERABLES VIEW: CASE 2 - TEXT / MARKDOWN */
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', flex: 1 }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <span style={{ fontSize: '0.82rem', color: 'var(--text-secondary, #57606a)', fontWeight: 600 }}>
                        {isEditingText ? '✏️ Chế độ soạn thảo Markdown:' : '👁️ Bản xem trước Markdown rendered:'}
                      </span>
                      <button
                        type="button"
                        onClick={() => setIsEditingText(!isEditingText)}
                        style={{
                          padding: '4px 10px',
                          borderRadius: '6px',
                          border: '1px solid var(--border-color, #d0d7de)',
                          background: 'var(--bg-color, #ffffff)',
                          color: '#0969da',
                          fontSize: '0.8rem',
                          fontWeight: 600,
                          cursor: 'pointer'
                        }}
                      >
                        {isEditingText ? '👁️ Xem Trước' : '✏️ Chỉnh Sửa Trực Tiếp'}
                      </button>
                    </div>

                    {isEditingText ? (
                      <textarea
                        rows={12}
                        value={refinedContent}
                        onChange={(e) => setRefinedContent(e.target.value)}
                        placeholder="Nhập hoặc chỉnh sửa nội dung kết quả..."
                        style={{
                          width: '100%',
                          padding: '14px',
                          fontFamily: 'ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace',
                          fontSize: '0.88rem',
                          lineHeight: 1.6,
                          background: 'var(--bg-color, #ffffff)',
                          border: '1px solid var(--border-color, #d0d7de)',
                          borderRadius: '10px',
                          color: 'var(--text-primary, #24292f)',
                          resize: 'vertical',
                          outline: 'none',
                          boxSizing: 'border-box'
                        }}
                      />
                    ) : (
                      <div
                        onClick={() => setIsEditingText(true)}
                        title="Nhấp để chuyển sang chế độ chỉnh sửa"
                        style={{
                          minHeight: '200px',
                          maxHeight: '340px',
                          overflowY: 'auto',
                          padding: '16px',
                          background: 'var(--bg-color, #ffffff)',
                          border: '1px solid var(--border-color, #d0d7de)',
                          borderRadius: '10px',
                          cursor: 'text'
                        }}
                      >
                        {refinedContent ? (
                          <div className="markdown-body" style={{ fontSize: '0.88rem', color: 'var(--text-primary, #24292f)', lineHeight: 1.6 }}>
                            <ReactMarkdown
                              remarkPlugins={[remarkGfm, remarkMath]}
                              rehypePlugins={[rehypeKatex]}
                            >
                              {refinedContent}
                            </ReactMarkdown>
                          </div>
                        ) : (
                          <div style={{ color: 'var(--text-secondary, #57606a)', fontStyle: 'italic', fontSize: '0.85rem' }}>
                            Chưa có nội dung văn bản. Nhấp vào đây để soạn thảo...
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                )}

                {/* Hand-off Notes Section */}
                <div style={{
                  background: 'rgba(9, 105, 218, 0.04)',
                  padding: '14px 16px',
                  borderRadius: '10px',
                  border: '1px solid rgba(9, 105, 218, 0.2)',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '8px'
                }}>
                  <label style={{ display: 'block', fontSize: '0.84rem', fontWeight: 700, color: '#0969da' }}>
                    📌 Ghi chú bàn giao (Hand-off Notes cho Agent tiếp theo):
                  </label>
                  <input
                    type="text"
                    value={handOffNotes}
                    onChange={(e) => setHandOffNotes(e.target.value)}
                    placeholder="VD: Đã bổ sung ràng buộc kinh doanh Section 10 và duyệt 8 ADRs, tiến hành code..."
                    style={{
                      width: '100%',
                      padding: '9px 12px',
                      fontSize: '0.88rem',
                      background: 'var(--bg-color, #ffffff)',
                      border: '1px solid var(--border-color, #d0d7de)',
                      borderRadius: '7px',
                      color: 'var(--text-primary, #24292f)',
                      boxSizing: 'border-box'
                    }}
                  />
                </div>

                {statusMsg && (
                  <div style={{
                    fontSize: '0.85rem',
                    padding: '10px 14px',
                    borderRadius: '8px',
                    background: statusMsg.startsWith('✅') ? 'rgba(46, 160, 67, 0.1)' : 'rgba(207, 34, 46, 0.1)',
                    color: statusMsg.startsWith('✅') ? '#2ea043' : '#cf222e',
                    fontWeight: 600
                  }}>
                    {statusMsg}
                  </div>
                )}

                {/* Footer Action Buttons */}
                <div style={{
                  marginTop: 'auto',
                  display: 'flex',
                  gap: '12px',
                  justifyContent: 'flex-end',
                  paddingTop: '12px',
                  borderTop: '1px solid var(--border-color, #d0d7de)'
                }}>
                  <button
                    type="button"
                    onClick={onClose}
                    style={{
                      padding: '10px 18px',
                      borderRadius: '8px',
                      border: '1px solid var(--border-color, #d0d7de)',
                      background: 'transparent',
                      cursor: 'pointer',
                      fontSize: '0.88rem',
                      fontWeight: 600,
                      color: 'var(--text-primary, #24292f)'
                    }}
                  >
                    Đóng
                  </button>

                  {task?.node_type === 'REVIEWER' ? (
                    <>
                      <button
                        onClick={() => handleReview('FAIL')}
                        disabled={isSaving}
                        style={{
                          padding: '10px 20px',
                          background: '#cf222e',
                          color: '#fff',
                          border: 'none',
                          borderRadius: '8px',
                          fontWeight: 600,
                          fontSize: '0.88rem',
                          cursor: isSaving ? 'not-allowed' : 'pointer',
                          display: 'flex',
                          alignItems: 'center',
                          gap: '6px'
                        }}
                      >
                        ❌ FAIL (Yêu cầu làm lại)
                      </button>
                      <button
                        onClick={() => handleReview('PASS')}
                        disabled={isSaving}
                        style={{
                          padding: '10px 22px',
                          background: '#2ea043',
                          color: '#fff',
                          border: 'none',
                          borderRadius: '8px',
                          fontWeight: 600,
                          fontSize: '0.88rem',
                          cursor: isSaving ? 'not-allowed' : 'pointer',
                          display: 'flex',
                          alignItems: 'center',
                          gap: '6px'
                        }}
                      >
                        ✅ PASS (Duyệt kết quả & Tiếp tục)
                      </button>
                    </>
                  ) : (
                    <button
                      onClick={handleHandOff}
                      disabled={isSaving}
                      style={{
                        padding: '10px 26px',
                        background: '#2ea043',
                        color: '#fff',
                        border: 'none',
                        borderRadius: '8px',
                        fontWeight: 600,
                        fontSize: '0.92rem',
                        cursor: isSaving ? 'not-allowed' : 'pointer',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '8px',
                        boxShadow: '0 1px 3px rgba(0,0,0,0.1)'
                      }}
                    >
                      🚀 Lưu & Bàn Giao (Hand-off to Next Agent)
                    </button>
                  )}
                </div>
              </div>
            ) : activeTab === 'activities' ? (
              /* Discussion & Activity Logs Tab */
              <div style={{ display: 'flex', flexDirection: 'column', gap: '14px', flex: 1 }}>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', flex: 1, overflowY: 'auto' }}>
                  {activities.length === 0 ? (
                    <div style={{ textAlign: 'center', padding: '40px', color: 'var(--text-secondary, #57606a)', fontSize: '0.88rem' }}>
                      Chưa có bình luận hay lịch sử phản biện nào.
                    </div>
                  ) : (
                    activities.map((act) => (
                      <div
                        key={act.id}
                        style={{
                          padding: '12px 14px',
                          background: 'var(--bg-color, #ffffff)',
                          border: '1px solid var(--border-color, #d0d7de)',
                          borderRadius: '8px',
                          display: 'flex',
                          flexDirection: 'column',
                          gap: '4px'
                        }}
                      >
                        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.78rem', color: 'var(--text-secondary, #57606a)' }}>
                          <span style={{ fontWeight: 600, color: 'var(--text-primary, #24292f)' }}>{act.author_name}</span>
                          <span>{act.created_at}</span>
                        </div>
                        <div style={{ fontSize: '0.86rem', whiteSpace: 'pre-wrap', color: 'var(--text-primary, #24292f)' }}>{act.content}</div>
                      </div>
                    ))
                  )}
                </div>

                <div style={{ display: 'flex', gap: '8px', paddingTop: '10px', borderTop: '1px solid var(--border-color, #d0d7de)' }}>
                  <input
                    type="text"
                    value={newComment}
                    onChange={(e) => setNewComment(e.target.value)}
                    placeholder="Viết phản hồi hoặc bình luận..."
                    style={{
                      flex: 1,
                      padding: '8px 12px',
                      borderRadius: '7px',
                      border: '1px solid var(--border-color, #d0d7de)',
                      background: 'var(--bg-color, #ffffff)',
                      color: 'var(--text-primary, #24292f)',
                      fontSize: '0.86rem'
                    }}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter') handleAddComment();
                    }}
                  />
                  <button
                    onClick={handleAddComment}
                    style={{
                      padding: '8px 16px',
                      borderRadius: '7px',
                      border: 'none',
                      background: 'var(--accent-color, #0969da)',
                      color: '#ffffff',
                      fontWeight: 600,
                      cursor: 'pointer',
                      fontSize: '0.86rem'
                    }}
                  >
                    Gửi
                  </button>
                </div>
              </div>
            ) : (
              /* Overview & Contracts Tab */
              <div style={{ display: 'flex', flexDirection: 'column', gap: '14px', fontSize: '0.88rem' }}>
                <div style={{ background: 'var(--bg-color, #ffffff)', padding: '16px', borderRadius: '10px', border: '1px solid var(--border-color, #d0d7de)' }}>
                  <h4 style={{ margin: '0 0 10px 0', fontSize: '0.95rem' }}>📌 Thông Tin Quy Trình</h4>
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px', fontSize: '0.84rem' }}>
                    <div><b>Node Type:</b> {task?.node_type || 'WORKER'}</div>
                    <div><b>Assignee:</b> {task?.assignee_id}</div>
                    <div><b>Human Task:</b> {task?.is_human_task ? 'Có (Cần User duyệt)' : 'Không (AI Agent)'}</div>
                    <div><b>Trạng Thái:</b> {task?.status}</div>
                  </div>
                </div>

                <div style={{ background: 'var(--bg-color, #ffffff)', padding: '16px', borderRadius: '10px', border: '1px solid var(--border-color, #d0d7de)' }}>
                  <h4 style={{ margin: '0 0 10px 0', fontSize: '0.95rem' }}>📦 Artifact Contracts</h4>
                  <div style={{ fontSize: '0.84rem', display: 'flex', flexDirection: 'column', gap: '6px' }}>
                    <div><b>Input Artifacts:</b> {task?.input_artifact_path || 'None'}</div>
                    <div><b>Output Artifacts:</b> {task?.output_artifact_path || 'None'}</div>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Full File Editor Modal */}
      {selectedFilePath && (
        <FileViewerModal
          filePath={selectedFilePath}
          content={selectedFileContent}
          loading={fileLoading}
          taskId={taskId || undefined}
          onClose={() => setSelectedFilePath(null)}
          onSaved={(newContent) => {
            setSelectedFileContent(newContent);
            fetchTaskDetails();
          }}
        />
      )}
    </>
  );
}
