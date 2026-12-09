'use client';

import { useState, useEffect, useCallback } from 'react';
import { PageItem } from './useSpaceData';
import { getApiUrl } from '../../../utils/api';

export function usePageEditor(currentPage: PageItem | null, onPageSaved?: (updatedPage: PageItem) => void) {
  const [editTitle, setEditTitle] = useState<string>('');
  const [editContent, setEditContent] = useState<string>('');
  const [isSaving, setIsSaving] = useState<boolean>(false);
  const [saveSuccess, setSaveSuccess] = useState<boolean>(false);
  const [conflictError, setConflictError] = useState<string | null>(null);

  // Sync editor fields when current page changes
  useEffect(() => {
    if (currentPage) {
      setEditTitle(currentPage.title || '');
      setEditContent(currentPage.content || '');
      setConflictError(null);
      setSaveSuccess(false);
    } else {
      setEditTitle('');
      setEditContent('');
    }
  }, [currentPage?.id, currentPage?.revision]);

  const handleSave = useCallback(async () => {
    if (!currentPage) return;
    setIsSaving(true);
    setConflictError(null);
    setSaveSuccess(false);

    try {
      const res = await fetch(getApiUrl(`/api/spaces/${currentPage.space_id}/pages/${currentPage.id}`), {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          title: editTitle,
          content: editContent,
          expected_revision: currentPage.revision,
          author: 'user',
        }),
      });

      if (res.status === 409) {
        const errJson = await res.json();
        setConflictError(errJson.detail || 'Xung đột phiên bản: Trang này đã được thay đổi bởi tác nhân hoặc phiên làm việc khác. Hãy tải lại nội dung trước khi lưu.');
        setIsSaving(false);
        return;
      }

      if (!res.ok) {
        throw new Error(`HTTP ${res.status}`);
      }

      const raw = await res.json();
      const updated: PageItem = raw.page || raw;
      setSaveSuccess(true);
      setTimeout(() => setSaveSuccess(false), 3000);

      if (onPageSaved) {
        onPageSaved(updated);
      }
    } catch (err: any) {
      console.error('Save page failed:', err);
      setConflictError(err.message || 'Không thể lưu trang');
    } finally {
      setIsSaving(false);
    }
  }, [currentPage, editTitle, editContent, onPageSaved]);

  return {
    editTitle,
    editContent,
    isSaving,
    saveSuccess,
    conflictError,
    setEditTitle,
    setEditContent,
    setConflictError,
    handleSave,
  };
}
