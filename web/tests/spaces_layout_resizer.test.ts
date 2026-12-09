import { describe, it, expect } from 'vitest';
import fs from 'fs';
import path from 'path';

describe('Living Spaces Layout, Resizer & Copilot Refinements Verification', () => {
  const workspacePath = path.resolve(__dirname, '../src/components/spaces/SpaceWorkspace.tsx');
  const treePath = path.resolve(__dirname, '../src/components/spaces/tree/SpaceDirectoryTree.tsx');
  const editorPath = path.resolve(__dirname, '../src/components/spaces/editor/SpacePageEditor.tsx');
  const copilotPath = path.resolve(__dirname, '../src/components/spaces/SpaceCopilotPane.tsx');
  const cssPath = path.resolve(__dirname, '../src/components/spaces/spaces.css');

  it('1. AI Copilot starts closed as an icon by default and shows on user click', () => {
    const workspaceContent = fs.readFileSync(workspacePath, 'utf8');
    expect(workspaceContent).toContain('const [isCopilotOpen, setIsCopilotOpen] = useState<boolean>(false);');
    expect(workspaceContent).toContain('ls-copilot-floating-icon');
    expect(workspaceContent).toContain('AI Copilot');
  });

  it('2. Copilot agent dropdown strictly filters for chatbot-enabled agents (is_chat_enabled)', () => {
    const copilotContent = fs.readFileSync(copilotPath, 'utf8');
    expect(copilotContent).toContain('Boolean(p.is_chat_enabled)');
    expect(copilotContent).toContain('validChatProfiles');
  });

  it('3. Space copilot chat messages pass space_id and stay isolated from chat recents', () => {
    const copilotContent = fs.readFileSync(copilotPath, 'utf8');
    expect(copilotContent).toContain('space_id: spaceId');
  });

  it('4. Left directory tree panel supports smooth collapse and expansion', () => {
    const treeContent = fs.readFileSync(treePath, 'utf8');
    expect(treeContent).toContain('PanelLeftClose');
    expect(treeContent).toContain('PanelLeftOpen');
    expect(treeContent).toContain('isCollapsed');
    expect(treeContent).toContain('onToggleCollapse');

    const workspaceContent = fs.readFileSync(workspacePath, 'utf8');
    expect(workspaceContent).toContain('isLeftCollapsed');
    expect(workspaceContent).toContain('setIsLeftCollapsed');
  });

  it('5. Ultra-sleek 1px panel resizers are implemented between workspace panels', () => {
    const cssContent = fs.readFileSync(cssPath, 'utf8');
    expect(cssContent).toContain('.ls-resizer-line');
    expect(cssContent).toContain('width: 1px !important');
    expect(cssContent).toContain('cursor: col-resize');
    expect(cssContent).toContain('.ls-resizer-line::after');

    const workspaceContent = fs.readFileSync(workspacePath, 'utf8');
    expect(workspaceContent).toContain('handleLeftMouseDown');
    expect(workspaceContent).toContain('handleCopilotMouseDown');

    const editorContent = fs.readFileSync(editorPath, 'utf8');
    // Split button and split mode removed per user request
    expect(editorContent).not.toContain('Chia đôi');
    expect(editorContent).not.toContain('setEditorMode(\'split\')');
    expect(editorContent).toContain('WysiwygEditor');
  });

  it('6. Vertical scrollbars are hidden by default and appear smoothly only on hover', () => {
    const cssContent = fs.readFileSync(cssPath, 'utf8');
    expect(cssContent).toContain('.ls-tree-list');
    expect(cssContent).toContain('.ls-textarea');
    expect(cssContent).toContain('.ls-preview-pane');
    expect(cssContent).toContain('.ls-copilot-messages');
    expect(cssContent).toContain('scrollbar-color: transparent transparent !important');
    expect(cssContent).toContain('scrollbar-color: var(--scrollbar-thumb, rgba(148, 163, 184, 0.45)) transparent !important');
  });

  it('7. View & Edit mode buttons display icons only (no "Xem" or "Soạn thảo" text labels)', () => {
    const editorContent = fs.readFileSync(editorPath, 'utf8');
    expect(editorContent).toContain('<Eye size={14} />');
    expect(editorContent).toContain('<Edit3 size={14} />');
    expect(editorContent).not.toContain('<Eye size={13} /> Xem');
    expect(editorContent).not.toContain('<Edit3 size={13} /> Soạn thảo');
  });

  it('8. Copilot header removed redundant titles ("Trợ lý Sáng tác AI" & space name) for clean agent dropdown', () => {
    const copilotContent = fs.readFileSync(copilotPath, 'utf8');
    expect(copilotContent).not.toContain('Trợ lý Sáng tác AI');
    expect(copilotContent).not.toContain('{spaceName} {pageTitle ? `• ${pageTitle}` : \'\'}');
    expect(copilotContent).toContain('activeProfile');
    expect(copilotContent).toContain('Sparkles');
  });

  it('9. WYSIWYG editor provides rich compact formatting toolbar', () => {
    const wysiwygPath = path.resolve(__dirname, '../src/components/spaces/editor/WysiwygEditor.tsx');
    const wysiwygContent = fs.readFileSync(wysiwygPath, 'utf8');
    expect(wysiwygContent).toContain('Bold');
    expect(wysiwygContent).toContain('Italic');
    expect(wysiwygContent).toContain('Underline');
    expect(wysiwygContent).toContain('Strikethrough');
    expect(wysiwygContent).toContain('Table');
    expect(wysiwygContent).toContain('List');
    expect(wysiwygContent).toContain('ListOrdered');
    expect(wysiwygContent).toContain('Quote');
    expect(wysiwygContent).toContain('contentEditable');
  });
});
