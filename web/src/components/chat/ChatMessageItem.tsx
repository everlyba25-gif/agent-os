'use client';

import React, { useState, useMemo } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkMath from 'remark-math';
import remarkGfm from 'remark-gfm';
import rehypeKatex from 'rehype-katex';
import 'katex/dist/katex.min.css';
import { Copy, Check, RotateCcw, Trash2, ChevronDown, ChevronRight, BookmarkPlus, FolderPlus, ExternalLink } from 'lucide-react';
import { VisualChartRenderer } from './VisualChartRenderer';
import { PageReviewCard } from './PageReviewCard';
import TeamTaskReceiptCard from './TeamTaskReceiptCard';
import { parseThinkingContent, preprocessMarkdown } from '../../lib/chat-utils';

export interface ChatMessageData {
  id?: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  thinking?: string;
  sources?: any[];
  timestamp?: string;
  receipt?: any;
  team_delegation_receipt?: any;
}

export interface ChatMessageItemProps {
  message: ChatMessageData;
  index?: number;
  isLoading?: boolean;
  onCopy?: (text: string) => void;
  onRegenerate?: (index: number) => void;
  onDelete?: (id: string) => void;
  onOpenChunkPreview?: (chunkId: string) => void;
  onOpenFilePreview?: (path: string) => void;
  onSaveToSmartNotes?: (text: string) => void;
  onSaveToSpace?: (content: string) => void;
  onOpenWarRoom?: (goalId: string) => void;
}

const FILE_EXT_PATTERN = '(?:ya?ml|sh|json|md|txt|py|env|conf|sql|tsx?|jsx?|html?|svg|css|example|patch|diff|toml|ini)';
const FILE_EXT_REGEX = new RegExp(`\\.(${FILE_EXT_PATTERN})$`, 'i');
const FILE_IN_TEXT_REGEX = new RegExp(`([a-zA-Z0-9_\\-\\.]+\\.${FILE_EXT_PATTERN})\\b`, 'i');

interface CodeBlockProps {
  language: string;
  code: string;
  onOpenFilePreview?: (path: string) => void;
}

const CodeBlock = React.memo(function CodeBlock({ language, code, onOpenFilePreview }: CodeBlockProps) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(code);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (err) {
      console.error('Failed to copy code:', err);
    }
  };

  // Determine if code represents a file directory tree or file list
  const isTreeOrFileList = useMemo(() => {
    const hasTreeSymbols = /[├──└──│]/.test(code);
    const hasFileLines = code.split('\n').filter(l => FILE_IN_TEXT_REGEX.test(l)).length >= 2;
    return hasTreeSymbols || hasFileLines;
  }, [code]);

  const renderedContent = useMemo(() => {
    if (!onOpenFilePreview || !isTreeOrFileList) {
      return <code>{code}</code>;
    }

    const lines = code.split('\n');
    let dirStack: string[] = [];

    return (
      <code>
        {lines.map((line, lineIdx) => {
          // Check for tree symbols: ├──, └──, │
          const treeMatch = line.match(/^([│\s]*[├└]──\s*|[│\s]{2,}\s*)/);
          let prefix = '';
          let rest = line;
          let depth = 0;

          if (treeMatch) {
            prefix = treeMatch[0];
            rest = line.substring(prefix.length);
            const countPipes = (prefix.match(/│/g) || []).length;
            const countBranches = (prefix.match(/[├└]──/g) || []).length;
            depth = countPipes + countBranches;
          } else if (line.trim().endsWith('/') && !line.trim().startsWith('#')) {
            // Root dir e.g. monitoring/
            const rootDir = line.trim().replace(/\/$/, '');
            dirStack = [rootDir];
            return (
              <React.Fragment key={lineIdx}>
                <span style={{ fontWeight: 700, color: 'var(--text-primary, #0f172a)' }}>{line}</span>
                {lineIdx < lines.length - 1 ? '\n' : ''}
              </React.Fragment>
            );
          }

          // Check if rest is a directory line (e.g. prometheus/ or rules/)
          const dirMatch = rest.match(/^([a-zA-Z0-9_\-\.]+)\/\s*(#.*)?$/);
          if (dirMatch) {
            const dirName = dirMatch[1];
            const comment = dirMatch[2] || '';
            dirStack = dirStack.slice(0, Math.max(0, depth));
            dirStack.push(dirName);
            return (
              <React.Fragment key={lineIdx}>
                <span>{prefix}</span>
                <span style={{ fontWeight: 600, color: '#0369a1' }}>{dirName}/</span>
                {comment && <span style={{ color: '#64748b', fontStyle: 'italic' }}> {comment}</span>}
                {lineIdx < lines.length - 1 ? '\n' : ''}
              </React.Fragment>
            );
          }

          // Check if rest contains a file name
          const fileMatch = rest.match(FILE_IN_TEXT_REGEX);
          if (fileMatch && fileMatch.index !== undefined) {
            const fileName = fileMatch[1];
            const beforeFile = rest.substring(0, fileMatch.index);
            const afterFile = rest.substring(fileMatch.index + fileName.length);

            // Compute full relative path using dirStack
            const curDirs = dirStack.slice(0, Math.max(0, depth));
            const fullPath = curDirs.length > 0 ? `${curDirs.join('/')}/${fileName}` : fileName;

            return (
              <React.Fragment key={lineIdx}>
                <span>{prefix}{beforeFile}</span>
                <span
                  onClick={(e) => {
                    e.preventDefault();
                    e.stopPropagation();
                    onOpenFilePreview(fullPath);
                  }}
                  title={`Nhấp để mở tệp ${fullPath} trên Living Canvas`}
                  style={{
                    color: 'var(--accent-color, #0969da)',
                    textDecoration: 'underline',
                    cursor: 'pointer',
                    fontWeight: 600,
                    background: 'rgba(9, 105, 218, 0.08)',
                    padding: '1px 5px',
                    borderRadius: '4px',
                    transition: 'all 0.15s ease'
                  }}
                  onMouseEnter={(e) => {
                    e.currentTarget.style.background = 'rgba(9, 105, 218, 0.2)';
                  }}
                  onMouseLeave={(e) => {
                    e.currentTarget.style.background = 'rgba(9, 105, 218, 0.08)';
                  }}
                >
                  📄 {fileName}
                </span>
                {afterFile.includes('#') ? (
                  <>
                    <span>{afterFile.substring(0, afterFile.indexOf('#'))}</span>
                    <span style={{ color: '#64748b', fontStyle: 'italic' }}>
                      {afterFile.substring(afterFile.indexOf('#'))}
                    </span>
                  </>
                ) : (
                  <span>{afterFile}</span>
                )}
                {lineIdx < lines.length - 1 ? '\n' : ''}
              </React.Fragment>
            );
          }

          return (
            <React.Fragment key={lineIdx}>
              <span>{line}</span>
              {lineIdx < lines.length - 1 ? '\n' : ''}
            </React.Fragment>
          );
        })}
      </code>
    );
  }, [code, isTreeOrFileList, onOpenFilePreview]);

  return (
    <div style={{
      margin: '10px 0',
      borderRadius: '6px',
      overflow: 'hidden',
      border: '1px solid var(--border-color, #d0d7de)',
      background: 'var(--panel-bg, #f6f8fa)'
    }}>
      <div style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: '6px 12px',
        background: 'rgba(0, 0, 0, 0.03)',
        borderBottom: '1px solid var(--border-color, #d0d7de)',
        fontSize: '0.75rem',
        color: 'var(--text-secondary, #57606a)',
        fontWeight: 600
      }}>
        <span>{language || 'text'}</span>
        <button
          onClick={handleCopy}
          style={{
            background: 'transparent',
            border: 'none',
            color: copied ? '#2da44e' : 'var(--text-secondary, #57606a)',
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
            gap: '4px',
            fontSize: '0.75rem',
            padding: '2px 6px',
            borderRadius: '4px'
          }}
          title="Sao chép mã"
        >
          {copied ? <Check size={13} /> : <Copy size={13} />}
          {copied ? 'Đã chép' : 'Sao chép'}
        </button>
      </div>
      <pre style={{
        margin: 0,
        padding: '12px',
        overflowX: 'auto',
        fontSize: '0.86rem',
        lineHeight: 1.5,
        fontFamily: 'ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace'
      }}>
        {renderedContent}
      </pre>
    </div>
  );
});

function ChatMessageItemComponent({
  message,
  index = 0,
  isLoading = false,
  onCopy,
  onRegenerate,
  onDelete,
  onOpenChunkPreview,
  onOpenFilePreview,
  onSaveToSmartNotes,
  onSaveToSpace,
  onOpenWarRoom,
}: ChatMessageItemProps) {
  const [copied, setCopied] = useState(false);
  const [thinkingOpen, setThinkingOpen] = useState(false);

  // Extract thinking and clean response
  const { extractedThinking, cleanResponse } = useMemo(() => {
    if (message.thinking) {
      return { extractedThinking: message.thinking, cleanResponse: message.content || '' };
    }
    const parsed = parseThinkingContent(message.content || '');
    return { extractedThinking: parsed.thinking, cleanResponse: parsed.response };
  }, [message.content, message.thinking]);

  const processedContent = useMemo(() => {
    return preprocessMarkdown(cleanResponse);
  }, [cleanResponse]);

  // Check for direct delegation receipt payload
  const directReceipt = useMemo(() => {
    if (message.team_delegation_receipt) return message.team_delegation_receipt;
    if (message.receipt && (message.receipt.action === 'TEAM_DELEGATION' || message.receipt.goal_id)) return message.receipt;
    if (!cleanResponse) return null;
    const trimmed = cleanResponse.trim();
    if (trimmed.startsWith('{') && trimmed.endsWith('}') && (trimmed.includes('TEAM_DELEGATION') || trimmed.includes('"goal_id"'))) {
      try {
        const parsed = JSON.parse(trimmed);
        if (parsed.action === 'TEAM_DELEGATION' || (parsed.goal_id && parsed.crew_id)) {
          return parsed;
        }
      } catch (_) {}
    }
    return null;
  }, [message.team_delegation_receipt, message.receipt, cleanResponse]);

  // Check for embedded delegation receipt (when not formatted as a markdown code block)
  const embeddedReceipt = useMemo(() => {
    if (directReceipt) return null;
    if (!cleanResponse || !cleanResponse.includes('TEAM_DELEGATION')) return null;
    if (cleanResponse.includes('```')) return null;

    try {
      const match = cleanResponse.match(/\{[\s\S]*?"action"\s*:\s*"TEAM_DELEGATION"[\s\S]*?\}/);
      if (match) {
        const parsed = JSON.parse(match[0]);
        if (parsed.goal_id && parsed.crew_id) {
          const before = cleanResponse.substring(0, match.index).trim();
          const after = cleanResponse.substring((match.index || 0) + match[0].length).trim();
          return { receipt: parsed, before, after };
        }
      }
    } catch (_) {}
    return null;
  }, [directReceipt, cleanResponse]);

  const handleCopyText = async () => {
    const textToCopy = cleanResponse || message.content;
    if (onCopy) {
      onCopy(textToCopy);
    } else {
      try {
        await navigator.clipboard.writeText(textToCopy);
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
      } catch (err) {
        console.error('Failed to copy message:', err);
      }
    }
  };

  const isUser = message.role === 'user';

  return (
    <div
      className={`chat-message-item ${message.role}`}
      style={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: isUser ? 'flex-end' : 'flex-start',
        width: '100%',
        marginBottom: '16px',
        position: 'relative',
        minWidth: 0
      }}
    >
      {/* Thinking accordion for Assistant */}
      {!isUser && extractedThinking && (
        <div style={{
          width: '100%',
          maxWidth: '100%',
          marginBottom: '8px',
          borderRadius: '8px',
          border: '1px solid var(--border-color, #d0d7de)',
          borderLeft: '3px solid var(--accent-color, #0969da)',
          background: 'var(--panel-bg, #f6f8fa)',
          overflow: 'hidden'
        }}>
          <button
            onClick={() => setThinkingOpen(!thinkingOpen)}
            style={{
              width: '100%',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              padding: '8px 12px',
              background: 'transparent',
              border: 'none',
              cursor: 'pointer',
              fontSize: '0.82rem',
              color: 'var(--accent-color, #0969da)',
              fontWeight: 600,
              textAlign: 'left'
            }}
          >
            <span style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
              🧠 Xem quá trình suy nghĩ của AI
            </span>
            {thinkingOpen ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
          </button>
          {thinkingOpen && (
            <div style={{
              padding: '10px 14px',
              borderTop: '1px solid var(--border-color, #d0d7de)',
              fontSize: '0.82rem',
              color: 'var(--text-secondary, #57606a)',
              lineHeight: 1.6,
              whiteSpace: 'pre-wrap',
              maxHeight: '300px',
              overflowY: 'auto'
            }}>
              {extractedThinking}
            </div>
          )}
        </div>
      )}

      {/* Main message bubble */}
      {(cleanResponse.trim() !== '' || isUser || directReceipt || embeddedReceipt) && (
        <div
          style={{
            maxWidth: isUser ? '85%' : '100%',
            width: isUser ? 'fit-content' : '100%',
            padding: isUser ? '10px 18px' : '20px 28px',
            borderRadius: isUser ? '18px 4px 18px 18px' : '10px',
            background: isUser ? 'rgba(9, 105, 218, 0.1)' : 'var(--panel-bg, #f6f8fa)',
            border: `1px solid ${isUser ? 'var(--accent-color, #0969da)' : 'var(--border-color, #d0d7de)'}`,
            color: 'var(--text-primary, #24292f)',
            fontSize: '0.92rem',
            lineHeight: 1.65,
            wordBreak: 'break-word',
            overflowWrap: 'break-word',
            boxSizing: 'border-box',
            minWidth: 0,
            boxShadow: isUser ? 'none' : '0 1px 2px rgba(0,0,0,0.03)'
          }}
        >
          {isUser ? (
            <div style={{ whiteSpace: 'pre-wrap', lineHeight: 1.65 }}>
              {message.content}
            </div>
          ) : directReceipt ? (
            <div>
              {directReceipt.message && (
                <div style={{ marginBottom: '8px', lineHeight: 1.5 }}>
                  {directReceipt.message}
                </div>
              )}
              <TeamTaskReceiptCard receipt={directReceipt} onOpenWarRoom={onOpenWarRoom} />
            </div>
          ) : embeddedReceipt ? (
            <div>
              {embeddedReceipt.before && (
                <ReactMarkdown
                  remarkPlugins={[remarkMath, remarkGfm]}
                  rehypePlugins={[rehypeKatex]}
                >
                  {preprocessMarkdown(embeddedReceipt.before)}
                </ReactMarkdown>
              )}
              <TeamTaskReceiptCard receipt={embeddedReceipt.receipt} onOpenWarRoom={onOpenWarRoom} />
              {embeddedReceipt.after && (
                <ReactMarkdown
                  remarkPlugins={[remarkMath, remarkGfm]}
                  rehypePlugins={[rehypeKatex]}
                >
                  {preprocessMarkdown(embeddedReceipt.after)}
                </ReactMarkdown>
              )}
            </div>
          ) : (
            <ReactMarkdown
              remarkPlugins={[remarkMath, remarkGfm]}
              rehypePlugins={[rehypeKatex]}
              components={{
                // Prevent pre from forcing monospace and white-space: pre on custom components
                pre({ node, children, ...props }: any) {
                  return <div style={{ margin: '10px 0', width: '100%', maxWidth: '100%' }}>{children}</div>;
                },
                // Custom Code & Visual Chart Handler
                code({ node, className, children, ...props }: any) {
                const match = /language-([\w:-]+)/.exec(className || '');
                const lang = match ? match[1].toLowerCase() : '';
                const codeString = String(children || '').replace(/\n$/, '');

                // Team Task Delegation Receipt Interception
                if (
                  ['team-receipt', 'team_receipt', 'team-delegation', 'team_delegation', 'json'].includes(lang) ||
                  codeString.includes('TEAM_DELEGATION') ||
                  codeString.includes('warroom_url')
                ) {
                  try {
                    const parsedData = JSON.parse(codeString);
                    if (parsedData.action === 'TEAM_DELEGATION' || (parsedData.goal_id && parsedData.crew_id)) {
                      return <TeamTaskReceiptCard receipt={parsedData} onOpenWarRoom={onOpenWarRoom} />;
                    }
                  } catch (_) {}
                }

                // Living Spaces Page Review Interception
                if (lang === 'page-review' || lang === 'page_review') {
                  try {
                    const parsedData = JSON.parse(codeString);
                    return <PageReviewCard reviewData={parsedData} />;
                  } catch (e) {
                    console.warn('Failed to parse page-review JSON payload:', e);
                    return <CodeBlock language="json" code={codeString} />;
                  }
                }

                // Visual Chart / Mermaid Interception
                if (['mermaid', 'chart', 'json:chart', 'recharts'].includes(lang)) {
                  return <VisualChartRenderer language={lang} code={codeString} />;
                }

                const isInline = !match && !String(children).includes('\n');
                if (isInline) {
                  const codeText = String(children || '').trim();

                  const isFilePath =
                    !codeText.includes(' ') &&
                    (codeText.startsWith('temp/') ||
                      codeText.includes('/chapter') ||
                      FILE_EXT_REGEX.test(codeText));

                  if (isFilePath && onOpenFilePreview) {
                    return (
                      <code
                        onClick={(e) => {
                          e.preventDefault();
                          e.stopPropagation();
                          onOpenFilePreview(codeText);
                        }}
                        style={{
                          background: 'rgba(9, 105, 218, 0.12)',
                          color: 'var(--accent-color, #0969da)',
                          padding: '2px 7px',
                          borderRadius: '5px',
                          fontSize: '0.85em',
                          cursor: 'pointer',
                          textDecoration: 'underline',
                          fontWeight: 500,
                          fontFamily: 'ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace',
                          display: 'inline-flex',
                          alignItems: 'center',
                          gap: '4px',
                          transition: 'all 0.15s ease'
                        }}
                        title={`Nhấp để mở tệp ${codeText} trên Living Canvas`}
                        {...props}
                      >
                        <span style={{ fontSize: '0.9em' }}>📄</span>
                        <span>{children}</span>
                      </code>
                    );
                  }

                  return (
                    <code
                      style={{
                        background: 'rgba(0, 0, 0, 0.05)',
                        padding: '2px 5px',
                        borderRadius: '4px',
                        fontSize: '0.85em',
                        fontFamily: 'ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace'
                      }}
                      {...props}
                    >
                      {children}
                    </code>
                  );
                }

                return <CodeBlock language={lang} code={codeString} onOpenFilePreview={onOpenFilePreview} />;
              },

              // Citation and file link handling
              a({ href, children, ...props }) {
                if (href && (href.startsWith('#cite-chunk-') || href.startsWith('#citation-'))) {
                  const chunkId = href.replace('#cite-chunk-', '').replace('#citation-', '');
                  return (
                    <button
                      type="button"
                      onClick={(e) => {
                        e.preventDefault();
                        e.stopPropagation();
                        if (onOpenChunkPreview) {
                          onOpenChunkPreview(chunkId);
                        }
                      }}
                      className="notebooklm-citation-badge"
                      style={{
                        display: 'inline-flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        minWidth: '20px',
                        height: '18px',
                        padding: '0 6px',
                        margin: '0 2px',
                        borderRadius: '10px',
                        background: '#e8f0fe',
                        color: '#1a73e8',
                        fontSize: '0.72rem',
                        fontWeight: 700,
                        cursor: 'pointer',
                        verticalAlign: 'middle',
                        lineHeight: 1,
                        border: '1px solid rgba(26, 115, 232, 0.3)',
                        boxShadow: '0 1px 2px rgba(0,0,0,0.04)',
                        transition: 'all 0.15s ease',
                      }}
                      title={`Xem trích đoạn tài liệu [${children}]`}
                    >
                      {children}
                    </button>
                  );
                }

                if (href && (href.includes('tab=warroom') || href.includes('goal_id=') || href.includes('/teams/'))) {
                  return (
                    <span
                      style={{
                        color: 'var(--text-secondary, #64748b)',
                        fontWeight: 500
                      }}
                      {...props}
                    >
                      {children}
                    </span>
                  );
                }

                const isFileUrl = href && (
                  href.startsWith('file://') ||
                  href.startsWith('temp/') ||
                  href.startsWith('./temp/') ||
                  FILE_EXT_REGEX.test(href) ||
                  /\.(png|jpe?g|gif|svg|webp)$/i.test(href)
                );

                if (isFileUrl && onOpenFilePreview) {
                  return (
                    <span
                      onClick={(e) => {
                        e.preventDefault();
                        e.stopPropagation();
                        onOpenFilePreview(href || '');
                      }}
                      style={{
                        color: 'var(--accent-color, #0969da)',
                        textDecoration: 'underline',
                        cursor: 'pointer',
                        fontWeight: 500
                      }}
                      title={`Xem trước tệp ${href}`}
                    >
                      {children}
                    </span>
                  );
                }

                return (
                  <a
                    href={href}
                    target="_blank"
                    rel="noopener noreferrer"
                    style={{ color: 'var(--accent-color, #0969da)', textDecoration: 'underline' }}
                    {...props}
                  >
                    {children}
                  </a>
                );
              },

              // Responsive images
              img({ src, alt, ...props }) {
                return (
                  <img
                    src={src}
                    alt={alt || 'Hình ảnh'}
                    style={{
                      maxWidth: '100%',
                      maxHeight: '400px',
                      borderRadius: '6px',
                      border: '1px solid var(--border-color, #d0d7de)',
                      margin: '8px 0',
                      objectFit: 'contain'
                    }}
                    {...props}
                  />
                );
              },

              // Styled tables
              table({ children }) {
                return (
                  <div style={{ overflowX: 'auto', margin: '14px 0', width: '100%', maxWidth: '100%', WebkitOverflowScrolling: 'touch', borderRadius: '6px' }}>
                    <table style={{
                      borderCollapse: 'collapse',
                      width: '100%',
                      fontSize: '0.88rem',
                      border: '1px solid var(--border-color, #d0d7de)',
                      minWidth: '100%'
                    }}>
                      {children}
                    </table>
                  </div>
                );
              },
              th({ children }) {
                return (
                  <th style={{
                    background: 'var(--panel-bg, #f6f8fa)',
                    border: '1px solid var(--border-color, #d0d7de)',
                    padding: '10px 16px',
                    fontWeight: 600,
                    textAlign: 'left'
                  }}>
                    {children}
                  </th>
                );
              },
              td({ children }) {
                return (
                  <td style={{
                    border: '1px solid var(--border-color, #d0d7de)',
                    padding: '10px 16px'
                  }}>
                    {children}
                  </td>
                );
              },

              // Clean Lists Alignment
              ol({ children, ...props }: any) {
                return (
                  <ol
                    style={{
                      margin: '10px 0',
                      paddingLeft: '24px',
                      listStylePosition: 'outside'
                    }}
                    {...props}
                  >
                    {children}
                  </ol>
                );
              },
              ul({ children, ...props }: any) {
                return (
                  <ul
                    style={{
                      margin: '10px 0',
                      paddingLeft: '22px',
                      listStylePosition: 'outside'
                    }}
                    {...props}
                  >
                    {children}
                  </ul>
                );
              },
              li({ children, ...props }: any) {
                return (
                  <li
                    style={{
                      margin: '4px 0',
                      paddingLeft: '2px',
                      lineHeight: 1.6
                    }}
                    {...props}
                  >
                    {children}
                  </li>
                );
              },

              // Typography & Headings
              p({ children, ...props }: any) {
                return (
                  <p
                    style={{
                      margin: isUser ? 0 : '8px 0',
                      lineHeight: 1.65,
                      whiteSpace: isUser ? 'pre-wrap' : undefined
                    }}
                    {...props}
                  >
                    {children}
                  </p>
                );
              },
              h1({ children, ...props }: any) {
                return <h1 style={{ fontSize: '1.4rem', fontWeight: 700, margin: '16px 0 8px 0', lineHeight: 1.3 }} {...props}>{children}</h1>;
              },
              h2({ children, ...props }: any) {
                return <h2 style={{ fontSize: '1.25rem', fontWeight: 600, margin: '14px 0 6px 0', lineHeight: 1.3 }} {...props}>{children}</h2>;
              },
              h3({ children, ...props }: any) {
                return <h3 style={{ fontSize: '1.1rem', fontWeight: 600, margin: '12px 0 6px 0', lineHeight: 1.3 }} {...props}>{children}</h3>;
              },
              h4({ children, ...props }: any) {
                return <h4 style={{ fontSize: '1rem', fontWeight: 600, margin: '10px 0 4px 0', lineHeight: 1.3 }} {...props}>{children}</h4>;
              }
            }}
          >
            {processedContent}
          </ReactMarkdown>
          )}
        </div>
      )}

      {/* Action buttons below assistant responses */}
      {!isUser && (cleanResponse.trim() !== '' || extractedThinking) && (
        <div style={{
          display: 'flex',
          alignItems: 'center',
          gap: '8px',
          marginTop: '6px',
          paddingLeft: '4px',
          fontSize: '0.8rem',
          color: 'var(--text-secondary, #57606a)'
        }}>
          {/* Copy Button */}
          <button
            onClick={handleCopyText}
            style={{
              background: 'transparent',
              border: 'none',
              cursor: 'pointer',
              color: copied ? '#2da44e' : 'var(--text-secondary, #57606a)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              padding: '4px',
              borderRadius: '4px',
              transition: 'color 0.15s ease'
            }}
            title={copied ? "Đã sao chép" : "Sao chép"}
          >
            {copied ? <Check size={14} /> : <Copy size={14} />}
          </button>

          {/* Save to SmartNotes Button */}
          {onSaveToSmartNotes && (
            <button
              onClick={() => onSaveToSmartNotes(cleanResponse || message.content)}
              style={{
                background: 'transparent',
                border: 'none',
                cursor: 'pointer',
                color: 'var(--text-secondary, #57606a)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                padding: '4px',
                borderRadius: '4px',
                transition: 'color 0.15s ease'
              }}
              title="📌 Lưu câu trả lời vào SmartNotes"
            >
              <BookmarkPlus size={14} />
            </button>
          )}

          {/* Save to Living Space Button */}
          {onSaveToSpace && (
            <button
              onClick={() => onSaveToSpace(cleanResponse || message.content)}
              style={{
                background: 'transparent',
                border: 'none',
                cursor: 'pointer',
                color: 'var(--text-secondary, #57606a)',
                display: 'flex',
                alignItems: 'center',
                gap: '4px',
                padding: '4px 6px',
                borderRadius: '4px',
                fontSize: '0.75rem',
                transition: 'color 0.15s ease, background 0.15s ease'
              }}
              title="📥 Lưu câu trả lời vào Living Spaces"
            >
              <FolderPlus size={14} />
              <span>Lưu vào Space</span>
            </button>
          )}

          {/* Regenerate Button */}
          {onRegenerate && (
            <button
              onClick={() => onRegenerate(index)}
              disabled={isLoading}
              style={{
                background: 'transparent',
                border: 'none',
                cursor: isLoading ? 'not-allowed' : 'pointer',
                color: 'var(--text-secondary, #57606a)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                padding: '4px',
                borderRadius: '4px',
                opacity: isLoading ? 0.5 : 1,
                transition: 'color 0.15s ease'
              }}
              title="Tạo lại câu trả lời"
            >
              <RotateCcw size={14} />
            </button>
          )}

          {/* Delete Message Button */}
          {onDelete && message.id && (
            <button
              onClick={() => onDelete(message.id!)}
              style={{
                background: 'transparent',
                border: 'none',
                cursor: 'pointer',
                color: 'var(--text-secondary, #57606a)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                padding: '4px',
                borderRadius: '4px',
                transition: 'color 0.15s ease'
              }}
              title="Xóa tin nhắn"
            >
              <Trash2 size={14} />
            </button>
          )}
        </div>
      )}
    </div>
  );
}

export const ChatMessageItem = React.memo(ChatMessageItemComponent, (prev, next) => {
  return (
    prev.message.id === next.message.id &&
    prev.message.content === next.message.content &&
    prev.message.thinking === next.message.thinking &&
    prev.message.receipt === next.message.receipt &&
    prev.message.team_delegation_receipt === next.message.team_delegation_receipt &&
    prev.isLoading === next.isLoading &&
    prev.index === next.index &&
    prev.onOpenWarRoom === next.onOpenWarRoom
  );
});
