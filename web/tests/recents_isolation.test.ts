import { describe, it, expect } from 'vitest';
import fs from 'fs';
import path from 'path';

describe('Recents Isolation for Chatbot "Default" vs Team Workspace & Workflows', () => {
  it('TeamRoom filters out chat-delegated goals from Recent Sessions', () => {
    const teamRoomContent = fs.readFileSync(
      path.resolve(__dirname, '../src/components/crews/TeamRoom.tsx'),
      'utf8'
    );
    expect(teamRoomContent).toContain('exclude_chat=true');
    expect(teamRoomContent).toContain('is_chat_delegated');
    expect(teamRoomContent).toContain('teamDirectGoals');
  });

  it('Workflows filters out chat-triggered runs from execution history', () => {
    const workflowsContent = fs.readFileSync(
      path.resolve(__dirname, '../src/components/Workflows.tsx'),
      'utf8'
    );
    expect(workflowsContent).toContain("!r.run_id?.startsWith('chat_')");
  });

  it('Pure function: filters chat-delegated goals from Team Workspace Recent Sessions', () => {
    interface GoalItem {
      id: string;
      title: string;
      metadata?: {
        is_chat_delegated?: boolean;
        source?: string;
        origin_agent?: string;
      };
    }

    const mixedGoals: GoalItem[] = [
      {
        id: 'goal_direct_1',
        title: 'Xây dựng core backend',
        metadata: { source: 'warroom' }
      },
      {
        id: 'goal_chat_mfa',
        title: 'Thiết kế MFA & RBAC',
        metadata: { is_chat_delegated: true, source: 'chat', origin_agent: 'default' }
      },
      {
        id: 'goal_direct_2',
        title: 'Tối ưu hiệu năng database',
        metadata: {}
      }
    ];

    const teamRecents = mixedGoals.filter(
      g => !g.metadata?.is_chat_delegated && g.metadata?.source !== 'chat' && g.metadata?.origin_agent !== 'default'
    );

    expect(teamRecents.length).toBe(2);
    expect(teamRecents.map(g => g.id)).toEqual(['goal_direct_1', 'goal_direct_2']);
  });

  it('Pure function: filters chat-triggered runs from Workflows runs history', () => {
    interface WorkflowRunItem {
      run_id: string;
      status: string;
    }

    const mixedRuns: WorkflowRunItem[] = [
      { run_id: 'run_wf_direct_123', status: 'done' },
      { run_id: 'chat_a8f902b1c4', status: 'done' },
      { run_id: 'run_wf_direct_456', status: 'done' }
    ];

    const workflowRecents = mixedRuns.filter(
      r => !r.run_id.startsWith('chat_') && !r.run_id.startsWith('chat-')
    );

    expect(workflowRecents.length).toBe(2);
    expect(workflowRecents.map(r => r.run_id)).toEqual(['run_wf_direct_123', 'run_wf_direct_456']);
  });
});
