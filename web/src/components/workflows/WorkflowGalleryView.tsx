"use client";

import React, { useEffect, useState } from 'react';
import {
  ArrowLeft,
  Layers,
  List,
  MoreVertical,
  Pencil,
  Plus,
  Search,
  Sparkles,
  Trash2,
} from 'lucide-react';
import {
  WorkflowListItem,
  formatWorkflowCreatedDate,
  getWorkflowIcon,
  getWorkflowStepCount,
} from './workflowTypes';

export interface WorkflowGalleryViewProps {
  workflowList: WorkflowListItem[];
  onBack?: () => void;
  onOpenManager: () => void;
  onOpenGenerateModal: () => void;
  onCreateNew: () => void;
  onOpenWorkflow: (wf: WorkflowListItem) => void;
  onRenameWorkflow: (crewId: string, currentName: string) => void;
  onDeleteWorkflow: (crewId: string) => void;
}

export default function WorkflowGalleryView({
  workflowList,
  onBack,
  onOpenManager,
  onOpenGenerateModal,
  onCreateNew,
  onOpenWorkflow,
  onRenameWorkflow,
  onDeleteWorkflow,
}: WorkflowGalleryViewProps) {
  const [catalogSearch, setCatalogSearch] = useState('');
  const [hoveredWorkflowId, setHoveredWorkflowId] = useState<string | null>(null);
  const [openWorkflowMenuId, setOpenWorkflowMenuId] = useState<string | null>(null);

  useEffect(() => {
    if (!openWorkflowMenuId) return;
    const closeMenu = () => setOpenWorkflowMenuId(null);
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setOpenWorkflowMenuId(null);
    };
    window.addEventListener('click', closeMenu);
    window.addEventListener('keydown', handleKeyDown);
    return () => {
      window.removeEventListener('click', closeMenu);
      window.removeEventListener('keydown', handleKeyDown);
    };
  }, [openWorkflowMenuId]);

  const query = catalogSearch.toLowerCase();
  const filteredWorkflows = workflowList.filter(
    (w) =>
      !query ||
      w.name.toLowerCase().includes(query) ||
      (w.description || '').toLowerCase().includes(query) ||
      w.crew_id.toLowerCase().includes(query)
  );

  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        height: '100%',
        width: '100%',
        background: '#ffffff',
        overflow: 'hidden',
      }}
    >
      {/* Top Header */}
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: '16px',
          padding: '16px 28px',
          background: '#ffffff',
          borderBottom: '1px solid #eef0f4',
          flexShrink: 0,
          flexWrap: 'wrap',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          {onBack && (
            <button
              type="button"
              onClick={onBack}
              title="Quay lại"
              style={{
                width: 34,
                height: 34,
                borderRadius: 8,
                border: '1px solid #e2e8f0',
                background: '#ffffff',
                color: '#0f172a',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                cursor: 'pointer',
              }}
            >
              <ArrowLeft size={16} />
            </button>
          )}
          <div
            style={{
              width: 36,
              height: 36,
              borderRadius: 10,
              background: 'linear-gradient(135deg, #4f46e5, #7c3aed)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              color: '#ffffff',
            }}
          >
            <Layers size={18} />
          </div>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <h1 style={{ fontSize: '1.15rem', color: '#0f172a', fontWeight: 700, margin: 0 }}>
                Workflows
              </h1>
              <span
                style={{
                  fontSize: '0.75rem',
                  background: '#e0e7ff',
                  color: '#4338ca',
                  padding: '2px 8px',
                  borderRadius: 999,
                  fontWeight: 700,
                }}
              >
                {workflowList.length}
              </span>
            </div>
            <p style={{ margin: '2px 0 0 0', fontSize: '0.8rem', color: '#64748b' }}>
              Chọn một workflow để chỉnh sửa hoặc chạy tự động, hoặc tạo workflow mới.
            </p>
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flexWrap: 'wrap' }}>
          <div style={{ position: 'relative' }}>
            <Search size={15} style={{ position: 'absolute', left: 10, top: 10, color: '#94a3b8' }} />
            <input
              type="text"
              placeholder="Tìm workflow..."
              value={catalogSearch}
              onChange={(e) => setCatalogSearch(e.target.value)}
              style={{
                width: 220,
                padding: '8px 12px 8px 32px',
                borderRadius: 8,
                border: '1px solid #cbd5e1',
                background: '#ffffff',
                color: '#0f172a',
                fontSize: '0.84rem',
                outline: 'none',
              }}
            />
          </div>

          <button
            type="button"
            onClick={onOpenManager}
            title="Xem dạng bảng"
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              padding: '8px 12px',
              borderRadius: 8,
              border: '1px solid #cbd5e1',
              background: '#ffffff',
              color: '#475569',
              fontSize: '0.82rem',
              fontWeight: 600,
              cursor: 'pointer',
            }}
          >
            <List size={15} />
            <span>Dạng bảng</span>
          </button>

          <button
            type="button"
            onClick={onOpenGenerateModal}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              padding: '8px 14px',
              borderRadius: 8,
              border: 'none',
              background: 'linear-gradient(135deg, #6366f1, #8b5cf6)',
              color: '#ffffff',
              fontSize: '0.84rem',
              fontWeight: 600,
              cursor: 'pointer',
              boxShadow: '0 2px 8px rgba(99, 102, 241, 0.25)',
            }}
          >
            <Sparkles size={15} />
            <span>Tạo bằng AI</span>
          </button>

          <button
            type="button"
            onClick={onCreateNew}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              padding: '8px 16px',
              borderRadius: 8,
              border: 'none',
              background: '#0f172a',
              color: '#ffffff',
              fontSize: '0.84rem',
              fontWeight: 600,
              cursor: 'pointer',
            }}
          >
            <Plus size={16} />
            <span>Tạo mới</span>
          </button>
        </div>
      </div>

      {/* Cards Grid */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '24px 28px' }}>
        {filteredWorkflows.length === 0 ? (
          <div
            style={{
              textAlign: 'center',
              padding: '64px 24px',
              color: '#64748b',
              background: '#ffffff',
              borderRadius: 12,
              border: '1px dashed #cbd5e1',
            }}
          >
            <p style={{ fontSize: '0.95rem', fontWeight: 600, margin: '0 0 8px 0', color: '#334155' }}>
              Không tìm thấy workflow nào
            </p>
            <p style={{ fontSize: '0.84rem', margin: '0 0 16px 0' }}>
              Thử đổi từ khóa tìm kiếm hoặc tạo một workflow mới.
            </p>
            <button
              type="button"
              onClick={onCreateNew}
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '6px',
                padding: '8px 16px',
                borderRadius: 8,
                border: 'none',
                background: '#4f46e5',
                color: '#ffffff',
                fontSize: '0.84rem',
                fontWeight: 600,
                cursor: 'pointer',
              }}
            >
              <Plus size={15} />
              <span>Tạo Workflow mới</span>
            </button>
          </div>
        ) : (
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fill, minmax(225px, 1fr))',
              gap: '16px',
              alignContent: 'start',
            }}
          >
            {filteredWorkflows.map((w) => {
              const isHovered = hoveredWorkflowId === w.crew_id || openWorkflowMenuId === w.crew_id;
              const isMenuOpen = openWorkflowMenuId === w.crew_id;
              const createdLabel = formatWorkflowCreatedDate(w.created_at);
              const stepCount = getWorkflowStepCount(w);
              const metaParts = [createdLabel];
              if (stepCount > 0) metaParts.push(`${stepCount} nodes`);
              if (w.trigger_type === 'schedule') {
                metaParts.push(w.schedule_status === 'active' ? '⏰ Active' : '⏰ Paused');
              }
              const metaText = metaParts.join(' · ');

              return (
                <div
                  key={w.crew_id}
                  onMouseEnter={() => setHoveredWorkflowId(w.crew_id)}
                  onMouseLeave={() => setHoveredWorkflowId((prev) => (prev === w.crew_id ? null : prev))}
                  style={{
                    position: 'relative',
                    background: isHovered ? '#e9edf3' : '#f2f4f7',
                    border: '1px solid transparent',
                    borderRadius: 20,
                    padding: '18px 20px',
                    cursor: 'pointer',
                    display: 'flex',
                    flexDirection: 'column',
                    justifyContent: 'space-between',
                    gap: '18px',
                    minHeight: 152,
                    boxShadow: isHovered ? '0 4px 14px rgba(15, 23, 42, 0.06)' : 'none',
                    transition: 'background-color 0.15s ease, box-shadow 0.15s ease',
                  }}
                >
                  <button
                    type="button"
                    onClick={() => onOpenWorkflow(w)}
                    aria-label={`Mở workflow ${w.name}`}
                    style={{
                      position: 'absolute',
                      inset: 0,
                      borderRadius: 20,
                      border: 'none',
                      background: 'transparent',
                      cursor: 'pointer',
                      padding: 0,
                      zIndex: 1,
                    }}
                  />

                  <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: '8px', pointerEvents: 'none' }}>
                    <div
                      aria-hidden="true"
                      style={{
                        fontSize: '1.85rem',
                        lineHeight: 1,
                        paddingTop: '2px',
                        flexShrink: 0,
                        userSelect: 'none',
                      }}
                    >
                      {getWorkflowIcon(w.crew_id)}
                    </div>

                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        setOpenWorkflowMenuId((prev) => (prev === w.crew_id ? null : w.crew_id));
                      }}
                      title="Tùy chọn"
                      aria-label={`Tùy chọn cho ${w.name}`}
                      aria-expanded={isMenuOpen}
                      style={{
                        position: 'relative',
                        zIndex: 2,
                        pointerEvents: 'auto',
                        width: 30,
                        height: 30,
                        borderRadius: '50%',
                        border: 'none',
                        background: isMenuOpen ? 'rgba(15, 23, 42, 0.1)' : 'transparent',
                        color: isMenuOpen ? '#0f172a' : '#5f6368',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        cursor: 'pointer',
                        flexShrink: 0,
                        transition: 'background-color 0.15s ease',
                      }}
                    >
                      <MoreVertical size={16} />
                    </button>
                  </div>

                  <div style={{ minWidth: 0, pointerEvents: 'none' }}>
                    <div
                      style={{
                        fontSize: '1.1rem',
                        fontWeight: 600,
                        color: '#1f1f1f',
                        lineHeight: 1.35,
                        overflow: 'hidden',
                        textOverflow: 'ellipsis',
                        whiteSpace: 'nowrap',
                      }}
                      title={w.name}
                    >
                      {w.name}
                    </div>
                    <div
                      style={{
                        marginTop: '6px',
                        fontSize: '0.78rem',
                        color: '#5f6368',
                        lineHeight: 1.35,
                        overflow: 'hidden',
                        textOverflow: 'ellipsis',
                        whiteSpace: 'nowrap',
                      }}
                      title={metaText}
                    >
                      {metaText}
                    </div>
                  </div>

                  {isMenuOpen && (
                    <div
                      onClick={(e) => e.stopPropagation()}
                      style={{
                        position: 'absolute',
                        top: '50px',
                        right: '14px',
                        minWidth: '144px',
                        background: '#ffffff',
                        border: '1px solid #e2e8f0',
                        borderRadius: '12px',
                        boxShadow: '0 8px 24px rgba(15, 23, 42, 0.14)',
                        zIndex: 60,
                        padding: '6px',
                        display: 'flex',
                        flexDirection: 'column',
                        gap: '2px',
                      }}
                    >
                      <button
                        type="button"
                        onClick={() => {
                          setOpenWorkflowMenuId(null);
                          onRenameWorkflow(w.crew_id, w.name);
                        }}
                        style={{
                          width: '100%',
                          padding: '8px 10px',
                          borderRadius: '8px',
                          border: 'none',
                          background: 'transparent',
                          color: '#1e293b',
                          fontSize: '0.82rem',
                          fontWeight: 500,
                          display: 'flex',
                          alignItems: 'center',
                          gap: '8px',
                          cursor: 'pointer',
                          textAlign: 'left',
                        }}
                      >
                        <Pencil size={13} />
                        <span>Sửa tên</span>
                      </button>
                      <button
                        type="button"
                        onClick={() => {
                          setOpenWorkflowMenuId(null);
                          onDeleteWorkflow(w.crew_id);
                        }}
                        style={{
                          width: '100%',
                          padding: '8px 10px',
                          borderRadius: '8px',
                          border: 'none',
                          background: 'transparent',
                          color: '#dc2626',
                          fontSize: '0.82rem',
                          fontWeight: 500,
                          display: 'flex',
                          alignItems: 'center',
                          gap: '8px',
                          cursor: 'pointer',
                          textAlign: 'left',
                        }}
                      >
                        <Trash2 size={13} />
                        <span>Xoá</span>
                      </button>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
