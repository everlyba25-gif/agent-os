import asyncio
import base64
import os
import mimetypes
import logging
from typing import List, Dict, Any
import httpx
from poledoc.config import settings

logger = logging.getLogger("poledoc.ocr")

def sanitize_text(text: str) -> str:
    return text.replace("\x00", "").encode("utf-8", errors="replace").decode("utf-8")


class OCRService:
    def __init__(self):
        pass

    async def extract_text_from_file(self, file_path: str) -> List[Dict[str, Any]]:
        _, ext = os.path.splitext(file_path.lower())

        if await self._should_use_llm_parser(file_path, ext):
            try:
                markdown = await self._parse_document_via_llm(file_path)
                return [{"page": 1, "text": markdown, "is_ocr": True, "is_parsed": True}]
            except Exception as e:
                logger.warning(f"LLM Doc Parser failed for {file_path}, falling back to standard extraction: {e}")

        if ext == ".pdf":
            return await self._process_pdf(file_path)
        elif ext in [".png", ".jpg", ".jpeg", ".tiff", ".bmp"]:
            return await self._process_image(file_path)
        elif ext in [".txt", ".md", ".csv"]:
            return await self._process_text_file(file_path)

        elif ext in [".docx", ".xlsx", ".pptx", ".doc", ".xls", ".ppt"]:
            return await self._process_via_markitdown(file_path)
        else:
            raise ValueError(f"Unsupported file format: {ext}")

    async def _process_text_file(self, file_path: str) -> List[Dict[str, Any]]:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
        return [{"page": 1, "text": content}]

    async def _process_via_markitdown(self, file_path: str) -> List[Dict[str, Any]]:
        logger.info(f"Processing file using MarkItDown: {file_path}")
        try:
            from markitdown import MarkItDown
            md = MarkItDown()
            result = md.convert(file_path)
            content = result.text_content or ""
            return [{"page": 1, "text": content}]
        except Exception as e:
            logger.error(f"MarkItDown conversion failed for {file_path}: {e}")
            raise RuntimeError(f"Failed to convert document to markdown: {str(e)}")

    def _extract_text_pages_sync(self, file_path: str) -> List[Dict[str, Any]]:
        try:
            import pdfplumber
            with pdfplumber.open(file_path) as pdf:
                pages = []
                for i, page in enumerate(pdf.pages):
                    text = sanitize_text(page.extract_text() or "")
                    pages.append({"page": i + 1, "text": text, "is_ocr": False})
                return pages
        except Exception as e:
            logger.warning(f"Digital extraction with pdfplumber failed: {e}. Falling back to PyPDF.")
            try:
                from pypdf import PdfReader
                reader = PdfReader(file_path)
                pages = []
                for i, page in enumerate(reader.pages):
                    text = sanitize_text(page.extract_text() or "")
                    pages.append({"page": i + 1, "text": text, "is_ocr": False})
                return pages
            except Exception as pdf_err:
                logger.error(f"PyPDF extraction failed: {pdf_err}")
                return []

    async def _process_pdf(self, file_path: str) -> List[Dict[str, Any]]:
        logger.info(f"Processing PDF file: {file_path}")
        loop = asyncio.get_running_loop()
        pages_content = await loop.run_in_executor(None, self._extract_text_pages_sync, file_path)

        total_text_length = sum(len(p["text"].strip()) for p in pages_content)
        avg_text_length = total_text_length / len(pages_content) if pages_content else 0

        if avg_text_length < 100:
            logger.info(f"PDF average text length ({avg_text_length}) is very low. Treating as scanned PDF and triggering OCR...")
            return await self._ocr_scanned_pdf(file_path)

        return pages_content

    async def _ocr_scanned_pdf(self, file_path: str) -> List[Dict[str, Any]]:
        pages_content = []
        loop = asyncio.get_running_loop()
        from pypdf import PdfReader
        reader = await loop.run_in_executor(None, PdfReader, file_path)

        for i, page in enumerate(reader.pages):
            page_num = i + 1
            extracted_text = ""

            images_found = page.images
            if images_found:
                logger.info(f"Found {len(images_found)} images on page {page_num}. Performing OCR...")
                for img_idx, img in enumerate(images_found):
                    try:
                        img_bytes = img.data
                        mime_type = mimetypes.guess_type(img.name)[0] or "image/png"
                        text = await self._call_llm_ocr(img_bytes, mime_type)
                        extracted_text += "\n" + text
                    except Exception as e:
                        logger.error(f"Failed to OCR image {img_idx} on page {page_num}: {e}")
            else:
                try:
                    from pdf2image import convert_from_bytes
                    with open(file_path, "rb") as f:
                        pdf_bytes = f.read()
                    page_images = convert_from_bytes(
                        pdf_bytes,
                        first_page=page_num,
                        last_page=page_num,
                        dpi=300,
                    )
                    if page_images:
                        from io import BytesIO
                        buf = BytesIO()
                        page_images[0].save(buf, format="PNG")
                        img_bytes = buf.getvalue()
                        logger.info(f"Rendered page {page_num} via pdf2image for OCR...")
                        extracted_text = await self._call_llm_ocr(img_bytes, "image/png")
                    else:
                        extracted_text = "[Scanned Page - pdf2image returned no image]"
                except ImportError:
                    logger.warning("pdf2image not installed. Install with: pip install pdf2image (also requires poppler on the system)")
                    extracted_text = "[Scanned Page - pdf2image unavailable, no embedded images found]"
                except Exception as e:
                    logger.error(f"pdf2image fallback failed on page {page_num}: {e}")
                    extracted_text = "[Scanned Page - pdf2image failed]"

            pages_content.append({
                "page": page_num,
                "text": extracted_text.strip(),
                "is_ocr": True,
            })

        return pages_content

    async def _process_image(self, file_path: str) -> List[Dict[str, Any]]:
        logger.info(f"Processing image file: {file_path}")
        with open(file_path, "rb") as f:
            img_bytes = f.read()

        mime_type, _ = mimetypes.guess_type(file_path)
        if not mime_type:
            mime_type = "image/png"

        text = await self._call_llm_ocr(img_bytes, mime_type)
        return [{"page": 1, "text": text, "is_ocr": True}]

    async def _call_llm_ocr(self, img_bytes: bytes, mime_type: str) -> str:
        if not settings.OCR_API_KEY:
            raise RuntimeError(
                "Thiếu cấu hình OCR. Vui lòng đặt OCR_API_KEY, OCR_API_MODEL, OCR_API_URL trong file .env "
                "(ví dụ: OCR_API_KEY=sk-xxx, OCR_API_MODEL=google/gemini-2.0-flash, "
                "OCR_API_URL=https://openrouter.ai/api/v1)"
            )

        base64_data = base64.b64encode(img_bytes).decode("utf-8")
        prompt = (
            "Perform OCR on this image. Extract all text accurately, preserve layout and paragraph structure, "
            "and return ONLY the extracted text. Do not write any introduction, commentary, or markdown formatting "
            "blocks like ```."
        )

        headers = {
            "Authorization": f"Bearer {settings.OCR_API_KEY}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": settings.OCR_API_MODEL,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{mime_type};base64,{base64_data}",
                            },
                        },
                    ],
                }
            ],
        }

        url = f"{settings.OCR_API_URL.rstrip('/')}/chat/completions"
        async with httpx.AsyncClient(timeout=60.0) as client:
            res = await client.post(url, headers=headers, json=payload)
            if not res.is_success:
                body = await res.text()
                if "does not support image input" in body:
                    raise RuntimeError(
                        f"Model '{settings.OCR_API_MODEL}' không hỗ trợ OCR ảnh. "
                        f"Vui lòng dùng model vision-capable như google/gemini-2.0-flash, "
                        f"openai/gpt-4o, hoặc claude-3-opus trong .env (OCR_API_MODEL)."
                    )
                raise RuntimeError(f"OCR API lỗi {res.status_code}: {body[:200]}")
            data = res.json()
            try:
                return sanitize_text(data["choices"][0]["message"]["content"])
            except (KeyError, IndexError):
                raise RuntimeError(f"OCR API trả về định dạng không hợp lệ: {str(data)[:200]}")

    async def _should_use_llm_parser(self, file_path: str, ext: str) -> bool:
        if not settings.DOC_PARSER_API_KEY:
            return False
        
        # Only parse layout/math heavy formats
        if ext not in [".pdf", ".docx", ".xlsx", ".pptx", ".doc", ".xls", ".ppt", ".png", ".jpg", ".jpeg", ".webp"]:
            return False
            
        # Images are already vision-OCRed, using the doc parser ensures layout/markdown output
        if ext in [".png", ".jpg", ".jpeg", ".webp"]:
            return True
            
        # Check office files based on filename keywords first
        if ext in [".docx", ".xlsx", ".pptx", ".doc", ".xls", ".ppt"]:
            filename_lower = os.path.basename(file_path).lower()
            keywords = ["toan", "math", "ly", "hoa", "science", "formula", "cong_thuc", "de_thi", "bai_tap", "giao_an"]
            if any(k in filename_lower for k in keywords):
                return True
            return False

        # For PDFs, let's inspect the first 2 pages
        if ext == ".pdf":
            try:
                loop = asyncio.get_running_loop()
                pages = await loop.run_in_executor(None, self._extract_first_pages_text_sync, file_path)
                if not pages:
                    return True # Scanned/empty PDF, probably needs parser
                
                total_text_len = sum(len(p.get("text", "").strip()) for p in pages)
                avg_text_len = total_text_len / len(pages)
                if avg_text_len < 100:
                    return True # Scanned PDF

                # Search for math/formula indicators
                combined_text = "\n".join(p.get("text", "") for p in pages).lower()
                
                # Math characters/latex keywords
                math_indicators = [
                    "\\sum", "\\int", "\\alpha", "\\beta", "\\gamma", "\\theta", "\\pi", "\\Delta", 
                    "\\sin", "\\cos", "\\tan", "√", "±", "≠", "≤", "≥", "x^", "y^", "n^", "a^", "b^",
                    "f(x)", "g(x)", "p(x)", "q(x)", "\\frac", "\\times", "\\div", "\\approx", "\\equiv",
                    "∈", "∉", "⊂", "⊃", "⊆", "⊇", "∩", "∪", "∅", "∀", "∃", "⇒", "⇔", "→", "↔",
                    "phương trình", "đạo hàm", "tích phân", "giới hạn", "hình học", "vectơ", "đồ thị", 
                    "biểu thức", "công thức", "toán học", "vật lý", "hóa học"
                ]
                
                if any(ind in combined_text for ind in math_indicators):
                    logger.info(f"[DocParser] Detected math/scanned content in PDF: {file_path}. Using LLM Doc Parser.")
                    return True
            except Exception as e:
                logger.warning(f"Error inspecting PDF for math content: {e}. Defaulting to true.")
                return True
                
        return False

    def _extract_first_pages_text_sync(self, file_path: str) -> List[Dict[str, Any]]:
        try:
            import pdfplumber
            with pdfplumber.open(file_path) as pdf:
                pages = []
                for i, page in enumerate(pdf.pages[:2]):
                    text = sanitize_text(page.extract_text() or "")
                    pages.append({"page": i + 1, "text": text})
                return pages
        except Exception:
            return []

    async def _parse_document_via_llm(self, file_path: str) -> str:
        provider = (settings.DOC_PARSER_PROVIDER or "google").lower()
        api_key = settings.DOC_PARSER_API_KEY
        model = settings.DOC_PARSER_MODEL or "gemini-2.5-flash"
        base_url = settings.DOC_PARSER_BASE_URL or "https://generativelanguage.googleapis.com"
        base_url = base_url.rstrip("/")

        if not api_key:
            raise ValueError("DOC_PARSER_API_KEY is not set.")

        with open(file_path, "rb") as f:
            file_bytes = f.read()
        base64_data = base64.b64encode(file_bytes).decode("utf-8")

        _, ext = os.path.splitext(file_path.lower())
        mime_type = "application/octet-stream"
        if ext == ".pdf":
            mime_type = "application/pdf"
        elif ext in [".png", ".jpg", ".jpeg", ".gif", ".webp"]:
            mime = mimetypes.guess_type(file_path)[0]
            mime_type = mime or f"image/{ext[1:] if ext != '.jpg' else 'jpeg'}"
        elif ext in [".txt", ".md"]:
            mime_type = "text/plain"

        prompt = (
            "Bạn là một trợ lý số hóa tài liệu chuyên nghiệp. Hãy chuyển đổi tài liệu đính kèm (PDF/Ảnh) này thành định dạng Markdown (Github Flavored Markdown) chất lượng cao nhất theo các quy tắc sau:\n"
            "1. Nhận diện chính xác tất cả văn bản và bố cục bảng biểu.\n"
            "2. NHẬN DIỆN VÀ CHUYỂN ĐỔI CÔNG THỨC TOÁN HỌC: Mọi biểu thức toán học hoặc công thức khoa học phải được chuyển đổi sang định dạng LaTeX chuẩn xác, kẹp giữa ký hiệu \"$\" cho công thức dạng inline (cùng dòng) và \"$$\" cho công thức dạng block (khối riêng biệt).\n"
            "3. ĐỐI VỚI HÌNH ẢNH/ĐỒ THỊ/BIỂU ĐỒ: Thay thế hình ảnh bằng một thẻ ảnh Markdown kèm theo phần mô tả chi tiết nội dung của hình ảnh đó bên trong dấu ngoặc kép, ví dụ: ![Sơ đồ mô tả biểu đồ hoặc hình ảnh]().\n"
            "4. BỎ QUA các phần tiêu đề đầu trang (header), chân trang (footer), số trang để văn bản markdown liền mạch và sạch sẽ nhất.\n"
            "5. Tuyệt đối không thêm lời giải thích hay nhận xét nào khác ngoài nội dung tài liệu đã được chuyển đổi."
        )

        is_google_native = (provider == "google") and ("generativelanguage.googleapis.com" in base_url)

        headers = {"Content-Type": "application/json"}
        if is_google_native:
            url = f"{base_url}/v1beta/models/{model}:generateContent?key={api_key}"
            payload = {
                "contents": [
                    {
                        "parts": [
                            {"text": prompt},
                            {
                                "inlineData": {
                                    "mimeType": mime_type,
                                    "data": base64_data
                                }
                            }
                        ]
                    }
                ],
                "generationConfig": {
                    "temperature": 0.1,
                }
            }
        else:
            url = f"{base_url}/chat/completions"
            headers["Authorization"] = f"Bearer {api_key}"
            # For OpenRouter or general OpenAI models, handle vision content format
            payload = {
                "model": model,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {
                                "type": "file" if ext == ".pdf" else "image_url",
                                "file": {
                                    "filename": os.path.basename(file_path),
                                    "file_data": f"data:{mime_type};base64,{base64_data}"
                                } if ext == ".pdf" else None,
                                "image_url": {
                                    "url": f"data:{mime_type};base64,{base64_data}"
                                } if ext != ".pdf" else None
                            }
                        ]
                    }
                ],
                "temperature": 0.1
            }
            # Clean up the None properties from payload
            msg_content = payload["messages"][0]["content"]
            if ext == ".pdf":
                del msg_content[1]["image_url"]
            else:
                del msg_content[1]["file"]

        logger.info(f"[DocParser] Sending file to {provider.upper()} ({model}) in Python...")
        async with httpx.AsyncClient(timeout=120.0) as httpx_client:
            res = await httpx_client.post(url, headers=headers, json=payload)
            if not res.is_success:
                body = await res.text()
                raise RuntimeError(f"DocParser API Error [{res.status_code}]: {body[:200]}")
            
            data = res.json()
            if is_google_native:
                try:
                    markdown_result = data["candidates"][0]["content"]["parts"][0]["text"]
                except (KeyError, IndexError):
                    raise RuntimeError(f"Google Native DocParser response structure invalid: {str(data)[:200]}")
            else:
                try:
                    markdown_result = data["choices"][0]["message"]["content"]
                except (KeyError, IndexError):
                    raise RuntimeError(f"OpenAI/OpenRouter compatible DocParser response structure invalid: {str(data)[:200]}")

            if not markdown_result:
                raise RuntimeError("DocParser returned empty response.")

            return sanitize_text(markdown_result)


ocr_service = OCRService()
