'use client';

import React, { useState, useCallback } from 'react';
import { Layers, FilePlus, Sparkles, FolderPlus } from 'lucide-react';
import { useSpaceData, SpaceItem, PageItem } from './hooks/useSpaceData';
import { usePageEditor } from './hooks/usePageEditor';
import SpaceDirectoryTree from './tree/SpaceDirectoryTree';
import SpacePageEditor from './editor/SpacePageEditor';
import SpaceCopilotPane from './SpaceCopilotPane';
import RevisionHistoryPanel, { RevisionItem } from './history/RevisionHistoryPanel';
import CreateSpaceModal from './modals/CreateSpaceModal';
import CreatePageModal from './modals/CreatePageModal';
import ExportPublicationModal from './modals/ExportPublicationModal';
import { getApiUrl } from '../../utils/api';

export interface SpaceWorkspaceProps {
  initialSpaceId?: string;
  initialPageId?: string;
  onBack?: () => void;
  isSidebarCollapsed?: boolean;
}

export default function SpaceWorkspace({
  initialSpaceId,
  initialPageId,
  onBack,
  isSidebarCollapsed = false,
}: SpaceWorkspaceProps) {
  // 1. Data Hooks
  const {
    spaces,
    pagesBySpace,
    expandedSpaces,
    selectedSpaceId,
    selectedPageId,
    currentPage,
    isLoading,
    error,
    setSelectedSpaceId,
    setSelectedPageId,
    setCurrentPage,
    loadSpaces,
    loadPageDetails,
    toggleExpandSpace,
  } = useSpaceData(initialSpaceId, initialPageId);

  // 2. Editor Hook
  const {
    editTitle,
    editContent,
    isSaving,
    saveSuccess,
    conflictError,
    setEditTitle,
    setEditContent,
    setConflictError,
    handleSave,
  } = usePageEditor(currentPage, (updatedPage) => {
    setCurrentPage(updatedPage);
    loadSpaces();
  });

  // 3. UI Modals & Drawers State
  const [isCopilotOpen, setIsCopilotOpen] = useState<boolean>(false);
  const [isHistoryOpen, setIsHistoryOpen] = useState<boolean>(false);
  const [isExportOpen, setIsExportOpen] = useState<boolean>(false);
  const [isCreateSpaceOpen, setIsCreateSpaceOpen] = useState<boolean>(false);
  const [isCreatePageOpen, setIsCreatePageOpen] = useState<boolean>(false);
  const [targetSpaceForNewPage, setTargetSpaceForNewPage] = useState<string>('');

  // 4. Panel Resizing & Collapsing State
  const [leftWidth, setLeftWidth] = useState<number>(270);
  const [isLeftCollapsed, setIsLeftCollapsed] = useState<boolean>(false);
  const [copilotWidth, setCopilotWidth] = useState<number>(380);
  const [isDraggingLeft, setIsDraggingLeft] = useState<boolean>(false);
  const [isDraggingCopilot, setIsDraggingCopilot] = useState<boolean>(false);

  // Mouse handlers for Left Panel resizer
  const handleLeftMouseDown = useCallback((e: React.MouseEvent) => {
    e.preventDefault();
    setIsDraggingLeft(true);
    const startX = e.clientX;
    const startWidth = leftWidth;

    const handleMouseMove = (moveEvent: MouseEvent) => {
      const delta = moveEvent.clientX - startX;
      const newWidth = Math.min(Math.max(200, startWidth + delta), 480);
      setLeftWidth(newWidth);
    };

    const handleMouseUp = () => {
      setIsDraggingLeft(false);
      window.removeEventListener('mousemove', handleMouseMove);
      window.removeEventListener('mouseup', handleMouseUp);
      document.body.style.cursor = '';
      document.body.style.userSelect = '';
    };

    document.body.style.cursor = 'col-resize';
    document.body.style.userSelect = 'none';
    window.addEventListener('mousemove', handleMouseMove);
    window.addEventListener('mouseup', handleMouseUp);
  }, [leftWidth]);

  // Mouse handlers for Copilot Panel resizer
  const handleCopilotMouseDown = useCallback((e: React.MouseEvent) => {
    e.preventDefault();
    setIsDraggingCopilot(true);
    const startX = e.clientX;
    const startWidth = copilotWidth;

    const handleMouseMove = (moveEvent: MouseEvent) => {
      const delta = startX - moveEvent.clientX;
      const newWidth = Math.min(Math.max(300, startWidth + delta), 650);
      setCopilotWidth(newWidth);
    };

    const handleMouseUp = () => {
      setIsDraggingCopilot(false);
      window.removeEventListener('mousemove', handleMouseMove);
      window.removeEventListener('mouseup', handleMouseUp);
      document.body.style.cursor = '';
      document.body.style.userSelect = '';
    };

    document.body.style.cursor = 'col-resize';
    document.body.style.userSelect = 'none';
    window.addEventListener('mousemove', handleMouseMove);
    window.addEventListener('mouseup', handleMouseUp);
  }, [copilotWidth]);

  const currentSpace = spaces.find((sp) => sp.id === selectedSpaceId) || null;
  const currentSpacePages = currentSpace ? pagesBySpace[currentSpace.id] || [] : [];

  // Handlers
  const handleSelectSpace = useCallback((spaceId: string) => {
    setSelectedSpaceId(spaceId);
  }, [setSelectedSpaceId]);

  const handleSelectPage = useCallback((spaceId: string, pageId: string) => {
    loadPageDetails(spaceId, pageId);
  }, [loadPageDetails]);

  const handleOpenCreatePage = useCallback((spaceId: string) => {
    setTargetSpaceForNewPage(spaceId);
    setIsCreatePageOpen(true);
  }, []);

  const handleOpenExport = useCallback((space: SpaceItem) => {
    setSelectedSpaceId(space.id);
    setIsExportOpen(true);
  }, [setSelectedSpaceId]);

  const handleDeleteSpace = useCallback(async (spaceId: string) => {
    try {
      const res = await fetch(getApiUrl(`/api/spaces/${spaceId}`), { method: 'DELETE' });
      if (res.ok) {
        loadSpaces();
        if (selectedSpaceId === spaceId) {
          setSelectedSpaceId('');
          setCurrentPage(null);
        }
      }
    } catch (err) {
      console.error('Delete space error:', err);
    }
  }, [loadSpaces, selectedSpaceId, setSelectedSpaceId, setCurrentPage]);

  const handleDeletePage = useCallback(async (spaceId: string, pageId: string) => {
    try {
      const res = await fetch(getApiUrl(`/api/spaces/${spaceId}/pages/${pageId}`), { method: 'DELETE' });
      if (res.ok) {
        loadSpaces();
        if (currentPage?.id === pageId) {
          setCurrentPage(null);
        }
      }
    } catch (err) {
      console.error('Delete page error:', err);
    }
  }, [loadSpaces, currentPage?.id, setCurrentPage]);

  const handleRollback = useCallback(async (rev: RevisionItem) => {
    if (!currentPage) return;
    setEditTitle(rev.title);
    setEditContent(rev.content);
    setIsHistoryOpen(false);
  }, [currentPage, setEditTitle, setEditContent]);

  return (
    <div
      className="ls-workspace"
      style={{
        display: 'flex',
        flex: 1,
        width: '100%',
        height: '100%',
        overflow: 'hidden',
        background: 'var(--bg-color, #f6f8fa)',
        color: 'var(--text-primary, #24292f)',
      }}
    >
      {/* ── 1. Left Sidebar Tree (Spaces & Pages) ── */}
      <SpaceDirectoryTree
        onBack={onBack}
        spaces={spaces}
        pagesBySpace={pagesBySpace}
        expandedSpaces={expandedSpaces}
        selectedSpaceId={selectedSpaceId}
        selectedPageId={selectedPageId}
        isCollapsed={isLeftCollapsed}
        width={leftWidth}
        onToggleCollapse={() => setIsLeftCollapsed((prev) => !prev)}
        onSelectSpace={handleSelectSpace}
        onSelectPage={handleSelectPage}
        onToggleExpand={toggleExpandSpace}
        onOpenCreateSpace={() => setIsCreateSpaceOpen(true)}
        onOpenCreatePage={handleOpenCreatePage}
        onOpenExport={handleOpenExport}
        onDeleteSpace={handleDeleteSpace}
        onDeletePage={handleDeletePage}
      />

      {/* ── Resizer between Left Panel & Main Content (1px ultra-thin) ── */}
      {!isLeftCollapsed && (
        <div
          className={`ls-resizer-line ${isDraggingLeft ? 'is-resizing' : ''}`}
          onMouseDown={handleLeftMouseDown}
          title="Kéo chuột để thay đổi độ rộng danh mục"
        />
      )}

      {/* ── 2. Center Content Area: Editor or Empty State ── */}
      <div
        className="ls-main-content"
        style={{
          flex: 1,
          height: '100%',
          display: 'flex',
          flexDirection: 'column',
          minWidth: 0,
          overflow: 'hidden',
          position: 'relative',
          background: 'var(--panel-bg, #ffffff)',
        }}
      >
        {currentPage ? (
          <SpacePageEditor
            page={currentPage}
            space={currentSpace}
            editTitle={editTitle}
            editContent={editContent}
            isSaving={isSaving}
            saveSuccess={saveSuccess}
            conflictError={conflictError}
            isCopilotOpen={isCopilotOpen}
            isLeftCollapsed={isLeftCollapsed}
            onToggleLeftCollapse={() => setIsLeftCollapsed((prev) => !prev)}
            onToggleCopilot={() => {
              setIsCopilotOpen((prev) => !prev);
              setIsHistoryOpen(false);
            }}
            onTitleChange={setEditTitle}
            onContentChange={setEditContent}
            onSave={handleSave}
            onOpenHistory={() => {
              setIsHistoryOpen((prev) => !prev);
              if (!isHistoryOpen) setIsCopilotOpen(false);
            }}
            onOpenExport={() => setIsExportOpen(true)}
            onReloadPage={() => {
              if (selectedSpaceId && currentPage?.id) {
                loadPageDetails(selectedSpaceId, currentPage.id);
              }
            }}
          />
        ) : (
          <div
            className="ls-empty-state"
            style={{
              flex: 1,
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              padding: '40px 20px',
              textAlign: 'center',
              color: 'var(--text-secondary, #57606a)',
            }}
          >
            <div
              className="ls-empty-icon"
              style={{
                width: '64px',
                height: '64px',
                borderRadius: '16px',
                background: 'rgba(9, 105, 218, 0.08)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                color: 'var(--accent-color, #0969da)',
                marginBottom: '16px',
              }}
            >
              <Layers size={32} />
            </div>
            <h2
              style={{
                fontSize: '1.25rem',
                fontWeight: 700,
                margin: '0 0 8px',
                color: 'var(--text-primary, #24292f)',
              }}
            >
              {currentSpace ? `Không gian: ${currentSpace.name}` : 'Chào mừng đến với Living Spaces'}
            </h2>
            <p
              style={{
                maxWidth: '480px',
                fontSize: '0.88rem',
                lineHeight: 1.6,
                margin: '0 0 20px',
                color: 'var(--text-secondary, #57606a)',
              }}
            >
              Chọn một trang từ danh sách bên trái hoặc tạo trang mới để bắt đầu soạn thảo và xuất bản ấn phẩm.
            </p>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
              {currentSpace && (
                <button
                  onClick={() => handleOpenCreatePage(currentSpace.id)}
                  className="ls-btn ls-btn-success"
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px',
                    padding: '8px 16px',
                    borderRadius: '8px',
                    background: '#1a7f37',
                    color: '#ffffff',
                    border: 'none',
                    fontWeight: 600,
                    fontSize: '0.86rem',
                    cursor: 'pointer',
                  }}
                >
                  <FilePlus size={15} /> Tạo Trang Mới
                </button>
              )}
              <button
                onClick={() => setIsCreateSpaceOpen(true)}
                className="ls-btn ls-btn-primary"
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                  padding: '8px 16px',
                  borderRadius: '8px',
                  background: 'var(--accent-color, #0969da)',
                  color: '#ffffff',
                  border: 'none',
                  fontWeight: 600,
                  fontSize: '0.86rem',
                  cursor: 'pointer',
                }}
              >
                <FolderPlus size={15} /> Tạo Space Mới
              </button>
            </div>
          </div>
        )}

        {/* Floating Copilot Icon when Copilot is closed */}
        {!isCopilotOpen && currentPage && currentSpace && (
          <button
            onClick={() => {
              setIsCopilotOpen(true);
              setIsHistoryOpen(false);
            }}
            className="ls-copilot-floating-icon"
            title="Mở Trợ lý Sáng tác AI (Copilot)"
          >
            <Sparkles size={16} />
            <span>AI Copilot</span>
          </button>
        )}
      </div>

      {/* ── 3. Right Sidebar: Revision History Drawer ── */}
      {isHistoryOpen && currentPage && (
        <RevisionHistoryPanel
          pageId={currentPage.id}
          spaceId={currentPage.space_id}
          currentRevision={currentPage.revision}
          onRollback={handleRollback}
          onClose={() => setIsHistoryOpen(false)}
        />
      )}

      {/* ── Resizer between Main Content & AI Copilot (1px ultra-thin) ── */}
      {isCopilotOpen && currentPage && currentSpace && (
        <div
          className={`ls-resizer-line ${isDraggingCopilot ? 'is-resizing' : ''}`}
          onMouseDown={handleCopilotMouseDown}
          title="Kéo chuột để thay đổi độ rộng AI Copilot"
        />
      )}

      {/* ── 4. Right Sidebar: Space Copilot Panel (AI Co-Authoring) ── */}
      {isCopilotOpen && currentPage && currentSpace && (
        <div
          className="ls-copilot-container"
          style={{
            width: `${copilotWidth}px`,
            maxWidth: '55vw',
            minWidth: '280px',
            height: '100%',
            background: 'var(--panel-bg, #ffffff)',
            display: 'flex',
            flexDirection: 'column',
            flexShrink: 0,
            zIndex: 10,
          }}
        >
          <SpaceCopilotPane
            spaceId={currentSpace.id}
            spaceName={currentSpace.name}
            pageId={currentPage.id}
            pageTitle={editTitle || currentPage.title}
            pageContent={editContent}
            onApplyContent={(newContent) => {
              setEditContent(newContent);
            }}
            onAppendContent={(contentToAppend) => {
              setEditContent((prev) => (prev.trim() ? `${prev.trim()}\n\n${contentToAppend}` : contentToAppend));
            }}
            onClose={() => setIsCopilotOpen(false)}
          />
        </div>
      )}

      {/* ── 5. Modals ── */}
      <CreateSpaceModal
        isOpen={isCreateSpaceOpen}
        onClose={() => setIsCreateSpaceOpen(false)}
        onSpaceCreated={(newSpace) => {
          loadSpaces();
          setSelectedSpaceId(newSpace.id);
        }}
      />

      <CreatePageModal
        isOpen={isCreatePageOpen}
        onClose={() => setIsCreatePageOpen(false)}
        spaceId={targetSpaceForNewPage || selectedSpaceId}
        spaceName={spaces.find((sp) => sp.id === (targetSpaceForNewPage || selectedSpaceId))?.name || 'Space'}
        onPageCreated={(newPage) => {
          loadSpaces();
          setSelectedPageId(newPage.id);
          setCurrentPage(newPage);
        }}
      />

      <ExportPublicationModal
        isOpen={isExportOpen}
        onClose={() => setIsExportOpen(false)}
        space={currentSpace}
        pages={currentSpacePages}
      />
    </div>
  );
}
