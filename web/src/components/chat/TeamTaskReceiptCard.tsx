'use client';

import React, { useState, useEffect, useCallback } from 'react';
import {
  Users,
  ExternalLink,
  Clock,
  CheckCircle2,
  Loader2,
  ChevronDown,
  ChevronUp,
  FileCode,
  Eye,
  Sparkles,
  RefreshCw
} from 'lucide-react';
import { getApiUrl } from '../../utils/api';
import { useCanvas } from '../../context/CanvasContext';

export interface TeamTaskReceiptCardProps {
  receipt: {
    action?: string;
    goal_id: string;
    crew_id: string;
    crew_name?: string;
    objective: string;
    status: string;
    progress_percentage?: number;
    task_count?: number;
    tasks?: any[];
    warroom_url?: string;
    message?: string;
    confidence?: number;
    is_inferred?: boolean;
    is_ambiguous?: boolean;
    candidate_crews?: Array<{ id: string; name: string; score: number }>;
  };
  onOpenWarRoom?: (goalId: string) => void;
}

const AVAILABLE_CREWS = [
  {
    id: 'crew_default',
    name: 'Fullstack Engineering Team',
    icon: '💻',
    domain: 'Kiến trúc phần mềm, Backend/Frontend, API, DB Schema & Unit Test'
  },
  {
    id: 'crew_operations',
    name: 'Operations & SRE Squad',
    icon: '⚙️',
    domain: 'Hạ tầng máy chủ, Sao lưu & Phục hồi, Downtime & CI/CD'
  },
  {
    id: 'crew_research',
    name: 'Research & Intelligence Desk',
    icon: '🔍',
    domain: 'Nghiên cứu thị trường, Khảo sát đối thủ, Tech Benchmark'
  }
];

function formatFileSize(bytes?: number): string {
  if (!bytes) return '';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export default function TeamTaskReceiptCard({ receipt, onOpenWarRoom }: TeamTaskReceiptCardProps) {
  const initialTasks = receipt.tasks || [];
  const initialDone = initialTasks.filter((t: any) => t.status === 'done').length;
  const initialInProgress = initialTasks.filter((t: any) => t.status === 'in_progress').length;
  const initialTotal = initialTasks.length;
  const initialCalcProgress = initialTotal > 0
    ? (initialDone === initialTotal ? 100 : Math.round((initialDone / initialTotal) * 100))
    : (receipt.progress_percentage || (receipt.status?.toLowerCase() === 'completed' ? 100 : 0));

  const [currentCrewId, setCurrentCrewId] = useState<string>(receipt.crew_id || 'crew_default');
  const [currentCrewName, setCurrentCrewName] = useState<string>(
    receipt.crew_name || (receipt.crew_id === 'crew_default' ? 'Fullstack Engineering Team' : receipt.crew_id)
  );
  const [showTeamSwitcher, setShowTeamSwitcher] = useState<boolean>(false);
  const [isSwitchingTeam, setIsSwitchingTeam] = useState<boolean>(false);

  const [tasks, setTasks] = useState<any[]>(receipt.tasks || []);
  const [files, setFiles] = useState<any[]>([]);
  const [primaryFile, setPrimaryFile] = useState<any>(null);
  const [supportingFiles, setSupportingFiles] = useState<any[]>([]);
  const [auditFiles, setAuditFiles] = useState<any[]>([]);
  const [showSupporting, setShowSupporting] = useState<boolean>(false);
  const [showAudit, setShowAudit] = useState<boolean>(false);
  const [status, setStatus] = useState<string>(receipt.status || 'in_progress');
  const [progress, setProgress] = useState<number>(initialCalcProgress);
  const [isTasksOpen, setIsTasksOpen] = useState<boolean>(true);

  // Canvas Integration for side-by-side artifact inspection (Hình 3)
  const { openArtifact } = useCanvas();

  const cleanTaskTitle = (rawTitle: string): string => {
    if (!rawTitle) return '';
    let title = rawTitle.trim();
    title = title.replace(/\s*\.\.\.$/, '');
    const choIdx = title.indexOf(' cho ');
    if (choIdx > 4) {
      title = title.substring(0, choIdx).trim();
    }
    return title;
  };

  const getTargetCrewId = useCallback(() => {
    if (currentCrewId === 'software_crew' || currentCrewId === 'Fullstack Engineering Team') {
      return 'crew_default';
    }
    return currentCrewId || 'crew_default';
  }, [currentCrewId]);

  const handleSwitchCrew = async (newCrewId: string) => {
    if (isSwitchingTeam || newCrewId === currentCrewId) return;
    setIsSwitchingTeam(true);
    try {
      const res = await fetch(getApiUrl(`/api/v1/crews/${newCrewId}/goals/${receipt.goal_id}/reassign`), {
        method: 'POST'
      });
      if (res.ok) {
        const data = await res.json();
        setCurrentCrewId(data.crew_id);
        setCurrentCrewName(data.crew_name);
        if (data.tasks) {
          setTasks(data.tasks);
        }
        setProgress(15);
        setStatus('in_progress');
        setShowTeamSwitcher(false);
      }
    } catch (err) {
      console.error('Failed to switch team:', err);
    } finally {
      setIsSwitchingTeam(false);
    }
  };

  const handleOpenWarRoom = () => {
    const targetCrew = getTargetCrewId();
    const targetGoal = receipt.goal_id;
    const targetUrl = `/teams/${targetCrew}/${targetGoal}`;

    if (typeof window !== 'undefined') {
      window.dispatchEvent(
        new CustomEvent('open-warroom', {
          detail: {
            goalId: targetGoal,
            crewId: targetCrew,
            warroom_url: targetUrl
          }
        })
      );
      try {
        window.history.pushState({}, '', targetUrl);
      } catch (_) { }
    }

    if (onOpenWarRoom) {
      onOpenWarRoom(targetGoal);
    }
  };

  const handlePreviewFile = async (fileName: string) => {
    const targetCrew = getTargetCrewId();
    if (openArtifact) {
      openArtifact(fileName, 'markdown', `# ${fileName}\n\n*Đang tải nội dung file từ workspace...*`);
    }

    try {
      // 1. Try goal-specific artifact endpoint
      const res = await fetch(
        getApiUrl(`/api/v1/crews/${targetCrew}/goals/${receipt.goal_id}/artifacts/${encodeURIComponent(fileName)}`)
      );
      if (res.ok) {
        const data = await res.json();
        let content = data.content || 'Tài liệu trống.';
        if ((fileName.endsWith('.patch') || fileName.endsWith('.diff')) && !content.startsWith('```')) {
          content = '```diff\n' + content + '\n```';
        }
        if (openArtifact) {
          openArtifact(fileName, 'markdown', content);
        }
        return;
      }

      // 2. Fallback to general crew artifact endpoint
      const crewRes = await fetch(
        getApiUrl(`/api/v1/crews/${targetCrew}/artifacts/${encodeURIComponent(fileName)}`)
      );
      if (crewRes.ok) {
        const crewData = await crewRes.json();
        let content = crewData.content || 'Tài liệu trống.';
        if ((fileName.endsWith('.patch') || fileName.endsWith('.diff')) && !content.startsWith('```')) {
          content = '```diff\n' + content + '\n```';
        }
        if (openArtifact) {
          openArtifact(fileName, 'markdown', content);
        }
        return;
      }

      // 3. Fallback to cron result file endpoint
      const fbRes = await fetch(getApiUrl(`/cron/result/file?path=${encodeURIComponent(fileName)}`));
      if (fbRes.ok) {
        const fbData = await fbRes.json();
        let content = fbData.content || '';
        if ((fileName.endsWith('.patch') || fileName.endsWith('.diff')) && !content.startsWith('```')) {
          content = '```diff\n' + content + '\n```';
        }
        if (openArtifact) {
          openArtifact(fileName, 'markdown', content);
        }
        return;
      }

      if (openArtifact) {
        openArtifact(fileName, 'markdown', `# ${fileName}\n\n*Không tìm thấy nội dung file deliverable.*`);
      }
    } catch (err) {
      console.error('Error opening artifact in canvas:', err);
      if (openArtifact) {
        openArtifact(fileName, 'markdown', `# ${fileName}\n\n*Lỗi khi tải nội dung file deliverable: ${err}*`);
      }
    }
  };

  // Poll progress and files
  const pollGoalProgress = useCallback(async () => {
    if (!receipt.goal_id) return;
    const targetCrew = getTargetCrewId();
    try {
      const [tasksRes, filesRes] = await Promise.all([
        fetch(getApiUrl(`/api/v1/crews/${targetCrew}/goals/${receipt.goal_id}/tasks`)),
        fetch(getApiUrl(`/api/v1/crews/${targetCrew}/goals/${receipt.goal_id}/files`))
      ]);

      if (tasksRes.ok) {
        const tData = await tasksRes.json();
        const currentTasks = (tData.tasks && Array.isArray(tData.tasks)) ? tData.tasks : tasks;
        if (tData.tasks && Array.isArray(tData.tasks)) {
          setTasks(tData.tasks);
        }
        const total = currentTasks.length;
        const doneCount = currentTasks.filter((t: any) => t.status === 'done').length;
        const inProgressCount = currentTasks.filter((t: any) => t.status === 'in_progress').length;

        if (tData.status === 'completed' || (total > 0 && doneCount === total)) {
          setStatus('completed');
          setProgress(100);
        } else {
          if (tData.status) setStatus(tData.status);
          let calculated = 0;
          if (typeof tData.progress_percentage === 'number' && tData.progress_percentage > 0) {
            calculated = tData.progress_percentage;
          } else if (total > 0) {
            calculated = Math.round((doneCount / total) * 100);
          }
          setProgress(Math.min(calculated, 99));
        }
      }

      if (filesRes.ok) {
        const fData = await filesRes.json();
        if (fData.primary_file) setPrimaryFile(fData.primary_file);
        if (fData.supporting_files) setSupportingFiles(fData.supporting_files);
        if (fData.audit_files) setAuditFiles(fData.audit_files);
        if (fData.files && Array.isArray(fData.files)) {
          setFiles(fData.files);
          // Fallback classification if backend is running legacy shape
          if (!fData.primary_file && fData.files.length > 0) {
            const pCandidate = fData.files.find((f: any) => 
              ['final_report.md', 'master_solution.md', 'executive_summary.md'].includes((f.name || f.filename || '').toLowerCase())
            ) || fData.files[0];
            setPrimaryFile(pCandidate);
            setSupportingFiles(fData.files.filter((f: any) => f !== pCandidate && !(f.name || '').includes('review') && !(f.name || '').includes('audit')));
            setAuditFiles(fData.files.filter((f: any) => (f.name || '').includes('review') || (f.name || '').includes('audit')));
          }
        }
      }
    } catch (_) { }
  }, [getTargetCrewId, receipt.goal_id]);

  useEffect(() => {
    pollGoalProgress();
    if (status === 'completed') return;

    const interval = setInterval(() => {
      pollGoalProgress();
    }, 2500);

    return () => clearInterval(interval);
  }, [pollGoalProgress, status]);

  const isCompleted = status.toUpperCase() === 'COMPLETED' || progress === 100;
  const expectedDeliverablesCount = tasks.filter((t: any) => t.output_artifact_path).length || tasks.length;

  const activeTaskIdx = tasks.findIndex((t: any) => t.status === 'in_progress');
  const activeStepNum = activeTaskIdx >= 0
    ? activeTaskIdx + 1
    : (tasks.some((t: any) => t.status === 'done')
        ? Math.min(tasks.filter((t: any) => t.status === 'done').length + 1, tasks.length)
        : (tasks.length > 0 ? 1 : 0));

  const primaryFileName = primaryFile ? (primaryFile.name || primaryFile.filename || '') : '';
  const primaryFileSize = primaryFile ? (primaryFile.size_formatted || (primaryFile.size_bytes ? formatFileSize(primaryFile.size_bytes) : (primaryFile.size ? `${(primaryFile.size / 1024).toFixed(1)} KB` : ''))) : '';

  return (
    <div
      className="team-task-receipt-container"
      title={receipt.objective}
      data-objective={receipt.objective}
      style={{
        width: '100%',
        boxSizing: 'border-box',
        marginTop: '12px',
        minWidth: 0,
        whiteSpace: 'normal',
        fontFamily: 'inherit'
      }}
    >
      {/* Header: Team Identity & Status Badge & War Room link */}
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: '12px',
          flexWrap: 'wrap',
          paddingBottom: '8px',
          marginBottom: '8px',
          borderBottom: '1px solid #f1f5f9'
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', minWidth: 0, position: 'relative' }}>
          <div
            style={{
              width: '26px',
              height: '26px',
              borderRadius: '7px',
              background: 'rgba(2, 132, 199, 0.1)',
              color: '#0284c7',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              flexShrink: 0
            }}
          >
            <Users size={15} />
          </div>
          <span style={{ fontWeight: 700, color: '#0f172a', fontSize: '0.92rem' }}>
            {currentCrewName}
          </span>

          {/* 1-Click Team Switcher Button */}
          <div style={{ position: 'relative' }}>
            <button
              type="button"
              onClick={() => setShowTeamSwitcher(!showTeamSwitcher)}
              disabled={isSwitchingTeam}
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '4px',
                padding: '2px 8px',
                fontSize: '0.72rem',
                fontWeight: 600,
                borderRadius: '6px',
                border: '1px solid #cbd5e1',
                background: showTeamSwitcher ? '#f1f5f9' : '#ffffff',
                color: '#475569',
                cursor: isSwitchingTeam ? 'wait' : 'pointer',
                transition: 'all 0.15s ease'
              }}
              title="Chuyển giao mục tiêu cho Team chuyên môn khác"
            >
              {isSwitchingTeam ? (
                <Loader2 size={11} style={{ animation: 'spin 1.5s linear infinite' }} />
              ) : (
                <RefreshCw size={11} />
              )}
              <span>{isSwitchingTeam ? 'Đang chuyển...' : 'Đổi team'}</span>
            </button>

            {showTeamSwitcher && (
              <div
                style={{
                  position: 'absolute',
                  top: 'calc(100% + 4px)',
                  left: 0,
                  zIndex: 100,
                  background: '#ffffff',
                  border: '1px solid #e2e8f0',
                  borderRadius: '8px',
                  boxShadow: '0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05)',
                  padding: '6px',
                  minWidth: '280px',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '4px'
                }}
              >
                <div style={{ fontSize: '0.68rem', fontWeight: 700, color: '#64748b', padding: '4px 8px', borderBottom: '1px solid #f1f5f9' }}>
                  CHUYỂN GIAO MỤC TIÊU CHO TEAM:
                </div>
                {AVAILABLE_CREWS.map(crew => {
                  const isCurrent = (currentCrewId === crew.id) || (currentCrewId === 'software_crew' && crew.id === 'crew_default');
                  return (
                    <button
                      key={crew.id}
                      type="button"
                      disabled={isCurrent || isSwitchingTeam}
                      onClick={() => handleSwitchCrew(crew.id)}
                      style={{
                        display: 'flex',
                        flexDirection: 'column',
                        alignItems: 'flex-start',
                        textAlign: 'left',
                        padding: '6px 8px',
                        borderRadius: '6px',
                        border: 'none',
                        background: isCurrent ? '#f8fafc' : 'transparent',
                        cursor: isCurrent ? 'default' : 'pointer',
                        opacity: isCurrent ? 0.7 : 1,
                        transition: 'background 0.15s ease'
                      }}
                      onMouseEnter={(e) => { if (!isCurrent) e.currentTarget.style.background = '#f1f5f9'; }}
                      onMouseLeave={(e) => { if (!isCurrent) e.currentTarget.style.background = 'transparent'; }}
                    >
                      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', width: '100%' }}>
                        <span style={{ fontWeight: 600, fontSize: '0.8rem', color: isCurrent ? '#0284c7' : '#1e293b' }}>
                          {crew.icon} {crew.name}
                        </span>
                        {isCurrent && <span style={{ fontSize: '0.68rem', color: '#0284c7', fontWeight: 600 }}>(Hiện tại)</span>}
                      </div>
                      <span style={{ fontSize: '0.68rem', color: '#64748b', marginTop: '2px' }}>
                        {crew.domain}
                      </span>
                    </button>
                  );
                })}
              </div>
            )}
          </div>

          {/* Inferred indicator */}
          {receipt.is_inferred && (
            <span
              style={{
                fontSize: '0.7rem',
                fontWeight: 500,
                padding: '2px 7px',
                borderRadius: '8px',
                background: receipt.is_ambiguous ? 'rgba(234, 179, 8, 0.1)' : 'rgba(99, 102, 241, 0.1)',
                color: receipt.is_ambiguous ? '#ca8a04' : '#6366f1',
                display: 'inline-flex',
                alignItems: 'center',
                gap: '3px'
              }}
              title={receipt.is_ambiguous ? "Hệ thống dự đoán đội ngũ phù hợp. Bạn có thể bấm Đổi team nếu muốn chuyển." : "Hệ thống tự động phân loại đội ngũ với độ tin cậy cao"}
            >
              <Sparkles size={11} />
              <span>{receipt.is_ambiguous ? `Dự đoán (${Math.round((receipt.confidence || 0.6) * 100)}%)` : `Tự động (${Math.round((receipt.confidence || 0.8) * 100)}%)`}</span>
            </span>
          )}

          <span
            style={{
              fontSize: '0.74rem',
              fontWeight: 600,
              padding: '2px 9px',
              borderRadius: '12px',
              background: isCompleted ? 'rgba(22, 163, 74, 0.1)' : 'rgba(2, 132, 199, 0.1)',
              color: isCompleted ? '#16a34a' : '#0284c7',
              display: 'inline-flex',
              alignItems: 'center',
              gap: '4px',
              flexShrink: 0
            }}
          >
            {isCompleted ? (
              <>
                <CheckCircle2 size={12} />
                <span>HOÀN TẤT</span>
              </>
            ) : (
              <>
                <Loader2 size={12} style={{ animation: 'spin 1.5s linear infinite' }} />
                <span>
                  {progress > 0
                    ? `ĐANG THỰC HIỆN (${progress}%${activeStepNum > 0 ? ` - Bước ${activeStepNum}/${tasks.length}` : ''})`
                    : (activeStepNum > 0 ? `ĐANG THỰC HIỆN (Bước ${activeStepNum}/${tasks.length})` : 'ĐANG THỰC HIỆN')}
                </span>
              </>
            )}
          </span>
        </div>
      </div>

      {/* Tiến trình xử lý (Steps) - Kế thừa y nguyên cách hiển thị từ Team Workspace */}
      {tasks.length > 0 && (
        <div style={{ margin: '8px 0 12px' }}>
          <div style={{ marginBottom: isTasksOpen ? '10px' : '0' }}>
            <button
              type="button"
              onClick={() => setIsTasksOpen(!isTasksOpen)}
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '6px',
                padding: '4px 11px',
                borderRadius: '7px',
                border: '1px solid #e2e8f0',
                background: '#f8fafc',
                color: '#475569',
                fontSize: '0.78rem',
                fontWeight: 600,
                cursor: 'pointer',
                transition: 'all 0.15s ease'
              }}
              onMouseEnter={(e) => { e.currentTarget.style.background = '#f1f5f9'; }}
              onMouseLeave={(e) => { e.currentTarget.style.background = '#f8fafc'; }}
            >
              <Sparkles size={12} style={{ color: '#6366f1' }} />
              <span>{isCompleted ? `Tiến trình xử lý (${tasks.length} bước)` : `Đang xử lý (${tasks.length} bước)...`}</span>
              {isTasksOpen ? <ChevronUp size={13} /> : <ChevronDown size={13} />}
            </button>
          </div>

          {isTasksOpen && (
            <div style={{
              display: 'flex',
              flexDirection: 'column',
              gap: '8px',
              paddingLeft: '4px',
              marginBottom: '10px'
            }}>
              {tasks.map((task: any, idx: number) => {
                const isTaskDone = task.status === 'done';
                const isTaskProgress = task.status === 'in_progress';
                const artifactName = task.output_artifact_path ? task.output_artifact_path.split('/').pop() : '';

                return (
                  <div
                    key={task.id || idx}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: '8px',
                      fontSize: '0.84rem',
                      color: isTaskDone ? '#334155' : (isTaskProgress ? '#0284c7' : '#64748b'),
                      lineHeight: '1.45',
                      whiteSpace: 'nowrap',
                      overflow: 'hidden',
                      minWidth: 0,
                      ...(isTaskProgress ? {
                        background: 'rgba(2, 132, 199, 0.05)',
                        padding: '3px 8px',
                        borderRadius: '6px',
                        margin: '0 -8px'
                      } : {})
                    }}
                  >
                    <div style={{ flexShrink: 0, display: 'flex', alignItems: 'center' }}>
                      {isTaskDone ? (
                        <CheckCircle2 size={14} style={{ color: '#16a34a' }} />
                      ) : isTaskProgress ? (
                        <Loader2 size={14} style={{ color: '#0284c7', animation: 'spin 1.5s linear infinite' }} />
                      ) : (
                        <Clock size={14} style={{ color: '#94a3b8' }} />
                      )}
                    </div>

                    <div style={{
                      flex: 1,
                      minWidth: 0,
                      display: 'flex',
                      alignItems: 'center',
                      overflow: 'hidden',
                      textOverflow: 'ellipsis',
                      whiteSpace: 'nowrap'
                    }}>
                      <span style={{ fontWeight: 600, color: '#1e293b', marginRight: '6px', flexShrink: 0 }}>
                        @{task.assigned_agent || 'specialist'}:
                      </span>
                      <span
                        style={{
                          color: isTaskDone ? '#475569' : (isTaskProgress ? '#0369a1' : '#0f172a'),
                          fontWeight: isTaskProgress ? 600 : 400,
                          overflow: 'hidden',
                          textOverflow: 'ellipsis',
                          whiteSpace: 'nowrap'
                        }}
                        title={task.title}
                      >
                        {cleanTaskTitle(task.title)}
                      </span>
                      {isTaskProgress && (
                        <span
                          style={{
                            marginLeft: '8px',
                            fontSize: '0.70rem',
                            fontWeight: 600,
                            color: '#0284c7',
                            background: 'rgba(2, 132, 199, 0.12)',
                            padding: '1px 6px',
                            borderRadius: '4px',
                            flexShrink: 0
                          }}
                        >
                          Đang thực hiện
                        </span>
                      )}
                    </div>

                    {artifactName && (
                      <button
                        type="button"
                        onClick={() => handlePreviewFile(artifactName)}
                        title={`Xem artifact ${artifactName} trong Living Canvas`}
                        style={{
                          flexShrink: 0,
                          marginLeft: 'auto',
                          padding: '1px 7px',
                          borderRadius: '4px',
                          background: '#f1f5f9',
                          border: '1px solid #e2e8f0',
                          color: '#0369a1',
                          fontSize: '0.74rem',
                          fontWeight: 600,
                          cursor: 'pointer'
                        }}
                      >
                        {artifactName}
                      </button>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}

      {/* Thẻ Card bảng kết quả thực thi (Deliverables) */}
      <div
        style={{
          background: '#ffffff',
          border: '1px solid #e2e8f0',
          borderRadius: '14px',
          padding: '16px 20px',
          margin: '12px 0',
          width: '100%',
          boxSizing: 'border-box',
          boxShadow: '0 1px 3px rgba(0,0,0,0.03)'
        }}
      >
        <div
          style={{
            fontSize: '0.96rem',
            fontWeight: 700,
            color: '#0f172a',
            marginBottom: files.length > 0 ? '14px' : '6px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            flexWrap: 'wrap',
            gap: '8px'
          }}
        >
          <span style={{ wordBreak: 'break-word', overflowWrap: 'break-word', minWidth: 0 }}>
            {isCompleted
              ? `Tài liệu & Deliverables đã hoàn thành (${files.length})`
              : expectedDeliverablesCount > 0
                ? `Tài liệu & Deliverables (${files.length}/${expectedDeliverablesCount})`
                : `Tài liệu & Deliverables (${files.length})`
            }
          </span>
          {isCompleted ? (
            <span
              style={{
                fontSize: '0.74rem',
                fontWeight: 600,
                color: '#16a34a',
                background: 'rgba(22, 163, 74, 0.08)',
                padding: '2px 8px',
                borderRadius: '6px',
                flexShrink: 0
              }}
            >
              ✓ Hoàn tất
            </span>
          ) : files.length > 0 ? (
            <span
              style={{
                fontSize: '0.74rem',
                fontWeight: 600,
                color: '#0284c7',
                background: 'rgba(2, 132, 199, 0.08)',
                padding: '2px 8px',
                borderRadius: '6px',
                display: 'inline-flex',
                alignItems: 'center',
                gap: '4px'
              }}
            >
              <Loader2 size={11} style={{ animation: 'spin 1.5s linear infinite' }} />
              <span>Đang xử lý ({files.length}/{expectedDeliverablesCount})</span>
            </span>
          ) : (
            <span
              style={{
                fontSize: '0.74rem',
                fontWeight: 600,
                color: '#64748b',
                background: 'rgba(100, 116, 139, 0.08)',
                padding: '2px 8px',
                borderRadius: '6px'
              }}
            >
              Đang khởi tạo
            </span>
          )}
        </div>

        {files.length === 0 ? (
          <div
            style={{
              padding: '12px 14px',
              fontSize: '0.84rem',
              color: '#475569',
              background: '#f8fafc',
              borderRadius: '8px',
              border: '1px dashed #cbd5e1',
              display: 'flex',
              alignItems: 'flex-start',
              gap: '10px'
            }}
          >
            <Loader2 size={16} style={{ color: '#0284c7', animation: 'spin 1.5s linear infinite', flexShrink: 0, marginTop: '2px' }} />
            <div style={{ display: 'flex', flexDirection: 'column', gap: '3px' }}>
              {(() => {
                const activeTask = tasks.find((t: any) => t.status === 'in_progress') || (tasks.length > 0 && tasks[0].status === 'todo' ? tasks[0] : null);
                if (activeTask) {
                  const targetDoc = activeTask.output_artifact_path ? activeTask.output_artifact_path.split('/').pop() : 'tài liệu chuyên sâu';
                  return (
                    <>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
                        <span style={{ fontWeight: 600, color: '#1e293b' }}>
                          @{activeTask.assigned_agent || 'Chuyên gia'}:
                        </span>
                        <span style={{ color: '#334155' }}>
                          Đang nghiên cứu &amp; biên soạn
                        </span>
                        <code style={{
                          color: '#0369a1',
                          background: '#e0f2fe',
                          padding: '1px 6px',
                          borderRadius: '4px',
                          fontSize: '0.78rem',
                          fontFamily: 'monospace',
                          fontWeight: 600
                        }}>
                          {targetDoc}
                        </code>
                      </div>
                      <span style={{ fontSize: '0.76rem', color: '#64748b' }}>
                        Mô hình chuyên sâu đang phân tích đa nguồn &amp; tổng hợp dữ liệu (~2-4 phút/bước)...
                      </span>
                    </>
                  );
                }
                return <span>Đội ngũ đang phân tích và chuẩn bị khởi tạo các sản phẩm bàn giao...</span>;
              })()}
            </div>
          </div>
        ) : (
          <>
            {primaryFile ? (
              <div style={{ display: 'flex', flexDirection: 'column' }}>
                {/* Master Deliverable Hero Card */}
                <div
                  onClick={() => handlePreviewFile(primaryFileName)}
                  title={`Xem toàn văn trên Canvas: ${primaryFileName}`}
                  style={{
                    background: 'linear-gradient(135deg, #f0fdf4 0%, #ffffff 100%)',
                    border: '1.5px solid #86efac',
                    borderRadius: '12px',
                    padding: '14px 16px',
                    marginBottom: '12px',
                    boxShadow: '0 2px 8px -2px rgba(16, 185, 129, 0.12)',
                    cursor: 'pointer',
                    transition: 'all 0.15s ease',
                    width: '100%',
                    boxSizing: 'border-box',
                    whiteSpace: 'normal',
                    overflowWrap: 'break-word',
                    wordBreak: 'break-word'
                  }}
                  onMouseEnter={(e) => { e.currentTarget.style.borderColor = '#16a34a'; }}
                  onMouseLeave={(e) => { e.currentTarget.style.borderColor = '#86efac'; }}
                >
                  <div
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      flexWrap: 'wrap',
                      gap: '8px',
                      marginBottom: '8px'
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', flexWrap: 'wrap', gap: '4px 8px', minWidth: 0 }}>
                      <span
                        style={{
                          fontSize: '0.74rem',
                          fontWeight: 700,
                          padding: '3px 8px',
                          borderRadius: '6px',
                          background: '#dcfce7',
                          color: '#15803d',
                          display: 'inline-flex',
                          alignItems: 'center',
                          gap: '4px',
                          flexShrink: 0
                        }}
                      >
                        🌟 Báo cáo hoàn chỉnh
                      </span>
                      <span style={{ fontSize: '0.72rem', fontWeight: 600, color: '#15803d', wordBreak: 'break-word', overflowWrap: 'break-word' }}>
                        • Sản phẩm bàn giao chính
                      </span>
                    </div>

                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexShrink: 0 }}>
                      {primaryFileSize && (
                        <span style={{ fontSize: '0.76rem', color: '#64748b' }}>
                          {primaryFileSize}
                        </span>
                      )}
                      <span
                        style={{
                          fontSize: '0.72rem',
                          fontWeight: 600,
                          color: '#16a34a',
                          background: 'rgba(22, 163, 74, 0.1)',
                          padding: '2px 7px',
                          borderRadius: '6px'
                        }}
                      >
                        ✓ Sẵn sàng
                      </span>
                    </div>
                  </div>

                  <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: '10px', marginTop: '6px', flexWrap: 'wrap' }}>
                    <div style={{ display: 'flex', alignItems: 'flex-start', gap: '10px', minWidth: 0, flex: '1 1 180px' }}>
                      <div
                        style={{
                          width: '34px',
                          height: '34px',
                          borderRadius: '8px',
                          background: '#dcfce7',
                          color: '#16a34a',
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'center',
                          flexShrink: 0,
                          marginTop: '2px'
                        }}
                      >
                        <FileCode size={18} />
                      </div>
                      <div style={{ minWidth: 0, flex: 1 }}>
                        <div
                          style={{
                            fontWeight: 700,
                            color: '#0f172a',
                            fontSize: '0.94rem',
                            wordBreak: 'break-all',
                            overflowWrap: 'anywhere',
                            lineHeight: 1.35
                          }}
                          title={primaryFileName}
                        >
                          {primaryFileName}
                        </div>
                        <div style={{ fontSize: '0.75rem', color: '#64748b', marginTop: '4px', lineHeight: 1.45, wordBreak: 'break-word', overflowWrap: 'break-word' }}>
                          Bản tổng hợp chiến lược &amp; giải pháp hoàn chỉnh cho toàn bộ mục tiêu
                        </div>
                      </div>
                    </div>

                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        handlePreviewFile(primaryFileName);
                      }}
                      title={`Xem toàn văn trên Canvas: ${primaryFileName}`}
                      style={{
                        border: 'none',
                        background: 'rgba(22, 163, 74, 0.1)',
                        color: '#16a34a',
                        width: '28px',
                        height: '28px',
                        borderRadius: '6px',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        cursor: 'pointer',
                        flexShrink: 0,
                        transition: 'all 0.15s ease',
                        alignSelf: 'center',
                        marginTop: '4px'
                      }}
                      onMouseEnter={(e) => { e.currentTarget.style.background = 'rgba(22, 163, 74, 0.2)'; }}
                      onMouseLeave={(e) => { e.currentTarget.style.background = 'rgba(22, 163, 74, 0.1)'; }}
                    >
                      <Eye size={15} />
                    </button>
                  </div>
                </div>

                {/* Collapsible Accordion: Hồ sơ nghiên cứu & Phụ lục */}
                {supportingFiles.length > 0 && (
                  <div style={{ marginTop: '6px', border: '1px solid #e2e8f0', borderRadius: '10px', overflow: 'hidden' }}>
                    <button
                      type="button"
                      onClick={() => setShowSupporting(!showSupporting)}
                      style={{
                        width: '100%',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                        padding: '9px 12px',
                        background: showSupporting ? '#f8fafc' : '#ffffff',
                        border: 'none',
                        cursor: 'pointer',
                        fontSize: '0.82rem',
                        fontWeight: 600,
                        color: '#334155',
                        transition: 'background 0.15s ease'
                      }}
                      onMouseEnter={(e) => { if (!showSupporting) e.currentTarget.style.background = '#f8fafc'; }}
                      onMouseLeave={(e) => { if (!showSupporting) e.currentTarget.style.background = '#ffffff'; }}
                    >
                      <div style={{ display: 'flex', alignItems: 'center', gap: '7px' }}>
                        <FileCode size={14} style={{ color: '#0284c7' }} />
                        <span>Hồ sơ nghiên cứu & Phụ lục ({supportingFiles.length})</span>
                      </div>
                      {showSupporting ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
                    </button>

                    {showSupporting && (
                      <div style={{ borderTop: '1px solid #f1f5f9', background: '#ffffff', padding: '4px 12px' }}>
                        {supportingFiles.map((file: any, idx: number) => {
                          const fName = file.name || file.filename;
                          const fSize = file.size_formatted || (file.size_bytes ? formatFileSize(file.size_bytes) : (file.size ? `${(file.size / 1024).toFixed(1)} KB` : ''));
                          return (
                            <div
                              key={fName || idx}
                              onClick={() => handlePreviewFile(fName)}
                              title={`Xem nội dung file ${fName}`}
                              style={{
                                display: 'flex',
                                alignItems: 'center',
                                justifyContent: 'space-between',
                                padding: '8px 0',
                                borderBottom: idx !== supportingFiles.length - 1 ? '1px solid #f8fafc' : 'none',
                                fontSize: '0.84rem',
                                cursor: 'pointer',
                                transition: 'background 0.12s ease'
                              }}
                              onMouseEnter={(e) => { e.currentTarget.style.background = '#f8fafc'; }}
                              onMouseLeave={(e) => { e.currentTarget.style.background = 'transparent'; }}
                            >
                              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', minWidth: 0, flex: 1 }}>
                                <FileCode size={14} style={{ color: '#64748b', flexShrink: 0 }} />
                                <span style={{ fontWeight: 600, color: '#0284c7', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                                  {fName}
                                </span>
                              </div>
                              {fSize && <span style={{ color: '#64748b', fontSize: '0.78rem', padding: '0 12px' }}>{fSize}</span>}
                              <button
                                type="button"
                                onClick={(e) => { e.stopPropagation(); handlePreviewFile(fName); }}
                                title={`Xem ${fName}`}
                                style={{
                                  border: 'none',
                                  background: 'rgba(2, 132, 199, 0.08)',
                                  color: '#0284c7',
                                  width: '26px',
                                  height: '26px',
                                  borderRadius: '5px',
                                  display: 'flex',
                                  alignItems: 'center',
                                  justifyContent: 'center',
                                  cursor: 'pointer',
                                  flexShrink: 0
                                }}
                              >
                                <Eye size={14} />
                              </button>
                            </div>
                          );
                        })}
                      </div>
                    )}
                  </div>
                )}

                {/* Collapsible Accordion: Biên bản thẩm định nội bộ */}
                {auditFiles.length > 0 && (
                  <div style={{ marginTop: '8px', border: '1px solid #e2e8f0', borderRadius: '10px', overflow: 'hidden' }}>
                    <button
                      type="button"
                      onClick={() => setShowAudit(!showAudit)}
                      style={{
                        width: '100%',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                        padding: '9px 12px',
                        background: showAudit ? '#f8fafc' : '#ffffff',
                        border: 'none',
                        cursor: 'pointer',
                        fontSize: '0.82rem',
                        fontWeight: 600,
                        color: '#334155',
                        transition: 'background 0.15s ease'
                      }}
                      onMouseEnter={(e) => { if (!showAudit) e.currentTarget.style.background = '#f8fafc'; }}
                      onMouseLeave={(e) => { if (!showAudit) e.currentTarget.style.background = '#ffffff'; }}
                    >
                      <div style={{ display: 'flex', alignItems: 'center', gap: '7px' }}>
                        <CheckCircle2 size={14} style={{ color: '#16a34a' }} />
                        <span>Biên bản thẩm định nội bộ ({auditFiles.length})</span>
                      </div>
                      {showAudit ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
                    </button>

                    {showAudit && (
                      <div style={{ borderTop: '1px solid #f1f5f9', background: '#ffffff', padding: '4px 12px' }}>
                        {auditFiles.map((file: any, idx: number) => {
                          const fName = file.name || file.filename;
                          const fSize = file.size_formatted || (file.size_bytes ? formatFileSize(file.size_bytes) : (file.size ? `${(file.size / 1024).toFixed(1)} KB` : ''));
                          return (
                            <div
                              key={fName || idx}
                              onClick={() => handlePreviewFile(fName)}
                              title={`Xem nội dung file ${fName}`}
                              style={{
                                display: 'flex',
                                alignItems: 'center',
                                justifyContent: 'space-between',
                                padding: '8px 0',
                                borderBottom: idx !== auditFiles.length - 1 ? '1px solid #f8fafc' : 'none',
                                fontSize: '0.84rem',
                                cursor: 'pointer',
                                transition: 'background 0.12s ease'
                              }}
                              onMouseEnter={(e) => { e.currentTarget.style.background = '#f8fafc'; }}
                              onMouseLeave={(e) => { e.currentTarget.style.background = 'transparent'; }}
                            >
                              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', minWidth: 0, flex: 1 }}>
                                <CheckCircle2 size={14} style={{ color: '#16a34a', flexShrink: 0 }} />
                                <span style={{ fontWeight: 600, color: '#0284c7', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                                  {fName}
                                </span>
                              </div>
                              {fSize && <span style={{ color: '#64748b', fontSize: '0.78rem', padding: '0 12px' }}>{fSize}</span>}
                              <button
                                type="button"
                                onClick={(e) => { e.stopPropagation(); handlePreviewFile(fName); }}
                                title={`Xem ${fName}`}
                                style={{
                                  border: 'none',
                                  background: 'rgba(22, 163, 74, 0.08)',
                                  color: '#16a34a',
                                  width: '26px',
                                  height: '26px',
                                  borderRadius: '5px',
                                  display: 'flex',
                                  alignItems: 'center',
                                  justifyContent: 'center',
                                  cursor: 'pointer',
                                  flexShrink: 0
                                }}
                              >
                                <Eye size={14} />
                              </button>
                            </div>
                          );
                        })}
                      </div>
                    )}
                  </div>
                )}
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column' }}>
                {files.map((file: any, idx: number) => {
                  const fName = file.name || file.filename;
                  const fSize = file.size_formatted || (file.size_bytes ? formatFileSize(file.size_bytes) : (file.size ? `${(file.size / 1024).toFixed(1)} KB` : ''));

                  return (
                    <div
                      key={fName || idx}
                      onClick={() => handlePreviewFile(fName)}
                      title={`Xem nội dung file ${fName}`}
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                        padding: '10px 0',
                        borderBottom: idx !== files.length - 1 ? '1px solid #f1f5f9' : 'none',
                        fontSize: '0.88rem',
                        cursor: 'pointer',
                        transition: 'background 0.12s ease'
                      }}
                      onMouseEnter={(e) => { e.currentTarget.style.background = '#f8fafc'; }}
                      onMouseLeave={(e) => { e.currentTarget.style.background = 'transparent'; }}
                    >
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', minWidth: 0, flex: 1 }}>
                        <FileCode size={16} style={{ color: '#0284c7', flexShrink: 0 }} />
                        <span
                          style={{
                            fontWeight: 700,
                            color: '#0284c7',
                            overflow: 'hidden',
                            textOverflow: 'ellipsis',
                            whiteSpace: 'nowrap'
                          }}
                        >
                          {fName}
                        </span>
                      </div>

                      {fSize && (
                        <span style={{ color: '#64748b', fontSize: '0.82rem', padding: '0 16px' }}>
                          {fSize}
                        </span>
                      )}

                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          handlePreviewFile(fName);
                        }}
                        title={`Xem ${fName}`}
                        style={{
                          border: 'none',
                          background: 'rgba(22, 163, 74, 0.08)',
                          color: '#16a34a',
                          width: '30px',
                          height: '30px',
                          borderRadius: '6px',
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'center',
                          cursor: 'pointer',
                          transition: 'all 0.15s ease',
                          flexShrink: 0
                        }}
                      >
                        <Eye size={16} />
                      </button>
                    </div>
                  );
                })}
              </div>
            )}

            <div
              style={{
                marginTop: '14px',
                paddingTop: '12px',
                borderTop: '1px solid #f1f5f9',
                fontSize: '0.84rem',
                color: '#64748b',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'flex-start'
              }}
            >
              {isCompleted ? (
                <span>✓ Toàn bộ {files.length} deliverables đã hoàn tất và lưu trữ an toàn</span>
              ) : (
                <span style={{ display: 'inline-flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
                  <Loader2 size={12} style={{ color: '#0284c7', animation: 'spin 1.5s linear infinite', flexShrink: 0 }} />
                  {activeTaskIdx >= 0 && tasks[activeTaskIdx] ? (
                    <span>
                      Đang xử lý bước {activeTaskIdx + 1}/{tasks.length} (@{tasks[activeTaskIdx].assigned_agent || 'specialist'}): {cleanTaskTitle(tasks[activeTaskIdx].title)} (~2-4 phút/bước)... ({files.length} sản phẩm đã sẵn sàng xem)
                    </span>
                  ) : (
                    <span>Đang tiếp tục xử lý các tác vụ tiếp theo... ({files.length} sản phẩm đã sẵn sàng xem)</span>
                  )}
                </span>
              )}
            </div>
          </>
        )}
      </div>
    </div>
  );
}
