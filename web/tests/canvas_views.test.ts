import { describe, it, expect } from 'vitest';
import CanvasToolbar from '../src/components/workspace/CanvasToolbar';
import CanvasReviewView from '../src/components/workspace/CanvasReviewView';
import CanvasDocumentView from '../src/components/workspace/CanvasDocumentView';
import CanvasPane from '../src/components/workspace/CanvasPane';
import fs from 'fs';
import path from 'path';

describe('Canvas Views Integrity', () => {
  it('correctly exports all Canvas view components', () => {
    expect(typeof CanvasToolbar).toBe('function');
    expect(typeof CanvasReviewView).toBe('function');
    expect(typeof CanvasDocumentView).toBe('function');
    expect(typeof CanvasPane).toBe('function');
  });

  it('CanvasToolbar includes title, badge, toggle and close action buttons', () => {
    const content = fs.readFileSync(
      path.resolve(__dirname, '../src/components/workspace/CanvasToolbar.tsx'),
      'utf8'
    );
    expect(content).toContain('onClose');
    expect(content).toContain('onToggleFullscreen');
    expect(content).toContain('onToggleEdit');
    expect(content).toContain('aria-label="Đóng Canvas"');
  });

  it('CanvasReviewView contains approve and decline handlers', () => {
    const content = fs.readFileSync(
      path.resolve(__dirname, '../src/components/workspace/CanvasReviewView.tsx'),
      'utf8'
    );
    expect(content).toContain('handleApprove');
    expect(content).toContain('handleDecline');
    expect(content).toContain('/api/spaces/reviews');
    expect(content).toContain('Phê duyệt & Lưu vào Space');
  });
});
