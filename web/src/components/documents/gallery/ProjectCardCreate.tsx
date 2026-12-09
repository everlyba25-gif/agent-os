"use client";

import React from 'react';
import { Plus } from 'lucide-react';

interface ProjectCardCreateProps {
  onClick: () => void;
}

export default function ProjectCardCreate({ onClick }: ProjectCardCreateProps) {
  return (
    <div
      data-testid="project-card-create"
      onClick={onClick}
      style={{
        borderRadius: '24px',
        border: '2px dashed #cbd5e1',
        background: '#ffffff',
        padding: '22px 20px',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        height: '160px',
        cursor: 'pointer',
        boxSizing: 'border-box',
        transition: 'all 0.2s cubic-bezier(0.16, 1, 0.3, 1)',
        userSelect: 'none',
        gap: '12px'
      }}
      onMouseEnter={(e) => {
        e.currentTarget.style.borderColor = '#3b82f6';
        e.currentTarget.style.background = '#f8fafc';
        e.currentTarget.style.transform = 'translateY(-3px)';
        e.currentTarget.style.boxShadow = '0 6px 20px rgba(59, 130, 246, 0.08)';
      }}
      onMouseLeave={(e) => {
        e.currentTarget.style.borderColor = '#cbd5e1';
        e.currentTarget.style.background = '#ffffff';
        e.currentTarget.style.transform = 'translateY(0)';
        e.currentTarget.style.boxShadow = 'none';
      }}
    >
      <div
        style={{
          width: '44px',
          height: '44px',
          borderRadius: '50%',
          background: '#eff6ff',
          color: '#2563eb',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          transition: 'transform 0.2s ease'
        }}
      >
        <Plus size={22} strokeWidth={2.5} />
      </div>

      <div style={{ textAlign: 'center' }}>
        <div style={{ fontSize: '0.95rem', fontWeight: 600, color: '#1e293b' }}>
          Dự án mới
        </div>
        <div style={{ fontSize: '0.78rem', color: '#64748b', marginTop: '2px' }}>
          Tạo không gian tri thức
        </div>
      </div>
    </div>
  );
}
