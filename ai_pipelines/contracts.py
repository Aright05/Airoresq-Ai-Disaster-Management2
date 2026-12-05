"""Typed, validated inference contracts shared across independent AI pipelines."""

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator

PipelineType = Literal["human_detection", "damage_detection"]
DeviceRequest = Literal["auto", "cpu", "cuda", "cuda:0"]
VerificationStatus = Literal["unreviewed", "confirmed", "false_positive"]
DamageSeverity = Literal[
    "no_damage",
    "minor_damage",
    "major_damage",
    "destroyed",
    "unclassified",
]


class BoundingBox(BaseModel):
    """Pixel-space bounding box with validated non-negative ordering."""

    x1: float = Field(..., ge=0.0)
    y1: float = Field(..., ge=0.0)
    x2: float = Field(..., ge=0.0)
    y2: float = Field(..., ge=0.0)

    @model_validator(mode="after")
    def validate_ordering(self) -> "BoundingBox":
        """Ensure x2 >= x1 and y2 >= y1."""
        if self.x2 < self.x1:
            raise ValueError("BoundingBox x2 must be >= x1.")
        if self.y2 < self.y1:
            raise ValueError("BoundingBox y2 must be >= y1.")
        return self


class InferenceRequest(BaseModel):
    """Input contract for a single image or extracted frame inference call."""

    media_id: str = Field(..., min_length=1)
    image_path: str = Field(..., min_length=1)
    pipeline_type: PipelineType
    confidence_threshold: float = Field(default=0.25, ge=0.0, le=1.0)
    requested_device: DeviceRequest = "auto"
    frame_index: Optional[int] = Field(default=None, ge=0)
    timestamp_seconds: Optional[float] = Field(default=None, ge=0.0)

    @field_validator("media_id", "image_path")
    @classmethod
    def validate_non_blank(cls, value: str) -> str:
        """Reject whitespace-only identifiers or paths."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field must not be blank.")
        return cleaned


class DetectionResult(BaseModel):
    """Single detection output enforcing domain safety rules."""

    label: str = Field(..., min_length=1)
    confidence: float = Field(..., ge=0.0, le=1.0)
    bbox: Optional[BoundingBox] = None
    verification_status: VerificationStatus = "unreviewed"
    severity_supported: bool = False
    damage_severity: DamageSeverity = "unclassified"
    latitude: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    metadata: Dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_domain_rules(self) -> "DetectionResult":
        """Enforce severity honesty and paired optional GPS coordinates."""
        if not self.severity_supported and self.damage_severity != "unclassified":
            raise ValueError(
                "damage_severity must be 'unclassified' when severity_supported is False."
            )
        has_lat = self.latitude is not None
        has_lon = self.longitude is not None
        if has_lat != has_lon:
            raise ValueError("latitude and longitude must both be provided or both be None.")
        return self


class InferenceResponse(BaseModel):
    """Standardized output contract returned by any AI pipeline."""

    media_id: str
    pipeline_type: PipelineType
    model_name: str
    model_version: str
    device_used: str
    processing_time_ms: float = Field(..., ge=0.0)
    detections: List[DetectionResult] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    success: bool = True
    error_message: Optional[str] = None
