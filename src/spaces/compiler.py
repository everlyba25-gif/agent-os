"""
src/spaces/compiler.py - Compilation Engine for Living Spaces (Pillar 4)
Gathers, organizes, and structures multi-page Living Spaces into compiled publication books.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
import logging

logger = logging.getLogger("agentos.spaces.compiler")


class CompiledPage:
    def __init__(self, page_id: str, title: str, content: str, depth: int = 0, order_index: int = 0):
        self.page_id = page_id
        self.title = title
        self.content = content
        self.depth = depth
        self.order_index = order_index


class CompiledBook:
    def __init__(
        self,
        space_id: str,
        title: str,
        subtitle: str = "",
        author: str = "Tác giả Agent-OS",
        date: str = "",
        pages: Optional[List[CompiledPage]] = None,
        toc: Optional[List[Dict[str, Any]]] = None,
    ):
        self.space_id = space_id
        self.title = title
        self.subtitle = subtitle
        self.author = author
        self.date = date or datetime.utcnow().strftime("%d/%m/%Y")
        self.pages = pages or []
        self.toc = toc or []


class SpaceCompiler:
    """Compiles space pages into an ordered book structure with Table of Contents."""

    def compile(
        self,
        space_id: str,
        page_ids: Optional[List[str]] = None,
        cover_meta: Optional[Dict[str, Any]] = None,
    ) -> CompiledBook:
        from src.spaces.service import spaces_service

        space = spaces_service.get_space(space_id)
        all_pages = spaces_service.list_pages(space_id)

        meta = cover_meta or {}
        book_title = meta.get("title") or space.get("name", "Ấn phẩm Living Space")
        subtitle = meta.get("subtitle", space.get("description", ""))
        author = meta.get("author", "Agent-OS Co-Author")
        date_str = meta.get("date") or datetime.utcnow().strftime("%d/%m/%Y")

        # Filter pages if specific page_ids provided
        if page_ids and page_ids != ["all"] and "all" not in page_ids:
            target_ids = set(page_ids)
            filtered_pages = [p for p in all_pages if p["id"] in target_ids]
        else:
            filtered_pages = all_pages

        # Build tree structure based on parent_id
        page_map = {p["id"]: p for p in filtered_pages}
        children_map = {}
        roots = []

        for p in filtered_pages:
            pid = p.get("parent_id")
            if pid and pid in page_map:
                children_map.setdefault(pid, []).append(p)
            else:
                roots.append(p)

        # Sort roots and children by order_index, then created_at
        roots.sort(key=lambda x: (x.get("order_index", 0), x.get("created_at", "")))
        for ch_list in children_map.values():
            ch_list.sort(key=lambda x: (x.get("order_index", 0), x.get("created_at", "")))

        # Flatten into linear reading order (pre-order traversal)
        flattened_pages: List[CompiledPage] = []
        toc_entries: List[Dict[str, Any]] = []

        def traverse(node: Dict[str, Any], depth: int):
            c_page = CompiledPage(
                page_id=node["id"],
                title=node.get("title", "Không đề"),
                content=node.get("content", ""),
                depth=depth,
                order_index=node.get("order_index", 0)
            )
            flattened_pages.append(c_page)
            toc_entries.append({
                "page_id": node["id"],
                "title": node.get("title", "Không đề"),
                "depth": depth,
                "anchor": f"chap_{len(flattened_pages)}"
            })

            for child in children_map.get(node["id"], []):
                traverse(child, depth + 1)

        for root in roots:
            traverse(root, 0)

        return CompiledBook(
            space_id=space_id,
            title=book_title,
            subtitle=subtitle,
            author=author,
            date=date_str,
            pages=flattened_pages,
            toc=toc_entries
        )


space_compiler = SpaceCompiler()
