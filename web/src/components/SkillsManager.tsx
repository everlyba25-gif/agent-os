"use client";

import React, { useState, useEffect, useRef } from 'react';
import { useAppModal } from './AppModalProvider';
import ReactMarkdown from 'react-markdown';
import { getApiUrl } from '../utils/api';
import { LearningSkillsModal } from './LearningSkillsModal';

const preprocessMarkdown = (text: string): string => {
  if (!text) return '';
  const parts = text.split('```');
  for (let i = 0; i < parts.length; i++) {
    if (i % 2 === 0) {
      let part = parts[i].replace(/<br\s*\/?>/gi, '\n');
      
      // Insert newlines before inline headings, bullet points, and numbered lists if they lack one
      part = part.replace(/\s+(#{1,6})\s+/g, '\n\n$1 ');
      part = part.replace(/\s+\*\s+/g, '\n* ');
      part = part.replace(/\s+-\s+/g, '\n- ');
      part = part.replace(/\s+(\d+\.)\s+/g, '\n$1 ');

      parts[i] = part
        .split('\n')
        .map(line => {
          if (!line.trim()) return '';
          return line.endsWith('  ') ? line : line + '  ';
        })
        .join('\n');
    }
  }
  return parts.join('```');
};

export default function SkillsManager() {
  const [installedSkills, setInstalledSkills] = useState<any[]>([]);
  const [draftedSkills, setDraftedSkills] = useState<any[]>([]);
  const [activeSkill, setActiveSkill] = useState<any | null>(null);

  const { showAlert, showConfirm } = useAppModal();
  const [loading, setLoading] = useState(true);
  const [folderPath, setFolderPath] = useState("");
  const [activeTab, setActiveTab] = useState<'installed' | 'marketplace' | 'featured'>('installed');
  const [searchTerm, setSearchTerm] = useState('');
  const [isLearningModalOpen, setIsLearningModalOpen] = useState(false);
  
  const fileInputRef = useRef<HTMLInputElement>(null);

  const fetchSkills = async () => {
    try {
      const [installedRes, draftedRes] = await Promise.all([
        fetch(getApiUrl('/skills/installed')),
        fetch(getApiUrl('/skills/drafts'))
      ]);
      const installedData = await installedRes.json();
      const draftedData = await draftedRes.json();
      
      setInstalledSkills(installedData.skills || []);
      setDraftedSkills(draftedData.skills || []);
      setLoading(false);
    } catch (err) {
      console.error("Failed to fetch skills", err);
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSkills();
  }, []);

  const handleDeploy = async (skillName: string) => {
    try {
      const res = await fetch(getApiUrl(`/skills/drafts/${skillName}/deploy`), { method: 'POST' });
      if (res.ok) {
        showAlert('Thành công', `Skill ${skillName} deployed successfully!`);
        fetchSkills();
        if (activeSkill?.id === skillName) setActiveSkill(null);
      } else {
        showAlert('Lỗi', "Failed to deploy skill.");
      }
    } catch (err) {
      showAlert('Lỗi', "Error deploying skill.");
    }
  };

  const handleDelete = (skillName: string) => {
    showConfirm('Xác nhận', `Are you sure you want to delete the skill '${skillName}'?`, async () => {
      try {
        const res = await fetch(getApiUrl(`/skills/${skillName}`), { method: 'DELETE' });
        if (res.ok) {
          fetchSkills();
          if (activeSkill?.id === skillName) setActiveSkill(null);
        } else {
          const errData = await res.json();
          showAlert('Lỗi', `Failed to delete: ${errData.detail}`);
        }
      } catch (err) {
        showAlert('Lỗi', "Error deleting skill.");
      }
    });
  };

  const handleToggleState = async (skillName: string, currentState: string) => {
    const newState = currentState === 'disabled' ? 'active' : 'disabled';
    try {
      const res = await fetch(getApiUrl(`/skills/${skillName}/state`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ state: newState })
      });
      if (res.ok) {
        fetchSkills();
        if (activeSkill?.id === skillName) {
          setActiveSkill({...activeSkill, usage: {...activeSkill.usage, state: newState}});
        }
      } else {
        const errData = await res.json();
        showAlert('Lỗi', `Failed to toggle state: ${errData.detail}`);
      }
    } catch (err) {
      showAlert('Lỗi', "Error toggling state.");
    }
  };

  const handleImportFolder = async () => {
    if (!folderPath.trim()) return;
    try {
      const res = await fetch(getApiUrl('/skills/import/folder'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ path: folderPath.trim() })
      });
      if (res.ok) {
        showAlert('Thành công', "Folder imported successfully!");
        setFolderPath("");
        fetchSkills();
      } else {
        const errData = await res.json();
        showAlert('Lỗi', `Failed to import folder: ${errData.detail}`);
      }
    } catch (err) {
      showAlert('Lỗi', "Error importing folder.");
    }
  };

  const handleImportZip = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;

    const formData = new FormData();
    formData.append("file", file);

    try {
      const res = await fetch(getApiUrl('/skills/import/zip'), {
        method: 'POST',
        body: formData
      });
      if (res.ok) {
        showAlert('Thành công', "ZIP imported successfully!");
        fetchSkills();
      } else {
        const errData = await res.json();
        showAlert('Lỗi', `Failed to import ZIP: ${errData.detail}`);
      }
    } catch (err) {
      showAlert('Lỗi', "Error importing ZIP.");
    }
    
    if (fileInputRef.current) fileInputRef.current.value = '';
  };

  const filteredInstalled = installedSkills.filter(s => 
    s.name.toLowerCase().includes(searchTerm.toLowerCase()) || 
    s.description?.toLowerCase().includes(searchTerm.toLowerCase())
  );

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', gap: '20px', overflowY: 'auto' }}>
      {/* Header */}
      <div>
        <span style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '1px' }}>E-PAA Workspace Marketplace</span>
        <h1 style={{ fontSize: '1.8rem', color: '#fff', fontWeight: 700, marginTop: '2px' }}>Skills Browser</h1>
        <p style={{ color: 'var(--text-secondary)', marginTop: '4px' }}>Discover, install, and manage skills across your local workspace and Skills Hub.</p>
      </div>

      {/* Detail overlay view if activeSkill is selected */}
      {activeSkill && (
        <div style={{ background: 'var(--panel-bg)', border: '1px solid var(--border-color)', borderRadius: '12px', padding: '24px', position: 'relative' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <h2 style={{ color: 'var(--accent-color)', margin: 0 }}>{activeSkill.name}</h2>
            <button 
              onClick={() => setActiveSkill(null)}
              style={{ background: 'none', border: 'none', color: '#fff', fontSize: '1.2rem', cursor: 'pointer' }}
            >
              &times; Close Details
            </button>
          </div>
          <div style={{ background: 'rgba(0,0,0,0.3)', padding: '20px', borderRadius: '8px', overflowX: 'auto', maxHeight: '400px', overflowY: 'auto' }}>
            <ReactMarkdown>{preprocessMarkdown(activeSkill.content)}</ReactMarkdown>
          </div>
        </div>
      )}

      {/* Controls: Inner Tabs + Search */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '16px' }}>
        <div className="skills-tab-bar" style={{ borderBottom: 'none', margin: 0, padding: 0 }}>
          <div 
            className={`skills-tab ${activeTab === 'installed' ? 'active' : ''}`}
            onClick={() => setActiveTab('installed')}
          >
            Installed ({installedSkills.length + draftedSkills.length})
          </div>
          <div 
            className={`skills-tab ${activeTab === 'marketplace' ? 'active' : ''}`}
            onClick={() => setActiveTab('marketplace')}
          >
            Marketplace
          </div>
          <div 
            className={`skills-tab ${activeTab === 'featured' ? 'active' : ''}`}
            onClick={() => setActiveTab('featured')}
          >
            Featured
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <button
            type="button"
            onClick={() => setIsLearningModalOpen(true)}
            title="Xem & Phê duyệt các Kỹ năng do AI tự học và đề xuất (Continuous Learning)"
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              background: 'rgba(163, 113, 247, 0.15)',
              border: '1px solid rgba(163, 113, 247, 0.4)',
              color: '#d2a8ff',
              padding: '7px 12px',
              borderRadius: '8px',
              fontSize: '0.85rem',
              fontWeight: 600,
              cursor: 'pointer',
              transition: 'all 0.2s ease',
            }}
          >
            <span>🧠</span>
            <span>Đề xuất Tự học (Learning)</span>
          </button>

          <input 
            type="text" 
            placeholder="Search by name, tags, or description..." 
            value={searchTerm}
            onChange={e => setSearchTerm(e.target.value)}
            style={{ width: '280px', background: 'rgba(0,0,0,0.3)', border: '1px solid var(--border-color)', borderRadius: '8px', padding: '8px 14px', color: '#fff', fontSize: '0.9rem' }}
          />
        </div>
      </div>

      {/* Main Grid View */}
      {activeTab === 'installed' && (
        <div className="skills-grid">
          {/* Drafted skills as cards with alert indicator */}
          {draftedSkills.map(skill => (
            <div key={`draft-${skill.id}`} className="skills-browser-card" style={{ borderStyle: 'dashed', borderColor: 'rgba(210, 153, 34, 0.4)' }}>
              <div>
                <div className="skills-browser-card-header">
                  <div className="skills-browser-card-title">⚠️ {skill.name}</div>
                  <span className="badge pending">DRAFT</span>
                </div>
                <div className="skills-browser-card-desc">{skill.description || 'No description provided.'}</div>
              </div>
              <div className="skills-browser-card-meta">
                <button className="deploy-btn" style={{ margin: 0 }} onClick={() => handleDeploy(skill.id)}>Deploy Skill</button>
              </div>
            </div>
          ))}

          {/* Installed skills */}
          {filteredInstalled.map(skill => {
            const isDisabled = skill.usage?.state === 'disabled';
            return (
              <div key={`installed-${skill.id}`} className="skills-browser-card" style={{ opacity: isDisabled ? 0.6 : 1 }}>
                <div>
                  <div className="skills-browser-card-header">
                    <div className="skills-browser-card-title">✨ {skill.name}</div>
                    <span className={`badge ${isDisabled ? 'disabled' : 'active'}`}>{isDisabled ? 'DISABLED' : 'INSTALLED'}</span>
                  </div>
                  <div className="skills-browser-card-desc">{skill.description || 'No description provided.'}</div>
                </div>
                <div className="skills-browser-card-meta">
                  <button 
                    onClick={() => setActiveSkill(skill)}
                    className="deploy-btn" 
                    style={{ margin: 0, background: 'rgba(255,255,255,0.05)', border: '1px solid var(--border-color)', color: '#fff' }}
                  >
                    Details
                  </button>
                  <div style={{ display: 'flex', gap: '8px' }}>
                    <button 
                      onClick={() => handleToggleState(skill.id, skill.usage?.state || 'active')}
                      className="deploy-btn" 
                      style={{ margin: 0, background: isDisabled ? '#2ea043' : 'rgba(255,255,255,0.1)', color: '#fff' }}
                    >
                      {isDisabled ? 'Enable' : 'Disable'}
                    </button>
                    <button 
                      onClick={() => handleDelete(skill.id)}
                      className="deploy-btn" 
                      style={{ margin: 0, background: '#f85149', color: '#fff' }}
                    >
                      Uninstall
                    </button>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {activeTab === 'marketplace' && (
        <div style={{ padding: '40px', textAlign: 'center', color: 'var(--text-secondary)' }}>
          <h3>E-PAA Marketplace Hub</h3>
          <p style={{ marginTop: '8px' }}>Connect to internet to discover new plugins and remote agent tools.</p>
        </div>
      )}

      {activeTab === 'featured' && (
        <div style={{ padding: '40px', textAlign: 'center', color: 'var(--text-secondary)' }}>
          <h3>Featured Tools</h3>
          <p style={{ marginTop: '8px' }}>Hand-picked automated integrations for developers.</p>
        </div>
      )}

      {/* Advanced Import Controls */}
      <div style={{ background: 'var(--panel-bg)', border: '1px solid var(--border-color)', borderRadius: '12px', padding: '20px', marginTop: '24px', display: 'flex', gap: '30px', flexWrap: 'wrap' }}>
        <div style={{ flex: 1, minWidth: '260px' }}>
          <strong style={{ display: 'block', color: '#fff', marginBottom: '8px' }}>Import Local Folder</strong>
          <div style={{ display: 'flex', gap: '8px' }}>
            <input 
              type="text" 
              placeholder="Absolute folder path..." 
              value={folderPath}
              onChange={(e) => setFolderPath(e.target.value)}
              style={{ flex: 1, padding: '8px 12px', borderRadius: '6px', border: '1px solid var(--border-color)', background: 'rgba(0,0,0,0.3)', color: '#fff', fontSize: '0.85rem' }}
            />
            <button className="deploy-btn" style={{ margin: 0 }} onClick={handleImportFolder}>Import</button>
          </div>
        </div>
        <div style={{ flex: 1, minWidth: '260px' }}>
          <strong style={{ display: 'block', color: '#fff', marginBottom: '8px' }}>Import zip Bundle</strong>
          <input 
            type="file" 
            accept=".zip" 
            ref={fileInputRef}
            onChange={handleImportZip}
            style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}
          />
        </div>
      </div>

      <LearningSkillsModal
        isOpen={isLearningModalOpen}
        onClose={() => setIsLearningModalOpen(false)}
      />
    </div>
  );
}
