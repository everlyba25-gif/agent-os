/**
 * Pure helpers and shared types for the Chat component.
 * Extracted from Chat.tsx to keep the component focused on rendering/interaction.
 */

export interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
}

export interface ParsedContent {
  thinking: string;
  response: string;
}

export interface ChatSession {
  session_id: string;
  title: string;
  timestamp: string;
  space_id?: string | null;
  is_pinned?: boolean;
}

export interface ChatProps {
  sessionId: string;
  setSessionId?: (sid: string) => void;
  sessions?: ChatSession[];
  loadSessions?: () => Promise<void>;
  handleNewChat?: () => void;
  activeProfileName?: string;
  onActivateProfile?: (name: string) => void;
  onManageProfiles?: () => void;
  onOpenManageProfiles?: () => void;
  isSidebarCollapsed?: boolean;
  onOpenWarRoom?: (goalId: string) => void;
}

export const parseThinkingContent = (content: string): ParsedContent => {
  if (!content) return { thinking: '', response: '' };

  const thinkStartTag = '<think>';
  const thinkEndTag = '</think>';

  const endIndex = content.indexOf(thinkEndTag);
  const startIndex = content.indexOf(thinkStartTag);

  if (endIndex !== -1) {
    const actualStart = startIndex !== -1 ? startIndex + thinkStartTag.length : 0;
    const thinking = content.substring(actualStart, endIndex).trim();
    const response = (
      content.substring(0, startIndex !== -1 ? startIndex : 0) +
      content.substring(endIndex + thinkEndTag.length)
    ).trim();
    return { thinking, response };
  }

  if (startIndex !== -1) {
    const thinking = content.substring(startIndex + thinkStartTag.length);
    const response = content.substring(0, startIndex).trim();
    return { thinking, response };
  }

  return { thinking: '', response: content };
};

export const preprocessMarkdown = (text: string): string => {
  if (!text) return '';

  const codeBlocks: string[] = [];
  const mathBlocks: string[] = [];
  const inlineMathBlocks: string[] = [];

  let processed = text;

  // 1. Mask code blocks: ```any```
  processed = processed.replace(/```[\s\S]*?```/g, (match) => {
    codeBlocks.push(match);
    return `__CODE_BLOCK_PLACEHOLDER_${codeBlocks.length - 1}__`;
  });

  // 2. Mask block math: $$any$$
  processed = processed.replace(/\$\$[\s\S]*?\$\$/g, (match) => {
    mathBlocks.push(match);
    return `__MATH_BLOCK_PLACEHOLDER_${mathBlocks.length - 1}__`;
  });

  // 3. Mask inline math: $any$
  processed = processed.replace(/\$[^\$\n]+?\$/g, (match) => {
    inlineMathBlocks.push(match);
    return `__INLINE_MATH_PLACEHOLDER_${inlineMathBlocks.length - 1}__`;
  });

  // 4. Do the cleaning replacements on the text
  processed = processed.replace(/<br\s*\/?>/gi, '\n');

  // Convert RAG citation tags 【chunk:xyz.md】 or [chunk:xyz.md] into sequential number links [1](#cite-chunk-xyz.md)
  let citationCounter = 0;
  const chunkMap = new Map<string, number>();

  const formatBadge = (chunkId: string) => {
    let num = chunkMap.get(chunkId);
    if (!num) {
      citationCounter += 1;
      num = citationCounter;
      chunkMap.set(chunkId, num);
    }
    return ` [${num}](#cite-chunk-${encodeURIComponent(chunkId)})`;
  };

  // 1. Convert standard [chunk:xyz] and 【chunk:xyz】
  processed = processed.replace(/(?:【|\[)(?:chunk|doc):\s*([^\s\]】]+)(?:】|\])/gi, (_, chunkId) => {
    return formatBadge(chunkId);
  });

  // 2. Convert code-wrapped chunk IDs: `doc_96_chunk_1` or `xyz_chunk_12.md`
  processed = processed.replace(/`((?:doc_\d+_chunk_\d+|[a-zA-Z0-9_\-]+_chunk_\d+|\d+)(?:\.md)?)`/gi, (_, chunkId) => {
    return formatBadge(chunkId);
  });

  // 3. Clean up technical jargon "chunk" before citation badges so users see natural phrasing
  processed = processed.replace(/(?:\btrong\s+)?(?:\bcác\s+)?\bchunk[s]?\s*(?=\[\d+\])/gi, 'trong tài liệu ');
  processed = processed.replace(/(?:\btại\s+|\bở\s+)?\bchunk[s]?\s*(?=\[\d+\])/gi, 'tại tài liệu ');
  processed = processed.replace(/\b(?:các\s+)?chunk[s]?\s*:/gi, 'Tài liệu:');


  // Insert newlines before inline headings, bullet points, and numbered lists if they lack one
  processed = processed.replace(/\s+(#{1,6})\s+/g, '\n\n$1 ');
  processed = processed.replace(/\s+\*\s+/g, '\n* ');
  processed = processed.replace(/\s+-\s+/g, '\n- ');
  processed = processed.replace(/\s+(\d+\.)\s+/g, '\n$1 ');


  // Add line breaks '  ' to each line
  processed = processed
    .split('\n')
    .map((line) => {
      if (!line.trim()) return '';
      // Don't append double space if the line consists only of a block placeholder
      if (line.includes('__MATH_BLOCK_PLACEHOLDER_') || line.includes('__CODE_BLOCK_PLACEHOLDER_')) {
        return line;
      }
      return line.endsWith('  ') ? line : line + '  ';
    })
    .join('\n');

  // 5. Restore inline math blocks
  processed = processed.replace(/__INLINE_MATH_PLACEHOLDER_(\d+)__/g, (_, index) => {
    return inlineMathBlocks[parseInt(index, 10)];
  });

  // 6. Restore math blocks
  processed = processed.replace(/__MATH_BLOCK_PLACEHOLDER_(\d+)__/g, (_, index) => {
    return mathBlocks[parseInt(index, 10)];
  });

  // 7. Restore code blocks
  processed = processed.replace(/__CODE_BLOCK_PLACEHOLDER_(\d+)__/g, (_, index) => {
    return codeBlocks[parseInt(index, 10)];
  });

  return processed;
};

export const generateSessionId = (): string => {
  return 'session_' + Math.random().toString(36).substring(2, 9);
};
