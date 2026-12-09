'use client';

import React, { useState, useEffect, useCallback, useMemo } from 'react';
import { AgentEntity, CreateAgentPayload } from '@/lib/workforce-types';
import { 
  fetchWorkforceAgents, 
  getCachedWorkforceAgents,
  clearWorkforceCache,
  activateWorkforceAgent, 
  createWorkforceAgent, 
  updateWorkforceAgent,
  toggleWorkforceAgentChat, 
  deleteWorkforceAgent 
} from '@/utils/workforce-api';
import AgentCard from './AgentCard';
import AgentDrawer from './AgentDrawer';
import BotTemplateModal from '@/components/agents/BotTemplateModal';
import { useAppModal } from '@/components/AppModalProvider';
import { Plus, Search, Users, Sparkles, Bot, CheckCircle2, MessageSquare, X } from 'lucide-react';

interface WorkforceStudioProps {
  onActivateProfile?: (name: string) => void;
  onNavigateToChat?: () => void;
  isSidebarCollapsed?: boolean;
}

type FilterMode = 'all' | 'active' | 'chatbot';

export default function WorkforceStudio({ onActivateProfile, onNavigateToChat }: WorkforceStudioProps) {
  const { showConfirm } = useAppModal();
  const [agents, setAgents] = useState<AgentEntity[]>(() => getCachedWorkforceAgents() || []);
  const [loading, setLoading] = useState<boolean>(() => {
    const cached = getCachedWorkforceAgents();
    return !cached || cached.length === 0;
  });
  const [searchQuery, setSearchQuery] = useState('');
  const [filterMode, setFilterMode] = useState<FilterMode>('all');
  const [isDrawerOpen, setIsDrawerOpen] = useState(false);
  const [isTemplateModalOpen, setIsTemplateModalOpen] = useState(false);
  const [editingAgent, setEditingAgent] = useState<AgentEntity | null>(null);
  const [statusNotice, setStatusNotice] = useState<string>('');

  const loadAgents = useCallback(async (isSilent = false, forceRefresh = false) => {
    if (!isSilent) {
      setLoading(true);
    }
    try {
      if (forceRefresh) {
        clearWorkforceCache();
      }
      const data = await fetchWorkforceAgents(forceRefresh);
      setAgents(data);
    } catch (err) {
      console.error('Failed to load workforce agents:', err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAgents(true, true);

    const handleUpdate = () => {
      loadAgents(true, true);
    };

    window.addEventListener('workforce-updated', handleUpdate);
    window.addEventListener('agent-profiles-updated', handleUpdate);

    return () => {
      window.removeEventListener('workforce-updated', handleUpdate);
      window.removeEventListener('agent-profiles-updated', handleUpdate);
    };
  }, [loadAgents]);

  const handleActivate = async (agent: AgentEntity) => {
    try {
      await activateWorkforceAgent(agent.id);
      if (onActivateProfile) onActivateProfile(agent.name);
      await loadAgents();
      if (onNavigateToChat) onNavigateToChat();
    } catch (err) {
      console.error('Failed to activate agent:', err);
    }
  };

  const handleSave = async (payload: CreateAgentPayload) => {
    if (editingAgent) {
      await updateWorkforceAgent(editingAgent.id, payload);
    } else {
      await createWorkforceAgent(payload);
    }
    await loadAgents();
    if (typeof window !== 'undefined') {
      window.dispatchEvent(new CustomEvent('agent-profiles-updated'));
    }
  };

  const handleToggleChat = async (agent: AgentEntity, enabled: boolean) => {
    // Optimistic UI update
    setAgents(prev => prev.map(a => a.id === agent.id ? { ...a, is_chat_enabled: enabled } : a));
    try {
      await toggleWorkforceAgentChat(agent.id, enabled);
      if (typeof window !== 'undefined') {
        window.dispatchEvent(new CustomEvent('agent-profiles-updated'));
      }
    } catch (err) {
      console.error('Failed to toggle chat flag:', err);
      loadAgents();
    }
  };

  const handleDelete = (agent: AgentEntity) => {
    showConfirm(
      'Xóa Tác nhân',
      `Bạn có chắc chắn muốn xóa Tác nhân '${agent.name}'?`,
      async () => {
        await deleteWorkforceAgent(agent.id);
        await loadAgents();
        if (typeof window !== 'undefined') {
          window.dispatchEvent(new CustomEvent('agent-profiles-updated'));
        }
      },
      undefined,
      { variant: 'danger', confirmText: 'Xóa' }
    );
  };

  const filteredAgents = useMemo(() => {
    return agents.filter(a => {
      // 1. Text Search Filter
      const q = searchQuery.toLowerCase().trim();
      const matchesSearch = !q || 
        (a.name || '').toLowerCase().includes(q) ||
        (a.role_title || '').toLowerCase().includes(q) ||
        (a.model || '').toLowerCase().includes(q);

      if (!matchesSearch) return false;

      // 2. Mode Filter
      if (filterMode === 'active') return Boolean(a.is_active);
      if (filterMode === 'chatbot') return Boolean(a.is_chat_enabled);
      return true;
    });
  }, [agents, searchQuery, filterMode]);

  const activeCount = useMemo(() => agents.filter(a => a.is_active).length, [agents]);
  const chatbotCount = useMemo(() => agents.filter(a => a.is_chat_enabled).length, [agents]);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', overflow: 'hidden' }}>
      {/* Studio Header Bar */}
      <div style={{
        padding: '16px 24px',
        borderBottom: '1px solid var(--border-color)',
        background: 'var(--panel-bg, #ffffff)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        flexShrink: 0,
        gap: '16px'
      }}>
        {/* Left: Icon & Title */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
          <div style={{
            width: '38px',
            height: '38px',
            borderRadius: '10px',
            background: 'linear-gradient(135deg, rgba(37, 99, 235, 0.12), rgba(99, 102, 241, 0.15))',
            color: 'var(--accent-color, #2563eb)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            border: '1px solid rgba(37, 99, 235, 0.2)'
          }}>
            <Bot size={20} />
          </div>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <h2 style={{ margin: 0, fontSize: '1.15rem', fontWeight: 700, color: 'var(--text-primary)', letterSpacing: '-0.3px' }}>
                Đội ngũ Tác nhân
              </h2>
              <span style={{
                fontSize: '0.74rem',
                background: 'rgba(37, 99, 235, 0.08)',
                color: 'var(--accent-color, #2563eb)',
                padding: '2px 9px',
                borderRadius: '12px',
                fontWeight: 600,
                border: '1px solid rgba(37, 99, 235, 0.15)'
              }}>
                {agents.length} tác nhân
              </span>
            </div>
            <p style={{ margin: '2px 0 0', fontSize: '0.78rem', color: 'var(--text-secondary)' }}>
              Quản lý danh sách tác nhân AI, thiết lập cấu hình thực thi và chỉ định bot trò chuyện
            </p>
          </div>
        </div>

        {/* Right: Actions */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          {/* Bots mẫu */}
          <button
            onClick={() => setIsTemplateModalOpen(true)}
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '6px',
              padding: '7px 15px',
              borderRadius: '8px',
              border: 'none',
              background: 'linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%)',
              color: '#ffffff',
              fontWeight: 600,
              fontSize: '0.84rem',
              cursor: 'pointer',
              whiteSpace: 'nowrap',
              boxShadow: '0 2px 8px rgba(99, 102, 241, 0.28)',
              transition: 'all 0.15s ease'
            }}
            onMouseOver={(e) => e.currentTarget.style.opacity = '0.92'}
            onMouseOut={(e) => e.currentTarget.style.opacity = '1'}
            title="Khám phá và tuyển dụng từ 14 Bot Templates chuẩn Enterprise"
          >
            <Sparkles size={15} />
            <span>Bots mẫu</span>
          </button>

          {/* Thêm */}
          <button
            onClick={() => { setEditingAgent(null); setIsDrawerOpen(true); }}
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '6px',
              padding: '7px 15px',
              borderRadius: '8px',
              border: 'none',
              background: 'var(--accent-color, #2563eb)',
              color: '#ffffff',
              fontWeight: 600,
              fontSize: '0.84rem',
              cursor: 'pointer',
              whiteSpace: 'nowrap',
              boxShadow: '0 2px 8px rgba(37, 99, 235, 0.25)',
              transition: 'all 0.15s ease'
            }}
            onMouseOver={(e) => e.currentTarget.style.opacity = '0.92'}
            onMouseOut={(e) => e.currentTarget.style.opacity = '1'}
            title="Tạo tác nhân bot mới"
          >
            <Plus size={15} />
            <span>Thêm</span>
          </button>
        </div>
      </div>

      {/* Success Notification Banner */}
      {statusNotice && (
        <div style={{
          padding: '10px 24px',
          background: 'rgba(16, 185, 129, 0.12)',
          borderBottom: '1px solid rgba(16, 185, 129, 0.25)',
          color: '#059669',
          fontSize: '0.86rem',
          fontWeight: 600,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: '12px'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <CheckCircle2 size={16} />
            <span>{statusNotice}</span>
          </div>
          <button
            type="button"
            onClick={() => setStatusNotice('')}
            style={{ background: 'transparent', border: 'none', color: '#059669', cursor: 'pointer', padding: '2px' }}
          >
            <X size={14} />
          </button>
        </div>
      )}

      {/* Main View Area */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '18px 24px', background: 'var(--bg-subtle, rgba(0,0,0,0.02))' }}>
        {/* Search & Filter Toolbar */}
        <div style={{ 
          display: 'flex', 
          alignItems: 'center', 
          justifyContent: 'space-between',
          flexWrap: 'wrap',
          gap: '12px', 
          marginBottom: '18px' 
        }}>
          {/* Search Input */}
          <div style={{
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            background: 'var(--panel-bg, #ffffff)',
            border: '1px solid var(--border-color)',
            borderRadius: '9px',
            padding: '6px 12px',
            width: '320px',
            boxShadow: '0 1px 2px rgba(0,0,0,0.02)',
            transition: 'border-color 0.15s ease'
          }}>
            <Search size={15} style={{ color: 'var(--text-secondary)', flexShrink: 0 }} />
            <input
              type="text"
              placeholder="Tìm kiếm theo tên, chức danh, model..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              style={{ 
                border: 'none', 
                outline: 'none', 
                width: '100%', 
                fontSize: '0.84rem', 
                background: 'transparent',
                color: 'var(--text-primary)'
              }}
            />
            {searchQuery && (
              <button
                type="button"
                onClick={() => setSearchQuery('')}
                style={{
                  background: 'transparent',
                  border: 'none',
                  color: 'var(--text-secondary)',
                  cursor: 'pointer',
                  padding: '2px',
                  display: 'flex',
                  alignItems: 'center'
                }}
              >
                <X size={13} />
              </button>
            )}
          </div>

          {/* Filter Pills */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <button
              type="button"
              onClick={() => setFilterMode('all')}
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '5px',
                padding: '5px 12px',
                borderRadius: '8px',
                fontSize: '0.78rem',
                fontWeight: 600,
                cursor: 'pointer',
                border: filterMode === 'all' ? '1px solid var(--accent-color, #2563eb)' : '1px solid var(--border-color)',
                background: filterMode === 'all' ? 'var(--active-bg, rgba(37, 99, 235, 0.08))' : 'var(--panel-bg, #ffffff)',
                color: filterMode === 'all' ? 'var(--accent-color, #2563eb)' : 'var(--text-secondary)',
                transition: 'all 0.15s ease'
              }}
            >
              <span>Tất cả</span>
              <span style={{ fontSize: '0.72rem', opacity: 0.8 }}>({agents.length})</span>
            </button>

            <button
              type="button"
              onClick={() => setFilterMode('active')}
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '5px',
                padding: '5px 12px',
                borderRadius: '8px',
                fontSize: '0.78rem',
                fontWeight: 600,
                cursor: 'pointer',
                border: filterMode === 'active' ? '1px solid #10b981' : '1px solid var(--border-color)',
                background: filterMode === 'active' ? 'rgba(16, 185, 129, 0.08)' : 'var(--panel-bg, #ffffff)',
                color: filterMode === 'active' ? '#059669' : 'var(--text-secondary)',
                transition: 'all 0.15s ease'
              }}
            >
              <CheckCircle2 size={12} />
              <span>Đang chat</span>
              <span style={{ fontSize: '0.72rem', opacity: 0.8 }}>({activeCount})</span>
            </button>

            <button
              type="button"
              onClick={() => setFilterMode('chatbot')}
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '5px',
                padding: '5px 12px',
                borderRadius: '8px',
                fontSize: '0.78rem',
                fontWeight: 600,
                cursor: 'pointer',
                border: filterMode === 'chatbot' ? '1px solid #6366f1' : '1px solid var(--border-color)',
                background: filterMode === 'chatbot' ? 'rgba(99, 102, 241, 0.08)' : 'var(--panel-bg, #ffffff)',
                color: filterMode === 'chatbot' ? '#6366f1' : 'var(--text-secondary)',
                transition: 'all 0.15s ease'
              }}
            >
              <MessageSquare size={12} />
              <span>Bật Chatbot</span>
              <span style={{ fontSize: '0.72rem', opacity: 0.8 }}>({chatbotCount})</span>
            </button>
          </div>
        </div>

        {/* Content Body */}
        {loading ? (
          <div style={{ 
            padding: '60px 20px', 
            textAlign: 'center', 
            color: 'var(--text-secondary)',
            background: 'var(--panel-bg, #ffffff)',
            borderRadius: '12px',
            border: '1px dashed var(--border-color)'
          }}>
            <Bot size={28} style={{ opacity: 0.4, margin: '0 auto 10px' }} />
            <div style={{ fontSize: '0.88rem', fontWeight: 500 }}>Đang tải danh sách tác nhân...</div>
          </div>
        ) : filteredAgents.length === 0 ? (
          <div style={{ 
            padding: '60px 20px', 
            textAlign: 'center', 
            color: 'var(--text-secondary)',
            background: 'var(--panel-bg, #ffffff)',
            borderRadius: '12px',
            border: '1px dashed var(--border-color)'
          }}>
            <Bot size={32} style={{ opacity: 0.35, margin: '0 auto 10px' }} />
            <div style={{ fontSize: '0.92rem', fontWeight: 600, color: 'var(--text-primary)' }}>
              Không tìm thấy tác nhân nào
            </div>
            <div style={{ fontSize: '0.8rem', marginTop: '4px' }}>
              {searchQuery 
                ? 'Thử thay đổi từ khóa tìm kiếm hoặc bỏ bộ lọc.' 
                : 'Bấm "Bots mẫu" để chọn từ 14 mẫu có sẵn hoặc bấm "Thêm" để tạo mới.'}
            </div>
          </div>
        ) : (
          <div style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fill, minmax(310px, 1fr))',
            gap: '16px'
          }}>
            {filteredAgents.map(agent => (
              <AgentCard
                key={agent.id}
                agent={agent}
                onActivate={handleActivate}
                onEdit={(a) => { setEditingAgent(a); setIsDrawerOpen(true); }}
                onDelete={handleDelete}
                onToggleChat={handleToggleChat}
              />
            ))}
          </div>
        )}
      </div>

      {/* Drawer & Modal */}
      <AgentDrawer
        isOpen={isDrawerOpen}
        onClose={() => setIsDrawerOpen(false)}
        onSave={handleSave}
        initialData={editingAgent}
      />

      <BotTemplateModal
        isOpen={isTemplateModalOpen}
        onClose={() => setIsTemplateModalOpen(false)}
        onHired={async (newEmp) => {
          setIsTemplateModalOpen(false);
          clearWorkforceCache();
          setSearchQuery('');
          setFilterMode('all');
          await loadAgents(false, true);
          if (typeof window !== 'undefined') {
            window.dispatchEvent(new CustomEvent('agent-profiles-updated'));
            window.dispatchEvent(new CustomEvent('workforce-updated'));
          }
          if (newEmp?.name) {
            setStatusNotice(`Đã tuyển dụng thành công tác nhân "${newEmp.name}" vào Đội ngũ Tác nhân!`);
            setTimeout(() => setStatusNotice(''), 5000);
          }
        }}
      />
    </div>
  );
}
