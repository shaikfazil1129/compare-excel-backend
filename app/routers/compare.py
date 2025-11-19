from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
from app.services.orchestrator import run_comparison
import os
import logging

router = APIRouter(
    prefix="/api",
    tags=["comparison"]
)


@router.post("/compare")
async def compare_folders(
    source1: UploadFile = File(...),
    source2: UploadFile = File(...)
):
    # Validate file types
    if not source1.filename.lower().endswith(".zip"):
        raise HTTPException(status_code=400, detail="source1 must be a .zip file")

    if not source2.filename.lower().endswith(".zip"):
        raise HTTPException(status_code=400, detail="source2 must be a .zip file")

    # Log start
    logging.info(f"Received comparison request: {source1.filename}, {source2.filename}")

    # Run comparison
    result_zip_path, failed_count = run_comparison(source1, source2)

    # Validate result
    if not os.path.exists(result_zip_path):
        raise HTTPException(status_code=500, detail="Error creating result zip file")

    logging.info(f"Comparison completed. Failures: {failed_count}")

    # Return final zip file
    return FileResponse(
        path=result_zip_path,
        filename="comparison_result.zip",
        media_type="application/zip"
    )
