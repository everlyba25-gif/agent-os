'use client';

import React, { useState, useEffect, useCallback } from 'react';
import { ArrowLeft, Plus, Folder, Flag, Zap, CheckCircle2 } from 'lucide-react';
import EmployeesStudio from '@/components/agents/EmployeesStudio';
import PatternStudio from '@/components/workflows/PatternStudio';
import AgentsManager from '@/components/AgentsManager';
import CompanyProjectDetailView from '@/components/kanban/CompanyProjectDetailView';
import CreateProjectModal from '@/components/kanban/CreateProjectModal';
import { getApiUrl } from '@/utils/api';

export interface CompanyProject {
  id: number;
  name: string;
  description?: string;
  category?: string;
  phase_count?: number;
  feature_count?: number;
  task_count?: number;
}

interface AICompanyHubProps {
  onBack: () => void;
  initialTab?: 'workforce' | 'patterns' | 'projects' | 'profiles';
  isSidebarCollapsed?: boolean;
  onActivateProfile?: (name: string) => void;
}

export default function AICompanyHub({ onBack, initialTab = 'workforce', isSidebarCollapsed = false, onActivateProfile }: AICompanyHubProps) {
  const [activeSubTab, setActiveSubTab] = useState<'workforce' | 'patterns' | 'projects' | 'profiles'>(initialTab);

  useEffect(() => {
    if (initialTab) {
      setActiveSubTab(initialTab);
    }
  }, [initialTab]);
  const [projects, setProjects] = useState<CompanyProject[]>([]);
  const [selectedProject, setSelectedProject] = useState<CompanyProject | null>(null);
  const [showCreateProject, setShowCreateProject] = useState(false);
  const [loadingProjects, setLoadingProjects] = useState(false);

  const fetchCompanyProjects = useCallback(async () => {
    setLoadingProjects(true);
    try {
      const res = await fetch(getApiUrl('/kanban/projects?category=company'));
      if (res.ok) {
        const data = await res.json();
        const rawProjects: CompanyProject[] = data.projects || [];
        const loadedProjects = rawProjects.filter((p: any) => {
          const name = p.name || '';
          const lower = name.toLowerCase();
          return !name.startsWith('C-DB-') && !name.startsWith('P-DB-') && !lower.startsWith('test_') && !lower.startsWith('test-');
        });

        // Fetch summary counts for each project
        const enrichedProjects = await Promise.all(
          loadedProjects.map(async (proj) => {
            try {
              const pRes = await fetch(getApiUrl(`/kanban/projects/${proj.id}/phases`));
              const pData = pRes.ok ? await pRes.json() : { phases: [] };
              const phases = pData.phases || [];

              let featureCount = 0;
              for (const phase of phases) {
                const fRes = await fetch(getApiUrl(`/kanban/phases/${phase.id}/features`));
                if (fRes.ok) {
                  const fData = await fRes.json();
                  featureCount += (fData.features || []).length;
                }
              }

              const tRes = await fetch(getApiUrl(`/kanban/tasks?projectId=${proj.id}&category=company`));
              const tData = tRes.ok ? await tRes.json() : { tasks: [] };

              return {
                ...proj,
                phase_count: phases.length,
                feature_count: featureCount,
                task_count: (tData.tasks || []).length,
              };
            } catch (err) {
              return { ...proj, phase_count: 0, feature_count: 0, task_count: 0 };
            }
          })
        );

        setProjects(enrichedProjects);
      }
    } catch (err) {
      console.error('Failed to fetch company projects:', err);
    } finally {
      setLoadingProjects(false);
    }
  }, []);

  useEffect(() => {
    if (activeSubTab === 'projects') {
      fetchCompanyProjects();
    }
  }, [activeSubTab, fetchCompanyProjects]);

  const menuItems = [
    {
      id: 'workforce' as const,
      label: 'AI Workforce',
      icon: '👥',
      description: 'Quản lý Nhân sự & Sơ đồ tổ chức'
    },
    {
      id: 'patterns' as const,
      label: 'Quy trình phối hợp',
      icon: '🔄',
      description: 'StateGraph & Pattern Studio'
    },
    {
      id: 'profiles' as const,
      label: 'Hồ sơ Chatbot (Profiles)',
      icon: '🎭',
      description: 'Quản lý Personas, Prompt, Model & Bộ nhớ'
    },
    {
      id: 'projects' as const,
      label: 'Dự án',
      icon: '📁',
      description: 'Quản lý Dự án & Tiến độ Feature'
    }
  ];

  // If a project detail view is currently selected, render full-page project detailed view (overriding normal tab layout)
  if (selectedProject && activeSubTab === 'projects') {
    return (
      <CompanyProjectDetailView
        project={selectedProject}
        onBack={() => setSelectedProject(null)}
        isSidebarCollapsed={isSidebarCollapsed}
      />
    );
  }

  return (
    <div style={{
      display: 'flex',
      height: 'calc(100vh - 56px)',
      background: 'var(--bg-color, #ffffff)',
      width: '100%',
      overflow: 'hidden'
    }}>
      {/* COLUMN 1: AI Company Panel (Left) */}
      <div style={{
        width: isSidebarCollapsed ? '0px' : '260px',
        borderRight: isSidebarCollapsed ? 'none' : '1px solid var(--border-color, #d0d7de)',
        background: 'var(--panel-bg, #f6f8fa)',
        display: 'flex',
        flexDirection: 'column',
        flexShrink: 0,
        overflow: 'hidden',
        transition: 'width 0.2s ease-in-out'
      }}>
        {/* Panel Header */}
        <div style={{
          height: '48px',
          padding: '0 16px',
          borderBottom: '1px solid var(--border-color, #d0d7de)',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          boxSizing: 'border-box'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', width: '100%' }}>
            {onBack && (
              <button
                onClick={onBack}
                style={{
                  background: 'transparent',
                  border: 'none',
                  color: 'var(--text-secondary, #57606a)',
                  cursor: 'pointer',
                  padding: 0,
                  marginRight: '6px',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center'
                }}
                title="Quay lại"
              >
                <ArrowLeft size={18} style={{ strokeWidth: 2.5 }} />
              </button>
            )}
            <h3 style={{ fontSize: '1rem', fontWeight: 600, color: 'var(--text-primary, #24292f)', flex: 1, margin: 0 }}>
              AI Company
            </h3>
          </div>
        </div>

        {/* Navigation Items List */}
        <nav style={{ padding: '14px 10px', display: 'flex', flexDirection: 'column', gap: '6px', flex: 1, overflowY: 'auto' }}>
          {menuItems.map(item => {
            const isActive = activeSubTab === item.id;
            return (
              <div
                key={item.id}
                onClick={() => {
                  setActiveSubTab(item.id);
                  setSelectedProject(null);
                }}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '10px',
                  padding: '10px 12px',
                  borderRadius: '6px',
                  cursor: 'pointer',
                  background: isActive ? 'var(--active-bg, rgba(9, 105, 218, 0.08))' : 'transparent',
                  border: isActive ? '1px solid var(--accent-color, #0969da)' : '1px solid transparent',
                  color: isActive ? 'var(--accent-color, #0969da)' : 'var(--text-secondary, #57606a)',
                  fontWeight: isActive ? 600 : 500,
                  fontSize: '0.88rem',
                  transition: 'all 0.15s ease'
                }}
                title={item.label}
                onMouseOver={e => {
                  if (!isActive) e.currentTarget.style.background = 'rgba(0, 0, 0, 0.04)';
                }}
                onMouseOut={e => {
                  if (!isActive) e.currentTarget.style.background = 'transparent';
                }}
              >
                <span style={{ fontSize: '1.15rem', display: 'inline-flex', alignItems: 'center', justifyContent: 'center' }}>
                  {item.icon}
                </span>
                <div style={{ display: 'flex', flexDirection: 'column', flex: 1, minWidth: 0 }}>
                  <span style={{ color: isActive ? 'var(--text-primary, #24292f)' : 'inherit', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                    {item.label}
                  </span>
                </div>
              </div>
            );
          })}
        </nav>
      </div>

      {/* COLUMN 2: Content View Pane (Right) */}
      <div style={{
        flex: 1,
        height: '100%',
        overflow: 'hidden',
        background: 'var(--bg-color, #ffffff)',
        display: 'flex',
        flexDirection: 'column',
        position: 'relative'
      }}>
        <div style={{ flex: 1, height: '100%', overflow: 'hidden' }}>
          {activeSubTab === 'workforce' && <EmployeesStudio />}
          {activeSubTab === 'patterns' && <PatternStudio />}
          {activeSubTab === 'profiles' && (
            <AgentsManager
              onActivateProfile={(name) => {
                onActivateProfile?.(name);
              }}
              onNavigateToChat={onBack}
            />
          )}
          {activeSubTab === 'projects' && (
            <div style={{ padding: '24px', height: '100%', overflowY: 'auto', boxSizing: 'border-box' }}>
              {/* Header */}
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
                <div>
                  <h2 style={{ margin: 0, fontSize: '1.4rem', fontWeight: 700, color: 'var(--text-primary, #24292f)' }}>
                    🏢 Dự án AI Company
                  </h2>
                  <p style={{ margin: '4px 0 0 0', fontSize: '0.85rem', color: 'var(--text-secondary, #57606a)' }}>
                    Danh sách các dự án phát triển sản phẩm của doanh nghiệp. Click vào dự án để xem chi tiết theo Giai đoạn & Tính năng.
                  </p>
                </div>
                <button
                  onClick={() => setShowCreateProject(true)}
                  style={{
                    background: 'var(--accent-color, #0969da)',
                    color: '#ffffff',
                    border: 'none',
                    borderRadius: '6px',
                    padding: '8px 16px',
                    fontWeight: 600,
                    fontSize: '0.88rem',
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '8px',
                    boxShadow: '0 1px 3px rgba(0,0,0,0.12)'
                  }}
                >
                  <Plus size={16} /> Tạo Dự Án Mới
                </button>
              </div>

              {/* Projects Grid */}
              {loadingProjects ? (
                <div style={{ color: 'var(--text-secondary, #57606a)', textAlign: 'center', padding: '40px 0' }}>
                  Đang tải danh sách dự án...
                </div>
              ) : projects.length === 0 ? (
                <div style={{
                  border: '2px dashed var(--border-color, #d0d7de)',
                  borderRadius: '12px',
                  padding: '48px',
                  textAlign: 'center',
                  background: 'var(--panel-bg, #f6f8fa)',
                  marginTop: '16px'
                }}>
                  <Folder size={48} style={{ color: 'var(--text-secondary, #57606a)', opacity: 0.5, marginBottom: '12px' }} />
                  <h3 style={{ margin: 0, fontSize: '1.1rem', color: 'var(--text-primary, #24292f)' }}>Chưa có dự án nào</h3>
                  <p style={{ margin: '6px 0 16px 0', fontSize: '0.85rem', color: 'var(--text-secondary, #57606a)' }}>
                    Bắt đầu bằng việc tạo một dự án mới cho AI Company của bạn.
                  </p>
                  <button
                    onClick={() => setShowCreateProject(true)}
                    style={{
                      background: 'var(--accent-color, #0969da)',
                      color: '#ffffff',
                      border: 'none',
                      borderRadius: '6px',
                      padding: '8px 16px',
                      fontWeight: 600,
                      fontSize: '0.85rem',
                      cursor: 'pointer'
                    }}
                  >
                    + Tạo Dự Án Mới
                  </button>
                </div>
              ) : (
                <div style={{
                  display: 'grid',
                  gridTemplateColumns: 'repeat(auto-fill, minmax(320px, 1fr))',
                  gap: '20px'
                }}>
                  {projects.map((proj) => (
                    <div
                      key={proj.id}
                      onClick={() => setSelectedProject(proj)}
                      style={{
                        background: 'var(--panel-bg, #ffffff)',
                        border: '1px solid var(--border-color, #d0d7de)',
                        borderRadius: '10px',
                        padding: '20px',
                        cursor: 'pointer',
                        transition: 'all 0.2s ease',
                        display: 'flex',
                        flexDirection: 'column',
                        justifyContent: 'space-between',
                        boxShadow: '0 1px 3px rgba(0,0,0,0.05)'
                      }}
                      onMouseOver={(e) => {
                        e.currentTarget.style.transform = 'translateY(-2px)';
                        e.currentTarget.style.boxShadow = '0 6px 16px rgba(0,0,0,0.1)';
                        e.currentTarget.style.borderColor = 'var(--accent-color, #0969da)';
                      }}
                      onMouseOut={(e) => {
                        e.currentTarget.style.transform = 'none';
                        e.currentTarget.style.boxShadow = '0 1px 3px rgba(0,0,0,0.05)';
                        e.currentTarget.style.borderColor = 'var(--border-color, #d0d7de)';
                      }}
                    >
                      <div>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
                          <Folder size={20} style={{ color: 'var(--accent-color, #0969da)' }} />
                          <h3 style={{ margin: 0, fontSize: '1.1rem', fontWeight: 700, color: 'var(--text-primary, #24292f)' }}>
                            {proj.name}
                          </h3>
                        </div>
                        <p style={{
                          margin: '0 0 16px 0',
                          fontSize: '0.84rem',
                          color: 'var(--text-secondary, #57606a)',
                          lineHeight: '1.4',
                          display: '-webkit-box',
                          WebkitLineClamp: 2,
                          WebkitBoxOrient: 'vertical',
                          overflow: 'hidden'
                        }}>
                          {proj.description || 'Chưa có mô tả cho dự án này.'}
                        </p>
                      </div>

                      {/* Summary Badges */}
                      <div style={{
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                        borderTop: '1px solid var(--border-color, #d0d7de)',
                        paddingTop: '12px',
                        marginTop: '12px',
                        fontSize: '0.78rem',
                        color: 'var(--text-secondary, #57606a)'
                      }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                          <Flag size={14} /> <span>{proj.phase_count || 0} Giai đoạn</span>
                        </div>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                          <Zap size={14} /> <span>{proj.feature_count || 0} Tính năng</span>
                        </div>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '4px', fontWeight: 600, color: 'var(--text-primary, #24292f)' }}>
                          <CheckCircle2 size={14} /> <span>{proj.task_count || 0} Tasks</span>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      {/* Modal Create Project */}
      {showCreateProject && (
        <CreateProjectModal
          onClose={() => setShowCreateProject(false)}
          onProjectCreated={() => {
            setShowCreateProject(false);
            fetchCompanyProjects();
          }}
          category="company"
        />
      )}
    </div>
  );
}
