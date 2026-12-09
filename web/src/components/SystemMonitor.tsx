'use client';

import React, { useState, useEffect } from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { getApiUrl } from '../utils/api';

export default function SystemMonitor() {
  const [data, setData] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchSystemMetrics();
    const interval = setInterval(fetchSystemMetrics, 2000);
    return () => clearInterval(interval);
  }, []);

  const fetchSystemMetrics = async () => {
    try {
      const res = await fetch(getApiUrl('/sys_metrics'));
      if (res.ok) {
        const json = await res.json();
        setData(prev => {
          const newData = [...prev, {
            time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' }),
            cpu: json.cpu_percent,
            ram: json.ram_percent
          }];
          return newData.slice(-30); // keep last 30 points
        });
      }
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  if (loading && data.length === 0) {
    return <div style={{ padding: '24px', color: '#fff' }}>Loading system metrics...</div>;
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', gap: '20px', overflowY: 'auto' }}>
      <div>
        <h1 style={{ fontSize: '1.8rem', color: '#fff', fontWeight: 700 }}>System Monitor</h1>
        <p style={{ color: 'var(--text-secondary)', marginTop: '4px' }}>Real-time CPU and Memory usage.</p>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '20px' }}>
        
        {/* CPU Chart */}
        <div style={{ background: 'var(--panel-bg)', borderRadius: '12px', border: '1px solid var(--border-color)', padding: '24px', height: '300px' }}>
          <h3 style={{ color: '#fff', marginBottom: '16px' }}>CPU Usage (%)</h3>
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={data}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
              <XAxis dataKey="time" stroke="#6b7280" fontSize={12} />
              <YAxis stroke="#6b7280" fontSize={12} domain={[0, 100]} />
              <Tooltip contentStyle={{ background: '#000', border: '1px solid var(--border-color)', borderRadius: '8px' }} />
              <Line type="monotone" dataKey="cpu" stroke="#ef4444" strokeWidth={2} dot={false} activeDot={{ r: 5 }} isAnimationActive={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>

        {/* RAM Chart */}
        <div style={{ background: 'var(--panel-bg)', borderRadius: '12px', border: '1px solid var(--border-color)', padding: '24px', height: '300px' }}>
          <h3 style={{ color: '#fff', marginBottom: '16px' }}>Memory Usage (%)</h3>
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={data}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
              <XAxis dataKey="time" stroke="#6b7280" fontSize={12} />
              <YAxis stroke="#6b7280" fontSize={12} domain={[0, 100]} />
              <Tooltip contentStyle={{ background: '#000', border: '1px solid var(--border-color)', borderRadius: '8px' }} />
              <Line type="monotone" dataKey="ram" stroke="#3b82f6" strokeWidth={2} dot={false} activeDot={{ r: 5 }} isAnimationActive={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>

      </div>
    </div>
  );
}
