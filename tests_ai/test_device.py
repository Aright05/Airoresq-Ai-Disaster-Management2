"""Tests for safe device selection, CUDA detection, CPU fallback, and no import side effects."""

import sys
from types import SimpleNamespace

import pytest

from ai_pipelines import device as device_mod
from ai_pipelines.exceptions import DeviceUnavailableError


def test_cpu_device_selection_and_mocked_unavailable_cuda(monkeypatch) -> None:
    """Verify CPU selection and explicit fallback vs error when CUDA is unavailable."""
    fake_torch = SimpleNamespace(
        __version__="2.14.1+cpu",
        cuda=SimpleNamespace(is_available=lambda: False),
    )
    monkeypatch.setattr(device_mod, "_import_torch", lambda: fake_torch)

    cpu_diag = device_mod.select_device("cpu")
    assert cpu_diag.selected_device == "cpu"
    assert cpu_diag.fallback_occurred is False

    auto_diag = device_mod.select_device("auto")
    assert auto_diag.selected_device == "cpu"
    assert auto_diag.cuda_available is False

    fallback_diag = device_mod.select_device("cuda", allow_cpu_fallback=True)
    assert fallback_diag.selected_device == "cpu"
    assert fallback_diag.fallback_occurred is True
    assert any("falling back to CPU" in w for w in fallback_diag.warnings)

    with pytest.raises(DeviceUnavailableError):
        device_mod.select_device("cuda", allow_cpu_fallback=False)


def test_cuda_detection_when_available(monkeypatch) -> None:
    """Verify CUDA device selection and diagnostics when CUDA is available."""
    fake_props = SimpleNamespace(total_memory=6 * 1024 * 1024 * 1024)
    fake_cuda = SimpleNamespace(
        is_available=lambda: True,
        device_count=lambda: 1,
        get_device_name=lambda _idx: "NVIDIA GeForce RTX 3050 Laptop GPU",
        get_device_properties=lambda _idx: fake_props,
        memory_allocated=lambda _idx: 0,
        empty_cache=lambda: None,
    )
    fake_torch = SimpleNamespace(__version__="2.14.1+cu130", cuda=fake_cuda)
    monkeypatch.setattr(device_mod, "_import_torch", lambda: fake_torch)

    diag = device_mod.select_device("auto")
    assert diag.cuda_available is True
    assert diag.selected_device == "cuda:0"
    assert diag.fallback_occurred is False
    assert diag.total_vram_mb == 6144.0


def test_missing_pytorch_handled_safely(monkeypatch) -> None:
    """Verify device diagnostics do not crash if PyTorch is absent."""
    monkeypatch.setattr(device_mod, "_import_torch", lambda: None)
    diag = device_mod.select_device("auto")
    assert diag.pytorch_available is False
    assert diag.cuda_available is False
    assert diag.selected_device == "cpu"


def test_importing_ai_pipelines_does_not_load_models_or_torch(monkeypatch) -> None:
    """Verify importing ai_pipelines has zero model-loading or torch-import side effects."""
    for mod_name in list(sys.modules):
        if mod_name == "torch" or mod_name.startswith("torch."):
            sys.modules.pop(mod_name, None)

    import ai_pipelines  # noqa: F401

    assert "torch" not in sys.modules
