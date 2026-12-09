import os
import re
import io
import mimetypes
import logging
import asyncio
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Dict, Any, Tuple, Optional

from poledoc.config import settings
from poledoc.services.mineru_cloud import parse_with_mineru_cloud

logger = logging.getLogger("poledoc.extractor")


def sanitize_text(text: str) -> str:
    return (text or "").replace("\x00", "").strip()


class DocumentExtractor:
    """Unified multi-provider document extraction service.
    
    Supports:
    - MinerU Cloud API v4 (Layout analysis, markdown tables, LaTeX formulas)
    - Digital PDF (pypdf/pdfplumber, page-structured)
    - Scanned PDF (Concurrent page-level OCR via Vision LLM)
    - Office files (docx, pptx, xlsx, csv)
    - Plain text & Markdown (txt, md)
    - Images (png, jpg, jpeg, webp)
    """

    async def extract_document(
        self,
        file_path: str,
        preferred_provider: Optional[str] = None
    ) -> Tuple[str, List[Dict[str, Any]]]:
        """Extracts content and page-aware structures from a document file.
        
        Returns:
            Tuple[full_text, pages_data] where pages_data is List[{"page": int, "text": str}]
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")

        _, ext = os.path.splitext(file_path.lower())
        provider = preferred_provider or os.getenv("PDF_PROVIDER_DEFAULT", "mineru-cloud").lower()

        # 1. PDF Documents
        if ext == ".pdf":
            # Priority 1: MinerU Cloud if configured
            if provider == "mineru-cloud" and os.getenv("PDF_MINERU_CLOUD_API_KEY"):
                try:
                    logger.info(f"[DocExtractor] Attempting MinerU Cloud for '{file_path}'...")
                    mineru_md = await parse_with_mineru_cloud(file_path)
                    if mineru_md and mineru_md.strip():
                        pages_data = self._split_markdown_into_pages(mineru_md)
                        return mineru_md, pages_data
                except Exception as e:
                    logger.warning(f"[DocExtractor] MinerU Cloud failed: {e}. Falling back to standard PDF extraction.")

            # Priority 2: Digital PDF or Scanned OCR
            return await self._process_pdf_document(file_path)

        # 2. Images
        elif ext in [".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff"]:
            return await self._process_image(file_path)

        # 3. Plain Text / Markdown / CSV
        elif ext in [".txt", ".md", ".csv"]:
            return await self._process_text_file(file_path)

        # 4. Office documents (DOCX, PPTX, XLSX)
        elif ext in [".docx", ".pptx", ".xlsx", ".xls", ".doc", ".ppt"]:
            return await self._process_office_file(file_path, ext)

        else:
            # Fallback text read
            return await self._process_text_file(file_path)

    def _split_markdown_into_pages(self, markdown_text: str) -> List[Dict[str, Any]]:
        """Splits markdown content into page structures if page tags exist, or chunks."""
        clean = sanitize_text(markdown_text)
        page_regex = re.compile(r'##\s*(?:Trang|Slide|Page)\s*(\d+)', re.IGNORECASE)
        matches = list(page_regex.finditer(clean))

        if matches:
            pages = []
            for i, match in enumerate(matches):
                p_num = int(match.group(1)) or (i + 1)
                start = match.end()
                end = matches[i + 1].start() if i < len(matches) - 1 else len(clean)
                p_text = clean[start:end].strip()
                if p_text:
                    pages.append({"page": p_num, "text": p_text})
            if pages:
                return pages

        # Fallback word-chunking into ~500 words per pseudo-page
        words = clean.split()
        chunk_size = 500
        pages = []
        for idx in range(0, max(1, len(words)), chunk_size):
            page_words = words[idx:idx + chunk_size]
            p_num = (idx // chunk_size) + 1
            pages.append({"page": p_num, "text": " ".join(page_words)})

        if not pages and clean:
            pages.append({"page": 1, "text": clean})
        return pages

    async def _process_pdf_document(self, file_path: str) -> Tuple[str, List[Dict[str, Any]]]:
        """Process PDF matching AILMS: digital extraction first, concurrent OCR if scanned."""
        import pypdf

        def _read_pdf_sync():
            reader = pypdf.PdfReader(file_path)
            total = len(reader.pages)
            if total == 0:
                return [], 0
            sample_count = min(5, total)
            sample_texts = [sanitize_text(reader.pages[i].extract_text() or "") for i in range(sample_count)]
            avg_len = sum(len(t) for t in sample_texts) / max(1, sample_count)
            return reader, avg_len

        loop = asyncio.get_running_loop()
        reader, avg_len = await loop.run_in_executor(None, _read_pdf_sync)

        if not reader:
            return "", []

        total_pages = len(reader.pages)

        # 1. Digital PDF path: text exists directly
        if avg_len >= 80:
            logger.info(f"[DocExtractor] Digital PDF detected ({total_pages} pages, avg text {avg_len:.1f} chars). Extracting...")
            pages_data = []
            content_parts = []
            for i, page in enumerate(reader.pages):
                p_num = i + 1
                text = sanitize_text(page.extract_text() or "")
                if text:
                    pages_data.append({"page": p_num, "text": text})
                    content_parts.append(f"## Trang {p_num}\n\n{text}")
            return "\n\n".join(content_parts), pages_data

        # 2. Scanned PDF path: extract images or render via fitz/pdfplumber and run concurrent OCR
        logger.info(f"[DocExtractor] Scanned PDF detected ({total_pages} pages). Running concurrent Vision OCR...")
        ocr_limit = min(25, total_pages)

        def _ocr_page(idx: int):
            p_num = idx + 1
            page = reader.pages[idx]
            images = page.images
            if not images:
                # Try PyMuPDF / fitz render if installed
                try:
                    import fitz
                    doc = fitz.open(file_path)
                    pix = doc[idx].get_pixmap(dpi=150)
                    img_bytes = pix.tobytes("png")
                    doc.close()
                    text = self._call_llm_vision_ocr_sync(img_bytes, "image/png")
                    return p_num, text
                except Exception:
                    return p_num, ""

            img = images[0]
            mime = mimetypes.guess_type(img.name)[0] or "image/jpeg"
            try:
                text = self._call_llm_vision_ocr_sync(img.data, mime)
                return p_num, text
            except Exception as err:
                logger.error(f"[DocExtractor] Page {p_num} OCR error: {err}")
                return p_num, ""

        page_results = {}
        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = {executor.submit(_ocr_page, idx): idx + 1 for idx in range(ocr_limit)}
            for fut in as_completed(futures):
                p_num, text = fut.result()
                page_results[p_num] = text

        content_parts = []
        pages_data = []
        for p_num in range(1, total_pages + 1):
            if p_num <= ocr_limit:
                text = page_results.get(p_num, "").strip() or f"[Trang {p_num} - Bản quét]"
            else:
                text = f"[Trang {p_num} - Đã lưu trữ trong kho tri thức]"
            pages_data.append({"page": p_num, "text": text})
            content_parts.append(f"## Trang {p_num}\n\n{text}")

        return "\n\n".join(content_parts), pages_data

    def _call_llm_vision_ocr_sync(self, img_bytes: bytes, mime_type: str) -> str:
        """Call LLM Vision OCR API matching AILMS format."""
        import base64
        import requests

        api_key = settings.OCR_API_KEY or os.getenv("OCR_API_KEY") or os.getenv("LLM_API_KEY")
        base_url = (settings.OCR_API_URL or os.getenv("OCR_API_URL") or os.getenv("LLM_BASE_URL") or "https://integrate.api.nvidia.com/v1").rstrip("/")
        model = settings.OCR_API_MODEL or os.getenv("OCR_API_MODEL") or "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning"

        if not api_key:
            return ""

        base64_data = base64.b64encode(img_bytes).decode("utf-8")
        prompt = (
            "Hãy trích xuất toàn bộ văn bản và nội dung từ trang sách/ảnh này theo đúng chuẩn Markdown:\n"
            "1. Nhận diện đầy đủ toàn bộ văn bản, tiêu đề, bài học, bài tập, ví dụ.\n"
            "2. CÔNG THỨC TOÁN HỌC: Mọi ký hiệu, biểu thức, phương trình phải được chuyển đổi sang định dạng LaTeX chuẩn xác ($...$ cho inline và $$...$$ cho block riêng biệt).\n"
            "3. Trình bày bảng biểu dạng Markdown Table nếu có.\n"
            "4. Bỏ qua header lặp lại hoặc số trang ở rìa mép.\n"
            "5. Chỉ trả về nội dung Markdown đã trích xuất, không thêm lời chào hay giải thích ngoài lề."
        )

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{mime_type};base64,{base64_data}"
                            }
                        }
                    ]
                }
            ],
            "temperature": 0.1,
        }

        try:
            res = requests.post(f"{base_url}/chat/completions", headers=headers, json=payload, timeout=45)
            if res.ok:
                data = res.json()
                return sanitize_text(data["choices"][0]["message"]["content"])
        except Exception as e:
            logger.warning(f"[DocExtractor] Vision OCR API error: {e}")

        return ""

    async def _process_image(self, file_path: str) -> Tuple[str, List[Dict[str, Any]]]:
        mime, _ = mimetypes.guess_type(file_path)
        mime = mime or "image/jpeg"
        with open(file_path, "rb") as f:
            img_bytes = f.read()
        loop = asyncio.get_running_loop()
        text = await loop.run_in_executor(None, self._call_llm_vision_ocr_sync, img_bytes, mime)
        pages_data = [{"page": 1, "text": text}]
        return text, pages_data

    async def _process_text_file(self, file_path: str) -> Tuple[str, List[Dict[str, Any]]]:
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            content = sanitize_text(f.read())
        pages_data = self._split_markdown_into_pages(content)
        return content, pages_data

    async def _process_office_file(self, file_path: str, ext: str) -> Tuple[str, List[Dict[str, Any]]]:
        """Extracts office documents preserving structure."""
        if ext == ".docx":
            try:
                import docx
                doc = docx.Document(file_path)
                paragraphs = [sanitize_text(p.text) for p in doc.paragraphs if sanitize_text(p.text)]
                table_texts = []
                for table in doc.tables:
                    for row in table.rows:
                        row_texts = [sanitize_text(cell.text) for cell in row.cells if sanitize_text(cell.text)]
                        if row_texts:
                            table_texts.append(" | ".join(row_texts))
                content = "\n\n".join(paragraphs + table_texts)
                pages_data = self._split_markdown_into_pages(content)
                return content, pages_data
            except Exception as e:
                logger.warning(f"[DocExtractor] docx extraction failed: {e}")

        elif ext == ".pptx":
            try:
                import pptx
                prs = pptx.Presentation(file_path)
                content_parts = []
                pages_data = []
                for i, slide in enumerate(prs.slides):
                    slide_num = i + 1
                    slide_text_items = []
                    for shape in slide.shapes:
                        if hasattr(shape, "text") and shape.text.strip():
                            slide_text_items.append(sanitize_text(shape.text))
                    if slide_text_items:
                        slide_content = "\n".join(slide_text_items)
                        pages_data.append({"page": slide_num, "text": slide_content})
                        content_parts.append(f"## Slide {slide_num}\n\n{slide_content}")
                content = "\n\n".join(content_parts)
                return content, pages_data
            except Exception as e:
                logger.warning(f"[DocExtractor] pptx extraction failed: {e}")

        # Fallback to text
        return await self._process_text_file(file_path)


document_extractor = DocumentExtractor()
