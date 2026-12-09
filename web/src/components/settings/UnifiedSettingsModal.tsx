"use client";

import React, { useState, useEffect } from 'react';
import { 
  X, 
  Sliders, 
  Users,
  Bot, 
  Sparkles, 
  Plug, 
  MessageSquare, 
  Lock, 
  Activity, 
  User 
} from 'lucide-react';
import SettingsGeneral from './SettingsGeneral';
import WorkforceStudio from '@/components/workforce/WorkforceStudio';
import ModelsManager from '@/components/ModelsManager';
import SkillsManager from '@/components/SkillsManager';
import McpManager from '@/components/McpManager';
import ChannelsManager from '@/components/ChannelsManager';
import EnvManager from '@/components/EnvManager';
import SystemMonitor from '@/components/SystemMonitor';
import UserProfile from '@/components/UserProfile';

export type SettingsTabId = 'general' | 'agents' | 'models' | 'skills' | 'mcp' | 'channels' | 'env' | 'system' | 'profile';

export interface UnifiedSettingsModalProps {
  isOpen: boolean;
  onClose: () => void;
  initialTab?: SettingsTabId;
  theme: 'light' | 'dark';
  onToggleTheme: () => void;
  systemdActive: boolean;
  onToggleSystemd: () => void;
  emailSettings: Record<string, string>;
  setEmailSettings: React.Dispatch<React.SetStateAction<Record<string, string>>>;
  emailLoading: boolean;
  onSaveEmailSettings: () => Promise<void>;
  onActivateProfile?: (name: string) => void;
  onNavigateToChat?: () => void;
}

interface TabItem {
  id: SettingsTabId;
  label: string;
  icon: React.ReactNode;
}

export default function UnifiedSettingsModal({
  isOpen,
  onClose,
  initialTab = 'general',
  theme,
  onToggleTheme,
  systemdActive,
  onToggleSystemd,
  emailSettings,
  setEmailSettings,
  emailLoading,
  onSaveEmailSettings,
  onActivateProfile,
  onNavigateToChat,
}: UnifiedSettingsModalProps) {
  const [activeTab, setActiveTab] = useState<SettingsTabId>(initialTab);

  useEffect(() => {
    if (initialTab) {
      setActiveTab(initialTab);
    }
  }, [initialTab]);

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && isOpen) {
        onClose();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  const tabs: TabItem[] = [
    { id: 'general', label: 'General & Email', icon: <Sliders size={18} /> },
    { id: 'agents', label: 'Đội ngũ Tác nhân', icon: <Users size={18} /> },
    { id: 'models', label: 'AI Models', icon: <Bot size={18} /> },
    { id: 'skills', label: 'Skills & Plugins', icon: <Sparkles size={18} /> },
    { id: 'mcp', label: 'MCP Servers', icon: <Plug size={18} /> },
    { id: 'channels', label: 'Channels', icon: <MessageSquare size={18} /> },
    { id: 'env', label: 'Environment (.env)', icon: <Lock size={18} /> },
    { id: 'system', label: 'System Monitor', icon: <Activity size={18} /> },
    { id: 'profile', label: 'User Profile', icon: <User size={18} /> },
  ];

  return (
    <div className="unified-settings-overlay" onClick={onClose}>
      <div 
        className="unified-settings-dialog" 
        onClick={(e) => e.stopPropagation()}
        style={{ display: 'flex', flexDirection: 'column' }}
      >
        {/* Top Header */}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          padding: '16px 24px',
          borderBottom: '1px solid var(--border-color)',
          background: 'var(--header-bg, #f6f8fa)',
          flexShrink: 0
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <div style={{
              width: '28px',
              height: '28px',
              borderRadius: '6px',
              background: 'var(--hover-bg)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              color: 'var(--accent-color)'
            }}>
              <Sliders size={16} />
            </div>
            <h2 style={{ fontSize: '1.1rem', fontWeight: 700, margin: 0, color: 'var(--text-primary)' }}>
              Cài đặt hệ thống (Settings)
            </h2>
          </div>
          <button
            onClick={onClose}
            aria-label="Đóng"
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
              transition: 'background 0.15s ease'
            }}
            onMouseEnter={(e) => e.currentTarget.style.background = 'var(--hover-bg)'}
            onMouseLeave={(e) => e.currentTarget.style.background = 'transparent'}
          >
            <X size={20} />
          </button>
        </div>

        {/* Modal Body: Left Tab List + Right Content */}
        <div style={{ display: 'flex', flex: 1, minHeight: 0, overflow: 'hidden' }}>
          {/* Left Vertical Tabs */}
          <div style={{
            width: '220px',
            borderRight: '1px solid var(--border-color)',
            background: 'var(--sidebar-bg, #f9fafb)',
            padding: '12px 8px',
            display: 'flex',
            flexDirection: 'column',
            gap: '4px',
            flexShrink: 0,
            overflowY: 'auto'
          }}>
            {tabs.map((tab) => {
              const isActive = activeTab === tab.id;
              return (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '10px',
                    padding: '9px 12px',
                    borderRadius: '8px',
                    border: 'none',
                    background: isActive ? 'var(--active-bg, #f0f4f9)' : 'transparent',
                    color: isActive ? 'var(--accent-color)' : 'var(--text-secondary)',
                    fontWeight: isActive ? 600 : 500,
                    fontSize: '0.88rem',
                    cursor: 'pointer',
                    textAlign: 'left',
                    transition: 'all 0.15s ease',
                    width: '100%'
                  }}
                  onMouseEnter={(e) => {
                    if (!isActive) e.currentTarget.style.background = 'var(--hover-bg)';
                  }}
                  onMouseLeave={(e) => {
                    if (!isActive) e.currentTarget.style.background = 'transparent';
                  }}
                >
                  <span style={{ display: 'flex', alignItems: 'center' }}>
                    {tab.icon}
                  </span>
                  <span>{tab.label}</span>
                </button>
              );
            })}
          </div>

          {/* Right Scrollable Content Pane */}
          <div style={{
            flex: 1,
            overflowY: 'auto',
            padding: activeTab === 'agents' ? '0' : '24px',
            background: 'var(--panel-bg)'
          }}>
            {activeTab === 'general' && (
              <SettingsGeneral
                emailSettings={emailSettings}
                setEmailSettings={setEmailSettings}
                emailLoading={emailLoading}
                onSaveEmailSettings={onSaveEmailSettings}
                systemdActive={systemdActive}
                onToggleSystemd={onToggleSystemd}
                theme={theme}
                onToggleTheme={onToggleTheme}
              />
            )}
            {activeTab === 'agents' && (
              <div style={{ height: '100%', minHeight: '560px', display: 'flex', flexDirection: 'column' }}>
                <WorkforceStudio
                  onActivateProfile={onActivateProfile}
                  onNavigateToChat={() => {
                    onClose();
                    if (onNavigateToChat) onNavigateToChat();
                  }}
                />
              </div>
            )}
            {activeTab === 'models' && <ModelsManager />}
            {activeTab === 'skills' && <SkillsManager />}
            {activeTab === 'mcp' && <McpManager />}
            {activeTab === 'channels' && <ChannelsManager />}
            {activeTab === 'env' && <EnvManager />}
            {activeTab === 'system' && <SystemMonitor />}
            {activeTab === 'profile' && <UserProfile />}
          </div>
        </div>
      </div>
    </div>
  );
}
