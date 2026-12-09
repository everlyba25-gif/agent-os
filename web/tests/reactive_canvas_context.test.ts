import { describe, it, expect } from 'vitest';
import fs from 'fs';
import path from 'path';

describe('Reactive Canvas Context Switching & Proactive SSE Stream', () => {
  it('CanvasContext.tsx declares openWorkflow, openWarRoom, openDocument, openReview and warroom mode', () => {
    const contextContent = fs.readFileSync(
      path.resolve(__dirname, '../src/context/CanvasContext.tsx'),
      'utf8'
    );

    // Modes
    expect(contextContent).toContain("'warroom'");
    expect(contextContent).toContain("'workflow'");
    expect(contextContent).toContain("'document'");
    expect(contextContent).toContain("'review'");

    // Method definitions in CanvasContextType
    expect(contextContent).toContain('openWorkflow: (runId: string, crewId?: string) => void;');
    expect(contextContent).toContain('openWarRoom: (goalId?: string) => void;');
    expect(contextContent).toContain('openDocument: (spaceIdOrDocId: string, pageId?: string, title?: string, content?: string) => void;');
    expect(contextContent).toContain('openReview: (reviewOrData: string | CanvasPayload) => void;');

    // Helper implementations
    expect(contextContent).toContain('const openWorkflow = useCallback');
    expect(contextContent).toContain('const openWarRoom = useCallback');
    expect(contextContent).toContain('const openDocument = useCallback');
    expect(contextContent).toContain('const openReview = useCallback');
  });

  it('CanvasPane.tsx supports warroom mode rendering', () => {
    const paneContent = fs.readFileSync(
      path.resolve(__dirname, '../src/components/workspace/CanvasPane.tsx'),
      'utf8'
    );
    expect(paneContent).toContain("mode === 'warroom'");
    expect(paneContent).toContain('Team War Room');
  });

  it('Chat.tsx automatically switches Canvas context on actions', () => {
    const chatContent = fs.readFileSync(
      path.resolve(__dirname, '../src/components/Chat.tsx'),
      'utf8'
    );

    // Destructures methods from useCanvas
    expect(chatContent).toContain('openWorkflow,');
    expect(chatContent).toContain('openWarRoom,');
    expect(chatContent).toContain('openDocument,');
    expect(chatContent).toContain('openReview,');

    // Handles WORKFLOW_TRIGGERED
    expect(chatContent).toContain("actionType === 'WORKFLOW_TRIGGERED'");
    expect(chatContent).toContain('openWorkflow(action.run_id || action.crew_id, action.crew_id)');

    // Handles LIVING_PAGE_CREATED
    expect(chatContent).toContain("actionType === 'LIVING_PAGE_CREATED'");
    expect(chatContent).toContain('openDocument(action.page_id)');

    // Handles REVIEW_PROPOSED
    expect(chatContent).toContain("actionType === 'REVIEW_PROPOSED'");
    expect(chatContent).toContain('openReview(action.review_id)');

    // Handles TEAM_DELEGATION
    expect(chatContent).toContain("actionType === 'TEAM_DELEGATION'");

    // Listens to proactive SSE stream
    expect(chatContent).toContain('/chat/stream?session_id=');
    expect(chatContent).toContain("addEventListener('proactive'");
  });
});
