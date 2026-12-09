"use client";

import React, { useMemo } from "react";
import { Award, CheckCircle2, XCircle, Download } from "lucide-react";

export interface ScorecardCriterion {
  id: string;
  name: string;
  weight: number; // e.g. 0.3 for 30%
  score: number;  // 1 to 10
  comment?: string;
}

interface ScorecardMatrixWidgetProps {
  content: string;
  filename?: string;
  onSave?: (updatedContent: string) => void;
}

export function ScorecardMatrixWidget({
  content,
  filename = "scorecard.json",
  onSave,
}: ScorecardMatrixWidgetProps) {
  // Parse candidate and criteria
  const { candidateName, roleTitle, criteria } = useMemo(() => {
    try {
      if (content && content.trim().startsWith("{")) {
        const parsed = JSON.parse(content);
        return {
          candidateName: parsed.candidate_name || parsed.title || "Ứng viên / Hồ sơ thẩm định",
          roleTitle: parsed.role_title || parsed.department || "Vị trí chuyên môn",
          criteria: (parsed.criteria || []) as ScorecardCriterion[],
        };
      }
    } catch (e) {
      // Fallback
    }

    return {
      candidateName: "Nguyễn Hoàng Nam",
      roleTitle: "Senior AI Systems Engineer",
      criteria: [
        { id: "c1", name: "Kiến trúc hệ thống & RAG / LLM Agent", weight: 0.35, score: 9.0, comment: "Nắm vững LangGraph, Vector DB, multi-agent containment" },
        { id: "c2", name: "Kỹ năng Backend Python / FastAPI & SQL", weight: 0.25, score: 8.5, comment: "Tối ưu hóa async I/O tốt, hiểu transaction SQLite/Postgres" },
        { id: "c3", name: "Tư duy giải quyết vấn đề & Tối ưu latency", weight: 0.20, score: 8.0, comment: "Phân tích root cause nhanh và có cấu trúc" },
        { id: "c4", name: "Kỹ năng giao tiếp & Văn hóa làm việc", weight: 0.20, score: 9.0, comment: "Chủ động, giao tiếp rõ ràng, tinh thần sở hữu cao" },
      ],
    };
  }, [content]);

  // Calculate weighted total score
  const totalScore = useMemo(() => {
    let sum = 0;
    let totalWeight = 0;
    criteria.forEach((c) => {
      sum += c.score * c.weight;
      totalWeight += c.weight;
    });
    return totalWeight > 0 ? (sum / totalWeight) : 0;
  }, [criteria]);

  const isPassed = totalScore >= 7.5;

  const handleExportJSON = () => {
    const data = {
      candidate_name: candidateName,
      role_title: roleTitle,
      total_score: totalScore.toFixed(2),
      verdict: isPassed ? "PASSED" : "FAILED",
      criteria: criteria,
    };
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename.endsWith(".json") ? filename : `${filename}.json`;
    link.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="tw-scorecard-container">
      {/* Top Header */}
      <div style={{
        display: 'flex', alignItems: 'center', justifyContent: 'space-between',
        padding: '12px 16px', borderBottom: '1px solid var(--border-color)',
        background: 'var(--hover-bg)', gap: '12px'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <Award size={16} style={{ color: '#f59e0b' }} />
          <div>
            <h3 style={{ margin: 0, fontSize: '13px', fontWeight: 700, color: 'var(--text-primary)' }}>{candidateName}</h3>
            <p style={{ margin: 0, fontSize: '11px', color: 'var(--text-secondary)' }}>{roleTitle}</p>
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <div style={{
            display: 'flex', alignItems: 'center', gap: '5px',
            padding: '3px 10px', borderRadius: '16px', fontSize: '11px', fontWeight: 600,
            background: isPassed ? 'rgba(16, 185, 129, 0.12)' : 'rgba(239, 68, 68, 0.12)',
            color: isPassed ? '#10b981' : '#ef4444',
            border: isPassed ? '1px solid rgba(16, 185, 129, 0.3)' : '1px solid rgba(239, 68, 68, 0.3)'
          }}>
            {isPassed ? (
              <>
                <CheckCircle2 size={13} />
                <span>ĐẠT CHUẨN (RECOMMENDED)</span>
              </>
            ) : (
              <>
                <XCircle size={13} />
                <span>CHƯA ĐẠT (REJECTED)</span>
              </>
            )}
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
            <span>Xuất Kết Quả</span>
          </button>
        </div>
      </div>

      {/* Main Scoring Overview Card */}
      <div style={{ padding: '12px 16px', borderBottom: '1px solid var(--border-color)', background: 'var(--panel-bg)' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '6px' }}>
          <span style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>Điểm tổng hợp trọng số:</span>
          <span style={{ fontSize: '13px', fontWeight: 700, fontFamily: 'monospace', color: isPassed ? '#10b981' : '#ef4444' }}>
            {totalScore.toFixed(2)} / 10.0
          </span>
        </div>
        <div style={{ width: '100%', height: '6px', borderRadius: '3px', background: 'var(--hover-bg)', overflow: 'hidden' }}>
          <div
            style={{
              height: '100%', width: `${Math.min(totalScore * 10, 100)}%`,
              background: isPassed ? 'linear-gradient(90deg, #10b981, #06b6d4)' : '#ef4444',
              transition: 'width 0.4s ease'
            }}
          />
        </div>
      </div>

      {/* Criteria Breakdown Table */}
      <div style={{ flex: 1, overflow: 'auto' }}>
        <table className="tw-scorecard-table">
          <thead>
            <tr>
              <th>Tiêu chí đánh giá</th>
              <th style={{ width: '80px', textAlign: 'center' }}>Trọng số</th>
              <th style={{ width: '90px', textAlign: 'center' }}>Điểm (1-10)</th>
              <th>Nhận xét chi tiết</th>
              <th style={{ width: '100px', textAlign: 'right' }}>Điểm quy đổi</th>
            </tr>
          </thead>
          <tbody>
            {criteria.map((c) => {
              const weightedPoints = c.score * c.weight;
              return (
                <tr key={c.id}>
                  <td style={{ fontWeight: 600 }}>{c.name}</td>
                  <td style={{ textAlign: 'center', color: 'var(--text-secondary)', fontFamily: 'monospace' }}>
                    {(c.weight * 100).toFixed(0)}%
                  </td>
                  <td style={{ textAlign: 'center' }}>
                    <span style={{
                      padding: '2px 8px', borderRadius: '4px',
                      fontFamily: 'monospace', fontWeight: 700,
                      background: 'var(--hover-bg)', border: '1px solid var(--border-color)',
                      color: 'var(--text-primary)'
                    }}>
                      {c.score.toFixed(1)}
                    </span>
                  </td>
                  <td style={{ color: 'var(--text-secondary)', fontStyle: 'italic', fontSize: '11px' }}>
                    {c.comment || "-"}
                  </td>
                  <td style={{ textAlign: 'right', fontFamily: 'monospace', fontWeight: 700, color: '#10b981' }}>
                    +{weightedPoints.toFixed(2)}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
