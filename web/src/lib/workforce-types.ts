export interface AgentEntity {
  id: string;
  name: string;
  avatar: string;
  color: string;
  role_title: string;
  department?: string;
  reports_to?: string | null;
  is_human: boolean;
  llm_provider: string;
  model: string;
  fallback_model?: string | null;
  fallback_provider?: string | null;
  fallback_base_url?: string | null;
  fallback_api_key?: string | null;
  temperature: number;
  soul_markdown: string;
  max_iterations: number;
  llm_timeout: number;
  auto_resume?: boolean;
  max_auto_resumes?: number;
  is_chat_enabled?: boolean;
  api_key?: string;
  base_url?: string;
  allowed_tools: string[];
  allowed_skills: string[];
  require_human_approval: boolean;
  is_active: boolean;
}

export interface CreateAgentPayload {
  name: string;
  avatar?: string;
  color?: string;
  role_title?: string;
  department?: string;
  reports_to?: string | null;
  llm_provider?: string;
  model?: string;
  fallback_model?: string | null;
  fallback_provider?: string | null;
  fallback_base_url?: string | null;
  fallback_api_key?: string | null;
  temperature?: number;
  soul_markdown?: string;
  llm_timeout?: number;
  max_iterations?: number;
  auto_resume?: boolean;
  max_auto_resumes?: number;
  is_chat_enabled?: boolean;
  api_key?: string;
  base_url?: string;
  allowed_tools?: string[];
  allowed_skills?: string[];
  require_human_approval?: boolean;
}

export interface UpdateAgentPayload {
  name?: string;
  avatar?: string;
  color?: string;
  role_title?: string;
  department?: string;
  reports_to?: string | null;
  llm_provider?: string;
  model?: string;
  fallback_model?: string | null;
  fallback_provider?: string | null;
  fallback_base_url?: string | null;
  fallback_api_key?: string | null;
  temperature?: number;
  soul_markdown?: string;
  llm_timeout?: number;
  max_iterations?: number;
  auto_resume?: boolean;
  max_auto_resumes?: number;
  is_chat_enabled?: boolean;
  api_key?: string;
  base_url?: string;
  allowed_tools?: string[];
  allowed_skills?: string[];
  require_human_approval?: boolean;
}
