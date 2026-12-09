import { DocumentCitation } from '../../types';

export interface CleanChunkResult {
  cleanText: string;
  page?: number;
  title?: string;
}

/**
 * Strips YAML frontmatter (--- ... ---) and comment directives from chunk text
 * and extracts human-readable metadata (title, page).
 */
export function cleanChunkContent(rawText?: any): CleanChunkResult {
  if (!rawText || typeof rawText !== 'string' || !rawText.trim()) {
    return { cleanText: typeof rawText === 'string' ? rawText : '' };
  }

  let text = rawText.trim();
  let page: number | undefined;
  let title: string | undefined;

  // 1. Extract and strip YAML frontmatter
  const frontmatterMatch = text.match(/^---\s*\n([\s\S]*?)\n---\s*(?:\n([\s\S]*))?$/);
  if (frontmatterMatch) {
    const yamlBlock = frontmatterMatch[1];
    text = frontmatterMatch[2] ? frontmatterMatch[2].trim() : '';

    // Extract page
    const pageMatch = yamlBlock.match(/(?:^|\n)page:\s*(\d+)/i);
    if (pageMatch) {
      page = parseInt(pageMatch[1], 10);
    }

    // Extract document_name (preferred) or title
    const docNameMatch = yamlBlock.match(/(?:^|\n)document_name:\s*['"]?([^'"\n]+)['"]?/i);
    const titleMatch = yamlBlock.match(/(?:^|\n)title:\s*['"]?([^'"\n]+)['"]?/i);
    if (docNameMatch) {
      title = docNameMatch[1].trim();
    } else if (titleMatch) {
      title = titleMatch[1].replace(/\s*-\s*Part\s*\d+\/\d+.*$/i, '').trim();
    }
  }

  // 2. Extract page from comment if not in frontmatter: <!-- page: 192 -->
  const commentPageMatch = text.match(/<!--\s*page:\s*(\d+)\s*-->/i);
  if (commentPageMatch && !page) {
    page = parseInt(commentPageMatch[1], 10);
  }

  // 3. Strip HTML comment tags like <!-- parent: ... -->, <!-- chunk_id: ... -->
  text = text.replace(/<!--[\s\S]*?-->/g, '').trim();

  return { cleanText: text, page, title };
}

export interface GroupedDocumentSource {
  documentName: string;
  count: number;
  firstChunk: any;
  pages: number[];
}

/**
 * Groups raw retrieved chunk sources by distinct document name,
 * preventing duplicate pills (e.g. 10 identical pills) in the footer.
 */
export function getDeduplicatedSources(sources?: any[]): GroupedDocumentSource[] {
  if (!sources || !Array.isArray(sources) || sources.length === 0) {
    return [];
  }

  const groupMap = new Map<string, GroupedDocumentSource>();

  for (const src of sources) {
    const rawName = src.document_name || src.name || src.title || (
      src.id != null && String(src.id).includes('_chunk_')
        ? String(src.id).split('_chunk_')[0].replace(/_/g, ' ')
        : 'Tài liệu'
    );
    // Remove .md or .pdf suffix if trailing
    const docName = typeof rawName === 'string' ? rawName.replace(/\.md$/i, '').trim() : 'Tài liệu';

    const page = src.page || src.page_number;
    const existing = groupMap.get(docName);

    if (existing) {
      existing.count += 1;
      if (page && !existing.pages.includes(page)) {
        existing.pages.push(page);
      }
    } else {
      groupMap.set(docName, {
        documentName: docName,
        count: 1,
        firstChunk: src,
        pages: page ? [page] : []
      });
    }
  }

  return Array.from(groupMap.values());
}

/**
 * Builds a fast lookup map from chunk IDs to DocumentCitation objects.
 */
export function buildCitationLookup(sources?: any[]): Map<string, DocumentCitation> {
  const map = new Map<string, DocumentCitation>();
  if (!sources || !Array.isArray(sources)) return map;

  for (const src of sources) {
    const rawId = src.id != null ? String(src.id) : (src.file ? String(src.file) : '');
    const { cleanText, page, title } = cleanChunkContent(src.content || src.snippet);
    const rawName = title || src.document_name || src.name || (
      rawId.includes('_chunk_') ? rawId.split('_chunk_')[0].replace(/_/g, ' ') : 'Tài liệu'
    );
    const docName = typeof rawName === 'string' ? rawName.replace(/\.md$/i, '').trim() : 'Tài liệu';

    const citation: DocumentCitation = {
      id: rawId,
      chunkId: rawId,
      docName: docName,
      page: page || src.page || src.page_number,
      snippet: cleanText || (typeof src.content === 'string' ? src.content : '') || (typeof src.snippet === 'string' ? src.snippet : '')
    };

    if (rawId) {
      map.set(rawId, citation);
      if (rawId.endsWith('.md')) {
        map.set(rawId.slice(0, -3), citation);
      } else {
        map.set(`${rawId}.md`, citation);
      }
    }
    if (src.file && String(src.file) !== rawId) {
      const fileStr = String(src.file);
      map.set(fileStr, citation);
      if (fileStr.endsWith('.md')) {
        map.set(fileStr.slice(0, -3), citation);
      } else {
        map.set(`${fileStr}.md`, citation);
      }
    }
  }

  return map;
}
