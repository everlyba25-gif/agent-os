import React from 'react';

interface AdvancedTabProps {
  maxIterations: number | '';
  autoResume: string; // 'default' | 'true' | 'false'
  maxAutoResumes: number | '';
  onMaxIterationsChange: (v: number | '') => void;
  onAutoResumeChange: (v: string) => void;
  onMaxAutoResumesChange: (v: number | '') => void;
  onDelete: () => void;
}

export default function AdvancedTab({
  maxIterations,
  autoResume,
  maxAutoResumes,
  onMaxIterationsChange,
  onAutoResumeChange,
  onMaxAutoResumesChange,
  onDelete,
}: AdvancedTabProps) {
  const inputStyle = {
    width: '100%',
    padding: '10px 12px',
    background: 'var(--input-bg)',
    border: '1px solid var(--border-color)',
    borderRadius: '6px',
    color: 'var(--text-primary)',
    fontSize: '0.9rem',
    outline: 'none',
    boxSizing: 'border-box' as const,
  };

  const labelStyle = {
    display: 'block',
    fontWeight: 600,
    fontSize: '0.85rem',
    color: 'var(--text-primary)',
    marginBottom: '6px',
  };

  const hintStyle = {
    fontSize: '0.78rem',
    color: 'var(--text-secondary)',
    marginTop: '4px',
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      {/* Execution Settings Section */}
      <div>
        <h3 style={{ fontSize: '1.2rem', fontWeight: 700, color: 'var(--text-primary)', margin: 0, display: 'flex', alignItems: 'center', gap: '8px' }}>
          ⚡ Execution Settings (Giới hạn đợt chạy & Auto-Resume)
        </h3>
        <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem', marginTop: '4px', marginBottom: '16px' }}>
          Cấu hình thông số thực thi riêng cho Agent này. Để trống hoặc chọn "Inherit Default" để tự động dùng mặc định từ file .env.
        </p>

        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          {/* Max Iterations */}
          <div>
            <label style={labelStyle}>Số bước tối đa / lượt (Max Iterations)</label>
            <input
              type="number"
              min="1"
              max="200"
              placeholder="Default (.env - AGENT_MAX_ITERATIONS)"
              value={maxIterations}
              onChange={(e) => {
                const val = e.target.value;
                onMaxIterationsChange(val === '' ? '' : parseInt(val, 10));
              }}
              style={inputStyle}
            />
            <div style={hintStyle}>
              Số lượt gọi công cụ tối đa trước khi dừng (Ví dụ: 50 bước cho Book-Writer).
            </div>
          </div>

          {/* Auto Resume */}
          <div>
            <label style={labelStyle}>Tự động nối tiếp tác vụ dài (Auto Resume)</label>
            <select
              value={autoResume}
              onChange={(e) => onAutoResumeChange(e.target.value)}
              style={inputStyle}
            >
              <option value="default">Default (.env - AGENT_AUTO_RESUME)</option>
              <option value="true">Bật (True - Tự động nối tiếp khi chạm max_iterations)</option>
              <option value="false">Tắt (False - Ngắt và hỏi người dùng trước khi tiếp tục)</option>
            </select>
            <div style={hintStyle}>
              Tự động khởi động đợt xử lý tiếp theo mà không cần người dùng nhập "Tiếp tục".
            </div>
          </div>

          {/* Max Auto Resumes */}
          <div>
            <label style={labelStyle}>Số lần tự nối tiếp tối đa (Max Auto Resumes)</label>
            <input
              type="number"
              min="1"
              max="20"
              placeholder="Default (.env - AGENT_MAX_AUTO_RESUMES)"
              value={maxAutoResumes}
              onChange={(e) => {
                const val = e.target.value;
                onMaxAutoResumesChange(val === '' ? '' : parseInt(val, 10));
              }}
              style={inputStyle}
            />
            <div style={hintStyle}>
              Số đợt tự động nối tiếp liên tiếp tối đa cho tác vụ dài (Ví dụ: 3 đợt = 150 bước tổng cộng).
            </div>
          </div>
        </div>
      </div>

      <hr style={{ border: 'none', borderTop: '1px solid var(--border-color)', margin: 0 }} />

      {/* Danger Zone Section */}
      <div>
        <h3 style={{ fontSize: '1.2rem', fontWeight: 700, color: '#ff7b72', margin: 0 }}>Danger zone</h3>
        <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem', marginTop: '4px' }}>
          Deleting this profile permanently removes its config, memory, chat sessions, skills, and API keys. This can't be undone.
        </p>

        <button
          onClick={onDelete}
          style={{
            background: 'rgba(248, 81, 73, 0.1)',
            border: '1px solid rgba(248, 81, 73, 0.3)',
            borderRadius: '6px',
            color: '#ff7b72',
            padding: '10px 20px',
            fontWeight: 600,
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            width: 'fit-content',
            marginTop: '12px',
          }}
          onMouseEnter={(e) => e.currentTarget.style.background = 'rgba(248, 81, 73, 0.2)'}
          onMouseLeave={(e) => e.currentTarget.style.background = 'rgba(248, 81, 73, 0.1)'}
        >
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
            <polyline points="3 6 5 6 21 6"></polyline>
            <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
          </svg>
          Delete profile
        </button>
      </div>
    </div>
  );
}

