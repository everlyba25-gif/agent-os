import os
import re
import json
import logging
import asyncio
from typing import List, Dict, Any, Optional, AsyncGenerator, Callable, Set

from sqlalchemy.orm import Session
from poledoc.services.llm import llm_service
from poledoc.services.openkb_engine import OpenKbEngine
from poledoc.services.raw_chunk_search import raw_chunk_search_service
from poledoc.services.okf_bundle_service import OKFBundleService
from poledoc.models import Document, DocumentChunk

logger = logging.getLogger("poledoc.autonomous_agents")


class BaseAgent:
    def __init__(self, name: str, system_prompt: str):
        self.name = name
        self.system_prompt = system_prompt

    async def call_llm(self, user_content: str, temperature: float = 0.2) -> str:
        return await llm_service.generate_text(
            user_content,
            system_instruction=self.system_prompt,
            temperature=temperature
        )


class ResearcherAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            "ResearcherAgent",
            "Bạn là Tác tử Tra cứu Tri thức chuyên sâu. Nhiệm vụ của bạn là tìm kiếm dữ liệu từ các đoạn tài liệu thô "
            "(raw chunks) và trả về thông tin liên quan nhất, tập trung vào trích xuất chính xác số liệu, bảng biểu, định nghĩa thô."
        )

    async def search(
        self,
        query: str,
        workspace_path: str,
        on_log: Optional[Callable[[str], None]] = None,
        top_k: int = 6
    ) -> List[Dict[str, Any]]:
        chunks_dir = os.path.join(workspace_path, "chunks")
        if on_log:
            on_log(f"Đang quét và lọc từ khóa '{query}' trên các phân đoạn tài liệu thô (Raw Chunks)...")

        results = await raw_chunk_search_service.search_raw_chunks(chunks_dir, query, top_k=top_k)

        if on_log:
            on_log(f"Đã hoàn thành tìm kiếm thô. Tìm thấy {len(results)} phân đoạn tài liệu phù hợp.")

        return results


class WikiAnalystAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            "WikiAnalystAgent",
            "Bạn là Tác tử Phân tích Đồ thị Tri thức (Wiki Analyst)."
        )

    @staticmethod
    def _extract_page_links(text: str) -> List[str]:
        """Extract links from both [[WikiLink]] and [Label](target.md) syntax."""
        links: List[str] = []
        # 1. WikiLinks [[Link]]
        for wl in re.findall(r'\[\[(.*?)\]\]', text):
            target = wl.split("|")[0].split("#")[0].strip()
            if target:
                clean = OpenKbEngine.sanitize_filename(target).lower()
                if clean:
                    links.append(clean)
        # 2. Markdown links [Text](target.md) or [Text](target)
        for ml in re.findall(r'\[(?:[^\]]*)\]\(([^)]+)\)', text):
            target = ml.split("#")[0].strip()
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            base = os.path.basename(target)
            if base.lower().endswith(".md"):
                base = base[:-3]
            clean = OpenKbEngine.sanitize_filename(base).lower()
            if clean:
                links.append(clean)
        return links

    async def analyze(
        self,
        query: str,
        workspace_path: str,
        on_log: Optional[Callable[[str], None]] = None,
        max_pages: int = 10
    ) -> str:
        wiki_dir = os.path.join(workspace_path, "wiki")
        index_path = os.path.join(wiki_dir, "index.md")
        if not os.path.exists(index_path):
            return ""

        try:
            with open(index_path, "r", encoding="utf-8") as f:
                index_content = f.read()
        except Exception:
            return ""

        if not index_content.strip() or len(index_content) < 30:
            return ""

        query_terms = [w.lower() for w in query.split() if len(w) >= 2]
        matched_lines = [
            line for line in index_content.split("\n")
            if any(term in line.lower() for term in query_terms)
        ][:4]

        if not matched_lines:
            return ""

        if on_log:
            on_log("Đang tham chiếu thêm các khái niệm liên quan từ Đồ thị Tri thức POLE++...")

        # Load all available wiki pages
        all_pages: Dict[str, str] = {}
        for folder in ["concepts", "entities", "summaries"]:
            folder_path = os.path.join(wiki_dir, folder)
            if os.path.exists(folder_path):
                for f in os.listdir(folder_path):
                    if f.endswith(".md"):
                        t_name = f[:-3].lower()
                        all_pages[t_name] = os.path.join(folder_path, f)

        matched_pages_content: List[str] = []
        loaded_titles: Set[str] = set()
        queue: List[str] = []

        for line in matched_lines:
            for clean_link in self._extract_page_links(line):
                if clean_link in all_pages and clean_link not in loaded_titles:
                    loaded_titles.add(clean_link)
                    queue.append(clean_link)

        # BFS to follow internal links recursively up to max_pages
        while queue and len(matched_pages_content) < max_pages:
            cur_key = queue.pop(0)
            f_path = all_pages.get(cur_key)
            if not f_path or not os.path.exists(f_path):
                continue

            try:
                with open(f_path, "r", encoding="utf-8") as pf:
                    p_text = pf.read()

                frontmatter, body = OKFBundleService.parse_okf_markdown(p_text)
                page_title = frontmatter.get("title") or os.path.basename(f_path)[:-3]
                clean_content = body.strip() if body.strip() else p_text.strip()
                matched_pages_content.append(f"### Khái niệm/Thực thể: {page_title}\n{clean_content}")

                # Find nested links in markdown body
                nested_links = self._extract_page_links(p_text)

                # Also inspect frontmatter relationships if available
                if isinstance(frontmatter.get("relationships"), list):
                    for rel in frontmatter["relationships"]:
                        if isinstance(rel, dict) and "target" in rel:
                            clean_rel = OpenKbEngine.sanitize_filename(str(rel["target"])).lower()
                            if clean_rel:
                                nested_links.append(clean_rel)

                for c_nl in nested_links:
                    if c_nl in all_pages and c_nl not in loaded_titles and len(loaded_titles) < max_pages:
                        loaded_titles.add(c_nl)
                        queue.append(c_nl)
            except Exception as e:
                logger.debug(f"Error reading wiki page {f_path}: {e}")

        return "\n\n---\n\n".join(matched_pages_content)


WikiExplorerAgent = WikiAnalystAgent


class SynthesisAgent(BaseAgent):
    def __init__(self, profile_soul: Optional[str] = None):
        base_prompt = (
            "Bạn là Tác tử Tổng hợp Tri thức & Kiểm duyệt cấp cao của Agent-OS (Chuẩn NotebookLM / AILMS). "
            "Nhiệm vụ của bạn là tiếp nhận dữ liệu từ các tác tử phụ trợ và các phân đoạn tài liệu gốc (DOCUMENT CHUNKS), "
            "tổng hợp lại thành câu trả lời bằng tiếng Việt cực kỳ mạch lạc, khoa học bằng Markdown. Thực hiện Fact-checking nghiêm ngặt.\n\n"
            "QUY TẮC BẮT BUỘC:\n"
            "1. NGÔN NGỮ BẮT BUỘC: 100% TIẾNG VIỆT HOÀN TOÀN. Tuyệt đối không xuất hiện các câu suy nghĩ độc thoại nội tâm bằng tiếng Anh.\n"
            "2. GẮN THẺ TRÍCH DẪN INLINE: Khi trích dẫn thông tin, số liệu, định nghĩa từ các phân đoạn tài liệu được cung cấp (DOCUMENT CHUNKS), "
            "hãy gắn thẻ trích dẫn inline dạng [chunk:id] ngay phía sau câu hoặc số liệu đó (Ví dụ: 'Doanh thu đạt 1.450.000 VNĐ [chunk:doc_1_chunk_0].'). "
            "Giao diện sẽ tự động chuyển đổi thành huy hiệu trích dẫn số [1], [2] cho người dùng tra cứu.\n"
            "3. TUYỆT ĐỐI KHÔNG tự ý bịa đặt mã ID chunk. Chỉ dùng đúng các ID chunk có trong ngữ cảnh.\n"
            "4. TUYỆT ĐỐI KHÔNG dùng từ ngữ kỹ thuật 'chunk' trong câu trả lời (như 'trong chunk doc_1', 'các chunk...'). Người dùng cuối không hiểu thuật ngữ kỹ thuật 'chunk'. Hãy dùng 'theo tài liệu', 'tài liệu chỉ ra rằng...' và chỉ gắn mã trích dẫn inline dạng [chunk:id] ở cuối câu để giao diện tự hiển thị số trích dẫn [1], [2]. Tuyệt đối không viết chữ 'chunk' hay mã 'doc_..._chunk_...' ra văn bản thông thường.\n"
            "5. BẢNG BIỂU & TÍNH TOÁN: Khi câu hỏi yêu cầu đối chiếu số liệu hoặc bảng tính, hãy trình bày bảng Markdown chuẩn mực và tính toán chính xác.\n"
            "6. BIỂU ĐỒ TRỰC QUAN (Gemini Style): Nếu có dữ liệu theo danh mục, thời gian hoặc cơ cấu, tạo biểu đồ ```chart JSON theo chuẩn hệ thống.\n"
            "7. TRẮC NGHIỆM: Nếu người dùng yêu cầu câu hỏi trắc nghiệm, xuất câu hỏi trong khối code ```json-quiz ... ``` để giao diện hiển thị tương tác."
        )
        if profile_soul and profile_soul.strip():
            system_prompt = f"## CORE AGENT DIRECTIVES (SOUL PERSONA):\n{profile_soul.strip()}\n\n{base_prompt}"
        else:
            system_prompt = base_prompt

        super().__init__("SynthesisAgent", system_prompt)

    async def synthesize_stream(
        self,
        query: str,
        context: str
    ) -> AsyncGenerator[str, None]:
        prompt = (
            f"CÂU HỎI NGƯỜI DÙNG: \"{query}\"\n\n"
            f"DỮ LIỆU NGỮ CẢNH THU THẬP ĐƯỢC:\n\"\"\"\n{context}\n\"\"\"\n\n"
            "Hãy biên soạn câu trả lời đầy đủ, chi tiết, chuyên nghiệp và có định dạng Markdown trực quan nhất, kèm trích dẫn [chunk:id] cho các ý chính."
        )

        async for chunk in llm_service.generate_text_stream(prompt, system_instruction=self.system_prompt):
            yield chunk


from poledoc.services.laya_doc_service import laya_doc_service

class CoordinatorAgent(BaseAgent):
    """Central Router & ReAct Coordinator matching AILMS CoordinatorAgent with Laya System 1."""

    def __init__(self, profile_soul: Optional[str] = None):
        super().__init__("CoordinatorAgent", "Bạn là Tác tử Điều phối (Router/Coordinator) trung tâm của Agent-OS.")
        self.researcher = ResearcherAgent()
        self.wiki_analyst = WikiAnalystAgent()
        self.synthesis = SynthesisAgent(profile_soul=profile_soul)

    async def execute_react(
        self,
        query: str,
        project_id: int,
        db: Session,
        document_ids: Optional[List[int]] = None,
        profile_soul: Optional[str] = None,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Executes full ReAct loop streaming thinking logs, tokens, and verified sources."""
        # 0. Safety & Guardrail check via Laya System 1
        yield {"type": "status", "message": "⚡ Laya System 1: Đang thẩm định an toàn và phân tích ý định truy vấn..."}
        guardrail = await laya_doc_service.check_guardrail(query)
        if guardrail.get("flagged"):
            yield {"type": "status", "message": "⚠️ Laya Guardrail: Cảnh báo truy vấn không an toàn."}
            think_block = (
                "<think>\n"
                f"• [Laya System 1 Guardrail] Phát hiện truy vấn vi phạm an toàn / prompt injection "
                f"(độ tin cậy: {guardrail.get('confidence', 0.0)*100:.1f}%).\n"
                "• Hủy bỏ thực thi truy vấn tài liệu.\n"
                "</think>\n\n"
            )
            refusal = "Xin lỗi, yêu cầu của bạn đã bị từ chối bởi hệ thống an toàn Laya System 1 do vi phạm quy tắc an toàn hoặc cố ý can thiệp chỉ thị hệ thống."
            yield {"type": "chunk", "text": think_block + refusal}
            yield {"type": "sources", "sources": []}
            yield {"type": "done", "fullText": think_block + refusal}
            return

        # 1. Triage & Intent Classification via Laya System 1
        triage = await laya_doc_service.classify_query_intent(query)
        if triage.get("is_fast_path"):
            yield {"type": "status", "message": "⚡ Laya System 1: Nhận diện phản hồi giao tiếp thông thường."}
            think_block = (
                "<think>\n"
                f"• [Laya System 1] Phân loại ý định: Chào hỏi / Xã giao (độ tin cậy: {triage.get('confidence', 0.0)*100:.1f}%)\n"
                "• Kích hoạt Fast-path phản hồi tức thì, bỏ qua việc quét phân đoạn tài liệu thô.\n"
                "</think>\n\n"
            )
            yield {"type": "chunk", "text": think_block}
            greeting_resp = (
                "Xin chào! Tôi là Trợ lý Phân tích Tri thức & Tài liệu của Agent-OS. "
                "Tôi đã sẵn sàng hỗ trợ bạn tra cứu, tóm tắt và đối chiếu các thông tin trong tài liệu của dự án. "
                "Bạn cần tìm kiếm hoặc giải đáp nội dung gì trong tài liệu hôm nay?"
            )
            for word in greeting_resp.split(" "):
                yield {"type": "chunk", "text": word + " "}
                await asyncio.sleep(0.01)
            yield {"type": "sources", "sources": []}
            yield {"type": "done", "fullText": think_block + greeting_resp}
            return

        # 2. Initialize workspace
        ws = OpenKbEngine.init_workspace(project_id)
        workspace_path = ws["workspacePath"]

        thinking_logs: List[str] = []

        def log_step(msg: str):
            clean_msg = f"• {msg}"
            thinking_logs.append(clean_msg)

        # Log Laya System 1 Sub-Intent Routing
        sub_intent = triage.get("sub_intent", "analytical")
        conf_pct = triage.get("confidence", 0.0) * 100
        intent_labels = {
            "summary": "Tóm tắt tài liệu tổng thể (Ưu tiên tóm tắt & mục lục)",
            "entity": "Tra cứu thực thể/khái niệm POLE++ (Ưu tiên Đồ thị Tri thức)",
            "factual": "Tra cứu số liệu & điều khoản chính xác (Ưu tiên Raw Chunks)",
            "analytical": "Phân tích chuyên sâu & tổng hợp đa chiều"
        }
        intent_desc = intent_labels.get(sub_intent, sub_intent)
        step_intent = f"[Laya System 1] Định tuyến tác tử: {intent_desc} (độ tin cậy: {conf_pct:.1f}%)"
        log_step(step_intent)
        yield {"type": "status", "message": step_intent}

        # Step 2: Analyst Agent scans Concept Graph (POLE++)
        step_graph = "📖 Đang tra cứu Đồ thị Khái niệm POLE++ & duyệt liên kết chéo..."
        log_step(step_graph)
        yield {"type": "status", "message": step_graph}
        wiki_context = await self.wiki_analyst.analyze(
            query,
            workspace_path,
            on_log=log_step,
            max_pages=8
        )

        # Step 3: Researcher Agent scans Raw Chunks
        step_chunks = f"🔍 Đang quét và lọc từ khóa '{query}' trên các phân đoạn tài liệu thô (Raw Chunks)..."
        log_step(step_chunks)
        yield {"type": "status", "message": step_chunks}
        raw_chunks = await self.researcher.search(
            query,
            workspace_path,
            on_log=log_step,
            top_k=8
        )

        # Step 3b: Fallback to DB Chunks if flat-file chunks are empty or newly initialized
        all_chunks: List[Dict[str, Any]] = list(raw_chunks)
        if len(all_chunks) < 3:
            try:
                db_query = db.query(DocumentChunk).join(Document).filter(Document.project_id == project_id)
                if document_ids:
                    db_query = db_query.filter(Document.id.in_(document_ids))
                
                # Match words
                query_words = [w for w in query.split() if len(w) >= 2]
                matched_db_chunks = []
                for chunk in db_query.limit(50).all():
                    score = sum(1 for w in query_words if w.lower() in chunk.content.lower())
                    if score > 0:
                        matched_db_chunks.append({
                            "file": f"doc_{chunk.document_id}_chunk_{chunk.chunk_index}",
                            "content": chunk.content,
                            "page_number": chunk.page_number,
                            "score": score
                        })
                matched_db_chunks.sort(key=lambda x: x["score"], reverse=True)
                for mc in matched_db_chunks[:5]:
                    if not any(c.get("file") == mc["file"] for c in all_chunks):
                        all_chunks.append(mc)
            except Exception as e:
                logger.debug(f"DB fallback query error: {e}")

        step_found = f"Đã hoàn thành tìm kiếm thô. Tìm thấy {len(all_chunks)} phân đoạn tài liệu phù hợp."
        log_step(step_found)
        yield {"type": "status", "message": step_found}

        # Format chunks context with citation IDs (stripping frontmatter for clean model prompt)
        packed_chunks_list = []
        for c in all_chunks:
            chunk_id = c.get("file", "chunk")
            raw_c = c.get("content", "")
            fm, body = OKFBundleService.parse_okf_markdown(raw_c)
            page_num = c.get("page_number") or fm.get("page", 1)
            content_clean = body.strip() if body.strip() else raw_c.strip()
            packed_chunks_list.append(f"<!-- chunk_id: {chunk_id} -->\n[chunk:{chunk_id}] (Trang {page_num})\n{content_clean}")

        packed_chunks_context = "\n\n---\n\n".join(packed_chunks_list)

        # Step 4: Combine Context
        context_parts = []
        if packed_chunks_context:
            context_parts.append(f"### TRÍCH ĐOẠN TÀI LIỆU CHI TIẾT (DOCUMENT CHUNKS - HÃY TRÍCH DẪN [chunk:id]):\n{packed_chunks_context}")
        if wiki_context:
            context_parts.append(f"### ĐỒ THỊ KHÁI NIỆM & THỰC THỂ POLE++:\n{wiki_context}")

        combined_context = "\n\n---\n\n".join(context_parts)

        # Step 4b: Context Adequacy Verification via Laya System 1
        adq = await laya_doc_service.evaluate_context_adequacy(query, combined_context)
        adq_status = "Đủ thông tin căn cứ để biên soạn" if adq.get("adequate") else "Ngữ cảnh cơ bản đã sẵn sàng"
        step_adq = f"[Laya System 1] Đánh giá ngữ cảnh: {adq_status} (độ tin cậy: {adq.get('confidence', 0.0)*100:.1f}%)"
        log_step(step_adq)
        yield {"type": "status", "message": step_adq}

        step_compile = "✍️ Đã tổng hợp đủ ngữ cảnh. Bắt đầu biên soạn câu trả lời..."
        log_step(step_compile)
        yield {"type": "status", "message": step_compile}

        # Step 5: Emit the opening <think> tag containing intermediate agent thoughts
        think_block = "<think>\n" + "\n".join(thinking_logs) + "\n</think>\n\n"
        yield {"type": "chunk", "text": think_block}

        # Step 6: Stream synthesized answer
        full_answer = think_block
        async for token in self.synthesis.synthesize_stream(query, combined_context):
            full_answer += token
            yield {"type": "chunk", "text": token}

        # Step 7: Parse citations from full_answer and resolve ALL cited chunks (from disk or DB)
        cited_cids = re.findall(r"(?:【|\[)(?:chunk|doc):\s*([^\s\]】]+)(?:】|\])", full_answer)

        chunks_by_id: Dict[str, Dict[str, Any]] = {}
        for c in all_chunks:
            cid = c.get("file", "chunk")
            chunks_by_id[cid] = c
            if cid.endswith(".md"):
                chunks_by_id[cid[:-3]] = c

        chunks_dir = os.path.join(workspace_path, "chunks")
        parents_dir = os.path.join(chunks_dir, "parents")

        resolved_chunks: List[Dict[str, Any]] = []
        seen_ids: Set[str] = set()

        # Priority 1: Every chunk cited in full_answer MUST be in sources
        for cid in cited_cids:
            if cid in seen_ids:
                continue
            seen_ids.add(cid)

            c = chunks_by_id.get(cid) or chunks_by_id.get(cid[:-3] if cid.endswith(".md") else f"{cid}.md")
            if c:
                resolved_chunks.append(c)
                continue

            # Load directly from workspace chunks on disk
            candidate_files = [
                os.path.join(chunks_dir, cid),
                os.path.join(chunks_dir, f"{cid}.md" if not cid.endswith(".md") else cid),
                os.path.join(parents_dir, cid),
                os.path.join(parents_dir, f"{cid}.md" if not cid.endswith(".md") else cid),
            ]
            loaded = False
            for fpath in candidate_files:
                if os.path.exists(fpath):
                    try:
                        with open(fpath, "r", encoding="utf-8", errors="replace") as f:
                            raw_text = f.read()
                        resolved_chunks.append({
                            "file": cid,
                            "content": raw_text,
                        })
                        loaded = True
                        break
                    except Exception as err:
                        logger.debug(f"Error loading cited chunk from {fpath}: {err}")

            # Fallback: resolve from DB DocumentChunk
            if not loaded and "_chunk_" in cid:
                try:
                    parts = cid.replace(".md", "").split("_chunk_")
                    chunk_idx = int(parts[-1])
                    doc_id_match = re.search(r'(\d+)$', parts[0])
                    if doc_id_match:
                        doc_id = int(doc_id_match.group(1))
                        db_chunk = db.query(DocumentChunk).filter(
                            DocumentChunk.document_id == doc_id,
                            DocumentChunk.chunk_index == chunk_idx
                        ).first()
                        if db_chunk:
                            resolved_chunks.append({
                                "file": cid,
                                "content": db_chunk.content,
                                "page_number": db_chunk.page_number
                            })
                            loaded = True
                except Exception as db_err:
                    logger.debug(f"DB fallback for cited chunk {cid} error: {db_err}")

        # Priority 2: Append remaining retrieved chunks from all_chunks
        for c in all_chunks:
            cid = c.get("file", "chunk")
            if cid not in seen_ids and (cid[:-3] if cid.endswith(".md") else f"{cid}.md") not in seen_ids:
                seen_ids.add(cid)
                resolved_chunks.append(c)

        # Build final sources array with clean titles and snippets
        sources: List[Dict[str, Any]] = []
        for c in resolved_chunks:
            cid = c.get("file", "chunk")
            raw_c = c.get("content", "")
            fm, body = OKFBundleService.parse_okf_markdown(raw_c)
            p_num = c.get("page_number") or fm.get("page", 1)
            doc_name = fm.get("document_name") or fm.get("title") or (
                cid.split("_chunk_")[0].replace("_", " ") if "_chunk_" in cid else "Tài liệu"
            )
            if doc_name.endswith(".md"):
                doc_name = doc_name[:-3]
            clean_snippet = body.strip() if body.strip() else raw_c.strip()
            sources.append({
                "id": cid,
                "file": cid,
                "document_name": doc_name,
                "page_number": p_num,
                "page": p_num,
                "content": clean_snippet,
            })

        yield {"type": "sources", "sources": sources}
        yield {"type": "done", "fullText": full_answer}
