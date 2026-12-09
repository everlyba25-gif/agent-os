"use client";

import React, { useState, useEffect } from 'react';
import {
  ProjectItem,
  DocumentFile,
  DocumentProfile,
  ChatMessage,
  DocumentCitation
} from '../types';
import ProjectTopBar, { WorkspaceTab } from './ProjectTopBar';
import SourceSidebar from './sources/SourceSidebar';
import AssistantView from './assistant/AssistantView';
import DocumentViewerDrawer from './viewer/DocumentViewerDrawer';
import SmartNotesStudio from '../SmartNotesStudio';
import { getApiUrl } from '@/utils/api';

interface ProjectWorkspaceViewProps {
  project: ProjectItem;
  allProjects: ProjectItem[];
  onBack: () => void;
  onSwitchProject: (project: ProjectItem) => void;
  files: DocumentFile[];
  onUploadFiles: (files: FileList) => void;
  onDeleteFile?: (docId: number) => void;
  onRetryProcess?: (docId: number) => void;
  isUploading?: boolean;
  messages: ChatMessage[];
  profiles: DocumentProfile[];
  selectedProfileId: string;
  onSelectProfile: (id: string) => void;
  onSendMessage: (text: string, scopedDocIds?: number[]) => void;
  onNewSession?: () => void;
  onDeleteMessage?: (id: string) => void;
  onRetryMessage?: (id: string) => void;
  isThinking?: boolean;
  isLoading?: boolean;
}

export default function ProjectWorkspaceView({
  project,
  allProjects,
  onBack,
  onSwitchProject,
  files,
  onUploadFiles,
  onDeleteFile,
  onRetryProcess,
  isUploading = false,
  messages,
  profiles,
  selectedProfileId,
  onSelectProfile,
  onSendMessage,
  onNewSession,
  onDeleteMessage,
  onRetryMessage,
  isThinking = false,
  isLoading = false
}: ProjectWorkspaceViewProps) {
  const [workspaceTab, setWorkspaceTab] = useState<WorkspaceTab>('assistant');
  const [selectedDocIds, setSelectedDocIds] = useState<number[]>([]);
  const [previewDoc, setPreviewDoc] = useState<DocumentFile | null>(null);
  const [activeCitation, setActiveCitation] = useState<DocumentCitation | null>(null);
  const [isDrawerOpen, setIsDrawerOpen] = useState(false);

  // Auto select all available documents by default when files change
  useEffect(() => {
    if (files.length > 0) {
      setSelectedDocIds(prev => {
        // If empty, select all. If already has selections, keep valid IDs
        if (prev.length === 0) {
          return files.map(f => f.id);
        }
        const fileIdSet = new Set(files.map(f => f.id));
        const filtered = prev.filter(id => fileIdSet.has(id));
        return filtered.length > 0 ? filtered : files.map(f => f.id);
      });
    } else {
      setSelectedDocIds([]);
    }
  }, [files]);

  const handleToggleDoc = (id: number) => {
    setSelectedDocIds(prev =>
      prev.includes(id) ? prev.filter(d => d !== id) : [...prev, id]
    );
  };

  const handleToggleAll = (selectAll: boolean) => {
    if (selectAll) {
      setSelectedDocIds(files.map(f => f.id));
    } else {
      setSelectedDocIds([]);
    }
  };

  const handlePreviewFile = (file: DocumentFile) => {
    setPreviewDoc(file);
    setActiveCitation(null);
    setIsDrawerOpen(true);
  };

  const handleCitationClick = async (citation: DocumentCitation) => {
    setActiveCitation(citation);
    setPreviewDoc(null);
    setIsDrawerOpen(true);

    // On-demand fetch if snippet is empty or placeholder
    const isPlaceholder = !citation.snippet || citation.snippet.includes('Đoạn trích dẫn từ nguồn tài liệu gốc');
    if (citation.chunkId && isPlaceholder) {
      try {
        const res = await fetch(getApiUrl(`/api/chunks/${encodeURIComponent(citation.chunkId)}`));
        if (res.ok) {
          const data = await res.json();
          if (data && data.content) {
            setActiveCitation(prev => {
              if (prev && (prev.chunkId === citation.chunkId || prev.id === citation.id)) {
                return {
                  ...prev,
                  docName: data.document_name || prev.docName,
                  page: data.page_number || prev.page,
                  snippet: data.content
                };
              }
              return prev;
            });
          }
        }
      } catch (err) {
        console.error('Failed to load on-demand chunk citation:', err);
      }
    }
  };

  const handleSendMessageScoped = (text: string) => {
    onSendMessage(text, selectedDocIds);
  };

  const dbTopicId = project._dbId ? Number(project._dbId) : (typeof project.id === 'number' ? project.id : 0);

  return (
    <div
      data-testid="project-workspace-view"
      style={{
        display: 'flex',
        flexDirection: 'column',
        width: '100%',
        height: '100%',
        background: '#ffffff',
        overflow: 'hidden',
        position: 'relative'
      }}
    >
      {/* Top Bar Navigation */}
      <ProjectTopBar
        currentProject={project}
        allProjects={allProjects}
        onBack={onBack}
        onSwitchProject={onSwitchProject}
        workspaceTab={workspaceTab}
        onTabChange={setWorkspaceTab}
        onNewSession={onNewSession}
      />

      {/* Main 2-Panel Workspace Area */}
      <div style={{ display: 'flex', flex: 1, overflow: 'hidden', position: 'relative' }}>
        {/* Left Panel: Source Management & RAG Scope Checkbox */}
        <SourceSidebar
          projectName={project.name}
          files={files}
          selectedDocIds={selectedDocIds}
          onToggleDoc={handleToggleDoc}
          onToggleAll={handleToggleAll}
          onUpload={onUploadFiles}
          onDeleteFile={onDeleteFile}
          onPreviewFile={handlePreviewFile}
          onRetryProcess={onRetryProcess}
          isUploading={isUploading}
          width={300}
        />

        {/* Right Panel: Assistant Chat OR SmartNotes Studio */}
        <div style={{ flex: 1, display: 'flex', flexDirection: 'column', height: '100%', overflow: 'hidden' }}>
          {workspaceTab === 'smartnotes' ? (
            <div style={{ flex: 1, height: '100%', overflow: 'hidden' }}>
              <SmartNotesStudio
                topicId={dbTopicId}
                topicName={project.name}
                projectId={dbTopicId}
              />
            </div>
          ) : (
            <AssistantView
              messages={messages}
              profiles={profiles}
              selectedProfileId={selectedProfileId}
              onSelectProfile={onSelectProfile}
              onSendMessage={handleSendMessageScoped}
              onCitationClick={handleCitationClick}
              onDeleteMessage={onDeleteMessage}
              onRetryMessage={onRetryMessage}
              isThinking={isThinking}
              isLoading={isLoading}
            />
          )}
        </div>

        {/* Slide-over Document / Citation Drawer */}
        <DocumentViewerDrawer
          isOpen={isDrawerOpen}
          onClose={() => setIsDrawerOpen(false)}
          document={previewDoc}
          citation={activeCitation}
        />
      </div>
    </div>
  );
}
