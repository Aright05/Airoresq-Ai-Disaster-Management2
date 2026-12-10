"""Automated tests for the AeroResQ AI Human Detection Engine (Phase 1)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np
import pytest
import torch

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.detection import (  # noqa: E402
    DEFAULT_MODEL_PATH,
    PERSON_CLASS_NAME,
    Detection,
    DetectionConfig,
    HumanDetector,
    draw_detections,
    process_image,
    process_video,
)


@pytest.fixture(scope="module")
def gpu_detector() -> HumanDetector:
    """Load the pretrained YOLO11n detector once for module tests."""
    return HumanDetector(DetectionConfig(model_path=DEFAULT_MODEL_PATH))


def test_model_loading(gpu_detector: HumanDetector) -> None:
    """Verify YOLO11n loads cleanly and selects CUDA when available."""
    assert gpu_detector.model is not None
    assert gpu_detector.model_path.exists()
    if torch.cuda.is_available():
        assert gpu_detector.device.startswith("cuda")


def test_missing_model_raises(tmp_path: Path) -> None:
    """Verify missing weights path raises FileNotFoundError."""
    with pytest.raises(FileNotFoundError):
        HumanDetector(DetectionConfig(model_path=tmp_path / "missing.pt"))


def test_person_class_filtering_and_bbox_validity(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify only COCO class 0 (person) is kept and confidence/bbox are valid."""
    detector = HumanDetector(DetectionConfig(model_path=DEFAULT_MODEL_PATH))

    class FakeBoxes:
        xyxy = torch.tensor([[10.0, 20.0, 110.0, 220.0], [5.0, 5.0, 50.0, 50.0]])
        conf = torch.tensor([0.92, 0.88])
        cls = torch.tensor([0.0, 2.0])  # 0=person, 2=car (should be filtered out)

        def __len__(self) -> int:
            return len(self.cls)

    fake_result = SimpleNamespace(boxes=FakeBoxes())
    monkeypatch.setattr(detector.model, "predict", lambda **kwargs: [fake_result])

    img = np.zeros((300, 300, 3), dtype=np.uint8)
    detections = detector.detect(img)

    assert len(detections) == 1
    det = detections[0]
    assert det.class_name == PERSON_CLASS_NAME
    assert 0.0 < det.confidence <= 1.0
    x1, y1, x2, y2 = det.bbox_xyxy
    assert x2 > x1 and y2 > y1


def test_draw_detections_and_counting() -> None:
    """Verify visualization returns a new annotated image without mutating input."""
    img = np.zeros((240, 320, 3), dtype=np.uint8)
    dets = [
        Detection(class_name="person", confidence=0.91, bbox_xyxy=[20.0, 30.0, 90.0, 180.0]),
        Detection(class_name="person", confidence=0.78, bbox_xyxy=[150.0, 40.0, 210.0, 175.0]),
    ]
    annotated = draw_detections(img, dets, frame_number=5, timestamp_seconds=0.167)

    assert annotated.shape == img.shape
    assert not np.array_equal(annotated, img)
    assert np.all(img == 0)  # original untouched


def test_image_pipeline_end_to_end(
    tmp_path: Path, gpu_detector: HumanDetector
) -> None:
    """Verify image processing produces annotated image and valid JSON metadata."""
    sample_img = PROJECT_ROOT / "img" / "aerial_human_detection.png"
    assert sample_img.exists()

    out_img = tmp_path / "out.jpg"
    out_json = tmp_path / "out.json"
    meta = process_image(
        image_path=sample_img,
        output_image_path=out_img,
        output_json_path=out_json,
        detector=gpu_detector,
    )

    assert out_img.exists()
    assert out_json.exists()
    parsed = json.loads(out_json.read_text(encoding="utf-8"))
    assert parsed["human_count"] == len(parsed["detections"]) == meta["human_count"]
    for det in parsed["detections"]:
        assert det["class_name"] == "person"
        assert 0.0 < det["confidence"] <= 1.0
        x1, y1, x2, y2 = det["bbox_xyxy"]
        assert x2 > x1 and y2 > y1


def test_video_pipeline_end_to_end(
    tmp_path: Path, gpu_detector: HumanDetector
) -> None:
    """Verify frame-by-frame video processing, timestamps, counts, and MP4 export."""
    sample_img = cv2.imread(str(PROJECT_ROOT / "img" / "aerial_human_detection.png"))
    assert sample_img is not None
    h, w = sample_img.shape[:2]

    in_vid = tmp_path / "sample.mp4"
    writer = cv2.VideoWriter(
        str(in_vid), cv2.VideoWriter_fourcc(*"mp4v"), 10.0, (w, h)
    )
    assert writer.isOpened()
    for _ in range(5):
        writer.write(sample_img)
    writer.release()

    out_vid = tmp_path / "out.mp4"
    out_json = tmp_path / "out.json"
    meta = process_video(
        video_path=in_vid,
        output_video_path=out_vid,
        output_json_path=out_json,
        detector=gpu_detector,
    )

    assert out_vid.exists() and out_vid.stat().st_size > 0
    assert out_json.exists()
    assert meta["frames_processed"] == 5
    assert len(meta["frames"]) == 5
    assert meta["frames"][0]["timestamp_seconds"] == 0.0
    assert meta["frames"][1]["timestamp_seconds"] == 0.1
    for frame_info in meta["frames"]:
        assert frame_info["human_count"] == len(frame_info["detections"])


def test_invalid_image_handling(tmp_path: Path, gpu_detector: HumanDetector) -> None:
    """Verify missing, unsupported, and corrupt image files raise clear errors."""
    with pytest.raises(FileNotFoundError):
        process_image(tmp_path / "missing.jpg", tmp_path / "o.jpg", detector=gpu_detector)

    txt_file = tmp_path / "not_an_image.txt"
    txt_file.write_text("hello", encoding="utf-8")
    with pytest.raises(ValueError):
        process_image(txt_file, tmp_path / "o.jpg", detector=gpu_detector)

    corrupt_jpg = tmp_path / "corrupt.jpg"
    corrupt_jpg.write_bytes(b"not-valid-jpeg-bytes")
    with pytest.raises(ValueError):
        process_image(corrupt_jpg, tmp_path / "o.jpg", detector=gpu_detector)


def test_invalid_video_handling(tmp_path: Path, gpu_detector: HumanDetector) -> None:
    """Verify missing, unsupported, and corrupt video files raise clear errors."""
    with pytest.raises(FileNotFoundError):
        process_video(tmp_path / "missing.mp4", tmp_path / "o.mp4", detector=gpu_detector)

    bad_ext = tmp_path / "video.txt"
    bad_ext.write_text("hello", encoding="utf-8")
    with pytest.raises(ValueError):
        process_video(bad_ext, tmp_path / "o.mp4", detector=gpu_detector)

    corrupt_mp4 = tmp_path / "corrupt.mp4"
    corrupt_mp4.write_bytes(b"not-valid-mp4-bytes")
    with pytest.raises(ValueError):
        process_video(corrupt_mp4, tmp_path / "o.mp4", detector=gpu_detector)
