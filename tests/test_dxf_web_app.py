import json
import threading
from http.client import HTTPConnection
from pathlib import Path

import pytest

from building_ai.contracts.artifacts import ArtifactManifest, artifact_matches_content

_ROOT = Path(__file__).resolve().parents[1]
_FIXTURE = (_ROOT / "gateway/fixtures/multi-line.dxf").read_bytes()


@pytest.fixture
def server(monkeypatch):
    monkeypatch.syspath_prepend(str(_ROOT))
    from gateway.dxf_web_app import create_server

    with create_server(0) as instance:
        worker = threading.Thread(target=instance.serve_forever, daemon=True)
        worker.start()
        try:
            yield instance.server_port
        finally:
            instance.shutdown()
            worker.join()


def request(port, method, path, *, headers=None, data=None):
    connection = HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        connection.request(method, path, body=data, headers=headers or {})
        response = connection.getresponse()
        return response.status, dict(response.getheaders()), response.read()
    finally:
        connection.close()


@pytest.fixture
def valid_headers(server):
    status, _, body = request(server, "GET", "/session")
    assert status == 200
    return {
        "Origin": f"http://127.0.0.1:{server}",
        "X-CSRF-Token": json.loads(body)["csrf"],
        "X-DXF-Filename": "نقشه.dxf".encode().hex(),
        "Content-Type": "application/octet-stream",
    }


def test_local_window_and_assets(server):
    status, headers, body = request(server, "GET", "/")
    assert status == 200
    assert b'dir="rtl"' in body
    assert b'<svg id="preview"' in body
    assert "frame-ancestors 'none'" in headers["Content-Security-Policy"]
    assert "Access-Control-Allow-Origin" not in headers
    assert request(server, "GET", "/app.js")[0] == 200
    assert request(server, "GET", "/style.css")[0] == 200


def test_fixture_analysis_and_exact_download_bytes(server, valid_headers):
    status, _, body = request(server, "POST", "/analyze", headers=valid_headers, data=_FIXTURE)
    assert status == 200
    files = json.loads(body)
    assert set(files) == {
        "dxf-analysis.json", "dxf-input-manifest.json", "dxf-analysis-manifest.json",
    }
    report = files["dxf-analysis.json"].encode()
    source = ArtifactManifest.model_validate_json(files["dxf-input-manifest.json"])
    output = ArtifactManifest.model_validate_json(files["dxf-analysis-manifest.json"])
    data = json.loads(report)
    assert data["source_artifact"] == source.model_dump(mode="json")
    assert output.source_artifact_ids == (source.artifact_id,)
    assert artifact_matches_content(output, report)
    assert artifact_matches_content(source, _FIXTURE)
    analysis = data["analysis"]
    assert [line["length"] for line in analysis["lines"]] == [5.0, 12.0]
    assert analysis["total_line_length"] == 17
    assert analysis["unsupported_entity_counts"] == {"CIRCLE": 1}
    assert analysis["lines_by_layer"] == {"first": 1, "second": 1}
    assert analysis["drawing_units"]["status"] == "UNKNOWN"
    assert analysis["bounding_box"] == {"min": [0, 0, 0], "max": [3, 4, 12]}


@pytest.mark.parametrize(
    ("header", "value", "status"),
    [
        ("Origin", "https://elsewhere.test", 403),
        ("Host", "localhost", 403),
        ("X-CSRF-Token", "invalid", 403),
        ("X-DXF-Filename", b"../file.dxf".hex(), 400),
        ("X-DXF-Filename", "not hex", 400),
        ("Content-Length", "2000001", 413),
        ("Transfer-Encoding", "chunked", 400),
    ],
)
def test_rejects_invalid_requests(server, valid_headers, header, value, status):
    result, headers, body = request(
        server, "POST", "/analyze", headers=valid_headers | {header: value}, data=_FIXTURE
    )
    assert result == status
    assert set(json.loads(body)) == {"error"}
    assert "Access-Control-Allow-Origin" not in headers


def test_rejects_corrupt_file_and_unknown_routes(server, valid_headers):
    assert request(server, "POST", "/analyze", headers=valid_headers, data=b"bad")[0] == 400
    assert request(server, "POST", "/unknown", headers=valid_headers, data=b"")[0] == 404
    assert request(server, "GET", "/gateway/dxf_web_app.py")[0] == 404
