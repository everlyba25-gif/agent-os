"use client";

import React, { useState, useRef, useEffect } from 'react';
import { ChevronDown, Check, Zap } from 'lucide-react';
import { DocumentProfile } from '../../types';

interface ProfileSelectorProps {
  profiles: DocumentProfile[];
  selectedProfileId: string;
  onSelectProfile: (profileId: string) => void;
}

export default function ProfileSelector({
  profiles,
  selectedProfileId,
  onSelectProfile
}: ProfileSelectorProps) {
  const [isOpen, setIsOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);

  const currentProfile = profiles.find(p => p.id === selectedProfileId) || profiles[0] || {
    id: 'default',
    name: 'Trợ lý Toàn diện',
    icon: '⚡',
    color: '#3b82f6',
    description: 'Trợ lý tổng hợp mặc định'
  };

  useEffect(() => {
    function handleClickOutside(e: MouseEvent) {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setIsOpen(false);
      }
    }
    if (isOpen) {
      document.addEventListener('mousedown', handleClickOutside);
    }
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
    };
  }, [isOpen]);

  return (
    <div
      data-testid="profile-selector"
      ref={containerRef}
      style={{ position: 'relative' }}
    >
      <button
        type="button"
        onClick={() => setIsOpen(!isOpen)}
        style={{
          background: '#ffffff',
          border: `1px solid ${isOpen ? currentProfile.color : '#e2e8f0'}`,
          borderRadius: '8px',
          padding: '5px 11px',
          display: 'flex',
          alignItems: 'center',
          gap: '7px',
          cursor: 'pointer',
          fontSize: '0.84rem',
          fontWeight: 600,
          color: '#0f172a',
          boxShadow: isOpen ? `0 0 0 2px ${currentProfile.color}25` : 'none',
          transition: 'all 0.15s ease'
        }}
      >
        <span style={{ fontSize: '1rem', lineHeight: 1 }}>{currentProfile.icon}</span>
        <span style={{ color: currentProfile.color }}>{currentProfile.name}</span>
        <ChevronDown
          size={14}
          style={{
            color: '#64748b',
            transform: isOpen ? 'rotate(180deg)' : 'none',
            transition: 'transform 0.2s ease'
          }}
        />
      </button>

      {isOpen && (
        <div
          style={{
            position: 'absolute',
            left: 0,
            top: '38px',
            width: '310px',
            maxHeight: '380px',
            overflowY: 'auto',
            background: '#ffffff',
            border: '1px solid #e2e8f0',
            borderRadius: '12px',
            boxShadow: '0 8px 24px rgba(0,0,0,0.12)',
            zIndex: 100,
            padding: '8px',
            display: 'flex',
            flexDirection: 'column',
            gap: '4px'
          }}
        >
          <div
            style={{
              padding: '6px 8px',
              fontSize: '0.72rem',
              fontWeight: 700,
              color: '#64748b',
              textTransform: 'uppercase',
              letterSpacing: '0.05em',
              borderBottom: '1px solid #f1f5f9',
              marginBottom: '4px'
            }}
          >
            Lựa chọn Profile Agent cho Tài liệu
          </div>

          {profiles.map((p) => {
            const isSelected = p.id === selectedProfileId;
            return (
              <div
                key={p.id}
                onClick={() => {
                  onSelectProfile(p.id);
                  setIsOpen(false);
                }}
                style={{
                  padding: '8px 10px',
                  borderRadius: '8px',
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'flex-start',
                  gap: '10px',
                  background: isSelected ? `${p.color}10` : 'transparent',
                  border: isSelected ? `1px solid ${p.color}40` : '1px solid transparent',
                  transition: 'background 0.15s ease'
                }}
                onMouseEnter={(e) => {
                  if (!isSelected) e.currentTarget.style.background = '#f8fafc';
                }}
                onMouseLeave={(e) => {
                  if (!isSelected) e.currentTarget.style.background = 'transparent';
                }}
              >
                <span style={{ fontSize: '1.25rem', lineHeight: 1, marginTop: '2px' }}>{p.icon}</span>
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                    <span style={{ fontSize: '0.85rem', fontWeight: 600, color: isSelected ? p.color : '#0f172a' }}>
                      {p.name}
                    </span>
                    {isSelected && <Check size={14} color={p.color} />}
                  </div>
                  {p.description && (
                    <p style={{ margin: '3px 0 0 0', fontSize: '0.75rem', color: '#64748b', lineHeight: 1.35 }}>
                      {p.description}
                    </p>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
