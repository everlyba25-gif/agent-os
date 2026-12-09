'use client';

import React, { useState } from 'react';
import { getApiUrl } from '../../utils/api';

interface StagedTask {
  order: number;
  title: string;
  description: string;
  assigned_template_id: string;
  node_type: string;
  output_artifact_path?: string;
  input_artifacts?: string[];
  depends_on?: number[];
}

interface CreateFeatureModalProps {
  phaseId: number;
  phaseName: string;
  projectId: number;
  feature?: any;
  onClose: () => void;
  onCreate: (result: { feature: any; tasksCreated: number }) => void;
  onUpdate?: (feature: any) => void;
}

const BOT_TEMPLATES = [
  { id: 'senior_developer', name: 'Senior Developer' },
  { id: 'qa_security_reviewer', name: 'QA & Security Reviewer' },
  { id: 'figma_bro', name: 'Figma Bro (UI/UX)' },
  { id: 'writing_bot', name: 'Writing Bot (Docs)' },
  { id: 'growth_marketer', name: 'Growth Marketer' },
  { id: 'legal_advisor', name: 'Legal & Compliance' },
  { id: 'data_analyst', name: 'Data Analyst' },
];

export default function CreateFeatureModal({
  phaseId,
  phaseName,
  projectId,
  feature,
  onClose,
  onCreate,
  onUpdate,
}: CreateFeatureModalProps) {
  const isEdit = Boolean(feature);
  const [name, setName] = useState(feature?.name || '');
  const [description, setDescription] = useState(feature?.description || '');
  const [loading, setLoading] = useState(false);
  const [decomposing, setDecomposing] = useState(false);
  const [error, setError] = useState('');

  // AI Staging State
  const [activeFeatureId, setActiveFeatureId] = useState<number | null>(feature?.id || null);
  const [stagedTasks, setStagedTasks] = useState<StagedTask[]>([]);
  const [isStagingView, setIsStagingView] = useState(false);
  const [committing, setCommitting] = useState(false);

  const handleAiDecompose = async () => {
    if (!name.trim()) return;
    setDecomposing(true);
    setError('');
    try {
      let targetFeatureId = activeFeatureId;

      // If feature does not exist yet, save it first
      if (!targetFeatureId) {
        const createRes = await fetch(getApiUrl(`/kanban/phases/${phaseId}/features`), {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            name: name.trim(),
            description: description.trim(),
            project_id: projectId,
          }),
        });
        if (!createRes.ok) {
          const err = await createRes.json();
          setError(err.detail || 'Không thể tạo feature trước khi phân rã');
          return;
        }
        const created = await createRes.json();
        targetFeatureId = created.feature.id;
        setActiveFeatureId(targetFeatureId);
      }

      // Call AI Decompose API
      const res = await fetch(getApiUrl(`/kanban/features/${targetFeatureId}/ai-decompose`), {
        method: 'POST',
      });
      if (!res.ok) {
        const err = await res.json();
        setError(err.detail || 'Phân rã thất bại');
        return;
      }
      const data = await res.json();
      setStagedTasks(data.staged_tasks || []);
      setIsStagingView(true);
    } catch (e: any) {
      setError(e.message || 'Lỗi kết nối khi phân rã');
    } finally {
      setDecomposing(false);
    }
  };

  const handleCommitStagedTasks = async () => {
    if (!activeFeatureId) return;
    setCommitting(true);
    setError('');
    try {
      const res = await fetch(getApiUrl(`/kanban/features/${activeFeatureId}/commit-tasks`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ tasks: stagedTasks }),
      });
      if (!res.ok) {
        const err = await res.json();
        setError(err.detail || 'Lưu task thất bại');
        return;
      }
      const data = await res.json();
      onCreate({
        feature: { id: activeFeatureId, name, description },
        tasksCreated: data.tasks_created_count || stagedTasks.length,
      });
      onClose();
    } catch (e: any) {
      setError(e.message || 'Lỗi khi commit staged tasks');
    } finally {
      setCommitting(false);
    }
  };

  const handleUpdateTaskField = (index: number, field: keyof StagedTask, value: any) => {
    setStagedTasks((prev) => {
      const copy = [...prev];
      copy[index] = { ...copy[index], [field]: value };
      return copy;
    });
  };

  const handleAddTask = () => {
    const nextOrder = stagedTasks.length + 1;
    setStagedTasks((prev) => [
      ...prev,
      {
        order: nextOrder,
        title: `Task ${nextOrder}`,
        description: '',
        assigned_template_id: 'senior_developer',
        node_type: 'WORKER',
        output_artifact_path: `task_${nextOrder}_artifact.md`,
      },
    ]);
  };

  const handleRemoveTask = (index: number) => {
    setStagedTasks((prev) => prev.filter((_, idx) => idx !== index));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;
    setLoading(true);
    setError('');
    try {
      if (isEdit && feature) {
        const res = await fetch(getApiUrl(`/kanban/features/${feature.id}`), {
          method: 'PUT',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            name: name.trim(),
            description: description.trim(),
          }),
        });
        if (!res.ok) {
          const err = await res.json();
          setError(err.detail || 'Cập nhật thất bại');
          return;
        }
        const data = await res.json();
        if (onUpdate) onUpdate(data.feature);
        onClose();
      } else {
        const res = await fetch(getApiUrl(`/kanban/phases/${phaseId}/features`), {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            name: name.trim(),
            description: description.trim(),
            project_id: projectId,
          }),
        });
        if (!res.ok) {
          const err = await res.json();
          setError(err.detail || 'Tạo thất bại');
          return;
        }
        const data = await res.json();
        onCreate({ feature: data.feature, tasksCreated: data.tasks_created || 0 });
        onClose();
      }
    } catch {
      setError('Lỗi kết nối');
    } finally {
      setLoading(false);
    }
  };


  return (
    <div
      style={{
        position: 'fixed', top: 0, left: 0, right: 0, bottom: 0,
        background: 'rgba(0,0,0,0.65)', zIndex: 1010,
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        backdropFilter: 'blur(6px)',
      }}
      onClick={(e) => { if (e.target === e.currentTarget) onClose(); }}
    >
      <div style={{
        background: 'var(--bg-color)',
        width: isStagingView ? '860px' : '580px',
        maxWidth: '96vw', maxHeight: '92vh',
        borderRadius: '14px', boxShadow: '0 16px 52px rgba(0,0,0,0.3)',
        overflow: 'hidden', display: 'flex', flexDirection: 'column',
        transition: 'width 0.25s ease',
      }}>
        {/* Header */}
        <div style={{
          padding: '16px 22px', borderBottom: '1px solid var(--border-color)',
          display: 'flex', justifyContent: 'space-between', alignItems: 'center',
          background: 'var(--header-bg)', flexShrink: 0,
        }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <span style={{ fontSize: '1.2rem' }}>
                {isStagingView ? '🎯' : isEdit ? '✏️' : '⚡'}
              </span>
              <h3 style={{ margin: 0, fontSize: '1.02rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                {isStagingView
                  ? 'Chief of Staff — AI Task Staging & Assignment'
                  : isEdit ? 'Chỉnh Sửa Chức Năng' : 'Thêm Chức Năng'}
              </h3>
            </div>
            <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', marginTop: '3px' }}>
              Giai đoạn: {phaseName} {isStagingView && `• Phân rã cho: "${name}"`}
            </div>
          </div>
          <button onClick={onClose} style={{
            background: 'transparent', border: 'none',
            color: 'var(--text-secondary)', cursor: 'pointer', fontSize: '1.4rem', lineHeight: 1,
          }}>×</button>
        </div>

        {/* Body */}
        {isStagingView ? (
          <div style={{ padding: '22px', overflowY: 'auto', flex: 1, display: 'flex', flexDirection: 'column', gap: '16px' }}>
            <div style={{
              padding: '10px 14px', borderRadius: '8px',
              background: 'rgba(99,102,241,0.08)', border: '1px solid rgba(99,102,241,0.2)',
              fontSize: '0.82rem', color: 'var(--text-secondary)', lineHeight: 1.5,
            }}>
              💡 <strong>Mô hình Điều phối Đa Tác tử:</strong> Chief of Staff đã tự động phân rã chức năng này thành quy trình
              Maker (Worker) ➔ Checker (Auditor) với các Bot Template chuyên biệt. Bạn có thể kiểm tra, chỉnh sửa hoặc gán lại bot trước khi đưa vào Kanban.
            </div>

            {/* Staging Table */}
            <div style={{ border: '1px solid var(--border-color)', borderRadius: '8px', overflow: 'hidden' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.84rem' }}>
                <thead>
                  <tr style={{ background: 'var(--panel-bg)', borderBottom: '1px solid var(--border-color)', textAlign: 'left' }}>
                    <th style={{ padding: '8px 12px', width: '40px' }}>#</th>
                    <th style={{ padding: '8px 12px' }}>Tên Task & Mô tả</th>
                    <th style={{ padding: '8px 12px', width: '190px' }}>Bot Template</th>
                    <th style={{ padding: '8px 12px', width: '110px' }}>Vai trò</th>
                    <th style={{ padding: '8px 12px', width: '140px' }}>Output Artifact</th>
                    <th style={{ padding: '8px 12px', width: '40px' }}></th>
                  </tr>
                </thead>
                <tbody>
                  {stagedTasks.map((t, idx) => (
                    <tr key={idx} style={{ borderBottom: '1px solid var(--border-color)' }}>
                      <td style={{ padding: '8px 12px', color: 'var(--text-secondary)', fontWeight: 600 }}>
                        {idx + 1}
                      </td>
                      <td style={{ padding: '8px 12px' }}>
                        <input
                          type="text"
                          value={t.title}
                          onChange={(e) => handleUpdateTaskField(idx, 'title', e.target.value)}
                          style={{
                            width: '100%', padding: '5px 8px', borderRadius: '4px',
                            border: '1px solid var(--border-color)', background: 'var(--panel-bg)',
                            color: 'var(--text-primary)', fontSize: '0.84rem', fontWeight: 600,
                            boxSizing: 'border-box',
                          }}
                        />
                        <input
                          type="text"
                          value={t.description}
                          onChange={(e) => handleUpdateTaskField(idx, 'description', e.target.value)}
                          placeholder="Mô tả công việc chi tiết..."
                          style={{
                            width: '100%', padding: '4px 8px', borderRadius: '4px', marginTop: '4px',
                            border: '1px solid var(--border-color)', background: 'var(--panel-bg)',
                            color: 'var(--text-secondary)', fontSize: '0.78rem', boxSizing: 'border-box',
                          }}
                        />
                      </td>
                      <td style={{ padding: '8px 12px' }}>
                        <select
                          value={t.assigned_template_id}
                          onChange={(e) => handleUpdateTaskField(idx, 'assigned_template_id', e.target.value)}
                          style={{
                            width: '100%', padding: '5px 8px', borderRadius: '4px',
                            border: '1px solid var(--border-color)', background: 'var(--panel-bg)',
                            color: 'var(--text-primary)', fontSize: '0.82rem',
                          }}
                        >
                          {BOT_TEMPLATES.map((b) => (
                            <option key={b.id} value={b.id}>{b.name}</option>
                          ))}
                        </select>
                      </td>
                      <td style={{ padding: '8px 12px' }}>
                        <select
                          value={t.node_type}
                          onChange={(e) => handleUpdateTaskField(idx, 'node_type', e.target.value)}
                          style={{
                            width: '100%', padding: '5px 8px', borderRadius: '4px',
                            border: '1px solid var(--border-color)', background: 'var(--panel-bg)',
                            color: t.node_type === 'AUDITOR' ? '#f59e0b' : '#3b82f6',
                            fontWeight: 600, fontSize: '0.8rem',
                          }}
                        >
                          <option value="WORKER">WORKER</option>
                          <option value="AUDITOR">AUDITOR</option>
                        </select>
                      </td>
                      <td style={{ padding: '8px 12px' }}>
                        <input
                          type="text"
                          value={t.output_artifact_path || ''}
                          onChange={(e) => handleUpdateTaskField(idx, 'output_artifact_path', e.target.value)}
                          placeholder="specs.md"
                          style={{
                            width: '100%', padding: '5px 8px', borderRadius: '4px',
                            border: '1px solid var(--border-color)', background: 'var(--panel-bg)',
                            color: 'var(--text-primary)', fontSize: '0.8rem', fontFamily: 'monospace',
                            boxSizing: 'border-box',
                          }}
                        />
                      </td>
                      <td style={{ padding: '8px 12px', textAlign: 'center' }}>
                        <button
                          type="button"
                          onClick={() => handleRemoveTask(idx)}
                          style={{
                            background: 'transparent', border: 'none', color: '#ef4444',
                            cursor: 'pointer', fontSize: '1rem',
                          }}
                          title="Xóa task"
                        >
                          🗑️
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div>
              <button
                type="button"
                onClick={handleAddTask}
                style={{
                  padding: '7px 14px', borderRadius: '6px', border: '1px dashed var(--border-color)',
                  background: 'transparent', color: 'var(--accent-color)', cursor: 'pointer',
                  fontSize: '0.82rem', fontWeight: 600,
                }}
              >
                + Thêm Task Staging
              </button>
            </div>

            {error && (
              <div style={{
                padding: '10px 14px', borderRadius: '7px',
                background: 'rgba(220,38,38,0.1)', border: '1px solid rgba(220,38,38,0.3)',
                color: '#dc2626', fontSize: '0.82rem',
              }}>
                ❌ {error}
              </div>
            )}

            {/* Actions for Staging View */}
            <div style={{ display: 'flex', gap: '10px', justifyContent: 'flex-end', paddingTop: '10px' }}>
              <button
                type="button"
                onClick={() => setIsStagingView(false)}
                style={{
                  padding: '9px 18px', borderRadius: '7px', border: '1px solid var(--border-color)',
                  background: 'transparent', color: 'var(--text-primary)', cursor: 'pointer', fontSize: '0.85rem',
                }}
              >
                Quay lại
              </button>
              <button
                type="button"
                disabled={committing || stagedTasks.length === 0}
                onClick={handleCommitStagedTasks}
                style={{
                  padding: '9px 24px', borderRadius: '7px', border: 'none',
                  background: committing ? 'var(--text-secondary)' : '#10b981',
                  color: '#fff', fontWeight: 700, cursor: committing ? 'default' : 'pointer', fontSize: '0.88rem',
                }}
              >
                {committing ? 'Đang commit...' : `🚀 Đưa ${stagedTasks.length} Tasks vào Kanban`}
              </button>
            </div>
          </div>
        ) : (
          <form onSubmit={handleSubmit} style={{
            padding: '22px', display: 'flex', flexDirection: 'column', gap: '18px',
            overflowY: 'auto', flex: 1,
          }}>
            {/* Tên */}
            <div>
              <label style={{ display: 'block', marginBottom: '6px', fontSize: '0.82rem', fontWeight: 600, color: 'var(--text-primary)' }}>
                Tên chức năng *
              </label>
              <input
                autoFocus
                type="text"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="VD: Module Đăng nhập & Xác thực Google OAuth"
                style={{
                  width: '100%', padding: '9px 12px', borderRadius: '7px',
                  border: '1px solid var(--border-color)', background: 'var(--panel-bg)',
                  color: 'var(--text-primary)', fontSize: '0.9rem', boxSizing: 'border-box',
                }}
              />
            </div>

            {/* Mô tả */}
            <div>
              <label style={{ display: 'block', marginBottom: '6px', fontSize: '0.82rem', fontWeight: 600, color: 'var(--text-primary)' }}>
                Mô tả yêu cầu chi tiết *
              </label>
              <textarea
                required
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                rows={5}
                placeholder="Mô tả chi tiết yêu cầu nghiệp vụ, tiêu chí chấp nhận, luồng xử lý chính..."
                style={{
                  width: '100%', padding: '9px 12px', borderRadius: '7px',
                  border: '1px solid var(--border-color)', background: 'var(--panel-bg)',
                  color: 'var(--text-primary)', fontSize: '0.88rem', resize: 'vertical',
                  boxSizing: 'border-box', lineHeight: 1.6,
                }}
              />
            </div>


            {error && (
              <div style={{
                padding: '10px 14px', borderRadius: '7px',
                background: 'rgba(220,38,38,0.1)', border: '1px solid rgba(220,38,38,0.3)',
                color: '#dc2626', fontSize: '0.82rem',
              }}>
                ❌ {error}
              </div>
            )}

            {/* Actions */}
            <div style={{ display: 'flex', gap: '10px', justifyContent: 'space-between', alignItems: 'center', paddingTop: '6px' }}>
              <button
                type="button"
                disabled={decomposing || !name.trim()}
                onClick={handleAiDecompose}
                style={{
                  padding: '9px 18px', borderRadius: '7px',
                  border: '1px solid #6366f1', background: 'rgba(99,102,241,0.1)',
                  color: '#6366f1', fontWeight: 700, cursor: (!name.trim() || decomposing) ? 'default' : 'pointer',
                  fontSize: '0.85rem', display: 'flex', alignItems: 'center', gap: '6px',
                }}
              >
                <span>✨</span>
                {decomposing ? 'Chief of Staff đang phân rã...' : 'Phân Rã Bằng AI'}
              </button>

              <div style={{ display: 'flex', gap: '10px' }}>
                <button type="button" onClick={onClose} style={{
                  padding: '9px 18px', borderRadius: '7px', border: '1px solid var(--border-color)',
                  background: 'transparent', color: 'var(--text-primary)', cursor: 'pointer', fontSize: '0.85rem',
                }}>Hủy</button>
                <button type="submit" disabled={loading || !name.trim() || !description.trim()} style={{
                  padding: '9px 20px', borderRadius: '7px', border: 'none',
                  background: loading ? 'var(--text-secondary)' : 'var(--accent-color)',
                  color: '#fff', fontWeight: 600, cursor: loading ? 'default' : 'pointer', fontSize: '0.85rem',
                  opacity: (!name.trim() || !description.trim()) ? 0.5 : 1,
                }}>
                  {loading ? (isEdit ? 'Đang lưu...' : 'Đang tạo...') : isEdit ? 'Lưu' : '✅ Tạo Chức Năng'}
                </button>
              </div>
            </div>
          </form>
        )}
      </div>
    </div>
  );
}
