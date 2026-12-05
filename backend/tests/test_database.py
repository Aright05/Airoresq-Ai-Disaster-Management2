"""Tests for SQLite schema, foreign keys, cascades, indexes, and WAL mode."""

from pathlib import Path
import pytest
from sqlalchemy import Engine, inspect, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.init_db import init_db
from app.db.session import create_app_engine

from app.models import (
    DamageDetection,
    DetectionLocation,
    HumanDetection,
    Mission,
    ProcessingJob,
    Report,
    UploadedMedia,
)


def test_all_seven_tables_exist(test_engine: Engine) -> None:
    """Verify all seven documented tables are created."""
    inspector = inspect(test_engine)
    table_names = set(inspector.get_table_names())
    expected = {
        "missions",
        "uploaded_media",
        "processing_jobs",
        "detection_locations",
        "human_detections",
        "damage_detections",
        "reports",
    }
    assert expected.issubset(table_names)


def test_documented_indexes_exist(test_engine: Engine) -> None:
    """Verify documented composite indexes exist on jobs and detection tables."""
    inspector = inspect(test_engine)
    job_indexes = {idx["name"] for idx in inspector.get_indexes("processing_jobs")}
    human_indexes = {idx["name"] for idx in inspector.get_indexes("human_detections")}
    damage_indexes = {idx["name"] for idx in inspector.get_indexes("damage_detections")}

    assert "ix_processing_jobs_mission_status" in job_indexes
    assert "ix_human_detections_media_frame" in human_indexes
    assert "ix_damage_detections_media_frame" in damage_indexes


def test_wal_and_foreign_keys_enabled(db_session: Session) -> None:
    """Verify SQLite WAL journal mode and PRAGMA foreign_keys=ON are active."""
    fk_mode = db_session.execute(text("PRAGMA foreign_keys;")).scalar()
    journal_mode = db_session.execute(text("PRAGMA journal_mode;")).scalar()
    assert fk_mode == 1
    assert str(journal_mode).lower() == "wal"


def test_foreign_key_enforcement_rejects_orphan_media(db_session: Session) -> None:
    """Verify inserting UploadedMedia with a non-existent mission_id fails."""
    orphan = UploadedMedia(
        mission_id="non-existent-mission-id",
        filename="frame.jpg",
        media_type="image",
        file_path="uploads/frame.jpg",
        file_size_bytes=1024,
    )
    db_session.add(orphan)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_mission_delete_cascades_and_location_delete_sets_null(db_session: Session) -> None:
    """Verify mission deletion cascades and location deletion sets FK to NULL."""
    mission = Mission(name="Cascade Test", disaster_type="earthquake")
    db_session.add(mission)
    db_session.flush()

    media = UploadedMedia(
        mission_id=mission.id,
        filename="clip.mp4",
        media_type="video",
        file_path="uploads/clip.mp4",
        file_size_bytes=2048,
    )
    db_session.add(media)
    db_session.flush()

    job = ProcessingJob(
        mission_id=mission.id,
        media_id=media.id,
        pipeline_type="human_detection",
    )
    location = DetectionLocation(
        media_id=media.id,
        frame_index=0,
        latitude=None,
        longitude=None,
        precision_level="UNAVAILABLE",
        source_type="none",
    )
    db_session.add_all([job, location])
    db_session.flush()

    human = HumanDetection(
        job_id=job.id,
        media_id=media.id,
        location_id=location.id,
        frame_index=0,
        bbox_x1=10.0,
        bbox_y1=20.0,
        bbox_x2=50.0,
        bbox_y2=80.0,
        confidence=0.75,
    )
    damage = DamageDetection(
        job_id=job.id,
        media_id=media.id,
        location_id=location.id,
        frame_index=0,
        structure_label="building",
        damage_severity="unclassified",
        severity_supported=False,
        bbox_x1=100.0,
        bbox_y1=100.0,
        bbox_x2=300.0,
        bbox_y2=300.0,
        confidence=0.65,
    )
    report = Report(
        mission_id=mission.id,
        title="Test Report",
        format="json",
        summary_json="{}",
    )
    db_session.add_all([human, damage, report])
    db_session.commit()

    # Verify DetectionLocation deletion sets location_id to NULL on detections
    db_session.delete(location)
    db_session.commit()
    db_session.refresh(human)
    db_session.refresh(damage)
    assert human.location_id is None
    assert damage.location_id is None

    # Verify Mission deletion cascades to all child tables
    db_session.delete(mission)
    db_session.commit()
    assert db_session.query(UploadedMedia).count() == 0
    assert db_session.query(ProcessingJob).count() == 0
    assert db_session.query(HumanDetection).count() == 0
    assert db_session.query(DamageDetection).count() == 0
    assert db_session.query(Report).count() == 0


def test_phase1_to_phase2_migration_preserves_rows_and_is_idempotent(tmp_path: Path) -> None:
    """Reproduce Phase 1 schema, insert rows, run init_db() twice, and verify preservation."""
    db_file = tmp_path / "legacy_phase1.db"
    engine = create_app_engine(f"sqlite:///{db_file.as_posix()}")

    with engine.begin() as conn:
        conn.execute(text(
            "CREATE TABLE missions (id VARCHAR(36) PRIMARY KEY, name VARCHAR(150) NOT NULL, "
            "disaster_type VARCHAR(50) NOT NULL, description TEXT, base_latitude FLOAT, "
            "base_longitude FLOAT, location_label VARCHAR(200), created_at DATETIME NOT NULL, "
            "updated_at DATETIME NOT NULL)"
        ))
        conn.execute(text(
            "CREATE TABLE uploaded_media (id VARCHAR(36) PRIMARY KEY, mission_id VARCHAR(36) NOT NULL "
            "REFERENCES missions(id) ON DELETE CASCADE, filename VARCHAR(255) NOT NULL, "
            "media_type VARCHAR(20) NOT NULL, file_path VARCHAR(500) NOT NULL, telemetry_path VARCHAR(500), "
            "file_size_bytes INTEGER NOT NULL, width INTEGER, height INTEGER, duration_seconds FLOAT, "
            "fps FLOAT, sampled_frame_count INTEGER NOT NULL DEFAULT 0, "
            "has_embedded_gps BOOLEAN NOT NULL DEFAULT 0, uploaded_at DATETIME NOT NULL)"
        ))
        conn.execute(text(
            "CREATE TABLE detection_locations (id VARCHAR(36) PRIMARY KEY, media_id VARCHAR(36) NOT NULL "
            "REFERENCES uploaded_media(id) ON DELETE CASCADE, frame_index INTEGER NOT NULL, "
            "latitude FLOAT, longitude FLOAT, altitude_meters FLOAT, "
            "precision_level VARCHAR(30) NOT NULL, source_type VARCHAR(30) NOT NULL, recorded_at DATETIME)"
        ))
        conn.execute(text(
            "INSERT INTO missions (id, name, disaster_type, created_at, updated_at) "
            "VALUES ('m-1', 'Legacy Mission', 'flood', '2026-12-01 00:00:00', '2026-12-01 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO uploaded_media (id, mission_id, filename, media_type, file_path, file_size_bytes, uploaded_at) "
            "VALUES ('med-1', 'm-1', 'old.jpg', 'image', 'missions/m-1/med-1/source.jpg', 123, '2026-12-01 00:00:00')"
        ))

    # Run init_db twice
    init_db(engine)
    init_db(engine)

    inspector = inspect(engine)
    media_cols = {c["name"] for c in inspector.get_columns("uploaded_media")}
    loc_cols = {c["name"] for c in inspector.get_columns("detection_locations")}
    assert {"mime_type", "sha256_checksum", "total_frames", "video_codec", "camera_info", "exif_timestamp"}.issubset(media_cols)
    assert "heading_degrees" in loc_cols

    with engine.connect() as conn:
        m_count = conn.execute(text("SELECT COUNT(*) FROM missions WHERE id = 'm-1'")).scalar()
        med_count = conn.execute(text("SELECT COUNT(*) FROM uploaded_media WHERE id = 'med-1'")).scalar()
    assert m_count == 1
    assert med_count == 1
    engine.dispose()

