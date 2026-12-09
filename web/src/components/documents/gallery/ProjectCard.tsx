"use client";

import React, { useState, useRef, useEffect } from 'react';
import { MoreVertical, Edit2, Trash2, Folder, Sparkles } from 'lucide-react';
import { ProjectItem, DEFAULT_PROJECT_ICON } from '../types';

interface ProjectCardProps {
  project: ProjectItem;
  onSelect: (project: ProjectItem) => void;
  onEdit?: (project: ProjectItem) => void;
  onDelete?: (project: ProjectItem) => void;
}

export default function ProjectCard({
  project,
  onSelect,
  onEdit,
  onDelete
}: ProjectCardProps) {
  const [isMenuOpen, setIsMenuOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);

  // Close menu when clicking outside
  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (menuRef.current && !menuRef.current.contains(event.target as Node)) {
        setIsMenuOpen(false);
      }
    }
    if (isMenuOpen) {
      document.addEventListener('mousedown', handleClickOutside);
    }
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
    };
  }, [isMenuOpen]);

  const sourceCount = project.document_count ?? 0;
  const sourceLabel = sourceCount === 1 ? '1 source' : `${sourceCount} sources`;
  
  // Format date: Nov 5, 2026
  const formattedDate = project.updated_at
    ? new Date(project.updated_at).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
    : (project.created_at
        ? new Date(project.created_at).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
        : 'Recently');

  return (
    <div
      data-testid="project-card"
      onClick={() => onSelect(project)}
      style={{
        position: 'relative',
        background: '#ffffff',
        borderRadius: '24px',
        border: '1px solid #e2e8f0',
        padding: '22px 20px 20px 20px',
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'space-between',
        height: '160px',
        cursor: 'pointer',
        boxShadow: '0 1px 3px rgba(0, 0, 0, 0.04)',
        transition: 'all 0.2s cubic-bezier(0.16, 1, 0.3, 1)',
        userSelect: 'none',
        boxSizing: 'border-box'
      }}
      onMouseEnter={(e) => {
        e.currentTarget.style.transform = 'translateY(-3px)';
        e.currentTarget.style.boxShadow = '0 8px 24px rgba(0, 0, 0, 0.08)';
        e.currentTarget.style.borderColor = '#cbd5e1';
      }}
      onMouseLeave={(e) => {
        e.currentTarget.style.transform = 'translateY(0)';
        e.currentTarget.style.boxShadow = '0 1px 3px rgba(0, 0, 0, 0.04)';
        e.currentTarget.style.borderColor = '#e2e8f0';
      }}
    >
      {/* Top Row: Icon & 3-Dot Menu */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div
          style={{
            width: '42px',
            height: '42px',
            borderRadius: '12px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            fontSize: '1.65rem',
            lineHeight: 1,
            background: project.color ? `${project.color}15` : '#f1f5f9'
          }}
        >
          {project.icon || DEFAULT_PROJECT_ICON}
        </div>

        {/* Action Menu */}
        <div ref={menuRef} style={{ position: 'relative' }} onClick={(e) => e.stopPropagation()}>
          <button
            type="button"
            onClick={() => setIsMenuOpen(!isMenuOpen)}
            aria-label="Tùy chọn dự án"
            style={{
              width: '32px',
              height: '32px',
              borderRadius: '8px',
              border: 'none',
              background: isMenuOpen ? '#f1f5f9' : 'transparent',
              color: '#64748b',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              cursor: 'pointer',
              transition: 'background 0.15s ease'
            }}
          >
            <MoreVertical size={16} />
          </button>

          {isMenuOpen && (
            <div
              style={{
                position: 'absolute',
                top: '36px',
                right: '0',
                background: '#ffffff',
                border: '1px solid #e2e8f0',
                borderRadius: '12px',
                boxShadow: '0 8px 20px rgba(0, 0, 0, 0.12)',
                padding: '6px',
                width: '160px',
                zIndex: 50,
                display: 'flex',
                flexDirection: 'column',
                gap: '2px'
              }}
            >
              {onEdit && (
                <button
                  type="button"
                  onClick={() => {
                    setIsMenuOpen(false);
                    onEdit(project);
                  }}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '8px',
                    padding: '8px 10px',
                    borderRadius: '8px',
                    border: 'none',
                    background: 'transparent',
                    color: '#334155',
                    fontSize: '0.82rem',
                    fontWeight: 500,
                    cursor: 'pointer',
                    textAlign: 'left',
                    width: '100%'
                  }}
                  onMouseEnter={(e) => { e.currentTarget.style.background = '#f8fafc'; }}
                  onMouseLeave={(e) => { e.currentTarget.style.background = 'transparent'; }}
                >
                  <Edit2 size={14} color="#64748b" />
                  Đổi tên & Icon
                </button>
              )}

              {onDelete && (
                <button
                  type="button"
                  onClick={() => {
                    setIsMenuOpen(false);
                    onDelete(project);
                  }}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '8px',
                    padding: '8px 10px',
                    borderRadius: '8px',
                    border: 'none',
                    background: 'transparent',
                    color: '#ef4444',
                    fontSize: '0.82rem',
                    fontWeight: 500,
                    cursor: 'pointer',
                    textAlign: 'left',
                    width: '100%'
                  }}
                  onMouseEnter={(e) => { e.currentTarget.style.background = '#fef2f2'; }}
                  onMouseLeave={(e) => { e.currentTarget.style.background = 'transparent'; }}
                >
                  <Trash2 size={14} color="#ef4444" />
                  Xóa dự án
                </button>
              )}
            </div>
          )}
        </div>
      </div>

      {/* Middle & Bottom: Project Name and Metadata */}
      <div>
        <h4
          style={{
            margin: '0 0 6px 0',
            fontSize: '1rem',
            fontWeight: 600,
            color: '#1e293b',
            lineHeight: 1.35,
            overflow: 'hidden',
            textOverflow: 'ellipsis',
            display: '-webkit-box',
            WebkitLineClamp: 2,
            WebkitBoxOrient: 'vertical',
            wordBreak: 'break-word'
          }}
          title={project.name}
        >
          {project.name}
        </h4>

        <div style={{ fontSize: '0.82rem', color: '#64748b', fontWeight: 400 }}>
          {formattedDate} · {sourceLabel}
        </div>
      </div>
    </div>
  );
}
