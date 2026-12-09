'use client';

import React, { useState, useEffect } from 'react';
import { getApiUrl } from '../../utils/api';
import { FileFolderBrowserModal } from './FileFolderBrowserModal';

export interface FilePickerInputProps {
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  mode?: 'file' | 'folder' | 'both';
  extensions?: string[];
  allowUpload?: boolean;
  initialPath?: string;
  style?: React.CSSProperties;
  className?: string;
  disabled?: boolean;
}

interface WorkspaceCapabilities {
  native_picker_supported: boolean;
  platform: string;
  is_container: boolean;
  picker_mode: string;
  resolved_mode: string;
}

// Module-level cache so capabilities endpoint is only requested once
let cachedCapabilities: WorkspaceCapabilities | null = null;
let capabilitiesPromise: Promise<WorkspaceCapabilities> | null = null;

async function fetchCapabilities(): Promise<WorkspaceCapabilities> {
  if (cachedCapabilities) return cachedCapabilities;
  if (capabilitiesPromise) return capabilitiesPromise;

  capabilitiesPromise = fetch(getApiUrl('/api/workspace/capabilities'))
    .then((res) => {
      if (!res.ok) throw new Error('Failed to fetch capabilities');
      return res.json();
    })
    .then((data: WorkspaceCapabilities) => {
      cachedCapabilities = data;
      return data;
    })
    .catch(() => {
      // Graceful fallback to workspace browser
      const fallback: WorkspaceCapabilities = {
        native_picker_supported: false,
        platform: 'unknown',
        is_container: true,
        picker_mode: 'workspace',
        resolved_mode: 'workspace'
      };
      cachedCapabilities = fallback;
      return fallback;
    });

  return capabilitiesPromise;
}

export const FilePickerInput: React.FC<FilePickerInputProps> = ({
  value,
  onChange,
  placeholder,
  mode = 'file',
  extensions = [],
  allowUpload = false,
  initialPath = 'temp',
  style,
  className,
  disabled = false
}) => {
  const [capabilities, setCapabilities] = useState<WorkspaceCapabilities | null>(cachedCapabilities);
  const [isModalOpen, setIsModalOpen] = useState<boolean>(false);
  const [isLoadingNative, setIsLoadingNative] = useState<boolean>(false);

  useEffect(() => {
    let isMounted = true;
    fetchCapabilities().then((caps) => {
      if (isMounted) setCapabilities(caps);
    });
    return () => {
      isMounted = false;
    };
  }, []);

  const isNativeSupported = capabilities ? capabilities.native_picker_supported : false;
  const isMacOS = capabilities ? capabilities.platform === 'darwin' : false;

  const handleOpenNative = async () => {
    if (isLoadingNative || disabled) return;
    setIsLoadingNative(true);

    try {
      let initialDir = initialPath;
      if (value && value.includes('/')) {
        initialDir = value.substring(0, value.lastIndexOf('/'));
      }

      const res = await fetch(getApiUrl('/api/workspace/native-picker'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          mode: mode === 'folder' ? 'folder' : 'file',
          initial_path: initialDir,
          prompt: mode === 'folder' ? 'Chọn thư mục cho Agent OS' : 'Chọn tệp cho Agent OS'
        })
      });

      if (!res.ok) {
        // Fallback to workspace modal if native failed
        setIsModalOpen(true);
        return;
      }

      const data = await res.json();
      if (!data.canceled && data.path) {
        // Prefer relative path if inside workspace, otherwise use full path
        const chosen = data.relative_path || data.path;
        onChange(chosen);
      }
    } catch (err) {
      console.warn('Native picker error, falling back to workspace modal:', err);
      setIsModalOpen(true);
    } finally {
      setIsLoadingNative(false);
    }
  };

  return (
    <div
      className={className}
      style={{
        display: 'flex',
        alignItems: 'center',
        gap: '6px',
        width: '100%',
        ...style
      }}
    >
      <input
        type="text"
        value={value || ''}
        onChange={(e) => onChange(e.target.value)}
        placeholder={
          placeholder ||
          (mode === 'folder'
            ? 'Nhập hoặc chọn đường dẫn thư mục...'
            : 'Nhập hoặc chọn đường dẫn tệp...')
        }
        disabled={disabled}
        style={{
          flex: 1,
          padding: '9px 12px',
          background: 'var(--bg-color, #ffffff)',
          border: '1px solid var(--border-color, #d0d7de)',
          color: 'var(--text-primary, #1e293b)',
          borderRadius: '6px',
          fontSize: '13px',
          outline: 'none',
          boxSizing: 'border-box'
        }}
      />

      {isNativeSupported ? (
        <>
          {/* Primary Button: Native OS Finder / File Dialog */}
          <button
            type="button"
            disabled={disabled || isLoadingNative}
            onClick={handleOpenNative}
            title={
              isMacOS
                ? 'Mở hộp thoại Finder của macOS để chọn tệp/thư mục trên máy'
                : 'Mở hộp thoại hệ thống để chọn tệp/thư mục trên máy tính'
            }
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '5px',
              padding: '9px 13px',
              background: 'linear-gradient(180deg, #2563eb, #1d4ed8)',
              border: '1px solid #1e40af',
              borderRadius: '6px',
              color: '#ffffff',
              fontSize: '12px',
              fontWeight: 600,
              cursor: disabled || isLoadingNative ? 'not-allowed' : 'pointer',
              whiteSpace: 'nowrap',
              transition: 'all 0.15s ease',
              boxShadow: '0 1px 3px rgba(37,99,235,0.25)',
              opacity: disabled || isLoadingNative ? 0.7 : 1
            }}
            onMouseEnter={(e) => {
              if (!disabled && !isLoadingNative) {
                e.currentTarget.style.filter = 'brightness(1.1)';
              }
            }}
            onMouseLeave={(e) => {
              if (!disabled && !isLoadingNative) {
                e.currentTarget.style.filter = 'none';
              }
            }}
          >
            {isLoadingNative ? (
              <>
                <span style={{ display: 'inline-block', animation: 'spin 1s linear infinite' }}>⏳</span>
                <span>Đang mở...</span>
              </>
            ) : (
              <>
                <span>{isMacOS ? '🍎' : '📁'}</span>
                <span>{isMacOS ? 'Finder' : 'Máy tính'}</span>
              </>
            )}
          </button>

          {/* Secondary Button: In-app Workspace Explorer */}
          <button
            type="button"
            disabled={disabled || isLoadingNative}
            onClick={() => setIsModalOpen(true)}
            title="Duyệt các tệp và thư mục bên trong Workspace dự án"
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '4px',
              padding: '9px 11px',
              background: 'var(--panel-bg, #f8fafc)',
              border: '1px solid var(--border-color, #d0d7de)',
              borderRadius: '6px',
              color: 'var(--text-secondary, #475569)',
              fontSize: '12px',
              fontWeight: 500,
              cursor: disabled ? 'not-allowed' : 'pointer',
              whiteSpace: 'nowrap',
              transition: 'all 0.15s ease'
            }}
            onMouseEnter={(e) => {
              if (!disabled) {
                e.currentTarget.style.borderColor = 'var(--accent-color, #0969da)';
                e.currentTarget.style.color = 'var(--accent-color, #0969da)';
              }
            }}
            onMouseLeave={(e) => {
              if (!disabled) {
                e.currentTarget.style.borderColor = 'var(--border-color, #d0d7de)';
                e.currentTarget.style.color = 'var(--text-secondary, #475569)';
              }
            }}
          >
            <span>📂</span>
            <span>Workspace</span>
          </button>
        </>
      ) : (
        /* Container / Headless / Docker Mode: Single Workspace Explorer Button */
        <button
          type="button"
          disabled={disabled}
          onClick={() => setIsModalOpen(true)}
          title={mode === 'folder' ? 'Duyệt chọn thư mục trong dự án' : 'Duyệt chọn tệp trong dự án'}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '5px',
            padding: '9px 14px',
            background: 'var(--panel-bg, #ffffff)',
            border: '1px solid var(--border-color, #d0d7de)',
            borderRadius: '6px',
            color: 'var(--text-primary, #1e293b)',
            fontSize: '12px',
            fontWeight: 500,
            cursor: disabled ? 'not-allowed' : 'pointer',
            whiteSpace: 'nowrap',
            transition: 'all 0.15s ease',
            boxShadow: '0 1px 2px rgba(0,0,0,0.05)'
          }}
          onMouseEnter={(e) => {
            if (!disabled) {
              e.currentTarget.style.borderColor = 'var(--accent-color, #0969da)';
              e.currentTarget.style.color = 'var(--accent-color, #0969da)';
            }
          }}
          onMouseLeave={(e) => {
            if (!disabled) {
              e.currentTarget.style.borderColor = 'var(--border-color, #d0d7de)';
              e.currentTarget.style.color = 'var(--text-primary, #1e293b)';
            }
          }}
        >
          <span>📁</span>
          <span>{mode === 'folder' ? 'Duyệt folder' : 'Duyệt tệp'}</span>
        </button>
      )}

      <FileFolderBrowserModal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        onSelect={(selectedPath) => {
          onChange(selectedPath);
        }}
        initialPath={
          value && value.includes('/') ? value.substring(0, value.lastIndexOf('/')) : initialPath
        }
        mode={mode}
        extensions={extensions}
        allowUpload={allowUpload}
      />
    </div>
  );
};
