'use client';

import React, { useState, useEffect } from 'react';
import { getApiUrl } from '../utils/api';

export default function UserProfile() {
  const [profile, setProfile] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchProfile();
  }, []);

  const fetchProfile = async () => {
    try {
      const res = await fetch(getApiUrl('/settings/profile?user_id=default'));
      if (res.ok) {
        const json = await res.json();
        setProfile(json.profile || {});
      }
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px', maxWidth: '800px', height: '100%', overflowY: 'auto' }}>
      <div>
        <h1 style={{ fontSize: '1.8rem', color: '#fff', fontWeight: 700 }}>User Memory Profile</h1>
        <p style={{ color: 'var(--text-secondary)', marginTop: '4px' }}>Information the agent has remembered across sessions.</p>
      </div>

      <div style={{ background: 'var(--panel-bg)', borderRadius: '12px', border: '1px solid var(--border-color)', padding: '24px' }}>
        {loading ? (
          <div style={{ color: '#c9d1d9' }}>Loading memory...</div>
        ) : Object.keys(profile).length === 0 ? (
          <div style={{ color: '#8b949e', fontStyle: 'italic' }}>No profile data saved yet. Have a conversation with the agent to start building memory!</div>
        ) : (
          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left' }}>
            <thead>
              <tr style={{ borderBottom: '1px solid var(--border-color)' }}>
                <th style={{ padding: '12px 8px', color: '#8b949e', fontWeight: 600 }}>Memory Key</th>
                <th style={{ padding: '12px 8px', color: '#8b949e', fontWeight: 600 }}>Value</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(profile).map(([key, value]) => (
                <tr key={key} style={{ borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
                  <td style={{ padding: '12px 8px', color: '#e6edf3', fontWeight: 500, width: '30%' }}>{key}</td>
                  <td style={{ padding: '12px 8px', color: '#c9d1d9' }}>{value}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
