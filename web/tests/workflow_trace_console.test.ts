import { describe, it, expect } from 'vitest';
import {
  detectOutputDisplayType,
  OutputDisplayType,
} from '../src/components/workflows/WorkflowTraceConsole';

describe('WorkflowTraceConsole Output Classification', () => {
  it('nhận diện đúng định dạng media cho đường dẫn tệp âm thanh / video / hình ảnh', () => {
    expect(detectOutputDisplayType('/static/outputs/audio_speech.mp3')).toBe('media');
    expect(detectOutputDisplayType('workspace/video_output.mp4')).toBe('media');
    expect(detectOutputDisplayType('charts/summary.png')).toBe('media');
  });

  it('nhận diện đúng dữ liệu JSON để hiển thị Table', () => {
    const jsonStr = JSON.stringify([{ id: 1, name: 'Alice' }, { id: 2, name: 'Bob' }]);
    expect(detectOutputDisplayType(jsonStr)).toBe('json_table');
  });

  it('nhận diện đúng Markdown với tiêu đề và danh sách', () => {
    const mdStr = `# Kết quả phân tích\n- Mục 1: Hoàn tất\n- Mục 2: Đang xử lý`;
    expect(detectOutputDisplayType(mdStr)).toBe('markdown');
  });

  it('nhận diện đúng khối Code snippet', () => {
    const codeStr = 'def execute_step(payload):\n    return {"status": "ok"}';
    expect(detectOutputDisplayType(codeStr)).toBe('code');
  });
});
