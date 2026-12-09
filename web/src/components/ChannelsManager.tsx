'use client';

import React, { useState, useEffect } from 'react';
import { useAppModal } from './AppModalProvider';
import { getApiUrl } from '../utils/api';

interface Channel {
  id: number;
  platform: string;
  bot_token: string;
  webhook_url: string;
  status: string;
  created_at: string;
}

export default function ChannelsManager() {
  const [channels, setChannels] = useState<Channel[]>([]);
  const [loading, setLoading] = useState(true);
  const { showAlert, showConfirm } = useAppModal();
  
  const [platform, setPlatform] = useState('Telegram');
  const [botToken, setBotToken] = useState('');
  const [webhookUrl, setWebhookUrl] = useState('');
  const [slackSigningSecret, setSlackSigningSecret] = useState('');
  const [slackTeamId, setSlackTeamId] = useState('');
  const [slackAllowedUsers, setSlackAllowedUsers] = useState('');

  useEffect(() => {
    fetchChannels();
  }, []);

  const fetchChannels = async () => {
    try {
      setLoading(true);
      const res = await fetch(getApiUrl('/channels'));
      const data = await res.json();
      setChannels(data.channels || []);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const handleAdd = async () => {
    if (!platform || (!botToken && platform !== 'Zalo Cá Nhân')) return showAlert('Lỗi', 'Platform and Token are required');
    try {
      let finalWebhookUrl = webhookUrl;
      if (platform === 'Slack') {
        finalWebhookUrl = JSON.stringify({
          signing_secret: slackSigningSecret.trim(),
          team_id: slackTeamId.trim(),
          allowed_users: slackAllowedUsers.trim()
        });
      }
      await fetch(getApiUrl('/channels'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ platform, bot_token: botToken, webhook_url: finalWebhookUrl }),
      });
      setPlatform('Telegram');
      setBotToken('');
      setWebhookUrl('');
      setSlackSigningSecret('');
      setSlackTeamId('');
      setSlackAllowedUsers('');
      fetchChannels();
    } catch (e) {
      console.error(e);
    }
  };

  const handleDelete = async (id: number) => {
    showConfirm('Xác nhận', 'Are you sure you want to delete this channel integration?', async () => {
      try {
        await fetch(getApiUrl(`/channels/${id}`), { method: 'DELETE' });
        fetchChannels();
      } catch (e) {
        console.error(e);
      }
    });
  };

  const toggleStatus = async (id: number, currentStatus: string) => {
    const newStatus = currentStatus === 'active' ? 'inactive' : 'active';
    try {
      await fetch(getApiUrl(`/channels/${id}/status`), {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status: newStatus }),
      });
      fetchChannels();
    } catch (e) {
      console.error(e);
    }
  };

  if (loading) return <div style={{ padding: '24px', color: 'var(--text-primary)' }}>Loading Channels...</div>;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', gap: '20px', overflowY: 'auto', paddingRight: '8px' }}>
      <div>
        <h1 style={{ fontSize: '1.8rem', color: 'var(--text-primary)', fontWeight: 700 }}>Multi-Channel Integrations</h1>
        <p style={{ color: 'var(--text-secondary)', marginTop: '4px' }}>Connect E-PAA to Telegram, Discord, Slack, etc.</p>
      </div>

      <div style={{ background: 'var(--panel-bg)', borderRadius: '12px', border: '1px solid var(--border-color)', padding: '24px' }}>
        <h3 style={{ color: 'var(--text-primary)', marginBottom: '16px' }}>Add Channel</h3>
        
        {platform === 'Slack' ? (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '14px', marginBottom: '16px' }}>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 2fr 2fr', gap: '16px' }}>
              <select 
                value={platform} onChange={e => setPlatform(e.target.value)}
                style={{ padding: '10px', background: 'var(--bg-color)', border: '1px solid var(--border-color)', color: 'var(--text-primary)', borderRadius: '6px' }}
              >
                <option value="Telegram">Telegram</option>
                <option value="Slack">Slack (Enterprise)</option>
                <option value="Zalo OA">Zalo OA</option>
                <option value="Zalo Cá Nhân">Zalo Cá Nhân</option>
                <option value="Discord">Discord</option>
                <option value="Custom Webhook">Custom Webhook</option>
              </select>
              <input 
                type="password" 
                placeholder="Slack Bot OAuth Token (xoxb-...)"
                value={botToken} onChange={e => setBotToken(e.target.value)}
                style={{ padding: '10px', background: 'var(--bg-color)', border: '1px solid var(--border-color)', color: 'var(--text-primary)', borderRadius: '6px' }}
              />
              <input 
                type="password" 
                placeholder="Slack Signing Secret"
                value={slackSigningSecret} onChange={e => setSlackSigningSecret(e.target.value)}
                style={{ padding: '10px', background: 'var(--bg-color)', border: '1px solid var(--border-color)', color: 'var(--text-primary)', borderRadius: '6px' }}
              />
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
              <input 
                type="text" 
                placeholder="Workspace Team ID (e.g. T01234567 - Tùy chọn)"
                value={slackTeamId} onChange={e => setSlackTeamId(e.target.value)}
                style={{ padding: '10px', background: 'var(--bg-color)', border: '1px solid var(--border-color)', color: 'var(--text-primary)', borderRadius: '6px' }}
              />
              <input 
                type="text" 
                placeholder="Allowed User IDs Whitelist (e.g. U12345,U67890 - Tùy chọn)"
                value={slackAllowedUsers} onChange={e => setSlackAllowedUsers(e.target.value)}
                style={{ padding: '10px', background: 'var(--bg-color)', border: '1px solid var(--border-color)', color: 'var(--text-primary)', borderRadius: '6px' }}
              />
            </div>

            {/* Slack Webhook Endpoints Guide */}
            <div style={{ background: 'rgba(9, 105, 218, 0.05)', border: '1px dashed var(--accent-color, #0969da)', borderRadius: '8px', padding: '12px 16px', fontSize: '0.84rem' }}>
              <div style={{ fontWeight: 600, color: 'var(--accent-color, #0969da)', marginBottom: '6px' }}>
                🔗 Slack App Configuration Endpoints:
              </div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '4px', color: 'var(--text-secondary)' }}>
                <div>• <strong>Event Subscriptions Request URL:</strong> <code style={{ background: 'rgba(0,0,0,0.06)', padding: '2px 6px', borderRadius: '4px' }}>http://&lt;your-host&gt;:8050/webhook/slack</code></div>
                <div>• <strong>Interactivity & Shortcuts Request URL:</strong> <code style={{ background: 'rgba(0,0,0,0.06)', padding: '2px 6px', borderRadius: '4px' }}>http://&lt;your-host&gt;:8050/webhook/slack/interactive</code></div>
                <div style={{ marginTop: '4px', fontSize: '0.78rem', color: '#1a7f37' }}>
                  ⚡ Kế thừa từ OpenDots: Tự động theo dõi luồng (Thread Continuity không cần tag @) & Duyệt tài liệu Living Spaces trực tiếp bằng Block Kit Cards.
                </div>
              </div>
            </div>
          </div>
        ) : (
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 2fr 2fr', gap: '16px', marginBottom: '16px' }}>
            <select 
              value={platform} onChange={e => setPlatform(e.target.value)}
              style={{ padding: '10px', background: 'var(--bg-color)', border: '1px solid var(--border-color)', color: 'var(--text-primary)', borderRadius: '6px' }}
            >
              <option value="Telegram">Telegram</option>
              <option value="Slack">Slack (Enterprise)</option>
              <option value="Zalo OA">Zalo OA</option>
              <option value="Zalo Cá Nhân">Zalo Cá Nhân</option>
              <option value="Discord">Discord</option>
              <option value="Custom Webhook">Custom Webhook</option>
            </select>
            <input 
              type="password" 
              placeholder={
                platform === 'Zalo OA' ? 'Zalo OA Access Token' : 
                platform === 'Zalo Cá Nhân' ? 'Không cần Token (Dùng Zalo Web)' : 
                'Bot Token / API Key'
              } 
              value={botToken} onChange={e => setBotToken(e.target.value)}
              disabled={platform === 'Zalo Cá Nhân'}
              style={{ 
                padding: '10px', 
                background: platform === 'Zalo Cá Nhân' ? 'rgba(255,255,255,0.05)' : 'var(--bg-color)', 
                border: '1px solid var(--border-color)', 
                color: 'var(--text-primary)', 
                borderRadius: '6px' 
              }}
            />
            <input 
              type="text" 
              placeholder={
                platform === 'Telegram' ? "Telegram Chat ID (e.g. 7068671986)" : 
                platform === 'Zalo OA' ? "Zalo User ID (Người nhận)" : 
                platform === 'Zalo Cá Nhân' ? "Số điện thoại / ID Người nhận" : 
                "Webhook URL (Optional)"
              } 
              value={webhookUrl} 
              onChange={e => setWebhookUrl(e.target.value)}
              style={{ padding: '10px', background: 'var(--bg-color)', border: '1px solid var(--border-color)', color: 'var(--text-primary)', borderRadius: '6px' }}
            />
          </div>
        )}

        <button onClick={handleAdd} style={{ background: '#3b82f6', color: '#fff', border: 'none', padding: '10px 20px', borderRadius: '6px', fontWeight: 600, cursor: 'pointer' }}>
          Save Integration
        </button>
      </div>

      <div style={{ background: 'var(--panel-bg)', borderRadius: '12px', border: '1px solid var(--border-color)', overflow: 'hidden' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left' }}>
          <thead>
            <tr style={{ background: 'rgba(255,255,255,0.05)', borderBottom: '1px solid var(--border-color)' }}>
              <th style={{ padding: '16px', color: 'var(--text-secondary)' }}>Platform</th>
              <th style={{ padding: '16px', color: 'var(--text-secondary)' }}>Webhook / Chat ID</th>
              <th style={{ padding: '16px', color: 'var(--text-secondary)' }}>Status</th>
              <th style={{ padding: '16px', color: 'var(--text-secondary)', textAlign: 'right' }}>Actions</th>
            </tr>
          </thead>
          <tbody>
            {channels.length === 0 ? (
              <tr><td colSpan={4} style={{ padding: '24px', textAlign: 'center', color: 'var(--text-secondary)' }}>No channels configured.</td></tr>
            ) : channels.map(c => (
              <tr key={c.id} style={{ borderBottom: '1px solid var(--border-color)' }}>
                <td style={{ padding: '16px', fontWeight: 600, color: 'var(--text-primary)' }}>{c.platform}</td>
                <td style={{ padding: '16px', color: 'var(--text-secondary)', fontSize: '0.85rem' }}>
                  {c.platform === 'Telegram' ? `Chat ID: ${c.webhook_url}` : (c.webhook_url || <em style={{ color: '#666' }}>Polling mode</em>)}
                </td>
                <td style={{ padding: '16px' }}>
                  <span style={{ 
                    padding: '4px 8px', borderRadius: '4px', fontSize: '0.8rem', fontWeight: 600,
                    background: c.status === 'active' ? 'rgba(34,197,94,0.2)' : 'rgba(107,114,128,0.2)',
                    color: c.status === 'active' ? '#22c55e' : '#9ca3af'
                  }}>
                    {c.status.toUpperCase()}
                  </span>
                </td>
                <td style={{ padding: '16px', textAlign: 'right' }}>
                  <button onClick={() => toggleStatus(c.id, c.status)} style={{ background: 'transparent', border: '1px solid var(--border-color)', color: 'var(--text-primary)', padding: '6px 12px', borderRadius: '6px', marginRight: '8px', cursor: 'pointer' }}>
                    {c.status === 'active' ? 'Disable' : 'Enable'}
                  </button>
                  <button onClick={() => handleDelete(c.id)} style={{ background: 'transparent', border: '1px solid #ef4444', color: '#ef4444', padding: '6px 12px', borderRadius: '6px', cursor: 'pointer' }}>
                    Delete
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
