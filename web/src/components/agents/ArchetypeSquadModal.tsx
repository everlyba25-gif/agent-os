'use client';

import React, { useState, useEffect, useMemo } from 'react';
import {
  X,
  Sparkles,
  CheckCircle2,
  PlusCircle,
  Briefcase,
  Users,
  Layers,
  ArrowRight,
  ShieldCheck,
  Loader2,
  Zap
} from 'lucide-react';
import { getApiUrl } from '@/utils/api';
import { clearWorkforceCache } from '@/utils/workforce-api';

export interface SquadBotTemplate {
  id: string;
  name: string;
  avatar: string;
  role_title: string;
  department: string;
  tagline: string;
}

export interface ArchetypeSquad {
  id: string;
  name: string;
  icon: string;
  color: string;
  tagline: string;
  description: string;
  squad_bot_ids: string[];
  squad_templates: SquadBotTemplate[];
}

interface ArchetypeSquadModalProps {
  isOpen: boolean;
  onClose: () => void;
  currentEmployees: any[];
  onSquadHired: (result: any) => void;
}

const DEPT_BADGES: Record<string, { bg: string; text: string; border: string }> = {
  Management: { bg: 'rgba(99, 102, 241, 0.12)', text: '#818cf8', border: 'rgba(99, 102, 241, 0.25)' },
  Research: { bg: 'rgba(139, 92, 246, 0.12)', text: '#a78bfa', border: 'rgba(139, 92, 246, 0.25)' },
  Content: { bg: 'rgba(16, 185, 129, 0.12)', text: '#34d399', border: 'rgba(16, 185, 129, 0.25)' },
  Sales: { bg: 'rgba(234, 88, 12, 0.12)', text: '#fb923c', border: 'rgba(234, 88, 12, 0.25)' },
  Engineering: { bg: 'rgba(59, 130, 246, 0.12)', text: '#60a5fa', border: 'rgba(59, 130, 246, 0.25)' },
  Design: { bg: 'rgba(236, 72, 153, 0.12)', text: '#f472b6', border: 'rgba(236, 72, 153, 0.25)' },
  People: { bg: 'rgba(20, 184, 166, 0.12)', text: '#2dd4bf', border: 'rgba(20, 184, 166, 0.25)' },
  Finance: { bg: 'rgba(245, 158, 11, 0.12)', text: '#fbbf24', border: 'rgba(245, 158, 11, 0.25)' },
  Operations: { bg: 'rgba(14, 165, 233, 0.12)', text: '#38bdf8', border: 'rgba(14, 165, 233, 0.25)' },
  Product: { bg: 'rgba(245, 158, 11, 0.12)', text: '#fbbf24', border: 'rgba(245, 158, 11, 0.25)' },
  Legal: { bg: 'rgba(239, 68, 68, 0.12)', text: '#f87171', border: 'rgba(239, 68, 68, 0.25)' },
  Support: { bg: 'rgba(16, 185, 129, 0.12)', text: '#34d399', border: 'rgba(16, 185, 129, 0.25)' },
};

export default function ArchetypeSquadModal({
  isOpen,
  onClose,
  currentEmployees = [],
  onSquadHired
}: ArchetypeSquadModalProps) {
  const [archetypes, setArchetypes] = useState<ArchetypeSquad[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [activatingId, setActivatingId] = useState<string | null>(null);
  const [toastMessage, setToastMessage] = useState<{ text: string; type: 'success' | 'error' } | null>(null);

  useEffect(() => {
    if (!isOpen) return;
    fetchArchetypes();
  }, [isOpen]);

  const fetchArchetypes = async () => {
    setLoading(true);
    try {
      const res = await fetch(getApiUrl('/api/v1/employees/archetypes'));
      if (res.ok) {
        const data = await res.json();
        setArchetypes(data.archetypes || []);
      }
    } catch (e) {
      console.error('Failed to fetch archetypes:', e);
    } finally {
      setLoading(false);
    }
  };

  const isBotAlreadyHired = (bot: SquadBotTemplate) => {
    return currentEmployees.some((emp: any) => {
      const empId = emp.id || '';
      const empName = (emp.name || '').trim().toLowerCase();
      const botName = (bot.name || '').trim().toLowerCase();
      return (
        empId.startsWith(`emp_${bot.id}`) ||
        empId.includes(`_${bot.id}_`) ||
        empName === botName
      );
    });
  };

  const handleActivateSquad = async (squad: ArchetypeSquad) => {
    setActivatingId(squad.id);
    setToastMessage(null);
    try {
      const res = await fetch(getApiUrl(`/api/v1/employees/archetypes/${squad.id}/instantiate-squad`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
      });

      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || 'Không thể kích hoạt squad.');
      }

      const data = await res.json();
      clearWorkforceCache();

      setToastMessage({
        text: `🎉 Kích hoạt thành công ${squad.name}! Đã tuyển mới ${data.created_count} bot, giữ nguyên ${data.skipped_count} bot có sẵn.`,
        type: 'success',
      });

      if (onSquadHired) {
        onSquadHired(data);
      }
    } catch (err: any) {
      setToastMessage({
        text: err.message || 'Lỗi khi kích hoạt Squad.',
        type: 'error',
      });
    } finally {
      setActivatingId(null);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 sm:p-6 bg-black/80 backdrop-blur-md animate-fade-in">
      <div className="relative w-full max-w-5xl max-h-[92vh] flex flex-col rounded-2xl border border-white/10 bg-[#0f1117] text-white shadow-2xl overflow-hidden">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-white/10 bg-white/[0.02]">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-indigo-500/20 to-blue-500/20 border border-indigo-500/30 flex items-center justify-center text-xl shadow-inner">
              🏢
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-lg font-bold tracking-tight text-white">
                  Gói Đội Ngũ Theo Mô Hình Doanh Nghiệp (1-Click Squad Setup)
                </h2>
                <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
                  Turnkey Workforce
                </span>
              </div>
              <p className="text-xs text-slate-400">
                Khởi tạo ngay bộ khung tác nhân AI chuyên nghiệp, tự động kết nối luồng phối hợp tối ưu nhất cho từng mô hình công ty.
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-2 rounded-lg text-slate-400 hover:text-white hover:bg-white/10 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Toast Feedback */}
        {toastMessage && (
          <div
            className={`mx-6 mt-4 p-3 rounded-xl border text-sm flex items-center justify-between ${
              toastMessage.type === 'success'
                ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-300'
                : 'bg-rose-500/10 border-rose-500/30 text-rose-300'
            }`}
          >
            <span>{toastMessage.text}</span>
            <button
              onClick={() => setToastMessage(null)}
              className="text-xs opacity-75 hover:opacity-100 ml-3"
            >
              ✕
            </button>
          </div>
        )}

        {/* Content Body */}
        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {loading ? (
            <div className="flex flex-col items-center justify-center py-20 text-slate-400">
              <Loader2 className="w-8 h-8 animate-spin text-indigo-400 mb-3" />
              <p className="text-sm">Đang tải danh mục 5 Mô hình Doanh nghiệp chuẩn...</p>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
              {archetypes.map((squad) => {
                const totalBots = squad.squad_templates.length;
                const hiredBots = squad.squad_templates.filter(isBotAlreadyHired);
                const missingBotsCount = totalBots - hiredBots.length;
                const isFullyHired = missingBotsCount === 0;
                const isActivating = activatingId === squad.id;

                return (
                  <div
                    key={squad.id}
                    className="flex flex-col rounded-xl border border-white/10 bg-white/[0.03] hover:border-white/20 transition-all p-5 shadow-lg relative overflow-hidden group"
                  >
                    {/* Top colored accent line */}
                    <div
                      className="absolute top-0 left-0 right-0 h-1"
                      style={{ backgroundColor: squad.color }}
                    />

                    {/* Card Header */}
                    <div className="flex items-start justify-between gap-3 mb-3">
                      <div className="flex items-center gap-3">
                        <span className="text-3xl p-2 rounded-xl bg-white/5 border border-white/10">
                          {squad.icon}
                        </span>
                        <div>
                          <h3 className="text-base font-bold text-white group-hover:text-indigo-300 transition-colors">
                            {squad.name}
                          </h3>
                          <p className="text-xs text-slate-400 line-clamp-1">{squad.tagline}</p>
                        </div>
                      </div>
                      <div className="text-right flex-shrink-0">
                        <span
                          className={`text-xs px-2.5 py-1 rounded-full font-medium border ${
                            isFullyHired
                              ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30'
                              : 'bg-white/5 text-slate-300 border-white/10'
                          }`}
                        >
                          {hiredBots.length}/{totalBots} Đã có
                        </span>
                      </div>
                    </div>

                    {/* Description */}
                    <p className="text-xs text-slate-300 mb-4 bg-white/[0.02] p-2.5 rounded-lg border border-white/5">
                      {squad.description}
                    </p>

                    {/* Squad Members List */}
                    <div className="flex-1 space-y-2 mb-4">
                      <div className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider flex items-center gap-1.5">
                        <Users className="w-3.5 h-3.5" />
                        <span>Thành viên trong Squad ({totalBots} bots)</span>
                      </div>
                      <div className="space-y-1.5">
                        {squad.squad_templates.map((bot) => {
                          const alreadyHired = isBotAlreadyHired(bot);
                          const deptStyle = DEPT_BADGES[bot.department] || {
                            bg: 'rgba(255,255,255,0.05)',
                            text: '#94a3b8',
                            border: 'rgba(255,255,255,0.1)',
                          };

                          return (
                            <div
                              key={bot.id}
                              className={`flex items-center justify-between p-2 rounded-lg border text-xs transition-colors ${
                                alreadyHired
                                  ? 'bg-emerald-500/[0.03] border-emerald-500/20 text-slate-300'
                                  : 'bg-black/20 border-white/5 text-slate-300 hover:border-white/15'
                              }`}
                            >
                              <div className="flex items-center gap-2 min-w-0">
                                <span className="text-base flex-shrink-0">{bot.avatar}</span>
                                <div className="min-w-0">
                                  <div className="font-medium text-white truncate flex items-center gap-1.5">
                                    <span>{bot.name}</span>
                                    <span
                                      className="text-[9px] px-1.5 py-0.2 rounded font-medium border"
                                      style={{
                                        backgroundColor: deptStyle.bg,
                                        color: deptStyle.text,
                                        borderColor: deptStyle.border,
                                      }}
                                    >
                                      {bot.department}
                                    </span>
                                  </div>
                                  <div className="text-[10px] text-slate-400 truncate">
                                    {bot.role_title}
                                  </div>
                                </div>
                              </div>

                              <div className="flex-shrink-0 ml-2">
                                {alreadyHired ? (
                                  <span className="flex items-center gap-1 text-[10px] text-emerald-400 font-medium">
                                    <CheckCircle2 className="w-3.5 h-3.5" />
                                    <span>Đã có</span>
                                  </span>
                                ) : (
                                  <span className="flex items-center gap-1 text-[10px] text-slate-400 font-medium">
                                    <PlusCircle className="w-3.5 h-3.5 text-indigo-400" />
                                    <span>Sẽ tuyển</span>
                                  </span>
                                )}
                              </div>
                            </div>
                          );
                        })}
                      </div>
                    </div>

                    {/* Bottom CTA Button */}
                    <div className="pt-2">
                      {isFullyHired ? (
                        <button
                          disabled
                          className="w-full py-2 px-3 rounded-lg text-xs font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 flex items-center justify-center gap-2 cursor-default"
                        >
                          <CheckCircle2 className="w-4 h-4" />
                          <span>Squad Đã Hoàn Chỉnh (Đã có đủ bot)</span>
                        </button>
                      ) : (
                        <button
                          onClick={() => handleActivateSquad(squad)}
                          disabled={isActivating}
                          className="w-full py-2.5 px-4 rounded-lg text-xs font-bold text-white transition-all shadow-md flex items-center justify-center gap-2 hover:opacity-95 active:scale-[0.99] disabled:opacity-50"
                          style={{
                            backgroundColor: squad.color,
                            boxShadow: `0 4px 14px 0 ${squad.color}40`,
                          }}
                        >
                          {isActivating ? (
                            <>
                              <Loader2 className="w-4 h-4 animate-spin" />
                              <span>Đang tuyển và kết nối Squad...</span>
                            </>
                          ) : (
                            <>
                              <Zap className="w-4 h-4" />
                              <span>
                                {hiredBots.length > 0
                                  ? `⚡ Tuyển bổ sung ${missingBotsCount} bot còn thiếu`
                                  : `⚡ Kích hoạt toàn bộ Squad (1-Click)`}
                              </span>
                            </>
                          )}
                        </button>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="flex items-center justify-between px-6 py-3 border-t border-white/10 bg-white/[0.01] text-xs text-slate-400">
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-emerald-400" />
            <span>Đảm bảo Idempotent: Tuyệt đối không trùng lặp bot cũ và giữ nguyên cài đặt đã có.</span>
          </div>
          <button
            onClick={onClose}
            className="px-4 py-1.5 rounded-lg text-xs font-medium bg-white/10 hover:bg-white/15 text-slate-300 transition-colors"
          >
            Đóng
          </button>
        </div>
      </div>
    </div>
  );
}
