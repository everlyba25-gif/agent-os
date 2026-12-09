from fastapi import APIRouter, HTTPException, UploadFile, File
from pydantic import BaseModel
import logging
import shutil
import tempfile
import os
from src.skills.manager import skill_manager

logger = logging.getLogger(__name__)
skills_router = APIRouter(prefix="/skills", tags=["skills"])

@skills_router.get("/installed")
async def get_installed_skills():
    try:
        skills = skill_manager.get_installed_skills()
        return {"skills": skills}
    except Exception as e:
        logger.error(f"Error getting installed skills: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@skills_router.get("/drafts")
async def get_drafted_skills():
    try:
        skills = skill_manager.get_drafted_skills()
        return {"skills": skills}
    except Exception as e:
        logger.error(f"Error getting drafted skills: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@skills_router.get("/plugins")
async def list_plugins_api():
    """Lists all active skills and plugins registered on the system."""
    from src.skills.registry import list_plugins_catalog
    try:
        plugins = list_plugins_catalog()
        return {"plugins": plugins, "count": len(plugins)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@skills_router.post("/reload")
async def reload_skills_api():
    """Hot-reloads all skills from disk and refreshes the tool definition cache."""
    from src.skills.registry import reload_skills_and_clear_cache
    try:
        res = reload_skills_and_clear_cache()
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@skills_router.get("/{skill_name}")
async def read_skill(skill_name: str):
    content = skill_manager.read_skill(skill_name)
    if content.startswith("Error:"):
        raise HTTPException(status_code=404, detail=content)
    return {"content": content}

@skills_router.post("/drafts/{skill_name}/deploy")
async def deploy_draft(skill_name: str):
    try:
        success = skill_manager.deploy_draft(skill_name)
        if success:
            return {"status": "ok", "message": f"Skill '{skill_name}' deployed successfully."}
        else:
            raise HTTPException(status_code=404, detail=f"Draft for '{skill_name}' not found.")
    except Exception as e:
        logger.error(f"Error deploying draft '{skill_name}': {e}")
        raise HTTPException(status_code=500, detail=str(e))

@skills_router.delete("/{skill_name}")
async def delete_skill(skill_name: str):
    try:
        success, message = skill_manager.delete_skill(skill_name)
        if success:
            return {"status": "ok", "message": message}
        else:
            raise HTTPException(status_code=404, detail=message)
    except Exception as e:
        logger.error(f"Error deleting skill '{skill_name}': {e}")
        raise HTTPException(status_code=500, detail=str(e))

class ToggleStateRequest(BaseModel):
    state: str

@skills_router.post("/{skill_name}/state")
async def toggle_skill_state(skill_name: str, req: ToggleStateRequest):
    if req.state not in ["active", "disabled"]:
        raise HTTPException(status_code=400, detail="Invalid state. Must be 'active' or 'disabled'.")
    try:
        success, message = skill_manager.toggle_skill_state(skill_name, req.state)
        return {"status": "ok", "message": message}
    except Exception as e:
        logger.error(f"Error toggling state for '{skill_name}': {e}")
        raise HTTPException(status_code=500, detail=str(e))

@skills_router.post("/import/zip")
async def import_zip(file: UploadFile = File(...)):
    if not file.filename.endswith(".zip"):
        raise HTTPException(status_code=400, detail="File must be a .zip")
        
    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            file_path = os.path.join(tmpdir, file.filename)
            with open(file_path, "wb") as f:
                shutil.copyfileobj(file.file, f)
                
            success, message = skill_manager.import_skill_zip(file_path)
        
        if success:
            return {"status": "ok", "message": message}
        else:
            raise HTTPException(status_code=400, detail=message)
    except Exception as e:
        logger.error(f"Error importing zip: {e}")
        raise HTTPException(status_code=500, detail=str(e))

class ImportFolderRequest(BaseModel):
    path: str

@skills_router.post("/import/folder")
async def import_folder(req: ImportFolderRequest):
    try:
        success, message = skill_manager.import_skill_folder(req.path)
        if success:
            return {"status": "ok", "message": message}
        else:
            raise HTTPException(status_code=400, detail=message)
    except Exception as e:
        logger.error(f"Error importing folder: {e}")
        raise HTTPException(status_code=500, detail=str(e))
