'use client';

import React, { useState, useRef, useEffect, useMemo, useCallback } from 'react';
import {
  Users, ChevronDown, Plus, Search, Check,
  Sliders, Rocket, Cpu, Terminal, X
} from 'lucide-react';

export interface CrewItem {
  id: string;
  name: string;
  domain_type?: string;
  status?: string;
  members_count?: number;
  members?: any[];
  goals_count?: number;
  description?: string;
}

export interface TeamSelectorDropdownProps {
  crews: CrewItem[];
  activeCrewId: string;
  onSelectCrew: (crewId: string) => void;
  onCreateCrew: () => void;
}

export default function TeamSelectorDropdown({
  crews,
  activeCrewId,
  onSelectCrew,
  onCreateCrew
}: TeamSelectorDropdownProps) {
  const [isOpen, setIsOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const dropdownRef = useRef<HTMLDivElement>(null);
  const searchInputRef = useRef<HTMLInputElement>(null);

  // Active crew object
  const activeCrew = useMemo(() => {
    return crews.find(c => c.id === activeCrewId) || (crews.length > 0 ? crews[0] : null);
  }, [crews, activeCrewId]);

  // Close dropdown on outside click or escape
  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target as Node)) {
        setIsOpen(false);
      }
    };
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setIsOpen(false);
      }
    };
    if (isOpen) {
      document.addEventListener('mousedown', handleClickOutside);
      document.addEventListener('keydown', handleKeyDown);
      setTimeout(() => {
        searchInputRef.current?.focus();
      }, 50);
    }
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, [isOpen]);

  // Helper: Domain info & icon representation
  const getDomainMeta = useCallback((crew?: CrewItem | null) => {
    if (!crew) {
      return {
        icon: <Users size={15} />,
        bg: 'rgba(99, 102, 241, 0.1)',
        color: '#6366f1'
      };
    }
    const domain = (crew.domain_type || '').toUpperCase();
    const nameLower = (crew.name || '').toLowerCase();

    if (domain.includes('FINANCE') || nameLower.includes('fin') || nameLower.includes('risk') || nameLower.includes('toán')) {
      return {
        icon: <Sliders size={15} />,
        bg: 'rgba(71, 85, 105, 0.12)',
        color: '#475569'
      };
    }
    if (domain.includes('HR') || nameLower.includes('hr') || nameLower.includes('recruitment') || nameLower.includes('nhân sự')) {
      return {
        icon: <Users size={15} />,
        bg: 'rgba(168, 85, 247, 0.12)',
        color: '#9333ea'
      };
    }
    if (domain.includes('SALES') || nameLower.includes('sale') || nameLower.includes('growth') || nameLower.includes('market')) {
      return {
        icon: <Rocket size={15} />,
        bg: 'rgba(99, 102, 241, 0.12)',
        color: '#6366f1'
      };
    }
    if (domain.includes('DESIGN') || nameLower.includes('ux') || nameLower.includes('ui') || nameLower.includes('thiết kế')) {
      return {
        icon: <Cpu size={15} />,
        bg: 'rgba(236, 72, 153, 0.12)',
        color: '#db2777'
      };
    }
    return {
      icon: <Terminal size={15} />,
      bg: 'rgba(16, 185, 129, 0.12)',
      color: '#059669'
    };
  }, []);

  const activeMeta = getDomainMeta(activeCrew);

  // Filtered crews for dropdown
  const filteredCrews = useMemo(() => {
    if (!searchQuery.trim()) return crews;
    const q = searchQuery.toLowerCase().trim();
    return crews.filter(c =>
      c.name.toLowerCase().includes(q) ||
      (c.description && c.description.toLowerCase().includes(q))
    );
  }, [crews, searchQuery]);

  const activeBotCount = useMemo(() => {
    if (!activeCrew) return 0;
    return activeCrew.members_count ?? (activeCrew.members ? activeCrew.members.length + 1 : 1);
  }, [activeCrew]);

  return (
    <div
      ref={dropdownRef}
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: '6px',
        position: 'relative',
        zIndex: 110
      }}
    >
      {/* 1. Trigger Button: Active Team Selector */}
      <button
        type="button"
        onClick={() => setIsOpen(!isOpen)}
        title="Nhấp để chuyển đổi đội ngũ (Team)"
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: '8px',
          padding: '5px 10px 5px 8px',
          height: '34px',
          borderRadius: '9px',
          background: isOpen ? 'var(--hover-bg, rgba(99, 102, 241, 0.08))' : 'var(--panel-bg, #ffffff)',
          border: `1px solid ${isOpen ? '#6366f1' : 'var(--border-color, #e2e8f0)'}`,
          cursor: 'pointer',
          transition: 'all 0.15s ease',
          boxShadow: '0 1px 3px rgba(0, 0, 0, 0.04)',
          maxWidth: '260px'
        }}
        onMouseEnter={e => {
          e.currentTarget.style.borderColor = '#6366f1';
          e.currentTarget.style.boxShadow = '0 2px 6px rgba(99, 102, 241, 0.12)';
        }}
        onMouseLeave={e => {
          if (!isOpen) {
            e.currentTarget.style.borderColor = 'var(--border-color, #e2e8f0)';
            e.currentTarget.style.boxShadow = '0 1px 3px rgba(0, 0, 0, 0.04)';
          }
        }}
      >
        {/* Domain Icon */}
        <div style={{
          width: '22px',
          height: '22px',
          borderRadius: '6px',
          background: activeMeta.bg,
          color: activeMeta.color,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          flexShrink: 0
        }}>
          {activeMeta.icon}
        </div>

        {/* Team Name */}
        <span style={{
          fontSize: '0.86rem',
          fontWeight: 700,
          color: 'var(--text-primary, #0f172a)',
          overflow: 'hidden',
          textOverflow: 'ellipsis',
          whiteSpace: 'nowrap',
          maxWidth: '180px'
        }}>
          {activeCrew?.name || 'Chọn đội ngũ'}
        </span>

        {/* Chevron Icon */}
        <ChevronDown
          size={14}
          style={{
            color: 'var(--text-secondary, #64748b)',
            transform: isOpen ? 'rotate(180deg)' : 'none',
            transition: 'transform 0.15s ease',
            flexShrink: 0
          }}
        />
      </button>

      {/* 2. Inline "+" Button: Tạo Đội Ngũ Mới */}
      <button
        type="button"
        onClick={onCreateCrew}
        title="Khởi tạo Đội ngũ mới (+)"
        style={{
          width: '34px',
          height: '34px',
          borderRadius: '9px',
          background: '#4f46e5',
          border: 'none',
          color: '#ffffff',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          cursor: 'pointer',
          flexShrink: 0,
          boxShadow: '0 2px 6px rgba(79, 70, 229, 0.3)',
          transition: 'transform 0.12s ease'
        }}
        onMouseEnter={e => e.currentTarget.style.transform = 'scale(1.05)'}
        onMouseLeave={e => e.currentTarget.style.transform = 'scale(1)'}
      >
        <Plus size={17} />
      </button>

      {/* 3. Popover Dropdown Danh sách Teams */}
      {isOpen && (
        <div style={{
          position: 'absolute',
          top: 'calc(100% + 8px)',
          right: 0,
          width: '320px',
          maxWidth: '92vw',
          background: 'var(--panel-bg, #ffffff)',
          border: '1px solid var(--border-color, #e2e8f0)',
          borderRadius: '14px',
          boxShadow: '0 16px 40px rgba(0, 0, 0, 0.16)',
          zIndex: 120,
          overflow: 'hidden',
          display: 'flex',
          flexDirection: 'column',
          animation: 'fadeInScale 0.15s cubic-bezier(0.16, 1, 0.3, 1)'
        }}>
          {/* Header Popover */}
          <div style={{
            padding: '12px 14px 10px 14px',
            borderBottom: '1px solid var(--border-color, #f1f5f9)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            background: 'var(--panel-bg, #ffffff)'
          }}>
            <span style={{
              fontSize: '0.74rem',
              fontWeight: 800,
              textTransform: 'uppercase',
              letterSpacing: '0.05em',
              color: 'var(--text-secondary, #64748b)'
            }}>
              DANH SÁCH ĐỘI NGŨ ({crews.length})
            </span>
          </div>

          {/* Search box nếu danh sách > 3 teams */}
          {crews.length > 3 && (
            <div style={{ padding: '8px 12px 6px 12px' }}>
              <div style={{
                position: 'relative',
                display: 'flex',
                alignItems: 'center'
              }}>
                <Search size={13} style={{ position: 'absolute', left: '10px', color: 'var(--text-secondary, #94a3b8)' }} />
                <input
                  ref={searchInputRef}
                  type="text"
                  value={searchQuery}
                  onChange={e => setSearchQuery(e.target.value)}
                  placeholder="Tìm kiếm team..."
                  style={{
                    width: '100%',
                    padding: '6px 26px 6px 28px',
                    borderRadius: '8px',
                    border: '1px solid var(--border-color, #e2e8f0)',
                    background: 'var(--hover-bg, #f8fafc)',
                    color: 'var(--text-primary, #0f172a)',
                    fontSize: '0.82rem',
                    outline: 'none',
                    boxSizing: 'border-box'
                  }}
                />
                {searchQuery && (
                  <button
                    type="button"
                    onClick={() => setSearchQuery('')}
                    style={{
                      position: 'absolute',
                      right: '6px',
                      background: 'none',
                      border: 'none',
                      color: 'var(--text-secondary)',
                      cursor: 'pointer',
                      padding: '2px'
                    }}
                  >
                    <X size={12} />
                  </button>
                )}
              </div>
            </div>
          )}

          {/* Danh sách các teams */}
          <div
            className="hover-scroll-container"
            style={{
              maxHeight: '260px',
              overflowY: 'auto',
              padding: '6px 8px',
              display: 'flex',
              flexDirection: 'column',
              gap: '3px'
            }}
          >
            {filteredCrews.length === 0 ? (
              <div style={{ padding: '24px 16px', textAlign: 'center', color: 'var(--text-secondary)', fontSize: '0.8rem' }}>
                {searchQuery ? 'Không tìm thấy đội ngũ phù hợp' : 'Chưa có đội ngũ nào'}
              </div>
            ) : (
              filteredCrews.map(crew => {
                const isSelected = crew.id === activeCrew?.id;
                const meta = getDomainMeta(crew);
                const botCount = crew.members_count ?? (crew.members ? crew.members.length + 1 : 1);
                const goalCount = crew.goals_count ?? 0;

                return (
                  <button
                    key={crew.id}
                    type="button"
                    onClick={() => {
                      onSelectCrew(crew.id);
                      setIsOpen(false);
                      setSearchQuery('');
                    }}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      padding: '8px 10px',
                      borderRadius: '8px',
                      border: 'none',
                      background: isSelected ? 'rgba(99, 102, 241, 0.08)' : 'transparent',
                      cursor: 'pointer',
                      textAlign: 'left',
                      transition: 'background 0.12s ease',
                      width: '100%',
                      boxSizing: 'border-box'
                    }}
                    onMouseEnter={e => {
                      if (!isSelected) e.currentTarget.style.background = 'var(--hover-bg, rgba(0, 0, 0, 0.03))';
                    }}
                    onMouseLeave={e => {
                      if (!isSelected) e.currentTarget.style.background = 'transparent';
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', gap: '10px', minWidth: 0, flex: 1 }}>
                      {/* Icon */}
                      <div style={{
                        width: '28px',
                        height: '28px',
                        borderRadius: '7px',
                        background: meta.bg,
                        color: meta.color,
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        flexShrink: 0
                      }}>
                        {meta.icon}
                      </div>

                      {/* Info */}
                      <div style={{ minWidth: 0, flex: 1 }}>
                        <div style={{
                          fontSize: '0.84rem',
                          fontWeight: isSelected ? 700 : 600,
                          color: isSelected ? '#4338ca' : 'var(--text-primary, #0f172a)',
                          overflow: 'hidden',
                          textOverflow: 'ellipsis',
                          whiteSpace: 'nowrap'
                        }}>
                          {crew.name}
                        </div>
                        <div style={{
                          fontSize: '0.7rem',
                          color: 'var(--text-secondary, #64748b)',
                          marginTop: '1px'
                        }}>
                          {botCount} Bots · {goalCount} Mục tiêu
                        </div>
                      </div>
                    </div>

                    {/* Active checkmark */}
                    {isSelected && (
                      <Check size={16} style={{ color: '#4f46e5', flexShrink: 0, marginLeft: '6px' }} />
                    )}
                  </button>
                );
              })
            )}
          </div>

          {/* Bottom Action: Tạo Đội Ngũ Mới */}
          <div style={{
            padding: '8px 10px',
            borderTop: '1px solid var(--border-color, #f1f5f9)',
            background: 'var(--hover-bg, #f8fafc)'
          }}>
            <button
              type="button"
              onClick={() => {
                onCreateCrew();
                setIsOpen(false);
              }}
              style={{
                width: '100%',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                gap: '6px',
                padding: '7px 12px',
                borderRadius: '8px',
                border: '1px solid rgba(99, 102, 241, 0.25)',
                background: 'rgba(99, 102, 241, 0.08)',
                color: '#4f46e5',
                fontSize: '0.8rem',
                fontWeight: 600,
                cursor: 'pointer',
                transition: 'all 0.15s ease'
              }}
              onMouseEnter={e => {
                e.currentTarget.style.background = '#4f46e5';
                e.currentTarget.style.color = '#ffffff';
              }}
              onMouseLeave={e => {
                e.currentTarget.style.background = 'rgba(99, 102, 241, 0.08)';
                e.currentTarget.style.color = '#4f46e5';
              }}
            >
              <Plus size={15} />
              <span>Khởi tạo Đội ngũ mới</span>
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
