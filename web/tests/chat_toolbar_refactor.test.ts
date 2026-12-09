import { describe, it, expect } from 'vitest';
import fs from 'fs';
import path from 'path';
import { isTechnicalAgent } from '../src/utils/agent-roles';

describe('Chat Toolbar Role-Based Architecture', () => {
  it('correctly classifies non-technical agents (like Book-Writer)', () => {
    expect(isTechnicalAgent('Book-Writer', null)).toBe(false);
    expect(isTechnicalAgent('Creative Novelist', { role_title: 'Author', department: 'Content' })).toBe(false);
    expect(isTechnicalAgent('Marketing Lead', { role_title: 'Marketing Specialist', department: 'Marketing' })).toBe(false);
    expect(isTechnicalAgent('HR Assistant', { role_title: 'HR Recruiter', department: 'Human Resources' })).toBe(false);
  });

  it('correctly classifies technical agents (like Developer, QA, DevOps)', () => {
    expect(isTechnicalAgent('emp_developer', null)).toBe(true);
    expect(isTechnicalAgent('Fullstack Engineer', { role_title: 'Senior Software Engineer', department: 'Engineering' })).toBe(true);
    expect(isTechnicalAgent('QA Reviewer', { role_title: 'QA Lead', department: 'QA' })).toBe(true);
    expect(isTechnicalAgent('DevOps Bot', { department: 'Infra' })).toBe(true);
    expect(isTechnicalAgent('Custom Agent', { allowed_tools: ['sandbox', 'terminal'] })).toBe(true);
  });

  it('Chat.tsx implements role-gated Sandbox and streamlined voice call', () => {
    const chatContent = fs.readFileSync(
      path.resolve(__dirname, '../src/components/Chat.tsx'),
      'utf8'
    );

    // Gated by isTechnicalAgent
    expect(chatContent).toContain('isTechnicalAgent');

    // Voice call moved to input bar or options menu
    expect(chatContent).toContain('chat-voice-call-btn');

    // More options menu for secondary actions
    expect(chatContent).toContain('chat-more-options-btn');
  });

  it('SkillsManager.tsx integrates Continuous Learning skills modal', () => {
    const skillsContent = fs.readFileSync(
      path.resolve(__dirname, '../src/components/SkillsManager.tsx'),
      'utf8'
    );

    expect(skillsContent).toContain('LearningSkillsModal');
  });
});

