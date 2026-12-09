'use client';

import React, { useState, useEffect } from 'react';
import {
  Users,
  X,
  Plus,
  Check,
  Bot,
  AlertCircle,
  Save,
  Loader2,
  CheckCircle2
} from 'lucide-react';
import { getApiUrl } from '../../utils/api';
import { QuickBotPromptCreator } from './QuickBotPromptCreator';

export interface BotItem {
  id: string;
  name: string;
  role_title: string;
  department?: string;
  avatar?: string;
  color?: string;
  one_job?: string;
  description?: string;
}

export const BOT_CANONICAL_ID_MAP: Record<string, string> = {
  'emp_lead_pm': 'lead_pm',
  'lead_pm': 'lead_pm',
  'alex': 'lead_pm',
  'emp_projects_manager_01': 'lead_pm',

  'emp_developer': 'senior_developer',
  'senior_developer': 'senior_developer',
  'david': 'senior_developer',
  'coder': 'senior_developer',

  'emp_tech_lead': 'tech_lead',
  'tech_lead': 'tech_lead',

  'emp_qa': 'qa_security_reviewer',
  'qa_security_reviewer': 'qa_security_reviewer',
  'sam': 'qa_security_reviewer',

  'emp_researcher': 'researcher',
  'researcher': 'researcher',
  'elena': 'researcher',

  'emp_sparring_partner': 'sparring_partner',
  'sparring_partner': 'sparring_partner',

  'emp_executive_assistant': 'executive_assistant',
  'executive_assistant': 'executive_assistant',

  'emp_funnel_auditor': 'funnel_auditor',
  'funnel_auditor': 'funnel_auditor',

  'emp_sales_specialist': 'sales_specialist',
  'sales_specialist': 'sales_specialist',

  'emp_accountant': 'accountant_bot',
  'accountant_bot': 'accountant_bot',
  'accountant': 'accountant_bot',
  'emp_accountant_reviewer': 'accountant_bot',

  'emp_content_writer': 'content_writer',
  'content_writer': 'content_writer',
  'emp_lead_author': 'content_writer',

  'emp_book_writer': 'book_writer',
  'book_writer': 'book_writer',
  'Book-Writer': 'book_writer',
  'emp-a0478e00': 'book_writer',
  'writing_bot': 'book_writer',

  'emp_seo_analyst': 'seo_analyst',
  'seo_analyst': 'seo_analyst',
};

export const normalizeBotId = (id: string): string => {
  return BOT_CANONICAL_ID_MAP[id] || id.replace(/^emp_/, '');
};

export const DEFAULT_SYSTEM_BOTS: BotItem[] = [
  { id: 'lead_pm', name: 'Product Lead', role_title: 'Lead Product & Project Manager', department: 'Product', avatar: '🧭', color: '#6366f1' },
  { id: 'senior_developer', name: 'Senior Fullstack Developer', role_title: 'Senior Fullstack Software Engineer', department: 'Engineering', avatar: '💻', color: '#38bdf8' },
  { id: 'tech_lead', name: 'Tech Lead / System Architect', role_title: 'Kiến trúc sư Trưởng Hệ thống', department: 'Architecture', avatar: '⚡', color: '#f59e0b' },
  { id: 'qa_security_reviewer', name: 'QA & Security Reviewer', role_title: 'QA Lead & Security Reviewer', department: 'QA', avatar: '🛡️', color: '#10b981' },
  { id: 'researcher', name: 'Senior Researcher', role_title: 'Tech & Market Researcher', department: 'Research', avatar: '🔍', color: '#06b6d4' },
  { id: 'sparring_partner', name: 'Sparring Partner (Devil\'s Advocate)', role_title: 'Phản biện Ý tưởng & Tìm Lỗ hổng', department: 'Strategy', avatar: '🥊', color: '#ef4444' },
  { id: 'executive_assistant', name: 'Executive Assistant', role_title: 'Trợ lý Điều hành & Tổng hợp Báo cáo', department: 'Operations', avatar: '📋', color: '#10b981' },
  { id: 'funnel_auditor', name: 'Product & Funnel Auditor', role_title: 'Kiểm toán Phễu & Trải nghiệm Người dùng', department: 'Product', avatar: '🔎', color: '#8b5cf6' },
  { id: 'sales_specialist', name: 'Sales Strategist', role_title: 'Chuyên viên Tăng trưởng & Bán hàng B2B', department: 'Sales', avatar: '📈', color: '#f59e0b' },
  { id: 'accountant_bot', name: 'Accountant AI', role_title: 'Kế toán Quản trị & Đối soát Tài chính', department: 'Finance', avatar: '📊', color: '#f97316' },
  { id: 'content_writer', name: 'Creative Copywriter & Author', role_title: 'Sáng tạo Nội dung & Tác giả Xuất bản', department: 'Content', avatar: '✍️', color: '#ec4899' },
  { id: 'book_writer', name: 'Book-Writer', role_title: 'Tác giả & Biên soạn Sách Chuyên nghiệp', department: 'Content', avatar: '📖', color: '#7c3aed' },
  { id: 'seo_analyst', name: 'SEO & Growth Analyst', role_title: 'Chuyên gia Tối ưu Tìm kiếm & Tăng trưởng', department: 'Marketing', avatar: '🎯', color: '#8b5cf6' },
];

interface EditCrewModalProps {
  isOpen: boolean;
  onClose: () => void;
  crew: any;
  crewMembers: any[];
  onCrewRenamed: (crewId: string, newName: string) => Promise<void>;
  onAddMember: (botId: string, botLabel: string) => Promise<void>;
  onRemoveMember: (memberId: string, employeeId: string) => Promise<void>;
  onRefreshMembers?: () => Promise<void>;
}

export default function EditCrewModal({
  isOpen,
  onClose,
  crew,
  crewMembers,
  onCrewRenamed,
  onAddMember,
  onRemoveMember,
  onRefreshMembers,
}: EditCrewModalProps) {
  const [crewName, setCrewName] = useState('');
  const [isRenaming, setIsRenaming] = useState(false);
  const [nameSaved, setNameSaved] = useState(false);
  const [availableBots, setAvailableBots] = useState<BotItem[]>(DEFAULT_SYSTEM_BOTS);
  const [selectedSpecialists, setSelectedSpecialists] = useState<string[]>([]);
  const [actionLoadingMap, setActionLoadingMap] = useState<Record<string, boolean>>({});

  // Quick Bot Creator state
  const [isCreatingBot, setIsCreatingBot] = useState<boolean>(false);
  const [newBotName, setNewBotName] = useState<string>('');
  const [newBotRole, setNewBotRole] = useState<string>('');
  const [newBotDept, setNewBotDept] = useState<string>('Engineering');
  const [newBotAvatar, setNewBotAvatar] = useState<string>('🤖');
  const [creatingBotLoading, setCreatingBotLoading] = useState<boolean>(false);

  // Initialize crew name and selected specialists
  useEffect(() => {
    if (crew) {
      setCrewName(crew.name || '');
    }
  }, [crew]);

  // Sync selected specialists with crew members
  useEffect(() => {
    if (crewMembers && crewMembers.length > 0) {
      const ids = crewMembers.map((m: any) => m.employee_id || m.bot_template_id || m.id);
      setSelectedSpecialists(ids);
    } else if (crew?.id === 'crew_default' || crew?.domain_type === 'SOFTWARE_ENGINEERING') {
      // Core Architecture defaults to Senior Developer and QA & Security
      setSelectedSpecialists(['senior_developer', 'qa_security_reviewer']);
    } else {
      setSelectedSpecialists([]);
    }
  }, [crewMembers, crew]);

  // Fetch real registered AI employees from backend to augment system bots
  useEffect(() => {
    let isMounted = true;
    async function fetchRealBots() {
      try {
        const res = await fetch(getApiUrl('/employees'));
        if (res.ok) {
          const data = await res.json();
          const emps = data.employees || [];
          const aiBots: BotItem[] = emps
            .filter((e: any) => !e.is_human && e.id !== 'emp_human')
            .map((e: any) => {
              const canonId = normalizeBotId(e.id);
              return {
                id: canonId,
                name: e.name,
                role_title: e.role_title || e.department || 'Tác tử Chuyên môn',
                department: e.department || 'General',
                avatar: e.avatar || '🤖',
                color: '#818cf8'
              };
            });
          if (isMounted && aiBots.length > 0) {
            const map = new Map<string, BotItem>();
            for (const b of DEFAULT_SYSTEM_BOTS) {
              map.set(normalizeBotId(b.id), b);
            }
            for (const b of aiBots) {
              const k = normalizeBotId(b.id);
              const existing = map.get(k);
              map.set(k, {
                ...existing,
                ...b,
                id: k,
                color: existing?.color || b.color || '#818cf8'
              });
            }
            setAvailableBots(Array.from(map.values()));
          }
        }
      } catch (err) {
        // use default fallback
      }
    }
    fetchRealBots();
    return () => { isMounted = false; };
  }, []);

  if (!isOpen || !crew) return null;

  const handleSaveName = async () => {
    const trimmed = crewName.trim();
    if (!trimmed || trimmed === crew.name) return;
    setIsRenaming(true);
    try {
      await onCrewRenamed(crew.id, trimmed);
      setNameSaved(true);
      setTimeout(() => setNameSaved(false), 2200);
    } finally {
      setIsRenaming(false);
    }
  };

  const isBotSelected = (botId: string) => {
    const target = normalizeBotId(botId);
    return selectedSpecialists.some((id) => normalizeBotId(id) === target);
  };

  const toggleSpecialist = async (bot: BotItem) => {
    if (actionLoadingMap[bot.id]) return;
    const isCurrentlyChecked = isBotSelected(bot.id);
    const target = normalizeBotId(bot.id);

    // Optimistic UI state update
    setSelectedSpecialists(prev =>
      isCurrentlyChecked
        ? prev.filter(id => normalizeBotId(id) !== target)
        : [...prev, target]
    );

    setActionLoadingMap(prev => ({ ...prev, [bot.id]: true }));

    try {
      if (isCurrentlyChecked) {
        // Find existing crew member to remove
        const existing = crewMembers.find((m: any) => {
          const mId = normalizeBotId(m.employee_id || m.bot_template_id || m.id || '');
          return mId === target;
        });
        const memberIdToRemove = existing ? existing.id : bot.id;
        await onRemoveMember(memberIdToRemove, bot.id);
      } else {
        await onAddMember(bot.id, bot.name);
      }
      if (onRefreshMembers) {
        await onRefreshMembers();
      }
    } catch (err) {
      console.error('Failed to toggle specialist bot:', err);
      // Revert optimistic update on failure
      setSelectedSpecialists(prev =>
        isCurrentlyChecked
          ? [...prev, target]
          : prev.filter(id => normalizeBotId(id) !== target)
      );
    } finally {
      setActionLoadingMap(prev => ({ ...prev, [bot.id]: false }));
    }
  };

  const handleCreateNewBot = async () => {
    if (!newBotName.trim() || !newBotRole.trim()) return;
    setCreatingBotLoading(true);
    const botId = `emp_${newBotName.toLowerCase().replace(/[^a-z0-9]/g, '_').slice(0, 15)}_${Date.now().toString(36).slice(-4)}`;
    try {
      const res = await fetch(getApiUrl('/employees'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          id: botId,
          name: newBotName.trim(),
          role_title: newBotRole.trim(),
          department: newBotDept,
          avatar: newBotAvatar,
          is_human: false,
          soul_markdown: `Bạn là Tác tử AI chuyên trách ${newBotRole.trim()} trong đội ngũ.`,
          model: 'deepseek/deepseek-v4-flash'
        })
      });
      if (res.ok) {
        const createdBot: BotItem = {
          id: botId,
          name: newBotName.trim(),
          role_title: newBotRole.trim(),
          department: newBotDept,
          avatar: newBotAvatar,
          color: '#818cf8'
        };
        setAvailableBots(prev => [createdBot, ...prev]);
        setSelectedSpecialists(prev => [...prev, botId]);
        await onAddMember(botId, newBotName.trim());
        if (onRefreshMembers) {
          await onRefreshMembers();
        }
        setIsCreatingBot(false);
        setNewBotName('');
        setNewBotRole('');
      }
    } catch (err) {
      console.error('Failed to create custom bot in EditCrewModal:', err);
    } finally {
      setCreatingBotLoading(false);
    }
  };

  const getChiefName = (id?: string) => {
    if (!id || id === 'emp_projects_manager_01') return 'Chief of Staff';
    if (id === 'emp_cfo_bot' || id === 'cfo') return 'CFO Bot';
    return id.replace(/^emp_/, '').replace(/_\d+$/, '').replace(/_/g, ' ');
  };

  return (
    <div
      style={{
        position: 'fixed',
        inset: 0,
        zIndex: 10000,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        background: 'rgba(0, 0, 0, 0.65)',
        backdropFilter: 'blur(8px)',
        padding: '20px'
      }}
      onClick={onClose}
    >
      <div
        style={{
          width: '100%',
          maxWidth: '680px',
          maxHeight: '90vh',
          background: 'var(--panel-bg)',
          border: '1px solid var(--border-color)',
          borderRadius: '18px',
          boxShadow: '0 25px 60px rgba(0, 0, 0, 0.45), 0 0 0 1px rgba(255, 255, 255, 0.05)',
          display: 'flex',
          flexDirection: 'column',
          overflow: 'hidden',
          animation: 'modalFadeIn 0.2s cubic-bezier(0.16, 1, 0.3, 1)'
        }}
        onClick={(e) => e.stopPropagation()}
      >
        {/* Modal Header */}
        <div
          style={{
            padding: '18px 24px',
            borderBottom: '1px solid var(--border-color)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            background: 'linear-gradient(135deg, rgba(99, 102, 241, 0.08), rgba(139, 92, 246, 0.04))'
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <div
              style={{
                width: '36px',
                height: '36px',
                borderRadius: '10px',
                background: 'linear-gradient(135deg, #6366f1, #8b5cf6)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                color: '#fff',
                boxShadow: '0 4px 14px rgba(99, 102, 241, 0.35)'
              }}
            >
              <Users size={20} />
            </div>
            <div>
              <div style={{ fontSize: '1.05rem', fontWeight: 800, color: 'var(--text-primary)' }}>
                Chỉnh Sửa Đội Ngũ
              </div>
              <div style={{ fontSize: '0.76rem', color: 'var(--text-secondary)' }}>
                Thay đổi tên gọi và cấu hình thành phần tác tử (agents) trực chiến
              </div>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            style={{
              background: 'transparent',
              border: 'none',
              color: 'var(--text-secondary)',
              cursor: 'pointer',
              padding: '6px',
              borderRadius: '8px',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              transition: 'background 0.15s ease'
            }}
            onMouseEnter={(e) => (e.currentTarget.style.background = 'rgba(255, 255, 255, 0.08)')}
            onMouseLeave={(e) => (e.currentTarget.style.background = 'transparent')}
          >
            <X size={18} />
          </button>
        </div>

        {/* Modal Body */}
        <div
          style={{
            padding: '24px',
            overflowY: 'auto',
            display: 'flex',
            flexDirection: 'column',
            gap: '20px'
          }}
        >
          {/* Section 1: Crew Name */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
            <label
              style={{
                fontSize: '0.78rem',
                fontWeight: 700,
                color: 'var(--text-secondary)',
                textTransform: 'uppercase',
                letterSpacing: '0.04em'
              }}
            >
              Tên Đội Ngũ
            </label>
            <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
              <input
                type="text"
                value={crewName}
                onChange={(e) => setCrewName(e.target.value)}
                placeholder="Nhập tên đội ngũ..."
                style={{
                  flex: 1,
                  padding: '10px 14px',
                  borderRadius: '10px',
                  border: '1px solid var(--border-color)',
                  background: 'var(--bg-color)',
                  color: 'var(--text-primary)',
                  fontSize: '0.92rem',
                  fontWeight: 600,
                  outline: 'none',
                  transition: 'border-color 0.15s ease'
                }}
                onFocus={(e) => (e.currentTarget.style.borderColor = 'var(--accent-color)')}
                onBlur={(e) => (e.currentTarget.style.borderColor = 'var(--border-color)')}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') {
                    e.preventDefault();
                    handleSaveName();
                  }
                }}
              />
              <button
                type="button"
                onClick={handleSaveName}
                disabled={isRenaming || !crewName.trim() || crewName === crew.name}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                  padding: '10px 18px',
                  borderRadius: '10px',
                  border: 'none',
                  background: nameSaved ? '#10b981' : '#6366f1',
                  color: '#fff',
                  fontSize: '0.86rem',
                  fontWeight: 700,
                  cursor: isRenaming || !crewName.trim() || crewName === crew.name ? 'not-allowed' : 'pointer',
                  opacity: isRenaming || !crewName.trim() || crewName === crew.name ? 0.6 : 1,
                  transition: 'all 0.15s ease',
                  flexShrink: 0
                }}
              >
                {isRenaming ? (
                  <Loader2 size={15} className="tw-animate-spin" />
                ) : nameSaved ? (
                  <CheckCircle2 size={15} />
                ) : (
                  <Save size={15} />
                )}
                <span>{nameSaved ? 'Đã lưu' : 'Lưu tên'}</span>
              </button>
            </div>
          </div>

          {/* Section 2: Chief of Staff & Specialist Bots */}
          <div>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '10px' }}>
              <label
                style={{
                  margin: 0,
                  fontSize: '0.78rem',
                  fontWeight: 700,
                  color: 'var(--text-secondary)',
                  textTransform: 'uppercase',
                  letterSpacing: '0.04em'
                }}
              >
                3. Biên chế Đội ngũ Bots (AI Agents)
              </label>
              <button
                type="button"
                onClick={() => setIsCreatingBot(!isCreatingBot)}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '5px',
                  padding: '5px 12px',
                  borderRadius: '7px',
                  background: isCreatingBot ? 'rgba(239, 68, 68, 0.1)' : 'rgba(99, 102, 241, 0.12)',
                  border: isCreatingBot ? '1px solid rgba(239, 68, 68, 0.3)' : '1px solid rgba(99, 102, 241, 0.35)',
                  color: isCreatingBot ? '#ef4444' : '#818cf8',
                  fontSize: '0.76rem',
                  fontWeight: 700,
                  cursor: 'pointer',
                  transition: 'all 0.15s ease'
                }}
              >
                {isCreatingBot ? <X size={13} /> : <Plus size={13} />}
                <span>{isCreatingBot ? 'Đóng tạo Bot' : '+ Tạo Bot mới'}</span>
              </button>
            </div>

            {/* Inline Quick Bot Creator via Standardized Prompt (Matching Image 2) */}
            {isCreatingBot && (
              <QuickBotPromptCreator
                defaultDepartment={crew?.domain_type || 'Engineering'}
                onCancel={() => setIsCreatingBot(false)}
                onBotCreated={async (newBot) => {
                  setAvailableBots((prev) => [newBot, ...prev]);
                  await onAddMember(newBot.id, newBot.name);
                  setIsCreatingBot(false);
                }}
              />
            )}

            {/* Chief of Staff Card (Image 2 style) */}
            <div
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                padding: '12px 16px',
                borderRadius: '12px',
                background: 'linear-gradient(135deg, rgba(139, 92, 246, 0.1), rgba(99, 102, 241, 0.05))',
                border: '1px solid rgba(139, 92, 246, 0.3)',
                marginBottom: '14px'
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                <div
                  style={{
                    width: '34px',
                    height: '34px',
                    borderRadius: '8px',
                    background: 'linear-gradient(135deg, #8b5cf6, #6d28d9)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    color: '#fff',
                    fontSize: '0.8rem',
                    fontWeight: 800
                  }}
                >
                  CoS
                </div>
                <div>
                  <div style={{ fontSize: '0.88rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                    {getChiefName(crew.chief_of_staff_id)} — Chief of Staff
                  </div>
                  <div style={{ fontSize: '0.72rem', color: 'var(--text-secondary)' }}>
                    Trưởng ban điều phối • Tiếp nhận chỉ đạo, lập kế hoạch & giám sát A2A
                  </div>
                </div>
              </div>
              <span
                style={{
                  padding: '3px 10px',
                  borderRadius: '6px',
                  background: 'rgba(139, 92, 246, 0.2)',
                  color: '#a78bfa',
                  fontSize: '0.7rem',
                  fontWeight: 700
                }}
              >
                LEADER
              </span>
            </div>

            {/* Specialist Bots Selection Header */}
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '8px' }}>
              <span style={{ fontSize: '0.76rem', color: 'var(--text-secondary)', fontWeight: 600 }}>
                Chọn các Bot chuyên môn tham gia đội ngũ ({selectedSpecialists.length} đã chọn):
              </span>
            </div>

            {/* 2-Column Grid of Bots with Checkboxes (Image 2 style) */}
            <div
              style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(2, 1fr)',
                gap: '8px',
                maxHeight: '260px',
                overflowY: 'auto',
                paddingRight: '2px'
              }}
            >
              {availableBots.map((bot) => {
                const isChecked = isBotSelected(bot.id);
                const isLoading = actionLoadingMap[bot.id];

                return (
                  <button
                    key={bot.id}
                    type="button"
                    onClick={() => toggleSpecialist(bot)}
                    disabled={isLoading}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: '10px',
                      padding: '8px 12px',
                      borderRadius: '8px',
                      background: isChecked ? 'rgba(99, 102, 241, 0.1)' : 'var(--bg-color)',
                      border: isChecked ? '1px solid rgba(99, 102, 241, 0.45)' : '1px solid var(--border-color)',
                      color: isChecked ? '#818cf8' : 'var(--text-primary)',
                      cursor: isLoading ? 'wait' : 'pointer',
                      textAlign: 'left',
                      transition: 'all 0.12s ease',
                      opacity: isLoading ? 0.6 : 1
                    }}
                  >
                    {/* Checkbox */}
                    <div
                      style={{
                        width: '16px',
                        height: '16px',
                        borderRadius: '4px',
                        border: isChecked ? 'none' : '1px solid var(--border-color)',
                        background: isChecked ? '#6366f1' : 'transparent',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        color: '#fff',
                        fontSize: '10px',
                        flexShrink: 0
                      }}
                    >
                      {isChecked && <Check size={11} />}
                    </div>

                    {/* Emoji Avatar */}
                    <div style={{ fontSize: '16px', flexShrink: 0 }}>
                      {bot.avatar || '🤖'}
                    </div>

                    {/* Bot Name & Subtitle */}
                    <div style={{ flex: 1, minWidth: 0 }}>
                      <div
                        style={{
                          fontSize: '0.8rem',
                          fontWeight: isChecked ? 700 : 500,
                          whiteSpace: 'nowrap',
                          overflow: 'hidden',
                          textOverflow: 'ellipsis'
                        }}
                      >
                        {bot.name}
                      </div>
                      <div
                        style={{
                          fontSize: '0.68rem',
                          color: 'var(--text-secondary)',
                          whiteSpace: 'nowrap',
                          overflow: 'hidden',
                          textOverflow: 'ellipsis'
                        }}
                      >
                        {bot.role_title}
                      </div>
                    </div>

                    {/* Department Badge */}
                    {bot.department && (
                      <span
                        style={{
                          fontSize: '0.62rem',
                          padding: '1px 6px',
                          borderRadius: '4px',
                          background: 'rgba(255, 255, 255, 0.05)',
                          color: 'var(--text-secondary)',
                          border: '1px solid var(--border-color)',
                          flexShrink: 0
                        }}
                      >
                        {bot.department}
                      </span>
                    )}
                  </button>
                );
              })}
            </div>
          </div>
        </div>

        {/* Modal Footer */}
        <div
          style={{
            padding: '14px 24px',
            borderTop: '1px solid var(--border-color)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'flex-end',
            background: 'var(--header-bg)',
            gap: '10px'
          }}
        >
          <button
            type="button"
            onClick={onClose}
            style={{
              padding: '8px 20px',
              borderRadius: '8px',
              border: '1px solid var(--border-color)',
              background: 'var(--panel-bg)',
              color: 'var(--text-primary)',
              fontSize: '0.86rem',
              fontWeight: 600,
              cursor: 'pointer'
            }}
          >
            Đóng
          </button>
        </div>
      </div>
    </div>
  );
}
