"use client";

import React, { useState, useMemo } from 'react';
import { ProjectItem } from '../types';
import ProjectGalleryHeader, { SortOption, ViewMode } from './ProjectGalleryHeader';
import ProjectCard from './ProjectCard';
import ProjectCardCreate from './ProjectCardCreate';
import CreateProjectModal from './CreateProjectModal';
import { Folder, Inbox } from 'lucide-react';

interface ProjectGalleryViewProps {
  projects: ProjectItem[];
  onSelectProject: (project: ProjectItem) => void;
  onCreateProject: (data: { name: string; icon: string; color: string; description?: string }) => void;
  onUpdateProject?: (project: ProjectItem) => void;
  onDeleteProject?: (project: ProjectItem) => void;
  isLoading?: boolean;
  onBack?: () => void;
}

export default function ProjectGalleryView({
  projects,
  onSelectProject,
  onCreateProject,
  onUpdateProject,
  onDeleteProject,
  isLoading = false,
  onBack
}: ProjectGalleryViewProps) {
  const [searchQuery, setSearchQuery] = useState('');
  const [sortBy, setSortBy] = useState<SortOption>('latest');
  const [viewMode, setViewMode] = useState<ViewMode>('grid');
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [editingProject, setEditingProject] = useState<ProjectItem | null>(null);

  // Filter and sort projects
  const filteredProjects = useMemo(() => {
    let result = [...projects];

    if (searchQuery.trim()) {
      const q = searchQuery.toLowerCase().trim();
      result = result.filter(
        (p) =>
          p.name.toLowerCase().includes(q) ||
          (p.description && p.description.toLowerCase().includes(q))
      );
    }

    result.sort((a, b) => {
      if (sortBy === 'name') {
        return a.name.localeCompare(b.name, 'vi', { sensitivity: 'base' });
      }
      if (sortBy === 'sources') {
        return (b.document_count || 0) - (a.document_count || 0);
      }
      // 'latest' default
      const dateA = a.updated_at ? new Date(a.updated_at).getTime() : (a.created_at ? new Date(a.created_at).getTime() : 0);
      const dateB = b.updated_at ? new Date(b.updated_at).getTime() : (b.created_at ? new Date(b.created_at).getTime() : 0);
      return dateB - dateA;
    });

    return result;
  }, [projects, searchQuery, sortBy]);

  const handleEditClick = (project: ProjectItem) => {
    setEditingProject(project);
    setIsModalOpen(true);
  };

  const handleModalSubmit = (data: { name: string; icon: string; color: string; description?: string }) => {
    if (editingProject && onUpdateProject) {
      onUpdateProject({
        ...editingProject,
        ...data
      });
    } else {
      onCreateProject(data);
    }
  };

  return (
    <div
      data-testid="project-gallery-view"
      style={{
        display: 'flex',
        flexDirection: 'column',
        width: '100%',
        height: '100%',
        background: '#f8fafc',
        overflow: 'hidden'
      }}
    >
      {/* Gallery Header */}
      <ProjectGalleryHeader
        searchQuery={searchQuery}
        onSearchChange={setSearchQuery}
        sortBy={sortBy}
        onSortChange={setSortBy}
        viewMode={viewMode}
        onViewModeChange={setViewMode}
        onCreateClick={() => {
          setEditingProject(null);
          setIsModalOpen(true);
        }}
        projectCount={projects.length}
        onBack={onBack}
      />

      {/* Main Content Area */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '32px' }}>
        {isLoading ? (
          <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '240px', color: '#64748b' }}>
            <span>Đang tải danh sách dự án...</span>
          </div>
        ) : filteredProjects.length === 0 && searchQuery ? (
          /* Empty search state */
          <div
            style={{
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              padding: '60px 20px',
              textAlign: 'center'
            }}
          >
            <div
              style={{
                width: '56px',
                height: '56px',
                borderRadius: '50%',
                background: '#f1f5f9',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                color: '#94a3b8',
                marginBottom: '16px'
              }}
            >
              <Inbox size={28} />
            </div>
            <h3 style={{ margin: '0 0 6px 0', fontSize: '1.1rem', fontWeight: 600, color: '#1e293b' }}>
              Không tìm thấy dự án phù hợp
            </h3>
            <p style={{ margin: 0, fontSize: '0.88rem', color: '#64748b' }}>
              Không có dự án nào khớp với từ khóa "{searchQuery}"
            </p>
          </div>
        ) : viewMode === 'grid' ? (
          /* Grid View matching Figure 2 */
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fill, minmax(260px, 1fr))',
              gap: '20px',
              maxWidth: '1600px',
              margin: '0 auto'
            }}
          >
            <ProjectCardCreate
              onClick={() => {
                setEditingProject(null);
                setIsModalOpen(true);
              }}
            />
            {filteredProjects.map((project) => (
              <ProjectCard
                key={project.id}
                project={project}
                onSelect={onSelectProject}
                onEdit={handleEditClick}
                onDelete={onDeleteProject}
              />
            ))}
          </div>
        ) : (
          /* List / Table View */
          <div
            style={{
              background: '#ffffff',
              borderRadius: '16px',
              border: '1px solid #e2e8f0',
              overflow: 'hidden',
              boxShadow: '0 1px 3px rgba(0,0,0,0.03)',
              maxWidth: '1600px',
              margin: '0 auto'
            }}
          >
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.88rem' }}>
              <thead>
                <tr style={{ background: '#f8fafc', borderBottom: '1px solid #e2e8f0', color: '#64748b', fontWeight: 600 }}>
                  <th style={{ padding: '14px 20px' }}>Dự án</th>
                  <th style={{ padding: '14px 20px', width: '160px' }}>Số tài liệu</th>
                  <th style={{ padding: '14px 20px', width: '200px' }}>Cập nhật gần nhất</th>
                </tr>
              </thead>
              <tbody>
                {filteredProjects.map((project) => {
                  const sourceCount = project.document_count ?? 0;
                  const formattedDate = project.updated_at
                    ? new Date(project.updated_at).toLocaleDateString('vi-VN')
                    : 'Mới tạo';

                  return (
                    <tr
                      key={project.id}
                      onClick={() => onSelectProject(project)}
                      style={{
                        borderBottom: '1px solid #f1f5f9',
                        cursor: 'pointer',
                        transition: 'background 0.15s ease'
                      }}
                      onMouseEnter={(e) => { e.currentTarget.style.background = '#f8fafc'; }}
                      onMouseLeave={(e) => { e.currentTarget.style.background = 'transparent'; }}
                    >
                      <td style={{ padding: '14px 20px', display: 'flex', alignItems: 'center', gap: '12px' }}>
                        <span style={{ fontSize: '1.4rem' }}>{project.icon || '📁'}</span>
                        <div>
                          <div style={{ fontWeight: 600, color: '#0f172a' }}>{project.name}</div>
                          {project.description && (
                            <div style={{ fontSize: '0.78rem', color: '#64748b' }}>{project.description}</div>
                          )}
                        </div>
                      </td>
                      <td style={{ padding: '14px 20px', color: '#475569' }}>
                        {sourceCount} tài liệu
                      </td>
                      <td style={{ padding: '14px 20px', color: '#64748b' }}>
                        {formattedDate}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Create / Edit Project Modal */}
      <CreateProjectModal
        isOpen={isModalOpen}
        onClose={() => {
          setIsModalOpen(false);
          setEditingProject(null);
        }}
        onSubmit={handleModalSubmit}
        initialData={editingProject}
      />
    </div>
  );
}
