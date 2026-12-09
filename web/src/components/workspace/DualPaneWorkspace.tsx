'use client';

import React, { useRef, useEffect, useState } from 'react';
import { useCanvas } from '../../context/CanvasContext';
import PaneSplitter from './PaneSplitter';
import CanvasPane from './CanvasPane';
import Chat from '../Chat';
import { MessageSquare, FileText } from 'lucide-react';

export interface DualPaneWorkspaceProps {
  sessionId: string;
  setSessionId?: (id: string) => void;
  sessions?: any[];
  loadSessions?: (profileName?: string) => Promise<void>;
  handleNewChat?: () => void;
  activeProfileName: string;
  onActivateProfile?: (profileName: string) => void;
  onOpenManageProfiles?: () => void;
  isSidebarCollapsed?: boolean;
}

export default function DualPaneWorkspace({
  sessionId,
  setSessionId,
  sessions,
  loadSessions,
  handleNewChat,
  activeProfileName,
  onActivateProfile,
  onOpenManageProfiles,
  isSidebarCollapsed = false
}: DualPaneWorkspaceProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const {
    mode,
    splitRatio,
    setSplitRatio,
    openDocument,
    openReview,
    isExpandedFullscreen
  } = useCanvas();

  // Mobile viewport tab toggle state
  const [mobileActiveTab, setMobileActiveTab] = useState<'chat' | 'canvas'>('chat');
  const [isMobile, setIsMobile] = useState<boolean>(false);

  useEffect(() => {
    const checkMobile = () => {
      setIsMobile(window.innerWidth < 1024);
    };
    checkMobile();
    window.addEventListener('resize', checkMobile);
    return () => window.removeEventListener('resize', checkMobile);
  }, []);

  const isCanvasOpen = mode !== 'closed';

  return (
    <div
      ref={containerRef}
      data-testid="dual-pane-workspace-container"
      style={{
        display: 'flex',
        flexDirection: 'column',
        height: '100%',
        width: '100%',
        overflow: 'hidden',
        position: 'relative'
      }}
      className="dual-pane-workspace"
    >
      {/* Mobile Tab Toggle Bar (visible only when canvas is open on mobile screens < 1024px) */}
      {isMobile && isCanvasOpen && (
        <div
          style={{
            display: 'flex',
            borderBottom: '1px solid var(--border-color, #d0d7de)',
            background: 'var(--bg-secondary, #f6f8fa)',
            padding: '4px 8px',
            gap: '8px',
            zIndex: 30
          }}
        >
          <button
            onClick={() => setMobileActiveTab('chat')}
            style={{
              flex: 1,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              gap: '6px',
              padding: '6px 12px',
              borderRadius: '6px',
              border: 'none',
              background: mobileActiveTab === 'chat' ? 'var(--bg-primary, #ffffff)' : 'transparent',
              color: mobileActiveTab === 'chat' ? 'var(--primary-color, #0969da)' : 'var(--text-secondary, #57606a)',
              fontWeight: mobileActiveTab === 'chat' ? 600 : 400,
              fontSize: '0.84rem',
              boxShadow: mobileActiveTab === 'chat' ? '0 1px 3px rgba(0,0,0,0.08)' : 'none',
              cursor: 'pointer'
            }}
          >
            <MessageSquare size={14} /> Trò chuyện
          </button>
          <button
            onClick={() => setMobileActiveTab('canvas')}
            style={{
              flex: 1,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              gap: '6px',
              padding: '6px 12px',
              borderRadius: '6px',
              border: 'none',
              background: mobileActiveTab === 'canvas' ? 'var(--bg-primary, #ffffff)' : 'transparent',
              color: mobileActiveTab === 'canvas' ? 'var(--primary-color, #0969da)' : 'var(--text-secondary, #57606a)',
              fontWeight: mobileActiveTab === 'canvas' ? 600 : 400,
              fontSize: '0.84rem',
              boxShadow: mobileActiveTab === 'canvas' ? '0 1px 3px rgba(0,0,0,0.08)' : 'none',
              cursor: 'pointer'
            }}
          >
            <FileText size={14} /> Living Canvas
          </button>
        </div>
      )}

      {/* Main Workspace Body */}
      <div
        style={{
          display: 'flex',
          flex: 1,
          height: '100%',
          width: '100%',
          overflow: 'hidden',
          position: 'relative'
        }}
      >
        {/* Left Pane: Chat Stream */}
        <div
          data-testid="chat-pane-wrapper"
          style={{
            width: isMobile
              ? mobileActiveTab === 'chat'
                ? '100%'
                : '0%'
              : isCanvasOpen
              ? `${splitRatio}%`
              : '100%',
            display: isMobile && isCanvasOpen && mobileActiveTab !== 'chat' ? 'none' : 'flex',
            flexDirection: 'column',
            height: '100%',
            minWidth: isMobile ? '100%' : isCanvasOpen ? '320px' : 'auto',
            overflow: 'hidden'
          }}
        >
          <Chat
            sessionId={sessionId}
            setSessionId={setSessionId}
            sessions={sessions}
            loadSessions={loadSessions}
            handleNewChat={handleNewChat}
            activeProfileName={activeProfileName}
            onActivateProfile={onActivateProfile}
            onOpenManageProfiles={onOpenManageProfiles}
            isSidebarCollapsed={isSidebarCollapsed}
          />
        </div>

        {/* Resizable Divider (Desktop only when canvas is open) */}
        {!isMobile && isCanvasOpen && !isExpandedFullscreen && (
          <PaneSplitter
            splitRatio={splitRatio}
            onResize={setSplitRatio}
            onReset={() => setSplitRatio(50)}
            containerRef={containerRef}
          />
        )}

        {/* Right Pane: Living Canvas */}
        {isCanvasOpen && (
          <div
            data-testid="canvas-pane-wrapper"
            style={{
              width: isMobile
                ? mobileActiveTab === 'canvas'
                  ? '100%'
                  : '0%'
                : `${100 - splitRatio}%`,
              display: isMobile && mobileActiveTab !== 'canvas' ? 'none' : 'flex',
              flexDirection: 'column',
              height: '100%',
              minWidth: isMobile ? '100%' : '320px',
              overflow: 'hidden'
            }}
          >
            <CanvasPane />
          </div>
        )}
      </div>
    </div>
  );
}
