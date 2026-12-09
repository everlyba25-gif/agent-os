'use client';

import React, { useState, useEffect } from 'react';
import { History, RotateCcw, Clock, User, Check, AlertTriangle, Eye, X } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import remarkMath from 'remark-math';
import rehypeKatex from 'rehype-katex';
import 'katex/dist/katex.min.css';
import { getApiUrl } from '../../../utils/api';
import { useAppModal } from '@/components/AppModalProvider';

export interface RevisionItem {
  id?: string | number;
  page_id: string;
  revision: number;
  title: string;
  content: string;
  changed_by?: string;
  created_at?: string;
}

export interface RevisionHistoryPanelProps {
  pageId: string;
  spaceId: string;
  currentRevision: number;
  onRollback: (rev: RevisionItem) => void;
  onClose: () => void;
}

export default function RevisionHistoryPanel({
  pageId,
  spaceId,
  currentRevision,
  onRollback,
  onClose,
}: RevisionHistoryPanelProps) {
  const { showConfirm } = useAppModal();
  const [revisions, setRevisions] = useState<RevisionItem[]>([]);
  const [selectedRev, setSelectedRev] = useState<RevisionItem | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);

  useEffect(() => {
    let isMounted = true;
    const fetchRevisions = async () => {
      try {
        setIsLoading(true);
        const res = await fetch(getApiUrl(`/api/spaces/${spaceId}/pages/${pageId}/revisions`));
        if (res.ok) {
          const raw = await res.json();
          const list: RevisionItem[] = Array.isArray(raw) ? raw : (raw.revisions || []);
          if (isMounted) {
            setRevisions(list);
            if (list.length > 0) setSelectedRev(list[0]);
          }
        }
      } catch (err) {
        console.error('Failed to load revisions:', err);
      } finally {
        if (isMounted) setIsLoading(false);
      }
    };

    fetchRevisions();
    return () => {
      isMounted = false;
    };
  }, [spaceId, pageId]);

  return (
    <div
      className="ls-history-drawer"
      style={{
        width: '320px',
        minWidth: '320px',
        borderLeft: '1px solid var(--border-color, #d0d7de)',
        background: 'var(--sidebar-bg, #f6f8fa)',
        display: 'flex',
        flexDirection: 'column',
        height: '100%',
        flexShrink: 0,
        boxSizing: 'border-box',
        fontSize: '0.82rem',
        userSelect: 'none',
      }}
    >
      {/* Header */}
      <div
        className="ls-history-header"
        style={{
          padding: '12px 16px',
          borderBottom: '1px solid var(--border-color, #d0d7de)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          background: 'var(--sidebar-bg, #f6f8fa)',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontWeight: 700, color: 'var(--text-primary, #24292f)' }}>
          <History size={16} style={{ color: 'var(--accent-color, #0969da)' }} />
          <span>Lịch Sử Phiên Bản</span>
        </div>
        <button
          onClick={onClose}
          style={{
            background: 'transparent',
            border: 'none',
            cursor: 'pointer',
            padding: '4px',
            color: 'var(--text-secondary, #57606a)',
            display: 'flex',
            alignItems: 'center',
          }}
        >
          <X size={15} />
        </button>
      </div>

      {/* Revision Timeline List */}
      <div
        style={{
          flex: 1,
          overflowY: 'auto',
          padding: '10px',
          display: 'flex',
          flexDirection: 'column',
          gap: '8px',
          boxSizing: 'border-box',
        }}
      >
        {isLoading ? (
          <div style={{ textAlign: 'center', padding: '24px', color: 'var(--text-secondary, #57606a)' }}>Đang tải lịch sử...</div>
        ) : revisions.length === 0 ? (
          <div style={{ textAlign: 'center', padding: '24px', color: 'var(--text-secondary, #57606a)' }}>Chưa có bản sửa đổi nào</div>
        ) : (
          revisions.map((rev) => {
            const isCurrent = rev.revision === currentRevision;
            const isViewing = selectedRev?.revision === rev.revision;
            return (
              <div
                key={rev.revision}
                onClick={() => setSelectedRev(rev)}
                className={`ls-history-card ${isViewing ? 'selected' : ''}`}
                style={{
                  padding: '10px 12px',
                  borderRadius: '8px',
                  border: isViewing ? '1px solid var(--accent-color, #0969da)' : '1px solid var(--border-color, #d0d7de)',
                  background: isViewing ? 'rgba(9, 105, 218, 0.06)' : 'var(--panel-bg, #ffffff)',
                  cursor: 'pointer',
                  transition: 'all 0.15s ease',
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '4px' }}>
                  <span style={{ fontWeight: 700, display: 'flex', alignItems: 'center', gap: '6px', color: 'var(--text-primary, #24292f)' }}>
                    <span>v{rev.revision}</span>
                    {isCurrent && (
                      <span
                        style={{
                          fontSize: '0.68rem',
                          background: 'rgba(26, 127, 55, 0.12)',
                          color: '#1a7f37',
                          border: '1px solid rgba(26, 127, 55, 0.25)',
                          padding: '1px 6px',
                          borderRadius: '4px',
                          fontWeight: 600,
                        }}
                      >
                        Hiện tại
                      </span>
                    )}
                  </span>
                  <span style={{ fontSize: '0.72rem', color: 'var(--text-secondary, #57606a)' }}>
                    {rev.created_at ? new Date(rev.created_at).toLocaleDateString() : ''}
                  </span>
                </div>

                <p
                  style={{
                    fontSize: '0.78rem',
                    margin: '0 0 6px',
                    overflow: 'hidden',
                    textOverflow: 'ellipsis',
                    whiteSpace: 'nowrap',
                    color: 'var(--text-secondary, #57606a)',
                  }}
                >
                  {rev.title}
                </p>

                <div
                  style={{
                    paddingTop: '6px',
                    borderTop: '1px solid var(--border-color, #d0d7de)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    fontSize: '0.72rem',
                    color: 'var(--text-secondary, #57606a)',
                  }}
                >
                  <span style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                    <User size={10} /> {rev.changed_by || 'user'}
                  </span>
                  {!isCurrent && (
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        showConfirm(
                          'Khôi phục phiên bản',
                          `Bạn có chắc chắn muốn khôi phục về phiên bản v${rev.revision}? Nội dung trang hiện tại sẽ được cập nhật.`,
                          () => onRollback(rev),
                          undefined,
                          { confirmText: 'Khôi phục', variant: 'primary' }
                        );
                      }}
                      style={{
                        background: 'transparent',
                        border: 'none',
                        color: 'var(--accent-color, #0969da)',
                        fontWeight: 600,
                        cursor: 'pointer',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '2px',
                        padding: 0,
                      }}
                    >
                      <RotateCcw size={10} /> Khôi phục
                    </button>
                  )}
                </div>
              </div>
            );
          })
        )}
      </div>

      {/* Preview Snippet of Selected Revision */}
      {selectedRev && (
        <div
          style={{
            padding: '12px 14px',
            borderTop: '1px solid var(--border-color, #d0d7de)',
            background: 'var(--panel-bg, #ffffff)',
            maxHeight: '180px',
            overflowY: 'auto',
          }}
        >
          <p
            style={{
              fontWeight: 700,
              fontSize: '0.78rem',
              color: 'var(--text-primary, #24292f)',
              margin: '0 0 6px',
              display: 'flex',
              alignItems: 'center',
              gap: '4px',
            }}
          >
            <Eye size={12} style={{ color: 'var(--accent-color, #0969da)' }} />
            <span>Xem nhanh v{selectedRev.revision}</span>
          </p>
          <div className="message" style={{ fontSize: '0.76rem', color: 'var(--text-secondary, #57606a)', lineHeight: 1.5 }}>
            <ReactMarkdown remarkPlugins={[remarkGfm, remarkMath]} rehypePlugins={[rehypeKatex]}>
              {selectedRev.content}
            </ReactMarkdown>
          </div>
        </div>
      )}
    </div>
  );
}
