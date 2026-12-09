'use client';

import React, { useCallback, useEffect, useState } from 'react';
import { GripVertical } from 'lucide-react';

export interface PaneSplitterProps {
  splitRatio: number;
  onResize: (newRatio: number) => void;
  onReset?: () => void;
  containerRef?: React.RefObject<HTMLDivElement | null>;
  disabled?: boolean;
}

export default function PaneSplitter({
  splitRatio,
  onResize,
  onReset,
  containerRef,
  disabled = false
}: PaneSplitterProps) {
  const [isDragging, setIsDragging] = useState(false);

  const handleMouseDown = useCallback((e: React.MouseEvent) => {
    if (disabled) return;
    e.preventDefault();
    setIsDragging(true);
  }, [disabled]);

  useEffect(() => {
    if (!isDragging) return;

    const handleMouseMove = (e: MouseEvent) => {
      if (!containerRef?.current) {
        const ratio = (e.clientX / window.innerWidth) * 100;
        onResize(ratio);
        return;
      }
      const rect = containerRef.current.getBoundingClientRect();
      const relativeX = e.clientX - rect.left;
      const ratio = (relativeX / rect.width) * 100;
      onResize(ratio);
    };

    const handleMouseUp = () => {
      setIsDragging(false);
    };

    window.addEventListener('mousemove', handleMouseMove);
    window.addEventListener('mouseup', handleMouseUp);
    return () => {
      window.removeEventListener('mousemove', handleMouseMove);
      window.removeEventListener('mouseup', handleMouseUp);
    };
  }, [isDragging, containerRef, onResize]);

  return (
    <div
      role="separator"
      tabIndex={0}
      aria-orientation="vertical"
      aria-valuenow={splitRatio}
      aria-valuemin={30}
      aria-valuemax={75}
      aria-label="Điều chỉnh tỷ lệ cửa sổ"
      onMouseDown={handleMouseDown}
      onDoubleClick={onReset}
      style={{
        width: '10px',
        cursor: disabled ? 'default' : 'col-resize',
        background: isDragging ? 'rgba(9, 105, 218, 0.15)' : 'transparent',
        transition: 'background 0.15s ease',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        position: 'relative',
        zIndex: 20,
        userSelect: 'none',
        flexShrink: 0
      }}
      className="pane-splitter-divider"
    >
      <div
        style={{
          width: '2px',
          height: '100%',
          background: isDragging ? 'var(--primary-color, #0969da)' : 'var(--border-color, #d0d7de)'
        }}
      />
      <div
        style={{
          position: 'absolute',
          background: 'var(--bg-secondary, #f6f8fa)',
          border: '1px solid var(--border-color, #d0d7de)',
          borderRadius: '4px',
          padding: '4px 1px',
          color: 'var(--text-secondary, #57606a)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          boxShadow: '0 1px 3px rgba(0,0,0,0.1)'
        }}
      >
        <GripVertical size={12} />
      </div>
    </div>
  );
}
