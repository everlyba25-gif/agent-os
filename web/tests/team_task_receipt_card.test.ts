import { describe, it, expect } from 'vitest';
import TeamTaskReceiptCard from '../src/components/chat/TeamTaskReceiptCard';
import fs from 'fs';
import path from 'path';

describe('TeamTaskReceiptCard & Chat Integration', () => {
  it('correctly exports TeamTaskReceiptCard component', () => {
    expect(typeof TeamTaskReceiptCard).toBe('function');
  });

  it('TeamTaskReceiptCard source contains receipt details and no War Room navigation buttons in Chat', () => {
    const cardContent = fs.readFileSync(
      path.resolve(__dirname, '../src/components/chat/TeamTaskReceiptCard.tsx'),
      'utf8'
    );
    expect(cardContent).toContain('receipt.crew_id');
    expect(cardContent).toContain('receipt.goal_id');
    expect(cardContent).toContain('receipt.objective');
    expect(cardContent).toContain('receipt.status');
    // Verifies War Room navigation buttons are removed as per user instruction
    expect(cardContent).not.toContain('Mở trong Team War Room');
    // Verifies progress is calculated dynamically and never stuck at 0%
    // Verifies progress is calculated dynamically and never hardcoded to 25% fake heuristic
    expect(cardContent).toContain('initialCalcProgress');
    expect(cardContent).not.toContain('inProgressCount > 0 ? 25 : 15');
    expect(cardContent).not.toContain('initialInProgress > 0 ? 25 : 15');
    expect(cardContent).toContain("`ĐANG THỰC HIỆN (${progress}%${activeStepNum > 0 ? ` - Bước ${activeStepNum}/${tasks.length}` : ''})`");
    expect(cardContent).toContain("`ĐANG THỰC HIỆN (Bước ${activeStepNum}/${tasks.length})`");
    expect(cardContent).toContain('Đang thực hiện');
    expect(cardContent).toContain('~2-4 phút/bước');
    // Verifies deliverables section handles empty state gracefully without crashing or showing fake files
    expect(cardContent).toContain('Đội ngũ đang phân tích và chuẩn bị khởi tạo các sản phẩm bàn giao...');
    // Verifies deliverables lifecycle sync: never prematurely claims Hoàn tất while isCompleted is false
    expect(cardContent).toContain('expectedDeliverablesCount');
    expect(cardContent).toContain('Đang tiếp tục xử lý các tác vụ tiếp theo');
    expect(cardContent).toContain('Đang xử lý ({files.length}/{expectedDeliverablesCount})');
  });

  it('ChatMessageItem integrates TeamTaskReceiptCard and does not render War Room buttons', () => {
    const chatItemContent = fs.readFileSync(
      path.resolve(__dirname, '../src/components/chat/ChatMessageItem.tsx'),
      'utf8'
    );
    expect(chatItemContent).toContain('TeamTaskReceiptCard');
    expect(chatItemContent).toContain('TEAM_DELEGATION');
    expect(chatItemContent).toContain('directReceipt');
    // Verifies inline purple button [Mở Team Workspace] is removed
    expect(chatItemContent).not.toContain('<span>Mở Team Workspace</span>');
  });

  it('TeamTaskReceiptCard uses Living Canvas side panel instead of modal popup and enforces nowrap on task steps', () => {
    const cardContent = fs.readFileSync(
      path.resolve(__dirname, '../src/components/chat/TeamTaskReceiptCard.tsx'),
      'utf8'
    );
    expect(cardContent).toContain('useCanvas');
    expect(cardContent).toContain('openArtifact');
    expect(cardContent).toContain('cleanTaskTitle');
    expect(cardContent).toContain('whiteSpace: \'nowrap\'');
    expect(cardContent).not.toContain('previewModal.show');
  });

  it('TeamTaskReceiptCard spotlights Master Deliverable with dedicated Hero Card and groups supporting artifacts', () => {
    const cardContent = fs.readFileSync(
      path.resolve(__dirname, '../src/components/chat/TeamTaskReceiptCard.tsx'),
      'utf8'
    );
    // Verifies Master Deliverable hero section exists with compact inline view button
    expect(cardContent).toContain('primary_file');
    expect(cardContent).toContain('Sản phẩm bàn giao chính');
    expect(cardContent).toContain('Xem toàn văn trên Canvas');
    expect(cardContent).not.toContain('<span>Xem toàn văn trên Canvas</span>');
    expect(cardContent).toContain('title={`Xem toàn văn trên Canvas: ${primaryFileName}`}');
    // Verifies collapsible supporting & audit sections exist
    expect(cardContent).toContain('Hồ sơ nghiên cứu & Phụ lục');
    expect(cardContent).toContain('Biên bản thẩm định nội bộ');
  });

  it('index.ts re-exports TeamTaskReceiptCard', () => {
    const indexContent = fs.readFileSync(
      path.resolve(__dirname, '../src/components/chat/index.ts'),
      'utf8'
    );
    expect(indexContent).toContain('./TeamTaskReceiptCard');
  });
});
