"use client";

import React, { useState, useEffect, useCallback, useRef } from 'react';
import { getApiUrl } from '@/utils/api';
import {
  ProjectItem,
  DocumentFile,
  DocumentProfile,
  ChatMessage,
  TutorSession,
  SOUL_PRESETS,
  DEFAULT_PROJECT_ICON
} from './documents/types';
import ProjectGalleryView from './documents/gallery/ProjectGalleryView';
import ProjectWorkspaceView from './documents/workspace/ProjectWorkspaceView';

export type { DocumentProfile } from './documents/types';

interface DocumentHubProps {
  onBack?: () => void;
  isSidebarCollapsed?: boolean;
}

export default function DocumentHub({ onBack }: DocumentHubProps) {
  // Navigation & Active Project
  const [projects, setProjects] = useState<ProjectItem[]>([]);
  const [selectedProject, setSelectedProject] = useState<ProjectItem | null>(null);
  const [isLoadingProjects, setIsLoadingProjects] = useState<boolean>(true);

  // Documents under the active project
  const [documents, setDocuments] = useState<DocumentFile[]>([]);
  const [isLoadingDocs, setIsLoadingDocs] = useState<boolean>(false);
  const [isUploading, setIsUploading] = useState<boolean>(false);

  // Profiles
  const [profiles, setProfiles] = useState<DocumentProfile[]>([]);
  const [selectedProfileId, setSelectedProfileId] = useState<string>('default');

  // Sessions & Messages
  const [tutorSessions, setTutorSessions] = useState<TutorSession[]>([]);
  const [currentSession, setCurrentSession] = useState<TutorSession | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isChatLoading, setIsChatLoading] = useState<boolean>(false);
  const [abortController, setAbortController] = useState<AbortController | null>(null);

  // Helper to ensure a project has a valid numeric Poledoc Project ID
  const ensurePoledocProjectId = useCallback(async (project: ProjectItem): Promise<number | null> => {
    if (project.projectId && !isNaN(Number(project.projectId))) {
      return Number(project.projectId);
    }

    try {
      // 1. Create or retrieve Poledoc project
      const pRes = await fetch(getApiUrl('/api/projects'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: project.name,
          description: project.description || `Kho tài liệu cho dự án ${project.name}`
        })
      });

      if (pRes.ok) {
        const poledocProject = await pRes.json();
        const newProjId = Number(poledocProject.id);

        // 2. Link topic to this project_id in database
        const topicId = project.topicId || project._dbId;
        if (topicId) {
          await fetch(getApiUrl(`/api/topics/${topicId}`), {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              name: project.name,
              project_id: newProjId
            })
          });
        }

        // 3. Update in-memory state
        project.projectId = newProjId;
        setProjects(prev =>
          prev.map(p =>
            p.id === project.id || p._dbId === project._dbId
              ? { ...p, projectId: newProjId }
              : p
          )
        );
        setSelectedProject(prev => prev ? { ...prev, projectId: newProjId } : null);
        return newProjId;
      }
    } catch (err) {
      console.error('Failed to link/create Poledoc project:', err);
    }
    return null;
  }, []);

  // 1. Fetch Projects from /api/topics
  const fetchProjects = useCallback(async () => {
    setIsLoadingProjects(true);
    try {
      const res = await fetch(getApiUrl('/api/topics'));
      if (res.ok) {
        const rawData = await res.json();
        // Filter only projects or top-level topics
        const mapped: ProjectItem[] = rawData
          .filter((item: any) => item.type === 'project' || !item._parentId)
          .map((item: any) => {
            const poledocProjectId = item.projectId
              ? Number(item.projectId)
              : (item.project_id ? Number(item.project_id) : undefined);

            return {
              id: item.projectId || item.id || String(item._dbId),
              name: item.name,
              icon: item.icon || DEFAULT_PROJECT_ICON,
              color: item.color || '#3b82f6',
              description: item.description,
              document_count: item.document_count ?? 0,
              created_at: item.created_at,
              updated_at: item.updated_at,
              _dbId: item._dbId,
              topicId: item._dbId,
              projectId: poledocProjectId
            };
          });
        setProjects(mapped);
      }
    } catch (err) {
      console.error('Failed to fetch projects list:', err);
    } finally {
      setIsLoadingProjects(false);
    }
  }, []);

  // 2. Fetch Documents for a specific project
  const fetchDocuments = useCallback(async (projId: number) => {
    setIsLoadingDocs(true);
    try {
      const res = await fetch(getApiUrl(`/api/documents?projectId=${projId}`));
      if (res.ok) {
        const data: DocumentFile[] = await res.json();
        setDocuments(data);
        // Also update document count in projects list
        setProjects(prev =>
          prev.map(p =>
            Number(p.projectId) === projId || p._dbId === projId || Number(p.id) === projId
              ? { ...p, document_count: data.length }
              : p
          )
        );
      }
    } catch (err) {
      console.error('Failed to fetch documents for project:', err);
    } finally {
      setIsLoadingDocs(false);
    }
  }, []);

  // 3. Fetch Agent Profiles
  const fetchProfiles = useCallback(async () => {
    try {
      const res = await fetch(getApiUrl('/api/documents/profiles'));
      if (res.ok) {
        const data: DocumentProfile[] = await res.json();
        const fullProfiles = [
          ...data,
          ...SOUL_PRESETS.map((p, idx) => ({
            id: `builtin_${idx}`,
            ...p
          }))
        ];
        // Deduplicate by name/id
        const uniqueProfiles = Array.from(new Map(fullProfiles.map(p => [p.name, p])).values());
        setProfiles(uniqueProfiles);
        if (uniqueProfiles.length > 0 && selectedProfileId === 'default') {
          setSelectedProfileId(uniqueProfiles[0].id);
        }
      } else {
        // Fallback to presets
        setProfiles(SOUL_PRESETS.map((p, idx) => ({ id: `builtin_${idx}`, ...p })));
      }
    } catch (err) {
      console.error('Failed to fetch profiles, using presets:', err);
      setProfiles(SOUL_PRESETS.map((p, idx) => ({ id: `builtin_${idx}`, ...p })));
    }
  }, [selectedProfileId]);

  // 4. Fetch Chat Sessions & Messages
  const fetchTutorSessions = useCallback(async (projId: number) => {
    try {
      const res = await fetch(getApiUrl(`/api/sessions?mode=rag&project_id=${projId}`));
      if (res.ok) {
        const data: TutorSession[] = await res.json();
        setTutorSessions(data);
        if (data.length > 0) {
          const firstSession = data[0];
          setCurrentSession(firstSession);
          // Load messages for first session
          const msgRes = await fetch(getApiUrl(`/api/sessions/${firstSession.id}/messages`));
          if (msgRes.ok) {
            const msgData = await msgRes.json();
            setMessages(msgData.messages || []);
          }
        } else {
          setCurrentSession(null);
          setMessages([]);
        }
      }
    } catch (err) {
      console.error('Failed to fetch sessions:', err);
    }
  }, []);

  // Initial load
  useEffect(() => {
    fetchProjects();
    fetchProfiles();
  }, [fetchProjects, fetchProfiles]);

  // Load project context when selectedProject changes
  useEffect(() => {
    if (selectedProject) {
      const pId = Number(selectedProject.projectId);
      if (!isNaN(pId) && pId > 0) {
        fetchDocuments(pId);
        fetchTutorSessions(pId);
      } else {
        // Automatically ensure Poledoc project exists if projectId is not yet assigned
        ensurePoledocProjectId(selectedProject).then(validId => {
          if (validId) {
            fetchDocuments(validId);
            fetchTutorSessions(validId);
          }
        });
      }
    } else {
      setDocuments([]);
      setMessages([]);
      setCurrentSession(null);
    }
  }, [selectedProject, fetchDocuments, fetchTutorSessions, ensurePoledocProjectId]);

  // --- Handlers for Tier 1: Projects ---

  const handleCreateProject = async (data: { name: string; icon: string; color: string; description?: string }) => {
    try {
      // Step 1: Create project in Poledoc database first
      const pRes = await fetch(getApiUrl('/api/projects'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: data.name,
          description: data.description || 'Dự án mới'
        })
      });

      let poledocProjectId: number | null = null;
      if (pRes.ok) {
        const pData = await pRes.json();
        poledocProjectId = Number(pData.id);
      }

      // Step 2: Create Topic with linked project_id
      const uid = poledocProjectId ? `proj-${poledocProjectId}` : `proj-${Date.now()}`;
      const res = await fetch(getApiUrl('/api/topics'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          uid,
          name: data.name,
          type: 'project',
          path: `/${uid}`,
          icon: data.icon,
          color: data.color,
          description: data.description,
          project_id: poledocProjectId
        })
      });

      if (res.ok) {
        await fetchProjects();
      }
    } catch (err) {
      console.error('Failed to create project:', err);
      alert('Không thể tạo dự án. Vui lòng thử lại.');
    }
  };

  const handleUpdateProject = async (project: ProjectItem) => {
    try {
      const uid = project.topicId || project._dbId || project.id;
      const res = await fetch(getApiUrl(`/api/topics/${uid}`), {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: project.name,
          icon: project.icon,
          color: project.color,
          description: project.description
        })
      });
      if (res.ok) {
        await fetchProjects();
        if (selectedProject && (selectedProject.id === project.id || selectedProject._dbId === project._dbId)) {
          setSelectedProject(project);
        }
      }
    } catch (err) {
      console.error('Failed to update project:', err);
    }
  };

  const handleDeleteProject = async (project: ProjectItem) => {
    if (!window.confirm(`Bạn có chắc muốn xóa dự án "${project.name}" và toàn bộ tài liệu bên trong?`)) {
      return;
    }
    try {
      const uid = project.topicId || project._dbId || project.id;
      const res = await fetch(getApiUrl(`/api/topics/${uid}`), {
        method: 'DELETE'
      });
      if (res.ok) {
        await fetchProjects();
        if (selectedProject && (selectedProject.id === project.id || selectedProject._dbId === project._dbId)) {
          setSelectedProject(null);
        }
      }
    } catch (err) {
      console.error('Failed to delete project:', err);
    }
  };

  // --- Handlers for Tier 2: Workspace & Sources ---

  const handleUploadFiles = async (fileList: FileList) => {
    if (!selectedProject) return;
    setIsUploading(true);

    try {
      // 1. Resolve or ensure valid Poledoc project ID
      const validProjectId = await ensurePoledocProjectId(selectedProject);
      if (!validProjectId) {
        alert('Lỗi: Dự án chưa được cấu hình kho lưu trữ tài liệu trong hệ thống.');
        return;
      }

      let successCount = 0;
      let lastErrorMessage = '';

      for (let i = 0; i < fileList.length; i++) {
        const file = fileList[i];
        const formData = new FormData();
        formData.append('file', file);
        formData.append('project_id', String(validProjectId));
        formData.append('replace', 'true');
        if (selectedProject.topicId || selectedProject._dbId) {
          formData.append('topic_id', String(selectedProject.topicId || selectedProject._dbId));
        }

        const res = await fetch(getApiUrl('/api/documents/upload'), {
          method: 'POST',
          body: formData
        });

        if (res.ok) {
          const doc = await res.json();
          successCount++;
          // Trigger vector processing in background
          fetch(getApiUrl(`/api/documents/${doc.id}/process`), { method: 'POST' }).catch(() => {});
        } else {
          const errData = await res.json().catch(() => ({}));
          lastErrorMessage = errData.detail || `Lỗi tải file "${file.name}" (Mã: ${res.status})`;
          console.error('Upload document failed for file:', file.name, lastErrorMessage);
        }
      }

      if (lastErrorMessage && successCount === 0) {
        alert(`Tải tài liệu thất bại: ${lastErrorMessage}`);
      }

      await fetchDocuments(validProjectId);
    } catch (err: any) {
      console.error('File upload failed:', err);
      alert(`Đã xảy ra lỗi khi tải tài liệu: ${err.message || 'Lỗi kết nối'}`);
    } finally {
      setIsUploading(false);
    }
  };

  const handleDeleteFile = async (docId: number) => {
    if (!window.confirm('Bạn muốn xóa tài liệu này khỏi dự án?')) return;
    try {
      const res = await fetch(getApiUrl(`/api/documents/${docId}`), {
        method: 'DELETE'
      });
      if (res.ok && selectedProject) {
        const pId = Number(selectedProject.projectId);
        if (pId) {
          await fetchDocuments(pId);
        }
      }
    } catch (err) {
      console.error('Failed to delete document:', err);
    }
  };

  const handleRetryProcess = async (docId: number) => {
    try {
      const res = await fetch(getApiUrl(`/api/documents/${docId}/process`), {
        method: 'POST'
      });
      if (res.ok && selectedProject) {
        const pId = Number(selectedProject.projectId);
        if (pId) {
          await fetchDocuments(pId);
        }
      }
    } catch (err) {
      console.error('Failed to reprocess document:', err);
    }
  };

  // --- Handlers for Tier 2: Assistant Chat ---

  const handleNewSession = async () => {
    if (!selectedProject) return;
    const pId = await ensurePoledocProjectId(selectedProject);
    if (!pId) return;

    try {
      const res = await fetch(getApiUrl('/api/sessions'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          title: `Hội thoại mới - ${selectedProject.name}`,
          mode: 'rag',
          profileId: selectedProfileId,
          projectId: pId,
          documentId: null
        })
      });
      if (res.ok) {
        const data = await res.json();
        setCurrentSession(data);
        setMessages([]);
        await fetchTutorSessions(pId);
      }
    } catch (err) {
      console.error('Failed to create new session:', err);
    }
  };

  const handleSendMessage = async (text: string, scopedDocIds?: number[]) => {
    if (!selectedProject || !text.trim() || isChatLoading) return;
    const pId = await ensurePoledocProjectId(selectedProject);
    if (!pId) {
      alert('Không thể gửi tin nhắn vì dự án chưa được liên kết kho lưu trữ.');
      return;
    }

    const userMsgId = `user-${Date.now()}`;
    const assistantMsgId = `ai-${Date.now() + 1}`;

    const userMsg: ChatMessage = {
      id: userMsgId,
      role: 'user',
      content: text,
      timestamp: new Date().toISOString()
    };

    const initialThinking = '• [Laya System 1] Đang kết nối tác tử và phân tích yêu cầu...';
    const placeholderMsg: ChatMessage = {
      id: assistantMsgId,
      role: 'assistant',
      profile_id: selectedProfileId,
      content: '',
      thinking: initialThinking,
      sources: [],
      timestamp: new Date().toISOString()
    };

    setMessages(prev => [...prev, userMsg, placeholderMsg]);
    setIsChatLoading(true);

    const controller = new AbortController();
    setAbortController(controller);

    try {
      const res = await fetch(getApiUrl('/api/chat'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        signal: controller.signal,
        body: JSON.stringify({
          messages: [...messages, userMsg],
          mode: 'rag',
          profileId: selectedProfileId,
          projectId: pId,
          sessionId: currentSession?.id,
          scopedDocIds: scopedDocIds && scopedDocIds.length > 0 ? scopedDocIds : undefined
        })
      });

      if (res.ok && res.body) {
        const reader = res.body.getReader();
        const decoder = new TextDecoder();
        let assistantContent = '';
        let sseBuffer = '';
        const realtimeThinkingList: string[] = [initialThinking];

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;

          sseBuffer += decoder.decode(value, { stream: true });
          const lines = sseBuffer.split('\n');
          sseBuffer = lines.pop() || '';

          for (const line of lines) {
            const trimmed = line.trim();
            if (trimmed.startsWith('data: ')) {
              try {
                const data = JSON.parse(trimmed.substring(6));

                // 1. Immediately stream intermediate agent thinking status
                if (data.status) {
                  const statusLine = data.status.startsWith('•') ? data.status : `• ${data.status}`;
                  if (!realtimeThinkingList.includes(statusLine)) {
                    realtimeThinkingList.push(statusLine);
                  }
                  setMessages(prev =>
                    prev.map(m =>
                      m.id === assistantMsgId
                        ? { ...m, thinking: realtimeThinkingList.join('\n') }
                        : m
                    )
                  );
                }

                if (data.sources) {
                  setMessages(prev =>
                    prev.map(m => m.id === assistantMsgId ? { ...m, sources: data.sources } : m)
                  );
                }

                const tokenText = data.token !== undefined ? data.token : data.chunk;
                if (tokenText) {
                  assistantContent += tokenText;

                  let displayContent = assistantContent;
                  let displayThinking = realtimeThinkingList.join('\n');
                  if (assistantContent.includes('<think>')) {
                    if (assistantContent.includes('</think>')) {
                      const parts = assistantContent.split('</think>');
                      displayThinking = parts[0].replace('<think>', '').trim();
                      displayContent = parts.slice(1).join('</think>').trim();
                    } else {
                      displayThinking = assistantContent.replace('<think>', '').trim();
                      displayContent = '';
                    }
                  }

                  setMessages(prev =>
                    prev.map(m =>
                      m.id === assistantMsgId
                        ? { ...m, content: displayContent, thinking: displayThinking }
                        : m
                    )
                  );
                }
              } catch {
                // Ignore parse errors on chunks
              }
            }
          }
        }
      } else {
        // Fallback error response
        setMessages(prev =>
          prev.map(m =>
            m.id === assistantMsgId
              ? { ...m, content: 'Không nhận được phản hồi từ hệ thống trợ lý. Vui lòng thử lại.' }
              : m
          )
        );
      }
    } catch (err: any) {
      if (err.name !== 'AbortError') {
        console.error('Chat error:', err);
        setMessages(prev =>
          prev.map(m =>
            m.id === assistantMsgId
              ? { ...m, content: 'Đã xảy ra lỗi khi gửi yêu cầu. Vui lòng kiểm tra lại kết nối.' }
              : m
          )
        );
      }
    } finally {
      setIsChatLoading(false);
      setAbortController(null);
    }
  };

  const handleDeleteMessage = async (msgId: string) => {
    setMessages(prev => prev.filter(m => m.id !== msgId));
    try {
      const realId = msgId.replace(/^(user-|ai-)/, '');
      if (realId && !isNaN(Number(realId))) {
        await fetch(getApiUrl(`/api/messages/${realId}`), { method: 'DELETE' });
      }
    } catch (err) {
      console.error('Failed to delete message:', err);
    }
  };

  // --- RENDER CONTROLLER ---

  return (
    <div style={{ width: '100%', height: '100%', display: 'flex', overflow: 'hidden' }}>
      {!selectedProject ? (
        /* TIER 1: PROJECT GALLERY (HUB VIEW - FIGURE 2) */
        <ProjectGalleryView
          projects={projects}
          onSelectProject={(proj) => setSelectedProject(proj)}
          onCreateProject={handleCreateProject}
          onUpdateProject={handleUpdateProject}
          onDeleteProject={handleDeleteProject}
          isLoading={isLoadingProjects}
          onBack={onBack}
        />
      ) : (
        /* TIER 2: PROJECT WORKSPACE (2-PANEL VIEW - SOURCES & ASSISTANT FIGURE 3) */
        <ProjectWorkspaceView
          project={selectedProject}
          allProjects={projects}
          onBack={() => setSelectedProject(null)}
          onSwitchProject={(proj) => setSelectedProject(proj)}
          files={documents}
          onUploadFiles={handleUploadFiles}
          onDeleteFile={handleDeleteFile}
          onRetryProcess={handleRetryProcess}
          isUploading={isUploading}
          messages={messages}
          profiles={profiles}
          selectedProfileId={selectedProfileId}
          onSelectProfile={setSelectedProfileId}
          onSendMessage={handleSendMessage}
          onNewSession={handleNewSession}
          onDeleteMessage={handleDeleteMessage}
          isThinking={isChatLoading}
          isLoading={isChatLoading}
        />
      )}
    </div>
  );
}
