'use client';

import React, { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import remarkMath from 'remark-math';
import rehypeKatex from 'rehype-katex';
import {
  FileText,
  CheckCircle2,
  XCircle,
  Clock,
  ChevronDown,
  ChevronUp,
  ArrowUpRight,
  Loader2,
  Folder,
  Layers,
  Sparkles
} from 'lucide-react';
import { getApiUrl } from '../../utils/api';

export interface PageReviewData {
  review_id: string;
  space_id: string;
  page_id?: string | null;
  title: string;
  content: string;
  notes?: string;
  status: 'pending' | 'approved' | 'declined';
}

interface PageReviewCardProps {
  reviewData: PageReviewData;
  onPageSaved?: (page: any) => void;
}

export function PageReviewCard({ reviewData, onPageSaved }: PageReviewCardProps) {
  const [status, setStatus] = useState<'pending' | 'approved' | 'declined'>(reviewData.status || 'pending');
  const [isExpanded, setIsExpanded] = useState<boolean>(true);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [savedPage, setSavedPage] = useState<any>(null);
  const [showDeclineInput, setShowDeclineInput] = useState<boolean>(false);
  const [declineReason, setDeclineReason] = useState<string>('');

  const isPending = status === 'pending';
  const isApproved = status === 'approved';
  const isDeclined = status === 'declined';

  const handleApprove = async () => {
    if (loading) return;
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(getApiUrl(`/api/spaces/reviews/${reviewData.review_id}/approve`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ reviewer: 'user' })
      });
      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || `Lỗi HTTP ${res.status}`);
      }
      const data = await res.json();
      setStatus('approved');
      setSavedPage(data.page);
      if (onPageSaved && data.page) {
        onPageSaved(data.page);
      }
    } catch (err: any) {
      setError(err.message || 'Không thể phê duyệt bản nháp này.');
    } finally {
      setLoading(false);
    }
  };

  const handleDecline = async () => {
    if (loading) return;
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(getApiUrl(`/api/spaces/reviews/${reviewData.review_id}/decline`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ reason: declineReason })
      });
      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || `Lỗi HTTP ${res.status}`);
      }
      setStatus('declined');
      setShowDeclineInput(false);
    } catch (err: any) {
      setError(err.message || 'Không thể từ chối bản nháp.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      style={{
        margin: '14px 0',
        borderRadius: '12px',
        border: `1px solid ${
          isApproved
            ? 'rgba(46, 160, 67, 0.4)'
            : isDeclined
            ? 'rgba(209, 36, 47, 0.3)'
            : 'rgba(9, 105, 218, 0.3)'
        }`,
        background: isApproved
          ? 'rgba(46, 160, 67, 0.04)'
          : isDeclined
          ? 'rgba(209, 36, 47, 0.03)'
          : 'var(--panel-bg, #f6f8fa)',
        boxShadow: '0 2px 8px rgba(0, 0, 0, 0.04)',
        overflow: 'hidden',
        transition: 'all 0.2s ease-in-out'
      }}
    >
      {/* Header bar */}
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          padding: '12px 16px',
          borderBottom: isExpanded ? '1px solid var(--border-color, #d0d7de)' : 'none',
          background: isApproved
            ? 'rgba(46, 160, 67, 0.08)'
            : isDeclined
            ? 'rgba(209, 36, 47, 0.06)'
            : 'rgba(9, 105, 218, 0.06)'
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px', minWidth: 0 }}>
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              width: '32px',
              height: '32px',
              borderRadius: '8px',
              background: isApproved ? '#2ea043' : isDeclined ? '#d1242f' : '#0969da',
              color: '#ffffff',
              flexShrink: 0
            }}
          >
            {isApproved ? <CheckCircle2 size={18} /> : isDeclined ? <XCircle size={18} /> : <Sparkles size={18} />}
          </div>
          <div style={{ minWidth: 0 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
              <span style={{ fontWeight: 600, fontSize: '0.92rem', color: 'var(--text-primary, #24292f)' }}>
                {reviewData.title || 'Bản nháp trang tài liệu'}
              </span>
              <span
                style={{
                  fontSize: '0.72rem',
                  fontWeight: 600,
                  padding: '2px 8px',
                  borderRadius: '12px',
                  textTransform: 'uppercase',
                  background: isApproved
                    ? '#dafbe1'
                    : isDeclined
                    ? '#ffebe9'
                    : '#ddf4ff',
                  color: isApproved
                    ? '#1a7f37'
                    : isDeclined
                    ? '#cf222e'
                    : '#0969da',
                  border: `1px solid ${
                    isApproved ? '#4ac26b' : isDeclined ? '#ff8182' : '#54aeff'
                  }`
                }}
              >
                {isApproved ? 'Đã lưu vào Space' : isDeclined ? 'Đã từ chối' : 'Chờ phê duyệt'}
              </span>
            </div>
            <div
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '12px',
                fontSize: '0.76rem',
                color: 'var(--text-secondary, #57606a)',
                marginTop: '3px'
              }}
            >
              <span style={{ display: 'inline-flex', alignItems: 'center', gap: '4px' }}>
                <Folder size={12} /> Space: {reviewData.space_id}
              </span>
              {reviewData.notes && <span>• {reviewData.notes}</span>}
            </div>
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
          <button
            onClick={() => {
              window.dispatchEvent(
                new CustomEvent('open-space-page', {
                  detail: {
                    spaceId: reviewData.space_id,
                    pageId: reviewData.page_id
                  }
                })
              );
            }}
            style={{
              background: 'transparent',
              border: '1px solid var(--border-color, #d0d7de)',
              borderRadius: '6px',
              padding: '3px 8px',
              fontSize: '0.74rem',
              color: 'var(--text-secondary, #57606a)',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '4px'
            }}
            title="Mở tài liệu trong Living Spaces"
          >
            <Folder size={12} /> Xem trong Spaces
          </button>
          <button
            onClick={() => setIsExpanded(!isExpanded)}
            style={{
              background: 'transparent',
              border: 'none',
              color: 'var(--text-secondary, #57606a)',
              cursor: 'pointer',
              padding: '4px',
              display: 'flex',
              alignItems: 'center',
              borderRadius: '4px'
            }}
            title={isExpanded ? 'Thu gọn xem trước' : 'Mở rộng xem trước'}
          >
            {isExpanded ? <ChevronUp size={18} /> : <ChevronDown size={18} />}
          </button>
        </div>
      </div>

      {/* Content Preview */}
      {isExpanded && (
        <div
          style={{
            padding: '16px 20px',
            fontSize: '0.88rem',
            lineHeight: 1.6,
            maxHeight: '360px',
            overflowY: 'auto',
            background: 'var(--background, #ffffff)'
          }}
        >
          <ReactMarkdown
            remarkPlugins={[remarkGfm, remarkMath]}
            rehypePlugins={[rehypeKatex]}
          >
            {reviewData.content || '*(Nội dung trống)*'}
          </ReactMarkdown>
        </div>
      )}

      {/* Error message */}
      {error && (
        <div
          style={{
            padding: '8px 16px',
            background: '#ffebe9',
            color: '#cf222e',
            fontSize: '0.8rem',
            borderTop: '1px solid #ff8182'
          }}
        >
          ⚠️ {error}
        </div>
      )}

      {/* Action Footer */}
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          padding: '10px 16px',
          borderTop: '1px solid var(--border-color, #d0d7de)',
          background: 'rgba(0, 0, 0, 0.02)',
          flexWrap: 'wrap',
          gap: '8px'
        }}
      >
        {isPending ? (
          <>
            <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary, #57606a)' }}>
              Kiểm tra kỹ nội dung trước khi lưu vào không gian làm việc.
            </div>

            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              {showDeclineInput ? (
                <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <input
                    type="text"
                    placeholder="Lý do từ chối (tùy chọn)..."
                    value={declineReason}
                    onChange={(e) => setDeclineReason(e.target.value)}
                    style={{
                      fontSize: '0.8rem',
                      padding: '4px 8px',
                      borderRadius: '6px',
                      border: '1px solid var(--border-color, #d0d7de)',
                      width: '180px'
                    }}
                  />
                  <button
                    onClick={handleDecline}
                    disabled={loading}
                    style={{
                      background: '#cf222e',
                      color: '#ffffff',
                      border: 'none',
                      padding: '5px 10px',
                      borderRadius: '6px',
                      fontSize: '0.8rem',
                      cursor: 'pointer',
                      fontWeight: 600
                    }}
                  >
                    Xác nhận
                  </button>
                  <button
                    onClick={() => setShowDeclineInput(false)}
                    style={{
                      background: 'transparent',
                      color: 'var(--text-secondary, #57606a)',
                      border: 'none',
                      padding: '4px',
                      fontSize: '0.8rem',
                      cursor: 'pointer'
                    }}
                  >
                    Hủy
                  </button>
                </div>
              ) : (
                <button
                  onClick={() => setShowDeclineInput(true)}
                  disabled={loading}
                  style={{
                    background: 'transparent',
                    color: 'var(--text-secondary, #57606a)',
                    border: '1px solid var(--border-color, #d0d7de)',
                    padding: '6px 14px',
                    borderRadius: '6px',
                    fontSize: '0.82rem',
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px'
                  }}
                >
                  <XCircle size={14} /> Từ chối
                </button>
              )}

              <button
                onClick={handleApprove}
                disabled={loading}
                style={{
                  background: '#2ea043',
                  color: '#ffffff',
                  border: 'none',
                  padding: '6px 16px',
                  borderRadius: '6px',
                  fontSize: '0.82rem',
                  fontWeight: 600,
                  cursor: loading ? 'not-allowed' : 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                  boxShadow: '0 1px 2px rgba(0, 0, 0, 0.1)'
                }}
              >
                {loading ? <Loader2 size={14} className="animate-spin" /> : <CheckCircle2 size={14} />}
                Phê duyệt & Lưu vào Space
              </button>
            </div>
          </>
        ) : isApproved ? (
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              width: '100%',
              fontSize: '0.82rem',
              color: '#1a7f37',
              fontWeight: 500
            }}
          >
            <span>
              ✅ Tài liệu đã được lưu chính thức vào <strong>{reviewData.space_id}</strong>
              {savedPage?.revision && ` (Phiên bản #${savedPage.revision})`}.
            </span>
            {(savedPage?.id || reviewData.page_id) && (
              <span
                style={{
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: '4px',
                  color: '#0969da',
                  cursor: 'pointer',
                  fontWeight: 600
                }}
                onClick={() => {
                  window.dispatchEvent(
                    new CustomEvent('open-space-page', {
                      detail: { spaceId: reviewData.space_id, pageId: savedPage?.id || reviewData.page_id }
                    })
                  );
                }}
              >
                Mở trong Living Spaces <ArrowUpRight size={14} />
              </span>
            )}
          </div>
        ) : (
          <div style={{ fontSize: '0.82rem', color: '#cf222e', fontWeight: 500 }}>
            ❌ Đã từ chối lưu bản nháp này. {declineReason && `(Lý do: ${declineReason})`}
          </div>
        )}
      </div>
    </div>
  );
}
