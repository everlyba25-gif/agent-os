'use client';

import React, { useEffect, useRef } from 'react';
import { Terminal as XTerm } from '@xterm/xterm';
import { FitAddon } from '@xterm/addon-fit';
import '@xterm/xterm/css/xterm.css';
import { getWsUrl } from '../utils/api';

export default function Terminal() {
  const terminalRef = useRef<HTMLDivElement>(null);
  const term = useRef<XTerm | null>(null);
  const fitAddon = useRef<FitAddon | null>(null);
  const ws = useRef<WebSocket | null>(null);

  useEffect(() => {
    if (!terminalRef.current) return;

    term.current = new XTerm({
      cursorBlink: true,
      theme: {
        background: 'transparent',
        foreground: '#c9d1d9',
        cursor: '#58a6ff',
      },
      fontFamily: '"Fira Code", monospace',
      fontSize: 14,
    });

    fitAddon.current = new FitAddon();
    term.current.loadAddon(fitAddon.current);

    term.current.open(terminalRef.current);
    fitAddon.current.fit();

    // Connect to WebSocket PTY using env variables or defaults
    ws.current = new WebSocket(getWsUrl('/pty', '8000'));

    ws.current.onopen = () => {
      term.current?.writeln('Connected to Agent OS Native PTY...');
    };

    ws.current.onmessage = async (event) => {
      let data = event.data;
      if (data instanceof Blob) {
        data = await data.text();
      }
      term.current?.write(data);
    };

    term.current.onData((data) => {
      if (ws.current?.readyState === WebSocket.OPEN) {
        ws.current.send(data);
      }
    });

    const handleResize = () => {
      fitAddon.current?.fit();
    };

    window.addEventListener('resize', handleResize);

    return () => {
      window.removeEventListener('resize', handleResize);
      ws.current?.close();
      term.current?.dispose();
    };
  }, []);

  return (
    <div className="panel" style={{ 
      flex: 1, 
      minWidth: '300px', 
      display: 'flex', 
      flexDirection: 'column',
      overflow: 'hidden'
    }}>
      <div className="panel-header" style={{ 
        display: 'flex', 
        justifyContent: 'space-between', 
        alignItems: 'center',
        padding: '16px 20px',
        flexDirection: 'row',
        gap: '12px'
      }}>
        <div style={{ 
          display: 'flex', 
          alignItems: 'center', 
          gap: '8px',
          flexDirection: 'row'
        }}>
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><polyline points="4 17 10 11 4 5"></polyline><line x1="12" y1="19" x2="20" y2="19"></line></svg>
          <span>Native PTY</span>
        </div>
      </div>
      
      <div className="terminal-container" style={{ flex: 1, display: 'flex', flexDirection: 'column' }}>
        <div ref={terminalRef} className="terminal-wrapper" style={{ flex: 1 }} />
      </div>
    </div>
  );
}
