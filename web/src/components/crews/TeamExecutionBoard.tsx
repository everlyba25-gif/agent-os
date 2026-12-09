'use client';

import React, { useState, useEffect, useCallback, useMemo } from 'react';
import { 
  CheckCircle2, Clock, AlertTriangle, Play, Check, X, Plus, 
  FileCode, FileText, Bot, RefreshCw, Sparkles,
  Layers, Lock, Eye, ArrowRight, ShieldCheck, Database, Target, Globe
} from 'lucide-react';
import { getApiUrl } from '../../utils/api';
import { CrewGoal } from './GoalSelector';

export interface KanbanGoalTask {
  id: number;
  title: string;
  description?: string;
  status: 'todo' | 'in_progress' | 'review' | 'done' | 'blocked';
  priority?: string;
  assigned_agent?: string;
  assignee?: string;
  reviewer_id?: string;
  node_type?: string;
  goal_id?: string;
  goal_title?: string;
  output_artifact_path?: string;
  input_artifact_paths?: string | string[];
  blocked_by_task_ids?: number[];
  order_index?: number;
  result?: string;
  created_at?: string;
}

interface TeamExecutionBoardProps {
  crewId: string;
  activeGoalId: string;
  goals: CrewGoal[];
  crewMembers: any[];
  onSelectGoal: (goalId: string) => void;
  onOpenCreateGoal: () => void;
  domainType?: string;
}

const ROLE_COLORS: Record<string, { bg: string; text: string; label: string }> = {
  senior_developer: { bg: '#e0f2fe', text: '#0369a1', label: 'DEV' },
  qa_security_reviewer: { bg: '#dcfce7', text: '#15803d', label: 'QA' },
  tech_lead: { bg: '#ede9fe', text: '#6d28d9', label: 'ARCH' },
  technical_writer: { bg: '#fef3c7', text: '#b45309', label: 'DOC' },
  figma_bro: { bg: '#ffe4e6', text: '#be123c', label: 'UI' },
  emp_accountant_reviewer: { bg: '#dcfce7', text: '#15803d', label: 'FIN' },
  emp_cv_screener: { bg: '#f3e8ff', text: '#7e22ce', label: 'HR' },
  emp_talent_evaluator: { bg: '#e0e7ff', text: '#3730a3', label: 'EVAL' },
  emp_hr_manager: { bg: '#fae8ff', text: '#86198f', label: 'HR-LEAD' },
  emp_prospector_bot: { bg: '#e0f2fe', text: '#0284c7', label: 'SALES' },
  emp_sales_director: { bg: '#fee2e2', text: '#991b1b', label: 'SALE-LEAD' },
  emp_lead_author: { bg: '#fce7f3', text: '#9d174d', label: 'AUTH' },
  emp_book_critic: { bg: '#fef9c3', text: '#854d0e', label: 'EDIT' },
};

export default function TeamExecutionBoard({
  crewId,
  activeGoalId,
  goals,
  crewMembers,
  onSelectGoal,
  onOpenCreateGoal,
  domainType = 'SOFTWARE_ENGINEERING'
}: TeamExecutionBoardProps) {
  // Goal filter: 'all' for Macro view, or a specific goalId for Micro view
  const [selectedGoalFilter, setSelectedGoalFilter] = useState<string>(activeGoalId || 'all');
  const [tasks, setTasks] = useState<KanbanGoalTask[]>([]);
  const [loading, setLoading] = useState(false);
  const [decomposing, setDecomposing] = useState(false);
  const [feedbackMessage, setFeedbackMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null);
  const [previewArtifact, setPreviewArtifact] = useState<{ path: string; name: string } | null>(null);
  const [previewContent, setPreviewContent] = useState<string>('');
  const [loadingPreview, setLoadingPreview] = useState(false);

  // Quick Task Modal
  const [showQuickCreate, setShowQuickCreate] = useState(false);
  const [quickTitle, setQuickTitle] = useState('');
  const [quickDesc, setQuickDesc] = useState('');
  const [quickAgent, setQuickAgent] = useState('senior_developer');
  const [quickTargetGoalId, setQuickTargetGoalId] = useState<string>('');
  const [isSubmittingTask, setIsSubmittingTask] = useState(false);

  // Synchronize internal filter when parent changes activeGoalId
  useEffect(() => {
    if (activeGoalId && activeGoalId !== selectedGoalFilter) {
      setSelectedGoalFilter(activeGoalId);
    }
  }, [activeGoalId]);

  const activeGoal = useMemo(() => {
    return goals.find(g => g.id === selectedGoalFilter);
  }, [goals, selectedGoalFilter]);

  const isMacroView = selectedGoalFilter === 'all';

  // Fetch tasks for current view mode (Macro vs Micro)
  const fetchTasks = useCallback(async () => {
    if (!crewId) {
      setTasks([]);
      return;
    }
    setLoading(true);
    try {
      const endpoint = isMacroView 
        ? `/api/v1/crews/${crewId}/tasks`
        : `/api/v1/crews/${crewId}/goals/${selectedGoalFilter}/tasks`;
      
      const res = await fetch(getApiUrl(endpoint));
      if (res.ok) {
        const data = await res.json();
        setTasks(data.tasks || []);
      } else {
        console.error('Fetch tasks returned non-ok status:', res.status);
      }
    } catch (err) {
      console.error('Failed to fetch crew tasks:', err);
    } finally {
      setLoading(false);
    }
  }, [crewId, selectedGoalFilter, isMacroView]);

  useEffect(() => {
    fetchTasks();
  }, [fetchTasks]);

  // Auto-refresh when tasks are in progress
  useEffect(() => {
    const hasRunningTask = tasks.some(t => t.status === 'in_progress');
    if (!hasRunningTask) return;

    const interval = setInterval(() => {
      fetchTasks();
    }, 2500);

    return () => clearInterval(interval);
  }, [tasks, fetchTasks]);

  // AI Autonomous Execution (Kickoff / Resume Goal)
  const handleExecuteGoal = async (targetGoalId?: string) => {
    let goalToExecute = targetGoalId;
    if (!goalToExecute) {
      if (selectedGoalFilter !== 'all') {
        goalToExecute = selectedGoalFilter;
      } else if (goals.length === 1) {
        goalToExecute = goals[0]?.id;
      }
    }

    if (!crewId) return;

    if (!goalToExecute) {
      if (goals.length === 0) {
        setFeedbackMessage({
          type: 'error',
          text: 'Chưa có mục tiêu nào. Vui lòng nhấn nút "+ Mục tiêu" ở panel bên trái để tạo mục tiêu trước khi thực thi.'
        });
      } else {
        setFeedbackMessage({
          type: 'error',
          text: 'Bạn đang xem "Tất cả mục tiêu". Vui lòng chọn một mục tiêu cụ thể ở danh sách bên trái để Chief of Staff kích hoạt thực thi.'
        });
      }
      return;
    }

    if (decomposing) return;

    setDecomposing(true);
    setFeedbackMessage(null);
    try {
      const res = await fetch(getApiUrl(`/api/v1/crews/${crewId}/goals/${goalToExecute}/execute`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({})
      });

      if (res.ok) {
        if (selectedGoalFilter === 'all') {
          handleGoalFilterChange(goalToExecute);
        }
        setFeedbackMessage({
          type: 'success',
          text: `🚀 Chief of Staff đã kích hoạt thực thi tự hành! Các Bot chuyên gia đang thực hiện tác vụ và tạo sản phẩm thật vào Sandbox.`
        });
        await fetchTasks();
      } else {
        const errData = await res.json().catch(() => ({ detail: 'Lỗi không xác định từ máy chủ' }));
        setFeedbackMessage({
          type: 'error',
          text: `Lỗi kích hoạt: ${errData.detail || 'Không thể thực thi mục tiêu'}`
        });
      }
    } catch (err: any) {
      console.error('Execute failed:', err);
      setFeedbackMessage({
        type: 'error',
        text: `Lỗi kết nối khi kích hoạt: ${err.message || err}`
      });
    } finally {
      setDecomposing(false);
    }
  };

  // Run a single task
  const handleRunTask = async (taskId: number) => {
    try {
      const res = await fetch(getApiUrl(`/api/v1/crews/${crewId}/tasks/${taskId}/run`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' }
      });
      if (res.ok) {
        await fetchTasks();
      }
    } catch (err) {
      console.error('Run task failed:', err);
    }
  };

  // State Transitions
  const handleTransition = async (taskId: number, newStatus: string, isHighRisk = false) => {
    try {
      const res = await fetch(getApiUrl(`/api/v1/crews/${crewId}/tasks/${taskId}/transition`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ new_status: newStatus, is_high_risk: isHighRisk })
      });
      if (res.ok) {
        await fetchTasks();
      }
    } catch (err) {
      console.error('Transition failed:', err);
    }
  };

  // Approve Review Task
  const handleApprove = async (taskId: number) => {
    try {
      const res = await fetch(getApiUrl(`/api/v1/crews/${crewId}/tasks/${taskId}/approve`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ comment: 'Approved by user on Execution Board' })
      });
      if (res.ok) {
        setFeedbackMessage({ type: 'success', text: `✓ Đã phê duyệt Task #${taskId}. Hệ thống tự động mở khóa các tác vụ tiếp theo.` });
        await fetchTasks();
      }
    } catch (err) {
      console.error('Approve failed:', err);
    }
  };

  // Create Quick Task
  const handleCreateQuickTask = async (e: React.FormEvent) => {
    e.preventDefault();
    const effectiveGoalId = quickTargetGoalId || (selectedGoalFilter !== 'all' ? selectedGoalFilter : (goals[0]?.id || ''));
    if (!quickTitle.trim() || !effectiveGoalId) {
      setFeedbackMessage({ type: 'error', text: 'Vui lòng nhập tiêu đề và chọn mục tiêu cho tác vụ' });
      return;
    }
    setIsSubmittingTask(true);
    try {
      const res = await fetch(getApiUrl(`/api/v1/crews/${crewId}/goals/${effectiveGoalId}/tasks`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          title: quickTitle.trim(),
          description: quickDesc.trim(),
          assigned_agent: quickAgent,
          priority: 'medium'
        })
      });
      if (res.ok) {
        setQuickTitle('');
        setQuickDesc('');
        setShowQuickCreate(false);
        setFeedbackMessage({ type: 'success', text: '✓ Đã tạo tác vụ mới thành công' });
        await fetchTasks();
      }
    } catch (err) {
      console.error('Create task failed:', err);
    } finally {
      setIsSubmittingTask(false);
    }
  };

  // Preview Artifact (Reads real file from workspace)
  const handlePreviewArtifact = async (path: string, goalId?: string) => {
    const filename = path.split('/').pop() || 'artifact';
    const effectiveGoalId = goalId || (selectedGoalFilter !== 'all' ? selectedGoalFilter : (goals[0]?.id || ''));
    setPreviewArtifact({ path, name: filename });
    setLoadingPreview(true);
    try {
      const res = await fetch(getApiUrl(`/api/v1/crews/${crewId}/goals/${effectiveGoalId}/artifacts/${encodeURIComponent(filename)}`));
      if (res.ok) {
        const data = await res.json();
        setPreviewContent(data.content || data.message || 'File rỗng hoặc đang được khởi tạo.');
      } else {
        // Fallback to read-file endpoint
        const fbRes = await fetch(getApiUrl(`/kanban/read-file?path=${encodeURIComponent(path)}`));
        if (fbRes.ok) {
          const text = await fbRes.text();
          setPreviewContent(text);
        } else {
          setPreviewContent('Sản phẩm đang được Bot xử lý trong Sandbox hoặc chưa tạo.');
        }
      }
    } catch (err) {
      setPreviewContent(`Lỗi khi đọc file: ${err}`);
    } finally {
      setLoadingPreview(false);
    }
  };

  const todoTasks = tasks.filter(t => t.status === 'todo');
  const inProgressTasks = tasks.filter(t => t.status === 'in_progress');
  const reviewTasks = tasks.filter(t => t.status === 'review');
  const doneTasks = tasks.filter(t => t.status === 'done');

  const totalCount = tasks.length;
  const doneCount = tasks.filter(t => t.status === 'done').length;
  const progressPct = totalCount > 0 ? Math.round((doneCount / totalCount) * 100) : 0;

  // Handle goal filter selection
  const handleGoalFilterChange = (newGoalId: string) => {
    setSelectedGoalFilter(newGoalId);
    setFeedbackMessage(null);
    if (newGoalId !== 'all') {
      onSelectGoal(newGoalId);
    }
  };

  return (
    <div style={{
      flex: 1,
      display: 'flex',
      height: '100%',
      width: '100%',
      background: 'var(--bg-primary, #ffffff)',
      overflow: 'hidden'
    }}>
      {/* ========================================================
          PANEL BÊN TRÁI (NHỎ): Danh sách mục tiêu & "Tất cả"
          ======================================================== */}
      <div style={{
        width: '240px',
        flexShrink: 0,
        borderRight: '1px solid var(--border-color, #e2e8f0)',
        background: 'var(--panel-bg, #f8fafc)',
        display: 'flex',
        flexDirection: 'column',
        height: '100%',
        overflow: 'hidden'
      }}>
        {/* Header Panel Trái: Tiêu đề + Button Tạo Mới Mục Tiêu */}
        <div style={{
          padding: '12px 14px',
          borderBottom: '1px solid var(--border-color, #e2e8f0)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          background: 'var(--panel-bg, #f8fafc)'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <span style={{ fontSize: '0.74rem', fontWeight: 700, color: 'var(--text-secondary, #64748b)', letterSpacing: '0.5px' }}>
              MỤC TIÊU
            </span>
            <span style={{
              fontSize: '0.7rem',
              fontWeight: 600,
              background: 'var(--hover-bg, #e2e8f0)',
              color: 'var(--text-secondary, #475569)',
              padding: '1px 6px',
              borderRadius: '10px'
            }}>
              {goals.length}
            </span>
          </div>

          {/* Button + Tạo mục tiêu mới */}
          <button
            onClick={onOpenCreateGoal}
            title="Tạo mục tiêu mới cho Team"
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '4px',
              padding: '3px 8px',
              borderRadius: '6px',
              border: '1px solid var(--accent-color, #4f46e5)',
              background: '#eef2ff',
              color: 'var(--accent-color, #4f46e5)',
              fontSize: '0.72rem',
              fontWeight: 600,
              cursor: 'pointer',
              transition: 'all 0.15s ease'
            }}
          >
            <Plus size={13} /> Mục tiêu
          </button>
        </div>

        {/* Danh sách Items: "Tất cả" + Từng Mục Tiêu */}
        <div style={{
          flex: 1,
          overflowY: 'auto',
          padding: '8px',
          display: 'flex',
          flexDirection: 'column',
          gap: '4px'
        }}>
          {/* Mục "Tất cả" (Macro View) */}
          <button
            onClick={() => handleGoalFilterChange('all')}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              padding: '8px 10px',
              borderRadius: '8px',
              border: isMacroView ? '1px solid #c7d2fe' : '1px solid transparent',
              background: isMacroView ? '#eef2ff' : 'transparent',
              color: isMacroView ? '#4338ca' : 'var(--text-primary)',
              fontWeight: isMacroView ? 700 : 500,
              textAlign: 'left',
              cursor: 'pointer',
              width: '100%',
              transition: 'all 0.15s ease'
            }}
          >
            <Globe size={15} color={isMacroView ? '#4f46e5' : '#64748b'} style={{ flexShrink: 0 }} />
            <span style={{ flex: 1, fontSize: '0.84rem' }}>Tất cả mục tiêu</span>
            <span style={{
              fontSize: '0.68rem',
              fontWeight: 600,
              background: isMacroView ? '#ddd6fe' : 'var(--hover-bg, #e2e8f0)',
              color: isMacroView ? '#5b21b6' : 'var(--text-secondary, #64748b)',
              padding: '1px 6px',
              borderRadius: '10px'
            }}>
              {goals.length}
            </span>
          </button>

          {/* Đường ngăn cách nhẹ */}
          <div style={{ height: '1px', background: 'var(--border-color, #e2e8f0)', margin: '4px 2px' }} />

          {/* Danh sách từng mục tiêu */}
          {goals.map(g => {
            const isSelected = selectedGoalFilter === g.id;
            const gProg = g.progress_percentage || 0;
            return (
              <button
                key={g.id}
                onClick={() => handleGoalFilterChange(g.id)}
                style={{
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '4px',
                  padding: '8px 10px',
                  borderRadius: '8px',
                  border: isSelected ? '1px solid #c7d2fe' : '1px solid transparent',
                  background: isSelected ? '#ffffff' : 'transparent',
                  boxShadow: isSelected ? '0 1px 3px rgba(0,0,0,0.06)' : 'none',
                  textAlign: 'left',
                  cursor: 'pointer',
                  width: '100%',
                  transition: 'all 0.15s ease'
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: '6px', width: '100%' }}>
                  <Target size={13} color={isSelected ? '#4f46e5' : '#94a3b8'} style={{ flexShrink: 0 }} />
                  <span style={{
                    flex: 1,
                    fontSize: '0.82rem',
                    fontWeight: isSelected ? 700 : 500,
                    color: isSelected ? 'var(--text-primary)' : 'var(--text-secondary)',
                    overflow: 'hidden',
                    textOverflow: 'ellipsis',
                    whiteSpace: 'nowrap'
                  }}>
                    {g.title}
                  </span>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', paddingLeft: '19px' }}>
                  <span style={{
                    fontSize: '0.68rem',
                    fontWeight: 600,
                    padding: '1px 6px',
                    borderRadius: '8px',
                    background: gProg === 100 ? '#dcfce7' : (isSelected ? '#e0e7ff' : '#f1f5f9'),
                    color: gProg === 100 ? '#15803d' : (isSelected ? '#4338ca' : '#64748b')
                  }}>
                    {gProg === 100 ? '✓ 100%' : `${gProg}% Hoàn tất`}
                  </span>
                </div>
              </button>
            );
          })}
        </div>
      </div>

      {/* ========================================================
          PANEL BÊN PHẢI (VIEW KANBAN)
          ======================================================== */}
      <div style={{
        flex: 1,
        display: 'flex',
        flexDirection: 'column',
        height: '100%',
        overflow: 'hidden',
        background: 'var(--bg-primary, #ffffff)'
      }}>
        {/* Header Panel Phải: Thông tin mục tiêu bên trái - Cụm nút (Hình 2) bên phải */}
        <div style={{
          padding: '12px 18px',
          borderBottom: '1px solid var(--border-color, #e2e8f0)',
          background: 'var(--panel-bg, #ffffff)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexWrap: 'wrap',
          gap: '12px'
        }}>
          {/* Trái Header: Tiêu đề Mục tiêu đang chọn + Tiến độ */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px', minWidth: 0, flex: 1 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', minWidth: 0 }}>
              {isMacroView ? (
                <Globe size={18} color="#4f46e5" style={{ flexShrink: 0 }} />
              ) : (
                <Target size={18} color="#4f46e5" style={{ flexShrink: 0 }} />
              )}
              <h2 style={{
                margin: 0,
                fontSize: '1rem',
                fontWeight: 700,
                color: 'var(--text-primary)',
                whiteSpace: 'nowrap',
                overflow: 'hidden',
                textOverflow: 'ellipsis'
              }}>
                {isMacroView ? `Toàn bộ Mục tiêu (${goals.length})` : (activeGoal ? activeGoal.title : 'Chưa chọn mục tiêu')}
              </h2>

              {/* Badge Tiến độ */}
              <span style={{
                fontSize: '0.74rem',
                padding: '3px 8px',
                borderRadius: '12px',
                background: progressPct === 100 ? '#dcfce7' : '#e0e7ff',
                color: progressPct === 100 ? '#15803d' : '#4338ca',
                fontWeight: 700,
                whiteSpace: 'nowrap'
              }}>
                {progressPct === 100 ? '✓ 100% Hoàn tất' : `${progressPct}% Hoàn tất`}
              </span>

              {/* Mini Progress Bar */}
              <div style={{ width: '100px', height: '6px', background: 'var(--border-color, #cbd5e1)', borderRadius: '3px', overflow: 'hidden' }}>
                <div style={{ width: `${progressPct}%`, height: '100%', background: progressPct === 100 ? '#10b981' : 'var(--accent-color, #4f46e5)', transition: 'width 0.3s ease' }} />
              </div>
            </div>
          </div>

          {/* Phải Header: Các nút thao tác chuẩn (Không trùng lặp, tự động thích ứng) */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexShrink: 0 }}>
            {tasks.length > 0 && (
              <>
                {tasks.some(t => t.status === 'in_progress') ? (
                  <div style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px',
                    padding: '6px 12px',
                    borderRadius: '8px',
                    background: '#e0e7ff',
                    color: '#4338ca',
                    fontSize: '0.8rem',
                    fontWeight: 600
                  }}>
                    <span style={{ width: '8px', height: '8px', borderRadius: '50%', background: '#6366f1' }} className="animate-pulse" />
                    Đang thực thi tự hành...
                  </div>
                ) : progressPct === 100 ? (
                  <div style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '5px',
                    padding: '6px 12px',
                    borderRadius: '8px',
                    background: '#dcfce7',
                    color: '#15803d',
                    fontSize: '0.8rem',
                    fontWeight: 700
                  }}>
                    <CheckCircle2 size={14} /> Đã hoàn tất 100%
                  </div>
                ) : (
                  <button
                    onClick={() => handleExecuteGoal()}
                    disabled={decomposing}
                    title="Tiếp tục thực thi các tác vụ chưa hoàn thành"
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: '6px',
                      padding: '7px 14px',
                      borderRadius: '8px',
                      background: 'linear-gradient(135deg, #7c3aed 0%, #9333ea 100%)',
                      color: '#fff',
                      border: 'none',
                      fontSize: '0.82rem',
                      fontWeight: 600,
                      cursor: decomposing ? 'not-allowed' : 'pointer',
                      boxShadow: '0 2px 5px rgba(124, 58, 237, 0.25)',
                      transition: 'all 0.15s ease'
                    }}
                  >
                    <Sparkles size={14} className={decomposing ? 'animate-spin' : ''} />
                    {decomposing ? 'Đang chạy...' : 'Tiếp tục thực thi'}
                  </button>
                )}
              </>
            )}

            {/* Nút: Thêm Task */}
            <button
              onClick={() => {
                setQuickTargetGoalId(selectedGoalFilter !== 'all' ? selectedGoalFilter : (goals[0]?.id || ''));
                setShowQuickCreate(true);
              }}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                padding: '7px 14px',
                borderRadius: '8px',
                background: '#1d4ed8',
                color: '#fff',
                border: 'none',
                fontSize: '0.82rem',
                fontWeight: 600,
                cursor: 'pointer',
                boxShadow: '0 2px 5px rgba(29, 78, 216, 0.25)',
                transition: 'all 0.15s ease'
              }}
            >
              <Plus size={15} /> Thêm Task
            </button>

            {/* Nút: Refresh Button */}
            <button
              onClick={fetchTasks}
              disabled={loading}
              title="Làm mới bảng"
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                padding: '7px 9px',
                borderRadius: '8px',
                border: '1px solid var(--border-color, #cbd5e1)',
                background: 'var(--panel-bg, #ffffff)',
                color: 'var(--text-secondary, #475569)',
                cursor: 'pointer',
                boxShadow: '0 1px 2px rgba(0,0,0,0.05)',
                transition: 'all 0.15s ease'
              }}
            >
              <RefreshCw size={15} className={loading ? 'animate-spin' : ''} />
            </button>
          </div>
        </div>

        {/* Feedback Message Toast Banner (nếu có lỗi hoặc thành công) */}
        {feedbackMessage && (
          <div style={{
            margin: '8px 16px 0',
            padding: '8px 14px',
            borderRadius: '6px',
            fontSize: '0.8rem',
            fontWeight: 600,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            background: feedbackMessage.type === 'success' ? '#dcfce7' : '#fee2e2',
            color: feedbackMessage.type === 'success' ? '#15803d' : '#b91c1c',
            border: `1px solid ${feedbackMessage.type === 'success' ? '#bbf7d0' : '#fecaca'}`
          }}>
            <span>{feedbackMessage.text}</span>
            <button
              onClick={() => setFeedbackMessage(null)}
              style={{ background: 'transparent', border: 'none', cursor: 'pointer', color: 'inherit' }}
            >
              <X size={14} />
            </button>
          </div>
        )}

        {/* Nội dung bảng Kanban */}
        {tasks.length === 0 && !loading ? (
          /* Empty State khi chưa có tác vụ nào: DUY NHẤT 1 NÚT KÍCH HOẠT CHÍNH */
          <div style={{
            flex: 1,
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            justifyContent: 'center',
            padding: '32px 16px',
            background: 'var(--bg-secondary, #f8fafc)',
            textAlign: 'center'
          }}>
            <div style={{
              width: '64px',
              height: '64px',
              borderRadius: '50%',
              background: 'linear-gradient(135deg, #e0e7ff 0%, #fae8ff 100%)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              marginBottom: '16px',
              boxShadow: '0 4px 12px rgba(99, 102, 241, 0.15)'
            }}>
              <Sparkles size={28} color="#6366f1" />
            </div>

            <h3 style={{ margin: '0 0 8px', fontSize: '1.15rem', fontWeight: 700, color: 'var(--text-primary)' }}>
              {isMacroView ? 'Chưa có tác vụ nào trên Kanban' : `Mục tiêu "${activeGoal?.title || 'đang chọn'}" chưa được kích hoạt`}
            </h3>

            <p style={{ margin: '0 0 20px', maxWidth: '520px', fontSize: '0.85rem', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
              Khi kích hoạt, Chief of Staff sẽ tự động phân rã mục tiêu thành các tác vụ kỹ thuật, điều phối Bot chuyên gia thực thi trong Sandbox và kích hoạt vòng thẩm định QA độc lập.
            </p>

            <div style={{ display: 'flex', gap: '10px' }}>
              <button
                onClick={() => handleExecuteGoal()}
                disabled={decomposing}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '8px',
                  padding: '10px 20px',
                  borderRadius: '8px',
                  background: 'linear-gradient(135deg, #7c3aed 0%, #9333ea 100%)',
                  color: '#fff',
                  border: 'none',
                  fontSize: '0.9rem',
                  fontWeight: 700,
                  cursor: decomposing ? 'not-allowed' : 'pointer',
                  boxShadow: '0 4px 14px rgba(124, 58, 237, 0.35)'
                }}
              >
                <Sparkles size={16} className={decomposing ? 'animate-spin' : ''} />
                {decomposing ? 'Đang khởi động thực thi...' : '🚀 Kích hoạt thực thi với Chief of Staff'}
              </button>

              <button
                onClick={() => {
                  setQuickTargetGoalId(selectedGoalFilter !== 'all' ? selectedGoalFilter : (goals[0]?.id || ''));
                  setShowQuickCreate(true);
                }}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                  padding: '10px 16px',
                  borderRadius: '8px',
                  background: 'var(--panel-bg, #ffffff)',
                  color: 'var(--text-primary)',
                  border: '1px solid var(--border-color, #cbd5e1)',
                  fontSize: '0.85rem',
                  fontWeight: 600,
                  cursor: 'pointer'
                }}
              >
                <Plus size={15} /> Thêm thủ công
              </button>
            </div>
          </div>
        ) : (
          /* 4 Cột Kanban Tự Hành (Autonomous Kanban) */
          <div style={{
            flex: 1,
            display: 'flex',
            overflowX: 'auto',
            padding: '16px',
            gap: '16px',
            background: 'var(--bg-secondary, #f1f5f9)'
          }}>
            {/* Cột 1: CẦN LÀM */}
            <div style={{
              flex: '1 1 280px',
              minWidth: '280px',
              maxWidth: '340px',
              display: 'flex',
              flexDirection: 'column',
              background: 'var(--panel-bg, #ffffff)',
              borderRadius: '10px',
              border: '1px solid var(--border-color, #e2e8f0)',
              boxShadow: '0 1px 3px rgba(0,0,0,0.05)',
              overflow: 'hidden'
            }}>
              <div style={{ padding: '12px 14px', borderBottom: '2px solid #64748b', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ fontWeight: 700, fontSize: '0.85rem', color: '#475569', display: 'flex', alignItems: 'center', gap: '6px' }}>
                  📥 CẦN LÀM ({todoTasks.length})
                </span>
              </div>
              <div style={{ flex: 1, padding: '10px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '10px' }}>
                {todoTasks.map(t => (
                  <TaskCardItem 
                    key={t.id} 
                    task={t} 
                    isMacroView={isMacroView}
                    onPreviewArtifact={(path) => handlePreviewArtifact(path, t.goal_id)}
                    onAction={() => handleRunTask(t.id)}
                  />
                ))}
                {todoTasks.length === 0 && (
                  <div style={{ padding: '24px 10px', textAlign: 'center', color: 'var(--text-secondary)', fontSize: '0.8rem' }}>
                    Không có tác vụ chờ
                  </div>
                )}
              </div>
            </div>

            {/* Cột 2: ĐANG THỰC THI (Hiển thị bot chạy ngầm, không bắt user click) */}
            <div style={{
              flex: '1 1 280px',
              minWidth: '280px',
              maxWidth: '340px',
              display: 'flex',
              flexDirection: 'column',
              background: 'var(--panel-bg, #ffffff)',
              borderRadius: '10px',
              border: '1px solid var(--border-color, #e2e8f0)',
              boxShadow: '0 1px 3px rgba(0,0,0,0.05)',
              overflow: 'hidden'
            }}>
              <div style={{ padding: '12px 14px', borderBottom: '2px solid #3b82f6', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ fontWeight: 700, fontSize: '0.85rem', color: '#1d4ed8', display: 'flex', alignItems: 'center', gap: '6px' }}>
                  ⚡ ĐANG THỰC THI ({inProgressTasks.length})
                </span>
              </div>
              <div style={{ flex: 1, padding: '10px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '10px' }}>
                {inProgressTasks.map(t => (
                  <TaskCardItem 
                    key={t.id} 
                    task={t} 
                    isMacroView={isMacroView}
                    onPreviewArtifact={(path) => handlePreviewArtifact(path, t.goal_id)}
                  />
                ))}
                {inProgressTasks.length === 0 && (
                  <div style={{ padding: '24px 10px', textAlign: 'center', color: 'var(--text-secondary)', fontSize: '0.8rem' }}>
                    Chưa có tác vụ nào đang chạy
                  </div>
                )}
              </div>
            </div>

            {/* Cột 3: CHỜ DUYỆT & QA */}
            <div style={{
              flex: '1 1 280px',
              minWidth: '280px',
              maxWidth: '340px',
              display: 'flex',
              flexDirection: 'column',
              background: 'var(--panel-bg, #ffffff)',
              borderRadius: '10px',
              border: '1px solid var(--border-color, #e2e8f0)',
              boxShadow: '0 1px 3px rgba(0,0,0,0.05)',
              overflow: 'hidden'
            }}>
              <div style={{ padding: '12px 14px', borderBottom: '2px solid #f59e0b', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ fontWeight: 700, fontSize: '0.85rem', color: '#b45309', display: 'flex', alignItems: 'center', gap: '6px' }}>
                  🔍 CHỜ DUYỆT & QA ({reviewTasks.length})
                </span>
              </div>
              <div style={{ flex: 1, padding: '10px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '10px' }}>
                {reviewTasks.map(t => (
                  <TaskCardItem 
                    key={t.id} 
                    task={t} 
                    isMacroView={isMacroView}
                    onPreviewArtifact={(path) => handlePreviewArtifact(path, t.goal_id)}
                    onAction={() => handleApprove(t.id)}
                    onReject={() => handleTransition(t.id, 'in_progress')}
                  />
                ))}
                {reviewTasks.length === 0 && (
                  <div style={{ padding: '24px 10px', textAlign: 'center', color: 'var(--text-secondary)', fontSize: '0.8rem' }}>
                    Không có tác vụ chờ duyệt
                  </div>
                )}
              </div>
            </div>

            {/* Cột 4: HOÀN THÀNH */}
            <div style={{
              flex: '1 1 280px',
              minWidth: '280px',
              maxWidth: '340px',
              display: 'flex',
              flexDirection: 'column',
              background: 'var(--panel-bg, #ffffff)',
              borderRadius: '10px',
              border: '1px solid var(--border-color, #e2e8f0)',
              boxShadow: '0 1px 3px rgba(0,0,0,0.05)',
              overflow: 'hidden'
            }}>
              <div style={{ padding: '12px 14px', borderBottom: '2px solid #10b981', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ fontWeight: 700, fontSize: '0.85rem', color: '#15803d', display: 'flex', alignItems: 'center', gap: '6px' }}>
                  ✓ HOÀN THÀNH ({doneTasks.length})
                </span>
              </div>
              <div style={{ flex: 1, padding: '10px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '10px' }}>
                {doneTasks.map(t => (
                  <TaskCardItem 
                    key={t.id} 
                    task={t} 
                    isMacroView={isMacroView}
                    onPreviewArtifact={(path) => handlePreviewArtifact(path, t.goal_id)}
                  />
                ))}
                {doneTasks.length === 0 && (
                  <div style={{ padding: '24px 10px', textAlign: 'center', color: 'var(--text-secondary)', fontSize: '0.8rem' }}>
                    Chưa có tác vụ hoàn thành
                  </div>
                )}
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Modal Quick Create Task */}
      {showQuickCreate && (
        <div style={{
          position: 'fixed', inset: 0, zIndex: 9999,
          background: 'rgba(0,0,0,0.45)', backdropFilter: 'blur(3px)',
          display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '16px'
        }}>
          <div style={{
            background: 'var(--panel-bg, #ffffff)',
            borderRadius: '12px',
            border: '1px solid var(--border-color, #e2e8f0)',
            width: '100%', maxWidth: '440px',
            padding: '20px',
            boxShadow: '0 10px 25px rgba(0,0,0,0.15)'
          }}>
            <h3 style={{ margin: '0 0 14px', fontSize: '1rem', fontWeight: 700, color: 'var(--text-primary)' }}>
              Thêm Tác Vụ Mới Vào Bảng
            </h3>
            <form onSubmit={handleCreateQuickTask} style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              {/* Target Goal Selector */}
              <div>
                <label style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-secondary)', display: 'block', marginBottom: '4px' }}>
                  Mục tiêu trực thuộc *
                </label>
                <select
                  value={quickTargetGoalId}
                  onChange={e => setQuickTargetGoalId(e.target.value)}
                  style={{
                    width: '100%', padding: '8px 12px', borderRadius: '6px',
                    border: '1px solid var(--border-color, #cbd5e1)',
                    background: 'var(--bg-primary, #ffffff)',
                    fontSize: '0.85rem', color: 'var(--text-primary)', outline: 'none'
                  }}
                >
                  {goals.map(g => (
                    <option key={g.id} value={g.id}>🎯 {g.title}</option>
                  ))}
                </select>
              </div>

              <div>
                <label style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-secondary)', display: 'block', marginBottom: '4px' }}>
                  Tiêu đề tác vụ *
                </label>
                <input
                  type="text"
                  required
                  value={quickTitle}
                  onChange={e => setQuickTitle(e.target.value)}
                  placeholder="Ví dụ: Thiết kế schema database cho OAuth..."
                  style={{
                    width: '100%', padding: '8px 12px', borderRadius: '6px',
                    border: '1px solid var(--border-color, #cbd5e1)',
                    background: 'var(--bg-primary, #ffffff)',
                    fontSize: '0.85rem', color: 'var(--text-primary)', outline: 'none'
                  }}
                />
              </div>

              <div>
                <label style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-secondary)', display: 'block', marginBottom: '4px' }}>
                  Mô tả chi tiết / Tiêu chí nghiệm thu
                </label>
                <textarea
                  rows={3}
                  value={quickDesc}
                  onChange={e => setQuickDesc(e.target.value)}
                  placeholder="Mô tả công việc cần làm..."
                  style={{
                    width: '100%', padding: '8px 12px', borderRadius: '6px',
                    border: '1px solid var(--border-color, #cbd5e1)',
                    background: 'var(--bg-primary, #ffffff)',
                    fontSize: '0.85rem', color: 'var(--text-primary)', outline: 'none', resize: 'vertical'
                  }}
                />
              </div>

              <div>
                <label style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-secondary)', display: 'block', marginBottom: '4px' }}>
                  Gán Bot phụ trách
                </label>
                <select
                  value={quickAgent}
                  onChange={e => setQuickAgent(e.target.value)}
                  style={{
                    width: '100%', padding: '8px 12px', borderRadius: '6px',
                    border: '1px solid var(--border-color, #cbd5e1)',
                    background: 'var(--bg-primary, #ffffff)',
                    fontSize: '0.85rem', color: 'var(--text-primary)', outline: 'none'
                  }}
                >
                  {crewMembers.map((m: any) => {
                    const id = m.id || m.bot_id;
                    const name = m.name || m.label || id;
                    const tag = m.tag || m.role || 'BOT';
                    return (
                      <option key={id} value={id}>
                        {tag}: {name}
                      </option>
                    );
                  })}
                  {crewMembers.length === 0 && (
                    <option value="senior_developer">Senior Developer</option>
                  )}
                </select>
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '8px', marginTop: '10px' }}>
                <button
                  type="button"
                  onClick={() => setShowQuickCreate(false)}
                  style={{
                    padding: '8px 14px', borderRadius: '6px',
                    border: '1px solid var(--border-color, #cbd5e1)',
                    background: 'transparent', color: 'var(--text-secondary)',
                    fontSize: '0.82rem', cursor: 'pointer'
                  }}
                >
                  Hủy
                </button>
                <button
                  type="submit"
                  disabled={isSubmittingTask || !quickTitle.trim()}
                  style={{
                    padding: '8px 16px', borderRadius: '6px',
                    background: 'var(--accent-color, #4f46e5)', color: '#fff',
                    border: 'none', fontSize: '0.82rem', fontWeight: 600,
                    cursor: isSubmittingTask || !quickTitle.trim() ? 'not-allowed' : 'pointer'
                  }}
                >
                  {isSubmittingTask ? 'Đang tạo...' : 'Tạo Tác Vụ'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Artifact Preview Drawer / Modal */}
      {previewArtifact && (
        <div style={{
          position: 'fixed', inset: 0, zIndex: 10000,
          background: 'rgba(0,0,0,0.5)', backdropFilter: 'blur(3px)',
          display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '24px'
        }}>
          <div style={{
            background: 'var(--panel-bg, #ffffff)',
            borderRadius: '12px',
            border: '1px solid var(--border-color, #e2e8f0)',
            width: '100%', maxWidth: '800px', height: '80vh',
            display: 'flex', flexDirection: 'column',
            boxShadow: '0 20px 40px rgba(0,0,0,0.2)', overflow: 'hidden'
          }}>
            <div style={{
              padding: '12px 18px', borderBottom: '1px solid var(--border-color, #e2e8f0)',
              display: 'flex', justifyContent: 'space-between', alignItems: 'center',
              background: 'var(--bg-secondary, #f8fafc)'
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <FileCode size={16} color="var(--accent-color, #4f46e5)" />
                <span style={{ fontWeight: 700, fontSize: '0.9rem', color: 'var(--text-primary)' }}>
                  {previewArtifact.name}
                </span>
                <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
                  ({previewArtifact.path})
                </span>
              </div>
              <button
                onClick={() => setPreviewArtifact(null)}
                style={{ background: 'transparent', border: 'none', cursor: 'pointer', color: 'var(--text-secondary)' }}
              >
                <X size={18} />
              </button>
            </div>
            <div style={{ flex: 1, padding: '16px', overflowY: 'auto', background: '#0d1117', color: '#c9d1d9', fontFamily: 'monospace', fontSize: '0.85rem', whiteSpace: 'pre-wrap' }}>
              {loadingPreview ? 'Đang tải nội dung file...' : previewContent}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

// Subcomponent: Individual Task Card
function TaskCardItem({
  task,
  isMacroView,
  onPreviewArtifact,
  onAction,
  actionLabel,
  actionIcon,
  onReject
}: {
  task: KanbanGoalTask;
  isMacroView?: boolean;
  onPreviewArtifact: (path: string) => void;
  onAction?: () => void;
  actionLabel?: string;
  actionIcon?: React.ReactNode;
  onReject?: () => void;
}) {
  const agentKey = (task.assigned_agent || task.assignee || 'senior_developer').toLowerCase();
  const roleMeta = ROLE_COLORS[agentKey] || { bg: '#e2e8f0', text: '#475569', label: 'BOT' };
  const hasBlockers = (task.blocked_by_task_ids || []).length > 0;

  return (
    <div style={{
      background: 'var(--panel-bg, #ffffff)',
      border: '1px solid var(--border-color, #e2e8f0)',
      borderRadius: '8px',
      padding: '12px',
      boxShadow: '0 1px 2px rgba(0,0,0,0.04)',
      display: 'flex',
      flexDirection: 'column',
      gap: '8px',
      position: 'relative'
    }}>
      {/* Goal Badge (hiển thị khi ở chế độ Macro View hoặc có goal_title) */}
      {(isMacroView || task.goal_title) && (
        <div style={{
          display: 'flex',
          alignItems: 'center',
          gap: '4px',
          fontSize: '0.68rem',
          fontWeight: 700,
          color: '#6366f1',
          background: '#eef2ff',
          padding: '2px 6px',
          borderRadius: '4px',
          width: 'fit-content',
          maxWidth: '100%',
          overflow: 'hidden',
          textOverflow: 'ellipsis',
          whiteSpace: 'nowrap'
        }}>
          <Target size={10} style={{ flexShrink: 0 }} />
          <span style={{ overflow: 'hidden', textOverflow: 'ellipsis' }}>
            {task.goal_title || 'Mục tiêu'}
          </span>
        </div>
      )}

      {/* Header: Role tag + Order */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <span style={{
          fontSize: '0.68rem',
          fontWeight: 700,
          padding: '2px 6px',
          borderRadius: '4px',
          background: roleMeta.bg,
          color: roleMeta.text
        }}>
          {roleMeta.label} • {task.assigned_agent || task.assignee || 'Bot'}
        </span>
        {task.order_index && (
          <span style={{ fontSize: '0.7rem', color: 'var(--text-secondary)', fontWeight: 600 }}>
            #{task.order_index}
          </span>
        )}
      </div>

      {/* Title */}
      <div style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--text-primary)', lineHeight: 1.35 }}>
        {task.title}
      </div>

      {/* Description snippet if any */}
      {task.description && (
        <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', lineHeight: 1.3, maxHeight: '36px', overflow: 'hidden', textOverflow: 'ellipsis' }}>
          {task.description}
        </div>
      )}

      {/* Blocker alert tag */}
      {hasBlockers && task.status !== 'done' && (
        <div style={{
          display: 'flex', alignItems: 'center', gap: '4px',
          fontSize: '0.7rem', color: '#b45309', background: '#fef3c7',
          padding: '2px 6px', borderRadius: '4px', fontWeight: 600
        }}>
          <Lock size={10} /> Chờ Task #{(task.blocked_by_task_ids || []).join(', #')}
        </div>
      )}

      {/* Deliverable Chip */}
      {task.output_artifact_path && (
        <button
          type="button"
          onClick={() => onPreviewArtifact(task.output_artifact_path!)}
          style={{
            display: 'flex', alignItems: 'center', gap: '5px',
            padding: '3px 8px', borderRadius: '4px',
            background: 'var(--hover-bg, #f1f5f9)', border: '1px solid var(--border-color, #cbd5e1)',
            fontSize: '0.72rem', color: 'var(--text-primary)', cursor: 'pointer', textAlign: 'left',
            marginTop: '2px'
          }}
        >
          <FileCode size={11} color="var(--accent-color, #4f46e5)" />
          <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
            {task.output_artifact_path.split('/').pop()}
          </span>
          <Eye size={10} style={{ marginLeft: 'auto', color: 'var(--text-secondary)' }} />
        </button>
      )}

      {/* Live Status & Autonomous Indicators */}
      {task.status === 'in_progress' && (
        <div style={{
          display: 'flex', alignItems: 'center', gap: '6px',
          padding: '6px 8px', borderRadius: '5px',
          background: '#eff6ff', border: '1px solid #bfdbfe',
          color: '#1d4ed8', fontSize: '0.74rem', fontWeight: 600,
          marginTop: '4px'
        }}>
          <RefreshCw size={12} className="animate-spin" />
          <span>Bot đang thực thi trong Sandbox...</span>
        </div>
      )}

      {task.status === 'todo' && !hasBlockers && (
        <div style={{
          display: 'flex', alignItems: 'center', justifyContent: 'space-between',
          padding: '4px 8px', borderRadius: '5px',
          background: '#f8fafc', border: '1px solid #e2e8f0',
          fontSize: '0.72rem', color: '#64748b', fontWeight: 500,
          marginTop: '4px'
        }}>
          <span>⏳ Đang chờ điều phối</span>
          {onAction && (
            <button
              onClick={onAction}
              title="Khởi chạy ngay tác vụ này"
              style={{
                display: 'flex', alignItems: 'center', gap: '3px',
                padding: '2px 7px', borderRadius: '4px',
                background: '#e0e7ff', color: '#4338ca', border: 'none',
                fontSize: '0.68rem', fontWeight: 600, cursor: 'pointer'
              }}
            >
              <Play size={10} /> Chạy ngay
            </button>
          )}
        </div>
      )}

      {task.status === 'review' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '4px', marginTop: '4px', paddingTop: '4px', borderTop: '1px solid var(--border-color, #f1f5f9)' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '4px', fontSize: '0.7rem', color: '#b45309', fontWeight: 600 }}>
            <ShieldCheck size={12} /> Quality Gate & QA Audit
          </div>
          {onAction && (
            <div style={{ display: 'flex', gap: '6px' }}>
              <button
                onClick={onAction}
                style={{
                  flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '4px',
                  padding: '5px 8px', borderRadius: '5px',
                  background: '#10b981', color: '#fff', border: 'none',
                  fontSize: '0.74rem', fontWeight: 600, cursor: 'pointer'
                }}
              >
                <Check size={12} /> Phê duyệt
              </button>
              {onReject && (
                <button
                  onClick={onReject}
                  title="Yêu cầu sửa lại"
                  style={{
                    padding: '5px 8px', borderRadius: '5px',
                    background: 'transparent', border: '1px solid #ef4444',
                    color: '#ef4444', fontSize: '0.74rem', fontWeight: 600, cursor: 'pointer'
                  }}
                >
                  <X size={12} />
                </button>
              )}
            </div>
          )}
        </div>
      )}

      {task.status === 'done' && (
        <div style={{
          display: 'flex', alignItems: 'center', gap: '4px',
          fontSize: '0.72rem', color: '#15803d', fontWeight: 600,
          padding: '4px 0', marginTop: '2px'
        }}>
          <CheckCircle2 size={13} /> Đã nghiệm thu sản phẩm
        </div>
      )}

      {task.status === 'blocked' && (
        <div style={{
          display: 'flex', alignItems: 'center', gap: '4px',
          padding: '5px 8px', borderRadius: '5px',
          background: '#fef2f2', border: '1px solid #fecaca',
          fontSize: '0.72rem', color: '#dc2626', fontWeight: 600,
          marginTop: '4px'
        }}>
          <AlertTriangle size={12} /> Tác vụ bị nghẽn
        </div>
      )}
    </div>
  );
}
