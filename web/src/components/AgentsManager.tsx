'use client';

import React, { useState, useEffect } from 'react';
import { getApiUrl } from '../utils/api';
import { useAppModal } from './AppModalProvider';

import {
  Profile,
  AgentTab,
  DEFAULT_PERSONA_TEMPLATE,
} from '../lib/agents-types';

import ProfileCard from './agents/ProfileCard';
import ProfileModal from './agents/ProfileModal';

interface AgentsManagerProps {
  onActivateProfile: (name: string) => void;
  onNavigateToChat: () => void;
}

export default function AgentsManager({ onActivateProfile, onNavigateToChat }: AgentsManagerProps) {
  const { showAlert, showConfirm } = useAppModal();

  const [profiles, setProfiles] = useState<Profile[]>([]);
  const [loading, setLoading] = useState(true);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [editingProfile, setEditingProfile] = useState<Profile | null>(null);

  // Tab State
  const [activeTab, setActiveTab] = useState<AgentTab>('profile');

  // Form states
  const [name, setName] = useState('');
  const [provider, setProvider] = useState('Default (Models Manager)');
  const [model, setModel] = useState('openrouter/owl-alpha');
  const [soulContent, setSoulContent] = useState('');
  const [originalSoulContent, setOriginalSoulContent] = useState('');
  const [gatewayStatus, setGatewayStatus] = useState('off');
  const [selectedColor, setSelectedColor] = useState('#388bfd');
  const [apiKey, setApiKey] = useState('');
  const [baseUrl, setBaseUrl] = useState('');
  const [llmTimeout, setLlmTimeout] = useState(15);
  const [maxIterations, setMaxIterations] = useState<number | ''>('');
  const [autoResume, setAutoResume] = useState<string>('default');
  const [maxAutoResumes, setMaxAutoResumes] = useState<number | ''>('');

  // Skills Count & Memories State
  const [skillsCount, setSkillsCount] = useState(79); // Default fallback
  const [memories, setMemories] = useState<Record<string, string>>({});
  const [newMemoryKey, setNewMemoryKey] = useState('');
  const [newMemoryValue, setNewMemoryValue] = useState('');
  const [showAddMemoryForm, setShowAddMemoryForm] = useState(false);
  const [loadingMemories, setLoadingMemories] = useState(false);

  const [systemEnv, setSystemEnv] = useState<Record<string, string>>({});
  const [defaultLlm, setDefaultLlm] = useState<Record<string, any> | null>(null);

  useEffect(() => {
    fetchProfiles();
    fetchInstalledSkills();
    fetchSystemEnv();
    fetchDefaultLlm();
  }, []);

  const fetchSystemEnv = async () => {
    try {
      const res = await fetch(getApiUrl('/settings/env'));
      if (res.ok) {
        const json = await res.json();
        setSystemEnv(json.env || {});
      }
    } catch (e) {
      console.error(e);
    }
  };

  const fetchDefaultLlm = async () => {
    try {
      const res = await fetch(getApiUrl('/settings/default-llm'));
      if (res.ok) {
        const json = await res.json();
        setDefaultLlm(json);
      }
    } catch (e) {
      console.error('Error fetching default LLM config:', e);
    }
  };

  const fetchProfiles = async () => {
    try {
      const res = await fetch(getApiUrl('/api/profiles'));
      if (res.ok) {
        const json = await res.json();
        setProfiles(json.profiles || []);
      }
    } catch (e) {
      console.error('Lỗi khi lấy danh sách profiles:', e);
    } finally {
      setLoading(false);
    }
  };

  const fetchInstalledSkills = async () => {
    try {
      const res = await fetch(getApiUrl('/skills/installed'));
      if (res.ok) {
        const data = await res.json();
        setSkillsCount((data.skills || []).length);
      }
    } catch (err) {
      console.error(err);
    }
  };

  const fetchMemories = async (profileName: string) => {
    setLoadingMemories(true);
    try {
      const res = await fetch(getApiUrl(`/settings/profile?user_id=${profileName}`));
      if (res.ok) {
        const json = await res.json();
        setMemories(json.profile || {});
      }
    } catch (e) {
      console.error(e);
    } finally {
      setLoadingMemories(false);
    }
  };

  const handleOpenAddModal = () => {
    setEditingProfile(null);
    setName('');
    setProvider('Default (Models Manager)');
    setModel('openrouter/owl-alpha');
    setSoulContent(DEFAULT_PERSONA_TEMPLATE);
    setOriginalSoulContent(DEFAULT_PERSONA_TEMPLATE);
    setGatewayStatus('off');
    setSelectedColor('#388bfd');
    setApiKey('');
    setBaseUrl('');
    setLlmTimeout(15);
    setMaxIterations('');
    setAutoResume('default');
    setMaxAutoResumes('');
    setActiveTab('profile');
    setMemories({});
    setIsModalOpen(true);
    fetchDefaultLlm();
  };

  const handleOpenEditModal = (profile: Profile) => {
    setEditingProfile(profile);
    setName(profile.name);
    setProvider(profile.provider);
    setModel(profile.model);
    const initialSoul = profile.soul_content || DEFAULT_PERSONA_TEMPLATE;
    setSoulContent(initialSoul);
    setOriginalSoulContent(initialSoul);
    setGatewayStatus(profile.gateway_status || 'off');
    setSelectedColor(profile.color || '#388bfd');
    setApiKey(profile.api_key || '');
    setBaseUrl(profile.base_url || '');
    setLlmTimeout(profile.llm_timeout || 15);
    setMaxIterations(profile.max_iterations ?? '');
    setAutoResume(profile.auto_resume === true ? 'true' : profile.auto_resume === false ? 'false' : 'default');
    setMaxAutoResumes(profile.max_auto_resumes ?? '');
    setActiveTab('profile');
    setIsModalOpen(true);
    fetchMemories(profile.name);
    fetchDefaultLlm();
  };

  const handleSave = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!name.trim()) return;

    const payload = {
      provider,
      model,
      soul_content: soulContent,
      gateway_status: gatewayStatus,
      color: selectedColor,
      api_key: apiKey,
      base_url: baseUrl,
      llm_timeout: llmTimeout,
      max_iterations: maxIterations === '' ? null : Number(maxIterations),
      auto_resume: autoResume === 'true' ? true : autoResume === 'false' ? false : null,
      max_auto_resumes: maxAutoResumes === '' ? null : Number(maxAutoResumes),
    };

    try {
      if (editingProfile) {
        // Edit existing profile
        const res = await fetch(getApiUrl(`/api/profiles/${editingProfile.name}`), {
          method: 'PUT',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
        });
        if (res.ok) {
          setIsModalOpen(false);
          fetchProfiles();
          if (editingProfile.is_active === 1) {
            onActivateProfile(editingProfile.name);
          }
        } else {
          const data = await res.json();
          showAlert('Lỗi', data.detail || 'Lỗi khi cập nhật profile');
        }
      } else {
        // Create new profile
        const res = await fetch(getApiUrl('/api/profiles'), {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            name,
            ...payload,
          }),
        });
        if (res.ok) {
          setIsModalOpen(false);
          fetchProfiles();
        } else {
          const data = await res.json();
          showAlert('Lỗi', data.detail || 'Lỗi khi tạo profile');
        }
      }
    } catch (err) {
      console.error(err);
      showAlert('Lỗi', 'Đã xảy ra lỗi kết nối');
    }
  };

  const handleDelete = async (profileName: string) => {
    if (profileName === 'default') {
      showAlert('Thông báo', 'Không thể xóa profile mặc định.');
      return;
    }
    showConfirm(
      'Xác nhận xóa',
      `Bạn có chắc chắn muốn xóa Agent Profile "${profileName}" không?`,
      async () => {
        try {
          const res = await fetch(getApiUrl(`/api/profiles/${profileName}`), {
            method: 'DELETE',
          });
          if (res.ok) {
            setIsModalOpen(false);
            fetchProfiles();
            onActivateProfile('default');
          } else {
            const data = await res.json();
            showAlert('Lỗi', data.detail || 'Lỗi khi xóa profile');
          }
        } catch (err) {
          console.error(err);
          showAlert('Lỗi', 'Đã xảy ra lỗi kết nối');
        }
      }
    );
  };

  const handleActivate = async (profileName: string) => {
    try {
      const res = await fetch(getApiUrl(`/api/profiles/${profileName}/active`), {
        method: 'POST',
      });
      if (res.ok) {
        onActivateProfile(profileName);
        fetchProfiles();
        onNavigateToChat();
      }
    } catch (err) {
      console.error(err);
    }
  };

  const handleAddMemory = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newMemoryKey.trim() || !newMemoryValue.trim()) return;
    const targetUserId = editingProfile ? editingProfile.name : (name || 'default');
    try {
      const res = await fetch(getApiUrl('/settings/profile'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_id: targetUserId,
          key: newMemoryKey,
          value: newMemoryValue,
        }),
      });
      if (res.ok) {
        setNewMemoryKey('');
        setNewMemoryValue('');
        setShowAddMemoryForm(false);
        fetchMemories(targetUserId);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const handlePersonaReset = () => {
    showConfirm(
      'Xác nhận Reset Persona',
      'Bạn có chắc chắn muốn đặt lại Persona về mẫu mặc định không? Các thay đổi chưa lưu sẽ bị xóa.',
      () => {
        setSoulContent(DEFAULT_PERSONA_TEMPLATE);
      }
    );
  };

  const handlePersonaRevert = () => {
    setSoulContent(originalSoulContent);
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '20px', flex: 1, padding: '24px', overflowY: 'auto', height: '100%' }}>
      {/* Header section */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexShrink: 0 }}>
        <div>
          <h1 style={{ fontSize: '1.6rem', fontWeight: 800, color: 'var(--text-primary)', margin: 0 }}>Agents OS Profiles</h1>
          <p style={{ color: 'var(--text-secondary)', marginTop: '4px', fontSize: '0.9rem' }}>
            Mỗi profile là một không gian làm việc Agent OS riêng biệt với cấu hình, bộ nhớ và kỹ năng riêng.
          </p>
        </div>

        <button
          onClick={handleOpenAddModal}
          style={{
            background: 'var(--accent-color)',
            color: '#fff',
            border: 'none',
            borderRadius: '8px',
            padding: '8px 16px',
            fontWeight: 600,
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
            fontSize: '0.85rem'
          }}
        >
          + Thêm Agent
        </button>
      </div>

      {loading ? (
        <div style={{ color: 'var(--text-secondary)' }}>Đang tải danh sách Agents...</div>
      ) : (
        <div style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fill, minmax(320px, 1fr))',
          gap: '24px',
          width: '100%',
        }}>
          {profiles.map((profile) => (
            <ProfileCard
              key={profile.name}
              profile={profile}
              skillsCount={skillsCount}
              defaultLlm={defaultLlm}
              onEdit={handleOpenEditModal}
              onDelete={handleDelete}
              onActivate={handleActivate}
            />
          ))}
        </div>
      )}

      {isModalOpen && (
        <ProfileModal
          name={name}
          editingProfile={!!editingProfile}
          activeTab={activeTab}
          onTabChange={(t) => setActiveTab(t)}
          provider={provider}
          model={model}
          baseUrl={baseUrl}
          apiKey={apiKey}
          selectedColor={selectedColor}
          llmTimeout={llmTimeout}
          defaultLlm={defaultLlm}
          onNameChange={setName}
          onProviderChange={setProvider}
          onModelChange={setModel}
          onBaseUrlChange={setBaseUrl}
          onApiKeyChange={setApiKey}
          onColorChange={setSelectedColor}
          onLlmTimeoutChange={setLlmTimeout}
          soulContent={soulContent}
          originalSoulContent={originalSoulContent}
          onSoulChange={setSoulContent}
          onPersonaReset={handlePersonaReset}
          onPersonaRevert={handlePersonaRevert}
          memories={memories}
          loadingMemories={loadingMemories}
          showAddMemoryForm={showAddMemoryForm}
          newMemoryKey={newMemoryKey}
          newMemoryValue={newMemoryValue}
          onToggleAddMemory={() => setShowAddMemoryForm(!showAddMemoryForm)}
          onMemoryKeyChange={setNewMemoryKey}
          onMemoryValueChange={setNewMemoryValue}
          onMemorySubmit={handleAddMemory}
          onMemoryCancel={() => setShowAddMemoryForm(false)}
          maxIterations={maxIterations}
          autoResume={autoResume}
          maxAutoResumes={maxAutoResumes}
          onMaxIterationsChange={setMaxIterations}
          onAutoResumeChange={setAutoResume}
          onMaxAutoResumesChange={setMaxAutoResumes}
          onDelete={() => handleDelete(editingProfile ? editingProfile.name : name)}
          onClose={() => setIsModalOpen(false)}
          onSave={handleSave}
        />
      )}
    </div>
  );
}
