"use client";

import React, { useEffect, useRef, useState } from 'react';
import { X } from 'lucide-react';
import { FilePickerInput } from '../common/FilePickerInput';

const RUN_VAR_OPTIONS_MAP: Record<string, string[]> = {
  whisper_model: ['tiny', 'base', 'small', 'medium', 'large-v3'],
  tts_voice: ['vi-VN-HoaiMyNeural', 'vi-VN-NamMinhNeural'],
  language: ['vi', 'en', 'ja', 'zh', 'fr', 'de', 'es', 'ko'],
  output_format: ['audio', 'video'],
  image_style: ['cinematic', 'realistic', 'anime', 'watercolor', 'digital art', 'cyberpunk', 'vintage'],
  level: ['beginner', 'intermediate', 'advanced'],
};

const RUN_VAR_FIELD_META_MAP: Record<string, { label: string; desc?: string }> = {
  topic: { label: 'Chủ đề (topic)', desc: 'Nhập chủ đề hoặc câu hỏi bạn muốn tìm hiểu' },
  level: { label: 'Trình độ người học (level)', desc: 'Chọn mức độ giải thích phù hợp với bạn' },
  file_path: { label: 'Tệp văn bản nguồn (file_path)', desc: 'Đường dẫn tệp .txt hoặc .md cần xử lý' },
  language: { label: 'Ngôn ngữ đọc (language)', desc: 'Ngôn ngữ chuyển đổi giọng nói TTS' },
  output_format: { label: 'Định dạng đầu ra (output_format)', desc: 'Chọn xuất file âm thanh (Audio) hoặc tạo video kèm ảnh AI (Video)' },
  output_file: { label: 'Tên file âm thanh (output_file)', desc: 'Tên file MP3 lưu tại thư mục workflow' },
  video_output: { label: 'Tên file video (video_output)', desc: 'Tên file MP4 hoàn chỉnh khi chọn chế độ video' },
  image_source: { label: 'Nguồn ảnh minh họa (image_source)', desc: 'Nhập "ai" để AI tự vẽ, hoặc chọn thư mục chứa ảnh có sẵn' },
  num_images: { label: 'Số lượng ảnh AI (num_images)', desc: 'Số ảnh minh họa AI sinh ngẫu nhiên theo nội dung' },
  image_style: { label: 'Phong cách ảnh AI (image_style)', desc: 'Phong cách nghệ thuật sinh ảnh AI minh họa' },
  whisper_model: { label: 'Mô hình Whisper (whisper_model)', desc: 'Kích cỡ mô hình chuyển đổi giọng nói thành văn bản' },
  tts_voice: { label: 'Giọng đọc AI (tts_voice)', desc: 'Giọng đọc nhân tạo chất lượng cao' },
  parser: {
    label: 'Trình đọc PDF / OCR (parser)',
    desc: 'auto: Apple Vision OCR miễn phí cho PDF scan; mineru-cloud / gemini-ocr / vision-ocr đọc công thức Toán LaTeX qua API (.env); mineru/marker/docling chạy local (có kiểm tra preflight)',
  },
};

export interface RunVarSchemaEntry {
  type?: string;
  label?: string;
  desc?: string;
  options?: string[];
}

export const AutoGrowTextarea = ({
  value,
  onChange,
  onSubmit,
  placeholder,
}: {
  value: string;
  onChange: (val: string) => void;
  onSubmit?: () => void;
  placeholder?: string;
}) => {
  const textareaRef = useRef<HTMLTextAreaElement | null>(null);

  const syncHeight = (el: HTMLTextAreaElement | null) => {
    if (!el) return;
    el.style.height = 'auto';
    const maxH = 220;
    const nextH = Math.max(40, Math.min(el.scrollHeight, maxH));
    el.style.height = `${nextH}px`;
    el.style.overflowY = el.scrollHeight > maxH ? 'auto' : 'hidden';
  };

  useEffect(() => {
    syncHeight(textareaRef.current);
  }, []);

  return (
    <textarea
      ref={textareaRef}
      rows={1}
      value={value}
      placeholder={placeholder}
      onChange={(e) => {
        onChange(e.target.value);
        syncHeight(e.target);
      }}
      onKeyDown={(e) => {
        if (
          e.key === 'Enter' &&
          !e.shiftKey &&
          !e.ctrlKey &&
          !e.altKey &&
          !e.metaKey &&
          !e.nativeEvent.isComposing
        ) {
          e.preventDefault();
          onSubmit?.();
        }
      }}
      style={{
        width: '100%',
        minHeight: '40px',
        maxHeight: '220px',
        padding: '9px 12px',
        background: 'var(--bg-color, #ffffff)',
        border: '1.5px solid var(--border-color, #cbd5e1)',
        color: 'var(--text-primary, #0f172a)',
        borderRadius: '8px',
        boxSizing: 'border-box',
        fontSize: '13px',
        fontFamily: 'inherit',
        lineHeight: '1.5',
        whiteSpace: 'pre-wrap',
        overflowWrap: 'anywhere',
        resize: 'vertical',
        overflowY: 'hidden',
        outline: 'none',
        transition: 'border-color 0.15s ease, box-shadow 0.15s ease',
      }}
      onFocus={(e) => {
        e.currentTarget.style.borderColor = '#6366f1';
        e.currentTarget.style.boxShadow = '0 0 0 3px rgba(99, 102, 241, 0.15)';
      }}
      onBlur={(e) => {
        e.currentTarget.style.borderColor = 'var(--border-color, #cbd5e1)';
        e.currentTarget.style.boxShadow = 'none';
      }}
    />
  );
};

export interface RunVarsModalProps {
  workflowName: string;
  extractedVarDefaults: Record<string, string>;
  extractedVarOptions: Record<string, string[]>;
  extractedVarSchema: Record<string, RunVarSchemaEntry>;
  requiredVariables: string[];
  initialVariables: Record<string, string>;
  onClose: (latestVars: Record<string, string>) => void;
  onAlert: (title: string, msg: string) => void;
  onExecute: (vars: Record<string, string>) => void;
}

export default function RunVarsModal({
  workflowName,
  extractedVarDefaults,
  extractedVarOptions,
  extractedVarSchema,
  requiredVariables,
  initialVariables,
  onClose,
  onAlert,
  onExecute,
}: RunVarsModalProps) {
  const [draftVars, setDraftVars] = useState<Record<string, string>>(initialVariables);

  const varKeys = Object.keys(extractedVarDefaults);
  const totalVars = varKeys.length;
  const isMultiColumn = totalVars > 3;

  const handleSubmitRunVars = () => {
    const missingVars: string[] = [];
    varKeys.forEach((name) => {
      const val = draftVars[name];
      if (requiredVariables.includes(name) && (!val || !val.trim())) {
        missingVars.push(name);
      }
    });
    if (missingVars.length > 0) {
      onAlert('Thiếu thông tin bắt buộc', `Vui lòng điền các trường bắt buộc (*): ${missingVars.join(', ')}`);
      return;
    }
    onExecute(draftVars);
  };

  return (
    <div
      style={{
        position: 'fixed',
        inset: 0,
        background: 'rgba(15, 23, 42, 0.65)',
        backdropFilter: 'blur(8px)',
        WebkitBackdropFilter: 'blur(8px)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        zIndex: 1000,
        padding: '20px',
      }}
      onClick={() => onClose(draftVars)}
    >
      <div
        style={{
          background: 'var(--panel-bg, #ffffff)',
          borderRadius: '16px',
          border: '1px solid var(--border-color, #e2e8f0)',
          width: isMultiColumn ? 'min(94vw, 780px)' : 'min(92vw, 540px)',
          maxHeight: 'min(90vh, 840px)',
          display: 'flex',
          flexDirection: 'column',
          boxShadow: '0 25px 60px -15px rgba(0, 0, 0, 0.35), 0 0 0 1px rgba(255, 255, 255, 0.1)',
          overflow: 'hidden',
          animation: 'modalFadeIn 0.2s cubic-bezier(0.16, 1, 0.3, 1)',
        }}
        onClick={(e) => e.stopPropagation()}
      >
        <div
          style={{
            padding: '18px 24px',
            borderBottom: '1px solid var(--border-color, #e2e8f0)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            background: 'linear-gradient(135deg, rgba(99, 102, 241, 0.08), rgba(139, 92, 246, 0.04))',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <div
              style={{
                width: '38px',
                height: '38px',
                borderRadius: '10px',
                background: 'linear-gradient(135deg, #6366f1, #8b5cf6)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                color: '#ffffff',
                boxShadow: '0 4px 14px rgba(99, 102, 241, 0.35)',
                fontSize: '18px',
              }}
            >
              🚀
            </div>
            <div>
              <div style={{ fontSize: '1.05rem', fontWeight: 800, color: 'var(--text-primary, #0f172a)' }}>
                Cấu hình khởi chạy Workflow
              </div>
              <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary, #64748b)', display: 'flex', alignItems: 'center', gap: '8px' }}>
                <span style={{ fontWeight: 600 }}>{workflowName || 'Workflow'}</span>
                <span>•</span>
                <span style={{ background: 'rgba(99, 102, 241, 0.12)', color: '#6366f1', padding: '1px 7px', borderRadius: '999px', fontWeight: 700, fontSize: '0.72rem' }}>
                  {totalVars} tham số
                </span>
              </div>
            </div>
          </div>

          <button
            type="button"
            onClick={() => onClose(draftVars)}
            style={{
              background: 'transparent',
              border: 'none',
              color: 'var(--text-secondary, #64748b)',
              cursor: 'pointer',
              padding: '6px',
              borderRadius: '8px',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              transition: 'all 0.15s ease',
            }}
            onMouseEnter={(e) => {
              e.currentTarget.style.background = 'rgba(0,0,0,0.06)';
              e.currentTarget.style.color = 'var(--text-primary, #0f172a)';
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.background = 'transparent';
              e.currentTarget.style.color = 'var(--text-secondary, #64748b)';
            }}
          >
            <X size={20} />
          </button>
        </div>

        <div
          style={{
            flex: 1,
            overflowY: 'auto',
            padding: '22px 26px',
            display: 'grid',
            gridTemplateColumns: isMultiColumn ? 'repeat(auto-fit, minmax(320px, 1fr))' : '1fr',
            gap: '18px 22px',
            alignItems: 'start',
          }}
        >
          {varKeys.map((v) => {
            const schemaCfg = extractedVarSchema[v] || {};
            const options = schemaCfg.options || extractedVarOptions[v] || RUN_VAR_OPTIONS_MAP[v];
            const def = extractedVarDefaults[v];
            const isRequired = requiredVariables.includes(v);
            const baseMeta = RUN_VAR_FIELD_META_MAP[v] || { label: v, desc: '' };
            const meta = {
              label: schemaCfg.label || baseMeta.label,
              desc: schemaCfg.desc || baseMeta.desc,
            };
            const explicitType = schemaCfg.type;
            const isOutputName = /^output_|_output$|^output_file$|^video_output$/i.test(v);
            const isFolderInput = explicitType === 'folder' || /folder|dir|image_source/i.test(v);
            const isFileInput =
              explicitType === 'file' ||
              explicitType === 'folder' ||
              (!explicitType && !isOutputName && /(?:file|path|folder|dir|source|document|^cover_image$)/i.test(v));
            const isNumberInput = explicitType === 'number';

            return (
              <div
                key={v}
                style={{
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '6px',
                  gridColumn: isMultiColumn && isFileInput ? '1 / -1' : 'auto',
                  background: 'rgba(248, 250, 252, 0.5)',
                  border: '1px solid rgba(226, 232, 240, 0.8)',
                  borderRadius: '10px',
                  padding: '12px 14px',
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '8px' }}>
                  <label
                    style={{
                      fontSize: '13px',
                      fontWeight: 700,
                      color: 'var(--text-primary, #1e293b)',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '6px',
                    }}
                  >
                    <span>{meta.label}</span>
                    {isRequired && (
                      <span
                        style={{
                          color: '#ef4444',
                          background: 'rgba(239, 68, 68, 0.1)',
                          padding: '1px 5px',
                          borderRadius: '4px',
                          fontSize: '11px',
                          fontWeight: 700,
                        }}
                      >
                        bắt buộc *
                      </span>
                    )}
                  </label>
                  {def && (
                    <span style={{ fontSize: '11px', color: 'var(--text-secondary, #64748b)', whiteSpace: 'nowrap' }}>
                      Mặc định: <strong style={{ color: 'var(--text-primary, #334155)' }}>{def}</strong>
                    </span>
                  )}
                </div>

                {meta.desc && (
                  <div style={{ fontSize: '11.5px', color: 'var(--text-secondary, #64748b)', lineHeight: '1.4' }}>
                    {meta.desc}
                  </div>
                )}

                <div style={{ marginTop: '2px' }}>
                  {options ? (
                    <select
                      value={draftVars[v] || options[0]}
                      onChange={(e) => setDraftVars((prev) => ({ ...prev, [v]: e.target.value }))}
                      style={{
                        width: '100%',
                        height: '40px',
                        padding: '0 12px',
                        background: 'var(--bg-color, #ffffff)',
                        border: '1.5px solid var(--border-color, #cbd5e1)',
                        color: 'var(--text-primary, #0f172a)',
                        borderRadius: '8px',
                        boxSizing: 'border-box',
                        fontSize: '13px',
                        fontWeight: 600,
                        cursor: 'pointer',
                        outline: 'none',
                        transition: 'border-color 0.15s ease, box-shadow 0.15s ease',
                      }}
                      onFocus={(e) => {
                        e.currentTarget.style.borderColor = '#6366f1';
                        e.currentTarget.style.boxShadow = '0 0 0 3px rgba(99, 102, 241, 0.15)';
                      }}
                      onBlur={(e) => {
                        e.currentTarget.style.borderColor = 'var(--border-color, #cbd5e1)';
                        e.currentTarget.style.boxShadow = 'none';
                      }}
                    >
                      {options.map((opt) => (
                        <option key={opt} value={opt}>
                          {opt === 'audio'
                            ? '🎵 audio (chỉ tạo file MP3)'
                            : opt === 'video'
                              ? '🎬 video (tạo video MP4 kèm ảnh AI)'
                              : opt === 'auto'
                                ? 'auto (Tự động · miễn phí Apple Vision OCR cho PDF scan)'
                                : opt === 'mineru-cloud'
                                  ? 'mineru-cloud (MinerU Cloud API v4 từ .env → Markdown & LaTeX chuẩn)'
                                  : opt === 'gemini-ocr'
                                    ? 'gemini-ocr (Gemini Vision OCR từ .env → Markdown & LaTeX)'
                                    : opt === 'vision-ocr'
                                      ? 'vision-ocr (Vision LLM OCR qua OCR_API_* / Gemini trong .env)'
                                      : opt === 'mineru'
                                        ? 'mineru (CLI local hoặc HTTP server via PDF_MINERU_BASE_URL)'
                                        : opt === 'marker'
                                          ? 'marker (Layout PDF OCR local qua marker_single)'
                                          : opt === 'docling'
                                            ? 'docling (Layout PDF local qua Docling)'
                                            : opt}
                        </option>
                      ))}
                    </select>
                  ) : isFileInput ? (
                    <div style={{ width: '100%' }}>
                      <FilePickerInput
                        value={draftVars[v] || ''}
                        onChange={(val) => setDraftVars((prev) => ({ ...prev, [v]: val }))}
                        placeholder={`Nhập đường dẫn hoặc chọn ${v}`}
                        mode={isFolderInput ? 'folder' : 'file'}
                        allowUpload={false}
                      />
                    </div>
                  ) : isNumberInput ? (
                    <input
                      type="number"
                      value={draftVars[v] || ''}
                      onChange={(e) => setDraftVars((prev) => ({ ...prev, [v]: e.target.value }))}
                      onKeyDown={(e) => {
                        if (
                          e.key === 'Enter' &&
                          !e.shiftKey &&
                          !e.ctrlKey &&
                          !e.altKey &&
                          !e.metaKey &&
                          !e.nativeEvent.isComposing
                        ) {
                          e.preventDefault();
                          handleSubmitRunVars();
                        }
                      }}
                      style={{
                        width: '100%',
                        height: '40px',
                        padding: '0 12px',
                        background: 'var(--bg-color, #ffffff)',
                        border: '1.5px solid var(--border-color, #cbd5e1)',
                        color: 'var(--text-primary, #0f172a)',
                        borderRadius: '8px',
                        boxSizing: 'border-box',
                        fontSize: '13px',
                        outline: 'none',
                        transition: 'border-color 0.15s ease, box-shadow 0.15s ease',
                      }}
                      placeholder={`Nhập giá trị cho ${v}`}
                      onFocus={(e) => {
                        e.currentTarget.style.borderColor = '#6366f1';
                        e.currentTarget.style.boxShadow = '0 0 0 3px rgba(99, 102, 241, 0.15)';
                      }}
                      onBlur={(e) => {
                        e.currentTarget.style.borderColor = 'var(--border-color, #cbd5e1)';
                        e.currentTarget.style.boxShadow = 'none';
                      }}
                    />
                  ) : (
                    <AutoGrowTextarea
                      value={draftVars[v] || ''}
                      onChange={(val) => setDraftVars((prev) => ({ ...prev, [v]: val }))}
                      onSubmit={handleSubmitRunVars}
                      placeholder={`Nhập giá trị cho ${v}`}
                    />
                  )}
                </div>
              </div>
            );
          })}
        </div>

        <div
          style={{
            padding: '16px 24px',
            borderTop: '1px solid var(--border-color, #e2e8f0)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: requiredVariables.length > 0 ? 'space-between' : 'flex-end',
            gap: '16px',
            flexWrap: 'wrap',
            background: 'var(--panel-bg, #ffffff)',
          }}
        >
          {requiredVariables.length > 0 && (
            <div style={{ fontSize: '12px', color: 'var(--text-secondary, #64748b)', display: 'flex', alignItems: 'center', gap: '6px', flex: '1 1 180px', minWidth: 0 }}>
              <span>💡</span>
              <span>Các trường có dấu <strong style={{ color: '#ef4444' }}>*</strong> là bắt buộc</span>
            </div>
          )}

          <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flexShrink: 0, marginLeft: 'auto' }}>
            <button
              type="button"
              onClick={() => onClose(draftVars)}
              style={{
                padding: '10px 18px',
                borderRadius: '10px',
                border: '1px solid var(--border-color, #e2e8f0)',
                background: 'var(--bg-color, #f8fafc)',
                color: 'var(--text-secondary, #475569)',
                fontSize: '13.5px',
                fontWeight: 600,
                cursor: 'pointer',
                whiteSpace: 'nowrap',
                lineHeight: 1.2,
                transition: 'all 0.15s ease',
              }}
            >
              Hủy bỏ
            </button>
            <button
              type="button"
              style={{
                background: 'linear-gradient(135deg, #4f46e5 0%, #7c3aed 100%)',
                color: '#ffffff',
                fontWeight: 600,
                fontSize: '13.5px',
                padding: '10px 22px',
                borderRadius: '10px',
                border: 'none',
                boxShadow: '0 6px 16px rgba(79, 70, 229, 0.32)',
                cursor: 'pointer',
                display: 'inline-flex',
                alignItems: 'center',
                justifyContent: 'center',
                gap: '8px',
                whiteSpace: 'nowrap',
                lineHeight: 1.2,
                transition: 'all 0.15s ease',
              }}
              onClick={handleSubmitRunVars}
            >
              <span>Khởi chạy ngay</span>
              <span>🚀</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
