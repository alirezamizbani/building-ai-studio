import json
from contextlib import closing
from hashlib import sha256
from http.client import HTTPConnection
from pathlib import Path
from threading import Thread

import pytest

from building_ai.contracts.artifacts import ArtifactManifest, artifact_matches_content

_ROOT = Path(__file__).resolve().parents[1]
_DATA = (_ROOT / "gateway/fixtures/dimension-line-crosscheck-r2000.dxf").read_bytes()


@pytest.fixture
def client(monkeypatch):
    monkeypatch.syspath_prepend(str(_ROOT))
    from gateway.dxf_web_app import create_server

    with create_server(0) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            port = server.server_port
            with closing(HTTPConnection("127.0.0.1", port, timeout=10)) as connection:
                connection.request("GET", "/session")
                token = json.loads(connection.getresponse().read())["csrf"]

                def post(data=_DATA, **changes):
                    headers = {
                        "Origin": f"http://127.0.0.1:{port}",
                        "Content-Type": "application/octet-stream",
                        "X-CSRF-Token": token,
                        "X-DXF-Filename": b"plan.dxf".hex(),
                        "X-Input-SHA256": sha256(data).hexdigest(),
                        "X-Association-Tolerance": "0.05",
                        "X-Measurement-Tolerance": "0.005",
                    }
                    connection.request("POST", "/crosscheck", data, headers | changes)
                    response = connection.getresponse()
                    return response.status, json.loads(response.read())

                yield post
        finally:
            server.shutdown()
            thread.join(timeout=10)


def test_crosscheck_download_integrity(client):
    status, files = client()
    assert status == 200
    source = ArtifactManifest.model_validate_json(files["dxf-input-manifest.json"])
    manifest = ArtifactManifest.model_validate_json(files["dxf-crosscheck-manifest.json"])
    report = files["dxf-crosscheck.json"].encode()
    assert artifact_matches_content(source, _DATA)
    assert artifact_matches_content(manifest, report)
    assert manifest.source_artifact_ids == (source.artifact_id,)


@pytest.mark.parametrize(("name", "value", "status"), [
    ("X-Association-Tolerance", "NaN", 400),
    ("X-Measurement-Tolerance", "Infinity", 400),
    ("X-Association-Tolerance", "-1", 400),
    ("X-Input-SHA256", "0" * 64, 400),
    ("X-DXF-Filename", b"../plan.dxf".hex(), 400),
    ("X-CSRF-Token", "invalid", 403),
    ("Origin", "https://invalid.example", 403),
    ("Host", "invalid.example", 403),
    ("Content-Length", "2000001", 413),
])
def test_crosscheck_rejects_invalid_requests(client, name, value, status):
    actual, body = client(**{name: value})
    assert actual == status
    assert set(body) == {"error"}


def test_crosscheck_rejects_broken_file(client):
    assert client(b"broken")[0] == 400
