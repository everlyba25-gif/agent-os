from fastapi import APIRouter, HTTPException
from src.memory.db import memory_db

metrics_router = APIRouter()

@metrics_router.get("/metrics")
async def get_metrics():
    try:
        metrics = memory_db.get_metrics(limit=30)
        return {"metrics": metrics}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@metrics_router.get("/sys_metrics")
async def get_sys_metrics():
    try:
        import psutil
        cpu = psutil.cpu_percent(interval=0.1)
        ram = psutil.virtual_memory().percent
        return {"cpu_percent": cpu, "ram_percent": ram}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@metrics_router.get("/metrics/costs")
async def get_cost_metrics_api():
    """Returns aggregated token consumption and USD cost analytics."""
    from src.agents.governor import get_cost_and_usage_metrics
    try:
        data = get_cost_and_usage_metrics()
        return data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
