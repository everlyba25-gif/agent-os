"""Legacy Memory, Analytics, History, and Profiles HTTP routes extracted from main.py."""

import os
import re
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from src.memory.db import memory_db
from src.safety.auth import require_auth_context
from src.api.chat import clear_prompt_cache

_auth_deps = [Depends(require_auth_context)]
memory_legacy_router = APIRouter(tags=["Memory & Profiles"], dependencies=_auth_deps)


class AddMemoryRequest(BaseModel):
    content: str


class ReplaceMemoryRequest(BaseModel):
    old_text: str
    new_content: str


class RemoveMemoryRequest(BaseModel):
    old_text: str


class ProfileCreateBody(BaseModel):
    name: str
    provider: str
    model: str
    soul_content: str = ""
    color: str = "#388bfd"
    api_key: str = ""
    base_url: str = ""
    llm_timeout: int = 15
    max_iterations: Optional[int] = None
    auto_resume: Optional[bool] = None
    max_auto_resumes: Optional[int] = None
    is_chat_enabled: Optional[bool] = True


class ProfileUpdateBody(BaseModel):
    provider: str
    model: str
    soul_content: str
    gateway_status: str
    color: str = "#388bfd"
    api_key: str = ""
    base_url: str = ""
    llm_timeout: int = 15
    max_iterations: Optional[int] = None
    auto_resume: Optional[bool] = None
    max_auto_resumes: Optional[int] = None
    is_chat_enabled: Optional[bool] = None


@memory_legacy_router.get("/memory/graph")
async def get_memory_graph():
    try:
        from src.memory.store import get_memory_dir

        layers_dir = str(get_memory_dir())
        if not os.path.exists(layers_dir):
            return {"nodes": [], "links": []}

        nodes = []
        links = []
        file_contents = {}

        for filename in os.listdir(layers_dir):
            if filename.endswith(".md"):
                file_id = filename[:-3]
                file_path = os.path.join(layers_dir, filename)
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        content = f.read()
                except Exception:
                    content = ""

                file_contents[file_id] = content
                label = file_id
                h1_match = re.search(r"^#\s+(.+)$", content, re.MULTILINE)
                if h1_match:
                    label = h1_match.group(1).strip()

                category = "project"
                if file_id.upper() == "USER":
                    category = "user"
                elif file_id.upper() == "SOUL":
                    category = "system"

                nodes.append({
                    "id": file_id,
                    "label": label,
                    "category": category,
                    "x": 400 + (150 * (len(nodes) % 3)) - 75,
                    "y": 250 + (100 * (len(nodes) // 3)),
                })

        for source_id, content in file_contents.items():
            for target_node in nodes:
                target_id = target_node["id"]
                if source_id == target_id:
                    continue
                if (
                    re.search(rf"\[\[{target_id}\]\]", content, re.IGNORECASE)
                    or re.search(rf"{target_id}\.md", content, re.IGNORECASE)
                    or re.search(rf"\b{target_id}\b", content, re.IGNORECASE)
                ):
                    links.append({"source": source_id, "target": target_id})

        return {"nodes": nodes, "links": links}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@memory_legacy_router.get("/memory/layer/{layer_id}")
async def get_memory_layer(layer_id: str):
    try:
        from src.memory.store import get_memory_dir

        layers_dir = str(get_memory_dir())
        file_path = os.path.join(layers_dir, f"{layer_id}.md")
        if not os.path.exists(file_path):
            raise HTTPException(status_code=404, detail="Memory layer not found")

        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
        return {"content": content}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@memory_legacy_router.get("/memory/entries/{target}")
async def get_memory_entries(target: str):
    from src.memory.store import memory_store

    if target.lower() not in ("memory", "user"):
        raise HTTPException(status_code=400, detail="Invalid target. Use 'memory' or 'user'.")
    return memory_store.read(target.lower())


@memory_legacy_router.post("/memory/entries/{target}/add")
async def add_memory_entry(target: str, req: AddMemoryRequest):
    from src.memory.store import memory_store

    if target.lower() not in ("memory", "user"):
        raise HTTPException(status_code=400, detail="Invalid target. Use 'memory' or 'user'.")
    res = memory_store.add(target.lower(), req.content)
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res.get("error"))
    clear_prompt_cache()
    return res


@memory_legacy_router.post("/memory/entries/{target}/replace")
async def replace_memory_entry(target: str, req: ReplaceMemoryRequest):
    from src.memory.store import memory_store

    if target.lower() not in ("memory", "user"):
        raise HTTPException(status_code=400, detail="Invalid target. Use 'memory' or 'user'.")
    res = memory_store.replace(target.lower(), req.old_text, req.new_content)
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res.get("error"))
    clear_prompt_cache()
    return res


@memory_legacy_router.get("/memory/stats")
async def get_memory_stats():
    from src.memory.store import memory_store
    from src.memory.memory_manager import memory_manager

    mem_res = memory_store.read("memory")
    user_res = memory_store.read("user")
    mem_entries = mem_res.get("entries", [])
    user_entries = user_res.get("entries", [])

    mem_chars = len("\n§\n".join(mem_entries))
    user_chars = len("\n§\n".join(user_entries))

    providers_info = [
        {
            "name": p.name,
            "available": p.is_available(),
            "tools_count": len(p.get_tool_schemas()),
        }
        for p in memory_manager._providers
    ]

    return {
        "memory_limit": memory_store.memory_char_limit,
        "memory_usage_chars": mem_chars,
        "memory_entries_count": len(mem_entries),
        "user_limit": memory_store.user_char_limit,
        "user_usage_chars": user_chars,
        "user_entries_count": len(user_entries),
        "active_providers": providers_info,
        "has_external_provider": memory_manager._has_external,
    }


@memory_legacy_router.get("/memory/inspect")
async def inspect_active_memory(query: Optional[str] = None):
    from datetime import datetime, timezone
    from src.memory.memory_manager import memory_manager

    active_prompt_block = memory_manager.build_system_prompt()
    prefetched_block = memory_manager.prefetch_all(query or "general context") if query else ""

    return {
        "system_prompt_memory_block": active_prompt_block,
        "prefetched_context_block": prefetched_block,
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


@memory_legacy_router.post("/memory/entries/{target}/remove")
async def remove_memory_entry(target: str, req: RemoveMemoryRequest):
    from src.memory.store import memory_store

    if target.lower() not in ("memory", "user"):
        raise HTTPException(status_code=400, detail="Invalid target. Use 'memory' or 'user'.")
    res = memory_store.remove(target.lower(), req.old_text)
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res.get("error"))
    clear_prompt_cache()
    return res


@memory_legacy_router.get("/memory/session_search")
async def session_search_endpoint(query: str, limit: int = 10, session_id: Optional[str] = None):
    from src.memory.session_search import SessionSearch

    result = SessionSearch.search(query, limit, session_id)
    if not result.get("success"):
        raise HTTPException(status_code=500, detail=result.get("error"))
    return result


@memory_legacy_router.get("/memory/session/{session_id}/scroll")
async def session_scroll_endpoint(session_id: str, direction: str = "forward", count: int = 5):
    from src.memory.session_search import SessionSearch

    result = SessionSearch.scroll(session_id, direction, count)
    if not result.get("success"):
        raise HTTPException(status_code=500, detail=result.get("error"))
    return result


@memory_legacy_router.get("/memory/session/browse")
async def session_browse_endpoint(limit: int = 20, search: Optional[str] = None):
    from src.memory.session_search import SessionSearch

    result = SessionSearch.browse(limit, search)
    if not result.get("success"):
        raise HTTPException(status_code=500, detail=result.get("error"))
    return result


@memory_legacy_router.get("/memory/journey")
async def journey_list_endpoint(limit: int = 50):
    from src.memory.journey import list_journey

    result = list_journey(limit)
    if not result.get("success"):
        raise HTTPException(status_code=500, detail=result.get("error"))
    return result


@memory_legacy_router.delete("/memory/journey/{entry_id}")
async def journey_delete_endpoint(entry_id: str):
    from src.memory.journey import delete_from_journey

    result = delete_from_journey(entry_id)
    if not result.get("success"):
        raise HTTPException(status_code=404, detail=result.get("error"))
    return result


@memory_legacy_router.put("/memory/journey/{entry_id}")
async def journey_edit_endpoint(entry_id: str, new_content: str):
    from src.memory.journey import edit_journey_entry

    result = edit_journey_entry(entry_id, new_content)
    if not result.get("success"):
        raise HTTPException(status_code=404, detail=result.get("error"))
    return result


@memory_legacy_router.get("/analytics")
async def get_analytics():
    try:
        from datetime import datetime, timedelta

        with memory_db.connection_scope() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT session_id, role, content, timestamp FROM sessions ORDER BY timestamp ASC")
            rows = cursor.fetchall()

        daily_stats = {}
        tool_counts = {}
        total_sessions = set()

        today = datetime.now()
        for i in range(14):
            day_str = (today - timedelta(days=i)).strftime("%Y-%m-%d")
            daily_stats[day_str] = {"tokens": 0, "cost": 0.0, "sessions": 0, "session_ids": set()}

        for row in rows:
            session_id, role, content, timestamp_str = row
            try:
                date_part = timestamp_str.split()[0]
            except Exception:
                continue

            total_sessions.add(session_id)
            tokens = len(content) // 4
            cost = tokens * 0.000002

            if date_part in daily_stats:
                daily_stats[date_part]["tokens"] += tokens
                daily_stats[date_part]["cost"] += cost
                daily_stats[date_part]["session_ids"].add(session_id)

            if role == "assistant":
                matches = re.findall(r"- Đã dùng công cụ:\s+`([^`]+)`", content)
                for tool in matches:
                    tool_counts[tool] = tool_counts.get(tool, 0) + 1

        chart_data = []
        for day_str in sorted(daily_stats.keys()):
            stats = daily_stats[day_str]
            stats["sessions"] = len(stats["session_ids"])
            chart_data.append({
                "day": day_str.split("-")[-1],
                "tokens": stats["tokens"],
                "cost": round(stats["cost"], 4),
                "sessions": stats["sessions"],
            })

        total_tools = sum(tool_counts.values()) or 1
        tool_list = [
            {
                "name": tool,
                "count": count,
                "percentage": int((count / total_tools) * 100),
            }
            for tool, count in sorted(tool_counts.items(), key=lambda x: x[1], reverse=True)
        ]

        if not tool_list:
            tool_list = [
                {"name": "read_skill", "count": 2, "percentage": 40},
                {"name": "sandbox_execute", "count": 2, "percentage": 40},
                {"name": "update_memory", "count": 1, "percentage": 20},
            ]

        return {
            "total_sessions": len(total_sessions),
            "chart_data": chart_data,
            "tool_usage": tool_list,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@memory_legacy_router.get("/history")
async def get_history_archive():
    try:
        active = memory_db.get_active_profile()
        active_profile = active["name"] if active else "default"

        with memory_db.connection_scope() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id, session_id, role, content, timestamp FROM sessions WHERE profile_name = ? ORDER BY timestamp ASC",
                (active_profile,),
            )
            rows = cursor.fetchall()

        sessions_dict = {}
        for row in rows:
            _, session_id, role, content, timestamp_str = row
            if session_id not in sessions_dict:
                sessions_dict[session_id] = {
                    "id": session_id,
                    "title": f"Session {session_id[:8]}..." if len(session_id) > 10 else session_id,
                    "timestamp": timestamp_str,
                    "tokensUsed": 0,
                    "cost": 0.0,
                    "messages": [],
                }

            tokens = len(content) // 4
            cost = tokens * 0.000002
            sessions_dict[session_id]["tokensUsed"] += tokens
            sessions_dict[session_id]["cost"] += cost

            tools_used = []
            if role == "assistant":
                tools_used = re.findall(r"- Đã dùng công cụ:\s+`([^`]+)`", content)

            sessions_dict[session_id]["messages"].append({
                "role": role,
                "text": content,
                "toolsUsed": tools_used,
            })

        session_list = list(sessions_dict.values())
        session_list.sort(key=lambda x: x["timestamp"], reverse=True)
        for s in session_list:
            s["cost"] = round(s["cost"], 4)

        return {"sessions": session_list}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@memory_legacy_router.get("/api/profiles")
async def list_profiles(include_tests: bool = False):
    try:
        profiles = memory_db.get_profiles(include_tests=include_tests)
        return {"profiles": profiles}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@memory_legacy_router.post("/api/profiles")
async def create_profile_endpoint(body: ProfileCreateBody):
    try:
        if not re.match(r"^[a-zA-Z0-9_-]+$", body.name):
            raise HTTPException(
                status_code=400,
                detail="Tên profile không hợp lệ. Chỉ chấp nhận chữ, số, gạch ngang và gạch dưới.",
            )

        existing = memory_db.get_profiles()
        if any(p["name"] == body.name for p in existing):
            raise HTTPException(status_code=400, detail=f"Profile '{body.name}' đã tồn tại.")

        memory_db.create_profile(
            name=body.name,
            provider=body.provider,
            model=body.model,
            soul_content=body.soul_content,
            color=body.color,
            api_key=body.api_key,
            base_url=body.base_url,
            llm_timeout=body.llm_timeout,
            max_iterations=body.max_iterations,
            auto_resume=body.auto_resume,
            max_auto_resumes=body.max_auto_resumes,
            is_chat_enabled=body.is_chat_enabled if body.is_chat_enabled is not None else True,
        )
        return {"ok": True}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@memory_legacy_router.put("/api/profiles/{name}")
async def update_profile_endpoint(name: str, body: ProfileUpdateBody):
    try:
        memory_db.update_profile(
            name=name,
            provider=body.provider,
            model=body.model,
            soul_content=body.soul_content,
            gateway_status=body.gateway_status,
            color=body.color,
            api_key=body.api_key,
            base_url=body.base_url,
            llm_timeout=body.llm_timeout,
            max_iterations=body.max_iterations,
            auto_resume=body.auto_resume,
            max_auto_resumes=body.max_auto_resumes,
            is_chat_enabled=body.is_chat_enabled,
        )
        active = memory_db.get_active_profile()
        if active and active["name"] == name:
            clear_prompt_cache()
        return {"ok": True}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@memory_legacy_router.delete("/api/profiles/{name}")
async def delete_profile_endpoint(name: str):
    try:
        if name == "default":
            raise HTTPException(status_code=400, detail="Không thể xóa profile mặc định.")
        memory_db.delete_profile(name)
        clear_prompt_cache()
        return {"ok": True}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@memory_legacy_router.post("/api/profiles/{name}/active")
async def activate_profile_endpoint(name: str):
    try:
        memory_db.set_active_profile(name)
        clear_prompt_cache()
        return {"ok": True}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
