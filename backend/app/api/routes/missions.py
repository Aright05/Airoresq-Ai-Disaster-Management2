"""Mission CRUD API endpoints."""

import logging
import shutil
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.damage_detection import DamageDetection
from app.models.human_detection import HumanDetection
from app.models.media import UploadedMedia
from app.models.mission import Mission
from app.models.processing_job import ProcessingJob
from app.models.report import Report
from app.schemas.mission import (
    MissionCreate,
    MissionDetailResponse,
    MissionResponse,
    MissionSummaryCounts,
)
from app.utils.file_storage import resolve_storage_path

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/missions", tags=["Missions"])


@router.post(
    "",
    response_model=MissionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new disaster mission",
)
def create_mission(payload: MissionCreate, db: Session = Depends(get_db)) -> Mission:
    """Create and persist a new disaster mission."""
    mission = Mission(
        name=payload.name,
        disaster_type=payload.disaster_type.value,
        description=payload.description,
        base_latitude=payload.base_latitude,
        base_longitude=payload.base_longitude,
        location_label=payload.location_label,
    )
    db.add(mission)
    db.commit()
    db.refresh(mission)
    return mission


@router.get(
    "",
    response_model=List[MissionResponse],
    summary="List all disaster missions",
)
def list_missions(db: Session = Depends(get_db)) -> List[Mission]:
    """Return all missions ordered newest first."""
    stmt = select(Mission).order_by(Mission.created_at.desc(), Mission.id.desc())
    return list(db.scalars(stmt).all())


@router.get(
    "/{mission_id}",
    response_model=MissionDetailResponse,
    summary="Get mission details and summary counts",
)
def get_mission(mission_id: str, db: Session = Depends(get_db)) -> MissionDetailResponse:
    """Retrieve a single mission by ID along with aggregated entity counts."""
    mission = db.get(Mission, mission_id)
    if mission is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mission not found.")

    media_count = db.scalar(
        select(func.count(UploadedMedia.id)).where(UploadedMedia.mission_id == mission_id)
    ) or 0
    job_count = db.scalar(
        select(func.count(ProcessingJob.id)).where(ProcessingJob.mission_id == mission_id)
    ) or 0
    human_detection_count = db.scalar(
        select(func.count(HumanDetection.id))
        .join(UploadedMedia, HumanDetection.media_id == UploadedMedia.id)
        .where(UploadedMedia.mission_id == mission_id)
    ) or 0
    damage_detection_count = db.scalar(
        select(func.count(DamageDetection.id))
        .join(UploadedMedia, DamageDetection.media_id == UploadedMedia.id)
        .where(UploadedMedia.mission_id == mission_id)
    ) or 0
    report_count = db.scalar(
        select(func.count(Report.id)).where(Report.mission_id == mission_id)
    ) or 0

    mission_data = MissionResponse.model_validate(mission).model_dump()
    return MissionDetailResponse(
        **mission_data,
        summary=MissionSummaryCounts(
            media_count=media_count,
            job_count=job_count,
            human_detection_count=human_detection_count,
            damage_detection_count=damage_detection_count,
            report_count=report_count,
        ),
    )


@router.delete(
    "/{mission_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a disaster mission",
)
def delete_mission(mission_id: str, db: Session = Depends(get_db)) -> Response:
    """Delete a mission, cascade-delete DB records, then clean up its storage directory.

    If DB deletion succeeds but disk cleanup fails, a server-side warning is logged
    without exposing filesystem paths to the client, and HTTP 204 is still returned.
    """
    mission = db.get(Mission, mission_id)
    if mission is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mission not found.")

    resolved_id = mission.id
    db.delete(mission)
    db.commit()

    try:
        missions_root = resolve_storage_path("missions")
        mission_dir = resolve_storage_path(f"missions/{resolved_id}")
        if mission_dir != missions_root and mission_dir.exists() and mission_dir.is_dir():
            shutil.rmtree(mission_dir)
    except (OSError, ValueError) as exc:
        logger.warning("Mission %s deleted from DB, but storage cleanup failed: %s", resolved_id, type(exc).__name__)

    return Response(status_code=status.HTTP_204_NO_CONTENT)
