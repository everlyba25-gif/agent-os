"use client";

import React, { useState } from 'react';
import {
  FileText,
  FileCode,
  FileSpreadsheet,
  Image as ImageIcon,
  File as GenericFile,
  CheckCircle2,
  Clock,
  AlertTriangle,
  RefreshCw,
  Trash2,
  Eye
} from 'lucide-react';
import { DocumentFile } from '../../types';

interface SourceFileItemProps {
  file: DocumentFile;
  isSelected: boolean;
  onToggleSelect: (id: number) => void;
  onPreview?: (file: DocumentFile) => void;
  onDelete?: (id: number) => void;
  onRetry?: (id: number) => void;
}

export default function SourceFileItem({
  file,
  isSelected,
  onToggleSelect,
  onPreview,
  onDelete,
  onRetry
}: SourceFileItemProps) {
  const [isHovered, setIsHovered] = useState(false);

  // Determine file icon and color based on file_type or extension
  const ext = file.name.split('.').pop()?.toLowerCase() || file.file_type || '';
  
  const getFileIcon = () => {
    switch (ext) {
      case 'pdf':
        return <FileText size={18} color="#ef4444" />;
      case 'docx':
      case 'doc':
        return <FileText size={18} color="#2563eb" />;
      case 'xlsx':
      case 'xls':
      case 'csv':
        return <FileSpreadsheet size={18} color="#10b981" />;
      case 'md':
      case 'txt':
        return <FileCode size={18} color="#64748b" />;
      case 'png':
      case 'jpg':
      case 'jpeg':
      case 'webp':
        return <ImageIcon size={18} color="#8b5cf6" />;
      default:
        return <GenericFile size={18} color="#64748b" />;
    }
  };

  const isProcessed = file.status === 'processed';
  const isProcessing = file.status === 'processing' || file.status === 'pending';
  const isFailed = file.status === 'failed';

  return (
    <div
      data-testid="source-file-item"
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
      style={{
        display: 'flex',
        alignItems: 'center',
        gap: '10px',
        padding: '9px 10px',
        borderRadius: '10px',
        background: isSelected ? '#f8fafc' : '#ffffff',
        border: `1px solid ${isSelected ? '#cbd5e1' : '#f1f5f9'}`,
        marginBottom: '6px',
        transition: 'all 0.15s ease',
        cursor: 'pointer',
        boxSizing: 'border-box'
      }}
      onClick={() => onToggleSelect(file.id)}
    >
      {/* Checkbox for RAG Source Inclusion */}
      <input
        type="checkbox"
        checked={isSelected}
        onChange={() => onToggleSelect(file.id)}
        onClick={(e) => e.stopPropagation()}
        title="Bật/Tắt tài liệu cho Trợ lý AI"
        style={{
          width: '16px',
          height: '16px',
          accentColor: '#2563eb',
          cursor: 'pointer',
          borderRadius: '4px',
          flexShrink: 0
        }}
      />

      {/* File Type Icon */}
      <div style={{ flexShrink: 0, display: 'flex', alignItems: 'center' }}>
        {getFileIcon()}
      </div>

      {/* File Name & Status */}
      <div style={{ minWidth: 0, flex: 1 }}>
        <div
          style={{
            fontSize: '0.84rem',
            fontWeight: isSelected ? 600 : 500,
            color: '#1e293b',
            whiteSpace: 'nowrap',
            overflow: 'hidden',
            textOverflow: 'ellipsis'
          }}
          title={file.name}
        >
          {file.name}
        </div>

        {/* Status indicator */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '4px', marginTop: '2px', fontSize: '0.72rem' }}>
          {isProcessing && (
            <span style={{ color: '#2563eb', display: 'flex', alignItems: 'center', gap: '3px' }}>
              <Clock size={11} className="animate-spin" /> Đang trích xuất...
            </span>
          )}
          {isProcessed && (
            <span style={{ color: '#16a34a', display: 'flex', alignItems: 'center', gap: '3px' }}>
              <CheckCircle2 size={11} /> Đã sẵn sàng
            </span>
          )}
          {isFailed && (
            <span style={{ color: '#ef4444', display: 'flex', alignItems: 'center', gap: '3px' }} title={file.error_message || 'Lỗi xử lý'}>
              <AlertTriangle size={11} /> Lỗi vector
            </span>
          )}
        </div>
      </div>

      {/* Hover Action Buttons */}
      <div
        onClick={(e) => e.stopPropagation()}
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: '4px',
          opacity: isHovered ? 1 : 0,
          transition: 'opacity 0.15s ease',
          flexShrink: 0
        }}
      >
        {isFailed && onRetry && (
          <button
            type="button"
            onClick={() => onRetry(file.id)}
            title="Thử lại vector hóa"
            style={{
              padding: '4px',
              borderRadius: '6px',
              border: 'none',
              background: '#fef2f2',
              color: '#ef4444',
              cursor: 'pointer'
            }}
          >
            <RefreshCw size={13} />
          </button>
        )}

        {onPreview && (
          <button
            type="button"
            onClick={() => onPreview(file)}
            title="Xem nội dung tài liệu"
            style={{
              padding: '4px',
              borderRadius: '6px',
              border: 'none',
              background: '#f1f5f9',
              color: '#475569',
              cursor: 'pointer'
            }}
          >
            <Eye size={13} />
          </button>
        )}

        {onDelete && (
          <button
            type="button"
            onClick={() => onDelete(file.id)}
            title="Xóa tài liệu"
            style={{
              padding: '4px',
              borderRadius: '6px',
              border: 'none',
              background: '#fef2f2',
              color: '#ef4444',
              cursor: 'pointer'
            }}
          >
            <Trash2 size={13} />
          </button>
        )}
      </div>
    </div>
  );
}
