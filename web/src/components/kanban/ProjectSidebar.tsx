'use client';

import React, { useState, useEffect } from 'react';
import { ChevronDown, ChevronRight, Flag, Zap, Plus, Folder } from 'lucide-react';

export interface Project {
  id: number;
  name: string;
  description: string;
  category?: string;
}

export interface Phase {
  id: number;
  project_id: number;
  name: string;
  description?: string;
  order_index?: number;
}

export interface Feature {
  id: number;
  project_id: number;
  phase_id: number;
  name: string;
  description?: string;
}

interface ProjectSidebarProps {
  projects: Project[];
  selectedProjectId: number | null;
  onSelectProject: (id: number) => void;
  onOpenCreateProject: () => void;
  phases: Phase[];
  features: Feature[];
  selectedPhaseId: number | null;
  selectedFeatureId: number | null;
  onSelectPhase: (phaseId: number | null) => void;
  onSelectFeature: (featureId: number | null, phaseId?: number) => void;
  onOpenCreatePhase: () => void;
  onOpenCreateFeature: (phaseId?: number) => void;
  tasks: any[];
  isSidebarCollapsed: boolean;
  onBack?: () => void;
}

export default function ProjectSidebar({
  projects,
  selectedProjectId,
  onSelectProject,
  onOpenCreateProject,
  phases = [],
  features = [],
  selectedPhaseId = null,
  selectedFeatureId = null,
  onSelectPhase,
  onSelectFeature,
  onOpenCreatePhase,
  onOpenCreateFeature,
  tasks = [],
  isSidebarCollapsed = false,
  onBack,
}: ProjectSidebarProps) {
  // Expanded phases state for the tree view
  const [expandedPhases, setExpandedPhases] = useState<Record<number, boolean>>({});

  // Expand all phases by default on initial load or when phases change
  useEffect(() => {
    if (phases.length > 0) {
      setExpandedPhases((prev) => {
        const next = { ...prev };
        phases.forEach((p) => {
          if (next[p.id] === undefined) {
            next[p.id] = true;
          }
        });
        return next;
      });
    }
  }, [phases]);

  const togglePhaseExpand = (phaseId: number, e: React.MouseEvent) => {
    e.stopPropagation();
    setExpandedPhases((prev) => ({
      ...prev,
      [phaseId]: !prev[phaseId],
    }));
  };

  const activeProject = projects.find((p) => p.id === selectedProjectId);

  const getPhaseTaskCount = (phaseId: number) => {
    return tasks.filter((t) => t.phase_id === phaseId).length;
  };

  const getFeatureTaskCount = (featureId: number) => {
    return tasks.filter((t) => t.feature_id === featureId).length;
  };

  return (
    <aside
      style={{
        width: isSidebarCollapsed ? '64px' : '280px',
        borderRight: '1px solid var(--border-color)',
        background: 'var(--panel-bg, #f6f8fa)',
        display: 'flex',
        flexDirection: 'column',
        flexShrink: 0,
        transition: 'width 0.2s ease',
        overflow: 'hidden',
        height: '100%',
        userSelect: 'none',
      }}
    >
      {/* Top Header / Back & Title */}
      <div
        style={{
          height: '52px',
          padding: '0 14px',
          borderBottom: '1px solid var(--border-color)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexShrink: 0,
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          {!isSidebarCollapsed && (
            <span style={{ fontWeight: 700, color: 'var(--text-primary)', fontSize: '0.92rem', letterSpacing: '-0.2px' }}>
              DỰ ÁN
            </span>
          )}
        </div>

        {!isSidebarCollapsed && (
          <button
            onClick={onOpenCreateProject}
            title="Tạo dự án mới"
            style={{
              background: 'rgba(9, 105, 218, 0.1)',
              border: 'none',
              borderRadius: '6px',
              padding: '4px 8px',
              color: 'var(--accent-color)',
              fontWeight: 600,
              fontSize: '0.8rem',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '4px',
              transition: 'background 0.2s',
            }}
            onMouseEnter={(e) => (e.currentTarget.style.background = 'rgba(9, 105, 218, 0.2)')}
            onMouseLeave={(e) => (e.currentTarget.style.background = 'rgba(9, 105, 218, 0.1)')}
          >
            <Plus size={14} /> Dự án
          </button>
        )}
      </div>

      {/* Project Selector (if multiple projects exist) */}
      {!isSidebarCollapsed && projects.length > 1 && (
        <div style={{ padding: '10px 12px 6px 12px', borderBottom: '1px solid var(--border-color)' }}>
          <label style={{ fontSize: '0.72rem', fontWeight: 600, color: 'var(--text-secondary)', textTransform: 'uppercase', marginBottom: '4px', display: 'block' }}>
            Chọn dự án
          </label>
          <select
            value={selectedProjectId || ''}
            onChange={(e) => onSelectProject(Number(e.target.value))}
            style={{
              width: '100%',
              padding: '6px 10px',
              borderRadius: '6px',
              border: '1px solid var(--border-color)',
              background: 'var(--bg-color)',
              color: 'var(--text-primary)',
              fontSize: '0.84rem',
              fontWeight: 600,
              cursor: 'pointer',
              outline: 'none',
            }}
          >
            {projects.map((proj) => (
              <option key={proj.id} value={proj.id}>
                {proj.name}
              </option>
            ))}
          </select>
        </div>
      )}

      {/* Project Active Title & Summary */}
      {!isSidebarCollapsed && activeProject && (
        <div
          onClick={() => {
            onSelectPhase(null);
            onSelectFeature(null);
          }}
          style={{
            padding: '8px 12px',
            margin: '6px 10px 4px 10px',
            borderRadius: '6px',
            cursor: 'pointer',
            background: selectedPhaseId === null && selectedFeatureId === null ? 'var(--active-bg, rgba(9, 105, 218, 0.08))' : 'transparent',
            border: selectedPhaseId === null && selectedFeatureId === null ? '1px solid var(--accent-color, #0969da)' : '1px solid transparent',
            transition: 'all 0.15s ease',
          }}
          onMouseEnter={(e) => {
            if (!(selectedPhaseId === null && selectedFeatureId === null)) {
              e.currentTarget.style.background = 'var(--hover-bg, #f3f4f6)';
            }
          }}
          onMouseLeave={(e) => {
            if (!(selectedPhaseId === null && selectedFeatureId === null)) {
              e.currentTarget.style.background = 'transparent';
            }
          }}
          title="Xem tất cả tasks của dự án"
        >
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '8px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', minWidth: 0 }}>
              <Folder size={16} style={{ color: 'var(--accent-color)', flexShrink: 0 }} />
              <div style={{ fontWeight: 700, fontSize: '0.9rem', color: 'var(--text-primary)', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                {activeProject.name}
              </div>
            </div>
            <span
              style={{
                fontSize: '0.72rem',
                padding: '1px 6px',
                borderRadius: '10px',
                background: 'rgba(128,128,128,0.12)',
                color: 'var(--text-secondary)',
                fontWeight: 600,
                flexShrink: 0,
              }}
            >
              {tasks.length}
            </span>
          </div>
          {activeProject.description && (
            <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: '2px', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
              {activeProject.description}
            </div>
          )}
        </div>
      )}

      {/* Tree View Navigation Container */}
      <div style={{ flex: 1, overflowY: 'auto', padding: isSidebarCollapsed ? '10px 6px' : '6px 10px 16px 10px' }}>
        {!isSidebarCollapsed && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '2px' }}>

            {/* Tree Section Header: Giai đoạn & Chức năng */}
            <div
              style={{
                padding: '8px 4px 4px 4px',
                fontSize: '0.72rem',
                fontWeight: 700,
                letterSpacing: '0.5px',
                color: 'var(--text-secondary)',
                textTransform: 'uppercase',
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
              }}
            >
              <span>Cấu trúc giai đoạn</span>
              <button
                onClick={onOpenCreatePhase}
                title="Thêm giai đoạn mới"
                style={{
                  background: 'transparent',
                  border: 'none',
                  color: 'var(--accent-color)',
                  cursor: 'pointer',
                  padding: '2px',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '2px',
                  fontSize: '0.75rem',
                  fontWeight: 600,
                }}
              >
                <Plus size={13} /> Giai đoạn
              </button>
            </div>

            {/* Phases Tree */}
            {phases.map((phase) => {
              const isPhaseActive = selectedPhaseId === phase.id && selectedFeatureId === null;
              const isExpanded = !!expandedPhases[phase.id];
              const phaseFeatures = features.filter((f) => f.phase_id === phase.id);
              const count = getPhaseTaskCount(phase.id);

              return (
                <div key={phase.id} style={{ display: 'flex', flexDirection: 'column', gap: '2px', marginTop: '2px' }}>
                  {/* Phase Node Item */}
                  <div
                    onClick={() => {
                      onSelectPhase(phase.id);
                      onSelectFeature(null);
                      setExpandedPhases((prev) => ({ ...prev, [phase.id]: true }));
                    }}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      padding: '6px 8px',
                      borderRadius: '6px',
                      cursor: 'pointer',
                      background: isPhaseActive ? 'var(--active-bg, rgba(9, 105, 218, 0.08))' : 'transparent',
                      border: isPhaseActive ? '1px solid var(--accent-color, #0969da)' : '1px solid transparent',
                      color: isPhaseActive ? 'var(--accent-color, #0969da)' : 'var(--text-primary)',
                      fontWeight: isPhaseActive ? 600 : 500,
                      fontSize: '0.84rem',
                      transition: 'all 0.15s ease',
                    }}
                    onMouseEnter={(e) => {
                      if (!isPhaseActive) e.currentTarget.style.background = 'var(--hover-bg, #f3f4f6)';
                    }}
                    onMouseLeave={(e) => {
                      if (!isPhaseActive) e.currentTarget.style.background = 'transparent';
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', gap: '6px', minWidth: 0, overflow: 'hidden' }}>
                      <span
                        onClick={(e) => togglePhaseExpand(phase.id, e)}
                        style={{ display: 'flex', alignItems: 'center', padding: '2px', cursor: 'pointer', color: 'var(--text-secondary)' }}
                      >
                        {isExpanded ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
                      </span>
                      <Flag size={14} style={{ flexShrink: 0, color: '#f59e0b' }} />
                      <span style={{ whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }} title={phase.name}>
                        {phase.name}
                      </span>
                    </div>

                    <span
                      style={{
                        fontSize: '0.72rem',
                        padding: '1px 6px',
                        borderRadius: '10px',
                        background: 'rgba(128,128,128,0.12)',
                        color: 'var(--text-secondary)',
                        fontWeight: 600,
                        flexShrink: 0,
                      }}
                    >
                      {count}
                    </span>
                  </div>

                  {/* Features Children (Tree branch) */}
                  {isExpanded && (
                    <div
                      style={{
                        marginLeft: '16px',
                        paddingLeft: '8px',
                        borderLeft: '1px solid var(--border-color)',
                        display: 'flex',
                        flexDirection: 'column',
                        gap: '2px',
                        marginTop: '1px',
                      }}
                    >
                      {phaseFeatures.map((feat) => {
                        const isFeatActive = selectedFeatureId === feat.id;
                        const fCount = getFeatureTaskCount(feat.id);

                        return (
                          <div
                            key={feat.id}
                            onClick={() => {
                              onSelectPhase(phase.id);
                              onSelectFeature(feat.id, phase.id);
                            }}
                            style={{
                              display: 'flex',
                              alignItems: 'center',
                              justifyContent: 'space-between',
                              padding: '5px 8px',
                              borderRadius: '6px',
                              cursor: 'pointer',
                              background: isFeatActive ? 'var(--active-bg, rgba(9, 105, 218, 0.08))' : 'transparent',
                              border: isFeatActive ? '1px solid var(--accent-color, #0969da)' : '1px solid transparent',
                              color: isFeatActive ? 'var(--accent-color, #0969da)' : 'var(--text-secondary)',
                              fontWeight: isFeatActive ? 600 : 400,
                              fontSize: '0.82rem',
                              transition: 'all 0.15s ease',
                            }}
                            onMouseEnter={(e) => {
                              if (!isFeatActive) e.currentTarget.style.background = 'var(--hover-bg, #f3f4f6)';
                            }}
                            onMouseLeave={(e) => {
                              if (!isFeatActive) e.currentTarget.style.background = 'transparent';
                            }}
                          >
                            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', minWidth: 0, overflow: 'hidden' }}>
                              <Zap size={13} style={{ flexShrink: 0, color: '#3b82f6' }} />
                              <span style={{ whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }} title={feat.name}>
                                {feat.name}
                              </span>
                            </div>
                            <span
                              style={{
                                fontSize: '0.7rem',
                                padding: '1px 5px',
                                borderRadius: '10px',
                                background: 'rgba(128,128,128,0.1)',
                                color: 'var(--text-secondary)',
                                flexShrink: 0,
                              }}
                            >
                              {fCount}
                            </span>
                          </div>
                        );
                      })}

                      {/* Add Feature Button for this Phase */}
                      <button
                        onClick={() => onOpenCreateFeature(phase.id)}
                        style={{
                          background: 'transparent',
                          border: 'none',
                          color: 'var(--text-secondary)',
                          cursor: 'pointer',
                          padding: '4px 8px',
                          display: 'flex',
                          alignItems: 'center',
                          gap: '6px',
                          fontSize: '0.75rem',
                          borderRadius: '4px',
                          marginTop: '2px',
                          transition: 'all 0.15s ease',
                        }}
                        onMouseEnter={(e) => {
                          e.currentTarget.style.color = 'var(--accent-color)';
                          e.currentTarget.style.background = 'var(--hover-bg, #f3f4f6)';
                        }}
                        onMouseLeave={(e) => {
                          e.currentTarget.style.color = 'var(--text-secondary)';
                          e.currentTarget.style.background = 'transparent';
                        }}
                      >
                        <Plus size={12} />
                        <span>Thêm chức năng</span>
                      </button>
                    </div>
                  )}
                </div>
              );
            })}

            {phases.length === 0 && (
              <div style={{ color: 'var(--text-secondary)', fontSize: '0.8rem', padding: '12px 6px', textAlign: 'center' }}>
                Chưa có giai đoạn nào.
                <button
                  onClick={onOpenCreatePhase}
                  style={{
                    display: 'block',
                    margin: '6px auto 0 auto',
                    background: 'var(--accent-color)',
                    color: '#fff',
                    border: 'none',
                    borderRadius: '6px',
                    padding: '4px 10px',
                    fontSize: '0.78rem',
                    cursor: 'pointer',
                  }}
                >
                  + Tạo giai đoạn đầu tiên
                </button>
              </div>
            )}
          </div>
        )}
      </div>
    </aside>
  );
}
