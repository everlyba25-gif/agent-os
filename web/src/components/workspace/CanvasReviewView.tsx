'use client';

import React, { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import remarkMath from 'remark-math';
import rehypeKatex from 'rehype-katex';
import 'katex/dist/katex.min.css';
import {
  CheckCircle2,
  XCircle,
  Loader2,
  Folder,
  Layers,
  Sparkles,
  MessageSquare
} from 'lucide-react';
import { getApiUrl } from '../../utils/api';
import { CanvasPayload } from '../../context/CanvasContext';

export interface CanvasReviewViewProps {
  reviewData: CanvasPayload;
  onStatusChanged?: (status: 'approved' | 'declined', page?: any) => void;
  onAskAgent?: (text: string) => void;
}

export default function CanvasReviewView({
  reviewData,
  onStatusChanged,
  onAskAgent
}: CanvasReviewViewProps) {
  const [status, setStatus] = useState<'pending' | 'approved' | 'declined'>(
    reviewData.status || 'pending'
  );
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showDeclineInput, setShowDeclineInput] = useState(false);
  const [declineReason, setDeclineReason] = useState('');

  const isPending = status === 'pending';
  const isApproved = status === 'approved';
  const isDeclined = status === 'declined';

  const handleApprove = async () => {
    if (!reviewData.reviewId || loading) return;
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(getApiUrl(`/api/spaces/reviews/${reviewData.reviewId}/approve`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ reviewer: 'user' })
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || `Lỗi HTTP ${res.status}`);
      }
      const data = await res.json();
      setStatus('approved');
      if (onStatusChanged) onStatusChanged('approved', data.page);
    } catch (err: any) {
      setError(err.message || 'Không thể phê duyệt bản nháp này.');
    } finally {
      setLoading(false);
    }
  };

  const handleDecline = async () => {
    if (!reviewData.reviewId || loading) return;
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(getApiUrl(`/api/spaces/reviews/${reviewData.reviewId}/decline`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ reviewer: 'user', reason: declineReason })
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || `Lỗi HTTP ${res.status}`);
      }
      setStatus('declined');
      setShowDeclineInput(false);
      if (onStatusChanged) onStatusChanged('declined');
    } catch (err: any) {
      setError(err.message || 'Không thể từ chối bản nháp.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        height: '100%',
        background: 'var(--bg-primary, #ffffff)',
        overflow: 'hidden'
      }}
      className="canvas-review-view"
    >
      {/* Review Header Banner */}
      <div
        style={{
          padding: '12px 20px',
          background: isApproved
            ? 'rgba(46, 160, 67, 0.08)'
            : isDeclined
            ? 'rgba(209, 36, 47, 0.06)'
            : 'rgba(9, 105, 218, 0.06)',
          borderBottom: '1px solid var(--border-color, #d0d7de)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexWrap: 'wrap',
          gap: '8px'
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Folder size={15} style={{ color: 'var(--text-secondary, #57606a)' }} />
          <span style={{ fontSize: '0.85rem', color: 'var(--text-secondary, #57606a)' }}>
            Không gian lưu trữ: <strong>{reviewData.spaceId || 'Default Space'}</strong>
          </span>
          {reviewData.pageId && (
            <span style={{ fontSize: '0.78rem', color: 'var(--text-secondary, #57606a)' }}>
              (ID: {reviewData.pageId})
            </span>
          )}
        </div>

        {reviewData.notes && (
          <div
            style={{
              fontSize: '0.8rem',
              color: 'var(--text-secondary, #57606a)',
              fontStyle: 'italic',
              width: '100%',
              marginTop: '4px'
            }}
          >
            💡 Ghi chú từ Agent: {reviewData.notes}
          </div>
        )}
      </div>

      {/* Review Content Body */}
      <div
        style={{
          flex: 1,
          overflowY: 'auto',
          padding: '24px',
          color: 'var(--text-primary, #24292f)',
          lineHeight: '1.6'
        }}
        className="canvas-content-markdown"
      >
        <ReactMarkdown
          remarkPlugins={[remarkGfm, remarkMath]}
          rehypePlugins={[rehypeKatex]}
        >
          {reviewData.content || '*Chưa có nội dung bản nháp.*'}
        </ReactMarkdown>
      </div>

      {error && (
        <div
          style={{
            padding: '8px 16px',
            background: 'rgba(209, 36, 47, 0.1)',
            color: '#cf222e',
            fontSize: '0.82rem',
            borderTop: '1px solid rgba(209, 36, 47, 0.2)'
          }}
        >
          ⚠️ {error}
        </div>
      )}

      {/* Footer Actions */}
      <div
        style={{
          padding: '12px 20px',
          borderTop: '1px solid var(--border-color, #d0d7de)',
          background: 'var(--bg-secondary, #f6f8fa)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexWrap: 'wrap',
          gap: '10px'
        }}
      >
        {isPending ? (
          <>
            <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary, #57606a)' }}>
              Kiểm tra kỹ nội dung trước khi lưu chính thức vào Living Space.
            </div>

            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              {showDeclineInput ? (
                <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <input
                    type="text"
                    placeholder="Lý do từ chối..."
                    value={declineReason}
                    onChange={(e) => setDeclineReason(e.target.value)}
                    style={{
                      fontSize: '0.82rem',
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
                      padding: '6px 12px',
                      borderRadius: '6px',
                      fontSize: '0.82rem',
                      cursor: 'pointer'
                    }}
                  >
                    Xác nhận từ chối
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
                  gap: '6px'
                }}
              >
                {loading ? <Loader2 size={14} className="animate-spin" /> : <CheckCircle2 size={14} />}
                Phê duyệt & Lưu vào Space
              </button>
            </div>
          </>
        ) : isApproved ? (
          <div style={{ fontSize: '0.85rem', color: '#1a7f37', fontWeight: 600 }}>
            ✅ Bản thảo đã được phê duyệt và lưu chính thức vào Living Space.
          </div>
        ) : (
          <div style={{ fontSize: '0.85rem', color: '#cf222e', fontWeight: 600 }}>
            ❌ Bản nháp này đã bị từ chối.
          </div>
        )}
      </div>
    </div>
  );
}
