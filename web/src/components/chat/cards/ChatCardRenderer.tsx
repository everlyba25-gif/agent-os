'use client';

import React from 'react';
import ActionApprovalCard from './ActionApprovalCard';
import AskPersonCard from './AskPersonCard';
import BotConfigDiffCard from './BotConfigDiffCard';
import TakeoverPromptCard from './TakeoverPromptCard';
import PauseBudgetCard from './PauseBudgetCard';
import RoutineDraftCard from './RoutineDraftCard';
import SkillDraftCard from './SkillDraftCard';
import MemoryReviewCard from './MemoryReviewCard';
import AppConnectCard from './AppConnectCard';
import MoveConversationCard from './MoveConversationCard';
import type {
  ApprovalDecision,
  ChatCardPayload,
  MoveConversationCardPayload,
  RoutineDraftCardPayload,
  SkillDraftCardPayload,
} from './types';

export interface ChatCardHandlers {
  onResolveApproval?: (approvalId: string, decision: ApprovalDecision) => Promise<void> | void;
  onAnswerQuestion?: (questionId: string, answer: string) => Promise<void> | void;
  onApplyConfigDiff?: (changeId: string) => Promise<void> | void;
  onCancelConfigDiff?: (changeId: string) => Promise<void> | void;
  onTakeControl?: (agentId: string) => void;
  onPauseDecision?: (runId: string, decision: 'keep_going' | 'stop_here') => Promise<void> | void;
  onTestRoutine?: (card: RoutineDraftCardPayload) => Promise<void> | void;
  onEnableRoutine?: (card: RoutineDraftCardPayload) => Promise<void> | void;
  onUndoRoutine?: (card: RoutineDraftCardPayload) => Promise<void> | void;
  onApproveSkill?: (card: SkillDraftCardPayload) => Promise<void> | void;
  onRejectSkill?: (card: SkillDraftCardPayload) => Promise<void> | void;
  onConfirmMemory?: (memoryId: string) => Promise<void> | void;
  onDeclineMemory?: (memoryId: string) => Promise<void> | void;
  onConnectApp?: (appId: string) => void;
  onRequestAppAccess?: (appId: string) => void;
  onMoveConversation?: (card: MoveConversationCardPayload) => Promise<void> | void;
  onCancelMove?: (card: MoveConversationCardPayload) => void;
}

interface Props extends ChatCardHandlers {
  card: ChatCardPayload;
}

export default function ChatCardRenderer({
  card,
  onResolveApproval,
  onAnswerQuestion,
  onApplyConfigDiff,
  onCancelConfigDiff,
  onTakeControl,
  onPauseDecision,
  onTestRoutine,
  onEnableRoutine,
  onUndoRoutine,
  onApproveSkill,
  onRejectSkill,
  onConfirmMemory,
  onDeclineMemory,
  onConnectApp,
  onRequestAppAccess,
  onMoveConversation,
  onCancelMove,
}: Props) {
  switch (card.type) {
    case 'action_approval':
      return (
        <ActionApprovalCard
          card={card}
          onResolve={onResolveApproval || (() => {})}
        />
      );
    case 'ask_person':
      return (
        <AskPersonCard
          card={card}
          onAnswer={onAnswerQuestion || (() => {})}
        />
      );
    case 'bot_config_diff':
      return (
        <BotConfigDiffCard
          card={card}
          onApply={onApplyConfigDiff || (() => {})}
          onCancel={onCancelConfigDiff || (() => {})}
        />
      );
    case 'takeover_prompt':
      return (
        <TakeoverPromptCard
          card={card}
          onTakeControl={onTakeControl || (() => {})}
        />
      );
    case 'pause_budget':
      return (
        <PauseBudgetCard
          card={card}
          onDecision={onPauseDecision || (() => {})}
        />
      );
    case 'routine_draft':
      return (
        <RoutineDraftCard
          card={card}
          onTest={onTestRoutine}
          onEnable={onEnableRoutine}
          onUndo={onUndoRoutine}
        />
      );
    case 'skill_draft':
      return (
        <SkillDraftCard
          card={card}
          onApprove={onApproveSkill}
          onReject={onRejectSkill}
        />
      );
    case 'memory_review':
      return (
        <MemoryReviewCard
          card={card}
          onConfirm={onConfirmMemory}
          onDecline={onDeclineMemory}
        />
      );
    case 'app_connect':
      return (
        <AppConnectCard
          card={card}
          onConnect={onConnectApp}
          onRequestAccess={onRequestAppAccess}
        />
      );
    case 'move_conversation':
      return (
        <MoveConversationCard
          card={card}
          onMove={onMoveConversation}
          onCancel={onCancelMove}
        />
      );
    default:
      return null;
  }
}
