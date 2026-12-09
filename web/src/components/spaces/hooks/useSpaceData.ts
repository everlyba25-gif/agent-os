'use client';

import { useState, useEffect, useCallback } from 'react';
import { getApiUrl } from '../../../utils/api';

export interface SpaceItem {
  id: string;
  name: string;
  description?: string;
  icon?: string;
  color?: string;
  mount_path?: string | null;
  sync_mode?: string;
  last_synced_at?: string | null;
  created_at?: string;
  updated_at?: string;
}

export interface PageItem {
  id: string;
  space_id: string;
  parent_id?: string | null;
  title: string;
  content: string;
  revision: number;
  order_index?: number;
  file_relative_path?: string | null;
  content_hash?: string | null;
  created_by?: string;
  updated_by?: string;
  created_at?: string;
  updated_at?: string;
}

export function useSpaceData(initialSpaceId?: string, initialPageId?: string) {
  const [spaces, setSpaces] = useState<SpaceItem[]>([]);
  const [pagesBySpace, setPagesBySpace] = useState<Record<string, PageItem[]>>({});
  const [expandedSpaces, setExpandedSpaces] = useState<Record<string, boolean>>({});
  const [selectedSpaceId, setSelectedSpaceId] = useState<string>(initialSpaceId || '');
  const [selectedPageId, setSelectedPageId] = useState<string>(initialPageId || '');
  const [currentPage, setCurrentPage] = useState<PageItem | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const loadSpaces = useCallback(async () => {
    try {
      setIsLoading(true);
      setError(null);
      const res = await fetch(getApiUrl('/api/spaces'));
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const raw = await res.json();
      const data: SpaceItem[] = Array.isArray(raw)
        ? raw
        : (raw.spaces && Array.isArray(raw.spaces))
        ? raw.spaces
        : [];

      setSpaces(data);

      // Auto select first space if none selected
      if (data.length > 0 && !selectedSpaceId) {
        setSelectedSpaceId(data[0].id);
      }

      // Fetch pages for each space
      const pagesMap: Record<string, PageItem[]> = {};
      const expMap: Record<string, boolean> = { ...expandedSpaces };

      await Promise.all(
        data.map(async (sp) => {
          try {
            const pRes = await fetch(getApiUrl(`/api/spaces/${sp.id}/pages`));
            if (pRes.ok) {
              const pRaw = await pRes.json();
              pagesMap[sp.id] = Array.isArray(pRaw)
                ? pRaw
                : (pRaw.pages && Array.isArray(pRaw.pages))
                ? pRaw.pages
                : [];
            }
          } catch (pErr) {
            console.error(`Failed to load pages for space ${sp.id}:`, pErr);
            pagesMap[sp.id] = [];
          }
          if (expMap[sp.id] === undefined) {
            expMap[sp.id] = true; // Auto expand by default
          }
        })
      );

      setPagesBySpace(pagesMap);
      setExpandedSpaces(expMap);

      // If initial page id provided, load it
      if (initialPageId) {
        for (const spId of Object.keys(pagesMap)) {
          const found = pagesMap[spId].find((p) => p.id === initialPageId);
          if (found) {
            setSelectedSpaceId(spId);
            setSelectedPageId(found.id);
            setCurrentPage(found);
            break;
          }
        }
      }
    } catch (err: any) {
      console.error('Error loading spaces:', err);
      setError(err.message || 'Không thể tải danh sách Living Spaces');
    } finally {
      setIsLoading(false);
    }
  }, [selectedSpaceId, initialPageId]);

  const loadPageDetails = useCallback(async (spaceId: string, pageId: string) => {
    try {
      const res = await fetch(getApiUrl(`/api/spaces/${spaceId}/pages/${pageId}`));
      if (res.ok) {
        const raw = await res.json();
        const pageData: PageItem = raw.page || raw;
        setCurrentPage(pageData);
        setSelectedPageId(pageId);
        setSelectedSpaceId(spaceId);
        return pageData;
      }
    } catch (err) {
      console.error(`Error loading page ${pageId}:`, err);
    }
    return null;
  }, []);

  const toggleExpandSpace = useCallback((spaceId: string) => {
    setExpandedSpaces((prev) => ({
      ...prev,
      [spaceId]: !prev[spaceId],
    }));
  }, []);

  useEffect(() => {
    loadSpaces();
  }, []);

  return {
    spaces,
    pagesBySpace,
    expandedSpaces,
    selectedSpaceId,
    selectedPageId,
    currentPage,
    isLoading,
    error,
    setSelectedSpaceId,
    setSelectedPageId,
    setCurrentPage,
    loadSpaces,
    loadPageDetails,
    toggleExpandSpace,
  };
}
