"use client";

import React, { useState, useEffect, useCallback, useRef } from 'react';
import {
  Home,
  MessageSquare,
  Columns,
  GitFork,
  BookOpen,
  Users,
  Clock,
  Network,
  BarChart3,
  Plus,
  Search,
  Settings as SettingsIcon,
  Sun,
  Moon,
  PanelLeftClose,
  PanelLeft,
  Sparkles,
  Trash2,
  ChevronDown,
  ChevronRight,
  ChevronLeft,
  Bell,
  ArrowLeft,
  MoreVertical,
  Pin,
  Pencil,
  Layers,
  Loader2
} from 'lucide-react';
import Terminal from '@/components/Terminal';
import Chat from '@/components/Chat';
import KanbanBoard from '@/components/KanbanBoard';
import TeamRoom from '@/components/crews/TeamRoom';
import SkillsManager from '@/components/SkillsManager';
import Workflows from '@/components/Workflows';
import KnowledgeGraph from '@/components/KnowledgeGraph';
import Analytics from '@/components/Analytics';
import SessionHistory from '@/components/SessionHistory';
import CronManager from '@/components/CronManager';
import ModelsManager from '@/components/ModelsManager';
import EnvManager from '@/components/EnvManager';
import McpManager from '@/components/McpManager';
import ChannelsManager from '@/components/ChannelsManager';
import SystemMonitor from '@/components/SystemMonitor';
import AgentsManager from '@/components/AgentsManager';
import DocumentHub from '@/components/DocumentHub';
import SpaceWorkspace from '@/components/spaces/SpaceWorkspace';
import EmployeesStudio from '@/components/agents/EmployeesStudio';
import PatternStudio from '@/components/workflows/PatternStudio';
import UserProfile from '@/components/UserProfile';
import AICompanyHub from '@/components/AICompanyHub';
import WorkforceStudio from '@/components/workforce/WorkforceStudio';
import UnifiedSettingsModal, { SettingsTabId } from '@/components/settings/UnifiedSettingsModal';
import { CanvasProvider } from '@/context/CanvasContext';
import DualPaneWorkspace from '@/components/workspace/DualPaneWorkspace';
import { getApiUrl } from '@/utils/api';
import { useAppModal } from '@/components/AppModalProvider';

export type TabType = 'console' | 'pty' | 'kanban' | 'warroom' | 'workflows' | 'knowledge' | 'agents' | 'employees' | 'patterns' | 'analytics' | 'sessions' | 'cron' | 'skills' | 'settings' | 'models' | 'env' | 'mcp' | 'channels' | 'system' | 'profile' | 'documents' | 'company' | 'spaces' | 'workforce';

export interface ParsedRoute {
  tab: TabType;
  sessionId?: string;
  agent?: string;
  crewId?: string;
  goalId?: string;
  spaceId?: string;
  pageId?: string;
  workflowId?: string;
}

export function parseLocationRoute(): ParsedRoute | null {
  if (typeof window === 'undefined') return null;
  const pathname = window.location.pathname;
  const searchParams = new URLSearchParams(window.location.search);
  const agentParam = searchParams.get('agent') || searchParams.get('profile') || undefined;
  const sessionQuery = searchParams.get('sessionId') || searchParams.get('session') || undefined;
  const tabQuery = searchParams.get('tab') as TabType | null;

  const segments = pathname.split('/').filter(Boolean);
  const first = segments[0] || '';

  if (first === 'chat') {
    return {
      tab: 'console',
      sessionId: segments[1] || sessionQuery,
      agent: agentParam
    };
  }

  if (first === 'teams' || first === 'warroom') {
    return {
      tab: 'warroom',
      crewId: segments[1],
      goalId: segments[2],
      agent: agentParam
    };
  }

  if (first === 'kanban') {
    return {
      tab: 'kanban',
      crewId: segments[1],
      goalId: segments[2]
    };
  }

  if (first === 'workflows') {
    return {
      tab: 'workflows',
      workflowId: segments[1]
    };
  }

  if (first === 'spaces') {
    return {
      tab: 'spaces',
      spaceId: segments[1],
      pageId: segments[2]
    };
  }

  if (first === 'documents') {
    return {
      tab: 'documents'
    };
  }

  if (first === 'workforce') {
    return {
      tab: 'workforce',
      agent: agentParam
    };
  }

  if (first === 'agents') {
    return {
      tab: 'agents',
      agent: agentParam
    };
  }

  if (first === 'company') {
    return {
      tab: 'company'
    };
  }

  if (first === 'analytics') {
    return {
      tab: 'analytics'
    };
  }

  if (first === 'system') {
    return {
      tab: 'system'
    };
  }

  if (first === 'profile') {
    return {
      tab: 'profile'
    };
  }

  if (first === 'sessions') {
    return {
      tab: 'sessions'
    };
  }

  // Fallback for root "/" or query parameter tab
  if (tabQuery) {
    return {
      tab: tabQuery,
      sessionId: sessionQuery,
      agent: agentParam
    };
  }

  return {
    tab: 'console',
    sessionId: sessionQuery,
    agent: agentParam
  };
}

export function constructUrl(
  tab: string,
  sessionId?: string,
  agent?: string,
  options?: { crewId?: string; goalId?: string; spaceId?: string; pageId?: string; workflowId?: string }
): string {
  const queryParts: string[] = [];
  if (agent && agent !== 'Default') {
    queryParts.push(`agent=${encodeURIComponent(agent)}`);
  } else if (agent === 'Default') {
    queryParts.push(`agent=Default`);
  }

  const queryString = queryParts.length > 0 ? `?${queryParts.join('&')}` : '';

  if (tab === 'console') {
    if (sessionId) {
      return `/chat/${sessionId}${queryString}`;
    }
    return `/chat${queryString}`;
  }

  if (tab === 'warroom') {
    if (options?.crewId && options?.goalId) {
      return `/teams/${options.crewId}/${options.goalId}${queryString}`;
    }
    if (options?.crewId) {
      return `/teams/${options.crewId}${queryString}`;
    }
    return `/teams${queryString}`;
  }

  if (tab === 'kanban') {
    return `/kanban${queryString}`;
  }

  if (tab === 'workflows') {
    if (options?.workflowId) {
      return `/workflows/${options.workflowId}${queryString}`;
    }
    return `/workflows${queryString}`;
  }

  if (tab === 'spaces') {
    if (options?.spaceId && options?.pageId) {
      return `/spaces/${options.spaceId}/${options.pageId}${queryString}`;
    }
    if (options?.spaceId) {
      return `/spaces/${options.spaceId}${queryString}`;
    }
    return `/spaces${queryString}`;
  }

  if (tab === 'documents') {
    return `/documents${queryString}`;
  }

  return `/${tab}${queryString}`;
}

export function generateSessionId(): string {
  return 'session_' + Math.random().toString(36).substring(2, 9);
}

export default function Page() {
  const { showAlert } = useAppModal();
  const [activeTab, setActiveTab] = useState<TabType>(() => {
    if (typeof window !== 'undefined') {
      const route = parseLocationRoute();
      if (route?.tab) return route.tab;
    }
    return 'console';
  });

  const [activeProfileName, setActiveProfileName] = useState<string>(() => {
    if (typeof window !== 'undefined') {
      const route = parseLocationRoute();
      if (route?.agent) return route.agent;
      const saved = localStorage.getItem('epa_active_profile');
      if (saved) return saved;
    }
    return 'Book-Writer';
  });

  useEffect(() => {
    if (typeof window !== 'undefined') {
      const saved = localStorage.getItem('epa_active_profile');
      if (saved) setActiveProfileName(saved);

      const handleProfilesUpdated = () => {
        const current = localStorage.getItem('epa_active_profile');
        if (current && current !== activeProfileName) {
          setActiveProfileName(current);
        }
      };
      window.addEventListener('agent-profiles-updated', handleProfilesUpdated);
      window.addEventListener('focus', handleProfilesUpdated);
      return () => {
        window.removeEventListener('agent-profiles-updated', handleProfilesUpdated);
        window.removeEventListener('focus', handleProfilesUpdated);
      };
    }
  }, [activeProfileName]);
  const [systemdActive, setSystemdActive] = useState(true);
  const [companySubTab, setCompanySubTab] = useState<'workforce' | 'patterns' | 'projects' | 'profiles'>('workforce');

  const handleOpenManageProfiles = useCallback(() => {
    setSettingsTab('agents');
    setIsSettingsOpen(true);
  }, []);


  const [initialSpacePage, setInitialSpacePage] = useState<{ spaceId?: string; pageId?: string } | null>(() => {
    if (typeof window !== 'undefined') {
      const route = parseLocationRoute();
      if (route?.tab === 'spaces' && (route.spaceId || route.pageId)) {
        return { spaceId: route.spaceId, pageId: route.pageId };
      }
    }
    return null;
  });

  useEffect(() => {
    const handleOpenSpacePage = (event: any) => {
      const { spaceId, pageId, fromSpaceView } = event?.detail || {};
      if (fromSpaceView) {
        setActiveTab('console');
        return;
      }
      if (spaceId || pageId) {
        setInitialSpacePage({ spaceId, pageId });
        setActiveTab('spaces');
      }
    };
    window.addEventListener('open-space-page', handleOpenSpacePage);
    return () => {
      window.removeEventListener('open-space-page', handleOpenSpacePage);
    };
  }, []);

  useEffect(() => {
    const handleOpenWarRoom = (e?: any) => {
      setActiveTab('warroom');
      const detail = e?.detail;
      if (typeof window !== 'undefined' && (detail?.crewId || detail?.goalId)) {
        const crew = detail.crewId === 'software_crew' || detail.crewId === 'Fullstack Engineering Team'
          ? 'crew_default'
          : (detail.crewId || 'crew_default');
        const targetUrl = detail.goalId ? `/teams/${crew}/${detail.goalId}` : `/teams/${crew}`;
        try {
          window.history.pushState({}, '', targetUrl);
        } catch (_) {}
      }
    };
    if (typeof window !== 'undefined') {
      const params = new URLSearchParams(window.location.search);
      if (params.get('tab') === 'warroom') {
        setActiveTab('warroom');
      }
    }
    window.addEventListener('open-warroom', handleOpenWarRoom);
    return () => {
      window.removeEventListener('open-warroom', handleOpenWarRoom);
    };
  }, []);

  // Redirect legacy standalone cron tab to workflows
  useEffect(() => {
    if (activeTab === 'cron') {
      setActiveTab('workflows');
    }
  }, [activeTab]);

  // Settings modal state
  const [isSettingsOpen, setIsSettingsOpen] = useState(false);
  const [settingsTab, setSettingsTab] = useState<SettingsTabId>('general');

  // Email SMTP/IMAP configurations state (stored in .env)
  const [emailSettings, setEmailSettings] = useState<Record<string, string>>({
    imap_host: '', imap_port: '', imap_user: '', imap_pass: '', imap_tls: 'true', imap_reject_unauthorized: 'false', imap_mailbox: 'INBOX',
    smtp_host: '', smtp_port: '', smtp_secure: 'false', smtp_user: '', smtp_pass: '', smtp_from: '', smtp_reject_unauthorized: 'true'
  });
  const [emailLoading, setEmailLoading] = useState<boolean>(false);

  // Theme management (default light theme)
  const [theme, setTheme] = useState<'light' | 'dark'>('light');

  // Lifted session state management
  const [sessionId, setSessionId] = useState<string>(() => {
    if (typeof window !== 'undefined') {
      const route = parseLocationRoute();
      if (route?.sessionId) return route.sessionId;
      const saved = localStorage.getItem('epa_session_id');
      if (saved && !saved.startsWith('space_')) return saved;
    }
    return '';
  });
  const [sessions, setSessions] = useState<any[]>([]);
  const [sessionsExpanded, setSessionsExpanded] = useState(true);
  const [isSidebarCollapsed, setIsSidebarCollapsed] = useState(false);
  const [activeSessions, setActiveSessions] = useState<Set<string>>(new Set());

  // DeepResearch Background Sessions Tracker
  useEffect(() => {
    let isMounted = true;
    const checkActiveSessions = async () => {
      try {
        const res = await fetch(getApiUrl('/chat/active-sessions'));
        if (res.ok && isMounted) {
          const data = await res.json();
          if (data && Array.isArray(data.active_sessions)) {
            setActiveSessions(new Set(data.active_sessions.map((item: any) => item.session_id)));
          }
        }
      } catch (_) {}
    };

    checkActiveSessions();
    const interval = setInterval(checkActiveSessions, 2500);
    return () => {
      isMounted = false;
      clearInterval(interval);
    };
  }, []);

  const isNavigatingViaHistory = useRef(false);
  const isInitialMount = useRef(true);
  const isSwitchingProfileRef = useRef(false);

  // Sync state to URL without reloading page
  useEffect(() => {
    if (typeof window === 'undefined') return;
    if (isNavigatingViaHistory.current) return;
    if (isSwitchingProfileRef.current) return;

    // TeamRoom manages its own deep route (/teams/:crewId/:goalId)
    if (activeTab === 'warroom' && window.location.pathname.startsWith('/teams')) {
      return;
    }

    const targetUrl = constructUrl(
      activeTab,
      activeTab === 'console' ? sessionId : '',
      activeProfileName
    );

    const currentUrl = window.location.pathname + window.location.search;
    if (currentUrl !== targetUrl) {
      if (isInitialMount.current) {
        window.history.replaceState(null, '', targetUrl);
        isInitialMount.current = false;
      } else {
        window.history.pushState(null, '', targetUrl);
      }
    } else {
      isInitialMount.current = false;
    }
  }, [activeTab, sessionId, activeProfileName]);

  // Handle browser back / forward buttons (popstate)
  useEffect(() => {
    const handlePopState = () => {
      const route = parseLocationRoute();
      if (!route) return;

      isNavigatingViaHistory.current = true;
      if (route.tab) {
        setActiveTab(route.tab);
      }
      if (route.agent) {
        setActiveProfileName(route.agent);
        localStorage.setItem('epa_active_profile', route.agent);
      }
      if (route.sessionId !== undefined) {
        setSessionId(route.sessionId);
        if (route.sessionId) {
          localStorage.setItem('epa_session_id', route.sessionId);
        }
      }
      if (route.tab === 'warroom') {
        window.dispatchEvent(new CustomEvent('open-warroom', {
          detail: { crewId: route.crewId, goalId: route.goalId }
        }));
      }
      if (route.tab === 'spaces' && (route.spaceId || route.pageId)) {
        setInitialSpacePage({ spaceId: route.spaceId, pageId: route.pageId });
      }

      setTimeout(() => {
        isNavigatingViaHistory.current = false;
      }, 50);
    };

    window.addEventListener('popstate', handlePopState);
    return () => window.removeEventListener('popstate', handlePopState);
  }, []);

  const generateSessionId = (): string => {
    return 'session_' + Math.random().toString(36).substring(2, 9);
  };

  const loadSessions = useCallback(async (profileName?: string, retryCount = 0) => {
    try {
      const p = profileName || activeProfileName;
      const url = p ? `/chat/sessions?profile=${encodeURIComponent(p)}` : '/chat/sessions';
      const res = await fetch(getApiUrl(url));
      if (res.ok) {
        const data = await res.json();
        if (data && data.sessions) {
          // Strictly exclude any Living Spaces sessions from Chat Recents
          const pureChatSessions = (data.sessions as any[]).filter(
            (s) => !s.space_id && !s.session_id?.startsWith('space_')
          );
          setSessions(pureChatSessions);
        }
      } else if (retryCount < 5) {
        setTimeout(() => loadSessions(profileName, retryCount + 1), 1000);
      }
    } catch (err) {
      if (retryCount < 5) {
        setTimeout(() => loadSessions(profileName, retryCount + 1), 1000);
      } else {
        console.error('Failed to load sessions', err);
      }
    }
  }, [activeProfileName]);

  const handleNewChat = useCallback(() => {
    const newSid = generateSessionId();
    localStorage.setItem('epa_session_id', newSid);
    setSessionId(newSid);
    setActiveTab('console');

    // Optimistically update sessions list so UI updates immediately
    const newSessionItem = {
      session_id: newSid,
      title: 'Cuộc trò chuyện mới',
      timestamp: new Date().toISOString(),
      is_pinned: false,
      space_id: null
    };
    setSessions(prev => [newSessionItem, ...prev.filter(s => s.session_id !== newSid)]);

    // Persist new session metadata in SQLite without invoking any LLM API
    fetch(getApiUrl('/chat/session'), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        session_id: newSid,
        title: 'Cuộc trò chuyện mới',
        profile_name: activeProfileName,
        space_id: null
      })
    })
      .then(res => res.json())
      .then(data => {
        if (data && data.sessions) {
          setSessions(data.sessions);
        }
      })
      .catch(err => console.error('Failed to create new session metadata:', err));
  }, [activeProfileName]);

  const handleSwitchAgentProfile = useCallback(async (targetAgent: string) => {
    if (!targetAgent) return;
    const target = targetAgent;
    isSwitchingProfileRef.current = true;

    try {
      // 1. Cập nhật state activeProfileName và lưu vào localStorage / server
      setActiveProfileName(target);
      if (typeof window !== 'undefined') {
        localStorage.setItem('epa_active_profile', target);
        window.dispatchEvent(new CustomEvent('agent-profiles-updated'));
      }
      fetch(getApiUrl(`/api/profiles/${encodeURIComponent(target)}/active`), {
        method: 'POST',
      }).catch(() => {});

      let targetSid = '';
      // 2. Fetch danh sách sessions của agent chuyển qua
      const url = `/chat/sessions?profile=${encodeURIComponent(target)}`;
      const res = await fetch(getApiUrl(url));
      if (res.ok) {
        const data = await res.json();
        const pureChatSessions = ((data && data.sessions) || []).filter(
          (s: any) => !s.space_id && !s.session_id?.startsWith('space_')
        );
        setSessions(pureChatSessions);

        // Lọc các session đã có lịch sử hỏi - đáp (có messages hoặc tiêu đề khác "Cuộc trò chuyện mới")
        const sessionsWithHistory = pureChatSessions.filter(
          (s: any) => (s.message_count && s.message_count > 0) || (s.title && s.title !== 'Cuộc trò chuyện mới')
        );

        if (sessionsWithHistory.length > 0) {
          // - nếu đã có thì chọn item cuối cùng mới lưu của agent chuyển qua
          const sorted = [...sessionsWithHistory].sort((a, b) => {
            const tA = new Date(a.timestamp || 0).getTime();
            const tB = new Date(b.timestamp || 0).getTime();
            return tB - tA;
          });
          const latestSession = sorted[0];
          targetSid = latestSession.session_id;
          setSessionId(targetSid);
          if (typeof window !== 'undefined') {
            localStorage.setItem('epa_session_id', targetSid);
          }
        } else {
          // - nếu chưa có lịch sử thì chọn new chat với agent chuyển qua
          const newSid = generateSessionId();
          targetSid = newSid;
          setSessionId(newSid);
          if (typeof window !== 'undefined') {
            localStorage.setItem('epa_session_id', newSid);
          }

          const newSessionItem = {
            session_id: newSid,
            title: 'Cuộc trò chuyện mới',
            timestamp: new Date().toISOString(),
            is_pinned: false,
            space_id: null,
            message_count: 0
          };
          setSessions([newSessionItem]);

          fetch(getApiUrl('/chat/session'), {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              session_id: newSid,
              title: 'Cuộc trò chuyện mới',
              profile_name: target,
              space_id: null
            })
          }).catch(console.error);
        }
      } else {
        const newSid = generateSessionId();
        targetSid = newSid;
        setSessionId(newSid);
        if (typeof window !== 'undefined') {
          localStorage.setItem('epa_session_id', newSid);
        }
      }

      setActiveTab('console');

      // Update URL directly to the clean atomic target url
      if (typeof window !== 'undefined' && targetSid) {
        const targetUrl = constructUrl('console', targetSid, target);
        try {
          window.history.pushState(null, '', targetUrl);
        } catch (_) {}
      }
    } catch (err) {
      console.error('Failed to switch agent profile and sync sessions:', err);
    } finally {
      setTimeout(() => {
        isSwitchingProfileRef.current = false;
      }, 150);
    }
  }, []);

  const [openMenuSessionId, setOpenMenuSessionId] = useState<string | null>(null);
  const [editingSessionId, setEditingSessionId] = useState<string | null>(null);
  const [editingTitle, setEditingTitle] = useState<string>('');

  useEffect(() => {
    const handleClickOutside = () => {
      setOpenMenuSessionId(null);
    };
    window.addEventListener('click', handleClickOutside);
    return () => window.removeEventListener('click', handleClickOutside);
  }, []);

  const handleDeleteSession = useCallback(async (sid: string) => {
    setOpenMenuSessionId(null);
    // Optimistically update sessions list immediately
    setSessions(prev => {
      const remaining = prev.filter(s => s.session_id !== sid);
      if (sid === sessionId) {
        if (remaining.length > 0) {
          const nextSid = remaining[0].session_id;
          setSessionId(nextSid);
          if (typeof window !== 'undefined') {
            localStorage.setItem('epa_session_id', nextSid);
          }
        } else {
          // Only if no sessions left at all do we start a new clean chat
          handleNewChat();
        }
      }
      return remaining;
    });

    try {
      const res = await fetch(getApiUrl(`/chat/session/${sid}`), {
        method: 'DELETE'
      });
      if (res.ok) {
        loadSessions();
      }
    } catch (err) {
      console.error('Failed to delete session', err);
      loadSessions();
    }
  }, [sessionId, handleNewChat, loadSessions]);

  const handlePinSession = useCallback(async (sid: string, currentPinned: boolean) => {
    setOpenMenuSessionId(null);
    try {
      const res = await fetch(getApiUrl(`/chat/session/${sid}`), {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ is_pinned: !currentPinned })
      });
      if (res.ok) {
        loadSessions();
      }
    } catch (err) {
      console.error('Failed to pin session', err);
    }
  }, [loadSessions]);

  const handleStartRename = useCallback((sid: string, currentTitle: string) => {
    setOpenMenuSessionId(null);
    setEditingSessionId(sid);
    setEditingTitle(currentTitle || '');
  }, []);

  const handleSaveRename = useCallback(async (sid: string) => {
    const newTitle = editingTitle.trim();
    setEditingSessionId(null);
    if (!newTitle) return;
    try {
      const res = await fetch(getApiUrl(`/chat/session/${sid}`), {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title: newTitle })
      });
      if (res.ok) {
        loadSessions();
      }
    } catch (err) {
      console.error('Failed to rename session', err);
    }
  }, [editingTitle, loadSessions]);

  const fetchActiveProfile = useCallback(async (retryCount = 0) => {
    try {
      if (typeof window !== 'undefined') {
        const route = parseLocationRoute();
        if (route?.agent) {
          setActiveProfileName(route.agent);
          return;
        }
        const saved = localStorage.getItem('epa_active_profile');
        if (saved) {
          setActiveProfileName(saved);
          return;
        }
      }
      const res = await fetch(getApiUrl('/api/profiles'));
      if (res.ok) {
        const json = await res.json();
        const active = json.profiles?.find((p: any) => p.is_active === 1);
        if (active) {
          setActiveProfileName(active.name);
          if (typeof window !== 'undefined') {
            localStorage.setItem('epa_active_profile', active.name);
          }
        }
      } else if (retryCount < 5) {
        setTimeout(() => fetchActiveProfile(retryCount + 1), 1000);
      }
    } catch (e) {
      if (retryCount < 5) {
        setTimeout(() => fetchActiveProfile(retryCount + 1), 1000);
      } else {
        console.error('Không thể lấy active profile sau nhiều lần thử:', e);
      }
    }
  }, []);

  const fetchEmailSettings = useCallback(async () => {
    setEmailLoading(true);
    try {
      const res = await fetch(getApiUrl('/settings/email'));
      const data = await res.json();
      setEmailSettings(data);
    } catch (e) {
      console.error('Failed to load email settings:', e);
    } finally {
      setEmailLoading(false);
    }
  }, []);

  const saveEmailSettings = useCallback(async () => {
    try {
      const res = await fetch(getApiUrl('/settings/email'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(emailSettings)
      });
      if (res.ok) {
        showAlert('Thành công', 'Cấu hình Email SMTP/IMAP đã được lưu thành công vào .env!');
      } else {
        const err = await res.json().catch(() => ({}));
        showAlert('Lỗi lưu cấu hình', err);
      }
    } catch (e) {
      console.error('Failed to save email settings:', e);
      showAlert('Lỗi kết nối', 'Có lỗi xảy ra khi lưu cấu hình.');
    }
  }, [emailSettings, showAlert]);

  useEffect(() => {
    if (isSettingsOpen || activeTab === 'settings') {
      fetchEmailSettings();
    }
  }, [isSettingsOpen, activeTab, fetchEmailSettings]);

  // If activeTab switches to a settings section, open the UnifiedSettingsModal
  useEffect(() => {
    const configTabs: Record<string, SettingsTabId> = {
      settings: 'general',
      agents: 'agents',
      workforce: 'agents',
      models: 'models',
      skills: 'skills',
      mcp: 'mcp',
      channels: 'channels',
      env: 'env',
      system: 'system',
      profile: 'profile'
    };
    if (configTabs[activeTab]) {
      setSettingsTab(configTabs[activeTab]);
      setIsSettingsOpen(true);
    }
  }, [activeTab]);

  // Sync theme
  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
  }, [theme]);

  // Load active session, session list, and active profile on mount
  useEffect(() => {
    if (typeof window !== 'undefined') {
      const route = parseLocationRoute();
      const routeSid = route?.tab === 'console' && route.sessionId ? route.sessionId : null;
      const saved = localStorage.getItem('epa_session_id');
      const targetSid = routeSid || (saved && !saved.startsWith('space_') ? saved : null);
      if (targetSid) {
        setSessionId(targetSid);
        localStorage.setItem('epa_session_id', targetSid);
      } else {
        const sid = generateSessionId();
        localStorage.setItem('epa_session_id', sid);
        setSessionId(sid);
      }
    }
    loadSessions();
    fetchActiveProfile();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Reload and sync sessions when active profile changes
  useEffect(() => {
    if (isSwitchingProfileRef.current) return;
    let cancelled = false;
    const syncProfileSessions = async (retryCount = 0) => {
      try {
        const url = activeProfileName ? `/chat/sessions?profile=${encodeURIComponent(activeProfileName)}` : '/chat/sessions';
        const res = await fetch(getApiUrl(url));
        if (!res.ok) {
          if (retryCount < 5 && !cancelled) {
            setTimeout(() => syncProfileSessions(retryCount + 1), 1000);
          }
          return;
        }
        const data = await res.json();
        if (cancelled) return;
        if (data && data.sessions) {
          const pureChatSessions = (data.sessions as any[]).filter(
            (s) => !s.space_id && !s.session_id?.startsWith('space_')
          );
          setSessions(pureChatSessions);
          const saved = typeof window !== 'undefined' ? localStorage.getItem('epa_session_id') : null;
          const route = typeof window !== 'undefined' ? parseLocationRoute() : null;
          const urlSid = route?.tab === 'console' && route.sessionId ? route.sessionId : null;

          const urlSidValid = urlSid && !urlSid.startsWith('space_') && pureChatSessions.some((s: any) => s.session_id === urlSid);
          const savedValid = saved && !saved.startsWith('space_') && pureChatSessions.some((s: any) => s.session_id === saved);

          if (urlSidValid) {
            setSessionId(urlSid!);
            localStorage.setItem('epa_session_id', urlSid!);
          } else if (savedValid) {
            setSessionId(saved!);
          } else {
            // Phiên làm việc hiện tại không thuộc agent này (do mới chuyển agent) -> áp dụng quy tắc:
            const sessionsWithHistory = pureChatSessions.filter(
              (s: any) => (s.message_count && s.message_count > 0) || (s.title && s.title !== 'Cuộc trò chuyện mới')
            );

            if (sessionsWithHistory.length > 0) {
              // - nếu đã có thì chọn item cuối cùng mới lưu của agent chuyển qua
              const sorted = [...sessionsWithHistory].sort((a, b) => {
                const tA = new Date(a.timestamp || 0).getTime();
                const tB = new Date(b.timestamp || 0).getTime();
                return tB - tA;
              });
              const latestSession = sorted[0];
              setSessionId(latestSession.session_id);
              if (typeof window !== 'undefined') {
                localStorage.setItem('epa_session_id', latestSession.session_id);
              }
            } else {
              // - nếu chưa có lịch sử thì chọn new chat với agent chuyển qua
              const newSid = generateSessionId();
              if (typeof window !== 'undefined') {
                localStorage.setItem('epa_session_id', newSid);
              }
              setSessionId(newSid);
              fetch(getApiUrl('/chat/session'), {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                  session_id: newSid,
                  title: 'Cuộc trò chuyện mới',
                  profile_name: activeProfileName
                })
              }).then(r => r.json()).then(d => {
                if (!cancelled && d && d.sessions) {
                  const filtered = (d.sessions as any[]).filter(
                    (s) => !s.space_id && !s.session_id?.startsWith('space_')
                  );
                  setSessions(filtered);
                }
              }).catch(console.error);
            }
          }
        }
      } catch (err) {
        if (retryCount < 5 && !cancelled) {
          setTimeout(() => syncProfileSessions(retryCount + 1), 1000);
        } else {
          console.error('Failed to sync profile sessions:', err);
        }
      }
    };
    syncProfileSessions();
    return () => { cancelled = true; };
  }, [activeProfileName]);

  const toggleTheme = () => {
    setTheme(prev => prev === 'light' ? 'dark' : 'light');
  };

  const openSettings = (tab: SettingsTabId = 'general') => {
    setSettingsTab(tab);
    setIsSettingsOpen(true);
  };

  const FULL_PAGE_TITLES: Record<string, string> = {
    kanban: 'Kanban Board',
    warroom: 'Team Workspace',
    workflows: 'Workflows',
    documents: 'Tài liệu & Tri thức',
    spaces: 'Living Spaces'
  };
  const isFullPageView = Boolean(FULL_PAGE_TITLES[activeTab]);

  return (
    <CanvasProvider>
      <div className="app-container" style={{ display: 'flex', flexDirection: 'column', height: '100vh', overflow: 'hidden' }}>
        <div className="app-layout" style={{
          display: 'flex',
          flex: 1,
          height: '100vh',
          overflow: 'hidden'
        }}>
          {/* Minimalist Left Sidebar (hidden when in full-page views: Kanban, Workflows, Documents, Living Spaces) */}
          {!isFullPageView && (
            <aside className="sidebar" style={{
              width: isSidebarCollapsed ? '64px' : '260px',
              transition: 'width 0.2s cubic-bezier(0.16, 1, 0.3, 1)',
              overflow: 'hidden',
              flexShrink: 0,
              background: 'var(--sidebar-bg, #f9fafb)',
              borderRight: '1px solid var(--border-color)',
              display: 'flex',
              flexDirection: 'column'
            }}>
              {/* Brand & Collapse Header inside Sidebar */}
              <div style={{
                height: '48px',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                padding: isSidebarCollapsed ? '0 12px' : '0 14px 0 16px',
                borderBottom: '1px solid var(--border-color)',
                flexShrink: 0
              }}>
                <div
                  onClick={() => setActiveTab('console')}
                  style={{ display: 'flex', alignItems: 'center', gap: '8px', cursor: 'pointer' }}
                >
                  <div style={{
                    width: '26px',
                    height: '26px',
                    background: 'linear-gradient(135deg, #1a73e8, #4285f4)',
                    borderRadius: '7px',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    color: '#fff',
                    boxShadow: '0 2px 6px rgba(26, 115, 232, 0.2)'
                  }}>
                    <Sparkles size={15} />
                  </div>
                  {!isSidebarCollapsed && (
                    <span style={{ fontWeight: 700, fontSize: '1rem', letterSpacing: '-0.2px', color: 'var(--text-primary)' }}>
                      AgentOS
                    </span>
                  )}
                </div>
                <button
                  onClick={() => setIsSidebarCollapsed(!isSidebarCollapsed)}
                  aria-label="Thu gọn Sidebar"
                  style={{
                    background: 'transparent',
                    border: 'none',
                    color: 'var(--text-secondary)',
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    padding: '5px',
                    borderRadius: '6px',
                    transition: 'background 0.15s ease'
                  }}
                  onMouseEnter={(e) => e.currentTarget.style.background = 'var(--hover-bg)'}
                  onMouseLeave={(e) => e.currentTarget.style.background = 'transparent'}
                >
                  {isSidebarCollapsed ? <ChevronRight size={17} /> : <ChevronLeft size={17} />}
                </button>
              </div>

              {/* Top Quick Action Icons: Home (with label "Home"), Tài liệu, Living Space */}
              <div style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: isSidebarCollapsed ? 'center' : 'flex-start',
                gap: '6px',
                padding: isSidebarCollapsed ? '6px 4px 4px' : '6px 12px 4px',
                flexShrink: 0
              }}>
                <button
                  type="button"
                  title="Home"
                  onClick={() => setActiveTab('console')}
                  style={{
                    background: activeTab === 'console' ? 'var(--active-bg, #f0f4f9)' : 'transparent',
                    border: 'none',
                    color: 'var(--text-secondary, #475569)',
                    padding: isSidebarCollapsed ? '5px' : '4px 8px',
                    borderRadius: '6px',
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '5px',
                    fontSize: '0.82rem',
                    fontWeight: activeTab === 'console' ? 600 : 500,
                    transition: 'all 0.15s ease'
                  }}
                >
                  <Home size={15} />
                  {!isSidebarCollapsed && <span>Home</span>}
                </button>
                <button
                  type="button"
                  title="Tài liệu & Tri thức"
                  onClick={() => setActiveTab('documents')}
                  style={{
                    background: activeTab === 'documents' ? 'var(--active-bg, #f0f4f9)' : 'transparent',
                    border: 'none',
                    color: activeTab === 'documents' ? 'var(--accent-color)' : 'var(--text-secondary)',
                    padding: '4px 6px',
                    borderRadius: '6px',
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    transition: 'all 0.15s ease'
                  }}
                >
                  <BookOpen size={16} />
                </button>
                <button
                  type="button"
                  title="Living Spaces"
                  onClick={() => setActiveTab('spaces')}
                  style={{
                    background: activeTab === 'spaces' ? 'var(--active-bg, #f0f4f9)' : 'transparent',
                    border: 'none',
                    color: activeTab === 'spaces' ? 'var(--accent-color)' : 'var(--text-secondary)',
                    padding: '4px 6px',
                    borderRadius: '6px',
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    transition: 'all 0.15s ease'
                  }}
                >
                  <Layers size={16} />
                </button>
              </div>

              {/* Primary Chat Navigation Pill */}
              <div style={{ padding: isSidebarCollapsed ? '4px 6px' : '4px 14px' }}>
                <div
                  className={`sidebar-item ${activeTab === 'console' ? 'active' : ''}`}
                  onClick={() => setActiveTab('console')}
                  title="Chat"
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: isSidebarCollapsed ? 'center' : 'flex-start',
                    padding: isSidebarCollapsed ? '10px 0' : '9px 12px',
                    gap: isSidebarCollapsed ? '0' : '10px',
                    borderRadius: '8px',
                    cursor: 'pointer',
                    transition: 'all 0.15s ease',
                    fontSize: '0.88rem',
                    fontWeight: activeTab === 'console' ? 600 : 500,
                    color: activeTab === 'console' ? 'var(--accent-color)' : 'var(--text-secondary)',
                    background: activeTab === 'console' ? 'var(--active-bg, #f0f4f9)' : 'transparent'
                  }}
                >
                  <MessageSquare size={17} />
                  {!isSidebarCollapsed && <span>Chat</span>}
                </div>
              </div>

              {/* Workspaces Section */}
              {!isSidebarCollapsed && (
                <div style={{
                  padding: '18px 18px 8px',
                  color: 'var(--text-secondary)',
                  fontSize: '0.74rem',
                  fontWeight: 600,
                  letterSpacing: '0.4px',
                  textTransform: 'uppercase'
                }}>
                  Workspaces
                </div>
              )}
              <nav style={{
                padding: isSidebarCollapsed ? '4px 6px' : '2px 14px',
                display: 'flex',
                flexDirection: 'column',
                gap: '6px'
              }}>
                <div
                  className={`sidebar-item ${activeTab === 'warroom' ? 'active' : ''}`}
                  onClick={() => setActiveTab('warroom')}
                  title="Team Workspace"
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: isSidebarCollapsed ? 'center' : 'flex-start',
                    padding: isSidebarCollapsed ? '10px 0' : '8px 12px',
                    gap: isSidebarCollapsed ? '0' : '10px',
                    borderRadius: '8px',
                    cursor: 'pointer',
                    fontSize: '0.86rem',
                    fontWeight: activeTab === 'warroom' ? 600 : 400,
                    color: activeTab === 'warroom' ? 'var(--accent-color)' : 'var(--text-primary)',
                    background: activeTab === 'warroom' ? 'var(--active-bg, #f0f4f9)' : 'transparent'
                  }}
                >
                  <Users size={17} />
                  {!isSidebarCollapsed && <span>Team Workspace</span>}
                </div>
                <div
                  className={`sidebar-item ${activeTab === 'workflows' ? 'active' : ''}`}
                  onClick={() => setActiveTab('workflows')}
                  title="Workflows"
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: isSidebarCollapsed ? 'center' : 'flex-start',
                    padding: isSidebarCollapsed ? '10px 0' : '8px 12px',
                    gap: isSidebarCollapsed ? '0' : '10px',
                    borderRadius: '8px',
                    cursor: 'pointer',
                    fontSize: '0.86rem',
                    fontWeight: activeTab === 'workflows' ? 600 : 400,
                    color: activeTab === 'workflows' ? 'var(--accent-color)' : 'var(--text-primary)',
                    background: activeTab === 'workflows' ? 'var(--active-bg, #f0f4f9)' : 'transparent'
                  }}
                >
                  <GitFork size={17} />
                  {!isSidebarCollapsed && <span>Workflows</span>}
                </div>
              </nav>

              {/* Recents Conversation History */}
              {!isSidebarCollapsed && (
                <div style={{ flex: 1, minHeight: 0, display: 'flex', flexDirection: 'column', padding: '12px 14px', overflow: 'hidden' }}>
                  <div
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      padding: '16px 4px 8px',
                      color: 'var(--text-secondary)',
                      fontSize: '0.78rem',
                      fontWeight: 600,
                      cursor: 'pointer',
                      letterSpacing: '0.4px',
                      textTransform: 'uppercase'
                    }}
                    onClick={() => setSessionsExpanded(!sessionsExpanded)}
                  >
                    <span>Recents</span>
                    {sessionsExpanded ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
                  </div>

                  {sessionsExpanded && (
                    <div
                      className="recents-scroll-container"
                      style={{
                        flex: 1,
                        display: 'flex',
                        flexDirection: 'column',
                        gap: '2px',
                        marginTop: '4px',
                        paddingRight: '2px'
                      }}
                    >
                      {sessions.filter(s => !s.space_id && !s.session_id?.startsWith('space_')).length === 0 ? (
                        <div style={{ padding: '8px 6px', fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
                          Chưa có hội thoại nào
                        </div>
                      ) : (
                        sessions
                          .filter(s => !s.space_id && !s.session_id?.startsWith('space_'))
                          .map((s, index) => {
                            const isActive = s.session_id === sessionId && activeTab === 'console';
                            const isNearBottom = index >= sessions.length - 2 && sessions.length > 3;

                            return (
                              <div
                                key={s.session_id}
                                className="session-item"
                                onClick={() => {
                                  setSessionId(s.session_id);
                                  localStorage.setItem('epa_session_id', s.session_id);
                                  setActiveTab('console');
                                }}
                                style={{
                                  position: 'relative',
                                  padding: '7px 8px 7px 10px',
                                  borderRadius: '8px',
                                  fontSize: '0.84rem',
                                  cursor: 'pointer',
                                  color: isActive ? 'var(--accent-color)' : 'var(--text-primary)',
                                  background: isActive ? 'var(--active-bg, #f0f4f9)' : 'transparent',
                                  fontWeight: isActive ? 600 : 400,
                                  display: 'flex',
                                  justifyContent: 'space-between',
                                  alignItems: 'center',
                                  transition: 'all 0.15s ease'
                                }}
                                onMouseEnter={(e) => {
                                  if (!isActive) e.currentTarget.style.background = 'var(--hover-bg, #f3f4f6)';
                                }}
                                onMouseLeave={(e) => {
                                  if (!isActive) e.currentTarget.style.background = 'transparent';
                                }}
                              >
                                {editingSessionId === s.session_id ? (
                                  <input
                                    type="text"
                                    autoFocus
                                    value={editingTitle}
                                    onChange={(e) => setEditingTitle(e.target.value)}
                                    onClick={(e) => e.stopPropagation()}
                                    onKeyDown={(e) => {
                                      if (e.key === 'Enter') handleSaveRename(s.session_id);
                                      if (e.key === 'Escape') setEditingSessionId(null);
                                    }}
                                    onBlur={() => handleSaveRename(s.session_id)}
                                    style={{
                                      flex: 1,
                                      minWidth: 0,
                                      padding: '3px 6px',
                                      borderRadius: '4px',
                                      border: '1px solid var(--accent-color, #2563eb)',
                                      background: 'var(--panel-bg, #ffffff)',
                                      color: 'var(--text-primary, #0f172a)',
                                      fontSize: '0.83rem',
                                      outline: 'none'
                                    }}
                                  />
                                ) : (
                                  <div style={{ display: 'flex', alignItems: 'center', gap: '6px', overflow: 'hidden', minWidth: 0, flex: 1, paddingRight: '4px' }}>
                                    {s.is_pinned ? (
                                      <Pin
                                        size={12}
                                        style={{
                                          color: 'var(--accent-color, #2563eb)',
                                          transform: 'rotate(45deg)',
                                          flexShrink: 0
                                        }}
                                      />
                                    ) : null}
                                    {activeSessions.has(s.session_id) && (
                                      <span title="Đang xử lý nền (Deep Research)" style={{ display: 'inline-flex', alignItems: 'center', flexShrink: 0 }}>
                                        <Loader2
                                          size={12}
                                          style={{
                                            color: 'var(--accent-color, #2563eb)',
                                            animation: 'spin 1.5s linear infinite'
                                          }}
                                        />
                                      </span>
                                    )}
                                    <span
                                      style={{
                                        overflow: 'hidden',
                                        textOverflow: 'ellipsis',
                                        whiteSpace: 'nowrap'
                                      }}
                                      title={s.title}
                                    >
                                      {s.title || "Cuộc trò chuyện mới"}
                                    </span>
                                  </div>
                                )}

                                {/* 3-dots action menu trigger */}
                                <div style={{ position: 'relative', flexShrink: 0 }} onClick={(e) => e.stopPropagation()}>
                                  <button
                                    className={`session-menu-btn ${openMenuSessionId === s.session_id ? 'active' : ''}`}
                                    onClick={(e) => {
                                      e.stopPropagation();
                                      setOpenMenuSessionId(openMenuSessionId === s.session_id ? null : s.session_id);
                                    }}
                                    title="Tùy chọn phiên"
                                  >
                                    <MoreVertical size={14} />
                                  </button>

                                  {openMenuSessionId === s.session_id && (
                                    <div
                                      className="recent-item-menu"
                                      style={{
                                        top: isNearBottom ? 'auto' : 'calc(100% + 4px)',
                                        bottom: isNearBottom ? 'calc(100% + 4px)' : 'auto'
                                      }}
                                      onClick={(e) => e.stopPropagation()}
                                    >
                                      <button
                                        type="button"
                                        className="recent-menu-item"
                                        onClick={() => handlePinSession(s.session_id, !!s.is_pinned)}
                                      >
                                        <Pin size={14} style={{ transform: 'rotate(45deg)' }} />
                                        <span>{s.is_pinned ? 'Bỏ ghim' : 'Ghim'}</span>
                                      </button>
                                      <button
                                        type="button"
                                        className="recent-menu-item"
                                        onClick={() => handleStartRename(s.session_id, s.title)}
                                      >
                                        <Pencil size={14} />
                                        <span>Đổi tên</span>
                                      </button>
                                      <button
                                        type="button"
                                        className="recent-menu-item danger"
                                        onClick={() => {
                                          setOpenMenuSessionId(null);
                                          handleDeleteSession(s.session_id);
                                        }}
                                      >
                                        <Trash2 size={14} />
                                        <span>Xoá</span>
                                      </button>
                                    </div>
                                  )}
                                </div>
                              </div>
                            );
                          })
                      )}
                    </div>
                  )}
                </div>
              )}

              {/* Bottom Sidebar Footer: User Profile + Settings Trigger */}
              <div style={{
                marginTop: 'auto',
                borderTop: '1px solid var(--border-color)',
                padding: isSidebarCollapsed ? '12px 8px' : '12px 14px',
                display: 'flex',
                alignItems: 'center',
                justifyContent: isSidebarCollapsed ? 'center' : 'space-between',
                background: 'var(--sidebar-bg, #f9fafb)',
                flexShrink: 0
              }}>
                <div
                  onClick={() => openSettings('profile')}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '10px',
                    cursor: 'pointer',
                    overflow: 'hidden'
                  }}
                  title="Hồ sơ người dùng"
                >
                  <div style={{
                    width: '32px',
                    height: '32px',
                    borderRadius: '50%',
                    background: 'linear-gradient(135deg, #0969da, #2ea043)',
                    color: '#ffffff',
                    fontWeight: 700,
                    fontSize: '0.85rem',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    flexShrink: 0
                  }}>
                    {activeProfileName ? activeProfileName.charAt(0).toUpperCase() : 'U'}
                  </div>
                  {!isSidebarCollapsed && (
                    <div style={{ overflow: 'hidden' }}>
                      <div style={{ fontSize: '0.86rem', fontWeight: 600, color: 'var(--text-primary)', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                        {activeProfileName}
                      </div>
                      <div style={{ fontSize: '0.72rem', color: 'var(--text-secondary)' }}>
                        Pro Tier
                      </div>
                    </div>
                  )}
                </div>

                {!isSidebarCollapsed && (
                  <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                    <button
                      onClick={toggleTheme}
                      title={theme === 'dark' ? "Chuyển sang giao diện Sáng" : "Chuyển sang giao diện Tối"}
                      style={{
                        background: 'transparent',
                        border: 'none',
                        color: 'var(--text-secondary)',
                        cursor: 'pointer',
                        padding: '6px',
                        borderRadius: '6px',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center'
                      }}
                      onMouseEnter={(e) => e.currentTarget.style.background = 'var(--hover-bg)'}
                      onMouseLeave={(e) => e.currentTarget.style.background = 'transparent'}
                    >
                      {theme === 'dark' ? <Sun size={17} /> : <Moon size={17} />}
                    </button>
                    <button
                      onClick={() => openSettings('general')}
                      title="Cài đặt hệ thống (Settings)"
                      style={{
                        background: 'transparent',
                        border: 'none',
                        color: 'var(--text-secondary)',
                        cursor: 'pointer',
                        padding: '6px',
                        borderRadius: '6px',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center'
                      }}
                      onMouseEnter={(e) => e.currentTarget.style.background = 'var(--hover-bg)'}
                      onMouseLeave={(e) => e.currentTarget.style.background = 'transparent'}
                    >
                      <SettingsIcon size={17} />
                    </button>
                  </div>
                )}
              </div>
            </aside>
          )}

          {/* Main Content Area */}
          <main className={`main-content ${activeTab === 'console' ? 'main-content-chat' : (activeTab === 'agents' ? 'main-content-scrollable' : '')}`} style={{ flex: 1, minWidth: 0, height: '100%', overflow: 'hidden', display: 'flex', flexDirection: 'column' }}>
            <div className="content-pane chat-pane-full" style={{ flex: 1, display: 'flex', flexDirection: 'column', height: '100%', minHeight: 0 }}>
              {/* Chat DualPaneWorkspace: Preserved in DOM to ensure zero-lag instant switching between tabs */}
              <div style={{
                display: activeTab === 'console' ? 'flex' : 'none',
                flex: 1,
                flexDirection: 'column',
                height: '100%',
                minHeight: 0
              }}>
                <DualPaneWorkspace
                  sessionId={sessionId}
                  setSessionId={setSessionId}
                  sessions={sessions}
                  loadSessions={loadSessions}
                  handleNewChat={handleNewChat}
                  activeProfileName={activeProfileName}
                  onActivateProfile={handleSwitchAgentProfile}
                  onOpenManageProfiles={handleOpenManageProfiles}
                  isSidebarCollapsed={isSidebarCollapsed}
                />
              </div>

              {activeTab === 'kanban' && <TeamRoom onBack={() => setActiveTab('console')} initialView="board" />}
              {activeTab === 'warroom' && <TeamRoom onBack={() => setActiveTab('console')} />}
              {activeTab === 'workflows' && <Workflows onBack={() => setActiveTab('console')} />}
              {activeTab === 'documents' && <DocumentHub onBack={() => setActiveTab('console')} isSidebarCollapsed={false} />}
              {activeTab === 'spaces' && (
                <SpaceWorkspace
                  initialSpaceId={initialSpacePage?.spaceId}
                  initialPageId={initialSpacePage?.pageId}
                  onBack={() => setActiveTab('console')}
                  isSidebarCollapsed={false}
                />
              )}
              {activeTab === 'workforce' && (
                <WorkforceStudio
                  onActivateProfile={handleSwitchAgentProfile}
                  onNavigateToChat={() => setActiveTab('console')}
                  isSidebarCollapsed={isSidebarCollapsed}
                />
              )}
              {activeTab === 'company' && (
                <AICompanyHub
                  onBack={() => setActiveTab('console')}
                  isSidebarCollapsed={isSidebarCollapsed}
                  initialTab={companySubTab}
                  onActivateProfile={handleSwitchAgentProfile}
                />
              )}
              {activeTab === 'agents' && <AgentsManager onActivateProfile={handleSwitchAgentProfile} onNavigateToChat={() => setActiveTab('console')} />}
              {activeTab === 'employees' && <EmployeesStudio />}
              {activeTab === 'patterns' && <PatternStudio />}
              {activeTab === 'knowledge' && <KnowledgeGraph />}
              {activeTab === 'analytics' && <Analytics />}
              {activeTab === 'system' && <SystemMonitor />}
              {activeTab === 'profile' && <UserProfile />}
              {activeTab === 'sessions' && <SessionHistory />}
              {activeTab === 'cron' && <CronManager />}
              {activeTab === 'skills' && <SkillsManager />}
              {activeTab === 'mcp' && <McpManager />}
              {activeTab === 'channels' && <ChannelsManager />}
              {activeTab === 'models' && <ModelsManager />}
              {activeTab === 'env' && <EnvManager />}
              {activeTab === 'pty' && (
                <div style={{ flex: 1, display: 'flex', flexDirection: 'column', minHeight: '600px', height: '100%' }}>
                  <Terminal />
                </div>
              )}
            </div>
          </main>
        </div>

        {/* Unified Settings Modal */}
        <UnifiedSettingsModal
          isOpen={isSettingsOpen}
          onClose={() => {
            setIsSettingsOpen(false);
            if (activeTab === 'settings') setActiveTab('console');
          }}
          initialTab={settingsTab}
          theme={theme}
          onToggleTheme={toggleTheme}
          systemdActive={systemdActive}
          onToggleSystemd={() => setSystemdActive(!systemdActive)}
          emailSettings={emailSettings}
          setEmailSettings={setEmailSettings}
          emailLoading={emailLoading}
          onSaveEmailSettings={saveEmailSettings}
          onActivateProfile={handleSwitchAgentProfile}
          onNavigateToChat={() => {
            setIsSettingsOpen(false);
            setActiveTab('console');
          }}
        />
      </div>
    </CanvasProvider>
  );
}
