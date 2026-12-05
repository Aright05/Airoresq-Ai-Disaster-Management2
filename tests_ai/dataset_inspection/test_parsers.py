"""Synthetic tests for VisDrone, Okutama, HERIDAL, and SARD annotation parsers."""

from pathlib import Path

from aeroresq.dataset_inspection.annotation_parsers import parse_annotation_file


def test_visdrone_parser_class_mapping_and_malformed_rows(tmp_path: Path) -> None:
    """Verify VisDrone separates pedestrian/people, flags ignored/zero-score, and catches malformed rows."""
    ann = tmp_path / "sample.txt"
    ann.write_text(
        "10,20,30,40,1,1,0,0\n"       # valid pedestrian
        "50,60,20,30,1,2,0,0\n"       # valid people
        "100,100,40,40,1,4,0,0\n"     # car (not human)
        "0,0,10,10,0,0,0,0\n"         # ignored region
        "bad,line,only,four\n"        # malformed
        "10,10,10,10,1,99,0,0\n",     # unknown category
        encoding="utf-8",
    )
    out = parse_annotation_file("visdrone", ann, image_ref="img.jpg")
    assert len(out.annotations) == 4
    humans = [a for a in out.annotations if a.is_potential_human]
    assert len(humans) == 2
    assert {h.raw_class for h in humans} == {"pedestrian", "people"}
    assert all(h.mapped_class == "potential_human" for h in humans)
    issue_types = {i.issue_type for i in out.issues}
    assert {"ignored_region", "malformed_row", "unknown_class"}.issubset(issue_types)


def test_okutama_parser_tracks_and_missing_track_id(tmp_path: Path) -> None:
    """Verify Okutama parser extracts Track_ID, Frame_ID, and flags missing track IDs."""
    ann = tmp_path / "seq.txt"
    ann.write_text(
        "Track_ID,Xmin,Ymin,Xmax,Ymax,Frame_ID,Action\n"
        "1,10,20,50,80,0,Walking\n"
        "-1,60,20,90,80,1,Sitting\n"
        "2,10,10,20,20,2,UnknownPose\n",
        encoding="utf-8",
    )
    out = parse_annotation_file("okutama", ann, image_ref="frame.jpg")
    assert len(out.annotations) == 3
    assert out.annotations[0].track_id == "1"
    assert out.annotations[0].is_potential_human is True
    assert out.annotations[1].track_id is None
    issue_types = {i.issue_type for i in out.issues}
    assert {"missing_track_id", "unknown_class"}.issubset(issue_types)


def test_heridal_xml_parser_valid_and_truncated(tmp_path: Path) -> None:
    """Verify HERIDAL Pascal VOC XML parser handles valid XML and truncated XML."""
    valid_xml = tmp_path / "img1.xml"
    valid_xml.write_text(
        "<annotation><filename>img1.jpg</filename><size><width>200</width><height>150</height></size>"
        "<object><name>person</name><bndbox><xmin>10</xmin><ymin>20</ymin><xmax>30</xmax><ymax>50</ymax></bndbox></object>"
        "</annotation>",
        encoding="utf-8",
    )
    out_ok = parse_annotation_file("heridal", valid_xml, image_ref="img1.jpg")
    assert out_ok.declared_width == 200
    assert len(out_ok.annotations) == 1
    assert out_ok.annotations[0].is_potential_human is True

    bad_xml = tmp_path / "broken.xml"
    bad_xml.write_text("<annotation><filename>broken.jpg", encoding="utf-8")
    out_bad = parse_annotation_file("heridal", bad_xml, image_ref="broken.jpg")
    assert any(i.issue_type == "malformed_xml" for i in out_bad.issues)


def test_sard_yolo_parser_pixel_conversion_and_errors(tmp_path: Path) -> None:
    """Verify SARD YOLO TXT converts normalized coords to pixels and flags bad rows."""
    ann = tmp_path / "sard1.txt"
    ann.write_text(
        "0 0.5 0.5 0.2 0.4\n"
        "3 0.1 0.1 0.1 0.1\n"
        "0 0.5 0.5\n",
        encoding="utf-8",
    )
    out = parse_annotation_file("sard", ann, image_ref="sard1.jpg", image_width=100, image_height=100)
    assert len(out.annotations) == 2
    assert out.annotations[0].x1 == 40.0 and out.annotations[0].x2 == 60.0
    assert out.annotations[0].is_potential_human is True
    assert out.annotations[1].is_potential_human is False
    issue_types = {i.issue_type for i in out.issues}
    assert {"unknown_class", "malformed_row"}.issubset(issue_types)
