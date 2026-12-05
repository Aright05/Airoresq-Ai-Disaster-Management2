"""Tests for EXIF GPS extraction, DMS conversion, and invalid/missing GPS handling."""

from pathlib import Path

from PIL import Image
from PIL.TiffImagePlugin import IFDRational

from app.services.exif_service import extract_exif_metadata


def _write_jpeg_with_exif(
    path: Path,
    lat_dms: tuple[tuple[int, int], tuple[int, int], tuple[int, int]],
    lat_ref: str,
    lon_dms: tuple[tuple[int, int], tuple[int, int], tuple[int, int]],
    lon_ref: str,
    alt: tuple[int, int] = (120, 1),
) -> None:
    img = Image.new("RGB", (64, 64), color=(100, 150, 200))
    exif = Image.Exif()
    exif[0x010F] = "TestDrone"  # Make
    exif[0x0110] = "AeroCam-1"  # Model
    exif[0x9003] = "2026:12:04 10:15:30"  # DateTimeOriginal

    gps_ifd = {
        1: lat_ref,
        2: tuple(IFDRational(n, d) for n, d in lat_dms),
        3: lon_ref,
        4: tuple(IFDRational(n, d) for n, d in lon_dms),
        5: 0,
        6: IFDRational(alt[0], alt[1]),
    }
    exif[0x8825] = gps_ifd  # GPSInfo IFD
    img.save(path, format="JPEG", exif=exif)


def test_valid_exif_gps_and_hemisphere_conversion(tmp_path: Path) -> None:
    """Verify N/S and E/W DMS coordinates convert accurately to signed decimal degrees."""
    north_east = tmp_path / "ne.jpg"
    _write_jpeg_with_exif(
        north_east,
        lat_dms=((13, 1), (4, 1), (5772, 100)),
        lat_ref="N",
        lon_dms=((80, 1), (16, 1), (1452, 100)),
        lon_ref="E",
    )
    res_ne = extract_exif_metadata(north_east)
    assert res_ne.has_valid_gps is True
    assert res_ne.precision_level == "EXACT_FRAME_GPS"
    assert res_ne.latitude is not None and abs(res_ne.latitude - 13.0827) < 0.001
    assert res_ne.longitude is not None and abs(res_ne.longitude - 80.2707) < 0.001
    assert res_ne.altitude_meters == 120.0
    assert res_ne.camera_info == "TestDrone AeroCam-1"

    south_west = tmp_path / "sw.jpg"
    _write_jpeg_with_exif(
        south_west,
        lat_dms=((33, 1), (51, 1), (54, 1)),
        lat_ref="S",
        lon_dms=((70, 1), (40, 1), (0, 1)),
        lon_ref="W",
    )
    res_sw = extract_exif_metadata(south_west)
    assert res_sw.has_valid_gps is True
    assert res_sw.latitude is not None and res_sw.latitude < 0
    assert res_sw.longitude is not None and res_sw.longitude < 0


def test_image_without_exif_gps_returns_unavailable(tmp_path: Path) -> None:
    """Verify image without EXIF GPS returns null coordinates and UNAVAILABLE."""
    plain = tmp_path / "plain.jpg"
    Image.new("RGB", (32, 32), color=(255, 0, 0)).save(plain, format="JPEG")

    res = extract_exif_metadata(plain)
    assert res.has_valid_gps is False
    assert res.latitude is None
    assert res.longitude is None
    assert res.precision_level == "UNAVAILABLE"


def test_invalid_out_of_range_exif_gps_rejected(tmp_path: Path) -> None:
    """Verify out-of-range EXIF coordinates (>90 lat) are rejected as UNAVAILABLE."""
    bad = tmp_path / "bad_gps.jpg"
    _write_jpeg_with_exif(
        bad,
        lat_dms=((120, 1), (0, 1), (0, 1)),  # Invalid latitude 120 deg
        lat_ref="N",
        lon_dms=((80, 1), (0, 1), (0, 1)),
        lon_ref="E",
    )
    res = extract_exif_metadata(bad)
    assert res.has_valid_gps is False
    assert res.latitude is None
    assert res.longitude is None
    assert res.precision_level == "UNAVAILABLE"
