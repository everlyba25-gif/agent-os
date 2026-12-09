import { describe, it, expect } from 'vitest';
import { cleanChunkContent, getDeduplicatedSources, buildCitationLookup } from '@/components/documents/workspace/assistant/citation-utils';
import { preprocessMarkdown } from '@/lib/chat-utils';

describe('Citation Utilities & Preprocessing', () => {
  it('cleans YAML frontmatter from raw chunk content', () => {
    const rawYamlChunk = `---
type: Chunk
title: (boitoan)-Tử Vi Đẩu Số Tân Biên - Vân Đằng Thái Thứ Lang-dantocking.com.pdf - Part 192/277
document_id: 107
document_name: (boitoan)-Tử Vi Đẩu Số Tân Biên - Vân Đằng Thái Thứ Lang-dantocking.com.pdf
page: 192
updated_at: '2026-11-03T14:09:28.386580+00:00'
---
# (boitoan)-Tử Vi Đẩu Số Tân Biên
Mệnh đóng tại Dần có Tử Vi cư Ngọ`;

    const result = cleanChunkContent(rawYamlChunk);
    expect(result.page).toBe(192);
    expect(result.title).toBe('(boitoan)-Tử Vi Đẩu Số Tân Biên - Vân Đằng Thái Thứ Lang-dantocking.com.pdf');
    expect(result.cleanText).toContain('Mệnh đóng tại Dần có Tử Vi cư Ngọ');
    expect(result.cleanText).not.toContain('---');
    expect(result.cleanText).not.toContain('updated_at');
  });

  it('deduplicates multiple chunk sources by document name', () => {
    const rawSources = [
      { id: 'doc_1_chunk_0.md', document_name: 'Toán 10', page: 1, content: 'Đoạn 1' },
      { id: 'doc_1_chunk_1.md', document_name: 'Toán 10', page: 2, content: 'Đoạn 2' },
      { id: 'doc_1_chunk_2.md', document_name: 'Toán 10', page: 3, content: 'Đoạn 3' },
      { id: 'doc_2_chunk_0.md', document_name: 'Đại số 10', page: 5, content: 'Đoạn 4' },
    ];

    const deduplicated = getDeduplicatedSources(rawSources);
    expect(deduplicated).toHaveLength(2);
    expect(deduplicated[0].documentName).toBe('Toán 10');
    expect(deduplicated[0].count).toBe(3);
    expect(deduplicated[0].pages).toEqual([1, 2, 3]);
    expect(deduplicated[1].documentName).toBe('Đại số 10');
    expect(deduplicated[1].count).toBe(1);
  });

  it('converts markdown chunk tags with extensions to numbered links', () => {
    const rawMarkdown = 'Hệ thống 12 Cung [chunk:boitoan-Tu_Vi_au_So_Tan_Bien_107_chunk_19.md]. An Mệnh [chunk:boitoan-Tu_Vi_au_So_Tan_Bien_107_chunk_19.md]. Lập Cục [chunk:other_doc_chunk_2.md].';
    const processed = preprocessMarkdown(rawMarkdown);

    expect(processed).toContain('[1](#cite-chunk-boitoan-Tu_Vi_au_So_Tan_Bien_107_chunk_19.md)');
    expect(processed).toContain('[2](#cite-chunk-other_doc_chunk_2.md)');
    // The duplicate chunk uses the same badge number [1]
    const matchesForCite1 = processed.match(/\[1\]\(#cite-chunk-boitoan-Tu_Vi_au_So_Tan_Bien_107_chunk_19\.md\)/g);
    expect(matchesForCite1?.length).toBe(2);
  });

  it('converts raw code-wrapped chunk references and cleans technical jargon', () => {
    const rawMarkdown = 'Lưu ý: Dữ liệu trích xuất từ các chunk `doc_96_chunk_1`, `doc_96_chunk_8`.';
    const processed = preprocessMarkdown(rawMarkdown);

    // Tech word "các chunk" is converted to user-friendly "tài liệu"
    expect(processed).toContain('tài liệu');
    expect(processed).not.toContain('các chunk');
    // Raw code spans are converted to badge numbers [1], [2]
    expect(processed).toContain('[1](#cite-chunk-doc_96_chunk_1)');
    expect(processed).toContain('[2](#cite-chunk-doc_96_chunk_8)');
  });

  it('builds fast citation lookup correctly', () => {
    const sources = [
      {
        id: 'chunk_123.md',
        document_name: 'Tài liệu Giải tích',
        page: 45,
        content: '---\ntype: Chunk\npage: 45\n---\nNội dung giải tích'
      }
    ];

    const lookup = buildCitationLookup(sources);
    const cite = lookup.get('chunk_123.md');
    expect(cite).toBeDefined();
    expect(cite?.page).toBe(45);
    expect(cite?.snippet).toBe('Nội dung giải tích');
    expect(cite?.docName).toBe('Tài liệu Giải tích');
  });

  it('handles numeric chunk IDs (e.g. Yahoo Market CSV chunks) without crashing', () => {
    const numericSources = [
      {
        id: 22418,
        content: '2018-11-29,1817181,28.19,DELL',
        page_number: 1,
        document_name: 'Tài liệu'
      },
      {
        id: 96,
        content: null,
        page_number: 1,
        document_name: 'stock_details_5_years.csv'
      }
    ];

    // Must not crash on number types
    const deduplicated = getDeduplicatedSources(numericSources);
    expect(deduplicated).toHaveLength(2);

    const lookup = buildCitationLookup(numericSources);
    const cite1 = lookup.get('22418');
    expect(cite1).toBeDefined();
    expect(cite1?.id).toBe('22418');
    expect(cite1?.snippet).toBe('2018-11-29,1817181,28.19,DELL');

    const cite2 = lookup.get('96');
    expect(cite2).toBeDefined();
    expect(cite2?.id).toBe('96');
    expect(cite2?.docName).toBe('stock_details_5_years.csv');
  });
});
