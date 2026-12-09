"use client";

import React, { useState, useRef, useMemo } from 'react';
import {
  Upload,
  Plus,
  Search,
  X,
  FileText,
  CheckSquare,
  Square,
  AlertCircle,
  Database
} from 'lucide-react';
import { DocumentFile } from '../../types';
import SourceFileItem from './SourceFileItem';

interface SourceSidebarProps {
  projectName: string;
  files: DocumentFile[];
  selectedDocIds: number[];
  onToggleDoc: (id: number) => void;
  onToggleAll: (selectAll: boolean) => void;
  onUpload: (files: FileList) => void;
  onDeleteFile?: (docId: number) => void;
  onPreviewFile?: (file: DocumentFile) => void;
  onRetryProcess?: (docId: number) => void;
  isUploading?: boolean;
  width?: number;
}

export default function SourceSidebar({
  projectName,
  files,
  selectedDocIds,
  onToggleDoc,
  onToggleAll,
  onUpload,
  onDeleteFile,
  onPreviewFile,
  onRetryProcess,
  isUploading = false,
  width = 300
}: SourceSidebarProps) {
  const [filterQuery, setFilterQuery] = useState('');
  const fileInputRef = useRef<HTMLInputElement>(null);

  const filteredFiles = useMemo(() => {
    if (!filterQuery.trim()) return files;
    const q = filterQuery.toLowerCase().trim();
    return files.filter(f => f.name.toLowerCase().includes(q));
  }, [files, filterQuery]);

  const allSelected = files.length > 0 && selectedDocIds.length === files.length;
  const someSelected = selectedDocIds.length > 0 && selectedDocIds.length < files.length;

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files.length > 0) {
      onUpload(e.target.files);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  return (
    <aside
      data-testid="source-sidebar"
      style={{
        width: `${width}px`,
        height: '100%',
        background: '#ffffff',
        borderRight: '1px solid #e2e8f0',
        display: 'flex',
        flexDirection: 'column',
        flexShrink: 0,
        overflow: 'hidden',
        boxSizing: 'border-box'
      }}
    >
      {/* Hidden File Input */}
      <input
        type="file"
        ref={fileInputRef}
        multiple
        onChange={handleFileChange}
        accept=".pdf,.docx,.doc,.xlsx,.xls,.csv,.md,.txt,.png,.jpg,.jpeg,.webp"
        style={{ display: 'none' }}
      />

      {/* Top Header of Sidebar */}
      <div
        style={{
          padding: '14px 16px',
          borderBottom: '1px solid #e2e8f0',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center'
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <h3 style={{ margin: 0, fontSize: '0.92rem', fontWeight: 700, color: '#0f172a' }}>
            Nguồn tài liệu
          </h3>
          <span
            style={{
              fontSize: '0.75rem',
              fontWeight: 600,
              color: '#2563eb',
              background: '#eff6ff',
              padding: '1px 7px',
              borderRadius: '10px'
            }}
          >
            {selectedDocIds.length}/{files.length}
          </span>
        </div>

        {/* Upload Button */}
        <button
          type="button"
          onClick={() => fileInputRef.current?.click()}
          title="Tải lên tài liệu mới"
          style={{
            background: '#2563eb',
            color: '#ffffff',
            border: 'none',
            borderRadius: '8px',
            padding: '5px 10px',
            fontSize: '0.8rem',
            fontWeight: 600,
            display: 'flex',
            alignItems: 'center',
            gap: '5px',
            cursor: 'pointer',
            boxShadow: '0 1px 3px rgba(37,99,235,0.2)'
          }}
        >
          <Plus size={14} strokeWidth={2.5} />
          <span>Thêm file</span>
        </button>
      </div>

      {/* Quick Search */}
      <div style={{ padding: '10px 12px 6px 12px' }}>
        <div style={{ position: 'relative' }}>
          <Search size={14} style={{ position: 'absolute', left: '10px', top: '9px', color: '#94a3b8' }} />
          <input
            type="text"
            placeholder="Lọc tài liệu..."
            value={filterQuery}
            onChange={(e) => setFilterQuery(e.target.value)}
            style={{
              width: '100%',
              background: '#f8fafc',
              border: '1px solid #e2e8f0',
              borderRadius: '8px',
              padding: '7px 28px 7px 30px',
              fontSize: '0.82rem',
              color: '#0f172a',
              outline: 'none',
              boxSizing: 'border-box'
            }}
          />
          {filterQuery && (
            <button
              type="button"
              onClick={() => setFilterQuery('')}
              style={{
                position: 'absolute',
                right: '8px',
                top: '8px',
                background: 'none',
                border: 'none',
                padding: 0,
                color: '#94a3b8',
                cursor: 'pointer'
              }}
            >
              <X size={12} />
            </button>
          )}
        </div>
      </div>

      {/* Batch Select Controls */}
      {files.length > 0 && (
        <div
          style={{
            padding: '6px 14px',
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            fontSize: '0.78rem',
            color: '#64748b',
            borderBottom: '1px solid #f1f5f9'
          }}
        >
          <label style={{ display: 'flex', alignItems: 'center', gap: '6px', cursor: 'pointer' }}>
            <input
              type="checkbox"
              checked={allSelected}
              ref={(input) => {
                if (input) input.indeterminate = someSelected;
              }}
              onChange={(e) => onToggleAll(e.target.checked)}
              style={{ accentColor: '#2563eb', cursor: 'pointer' }}
            />
            <span style={{ fontWeight: 500 }}>Chọn tất cả</span>
          </label>

          {selectedDocIds.length > 0 && (
            <button
              type="button"
              onClick={() => onToggleAll(false)}
              style={{
                background: 'none',
                border: 'none',
                color: '#64748b',
                fontSize: '0.75rem',
                cursor: 'pointer',
                padding: 0
              }}
            >
              Bỏ chọn
            </button>
          )}
        </div>
      )}

      {/* Uploading Progress Notification */}
      {isUploading && (
        <div
          style={{
            padding: '10px 14px',
            background: '#eff6ff',
            borderBottom: '1px solid #bfdbfe',
            fontSize: '0.8rem',
            color: '#1d4ed8',
            display: 'flex',
            alignItems: 'center',
            gap: '8px'
          }}
        >
          <Upload size={14} className="animate-bounce" />
          <span>Đang tải lên & chuẩn bị vector hóa...</span>
        </div>
      )}

      {/* File List */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '8px 12px' }}>
        {files.length === 0 ? (
          <div
            onClick={() => fileInputRef.current?.click()}
            style={{
              padding: '36px 16px',
              textAlign: 'center',
              borderRadius: '12px',
              border: '2px dashed #e2e8f0',
              marginTop: '10px',
              cursor: 'pointer',
              background: '#f8fafc'
            }}
          >
            <Database size={28} color="#94a3b8" style={{ margin: '0 auto 8px auto' }} />
            <div style={{ fontSize: '0.85rem', fontWeight: 600, color: '#334155' }}>
              Chưa có tài liệu nào
            </div>
            <div style={{ fontSize: '0.75rem', color: '#64748b', marginTop: '4px' }}>
              Bấm vào đây để tải tài liệu (PDF, Word, Markdown)
            </div>
          </div>
        ) : filteredFiles.length === 0 ? (
          <div style={{ padding: '24px 12px', textAlign: 'center', fontSize: '0.8rem', color: '#64748b' }}>
            Không có file nào khớp với từ khóa
          </div>
        ) : (
          filteredFiles.map((file) => (
            <SourceFileItem
              key={file.id}
              file={file}
              isSelected={selectedDocIds.includes(file.id)}
              onToggleSelect={onToggleDoc}
              onPreview={onPreviewFile}
              onDelete={onDeleteFile}
              onRetry={onRetryProcess}
            />
          ))
        )}
      </div>
    </aside>
  );
}
