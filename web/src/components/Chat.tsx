'use client';

import React, { useState, useRef, useEffect, useCallback, useMemo } from 'react';
import ReactMarkdown from 'react-markdown';
import { getApiUrl } from '../utils/api';
import remarkMath from 'remark-math';
import remarkGfm from 'remark-gfm';
import rehypeKatex from 'rehype-katex';
import 'katex/dist/katex.min.css';

import {
  Message,
  ChatSession,
  ChatProps,
  parseThinkingContent,
  preprocessMarkdown,
  generateSessionId,
} from '../lib/chat-utils';

import { ChatMessageItem } from './chat/ChatMessageItem';
import SaveToSpaceModal from './common/SaveToSpaceModal';
import {
  FileText,
  Image as ImageIcon,
  Send,
  Square,
  Plus,
  Settings,
  Phone,
  Sparkles,
  MoreHorizontal,
  MessageSquare,
  Mic,
  ArrowUp,
  Bot,
  ChevronDown,
  Loader2,
  CheckCircle2,
  Clock,
  Maximize2,
  Minimize2,
  Globe
} from 'lucide-react';
import { isTechnicalAgent } from '../utils/agent-roles';
import { useCanvas } from '../context/CanvasContext';
import HtmlPreviewFrame, { isHtmlOrSvgPath } from './workspace/HtmlPreviewFrame';
import { useVoiceCall } from '../hooks/useVoiceCall';
import { CallViewModal } from './CallViewModal';
import { TakeoverModal } from './TakeoverModal';
import { LearningSkillsModal } from './LearningSkillsModal';

interface AttachedFileItem {
  id: string;
  file: File;
  name: string;
  size: number;
  type: 'document' | 'image';
  fileExt: string;
  status: 'uploading' | 'processing' | 'ready' | 'error';
  documentId?: number;
  projectId?: number;
  errorMsg?: string;
  previewUrl?: string;
}

interface MessageItemProps {
  msg: Message;
  idx: number;
  copiedId: string | null;
  isLoading: boolean;
  onCopy: (id: string, text: string) => void;
  onRegenerate: (idx: number) => void;
  onDelete: (id: string) => void;
  onOpenChunkPreview: (chunkId: string) => void;
  onOpenFilePreview: (path: string) => void;
  onSaveToSpace?: (content: string) => void;
  onOpenWarRoom?: (goalId: string) => void;
}

const MessageItem = React.memo(function MessageItem({
  msg,
  idx,
  copiedId,
  isLoading,
  onCopy,
  onRegenerate,
  onDelete,
  onOpenChunkPreview,
  onOpenFilePreview,
  onSaveToSpace,
  onOpenWarRoom,
}: MessageItemProps) {
  return (
    <ChatMessageItem
      message={{
        id: msg.id,
        role: msg.role,
        content: msg.content,
        receipt: (msg as any).receipt,
        team_delegation_receipt: (msg as any).team_delegation_receipt,
      }}
      index={idx}
      isLoading={isLoading}
      onCopy={(text) => onCopy(msg.id, text)}
      onRegenerate={onRegenerate}
      onDelete={onDelete}
      onOpenChunkPreview={onOpenChunkPreview}
      onOpenFilePreview={onOpenFilePreview}
      onSaveToSpace={onSaveToSpace}
      onOpenWarRoom={onOpenWarRoom}
    />
  );
});

function parseActionsFromText(text: string): any[] {
  if (!text) return [];
  const actions: any[] = [];
  
  const trimmed = text.trim();
  if (trimmed.startsWith('{') && trimmed.endsWith('}')) {
    try {
      const parsed = JSON.parse(trimmed);
      if (parsed && typeof parsed === 'object' && (parsed.action || parsed.type)) {
        actions.push(parsed);
      }
    } catch (_) {}
  }

  const codeBlockRegex = /```(?:[a-zA-Z0-9_-]+)?\s*([\s\S]*?)```/g;
  let match;
  while ((match = codeBlockRegex.exec(text)) !== null) {
    const blockContent = match[1].trim();
    if (blockContent.startsWith('{') && blockContent.endsWith('}')) {
      try {
        const parsed = JSON.parse(blockContent);
        if (parsed && typeof parsed === 'object' && (parsed.action || parsed.type)) {
          actions.push(parsed);
        }
      } catch (_) {}
    }
  }

  if (actions.length === 0 && (
    text.includes('WORKFLOW_TRIGGERED') ||
    text.includes('LIVING_PAGE_CREATED') ||
    text.includes('REVIEW_PROPOSED')
  )) {
    const jsonMatches = text.match(/\{[^{}]*"action"\s*:\s*"[^"]+"[^{}]*\}/g);
    if (jsonMatches) {
      for (const jm of jsonMatches) {
        try {
          const parsed = JSON.parse(jm);
          if (parsed && (parsed.action || parsed.type)) {
            actions.push(parsed);
          }
        } catch (_) {}
      }
    }
  }

  return actions;
}

const getDynamicGreeting = (): string => {
  const hour = new Date().getHours();
  if (hour >= 5 && hour < 12) {
    return 'Good morning.';
  } else if (hour >= 12 && hour < 18) {
    return 'Good afternoon.';
  } else {
    return 'Good evening.';
  }
};

export default function Chat({
  sessionId,
  setSessionId,
  sessions,
  loadSessions,
  handleNewChat,
  activeProfileName,
  onActivateProfile,
  onManageProfiles,
  onOpenManageProfiles,
  onOpenWarRoom,
}: ChatProps) {
  const handleOpenSettings = onManageProfiles || onOpenManageProfiles;
  const sessionList = sessions || [];
  const currentSessionId = sessionId;
  const [profileList, setProfileList] = useState<any[]>([]);
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [thinkingSteps, setThinkingSteps] = useState<string[]>([]);
  const [partialResponse, setPartialResponse] = useState('');
  const [elapsedSeconds, setElapsedSeconds] = useState(0);

  useEffect(() => {
    let timer: NodeJS.Timeout | null = null;
    if (isLoading) {
      timer = setInterval(() => {
        setElapsedSeconds((prev) => prev + 1);
      }, 1000);
    } else {
      setElapsedSeconds(0);
    }
    return () => {
      if (timer) clearInterval(timer);
    };
  }, [isLoading]);

  const formatTimer = (sec: number) => {
    const m = Math.floor(sec / 60);
    const s = sec % 60;
    return `${m < 10 ? '0' : ''}${m}:${s < 10 ? '0' : ''}${s}`;
  };
  const [greetingText, setGreetingText] = useState<string>(getDynamicGreeting);
  const abortControllerRef = useRef<AbortController | null>(null);
  const pollingIntervalRef = useRef<NodeJS.Timeout | null>(null);

  useEffect(() => {
    const updateGreeting = () => {
      setGreetingText(getDynamicGreeting());
    };
    updateGreeting();
    const interval = setInterval(updateGreeting, 60000);
    return () => clearInterval(interval);
  }, []);

  // Attached files state & Gemini popover menu state
  const [attachedFiles, setAttachedFiles] = useState<AttachedFileItem[]>([]);
  const [showAttachMenu, setShowAttachMenu] = useState(false);
  const [showMoreAgentsMenu, setShowMoreAgentsMenu] = useState(false);
  const [selectedAgentCombo, setSelectedAgentCombo] = useState<string>('');
  const attachMenuRef = useRef<HTMLDivElement>(null);
  const docInputRef = useRef<HTMLInputElement>(null);
  const imageInputRef = useRef<HTMLInputElement>(null);
  const fileInputRef = docInputRef;

  const [agentStatus, setAgentStatus] = useState<{
    status: 'idle' | 'thinking' | 'waiting_input';
    question?: string;
    options?: string[];
  }>({ status: 'idle' });

  // Save to Space Modal state
  const [saveToSpaceModalOpen, setSaveToSpaceModalOpen] = useState(false);
  const [saveToSpaceContent, setSaveToSpaceContent] = useState('');

  const handleOpenSaveToSpace = useCallback((content: string) => {
    setSaveToSpaceContent(content);
    setSaveToSpaceModalOpen(true);
  }, []);

  // NotebookLM Citation Preview Modal state
  const [chunkModal, setChunkModal] = useState<{
    show: boolean;
    chunkId: string;
    documentName: string;
    pageNumber?: number;
    content: string;
    filePath?: string;
    loading: boolean;
    error: string | null;
  }>({
    show: false,
    chunkId: '',
    documentName: '',
    content: '',
    loading: false,
    error: null,
  });

  const openChunkPreview = useCallback(async (chunkId: string) => {
    setChunkModal({
      show: true,
      chunkId,
      documentName: 'Đang tải...',
      content: '',
      loading: true,
      error: null,
    });

    try {
      const res = await fetch(getApiUrl(`/api/chunks/${chunkId}`));
      if (res.ok) {
        const data = await res.json();
        setChunkModal({
          show: true,
          chunkId,
          documentName: data.document_name || `Document #${data.document_id}`,
          pageNumber: data.page_number,
          content: data.content || '',
          filePath: data.file_path,
          loading: false,
          error: null,
        });
      } else {
        setChunkModal(prev => ({
          ...prev,
          loading: false,
          error: `Không tìm thấy thông tin chi tiết cho chunk #${chunkId}`
        }));
      }
    } catch (err: any) {
      setChunkModal(prev => ({
        ...prev,
        loading: false,
        error: err.message || 'Lỗi kết nối khi tải trích dẫn'
      }));
    }
  }, []);

  // Theme management state
  const [theme, setTheme] = useState<'light' | 'dark'>(() => {
    if (typeof window !== 'undefined') {
      const saved = document.documentElement.getAttribute('data-theme');
      return (saved as 'light' | 'dark') || 'light';
    }
    return 'light';
  });

  const toggleTheme = () => {
    const nextTheme = theme === 'light' ? 'dark' : 'light';
    setTheme(nextTheme);
    document.documentElement.setAttribute('data-theme', nextTheme);
  };

  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [activeActionId, setActiveActionId] = useState<string | null>(null);

  // Side-panel file previewer state
  const [previewFile, setPreviewFile] = useState<{
    show: boolean;
    path: string;
    filename: string;
    content: string;
    loading: boolean;
    error: string | null;
  }>({
    show: false,
    path: '',
    filename: '',
    content: '',
    loading: false,
    error: null,
  });
  const [isPreviewFullscreen, setIsPreviewFullscreen] = useState(false);

  // Living Canvas Context integration
  const {
    mode: canvasMode,
    payload: canvasPayload,
    openDocument,
    openReview,
    openArtifact,
    openWorkflow,
    openWarRoom,
    closeCanvas
  } = useCanvas();
  const isCanvasOpen = canvasMode !== 'closed';

  const processedActionKeysRef = useRef<Set<string>>(new Set());

  const handleCanvasAction = useCallback((action: any) => {
    if (!action || typeof action !== 'object') return;
    const actionType = action.action || action.type;
    const actionKey = `${actionType}_${action.run_id || ''}_${action.crew_id || ''}_${action.page_id || ''}_${action.review_id || ''}_${action.goal_id || ''}`;
    if (processedActionKeysRef.current.has(actionKey)) return;
    processedActionKeysRef.current.add(actionKey);

    if (actionType === 'WORKFLOW_TRIGGERED') {
      openWorkflow(action.run_id || action.crew_id, action.crew_id);
    } else if (actionType === 'LIVING_PAGE_CREATED') {
      openDocument(action.page_id);
    } else if (actionType === 'REVIEW_PROPOSED') {
      openReview(action.review_id);
    } else if (actionType === 'TEAM_DELEGATION' && action.goal_id) {
      if (onOpenWarRoom) {
        onOpenWarRoom(action.goal_id);
      } else {
        openWarRoom(action.goal_id);
      }
    }
  }, [openWorkflow, openDocument, openReview, openWarRoom, onOpenWarRoom]);

  const handleToggleCanvas = useCallback(async () => {
    if (isCanvasOpen) {
      closeCanvas();
      return;
    }

    // 1. If there's an existing canvas payload, restore it
    if (canvasPayload && canvasPayload.content) {
      if (canvasPayload.reviewId) {
        openReview(canvasPayload);
      } else {
        openDocument(
          canvasPayload.spaceId || 'default',
          canvasPayload.pageId || 'current',
          canvasPayload.title,
          canvasPayload.content
        );
      }
      return;
    }

    // 2. Scan recent messages to find any mentioned file path
    let foundPath: string | null = null;
    let fallbackText = '';
    let fallbackTitle = `Bản thảo: ${activeProfileName}`;

    for (let i = messages.length - 1; i >= 0; i--) {
      const msg = messages[i];
      if (msg.role === 'assistant' && msg.content) {
        if (!fallbackText) fallbackText = msg.content;
        const pathMatch = msg.content.match(/(?:temp\/[^\s`"']+|\b[A-Za-z0-9_\-]+\/chapter[A-Za-z0-9_\-\.]+\.md|chapter\d+\.md)/i);
        if (pathMatch) {
          foundPath = pathMatch[0].trim();
          break;
        }
      }
    }

    if (foundPath) {
      try {
        const res = await fetch(getApiUrl(`/cron/result/file?path=${encodeURIComponent(foundPath)}`));
        if (res.ok) {
          const data = await res.json();
          if (data && data.content) {
            openArtifact(foundPath, 'markdown', data.content);
            return;
          }
        }
      } catch (e) {
        console.warn('Could not read file for canvas toggle:', e);
      }
    }

    // 3. Fallback: open canvas with assistant text or default editor
    const isConversationalClaim = 
      fallbackText.includes('Thẻ Thẩm Định') || 
      fallbackText.includes('Review Card') || 
      fallbackText.includes('Phê duyệt & Lưu') ||
      fallbackText.includes('bản nháp chi tiết vào') ||
      fallbackText.startsWith('Tôi đã hoàn tất') ||
      fallbackText.startsWith('Tôi đã hoàn thành');

    const cleanFallback = isConversationalClaim ? '' : fallbackText;

    const titleMatch = cleanFallback.match(/(Chương\s+\d+[^:\n\.\*]*[:\s\-]*[^\n\.\*]*)/i);
    if (titleMatch) {
      fallbackTitle = titleMatch[1].trim();
    }

    openDocument(
      'default',
      'current-draft',
      fallbackTitle,
      cleanFallback || '# Living Canvas\n\nBạn có thể bắt đầu soạn thảo, ghi chú hoặc yêu cầu Agent hỗ trợ sáng tác tại đây.'
    );
  }, [isCanvasOpen, closeCanvas, canvasPayload, openReview, openDocument, openArtifact, messages, activeProfileName]);

  const openFilePreview = useCallback(async (filePath: string) => {
    let cleanPath = filePath.trim();
    // Strip file:// prefix if present
    if (cleanPath.startsWith('file://')) {
      cleanPath = cleanPath.replace('file://', '');
    }
    const filename = cleanPath.split('/').pop() || cleanPath;

    // First attempt to open directly in Living Canvas side-by-side
    try {
      const res = await fetch(getApiUrl(`/cron/result/file?path=${encodeURIComponent(cleanPath)}`));
      if (res.ok) {
        const data = await res.json();
        const fileContent = data.content || '';
        if (openArtifact) {
          const resolvedPath = data.path || cleanPath;
          const artifactType = isHtmlOrSvgPath(resolvedPath) ? 'html' : 'markdown';
          openArtifact(resolvedPath, artifactType, fileContent);
          return;
        }
      }
    } catch (err: any) {
      console.warn('Could not load file for canvas preview, falling back to modal:', err);
    }

    setPreviewFile({
      show: true,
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
        setPreviewFile(prev => ({
          ...prev,
          loading: false,
          content: data.content || '',
          path: data.path || prev.path,
          filename: data.filename || prev.filename,
        }));
      } else {
        const errJson = await res.json().catch(() => ({ detail: 'Không thể đọc tập tin' }));
        setPreviewFile(prev => ({
          ...prev,
          loading: false,
          error: errJson.detail || 'Không tìm thấy tập tin hoặc tập tin không hợp lệ',
        }));
      }
    } catch (err: any) {
      setPreviewFile(prev => ({
        ...prev,
        loading: false,
        error: err.message || 'Lỗi kết nối khi tải tập tin',
      }));
    }
  }, [openArtifact]);

  const closeFilePreview = () => {
    setPreviewFile(prev => ({ ...prev, show: false }));
    setIsPreviewFullscreen(false);
  };

  // Custom modal dialog state
  const [modal, setModal] = useState<{
    show: boolean;
    title: string;
    message: string;
    type: 'confirm' | 'alert';
    onConfirm?: () => void;
    onCancel?: () => void;
  }>({
    show: false,
    title: '',
    message: '',
    type: 'alert'
  });

  const fetchProfilesList = async (retryCount = 0) => {
    try {
      const res = await fetch(getApiUrl('/api/profiles'));
      if (res.ok) {
        const json = await res.json();
        const validProfiles = (json.profiles || []).filter((p: any) => {
          const name = (p.name || '').toLowerCase();
          return !name.startsWith('test_') && !name.startsWith('test-') && !name.includes('test_agent');
        });
        setProfileList(validProfiles);
      } else if (retryCount < 5) {
        setTimeout(() => fetchProfilesList(retryCount + 1), 1000);
      }
    } catch (e) {
      if (retryCount < 5) {
        setTimeout(() => fetchProfilesList(retryCount + 1), 1000);
      } else {
        console.error('Không thể lấy danh sách profiles cho combobox:', e);
      }
    }
  };

  const chatProfiles = useMemo(() => {
    return profileList.filter((p: any) => {
      const name = (p.name || '').toLowerCase();
      const isTest = name.startsWith('test_') || name.startsWith('test-') || name.includes('test_agent');
      return !isTest && Boolean(p.is_chat_enabled);
    });
  }, [profileList]);

  useEffect(() => {
    fetchProfilesList();
    const handleProfilesUpdated = () => {
      fetchProfilesList();
    };
    window.addEventListener('agent-profiles-updated', handleProfilesUpdated);
    window.addEventListener('focus', handleProfilesUpdated);
    return () => {
      window.removeEventListener('agent-profiles-updated', handleProfilesUpdated);
      window.removeEventListener('focus', handleProfilesUpdated);
    };
  }, []);

  useEffect(() => {
    if (profileList.length > 0 && activeProfileName) {
      const isDefault = activeProfileName.toLowerCase() === 'default';
      const isValid = isDefault || profileList.some((p: any) => (p.name || '').toLowerCase() === activeProfileName.toLowerCase());
      if (!isValid && onActivateProfile) {
        const nextProfile = profileList[0]?.name || 'default';
        onActivateProfile(nextProfile);
      }
    }
  }, [profileList, activeProfileName, onActivateProfile]);

  useEffect(() => {
    if (activeProfileName && activeProfileName.toLowerCase() !== 'default') {
      setSelectedAgentCombo(activeProfileName);
    }
  }, [activeProfileName]);

  const handleProfileChange = async (e: React.ChangeEvent<HTMLSelectElement>) => {
    const selectedProfile = e.target.value;
    try {
      const res = await fetch(getApiUrl(`/api/profiles/${selectedProfile}/active`), {
        method: 'POST',
      });
      if (res.ok) {
        if (typeof window !== 'undefined') {
          localStorage.setItem('epa_active_profile', selectedProfile);
        }
        if (onActivateProfile) {
          onActivateProfile(selectedProfile);
        }
      }
    } catch (err) {
      console.error('Lỗi khi kích hoạt profile từ combobox:', err);
    }
  };

  const handleSelectAgent = useCallback((name: string) => {
    if (!name) return;
    if ((name || '').toLowerCase() === (activeProfileName || '').toLowerCase()) {
      return;
    }
    if (onActivateProfile) {
      onActivateProfile(name);
    }
    if (typeof window !== 'undefined') {
      localStorage.setItem('epa_active_profile', name);
      window.dispatchEvent(new CustomEvent('agent-profiles-updated'));
    }
    fetch(getApiUrl(`/api/profiles/${encodeURIComponent(name)}/active`), {
      method: 'POST',
    }).catch(() => {});
  }, [activeProfileName, onActivateProfile]);
  const showConfirm = (message: string, onConfirm: () => void) => {
    setModal({
      show: true,
      title: 'Xác nhận',
      message,
      type: 'confirm',
      onConfirm: () => {
        onConfirm();
        setModal(prev => ({ ...prev, show: false }));
      },
      onCancel: () => {
        setModal(prev => ({ ...prev, show: false }));
      }
    });
  };

  const showAlert = (message: string) => {
    setModal({
      show: true,
      title: 'Thông báo',
      message,
      type: 'alert',
      onConfirm: () => {
        setModal(prev => ({ ...prev, show: false }));
      }
    });
  };

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  // Click outside attach menu handler
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (attachMenuRef.current && !attachMenuRef.current.contains(event.target as Node)) {
        setShowAttachMenu(false);
      }
    };
    if (showAttachMenu) {
      document.addEventListener('mousedown', handleClickOutside);
    }
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
    };
  }, [showAttachMenu]);

  // Ensure project exists for active agent profile name
  const ensureAgentProject = async (profileName: string): Promise<number | null> => {
    const targetName = profileName || 'default';
    try {
      const listRes = await fetch(getApiUrl('/api/projects'));
      if (listRes.ok) {
        const projects = await listRes.json();
        const existing = projects.find((p: any) => p.name.toLowerCase() === targetName.toLowerCase());
        if (existing) return existing.id;
      }
      const createRes = await fetch(getApiUrl('/api/projects'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: targetName, description: `Dự án quản lý tài liệu cho Agent Profile ${targetName}` })
      });
      if (createRes.ok) {
        const newProj = await createRes.json();
        return newProj.id;
      }
    } catch (err) {
      console.error('Failed to get/create project for profile:', err);
    }
    return null;
  };

  // Ingest attached files into Document Management system
  const processFileUpload = async (files: FileList | File[], isImage: boolean = false) => {
    if (!files || files.length === 0) return;
    const fileArray = Array.from(files);

    const projId = await ensureAgentProject(activeProfileName || 'default');
    if (!projId) {
      showAlert('Không thể khởi tạo Project quản lý tài liệu cho Profile Agent hiện tại.');
      return;
    }

    const newItems: AttachedFileItem[] = fileArray.map((f) => {
      const ext = f.name.split('.').pop()?.toLowerCase() || '';
      let previewUrl: string | undefined = undefined;
      if (isImage || f.type.startsWith('image/')) {
        previewUrl = URL.createObjectURL(f);
      }
      return {
        id: 'att_' + Math.random().toString(36).substring(2, 9),
        file: f,
        name: f.name,
        size: f.size,
        type: isImage || f.type.startsWith('image/') ? 'image' : 'document',
        fileExt: ext,
        status: 'uploading',
        projectId: projId,
        previewUrl,
      };
    });

    setAttachedFiles((prev) => [...prev, ...newItems]);
    setShowAttachMenu(false);

    for (const item of newItems) {
      try {
        const formData = new FormData();
        formData.append('project_id', String(projId));
        formData.append('file', item.file);

        const uploadRes = await fetch(getApiUrl('/api/documents/upload'), {
          method: 'POST',
          body: formData,
        });

        if (!uploadRes.ok) {
          throw new Error('Tải lên tập tin thất bại');
        }

        const docData = await uploadRes.json();
        const docId = docData.id;

        setAttachedFiles((prev) =>
          prev.map((f) => (f.id === item.id ? { ...f, status: 'processing', documentId: docId } : f))
        );

        const processRes = await fetch(getApiUrl(`/api/documents/${docId}/process`), {
          method: 'POST',
        });

        if (processRes.ok) {
          setAttachedFiles((prev) =>
            prev.map((f) => (f.id === item.id ? { ...f, status: 'ready' } : f))
          );
        } else {
          setAttachedFiles((prev) =>
            prev.map((f) => (f.id === item.id ? { ...f, status: 'ready' } : f))
          );
        }
      } catch (err: any) {
        console.error('Lỗi upload/ingest document:', err);
        setAttachedFiles((prev) =>
          prev.map((f) =>
            f.id === item.id ? { ...f, status: 'error', errorMsg: err.message || 'Lỗi tải lên' } : f
          )
        );
      }
    }
  };


  const loadHistory = useCallback(async (sid: string, retryCount = 0) => {
    if (!sid) return;
    try {
      const res = await fetch(getApiUrl(`/chat/history?session_id=${sid}`));
      if (res.ok) {
        const data = await res.json();
        if (data && data.history) {
          const formatted: Message[] = data.history.map((item: any, idx: number) => {
            if (Array.isArray(item)) {
              return {
                id: String(item[0] ?? idx),
                role: item[1] || 'assistant',
                content: item[2] || ''
              };
            }
            return {
              id: String(item.id ?? item.session_id ?? idx),
              role: item.role || 'assistant',
              content: item.content || ''
            };
          });
          setMessages(formatted);
        }
      } else if (retryCount < 3) {
        setTimeout(() => loadHistory(sid, retryCount + 1), 1000);
      }
    } catch (err) {
      if (retryCount < 3) {
        setTimeout(() => loadHistory(sid, retryCount + 1), 1000);
      } else {
        console.error('Failed to load history', err);
      }
    }
  }, []);

  // DeepResearch Background Status Reconnection & Continuous Polling
  const startBackgroundStatusPolling = useCallback((sid: string) => {
    if (!sid) return;
    if (pollingIntervalRef.current) {
      clearInterval(pollingIntervalRef.current);
    }
    pollingIntervalRef.current = setInterval(async () => {
      try {
        const res = await fetch(getApiUrl(`/chat/status?session_id=${sid}`));
        if (res.ok) {
          const data = await res.json();
          if (data && (data.status === 'thinking' || data.status === 'running' || data.status === 'waiting_input')) {
            setIsLoading(true);
            if (data.steps && Array.isArray(data.steps)) {
              setThinkingSteps(data.steps);
            }
            if (data.partial_response) {
              setPartialResponse(data.partial_response);
            }
            setAgentStatus({
              status: data.status,
              question: data.question,
              options: data.options
            });
          } else if (data && data.status === 'idle') {
            if (pollingIntervalRef.current) {
              clearInterval(pollingIntervalRef.current);
              pollingIntervalRef.current = null;
            }
            setIsLoading(false);
            setAgentStatus({ status: 'idle' });
            setThinkingSteps([]);
            setPartialResponse('');
            await loadHistory(sid);
            await loadSessions?.();
          }
        }
      } catch (_) {}
    }, 2000);
  }, [loadHistory, loadSessions]);

  const checkSessionExecutionStatus = useCallback(async (sid: string) => {
    if (!sid) return;
    try {
      const res = await fetch(getApiUrl(`/chat/status?session_id=${sid}`));
      if (res.ok) {
        const data = await res.json();
        if (data && (data.status === 'thinking' || data.status === 'running' || data.status === 'waiting_input' || (Array.isArray(data.steps) && data.steps.length > 0 && data.status !== 'idle'))) {
          setIsLoading(true);
          if (data.steps && Array.isArray(data.steps)) {
            setThinkingSteps(data.steps);
          }
          if (data.partial_response) {
            setPartialResponse(data.partial_response);
          }
          setAgentStatus({
            status: data.status,
            question: data.question,
            options: data.options
          });
          startBackgroundStatusPolling(sid);
        }
      }
    } catch (_) {}
  }, [startBackgroundStatusPolling]);

  const scrollToBottom = useCallback(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, []);

  const handleInputChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setInput(e.target.value);
    const target = e.target;
    target.style.height = 'auto';
    target.style.height = `${Math.min(target.scrollHeight, 160)}px`;
  };

  // Load history on sessionId load/change
  useEffect(() => {
    if (sessionId) {
      if (pollingIntervalRef.current) {
        clearInterval(pollingIntervalRef.current);
        pollingIntervalRef.current = null;
      }
      if (abortControllerRef.current) {
        abortControllerRef.current.abort();
        abortControllerRef.current = null;
      }
      processedActionKeysRef.current.clear();
      setMessages([]);
      setInput('');
      setPartialResponse('');
      setThinkingSteps([]);
      setIsLoading(false);
      setAgentStatus({ status: 'idle' });
      loadHistory(sessionId);
      checkSessionExecutionStatus(sessionId);
      setTimeout(() => {
        textareaRef.current?.focus();
      }, 50);
    }
  }, [sessionId, loadHistory, checkSessionExecutionStatus]);

  // Realtime WebRTC Voice Call (Phase 3 OpenDots)
  const [isCallModalOpen, setIsCallModalOpen] = useState(false);
  const [isTakeoverModalOpen, setIsTakeoverModalOpen] = useState(false);
  const [isLearningModalOpen, setIsLearningModalOpen] = useState(false);
  const [isMoreMenuOpen, setIsMoreMenuOpen] = useState(false);
  const moreMenuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (moreMenuRef.current && !moreMenuRef.current.contains(event.target as Node)) {
        setIsMoreMenuOpen(false);
      }
    };
    if (isMoreMenuOpen) {
      document.addEventListener('mousedown', handleClickOutside);
    }
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
    };
  }, [isMoreMenuOpen]);

  const activeProfile = useMemo(() => {
    return profileList.find((p: any) => p.name === activeProfileName) || null;
  }, [profileList, activeProfileName]);

  const isTechAgent = useMemo(() => {
    return isTechnicalAgent(activeProfileName, activeProfile);
  }, [activeProfileName, activeProfile]);

  const voiceCall = useVoiceCall(
    useCallback(() => {
      if (sessionId) {
        loadHistory(sessionId);
      }
    }, [sessionId, loadHistory])
  );

  const handleStartVoiceCall = useCallback(() => {
    setIsCallModalOpen(true);
    voiceCall.startCall(sessionId || 'default_session', activeProfileName || 'emp_developer');
  }, [sessionId, activeProfileName, voiceCall]);

  useEffect(() => {
    scrollToBottom();
  }, [messages, partialResponse, scrollToBottom]);

  // Proactive SSE Stream Listener
  useEffect(() => {
    if (!sessionId) return;
    let es: EventSource | null = null;
    try {
      es = new EventSource(getApiUrl(`/chat/stream?session_id=${encodeURIComponent(sessionId)}`));
      es.addEventListener('proactive', (event: MessageEvent) => {
        try {
          const data = JSON.parse(event.data);
          if (data && data.actions && Array.isArray(data.actions)) {
            for (const act of data.actions) {
              handleCanvasAction(act);
            }
          }
        } catch (e) {
          console.warn('Failed to parse proactive SSE event:', e);
        }
      });
      es.onerror = () => {
        es?.close();
      };
    } catch (e) {
      console.warn('Could not initialize SSE proactive stream:', e);
    }
    return () => {
      es?.close();
    };
  }, [sessionId, handleCanvasAction]);

  // Unified status polling effect when isLoading is true
  useEffect(() => {
    if (!isLoading || !sessionId) {
      setAgentStatus({ status: 'idle' });
      return;
    }

    let active = true;
    let failCount = 0;

    const poll = async () => {
      try {
        const statusRes = await fetch(getApiUrl(`/chat/status?session_id=${sessionId}`));
        if (!active) return;
        if (!statusRes.ok) {
          failCount++;
          if (failCount >= 5) {
            // Unfreeze UI if status endpoint repeatedly fails
            setIsLoading(false);
            setAgentStatus({ status: 'idle' });
          }
          return;
        }
        failCount = 0;
        const statusData = await statusRes.json();
        if (statusData && active) {
          if (statusData.steps && statusData.steps.length > 0) {
            setThinkingSteps(statusData.steps);
          }
          if (statusData.partial_response) {
            setPartialResponse(statusData.partial_response);
          }
          
          setAgentStatus({
            status: statusData.status,
            question: statusData.question,
            options: statusData.options,
          });

          if (statusData.status === 'waiting_input') {
            setIsLoading(false);
          } else if (statusData.status === 'idle') {
            setIsLoading(false);
            setThinkingSteps([]);
            setPartialResponse('');
            loadHistory(sessionId);
            loadSessions?.();
          }
        }
      } catch (err) {
        failCount++;
        if (failCount >= 5) {
          setIsLoading(false);
          setAgentStatus({ status: 'idle' });
        }
        console.error('Error polling status', err);
      }
    };

    const intervalId = setInterval(poll, 600);

    return () => {
      active = false;
      clearInterval(intervalId);
    };
  }, [isLoading, sessionId, loadHistory, loadSessions]);

  const handleCopyMessage = useCallback((msgId: string, text: string) => {
    navigator.clipboard.writeText(text);
    setCopiedId(msgId);
    setTimeout(() => {
      setCopiedId(null);
    }, 2000);
  }, []);

  const handleDeleteMessage = useCallback((msgId: string) => {
    showConfirm('Bạn có chắc chắn muốn xóa tin nhắn này?', async () => {
      try {
        let deletedIds = [msgId];
        if (msgId && !msgId.startsWith('msg_') && !msgId.startsWith('hist_')) {
          const res = await fetch(getApiUrl(`/chat/message/${msgId}`), {
            method: 'DELETE'
          });
          const data = await res.json();
          if (data.deleted_ids) {
            deletedIds = data.deleted_ids.map(String);
          }
        } else {
          // Find in local messages state
          setMessages(prev => {
            const idx = prev.findIndex(m => m.id === msgId);
            if (idx !== -1) {
              const msg = prev[idx];
              if (msg.role === 'assistant' && idx > 0) {
                deletedIds.push(prev[idx - 1].id);
              } else if (msg.role === 'user' && idx < prev.length - 1) {
                deletedIds.push(prev[idx + 1].id);
              }
            }
            const strDeletedIds = deletedIds.map(String);
            return prev.filter(m => !strDeletedIds.includes(String(m.id)));
          });
        }
        
        loadSessions?.();
      } catch (err) {
        console.error('Failed to delete message', err);
      }
    });
  }, [loadSessions]);

  const handleRespond = async (responseValue: string) => {
    if (!sessionId) return;
    
    // Append the user's response message locally so it appears in the chat log
    const userMsg: Message = { id: 'msg_' + Date.now(), role: 'user', content: responseValue };
    setMessages((prev) => [...prev, userMsg]);
    
    // Provide instant feedback in the UI that we are resumed and thinking
    setAgentStatus({ status: 'thinking' });
    setThinkingSteps((prev) => [...prev, `💬 Đã gửi phản hồi: "${responseValue}"`]);
    
    try {
      const response = await fetch(getApiUrl('/chat/respond'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ session_id: sessionId, response: responseValue })
      });
      if (!response.ok) throw new Error('API respond call failed');
    } catch (err) {
      console.error('Failed to submit response', err);
      setMessages((prev) => [...prev, { id: 'msg_error_' + Date.now(), role: 'assistant', content: '❌ Không gửi được câu trả lời. Vui lòng thử lại.' }]);
      // Revert status to waiting_input so user can retry
      setAgentStatus({ status: 'waiting_input', question: agentStatus.question, options: agentStatus.options });
    }
  };

  const handleRegenerate = useCallback(async (idx: number) => {
    if (isLoading) return;
    
    let userMsgIdx = -1;
    for (let i = idx - 1; i >= 0; i--) {
      if (messages[i].role === 'user') {
        userMsgIdx = i;
        break;
      }
    }
    
    if (userMsgIdx === -1) {
      showAlert('Không tìm thấy tin nhắn yêu cầu trước đó để làm lại.');
      return;
    }
    
    const userPrompt = messages[userMsgIdx].content;
    
    try {
      const msgsToDelete = messages.slice(userMsgIdx + 1);
      for (const m of msgsToDelete) {
        if (m.id && !m.id.startsWith('msg_') && !m.id.startsWith('hist_')) {
          await fetch(getApiUrl(`/chat/message/${m.id}`), {
            method: 'DELETE'
          });
        }
      }
      
      const truncatedMessages = messages.slice(0, userMsgIdx + 1);
      setMessages(truncatedMessages);
      
      setIsLoading(true);
      setThinkingSteps([]);
      setPartialResponse('');
      setAgentStatus({ status: 'thinking' });

      const response = await fetch(getApiUrl('/chat'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ session_id: sessionId, message: userPrompt })
      });

      if (response.ok) {
        setIsLoading(false);
        setThinkingSteps([]);
        setPartialResponse('');
        await loadHistory(sessionId);
        await loadSessions?.();
      } else {
        const statusRes = await fetch(getApiUrl(`/chat/status?session_id=${sessionId}`));
        const statusData = await statusRes.json().catch(() => ({}));
        if (!statusData || statusData.status === 'idle') {
          setIsLoading(false);
          setMessages((prev) => [...prev, { id: 'msg_error_' + Date.now(), role: 'assistant', content: '❌ Lỗi kết nối đến Agent OS Backend API.' }]);
        }
      }
    } catch (error) {
      console.error('Failed to regenerate response', error);
      setIsLoading(false);
      setMessages((prev) => [...prev, { id: 'msg_error_' + Date.now(), role: 'assistant', content: '❌ Lỗi kết nối đến Agent OS Backend API.' }]);
    }
  }, [isLoading, messages, sessionId, loadHistory, loadSessions]);

  const handleSubmit = async (e?: React.FormEvent | React.MouseEvent) => {
    if (e && typeof e.preventDefault === 'function') {
      e.preventDefault();
    }
    if (isLoading) return;

    // If waiting for input, redirect submit to respond endpoint instead
    if (agentStatus.status === 'waiting_input') {
      if (!input.trim()) return;
      const val = input.trim();
      setInput('');
      await handleRespond(val);
      return;
    }

    if (!input.trim() && attachedFiles.length === 0) return;

    const docIds = attachedFiles.filter(f => f.status === 'ready' && f.documentId).map(f => f.documentId!);
    const projId = attachedFiles.find(f => f.projectId)?.projectId;

    let fullPromptText = input.trim();
    if (attachedFiles.length > 0) {
      const filesListFormatted = attachedFiles.map(f => {
        const icon = f.fileExt === 'pdf' ? '📕' : f.fileExt === 'docx' || f.fileExt === 'doc' ? '📘' : f.fileExt === 'xlsx' || f.fileExt === 'xls' || f.fileExt === 'csv' ? '📗' : f.fileExt === 'pptx' || f.fileExt === 'ppt' ? '📙' : f.type === 'image' ? '🖼️' : '📄';
        return `${icon} \`${f.name}\``;
      }).join('  ');

      if (fullPromptText) {
        fullPromptText = `${fullPromptText}\n\n📎 ${filesListFormatted}`;
      } else {
        fullPromptText = `📎 ${filesListFormatted}`;
      }

    }

    const userMsg: Message = { id: 'msg_' + Date.now(), role: 'user', content: fullPromptText };
    setMessages((prev) => [...prev, userMsg]);

    setInput('');
    if (textareaRef.current) {
      textareaRef.current.style.height = '40px';
    }
    setAttachedFiles([]);
    setIsLoading(true);
    setThinkingSteps([]);
    setPartialResponse('');
    setAgentStatus({ status: 'thinking' });

    let apiPrompt = fullPromptText;
    if (isCanvasOpen && canvasPayload?.title) {
      apiPrompt += `\n\n[Ngữ cảnh trang Canvas hiện tại: '${canvasPayload.title}']`;
    }

    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
    }
    const abortController = new AbortController();
    abortControllerRef.current = abortController;

    // Start background status polling in parallel (DeepResearch live status streaming)
    startBackgroundStatusPolling(sessionId);

    try {
      const targetProfile = (activeProfileName || 'default').toLowerCase() === 'default' ? 'default' : activeProfileName;
      const response = await fetch(getApiUrl('/chat'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        signal: abortController.signal,
        body: JSON.stringify({
          session_id: sessionId,
          message: apiPrompt,
          project_id: projId,
          document_ids: docIds.length > 0 ? docIds : undefined,
          profile_name: targetProfile
        })
      });

      if (response.ok) {
        if (pollingIntervalRef.current) {
          clearInterval(pollingIntervalRef.current);
          pollingIntervalRef.current = null;
        }
        setIsLoading(false);
        setThinkingSteps([]);
        setPartialResponse('');
        setAgentStatus({ status: 'idle' });
        await loadHistory(sessionId);
        await loadSessions?.();
      } else {
        if (pollingIntervalRef.current) {
          clearInterval(pollingIntervalRef.current);
          pollingIntervalRef.current = null;
        }
        setIsLoading(false);
        setThinkingSteps([]);
        setPartialResponse('');
        setAgentStatus({ status: 'idle' });
        const errorData = await response.json().catch(() => ({}));
        const errDetail = errorData.detail || errorData.message;
        setMessages((prev) => [
          ...prev,
          {
            id: 'msg_error_' + Date.now(),
            role: 'assistant',
            content: `❌ **Lỗi phản hồi từ máy chủ (${response.status}):** ${errDetail || 'Không thể nhận kết quả từ backend.'}`
          }
        ]);
      }

    } catch (err: any) {
      if (err.name === 'AbortError') {
        return;
      }
      // If direct HTTP connection interrupted or timed out, keep background status polling running seamlessly
      console.warn('[Chat] Direct connection interrupted, continuing background status polling for session:', sessionId);
      startBackgroundStatusPolling(sessionId);
    } finally {
      if (abortControllerRef.current === abortController) {
        abortControllerRef.current = null;
      }
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey && !e.ctrlKey && !e.altKey && !e.metaKey) {
      e.preventDefault();
      const fakeEvent = { preventDefault: () => {} } as React.FormEvent;
      handleSubmit(fakeEvent);
    }
  };

  const handleStop = async () => {
    // 1. Immediately abort active HTTP request on client
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      abortControllerRef.current = null;
    }

    // 2. Immediately unfreeze the UI
    setIsLoading(false);
    setAgentStatus({ status: 'idle' });
    setThinkingSteps([]);
    setPartialResponse('');

    setMessages((prev) => [
      ...prev,
      {
        id: 'msg_stopped_' + Date.now(),
        role: 'assistant',
        content: '*(Đã dừng xử lý theo yêu cầu của bạn)*'
      }
    ]);

    // 3. Notify backend to cancel execution
    try {
      await fetch(getApiUrl('/chat/cancel'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ session_id: sessionId })
      });
    } catch (err) {
      console.error('Failed to cancel chat on backend:', err);
    }
  };

  const renderAgentSelector = () => (
    <div style={{
      display: 'inline-flex',
      alignItems: 'center',
      gap: '8px',
      userSelect: 'none'
    }}>
      {/* Checkbox "Default" */}
      <label style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: '4px',
        cursor: 'pointer',
        fontSize: '0.72rem',
        fontWeight: (activeProfileName || '').toLowerCase() === 'default' ? 600 : 400,
        color: (activeProfileName || '').toLowerCase() === 'default' ? 'var(--text-primary, #0f172a)' : 'var(--text-secondary, #64748b)',
        transition: 'all 0.15s ease'
      }}>
        <input
          type="checkbox"
          checked={(activeProfileName || '').toLowerCase() === 'default'}
          onChange={() => {
            handleSelectAgent('default');
          }}
          style={{
            cursor: 'pointer',
            width: '12px',
            height: '12px',
            accentColor: 'var(--text-primary, #0f172a)'
          }}
        />
        <span>Default</span>
      </label>

      {/* Checkbox "Agents" + Combo box */}
      <div style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: '5px'
      }}>
        <label style={{
          display: 'inline-flex',
          alignItems: 'center',
          gap: '4px',
          cursor: 'pointer',
          fontSize: '0.72rem',
          fontWeight: (activeProfileName || '').toLowerCase() !== 'default' ? 600 : 400,
          color: (activeProfileName || '').toLowerCase() !== 'default' ? 'var(--text-primary, #0f172a)' : 'var(--text-secondary, #64748b)',
          transition: 'all 0.15s ease'
        }}>
          <input
            type="checkbox"
            checked={(activeProfileName || '').toLowerCase() !== 'default'}
            onChange={() => {
              const nonDefault = chatProfiles.filter((p: any) => (p.name || '').toLowerCase() !== 'default');
              const target = selectedAgentCombo || nonDefault[0]?.name || chatProfiles[0]?.name || 'default';
              handleSelectAgent(target);
            }}
            style={{
              cursor: 'pointer',
              width: '12px',
              height: '12px',
              accentColor: 'var(--text-primary, #0f172a)'
            }}
          />
          <span>Agents</span>
        </label>

        {/* Combo box các agents chatbot - hẹp hơn */}
        <select
          value={(activeProfileName || '').toLowerCase() !== 'default' ? activeProfileName : (selectedAgentCombo || chatProfiles.find((p: any) => (p.name || '').toLowerCase() !== 'default')?.name || '')}
          onChange={(e) => {
            const newAgent = e.target.value;
            setSelectedAgentCombo(newAgent);
            handleSelectAgent(newAgent);
          }}
          style={{
            background: 'var(--panel-bg, #ffffff)',
            border: '1px solid var(--border-color, #cbd5e1)',
            borderRadius: '5px',
            padding: '1px 5px',
            fontSize: '0.72rem',
            fontWeight: (activeProfileName || '').toLowerCase() !== 'default' ? 600 : 400,
            color: (activeProfileName || '').toLowerCase() !== 'default' ? 'var(--text-primary, #0f172a)' : 'var(--text-secondary, #64748b)',
            cursor: 'pointer',
            outline: 'none',
            maxWidth: '115px',
            height: '22px',
            boxShadow: '0 1px 2px rgba(0,0,0,0.03)',
            transition: 'border-color 0.15s ease'
          }}
          onFocus={(e) => e.currentTarget.style.borderColor = 'var(--text-primary, #0f172a)'}
          onBlur={(e) => e.currentTarget.style.borderColor = 'var(--border-color, #cbd5e1)'}
        >
          {chatProfiles
            .filter((p: any) => (p.name || '').toLowerCase() !== 'default')
            .map((profile: any) => (
              <option key={profile.name} value={profile.name} style={{ background: 'var(--panel-bg, #ffffff)', color: 'var(--text-primary, #0f172a)' }}>
                {profile.name}
              </option>
            ))}
        </select>
      </div>
    </div>
  );

  return (
    <div className="chat-panel-container chat-panel-container-flat" style={{ display: 'flex', flex: 1 }}>
      {/* Main chat interface */}
      <div className="chat-main-area chat-main-area-flat">
        {/* Minimalist Breadcrumb Header */}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          padding: '0 24px',
          height: '48px',
          borderBottom: '1px solid var(--border-color, rgba(0,0,0,0.06))',
          background: 'transparent',
          flexShrink: 0,
          boxSizing: 'border-box'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '0.88rem' }}>
            <MessageSquare size={16} style={{ color: 'var(--accent-color, #0969da)' }} />
            <span style={{ fontWeight: 600, color: 'var(--text-primary)' }}>Chat</span>
            
            {/* Pill Dropdown Selector for Agents & Default */}
            <div style={{ position: 'relative', display: 'inline-flex', alignItems: 'center' }}>
              <select
                value={(activeProfileName || '').toLowerCase() === 'default' ? 'default' : activeProfileName}
                onChange={(e) => {
                  const target = e.target.value;
                  if (target !== 'default') {
                    setSelectedAgentCombo(target);
                  }
                  handleSelectAgent(target);
                }}
                title="Chuyển đổi Agent hoặc Default"
                style={{
                  appearance: 'none',
                  WebkitAppearance: 'none',
                  background: 'var(--hover-bg, rgba(0,0,0,0.04))',
                  border: '1px solid var(--border-color, rgba(0,0,0,0.1))',
                  borderRadius: '14px',
                  padding: '2px 24px 2px 10px',
                  fontSize: '0.74rem',
                  fontWeight: 600,
                  color: 'var(--text-primary, #0f172a)',
                  cursor: 'pointer',
                  outline: 'none',
                  lineHeight: '1.5',
                  transition: 'all 0.15s ease',
                  boxShadow: '0 1px 2px rgba(0,0,0,0.03)'
                }}
                onMouseEnter={(e) => {
                  e.currentTarget.style.background = 'var(--panel-bg-hover, rgba(0,0,0,0.08))';
                  e.currentTarget.style.borderColor = 'rgba(0,0,0,0.18)';
                }}
                onMouseLeave={(e) => {
                  e.currentTarget.style.background = 'var(--hover-bg, rgba(0,0,0,0.04))';
                  e.currentTarget.style.borderColor = 'var(--border-color, rgba(0,0,0,0.1))';
                }}
              >
                <option value="default" style={{ background: 'var(--panel-bg, #ffffff)', color: 'var(--text-primary, #0f172a)', fontWeight: 600 }}>
                  ✨ Default
                </option>
                <optgroup label="── Chuyên gia Agents ──" style={{ background: 'var(--panel-bg, #ffffff)', color: 'var(--text-secondary, #64748b)', fontWeight: 600 }}>
                  {chatProfiles
                    .filter((p: any) => (p.name || '').toLowerCase() !== 'default')
                    .map((p: any) => (
                      <option key={p.name} value={p.name} style={{ background: 'var(--panel-bg, #ffffff)', color: 'var(--text-primary, #0f172a)', fontWeight: 500 }}>
                        {p.name}
                      </option>
                    ))}
                </optgroup>
              </select>
              <ChevronDown
                size={12}
                style={{
                  position: 'absolute',
                  right: '8px',
                  pointerEvents: 'none',
                  color: 'var(--text-secondary, #64748b)'
                }}
              />
            </div>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <button
              type="button"
              onClick={handleNewChat}
              title="Tạo cuộc trò chuyện mới"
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
            >
              <Plus size={18} />
            </button>
            <button
              type="button"
              className="chat-more-options-btn"
              onClick={() => handleOpenSettings && handleOpenSettings()}
              title="Cài đặt Agent"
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
            >
              <MoreHorizontal size={16} />
            </button>
          </div>
        </div>
        
        <div className="chat-messages chat-messages-flat" style={messages.length === 0 ? { display: 'none', flex: 0, padding: 0 } : undefined}>
          {messages.map((msg, idx) => (
            <MessageItem
              key={msg.id}
              msg={msg}
              idx={idx}
              copiedId={copiedId}
              isLoading={isLoading}
              onCopy={handleCopyMessage}
              onRegenerate={handleRegenerate}
              onDelete={handleDeleteMessage}
              onOpenChunkPreview={openChunkPreview}
              onOpenFilePreview={openFilePreview}
              onSaveToSpace={handleOpenSaveToSpace}
              onOpenWarRoom={onOpenWarRoom || openWarRoom}
            />
          ))}
          {isLoading && (
            <div className="message assistant" style={{ display: 'flex', flexDirection: 'column', gap: '10px', width: '92%', maxWidth: '850px' }}>
              {(() => {
                const parsedPartial = parseThinkingContent(partialResponse);
                const liveDraft = parsedPartial.response || '';
                const liveWordCount = liveDraft ? liveDraft.trim().split(/\s+/).filter(Boolean).length : 0;
                const agentDisplayName = activeProfileName && activeProfileName.toLowerCase() !== 'default' 
                  ? `${activeProfileName} đang xử lý...` 
                  : 'Agent đang suy nghĩ & soạn thảo...';

                return (
                  <>
                    {/* Header: Agent status + Live word count + Timer */}
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '8px' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <Loader2 style={{ width: '15px', height: '15px', animation: 'spin 1s linear infinite', color: 'var(--accent-color)' }} />
                        <span style={{ fontWeight: 600, color: 'var(--accent-color)', fontSize: '0.95rem' }}>
                          {agentDisplayName}
                        </span>
                      </div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '0.8rem' }}>
                        {liveWordCount > 0 && (
                          <span style={{
                            padding: '2px 8px',
                            borderRadius: '12px',
                            background: 'rgba(9, 105, 218, 0.1)',
                            color: 'var(--accent-color)',
                            fontWeight: 600,
                            display: 'flex',
                            alignItems: 'center',
                            gap: '4px'
                          }}>
                            ✍️ ~{liveWordCount.toLocaleString()} từ
                          </span>
                        )}
                        <span style={{
                          padding: '2px 8px',
                          borderRadius: '12px',
                          background: 'var(--border-subtle)',
                          border: '1px solid var(--border-color)',
                          color: 'var(--text-secondary)',
                          fontFamily: 'monospace',
                          display: 'flex',
                          alignItems: 'center',
                          gap: '4px'
                        }}>
                          <Clock style={{ width: '12px', height: '12px' }} />
                          {formatTimer(elapsedSeconds)}
                        </span>
                      </div>
                    </div>

                    {/* Stepper Card: Thinking steps */}
                    {thinkingSteps.length > 0 && (
                      <div style={{
                        fontSize: '0.84rem',
                        background: 'var(--thinking-bg)',
                        padding: '12px 14px',
                        borderRadius: '10px',
                        border: '1px solid var(--border-color)',
                        display: 'flex',
                        flexDirection: 'column',
                        gap: '8px',
                        maxHeight: '220px',
                        overflowY: 'auto'
                      }}>
                        {thinkingSteps.map((step, idx) => {
                          const isLast = idx === thinkingSteps.length - 1;
                          const isDone = step.startsWith('✅') || (!isLast && !step.startsWith('🎯'));
                          return (
                            <div key={idx} style={{
                              display: 'flex',
                              alignItems: 'flex-start',
                              gap: '8px',
                              color: step.startsWith('✅') ? '#2da44e' : 'var(--text-primary)',
                              lineHeight: '1.4'
                            }}>
                              {isDone ? (
                                <CheckCircle2 style={{ width: '15px', height: '15px', color: '#2da44e', flexShrink: 0, marginTop: '2px' }} />
                              ) : isLast ? (
                                <Loader2 style={{ width: '15px', height: '15px', color: 'var(--accent-color)', flexShrink: 0, marginTop: '2px', animation: 'spin 1.5s linear infinite' }} />
                              ) : (
                                <span style={{ width: '15px', height: '15px', display: 'inline-flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0, color: 'var(--text-secondary)' }}>•</span>
                              )}
                              <span style={{ flex: 1, fontFamily: 'system-ui, -apple-system, sans-serif' }}>{step}</span>
                            </div>
                          );
                        })}
                      </div>
                    )}

                    {/* Hidden/Reasoning Thinking container if model generates <think>...</think> */}
                    {parsedPartial.thinking && (
                      <div style={{
                        fontSize: '0.82rem',
                        background: 'var(--thinking-bg)',
                        padding: '10px 14px',
                        borderRadius: '8px',
                        border: '1px solid var(--border-color)',
                        color: 'var(--text-secondary)',
                        whiteSpace: 'pre-wrap',
                        maxHeight: '180px',
                        overflowY: 'auto',
                        fontFamily: 'monospace'
                      }}>
                        <div style={{ fontWeight: 600, marginBottom: '4px', color: 'var(--text-secondary)' }}>💭 Quá trình suy nghĩ nội tại:</div>
                        {parsedPartial.thinking}
                      </div>
                    )}

                    {/* Live Draft Preview Container (Bản thảo trực tiếp thời gian thực) */}
                    {liveDraft && (
                      <div style={{
                        borderRadius: '10px',
                        border: '1px solid rgba(88, 166, 255, 0.35)',
                        background: 'rgba(88, 166, 255, 0.04)',
                        padding: '12px 14px',
                        display: 'flex',
                        flexDirection: 'column',
                        gap: '8px'
                      }}>
                        <div style={{
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'space-between',
                          paddingBottom: '8px',
                          borderBottom: '1px solid rgba(88, 166, 255, 0.15)',
                          fontSize: '0.82rem',
                          color: 'var(--accent-color)',
                          fontWeight: 600
                        }}>
                          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                            <span style={{
                              width: '8px',
                              height: '8px',
                              borderRadius: '50%',
                              backgroundColor: '#2da44e',
                              display: 'inline-block',
                              boxShadow: '0 0 8px #2da44e'
                            }}></span>
                            <span>Bản thảo trực tiếp (Đang viết...)</span>
                          </div>
                          <span style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', fontFamily: 'monospace' }}>
                            Đang nhận dòng ký tự
                          </span>
                        </div>
                        <div style={{
                          whiteSpace: 'pre-wrap',
                          lineHeight: '1.6',
                          fontSize: '0.9rem',
                          color: 'var(--text-primary)',
                          maxHeight: '350px',
                          overflowY: 'auto',
                          fontFamily: 'system-ui, -apple-system, sans-serif',
                          wordBreak: 'break-word',
                          overflowWrap: 'anywhere'
                        }}>
                          {liveDraft}
                          <span style={{
                            display: 'inline-block',
                            width: '6px',
                            height: '14px',
                            marginLeft: '4px',
                            backgroundColor: 'var(--accent-color)',
                            verticalAlign: 'middle',
                            animation: 'pulse 1s infinite'
                          }}></span>
                        </div>
                      </div>
                    )}
                  </>
                );
              })()}
            </div>
          )}
          {agentStatus.status === 'waiting_input' && agentStatus.question && (
            <div className="waiting-input-card">
              <div className="waiting-input-question">
                {agentStatus.question}
              </div>
              {agentStatus.options && agentStatus.options.length > 0 && (
                <div className="waiting-input-options">
                  {agentStatus.options.map((opt, oIdx) => (
                    <button
                      key={oIdx}
                      className="waiting-option-btn"
                      onClick={() => handleRespond(opt)}
                    >
                      <span style={{ display: 'inline-block', width: '8px', height: '8px', borderRadius: '50%', background: 'var(--accent-color)' }}></span>
                      {opt}
                    </button>
                  ))}
                </div>
              )}
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>


        <div style={{ 
          width: '100%', 
          padding: messages.length === 0 ? '0 24px 60px' : '12px 24px 16px', 
          display: 'flex', 
          flexDirection: 'column', 
          alignItems: 'center', 
          justifyContent: messages.length === 0 ? 'center' : 'flex-end',
          flex: messages.length === 0 ? 1 : 'none',
          boxSizing: 'border-box', 
          minWidth: 0,
          position: messages.length === 0 ? 'relative' : 'sticky',
          bottom: 0,
          background: 'var(--bg-color)',
          borderTop: 'none',
          zIndex: 110,
        }}>
          {/* Hidden File Inputs */}
          <input
            type="file"
            ref={docInputRef}
            style={{ display: 'none' }}
            accept=".pdf,.md,.txt,.csv,.docx,.xlsx,.pptx"
            multiple
            onChange={(e) => {
              if (e.target.files) processFileUpload(e.target.files, false);
              e.target.value = '';
            }}
          />
          <input
            type="file"
            ref={imageInputRef}
            style={{ display: 'none' }}
            accept="image/*"
            multiple
            onChange={(e) => {
              if (e.target.files) processFileUpload(e.target.files, true);
              e.target.value = '';
            }}
          />

          {/* Hero Greeting when empty */}
          {messages.length === 0 && (
            <div style={{
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              margin: '0 0 28px',
              gap: '12px'
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <Sparkles size={28} style={{ color: 'var(--accent-color, #0969da)' }} />
                <h1 style={{ fontSize: '1.75rem', fontWeight: 600, margin: 0, color: 'var(--text-primary)' }}>
                  {greetingText}
                </h1>
              </div>
            </div>
          )}

          {/* Prompt Card: Large card when empty, Gemini floating pill when active */}
          <div style={{
            maxWidth: messages.length === 0 ? '760px' : '820px',
            width: '100%',
            margin: '0 auto',
            padding: messages.length === 0 ? '0 20px' : '0 16px',
            boxSizing: 'border-box'
          }}>
            {/* Attached Files Bar */}
            {attachedFiles.length > 0 && (
              <div className="attached-files-bar" style={{ marginBottom: '8px' }}>
                {attachedFiles.map((item) => (
                  <div key={item.id} className={`attached-file-chip ${item.status}`}>
                    {item.type === 'image' && item.previewUrl ? (
                      <img src={item.previewUrl} alt={item.name} className="attached-file-thumb" />
                    ) : (
                      <span className="attached-file-icon">
                        {item.fileExt === 'pdf' ? '📕' : item.fileExt === 'docx' || item.fileExt === 'doc' ? '📘' : item.fileExt === 'xlsx' || item.fileExt === 'xls' || item.fileExt === 'csv' ? '📗' : item.fileExt === 'pptx' || item.fileExt === 'ppt' ? '📙' : '📄'}
                      </span>
                    )}
                    <div className="attached-file-info">
                      <span className="attached-file-name" title={item.name}>{item.name}</span>
                      <span className="attached-file-status">
                        {item.status === 'uploading' && '⏳ Đang tải...'}
                        {item.status === 'processing' && '🧠 Đang Ingest RAG...'}
                        {item.status === 'ready' && '✅ Ingest thành công'}
                        {item.status === 'error' && `❌ ${item.errorMsg || 'Lỗi'}`}
                      </span>
                    </div>
                    <button
                      type="button"
                      className="attached-file-remove"
                      title="Xóa tập tin"
                      onClick={() => setAttachedFiles((prev) => prev.filter((f) => f.id !== item.id))}
                    >
                      ✕
                    </button>
                  </div>
                ))}
              </div>
            )}

            {messages.length === 0 ? (
              /* Initial Empty State: Large Prompt Card with in-bar Agent Selector */
              <div style={{
                background: 'var(--panel-bg, #ffffff)',
                border: '1px solid var(--border-color, #d0d7de)',
                borderRadius: '16px',
                boxShadow: '0 2px 8px rgba(0,0,0,0.04)',
                display: 'flex',
                flexDirection: 'column',
                padding: '14px 16px 10px',
                gap: '8px'
              }}>
                {agentStatus.status === 'waiting_input' && agentStatus.options && agentStatus.options.length > 0 ? (
                  <div className="chat-input-disabled-overlay">
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ animation: 'pulse 2s infinite' }}>
                      <circle cx="12" cy="12" r="10"></circle>
                      <line x1="12" y1="8" x2="12" y2="12"></line>
                      <line x1="12" y1="16" x2="12.01" y2="16"></line>
                    </svg>
                    Vui lòng chọn một tùy chọn ở trên để tiếp tục...
                  </div>
                ) : (
                  <textarea
                    ref={textareaRef}
                    rows={3}
                    value={input}
                    onChange={handleInputChange}
                    onKeyDown={handleKeyDown}
                    placeholder={(activeProfileName || '').toLowerCase() === 'default' ? "Hỏi và làm bất cứ gì" : `Hỏi ${activeProfileName}...`}
                    style={{
                      width: '100%',
                      border: 'none',
                      outline: 'none',
                      resize: 'none',
                      background: 'transparent',
                      fontSize: '0.96rem',
                      color: 'var(--text-primary)',
                      lineHeight: '1.5',
                      fontFamily: 'inherit',
                      minHeight: '60px'
                    }}
                  />
                )}
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', paddingTop: '4px' }}>
                  <div style={{ position: 'relative' }} ref={attachMenuRef}>
                    <button
                      type="button"
                      onClick={() => setShowAttachMenu(!showAttachMenu)}
                      title="Đính kèm tập tin"
                      style={{
                        background: 'var(--hover-bg, #f3f4f6)',
                        border: 'none',
                        borderRadius: '50%',
                        width: '28px',
                        height: '28px',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        cursor: 'pointer',
                        color: 'var(--text-secondary)'
                      }}
                    >
                      <Plus size={16} />
                    </button>
                    {showAttachMenu && (
                      <div className="gemini-attach-popover" style={{ bottom: 'calc(100% + 8px)', left: 0 }}>
                        <button
                          type="button"
                          className="gemini-attach-option"
                          onClick={() => {
                            setShowAttachMenu(false);
                            docInputRef.current?.click();
                          }}
                        >
                          <span className="gemini-attach-icon"><FileText size={17} /></span>
                          <div className="gemini-attach-text">
                            <span className="gemini-attach-title" style={{ fontSize: '0.9rem', fontWeight: 600 }}>Tài liệu / Files</span>
                          </div>
                        </button>
                        <button
                          type="button"
                          className="gemini-attach-option"
                          onClick={() => {
                            setShowAttachMenu(false);
                            imageInputRef.current?.click();
                          }}
                        >
                          <span className="gemini-attach-icon"><ImageIcon size={17} /></span>
                          <div className="gemini-attach-text">
                            <span className="gemini-attach-title" style={{ fontSize: '0.9rem', fontWeight: 600 }}>Hình ảnh</span>
                          </div>
                        </button>
                      </div>
                    )}
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    {renderAgentSelector()}
                    <button
                      type="button"
                      className="chat-voice-call-btn"
                      onClick={handleStartVoiceCall}
                      title="Gọi thoại thời gian thực"
                      style={{ background: 'transparent', border: 'none', color: 'var(--text-secondary)', cursor: 'pointer', padding: '4px' }}
                    >
                      <Mic size={16} />
                    </button>
                    {isLoading ? (
                      <button
                        type="button"
                        onClick={handleStop}
                        title="Dừng sinh phản hồi"
                        style={{
                          background: '#f85149',
                          color: '#ffffff',
                          border: 'none',
                          borderRadius: '50%',
                          width: '30px',
                          height: '30px',
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'center',
                          cursor: 'pointer',
                          transition: 'all 0.15s ease'
                        }}
                      >
                        <Square size={13} fill="currentColor" />
                      </button>
                    ) : (
                      <button
                        type="button"
                        onClick={handleSubmit}
                        disabled={!input.trim() && attachedFiles.length === 0}
                        title="Gửi tin nhắn"
                        style={{
                          background: input.trim() || attachedFiles.length > 0 ? 'var(--accent-color, #0969da)' : 'var(--hover-bg, #eaeef2)',
                          color: input.trim() || attachedFiles.length > 0 ? '#ffffff' : 'var(--text-secondary)',
                          border: 'none',
                          borderRadius: '50%',
                          width: '30px',
                          height: '30px',
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'center',
                          cursor: input.trim() || attachedFiles.length > 0 ? 'pointer' : 'default',
                          transition: 'all 0.15s ease'
                        }}
                      >
                        <ArrowUp size={16} />
                      </button>
                    )}
                  </div>
                </div>
              </div>
            ) : (
              /* Active Q&A State: Gemini-Style Floating Pill Bar */
              <div>
                <div style={{
                  background: 'var(--panel-bg, #ffffff)',
                  border: '1px solid var(--border-color, #d0d7de)',
                  borderRadius: '28px',
                  boxShadow: '0 2px 14px rgba(0,0,0,0.08)',
                  display: 'flex',
                  alignItems: 'center',
                  padding: '10px 16px 10px 14px',
                  minHeight: '52px',
                  gap: '10px',
                  boxSizing: 'border-box'
                }}>
                  {/* Left: Attachment + button */}
                  <div style={{ position: 'relative' }} ref={attachMenuRef}>
                    <button
                      type="button"
                      onClick={() => setShowAttachMenu(!showAttachMenu)}
                      title="Đính kèm tập tin"
                      style={{
                        background: 'var(--hover-bg, #f3f4f6)',
                        border: 'none',
                        borderRadius: '50%',
                        width: '34px',
                        height: '34px',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        cursor: 'pointer',
                        color: 'var(--text-secondary)',
                        flexShrink: 0
                      }}
                    >
                      <Plus size={18} />
                    </button>
                    {showAttachMenu && (
                      <div className="gemini-attach-popover" style={{ bottom: 'calc(100% + 8px)', left: 0 }}>
                        <button
                          type="button"
                          className="gemini-attach-option"
                          onClick={() => {
                            setShowAttachMenu(false);
                            docInputRef.current?.click();
                          }}
                        >
                          <span className="gemini-attach-icon"><FileText size={17} /></span>
                          <div className="gemini-attach-text">
                            <span className="gemini-attach-title" style={{ fontSize: '0.9rem', fontWeight: 600 }}>Tài liệu / Files</span>
                          </div>
                        </button>
                        <button
                          type="button"
                          className="gemini-attach-option"
                          onClick={() => {
                            setShowAttachMenu(false);
                            imageInputRef.current?.click();
                          }}
                        >
                          <span className="gemini-attach-icon"><ImageIcon size={17} /></span>
                          <div className="gemini-attach-text">
                            <span className="gemini-attach-title" style={{ fontSize: '0.9rem', fontWeight: 600 }}>Hình ảnh</span>
                          </div>
                        </button>
                      </div>
                    )}
                  </div>

                  {/* Center: Input Textarea */}
                  {agentStatus.status === 'waiting_input' && agentStatus.options && agentStatus.options.length > 0 ? (
                    <div className="chat-input-disabled-overlay" style={{ flex: 1 }}>
                      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ animation: 'pulse 2s infinite' }}>
                        <circle cx="12" cy="12" r="10"></circle>
                        <line x1="12" y1="8" x2="12" y2="12"></line>
                        <line x1="12" y1="16" x2="12.01" y2="16"></line>
                      </svg>
                      Vui lòng chọn một tùy chọn ở trên để tiếp tục...
                    </div>
                  ) : (
                    <textarea
                      ref={textareaRef}
                      rows={1}
                      value={input}
                      onChange={handleInputChange}
                      onKeyDown={handleKeyDown}
                      placeholder={(activeProfileName || '').toLowerCase() === 'default' ? "Hỏi và làm bất cứ gì" : `Hỏi ${activeProfileName}...`}
                      style={{
                        flex: 1,
                        border: 'none',
                        outline: 'none',
                        resize: 'none',
                        background: 'transparent',
                        fontSize: '0.96rem',
                        color: 'var(--text-primary)',
                        lineHeight: '1.45',
                        fontFamily: 'inherit',
                        minHeight: '28px',
                        maxHeight: '130px',
                        padding: '4px 8px'
                      }}
                    />
                  )}

                  {/* Right: Mic + Send (Agent selector removed in active Q&A state) */}
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexShrink: 0 }}>
                    <button
                      type="button"
                      className="chat-voice-call-btn"
                      onClick={handleStartVoiceCall}
                      title="Gọi thoại thời gian thực"
                      style={{ background: 'transparent', border: 'none', color: 'var(--text-secondary)', cursor: 'pointer', padding: '6px', display: 'flex', alignItems: 'center', justifyContent: 'center' }}
                    >
                      <Mic size={18} />
                    </button>
                    {isLoading ? (
                      <button
                        type="button"
                        onClick={handleStop}
                        title="Dừng sinh phản hồi"
                        style={{
                          background: '#f85149',
                          color: '#ffffff',
                          border: 'none',
                          borderRadius: '50%',
                          width: '34px',
                          height: '34px',
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'center',
                          cursor: 'pointer',
                          transition: 'all 0.15s ease'
                        }}
                      >
                        <Square size={13} fill="currentColor" />
                      </button>
                    ) : (
                      <button
                        type="button"
                        onClick={handleSubmit}
                        disabled={!input.trim() && attachedFiles.length === 0}
                        title="Gửi tin nhắn"
                        style={{
                          background: input.trim() || attachedFiles.length > 0 ? 'var(--accent-color, #0969da)' : 'var(--hover-bg, #eaeef2)',
                          color: input.trim() || attachedFiles.length > 0 ? '#ffffff' : 'var(--text-secondary)',
                          border: 'none',
                          borderRadius: '50%',
                          width: '34px',
                          height: '34px',
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'center',
                          cursor: input.trim() || attachedFiles.length > 0 ? 'pointer' : 'default',
                          transition: 'all 0.15s ease'
                        }}
                      >
                        <ArrowUp size={18} />
                      </button>
                    )}
                  </div>
                </div>

                {/* Gemini Disclaimer Note */}
                <div style={{
                  textAlign: 'center',
                  fontSize: '0.74rem',
                  color: 'var(--text-secondary)',
                  marginTop: '6px'
                }}>
                  AgentOS có thể mắc lỗi. Vui lòng kiểm tra lại các thông tin quan trọng.
                </div>
              </div>
            )}
          </div>
        </div>

      </div>

      {/* Slide-over Right Panel for File Viewer */}
      {previewFile.show && (() => {
        const isPreviewHtml = isHtmlOrSvgPath(previewFile.filename || previewFile.path);
        return (
        <div style={{
          width: isPreviewFullscreen ? '100vw' : '500px',
          minWidth: isPreviewFullscreen ? '100vw' : '360px',
          maxWidth: isPreviewFullscreen ? '100vw' : '50vw',
          borderLeft: isPreviewFullscreen ? 'none' : '1px solid var(--border-color)',
          background: 'var(--panel-bg, #ffffff)',
          display: 'flex',
          flexDirection: 'column',
          height: isPreviewFullscreen ? '100vh' : '100%',
          position: isPreviewFullscreen ? 'fixed' : 'relative',
          top: isPreviewFullscreen ? 0 : 'auto',
          left: isPreviewFullscreen ? 0 : 'auto',
          right: isPreviewFullscreen ? 0 : 'auto',
          bottom: isPreviewFullscreen ? 0 : 'auto',
          boxShadow: isPreviewFullscreen ? 'none' : '-4px 0 16px rgba(0, 0, 0, 0.08)',
          zIndex: isPreviewFullscreen ? 300 : 150,
          transition: 'all 0.2s ease'
        }}>
          {/* Panel Header */}
          <div style={{
            padding: '12px 16px',
            borderBottom: '1px solid var(--border-color)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            background: 'var(--header-bg, #f6f8fa)'
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', overflow: 'hidden' }}>
              {isPreviewHtml ? (
                <Globe size={18} style={{ color: '#0284c7', flexShrink: 0 }} />
              ) : (
                <FileText size={18} style={{ color: 'var(--accent-color)', flexShrink: 0 }} />
              )}
              <span
                style={{ fontWeight: 600, fontSize: '0.95rem', color: 'var(--text-primary)', textOverflow: 'ellipsis', overflow: 'hidden', whiteSpace: 'nowrap' }}
                title={previewFile.path}
              >
                {previewFile.filename}
              </span>
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '4px', flexShrink: 0 }}>
              <button
                onClick={() => setIsPreviewFullscreen(prev => !prev)}
                title={isPreviewFullscreen ? 'Thu nhỏ lại' : 'Phóng to toàn màn hình'}
                aria-label={isPreviewFullscreen ? 'Thu nhỏ xem trước' : 'Phóng to toàn màn hình'}
                style={{
                  background: 'transparent',
                  border: 'none',
                  color: 'var(--text-secondary)',
                  cursor: 'pointer',
                  padding: '6px',
                  borderRadius: '6px',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  transition: 'background 0.2s ease'
                }}
                onMouseEnter={(e) => (e.currentTarget.style.background = 'rgba(200,200,200,0.2)')}
                onMouseLeave={(e) => (e.currentTarget.style.background = 'transparent')}
              >
                {isPreviewFullscreen ? <Minimize2 size={16} /> : <Maximize2 size={16} />}
              </button>
              <button
                onClick={closeFilePreview}
                title="Đóng (X)"
                style={{
                  background: 'transparent',
                  border: 'none',
                  color: 'var(--text-secondary)',
                  fontSize: '1.2rem',
                  fontWeight: 700,
                  cursor: 'pointer',
                  padding: '4px 8px',
                  borderRadius: '6px',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  transition: 'background 0.2s ease'
                }}
                onMouseEnter={(e) => (e.currentTarget.style.background = 'rgba(200,200,200,0.2)')}
                onMouseLeave={(e) => (e.currentTarget.style.background = 'transparent')}
              >
                ✕
              </button>
            </div>
          </div>

          {/* Panel Sub-header: Path info */}
          {!isPreviewHtml && (
            <div style={{
              padding: '6px 16px',
              fontSize: '0.8rem',
              color: 'var(--text-secondary)',
              borderBottom: '1px solid var(--border-color)',
              background: 'var(--bg-color)',
              fontFamily: 'monospace',
              textOverflow: 'ellipsis',
              overflow: 'hidden',
              whiteSpace: 'nowrap'
            }}>
              {previewFile.path}
            </div>
          )}

          {/* Panel Content Body */}
          <div style={{
            flex: 1,
            minHeight: 0,
            overflowY: isPreviewHtml ? 'hidden' : 'auto',
            padding: isPreviewHtml && !previewFile.loading && !previewFile.error ? 0 : '16px',
            fontSize: '0.9rem',
            lineHeight: 1.6,
            color: 'var(--text-primary)'
          }}>
            {previewFile.loading ? (
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px', color: 'var(--accent-color)', padding: '20px 0' }}>
                <span className="thinking-spinner" style={{ display: 'inline-block', width: '16px', height: '16px', border: '2px solid rgba(9, 105, 218, 0.3)', borderTopColor: 'var(--accent-color)', borderRadius: '50%', animation: 'spin 1s linear infinite' }}></span>
                <span>Đang tải nội dung tập tin...</span>
              </div>
            ) : previewFile.error ? (
              <div style={{ color: '#cf222e', padding: '16px', border: '1px solid #ffc3c6', borderRadius: '8px', background: '#ffebe9' }}>
                ❌ {previewFile.error}
              </div>
            ) : isPreviewHtml ? (
              <HtmlPreviewFrame
                content={previewFile.content}
                filePath={previewFile.path}
                title={previewFile.filename}
              />
            ) : (
              <ReactMarkdown remarkPlugins={[remarkMath, remarkGfm]} rehypePlugins={[rehypeKatex]}>
                {previewFile.content}
              </ReactMarkdown>
            )}
          </div>
        </div>
        );
      })()}

      {modal.show && (
        <div style={{
          position: 'fixed',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          background: 'rgba(0,0,0,0.5)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          zIndex: 2000,
          backdropFilter: 'blur(4px)'
        }}>
          <div style={{
            background: 'var(--panel-bg)',
            border: '1px solid var(--border-color)',
            borderRadius: '12px',
            padding: '24px',
            width: '100%',
            maxWidth: '400px',
            boxShadow: '0 8px 32px rgba(0,0,0,0.3)',
            animation: 'fadeIn 0.2s ease-out'
          }}>
            <h3 style={{ marginTop: 0, marginBottom: '12px', color: 'var(--text-primary)', fontSize: '1.2rem', fontWeight: 600 }}>
              {modal.title}
            </h3>
            <p style={{ color: 'var(--text-secondary)', marginBottom: '24px', fontSize: '0.95rem', lineHeight: 1.5 }}>
              {modal.message}
            </p>
            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '12px' }}>
              {modal.type === 'confirm' && (
                <button 
                  onClick={modal.onCancel}
                  style={{
                    background: 'transparent',
                    border: '1px solid var(--border-color)',
                    borderRadius: '6px',
                    padding: '8px 16px',
                    color: 'var(--text-primary)',
                    cursor: 'pointer',
                    fontSize: '0.9rem',
                    fontWeight: 500
                  }}
                >
                  Hủy
                </button>
              )}
              <button 
                onClick={modal.onConfirm}
                style={{
                  background: 'var(--accent-color)',
                  color: 'var(--submit-text, #fff)',
                  border: 'none',
                  borderRadius: '6px',
                  padding: '8px 16px',
                  cursor: 'pointer',
                  fontSize: '0.9rem',
                  fontWeight: 600
                }}
              >
                Đồng ý
              </button>
            </div>
          </div>
        </div>
      )}

      {/* NotebookLM Style Citation Modal */}
      {chunkModal.show && (
        <div style={{
          position: 'fixed',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          background: 'rgba(0, 0, 0, 0.5)',
          backdropFilter: 'blur(4px)',
          zIndex: 999,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          padding: '20px'
        }} onClick={() => setChunkModal(prev => ({ ...prev, show: false }))}>
          <div style={{
            background: 'var(--panel-bg, #ffffff)',
            border: '1px solid var(--border-color)',
            borderRadius: '16px',
            width: '100%',
            maxWidth: '620px',
            maxHeight: '80vh',
            display: 'flex',
            flexDirection: 'column',
            boxShadow: '0 20px 50px rgba(0,0,0,0.25)',
            overflow: 'hidden',
            animation: 'geminiPopoverFade 0.2s ease'
          }} onClick={(e) => e.stopPropagation()}>
            {/* Modal Header */}
            <div style={{
              padding: '16px 20px',
              borderBottom: '1px solid var(--border-color)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              background: 'var(--header-bg, #f6f8fa)'
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <span style={{ fontSize: '1.3rem' }}>📖</span>
                <div>
                  <div style={{ fontWeight: 700, fontSize: '1rem', color: 'var(--text-primary)' }}>
                    Trích dẫn nguồn
                  </div>
                  <div style={{ fontSize: '0.8rem', color: 'var(--accent-color)', fontWeight: 600 }}>
                    {chunkModal.documentName} {chunkModal.pageNumber ? `(Trang ${chunkModal.pageNumber})` : ''} • Chunk #{chunkModal.chunkId}
                  </div>
                </div>
              </div>
              <button
                onClick={() => setChunkModal(prev => ({ ...prev, show: false }))}
                style={{
                  background: 'transparent',
                  border: 'none',
                  color: 'var(--text-secondary)',
                  fontSize: '1.2rem',
                  cursor: 'pointer',
                  padding: '4px 8px',
                  borderRadius: '50%'
                }}
              >
                ✕
              </button>
            </div>

            {/* Modal Body */}
            <div style={{ padding: '20px', overflowY: 'auto', flex: 1, lineHeight: '1.6', fontSize: '0.95rem' }}>
              {chunkModal.loading ? (
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px', color: 'var(--text-secondary)', padding: '20px 0' }}>
                  <span className="thinking-spinner" style={{ display: 'inline-block', width: '16px', height: '16px', border: '2px solid var(--accent-color)', borderTopColor: 'transparent', borderRadius: '50%', animation: 'spin 1s linear infinite' }}></span>
                  Đang tải dữ liệu trích dẫn...
                </div>
              ) : chunkModal.error ? (
                <div style={{ color: '#f85149', background: 'rgba(248,81,73,0.1)', padding: '12px 16px', borderRadius: '8px' }}>
                  ❌ {chunkModal.error}
                </div>
              ) : (
                <div style={{
                  background: 'var(--thinking-bg, rgba(0,0,0,0.03))',
                  padding: '16px 20px',
                  borderRadius: '12px',
                  borderLeft: '4px solid var(--accent-color)',
                  whiteSpace: 'pre-wrap',
                  fontFamily: 'system-ui, -apple-system, sans-serif',
                  color: 'var(--text-primary)'
                }}>
                  {chunkModal.content}
                </div>
              )}
            </div>

            {/* Modal Footer */}
            {chunkModal.filePath && (
              <div style={{
                padding: '12px 20px',
                borderTop: '1px solid var(--border-color)',
                display: 'flex',
                justifyContent: 'flex-end',
                gap: '12px'
              }}>
                <button
                  onClick={() => {
                    setChunkModal(prev => ({ ...prev, show: false }));
                    openFilePreview(chunkModal.filePath!);
                  }}
                  style={{
                    background: 'var(--accent-color)',
                    color: '#fff',
                    border: 'none',
                    borderRadius: '8px',
                    padding: '8px 16px',
                    fontWeight: 600,
                    cursor: 'pointer',
                    fontSize: '0.88rem',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px'
                  }}
                >
                  <FileText size={16} />
                  <span>Xem toàn bộ file</span>
                </button>
              </div>
            )}
          </div>
        </div>
      )}
      {/* Realtime WebRTC & Offline Whisper Call View Modal (OpenDots Phase 3) */}
      <CallViewModal
        isOpen={isCallModalOpen}
        status={voiceCall.status}
        agentId={voiceCall.agentId}
        duration={voiceCall.duration}
        isMuted={voiceCall.isMuted}
        isSpeakerMuted={voiceCall.isSpeakerMuted}
        userCaption={voiceCall.userCaption}
        aiCaption={voiceCall.aiCaption}
        computeNote={voiceCall.computeNote}
        receipt={voiceCall.receipt}
        error={voiceCall.error}
        voiceMode={voiceCall.voiceMode}
        activeEngine={voiceCall.activeEngine}
        onSelectVoiceMode={voiceCall.setVoiceMode}
        onEndCall={voiceCall.endCall}
        onToggleMuteMic={voiceCall.toggleMuteMic}
        onToggleMuteSpeaker={voiceCall.toggleMuteSpeaker}
        onClose={() => {
          setIsCallModalOpen(false);
          voiceCall.resetCall();
        }}
      />

      {/* Sandbox Agent Computer Takeover Modal (Phase 4) */}
      <TakeoverModal
        isOpen={isTakeoverModalOpen}
        agentId={activeProfileName || 'emp_developer'}
        onClose={() => setIsTakeoverModalOpen(false)}
      />

      {/* Local Continuous Learning & Skills Modal (Phase 4) */}
      <LearningSkillsModal
        isOpen={isLearningModalOpen}
        onClose={() => setIsLearningModalOpen(false)}
      />

      {/* Save to Living Space Modal */}
      <SaveToSpaceModal
        isOpen={saveToSpaceModalOpen}
        onClose={() => setSaveToSpaceModalOpen(false)}
        content={saveToSpaceContent}
      />
    </div>
  );
}

