"use client";

import React, { useState, useEffect, useCallback, useRef } from 'react';
import { getApiUrl } from '../utils/api';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

interface AgentRun {
  run_id: string;
  session_id: string;
  profile_name: string;
  prompt: string;
  prompt_full: string;
  output_preview: string;
  steps: Array<{ tool: string; input: string; output: string; log?: string }>;
  step_count: number;
  status: 'success' | 'error' | 'cancelled';
  latency_ms: number;
  model: string;
  created_at: string;
}

interface RunsResponse {
  runs: AgentRun[];
  total: number;
  page: number;
  limit: number;
}

const PAGE_SIZE = 25;

const PROFILE_COLORS: Record<string, string> = {
  default: '#58a6ff', Researcher: '#3fb950', Developer: '#f78166',
  Analyst: '#d2a8ff', Manager: '#ffa657',
};
const STATUS_COLORS: Record<string, string> = {
  success: '#3fb950', error: '#f78166', cancelled: '#ffa657',
};
const STATUS_ICONS: Record<string, string> = {
  success: '✅', error: '❌', cancelled: '⏹️',
};

function profileColor(name: string) { return PROFILE_COLORS[name] || '#7d8590'; }
function formatDate(ts: string) {
  return new Date(ts).toLocaleDateString('vi-VN', { day: '2-digit', month: '2-digit', year: 'numeric' });
}
function formatTime(ts: string) {
  return new Date(ts).toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
}

export default function SessionHistory() {
  const [runs, setRuns]               = useState<AgentRun[]>([]);
  const [total, setTotal]             = useState(0);
  const [page, setPage]               = useState(1);
  const [loading, setLoading]         = useState(true);

  const [selectedRun, setSelectedRun] = useState<AgentRun | null>(null);
  const [expandedStep, setExpandedStep] = useState<number | null>(null);

  const [searchInput, setSearchInput] = useState('');
  const [search, setSearch]           = useState('');
  const [profileFilter, setProfileFilter] = useState('all');
  const [profileList, setProfileList] = useState<string[]>([]);

  const searchTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const isFirstMount = useRef(true);
  const prevPage = useRef(1);
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  /* ─── fetch runs ─── */
  const fetchRuns = useCallback(async (pg: number, prof: string, srch: string) => {
    setLoading(true);
    try {
      const params = new URLSearchParams({ page: String(pg), limit: String(PAGE_SIZE) });
      if (prof && prof !== 'all') params.set('profile', prof);
      if (srch.trim()) params.set('search', srch.trim());

      const res  = await fetch(getApiUrl(`/agent-runs?${params}`));
      const data: RunsResponse = await res.json();
      setRuns(data.runs || []);
      setTotal(data.total ?? 0);

      if (pg === 1 && !prof && !srch) {
        const allRes  = await fetch(getApiUrl('/agent-runs?page=1&limit=200'));
        const allData: RunsResponse = await allRes.json();
        const names = Array.from(new Set((allData.runs || []).map(r => r.profile_name))).filter(
          (name): name is string => Boolean(name) && !name.toLowerCase().startsWith('test_') && !name.toLowerCase().startsWith('test-') && !name.toLowerCase().includes('test_agent')
        );
        setProfileList(names);
      }

      if (!selectedRun && data.runs.length > 0) setSelectedRun(data.runs[0]);
    } catch (e) {
      console.error('Failed to fetch agent runs', e);
    } finally {
      setLoading(false);
    }
  }, [selectedRun]);

  useEffect(() => { fetchRuns(1, 'all', ''); }, []);

  useEffect(() => {
    if (isFirstMount.current) { isFirstMount.current = false; return; }
    setPage(1); prevPage.current = 1;
    fetchRuns(1, profileFilter, search);
  }, [profileFilter, search]);

  useEffect(() => {
    if (page === prevPage.current) return;
    prevPage.current = page;
    fetchRuns(page, profileFilter, search);
  }, [page]);

  const handleSearchChange = (val: string) => {
    setSearchInput(val);
    if (searchTimer.current) clearTimeout(searchTimer.current);
    searchTimer.current = setTimeout(() => setSearch(val), 400);
  };

  /* ─── render ─── */
  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', gap: '14px', overflow: 'hidden' }}>

      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexShrink: 0 }}>
        <div>
          <h1 style={{ fontSize: '1.4rem', fontWeight: 700, color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '10px' }}>
            <span>🗂️</span> History Archive
          </h1>
          <p style={{ color: 'var(--text-secondary)', marginTop: '4px', fontSize: '0.82rem' }}>
            Agent execution history — each prompt + tool call steps · <strong>{total}</strong> runs
          </p>
        </div>
        <button onClick={() => fetchRuns(page, profileFilter, search)}
          style={{ background: 'var(--panel-bg)', border: '1px solid var(--border-color)', borderRadius: '8px', padding: '6px 14px', color: 'var(--text-secondary)', cursor: 'pointer', fontSize: '0.8rem', display: 'flex', alignItems: 'center', gap: '6px' }}>
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-.68-4.5"/>
          </svg>
          Làm mới
        </button>
      </div>

      <div style={{ display: 'flex', flex: 1, gap: '14px', overflow: 'hidden', minHeight: 0 }}>

        {/* ── LEFT: Run list ── */}
        <div style={{ width: '310px', flexShrink: 0, display: 'flex', flexDirection: 'column', background: 'var(--panel-bg)', border: '1px solid var(--border-color)', borderRadius: '12px', overflow: 'hidden' }}>

          {/* Search + filters */}
          <div style={{ padding: '10px 12px', borderBottom: '1px solid var(--border-color)', display: 'flex', flexDirection: 'column', gap: '8px' }}>
            <div style={{ position: 'relative' }}>
              <svg style={{ position: 'absolute', left: '9px', top: '50%', transform: 'translateY(-50%)', opacity: 0.4 }} width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>
              </svg>
              <input type="text" placeholder="Tìm kiếm prompt / profile..." value={searchInput}
                onChange={e => handleSearchChange(e.target.value)}
                style={{ width: '100%', padding: '6px 28px', background: 'rgba(0,0,0,0.12)', border: '1px solid var(--border-color)', borderRadius: '7px', color: 'var(--text-primary)', fontSize: '0.8rem', outline: 'none', boxSizing: 'border-box' }}
              />
              {searchInput && (
                <button onClick={() => { setSearchInput(''); setSearch(''); }}
                  style={{ position: 'absolute', right: '8px', top: '50%', transform: 'translateY(-50%)', background: 'none', border: 'none', cursor: 'pointer', color: 'var(--text-secondary)', fontSize: '1rem', lineHeight: 1, padding: 0 }}>×</button>
              )}
            </div>
            <div style={{ display: 'flex', gap: '5px', flexWrap: 'wrap' }}>
              {['all', ...profileList].map(p => (
                <button key={p} onClick={() => setProfileFilter(p)} style={{
                  padding: '2px 9px', borderRadius: '20px', border: '1px solid',
                  borderColor: profileFilter === p ? profileColor(p) : 'var(--border-color)',
                  background:  profileFilter === p ? `${profileColor(p)}22` : 'transparent',
                  color:       profileFilter === p ? profileColor(p) : 'var(--text-secondary)',
                  fontSize: '0.72rem', cursor: 'pointer', fontWeight: profileFilter === p ? 600 : 400,
                }}>
                  {p === 'all' ? 'Tất cả' : p}
                </button>
              ))}
            </div>
          </div>

          {/* Run items */}
          <div style={{ flex: 1, overflowY: 'auto' }}>
            {loading ? (
              <div style={{ padding: '30px', textAlign: 'center', color: 'var(--text-secondary)', fontSize: '0.82rem', opacity: 0.6 }}>Đang tải...</div>
            ) : runs.length === 0 ? (
              <div style={{ padding: '24px', textAlign: 'center', color: 'var(--text-secondary)', fontSize: '0.82rem' }}>
                {total === 0
                  ? 'Chưa có lịch sử. Gửi prompt để bắt đầu ghi lại!'
                  : 'Không tìm thấy kết quả'}
              </div>
            ) : runs.map(run => (
              <div key={run.run_id} onClick={() => { setSelectedRun(run); setExpandedStep(null); }}
                style={{
                  padding: '10px 13px', borderBottom: '1px solid var(--border-color)', cursor: 'pointer',
                  background: selectedRun?.run_id === run.run_id ? 'rgba(88,166,255,0.08)' : 'transparent',
                  borderLeft: `3px solid ${selectedRun?.run_id === run.run_id ? 'var(--accent-color)' : 'transparent'}`,
                  transition: 'all 0.12s ease',
                }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '4px' }}>
                  <span style={{ fontSize: '0.66rem', fontWeight: 600, color: profileColor(run.profile_name), background: `${profileColor(run.profile_name)}18`, padding: '1px 7px', borderRadius: '10px', border: `1px solid ${profileColor(run.profile_name)}40` }}>
                    {run.profile_name}
                  </span>
                  <span style={{ fontSize: '0.66rem', color: 'var(--text-secondary)' }}>
                    {STATUS_ICONS[run.status]} {formatDate(run.created_at)}
                  </span>
                </div>
                <div style={{ fontSize: '0.8rem', color: 'var(--text-primary)', fontWeight: 500, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', marginBottom: '3px' }}>
                  {run.prompt}
                </div>
                <div style={{ fontSize: '0.68rem', color: 'var(--text-secondary)', display: 'flex', gap: '10px' }}>
                  <span>⚙️ {run.step_count} bước</span>
                  <span>⏱ {run.latency_ms}ms</span>
                  <span>⏰ {formatTime(run.created_at).slice(0, 5)}</span>
                </div>
              </div>
            ))}
          </div>

          {/* Pagination */}
          <div style={{ padding: '8px 12px', borderTop: '1px solid var(--border-color)', display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '6px', flexShrink: 0 }}>
            <button disabled={page <= 1} onClick={() => setPage(p => p - 1)}
              style={{ padding: '4px 10px', borderRadius: '6px', border: '1px solid var(--border-color)', background: page <= 1 ? 'transparent' : 'var(--panel-bg)', color: page <= 1 ? 'var(--border-color)' : 'var(--text-secondary)', cursor: page <= 1 ? 'not-allowed' : 'pointer', fontSize: '0.75rem' }}>
              ‹ Trước
            </button>
            <span style={{ fontSize: '0.72rem', color: 'var(--text-secondary)' }}>{page} / {totalPages}</span>
            <input type="number" min={1} max={totalPages} value={page}
              onChange={e => { const v = parseInt(e.target.value); if (v >= 1 && v <= totalPages) setPage(v); }}
              style={{ width: '44px', textAlign: 'center', padding: '3px 4px', borderRadius: '5px', border: '1px solid var(--border-color)', background: 'rgba(0,0,0,0.12)', color: 'var(--text-primary)', fontSize: '0.75rem', outline: 'none' }}
            />
            <button disabled={page >= totalPages} onClick={() => setPage(p => p + 1)}
              style={{ padding: '4px 10px', borderRadius: '6px', border: '1px solid var(--border-color)', background: page >= totalPages ? 'transparent' : 'var(--panel-bg)', color: page >= totalPages ? 'var(--border-color)' : 'var(--text-secondary)', cursor: page >= totalPages ? 'not-allowed' : 'pointer', fontSize: '0.75rem' }}>
              Sau ›
            </button>
          </div>
        </div>

        {/* ── RIGHT: Execution detail ── */}
        <div style={{ flex: 1, display: 'flex', flexDirection: 'column', background: 'var(--panel-bg)', border: '1px solid var(--border-color)', borderRadius: '12px', overflow: 'hidden', minWidth: 0 }}>
          {selectedRun ? (
            <>
              {/* Run header */}
              <div style={{ padding: '14px 20px', borderBottom: '1px solid var(--border-color)', flexShrink: 0 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '12px' }}>
                  <div style={{ minWidth: 0 }}>
                    <div style={{ fontSize: '0.92rem', fontWeight: 600, color: 'var(--text-primary)', marginBottom: '4px', lineHeight: 1.4 }}>
                      {selectedRun.prompt_full || selectedRun.prompt}
                    </div>
                    <div style={{ fontSize: '0.72rem', color: 'var(--text-secondary)' }}>
                      {formatDate(selectedRun.created_at)} {formatTime(selectedRun.created_at)}
                      {selectedRun.model && <> · <code style={{ opacity: 0.7, fontSize: '0.68rem' }}>{selectedRun.model}</code></>}
                    </div>
                  </div>
                  <div style={{ display: 'flex', gap: '7px', flexShrink: 0 }}>
                    <div style={{ background: `${STATUS_COLORS[selectedRun.status]}18`, border: `1px solid ${STATUS_COLORS[selectedRun.status]}40`, borderRadius: '7px', padding: '4px 10px', fontSize: '0.72rem', color: STATUS_COLORS[selectedRun.status], fontWeight: 600 }}>
                      {STATUS_ICONS[selectedRun.status]} {selectedRun.status}
                    </div>
                    <div style={{ background: 'rgba(0,0,0,0.12)', border: '1px solid var(--border-color)', borderRadius: '7px', padding: '4px 10px', fontSize: '0.72rem', color: 'var(--text-secondary)', textAlign: 'center' }}>
                      <div style={{ fontWeight: 700, color: 'var(--text-primary)' }}>{selectedRun.latency_ms}ms</div>
                      <div style={{ fontSize: '0.62rem' }}>latency</div>
                    </div>
                    <div style={{ background: 'rgba(0,0,0,0.12)', border: '1px solid var(--border-color)', borderRadius: '7px', padding: '4px 10px', fontSize: '0.72rem', color: 'var(--text-secondary)', textAlign: 'center' }}>
                      <div style={{ fontWeight: 700, color: 'var(--text-primary)' }}>{selectedRun.step_count}</div>
                      <div style={{ fontSize: '0.62rem' }}>bước</div>
                    </div>
                    <div style={{ background: `${profileColor(selectedRun.profile_name)}18`, border: `1px solid ${profileColor(selectedRun.profile_name)}40`, borderRadius: '7px', padding: '4px 12px', fontSize: '0.72rem', color: profileColor(selectedRun.profile_name), fontWeight: 600, display: 'flex', alignItems: 'center' }}>
                      {selectedRun.profile_name}
                    </div>
                  </div>
                </div>
              </div>

              {/* Execution trace */}
              <div style={{ flex: 1, overflowY: 'auto', padding: '16px 20px', display: 'flex', flexDirection: 'column', gap: '10px' }}>

                {/* Steps */}
                {selectedRun.steps.length > 0 && (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                    <div style={{ fontSize: '0.72rem', fontWeight: 700, color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: '2px' }}>
                      ⚙️ Các bước thực thi
                    </div>
                    {selectedRun.steps.map((step, idx) => (
                      <div key={idx} style={{ border: '1px solid var(--border-color)', borderRadius: '10px', overflow: 'hidden', background: 'rgba(0,0,0,0.06)' }}>
                        {/* Step header */}
                        <div
                          onClick={() => setExpandedStep(expandedStep === idx ? null : idx)}
                          style={{ padding: '10px 14px', display: 'flex', justifyContent: 'space-between', alignItems: 'center', cursor: 'pointer', background: expandedStep === idx ? 'rgba(88,166,255,0.06)' : 'transparent' }}
                        >
                          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                            <span style={{ fontSize: '0.7rem', fontWeight: 700, color: 'var(--accent-color)', background: 'rgba(88,166,255,0.12)', padding: '2px 8px', borderRadius: '20px', border: '1px solid rgba(88,166,255,0.25)' }}>
                              #{idx + 1}
                            </span>
                            <code style={{ fontSize: '0.82rem', color: '#d2a8ff', fontWeight: 600 }}>{step.tool}</code>
                          </div>
                          <span style={{ fontSize: '0.72rem', color: 'var(--text-secondary)', transition: 'transform 0.2s', display: 'inline-block', transform: expandedStep === idx ? 'rotate(90deg)' : 'rotate(0deg)' }}>▶</span>
                        </div>

                        {/* Step detail */}
                        {expandedStep === idx && (
                          <div style={{ padding: '12px 14px', borderTop: '1px solid var(--border-color)', display: 'flex', flexDirection: 'column', gap: '10px' }}>
                            <div>
                              <div style={{ fontSize: '0.68rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '4px', textTransform: 'uppercase' }}>📥 Input</div>
                              <pre style={{ margin: 0, padding: '8px 12px', background: 'rgba(0,0,0,0.2)', borderRadius: '6px', fontSize: '0.78rem', color: '#e6edf3', whiteSpace: 'pre-wrap', wordBreak: 'break-word', border: '1px solid var(--border-color)', maxHeight: '150px', overflow: 'auto' }}>
                                {step.input}
                              </pre>
                            </div>
                            <div>
                              <div style={{ fontSize: '0.68rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '4px', textTransform: 'uppercase' }}>📤 Output</div>
                              <pre style={{ margin: 0, padding: '8px 12px', background: 'rgba(0,0,0,0.2)', borderRadius: '6px', fontSize: '0.78rem', color: '#3fb950', whiteSpace: 'pre-wrap', wordBreak: 'break-word', border: '1px solid rgba(63,185,80,0.2)', maxHeight: '200px', overflow: 'auto' }}>
                                {step.output}
                              </pre>
                            </div>
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                )}

                {selectedRun.steps.length === 0 && (
                  <div style={{ padding: '16px', background: 'rgba(0,0,0,0.06)', border: '1px solid var(--border-color)', borderRadius: '10px', color: 'var(--text-secondary)', fontSize: '0.82rem', fontStyle: 'italic', textAlign: 'center' }}>
                    Không có tool call nào — Agent trả lời trực tiếp từ ngữ cảnh
                  </div>
                )}

                {/* Output */}
                <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                  <div style={{ fontSize: '0.72rem', fontWeight: 700, color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
                    💬 Kết quả
                  </div>
                  <div style={{ background: 'rgba(255,255,255,0.02)', border: '1px solid var(--border-color)', borderRadius: '10px', padding: '14px 16px' }}>
                    <div className="message" style={{ padding: 0, maxWidth: '100%', borderRadius: 0, background: 'transparent', border: 'none', fontSize: '0.85rem' }}>
                      <ReactMarkdown remarkPlugins={[remarkGfm]}>
                        {selectedRun.output_preview.replace(/<br\s*\/?>/gi, '\n\n')}
                      </ReactMarkdown>
                    </div>
                  </div>
                </div>

              </div>
            </>
          ) : (
            <div style={{ flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-secondary)', flexDirection: 'column', gap: '10px' }}>
              <div style={{ fontSize: '2rem', opacity: 0.25 }}>👈</div>
              <span style={{ fontSize: '0.85rem' }}>Chọn một lượt chạy để xem chi tiết</span>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
