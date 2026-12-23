'use client';

import React, { useState } from 'react';
import { useCanvas } from '../../context/CanvasContext';
import CanvasToolbar from './CanvasToolbar';
import CanvasReviewView from './CanvasReviewView';
import CanvasDocumentView from './CanvasDocumentView';
import CanvasWorkflowView from './CanvasWorkflowView';
import { isHtmlOrSvgPath } from './HtmlPreviewFrame';

export default function CanvasPane() {
  const {
    mode,
    payload,
    closeCanvas,
    isExpandedFullscreen,
    toggleFullscreen,
    updateCanvasContent
  } = useCanvas();

  const [isEditing, setIsEditing] = useState(false);

  if (mode === 'closed' || !payload) {
    return null;
  }

  const isHtmlArtifact =
    mode === 'artifact' &&
    (payload.artifactType === 'html' || isHtmlOrSvgPath(payload.artifactPath || payload.title));

  const badgeText =
    mode === 'review'
      ? 'Bản Nháp Trình Duyệt'
      : mode === 'document'
      ? 'Living Space'
      : mode === 'workflow'
      ? 'Workflow Canvas'
      : mode === 'warroom'
      ? 'Team War Room'
      : isHtmlArtifact
      ? 'HTML Preview'
      : 'Artifact';

  const badgeColor =
    mode === 'review'
      ? '#0969da'
      : mode === 'document'
      ? '#2ea043'
      : mode === 'workflow'
      ? '#6366f1'
      : mode === 'warroom'
      ? '#d97706'
      : isHtmlArtifact
      ? '#0284c7'
      : '#8250df';

  return (
    <div
      data-testid="canvas-pane-container"
      style={{
        display: 'flex',
        flexDirection: 'column',
        height: '100%',
        width: isExpandedFullscreen ? '100%' : '100%',
        background: 'var(--bg-primary, #ffffff)',
        borderLeft: isExpandedFullscreen ? 'none' : '1px solid var(--border-color, #d0d7de)',
        position: isExpandedFullscreen ? 'fixed' : 'relative',
        top: isExpandedFullscreen ? 0 : 'auto',
        left: isExpandedFullscreen ? 0 : 'auto',
        right: isExpandedFullscreen ? 0 : 'auto',
        bottom: isExpandedFullscreen ? 0 : 'auto',
        zIndex: isExpandedFullscreen ? 100 : 10,
        overflow: 'hidden'
      }}
      className="canvas-pane-container"
    >
      <CanvasToolbar
        title={payload.title || 'Living Canvas'}
        badge={badgeText}
        badgeColor={badgeColor}
        isEditable={mode === 'document'}
        isEditing={isEditing}
        onToggleEdit={() => setIsEditing((prev) => !prev)}
        isFullscreen={isExpandedFullscreen}
        onToggleFullscreen={toggleFullscreen}
        onClose={closeCanvas}
      />

      <div style={{ flex: 1, minHeight: 0, overflow: 'hidden' }}>
        {mode === 'review' ? (
          <CanvasReviewView reviewData={payload} />
        ) : mode === 'workflow' ? (
          <CanvasWorkflowView />
        ) : mode === 'warroom' ? (
          <div style={{ padding: '24px', height: '100%', overflow: 'auto' }}>
            <h3 style={{ fontSize: '1.1rem', fontWeight: 600, color: 'var(--text-primary)', marginBottom: '8px' }}>
              Team War Room
            </h3>
            <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
              Goal ID: {payload.goalId || 'Chưa chỉ định'}
            </p>
          </div>
        ) : (
          <CanvasDocumentView
            key={`${payload.spaceId || ''}_${payload.pageId || ''}_${payload.title || ''}`}
            documentData={payload}
            isEditing={isEditing}
            onSaved={(newContent) => {
              updateCanvasContent(newContent);
              setIsEditing(false);
            }}
          />
        )}
      </div>
    </div>
  );
}
