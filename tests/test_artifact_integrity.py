import pytest

from building_ai.contracts.artifacts import (
    ArtifactManifest,
    artifact_matches_content,
    sha256_bytes,
)
from building_ai.foundation.identifiers import new_uuid

_ABC_SHA256 = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
_EMPTY_SHA256 = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"


def _manifest(size, digest):
    return ArtifactManifest(
        artifact_id=new_uuid(),
        project_id=new_uuid(),
        filename="report.txt",
        media_type="text/plain",
        storage_key="reports/report.txt",
        size_bytes=size,
        sha256_hex=digest,
        created_at="2026-01-02T01:00:02Z",
    )


@pytest.mark.parametrize(("content", "digest"), [(b"abc", _ABC_SHA256), (b"", _EMPTY_SHA256)])
def test_sha256_known_vectors_and_matching_content(content, digest):
    assert sha256_bytes(content) == digest
    assert artifact_matches_content(_manifest(len(content), digest), content)


def test_one_modified_byte_with_unchanged_length_fails():
    assert not artifact_matches_content(_manifest(3, _ABC_SHA256), b"abd")


def test_truncated_content_and_incorrect_size_fail():
    assert not artifact_matches_content(_manifest(3, _ABC_SHA256), b"ab")
    assert not artifact_matches_content(_manifest(4, _ABC_SHA256), b"abc")
    assert not artifact_matches_content(_manifest(0, _ABC_SHA256), b"")


@pytest.mark.parametrize("data", ["abc", bytearray(b"abc"), memoryview(b"abc"), None])
def test_non_bytes_are_rejected_by_both_functions(data):
    with pytest.raises(TypeError, match="bytes"):
        sha256_bytes(data)
    with pytest.raises(TypeError, match="bytes"):
        artifact_matches_content(_manifest(0, _EMPTY_SHA256), data)
