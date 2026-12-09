import os
import re
import logging
from typing import List, Dict, Any, Optional, Set

logger = logging.getLogger("poledoc.raw_chunk_search")


class RawChunkSearchService:
    """High-performance keyword scoring & retrieval service over raw Parent-Child chunks.
    
    Matches AILMS RawChunkSearchService:
    1. Fast scoring on small Child Chunks (high keyword density)
    2. Automatic Child-to-Parent resolution
    3. Strict deduplication to keep context window optimal
    """

    def __init__(self, cache_size: int = 500, min_keyword_score: int = 1):
        self.cache_size = cache_size
        self.min_keyword_score = min_keyword_score
        self._cache: Dict[str, Any] = {}

    def extract_keywords(self, text: str) -> List[str]:
        cleaned = re.sub(r'[^\w\s]', ' ', text.lower())
        words = [w.strip() for w in cleaned.split() if len(w.strip()) >= 2]
        # Include bigrams
        bigrams = [f"{words[i]} {words[i+1]}" for i in range(len(words) - 1)]
        return list(set(words + bigrams))

    async def search_raw_chunks(
        self,
        chunks_dir: str,
        query: str,
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """Searches chunks directory and returns top-matching deduplicated Parent chunks."""
        if not os.path.exists(chunks_dir):
            return []

        parents_dir = os.path.join(chunks_dir, "parents")
        children_dir = os.path.join(chunks_dir, "children")
        use_parent_child = os.path.exists(parents_dir) and os.path.exists(children_dir)

        target_scan_dir = children_dir if use_parent_child else chunks_dir
        if not os.path.exists(target_scan_dir):
            return []

        query_terms = [t for t in query.lower().split() if len(t) >= 2]
        if not query_terms:
            return []

        files = [f for f in os.listdir(target_scan_dir) if f.endswith(".md")]
        scored_results: List[Dict[str, Any]] = []

        for filename in files:
            file_path = os.path.join(target_scan_dir, filename)
            try:
                with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                    content = f.read()

                lower_c = content.lower()
                # Count matching terms
                match_count = sum(1 for term in query_terms if term in lower_c)
                
                # Check exact phrase bonus
                if query.lower() in lower_c:
                    match_count += 3

                if match_count >= self.min_keyword_score:
                    scored_results.append({
                        "file": filename,
                        "path": file_path,
                        "content": content,
                        "matchCount": match_count,
                        "score": match_count,
                    })
            except Exception as e:
                logger.debug(f"Error reading chunk {filename}: {e}")

        # Sort by score descending
        scored_results.sort(key=lambda x: x["score"], reverse=True)

        # Parent Resolution & Deduplication
        deduped_results: List[Dict[str, Any]] = []
        processed_parents: Set[str] = set()

        for res in scored_results:
            if use_parent_child:
                # Find parent filename from comment tag <!-- parent: filename -->
                parent_match = re.search(r'<!--\s*parent:\s*([^\s,>]+)', res["content"])
                if parent_match:
                    parent_file_name = parent_match.group(1).strip()
                else:
                    parent_file_name = re.sub(r'_child_\d+\.md$', '.md', res["file"])

                if parent_file_name in processed_parents:
                    # Boost existing score
                    for existing in deduped_results:
                        if existing["file"] == parent_file_name:
                            existing["score"] += res["score"]
                            break
                    continue

                parent_file_path = os.path.join(parents_dir, parent_file_name)
                if os.path.exists(parent_file_path):
                    try:
                        with open(parent_file_path, "r", encoding="utf-8", errors="replace") as pf:
                            parent_content = pf.read()

                        deduped_results.append({
                            "file": parent_file_name,
                            "content": parent_content,
                            "score": res["score"],
                            "matchCount": res["matchCount"],
                        })
                        processed_parents.add(parent_file_name)
                    except Exception as err:
                        logger.warning(f"Failed to load parent chunk {parent_file_name}: {err}")
                else:
                    # Fallback to child chunk itself
                    deduped_results.append(res)
                    processed_parents.add(res["file"])
            else:
                deduped_results.append(res)

            if len(deduped_results) >= top_k:
                break

        return deduped_results

    async def search_with_raw_chunks(
        self,
        chunks_dir: str,
        query: str,
        top_k: int = 5
    ) -> str:
        """Runs search and returns packed markdown context."""
        results = await self.search_raw_chunks(chunks_dir, query, top_k)
        if not results:
            return ""

        parts = []
        for r in results:
            chunk_title = r.get("file", "Chunk")
            clean_content = r.get("content", "").strip()
            parts.append(f"**{chunk_title}**\n{clean_content}")

        return "### DỮ LIỆU CHÍNH XÁC TỪ RAW CHUNKS:\n\n" + "\n\n---\n\n".join(parts)


raw_chunk_search_service = RawChunkSearchService()
