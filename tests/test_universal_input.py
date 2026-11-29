"""Bounded real document adapters; no native CAD or semantic claims."""

import io
from zipfile import ZipFile

import pytest

from building_ai.drawing.universal_input import inspect_input


def read(data, name):
    return inspect_input(data, name, dxf_reader=None, brief_validator=None)


def test_csv_and_svg_extract_real_content():
    csv_report = read(b"name,area\nliving,24\n", "rooms.csv")
    assert csv_report["evidence"]["rows_preview"] == [["name", "area"], ["living", "24"]]
    svg = b'<svg xmlns="http://www.w3.org/2000/svg"><line/><rect/></svg>'
    report = read(svg, "drawing.svg")
    assert report["evidence"]["element_counts"] == {"svg": 1, "line": 1, "rect": 1}


def test_docx_text_and_malformed_xml():
    stream = io.BytesIO()
    with ZipFile(stream, "w") as archive:
        archive.writestr(
            "word/document.xml",
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            "<w:body><w:p><w:r><w:t>Room requirements</w:t></w:r></w:p></w:body></w:document>",
        )
    assert read(stream.getvalue(), "brief.docx")["evidence"]["text_preview"] == "Room requirements"
    with pytest.raises(ValueError):
        read(b'<!DOCTYPE svg [<!ENTITY a "unsafe">]><svg>&a;</svg>', "bad.svg")
    with pytest.raises(ValueError):
        read(b"not a zip", "bad.docx")
    with pytest.raises(ValueError):
        read(b'{"value": NaN}', "bad.json")


def test_pending_and_unknown_are_not_parsed():
    assert read(b"data", "drawing.dwg")["status"] == "ADAPTER_REQUIRED"
    assert read(b"data", "drawing.bin")["status"] == "UNSUPPORTED"
