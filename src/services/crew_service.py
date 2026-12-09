"""Crew business logic and autonomous goal execution extracted from crews_router.py."""

from __future__ import annotations

import asyncio
import json
import logging
import os
from typing import Any, Callable, Dict, List, Optional

from src.api.common.exceptions import ResourceNotFoundError

logger = logging.getLogger(__name__)


def normalize_crew_id(crew_id: str) -> str:
    if crew_id in ("software_crew", "Fullstack Engineering Team", "fullstack_crew", "crew_default"):
        return "crew_default"
    if crew_id in ("operations", "ops_crew", "crew_operations", "Operations & SRE Squad"):
        return "crew_operations"
    if crew_id in ("research", "research_crew", "crew_research", "Research & Intelligence Desk", "Research desk"):
        return "crew_research"
    return crew_id


def get_crew_git_status(db: Any, crew_id: str) -> Dict[str, Any]:
    """Retrieves git repository status for the crew's linked repository."""
    from src.agents.collaboration.coding_bridge import CodingHarnessBridge
    from src.agents.harness import get_workspace_path

    crew = db.crew_repo.get_crew(crew_id)
    linked_repo = crew.get("linked_repo_path") if crew else None
    target_repo = linked_repo or str(get_workspace_path(crew_id, zone="repo"))
    bridge = CodingHarnessBridge(workspace_root=target_repo)
    return bridge.get_git_status(crew_id)


def fetch_crew_goal_summaries(db: Any) -> Dict[str, Dict[str, Any]]:
    """Fetches batch goal counts and latest goal metadata per crew."""
    goal_summaries: Dict[str, Dict[str, Any]] = {}
    try:
        conn = db.get_connection()
        try:
            cur = conn.cursor()
            cur.execute("SELECT crew_id, COUNT(*) FROM crew_goals GROUP BY crew_id")
            for cid, cnt in cur.fetchall():
                goal_summaries[cid] = {"count": cnt, "latest": None}

            cur.execute("""
                SELECT g.id, g.crew_id, g.title, g.raw_prompt, g.status, g.progress_percentage,
                       g.active_agent_id, g.created_at, g.updated_at, g.completed_at
                FROM crew_goals g
                INNER JOIN (
                    SELECT crew_id, MAX(created_at) as max_created
                    FROM crew_goals
                    GROUP BY crew_id
                ) latest ON g.crew_id = latest.crew_id AND g.created_at = latest.max_created
            """)
            for r in cur.fetchall():
                cid = r[1]
                if cid not in goal_summaries:
                    goal_summaries[cid] = {"count": 1, "latest": None}
                goal_summaries[cid]["latest"] = {
                    "id": r[0],
                    "crew_id": r[1],
                    "title": r[2],
                    "raw_prompt": r[3],
                    "status": r[4],
                    "progress_percentage": r[5],
                    "active_agent_id": r[6],
                    "created_at": str(r[7]),
                    "updated_at": str(r[8]),
                    "completed_at": str(r[9]) if r[9] else None,
                    "metadata": {},
                }
        finally:
            conn.close()
    except Exception as e:
        logger.warning(f"Failed to fetch batch goal summaries: {e}")
    return goal_summaries


def summarize_task_counts(tasks: List[Dict[str, Any]]) -> Dict[str, int]:
    """Computes kanban status counts and completion percentage for a task list."""
    total = len(tasks)
    done_count = sum(1 for t in tasks if t.get("status") == "done")
    return {
        "total_tasks": total,
        "completed_tasks": done_count,
        "in_progress_tasks": sum(1 for t in tasks if t.get("status") == "in_progress"),
        "review_tasks": sum(1 for t in tasks if t.get("status") == "review"),
        "blocked_tasks": sum(1 for t in tasks if t.get("status") == "blocked"),
        "progress_percentage": round((done_count / total * 100)) if total > 0 else 0,
    }


def unblock_dependent_tasks(db: Any, crew_id: str, goal_id: Optional[str], completed_task_id: int) -> None:
    """Removes `completed_task_id` from `blocked_by_task_ids` of unfinished tasks in the same goal."""
    if not goal_id:
        return
    try:
        conn = db.get_connection()
        try:
            cur = conn.cursor()
            cur.execute(
                "SELECT id, blocked_by_task_ids FROM kanban_tasks WHERE crew_id = ? AND goal_id = ? AND status != 'done'",
                (crew_id, goal_id),
            )
            for other_id, raw_blocked in cur.fetchall():
                if not raw_blocked:
                    continue
                try:
                    blocked_list = json.loads(raw_blocked) if isinstance(raw_blocked, str) else raw_blocked
                    if isinstance(blocked_list, list) and completed_task_id in blocked_list:
                        blocked_list.remove(completed_task_id)
                        cur.execute(
                            "UPDATE kanban_tasks SET blocked_by_task_ids = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                            (json.dumps(blocked_list), other_id),
                        )
                except Exception as _exc:
                    logger.debug(f"Suppressed exception in crew_service.py: {_exc}")
            conn.commit()
        finally:
            conn.close()
    except Exception as e:
        logger.warning(f"Error unblocking dependent tasks: {e}")


def recalculate_goal_progress(
    db: Any,
    crew_id: str,
    goal_id: Optional[str],
    status: Optional[str] = None,
) -> None:
    """Recalculates and persists `progress_percentage` for a crew goal based on completed tasks."""
    if not goal_id or not hasattr(db, "crew_goal_repo"):
        return
    try:
        all_goal_tasks = db.kanban_repo.get_tasks_by_goal(crew_id, goal_id)
        total = len(all_goal_tasks)
        done = sum(1 for t in all_goal_tasks if t.get("status") == "done")
        pct = int((done / total) * 100) if total > 0 else 0
        kwargs: Dict[str, Any] = {"progress_percentage": pct}
        if status is not None:
            kwargs["status"] = status
        db.crew_goal_repo.update_goal(goal_id, **kwargs)
    except Exception as e:
        logger.warning(f"Error updating goal progress: {e}")


async def run_autonomous_crew_goal(crew_id: str, goal_id: str) -> None:
    """
    Autonomous Execution Engine for Crew Goals (Zero-Mock):
    Iteratively finds unblocked tasks, dispatches them to specialist worker agents,
    generates artifacts, triggers peer review, advances status, and synthesizes the master deliverable.
    """
    from src.agents.collaboration.goal_workspace_manager import GoalWorkspaceManager
    from src.agents.collaboration.orchestrator_service import CrewOrchestratorService
    from src.memory.db import memory_db

    kanban_repo = memory_db.kanban_repo
    crew_repo = memory_db.crew_repo
    goal_repo = memory_db.crew_goal_repo
    orch = CrewOrchestratorService.get_instance()
    workspace_mgr = GoalWorkspaceManager()

    crew = crew_repo.get_crew(crew_id) if hasattr(crew_repo, "get_crew") else {}
    domain_type = (crew or {}).get("domain_type") or "SOFTWARE_ENGINEERING"

    max_steps = 20
    for _step in range(max_steps):
        all_tasks = kanban_repo.get_tasks_by_goal(crew_id, goal_id)
        if not all_tasks:
            break

        candidate = _find_next_unblocked_task(all_tasks, kanban_repo)
        if not candidate:
            done_cnt = sum(1 for t in all_tasks if t.get("status") == "done")
            if done_cnt == len(all_tasks) and all_tasks:
                goal_obj = goal_repo.get_goal(goal_id) if hasattr(goal_repo, "get_goal") else {}
                objective_text = (goal_obj or {}).get("raw_prompt") or (goal_obj or {}).get("title") or "Nhiệm vụ hoàn tất"
                try:
                    await orch.synthesize_master_deliverable(
                        crew_id=crew_id,
                        goal_id=goal_id,
                        objective=objective_text,
                        domain_type=domain_type,
                        workspace_manager=workspace_mgr,
                    )
                except Exception as e_synth:
                    logger.warning(f"[AutonomousExecution] Synthesis step skipped with error: {e_synth}")

                goal_repo.update_goal(goal_id, progress_percentage=100, status="completed")
                logger.info(f"[AutonomousExecution] All tasks successfully completed and synthesized for goal {goal_id}!")
            break

        t_id = candidate["id"]
        bot_id = candidate.get("assigned_agent") or "senior_developer"
        title = candidate.get("title") or f"Task #{t_id}"
        desc = candidate.get("description") or ""
        out_filename = os.path.basename(candidate.get("output_artifact_path") or "deliverable.md")
        in_filenames = _parse_input_filenames(candidate.get("input_artifact_paths"))

        logger.info(f"[AutonomousExecution] Dispatching task #{t_id} ('{title}') to @{bot_id} (output: {out_filename})")
        kanban_repo.update_task_status(t_id, "in_progress")
        goal_repo.update_goal(goal_id, status="in_progress")

        try:
            worker_res = await orch.execute_specialist_worker_loop(
                crew_id=crew_id,
                assigned_bot_id=bot_id,
                task_instruction=f"{title}\n{desc}",
                input_artifacts=in_filenames,
                output_artifact=out_filename,
                goal_id=goal_id,
                workspace_manager=workspace_mgr,
                domain_type=domain_type,
            )

            if worker_res.get("status") == "BLOCKED":
                kanban_repo.update_task_status(t_id, "blocked", result=worker_res.get("output_text"))
                logger.warning(f"[AutonomousExecution] Task #{t_id} blocked: {worker_res.get('output_text')}")
                break

            output_text = worker_res.get("output_text", "")
            is_high_risk = bool(candidate.get("priority") == "critical" or candidate.get("is_human_task") == 1)

            if is_high_risk:
                kanban_repo.update_task_status(t_id, "review", result=output_text[:500])
                logger.info(f"[AutonomousExecution] Task #{t_id} paused at review gate for human approval")
                break

            kanban_repo.update_task_status(t_id, "done", result=output_text[:500])
            unblock_dependent_tasks(memory_db, crew_id, goal_id, t_id)
            recalculate_goal_progress(memory_db, crew_id, goal_id, status="in_progress")

        except Exception as err:
            logger.error(f"[AutonomousExecution] Error executing task #{t_id}: {err}", exc_info=True)
            kanban_repo.update_task_status(t_id, "blocked", result=f"Lỗi thực thi: {str(err)}")
            break


def _find_next_unblocked_task(all_tasks: List[Dict[str, Any]], kanban_repo: Any) -> Optional[Dict[str, Any]]:
    for t in sorted(all_tasks, key=lambda x: x.get("order_index", 0)):
        if t.get("status") not in ("todo", "in_progress"):
            continue
        raw_blocked = t.get("blocked_by_task_ids")
        blockers: List[Any] = []
        if raw_blocked:
            try:
                blockers = json.loads(raw_blocked) if isinstance(raw_blocked, str) else raw_blocked
            except Exception:
                blockers = []
        unresolved = [b_id for b_id in blockers if (b_task := kanban_repo.get_task(b_id)) and b_task.get("status") != "done"]
        if not unresolved:
            return t
    return None


def _parse_input_filenames(raw_in: Any) -> List[str]:
    if not raw_in:
        return []
    if isinstance(raw_in, str):
        try:
            raw_in = json.loads(raw_in)
        except Exception:
            raw_in = [raw_in]
    return [os.path.basename(p) for p in raw_in if p]


async def reassign_crew_goal(
    db: Any,
    new_crew_id: str,
    goal_id: str,
    launch_goal_fn: Callable[[str, str], Any],
) -> Dict[str, Any]:
    """Reassigns a goal to a target crew, clears old tasks, and re-decomposes via Chief of Staff."""
    from src.agents.collaboration.chief_of_staff import ChiefOfStaffOrchestrator
    from src.agents.collaboration.goal_workspace_manager import GoalWorkspaceManager

    target_crew_id = normalize_crew_id(new_crew_id)
    crew_repo = db.crew_repo
    goal_repo = db.crew_goal_repo
    kanban_repo = db.kanban_repo

    goal = goal_repo.get_goal(goal_id)
    if not goal:
        raise ResourceNotFoundError("Goal", goal_id)

    old_crew_id = goal.get("crew_id")
    target_crew = crew_repo.get_crew(target_crew_id) if hasattr(crew_repo, "get_crew") else None
    if not target_crew:
        target_crew = {
            "id": target_crew_id,
            "name": "Operations & SRE Squad"
            if "operation" in target_crew_id
            else ("Research & Intelligence Desk" if "research" in target_crew_id else "Fullstack Engineering Team"),
            "domain_type": "OPERATIONS_INFRASTRUCTURE"
            if "operation" in target_crew_id
            else ("RESEARCH_INTELLIGENCE" if "research" in target_crew_id else "SOFTWARE_ENGINEERING"),
        }

    domain_type = target_crew.get("domain_type") or "SOFTWARE_ENGINEERING"

    old_tasks = kanban_repo.get_tasks_by_goal(old_crew_id, goal_id)
    for ot in old_tasks:
        try:
            kanban_repo.delete_task(ot["id"])
        except Exception as e:
            logger.warning(f"Error removing old task {ot['id']}: {e}")

    meta = goal.get("metadata") or {}
    if isinstance(meta, str):
        try:
            meta = json.loads(meta)
        except json.JSONDecodeError:
            meta = {}
    meta["reassigned_from"] = old_crew_id
    meta["is_reassigned"] = True
    meta["reassigned_to"] = target_crew_id
    meta["is_inferred"] = False
    meta["is_ambiguous"] = False

    with db.connection_scope() as conn:
        conn.execute(
            "UPDATE crew_goals SET crew_id = ?, status = 'in_progress', progress_percentage = 0, domain_type = ?, metadata = ? WHERE id = ?",
            (target_crew_id, domain_type, json.dumps(meta), goal_id),
        )

    ws_mgr = GoalWorkspaceManager()
    ws_mgr.ensure_goal_dir(target_crew_id, goal_id)

    members = crew_repo.get_crew_members(target_crew_id) if hasattr(crew_repo, "get_crew_members") else []
    templates = [
        {
            "id": m.get("employee_id") or m.get("bot_id") or m.get("id"),
            "name": m.get("name") or m.get("bot_id"),
            "role": m.get("role", "specialist"),
        }
        for m in members
    ]

    cos = ChiefOfStaffOrchestrator(crew_id=target_crew_id)
    staged_subtasks = cos.decompose_goal(
        goal=goal.get("title") or goal.get("raw_prompt") or "Executive Goal",
        available_templates=templates,
        goal_id=goal_id,
        domain_type=domain_type,
    )

    created_tasks = []
    order_to_id_map: Dict[int, int] = {}
    for item in staged_subtasks:
        order_num = item.get("order", 1)
        depends_on = item.get("depends_on", [])
        blocked_by_ids = [order_to_id_map[dep] for dep in depends_on if dep in order_to_id_map]

        t_id = kanban_repo.add_task(
            title=item.get("title", f"Subtask {order_num}"),
            description=item.get("description", ""),
            assigned_agent=item.get("assigned_template_id", "senior_developer"),
            status="todo",
            priority="medium",
            crew_id=target_crew_id,
            goal_id=goal_id,
            node_type=item.get("node_type", "WORKER"),
            output_artifact_path=item.get("output_artifact_path"),
            input_artifact_paths=json.dumps(item.get("input_artifacts", [])),
            blocked_by_task_ids=json.dumps(blocked_by_ids),
            order_index=order_num,
        )
        order_to_id_map[order_num] = t_id
        created_tasks.append(kanban_repo.get_task(t_id))

    try:
        asyncio.create_task(launch_goal_fn(target_crew_id, goal_id))
    except RuntimeError as e:
        logger.warning(f"Could not schedule autonomous run for reassigned goal {goal_id}: {e}")

    updated_goal = goal_repo.get_goal(goal_id)
    return {
        "success": True,
        "goal_id": goal_id,
        "crew_id": target_crew_id,
        "crew_name": target_crew.get("name") or target_crew_id,
        "tasks": created_tasks,
        "goal": updated_goal,
    }
