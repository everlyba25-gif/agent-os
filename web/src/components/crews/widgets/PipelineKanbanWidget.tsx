"use client";

import React, { useState, useMemo, useEffect, useCallback } from "react";
import { Columns3, ChevronRight, DollarSign, Download, Tag, Bot } from "lucide-react";
import { getApiUrl } from "../../../utils/api";

export interface KanbanItem {
  id: string;
  title: string;
  stage: string;
  value?: string | number;
  contact?: string;
  tags?: string[];
  notes?: string;
}

interface PipelineKanbanWidgetProps {
  content: string;
  filename?: string;
  domainType?: string;
  crewId?: string;
  goalId?: string;
  onSave?: (updatedContent: string) => void;
}

export function PipelineKanbanWidget({
  content,
  filename = "pipeline.json",
  domainType = "SOFTWARE_ENGINEERING",
  crewId,
  goalId,
  onSave,
}: PipelineKanbanWidgetProps) {
  const isTech = !domainType || domainType === "SOFTWARE_ENGINEERING";
  const isHR = domainType === "HR_RECRUITMENT";
  const isFinance = domainType === "FINANCE_ACCOUNTING";
  const isWriting = domainType === "WRITING_STUDIO";
  const isSales = domainType === "SALES_OUTBOUND";

  // Dynamic stages based on domain
  const stages = useMemo(() => {
    if (isTech) {
      return [
        { id: "backlog", label: "Cần làm (Backlog)", color: "#64748b" },
        { id: "in_progress", label: "Đang phát triển", color: "#3b82f6" },
        { id: "review", label: "Kiểm thử & QA", color: "#f59e0b" },
        { id: "done", label: "Hoàn thành", color: "#10b981" }
      ];
    }
    if (isHR) {
      return [
        { id: "applied", label: "Ứng tuyển mới", color: "#3b82f6" },
        { id: "screening", label: "Sơ loại CV", color: "#f59e0b" },
        { id: "interview", label: "Phỏng vấn", color: "#a855f7" },
        { id: "offer", label: "Gửi Offer", color: "#10b981" },
        { id: "hired", label: "Đã tuyển dụng", color: "#06b6d4" }
      ];
    }
    if (isFinance) {
      return [
        { id: "pending", label: "Chờ tiếp nhận", color: "#64748b" },
        { id: "reconciling", label: "Đang đối soát", color: "#3b82f6" },
        { id: "review", label: "Chờ duyệt", color: "#f59e0b" },
        { id: "approved", label: "Đã quyết toán", color: "#10b981" }
      ];
    }
    if (isWriting) {
      return [
        { id: "outline", label: "Lên dàn ý", color: "#64748b" },
        { id: "drafting", label: "Đang viết", color: "#3b82f6" },
        { id: "editing", label: "Biên tập", color: "#f59e0b" },
        { id: "published", label: "Hoàn thiện", color: "#10b981" }
      ];
    }
    // Sales Outbound
    return [
      { id: "leads", label: "Khách tiềm năng", color: "#3b82f6" },
      { id: "contact", label: "Đã tiếp cận / Demo", color: "#f59e0b" },
      { id: "proposal", label: "Gửi Báo giá / Deal", color: "#a855f7" },
      { id: "negotiation", label: "Thương lượng", color: "#6366f1" },
      { id: "won", label: "Chốt thành công", color: "#10b981" }
    ];
  }, [domainType, isTech, isHR, isFinance, isWriting]);

  // Parse items from content (JSON array or Markdown list)
  const [items, setItems] = useState<KanbanItem[]>(() => {
    try {
      if (content && content.trim().startsWith("[")) {
        const parsed = JSON.parse(content);
        if (Array.isArray(parsed) && parsed.length > 0) return parsed;
      }
    } catch (e) {
      // Fallback
    }

    // Default sample domain-specific data
    if (isTech) {
      return [
        { id: "t1", title: "Thiết kế kiến trúc hệ thống & Database schema", stage: "done", contact: "@tech_lead", value: "P0 • Specs", tags: ["Architecture", "Schema"] },
        { id: "t2", title: "Lập trình API endpoints & xử lý nghiệp vụ", stage: "in_progress", contact: "@senior_developer", value: "P0 • Backend", tags: ["FastAPI", "Python"] },
        { id: "t3", title: "Viết kiểm thử tự động pytest & Audit an ninh", stage: "review", contact: "@qa_security_reviewer", value: "P1 • QA", tags: ["Pytest", "Auth"] },
        { id: "t4", title: "Tối ưu hóa Docker container & CI/CD Pipeline", stage: "backlog", contact: "@senior_developer", value: "P2 • DevOps", tags: ["Docker", "CI/CD"] }
      ];
    }
    if (isHR) {
      return [
        { id: "c1", title: "Nguyễn Văn An", stage: "applied", contact: "an.nguyen@email.com", tags: ["Python", "FastAPI"], value: "3 năm KN" },
        { id: "c2", title: "Trần Thị Mai", stage: "screening", contact: "mai.tran@email.com", tags: ["React", "Next.js"], value: "4 năm KN" },
        { id: "c3", title: "Lê Hoàng Phúc", stage: "interview", contact: "phuc.le@email.com", tags: ["AI/LLM", "RAG"], value: "5 năm KN" },
        { id: "c4", title: "Phạm Hải Đăng", stage: "offer", contact: "dang.pham@email.com", tags: ["Senior Fullstack"], value: "6 năm KN" }
      ];
    }
    if (isFinance) {
      return [
        { id: "f1", title: "Đối soát cổng VietQR tháng 10", stage: "approved", contact: "@accountant", value: "24.500.000₫", tags: ["VietQR", "Thuế"] },
        { id: "f2", title: "Rà soát chi phí server GPU Cloud", stage: "reconciling", contact: "@accountant", value: "18.200.000₫", tags: ["Cloud", "AWS"] },
        { id: "f3", title: "Quyết toán tạm ứng công tác", stage: "pending", contact: "@chief_of_staff", value: "5.000.000₫", tags: ["Tạm ứng"] }
      ];
    }
    if (isWriting) {
      return [
        { id: "w1", title: "Chương 1: Lời mở đầu & Bối cảnh thời đại", stage: "published", contact: "@author_bot", value: "3.200 từ", tags: ["Chương 1", "Dẫn nhập"] },
        { id: "w2", title: "Chương 2: Kiến trúc Agent Tự Trị", stage: "editing", contact: "@book_critic", value: "4.500 từ", tags: ["Chương 2", "Kỹ thuật"] },
        { id: "w3", title: "Chương 3: Tương lai của Trí tuệ Nhân tạo", stage: "drafting", contact: "@author_bot", value: "2.100 từ", tags: ["Chương 3"] }
      ];
    }
    return [
      { id: "d1", title: "Tập đoàn Vingroup - Gói AI LMS Enterprise", stage: "leads", contact: "contact@vingroup.net", value: "850.000.000₫", tags: ["Enterprise", "Q4"] },
      { id: "d2", title: "Techcombank - AI Automated Compliance", stage: "contact", contact: "procurement@techcombank.com.vn", value: "1.200.000.000₫", tags: ["Banking", "Security"] },
      { id: "d3", title: "FPT Software - Developer Workspace License", stage: "proposal", contact: "lead@fpt.com", value: "450.000.000₫", tags: ["License", "SaaS"] },
      { id: "d4", title: "Viettel Solutions - Multi-Agent Pilot", stage: "won", contact: "contact@viettel.vn", value: "620.000.000₫", tags: ["Closed", "High Priority"] }
    ];
  });

  // Reactive state synchronization: update items whenever parent content prop changes
  useEffect(() => {
    if (!content || !content.trim()) return;
    try {
      if (content.trim().startsWith("[")) {
        const parsed = JSON.parse(content);
        if (Array.isArray(parsed)) {
          setItems(parsed);
        }
      }
    } catch (e) {
      // Ignore partial JSON chunks
    }
  }, [content]);

  // Live task synchronization from backend when crewId & goalId exist
  const fetchLiveTasks = useCallback(async () => {
    if (!crewId || !goalId) return;
    try {
      const res = await fetch(getApiUrl(`/api/v1/crews/${crewId}/goals/${goalId}/tasks`));
      if (res.ok) {
        const data = await res.json();
        if (data.tasks && data.tasks.length > 0) {
          const mapped: KanbanItem[] = data.tasks.map((t: any) => {
            let stageId = stages[0]?.id || "backlog";
            if (t.status === "in_progress") stageId = stages[1]?.id || "in_progress";
            else if (t.status === "review") stageId = stages[2]?.id || "review";
            else if (t.status === "done") stageId = stages[stages.length - 1]?.id || "done";

            return {
              id: String(t.id),
              title: t.title,
              stage: stageId,
              contact: t.assigned_agent ? `@${t.assigned_agent}` : "@bot",
              value: t.priority ? `P • ${t.priority}` : undefined,
              tags: [t.node_type || "WORKER", t.output_artifact_path ? t.output_artifact_path.split("/").pop() : ""].filter(Boolean),
              notes: t.description || ""
            };
          });
          setItems(mapped);
        }
      }
    } catch (e) {
      // Fallback
    }
  }, [crewId, goalId, stages]);

  useEffect(() => {
    fetchLiveTasks();
  }, [fetchLiveTasks]);

  const advanceStage = async (itemId: string) => {
    const currentItem = items.find(i => i.id === itemId);
    if (!currentItem) return;
    const currentIdx = stages.findIndex((s) => s.id === currentItem.stage);
    if (currentIdx < stages.length - 1) {
      const nextStage = stages[currentIdx + 1].id;
      setItems((prev) =>
        prev.map((item) => (item.id === itemId ? { ...item, stage: nextStage } : item))
      );

      // If tied to live backend task
      if (crewId && !isNaN(Number(itemId))) {
        let backendStatus = "in_progress";
        if (currentIdx + 1 === 2) backendStatus = "review";
        else if (currentIdx + 1 >= 3) backendStatus = "done";
        try {
          await fetch(getApiUrl(`/api/v1/crews/${crewId}/tasks/${itemId}/transition`), {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ new_status: backendStatus })
          });
        } catch (e) {
          console.error("Failed to transition live task:", e);
        }
      }
    }
  };

  const handleExportJSON = () => {
    const dataStr = JSON.stringify(items, null, 2);
    const blob = new Blob([dataStr], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename.endsWith(".json") ? filename : `${filename}.json`;
    link.click();
    URL.revokeObjectURL(url);
  };

  const boardTitle = useMemo(() => {
    if (isTech) return "Bảng Nhiệm Vụ Kỹ Thuật (Sprint Tasks)";
    if (isHR) return "Phễu Tuyển Dụng Ứng Viên";
    if (isFinance) return "Tiến Độ Đối Soát & Quyết Toán";
    if (isWriting) return "Tiến Độ Viết Sách & Xuất Bản";
    return "Phễu Cơ Hội Kinh Doanh (B2B Pipeline)";
  }, [isTech, isHR, isFinance, isWriting]);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', width: '100%', background: 'var(--panel-bg)', borderRadius: '8px', border: '1px solid var(--border-color)', overflow: 'hidden' }}>
      {/* Header Bar */}
      <div style={{
        display: 'flex', alignItems: 'center', justifyContent: 'space-between',
        padding: '10px 14px', borderBottom: '1px solid var(--border-color)',
        background: 'var(--hover-bg)', gap: '10px'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Columns3 size={14} style={{ color: '#818cf8' }} />
          <span style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-primary)' }}>
            {boardTitle}
          </span>
          <span style={{
            fontSize: '11px', padding: '1px 6px', borderRadius: '10px',
            background: 'rgba(99, 102, 241, 0.12)', color: '#818cf8',
            border: '1px solid rgba(99, 102, 241, 0.25)', fontWeight: 600
          }}>
            {items.length} thẻ
          </span>
        </div>

        <button
          onClick={handleExportJSON}
          style={{
            display: 'flex', alignItems: 'center', gap: '4px',
            padding: '5px 10px', borderRadius: '6px',
            border: '1px solid var(--border-color)', background: 'var(--panel-bg)',
            color: 'var(--text-primary)', fontSize: '11px', fontWeight: 500, cursor: 'pointer'
          }}
        >
          <Download size={12} />
          <span>Xuất JSON</span>
        </button>
      </div>

      {/* Kanban Board Columns */}
      <div className="tw-kanban-board">
        {stages.map((stage) => {
          const stageItems = items.filter((i) => i.stage === stage.id);
          return (
            <div key={stage.id} className="tw-kanban-col">
              {/* Column Header */}
              <div className="tw-kanban-col-header">
                <span style={{
                  padding: '2px 8px', borderRadius: '4px',
                  background: `${stage.color}15`, color: stage.color,
                  border: `1px solid ${stage.color}35`, fontSize: '11px', fontWeight: 600
                }}>
                  {stage.label}
                </span>
                <span style={{ fontSize: '11px', color: 'var(--text-secondary)', fontWeight: 600 }}>
                  {stageItems.length}
                </span>
              </div>

              {/* Cards List */}
              <div className="tw-kanban-cards-list">
                {stageItems.map((item) => (
                  <div key={item.id} className="tw-kanban-card">
                    <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: '6px', marginBottom: '6px' }}>
                      <h4 style={{ margin: 0, fontSize: '12px', fontWeight: 600, color: 'var(--text-primary)', lineHeight: 1.4 }}>
                        {item.title}
                      </h4>
                      <button
                        onClick={() => advanceStage(item.id)}
                        title="Chuyển sang giai đoạn tiếp theo"
                        style={{
                          background: 'transparent', border: 'none', cursor: 'pointer',
                          padding: '2px', color: 'var(--text-secondary)'
                        }}
                      >
                        <ChevronRight size={13} />
                      </button>
                    </div>

                    {item.value && (
                      <div style={{ display: 'flex', alignItems: 'center', gap: '4px', fontSize: '11px', color: isSales || isFinance ? '#10b981' : 'var(--text-secondary)', fontWeight: 600, marginBottom: '6px' }}>
                        {isSales || isFinance ? <DollarSign size={12} /> : <Tag size={12} style={{ color: '#818cf8' }} />}
                        <span>{item.value}</span>
                      </div>
                    )}

                    {item.contact && (
                      <div style={{ display: 'flex', alignItems: 'center', gap: '4px', fontSize: '11px', color: 'var(--text-secondary)', marginBottom: '6px' }}>
                        {item.contact.startsWith('@') ? <Bot size={11} style={{ color: '#818cf8', flexShrink: 0 }} /> : null}
                        <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{item.contact}</span>
                      </div>
                    )}

                    {item.tags && item.tags.length > 0 && (
                      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px' }}>
                        {item.tags.map((t, tidx) => (
                          <span
                            key={tidx}
                            style={{
                              fontSize: '10px', padding: '1px 5px', borderRadius: '4px',
                              background: 'var(--hover-bg)', color: 'var(--text-secondary)',
                              border: '1px solid var(--border-subtle)'
                            }}
                          >
                            {t}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
