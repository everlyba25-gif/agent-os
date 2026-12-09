/**
 * Shared types, constants, and pure helpers for the Agents manager UI.
 * Extracted from AgentsManager.tsx to keep the component focused on orchestration.
 */

export interface Profile {
  name: string;
  provider: string;
  model: string;
  gateway_status: string;
  is_active: number;
  soul_content: string;
  color?: string;
  api_key?: string;
  base_url?: string;
  llm_timeout?: number;
  max_iterations?: number | null;
  auto_resume?: boolean | null;
  max_auto_resumes?: number | null;
}

export type AgentTab = 'profile' | 'persona' | 'memory' | 'advanced';

export const PROVIDER_OPTIONS = [
  'Default (Models Manager)',
  'OpenRouter',
  'NVIDIA',
  'Anthropic',
  'Groq',
  'Gemini',
  'Local',
];

export const COLORS_PALETTE = [
  '#388bfd', '#09cb99', '#1fdb57', '#8c4feb', '#eb7a1e', '#eb3e34', '#1eeb9b', '#1e7feb', '#8b34eb', '#27cc63', '#d15306',
  '#ba3028', '#f0a818', '#263c52', '#eb1b7a', '#06b57d', '#0066ff', '#574feb', '#ff6b9d', '#16d6c3', '#ffd175', '#57606a'
];

export const DEFAULT_PERSONA_TEMPLATE = `# Hermes Agent Persona

<!--
This file defines the agent's personality and tone.
The agent will embody whatever you write here.
Edit this to customize how Hermes communicates with you.

Examples:
  - "You are a warm, playful assistant who uses kaomoji occasionally."
  - "You are a concise technical expert. No fluff, just facts."
  - "You speak like a friendly coworker who happens to know everything."

This file is loaded fresh each message -- no restart needed.
Delete the contents (or this file) to use the default personality.
-->`;

export const getAvatarStyle = (name: string, customColor?: string) => {
  if (customColor) {
    return { bg: customColor, text: '#fff' };
  }
  const hash = name.split('').reduce((acc, char) => acc + char.charCodeAt(0), 0);
  const colors = [
    { bg: '#388bfd', text: '#fff' },
    { bg: '#3fb950', text: '#fff' },
    { bg: '#f0883e', text: '#fff' },
    { bg: '#bc8cff', text: '#fff' },
    { bg: '#d4c222', text: '#fff' },
  ];
  return colors[hash % colors.length];
};

export const TAB_ICONS: Record<AgentTab, React.ReactNode> = {
  profile: (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path>
      <circle cx="12" cy="7" r="4"></circle>
    </svg>
  ),
  persona: (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"></polygon>
    </svg>
  ),
  memory: (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <ellipse cx="12" cy="5" rx="9" ry="3"></ellipse>
      <path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"></path>
      <path d="M3 12c0 1.66 4 3 9 3s9-1.34 9-3"></path>
    </svg>
  ),
  advanced: (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <circle cx="12" cy="12" r="3"></circle>
      <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"></path>
    </svg>
  ),
};

export const TAB_LABELS: Record<AgentTab, string> = {
  profile: 'Profile',
  persona: 'Persona',
  memory: 'Agent Memory',
  advanced: 'Advanced',
};
