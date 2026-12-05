"""Validated configuration defaults for AeroResQ AI pipelines."""

from typing import Literal

from pydantic import BaseModel, Field


class InferenceConfig(BaseModel):
    """Hardware-aware inference configuration for 6 GB VRAM / CPU-first execution."""

    default_device: Literal["auto", "cpu", "cuda", "cuda:0"] = "auto"
    fallback_device: Literal["cpu"] = "cpu"
    allow_cpu_fallback: bool = True
    image_size: int = Field(default=640, ge=64, le=2048)
    batch_size: int = Field(default=1, ge=1, le=4)
    default_confidence_threshold: float = Field(default=0.25, ge=0.0, le=1.0)
    human_verification_required: bool = True
    damage_severity_supported: bool = False
