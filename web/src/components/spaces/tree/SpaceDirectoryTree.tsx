'use client';

import React, { useState, useMemo } from 'react';
import {
  ArrowLeft,
  ChevronLeft,
  Folder,
  FileText,
  Plus,
  Search,
  ChevronDown,
  ChevronRight,
  Download,
  Trash2,
  HardDrive,
  MoreVertical,
  Layers,
  FilePlus,
  RefreshCw,
  PanelLeftClose,
  PanelLeftOpen,
} from 'lucide-react';
import { SpaceItem, PageItem } from '../hooks/useSpaceData';
import { useAppModal } from '@/components/AppModalProvider';

export interface SpaceDirectoryTreeProps {
  onBack?: () => void;
  spaces: SpaceItem[];
  pagesBySpace: Record<string, PageItem[]>;
  expandedSpaces: Record<string, boolean>;
  selectedSpaceId: string;
  selectedPageId: string;
  isCollapsed?: boolean;
  width?: number;
  onToggleCollapse?: () => void;
  onSelectSpace: (spaceId: string) => void;
  onSelectPage: (spaceId: string, pageId: string) => void;
  onToggleExpand: (spaceId: string) => void;
  onOpenCreateSpace: () => void;
  onOpenCreatePage: (spaceId: string) => void;
  onOpenExport: (space: SpaceItem) => void;
  onDeleteSpace: (spaceId: string) => void;
  onDeletePage: (spaceId: string, pageId: string) => void;
}

export default function SpaceDirectoryTree({
  onBack,
  spaces,
  pagesBySpace,
  expandedSpaces,
  selectedSpaceId,
  selectedPageId,
  isCollapsed = false,
  width = 270,
  onToggleCollapse,
  onSelectSpace,
  onSelectPage,
  onToggleExpand,
  onOpenCreateSpace,
  onOpenCreatePage,
  onOpenExport,
  onDeleteSpace,
  onDeletePage,
}: SpaceDirectoryTreeProps) {
  const { showConfirm } = useAppModal();
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [activeMenuSpaceId, setActiveMenuSpaceId] = useState<string | null>(null);

  // Filter spaces and pages by search query
  const filteredSpaces = useMemo(() => {
    if (!searchQuery.trim()) return spaces;
    const q = searchQuery.toLowerCase();
    return spaces.filter((sp) => {
      const matchSpace = sp.name.toLowerCase().includes(q) || (sp.description && sp.description.toLowerCase().includes(q));
      const pages = pagesBySpace[sp.id] || [];
      const matchPage = pages.some((p) => p.title.toLowerCase().includes(q));
      return matchSpace || matchPage;
    });
  }, [spaces, pagesBySpace, searchQuery]);

  if (isCollapsed) {
    return (
      <div
        className="ls-sidebar ls-sidebar-collapsed"
        style={{
          width: '52px',
          minWidth: '52px',
          height: '100%',
          borderRight: '1px solid var(--border-color, #d0d7de)',
          background: 'var(--sidebar-bg, #f6f8fa)',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          padding: '12px 0',
          gap: '12px',
          flexShrink: 0,
          userSelect: 'none',
          boxSizing: 'border-box',
        }}
      >
        <button
          onClick={onToggleCollapse}
          className="ls-btn ls-btn-icon"
          style={{
            background: 'transparent',
            border: 'none',
            color: 'var(--accent-color, #0969da)',
            cursor: 'pointer',
            padding: '8px',
            borderRadius: '6px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}
          title="Mở rộng danh mục Living Spaces"
        >
          <ChevronRight size={16} />
        </button>

        <button
          onClick={onOpenCreateSpace}
          className="ls-btn ls-btn-icon"
          style={{
            background: 'var(--hover-bg, rgba(0,0,0,0.05))',
            border: '1px solid var(--border-color, #d0d7de)',
            color: 'var(--text-primary, #24292f)',
            cursor: 'pointer',
            padding: '8px',
            borderRadius: '6px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}
          title="Tạo Space mới"
        >
          <Plus size={16} />
        </button>

        <div style={{ width: '24px', height: '1px', background: 'var(--border-color, #d0d7de)' }} />

        {/* Space icons list */}
        <div className="hover-scroll-container ls-tree-list" style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: '8px', width: '100%', alignItems: 'center' }}>
          {spaces.map((sp) => (
            <button
              key={sp.id}
              onClick={() => {
                onSelectSpace(sp.id);
                onToggleCollapse?.();
              }}
              style={{
                width: '36px',
                height: '36px',
                borderRadius: '8px',
                border: sp.id === selectedSpaceId ? '1px solid var(--accent-color, #0969da)' : '1px solid transparent',
                background: sp.id === selectedSpaceId ? 'rgba(9, 105, 218, 0.1)' : 'transparent',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                fontSize: '1rem',
                cursor: 'pointer',
              }}
              title={`${sp.name} (Click để mở danh mục)`}
            >
              {sp.icon || '📁'}
            </button>
          ))}
        </div>
      </div>
    );
  }

  return (
    <div
      className="ls-sidebar"
      style={{
        width: `${width}px`,
        minWidth: '200px',
        maxWidth: '500px',
        height: '100%',
        borderRight: '1px solid var(--border-color, #d0d7de)',
        background: 'var(--sidebar-bg, #f6f8fa)',
        display: 'flex',
        flexDirection: 'column',
        flexShrink: 0,
        userSelect: 'none',
        boxSizing: 'border-box',
      }}
    >
      {/* Navigation Bar: Living Spaces + Back */}
      <div style={{
        height: '40px',
        padding: '0 12px',
        display: 'flex',
        alignItems: 'center',
        gap: '8px',
        borderBottom: '1px solid #f1f5f9',
        background: '#f8fafc',
        flexShrink: 0,
      }}>
        <button
          type="button"
          onClick={() => {
            if (onBack) onBack();
            else if (typeof window !== 'undefined') window.dispatchEvent(new CustomEvent('nav_to_console'));
          }}
          title="Quay lại Chat Console"
          style={{
            width: '28px',
            height: '28px',
            borderRadius: '6px',
            border: '1px solid #e2e8f0',
            background: '#ffffff',
            color: '#0f172a',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            cursor: 'pointer',
            flexShrink: 0
          }}
        >
          <ArrowLeft size={15} />
        </button>
        <span style={{ fontWeight: 700, fontSize: '0.88rem', color: '#0f172a', whiteSpace: 'nowrap' }}>
          Living Spaces
        </span>
      </div>

      {/* Search & Actions Header */}
      <div
        className="ls-sidebar-header"
        style={{
          padding: '8px 12px',
          borderBottom: '1px solid var(--border-color, #d0d7de)',
          display: 'flex',
          flexDirection: 'column',
          gap: '8px',
          background: 'var(--sidebar-bg, #f6f8fa)',
          flexShrink: 0,
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', width: '100%' }}>
          <div
            className="ls-sidebar-title"
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              fontSize: '0.86rem',
              fontWeight: 700,
              color: 'var(--text-primary, #24292f)',
            }}
          >
            <Layers size={16} style={{ color: 'var(--accent-color, #0969da)' }} />
            <span>Living Spaces</span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <button
              onClick={onOpenCreateSpace}
              className="ls-btn ls-btn-primary"
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '4px',
                padding: '3px 8px',
                borderRadius: '6px',
                background: 'var(--accent-color, #0969da)',
                color: '#ffffff',
                border: 'none',
                fontSize: '0.74rem',
                fontWeight: 600,
                cursor: 'pointer',
              }}
              title="Tạo Space mới"
            >
              <Plus size={12} />
              <span>Space</span>
            </button>
            {onToggleCollapse && (
              <button
                onClick={onToggleCollapse}
                className="ls-btn ls-btn-secondary"
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  padding: '3px 6px',
                  borderRadius: '6px',
                  border: '1px solid var(--border-color, #d0d7de)',
                  background: 'transparent',
                  color: 'var(--text-secondary, #57606a)',
                  cursor: 'pointer',
                }}
                title="Thu hẹp danh mục (Ẩn panel trái)"
              >
                <ChevronLeft size={16} />
              </button>
            )}
          </div>
        </div>

        <div style={{ position: 'relative', width: '100%' }}>
          <Search
            size={13}
            style={{
              position: 'absolute',
              left: '10px',
              top: '50%',
              transform: 'translateY(-50%)',
              color: 'var(--text-secondary, #57606a)',
              pointerEvents: 'none',
            }}
          />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Tìm kiếm tài liệu..."
            className="ls-search-input"
            style={{
              width: '100%',
              padding: '6px 10px 6px 28px',
              borderRadius: '6px',
              border: '1px solid var(--border-color, #d0d7de)',
              background: 'var(--panel-bg, #ffffff)',
              fontSize: '0.8rem',
              outline: 'none',
              color: 'var(--text-primary, #24292f)',
              boxSizing: 'border-box',
            }}
          />
        </div>
      </div>

      {/* Directory List */}
      <div
        className="ls-tree-list hover-scroll-container"
        style={{
          flex: 1,
          overflowY: 'auto',
          padding: '8px 6px',
          boxSizing: 'border-box',
        }}
      >
        {filteredSpaces.length === 0 ? (
          <div
            style={{
              textAlign: 'center',
              padding: '24px 16px',
              color: 'var(--text-secondary, #57606a)',
              fontSize: '0.8rem',
            }}
          >
            {searchQuery ? 'Không tìm thấy kết quả' : 'Chưa có Living Space nào'}
          </div>
        ) : (
          filteredSpaces.map((space) => {
            const isExpanded = expandedSpaces[space.id] !== false;
            const isSelected = selectedSpaceId === space.id;
            const pages = pagesBySpace[space.id] || [];
            const isMounted = Boolean(space.mount_path && space.sync_mode !== 'db_master');

            return (
              <div key={space.id} style={{ marginBottom: '4px' }}>
                {/* Space Header Row */}
                <div
                  className={`ls-space-row ${isSelected ? 'selected' : ''}`}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    padding: '6px 8px',
                    borderRadius: '6px',
                    cursor: 'pointer',
                    background: isSelected ? 'rgba(9, 105, 218, 0.08)' : 'transparent',
                    color: isSelected ? 'var(--accent-color, #0969da)' : 'var(--text-primary, #24292f)',
                    fontWeight: 600,
                    fontSize: '0.84rem',
                  }}
                  onClick={() => {
                    onSelectSpace(space.id);
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: '6px', minWidth: 0, flex: 1, overflow: 'hidden' }}>
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        onToggleExpand(space.id);
                      }}
                      style={{
                        background: 'transparent',
                        border: 'none',
                        cursor: 'pointer',
                        padding: '2px',
                        display: 'flex',
                        alignItems: 'center',
                        color: 'var(--text-secondary, #57606a)',
                      }}
                    >
                      {isExpanded ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
                    </button>
                    <Folder size={15} style={{ color: space.color || '#0969da', flexShrink: 0 }} />
                    <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', fontSize: '0.82rem' }}>
                      {space.name}
                    </span>
                    {isMounted && (
                      <span title={`Đồng bộ đĩa: ${space.mount_path}`} style={{ display: 'inline-flex', flexShrink: 0 }}>
                        <HardDrive size={11} style={{ color: '#10b981' }} />
                      </span>
                    )}
                  </div>

                  {/* Actions hover pills */}
                  <div
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: '4px',
                    }}
                    onClick={(e) => e.stopPropagation()}
                  >
                    <span
                      style={{
                        fontSize: '0.7rem',
                        color: 'var(--text-secondary, #57606a)',
                        padding: '1px 5px',
                        borderRadius: '10px',
                        background: 'rgba(0, 0, 0, 0.05)',
                      }}
                    >
                      {pages.length}
                    </span>
                    <button
                      type="button"
                      onClick={() => onOpenCreatePage(space.id)}
                      title="Thêm trang vào Space này"
                      style={{
                        background: 'transparent',
                        border: 'none',
                        cursor: 'pointer',
                        padding: '2px',
                        color: 'var(--text-secondary, #57606a)',
                        display: 'flex',
                        alignItems: 'center',
                      }}
                    >
                      <Plus size={13} />
                    </button>
                    <button
                      type="button"
                      onClick={() => onOpenExport(space)}
                      title="Xuất bản ấn phẩm PDF/EPUB/DOCX"
                      style={{
                        background: 'transparent',
                        border: 'none',
                        cursor: 'pointer',
                        padding: '2px',
                        color: 'var(--text-secondary, #57606a)',
                        display: 'flex',
                        alignItems: 'center',
                      }}
                    >
                      <Download size={13} />
                    </button>
                  </div>
                </div>

                {/* Pages List inside Space */}
                {isExpanded && (
                  <div
                    className="ls-pages-container"
                    style={{
                      marginLeft: '18px',
                      paddingLeft: '8px',
                      borderLeft: '1px dashed var(--border-color, #d0d7de)',
                      marginTop: '2px',
                      marginBottom: '6px',
                    }}
                  >
                    {pages.length === 0 ? (
                      <div
                        style={{
                          padding: '4px 8px',
                          fontSize: '0.74rem',
                          color: 'var(--text-secondary, #57606a)',
                          fontStyle: 'italic',
                        }}
                      >
                        Chưa có trang nào.{' '}
                        <span
                          style={{ color: 'var(--accent-color, #0969da)', cursor: 'pointer', fontWeight: 600 }}
                          onClick={() => onOpenCreatePage(space.id)}
                        >
                          + Tạo trang
                        </span>
                      </div>
                    ) : (
                      pages.map((page) => {
                        const isPageSelected = selectedPageId === page.id;
                        return (
                          <div
                            key={page.id}
                            onClick={() => onSelectPage(space.id, page.id)}
                            className={`ls-page-row ${isPageSelected ? 'active' : ''}`}
                            style={{
                              display: 'flex',
                              alignItems: 'center',
                              justifyContent: 'space-between',
                              padding: '5px 8px',
                              borderRadius: '6px',
                              cursor: 'pointer',
                              background: isPageSelected ? 'var(--accent-color, #0969da)' : 'transparent',
                              color: isPageSelected ? '#ffffff' : 'var(--text-primary, #24292f)',
                              fontSize: '0.8rem',
                              marginBottom: '2px',
                            }}
                          >
                            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', minWidth: 0, flex: 1, overflow: 'hidden' }}>
                              <FileText size={13} style={{ flexShrink: 0, opacity: isPageSelected ? 1 : 0.6 }} />
                              <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                                {page.title || 'Untitled'}
                              </span>
                            </div>

                            <div style={{ display: 'flex', alignItems: 'center', gap: '4px', flexShrink: 0 }}>
                              <span
                                className="ls-page-badge"
                                style={{
                                  fontSize: '0.68rem',
                                  padding: '1px 5px',
                                  borderRadius: '4px',
                                  background: isPageSelected ? 'rgba(255, 255, 255, 0.25)' : 'rgba(0, 0, 0, 0.05)',
                                  color: isPageSelected ? '#ffffff' : 'var(--text-secondary, #57606a)',
                                  fontWeight: 600,
                                }}
                              >
                                v{page.revision}
                              </span>
                              <button
                                type="button"
                                onClick={(e) => {
                                  e.stopPropagation();
                                  showConfirm(
                                    'Xóa trang',
                                    `Bạn có chắc chắn muốn xóa trang "${page.title}" không?`,
                                    () => onDeletePage(space.id, page.id),
                                    undefined,
                                    { variant: 'danger', confirmText: 'Xóa' }
                                  );
                                }}
                                style={{
                                  background: 'transparent',
                                  border: 'none',
                                  cursor: 'pointer',
                                  padding: '2px',
                                  color: isPageSelected ? '#ffffff' : 'var(--text-secondary, #57606a)',
                                  display: 'flex',
                                  alignItems: 'center',
                                  opacity: 0.7,
                                }}
                                title="Xóa trang"
                              >
                                <Trash2 size={11} />
                              </button>
                            </div>
                          </div>
                        );
                      })
                    )}
                  </div>
                )}
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
