import { useEffect, useCallback } from 'react';

export function formatQuoteMarkdown(quoteText: string, sourceTitle = 'Tài liệu'): string {
  const clean = quoteText.trim();
  if (!clean) return '';
  return `> [Trích từ "${sourceTitle}"]:\n> ${clean.replace(/\n/g, '\n> ')}\n\n`;
}

export function dispatchCanvasQuote(quoteText: string, sourceTitle = 'Tài liệu') {
  if (typeof window === 'undefined') return;
  const markdownText = formatQuoteMarkdown(quoteText, sourceTitle);
  window.dispatchEvent(
    new CustomEvent('canvas-quote-selected', {
      detail: {
        quote: quoteText,
        sourceTitle,
        markdownText
      }
    })
  );
}

export function useTextQuoteBridge(
  containerRef: React.RefObject<HTMLElement | null>,
  sourceTitle = 'Tài liệu'
) {
  const handleSelection = useCallback(() => {
    if (typeof window === 'undefined') return;
    const selection = window.getSelection();
    if (!selection || selection.isCollapsed) return;
    const text = selection.toString().trim();
    if (text.length > 5) {
      // Meaningful text selected
      dispatchCanvasQuote(text, sourceTitle);
    }
  }, [sourceTitle]);

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;
    el.addEventListener('mouseup', handleSelection);
    return () => {
      el.removeEventListener('mouseup', handleSelection);
    };
  }, [containerRef, handleSelection]);
}
