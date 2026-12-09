/**
 * Markdown <-> HTML Converter for Living Spaces WYSIWYG Editor
 * Pure TypeScript, isomorphic, robust, zero external dependencies.
 */

// ── 1. Helpers ───────────────────────────────────────────────────────────────

function escapeHtml(str: string): string {
  return str
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');
}

function unescapeHtml(str: string): string {
  return str
    .replace(/&amp;/g, '&')
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'")
    .replace(/&nbsp;/g, ' ');
}

function formatInlineMarkdown(text: string): string {
  // Preserve explicit raw tags like <u>, </u>, <del>, </del>
  const preservedTags: string[] = [];
  let processed = text.replace(/<(u|\/u|span[^>]*|\/span|mark[^>]*|\/mark)>/gi, (match) => {
    preservedTags.push(match);
    return `__HTML_TAG_${preservedTags.length - 1}__`;
  });

  // Escape special HTML chars in regular text
  processed = escapeHtml(processed);

  // Restore preserved tags
  processed = processed.replace(/__HTML_TAG_(\d+)__/g, (_, idx) => {
    return preservedTags[Number(idx)] || '';
  });

  // Inline Code: `code`
  processed = processed.replace(/`([^`]+)`/g, '<code class="ls-inline-code">$1</code>');

  // Bold: **text** or __text__
  processed = processed.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
  processed = processed.replace(/__(.+?)__/g, '<strong>$1</strong>');

  // Italic: *text* or _text_
  processed = processed.replace(/(^|[^*])\*([^*]+)\*([^*]|$)/g, '$1<em>$2</em>$3');
  processed = processed.replace(/(^|[^_])_([^_]+)_([^_]|$)/g, '$1<em>$2</em>$3');

  // Strikethrough: ~~text~~
  processed = processed.replace(/~~(.+?)~~/g, '<del>$1</del>');

  // Links: [text](url)
  processed = processed.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');

  return processed;
}

// ── 2. Markdown to HTML ────────────────────────────────────────────────────────

export function markdownToHtml(md: string): string {
  if (!md || !md.trim()) {
    return '<p><br></p>';
  }

  const lines = md.replace(/\r\n/g, '\n').split('\n');
  const htmlParts: string[] = [];
  let inCodeBlock = false;
  let codeBlockContent: string[] = [];
  let codeLang = '';
  let inUl = false;
  let inOl = false;
  let inBlockquote = false;
  let blockquoteLines: string[] = [];
  let inTable = false;
  let tableRows: string[][] = [];

  const closeList = () => {
    if (inUl) {
      htmlParts.push('</ul>');
      inUl = false;
    }
    if (inOl) {
      htmlParts.push('</ol>');
      inOl = false;
    }
  };

  const closeBlockquote = () => {
    if (inBlockquote) {
      const content = blockquoteLines.map((l) => formatInlineMarkdown(l)).join('<br>');
      htmlParts.push(`<blockquote>${content || '<br>'}</blockquote>`);
      inBlockquote = false;
      blockquoteLines = [];
    }
  };

  const closeTable = () => {
    if (inTable && tableRows.length > 0) {
      let tHtml = '<table class="ls-wysiwyg-table"><thead><tr>';
      const headers = tableRows[0];
      headers.forEach((h) => {
        tHtml += `<th>${formatInlineMarkdown(h.trim())}</th>`;
      });
      tHtml += '</tr></thead><tbody>';

      for (let r = 1; r < tableRows.length; r++) {
        tHtml += '<tr>';
        const row = tableRows[r];
        for (let c = 0; c < headers.length; c++) {
          const val = row[c] !== undefined ? row[c].trim() : '';
          tHtml += `<td>${formatInlineMarkdown(val)}</td>`;
        }
        tHtml += '</tr>';
      }
      tHtml += '</tbody></table>';
      htmlParts.push(tHtml);
      inTable = false;
      tableRows = [];
    }
  };

  for (let i = 0; i < lines.length; i++) {
    const rawLine = lines[i];
    const trimmed = rawLine.trim();

    // 1. Code blocks: ```
    if (trimmed.startsWith('```')) {
      if (inCodeBlock) {
        // Closing code block
        const escapedCode = escapeHtml(codeBlockContent.join('\n'));
        const langAttr = codeLang ? ` class="language-${codeLang}"` : '';
        htmlParts.push(`<pre class="ls-wysiwyg-code"><code${langAttr}>${escapedCode}</code></pre>`);
        inCodeBlock = false;
        codeBlockContent = [];
        codeLang = '';
      } else {
        closeList();
        closeBlockquote();
        closeTable();
        inCodeBlock = true;
        codeLang = trimmed.substring(3).trim();
      }
      continue;
    }

    if (inCodeBlock) {
      codeBlockContent.push(rawLine);
      continue;
    }

    // 2. Table: | col1 | col2 |
    if (trimmed.startsWith('|') && trimmed.endsWith('|') && trimmed.includes('|')) {
      closeList();
      closeBlockquote();

      // Check if it's separator line |---|---|
      const isSep = /^\|[\s-:]+\|[\s\-:|]*$/.test(trimmed);
      if (isSep) {
        inTable = true;
        continue;
      }

      const cells = trimmed
        .slice(1, -1)
        .split('|')
        .map((c) => c.trim());
      inTable = true;
      tableRows.push(cells);
      continue;
    } else if (inTable) {
      closeTable();
    }

    // 3. Blockquotes: > quote
    if (trimmed.startsWith('>')) {
      closeList();
      closeTable();
      inBlockquote = true;
      blockquoteLines.push(trimmed.replace(/^>\s?/, ''));
      continue;
    } else if (inBlockquote) {
      closeBlockquote();
    }

    // 4. Horizontal Rule: --- or ***
    if (/^(---|___|\*\*\*)$/.test(trimmed)) {
      closeList();
      closeBlockquote();
      closeTable();
      htmlParts.push('<hr>');
      continue;
    }

    // 5. Headings: #, ##, ###, ####
    const headingMatch = trimmed.match(/^(#{1,6})\s+(.+)$/);
    if (headingMatch) {
      closeList();
      closeBlockquote();
      closeTable();
      const level = headingMatch[1].length;
      const text = formatInlineMarkdown(headingMatch[2]);
      htmlParts.push(`<h${level}>${text}</h${level}>`);
      continue;
    }

    // 6. Unordered lists: * item or - item
    const ulMatch = trimmed.match(/^[-*+]\s+(.+)$/);
    if (ulMatch) {
      closeBlockquote();
      closeTable();
      if (!inUl) {
        closeList();
        htmlParts.push('<ul>');
        inUl = true;
      }
      htmlParts.push(`<li>${formatInlineMarkdown(ulMatch[1])}</li>`);
      continue;
    }

    // 7. Ordered lists: 1. item
    const olMatch = trimmed.match(/^(\d+)\.\s+(.+)$/);
    if (olMatch) {
      closeBlockquote();
      closeTable();
      if (!inOl) {
        closeList();
        htmlParts.push('<ol>');
        inOl = true;
      }
      htmlParts.push(`<li>${formatInlineMarkdown(olMatch[2])}</li>`);
      continue;
    }

    // Regular line / empty line
    closeList();
    closeBlockquote();
    closeTable();

    if (!trimmed) {
      continue;
    }

    // Normal paragraph
    htmlParts.push(`<p>${formatInlineMarkdown(trimmed)}</p>`);
  }

  closeList();
  closeBlockquote();
  closeTable();

  if (inCodeBlock && codeBlockContent.length > 0) {
    const escapedCode = escapeHtml(codeBlockContent.join('\n'));
    htmlParts.push(`<pre class="ls-wysiwyg-code"><code>${escapedCode}</code></pre>`);
  }

  return htmlParts.join('') || '<p><br></p>';
}

// ── 3. HTML to Markdown ────────────────────────────────────────────────────────

function formatInlineHtml(html: string): string {
  let s = html;

  // Replace links: <a href="url">text</a> -> [text](url)
  s = s.replace(/<a\s+[^>]*href=["']([^"']*)["'][^>]*>([\s\S]*?)<\/a>/gi, (_, href, text) => {
    return `[${formatInlineHtml(text)}](${href})`;
  });

  // Inline code: <code>...</code>
  s = s.replace(/<code[^>]*>([\s\S]*?)<\/code>/gi, (_, code) => {
    return `\`${unescapeHtml(code)}\``;
  });

  // Bold: <strong>, <b>
  s = s.replace(/<(strong|b)[^>]*>([\s\S]*?)<\/\1>/gi, (_, __, inner) => {
    const cleaned = formatInlineHtml(inner);
    return cleaned ? `**${cleaned}**` : '';
  });

  // Italic: <em>, <i>
  s = s.replace(/<(em|i)[^>]*>([\s\S]*?)<\/\1>/gi, (_, __, inner) => {
    const cleaned = formatInlineHtml(inner);
    return cleaned ? `*${cleaned}*` : '';
  });

  // Underline: <u>
  s = s.replace(/<u[^>]*>([\s\S]*?)<\/u>/gi, (_, inner) => {
    const cleaned = formatInlineHtml(inner);
    return cleaned ? `<u>${cleaned}</u>` : '';
  });

  // Strikethrough: <del>, <s>, <strike>
  s = s.replace(/<(del|s|strike)[^>]*>([\s\S]*?)<\/\1>/gi, (_, __, inner) => {
    const cleaned = formatInlineHtml(inner);
    return cleaned ? `~~${cleaned}~~` : '';
  });

  // Line breaks
  s = s.replace(/<br\s*\/?>/gi, '\n');

  // Strip remaining tags except <u> and </u>
  s = s.replace(/<(?!(\/?u\b))[^>]+>/gi, '');

  return unescapeHtml(s);
}

export function htmlToMarkdown(html: string): string {
  if (!html || !html.trim()) return '';

  let processed = html.replace(/\r\n/g, '\n');

  // 1. Code blocks: <pre><code...>...</code></pre>
  const codeBlocks: string[] = [];
  processed = processed.replace(/<pre[^>]*><code(?:\s+class=["']language-([a-z0-9_-]+)["'])?[^>]*>([\s\S]*?)<\/code><\/pre>/gi, (_, lang, code) => {
    const unescaped = unescapeHtml(code);
    const tag = `__CODE_BLOCK_${codeBlocks.length}__`;
    codeBlocks.push(`\`\`\`${lang || ''}\n${unescaped.trim()}\n\`\`\`\n\n`);
    return tag;
  });

  // Fallback pre without code
  processed = processed.replace(/<pre[^>]*>([\s\S]*?)<\/pre>/gi, (_, code) => {
    const unescaped = unescapeHtml(code);
    const tag = `__CODE_BLOCK_${codeBlocks.length}__`;
    codeBlocks.push(`\`\`\`\n${unescaped.trim()}\n\`\`\`\n\n`);
    return tag;
  });

  // 2. Tables: <table>...</table>
  const tables: string[] = [];
  processed = processed.replace(/<table[^>]*>([\s\S]*?)<\/table>/gi, (_, tableContent) => {
    // Extract ths
    const headers: string[] = [];
    const thMatches = tableContent.match(/<th[^>]*>([\s\S]*?)<\/th>/gi) || [];
    thMatches.forEach((th: string) => {
      const text = formatInlineHtml(th.replace(/<th[^>]*>|<\/th>/gi, ''));
      headers.push(text.trim());
    });

    // Extract rows: <tr>...</tr>
    const rows: string[][] = [];
    const trMatches = tableContent.match(/<tr[^>]*>([\s\S]*?)<\/tr>/gi) || [];
    trMatches.forEach((tr: string) => {
      const tdMatches = tr.match(/<td[^>]*>([\s\S]*?)<\/td>/gi);
      if (tdMatches && tdMatches.length > 0) {
        const row: string[] = [];
        tdMatches.forEach((td: string) => {
          const text = formatInlineHtml(td.replace(/<td[^>]*>|<\/td>/gi, ''));
          row.push(text.trim());
        });
        rows.push(row);
      }
    });

    if (headers.length === 0 && rows.length > 0) {
      headers.push(...rows.shift()!);
    }

    if (headers.length > 0) {
      let mdT = `| ${headers.join(' | ')} |\n`;
      mdT += `| ${headers.map(() => '---').join(' | ')} |\n`;
      rows.forEach((r) => {
        mdT += `| ${r.join(' | ')} |\n`;
      });
      const tag = `__TABLE_${tables.length}__`;
      tables.push(`${mdT}\n`);
      return tag;
    }
    return '';
  });

  // 3. Headings: <h1> to <h6>
  for (let level = 1; level <= 6; level++) {
    const hRegex = new RegExp(`<h${level}[^>]*>([\\s\\S]*?)<\\/h${level}>`, 'gi');
    processed = processed.replace(hRegex, (_, content) => {
      const text = formatInlineHtml(content).trim();
      return text ? `${'#'.repeat(level)} ${text}\n\n` : '';
    });
  }

  // 4. Blockquotes: <blockquote>...</blockquote>
  processed = processed.replace(/<blockquote[^>]*>([\s\S]*?)<\/blockquote>/gi, (_, content) => {
    const text = formatInlineHtml(content).trim();
    if (!text) return '';
    const lines = text.split('\n').map((l) => `> ${l}`).join('\n');
    return `${lines}\n\n`;
  });

  // 5. Horizontal rule: <hr>
  processed = processed.replace(/<hr\s*\/?>/gi, '---\n\n');

  // 6. Lists: <ul> and <ol>
  processed = processed.replace(/<ul[^>]*>([\s\S]*?)<\/ul>/gi, (_, content) => {
    const liMatches = content.match(/<li[^>]*>([\s\S]*?)<\/li>/gi) || [];
    let listMd = '';
    liMatches.forEach((li: string) => {
      const itemText = formatInlineHtml(li.replace(/<li[^>]*>|<\/li>/gi, '')).trim();
      if (itemText) listMd += `* ${itemText}\n`;
    });
    return listMd ? `${listMd}\n` : '';
  });

  processed = processed.replace(/<ol[^>]*>([\s\S]*?)<\/ol>/gi, (_, content) => {
    const liMatches = content.match(/<li[^>]*>([\s\S]*?)<\/li>/gi) || [];
    let listMd = '';
    liMatches.forEach((li: string, idx: number) => {
      const itemText = formatInlineHtml(li.replace(/<li[^>]*>|<\/li>/gi, '')).trim();
      if (itemText) listMd += `${idx + 1}. ${itemText}\n`;
    });
    return listMd ? `${listMd}\n` : '';
  });

  // 7. Paragraphs: <p>...</p> and <div>...</div>
  processed = processed.replace(/<p[^>]*>([\s\S]*?)<\/p>/gi, (_, content) => {
    const text = formatInlineHtml(content).trim();
    return text ? `${text}\n\n` : '';
  });

  processed = processed.replace(/<div[^>]*>([\s\S]*?)<\/div>/gi, (_, content) => {
    const text = formatInlineHtml(content).trim();
    return text ? `${text}\n\n` : '';
  });

  // Format any remaining inline HTML
  processed = formatInlineHtml(processed);

  // Restore Code blocks and Tables
  codeBlocks.forEach((block, idx) => {
    processed = processed.replace(`__CODE_BLOCK_${idx}__`, block);
  });

  tables.forEach((t, idx) => {
    processed = processed.replace(`__TABLE_${idx}__`, t);
  });

  return processed.replace(/\n{3,}/g, '\n\n').trim();
}
