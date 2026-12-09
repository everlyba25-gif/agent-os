import re

# Matches every character that MarkdownV2 requires to be backslash-escaped
# when it appears outside a code span or fenced code block.
_MDV2_ESCAPE_RE = re.compile(r'([_*\[\]()~`>#\+\-=|{}.!\\])')

def _escape_mdv2(text: str) -> str:
    """Escape Telegram MarkdownV2 special characters with a preceding backslash."""
    return _MDV2_ESCAPE_RE.sub(r'\\\1', text)

_TABLE_SEPARATOR_RE = re.compile(r'^\s*\|?\s*:?-+:?\s*(?:\|\s*:?-+:?\s*){1,}\|?\s*$')

def _split_markdown_table_row(line: str) -> list:
    stripped = line.strip()
    if stripped.startswith("|"): stripped = stripped[1:]
    if stripped.endswith("|"): stripped = stripped[:-1]
    return [cell.strip() for cell in stripped.split("|")]

def _render_table_block_for_telegram(table_block: list) -> str:
    if len(table_block) < 3: return "\n".join(table_block)
    headers = _split_markdown_table_row(table_block[0])
    if len(headers) < 2: return "\n".join(table_block)
    rendered_rows = []
    for index, row in enumerate(table_block[2:], start=1):
        cells = _split_markdown_table_row(row)
        if len(cells) < len(headers): cells.extend([""] * (len(headers) - len(cells)))
        elif len(cells) > len(headers): cells = cells[: len(headers)]
        heading = next((cell for cell in cells if cell), f"Row {index}")
        rendered_rows.append(f"**{heading}**")
        rendered_rows.extend(f"• {header}: {value}" for header, value in zip(headers, cells))
    return "\n\n".join(rendered_rows)

def _wrap_markdown_tables(text: str) -> str:
    lines = text.splitlines()
    out = []
    table_block = []
    for line in lines:
        if '|' in line:
            table_block.append(line)
        else:
            if table_block:
                if any(_TABLE_SEPARATOR_RE.match(l) for l in table_block):
                    out.append(_render_table_block_for_telegram(table_block))
                else:
                    out.extend(table_block)
                table_block = []
            out.append(line)
    if table_block:
        if any(_TABLE_SEPARATOR_RE.match(l) for l in table_block):
            out.append(_render_table_block_for_telegram(table_block))
        else:
            out.extend(table_block)
    return "\n".join(out)

def _escape_html(text: str) -> str:
    """Escape HTML special characters for Telegram HTML parse_mode."""
    return text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

def markdown_to_telegram_html(text: str) -> str:
    """
    Converts standard Markdown (bold, italic, code, links, headers, tables) to Telegram HTML format.
    Telegram HTML parse_mode supports: <b>, <i>, <code>, <pre>, <a href="...">, <s>, <u>.
    HTML parse mode is far more reliable and robust than MarkdownV2 on Telegram.
    """
    if not text:
        return text

    # First wrap pipe tables into clean bullet points
    text = _wrap_markdown_tables(text)

    placeholders = {}
    counter = [0]

    def _ph(value: str) -> str:
        key = f"\x00PH{counter[0]}\x00"
        counter[0] += 1
        placeholders[key] = value
        return key

    # 1. Escape HTML in entire body first
    text = _escape_html(text)

    # 2. Fenced Code Blocks (```code``` -> <pre><code>...</code></pre>)
    def _protect_fenced(m):
        raw = m.group(0)
        open_end = raw.index('\n') + 1 if '\n' in raw[3:] else 3
        body = raw[open_end:-3]
        return _ph(f"<pre><code>{body}</code></pre>")
    text = re.sub(r'(&lt;&lt;&lt;|```)(?:[^\n]*\n)?[\s\S]*?\1', _protect_fenced, text)

    # 3. Inline Code (`code` -> <code>...</code>)
    text = re.sub(r'(`[^`]+`)', lambda m: _ph(f"<code>{m.group(0)[1:-1]}</code>"), text)

    # 4. Links ([text](url) -> <a href="url">text</a>)
    def _convert_link(m):
        display = m.group(1)
        url = m.group(2).replace('&amp;', '&')
        return _ph(f'<a href="{url}">{display}</a>')
    text = re.sub(r'\[([^\]]+)\]\(([^()]*(?:\([^()]*\)[^()]*)*)\)', _convert_link, text)

    # 5. Headers (### Header -> <b>Header</b>)
    text = re.sub(r'^#{1,6}\s+(.+)$', lambda m: f"<b>{m.group(1).strip()}</b>", text, flags=re.MULTILINE)

    # 6. Bold (**text** -> <b>text</b>)
    text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text)

    # 7. Italic (*text* or _text_ -> <i>text</i>)
    text = re.sub(r'(?<!\w)\*([^*\n]+)\*(?!\w)', r'<i>\1</i>', text)
    text = re.sub(r'(?<!\w)_([^_\n]+)_(?!\w)', r'<i>\1</i>', text)

    # 8. Restore placeholders
    for key, value in placeholders.items():
        text = text.replace(key, value)

    return text

def strip_markdown(text: str) -> str:
    """
    Strips markdown symbols to generate clean formatted text for platforms 
    without native Markdown support (such as Zalo Cá Nhân / Zalo OA).
    Follows the hermes-agent gateway/platforms/helpers.py pattern.
    """
    if not text:
        return text
    # Convert tables first
    text = _wrap_markdown_tables(text)
    # Remove code blocks
    text = re.sub(r'```[a-zA-Z0-9_+-]*\n?', '', text)
    # Remove inline code backticks
    text = re.sub(r'`(.+?)`', r'\1', text)
    # Remove bold/italic markers
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
    text = re.sub(r'(?<!\w)\*([^*\n]+)\*(?!\w)', r'\1', text)
    text = re.sub(r'(?<!\w)_([^_\n]+)_(?!\w)', r'\1', text)
    # Remove headings symbols
    text = re.sub(r'^#{1,6}\s+', '', text, flags=re.MULTILINE)
    # Remove links
    text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)
    # Normalize multiple newlines
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()

def format_message_for_channel(content: str, channel: str) -> str:
    """
    Format output content specifically according to the target channel's supported syntax.
    - Telegram: HTML mode (<b>, <i>, <code>, <pre>)
    - Discord: Standard GFM Markdown
    - Slack: Slack mrkdwn (*bold*, _italic_, ```code```)
    - Zalo / Others: Clean formatted text (stripped markdown symbols)
    """
    if not content:
        return content
    
    channel_lower = channel.lower() if channel else ""

    if "telegram" in channel_lower:
        return markdown_to_telegram_html(content)
    elif "discord" in channel_lower:
        return content  # Discord supports full GFM Markdown
    elif "slack" in channel_lower:
        # Basic Slack mrkdwn conversion: **bold** -> *bold*
        formatted = re.sub(r'\*\*(.+?)\*\*', r'*\1*', content)
        return formatted
    elif "zalo" in channel_lower:
        return strip_markdown(content)

def markdown_to_telegram_mdv2(content: str) -> str:
    """Converts markdown to Telegram MarkdownV2 format."""
    if not content:
        return content
    placeholders = {}
    counter = [0]
    def _ph(value: str) -> str:
        key = f"\x00PH{counter[0]}\x00"
        counter[0] += 1
        placeholders[key] = value
        return key

    text = _wrap_markdown_tables(content)

    def _protect_fenced(m):
        raw = m.group(0)
        open_end = raw.index('\n') + 1 if '\n' in raw[3:] else 3
        opening = raw[:open_end]
        body = raw[open_end:-3].replace('\\', '\\\\').replace('`', '\\`')
        return _ph(opening + body + '```')
    text = re.sub(r'(```(?:[^\n]*\n)?[\s\S]*?```)', _protect_fenced, text)

    text = re.sub(r'(`[^`]+`)', lambda m: _ph(m.group(0).replace('\\', '\\\\')), text)

    def _convert_link(m):
        display = _escape_mdv2(m.group(1))
        url = m.group(2).replace('\\', '\\\\').replace(')', '\\)')
        return _ph(f'[{display}]({url})')
    text = re.sub(r'\[([^\]]+)\]\(([^()]*(?:\([^()]*\)[^()]*)*)\)', _convert_link, text)

    def _convert_header(m):
        inner = re.sub(r'\*\*(.+?)\*\*', r'\1', m.group(1).strip())
        return _ph(f'*{_escape_mdv2(inner)}*')
    text = re.sub(r'^#{1,6}\s+(.+)$', _convert_header, text, flags=re.MULTILINE)

    text = re.sub(r'\*\*(.+?)\*\*', lambda m: _ph(f'*{_escape_mdv2(m.group(1))}*'), text)
    text = re.sub(r'(?<!\w)\*([^*\n]+)\*(?!\w)', lambda m: _ph(f'_{_escape_mdv2(m.group(1))}_'), text)
    text = re.sub(r'~~(.+?)~~', lambda m: _ph(f'~{_escape_mdv2(m.group(1))}~'), text)
    
    text = _escape_mdv2(text)
    
    for key, value in placeholders.items():
        text = text.replace(key, value)
    return text

def format_message(content: str, parse_mode: str = "mdv2") -> str:
    """Format message for Telegram. Defaults to MarkdownV2 for compatibility with legacy tests/callers."""
    if parse_mode == "html":
        return markdown_to_telegram_html(content)
    return markdown_to_telegram_mdv2(content)

import html

def strip_html(text: str) -> str:
    """Removes HTML tags and unescapes entities."""
    if not text:
        return text
    text = re.sub(r'<[^>]+>', '', text)
    return html.unescape(text)

def split_message_chunks(text: str, max_chars: int = 3800) -> list:
    """
    Splits long formatted text into safe chunks not exceeding max_chars.
    Paragraph-aware (splits at newlines) and maintains HTML tag safety by
    tracking open tags and closing/reopening them across boundaries.
    """
    if not text or len(text) <= max_chars:
        return [text] if text else []

    tag_pattern = re.compile(r'</?([a-zA-Z0-9]+)[^>]*>')
    chunks = []
    lines = text.split('\n')
    current_chunk_lines = []
    current_len = 0
    open_tags = []

    for line in lines:
        line_len = len(line) + 1  # include newline char
        if current_len + line_len > max_chars and current_chunk_lines:
            chunk_text = "\n".join(current_chunk_lines)
            closing_tags = "".join(f"</{tag}>" for tag, _ in reversed(open_tags))
            chunks.append(chunk_text + closing_tags)
            
            opening_tags = "".join(full_tag for _, full_tag in open_tags)
            current_chunk_lines = [opening_tags + line]
            current_len = len(opening_tags) + line_len
        else:
            current_chunk_lines.append(line)
            current_len += line_len

        for m in tag_pattern.finditer(line):
            is_closing = m.group(0).startswith('</')
            tag = m.group(1).lower()
            if is_closing:
                for i in range(len(open_tags)-1, -1, -1):
                    if open_tags[i][0] == tag:
                        open_tags.pop(i)
                        break
            else:
                open_tags.append((tag, m.group(0)))

    if current_chunk_lines:
        chunk_text = "\n".join(current_chunk_lines)
        closing_tags = "".join(f"</{tag}>" for tag, _ in reversed(open_tags))
        chunks.append(chunk_text + closing_tags)

    return chunks

