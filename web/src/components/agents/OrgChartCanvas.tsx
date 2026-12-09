'use client';

import React, { useState, useRef } from 'react';
import {
  Users,
  Bot,
  UserCheck,
  Crown,
  Plus,
  Edit3,
  ZoomIn,
  ZoomOut,
  Maximize2,
  RotateCcw,
  ChevronDown,
  ChevronUp,
  Cpu,
  Shield,
  Sparkles,
  Layers
} from 'lucide-react';

export interface EmployeeNode {
  id: string;
  name: string;
  avatar: string;
  role_title: string;
  department: string;
  reports_to?: string;
  is_human: number | boolean;
  soul_markdown?: string;
  input_expectation?: string;
  output_standards?: string;
  allowed_tools?: string[];
  allowed_skills?: string[];
  execution_mode?: string;
  llm_provider?: string;
  model?: string;
  fallback_model?: string;
  temperature?: number;
  max_iterations?: number;
  token_budget_per_task?: number;
  require_human_approval?: number | boolean;
  subordinates?: EmployeeNode[];
}

interface OrgChartCanvasProps {
  data: EmployeeNode[];
  onEditEmployee: (emp: EmployeeNode) => void;
  onAddSubordinate: (parentEmp: EmployeeNode) => void;
}

const DEPT_COLORS: Record<string, { bg: string; text: string; border: string; accent: string }> = {
  Leadership: { bg: 'rgba(99, 102, 241, 0.1)', text: '#6366f1', border: '#6366f1', accent: '#4f46e5' },
  Product: { bg: 'rgba(245, 158, 11, 0.1)', text: '#d97706', border: '#f59e0b', accent: '#d97706' },
  Engineering: { bg: 'rgba(59, 130, 246, 0.1)', text: '#2563eb', border: '#3b82f6', accent: '#1d4ed8' },
  QA: { bg: 'rgba(244, 63, 94, 0.1)', text: '#e11d48', border: '#f43f5e', accent: '#be123c' },
  Research: { bg: 'rgba(139, 92, 246, 0.1)', text: '#7c3aed', border: '#8b5cf6', accent: '#6d28d9' },
  Marketing: { bg: 'rgba(16, 185, 129, 0.1)', text: '#059669', border: '#10b981', accent: '#047857' },
  Default: { bg: 'rgba(107, 114, 128, 0.1)', text: '#4b5563', border: '#9ca3af', accent: '#4b5563' }
};

export default function OrgChartCanvas({ data, onEditEmployee, onAddSubordinate }: OrgChartCanvasProps) {
  const [zoom, setZoom] = useState(0.95);
  const [collapsedNodes, setCollapsedNodes] = useState<Record<string, boolean>>({});
  const [pan, setPan] = useState({ x: 0, y: 20 });
  const [isDragging, setIsDragging] = useState(false);
  const [dragStart, setDragStart] = useState({ x: 0, y: 0 });
  const containerRef = useRef<HTMLDivElement>(null);

  const toggleCollapse = (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    setCollapsedNodes(prev => ({ ...prev, [id]: !prev[id] }));
  };

  const handleMouseDown = (e: React.MouseEvent) => {
    if ((e.target as HTMLElement).closest('.org-node-card') || (e.target as HTMLElement).closest('.canvas-control-btn')) {
      return;
    }
    setIsDragging(true);
    setDragStart({ x: e.clientX - pan.x, y: e.clientY - pan.y });
  };

  const handleMouseMove = (e: React.MouseEvent) => {
    if (!isDragging) return;
    setPan({
      x: e.clientX - dragStart.x,
      y: e.clientY - dragStart.y
    });
  };

  const handleMouseUp = () => setIsDragging(false);

  const handleWheel = (e: React.WheelEvent) => {
    if (e.ctrlKey || e.metaKey) {
      // Zoom with Ctrl + Wheel
      e.preventDefault();
      const zoomDelta = e.deltaY > 0 ? -0.08 : 0.08;
      setZoom(z => Math.min(Math.max(z + zoomDelta, 0.4), 1.8));
    } else {
      // Pan with normal wheel
      setPan(p => ({
        x: p.x - e.deltaX * 0.8,
        y: p.y - e.deltaY * 0.8
      }));
    }
  };

  const handleZoomIn = () => setZoom(z => Math.min(z + 0.15, 1.8));
  const handleZoomOut = () => setZoom(z => Math.max(z - 0.15, 0.4));
  const handleResetZoom = () => {
    setZoom(0.95);
    setPan({ x: 0, y: 20 });
  };

  // Compute summary metrics
  const countMetrics = (nodes: EmployeeNode[]) => {
    let total = 0;
    let ai = 0;
    let human = 0;
    const depts = new Set<string>();

    const traverse = (list: EmployeeNode[]) => {
      if (!Array.isArray(list)) return;
      for (const n of list) {
        total++;
        if (n.is_human) human++;
        else ai++;
        if (n.department) depts.add(n.department);
        if (n.subordinates?.length) traverse(n.subordinates);
      }
    };
    if (Array.isArray(nodes)) {
      traverse(nodes);
    }
    return { total, ai, human, deptCount: depts.size };
  };

  const metrics = countMetrics(data);

  // Render individual tree branch recursively
  const renderTreeNode = (node: EmployeeNode, isRoot = false) => {
    const isHuman = Boolean(node.is_human);
    const subordinates = node.subordinates || [];
    const hasSubordinates = subordinates.length > 0;
    const isCollapsed = Boolean(collapsedNodes[node.id]);
    const deptStyle = DEPT_COLORS[node.department] || DEPT_COLORS.Default;

    return (
      <div
        key={node.id}
        style={{
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          position: 'relative'
        }}
      >
        {/* Node Card */}
        <div
          className="org-node-card"
          onClick={() => onEditEmployee(node)}
          style={{
            width: '290px',
            background: 'var(--card-bg, #ffffff)',
            border: isHuman ? '2px solid #6366f1' : '1px solid var(--border-color, #e1e4e8)',
            borderRadius: '12px',
            boxShadow: isHuman
              ? '0 6px 18px rgba(99, 102, 241, 0.15)'
              : '0 4px 14px rgba(0, 0, 0, 0.06)',
            cursor: 'pointer',
            position: 'relative',
            overflow: 'visible',
            transition: 'transform 0.15s ease, box-shadow 0.15s ease',
            zIndex: 2
          }}
          onMouseEnter={e => {
            e.currentTarget.style.transform = 'translateY(-2px)';
            e.currentTarget.style.boxShadow = '0 8px 22px rgba(0,0,0,0.12)';
          }}
          onMouseLeave={e => {
            e.currentTarget.style.transform = 'translateY(0)';
            e.currentTarget.style.boxShadow = isHuman
              ? '0 6px 18px rgba(99, 102, 241, 0.15)'
              : '0 4px 14px rgba(0, 0, 0, 0.06)';
          }}
        >
          {/* Top colored accent bar */}
          <div
            style={{
              height: '4px',
              borderTopLeftRadius: '10px',
              borderTopRightRadius: '10px',
              background: deptStyle.accent
            }}
          />

          <div style={{ padding: '14px 16px' }}>
            {/* Header: Avatar, Name & Type Badge */}
            <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
              <div
                style={{
                  width: '44px',
                  height: '44px',
                  borderRadius: '12px',
                  background: isHuman ? 'rgba(99, 102, 241, 0.1)' : 'rgba(0, 0, 0, 0.04)',
                  border: `1px solid ${isHuman ? '#6366f1' : 'var(--border-color, #e1e4e8)'}`,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  fontSize: '1.5rem',
                  flexShrink: 0
                }}
              >
                {node.avatar || (isHuman ? '👤' : '🤖')}
              </div>

              <div style={{ flex: 1, minWidth: 0 }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
                  <span
                    style={{
                      fontWeight: 700,
                      fontSize: '0.92rem',
                      color: 'var(--text-primary)',
                      whiteSpace: 'nowrap',
                      overflow: 'hidden',
                      textOverflow: 'ellipsis'
                    }}
                    title={node.name}
                  >
                    {node.name}
                  </span>
                  {isHuman ? (
                    <span
                      style={{
                        display: 'inline-flex',
                        alignItems: 'center',
                        gap: '3px',
                        fontSize: '0.65rem',
                        padding: '2px 7px',
                        background: '#6366f1',
                        color: '#fff',
                        borderRadius: '12px',
                        fontWeight: 700,
                        letterSpacing: '0.3px'
                      }}
                    >
                      <Crown size={11} /> FOUNDER
                    </span>
                  ) : (
                    <span
                      style={{
                        display: 'inline-flex',
                        alignItems: 'center',
                        gap: '3px',
                        fontSize: '0.65rem',
                        padding: '2px 7px',
                        background: 'rgba(14, 165, 233, 0.12)',
                        color: '#0284c7',
                        border: '1px solid rgba(14, 165, 233, 0.3)',
                        borderRadius: '12px',
                        fontWeight: 600
                      }}
                    >
                      <Bot size={11} /> AI AGENT
                    </span>
                  )}
                </div>

                <div
                  style={{
                    fontSize: '0.8rem',
                    color: 'var(--text-secondary)',
                    marginTop: '2px',
                    whiteSpace: 'nowrap',
                    overflow: 'hidden',
                    textOverflow: 'ellipsis'
                  }}
                  title={node.role_title}
                >
                  {node.role_title}
                </div>
              </div>
            </div>

            {/* Middle: Department tag & Model tag */}
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginTop: '12px', flexWrap: 'wrap' }}>
              <span
                style={{
                  fontSize: '0.72rem',
                  padding: '2px 8px',
                  background: deptStyle.bg,
                  color: deptStyle.text,
                  border: `1px solid ${deptStyle.border}40`,
                  borderRadius: '6px',
                  fontWeight: 600
                }}
              >
                {node.department || 'General'}
              </span>

              {!isHuman && node.model && (
                <span
                  style={{
                    fontSize: '0.72rem',
                    padding: '2px 8px',
                    background: 'rgba(0, 0, 0, 0.04)',
                    color: 'var(--text-secondary)',
                    border: '1px solid var(--border-color)',
                    borderRadius: '6px',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '4px'
                  }}
                  title={`Model: ${node.model}`}
                >
                  <Cpu size={11} />
                  {node.model.split('/').pop() || node.model}
                </span>
              )}
            </div>

            {/* Footer: Quick Stats & Card Actions */}
            <div
              style={{
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                marginTop: '12px',
                paddingTop: '10px',
                borderTop: '1px solid var(--border-color, #f0f0f0)',
                fontSize: '0.75rem',
                color: 'var(--text-secondary)'
              }}
            >
              <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
                <span title="Công cụ được phép sử dụng">
                  🛠️ <strong>{node.allowed_tools?.length || 0}</strong> tools
                </span>
                {hasSubordinates && (
                  <span title="Số nhân sự trực thuộc">
                    👥 <strong>{subordinates.length}</strong> báo cáo
                  </span>
                )}
              </div>

              <div style={{ display: 'flex', gap: '4px' }}>
                <button
                  onClick={e => {
                    e.stopPropagation();
                    onAddSubordinate(node);
                  }}
                  title="Thêm nhân sự báo cáo trực thuộc"
                  style={{
                    padding: '4px 6px',
                    background: 'rgba(16, 185, 129, 0.1)',
                    color: '#059669',
                    border: '1px solid rgba(16, 185, 129, 0.3)',
                    borderRadius: '4px',
                    cursor: 'pointer',
                    fontSize: '0.75rem',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '3px'
                  }}
                >
                  <Plus size={12} /> Cấp dưới
                </button>
                <button
                  onClick={e => {
                    e.stopPropagation();
                    onEditEmployee(node);
                  }}
                  title="Chỉnh sửa nhân sự"
                  style={{
                    padding: '4px 6px',
                    background: 'transparent',
                    color: 'var(--text-primary)',
                    border: '1px solid var(--border-color)',
                    borderRadius: '4px',
                    cursor: 'pointer',
                    fontSize: '0.75rem',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '3px'
                  }}
                >
                  <Edit3 size={12} /> Sửa
                </button>
              </div>
            </div>
          </div>

          {/* Subordinate Expand / Collapse Pill */}
          {hasSubordinates && (
            <div
              onClick={e => toggleCollapse(node.id, e)}
              style={{
                position: 'absolute',
                bottom: '-12px',
                left: '50%',
                transform: 'translateX(-50%)',
                background: 'var(--card-bg, #ffffff)',
                border: '1px solid var(--border-color, #d0d7de)',
                borderRadius: '12px',
                padding: '1px 8px',
                fontSize: '0.7rem',
                fontWeight: 700,
                color: 'var(--text-secondary)',
                display: 'flex',
                alignItems: 'center',
                gap: '3px',
                boxShadow: '0 2px 6px rgba(0,0,0,0.08)',
                cursor: 'pointer',
                zIndex: 3
              }}
              title={isCollapsed ? 'Mở rộng cấp dưới' : 'Thu gọn cấp dưới'}
            >
              {isCollapsed ? <ChevronDown size={12} /> : <ChevronUp size={12} />}
              <span>{subordinates.length}</span>
            </div>
          )}
        </div>

        {/* Tree Connector Lines & Subordinates Container */}
        {hasSubordinates && !isCollapsed && (
          <div
            style={{
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              width: '100%'
            }}
          >
            {/* Vertical stem from parent down to busbar */}
            <div
              style={{
                width: '2px',
                height: '24px',
                background: 'var(--border-color, #cbd5e1)'
              }}
            />

            {/* Subordinates Row */}
            <div
              style={{
                display: 'flex',
                justifyContent: 'center',
                position: 'relative',
                gap: '28px'
              }}
            >
              {/* Horizontal Busbar connecting all children */}
              {subordinates.length > 1 && (
                <div
                  style={{
                    position: 'absolute',
                    top: 0,
                    left: '145px', // half card width
                    right: '145px', // half card width
                    height: '2px',
                    background: 'var(--border-color, #cbd5e1)'
                  }}
                />
              )}

              {/* Render each subordinate with top connector stem */}
              {subordinates.map((subNode, idx) => (
                <div
                  key={subNode.id}
                  style={{
                    display: 'flex',
                    flexDirection: 'column',
                    alignItems: 'center',
                    position: 'relative'
                  }}
                >
                  {/* Vertical stem from busbar down to child card */}
                  <div
                    style={{
                      width: '2px',
                      height: '24px',
                      background: 'var(--border-color, #cbd5e1)'
                    }}
                  />
                  {renderTreeNode(subNode, false)}
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    );
  };

  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        height: '100%',
        minHeight: '550px',
        background: 'var(--card-bg, #ffffff)',
        border: '1px solid var(--border-color, #e1e4e8)',
        borderRadius: '12px',
        overflow: 'hidden',
        position: 'relative'
      }}
    >
      {/* Top Bar: Summary KPI & Canvas Controls */}
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          padding: '12px 20px',
          borderBottom: '1px solid var(--border-color, #f0f0f0)',
          background: 'rgba(0, 0, 0, 0.02)',
          zIndex: 10
        }}
      >
        {/* Metric Badges */}
        <div style={{ display: 'flex', gap: '16px', alignItems: 'center' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.88rem', fontWeight: 600 }}>
            <Users size={16} color="#6366f1" />
            <span>Tổng: <strong>{metrics.total}</strong></span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.88rem', color: 'var(--text-secondary)' }}>
            <Bot size={16} color="#3b82f6" />
            <span>AI: <strong>{metrics.ai}</strong></span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.88rem', color: 'var(--text-secondary)' }}>
            <Shield size={16} color="#10b981" />
            <span>Human: <strong>{metrics.human}</strong></span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.88rem', color: 'var(--text-secondary)' }}>
            <Layers size={16} color="#8b5cf6" />
            <span>Phòng ban: <strong>{metrics.deptCount}</strong></span>
          </div>
        </div>

        {/* Canvas Zoom & View Controls */}
        <div style={{ display: 'flex', gap: '6px', alignItems: 'center' }}>
          <button
            className="canvas-control-btn"
            onClick={handleZoomIn}
            title="Phóng to"
            style={{
              padding: '6px 10px',
              background: 'var(--card-bg)',
              border: '1px solid var(--border-color)',
              borderRadius: '6px',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center'
            }}
          >
            <ZoomIn size={14} />
          </button>
          <button
            className="canvas-control-btn"
            onClick={handleZoomOut}
            title="Thu nhỏ"
            style={{
              padding: '6px 10px',
              background: 'var(--card-bg)',
              border: '1px solid var(--border-color)',
              borderRadius: '6px',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center'
            }}
          >
            <ZoomOut size={14} />
          </button>
          <button
            className="canvas-control-btn"
            onClick={handleResetZoom}
            title="Đặt lại góc nhìn"
            style={{
              padding: '6px 10px',
              background: 'var(--card-bg)',
              border: '1px solid var(--border-color)',
              borderRadius: '6px',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '4px',
              fontSize: '0.8rem',
              fontWeight: 600
            }}
          >
            <RotateCcw size={13} /> {Math.round(zoom * 100)}%
          </button>
        </div>
      </div>

      {/* Main Interactive Canvas Area */}
      <div
        ref={containerRef}
        onMouseDown={handleMouseDown}
        onMouseMove={handleMouseMove}
        onMouseUp={handleMouseUp}
        onMouseLeave={handleMouseUp}
        onWheel={handleWheel}
        style={{
          flex: 1,
          overflow: 'hidden',
          position: 'relative',
          cursor: isDragging ? 'grabbing' : 'grab',
          backgroundImage: 'radial-gradient(var(--border-color, #e1e4e8) 1px, transparent 1px)',
          backgroundSize: '24px 24px',
          backgroundPosition: `${pan.x}px ${pan.y}px`
        }}
      >
        <div
          style={{
            transform: `translate(${pan.x}px, ${pan.y}px) scale(${zoom})`,
            transformOrigin: 'top center',
            transition: isDragging ? 'none' : 'transform 0.15s ease-out',
            padding: '50px 60px 140px 60px',
            display: 'flex',
            justifyContent: 'center',
            minWidth: 'fit-content'
          }}
        >
          <div style={{ display: 'flex', gap: '48px', justifyContent: 'center' }}>
            {data.map(rootNode => renderTreeNode(rootNode, true))}
          </div>
        </div>
      </div>
    </div>
  );
}
