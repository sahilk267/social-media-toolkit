from celery import Task
from app.workers.celery_app import celery_app
import logging

logger = logging.getLogger(__name__)

class BaseTask(Task):
    """Base task with common functionality"""
    
    def on_success(self, retval, task_id, args, kwargs):
        logger.info(f"Task {task_id} completed successfully")
    
    def on_failure(self, exc, task_id, args, kwargs, einfo):
        logger.error(f"Task {task_id} failed: {exc}")

@celery_app.task(base=BaseTask)
def cleanup_temp_files():
    """Cleanup temporary files older than 24 hours"""
    import os
    import time
    from pathlib import Path
    
    temp_dir = Path("/app/temp")
    if not temp_dir.exists():
        return {"status": "success", "message": "No temp directory found"}
    
    now = time.time()
    cutoff = 24 * 3600  # 24 hours
    cleaned = 0
    freed_mb = 0
    
    for file_path in temp_dir.rglob("*"):
        if file_path.is_file():
            file_age = now - file_path.stat().st_mtime
            if file_age > cutoff:
                size_mb = file_path.stat().st_size / (1024 * 1024)
                file_path.unlink()
                cleaned += 1
                freed_mb += size_mb
    
    logger.info(f"Cleaned {cleaned} files, freed {freed_mb:.2f} MB")
    return {"status": "success", "cleaned": cleaned, "freed_mb": freed_mb}
