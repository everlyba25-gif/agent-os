"use client";

import React, { useState, useEffect } from 'react';
import { X, Sparkles } from 'lucide-react';
import { ProjectItem, DEFAULT_PROJECT_ICON } from '../types';

const EMOJI_PRESETS = [
  '🤖', '🏫', '🎓', '📊', '⚖️', '🔬', '📁', '💡', '🌐', '💼', '🚀', '📚', '🩺', '🏛️', '🧩', '📈'
];

const COLOR_PRESETS = [
  '#3b82f6', '#10b981', '#6366f1', '#f59e0b', '#ec4899', '#8b5cf6', '#06b6d4', '#64748b'
];

interface CreateProjectModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSubmit: (data: { name: string; icon: string; color: string; description?: string }) => void;
  initialData?: ProjectItem | null;
}

export default function CreateProjectModal({
  isOpen,
  onClose,
  onSubmit,
  initialData
}: CreateProjectModalProps) {
  const [name, setName] = useState('');
  const [icon, setIcon] = useState(DEFAULT_PROJECT_ICON);
  const [color, setColor] = useState('#3b82f6');
  const [description, setDescription] = useState('');

  useEffect(() => {
    if (initialData) {
      setName(initialData.name || '');
      setIcon(initialData.icon || DEFAULT_PROJECT_ICON);
      setColor(initialData.color || '#3b82f6');
      setDescription(initialData.description || '');
    } else {
      setName('');
      setIcon('🤖');
      setColor('#3b82f6');
      setDescription('');
    }
  }, [initialData, isOpen]);

  if (!isOpen) return null;

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;
    onSubmit({
      name: name.trim(),
      icon,
      color,
      description: description.trim() || undefined
    });
    onClose();
  };

  return (
    <div
      data-testid="create-project-modal"
      style={{
        position: 'fixed',
        inset: 0,
        backgroundColor: 'rgba(15, 23, 42, 0.4)',
        backdropFilter: 'blur(4px)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        zIndex: 100,
        padding: '16px'
      }}
      onClick={onClose}
    >
      <div
        onClick={(e) => e.stopPropagation()}
        style={{
          width: '100%',
          maxWidth: '480px',
          background: '#ffffff',
          borderRadius: '20px',
          boxShadow: '0 20px 40px rgba(0, 0, 0, 0.15)',
          overflow: 'hidden',
          display: 'flex',
          flexDirection: 'column'
        }}
      >
        {/* Header */}
        <div
          style={{
            padding: '18px 24px',
            borderBottom: '1px solid #e2e8f0',
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center'
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <span style={{ fontSize: '1.25rem' }}>{icon}</span>
            <h3 style={{ margin: 0, fontSize: '1.1rem', fontWeight: 700, color: '#0f172a' }}>
              {initialData ? 'Chỉnh sửa dự án' : 'Tạo dự án tri thức mới'}
            </h3>
          </div>
          <button
            type="button"
            onClick={onClose}
            style={{
              background: 'none',
              border: 'none',
              padding: '6px',
              borderRadius: '8px',
              color: '#64748b',
              cursor: 'pointer'
            }}
          >
            <X size={18} />
          </button>
        </div>

        {/* Form Body */}
        <form onSubmit={handleSubmit} style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '18px' }}>
          {/* Project Name */}
          <div>
            <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, color: '#334155', marginBottom: '6px' }}>
              Tên dự án <span style={{ color: '#ef4444' }}>*</span>
            </label>
            <input
              type="text"
              autoFocus
              required
              placeholder="Ví dụ: Toán 10, Kế toán Doanh nghiệp, Phân tích Thị trường..."
              value={name}
              onChange={(e) => setName(e.target.value)}
              style={{
                width: '100%',
                background: '#ffffff',
                border: '1px solid #cbd5e1',
                borderRadius: '10px',
                padding: '10px 14px',
                fontSize: '0.92rem',
                color: '#0f172a',
                outline: 'none',
                boxSizing: 'border-box'
              }}
            />
          </div>

          {/* Emoji Preset Selection */}
          <div>
            <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, color: '#334155', marginBottom: '8px' }}>
              Biểu tượng đại diện (Icon)
            </label>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
              {EMOJI_PRESETS.map((emoji) => {
                const isSelected = icon === emoji;
                return (
                  <button
                    key={emoji}
                    type="button"
                    onClick={() => setIcon(emoji)}
                    style={{
                      width: '40px',
                      height: '40px',
                      borderRadius: '10px',
                      border: isSelected ? '2px solid #2563eb' : '1px solid #e2e8f0',
                      background: isSelected ? '#eff6ff' : '#f8fafc',
                      fontSize: '1.25rem',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      cursor: 'pointer',
                      transition: 'transform 0.1s ease'
                    }}
                    onMouseEnter={(e) => { e.currentTarget.style.transform = 'scale(1.1)'; }}
                    onMouseLeave={(e) => { e.currentTarget.style.transform = 'scale(1)'; }}
                  >
                    {emoji}
                  </button>
                );
              })}
            </div>
          </div>

          {/* Color Selection */}
          <div>
            <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, color: '#334155', marginBottom: '8px' }}>
              Màu chủ đạo
            </label>
            <div style={{ display: 'flex', gap: '8px' }}>
              {COLOR_PRESETS.map((c) => {
                const isSelected = color === c;
                return (
                  <button
                    key={c}
                    type="button"
                    onClick={() => setColor(c)}
                    style={{
                      width: '26px',
                      height: '26px',
                      borderRadius: '50%',
                      border: isSelected ? '2px solid #ffffff' : 'none',
                      boxShadow: isSelected ? `0 0 0 2px ${c}` : 'none',
                      background: c,
                      cursor: 'pointer'
                    }}
                  />
                );
              })}
            </div>
          </div>

          {/* Description */}
          <div>
            <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, color: '#334155', marginBottom: '6px' }}>
              Mô tả ngắn (Tùy chọn)
            </label>
            <textarea
              rows={2}
              placeholder="Ghi chú mục đích của dự án..."
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              style={{
                width: '100%',
                background: '#ffffff',
                border: '1px solid #cbd5e1',
                borderRadius: '10px',
                padding: '8px 12px',
                fontSize: '0.85rem',
                color: '#0f172a',
                outline: 'none',
                resize: 'none',
                boxSizing: 'border-box'
              }}
            />
          </div>

          {/* Actions */}
          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '10px' }}>
            <button
              type="button"
              onClick={onClose}
              style={{
                padding: '9px 16px',
                borderRadius: '10px',
                border: '1px solid #cbd5e1',
                background: '#ffffff',
                color: '#475569',
                fontSize: '0.88rem',
                fontWeight: 600,
                cursor: 'pointer'
              }}
            >
              Hủy
            </button>
            <button
              type="submit"
              disabled={!name.trim()}
              style={{
                padding: '9px 20px',
                borderRadius: '10px',
                border: 'none',
                background: name.trim() ? '#2563eb' : '#94a3b8',
                color: '#ffffff',
                fontSize: '0.88rem',
                fontWeight: 600,
                cursor: name.trim() ? 'pointer' : 'not-allowed',
                boxShadow: name.trim() ? '0 2px 4px rgba(37, 99, 235, 0.2)' : 'none'
              }}
            >
              {initialData ? 'Lưu thay đổi' : 'Tạo dự án'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
