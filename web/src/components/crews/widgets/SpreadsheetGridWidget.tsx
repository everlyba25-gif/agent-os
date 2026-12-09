"use client";

import React, { useState, useMemo } from "react";
import { Table, Download, Search, ArrowUpDown } from "lucide-react";

interface SpreadsheetGridWidgetProps {
  content: string;
  filename?: string;
  onSave?: (updatedContent: string) => void;
  readOnly?: boolean;
}

// Neutralize CSV Formula Injection (SEC-03)
export function sanitizeCSVCell(cell: string): string {
  if (!cell) return "";
  const trimmed = cell.trim();
  if (/^[=+\-@\t\r]/.test(trimmed)) {
    return `'${cell}`;
  }
  return cell;
}

export function sanitizeCSVContent(rawContent: string): string {
  if (!rawContent || !rawContent.trim()) return rawContent;
  const lines = rawContent.split("\n");
  const delimiter = lines[0].includes(";") ? ";" : ",";
  
  return lines.map((line) => {
    if (!line.trim()) return line;
    return line.split(delimiter).map((cell) => {
      const unquoted = cell.trim().replace(/^"|"$/g, "");
      const sanitized = sanitizeCSVCell(unquoted);
      return sanitized.includes(delimiter) || sanitized.includes('"') || sanitized.includes("'")
        ? `"${sanitized.replace(/"/g, '""')}"`
        : sanitized;
    }).join(delimiter);
  }).join("\n");
}

export function SpreadsheetGridWidget({
  content,
  filename = "data.csv",
  onSave,
  readOnly = false,
}: SpreadsheetGridWidgetProps) {
  const [searchTerm, setSearchTerm] = useState("");
  const [sortCol, setSortCol] = useState<number | null>(null);
  const [sortAsc, setSortAsc] = useState(true);

  // Parse CSV content into rows and headers
  const { headers, rows } = useMemo(() => {
    if (!content || !content.trim()) {
      return { headers: ["Cột 1", "Cột 2", "Cột 3"], rows: [] };
    }

    const lines = content.trim().split("\n").filter((l) => l.trim().length > 0);
    if (lines.length === 0) return { headers: [], rows: [] };

    // Simple CSV parser supporting comma and semicolon
    const delimiter = lines[0].includes(";") ? ";" : ",";
    const parseLine = (line: string) =>
      line.split(delimiter).map((c) => c.trim().replace(/^"|"$/g, ""));

    const hdrs = parseLine(lines[0]);
    const rws = lines.slice(1).map((l) => parseLine(l));
    return { headers: hdrs, rows: rws };
  }, [content]);

  // Filter and sort rows
  const displayRows = useMemo(() => {
    let result = [...rows];
    if (searchTerm.trim()) {
      const q = searchTerm.toLowerCase();
      result = result.filter((row) =>
        row.some((cell) => cell.toLowerCase().includes(q))
      );
    }
    if (sortCol !== null) {
      result.sort((a, b) => {
        const valA = a[sortCol] || "";
        const valB = b[sortCol] || "";
        const numA = parseFloat(valA.replace(/,/g, ""));
        const numB = parseFloat(valB.replace(/,/g, ""));
        if (!isNaN(numA) && !isNaN(numB)) {
          return sortAsc ? numA - numB : numB - numA;
        }
        return sortAsc ? valA.localeCompare(valB) : valB.localeCompare(valA);
      });
    }
    return result;
  }, [rows, searchTerm, sortCol, sortAsc]);

  // Compute column totals for numeric columns
  const columnTotals = useMemo(() => {
    const totals: { [colIdx: number]: number } = {};
    headers.forEach((_, idx) => {
      let isNumericCol = true;
      let sum = 0;
      let numericCount = 0;

      rows.forEach((row) => {
        const raw = (row[idx] || "").replace(/[,.₫$VND]/g, "").trim();
        if (raw === "") return;
        const num = parseFloat(raw);
        if (!isNaN(num)) {
          sum += num;
          numericCount++;
        } else {
          isNumericCol = false;
        }
      });

      if (isNumericCol && numericCount > 0) {
        totals[idx] = sum;
      }
    });
    return totals;
  }, [headers, rows]);

  const handleExportCSV = () => {
    const safeContent = sanitizeCSVContent(content);
    const blob = new Blob([safeContent], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.setAttribute("href", url);
    link.setAttribute("download", filename.endsWith(".csv") ? filename : `${filename}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  const handleSort = (idx: number) => {
    if (sortCol === idx) {
      setSortAsc(!sortAsc);
    } else {
      setSortCol(idx);
      setSortAsc(true);
    }
  };

  return (
    <div className="tw-spreadsheet-container">
      {/* Header Controls */}
      <div style={{
        display: 'flex', alignItems: 'center', justifyContent: 'space-between',
        padding: '10px 14px', borderBottom: '1px solid var(--border-color)',
        background: 'var(--hover-bg)', gap: '10px'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Table size={14} style={{ color: '#10b981' }} />
          <span style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-primary)' }}>{filename}</span>
          <span style={{
            fontSize: '11px', padding: '1px 6px', borderRadius: '10px',
            background: 'rgba(16, 185, 129, 0.12)', color: '#10b981',
            border: '1px solid rgba(16, 185, 129, 0.25)', fontWeight: 600
          }}>
            {rows.length} dòng
          </span>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <div style={{ position: 'relative', display: 'flex', alignItems: 'center' }}>
            <Search size={12} style={{ position: 'absolute', left: '8px', color: 'var(--text-secondary)' }} />
            <input
              type="text"
              placeholder="Tìm kiếm dòng..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              style={{
                fontSize: '11px', padding: '5px 8px 5px 26px', borderRadius: '6px',
                background: 'var(--bg-color)', border: '1px solid var(--border-color)',
                color: 'var(--text-primary)', outline: 'none', width: '160px'
              }}
            />
          </div>

          <button
            onClick={handleExportCSV}
            style={{
              display: 'flex', alignItems: 'center', gap: '4px',
              padding: '5px 10px', borderRadius: '6px',
              border: '1px solid var(--border-color)', background: 'var(--panel-bg)',
              color: 'var(--text-primary)', fontSize: '11px', fontWeight: 500, cursor: 'pointer'
            }}
            title="Tải xuống tệp CSV"
          >
            <Download size={12} />
            <span>Xuất CSV</span>
          </button>
        </div>
      </div>

      {/* Grid Table */}
      <div style={{ flex: 1, overflow: 'auto' }}>
        <table className="tw-grid-table">
          <thead>
            <tr>
              <th style={{ width: '40px', textAlign: 'center' }}>#</th>
              {headers.map((hdr, idx) => (
                <th key={idx} onClick={() => handleSort(idx)} style={{ cursor: 'pointer', userSelect: 'none' }}>
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '6px' }}>
                    <span>{hdr}</span>
                    <ArrowUpDown size={11} style={{ opacity: 0.6 }} />
                  </div>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {displayRows.length === 0 ? (
              <tr>
                <td colSpan={headers.length + 1} style={{ textAlign: 'center', padding: '36px 0', color: 'var(--text-secondary)', fontStyle: 'italic' }}>
                  Không có dữ liệu hiển thị hoặc không khớp với bộ lọc.
                </td>
              </tr>
            ) : (
              displayRows.map((row, rIdx) => (
                <tr key={rIdx}>
                  <td style={{ textAlign: 'center', color: 'var(--text-secondary)', userSelect: 'none' }}>
                    {rIdx + 1}
                  </td>
                  {headers.map((_, cIdx) => {
                    const cellVal = row[cIdx] || "";
                    const isNegative = cellVal.startsWith("-") || (cellVal.includes("(") && cellVal.includes(")"));
                    return (
                      <td
                        key={cIdx}
                        style={{
                          color: isNegative ? '#ef4444' : 'inherit',
                          fontWeight: isNegative ? 600 : 400
                        }}
                      >
                        {cellVal}
                      </td>
                    );
                  })}
                </tr>
              ))
            )}
          </tbody>

          {/* Footer Totals */}
          {Object.keys(columnTotals).length > 0 && (
            <tfoot style={{ background: 'var(--hover-bg)', position: 'sticky', bottom: 0, fontWeight: 700 }}>
              <tr>
                <td style={{ textAlign: 'center', color: 'var(--text-secondary)' }}>Σ</td>
                {headers.map((_, idx) => (
                  <td key={idx} style={{ color: '#10b981', fontFamily: 'monospace' }}>
                    {columnTotals[idx] !== undefined
                      ? columnTotals[idx].toLocaleString("vi-VN")
                      : ""}
                  </td>
                ))}
              </tr>
            </tfoot>
          )}
        </table>
      </div>
    </div>
  );
}
