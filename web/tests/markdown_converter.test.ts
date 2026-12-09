import { describe, it, expect } from 'vitest';
import { markdownToHtml, htmlToMarkdown } from '../src/components/spaces/editor/markdownConverter';

describe('Markdown <-> HTML Converter for Living Spaces WYSIWYG', () => {
  it('converts headings properly', () => {
    const md = '# Title 1\n\n## Title 2\n\n### Title 3';
    const html = markdownToHtml(md);
    expect(html).toContain('<h1>Title 1</h1>');
    expect(html).toContain('<h2>Title 2</h2>');
    expect(html).toContain('<h3>Title 3</h3>');

    const backToMd = htmlToMarkdown(html);
    expect(backToMd).toContain('# Title 1');
    expect(backToMd).toContain('## Title 2');
    expect(backToMd).toContain('### Title 3');
  });

  it('converts bold, italic, underline, strikethrough, and inline code', () => {
    const md = 'This is **bold**, *italic*, <u>underline</u>, ~~strike~~, and `code`.';
    const html = markdownToHtml(md);
    expect(html).toContain('<strong>bold</strong>');
    expect(html).toContain('<em>italic</em>');
    expect(html).toContain('<u>underline</u>');
    expect(html).toContain('<del>strike</del>');
    expect(html).toContain('<code class="ls-inline-code">code</code>');

    const backToMd = htmlToMarkdown(html);
    expect(backToMd).toContain('**bold**');
    expect(backToMd).toContain('*italic*');
    expect(backToMd).toContain('<u>underline</u>');
    expect(backToMd).toContain('~~strike~~');
    expect(backToMd).toContain('`code`');
  });

  it('converts bullet and numbered lists', () => {
    const md = '* Item A\n* Item B\n\n1. Step 1\n2. Step 2';
    const html = markdownToHtml(md);
    expect(html).toContain('<ul><li>Item A</li><li>Item B</li></ul>');
    expect(html).toContain('<ol><li>Step 1</li><li>Step 2</li></ol>');

    const backToMd = htmlToMarkdown(html);
    expect(backToMd).toContain('* Item A');
    expect(backToMd).toContain('* Item B');
    expect(backToMd).toContain('1. Step 1');
    expect(backToMd).toContain('2. Step 2');
  });

  it('converts blockquotes and horizontal rules', () => {
    const md = '> Important notice here\n\n---';
    const html = markdownToHtml(md);
    expect(html).toContain('<blockquote>Important notice here</blockquote>');
    expect(html).toContain('<hr>');

    const backToMd = htmlToMarkdown(html);
    expect(backToMd).toContain('> Important notice here');
    expect(backToMd).toContain('---');
  });

  it('converts GFM tables', () => {
    const md = '| Cột 1 | Cột 2 |\n|---|---|\n| Giá trị 1 | Giá trị 2 |';
    const html = markdownToHtml(md);
    expect(html).toContain('<table class="ls-wysiwyg-table">');
    expect(html).toContain('<th>Cột 1</th>');
    expect(html).toContain('<th>Cột 2</th>');
    expect(html).toContain('<td>Giá trị 1</td>');
    expect(html).toContain('<td>Giá trị 2</td>');

    const backToMd = htmlToMarkdown(html);
    expect(backToMd).toContain('| Cột 1 | Cột 2 |');
    expect(backToMd).toContain('| Giá trị 1 | Giá trị 2 |');
  });

  it('converts code blocks', () => {
    const md = '```ts\nconst x = 42;\n```';
    const html = markdownToHtml(md);
    expect(html).toContain('<pre class="ls-wysiwyg-code"><code class="language-ts">const x = 42;</code></pre>');

    const backToMd = htmlToMarkdown(html);
    expect(backToMd).toContain('```');
    expect(backToMd).toContain('const x = 42;');
  });

  it('handles empty or blank content gracefully', () => {
    expect(markdownToHtml('')).toBe('<p><br></p>');
    expect(htmlToMarkdown('')).toBe('');
    expect(htmlToMarkdown('<p><br></p>')).toBe('');
  });
});
