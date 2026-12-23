export type ApprovalDecision =
  | 'allow_once'
  | 'allow_conversation'
  | 'always_allow_bot'
  | 'deny';

export type ChatCardType =
  | 'action_approval'
  | 'ask_person'
  | 'bot_config_diff'
  | 'takeover_prompt'
  | 'pause_budget'
  | 'routine_draft'
  | 'skill_draft'
  | 'memory_review'
  | 'app_connect'
  | 'move_conversation';

export interface ActionApprovalCardPayload {
  type: 'action_approval';
  approvalId: string;
  actionType: string;
  botId?: string;
  botName?: string;
  target?: string;
  command?: string;
  reason?: string;
  riskCategory?: string;
  status?: string;
  allowedChoices?: ApprovalDecision[];
  payloadPreview?: Record<string, unknown>;
}

export interface AskPersonCardPayload {
  type: 'ask_person';
  questionId: string;
  botName?: string;
  question: string;
  context?: string;
  options?: string[];
  status?: 'open' | 'answered';
  answer?: string;
}

export interface ConfigDiffRow {
  field: string;
  before: string;
  after: string;
}

export interface BotConfigDiffCardPayload {
  type: 'bot_config_diff';
  changeId: string;
  title: string;
  summary?: string;
  loosensSafety?: boolean;
  rows: ConfigDiffRow[];
  status?: 'pending' | 'applied' | 'cancelled';
}

export interface TakeoverPromptCardPayload {
  type: 'takeover_prompt';
  agentId: string;
  botName?: string;
  reason: string;
  pageUrl?: string;
  status?: 'pending' | 'taken' | 'released';
}

export interface PauseBudgetCardPayload {
  type: 'pause_budget';
  runId: string;
  diagnosis: 'progressing' | 'has_results' | 'looping';
  stepsCompleted: number;
  limitLabel?: string;
  summary?: string;
  status?: 'pending' | 'keep_going' | 'stop_here';
}

export interface RoutineDraftCardPayload {
  type: 'routine_draft';
  taskId?: number;
  title: string;
  what: string;
  starts: string;
  does: 'act' | 'tell_only';
  until: 'stopped' | 'when_met';
  onlyIf?: string;
  status?: 'draft' | 'enabled' | 'removed';
  simulatedPreview?: string;
}

export interface SkillDraftCardPayload {
  type: 'skill_draft';
  slug: string;
  title: string;
  description: string;
  folder?: 'determined' | 'learned';
  instructionsPreview: string;
  status?: 'pending' | 'saved' | 'rejected';
}

export interface MemoryReviewCardPayload {
  type: 'memory_review';
  memoryId: string;
  content: string;
  source?: string;
  scope: 'bot' | 'team';
  status?: 'pending' | 'confirmed' | 'declined';
}

export interface AppConnectCardPayload {
  type: 'app_connect';
  appId: string;
  appName: string;
  state:
    | 'ready'
    | 'not_connected'
    | 'reconnect'
    | 'shared_not_connected'
    | 'shared_not_approved'
    | 'disabled'
    | 'not_granted'
    | 'owner_grantable';
  reason?: string;
}

export interface MoveConversationCardPayload {
  type: 'move_conversation';
  sessionId: string;
  targetCrewId: string;
  targetCrewName: string;
  targetBotId?: string;
  routinesCount?: number;
  status?: 'pending' | 'moved' | 'cancelled';
}

export type ChatCardPayload =
  | ActionApprovalCardPayload
  | AskPersonCardPayload
  | BotConfigDiffCardPayload
  | TakeoverPromptCardPayload
  | PauseBudgetCardPayload
  | RoutineDraftCardPayload
  | SkillDraftCardPayload
  | MemoryReviewCardPayload
  | AppConnectCardPayload
  | MoveConversationCardPayload;
