'use client';

import React, { useEffect, useState, useRef } from 'react';
import { getApiUrl } from '../utils/api';

export default function ProcessMonitor() {
  const [logs, setLogs] = useState<string[]>([]);
  const bottomRef = useRef<HTMLDivElement>(null);

  const fetchLogs = async () => {
    try {
      const res = await fetch(getApiUrl('/monitor/logs'));
      const data = await res.json();
      setLogs(data.logs);
    } catch (e) {
      console.error("Failed to fetch logs", e);
    }
  };

  useEffect(() => {
    fetchLogs();
    const interval = setInterval(fetchLogs, 2000); // Poll every 2 seconds
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    // Auto scroll to bottom
    if (bottomRef.current) {
      bottomRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [logs]);

  return (
    <div className="panel" style={{ height: 'calc(100vh - 100px)', display: 'flex', flexDirection: 'column' }}>
      <div className="panel-header">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"></path><polyline points="3.27 6.96 12 12.01 20.73 6.96"></polyline><line x1="12" y1="22.08" x2="12" y2="12"></line></svg>
        Background Process Monitor (agent-os.log)
      </div>
      <div style={{ flex: 1, padding: '16px', background: '#0d1117', color: '#c9d1d9', fontFamily: 'monospace', fontSize: '0.85rem', overflowY: 'auto', whiteSpace: 'pre-wrap', borderBottomLeftRadius: '12px', borderBottomRightRadius: '12px' }}>
        {logs.length === 0 ? "No logs found..." : logs.map((line, i) => (
          <div key={i} style={{ marginBottom: '2px', wordBreak: 'break-all' }}>
            {line.includes('ERROR') ? (
              <span style={{ color: '#ff7b72' }}>{line}</span>
            ) : line.includes('WARNING') ? (
              <span style={{ color: '#f2cc60' }}>{line}</span>
            ) : (
              <span>{line}</span>
            )}
          </div>
        ))}
        <div ref={bottomRef} />
      </div>
    </div>
  );
}
