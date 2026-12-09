"use client";

import React from 'react';
import { X, FileText, Bookmark, ExternalLink } from 'lucide-react';
import { DocumentFile, DocumentCitation } from '../../types';
import { cleanChunkContent } from '../assistant/citation-utils';

interface DocumentViewerDrawerProps {
  isOpen: boolean;
  onClose: () => void;
  document?: DocumentFile | null;
  citation?: DocumentCitation | null;
  content?: string;
}

export default function DocumentViewerDrawer({
  isOpen,
  onClose,
  document,
  citation,
  content
}: DocumentViewerDrawerProps) {
  if (!isOpen) return null;

  const citationClean = citation ? cleanChunkContent(citation.snippet) : null;
  const page = citation?.page || citationClean?.page;
  const cleanSnippet = citationClean?.cleanText || citation?.snippet;
  const title = document?.name || citationClean?.title || citation?.docName || 'Chi tiết tài liệu';

  return (
    <div
      data-testid="document-viewer-drawer"
      style={{
        position: 'absolute',
        top: 0,
        right: 0,
        bottom: 0,
        width: '480px',
        maxWidth: '100%',
        background: '#ffffff',
        borderLeft: '1px solid #e2e8f0',
        boxShadow: '-4px 0 20px rgba(0, 0, 0, 0.08)',
        display: 'flex',
        flexDirection: 'column',
        zIndex: 40,
        boxSizing: 'border-box',
        transition: 'all 0.25s cubic-bezier(0.16, 1, 0.3, 1)'
      }}
    >
      {/* Drawer Header */}
      <div
        style={{
          height: '52px',
          padding: '0 16px',
          borderBottom: '1px solid #e2e8f0',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          background: '#f8fafc'
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', minWidth: 0, flex: 1, marginRight: '8px' }}>
          <FileText size={18} color="#2563eb" style={{ flexShrink: 0 }} />
          <div style={{ minWidth: 0 }}>
            <div
              style={{
                fontSize: '0.88rem',
                fontWeight: 700,
                color: '#0f172a',
                whiteSpace: 'nowrap',
                overflow: 'hidden',
                textOverflow: 'ellipsis'
              }}
              title={title}
            >
              {title}
            </div>
            {page && (
              <div style={{ fontSize: '0.72rem', color: '#64748b' }}>
                Trang {page}
              </div>
            )}
          </div>
        </div>

        <button
          type="button"
          onClick={onClose}
          aria-label="Đóng bảng xem tài liệu"
          style={{
            padding: '6px',
            borderRadius: '6px',
            border: 'none',
            background: 'transparent',
            color: '#64748b',
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center'
          }}
        >
          <X size={18} />
        </button>
      </div>

      {/* Drawer Body */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '20px' }}>
        {/* If citation is active, show the clean highlighted citation excerpt */}
        {citation && (
          <div
            style={{
              background: '#f0f7ff',
              border: '1px solid #bfdbfe',
              borderRadius: '12px',
              padding: '16px',
              marginBottom: '18px'
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '10px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px', color: '#1d4ed8', fontSize: '0.82rem', fontWeight: 700 }}>
                <Bookmark size={15} />
                <span>ĐOẠN TRÍCH DẪN ĐƯỢC AI THAM CHIẾU:</span>
              </div>
              {page && (
                <span
                  style={{
                    background: '#dbeafe',
                    color: '#1e40af',
                    padding: '2px 8px',
                    borderRadius: '9999px',
                    fontSize: '0.72rem',
                    fontWeight: 600
                  }}
                >
                  Trang {page}
                </span>
              )}
            </div>

            <div
              style={{
                margin: 0,
                padding: '12px 14px',
                background: '#ffffff',
                borderLeft: '4px solid #2563eb',
                borderRadius: '6px',
                fontSize: '0.88rem',
                color: '#1e293b',
                lineHeight: 1.6,
                whiteSpace: 'pre-wrap',
                wordBreak: 'break-word',
                maxHeight: '400px',
                overflowY: 'auto',
                boxShadow: '0 1px 2px rgba(0,0,0,0.03)'
              }}
            >
              {cleanSnippet || 'Không tìm thấy nội dung đoạn trích dẫn.'}
            </div>
          </div>
        )}

        {/* Document Content View */}
        <div>
          <h4 style={{ margin: '0 0 10px 0', fontSize: '0.82rem', fontWeight: 700, color: '#475569', textTransform: 'uppercase', letterSpacing: '0.03em' }}>
            {citation ? 'Ngữ cảnh bổ sung' : 'Nội dung tài liệu'}
          </h4>
          <div
            style={{
              fontSize: '0.88rem',
              color: '#334155',
              lineHeight: 1.6,
              background: '#f8fafc',
              border: '1px solid #e2e8f0',
              borderRadius: '10px',
              padding: '14px',
              whiteSpace: 'pre-wrap',
              wordBreak: 'break-word',
              minHeight: '120px'
            }}
          >
            {content || (citation ? (cleanSnippet || 'Đoạn trích dẫn này đã được trích xuất từ tài liệu đã xử lý.') : 'Đang nạp dữ liệu chi tiết của tài liệu hoặc tài liệu ở định dạng nhị phân/PDF...')}
          </div>
        </div>
      </div>
    </div>
  );
}
