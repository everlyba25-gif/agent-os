"use client";

import React, { useState, useMemo } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import {
  Sunrise,
  RefreshCw,
  Edit3,
  Eye,
  Copy,
  Check,
  CheckCircle2,
  XCircle,
  FileText,
  AlertTriangle,
  Clock,
  Sparkles,
  ShieldCheck,
  ArrowRight,
  SlidersHorizontal,
} from "lucide-react";
import { getApiUrl } from "../../../utils/api";

interface ExecutiveBriefWidgetProps {
  crewId: string;
  goalId?: string;
  content: string;
  onSave?: (updatedContent: string) => void;
  onSelectTab?: (tabId: string) => void;
  onRefresh?: () => void;
}

export function ExecutiveBriefWidget({
  crewId,
  goalId,
  content,
  onSave,
  onSelectTab,
  onRefresh,
}: ExecutiveBriefWidgetProps) {
  const [docContent, setDocContent] = useState(content || "");
  const [isEditing, setIsEditing] = useState(false);
  const [isGenerating, setIsGenerating] = useState(false);
  const [copied, setCopied] = useState(false);
  const [approvalLoading, setApprovalLoading] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);

  React.useEffect(() => {
    setDocContent(content || "");
  }, [content]);

  // Word count & standard check
  const wordsCount = useMemo(() => {
    const text = docContent.trim();
    if (!text) return 0;
    return text.split(/\s+/).filter(Boolean).length;
  }, [docContent]);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(docContent);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (e) {
      // ignore
    }
  };

  const handleRegenerate = async () => {
    if (!crewId) return;
    setIsGenerating(true);
    setStatusMessage("Đang tổng hợp Báo cáo Sáng từ Alex...");
    try {
      const res = await fetch(getApiUrl(`/api/v1/crews/${crewId}/brief/generate`), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ goal_id: goalId }),
      });
      if (res.ok) {
        const data = await res.json();
        const updated = data.content || "";
        setDocContent(updated);
        if (onSave) onSave(updated);
        if (onRefresh) onRefresh();
        setStatusMessage("✓ Đã cập nhật Báo cáo Sáng mới nhất.");
        setTimeout(() => setStatusMessage(null), 3500);
      }
    } catch (err) {
      setStatusMessage("Không thể kết nối đến máy chủ.");
    } finally {
      setIsGenerating(false);
    }
  };

  const handleResolveApproval = async (approvalId: string, decision: "APPROVED" | "REJECTED") => {
    setApprovalLoading(approvalId);
    try {
      const res = await fetch(getApiUrl(`/api/v1/crews/${crewId}/approvals/${approvalId}/resolve`), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          decision,
          reviewer_id: "human_operator",
          comment: decision === "APPROVED" ? "Phê duyệt nhanh từ Executive Brief" : "Từ chối từ Executive Brief",
        }),
      });
      if (res.ok) {
        setStatusMessage(`✓ Đã ${decision === "APPROVED" ? "phê duyệt" : "từ chối"} yêu cầu [${approvalId}].`);
        // Regenerate brief to reflect approval
        await handleRegenerate();
      }
    } catch (err) {
      setStatusMessage("Lỗi khi gửi quyết định phê duyệt.");
    } finally {
      setApprovalLoading(null);
    }
  };

  const handleTextChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    const val = e.target.value;
    setDocContent(val);
    if (onSave) onSave(val);
  };

  // Parse structured sections for card view
  const sections = useMemo(() => {
    const raw = docContent || "";
    const extractSection = (headingRegex: RegExp, nextHeadingRegex: RegExp): string => {
      const startMatch = raw.match(headingRegex);
      if (!startMatch || startMatch.index === undefined) return "";
      const startIndex = startMatch.index + startMatch[0].length;
      const rest = raw.slice(startIndex);
      const nextMatch = rest.match(nextHeadingRegex);
      if (nextMatch && nextMatch.index !== undefined) {
        return rest.slice(0, nextMatch.index).trim();
      }
      return rest.trim();
    };

    const shipped = extractSection(/###?\s*1\.?\s*(?:HOÀN THÀNH|SHIPPED)[^\n]*/i, /###?\s*2\.?\s*(?:CẦN DUYỆT|DECIDE)/i);
    const decide = extractSection(/###?\s*2\.?\s*(?:CẦN DUYỆT|DECIDE)[^\n]*/i, /###?\s*3\.?\s*(?:ĐIỂM NGHẼN|BLOCKED)/i);
    const blocked = extractSection(/###?\s*3\.?\s*(?:ĐIỂM NGHẼN|BLOCKED)[^\n]*/i, /###?\s*4\.?\s*(?:TẠM HOÃN|SKIPPED)/i);
    const skipped = extractSection(/###?\s*4\.?\s*(?:TẠM HOÃN|SKIPPED)[^\n]*/i, /###?\s*5\.?\s*(?:CHỈ SỐ|METRICS)/i);
    const metrics = extractSection(/###?\s*5\.?\s*(?:CHỈ SỐ|METRICS)[^\n]*/i, /(?!.)/);

    return { shipped, decide, blocked, skipped, metrics };
  }, [docContent]);

  // Extract pending approval IDs from decide section
  const parsedDecisions = useMemo(() => {
    if (!sections.decide) return [];
    const lines = sections.decide.split("\n").filter((l) => l.trim().startsWith("-"));
    return lines.map((line) => {
      const idMatch = line.match(/\[ID:\s*([a-zA-Z0-9_\-]+)\]/);
      const id = idMatch ? idMatch[1] : null;
      const cleanText = line
        .replace(/^-\s*(\[\s*\])?\s*/, "")
        .replace(/\[ID:\s*[a-zA-Z0-9_\-]+\]/, "")
        .trim();
      return { line, id, cleanText };
    });
  }, [sections.decide]);

  return (
    <div style={{ display: "flex", flexDirection: "column", height: "100%", background: "var(--bg-color)" }}>
      {/* Top Ergonomic Toolbar */}
      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          padding: "10px 16px",
          borderBottom: "1px solid var(--border-color)",
          background: "var(--panel-bg)",
          backdropFilter: "blur(12px)",
          flexShrink: 0,
          gap: "10px",
          flexWrap: "wrap",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
          <div
            style={{
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              width: "28px",
              height: "28px",
              borderRadius: "8px",
              background: "rgba(245, 158, 11, 0.15)",
              color: "#f59e0b",
            }}
          >
            <Sunrise size={16} />
          </div>
          <div>
            <div style={{ display: "flex", alignItems: "center", gap: "6px" }}>
              <span style={{ fontSize: "13px", fontWeight: 700, color: "var(--text-primary)" }}>
                BÁO CÁO ĐIỀU HÀNH SÁNG
              </span>
              <span
                style={{
                  fontSize: "10px",
                  padding: "1px 6px",
                  borderRadius: "10px",
                  fontWeight: 600,
                  background: wordsCount <= 300 ? "rgba(16, 185, 129, 0.15)" : "rgba(245, 158, 11, 0.15)",
                  color: wordsCount <= 300 ? "#10b981" : "#f59e0b",
                  border: `1px solid ${wordsCount <= 300 ? "rgba(16, 185, 129, 0.3)" : "rgba(245, 158, 11, 0.3)"}`,
                }}
              >
                {wordsCount} từ {wordsCount <= 300 ? "• Đạt chuẩn (< 300 từ)" : "• Cần cô đọng"}
              </span>
            </div>
            <div style={{ fontSize: "11px", color: "var(--text-secondary)" }}>
              Bản tóm tắt cô đọng 1 trang giúp người điều hành nắm trọn tình hình và duyệt việc nhanh
            </div>
          </div>
        </div>

        {/* Action Controls */}
        <div style={{ display: "flex", alignItems: "center", gap: "6px" }}>
          {statusMessage && (
            <span style={{ fontSize: "11px", color: "#10b981", fontWeight: 500, marginRight: "4px" }}>
              {statusMessage}
            </span>
          )}

          <button
            type="button"
            onClick={handleRegenerate}
            disabled={isGenerating}
            title="Alex tổng hợp lại toàn bộ diễn biến mới nhất"
            style={{
              display: "flex",
              alignItems: "center",
              gap: "5px",
              padding: "5px 10px",
              borderRadius: "6px",
              background: "rgba(99, 102, 241, 0.12)",
              border: "1px solid rgba(99, 102, 241, 0.3)",
              color: "#818cf8",
              fontSize: "11px",
              fontWeight: 600,
              cursor: isGenerating ? "not-allowed" : "pointer",
              transition: "all 0.15s ease",
            }}
          >
            <RefreshCw size={12} className={isGenerating ? "tw-spin" : ""} />
            <span>{isGenerating ? "Đang xử lý..." : "Lập lại báo cáo"}</span>
          </button>

          <button
            type="button"
            onClick={() => setIsEditing(!isEditing)}
            title={isEditing ? "Xem dạng thẻ trực quan" : "Chỉnh sửa trực tiếp nội dung Markdown"}
            style={{
              display: "flex",
              alignItems: "center",
              gap: "4px",
              padding: "5px 9px",
              borderRadius: "6px",
              background: isEditing ? "rgba(255, 255, 255, 0.1)" : "transparent",
              border: "1px solid var(--border-color)",
              color: "var(--text-secondary)",
              fontSize: "11px",
              cursor: "pointer",
            }}
          >
            {isEditing ? <Eye size={12} /> : <Edit3 size={12} />}
            <span>{isEditing ? "Dạng thẻ" : "Chỉnh sửa"}</span>
          </button>

          <button
            type="button"
            onClick={handleCopy}
            title="Sao chép toàn bộ báo cáo"
            style={{
              display: "flex",
              alignItems: "center",
              gap: "4px",
              padding: "5px 8px",
              borderRadius: "6px",
              background: "transparent",
              border: "1px solid var(--border-color)",
              color: "var(--text-secondary)",
              fontSize: "11px",
              cursor: "pointer",
            }}
          >
            {copied ? <Check size={12} style={{ color: "#10b981" }} /> : <Copy size={12} />}
            <span>{copied ? "Đã chép" : "Sao chép"}</span>
          </button>
        </div>
      </div>

      {/* Main Content Area */}
      <div style={{ flex: 1, overflowY: "auto", padding: "16px" }}>
        {isEditing ? (
          /* Raw Markdown Editor */
          <div style={{ height: "100%", display: "flex", flexDirection: "column" }}>
            <textarea
              value={docContent}
              onChange={handleTextChange}
              placeholder="Nhập nội dung Executive Brief..."
              style={{
                flex: 1,
                width: "100%",
                background: "var(--panel-bg)",
                color: "var(--text-primary)",
                border: "1px solid var(--border-color)",
                borderRadius: "8px",
                padding: "14px",
                fontFamily: "monospace",
                fontSize: "13px",
                lineHeight: "1.6",
                resize: "none",
                outline: "none",
              }}
            />
          </div>
        ) : (
          /* Structured Cards View (Brief Standard) */
          <div style={{ maxWidth: "860px", margin: "0 auto", display: "flex", flexDirection: "column", gap: "12px" }}>
            {/* House Rules Trust Banner */}
            <div
              style={{
                display: "flex",
                alignItems: "center",
                gap: "8px",
                padding: "8px 12px",
                borderRadius: "8px",
                background: "rgba(16, 185, 129, 0.08)",
                border: "1px solid rgba(16, 185, 129, 0.2)",
                fontSize: "11px",
                color: "#10b981",
              }}
            >
              <ShieldCheck size={14} style={{ flexShrink: 0 }} />
              <span>
                <strong>Quy tắc an toàn:</strong> Mọi thao tác đều ở chế độ Bản Thảo (Draft-only), Không đoán mò, Dữ liệu là Data.
              </span>
            </div>

            {/* 1. SHIPPED CARD */}
            <div
              style={{
                background: "var(--panel-bg)",
                border: "1px solid var(--border-color)",
                borderRadius: "10px",
                padding: "14px 16px",
                transition: "border-color 0.15s ease",
              }}
            >
              <div style={{ display: "flex", alignItems: "center", gap: "8px", marginBottom: "8px" }}>
                <span
                  style={{
                    background: "rgba(16, 185, 129, 0.15)",
                    color: "#10b981",
                    fontSize: "11px",
                    fontWeight: 700,
                    padding: "2px 8px",
                    borderRadius: "4px",
                    letterSpacing: "0.5px",
                  }}
                >
                  1. HOÀN THÀNH
                </span>
                <span style={{ fontSize: "12px", fontWeight: 600, color: "var(--text-primary)" }}>
                  Sản phẩm & kết quả đã bàn giao
                </span>
              </div>
              <div style={{ fontSize: "13px", color: "var(--text-secondary)", lineHeight: "1.6" }}>
                {sections.shipped ? (
                  <ReactMarkdown
                    remarkPlugins={[remarkGfm]}
                    components={{
                      a: ({ href, children }) => {
                        const targetKey = href?.startsWith("artifact:") ? href.replace("artifact:", "") : "";
                        return (
                          <button
                            type="button"
                            onClick={() => {
                              if (targetKey && onSelectTab) onSelectTab(targetKey);
                            }}
                            style={{
                              display: "inline-flex",
                              alignItems: "center",
                              gap: "3px",
                              padding: "1px 6px",
                              margin: "0 2px",
                              borderRadius: "4px",
                              background: "rgba(59, 130, 246, 0.15)",
                              border: "1px solid rgba(59, 130, 246, 0.3)",
                              color: "#60a5fa",
                              fontSize: "12px",
                              fontWeight: 600,
                              cursor: targetKey ? "pointer" : "default",
                            }}
                          >
                            <FileText size={11} />
                            <span>{children}</span>
                            <ArrowRight size={10} />
                          </button>
                        );
                      },
                      ul: ({ children }) => <ul style={{ paddingLeft: "18px", margin: "4px 0" }}>{children}</ul>,
                      li: ({ children }) => <li style={{ margin: "4px 0" }}>{children}</li>,
                    }}
                  >
                    {sections.shipped}
                  </ReactMarkdown>
                ) : (
                  <div style={{ fontStyle: "italic", color: "var(--text-secondary)" }}>
                    Không có sản phẩm mới hoàn thành.
                  </div>
                )}
              </div>
            </div>

            {/* 2. DECIDE TODAY CARD */}
            <div
              style={{
                background: "var(--panel-bg)",
                border: "1px solid rgba(245, 158, 11, 0.3)",
                borderRadius: "10px",
                padding: "14px 16px",
              }}
            >
              <div style={{ display: "flex", alignItems: "center", gap: "8px", marginBottom: "8px" }}>
                <span
                  style={{
                    background: "rgba(245, 158, 11, 0.15)",
                    color: "#f59e0b",
                    fontSize: "11px",
                    fontWeight: 700,
                    padding: "2px 8px",
                    borderRadius: "4px",
                    letterSpacing: "0.5px",
                  }}
                >
                  2. CẦN DUYỆT HÔM NAY
                </span>
                <span style={{ fontSize: "12px", fontWeight: 600, color: "var(--text-primary)" }}>
                  Quyết định cần bạn phê duyệt hôm nay
                </span>
              </div>
              <div style={{ fontSize: "13px", color: "var(--text-primary)", lineHeight: "1.6" }}>
                {parsedDecisions.length > 0 && parsedDecisions.some((d) => d.id) ? (
                  <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
                    {parsedDecisions.map((item, idx) => (
                      <div
                        key={item.id || idx}
                        style={{
                          display: "flex",
                          alignItems: "center",
                          justifyContent: "space-between",
                          padding: "8px 12px",
                          borderRadius: "6px",
                          background: "rgba(255, 255, 255, 0.03)",
                          border: "1px solid var(--border-color)",
                          gap: "10px",
                        }}
                      >
                        <span style={{ fontSize: "12px", flex: 1 }}>{item.cleanText}</span>
                        {item.id && (
                          <div style={{ display: "flex", alignItems: "center", gap: "6px", flexShrink: 0 }}>
                            <button
                              type="button"
                              onClick={() => handleResolveApproval(item.id!, "APPROVED")}
                              disabled={approvalLoading === item.id}
                              style={{
                                display: "flex",
                                alignItems: "center",
                                gap: "4px",
                                padding: "4px 9px",
                                borderRadius: "5px",
                                background: "#10b981",
                                border: "none",
                                color: "#ffffff",
                                fontSize: "11px",
                                fontWeight: 600,
                                cursor: "pointer",
                              }}
                            >
                              <CheckCircle2 size={12} />
                              <span>Phê duyệt</span>
                            </button>
                            <button
                              type="button"
                              onClick={() => handleResolveApproval(item.id!, "REJECTED")}
                              disabled={approvalLoading === item.id}
                              style={{
                                display: "flex",
                                alignItems: "center",
                                gap: "4px",
                                padding: "4px 8px",
                                borderRadius: "5px",
                                background: "rgba(239, 68, 68, 0.15)",
                                border: "1px solid rgba(239, 68, 68, 0.3)",
                                color: "#ef4444",
                                fontSize: "11px",
                                fontWeight: 500,
                                cursor: "pointer",
                              }}
                            >
                              <XCircle size={12} />
                              <span>Từ chối</span>
                            </button>
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                ) : (
                  <div style={{ color: "var(--text-secondary)", fontStyle: "italic" }}>
                    {sections.decide || "Không có hành động chờ duyệt. Đội ngũ tự hành an toàn."}
                  </div>
                )}
              </div>
            </div>

            {/* 3. BLOCKED CARD */}
            <div
              style={{
                background: "var(--panel-bg)",
                border: "1px solid var(--border-color)",
                borderRadius: "10px",
                padding: "14px 16px",
              }}
            >
              <div style={{ display: "flex", alignItems: "center", gap: "8px", marginBottom: "8px" }}>
                <span
                  style={{
                    background: "rgba(239, 68, 68, 0.15)",
                    color: "#ef4444",
                    fontSize: "11px",
                    fontWeight: 700,
                    padding: "2px 8px",
                    borderRadius: "4px",
                    letterSpacing: "0.5px",
                  }}
                >
                  3. ĐIỂM NGHẼN
                </span>
                <span style={{ fontSize: "12px", fontWeight: 600, color: "var(--text-primary)" }}>
                  Điểm nghẽn hoặc rào cản cần xử lý
                </span>
              </div>
              <div style={{ fontSize: "13px", color: "var(--text-secondary)", lineHeight: "1.6" }}>
                <ReactMarkdown remarkPlugins={[remarkGfm]}>
                  {sections.blocked || "Không có điểm nghẽn. Đội ngũ vận hành thông suốt."}
                </ReactMarkdown>
              </div>
            </div>

            {/* 4. SKIPPED CARD */}
            <div
              style={{
                background: "var(--panel-bg)",
                border: "1px solid var(--border-color)",
                borderRadius: "10px",
                padding: "14px 16px",
              }}
            >
              <div style={{ display: "flex", alignItems: "center", gap: "8px", marginBottom: "8px" }}>
                <span
                  style={{
                    background: "rgba(100, 116, 139, 0.15)",
                    color: "var(--text-secondary)",
                    fontSize: "11px",
                    fontWeight: 700,
                    padding: "2px 8px",
                    borderRadius: "4px",
                    letterSpacing: "0.5px",
                  }}
                >
                  4. TẠM HOÃN
                </span>
                <span style={{ fontSize: "12px", fontWeight: 600, color: "var(--text-primary)" }}>
                  Tác vụ tạm hoãn hoặc nằm ngoài phạm vi
                </span>
              </div>
              <div style={{ fontSize: "13px", color: "var(--text-secondary)", lineHeight: "1.6" }}>
                <ReactMarkdown remarkPlugins={[remarkGfm]}>
                  {sections.skipped || "Không có tác vụ bị bỏ qua ngoài phạm vi."}
                </ReactMarkdown>
              </div>
            </div>

            {/* 5. METRICS & OPERATING COST CARD */}
            <div
              style={{
                background: "var(--panel-bg)",
                border: "1px solid var(--border-color)",
                borderRadius: "10px",
                padding: "14px 16px",
              }}
            >
              <div style={{ display: "flex", alignItems: "center", gap: "8px", marginBottom: "8px" }}>
                <span
                  style={{
                    background: "rgba(99, 102, 241, 0.15)",
                    color: "#818cf8",
                    fontSize: "11px",
                    fontWeight: 700,
                    padding: "2px 8px",
                    borderRadius: "4px",
                    letterSpacing: "0.5px",
                  }}
                >
                  5. CHỈ SỐ HOẠT ĐỘNG
                </span>
                <span style={{ fontSize: "12px", fontWeight: 600, color: "var(--text-primary)" }}>
                  Tình trạng đội ngũ & chi phí vận hành
                </span>
              </div>
              <div style={{ fontSize: "12px", color: "var(--text-secondary)", lineHeight: "1.6" }}>
                <ReactMarkdown remarkPlugins={[remarkGfm]}>
                  {sections.metrics ||
                    "- Đội ngũ: Sẵn sàng trực tuyến\n- Quy tắc: 8 Immutable House Rules\n- Giới hạn: Dưới 300 từ"}
                </ReactMarkdown>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
