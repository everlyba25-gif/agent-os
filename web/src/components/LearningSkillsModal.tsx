import React, { useState, useEffect } from 'react';

interface SkillProposal {
  id: string;
  skill_name: string;
  title: string;
  category: string;
  description: string;
  draft_file_path: string;
  confidence_score: number;
  status: 'PROPOSED' | 'APPROVED' | 'REJECTED';
  review_note?: string | null;
  created_at: string;
}

interface LearningSkillsModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export const LearningSkillsModal: React.FC<LearningSkillsModalProps> = ({ isOpen, onClose }) => {
  const [proposals, setProposals] = useState<SkillProposal[]>([]);
  const [selectedProposal, setSelectedProposal] = useState<SkillProposal | null>(null);
  const [draftContent, setDraftContent] = useState<string>('');
  const [loading, setLoading] = useState(false);
  const [isReflecting, setIsReflecting] = useState(false);
  const [activeFilter, setActiveFilter] = useState<'ALL' | 'PROPOSED' | 'APPROVED' | 'REJECTED'>('PROPOSED');
  const [reviewNote, setReviewNote] = useState('');

  useEffect(() => {
    if (isOpen) {
      fetchProposals();
    }
  }, [isOpen, activeFilter]);

  const fetchProposals = async () => {
    setLoading(true);
    try {
      const url =
        activeFilter === 'ALL'
          ? '/api/learning/proposals'
          : `/api/learning/proposals?status=${activeFilter}`;
      const res = await fetch(url);
      if (res.ok) {
        const data = await res.json();
        setProposals(data.proposals || []);
        if (data.proposals && data.proposals.length > 0 && !selectedProposal) {
          selectProposal(data.proposals[0]);
        }
      }
    } catch (e) {
      console.error('Error fetching proposals:', e);
    } finally {
      setLoading(false);
    }
  };

  const selectProposal = async (prop: SkillProposal) => {
    setSelectedProposal(prop);
    try {
      const res = await fetch(`/api/learning/proposals/${prop.id}`);
      if (res.ok) {
        const data = await res.json();
        setDraftContent(data.draft_content || '');
      }
    } catch (e) {
      console.error('Error fetching draft content:', e);
    }
  };

  const handleTriggerReflect = async () => {
    setIsReflecting(true);
    try {
      const res = await fetch('/api/learning/reflect?limit=15', { method: 'POST' });
      if (res.ok) {
        await fetchProposals();
      }
    } catch (e) {
      console.error('Error triggering reflection:', e);
    } finally {
      setIsReflecting(false);
    }
  };

  const handleApprove = async () => {
    if (!selectedProposal) return;
    setLoading(true);
    try {
      const res = await fetch(`/api/learning/proposals/${selectedProposal.id}/approve`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ review_note: reviewNote || 'Approved by operator' }),
      });
      if (res.ok) {
        setReviewNote('');
        await fetchProposals();
      }
    } catch (e) {
      console.error('Error approving proposal:', e);
    } finally {
      setLoading(false);
    }
  };

  const handleReject = async () => {
    if (!selectedProposal) return;
    setLoading(true);
    try {
      const res = await fetch(`/api/learning/proposals/${selectedProposal.id}/reject`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ reason: reviewNote || 'Rejected by operator' }),
      });
      if (res.ok) {
        setReviewNote('');
        await fetchProposals();
      }
    } catch (e) {
      console.error('Error rejecting proposal:', e);
    } finally {
      setLoading(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div
      style={{
        position: 'fixed',
        top: 0,
        left: 0,
        right: 0,
        bottom: 0,
        backgroundColor: 'rgba(0, 0, 0, 0.75)',
        backdropFilter: 'blur(8px)',
        zIndex: 9999,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        padding: '20px',
      }}
    >
      <div
        style={{
          width: '100%',
          maxWidth: '860px',
          background: 'linear-gradient(145deg, #161b22, #0d1117)',
          border: '1px solid rgba(255, 255, 255, 0.12)',
          borderRadius: '16px',
          boxShadow: '0 20px 40px rgba(0, 0, 0, 0.6)',
          display: 'flex',
          flexDirection: 'column',
          maxHeight: '85vh',
          overflow: 'hidden',
          color: '#e6edf3',
        }}
      >
        {/* Header */}
        <div
          style={{
            padding: '16px 20px',
            borderBottom: '1px solid rgba(255, 255, 255, 0.08)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <span style={{ fontSize: '1.3rem' }}>🧠</span>
            <div>
              <div style={{ fontWeight: 600, fontSize: '1rem' }}>
                Local Continuous Learning & Skills Evolution
              </div>
              <div style={{ fontSize: '0.78rem', color: '#8b949e' }}>
                Tự động suy ngẫm, trích xuất quy trình mẫu và đóng gói thành Kỹ năng mới
              </div>
            </div>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <button
              type="button"
              onClick={handleTriggerReflect}
              disabled={isReflecting}
              style={{
                padding: '6px 12px',
                borderRadius: '6px',
                backgroundColor: '#238636',
                color: '#ffffff',
                border: 'none',
                fontSize: '0.82rem',
                fontWeight: 600,
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
              }}
            >
              <span>{isReflecting ? '⏳ Đang quét...' : '⚡ Scan & Reflect Now'}</span>
            </button>
            <button
              type="button"
              onClick={onClose}
              style={{
                background: 'transparent',
                border: 'none',
                color: '#8b949e',
                fontSize: '1.2rem',
                cursor: 'pointer',
                padding: '4px',
              }}
            >
              ✕
            </button>
          </div>
        </div>

        {/* Filter Bar */}
        <div
          style={{
            display: 'flex',
            padding: '8px 20px',
            backgroundColor: 'rgba(255, 255, 255, 0.02)',
            borderBottom: '1px solid rgba(255, 255, 255, 0.06)',
            gap: '8px',
          }}
        >
          {(['PROPOSED', 'APPROVED', 'REJECTED', 'ALL'] as const).map((filter) => (
            <button
              key={filter}
              type="button"
              onClick={() => setActiveFilter(filter)}
              style={{
                padding: '4px 10px',
                borderRadius: '12px',
                border: 'none',
                fontSize: '0.78rem',
                fontWeight: 500,
                cursor: 'pointer',
                backgroundColor: activeFilter === filter ? '#1f6feb' : 'transparent',
                color: activeFilter === filter ? '#ffffff' : '#8b949e',
              }}
            >
              {filter === 'PROPOSED' && '💡 Chờ duyệt'}
              {filter === 'APPROVED' && '✅ Đã kích hoạt'}
              {filter === 'REJECTED' && '❌ Từ chối'}
              {filter === 'ALL' && 'Tất cả'}
            </button>
          ))}
        </div>

        {/* Body Split: List vs Preview */}
        <div style={{ flex: 1, display: 'flex', overflow: 'hidden' }}>
          {/* Left Column: Proposals List */}
          <div
            style={{
              width: '320px',
              borderRight: '1px solid rgba(255, 255, 255, 0.08)',
              overflowY: 'auto',
              padding: '12px',
              display: 'flex',
              flexDirection: 'column',
              gap: '8px',
            }}
          >
            {proposals.length === 0 ? (
              <div style={{ color: '#8b949e', fontSize: '0.85rem', fontStyle: 'italic', padding: '12px' }}>
                Không có đề xuất nào trong danh mục này. Bấm "Scan & Reflect Now" để phát hiện kỹ năng mới.
              </div>
            ) : (
              proposals.map((p) => {
                const isSelected = selectedProposal?.id === p.id;
                return (
                  <div
                    key={p.id}
                    onClick={() => selectProposal(p)}
                    style={{
                      padding: '10px 12px',
                      borderRadius: '8px',
                      cursor: 'pointer',
                      backgroundColor: isSelected ? 'rgba(56, 139, 253, 0.15)' : 'rgba(255, 255, 255, 0.03)',
                      border: `1px solid ${isSelected ? '#388bfd' : 'rgba(255, 255, 255, 0.06)'}`,
                      transition: 'all 0.15s ease',
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
                      <span style={{ fontWeight: 600, fontSize: '0.85rem', color: '#e6edf3' }}>
                        {p.title}
                      </span>
                      <span
                        style={{
                          fontSize: '0.7rem',
                          padding: '2px 6px',
                          borderRadius: '8px',
                          backgroundColor:
                            p.confidence_score >= 0.85
                              ? 'rgba(35, 134, 54, 0.2)'
                              : 'rgba(210, 153, 34, 0.2)',
                          color: p.confidence_score >= 0.85 ? '#3fb950' : '#d29922',
                        }}
                      >
                        {Math.round(p.confidence_score * 100)}%
                      </span>
                    </div>
                    <div style={{ fontSize: '0.78rem', color: '#8b949e', marginBottom: '4px' }}>
                      {p.description.slice(0, 75)}...
                    </div>
                    <div style={{ display: 'flex', gap: '6px' }}>
                      <span
                        style={{
                          fontSize: '0.7rem',
                          color: '#58a6ff',
                          backgroundColor: 'rgba(56, 139, 253, 0.1)',
                          padding: '1px 6px',
                          borderRadius: '4px',
                        }}
                      >
                        🏷️ {p.category}
                      </span>
                    </div>
                  </div>
                );
              })
            )}
          </div>

          {/* Right Column: Draft Preview & Approval */}
          <div
            style={{
              flex: 1,
              padding: '16px 20px',
              overflowY: 'auto',
              display: 'flex',
              flexDirection: 'column',
              gap: '12px',
            }}
          >
            {selectedProposal ? (
              <>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                  <div>
                    <h3 style={{ margin: '0 0 4px 0', fontSize: '1.05rem', color: '#58a6ff' }}>
                      {selectedProposal.title}
                    </h3>
                    <div style={{ fontSize: '0.8rem', color: '#8b949e', fontFamily: 'monospace' }}>
                      ID: {selectedProposal.skill_name} • Category: {selectedProposal.category}
                    </div>
                  </div>
                  <span
                    style={{
                      padding: '3px 8px',
                      borderRadius: '8px',
                      fontSize: '0.75rem',
                      fontWeight: 600,
                      backgroundColor:
                        selectedProposal.status === 'APPROVED'
                          ? 'rgba(35, 134, 54, 0.2)'
                          : selectedProposal.status === 'REJECTED'
                          ? 'rgba(248, 81, 73, 0.2)'
                          : 'rgba(56, 139, 253, 0.2)',
                      color:
                        selectedProposal.status === 'APPROVED'
                          ? '#3fb950'
                          : selectedProposal.status === 'REJECTED'
                          ? '#f85149'
                          : '#58a6ff',
                    }}
                  >
                    {selectedProposal.status}
                  </span>
                </div>

                <div
                  style={{
                    backgroundColor: 'rgba(0, 0, 0, 0.3)',
                    border: '1px solid rgba(255, 255, 255, 0.08)',
                    borderRadius: '8px',
                    padding: '14px',
                    fontFamily: 'monospace',
                    fontSize: '0.82rem',
                    lineHeight: '1.5',
                    color: '#c9d1d9',
                    whiteSpace: 'pre-wrap',
                    maxHeight: '300px',
                    overflowY: 'auto',
                  }}
                >
                  {draftContent || 'Loading draft content...'}
                </div>

                {/* Review Actions if PROPOSED */}
                {selectedProposal.status === 'PROPOSED' && (
                  <div
                    style={{
                      marginTop: 'auto',
                      paddingTop: '12px',
                      borderTop: '1px solid rgba(255, 255, 255, 0.08)',
                      display: 'flex',
                      flexDirection: 'column',
                      gap: '10px',
                    }}
                  >
                    <input
                      type="text"
                      placeholder="Ghi chú đánh giá / phản hồi..."
                      value={reviewNote}
                      onChange={(e) => setReviewNote(e.target.value)}
                      style={{
                        padding: '8px 12px',
                        borderRadius: '6px',
                        backgroundColor: 'rgba(255, 255, 255, 0.05)',
                        border: '1px solid rgba(255, 255, 255, 0.12)',
                        color: '#e6edf3',
                        fontSize: '0.85rem',
                      }}
                    />
                    <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '8px' }}>
                      <button
                        type="button"
                        onClick={handleReject}
                        disabled={loading}
                        style={{
                          padding: '8px 16px',
                          borderRadius: '6px',
                          backgroundColor: 'rgba(248, 81, 73, 0.15)',
                          color: '#f85149',
                          border: '1px solid rgba(248, 81, 73, 0.3)',
                          fontSize: '0.85rem',
                          fontWeight: 600,
                          cursor: 'pointer',
                        }}
                      >
                        ❌ Từ chối (Decline)
                      </button>
                      <button
                        type="button"
                        onClick={handleApprove}
                        disabled={loading}
                        style={{
                          padding: '8px 16px',
                          borderRadius: '6px',
                          backgroundColor: '#238636',
                          color: '#ffffff',
                          border: 'none',
                          fontSize: '0.85rem',
                          fontWeight: 600,
                          cursor: 'pointer',
                        }}
                      >
                        ✅ Duyệt & Triển khai (Approve & Deploy)
                      </button>
                    </div>
                  </div>
                )}
              </>
            ) : (
              <div style={{ color: '#8b949e', fontSize: '0.9rem', fontStyle: 'italic', margin: 'auto' }}>
                Chọn một đề xuất bên trái để xem nội dung chi tiết.
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
