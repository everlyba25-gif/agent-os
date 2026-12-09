'use client';

import React, { useState } from 'react';
import { AgentEntity } from '@/lib/workforce-types';
import { 
  MessageSquare, 
  Sparkles, 
  CheckCircle2, 
  Pencil, 
  Trash2, 
  Clock, 
  RotateCcw, 
  ShieldAlert 
} from 'lucide-react';

interface AgentCardProps {
  agent: AgentEntity;
  onActivate: (agent: AgentEntity) => void;
  onEdit: (agent: AgentEntity) => void;
  onDelete: (agent: AgentEntity) => void;
  onToggleChat?: (agent: AgentEntity, enabled: boolean) => void;
}

export default function AgentCard({ agent, onActivate, onEdit, onDelete, onToggleChat }: AgentCardProps) {
  const isChatEnabled = Boolean(agent.is_chat_enabled);
  const [isHovered, setIsHovered] = useState(false);

  return (
    <div
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
      style={{
        background: 'var(--panel-bg, #ffffff)',
        border: agent.is_active
          ? '1.5px solid var(--accent-color, #2563eb)'
          : isHovered
            ? '1.5px solid rgba(37, 99, 235, 0.35)'
            : '1px solid var(--border-color, #e5e7eb)',
        borderRadius: '14px',
        padding: '16px 18px',
        display: 'flex',
        flexDirection: 'column',
        gap: '12px',
        boxShadow: agent.is_active
          ? '0 6px 20px -3px rgba(37, 99, 235, 0.16), 0 0 0 1px rgba(37, 99, 235, 0.15)'
          : isHovered
            ? '0 8px 24px -4px rgba(0,0,0,0.08)'
            : '0 1px 3px rgba(0,0,0,0.02)',
        transition: 'all 0.2s cubic-bezier(0.16, 1, 0.3, 1)',
        transform: isHovered ? 'translateY(-2px)' : 'none',
        position: 'relative',
        overflow: 'hidden'
      }}
    >
      {/* Active Top Accent Line */}
      {agent.is_active && (
        <div style={{
          position: 'absolute',
          top: 0,
          left: 0,
          right: 0,
          height: '3px',
          background: 'linear-gradient(90deg, #3b82f6, #6366f1, #8b5cf6)',
        }} />
      )}

      {/* Top Header: Avatar + Name & Role + Chatbot Toggle */}
      <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: '8px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px', minWidth: 0, flex: 1 }}>
          {/* Avatar */}
          <div style={{
            width: '42px',
            height: '42px',
            borderRadius: '11px',
            background: agent.color || 'linear-gradient(135deg, #3b82f6, #1d4ed8)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            fontSize: '1.3rem',
            color: '#fff',
            flexShrink: 0,
            boxShadow: '0 2px 8px rgba(0,0,0,0.08), inset 0 1px 1px rgba(255,255,255,0.3)',
            position: 'relative'
          }}>
            {agent.avatar || '🤖'}
            {agent.is_active && (
              <span style={{
                position: 'absolute',
                bottom: '-2px',
                right: '-2px',
                width: '11px',
                height: '11px',
                borderRadius: '50%',
                background: '#10b981',
                border: '2px solid var(--panel-bg, #ffffff)',
                boxShadow: '0 0 6px #10b981'
              }} />
            )}
          </div>

          {/* Name & Role */}
          <div style={{ minWidth: 0, overflow: 'hidden', flex: 1 }}>
            <div style={{
              fontWeight: 700,
              fontSize: '0.94rem',
              color: 'var(--text-primary)',
              letterSpacing: '-0.2px',
              whiteSpace: 'nowrap',
              overflow: 'hidden',
              textOverflow: 'ellipsis'
            }} title={agent.name}>
              {agent.name}
            </div>
            <div style={{
              fontSize: '0.78rem',
              color: 'var(--text-secondary)',
              marginTop: '1px',
              whiteSpace: 'nowrap',
              overflow: 'hidden',
              textOverflow: 'ellipsis'
            }}>
              {agent.role_title || 'Tác nhân chuyên gia'}
            </div>
          </div>
        </div>

        {/* Chatbot Switch Button */}
        <button
          type="button"
          onClick={() => onToggleChat && onToggleChat(agent, !isChatEnabled)}
          style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: '6px',
            padding: '4px 9px',
            borderRadius: '14px',
            border: isChatEnabled ? '1px solid rgba(16, 185, 129, 0.3)' : '1px solid var(--border-color)',
            background: isChatEnabled ? 'rgba(16, 185, 129, 0.08)' : 'var(--hover-bg, rgba(0,0,0,0.03))',
            color: isChatEnabled ? '#059669' : 'var(--text-secondary)',
            fontSize: '0.74rem',
            fontWeight: 600,
            cursor: 'pointer',
            transition: 'all 0.15s ease',
            flexShrink: 0
          }}
          title={isChatEnabled ? 'Đang bật trong Chatbot (Click để tắt)' : 'Đang tắt trong Chatbot (Click để bật)'}
        >
          <span style={{
            width: '6px',
            height: '6px',
            borderRadius: '50%',
            background: isChatEnabled ? '#10b981' : '#9ca3af',
            boxShadow: isChatEnabled ? '0 0 6px #10b981' : 'none'
          }} />
          <span>Chatbot</span>
        </button>
      </div>

      {/* Model & Badges Row */}
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', alignItems: 'center' }}>
        {/* Model Badge */}
        <div style={{
          display: 'inline-flex',
          alignItems: 'center',
          gap: '4px',
          padding: '2px 8px',
          borderRadius: '6px',
          background: 'rgba(99, 102, 241, 0.08)',
          border: '1px solid rgba(99, 102, 241, 0.2)',
          color: '#6366f1',
          fontSize: '0.73rem',
          fontWeight: 600,
          fontFamily: 'monospace'
        }}>
          <Sparkles size={11} />
          <span style={{ maxWidth: '140px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
            {agent.model || 'default'}
          </span>
        </div>

        {/* Timeout Badge */}
        <div style={{
          display: 'inline-flex',
          alignItems: 'center',
          gap: '3px',
          padding: '2px 7px',
          borderRadius: '6px',
          background: 'var(--hover-bg, rgba(0,0,0,0.04))',
          color: 'var(--text-secondary)',
          fontSize: '0.73rem'
        }}>
          <Clock size={11} />
          <span>{agent.llm_timeout || 15}s</span>
        </div>

        {/* Auto-Resume */}
        {agent.auto_resume && (
          <div style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: '3px',
            padding: '2px 7px',
            borderRadius: '6px',
            background: 'rgba(16, 185, 129, 0.08)',
            border: '1px solid rgba(16, 185, 129, 0.2)',
            color: '#059669',
            fontSize: '0.72rem',
            fontWeight: 500
          }}>
            <RotateCcw size={11} />
            <span>Resume {agent.max_auto_resumes || 3}x</span>
          </div>
        )}

        {/* Require Approval */}
        {agent.require_human_approval && (
          <div style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: '3px',
            padding: '2px 7px',
            borderRadius: '6px',
            background: 'rgba(245, 158, 11, 0.08)',
            border: '1px solid rgba(245, 158, 11, 0.25)',
            color: '#d97706',
            fontSize: '0.72rem',
            fontWeight: 500
          }}>
            <ShieldAlert size={11} />
            <span>Cần duyệt</span>
          </div>
        )}
      </div>

      {/* Footer Actions */}
      <div style={{
        marginTop: 'auto',
        paddingTop: '11px',
        borderTop: '1px solid var(--border-subtle, rgba(0,0,0,0.05))',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between'
      }}>
        {/* Activate Button */}
        <button
          type="button"
          onClick={() => onActivate(agent)}
          style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: '6px',
            padding: '5px 13px',
            borderRadius: '7px',
            border: agent.is_active ? '1px solid rgba(37, 99, 235, 0.3)' : '1px solid var(--border-color)',
            cursor: agent.is_active ? 'default' : 'pointer',
            fontSize: '0.8rem',
            fontWeight: 600,
            background: agent.is_active
              ? 'rgba(37, 99, 235, 0.1)'
              : 'var(--panel-bg, #ffffff)',
            color: agent.is_active ? 'var(--accent-color, #2563eb)' : 'var(--text-primary)',
            transition: 'all 0.15s ease'
          }}
          onMouseEnter={(e) => {
            if (!agent.is_active) {
              e.currentTarget.style.background = 'var(--active-bg, rgba(37, 99, 235, 0.08))';
              e.currentTarget.style.borderColor = 'var(--accent-color, #2563eb)';
              e.currentTarget.style.color = 'var(--accent-color, #2563eb)';
            }
          }}
          onMouseLeave={(e) => {
            if (!agent.is_active) {
              e.currentTarget.style.background = 'var(--panel-bg, #ffffff)';
              e.currentTarget.style.borderColor = 'var(--border-color)';
              e.currentTarget.style.color = 'var(--text-primary)';
            }
          }}
        >
          {agent.is_active ? (
            <>
              <CheckCircle2 size={14} style={{ color: 'var(--accent-color, #2563eb)' }} />
              <span>Đang chat</span>
            </>
          ) : (
            <>
              <MessageSquare size={14} style={{ color: 'var(--text-secondary)' }} />
              <span>Chọn cho Chat</span>
            </>
          )}
        </button>

        {/* Action Buttons: Edit & Delete */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '3px' }}>
          <button
            type="button"
            onClick={() => onEdit(agent)}
            title="Chỉnh sửa cấu hình"
            style={{
              width: '28px',
              height: '28px',
              borderRadius: '6px',
              border: '1px solid transparent',
              background: 'transparent',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              cursor: 'pointer',
              color: 'var(--text-secondary)',
              transition: 'all 0.15s ease'
            }}
            onMouseEnter={(e) => {
              e.currentTarget.style.background = 'var(--hover-bg, rgba(0,0,0,0.06))';
              e.currentTarget.style.color = 'var(--text-primary)';
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.background = 'transparent';
              e.currentTarget.style.color = 'var(--text-secondary)';
            }}
          >
            <Pencil size={14} />
          </button>

          <button
            type="button"
            onClick={() => onDelete(agent)}
            title="Xóa tác nhân"
            style={{
              width: '28px',
              height: '28px',
              borderRadius: '6px',
              border: '1px solid transparent',
              background: 'transparent',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              cursor: 'pointer',
              color: 'var(--text-secondary)',
              transition: 'all 0.15s ease'
            }}
            onMouseEnter={(e) => {
              e.currentTarget.style.background = 'rgba(239, 68, 68, 0.1)';
              e.currentTarget.style.color = '#ef4444';
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.background = 'transparent';
              e.currentTarget.style.color = 'var(--text-secondary)';
            }}
          >
            <Trash2 size={14} />
          </button>
        </div>
      </div>
    </div>
  );
}
