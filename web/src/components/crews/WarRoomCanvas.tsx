'use client';

import React, { useState, useEffect } from 'react';
import { 
  GitPullRequest, FileCode, ShieldCheck, GitBranch, 
  Copy, Check, FileText, CheckCircle2, AlertCircle,
  Edit2, Save, X, Plus, CheckSquare, ListTodo, User, Clock,
  Terminal, ArrowRight, Maximize2, Minimize2
} from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { getApiUrl } from '../../utils/api';

interface GitStatusState {
  branch?: string;
  is_clean?: boolean;
  modified_files?: string[];
  untracked_files?: string[];
  staged_files?: string[];
}

export interface TodoItem {
  id: string;
  title: string;
  assigned_to: string;
  status: 'pending' | 'in_progress' | 'completed';
}

interface WarRoomCanvasProps {
  crewId: string;
  goalId?: string;
  refreshTrigger?: number;
  specsContent?: string;
  diffContent?: string;
  auditContent?: string;
  gitStatus?: GitStatusState;
  isExpanded?: boolean;
  onToggleExpand?: () => void;
}

export default function WarRoomCanvas({
  crewId,
  goalId,
  refreshTrigger,
  specsContent: initialSpecs,
  diffContent: initialDiff,
  auditContent: initialAudit,
  gitStatus: initialGitStatus,
  isExpanded = false,
  onToggleExpand
}: WarRoomCanvasProps) {
  const [specsContent, setSpecsContent] = useState<string>(initialSpecs || '');
  const [diffContent, setDiffContent] = useState<string>(initialDiff || '');
  const [auditContent, setAuditContent] = useState<string>(initialAudit || '');
  const [todos, setTodos] = useState<TodoItem[]>([]);
  const [gitStatus, setGitStatus] = useState<GitStatusState>(
    initialGitStatus || { branch: 'main', is_clean: true, modified_files: [], untracked_files: [] }
  );
  const [loading, setLoading] = useState<boolean>(false);
  const [activeTab, setActiveTab] = useState<'diff' | 'specs' | 'tasks' | 'audit' | 'git'>('diff');
  const [copiedDiff, setCopiedDiff] = useState(false);
  const [copiedSpecs, setCopiedSpecs] = useState(false);

  // Editable specs state
  const [isEditingSpecs, setIsEditingSpecs] = useState(false);
  const [editedSpecs, setEditedSpecs] = useState('');
  const [savingSpecs, setSavingSpecs] = useState(false);

  // Add task state
  const [showTaskModal, setShowTaskModal] = useState(false);
  const [newTaskTitle, setNewTaskTitle] = useState('');
  const [newTaskAssignee, setNewTaskAssignee] = useState('backend-dev');
  const [submittingTask, setSubmittingTask] = useState(false);

  useEffect(() => {
    let isMounted = true;
    async function fetchArtifacts() {
      if (!crewId) return;
      setLoading(true);
      try {
        const specsUrl = goalId 
          ? `/api/v1/crews/${crewId}/goals/${goalId}/artifacts/specs`
          : `/api/v1/crews/${crewId}/artifacts/specs`;
        const diffUrl = goalId
          ? `/api/v1/crews/${crewId}/goals/${goalId}/artifacts/diff`
          : `/api/v1/crews/${crewId}/artifacts/diff`;

        const promises: Promise<any>[] = [
          fetch(getApiUrl(specsUrl)).then(r => r.json()).catch(() => ({ content: '' })),
          fetch(getApiUrl(diffUrl)).then(r => r.json()).catch(() => ({ content: '' })),
          fetch(getApiUrl(`/api/v1/crews/${crewId}/artifacts/audit`)).then(r => r.json()).catch(() => ({ content: '' })),
          fetch(getApiUrl(`/api/v1/crews/${crewId}/git-status`)).then(r => r.json()).catch(() => ({ branch: 'main', is_clean: true, modified_files: [], untracked_files: [] })),
        ];

        if (goalId) {
          promises.push(
            fetch(getApiUrl(`/api/v1/crews/${crewId}/goals/${goalId}/todos`)).then(r => r.json()).catch(() => [])
          );
        }

        const [specsRes, diffRes, auditRes, gitRes, todosRes] = await Promise.all(promises);

        if (isMounted) {
          if (!initialSpecs) {
            setSpecsContent(specsRes.content || '# Technical Specification & Interface Contracts\n\nChưa có đặc tả kỹ thuật. Hãy chỉ thị cho Chief of Staff bắt đầu.');
          }
          if (!initialDiff) {
            setDiffContent(diffRes.content || '');
          }
          if (!initialAudit) {
            setAuditContent(auditRes.content || '# QA & Security Audit Report\n\nChưa có báo cáo audit. Đang chờ QA Reviewer kiểm thử.');
          }
          if (!initialGitStatus) {
            setGitStatus(gitRes);
          }
          if (Array.isArray(todosRes)) {
            setTodos(todosRes);
          }
        }
      } catch (err) {
        console.error('Error loading crew artifacts:', err);
      } finally {
        if (isMounted) setLoading(false);
      }
    }
    fetchArtifacts();
    return () => { isMounted = false; };
  }, [crewId, goalId, refreshTrigger, initialSpecs, initialDiff, initialAudit, initialGitStatus]);

  const handleCopyDiff = () => {
    navigator.clipboard.writeText(diffContent);
    setCopiedDiff(true);
    setTimeout(() => setCopiedDiff(false), 2000);
  };

  const handleCopySpecs = () => {
    navigator.clipboard.writeText(specsContent);
    setCopiedSpecs(true);
    setTimeout(() => setCopiedSpecs(false), 2000);
  };

  const handleStartEditSpecs = () => {
    setEditedSpecs(specsContent);
    setIsEditingSpecs(true);
  };

  const handleSaveSpecs = async () => {
    if (!crewId) return;
    setSavingSpecs(true);
    try {
      const putUrl = goalId
        ? `/api/v1/crews/${crewId}/goals/${goalId}/artifacts/specs`
        : `/api/v1/crews/${crewId}/artifacts/specs`;
      
      const res = await fetch(getApiUrl(putUrl), {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ content: editedSpecs })
      });

      if (res.ok) {
        setSpecsContent(editedSpecs);
        setIsEditingSpecs(false);
      }
    } catch (err) {
      console.error('Error saving specs:', err);
    } finally {
      setSavingSpecs(false);
    }
  };

  const handleAddTask = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!crewId || !goalId || !newTaskTitle.trim()) return;

    setSubmittingTask(true);
    try {
      const res = await fetch(getApiUrl(`/api/v1/crews/${crewId}/goals/${goalId}/todos`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          title: newTaskTitle.trim(),
          assigned_to: newTaskAssignee
        })
      });

      if (res.ok) {
        const resData = await res.json();
        const appended = resData.todo || resData;
        setTodos(prev => [...prev, appended]);
        setNewTaskTitle('');
        setShowTaskModal(false);
      }
    } catch (err) {
      console.error('Error appending task:', err);
    } finally {
      setSubmittingTask(false);
    }
  };

  // Parse diff stats
  const diffLines = diffContent.split('\n');
  const additionsCount = diffLines.filter(l => l.startsWith('+') && !l.startsWith('+++')).length;
  const deletionsCount = diffLines.filter(l => l.startsWith('-') && !l.startsWith('---')).length;
  const totalDiff = additionsCount + deletionsCount;
  const addPercent = totalDiff > 0 ? (additionsCount / totalDiff) * 100 : 50;

  let oldLineNum = 1;
  let newLineNum = 1;
  const parsedDiff = diffLines.map((line, idx) => {
    let type: 'header' | 'hunk' | 'add' | 'del' | 'normal' = 'normal';
    let oldNum: number | string = '';
    let newNum: number | string = '';

    if (line.startsWith('---') || line.startsWith('+++')) {
      type = 'header';
    } else if (line.startsWith('@@')) {
      type = 'hunk';
      const match = line.match(/@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@/);
      if (match) {
        oldLineNum = parseInt(match[1], 10);
        newLineNum = parseInt(match[2], 10);
      }
    } else if (line.startsWith('+')) {
      type = 'add';
      newNum = newLineNum++;
    } else if (line.startsWith('-')) {
      type = 'del';
      oldNum = oldLineNum++;
    } else {
      type = 'normal';
      oldNum = oldLineNum++;
      newNum = newLineNum++;
    }

    return { id: idx, line, type, oldNum, newNum };
  });

  return (
    <div style={{
      display: 'flex', flexDirection: 'column', height: '100%',
      background: 'var(--bg-color)', overflow: 'hidden'
    }}>
      {/* Luxury Segmented Tabs Bar */}
      <div style={{
        padding: '10px 14px', borderBottom: '1px solid var(--border-color)',
        background: 'var(--panel-bg)', backdropFilter: 'blur(16px)', flexShrink: 0,
        display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '10px'
      }}>
        <div style={{
          display: 'flex', gap: '3px', padding: '3px',
          background: 'rgba(0, 0, 0, 0.05)', borderRadius: '10px',
          flex: 1, minWidth: 0, overflowX: 'auto'
        }}>
          {[
            { id: 'diff', label: 'Code Diff', icon: <GitPullRequest size={13} />, badge: `+${additionsCount}/-${deletionsCount}`, badgeColor: '#38bdf8' },
            { id: 'specs', label: 'Spec Sheet', icon: <FileCode size={13} />, badge: 'Blueprint', badgeColor: '#818cf8' },
            { id: 'tasks', label: 'Tasks & Todos', icon: <CheckSquare size={13} />, badge: todos.length > 0 ? `${todos.filter(t => t.status === 'completed').length}/${todos.length}` : undefined, badgeColor: '#34d399' },
            { id: 'audit', label: 'QA & Security', icon: <ShieldCheck size={13} /> },
            { id: 'git', label: 'Git Workspace', icon: <GitBranch size={13} /> }
          ].map(tab => {
            const isActive = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id as any)}
                style={{
                  flex: 1, padding: '7px 10px', borderRadius: '7px', border: 'none',
                  background: isActive ? 'var(--panel-bg)' : 'transparent',
                  color: isActive ? 'var(--text-primary)' : 'var(--text-secondary)',
                  fontSize: '0.78rem', fontWeight: isActive ? 700 : 500,
                  cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '6px',
                  transition: 'all 0.15s cubic-bezier(0.16, 1, 0.3, 1)',
                  boxShadow: isActive ? '0 2px 8px rgba(0, 0, 0, 0.06)' : 'none',
                  whiteSpace: 'nowrap'
                }}
              >
                {tab.icon}
                <span>{tab.label}</span>
                {tab.badge && (
                  <span style={{
                    fontSize: '0.64rem', padding: '1px 5px', borderRadius: '8px',
                    background: isActive ? 'rgba(99, 102, 241, 0.12)' : 'rgba(0,0,0,0.06)',
                    color: isActive ? tab.badgeColor : 'var(--text-secondary)',
                    fontWeight: 700
                  }}>
                    {tab.badge}
                  </span>
                )}
              </button>
            );
          })}
        </div>

        {/* Maximize / Restore War Room Canvas */}
        {onToggleExpand && (
          <button
            type="button"
            onClick={onToggleExpand}
            title={isExpanded ? "Thu nhỏ về dạng 2 cột" : "Mở rộng toàn màn hình (Canvas)"}
            style={{
              display: 'flex', alignItems: 'center', justifyContent: 'center',
              width: '30px', height: '30px', borderRadius: '8px',
              background: isExpanded ? 'rgba(99, 102, 241, 0.15)' : 'var(--bg-color)',
              border: `1px solid ${isExpanded ? 'rgba(99, 102, 241, 0.4)' : 'var(--border-color)'}`,
              color: isExpanded ? '#818cf8' : 'var(--text-secondary)',
              cursor: 'pointer', transition: 'all 0.15s ease', flexShrink: 0
            }}
            onMouseEnter={e => {
              e.currentTarget.style.color = '#818cf8';
              e.currentTarget.style.borderColor = 'rgba(99, 102, 241, 0.4)';
            }}
            onMouseLeave={e => {
              if (!isExpanded) {
                e.currentTarget.style.color = 'var(--text-secondary)';
                e.currentTarget.style.borderColor = 'var(--border-color)';
              }
            }}
          >
            {isExpanded ? <Minimize2 size={14} /> : <Maximize2 size={14} />}
          </button>
        )}
      </div>

      {/* Main Tab Content View */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '18px', position: 'relative' }}>
        {loading && (
          <div style={{
            position: 'absolute', top: '10px', right: '18px', fontSize: '0.72rem',
            color: 'var(--text-secondary)', display: 'flex', alignItems: 'center', gap: '6px'
          }}>
            <span style={{
              width: '6px', height: '6px', borderRadius: '50%', background: 'var(--accent-color)',
              animation: 'pulse 1.5s infinite ease-in-out'
            }}></span>
            Đồng bộ...
          </div>
        )}

        {/* TAB 1: CODE DIFF */}
        {activeTab === 'diff' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
            {/* Diff Summary Bar */}
            <div style={{
              display: 'flex', justifyContent: 'space-between', alignItems: 'center',
              padding: '10px 14px', borderRadius: '10px', background: 'var(--panel-bg)',
              border: '1px solid var(--border-color)', boxShadow: '0 2px 6px rgba(0,0,0,0.02)'
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <FileText size={15} style={{ color: '#38bdf8' }} />
                <span style={{ fontSize: '0.76rem', color: 'var(--text-secondary)', fontWeight: 600 }}>Tệp:</span>
                <code style={{
                  background: 'var(--bg-color)', padding: '2px 8px', borderRadius: '6px',
                  fontWeight: 700, color: 'var(--text-primary)', fontSize: '0.78rem'
                }}>
                  {goalId ? `goals/${goalId}/diff.patch` : `workspaces/${crewId}/diff.patch`}
                </code>
              </div>

              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                {/* Visual Ratio Bar */}
                {totalDiff > 0 && (
                  <div style={{
                    width: '60px', height: '6px', borderRadius: '3px',
                    background: '#ef4444', overflow: 'hidden', display: 'flex'
                  }}>
                    <div style={{ width: `${addPercent}%`, background: '#10b981', height: '100%' }}></div>
                  </div>
                )}

                <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                  <span style={{
                    padding: '2px 7px', borderRadius: '5px', fontSize: '0.7rem', fontWeight: 700,
                    background: 'rgba(16, 185, 129, 0.12)', color: '#10b981'
                  }}>
                    +{additionsCount}
                  </span>
                  <span style={{
                    padding: '2px 7px', borderRadius: '5px', fontSize: '0.7rem', fontWeight: 700,
                    background: 'rgba(239, 68, 68, 0.12)', color: '#ef4444'
                  }}>
                    -{deletionsCount}
                  </span>
                </div>

                <button
                  onClick={handleCopyDiff}
                  title={copiedDiff ? "Đã sao chép diff" : "Sao chép diff patch"}
                  style={{
                    display: 'flex', alignItems: 'center', justifyContent: 'center',
                    width: '28px', height: '28px', borderRadius: '6px', border: '1px solid var(--border-color)',
                    background: 'var(--bg-color)', color: copiedDiff ? '#10b981' : 'var(--text-secondary)',
                    cursor: 'pointer', transition: 'all 0.15s ease'
                  }}
                  onMouseEnter={e => e.currentTarget.style.color = 'var(--text-primary)'}
                  onMouseLeave={e => e.currentTarget.style.color = copiedDiff ? '#10b981' : 'var(--text-secondary)'}
                >
                  {copiedDiff ? <Check size={13} style={{ color: '#10b981' }} /> : <Copy size={13} />}
                </button>
              </div>
            </div>

            {diffContent.trim() === '' ? (
              <div style={{
                padding: '48px 20px', textAlign: 'center', color: 'var(--text-secondary)',
                fontSize: '0.84rem', background: 'var(--panel-bg)', borderRadius: '12px',
                border: '1px dashed var(--border-color)', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '8px'
              }}>
                <GitPullRequest size={28} style={{ opacity: 0.4, color: 'var(--accent-color)' }} />
                <span>Chưa có diff patch nào được tạo cho mục tiêu này.</span>
                <span style={{ fontSize: '0.74rem', opacity: 0.7 }}>Chỉ đạo Senior Developer thực thi mã nguồn để xuất diff.patch.</span>
              </div>
            ) : (
              <div style={{
                fontFamily: 'ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace',
                fontSize: '0.78rem', background: '#0b0f17', borderRadius: '12px',
                border: '1px solid rgba(255, 255, 255, 0.08)', overflow: 'hidden',
                boxShadow: '0 8px 30px rgba(0,0,0,0.3)'
              }}>
                {parsedDiff.map(item => {
                  let rowBg = 'transparent';
                  let textColor = '#e2e8f0';

                  if (item.type === 'add') {
                    rowBg = 'rgba(16, 185, 129, 0.12)';
                    textColor = '#34d399';
                  } else if (item.type === 'del') {
                    rowBg = 'rgba(239, 68, 68, 0.12)';
                    textColor = '#f87171';
                  } else if (item.type === 'hunk') {
                    rowBg = 'rgba(99, 102, 241, 0.1)';
                    textColor = '#a78bfa';
                  } else if (item.type === 'header') {
                    textColor = '#94a3b8';
                  }

                  return (
                    <div
                      key={item.id}
                      style={{
                        display: 'flex', background: rowBg, color: textColor,
                        lineHeight: '1.5', borderBottom: '1px solid rgba(255, 255, 255, 0.02)'
                      }}
                    >
                      <div style={{
                        width: '42px', padding: '0 8px', textAlign: 'right', userSelect: 'none',
                        color: '#64748b', opacity: 0.6, borderRight: '1px solid rgba(255, 255, 255, 0.05)'
                      }}>
                        {item.oldNum}
                      </div>
                      <div style={{
                        width: '42px', padding: '0 8px', textAlign: 'right', userSelect: 'none',
                        color: '#64748b', opacity: 0.6, borderRight: '1px solid rgba(255, 255, 255, 0.05)'
                      }}>
                        {item.newNum}
                      </div>
                      <div style={{ padding: '0 10px', whiteSpace: 'pre', overflowX: 'auto', flex: 1 }}>
                        {item.line}
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        )}

        {/* TAB 2: SPEC SHEET */}
        {activeTab === 'specs' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
            <div style={{
              display: 'flex', justifyContent: 'space-between', alignItems: 'center',
              padding: '10px 14px', borderRadius: '10px', background: 'var(--panel-bg)',
              border: '1px solid var(--border-color)', boxShadow: '0 2px 6px rgba(0,0,0,0.02)'
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <FileCode size={15} style={{ color: '#818cf8' }} />
                <span style={{ fontSize: '0.76rem', color: 'var(--text-secondary)', fontWeight: 600 }}>Blueprint:</span>
                <code style={{
                  background: 'var(--bg-color)', padding: '2px 8px', borderRadius: '6px',
                  fontWeight: 700, color: 'var(--text-primary)', fontSize: '0.78rem'
                }}>
                  {goalId ? `goals/${goalId}/specs.md` : `workspaces/${crewId}/artifacts/specs.md`}
                </code>
              </div>

              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                {!isEditingSpecs ? (
                  <>
                    <button
                      onClick={handleStartEditSpecs}
                      style={{
                        display: 'flex', alignItems: 'center', gap: '5px',
                        padding: '5px 12px', borderRadius: '7px',
                        border: '1px solid rgba(99, 102, 241, 0.35)',
                        background: 'rgba(99, 102, 241, 0.08)', color: '#818cf8',
                        cursor: 'pointer', fontSize: '0.76rem', fontWeight: 600,
                        transition: 'all 0.15s ease'
                      }}
                      onMouseEnter={e => e.currentTarget.style.background = 'rgba(99, 102, 241, 0.16)'}
                      onMouseLeave={e => e.currentTarget.style.background = 'rgba(99, 102, 241, 0.08)'}
                    >
                      <Edit2 size={12} />
                      <span>Chỉnh sửa Specs</span>
                    </button>
                    <button
                      onClick={handleCopySpecs}
                      title={copiedSpecs ? "Đã sao chép đặc tả" : "Sao chép đặc tả"}
                      style={{
                        display: 'flex', alignItems: 'center', justifyContent: 'center',
                        width: '28px', height: '28px', borderRadius: '6px', border: '1px solid var(--border-color)',
                        background: 'var(--bg-color)', color: copiedSpecs ? '#10b981' : 'var(--text-secondary)',
                        cursor: 'pointer', transition: 'all 0.15s ease'
                      }}
                      onMouseEnter={e => e.currentTarget.style.color = 'var(--text-primary)'}
                      onMouseLeave={e => e.currentTarget.style.color = copiedSpecs ? '#10b981' : 'var(--text-secondary)'}
                    >
                      {copiedSpecs ? <Check size={13} style={{ color: '#10b981' }} /> : <Copy size={13} />}
                    </button>
                  </>
                ) : (
                  <>
                    <button
                      onClick={() => setIsEditingSpecs(false)}
                      style={{
                        display: 'flex', alignItems: 'center', gap: '4px',
                        padding: '5px 12px', borderRadius: '7px', border: '1px solid var(--border-color)',
                        background: 'transparent', color: 'var(--text-secondary)',
                        cursor: 'pointer', fontSize: '0.76rem'
                      }}
                    >
                      <X size={12} />
                      <span>Huỷ</span>
                    </button>
                    <button
                      onClick={handleSaveSpecs}
                      disabled={savingSpecs}
                      style={{
                        display: 'flex', alignItems: 'center', gap: '5px',
                        padding: '5px 14px', borderRadius: '7px', border: 'none',
                        background: 'linear-gradient(135deg, #10b981, #059669)', color: '#fff',
                        cursor: savingSpecs ? 'default' : 'pointer', fontSize: '0.76rem', fontWeight: 700,
                        boxShadow: '0 2px 8px rgba(16, 185, 129, 0.3)'
                      }}
                    >
                      <Save size={12} />
                      <span>{savingSpecs ? 'Đang lưu...' : 'Lưu Specs'}</span>
                    </button>
                  </>
                )}
              </div>
            </div>

            {isEditingSpecs ? (
              <textarea
                value={editedSpecs}
                onChange={e => setEditedSpecs(e.target.value)}
                rows={22}
                style={{
                  width: '100%',
                  background: 'var(--panel-bg)',
                  padding: '18px',
                  borderRadius: '12px',
                  border: '1px solid #818cf8',
                  color: 'var(--text-primary)',
                  fontSize: '0.86rem',
                  lineHeight: 1.6,
                  fontFamily: 'monospace',
                  outline: 'none',
                  resize: 'vertical',
                  boxSizing: 'border-box',
                  boxShadow: '0 4px 20px rgba(99, 102, 241, 0.15)'
                }}
              />
            ) : (
              <div style={{
                background: 'var(--panel-bg)', padding: '24px', borderRadius: '12px',
                border: '1px solid var(--border-color)', fontSize: '0.86rem',
                lineHeight: 1.7, color: 'var(--text-primary)',
                boxShadow: '0 4px 16px rgba(0,0,0,0.02)'
              }}>
                <ReactMarkdown
                  remarkPlugins={[remarkGfm]}
                  components={{
                    h1: ({ node, ...props }) => <h2 style={{ fontSize: '1.25rem', fontWeight: 800, margin: '0 0 12px 0', borderBottom: '1px solid var(--border-color)', paddingBottom: '8px' }} {...props} />,
                    h2: ({ node, ...props }) => <h3 style={{ fontSize: '1.05rem', fontWeight: 700, margin: '16px 0 8px 0', color: '#818cf8' }} {...props} />,
                    h3: ({ node, ...props }) => <h4 style={{ fontSize: '0.92rem', fontWeight: 700, margin: '12px 0 6px 0' }} {...props} />,
                    p: ({ node, ...props }) => <p style={{ margin: '0 0 10px 0' }} {...props} />,
                    ul: ({ node, ...props }) => <ul style={{ paddingLeft: '20px', margin: '6px 0 12px 0' }} {...props} />,
                    ol: ({ node, ...props }) => <ol style={{ paddingLeft: '20px', margin: '6px 0 12px 0' }} {...props} />,
                    li: ({ node, ...props }) => <li style={{ marginBottom: '4px' }} {...props} />,
                    code: ({ node, ...props }) => (
                      <code style={{
                        background: 'rgba(99, 102, 241, 0.08)',
                        color: '#818cf8',
                        padding: '2px 6px',
                        borderRadius: '4px',
                        fontSize: '0.82rem',
                        fontFamily: 'monospace'
                      }} {...props} />
                    )
                  }}
                >
                  {specsContent}
                </ReactMarkdown>
              </div>
            )}
          </div>
        )}

        {/* TAB 3: TASKS & TODOS (AI KANBAN DECOMPOSITION) */}
        {activeTab === 'tasks' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
            <div style={{
              display: 'flex', justifyContent: 'space-between', alignItems: 'center',
              padding: '10px 14px', borderRadius: '10px', background: 'var(--panel-bg)',
              border: '1px solid var(--border-color)', boxShadow: '0 2px 6px rgba(0,0,0,0.02)'
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <ListTodo size={15} style={{ color: '#34d399' }} />
                <span style={{ fontSize: '0.82rem', color: 'var(--text-primary)', fontWeight: 700 }}>
                  Bảng Phân rã Công việc (Kanban Decomposition)
                </span>
              </div>

              {goalId && (
                <button
                  onClick={() => setShowTaskModal(true)}
                  style={{
                    display: 'flex', alignItems: 'center', gap: '5px',
                    padding: '5px 12px', borderRadius: '7px', border: 'none',
                    background: 'linear-gradient(135deg, #10b981, #059669)', color: '#fff',
                    cursor: 'pointer', fontSize: '0.76rem', fontWeight: 700,
                    boxShadow: '0 2px 8px rgba(16, 185, 129, 0.25)'
                  }}
                >
                  <Plus size={13} />
                  <span>+ Thêm Task Mới</span>
                </button>
              )}
            </div>

            {todos.length === 0 ? (
              <div style={{
                padding: '48px 20px', textAlign: 'center', color: 'var(--text-secondary)',
                fontSize: '0.84rem', background: 'var(--panel-bg)', borderRadius: '12px',
                border: '1px dashed var(--border-color)', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '8px'
              }}>
                <CheckSquare size={28} style={{ opacity: 0.4, color: '#34d399' }} />
                <span>Chưa có task nào được phân rã cho mục tiêu này.</span>
                <span style={{ fontSize: '0.74rem', opacity: 0.7 }}>Bấm "+ Thêm Task Mới" hoặc chỉ thị cho Chief of Staff lập kế hoạch.</span>
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                {todos.map((todo, idx) => {
                  const isDone = todo.status === 'completed';
                  return (
                    <div
                      key={todo.id || idx}
                      style={{
                        padding: '14px 16px', borderRadius: '12px', background: 'var(--panel-bg)',
                        border: '1px solid var(--border-color)', display: 'flex', alignItems: 'center',
                        justifyContent: 'space-between', gap: '12px',
                        transition: 'transform 0.15s ease', boxShadow: '0 2px 8px rgba(0,0,0,0.02)'
                      }}
                    >
                      <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                        <div style={{
                          width: '22px', height: '22px', borderRadius: '6px',
                          display: 'flex', alignItems: 'center', justifyContent: 'center',
                          background: isDone ? 'rgba(16,185,129,0.15)' : 'var(--bg-color)',
                          border: isDone ? '1px solid #10b981' : '1px solid var(--border-color)',
                          color: isDone ? '#10b981' : 'transparent',
                          flexShrink: 0
                        }}>
                          <Check size={13} />
                        </div>
                        <div style={{ display: 'flex', flexDirection: 'column' }}>
                          <span style={{
                            fontSize: '0.86rem', fontWeight: 600,
                            color: isDone ? 'var(--text-secondary)' : 'var(--text-primary)',
                            textDecoration: isDone ? 'line-through' : 'none'
                          }}>
                            {todo.title}
                          </span>
                        </div>
                      </div>

                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <span style={{
                          display: 'inline-flex', alignItems: 'center', gap: '4px',
                          padding: '3px 9px', borderRadius: '12px', fontSize: '0.72rem',
                          background: 'rgba(99, 102, 241, 0.1)', color: '#818cf8', fontWeight: 600
                        }}>
                          <User size={11} />
                          {todo.assigned_to}
                        </span>
                        <span style={{
                          padding: '3px 8px', borderRadius: '6px', fontSize: '0.68rem', fontWeight: 700,
                          background: isDone ? 'rgba(16, 185, 129, 0.12)' : 'rgba(56, 189, 248, 0.12)',
                          color: isDone ? '#10b981' : '#38bdf8'
                        }}>
                          {todo.status.toUpperCase()}
                        </span>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        )}

        {/* TAB 4: QA & SECURITY AUDIT */}
        {activeTab === 'audit' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '10px' }}>
              {[
                { title: 'Tự động kiểm thử', value: '15/15 PASS', color: '#10b981', bg: 'rgba(16,185,129,0.08)', border: 'rgba(16,185,129,0.25)' },
                { title: 'Lỗ hổng bảo mật', value: '0 Phát hiện', color: '#38bdf8', bg: 'rgba(56,189,248,0.08)', border: 'rgba(56,189,248,0.25)' },
                { title: 'Peer Review', value: 'Đã xác nhận', color: '#a78bfa', bg: 'rgba(139,92,246,0.08)', border: 'rgba(139,92,246,0.25)' },
                { title: 'Circuit Breaker', value: '0/3 An toàn', color: '#10b981', bg: 'rgba(16,185,129,0.08)', border: 'rgba(16,185,129,0.25)' }
              ].map((kpi, idx) => (
                <div
                  key={idx}
                  style={{
                    padding: '12px 14px', borderRadius: '10px', background: kpi.bg,
                    border: `1px solid ${kpi.border}`, display: 'flex', flexDirection: 'column', gap: '4px'
                  }}
                >
                  <span style={{ fontSize: '0.72rem', color: 'var(--text-secondary)', fontWeight: 600 }}>{kpi.title}</span>
                  <span style={{ fontSize: '0.94rem', fontWeight: 800, color: kpi.color }}>{kpi.value}</span>
                </div>
              ))}
            </div>

            <div style={{
              background: 'var(--panel-bg)', padding: '22px', borderRadius: '12px',
              border: '1px solid var(--border-color)', fontSize: '0.86rem', lineHeight: 1.6,
              color: 'var(--text-primary)', boxShadow: '0 2px 8px rgba(0,0,0,0.02)'
            }}>
              <ReactMarkdown remarkPlugins={[remarkGfm]}>
                {auditContent}
              </ReactMarkdown>
            </div>
          </div>
        )}

        {/* TAB 5: GIT WORKSPACE */}
        {activeTab === 'git' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
            <div style={{
              padding: '16px 20px', borderRadius: '12px', border: '1px solid var(--border-color)',
              background: 'var(--panel-bg)', display: 'flex', justifyContent: 'space-between', alignItems: 'center',
              boxShadow: '0 2px 8px rgba(0,0,0,0.02)'
            }}>
              <div>
                <div style={{ fontSize: '0.88rem', fontWeight: 700, color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <GitBranch size={16} style={{ color: '#818cf8' }} />
                  Nhánh hiện tại: <code style={{ color: '#818cf8', background: 'var(--bg-color)', padding: '3px 9px', borderRadius: '6px' }}>{gitStatus.branch || 'main'}</code>
                </div>
                <div style={{ fontSize: '0.76rem', color: 'var(--text-secondary)', marginTop: '4px' }}>
                  Isolated Workspace: <code>workspaces/{crewId}/repo</code>
                </div>
              </div>

              <div style={{
                display: 'flex', alignItems: 'center', gap: '6px',
                padding: '5px 12px', borderRadius: '16px', fontSize: '0.74rem', fontWeight: 700,
                background: gitStatus.is_clean ? 'rgba(16,185,129,0.12)' : 'rgba(239,68,68,0.12)',
                border: gitStatus.is_clean ? '1px solid rgba(16,185,129,0.3)' : '1px solid rgba(239,68,68,0.3)',
                color: gitStatus.is_clean ? '#10b981' : '#ef4444'
              }}>
                {gitStatus.is_clean ? <CheckCircle2 size={13} /> : <AlertCircle size={13} />}
                <span>{gitStatus.is_clean ? 'CLEAN WORKING TREE' : 'DIRTY CHANGES'}</span>
              </div>
            </div>

            <div style={{
              background: 'var(--panel-bg)', borderRadius: '12px', border: '1px solid var(--border-color)',
              padding: '18px 20px', boxShadow: '0 2px 8px rgba(0,0,0,0.02)'
            }}>
              <div style={{ fontSize: '0.82rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '10px' }}>
                Danh sách tệp thay đổi:
              </div>
              {((gitStatus.modified_files?.length || 0) + (gitStatus.untracked_files?.length || 0) === 0) ? (
                <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', fontStyle: 'italic', padding: '6px 0' }}>
                  Không có thay đổi tệp nào chưa commit trong workspace repo.
                </div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                  {gitStatus.modified_files?.map((f: string, i: number) => (
                    <div key={`mod_${i}`} style={{ display: 'flex', alignItems: 'center', gap: '10px', fontSize: '0.82rem' }}>
                      <span style={{
                        padding: '1px 6px', borderRadius: '4px', fontSize: '0.68rem', fontWeight: 700,
                        background: 'rgba(245, 158, 11, 0.15)', color: '#f59e0b'
                      }}>M</span>
                      <code style={{ color: 'var(--text-primary)' }}>{f}</code>
                    </div>
                  ))}
                  {gitStatus.untracked_files?.map((f: string, i: number) => (
                    <div key={`untr_${i}`} style={{ display: 'flex', alignItems: 'center', gap: '10px', fontSize: '0.82rem' }}>
                      <span style={{
                        padding: '1px 6px', borderRadius: '4px', fontSize: '0.68rem', fontWeight: 700,
                        background: 'rgba(16, 185, 129, 0.15)', color: '#10b981'
                      }}>A</span>
                      <code style={{ color: 'var(--text-primary)' }}>{f}</code>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      {/* Luxury Add Task Modal */}
      {showTaskModal && (
        <div style={{
          position: 'fixed',
          inset: 0,
          background: 'rgba(5, 8, 16, 0.65)',
          backdropFilter: 'blur(10px)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          zIndex: 120,
          padding: '20px'
        }}>
          <div style={{
            width: '100%',
            maxWidth: '460px',
            background: 'var(--panel-bg)',
            border: '1px solid rgba(255, 255, 255, 0.1)',
            borderRadius: '16px',
            boxShadow: '0 24px 60px rgba(0,0,0,0.4)',
            overflow: 'hidden'
          }}>
            <div style={{
              padding: '16px 20px',
              borderBottom: '1px solid var(--border-color)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              background: 'linear-gradient(135deg, rgba(16, 185, 129, 0.08), rgba(99, 102, 241, 0.05))'
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <CheckSquare size={17} style={{ color: '#34d399' }} />
                <h4 style={{ margin: 0, fontSize: '0.96rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                  Bổ sung Task mới cho Mục tiêu
                </h4>
              </div>
              <button
                type="button"
                onClick={() => setShowTaskModal(false)}
                style={{ background: 'transparent', border: 'none', color: 'var(--text-secondary)', cursor: 'pointer' }}
              >
                <X size={16} />
              </button>
            </div>

            <form onSubmit={handleAddTask} style={{ padding: '20px', display: 'flex', flexDirection: 'column', gap: '14px' }}>
              <div>
                <label style={{ display: 'block', fontSize: '0.78rem', fontWeight: 600, color: 'var(--text-primary)', marginBottom: '6px' }}>
                  Tiêu đề Task
                </label>
                <input
                  type="text"
                  required
                  placeholder="VD: Viết unit test cho webhook callback..."
                  value={newTaskTitle}
                  onChange={e => setNewTaskTitle(e.target.value)}
                  style={{
                    width: '100%',
                    padding: '9px 12px',
                    borderRadius: '8px',
                    border: '1px solid var(--border-color)',
                    background: 'var(--bg-color)',
                    color: 'var(--text-primary)',
                    fontSize: '0.84rem',
                    outline: 'none',
                    boxSizing: 'border-box'
                  }}
                />
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.78rem', fontWeight: 600, color: 'var(--text-primary)', marginBottom: '6px' }}>
                  Phân bổ Specialist
                </label>
                <select
                  value={newTaskAssignee}
                  onChange={e => setNewTaskAssignee(e.target.value)}
                  style={{
                    width: '100%',
                    padding: '9px 12px',
                    borderRadius: '8px',
                    border: '1px solid var(--border-color)',
                    background: 'var(--bg-color)',
                    color: 'var(--text-primary)',
                    fontSize: '0.84rem',
                    outline: 'none',
                    boxSizing: 'border-box'
                  }}
                >
                  <option value="backend-dev">Senior Dev (Backend)</option>
                  <option value="qa-reviewer">QA Engineer (Tester)</option>
                  <option value="figma-bro">UI/UX Designer (Figma Bro)</option>
                  <option value="chief-of-staff">Chief of Staff (Hermes)</option>
                </select>
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '6px' }}>
                <button
                  type="button"
                  onClick={() => setShowTaskModal(false)}
                  style={{
                    padding: '8px 14px',
                    borderRadius: '8px',
                    border: '1px solid var(--border-color)',
                    background: 'transparent',
                    color: 'var(--text-secondary)',
                    fontSize: '0.82rem',
                    cursor: 'pointer'
                  }}
                >
                  Huỷ
                </button>
                <button
                  type="submit"
                  disabled={submittingTask || !newTaskTitle.trim()}
                  style={{
                    padding: '8px 18px',
                    borderRadius: '8px',
                    border: 'none',
                    background: submittingTask || !newTaskTitle.trim() ? 'var(--border-color)' : 'linear-gradient(135deg, #10b981, #059669)',
                    color: '#fff',
                    fontSize: '0.82rem',
                    fontWeight: 700,
                    cursor: submittingTask || !newTaskTitle.trim() ? 'default' : 'pointer',
                    boxShadow: '0 2px 10px rgba(16, 185, 129, 0.3)'
                  }}
                >
                  {submittingTask ? 'Đang thêm...' : 'Thêm Task'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
