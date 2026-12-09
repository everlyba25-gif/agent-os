"use client";

import React, { useEffect, useState } from 'react';
import { Clock, X } from 'lucide-react';
import type { WorkflowListItem } from './workflowTypes';

export interface ScheduleConfigPayload {
  trigger_type: 'manual' | 'schedule';
  cron_expression: string;
  schedule_kind: 'cron' | 'interval' | 'once';
  schedule_interval_minutes?: number;
  schedule_status: 'active' | 'paused';
  deliver_to: string;
  delivery_target: string;
}

export interface ScheduleWorkflowModalProps {
  workflow: WorkflowListItem | null;
  onClose: () => void;
  onSave: (crewId: string, payload: ScheduleConfigPayload) => Promise<void>;
}

const CRON_PRESETS = [
  { label: 'Hàng ngày 07:00', expr: '0 7 * * *' },
  { label: 'Hàng ngày 09:00', expr: '0 9 * * *' },
  { label: 'Mỗi giờ', expr: '0 * * * *' },
  { label: 'Mỗi 30 phút', expr: '*/30 * * * *' },
  { label: 'Sáng thứ 2 (08:00)', expr: '0 8 * * 1' },
];

export default function ScheduleWorkflowModal({
  workflow,
  onClose,
  onSave,
}: ScheduleWorkflowModalProps) {
  const [triggerType, setTriggerType] = useState<'manual' | 'schedule'>('schedule');
  const [cronExpr, setCronExpr] = useState('0 8 * * *');
  const [kind, setKind] = useState<'cron' | 'interval' | 'once'>('cron');
  const [intervalMins, setIntervalMins] = useState<number>(30);
  const [status, setStatus] = useState<'active' | 'paused'>('active');
  const [deliverTo, setDeliverTo] = useState('local');
  const [deliveryTarget, setDeliveryTarget] = useState('');
  const [isSaving, setIsSaving] = useState(false);

  useEffect(() => {
    if (!workflow) return;
    setTriggerType(workflow.trigger_type === 'manual' ? 'manual' : 'schedule');
    setCronExpr(workflow.cron_expression || '0 8 * * *');
    setKind(workflow.schedule_kind || 'cron');
    setIntervalMins(workflow.schedule_interval_minutes || 30);
    setStatus(workflow.schedule_status || 'active');
    setDeliverTo(workflow.deliver_to || 'local');
    setDeliveryTarget(workflow.delivery_target || '');
  }, [workflow]);

  if (!workflow) return null;

  const handleSave = async () => {
    setIsSaving(true);
    try {
      await onSave(workflow.crew_id, {
        trigger_type: triggerType,
        cron_expression: cronExpr,
        schedule_kind: kind,
        schedule_interval_minutes: kind === 'interval' ? intervalMins : undefined,
        schedule_status: status,
        deliver_to: deliverTo,
        delivery_target: deliveryTarget,
      });
    } finally {
      setIsSaving(false);
    }
  };

  return (
    <div
      style={{
        position: 'fixed',
        inset: 0,
        background: 'rgba(0,0,0,0.65)',
        backdropFilter: 'blur(4px)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        zIndex: 100,
      }}
    >
      <div
        style={{
          background: 'var(--panel-bg)',
          padding: '24px',
          borderRadius: '14px',
          width: '540px',
          maxWidth: '90vw',
          border: '1px solid var(--border-color)',
          boxShadow: '0 20px 40px rgba(0,0,0,0.3)',
        }}
      >
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
          <h3 style={{ margin: 0, display: 'flex', alignItems: 'center', gap: '8px', color: 'var(--text-primary)', fontSize: '1.1rem' }}>
            <Clock size={18} style={{ color: 'var(--accent-color)' }} />
            <span>Thiết lập Lịch trình Tự động hóa</span>
          </h3>
          <button
            type="button"
            onClick={onClose}
            style={{ background: 'transparent', border: 'none', color: 'var(--text-secondary)', cursor: 'pointer', padding: '4px' }}
          >
            <X size={18} />
          </button>
        </div>

        <div
          style={{
            marginBottom: '16px',
            padding: '10px 14px',
            borderRadius: '8px',
            background: 'rgba(9, 105, 218, 0.05)',
            border: '1px solid rgba(9, 105, 218, 0.15)',
            fontSize: '0.85rem',
          }}
        >
          <div style={{ fontWeight: 600, color: 'var(--text-primary)' }}>{workflow.name}</div>
          <div style={{ color: 'var(--text-secondary)', fontSize: '0.78rem' }}>ID: {workflow.crew_id}</div>
        </div>

        <div style={{ marginBottom: '16px' }}>
          <label style={{ display: 'block', fontSize: '0.82rem', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '8px' }}>
            Hình thức kích hoạt:
          </label>
          <div style={{ display: 'flex', gap: '10px' }}>
            <button
              type="button"
              onClick={() => setTriggerType('schedule')}
              style={{
                flex: 1,
                padding: '10px',
                borderRadius: '8px',
                border: `1.5px solid ${triggerType === 'schedule' ? 'var(--accent-color)' : 'var(--border-color)'}`,
                background: triggerType === 'schedule' ? 'rgba(9, 105, 218, 0.08)' : 'var(--panel-bg)',
                color: triggerType === 'schedule' ? 'var(--accent-color)' : 'var(--text-primary)',
                cursor: 'pointer',
                fontWeight: 600,
                fontSize: '0.84rem',
              }}
            >
              ⏰ Theo Lịch trình (Cron)
            </button>
            <button
              type="button"
              onClick={() => setTriggerType('manual')}
              style={{
                flex: 1,
                padding: '10px',
                borderRadius: '8px',
                border: `1.5px solid ${triggerType === 'manual' ? 'var(--accent-color)' : 'var(--border-color)'}`,
                background: triggerType === 'manual' ? 'rgba(9, 105, 218, 0.08)' : 'var(--panel-bg)',
                color: triggerType === 'manual' ? 'var(--accent-color)' : 'var(--text-primary)',
                cursor: 'pointer',
                fontWeight: 600,
                fontSize: '0.84rem',
              }}
            >
              🖐️ Chạy thủ công
            </button>
          </div>
        </div>

        {triggerType === 'schedule' && (
          <>
            <div style={{ marginBottom: '14px' }}>
              <label style={{ display: 'block', fontSize: '0.82rem', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '6px' }}>
                Chu kỳ lặp lại phổ biến:
              </label>
              <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
                {CRON_PRESETS.map((preset) => (
                  <button
                    key={preset.expr}
                    type="button"
                    onClick={() => setCronExpr(preset.expr)}
                    style={{
                      padding: '4px 10px',
                      borderRadius: '6px',
                      fontSize: '0.78rem',
                      border: `1px solid ${cronExpr === preset.expr ? 'var(--accent-color)' : 'var(--border-color)'}`,
                      background: cronExpr === preset.expr ? 'rgba(9, 105, 218, 0.1)' : 'transparent',
                      color: cronExpr === preset.expr ? 'var(--accent-color)' : 'var(--text-primary)',
                      cursor: 'pointer',
                    }}
                  >
                    {preset.label}
                  </button>
                ))}
              </div>
            </div>

            <div style={{ marginBottom: '14px' }}>
              <label style={{ display: 'block', fontSize: '0.82rem', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '4px' }}>
                Biểu thức Cron (hoặc chuỗi thời gian):
              </label>
              <input
                type="text"
                value={cronExpr}
                onChange={(e) => setCronExpr(e.target.value)}
                placeholder="0 8 * * * (Phút Giờ Ngày Tháng Thứ)"
                style={{
                  width: '100%',
                  padding: '8px 12px',
                  borderRadius: '6px',
                  border: '1px solid var(--border-color)',
                  background: 'var(--bg-color)',
                  color: 'var(--text-primary)',
                  fontFamily: 'monospace',
                  fontSize: '0.9rem',
                }}
              />
              <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: '4px' }}>
                Hỗ trợ chuẩn 5 trường (ví dụ <code>0 8 * * *</code>) hoặc chuỗi <code>every 30m</code>.
              </div>
            </div>

            <div style={{ marginBottom: '14px' }}>
              <label style={{ display: 'block', fontSize: '0.82rem', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '4px' }}>
                Điểm chuyển phát kết quả (Delivery):
              </label>
              <select
                value={deliverTo}
                onChange={(e) => setDeliverTo(e.target.value)}
                style={{
                  width: '100%',
                  padding: '8px 12px',
                  borderRadius: '6px',
                  border: '1px solid var(--border-color)',
                  background: 'var(--panel-bg)',
                  color: 'var(--text-primary)',
                  fontSize: '0.85rem',
                }}
              >
                <option value="local">Nội bộ (Lưu log kết quả trong hệ thống)</option>
                <option value="space">Living Space (Lưu thành tài liệu trong Space)</option>
                <option value="slack">Slack Channel (Bắn thông báo qua Webhook/Bot)</option>
                <option value="telegram">Telegram Bot</option>
              </select>
            </div>

            <div
              style={{
                marginBottom: '20px',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                padding: '10px 14px',
                borderRadius: '8px',
                border: '1px solid var(--border-color)',
                background: 'rgba(0,0,0,0.02)',
              }}
            >
              <div>
                <div style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--text-primary)' }}>Trạng thái kích hoạt</div>
                <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
                  Cho phép APScheduler tự động kích hoạt workflow khi đến giờ
                </div>
              </div>
              <button
                type="button"
                onClick={() => setStatus((p) => (p === 'active' ? 'paused' : 'active'))}
                style={{
                  padding: '6px 14px',
                  borderRadius: '20px',
                  border: 'none',
                  cursor: 'pointer',
                  fontWeight: 600,
                  fontSize: '0.8rem',
                  background: status === 'active' ? '#16a34a' : 'var(--text-secondary)',
                  color: '#fff',
                }}
              >
                {status === 'active' ? '● Đang Bật (Active)' : '○ Tạm dừng (Paused)'}
              </button>
            </div>
          </>
        )}

        <div style={{ display: 'flex', gap: '10px', justifyContent: 'flex-end' }}>
          <button type="button" className="toolbar-btn" onClick={onClose} disabled={isSaving}>
            Đóng
          </button>
          <button
            type="button"
            className="toolbar-btn"
            style={{ background: 'var(--accent-color)', color: '#fff', fontWeight: 600, minWidth: '130px' }}
            onClick={handleSave}
            disabled={isSaving}
          >
            {isSaving ? 'Đang lưu...' : 'Lưu cấu hình'}
          </button>
        </div>
      </div>
    </div>
  );
}
