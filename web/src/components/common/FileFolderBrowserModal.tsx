'use client';

import React, { useState, useEffect, useMemo } from 'react';
import { getApiUrl } from '../../utils/api';

export interface FileItem {
  name: string;
  path: string;
  is_dir: boolean;
  size: number;
  extension: string;
  modified_at: string;
}

export interface FileFolderBrowserModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSelect: (selectedPath: string) => void;
  initialPath?: string;
  mode?: 'file' | 'folder' | 'both';
  extensions?: string[];
  allowUpload?: boolean;
  title?: string;
}

export const FileFolderBrowserModal: React.FC<FileFolderBrowserModalProps> = ({
  isOpen,
  onClose,
  onSelect,
  initialPath = 'temp',
  mode = 'file',
  extensions = [],
  allowUpload = false,
  title
}) => {
  const [currentPath, setCurrentPath] = useState<string>(initialPath);
  const [parentPath, setParentPath] = useState<string>('');
  const [items, setItems] = useState<FileItem[]>([]);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [selectedItemPath, setSelectedItemPath] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<'browse' | 'upload'>('browse');
  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState<boolean>(false);

  useEffect(() => {
    if (isOpen) {
      setCurrentPath(initialPath || 'temp');
      setSelectedItemPath(null);
      setSearchQuery('');
      setActiveTab('browse');
    }
  }, [isOpen, initialPath]);

  useEffect(() => {
    if (!isOpen) return;

    let isMounted = true;
    setLoading(true);
    setError(null);

    const extParam = extensions.length > 0 ? `&extensions=${encodeURIComponent(extensions.join(','))}` : '';
    const url = getApiUrl(`/api/workspace/fs?path=${encodeURIComponent(currentPath)}&mode=${mode}${extParam}`);

    fetch(url)
      .then(res => {
        if (!res.ok) {
          throw new Error(`HTTP ${res.status}: Không thể đọc thư mục.`);
        }
        return res.json();
      })
      .then(data => {
        if (isMounted) {
          setCurrentPath(data.current_path || '');
          setParentPath(data.parent_path || '');
          setItems(data.items || []);
          setLoading(false);
        }
      })
      .catch(err => {
        if (isMounted) {
          setError(err.message || 'Lỗi khi tải danh sách tệp.');
          setLoading(false);
        }
      });

    return () => {
      isMounted = false;
    };
  }, [isOpen, currentPath, mode, extensions]);

  const filteredItems = useMemo(() => {
    if (!searchQuery.trim()) return items;
    const q = searchQuery.toLowerCase();
    return items.filter(it => it.name.toLowerCase().includes(q));
  }, [items, searchQuery]);

  const breadcrumbs = useMemo(() => {
    if (!currentPath) return [];
    return currentPath.split('/').filter(Boolean);
  }, [currentPath]);

  const formatSize = (bytes: number): string => {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return `${parseFloat((bytes / Math.pow(k, i)).toFixed(1))} ${sizes[i]}`;
  };

  const getFileIcon = (item: FileItem): string => {
    if (item.is_dir) return '📁';
    const ext = item.extension.toLowerCase();
    if (['.txt', '.md', '.markdown', '.pdf', '.doc', '.docx'].includes(ext)) return '📄';
    if (['.mp3', '.wav', '.ogg', '.m4a', '.flac', '.aac'].includes(ext)) return '🎵';
    if (['.mp4', '.mov', '.avi', '.mkv', '.webm'].includes(ext)) return '🎬';
    if (['.json', '.py', '.js', '.ts', '.tsx', '.jsx', '.html', '.css', '.sh'].includes(ext)) return '💻';
    if (['.png', '.jpg', '.jpeg', '.gif', '.webp', '.svg'].includes(ext)) return '🖼️';
    if (['.zip', '.tar', '.gz', '.7z'].includes(ext)) return '📦';
    return '📄';
  };

  const handleNavigateBreadcrumb = (index: number) => {
    const parts = breadcrumbs.slice(0, index + 1);
    setCurrentPath(parts.join('/'));
  };

  const handleNavigateRoot = () => {
    setCurrentPath('');
  };

  const handleNavigateParent = () => {
    setCurrentPath(parentPath);
  };

  const handleItemClick = (item: FileItem) => {
    if (item.is_dir) {
      // Enter directory
      setCurrentPath(item.path);
    } else {
      // Select file
      setSelectedItemPath(item.path);
    }
  };

  const handleConfirmSelect = () => {
    if (selectedItemPath) {
      onSelect(selectedItemPath);
      onClose();
    }
  };

  const handleSelectCurrentFolder = () => {
    onSelect(currentPath || '.');
    onClose();
  };

  const handleUploadSubmit = async () => {
    if (!uploadFile) return;
    setUploading(true);
    setError(null);

    try {
      const formData = new FormData();
      formData.append('file', uploadFile);

      const res = await fetch(getApiUrl(`/api/workspace/upload?target_dir=${encodeURIComponent(currentPath || 'temp')}`), {
        method: 'POST',
        body: formData,
      });

      if (!res.ok) {
        throw new Error(`Upload thất bại (HTTP ${res.status})`);
      }

      const data = await res.json();
      setUploading(false);
      onSelect(data.path);
      onClose();
    } catch (err: any) {
      setUploading(false);
      setError(err.message || 'Lỗi tải lên tệp.');
    }
  };

  if (!isOpen) return null;

  return (
    <div style={{
      position: 'fixed',
      inset: 0,
      background: 'rgba(0, 0, 0, 0.65)',
      backdropFilter: 'blur(8px)',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      zIndex: 9999,
      padding: '16px'
    }}>
      <div style={{
        background: 'var(--panel-bg, #ffffff)',
        border: '1px solid var(--border-color, #e2e8f0)',
        borderRadius: '16px',
        width: '680px',
        maxWidth: '100%',
        maxHeight: '85vh',
        display: 'flex',
        flexDirection: 'column',
        boxShadow: '0 24px 48px rgba(0, 0, 0, 0.25)',
        overflow: 'hidden'
      }}>
        {/* Header */}
        <div style={{
          padding: '16px 20px',
          borderBottom: '1px solid var(--border-color, #e2e8f0)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          background: 'var(--card-bg, rgba(255, 255, 255, 0.05))'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <span style={{ fontSize: '20px' }}>📁</span>
            <h3 style={{ margin: 0, fontSize: '16px', fontWeight: 600, color: 'var(--text-primary, #1e293b)' }}>
              {title || (mode === 'folder' ? 'Chọn Thư Mục' : mode === 'both' ? 'Chọn Tệp hoặc Thư Mục' : 'Chọn Tệp')}
            </h3>
          </div>
          <button
            onClick={onClose}
            style={{
              background: 'transparent',
              border: 'none',
              fontSize: '18px',
              cursor: 'pointer',
              color: 'var(--text-secondary, #64748b)',
              padding: '4px 8px',
              borderRadius: '6px'
            }}
          >
            ✕
          </button>
        </div>

        {/* Optional Tabs */}
        {allowUpload && (
          <div style={{
            display: 'flex',
            borderBottom: '1px solid var(--border-color, #e2e8f0)',
            background: 'var(--hover-bg, #f8fafc)'
          }}>
            <button
              onClick={() => setActiveTab('browse')}
              style={{
                flex: 1,
                padding: '10px 16px',
                border: 'none',
                background: activeTab === 'browse' ? 'var(--panel-bg, #fff)' : 'transparent',
                fontWeight: activeTab === 'browse' ? 600 : 400,
                color: activeTab === 'browse' ? 'var(--accent-color, #0969da)' : 'var(--text-secondary, #64748b)',
                borderBottom: activeTab === 'browse' ? '2px solid var(--accent-color, #0969da)' : 'none',
                cursor: 'pointer',
                fontSize: '13px'
              }}
            >
              📂 Duyệt tệp trên máy (Lấy Path)
            </button>
            <button
              onClick={() => setActiveTab('upload')}
              style={{
                flex: 1,
                padding: '10px 16px',
                border: 'none',
                background: activeTab === 'upload' ? 'var(--panel-bg, #fff)' : 'transparent',
                fontWeight: activeTab === 'upload' ? 600 : 400,
                color: activeTab === 'upload' ? 'var(--accent-color, #0969da)' : 'var(--text-secondary, #64748b)',
                borderBottom: activeTab === 'upload' ? '2px solid var(--accent-color, #0969da)' : 'none',
                cursor: 'pointer',
                fontSize: '13px'
              }}
            >
              ⬆ Tải tệp mới từ ngoài vào temp
            </button>
          </div>
        )}

        {/* Content Body */}
        {activeTab === 'browse' ? (
          <div style={{ display: 'flex', flexDirection: 'column', flex: 1, overflow: 'hidden' }}>
            {/* Toolbar: Breadcrumbs + Search */}
            <div style={{
              padding: '12px 20px',
              borderBottom: '1px solid var(--border-color, #e2e8f0)',
              display: 'flex',
              alignItems: 'center',
              gap: '12px',
              background: 'var(--hover-bg, #f8fafc)'
            }}>
              {/* Up button */}
              <button
                onClick={handleNavigateParent}
                disabled={!currentPath}
                title="Lên một cấp thư mục"
                style={{
                  padding: '6px 10px',
                  background: 'var(--panel-bg, #fff)',
                  border: '1px solid var(--border-color, #cbd5e1)',
                  borderRadius: '6px',
                  cursor: currentPath ? 'pointer' : 'not-allowed',
                  opacity: currentPath ? 1 : 0.4,
                  fontSize: '13px'
                }}
              >
                ⬆
              </button>

              {/* Breadcrumbs */}
              <div style={{
                display: 'flex',
                alignItems: 'center',
                gap: '4px',
                flex: 1,
                overflowX: 'auto',
                fontSize: '13px',
                color: 'var(--text-secondary, #64748b)'
              }}>
                <span
                  onClick={handleNavigateRoot}
                  style={{ cursor: 'pointer', color: 'var(--accent-color, #0969da)', fontWeight: 500 }}
                >
                  Workspace
                </span>
                {breadcrumbs.map((segment, idx) => (
                  <React.Fragment key={idx}>
                    <span>/</span>
                    <span
                      onClick={() => handleNavigateBreadcrumb(idx)}
                      style={{
                        cursor: 'pointer',
                        color: idx === breadcrumbs.length - 1 ? 'var(--text-primary, #1e293b)' : 'var(--accent-color, #0969da)',
                        fontWeight: idx === breadcrumbs.length - 1 ? 600 : 400
                      }}
                    >
                      {segment}
                    </span>
                  </React.Fragment>
                ))}
              </div>

              {/* Search filter */}
              <div style={{ width: '180px' }}>
                <input
                  type="text"
                  placeholder="Lọc tệp..."
                  value={searchQuery}
                  onChange={e => setSearchQuery(e.target.value)}
                  style={{
                    width: '100%',
                    padding: '6px 10px',
                    borderRadius: '6px',
                    border: '1px solid var(--border-color, #cbd5e1)',
                    background: 'var(--panel-bg, #fff)',
                    color: 'var(--text-primary, #1e293b)',
                    fontSize: '12px',
                    outline: 'none',
                    boxSizing: 'border-box'
                  }}
                />
              </div>
            </div>

            {/* Folder Mode Action Button */}
            {(mode === 'folder' || mode === 'both') && (
              <div style={{
                padding: '8px 20px',
                background: 'rgba(9, 105, 218, 0.08)',
                borderBottom: '1px solid var(--border-color, #e2e8f0)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between'
              }}>
                <span style={{ fontSize: '12px', color: 'var(--text-secondary, #475569)' }}>
                  Thư mục hiện tại: <strong>{currentPath || 'Workspace Root'}</strong>
                </span>
                <button
                  onClick={handleSelectCurrentFolder}
                  style={{
                    padding: '4px 12px',
                    background: 'var(--accent-color, #0969da)',
                    color: '#ffffff',
                    border: 'none',
                    borderRadius: '6px',
                    fontSize: '12px',
                    fontWeight: 500,
                    cursor: 'pointer'
                  }}
                >
                  📂 Chọn thư mục này
                </button>
              </div>
            )}

            {/* Items List */}
            <div style={{
              flex: 1,
              overflowY: 'auto',
              minHeight: '260px',
              maxHeight: '400px',
              padding: '8px 12px'
            }}>
              {loading ? (
                <div style={{ padding: '40px', textAlign: 'center', color: 'var(--text-secondary, #64748b)', fontSize: '13px' }}>
                  ⏳ Đang đọc thư mục...
                </div>
              ) : error ? (
                <div style={{ padding: '24px', textAlign: 'center', color: '#dc2626', fontSize: '13px' }}>
                  ❌ {error}
                </div>
              ) : filteredItems.length === 0 ? (
                <div style={{ padding: '40px', textAlign: 'center', color: 'var(--text-secondary, #64748b)', fontSize: '13px' }}>
                  Thư mục trống hoặc không có tệp phù hợp.
                </div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '2px' }}>
                  {filteredItems.map(item => {
                    const isSelected = selectedItemPath === item.path;
                    return (
                      <div
                        key={item.path}
                        onClick={() => handleItemClick(item)}
                        style={{
                          display: 'flex',
                          alignItems: 'center',
                          padding: '8px 12px',
                          borderRadius: '8px',
                          background: isSelected ? 'var(--active-bg, rgba(9, 105, 218, 0.12))' : 'transparent',
                          border: isSelected ? '1px solid var(--accent-color, #0969da)' : '1px solid transparent',
                          cursor: 'pointer',
                          transition: 'background 0.15s ease',
                          gap: '10px'
                        }}
                        onMouseEnter={e => {
                          if (!isSelected) e.currentTarget.style.background = 'var(--hover-bg, #f1f5f9)';
                        }}
                        onMouseLeave={e => {
                          if (!isSelected) e.currentTarget.style.background = 'transparent';
                        }}
                      >
                        <span style={{ fontSize: '18px' }}>{getFileIcon(item)}</span>
                        <div style={{ flex: 1, overflow: 'hidden' }}>
                          <div style={{
                            fontSize: '13px',
                            fontWeight: item.is_dir ? 600 : 400,
                            color: 'var(--text-primary, #1e293b)',
                            whiteSpace: 'nowrap',
                            textOverflow: 'ellipsis',
                            overflow: 'hidden'
                          }}>
                            {item.name}
                          </div>
                          {!item.is_dir && (
                            <div style={{ fontSize: '11px', color: 'var(--text-secondary, #94a3b8)' }}>
                              {formatSize(item.size)}
                            </div>
                          )}
                        </div>

                        {/* Action hints */}
                        {item.is_dir ? (
                          <span style={{ fontSize: '11px', color: 'var(--text-secondary, #64748b)' }}>Mở ➔</span>
                        ) : (
                          <button
                            onClick={(e) => {
                              e.stopPropagation();
                              onSelect(item.path);
                              onClose();
                            }}
                            style={{
                              padding: '4px 10px',
                              background: isSelected ? 'var(--accent-color, #0969da)' : 'var(--panel-bg, #fff)',
                              color: isSelected ? '#fff' : 'var(--accent-color, #0969da)',
                              border: '1px solid var(--accent-color, #0969da)',
                              borderRadius: '6px',
                              fontSize: '11px',
                              fontWeight: 500,
                              cursor: 'pointer'
                            }}
                          >
                            Chọn
                          </button>
                        )}
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          </div>
        ) : (
          /* Upload Tab (Only rendered when allowUpload=true) */
          <div style={{ padding: '24px 20px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
            <p style={{ fontSize: '13px', color: 'var(--text-secondary, #64748b)', margin: 0 }}>
              Tải tệp từ máy tính của bạn trực tiếp vào thư mục <strong>{currentPath || 'temp'}</strong> để lấy đường dẫn:
            </p>
            <div style={{
              border: '2px dashed var(--border-color, #cbd5e1)',
              borderRadius: '12px',
              padding: '32px 20px',
              textAlign: 'center',
              background: 'var(--hover-bg, #f8fafc)'
            }}>
              <input
                type="file"
                id="file-upload-dialog"
                onChange={e => {
                  if (e.target.files && e.target.files[0]) {
                    setUploadFile(e.target.files[0]);
                  }
                }}
                style={{ display: 'none' }}
              />
              <label
                htmlFor="file-upload-dialog"
                style={{
                  display: 'inline-block',
                  padding: '8px 18px',
                  background: 'var(--accent-color, #0969da)',
                  color: '#fff',
                  borderRadius: '8px',
                  fontWeight: 500,
                  fontSize: '13px',
                  cursor: 'pointer',
                  marginBottom: '10px'
                }}
              >
                Chọn tệp từ máy tính
              </label>
              {uploadFile ? (
                <div style={{ fontSize: '13px', color: 'var(--text-primary, #1e293b)', fontWeight: 500 }}>
                  📄 {uploadFile.name} ({formatSize(uploadFile.size)})
                </div>
              ) : (
                <div style={{ fontSize: '12px', color: 'var(--text-secondary, #94a3b8)' }}>
                  Hỗ trợ tài liệu txt, md, mp3, pdf...
                </div>
              )}
            </div>

            {error && (
              <div style={{ color: '#dc2626', fontSize: '12px' }}>
                ❌ {error}
              </div>
            )}

            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '8px' }}>
              <button
                onClick={handleUploadSubmit}
                disabled={!uploadFile || uploading}
                style={{
                  padding: '8px 18px',
                  background: !uploadFile || uploading ? 'var(--border-color, #cbd5e1)' : 'var(--accent-color, #0969da)',
                  color: '#fff',
                  border: 'none',
                  borderRadius: '8px',
                  fontSize: '13px',
                  fontWeight: 500,
                  cursor: !uploadFile || uploading ? 'not-allowed' : 'pointer'
                }}
              >
                {uploading ? '⏳ Đang tải...' : 'Tải lên & Chọn đường dẫn'}
              </button>
            </div>
          </div>
        )}

        {/* Footer */}
        <div style={{
          padding: '12px 20px',
          borderTop: '1px solid var(--border-color, #e2e8f0)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          background: 'var(--card-bg, rgba(255, 255, 255, 0.05))'
        }}>
          <div style={{ fontSize: '12px', color: 'var(--text-secondary, #64748b)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', maxWidth: '380px' }}>
            {selectedItemPath ? (
              <span>Đường dẫn đã chọn: <strong style={{ color: 'var(--accent-color, #0969da)' }}>{selectedItemPath}</strong></span>
            ) : (
              <span>Chưa chọn mục nào</span>
            )}
          </div>
          <div style={{ display: 'flex', gap: '8px' }}>
            <button
              onClick={onClose}
              style={{
                padding: '7px 14px',
                background: 'var(--panel-bg, #fff)',
                border: '1px solid var(--border-color, #cbd5e1)',
                color: 'var(--text-primary, #334155)',
                borderRadius: '6px',
                fontSize: '12px',
                cursor: 'pointer'
              }}
            >
              Hủy
            </button>
            <button
              onClick={handleConfirmSelect}
              disabled={!selectedItemPath}
              style={{
                padding: '7px 16px',
                background: selectedItemPath ? 'var(--accent-color, #0969da)' : 'var(--border-color, #cbd5e1)',
                color: '#ffffff',
                border: 'none',
                borderRadius: '6px',
                fontSize: '12px',
                fontWeight: 600,
                cursor: selectedItemPath ? 'pointer' : 'not-allowed'
              }}
            >
              Chọn đường dẫn này
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
