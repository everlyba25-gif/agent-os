"use client";

import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react';
import { 
  AlertTriangle, Trash2, HelpCircle, Info, CheckCircle2, 
  Sparkles, X 
} from 'lucide-react';

type ModalType = 'alert' | 'confirm' | 'prompt';

export interface ModalOptions {
  confirmText?: string;
  cancelText?: string;
  variant?: 'danger' | 'warning' | 'info' | 'primary';
  icon?: ReactNode;
}

interface ModalState {
  show: boolean;
  title: string;
  message: string;
  type: ModalType;
  defaultValue?: string;
  inputPlaceholder?: string;
  options?: ModalOptions;
  onConfirm: (val?: string) => void;
  onCancel?: () => void;
}

export interface AppModalContextType {
  showAlert: (title: string, message: any, options?: ModalOptions) => void;
  showConfirm: (title: string, message: any, onConfirm: () => void, onCancel?: () => void, options?: ModalOptions) => void;
  showPrompt: (title: string, message: any, defaultValue?: string, onConfirm?: (value: string) => void, onCancel?: () => void, options?: ModalOptions) => void;
  confirmAsync: (title: string, message: any, options?: ModalOptions) => Promise<boolean>;
}

const AppModalContext = createContext<AppModalContextType | undefined>(undefined);

export const formatModalMessage = (message: any): string => {
  if (message === null || message === undefined) return '';
  if (typeof message === 'string') return message;
  
  if (typeof message.detail === 'string') return message.detail;
  if (Array.isArray(message.detail)) {
    return message.detail
      .map((e: any) => {
        if (typeof e === 'string') return e;
        if (e && typeof e === 'object') {
          const loc = Array.isArray(e.loc) ? e.loc.join(' -> ') : '';
          const msg = e.msg || e.message || JSON.stringify(e);
          return loc ? `${loc}: ${msg}` : msg;
        }
        return String(e);
      })
      .join('\n');
  }
  if (typeof message.detail === 'object' && message.detail !== null) {
    return message.detail.msg || message.detail.message || JSON.stringify(message.detail, null, 2);
  }

  if (message.message && typeof message.message === 'string') return message.message;
  if (message.error && typeof message.error === 'string') return message.error;
  
  if (typeof message === 'object') {
    try {
      return JSON.stringify(message, null, 2);
    } catch {
      return String(message);
    }
  }

  return String(message);
};

export const useAppModal = () => {
  const context = useContext(AppModalContext);
  if (!context) {
    throw new Error('useAppModal must be used within an AppModalProvider');
  }
  return context;
};

export const AppModalProvider = ({ children }: { children: ReactNode }) => {
  const [modal, setModal] = useState<ModalState>({
    show: false,
    title: '',
    message: '',
    type: 'alert',
    defaultValue: '',
    inputPlaceholder: '',
    onConfirm: () => {},
  });

  const [promptInput, setPromptInput] = useState('');

  // Handle ESC key to dismiss modal
  useEffect(() => {
    if (!modal.show) return;
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        if (modal.onCancel) modal.onCancel();
        else setModal(prev => ({ ...prev, show: false }));
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [modal.show, modal.onCancel]);

  const showAlert = (title: string, message: any, options?: ModalOptions) => {
    setModal({
      show: true,
      title,
      message: formatModalMessage(message),
      type: 'alert',
      options,
      onConfirm: () => setModal(prev => ({ ...prev, show: false })),
    });
  };

  const showConfirm = (
    title: string, 
    message: any, 
    onConfirm: () => void, 
    onCancel?: () => void,
    options?: ModalOptions
  ) => {
    setModal({
      show: true,
      title,
      message: formatModalMessage(message),
      type: 'confirm',
      options,
      onConfirm: () => {
        setModal(prev => ({ ...prev, show: false }));
        onConfirm();
      },
      onCancel: () => {
        setModal(prev => ({ ...prev, show: false }));
        if (onCancel) onCancel();
      },
    });
  };

  const confirmAsync = (title: string, message: any, options?: ModalOptions): Promise<boolean> => {
    return new Promise<boolean>((resolve) => {
      showConfirm(
        title,
        message,
        () => resolve(true),
        () => resolve(false),
        options
      );
    });
  };

  const showPrompt = (
    title: string,
    message: any,
    defaultValue: string = '',
    onConfirm?: (value: string) => void,
    onCancel?: () => void,
    options?: ModalOptions
  ) => {
    setPromptInput(defaultValue);
    setModal({
      show: true,
      title,
      message: formatModalMessage(message),
      type: 'prompt',
      defaultValue,
      options,
      onConfirm: (val?: string) => {
        setModal(prev => ({ ...prev, show: false }));
        if (onConfirm) onConfirm(val !== undefined ? val : promptInput);
      },
      onCancel: () => {
        setModal(prev => ({ ...prev, show: false }));
        if (onCancel) onCancel();
      },
    });
  };

  const handlePromptSubmit = (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (modal.onConfirm) {
      modal.onConfirm(promptInput);
    }
  };

  // Determine variant styling
  const isDanger = modal.options?.variant === 'danger' || 
    (!modal.options?.variant && (
      modal.title.toLowerCase().includes('xóa') || 
      modal.title.toLowerCase().includes('xoá') ||
      modal.title.toLowerCase().includes('delete') || 
      modal.title.toLowerCase().includes('remove') ||
      modal.message.toLowerCase().includes('xoá') ||
      modal.message.toLowerCase().includes('xóa')
    ));

  const isWarning = modal.options?.variant === 'warning';

  const renderIcon = () => {
    if (modal.options?.icon) return modal.options.icon;
    if (isDanger) {
      return (
        <div style={{
          width: '40px',
          height: '40px',
          borderRadius: '12px',
          background: '#fee2e2',
          color: '#ef4444',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          flexShrink: 0
        }}>
          <Trash2 size={20} />
        </div>
      );
    }
    if (isWarning) {
      return (
        <div style={{
          width: '40px',
          height: '40px',
          borderRadius: '12px',
          background: '#fef3c7',
          color: '#f59e0b',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          flexShrink: 0
        }}>
          <AlertTriangle size={20} />
        </div>
      );
    }
    if (modal.type === 'confirm') {
      return (
        <div style={{
          width: '40px',
          height: '40px',
          borderRadius: '12px',
          background: '#e0e7ff',
          color: '#4f46e5',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          flexShrink: 0
        }}>
          <HelpCircle size={20} />
        </div>
      );
    }
    return (
      <div style={{
        width: '40px',
        height: '40px',
        borderRadius: '12px',
        background: '#e0f2fe',
        color: '#0284c7',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        flexShrink: 0
      }}>
        <Info size={20} />
      </div>
    );
  };

  const confirmBtnText = modal.options?.confirmText || (
    modal.type === 'confirm' ? (isDanger ? 'Xác nhận xoá' : 'Xác nhận') :
    modal.type === 'prompt' ? 'Lưu' : 'Đồng ý'
  );

  const cancelBtnText = modal.options?.cancelText || 'Huỷ';

  return (
    <AppModalContext.Provider value={{ showAlert, showConfirm, showPrompt, confirmAsync }}>
      {children}
      {modal.show && (
        <div 
          onClick={modal.type === 'alert' ? () => setModal(prev => ({ ...prev, show: false })) : modal.onCancel}
          style={{
            position: 'fixed',
            inset: 0,
            background: 'rgba(15, 23, 42, 0.55)',
            backdropFilter: 'blur(8px)',
            WebkitBackdropFilter: 'blur(8px)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 10000,
            padding: '20px',
            animation: 'fadeIn 0.15s ease'
          }}
        >
          <div 
            onClick={e => e.stopPropagation()}
            style={{
              background: '#ffffff',
              border: '1px solid #e2e8f0',
              borderRadius: '16px',
              padding: '24px 26px',
              width: '100%',
              maxWidth: '460px',
              boxShadow: '0 20px 45px -10px rgba(0, 0, 0, 0.22), 0 0 0 1px rgba(0, 0, 0, 0.04)',
              display: 'flex',
              flexDirection: 'column',
              boxSizing: 'border-box'
            }}
          >
            {/* Header: Icon + Title + Close Button */}
            <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: '14px', marginBottom: '14px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                {renderIcon()}
                <h3 style={{
                  margin: 0,
                  color: '#0f172a',
                  fontSize: '1.12rem',
                  fontWeight: 700,
                  letterSpacing: '-0.3px',
                  lineHeight: 1.3
                }}>
                  {modal.title}
                </h3>
              </div>

              <button
                type="button"
                onClick={modal.onCancel || (() => setModal(prev => ({ ...prev, show: false })))}
                title="Đóng"
                style={{
                  width: '28px',
                  height: '28px',
                  borderRadius: '8px',
                  border: 'none',
                  background: 'transparent',
                  color: '#94a3b8',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  cursor: 'pointer',
                  flexShrink: 0,
                  transition: 'background 0.12s ease'
                }}
                onMouseEnter={e => {
                  e.currentTarget.style.background = '#f1f5f9';
                  e.currentTarget.style.color = '#0f172a';
                }}
                onMouseLeave={e => {
                  e.currentTarget.style.background = 'transparent';
                  e.currentTarget.style.color = '#94a3b8';
                }}
              >
                <X size={16} />
              </button>
            </div>

            {/* Message Body */}
            {modal.message && (
              <div style={{
                color: '#475569',
                marginBottom: modal.type === 'prompt' ? '16px' : '24px',
                fontSize: '0.92rem',
                lineHeight: 1.55,
                whiteSpace: 'pre-wrap',
                paddingLeft: '2px'
              }}>
                {modal.message}
              </div>
            )}

            {/* Prompt Input Field */}
            {modal.type === 'prompt' && (
              <form onSubmit={handlePromptSubmit} style={{ marginBottom: '22px' }}>
                <input
                  type="text"
                  value={promptInput}
                  onChange={(e) => setPromptInput(e.target.value)}
                  autoFocus
                  placeholder={modal.inputPlaceholder || 'Nhập giá trị...'}
                  style={{
                    width: '100%',
                    padding: '10px 14px',
                    borderRadius: '10px',
                    border: '1.5px solid #cbd5e1',
                    background: '#f8fafc',
                    color: '#0f172a',
                    fontSize: '0.92rem',
                    outline: 'none',
                    boxSizing: 'border-box',
                    transition: 'border 0.15s ease'
                  }}
                  onFocus={e => e.target.style.borderColor = '#4f46e5'}
                  onBlur={e => e.target.style.borderColor = '#cbd5e1'}
                />
              </form>
            )}

            {/* Actions Buttons */}
            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px' }}>
              {(modal.type === 'confirm' || modal.type === 'prompt') && (
                <button 
                  type="button"
                  onClick={modal.onCancel}
                  style={{
                    background: '#f8fafc',
                    border: '1px solid #e2e8f0',
                    borderRadius: '8px',
                    padding: '9px 18px',
                    color: '#475569',
                    cursor: 'pointer',
                    fontSize: '0.88rem',
                    fontWeight: 600,
                    transition: 'background 0.12s ease'
                  }}
                  onMouseEnter={e => e.currentTarget.style.background = '#f1f5f9'}
                  onMouseLeave={e => e.currentTarget.style.background = '#f8fafc'}
                >
                  {cancelBtnText}
                </button>
              )}
              <button 
                type="button"
                autoFocus={modal.type !== 'prompt'}
                onClick={() => {
                  if (modal.type === 'prompt') {
                    handlePromptSubmit();
                  } else {
                    modal.onConfirm();
                  }
                }}
                style={{
                  background: isDanger ? '#ef4444' : '#4f46e5',
                  color: '#ffffff',
                  border: 'none',
                  borderRadius: '8px',
                  padding: '9px 20px',
                  cursor: 'pointer',
                  fontSize: '0.88rem',
                  fontWeight: 600,
                  boxShadow: isDanger 
                    ? '0 2px 8px rgba(239, 68, 68, 0.3)' 
                    : '0 2px 8px rgba(79, 70, 229, 0.3)',
                  transition: 'opacity 0.12s ease'
                }}
                onMouseEnter={e => e.currentTarget.style.opacity = '0.92'}
                onMouseLeave={e => e.currentTarget.style.opacity = '1'}
              >
                {confirmBtnText}
              </button>
            </div>
          </div>
        </div>
      )}
    </AppModalContext.Provider>
  );
};
