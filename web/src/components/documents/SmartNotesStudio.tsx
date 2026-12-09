'use client';

import React, { useState, useEffect, useCallback } from 'react';
import { getApiUrl } from '@/utils/api';
import { useAppModal } from '@/components/AppModalProvider';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import remarkMath from 'remark-math';
import rehypeKatex from 'rehype-katex';
import 'katex/dist/katex.min.css';
import {
  Sparkles,
  Plus,
  RefreshCw,
  Edit2,
  Trash2,
  Copy,
  Check,
  BookOpen,
  Layers,
  HelpCircle,
  ChevronLeft,
  ChevronRight,
  RotateCw,
  FileText,
  Tag,
  Bookmark,
  CheckCircle2,
  XCircle,
  AlertCircle
} from 'lucide-react';
import { VisualChartRenderer } from '../chat/VisualChartRenderer';

export interface SmartNoteItem {
  id: number;
  topic_id: number;
  project_id?: number;
  title: string;
  cues: string[];
  content: string;
  summary: string;
  tags: string[];
  source_citations?: Array<{ doc_name?: string; page?: number; excerpt?: string }>;
  flashcards?: Array<{ front: string; back: string; hint?: string }>;
  created_at?: string;
  updated_at?: string;
}

export interface QuizQuestion {
  question: string;
  options: string[];
  answerIndex: number;
  explanation: string;
}

interface SmartNotesStudioProps {
  topicId: number;
  topicName: string;
  projectId?: number;
  onOpenDocViewer?: (docName: string) => void;
}

const s = {
  themeBg: '#ffffff',
  panelBg: '#f6f8fa',
  borderColor: '#d0d7de',
  textPrimary: '#24292f',
  textSecondary: '#57606a',
  accentColor: '#0969da',
  accentBg: 'rgba(9, 105, 218, 0.08)',
  greenColor: '#1a7f37',
  redColor: '#cf222e',
  yellowColor: '#9a6700'
};

export default function SmartNotesStudio({
  topicId,
  topicName,
  projectId,
  onOpenDocViewer
}: SmartNotesStudioProps) {
  const { showAlert, showConfirm } = useAppModal();
  const [notes, setNotes] = useState<SmartNoteItem[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [isGenerating, setIsGenerating] = useState(false);
  const [activeTab, setActiveTab] = useState<'cornell' | 'flashcards' | 'quiz'>('cornell');

  // Flashcards state
  const [currentCardIndex, setCurrentCardIndex] = useState(0);
  const [isFlipped, setIsFlipped] = useState(false);
  const [showHint, setShowHint] = useState(false);
  const [generatingCardNoteId, setGeneratingCardNoteId] = useState<number | null>(null);

  // Quiz state
  const [quizList, setQuizList] = useState<QuizQuestion[]>([]);
  const [isGeneratingQuiz, setIsGeneratingQuiz] = useState(false);
  const [userAnswers, setUserAnswers] = useState<Record<number, number>>({});
  const [quizSubmitted, setQuizSubmitted] = useState(false);

  // Edit / Create modal state
  const [editingNote, setEditingNote] = useState<SmartNoteItem | null>(null);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [noteForm, setNoteForm] = useState({
    title: '',
    cuesText: '',
    content: '',
    summary: '',
    tagsText: ''
  });
  const [copiedId, setCopiedId] = useState<number | null>(null);

  // Fetch notes
  const fetchNotes = useCallback(async () => {
    if (!topicId || isNaN(topicId)) return;
    setIsLoading(true);
    try {
      const url = projectId 
        ? `/api/topics/${topicId}/smartnotes?project_id=${projectId}`
        : `/api/topics/${topicId}/smartnotes`;
      const res = await fetch(getApiUrl(url));
      if (res.ok) {
        const data = await res.json();
        setNotes(data.smartnotes || []);
      }
    } catch (err) {
      console.error('Failed to load SmartNotes:', err);
    } finally {
      setIsLoading(false);
    }
  }, [topicId, projectId]);

  useEffect(() => {
    fetchNotes();
  }, [fetchNotes]);

  // Auto-generate SmartNotes
  const handleAutoGenerate = async () => {
    if (!topicId || isNaN(topicId)) {
      showAlert('Thông báo', 'Vui lòng chọn một Thư mục hoặc Dự án để tạo SmartNotes.');
      return;
    }
    setIsGenerating(true);
    try {
      const res = await fetch(getApiUrl(`/api/topics/${topicId}/smartnotes/auto-generate`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ project_id: projectId })
      });
      if (res.ok) {
        await fetchNotes();
        showAlert('Thành công', 'Đã tự động tổng hợp bộ Cornell SmartNotes thành công!');
      } else {
        const err = await res.json().catch(() => ({}));
        showAlert('Không thể tạo SmartNotes', err);
      }
    } catch (err: any) {
      console.error('Error generating SmartNotes:', err);
      showAlert('Lỗi kết nối', 'Không thể kết nối đến máy chủ khi sinh SmartNotes.');
    } finally {
      setIsGenerating(false);
    }
  };

  // Generate Flashcards for single note
  const handleGenerateFlashcards = async (noteId: number) => {
    setGeneratingCardNoteId(noteId);
    try {
      const res = await fetch(getApiUrl(`/api/smartnotes/${noteId}/flashcards`), {
        method: 'POST'
      });
      if (res.ok) {
        await fetchNotes();
        setActiveTab('flashcards');
      } else {
        const err = await res.json().catch(() => ({}));
        showAlert('Lỗi Flashcards', err || 'Không thể tạo Flashcards.');
      }
    } catch (err) {
      console.error('Failed to generate flashcards:', err);
      showAlert('Lỗi kết nối', 'Không thể kết nối đến máy chủ khi tạo flashcards.');
    } finally {
      setGeneratingCardNoteId(null);
    }
  };

  // Generate Quiz for topic
  const handleGenerateQuiz = async () => {
    if (!topicId || isNaN(topicId)) {
      showAlert('Thông báo', 'Vui lòng chọn một Thư mục hoặc Dự án để tạo bài kiểm tra Quiz.');
      return;
    }
    setIsGeneratingQuiz(true);
    setUserAnswers({});
    setQuizSubmitted(false);
    try {
      const res = await fetch(getApiUrl(`/api/topics/${topicId}/smartnotes/quiz`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ project_id: projectId })
      });
      if (res.ok) {
        const data = await res.json();
        setQuizList(data.quiz || []);
        setActiveTab('quiz');
      } else {
        const err = await res.json().catch(() => ({}));
        showAlert('Lỗi tạo Quiz', err || 'Không thể tạo Quiz.');
      }
    } catch (err) {
      console.error('Failed to generate quiz:', err);
      showAlert('Lỗi kết nối', 'Không thể kết nối đến máy chủ khi tạo Quiz.');
    } finally {
      setIsGeneratingQuiz(false);
    }
  };

  // Delete note
  const handleDeleteNote = (noteId: number) => {
    showConfirm('Xác nhận xóa', 'Bạn có chắc chắn muốn xóa ghi chú này không?', async () => {
      try {
        const res = await fetch(getApiUrl(`/api/smartnotes/${noteId}`), {
          method: 'DELETE'
        });
        if (res.ok) {
          setNotes(prev => prev.filter(n => n.id !== noteId));
        } else {
          const err = await res.json().catch(() => ({}));
          showAlert('Lỗi xóa', err || 'Không thể xóa ghi chú.');
        }
      } catch (err) {
        console.error('Failed to delete note:', err);
        showAlert('Lỗi kết nối', 'Không thể kết nối máy chủ để xóa ghi chú.');
      }
    });
  };

  // Save/Create note modal
  const handleOpenCreateModal = () => {
    setEditingNote(null);
    setNoteForm({
      title: '',
      cuesText: '',
      content: '',
      summary: '',
      tagsText: topicName
    });
    setIsModalOpen(true);
  };

  const handleOpenEditModal = (note: SmartNoteItem) => {
    setEditingNote(note);
    setNoteForm({
      title: note.title,
      cuesText: (note.cues || []).join('\n'),
      content: note.content || '',
      summary: note.summary || '',
      tagsText: (note.tags || []).join(', ')
    });
    setIsModalOpen(true);
  };

  const handleSaveNote = async () => {
    if (!noteForm.title.trim()) {
      showAlert('Thiếu thông tin', 'Vui lòng nhập tiêu đề ghi chú.');
      return;
    }

    const payload = {
      title: noteForm.title.trim(),
      cues: noteForm.cuesText.split('\n').map(s => s.trim()).filter(Boolean),
      content: noteForm.content.trim(),
      summary: noteForm.summary.trim(),
      tags: noteForm.tagsText.split(',').map(s => s.trim()).filter(Boolean),
      project_id: projectId
    };

    try {
      if (editingNote) {
        // Update
        const res = await fetch(getApiUrl(`/api/smartnotes/${editingNote.id}`), {
          method: 'PUT',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload)
        });
        if (res.ok) {
          await fetchNotes();
          setIsModalOpen(false);
        } else {
          const err = await res.json().catch(() => ({}));
          showAlert('Lỗi cập nhật', err || 'Không thể cập nhật ghi chú.');
        }
      } else {
        if (!topicId || isNaN(topicId)) {
          showAlert('Thông báo', 'Vui lòng chọn một Thư mục hoặc Dự án để lưu ghi chú.');
          return;
        }
        // Create
        const res = await fetch(getApiUrl(`/api/topics/${topicId}/smartnotes`), {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload)
        });
        if (res.ok) {
          await fetchNotes();
          setIsModalOpen(false);
        } else {
          const err = await res.json().catch(() => ({}));
          showAlert('Lỗi lưu ghi chú', err || 'Không thể tạo ghi chú.');
        }
      }
    } catch (err) {
      console.error('Failed to save note:', err);
      showAlert('Lỗi kết nối', 'Không thể kết nối đến máy chủ khi lưu ghi chú.');
    }
  };

  // Copy note markdown
  const handleCopyNoteMarkdown = async (note: SmartNoteItem) => {
    const text = `# ${note.title}\n\n## Từ khóa / Gợi ý\n${(note.cues || []).map(c => `- ${c}`).join('\n')}\n\n## Nội dung chi tiết\n${note.content}\n\n## Tóm tắt\n${note.summary}`;
    try {
      await navigator.clipboard.writeText(text);
      setCopiedId(note.id);
      setTimeout(() => setCopiedId(null), 2000);
    } catch (err) {
      console.error('Failed to copy note:', err);
    }
  };

  // Flattened flashcards
  const allFlashcards = React.useMemo(() => {
    const list: Array<{ front: string; back: string; hint?: string; noteTitle: string }> = [];
    notes.forEach(note => {
      if (note.flashcards && note.flashcards.length > 0) {
        note.flashcards.forEach(card => {
          list.push({ ...card, noteTitle: note.title });
        });
      }
    });
    return list;
  }, [notes]);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', background: s.themeBg, overflow: 'hidden' }}>
      {/* Studio Header Toolbar */}
      <div style={{
        padding: '12px 20px',
        borderBottom: `1px solid ${s.borderColor}`,
        background: s.panelBg,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        flexWrap: 'wrap',
        gap: '12px'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <div style={{
            width: '32px',
            height: '32px',
            borderRadius: '6px',
            background: 'linear-gradient(135deg, #0969da, #8250df)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            color: '#ffffff'
          }}>
            <Bookmark size={18} />
          </div>
          <div>
            <h3 style={{ margin: 0, fontSize: '1.05rem', fontWeight: 600, color: s.textPrimary }}>
              SmartNotes Studio: {topicName}
            </h3>
            <span style={{ fontSize: '0.8rem', color: s.textSecondary }}>
              Ghi chú thông minh Cornell & Công cụ ôn tập tri thức
            </span>
          </div>
        </div>

        {/* View Switcher Tabs */}
        <div style={{
          display: 'flex',
          background: '#ffffff',
          borderRadius: '6px',
          border: `1px solid ${s.borderColor}`,
          padding: '2px'
        }}>
          <button
            onClick={() => setActiveTab('cornell')}
            style={{
              padding: '6px 12px',
              border: 'none',
              borderRadius: '4px',
              background: activeTab === 'cornell' ? s.accentColor : 'transparent',
              color: activeTab === 'cornell' ? '#ffffff' : s.textSecondary,
              fontWeight: 500,
              fontSize: '0.84rem',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px'
            }}
          >
            <FileText size={14} />
            Cornell Notes ({notes.length})
          </button>
          <button
            onClick={() => {
              setActiveTab('flashcards');
              setCurrentCardIndex(0);
              setIsFlipped(false);
            }}
            style={{
              padding: '6px 12px',
              border: 'none',
              borderRadius: '4px',
              background: activeTab === 'flashcards' ? s.accentColor : 'transparent',
              color: activeTab === 'flashcards' ? '#ffffff' : s.textSecondary,
              fontWeight: 500,
              fontSize: '0.84rem',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px'
            }}
          >
            <Layers size={14} />
            Flashcards ({allFlashcards.length})
          </button>
          <button
            onClick={() => setActiveTab('quiz')}
            style={{
              padding: '6px 12px',
              border: 'none',
              borderRadius: '4px',
              background: activeTab === 'quiz' ? s.accentColor : 'transparent',
              color: activeTab === 'quiz' ? '#ffffff' : s.textSecondary,
              fontWeight: 500,
              fontSize: '0.84rem',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px'
            }}
          >
            <HelpCircle size={14} />
            Quiz ({quizList.length})
          </button>
        </div>

        {/* Action Buttons */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <button
            onClick={handleAutoGenerate}
            disabled={isGenerating}
            style={{
              background: 'linear-gradient(135deg, #0969da, #8250df)',
              color: '#ffffff',
              border: 'none',
              borderRadius: '6px',
              padding: '7px 14px',
              fontSize: '0.84rem',
              fontWeight: 600,
              cursor: isGenerating ? 'not-allowed' : 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              boxShadow: '0 2px 6px rgba(9, 105, 218, 0.25)',
              opacity: isGenerating ? 0.7 : 1
            }}
            title="AI đọc toàn bộ tài liệu trong thư mục và tự động sinh bộ Cornell SmartNotes"
          >
            <Sparkles size={14} className={isGenerating ? 'spin' : ''} />
            {isGenerating ? 'Đang trích xuất tri thức...' : 'Tự động tạo SmartNotes'}
          </button>

          <button
            onClick={handleOpenCreateModal}
            style={{
              background: '#ffffff',
              color: s.textPrimary,
              border: `1px solid ${s.borderColor}`,
              borderRadius: '6px',
              padding: '7px 12px',
              fontSize: '0.84rem',
              fontWeight: 500,
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px'
            }}
          >
            <Plus size={14} />
            Thêm ghi chú
          </button>

          <button
            onClick={fetchNotes}
            style={{
              background: 'transparent',
              color: s.textSecondary,
              border: `1px solid ${s.borderColor}`,
              borderRadius: '6px',
              padding: '7px 10px',
              cursor: 'pointer'
            }}
            title="Làm mới"
          >
            <RefreshCw size={14} className={isLoading ? 'spin' : ''} />
          </button>
        </div>
      </div>

      {/* Main Studio Body */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '20px' }}>
        {/* VIEW 1: CORNELL NOTES VIEW */}
        {activeTab === 'cornell' && (
          <div>
            {isLoading && notes.length === 0 ? (
              <div style={{ textAlign: 'center', padding: '60px 0', color: s.textSecondary }}>
                <RefreshCw size={24} className="spin" style={{ marginBottom: '12px' }} />
                <div>Đang tải danh sách SmartNotes...</div>
              </div>
            ) : notes.length === 0 ? (
              <div style={{
                textAlign: 'center',
                padding: '60px 20px',
                background: s.panelBg,
                borderRadius: '12px',
                border: `1px dashed ${s.borderColor}`,
                maxWidth: '600px',
                margin: '40px auto'
              }}>
                <Sparkles size={36} style={{ color: s.accentColor, marginBottom: '12px', opacity: 0.8 }} />
                <h4 style={{ margin: '0 0 8px 0', color: s.textPrimary, fontSize: '1.1rem' }}>
                  Chưa có Ghi chú SmartNotes nào trong chủ đề này
                </h4>
                <p style={{ fontSize: '0.88rem', color: s.textSecondary, marginBottom: '20px', lineHeight: 1.6 }}>
                  SmartNotes giúp bạn đúc kết kiến thức theo phương pháp Cornell (Từ khóa gợi mở - Nội dung chi tiết - Tóm tắt). Bấm nút bên dưới để AI tự động phân tích và tạo ghi chú ngay!
                </p>
                <div style={{ display: 'flex', justifyContent: 'center', gap: '10px' }}>
                  <button
                    onClick={handleAutoGenerate}
                    disabled={isGenerating}
                    style={{
                      background: s.accentColor,
                      color: '#ffffff',
                      border: 'none',
                      borderRadius: '6px',
                      padding: '8px 18px',
                      fontSize: '0.88rem',
                      fontWeight: 600,
                      cursor: 'pointer',
                      display: 'inline-flex',
                      alignItems: 'center',
                      gap: '6px'
                    }}
                  >
                    <Sparkles size={15} />
                    Tự động tạo bằng AI
                  </button>
                  <button
                    onClick={handleOpenCreateModal}
                    style={{
                      background: '#ffffff',
                      color: s.textPrimary,
                      border: `1px solid ${s.borderColor}`,
                      borderRadius: '6px',
                      padding: '8px 16px',
                      fontSize: '0.88rem',
                      cursor: 'pointer'
                    }}
                  >
                    Viết ghi chú mới
                  </button>
                </div>
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
                {notes.map(note => (
                  <div
                    key={note.id}
                    style={{
                      background: '#ffffff',
                      borderRadius: '10px',
                      border: `1px solid ${s.borderColor}`,
                      boxShadow: '0 2px 8px rgba(0,0,0,0.04)',
                      overflow: 'hidden'
                    }}
                  >
                    {/* Note Card Header */}
                    <div style={{
                      padding: '12px 18px',
                      borderBottom: `1px solid ${s.borderColor}`,
                      background: s.panelBg,
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      flexWrap: 'wrap',
                      gap: '8px'
                    }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                        <h4 style={{ margin: 0, fontSize: '1rem', fontWeight: 600, color: s.textPrimary }}>
                          {note.title}
                        </h4>
                        {(note.tags || []).map((tag, idx) => (
                          <span
                            key={idx}
                            style={{
                              background: 'rgba(9, 105, 218, 0.08)',
                              color: s.accentColor,
                              fontSize: '0.72rem',
                              padding: '2px 8px',
                              borderRadius: '12px',
                              fontWeight: 500
                            }}
                          >
                            #{tag}
                          </span>
                        ))}
                      </div>

                      {/* Card Actions */}
                      <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                        <button
                          onClick={() => handleGenerateFlashcards(note.id)}
                          disabled={generatingCardNoteId === note.id}
                          style={{
                            background: 'transparent',
                            border: `1px solid ${s.borderColor}`,
                            borderRadius: '4px',
                            padding: '4px 8px',
                            fontSize: '0.75rem',
                            color: s.textSecondary,
                            cursor: 'pointer',
                            display: 'flex',
                            alignItems: 'center',
                            gap: '4px'
                          }}
                          title="Tạo bộ thẻ ôn tập Flashcards từ ghi chú này"
                        >
                          <Layers size={13} className={generatingCardNoteId === note.id ? 'spin' : ''} />
                          {generatingCardNoteId === note.id ? 'Đang tạo...' : 'Tạo Flashcards'}
                        </button>

                        <button
                          onClick={() => handleCopyNoteMarkdown(note)}
                          style={{ background: 'transparent', border: 'none', cursor: 'pointer', padding: '4px', color: copiedId === note.id ? s.greenColor : s.textSecondary }}
                          title="Sao chép toàn bộ ghi chú (Markdown)"
                        >
                          {copiedId === note.id ? <Check size={14} /> : <Copy size={14} />}
                        </button>

                        <button
                          onClick={() => handleOpenEditModal(note)}
                          style={{ background: 'transparent', border: 'none', cursor: 'pointer', padding: '4px', color: s.textSecondary }}
                          title="Chỉnh sửa ghi chú"
                        >
                          <Edit2 size={14} />
                        </button>

                        <button
                          onClick={() => handleDeleteNote(note.id)}
                          style={{ background: 'transparent', border: 'none', cursor: 'pointer', padding: '4px', color: s.redColor }}
                          title="Xóa ghi chú"
                        >
                          <Trash2 size={14} />
                        </button>
                      </div>
                    </div>

                    {/* Cornell 2-Column Section */}
                    <div style={{ display: 'flex', minHeight: '180px', borderBottom: `1px solid ${s.borderColor}` }}>
                      {/* Left: Cues / Key Concepts (30%) */}
                      <div style={{
                        width: '30%',
                        borderRight: `1px solid ${s.borderColor}`,
                        background: 'rgba(9, 105, 218, 0.02)',
                        padding: '16px',
                        boxSizing: 'border-box'
                      }}>
                        <div style={{ fontSize: '0.78rem', fontWeight: 600, color: s.accentColor, textTransform: 'uppercase', marginBottom: '10px', letterSpacing: '0.5px' }}>
                          📌 Từ khóa & Gợi ý (Cues)
                        </div>
                        <ul style={{ margin: 0, paddingLeft: '16px', fontSize: '0.85rem', color: s.textPrimary, lineHeight: 1.7 }}>
                          {(note.cues || []).length > 0 ? (
                            note.cues.map((cue, idx) => (
                              <li key={idx} style={{ marginBottom: '6px' }}>{cue}</li>
                            ))
                          ) : (
                            <span style={{ color: s.textSecondary, fontStyle: 'italic', fontSize: '0.8rem' }}>Không có từ khóa gợi mở.</span>
                          )}
                        </ul>
                      </div>

                      {/* Right: Detailed Notes (70%) */}
                      <div style={{
                        width: '70%',
                        padding: '16px 20px',
                        fontSize: '0.9rem',
                        lineHeight: 1.65,
                        color: s.textPrimary,
                        overflowX: 'auto',
                        boxSizing: 'border-box'
                      }}>
                        <div style={{ fontSize: '0.78rem', fontWeight: 600, color: s.textSecondary, textTransform: 'uppercase', marginBottom: '10px', letterSpacing: '0.5px' }}>
                          📝 Nội dung ghi chép chi tiết (Notes)
                        </div>
                        <ReactMarkdown
                          remarkPlugins={[remarkGfm, remarkMath]}
                          rehypePlugins={[rehypeKatex]}
                          components={{
                            code({ node, className, children, ...props }: any) {
                              const match = /language-(\w+(:?\w+)?)/.exec(className || '');
                              const lang = match ? match[1].toLowerCase() : '';
                              const codeString = String(children || '').replace(/\n$/, '');

                              if (['mermaid', 'chart', 'json:chart', 'recharts'].includes(lang)) {
                                return <VisualChartRenderer language={lang} code={codeString} />;
                              }
                              return (
                                <code
                                  style={{
                                    background: 'rgba(0,0,0,0.05)',
                                    padding: '2px 5px',
                                    borderRadius: '4px',
                                    fontSize: '0.85em',
                                    fontFamily: 'monospace'
                                  }}
                                  {...props}
                                >
                                  {children}
                                </code>
                              );
                            }
                          }}
                        >
                          {note.content || ''}
                        </ReactMarkdown>
                      </div>
                    </div>

                    {/* Bottom: Executive Summary */}
                    {note.summary && (
                      <div style={{
                        padding: '12px 18px',
                        background: 'rgba(234, 240, 246, 0.4)',
                        borderLeft: `4px solid ${s.accentColor}`,
                        fontSize: '0.86rem',
                        lineHeight: 1.5,
                        color: s.textPrimary
                      }}>
                        <strong style={{ color: s.accentColor }}>💡 Tóm tắt cốt lõi (Summary): </strong>
                        {note.summary}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* VIEW 2: FLASHCARDS PLAYER */}
        {activeTab === 'flashcards' && (
          <div style={{ maxWidth: '650px', margin: '0 auto', padding: '10px 0' }}>
            {allFlashcards.length === 0 ? (
              <div style={{ textAlign: 'center', padding: '60px 20px', background: s.panelBg, borderRadius: '12px', border: `1px dashed ${s.borderColor}` }}>
                <Layers size={36} style={{ color: s.accentColor, marginBottom: '12px' }} />
                <h4 style={{ margin: '0 0 8px 0', color: s.textPrimary }}>Chưa có thẻ Flashcards nào</h4>
                <p style={{ fontSize: '0.85rem', color: s.textSecondary, marginBottom: '16px' }}>
                  Hãy chọn một ghi chú Cornell bên tab Ghi chú và bấm <strong>"Tạo Flashcards"</strong> để AI tự động trích xuất các câu hỏi ôn tập.
                </p>
                <button
                  onClick={() => setActiveTab('cornell')}
                  style={{
                    background: s.accentColor,
                    color: '#ffffff',
                    border: 'none',
                    borderRadius: '6px',
                    padding: '8px 16px',
                    fontSize: '0.85rem',
                    cursor: 'pointer'
                  }}
                >
                  Quay lại danh sách ghi chú
                </button>
              </div>
            ) : (
              <div>
                {/* Progress Bar & Header */}
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '12px', fontSize: '0.85rem', color: s.textSecondary }}>
                  <span>Thẻ <strong>{currentCardIndex + 1}</strong> / {allFlashcards.length}</span>
                  <span>Chủ đề: {allFlashcards[currentCardIndex]?.noteTitle}</span>
                </div>
                <div style={{ height: '4px', background: '#e1e4e8', borderRadius: '2px', marginBottom: '24px', overflow: 'hidden' }}>
                  <div style={{ height: '100%', background: s.accentColor, width: `${((currentCardIndex + 1) / allFlashcards.length) * 100}%`, transition: 'width 0.3s ease' }} />
                </div>

                {/* Flip Card Container */}
                <div
                  onClick={() => setIsFlipped(!isFlipped)}
                  style={{
                    minHeight: '260px',
                    background: '#ffffff',
                    borderRadius: '16px',
                    border: `2px solid ${isFlipped ? s.accentColor : s.borderColor}`,
                    boxShadow: '0 8px 24px rgba(0,0,0,0.06)',
                    padding: '32px',
                    display: 'flex',
                    flexDirection: 'column',
                    justifyContent: 'center',
                    alignItems: 'center',
                    textAlign: 'center',
                    cursor: 'pointer',
                    position: 'relative',
                    transition: 'all 0.2s ease',
                    boxSizing: 'border-box'
                  }}
                >
                  <div style={{
                    position: 'absolute',
                    top: '16px',
                    right: '16px',
                    fontSize: '0.75rem',
                    color: s.textSecondary,
                    display: 'flex',
                    alignItems: 'center',
                    gap: '4px'
                  }}>
                    <RotateCw size={12} />
                    Bấm để lật thẻ
                  </div>

                  <div style={{
                    fontSize: '0.78rem',
                    fontWeight: 600,
                    textTransform: 'uppercase',
                    letterSpacing: '1px',
                    color: isFlipped ? s.greenColor : s.accentColor,
                    marginBottom: '16px'
                  }}>
                    {isFlipped ? '✅ ĐÁP ÁN & GIẢI THÍCH' : '❓ CÂU HỎI ÔN TẬP'}
                  </div>

                  <div style={{ fontSize: '1.15rem', lineHeight: 1.6, color: s.textPrimary, fontWeight: 500 }}>
                    {isFlipped
                      ? allFlashcards[currentCardIndex]?.back
                      : allFlashcards[currentCardIndex]?.front
                    }
                  </div>

                  {!isFlipped && allFlashcards[currentCardIndex]?.hint && (
                    <div style={{ marginTop: '20px' }}>
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          setShowHint(!showHint);
                        }}
                        style={{
                          background: 'transparent',
                          border: 'none',
                          color: s.yellowColor,
                          fontSize: '0.8rem',
                          cursor: 'pointer',
                          textDecoration: 'underline'
                        }}
                      >
                        {showHint ? `Gợi ý: ${allFlashcards[currentCardIndex].hint}` : '💡 Xem gợi ý'}
                      </button>
                    </div>
                  )}
                </div>

                {/* Card Nav Controls */}
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginTop: '24px' }}>
                  <button
                    onClick={() => {
                      setIsFlipped(false);
                      setShowHint(false);
                      setCurrentCardIndex(prev => Math.max(0, prev - 1));
                    }}
                    disabled={currentCardIndex === 0}
                    style={{
                      background: '#ffffff',
                      border: `1px solid ${s.borderColor}`,
                      borderRadius: '8px',
                      padding: '8px 18px',
                      cursor: currentCardIndex === 0 ? 'not-allowed' : 'pointer',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '6px',
                      fontSize: '0.85rem',
                      opacity: currentCardIndex === 0 ? 0.5 : 1
                    }}
                  >
                    <ChevronLeft size={16} /> Thẻ trước
                  </button>

                  <button
                    onClick={() => setIsFlipped(!isFlipped)}
                    style={{
                      background: s.accentBg,
                      color: s.accentColor,
                      border: `1px solid ${s.accentColor}`,
                      borderRadius: '8px',
                      padding: '8px 20px',
                      cursor: 'pointer',
                      fontWeight: 600,
                      fontSize: '0.85rem'
                    }}
                  >
                    Lật thẻ
                  </button>

                  <button
                    onClick={() => {
                      setIsFlipped(false);
                      setShowHint(false);
                      setCurrentCardIndex(prev => Math.min(allFlashcards.length - 1, prev + 1));
                    }}
                    disabled={currentCardIndex === allFlashcards.length - 1}
                    style={{
                      background: s.accentColor,
                      color: '#ffffff',
                      border: 'none',
                      borderRadius: '8px',
                      padding: '8px 18px',
                      cursor: currentCardIndex === allFlashcards.length - 1 ? 'not-allowed' : 'pointer',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '6px',
                      fontSize: '0.85rem',
                      opacity: currentCardIndex === allFlashcards.length - 1 ? 0.5 : 1
                    }}
                  >
                    Thẻ tiếp <ChevronRight size={16} />
                  </button>
                </div>
              </div>
            )}
          </div>
        )}

        {/* VIEW 3: QUIZ PLAYER */}
        {activeTab === 'quiz' && (
          <div style={{ maxWidth: '720px', margin: '0 auto', padding: '10px 0' }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '20px' }}>
              <div>
                <h4 style={{ margin: 0, color: s.textPrimary, fontSize: '1.05rem' }}>Bài Quiz Trắc nghiệm Kiến thức</h4>
                <span style={{ fontSize: '0.82rem', color: s.textSecondary }}>
                  Tự động sinh từ tài liệu & ghi chú của chủ đề {topicName}
                </span>
              </div>
              <button
                onClick={handleGenerateQuiz}
                disabled={isGeneratingQuiz}
                style={{
                  background: s.accentColor,
                  color: '#ffffff',
                  border: 'none',
                  borderRadius: '6px',
                  padding: '7px 14px',
                  fontSize: '0.84rem',
                  fontWeight: 600,
                  cursor: isGeneratingQuiz ? 'not-allowed' : 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px'
                }}
              >
                <Sparkles size={14} className={isGeneratingQuiz ? 'spin' : ''} />
                {isGeneratingQuiz ? 'Đang tạo Quiz...' : 'Tạo bài Quiz mới'}
              </button>
            </div>

            {quizList.length === 0 ? (
              <div style={{ textAlign: 'center', padding: '60px 20px', background: s.panelBg, borderRadius: '12px', border: `1px dashed ${s.borderColor}` }}>
                <HelpCircle size={36} style={{ color: s.accentColor, marginBottom: '12px' }} />
                <h4 style={{ margin: '0 0 8px 0', color: s.textPrimary }}>Chưa có bài Quiz nào</h4>
                <p style={{ fontSize: '0.85rem', color: s.textSecondary, marginBottom: '16px' }}>
                  Bấm nút <strong>"Tạo bài Quiz mới"</strong> để AI tạo 5 câu hỏi trắc nghiệm kiểm tra độ hiểu sâu của bạn về chủ đề này.
                </p>
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
                {quizList.map((q, qIdx) => {
                  const selectedOpt = userAnswers[qIdx];
                  const isCorrect = selectedOpt === q.answerIndex;

                  return (
                    <div
                      key={qIdx}
                      style={{
                        background: '#ffffff',
                        borderRadius: '10px',
                        border: `1px solid ${s.borderColor}`,
                        padding: '20px',
                        boxShadow: '0 2px 6px rgba(0,0,0,0.03)'
                      }}
                    >
                      <div style={{ fontSize: '0.98rem', fontWeight: 600, color: s.textPrimary, marginBottom: '14px' }}>
                        Câu {qIdx + 1}: {q.question}
                      </div>

                      {/* Options */}
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                        {q.options.map((opt, optIdx) => {
                          const isChosen = selectedOpt === optIdx;
                          let optBg = 'transparent';
                          let optBorder = s.borderColor;

                          if (quizSubmitted) {
                            if (optIdx === q.answerIndex) {
                              optBg = 'rgba(26, 127, 55, 0.1)';
                              optBorder = s.greenColor;
                            } else if (isChosen && !isCorrect) {
                              optBg = 'rgba(207, 34, 46, 0.1)';
                              optBorder = s.redColor;
                            }
                          } else if (isChosen) {
                            optBg = s.accentBg;
                            optBorder = s.accentColor;
                          }

                          return (
                            <label
                              key={optIdx}
                              style={{
                                display: 'flex',
                                alignItems: 'center',
                                gap: '10px',
                                padding: '10px 14px',
                                borderRadius: '6px',
                                border: `1px solid ${optBorder}`,
                                background: optBg,
                                cursor: quizSubmitted ? 'default' : 'pointer',
                                fontSize: '0.88rem',
                                color: s.textPrimary,
                                transition: 'all 0.15s ease'
                              }}
                            >
                              <input
                                type="radio"
                                name={`quiz_q_${qIdx}`}
                                checked={isChosen}
                                disabled={quizSubmitted}
                                onChange={() => setUserAnswers(prev => ({ ...prev, [qIdx]: optIdx }))}
                                style={{ cursor: 'pointer' }}
                              />
                              <span>{opt}</span>
                            </label>
                          );
                        })}
                      </div>

                      {/* Explanation after submission */}
                      {quizSubmitted && (
                        <div style={{
                          marginTop: '14px',
                          padding: '10px 14px',
                          borderRadius: '6px',
                          background: isCorrect ? 'rgba(26, 127, 55, 0.08)' : 'rgba(207, 34, 46, 0.08)',
                          fontSize: '0.82rem',
                          lineHeight: 1.5,
                          color: isCorrect ? s.greenColor : s.redColor
                        }}>
                          <div style={{ fontWeight: 600, marginBottom: '4px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                            {isCorrect ? <CheckCircle2 size={14} /> : <XCircle size={14} />}
                            {isCorrect ? 'Chính xác!' : `Chưa đúng. Đáp án đúng là: ${q.options[q.answerIndex]}`}
                          </div>
                          <div style={{ color: s.textPrimary }}>{q.explanation}</div>
                        </div>
                      )}
                    </div>
                  );
                })}

                {/* Quiz Submit Button / Score */}
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '16px 0' }}>
                  {!quizSubmitted ? (
                    <button
                      onClick={() => setQuizSubmitted(true)}
                      disabled={Object.keys(userAnswers).length < quizList.length}
                      style={{
                        background: s.greenColor,
                        color: '#ffffff',
                        border: 'none',
                        borderRadius: '6px',
                        padding: '10px 24px',
                        fontWeight: 600,
                        fontSize: '0.9rem',
                        cursor: Object.keys(userAnswers).length < quizList.length ? 'not-allowed' : 'pointer',
                        opacity: Object.keys(userAnswers).length < quizList.length ? 0.6 : 1
                      }}
                    >
                      Nộp bài & Xem kết quả
                    </button>
                  ) : (
                    <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
                      <div style={{ fontSize: '1rem', fontWeight: 600, color: s.textPrimary }}>
                        Kết quả: {Object.entries(userAnswers).filter(([idx, ans]) => ans === quizList[Number(idx)].answerIndex).length} / {quizList.length} câu đúng
                      </div>
                      <button
                        onClick={() => {
                          setUserAnswers({});
                          setQuizSubmitted(false);
                        }}
                        style={{
                          background: s.accentColor,
                          color: '#ffffff',
                          border: 'none',
                          borderRadius: '6px',
                          padding: '8px 16px',
                          fontSize: '0.85rem',
                          cursor: 'pointer'
                        }}
                      >
                        Làm lại
                      </button>
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        )}
      </div>

      {/* CREATE / EDIT NOTE MODAL */}
      {isModalOpen && (
        <div style={{
          position: 'fixed',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          background: 'rgba(0,0,0,0.5)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          zIndex: 2000,
          backdropFilter: 'blur(4px)'
        }}>
          <div style={{
            background: '#ffffff',
            borderRadius: '12px',
            width: '90%',
            maxWidth: '680px',
            maxHeight: '85vh',
            display: 'flex',
            flexDirection: 'column',
            boxShadow: '0 12px 40px rgba(0,0,0,0.2)',
            overflow: 'hidden'
          }}>
            <div style={{
              padding: '16px 20px',
              borderBottom: `1px solid ${s.borderColor}`,
              background: s.panelBg,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between'
            }}>
              <h4 style={{ margin: 0, fontSize: '1.05rem', color: s.textPrimary }}>
                {editingNote ? 'Chỉnh sửa SmartNote' : 'Tạo SmartNote mới'}
              </h4>
              <button
                onClick={() => setIsModalOpen(false)}
                style={{ background: 'transparent', border: 'none', fontSize: '1.2rem', cursor: 'pointer', color: s.textSecondary }}
              >
                ✕
              </button>
            </div>

            <div style={{ padding: '20px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '14px' }}>
              <div>
                <label style={{ display: 'block', fontSize: '0.82rem', fontWeight: 600, color: s.textSecondary, marginBottom: '4px' }}>
                  Tiêu đề ghi chú *
                </label>
                <input
                  type="text"
                  value={noteForm.title}
                  onChange={e => setNoteForm(prev => ({ ...prev, title: e.target.value }))}
                  placeholder="Ví dụ: Tính chất mệnh đề phủ định"
                  style={{
                    width: '100%',
                    padding: '8px 12px',
                    borderRadius: '6px',
                    border: `1px solid ${s.borderColor}`,
                    fontSize: '0.9rem',
                    boxSizing: 'border-box'
                  }}
                />
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.82rem', fontWeight: 600, color: s.accentColor, marginBottom: '4px' }}>
                  📌 Từ khóa & Gợi ý (Cues) - Mỗi dòng một mục
                </label>
                <textarea
                  rows={3}
                  value={noteForm.cuesText}
                  onChange={e => setNoteForm(prev => ({ ...prev, cuesText: e.target.value }))}
                  placeholder="Khái niệm A&#10;Khi nào thì mệnh đề đúng?&#10;Quy tắc suy luận"
                  style={{
                    width: '100%',
                    padding: '8px 12px',
                    borderRadius: '6px',
                    border: `1px solid ${s.borderColor}`,
                    fontSize: '0.85rem',
                    fontFamily: 'monospace',
                    boxSizing: 'border-box'
                  }}
                />
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.82rem', fontWeight: 600, color: s.textSecondary, marginBottom: '4px' }}>
                  📝 Nội dung chi tiết (Markdown / KaTeX / Code) *
                </label>
                <textarea
                  rows={6}
                  value={noteForm.content}
                  onChange={e => setNoteForm(prev => ({ ...prev, content: e.target.value }))}
                  placeholder="Nhập nội dung ghi chép chi tiết..."
                  style={{
                    width: '100%',
                    padding: '8px 12px',
                    borderRadius: '6px',
                    border: `1px solid ${s.borderColor}`,
                    fontSize: '0.88rem',
                    fontFamily: 'monospace',
                    boxSizing: 'border-box'
                  }}
                />
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.82rem', fontWeight: 600, color: s.textSecondary, marginBottom: '4px' }}>
                  💡 Tóm tắt cốt lõi (Summary)
                </label>
                <input
                  type="text"
                  value={noteForm.summary}
                  onChange={e => setNoteForm(prev => ({ ...prev, summary: e.target.value }))}
                  placeholder="Tóm tắt 1-2 câu quan trọng nhất..."
                  style={{
                    width: '100%',
                    padding: '8px 12px',
                    borderRadius: '6px',
                    border: `1px solid ${s.borderColor}`,
                    fontSize: '0.88rem',
                    boxSizing: 'border-box'
                  }}
                />
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.82rem', fontWeight: 600, color: s.textSecondary, marginBottom: '4px' }}>
                  Thẻ phân loại (Tags) - Ngăn cách bởi dấu phẩy
                </label>
                <input
                  type="text"
                  value={noteForm.tagsText}
                  onChange={e => setNoteForm(prev => ({ ...prev, tagsText: e.target.value }))}
                  placeholder="Toán 10, Đại số, Mệnh đề"
                  style={{
                    width: '100%',
                    padding: '8px 12px',
                    borderRadius: '6px',
                    border: `1px solid ${s.borderColor}`,
                    fontSize: '0.85rem',
                    boxSizing: 'border-box'
                  }}
                />
              </div>
            </div>

            <div style={{
              padding: '12px 20px',
              borderTop: `1px solid ${s.borderColor}`,
              background: s.panelBg,
              display: 'flex',
              justifyContent: 'flex-end',
              gap: '10px'
            }}>
              <button
                onClick={() => setIsModalOpen(false)}
                style={{
                  background: '#ffffff',
                  border: `1px solid ${s.borderColor}`,
                  borderRadius: '6px',
                  padding: '7px 16px',
                  fontSize: '0.85rem',
                  cursor: 'pointer'
                }}
              >
                Hủy
              </button>
              <button
                onClick={handleSaveNote}
                style={{
                  background: s.accentColor,
                  color: '#ffffff',
                  border: 'none',
                  borderRadius: '6px',
                  padding: '7px 20px',
                  fontSize: '0.85rem',
                  fontWeight: 600,
                  cursor: 'pointer'
                }}
              >
                Lưu ghi chú
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
