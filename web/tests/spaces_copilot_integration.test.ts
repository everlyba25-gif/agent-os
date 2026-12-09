import { describe, it, expect } from 'vitest';
import fs from 'fs';
import path from 'path';

describe('Living Spaces AI Copilot & FloatingAiToolbar Verification', () => {
  const workspacePath = path.resolve(__dirname, '../src/components/spaces/SpaceWorkspace.tsx');
  const editorPath = path.resolve(__dirname, '../src/components/spaces/editor/SpacePageEditor.tsx');
  const toolbarPath = path.resolve(__dirname, '../src/components/spaces/editor/FloatingAiToolbar.tsx');

  it('imports and integrates FloatingAiToolbar in SpacePageEditor', () => {
    const editorContent = fs.readFileSync(editorPath, 'utf8');
    expect(editorContent).toContain('FloatingAiToolbar');
    expect(editorContent).toContain('handleApplySelectionReplacement');
  });

  it('SpacePageEditor provides dedicated Copilot toggle header button', () => {
    const editorContent = fs.readFileSync(editorPath, 'utf8');
    expect(editorContent).toContain('onToggleCopilot');
    expect(editorContent).toContain('isCopilotOpen');
    expect(editorContent).toContain('Copilot');
  });

  it('SpaceWorkspace mounts SpaceCopilotPane side-by-side with SpacePageEditor', () => {
    const workspaceContent = fs.readFileSync(workspacePath, 'utf8');
    expect(workspaceContent).toContain('import SpaceCopilotPane');
    expect(workspaceContent).toContain('isCopilotOpen');
    expect(workspaceContent).toContain('<SpaceCopilotPane');
    expect(workspaceContent).toContain('onApplyContent');
    expect(workspaceContent).toContain('onAppendContent');
  });

  it('FloatingAiToolbar does not duplicate the Copilot drawer but forwards inquiries via onOpenCopilot', () => {
    const toolbarContent = fs.readFileSync(toolbarPath, 'utf8');
    expect(toolbarContent).not.toContain('isCopilotOpen');
    expect(toolbarContent).not.toContain('setIsCopilotOpen');
    expect(toolbarContent).not.toContain('Space Copilot');
    expect(toolbarContent).toContain('onOpenCopilot');
  });

  it('FloatingAiToolbar provides Notion AI-style quick action pills and custom prompt input', () => {
    const toolbarContent = fs.readFileSync(toolbarPath, 'utf8');
    expect(toolbarContent).toContain("handleInlineAction('improve')");
    expect(toolbarContent).toContain("handleInlineAction('summarize')");
    expect(toolbarContent).toContain("handleInlineAction('table')");
    expect(toolbarContent).toContain("handleInlineAction('mermaid')");
    expect(toolbarContent).toContain("handleInlineAction('translate')");
    expect(toolbarContent).toContain('handleCustomSubmit');
    expect(toolbarContent).toContain('customPrompt');
  });

  it('FloatingAiToolbar provides diff preview controls and selection replacement callback', () => {
    const toolbarContent = fs.readFileSync(toolbarPath, 'utf8');
    expect(toolbarContent).toContain('transformPreview');
    expect(toolbarContent).toContain('handleApplyReplacement');
    expect(toolbarContent).toContain('onApplySelectionReplacement');
  });
});
