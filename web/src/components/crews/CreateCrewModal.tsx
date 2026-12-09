'use client';

import React, { useState, useEffect } from 'react';
import { 
  Users, Sparkles, X, Check, Code, TrendingUp, 
  PieChart, Megaphone, Shield, Bot, AlertCircle, Plus, Sliders,
  Loader2, Trash2, Zap, FileText 
} from 'lucide-react';
import { getApiUrl } from '../../utils/api';
import { QuickBotPromptCreator } from './QuickBotPromptCreator';

interface CreateCrewModalProps {
  isOpen: boolean;
  onClose: () => void;
  onCrewCreated: (newCrew: any) => void;
}

interface SquadPreset {
  id: string;
  name: string;
  desc: string;
  icon: React.ReactNode;
  gradient: string;
  specialists: string[];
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

const SQUAD_PRESETS: SquadPreset[] = [
  {
    id: 'engineering',
    name: 'Software Engineering Squad',
    desc: 'Kiến trúc phần mềm, phát triển tính năng, sinh code diff và kiểm thử hồi quy.',
    icon: <Code size={18} />,
    gradient: 'linear-gradient(135deg, #6366f1, #38bdf8)',
    specialists: ['tech_lead', 'senior_developer', 'qa_security_reviewer']
  },
  {
    id: 'finance',
    name: 'Finance & Accounting Squad',
    desc: 'Kế toán quản trị, đối soát công nợ, lập dự toán ngân sách và thẩm định thuế.',
    icon: <PieChart size={18} />,
    gradient: 'linear-gradient(135deg, #10b981, #059669)',
    specialists: ['accountant_bot', 'sparring_partner']
  },
  {
    id: 'product',
    name: 'Product & UX Growth Squad',
    desc: 'Định hình sản phẩm, kiểm toán phễu người dùng và phân tích dữ liệu thị trường.',
    icon: <Users size={18} />,
    gradient: 'linear-gradient(135deg, #8b5cf6, #ec4899)',
    specialists: ['funnel_auditor', 'researcher']
  },
  {
    id: 'sales',
    name: 'B2B Sales & Marketing Squad',
    desc: 'Tìm kiếm khách hàng doanh nghiệp, phễu deals, SEO/AEO và chốt hợp đồng.',
    icon: <TrendingUp size={18} />,
    gradient: 'linear-gradient(135deg, #f59e0b, #d97706)',
    specialists: ['sales_specialist', 'seo_analyst']
  },
  {
    id: 'writing',
    name: 'Writing & Publishing Studio',
    desc: 'Studio viết sách, dàn ý 10 chương, soạn thảo bản thảo và biên tập văn phong.',
    icon: <Megaphone size={18} />,
    gradient: 'linear-gradient(135deg, #38bdf8, #6366f1)',
    specialists: ['content_writer', 'researcher']
  }
];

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

export interface SynthesizedBotCardData {
  id: string;
  name: string;
  role_title: string;
  department?: string;
  one_job?: string;
  description?: string;
  access?: string[];
  allowed_tools?: string[];
  approval_rule?: string;
  require_human_approval?: boolean;
  remember?: string | null;
  skill?: string | null;
  avatar?: string;
  soul_markdown?: string;
}

export interface SynthesizedCrewData {
  id?: string;
  name: string;
  description: string;
  domain_type?: string;
  display_name?: string;
  category?: string;
  chief_of_staff_id?: string;
}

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

export default function CreateCrewModal({ isOpen, onClose, onCrewCreated }: CreateCrewModalProps) {
  const [activeTab, setActiveTab] = useState<'presets_manual' | 'freeform_prompt'>('presets_manual');
  const [selectedPreset, setSelectedPreset] = useState<string>('engineering');
  const [name, setName] = useState<string>('Core Engineering Squad');
  const [description, setDescription] = useState<string>('Kiến trúc phần mềm, phát triển tính năng, sinh code diff và kiểm thử hồi quy.');
  const [chiefOfStaff, setChiefOfStaff] = useState<string>('emp_projects_manager_01');
  const [selectedSpecialists, setSelectedSpecialists] = useState<string[]>(['senior_developer', 'qa_security_reviewer']);
  const [availableBots, setAvailableBots] = useState<BotItem[]>(DEFAULT_SYSTEM_BOTS);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  // Quick Bot Creator state
  const [isCreatingBot, setIsCreatingBot] = useState<boolean>(false);
  const [newBotName, setNewBotName] = useState<string>('');
  const [newBotRole, setNewBotRole] = useState<string>('');
  const [newBotDept, setNewBotDept] = useState<string>('Engineering');
  const [newBotAvatar, setNewBotAvatar] = useState<string>('🤖');
  const [creatingBotLoading, setCreatingBotLoading] = useState<boolean>(false);

  // Tab 2: Freeform Prompt Synthesizer state
  const [freeformPrompt, setFreeformPrompt] = useState<string>('');
  const [isSynthesizing, setIsSynthesizing] = useState<boolean>(false);
  const [synthesizedCrew, setSynthesizedCrew] = useState<SynthesizedCrewData | null>(null);
  const [synthesizedBots, setSynthesizedBots] = useState<SynthesizedBotCardData[]>([]);
  const [synthError, setSynthError] = useState<string | null>(null);
  const [isLaunching, setIsLaunching] = useState<boolean>(false);

  const handleInsertBotTemplate = () => {
    const template = `Create a new Bot called "Bot Name".
Its one job: [Mô tả nhiệm vụ duy nhất bot phụ trách].

Description: [Phạm vi sở hữu và những việc tuyệt đối không đụng vào].

Access: read_file, write_file, web_search. Ask me to connect anything it doesn't have yet. Don't give it access to anything else.

Approval rule: always ask me before sending, buying, posting, deleting or submitting anything.

Remember: [Các nguyên tắc, sở thích, người liên quan hoặc ngoại lệ cần nhớ].

When it's created, run the job once with me watching. Then save the method as a skill called "bot_name_skill".
`;
    setFreeformPrompt(prev => prev ? `${prev}\n\n${template}` : template);
  };

  const handleInsertFullSquadTemplate = () => {
    const squadTemplate = `# Đội Ngũ Tăng Trưởng Doanh Số & Vận Hành Khách Hàng
Mục tiêu: Quản lý phễu khách hàng, chuẩn bị báo giá tự động và kiểm toán hợp đồng.

Create a new Bot called "Growth Specialist".
Its one job: Phân tích nguồn khách hàng tiềm năng và xếp hạng mức độ ưu tiên.
Description: Quản lý dữ liệu phễu; không tự ý gửi email marketing hàng loạt.
Access: web_search, read_file, write_file.
Approval rule: Luôn xin ý kiến trước khi gửi bất kỳ liên hệ nào ra bên ngoài.
Remember: Tập trung vào khách hàng phân khúc B2B tại Việt Nam.

Create a new Bot called "Contract Auditor".
Its one job: Soát lỗi điều khoản pháp lý và cảnh báo nghĩa vụ phạt trong hợp đồng.
Description: Đọc và phân tích file PDF hợp đồng; không chỉnh sửa file gốc.
Access: read_file, memory.
Approval rule: Báo cáo ngay mọi rủi ro tài chính trên 50 triệu VNĐ.
Remember: Áp dụng chuẩn luật thương mại hiện hành.
`;
    setFreeformPrompt(squadTemplate);
  };

  const handleClearPrompt = () => {
    setFreeformPrompt('');
    setSynthesizedCrew(null);
    setSynthesizedBots([]);
    setSynthError(null);
  };

  const handleSynthesize = async () => {
    if (!freeformPrompt.trim()) {
      setSynthError('Vui lòng nhập nội dung mô tả đội ngũ hoặc bot.');
      return;
    }
    setIsSynthesizing(true);
    setSynthError(null);
    try {
      const res = await fetch(getApiUrl('/api/v1/crews/synthesize-from-prompt'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt: freeformPrompt })
      });
      if (!res.ok) {
        const errData = await res.json();
        throw new Error(errData.detail || 'Không thể phân tích mô tả.');
      }
      const data = await res.json();
      setSynthesizedCrew(data.crew);
      setSynthesizedBots(data.bots || []);
    } catch (err: any) {
      setSynthError(err.message || 'Lỗi khi phân tích prompt.');
    } finally {
      setIsSynthesizing(false);
    }
  };

  const handleLaunchFromPrompt = async () => {
    if (!synthesizedCrew || !synthesizedCrew.name.trim()) {
      setSynthError('Vui lòng nhập tên Đội ngũ trước khi khởi tạo.');
      return;
    }
    setIsLaunching(true);
    setSynthError(null);
    try {
      // 1. Create each synthesized Bot via /employees
      const createdBotIds: string[] = [];
      for (const bot of synthesizedBots) {
        try {
          const empRes = await fetch(getApiUrl('/employees'), {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              id: bot.id,
              name: bot.name,
              role_title: bot.role_title,
              department: bot.department || 'Operations',
              avatar: bot.avatar || '🤖',
              is_human: false,
              soul_markdown: bot.soul_markdown,
              allowed_tools: bot.access || bot.allowed_tools || ['read_file', 'write_file', 'memory'],
              allowed_skills: bot.skill ? [bot.skill] : [],
              user_prefs: { remember: bot.remember },
              require_human_approval: true,
              model: 'deepseek/deepseek-v4-flash'
            })
          });
          if (empRes.ok) {
            createdBotIds.push(bot.id);
          }
        } catch (botErr) {
          console.warn(`Failed to save bot ${bot.name}:`, botErr);
        }
      }

      // 2. Create Crew record
      const crewRes = await fetch(getApiUrl('/api/v1/crews'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: synthesizedCrew.name.trim(),
          description: (synthesizedCrew.description || '').trim(),
          chief_of_staff_id: synthesizedCrew.chief_of_staff_id || 'emp_projects_manager_01',
          status: 'active',
          domain_type: synthesizedCrew.domain_type || 'GENERAL'
        })
      });
      if (!crewRes.ok) {
        const data = await crewRes.json();
        throw new Error(data.detail || 'Không thể tạo đội ngũ.');
      }
      const createdCrew = await crewRes.json();

      // 3. Link Bots to Crew as SPECIALIST members
      for (const botId of createdBotIds) {
        try {
          const memberRes = await fetch(getApiUrl(`/api/v1/crews/${createdCrew.id}/members`), {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              employee_id: botId,
              role_type: 'SPECIALIST',
              priority_order: 1
            })
          });
          if (!memberRes.ok) {
            console.warn(`Failed to add member ${botId} to crew:`, await memberRes.text());
          }
        } catch (memErr) {
          console.warn(`Failed to link bot ${botId} to crew:`, memErr);
        }
      }

      // 4. Create Initial Goal
      try {
        const goalRes = await fetch(getApiUrl(`/api/v1/crews/${createdCrew.id}/goals`), {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            title: `Mục Tiêu Điều Hành — ${createdCrew.name}`,
            description: (synthesizedCrew.description || '').trim() || `Mục tiêu khởi tạo cho ${createdCrew.name}`,
            priority: 'HIGH'
          })
        });
        if (!goalRes.ok) {
          console.warn('Failed to auto-create initial goal:', await goalRes.text());
        }
      } catch (gErr) {
        console.warn('Failed to auto-create initial goal:', gErr);
      }

      onCrewCreated(createdCrew);
      handleClearPrompt();
      onClose();
    } catch (err: any) {
      setSynthError(err.message || 'Lỗi khi khởi tạo Đội ngũ từ mô tả.');
    } finally {
      setIsLaunching(false);
    }
  };

  // Fetch registered bots from backend /employees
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
        // use fallback
      }
    }
    fetchRealBots();
    return () => { isMounted = false; };
  }, []);

  // Reset tab and error states on modal open
  useEffect(() => {
    if (isOpen) {
      setError(null);
      setSynthError(null);
      setActiveTab('presets_manual');
    }
  }, [isOpen]);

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
        setIsCreatingBot(false);
        setNewBotName('');
        setNewBotRole('');
      }
    } catch (err) {
      console.error('Failed to create custom bot:', err);
    } finally {
      setCreatingBotLoading(false);
    }
  };

  if (!isOpen) return null;

  const handleSelectPreset = (preset: SquadPreset) => {
    setSelectedPreset(preset.id);
    setName(preset.name);
    setDescription(preset.desc);
    setSelectedSpecialists(preset.specialists);
  };

  const toggleSpecialist = (id: string) => {
    const target = normalizeBotId(id);
    setSelectedSpecialists(prev => 
      prev.some(s => normalizeBotId(s) === target) 
        ? prev.filter(s => normalizeBotId(s) !== target) 
        : [...prev, target]
    );
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) {
      setError('Vui lòng nhập tên Đội ngũ.');
      return;
    }

    setLoading(true);
    setError(null);

    try {
      // 1. Create crew record
        const presetToDomain: Record<string, string> = {
          finance: 'FINANCE_ACCOUNTING',
          hr: 'HR_RECRUITMENT',
          sales: 'SALES_OUTBOUND',
          writing: 'WRITING_STUDIO',
          engineering: 'SOFTWARE_ENGINEERING',
        };
        const domainType = presetToDomain[selectedPreset] || 'SOFTWARE_ENGINEERING';

        const crewRes = await fetch(getApiUrl('/api/v1/crews'), {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            name: name.trim(),
            description: description.trim(),
            chief_of_staff_id: chiefOfStaff,
            status: 'active',
            domain_type: domainType
          })
        });

      if (!crewRes.ok) {
        const data = await crewRes.json();
        throw new Error(data.detail || 'Không thể tạo đội ngũ.');
      }

      const createdCrew = await crewRes.json();

      // 2. Add selected specialist bots to crew
      for (const botId of selectedSpecialists) {
        try {
          await fetch(getApiUrl(`/api/v1/crews/${createdCrew.id}/members`), {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              employee_id: botId,
              role_type: 'SPECIALIST',
              priority_order: 1
            })
          });
        } catch (memberErr) {
          console.warn(`Failed to add member ${botId} to crew:`, memberErr);
        }
      }

      // 3. Initialize default goal for the new crew
      try {
        await fetch(getApiUrl(`/api/v1/crews/${createdCrew.id}/goals`), {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            title: `General Operations — ${createdCrew.name}`,
            description: `Mục tiêu điều hành khởi tạo cho ${createdCrew.name}`,
            priority: 'HIGH'
          })
        });
      } catch (gErr) {
        console.warn('Failed to auto-create initial goal:', gErr);
      }

      onCrewCreated(createdCrew);
      handleClearPrompt();
      onClose();
    } catch (err: any) {
      setError(err.message || 'Lỗi khi khởi tạo Crew.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{
      position: 'fixed',
      inset: 0,
      zIndex: 200,
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      padding: '20px'
    }}>
      {/* Frosted Glass Backdrop */}
      <div 
        onClick={onClose}
        style={{
          position: 'absolute',
          inset: 0,
          background: 'rgba(0, 0, 0, 0.65)',
          backdropFilter: 'blur(8px)',
          WebkitBackdropFilter: 'blur(8px)'
        }}
      />

      {/* Modal Container */}
      <div style={{
        position: 'relative',
        width: 'min(96vw, 1260px)',
        height: 'min(92vh, 880px)',
        maxHeight: '94vh',
        background: 'var(--panel-bg)',
        border: '1px solid var(--border-color)',
        borderRadius: '18px',
        boxShadow: '0 25px 60px rgba(0, 0, 0, 0.45), 0 0 0 1px rgba(255, 255, 255, 0.05)',
        display: 'flex',
        flexDirection: 'column',
        overflow: 'hidden',
        animation: 'modalFadeIn 0.2s cubic-bezier(0.16, 1, 0.3, 1)'
      }}>
        {/* Header */}
        <div style={{
          padding: '18px 24px',
          borderBottom: '1px solid var(--border-color)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          background: 'linear-gradient(135deg, rgba(99, 102, 241, 0.08), rgba(139, 92, 246, 0.04))',
          flexShrink: 0
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <div style={{
              width: '38px',
              height: '38px',
              borderRadius: '10px',
              background: 'linear-gradient(135deg, #6366f1, #8b5cf6)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              color: '#fff',
              boxShadow: '0 4px 14px rgba(99, 102, 241, 0.35)'
            }}>
              <Users size={20} />
            </div>
            <div>
              <h3 style={{ margin: 0, fontSize: '1.1rem', fontWeight: 800, color: 'var(--text-primary)' }}>
                Tạo Đội Ngũ Mới
              </h3>
              <span style={{ fontSize: '0.76rem', color: 'var(--text-secondary)' }}>
                Thiết lập đội ngũ chuyên trách gồm Chief of Staff và các Bot chuyên môn
              </span>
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
              borderRadius: '8px'
            }}
          >
            <X size={18} />
          </button>
        </div>

        {/* Segmented Tab Bar */}
        <div style={{
          padding: '12px 24px',
          borderBottom: '1px solid var(--border-color)',
          background: 'var(--panel-bg)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexShrink: 0
        }}>
          <div style={{
            display: 'inline-flex',
            background: 'var(--bg-color)',
            padding: '4px',
            borderRadius: '10px',
            border: '1px solid var(--border-color)',
            gap: '4px'
          }}>
            <button
              type="button"
              onClick={() => setActiveTab('presets_manual')}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                padding: '7px 16px',
                borderRadius: '8px',
                border: 'none',
                background: activeTab === 'presets_manual' ? 'var(--panel-bg)' : 'transparent',
                color: activeTab === 'presets_manual' ? 'var(--text-primary)' : 'var(--text-secondary)',
                fontWeight: activeTab === 'presets_manual' ? 700 : 500,
                fontSize: '0.84rem',
                cursor: 'pointer',
                boxShadow: activeTab === 'presets_manual' ? '0 2px 8px rgba(0, 0, 0, 0.12)' : 'none',
                transition: 'all 0.15s ease'
              }}
            >
              <Sliders size={15} style={{ color: activeTab === 'presets_manual' ? 'var(--accent-color, #6366f1)' : 'inherit' }} />
              <span>Chọn Mẫu & Thủ Công</span>
            </button>
            <button
              type="button"
              onClick={() => setActiveTab('freeform_prompt')}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                padding: '7px 16px',
                borderRadius: '8px',
                border: 'none',
                background: activeTab === 'freeform_prompt' ? 'var(--panel-bg)' : 'transparent',
                color: activeTab === 'freeform_prompt' ? 'var(--text-primary)' : 'var(--text-secondary)',
                fontWeight: activeTab === 'freeform_prompt' ? 700 : 500,
                fontSize: '0.84rem',
                cursor: 'pointer',
                boxShadow: activeTab === 'freeform_prompt' ? '0 2px 8px rgba(0, 0, 0, 0.12)' : 'none',
                transition: 'all 0.15s ease'
              }}
            >
              <Sparkles size={15} style={{ color: activeTab === 'freeform_prompt' ? '#ec4899' : 'inherit' }} />
              <span>Mô tả Tự do (Prompt / Markdown)</span>
            </button>
          </div>
          <div style={{ fontSize: '0.74rem', color: 'var(--text-secondary)' }}>
            {activeTab === 'presets_manual'
              ? 'Tùy biến đội ngũ theo biểu mẫu cấu hình sẵn'
              : 'Tạo nhanh đội ngũ và tác tử từ văn bản tự do hoặc Markdown'}
          </div>
        </div>

        {/* Tab 1: Presets & Manual Form */}
        {activeTab === 'presets_manual' && (
          <form onSubmit={handleSubmit} style={{
            padding: '24px',
            overflowY: 'auto',
            display: 'flex',
            flexDirection: 'column',
            gap: '20px',
            flex: 1,
            minHeight: 0
          }}>
          {error && (
            <div style={{
              padding: '10px 14px',
              borderRadius: '10px',
              background: 'rgba(239, 68, 68, 0.1)',
              border: '1px solid rgba(239, 68, 68, 0.25)',
              color: '#ef4444',
              fontSize: '0.82rem',
              display: 'flex',
              alignItems: 'center',
              gap: '8px'
            }}>
              <AlertCircle size={16} />
              <span>{error}</span>
            </div>
          )}

          {/* 1. Squad Preset Selector */}
          <div>
            <label style={{ display: 'block', fontSize: '0.78rem', fontWeight: 700, color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.04em', marginBottom: '10px' }}>
              1. Chọn Mẫu Đội ngũ
            </label>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))', gap: '10px' }}>
              {SQUAD_PRESETS.map(preset => {
                const isSelected = selectedPreset === preset.id;
                return (
                  <button
                    key={preset.id}
                    type="button"
                    onClick={() => handleSelectPreset(preset)}
                    style={{
                      display: 'flex',
                      flexDirection: 'column',
                      gap: '8px',
                      padding: '12px 14px',
                      borderRadius: '12px',
                      background: isSelected ? 'rgba(99, 102, 241, 0.12)' : 'var(--bg-color)',
                      border: isSelected ? '1px solid rgba(99, 102, 241, 0.5)' : '1px solid var(--border-color)',
                      cursor: 'pointer',
                      textAlign: 'left',
                      transition: 'all 0.15s ease',
                      boxShadow: isSelected ? '0 4px 14px rgba(99, 102, 241, 0.15)' : 'none'
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                      <div style={{
                        width: '28px',
                        height: '28px',
                        borderRadius: '7px',
                        background: preset.gradient,
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        color: '#fff'
                      }}>
                        {preset.icon}
                      </div>
                      {isSelected && <Check size={16} style={{ color: '#818cf8' }} />}
                    </div>
                    <div>
                      <div style={{ fontSize: '0.86rem', fontWeight: 700, color: isSelected ? '#818cf8' : 'var(--text-primary)' }}>
                        {preset.name}
                      </div>
                      <div style={{ fontSize: '0.72rem', color: 'var(--text-secondary)', marginTop: '2px', lineHeight: 1.35 }}>
                        {preset.desc}
                      </div>
                    </div>
                  </button>
                );
              })}
            </div>
          </div>

          {/* 2. Squad Details */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            <label style={{ display: 'block', fontSize: '0.78rem', fontWeight: 700, color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.04em' }}>
              2. Tên & Sứ mệnh Đội Ngũ
            </label>
            <input
              type="text"
              value={name}
              onChange={e => setName(e.target.value)}
              placeholder="VD: Core Architecture Squad, Sales Outreach Squad..."
              style={{
                width: '100%',
                padding: '10px 14px',
                borderRadius: '10px',
                border: '1px solid var(--border-color)',
                background: 'var(--bg-color)',
                color: 'var(--text-primary)',
                fontSize: '0.88rem',
                outline: 'none',
                transition: 'border-color 0.15s ease'
              }}
              onFocus={e => e.currentTarget.style.borderColor = 'var(--accent-color)'}
              onBlur={e => e.currentTarget.style.borderColor = 'var(--border-color)'}
            />

            <textarea
              rows={2}
              value={description}
              onChange={e => setDescription(e.target.value)}
              placeholder="Mô tả phạm vi trách nhiệm và mục tiêu của đội..."
              style={{
                width: '100%',
                padding: '10px 14px',
                borderRadius: '10px',
                border: '1px solid var(--border-color)',
                background: 'var(--bg-color)',
                color: 'var(--text-primary)',
                fontSize: '0.84rem',
                outline: 'none',
                resize: 'none',
                transition: 'border-color 0.15s ease'
              }}
              onFocus={e => e.currentTarget.style.borderColor = 'var(--accent-color)'}
              onBlur={e => e.currentTarget.style.borderColor = 'var(--border-color)'}
            />
          </div>

          {/* 3. Chief of Staff & Bots (Agents) */}
          <div>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '8px' }}>
              <label style={{ margin: 0, fontSize: '0.78rem', fontWeight: 700, color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.04em' }}>
                3. Biên chế Đội ngũ Bots (AI Agents)
              </label>
              <button
                type="button"
                onClick={() => setIsCreatingBot(!isCreatingBot)}
                style={{
                  display: 'flex', alignItems: 'center', gap: '5px',
                  padding: '4px 10px', borderRadius: '6px',
                  background: isCreatingBot ? 'rgba(239, 68, 68, 0.1)' : 'rgba(99, 102, 241, 0.12)',
                  border: isCreatingBot ? '1px solid rgba(239, 68, 68, 0.3)' : '1px solid rgba(99, 102, 241, 0.35)',
                  color: isCreatingBot ? '#ef4444' : '#818cf8',
                  fontSize: '0.74rem', fontWeight: 700, cursor: 'pointer',
                  transition: 'all 0.15s ease'
                }}
              >
                {isCreatingBot ? <X size={12} /> : <Plus size={12} />}
                <span>{isCreatingBot ? 'Đóng tạo Bot' : '+ Tạo Bot mới'}</span>
              </button>
            </div>

            {/* Inline Quick Bot Creator via Standardized Prompt (Matching Image 2) */}
            {isCreatingBot && (
              <QuickBotPromptCreator
                defaultDepartment={
                  selectedPreset === 'finance' ? 'Finance' :
                  selectedPreset === 'hr' ? 'HR' :
                  selectedPreset === 'sales' ? 'Sales' :
                  selectedPreset === 'writing' ? 'Content' : 'Engineering'
                }
                onCancel={() => setIsCreatingBot(false)}
                onBotCreated={(createdBot) => {
                  setAvailableBots((prev) => [createdBot, ...prev]);
                  setSelectedSpecialists((prev) => [...prev, createdBot.id]);
                  setIsCreatingBot(false);
                }}
              />
            )}

            {/* Chief of Staff Pill */}
            <div style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              padding: '10px 14px',
              borderRadius: '10px',
              background: 'linear-gradient(135deg, rgba(139, 92, 246, 0.1), rgba(99, 102, 241, 0.05))',
              border: '1px solid rgba(139, 92, 246, 0.3)',
              marginBottom: '12px'
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <div style={{
                  width: '30px',
                  height: '30px',
                  borderRadius: '8px',
                  background: 'linear-gradient(135deg, #8b5cf6, #6d28d9)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  color: '#fff',
                  fontSize: '0.74rem',
                  fontWeight: 800
                }}>
                  CoS
                </div>
                <div>
                  <div style={{ fontSize: '0.84rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                    Chief of Staff (Hermes)
                  </div>
                  <div style={{ fontSize: '0.7rem', color: 'var(--text-secondary)' }}>
                    Trưởng ban điều phối • Tiếp nhận chỉ đạo, lập kế hoạch & giám sát A2A
                  </div>
                </div>
              </div>
              <span style={{
                padding: '2px 8px',
                borderRadius: '6px',
                background: 'rgba(139, 92, 246, 0.2)',
                color: '#a78bfa',
                fontSize: '0.68rem',
                fontWeight: 700
              }}>
                LEADER
              </span>
            </div>

            {/* Specialist Bots Selection */}
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '8px' }}>
              <span style={{ fontSize: '0.74rem', color: 'var(--text-secondary)' }}>
                Chọn các Bot chuyên môn tham gia đội ngũ ({selectedSpecialists.length} đã chọn):
              </span>
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(260px, 1fr))', gap: '8px', maxHeight: '260px', overflowY: 'auto', paddingRight: '2px' }}>
              {availableBots.map(bot => {
                const isChecked = selectedSpecialists.some(s => normalizeBotId(s) === normalizeBotId(bot.id));
                return (
                  <button
                    key={bot.id}
                    type="button"
                    onClick={() => toggleSpecialist(bot.id)}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: '10px',
                      padding: '8px 12px',
                      borderRadius: '8px',
                      background: isChecked ? 'rgba(99, 102, 241, 0.1)' : 'var(--bg-color)',
                      border: isChecked ? '1px solid rgba(99, 102, 241, 0.35)' : '1px solid var(--border-color)',
                      color: isChecked ? '#818cf8' : 'var(--text-primary)',
                      cursor: 'pointer',
                      textAlign: 'left',
                      transition: 'all 0.12s ease'
                    }}
                  >
                    <div style={{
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
                    }}>
                      {isChecked && <Check size={11} />}
                    </div>
                    <div style={{ fontSize: '16px', flexShrink: 0 }}>
                      {bot.avatar || '🤖'}
                    </div>
                    <div style={{ flex: 1, minWidth: 0 }}>
                      <div style={{ fontSize: '0.8rem', fontWeight: isChecked ? 700 : 500, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                        {bot.name}
                      </div>
                      <div style={{ fontSize: '0.68rem', color: 'var(--text-secondary)', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                        {bot.role_title}
                      </div>
                    </div>
                    {bot.department && (
                      <span style={{
                        fontSize: '0.62rem', padding: '1px 5px', borderRadius: '4px',
                        background: 'rgba(255, 255, 255, 0.05)', color: 'var(--text-secondary)',
                        border: '1px solid var(--border-color)', flexShrink: 0
                      }}>
                        {bot.department}
                      </span>
                    )}
                  </button>
                );
              })}
            </div>
          </div>

          {/* Footer Submit */}
          <div style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'flex-end',
            gap: '10px',
            paddingTop: '12px',
            borderTop: '1px solid var(--border-color)'
          }}>
            <button
              type="button"
              onClick={onClose}
              disabled={loading}
              style={{
                padding: '9px 18px',
                borderRadius: '10px',
                border: '1px solid var(--border-color)',
                background: 'var(--bg-color)',
                color: 'var(--text-secondary)',
                fontSize: '0.84rem',
                fontWeight: 600,
                cursor: 'pointer'
              }}
            >
              Hủy
            </button>
            <button
              type="submit"
              disabled={loading || !name.trim()}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                padding: '9px 22px',
                borderRadius: '10px',
                border: 'none',
                background: (!name.trim() || loading) ? 'var(--border-color)' : 'linear-gradient(135deg, #6366f1, #4f46e5)',
                color: (!name.trim() || loading) ? 'var(--text-secondary)' : '#fff',
                fontSize: '0.84rem',
                fontWeight: 700,
                cursor: (!name.trim() || loading) ? 'default' : 'pointer',
                boxShadow: (!name.trim() || loading) ? 'none' : '0 4px 14px rgba(99, 102, 241, 0.35)',
                transition: 'all 0.15s ease'
              }}
            >
              <Sparkles size={14} />
              <span>{loading ? 'Đang tạo...' : 'Tạo mới'}</span>
            </button>
          </div>
        </form>
        )}

        {/* Tab 2: Freeform Prompt & Markdown Synthesizer */}
        {activeTab === 'freeform_prompt' && (
          <div 
            className="crew-modal-tab2"
            style={{
              padding: '20px 24px',
              display: 'flex',
              flexDirection: 'row',
              gap: '24px',
              flex: 1,
              minHeight: 0,
              overflow: 'hidden'
            }}
          >
            {/* Left Pane: Editor, Snippet Toolbar & Action */}
            <div 
              className="crew-modal-left-pane"
              style={{
                flex: '1 1 52%',
                minWidth: '380px',
                display: 'flex',
                flexDirection: 'column',
                gap: '12px',
                height: '100%',
                overflow: 'hidden'
              }}
            >
              {/* Quick Template Snippets Bar */}
              <div style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                flexWrap: 'wrap',
                gap: '8px',
                padding: '8px 12px',
                background: 'var(--bg-color)',
                borderRadius: '10px',
                border: '1px solid var(--border-color)',
                flexShrink: 0
              }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
                  <span style={{ fontSize: '0.72rem', fontWeight: 600, color: 'var(--text-secondary)' }}>
                    Mẫu nhanh:
                  </span>
                  <button
                    type="button"
                    onClick={handleInsertBotTemplate}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: '5px',
                      padding: '4px 10px',
                      borderRadius: '6px',
                      border: '1px solid var(--border-color)',
                      background: 'var(--panel-bg)',
                      color: 'var(--text-primary)',
                      fontSize: '0.74rem',
                      fontWeight: 600,
                      cursor: 'pointer',
                      transition: 'all 0.15s ease'
                    }}
                    onMouseEnter={e => {
                      e.currentTarget.style.borderColor = '#818cf8';
                      e.currentTarget.style.color = '#818cf8';
                    }}
                    onMouseLeave={e => {
                      e.currentTarget.style.borderColor = 'var(--border-color)';
                      e.currentTarget.style.color = 'var(--text-primary)';
                    }}
                  >
                    <FileText size={12} />
                    <span>📋 Mẫu Bot chuẩn</span>
                  </button>
                  <button
                    type="button"
                    onClick={handleInsertFullSquadTemplate}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: '5px',
                      padding: '4px 10px',
                      borderRadius: '6px',
                      border: '1px solid var(--border-color)',
                      background: 'var(--panel-bg)',
                      color: 'var(--text-primary)',
                      fontSize: '0.74rem',
                      fontWeight: 600,
                      cursor: 'pointer',
                      transition: 'all 0.15s ease'
                    }}
                    onMouseEnter={e => {
                      e.currentTarget.style.borderColor = '#818cf8';
                      e.currentTarget.style.color = '#818cf8';
                    }}
                    onMouseLeave={e => {
                      e.currentTarget.style.borderColor = 'var(--border-color)';
                      e.currentTarget.style.color = 'var(--text-primary)';
                    }}
                  >
                    <Users size={12} />
                    <span>👥 Mẫu Đội ngũ ví dụ</span>
                  </button>
                </div>

                <button
                  type="button"
                  onClick={handleClearPrompt}
                  disabled={!freeformPrompt && !synthError && !synthesizedCrew}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '4px',
                    padding: '4px 8px',
                    borderRadius: '6px',
                    border: '1px solid transparent',
                    background: 'transparent',
                    color: (!freeformPrompt && !synthError && !synthesizedCrew) ? 'var(--text-secondary)' : '#ef4444',
                    fontSize: '0.72rem',
                    fontWeight: 500,
                    cursor: (!freeformPrompt && !synthError && !synthesizedCrew) ? 'default' : 'pointer',
                    opacity: (!freeformPrompt && !synthError && !synthesizedCrew) ? 0.4 : 1,
                    transition: 'all 0.15s ease'
                  }}
                >
                  <Trash2 size={12} />
                  <span>🧹 Xóa nội dung</span>
                </button>
              </div>

              {/* Error Banner */}
              {synthError && (
                <div style={{
                  padding: '10px 14px',
                  borderRadius: '10px',
                  background: 'rgba(239, 68, 68, 0.1)',
                  border: '1px solid rgba(239, 68, 68, 0.25)',
                  color: '#ef4444',
                  fontSize: '0.82rem',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '8px',
                  flexShrink: 0
                }}>
                  <AlertCircle size={16} />
                  <span style={{ flex: 1 }}>{synthError}</span>
                  <button
                    type="button"
                    onClick={() => setSynthError(null)}
                    style={{ background: 'transparent', border: 'none', color: '#ef4444', cursor: 'pointer', padding: 0 }}
                  >
                    <X size={14} />
                  </button>
                </div>
              )}

              {/* Textarea Header / Indicators */}
              <div style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                fontSize: '0.74rem',
                color: 'var(--text-secondary)',
                flexShrink: 0
              }}>
                <span style={{ fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.04em' }}>
                  Nội dung mô tả (Markdown / Ngôn ngữ tự nhiên)
                </span>
                <span>
                  {freeformPrompt ? freeformPrompt.split('\n').length : 0} dòng • {freeformPrompt.length} ký tự
                </span>
              </div>

              {/* Textarea */}
              <div style={{ flex: 1, minHeight: 0, display: 'flex', flexDirection: 'column' }}>
                <textarea
                  value={freeformPrompt}
                  onChange={e => setFreeformPrompt(e.target.value)}
                  placeholder={`# Nhập mô tả Đội ngũ hoặc định nghĩa Bot theo chuẩn Markdown...

Ví dụ mẫu Bot:
Create a new Bot called "Lead Prospector".
Its one job: Thu thập và xác thực dữ liệu khách hàng tiềm năng.
Description: Quản lý danh sách leads; không tự ý gửi thư liên hệ.
Access: web_search, read_file, write_file.
Approval rule: Luôn hỏi trước khi xuất file.
Remember: Ưu tiên khách hàng doanh nghiệp B2B.

Hoặc bấm "📋 Mẫu Bot chuẩn" / "👥 Mẫu Đội ngũ ví dụ" ở trên để chèn nhanh.`}
                  style={{
                    width: '100%',
                    height: '100%',
                    resize: 'none',
                    overflowY: 'auto',
                    padding: '14px 16px',
                    borderRadius: '12px',
                    border: '1px solid var(--border-color)',
                    background: 'var(--bg-color)',
                    color: 'var(--text-primary)',
                    fontSize: '0.84rem',
                    lineHeight: 1.6,
                    fontFamily: 'ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace',
                    outline: 'none',
                    transition: 'border-color 0.15s ease'
                  }}
                  onFocus={e => e.currentTarget.style.borderColor = 'var(--accent-color)'}
                  onBlur={e => e.currentTarget.style.borderColor = 'var(--border-color)'}
                />
              </div>

              {/* Bottom Action Bar */}
              <div style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                gap: '12px',
                paddingTop: '8px',
                borderTop: '1px solid var(--border-color)',
                flexShrink: 0
              }}>
                <div style={{ fontSize: '0.72rem', color: 'var(--text-secondary)' }}>
                  Gợi ý: Cú pháp chuẩn giúp AI trích xuất chính xác vai trò, công cụ và quy tắc.
                </div>
                <button
                  type="button"
                  onClick={handleSynthesize}
                  disabled={isSynthesizing || !freeformPrompt.trim()}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '8px',
                    padding: '9px 20px',
                    borderRadius: '10px',
                    border: 'none',
                    background: (isSynthesizing || !freeformPrompt.trim())
                      ? 'var(--border-color)'
                      : 'linear-gradient(135deg, #ec4899, #8b5cf6)',
                    color: (isSynthesizing || !freeformPrompt.trim())
                      ? 'var(--text-secondary)'
                      : '#fff',
                    fontSize: '0.84rem',
                    fontWeight: 700,
                    cursor: (isSynthesizing || !freeformPrompt.trim()) ? 'default' : 'pointer',
                    boxShadow: (isSynthesizing || !freeformPrompt.trim())
                      ? 'none'
                      : '0 4px 14px rgba(236, 72, 153, 0.35)',
                    transition: 'all 0.15s ease',
                    flexShrink: 0
                  }}
                >
                  {isSynthesizing ? (
                    <>
                      <Loader2 size={15} style={{ animation: 'spin 1s linear infinite' }} />
                      <span>Đang phân tích & trích xuất...</span>
                    </>
                  ) : (
                    <>
                      <Zap size={15} />
                      <span>⚡ Phân tích & Trích xuất Đội ngũ</span>
                    </>
                  )}
                </button>
              </div>
            </div>

            {/* Right Pane: Preview & Instantiation Cards */}
            <div 
              className="crew-modal-right-pane"
              style={{
                flex: '1 1 48%',
                minWidth: '340px',
                display: 'flex',
                flexDirection: 'column',
                height: '100%',
                overflow: 'hidden',
                borderRadius: '14px',
                border: '1px solid var(--border-color)',
                background: 'var(--bg-color)'
              }}
            >
              <div style={{
                flex: 1,
                overflowY: 'auto',
                padding: '18px',
                display: 'flex',
                flexDirection: 'column',
                gap: '14px'
              }}>
                {!synthesizedCrew && synthesizedBots.length === 0 ? (
                  <div style={{
                    display: 'flex',
                    flexDirection: 'column',
                    alignItems: 'center',
                    justifyContent: 'center',
                    height: '100%',
                    textAlign: 'center',
                    gap: '14px',
                    padding: '20px'
                  }}>
                    <div style={{
                      width: '50px',
                      height: '50px',
                      borderRadius: '14px',
                      background: 'linear-gradient(135deg, rgba(236, 72, 153, 0.12), rgba(99, 102, 241, 0.12))',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      color: '#ec4899',
                      boxShadow: '0 4px 14px rgba(236, 72, 153, 0.15)'
                    }}>
                      <Sparkles size={24} />
                    </div>
                    <div style={{ maxWidth: '380px' }}>
                      <h4 style={{ margin: '0 0 6px 0', fontSize: '0.98rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                        Chờ Phân Tích Prompt
                      </h4>
                      <p style={{ margin: 0, fontSize: '0.78rem', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
                        Nhập mô tả ở khung bên trái và bấm <strong>"⚡ Phân tích & Trích xuất Đội ngũ"</strong>. AI Synthesizer sẽ tự động nhận diện:
                      </p>
                    </div>
                    <div style={{
                      display: 'grid',
                      gridTemplateColumns: '1fr 1fr',
                      gap: '8px',
                      width: '100%',
                      maxWidth: '380px',
                      textAlign: 'left'
                    }}>
                      <div style={{ padding: '8px 10px', borderRadius: '8px', background: 'var(--panel-bg)', border: '1px solid var(--border-color)' }}>
                        <div style={{ fontSize: '0.74rem', fontWeight: 700, color: '#818cf8' }}>🎯 One Job</div>
                        <div style={{ fontSize: '0.68rem', color: 'var(--text-secondary)' }}>Nhiệm vụ cốt lõi của từng Bot</div>
                      </div>
                      <div style={{ padding: '8px 10px', borderRadius: '8px', background: 'var(--panel-bg)', border: '1px solid var(--border-color)' }}>
                        <div style={{ fontSize: '0.74rem', fontWeight: 700, color: '#10b981' }}>🔑 Access / Tools</div>
                        <div style={{ fontSize: '0.68rem', color: 'var(--text-secondary)' }}>read, write, search, memory...</div>
                      </div>
                      <div style={{ padding: '8px 10px', borderRadius: '8px', background: 'var(--panel-bg)', border: '1px solid var(--border-color)' }}>
                        <div style={{ fontSize: '0.74rem', fontWeight: 700, color: '#f59e0b' }}>🛡️ Approval & Rules</div>
                        <div style={{ fontSize: '0.68rem', color: 'var(--text-secondary)' }}>House Rules & xin phép người dùng</div>
                      </div>
                      <div style={{ padding: '8px 10px', borderRadius: '8px', background: 'var(--panel-bg)', border: '1px solid var(--border-color)' }}>
                        <div style={{ fontSize: '0.74rem', fontWeight: 700, color: '#ec4899' }}>🧠 Remember & Skills</div>
                        <div style={{ fontSize: '0.68rem', color: 'var(--text-secondary)' }}>Sở thích, ngoại lệ và kỹ năng</div>
                      </div>
                    </div>
                  </div>
                ) : (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
                    {/* Top Header & Metadata Badges */}
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '8px' }}>
                      <div style={{ fontSize: '0.86rem', fontWeight: 800, color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <Sparkles size={16} style={{ color: '#ec4899' }} />
                        <span>Kết Quả Trích Xuất ({synthesizedBots.length} Bots)</span>
                      </div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
                        <span style={{
                          padding: '3px 8px',
                          borderRadius: '6px',
                          background: 'rgba(99, 102, 241, 0.12)',
                          color: '#818cf8',
                          fontSize: '0.68rem',
                          fontWeight: 700,
                          border: '1px solid rgba(99, 102, 241, 0.25)'
                        }}>
                          🏷️ {synthesizedCrew?.domain_type || 'GENERAL'}
                        </span>
                        <span style={{
                          padding: '3px 8px',
                          borderRadius: '6px',
                          background: 'rgba(16, 185, 129, 0.12)',
                          color: '#10b981',
                          fontSize: '0.68rem',
                          fontWeight: 600,
                          border: '1px solid rgba(16, 185, 129, 0.25)'
                        }}>
                          👑 CoS: {synthesizedCrew?.chief_of_staff_id || 'emp_projects_manager_01'}
                        </span>
                      </div>
                    </div>

                    {/* 1. Squad Summary Card */}
                    {synthesizedCrew && (
                      <div style={{
                        padding: '14px',
                        borderRadius: '12px',
                        background: 'var(--panel-bg)',
                        border: '1px solid var(--border-color)',
                        display: 'flex',
                        flexDirection: 'column',
                        gap: '10px',
                        boxShadow: '0 2px 8px rgba(0, 0, 0, 0.08)'
                      }}>
                        <div>
                          <label style={{
                            display: 'block',
                            fontSize: '0.7rem',
                            fontWeight: 700,
                            color: 'var(--text-secondary)',
                            textTransform: 'uppercase',
                            letterSpacing: '0.04em',
                            marginBottom: '4px'
                          }}>
                            Tên Đội Ngũ (Có thể chỉnh sửa)
                          </label>
                          <input
                            type="text"
                            value={synthesizedCrew.name || ''}
                            onChange={e => setSynthesizedCrew(prev => prev ? { ...prev, name: e.target.value } : null)}
                            placeholder="Tên đội ngũ..."
                            style={{
                              width: '100%',
                              padding: '8px 12px',
                              borderRadius: '8px',
                              border: '1px solid var(--border-color)',
                              background: 'var(--bg-color)',
                              color: 'var(--text-primary)',
                              fontSize: '0.86rem',
                              fontWeight: 700,
                              outline: 'none',
                              transition: 'border-color 0.15s ease'
                            }}
                            onFocus={e => e.currentTarget.style.borderColor = 'var(--accent-color)'}
                            onBlur={e => e.currentTarget.style.borderColor = 'var(--border-color)'}
                          />
                        </div>
                        <div>
                          <label style={{
                            display: 'block',
                            fontSize: '0.7rem',
                            fontWeight: 700,
                            color: 'var(--text-secondary)',
                            textTransform: 'uppercase',
                            letterSpacing: '0.04em',
                            marginBottom: '4px'
                          }}>
                            Mục Tiêu & Phạm Vi Hoạt Động
                          </label>
                          <textarea
                            value={synthesizedCrew.description || ''}
                            onChange={e => setSynthesizedCrew(prev => prev ? { ...prev, description: e.target.value } : null)}
                            placeholder="Mục tiêu điều hành của đội ngũ..."
                            rows={2}
                            style={{
                              width: '100%',
                              resize: 'vertical',
                              padding: '8px 12px',
                              borderRadius: '8px',
                              border: '1px solid var(--border-color)',
                              background: 'var(--bg-color)',
                              color: 'var(--text-primary)',
                              fontSize: '0.76rem',
                              lineHeight: 1.45,
                              outline: 'none',
                              transition: 'border-color 0.15s ease'
                            }}
                            onFocus={e => e.currentTarget.style.borderColor = 'var(--accent-color)'}
                            onBlur={e => e.currentTarget.style.borderColor = 'var(--border-color)'}
                          />
                        </div>
                      </div>
                    )}

                    {/* 2. Extracted Bot Cards */}
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                      {synthesizedBots.length === 0 ? (
                        <div style={{
                          padding: '16px',
                          textAlign: 'center',
                          fontSize: '0.76rem',
                          color: 'var(--text-secondary)',
                          background: 'var(--panel-bg)',
                          borderRadius: '10px',
                          border: '1px dashed var(--border-color)'
                        }}>
                          Đã loại bỏ tất cả các Bot. Bạn có thể nhấn khởi tạo chỉ với Chief of Staff hoặc chỉnh sửa prompt và trích xuất lại.
                        </div>
                      ) : (
                        synthesizedBots.map((bot) => (
                          <div
                            key={bot.id}
                            style={{
                              padding: '12px 14px',
                              borderRadius: '12px',
                              background: 'var(--panel-bg)',
                              border: '1px solid var(--border-color)',
                              display: 'flex',
                              flexDirection: 'column',
                              gap: '8px',
                              boxShadow: '0 2px 6px rgba(0, 0, 0, 0.05)',
                              transition: 'border-color 0.15s ease'
                            }}
                          >
                            {/* Bot Card Header */}
                            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '8px' }}>
                              <div style={{ display: 'flex', alignItems: 'center', gap: '10px', minWidth: 0 }}>
                                <span style={{
                                  width: '32px',
                                  height: '32px',
                                  borderRadius: '8px',
                                  background: 'var(--bg-color)',
                                  border: '1px solid var(--border-color)',
                                  display: 'flex',
                                  alignItems: 'center',
                                  justifyContent: 'center',
                                  fontSize: '18px',
                                  flexShrink: 0
                                }}>
                                  {bot.avatar || '🤖'}
                                </span>
                                <div style={{ minWidth: 0 }}>
                                  <div style={{ fontSize: '0.84rem', fontWeight: 700, color: 'var(--text-primary)', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                                    {bot.name}
                                  </div>
                                  <div style={{ fontSize: '0.7rem', color: 'var(--text-secondary)', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                                    {bot.role_title || bot.department || 'Tác tử Chuyên môn'}
                                  </div>
                                </div>
                              </div>

                              <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexShrink: 0 }}>
                                {bot.department && (
                                  <span style={{
                                    fontSize: '0.62rem',
                                    padding: '2px 6px',
                                    borderRadius: '4px',
                                    background: 'rgba(255, 255, 255, 0.05)',
                                    color: 'var(--text-secondary)',
                                    border: '1px solid var(--border-color)'
                                  }}>
                                    {bot.department}
                                  </span>
                                )}
                                <button
                                  type="button"
                                  title="Loại bỏ Bot này"
                                  onClick={() => setSynthesizedBots(prev => prev.filter(b => b.id !== bot.id))}
                                  style={{
                                    background: 'transparent',
                                    border: 'none',
                                    color: 'var(--text-secondary)',
                                    cursor: 'pointer',
                                    padding: '4px',
                                    borderRadius: '6px',
                                    display: 'flex',
                                    alignItems: 'center',
                                    justifyContent: 'center',
                                    transition: 'all 0.15s ease'
                                  }}
                                  onMouseEnter={e => {
                                    e.currentTarget.style.color = '#ef4444';
                                    e.currentTarget.style.background = 'rgba(239, 68, 68, 0.1)';
                                  }}
                                  onMouseLeave={e => {
                                    e.currentTarget.style.color = 'var(--text-secondary)';
                                    e.currentTarget.style.background = 'transparent';
                                  }}
                                >
                                  <Trash2 size={13} />
                                </button>
                              </div>
                            </div>

                            {/* 🎯 One Job */}
                            {bot.one_job && (
                              <div style={{
                                fontSize: '0.72rem',
                                color: 'var(--text-primary)',
                                background: 'rgba(99, 102, 241, 0.07)',
                                padding: '7px 10px',
                                borderRadius: '7px',
                                borderLeft: '3px solid #818cf8',
                                lineHeight: 1.45
                              }}>
                                <strong style={{ color: '#818cf8', display: 'flex', alignItems: 'center', gap: '4px', marginBottom: '1px' }}>
                                  🎯 One Job:
                                </strong>
                                <span>{bot.one_job}</span>
                              </div>
                            )}

                            {/* 📋 Description / Scope */}
                            {bot.description && (
                              <div style={{
                                fontSize: '0.71rem',
                                color: 'var(--text-secondary)',
                                background: 'var(--bg-color)',
                                padding: '6px 9px',
                                borderRadius: '6px',
                                lineHeight: 1.4
                              }}>
                                <strong style={{ color: 'var(--text-primary)' }}>📋 Phạm vi: </strong>
                                <span>{bot.description}</span>
                              </div>
                            )}

                            {/* 🔑 Access / Tools */}
                            {((bot.access && bot.access.length > 0) || (bot.allowed_tools && bot.allowed_tools.length > 0)) && (
                              <div style={{ display: 'flex', alignItems: 'center', gap: '5px', flexWrap: 'wrap' }}>
                                <span style={{ fontSize: '0.66rem', fontWeight: 600, color: 'var(--text-secondary)' }}>
                                  🔑 Tools:
                                </span>
                                {(bot.access || bot.allowed_tools || []).map((tool: string) => (
                                  <span
                                    key={tool}
                                    style={{
                                      fontSize: '0.62rem',
                                      fontFamily: 'monospace',
                                      padding: '1px 6px',
                                      borderRadius: '4px',
                                      background: 'rgba(56, 189, 248, 0.1)',
                                      color: '#38bdf8',
                                      border: '1px solid rgba(56, 189, 248, 0.25)'
                                    }}
                                  >
                                    {tool}
                                  </span>
                                ))}
                              </div>
                            )}

                            {/* 🛡️ Approval Rule & House Rules */}
                            <div style={{
                              display: 'flex',
                              alignItems: 'flex-start',
                              gap: '5px',
                              padding: '5px 8px',
                              borderRadius: '6px',
                              background: 'rgba(245, 158, 11, 0.08)',
                              border: '1px solid rgba(245, 158, 11, 0.2)',
                              fontSize: '0.67rem',
                              lineHeight: 1.35
                            }}>
                              <span style={{ color: '#f59e0b', fontWeight: 700, flexShrink: 0 }}>
                                🛡️ Phê duyệt & House Rules:
                              </span>
                              <span style={{ color: 'var(--text-secondary)' }}>
                                {bot.approval_rule || 'Luôn xin phép trước khi thao tác quan trọng.'}
                              </span>
                            </div>

                            {/* 🧠 Remember */}
                            {bot.remember && (
                              <div style={{
                                display: 'flex',
                                alignItems: 'flex-start',
                                gap: '5px',
                                padding: '5px 8px',
                                borderRadius: '6px',
                                background: 'rgba(236, 72, 153, 0.08)',
                                border: '1px solid rgba(236, 72, 153, 0.2)',
                                fontSize: '0.67rem',
                                lineHeight: 1.35
                              }}>
                                <span style={{ color: '#ec4899', fontWeight: 700, flexShrink: 0 }}>
                                  🧠 Ghi nhớ:
                                </span>
                                <span style={{ color: 'var(--text-secondary)' }}>
                                  {bot.remember}
                                </span>
                              </div>
                            )}

                            {/* ⚡ Skill Badge */}
                            {bot.skill && (
                              <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                                <span style={{
                                  fontSize: '0.64rem',
                                  padding: '2px 8px',
                                  borderRadius: '5px',
                                  background: 'rgba(168, 85, 247, 0.12)',
                                  color: '#c084fc',
                                  border: '1px solid rgba(168, 85, 247, 0.3)',
                                  display: 'inline-flex',
                                  alignItems: 'center',
                                  gap: '4px',
                                  fontFamily: 'monospace'
                                }}>
                                  <Zap size={11} />
                                  <span>Skill: {bot.skill}</span>
                                </span>
                              </div>
                            )}
                          </div>
                        ))
                      )}
                    </div>
                  </div>
                )}
              </div>

              {/* Fixed Bottom Action Bar */}
              {(synthesizedCrew || synthesizedBots.length > 0) && (
                <div style={{
                  padding: '12px 18px',
                  borderTop: '1px solid var(--border-color)',
                  background: 'var(--panel-bg)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  gap: '12px',
                  flexShrink: 0
                }}>
                  <div style={{ fontSize: '0.74rem', color: 'var(--text-secondary)' }}>
                    Sẽ khởi tạo tự động <strong>{synthesizedBots.length} Bots</strong> & <strong>1 Crew</strong>
                  </div>
                  <button
                    type="button"
                    onClick={handleLaunchFromPrompt}
                    disabled={isLaunching || !synthesizedCrew || !synthesizedCrew.name.trim()}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: '8px',
                      padding: '9px 20px',
                      borderRadius: '10px',
                      border: 'none',
                      background: (isLaunching || !synthesizedCrew || !synthesizedCrew.name.trim())
                        ? 'var(--border-color)'
                        : 'linear-gradient(135deg, #10b981, #059669)',
                      color: (isLaunching || !synthesizedCrew || !synthesizedCrew.name.trim())
                        ? 'var(--text-secondary)'
                        : '#fff',
                      fontSize: '0.84rem',
                      fontWeight: 700,
                      cursor: (isLaunching || !synthesizedCrew || !synthesizedCrew.name.trim()) ? 'default' : 'pointer',
                      boxShadow: (isLaunching || !synthesizedCrew || !synthesizedCrew.name.trim())
                        ? 'none'
                        : '0 4px 14px rgba(16, 185, 129, 0.35)',
                      transition: 'all 0.15s ease'
                    }}
                  >
                    {isLaunching ? (
                      <>
                        <Loader2 size={15} style={{ animation: 'spin 1s linear infinite' }} />
                        <span>Đang khởi tạo Đội ngũ...</span>
                      </>
                    ) : (
                      <>
                        <Sparkles size={15} />
                        <span>🚀 Khởi Tạo Đội Ngũ ({synthesizedBots.length} Bots)</span>
                      </>
                    )}
                  </button>
                </div>
              )}
            </div>
          </div>
        )}

        <style>{`
          @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
          }
          @keyframes modalFadeIn {
            from { opacity: 0; transform: scale(0.97) translateY(8px); }
            to { opacity: 1; transform: scale(1) translateY(0); }
          }
          @media (max-width: 900px) {
            .crew-modal-tab2 {
              flex-direction: column !important;
              overflow-y: auto !important;
              gap: 16px !important;
              padding: 16px !important;
            }
            .crew-modal-left-pane {
              min-width: 0 !important;
              flex: none !important;
              height: auto !important;
              min-height: 380px !important;
            }
            .crew-modal-right-pane {
              min-width: 0 !important;
              flex: none !important;
              height: auto !important;
              min-height: 380px !important;
            }
          }
        `}</style>
      </div>
    </div>
  );
}
