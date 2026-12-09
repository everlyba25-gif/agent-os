'use client';

import React, { useState, useEffect } from 'react';
import { 
  Target, Plus, CheckCircle, Clock, PauseCircle, 
  ChevronDown, X, Sparkles, AlertCircle, Layers, Edit2, Menu, Check
} from 'lucide-react';
import { getApiUrl } from '../../utils/api';

export interface CrewGoal {
  id: string;
  crew_id: string;
  title: string;
  raw_prompt?: string;
  description?: string;
  status: string; // 'IN_PROGRESS' | 'COMPLETED' | 'DRAFT' | 'PAUSED' | 'ARCHIVED'
  scope?: string;
  domain_type?: string;
  created_at?: string;
  updated_at?: string;
  completed_at?: string;
  progress_percentage?: number;
  metadata?: any;
}

interface GoalSelectorProps {
  crewId: string;
  goals: CrewGoal[];
  activeGoalId?: string;
  onSelectGoal: (goalId: string) => void;
  onGoalCreated?: (newGoal: CrewGoal, initialMessage?: any) => void;
  onGoalUpdated?: (updatedGoal: CrewGoal) => void;
  isCreateModalOpen?: boolean;
  initialNewGoalTitle?: string;
  onCloseCreateModal?: () => void;
}

export default function GoalSelector({
  crewId,
  goals,
  activeGoalId,
  onSelectGoal,
  onGoalCreated,
  onGoalUpdated,
  isCreateModalOpen,
  initialNewGoalTitle,
  onCloseCreateModal
}: GoalSelectorProps) {
  const [isOpen, setIsOpen] = useState(false);
  const [showModal, setShowModal] = useState(false);
  const [newTitle, setNewTitle] = useState('');
  const [newPrompt, setNewPrompt] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const closeModal = () => {
    setShowModal(false);
    onCloseCreateModal?.();
  };

  useEffect(() => {
    if (isCreateModalOpen) {
      if (initialNewGoalTitle) {
        setNewTitle(initialNewGoalTitle);
      }
      setShowModal(true);
    }
  }, [isCreateModalOpen, initialNewGoalTitle]);

  // Inline rename state for Goals
  const [editingGoalId, setEditingGoalId] = useState<string | null>(null);
  const [editingGoalTitle, setEditingGoalTitle] = useState<string>('');

  const handleRenameGoal = async (goalId: string, newTitle: string) => {
    const trimmed = newTitle.trim();
    setEditingGoalId(null);
    if (!trimmed) return;
    const target = goals.find(g => g.id === goalId);
    if (target && target.title === trimmed) return;

    try {
      const res = await fetch(getApiUrl(`/api/v1/crews/${crewId}/goals/${goalId}`), {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title: trimmed })
      });
      if (res.ok) {
        const updated = await res.json();
        if (target) {
          target.title = updated.title;
        }
        if (onGoalUpdated) {
          onGoalUpdated(updated);
        }
      }
    } catch (err) {
      console.error('Failed to rename goal:', err);
    }
  };

  const activeGoal = goals.find(g => g.id === activeGoalId) || goals[0];

  const getStatusBadge = (status: string) => {
    const s = (status || '').toUpperCase();
    switch (s) {
      case 'COMPLETED':
        return {
          bg: 'rgba(16, 185, 129, 0.15)',
          border: 'rgba(16, 185, 129, 0.35)',
          color: '#10b981',
          icon: <CheckCircle size={11} />,
          text: 'Hoàn thành'
        };
      case 'PAUSED':
        return {
          bg: 'rgba(245, 158, 11, 0.15)',
          border: 'rgba(245, 158, 11, 0.35)',
          color: '#f59e0b',
          icon: <PauseCircle size={11} />,
          text: 'Tạm dừng'
        };
      default:
        return {
          bg: 'rgba(56, 189, 248, 0.15)',
          border: 'rgba(56, 189, 248, 0.35)',
          color: '#38bdf8',
          icon: <Clock size={11} />,
          text: 'Đang thực thi'
        };
    }
  };

  const handleCreateGoal = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTitle.trim() || !crewId) return;

    setSubmitting(true);
    setError(null);
    try {
      const res = await fetch(getApiUrl(`/api/v1/crews/${crewId}/goals`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          title: newTitle.trim(),
          raw_prompt: newPrompt.trim()
        })
      });

      if (!res.ok) {
        throw new Error('Không thể khởi tạo mục tiêu mới');
      }

      const createdGoal: CrewGoal = await res.json();
      const promptToDispatch = newPrompt.trim();
      setNewTitle('');
      setNewPrompt('');
      closeModal();
      setIsOpen(false);

      // Tự động chuyển giao Chỉ thị Điều hành (Executive Prompt) đến Bus tin nhắn để các bot bắt đầu thực thi
      let sentMsg: any = null;
      if (promptToDispatch) {
        try {
          const msgRes = await fetch(getApiUrl(`/api/v1/crews/${crewId}/messages`), {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              sender_id: 'user',
              sender_name: 'Human Operator',
              sender_type: 'user',
              content: promptToDispatch,
              message_type: 'CHAT',
              metadata: { goal_id: createdGoal.id }
            })
          });
          if (msgRes.ok) {
            sentMsg = await msgRes.json();
          }
        } catch (msgErr) {
          console.warn('Auto-dispatching prompt failed:', msgErr);
        }
      }

      if (onGoalCreated) {
        onGoalCreated(createdGoal, sentMsg);
      }
      onSelectGoal(createdGoal.id);
    } catch (err: any) {
      setError(err?.message || 'Có lỗi xảy ra khi tạo mục tiêu');
    } finally {
      setSubmitting(false);
    }
  };

  const activeBadge = activeGoal ? getStatusBadge(activeGoal.status) : null;

  return (
    <div style={{ position: 'relative', display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
      {/* Button "Mục tiêu" với icon ba dòng ngang bên phải theo yêu cầu */}
      <button
        type="button"
        onClick={() => setIsOpen(!isOpen)}
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: '8px',
          padding: '6px 14px',
          height: '32px',
          boxSizing: 'border-box',
          borderRadius: '8px',
          background: isOpen ? 'var(--hover-bg, rgba(99, 102, 241, 0.08))' : 'var(--card-bg, #ffffff)',
          border: `1px solid ${isOpen ? '#6366f1' : 'var(--border-color, #e2e8f0)'}`,
          color: 'var(--text-primary)',
          cursor: 'pointer',
          fontSize: '0.84rem',
          fontWeight: 600,
          transition: 'all 0.15s ease',
          boxShadow: '0 1px 3px rgba(0, 0, 0, 0.04)',
          whiteSpace: 'nowrap'
        }}
        onMouseEnter={e => {
          e.currentTarget.style.borderColor = '#6366f1';
          e.currentTarget.style.boxShadow = '0 2px 8px rgba(99, 102, 241, 0.12)';
        }}
        onMouseLeave={e => {
          if (!isOpen) {
            e.currentTarget.style.borderColor = 'var(--border-color, #e2e8f0)';
            e.currentTarget.style.boxShadow = '0 1px 3px rgba(0, 0, 0, 0.04)';
          }
        }}
        title="Danh sách các mục tiêu của đội"
      >
        <span>Mục tiêu</span>
        <Menu size={15} style={{ color: isOpen ? '#6366f1' : 'var(--text-secondary)' }} />
      </button>

      {/* Button "+" Thêm nhanh mục tiêu mới */}
      <button
        type="button"
        onClick={() => {
          setNewTitle('');
          setNewPrompt('');
          setShowModal(true);
        }}
        title="Tạo mục tiêu mới (+)"
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          width: '32px',
          height: '32px',
          borderRadius: '8px',
          background: 'rgba(99, 102, 241, 0.1)',
          border: '1px solid rgba(99, 102, 241, 0.25)',
          color: '#4f46e5',
          cursor: 'pointer',
          transition: 'all 0.15s ease',
          boxShadow: '0 1px 3px rgba(0, 0, 0, 0.04)'
        }}
        onMouseEnter={e => {
          e.currentTarget.style.background = '#4f46e5';
          e.currentTarget.style.color = '#ffffff';
        }}
        onMouseLeave={e => {
          e.currentTarget.style.background = 'rgba(99, 102, 241, 0.1)';
          e.currentTarget.style.color = '#4f46e5';
        }}
      >
        <Plus size={16} />
      </button>

      {/* Dropdown Menu bề rộng đủ để hiển thị mục tiêu dài */}
      {isOpen && (
        <>
          <div
            style={{ position: 'fixed', inset: 0, zIndex: 60 }}
            onClick={() => setIsOpen(false)}
          />
          <div style={{
            position: 'absolute',
            top: 'calc(100% + 8px)',
            right: 0,
            width: '480px',
            maxWidth: '92vw',
            background: 'var(--panel-bg, #ffffff)',
            backdropFilter: 'blur(20px)',
            border: '1px solid var(--border-color, #e2e8f0)',
            borderRadius: '14px',
            boxShadow: '0 16px 40px rgba(0, 0, 0, 0.15), 0 0 0 1px rgba(99, 102, 241, 0.1)',
            zIndex: 70,
            overflow: 'hidden',
            display: 'flex',
            flexDirection: 'column',
            animation: 'fadeInScale 0.18s cubic-bezier(0.16, 1, 0.3, 1)'
          }}>
            <div style={{
              padding: '12px 16px',
              borderBottom: '1px solid var(--border-color, #e2e8f0)',
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              background: 'rgba(99, 102, 241, 0.03)'
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Target size={15} style={{ color: '#6366f1' }} />
                <span style={{ fontSize: '0.84rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                  Mục tiêu của đội ({goals.length})
                </span>
              </div>
              <button
                type="button"
                onClick={() => { setShowModal(true); setIsOpen(false); }}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '5px',
                  padding: '5px 12px',
                  borderRadius: '8px',
                  background: 'linear-gradient(135deg, #6366f1, #4f46e5)',
                  color: '#fff',
                  border: 'none',
                  fontSize: '0.78rem',
                  fontWeight: 600,
                  cursor: 'pointer',
                  boxShadow: '0 2px 8px rgba(99, 102, 241, 0.25)',
                  transition: 'transform 0.12s ease'
                }}
                onMouseEnter={e => e.currentTarget.style.transform = 'scale(1.02)'}
                onMouseLeave={e => e.currentTarget.style.transform = 'scale(1)'}
                title="Khởi tạo mục tiêu mới"
              >
                <Plus size={13} />
                <span>Tạo mới</span>
              </button>
            </div>

            <div className="hover-scroll-container" style={{ maxHeight: '360px', padding: '10px' }}>
              {goals.length === 0 ? (
                <div style={{ padding: '28px 16px', textAlign: 'center', color: 'var(--text-secondary)', fontSize: '0.84rem' }}>
                  <p style={{ margin: '0 0 10px 0', fontWeight: 600, color: 'var(--text-primary)' }}>Chưa có mục tiêu nào</p>
                  <p style={{ margin: 0, fontSize: '0.78rem' }}>Hãy nhấp "+ Tạo mới" để thiết lập mục tiêu đầu tiên cho đội ngũ!</p>
                </div>
              ) : (
                goals.map(goal => {
                    const isSelected = goal.id === activeGoal?.id;
                    const isEditing = editingGoalId === goal.id;
                    const badge = getStatusBadge(goal.status);
                    const formattedDate = goal.created_at ? new Date(goal.created_at).toLocaleDateString('vi-VN', { day: '2-digit', month: '2-digit' }) : '';
                    return (
                      <div
                        key={goal.id}
                        onClick={() => {
                          if (!isEditing) {
                            onSelectGoal(goal.id);
                            setIsOpen(false);
                          }
                        }}
                        style={{
                          width: '100%',
                          display: 'flex',
                          flexDirection: 'column',
                          gap: '6px',
                          padding: '12px 14px',
                          borderRadius: '10px',
                          background: isSelected ? 'rgba(99, 102, 241, 0.08)' : 'var(--card-bg, #ffffff)',
                          border: isSelected ? '1.5px solid #6366f1' : '1px solid var(--border-color, #e2e8f0)',
                          cursor: 'pointer',
                          textAlign: 'left',
                          transition: 'all 0.15s ease',
                          marginBottom: '8px',
                          boxShadow: isSelected ? '0 2px 10px rgba(99, 102, 241, 0.1)' : '0 1px 3px rgba(0,0,0,0.02)'
                        }}
                        onMouseEnter={e => {
                          if (!isSelected) {
                            e.currentTarget.style.borderColor = 'rgba(99, 102, 241, 0.4)';
                            e.currentTarget.style.background = 'var(--hover-bg, rgba(99, 102, 241, 0.04))';
                          }
                        }}
                        onMouseLeave={e => {
                          if (!isSelected) {
                            e.currentTarget.style.borderColor = 'var(--border-color, #e2e8f0)';
                            e.currentTarget.style.background = 'var(--card-bg, #ffffff)';
                          }
                        }}
                      >
                        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '8px' }}>
                          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flex: 1, minWidth: 0 }}>
                            <span
                              title={badge.text}
                              style={{
                                display: 'inline-flex',
                                alignItems: 'center',
                                gap: '4px',
                                padding: '2px 8px',
                                borderRadius: '6px',
                                background: badge.bg,
                                color: badge.color,
                                fontSize: '0.68rem',
                                fontWeight: 700,
                                flexShrink: 0
                              }}
                            >
                              {badge.icon}
                              <span>{badge.text}</span>
                            </span>
                            {formattedDate && (
                              <span style={{ fontSize: '0.72rem', color: 'var(--text-secondary)' }}>
                                {formattedDate}
                              </span>
                            )}
                          </div>

                          <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexShrink: 0 }}>
                            {isSelected && (
                              <span style={{
                                display: 'inline-flex', alignItems: 'center', gap: '4px',
                                fontSize: '0.72rem', fontWeight: 700, color: '#6366f1'
                              }}>
                                <Check size={14} />
                                Đang chọn
                              </span>
                            )}
                            <button
                              type="button"
                              title="Đổi tên mục tiêu"
                              onClick={e => {
                                e.stopPropagation();
                                setEditingGoalId(goal.id);
                                setEditingGoalTitle(goal.title);
                              }}
                              style={{
                                background: 'transparent',
                                border: 'none',
                                color: 'var(--text-secondary)',
                                cursor: 'pointer',
                                padding: '3px',
                                borderRadius: '4px',
                                display: 'flex',
                                alignItems: 'center'
                              }}
                              onMouseEnter={e => e.currentTarget.style.color = '#6366f1'}
                              onMouseLeave={e => e.currentTarget.style.color = 'var(--text-secondary)'}
                            >
                              <Edit2 size={12} />
                            </button>
                          </div>
                        </div>

                        {/* Tiêu đề mục tiêu */}
                        {isEditing ? (
                          <input
                            type="text"
                            value={editingGoalTitle}
                            autoFocus
                            onClick={e => e.stopPropagation()}
                            onChange={e => setEditingGoalTitle(e.target.value)}
                            onKeyDown={e => {
                              if (e.key === 'Enter') {
                                e.preventDefault();
                                e.stopPropagation();
                                handleRenameGoal(goal.id, editingGoalTitle);
                              } else if (e.key === 'Escape') {
                                e.preventDefault();
                                e.stopPropagation();
                                setEditingGoalId(null);
                              }
                            }}
                            onBlur={() => handleRenameGoal(goal.id, editingGoalTitle)}
                            style={{
                              fontSize: '0.88rem', fontWeight: 700,
                              color: 'var(--text-primary)',
                              background: 'rgba(99, 102, 241, 0.1)',
                              border: '1px solid #6366f1',
                              borderRadius: '6px',
                              padding: '4px 8px',
                              outline: 'none',
                              width: '100%',
                              boxSizing: 'border-box'
                            }}
                          />
                        ) : (
                          <div style={{
                            fontSize: '0.9rem',
                            fontWeight: isSelected ? 700 : 600,
                            color: isSelected ? '#4f46e5' : 'var(--text-primary)',
                            lineHeight: 1.4,
                            wordBreak: 'break-word'
                          }}>
                            {goal.title}
                          </div>
                        )}

                        {/* Yêu cầu / Scope tóm tắt */}
                        {(goal.scope || goal.raw_prompt) && (
                          <div style={{
                            fontSize: '0.76rem',
                            color: 'var(--text-secondary)',
                            lineHeight: 1.45,
                            display: '-webkit-box',
                            WebkitLineClamp: 2,
                            WebkitBoxOrient: 'vertical',
                            overflow: 'hidden'
                          }}>
                            {goal.scope || goal.raw_prompt}
                          </div>
                        )}
                      </div>
                    );
                })
              )}
            </div>
          </div>
        </>
      )}

      {/* Luxury Create New Mission Modal */}
      {showModal && (
        <div style={{
          position: 'fixed',
          inset: 0,
          background: 'rgba(5, 8, 16, 0.65)',
          backdropFilter: 'blur(10px)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          zIndex: 120,
          padding: '20px'
        }}>
          <div style={{
            width: '100%',
            maxWidth: '520px',
            background: 'var(--panel-bg)',
            border: '1px solid rgba(255, 255, 255, 0.1)',
            borderRadius: '16px',
            boxShadow: '0 24px 60px rgba(0, 0, 0, 0.4), 0 0 0 1px rgba(99, 102, 241, 0.2)',
            overflow: 'hidden'
          }}>
            <div style={{
              padding: '18px 22px',
              borderBottom: '1px solid var(--border-color)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              background: 'linear-gradient(135deg, rgba(99, 102, 241, 0.08), rgba(56, 189, 248, 0.05))'
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <div style={{
                  width: '32px',
                  height: '32px',
                  borderRadius: '8px',
                  background: 'linear-gradient(135deg, #6366f1, #38bdf8)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  color: '#fff',
                  boxShadow: '0 4px 12px rgba(99, 102, 241, 0.3)'
                }}>
                  <Sparkles size={16} />
                </div>
                <div>
                  <h3 style={{ margin: 0, fontSize: '1.02rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                    Khởi tạo Mục tiêu Mới
                  </h3>
                  <span style={{ fontSize: '0.72rem', color: 'var(--text-secondary)' }}>
                    Mục tiêu độc lập • Không ghi đè workspace cũ
                  </span>
                </div>
              </div>
              <button
                type="button"
                onClick={closeModal}
                style={{
                  background: 'transparent',
                  border: 'none',
                  color: 'var(--text-secondary)',
                  cursor: 'pointer',
                  padding: '6px',
                  borderRadius: '6px'
                }}
              >
                <X size={17} />
              </button>
            </div>

            <form onSubmit={handleCreateGoal} style={{ padding: '22px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
              {error && (
                <div style={{
                  padding: '10px 14px',
                  borderRadius: '8px',
                  background: 'rgba(239, 68, 68, 0.1)',
                  border: '1px solid rgba(239, 68, 68, 0.25)',
                  color: '#ef4444',
                  fontSize: '0.8rem',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '8px'
                }}>
                  <AlertCircle size={15} />
                  {error}
                </div>
              )}

              <div>
                <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, color: 'var(--text-primary)', marginBottom: '6px' }}>
                  Tên Mục tiêu (Executive Goal Title)
                </label>
                <input
                  type="text"
                  required
                  placeholder="VD: Tích hợp Cổng thanh toán VietQR & Webhook..."
                  value={newTitle}
                  onChange={e => setNewTitle(e.target.value)}
                  style={{
                    width: '100%',
                    padding: '10px 14px',
                    borderRadius: '10px',
                    border: '1px solid var(--border-color)',
                    background: 'var(--bg-color)',
                    color: 'var(--text-primary)',
                    fontSize: '0.86rem',
                    outline: 'none',
                    boxSizing: 'border-box',
                    transition: 'border-color 0.15s ease'
                  }}
                  onFocus={e => e.currentTarget.style.borderColor = '#6366f1'}
                  onBlur={e => e.currentTarget.style.borderColor = 'var(--border-color)'}
                />
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, color: 'var(--text-primary)', marginBottom: '6px' }}>
                  Chỉ thị Điều hành (Executive Prompt)
                </label>
                <textarea
                  rows={4}
                  placeholder="Mô tả cụ thể mục tiêu, tiêu chí nghiệm thu để Chief of Staff phân rã thành tasks và phân công bot..."
                  value={newPrompt}
                  onChange={e => setNewPrompt(e.target.value)}
                  style={{
                    width: '100%',
                    padding: '10px 14px',
                    borderRadius: '10px',
                    border: '1px solid var(--border-color)',
                    background: 'var(--bg-color)',
                    color: 'var(--text-primary)',
                    fontSize: '0.86rem',
                    outline: 'none',
                    resize: 'vertical',
                    boxSizing: 'border-box',
                    transition: 'border-color 0.15s ease'
                  }}
                  onFocus={e => e.currentTarget.style.borderColor = '#6366f1'}
                  onBlur={e => e.currentTarget.style.borderColor = 'var(--border-color)'}
                />
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '6px' }}>
                <button
                  type="button"
                  onClick={closeModal}
                  style={{
                    padding: '9px 16px',
                    borderRadius: '9px',
                    border: '1px solid var(--border-color)',
                    background: 'transparent',
                    color: 'var(--text-secondary)',
                    fontSize: '0.84rem',
                    fontWeight: 600,
                    cursor: 'pointer'
                  }}
                >
                  Huỷ
                </button>
                <button
                  type="submit"
                  disabled={submitting || !newTitle.trim()}
                  style={{
                    padding: '9px 22px',
                    borderRadius: '9px',
                    border: 'none',
                    background: submitting || !newTitle.trim() ? 'var(--border-color)' : 'linear-gradient(135deg, #6366f1, #4f46e5)',
                    color: '#fff',
                    fontSize: '0.84rem',
                    fontWeight: 600,
                    cursor: submitting || !newTitle.trim() ? 'default' : 'pointer',
                    boxShadow: '0 4px 14px rgba(99, 102, 241, 0.3)'
                  }}
                >
                  {submitting ? 'Đang tạo...' : 'Khởi tạo Mục tiêu'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
