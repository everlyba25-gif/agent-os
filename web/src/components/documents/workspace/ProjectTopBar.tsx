"use client";

import React, { useState, useRef, useEffect } from 'react';
import {
  ArrowLeft,
  ChevronDown,
  Bot,
  BookOpen,
  Plus,
  History,
  Check,
  Folder
} from 'lucide-react';
import { ProjectItem } from '../types';

export type WorkspaceTab = 'assistant' | 'smartnotes';

interface ProjectTopBarProps {
  currentProject: ProjectItem;
  allProjects: ProjectItem[];
  onBack: () => void;
  onSwitchProject: (project: ProjectItem) => void;
  workspaceTab: WorkspaceTab;
  onTabChange: (tab: WorkspaceTab) => void;
  onNewSession?: () => void;
  onToggleHistory?: () => void;
  isHistoryOpen?: boolean;
}

export default function ProjectTopBar({
  currentProject,
  allProjects,
  onBack,
  onSwitchProject,
  workspaceTab,
  onTabChange,
  onNewSession,
  onToggleHistory,
  isHistoryOpen = false
}: ProjectTopBarProps) {
  const [isProjectDropdownOpen, setIsProjectDropdownOpen] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    function handleClickOutside(e: MouseEvent) {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target as Node)) {
        setIsProjectDropdownOpen(false);
      }
    }
    if (isProjectDropdownOpen) {
      document.addEventListener('mousedown', handleClickOutside);
    }
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
    };
  }, [isProjectDropdownOpen]);

  return (
    <header
      data-testid="project-topbar"
      style={{
        height: '48px',
        background: '#ffffff',
        borderBottom: '1px solid #e2e8f0',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: '0 16px',
        boxSizing: 'border-box',
        flexShrink: 0,
        zIndex: 20
      }}
    >
      {/* Left: Back button & Project Breadcrumb Switcher */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', minWidth: 0 }}>
        <button
          type="button"
          onClick={onBack}
          title="Quay lại danh sách dự án"
          style={{
            width: '32px',
            height: '32px',
            borderRadius: '8px',
            border: '1px solid #e2e8f0',
            background: '#ffffff',
            color: '#334155',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            cursor: 'pointer',
            flexShrink: 0
          }}
          onMouseEnter={(e) => { e.currentTarget.style.background = '#f8fafc'; }}
          onMouseLeave={(e) => { e.currentTarget.style.background = '#ffffff'; }}
        >
          <ArrowLeft size={16} />
        </button>

        <span style={{ fontSize: '0.85rem', color: '#64748b', fontWeight: 500, whiteSpace: 'nowrap' }}>
          Tài liệu & Tri thức
        </span>
        <span style={{ color: '#cbd5e1', fontSize: '0.9rem' }}>/</span>

        {/* Project Selector Dropdown */}
        <div ref={dropdownRef} style={{ position: 'relative', minWidth: 0 }}>
          <button
            type="button"
            onClick={() => setIsProjectDropdownOpen(!isProjectDropdownOpen)}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              padding: '4px 10px',
              borderRadius: '8px',
              border: '1px solid #e2e8f0',
              background: '#f8fafc',
              color: '#0f172a',
              fontSize: '0.88rem',
              fontWeight: 600,
              cursor: 'pointer',
              maxWidth: '280px',
              boxSizing: 'border-box'
            }}
          >
            <span style={{ fontSize: '1.05rem', lineHeight: 1 }}>
              {currentProject.icon || '📁'}
            </span>
            <span
              style={{
                whiteSpace: 'nowrap',
                overflow: 'hidden',
                textOverflow: 'ellipsis'
              }}
            >
              {currentProject.name}
            </span>
            <ChevronDown
              size={14}
              style={{
                color: '#64748b',
                transform: isProjectDropdownOpen ? 'rotate(180deg)' : 'none',
                transition: 'transform 0.2s ease',
                flexShrink: 0
              }}
            />
          </button>

          {/* Dropdown list of projects */}
          {isProjectDropdownOpen && (
            <div
              style={{
                position: 'absolute',
                top: '38px',
                left: 0,
                width: '260px',
                maxHeight: '320px',
                overflowY: 'auto',
                background: '#ffffff',
                border: '1px solid #e2e8f0',
                borderRadius: '12px',
                boxShadow: '0 10px 25px rgba(0,0,0,0.1)',
                padding: '6px',
                zIndex: 60,
                display: 'flex',
                flexDirection: 'column',
                gap: '2px'
              }}
            >
              <div style={{ padding: '6px 8px', fontSize: '0.72rem', fontWeight: 700, color: '#64748b', textTransform: 'uppercase' }}>
                Chuyển nhanh dự án
              </div>
              {allProjects.map((p) => {
                const isCurrent = p.id === currentProject.id;
                return (
                  <button
                    key={p.id}
                    type="button"
                    onClick={() => {
                      setIsProjectDropdownOpen(false);
                      onSwitchProject(p);
                    }}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      padding: '8px 10px',
                      borderRadius: '8px',
                      border: 'none',
                      background: isCurrent ? '#eff6ff' : 'transparent',
                      color: isCurrent ? '#2563eb' : '#334155',
                      fontSize: '0.84rem',
                      fontWeight: isCurrent ? 600 : 500,
                      cursor: 'pointer',
                      textAlign: 'left',
                      width: '100%'
                    }}
                    onMouseEnter={(e) => {
                      if (!isCurrent) e.currentTarget.style.background = '#f8fafc';
                    }}
                    onMouseLeave={(e) => {
                      if (!isCurrent) e.currentTarget.style.background = 'transparent';
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px', minWidth: 0 }}>
                      <span>{p.icon || '📁'}</span>
                      <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                        {p.name}
                      </span>
                    </div>
                    {isCurrent && <Check size={14} color="#2563eb" />}
                  </button>
                );
              })}
            </div>
          )}
        </div>
      </div>

      {/* Right: Workspace Tab Switcher & Quick Actions */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
        {/* Tab Toggle: Assistant vs SmartNotes Studio */}
        <div
          style={{
            display: 'flex',
            background: '#f1f5f9',
            padding: '3px',
            borderRadius: '9px',
            gap: '2px'
          }}
        >
          <button
            type="button"
            onClick={() => onTabChange('assistant')}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              padding: '5px 12px',
              borderRadius: '7px',
              border: 'none',
              background: workspaceTab === 'assistant' ? '#2563eb' : 'transparent',
              color: workspaceTab === 'assistant' ? '#ffffff' : '#64748b',
              fontSize: '0.82rem',
              fontWeight: 600,
              cursor: 'pointer',
              boxShadow: workspaceTab === 'assistant' ? '0 1px 3px rgba(37,99,235,0.25)' : 'none',
              transition: 'all 0.15s ease'
            }}
          >
            <Bot size={14} />
            <span>Trợ lý</span>
          </button>

          <button
            type="button"
            onClick={() => onTabChange('smartnotes')}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              padding: '5px 12px',
              borderRadius: '7px',
              border: 'none',
              background: workspaceTab === 'smartnotes' ? '#ffffff' : 'transparent',
              color: workspaceTab === 'smartnotes' ? '#0f172a' : '#64748b',
              fontSize: '0.82rem',
              fontWeight: 600,
              cursor: 'pointer',
              boxShadow: workspaceTab === 'smartnotes' ? '0 1px 3px rgba(0,0,0,0.06)' : 'none',
              transition: 'all 0.15s ease'
            }}
          >
            <BookOpen size={14} />
            <span>SmartNotes Studio</span>
          </button>
        </div>

        {/* History Button */}
        {onToggleHistory && (
          <button
            type="button"
            onClick={onToggleHistory}
            title="Lịch sử phiên trò chuyện"
            style={{
              width: '32px',
              height: '32px',
              borderRadius: '8px',
              border: '1px solid #e2e8f0',
              background: isHistoryOpen ? '#f1f5f9' : '#ffffff',
              color: '#475569',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              cursor: 'pointer'
            }}
          >
            <History size={15} />
          </button>
        )}

        {/* New Session Button */}
        {onNewSession && (
          <button
            type="button"
            onClick={onNewSession}
            title="Hội thoại mới"
            style={{
              width: '32px',
              height: '32px',
              borderRadius: '8px',
              border: '1px solid #e2e8f0',
              background: '#ffffff',
              color: '#2563eb',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              cursor: 'pointer'
            }}
            onMouseEnter={(e) => { e.currentTarget.style.background = '#eff6ff'; }}
            onMouseLeave={(e) => { e.currentTarget.style.background = '#ffffff'; }}
          >
            <Plus size={16} strokeWidth={2.5} />
          </button>
        )}
      </div>
    </header>
  );
}
