import { describe, it, expect } from 'vitest';
import PaneSplitter from '../src/components/workspace/PaneSplitter';
import fs from 'fs';
import path from 'path';

describe('PaneSplitter Component', () => {
  it('correctly exports PaneSplitter component function', () => {
    expect(typeof PaneSplitter).toBe('function');
  });

  it('implements col-resize cursor and ARIA separator roles', () => {
    const fileContent = fs.readFileSync(
      path.resolve(__dirname, '../src/components/workspace/PaneSplitter.tsx'),
      'utf8'
    );
    expect(fileContent).toContain('role="separator"');
    expect(fileContent).toContain('aria-orientation="vertical"');
    expect(fileContent).toContain('aria-valuemin={30}');
    expect(fileContent).toContain('aria-valuemax={75}');
    expect(fileContent).toContain('cursor: disabled ? \'default\' : \'col-resize\'');
    expect(fileContent).toContain('onDoubleClick={onReset}');
  });
});
