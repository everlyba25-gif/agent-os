'use client';

import React, { useEffect, useState, useRef, useCallback, useMemo } from 'react';
import {
  Users, ChevronDown, ChevronUp, Sparkles, Send, Check, X, AlertTriangle,
  FileCode, ShieldCheck, Shield, ArrowLeft, Bot, Terminal,
  Layers, CheckCircle2, Copy, Maximize2, Minimize2, Plus, Edit2, ArrowRight,
  Trash2, UserPlus, Crown, LayoutGrid, Sunrise, PanelLeftClose, PanelLeftOpen,
  PanelRight, PanelRightClose, FileText, Filter, Search, Rocket, Sliders,
  Cpu, MessageSquare, Pin, MoreHorizontal, MoreVertical, CheckCircle, Clock, Database,
  GitBranch, FolderGit2, BarChart3, ChevronRight, ChevronLeft, Menu, Loader2,
  Monitor, ArrowUp, Paperclip, CheckSquare, Eye, ExternalLink, Play, Mail, Globe,
  BookOpen, Hash, Laptop, Bell, SlidersHorizontal
} from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { getApiUrl } from '../../utils/api';
import { AdaptiveWarRoomCanvas } from './AdaptiveWarRoomCanvas';
import GoalSelector, { CrewGoal } from './GoalSelector';
import CreateCrewModal from './CreateCrewModal';
import EditCrewModal from './EditCrewModal';
import ChatCardRenderer from '@/components/chat/cards/ChatCardRenderer';
import type { ApprovalDecision, ChatCardPayload, RoutineDraftCardPayload } from '@/components/chat/cards/types';
import NeedsYouSheet from './NeedsYouSheet';
import BotInspectorDrawer from './BotInspectorDrawer';
import TeamExecutionBoard from './TeamExecutionBoard';
import { useAppModal } from '../AppModalProvider';

// -------------------------------------------------------------
// BOT TEMPLATES CONFIGURATION
// -------------------------------------------------------------
const ENTERPRISE_BOT_TEMPLATES = [
  { id: 'lead_pm', label: 'Chief of Staff', desc: 'Điều phối & phân rã tác vụ', role: 'lead', tag: 'PM', color: '#6366f1' },
  { id: 'tech_lead', label: 'Tech Lead / Architect', desc: 'Kiến trúc & đặc tả kỹ thuật', role: 'lead', tag: 'ARCH', color: '#8b5cf6' },
  { id: 'senior_developer', label: 'Senior Developer', desc: 'Lập trình tính năng & diff patch', role: 'specialist', tag: 'DEV', color: '#0284c7' },
  { id: 'qa_security_reviewer', label: 'QA & Security Reviewer', desc: 'Kiểm thử & audit an ninh', role: 'auditor', tag: 'QA', color: '#10b981' },
  { id: 'technical_writer', label: 'Technical Writer', desc: 'Soạn tài liệu & hướng dẫn', role: 'specialist', tag: 'DOC', color: '#f59e0b' },
  { id: 'figma_bro', label: 'UI/UX Designer', desc: 'Thiết kế giao diện người dùng', role: 'specialist', tag: 'UI', color: '#f43f5e' },
  { id: 'emp_accountant_reviewer', label: 'Accountant AI', desc: 'Đối soát công nợ & chi phí', role: 'specialist', tag: 'FIN', color: '#10b981' },
  { id: 'emp_accountant', label: 'Accountant AI', desc: 'Đối soát công nợ & chi phí', role: 'specialist', tag: 'FIN', color: '#10b981' },
  { id: 'emp_researcher', label: 'Senior Researcher', desc: 'Nghiên cứu công nghệ & dữ liệu', role: 'specialist', tag: 'RES', color: '#ec4899' },
  { id: 'emp_executive_assistant', label: 'Executive Assistant', desc: 'Trợ lý điều hành & vận hành', role: 'specialist', tag: 'OPS', color: '#3b82f6' },
  { id: 'emp_seo_analyst', label: 'SEO & Growth Analyst', desc: 'Phân tích hiệu năng & tối ưu', role: 'specialist', tag: 'GROWTH', color: '#059669' },
  { id: 'emp_sparring_partner', label: "Sparring Partner (Devil's Advocate)", desc: 'Phản biện kiến trúc & rủi ro', role: 'auditor', tag: 'REVIEW', color: '#dc2626' },
];

interface Crew {
  id: string;
  name: string;
  chief_of_staff_id?: string;
  status: string;
  description?: string;
  domain_type?: string;
  created_at?: string;
  members_count?: number;
  goals_count?: number;
  members?: any[];
  latest_goal?: {
    id: string;
    title: string;
    status: string;
    created_at?: string;
  } | null;
}

interface TeamMessage {
  id: string;
  crew_id: string;
  sender_type: string;
  sender_id: string;
  sender_name: string;
  content: string;
  message_type: string;
  created_at?: string;
  mentions?: string[];
  metadata?: any;
  goal_id?: string;
}

interface ActionApproval {
  id: string;
  crew_id: string;
  action_type: string;
  action_payload: any;
  risk_level: string;
  status: string;
  created_at?: string;
  requesting_agent_id?: string;
  goal_id?: string;
}

interface KanbanTask {
  id: number;
  title: string;
  description?: string;
  assigned_agent?: string;
  status: 'todo' | 'in_progress' | 'review' | 'done' | 'blocked';
  output_artifact_path?: string;
  result?: string;
  order_index?: number;
}

interface GoalFileItem {
  name: string;
  label?: string;
  widget_type?: string;
  artifact_key?: string;
  size_bytes?: number;
  modified_at?: number;
  source?: string;
}

interface ChatTurn {
  id: string;
  userMessage: {
    id: string;
    sender_name: string;
    content: string;
    created_at?: string;
  };
  steps: Array<{
    id: string;
    title: string;
    agent: string;
    status: string;
    artifact?: string;
  }>;
  approvals: ActionApproval[];
  narrative: string;
  deliverables: GoalFileItem[];
  isExecuting?: boolean;
}

interface TeamRoomProps {
  onBack?: () => void;
  initialView?: 'room' | 'board';
}

function getTeamOrbGradient(name: string, domain?: string): string {
  const lower = (name + (domain || '')).toLowerCase();
  if (lower.includes('operat') || lower.includes('vận hành') || lower.includes('flight') || lower.includes('hàng không')) {
    return 'radial-gradient(circle at 35% 35%, #60a5fa, #2563eb 60%, #1e40af 100%)';
  }
  if (lower.includes('expense') || lower.includes('chi phí') || lower.includes('tài chính') || lower.includes('finance')) {
    return 'radial-gradient(circle at 35% 35%, #fb923c, #ea580c 60%, #9a3412 100%)';
  }
  if (lower.includes('research') || lower.includes('nghiên cứu') || lower.includes('desk') || lower.includes('strategy')) {
    return 'radial-gradient(circle at 35% 35%, #f472b6, #db2777 60%, #831843 100%)';
  }
  if (lower.includes('fullstack') || lower.includes('develop') || lower.includes('engineer') || lower.includes('software')) {
    return 'radial-gradient(circle at 32% 32%, #38bdf8, #0284c7 55%, #0f172a 100%)';
  }
  if (lower.includes('growth') || lower.includes('marketing') || lower.includes('sale')) {
    return 'radial-gradient(circle at 35% 35%, #34d399, #059669 60%, #064e3b 100%)';
  }
  return 'radial-gradient(circle at 35% 35%, #818cf8, #4f46e5 60%, #312e81 100%)';
}

function formatRelativeTime(dateStr?: string): string {
  if (!dateStr) return 'now';
  try {
    const d = new Date(dateStr);
    const now = new Date();
    const diffMs = now.getTime() - d.getTime();
    const diffMin = Math.floor(diffMs / 60000);
    if (diffMin < 2) return 'now';
    if (diffMin < 60) return `${diffMin}m`;
    const diffHours = Math.floor(diffMin / 60);
    if (diffHours < 24) {
      const h = d.getHours().toString().padStart(2, '0');
      const m = d.getMinutes().toString().padStart(2, '0');
      return `${h}:${m}`;
    }
    const days = Math.floor(diffHours / 24);
    if (days === 1) return 'Hôm qua';
    return `${d.getDate()}/${d.getMonth() + 1}`;
  } catch {
    return 'now';
  }
}

function formatFileSize(bytes?: number): string {
  if (!bytes || bytes <= 0) return '0 B';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function isDeliverableResult(fileName: string): boolean {
  const lower = fileName.toLowerCase();
  // Exclude intermediate evaluation/benchmark test sets
  if (lower.includes('golden_set') || lower.includes('eval_set') || lower.endsWith('.jsonl')) return false;
  // Exclude duplicate/temp notebooks or checkpoints
  if (lower.endsWith('.ipynb') || lower.includes('.checkpoint') || lower.includes('partial')) return false;
  // Exclude internal review/audit reports
  if (lower === 'review_report.md' || lower === 'qa_audit.md' || lower === 'security_review_report.md' || lower.includes('peer_review')) return false;
  // Exclude internal task management/specs files
  if (lower === 'specs.md' || lower === 'specs_content.md' || lower === 'specification.md' || lower === 'todos.json' || lower === 'tasks.json' || lower === 'metadata.json') return false;
  // Exclude temp/cache
  if (lower.includes('.tmp') || lower.includes('cache')) return false;
  return true;
}

function getBotDetails(botId?: string) {
  if (!botId) return { name: 'Specialist Bot', color: '#6366f1', tag: 'BOT', role: 'specialist' };
  const cleanId = botId.replace(/^emp_/, '').replace(/^bot_/, '');
  const found = ENTERPRISE_BOT_TEMPLATES.find(t => t.id === cleanId || t.id === botId);
  if (found) return { name: found.label, color: found.color, tag: found.tag, role: found.role };
  if (cleanId.includes('dev') || cleanId.includes('developer')) {
    return { name: 'Senior Developer', color: '#0284c7', tag: 'DEV', role: 'developer' };
  }
  if (cleanId.includes('tech_lead') || cleanId.includes('architect')) {
    return { name: 'Tech Lead / Architect', color: '#8b5cf6', tag: 'ARCH', role: 'architect' };
  }
  if (cleanId.includes('pm') || cleanId.includes('lead_pm') || cleanId.includes('chief_of_staff')) {
    return { name: 'Chief of Staff', color: '#6366f1', tag: 'PM', role: 'lead' };
  }
  if (cleanId.includes('qa') || cleanId.includes('security')) {
    return { name: 'QA & Security Reviewer', color: '#10b981', tag: 'QA', role: 'auditor' };
  }
  if (cleanId.includes('writer') || cleanId.includes('technical_writer')) {
    return { name: 'Technical Writer', color: '#f59e0b', tag: 'DOC', role: 'writer' };
  }
  if (cleanId.includes('research')) {
    return { name: 'Senior Researcher', color: '#ec4899', tag: 'RES', role: 'researcher' };
  }
  if (cleanId.includes('assistant') || cleanId.includes('ops')) {
    return { name: 'Operations Assistant', color: '#3b82f6', tag: 'OPS', role: 'assistant' };
  }
  if (cleanId.includes('accountant')) {
    return { name: 'Accountant AI', color: '#10b981', tag: 'FIN', role: 'accountant' };
  }
  return { name: botId, color: '#64748b', tag: 'BOT', role: 'specialist' };
}

function getStepIcon(title: string, index: number) {
  const lower = title.toLowerCase();
  if (lower.includes('playbook') || lower.includes('specs') || lower.includes('đặc tả') || lower.includes('yêu cầu')) {
    return (
      <div style={{
        width: '15px', height: '15px', borderRadius: '3px',
        background: '#0f172a', color: '#ffffff',
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        fontSize: '0.6rem', fontWeight: 800, flexShrink: 0
      }}>
        N
      </div>
    );
  }
  if (lower.includes('channel') || lower.includes('message') || lower.includes('trao đổi') || lower.includes('ops-daily')) {
    return (
      <div style={{
        width: '15px', height: '15px', borderRadius: '3px',
        background: '#4a154b', color: '#ffffff',
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        fontSize: '0.6rem', fontWeight: 800, flexShrink: 0
      }}>
        #
      </div>
    );
  }
  if (lower.includes('portal') || lower.includes('browser') || lower.includes('turns') || lower.includes('mcp')) {
    return <Monitor size={14} style={{ color: '#64748b', flexShrink: 0 }} />;
  }
  if (lower.includes('connecting') || lower.includes('passengers') || lower.includes('rebooking') || lower.includes('drive')) {
    return <Globe size={14} style={{ color: '#10b981', flexShrink: 0 }} />;
  }
  if (lower.includes('lập trình') || lower.includes('code') || lower.includes('patch') || lower.includes('diff')) {
    return <Terminal size={14} style={{ color: '#0284c7', flexShrink: 0 }} />;
  }
  if (lower.includes('kiểm thử') || lower.includes('qa') || lower.includes('bảo mật') || lower.includes('audit')) {
    return <ShieldCheck size={14} style={{ color: '#10b981', flexShrink: 0 }} />;
  }
  if (lower.includes('tài liệu') || lower.includes('hướng dẫn') || lower.includes('readme') || lower.includes('release')) {
    return <BookOpen size={14} style={{ color: '#f59e0b', flexShrink: 0 }} />;
  }
  if (lower.includes('benchmark') || lower.includes('đối chuẩn') || lower.includes('chỉ số')) {
    return <BarChart3 size={14} style={{ color: '#8b5cf6', flexShrink: 0 }} />;
  }
  return <FileText size={14} style={{ color: '#64748b', flexShrink: 0 }} />;
}

export default function TeamRoom({ onBack, initialView = 'room' }: TeamRoomProps) {
  const { showConfirm, showAlert } = useAppModal();

  // -------------------------------------------------------------
  // STATE: Crews & Navigation
  // -------------------------------------------------------------
  const [crews, setCrews] = useState<Crew[]>([]);
  const [activeCrewId, setActiveCrewId] = useState<string>(() => {
    if (typeof window !== 'undefined') {
      const saved = localStorage.getItem('team_workspace_active_crew') || sessionStorage.getItem('team_workspace_active_crew');
      if (saved) return saved;
    }
    return '';
  });

  const activeCrew = crews.find(c => c.id === activeCrewId) || (crews.length > 0 ? crews[0] : null);
  const [searchQuery, setSearchQuery] = useState('');

  // Sessions (Goals)
  const [goals, setGoals] = useState<CrewGoal[]>([]);
  const [activeGoalId, setActiveGoalId] = useState<string>('');
  const [adHocGoal, setAdHocGoal] = useState<CrewGoal | null>(null);
  const activeGoal = goals.find(g => g.id === activeGoalId) || (adHocGoal?.id === activeGoalId ? adHocGoal : null) || (goals.length > 0 ? goals[0] : null);

  // Real Dynamic Tasks & Files for Active Goal
  const [tasks, setTasks] = useState<KanbanTask[]>([]);
  const [goalFiles, setGoalFiles] = useState<GoalFileItem[]>([]);

  // File Preview Modal State (Click ANY file to view content)
  const [previewFile, setPreviewFile] = useState<{
    name: string;
    content: string;
    loading: boolean;
  } | null>(null);

  // Messages & Approvals
  const [messages, setMessages] = useState<TeamMessage[]>([]);
  const [approvals, setApprovals] = useState<ActionApproval[]>([]);
  const [crewMembers, setCrewMembers] = useState<any[]>([]);

  // Modals & Panels
  const [isCreateCrewOpen, setIsCreateCrewOpen] = useState(false);
  const [isEditCrewOpen, setIsEditCrewOpen] = useState(false);

  // Left Panel State (Panel 1: Danh sách Teams & Sessions) - Có thể thu hẹp/mở rộng
  const [isLeftPanelCollapsed, setIsLeftPanelCollapsed] = useState<boolean>(false);
  const [leftPanelWidth, setLeftPanelWidth] = useState<number>(280);
  const [isLeftDragging, setIsLeftDragging] = useState<boolean>(false);

  // Right Panel State (Panel 3: Canvas / Báo cáo & Files) - DEFAULT THU HẸP
  const [isRightPanelOpen, setIsRightPanelOpen] = useState<boolean>(false);
  const [isNeedsYouOpen, setIsNeedsYouOpen] = useState<boolean>(false);
  const [needsYouCount, setNeedsYouCount] = useState<number>(0);
  const [isInspectorOpen, setIsInspectorOpen] = useState<boolean>(false);
  const [openbotCards, setOpenbotCards] = useState<ChatCardPayload[]>([]);
  const [maximizedPanel, setMaximizedPanel] = useState<'none' | 'middle' | 'right'>('none');
  const [splitRatio, setSplitRatio] = useState<number>(58);
  const [canvasRefreshTrigger, setCanvasRefreshTrigger] = useState(0);
  const [canvasActiveTabId, setCanvasActiveTabId] = useState<string | undefined>('brief');
  const [isDragging, setIsDragging] = useState(false);
  const splitAreaRef = useRef<HTMLDivElement>(null);

  // Input & Execution state
  const [inputText, setInputText] = useState('');
  const [sending, setSending] = useState(false);
  const [isWaitingForBots, setIsWaitingForBots] = useState<boolean>(false);
  const [elapsedSeconds, setElapsedSeconds] = useState<number>(0);
  const chatScrollRef = useRef<HTMLDivElement>(null);

  // Kanban view mode (hidden by default per Requirement 4)
  const [viewMode, setViewMode] = useState<'room' | 'board'>(initialView);

  // Steps Collapse / Expand State per Turn (Hình 1: Có thể thu hẹp/mở rộng bằng 1 button nhóm group)
  const [collapsedStepTurns, setCollapsedStepTurns] = useState<Record<string, boolean>>({});
  const toggleStepsCollapse = (turnId: string) => {
    setCollapsedStepTurns(prev => ({
      ...prev,
      [turnId]: !prev[turnId]
    }));
  };

  const [isTasksOpen, setIsTasksOpen] = useState<boolean>(true);

  // Listen to open-warroom custom event from Chatbot or other components
  useEffect(() => {
    const handleOpenWarRoom = (e: any) => {
      const detail = e.detail;
      if (detail?.crewId) {
        const resolved = detail.crewId === 'software_crew' || detail.crewId === 'Fullstack Engineering Team'
          ? 'crew_default'
          : detail.crewId;
        setActiveCrewId(resolved);
        if (typeof window !== 'undefined') {
          localStorage.setItem('team_workspace_active_crew', resolved);
        }
      }
      if (detail?.goalId) {
        setActiveGoalId(detail.goalId);
        if (!detail?.crewId) {
          fetch(getApiUrl(`/api/v1/crews/crew_default/goals/${detail.goalId}`))
            .then(r => {
              if (r.ok) {
                setActiveCrewId('crew_default');
                localStorage.setItem('team_workspace_active_crew', 'crew_default');
              }
            })
            .catch(() => {});
        }
      }
    };

    // Check URL parameters and pathname on mount
    if (typeof window !== 'undefined') {
      const parts = window.location.pathname.split('/').filter(Boolean);
      if (parts[0] === 'teams') {
        if (parts[1]) {
          const resolved = parts[1] === 'software_crew' || parts[1] === 'Fullstack Engineering Team'
            ? 'crew_default'
            : parts[1];
          setActiveCrewId(resolved);
          localStorage.setItem('team_workspace_active_crew', resolved);
        }
        if (parts[2]) {
          setActiveGoalId(parts[2]);
        }
      }
      const params = new URLSearchParams(window.location.search);
      const crewParam = params.get('crew_id');
      const goalParam = params.get('goal_id');
      if (crewParam) {
        const resolved = crewParam === 'software_crew' || crewParam === 'Fullstack Engineering Team'
          ? 'crew_default'
          : crewParam;
        setActiveCrewId(resolved);
        localStorage.setItem('team_workspace_active_crew', resolved);
      }
      if (goalParam) {
        setActiveGoalId(goalParam);
      }
    }

    window.addEventListener('open-warroom', handleOpenWarRoom);
    return () => window.removeEventListener('open-warroom', handleOpenWarRoom);
  }, []);

  // Sync active crew & goal to URL path
  useEffect(() => {
    if (typeof window === 'undefined') return;
    if (window.location.pathname.startsWith('/teams')) {
      let targetPath = '/teams';
      if (activeCrewId) {
        targetPath += `/${activeCrewId}`;
        if (activeGoalId) {
          targetPath += `/${activeGoalId}`;
        }
      }
      if (window.location.pathname !== targetPath) {
        window.history.replaceState(null, '', targetPath);
      }
    }
  }, [activeCrewId, activeGoalId]);

  // -------------------------------------------------------------
  // FETCH: Crews List (Tự động retry & self-healing nếu server restart)
  // -------------------------------------------------------------
  const fetchCrews = useCallback(async () => {
    try {
      const res = await fetch(getApiUrl('/api/v1/crews'));
      if (res.ok) {
        const data: Crew[] = await res.json();
        if (Array.isArray(data)) {
          setCrews(data);
          if (data.length > 0) {
            setActiveCrewId(prev => {
              if (prev && data.some(c => c.id === prev)) return prev;
              const saved = typeof window !== 'undefined'
                ? (sessionStorage.getItem('team_workspace_active_crew') || localStorage.getItem('team_workspace_active_crew'))
                : null;
              if (saved && data.some(c => c.id === saved)) return saved;
              return data[0].id;
            });
          }
        }
      }
    } catch (err) {
      console.error('Error fetching crews:', err);
    }
  }, []);

  useEffect(() => {
    fetchCrews();
    // Tự động retry mỗi 2s nếu danh sách rỗng, hoặc 8s định kỳ để cập nhật
    const interval = setInterval(() => {
      fetchCrews();
    }, crews.length === 0 ? 2000 : 8000);
    return () => clearInterval(interval);
  }, [fetchCrews, crews.length]);

  const handleSelectCrew = (crewId: string) => {
    setActiveCrewId(crewId);
    setActiveGoalId('');
    setTasks([]);
    setGoalFiles([]);
    setMessages([]);
    setIsWaitingForBots(false);
    isAtBottomRef.current = true;
    setShowScrollDownBtn(false);
    if (typeof window !== 'undefined') {
      sessionStorage.setItem('team_workspace_active_crew', crewId);
      localStorage.setItem('team_workspace_active_crew', crewId);
    }
  };

  // -------------------------------------------------------------
  // FETCH: Goals (Sessions) for Active Crew
  // -------------------------------------------------------------
  const fetchGoals = useCallback(async () => {
    if (!activeCrewId) return;
    try {
      const res = await fetch(getApiUrl(`/api/v1/crews/${activeCrewId}/goals?limit=30&exclude_chat=true`));
      if (res.ok) {
        const list: CrewGoal[] = await res.json();
        // Lọc bỏ mục tiêu ủy quyền từ Chatbot (chỉ lưu trong recents của Chatbot)
        const teamDirectGoals = list.filter(g => 
          !g.metadata?.is_chat_delegated && 
          g.metadata?.source !== 'chat' && 
          g.metadata?.origin_agent !== 'default' &&
          !g.id.startsWith('chat_')
        );
        teamDirectGoals.sort((a, b) => {
          const tA = a.created_at ? new Date(a.created_at).getTime() : 0;
          const tB = b.created_at ? new Date(b.created_at).getTime() : 0;
          return tB - tA;
        });
        setGoals(teamDirectGoals);
        if (teamDirectGoals.length > 0) {
          setActiveGoalId(prev => (prev && (teamDirectGoals.some(g => g.id === prev) || prev.startsWith('goal_'))) ? prev : teamDirectGoals[0].id);
        } else {
          setActiveGoalId(prev => prev || '');
        }
      }
    } catch (err) {
      console.error('Error fetching crew goals:', err);
    }
  }, [activeCrewId]);

  useEffect(() => {
    fetchGoals();
  }, [fetchGoals]);

  // Nếu activeGoalId là goal ủy quyền từ chat (không nằm trong recents của Team Workspace), tải chi tiết để hiển thị nếu cần
  useEffect(() => {
    if (!activeGoalId || !activeCrewId) {
      setAdHocGoal(null);
      return;
    }
    if (goals.some(g => g.id === activeGoalId)) {
      setAdHocGoal(null);
      return;
    }
    let cancelled = false;
    fetch(getApiUrl(`/api/v1/crews/${activeCrewId}/goals/${activeGoalId}`))
      .then(res => res.ok ? res.json() : null)
      .then(data => {
        if (!cancelled && data && data.id) {
          setAdHocGoal(data);
        }
      })
      .catch(() => {});
    return () => { cancelled = true; };
  }, [activeGoalId, activeCrewId, goals]);

  // -------------------------------------------------------------
  // FETCH: Real Dynamic Files for Active Goal
  // -------------------------------------------------------------
  const fetchGoalFiles = useCallback(async () => {
    if (!activeCrewId || !activeGoalId) {
      setGoalFiles([]);
      return;
    }
    try {
      const res = await fetch(getApiUrl(`/api/v1/crews/${activeCrewId}/goals/${activeGoalId}/files`));
      if (res.ok) {
        const data = await res.json();
        const files: GoalFileItem[] = data.files || [];
        setGoalFiles(prev => {
          if (prev.length === files.length) {
            const hasChange = files.some((f, idx) => prev[idx]?.name !== f.name || prev[idx]?.size_bytes !== f.size_bytes);
            if (!hasChange) return prev;
          }
          return files;
        });
      }
    } catch (err) {
      console.error('Error fetching goal files:', err);
    }
  }, [activeCrewId, activeGoalId]);

  useEffect(() => {
    fetchGoalFiles();
  }, [fetchGoalFiles]);

  // -------------------------------------------------------------
  // FETCH: Tasks for Active Goal
  // -------------------------------------------------------------
  const fetchTasks = useCallback(async () => {
    if (!activeCrewId || !activeGoalId) {
      setTasks([]);
      return;
    }
    try {
      const res = await fetch(getApiUrl(`/api/v1/crews/${activeCrewId}/goals/${activeGoalId}/tasks`));
      if (res.ok) {
        const data = await res.json();
        const list: KanbanTask[] = Array.isArray(data) ? data : (data.tasks || []);
        setTasks(prev => {
          if (prev.length === list.length) {
            const hasChange = list.some((t, idx) => {
              const p = prev[idx];
              return !p || p.id !== t.id || p.status !== t.status || p.result !== t.result;
            });
            if (!hasChange) return prev;
          }
          return list;
        });
        if (list.length > 0) {
          const allDone = list.every((t: KanbanTask) => t.status === 'done');
          if (allDone) {
            setIsWaitingForBots(false);
            setCanvasRefreshTrigger(prev => prev + 1);
          }
        }
      }
    } catch (err) {
      console.error('Error fetching goal tasks:', err);
    }
  }, [activeCrewId, activeGoalId]);

  useEffect(() => {
    fetchTasks();
  }, [fetchTasks]);

  // -------------------------------------------------------------
  // FETCH: Crew Members
  // -------------------------------------------------------------
  const fetchCrewMembers = useCallback(async () => {
    if (!activeCrewId) return;
    try {
      const res = await fetch(getApiUrl(`/api/v1/crews/${activeCrewId}/members`));
      if (res.ok) {
        const list = await res.json();
        setCrewMembers(list);
      }
    } catch (err) {
      console.error('Error fetching crew members:', err);
    }
  }, [activeCrewId]);

  useEffect(() => {
    fetchCrewMembers();
  }, [fetchCrewMembers]);

  // -------------------------------------------------------------
  // FETCH: Messages & Approvals (Live Polling every 1.5s when executing)
  // -------------------------------------------------------------
  useEffect(() => {
    if (!activeCrewId) return;

    const pollData = async () => {
      try {
        const [msgRes, appRes] = await Promise.all([
          fetch(getApiUrl(`/api/v1/crews/${activeCrewId}/messages?limit=100`)),
          fetch(getApiUrl(`/api/v1/crews/${activeCrewId}/approvals`))
        ]);
        if (msgRes.ok) {
          const msgs: TeamMessage[] = await msgRes.json();
          setMessages(prev => {
            if (prev.length === msgs.length) {
              const hasChange = msgs.some((m, idx) => {
                const p = prev[idx];
                return !p || p.id !== m.id || p.content !== m.content;
              });
              if (!hasChange) return prev;
            }
            return msgs;
          });
        }
        if (appRes.ok) {
          const apps: ActionApproval[] = await appRes.json();
          setApprovals(prev => {
            if (prev.length === apps.length) {
              const hasChange = apps.some((a, idx) => prev[idx]?.status !== a.status);
              if (!hasChange) return prev;
            }
            return apps;
          });
        }
      } catch (err) {
        console.error('Error polling crew messages:', err);
      }
    };

    pollData();
    const intervalTime = isWaitingForBots ? 1500 : 4000;
    const interval = setInterval(() => {
      pollData();
      if (activeGoalId) {
        fetchTasks();
        fetchGoalFiles();
      }
    }, intervalTime);

    return () => clearInterval(interval);
  }, [activeCrewId, activeGoalId, isWaitingForBots, fetchTasks, fetchGoalFiles]);

  // Live timer during execution
  useEffect(() => {
    let timer: NodeJS.Timeout | null = null;
    if (isWaitingForBots) {
      timer = setInterval(() => {
        setElapsedSeconds(prev => prev + 1);
      }, 1000);
    } else {
      setElapsedSeconds(0);
    }
    return () => {
      if (timer) clearInterval(timer);
    };
  }, [isWaitingForBots]);

  // -------------------------------------------------------------
  // SMART CHAT SCROLLING (KHÔNG TỰ ĐỘNG CUỘN XUỐNG KHI USER ĐANG CUỘN LÊN ĐỌC)
  // -------------------------------------------------------------
  const isAtBottomRef = useRef<boolean>(true);
  const [showScrollDownBtn, setShowScrollDownBtn] = useState<boolean>(false);

  const handleChatScroll = useCallback(() => {
    if (!chatScrollRef.current) return;
    const { scrollTop, scrollHeight, clientHeight } = chatScrollRef.current;
    const distanceToBottom = scrollHeight - scrollTop - clientHeight;
    // Nếu khoảng cách đến đáy < 80px -> người dùng đang ở cuối
    const atBottom = distanceToBottom < 80;
    isAtBottomRef.current = atBottom;
    setShowScrollDownBtn(distanceToBottom > 120);
  }, []);

  // Cuộn xuống cuối (chỉ gọi chủ động hoặc khi người dùng đã ở sẵn đáy)
  const scrollToBottom = useCallback((smooth = true) => {
    if (chatScrollRef.current) {
      chatScrollRef.current.scrollTo({
        top: chatScrollRef.current.scrollHeight,
        behavior: smooth ? 'smooth' : 'auto'
      });
    }
  }, []);

  // CHỈ TỰ ĐỘNG CUỘN KHI USER ĐANG Ở SẴN ĐÁY (isAtBottomRef === true)
  // Nếu user đang cuộn lên để đọc, TUYỆT ĐỐI KHÔNG TỰ ĐỘNG KÉO XUỐNG!
  useEffect(() => {
    if (isAtBottomRef.current) {
      scrollToBottom(true);
    }
  }, [messages, tasks, scrollToBottom]);

  // -------------------------------------------------------------
  // OPEN REAL ARTIFACT FILE TO VIEW
  // -------------------------------------------------------------
  const handleOpenFile = async (fileName: string) => {
    if (!activeCrewId) return;
    const targetGoal = activeGoalId || (goals.length > 0 ? goals[0].id : '');
    if (!targetGoal) return;

    setPreviewFile({ name: fileName, content: '', loading: true });
    try {
      const res = await fetch(getApiUrl(`/api/v1/crews/${activeCrewId}/goals/${targetGoal}/artifacts/${encodeURIComponent(fileName)}`));
      if (res.ok) {
        const data = await res.json();
        setPreviewFile({
          name: fileName,
          content: data.content || 'Tài liệu trống.',
          loading: false
        });
      } else {
        setPreviewFile({
          name: fileName,
          content: 'Không thể đọc nội dung file từ workspace.',
          loading: false
        });
      }
    } catch (err) {
      console.error('Error reading artifact file:', err);
      setPreviewFile({
        name: fileName,
        content: 'Lỗi trong quá trình đọc file.',
        loading: false
      });
    }
  };

  // -------------------------------------------------------------
  // SUBMIT PROMPT TO TEAM:
  // - Nếu chưa có session (bấm + tạo mới mục tiêu): Khởi tạo Goal mới.
  // - Nếu đang ở trong một session: Giao tiếp hỏi - đáp liên tục trong cùng session,
  //   KHÔNG tạo session mới trên thanh Recent Sessions!
  // -------------------------------------------------------------
  const handleSendPrompt = async (customPrompt?: string) => {
    const text = (customPrompt || inputText).trim();
    if (!text || !activeCrewId || sending) return;

    // ── OpenBot Chat-First Slash Commands ─────────────────────────────
    if (text.toLowerCase().startsWith('/routine')) {
      const sentence = text.replace(/^\/routine\s*/i, '').trim() || 'Every weekday at 9am send the team summary';
      setInputText('');
      try {
        const res = await fetch(getApiUrl('/api/v1/cron/parse'), {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ sentence }),
        });
        const data = await res.json();
        if (data.outcome === 'ready' && data.draft) {
          const card: RoutineDraftCardPayload = {
            type: 'routine_draft',
            title: data.draft.title || sentence.slice(0, 60),
            what: data.draft.what || sentence,
            starts: data.draft.starts || data.draft.cron_expression || '0 9 * * *',
            does: data.draft.does === 'tell_only' ? 'tell_only' : 'act',
            until: data.draft.until === 'when_met' ? 'when_met' : 'stopped',
            status: 'draft',
          };
          setOpenbotCards(prev => [...prev, card]);
        } else {
          setOpenbotCards(prev => [...prev, {
            type: 'ask_person',
            questionId: `routine_err_${Date.now()}`,
            botName: 'Routines',
            question: data.detail || 'Chưa thể tạo routine từ câu này.',
            context: `Outcome: ${data.outcome || 'refused'}`,
            options: ['/routine Every weekday at 9am send summary'],
          }]);
        }
      } catch {
        setOpenbotCards(prev => [...prev, {
          type: 'ask_person',
          questionId: `routine_net_${Date.now()}`,
          botName: 'Routines',
          question: 'Không gọi được API /api/v1/cron/parse. Hãy kiểm tra backend đang chạy.',
        }]);
      }
      return;
    }

    if (text.toLowerCase().startsWith('/approve-mode')) {
      setInputText('');
      try {
        const snapRes = await fetch(getApiUrl(`/api/v1/approvals/policy?crew_id=${encodeURIComponent(activeCrewId)}`));
        const snap = snapRes.ok ? await snapRes.json() : { mode: 'manual', ask_before: 'risky' };
        const currentMode = snap.mode === 'auto' ? 'auto' : 'manual';
        const nextMode = currentMode === 'manual' ? 'auto' : 'manual';
        setOpenbotCards(prev => [...prev, {
          type: 'bot_config_diff',
          changeId: `cfg_mode_${Date.now()}_${nextMode}`,
          title: `Đổi Approval Mode của ${activeCrew?.name || 'Crew'}`,
          summary: nextMode === 'auto'
            ? 'Bật Auto mode sẽ tự duyệt thao tác gửi/sửa thông thường sau safety check.'
            : 'Chuyển về Manual mode sẽ luôn hỏi trước mọi hành động cần duyệt.',
          loosensSafety: nextMode === 'auto',
          rows: [{ field: 'Approval mode', before: currentMode, after: nextMode }],
          status: 'pending',
        }]);
      } catch {
        setOpenbotCards(prev => [...prev, {
          type: 'ask_person',
          questionId: `mode_net_${Date.now()}`,
          botName: 'Approvals',
          question: 'Không tải được policy hiện tại từ /api/v1/approvals/policy.',
        }]);
      }
      return;
    }

    setSending(true);
    setIsWaitingForBots(true);
    setElapsedSeconds(0);

    try {
      let targetGoalId = activeGoalId;
      const targetGoal = goals.find(g => g.id === targetGoalId);
      const isNewUnsentSession = targetGoal && (
        !targetGoal.raw_prompt || 
        targetGoal.raw_prompt.trim() === '' || 
        targetGoal.title === 'Mục tiêu mới' || 
        targetGoal.title === 'Phiên làm việc mới' ||
        Boolean(targetGoal.metadata?.is_new_session)
      );

      const title = text.length > 55 ? `${text.slice(0, 55)}...` : text;

      // 1. Session mới: Khởi tạo goal mới hoặc cập nhật session trống hiện tại
      if (!targetGoalId) {
        const goalRes = await fetch(getApiUrl(`/api/v1/crews/${activeCrewId}/goals`), {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            title,
            raw_prompt: text,
            domain_type: activeCrew?.domain_type || 'SOFTWARE_ENGINEERING'
          })
        });

        if (!goalRes.ok) {
          console.error('Failed to create goal');
          setSending(false);
          setIsWaitingForBots(false);
          return;
        }

        const newGoal: CrewGoal = await goalRes.json();
        targetGoalId = newGoal.id;
        setActiveGoalId(newGoal.id);
        setGoals(prev => [newGoal, ...prev.filter(g => g.id !== newGoal.id)]);
        setTasks([]);
        setGoalFiles([]);

        // Decompose initial tasks for the new goal with auto_execute = true
        const decompRes = await fetch(getApiUrl(`/api/v1/crews/${activeCrewId}/goals/${newGoal.id}/tasks/decompose`), {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ auto_execute: true })
        });

        if (decompRes.ok) {
          const decompData = await decompRes.json();
          const createdTasks = decompData.tasks || [];
          setTasks(createdTasks);
        }
      } else if (isNewUnsentSession) {
        // Cập nhật title và raw_prompt cho session trống vừa tạo trong Recents
        fetch(getApiUrl(`/api/v1/crews/${activeCrewId}/goals/${targetGoalId}`), {
          method: 'PATCH',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            title,
            raw_prompt: text,
            metadata: { ...(targetGoal.metadata || {}), is_new_session: false }
          })
        });

        setGoals(prev => prev.map(g => g.id === targetGoalId ? {
          ...g,
          title,
          raw_prompt: text,
          metadata: { ...(g.metadata || {}), is_new_session: false }
        } : g));

        // Phân rã công việc cho goal này
        const decompRes = await fetch(getApiUrl(`/api/v1/crews/${activeCrewId}/goals/${targetGoalId}/tasks/decompose`), {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ auto_execute: true })
        });

        if (decompRes.ok) {
          const decompData = await decompRes.json();
          const createdTasks = decompData.tasks || [];
          setTasks(createdTasks);
        }
      }

      // 2. Thêm ngay User message vào state để hiển thị câu hỏi liền mạch
      const optimisticMsg: TeamMessage = {
        id: `tmsg_user_${Date.now()}`,
        crew_id: activeCrewId,
        sender_type: 'user',
        sender_id: 'user',
        sender_name: 'Product Owner',
        content: text,
        message_type: 'CHAT',
        created_at: new Date().toISOString(),
        goal_id: targetGoalId,
        metadata: { goal_id: targetGoalId }
      };
      setMessages(prev => [...prev, optimisticMsg]);
      if (!customPrompt) setInputText('');

      // 3. Post prompt vào team message bus cho session hiện tại (targetGoalId)
      const msgRes = await fetch(getApiUrl(`/api/v1/crews/${activeCrewId}/messages`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          sender_id: 'user',
          sender_name: 'Product Owner',
          sender_type: 'user',
          content: text,
          message_type: 'CHAT',
          metadata: { goal_id: targetGoalId }
        })
      });

      if (msgRes.ok) {
        const savedMsg = await msgRes.json();
        setMessages(prev => prev.map(m => m.id === optimisticMsg.id ? savedMsg : m));
      }

      fetchTasks();
      fetchGoalFiles();
      isAtBottomRef.current = true;
      setShowScrollDownBtn(false);
      scrollToBottom(true);
    } catch (err) {
      console.error('Failed to submit prompt to team:', err);
    } finally {
      setSending(false);
    }
  };

  const handleStartNewSession = async () => {
    if (!activeCrewId) return;

    // Nếu đã có session mới trống ở đầu danh sách, chỉ cần active nó
    const existingEmpty = goals.find(g => 
      (!g.raw_prompt || g.raw_prompt.trim() === '') && 
      (g.title === 'Mục tiêu mới' || g.title === 'Phiên làm việc mới' || Boolean(g.metadata?.is_new_session))
    );
    if (existingEmpty) {
      setActiveGoalId(existingEmpty.id);
      setTasks([]);
      setGoalFiles([]);
      setInputText('');
      setIsWaitingForBots(false);
      isAtBottomRef.current = true;
      setShowScrollDownBtn(false);
      return;
    }

    try {
      const res = await fetch(getApiUrl(`/api/v1/crews/${activeCrewId}/goals`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          title: 'Mục tiêu mới',
          raw_prompt: '',
          status: 'in_progress',
          domain_type: activeCrew?.domain_type || 'SOFTWARE_ENGINEERING',
          metadata: { is_new_session: true }
        })
      });

      if (res.ok) {
        const newGoal: CrewGoal = await res.json();
        setGoals(prev => [newGoal, ...prev]);
        setActiveGoalId(newGoal.id);
        setTasks([]);
        setGoalFiles([]);
        setInputText('');
        setIsWaitingForBots(false);
        isAtBottomRef.current = true;
        setShowScrollDownBtn(false);
      }
    } catch (err) {
      console.error('Failed to create new session:', err);
    }
  };

  // Session Action Menu State (Hover 3-dots, Copy, Delete)
  const [hoveredSessionId, setHoveredSessionId] = useState<string | null>(null);
  const [activeMenuSessionId, setActiveMenuSessionId] = useState<string | null>(null);
  const [copiedGoalId, setCopiedGoalId] = useState<string | null>(null);
  const sessionMenuRef = useRef<HTMLDivElement>(null);

  // Team Action Menu State (Hover 3-dots, Sửa, Xoá)
  const [hoveredCrewId, setHoveredCrewId] = useState<string | null>(null);
  const [activeMenuCrewId, setActiveMenuCrewId] = useState<string | null>(null);
  const crewMenuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!activeMenuCrewId) return;
    const handleClickOutside = (e: MouseEvent) => {
      if (crewMenuRef.current && !crewMenuRef.current.contains(e.target as Node)) {
        setActiveMenuCrewId(null);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, [activeMenuCrewId]);

  const handleEditCrew = (crew: Crew, e: React.MouseEvent) => {
    e.stopPropagation();
    setActiveMenuCrewId(null);
    if (activeCrewId !== crew.id) {
      handleSelectCrew(crew.id);
    }
    setIsEditCrewOpen(true);
  };

  const handleDeleteCrew = (crewId: string, crewName: string, e: React.MouseEvent) => {
    e.stopPropagation();
    setActiveMenuCrewId(null);

    showConfirm(
      'Xoá Đội ngũ',
      `Bạn có chắc chắn muốn xoá đội ngũ "${crewName}" không? Mọi dữ liệu liên quan đến đội ngũ này sẽ được dọn dẹp an toàn.`,
      async () => {
        try {
          const res = await fetch(getApiUrl(`/api/v1/crews/${crewId}`), {
            method: 'DELETE'
          });
          if (res.ok) {
            setCrews(prev => {
              const remaining = prev.filter(c => c.id !== crewId);
              if (activeCrewId === crewId && remaining.length > 0) {
                handleSelectCrew(remaining[0].id);
              }
              return remaining;
            });
          } else {
            const errData = await res.json().catch(() => ({}));
            showAlert('Lỗi', errData.detail || 'Không thể xoá đội ngũ này.');
          }
        } catch (err) {
          console.error('Failed to delete crew:', err);
          showAlert('Lỗi', 'Đã xảy ra lỗi khi xoá đội ngũ.');
        }
      },
      undefined,
      {
        confirmText: 'Xoá Đội ngũ',
        cancelText: 'Huỷ',
        variant: 'danger'
      }
    );
  };

  useEffect(() => {
    if (!activeMenuSessionId) return;
    const handleClickOutside = (e: MouseEvent) => {
      if (sessionMenuRef.current && !sessionMenuRef.current.contains(e.target as Node)) {
        setActiveMenuSessionId(null);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, [activeMenuSessionId]);

  const handleCopySession = (goal: CrewGoal, e: React.MouseEvent) => {
    e.stopPropagation();
    const textToCopy = goal.raw_prompt || goal.title;
    if (typeof navigator !== 'undefined' && navigator.clipboard) {
      navigator.clipboard.writeText(textToCopy);
    }
    setCopiedGoalId(goal.id);
    setActiveMenuSessionId(null);
    setTimeout(() => setCopiedGoalId(null), 2500);
  };

  const handleDeleteSession = (goalId: string, goalTitle: string, e: React.MouseEvent) => {
    e.stopPropagation();
    setActiveMenuSessionId(null);
    if (!activeCrewId) return;

    showConfirm(
      'Xoá Session',
      `Bạn có chắc chắn muốn xoá session "${goalTitle}" không? Mọi dữ liệu liên quan đến phiên làm việc này sẽ được dọn dẹp an toàn.`,
      async () => {
        try {
          const res = await fetch(getApiUrl(`/api/v1/crews/${activeCrewId}/goals/${goalId}`), {
            method: 'DELETE'
          });
          if (res.ok) {
            setGoals(prev => prev.filter(g => g.id !== goalId));
            if (activeGoalId === goalId) {
              const remaining = goals.filter(g => g.id !== goalId);
              if (remaining.length > 0) {
                setActiveGoalId(remaining[0].id);
              } else {
                handleStartNewSession();
              }
            }
          }
        } catch (err) {
          console.error('Failed to delete session:', err);
        }
      },
      undefined,
      {
        confirmText: 'Xoá Session',
        cancelText: 'Huỷ',
        variant: 'danger'
      }
    );
  };

  const handleResolveApproval = async (
    approvalId: string,
    decision: 'APPROVED' | 'REJECTED' | ApprovalDecision,
    extra?: { botId?: string; actionType?: string }
  ) => {
    if (!activeCrewId) return;
    const isDeny = decision === 'REJECTED' || decision === 'deny';
    const uiStatus = isDeny ? 'REJECTED' : 'APPROVED';
    try {
      const res = await fetch(getApiUrl(`/api/v1/crews/${activeCrewId}/approvals/${approvalId}/resolve`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          decision,
          reviewer_id: 'human_operator',
          session_id: activeGoalId || activeCrewId,
          bot_id: extra?.botId,
          action_type: extra?.actionType,
        })
      });
      if (res.ok) {
        setApprovals(prev => prev.map(a => a.id === approvalId ? { ...a, status: uiStatus } : a));
        fetchTasks();
      }
    } catch (err) {
      console.error('Failed to resolve approval:', err);
    }
  };

  const handleOpenCanvasTab = (tabId: string) => {
    setCanvasActiveTabId(tabId);
    setIsRightPanelOpen(true);
    setCanvasRefreshTrigger(t => t + 1);
  };

  // Draggable Split Divider Handlers
  const handleMouseDown = useCallback((e: React.MouseEvent) => {
    e.preventDefault();
    setIsDragging(true);
  }, []);

  useEffect(() => {
    const handleMouseMove = (e: MouseEvent) => {
      if (!isDragging || !splitAreaRef.current) return;
      const rect = splitAreaRef.current.getBoundingClientRect();
      const newWidth = e.clientX - rect.left;
      const totalWidth = rect.width;
      const ratio = Math.max(35, Math.min(80, (newWidth / totalWidth) * 100));
      setSplitRatio(ratio);
    };

    const handleMouseUp = () => {
      setIsDragging(false);
    };

    if (isDragging) {
      window.addEventListener('mousemove', handleMouseMove);
      window.addEventListener('mouseup', handleMouseUp);
    }
    return () => {
      window.removeEventListener('mousemove', handleMouseMove);
      window.removeEventListener('mouseup', handleMouseUp);
    };
  }, [isDragging]);

  // Left Panel Draggable Split Divider Handlers
  const handleLeftMouseDown = useCallback((e: React.MouseEvent) => {
    e.preventDefault();
    setIsLeftDragging(true);
  }, []);

  useEffect(() => {
    const handleMouseMove = (e: MouseEvent) => {
      if (!isLeftDragging) return;
      const newWidth = Math.max(180, Math.min(480, e.clientX));
      setLeftPanelWidth(newWidth);
    };

    const handleMouseUp = () => {
      setIsLeftDragging(false);
    };

    if (isLeftDragging) {
      window.addEventListener('mousemove', handleMouseMove);
      window.addEventListener('mouseup', handleMouseUp);
    }
    return () => {
      window.removeEventListener('mousemove', handleMouseMove);
      window.removeEventListener('mouseup', handleMouseUp);
    };
  }, [isLeftDragging]);

  // Filtered Teams
  const filteredCrews = useMemo(() => {
    if (!searchQuery.trim()) return crews;
    const q = searchQuery.toLowerCase();
    return crews.filter(c =>
      c.name.toLowerCase().includes(q) ||
      (c.description && c.description.toLowerCase().includes(q))
    );
  }, [crews, searchQuery]);

  // Messages matching current goal session
  const currentGoalMessages = useMemo(() => {
    if (!activeGoal) return [];
    const isNewEmpty = !activeGoal.raw_prompt || 
      activeGoal.raw_prompt.trim() === '' || 
      activeGoal.title === 'Mục tiêu mới' || 
      activeGoal.title === 'Phiên làm việc mới' ||
      Boolean(activeGoal.metadata?.is_new_session);

    return messages.filter(m => {
      if (m.goal_id === activeGoal.id || m.metadata?.goal_id === activeGoal.id) return true;
      if (!isNewEmpty && !m.goal_id && !m.metadata?.goal_id) return true;
      return false;
    });
  }, [messages, activeGoal]);

  // DYNAMIC PROCESS STEPS: Extracted from REAL tasks, agent messages, and artifacts
  const dynamicSteps = useMemo(() => {
    const list: Array<{
      id: string;
      title: string;
      agent: string;
      status: string;
      artifact?: string;
    }> = [];

    // 1. From Kanban decomposed tasks (who did it, what action, result artifact)
    if (tasks.length > 0) {
      tasks.forEach(t => {
        list.push({
          id: `task_${t.id}`,
          title: t.title,
          agent: t.assigned_agent || 'senior_developer',
          status: t.status,
          artifact: t.output_artifact_path ? t.output_artifact_path.split('/').pop() : ''
        });
      });
    }

    // 2. From agent reasoning traces & completed artifact outputs
    currentGoalMessages.forEach(m => {
      if (m.sender_type !== 'user') {
        const traces = m.metadata?.reasoning_trace;
        if (Array.isArray(traces) && traces.length > 0) {
          traces.forEach((tr: string, trIdx: number) => {
            const cleanTitle = tr.replace(/^\d+\.\s*/, '');
            if (!list.some(s => s.title === cleanTitle)) {
              list.push({
                id: `trace_${m.id}_${trIdx}`,
                title: cleanTitle,
                agent: m.sender_id || 'lead_pm',
                status: 'done'
              });
            }
          });
        }

        const artifacts = m.metadata?.output_artifacts;
        if (Array.isArray(artifacts) && artifacts.length > 0) {
          artifacts.forEach((art: string, aIdx: number) => {
            const cleanArt = art.split('/').pop() || art;
            if (!list.some(s => s.artifact === cleanArt)) {
              list.push({
                id: `art_${m.id}_${aIdx}`,
                title: `Hoàn tất và xuất bản tài liệu: ${cleanArt}`,
                agent: m.sender_id || 'specialist',
                status: 'done',
                artifact: cleanArt
              });
            }
          });
        }
      }
    });

    // 3. Fallback: If no tasks decomposed yet but files exist
    if (list.length === 0 && goalFiles.length > 0) {
      goalFiles.forEach((gf, fIdx) => {
        list.push({
          id: `file_${fIdx}`,
          title: `Đã hoàn thành và tạo file: ${gf.name}`,
          agent: 'senior_developer',
          status: 'done',
          artifact: gf.name
        });
      });
    }

    return list;
  }, [tasks, currentGoalMessages, goalFiles]);

  // Narrative text to display: Extracted from actual agent responses
  const narrativeContent = useMemo(() => {
    const agentMsgs = currentGoalMessages.filter(m => m.sender_type !== 'user');
    if (agentMsgs.length > 0) {
      for (let i = agentMsgs.length - 1; i >= 0; i--) {
        const c = agentMsgs[i].content;
        if (c && c.length > 30) return c;
      }
      return agentMsgs[agentMsgs.length - 1].content;
    }
    if (isWaitingForBots) {
      return 'Đội ngũ đang phân tích mục tiêu, kích hoạt các bot chuyên môn và tiến hành tạo tài liệu kết quả...';
    }
    return '';
  }, [currentGoalMessages, isWaitingForBots]);

  // Lọc chỉ giữ lại những tài liệu thực sự là kết quả (loại bỏ file trung gian / temp)
  const finalDeliverables = useMemo(() => {
    const filtered = goalFiles.filter(f => isDeliverableResult(f.name));
    return filtered.length > 0 ? filtered : goalFiles;
  }, [goalFiles]);

  // -------------------------------------------------------------
  // CHAT TURNS (MÔ HÌNH HỎI - ĐÁP CHATBOT DẠNG GEMINI)
  // Nhóm các lượt User hỏi và Team phản hồi liên tục từ trên xuống
  // -------------------------------------------------------------
  const chatTurns = useMemo(() => {
    if (!activeGoal) return [];

    const isNewEmpty = !activeGoal.raw_prompt || 
      activeGoal.raw_prompt.trim() === '' || 
      activeGoal.title === 'Mục tiêu mới' || 
      activeGoal.title === 'Phiên làm việc mới' ||
      Boolean(activeGoal.metadata?.is_new_session);

    // Filter messages for active goal
    const goalMsgs = messages.filter(m => {
      if (m.goal_id === activeGoal.id || m.metadata?.goal_id === activeGoal.id) return true;
      if (!isNewEmpty && !m.goal_id && !m.metadata?.goal_id) return true;
      return false;
    });

    // Tìm tất cả các câu hỏi của người dùng (user messages)
    let userMsgs = goalMsgs.filter(m => m.sender_type === 'user' || m.sender_id === 'user');

    // Nếu đây là session mới và chưa có tin nhắn nào -> trả về rỗng để chatbot trống hoàn toàn
    if (isNewEmpty && userMsgs.length === 0) {
      return [];
    }

    // Nếu trong DB chưa có user message nào, lấy raw_prompt / title của Goal làm lượt hỏi đầu tiên
    if (userMsgs.length === 0) {
      const initialPrompt = (activeGoal.raw_prompt || activeGoal.title || '').trim();
      if (!initialPrompt || initialPrompt === 'Mục tiêu mới' || initialPrompt === 'Phiên làm việc mới') {
        return [];
      }
      userMsgs = [{
        id: `initial_${activeGoal.id}`,
        crew_id: activeGoal.crew_id,
        sender_type: 'user',
        sender_id: 'user',
        sender_name: 'Product Owner',
        content: initialPrompt,
        message_type: 'CHAT',
        created_at: activeGoal.created_at,
        goal_id: activeGoal.id,
        metadata: { goal_id: activeGoal.id }
      }];
    }

    // Sắp xếp các câu hỏi của user theo thời gian tăng dần
    userMsgs.sort((a, b) => {
      const tA = a.created_at ? new Date(a.created_at).getTime() : 0;
      const tB = b.created_at ? new Date(b.created_at).getTime() : 0;
      return tA - tB;
    });

    const turns: ChatTurn[] = [];

    userMsgs.forEach((uMsg, idx) => {
      const isLatestTurn = idx === userMsgs.length - 1;
      const nextUserMsg = userMsgs[idx + 1];

      const uTime = uMsg.created_at ? new Date(uMsg.created_at).getTime() : 0;
      const nextTime = nextUserMsg?.created_at ? new Date(nextUserMsg.created_at).getTime() : Infinity;

      // Tìm các tin nhắn của Agent sinh ra giữa lượt hỏi này và lượt hỏi tiếp theo
      const turnAgentMsgs = goalMsgs.filter(m => {
        if (m.sender_type === 'user' || m.sender_id === 'user') return false;
        if (!m.created_at) return isLatestTurn;
        const mT = new Date(m.created_at).getTime();
        return mT >= uTime && mT < nextTime;
      });

      // 1. Tiến trình các bước (Steps):
      const turnSteps: Array<{
        id: string;
        title: string;
        agent: string;
        status: string;
        artifact?: string;
      }> = [];

      // Trích xuất bước từ reasoning trace & output artifacts của tin nhắn agent trong turn
      turnAgentMsgs.forEach(m => {
        const traces = m.metadata?.reasoning_trace;
        if (Array.isArray(traces) && traces.length > 0) {
          traces.forEach((tr: string, trIdx: number) => {
            const cleanTitle = tr.replace(/^\d+\.\s*/, '');
            if (!turnSteps.some(s => s.title === cleanTitle)) {
              turnSteps.push({
                id: `trace_${m.id}_${trIdx}`,
                title: cleanTitle,
                agent: m.sender_id || 'lead_pm',
                status: 'done'
              });
            }
          });
        }

        const artifacts = m.metadata?.output_artifacts;
        if (Array.isArray(artifacts) && artifacts.length > 0) {
          artifacts.forEach((art: string, aIdx: number) => {
            const cleanArt = art.split('/').pop() || art;
            if (!turnSteps.some(s => s.artifact === cleanArt)) {
              turnSteps.push({
                id: `art_${m.id}_${aIdx}`,
                title: `Hoàn tất và xuất bản tài liệu: ${cleanArt}`,
                agent: m.sender_id || 'specialist',
                status: 'done',
                artifact: cleanArt
              });
            }
          });
        }
      });

      // Nếu là lượt hỏi đầu tiên (Turn 0) và có Kanban tasks, gán các task này vào turn 0
      if (idx === 0 && tasks.length > 0) {
        tasks.forEach(t => {
          if (!turnSteps.some(s => s.title === t.title)) {
            turnSteps.push({
              id: `task_${t.id}`,
              title: t.title,
              agent: t.assigned_agent || 'senior_developer',
              status: t.status,
              artifact: t.output_artifact_path ? t.output_artifact_path.split('/').pop() : ''
            });
          }
        });
      }

      // Nếu turnSteps chưa có và là lượt duy nhất hoặc mới nhất, dùng fallback dynamicSteps
      if (turnSteps.length === 0 && (isLatestTurn || idx === 0)) {
        if (dynamicSteps.length > 0) {
          turnSteps.push(...dynamicSteps);
        }
      }

      // 2. Nội dung giải trình (Narrative) cho turn:
      let turnNarrative = '';
      if (turnAgentMsgs.length > 0) {
        for (let j = turnAgentMsgs.length - 1; j >= 0; j--) {
          const c = turnAgentMsgs[j].content;
          if (c && c.length > 30) {
            turnNarrative = c;
            break;
          }
        }
        if (!turnNarrative && turnAgentMsgs[turnAgentMsgs.length - 1]?.content) {
          turnNarrative = turnAgentMsgs[turnAgentMsgs.length - 1].content;
        }
      } else if (isLatestTurn && isWaitingForBots) {
        turnNarrative = 'Đội ngũ đang phân tích yêu cầu mới, kích hoạt các bot chuyên môn và tiến hành tạo tài liệu kết quả...';
      } else if (idx === 0 && narrativeContent) {
        turnNarrative = narrativeContent;
      }

      // 3. Tài liệu Deliverables của turn:
      const turnArtifactNames = new Set<string>();
      turnAgentMsgs.forEach(m => {
        const arts = m.metadata?.output_artifacts;
        if (Array.isArray(arts)) {
          arts.forEach(a => turnArtifactNames.add(a.split('/').pop() || a));
        }
      });

      let turnDeliverables: GoalFileItem[] = [];
      if (turnArtifactNames.size > 0) {
        turnDeliverables = goalFiles.filter(f =>
          turnArtifactNames.has(f.name) && isDeliverableResult(f.name)
        );
      }
      if (turnDeliverables.length === 0 && (userMsgs.length === 1 || idx === 0)) {
        turnDeliverables = finalDeliverables;
      }

      // 4. Approvals của turn:
      const turnApprovals = approvals.filter(a => {
        if (a.goal_id && a.goal_id !== activeGoal.id) return false;
        if (a.status === 'PENDING' || a.status === 'pending') {
          return isLatestTurn;
        }
        const aT = a.created_at ? new Date(a.created_at).getTime() : 0;
        return aT >= uTime && aT < nextTime;
      });

      turns.push({
        id: `turn_${uMsg.id}`,
        userMessage: {
          id: uMsg.id,
          sender_name: uMsg.sender_name || 'Product Owner',
          content: uMsg.content,
          created_at: uMsg.created_at
        },
        steps: turnSteps,
        approvals: turnApprovals,
        narrative: turnNarrative,
        deliverables: turnDeliverables,
        isExecuting: isLatestTurn && isWaitingForBots
      });
    });

    return turns;
  }, [activeGoal, messages, tasks, goalFiles, approvals, isWaitingForBots, dynamicSteps, narrativeContent, finalDeliverables]);

  // Suggested Prompts based on Team domain
  const suggestedPrompts = useMemo(() => {
    const lower = (activeCrew?.name || '').toLowerCase();
    if (lower.includes('fullstack') || lower.includes('software') || lower.includes('kỹ thuật')) {
      return [
        'Xây dựng chức năng xác thực đa yếu tố (MFA / TOTP) kèm Backup Codes',
        'Phát triển Webhook Event System cho thông báo thanh toán thời gian thực',
        'Tích hợp OAuth2 Google & GitHub Sign-In với JWT Session Management'
      ];
    }
    if (lower.includes('research') || lower.includes('nghiên cứu')) {
      return [
        'Khảo sát và đánh giá kiến trúc multi-agent orchestration mới nhất trong năm 2026',
        'Phân tích benchmark đối chuẩn hiệu năng & chi phí token giữa các LLM top đầu',
        'Nghiên cứu mô hình 3-zone memory containment và an toàn A2A bus'
      ];
    }
    return [
      'Điều phối sự cố trễ chuyến bay và lập danh sách rebooking cho hành khách',
      'Rà soát checklist quy trình ca trực và tự động tổng hợp báo cáo #ops-daily',
      'Đối soát công nợ chi phí vận hành và lập báo cáo tài chính'
    ];
  }, [activeCrew]);

  return (
    <div style={{
      display: 'flex',
      height: '100%',
      width: '100%',
      background: '#ffffff',
      overflow: 'hidden',
      position: 'relative',
      fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif'
    }}>
      {/* ========================================================
          PANEL 1: DANH SÁCH CÁC TEAM (Tham khảo Hình 1)
          Có thể thu hẹp (collapse) và mở rộng (expand / resize)
          ======================================================== */}
      <aside style={{
        width: isLeftPanelCollapsed ? '64px' : `${leftPanelWidth}px`,
        flex: `0 0 ${isLeftPanelCollapsed ? '64px' : `${leftPanelWidth}px`}`,
        height: '100%',
        display: 'flex',
        flexDirection: 'column',
        background: '#ffffff',
        borderRight: '1px solid #e2e8f0',
        boxSizing: 'border-box',
        overflow: 'hidden',
        zIndex: 20,
        position: 'relative',
        transition: isLeftDragging ? 'none' : 'width 0.2s cubic-bezier(0.16, 1, 0.3, 1), flex 0.2s cubic-bezier(0.16, 1, 0.3, 1)'
      }}>
        {/* Header Panel 1: Single unified 46px header matching Panel 2 */}
        <div style={{
          height: '46px',
          minHeight: '46px',
          maxHeight: '46px',
          padding: isLeftPanelCollapsed ? '0 10px' : '0 12px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: isLeftPanelCollapsed ? 'center' : 'space-between',
          borderBottom: '1px solid #e2e8f0',
          background: '#ffffff',
          boxSizing: 'border-box',
          flexShrink: 0
        }}>
          {isLeftPanelCollapsed ? (
            <button
              type="button"
              onClick={() => setIsLeftPanelCollapsed(false)}
              title="Mở rộng danh sách Teams (Expand)"
              style={{
                width: '30px',
                height: '30px',
                borderRadius: '6px',
                border: '1px solid #e2e8f0',
                background: '#f8fafc',
                color: '#64748b',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                cursor: 'pointer',
                transition: 'all 0.15s ease'
              }}
            >
              <ChevronRight size={16} />
            </button>
          ) : (
            <>
              {/* Bên trái: Nút Back + Tiêu đề Team Workspace + Badge số lượng */}
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', minWidth: 0 }}>
                <button
                  type="button"
                  onClick={() => {
                    if (onBack) onBack();
                    else if (typeof window !== 'undefined') window.dispatchEvent(new CustomEvent('nav_to_console'));
                  }}
                  title="Quay lại Chat Console"
                  style={{
                    width: '28px',
                    height: '28px',
                    borderRadius: '6px',
                    border: '1px solid #e2e8f0',
                    background: '#ffffff',
                    color: '#0f172a',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    cursor: 'pointer',
                    transition: 'all 0.15s ease',
                    flexShrink: 0
                  }}
                >
                  <ArrowLeft size={15} />
                </button>
                <span style={{
                  fontSize: '0.92rem',
                  fontWeight: 700,
                  color: '#0f172a',
                  letterSpacing: '-0.2px',
                  whiteSpace: 'nowrap'
                }}>
                  Team Workspace
                </span>
                <span style={{
                  fontSize: '0.72rem',
                  fontWeight: 600,
                  padding: '1px 6px',
                  borderRadius: '10px',
                  background: 'rgba(99, 102, 241, 0.08)',
                  color: '#4f46e5',
                  flexShrink: 0
                }}>
                  {crews.length}
                </span>
              </div>

              {/* Action buttons: Nút Tạo mới [+] và Nút Thu hẹp Panel (<) */}
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexShrink: 0 }}>
                <button
                  type="button"
                  onClick={() => setIsCreateCrewOpen(true)}
                  title="Tạo Đội ngũ (Team) mới"
                  style={{
                    width: '28px',
                    height: '28px',
                    borderRadius: '6px',
                    border: '1px solid #e2e8f0',
                    background: '#ffffff',
                    color: '#0f172a',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    cursor: 'pointer',
                    transition: 'all 0.15s ease'
                  }}
                >
                  <Plus size={15} />
                </button>

                <button
                  type="button"
                  onClick={() => setIsLeftPanelCollapsed(true)}
                  title="Thu hẹp danh sách Teams (Collapse)"
                  style={{
                    width: '28px',
                    height: '28px',
                    borderRadius: '6px',
                    border: '1px solid #e2e8f0',
                    background: '#f8fafc',
                    color: '#64748b',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    cursor: 'pointer',
                    transition: 'all 0.15s ease'
                  }}
                >
                  <ChevronLeft size={16} />
                </button>
              </div>
            </>
          )}
        </div>

        {/* Body của Panel 1: Khi thu hẹp (collapsed) vs Khi mở rộng (expanded) */}
        {isLeftPanelCollapsed ? (
          <div style={{
            display: 'flex',
            flexDirection: 'column',
            height: 'calc(100% - 56px)',
            justifyContent: 'space-between',
            alignItems: 'center',
            padding: '12px 0 16px'
          }}>
            {/* Danh sách các avatar Orb hình cầu khi thu gọn */}
            <div style={{
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              gap: '12px',
              overflowY: 'auto',
              width: '100%',
              padding: '0 8px'
            }}>
              {crews.map(c => {
                const isSelected = c.id === activeCrew?.id;
                const orbGradient = getTeamOrbGradient(c.name, c.domain_type);
                return (
                  <div
                    key={c.id}
                    onClick={() => handleSelectCrew(c.id)}
                    title={c.name}
                    style={{
                      width: '38px',
                      height: '38px',
                      borderRadius: '50%',
                      background: orbGradient,
                      boxShadow: isSelected
                        ? '0 0 0 2.5px #4f46e5, 0 4px 10px rgba(0,0,0,0.2)'
                        : '0 2px 5px rgba(0,0,0,0.12)',
                      cursor: 'pointer',
                      transition: 'all 0.15s ease',
                      flexShrink: 0
                    }}
                  />
                );
              })}

              <button
                type="button"
                onClick={() => setIsCreateCrewOpen(true)}
                title="Tạo Đội ngũ (Team) mới"
                style={{
                  width: '32px',
                  height: '32px',
                  borderRadius: '50%',
                  border: '1px dashed #cbd5e1',
                  background: '#f8fafc',
                  color: '#64748b',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  cursor: 'pointer',
                  transition: 'all 0.15s ease'
                }}
              >
                <Plus size={16} />
              </button>
            </div>

            {/* Nút quay lại Chat Console ở cuối khi thu gọn */}
            <button
              type="button"
              onClick={() => {
                if (onBack) onBack();
                else if (typeof window !== 'undefined') window.dispatchEvent(new CustomEvent('nav_to_console'));
              }}
              title="Quay lại Chat Console"
              style={{
                width: '32px',
                height: '32px',
                borderRadius: '8px',
                border: '1px solid #e2e8f0',
                background: '#f8fafc',
                color: '#475569',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                cursor: 'pointer'
              }}
            >
              <ArrowLeft size={16} />
            </button>
          </div>
        ) : (
          <>
            {/* Ô Tìm Kiếm Search... (Hình 1) */}
            <div style={{ padding: '12px 14px 8px', flexShrink: 0 }}>
              <div style={{
                position: 'relative',
                display: 'flex',
                alignItems: 'center',
                width: '100%'
              }}>
                <Search
                  size={15}
                  style={{
                    position: 'absolute',
                    left: '12px',
                    color: '#94a3b8',
                    pointerEvents: 'none'
                  }}
                />
                <input
                  type="text"
                  value={searchQuery}
                  onChange={e => setSearchQuery(e.target.value)}
                  placeholder="Search..."
                  style={{
                    width: '100%',
                    padding: '8px 12px 8px 34px',
                    borderRadius: '10px',
                    border: '1px solid #e2e8f0',
                    background: '#f8fafc',
                    color: '#0f172a',
                    fontSize: '0.86rem',
                    outline: 'none',
                    transition: 'all 0.15s ease'
                  }}
                />
                {searchQuery && (
                  <button
                    type="button"
                    onClick={() => setSearchQuery('')}
                    style={{
                      position: 'absolute',
                      right: '10px',
                      border: 'none',
                      background: 'transparent',
                      color: '#94a3b8',
                      cursor: 'pointer',
                      padding: '2px'
                    }}
                  >
                    <X size={13} />
                  </button>
                )}
              </div>
            </div>

            {/* Danh sách các Teams (Hình 1: nửa trên) */}
            <div style={{
              maxHeight: '44%',
              overflowY: 'auto',
              padding: '6px 8px',
              display: 'flex',
              flexDirection: 'column',
              gap: '3px',
              flexShrink: 0
            }}>
              {filteredCrews.length === 0 ? (
                <div style={{
                  padding: '24px 16px',
                  textAlign: 'center',
                  color: '#94a3b8',
                  fontSize: '0.84rem'
                }}>
                  Không tìm thấy team nào
                </div>
              ) : (
                filteredCrews.map(c => {
                  const isSelected = c.id === activeCrew?.id;
                  const orbGradient = getTeamOrbGradient(c.name, c.domain_type);
                  const previewText = c.description || 'Đội ngũ sẵn sàng nhận mục tiêu';

                  return (
                    <div
                      key={c.id}
                      onMouseEnter={() => setHoveredCrewId(c.id)}
                      onMouseLeave={() => setHoveredCrewId(null)}
                      onClick={() => handleSelectCrew(c.id)}
                      style={{
                        position: 'relative',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '12px',
                        padding: '10px 12px',
                        borderRadius: '12px',
                        cursor: 'pointer',
                        background: isSelected ? '#eceef1' : (hoveredCrewId === c.id ? '#f8fafc' : 'transparent'),
                        transition: 'all 0.15s ease',
                        userSelect: 'none'
                      }}
                    >
                      {/* 3D Sphere Avatar */}
                      <div style={{
                        width: '38px',
                        height: '38px',
                        minWidth: '38px',
                        borderRadius: '50%',
                        background: orbGradient,
                        boxShadow: isSelected
                          ? '0 4px 10px rgba(0,0,0,0.18), inset -2px -2px 4px rgba(0,0,0,0.25), inset 2px 2px 5px rgba(255,255,255,0.45)'
                          : '0 2px 5px rgba(0,0,0,0.12), inset -2px -2px 4px rgba(0,0,0,0.2), inset 2px 2px 4px rgba(255,255,255,0.4)',
                        flexShrink: 0
                      }} />

                      <div style={{ flex: 1, minWidth: 0, overflow: 'hidden' }}>
                        <div style={{
                          display: 'flex',
                          alignItems: 'center',
                          marginBottom: '2px'
                        }}>
                          <span style={{
                            fontSize: '0.94rem',
                            fontWeight: isSelected ? 700 : 600,
                            color: '#0f172a',
                            overflow: 'hidden',
                            textOverflow: 'ellipsis',
                            whiteSpace: 'nowrap'
                          }}>
                            {c.name}
                          </span>
                        </div>

                        <div style={{
                          fontSize: '0.8rem',
                          color: isSelected ? '#334155' : '#64748b',
                          overflow: 'hidden',
                          textOverflow: 'ellipsis',
                          whiteSpace: 'nowrap',
                          lineHeight: '1.3'
                        }}>
                          {previewText}
                        </div>
                      </div>

                      {/* Nút 3 chấm dọc - bên phải của tên team */}
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          setActiveMenuCrewId(prev => prev === c.id ? null : c.id);
                        }}
                        title="Tuỳ chọn đội ngũ"
                        style={{
                          width: '26px',
                          height: '26px',
                          borderRadius: '6px',
                          border: 'none',
                          background: activeMenuCrewId === c.id ? '#e2e8f0' : 'transparent',
                          color: activeMenuCrewId === c.id ? '#0f172a' : '#64748b',
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'center',
                          cursor: 'pointer',
                          opacity: (hoveredCrewId === c.id || activeMenuCrewId === c.id) ? 1 : 0,
                          pointerEvents: (hoveredCrewId === c.id || activeMenuCrewId === c.id) ? 'auto' : 'none',
                          transition: 'opacity 0.15s ease, background 0.12s ease',
                          flexShrink: 0
                        }}
                        onMouseEnter={(e) => {
                          e.currentTarget.style.background = '#e2e8f0';
                          e.currentTarget.style.color = '#0f172a';
                        }}
                        onMouseLeave={(e) => {
                          if (activeMenuCrewId !== c.id) {
                            e.currentTarget.style.background = 'transparent';
                            e.currentTarget.style.color = '#64748b';
                          }
                        }}
                      >
                        <MoreVertical size={15} />
                      </button>

                      {/* Dropdown Menu gồm 2 menu items: "Sửa" và "Xoá" */}
                      {activeMenuCrewId === c.id && (
                        <div
                          ref={crewMenuRef}
                          onClick={e => e.stopPropagation()}
                          style={{
                            position: 'absolute',
                            right: '8px',
                            top: '38px',
                            background: '#ffffff',
                            border: '1px solid #e2e8f0',
                            borderRadius: '8px',
                            boxShadow: '0 8px 24px rgba(0, 0, 0, 0.14)',
                            zIndex: 100,
                            minWidth: '130px',
                            overflow: 'hidden',
                            padding: '4px'
                          }}
                        >
                          <button
                            type="button"
                            onClick={(e) => handleEditCrew(c, e)}
                            style={{
                              width: '100%',
                              display: 'flex',
                              alignItems: 'center',
                              gap: '8px',
                              padding: '7px 10px',
                              borderRadius: '6px',
                              border: 'none',
                              background: 'transparent',
                              color: '#1e293b',
                              fontSize: '0.82rem',
                              fontWeight: 500,
                              cursor: 'pointer',
                              textAlign: 'left',
                              transition: 'background 0.12s ease'
                            }}
                            onMouseEnter={(e) => e.currentTarget.style.background = '#f1f5f9'}
                            onMouseLeave={(e) => e.currentTarget.style.background = 'transparent'}
                          >
                            <Edit2 size={14} style={{ color: '#4f46e5', flexShrink: 0 }} />
                            <span>Sửa</span>
                          </button>

                          <button
                            type="button"
                            onClick={(e) => handleDeleteCrew(c.id, c.name, e)}
                            style={{
                              width: '100%',
                              display: 'flex',
                              alignItems: 'center',
                              gap: '8px',
                              padding: '7px 10px',
                              borderRadius: '6px',
                              border: 'none',
                              background: 'transparent',
                              color: '#dc2626',
                              fontSize: '0.82rem',
                              fontWeight: 500,
                              cursor: 'pointer',
                              textAlign: 'left',
                              transition: 'background 0.12s ease'
                            }}
                            onMouseEnter={(e) => e.currentTarget.style.background = '#fef2f2'}
                            onMouseLeave={(e) => e.currentTarget.style.background = 'transparent'}
                          >
                            <Trash2 size={14} style={{ color: '#dc2626', flexShrink: 0 }} />
                            <span>Xoá</span>
                          </button>
                        </div>
                      )}
                    </div>
                  );
                })
              )}
            </div>

            {/* VÙNG MÀU ĐỎ HÌNH 1: DANH SÁCH CÁC SESSION RECENT (TƯƠNG ỨNG TEAM) */}
            <div style={{
              borderTop: '1px solid #e2e8f0',
              display: 'flex',
              flexDirection: 'column',
              flex: 1,
              minHeight: '160px',
              overflow: 'hidden',
              background: '#ffffff'
            }}>
              {/* Header của Recent Sessions */}
              <div style={{
                padding: '10px 14px 6px',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                flexShrink: 0
              }}>
                <span style={{
                  fontSize: '0.74rem',
                  fontWeight: 700,
                  color: '#64748b',
                  textTransform: 'uppercase',
                  letterSpacing: '0.5px'
                }}>
                  Recent Sessions ({goals.length})
                </span>
                <button
                  type="button"
                  onClick={handleStartNewSession}
                  title="Tạo mới session (Mục tiêu mới)"
                  style={{
                    border: 'none',
                    background: 'transparent',
                    color: '#4f46e5',
                    cursor: 'pointer',
                    padding: '2px',
                    display: 'flex',
                    alignItems: 'center'
                  }}
                >
                  <Plus size={14} />
                </button>
              </div>

              {/* Danh sách sessions của team đang chọn */}
              <div style={{
                flex: 1,
                overflowY: 'auto',
                padding: '4px 8px 40px',
                display: 'flex',
                flexDirection: 'column',
                gap: '3px'
              }}>
                {goals.length === 0 ? (
                  <div style={{
                    padding: '24px 12px',
                    textAlign: 'center',
                    color: '#94a3b8',
                    fontSize: '0.8rem'
                  }}>
                    Chưa có session nào
                  </div>
                ) : (
                  goals.map(g => {
                    const isCurrent = g.id === activeGoalId;
                    const isCompleted = g.status === 'completed' || g.progress_percentage === 100;
                    const isHovered = hoveredSessionId === g.id;
                    const isMenuOpen = activeMenuSessionId === g.id;

                    return (
                      <div
                        key={g.id}
                        onMouseEnter={() => setHoveredSessionId(g.id)}
                        onMouseLeave={() => setHoveredSessionId(null)}
                        onClick={() => {
                          setActiveGoalId(g.id);
                          isAtBottomRef.current = true;
                          setShowScrollDownBtn(false);
                          setTimeout(() => scrollToBottom(false), 50);
                        }}
                        style={{
                          position: 'relative',
                          padding: '8px 8px 8px 10px',
                          borderRadius: '8px',
                          cursor: 'pointer',
                          background: isCurrent ? '#eceef1' : (isHovered ? '#f8fafc' : 'transparent'),
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'space-between',
                          gap: '6px',
                          transition: 'background 0.12s ease'
                        }}
                      >
                        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', minWidth: 0, flex: 1 }}>
                          {isCompleted ? (
                            <CheckCircle2 size={15} style={{ color: '#10b981', flexShrink: 0 }} />
                          ) : (
                            <Clock size={15} style={{ color: '#3b82f6', flexShrink: 0 }} />
                          )}
                          <div style={{ minWidth: 0, flex: 1 }}>
                            <div style={{
                              fontSize: '0.82rem',
                              fontWeight: isCurrent ? 700 : 500,
                              color: isCurrent ? '#0f172a' : '#334155',
                              overflow: 'hidden',
                              textOverflow: 'ellipsis',
                              whiteSpace: 'nowrap'
                            }}>
                              {g.title}
                            </div>
                            <div style={{ fontSize: '0.7rem', color: '#94a3b8' }}>
                              {formatRelativeTime(g.created_at)}
                            </div>
                          </div>
                        </div>

                        {/* Nút 3 chấm dọc - chỉ show khi mouse over hoặc menu đang mở */}
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            setActiveMenuSessionId(prev => prev === g.id ? null : g.id);
                          }}
                          title="Tuỳ chọn session"
                          style={{
                            width: '24px',
                            height: '24px',
                            borderRadius: '6px',
                            border: 'none',
                            background: isMenuOpen ? '#e2e8f0' : 'transparent',
                            color: isMenuOpen ? '#0f172a' : '#64748b',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            cursor: 'pointer',
                            opacity: (isHovered || isMenuOpen) ? 1 : 0,
                            pointerEvents: (isHovered || isMenuOpen) ? 'auto' : 'none',
                            transition: 'opacity 0.15s ease, background 0.12s ease',
                            flexShrink: 0
                          }}
                          onMouseEnter={(e) => {
                            e.currentTarget.style.background = '#e2e8f0';
                            e.currentTarget.style.color = '#0f172a';
                          }}
                          onMouseLeave={(e) => {
                            if (!isMenuOpen) {
                              e.currentTarget.style.background = 'transparent';
                              e.currentTarget.style.color = '#64748b';
                            }
                          }}
                        >
                          <MoreVertical size={14} />
                        </button>

                        {/* Dropdown Menu: "Chép", "Xoá" với icon bên trái */}
                        {isMenuOpen && (
                          <div
                            ref={sessionMenuRef}
                            onClick={e => e.stopPropagation()}
                            style={{
                              position: 'absolute',
                              right: '6px',
                              top: '34px',
                              background: '#ffffff',
                              border: '1px solid #e2e8f0',
                              borderRadius: '8px',
                              boxShadow: '0 8px 24px rgba(0, 0, 0, 0.14)',
                              zIndex: 100,
                              minWidth: '130px',
                              overflow: 'hidden',
                              padding: '4px'
                            }}
                          >
                            <button
                              type="button"
                              onClick={(e) => handleCopySession(g, e)}
                              style={{
                                width: '100%',
                                display: 'flex',
                                alignItems: 'center',
                                gap: '8px',
                                padding: '7px 10px',
                                borderRadius: '6px',
                                border: 'none',
                                background: 'transparent',
                                color: '#1e293b',
                                fontSize: '0.82rem',
                                fontWeight: 500,
                                cursor: 'pointer',
                                textAlign: 'left',
                                transition: 'background 0.12s ease'
                              }}
                              onMouseEnter={(e) => e.currentTarget.style.background = '#f1f5f9'}
                              onMouseLeave={(e) => e.currentTarget.style.background = 'transparent'}
                            >
                              <Copy size={14} style={{ color: '#64748b', flexShrink: 0 }} />
                              <span>{copiedGoalId === g.id ? 'Đã sao chép!' : 'Chép'}</span>
                            </button>

                            <button
                              type="button"
                              onClick={(e) => handleDeleteSession(g.id, g.title, e)}
                              style={{
                                width: '100%',
                                display: 'flex',
                                alignItems: 'center',
                                gap: '8px',
                                padding: '7px 10px',
                                borderRadius: '6px',
                                border: 'none',
                                background: 'transparent',
                                color: '#ef4444',
                                fontSize: '0.82rem',
                                fontWeight: 500,
                                cursor: 'pointer',
                                textAlign: 'left',
                                transition: 'background 0.12s ease'
                              }}
                              onMouseEnter={(e) => e.currentTarget.style.background = '#fef2f2'}
                              onMouseLeave={(e) => e.currentTarget.style.background = 'transparent'}
                            >
                              <Trash2 size={14} style={{ color: '#ef4444', flexShrink: 0 }} />
                              <span>Xoá</span>
                            </button>
                          </div>
                        )}
                      </div>
                    );
                  })
                )}
              </div>
            </div>

            {/* Footer Panel 1 */}
            <div style={{
              padding: '12px 16px',
              borderTop: '1px solid #f1f5f9',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              flexShrink: 0,
              background: '#ffffff'
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <div style={{
                  width: '26px',
                  height: '26px',
                  borderRadius: '50%',
                  background: '#e2e8f0',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  fontSize: '0.74rem',
                  fontWeight: 700,
                  color: '#475569'
                }}>
                  PO
                </div>
                <span style={{ fontSize: '0.82rem', fontWeight: 600, color: '#0f172a' }}>
                  Product Owner
                </span>
              </div>

              <button
                type="button"
                onClick={() => {
                  if (activeCrew) {
                    setIsEditCrewOpen(true);
                  }
                }}
                title="Quản lý thành viên & cấu hình Team"
                style={{
                  border: 'none',
                  background: 'transparent',
                  color: '#64748b',
                  cursor: 'pointer',
                  padding: '4px',
                  borderRadius: '6px'
                }}
              >
                <Sliders size={15} />
              </button>
            </div>

            {/* Draggable Divider Handle giữa Panel 1 và Panel 2 */}
            <div
              onMouseDown={handleLeftMouseDown}
              title="Kéo sang trái/phải để thu hẹp/mở rộng panel danh sách teams"
              style={{
                position: 'absolute',
                top: 0,
                right: 0,
                width: '4px',
                height: '100%',
                cursor: 'col-resize',
                zIndex: 30,
                background: isLeftDragging ? '#6366f1' : 'transparent',
                transition: 'background 0.15s ease'
              }}
            />
          </>
        )}
      </aside>

      {/* ========================================================
          PANEL 2 & PANEL 3: KHUNG LÀM VIỆC DẠNG CHATBOT & CANVAS
          ======================================================== */}
      <div
        ref={splitAreaRef}
        style={{
          flex: 1,
          height: '100%',
          display: 'flex',
          overflow: 'hidden',
          minWidth: 0,
          userSelect: isDragging ? 'none' : 'auto',
          cursor: isDragging ? 'col-resize' : 'default'
        }}
      >
        {/* PANEL 2: KHUNG LÀM VIỆC CỦA TEAM DẠNG CHATBOT (HÌNH 2 & 3) */}
        {maximizedPanel !== 'right' && (
          <div style={{
            width: maximizedPanel === 'middle'
              ? '100%'
              : (isRightPanelOpen ? `calc(${splitRatio}% - 4px)` : '100%'),
            flex: maximizedPanel === 'middle'
              ? '1 1 100%'
              : (isRightPanelOpen ? `0 0 calc(${splitRatio}% - 4px)` : '1 1 100%'),
            display: 'flex',
            flexDirection: 'column',
            height: '100%',
            overflow: 'hidden',
            minWidth: 0,
            background: '#ffffff',
            position: 'relative'
          }}>
            {/* Header Panel 2 */}
            <div style={{
              height: '46px',
              minHeight: '46px',
              maxHeight: '46px',
              padding: '0 18px',
              borderBottom: '1px solid #e2e8f0',
              background: '#ffffff',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              gap: '12px',
              flexShrink: 0,
              boxSizing: 'border-box',
              zIndex: 35
            }}>
              {/* Bên trái: Nút mở rộng panel (nếu đang thu hẹp) + Team Avatar & Tên & Chỉnh sửa */}
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px', minWidth: 0 }}>
                {isLeftPanelCollapsed && (
                  <button
                    type="button"
                    onClick={() => setIsLeftPanelCollapsed(false)}
                    title="Mở rộng danh sách Teams (Expand)"
                    style={{
                      width: '28px',
                      height: '28px',
                      borderRadius: '6px',
                      border: '1px solid #e2e8f0',
                      background: '#f8fafc',
                      color: '#4f46e5',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      cursor: 'pointer',
                      transition: 'all 0.15s ease',
                      flexShrink: 0
                    }}
                  >
                    <ChevronRight size={16} />
                  </button>
                )}

                {activeCrew && (
                  <div style={{
                    width: '26px',
                    height: '26px',
                    borderRadius: '50%',
                    background: getTeamOrbGradient(activeCrew.name, activeCrew.domain_type),
                    boxShadow: '0 2px 6px rgba(0,0,0,0.15), inset -2px -2px 4px rgba(0,0,0,0.25), inset 2px 2px 4px rgba(255,255,255,0.4)',
                    flexShrink: 0
                  }} />
                )}

                <div style={{ display: 'flex', flexDirection: 'column', minWidth: 0 }}>
                  <button
                    type="button"
                    onClick={() => setIsEditCrewOpen(true)}
                    title="Nhấp để chỉnh sửa Đội ngũ & Quản lý bots"
                    style={{
                      border: 'none',
                      background: 'transparent',
                      textAlign: 'left',
                      padding: 0,
                      cursor: 'pointer',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '6px'
                    }}
                  >
                    <span style={{
                      fontSize: '0.98rem',
                      fontWeight: 700,
                      color: '#0f172a',
                      overflow: 'hidden',
                      textOverflow: 'ellipsis',
                      whiteSpace: 'nowrap'
                    }}>
                      {activeCrew?.name || 'Chọn một đội ngũ'}
                    </span>
                    <Edit2 size={13} style={{ color: '#94a3b8' }} />
                  </button>

                  <div style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px',
                    fontSize: '0.74rem',
                    color: '#64748b'
                  }}>
                    <span>{crewMembers.length} agents</span>
                  </div>
                </div>
              </div>

              {/* Bên phải Header: Chỉ nút dấu + tạo mới session */}
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexShrink: 0 }}>
                <button
                  type="button"
                  onClick={handleStartNewSession}
                  title="Tạo mới session (Mục tiêu mới)"
                  style={{
                    width: '34px',
                    height: '34px',
                    borderRadius: '8px',
                    border: '1px solid #e2e8f0',
                    background: '#ffffff',
                    color: '#0f172a',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    cursor: 'pointer',
                    transition: 'all 0.15s ease'
                  }}
                >
                  <Plus size={18} />
                </button>
              </div>
            </div>

            {/* CHAT STREAM AREA (CHUẨN HÌNH 2: THẲNG HÀNG, SẠCH SẼ, KHÔNG BORDER THỪA, DYNAMIC REAL FILES) */}
            <div
              ref={chatScrollRef}
              onScroll={handleChatScroll}
              style={{
                flex: 1,
                overflowY: 'auto',
                padding: '24px 28px 44px',
                display: 'flex',
                flexDirection: 'column'
              }}
            >
              <div style={{
                maxWidth: '820px',
                width: '100%',
                margin: '0 auto',
                display: 'flex',
                flexDirection: 'column'
              }}>
                {/* Khi chưa có mục tiêu hoặc session mới chưa có nội dung (Chatbot trống), hiển thị màn hình chào đón và gợi ý prompt */}
                {(!activeGoal || chatTurns.length === 0) && (
                  <div style={{ padding: '40px 0', display: 'flex', flexDirection: 'column', gap: '16px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                      <div style={{
                        width: '44px',
                        height: '44px',
                        borderRadius: '50%',
                        background: getTeamOrbGradient(activeCrew?.name || '', activeCrew?.domain_type),
                        boxShadow: '0 4px 12px rgba(0,0,0,0.15)',
                        flexShrink: 0
                      }} />
                      <div>
                        <div style={{ fontSize: '1.25rem', fontWeight: 700, color: '#0f172a' }}>
                          Giao mục tiêu cho {activeCrew?.name}
                        </div>
                        <div style={{ fontSize: '0.88rem', color: '#64748b' }}>
                          Nhập mục tiêu bên dưới để các bot chuyên môn tự động phân tích, phân công và thực thi hoàn chỉnh.
                        </div>
                      </div>
                    </div>

                    <div style={{ marginTop: '12px', display: 'flex', flexDirection: 'column', gap: '8px' }}>
                      <span style={{ fontSize: '0.8rem', fontWeight: 600, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.5px' }}>
                        Gợi ý mục tiêu khởi đầu
                      </span>
                      {suggestedPrompts.map((p, idx) => (
                        <div
                          key={idx}
                          onClick={() => handleSendPrompt(p)}
                          style={{
                            padding: '10px 14px',
                            borderRadius: '10px',
                            border: '1px solid #e2e8f0',
                            background: '#f8fafc',
                            fontSize: '0.88rem',
                            color: '#1e293b',
                            cursor: 'pointer',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'space-between',
                            transition: 'all 0.15s ease'
                          }}
                        >
                          <span>{p}</span>
                          <ArrowRight size={14} style={{ color: '#4f46e5' }} />
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* CÁC LƯỢT HỎI - ĐÁP CHATBOT DẠNG GEMINI (SHOW CÂU HỎI VÀ ĐÁP LIÊN TỤC TỪ TRÊN XUỐNG DƯỚI) */}
                {activeGoal && chatTurns.length > 0 && chatTurns.map((turn, tIdx) => (
                  <div key={turn.id || tIdx} style={{ display: 'flex', flexDirection: 'column', marginBottom: tIdx === chatTurns.length - 1 ? 0 : '40px' }}>
                    {/* 1. Câu hỏi của User trong lượt này */}
                    <div style={{ marginBottom: '22px' }}>
                      <div style={{
                        display: 'flex',
                        alignItems: 'center',
                        gap: '8px',
                        marginBottom: '6px',
                        fontSize: '0.82rem',
                        color: '#64748b',
                        fontWeight: 500
                      }}>
                        <div style={{
                          width: '18px',
                          height: '18px',
                          borderRadius: '50%',
                          background: '#0284c7',
                          color: '#ffffff',
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'center',
                          fontSize: '0.64rem',
                          fontWeight: 700
                        }}>
                          U
                        </div>
                        <span style={{ fontWeight: 600, color: '#1e293b' }}>
                          {turn.userMessage.sender_name || 'Product Owner'}
                        </span>
                        {turn.userMessage.created_at && (
                          <>
                            <span>•</span>
                            <span>{formatRelativeTime(turn.userMessage.created_at)}</span>
                          </>
                        )}
                      </div>

                      <div style={{
                        fontSize: '1.15rem',
                        fontWeight: 600,
                        color: '#0f172a',
                        lineHeight: '1.45',
                        letterSpacing: '-0.2px'
                      }}>
                        {turn.userMessage.content}
                      </div>
                    </div>

                    {/* 2. Phản hồi của Team cho lượt này */}
                    <div style={{ display: 'flex', flexDirection: 'column' }}>
                      {/* Checklist các bước thực hiện chi tiết (ai làm, làm gì, file kết quả) - Có thể thu hẹp/mở rộng */}
                      {turn.steps.length > 0 && (
                        <div style={{ marginBottom: '18px' }}>
                          {/* Nút bấm nhóm group: Thu hẹp / Mở rộng các bước chi tiết */}
                          <div style={{ marginBottom: collapsedStepTurns[turn.id] ? '4px' : '10px' }}>
                            <button
                              type="button"
                              onClick={() => toggleStepsCollapse(turn.id)}
                              style={{
                                display: 'inline-flex',
                                alignItems: 'center',
                                gap: '6px',
                                padding: '3px 10px',
                                borderRadius: '7px',
                                border: '1px solid #e2e8f0',
                                background: '#f8fafc',
                                color: '#475569',
                                fontSize: '0.78rem',
                                fontWeight: 600,
                                cursor: 'pointer',
                                transition: 'all 0.15s ease'
                              }}
                              onMouseEnter={e => e.currentTarget.style.background = '#f1f5f9'}
                              onMouseLeave={e => e.currentTarget.style.background = '#f8fafc'}
                            >
                              <Sparkles size={12} style={{ color: '#6366f1' }} />
                              <span>{turn.isExecuting ? `Đang xử lý (${turn.steps.length} bước)...` : `Tiến trình xử lý (${turn.steps.length} bước)`}</span>
                              {collapsedStepTurns[turn.id] ? <ChevronDown size={13} /> : <ChevronUp size={13} />}
                            </button>
                          </div>

                          {!collapsedStepTurns[turn.id] && (
                            <div style={{
                              display: 'flex',
                              flexDirection: 'column',
                              gap: '8px',
                              paddingLeft: '2px'
                            }}>
                              {turn.steps.map((s, sIdx) => {
                                const bot = getBotDetails(s.agent);
                                const isDone = s.status === 'done';
                                const isRunning = s.status === 'in_progress';

                                return (
                                  <div
                                    key={s.id || sIdx}
                                    style={{
                                      display: 'flex',
                                      alignItems: 'flex-start',
                                      gap: '10px',
                                      fontSize: '0.82rem',
                                      color: isDone ? '#334155' : (isRunning ? '#0284c7' : '#64748b'),
                                      lineHeight: '1.45'
                                    }}
                                  >
                                    <span style={{ marginTop: '2px', display: 'flex', alignItems: 'center', flexShrink: 0 }}>
                                      {isRunning ? (
                                        <Loader2 size={14} className="animate-spin" style={{ color: '#0284c7' }} />
                                      ) : (
                                        getStepIcon(s.title, sIdx)
                                      )}
                                    </span>

                                    <div style={{ display: 'flex', alignItems: 'center', gap: '7px', flexWrap: 'wrap', flex: 1 }}>
                                      <span style={{
                                        fontSize: '0.68rem',
                                        fontWeight: 600,
                                        padding: '1px 6px',
                                        borderRadius: '4px',
                                        background: `${bot.color}15`,
                                        color: bot.color,
                                        flexShrink: 0
                                      }}>
                                        {bot.name}
                                      </span>

                                      <span style={{ fontWeight: isDone ? 500 : 400 }}>{s.title}</span>

                                      {s.artifact && (
                                        <button
                                          type="button"
                                          onClick={() => handleOpenFile(s.artifact!)}
                                          title="Nhấp để xem nội dung file"
                                          style={{
                                            border: 'none',
                                            background: 'rgba(2, 132, 199, 0.08)',
                                            color: '#0284c7',
                                            padding: '1px 6px',
                                            borderRadius: '4px',
                                            fontSize: '0.74rem',
                                            fontWeight: 600,
                                            cursor: 'pointer',
                                            display: 'inline-flex',
                                            alignItems: 'center',
                                            gap: '3px',
                                            transition: 'background 0.12s ease'
                                          }}
                                        >
                                          <FileCode size={11} />
                                          <span>{s.artifact}</span>
                                        </button>
                                      )}

                                      {isDone && (
                                        <Check size={14} style={{ color: '#16a34a', flexShrink: 0 }} />
                                      )}
                                    </div>
                                  </div>
                                );
                              })}
                            </div>
                          )}
                        </div>
                      )}

                      {/* Hiển thị dòng đang xử lý nếu bot đang làm việc trong turn này */}
                      {turn.isExecuting && (
                        <div style={{
                          display: 'flex',
                          alignItems: 'center',
                          gap: '12px',
                          fontSize: '0.94rem',
                          color: '#0284c7',
                          lineHeight: '1.5',
                          marginBottom: '20px'
                        }}>
                          <Loader2 size={16} className="animate-spin" style={{ color: '#0284c7', flexShrink: 0 }} />
                          <span>
                            Các agents trong team đang xử lý mục tiêu & tạo files kết quả... ({elapsedSeconds}s)
                          </span>
                        </div>
                      )}

                      {/* Human-in-the-Loop Action Approval Card của turn */}
                      {turn.approvals.map(app => {
                        const payload = typeof app.action_payload === 'string'
                          ? (function() { try { return JSON.parse(app.action_payload); } catch { return {}; } })()
                          : (app.action_payload || {});

                        const isDelegation = app.action_type === 'DELEGATE_EXTERNAL_BOTS';
                        const externalBots: string[] = payload.external_bots || [];
                        const targetService = payload.target_service || (isDelegation ? 'Enterprise Workforce' : (app.requesting_agent_id || 'system'));

                        return (
                          <div
                            key={app.id}
                            style={{
                              margin: '16px 0 24px',
                              padding: '18px 22px',
                              borderRadius: '16px',
                              background: '#ffffff',
                              border: '1px solid #e2e8f0',
                              boxShadow: '0 2px 8px rgba(0, 0, 0, 0.04)',
                              display: 'flex',
                              flexDirection: 'column',
                              gap: '16px'
                            }}
                          >
                            <div style={{
                              display: 'flex',
                              alignItems: 'center',
                              justifyContent: 'space-between',
                              gap: '12px',
                              flexWrap: 'wrap'
                            }}>
                              <div style={{
                                display: 'flex',
                                alignItems: 'center',
                                gap: '10px',
                                fontSize: '0.94rem',
                                color: '#0f172a',
                                fontWeight: 500,
                                flexWrap: 'wrap'
                              }}>
                                <Shield size={20} strokeWidth={1.8} style={{ color: '#0f172a', flexShrink: 0 }} />
                                
                                {isDelegation ? (
                                  <div style={{ display: 'inline-flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
                                    <span>Mời chuyên gia</span>
                                    {externalBots.length > 0 ? (
                                      externalBots.map((bot, bIdx) => (
                                        <span
                                          key={bIdx}
                                          style={{
                                            padding: '2px 8px',
                                            borderRadius: '6px',
                                            background: '#f1f5f9',
                                            color: '#334155',
                                            fontSize: '0.84rem',
                                            fontWeight: 600,
                                            fontFamily: 'monospace'
                                          }}
                                        >
                                          @{bot}
                                        </span>
                                      ))
                                    ) : (
                                      <span style={{
                                        padding: '2px 8px',
                                        borderRadius: '6px',
                                        background: '#f1f5f9',
                                        color: '#334155',
                                        fontSize: '0.84rem',
                                        fontWeight: 600
                                      }}>
                                        ngoài team
                                      </span>
                                    )}
                                    <span>qua</span>
                                    <span style={{
                                      padding: '2px 8px',
                                      borderRadius: '6px',
                                      background: '#f1f5f9',
                                      color: '#334155',
                                      fontSize: '0.84rem',
                                      fontWeight: 600
                                    }}>
                                      {targetService}
                                    </span>
                                    <span>để hỗ trợ mục tiêu này ?</span>
                                  </div>
                                ) : (
                                  <div style={{ display: 'inline-flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
                                    <span>{payload.title || `Thực thi tác vụ ${app.action_type}`} qua</span>
                                    <span style={{
                                      padding: '2px 8px',
                                      borderRadius: '6px',
                                      background: '#f1f5f9',
                                      color: '#334155',
                                      fontSize: '0.84rem',
                                      fontWeight: 600,
                                      fontFamily: 'monospace'
                                    }}>
                                      {targetService}
                                    </span>
                                    <span>?</span>
                                  </div>
                                )}
                              </div>

                              <span style={{
                                padding: '4px 12px',
                                borderRadius: '12px',
                                background: '#fef3c7',
                                color: '#b45309',
                                fontSize: '0.78rem',
                                fontWeight: 600,
                                letterSpacing: '0.2px',
                                flexShrink: 0
                              }}>
                                Ask first
                              </span>
                            </div>

                            <div style={{
                              display: 'flex',
                              alignItems: 'center',
                              justifyContent: 'space-between',
                              gap: '12px',
                              paddingTop: '2px'
                            }}>
                              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                                <button
                                  type="button"
                                  onClick={() => handleResolveApproval(app.id, 'allow_once', { botId: app.requesting_agent_id, actionType: app.action_type })}
                                  style={{
                                    padding: '7px 14px',
                                    borderRadius: '8px',
                                    border: 'none',
                                    background: '#0f172a',
                                    color: '#ffffff',
                                    fontSize: '0.82rem',
                                    fontWeight: 600,
                                    cursor: 'pointer',
                                    transition: 'all 0.15s ease'
                                  }}
                                  onMouseEnter={(e) => e.currentTarget.style.background = '#1e293b'}
                                  onMouseLeave={(e) => e.currentTarget.style.background = '#0f172a'}
                                >
                                  Allow once
                                </button>

                                <button
                                  type="button"
                                  onClick={() => handleResolveApproval(app.id, 'allow_conversation', { botId: app.requesting_agent_id, actionType: app.action_type })}
                                  style={{
                                    padding: '7px 12px',
                                    borderRadius: '8px',
                                    border: '1px solid #cbd5e1',
                                    background: '#f8fafc',
                                    color: '#0f172a',
                                    fontSize: '0.8rem',
                                    fontWeight: 600,
                                    cursor: 'pointer',
                                    transition: 'all 0.15s ease'
                                  }}
                                >
                                  Allow for conversation
                                </button>

                                <button
                                  type="button"
                                  onClick={() => handleResolveApproval(app.id, 'always_allow_bot', { botId: app.requesting_agent_id, actionType: app.action_type })}
                                  style={{
                                    padding: '7px 12px',
                                    borderRadius: '8px',
                                    border: '1px solid #cbd5e1',
                                    background: '#f8fafc',
                                    color: '#0f172a',
                                    fontSize: '0.8rem',
                                    fontWeight: 600,
                                    cursor: 'pointer',
                                    transition: 'all 0.15s ease'
                                  }}
                                >
                                  Always allow Bot
                                </button>

                                <button
                                  type="button"
                                  onClick={() => handleResolveApproval(app.id, 'deny', { botId: app.requesting_agent_id, actionType: app.action_type })}
                                  style={{
                                    padding: '7px 14px',
                                    borderRadius: '8px',
                                    border: '1px solid #e2e8f0',
                                    background: '#ffffff',
                                    color: '#dc2626',
                                    fontSize: '0.82rem',
                                    fontWeight: 600,
                                    cursor: 'pointer',
                                    transition: 'all 0.15s ease'
                                  }}
                                  onMouseEnter={(e) => e.currentTarget.style.background = '#f8fafc'}
                                  onMouseLeave={(e) => e.currentTarget.style.background = '#ffffff'}
                                >
                                  Deny
                                </button>
                              </div>

                              <div style={{
                                display: 'flex',
                                alignItems: 'center',
                                gap: '6px',
                                fontSize: '0.82rem',
                                color: '#64748b',
                                fontWeight: 500
                              }}>
                                <span style={{
                                  width: '7px',
                                  height: '7px',
                                  borderRadius: '50%',
                                  background: '#64748b',
                                  display: 'inline-block'
                                }} />
                                <span>Your turn</span>
                              </div>
                            </div>
                          </div>
                        );
                      })}

                      {/* Nội dung giải trình tóm tắt (Narrative text) của turn */}
                      {turn.narrative && (
                        <div style={{
                          fontSize: '0.96rem',
                          lineHeight: '1.65',
                          color: '#0f172a',
                          marginBottom: '22px'
                        }}>
                          <ReactMarkdown remarkPlugins={[remarkGfm]}>
                            {turn.narrative}
                          </ReactMarkdown>
                        </div>
                      )}

                      {/* Thẻ Card bảng kết quả thực thi (Deliverables) của turn */}
                      {turn.deliverables.length > 0 && (
                        <div style={{
                          background: '#ffffff',
                          border: '1px solid #e2e8f0',
                          borderRadius: '14px',
                          padding: '18px 22px',
                          marginBottom: '22px',
                          width: '100%',
                          boxSizing: 'border-box'
                        }}>
                          <div style={{
                            fontSize: '0.96rem',
                            fontWeight: 700,
                            color: '#0f172a',
                            marginBottom: '14px'
                          }}>
                            Tài liệu & Deliverables đã hoàn thành ({turn.deliverables.length})
                          </div>

                          <div style={{ display: 'flex', flexDirection: 'column' }}>
                            {turn.deliverables.map((gf, idx) => (
                              <div
                                key={idx}
                                onClick={() => handleOpenFile(gf.name)}
                                title={`Xem nội dung file ${gf.name}`}
                                style={{
                                  display: 'flex',
                                  alignItems: 'center',
                                  justifyContent: 'space-between',
                                  padding: '10px 0',
                                  borderBottom: idx !== turn.deliverables.length - 1 ? '1px solid #f1f5f9' : 'none',
                                  fontSize: '0.88rem',
                                  cursor: 'pointer',
                                  transition: 'background 0.12s ease'
                                }}
                              >
                                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', minWidth: 0, flex: 1 }}>
                                  <FileCode size={15} style={{ color: '#0284c7', flexShrink: 0 }} />
                                  <span style={{ fontWeight: 700, color: '#0284c7', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                                    {gf.name}
                                  </span>
                                </div>

                                <span style={{ color: '#64748b', fontSize: '0.82rem', padding: '0 16px' }}>
                                  {formatFileSize(gf.size_bytes)}
                                </span>

                                <button
                                  type="button"
                                  onClick={(e) => {
                                    e.stopPropagation();
                                    handleOpenFile(gf.name);
                                  }}
                                  title={`Xem ${gf.name}`}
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
                            ))}
                          </div>

                          <div style={{
                            marginTop: '14px',
                            paddingTop: '12px',
                            borderTop: '1px solid #f1f5f9',
                            fontSize: '0.84rem',
                            color: '#64748b',
                            display: 'flex',
                            alignItems: 'center'
                          }}>
                            <span>Toàn bộ {turn.deliverables.length} deliverables đã hoàn tất và lưu trữ an toàn</span>
                          </div>
                        </div>
                      )}
                    </div>

                    {/* Đường phân cách nhẹ giữa các lượt hỏi - đáp */}
                    {tIdx < chatTurns.length - 1 && (
                      <div style={{
                        margin: '36px 0 32px',
                        borderBottom: '1px solid #f1f5f9'
                      }} />
                    )}
                  </div>
                ))}
              </div>
            </div>

            {/* Nút nổi: Cuộn xuống dưới khi người dùng đang cuộn lên trên */}
            {showScrollDownBtn && (
              <button
                type="button"
                onClick={() => {
                  isAtBottomRef.current = true;
                  setShowScrollDownBtn(false);
                  scrollToBottom(true);
                }}
                style={{
                  position: 'absolute',
                  bottom: '92px',
                  left: '50%',
                  transform: 'translateX(-50%)',
                  zIndex: 30,
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                  padding: '7px 16px',
                  borderRadius: '20px',
                  background: '#ffffff',
                  border: '1px solid #cbd5e1',
                  boxShadow: '0 4px 14px rgba(0, 0, 0, 0.12)',
                  color: '#4f46e5',
                  fontSize: '0.82rem',
                  fontWeight: 600,
                  cursor: 'pointer',
                  transition: 'all 0.15s ease'
                }}
              >
                <ChevronDown size={15} />
                <span>Cuộn xuống dưới</span>
              </button>
            )}

            {/* Bottom Input Bar: Nhập mục tiêu (Hình 3) */}
            <div style={{
              padding: '10px 28px 18px',
              background: '#ffffff',
              flexShrink: 0
            }}>
              {/* Live OpenBot Control Cards rendered inline above the composer */}
              {openbotCards.length > 0 && (
                <div style={{ maxWidth: '820px', margin: '0 auto 10px', display: 'flex', flexDirection: 'column', gap: '8px' }}>
                  {openbotCards.map((card, idx) => (
                    <ChatCardRenderer
                      key={idx}
                      card={card}
                      onAnswerQuestion={(_qid, ans) => {
                        setOpenbotCards(prev => prev.filter((_, i) => i !== idx));
                        if (ans.startsWith('/')) setInputText(ans);
                      }}
                      onApplyConfigDiff={async (changeId) => {
                        const targetMode = changeId.endsWith('_auto') ? 'auto' : 'manual';
                        const res = await fetch(getApiUrl('/api/v1/approvals/policy'), {
                          method: 'PUT',
                          headers: { 'Content-Type': 'application/json' },
                          body: JSON.stringify({ scope: 'crew', scope_id: activeCrewId, mode: targetMode, ask_before: 'risky' }),
                        });
                        if (res.ok) {
                          setOpenbotCards(prev => prev.map((c, i) => i === idx && c.type === 'bot_config_diff' ? { ...c, status: 'applied' } : c));
                        }
                      }}
                      onCancelConfigDiff={() => {
                        setOpenbotCards(prev => prev.map((c, i) => i === idx && c.type === 'bot_config_diff' ? { ...c, status: 'cancelled' } : c));
                      }}
                      onTestRoutine={(c) => {
                        setOpenbotCards(prev => prev.map((item, i) => i === idx && item.type === 'routine_draft'
                          ? { ...item, simulatedPreview: `Simulated OK: "${c.title}" (${c.starts}) — không gửi dữ liệu thật.` }
                          : item
                        ));
                      }}
                      onEnableRoutine={async (c) => {
                        const res = await fetch(getApiUrl('/api/v1/cron'), {
                          method: 'POST',
                          headers: { 'Content-Type': 'application/json' },
                          body: JSON.stringify({ title: c.title, description: c.what, cron_expression: '0 9 * * 1-5' }),
                        });
                        if (res.ok) {
                          setOpenbotCards(prev => prev.map((item, i) => i === idx && item.type === 'routine_draft' ? { ...item, status: 'enabled' } : item));
                        }
                      }}
                      onUndoRoutine={() => {
                        setOpenbotCards(prev => prev.filter((_, i) => i !== idx));
                      }}
                    />
                  ))}
                </div>
              )}

              {/* OpenBot Chat-First Quick Bar */}
              <div style={{ maxWidth: '820px', margin: '0 auto 8px', display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: '6px' }}>
                <button
                  type="button"
                  onClick={() => setIsNeedsYouOpen(true)}
                  style={{ display: 'inline-flex', alignItems: 'center', gap: '5px', padding: '4px 10px', borderRadius: '999px', border: '1px solid #e2e8f0', background: needsYouCount > 0 ? 'rgba(245,158,11,0.14)' : '#f8fafc', color: needsYouCount > 0 ? '#b45309' : '#334155', fontSize: '0.74rem', fontWeight: 600, cursor: 'pointer' }}
                >
                  <Bell size={12} />
                  Needs you{needsYouCount > 0 ? ` (${needsYouCount})` : ''}
                </button>
                <button
                  type="button"
                  onClick={() => setIsInspectorOpen(true)}
                  style={{ display: 'inline-flex', alignItems: 'center', gap: '5px', padding: '4px 10px', borderRadius: '999px', border: '1px solid #e2e8f0', background: '#f8fafc', color: '#334155', fontSize: '0.74rem', fontWeight: 600, cursor: 'pointer' }}
                >
                  <SlidersHorizontal size={12} />
                  Inspector (8 nguyên lý)
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setCanvasActiveTabId('computer');
                    setIsRightPanelOpen(true);
                  }}
                  style={{ display: 'inline-flex', alignItems: 'center', gap: '5px', padding: '4px 10px', borderRadius: '999px', border: '1px solid #e2e8f0', background: '#f8fafc', color: '#059669', fontSize: '0.74rem', fontWeight: 600, cursor: 'pointer' }}
                >
                  <Monitor size={12} />
                  Computer
                </button>
                <button
                  type="button"
                  onClick={() => setInputText('/routine Every weekday at 9am send team summary')}
                  style={{ display: 'inline-flex', alignItems: 'center', gap: '4px', padding: '4px 10px', borderRadius: '999px', border: '1px solid #e2e8f0', background: '#ffffff', color: '#4f46e5', fontSize: '0.74rem', fontWeight: 600, cursor: 'pointer', fontFamily: 'monospace' }}
                >
                  /routine
                </button>
                <button
                  type="button"
                  onClick={() => { void handleSendPrompt('/approve-mode'); }}
                  style={{ display: 'inline-flex', alignItems: 'center', gap: '4px', padding: '4px 10px', borderRadius: '999px', border: '1px solid #e2e8f0', background: '#ffffff', color: '#4f46e5', fontSize: '0.74rem', fontWeight: 600, cursor: 'pointer', fontFamily: 'monospace' }}
                >
                  /approve-mode
                </button>
              </div>

              <form
                onSubmit={e => {
                  e.preventDefault();
                  handleSendPrompt();
                }}
                style={{
                  maxWidth: '820px',
                  margin: '0 auto',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '10px',
                  padding: '10px 16px',
                  borderRadius: '28px',
                  background: '#f1f3f5',
                  transition: 'all 0.15s ease'
                }}
              >
                <button
                  type="button"
                  onClick={handleStartNewSession}
                  title="Bắt đầu mục tiêu mới"
                  style={{
                    width: '32px',
                    height: '32px',
                    borderRadius: '50%',
                    border: 'none',
                    background: 'transparent',
                    color: '#64748b',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    cursor: 'pointer',
                    flexShrink: 0
                  }}
                >
                  <Plus size={19} />
                </button>

                <input
                  type="text"
                  value={inputText}
                  onChange={e => setInputText(e.target.value)}
                  placeholder="Giao mục tiêu cho đội ngũ... (Ask anything)"
                  disabled={sending}
                  style={{
                    flex: 1,
                    border: 'none',
                    background: 'transparent',
                    color: '#0f172a',
                    fontSize: '0.95rem',
                    outline: 'none',
                    padding: '4px 6px'
                  }}
                />

                <button
                  type="submit"
                  disabled={!inputText.trim() || sending}
                  title="Gửi mục tiêu"
                  style={{
                    width: '34px',
                    height: '34px',
                    borderRadius: '50%',
                    border: 'none',
                    background: inputText.trim() ? '#4f46e5' : '#94a3b8',
                    color: '#ffffff',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    cursor: inputText.trim() ? 'pointer' : 'default',
                    transition: 'all 0.15s ease',
                    flexShrink: 0
                  }}
                >
                  <ArrowUp size={18} />
                </button>
              </form>
            </div>
          </div>
        )}

        {/* DRAGGABLE RESIZER DIVIDER (Between Middle & Right Panel) */}
        {isRightPanelOpen && maximizedPanel === 'none' && (
          <div
            onMouseDown={handleMouseDown}
            onDoubleClick={() => setSplitRatio(58)}
            title="Kéo chuột để điều chỉnh độ rộng"
            style={{
              width: '8px',
              position: 'relative',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              cursor: 'col-resize',
              background: isDragging ? 'rgba(99, 102, 241, 0.15)' : 'transparent',
              zIndex: 40,
              flexShrink: 0
            }}
          >
            <div style={{
              width: '2px',
              height: '32px',
              borderRadius: '1px',
              background: isDragging ? '#4f46e5' : '#cbd5e1'
            }} />
          </div>
        )}

        {/* ========================================================
            PANEL 3: PANEL THỨ 3 BÊN PHẢI (GIỮ LẠI TOÀN BỘ UI VÀ CÁCH XỬ LÝ)
            ======================================================== */}
        {!isRightPanelOpen && maximizedPanel === 'none' ? (
          <div style={{
            width: '50px',
            flex: '0 0 50px',
            height: '100%',
            background: '#ffffff',
            borderLeft: '1px solid #e2e8f0',
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            paddingTop: '12px',
            gap: '12px',
            zIndex: 30
          }}>
            <button
              type="button"
              onClick={() => setIsRightPanelOpen(true)}
              title="Mở rộng panel kết quả & War Room Canvas"
              style={{
                width: '32px',
                height: '32px',
                borderRadius: '8px',
                border: 'none',
                background: 'rgba(99, 102, 241, 0.08)',
                color: '#4f46e5',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                cursor: 'pointer',
                transition: 'all 0.15s ease'
              }}
            >
              <ChevronLeft size={16} />
            </button>
            <button
              type="button"
              onClick={() => setIsNeedsYouOpen(true)}
              title="Needs you — approvals, câu hỏi và phát hiện từ Chief of Staff"
              style={{
                position: 'relative',
                width: '32px',
                height: '32px',
                borderRadius: '8px',
                border: '1px solid #e2e8f0',
                background: needsYouCount > 0 ? 'rgba(245, 158, 11, 0.14)' : '#ffffff',
                color: needsYouCount > 0 ? '#b45309' : '#475569',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                cursor: 'pointer',
                fontSize: '0.7rem',
                fontWeight: 700,
              }}
            >
              {needsYouCount > 0 ? needsYouCount : <Bell size={15} />}
            </button>
            <button
              type="button"
              onClick={() => setIsInspectorOpen(true)}
              title="Inspector (8 nguyên lý: Conversations, Routines, Memory, Skills, Apps, Computer, Approvals, Activity)"
              style={{
                width: '32px',
                height: '32px',
                borderRadius: '8px',
                border: '1px solid #e2e8f0',
                background: '#ffffff',
                color: '#475569',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                cursor: 'pointer',
              }}
            >
              <SlidersHorizontal size={15} />
            </button>

            <button
              type="button"
              onClick={() => handleOpenCanvasTab('brief')}
              title="Xem Báo Cáo Mục Tiêu"
              style={{
                width: '32px',
                height: '32px',
                borderRadius: '8px',
                border: 'none',
                background: 'transparent',
                color: '#f59e0b',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                cursor: 'pointer'
              }}
            >
              <Sunrise size={18} />
            </button>

            <button
              type="button"
              onClick={() => handleOpenCanvasTab('code_diff')}
              title="Xem Files kết quả mục tiêu"
              style={{
                width: '32px',
                height: '32px',
                borderRadius: '8px',
                border: 'none',
                background: 'transparent',
                color: '#4f46e5',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                cursor: 'pointer'
              }}
            >
              <FolderGit2 size={18} />
            </button>
          </div>
        ) : (
          (isRightPanelOpen || maximizedPanel === 'right') && (
            <div style={{
              flex: maximizedPanel === 'right' ? '1 1 100%' : '1 1 0px',
              width: maximizedPanel === 'right' ? '100%' : `calc(${100 - splitRatio}% - 4px)`,
              height: '100%',
              minWidth: 0,
              overflow: 'hidden',
              background: '#ffffff',
              borderLeft: maximizedPanel === 'right' ? 'none' : '1px solid #e2e8f0',
              zIndex: 30
            }}>
              <AdaptiveWarRoomCanvas
                crewId={activeCrewId || 'crew_default'}
                goalId={activeGoalId}
                domainType={activeCrew?.domain_type || 'SOFTWARE_ENGINEERING'}
                refreshTrigger={canvasRefreshTrigger}
                requestedTabId={canvasActiveTabId}
                isExpanded={true}
                onToggleExpand={() => setIsRightPanelOpen(false)}
                onClose={() => setIsRightPanelOpen(false)}
              />
            </div>
          )
        )}
      </div>

      {/* ========================================================
          MODAL: XEM NỘI DUNG FILE ARTIFACT TRỰC TIẾP
          ======================================================== */}
      {previewFile && (
        <div style={{
          position: 'fixed',
          inset: 0,
          background: 'rgba(0, 0, 0, 0.45)',
          backdropFilter: 'blur(3px)',
          zIndex: 200,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          padding: '24px'
        }}>
          <div style={{
            width: '100%',
            maxWidth: '860px',
            maxHeight: '85vh',
            borderRadius: '16px',
            background: '#ffffff',
            boxShadow: '0 25px 50px -12px rgba(0, 0, 0, 0.25)',
            display: 'flex',
            flexDirection: 'column',
            overflow: 'hidden'
          }}>
            {/* Header Modal */}
            <div style={{
              padding: '16px 22px',
              borderBottom: '1px solid #e2e8f0',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              background: '#f8fafc'
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <FileCode size={20} style={{ color: '#0284c7' }} />
                <span style={{ fontSize: '1.02rem', fontWeight: 700, color: '#0f172a' }}>
                  {previewFile.name}
                </span>
                <span style={{
                  fontSize: '0.74rem',
                  padding: '2px 8px',
                  borderRadius: '6px',
                  background: '#e0f2fe',
                  color: '#0369a1',
                  fontWeight: 600
                }}>
                  Workspace Deliverable
                </span>
              </div>

              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <button
                  type="button"
                  onClick={() => {
                    navigator.clipboard.writeText(previewFile.content);
                    showAlert('Đã sao chép', 'Đã sao chép nội dung file vào clipboard!');
                  }}
                  title="Sao chép nội dung file"
                  style={{
                    padding: '6px 12px',
                    borderRadius: '6px',
                    border: '1px solid #cbd5e1',
                    background: '#ffffff',
                    fontSize: '0.82rem',
                    fontWeight: 600,
                    color: '#334155',
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '5px'
                  }}
                >
                  <Copy size={13} />
                  <span>Sao chép</span>
                </button>

                <button
                  type="button"
                  onClick={() => {
                    setPreviewFile(null);
                    setIsRightPanelOpen(true);
                  }}
                  title="Mở trong War Room Canvas"
                  style={{
                    padding: '6px 12px',
                    borderRadius: '6px',
                    border: 'none',
                    background: '#4f46e5',
                    fontSize: '0.82rem',
                    fontWeight: 600,
                    color: '#ffffff',
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '5px'
                  }}
                >
                  <ExternalLink size={13} />
                  <span>Mở Canvas</span>
                </button>

                <button
                  type="button"
                  onClick={() => setPreviewFile(null)}
                  title="Đóng"
                  style={{
                    border: 'none',
                    background: 'transparent',
                    color: '#64748b',
                    cursor: 'pointer',
                    padding: '6px',
                    borderRadius: '6px',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center'
                  }}
                >
                  <X size={18} />
                </button>
              </div>
            </div>

            {/* Content File */}
            <div style={{
              flex: 1,
              overflowY: 'auto',
              padding: '24px 28px',
              fontSize: '0.94rem',
              lineHeight: '1.65',
              color: '#0f172a'
            }}>
              {previewFile.loading ? (
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '60px', gap: '10px', color: '#64748b' }}>
                  <Loader2 size={20} className="animate-spin" style={{ color: '#4f46e5' }} />
                  <span>Đang tải nội dung file từ workspace...</span>
                </div>
              ) : (
                previewFile.name.endsWith('.patch') || previewFile.name.endsWith('.diff') ? (
                  <pre style={{
                    fontFamily: 'SFMono-Regular, Menlo, Monaco, Consolas, monospace',
                    fontSize: '0.86rem',
                    background: '#f8fafc',
                    padding: '16px',
                    borderRadius: '8px',
                    overflowX: 'auto',
                    whiteSpace: 'pre-wrap'
                  }}>
                    {previewFile.content}
                  </pre>
                ) : (
                  <ReactMarkdown remarkPlugins={[remarkGfm]}>
                    {previewFile.content}
                  </ReactMarkdown>
                )
              )}
            </div>
          </div>
        </div>
      )}

      {/* MODAL: Khởi tạo Đội ngũ mới */}
      <CreateCrewModal
        isOpen={isCreateCrewOpen}
        onClose={() => setIsCreateCrewOpen(false)}
        onCrewCreated={newCrew => {
          setCrews(prev => [...prev, newCrew]);
          handleSelectCrew(newCrew.id);
        }}
      />

      {/* SLIDE-OVER: Chief of Staff "Needs you" Inbox */}
      <NeedsYouSheet
        open={isNeedsYouOpen}
        onClose={() => setIsNeedsYouOpen(false)}
        crewId={activeCrewId || undefined}
        onCountChange={setNeedsYouCount}
        onOpenItem={(item) => {
          if (item.kind === 'approval' || item.kind === 'question') {
            setIsRightPanelOpen(false);
          } else {
            setIsRightPanelOpen(true);
          }
        }}
      />

      {/* SLIDE-OVER: Bot / Crew 8-Primitives Inspector */}
      <BotInspectorDrawer
        open={isInspectorOpen}
        onClose={() => setIsInspectorOpen(false)}
        crewId={activeCrewId}
        crewName={activeCrew?.name}
        onOpenComputerTab={() => {
          setCanvasActiveTabId('computer');
          setIsRightPanelOpen(true);
        }}
      />

      {/* MODAL: Chỉnh sửa Đội ngũ & Quản lý tác tử */}
      <EditCrewModal
        isOpen={isEditCrewOpen}
        onClose={() => setIsEditCrewOpen(false)}
        crew={activeCrew}
        crewMembers={crewMembers}
        onCrewRenamed={async (crewId, newName) => {
          try {
            const res = await fetch(getApiUrl(`/api/v1/crews/${crewId}`), {
              method: 'PATCH',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ name: newName })
            });
            if (res.ok) {
              setCrews(prev => prev.map(c => c.id === crewId ? { ...c, name: newName } : c));
            }
          } catch (err) {
            console.error('Failed to rename crew:', err);
          }
        }}
        onAddMember={async (botId, botLabel) => {
          if (!activeCrewId) return;
          try {
            const res = await fetch(getApiUrl(`/api/v1/crews/${activeCrewId}/members`), {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ employee_id: botId, role_in_crew: 'specialist' })
            });
            if (res.ok) {
              const newM = await res.json();
              setCrewMembers(prev => [...prev, newM]);
            }
          } catch (err) {
            console.error('Failed to add member:', err);
          }
        }}
        onRemoveMember={async (memberId, employeeId) => {
          if (!activeCrewId) return;
          try {
            const res = await fetch(getApiUrl(`/api/v1/crews/${activeCrewId}/members/${memberId}`), {
              method: 'DELETE'
            });
            if (res.ok) {
              setCrewMembers(prev => prev.filter(m => m.id !== memberId && m.employee_id !== memberId && m.employee_id !== employeeId));
            }
          } catch (err) {
            console.error('Failed to remove member:', err);
          }
        }}
        onRefreshMembers={fetchCrewMembers}
      />
    </div>
  );
}