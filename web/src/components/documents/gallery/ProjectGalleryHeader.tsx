"use client";

import React from 'react';
import { Search, Plus, LayoutGrid, List, ArrowUpDown, ArrowLeft, X } from 'lucide-react';

export type SortOption = 'latest' | 'name' | 'sources';
export type ViewMode = 'grid' | 'list';

interface ProjectGalleryHeaderProps {
  searchQuery: string;
  onSearchChange: (query: string) => void;
  sortBy: SortOption;
  onSortChange: (sort: SortOption) => void;
  viewMode: ViewMode;
  onViewModeChange: (mode: ViewMode) => void;
  onCreateClick: () => void;
  projectCount: number;
  onBack?: () => void;
}

export default function ProjectGalleryHeader({
  searchQuery,
  onSearchChange,
  sortBy,
  onSortChange,
  viewMode,
  onViewModeChange,
  onCreateClick,
  projectCount,
  onBack
}: ProjectGalleryHeaderProps) {
  return (
    <div
      data-testid="project-gallery-header"
      style={{
        display: 'flex',
        flexWrap: 'wrap',
        alignItems: 'center',
        justifyContent: 'space-between',
        gap: '16px',
        padding: '24px 32px 18px 32px',
        background: '#ffffff',
        borderBottom: '1px solid #e2e8f0',
        boxSizing: 'border-box'
      }}
    >
      {/* Left: Navigation & Title */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
        {onBack && (
          <button
            type="button"
            onClick={onBack}
            title="Quay lại Chat Console"
            style={{
              width: '36px',
              height: '36px',
              borderRadius: '10px',
              border: '1px solid #e2e8f0',
              background: '#ffffff',
              color: '#334155',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              cursor: 'pointer',
              transition: 'background 0.15s ease'
            }}
            onMouseEnter={(e) => { e.currentTarget.style.background = '#f8fafc'; }}
            onMouseLeave={(e) => { e.currentTarget.style.background = '#ffffff'; }}
          >
            <ArrowLeft size={18} />
          </button>
        )}

        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <h1 style={{ margin: 0, fontSize: '1.4rem', fontWeight: 700, color: '#0f172a', letterSpacing: '-0.02em' }}>
              Tài liệu & Tri thức
            </h1>
            <span
              style={{
                fontSize: '0.78rem',
                fontWeight: 600,
                color: '#2563eb',
                background: '#eff6ff',
                padding: '2px 9px',
                borderRadius: '12px'
              }}
            >
              {projectCount} dự án
            </span>
          </div>
          <p style={{ margin: '4px 0 0 0', fontSize: '0.85rem', color: '#64748b' }}>
            Quản trị nguồn tài liệu, bóc tách tri thức và trò chuyện chuyên sâu với Trợ lý AI
          </p>
        </div>
      </div>

      {/* Right: Search, Filter, View Switcher & Create Button */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '12px', flexWrap: 'wrap' }}>
        {/* Search Bar */}
        <div style={{ position: 'relative', width: '260px' }}>
          <Search size={16} style={{ position: 'absolute', left: '12px', top: '10px', color: '#94a3b8' }} />
          <input
            data-testid="project-search-input"
            type="text"
            placeholder="Tìm kiếm dự án & tài liệu..."
            value={searchQuery}
            onChange={(e) => onSearchChange(e.target.value)}
            style={{
              width: '100%',
              background: '#f8fafc',
              border: '1px solid #cbd5e1',
              borderRadius: '10px',
              padding: '8px 32px 8px 36px',
              fontSize: '0.88rem',
              color: '#1e293b',
              outline: 'none',
              boxSizing: 'border-box',
              transition: 'all 0.2s ease'
            }}
            onFocus={(e) => {
              e.target.style.background = '#ffffff';
              e.target.style.borderColor = '#3b82f6';
              e.target.style.boxShadow = '0 0 0 3px rgba(59, 130, 246, 0.15)';
            }}
            onBlur={(e) => {
              e.target.style.background = '#f8fafc';
              e.target.style.borderColor = '#cbd5e1';
              e.target.style.boxShadow = 'none';
            }}
          />
          {searchQuery && (
            <button
              type="button"
              onClick={() => onSearchChange('')}
              style={{
                position: 'absolute',
                right: '10px',
                top: '9px',
                background: 'none',
                border: 'none',
                padding: 0,
                color: '#94a3b8',
                cursor: 'pointer'
              }}
            >
              <X size={14} />
            </button>
          )}
        </div>

        {/* Sort Dropdown */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
          <div style={{ position: 'relative' }}>
            <select
              value={sortBy}
              onChange={(e) => onSortChange(e.target.value as SortOption)}
              style={{
                appearance: 'none',
                background: '#ffffff',
                border: '1px solid #cbd5e1',
                borderRadius: '10px',
                padding: '8px 28px 8px 12px',
                fontSize: '0.85rem',
                fontWeight: 500,
                color: '#334155',
                cursor: 'pointer',
                outline: 'none'
              }}
            >
              <option value="latest">Mới cập nhật</option>
              <option value="name">Tên A-Z</option>
              <option value="sources">Nhiều tài liệu nhất</option>
            </select>
            <ArrowUpDown size={14} style={{ position: 'absolute', right: '10px', top: '11px', color: '#64748b', pointerEvents: 'none' }} />
          </div>
        </div>

        {/* View Switcher (Grid / List) */}
        <div
          style={{
            display: 'flex',
            background: '#f1f5f9',
            padding: '3px',
            borderRadius: '10px',
            gap: '2px'
          }}
        >
          <button
            type="button"
            onClick={() => onViewModeChange('grid')}
            title="Dạng lưới"
            style={{
              padding: '6px',
              borderRadius: '7px',
              border: 'none',
              background: viewMode === 'grid' ? '#ffffff' : 'transparent',
              color: viewMode === 'grid' ? '#2563eb' : '#64748b',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              boxShadow: viewMode === 'grid' ? '0 1px 2px rgba(0,0,0,0.06)' : 'none'
            }}
          >
            <LayoutGrid size={16} />
          </button>
          <button
            type="button"
            onClick={() => onViewModeChange('list')}
            title="Dạng danh sách"
            style={{
              padding: '6px',
              borderRadius: '7px',
              border: 'none',
              background: viewMode === 'list' ? '#ffffff' : 'transparent',
              color: viewMode === 'list' ? '#2563eb' : '#64748b',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              boxShadow: viewMode === 'list' ? '0 1px 2px rgba(0,0,0,0.06)' : 'none'
            }}
          >
            <List size={16} />
          </button>
        </div>

        {/* Create Project Button */}
        <button
          type="button"
          onClick={onCreateClick}
          style={{
            background: '#2563eb',
            color: '#ffffff',
            border: 'none',
            padding: '8px 16px',
            borderRadius: '10px',
            fontSize: '0.88rem',
            fontWeight: 600,
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
            cursor: 'pointer',
            boxShadow: '0 2px 4px rgba(37, 99, 235, 0.2)',
            transition: 'background 0.15s ease'
          }}
          onMouseEnter={(e) => { e.currentTarget.style.background = '#1d4ed8'; }}
          onMouseLeave={(e) => { e.currentTarget.style.background = '#2563eb'; }}
        >
          <Plus size={16} strokeWidth={2.5} />
          <span>Dự án mới</span>
        </button>
      </div>
    </div>
  );
}
