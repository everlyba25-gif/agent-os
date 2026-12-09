import React from 'react';
import { AgentTab, TAB_ICONS, TAB_LABELS } from '../../lib/agents-types';
import ProfileTab from './ProfileTab';
import PersonaTab from './PersonaTab';
import MemoryTab from './MemoryTab';
import AdvancedTab from './AdvancedTab';

interface ProfileModalProps {
  name: string;
  editingProfile: boolean;
  activeTab: AgentTab;
  onTabChange: (tab: AgentTab) => void;
  // profile tab
  provider: string;
  model: string;
  baseUrl: string;
  apiKey: string;
  selectedColor: string;
  llmTimeout: number;
  defaultLlm: Record<string, any> | null;
  onNameChange: (v: string) => void;
  onProviderChange: (v: string) => void;
  onModelChange: (v: string) => void;
  onBaseUrlChange: (v: string) => void;
  onApiKeyChange: (v: string) => void;
  onColorChange: (v: string) => void;
  onLlmTimeoutChange: (v: number) => void;
  // persona tab
  soulContent: string;
  originalSoulContent?: string;
  onSoulChange: (v: string) => void;
  onPersonaReset: () => void;
  onPersonaRevert?: () => void;
  // memory tab
  memories: Record<string, string>;
  loadingMemories: boolean;
  showAddMemoryForm: boolean;
  newMemoryKey: string;
  newMemoryValue: string;
  onToggleAddMemory: () => void;
  onMemoryKeyChange: (v: string) => void;
  onMemoryValueChange: (v: string) => void;
  onMemorySubmit: (e: React.FormEvent) => void;
  onMemoryCancel: () => void;
  // advanced tab
  maxIterations: number | '';
  autoResume: string;
  maxAutoResumes: number | '';
  onMaxIterationsChange: (v: number | '') => void;
  onAutoResumeChange: (v: string) => void;
  onMaxAutoResumesChange: (v: number | '') => void;
  onDelete: () => void;
  // footer
  onClose: () => void;
  onSave: () => void;
}

const TABS: AgentTab[] = ['profile', 'persona', 'memory', 'advanced'];
const isDefaultProvider = (provider: string) => provider === 'Default (Models Manager)';

export default function ProfileModal(props: ProfileModalProps) {
  const {
    name,
    editingProfile,
    activeTab,
    onTabChange,
    provider,
    model,
    baseUrl,
    apiKey,
    selectedColor,
    llmTimeout,
    defaultLlm,
    onNameChange,
    onProviderChange,
    onModelChange,
    onBaseUrlChange,
    onApiKeyChange,
    onColorChange,
    onLlmTimeoutChange,
    soulContent,
    onSoulChange,
    onPersonaReset,
    memories,
    loadingMemories,
    showAddMemoryForm,
    newMemoryKey,
    newMemoryValue,
    onToggleAddMemory,
    onMemoryKeyChange,
    onMemoryValueChange,
    onMemorySubmit,
    onMemoryCancel,
    maxIterations,
    autoResume,
    maxAutoResumes,
    onMaxIterationsChange,
    onAutoResumeChange,
    onMaxAutoResumesChange,
    onDelete,
    onClose,
    onSave,
  } = props;

  return (
    <div style={{
      position: 'fixed',
      top: 0, left: 0, right: 0, bottom: 0,
      background: 'rgba(0,0,0,0.7)',
      backdropFilter: 'var(--glass-blur)',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      zIndex: 2000,
    }}>
      <div style={{
        background: 'var(--panel-bg)',
        border: '1px solid var(--border-color)',
        borderRadius: '16px',
        width: '900px',
        height: '620px',
        display: 'flex',
        flexDirection: 'column',
        boxShadow: '0 24px 64px rgba(0,0,0,0.5)',
        overflow: 'hidden',
        fontFamily: "'Inter', sans-serif",
        color: 'var(--text-primary)',
      }}>
        {/* Header */}
        <div style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          padding: '16px 24px',
          borderBottom: '1px solid var(--border-color)',
          background: 'var(--header-bg)',
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <div style={{
              width: '32px', height: '32px', borderRadius: '50%',
              background: selectedColor, color: '#fff',
              display: 'flex', alignItems: 'center', justifyContent: 'center',
              fontWeight: 700, fontSize: '0.9rem',
            }}>
              {(name || 'C').charAt(0).toUpperCase()}
            </div>
            <span style={{ fontWeight: 700, fontSize: '1.1rem', color: 'var(--text-primary)' }}>
              {name || 'new-profile'}
            </span>
          </div>
          <button
            onClick={onClose}
            style={{
              background: 'transparent', border: 'none', color: 'var(--text-secondary)',
              cursor: 'pointer', fontSize: '1.25rem',
              display: 'flex', alignItems: 'center', justifyContent: 'center',
            }}
          >
            ✕
          </button>
        </div>

        {/* Content Area (Sidebar + Main Panel) */}
        <div style={{ display: 'flex', flex: 1, overflow: 'hidden' }}>
          {/* Left Sidebar */}
          <div style={{
            width: '220px',
            borderRight: '1px solid var(--border-color)',
            padding: '16px 8px',
            display: 'flex',
            flexDirection: 'column',
            gap: '4px',
            background: 'var(--header-bg)',
          }}>
            {TABS.map((t) => {
              const isTabActive = activeTab === t;
              return (
                <button
                  key={t}
                  onClick={() => onTabChange(t)}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '12px',
                    padding: '10px 12px',
                    borderRadius: '6px',
                    border: 'none',
                    background: isTabActive ? 'var(--input-bg)' : 'transparent',
                    color: isTabActive ? 'var(--text-primary)' : 'var(--text-secondary)',
                    fontWeight: isTabActive ? 600 : 500,
                    cursor: 'pointer',
                    textAlign: 'left',
                    width: '100%',
                    transition: 'all 0.2s',
                  }}
                  onMouseEnter={(e) => {
                    if (!isTabActive) e.currentTarget.style.background = 'rgba(255,255,255,0.03)';
                  }}
                  onMouseLeave={(e) => {
                    if (!isTabActive) e.currentTarget.style.background = 'transparent';
                  }}
                >
                  {TAB_ICONS[t]}
                  {TAB_LABELS[t]}
                </button>
              );
            })}
          </div>

          {/* Main Panel Content */}
          <div style={{ flex: 1, padding: '24px 32px', overflowY: 'auto', background: 'var(--panel-bg)' }}>
            {activeTab === 'profile' && (
              <ProfileTab
                name={name}
                editingProfile={editingProfile}
                provider={provider}
                model={model}
                baseUrl={baseUrl}
                apiKey={apiKey}
                selectedColor={selectedColor}
                llmTimeout={llmTimeout}
                defaultLlm={defaultLlm}
                isDefaultProvider={isDefaultProvider(provider)}
                onNameChange={onNameChange}
                onProviderChange={onProviderChange}
                onModelChange={onModelChange}
                onBaseUrlChange={onBaseUrlChange}
                onApiKeyChange={onApiKeyChange}
                onColorChange={onColorChange}
                onLlmTimeoutChange={onLlmTimeoutChange}
              />
            )}

            {activeTab === 'persona' && (
              <PersonaTab
                soulContent={soulContent}
                originalSoulContent={props.originalSoulContent}
                agentName={name}
                onSoulChange={onSoulChange}
                onReset={onPersonaReset}
                onRevert={props.onPersonaRevert}
              />
            )}

            {activeTab === 'memory' && (
              <MemoryTab
                memories={memories}
                loading={loadingMemories}
                showAddForm={showAddMemoryForm}
                newKey={newMemoryKey}
                newValue={newMemoryValue}
                onToggleAddForm={onToggleAddMemory}
                onKeyChange={onMemoryKeyChange}
                onValueChange={onMemoryValueChange}
                onSubmit={onMemorySubmit}
                onCancel={onMemoryCancel}
              />
            )}

            {activeTab === 'advanced' && (
              <AdvancedTab
                maxIterations={maxIterations}
                autoResume={autoResume}
                maxAutoResumes={maxAutoResumes}
                onMaxIterationsChange={onMaxIterationsChange}
                onAutoResumeChange={onAutoResumeChange}
                onMaxAutoResumesChange={onMaxAutoResumesChange}
                onDelete={onDelete}
              />
            )}
          </div>
        </div>

        {/* Footer */}
        <div style={{
          display: 'flex',
          justifyContent: 'flex-end',
          padding: '16px 24px',
          borderTop: '1px solid var(--border-color)',
          background: 'var(--header-bg)',
          gap: '12px',
        }}>
          <button
            onClick={onSave}
            style={{
              background: 'var(--accent-color)',
              color: '#fff',
              border: 'none',
              borderRadius: '6px',
              padding: '8px 24px',
              fontWeight: 600,
              cursor: 'pointer',
              fontSize: '0.9rem',
            }}
          >
            Done
          </button>
        </div>
      </div>
    </div>
  );
}
