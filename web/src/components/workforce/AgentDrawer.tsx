'use client';

import React, { useState, useEffect } from 'react';
import { CreateAgentPayload, AgentEntity } from '@/lib/workforce-types';
import { getApiUrl } from '@/utils/api';
import { X, Save, User, Cpu, Sparkles, Shield, Clock, RotateCcw, Wrench, ShieldCheck, Check, Layers, AlertCircle, Info } from 'lucide-react';

interface AgentDrawerProps {
  isOpen: boolean;
  onClose: () => void;
  onSave: (payload: CreateAgentPayload) => Promise<void>;
  initialData?: AgentEntity | null;
}

type DrawerTab = 'profile' | 'model' | 'soul' | 'execution';

const COLOR_PRESETS = [
  '#388bfd', '#2ea043', '#f0883e', '#da3633', '#8957e5', '#1f6feb', '#f85149', '#a371f7', '#3fb950', '#d29922'
];

const AVAILABLE_TOOLS = [
  { id: 'web_search', label: 'Tìm kiếm Web (Web Search)' },
  { id: 'read_file', label: 'Đọc tập tin (Read File)' },
  { id: 'write_file', label: 'Ghi tập tin (Write File)' },
  { id: 'execute_code', label: 'Thực thi mã lệnh (Execute Code / Bash)' },
  { id: 'memory', label: 'Bộ nhớ dài hạn (Memory Hub)' },
];

const PROVIDER_OPTIONS = [
  { value: 'OpenRouter', label: 'OpenRouter (Đa mô hình)' },
  { value: 'NVIDIA', label: 'NVIDIA NIM' },
  { value: 'OpenAI', label: 'OpenAI' },
  { value: 'Anthropic', label: 'Anthropic Claude' },
  { value: 'Google', label: 'Google Gemini' },
  { value: 'DeepSeek', label: 'DeepSeek' },
  { value: 'Ollama', label: 'Ollama / Local LLM' },
  { value: 'Custom', label: 'Tùy chỉnh khác (OpenAI Compatible)' }
];

interface SystemLlmConfig {
  provider?: string;
  model?: string;
  base_url?: string;
  api_key?: string;
  masked_api_key?: string;
  has_api_key?: boolean;
  primary?: {
    provider: string;
    model: string;
    base_url: string;
    api_key: string;
    masked_api_key?: string;
    has_api_key?: boolean;
  };
  fallback?: {
    provider: string;
    model: string;
    base_url: string;
    api_key: string;
    masked_api_key?: string;
    has_api_key?: boolean;
  };
}

export default function AgentDrawer({ isOpen, onClose, onSave, initialData }: AgentDrawerProps) {
  const [activeTab, setActiveTab] = useState<DrawerTab>('profile');

  // Basic Profile
  const [name, setName] = useState('');
  const [roleTitle, setRoleTitle] = useState('Specialist');
  const [avatar, setAvatar] = useState('🤖');
  const [color, setColor] = useState('#388bfd');
  const [isChatEnabled, setIsChatEnabled] = useState(true);

  // System LLM from .env
  const [systemLlm, setSystemLlm] = useState<SystemLlmConfig | null>(null);

  // Model & Provider (Primary)
  const [primaryMode, setPrimaryMode] = useState<'system' | 'custom'>('system');
  const [llmProvider, setLlmProvider] = useState('OpenRouter');
  const [model, setModel] = useState('deepseek/deepseek-v4-flash');
  const [baseUrl, setBaseUrl] = useState('');
  const [apiKey, setApiKey] = useState('');

  // Fallback Model & Provider
  const [fallbackMode, setFallbackMode] = useState<'none' | 'system' | 'custom'>('system');
  const [fallbackProvider, setFallbackProvider] = useState('OpenRouter');
  const [fallbackModel, setFallbackModel] = useState('');
  const [fallbackBaseUrl, setFallbackBaseUrl] = useState('');
  const [fallbackApiKey, setFallbackApiKey] = useState('');

  // Temperature
  const [temperature, setTemperature] = useState(0.7);

  // SOUL
  const [soulMarkdown, setSoulMarkdown] = useState('');

  // Execution & Safety
  const [llmTimeout, setLlmTimeout] = useState(15);
  const [maxIterations, setMaxIterations] = useState(15);
  const [autoResume, setAutoResume] = useState(false);
  const [maxAutoResumes, setMaxAutoResumes] = useState(3);
  const [requireHumanApproval, setRequireHumanApproval] = useState(false);
  const [allowedTools, setAllowedTools] = useState<string[]>(['web_search', 'read_file', 'write_file', 'memory']);

  const [loading, setLoading] = useState(false);

  // Fetch System LLM Config from .env on open
  useEffect(() => {
    if (!isOpen) return;
    const fetchSystemConfig = async () => {
      try {
        const res = await fetch(getApiUrl('/api/v1/workforce/system-llm-config'));
        if (res.ok) {
          const data = await res.json();
          setSystemLlm(data);
        }
      } catch (e) {
        console.error('Failed to load system LLM config:', e);
      }
    };
    fetchSystemConfig();
  }, [isOpen]);

  useEffect(() => {
    if (initialData) {
      setName(initialData.name || '');
      setRoleTitle(initialData.role_title || 'Specialist');
      setAvatar(initialData.avatar || '🤖');
      setColor(initialData.color || '#388bfd');
      setIsChatEnabled(Boolean(initialData.is_chat_enabled));

      // Primary Mode resolution
      const rawProvider = initialData.llm_provider || '';
      const isSystemPrimary = !rawProvider || 
                              rawProvider.toLowerCase() === 'default' || 
                              rawProvider.toLowerCase() === 'mặc định hệ thống';
      setPrimaryMode(isSystemPrimary ? 'system' : 'custom');
      setLlmProvider(isSystemPrimary ? 'OpenRouter' : rawProvider);
      setModel(initialData.model || '');
      setBaseUrl(initialData.base_url || '');
      setApiKey(initialData.api_key || '');

      // Fallback Mode resolution
      const rawFbProvider = initialData.fallback_provider || '';
      const rawFbModel = initialData.fallback_model || '';
      const isSystemFallback = rawFbProvider.toLowerCase() === 'default' || 
                               rawFbProvider.toLowerCase() === 'mặc định hệ thống' ||
                               (rawFbModel && systemLlm?.fallback?.model && rawFbModel === systemLlm.fallback.model);
      const hasAnyFallback = Boolean(rawFbModel || rawFbProvider);

      if (!hasAnyFallback) {
        setFallbackMode('none');
      } else if (isSystemFallback) {
        setFallbackMode('system');
      } else {
        setFallbackMode('custom');
      }

      setFallbackProvider(rawFbProvider && rawFbProvider.toLowerCase() !== 'default' ? rawFbProvider : 'OpenRouter');
      setFallbackModel(rawFbModel);
      setFallbackBaseUrl(initialData.fallback_base_url || '');
      setFallbackApiKey(initialData.fallback_api_key || '');

      setTemperature(initialData.temperature ?? 0.7);
      setSoulMarkdown(initialData.soul_markdown || '');

      setLlmTimeout(initialData.llm_timeout ?? 15);
      setMaxIterations(initialData.max_iterations ?? 15);
      setAutoResume(Boolean(initialData.auto_resume));
      setMaxAutoResumes(initialData.max_auto_resumes ?? 3);
      setRequireHumanApproval(Boolean(initialData.require_human_approval));
      setAllowedTools(initialData.allowed_tools && initialData.allowed_tools.length > 0 
        ? initialData.allowed_tools 
        : ['web_search', 'read_file', 'write_file', 'memory']);
    } else {
      setName('');
      setRoleTitle('Specialist');
      setAvatar('🤖');
      setColor('#388bfd');
      setIsChatEnabled(true);

      setPrimaryMode('system');
      setLlmProvider('OpenRouter');
      setModel('');
      setBaseUrl('');
      setApiKey('');

      setFallbackMode('system');
      setFallbackProvider('OpenRouter');
      setFallbackModel('');
      setFallbackBaseUrl('');
      setFallbackApiKey('');

      setTemperature(0.7);
      setSoulMarkdown('');
      setLlmTimeout(15);
      setMaxIterations(15);
      setAutoResume(false);
      setMaxAutoResumes(3);
      setRequireHumanApproval(false);
      setAllowedTools(['web_search', 'read_file', 'write_file', 'memory']);
    }
    setActiveTab('profile');
  }, [initialData, isOpen, systemLlm]);

  if (!isOpen) return null;

  const toggleTool = (toolId: string) => {
    if (allowedTools.includes(toolId)) {
      setAllowedTools(allowedTools.filter(t => t !== toolId));
    } else {
      setAllowedTools([...allowedTools, toolId]);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const finalProvider = primaryMode === 'system' ? 'Default' : llmProvider;
      const finalModel = primaryMode === 'system' ? (systemLlm?.primary?.model || 'default') : model;
      const finalBaseUrl = primaryMode === 'system' ? '' : baseUrl;
      const finalApiKey = primaryMode === 'system' ? '' : apiKey;

      let finalFallbackModel = '';
      let finalFallbackProvider = '';
      let finalFallbackBaseUrl = '';
      let finalFallbackApiKey = '';

      if (fallbackMode === 'system') {
        finalFallbackProvider = 'Default';
        finalFallbackModel = systemLlm?.fallback?.model || '';
        finalFallbackBaseUrl = '';
        finalFallbackApiKey = '';
      } else if (fallbackMode === 'custom') {
        finalFallbackProvider = fallbackProvider;
        finalFallbackModel = fallbackModel;
        finalFallbackBaseUrl = fallbackBaseUrl;
        finalFallbackApiKey = fallbackApiKey;
      }

      await onSave({
        name,
        role_title: roleTitle,
        avatar,
        color,
        is_chat_enabled: isChatEnabled,
        llm_provider: finalProvider,
        model: finalModel,
        base_url: finalBaseUrl,
        api_key: finalApiKey,
        fallback_model: finalFallbackModel,
        fallback_provider: finalFallbackProvider,
        fallback_base_url: finalFallbackBaseUrl,
        fallback_api_key: finalFallbackApiKey,
        temperature,
        soul_markdown: soulMarkdown,
        llm_timeout: Number(llmTimeout),
        max_iterations: Number(maxIterations),
        auto_resume: autoResume,
        max_auto_resumes: Number(maxAutoResumes),
        require_human_approval: requireHumanApproval,
        allowed_tools: allowedTools
      });
      onClose();
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{
      position: 'fixed',
      inset: 0,
      background: 'rgba(0,0,0,0.5)',
      backdropFilter: 'blur(4px)',
      zIndex: 1000,
      display: 'flex',
      justifyContent: 'flex-end'
    }}>
      <div style={{
        width: '780px',
        maxWidth: '95vw',
        background: 'var(--panel-bg, #ffffff)',
        height: '100%',
        display: 'flex',
        flexDirection: 'column',
        boxShadow: '-4px 0 28px rgba(0,0,0,0.22)'
      }}>
        {/* Header */}
        <div style={{
          padding: '16px 20px',
          borderBottom: '1px solid var(--border-color)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between'
        }}>
          <div>
            <h3 style={{ margin: 0, fontSize: '1.1rem', fontWeight: 700, color: 'var(--text-primary)' }}>
              {initialData ? `Chỉnh sửa: ${initialData.name}` : 'Thêm Tác nhân Mới'}
            </h3>
            <p style={{ margin: 0, fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
              Cấu hình nhân cách, nhà cung cấp LLM và thông số vận hành
            </p>
          </div>
          <button
            onClick={onClose}
            style={{
              background: 'transparent',
              border: 'none',
              cursor: 'pointer',
              color: 'var(--text-secondary)',
              padding: '6px',
              borderRadius: '6px'
            }}
          >
            <X size={18} />
          </button>
        </div>

        {/* Tab Navigation */}
        <div style={{
          display: 'flex',
          borderBottom: '1px solid var(--border-color)',
          background: 'var(--bg-subtle, rgba(0,0,0,0.02))',
          padding: '0 12px'
        }}>
          <button
            type="button"
            onClick={() => setActiveTab('profile')}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              padding: '10px 14px',
              fontSize: '0.84rem',
              fontWeight: 600,
              background: 'transparent',
              border: 'none',
              borderBottom: activeTab === 'profile' ? '2px solid var(--accent-color, #2563eb)' : '2px solid transparent',
              color: activeTab === 'profile' ? 'var(--accent-color, #2563eb)' : 'var(--text-secondary)',
              cursor: 'pointer'
            }}
          >
            <User size={15} />
            <span>Hồ sơ & Chatbot</span>
          </button>

          <button
            type="button"
            onClick={() => setActiveTab('model')}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              padding: '10px 14px',
              fontSize: '0.84rem',
              fontWeight: 600,
              background: 'transparent',
              border: 'none',
              borderBottom: activeTab === 'model' ? '2px solid var(--accent-color, #2563eb)' : '2px solid transparent',
              color: activeTab === 'model' ? 'var(--accent-color, #2563eb)' : 'var(--text-secondary)',
              cursor: 'pointer'
            }}
          >
            <Cpu size={15} />
            <span>Mô hình & Provider</span>
          </button>

          <button
            type="button"
            onClick={() => setActiveTab('soul')}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              padding: '10px 14px',
              fontSize: '0.84rem',
              fontWeight: 600,
              background: 'transparent',
              border: 'none',
              borderBottom: activeTab === 'soul' ? '2px solid var(--accent-color, #2563eb)' : '2px solid transparent',
              color: activeTab === 'soul' ? 'var(--accent-color, #2563eb)' : 'var(--text-secondary)',
              cursor: 'pointer'
            }}
          >
            <Sparkles size={15} />
            <span>SOUL Prompt</span>
          </button>

          <button
            type="button"
            onClick={() => setActiveTab('execution')}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              padding: '10px 14px',
              fontSize: '0.84rem',
              fontWeight: 600,
              background: 'transparent',
              border: 'none',
              borderBottom: activeTab === 'execution' ? '2px solid var(--accent-color, #2563eb)' : '2px solid transparent',
              color: activeTab === 'execution' ? 'var(--accent-color, #2563eb)' : 'var(--text-secondary)',
              cursor: 'pointer'
            }}
          >
            <Shield size={15} />
            <span>Thực thi & An toàn</span>
          </button>
        </div>

        {/* Form Body */}
        <form onSubmit={handleSubmit} style={{ flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
          <div style={{ flex: 1, overflowY: 'auto', padding: '20px' }}>
            {/* TAB 1: Profile & Chatbot */}
            {activeTab === 'profile' && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                <div>
                  <label style={{ display: 'block', fontSize: '0.84rem', fontWeight: 600, marginBottom: '6px' }}>
                    Tên Tác nhân (Định danh) <span style={{ color: '#ef4444' }}>*</span>
                  </label>
                  <input
                    type="text"
                    required
                    disabled={!!initialData}
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="VD: Senior-Architect hoặc Copywriter"
                    style={{
                      width: '100%',
                      padding: '8px 12px',
                      borderRadius: '8px',
                      border: '1px solid var(--border-color)',
                      background: initialData ? 'var(--bg-subtle, #f3f4f6)' : 'var(--input-bg, #fff)'
                    }}
                  />
                  {initialData && (
                    <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: '4px', display: 'block' }}>
                      Định danh tác nhân không thể thay đổi sau khi tạo.
                    </span>
                  )}
                </div>

                <div>
                  <label style={{ display: 'block', fontSize: '0.84rem', fontWeight: 600, marginBottom: '6px' }}>
                    Chức danh / Vai trò hiển thị
                  </label>
                  <input
                    type="text"
                    value={roleTitle}
                    onChange={(e) => setRoleTitle(e.target.value)}
                    placeholder="VD: Chuyên gia Tối ưu & Đánh giá Mã nguồn"
                    style={{
                      width: '100%',
                      padding: '8px 12px',
                      borderRadius: '8px',
                      border: '1px solid var(--border-color)'
                    }}
                  />
                </div>

                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '14px' }}>
                  <div>
                    <label style={{ display: 'block', fontSize: '0.84rem', fontWeight: 600, marginBottom: '6px' }}>
                      Biểu tượng (Avatar Emoji)
                    </label>
                    <input
                      type="text"
                      value={avatar}
                      onChange={(e) => setAvatar(e.target.value)}
                      placeholder="🤖"
                      style={{
                        width: '100%',
                        padding: '8px 12px',
                        borderRadius: '8px',
                        border: '1px solid var(--border-color)',
                        fontSize: '1.2rem',
                        textAlign: 'center'
                      }}
                    />
                  </div>

                  <div>
                    <label style={{ display: 'block', fontSize: '0.84rem', fontWeight: 600, marginBottom: '6px' }}>
                      Màu nhận diện
                    </label>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <input
                        type="color"
                        value={color}
                        onChange={(e) => setColor(e.target.value)}
                        style={{ width: '38px', height: '38px', padding: 0, border: 'none', borderRadius: '6px', cursor: 'pointer' }}
                      />
                      <div style={{ display: 'flex', gap: '4px', flexWrap: 'wrap' }}>
                        {COLOR_PRESETS.slice(0, 5).map(c => (
                          <div
                            key={c}
                            onClick={() => setColor(c)}
                            style={{
                              width: '20px',
                              height: '20px',
                              borderRadius: '4px',
                              background: c,
                              cursor: 'pointer',
                              border: color === c ? '2px solid #000' : 'none'
                            }}
                          />
                        ))}
                      </div>
                    </div>
                  </div>
                </div>

                {/* Dùng cho Chatbot Checkbox */}
                <div style={{
                  padding: '14px',
                  borderRadius: '10px',
                  background: isChatEnabled ? 'rgba(34, 197, 94, 0.08)' : 'var(--bg-subtle, rgba(0,0,0,0.03))',
                  border: isChatEnabled ? '1px solid rgba(34, 197, 94, 0.25)' : '1px solid var(--border-color)',
                  marginTop: '8px'
                }}>
                  <label style={{ display: 'flex', alignItems: 'center', gap: '10px', cursor: 'pointer', fontWeight: 600, fontSize: '0.9rem' }}>
                    <input
                      type="checkbox"
                      checked={isChatEnabled}
                      onChange={(e) => setIsChatEnabled(e.target.checked)}
                      style={{ width: '18px', height: '18px', accentColor: '#16a34a', cursor: 'pointer' }}
                    />
                    <span>Dùng cho Chatbot</span>
                  </label>
                  <p style={{ margin: '6px 0 0 28px', fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
                    Khi bật, tác nhân này sẽ xuất hiện trong menu chọn lựa Chatbot ở thanh tiêu đề Chat để bạn có thể trò chuyện trực tiếp.
                  </p>
                </div>
              </div>
            )}

            {/* TAB 2: Model & Provider */}
            {activeTab === 'model' && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '18px' }}>
                {/* 1. PRIMARY MODEL SECTION */}
                <div style={{
                  padding: '16px',
                  borderRadius: '12px',
                  background: 'var(--bg-subtle, rgba(0,0,0,0.02))',
                  border: '1px solid var(--border-color)',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '14px'
                }}>
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', borderBottom: '1px solid var(--border-color)', paddingBottom: '10px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontWeight: 700, fontSize: '0.92rem' }}>
                      <Cpu size={18} style={{ color: 'var(--accent-color, #2563eb)' }} />
                      <span>1. Mô hình chính (Primary LLM)</span>
                    </div>
                    <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>Mô hình xử lý tác vụ mặc định</span>
                  </div>

                  {/* Mode Selector */}
                  <div style={{ display: 'flex', gap: '16px', alignItems: 'center' }}>
                    <label style={{ display: 'flex', alignItems: 'center', gap: '6px', cursor: 'pointer', fontSize: '0.85rem', fontWeight: 600 }}>
                      <input
                        type="radio"
                        name="primaryMode"
                        value="system"
                        checked={primaryMode === 'system'}
                        onChange={() => setPrimaryMode('system')}
                        style={{ accentColor: 'var(--accent-color, #2563eb)', cursor: 'pointer' }}
                      />
                      <span>Hệ thống (.env)</span>
                    </label>
                    <label style={{ display: 'flex', alignItems: 'center', gap: '6px', cursor: 'pointer', fontSize: '0.85rem', fontWeight: 600 }}>
                      <input
                        type="radio"
                        name="primaryMode"
                        value="custom"
                        checked={primaryMode === 'custom'}
                        onChange={() => setPrimaryMode('custom')}
                        style={{ accentColor: 'var(--accent-color, #2563eb)', cursor: 'pointer' }}
                      />
                      <span>Nhập cấu hình riêng</span>
                    </label>
                  </div>

                  {primaryMode === 'system' ? (
                    <div style={{
                      display: 'grid',
                      gridTemplateColumns: '1fr 1fr',
                      gap: '12px',
                      padding: '12px',
                      borderRadius: '8px',
                      background: 'rgba(37, 99, 235, 0.04)',
                      border: '1px solid rgba(37, 99, 235, 0.15)',
                      fontSize: '0.82rem'
                    }}>
                      <div>
                        <span style={{ color: 'var(--text-secondary)', display: 'block', marginBottom: '2px', fontSize: '0.75rem' }}>Nhà cung cấp (Provider):</span>
                        <span style={{ fontWeight: 600, color: 'var(--text-primary)' }}>
                          {systemLlm?.primary?.provider || systemLlm?.provider || 'Đang tải...'}
                        </span>
                      </div>
                      <div>
                        <span style={{ color: 'var(--text-secondary)', display: 'block', marginBottom: '2px', fontSize: '0.75rem' }}>Tên mô hình (Model):</span>
                        <span style={{ fontWeight: 600, color: 'var(--text-primary)' }}>
                          {systemLlm?.primary?.model || systemLlm?.model || 'Đang tải...'}
                        </span>
                      </div>
                      <div>
                        <span style={{ color: 'var(--text-secondary)', display: 'block', marginBottom: '2px', fontSize: '0.75rem' }}>API Endpoint (Base URL):</span>
                        <span style={{ fontFamily: 'monospace', fontSize: '0.78rem', color: 'var(--text-primary)', wordBreak: 'break-all' }}>
                          {systemLlm?.primary?.base_url || systemLlm?.base_url || '(Mặc định theo SDK)'}
                        </span>
                      </div>
                      <div>
                        <span style={{ color: 'var(--text-secondary)', display: 'block', marginBottom: '2px', fontSize: '0.75rem' }}>API Key:</span>
                        <span style={{ fontFamily: 'monospace', fontSize: '0.78rem', color: 'var(--text-primary)' }}>
                          {systemLlm?.primary?.masked_api_key || (systemLlm?.primary?.has_api_key ? '••••••••••••' : '(Chưa cấu hình)')}
                        </span>
                      </div>
                      <div style={{ gridColumn: 'span 2', display: 'flex', alignItems: 'center', gap: '6px', color: 'var(--text-secondary)', fontSize: '0.75rem', marginTop: '2px' }}>
                        <Info size={13} style={{ color: 'var(--accent-color, #2563eb)', flexShrink: 0 }} />
                        <span>Các thông số này được nạp tự động từ cấu hình hệ thống (.env).</span>
                      </div>
                    </div>
                  ) : (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                        <div>
                          <label style={{ display: 'block', fontSize: '0.82rem', fontWeight: 600, marginBottom: '5px' }}>
                            Nhà cung cấp (LLM Provider)
                          </label>
                          <select
                            value={llmProvider}
                            onChange={(e) => setLlmProvider(e.target.value)}
                            style={{ width: '100%', padding: '8px 12px', borderRadius: '8px', border: '1px solid var(--border-color)', background: 'var(--bg-input, transparent)', fontSize: '0.85rem' }}
                          >
                            {PROVIDER_OPTIONS.map((opt) => (
                              <option key={opt.value} value={opt.value}>{opt.label}</option>
                            ))}
                          </select>
                        </div>

                        <div>
                          <label style={{ display: 'block', fontSize: '0.82rem', fontWeight: 600, marginBottom: '5px' }}>
                            Tên mô hình (Model Name)
                          </label>
                          <input
                            type="text"
                            value={model}
                            onChange={(e) => setModel(e.target.value)}
                            placeholder="deepseek/deepseek-v4-flash hoặc claude-3-7-sonnet"
                            style={{ width: '100%', padding: '8px 12px', borderRadius: '8px', border: '1px solid var(--border-color)', background: 'var(--bg-input, transparent)', fontSize: '0.85rem' }}
                          />
                        </div>
                      </div>

                      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                        <div>
                          <label style={{ display: 'block', fontSize: '0.82rem', fontWeight: 600, marginBottom: '5px' }}>
                            Custom Base URL (Tùy chọn)
                          </label>
                          <input
                            type="text"
                            value={baseUrl}
                            onChange={(e) => setBaseUrl(e.target.value)}
                            placeholder="https://api.openai.com/v1"
                            style={{ width: '100%', padding: '8px 12px', borderRadius: '8px', border: '1px solid var(--border-color)', background: 'var(--bg-input, transparent)', fontSize: '0.85rem' }}
                          />
                        </div>

                        <div>
                          <label style={{ display: 'block', fontSize: '0.82rem', fontWeight: 600, marginBottom: '5px' }}>
                            API Key Riêng (Tùy chọn)
                          </label>
                          <input
                            type="password"
                            value={apiKey}
                            onChange={(e) => setApiKey(e.target.value)}
                            placeholder="Nhập API Key riêng nếu có"
                            style={{ width: '100%', padding: '8px 12px', borderRadius: '8px', border: '1px solid var(--border-color)', background: 'var(--bg-input, transparent)', fontSize: '0.85rem' }}
                          />
                        </div>
                      </div>
                    </div>
                  )}
                </div>

                {/* 2. FALLBACK MODEL SECTION */}
                <div style={{
                  padding: '16px',
                  borderRadius: '12px',
                  background: 'var(--bg-subtle, rgba(0,0,0,0.02))',
                  border: '1px solid var(--border-color)',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '14px'
                }}>
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', borderBottom: '1px solid var(--border-color)', paddingBottom: '10px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontWeight: 700, fontSize: '0.92rem' }}>
                      <Layers size={18} style={{ color: '#f59e0b' }} />
                      <span>2. Mô hình dự phòng (Fallback LLM)</span>
                    </div>
                    <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>Kích hoạt khi mô hình chính gặp lỗi hoặc hết quota</span>
                  </div>

                  {/* Fallback Mode Selector */}
                  <div style={{ display: 'flex', gap: '16px', alignItems: 'center' }}>
                    <label style={{ display: 'flex', alignItems: 'center', gap: '6px', cursor: 'pointer', fontSize: '0.85rem', fontWeight: 600 }}>
                      <input
                        type="radio"
                        name="fallbackMode"
                        value="system"
                        checked={fallbackMode === 'system'}
                        onChange={() => setFallbackMode('system')}
                        style={{ accentColor: '#f59e0b', cursor: 'pointer' }}
                      />
                      <span>Hệ thống (.env)</span>
                    </label>
                    <label style={{ display: 'flex', alignItems: 'center', gap: '6px', cursor: 'pointer', fontSize: '0.85rem', fontWeight: 600 }}>
                      <input
                        type="radio"
                        name="fallbackMode"
                        value="custom"
                        checked={fallbackMode === 'custom'}
                        onChange={() => setFallbackMode('custom')}
                        style={{ accentColor: '#f59e0b', cursor: 'pointer' }}
                      />
                      <span>Nhập cấu hình riêng</span>
                    </label>
                    <label style={{ display: 'flex', alignItems: 'center', gap: '6px', cursor: 'pointer', fontSize: '0.85rem', fontWeight: 600 }}>
                      <input
                        type="radio"
                        name="fallbackMode"
                        value="none"
                        checked={fallbackMode === 'none'}
                        onChange={() => setFallbackMode('none')}
                        style={{ accentColor: '#f59e0b', cursor: 'pointer' }}
                      />
                      <span>Không dùng</span>
                    </label>
                  </div>

                  {fallbackMode === 'system' ? (
                    <div style={{
                      display: 'grid',
                      gridTemplateColumns: '1fr 1fr',
                      gap: '12px',
                      padding: '12px',
                      borderRadius: '8px',
                      background: 'rgba(245, 158, 11, 0.05)',
                      border: '1px solid rgba(245, 158, 11, 0.2)',
                      fontSize: '0.82rem'
                    }}>
                      <div>
                        <span style={{ color: 'var(--text-secondary)', display: 'block', marginBottom: '2px', fontSize: '0.75rem' }}>Nhà cung cấp (Provider):</span>
                        <span style={{ fontWeight: 600, color: 'var(--text-primary)' }}>
                          {systemLlm?.fallback?.provider || '(Chưa cấu hình .env)'}
                        </span>
                      </div>
                      <div>
                        <span style={{ color: 'var(--text-secondary)', display: 'block', marginBottom: '2px', fontSize: '0.75rem' }}>Tên mô hình (Model):</span>
                        <span style={{ fontWeight: 600, color: 'var(--text-primary)' }}>
                          {systemLlm?.fallback?.model || '(Chưa cấu hình .env)'}
                        </span>
                      </div>
                      <div>
                        <span style={{ color: 'var(--text-secondary)', display: 'block', marginBottom: '2px', fontSize: '0.75rem' }}>API Endpoint (Base URL):</span>
                        <span style={{ fontFamily: 'monospace', fontSize: '0.78rem', color: 'var(--text-primary)', wordBreak: 'break-all' }}>
                          {systemLlm?.fallback?.base_url || '(Mặc định theo SDK)'}
                        </span>
                      </div>
                      <div>
                        <span style={{ color: 'var(--text-secondary)', display: 'block', marginBottom: '2px', fontSize: '0.75rem' }}>API Key:</span>
                        <span style={{ fontFamily: 'monospace', fontSize: '0.78rem', color: 'var(--text-primary)' }}>
                          {systemLlm?.fallback?.masked_api_key || (systemLlm?.fallback?.has_api_key ? '••••••••••••' : '(Chưa cấu hình)')}
                        </span>
                      </div>
                      <div style={{ gridColumn: 'span 2', display: 'flex', alignItems: 'center', gap: '6px', color: 'var(--text-secondary)', fontSize: '0.75rem', marginTop: '2px' }}>
                        <Info size={13} style={{ color: '#f59e0b', flexShrink: 0 }} />
                        <span>Tự động chuyển mạch sang mô hình này khi mô hình chính gặp lỗi quota hoặc sự cố mạng.</span>
                      </div>
                    </div>
                  ) : fallbackMode === 'custom' ? (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                        <div>
                          <label style={{ display: 'block', fontSize: '0.82rem', fontWeight: 600, marginBottom: '5px' }}>
                            Nhà cung cấp dự phòng
                          </label>
                          <select
                            value={fallbackProvider}
                            onChange={(e) => setFallbackProvider(e.target.value)}
                            style={{ width: '100%', padding: '8px 12px', borderRadius: '8px', border: '1px solid var(--border-color)', background: 'var(--bg-input, transparent)', fontSize: '0.85rem' }}
                          >
                            {PROVIDER_OPTIONS.map((opt) => (
                              <option key={opt.value} value={opt.value}>{opt.label}</option>
                            ))}
                          </select>
                        </div>

                        <div>
                          <label style={{ display: 'block', fontSize: '0.82rem', fontWeight: 600, marginBottom: '5px' }}>
                            Tên mô hình dự phòng (Fallback Model)
                          </label>
                          <input
                            type="text"
                            value={fallbackModel}
                            onChange={(e) => setFallbackModel(e.target.value)}
                            placeholder="gpt-4o-mini hoặc gemini-2.5-flash"
                            style={{ width: '100%', padding: '8px 12px', borderRadius: '8px', border: '1px solid var(--border-color)', background: 'var(--bg-input, transparent)', fontSize: '0.85rem' }}
                          />
                        </div>
                      </div>

                      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                        <div>
                          <label style={{ display: 'block', fontSize: '0.82rem', fontWeight: 600, marginBottom: '5px' }}>
                            Custom Base URL (Dự phòng)
                          </label>
                          <input
                            type="text"
                            value={fallbackBaseUrl}
                            onChange={(e) => setFallbackBaseUrl(e.target.value)}
                            placeholder="https://api.openai.com/v1 hoặc endpoint riêng"
                            style={{ width: '100%', padding: '8px 12px', borderRadius: '8px', border: '1px solid var(--border-color)', background: 'var(--bg-input, transparent)', fontSize: '0.85rem' }}
                          />
                        </div>

                        <div>
                          <label style={{ display: 'block', fontSize: '0.82rem', fontWeight: 600, marginBottom: '5px' }}>
                            API Key Dự Phòng (Tùy chọn)
                          </label>
                          <input
                            type="password"
                            value={fallbackApiKey}
                            onChange={(e) => setFallbackApiKey(e.target.value)}
                            placeholder="Nhập API Key riêng cho fallback"
                            style={{ width: '100%', padding: '8px 12px', borderRadius: '8px', border: '1px solid var(--border-color)', background: 'var(--bg-input, transparent)', fontSize: '0.85rem' }}
                          />
                        </div>
                      </div>
                    </div>
                  ) : (
                    <div style={{
                      padding: '12px 14px',
                      borderRadius: '8px',
                      background: 'var(--bg-subtle, rgba(0,0,0,0.02))',
                      border: '1px dashed var(--border-color)',
                      fontSize: '0.82rem',
                      color: 'var(--text-secondary)',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '8px'
                    }}>
                      <AlertCircle size={15} style={{ flexShrink: 0 }} />
                      <span>Không dùng mô hình dự phòng. Khi mô hình chính gặp sự cố, tác vụ của tác nhân sẽ dừng lại và trả về lỗi.</span>
                    </div>
                  )}
                </div>

                {/* 3. TEMPERATURE SLIDER */}
                <div style={{
                  padding: '14px 16px',
                  borderRadius: '12px',
                  background: 'var(--bg-subtle, rgba(0,0,0,0.02))',
                  border: '1px solid var(--border-color)'
                }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                    <label style={{ fontSize: '0.84rem', fontWeight: 600 }}>
                      Độ sáng tạo (Temperature): <span style={{ color: 'var(--accent-color, #2563eb)' }}>{temperature}</span>
                    </label>
                    <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
                      {temperature <= 0.2 ? 'Chính xác & Khách quan' : temperature <= 0.7 ? 'Cân bằng & Tự nhiên' : 'Sáng tạo cao'}
                    </span>
                  </div>
                  <input
                    type="range"
                    min="0"
                    max="1"
                    step="0.05"
                    value={temperature}
                    onChange={(e) => setTemperature(parseFloat(e.target.value))}
                    style={{ width: '100%', accentColor: 'var(--accent-color, #2563eb)', cursor: 'pointer' }}
                  />
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.72rem', color: 'var(--text-secondary)', marginTop: '4px' }}>
                    <span>0.0 (Tập trung)</span>
                    <span>0.5</span>
                    <span>1.0 (Đột phá)</span>
                  </div>
                </div>
              </div>
            )}

            {/* TAB 3: SOUL Prompt */}
            {activeTab === 'soul' && (
              <div style={{ display: 'flex', flexDirection: 'column', height: '100%', gap: '10px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <label style={{ fontSize: '0.84rem', fontWeight: 600 }}>
                    Chỉ dẫn Hệ thống & Tính cách (Soul Prompt)
                  </label>
                </div>
                <textarea
                  rows={14}
                  value={soulMarkdown}
                  onChange={(e) => setSoulMarkdown(e.target.value)}
                  placeholder="Nhập tính cách, quy chuẩn suy luận, và chuyên môn nghiệp vụ của Agent...&#10;&#10;Ví dụ:&#10;Bạn là một Kiến trúc sư Hệ thống cao cấp với tư duy phản biện sắc bén..."
                  style={{
                    width: '100%',
                    padding: '12px',
                    borderRadius: '8px',
                    border: '1px solid var(--border-color)',
                    fontFamily: 'monospace',
                    fontSize: '0.85rem',
                    lineHeight: '1.5',
                    resize: 'vertical'
                  }}
                />
                <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
                  Gợi ý: Mô tả rõ ràng vai trò, những việc được làm, và những việc không được làm (Non-goals).
                </span>
              </div>
            )}

            {/* TAB 4: Execution & Safety */}
            {activeTab === 'execution' && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '18px' }}>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '14px' }}>
                  <div>
                    <label style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.84rem', fontWeight: 600, marginBottom: '6px' }}>
                      <Clock size={14} style={{ color: 'var(--accent-color)' }} />
                      <span>Thời gian chờ LLM (Timeout - giây)</span>
                    </label>
                    <input
                      type="number"
                      min="5"
                      max="300"
                      value={llmTimeout}
                      onChange={(e) => setLlmTimeout(parseInt(e.target.value) || 15)}
                      style={{ width: '100%', padding: '8px 12px', borderRadius: '8px', border: '1px solid var(--border-color)' }}
                    />
                    <span style={{ fontSize: '0.72rem', color: 'var(--text-secondary)', marginTop: '4px', display: 'block' }}>
                      Mặc định: 15s (tự hủy nếu LLM phản hồi chậm)
                    </span>
                  </div>

                  <div>
                    <label style={{ display: 'block', fontSize: '0.84rem', fontWeight: 600, marginBottom: '6px' }}>
                      Số vòng lặp tối đa (Max Iterations)
                    </label>
                    <input
                      type="number"
                      min="1"
                      max="100"
                      value={maxIterations}
                      onChange={(e) => setMaxIterations(parseInt(e.target.value) || 15)}
                      style={{ width: '100%', padding: '8px 12px', borderRadius: '8px', border: '1px solid var(--border-color)' }}
                    />
                    <span style={{ fontSize: '0.72rem', color: 'var(--text-secondary)', marginTop: '4px', display: 'block' }}>
                      Mặc định: 15 vòng lặp hành động
                    </span>
                  </div>
                </div>

                {/* Auto Resume */}
                <div style={{
                  padding: '14px',
                  borderRadius: '10px',
                  background: 'var(--bg-subtle, rgba(0,0,0,0.02))',
                  border: '1px solid var(--border-color)',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '10px'
                }}>
                  <label style={{ display: 'flex', alignItems: 'center', gap: '10px', cursor: 'pointer', fontWeight: 600, fontSize: '0.88rem' }}>
                    <input
                      type="checkbox"
                      checked={autoResume}
                      onChange={(e) => setAutoResume(e.target.checked)}
                      style={{ width: '16px', height: '16px', accentColor: 'var(--accent-color)', cursor: 'pointer' }}
                    />
                    <RotateCcw size={16} />
                    <span>Tự động tiếp tục khi đứt quãng (Auto Resume)</span>
                  </label>
                  <p style={{ margin: '0 0 0 26px', fontSize: '0.78rem', color: 'var(--text-secondary)' }}>
                    Tự động triệu hồi tác nhân tiếp tục hoàn thành nhiệm vụ nếu vòng lặp bị gián đoạn giữa chừng.
                  </p>

                  {autoResume && (
                    <div style={{ marginLeft: '26px', marginTop: '6px' }}>
                      <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, marginBottom: '4px' }}>
                        Số lần thử tự động tối đa
                      </label>
                      <input
                        type="number"
                        min="1"
                        max="10"
                        value={maxAutoResumes}
                        onChange={(e) => setMaxAutoResumes(parseInt(e.target.value) || 3)}
                        style={{ width: '120px', padding: '6px 10px', borderRadius: '6px', border: '1px solid var(--border-color)' }}
                      />
                    </div>
                  )}
                </div>

                {/* Require Human Approval */}
                <div style={{
                  padding: '14px',
                  borderRadius: '10px',
                  background: 'var(--bg-subtle, rgba(0,0,0,0.02))',
                  border: '1px solid var(--border-color)'
                }}>
                  <label style={{ display: 'flex', alignItems: 'center', gap: '10px', cursor: 'pointer', fontWeight: 600, fontSize: '0.88rem' }}>
                    <input
                      type="checkbox"
                      checked={requireHumanApproval}
                      onChange={(e) => setRequireHumanApproval(e.target.checked)}
                      style={{ width: '16px', height: '16px', accentColor: '#ef4444', cursor: 'pointer' }}
                    />
                    <Shield size={16} style={{ color: '#ef4444' }} />
                    <span>Yêu cầu phê duyệt hành động nguy hiểm</span>
                  </label>
                  <p style={{ margin: '4px 0 0 26px', fontSize: '0.78rem', color: 'var(--text-secondary)' }}>
                    Khi bật, các hành động như ghi tệp hoặc chạy shell sẽ gửi thẻ tương tác chờ người dùng bấm Chấp thuận.
                  </p>
                </div>

                {/* Allowed Tools */}
                <div>
                  <label style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.84rem', fontWeight: 600, marginBottom: '8px' }}>
                    <Wrench size={14} />
                    <span>Bộ công cụ được phép sử dụng</span>
                  </label>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                    {AVAILABLE_TOOLS.map(t => (
                      <label
                        key={t.id}
                        style={{
                          display: 'flex',
                          alignItems: 'center',
                          gap: '8px',
                          fontSize: '0.82rem',
                          padding: '6px 10px',
                          borderRadius: '6px',
                          background: allowedTools.includes(t.id) ? 'rgba(59, 130, 246, 0.06)' : 'transparent',
                          border: allowedTools.includes(t.id) ? '1px solid rgba(59, 130, 246, 0.2)' : '1px solid var(--border-light, #f3f4f6)',
                          cursor: 'pointer'
                        }}
                      >
                        <input
                          type="checkbox"
                          checked={allowedTools.includes(t.id)}
                          onChange={() => toggleTool(t.id)}
                          style={{ cursor: 'pointer', accentColor: 'var(--accent-color)' }}
                        />
                        <span>{t.label}</span>
                      </label>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* Footer */}
          <div style={{
            padding: '16px 20px',
            borderTop: '1px solid var(--border-color)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            background: 'var(--panel-bg)'
          }}>
            <button
              type="button"
              onClick={onClose}
              style={{
                padding: '8px 16px',
                borderRadius: '8px',
                border: '1px solid var(--border-color)',
                background: 'transparent',
                cursor: 'pointer',
                fontWeight: 600,
                fontSize: '0.85rem'
              }}
            >
              Hủy
            </button>
            <button
              type="submit"
              disabled={loading}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                padding: '8px 20px',
                borderRadius: '8px',
                border: 'none',
                background: 'var(--accent-color, #2563eb)',
                color: '#fff',
                fontWeight: 600,
                fontSize: '0.85rem',
                cursor: 'pointer',
                boxShadow: '0 2px 8px rgba(37, 99, 235, 0.3)'
              }}
            >
              <Save size={16} />
              <span>{loading ? 'Đang lưu...' : 'Lưu Tác nhân'}</span>
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
