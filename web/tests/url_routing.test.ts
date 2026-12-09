import { describe, it, expect, beforeEach } from 'vitest';
import fs from 'fs';
import path from 'path';
import { parseLocationRoute, constructUrl } from '../src/app/page';

describe('URL Routing & Deep Linking', () => {
  beforeEach(() => {
    // Reset window.location mock before each test
    (globalThis as any).window = {
      location: new URL('http://localhost:3000/')
    };
  });

  describe('parseLocationRoute', () => {
    it('parses root / as console tab', () => {
      window.location = new URL('http://localhost:3000/') as any;
      const route = parseLocationRoute();
      expect(route).toBeDefined();
      expect(route?.tab).toBe('console');
      expect(route?.sessionId).toBeUndefined();
    });

    it('parses /chat/session_abc?agent=Book-Writer correctly', () => {
      window.location = new URL('http://localhost:3000/chat/session_abc?agent=Book-Writer') as any;
      const route = parseLocationRoute();
      expect(route).toBeDefined();
      expect(route?.tab).toBe('console');
      expect(route?.sessionId).toBe('session_abc');
      expect(route?.agent).toBe('Book-Writer');
    });

    it('parses /chat?agent=Default correctly', () => {
      window.location = new URL('http://localhost:3000/chat?agent=Default') as any;
      const route = parseLocationRoute();
      expect(route?.tab).toBe('console');
      expect(route?.agent).toBe('Default');
    });

    it('parses /teams/software_crew/goal_3acfa338 correctly', () => {
      window.location = new URL('http://localhost:3000/teams/software_crew/goal_3acfa338') as any;
      const route = parseLocationRoute();
      expect(route?.tab).toBe('warroom');
      expect(route?.crewId).toBe('software_crew');
      expect(route?.goalId).toBe('goal_3acfa338');
    });

    it('parses /teams/marketing_crew correctly', () => {
      window.location = new URL('http://localhost:3000/teams/marketing_crew') as any;
      const route = parseLocationRoute();
      expect(route?.tab).toBe('warroom');
      expect(route?.crewId).toBe('marketing_crew');
    });

    it('parses /workflows/flow_123 correctly', () => {
      window.location = new URL('http://localhost:3000/workflows/flow_123') as any;
      const route = parseLocationRoute();
      expect(route?.tab).toBe('workflows');
      expect(route?.workflowId).toBe('flow_123');
    });

    it('parses /spaces/workspace_1/doc_99 correctly', () => {
      window.location = new URL('http://localhost:3000/spaces/workspace_1/doc_99') as any;
      const route = parseLocationRoute();
      expect(route?.tab).toBe('spaces');
      expect(route?.spaceId).toBe('workspace_1');
      expect(route?.pageId).toBe('doc_99');
    });

    it('parses /documents correctly', () => {
      window.location = new URL('http://localhost:3000/documents') as any;
      const route = parseLocationRoute();
      expect(route?.tab).toBe('documents');
    });
  });

  describe('constructUrl', () => {
    it('constructs /chat/:sessionId?agent=...', () => {
      const url = constructUrl('console', 'session_123', 'Book-Writer');
      expect(url).toBe('/chat/session_123?agent=Book-Writer');
    });

    it('constructs /chat?agent=Default when session is empty', () => {
      const url = constructUrl('console', '', 'Default');
      expect(url).toBe('/chat?agent=Default');
    });

    it('constructs /teams/:crewId/:goalId', () => {
      const url = constructUrl('warroom', '', 'Book-Writer', {
        crewId: 'software_crew',
        goalId: 'goal_abc'
      });
      expect(url).toBe('/teams/software_crew/goal_abc?agent=Book-Writer');
    });

    it('constructs /workflows', () => {
      const url = constructUrl('workflows');
      expect(url).toBe('/workflows');
    });

    it('constructs /spaces/:spaceId/:pageId', () => {
      const url = constructUrl('spaces', '', '', {
        spaceId: 'sp1',
        pageId: 'pg1'
      });
      expect(url).toBe('/spaces/sp1/pg1');
    });
  });

  describe('next.config.ts rewrites', () => {
    it('defines rewrites mapping deep links to root /', () => {
      const configPath = path.resolve(__dirname, '../next.config.ts');
      const content = fs.readFileSync(configPath, 'utf8');
      expect(content).toContain("source: '/chat'");
      expect(content).toContain("source: '/chat/:path*'");
      expect(content).toContain("source: '/teams'");
      expect(content).toContain("source: '/teams/:path*'");
      expect(content).toContain("source: '/workflows'");
      expect(content).toContain("source: '/workflows/:path*'");
      expect(content).toContain("source: '/spaces'");
      expect(content).toContain("source: '/spaces/:path*'");
      expect(content).toContain("source: '/documents'");
      expect(content).toContain("source: '/documents/:path*'");
    });
  });

  describe('page.tsx & ChatMessageItem.tsx integrations', () => {
    it('has popstate event listener and window.history sync in page.tsx', () => {
      const pagePath = path.resolve(__dirname, '../src/app/page.tsx');
      const content = fs.readFileSync(pagePath, 'utf8');
      expect(content).toContain("window.addEventListener('popstate', handlePopState)");
      expect(content).toContain('window.history.pushState(null, \'\', targetUrl)');
      expect(content).toContain('window.history.replaceState(null, \'\', targetUrl)');
      expect(content).toContain('parseLocationRoute()');
    });

    it('handles /teams/ links in ChatMessageItem.tsx cleanly without opening warroom', () => {
      const itemPath = path.resolve(__dirname, '../src/components/chat/ChatMessageItem.tsx');
      const content = fs.readFileSync(itemPath, 'utf8');
      expect(content).toContain("href.includes('/teams/')");
      // As requested by user, do not dispatch open-warroom from Chatbot
      expect(content).not.toContain('<span>Mở Team Workspace</span>');
    });
  });
});
