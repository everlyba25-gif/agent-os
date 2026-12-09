"use client";

import React, { useState } from 'react';

export interface GenerateWorkflowModalProps {
  isOpen: boolean;
  isGenerating: boolean;
  onClose: () => void;
  onGenerate: (description: string) => Promise<boolean>;
}

export default function GenerateWorkflowModal({
  isOpen,
  isGenerating,
  onClose,
  onGenerate,
}: GenerateWorkflowModalProps) {
  const [description, setDescription] = useState('');

  if (!isOpen) return null;

  const handleClose = () => {
    setDescription('');
    onClose();
  };

  const handleSubmit = async () => {
    if (!description.trim() || isGenerating) return;
    const ok = await onGenerate(description);
    if (ok) {
      setDescription('');
    }
  };

  return (
    <div
      style={{
        position: 'fixed',
        inset: 0,
        background: 'rgba(15,23,42,0.55)',
        backdropFilter: 'blur(3px)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        zIndex: 100,
      }}
    >
      <div
        style={{
          background: '#ffffff',
          padding: '24px',
          borderRadius: '14px',
          width: '520px',
          maxWidth: '92vw',
          border: '1px solid #e2e8f0',
          boxShadow: '0 20px 45px rgba(15,23,42,0.18)',
        }}
      >
        <h3
          style={{
            margin: '0 0 10px 0',
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            color: '#0f172a',
            fontSize: '1.05rem',
            fontWeight: 700,
          }}
        >
          <span>🪄</span> Thiết kế Workflow bằng AI
        </h3>
        <p style={{ fontSize: '0.86rem', color: '#64748b', margin: '0 0 14px 0', lineHeight: 1.5 }}>
          Hãy mô tả quy trình làm việc bạn mong muốn bằng ngôn ngữ tự nhiên. AI sẽ tự động phân tích và tạo sơ đồ DAG
          (nodes &amp; connections) tương ứng.
        </p>

        <textarea
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          placeholder="Ví dụ: Tạo một workflow tự động tìm kiếm tin tức AI hôm nay, sau đó phân tích và viết một bài báo cáo lưu vào file báo cáo.md ở temp."
          disabled={isGenerating}
          style={{
            width: '100%',
            height: '140px',
            padding: '12px',
            background: '#f8fafc',
            border: '1px solid #cbd5e1',
            color: '#0f172a',
            borderRadius: '8px',
            boxSizing: 'border-box',
            resize: 'vertical',
            fontSize: '0.88rem',
            lineHeight: '1.5',
            fontFamily: 'inherit',
          }}
        />

        <div style={{ display: 'flex', gap: '10px', justifyContent: 'flex-end', marginTop: '20px' }}>
          <button
            type="button"
            className="toolbar-btn"
            onClick={handleClose}
            disabled={isGenerating}
            style={{
              padding: '8px 16px',
              borderRadius: '8px',
              border: '1px solid #cbd5e1',
              background: '#ffffff',
              color: '#334155',
              fontWeight: 600,
              cursor: 'pointer',
            }}
          >
            Hủy
          </button>
          <button
            type="button"
            className="toolbar-btn"
            style={{
              padding: '8px 18px',
              borderRadius: '8px',
              border: 'none',
              background: 'linear-gradient(135deg,#6366f1,#8b5cf6)',
              color: '#ffffff',
              fontWeight: 600,
              minWidth: '130px',
              cursor: isGenerating || !description.trim() ? 'not-allowed' : 'pointer',
              opacity: isGenerating || !description.trim() ? 0.6 : 1,
            }}
            onClick={handleSubmit}
            disabled={isGenerating || !description.trim()}
          >
            {isGenerating ? 'Đang tạo...' : 'Tạo sơ đồ 🚀'}
          </button>
        </div>
      </div>
    </div>
  );
}
