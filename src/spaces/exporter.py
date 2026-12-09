"""
src/spaces/exporter.py - Multi-format Publishing Engine for Living Spaces (Pillar 4)
Exports CompiledBook into PDF (ReportLab), EPUB 3.0 (pure Python zipfile), and DOCX (python-docx).
Supports 3 publication themes: academic, modern, and novel.
"""

import io
import logging
import re
import zipfile
from typing import Any, Dict
from xml.sax.saxutils import escape as xml_escape

from src.spaces.compiler import CompiledBook
from src.spaces.epub_converter import convert_markdown_to_epub

logger = logging.getLogger("agentos.spaces.exporter")


# ─── Theme Configurations ─────────────────────────────────────────────────────

THEME_CONFIGS = {
    "academic": {
        "name": "Học thuật (Academic)",
        "font_family": "Times-Roman",
        "font_family_bold": "Times-Bold",
        "primary_color": "#111827",
        "accent_color": "#374151",
        "bg_color": "#ffffff",
        "line_height": 1.4,
        "css": """
            body { font-family: 'Times New Roman', Times, serif; color: #111827; line-height: 1.6; margin: 2rem; }
            h1 { font-size: 2rem; border-bottom: 2px solid #374151; padding-bottom: 0.3rem; margin-top: 2rem; }
            h2 { font-size: 1.5rem; margin-top: 1.5rem; }
            h3 { font-size: 1.2rem; }
            p { text-align: justify; margin-bottom: 1rem; }
            blockquote { border-left: 3px solid #6b7280; margin: 1rem 0; padding-left: 1rem; color: #4b5563; }
            table { width: 100%; border-collapse: collapse; margin: 1rem 0; }
            th, td { border: 1px solid #d1d5db; padding: 0.5rem; text-align: left; }
            th { background-color: #f3f4f6; }
        """,
    },
    "modern": {
        "name": "Hiện đại (Modern)",
        "font_family": "Helvetica",
        "font_family_bold": "Helvetica-Bold",
        "primary_color": "#0969da",
        "accent_color": "#1f2937",
        "bg_color": "#ffffff",
        "line_height": 1.5,
        "css": """
            body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; color: #1f2937; line-height: 1.7; margin: 2rem; }
            h1 { font-size: 2.2rem; color: #0969da; margin-top: 2rem; }
            h2 { font-size: 1.6rem; color: #1e293b; border-bottom: 1px solid #e2e8f0; padding-bottom: 0.2rem; }
            h3 { font-size: 1.25rem; color: #334155; }
            p { margin-bottom: 1.2rem; }
            blockquote { background: #f0f6ff; border-left: 4px solid #0969da; margin: 1.2rem 0; padding: 0.8rem 1.2rem; border-radius: 0 4px 4px 0; }
            table { width: 100%; border-collapse: collapse; margin: 1.5rem 0; border-radius: 6px; overflow: hidden; }
            th, td { border-bottom: 1px solid #e2e8f0; padding: 0.6rem 0.8rem; }
            th { background-color: #f8fafc; font-weight: 600; color: #475569; }
        """,
    },
    "novel": {
        "name": "Tiểu thuyết (Novel)",
        "font_family": "Times-Roman",
        "font_family_bold": "Times-Bold",
        "primary_color": "#292524",
        "accent_color": "#78716c",
        "bg_color": "#fffbf7",
        "line_height": 1.6,
        "css": """
            body { font-family: 'Georgia', 'Times New Roman', serif; color: #292524; background-color: #fffbf7; line-height: 1.8; margin: 2.5rem 15%; }
            h1 { font-size: 2rem; text-align: center; margin: 3rem 0 2rem; font-weight: normal; letter-spacing: 0.05em; }
            h2 { font-size: 1.4rem; text-align: center; margin-top: 2rem; font-weight: normal; }
            p { text-indent: 2em; margin-bottom: 0.5rem; text-align: justify; }
            .divider { text-align: center; margin: 2rem 0; color: #a8a29e; letter-spacing: 0.5em; }
            blockquote { font-style: italic; margin: 1.5rem 2rem; color: #57534e; }
        """,
    },
}


def clean_markdown_for_text(text: str) -> str:
    """Removes or simplifies complex markdown tags for plain paragraph output."""
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"\*(.+?)\*", r"<i>\1</i>", text)
    text = re.sub(r"`(.+?)`", r"<font face='Courier'>\1</font>", text)
    return text


# ─── 1. PDF Exporter (ReportLab Platypus) ─────────────────────────────────────

class PdfExporter:
    """Renders CompiledBook into a styled PDF document using ReportLab."""

    def export(self, book: CompiledBook, theme_name: str = "modern") -> bytes:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.pdfgen import canvas
        from reportlab.platypus import HRFlowable, PageBreak, Paragraph, SimpleDocTemplate, Spacer

        theme = THEME_CONFIGS.get(theme_name, THEME_CONFIGS["modern"])
        base_font = theme["font_family"]
        bold_font = theme["font_family_bold"]
        is_novel = theme_name == "novel"
        buffer = io.BytesIO()

        class NumberedCanvas(canvas.Canvas):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                self._saved_page_states = []

            def showPage(self):
                self._saved_page_states.append(dict(self.__dict__))
                self._startPage()

            def save(self):
                num_pages = len(self._saved_page_states)
                for state in self._saved_page_states:
                    self.__dict__.update(state)
                    self.draw_page_decorations(num_pages)
                    super().showPage()
                super().save()

            def draw_page_decorations(self, total_pages):
                if self._pageNumber == 1:
                    return
                self.saveState()
                self.setFont(base_font, 8)
                self.setFillColor(colors.HexColor(theme["accent_color"]))
                self.drawString(54, 800, book.title[:60])
                self.setStrokeColor(colors.HexColor("#e2e8f0"))
                self.setLineWidth(0.5)
                self.line(54, 792, 540, 792)
                self.drawRightString(540, 36, f"Trang {self._pageNumber} / {total_pages}")
                self.drawString(54, 36, "Được xuất bản tự động từ Agent-OS Living Spaces")
                self.line(54, 48, 540, 48)
                self.restoreState()

        doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=54, rightMargin=54, topMargin=54, bottomMargin=54)
        primary_color = colors.HexColor(theme["primary_color"])
        accent_color = colors.HexColor(theme["accent_color"])
        align = 1 if is_novel else 0

        cover_title_style = ParagraphStyle(
            "CoverTitle", fontName=bold_font, fontSize=24 if is_novel else 28,
            leading=34, textColor=primary_color, alignment=align, spaceAfter=15,
        )
        cover_subtitle_style = ParagraphStyle(
            "CoverSubtitle", fontName=base_font, fontSize=14,
            leading=20, textColor=accent_color, alignment=align, spaceAfter=25,
        )
        cover_meta_style = ParagraphStyle(
            "CoverMeta", fontName=base_font, fontSize=10,
            leading=16, textColor=colors.HexColor("#64748b"), alignment=align,
        )
        h1_style = ParagraphStyle(
            "BookH1", fontName=bold_font, fontSize=18, leading=24,
            textColor=primary_color, alignment=align, spaceBefore=15, spaceAfter=10, keepWithNext=True,
        )
        h2_style = ParagraphStyle(
            "BookH2", fontName=bold_font, fontSize=14, leading=18,
            textColor=accent_color, spaceBefore=12, spaceAfter=8, keepWithNext=True,
        )
        body_style = ParagraphStyle(
            "BookBody", fontName=base_font, fontSize=10.5,
            leading=17 if is_novel else 15, textColor=colors.HexColor("#1e293b"),
            firstLineIndent=24 if is_novel else 0, spaceAfter=6 if is_novel else 9,
        )
        toc_title_style = ParagraphStyle(
            "TocTitle", fontName=bold_font, fontSize=16, leading=22,
            textColor=primary_color, spaceBefore=10, spaceAfter=15,
        )
        toc_item_style = ParagraphStyle("TocItem", fontName=base_font, fontSize=10, leading=15, textColor=accent_color)
        divider_style = ParagraphStyle("Div", fontName=base_font, fontSize=12, alignment=1, spaceBefore=10, spaceAfter=10)

        story = [Spacer(1, 120), Paragraph(xml_escape(book.title), cover_title_style)]
        if book.subtitle:
            story.append(Paragraph(xml_escape(book.subtitle), cover_subtitle_style))
        story.extend([
            HRFlowable(width="100%", thickness=1, color=accent_color, spaceBefore=20, spaceAfter=20),
            Paragraph(f"Tác giả: <b>{xml_escape(book.author)}</b>", cover_meta_style),
            Paragraph(f"Ngày xuất bản: {book.date}", cover_meta_style),
            Paragraph(f"Định dạng theme: <i>{theme['name']}</i>", cover_meta_style),
            PageBreak(),
        ])

        if book.toc:
            story.extend([Paragraph("Mục Lục", toc_title_style), Spacer(1, 10)])
            for item in book.toc:
                indent = "&nbsp;" * (item.get("depth", 0) * 4)
                story.extend([Paragraph(f"{indent}• {xml_escape(item['title'])}", toc_item_style), Spacer(1, 4)])
            story.append(PageBreak())

        for p_idx, page in enumerate(book.pages):
            if p_idx > 0 and page.depth == 0:
                story.append(PageBreak())
            if page.depth == 0:
                story.append(Paragraph(xml_escape(page.title), h1_style))
                story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#e2e8f0"), spaceBefore=5, spaceAfter=15))
            else:
                story.append(Paragraph(xml_escape(page.title), h2_style))

            for para in page.content.split("\n\n"):
                para = para.strip()
                if not para:
                    continue
                if para.startswith("### "):
                    story.append(Paragraph(xml_escape(para[4:].strip()), h2_style))
                elif para.startswith("## "):
                    story.append(Paragraph(xml_escape(para[3:].strip()), h1_style))
                elif para in ("---", "* * *"):
                    if is_novel:
                        story.append(Paragraph("* * *", divider_style))
                    else:
                        story.append(HRFlowable(width="60%", thickness=0.5, color=colors.HexColor("#cbd5e1"), spaceBefore=10, spaceAfter=10))
                else:
                    story.append(Paragraph(clean_markdown_for_text(para), body_style))

        doc.build(story, canvasmaker=NumberedCanvas)
        return buffer.getvalue()


# ─── 2. EPUB 3.0 Exporter (Pure Python zipfile) ───────────────────────────────

class EpubExporter:
    """Generates standard EPUB 3.0 file packaging without external dependencies."""

    def export(self, book: CompiledBook, theme_name: str = "novel") -> bytes:
        import markdown

        theme = THEME_CONFIGS.get(theme_name, THEME_CONFIGS["novel"])
        buffer = io.BytesIO()

        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
            zf.writestr(
                "META-INF/container.xml",
                '<?xml version="1.0" encoding="UTF-8"?>\n'
                '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">\n'
                '  <rootfiles>\n'
                '    <rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>\n'
                '  </rootfiles>\n'
                '</container>',
            )
            zf.writestr("OEBPS/style.css", theme["css"])

            manifest_items = [
                '<item id="style" href="style.css" media-type="text/css"/>',
                '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
            ]
            spine_items = ['<itemref idref="nav"/>']
            md_converter = markdown.Markdown(extensions=["extra", "tables"])

            for idx, page in enumerate(book.pages):
                chap_id = f"chap_{idx + 1}"
                filename = f"{chap_id}.xhtml"
                manifest_items.append(f'<item id="{chap_id}" href="{filename}" media-type="application/xhtml+xml"/>')
                spine_items.append(f'<itemref idref="{chap_id}"/>')
                html_body = md_converter.convert(page.content)
                zf.writestr(
                    f"OEBPS/{filename}",
                    f'<?xml version="1.0" encoding="UTF-8"?>\n'
                    f'<!DOCTYPE html>\n'
                    f'<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="vi">\n'
                    f'<head>\n  <meta charset="utf-8"/>\n  <title>{xml_escape(page.title)}</title>\n'
                    f'  <link rel="stylesheet" type="text/css" href="style.css"/>\n</head>\n'
                    f'<body>\n  <h1>{xml_escape(page.title)}</h1>\n  {html_body}\n</body>\n</html>',
                )

            nav_links = "\n".join(
                f'      <li><a href="chap_{idx + 1}.xhtml">{xml_escape(p.title)}</a></li>'
                for idx, p in enumerate(book.pages)
            )
            zf.writestr(
                "OEBPS/nav.xhtml",
                f'<?xml version="1.0" encoding="UTF-8"?>\n'
                f'<!DOCTYPE html>\n'
                f'<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="vi">\n'
                f'<head>\n  <meta charset="utf-8"/>\n  <title>Mục Lục</title>\n'
                f'  <link rel="stylesheet" type="text/css" href="style.css"/>\n</head>\n'
                f'<body>\n  <nav epub:type="toc" id="toc">\n    <h1>{xml_escape(book.title)} - Mục Lục</h1>\n'
                f'    <ol>\n{nav_links}\n    </ol>\n  </nav>\n</body>\n</html>',
            )

            zf.writestr(
                "OEBPS/content.opf",
                f'<?xml version="1.0" encoding="UTF-8"?>\n'
                f'<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="pub-id">\n'
                f'  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">\n'
                f'    <dc:identifier id="pub-id">agentos-space-{book.space_id}</dc:identifier>\n'
                f'    <dc:title>{xml_escape(book.title)}</dc:title>\n'
                f'    <dc:creator>{xml_escape(book.author)}</dc:creator>\n'
                f'    <dc:language>vi</dc:language>\n'
                f'    <dc:date>{book.date}</dc:date>\n'
                f'    <meta property="dcterms:modified">{book.date}T00:00:00Z</meta>\n'
                f'  </metadata>\n'
                f'  <manifest>\n    {chr(10).join(manifest_items)}\n  </manifest>\n'
                f'  <spine>\n    {chr(10).join(spine_items)}\n  </spine>\n'
                f'</package>',
            )

        return buffer.getvalue()


# ─── 3. DOCX Exporter (python-docx) ───────────────────────────────────────────

class DocxExporter:
    """Exports CompiledBook into a styled Microsoft Word DOCX document."""

    def export(self, book: CompiledBook, theme_name: str = "academic") -> bytes:
        import docx
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.shared import Inches, Pt, RGBColor

        theme = THEME_CONFIGS.get(theme_name, THEME_CONFIGS["academic"])
        doc = docx.Document()

        for section in doc.sections:
            section.top_margin = Inches(1)
            section.bottom_margin = Inches(1)
            section.left_margin = Inches(1)
            section.right_margin = Inches(1)

        title_p = doc.add_paragraph()
        title_p.paragraph_format.space_before = Pt(80)
        title_p.paragraph_format.space_after = Pt(12)
        if theme_name == "novel":
            title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = title_p.add_run(book.title)
        run.bold = True
        run.font.size = Pt(26)
        if theme_name == "modern":
            run.font.color.rgb = RGBColor(9, 105, 218)

        if book.subtitle:
            sub_p = doc.add_paragraph()
            sub_p.paragraph_format.space_after = Pt(24)
            if theme_name == "novel":
                sub_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            sub_run = sub_p.add_run(book.subtitle)
            sub_run.font.size = Pt(13)
            sub_run.font.color.rgb = RGBColor(100, 116, 139)

        meta_p = doc.add_paragraph()
        meta_p.paragraph_format.space_after = Pt(200)
        if theme_name == "novel":
            meta_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for text_line, is_italic in (
            (f"Tác giả: {book.author}\n", False),
            (f"Ngày xuất bản: {book.date}\n", False),
            (f"Định dạng theme: {theme['name']}", True),
        ):
            r = meta_p.add_run(text_line)
            r.font.size = Pt(10)
            r.italic = is_italic

        doc.add_page_break()

        if book.toc:
            toc_heading = doc.add_heading("Mục Lục", level=1)
            toc_heading.paragraph_format.space_after = Pt(12)
            for item in book.toc:
                p = doc.add_paragraph()
                p.paragraph_format.left_indent = Inches(item.get("depth", 0) * 0.3)
                p.paragraph_format.space_after = Pt(4)
                p.add_run(f"• {item['title']}").font.size = Pt(10.5)
            doc.add_page_break()

        for idx, page in enumerate(book.pages):
            if idx > 0 and page.depth == 0:
                doc.add_page_break()

            h = doc.add_heading(page.title, level=1 if page.depth == 0 else 2)
            h.paragraph_format.space_before = Pt(16)
            h.paragraph_format.space_after = Pt(10)
            if theme_name == "novel" and page.depth == 0:
                h.alignment = WD_ALIGN_PARAGRAPH.CENTER

            for para in page.content.split("\n\n"):
                para = para.strip()
                if not para:
                    continue
                if para.startswith("### "):
                    doc.add_heading(para[4:].strip(), level=3)
                elif para.startswith("## "):
                    doc.add_heading(para[3:].strip(), level=2)
                elif para in ("---", "* * *"):
                    dp = doc.add_paragraph()
                    dp.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    dp.add_run("* * *" if theme_name == "novel" else "──────────")
                else:
                    bp = doc.add_paragraph()
                    bp.paragraph_format.space_after = Pt(6)
                    if theme_name == "novel":
                        bp.paragraph_format.first_line_indent = Inches(0.3)
                    clean_text = re.sub(r"\*\*(.+?)\*\*", r"\1", para)
                    clean_text = re.sub(r"\*(.+?)\*", r"\1", clean_text)
                    clean_text = re.sub(r"`(.+?)`", r"\1", clean_text)
                    bp.add_run(clean_text).font.size = Pt(11)

        buffer = io.BytesIO()
        doc.save(buffer)
        return buffer.getvalue()


# ─── Unified Publishing Service ───────────────────────────────────────────────

class PublicationService:
    def __init__(self):
        self.pdf_exporter = PdfExporter()
        self.epub_exporter = EpubExporter()
        self.docx_exporter = DocxExporter()

    def export(self, book: CompiledBook, format_type: str = "pdf", theme_name: str = "modern") -> Dict[str, Any]:
        fmt = (format_type or "pdf").lower()
        if fmt == "pdf":
            data, mime, ext = self.pdf_exporter.export(book, theme_name=theme_name), "application/pdf", "pdf"
        elif fmt == "epub":
            data, mime, ext = self.epub_exporter.export(book, theme_name=theme_name), "application/epub+zip", "epub"
        elif fmt in ("docx", "word"):
            data = self.docx_exporter.export(book, theme_name=theme_name)
            mime = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            ext = "docx"
        else:
            raise ValueError(f"Định dạng xuất bản không hỗ trợ: '{format_type}'. Chọn 'pdf', 'epub', hoặc 'docx'.")

        from src.spaces.disk_sync import slugify_vietnamese

        return {"data": data, "mime_type": mime, "filename": f"{slugify_vietnamese(book.title)}.{ext}"}


publication_service = PublicationService()
