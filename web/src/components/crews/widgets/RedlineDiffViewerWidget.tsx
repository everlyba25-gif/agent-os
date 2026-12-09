"use client";

import React, { useState, useMemo } from "react";
import { GitCompare, Download, Copy, Check, CheckCircle2 } from "lucide-react";

interface RedlineDiffViewerWidgetProps {
  content: string;
  filename?: string;
  onApplyPatch?: () => void;
  canApply?: boolean;
}

interface DiffLine {
  type: "add" | "delete" | "context" | "header";
  oldLineNumber?: number;
  newLineNumber?: number;
  text: string;
}

export function RedlineDiffViewerWidget({
  content,
  filename = "diff.patch",
  onApplyPatch,
  canApply = false,
}: RedlineDiffViewerWidgetProps) {
  const [copied, setCopied] = useState(false);

  // Parse unified diff into structured lines
  const { lines, additions, deletions } = useMemo(() => {
    if (!content || !content.trim()) {
      return { lines: [], additions: 0, deletions: 0 };
    }

    const rawLines = content.split("\n");
    let adds = 0;
    let dels = 0;
    let oldNum = 0;
    let newNum = 0;

    const parsed: DiffLine[] = rawLines.map((line) => {
      if (line.startsWith("@@")) {
        // Parse chunk header @@ -old,len +new,len @@
        const match = line.match(/@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@/);
        if (match) {
          oldNum = parseInt(match[1], 10);
          newNum = parseInt(match[2], 10);
        }
        return { type: "header", text: line };
      }
      if (line.startsWith("+") && !line.startsWith("+++")) {
        adds++;
        const currentNew = newNum++;
        return { type: "add", newLineNumber: currentNew, text: line.substring(1) };
      }
      if (line.startsWith("-") && !line.startsWith("---")) {
        dels++;
        const currentOld = oldNum++;
        return { type: "delete", oldLineNumber: currentOld, text: line.substring(1) };
      }
      if (line.startsWith("---") || line.startsWith("+++") || line.startsWith("diff --git")) {
        return { type: "header", text: line };
      }
      // Context line
      const o = oldNum ? oldNum++ : undefined;
      const n = newNum ? newNum++ : undefined;
      return { type: "context", oldLineNumber: o, newLineNumber: n, text: line.startsWith(" ") ? line.substring(1) : line };
    });

    return { lines: parsed, additions: adds, deletions: dels };
  }, [content]);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(content);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (e) {
      // Fallback
    }
  };

  const handleDownload = () => {
    const blob = new Blob([content], { type: "text/plain;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename.endsWith(".patch") ? filename : `${filename}.patch`;
    link.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="tw-diff-card">
      {/* Header Bar */}
      <div className="tw-diff-header">
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <GitCompare size={14} style={{ color: '#06b6d4' }} />
          <span style={{ fontWeight: 600, color: 'var(--text-primary)' }}>{filename}</span>

          {/* Stats Badges */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginLeft: '6px', fontFamily: 'monospace', fontSize: '11px' }}>
            <span style={{
              padding: '1px 6px', borderRadius: '4px',
              background: 'rgba(34, 197, 94, 0.15)', color: '#16a34a',
              border: '1px solid rgba(34, 197, 94, 0.3)', fontWeight: 700
            }}>
              +{additions}
            </span>
            <span style={{
              padding: '1px 6px', borderRadius: '4px',
              background: 'rgba(239, 68, 68, 0.15)', color: '#dc2626',
              border: '1px solid rgba(239, 68, 68, 0.3)', fontWeight: 700
            }}>
              -{deletions}
            </span>
          </div>
        </div>

        {/* Action Buttons */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
          {canApply && onApplyPatch && (
            <button
              onClick={onApplyPatch}
              style={{
                display: 'flex', alignItems: 'center', gap: '4px',
                padding: '4px 10px', borderRadius: '6px', border: 'none',
                background: 'linear-gradient(135deg, #10b981, #059669)',
                color: '#fff', fontSize: '11px', fontWeight: 600, cursor: 'pointer'
              }}
            >
              <CheckCircle2 size={12} />
              <span>Áp dụng Patch</span>
            </button>
          )}

          <button
            onClick={handleCopy}
            style={{
              padding: '5px', borderRadius: '6px',
              border: '1px solid var(--border-color)', background: 'var(--panel-bg)',
              color: 'var(--text-secondary)', cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center'
            }}
            title="Sao chép toàn bộ diff"
          >
            {copied ? <Check size={12} style={{ color: '#10b981' }} /> : <Copy size={12} />}
          </button>

          <button
            onClick={handleDownload}
            style={{
              display: 'flex', alignItems: 'center', gap: '4px',
              padding: '4px 8px', borderRadius: '6px',
              border: '1px solid var(--border-color)', background: 'var(--panel-bg)',
              color: 'var(--text-secondary)', fontSize: '11px', fontWeight: 500, cursor: 'pointer'
            }}
          >
            <Download size={12} />
            <span>Tải Patch</span>
          </button>
        </div>
      </div>

      {/* Diff Table Viewer */}
      <div className="tw-diff-content">
        {lines.length === 0 ? (
          <div style={{ padding: '48px 0', textAlign: 'center', color: 'var(--text-secondary)', fontStyle: 'italic', fontSize: '13px' }}>
            Chưa có bản vá (diff/patch) nào được tạo.
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', width: '100%' }}>
            {lines.map((l, idx) => {
              if (l.type === "header") {
                return (
                  <div key={idx} className="tw-diff-line hunk">
                    <span className="tw-diff-line-num">...</span>
                    <span className="tw-diff-line-code">{l.text}</span>
                  </div>
                );
              }

              const isAdd = l.type === "add";
              const isDel = l.type === "delete";
              const lineClass = `tw-diff-line ${isAdd ? "added" : isDel ? "deleted" : ""}`;

              return (
                <div key={idx} className={lineClass}>
                  {/* Line Number Gutter */}
                  <span className="tw-diff-line-num">
                    {isDel ? l.oldLineNumber : isAdd ? l.newLineNumber : (l.newLineNumber || l.oldLineNumber || "")}
                  </span>

                  {/* Code Line with sign */}
                  <span className="tw-diff-line-code">
                    <span style={{ display: 'inline-block', width: '14px', fontWeight: 700, userSelect: 'none' }}>
                      {isAdd ? "+" : isDel ? "-" : " "}
                    </span>
                    <span>{l.text}</span>
                  </span>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
