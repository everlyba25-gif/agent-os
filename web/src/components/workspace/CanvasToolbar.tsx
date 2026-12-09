'use client';

import React, { useState, useEffect, useRef } from 'react';
import {
  FileText,
  Maximize2,
  Minimize2,
  X,
  Eye,
  Edit3,
  Layers,
  Sparkles,
  ChevronDown,
  Folder
} from 'lucide-react';
import { getApiUrl } from '../../utils/api';
import { useCanvas } from '../../context/CanvasContext';

export interface CanvasToolbarProps {
  title: string;
  badge?: string;
  badgeColor?: string;
  isEditable?: boolean;
  isEditing?: boolean;
  onToggleEdit?: () => void;
  isFullscreen?: boolean;
  onToggleFullscreen?: () => void;
  onClose: () => void;
}

export default function CanvasToolbar({
  title,
  badge = 'Bản Nháp',
  badgeColor = '#0969da',
  isEditable = false,
  isEditing = false,
  onToggleEdit,
  isFullscreen = false,
  onToggleFullscreen,
  onClose
}: CanvasToolbarProps) {
  return (
    <div
      style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: '10px 16px',
        borderBottom: '1px solid var(--border-color, #d0d7de)',
        background: 'var(--bg-secondary, #f6f8fa)',
        minHeight: '48px',
        userSelect: 'none'
      }}
      className="canvas-toolbar"
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: '10px', minWidth: 0, flex: 1 }}>
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            width: '28px',
            height: '28px',
            borderRadius: '6px',
            background: 'rgba(9, 105, 218, 0.1)',
            color: 'var(--primary-color, #0969da)',
            flexShrink: 0
          }}
        >
          <Sparkles size={16} />
        </div>

        <div style={{ minWidth: 0, display: 'flex', alignItems: 'center', gap: '8px' }}>
          <h2
            style={{
              margin: 0,
              fontSize: '0.95rem',
              fontWeight: 600,
              color: 'var(--text-primary, #24292f)',
              whiteSpace: 'nowrap',
              overflow: 'hidden',
              textOverflow: 'ellipsis',
              maxWidth: '320px'
            }}
          >
            {title || 'Living Canvas'}
          </h2>

          {badge && (
            <span
              style={{
                fontSize: '0.72rem',
                fontWeight: 600,
                padding: '2px 8px',
                borderRadius: '12px',
                background: `${badgeColor}15`,
                color: badgeColor,
                border: `1px solid ${badgeColor}40`,
                flexShrink: 0
              }}
            >
              {badge}
            </span>
          )}
        </div>
      </div>

      <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexShrink: 0 }}>
        {isEditable && onToggleEdit && (
          <button
            onClick={onToggleEdit}
            title={isEditing ? 'Chuyển sang xem trước' : 'Chỉnh sửa tài liệu'}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '4px',
              padding: '4px 10px',
              borderRadius: '6px',
              border: '1px solid var(--border-color, #d0d7de)',
              background: isEditing ? 'var(--primary-color, #0969da)' : 'var(--bg-primary, #ffffff)',
              color: isEditing ? '#ffffff' : 'var(--text-primary, #24292f)',
              fontSize: '0.78rem',
              cursor: 'pointer'
            }}
          >
            {isEditing ? <Eye size={13} /> : <Edit3 size={13} />}
            <span>{isEditing ? 'Xem trước' : 'Sửa'}</span>
          </button>
        )}

        {onToggleFullscreen && (
          <button
            onClick={onToggleFullscreen}
            title={isFullscreen ? 'Thu nhỏ lại' : 'Phóng to toàn màn hình'}
            aria-label={isFullscreen ? 'Thu nhỏ Canvas' : 'Phóng to Canvas'}
            style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              width: '28px',
              height: '28px',
              borderRadius: '6px',
              border: '1px solid var(--border-color, #d0d7de)',
              background: 'var(--bg-primary, #ffffff)',
              color: 'var(--text-secondary, #57606a)',
              cursor: 'pointer'
            }}
          >
            {isFullscreen ? <Minimize2 size={14} /> : <Maximize2 size={14} />}
          </button>
        )}

        <button
          onClick={onClose}
          title="Đóng Canvas"
          aria-label="Đóng Canvas"
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            width: '28px',
            height: '28px',
            borderRadius: '6px',
            border: '1px solid var(--border-color, #d0d7de)',
            background: 'var(--bg-primary, #ffffff)',
            color: 'var(--text-secondary, #57606a)',
            cursor: 'pointer'
          }}
        >
          <X size={15} />
        </button>
      </div>
    </div>
  );
}
