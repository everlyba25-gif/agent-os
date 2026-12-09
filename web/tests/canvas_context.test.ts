import { describe, it, expect } from 'vitest';
import {
  clampSplitRatio,
  CANVAS_STORAGE_KEY,
  CanvasProvider,
  useCanvas
} from '../src/context/CanvasContext';

describe('CanvasContext Core Logic', () => {
  it('correctly exports CanvasProvider and useCanvas hook', () => {
    expect(typeof CanvasProvider).toBe('function');
    expect(typeof useCanvas).toBe('function');
    expect(CANVAS_STORAGE_KEY).toBe('agent_os_canvas_split_ratio');
  });

  it('clamps split ratio correctly within bounds [30, 75]', () => {
    expect(clampSplitRatio(50)).toBe(50);
    expect(clampSplitRatio(20)).toBe(30);
    expect(clampSplitRatio(29.4)).toBe(30);
    expect(clampSplitRatio(80)).toBe(75);
    expect(clampSplitRatio(75.8)).toBe(75);
    expect(clampSplitRatio(60.2)).toBe(60);
    expect(clampSplitRatio(NaN)).toBe(50);
  });
});
