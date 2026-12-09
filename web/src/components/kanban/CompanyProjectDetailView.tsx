'use client';

import React, { useState, useEffect, useCallback } from 'react';
import { ArrowLeft, ChevronDown, ChevronRight, Flag, Zap, Plus, PlusCircle, Pencil } from 'lucide-react';
import { getApiUrl } from '../../utils/api';
import KanbanBoard from '../KanbanBoard';

export interface Phase {
  id: number;
  project_id: number;
  name: string;
  description?: string;
  order_index: number;
}

export interface Feature {
  id: number;
  project_id: number;
  phase_id: number;
  name: string;
  description?: string;
}

interface CompanyProjectDetailViewProps {
  project: {
    id: number;
    name: string;
    description?: string;
    category?: string;
  };
  onBack: () => void;
  isSidebarCollapsed?: boolean;
}

export default function CompanyProjectDetailView({
  project,
  onBack,
  isSidebarCollapsed = false,
}: CompanyProjectDetailViewProps) {
  const [phases, setPhases] = useState<Phase[]>([]);
  const [features, setFeatures] = useState<Feature[]>([]);
  const [tasks, setTasks] = useState<any[]>([]);
  const [refreshKey, setRefreshKey] = useState(0);
  const [hoveredItemId, setHoveredItemId] = useState<string | null>(null);

  // Tree selection state
  const [selectedScope, setSelectedScope] = useState<{
    type: 'all' | 'phase' | 'feature';
    phaseId?: number;
    featureId?: number;
    title: string;
  }>({
    type: 'phase',
    title: 'Đang tải cấu trúc...',
  });

  // Expanded phases state
  const [expandedPhases, setExpandedPhases] = useState<Record<number, boolean>>({});

  // Phase & Feature creation states
  const [showCreatePhase, setShowCreatePhase] = useState(false);
  const [newPhaseName, setNewPhaseName] = useState('');
  const [showCreateFeature, setShowCreateFeature] = useState(false);
  const [newFeatureName, setNewFeatureName] = useState('');
  const [newFeatureDescription, setNewFeatureDescription] = useState('');
  const [selectedPatternId, setSelectedPatternId] = useState('');
  const [targetPhaseId, setTargetPhaseId] = useState<number | null>(null);

  // Phase & Feature edit states
  const [editingPhase, setEditingPhase] = useState<Phase | null>(null);
  const [editPhaseName, setEditPhaseName] = useState('');

  const [editingFeature, setEditingFeature] = useState<Feature | null>(null);
  const [editFeatureName, setEditFeatureName] = useState('');
  const [editFeaturePhaseId, setEditFeaturePhaseId] = useState<number | null>(null);
  const [editFeatureDescription, setEditFeatureDescription] = useState('');
  const [editPatternId, setEditPatternId] = useState('');
  const [applyPatternOnEdit, setApplyPatternOnEdit] = useState(false);

  // Collaboration Patterns state
  const [patterns, setPatterns] = useState<any[]>([]);

  // Task creation state
  const [showCreateTaskModal, setShowCreateTaskModal] = useState(false);
  const [newTaskTitle, setNewTaskTitle] = useState('');
  const [newTaskDescription, setNewTaskDescription] = useState('');
  const [newTaskAssignee, setNewTaskAssignee] = useState('emp_lead_pm');
  const [creatingTask, setCreatingTask] = useState(false);

  // AI Command Prompt state
  const [aiCommand, setAiCommand] = useState('');
  const [aiRunning, setAiRunning] = useState(false);

  const fetchPatterns = useCallback(async () => {
    try {
      const res = await fetch(getApiUrl('/kanban/patterns'));
      if (res.ok) {
        const data = await res.json();
        setPatterns(data.patterns || []);
      }
    } catch (err) {
      console.error('Failed to fetch patterns:', err);
    }
  }, []);

  useEffect(() => {
    fetchPatterns();
  }, [fetchPatterns]);

  const fetchProjectStructure = useCallback(async () => {
    try {
      // Fetch phases
      const pRes = await fetch(getApiUrl(`/kanban/projects/${project.id}/phases`));
      if (pRes.ok) {
        const pData = await pRes.json();
        const loadedPhases = pData.phases || [];
        setPhases(loadedPhases);

        // Expand all phases by default
        const initialExpanded: Record<number, boolean> = {};
        loadedPhases.forEach((p: Phase) => {
          initialExpanded[p.id] = true;
        });
        setExpandedPhases(initialExpanded);

        // Fetch features for each phase
        const allFeats: Feature[] = [];
        for (const phase of loadedPhases) {
          const fRes = await fetch(getApiUrl(`/kanban/phases/${phase.id}/features`));
          if (fRes.ok) {
            const fData = await fRes.json();
            allFeats.push(...(fData.features || []));
          }
        }
        setFeatures(allFeats);

        // Auto-select initial scope or update existing scope title if phase/feature name changed
        setSelectedScope((prevScope) => {
          if (prevScope.type === 'phase' && prevScope.phaseId) {
            const matchedPhase = loadedPhases.find((p: Phase) => p.id === prevScope.phaseId);
            if (matchedPhase) {
              return {
                ...prevScope,
                title: `Giai đoạn: ${matchedPhase.name}`,
              };
            }
          }
          if (prevScope.type === 'feature' && prevScope.featureId) {
            const matchedFeat = allFeats.find((f: Feature) => f.id === prevScope.featureId);
            if (matchedFeat) {
              return {
                ...prevScope,
                title: `Chức năng: ${matchedFeat.name}`,
              };
            }
          }
          if (prevScope.type !== 'all' && (prevScope.phaseId || prevScope.featureId)) {
            return prevScope;
          }
          if (loadedPhases.length > 0) {
            return {
              type: 'phase',
              phaseId: loadedPhases[0].id,
              title: `Giai đoạn: ${loadedPhases[0].name}`,
            };
          } else if (allFeats.length > 0) {
            return {
              type: 'feature',
              featureId: allFeats[0].id,
              title: `Chức năng: ${allFeats[0].name}`,
            };
          }
          return { type: 'all', title: 'Tất cả công việc' };
        });
      }

      // Fetch tasks for count badges
      const tRes = await fetch(getApiUrl(`/kanban/tasks?projectId=${project.id}&category=company`));
      if (tRes.ok) {
        const tData = await tRes.json();
        setTasks(tData.tasks || []);
      }
    } catch (err) {
      console.error('Failed to fetch project structure:', err);
    }
  }, [project.id]);

  useEffect(() => {
    fetchProjectStructure();
  }, [fetchProjectStructure]);

  const togglePhaseExpand = (phaseId: number, e: React.MouseEvent) => {
    e.stopPropagation();
    setExpandedPhases((prev) => ({
      ...prev,
      [phaseId]: !prev[phaseId],
    }));
  };

  const handleCreatePhase = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newPhaseName.trim()) return;
    try {
      const res = await fetch(getApiUrl(`/kanban/projects/${project.id}/phases`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: newPhaseName, description: '' }),
      });
      if (res.ok) {
        setNewPhaseName('');
        setShowCreatePhase(false);
        fetchProjectStructure();
      }
    } catch (err) {
      console.error('Failed to create phase:', err);
    }
  };

  const handleUpdatePhase = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingPhase || !editPhaseName.trim()) return;
    const newName = editPhaseName.trim();
    const targetId = editingPhase.id;

    // Optimistic UI update
    setPhases((prev) => prev.map((p) => (p.id === targetId ? { ...p, name: newName } : p)));
    setSelectedScope((prev) => {
      if (prev.type === 'phase' && prev.phaseId === targetId) {
        return { ...prev, title: `Giai đoạn: ${newName}` };
      }
      return prev;
    });
    setEditingPhase(null);
    setEditPhaseName('');

    try {
      await fetch(getApiUrl(`/kanban/phases/${targetId}`), {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: newName }),
      });
      fetchProjectStructure();
    } catch (err) {
      console.error('Failed to update phase:', err);
    }
  };

  const handleCreateFeature = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newFeatureName.trim()) return;
    try {
      const pId = targetPhaseId || (phases[0] ? phases[0].id : null);
      if (!pId) return;
      const res = await fetch(getApiUrl(`/kanban/phases/${pId}/features`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: newFeatureName.trim(),
          description: newFeatureDescription.trim(),
          project_id: project.id,
          pattern_id: selectedPatternId || undefined
        }),
      });
      if (res.ok) {
        setNewFeatureName('');
        setNewFeatureDescription('');
        setSelectedPatternId('');
        setShowCreateFeature(false);
        setTargetPhaseId(null);
        fetchProjectStructure();
      }
    } catch (err) {
      console.error('Failed to create feature:', err);
    }
  };

  const handleUpdateFeature = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingFeature || !editFeatureName.trim()) return;
    const newName = editFeatureName.trim();
    const targetId = editingFeature.id;
    const newDesc = editFeatureDescription.trim();
    const newPhaseId = editFeaturePhaseId || editingFeature.phase_id;
    const patternId = editPatternId || undefined;
    const applyPattern = applyPatternOnEdit;

    // Optimistic UI update
    setFeatures((prev) =>
      prev.map((f) =>
        f.id === targetId ? { ...f, name: newName, description: newDesc, phase_id: newPhaseId } : f
      )
    );
    setSelectedScope((prev) => {
      if (prev.type === 'feature' && prev.featureId === targetId) {
        return { ...prev, title: `Chức năng: ${newName}` };
      }
      return prev;
    });

    setEditingFeature(null);
    setEditFeatureName('');
    setEditFeatureDescription('');
    setEditFeaturePhaseId(null);
    setEditPatternId('');
    setApplyPatternOnEdit(false);

    try {
      await fetch(getApiUrl(`/kanban/features/${targetId}`), {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: newName,
          description: newDesc,
          phase_id: newPhaseId,
          pattern_id: patternId,
          apply_pattern: applyPattern,
        }),
      });
      fetchProjectStructure();
    } catch (err) {
      console.error('Failed to update feature:', err);
    }
  };

  const handleCreateTask = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTaskTitle.trim()) return;
    setCreatingTask(true);
    try {
      const res = await fetch(getApiUrl('/kanban/tasks'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          title: newTaskTitle.trim(),
          description: newTaskDescription.trim(),
          project_id: project.id,
          phase_id: selectedScope.phaseId || null,
          feature_id: selectedScope.featureId || null,
          assigned_agent: newTaskAssignee,
          assignee_id: newTaskAssignee,
          is_human_task: newTaskAssignee === 'emp_human' ? 1 : 0
        }),
      });
      if (res.ok) {
        setNewTaskTitle('');
        setNewTaskDescription('');
        setNewTaskAssignee('emp_lead_pm');
        setShowCreateTaskModal(false);
        setRefreshKey((prev) => prev + 1);
        fetchProjectStructure();
      }
    } catch (err) {
      console.error('Failed to create task:', err);
    } finally {
      setCreatingTask(false);
    }
  };

  const handleRunAiCommand = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!aiCommand.trim()) return;
    setAiRunning(true);
    try {
      const res = await fetch(getApiUrl('/kanban/tasks/command'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          command: aiCommand.trim(),
          project_id: project.id,
          phase_id: selectedScope.phaseId || null,
          feature_id: selectedScope.featureId || null,
        }),
      });
      if (res.ok) {
        setAiCommand('');
        setRefreshKey((prev) => prev + 1);
        fetchProjectStructure();
      }
    } catch (err) {
      console.error('Failed to execute AI command:', err);
    } finally {
      setAiRunning(false);
    }
  };

  const getTaskCountForScope = (type: 'all' | 'phase' | 'feature', id?: number) => {
    if (type === 'all') return tasks.length;
    if (type === 'phase') return tasks.filter((t) => t.phase_id === id).length;
    if (type === 'feature') return tasks.filter((t) => t.feature_id === id).length;
    return 0;
  };

  const hasPhases = phases.length > 0;

  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        width: '100%',
        height: '100%',
        background: 'var(--bg-color, #ffffff)',
        overflow: 'hidden',
      }}
    >
      {/* Top Header Bar */}
      <div
        style={{
          height: '52px',
          padding: '0 20px',
          borderBottom: '1px solid var(--border-color, #d0d7de)',
          background: 'var(--panel-bg, #f6f8fa)',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexShrink: 0,
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
          <button
            onClick={onBack}
            title="Quay lại danh sách dự án"
            style={{
              background: 'rgba(9, 105, 218, 0.08)',
              border: '1px solid rgba(9, 105, 218, 0.2)',
              color: 'var(--accent-color, #0969da)',
              cursor: 'pointer',
              padding: '6px 10px',
              borderRadius: '6px',
              fontWeight: 600,
              fontSize: '0.85rem',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              transition: 'all 0.15s ease',
            }}
            onMouseOver={(e) => (e.currentTarget.style.background = 'rgba(9, 105, 218, 0.15)')}
            onMouseOut={(e) => (e.currentTarget.style.background = 'rgba(9, 105, 218, 0.08)')}
          >
            <ArrowLeft size={18} />
          </button>
          <div style={{ display: 'flex', alignItems: 'baseline', gap: '10px' }}>
            <h2 style={{ margin: 0, fontSize: '1.1rem', fontWeight: 700, color: 'var(--text-primary, #24292f)' }}>
              🏢 {project.name}
            </h2>
            {project.description && (
              <span style={{ fontSize: '0.83rem', color: 'var(--text-secondary, #57606a)' }}>
                ({project.description})
              </span>
            )}
          </div>
        </div>

        {/* Dynamic Context-Aware Action Buttons Header (Red Box Area) */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <button
            onClick={() => setShowCreatePhase(true)}
            style={{
              background: 'var(--accent-color, #0969da)',
              border: 'none',
              color: '#ffffff',
              padding: '6px 14px',
              borderRadius: '6px',
              fontWeight: 600,
              fontSize: '0.82rem',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              boxShadow: '0 1px 2px rgba(0,0,0,0.1)',
            }}
          >
            <Plus size={14} /> Giai đoạn
          </button>

          {/* Dynamic Button 1: If Phase selected -> + Thêm chức năng */}
          {selectedScope.type === 'phase' && selectedScope.phaseId && (
            <button
              onClick={() => {
                setTargetPhaseId(selectedScope.phaseId!);
                setShowCreateFeature(true);
              }}
              style={{
                background: 'var(--accent-color, #0969da)',
                border: 'none',
                color: '#ffffff',
                padding: '6px 14px',
                borderRadius: '6px',
                fontWeight: 600,
                fontSize: '0.82rem',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                boxShadow: '0 1px 2px rgba(0,0,0,0.1)',
              }}
            >
              <Zap size={14} /> Thêm chức năng / hạng mục
            </button>
          )}

          {/* Dynamic Button 2: If Feature selected -> + Thêm công việc */}
          {selectedScope.type === 'feature' && (
            <button
              onClick={() => setShowCreateTaskModal(true)}
              style={{
                background: 'var(--accent-color, #0969da)',
                border: 'none',
                color: '#ffffff',
                padding: '6px 14px',
                borderRadius: '6px',
                fontWeight: 600,
                fontSize: '0.82rem',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                boxShadow: '0 1px 2px rgba(0,0,0,0.1)',
              }}
            >
              <PlusCircle size={14} /> Thêm công việc
            </button>
          )}
        </div>
      </div>

      {/* Main 2-Panel View */}
      <div style={{ display: 'flex', flex: 1, width: '100%', height: 'calc(100% - 52px)', overflow: 'hidden' }}>
        {/* PANEL 1: Tree Navigation (Left) */}
        <div
          style={{
            width: isSidebarCollapsed ? '0px' : '260px',
            borderRight: isSidebarCollapsed ? 'none' : '1px solid var(--border-color, #d0d7de)',
            background: 'var(--panel-bg, #f6f8fa)',
            display: 'flex',
            flexDirection: 'column',
            flexShrink: 0,
            overflow: 'hidden',
            transition: 'width 0.2s ease-in-out',
          }}
        >
          <div
            style={{
              padding: '12px 14px 8px 14px',
              fontSize: '0.75rem',
              fontWeight: 700,
              letterSpacing: '0.5px',
              color: 'var(--text-secondary, #57606a)',
              textTransform: 'uppercase',
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
            }}
          >
            <span>Cấu trúc dự án</span>
          </div>

          <div style={{ padding: '0 10px 14px 10px', display: 'flex', flexDirection: 'column', gap: '4px', overflowY: 'auto', flex: 1 }}>
            {/* If project has Phases */}
            {hasPhases ? (
              phases.map((phase) => {
                const isPhaseSelected = selectedScope.type === 'phase' && selectedScope.phaseId === phase.id;
                const isExpanded = !!expandedPhases[phase.id];
                const phaseFeatures = features.filter((f) => f.phase_id === phase.id);
                const isPhaseHovered = hoveredItemId === `phase-${phase.id}`;

                return (
                  <div key={phase.id} style={{ display: 'flex', flexDirection: 'column', gap: '2px' }}>
                    {/* Phase Node */}
                    <div
                      onMouseEnter={() => setHoveredItemId(`phase-${phase.id}`)}
                      onMouseLeave={() => setHoveredItemId(null)}
                      onClick={() => {
                        setSelectedScope({
                          type: 'phase',
                          phaseId: phase.id,
                          title: `Giai đoạn: ${phase.name}`,
                        });
                        setExpandedPhases((prev) => ({ ...prev, [phase.id]: true }));
                      }}
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                        padding: '7px 8px',
                        borderRadius: '6px',
                        cursor: 'pointer',
                        background: isPhaseSelected ? 'var(--active-bg, rgba(9, 105, 218, 0.08))' : 'transparent',
                        border: isPhaseSelected ? '1px solid var(--accent-color, #0969da)' : '1px solid transparent',
                        color: isPhaseSelected ? 'var(--accent-color, #0969da)' : 'var(--text-primary, #24292f)',
                        fontWeight: isPhaseSelected ? 600 : 500,
                        fontSize: '0.84rem',
                      }}
                    >
                      <div style={{ display: 'flex', alignItems: 'center', gap: '6px', minWidth: 0, overflow: 'hidden' }}>
                        <span onClick={(e) => togglePhaseExpand(phase.id, e)} style={{ display: 'flex', alignItems: 'center', padding: '2px', cursor: 'pointer' }}>
                          {isExpanded ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
                        </span>
                        <Flag size={15} style={{ flexShrink: 0 }} />
                        <span style={{ whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>{phase.name}</span>
                      </div>

                      <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexShrink: 0 }}>
                        {isPhaseHovered && (
                          <button
                            onClick={(e) => {
                              e.stopPropagation();
                              setEditingPhase(phase);
                              setEditPhaseName(phase.name);
                            }}
                            title="Đổi tên giai đoạn"
                            style={{
                              background: 'transparent',
                              border: 'none',
                              color: 'var(--text-secondary, #57606a)',
                              cursor: 'pointer',
                              padding: '2px 4px',
                              borderRadius: '4px',
                              display: 'flex',
                              alignItems: 'center',
                              justifyContent: 'center',
                              transition: 'color 0.15s ease',
                            }}
                            onMouseOver={(e) => (e.currentTarget.style.color = 'var(--accent-color, #0969da)')}
                            onMouseOut={(e) => (e.currentTarget.style.color = 'var(--text-secondary, #57606a)')}
                          >
                            <Pencil size={13} />
                          </button>
                        )}
                        <span
                          style={{
                            fontSize: '0.72rem',
                            padding: '1px 6px',
                            borderRadius: '10px',
                            background: 'rgba(128,128,128,0.15)',
                            color: 'var(--text-secondary, #57606a)',
                          }}
                        >
                          {getTaskCountForScope('phase', phase.id)}
                        </span>
                      </div>
                    </div>

                    {/* Feature Child Nodes */}
                    {isExpanded && (
                      <div style={{ marginLeft: '20px', display: 'flex', flexDirection: 'column', gap: '2px', borderLeft: '1px solid var(--border-color, #d0d7de)', paddingLeft: '8px' }}>
                        {phaseFeatures.length > 0 ? (
                          phaseFeatures.map((feat) => {
                            const isFeatSelected = selectedScope.type === 'feature' && selectedScope.featureId === feat.id;
                            const isFeatHovered = hoveredItemId === `feat-${feat.id}`;

                            return (
                              <div
                                key={feat.id}
                                onMouseEnter={() => setHoveredItemId(`feat-${feat.id}`)}
                                onMouseLeave={() => setHoveredItemId(null)}
                                onClick={() =>
                                  setSelectedScope({
                                    type: 'feature',
                                    featureId: feat.id,
                                    phaseId: phase.id,
                                    title: `Chức năng: ${feat.name}`,
                                  })
                                }
                                style={{
                                  display: 'flex',
                                  alignItems: 'center',
                                  justifyContent: 'space-between',
                                  padding: '6px 8px',
                                  borderRadius: '5px',
                                  cursor: 'pointer',
                                  background: isFeatSelected ? 'var(--active-bg, rgba(9, 105, 218, 0.08))' : 'transparent',
                                  border: isFeatSelected ? '1px solid var(--accent-color, #0969da)' : '1px solid transparent',
                                  color: isFeatSelected ? 'var(--accent-color, #0969da)' : 'var(--text-secondary, #57606a)',
                                  fontWeight: isFeatSelected ? 600 : 400,
                                  fontSize: '0.81rem',
                                }}
                              >
                                <div style={{ display: 'flex', alignItems: 'center', gap: '6px', minWidth: 0, overflow: 'hidden' }}>
                                  <Zap size={14} style={{ flexShrink: 0 }} />
                                  <span style={{ whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                                    <span style={{ opacity: 0.65, marginRight: '4px', fontSize: '0.75rem', fontFamily: 'monospace' }}>#{feat.id}</span>
                                    {feat.name}
                                  </span>
                                </div>

                                <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexShrink: 0 }}>
                                  {isFeatHovered && (
                                    <button
                                      onClick={(e) => {
                                        e.stopPropagation();
                                        setEditingFeature(feat);
                                        setEditFeatureName(feat.name);
                                        setEditFeaturePhaseId(feat.phase_id || phase.id);
                                        setEditFeatureDescription(feat.description || '');
                                      }}
                                      title="Chỉnh sửa chức năng"
                                      style={{
                                        background: 'transparent',
                                        border: 'none',
                                        color: 'var(--text-secondary, #57606a)',
                                        cursor: 'pointer',
                                        padding: '2px 4px',
                                        borderRadius: '4px',
                                        display: 'flex',
                                        alignItems: 'center',
                                        justifyContent: 'center',
                                        transition: 'color 0.15s ease',
                                      }}
                                      onMouseOver={(e) => (e.currentTarget.style.color = 'var(--accent-color, #0969da)')}
                                      onMouseOut={(e) => (e.currentTarget.style.color = 'var(--text-secondary, #57606a)')}
                                    >
                                      <Pencil size={12} />
                                    </button>
                                  )}
                                  <span
                                    style={{
                                      fontSize: '0.7rem',
                                      padding: '1px 5px',
                                      borderRadius: '10px',
                                      background: 'rgba(128,128,128,0.12)',
                                      color: 'var(--text-secondary, #57606a)',
                                    }}
                                  >
                                    {getTaskCountForScope('feature', feat.id)}
                                  </span>
                                </div>
                              </div>
                            );
                          })
                        ) : (
                          <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary, #57606a)', padding: '4px 8px', fontStyle: 'italic' }}>
                            Chưa có tính năng
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                );
              })
            ) : (
              /* If project has NO Phases: Direct Feature list */
              <div style={{ display: 'flex', flexDirection: 'column', gap: '2px' }}>
                <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary, #57606a)', padding: '4px 8px', fontStyle: 'italic' }}>
                  Danh sách Tính năng
                </div>
                {features.length > 0 ? (
                  features.map((feat) => {
                    const isFeatSelected = selectedScope.type === 'feature' && selectedScope.featureId === feat.id;
                    const isFeatHovered = hoveredItemId === `feat-${feat.id}`;

                    return (
                      <div
                        key={feat.id}
                        onMouseEnter={() => setHoveredItemId(`feat-${feat.id}`)}
                        onMouseLeave={() => setHoveredItemId(null)}
                        onClick={() =>
                          setSelectedScope({
                            type: 'feature',
                            featureId: feat.id,
                            title: `Chức năng: ${feat.name}`,
                          })
                        }
                        style={{
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'space-between',
                          padding: '7px 8px',
                          borderRadius: '6px',
                          cursor: 'pointer',
                          background: isFeatSelected ? 'var(--active-bg, rgba(9, 105, 218, 0.08))' : 'transparent',
                          border: isFeatSelected ? '1px solid var(--accent-color, #0969da)' : '1px solid transparent',
                          color: isFeatSelected ? 'var(--accent-color, #0969da)' : 'var(--text-primary, #24292f)',
                          fontWeight: isFeatSelected ? 600 : 500,
                          fontSize: '0.84rem',
                        }}
                      >
                        <div style={{ display: 'flex', alignItems: 'center', gap: '6px', minWidth: 0, overflow: 'hidden' }}>
                          <Zap size={15} style={{ flexShrink: 0 }} />
                          <span style={{ whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                            <span style={{ opacity: 0.65, marginRight: '4px', fontSize: '0.75rem', fontFamily: 'monospace' }}>#{feat.id}</span>
                            {feat.name}
                          </span>
                        </div>

                        <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexShrink: 0 }}>
                          {isFeatHovered && (
                            <button
                              onClick={(e) => {
                                e.stopPropagation();
                                setEditingFeature(feat);
                                setEditFeatureName(feat.name);
                                setEditFeaturePhaseId(feat.phase_id || null);
                                setEditFeatureDescription(feat.description || '');
                              }}
                              title="Chỉnh sửa chức năng"
                              style={{
                                background: 'transparent',
                                border: 'none',
                                color: 'var(--text-secondary, #57606a)',
                                cursor: 'pointer',
                                padding: '2px 4px',
                                borderRadius: '4px',
                                display: 'flex',
                                alignItems: 'center',
                                justifyContent: 'center',
                                transition: 'color 0.15s ease',
                              }}
                              onMouseOver={(e) => (e.currentTarget.style.color = 'var(--accent-color, #0969da)')}
                              onMouseOut={(e) => (e.currentTarget.style.color = 'var(--text-secondary, #57606a)')}
                            >
                              <Pencil size={12} />
                            </button>
                          )}
                          <span
                            style={{
                              fontSize: '0.72rem',
                              padding: '1px 6px',
                              borderRadius: '10px',
                              background: 'rgba(128,128,128,0.15)',
                              color: 'var(--text-secondary, #57606a)',
                            }}
                          >
                            {getTaskCountForScope('feature', feat.id)}
                          </span>
                        </div>
                      </div>
                    );
                  })
                ) : (
                  <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary, #57606a)', padding: '8px', fontStyle: 'italic', textAlign: 'center' }}>
                    Chưa có tính năng nào.
                  </div>
                )}
              </div>
            )}
          </div>
        </div>

        {/* PANEL 2: Kanban Board View (Right) */}
        <div style={{ flex: 1, height: '100%', display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
          {/* Scope indicator banner */}
          <div
            style={{
              padding: '8px 16px',
              borderBottom: '1px solid var(--border-color, #d0d7de)',
              background: 'var(--panel-bg, #f6f8fa)',
              fontSize: '0.84rem',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
            }}
          >
            <span style={{ fontSize: '0.88rem' }}>🎯</span>
            {selectedScope.title.startsWith('Giai đoạn:') ? (
              <>
                <span style={{ color: 'var(--text-secondary, #57606a)', fontWeight: 600 }}>Giai đoạn:</span>
                <span style={{ color: 'var(--text-primary, #24292f)', fontWeight: 700 }}>
                  {selectedScope.title.replace(/^Giai đoạn:\s*/, '')}
                </span>
              </>
            ) : selectedScope.title.startsWith('Chức năng:') ? (
              <>
                <span style={{ color: 'var(--text-secondary, #57606a)', fontWeight: 600 }}>
                  Chức năng {selectedScope.featureId ? `(#${selectedScope.featureId})` : ''}:
                </span>
                <span style={{ color: 'var(--text-primary, #24292f)', fontWeight: 700 }}>
                  {selectedScope.title.replace(/^Chức năng:\s*/, '')}
                </span>
              </>
            ) : (
              <span style={{ color: 'var(--text-primary, #24292f)', fontWeight: 700 }}>{selectedScope.title}</span>
            )}
          </div>

          {/* AI Command Bar (Vùng màu xanh - Ngay phía trên Control Kanban) */}
          <div style={{ padding: '10px 16px', borderBottom: '1px solid var(--border-color, #d0d7de)', background: 'var(--panel-bg, #f6f8fa)', display: 'flex', gap: '10px', alignItems: 'center', flexShrink: 0 }}>
            <form onSubmit={handleRunAiCommand} style={{ display: 'flex', gap: '10px', flex: 1 }}>
              <div style={{ position: 'relative', flex: 1, display: 'flex', alignItems: 'center' }}>
                <span style={{ position: 'absolute', left: '12px', fontSize: '0.9rem', pointerEvents: 'none' }}>🪄</span>
                <input
                  type="text"
                  value={aiCommand}
                  onChange={(e) => setAiCommand(e.target.value)}
                  placeholder="Nhập lệnh AI (ví dụ: 'tạo task Phân tích số liệu và tự động phân rã')..."
                  style={{
                    width: '100%',
                    padding: '8px 14px 8px 36px',
                    borderRadius: '8px',
                    border: '1px solid var(--border-color, #d0d7de)',
                    background: 'var(--bg-color, #ffffff)',
                    color: 'var(--text-primary, #24292f)',
                    fontSize: '0.88rem',
                    boxSizing: 'border-box',
                  }}
                />
              </div>
              <button
                type="submit"
                disabled={aiRunning}
                style={{
                  padding: '8px 20px',
                  borderRadius: '8px',
                  border: 'none',
                  background: 'var(--accent-color, #0969da)',
                  color: '#ffffff',
                  fontWeight: 600,
                  fontSize: '0.85rem',
                  cursor: 'pointer',
                  whiteSpace: 'nowrap',
                  boxShadow: '0 1px 2px rgba(0,0,0,0.1)',
                  opacity: aiRunning ? 0.7 : 1,
                }}
              >
                {aiRunning ? 'Đang xử lý...' : 'Chạy lệnh'}
              </button>
            </form>
          </div>

          <div style={{ flex: 1, height: 'calc(100% - 90px)', overflow: 'hidden' }}>
            <KanbanBoard
              key={`kb-${project.id}-${selectedScope.type}-${selectedScope.phaseId || 'all'}-${selectedScope.featureId || 'all'}-${refreshKey}`}
              selectedProjectId={project.id}
              selectedPhaseId={selectedScope.type === 'phase' ? selectedScope.phaseId : null}
              selectedFeatureId={selectedScope.type === 'feature' ? selectedScope.featureId : null}
              hideSidebar={true}
            />
          </div>
        </div>
      </div>

      {/* Modal create phase */}
      {showCreatePhase && (
        <div style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.5)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 999 }}>
          <form onSubmit={handleCreatePhase} style={{ background: 'var(--panel-bg, #ffffff)', padding: '24px', borderRadius: '8px', width: '380px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
            <h3 style={{ margin: 0, fontSize: '1.1rem', color: 'var(--text-primary, #24292f)' }}>Tạo Giai Đoạn Mới</h3>
            <input
              type="text"
              placeholder="Tên giai đoạn (ví dụ: Giai đoạn 1)"
              value={newPhaseName}
              onChange={(e) => setNewPhaseName(e.target.value)}
              autoFocus
              style={{ padding: '8px 12px', borderRadius: '6px', border: '1px solid var(--border-color, #d0d7de)', background: 'var(--bg-color, #ffffff)', color: 'var(--text-primary, #24292f)' }}
            />
            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px' }}>
              <button type="button" onClick={() => setShowCreatePhase(false)} style={{ padding: '6px 12px', borderRadius: '6px', border: 'none', background: 'transparent', cursor: 'pointer' }}>Hủy</button>
              <button type="submit" style={{ padding: '6px 14px', borderRadius: '6px', border: 'none', background: 'var(--accent-color, #0969da)', color: '#fff', fontWeight: 600, cursor: 'pointer' }}>Tạo mới</button>
            </div>
          </form>
        </div>
      )}

      {/* Modal edit phase (Đổi tên giai đoạn) */}
      {editingPhase && (
        <div style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.5)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 999 }}>
          <form onSubmit={handleUpdatePhase} style={{ background: 'var(--panel-bg, #ffffff)', padding: '24px 28px', borderRadius: '12px', width: '520px', maxWidth: '92vw', display: 'flex', flexDirection: 'column', gap: '16px', boxShadow: '0 12px 36px rgba(0,0,0,0.2)' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid var(--border-color, #d0d7de)', paddingBottom: '12px' }}>
              <h3 style={{ margin: 0, fontSize: '1.15rem', color: 'var(--text-primary, #24292f)', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Pencil size={18} color="#0969da" /> Đổi Tên Giai Đoạn
              </h3>
              <button type="button" onClick={() => setEditingPhase(null)} style={{ background: 'none', border: 'none', fontSize: '1.1rem', cursor: 'pointer', color: '#57606a' }}>✕</button>
            </div>

            <div>
              <label style={{ display: 'block', fontSize: '0.84rem', fontWeight: 600, marginBottom: '6px', color: 'var(--text-primary, #24292f)' }}>Tên Giai Đoạn Mới *</label>
              <input
                type="text"
                placeholder="Nhập tên giai đoạn mới..."
                value={editPhaseName}
                onChange={(e) => setEditPhaseName(e.target.value)}
                autoFocus
                required
                style={{ width: '100%', padding: '10px 14px', borderRadius: '8px', border: '1px solid var(--border-color, #d0d7de)', background: 'var(--bg-color, #ffffff)', color: 'var(--text-primary, #24292f)', fontSize: '0.92rem' }}
              />
            </div>

            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '12px', paddingTop: '12px', borderTop: '1px solid var(--border-color, #e1e4e8)' }}>
              <button type="button" onClick={() => setEditingPhase(null)} style={{ padding: '8px 16px', borderRadius: '8px', border: '1px solid var(--border-color, #d0d7de)', background: 'transparent', cursor: 'pointer', fontSize: '0.88rem' }}>Hủy</button>
              <button type="submit" style={{ padding: '8px 22px', borderRadius: '8px', border: 'none', background: 'var(--accent-color, #0969da)', color: '#fff', fontWeight: 600, cursor: 'pointer', fontSize: '0.88rem' }}>Lưu thay đổi</button>
            </div>
          </form>
        </div>
      )}

      {/* Modal create feature */}
      {showCreateFeature && (
        <div style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.5)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 999 }}>
          <form onSubmit={handleCreateFeature} style={{ background: 'var(--panel-bg, #ffffff)', padding: '24px 28px', borderRadius: '12px', width: '580px', maxWidth: '92vw', display: 'flex', flexDirection: 'column', gap: '16px', boxShadow: '0 12px 36px rgba(0,0,0,0.2)' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid var(--border-color, #d0d7de)', paddingBottom: '12px' }}>
              <h3 style={{ margin: 0, fontSize: '1.15rem', color: 'var(--text-primary, #24292f)', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Zap size={20} color="#0969da" /> Tạo Tính Năng / Hạng Mục Mới
              </h3>
              <button type="button" onClick={() => setShowCreateFeature(false)} style={{ background: 'none', border: 'none', fontSize: '1.1rem', cursor: 'pointer', color: '#57606a' }}>✕</button>
            </div>

            {phases.length > 0 && (
              <div>
                <label style={{ display: 'block', fontSize: '0.82rem', fontWeight: 600, marginBottom: '6px', color: 'var(--text-primary, #24292f)' }}>Giai Đoạn *</label>
                <select
                  value={targetPhaseId || (phases[0] ? phases[0].id : '')}
                  onChange={(e) => setTargetPhaseId(Number(e.target.value))}
                  style={{ width: '100%', padding: '9px 12px', borderRadius: '7px', border: '1px solid var(--border-color, #d0d7de)', background: 'var(--bg-color, #ffffff)', color: 'var(--text-primary, #24292f)', fontSize: '0.88rem' }}
                >
                  {phases.map((p) => (
                    <option key={p.id} value={p.id}>{p.name}</option>
                  ))}
                </select>
              </div>
            )}

            <div>
              <label style={{ display: 'block', fontSize: '0.82rem', fontWeight: 600, marginBottom: '6px', color: 'var(--text-primary, #24292f)' }}>Tên Tính Năng / Hạng Mục Công Việc *</label>
              <input
                type="text"
                placeholder="VD: Quản lý Người dùng / Nghiên cứu Thị trường & Phân tích Đối thủ..."
                value={newFeatureName}
                onChange={(e) => setNewFeatureName(e.target.value)}
                autoFocus
                required
                style={{ width: '100%', padding: '9px 12px', borderRadius: '7px', border: '1px solid var(--border-color, #d0d7de)', background: 'var(--bg-color, #ffffff)', color: 'var(--text-primary, #24292f)', fontSize: '0.9rem' }}
              />
            </div>

            <div>
              <label style={{ display: 'block', fontSize: '0.82rem', fontWeight: 600, marginBottom: '6px', color: 'var(--text-primary, #24292f)' }}>Mô Tả Chi Tiết (Xuống hàng / Multi-line supported)</label>
              <textarea
                placeholder="Mô tả cụ thể yêu cầu, mục tiêu cần đạt, danh sách các tiêu chí chấp nhận (Acceptance Criteria)...&#10;(Ấn Enter để xuống hàng)"
                value={newFeatureDescription}
                onChange={(e) => setNewFeatureDescription(e.target.value)}
                rows={4}
                style={{ width: '100%', padding: '10px 12px', borderRadius: '7px', border: '1px solid var(--border-color, #d0d7de)', background: 'var(--bg-color, #ffffff)', color: 'var(--text-primary, #24292f)', fontSize: '0.88rem', resize: 'vertical', lineHeight: '1.5' }}
              />
            </div>

            <div style={{ background: 'rgba(9, 105, 218, 0.04)', padding: '14px', borderRadius: '8px', border: '1px solid rgba(9, 105, 218, 0.2)' }}>
              <label style={{ display: 'block', fontSize: '0.84rem', fontWeight: 700, marginBottom: '6px', color: '#0969da' }}>
                🔄 Áp Dụng Collaboration Pattern (Quy Trình Multi-Agent Tự Động Sinh Tasks):
              </label>
              <select
                value={selectedPatternId}
                onChange={(e) => setSelectedPatternId(e.target.value)}
                style={{ width: '100%', padding: '9px 12px', borderRadius: '7px', border: '1px solid var(--border-color, #d0d7de)', background: 'var(--bg-color, #ffffff)', color: 'var(--text-primary, #24292f)', fontSize: '0.88rem' }}
              >
                <option value="">-- Không áp dụng (Tạo khung rỗng để tự tạo công việc thủ công) --</option>
                {patterns.map((pat) => (
                  <option key={pat.id} value={pat.id}>
                    {pat.name} ({pat.category || 'Standard'})
                  </option>
                ))}
                {patterns.length === 0 && (
                  <>
                    <option value="pattern_feature_dev">Quy Trình Phát Triển Tính Năng (Feature Dev Loop)</option>
                    <option value="pattern_research_synthesis">Quy Trình Nghiên Cứu & Báo Cáo Chuyên Sâu (Research & Synthesis)</option>
                    <option value="pattern_content_marketing">Quy Trình Sáng Tạo Nội Dung & Marketing (Content & Copywriting)</option>
                  </>
                )}
              </select>
              {selectedPatternId && (
                <div style={{ marginTop: '8px', fontSize: '0.78rem', color: '#57606a', background: '#ffffff', padding: '8px 10px', borderRadius: '6px', border: '1px solid #d0d7de' }}>
                  💡 Khi chọn Pattern này, hệ thống sẽ tự động tạo chuỗi các công việc (Tasks) phân công cho đúng Agent chuyên trách theo các bước quy trình, bao gồm thực thi song song và nghiệm thu.
                </div>
              )}
            </div>

            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', paddingTop: '10px', borderTop: '1px solid var(--border-color, #e1e4e8)' }}>
              <button type="button" onClick={() => setShowCreateFeature(false)} style={{ padding: '8px 16px', borderRadius: '7px', border: '1px solid var(--border-color, #d0d7de)', background: 'transparent', cursor: 'pointer', fontSize: '0.85rem' }}>Hủy</button>
              <button type="submit" style={{ padding: '8px 20px', borderRadius: '7px', border: 'none', background: 'var(--accent-color, #0969da)', color: '#fff', fontWeight: 600, cursor: 'pointer', fontSize: '0.85rem' }}>Tạo Tính Năng</button>
            </div>
          </form>
        </div>
      )}

      {/* Modal edit feature */}
      {editingFeature && (
        <div style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.5)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 999 }}>
          <form onSubmit={handleUpdateFeature} style={{ background: 'var(--panel-bg, #ffffff)', padding: '24px 28px', borderRadius: '12px', width: '580px', maxWidth: '92vw', maxHeight: '88vh', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '16px', boxShadow: '0 12px 36px rgba(0,0,0,0.2)' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid var(--border-color, #d0d7de)', paddingBottom: '12px' }}>
              <h3 style={{ margin: 0, fontSize: '1.15rem', color: 'var(--text-primary, #24292f)', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Pencil size={18} color="#0969da" /> Chỉnh Sửa Tính Năng / Hạng Mục
              </h3>
              <button type="button" onClick={() => setEditingFeature(null)} style={{ background: 'none', border: 'none', fontSize: '1.1rem', cursor: 'pointer', color: '#57606a' }}>✕</button>
            </div>

            {phases.length > 0 && (
              <div>
                <label style={{ display: 'block', fontSize: '0.82rem', fontWeight: 600, marginBottom: '6px', color: 'var(--text-primary, #24292f)' }}>Giai Đoạn</label>
                <select
                  value={editFeaturePhaseId || (phases[0] ? phases[0].id : '')}
                  onChange={(e) => setEditFeaturePhaseId(Number(e.target.value))}
                  style={{ width: '100%', padding: '9px 12px', borderRadius: '7px', border: '1px solid var(--border-color, #d0d7de)', background: 'var(--bg-color, #ffffff)', color: 'var(--text-primary, #24292f)', fontSize: '0.88rem' }}
                >
                  {phases.map((p) => (
                    <option key={p.id} value={p.id}>{p.name}</option>
                  ))}
                </select>
              </div>
            )}

            <div>
              <label style={{ display: 'block', fontSize: '0.82rem', fontWeight: 600, marginBottom: '6px', color: 'var(--text-primary, #24292f)' }}>Tên Tính Năng / Hạng Mục Công Việc *</label>
              <input
                type="text"
                placeholder="Tên tính năng"
                value={editFeatureName}
                onChange={(e) => setEditFeatureName(e.target.value)}
                autoFocus
                required
                style={{ width: '100%', padding: '9px 12px', borderRadius: '7px', border: '1px solid var(--border-color, #d0d7de)', background: 'var(--bg-color, #ffffff)', color: 'var(--text-primary, #24292f)', fontSize: '0.9rem' }}
              />
            </div>

            <div>
              <label style={{ display: 'block', fontSize: '0.82rem', fontWeight: 600, marginBottom: '6px', color: 'var(--text-primary, #24292f)' }}>Mô Tả Chi Tiết (Xuống hàng / Multi-line supported)</label>
              <textarea
                placeholder="Mô tả chức năng chi tiết..."
                value={editFeatureDescription}
                onChange={(e) => setEditFeatureDescription(e.target.value)}
                rows={4}
                style={{ width: '100%', padding: '10px 12px', borderRadius: '7px', border: '1px solid var(--border-color, #d0d7de)', background: 'var(--bg-color, #ffffff)', color: 'var(--text-primary, #24292f)', fontSize: '0.88rem', resize: 'vertical', lineHeight: '1.5' }}
              />
            </div>

            <div style={{ background: 'rgba(9, 105, 218, 0.04)', padding: '14px', borderRadius: '8px', border: '1px solid rgba(9, 105, 218, 0.2)', display: 'flex', flexDirection: 'column', gap: '10px' }}>
              <label style={{ display: 'block', fontSize: '0.84rem', fontWeight: 700, color: '#0969da' }}>
                🔄 Đổi hoặc Khởi tạo Collaboration Pattern:
              </label>
              <select
                value={editPatternId}
                onChange={(e) => {
                  const val = e.target.value;
                  setEditPatternId(val);
                  if (val) setApplyPatternOnEdit(true);
                }}
                style={{ width: '100%', padding: '9px 12px', borderRadius: '7px', border: '1px solid var(--border-color, #d0d7de)', background: 'var(--bg-color, #ffffff)', color: 'var(--text-primary, #24292f)', fontSize: '0.88rem' }}
              >
                <option value="">-- Giữ nguyên công việc hiện tại --</option>
                {patterns.map((pat) => (
                  <option key={pat.id} value={pat.id}>
                    {pat.name} ({pat.category || 'Standard'})
                  </option>
                ))}
                {patterns.length === 0 && (
                  <>
                    <option value="pat_feature_dev">Quy Trình Phát Triển Tính Năng (Feature Dev Loop)</option>
                    <option value="pat_research_content">Quy Trình Nghiên Cứu & Báo Cáo Chuyên Sâu (Research & Synthesis)</option>
                  </>
                )}
              </select>

              {editPatternId && (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                  <label style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '0.82rem', color: 'var(--text-primary, #24292f)', fontWeight: 600, cursor: 'pointer', marginTop: '4px' }}>
                    <input
                      type="checkbox"
                      checked={applyPatternOnEdit}
                      onChange={(e) => setApplyPatternOnEdit(e.target.checked)}
                    />
                    ⚡ Tự động sinh danh sách Tasks theo các bước của Pattern mới này
                  </label>
                  <div style={{ fontSize: '0.78rem', color: '#0969da', background: '#ffffff', padding: '8px 10px', borderRadius: '6px', border: '1px solid rgba(9, 105, 218, 0.2)' }}>
                    💡 Khi nhấn "Lưu Thay Đổi", hệ thống sẽ tự động khởi tạo danh sách Tasks theo quy trình Multi-Agent tương ứng cho tính năng này.
                  </div>
                </div>
              )}
            </div>

            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', paddingTop: '10px', borderTop: '1px solid var(--border-color, #e1e4e8)' }}>
              <button type="button" onClick={() => setEditingFeature(null)} style={{ padding: '8px 16px', borderRadius: '7px', border: '1px solid var(--border-color, #d0d7de)', background: 'transparent', cursor: 'pointer', fontSize: '0.85rem' }}>Hủy</button>
              <button type="submit" style={{ padding: '8px 20px', borderRadius: '7px', border: 'none', background: 'var(--accent-color, #0969da)', color: '#fff', fontWeight: 600, cursor: 'pointer', fontSize: '0.85rem' }}>Lưu Thay Đổi</button>
            </div>
          </form>
        </div>
      )}

      {/* Modal create task */}
      {showCreateTaskModal && (
        <div style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.5)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 999 }}>
          <form onSubmit={handleCreateTask} style={{ background: 'var(--panel-bg, #ffffff)', padding: '28px 32px', borderRadius: '14px', width: '680px', maxWidth: '94vw', display: 'flex', flexDirection: 'column', gap: '18px', boxShadow: '0 16px 44px rgba(0,0,0,0.22)' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid var(--border-color, #d0d7de)', paddingBottom: '14px' }}>
              <h3 style={{ margin: 0, fontSize: '1.2rem', color: 'var(--text-primary, #24292f)', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '10px' }}>
                <PlusCircle size={22} color="#0969da" /> Thêm Công Việc Mới
              </h3>
              <button type="button" onClick={() => setShowCreateTaskModal(false)} style={{ background: 'none', border: 'none', fontSize: '1.2rem', cursor: 'pointer', color: '#57606a' }}>✕</button>
            </div>

            <div>
              <label style={{ display: 'block', fontSize: '0.84rem', fontWeight: 600, marginBottom: '6px', color: 'var(--text-primary, #24292f)' }}>Tên Công Việc *</label>
              <input
                type="text"
                placeholder="VD: Thu thập yêu cầu quy trình / Viết báo cáo phân tích đối thủ / Lập trình API..."
                value={newTaskTitle}
                onChange={(e) => setNewTaskTitle(e.target.value)}
                autoFocus
                required
                style={{ width: '100%', padding: '10px 14px', borderRadius: '8px', border: '1px solid var(--border-color, #d0d7de)', background: 'var(--bg-color, #ffffff)', color: 'var(--text-primary, #24292f)', fontSize: '0.92rem' }}
              />
            </div>

            <div>
              <label style={{ display: 'block', fontSize: '0.84rem', fontWeight: 600, marginBottom: '6px', color: 'var(--text-primary, #24292f)' }}>Mô Tả Chi Tiết (Xuống hàng / Multi-line supported)</label>
              <textarea
                placeholder="Mô tả cụ thể nội dung việc cần thực hiện, tiêu chuẩn hoàn thành, các ghi chú quan trọng...&#10;(Ấn Enter để xuống hàng)"
                value={newTaskDescription}
                onChange={(e) => setNewTaskDescription(e.target.value)}
                rows={5}
                style={{ width: '100%', padding: '12px 14px', borderRadius: '8px', border: '1px solid var(--border-color, #d0d7de)', background: 'var(--bg-color, #ffffff)', color: 'var(--text-primary, #24292f)', fontSize: '0.9rem', resize: 'vertical', lineHeight: '1.55' }}
              />
            </div>

            <div>
              <label style={{ display: 'block', fontSize: '0.84rem', fontWeight: 600, marginBottom: '6px', color: 'var(--text-primary, #24292f)' }}>Nhân Sự / Agent Phụ Trách</label>
              <select
                value={newTaskAssignee}
                onChange={(e) => setNewTaskAssignee(e.target.value)}
                style={{ width: '100%', padding: '10px 14px', borderRadius: '8px', border: '1px solid var(--border-color, #d0d7de)', background: 'var(--bg-color, #ffffff)', color: 'var(--text-primary, #24292f)', fontSize: '0.9rem', fontWeight: 500 }}
              >
                <option value="emp_lead_pm">👩‍💼 Sarah (Lead PM / Điều Phối Viên)</option>
                <option value="emp_researcher">🔍 Senior Researcher (Nghiên Cứu)</option>
                <option value="emp_developer">💻 Senior Fullstack Developer (Lập Trình)</option>
                <option value="emp_qa">🛡️ James (QA & Audit Reviewer / Kiểm Thử)</option>
                <option value="emp_writer">📝 Chloe (Content & Marketing Lead / Viết Bài)</option>
                <option value="emp_human">👤 User / Founder (Nghiệm Thu Thủ Công)</option>
              </select>

              {/* Dynamic Agent / Human Info Badge */}
              {newTaskAssignee === 'emp_human' ? (
                <div style={{ marginTop: '8px', display: 'flex', alignItems: 'center', gap: '8px', background: 'rgba(99, 102, 241, 0.08)', padding: '10px 12px', borderRadius: '8px', border: '1px solid rgba(99, 102, 241, 0.25)', fontSize: '0.8rem', color: '#4f46e5' }}>
                  <span style={{ fontSize: '1.1rem' }}>👤</span>
                  <div>
                    <strong style={{ fontWeight: 700 }}>Human Checkpoint:</strong> Nhiệm vụ được giao cho Con Người. Quy trình sẽ tạm dừng tại đây để User / Founder phê duyệt thủ công.
                  </div>
                </div>
              ) : (
                <div style={{ marginTop: '8px', display: 'flex', alignItems: 'center', gap: '8px', background: 'rgba(9, 105, 218, 0.06)', padding: '10px 12px', borderRadius: '8px', border: '1px solid rgba(9, 105, 218, 0.2)', fontSize: '0.8rem', color: '#0969da' }}>
                  <span style={{ fontSize: '1.1rem' }}>🤖</span>
                  <div>
                    <strong style={{ fontWeight: 700 }}>Autonomous AI Agent:</strong> Tác nhân AI hoạt động tự động bằng LLM Engine, tạo artifacts và ghi log thực thi chi tiết.
                  </div>
                </div>
              )}
            </div>

            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '12px', paddingTop: '12px', borderTop: '1px solid var(--border-color, #e1e4e8)', marginTop: '4px' }}>
              <button type="button" onClick={() => setShowCreateTaskModal(false)} style={{ padding: '9px 18px', borderRadius: '8px', border: '1px solid var(--border-color, #d0d7de)', background: 'transparent', cursor: 'pointer', fontSize: '0.88rem' }}>Hủy</button>
              <button type="submit" disabled={creatingTask} style={{ padding: '9px 24px', borderRadius: '8px', border: 'none', background: 'var(--accent-color, #0969da)', color: '#fff', fontWeight: 600, cursor: 'pointer', fontSize: '0.88rem' }}>{creatingTask ? 'Đang tạo...' : 'Tạo Công Việc'}</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
