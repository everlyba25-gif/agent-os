from __future__ import annotations
import json
import logging
from typing import Optional, Any
from fastapi import APIRouter, HTTPException, Body

from .helpers import instantiate_pattern_tasks

logger = logging.getLogger(__name__)

projects_router = APIRouter()


def _get_db():
    import src.memory.db as db_module
    return db_module.memory_db


@projects_router.get("/projects")
async def get_kanban_projects_api(category: Optional[str] = None, include_tests: bool = False):
    """Retrieve kanban projects. Can be filtered by category ('personal' or 'company')."""
    conn = _get_db().get_connection()
    try:
        cursor = conn.cursor()
        if category:
            cursor.execute(
                "SELECT id, name, description, category FROM kanban_projects WHERE category = ? ORDER BY id ASC",
                (category,)
            )
        else:
            cursor.execute("SELECT id, name, description, category FROM kanban_projects ORDER BY id ASC")

        rows = cursor.fetchall()
        projects = []
        for r in rows:
            name = r[1] or ""
            name_lower = name.lower()
            if not include_tests:
                if (
                    name.startswith("C-DB-")
                    or name.startswith("P-DB-")
                    or name_lower.startswith("test_")
                    or name_lower.startswith("test-")
                    or "test_project" in name_lower
                ):
                    continue
            projects.append({
                "id": r[0],
                "name": name,
                "description": r[2],
                "category": r[3] or "company"
            })
        return {
            "projects": projects
        }
    except Exception as e:
        logger.exception("Failed to list kanban projects")
        return {"projects": []}
    finally:
        conn.close()


@projects_router.post("/projects")
async def create_kanban_project_api(body: dict):
    name = body.get("name", "").strip()
    description = body.get("description", "").strip()
    category = body.get("category", "company").strip() or "company"
    if not name:
        raise HTTPException(status_code=400, detail="name is required")

    # 1. Try Poledoc client first if available (best-effort)
    try:
        from poledoc import PoledocClient
        from poledoc.session import SessionLocal
        from poledoc.models import Project
        client = PoledocClient()
        poledoc_p = await client.get_or_create_project(name, description)
        if poledoc_p:
            db = SessionLocal()
            try:
                db_p = db.query(Project).filter(Project.id == poledoc_p.id).first()
                if db_p:
                    db_p.category = category
                    db.commit()
            finally:
                db.close()
    except Exception as e:
        logger.warning(f"Poledoc project creation skipped or failed, falling back to SQLite: {e}")

    # 2. SQLite local database update / fallback (always guarantees local persistence)
    conn = _get_db().get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO kanban_projects (name, description, category) VALUES (?, ?, ?)",
            (name, description, category)
        )
        local_id = cursor.lastrowid
        conn.commit()

        return {"id": local_id, "name": name, "description": description, "category": category}
    except Exception as e:
        logger.exception("Failed to create project in database")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()


@projects_router.get("/projects/{project_id}/phases")
async def get_project_phases_api(project_id: int):
    """Retrieve all phases for a given project."""
    phases = _get_db().get_project_phases(project_id)
    return {"phases": phases}


@projects_router.post("/projects/{project_id}/phases")
async def create_project_phase_api(project_id: int, body: dict = Body(...)):
    """Create a new phase in the project roadmap."""
    name = body.get("name", "").strip()
    if not name:
        raise HTTPException(status_code=400, detail="Phase name is required")
    phase = _get_db().create_project_phase(
        project_id=project_id,
        name=name,
        description=body.get("description", ""),
        order_index=int(body.get("order_index", 1)),
        gate_type=body.get("gate_type", "AUTO_ADVANCE")
    )
    return {"status": "success", "phase": phase}


@projects_router.put("/phases/{phase_id}")
async def update_phase_api(phase_id: int, body: dict = Body(...)):
    """Cập nhật tên/mô tả giai đoạn."""
    name = body.get("name", "").strip()
    if not name:
        raise HTTPException(status_code=400, detail="Phase name is required")
    phase = _get_db().update_project_phase(
        phase_id=phase_id,
        name=name,
        description=body.get("description", "")
    )
    return {"status": "success", "phase": phase}


@projects_router.put("/phases/{phase_id}/status")
async def update_phase_status_api(phase_id: int, body: dict = Body(...)):
    """Update a project phase status (LOCKED, IN_PROGRESS, DONE)."""
    status = body.get("status")
    if not status:
        raise HTTPException(status_code=400, detail="Status is required")
    _get_db().update_project_phase_status(phase_id, status)
    return {"status": "success", "phase_id": phase_id, "status": status}


@projects_router.get("/phases/{phase_id}/features")
async def get_phase_features_api(phase_id: int):
    """Lấy danh sách các Chức năng chính trong một Giai đoạn."""
    features = _get_db().get_phase_features(phase_id)
    return {"features": features}


@projects_router.post("/phases/{phase_id}/features")
async def create_feature_api(phase_id: int, body: dict = Body(...)):
    """Tạo Chức năng chính mới trong một Giai đoạn."""
    name = body.get("name", "").strip()
    if not name:
        raise HTTPException(status_code=400, detail="Feature name is required")

    project_id = body.get("project_id")
    if not project_id:
        raise HTTPException(status_code=400, detail="project_id is required")

    description = body.get("description", "").strip()
    pattern_id = body.get("pattern_id") or None

    feature = _get_db().create_feature(
        project_id=int(project_id),
        phase_id=phase_id,
        name=name,
        description=description,
        pattern_id=pattern_id,
    )
    feature_id = feature["id"]

    # Nếu có Pattern → sinh tasks tự động
    if pattern_id:
        pat = _get_db().get_pattern(pattern_id)
        if not pat:
            return {"status": "success", "feature": feature, "tasks_created": 0, "warning": "Pattern not found"}

        try:
            graph_def = json.loads(pat.get("graph_definition_json") or "{}")
        except Exception:
            return {"status": "success", "feature": feature, "tasks_created": 0, "warning": "Invalid pattern graph"}

        created_tasks = instantiate_pattern_tasks(
            project_id=int(project_id),
            phase_id=phase_id,
            feature_id=feature_id,
            feature_name=name,
            pattern_graph_def=graph_def,
            feature_description=description
        )

        return {
            "status": "success",
            "feature": feature,
            "tasks_created": len(created_tasks),
            "tasks": created_tasks,
        }

    return {"status": "success", "feature": feature, "tasks_created": 0}


@projects_router.get("/patterns")
async def get_patterns_api():
    """Retrieve all available Collaboration Patterns."""
    patterns = _get_db().get_patterns()
    if not patterns:
        _get_db().seed_demo_data()
        patterns = _get_db().get_patterns()
    return {"patterns": patterns}


@projects_router.put("/features/{feature_id}")
async def update_feature_api(feature_id: int, body: dict = Body(...)):
    name = body.get("name", "").strip()
    description = body.get("description", "").strip()
    pattern_id = body.get("pattern_id") or None
    apply_pattern = bool(body.get("apply_pattern"))
    phase_id = body.get("phase_id")

    if not name:
        raise HTTPException(status_code=400, detail="name is required")

    updated_feature = _get_db().update_feature(
        feature_id=feature_id,
        name=name,
        description=description,
        pattern_id=pattern_id
    )
    if not updated_feature:
        raise HTTPException(status_code=404, detail="Feature not found")

    tasks_created = 0
    created_tasks = []
    if apply_pattern and pattern_id:
        if pattern_id == 'pattern_feature_dev':
            pattern_id = 'pat_feature_dev'
        elif pattern_id == 'pattern_research_synthesis':
            pattern_id = 'pat_research_content'

        pat = _get_db().get_pattern(pattern_id)
        if not pat:
            _get_db().seed_demo_data()
            pat = _get_db().get_pattern(pattern_id) or _get_db().get_pattern('pat_feature_dev')

        if pat:
            try:
                graph_def = json.loads(pat.get("graph_definition_json") or "{}")
                created_tasks = instantiate_pattern_tasks(
                    project_id=updated_feature.get("project_id"),
                    phase_id=phase_id or updated_feature.get("phase_id"),
                    feature_id=feature_id,
                    feature_name=name,
                    pattern_graph_def=graph_def,
                    feature_description=description
                )
                tasks_created = len(created_tasks)
            except Exception as e:
                logger.error(f"Error instantiating pattern on update: {e}")

    return {
        "status": "success",
        "feature": updated_feature,
        "tasks_created": tasks_created,
        "tasks": created_tasks
    }
