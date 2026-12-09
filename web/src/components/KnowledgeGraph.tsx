'use client';

import React, { useState, useEffect, useCallback, useMemo } from 'react';
import { getApiUrl } from '../utils/api';
import { useAppModal } from './AppModalProvider';

interface MemoryResponse {
  success: boolean;
  target: string;
  entries: string[];
  usage: string;
  entry_count: number;
  message?: string;
  error?: string;
}

type CategoryType = 'preferences' | 'environment' | 'conventions' | 'user_details' | 'general';

export default function KnowledgeGraph() {
  const [activeTab, setActiveTab] = useState<'agent' | 'user' | 'inspector' | 'providers' | 'persona'>('agent');
  const [agentMemories, setAgentMemories] = useState<string[]>([]);
  const [userMemories, setUserMemories] = useState<string[]>([]);
  const [disabledMemories, setDisabledMemories] = useState<Record<string, boolean>>({});
  const [personaContent, setPersonaContent] = useState<string>('');
  
  const [statsData, setStatsData] = useState<any>(null);
  const [inspectData, setInspectData] = useState<any>(null);

  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const { showAlert, showConfirm } = useAppModal();

  // Search and filter state
  const [searchQuery, setSearchQuery] = useState('');
  const [categoryFilter, setCategoryFilter] = useState<string>('all');

  // Modal / Form state
  const [showAddModal, setShowAddModal] = useState(false);
  const [newMemoryContent, setNewMemoryContent] = useState('');
  const [editingIndex, setEditingIndex] = useState<number | null>(null);
  const [editingContent, setEditingContent] = useState('');

  // Character calculation state
  const [agentChars, setAgentChars] = useState(0);
  const [userChars, setUserChars] = useState(0);

  const fetchMemoryData = useCallback(async (isRefresh = false) => {
    if (isRefresh) setRefreshing(true);
    else setLoading(true);
    setError(null);

    try {
      // 1. Fetch Agent Memory (MEMORY.md)
      const agentRes = await fetch(getApiUrl('/memory/entries/memory'));
      if (!agentRes.ok) throw new Error('Không thể tải bộ nhớ Agent.');
      const agentData: MemoryResponse = await agentRes.json();
      setAgentMemories(agentData.entries || []);
      
      const agentTotalChars = (agentData.entries || []).join('\n§\n').length;
      setAgentChars(agentTotalChars);

      // 2. Fetch User Profile (USER.md)
      const userRes = await fetch(getApiUrl('/memory/entries/user'));
      if (!userRes.ok) throw new Error('Không thể tải hồ sơ người dùng.');
      const userData: MemoryResponse = await userRes.json();
      setUserMemories(userData.entries || []);
      
      const userTotalChars = (userData.entries || []).join('\n§\n').length;
      setUserChars(userTotalChars);

      // 3. Fetch Persona (SOUL.md)
      const soulRes = await fetch(getApiUrl('/memory/layer/SOUL'));
      if (soulRes.ok) {
        const soulData = await soulRes.json();
        setPersonaContent(soulData.content || '');
      }

      // 4. Fetch Stats & Active Providers
      const statsRes = await fetch(getApiUrl('/memory/stats'));
      if (statsRes.ok) {
        const stData = await statsRes.json();
        setStatsData(stData);
      }

      // 5. Fetch Live Inspection
      const inspectRes = await fetch(getApiUrl('/memory/inspect'));
      if (inspectRes.ok) {
        const insData = await inspectRes.json();
        setInspectData(insData);
      }

    } catch (err: any) {
      console.error(err);
      setError(err.message || 'Có lỗi xảy ra khi tải dữ liệu bộ nhớ.');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  const toggleMemoryDisabled = (entryText: string) => {
    setDisabledMemories(prev => ({
      ...prev,
      [entryText]: !prev[entryText]
    }));
  };


  useEffect(() => {
    fetchMemoryData();
  }, [fetchMemoryData]);

  // ADD MEMORY
  const handleAddMemory = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newMemoryContent.trim()) return;

    const target = activeTab === 'agent' ? 'memory' : 'user';
    try {
      const res = await fetch(getApiUrl(`/memory/entries/${target}/add`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ content: newMemoryContent.trim() })
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Lỗi khi thêm bộ nhớ');

      // Refresh list
      setShowAddModal(false);
      setNewMemoryContent('');
      fetchMemoryData(true);
    } catch (err: any) {
      showAlert('Lỗi', `Thất bại: ${err.message}`);
    }
  };

  // DELETE MEMORY
  const handleDeleteMemory = async (contentToDelete: string) => {
    showConfirm('Xác nhận', 'Bạn có chắc chắn muốn xóa mẩu bộ nhớ này?', async () => {
      const target = activeTab === 'agent' ? 'memory' : 'user';
      try {
        const res = await fetch(getApiUrl(`/memory/entries/${target}/remove`), {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ old_text: contentToDelete })
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || 'Lỗi khi xóa bộ nhớ');

        fetchMemoryData(true);
      } catch (err: any) {
        showAlert('Lỗi', `Thất bại: ${err.message}`);
      }
    });
  };

  // REPLACE/EDIT MEMORY
  const handleEditMemory = async (oldText: string, newText: string) => {
    if (!newText.trim()) return;

    const target = activeTab === 'agent' ? 'memory' : 'user';
    try {
      const res = await fetch(getApiUrl(`/memory/entries/${target}/replace`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ old_text: oldText, new_content: newText.trim() })
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Lỗi khi cập nhật bộ nhớ');

      setEditingIndex(null);
      fetchMemoryData(true);
    } catch (err: any) {
      showAlert('Lỗi', `Thất bại: ${err.message}`);
    }
  };

  // Character calculations
  const agentLimit = 2200;
  const userLimit = 1375;
  const agentPct = Math.min(100, Math.round((agentChars / agentLimit) * 100));
  const userPct = Math.min(100, Math.round((userChars / userLimit) * 100));

  const memoriesList = activeTab === 'agent' ? agentMemories : userMemories;

  // Auto-categorize memory entries
  const getCategoryForMemory = useCallback((content: string): CategoryType => {
    const lowered = content.toLowerCase();
    if (lowered.includes('like') || lowered.includes('dislike') || lowered.includes('prefer') || lowered.includes('want') || lowered.includes('hate') || lowered.includes('habit')) {
      return 'preferences';
    }
    if (lowered.includes('os ') || lowered.includes('mac') || lowered.includes('linux') || lowered.includes('windows') || lowered.includes('env') || lowered.includes('path') || lowered.includes('directory') || lowered.includes('installed') || lowered.includes('version') || lowered.includes('port')) {
      return 'environment';
    }
    if (lowered.includes('convention') || lowered.includes('rule') || lowered.includes('style') || lowered.includes('guideline') || lowered.includes('lint') || lowered.includes('code') || lowered.includes('project') || lowered.includes('naming')) {
      return 'conventions';
    }
    if (lowered.includes('user') || lowered.includes('alice') || lowered.includes('bob') || lowered.includes('developer') || lowered.includes('name') || lowered.includes('role') || lowered.includes('occupation') || lowered.includes('job')) {
      return 'user_details';
    }
    return 'general';
  }, []);

  const getCategoryBadge = useCallback((category: CategoryType) => {
    switch (category) {
      case 'preferences':
        return { bg: 'rgba(16, 185, 129, 0.15)', text: '#10b981', label: 'Preferences', icon: '🎨' };
      case 'environment':
        return { bg: 'rgba(59, 130, 246, 0.15)', text: '#3b82f6', label: 'Environment', icon: '💻' };
      case 'conventions':
        return { bg: 'rgba(168, 85, 247, 0.15)', text: '#a855f7', label: 'Conventions', icon: '📏' };
      case 'user_details':
        return { bg: 'rgba(236, 72, 153, 0.15)', text: '#ec4899', label: 'User Profile', icon: '👤' };
      default:
        return { bg: 'rgba(107, 114, 128, 0.15)', text: '#8b949e', label: 'General', icon: '📌' };
    }
  }, []);

  // Filter memories list based on search and category tab
  const filteredMemories = useMemo(() => {
    return memoriesList.filter(entry => {
      const matchesSearch = entry.toLowerCase().includes(searchQuery.toLowerCase());
      const cat = getCategoryForMemory(entry);
      const matchesCategory = categoryFilter === 'all' || cat === categoryFilter;
      return matchesSearch && matchesCategory;
    });
  }, [memoriesList, searchQuery, categoryFilter, getCategoryForMemory]);

  // Compute stats on active list
  const categoryCounts = useMemo(() => {
    const counts = { preferences: 0, environment: 0, conventions: 0, user_details: 0, general: 0 };
    memoriesList.forEach(entry => {
      const cat = getCategoryForMemory(entry);
      counts[cat]++;
    });
    return counts;
  }, [memoriesList, getCategoryForMemory]);

  return (
    <div style={{
      display: 'flex',
      flexDirection: 'column',
      gap: '24px',
      width: '100%',
      height: '100%',
      overflowY: 'auto',
      padding: '24px',
      color: 'var(--text-primary)',
      fontFamily: 'inherit'
    }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <h1 style={{ fontSize: '2rem', fontWeight: 800, margin: 0, letterSpacing: '-0.025em', color: 'var(--text-primary)' }}>Memory Space</h1>
          <p style={{ color: 'var(--text-secondary)', marginTop: '6px', fontSize: '0.95rem', fontWeight: 400 }}>
            Visualizing and modifying agent recollections, user profiles, and operational guidelines.
          </p>
        </div>
        <button 
          onClick={() => fetchMemoryData(true)}
          disabled={refreshing}
          style={{
            background: 'var(--panel-bg)',
            border: '1px solid var(--border-color)',
            borderRadius: '10px',
            width: '40px',
            height: '40px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            cursor: 'pointer',
            color: 'var(--text-primary)',
            transition: 'all 0.2s ease',
            opacity: refreshing ? 0.5 : 1,
            boxShadow: '0 4px 12px rgba(0,0,0,0.1)'
          }}
          title="Tải lại bộ nhớ"
        >
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" style={{ animation: refreshing ? 'spin 1s linear infinite' : 'none' }}>
            <path d="M21.5 2v6h-6M21.34 15.57a10 10 0 1 1-.57-8.38l5.67-5.67" />
          </svg>
        </button>
      </div>

      {loading ? (
        <div style={{ padding: '80px 0', textAlign: 'center', color: 'var(--text-secondary)', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '16px' }}>
          <div className="pulse-loader"></div>
          <span>Đang đồng bộ dữ liệu bộ nhớ...</span>
        </div>
      ) : error ? (
        <div style={{ padding: '24px', background: 'rgba(248, 81, 73, 0.1)', border: '1px solid #f85149', borderRadius: '12px', color: '#f85149', fontSize: '0.95rem' }}>
          ⚠️ {error}
        </div>
      ) : (
        <>
          {/* Visual Cards Grid */}
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '24px' }}>
            {/* Card 1: Agent Memory */}
            <div style={{
              background: 'linear-gradient(135deg, rgba(59, 130, 246, 0.05) 0%, rgba(139, 92, 246, 0.05) 100%)',
              border: '1px solid var(--border-color)',
              borderRadius: '16px',
              padding: '24px',
              display: 'flex',
              flexDirection: 'column',
              gap: '16px',
              boxShadow: '0 8px 24px rgba(0,0,0,0.1)',
              position: 'relative'
            }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                  <span style={{ fontSize: '1.5rem' }}>🗄️</span>
                  <strong style={{ fontSize: '1.15rem', fontWeight: 700, color: 'var(--text-primary)' }}>Agent Memory</strong>
                </div>
                <span style={{ fontSize: '0.8rem', color: '#8b949e', background: 'rgba(255,255,255,0.05)', padding: '4px 8px', borderRadius: '12px' }}>
                  {agentMemories.length} records
                </span>
              </div>
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.85rem', color: 'var(--text-secondary)', marginBottom: '8px' }}>
                  <span>Dung lượng sử dụng</span>
                  <span style={{ fontWeight: 600 }}>{agentChars} / {agentLimit} chars ({agentPct}%)</span>
                </div>
                <div style={{ height: '8px', background: 'rgba(255,255,255,0.05)', borderRadius: '4px', overflow: 'hidden' }}>
                  <div style={{ 
                    width: `${agentPct}%`, 
                    height: '100%', 
                    background: 'linear-gradient(90deg, #3b82f6 0%, #8b5cf6 100%)', 
                    borderRadius: '4px', 
                    boxShadow: '0 0 12px rgba(59, 130, 246, 0.5)',
                    transition: 'width 0.4s cubic-bezier(0.4, 0, 0.2, 1)' 
                  }}></div>
                </div>
              </div>
            </div>

            {/* Card 2: User Profile */}
            <div style={{
              background: 'linear-gradient(135deg, rgba(236, 72, 153, 0.05) 0%, rgba(244, 63, 94, 0.05) 100%)',
              border: '1px solid var(--border-color)',
              borderRadius: '16px',
              padding: '24px',
              display: 'flex',
              flexDirection: 'column',
              gap: '16px',
              boxShadow: '0 8px 24px rgba(0,0,0,0.1)',
              position: 'relative'
            }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                  <span style={{ fontSize: '1.5rem' }}>👤</span>
                  <strong style={{ fontSize: '1.15rem', fontWeight: 700, color: 'var(--text-primary)' }}>User Profile</strong>
                </div>
                <span style={{ fontSize: '0.8rem', color: '#8b949e', background: 'rgba(255,255,255,0.05)', padding: '4px 8px', borderRadius: '12px' }}>
                  {userMemories.length} records
                </span>
              </div>
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.85rem', color: 'var(--text-secondary)', marginBottom: '8px' }}>
                  <span>Hồ sơ người dùng</span>
                  <span style={{ fontWeight: 600 }}>{userChars} / {userLimit} chars ({userPct}%)</span>
                </div>
                <div style={{ height: '8px', background: 'rgba(255,255,255,0.05)', borderRadius: '4px', overflow: 'hidden' }}>
                  <div style={{ 
                    width: `${userPct}%`, 
                    height: '100%', 
                    background: 'linear-gradient(90deg, #ec4899 0%, #f43f5e 100%)', 
                    borderRadius: '4px', 
                    boxShadow: '0 0 12px rgba(236, 72, 153, 0.5)',
                    transition: 'width 0.4s cubic-bezier(0.4, 0, 0.2, 1)' 
                  }}></div>
                </div>
              </div>
            </div>
          </div>

          {/* Navigation Tab Bar */}
          <div style={{
            display: 'flex',
            gap: '8px',
            borderBottom: '1px solid var(--border-color)',
            paddingBottom: '2px',
            marginTop: '8px'
          }}>
            <button 
              onClick={() => { setActiveTab('agent'); setCategoryFilter('all'); }}
              style={{
                background: 'transparent',
                border: 'none',
                borderBottom: activeTab === 'agent' ? '3px solid #3b82f6' : '3px solid transparent',
                color: activeTab === 'agent' ? '#3b82f6' : 'var(--text-secondary)',
                padding: '12px 16px',
                fontSize: '1rem',
                fontWeight: 600,
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                transition: 'all 0.2s ease-in-out'
              }}
            >
              <span>🗄️</span> Agent Memory
            </button>
            <button 
              onClick={() => { setActiveTab('user'); setCategoryFilter('all'); }}
              style={{
                background: 'transparent',
                border: 'none',
                borderBottom: activeTab === 'user' ? '3px solid #ec4899' : '3px solid transparent',
                color: activeTab === 'user' ? '#ec4899' : 'var(--text-secondary)',
                padding: '12px 16px',
                fontSize: '1rem',
                fontWeight: 600,
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                transition: 'all 0.2s ease-in-out'
              }}
            >
              <span>👤</span> User Profile
            </button>
            <button 
              onClick={() => setActiveTab('inspector')}
              style={{
                background: 'transparent',
                border: 'none',
                borderBottom: activeTab === 'inspector' ? '3px solid #f59e0b' : '3px solid transparent',
                color: activeTab === 'inspector' ? '#f59e0b' : 'var(--text-secondary)',
                padding: '12px 16px',
                fontSize: '1rem',
                fontWeight: 600,
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                transition: 'all 0.2s ease-in-out'
              }}
            >
              <span>🔍</span> Live Inspector
            </button>
            <button 
              onClick={() => setActiveTab('providers')}
              style={{
                background: 'transparent',
                border: 'none',
                borderBottom: activeTab === 'providers' ? '3px solid #a855f7' : '3px solid transparent',
                color: activeTab === 'providers' ? '#a855f7' : 'var(--text-secondary)',
                padding: '12px 16px',
                fontSize: '1rem',
                fontWeight: 600,
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                transition: 'all 0.2s ease-in-out'
              }}
            >
              <span>☁️</span> Providers ({statsData?.active_providers?.length || 1})
            </button>
            <button 
              onClick={() => setActiveTab('persona')}
              style={{
                background: 'transparent',
                border: 'none',
                borderBottom: activeTab === 'persona' ? '3px solid #10b981' : '3px solid transparent',
                color: activeTab === 'persona' ? '#10b981' : 'var(--text-secondary)',
                padding: '12px 16px',
                fontSize: '1rem',
                fontWeight: 600,
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                transition: 'all 0.2s ease-in-out'
              }}
            >
              <span>🧬</span> System Soul
            </button>
          </div>

          {/* Tab Content Panel */}
          {(activeTab === 'agent' || activeTab === 'user') && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
              
              {/* Search & Quick Filters Bar */}
              <div style={{ 
                display: 'flex', 
                flexDirection: 'column', 
                gap: '16px', 
                background: 'var(--panel-bg)', 
                border: '1px solid var(--border-color)', 
                borderRadius: '12px',
                padding: '16px',
                boxShadow: '0 4px 16px rgba(0,0,0,0.05)'
              }}>
                <div style={{ display: 'flex', gap: '12px' }}>
                  <div style={{ position: 'relative', flex: 1 }}>
                    <input
                      type="text"
                      placeholder="Tìm kiếm bộ nhớ hoặc cấu hình..."
                      value={searchQuery}
                      onChange={(e) => setSearchQuery(e.target.value)}
                      style={{
                        width: '100%',
                        background: 'rgba(0, 0, 0, 0.25)',
                        border: '1px solid var(--border-color)',
                        borderRadius: '8px',
                        padding: '10px 12px 10px 36px',
                        color: 'var(--text-primary)',
                        fontSize: '0.9rem',
                        outline: 'none',
                        transition: 'all 0.2s ease'
                      }}
                    />
                    <span style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)', opacity: 0.5, fontSize: '0.95rem' }}>🔍</span>
                    {searchQuery && (
                      <button 
                        onClick={() => setSearchQuery('')}
                        style={{ position: 'absolute', right: '12px', top: '50%', transform: 'translateY(-50%)', border: 'none', background: 'transparent', cursor: 'pointer', color: 'var(--text-secondary)' }}
                      >
                        ✕
                      </button>
                    )}
                  </div>
                  <button
                    onClick={() => setShowAddModal(true)}
                    style={{
                      background: activeTab === 'agent' ? 'linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%)' : 'linear-gradient(135deg, #db2777 0%, #be185d 100%)',
                      color: '#fff',
                      border: 'none',
                      borderRadius: '8px',
                      padding: '0 20px',
                      fontSize: '0.9rem',
                      fontWeight: 600,
                      cursor: 'pointer',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '8px',
                      boxShadow: '0 4px 12px rgba(0, 0, 0, 0.15)',
                      transition: 'all 0.2s ease'
                    }}
                  >
                    <span>+</span> Ghi Nhớ Mới
                  </button>
                </div>

                {/* Filter Badges */}
                <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', alignItems: 'center' }}>
                  <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', marginRight: '6px', fontWeight: 600 }}>Phân loại:</span>
                  
                  <button 
                    onClick={() => setCategoryFilter('all')}
                    style={{
                      border: 'none',
                      background: categoryFilter === 'all' ? 'var(--text-primary)' : 'rgba(255,255,255,0.05)',
                      color: categoryFilter === 'all' ? 'var(--bg-color)' : 'var(--text-secondary)',
                      padding: '6px 12px',
                      borderRadius: '20px',
                      fontSize: '0.8rem',
                      fontWeight: 600,
                      cursor: 'pointer',
                      transition: 'all 0.2s ease'
                    }}
                  >
                    All ({memoriesList.length})
                  </button>

                  {(['preferences', 'environment', 'conventions', 'user_details', 'general'] as CategoryType[]).map(cat => {
                    const meta = getCategoryBadge(cat);
                    const count = categoryCounts[cat];
                    const active = categoryFilter === cat;
                    if (count === 0 && !active) return null;

                    return (
                      <button
                        key={cat}
                        onClick={() => setCategoryFilter(cat)}
                        style={{
                          border: active ? `1px solid ${meta.text}` : '1px solid transparent',
                          background: active ? meta.bg : 'rgba(255,255,255,0.03)',
                          color: meta.text,
                          padding: '6px 12px',
                          borderRadius: '20px',
                          fontSize: '0.8rem',
                          fontWeight: 600,
                          cursor: 'pointer',
                          display: 'flex',
                          alignItems: 'center',
                          gap: '6px',
                          transition: 'all 0.2s ease'
                        }}
                      >
                        <span>{meta.icon}</span> {meta.label} ({count})
                      </button>
                    );
                  })}
                </div>
              </div>

              {/* Memories List */}
              <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
                {filteredMemories.length === 0 ? (
                  <div style={{
                    padding: '48px',
                    border: '2px dashed var(--border-color)',
                    borderRadius: '12px',
                    textAlign: 'center',
                    color: 'var(--text-secondary)',
                    fontSize: '0.95rem',
                    background: 'rgba(255,255,255,0.02)'
                  }}>
                    🔍 Không tìm thấy mẩu ghi nhớ nào khớp với lựa chọn bộ lọc.
                  </div>
                ) : (
                  filteredMemories.map((entry, index) => {
                    const originalIndex = memoriesList.indexOf(entry);
                    const cat = getCategoryForMemory(entry);
                    const meta = getCategoryBadge(cat);
                    const isOff = !!disabledMemories[entry];

                    return (
                      <div 
                        key={originalIndex}
                        className="memory-card"
                        style={{
                          background: isOff ? 'rgba(255,255,255,0.02)' : 'var(--panel-bg)',
                          border: isOff ? '1px dashed var(--border-color)' : '1px solid var(--border-color)',
                          borderRadius: '12px',
                          padding: '20px',
                          display: 'flex',
                          flexDirection: 'column',
                          gap: '14px',
                          opacity: isOff ? 0.5 : 1,
                          boxShadow: isOff ? 'none' : '0 4px 16px rgba(0,0,0,0.05)',
                          transition: 'all 0.3s cubic-bezier(0.4, 0, 0.2, 1)',
                        }}
                      >
                        {editingIndex === originalIndex ? (
                          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                            <textarea
                              value={editingContent}
                              onChange={(e) => setEditingContent(e.target.value)}
                              rows={3}
                              style={{
                                width: '100%',
                                background: 'rgba(0,0,0,0.25)',
                                border: '1px solid var(--border-color)',
                                borderRadius: '8px',
                                padding: '12px',
                                color: 'var(--text-primary)',
                                fontSize: '0.92rem',
                                outline: 'none',
                                resize: 'vertical'
                              }}
                            />
                            <div style={{ display: 'flex', gap: '8px', justifyContent: 'flex-end' }}>
                              <button
                                onClick={() => setEditingIndex(null)}
                                style={{
                                  background: 'transparent',
                                  border: '1px solid var(--border-color)',
                                  borderRadius: '6px',
                                  padding: '6px 12px',
                                  fontSize: '0.85rem',
                                  color: 'var(--text-secondary)',
                                  cursor: 'pointer',
                                  fontWeight: 600
                                }}
                              >
                                Hủy
                              </button>
                              <button
                                onClick={() => handleEditMemory(entry, editingContent)}
                                style={{
                                  background: '#238636',
                                  border: 'none',
                                  borderRadius: '6px',
                                  padding: '6px 14px',
                                  fontSize: '0.85rem',
                                  color: '#fff',
                                  fontWeight: 600,
                                  cursor: 'pointer'
                                }}
                              >
                                Lưu thay đổi
                              </button>
                            </div>
                          </div>
                        ) : (
                          <>
                            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                                <span style={{
                                  background: meta.bg,
                                  color: meta.text,
                                  padding: '4px 10px',
                                  borderRadius: '20px',
                                  fontSize: '0.75rem',
                                  fontWeight: 700,
                                  display: 'flex',
                                  alignItems: 'center',
                                  gap: '4px'
                                }}>
                                  <span>{meta.icon}</span> {meta.label.toUpperCase()}
                                </span>
                                {isOff && (
                                  <span style={{ fontSize: '0.75rem', color: '#f59e0b', background: 'rgba(245, 158, 11, 0.15)', padding: '2px 8px', borderRadius: '10px', fontWeight: 600 }}>
                                    ⏸️ TẠM KHÓA
                                  </span>
                                )}
                              </div>
                              
                              <div style={{ display: 'flex', gap: '8px' }}>
                                <button
                                  onClick={() => toggleMemoryDisabled(entry)}
                                  title={isOff ? "Bật lại ghi nhớ này" : "Tạm tắt ghi nhớ này"}
                                  style={{
                                    background: 'transparent',
                                    border: 'none',
                                    color: isOff ? '#10b981' : '#f59e0b',
                                    fontSize: '0.85rem',
                                    cursor: 'pointer',
                                    padding: '4px 8px',
                                    borderRadius: '6px'
                                  }}
                                >
                                  {isOff ? '▶️ Enable' : '⏸️ Disable'}
                                </button>
                                <button 
                                  onClick={() => {
                                    setEditingIndex(originalIndex);
                                    setEditingContent(entry);
                                  }}
                                  style={{
                                    background: 'transparent',
                                    border: 'none',
                                    color: 'var(--text-secondary)',
                                    cursor: 'pointer',
                                    padding: '4px 8px',
                                    borderRadius: '6px',
                                    fontSize: '0.85rem',
                                    fontWeight: 500,
                                    display: 'flex',
                                    alignItems: 'center',
                                    gap: '4px'
                                  }}
                                >
                                  ✏️ Edit
                                </button>
                                <button 
                                  onClick={() => handleDeleteMemory(entry)}
                                  style={{
                                    background: 'transparent',
                                    border: 'none',
                                    color: '#f85149',
                                    cursor: 'pointer',
                                    padding: '4px 8px',
                                    borderRadius: '6px',
                                    fontSize: '0.85rem',
                                    fontWeight: 500,
                                    display: 'flex',
                                    alignItems: 'center',
                                    gap: '4px'
                                  }}
                                >
                                  🗑️ Delete
                                </button>
                              </div>
                            </div>
                            
                            <div style={{ 
                              fontSize: '1rem', 
                              color: 'var(--text-primary)', 
                              lineHeight: '1.6', 
                              whiteSpace: 'pre-wrap',
                              fontWeight: 450
                            }}>
                              {entry}
                            </div>
                          </>
                        )}
                      </div>
                    );
                  })
                )}
              </div>
            </div>
          )}

          {activeTab === 'inspector' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
              <div>
                <h3 style={{ fontSize: '1.2rem', fontWeight: 700, margin: 0, color: '#f59e0b' }}>🔍 Live Context Inspector</h3>
                <p style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginTop: '4px' }}>
                  Xem thời gian thực khối dữ liệu memory mà Agent OS đóng gói & tiêm vào System Prompt của Agent trước mỗi lượt xử lý.
                </p>
              </div>

              <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                <div style={{ background: 'var(--panel-bg)', border: '1px solid var(--border-color)', borderRadius: '12px', padding: '20px' }}>
                  <h4 style={{ margin: '0 0 10px 0', color: 'var(--text-primary)' }}>System Prompt Memory Block</h4>
                  <pre style={{ background: 'var(--bg-color)', padding: '14px', borderRadius: '8px', fontSize: '0.85rem', overflowX: 'auto', color: '#10b981', border: '1px solid var(--border-color)' }}>
                    {inspectData?.system_prompt_memory_block || 'Chưa có dữ liệu.'}
                  </pre>
                </div>

                <div style={{ background: 'var(--panel-bg)', border: '1px solid var(--border-color)', borderRadius: '12px', padding: '20px' }}>
                  <h4 style={{ margin: '0 0 10px 0', color: 'var(--text-primary)' }}>Fenced Recall Block (&lt;memory-context&gt;)</h4>
                  <pre style={{ background: 'var(--bg-color)', padding: '14px', borderRadius: '8px', fontSize: '0.85rem', overflowX: 'auto', color: '#3b82f6', border: '1px solid var(--border-color)' }}>
                    {inspectData?.prefetched_context_block || 'Không có dữ liệu prefetched.'}
                  </pre>
                </div>
              </div>
            </div>
          )}

          {activeTab === 'providers' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
              <div>
                <h3 style={{ fontSize: '1.2rem', fontWeight: 700, margin: 0 }}>Server-Side Memory Providers</h3>
                <p style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginTop: '4px' }}>
                  Pluggable external server-side memory providers registered inside MemoryManager engine.
                </p>
              </div>
              
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px' }}>
                {statsData?.active_providers?.map((prov: any) => (
                  <div key={prov.name} style={{ 
                    background: 'linear-gradient(135deg, rgba(56, 139, 253, 0.05) 0%, rgba(56, 139, 253, 0.1) 100%)', 
                    border: '1px solid #388bfd', 
                    borderRadius: '12px', 
                    padding: '20px', 
                    display: 'flex', 
                    flexDirection: 'column', 
                    gap: '12px',
                    boxShadow: '0 4px 16px rgba(56, 139, 253, 0.1)'
                  }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <span style={{ fontSize: '1.4rem' }}>{prov.name === 'builtin' ? '🏠' : '⚡'}</span>
                        <strong style={{ color: 'var(--text-primary)', fontSize: '1.05rem', textTransform: 'capitalize' }}>{prov.name} Provider</strong>
                      </div>
                      <span style={{ fontSize: '0.75rem', background: 'rgba(56, 139, 253, 0.25)', color: '#58a6ff', padding: '4px 10px', borderRadius: '12px', fontWeight: 700 }}>
                        {prov.available ? 'ACTIVE & ONLINE' : 'OFFLINE'}
                      </span>
                    </div>
                    <p style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', margin: 0, lineHeight: 1.5 }}>
                      Registered in MemoryManager. Tools count: <strong>{prov.tools_count}</strong>. Non-blocking async background worker synchronization enabled.
                    </p>
                  </div>
                ))}

                {['Honcho', 'Mem0', 'Hindsight', 'Supermemory', 'ByteRover'].filter(n => !statsData?.active_providers?.some((p: any) => p.name.toLowerCase() === n.toLowerCase())).map((name) => (
                  <div key={name} style={{ 
                    background: 'var(--panel-bg)', 
                    border: '1px solid var(--border-color)', 
                    borderRadius: '12px', 
                    padding: '20px', 
                    display: 'flex', 
                    flexDirection: 'column', 
                    gap: '12px', 
                    opacity: 0.65,
                    transition: 'all 0.2s ease'
                  }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <span style={{ fontSize: '1.4rem' }}>☁️</span>
                        <strong style={{ color: 'var(--text-primary)', fontSize: '1.05rem' }}>{name} Provider</strong>
                      </div>
                      <span style={{ fontSize: '0.75rem', background: 'rgba(255,255,255,0.05)', color: 'var(--text-secondary)', padding: '4px 10px', borderRadius: '12px', fontWeight: 600 }}>AVAILABLE PLUGIN</span>
                    </div>
                    <p style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', margin: 0, lineHeight: 1.5 }}>
                      Pluggable external memory module. Register provider instance in `MemoryManager` to activate.
                    </p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {activeTab === 'persona' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
              <div>
                <h3 style={{ fontSize: '1.2rem', fontWeight: 700, margin: 0 }}>System Soul (SOUL.md)</h3>
                <p style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginTop: '4px' }}>
                  Defines the core personality, guidelines, and behavioral limits of the active Agent OS profile.
                </p>
              </div>
              <div style={{
                background: 'var(--panel-bg)',
                border: '1px solid var(--border-color)',
                borderRadius: '12px',
                padding: '24px',
                fontSize: '0.92rem',
                lineHeight: '1.7',
                color: '#e6edf3',
                fontFamily: 'SFMono-Regular, Consolas, "Liberation Mono", Menlo, monospace',
                whiteSpace: 'pre-wrap',
                maxHeight: '520px',
                overflowY: 'auto',
                boxShadow: 'inset 0 4px 20px rgba(0,0,0,0.3)',
                backgroundBlendMode: 'overlay'
              }}>
                {personaContent || 'Chưa định nghĩa SOUL.md'}
              </div>
            </div>
          )}
        </>
      )}

      {/* Add Memory Modal */}
      {showAddModal && (
        <div style={{
          position: 'fixed',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          background: 'rgba(0, 0, 0, 0.75)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          zIndex: 1000,
          backdropFilter: 'blur(8px)'
        }}>
          <form 
            onSubmit={handleAddMemory}
            style={{
              background: 'var(--panel-bg)',
              border: '1px solid var(--border-color)',
              borderRadius: '16px',
              padding: '28px',
              width: '100%',
              maxWidth: '520px',
              display: 'flex',
              flexDirection: 'column',
              gap: '20px',
              boxShadow: '0 24px 64px rgba(0,0,0,0.5)'
            }}
          >
            <div>
              <h3 style={{ margin: 0, fontSize: '1.3rem', fontWeight: 700, color: 'var(--text-primary)' }}>Thêm ghi chú bộ nhớ mới</h3>
              <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem', marginTop: '4px' }}>
                Nội dung sẽ được thêm vào {activeTab === 'agent' ? 'MEMORY.md (Bộ nhớ Agent)' : 'USER.md (Hồ sơ Người dùng)'}.
              </p>
            </div>

            <textarea
              required
              autoFocus
              placeholder="Ví dụ: Người dùng thích sử dụng ngôn ngữ súc tích trong câu trả lời..."
              value={newMemoryContent}
              onChange={(e) => setNewMemoryContent(e.target.value)}
              rows={5}
              style={{
                width: '100%',
                background: 'rgba(0,0,0,0.3)',
                border: '1px solid var(--border-color)',
                borderRadius: '8px',
                padding: '14px',
                color: 'var(--text-primary)',
                fontSize: '0.92rem',
                outline: 'none',
                resize: 'none',
                lineHeight: '1.5'
              }}
            />

            <div style={{ display: 'flex', gap: '12px', justifyContent: 'flex-end' }}>
              <button
                type="button"
                onClick={() => {
                  setShowAddModal(false);
                  setNewMemoryContent('');
                }}
                style={{
                  background: 'transparent',
                  border: '1px solid var(--border-color)',
                  borderRadius: '8px',
                  padding: '10px 20px',
                  color: 'var(--text-secondary)',
                  fontWeight: 600,
                  cursor: 'pointer',
                  fontSize: '0.9rem'
                }}
              >
                Hủy bỏ
              </button>
              <button
                type="submit"
                style={{
                  background: activeTab === 'agent' ? 'linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%)' : 'linear-gradient(135deg, #db2777 0%, #be185d 100%)',
                  color: '#fff',
                  border: 'none',
                  borderRadius: '8px',
                  padding: '10px 24px',
                  fontWeight: 600,
                  cursor: 'pointer',
                  fontSize: '0.9rem',
                  boxShadow: '0 4px 12px rgba(0,0,0,0.1)'
                }}
              >
                Xác nhận
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Styles & Animation keyframes */}
      <style jsx global>{`
        @keyframes spin {
          0% { transform: rotate(0deg); }
          100% { transform: rotate(360deg); }
        }
        .pulse-loader {
          width: 32px;
          height: 32px;
          border-radius: 50%;
          background: #3b82f6;
          box-shadow: 0 0 0 0 rgba(59, 130, 246, 0.7);
          animation: pulse 1.5s infinite cubic-bezier(0.66, 0, 0, 1);
        }
        @keyframes pulse {
          to {
            box-shadow: 0 0 0 16px rgba(59, 130, 246, 0);
          }
        }
        .memory-card:hover {
          border-color: #3b82f6 !important;
          transform: translateY(-2px);
          box-shadow: 0 8px 30px rgba(0,0,0,0.12) !important;
        }
        [data-theme='dark'] .memory-card:hover {
          border-color: rgba(56, 139, 253, 0.4) !important;
          box-shadow: 0 8px 30px rgba(0,0,0,0.4) !important;
        }
      `}</style>
    </div>
  );
}
