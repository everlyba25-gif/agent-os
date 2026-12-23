"use client";

import React, { useState, useEffect, useMemo, useCallback, useRef } from "react";
import {
  Table,
  Columns3,
  Award,
  BookOpen,
  GitCompare,
  Maximize2,
  Minimize2,
  RefreshCw,
  FileCode,
  Sunrise,
  FolderGit2,
  ChevronDown,
  X,
  PanelRightClose,
  ArrowLeft,
  FileText,
  Clock,
  Monitor
} from "lucide-react";
import { getApiUrl } from "../../utils/api";
import ComputerCanvasTab from "./ComputerCanvasTab";
import {
  SpreadsheetGridWidget,
  PipelineKanbanWidget,
  ScorecardMatrixWidget,
  RichDocEditorWidget,
  RedlineDiffViewerWidget,
  ExecutiveBriefWidget,
} from "./widgets";

export interface CanvasTabConfig {
  id?: string;
  tab_id?: string;
  label: string;
  widget_type: "spreadsheet" | "kanban" | "scorecard" | "rich_doc" | "code_diff" | "tasks" | "redline" | "executive_brief";
  artifact_key: string;
  icon?: string;
  description?: string;
  name?: string;
  size_bytes?: number;
  modified_at?: number;
}

export const getTabId = (tab: CanvasTabConfig): string => {
  return tab.id || tab.tab_id || tab.artifact_key || "";
};

export interface GoalFileItem {
  name: string;
  label: string;
  widget_type: "spreadsheet" | "kanban" | "scorecard" | "rich_doc" | "code_diff" | "tasks" | "redline" | "executive_brief";
  artifact_key: string;
  size_bytes?: number;
  modified_at?: number;
  source?: string;
}

interface AdaptiveWarRoomCanvasProps {
  crewId: string;
  goalId?: string;
  domainType?: string;
  refreshTrigger?: number;
  requestedTabId?: string;
  isExpanded?: boolean;
  onToggleExpand?: () => void;
  onClose?: () => void;
}

function formatFileSize(bytes?: number): string {
  if (!bytes || bytes <= 0) return "";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

// Fallback suggestions by domain when no files exist on disk
const DOMAIN_STARTER_FILES: Record<string, GoalFileItem[]> = {
  SOFTWARE_ENGINEERING: [
    { name: "specs.md", label: "Đặc Tả Kỹ Thuật (specs.md)", widget_type: "rich_doc", artifact_key: "specs" },
    { name: "diff.patch", label: "Bản Vá Mã Nguồn (diff.patch)", widget_type: "code_diff", artifact_key: "diff" },
    { name: "todos.json", label: "Danh Sách Nhiệm Vụ (todos.json)", widget_type: "kanban", artifact_key: "todos" },
    { name: "qa_audit.md", label: "Kiểm Định & An Toàn (qa_audit.md)", widget_type: "rich_doc", artifact_key: "audit" },
  ],
  FINANCE_ACCOUNTING: [
    { name: "reconciliation.csv", label: "Đối Soát Công Nợ (reconciliation.csv)", widget_type: "spreadsheet", artifact_key: "reconciliation" },
    { name: "specs.md", label: "Quy Chuẩn Tài Chính (specs.md)", widget_type: "rich_doc", artifact_key: "specs" },
    { name: "review_report.md", label: "Kiểm Toán & Thuế (review_report.md)", widget_type: "rich_doc", artifact_key: "audit" },
  ],
  HR_RECRUITMENT: [
    { name: "pipeline.json", label: "Phễu Tuyển Dụng (pipeline.json)", widget_type: "kanban", artifact_key: "pipeline" },
    { name: "scorecard.json", label: "Bảng Điểm Ứng Viên (scorecard.json)", widget_type: "scorecard", artifact_key: "scorecard" },
    { name: "specs.md", label: "Mô Tả Công Việc (specs.md)", widget_type: "rich_doc", artifact_key: "specs" },
  ],
  SALES_OUTBOUND: [
    { name: "pipeline.json", label: "Phễu Bán Hàng (pipeline.json)", widget_type: "kanban", artifact_key: "pipeline" },
    { name: "quotation_proposal.md", label: "Hồ Sơ Đề Xuất (quotation_proposal.md)", widget_type: "rich_doc", artifact_key: "specs" },
  ],
  WRITING_STUDIO: [
    { name: "draft.md", label: "Bản Thảo Nội Dung (draft.md)", widget_type: "rich_doc", artifact_key: "draft" },
    { name: "specs.md", label: "Dàn Ý & Cấu Trúc (specs.md)", widget_type: "rich_doc", artifact_key: "specs" },
  ],
};

export function AdaptiveWarRoomCanvas({
  crewId,
  goalId,
  domainType = "SOFTWARE_ENGINEERING",
  refreshTrigger,
  requestedTabId,
  isExpanded = false,
  onToggleExpand,
  onClose,
}: AdaptiveWarRoomCanvasProps) {
  // Primary view: "brief" for Morning Report, "files" for files mode, "computer" for Sandbox Screen/Terminal/Activity
  const [currentMode, setCurrentMode] = useState<"brief" | "files" | "computer">("brief");
  const [activeTabId, setActiveTabId] = useState<string>("brief");
  const [openFile, setOpenFile] = useState<GoalFileItem | null>(null);
  const [files, setFiles] = useState<GoalFileItem[]>([]);
  const [isFileMenuOpen, setIsFileMenuOpen] = useState(false);
  const [fileMenuPos, setFileMenuPos] = useState<{ top: number; left: number }>({ top: 0, left: 0 });
  const fileButtonRef = useRef<HTMLButtonElement>(null);

  const [artifactContents, setArtifactContents] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(false);
  const [, setSaving] = useState(false);

  const handleToggleFileMenu = () => {
    if (!isFileMenuOpen && fileButtonRef.current) {
      const rect = fileButtonRef.current.getBoundingClientRect();
      setFileMenuPos({
        top: rect.bottom + 6,
        left: Math.max(10, Math.min(rect.left, window.innerWidth - 340))
      });
    }
    setIsFileMenuOpen(prev => !prev);
  };

  // Fetch list of files for the active goal or crew
  const fetchFiles = useCallback(async () => {
    if (!crewId) return;
    try {
      const url = goalId
        ? `/api/v1/crews/${crewId}/goals/${goalId}/files`
        : `/api/v1/crews/${crewId}/files`;
      const res = await fetch(getApiUrl(url));
      if (res.ok) {
        const data = await res.json();
        if (data.files && Array.isArray(data.files)) {
          setFiles(data.files);
          return;
        }
      }
    } catch {
      // Fallback
    }

    if (!goalId) {
      const starters = DOMAIN_STARTER_FILES[domainType] || DOMAIN_STARTER_FILES["SOFTWARE_ENGINEERING"] || [];
      setFiles(starters);
    } else {
      setFiles([]);
    }
  }, [crewId, goalId, domainType]);

  useEffect(() => {
    fetchFiles();
  }, [fetchFiles, refreshTrigger]);

  // Synchronize when requestedTabId changes from parent (e.g. Chat link or Quick Jump)
  useEffect(() => {
    if (!requestedTabId) return;
    if (requestedTabId === "brief") {
      setCurrentMode("brief");
      setActiveTabId("brief");
      setOpenFile(null);
      return;
    }
    if (requestedTabId === "files") {
      setCurrentMode("files");
      setOpenFile(null);
      return;
    }
    if (requestedTabId === "computer") {
      setCurrentMode("computer");
      return;
    }

    setCurrentMode("files");
    // Match with current files
    const matched = files.find(
      (f) => f.artifact_key === requestedTabId || f.name.toLowerCase() === requestedTabId.toLowerCase() || f.name.toLowerCase().includes(requestedTabId.toLowerCase())
    ) || (DOMAIN_STARTER_FILES[domainType] || []).find((f) => f.artifact_key === requestedTabId || f.name.toLowerCase() === requestedTabId.toLowerCase());

    if (matched) {
      setOpenFile(matched);
      setActiveTabId(matched.artifact_key || matched.name);
    } else {
      // Dynamic fallback for any newly created file not yet in files list
      const ext = requestedTabId.split('.').pop()?.toLowerCase();
      let widget_type: GoalFileItem["widget_type"] = "rich_doc";
      if (ext === "patch" || ext === "diff") widget_type = "code_diff";
      else if (ext === "csv" || ext === "tsv") widget_type = "spreadsheet";
      else if (ext === "json") widget_type = "kanban";

      const syntheticItem: GoalFileItem = {
        name: requestedTabId,
        label: requestedTabId,
        widget_type: widget_type,
        artifact_key: requestedTabId
      };
      setOpenFile(syntheticItem);
      setActiveTabId(requestedTabId);
    }
  }, [requestedTabId, files, domainType]);

  // Determine active tab configuration
  const activeTab: CanvasTabConfig = useMemo(() => {
    if (activeTabId === "brief" || !openFile) {
      return {
        id: "brief",
        tab_id: "brief",
        label: "Báo Cáo Sáng",
        widget_type: "executive_brief",
        artifact_key: "brief",
      };
    }
    return {
      id: openFile.artifact_key,
      tab_id: openFile.artifact_key,
      label: openFile.label,
      widget_type: openFile.widget_type,
      artifact_key: openFile.artifact_key,
      name: openFile.name,
    };
  }, [activeTabId, openFile]);

  // Lazy-load artifact for the active tab
  const fetchActiveArtifact = useCallback(async (artifactKey: string) => {
    if (!crewId || !artifactKey || artifactKey === "brief") return;
    setLoading(true);
    try {
      const url = goalId
        ? `/api/v1/crews/${crewId}/goals/${goalId}/artifacts/${artifactKey}`
        : `/api/v1/crews/${crewId}/artifacts/${artifactKey}`;
      const res = await fetch(getApiUrl(url));
      if (res.ok) {
        const data = await res.json();
        setArtifactContents((prev) => ({
          ...prev,
          [artifactKey]: data.content || "",
        }));
      }
    } catch {
      // ignore
    } finally {
      setLoading(false);
    }
  }, [crewId, goalId]);

  useEffect(() => {
    if (activeTab?.artifact_key) {
      fetchActiveArtifact(activeTab.artifact_key);
    }
  }, [fetchActiveArtifact, activeTab?.artifact_key, refreshTrigger]);

  const currentContent = useMemo(() => {
    if (!activeTab) return "";
    return artifactContents[activeTab.artifact_key] || "";
  }, [activeTab, artifactContents]);

  const handleSaveContent = async (updated: string) => {
    if (!crewId || !activeTab) return;
    setSaving(true);
    try {
      const url = goalId
        ? `/api/v1/crews/${crewId}/goals/${goalId}/artifacts/${activeTab.artifact_key}`
        : `/api/v1/crews/${crewId}/artifacts/${activeTab.artifact_key}`;
      await fetch(getApiUrl(url), {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ content: updated }),
      });
      setArtifactContents((prev) => ({
        ...prev,
        [activeTab.artifact_key]: updated,
      }));
    } catch {
      // ignore
    } finally {
      setSaving(false);
    }
  };

  const renderTabIcon = (widgetType: string) => {
    switch (widgetType) {
      case "executive_brief":
        return <Sunrise size={13} style={{ color: "#f59e0b" }} />;
      case "spreadsheet":
        return <Table size={13} style={{ color: "#10b981" }} />;
      case "kanban":
        return <Columns3 size={13} style={{ color: "#a855f7" }} />;
      case "scorecard":
        return <Award size={13} style={{ color: "#f59e0b" }} />;
      case "rich_doc":
        return <BookOpen size={13} style={{ color: "#3b82f6" }} />;
      case "code_diff":
      case "redline":
        return <GitCompare size={13} style={{ color: "#06b6d4" }} />;
      default:
        return <FileCode size={13} style={{ color: "var(--text-secondary)" }} />;
    }
  };

  const renderActiveWidget = () => {
    if (!activeTab) return null;

    switch (activeTab.widget_type) {
      case "executive_brief":
        return (
          <ExecutiveBriefWidget
            crewId={crewId}
            goalId={goalId}
            content={currentContent}
            onSave={handleSaveContent}
            onSelectTab={(tabId) => {
              if (tabId === "brief") {
                setActiveTabId("brief");
                setOpenFile(null);
              } else {
                const matched = files.find((f) => f.artifact_key === tabId);
                if (matched) {
                  setOpenFile(matched);
                  setActiveTabId(matched.artifact_key);
                }
              }
            }}
            onRefresh={() => fetchActiveArtifact(activeTab.artifact_key)}
          />
        );
      case "spreadsheet":
        return (
          <SpreadsheetGridWidget
            content={currentContent}
            filename={openFile?.name || `${activeTab.artifact_key}.csv`}
            onSave={handleSaveContent}
          />
        );
      case "kanban":
        return (
          <PipelineKanbanWidget
            content={currentContent}
            filename={openFile?.name || `${activeTab.artifact_key}.json`}
            domainType={domainType}
            crewId={crewId}
            goalId={goalId}
            onSave={handleSaveContent}
          />
        );
      case "scorecard":
        return (
          <ScorecardMatrixWidget
            content={currentContent}
            filename={openFile?.name || `${activeTab.artifact_key}.json`}
            onSave={handleSaveContent}
          />
        );
      case "rich_doc":
        return (
          <RichDocEditorWidget
            content={currentContent}
            filename={openFile?.name || `${activeTab.artifact_key}.md`}
            onSave={handleSaveContent}
          />
        );
      case "code_diff":
      case "redline":
        return (
          <RedlineDiffViewerWidget
            content={currentContent}
            filename={openFile?.name || `${activeTab.artifact_key}.patch`}
          />
        );
      default:
        return (
          <RichDocEditorWidget
            content={currentContent}
            filename={openFile?.name || `${activeTab.artifact_key}.md`}
            onSave={handleSaveContent}
          />
        );
    }
  };

  return (
    <div className="tw-canvas-container" style={{ display: 'flex', flexDirection: 'column', height: '100%', width: '100%', overflow: 'hidden', background: 'var(--panel-bg)' }}>
      {/* Top Header: Có button "Báo cáo" và "Files" theo yêu cầu */}
      <div style={{
        height: '46px',
        minHeight: '46px',
        padding: '0 12px',
        borderBottom: '1px solid var(--border-subtle, rgba(255,255,255,0.06))',
        background: 'var(--header-bg, var(--panel-bg))',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        gap: '8px',
        flexShrink: 0
      }}>
        {/* Left: Nút thu hẹp panel & 2 button Báo cáo, Files */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flex: 1, minWidth: 0 }}>
          {onClose && (
            <button
              type="button"
              onClick={onClose}
              title="Thu hẹp panel"
              style={{
                width: '28px', height: '28px', borderRadius: '7px', border: 'none',
                background: 'transparent', color: 'var(--text-secondary)', cursor: 'pointer',
                display: 'flex', alignItems: 'center', justifyContent: 'center',
                transition: 'all 0.15s ease'
              }}
              onMouseEnter={e => { e.currentTarget.style.color = 'var(--text-primary)'; e.currentTarget.style.background = 'var(--hover-bg)'; }}
              onMouseLeave={e => { e.currentTarget.style.color = 'var(--text-secondary)'; e.currentTarget.style.background = 'transparent'; }}
            >
              <PanelRightClose size={15} />
            </button>
          )}

          {/* Button "Báo cáo" */}
          <button
            type="button"
            onClick={() => {
              setCurrentMode("brief");
              setActiveTabId("brief");
              setOpenFile(null);
            }}
            style={{
              display: 'inline-flex', alignItems: 'center', gap: '6px',
              padding: '5px 12px', borderRadius: '8px',
              fontSize: '0.82rem', fontWeight: 600,
              cursor: 'pointer', border: 'none',
              background: currentMode === "brief" ? 'rgba(245, 158, 11, 0.16)' : 'transparent',
              color: currentMode === "brief" ? '#f59e0b' : 'var(--text-secondary)',
              transition: 'all 0.15s ease'
            }}
            onMouseEnter={e => {
              if (currentMode !== 'brief') e.currentTarget.style.background = 'var(--hover-bg)';
            }}
            onMouseLeave={e => {
              if (currentMode !== 'brief') e.currentTarget.style.background = 'transparent';
            }}
            title="Xem Báo Cáo Sáng / Executive Brief"
          >
            <Sunrise size={14} style={{ color: '#f59e0b' }} />
            <span>Báo cáo</span>
          </button>

          {/* Button "Files" */}
          <button
            type="button"
            onClick={() => {
              setCurrentMode("files");
            }}
            style={{
              display: 'inline-flex', alignItems: 'center', gap: '6px',
              padding: '5px 12px', borderRadius: '8px',
              fontSize: '0.82rem', fontWeight: 600,
              cursor: 'pointer', border: 'none',
              background: currentMode === "files" ? 'rgba(99, 102, 241, 0.16)' : 'transparent',
              color: currentMode === "files" ? '#818cf8' : 'var(--text-secondary)',
              transition: 'all 0.15s ease'
            }}
            onMouseEnter={e => {
              if (currentMode !== 'files') e.currentTarget.style.background = 'var(--hover-bg)';
            }}
            onMouseLeave={e => {
              if (currentMode !== 'files') e.currentTarget.style.background = 'transparent';
            }}
            title="Xem danh sách Files kết quả do các bots tạo ra"
          >
            <FolderGit2 size={14} style={{ color: '#818cf8' }} />
            <span>Files ({files.length})</span>
          </button>

          {/* Button "Computer" */}
          <button
            type="button"
            onClick={() => {
              setCurrentMode("computer");
            }}
            style={{
              display: 'inline-flex', alignItems: 'center', gap: '6px',
              padding: '5px 12px', borderRadius: '8px',
              fontSize: '0.82rem', fontWeight: 600,
              cursor: 'pointer', border: 'none',
              background: currentMode === "computer" ? 'rgba(16, 185, 129, 0.16)' : 'transparent',
              color: currentMode === "computer" ? '#10b981' : 'var(--text-secondary)',
              transition: 'all 0.15s ease'
            }}
            title="Xem màn hình, terminal và hoạt động của Computer sandbox"
          >
            <Monitor size={14} style={{ color: '#10b981' }} />
            <span>Computer</span>
          </button>
        </div>

        {/* Right: Controls (Refresh, Maximize) */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '4px', flexShrink: 0 }}>
          <button
            type="button"
            onClick={() => {
              fetchFiles();
              if (activeTab?.artifact_key) fetchActiveArtifact(activeTab.artifact_key);
            }}
            disabled={loading}
            style={{
              width: '28px', height: '28px', borderRadius: '6px', border: 'none',
              background: 'transparent', color: 'var(--text-secondary)', cursor: 'pointer',
              display: 'flex', alignItems: 'center', justifyContent: 'center',
              transition: 'all 0.15s ease'
            }}
            onMouseEnter={e => {
              e.currentTarget.style.color = 'var(--text-primary)';
              e.currentTarget.style.background = 'var(--hover-bg)';
            }}
            onMouseLeave={e => {
              e.currentTarget.style.color = 'var(--text-secondary)';
              e.currentTarget.style.background = 'transparent';
            }}
            title="Làm mới dữ liệu Báo cáo & Files"
          >
            <RefreshCw size={13} style={{ animation: loading ? 'spin 1s linear infinite' : 'none', color: loading ? '#10b981' : 'inherit' }} />
          </button>

          {onToggleExpand && (
            <button
              type="button"
              onClick={onToggleExpand}
              style={{
                width: '28px', height: '28px', borderRadius: '6px', border: 'none',
                background: isExpanded ? 'rgba(99, 102, 241, 0.12)' : 'transparent',
                color: isExpanded ? '#818cf8' : 'var(--text-secondary)', cursor: 'pointer',
                display: 'flex', alignItems: 'center', justifyContent: 'center',
                transition: 'all 0.15s ease'
              }}
              onMouseEnter={e => {
                e.currentTarget.style.color = isExpanded ? '#818cf8' : 'var(--text-primary)';
                e.currentTarget.style.background = isExpanded ? 'rgba(99, 102, 241, 0.18)' : 'var(--hover-bg)';
              }}
              onMouseLeave={e => {
                e.currentTarget.style.color = isExpanded ? '#818cf8' : 'var(--text-secondary)';
                e.currentTarget.style.background = isExpanded ? 'rgba(99, 102, 241, 0.12)' : 'transparent';
              }}
              title={isExpanded ? "Thu nhỏ War Room" : "Phóng to toàn màn hình"}
            >
              {isExpanded ? <Minimize2 size={13} /> : <Maximize2 size={13} />}
            </button>
          )}
        </div>
      </div>

      {/* Main Content Area */}
      <div style={{ flex: 1, minHeight: 0, overflow: 'hidden', display: 'flex', flexDirection: 'column' }}>
        {currentMode === "computer" ? (
          <ComputerCanvasTab agentId={crewId} />
        ) : currentMode === "brief" ? (
          /* Chế độ Báo cáo (Executive Brief) */
          <div style={{ flex: 1, height: '100%', overflow: 'hidden' }}>
            {renderActiveWidget()}
          </div>
        ) : (
          /* Chế độ Files */
          openFile ? (
            /* Khi đang mở 1 file cụ thể */
            <div style={{ display: 'flex', flexDirection: 'column', height: '100%', width: '100%', overflow: 'hidden' }}>
              {/* Sub-header thanh điều hướng file */}
              <div style={{
                height: '36px',
                minHeight: '36px',
                padding: '0 12px',
                background: 'rgba(0, 0, 0, 0.02)',
                borderBottom: '1px solid var(--border-subtle, rgba(255,255,255,0.06))',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                fontSize: '0.78rem'
              }}>
                <button
                  type="button"
                  onClick={() => setOpenFile(null)}
                  style={{
                    display: 'inline-flex', alignItems: 'center', gap: '5px',
                    background: 'none', border: 'none', color: '#818cf8',
                    cursor: 'pointer', fontWeight: 600, fontSize: '0.78rem', padding: 0
                  }}
                  onMouseEnter={e => e.currentTarget.style.textDecoration = 'underline'}
                  onMouseLeave={e => e.currentTarget.style.textDecoration = 'none'}
                >
                  <ArrowLeft size={13} />
                  <span>Danh sách Files</span>
                </button>

                <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                  {renderTabIcon(openFile.widget_type)}
                  <span style={{ fontWeight: 700, color: 'var(--text-primary)' }}>{openFile.name}</span>
                  {openFile.size_bytes ? (
                    <span style={{ color: 'var(--text-secondary)', fontSize: '0.7rem' }}>
                      ({formatFileSize(openFile.size_bytes)})
                    </span>
                  ) : null}
                </div>

                <button
                  type="button"
                  onClick={() => setOpenFile(null)}
                  style={{
                    background: 'none', border: 'none', color: 'var(--text-secondary)',
                    cursor: 'pointer', padding: '2px', display: 'flex', alignItems: 'center'
                  }}
                  title="Đóng xem file"
                >
                  <X size={14} />
                </button>
              </div>

              {/* Trình xem file tương ứng */}
              <div style={{ flex: 1, minHeight: 0, overflow: 'hidden' }}>
                {renderActiveWidget()}
              </div>
            </div>
          ) : (
            /* Danh sách các files kết quả do các bot tạo ra */
            <div className="hover-scroll-container" style={{ flex: 1, padding: '16px', display: 'flex', flexDirection: 'column', gap: '12px' }}>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '4px' }}>
                <h4 style={{ margin: 0, fontSize: '0.88rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                  Kết quả mục tiêu do các bot tạo ra ({files.length})
                </h4>
                <span style={{ fontSize: '0.72rem', color: 'var(--text-secondary)' }}>
                  Nhấp file để xem nội dung
                </span>
              </div>

              {files.length === 0 ? (
                <div style={{
                  padding: '36px 20px',
                  borderRadius: '12px',
                  border: '1px dashed var(--border-color)',
                  textAlign: 'center',
                  color: 'var(--text-secondary)',
                  fontSize: '0.82rem'
                }}>
                  <FileText size={28} style={{ color: '#818cf8', opacity: 0.7, margin: '0 auto 10px auto' }} />
                  <p style={{ margin: '0 0 6px 0', fontWeight: 600, color: 'var(--text-primary)' }}>
                    Chưa có tệp tin nào cho mục tiêu này
                  </p>
                  <p style={{ margin: 0, fontSize: '0.76rem', lineHeight: 1.5 }}>
                    Khi các bot thực thi (Senior Dev, Tech Lead, QA Reviewer), các file như <code>specs.md</code>, <code>diff.patch</code>, <code>qa_audit.md</code> sẽ tự động xuất hiện tại đây.
                  </p>
                </div>
              ) : (
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(260px, 1fr))', gap: '10px' }}>
                  {files.map((file) => (
                    <div
                      key={file.name}
                      onClick={() => {
                        setOpenFile(file);
                        setActiveTabId(file.artifact_key || file.name);
                      }}
                      style={{
                        padding: '12px',
                        borderRadius: '10px',
                        background: 'var(--card-bg, rgba(255, 255, 255, 0.04))',
                        border: '1px solid var(--border-subtle, rgba(255, 255, 255, 0.08))',
                        cursor: 'pointer',
                        display: 'flex',
                        alignItems: 'flex-start',
                        gap: '10px',
                        transition: 'all 0.15s ease',
                        boxShadow: '0 1px 4px rgba(0,0,0,0.03)'
                      }}
                      onMouseEnter={e => {
                        e.currentTarget.style.borderColor = '#818cf8';
                        e.currentTarget.style.background = 'var(--hover-bg, rgba(99, 102, 241, 0.06))';
                        e.currentTarget.style.transform = 'translateY(-1px)';
                      }}
                      onMouseLeave={e => {
                        e.currentTarget.style.borderColor = 'var(--border-subtle, rgba(255, 255, 255, 0.08))';
                        e.currentTarget.style.background = 'var(--card-bg, rgba(255, 255, 255, 0.04))';
                        e.currentTarget.style.transform = 'translateY(0)';
                      }}
                    >
                      <div style={{
                        width: '32px', height: '32px', borderRadius: '8px',
                        background: 'rgba(99, 102, 241, 0.12)',
                        display: 'flex', alignItems: 'center', justifyContent: 'center',
                        flexShrink: 0
                      }}>
                        {renderTabIcon(file.widget_type)}
                      </div>

                      <div style={{ flex: 1, minWidth: 0 }}>
                        <div style={{
                          fontSize: '0.84rem', fontWeight: 700, color: 'var(--text-primary)',
                          overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap'
                        }}>
                          {file.name}
                        </div>
                        <div style={{
                          fontSize: '0.72rem', color: 'var(--text-secondary)', marginTop: '2px',
                          overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap'
                        }}>
                          {file.label !== file.name ? file.label.replace(`(${file.name})`, '').trim() : file.widget_type}
                        </div>
                        {file.size_bytes ? (
                          <div style={{ fontSize: '0.68rem', color: '#10b981', marginTop: '4px', fontWeight: 600 }}>
                            {formatFileSize(file.size_bytes)}
                          </div>
                        ) : null}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )
        )}
      </div>
    </div>
  );
}

export default AdaptiveWarRoomCanvas;
